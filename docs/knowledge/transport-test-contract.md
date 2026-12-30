# The transport-test contract — a-prime × OpenFleet

Written 2026-12-29 for OpenFleet's lead session, to be readable cold from
GitHub with no other context. Scope and hygiene come from this repository's
HANDOFF §29: **a-prime supplies the workload and this acceptance contract;
OpenFleet owns the test harness and its results, in OpenFleet's own
repository.** If the test passes, a-prime records one line in its knowledge
layer saying the contract held — nothing else crosses over.

**Status — phase 1 HELD (2026-12-29).** The contract was exercised on two
physical machines by the orchestrator's own harness, with a kill-and-resume
and an injected torn write, and this repository's validator independently
confirmed the recovered copy (720 of 720 samples, 240 complete tuples, zero
corruption, end-state hash equal); both verdicts agreed on all six
criteria. **Phase 2 HELD (2026-12-30).** The owner directed phase 2 to
record on the Omen, so the roles swapped: phase 1 recorded on the weak node
and recovered on the Omen; phase 2 recorded on the Omen (where the GPU and
the model server are) and the other node recovered. The swap is legitimate
because nothing in this contract distinguishes the trusted side. The run:
phi4-mini fully on GPU (33/33 layers), 40 inputs × k=10 × 3 arms = 1200
samples in 400 tuples, 02:56–03:21 local, two hard kills inside model calls
(at 303 and 963 lines) and one STOP-flag pause (effect at 663 = flag at 660
plus the documented one in-flight tuple), three resumes, exit 0. The
recovering side observed 81 versions in 6,034 looks, none torn, 400 of 400
tuples arriving, nothing twice, nothing missing; staleness longest 45.3 s,
median 15.8 s, bound 60 s, no network drop. End-state sha256 agreed at five
measurement points across both machines (recorder, receiver, returned
archive, and this repository's independent checks of the live originals and
the recovered copy: f86f9da6…fecbb for the 814,097-byte checkpoint); this
repository's validator and census found 0 unparseable lines, 0 errored
samples, 0 duplicate live tuples, and session boundaries exactly at the
choreographed cuts. Two recorded limits: (1) both hard kills landed with
the file at a tuple boundary, so the tail-repair path ran live only in
phase 1 (by injection) — with this recorder a kill lands mid-call almost
surely, since the torn window is the per-tuple flush itself, so only
injection can exercise it live and the path stays covered by phase 1 plus
its pinned unit tests; (2) staleness ran longer than phase 1 (45.3 vs
31.0 s max), cause unrecorded — the piece-publisher margin math now counts
on 50 s worst-case at 15 s cadence, 10 s under the bound.

## What the test establishes

a-prime records long GPU/CPU jobs as **append-only checkpoints** and must be
able to run them on remote nodes while the trusted machine recovers outputs
continuously (MTH-028: results are *pulled*; nodes hold no credentials). The
test establishes that OpenFleet's folder synchronisation recovers such a
recording **step by step, without corrupting it**, between two machines —
planned: the owner's Omen and an old Radeon-only laptop, LAN first, VPN when
OpenFleet ships it.

## The workload (provided by a-prime, zero install burden)

```
git clone https://github.com/Samy-z/a-prime.git && cd a-prime
python scripts/remote/stub_transport_runner.py --n 40 --k 6 --delay 2.0
```

No GPU, no model server, **no packages**: the stub path runs on a bare
Python 3 interpreter (verified with site-packages disabled), so the Radeon
laptop needs only Python and this repository. The venv and
`requirements.txt` install is for real cells (phase 2 and study work), not
for this workload. With `--delay 2.0` the run appends for roughly 24
minutes. It writes, under `results/transport/`:

| file | appears | behaviour |
|---|---|---|
| `stub-transport.<hash>.meta.json` | **before** the first tuple | rewritten whole, with a new `run_id`, at every start and resume; carries `expected_samples` (number) and `arms` (list of arm names) — read those keys verbatim for tuple arithmetic, never compute `n × k × 3` |
| `stub-transport.<hash>.jsonl` | first tuple onward | **appended one tuple (one JSON line per arm) at a time**, roughly every `arms × delay` seconds |
| `stub-transport.<hash>.report.json` | after the last tuple | written once; carries the node-side `checkpoint_sha256` |

