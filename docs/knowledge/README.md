# Layer 2 — current-state knowledge

One document per subsystem, stating what IS true now. Read the relevant doc
before touching that subsystem. A change that alters what a doc says updates
the doc **in the same commit**.

These are not design documents and not history. Design rationale lives in
`HANDOFF.md`; settled findings live in the family ledgers.

The table below is checked by `tests/test_docs_index.py`: a row marked done or
frozen must name a file that exists, a row marked GAP must not, and every file
in this directory must have a row. Four rows were stale in one week before that
test existed (RDR-008).

## Docs to write

| Doc | Owner family | Status |
|---|---|---|
| `probes.md` — the instrument probe suite, what each channel can and cannot resolve, minimum detectable effect per channel | methods | **done** 2026-09-24 |
| `fault-taxonomy.md` — the frozen fault catalogue and severity ladder, with its amendment log | bench | **FROZEN** 2026-09-24 |
| `recorder.md` — trace capture format, the three-arm protocol, dedup | engine | **done** 2026-09-24 |
| `adapters.md` — the system-under-test interface and how each system is wired | engine | **done** 2026-09-24 |
| `decoy-fdr.md` — the calibration procedure and how flags are produced | engine | **done** 2026-09-24 |
| `conformance.md` — rule induction from baseline output distribution, A-prime pruning, the three-tier band | engine | **done** 2026-09-25 |
| `mode-clustering.md` — semantic equivalence classes, dispersion test, NLI channel | engine | **done** 2026-09-25 |
| `cells.md` — the domain x format factorial, knowledge packs, base-rate control | bench | **done** 2026-09-29. This row said GAP for five days after the file existed (RDR-008). |
| `environment.md` — what travels with the repo and what does not; the cloud round-trip | study | **done** 2026-10-03. Had no row until 2026-10-04 (RDR-008). |
| `provenance.md` — run ids, config hashes, how a number in the paper is traced | study | **done** 2026-10-04. This row said done 2026-09-25 for nine days while the file did not exist; the code had landed without its doc. |
| `gating.md` — surface-drift gate for the embedding channel, output-shape inference, stratified selection | engine | **done** 2026-09-25 |
| `detector.md` — the composed detector, end-to-end behaviour and measured results | engine | **done** 2026-09-25 |
| `faults.md` — fault injection, per-input activation, blast-radius regimes | bench | **done** 2026-09-25 |
| `systems.md` — the ratified model pool and the Ollama adapter's pinning discipline | bench | **done** 2026-09-29 |
| `remote-compute.md` — operating MTH-028: provisioning, digest-verified weights, pull-don't-push collection, vast.ai quickstart, OpenFleet as dispatch | study | **done** 2026-12-29 |
| `transport-test-contract.md` — the a-prime x OpenFleet transport test: workload, file inventory, six acceptance criteria, two phases (HANDOFF §29 hygiene) | study | **done** 2026-12-29 |
