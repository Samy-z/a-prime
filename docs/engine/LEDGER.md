# engine — LEDGER

Append-only settled findings about the detector implementation. Prefix
`ENG-###`. Never edit an entry in place; correct it with a dated append below.
**Grep this file before investigating anything.**

Entry format: id, date, finding, consequence, evidence, reopen-if.

---

> Statistical constraints binding this seat are settled in
> `docs/methods/LEDGER.md`. Read MTH-002, MTH-005, MTH-006 and MTH-007 before
> writing any comparison code.

## ENG-001 — Replay is grouped by input, not by sample index
**Date:** 2026-09-25
**Finding:** All k*3 calls for one input share a prompt prefix, so a server with
prompt caching pays prefill once per input instead of once per call. On the
measured hardware that is the difference between roughly twenty days of prefill
and a few hours — larger than any other scheduling choice available (BCH-010).
**Why it does not weaken MTH-015:** that guarantee is about the *triple*. A,
A_prime and B for one sample must share conditions, and grouping puts them
closer together in time, not further apart. The triple stays atomic under both
schedules, with a test asserting it.
**What it does change:** grouped, an input's k samples come from one short
window rather than across the whole run, so the noise floor measures
short-timescale variability. That is acceptable because B for that input sits in
the same window and the comparison stays internally consistent — but the floor
no longer captures drift across the run.
**Mitigation:** every sample carries a wall-clock `ts`;
`Recording.wallclock_span_s()` reports how far apart the two timescales are, and
`spans_utc_date_boundary()` flags the specific case BCH-009 found, where a
template interpolates the date into a hidden system prompt.
**Consequence:** `group_by_input=True` is the default. `False` remains available
and costs the prefill.
**Evidence:** throughput measurements in BCH-008/BCH-010; scheduling tests in
`tests/test_resume.py`.
**Reopen if:** a serving stack without prefix caching is adopted, which removes
the benefit and restores the case for spreading samples across the run.

## ENG-002 — Exact-match clustering saturates on any text-modifying fault
**Date:** 2026-09-25
**Finding:** A severity titration over six injections at severities 0.10 / 0.25
/ 0.50 / 0.90 (120 inputs, k=12, q=0.10, realistic multi-sentence outputs)
returned **100% recall and 0% false alarms in every one of the 24 cells**,
including the lowest rung.

That is not a result, it is a saturated instrument. Under exact-match
clustering any injection that alters the output string produces a mode the
baseline never emitted, so mode-share distance and novel-mode mass both go to
1.0 regardless of how much text changed. The ladder measures whether the string
changed, never how much.
**Consequence, and it splits by output type.** For **structured output** this
behaviour is arguably correct — a schema is either honoured or it is not, and
"any change matters" is the right posture. For **prose** it is useless, and a
severity claim derived from the exact-match path would be an artifact of the
clustering rather than a property of the detector.

So: the exact-match path can validate FDR control, which it did (MTH-018), and
**cannot produce a minimum-detectable-severity figure**. BCH-004 requires those
figures, so they must come from the semantic path.
**Evidence:** `results/titration_20260925T043826Z_ac37a9c464904ea5.json`,
`scripts/titration.py`.
**Reopen if:** never for exact match. The semantic run is the measurement that
matters and is pending.

## ENG-003 — Clustering is recomputed three times per comparison; counted once
**Date:** 2026-09-25
**Finding:** `detect()` calls `cluster_jointly` once per statistic, so the same
partition is derived three times per comparison. With exact-match clustering
that is free. With the NLI predicate it triples the dominant cost of the entire
detector.

The reported cost counts only the first pass, because the three produce
identical partitions and counting all three would treble a figure the caller
incurs once conceptually. That makes the reported number honest about the work
that *needs* doing and silent about waste, which is the wrong way round.
**Consequence:** cluster once per (input, arm-pair) and pass the partition to
all three statistics. Recorded as pressure rather than fixed, because the fix
touches the detector's inner loop and the semantic titration currently running
would have to be re-run against the change.
**Measured meanwhile:** on the exact-match path over 300 inputs at k=12,
normalisation collapsed **14,400 samples to 1,580 distinct strings (11%)**.
That 9x reduction is what makes a cross-encoder predicate affordable at all,
and it is measured rather than hoped for.
**Evidence:** `scripts/demo_detect.py` cost line.
**Reopen if:** fixed — then this entry gets a dated append saying so.

## ENG-004 — Semantic clustering produces real gradation, and hides F7 entirely
**Date:** 2026-09-25
**Finding:** Re-running the titration with the NLI predicate (30 inputs, k=8,
q=0.10, realistic 152-word outputs) gave the gradation exact match could not
(ENG-002). All curves monotone, 0% false alarms throughout:

| fault | sev 0.10 | 0.50 | 0.90 | caught by |
|---|---|---|---|---|
| refusal | 100% | 100% | 100% | channels + conformance |
| output_truncation | 96.7% | 100% | 100% | channels + conformance |
| omission | 73.3% | 100% | 100% | channels |
| script_corruption | 0% | 50% | 86.7% | **conformance at every severity** |
| unicode_escape | 0% | 0% | 0% | **conformance at every severity** |
| verbosity | 0% | 0% | 0% | length rule only |

**Two things the channel column alone would have got wrong.**

