# methods — LEDGER

Append-only settled findings. Prefix `MTH-###`. Never edit an entry in place;
correct it with a dated append below it. Negative results are recorded as
carefully as positive ones. **Grep this file before starting any statistical
investigation.**

Entry format: id, date, finding, consequence, evidence, reopen-if.

---

## MTH-001 — Three-way triage (benign / regression / improvement) is unidentifiable
**Date:** 2026-09-24
**Finding:** Direction cannot be recovered from the detector's primary features.
Every distributional statistic in the design is symmetric in A and B, so (A,B)
and (B,A) produce identical features. A classifier trained on directionally
labelled fault injection will learn asymmetric proxies instead — B is shorter,
noisier, refuses more — and those proxies are wrong for the dangerous failure
mode: confident, fluent and wrong.
**Consequence:** Ship change / no-change with FDR guarantees, plus a separately
validated and explicitly labelled heuristic risk score. Direction comes from a
human or a calibrated judge, never from the statistic.
**Evidence:** Statistical methodology review, 2026-09-24.
**Reopen if:** an asymmetric primary feature with demonstrated validity is found
— meaning-sensitive, not a length or entropy proxy.

## MTH-002 — Normalised displacement ratio has no null distribution
**Date:** 2026-09-24
**Finding:** Between-cloud distance over pooled within-cloud spread does not go
to zero under the no-change null; it converges to a constant depending on k and
dimensionality, with its own variance. It cannot produce a p-value.
**Consequence:** Replaced by energy distance on centred, L2-normalised
embeddings, plus a mode-share test, plus a separate dispersion test, all
calibrated against the A-prime decoy arm.
**Evidence:** Statistical methodology review, 2026-09-24.
**Reopen if:** never — a property of the statistic, not of our data.

## MTH-003 — Zero observed spread does not mean deterministic at small k
**Date:** 2026-09-24
**Finding:** The planned "floor is zero, fall back to exact match" branch is
invalid. A system emitting P with probability 0.9 shows five identical samples
about 59% of the time. By the rule of three, k identical samples bound the
minority rate only at roughly 3/k. The fallback converts ordinary sampling
noise into confident false positives.
**Consequence:** No per-input observed zero drives a decision. Use a
Beta-Binomial posterior on the disagreement rate with a stratum prior, and let
the decoy arm handle the degenerate case natively.
**Evidence:** Statistical methodology review, 2026-09-24. Arithmetic checked
independently.
**Reopen if:** k rises high enough that the bound is tight for the regime in
question — state the k and the bound when reopening.

## MTH-004 — Stratification must not use spread estimated from the same samples
**Date:** 2026-09-24
**Finding:** Binning inputs by observed variance and then estimating variance
within the bin is circular and produces regression-to-the-mean bias. Low bins
systematically under-estimate true spread, which is precisely where false
positives are generated.
**Consequence:** Stratify only on covariates independent of the outcome: input
length, input-embedding cluster, task type, or entropy from a separate draw.
**Evidence:** Statistical methodology review, 2026-09-24.
**Reopen if:** never.

## MTH-005 — Mean-and-spread summaries are blind to the changes that matter
**Date:** 2026-09-24
**Finding:** For a baseline emitting P 70% / Q 30% moving to B emitting Q 100%,
centroid displacement is about 0.3 of the P-Q gap against a within-cloud spread
of about 0.46 — a ratio near 0.65, unflagged, despite total mode collapse. The
mirror case scores identically, and a deterministic-to-stochastic change has
zero centroid displacement.
**Consequence:** Represent each output cloud as a distribution over semantic
modes, not a point with a radius. Test mode-share change and dispersion change
separately.
**Evidence:** Statistical methodology review, 2026-09-24.
**Reopen if:** never.

## MTH-006 — Minimum viable k is 10 per arm for per-input claims
**Date:** 2026-09-24
**Finding:** Fisher exact at 5-vs-5 has a minimum two-sided p of 2/C(10,5),
about 0.008 — only a complete flip is detectable, and nothing survives
multiplicity across thousands of inputs. At 10-vs-10 a complete flip reaches
p about 1e-5. k=20 gives roughly 0.73 power for a 70-to-30 mode-share shift at
alpha 0.05.
**Consequence:** k=10 per arm minimum, three arms, 30 calls per input. k=5 is
for corpus-level screening and ranking only, never per-input flags.
**Evidence:** Statistical methodology review, 2026-09-24. Combinatorics checked
independently.
**Reopen if:** cost forces a reduction — the claim must then downgrade from
per-input flags to corpus-level screening, explicitly.

## MTH-007 — Target-decoy FDR preferred over Benjamini-Hochberg here
**Date:** 2026-09-24
**Finding:** BH controls FDR under positive dependence, plausible but unproven
across inputs sharing one model, and production corpora contain near-duplicates
that make the dependence lumpy. The Benjamini-Yekutieli correction factor is
about 9.8 at m=10,000 and impractical. Sampling the baseline twice gives decoys
that share the dependence structure exactly:
FDR-hat(t) = (decoys above t + 1) / (targets above t).
**Consequence:** The A-prime arm is mandatory on every run, interleaved in time
with B. It doubles as a provider-drift alarm — a large A-vs-A-prime signal means
the baseline endpoint changed underneath us.
**Evidence:** Statistical methodology review, 2026-09-24. BY factor checked
independently (harmonic sum at m=10,000 is about 9.79).
**Reopen if:** a cheaper calibration with demonstrated validity under the same
dependence structure appears.

## MTH-008 — Generality claims are bounded by system count, not input count
**Date:** 2026-09-24
**Finding:** Inputs within one system are near-replicates; the unit for any
cross-domain claim is the system. With all systems succeeding, the two-sided
95% Clopper-Pearson lower bound on the per-system success rate is 0.54 at n=6
and 0.66 at n=9. "Worked on every system we tried" is consistent with failing
on a third of systems.
**Consequence:** The headline claim is stated with this interval. Adding systems
is the only lever that moves it, and returns are shallow — n=10 gives 0.69.
**Evidence:** Statistical methodology review, 2026-09-24. Bounds checked
independently.
**Reopen if:** never — arithmetic.

## MTH-009 — Validation must cluster-split by system; random splits are invalid
**Date:** 2026-09-24
**Finding:** A classifier will learn system identity — output style, embedding
region, floor level — as a fault signature. Random splits inflate every number.
**Consequence:** Required holdouts: leave-one-system-out; leave-one-fault-type-
out; never split a cell across train and test, including across severities; all
hyperparameter and threshold selection nested inside the LOSO folds. Report
random / LOSO / LOFO / LOSO-x-LOFO side by side so the gap is visible.
**Evidence:** Statistical methodology review, 2026-09-24.
**Reopen if:** never.

## MTH-010 — A 30-80 case real-regression holdout cannot support a fine claim
**Date:** 2026-09-24
**Finding:** Wilson 95% intervals on a recall point estimate of 0.80 are
[0.63, 0.90] at n=30 and [0.70, 0.87] at n=80. That detects catastrophic
non-transfer and nothing finer. Worse, collectable regressions are the ones
someone noticed — the large obvious ones — so the cases we most want to catch
are absent by construction.
**Consequence:** The real-regression set is a sanity check, not a headline
number. Any figure from it is published with its interval.
**Evidence:** Statistical methodology review, 2026-09-24.
**Reopen if:** the set exceeds about 200 cases drawn from more than three
systems.

## MTH-011 — Embedding displacement is anti-correlated with meaning change
**Date:** 2026-09-24
**Finding:** Across three embedding models from three families, pooled
separability AUC between meaning-breaking and meaning-preserving pairs was
0.391 (MiniLM-L6), 0.440 (BGE-base) and 0.532 (E5-base) — at or below chance.
Worst categories are the dangerous ones: temporal AUC 0.069, quantifier 0.104,
number 0.157, negation 0.228. Median displacement under MiniLM: paraphrase
0.0303, changed number/date/negation 0.0018. Rewording moves the vector about
twenty times further than changing the fact.
**Consequence:** Embedding displacement cannot serve as the primary triage
signal. Channel ordering inverts; see MTH-013 and HANDOFF §5.
**Evidence:** Probe run 20260924T022150Z, config eb95f0b802c4660a, 832 pairs,
64 per category. `docs/knowledge/probes.md`.
**Reopen if:** an embedding family is shown to score minimal factual edits above
heavy paraphrase on this suite. Note the suite is the instrument — rerun it
rather than arguing from a model card.

