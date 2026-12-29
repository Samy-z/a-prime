# The transport-test contract — a-prime × OpenFleet

Written 2026-12-29 for OpenFleet's lead session, to be readable cold from
GitHub with no other context. Scope and hygiene come from this repository's
HANDOFF §29: **a-prime supplies the workload and this acceptance contract;
OpenFleet owns the test harness and its results, in OpenFleet's own
repository.** If the test passes, a-prime records one line in its knowledge
layer saying the contract held — nothing else crosses over.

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
python -m venv .venv && .venv/bin/pip install -r requirements.txt   # or Scripts\ on Windows
python scripts/remote/stub_transport_runner.py --n 40 --k 6 --delay 2.0
```

No GPU, no model server: the stub system is pure python, so it runs on the
Radeon laptop as-is. With `--delay 2.0` the run appends for roughly 24
minutes. It writes, under `results/transport/`:

| file | appears | behaviour |
|---|---|---|
| `stub-transport.<hash>.meta.json` | **before** the first tuple | written once, whole |
| `stub-transport.<hash>.jsonl` | first tuple onward | **appended one tuple (3 JSON lines) at a time**, roughly every `3 × delay` seconds |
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
2. **Monotone recovery.** The recovered copy's valid-line count never
   decreases between consecutive syncs.
3. **Kill-and-resume converges.** Kill the runner mid-run on the node, let
   sync settle, rerun the same command, let it finish: the recovered copy
   ends with zero duplicate and zero missing tuples (the runner's own
   resume logic guarantees the node side; the test is that transport
   preserves it).
4. **End-state equality.** When the node is done, the recovered
   `.jsonl`'s sha256 equals the node-side hash printed by the runner and
   stored in `report.json`.
5. **Sidecars arrive.** `meta.json` is recovered before or with the first
   tuples; `report.json` is recovered after the last.
6. **Staleness is measured, not assumed.** The harness reports its observed
   maximum lag between a node-side append and its visibility in the
   recovered copy. There is no pass threshold — the number itself is the
   deliverable, because it bounds how stale a monitoring view can be.

## Phases

- **Phase 1 — transport correctness** (the stub workload above): everything
  in this contract, on LAN; repeat over VPN when it lands.
- **Phase 2 — realistic payload**: the same contract over a real
  small-model CPU recording (e.g. `phi4-mini`, ~3 s/call), for realistic
  file sizes and pace. Phase 2 only matters after phase 1 is clean.

## What a-prime offers / asks

Offered: the runner and validator above, maintained in this repository, and
`scripts/remote/collect_results.py` as a reference puller (it validates the
same way; OpenFleet's shared folders can be pointed at it directly, since a
local directory is a valid source). Asked of the harness: log sync timestamps
per file so criterion 6 is computable, and never write into the node's
recording directory (recovery is read-only by design).