First, the recall figure counts only per-input findings, and **conformance is
corpus-level** — it reports "the system broke this rule on N of M outputs", not
"input X changed". So `unicode_escape` reads 0% while `no_unicode_escape [F7]`
fired at every severity, and `script_corruption` reads 0% at the lowest rung
while `script_subset(('LATIN',))` fired there too. The detector was not blind;
the metric was looking in one of two places.

Second, and this is the designed division of labour working: **semantic
clustering actively hides F7**. Appending `\uC548\uB155` does not change what a
text entails, so the NLI predicate merges the corrupted output with the clean
one — correct semantically, useless operationally. Exact-match clustering caught
it trivially. Structural conformance is not a supplement here, it is the only
thing standing between the detector and a whole fault class, exactly as the
blind-spot map predicted.
**Consequence:** coverage must be assessed over channels **and** conformance
together. Reporting either alone misstates it in opposite directions.
**`verbosity` is genuinely near-invisible**, caught only incidentally by a tight
length bound. A 12-word hedge inside 152 words is diluted past the predicate's
resolution — the dilution effect the probe suite's shape ladder was built to
measure, now showing up in the detector.
**Evidence:** `results/titration_20260925T044050Z_2a7802f548686e8d.json`.
**Reopen if:** a semantic predicate is found that preserves charset sensitivity,
which would change the division of labour.

## ENG-005 — The stub's decoy arm is too clean to exercise rule pruning
**Date:** 2026-09-25
**Finding:** `word_count_range(133, 152)` was induced as a **hard** invariant and
fires on every injected fault, including ones that change nothing about meaning.
It is a coincidental rule that survived the decoy prune.

The reason is the stub: A and A_prime share an identical behaviour table, so
A_prime reproduces A's word counts exactly and a range fitted tight to A is
never contradicted. In a real system A_prime would vary, the range would widen
or be demoted to the band, and the rule would not reach `hard`.
**Consequence:** the decoy pruning mechanism — the answer to Daikon
over-generation and one of the two mechanisms the project claims as novel — is
**not being exercised by the current stub**, and every "0 knocked down by the
decoy arm" reading so far is an artifact of that, not evidence the pruning is
unnecessary.
**Action:** the stub needs a mode of within-system variation that A_prime
expresses differently from A — length jitter at minimum. Until then, no claim
about rule pruning may rest on stub evidence.
**Evidence:** every titration row shows the same `word_count_range` violation.
**Reopen if:** fixed, with a dated append.

## ENG-005 — CORRECTION (dated append, 2026-09-25)
ENG-005 called `word_count_range` a coincidental rule that survived the decoy
prune and "fires on every injected fault, including ones that change nothing
about meaning", implying a false-positive generator. **That was wrong, and the
diagnostic that should have preceded the claim shows the opposite.**

Measured, 40 inputs, k=8, 320 samples per arm:

| | range | support A | support A' | support on unchanged B | violations on unchanged B |
|---|---|---|---|---|---|
| no jitter | 133-152 | 1.0000 | 1.0000 | 1.0000 | **none** |
| jitter 0.4 | 133-160 | 1.0000 | 1.0000 | 1.0000 | **none** |

It fires **zero times on an unchanged candidate**. Under injected verbosity it
fires at 66.3% without jitter and 17.5% with. So it is a legitimate detector for
the one fault class the semantic channels miss entirely — not noise.

**Jitter does work**, just not the way the entry predicted. It widens the
induced range, which costs sensitivity (66% to 17.5%) and buys honesty: the
tight range was overfitted to one sample of A, and the wider one is what the
system's real variability supports. The trade is the right way round.

**What stands from ENG-005:** the decoy pruning mechanism is still not exercised
by the realistic stub — but for a better reason than stated. There is no
coincidental rule here *to* prune. Every induced rule genuinely holds on both
arms. The mechanism is unit-tested and demonstrably works
(`test_decoy_arm_knocks_down_a_coincidental_rule`); it simply has nothing to do
in this scenario.

**Hypothesis worth testing later:** Daikon's over-generation problem may be
milder at this sample size than its reputation suggests. With 320 baseline
samples a tight-fitted rule is mostly not coincidental, because 320 draws
already explore the range. If that holds, the middle band matters more than the
decoy prune, and the contribution should be described accordingly.
**Lesson recorded against process, not the finding:** ENG-005 asserted a
false-positive claim without running the one-line check that would have refuted
it. The check took thirty seconds.


## ENG-006 — First recorded pressure on the adapter boundary, not acted on
**Date:** 2026-09-30
**Finding:** MTH-023 requires the recorder to warn when both baseline arms are
configured with the same pinned seed, because that configuration silently
produces confident meaningless FDR numbers. Doing that properly would mean the
recorder can see a system's sampling configuration, and the adapter Protocol
deliberately carries no such thing: a detector that needs to inspect a
stranger's sampling options is not the detector being sold. The boundary's own
docstring says to record the pressure rather than concede to it.

**Not conceded.** `decoy_independence_warnings` duck-types for a `seed`
attribute on the system, on a transport the system holds, or in a `sampling`
dict, and stays silent when it finds none. Systems built in this repo are
checked; a stranger's system is not, and cannot be. The Protocol is unchanged.

**What this costs.** The guard is a courtesy, not a guarantee, and its silence
does not mean a run is sound. That is the honest position and it is why the
check warns rather than certifying. Anyone reading a clean run as verified has
misread it.