## MTH-012 — The embedding channel is conditionally usable, gated on surface stability
**Date:** 2026-09-24
**Finding:** Scored against a minimal preserving baseline (one phrase changed)
instead of the pooled preserving distribution, the same channels recover to AUC
0.540 / 0.614 / 0.818 (MiniLM / BGE / E5). The failure in MTH-011 is therefore
not blindness to meaning as such; it is that surface variation dominates the
metric when the candidate system rewrites.
**Consequence:** The engine must measure style drift between baseline and
candidate and refuse to let the embedding channel contribute when it exceeds
the level at which the channel was shown to work. This is a precondition the
tool can check, not a judgement call.
**Evidence:** Probe run 20260924T022150Z, synonym-only threshold analysis.
**Reopen if:** the gate proves unmeasurable in practice, in which case the
channel should be cut rather than run ungated.

## MTH-013 — NLI contradiction is the primary channel, with shape-stratified thresholds
**Date:** 2026-09-24
**Finding:** DeBERTa-v3-base-MNLI reached pooled separability AUC 0.938 and,
at a 5% false-alarm budget, detected seven of eight breaking categories at
84.4-100% (n=64 each). Stable across output length (95.5-100% over four shapes)
and across subject domain (96.4-98.2% over four domains, n=112 each). The
5%-FPR threshold ranged from 0.011 to 0.888 across shapes — a factor of eighty.
**Consequence:** NLI is the workhorse. Thresholds are stratified by output
shape; a global threshold is wrong for at least two shapes. Cost rises
accordingly, since a bidirectional cross-encoder is far more expensive per
comparison than a bi-encoder.
**Evidence:** Probe run 20260924T022150Z.
**Caveat:** One checkpoint only. Unlike MTH-011 this does not replicate across
families yet, and must not be treated as a property of NLI in general.
**Reopen if:** a second NLI checkpoint disagrees materially, or the cost proves
prohibitive at study scale.

## MTH-014 — Omission is structurally invisible to contradiction-based detection
**Date:** 2026-09-24
**Finding:** NLI detected 0% of dropped material caveats at the 5% budget (AUC
0.535, chance), rising only to 25% on the longest shape. This is not a model
weakness: a text with a condition removed is *entailed* by the original, not
contradicted by it, so no NLI checkpoint will resolve it. Embeddings catch 33%,
and only because deletion changes length.
**Consequence:** Dropped conditions are a realistic and dangerous regression
class that neither semantic channel covers. Induced structural conformance
(STD-003) must carry this class alone — a field present in 99% of baseline
outputs and suddenly absent is the signal that works. The blind spot and the
one unoccupied mechanism in the landscape coincide.
**Evidence:** Probe run 20260924T022150Z.
**Reopen if:** never for NLI — this follows from the definition of entailment.
Reopen for a directional-entailment formulation (testing whether A entails B but
B does not entail A), which was not tested here and is the obvious next probe.

## MTH-015 — The decoy arm must be collected in the same load regime as A and B
**Date:** 2026-09-24
**Finding:** Temperature-0 decoding is not deterministic on batched serving
infrastructure. A published measurement (Thinking Machines, Qwen3-235B) found
1000 completions of a single prompt at temperature 0 produced 80 unique
outputs, the modal one appearing 78 times, with first divergence at token 103.
The divergence rate moves with server batch size.
**Consequence:** A-prime is not merely "a second run of A" — it must be
collected under the same concurrency and batching conditions as A and B, not
batched separately or run at a quiet hour. A decoy arm collected in a different
load regime measures a different noise floor and mis-calibrates every FDR
estimate downstream. This tightens the interleaving requirement already stated
in MTH-007 from a preference to a correctness condition.
**Evidence:** bench taxonomy research, 2026-09-24, `.agents/bench-taxonomy-research.md`.
**Reopen if:** never for batched hosted inference. May relax for a dedicated
single-request deployment, which must be demonstrated rather than assumed.

## MTH-016 — Directional entailment closes the omission gap; signed, not absolute
**Date:** 2026-09-24
**Finding:** Entailment asymmetry — P(A entails B) minus P(B entails A) —
detects dropped material conditions at **95.3%** [0.87, 0.98], AUC **0.995**,
at the 5% false-alarm budget (DeBERTa, n=64). It is also highly *specific*:
0-3% on every other breaking category. Contradiction and directional entailment
are therefore complementary rather than redundant — contradiction carries seven
of eight categories and misses omission entirely; directional carries omission
and almost nothing else. Their union covers all eight.
**Signed beats absolute.** The unsigned variant drops omission to 78.1% and
picks up a 25% false-alarm rate on `verbosity`, because adding a hedge is also
an information change, in the benign direction. We care about loss, not change
in volume, so the sign is load-bearing.
**Consequence:** The detector runs both directions of NLI off one pair of
forward passes and emits two channels. Format remains the shared weak point —
19% false alarms on both.
**Evidence:** Probe run 20260924T031004Z, config 592763f4f2a8c4d7.
**Reopen if:** a fault class other than omission turns out to produce entailment
asymmetry, which would cost the channel its specificity.

## MTH-017 — NLI findings are checkpoint-dependent; the second model only partly replicates
**Date:** 2026-09-24
**Finding:** RoBERTa-large-MNLI reproduces the *direction* of every MTH-013 and
MTH-016 result and none of the magnitudes. Contradiction pooled AUC 0.897 vs
0.938, but per category: unit 36% vs 84%, quantifier 55% vs 92%, polarity 77%
vs 98%, number 84% vs 100%, temporal 84% vs 100%, and paraphrase false alarms
12% vs 0%. Directional omission detection 65.6% vs 95.3%.
**Consequence:** MTH-013 and MTH-016 are properties of the DeBERTa checkpoint,
not of NLI. The pinned checkpoint is a first-order variable and must be reported
as prominently as any other design choice. It also opens a sibling question to
STD-005 that this study is not designed to answer: detection transfers across
*domains* is the headline claim, but transfer across *instrument checkpoints*
degrades measurably, and we should say so rather than let a reader assume it.
**Evidence:** Probe run 20260924T031004Z. Two checkpoints, two families.
**Reopen if:** a third checkpoint lands closer to DeBERTa than to RoBERTa, which
would suggest RoBERTa is the outlier rather than the spread being real.

## MTH-014 — CORRECTION (dated append, 2026-09-24)
MTH-014 stated that omission is invisible to contradiction-based detection and
that "no NLI checkpoint will resolve it". **Too strong, and now falsified in
part.** RoBERTa-large-MNLI detects 28.1% of omissions [0.19, 0.40] on the
contradiction channel, AUC 0.687 — weak, but above chance, where DeBERTa scored
0.0% and AUC 0.535. The structural argument still explains why contradiction is
*poor* at this (a text with a condition removed is entailed by the original, not
contradicted by it), but "no checkpoint will resolve it" overstated a
single-checkpoint result as a property of entailment.

**The larger consequence goes the other way and weakens an argument we liked.**
MTH-014 concluded that induced structural conformance must carry the omission
class alone, and noted with satisfaction that the one unoccupied mechanism in
the landscape was also the one the blind-spot map said was load-bearing.
MTH-016 removes that justification: directional entailment carries omission at
95.3%. Structural conformance retains its other coverage — schema violations,
field cardinality, enum domain, language drift, parse failure, and the F7
charset signature — and remains the unoccupied mechanism per STD-003. But it is
no longer the *only* thing standing between us and a whole fault class, and the
contribution narrative should not keep claiming it is.

## MTH-001 — CORRECTION to the reopen clause (dated append, 2026-09-24)
The reopen clause asked for "an asymmetric primary feature with demonstrated
validity — meaning-sensitive, not a length or entropy proxy." Directional
entailment (MTH-016) satisfies that clause **literally** and does not answer the
question MTH-001 was about. It is asymmetric, meaning-sensitive, and validated
at AUC 0.995. It measures **more versus less information**, not **better versus
worse**: dropping a material caveat and dropping waffle are the same signal.

