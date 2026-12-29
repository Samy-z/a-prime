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
criteria. Phase 2 (a real model at realistic pace) is designed, not yet
run.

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
   they bound how stale a monitoring view can be.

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
  small-model CPU recording (e.g. `phi4-mini`, ~3 s/call), for realistic
  file sizes and pace, **with the same three file names**
  (`<stem>.jsonl` / `<stem>.meta.json` / `<stem>.report.json`) and
  `checkpoint_sha256` in the report. Phase 2 only matters after phase 1 is
  clean.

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