Pausing mid-run (create `results/transport/TRANSPORT.STOP`) exits cleanly at a
tuple boundary; rerunning the same command resumes from the checkpoint. Both
ends validate any copy with one shared tool:

```
python scripts/remote/stub_transport_runner.py --validate <path/to/copy.jsonl>
```

## Acceptance criteria (all six must hold)

1. **Valid prefix at every instant.** Any recovered copy, sampled at any
   moment while the node records, is valid JSONL except at most one torn
   final line (a partial append caught in flight). A parse failure anywhere
   *before* the final line is non-prefix corruption and fails the test.
2. **Tuple succession, not line counts.** No complete tuple is ever lost or
   changed: **every complete tuple of an earlier recovered version stands
   byte-for-byte at the start of every later one.** Raw line counts carry no
   rule — a resume cut that falls between two syncs can legitimately show 7
   lines and then 9 lines whose seventh line differs, so neither version is
   a line-level prefix of the other. A later version that does not begin
   with the whole earlier version is legal only as a **resume cut**: the
   divergence point sits inside the earlier version's final *incomplete*
   tuple (or torn tail), which is exactly and only what the recorder's tail
   repair produces (see the guarantee below). The reference check is
   `scripts/remote/stub_transport_runner.py --validate NEW --against PREV`,
   and `collect_results.py` applies the same rule between consecutive pulls.
3. **Kill-and-resume converges.** Kill the runner mid-run on the node, let
   sync settle, rerun the same command, let it finish: the recovered copy
   ends with zero missing tuples and zero duplicate **live** tuples, live as
   `load_checkpoint` reads them — the last write per (tuple, arm) wins. A
   tuple whose every arm errored is legitimately re-recorded and the raw
   file keeps the superseded attempt (a committed study checkpoint documents
   exactly this), so raw-line duplicate counting is wrong by design.
4. **End-state equality.** When the node is done, the recovered
   `.jsonl`'s sha256 equals the node-side hash printed by the runner and
   stored in `report.json`.
5. **Sidecars arrive.** `meta.json` is recovered before or with the first
   tuples; `report.json` is recovered after the last.
6. **Staleness is measured and bounded.** The harness reports its observed
   maximum and median lag between a node-side append and its visibility in
   the recovered copy, and the pass threshold is a **longest lag of at most
   60 seconds while both machines are connected**. A copy that arrives only
   when the run ends fails this criterion even though it would pass the
   other five; the measured numbers stay part of the deliverable, because
   they bound how stale a monitoring view can be. For chunked long-run
   publishing, this criterion's clock is defined by the 2026-12-30
   amendment at the end of this document.

## The live folder is never the shared folder

The recorder holds its checkpoint open for the whole run and appends in
place, which whole-file sync layers cannot observe safely. The adopted
pattern is therefore: **the recorder writes to a local directory that is
never shared**; a small node-side publisher snapshots whole versions of the
files into the shared folder, each version cut at a newline boundary, the
meta sidecar first and the report last; the recovering side treats the
recovered copy as read-only (pulling out of it with `collect_results.py` is
fine, editing it is not). Do not point the recorder at the share, and do not
change the recorder to open/append/close per tuple — a sync layer holding
the file at the wrong moment would fail the append.

**The resume guarantee the succession rule leans on:** before appending,
a resumed recording truncates any torn final line and any orphan samples of
an incomplete trailing tuple back to the last complete-tuple boundary — it
never rewrites earlier bytes. So a resume appears downstream as at most one
pure-truncation version cut at a tuple boundary, followed by append-only
growth; every complete tuple ever recovered stays byte-for-byte final.

## Phases

- **Phase 1 — transport correctness** (the stub workload above): everything
  in this contract, on LAN; repeat over VPN when it lands.