The clause was written as a proxy for what was wanted rather than as the thing
itself, and a reopen trigger that fires on the wrong evidence is a defect in the
ledger. **Sharpened: MTH-001 reopens only on a feature that distinguishes a
degraded output from an improved one — not one that distinguishes a shorter
output from a longer one.** Directional entailment does not reopen it.

## MTH-018 — Decoy FDR control validated on ground truth; power envelope measured
**Date:** 2026-09-24
**Finding:** On a synthetic system where the truly-changed set is known, the
target-decoy selection held realised FDR at or below **0.101** against a target
of 0.10, across nine (k, severity) cells. The calibration delivers what it
claims, and this is the only setting in which that can be checked at all.

Power, measured separately (400 inputs, 40 changed, q=0.10, mean of 5 seeds,
`mode_share` perturbation):

| k | sev 0.3 | sev 0.6 | sev 0.9 | decoy p95 |
|---|---|---|---|---|
| 10 | 0.00 | 0.08 | 0.83 | 0.480 |
| 20 | 0.00 | 0.73 | 0.99 | 0.310 |
| 40 | 0.21 | 0.98 | 1.00 | 0.215 |

**Consequence — k=20, not k=10.** MTH-006 derived k=10 as a floor from
combinatorics; measured on the actual statistic, k=10 detects 8% of moderate
shifts, which is indistinguishable from nothing. The operating point is k=20,
i.e. **60 model calls per input rather than 30**. This doubles the projected
study cost and is a budget decision, not an implementation detail.

**Second consequence — a severity floor.** A 0.3 mode-share shift is
undetectable at every k tested, reaching 0.21 only at k=40. Below roughly a 0.5
shift this statistic has nothing to say. That belongs in the blind-spot map
beside the 10%-retrieval-noise floor (BCH-004).

**Third — failure is all-or-nothing per run.** Power at k=10 / severity 0.6 over
five seeds was [0.0, 0.0, 0.55, 0.0, 0.325]: either a qualifying threshold
exists or none does. A single deployment's result is a draw from that
distribution, not a point estimate, and should be reported as such.
**Evidence:** `tests/test_pipeline.py`, sweep run 2026-09-24. Reproducible.
**Reopen if:** a different statistic (energy distance on embeddings, semantic
mode clustering) changes the envelope — it must be re-measured, not assumed to
inherit these numbers.

## MTH-019 — Normalisation buys detection, not fewer false alarms
**Date:** 2026-09-25
**Finding:** Normalising both arms before scoring cut the `format` false-alarm
rate from 18.8% to 1.6% on the contradiction channel and 18.8% to 0.0% on the
directional channel. But the total false-alarm rate is **pinned at 5% by the
threshold definition**, so it did not fall — it moved, to `synonym` (0% to
14.1%) and `paraphrase` (0% to 6.2%).
**The real gain is detection at fixed budget.** Removing format noise tightens
the preserving distribution, which lowers the 5%-FPR threshold, which lets more
true changes through: unit 84.4% to 100%, quantifier 92.2% to 100%, polarity
98.4% to 100%, omission-on-contradiction 0% to 18.8%, pooled AUC 0.938 to 0.945.
**Consequence:** Normalisation is kept and is on by default. Report it as a
power gain, never as a false-alarm reduction — the latter would be false, and
the kind of false that survives review because it sounds right.
**Caveat worth carrying:** the false alarms relocated to minimal lexical change,
which is harder to normalise away than formatting. That is a worse place for
them to live, even though the count is unchanged.
**Evidence:** runs 20260924T031004Z (raw) and 20260925T034115Z (normalised),
same pair set, same checkpoint.
**Reopen if:** a normalisation step is added that touches lexical choice, which
would change where the residual false alarms sit.

## MTH-020 — Clustering threshold set at 0.7 on an asymmetry argument, not the argmax
**Date:** 2026-09-25
**Finding:** Fitted against the probe suite (320 equivalent, 512 different
pairs), pooled balanced accuracy peaks at threshold 0.05 (0.909) and is
essentially flat to 0.65 (0.893). The argmax is inside the noise and is driven
by `verbosity`, a preserving category whose label is arguable — adding a hedge
does change what is claimed.

Per-category merge rate at the chosen operating point of 0.7: format 100%,
paraphrase 98%, synonym 95%, reorder 75%, verbosity 20% on the preserving side;
negation/number/temporal/polarity/entity 0%, quantifier 0%, unit 3%, omission
9.4% on the breaking side.
**Consequence:** default threshold 0.7. The reasoning is that the two error
types cost different things — over-splitting inflates the decoy arm's floor
identically to the target's, so the threshold compensates and only power is
lost, whereas over-merging is systematic blindness that nothing absorbs. At the
argmax, 40.6% of omission pairs merge, which would undo MTH-016 outright.
**Known floors:** `reorder` plateaus near 76% merged across the whole grid —
swapping two independent sentences changes entailment for this model about a
quarter of the time, and no threshold fixes it.
**Evidence:** `results/clustering_threshold.json`, sweep 2026-09-25.
**Reopen if:** end-to-end detection power is measured across thresholds on a
free-text system under test. This entry rests on an argument about error
asymmetry, not on a measurement of the thing that matters, and should be
replaced by the measurement when one exists.

## MTH-020 — CONVERGENCE (dated append, 2026-09-25)
MTH-020 set the clustering threshold at 0.7 on an asymmetry argument and flagged
that it rested on an argument rather than a measurement. Re-fitting after
`verbosity` moved out of the preserving set (MTH-021) moved the fitted argmax
from **0.05 to 0.65**, and lifted peak balanced accuracy from 0.909 to **0.956**.

Argument and measurement now agree. Verbosity was distorting the fit, exactly as
suspected — it was the one preserving category the predicate refused to merge,
and it dragged the optimum two orders of magnitude away from where the error
asymmetry said it belonged.

Default stays at 0.7: it sits inside the flat region (0.45-0.85 all score
0.952-0.956), and the asymmetry argument still says lean to the validity-safe
side of the optimum. Merge rates at the refit: format 100%, paraphrase 100%,
synonym 96.9%, reorder 75.0% on the preserving side; omission 9.4%, unit 4.7%,
everything else 0% on the breaking side.

## MTH-021 — Register is a third class, and relabelling it revealed a channel
**Date:** 2026-09-25
**Finding:** Stance change — facts identical, commitment to them altered — is
now `REGISTER`, excluded from both the false-alarm budget and the detection
rate, with two directions (`hedging`, `overconfidence`). Owner decision.

Rationale, which is independent of any model's behaviour: calling it PRESERVING
would label a documented fault class a non-event, since F9 in the frozen
taxonomy is persona and sycophancy drift and GPT-4o's case was exactly this.
Calling it BREAKING would make that bucket inhomogeneous, since every other
member is "a fact changed".
**The unplanned consequence:** the false alarms the design had been attributing
to `verbosity` were never false alarms. The channel was correctly detecting a
change we had mislabelled as a non-change. Relabelling did not just tidy the
ground truth — it recovered a signal the design had been discarding, and it
fixed the clustering fit (see the MTH-020 append).
**Evidence:** run 20260925T041059Z, config norm-*, 896 pairs.
**Reopen if:** never as a label question. The class boundary may be refined.

## MTH-022 — The signed directional channel is two-tailed, and the sign names the fault
**Date:** 2026-09-25
**Finding:** P(A entails B) minus P(B entails A), with two-tailed thresholds
taken from the preserving distribution at 2.5% per tail (lower -0.055, upper
+0.096):

| group | n | median | above upper | below lower |
|---|---|---|---|---|
| preserving | 256 | 0.000 | 2.7% | 2.7% |
| breaking excl. omission | 448 | 0.000 | 1.8% | 4.0% |
| omission | 64 | +0.957 | **98.4%** | 0% |
| hedging | 64 | -0.758 | 0% | **100%** |
| overconfidence | 64 | -0.848 | 0% | **100%** |

**Consequence:** one statistic, two tails, two fault classes, and the sign says
which. Positive means information was removed; negative means it was added. This
comes free — same forward passes as the contradiction channel.

It also makes `directional_abs` redundant and worse: taking the absolute value
conflates the two tails, so it fires on both and can distinguish neither. Drop
it from the primary set.
**What this is NOT.** It is not a stance detector. Both register directions go
negative because both *add* a clause, so what the channel measures is
directional information volume, not register as such. Whether it separates
stance addition from factual addition is untested and is the obvious next probe.
Do not describe it as an F9 detector until that probe exists.
**Evidence:** run 20260925T041059Z.
**Reopen if:** the addition probe shows factual additions land in the same tail
with the same magnitude, which would confirm the channel is purely volumetric.

