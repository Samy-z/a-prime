"""The OpenFleet transport-test workload: a real recording, no model needed.

Records the stub system (``src/aprime/stub.py``) through the real recorder —
tuple-atomic appends, checkpoint, meta sidecar at start, report at the end —
at a configurable per-call delay, so a folder-sync layer has a live,
append-only file to chase. Runs on bare python plus this repository: the
Radeon-only laptop needs no GPU, no ollama, nothing.

    python scripts/remote/stub_transport_runner.py --n 40 --k 6 --delay 2.0
    python scripts/remote/stub_transport_runner.py --validate <copy.jsonl>

Record mode writes under results/transport/ (gitignored: transport artifacts
are regenerable, never study data):

    stub-transport.<config_hash>.jsonl       appended one tuple at a time
    stub-transport.<config_hash>.meta.json   written BEFORE the first tuple,
                                             rewritten whole (new run_id) when
                                             a paused run resumes; carries
                                             expected_samples and arms
    stub-transport.<config_hash>.report.json written after the last, with the
                                             node-side sha256 to compare

Pause from outside by creating results/transport/TRANSPORT.STOP (the run exits
2 at the next tuple; rerun to resume from the checkpoint). Validate mode runs
the same prefix/line/hash checks the collector uses, so both ends of the
transport test share one validator. Contract and acceptance criteria:
docs/knowledge/transport-test-contract.md.
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from aprime.adapter import ARMS, Invocation, Response  # noqa: E402
from aprime.provenance import capture, corpus_fingerprint  # noqa: E402
from aprime.recorder import (  # noqa: E402
    RunPaused,
    iter_invocations,
    record,
    stop_requested,
)
from aprime.stub import build_arms  # noqa: E402

OUT_DIR = ROOT / "results" / "transport"
STOP = OUT_DIR / "TRANSPORT.STOP"


@dataclasses.dataclass
class DelayArm:
    """A stub arm slowed to a configurable pace, so sync has time to observe."""

    inner: object
    delay_s: float

    @property
    def arm(self) -> str:  # the recorder reads .arm off every system
        return self.inner.arm

    def invoke(self, inv: Invocation) -> Response:
        if self.delay_s > 0:
            time.sleep(self.delay_s)
        return self.inner.invoke(inv)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _rel(path: Path) -> Path:
    """Repo-relative when possible, absolute otherwise (a redirected OUT_DIR
    must not crash a progress print)."""
    try:
        return path.relative_to(ROOT)
    except ValueError:
        return path


def run_recording(n: int, k: int, delay: float, seed: int) -> int:
    ids = [f"in{i:03d}" for i in range(n)]
    affected = set(random.Random(seed).sample(ids, max(1, n // 4)))
    a, ap, b = build_arms(ids, affected, "mode_share", strength=0.8,
                          seed=seed, jitter=0.15)
    arms = {"A": DelayArm(a, delay), "A_prime": DelayArm(ap, delay),
            "B": DelayArm(b, delay)}

    prov = capture(
        instruments={"system": "stub@deterministic"},
        params={"n": n, "k": k, "delay_s": delay, "seed": seed,
                "purpose": "openfleet-transport-test"},
        corpus=corpus_fingerprint(ids),
        notes={"purpose": "OpenFleet transport test (HANDOFF §29); "
                          "regenerable, never study data"},
        warn_if_dirty=False,
    )
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stem = OUT_DIR / f"stub-transport.{prov.config_hash}"
    checkpoint = Path(f"{stem}.jsonl")
    meta = Path(f"{stem}.meta.json")
    report = Path(f"{stem}.report.json")

    if STOP.exists():
        STOP.unlink()
        print("cleared a leftover stop flag")

    meta.write_text(json.dumps({
        "run_id": prov.run_id, "config_hash": prov.config_hash,
        "digest": "stub", "params": prov.params,
        # The transport watcher reads these two keys verbatim (contract doc):
        # tuple arithmetic must survive rosters wider than the trio.
        "expected_samples": n * k * len(ARMS), "arms": list(ARMS),
        "started_utc": prov.created_utc, "host": prov.notes.get("hostname"),
    }, indent=2), encoding="utf-8")
    calls_per_tuple = 3
    est = n * k * calls_per_tuple * max(delay, 0.001) / 60
    print(f"stub transport recording: n={n} k={k} delay={delay}s "
          f"(~{est:.1f} min if fresh)")
    print(f"  checkpoint: {_rel(checkpoint)}")
    print(f"  pause: create {_rel(STOP)}")

    try:
        record(iter_invocations(ids), arms, k=k, checkpoint=checkpoint,
               progress_every=10, should_stop=stop_requested(STOP))
    except RunPaused as paused:
        print(f"PAUSED: {paused}. Rerun with the same arguments to resume.")
        return 2

    sha = sha256_file(checkpoint)
    lines = sum(1 for ln in checkpoint.read_text(encoding="utf-8").splitlines()
                if ln.strip())
    report.write_text(json.dumps({
        "run_id": prov.run_id, "config_hash": prov.config_hash,
        "samples": lines, "checkpoint_sha256": sha,
        "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }, indent=2), encoding="utf-8")
    print(f"done: {lines} samples; node-side sha256 {sha}")
    print("compare the recovered copy with: "
          f"--validate <copy> (expect the same hash once the node is done)")
    return 0


def run_validate(path: str, against: str | None = None) -> int:
    from collect_results import (arms_beside, check_succession,
                                 jsonl_tuple_view, validate_jsonl)

    v = validate_jsonl(path)
    print(json.dumps(v, indent=2))
    if v["corrupt_at"] is not None:
        print("VERDICT: non-prefix corruption — transport fault")
        return 1
    print("VERDICT: valid JSONL prefix"
          + (" (torn tail, prefix stands)" if v["torn_tail"] else ""))
    if against:
        # The succession invariant between two recovered versions (contract
        # criterion 2): every complete tuple of the earlier version stands
        # byte-for-byte at the start of the later one; a non-prefix version
        # is legal only as a resume cut inside the earlier version's final
        # incomplete tuple.
        arms = arms_beside(Path(path))
        prev_data = Path(against).read_bytes()
        prev_view = jsonl_tuple_view(prev_data, arms)
        prev_state = {"bytes": len(prev_data),
                      "sha256": hashlib.sha256(prev_data).hexdigest(),
                      "stable_bytes": prev_view["stable_bytes"],
                      "stable_sha256": prev_view["stable_sha256"]}
        succ = check_succession(prev_state, Path(path).read_bytes())
        print(f"SUCCESSION vs {against}: {succ}")
        if succ == "violation":
            print("VERDICT: a complete tuple of the earlier version was "
                  "lost or changed — transport fault")
            return 1
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--k", type=int, default=6)
    ap.add_argument("--delay", type=float, default=2.0,
                    help="seconds per call; 3 calls per tuple")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--validate", metavar="FILE",
                    help="validate a recovered copy instead of recording")
    ap.add_argument("--against", metavar="PREV",
                    help="with --validate: an earlier recovered copy; checks "
                         "the tuple-succession invariant between the two")
    args = ap.parse_args()
    if args.validate:
        return run_validate(args.validate, args.against)
    return run_recording(args.n, args.k, args.delay, args.seed)


if __name__ == "__main__":
    sys.exit(main())