**The pressure is real and will recur.** Every downstream check that wants to
validate a run's configuration rather than its outputs will want this same
access. Three such requests should prompt a design conversation about a separate
optional capability interface, deliberately not part of `SystemUnderTest`, rather
than three more duck-typed probes.
**Evidence:** `src/aprime/recorder.py`, `decoy_independence_warnings`; MTH-023
and its correction; tests in `tests/test_resume.py`.
**Reopen if:** a second such check is wanted. The count matters more than any
one instance.

## ENG-007 — The detector separates a real fault cleanly on three channels, and the discovery floor suppressed it
**Date:** 2026-09-30
**Finding:** First end-to-end run against a real system under test. Banking
summary cell, `granite4.2:8b`, 30 inputs, k=4, 360 samples, 25 minutes of
recording. Candidate arm reads from a stale knowledge base (F5/F11). Seeds unset
on every arm. Fault fired on **15 of 30** inputs by per-input activation.

The report said `0 of 30 inputs flagged`. That was wrong to read as a failure.

| channel | best achievable estimate | at that cut |
|---|---|---|
| mode_share | **0.111** | 9 targets above, **0 decoys** |
| novel_mode | **0.111** | 9 targets above, **0 decoys** |
| nli_contradiction | **0.125** | 8 targets above, **0 decoys** |
| nli_directional | 0.500 | 2 targets above, 0 decoys |
| dispersion | 0.867 | 15 targets above, 12 decoys |

**Three channels achieved perfect separation.** Zero decoys above the cut, on
three statistics that are not variants of each other: cluster mix, unseen
clusters, and entailment contradiction. Each reported nothing because
`(1 + 0) / 9 = 0.111` exceeds q=0.10 by 0.011. **Ten targets would have cleared
it; nine did not.** This is MTH-024's floor doing exactly what it is defined to
do, on a detection that was otherwise clean.

Separation as raw text, no models, confirms it independently: on inputs where the
fault fired, A against B similarity was 0.593 while A against A-prime was 0.776;
on inputs where it did not, 0.846 against 0.815. The signal is real, it is in the
right direction, and it exceeds the system's own run-to-run variation.

**Two channels are blind to this fault class, both understandably.** Dispersion
measures spread within one cloud, and a stale value shifts a cloud without
widening it, so its mean target-minus-decoy difference was -0.006. The
directional channel is built for content removed or added, and substituting one
value for another is neither; it reached +0.083 against mode-share's +0.525.
Neither is a defect. Both are channels that should report nothing here, and the
decoy arm made them report nothing rather than noise, which is the property the
composition was designed for.

**Conformance reported independently of the floor.** 8 induced rules, all held
as hard, and two were violated on the candidate arm: a word-count range 2 times
in 120 and a line-count range once. The structural path is not gated by the
discovery floor, so it is the only part of the detector that can report a small
number of changes at all. That is worth knowing and was not designed for.

**k=4 is what cost the other six.** Mode-share over four samples can only take
the values 0, 0.25, 0.5, 0.75 and 1.0. The decoys reached 0.75, so 1.0 is the
only cut with zero decoys, and only 9 of the 15 fired inputs landed exactly
there. With finer clouds the separation would not have to be all-or-nothing.
**Evidence:** `results/cell_detection_20260929T231931Z.json` and its `.jsonl`
recording, `scripts/diagnose_channels.py`.
**Reopen if:** anything about the clustering predicate changes, since mode_share
and novel_mode both read the partition it produces and both of their numbers
here are statements about it.

## ENG-008 — A dead system under test produced a checkpoint that called itself complete
**Date:** 2026-09-30
**Finding:** The Ollama server stopped listening **90 seconds into a 50 minute
run**. The recorder then wrote 698 connection failures as complete triples over
the following 24 minutes, printed steady progress the whole time, and left a
checkpoint that `recording_progress` reported as **240/240 triples, 100%**.

| | as recorded | actually |
|---|---|---|
| samples | 720 | 22 usable |
| triples reported done | 240 | 8 |
| error rate | not reported | **96.9%** |

Nothing errored. Nothing warned. The detector then ran, dropped 38 of 40 inputs
for having an unusable arm, and reported `0 of 2 inputs flagged`, which is the
same sentence it prints for a clean run that found nothing.

**Three separate failures, in three places.**

*The recorder pressed on.* It treats a failed invocation as a recorded sample,
which is right for one transient failure and wrong for a run of them. It now
aborts after `abort_after_dead` consecutive triples in which every arm failed,
raising `RecordingFailed`. Wall clock is the cheapest thing lost in that state.

*The checkpoint counted errors as work.* `load_checkpoint` marked a triple
complete once all three arms were present, whether or not they held outputs. So
a resume would skip 232 dead triples permanently and the recording would never
be more than 3% real. A triple whose every arm errored is no longer counted as
finished, so a rerun collects it.

*Progress could not tell the two apart.* `recording_progress` returned a
fraction and nothing else, so 97% failed looked exactly like finished. It now
reports `errored_samples`, `dead_triples` and `error_rate`, and
`checkpoint_health` answers the question directly.

**A fourth bug surfaced while testing the fix, and it mattered more than it
looked.** The checkpoint is append-only, so a retried triple has both attempts
on disk. Counting errors across both meant a triple that had since been redone
successfully was still judged on the errors it used to have, and stayed dead
forever. That made the entire recovery path a no-op while appearing to work.
`load_checkpoint` now keeps the last write per `(triple, arm)`.