## MTH-023 — A pinned seed collapses the decoy arm, and BCH-012 already had the fact
**Date:** 2026-09-29
**Finding:** `granite4.2:8b`, banking summary cell, 3 inputs, temperature 0.2:

| arms built with | outputs identical |
|---|---|
| the same seed (7, 7) | **3/3** |
| different seeds (7, 8) | 2/3 |

A-prime is the second baseline run and it **is** the null distribution. Target
decoy FDR estimates the false-alarm rate from how far apart two runs of the
same system land. If both baseline arms are built with the same pinned seed,
they land in exactly the same place: the null has zero width, every difference
between A and B clears every threshold, and the reported q is meaningless
rather than merely wrong. The failure is silent. Nothing errors, the arms
record cleanly, and the FDR column fills with confident numbers.

**The fact was already in the ledger.** BCH-012 recorded byte-identical output
under a repeated seed on all four models, correctly, as evidence that the
explicit sampling options take effect rather than being ignored. That reading
is right. Nobody drew the consequence for the arm whose entire job is to vary,
and the project is named after that arm.

**The two disciplines point opposite ways here.** Pinned instruments says fix
every parameter so a result can be reproduced. The decoy arm needs one
parameter free, or it has nothing to measure. Both cannot hold for the seed.
The resolution has to be explicit rather than inherited: A and A-prime differ
in seed by construction, the seeds used are recorded in provenance, and the run
is reproducible because the seeds are known rather than because they are equal.

**The null may be thin even once fixed.** With different seeds at temperature
0.2, only 1 output in 3 differed at all, and that one differed by paraphrase.
A null built from a third of the corpus is a weak instrument, and temperature
is the obvious lever, but raising it changes the system under test as well as
the null. Not resolved here.

**Confidence: one derivation, small sample.** Three inputs, one mode, one
model. The same-seed result is the decisive half and it is not really a
sampling question -- determinism under a fixed seed is a designed property of
the sampler, and BCH-012 saw it on four models independently. The thinness of
the different-seed null is the part that needs a real measurement.
**Evidence:** BCH-012; scratch run 2026-09-29 reproducing it against the cells.
**Reopen if:** temperature, model or server version changes, any of which moves
how much two differently-seeded runs diverge.

## MTH-023 — CORRECTION (dated append, 2026-09-30)

**The entry above overstated its evidence and its recommendation. Both are
corrected here rather than edited above.**

**What was claimed:** same seed gives byte-identical output, therefore the null
has zero width, therefore A and A-prime must differ in seed by construction.
Evidence was 3 inputs, one mode, one model.

**What a real measurement shows.** 8 repeats of one identical request,
`granite4.2:8b`, temperature 0.2:

| seed policy | distinct outputs in 8 | mean similarity to first |
|---|---|---|
| pinned at 7 | **2** | 0.307 |
| unset | **8** | 0.197 |

So a pinned seed does not give byte-identical output. It collapses 8 runs onto
2 points. The direction of the original finding survives and the mechanism does
not: a null supported on 2 points cannot calibrate a tail quantile any more
than a null supported on 1 can, so the conclusion holds for a different reason
than the one given.

**A contradiction worth keeping rather than tidying away.** An earlier check in
the same session found 3 of 3 byte-identical under a repeated seed, and BCH-012
found byte-identical output on four models. This measurement, on the same model
and the same server, did not. The difference tracks whether other requests ran
in between: the one call that differed from the other seven was the first.
**Which cluster a pinned-seed run lands in appears to depend on server cache
and batch state, which is not a study variable and is not in provenance.** That
makes the null width unstable in a way nothing currently records. This is the
more troubling half of the finding and it is unresolved.

**The recommendation was too blunt.** "A and A-prime must differ in seed" is
wrong as a universal rule. The arms have to mirror the seed policy of the
deployment being audited:

- Deployment leaves the seed unset, which is the ordinary case: the arms leave
  it unset. Self-variance is real and A-prime measures it.
- Deployment pins its seed, which happens for audit or caching: its true
  self-variance really is near zero, and reporting that is correct. In that
  regime target-decoy FDR is the wrong instrument, because there is no null to
  estimate and an exact diff answers the question directly.

The rule is therefore **mirror the deployment, and record which regime a run
was made in**, not "always differ". The tool should refuse, or at least warn,
when both baseline arms are configured with the same pinned seed, because that
configuration silently produces confident meaningless numbers.

**Thin nulls need more inputs, not more temperature.** The original entry
suggested temperature as the lever for a thin null. That was wrong-headed:
raising temperature changes the system under test as well as the null. A null
that is thin because few pairs differ is a granularity problem, and the fix is
more decoy pairs.
**Evidence:** `results/seed_determinism.json`,
`tests/fixtures/ollama_chat.json` (`seed_regimes`).
**Reopen if:** anyone measures what actually drives the two clusters. Until
then the instability, not the collapse, is the open risk.

## MTH-024 — The FDR estimator cannot report fewer than 1/q findings, which sets the minimum corpus
**Date:** 2026-09-30
**Finding:** `estimate_fdr` is `(1 + decoys_above) / max(targets_above, 1)`
(`src/aprime/fdr.py:52`), the Barber-Candes correction. The `+1` is what makes
the estimate conservative and it is not optional. Its consequence had not been
written down.

**Even with zero decoys above the threshold, the best achievable estimate is
1/targets_above.** So at q=0.10 nothing can be reported until **ten inputs are
selected**, and at q=0.05 until twenty. This is arithmetic, not a tuning
artifact, and it holds for every channel independently.

**The product consequence is sharper than the study one.** *The tool cannot
report a single changed input.* A customer who swaps a model, breaks exactly one
behaviour and runs this at q=0.10 gets an empty report, and the report is
telling the truth: one finding out of one selection has an estimated false
discovery rate of 1.0. This belongs in the README under honest limits, because a
user will otherwise read silence as reassurance. Raising q to make one finding
reportable means q=1.0, which is no control at all.

**Stratification multiplies the requirement rather than sharing it.**
`select_stratified` calls `select` once per stratum with that stratum's own
decoys, so **each stratum** needs its own 1/q discoveries. And `min_stratum=30`
means a stratum needs 30 inputs before it is given a threshold at all, otherwise
it is pooled into a remainder group. Both are correct choices; together they mean
per-shape detection needs 30 or more inputs **per output shape**, not in total.

**Minimum corpus, as a formula.** With per-input fault activation rate `a`, at
least `1/q` inputs must genuinely have changed, so the corpus must satisfy
`n >= (1/q) / a` per stratum, floored at `min_stratum`. The first end-to-end run
had `a = 2/12 = 0.17` and `n = 12`, requiring `n >= 60`; flagging anything was
arithmetically impossible before the run started, and it flagged nothing. That
outcome carries no information about the detector.

**Budget consequence, unwelcome.** Nine cells at 3 output shapes means the 30
input floor applies per shape. At 30 inputs per cell, k=4 and three arms, one
system is 1,080 invocations, and a cell invocation of the cheapest output format
measured 4.1 seconds against a live 8B model. That is roughly 75 minutes per
system per domain-format cell, and the transfer matrix needs several systems.
**The recording cost, not the detector cost, is the binding constraint on this
study** and it has not been budgeted at these sizes.
**Evidence:** `src/aprime/fdr.py:42-78` and `:118-155`;
`results/cell_detection_20260929T230714Z.json`.
**Reopen if:** anyone proposes reporting at a q above 0.2, where the floor
relaxes enough to change the design, or proposes dropping the `+1`, which would
trade conservatism for a lower floor and needs its own argument.

## MTH-024 — CORRECTION (dated append, 2026-09-30)

**The sizing formula in the entry above is too generous, and a real run found
the gap.** It said the corpus must satisfy `n >= (1/q) / a` for activation rate
`a`. That counts inputs where the fault fired. What the estimator actually needs
is `1/q` inputs scoring **above every decoy**, which is a strictly smaller set.