- **Phase 2 — realistic payload**: the same contract over a real
  small-model recording, for realistic file sizes and pace, **with the same
  three file names** (`<stem>.jsonl` / `<stem>.meta.json` /
  `<stem>.report.json`), `checkpoint_sha256` in the report, and the same
  shared validator. Phase 2 only matters after phase 1 is clean — which it
  now is. The runner is `scripts/remote/phase2_transport_runner.py`: the
  stub runner's skeleton with the production Ollama adapter behind it
  (`phi4-mini` on the Omen's GPU — the contract's earlier "CPU" was an
  artifact of planning the recording on the Radeon laptop; pace and payload
  are the contract's substance, the serving backend is not). Measured on
  the Omen: ~1.3 s/call warm, lines ~0.7 KB. Two additions over the stub:
  the meta sidecar carries the model pin (server version + model digest),
  and a resume re-pins and **refuses with exit 5** when the stack has moved
  (D12 across sessions) instead of recording a second baseline. `--dry-run`
  prints the exact stem the publisher should watch, with no server contact.
  After the phase-2 run, the runner's exits were hardened for scripted
  drivers (every deliberate exit names its code on stdout): 0 done, 2
  paused, 3 server/model unreachable or absent (nothing written), 4 the
  system under test failed (a fresh start writes nothing), 5 stack moved or
  stored pin unreadable, 64 usage error (argparse's native 2 collided with
  "paused"), 130 interrupted; a bare exit 1 is an unhandled crash, never a
  verdict — and on Windows a hard kill also surfaces as 1, so drivers must
  attribute by file state and stdout, not by that code. Sidecars are now
  written to `<name>.tmp` and atomically renamed, so snapshots cannot catch
  a torn sidecar; scanners should ignore `*.tmp`. The completion report
  carries `errored_samples` and `dead_tuples`, because exit 0 certifies
  completion, not health.

## What a-prime offers / asks

Offered: the runner and validator above (including
`--validate NEW --against PREV`, the reference implementation of criterion
2's succession check), maintained in this repository, and
`scripts/remote/collect_results.py` as a reference puller that applies the
same rule between consecutive pulls. **On the recovering side**, the
recovered copy's directory can be passed to it directly, since a local
directory is a valid source; on the node side, only the publisher reads the
live recording directory. Asked of the harness: log sync timestamps per
file so criterion 6 is computable, and never write into the node's
recording directory or the recovered copy (recovery is read-only by
design).

## Amendment — the staleness clock for chunked publishing (2026-12-30)

Agreed between the two sessions **before any long run uses the piece-wise
publisher** (the reading rule is frozen before the data it will judge).
Phases 1 and 2 used whole-file snapshots; their line-level reading of
criterion 6 stands unchanged for them.

For long recordings (10–15 h cells), whole-file versions would exhaust the
share's version space, so OpenFleet publishes **immutable pieces** instead:
every ~15 s, the whole lines appended since the last piece, each piece cut
at the **last complete-tuple boundary** (the collector's `stable_bytes`
view). Cut there, a piece is final byte-for-byte forever — the recorder's
resume truncation, which removes orphan lines of an incomplete trailing
tuple, can never contradict a published piece. Under that scheme:

1. **Criterion 6's clock runs from the completion of a tuple** (the append
   of its last line) **to that tuple's arrival at the receiver**; the bound
   stays 60 seconds while both machines are connected. Rationale: the tuple
   is the recorder's atom — an intra-tuple lead line is not yet a datum and
   live-tuple counting ignores it — and on real cells a tuple takes 45–190
   seconds to complete, so a line-level clock fails by construction
   regardless of transport quality.
2. **Criteria 1, 2 and 4 apply to the joined result** (the pieces
   concatenated in order) exactly as they apply to a whole-file copy. A
   missing piece is a recovery gap, reported as such; it is not integrity
   damage.
3. **The final tuple of a run stopped for good, if incomplete, does not
   travel.** The receiver reports it as "not finished", never as
   "damaged".
4. Publisher cadence is an implementation parameter, not part of this
   rule. At the 15 s currently designed, the longest travel observed in
   phase 1 (31 s) leaves 14 s of margin against the bound.