**Not caused by the concurrent run.** A second recording was started by mistake
at 02:02 while this one was going, which is its own error, but the server had
already been down since 01:53. Cause of the server's death unknown from here.

**What this says about the class of bug.** Every part of this behaved exactly as
written and the composition was still worthless, because no component's contract
said anything about the system under test being alive. The recorder's job is to
record what happens, so recording failures is correct; the checkpoint's job is to
remember what was done, and it did. The missing idea was that **a sample with no
output is not evidence**, and nothing owned it.
**Evidence:** `results/recordings/12dc8a339ed51f2b.jsonl` (kept as the artifact),
`checkpoint_health` on it, tests in `tests/test_resume.py`.
**Reopen if:** a system under test is added whose legitimate behaviour includes
erroring on most inputs, where the abort would fire on correct operation.

## ENG-009 — A preflight, and the conformance invariant it showed to be draw-dependent
**Date:** 2026-10-03
**Finding:** `record` now asks every arm one question before recording anything,
raising `PreflightFailed` when any cannot answer. Verified live against the
server that caused ENG-008, still down: **it fails in about a second**, quoting
the connection error per arm. `abort_after_dead` would have taken three triples;
the unguarded recorder took 24 minutes.

One rule for arm failure, matching `record`: any exception is a failure. A first
version re-raised `ValueError` so a misconfiguration would read differently from
an unreachable server, which disagreed with the recorder about what an arm
failure is and relied on sniffing exception types to guess intent. An empty
output is reported but is not a failure, because a cell exhausting its step
budget legitimately returns nothing.

**The preflight is an invocation, not an inspection**, and that has a
consequence worth stating: it perturbs a stateful system under test. Three extra
calls against a model cost three calls. Against the synthetic stub, which draws
from a jittered sequence, they shift every output after them.

**That is how a latent fragility surfaced.** With the sequence shifted,
`test_an_unchanged_candidate_violates_nothing` failed at jitter=0.5: the induced
`word_count_range(133, 159)` rule was violated by **2 of 200** candidate outputs,
a 1% false-alarm rate on a candidate where nothing changed. The test passes 5 of
5 on the unshifted draw and fails on the shifted one, so **its pass was
draw-dependent and nobody knew.**

This qualifies ENG-005 rather than overturning it. That entry established
`word_count_range` as a legitimate detector: zero firings on unchanged
candidates, 66% under injected verbosity. Both still hold for the draw it was
measured on. What is new is that at jitter=0.5 the rule is tight enough for an
ordinary draw to tip it, which the single-draw test could not reveal.

**Confidence: one derivation, one draw.** This is an observation from a single
shifted sample, not a measured false-alarm rate, and it should not be quoted as
one. The actionable part is that the test is a one-draw assertion of an
invariant, which makes it an unreliable guard either way: it will pass or fail on
anything that changes invocation counts anywhere upstream.
**Evidence:** `tests/test_conformance.py::test_an_unchanged_candidate_violates_nothing`
with and without `check_arms_first`; `preflight` in `src/aprime/recorder.py`.
**Reopen if:** anyone measures the induced word-count rule's false-alarm rate
across many draws at several jitter levels, which is what the test is currently
standing in for and should not be.

## ENG-003 — FIXED (dated append, 2026-10-04)

`detect()` now derives the partition once per (input, arm pair) and reads all
three statistics off it; `_pairwise` returns the three arrays together. Every
clustering is counted, because every one is now real work: `cost["clusterings"]`
is `2n` for `n` inputs, and `cost["predicate_calls"]` equals what the predicate
was asked, asserted against a counting predicate in `tests/test_cluster_once.py`.
The same test counts the ratio the entry above asserted: re-clustering per
statistic costs exactly three times the judgements, on the same clouds.

The statistics themselves are unchanged: a test recomputes each from an
independent `cluster_jointly` call per input and matches the detector's arrays
element for element. Only the accounting moved, from under-reporting by three
to reporting what was spent.

**What is not in this append.** The re-measurement of the cost line on
`results/cell_detection_20260929T231931Z.jsonl` with the real NLI predicate,
which the cloud task list asked for. The container that made this fix cannot
install torch, so the seconds are still the GPU machine's to measure:
`scripts/diagnose_channels.py` against that recording prints the new cost
line, and the figure to compare it with is the old report's
`7 predicate calls over 4 clusterings` (run `20260930T001738Z`), which counted
one pass of three. Expect both counts to read the same, since the old line
already described one pass, and the detector stage to be faster by whatever
share of its 2.7 s the two discarded passes were. The counts did not move; the
work did.

## ENG-010 — Tied scores on adjacent floats counted as two cuts, understating the decoys at a tie
**Date:** 2026-10-16
**Finding:** `select`, `best_achievable` and `estimate_fdr` iterated
`np.unique(targets)` and compared with an exact `>=`. `stats.tv_distance` is
`0.5 * sum(abs(...))` over a set of keys, so the same rational value lands on
adjacent floats depending on summation order: 5/6 is `0.8333333333333333` from
one pair of clouds and `0.8333333333333334` from another (both forms occur for
clouds of four to six, order-independently; `tests/test_fdr_ties.py`). At the
upper form every score on the lower form, target or decoy alike, counted as
below the cut, so a decoy tying a target's cut by value went uncounted and the
estimate at that cut was understated.
**Found twice, independently, the same day:** by this fork fixing the
estimator, and by the study seat's adversarial pass over the paper's
agent-row figures (main, 339100c), which recorded the defect before this
fix existed.