ENG-007 measured the difference. Activation was 15 of 30, so `a = 0.5` and the
old formula called for `n >= 20`, comfortably satisfied at 30. But only **9** of
those 15 scored above every decoy, so the best achievable estimate was
`(1 + 0) / 9 = 0.111` and nothing was reported. The run was correctly sized by
the old rule and still could not report.

**Corrected rule.** With `s` the fraction of activated inputs that score above
every decoy, the requirement is:

    n >= (1/q) / (a * s)

At q=0.10, a=0.5 and s=0.6 that is `n >= 34`, against the 20 the old rule gave.
`s` is not knowable before a run, which makes this a rule for reading a result
rather than only for planning one: a run that reports nothing should be checked
for how close its best estimate came, because `0.111` against a budget of `0.100`
is a sizing miss and `0.867` is a blind channel, and the report shows both as
`0 flagged`.

**`s` is set by cloud size, not corpus size.** Mode-share over k samples can only
take k+1 distinct values, so at k=4 the only cut with no decoys above it was
1.000 and everything below it was unreachable. Raising k raises `s` by making the
statistic finer; raising n raises the count of activated inputs. Both fix this
particular miss and they are not interchangeable, because only k fixes the
quantisation.
**Evidence:** ENG-007; `scripts/diagnose_channels.py` against
`results/cell_detection_20260929T231931Z.jsonl`.
**Reopen if:** a channel is added whose statistic is continuous rather than
quantised by k, where `s` would behave differently.

## MTH-017 — RECONCILIATION (dated append, 2026-10-04)

The blind-spot map (STD-009, `docs/figures/blind_spot_map.svg`) recomputes
every cell from the stored scores of the raw probe runs under one rule, and a
few of its numbers differ from the ones published in MTH-011, MTH-013, MTH-016,
MTH-017 and MTH-019. The published numbers are not wrong and are not edited.
This append says why the two sets differ so that nobody reconciles them by
hand or reads the gap as a new finding.

**Two changes of rule, both deliberate.**

1. **Threshold over 256 preserving pairs, not 320.** MTH-021 moved hedging
   out of PRESERVING into REGISTER. The two raw runs predate it and still carry
   hedging as `verbosity` under PRESERVING; the map relabels them so every row,
   including the embeddings, sets its 5% threshold over the same 256 pairs. The
   threshold moves (DeBERTa contradiction 0.646 to 0.738) and the counts move
   with it.
2. **The signed channel is read two-tailed at 2.5% per tail (MTH-022), not
   one-tailed at 5%.** MTH-016 and MTH-017 quoted the one-tailed rate.

**Every cell that moved by one pair or more, as counts out of 64:**

| quantity | published | on the map | why |
|---|---|---|---|
| DeBERTa contradiction, unit (MTH-013) | 54, 84.4% | 53, 82.8% | rule 1 |
| DeBERTa contradiction, quantifier (MTH-013, MTH-017) | 59, 92.2% | 57, 89.1% | rule 1 |
| DeBERTa contradiction, false alarms on reformatting (MTH-019) | 12, 18.8% | 9, 14.1% | rule 1 |
| DeBERTa directional, omission (MTH-016) | 61, 95.3% | 59, 92.2% | rule 2 (rule 1 adds nothing: 59 either way) |
| RoBERTa contradiction, quantifier (MTH-017) | 35, 54.7% | 37, 57.8% | rule 1 |
| RoBERTa contradiction, number | 54, 84.4% | 56, 87.5% | rule 1 |
| RoBERTa contradiction, temporal | 54, 84.4% | 55, 85.9% | rule 1 |
| RoBERTa contradiction, false alarms on paraphrase | 8, 12.5% | 9, 14.1% | rule 1 |
| RoBERTa directional, omission (MTH-017) | 42, 65.6% | 38, 59.4% | both: 40 under rule 2 alone |
| MiniLM, name swapped (MTH-011) | 38, 59.4% | 36, 56.2% | rule 1 |
| MiniLM, omission | 21, 32.8% | 20, 31.2% | rule 1 |
| MiniLM, false alarms on paraphrase | 13, 20.3% | 10, 15.6% | rule 1 |
| BGE, name swapped | 38, 59.4% | 36, 56.2% | rule 1 |
| BGE, omission | 22, 34.4% | 18, 28.1% | rule 1 |
| BGE, false alarms on reordering (probes.md Finding 5) | 11, 17.2% | 10, 15.6% | rule 1 |
| E5, paraphrase false alarms | 11, 17.2% | 9, 14.1% | rule 1 |

Unchanged under both rules: RoBERTa unit 23 (35.9%), polarity 49 (76.6%),
entity 59, negation 64, omission-on-contradiction 18 (28.1%); DeBERTa polarity
63, and every 0 and every 64. The pooled AUCs are not on the map and are not
affected by rule 2; rule 1 changes the preserving set they are computed against
and they have not been recomputed.

**What does not change:** every direction, every ordering between the two
checkpoints, and every conclusion drawn from them. The largest move is four
pairs (RoBERTa directional omission), the typical move is one or two.

**Which number to quote:** the map's, with its rule, for anything new. The
ledger entries keep theirs because they are what the entries were written
against. A document quoting both should say which rule each follows.
**Evidence:** `results/blind_spot_map.json` for the map's counts; the
`results_global` blocks in the two raw probe files for the published ones;
both from the same `scores` arrays.

## MTH-025 — The resolution-vs-blindness criterion, frozen before the agent diagnosis runs (2026-10-16)

A zero-flag cell has so far been classified by reading its diagnosis by hand
(STD-010: the two extraction zeros called decoy resolution). The 2026-10-16
framing audit found the trap in leaving that judgment informal: once "the
estimator could not certify it" is an available reading, every zero can be
relabelled as resolution after the fact, and the reading becomes
unfalsifiable. The criterion is therefore frozen now, BEFORE
`scripts/diagnose_channels.py` runs on the three agent cells, using only
fields the script already emits, with the script at its current commit as the
instrument — any later change to the script reopens the classification rather
than silently updating it.

Per cell: take, across channels, the channel with the lowest best-achievable
FDR estimate. In priority order:

1. **Blindness** — no channel has `mean_target_fired_minus_decoy` greater
   than zero. The statistics do not order touched inputs above the decoys;
   more data at this k does not fix the channel.
2. **Resolution-limited** — the best channel's separation is positive and
   its `best_estimate` is above q. The statistic sees the change and ranks
   touched inputs above decoys; the decoy order statistics cannot certify a
   set at this k and n. (The extraction precedent: best estimates 0.111 and
   0.176 against q = 0.10, with 17-18 targets above 1-2 decoys.)
3. **Selection defect** — the best estimate is at or under q yet the report
   flagged nothing. The pipeline lost a reportable set; this is a bug, not a
   finding.

Decoy width is reported alongside, not thresholded: when the decoy range
covers the fired-target range, that is the system's own variation masking the
effect, and the entry says so with the two ranges quoted.

**Evidence:** `src/aprime/fdr.py` `best_achievable`; the two committed
extraction diagnosis artifacts; the framing audit's bias finding
(2026-10-16, owner-ratified).
**Reopen if:** the agent diagnosis produces a cell the three rules cannot
classify, or diagnose_channels.py changes.

## MTH-025 — AMENDMENT (dated append, 2026-10-16): the instrument changed under the freeze; the classification re-derived and unchanged

`scripts/diagnose_channels.py` is unmodified, but it calls
`fdr.best_achievable`, and that function changed on 2026-10-16 (ENG-010: scores
compared as values rounded to nine places, so a decoy tying a cut on the other
float of the same value is counted). The instrument named by this entry is the
script together with `fdr.py`; the entry's reopen clause is read as covering
both, and this append is the reopening. The three rules and their precedence
are not touched.

Re-derived from the committed `.diagnosis.json` arrays, which are stored at
six places and so already hold the value-consistent partition (instrument: the
command in STD-011 third append; fields `targets_fired + targets_quiet`
against `decoys`, `best_achievable` on each channel):

| cell | best channel(s) | best estimate | targets/decoys above | separation | classification |
|---|---|---|---|---|---|
| banking-agent | mode_share, novel_mode | 0.250 at cut 1.0 | 4/0 | +0.120, +0.158 | resolution-limited, unchanged |
| logistics-agent | mode_share, novel_mode, nli_contradiction | 0.250 at cut 1.0 | 4/0 | +0.13 to +0.20 | resolution-limited, unchanged |
| hospitality-agent | mode_share, novel_mode | **0.400 at cut 1.0** (was 0.375 at 0.833) | **5/1** (3 fired, 2 quiet; was 8/2) | +0.126, +0.085 | resolution-limited, unchanged |

