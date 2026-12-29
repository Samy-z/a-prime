# Remote compute — operating MTH-028

What is true now about recording a-prime cells off the owner's machine.
The frozen rules live in `docs/methods/LEDGER.md` (MTH-028, 2026-12-29);
this page is how to operate under them. Updated in the same commit as the
scripts it describes.

## The four rules, operationally

1. **One cell, one host.** Every arm of a cell — all clouds of every system
   in its roster — records interleaved on one host's one serving stack. The
   cell is therefore the unit you distribute: boxes get whole cells, never
   arms. A stored-baseline (drift-shape) comparison lives its whole life on
   one host.
2. **The machine is recorded, never hashed.** `capture()` now stamps
   `hostname` and `gpu` into every run's notes automatically
   (`src/aprime/provenance.py::_host_fields`, cached per process; the GPU
   string comes from `nvidia-smi -L`, "none" without one). Committed config
   hashes do not move — `tests/test_config_hash_stability.py` proves it.
3. **One GPU class per campaign**, named in the campaign's pre-registration.
   Mixing classes mid-campaign is a dated amendment, never a drift.
4. **No credentials on foreign hosts.** A box receives the public repo and
   open weights, nothing else. Results come home by being **pulled**
   (`scripts/remote/collect_results.py`) and are committed from the trusted
   side — runtime-state-is-data is satisfied here, not on the box.

## Provisioning a box

```
curl -fsSLO https://raw.githubusercontent.com/Samy-z/a-prime/main/scripts/remote/provision.sh
bash provision.sh --repo https://github.com/Samy-z/a-prime.git \
    --models "granite4.2:8b=f586c02fdecdf151"
```

Idempotent; `--plan` prints without acting. It installs ollama if absent,
pulls the model list and **verifies each digest against its pin — a mismatch
refuses with exit 5** (the drift-control pattern: a wrong-weights box never
records), clones the repo, builds the venv, and runs the fast suite as the
smoke check. Then run a cell unattended and pausable:

```
scripts/remote/run_cell.sh ~/aprime ~/cell.log -- \
    ~/aprime/.venv/bin/python scripts/run_study.py --go --yes [cell flags]
scripts/remote/run_cell.sh ~/aprime --stop      # clean pause at next tuple
```

Pull results home (rsync when available, scp otherwise; a plain directory —
an OpenFleet shared folder — works identically):

```
python scripts/remote/collect_results.py --from box1:~/aprime/results/study \
    --into staging/box1
```

The collector validates every pull: JSONL-prefix integrity (a torn final
line is tolerated and counted; earlier corruption fails), the
tuple-succession invariant against the previous pull (every complete tuple
of the previous version stands byte-for-byte; a non-prefix version is legal
only as a resume cut inside the final incomplete tuple — the transport
contract's criterion 2), and a sha256 per file for
end-of-run comparison with the node.

## vast.ai quickstart

Pick a 24 GB-class card (3090/4090): granite's 6.8 GB footprint then loads
100% GPU with room to spare, which this machine never achieves (the 4060's
8 GB floor-splits it, ENG-011-era measurements). **Interruptible instances
are fine** — checkpoints are tuple-atomic and resume, so an eviction costs
one tuple plus re-provisioning, and interruptible is the cheap tier
(~$0.20–0.45/h). Budget sense: a paper-two scale campaign is tens of box
hours, i.e. tens of dollars. Give the instance nothing but the public repo;
ssh to it with your own key; pull results; destroy it.

## OpenFleet as the dispatch layer

OpenFleet (the owner's orchestrator, separate repository) consumes the same
three entry points — `provision.sh` as node bootstrap, `run_cell.sh` as the
job wrapper, `collect_results.py` (or its shared-folder equivalent) as
recovery — and distributes **cells** across nodes per rule 1. The transport
correctness it must guarantee is specified in
`docs/knowledge/transport-test-contract.md`, with a zero-install stub
workload for its own tests. Per HANDOFF §29, OpenFleet's harness and results
live in its repository; a-prime records at most one line that the contract
held.