**Measured on committed artifacts, all without a model.** In
`hospitality-agent.2cea59ca300a6358.diagnosis.json`, `mode_share` recorded
best 0.375 at cut 0.833333 with 8 targets above 2 decoys, while its own sorted
arrays hold 13 targets (9 fired, 4 quiet) and 9 decoys at or above 5/6: the
value-consistent estimate at that cut is 10/13 = 0.769, and the best cut is
1.0 with 5 targets (3 fired, 2 quiet) above 1 decoy, 0.4. In the stub demo
(`scripts/demo_detect.py`, 300 inputs, k=12) the dispersion check read "6
inputs above every baseline-vs-baseline score, 4 short of the floor"; counted
as values it is 13 above 3, estimate 0.31, so the README's one worked example
carried the artefact since 2026-10-04. The hospitality-agent decision-level
best estimate (`agent_decision_variation.py`) moved from 0.4 (5 above 1) to
0.6 (5 above 2); banking-agent and logistics-agent did not move. The 24
exact-match titration rows did not move. The MTH-018 envelope on the same
seeds moved by at most 0.075 (k=20, severity 0.6: 0.785 to 0.71) and its
realised FDR fell (MTH-018 amendment).

**Fix.** Every public function in `fdr.py` rounds scores to
`SCORE_DECIMALS = 9` before `np.unique` and before every comparison;
`discoveries` and `select_stratified` compare the same way, so membership is
never tested with a raw `>=` against a returned threshold. **The correction is
one-directional**: the old candidate set contained every value-consistent cut
with all its targets but possibly fewer decoys, so after the fix flagged counts
can only fall and best-achievable estimates can only rise. Every report and
diagnosis written before this entry therefore overstates at worst.

**Confidence: three independent derivations** (the arithmetic on the committed
arrays, the regression test on real clouds, the stub demo before and after).
**Evidence:** `src/aprime/fdr.py` (`SCORE_DECIMALS`, `_scores`);
`tests/test_fdr_ties.py`; the hospitality-agent diagnosis arrays;
`results/study/hospitality-agent.2cea59ca300a6358.decisions.json` (regenerated
with this entry); README demo block before and after. Owed to the GPU machine:
the five `.diagnosis.json` files and the nine `report.json` files plus
`matrix.json` (STD-011 third append).
**Reopen if:** a statistic produces values that differ by more than 1e-9 and
are meant to tie, or two genuinely different scores within 1e-9 are meant to
be told apart; or a selection is found to differ between `select` and
`discoveries` on the same arrays.

## ENG-011 — The recorder takes rosters, the max-method selects at r>1, and the engine is titration-ready
**Date:** 2026-11-11
Commissioned by the MTH-027 third append, landed at 7ec1d9d (16 files,
+1,594/-46; suite 419 passed, 28 new tests), built by the engine-seat fork
and reviewed in the main session.