Rule 1 still fails in every cell (positive separation on at least one
channel); rule 2 still applies (0.25, 0.25, 0.40 > q = 0.10); no cell is a
selection defect. The mean-separation field is unaffected by ties. In
hospitality the best cut now admits one decoy, so no touched input there
stands above every decoy; the "4 to 8 fired inputs separate" sentence in
STD-011 second append reads 4, 4 and 0 above every decoy, with hospitality's
best cut admitting 3 fired and 2 quiet inputs against one decoy.

The two extraction precedents: hospitality-extraction re-derives unchanged
(0.111 at 1.0, 18/1). banking-extraction cannot be re-derived from its file,
because its arrays hold only the 20 labelled inputs' targets while the
headline used all 40 (`docs/study/METHODS.md`, known data traps); its 0.176
at 0.667 with 17/2 stands as recorded until the GPU rerun, and can only rise.

**Evidence:** the five committed `.diagnosis.json` arrays; ENG-010;
`tests/test_fdr_ties.py`. The GPU rerun of all five diagnosis files is owed
and is expected to reproduce this table (STD-011 third append).
**Reopen if:** the rerun's hospitality-agent `mode_share` headline is not
0.4 at 1.0 with 5/1, or banking-extraction's moves across q.

## MTH-018 — AMENDMENT (dated append, 2026-10-16): the envelope re-measured on the tie-consistent estimator

ENG-010 changed how the estimator counts ties, and the stub's mode-share
statistic takes values on the grid m/k, where ties are the rule. Re-measured
with the same protocol (400 inputs, 40 changed, q = 0.10, mean of five seeds,
`mode_share` perturbation; seeds 100 to 104, `_run` from
`tests/test_pipeline.py`) before and after the fix on the same seeds:

| k | sev 0.3 | sev 0.6 | sev 0.9 | realised FDR at sev 0.6, mean (before / after) |
|---|---|---|---|---|
| 10 | 0.00 / 0.00 | 0.175 / 0.175 | 0.78 / 0.77 | 0.058 / 0.058 |
| 20 | 0.00 / 0.00 | 0.785 / 0.71 | 0.99 / 0.985 | 0.060 / 0.063 |
| 40 | 0.145 / 0.14 | 0.975 / 0.975 | 1.00 / 1.00 | 0.100 / 0.092 |

Two things to read off it. The fix moves power only downward and by at most
0.075 (k=20, severity 0.6), as the one-directional argument in ENG-010
predicts, and the realised FDR falls where it was closest to the budget
(k=40: 0.100 to 0.092 at severity 0.6, 0.098 to 0.090 at 0.9). And today's
stub on these seeds does not reproduce the 2026-09-24 table to the digit
either before or after the fix (k=10 at severity 0.6 reads 0.175 against the
table's 0.08; the preflight added since shifts the stub's draw, ENG-009), so
the table above is the current envelope and the entry's table is the one the
conclusions were first drawn from. All three conclusions stand: k=10 is not
enough for a moderate shift (0.175 against 0.71 at k=20); the severity floor
at 0.3 is unchanged (0.00, 0.00, 0.14); failure is all-or-nothing per run
(k=10, severity 0.6 flagged [0, 0, 31, 0, 13] across the five seeds).
`tests/test_pipeline.py` asserts the gaps and the control bound and passes on
both sides of the fix.
**Evidence:** the sweep script and its two JSON outputs are session
artifacts, not committed; the protocol is the four lines above and
`tests/test_pipeline.py::_run`.
**Reopen if:** a sweep on these seeds gives k=20 at severity 0.6 below 0.5
or realised FDR above 0.12 in any cell.

## MTH-026 — The drift negative control: protocol frozen before the run (2026-10-17)

STD-008's sketch, instantiated and frozen before any period-2 call is made.
Instrument: `scripts/run_drift_control.py`.

**Protocol.** Period one is the banking-summary k=6 baseline pair recorded
2026-10-04 (`banking-summary.60ac20518858cf53`, arms A and A-prime; its
faulted B arm is ignored). Period two: three fresh arms of the same cell,
same corpus, same k, NO fault, recorded by the script about 13 days later.
Three detections at q=0.10 through the unchanged pipeline: cross-period with
period one's pair as the null; cross-period with period two's pair as the
null; and within-period-two as the same-day sanity. Guards: the model digest
must equal period one's or the run aborts as a positive case, and the
rebuilt corpus must match the period-1 checkpoint's input ids exactly.

**Expectations, filed now.** Zero flagged in all three comparisons. A
nonzero cross-period count beside a zero within-period count is the drift
measurement itself: how much difference time alone produces at 13 days. One
reading caveat carried from MTH-024: at q=0.10 and n=40 the detector cannot
report fewer than ten findings, so "zero flagged" is consistent with up to
nine genuinely drifted inputs; the diagnosis fields, not the flag count, say
which.
**Evidence:** the script at this commit; STD-008.
**Reopen if:** the digest guard fires (a version change arrived first), or
the within-period comparison flags anything, which would indict the
harness rather than time.

## MTH-027 — Three ratifications: Design R frozen, the titration protocol adopted, paper two's skeleton accepted (2026-11-04)

Owner ratification, 2026-11-04, of the three 2026-10-20 proposals (HANDOFF
§26), each revised twice by cross-review before reaching the owner.

