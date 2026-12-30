# engine — METHODS

## Conventions

- The adapter is `input -> output + trace` and nothing more. Every request to
  widen it is a design smell; record the pressure in the LEDGER rather than
  widening quietly.
- A and A-prime always; the roster beyond them is the caller's (generalised
  2026-11-11, MTH-027 third append's engine package — before that, exactly
  three arms). A-prime is not optional, and every arm of a tuple is
  interleaved in time rather than batched — the point is to capture drift
  and ordering effects, which a batched decoy arm would miss. The classic
  trio behaves exactly as before; `docs/knowledge/recorder.md` has the
  roster rules.
- Nothing is compared before dedup.
- **Design R's pairings live in `src/aprime/pairings.py`**: one roster
  recording, relabelled into three-arm views and run through the unchanged
  detector — primary selection, reverse orientation, the three replicate
  sets, the stored-baseline regime, the cross-pooled estimate under its own
  name, and the orientation-disagreement diagnostic (decision 2's deferred
  report field, now in the suite). Only the suite's primary selects. The
  r > 1 star-pair selection is `fdr.select_competition`
  (`docs/knowledge/decoy-fdr.md`); the titration runner composes the two.
- `scripts/check_temp0_repeat.py` measures whether THIS serving stack is
  repeatable at temperature 0 (eight identical banking-agent calls,
  deliberately same-arm and back-to-back: a determinism probe, not a study
  arm). The titration's temperature point reads its artifact before the
  dial turns.

## Induced conformance — the three-tier band

Rules are induced from the baseline's own output distribution, not authored.
Hand-written schemas are an override, not the default.

| Consistency across A and A-prime | Treatment |
|---|---|
| About 100% | Hard invariant. Enforced automatically, no human involved. |
| Middle band (about 60-99%) | Surfaced to the human: "holds 87% of the time — rule or variation?" |
| Rare or absent | Discarded. |

The decoy arm is what prunes coincidental invariants: a rule that holds in A but
breaks under an independent re-run of the same system was never structural.
This answers the Daikon over-generation failure mode — dynamic invariant
detectors classically emit far more candidates than a human can triage, and the
decoy arm plus the middle band cut that from both sides.

## Channel ordering — measured, not assumed

The design originally treated embedding displacement as the primary triage
signal with NLI as a supporting flank. The week-0 probe suite inverted that.
See `docs/knowledge/probes.md` and MTH-011 through MTH-017.

| Channel | Role | Status |
|---|---|---|
| NLI contradiction | **Primary.** Carries 7 of 8 breaking categories. Shape-stratified thresholds, mandatory. | MTH-013, checkpoint-dependent (MTH-017) |
| NLI directional entailment, **upper tail** | **Primary for omission** — 98.4% at 2.5% per-tail budget. Positive means information removed. | MTH-016, MTH-022 |
| NLI directional entailment, **lower tail** | **Information added** — catches both register directions at 100%. Free: same forward passes. | MTH-022 |
| Structural conformance | Schema, cardinality, enum domain, language drift, parse failure, F7 charset signature | Not built. No longer solely load-bearing for omission (MTH-014 correction) |
| Embedding displacement | **Conditional.** Gated on measured surface stability | Gate not built (MTH-012) |
| Dispersion / mode-share | Collapse and explosion detection | Not built |

All of these come from a **single pair of forward passes** — contradiction is
the max over directions, directional is the difference. Running them as separate
models would multiply the dominant cost for nothing.

They are complementary, not redundant. Contradiction misses omission entirely;
the directional upper tail catches omission and almost nothing else; the lower
tail catches added content, which no other channel sees. Their union covers all
eight breaking categories plus both register directions.

**Use the signed value with two thresholds, never the absolute value.** Taking
the absolute conflates the tails: it fires on both omission and addition and
can distinguish neither, throwing away the one piece of information that names
the fault (MTH-022).

**Do not call the lower tail a stance detector.** Both register directions go
negative because both *add* a clause, so the channel measures directional
information volume, not register as such. Untested against factual additions.

**The embedding gate is a hard requirement, not a refinement.** Ungated, the
channel is anti-correlated with meaning change — it scores a reworded output as
more changed than a flipped date (MTH-011). The engine must measure surface
drift between baseline and candidate and refuse to let the channel contribute
above the level at which it was shown to work. A channel that is worse than
chance is worse than absent, because it will be trusted.

## Known traps

- Fixed cosine thresholds are invalid. Sentence embeddings are anisotropic;
  unrelated outputs routinely sit at 0.6-0.9 cosine. Either whiten using the
  global corpus of baseline outputs, or rely on permutation and decoy
  calibration — which is valid regardless of anisotropy and costs only power.
- Thresholds must be stratified by output shape. The measured 5%-FPR threshold
  for the NLI channel spanned 0.011 to 0.888 across four shapes, a factor of
  eighty. A single global threshold is wrong for at least two of them.
- Never ship a single-channel verdict. Contradiction alone misses omission
  entirely; directional entailment alone misses the other seven categories.
  Coverage is a property of the union, not of any one channel.
- Reformatting is a false-alarm source, not a safe no-op: prose rendered as
  bullets tripped the NLI channel on 18.8% of preserving pairs, and format
  changes are among the most common consequences of a model swap. It is the
  shared weak point of **both** NLI channels (19% each) and the obvious target
  for normalisation before scoring.
- The pinned NLI checkpoint is a first-order variable, not an implementation
  detail. A second checkpoint reproduced every direction and no magnitude, with
  per-category gaps up to 48 points (MTH-017). Do not treat a number measured on
  one checkpoint as a property of the channel.
- Templated, low-variety outputs degenerate the embedding channel and the noise
  floor simultaneously. Detect and flag that regime rather than reporting it as
  clean.
- The GPU/CPU layer split is a silent serving-regime variable, not a constant
  of the machine. Ollama places layers on the CPU without any error when VRAM
  is short at load time, so the split depends on what else holds memory at
  that moment: the k=20 agent cell ran its whole logged window at 39/41
  layers (ENG-013, found by OpenFleet from the server logs), and its first
  session ran a visibly different latency regime than its last two. The bench
  survey's "nothing was offloaded" was measured at 4k and 16k context and
  does not transfer to the study's 8k. Outputs-only claims survive (arms
  interleave inside one serving process), but the split must be recorded —
  `serving_split()` in the Ollama adapter, read after preflight, into capture
  notes, never into the hash — and matched for any stored-baseline
  (drift-shaped) comparison. Enforced since ENG-013's ratified append: the
  three study recorders keep an append-only `.serving.jsonl` sidecar beside
  each checkpoint via `guard_serving_split()` and refuse on a moved split
  (exit 7), `--accept-split-change` recording a dated new baseline instead.