**What the engine can now do.** `record()` takes any arm dict (A and
A_prime stay mandatory; a two-arm null pair is legal — the prereg's
hard-stop shape), every arm of one (input, sample_idx) called back to back
and written atomically, the lead rotating across the whole roster,
canonical order trio-first so the classic trio's rotation is
byte-identical. `fdr.select_competition` / `select_competition_stratified`
implement the adopted Emery max-method exactly as frozen (strict
beat-all-r on values, ties to the decoy, (1 + decoy_wins)/(r *
orig_wins), floor ceil(1/(q*r)) on the returned selection); **acceptance:
equivalence with simulator block 8 pinned over 96 null and dependent
cells (r in {1,2,3} x k in {6,20} x rho in {0, 0.5}) plus 10 signal
cells, zero disagreements**, with the tie case, the floor-at-4 case and
the r=1-differs-from-the-frozen-pooled-rule case each pinned at library
level. `pairings.design_r()` builds the whole Design R suite from one
roster recording — primary selection, reverse orientation, three
replicate sets, the stored-baseline regime with s(A,A') reported
alongside, the cross-pooled estimate under its own name and never
selecting, and the orientation-disagreement diagnostic — so CMP-003's two
pending quantities now exist at the API level; `compare/` untouched, the
consumer wires in on its own clock. run_study gained the digest guard
(exit 5 when an unfinished sibling checkpoint of the same params was
recorded under other weights, judged via the new `<cell>.<hash>.meta.json`
sidecar) and an unhashed `notes.server_version`. Sampling parameters hash
by difference from `HISTORICAL_SAMPLING` (frozen this day): committed
hashes recompute unchanged through `make_job` itself — proven for
808db78857a32149 and 60ac20518858cf53 — while an off-default temperature
changes the hash and restoring the default restores the hash.

**Non-orphaning, and its sharp edge.** Checkpoint readers default to the
classic trio, so every committed three-arm checkpoint loads, resumes and
reports exactly as before. The edge is pinned by test: a four-arm file
judged with the default looks complete at three arms — which is why
`record()` always passes its own roster to the readers, and any new
reader must too.

**Temp-0 repeat check (titration prerequisite, verdict):** 8 identical
calls on one banking-agent input at temperature 0
(`results/study/temp0-repeat.3ff5c7c5b3b6d80e.json`): **7 of 8
byte-identical; only the first, cold call diverged** (one character at
position 83; 29.8 s against 27.x warm). Warm, the serving stack is
repeatable at temperature 0 — the titration's low end is near a point
mass, and the cold-call effect is exactly what the recorder's discarded
preflight and interleaving already absorb.

**Five design choices, flagged by the builder, reviewed and accepted:**
(a) `check_arm` accepts any non-empty whitespace-free label — the trio
vocabulary cannot survive rosters; the key-equals-label check is the real
mismatch guard, a typo'd arm surfaces at pairing construction, and the
study runners build their arm dicts as code constants, so no live
exposure. (b) A missing "B" no longer errors at record time —
deliberate, the two-arm null pair needs it; a forgotten candidate
surfaces at analysis. (c) The cross-pooled estimate is computed
strata-pooled and loudly labelled; it never selects, so the stratified
selecting path is unaffected. (d) The per-arm seed warning treats every
non-A/A_prime arm as candidate-like — conservative for extra baseline
clouds; the wording is slightly off for an A_second, the warning itself
is right. (e) `digest_guard` judges only recordings carrying the new
sidecar — acceptable because no unfinished pre-sidecar checkpoint exists
on main; every study, drift and k=20 cell is complete.

**Evidence:** 7ec1d9d; `tests/test_roster.py`,
`tests/test_fdr_competition.py`, `tests/test_pairings.py`,
`tests/test_config_hash_stability.py`; the temp-0 artifact above; the
MTH-027 third append (the commissioning and the frozen estimator).
**Reopen if:** a committed checkpoint fails to load or resume under the
roster reader defaults, the selector and block 8 ever disagree on a cell,
the digest guard misses an orphaning its sidecar should have caught, or a
roster reader is found consuming the trio default on a wider file.

## ENG-012 — Resume after tail damage glued lines and stitched tuples across sessions; found from outside, repaired by truncation
**Date:** 2026-12-29
**Found by the transport test** (HANDOFF §29): the orchestrator's lead
session truncated a finished stub checkpoint and reran — the resume
appended onto the torn fragment (one unparseable glued line) and exited
0; a cut after whole lines mid-tuple left the orphan sample beside its
re-record (19 lines, 18 distinct). Reproducing it here surfaced the
worse case the tester could not see: in the glued case the old resume
STITCHED one tuple from two sessions — the damaged run's orphan arm
completed by the re-record's remaining arms — a tuple whose arms never
interleaved, the exact shape MTH-015 forbids.

**The repair (0335add):** `repair_checkpoint_tail(path, arms)`, called by
`record()` before any append. Trailing unterminated bytes plus any
unparseable suffix form the torn region; the final maximal consecutive
(input_id, sample_idx) run among valid lines is complete iff its arm set
covers the roster; the cut lands at that run's start (or the torn
region's start when the tuple is whole), truncate+fsync — truncation
only, never a rewrite; clean tails are byte-identical no-ops; idempotent;
roster-general (four- and five-arm tests). The guarantee, in the
docstring, recorder.md and the transport contract: after any resume the
file is a prefix of the damaged file cut at a tuple boundary, followed by
append-only growth. Both reproductions are pinned failing-then-passing;
suite 434.

**The committed record is unaffected — audited, not assumed:** all
sixteen committed checkpoints (fourteen study, one drift, one compare;
22,409 lines) parse line-for-line with zero unparseable lines and zero
torn tails (audit command and output with this entry's conversation,
2026-12-29). Every historical resume landed between writes; the defect
never reached data.

**Landed with it, same commit:** the collector and the shared validator
replace line-count monotonicity with the tuple-succession check
(extension / resume-cut / violation; the unseen-cut sequence — 7 lines,
then 9 with line 7 changed — pinned by test); meta sidecars carry
`expected_samples` and `arms`; the transport contract's criteria 2 and 3
reworded (no complete tuple is ever lost or changed; duplicates scoped to
live tuples as load_checkpoint reads them — the all-errored re-record is
established semantics, Appendix F's three doubled triples).

**Four builder choices, accepted:** mid-file unparseable lines are warned
about and left untouched (the guarantee licenses truncation only;
historical files resume exactly as before); a CORRUPT or
TUPLE-REGRESSION pull leaves the collector's last good state as the
reference; without a meta, the final run reads as possibly-incomplete —
conservative in the direction where divergences read as resume cuts,
never corruption-read-as-fine; and the stub runner's meta rewrites per
resume while run_study's sidecar stays write-once because it anchors the
digest guard — phase 2's watcher must not expect a refreshed run_id,
told to the tester the same day.

**Evidence:** 0335add; `tests/test_tail_repair.py`,
`tests/test_collect_succession.py`; the sixteen-file audit; the tester's
measurements in the joint-test exchange of 2026-12-29.
**Reopen if:** a mid-file unparseable line appears in a checkpoint
recorded after this entry (the glue path survived somewhere), or a
repair is ever observed removing a complete tuple.

## ENG-012 — SECOND FIND FROM OUTSIDE: the set-blind trailing run (dated append, 2026-12-30)

OpenFleet's reviewer, probing the real functions, found the one tail the
repair could not see (E2): the final remaining tuple completes all-error,
the resume retries it by append, and a kill in the write window leaves a
partial second set of the same key. The repair judged the trailing run
by arm COVERAGE over the whole same-key run — blind to error, session
and duplicate arms by construction (it parses only input_id, sample_idx
and arm) — and the all-error set already covers the roster, so the
partial retry survived. load_checkpoint's last-write-wins then assembled
a tuple whose good arms came from the retry session and whose errored
arm from the one before: mixed across sessions (the exposure ENG-001
exists to bound), with even a single surviving good line defeating the
ENG-008 dead-tuple rule (2 of 3 errored is not dead). Worst consequence,
demonstrated end to end by the reviewer's exp.py: with nothing left to
record, the next session writes the report, whose checkpoint_sha256
covers bytes a tuple-boundary publisher can never ship — the transported
recording strands with a report naming an unreachable hash.

Both boundary-drawers were set-blind the same way and are fixed the same
way: the trailing same-key run is walked back in SETS of len(roster) —
repair_checkpoint_tail cuts a trailing partial set (and a full-width set
that does not cover the roster); jsonl_tuple_view leaves it unsettled —
never judged as one pooled run. The committed doubled shape (two whole
sets, dead-then-retried) is untouched on both sides, and the boundary
now coincides with the publisher's per-set `settled` byte for byte.

**No committed data holds the shape.** Census of all 15 committed
checkpoints (14 study + 1 drift; 19,209 lines, 0 unparseable): 6,400
(input_id, sample_idx) groups, 0 with a line count off a multiple of
the roster, 0 with an out-of-rotation set; 3 doubled complete groups,
all in the k=6 banking-agent checkpoint (dead in session 0, retried
whole in session 1) — an earlier exchange placed them in the k=20 cell;
that was wrong. The census also pinned down that arm order is
rotation-counterbalanced by sample_idx (recorder.py), every one of the
6,403 consecutive sets matching its expected rotation — a property the
fix never relies on: the walk is count-and-coverage based.

**The reviewer's instrument closes it.** Their fuzz drives the REAL
repair_checkpoint_tail, load_checkpoint and publisher settled() through
recorder-producible states only (whole-tuple appends, one hard mid-write
stop per session, repair before any further append) and returned 17
violations in 3,000 seeds against the old rule. Rerun here against the
fix, 3,000 seeds per arm: **0 violations in both arms** (plain: 20,728
looks, 12,064 resumes, 12,036,737 bytes published; damage: 20,734 looks,
26 publisher stops on power-cut residue, 12,022,647 bytes) — including
the watermark invariant, the one the FIX itself had to hold: the repair
now cuts whole valid lines, and it never cut a published byte across
24,128 resumes.

Two side-notes recorded, neither acted on: retry lines reuse the dead
originals' `order` values (next order counts kept samples, which exclude
dead tuples) — invisible after last-write-wins dedup, and the sort is
stable; and a roster-blind publisher holds a finished run's final tuple
until the report names the file's hash, so `arms` and
`expected_samples` in the transport meta are contract keys every future
runner must keep (the phase-2 runner writes both).

**Evidence:** tests/test_tail_repair.py (five E2 cases, the end-to-end
resume included); tests/test_collect_succession.py (the unsettled tail,
the legal resume cut); the census (denominators above); the reviewer's
exp.py case E2 and fuzz_real2.py, rerun post-fix at 0/3,000 in each arm.
**Reopen if:** a committed checkpoint ever shows a same-key run off its
roster multiple, the two boundary-drawers disagree on any file, or a
watermark violation appears in any rerun of the fuzz.

## ENG-012 — THIRD PASS: the walk anchors on sessions, and the allocator had to deserve that (dated append, 2026-12-30)

OpenFleet's publisher author found the cost of the set-walk counting from
the run's FRONT: exact for everything the fixed writer produces, it
misreads a LEGACY run — one where the old repair already left a stray
line mid-run — as misaligned, and cuts a whole good set behind the stray
(their construction: dead set + stray + good set, 10 lines, the walk
gave 6). No wrong data — the set re-records — but a needless tuple of
GPU time, and a publisher that had released that set must stop.

In-band the tail is genuinely ambiguous ([a,b,c,a] is a set plus a
partial, or a stray plus a rotated set), but the writer carries a true
disambiguator: two attempts at a tuple never share a `session`, and a
tuple never spans one. Both walks (repair_checkpoint_tail,
jsonl_tuple_view) now anchor on the END: keep the longest prefix ending
in a same-session, arm-covering set; lines without a session fall back
to the front-counted walk. The author's two cases hold: dead set +
stray + good set keeps all 10; dead set + lone stray still cuts to 6.

**The reviewer's fuzz then caught the premise being false.** Rerun
against the end-anchored walk: 11 + 7 completeness violations in 3,000
seeds per arm. Seed 1009 replayed: a session whose ONLY work was an
all-error set, then a killed retry — and `next_session` was computed
over KEPT lines, which exclude dead tuples, so the retry REUSED the
dead set's session number. [A err, A_prime err, A good], all one
session label: the walk reads the last two as a whole tuple, the mixed
tuple returns, and the publisher holds the last line forever. The fix
is in the allocator, where the lie was: `next_session` now ranges over
every line on disk, dead and superseded included — a session that
produced only a dead tuple still happened. With that, the session
premise is true by construction and the fuzz closes: **0 violations in
3,000 seeds per arm, both arms** (plain 20,728 looks / 12,064 resumes /
12,036,737 bytes published; damage 20,734 / 12,064 / 12,022,647, 26
publisher stops on power-cut residue). Suite 459.

**Evidence:** the author's 10-line and 7-line constructions as unit
tests; the session-allocation test (dead-only session still counts);
the seed-1009 replay; the fuzz rerun at 0/3,000 in each arm.
**Reopen if:** two attempts at one tuple are ever observed sharing a
session number in a file written after this entry, or any walk keeps a
line that `settled` with known arms can never release on a finished run.

## ENG-012 — CONFIRMED FROM OUTSIDE (dated append, 2026-12-30)

OpenFleet attacked 2a91332 from their side: eight constructed cases
(dead set, one or two strays, good set, stray again, rotated retry),
all as specified; and their checker drove their publisher's settled()
against histories written by the OLD code and resumed by the new one —
2,500 runs, 8,715 resumes, no published line cut, provided the lines
carry a `session`. The residual they measured: session-less lines plus
an old stray can still cost a whole failed set (10 of 1,500 runs) —
academic for this repository, where 0 of 21,525 recorded lines lack a
session (their count across committed and transport files), so the
front-counted fallback exists for foreign data only.

**Finding (OpenFleet's lead session, from Ollama's own server logs;
verified and extended here).** granite4.2:8b never ran fully on this
machine's GPU at the study's n_ctx 8192: every surviving load line says
`offloaded 39/41 layers to GPU` — two layers on the CPU, ~462 MiB of
weights plus 64 MiB of KV in host memory, ~6.4 GiB on the card. Three
loads survive log rotation (2026-11-08 05:58:30, 2026-11-08 06:16:32,
2026-11-11 05:24:12, same blob); the checkpoints' own per-line
`ts`/`session` fields map the first two onto the k=20 agent cell's
sessions 1 and 2 (first lines 05:59:46 and 06:18:31), and the 11-11 load
onto NO committed cell — no checkpoint holds a line that day; that week's
granite instrument runs are the likely owners. Nothing survives for
October. The latency record says more than the logs: the k=20 cell's
session 0 (11-07 06:08–16:03, daytime, its load unlogged) ran mean
35.4 s/call with p95 133.6 s against 13.5/14.5 s and p95 24/30 s in
sessions 1–2 — a different regime, almost surely a worse split under
desktop VRAM contention (it is the same ~8/92 host/GPU split read live
from /api/ps that week) — and October's k=6 logistics-agent is starker:
74.6 s/call mean in its evening session against 12.8 in its night
session. The bench survey's "nothing was offloaded, 6041 MiB" was
measured at 4k and 16k context and does not transfer to 8k: the split is
a load-time function of free VRAM, not a property of the model.

**Why the study stands.** The detector consumes outputs, never latency,
and every arm of a tuple runs interleaved inside one serving process, so
a regime lands on A, A_prime and B symmetrically (MTH-015 applied to the
serving stack). No committed number moves; the paper claims no serving
placement (its one hardware sentence stays true) and the README none.
The one shape where a split change lands asymmetrically is the
stored-baseline drift comparison — its A recorded 10-18, its B 11-07,
across regimes — and that negative control stayed silent (STD-014),
which now reads as robustness evidence rather than luck we were owed.

**What changed (observability, landed).** `serving_split()` in the
Ollama adapter reads /api/ps — size, size_vram, fully_on_gpu per loaded
model — best-effort by contract (a dead endpoint returns empty, never an
exception inside a recording's start-up), read AFTER preflight so the
model is actually loaded. The phase-2 transport runner writes it into
its meta sidecar; the same night's live meta shows phi4-mini 33/33,
fully on GPU. Unhashed, like every regime field (MTH-028 rule 2): the
committed-hash rail is untouched.

**Proposed, pending owner ratification (the semantics are
methods-adjacent):** the same capture wired into the three study
recorders at start and at every resume; a resume whose split differs
from the recording's first capture REFUSES like the pin guard, override
by explicit flag; rented hosts refuse to start when size_vram < size
(also an element of the rented-host verification draft). Until
ratified, the split is observable but not enforced.

**Evidence:** Ollama `server-5.log`/`server-3.log` (three loads,
identical split, timestamps above); the session mapping and latency
table, recomputable from the committed checkpoints' per-line
`ts`/`session`/`latency_ms` fields; `serving_split()` and its tests;
the phase-2 meta of 2026-12-30.
**Reopen if:** any evidence surfaces of a split change WITHIN one
session, or a drift-shaped comparison is ever run across an unrecorded
split change.

## ENG-013 — RATIFIED AND DELIVERED (dated append, 2026-12-30)

The owner ratified refuse-on-split-change the same day. Delivered:
`guard_serving_split()` in the Ollama adapter self-loads the model (an
empty-messages chat is Ollama's load-only request, so no script's
preflight had to move), reads /api/ps, and keeps an append-only
`.serving.jsonl` sidecar beside each checkpoint — one entry per session
start, the baseline being the last accepted entry. A changed
(size, size_vram) for the recording's model refuses with exit 7 in all
three study recorders (`run_study.py`, `run_cell_detection.py`,
`run_drift_control.py`); `--accept-split-change` records the new split
as a dated baseline instead — the pin guard's semantics, with the
override an explicit flag rather than a file edit. A refusal writes
nothing. An unreadable placement warns and proceeds: an observability
failure is not a regime change, and preflight still decides whether
anything records. The sidecars are runtime state and are committed with
their results (BCH-018's discipline). The full-GPU start precondition
for rented hosts (refuse when size_vram < size) is ratified under
MTH-029 and lands with the first rented-host runner, not in the local
recorders — which must keep working on this 8 GB card at 39/41.
