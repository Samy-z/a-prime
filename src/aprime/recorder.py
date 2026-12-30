"""Three-arm replay, generalised to rosters.

Runs the baseline (A), the decoy (A_prime) and the candidate (B) over the same
inputs and records what came back.

Generalised 2026-11-11 (MTH-027 third append's engine package): `record` takes
any roster of arms — extra baseline clouds, a candidate's own second run —
not only the classic trio. "A" and "A_prime" stay mandatory, every property
below (interleaving, lead rotation, atomic checkpointing, resume) holds per
tuple over the whole roster, and a three-arm checkpoint written before the
change loads and resumes unchanged: completeness defaults to the classic trio
unless the caller names its roster (`load_checkpoint(..., arms=...)`).

The ordering is the part that matters. A_prime is not "a second run of A" — it
is a run of A collected under the same conditions as B, and the two constraints
that follow are not stylistic:

**Interleaved, never batched.** Temperature-0 decoding is not deterministic on
batched serving infrastructure: 1000 completions of one prompt at temperature 0
produced 80 unique outputs, and the divergence rate moves with server batch size
(MTH-015). A decoy arm collected at a quiet hour, or all in one burst before the
candidate runs, measures a different noise floor than the candidate experiences
and mis-calibrates every threshold downstream.

**Arm order rotates.** If A always went first it would systematically occupy the
cold-cache position. Rotating by sample index costs nothing and removes an
entire class of argument about the result.

Each sample carries a monotonic `order`, so that interleaving can be *checked*
after the fact rather than assumed.

## Resumption

Study runs are free in money and expensive in wall-clock, and they occupy the
owner's only machine. A multi-hour run that cannot be paused is not a long job,
it is a lockout — so recording checkpoints as it goes and restarts where it
stopped.

**The checkpoint unit is the triple, not the call.** All three arms for one
(input, sample index) are written together or not at all, and a partial triple
found on resume is discarded and redone. That is what preserves the property
MTH-015 exists for: A, A_prime and B for a given sample must be collected under
the same conditions, and a resume that restarted mid-triple would split them
across two load regimes.

A resumed run still has a seam *between* triples, recorded per sample as
`session` so the seam is visible in the data rather than invisible in the method.

**The tail is repaired before any append.** A hard kill can leave a torn final
line, and a truncation can leave orphan samples of an incomplete trailing
tuple; left in place, the next resume would glue its first write onto the torn
fragment (one permanently unparseable line) or leave the orphans as shadowed
near-duplicates. On resume the recorder truncates the file to its last
complete-tuple boundary before appending — it never rewrites earlier bytes —
which gives the guarantee the transport layer leans on: **after any resume,
the on-disk file is a prefix of the damaged file cut at a tuple boundary,
followed by append-only growth** (`repair_checkpoint_tail`).

## Grouping: by input, not by sample index

All k*3 calls for one input share a prompt prefix, so a server with prompt
caching pays prefill once per input instead of once per call. Measured on this
hardware that is the difference between roughly twenty days of prefill and a few
hours — larger than any other scheduling choice available.

Grouping does not weaken the interleaving guarantee, because the guarantee is
about the *triple*: A, A_prime and B for one sample must share conditions, and
grouping puts them closer together in time, not further apart.

What it does change is the timescale the noise floor spans. Grouped, an input's
k samples are drawn from one short window rather than across the whole run, so
the floor measures short-timescale variability. That is acceptable precisely
because B for that input sits in the same window — the comparison stays
apples-to-apples — but it means the floor no longer captures drift across the
run. Every sample therefore carries a wall-clock `ts`, so drift between the
first and last inputs of a long run can be checked after the fact instead of
assumed away.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Iterable, Sequence

import warnings

from .adapter import ARMS, Invocation, SystemUnderTest


def _roster(arms: Iterable[str]) -> tuple[str, ...]:
    """Canonical arm order: the classic trio first, in `ARMS` order, then the
    rest sorted. Deterministic across resumes whatever dict order a caller
    builds, and exactly `ARMS` for the classic trio, so the rotation pattern
    of every committed recording is unchanged."""
    names = list(arms)
    lead = [a for a in ARMS if a in names]
    rest = sorted(n for n in names if n not in ARMS)
    return tuple(lead + rest)


@dataclass(frozen=True)
class Sample:
    input_id: str
    arm: str
    sample_idx: int
    order: int
    output: str
    latency_ms: float
    ts: float = 0.0
    model_id: str | None = None
    finish_reason: str | None = None
    error: str | None = None
    session: int = 0

    @property
    def triple(self) -> tuple[str, int]:
        return (self.input_id, self.sample_idx)


@dataclass
class Recording:
    samples: list[Sample]
    k: int
    input_ids: list[str]

    def cloud(self, input_id: str, arm: str) -> list[str]:
        """Every output this arm produced for this input."""
        return [
            s.output
            for s in self.samples
            if s.input_id == input_id and s.arm == arm and s.error is None
        ]

    def clouds(self, arm: str) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {iid: [] for iid in self.input_ids}
        for s in self.samples:
            if s.arm == arm and s.error is None:
                out[s.input_id].append(s.output)
        return out

    def interleaving_gap(self) -> int:
        """Largest run of consecutive calls that all hit the same arm.

        A batched collection produces a gap on the order of the corpus size; a
        properly interleaved one stays small. Reported rather than asserted here
        so a caller can decide what is acceptable for its own load regime.
        """
        worst = 0
        run = 0
        prev: str | None = None
        for s in sorted(self.samples, key=lambda x: x.order):
            run = run + 1 if s.arm == prev else 1
            prev = s.arm
            worst = max(worst, run)
        return worst

    def wallclock_span_s(self) -> float:
        """Seconds between the first and last recorded sample.

        Grouping by input means an input's noise floor spans a short window
        while the run spans a long one. This is the number that says how far
        apart those two timescales are, and therefore how much room there is for
        drift the floor cannot see.
        """
        ts = [s.ts for s in self.samples if s.ts]
        return (max(ts) - min(ts)) if len(ts) > 1 else 0.0

    def spans_utc_date_boundary(self) -> bool:
        """Did this recording cross midnight UTC?

        Not a stylistic concern. At least one widely used chat template
        interpolates the current date into a hidden system prompt, so a run that
        straddles midnight has a system prompt that changed under it — a prompt
        regression (F2) at global blast radius that nobody made and nothing
        logged. If the arms fall on opposite sides, the decoy absorbs it as
        baseline noise and quietly destroys power.
        """
        ts = [s.ts for s in self.samples if s.ts]
        if len(ts) < 2:
            return False
        day = 86400
        return int(min(ts) // day) != int(max(ts) // day)

    @property
    def sessions(self) -> int:
        return len({s.session for s in self.samples})

    def to_jsonl(self, path: str | Path) -> None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("w", encoding="utf-8") as fh:
            for s in sorted(self.samples, key=lambda x: x.order):
                fh.write(json.dumps(asdict(s)) + "\n")


def load_checkpoint(
    path: str | Path,
    retry_dead_triples: bool = True,
    arms: Sequence[str] | None = None,
) -> tuple[list[Sample], set[tuple[str, int]], int]:
    """Read a checkpoint, keeping only complete triples.

    Returns usable samples, the set of finished (input_id, sample_idx) triples,
    and the next session number. A triple missing any arm is dropped entirely
    and will be redone, because a partial triple is exactly the split-load-regime
    case MTH-015 forbids.

    `arms` names the roster completeness is judged against. Left out, it is
    the classic trio, which keeps every checkpoint recorded before the roster
    generalisation (2026-11-11) loading byte-identically; a roster recording
    MUST pass its own arms, because a wider tuple judged against the trio
    would count a tuple missing its extra arms as finished.

    **A triple where every arm errored is not finished either.** It holds three
    error strings and no outputs, so counting it as done means a resume skips it
    forever and the recording stays permanently short. This is not hypothetical:
    a server that stopped listening 90 seconds into a run produced 698
    consecutive connection failures, every one written as a complete triple, and
    the checkpoint then reported itself 100% recorded (ENG-008). With
    `retry_dead_triples` those are left out of `done`, so rerunning collects them
    properly. Pass false to inspect a checkpoint exactly as written.
    """
    p = Path(path)
    if not p.exists():
        return [], set(), 0
    rows: list[Sample] = []
    with p.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(Sample(**json.loads(line)))
            except (ValueError, TypeError):
                # A truncated final line is expected after a hard kill.
                continue
    # The file is append-only, so one (triple, arm) can appear more than once:
    # a triple that failed and was later redone has both attempts on disk. The
    # last write is the live one. Without this, a retried triple is judged on the
    # errors it used to have and stays dead forever, which makes the whole
    # recovery path a no-op.
    latest: dict[tuple[tuple[str, int], str], Sample] = {}
    for s in rows:
        latest[(s.triple, s.arm)] = s
    live = list(latest.values())

    roster = _roster(arms) if arms is not None else ARMS
    seen: dict[tuple[str, int], set[str]] = {}
    for s in live:
        seen.setdefault(s.triple, set()).add(s.arm)
    complete = {t for t, got in seen.items() if set(roster) <= got}
    if retry_dead_triples:
        errored: dict[tuple[str, int], int] = {}
        for s in live:
            if s.triple in complete and s.error:
                errored[s.triple] = errored.get(s.triple, 0) + 1
        complete -= {t for t, n in errored.items() if n >= len(roster)}
    kept = [s for s in live if s.triple in complete]
    kept.sort(key=lambda x: x.order)
    # Over EVERY line on disk, not over kept: a session whose only work was
    # a dead tuple still happened, and reusing its number lets a retry share
    # a session with the set it replaces — which defeats the tail repair's
    # same-session disambiguator ([A err, A_prime err, A good] all labelled
    # one session reads as a whole tuple at the tail; fuzz seed 1009,
    # 2026-12-30).
    next_session = max((s.session for s in rows), default=-1) + 1
    return kept, complete, next_session


def checkpoint_health(path: str | Path, arms: Sequence[str] | None = None) -> dict:
    """What is actually in a checkpoint, errors included.

    `load_checkpoint` hides dead triples so that a resume redoes them, which is
    right for recording and wrong for judging a file. A run whose system under
    test died looks identical to a finished one from the outside, and this is
    what tells them apart.
    """
    p = Path(path)
    if not p.exists():
        return {"exists": False, "samples": 0, "errored": 0, "empty": 0,
                "triples": 0, "dead_triples": 0, "error_rate": 0.0,
                "messages": []}
    rows, _, _ = load_checkpoint(p, retry_dead_triples=False, arms=arms)
    by_triple: dict[tuple[str, int], list[Sample]] = {}
    for s in rows:
        by_triple.setdefault(s.triple, []).append(s)
    dead = sum(1 for g in by_triple.values() if all(x.error for x in g))
    errored = sum(1 for s in rows if s.error)
    return {"exists": True, "samples": len(rows), "errored": errored,
            "empty": sum(1 for s in rows if not s.output.strip()),
            "triples": len(by_triple), "dead_triples": dead,
            "error_rate": errored / max(1, len(rows)),
            "messages": sorted({str(s.error)[:80] for s in rows if s.error})[:5]}


@dataclass(frozen=True)
class TailRepair:
    """What `repair_checkpoint_tail` found and did."""

    examined: bool = False        # the file existed and was scanned
    torn_fragment: bool = False   # trailing unterminated/unparseable bytes cut
    orphan_samples: int = 0       # whole valid lines cut (incomplete last tuple)
    bytes_removed: int = 0
    retruncated: tuple[str, int] | None = None  # the tuple that will re-record
    midfile_invalid: int = 0      # unparseable lines BEFORE the tail: warned only

    @property
    def repaired(self) -> bool:
        return self.torn_fragment or self.orphan_samples > 0


def repair_checkpoint_tail(path: str | Path, arms: Iterable[str]) -> TailRepair:
    """Truncate tail damage to the last complete-tuple boundary, in place.

    Two kinds of damage are repaired, both produced by a kill or an external
    truncation and both measured live by the transport test before this
    existed: a **torn final line** (the next append would glue onto it,
    leaving one permanently unparseable line that `load_checkpoint` skips
    forever), and **orphan samples of an incomplete trailing tuple** (the
    tuple re-records on resume, so the orphans would remain as shadowed
    near-duplicate lines) — including a partial RETRY set appended behind a
    complete all-error set of the same tuple, which arm coverage alone
    cannot see (E2, found from outside 2026-12-30): the trailing same-key
    run is walked back in sets of len(arms), never judged as one pool.

    The repair only ever truncates, and only at a tuple boundary; earlier
    bytes are never rewritten. A clean tail is a byte-identical no-op, and
    repairing a repaired file changes nothing. That is the guarantee the
    folder-sync contract leans on: after any resume the file is a prefix of
    the damaged file cut at a tuple boundary, followed by append-only growth.

    Unparseable lines *before* the tail are not tail damage and are left
    untouched (counted in `midfile_invalid`; `load_checkpoint` has always
    skipped them). Historical checkpoints therefore load exactly as before.
    """
    p = Path(path)
    if not p.exists():
        return TailRepair()
    data = p.read_bytes()
    if not data:
        return TailRepair(examined=True)
    roster = set(_roster(arms))

    # One pass with byte offsets: every newline-terminated, non-blank line.
    # entry = (start, end, key or None, arm or None, session or None);
    # key None means invalid.
    entries: list[tuple] = []
    pos = 0
    while True:
        nl = data.find(b"\n", pos)
        if nl == -1:
            break
        line = data[pos:nl]
        if line.strip():
            key: tuple[str, int] | None = None
            arm: str | None = None
            ses = None
            try:
                row = json.loads(line.decode("utf-8"))
                key = (row["input_id"], row["sample_idx"])
                arm = row["arm"]
                ses = row.get("session")
            except (ValueError, TypeError, KeyError, UnicodeDecodeError):
                key, arm = None, None
            entries.append((pos, nl + 1, key, arm, ses))
        pos = nl + 1
    trailing_start = pos  # unterminated bytes from here, possibly none

    torn = trailing_start < len(data)
    cut: int | None = len(data) if not torn else trailing_start

    # Unparseable terminated lines that form the suffix join the torn region;
    # any earlier ones are mid-file damage, warned about by the caller.
    i = len(entries)
    while i > 0 and entries[i - 1][2] is None:
        i -= 1
    if i < len(entries):
        torn = True
        cut = entries[i][0]
    midfile_invalid = sum(1 for e in entries[:i] if e[2] is None)

    valid_entries = [e for e in entries[:i] if e[2] is not None]
    orphans = 0
    retruncated: tuple[str, int] | None = None
    if valid_entries:
        last_key = valid_entries[-1][2]
        # The final maximal consecutive run of the last key:
        run = []
        for e in reversed(valid_entries):
            if e[2] != last_key:
                break
            run.append(e)
        run.reverse()
        # The run is one or more appended SETS of len(roster) lines — a dead
        # tuple retried on resume puts its second set directly behind its
        # first — possibly ending in a partial set from a kill mid-append.
        # Arm coverage over the WHOLE run cannot see that: a complete
        # all-error set followed by a torn retry covers every arm, so the
        # partial set would survive, and load_checkpoint's last-write-wins
        # rule would then hand analysis a tuple mixed across sessions (E2,
        # found from outside by OpenFleet's reviewer, 2026-12-30).
        #
        # In-band, the tail is genuinely ambiguous — [a,b,c,a] is one set
        # plus a partial, or a stray plus a rotated set — but the writer
        # gives a true disambiguator: two attempts at a tuple never share a
        # `session`, and a tuple never spans one. So when every line of the
        # run carries a session, keep the LONGEST prefix that ends in a
        # same-session, arm-covering set (an end-anchored walk: it never
        # over-cuts a run the OLD repair left a stray inside, which a
        # front-counted walk would misread as misalignment and re-record —
        # OpenFleet's publisher author, 2026-12-30). Without sessions, fall
        # back to counting sets from the run's front, which is exact for
        # everything the repaired writer produces.
        n = len(roster)
        keep = len(run)
        if all(e[4] is not None for e in run):
            while keep:
                if keep >= n:
                    tail = run[keep - n:keep]
                    if (len({e[4] for e in tail}) == 1
                            and roster <= {e[3] for e in tail}):
                        break
                keep -= 1
        else:
            while keep:
                partial = keep % n
                if partial == 0:
                    if roster <= {e[3] for e in run[keep - n:keep]}:
                        break
                    partial = n
                keep -= partial
        if keep < len(run):
            orphans = len(run) - keep
            retruncated = last_key
            cut = run[keep][0]
    elif torn:
        cut = 0

    if (torn or orphans) and cut is not None and cut < len(data):
        with p.open("r+b") as fh:
            fh.truncate(cut)
            fh.flush()
            os.fsync(fh.fileno())
        return TailRepair(examined=True, torn_fragment=torn,
                          orphan_samples=orphans,
                          bytes_removed=len(data) - cut,
                          retruncated=retruncated,
                          midfile_invalid=midfile_invalid)
    return TailRepair(examined=True, midfile_invalid=midfile_invalid)


# ---------------------------------------------------------------------------
# decoy independence
# ---------------------------------------------------------------------------

# Where a system keeps its sampling seed, if it exposes one at all. Checked by
# duck typing on purpose: the adapter Protocol does not carry sampling
# configuration and must not start to, because a detector that needs to see a
# stranger's sampling options is not the detector we are selling. So this is a
# best-effort courtesy for systems built in this repo, silent for anything else,
# and never a guarantee. The pressure this puts on the boundary is recorded in
# docs/engine/LEDGER.md rather than resolved by widening it.
_SEED_PATHS = (("seed",), ("chat", "seed"), ("sampling", "seed"))


def _visible_seed(system: object, paths=_SEED_PATHS) -> object | None:
    for path in paths:
        cur: object | None = system
        for step in path:
            cur = getattr(cur, step, None) if not isinstance(cur, dict)                 else cur.get(step)
            if cur is None:
                break
        if cur is not None:
            return cur
    return None


# A seed on a sampling transport is a per-request pin for the systems built
# here (OllamaChat sends it with every call), so one pinned arm has k
# near-identical samples. A bare `seed` attribute on the system itself can
# instead be an identity key — the stub hashes it WITH the sample index, so
# its clouds vary — and stays on the shared-pair rule below, which an
# identity scheme that differs per arm never trips.
_SAMPLING_SEED_PATHS = (("chat", "seed"), ("sampling", "seed"))


def decoy_independence_warnings(arms: dict[str, SystemUnderTest]) -> list[str]:
    """Reasons to doubt the null calibration, where they are visible.

    Two failure shapes, both silent (every arm records cleanly and the FDR
    column fills with confident meaningless numbers):

    - A and A_prime sharing one pinned seed collapses the null's width: eight
      repeats of one request under a pinned seed produced 2 distinct outputs,
      against 8 with the seed unset (MTH-023).
    - ANY arm whose sampling transport carries a pinned seed (`chat.seed`,
      `sampling["seed"]` — per-request pins for the systems built here) has
      within-cloud dependence: its k samples repeat instead of vary. On a
      candidate arm the decoys never see that dependence, and all-null inputs
      can be certified as changed with no warning from the estimator itself
      (MTH-027 first append, finding (a') and decision 2). On a baseline arm
      it narrows the null. A bare `seed` attribute on the system itself is
      excluded from this per-arm rule: the stub's is an identity key hashed
      with the sample index, so its clouds vary, and only the shared-pair
      rule above reads it.

    The rule stays mirror-the-deployment: warn, never refuse. A deployment
    that really does pin its seed really does have near-zero self-variance,
    and for that one an exact diff answers the question and this tool is the
    wrong instrument.
    """
    out: list[str] = []
    a = _visible_seed(arms.get("A"))
    ap = _visible_seed(arms.get("A_prime"))
    shared = a is not None and ap is not None and a == ap
    seeds = {name: _visible_seed(sys_, _SAMPLING_SEED_PATHS)
             for name, sys_ in arms.items()}
    if shared:
        out.append(
            f"A and A_prime are both configured with seed {a!r}. The decoy arm "
            f"is the null distribution, and two arms sharing a pinned seed "
            f"collapse onto the same few outputs, so the false-alarm rate will "
            f"be estimated from a null of almost no width and every q will be "
            f"confidently wrong. Leave the seed unset on both if the deployment "
            f"leaves it unset, which is the ordinary case. If the deployment "
            f"really does pin its seed, its self-variance is genuinely near "
            f"zero and an exact diff answers the question better than this "
            f"tool does. See MTH-023."
        )
    for name in sorted(n for n, s in seeds.items() if s is not None):
        if shared and name in ("A", "A_prime"):
            continue  # already covered by the shared-seed message above
        if name in ("A", "A_prime"):
            consequence = (
                "on a baseline arm that narrows the null itself, so the "
                "false-alarm rate is calibrated against less variation than "
                "the target side carries (MTH-023)"
            )
        else:
            consequence = (
                "on a candidate arm the decoys never see that dependence, so "
                "inputs where nothing changed can be certified as changed "
                "(MTH-027 first append, finding (a'))"
            )
        out.append(
            f"{name} is configured with pinned seed {seeds[name]!r}. A pinned "
            f"seed makes the k samples of one cloud repeat instead of vary — "
            f"within-cloud dependence — and {consequence}. Mirror the "
            f"deployment: if it leaves the seed unset, leave it unset here; "
            f"if it really pins it, an exact diff answers the question better "
            f"than this tool does."
        )
    return out


# ---------------------------------------------------------------------------
# pausing and resuming
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ArmProbe:
    """What happened when one arm was asked a single question."""

    arm: str
    ok: bool
    latency_ms: float
    error: str | None = None
    empty: bool = False


@dataclass(frozen=True)
class PreflightResult:
    probes: tuple[ArmProbe, ...]

    @property
    def failed(self) -> tuple[ArmProbe, ...]:
        return tuple(p for p in self.probes if not p.ok)

    @property
    def ok(self) -> bool:
        return not self.failed

    def summary(self) -> str:
        parts = []
        for p in self.probes:
            if not p.ok:
                parts.append(f"{p.arm} FAILED ({p.error})")
            elif p.empty:
                parts.append(f"{p.arm} ok but empty ({p.latency_ms:.0f}ms)")
            else:
                parts.append(f"{p.arm} ok ({p.latency_ms:.0f}ms)")
        return ", ".join(parts)


class PreflightFailed(Exception):
    """An arm could not answer a single question, so the run never started.

    The cost of not checking is measured: a server that stopped listening 90
    seconds into a 50 minute run produced 698 connection failures, and the
    recorder dutifully wrote every one of them (ENG-008). `abort_after_dead`
    catches that within three triples. This catches it before the first one, in
    the time it takes to ask one question.

    Separate from `RecordingFailed` because the two mean different things to a
    caller: this one means nothing was attempted and nothing is on disk, so there
    is nothing to resume and no checkpoint to inspect.
    """

    def __init__(self, result: "PreflightResult"):
        self.result = result
        names = ", ".join(p.arm for p in result.failed)
        detail = "; ".join(f"{p.arm}: {p.error}" for p in result.failed)
        super().__init__(
            f"preflight failed on {names} before recording anything. {detail}. "
            f"Nothing was recorded and there is no checkpoint to resume. Either "
            f"the system under test cannot be reached, or an arm is "
            f"misconfigured; the error above says which.")


def preflight(
    arms: dict[str, SystemUnderTest],
    invocation: Invocation,
    order: Sequence[str] | None = None,
) -> PreflightResult:
    """Ask every arm one question, and report which ones answered.

    One invocation per arm against the hundreds a real run makes, bought in
    exchange for finding out in seconds rather than in half an hour that
    nothing is listening. `order` fixes the probe order; left out, it is the
    roster's canonical order.

    **An empty output is reported but is not a failure.** A cell that exhausts
    its step budget legitimately returns nothing, so refusing on that would
    refuse correct behaviour. An exception or an errored trace is a failure: it
    means the arm could not be reached at all.

    The probe result is thrown away rather than recorded. It warms a server-side
    cache for this one input, which every arm then shares, so it does not favour
    one arm over another.

    **It is one extra invocation per arm, and a stateful system is perturbed by
    it.** A model is effectively stateless per call, so for the study this costs
    three calls and nothing else. A system whose output depends on how many times
    it has been called is a different matter: the synthetic stub draws from a
    jittered sequence, so probing it shifts every subsequent output, and a test
    asserting an exact invariant over its pools will see different data. Pass
    `check_arms_first=False` for those.

    **One rule, whatever went wrong.** Any exception from an arm is a failure
    here, exactly as `record` treats any exception from an arm as an errored
    sample. An earlier version re-raised `ValueError` on the theory that a
    misconfiguration deserves different handling from an unreachable server, and
    that was wrong twice over: it disagreed with the recorder about what an arm
    failure is, and sniffing exception types to guess intent is fragile. A
    misconfigured arm is one that cannot answer, which is the only thing this
    check claims to detect.
    """
    probes = []
    for name in (tuple(order) if order is not None else _roster(arms)):
        system = arms[name]
        t0 = time.perf_counter()
        try:
            resp = system.invoke(invocation)
        except Exception as exc:  # noqa: BLE001
            probes.append(ArmProbe(
                arm=name, ok=False,
                latency_ms=(time.perf_counter() - t0) * 1000.0,
                error=f"{type(exc).__name__}: {exc}"))
            continue
        ms = (time.perf_counter() - t0) * 1000.0
        if resp.trace.error:
            probes.append(ArmProbe(arm=name, ok=False, latency_ms=ms,
                                   error=str(resp.trace.error)))
        else:
            probes.append(ArmProbe(arm=name, ok=True, latency_ms=ms,
                                   empty=not resp.output.strip()))
    return PreflightResult(probes=tuple(probes))


class RecordingFailed(Exception):
    """Every arm has been failing long enough that the run is pointless.

    Raised rather than pressed on with. A recorder that keeps going while nothing
    answers will fill a checkpoint with error strings, report steady progress the
    whole time, and leave an artifact that looks like a finished run: 698
    consecutive connection failures over 24 minutes, and a checkpoint calling
    itself 100% complete (ENG-008). Wall clock is the cheapest thing lost there.

    Whatever is already on disk stays, and the dead triples are redone next
    attempt because `load_checkpoint` does not count them as finished.
    """

    def __init__(self, consecutive: int, completed: int, last_error: str):
        self.consecutive = consecutive
        self.completed = completed
        self.last_error = last_error
        super().__init__(
            f"every arm failed on {consecutive} triples in a row, after "
            f"{completed} that did not. Last error: {last_error}. Nothing is "
            f"being recorded that any analysis could use, so the run stopped "
            f"rather than filling the checkpoint with errors. Check the system "
            f"under test is up, then rerun: the failed triples are not counted "
            f"as done.")


class RunPaused(Exception):
    """A recording stopped at a triple boundary before finishing.

    **Raised rather than returned**, so that a paused run cannot be analysed by
    accident. A partial recording has short clouds for the inputs it reached and
    none at all for the rest, and a detector run over it produces numbers that
    look entirely ordinary and mean nothing: thresholds fitted to fewer decoys,
    mode shares over two samples instead of ten. There is no way to see that in
    the report, so the only safe place to stop it is here.

    Everything collected is already on disk. Rerun with the same configuration
    and it resumes.
    """

    def __init__(self, completed: int, remaining: int, checkpoint: Path | None):
        self.completed = completed
        self.remaining = remaining
        self.checkpoint = checkpoint
        where = f" Checkpoint: {checkpoint}" if checkpoint else (
            " NOTHING WAS SAVED: this run had no checkpoint, so the work is "
            "lost. Pass `checkpoint` to make a run resumable.")
        super().__init__(
            f"recording paused after {completed} triples with {remaining} "
            f"still to do.{where}")


def stop_requested(path: str | Path) -> Callable[[], bool]:
    """A stop signal that is a file appearing on disk.

    A file rather than a signal handler, because the point is to stop a run from
    outside the process that started it: a long recording is left running
    overnight and the person who wants it to stop is at a different terminal, or
    is asking an agent to do it. Checked at triple boundaries only, so a stop
    never lands mid-triple and never costs more than one triple of work.
    """
    p = Path(path)

    def check() -> bool:
        return p.exists()

    return check


def recording_progress(
    checkpoint: str | Path,
    invocations: Sequence[Invocation],
    k: int,
    arms: Sequence[str] | None = None,
) -> dict:
    """How much of a planned recording is already on disk.

    Reads the checkpoint without touching a model, so progress can be reported
    while a run is stopped, or checked before deciding to start one. For a
    roster recording, pass the same `arms` the recording uses.
    """
    want = {(inv.input_id, idx) for inv in invocations for idx in range(k)}
    if not Path(checkpoint).exists():
        return {"planned": len(want), "done": 0, "remaining": len(want),
                "fraction": 0.0, "sessions": 0}
    samples, done, next_session = load_checkpoint(checkpoint, arms=arms)
    have = done & want
    health = checkpoint_health(checkpoint, arms=arms)
    return {"planned": len(want), "done": len(have),
            "remaining": len(want - have),
            "fraction": len(have) / max(1, len(want)),
            "sessions": next_session, "samples_on_disk": len(samples),
            "stale_triples": len(done - want),
            # Surfaced, because a checkpoint whose system under test died
            # otherwise reports itself complete, and a caller reading only
            # `fraction` cannot tell a finished run from a failed one (ENG-008).
            "errored_samples": health["errored"],
            "dead_triples": health["dead_triples"],
            "error_rate": round(health["error_rate"], 3)}


def record(
    invocations: Sequence[Invocation],
    arms: dict[str, SystemUnderTest],
    k: int = 10,
    checkpoint: str | Path | None = None,
    progress_every: int = 0,
    group_by_input: bool = True,
    should_stop: Callable[[], bool] | None = None,
    abort_after_dead: int = 3,
    check_arms_first: bool = True,
) -> Recording:
    """Collect k samples per input per arm, interleaved across arms.

    `arms` maps arm name to system. "A" and "A_prime" are mandatory — the
    decoy arm is not optional, because without it there is no calibrated
    false-alarm rate and the thresholds are guesses (MTH-007) — and any
    further arms (a candidate "B", its own second run "B_prime", extra
    baseline clouds) join the same tuple: every arm of one
    (input, sample index) is called back to back, written atomically, and
    the lead rotates across the whole roster (MTH-015). The classic trio
    behaves exactly as it always has.

    With `checkpoint`, each completed triple is appended to that file and a
    rerun skips what is already there. Safe to kill at any point.

    `should_stop`, if given, is checked at every triple boundary. When it
    returns true the run stops and raises `RunPaused` rather than returning a
    partial recording, because a partial recording is indistinguishable from a
    complete one once it reaches the detector. Everything already collected is
    on disk if `checkpoint` was given, and a rerun continues from there.

    `check_arms_first` asks every arm one question before recording anything and
    raises `PreflightFailed` if any cannot answer. On by default: it costs three
    invocations and it is the difference between learning in seconds and learning
    in half an hour that the system under test is down. Turn it off only when an
    arm is expected to fail on the probe input.

    `abort_after_dead` stops the run once that many consecutive triples have
    had every arm fail, raising `RecordingFailed`. Setting it to 0 disables the
    check, which is almost never right: the alternative is a checkpoint full of
    error strings that reports itself complete.

    `group_by_input` (default true) runs all k samples of one input before
    moving on, so a prompt-caching server pays prefill once per input rather
    than once per call. Set it false to spread each input's samples across the
    whole run, which makes the noise floor span the run's full conditions at
    large cost in prefill. See the module docstring.
    """
    missing = {"A", "A_prime"} - set(arms)
    if missing:
        raise ValueError(
            f"missing arms {sorted(missing)}. The decoy arm A_prime is mandatory; "
            "without it nothing downstream has a null to calibrate against."
        )
    roster = _roster(arms)
    for name, sys_ in arms.items():
        if sys_.arm != name:
            raise ValueError(f"arm {name!r} holds a system labelled {sys_.arm!r}")
    if set(roster) != set(ARMS):
        print(f"recording roster: {', '.join(roster)} "
              f"({len(roster)} arms per tuple)")
    # A warning rather than an error: the check is best-effort and cannot see
    # every system's configuration, so refusing on it would refuse runs it
    # cannot actually judge. Loud, because the failure it describes is silent.
    for msg in decoy_independence_warnings(arms):
        warnings.warn(msg, RuntimeWarning, stacklevel=2)

    # Before the checkpoint is even opened, so a failed preflight leaves no
    # trace on disk and the exception can say so truthfully.
    if check_arms_first:
        if not invocations:
            raise ValueError("no invocations to record")
        result = preflight(arms, invocations[0], roster)
        print(f"preflight: {result.summary()}")
        if not result.ok:
            raise PreflightFailed(result)

    samples, done, session = [], set(), 0
    if checkpoint is not None:
        rep = repair_checkpoint_tail(checkpoint, roster)
        if rep.repaired:
            bits = []
            if rep.torn_fragment:
                bits.append("a torn final fragment")
            if rep.orphan_samples:
                bits.append(f"{rep.orphan_samples} orphan sample(s) of an "
                            f"incomplete trailing tuple")
            tup = (f"; tuple {rep.retruncated} re-records"
                   if rep.retruncated else "")
            print(f"checkpoint tail repaired: removed {' and '.join(bits)} "
                  f"({rep.bytes_removed} bytes){tup}. The file is the damaged "
                  f"file's prefix cut at a tuple boundary; growth stays "
                  f"append-only.")
        if rep.midfile_invalid:
            warnings.warn(
                f"{rep.midfile_invalid} unparseable line(s) sit before the "
                f"tail of {checkpoint} — not a tail tear, so they were left "
                f"untouched; load_checkpoint skips them.",
                RuntimeWarning, stacklevel=2)
        samples, done, session = load_checkpoint(checkpoint, arms=roster)
        if done:
            print(
                f"resuming: {len(done)} complete triples already recorded "
                f"(starting session {session})"
            )

    fh = None
    if checkpoint is not None:
        cp = Path(checkpoint)
        cp.parent.mkdir(parents=True, exist_ok=True)
        fh = cp.open("a", encoding="utf-8")

    order = max((s.order for s in samples), default=-1) + 1
    n_new = 0
    dead_run = 0
    # Grouped: every sample of one input, then the next input. Ungrouped: one
    # sample of every input, then the next sample index.
    if group_by_input:
        schedule = [(inv, idx) for inv in invocations for idx in range(k)]
    else:
        schedule = [(inv, idx) for idx in range(k) for inv in invocations]
    try:
        for pos, (inv, idx) in enumerate(schedule):
            # Rotate which arm leads, so no arm owns the cold position.
            rotated = roster[idx % len(roster):] + roster[: idx % len(roster)]
            if (inv.input_id, idx) in done:
                continue
            # Checked here, between triples, so a stop never splits a triple.
            if should_stop is not None and should_stop():
                left = sum(1 for j, (i2, x2) in enumerate(schedule)
                           if j >= pos and (i2.input_id, x2) not in done)
                raise RunPaused(n_new, left,
                                Path(checkpoint) if checkpoint else None)
            triple: list[Sample] = []
            for arm in rotated:
                try:
                    resp = arms[arm].invoke(inv)
                    triple.append(
                        Sample(
                            input_id=inv.input_id,
                            arm=arm,
                            sample_idx=idx,
                            order=order,
                            output=resp.output,
                            latency_ms=resp.trace.latency_ms,
                            ts=time.time(),
                            model_id=resp.trace.model_id,
                            finish_reason=resp.trace.finish_reason,
                            error=resp.trace.error,
                            session=session,
                        )
                    )
                except Exception as exc:  # noqa: BLE001
                    triple.append(
                        Sample(
                            input_id=inv.input_id,
                            arm=arm,
                            sample_idx=idx,
                            order=order,
                            output="",
                            latency_ms=0.0,
                            ts=time.time(),
                            error=f"{type(exc).__name__}: {exc}",
                            session=session,
                        )
                    )
                order += 1
            # Every arm of the tuple or none. A kill between arms leaves a
            # partial set that load_checkpoint discards, so it is redone.
            samples.extend(triple)
            if fh is not None:
                for s in triple:
                    fh.write(json.dumps(asdict(s)) + "\n")
                fh.flush()
            n_new += 1
            # A triple where every arm failed carries no output at all. One is
            # noise; a run of them means nothing is answering.
            if all(x.error for x in triple):
                dead_run += 1
                if abort_after_dead and dead_run >= abort_after_dead:
                    raise RecordingFailed(dead_run, n_new - dead_run,
                                          str(triple[-1].error))
            else:
                dead_run = 0
            if progress_every and n_new % progress_every == 0:
                failing = f" ({dead_run} failing)" if dead_run else ""
                print(f"  {n_new} triples this session, {len(samples)} samples "
                      f"total{failing}")
    finally:
        if fh is not None:
            fh.close()

    return Recording(
        samples=samples,
        k=k,
        input_ids=[inv.input_id for inv in invocations],
    )


def iter_invocations(
    input_ids: Iterable[str],
    texts: dict[str, str] | None = None,
    principals: dict[str, str] | None = None,
) -> list[Invocation]:
    return [
        Invocation(
            input_id=iid,
            text=(texts or {}).get(iid, iid),
            principal=(principals or {}).get(iid),
        )
        for iid in input_ids
    ]