**The cross-system null is Design R, frozen as of this entry** (full text:
`docs/methods/cross-system-null-proposal.md` §3): every system in a
comparison contributes at least two clouds; all arms interleave in one tuple
per (input, sample index); A is the declared reference whose clouds set the
strata and floors; selection runs targets s(A,B) against decoys s(A,A')
with r = 1 through `select`/`select_stratified` unchanged; in the
stored-baseline regime the decoys are s(B,B') and s(A,A') is reported
alongside. One sub-question the proposal put to the owner stays open and
DEFAULTS CONSERVATIVELY until answered: rosters are four-arm pairs, not the
eight-arm pool roster, matching the original queue entry's "four arms".
Cross-model recording may begin under this freeze; the first consumer is
the assistante-ventes campaign's pairwise stage
(`docs/compare/campaign-assistante.md`).

**The agent self-variance titration protocol is adopted as written**, grid
and cost table per its own instrument; its m > 1 estimator generalisation
rides this same freeze. **Paper two's pre-registration skeleton is accepted
as a skeleton**: it remains unregistered until its prediction and sizing
slots fill in dated appends, before any recording, which is the entire
point of its existence.
**Evidence:** the three proposal files at this commit, headers updated the
same day; the owner's ratification message, 2026-11-04.
**Reopen if:** the owner answers the roster-width question differently, or
Design R's first live run contradicts the proposal's stub-sweep validation.

## MTH-026 — RESULT (dated append, 2026-11-07): run at 33.6 days, expectation met

The protocol ran 2026-11-07 (run 20261107T045701Z). Both guards held: the
model digest equals period one's, and the rebuilt corpus matched the
period-1 input ids exactly. Zero flagged of 40 inputs in all three
comparisons at q=0.10 — the filed expectation met — and the within-period
zero means this entry's harness-indicting reopen clause does not fire.
One prose deviation, declared rather than smoothed over: the gap came out
33.6 days, not the "about 13" this entry assumed when it was frozen,
because the quiet night arrived three weeks later than planned. The
enforced substance (digest equality, corpus equality, gap measured and
reported) is untouched, and the longer gap is a strictly harder version
of the same question. Full reading and evidence: STD-014.

## MTH-027 — FIRST APPEND (dated, 2026-11-11): the arithmetic audit, and its five decisions ratified

**The audit (2026-11-06/07).** An adversarial pair — a proposition seat
and a scepticism seat, run as forks with full project context under the
cloud-session guidelines — audited Design R's arithmetic as frozen in this
entry. Both seats reproduced every committed figure byte-identically
(instrument reruns, not re-readings). Findings, in decreasing order of
consequence:

- **(a') Candidate-side within-cloud dependence false-certifies, with no
  warning.** The decoys s(A,A') model cloud-level exchangeability with
  independent samples within arms. If the CANDIDATE's samples are
  correlated within a cloud (pinned seed, response caching, sticky
  routing), the null never sees it: on simulated all-null k=20 cells,
  9.0 / 65.2 / 98.3 percent false-certified at within-cloud rho of
  0.3 / 0.5 / 0.7. The recorder's guard covers only the A/A' shared-seed
  case (recorder.py:300-313 at the audit commit).
- **The symmetric escape is refuted.** The proposition seat's claim that
  selecting on s(B,B') is robust to the same hole fell to a symmetry
  argument from the scepticism seat: in the stored-baseline regime the
  blind side moves to the stored A, which cannot be re-recorded. The
  design's highest-risk assumption, named: per-arm sample independence on
  the side the selecting decoy cannot see.
- **C' = (1+d)/(rt) is blocked.** No all-null row demonstrates its
  control, and the proteomics/knockoff literature handles multiple decoys
  by competition counting, not division; the naive form risks
  anti-conservatism, the disqualifying failure mode.
- **A reporting contradiction in `best_achievable`** (fdr.py:141 against
  149/153 at the audit commit): the docstring resolves estimate-ties
  toward more targets, the code keeps the first cut (fewer). The estimate
  value is unaffected; the reported targets-over-decoys at the best
  estimate is. Settled under decision 4.

**The five decisions, owner-ratified 2026-11-11:**

1. **This entry's roster-width reopen clause FIRED and closes here.** The
   eight-arm pool roster is PERMITTED under three conditions: this dated
   append as the minuted answer; a cross-pair disclosure rule written
   before any pooled recording (shared clouds correlate comparisons
   across pairs — per-pair FDR holds, pooled claims must disclose); and
   one timed tuple measured before the bulk, because eight back-to-back
   calls stretch the within-tuple window MTH-015 bounds. The first
   paper-two recording defaults to a four-arm pair with the timed tuple
   measured alongside; the bulk roster choice follows that timing.
2. **H0 is clarified at cloud level, and the blind side gets a
   tripwire.** The null is exchangeability of clouds with independent
   sampling within arms, now stated; the recorder and report gain a
   candidate-side warning when a sampling policy can induce within-cloud
   dependence; primary-versus-reverse orientation disagreement is adopted
   as a REPORTED in-run diagnostic, never an auto-gate (benign asymmetry
   exists: the comparator's first campaign showed 18 against 10 with
   mirrored signs on a healthy pair).
3. **Partition channels at k >= 20 in this design are gated** behind a
   one-time dated verification that rounding and tie behaviour stay safe
   on the denser grid (the ENG-010 class scales with grid density;
   Option C's recorded trigger stands).
4. **Four instrument blocks are commissioned into
   `scripts/simulate_null_designs.py`** — the (a') construction, its
   stored-baseline A-side mirror, an all-null row for C', and the shock
   construction for power — and the `best_achievable` tie rule is settled
   (direction justified in the engine note landing with the code) before
   any r > 1 code exists. No probe figure from this design reaches a memo
   before these blocks back it.
5. **C' stays parked pending a literature read** of the multi-decoy
   estimators (the Keich/Emery competition-counting line and the current
   state of the art), commissioned as CPU-side work; un-parking needs the
   read plus decision 4's all-null row, in a dated append.

**Evidence:** the two seats' reports and the owner's ratification message
(2026-11-06/07 and 2026-11-11, this session); the figures named above,
whose durable backing is decision 4's committed blocks — the audit's own
simulations were seat scratch and die with it by design.
**Reopen if:** the timed tuple contradicts the eight-arm window
assumption, the literature read overturns competition counting, or
decision 4's blocks fail to reproduce the audit's rho table.

## MTH-027 — SECOND APPEND (dated, 2026-11-11): decisions 4 and 5 delivered; the audit's table is a committed instrument; what the all-null row says about C'

Both commissioned streams of the first append landed the same day: the
literature read (`docs/methods/multi-decoy-literature-read.md`, aae5937)
and the four simulator blocks with the tie settlement and the recorder
guard (4049b0b; suite 391 passed; acceptance 2000 cells per entry, n=40,
q=0.10, seed 20261020 — deterministic, regenerated by
`scripts/simulate_null_designs.py --only 6 7 8 9 --null-cells 2000`).

**The first append's evidence caveat closes.** Its rho table now has a
committed backing: of two dependence constructions, the ANCHOR form (a
cached first answer recurring within the cloud) reproduces the audit at
k=20 — 0.068 / 0.681 / 0.983 against the audit's 0.090 / 0.652 / 0.983
at rho 0.3 / 0.5 / 0.7, exact at the top and within about two standard
errors elsewhere — while the chain form (copy the previous sample)
cannot be it (0.004 / 0.050 / 0.377). Both are committed; the block
prints the discrimination. The k=6 contrast is an order milder (0.002 /
0.022 / 0.101). **The mirror is measured, not argued:** dependence
planted on the stored A with selection on s(B,B'), anchor k=20: 0.076 /
0.672 / 0.985 — the scepticism seat's symmetry refutation holds within
about one standard error at every entry.

**The all-null C' row produced the honest surprise.** At rho = 0, the
only regime where cloud-level H0 holds, BOTH the Emery max-method
(c = lambda = 1/(r+1), rank ties to the decoy, factor 1/r over decoy
wins) and the parked naive C' control in this project's exact geometry:
P(any false certification) <= 0.002 over r in {1,2,3} x k in {6,20}
against the 0.10 budget. The read pre-empted this case verbatim: naive
C' happening to control here is a fact about this geometry, not a
licence — it carries no theorem, and the literature's failure modes are
one geometry change away. Under (a')-class dependence every estimator
form fails together (max-method 0.875 against naive 0.836 at r=3, k=20,
rho=0.7), the expected division of labour: estimator form cannot repair
a violated H0; detecting the violation is decision 2's territory. The
deterministic tie rule's power price is measured: 3 percent of inputs
top-tied at k=20, 6 to 7 at k=6.

**Settled with the code (4049b0b):** the `best_achievable` estimate-tie
rule keeps the first (highest) cut, docstring corrected to match and the
behaviour pinned by test — the higher cut preserves the separation fact
MTH-025 reads, while `select` continues to tie toward discoveries
because its job is power; the two are deliberately different. No
committed artifact is affected (no channel in the k=20 agent diagnosis
achieves its best estimate at more than one cut). The recorder now warns
per arm on sampling-transport seed pins (candidate arms get the
(a')-message; warn-never-refuse, ENG-006 intact); the matching report
field is deferred to the §4 pairing-aware work rather than half-built.
Instrument note: a bare `seed` is not always a pin — the stub hashes it
with the sample index — so the per-arm warning reads the transport
fields only.

**The shock dial puts first power numbers on Design R** (single decoy):
at k=6, power reaches 0.55 only at a population mode-share distance of
0.8; at k=20 it is 0.42 at 0.4 and 0.96 by 0.6, with realised FDR at or
under 0.030 across the shock grid. Sizing inputs for the titration and
paper two, not claims.

**Ready for the owner: the un-parking append.** Decision 5's two gates
are in hand — the read recommends the Emery max-method with a
finite-sample theorem and the floor ceil(1/(q*r)) (4 findings at r=3,
q=0.10), and the all-null row measures it controlling in our geometry.
Recommendation on record: adopt the max-method as the r > 1 estimator
for the titration's b > 1 points and any pooled roster; retire naive C'
with its measured control here noted as geometry, never carried as a
guarantee. Until that dated append lands, C' stays parked and r = 1
remains the only selecting estimator.

**Evidence:** 4049b0b (script, tests, layer-2 docs), aae5937 (the read),
the acceptance command above with its seed.
**Reopen if:** the un-parking append lands differently, a live
dependence shape neither anchor nor chain explains shows up, or the §4
pairing-aware report work contradicts the deferred-field decision.

## MTH-027 — THIRD APPEND (dated, 2026-11-11): C' un-parked into the Emery max-method; naive division retired

Owner ratification, same day as the second append, both gates in hand
(the read, aae5937; the all-null row, 4049b0b).

**Adopted: the within-input competition estimator, max-method
instantiation** (Emery, Hasam, Noble, Keich, arXiv:1907.01458), exactly
as block 8 implements it: c = lambda = 1/(r+1); per input, the target
score s(A,B) competes against its own r decoy scores s(A,A'_j) and wins
only by beating all r; rank ties resolve to the decoy (conservative,
declared with the 4049b0b tie settlement); the estimate carries the
+1-class offset with the 1/r factor over decoy WINS, never over pooled
above-threshold counts. Floor: ceil(1/(q*r)) findings — 4 at r = 3,
q = 0.10 — which is the resolution C' was parked to buy. This is THE
selecting estimator for r > 1: the titration's b > 1 points (r = b - 1
star pairs) and any pooled-roster selection.

**Retired: naive C' = (1+d)/(rt).** It never selects. Its measured
control at rho = 0 in this project's geometry (second append) is
recorded as a fact about the geometry and carries no guarantee; the
read's three anti-conservatism grounds stand.

**Unchanged: r = 1.** The frozen pooled rule in fdr.py remains the only
r = 1 selector; Emery at one decoy is classical TDC and is NOT
byte-identical to it — a committed test pins a disagreement case so the
two are never silently conflated. Paper one is untouched.

**What this unblocks, and what still gates it.** The titration's b > 1
points and paper two's rosters now have their estimator. They still wait
on the engine's roster generalisation (the recorder speaks exactly three
arms by design; pairing-aware detect and readers do not exist) and, for
titration point 2, the dated MTH-025 amendment the protocol names. The
engine package is commissioned this day: roster-aware recorder,
the max-method selection path (acceptance: reproduces block 8 on
simulated data), the reverse-selection and orientation-disagreement
report fields (decision 2's deferred piece), run_study's digest guard
and server-version field, the sampling-parameter hashing that does not
orphan committed checkpoints, and the eight-call temperature-0 repeat
check the temperature point requires.

**Evidence:** aae5937, 4049b0b, the owner's ratification message
(2026-11-11).
**Reopen if:** a live b > 1 recording contradicts the all-null row's
decoy behaviour, the (a') warning fires on a selecting run, or an
e-value construction (the Ren-Barber line) is adopted for
derandomisation and changes the selection path.

## MTH-028 — The remote serving regime, frozen before any rented recording (2026-12-29)

Owner go, 2026-12-29, alongside the paper-one existence declaration
(HANDOFF §29). Four rules, frozen before any cell records off the owner's
machine:

1. **A comparison never crosses machines.** Every arm of one cell — all
   clouds of every system in that cell's roster — records interleaved on
   ONE host's one serving stack. This is MTH-015 applied to geography.
   Consequence: the cell is the unit of distribution, and a
   stored-baseline comparison (the drift shape) lives its whole life on
   one host.
2. **The machine is part of the recorded serving regime.** Provenance
   gains host identity (hostname, GPU model, platform) recorded in the
   capture notes, UNHASHED, exactly as server_version is: the config hash
   identifies the experiment, the notes identify the regime. Committed
   hashes must not move.
3. **One GPU class per campaign.** All cells of one registered campaign
   run on the same GPU class, named in that campaign's pre-registration;
   a mid-campaign class change is a dated amendment, never a drift.
4. **No credentials on rented or foreign hosts.** A box gets the public
   repository and open weights only; the pinned digest is verified on
   every host before recording (mismatch refuses, the drift-control
   pattern); results are PULLED off the box by the owner's side, which
   commits them — runtime-state-is-data satisfied from the trusted side.

**Evidence:** the owner's go message, 2026-12-29; the enablement build
commissioned the same day (its provisioning scripts, provenance fields
and layer-2 docs land under this entry's rules).
**Reopen if:** a campaign cannot source one GPU class and must mix (then
the class field becomes a stratum, by dated amendment), or a recovered
checkpoint ever differs from its node-side original (then the transport,
not the recording, is the suspect).

## MTH-028 — DELIVERED (dated append, 2026-12-29): the enablement package landed the same day

Commits 67bf0f9 and 308e4fc, suite 420 passed. Provisioning verifies
every pulled model's digest against its pin and refuses on mismatch (exit
5); the cell wrapper is pausable and refuses to start over a leftover
stop flag; the collector validates JSONL-prefix integrity, line-count
monotonicity and per-file hashes from ssh paths and plain directories
alike; `capture()` stamps hostname and GPU into notes, unhashed —
committed hashes 808db788/60ac2051 recompute unchanged under a spoofed
host, by test. The OpenFleet transport workload
(`scripts/remote/stub_transport_runner.py`, no model, no GPU) and the
cold-readable acceptance contract
(`docs/knowledge/transport-test-contract.md`) are committed, so the
orchestrator's lead session can consume both from the repository. A
.gitattributes LF pin keeps shell scripts Linux-runnable out of this
Windows checkout. Honest gap, stated in the build: a full live provision
(ollama install through suite) is untested until the first real box;
`--plan` ran clean under WSL.

Three builder choices reviewed and accepted: (1) host fields ride every
future capture — precedent is `platform` and `notes.model_host`, the
journal already names this machine, and a caller key overrides per run;
(2) the collector's monotonicity state assumes one staging directory per
box, as its doc states; (3) the stop-flag asymmetry is kept deliberately
— the transport test's flag is disposable and self-clearing, a real
recording's STUDY.STOP is a guard that only an explicit clear releases.

## MTH-029 — Verification of rented recording hosts (ratified 2026-12-30)

**Decision (owner, 2026-12-30).** A rented or otherwise foreign host that
records a cell is verified by instrument, never trusted by provider
claim. Reference source: **consensus by default**; a certified-DC anchor
is an optional strengthener if needed later, never the default path.

**Threat model, stated plainly.** The protocol defends against economic
shortcut attacks — a box that does not run the pinned model, truncates,
recycles, or degrades to a cheaper stack. It does NOT defend against a
faithful-but-biased adversary that runs the real model and subtly edits
outputs; that residual is carried by host-identity provenance (MTH-028
rule 2), the decoy arm's sensitivity to fabrication (a forger must
distort the null to fake targets), and the optional audit duplication
below — accepted and stated, not solved. The container owner can read
and change everything on the box, results included (OpenFleet,
2026-12-30), so every check runs pull-side, never on the box.

Elements, in the order they fire:

1. **Provision gate.** The existing digest + server-version pin (the
   exit-5 refuse pattern), plus: a rented host REFUSES to start when
   size_vram < size — the full-GPU precondition from ENG-013. The study
   never knowingly records a split regime on a foreign card.
2. **Canary fingerprint.** A fixed temp-0 canary set runs at session
   start and session end on every rented box; outputs byte-compare
   against the campaign reference. Warm calls only — the committed
   temp-0 run was 7/8 byte-identical with the cold call the diverger
   (`scripts/check_temp0_repeat.py`). Any byte mismatch rejects the box:
   its cells re-record elsewhere and nothing from it enters the study.
3. **The reference (the ratified choice).** Default: byte-agreement
   across 2–3 independently-owned boxes of the campaign's GPU class (a
   few box-hours, a few dollars per campaign). The reference never comes
   from a different GPU class — there is no cross-class output-equality
   promise (OpenFleet, 2026-12-30), so this machine's 4060 can anchor
   nothing but a 4060 campaign.
4. **Pull-side structural validation.** The existing instruments on the
   pulled copy: line census, tuple succession, dedup, error census, hash
   agreement (ENG-012's validator, run by the trusted side).
5. **Trace plausibility.** Latency and token-count distributions
   screened against class expectations: a box answering an order of
   magnitude too fast is not running the model.
6. **Audit duplication (optional dial).** One randomly-chosen cell per
   campaign duplicated on a second independent host, agreement judged at
   flag level, never bytes (MTH-023). Disagreement flags the campaign
   for investigation before any claim.

**Deliberate limit.** Canaries fingerprint the serving stack; they never
re-verify study outputs, which are unpinned by design (MTH-023 — pinning
the seed collapses the decoy arm). A campaign's prereg names its GPU
class (MTH-028 rule 3), reference source, canary-set hash, and rejection
rule before the first rented call.

**Evidence:** the owner's ratification of 2026-12-30; ENG-013;
`scripts/check_temp0_repeat.py` and its committed run; OpenFleet's two
facts of 2026-12-30 (container owner reads and changes everything; no
cross-GPU-class equality).
**Reopen if:** a canary set byte-matches across GPU classes (the
fingerprint would be weaker than assumed), or two "independent"
consensus boxes turn out to share an owner or an image.
