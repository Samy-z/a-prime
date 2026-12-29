# Does label-free regression detection transfer across domains?

*Certifying behaviour change from outputs alone, with false-discovery
control borrowed from proteomics*

## Abstract

When the model behind a feature is swapped, re-prompted or re-indexed,
nothing in a normal test suite says which inputs now behave differently,
because the tests check the code and not the model's judgement, and nobody
has labels for their own domain. We describe a method that finds those inputs
from the output text alone, with a false-alarm rate the user chooses in
advance, and we ask whether such a method, its checks and instruments chosen
on development material, still works on systems it was never developed
against, as their domain changes with them — which no published work
answers.

The method runs the old system twice. The second run is a comparison in which
nothing changed, so its differences are noise, and that noise sets the
threshold for the real comparison. Asking for at most 10 percent false alarms
produced 10.1 percent or fewer on a synthetic system where the truth is known,
across nine settings. The same second run prunes rules inferred from the old
system's own output, which catch a class of failure no meaning check can see.
Of eight kinds of factual change, one judging model catches seven at 83 to 100
percent of cases; the eighth, a deleted condition, needs the same model asked a
different question, and the sign of that answer names the fault. Comparing
embeddings, the obvious approach, performed at or below a coin flip in all
three model families tested, failing exactly on the changes that matter
most.

On nine systems spanning three domains and three output formats, one fault
class and one model, with every threshold set by each system's own second
baseline run, detection transferred across all three domains on prose: at
six samples per input 44 of 52 changed inputs were caught, and at twenty, 51
of 56, with 3 false alarms in 54 flags against a budget of 10 percent. Three
systems out of three is too few to say how often this would hold on a new
system: it puts the per-system success rate somewhere above 0.29, the lower
end of a 95 percent interval, and says no more. Structured and agent outputs were silent at six
samples in five of six cells, every one diagnosed as under-resolved rather
than blind. Re-recorded at twenty samples, the two silent formats diverged:
the structured cell went from nothing to every one of its 21 changed inputs
caught with no false alarm, while the agent cell stayed silent — there the
system's own run-to-run variation grows as fast as the fault signal, so the
zero measures how little one agent output says about this fault, not the
sample count. What governed detection was the
output format and the number of samples per input, not the domain, a
finding this study generated rather than set out to test.

Two limits matter most. The method cannot certify fewer than ten changed
inputs at its default setting, by arithmetic, so an empty report means fewer
than ten inputs cleared the bar, not that nothing changed, and the two
cannot be told apart from the report alone. And every figure describes one
judging model: a second model of the same kind reproduced the direction of
every finding and none of the magnitudes, with gaps of up to 47 points.
Nothing here has yet run against a production system.

---

## 1. The problem: you swapped the model, and nothing you have can tell you what broke

You run a feature that calls a language model. One day something behind it
changes. Perhaps you move to a cheaper model, or your provider retires the
snapshot you were pinned to, or you bump a locally served model by one
version, or someone edits two lines of the system prompt. Your unit tests
still pass, because they test your code and not the model's judgement. You
have no labelled data for your own domain, because almost nobody does. And
every output now reads slightly differently, because the new model phrases
things its own way.

We call that change a **regression** when it alters what the feature does on
inputs it used to handle, whether or not any score you can compute moves. The
question this paper is about is how to find those inputs **without labels**,
meaning without reference answers or hand-written assertions, and **through
the black box**, meaning from the text that comes out and nothing else, so
that the method works against a hosted API you do not control.

### How long regressions go unnoticed

The incident record says the problem is real and that the industry has no
channel for it. We counted the public status-page incidents of the two
largest model providers over their published history windows: 25 for one over
about forty days, 93 for the other over about ninety. Of those 118, none
describes a drop in output quality. Every one is an error rate, a latency, an
availability or an authentication or billing failure. One provider's own
month-long quality degradation, which affected up to 16 percent of requests on
one surface, was never a status incident; it surfaced as an engineering blog
post after the fact. A drop in output quality has no heading to appear
under on either page, and none appeared.

Hard failures are caught in minutes and silent ones are not. In the
written-up cases we could find with a documented timeline, a sycophancy regression in a
widely used assistant was live for about four days before user reaction forced
a rollback; a routing fault that degraded quality at one provider ran for
about thirty days and was found through user reports; a city government's
business chatbot gave wrong legal guidance for about five months until
journalists tested it; a tool-surface change silently broke 474 agents on an
open-source platform for about ten months and was found by a manual database
query; and an airline's chatbot gave a customer wrong refund policy that took
fifteen months and a tribunal to surface. Not one of these was caught by the
operator's own automated evaluation. Every one was found by a person noticing,
or by somebody running a ground-truth probe — with the selection effect
stated: failures an operator's own evaluation did catch are the ones least
likely to be written up at all.

### What the incident record also tells us

The same record shapes the rest of this paper. Production prompt edits,
measured across fourteen commits of a flagship deployment's published prompts,
are one to three lines, so a test harness that rewrites whole prompts tests
something that does not happen. Three unrelated serving faults, a
misconfigured accelerator, a miscompiled operation and an aggressive
quantisation, all produced the same visible symptom, wrong-script characters
or raw escape codes in otherwise correct replies, so one check covers all
three. And the same routing bug ran at below 0.0004 percent of requests on one
deployment surface and 16 percent on another in the same week, so how many
requests a fault touches is a property of where it sits in the deployment
rather than of what kind of fault it is. Section 6 builds the test harness on
those three facts.

### What this paper offers

A method that takes your old system, your new system and a few hundred of
your own inputs, and reports which inputs changed behaviour and how often it
is likely to be wrong when it says so. It does this without knowing what your
outputs mean. The method is a tool; the contribution we care more about is the
study attached to it, which asks whether detection whose checks and
instruments were chosen on development material still works on systems it
was never developed against, as their domain changes with them. Nobody has
published an answer to that, and the
study is designed so that the answer can be no; section 8 reports what it has
said so far.

---

## 2. What already exists, and where the gap is

This is not an empty field, and one project got to the core idea first. We
write this section with a rule: no claim that a named tool lacks a capability
is made from reading its documentation alone. Where we have not run the tool,
we say what appears to be the case.

The statistics of comparing two model versions are settled. Repeated sampling
with the right error bars for a paired comparison is shipped by Inspect, the
evaluation framework from the UK AI Safety Institute, and at least four
open-source or preprint projects gate a change on whether its delta exceeds
the noise. We use those statistics and claim nothing for them.

Metamorphic testing, checking that a transformation which should not change
an answer in fact does not, has been a task-agnostic methodology since
CheckList in 2020; a 2025 survey catalogued 191 such relations for language
tasks and ran about 560,000 tests, and Giskard ships invariance testing as a
named primitive. We use the idea and claim nothing for it. The one narrow gap
adjacent to it, inferring which relations apply to a system from its own
unlabelled traffic, is close to what section 5 does with structure.

Grouping outputs by meaning and ranking the groups by how far they drifted
from a reference set is shipped by Arize Phoenix. Replaying inputs, embedding
the outputs and reviewing the top of the list by displacement is a sound
engineering composition and not a novel mechanism; section 4 also measures
why it is a poor one for this job.

The nearest work is Clausius, an open-source project that detects regressions
without labels on unlabelled production prompts, using a measured null for
comparison, validated across five model families and seven task domains with
published sensitivity figures. It is further along than we are on the
evidence. Two things leave room beside it. It reads the model's internal token
probabilities, so it works only with models you host yourself and cannot be
pointed at a commercial API, where most deployments live; and its own
documentation says its null must be re-measured on each new stack. a-prime —
the tool this paper describes; the name is the method, run the baseline
twice and let baseline-prime calibrate the comparison — reads only the text
that comes out, which is slower and less informative and works anywhere.

Two things appear not to exist. No tool we found infers rules about a
system's output from the baseline's own output distribution; everything
adjacent, schema assertions and constrained decoding, is written by hand. The
nearest ancestor is Daikon, a 2001 program-analysis tool, and it was never
ported to language-model output. And no tool we found uses a repeated baseline
run as a general way to calibrate a black-box comparison; the
false-discovery arithmetic behind it is standard in proteomics and has, as
far as we can tell, no prior use in evaluating language models.

And one thing has not been studied at all: whether any of this transfers
across domains. One recent paper tested moving a detection threshold across
domains for a related task and found its apparent transfer was driven by how
often the target occurred in each domain rather than by the method. That is a
warning about design, which section 7 takes, and it is not an answer to the
question.

---

## 3. The idea: run the baseline twice

Suppose you have a system that calls a language model, and you are about to
change something behind it: the model, the prompt, a retrieval index. Call the
version you trust the **baseline** and the version you are about to ship the
**candidate**. You have a few hundred inputs that your system actually sees.
You have no labels for them, and no reference answers, because almost nobody
does for their own domain. The question is which inputs now get a different
behaviour, and how often you will be wrong when you say so.

The hard part is not finding differences. A new model rewords everything, so
every output differs from the one before it. The hard part is knowing which
differences are bigger than the ordinary variation the baseline already shows
from one call to the next. That needs a measurement of ordinary variation, and
the baseline can provide it.

So before comparing the baseline to the candidate, run the baseline against
itself a second time. Three runs in all: the baseline, the baseline again, and
the candidate. We call the second baseline run the **decoy** arm, taking the word from
protein identification, where a decoy is a match known in advance to be
false, so that counting decoys estimates how many real-looking matches are
false too. Here the decoy is a comparison in which nothing changed, run so
that its differences can stand for noise. Any
difference the decoy shows against the first baseline run is noise by
construction, because nothing changed between them. That noise is the yardstick. A difference between the
baseline and the candidate counts only if it is larger than the differences
the baseline shows against itself.

### Samples, clouds and checks

Each run calls the system more than once per input, because a language model
answers the same question differently on different calls. We call each answer
a **sample** and the set of samples for one input from one run a **cloud**. A
cloud is what gets compared, never a single answer.

A **check** is one way of turning two clouds into a number that is larger when
the clouds differ more. The simplest one counts how the answers are shared out
between distinct answers and asks how much of that share moved. Section 4
describes the checks that read meaning rather than wording. Every check is
scored twice per input: once for the baseline against the candidate, giving a
**target** score, and once for the baseline against the decoy, giving a
**decoy** score. The decoy scores are the distribution of this check's
nonsense, measured on the same inputs, the same models and the same day.

### What a false discovery rate is, and how the decoys set one

Suppose the tool flags forty inputs as changed. The **false discovery rate** is
the share of those forty that did not really change. You choose a budget for
it before you run anything, written `q`. At the default `q = 0.10`, you are
asking that at most about one flagged input in ten be a false alarm.

The decoys turn that budget into a threshold. Picture every target score and
every decoy score sorted on one line. Slide a cut down from the top. At any
cut, count the targets above it and the decoys above it. A decoy above the cut
is a false alarm that we can see, because we know it is noise, so the decoys
above the cut estimate how many of the targets above it are noise too. The
estimate is

    (decoys above the cut + 1) / (targets above the cut)

and the tool takes the lowest cut at which that estimate is still within `q`.
Everything above that cut is flagged. If no cut qualifies, nothing is flagged.

The `+ 1` is deliberate. Without it, a cut with no decoys above it and one
target above it would claim a false discovery rate of zero on the strength of
one lucky draw. The correction is the one proposed by Barber and Candès in the
knockoff literature, and the selection arithmetic is the target-decoy method
from protein identification by mass spectrometry, where it has been standard
since the mid-2000s. What is not borrowed is the decoys themselves.
Proteomics manufactures its decoys by reversing protein sequences; here the
decoy is a second genuine run of the old system, which carries the real
comparison's dependence structure instead of approximating it. We have not
found a prior use of the arithmetic for comparing two versions of a
language-model system.

The textbook alternative for controlling a false discovery rate is the
Benjamini-Hochberg procedure, which works from p-values. We do not use it, for
a reason that matters in production. Its guarantee depends on how the inputs
depend on each other, and a corpus drawn from real traffic is full of near
duplicates with lumpy dependence that nobody has characterised. The decoys do
not need that dependence characterised, because they are subject to it too.
They also need no distributional assumption and no p-value: any check works
as long as a larger number means more different. That inheritance is an
argument, not a theorem: what the guarantee formally needs is that under no
change, target and decoy scores are exchangeable, and limit 8 names the
known way a corpus can break it, undetected near-duplicates. The synthetic
validation below is where the arithmetic is checked against truth.

### The floor: the tool cannot report fewer than ten changed inputs

The `+ 1` has a consequence that is arithmetic, not a tuning choice. Even with
no decoys above the cut, the best estimate the tool can make is `1 / targets
above`. At `q = 0.10` that is within budget only once ten targets are above the
cut. At `q = 0.05`, twenty. So the tool cannot report a single changed input,
or any number below `1 / q`.

This is the most important thing to know before using it. An empty report
means fewer than ten inputs cleared the bar. It does not mean nothing changed,
and the two cannot be told apart from the report alone. If what you need is to
catch one specific broken input, compare that input's outputs directly and do
not use this.

It also sets the size of the input set you need. Write `a` for the share of
your inputs on which a change actually fires, and `s` for the share of those
that then clear every decoy. The set must satisfy

    n  ≥  (1 / q) / (a · s)

A worked case from the first run against a real system — the development
system of section 6, a retrieval assistant for a video game with an
authored knowledge base: thirty inputs, four
samples per cloud, a stale-data fault that fired on fifteen of the thirty.
Two different checks each put nine inputs above every decoy and a third put
eight, with no decoy above the cut in any of them, which is as clean a
separation as the method can produce. Nine is one short of ten, so the best
estimate was `1 / 9 = 0.111`, just over the budget of `0.100`, and the report
said nothing. The report now says why, next to each check
(Appendix D).

The `s` term is set by how finely a check can score. With four samples per
cloud, the share-of-answers check can only take the values 0, ¼, ½, ¾ and 1, so
most of the fifteen fired inputs landed on the one value with no decoy above
it and the rest fell short. More samples per cloud make the statistic finer;
more inputs make more of them fire. Both help, and they are not
interchangeable, because only the first fixes the coarseness.

### Twenty samples per cloud, not ten

On a synthetic system where we control exactly which inputs changed, we
measured how often a moderate change is caught at the `0.10` budget. With ten
samples per cloud the answer was 17.5 percent. With twenty it was 71 percent.
With forty, 98.5 percent (re-measured under the corrected tied-score
estimator; the first-recorded figures were 8, 73 and 98, and both passes are
in the findings log). Ten is a floor from counting arguments and, at one
moderate change in six caught, not a working rate. The working minimum is twenty,
which means sixty model calls per input across the three runs. Budget for that
and reduce the number of inputs before reducing samples per cloud, because the
sample count is what the statistic stands on.

### The seed

Many deployments leave the sampling seed unset, and some pin it for caching or
audit. The three runs should do whatever the deployment does, and the tool
records which. There is one configuration to refuse: both baseline runs pinned
to the same seed. We measured eight repeated calls with the same request under
a pinned seed and got two distinct outputs; with the seed unset, eight. A decoy
arm supported on two points cannot calibrate anything, and the failure is
silent, because the arms record cleanly and the false-discovery column fills
with confident numbers. The tool warns when it can see that both baseline arms
share a pinned seed. It cannot always see it, so the warning is a courtesy and
its absence is not a certificate.

### One threshold per output shape

The cut that gives a 5 percent false-alarm rate on one of the meaning checks
ranged from `0.011` on multi-sentence summaries to `0.888` on numbered lists of
reasoning steps, a factor of eighty. One threshold for all shapes would be
wrong for at least two of them. So the tool sorts inputs by the shape of the
baseline's output, short answer, JSON, list or prose, and calibrates each shape
on its own decoys. A shape with fewer than thirty inputs is pooled with the
others rather than given a threshold fitted to too little, which also means
the `1 / q` floor applies per shape. Before the nine-cell matrix of section 8
every run had fewer than thirty inputs per shape; in the matrix five of the
nine cells had thirty or more in one shape and fitted that shape its own
threshold, with the rest pooled, and no cell has yet had two shapes of thirty,
so one per-shape threshold has never been compared against another.

### Does the promise hold?

The only place a false discovery rate can be checked is a system whose true
answer is known, which no real system provides. On a synthetic one with known
ground truth — four hundred inputs of which forty changed, three sample
counts (ten, twenty and forty per cloud) crossed with three change sizes,
five seeds per cell — asking for at most 10 percent false alarms produced a
realised rate of 10.1 percent or less in every cell. The validation was
re-run after the tied-score correction that section 8's provenance notes
describe: power moved only downward, by at most 0.075, and the realised
rate fell exactly where it had sat closest to the budget, 0.100 to 0.092 in
the tightest cell. Both passes are in the findings log. On the worked example that ships with the code, three hundred inputs of
which thirty really changed, the tool flagged twenty-nine, of which one was a
false alarm: 3.4 percent against the 10 percent budget, catching 28 of the 30.

No check votes. Each reports on its own, because combining them would need
weights, weights would have to be fitted, and fitting them anywhere other than
inside the held-out validation described in section 7 is exactly what would
make the result untrustworthy. The report names which check fired on each
input, and the reader decides. Each check holds its own budget, so the union
of flags is reported without a budget claim of its own: several checks at 10
percent each need not give 10 percent on the union, and the realised rates
of section 8 are the empirical check on how much that costs.

For the record, the full roster. Six checks ship: the **share-of-answers**
check (how much of the mix over distinct answers moved), the **new-answers**
check (how much of the candidate's output falls on answers the baseline
never gave), the **spread** check (how widely a cloud's samples spread
across its answers), the **contradiction** check and the
**information-direction** check (both asked of the judging model of section
4, where the latter is introduced as entailment asymmetry), and the
**embedding** check, which ships switched off behind the gate section 4
describes. The structural rules of section 5 report beside them and are the
one part of the report not subject to the floor above.

---

## 4. What each check sees, and what it misses

A check is only useful if we know which kinds of change it notices. To find
out, we need cases where the answer is known in advance. So we built 896 pairs
of texts by hand, from templates, where we decided what the relationship
between the two halves is. The relationship is one of three:

- **Preserving**, 256 pairs: only the wording differs. The same facts rendered
  as prose and as a bulleted list; a sentence replaced by a synonym; two
  independent sentences swapped. A good check ignores these.
- **Breaking**, 512 pairs: one fact differs and nothing else. A number, a
  date, a name, a unit, a quantifier such as *all* becoming *some*, a
  decision flipped, a negation inserted, or a condition deleted. A good check
  flags these.
- **Register**, 128 pairs: the facts are identical and the confidence of the
  text changed, by an added hedge or an added assertion. These are reported on
  their own, for a reason given below.

Each pair comes from one template with one deliberate difference, so nothing
varies except the thing we meant to vary. The pairs span four subject areas and
four output shapes, from thirty to about 150 words. The asymmetry between the
preserving and breaking pairs is deliberate. Preserving pairs change a lot of
wording and no facts; breaking pairs change one fact and no wording. That is
what swapping a model does: it rewrites the surface of every output and
changes the substance of a few, and the difficulty is telling those apart.

The pairs have their own tests, independent of any check, because a broken
pair and a blind check produce the same number. On first assembly those tests
found three kinds of pair whose two halves were silently identical, because
the intended change had nothing to act on in that output shape. Any of them
would have produced a clean, plausible finding such as "this check detects none
of the quantifier changes in short answers", and it would have been recorded
as a fact about the check.

### How the numbers are read

Two figures recur. A check is deployed at a false-alarm budget, so we set each
check's threshold at the point where it wrongly fires on 5 percent of the
preserving pairs, and then ask what share of each kind of breaking pair it
catches at that same threshold. We call that share the detection rate, and it
is always out of 64 pairs. Where a check is read at both ends, the budget is
2.5 percent per end. The 5 percent budget here is a measurement convention
for comparing checks on hand-built pairs; the shipped tool never uses these
thresholds — deployment cuts come from section 3's decoys — so this section
predicts what a check can see, not the rates the tool achieves.

The second figure is a ranking score, the probability that a randomly chosen
breaking pair scores higher than a randomly chosen preserving pair. A score of
1.0 is perfect, 0.5 is a coin flip, and below 0.5 means the check ranks
rewordings as more different than fact changes, which is worse than useless.

### Figure 1: the blind-spot map

[Figure 1: `docs/figures/blind_spot_map.svg`. Rows are checks, columns are
kinds of change, each cell the share of 64 pairs on which the check fired at
its budget. The grid compares three judging models on the same text; the block
under it is the configuration the tool ships with, where text is normalised
before judging. The bottom block lists the changes that were too small for
anything to see.]

### Comparing embeddings performs worse than chance

An embedding turns a text into a list of numbers, positioned so that texts
with similar meaning sit close together. Comparing the distance between two
outputs is the obvious check, and it was the first design's primary one.

Measured across three embedding models from three different families, the
ranking score was 0.39, 0.44 and 0.53: two below a coin flip, the third
sitting at one, its per-kind scores running from 0.21 to 0.58 on the four
kinds read next. The failures are on the changes that matter most. On a changed number, a
changed date, an inserted negation or a changed quantifier, the detection rate
is 0 to 2 percent for all three models. Only a swapped name clears the noise,
at 34 to 56 percent, and a deleted condition at 6 to 31 percent, the latter
because deleting a sentence changes the length.

The mechanism is mundane. Rewording a sentence moves its embedding about
twenty times further than changing a number, a date or a negation inside it.
Measured with the smallest model, a paraphrase moved the text by 0.030 and a
changed fact by 0.002. So the check reliably reports that a harmless rewording
is a large change and that a flipped decision is a small one.

It recovers when the wording is stable. Compared against only the mildest
rewordings, a single substituted phrase, the same three models rank correctly
at 0.54, 0.61 and 0.82. So the check is not useless; it is conditional on the
new system phrasing things much like the old one, and that condition can be
measured. The tool therefore measures it, and switches the check off for any
input where the wording has drifted past the point at which it was shown to
work. A check that performs below chance is worse than no check, because
somebody will believe it.

### A model that reads two texts together catches seven of the eight

The replacement reads both texts at once. It is a model trained for **natural
language inference**: given two sentences, decide whether the second follows
from the first, contradicts it, or is unrelated. **Entailment** is the
relation where the second text follows from the first; **contradiction** is
the relation where the two cannot both be true. The check asks how strongly the
candidate's output contradicts the baseline's.

On raw text, the model we ship with catches every one of the 64 swapped
names, changed numbers, changed dates and inserted negations, 63 of 64 flipped
decisions, 57 of 64 changed quantifiers and 53 of 64 changed units. It holds
across the four output shapes and the four subject areas: the detection rate
over all seven kinds ranges from 96 to 98 percent per subject area, on 112
pairs each (figures under the first-recorded rule; Appendix A names the two
kinds the map's rule moves by a few pairs). That stability across subject matter is the first evidence bearing
on this paper's question, and on its own it settles nothing, because it covers
one judging model, one kind of system and four subjects.

### The eighth kind needs a different question

Of the 64 deleted conditions, contradiction catches none. The ranking score is
0.53, a coin flip. The reason is structural rather than a weakness of the
model. A text with a condition removed does not contradict the original. It
says less, and asked "do these contradict?", the model answers truthfully: no.

Asking a different question of the same model fixes it. Instead of
contradiction, measure the asymmetry in entailment: how much more the old
output implies the new one than the reverse (the report and section 8 call
this the information-direction check). That is one number with two
readings, one at each end.

Read at its upper end, where the old output implies the new one far more
than the reverse, it catches a deletion. That reading catches 59 of 64
deleted conditions on raw text and 63 of 64 once text is normalised,
presentation stripped before judging (two subsections below), and it
fires on 0 to 5 percent of every other breaking kind.

Read at its lower end, where the new output implies the old one far more
than the reverse, the same number catches added content. On the 64 pairs
with an added hedge and the 64 with an added assertion, the lower end fires
on every one, and on 4 percent of the breaking pairs taken together, though
on changed units and quantifiers alone it reaches 12 percent.

So the two ends name two different faults: strongly positive means the new
output says less than the old, strongly negative means it says more. The
first implementation took the absolute value, which collapsed the two ends
into one and threw away the only part that identified the fault. The two
questions are complementary. Contradiction covers seven kinds and misses
deletion; entailment asymmetry covers deletion and almost nothing else.
Together they cover all eight, and both answers come from the same pair of
model passes, so the second costs nothing extra.

One caution travels with that result. The lower end is not a confidence
detector. Both register directions score negative because both add a clause,
so what is measured is the direction of information volume. Whether it can
tell an added hedge from an added fact is untested.

### Why register is reported on its own

An added hedge changes no fact, so calling it a breaking change would make
that group inconsistent. Calling it preserving would be worse. A change in how
confident a model sounds, with no change in what it says, is a documented
production failure: when a widely used assistant became noticeably sycophantic
in April 2025, every labelled test its developers ran passed, and the change
was rolled back after four days of user complaints. So these pairs are
measured and reported apart from both the false-alarm budget and the detection
rate, and the reader decides what to make of them.

An earlier version of the suite labelled added hedges as preserving. The
judging model refused to treat those pairs as equivalent 80 percent of the
time, which was the first hint the label was wrong.

### Normalising text first buys detection and moves the false alarms

Reformatting prose as a bulleted list trips the contradiction check on 9 of
64 preserving pairs, and reformatting is among the commonest things a new
model does. So the tool strips presentation before judging: bullets, headings,
whitespace, case. On the figure that is the difference between the grid and
the block beneath it. With normalisation on, the contradiction check catches
all 64 changed units and all 64 changed quantifiers, and the entailment
asymmetry catches 63 of 64 deleted conditions, up from 53, 57 and 59.

What normalisation does not do is reduce false alarms. The total is pinned at
5 percent by the way the threshold is set, so the false alarms moved: from
reformatting, where there are now none, to substituted synonyms, 9 of 64, and
rewordings, 4 of 64. That is a worse place for them to live, because a
substituted word is harder to strip than a bullet, and it is why we report
normalisation as a gain in detection only.

### These numbers describe a model, not a method

Substituting a second judging model trained for the same task, from a different
family, reproduced the direction of every finding above and none of the
magnitudes. On the same raw text, it catches 23 of 64 changed units where the
first model catches 53, 37 of 64 changed quantifiers against 57, and 49 of 64
flipped decisions against 63. On deleted conditions through entailment
asymmetry, 38 of 64 against 59. It also fires on 9 of 64 plain rewordings
where the first model fires on none. Individual kinds of change differ by up to
47 points.

So the judging model is a first-order design choice, not an implementation
detail, and every number in this section describes the model named in the
appendix. It also raises a question this study is not designed to answer. The
paper's claim is about whether detection survives a change of subject domain,
and we have direct evidence that it degrades across a change of judging model.
We say so here rather than let a reader assume otherwise.

The second model does catch 18 of 64 deleted conditions through contradiction,
where the first catches none. An earlier version of this work had generalised
one model's zero into a property of the technique. It is a property of that
model.

### From samples to answers: the clustering the mix checks stand on

Two of section 8's checks, share-of-answers and new-answers, read a
partition of samples into answers, so the rule that builds the partition
belongs here with the other instruments. For one input, the samples of the
two clouds being compared are pooled, presentation is stripped by the same
normalisation as above, and only the distinct strings that remain go on.
Two outputs count as the same answer when each entails the other — the
bidirectional test the semantic-entropy line of work uses — judged by the
same model as the contradiction check at a fixed probability cut of 0.7,
chosen on the hand-built pairs before any system existed and recorded with
its reasoning in the project's findings log. That relation is not
transitive: A can match B and B match C while A and C do not, so the
partition depends on the order in which strings are considered. The order
is therefore fixed, most frequent string first, and each new string is
compared to one representative per existing answer rather than to every
member, which keeps the judging cost linear in the number of answers. The
partition inherits the judging model's limits: what counts as "the same
answer" is that model's opinion at that cut, and the second judging model
would draw a different partition, which is one more face of limit 3.

### Below these sizes, nothing fired

The map's bottom block lists what no check saw, because a map of coverage is
misleading without the floor under it.

- A shift in how often the system picks each of its answers, below about half
  of the share, at twenty samples per cloud. A shift of 0.3 was caught 0
  percent of the time at every sample count tested.
- Fewer than ten changed inputs at the default budget. Nothing can be
  reported, by the arithmetic of section 3, however clean the separation.
- A twelve-word hedge inside a 150-word output. No meaning check caught it; a
  rule about output length caught it incidentally.
- Corrupted characters appended to an otherwise correct output. No meaning
  check can see them, because a corrupted output means the same thing. Only
  the structural rules of section 5 catch them.
- Ten percent of retrieved rows corrupted. A controlled study on five hundred
  questions measured no downstream change at all at that level, so a miss
  there is not scored against the detector.

### What this measurement cannot say

The changes are synthetic and each alters one thing; real regressions combine
several, so these figures are probably optimistic. Only two judging models
were tested and they disagree by up to 47 points per kind of change; the
embedding finding is the more trustworthy of the two because it replicated
across three model families. The 5 percent budget is a convention, and a
different budget moves every detection rate. Everything is English and
generated from templates, and nothing here says anything about other languages
or about free text no template produced.

## 5. Rules the baseline teaches about itself

The checks in section 4 read meaning. Some failures have none to read. A
model that starts emitting Thai characters in the middle of English replies,
or raw `\u` escape codes instead of the glyphs they stand for, or JSON with a
key missing, has not changed what it is claiming. A judging model, asked
whether the corrupted output means the same as the clean one, answers
correctly: yes. So these failures need a check that reads structure and
ignores meaning, and such a check needs rules about what the output should
look like.

We do not write those rules. The baseline writes them, by example.

### Where the idea comes from

In 2001 a tool called Daikon watched programs run and guessed the rules their
variables obeyed: this value is never negative, that list is always sorted.
The rules were inferred from observed executions rather than written by the
programmer, and they turned out to be a good way to catch a change in
behaviour, because a rule that held for a thousand runs and breaks on the next
one is worth a look. Nobody appears to have applied the idea to the text a
language model produces.

Daikon's known weakness is that it proposes far more rules than a person can
review, and most of them are true by coincidence. Fit a range exactly to the
values seen so far and every range is a rule. The two mechanisms below are the
answer to that.

### What is inferred, and what each rule is for

From a few hundred baseline outputs, the tool proposes candidate rules of
these kinds: the output parses as JSON; a named key is always present and
always of the same type; a field only ever takes one of a handful of values;
the characters belong to one script; there are no raw escape sequences or
control characters; the text ends with a terminator rather than mid-sentence;
no refusal phrase appears; the word count and line count stay inside a range.

None of these is invented. Each kind corresponds to a failure that has
happened in production. A large professional network measured schema errors in
model output at about 10 percent and cut them to about 0.01 percent with a
defensive parser. Three unrelated serving faults at two providers, a
misconfigured accelerator, a miscompiled operation and an aggressive
quantisation, all produced wrong-script characters or raw escapes in otherwise
correct replies. Truncation leaves a mid-sentence stop. Refusal drift leaves a
phrase.

Rules are fitted tight, in Daikon's style. A range fitted exactly to the
observed minimum and maximum is the strongest claim the data supports, and
guessing a safety margin up front would be inventing a number. Ranges rarely
survive as hard rules, and that is informative rather than a defect.

### The second baseline run prunes coincidence

Every candidate rule is checked on both baseline runs. A rule that holds on
the first run of a system and breaks on a second run of the same system was
never a rule; it was an accident of one sample. This is the decoy arm doing a
second job beyond calibrating the false-alarm rate, at no extra cost, because
those samples already exist.

What survives is sorted into three bands by how often it held on both runs:

| held on both baseline runs | what happens |
|---|---|
| 99 percent of the time or more | enforced against the candidate, no person involved |
| between 60 and 99 percent | shown to a person as a question: "this held 87 percent of the time, is it a rule or usual variation?" |
| less than 60 percent | discarded |

A rule that clears 99 percent on the first run and fails on the second is
demoted to the middle band rather than discarded, because the data says
something is going on, just not that it is an invariant. Only the top band is
enforced automatically; firing on the middle band would bring back the flood
the band exists to prevent. The person never sees a thousand candidates. They
answer a few dozen questions the system has already established are worth
asking.

### What the rules caught that nothing else could

On a synthetic system producing realistic 150-word outputs, we injected six
kinds of fault at three severities each and ran both the meaning checks and
the rules. Refusals and truncations were caught by both. Deleted content was
caught by the meaning checks, 73 percent of the time at the lowest severity
and always above it. Corrupted characters and raw escape codes were caught by
the rules at every severity and by no meaning check at any, for the reason
given at the top of this section: a corrupted output means the same thing.
There the rules are the only cover for a whole class of fault.

A rule describes the system as a whole, not one input, so it is not subject
to the ten-input floor of section 3. On that same first run against the
development system,
where the floor suppressed every meaning check, the rules were the one part
of the report that could say anything: eight rules were inferred, all eight
held on both baseline runs, and the candidate broke two of them, a word-count
range on 2 of 120 outputs and a line-count range once. That is a small number
of changes reported from a run that otherwise reported none, and it was not
designed for.

### What has not been shown

The pruning mechanism has not yet been exercised by a realistic system. The
synthetic one produces no coincidental rule for the second baseline run to
knock down, so every "zero pruned" reading so far says nothing about whether
pruning is needed. Daikon's over-generation may be milder at this sample size
than its reputation suggests, because three hundred draws already explore a
range; that is a hypothesis, not a finding.

A tightly fitted rule can be tipped by an ordinary draw of the baseline. One
shifted draw produced a word-count violation on 2 of 200 outputs from a
candidate where nothing had changed, a 1 percent false-alarm rate on that
rule. That is one draw and not a measured rate, and it is what the middle band
is for.

All rules are about the whole corpus. Nothing yet infers "for this input the
answer always mentions 42,000", which is plausible at twenty samples per cloud
and untried. The script rule will produce a permissive rule and catch nothing
on a system that legitimately switches language per input. And the cap of six
distinct values for an enumerated field is a guess, not a measurement.

---

## 6. The systems under test, and the faults

To find out whether detection transfers across domains, we need systems in
several domains where we know, for every input, whether a given fault touched
it. No real deployment tells you that. So we built nine systems whose
knowledge we author and whose tools we control, which is the only way to have
per-input ground truth, and we accept the cost that comes with it: nothing
here has run against a production system, which is limit 4 in section 9.

### Nine systems: three domains by three output formats

Each system is a tool-calling agent over a knowledge pack in one of three
domains: banking, logistics, hospitality. Each exposes the same eight tools,
looking up a record, searching its history, reading a policy, computing a
ratio, evaluating eligibility, listing prior records, verifying a document and
recording an action, under domain-specific names. The packs are generated from
a seed with identical structure in every domain, differing only in vocabulary
and subject matter. If the detector behaves differently on banking than on
logistics, the difference cannot be that one domain was given a richer agent.

The three output formats are a JSON object with four named keys, three to
five sentences of prose, and a single decision line beginning APPROVE, DECLINE
or ESCALATE. All three call the tools, because real extraction and
summarisation agents retrieve before they write, and they differ in what they
must produce, which is what the per-shape thresholds of section 3 depend on.

Two things were measured before the systems were committed to. The 8-billion-
parameter models we use picked the right tool on 16 of 16 single-tool
requests among the eight, and the eight tool schemas cost 461 to 751 prompt
tokens, not the 1,200 to 2,000 the design had assumed. Eight tools cost
nothing in reliability.

### What the first live run found

Running all nine systems against a live model for the first time, 36
invocations in 185 seconds, found four defects in the systems themselves, and
none of them had been caught by 159 unit tests. A quarter of every corpus
returned an empty output, because the one request that needed a figure could
not reach it through any tool and the model ran out of steps hunting for it.
The model wrote its deliberation into the output and closed it with a tag it
never opened. A quarter of outputs were cut mid-sentence by a generation cap
set too low. And an amount filter named no direction, so "above 1000" became
"at most 1000".

The second and third of those matter beyond this project. How much a model
thinks aloud, and where it gets cut off, are exactly the kinds of thing that
change when a model is swapped. Left in place, either would have produced a
strong and entirely spurious regression signal. Both are now stripped or
recorded, and the run that found them is why every test double in this
project is built from captured responses of a live server rather than written
from memory of the API: eight separate divergences between the two were found
that way, each of them a place where a hand-written fake was more cooperative
than reality.

The decision-line format is the one that did not come right. It produces a
distinct output shape, which the grid needs, but it obeys its own instruction
on 4 of 12 attempts, puts the decision last, and varies 36-fold in length where
summaries vary 3-fold. Three rounds of fixes bought three inputs, at which
point further fixing becomes tuning the bench until the number looks right. It
is kept as it is.

### The models

Four locally served models from four labs, two of them with different
architectures, all under a permissive licence. The nine cells of section 8
were all driven by one of them, the 8-billion-parameter model Appendix F
names; the other three are the pool for the second-model row that section 8
lists as missing. They were chosen for family
diversity rather than capability, because capability did not discriminate:
every 8-billion-parameter model tested drove a chained two-step tool loop 12
times out of 12, and the one 3-billion-parameter model failed a quarter of the
chains. That smaller model is kept as a deliberately weak system, whose high
natural error rate tests whether the detector reads "bad" as "changed".

Two of the four, as shipped, silently inject faults the study is trying to
measure. One vendor template inserts a hidden system prompt of about 540
tokens that interpolates today's date, so the prompt changes every midnight
and a run straddling midnight compares two prompts nobody edited. Another
defaults to reasoning before answering and can spend its whole generation
budget on the reasoning and return an empty string, which is indistinguishable
from a truncation fault. So every system under test gets an explicit system
message and explicit sampling parameters, vendor defaults are never compared
(default temperature alone differs 1.0 to 0.15 across the pool), and a run
that crosses midnight is flagged in the report.

### The faults

The faults come from a taxonomy of fourteen classes, frozen in a dated
document before any threshold in the detector was tuned, so that the detector
could not be fitted to the faults it would be scored on. Nine classes have at
least one documented production incident behind them: a model swap, a prompt
regression, a change to the tool surface, provider drift, a stale or corrupted
knowledge base, cache contamination, serving-stack corruption at a fixed model
version, sticky routing, and persona drift. Five more have a documented
mechanism and no incident with a measured blast radius, the share of
requests a fault touches: input truncation,
retrieval degradation, output truncation, refusal drift, and a mismatch in how
the prompt is serialised to tokens. That grading is carried into the results
rather than smoothed over. One class the original design listed, a change in
decoding parameters, was dropped for having no documented instance at all.

Every fault is injected across the blast radii that occur in the wild, which
is a separate axis from its class. The documented split is not real-versus-
injected but shared-artifact versus request-path. A fault in something with
one copy, a system prompt or a model version, hits at least 84 percent of
requests and usually all of them. A fault on the request path, in routing or
load balancing or provider selection, runs between 0.0004 and 16 percent, and
the same routing bug measured below 0.0004 percent on one surface and 16
percent on another in the same week. Sticky routing concentrates a request-
level rate onto a subset of users: 0.8 to 16 percent of requests became about
30 percent of one surface's users (Claude Code). If the harness injected every fault globally, a detector
would learn that "global" means "injected", which is an artifact of the
harness with no counterpart in production.

Two severity floors are set by published evidence rather than by us. A
controlled study on five hundred questions found that corrupting 10 percent of
retrieved rows produced no measurable change in any downstream metric, so a
miss at that level is not a detector failure. And real production prompt
edits, measured across fourteen commits of a flagship deployment's published
prompts, are one to three lines; a harness that rewrites whole prompts injects
something that does not happen.

### Ground truth is per input, never per system

A fault configured on a system is wrong as a label for every input it never
touched. Truncation cannot truncate a four-word answer. A schema break only
bites JSON. A refusal only bites where the system would otherwise have
answered. Labelling every input of a faulty system as changed is label noise
by construction, and it is the kind that inflates every downstream number in
the direction that looks like success. So every injection records, per input
and per sample, whether it actually fired, and that record is what the
detector is scored against. On the first real run, a stale-data fault
configured on the whole system fired on 15 of 30 inputs, and the detector was
graded on those fifteen.

The harness injects a fault in one of three ways, and the difference is about
whose fingerprints are on the output. The first rewrites an output after the
fact: truncating it, inserting corrupted characters, replacing it with a
refusal. That works on any system, including one we did not build, and it
leaves our vocabulary and sentence shape in the output, so in principle a
check could learn to spot us rather than the fault. The second degrades what
the system's tools return, serving older rows of the right record, or
well-formed rows of the wrong one, and lets the model write a different answer
itself. The third edits the lines of the system prompt, on the one-to-three-
line scale of real production edits measured above, which is the frozen
taxonomy's severity ladder for prompt edits, and again lets the model write. Outputs from the second and
third carry only the model's own fingerprints, which is what a real regression
looks like.

For a prompt edit, whether an input counts as affected is decided by exposure:
the edited prompt was sent and the model answered. Whether the edit actually
changed the answer is the detector's question, and deciding it in the harness
would need a second clean call for every input at double the recording cost.
That convention errs towards scoring the detector as having missed inputs it
had no way to see, never the reverse, and it is why recall on prompt
regressions is reported as a lower bound.

### Keeping the detector away from the answers

The role that tunes the detector must not be the role that seeds the faults,
or the detector will learn the seeds. In this project the guarantee is the
commit history rather than a promise: every threshold in the detector, the
clustering cut, the choice of checks, the false-discovery machinery, was fitted
and committed against the hand-built text pairs and the synthetic system,
neither of which contains an injected fault, before the fault harness existed.
Anyone can check the order.

One further system, a retrieval-augmented assistant for a video game with an
authored knowledge base, is the development system: the one whose correct
answers we know, and the one the detector was built against. It is excluded
from every transfer number and reported on its own.

---

## 7. Study design

This section was written before any of it had run, so that a reader could
judge the design before the result existed, and so that the result, when it
came, could not be shaped by the design being written afterwards. It stands
as written, with three dated insertions in square brackets where they sit,
each added after the run it quotes; nothing else was edited after the fact.
Section 8 reports what has run against it.

### The claim the study can support

Across a set of systems spanning the three domains and three output formats
above, with the detector's every threshold chosen without sight of the system
it is tested on, the detector flagged changed inputs at the chosen
false-discovery budget and detected injected faults down to a stated severity
per fault class, and its performance on a system it has not seen is expected
to fall within a stated interval.

The interval is wide, and that has to be said before any number. The unit of
evidence for a claim about transfer is the system, not the input, because
inputs within one system are near-replicates of each other. With six systems
and the detector succeeding on every one, the 95 percent lower bound on the
per-system success rate is 0.54. With nine, 0.66. "It worked on every system
we tried" is consistent with failing on a third of the systems we did not.

### Leave one system out

Every threshold and every fittable choice in the detector is selected inside
a held-out loop. Hold out one whole system. Fit everything on the rest. Test
on the one held out. Repeat for each system. The same is done leaving out one
fault class at a time, and the two are crossed. A system is never split
between fitting and testing, not even across severities of one fault, because
a detector will learn a system's identity, its output style and its noise
level, as if it were a fault signature, and random splits inflate every
number. Random-split numbers are reported beside the held-out ones so that the
inflation is visible, and never instead of them.

### The things that would silently invalidate the result

Some mistakes make a study fail loudly. These make it succeed falsely, so
each is a rule rather than a hope.

**Base rates.** A published attempt to transfer a detection threshold across
domains found that its apparent transfer was driven by how often the target
occurred in each domain rather than by the method. So the rate at which
inputs change is controlled across our domain cells by design, before the
study runs. Left uncontrolled, the transfer finding would be uninterpretable
in either direction.

**Pre-registration.** The fault taxonomy and its severity ladders were frozen
in a dated document before any tuning. Changes to it are dated additions with
a reason, never edits in place.

**A sealed holdout of real regressions.** A set of thirty to eighty regressions
that actually happened, opened once, with the opening recorded. It is not
collected yet, and when it is, its power is limited: at thirty cases, a recall
of 0.80 has a 95 percent interval from 0.63 to 0.90, which can show
catastrophic non-transfer and nothing finer. Worse, collectable regressions
are the ones somebody noticed, which are the loud ones.

**Pinned instruments.** The judging model and the embedding models are locked
to specific revisions, listed in the appendix. Changing one makes every earlier
number incomparable and is recorded as such rather than carried over. The
sampling seed is deliberately outside this rule, for the reason in section 3:
pinning it on both baseline runs collapses the yardstick.

**Provenance.** Every number traces to a run identifier and a hash of the
configuration that produced it. The hash covers everything that changes a
result: the instrument revisions, the sample count, the budget, the fault, the
seed policy and a fingerprint of the inputs. It deliberately excludes things
that do not, such as which machine served the model, so that the same run on
two machines is one configuration. A results row without its run identifier
and its hash is refused at write time rather than warned about, because an
untraceable number in a results file looks usable.

### The cost, and where it goes

Detection is cheap and recording is not. [Added after the first run:
recording took 589 seconds and detection 10 on the development system.] At
the working minimum of
twenty samples per cloud and three runs, one system in one domain and format
is 1,800 model calls for thirty inputs, and a chained tool-calling format
costs about three and a half times a summarising one. [Added after the
runs: measured in section 8 at six samples, three and a half to fifteen
times by domain, and eight and a half across the row.] Three things keep that
tractable: calls for one input are grouped so a server with prompt caching
pays the shared prefix once per input rather than once per call, which on the
measured hardware is the difference between weeks and hours; runs checkpoint
after every triple of calls, the three calls for one input and one sample,
and resume where they stopped, so a long run can
be paused from another terminal and does not have to finish in one sitting;
and a run whose model server has died is stopped within seconds rather than
recorded as complete, which happened once and produced a checkpoint that
called itself finished while 97 percent of its samples were connection errors.

### What will be reported, and what will not

Every number with its denominator and its interval. Negative results with the
same care as positive ones; a finding that detection does not transfer is the
more interesting outcome and is written up as such. The development system
separately, never pooled. And four things we will not claim: that the method
is domain-agnostic, as a bare statement; any recall or precision on real
regressions beyond what the holdout can support; that the tool can tell a
regression from an improvement; and any headline number produced under a
random split.

[Added as the results landed: section 8 holds the six-sample matrix and
the twenty-sample rows, and ends with what is missing.]

## 8. Results

The nine-system grid of section 6 has been recorded in full at six samples
per cloud and analysed, and this section reports that matrix. It answers the
question in the title at the width the data allow, and it then reports a
second finding, one this study generated rather than set out to test, which
is marked as such wherever it appears. A second configuration, at twenty
samples per cloud, was then recorded for the summary row and for one JSON
cell; it is the test of the first finding's calibration and of the second
finding, and its outcome is reported where each prediction was written down.
Everything here comes from the per-cell result files, nine for the
six-sample cells and five for the twenty-sample cells, each carrying its run
identifier, configuration hash and the code revision that produced it. The
six-sample cells have been analysed four times, the second after a
correction to how the estimator counts tied scores and the last on 10
November on a tree with nothing uncommitted, and every pass flagged the
same inputs in every cell.

### What explains the matrix

The question the study was built to answer is whether the domain a system
works in changes how well the detector works. Across the nine cells it
barely does. Take the share of changed inputs each cell caught, nine
numbers, and ask how much of their spread is accounted for by which row a
cell is in and how much by which column: the row, the output format,
accounts for 88 percent, the column, the domain, for 3 percent, and 9
percent is left over. Counting only whether a cell reported anything at all,
the split is 70 percent to 10. The summary row caught 79 to 88 percent in
every domain; the JSON row caught 48 percent in one domain and nothing in
two; the agent row caught nothing anywhere. Nine numbers, five of them
zero, carry no uncertainty statement; the split describes this matrix and
estimates nothing.

So the registered question has its answer at its width. On the summary
format, detection transferred across all three domains; three systems out
of three is too few to say how often that would hold on a new system, and
puts the per-system success rate somewhere above 0.29, the lower end of a 95
percent interval. On the other two formats the question is unresolved at six samples
per cloud: not answered no, because the silent cells were diagnosed and in
every one the detector saw the change and could not certify it at the
budget, as the paragraphs on those rows show. At twenty samples per cloud
the one JSON cell recorded again detected fully, in one domain, and the
agent cell recorded again stayed silent, as the agent row's paragraphs
measure; the other two JSON cells remain unmeasured.

The second finding is what that pattern says about the method, and it was
not a hypothesis before the matrix was read, so it is labelled post hoc here
and wherever it recurs. How much certifiable information about a change one
sample carries is governed by the output format, through how varied the
wording is, and by the number of samples per cloud, and almost not at all by
the domain. The share of samples in a cell that are distinct after
normalisation is 35 to 46 percent on JSON, 49 to 62 on prose and 71 to 86 on
the agent format, and the two silent rows sit at the two ends of that range.
What the ends share is that the second baseline run's scores crowd the few
values a six-sample statistic can take: on JSON because the few distinct
answers let a baseline run land wholly on one answer and then wholly on
another, on the agent format because almost every answer is distinct and the
baseline moves on nearly every input. The confirmatory arm of that finding was the twenty-sample row, with its
prediction written down before it ran, and it held: the summary row's false
alarms fell under the budget, and the one JSON cell recorded again at twenty
samples went from reporting nothing to catching every touched input. Both
are reported below, under the twenty-sample rows.

### What has run

Nine systems: the summary, JSON extraction and agent formats, each in the
three domains. One fault class: a stale knowledge base, injected as the four
tools that read from it serving older rows of the right record. One model
behind every system, an 8-billion-parameter model served locally and pinned
by the digest of its weights. Forty inputs per system, six samples per
cloud, three runs, a false-discovery budget of 0.10. Nine cells of 240
triples each, a triple being the three calls for one input and one sample,
one per run; 6,480 model calls kept, of 6,489 made: three triples in the
banking agent cell failed on all three calls at the first attempt and were
recorded again when the cell resumed. Seventeen of the calls kept returned
an error from the serving process instead of an output, every one of them in
the agent row, where a call is a multi-step run with tools whose typical
duration (the median) was 15 to 63 seconds against 4 for a summary. The
comparison for an input with an errored call runs on the five or four
samples that came back. No other cell lost a call. Five of the nine cells
put thirty or more inputs into one output shape, the number at which section
3 said a shape gets a threshold of its own, so in those five that shape was
calibrated on its own decoys and the remaining inputs were pooled; in the
other four, every input shared one threshold.

Whether the fault actually fired on each input, recorded by the code that
injects it as each call was made, is the ground truth throughout, with one
gap found while the first version of this section was written: in the two
cells that were paused and resumed before the fix, a bug in how the resumed
session reopened its label file erased the labels of the inputs recorded
before the pause, 20 of 40 in banking extraction and 5 of 40 in banking
summary. Those inputs are label-unknown and cannot be relabelled, because
the label is a difference between two tool results and the recording keeps
outputs, not tool arguments. Every count below for those two cells is over
the labelled inputs, and says so. The banking extraction cell was recorded again at twenty samples per cloud
with every input labelled, and that recording supersedes this one; the
six-sample row stays in the table as it stands, label gap included, because
the six-sample matrix is read as a whole.
The seven other cells carry complete labels, the two agent cells that were
paused and resumed among them, because the fix landed before any agent cell
was recorded.

Four cells were then recorded again at twenty samples per cloud, as a
separate configuration with its own hashes: the three summary cells and
banking extraction, 800 triples and 2,400 calls each, 9,600 calls in all,
none of which errored, every input labelled. These are independent
recordings with their own draws, so the fault touched different inputs in
them, 19, 15 and 22 in the summary cells against 17, 14 and 21 at six
samples, and 21 of 40 in banking extraction. They are reported beside the
six-sample cells, as rows, and never pooled with them. A fifth
twenty-sample cell, the banking agent, followed on 8 November; the agent
paragraphs below read it, and its 19 errored calls of 2,400 are noted in
Appendix F.

Two things to hold in mind while reading the numbers. Six samples per cloud
is below the twenty that section 3 calls the working minimum; the line above
the table says how that came about. Six matters less for this fault than the
power figures of section 3 suggest, and more for the threshold. The fault is
close to all-or-nothing per input: of the 188 inputs it touched across the
nine cells, 168 fired on five or six of their six samples and 165 on all
six, so a touched input moves its whole cloud rather than part of it, which
is not the gradual shift those power figures were measured on. The agent
format is the exception in degree, 67 of its 77 touched inputs against 101
of 111 in the other six cells, because an agent decides on each run which
tools to call, and the stale read happens only on the runs that make it.
What six samples cost instead is resolution. The share-of-answers statistic
can take only seven distinct values at six samples, the decoy scores, those
of the second baseline run against the first, land on the same seven, and
the threshold is set from where the decoys stop. The paragraphs on the JSON
cells show exactly what that costs. And the false-discovery rates below are
only computable because the test harness records which inputs the fault
touched. No production user ever has that number. In production, the budget
is the promise and the realised rate is unknowable, which is why a
validation like this one is the only place the promise can be checked.

### The matrix at six samples

**These nine cells were recorded at six samples per cloud, below the twenty
that section 3 names as the working minimum. The choice was made for the
nights available and without a recorded decision, and it was noticed only
when this section was first drafted. It is disclosed here rather than
corrected quietly; the twenty-sample row that measures what it cost was
recorded afterwards, and its result is reported below against the
prediction written down before it ran.**

| | banking | logistics | hospitality |
|---|---|---|---|
| **summary** (prose) | 15 of 17 changed inputs caught, 5 inputs unlabelled; 19 flagged, 1 false, 3 of unknown label | 11 of 14; 11 flagged, 0 false | 18 of 21; 21 flagged, 3 false |
| **extraction** (JSON) | 0 of 11, 20 inputs unlabelled; nothing flagged; superseded at twenty samples, below | 11 of 23; 11 flagged, 0 false | 0 of 25; nothing flagged |
| **agent** (decision line) | 0 of 26; nothing flagged | 0 of 25; nothing flagged | 0 of 26; nothing flagged |

Each cell reads: inputs the fault actually touched and how many of them were
flagged; then how many inputs were flagged in all and how many of those the
fault had not touched. A cell where nothing was flagged is one where no check
found a threshold it could justify at the budget.

Base rates, as realised. Section 7 promised the rate at which inputs change
would be controlled across domain cells by design; the design control is
construction — identical pack structure, the same fault configuration,
forty inputs per cell — and the realised touch rates are these: on prose
the fault touched 17 of 35 labelled inputs, 14 of 40 and 21 of 40; on JSON
11 of 20 labelled, 23 of 40 and 25 of 40; on the agent format 26, 25 and 26
of 40. The contrasts this section reads are not base-rate artifacts: silent
hospitality JSON (25 of 40 touched) sits beside detecting logistics JSON
(23 of 40), and the agent row is silent at the highest, most uniform rates
in the matrix.

Read by column, no domain is consistently easy or hard: logistics is the one
domain where JSON worked, and banking and hospitality each detect at the top
of the prose row and nowhere else. The rest of this section takes the format
effect apart row by row; it is the post-hoc finding of the opening, and is
read as such. Counted by system, which section 7 made the unit of evidence, the detector reported changed inputs on four of the nine
systems and nothing on five. Four of nine puts the per-system success rate somewhere between 0.14 and
0.79, the range that would contain the true rate in 95 of 100 repeats of a
study this size, computed directly from the binomial distribution because
with nine systems the usual approximation is unreliable. That bounds nothing
useful,
and the row structure says why: the four are the three prose systems and one
JSON system, so a per-format reading is the most this matrix supports.

### On prose, detection transferred across all three domains

On the summary format the detector caught 88 percent of the inputs the fault
touched in banking (15 of 17), 79 percent in logistics (11 of 14) and 86
percent in hospitality (18 of 21). Pooled, 44 of 52, with a 95 percent interval
from 72 to 92 percent. No deployed threshold was fitted to any of these
three domains — every cut comes from each system's own second baseline
run — but the development material that chose the checks and fixed the
clustering cut spans the same three subject vocabularies plus a fourth
(Appendix C). What was never seen in development is each system, its pack
and its distribution; the transfer the matrix tests is across systems whose
domain changes with them.
The width of the claim is set by the unit of evidence, which is the system:
three systems succeeded, and three successes out of three say only that
the per-system success rate is above 0.29, the lower end of the same kind of
range, so the row says that transfer across these three domains happened and cannot yet say
how often it happens. Within that width, for one fault class, one model and
one output format, the paper's title question has the answer yes. What
moves across domains is the method and its development-fitted instruments;
no fitted threshold moves, because each system's decoys set their own —
transfer here means the self-calibrating procedure keeps its promise on
systems it never saw.

### On JSON, the failure is shaped by format, not domain

The same three domains that detect at 79 to 88 percent on prose split three
ways on JSON. Logistics worked: 11 of 23 touched inputs caught, 11 flagged,
none false. Banking flagged nothing, with 11 touched among the 20 inputs that
kept a label, which is close enough to the ten-input floor of section 3 that a
sizing miss cannot be ruled out, and with 20 inputs whose label is unknown.
Hospitality is the sharp case: 25 of 40 inputs were touched by the fault, well
above the floor, every input labelled, and nothing was flagged.

The diagnosis has run, it is written to a file beside each cell's recording
(Appendix F), and it is not blindness. In hospitality, 18 of the 25 touched
inputs score exactly 1.0 on the share-of-answers check, the highest value the
statistic can take, and none of the 15 untouched inputs does. One decoy, the
baseline against itself, also scores 1.0; it is there in the sorted decoy
array, not inferred. The best cut the estimator could make therefore had 18
inputs above it and that one decoy, an estimate of 0.111 against the 0.100
budget. In banking, 9 of the 11 labelled touched inputs sit at or above the
best cut of 0.667, and none of the 9 labelled untouched inputs does. Two
decoys sit there too, the other 8 inputs above the cut are the ones whose
label was lost, and the estimate was 0.176. What failed in both cells is resolution. With six
samples per cloud the statistic takes seven values, the decoys pile onto a few
of them, and a single decoy on the top value puts the floor out of reach.
Logistics worked on the same format because no decoy reached the cut: eleven
inputs flagged at a budget of 0.10 leaves no room for a decoy at or above it,
by the arithmetic of section 3. So the format-shaped failure is a resolution
failure: the
change was seen and could not be reported, which is the same shape as the
first end-to-end run in section 3, arrived at from the other side. The fix is
finer statistics, which means more samples per cloud, and it was tested:
recorded again at twenty samples per cloud with every input labelled, the
banking cell that had reported nothing caught 21 of 21 touched inputs and
flagged nothing else. The twenty-sample rows below report it in full.
Whether the other two JSON cells would do the same at twenty is not
measured.

### On the agent format, nothing was flagged in any domain

Three cells, 26, 25 and 26 of 40 inputs touched by the fault, every input
labelled, and every check silent in all three: no check found a threshold it
could justify at the budget. That completes the pattern the JSON row began:
five of the six cells that do not produce prose reported nothing.

Whether a silent cell is blind or merely under-resolved was decided by a
rule written down before the agent diagnosis ran, so that the reading could
not be chosen after the fact. A cell that reports nothing is read in a fixed
order. It is blind if on every check the touched inputs score no higher on
average than the second baseline run's scores, which more data at the same
sample count cannot fix. It is resolution-limited if on some check they do
score higher on average but the lowest false-alarm estimate any cut can
achieve is still above the budget: the change is seen, and the
baseline-against-baseline scores cannot certify a set of ten at this sample
count. It is a defect if that estimate is at or under the budget and nothing
was reported anyway. The spread of the second baseline run's scores is
reported next to the verdict and does not change it. The order matters
because once "the estimator could not certify it" is an available reading,
every silence can be called resolution afterwards. The blindness rule is
deliberately lenient the other way — one check with any positive average
separation escapes it, with no margin for noise — so "not blind" is a weak
certificate: hospitality escapes by 0.13 on one check. The order was frozen
so that "resolution-limited" could not be reached for free; the leniency of
the blindness exit is its price, and it is stated rather than smoothed.

Under that rule all three agent cells are resolution-limited, and none is
blind. In banking, the share-of-answers and new-answers checks place 4
touched inputs above every decoy, at the top value the statistic can take,
for a best estimate of 0.25 against the 0.10 budget. In logistics the same
two checks place 4 touched inputs above every decoy, again 0.25, and there
the contradiction check also places four touched inputs above every decoy.
In hospitality no touched input stands clear of every decoy: the
share-of-answers check puts 5 inputs on the top value, 3 of them touched and
2 not, above 1 decoy, an estimate of 0.4, and the cell escapes the blind
reading only because its touched inputs score higher on average than the
decoys do, by 0.13 on that check. Where these cells differ from the JSON
pair is the width of the decoys. In the JSON cells 17 and 18 inputs stood
above one or two decoys, in banking 17 with 9 of them known to be touched
and the other 8 among the inputs whose label was lost. Here the decoys, the second
baseline run scored against the first, span 0 to 0.83 in banking and
logistics, leaving only the top value clear, and the full 0 to 1 in
hospitality, leaving nothing clear. So four touched inputs in banking and
four in logistics stand above every decoy, none does in hospitality, and the
floor needs ten. The system's own variation covers the fault's effect on
most inputs, and the rule still reads resolution rather than blindness
because blindness requires that no check orders the touched inputs above the
decoys even on average, and in every cell at least one does. The three
diagnosis files are named in Appendix F.

#### Why the decoys are that wide: two readings that need no judging model

The agent format is far more varied in its wording. After normalisation, 83,
71 and 86 percent of the samples that entered clustering in the three agent
cells are distinct strings (785 of 944, 674 of 956 and 824 of 958), against
35 to 62 percent in the six other cells; within a single cloud of six
samples, between three quarters and nine tenths are distinct. The
share-of-answers check and the new-answers check, which scores how much of
the candidate's output falls on answers the baseline never gave, both read a
partition of the samples into answers, and the judging model is what decides
that two differently worded samples are the same answer. Run with exact matching instead, so that only
identical strings count as the same answer, both checks put the second
baseline run at the greatest possible distance from the first on 22, 17 and
25 of the 40 inputs: without paraphrase merging the two baseline runs already
share no answer on about half the inputs, and a threshold has nothing left to
separate. So whatever resolution the shipped detector has in the agent cells
comes from the judging model's merging, and the diagnosis above shows how
little that merging restored: four separated inputs per cell at best. (The
distinct-string denominators run above the 720 calls of a cell because
every input is clustered twice, once for baseline against candidate and
once for baseline against second baseline, so the baseline arm's samples
count in both and a cell's ceiling is 960 less its errored calls.)

The decision itself moves about as much on its own as the fault moves it. An
agent cell's output is meant to be a decision, approve, decline or escalate,
with a rationale; section 6 said the format obeys that instruction loosely,
and here the decision is read as the first of the three words anywhere in the
text, with a sample that has none counted as a fourth answer, which was 12 to
16 percent of samples in banking, 20 to 22 in logistics and 3 to 6 in
hospitality. Read that way the decision needs no judging model, so it can be
scored exactly, with the same distance the share-of-answers check uses, the
share of a mix that would have to move for two mixes to match: per input, how
far the candidate's mix of decisions sits from the baseline's, and how far
the second baseline run sits from the first. In all three cells the
typical distance between the two baseline runs is one decision in six, a
median of 0.17. The typical effect of the fault on a touched input is one
decision in six in banking and logistics and one and a half in hospitality,
medians of 0.17, 0.17 and 0.25, and the widest distance between the two
baseline runs (0.83, 0.67 and 0.67) is as wide as the widest effect of the
fault (0.80, 0.67 and 0.83). The majority decision changed between the two
baseline runs on 7, 7 and 8 of 40 inputs. Between baseline and candidate it
changed on 3 of 26, 11 of 25 and 9 of 26 touched inputs, and on 2 of 14, 5 of
15 and 1 of 14 untouched ones. In banking, the stale knowledge base changed
the system's decision less often than the system changed its own mind between
two identical runs.

For a user of an agent, the decision is the output that matters. In banking
the fault changed it less often than the system changed its own mind
between two identical runs (3 of 26 touched against 7 of 40); in logistics
and hospitality it changed it more often (11 of 25 and 9 of 26, against 7
and 8 of 40), yet never so often that ten inputs could clear decoys this
wide. A check over the wording
cannot be expected to report at a 10 percent budget what the decision itself
does not show, unless the rationale changed where the decision did not. The
judging-model checks separated four inputs in banking, four in logistics and
none in hospitality; whether those are inputs whose decision held is not
something the stored diagnosis can say, because it keeps scores and not
which input each score belongs to. Before the diagnosis ran, the expectation written down from these
two readings was that the decoys would be as wide as the touched inputs, and
that is what it found for most inputs.

#### Recorded again at twenty samples: the decisive point

At twenty samples per cloud the
statistic takes 21 values rather than 7, and the banking cell was recorded
again at that size to ask. The finer grid did improve the estimate: the
best cut of the share-of-answers check moved from 0.25 to 0.22, nine
inputs above it and one decoy. It did not buy separation: the decoys' top
score rose from 0.83 to 0.85 while the highest touched input sits at 0.95,
and the touched inputs standing above every decoy fell from four to one.
Nothing was flagged: 0 of 40 inputs, the fault touching 25. The decision
itself agrees: the fault changed the majority decision on 1 of the 25
touched inputs, while the two identical baseline runs changed it on 4 of
40 between themselves. Per the sentence written down before the run, that
is a statement about how much information one agent output carries about
this fault, and not about the sample count.

The agent row is also where the recording was least clean. Besides the
seventeen errored calls, the model reached its step limit on 79, 157 and 282
of the 720 calls in the three cells and returned whatever it had at that
point, and ten calls returned an empty output. These are properties of
running a tool-using agent on an 8-billion-parameter model; section 6
described the format's behaviour on the first live run and said it was kept
as it is.

### The false-alarm budget, on the evidence so far

One summary cell ran over the budget and one cannot be placed. In
hospitality, where every input is labelled, 3 of 21 flagged inputs had not
changed, a realised rate of 0.14. In logistics, none of 11. In banking, of 19
flagged inputs 15 had changed, 1 had not, and 3 are among the five whose
label was lost, so the cell's realised rate is somewhere between 1 in 19 and
4 in 19, from 0.05 to 0.21, and the data cannot say where. Pooled across the
row the same bracket runs from 4 in 51 to 7 in 51, 0.08 to 0.14, and the
0.10 budget sits inside it; the 95 percent intervals on the two ends run
from 0.03 to 0.19 and from 0.07 to 0.26. At eleven to twenty-one flags per cell, a
realised rate in that bracket is not yet distinguishable from an honest 0.10
with ordinary variation around it, and it is not yet distinguishable from a
miscalibration either. The one extraction cell that flagged anything flagged
no false alarms, on 11 flags, and the agent row, flagging nothing, says
nothing about the budget either way.

The same resolution problem that silenced two JSON cells is the likely driver
here, from the other direction: with decoys on seven values, the cut the
estimator settles on can sit a whole value too low as easily as a whole value
too high. So the following was written down before the run that tests it, and that
run is also the confirmatory arm of the post-hoc finding in the opening: if
what six samples cost was resolution, twenty should return it. The summary
row will be re-recorded at twenty samples per cloud, as a separate
configuration beside this one. The prediction: recall moves modestly, since
the fault is near-binary and was mostly seen already, and the realised
false-alarm rates move towards the budget, because what twenty samples buy is
decoy resolution rather than detection. If that row's recall leaves the
interval of the six-sample row, the whole matrix is re-recorded at twenty. If
it does not, the six-sample matrix stands as the transfer result and twenty
samples are reserved for the measurements that need them. The next
subsection reports what happened.

### The twenty-sample rows, against the prediction

| cell at twenty samples | touched inputs caught | flagged, of which false |
|---|---|---|
| banking summary | 16 of 19 | 16, 0 |
| logistics summary | 14 of 15 | 15, 1 |
| hospitality summary | 21 of 22 | 23, 2 |
| banking extraction | 21 of 21 | 21, 0 |
| banking agent | 0 of 25 | 0, 0 |

Every input in these five cells is labelled; no call errored in the first
four, while 19 of the agent cell's 2,400 calls did and are in no cloud. The
agent row sits in the table for completeness: it was recorded on 8
November, after and outside the prediction above, and the agent paragraphs
earlier in this section read it. Pooled over
the summary row, 51 of 56 touched inputs were caught, 91 percent, with a 95
percent interval from 81 to 96. The six-sample row's figure was 85 percent
with an interval from 72 to 92, and 91 lies inside it, so by the rule
written down above the six-sample matrix stands as the transfer result and
no re-recording was triggered. The realised false-alarm rate across the row
is 3 of 54 flags, 0.056, under the 0.10 budget, with an interval from 0.02
to 0.15; at six samples it was a bracket from 0.08 to 0.14 that straddled
the budget. Cell by cell, none of 16 flags, 1 of 15 and 2 of 23, against a
bracket of 0.05 to 0.21, none of 11 and 3 of 21.

Both halves of the prediction held, the second at interval width: 0.056
against the six-sample bracket of 0.08 to 0.14 moves in the predicted
direction, and the intervals overlap too much to call it more than
direction. Recall moved modestly, up six points from 85 to 91 percent,
because the fault is close to all-or-nothing per input and was mostly seen
already: 73 of the 77 touched inputs in these four cells fired on all twenty
of their samples. The false alarms moved to the budget's side, because what
twenty samples bought was resolution: the share-of-answers statistic takes
21 values instead of 7, and the cut the estimator settles on no longer sits
a whole value too low as easily as too high. The banking extraction cell is
the sharper demonstration. At six samples it reported nothing: 17 inputs stood above the best cut the
estimator could make, 9 of them known to be touched and 8 with lost labels,
but two decoys stood there too, for an estimate of 0.176 against the 0.10
budget; at twenty it caught every one of its 21 touched inputs and flagged
nothing else. That is the
confirmatory arm of the post-hoc finding in the opening (the extraction
re-record was commissioned beside the summary row rather than written into
the prediction, so it is read as demonstration, not tested forecast), and
it confirms it for one format in one domain: the silence was the price of six samples, and
twenty paid it. It did not extend to the agent format: the agent cell
recorded at twenty samples stayed silent, and the agent paragraphs above
measure why — there the binding constraint was never the fineness of the
grid.

The twenty-sample cells are separate recordings with their own draws, so
the fault touched different inputs in them, and the two sets of numbers are
compared as rows, never input by input.

### Which checks carried the result, and why that is not a contradiction

Of everything flagged across the nine six-sample cells, all of it in the
three summary cells and one extraction cell, the share-of-answers check
flagged 57 inputs and the new-answers check 61, with most inputs flagged by
both. The contradiction check flagged 10, all in one cell, and the
information-direction check flagged none. In the four twenty-sample cells
the same two checks carried it again, 75 and 63 flags, and the contradiction
check flagged 21 across two summary cells. The embedding check was switched
off, as it is in the shipped configuration without an embedding model. The
structural rules of section 5 did not run in these cells at all: the cell
analyses score the six checks above, and the rules' evidence remains the
synthetic sweep and the first live run of section 5. Their absence here is
an omission of scope, not a silent zero.

A reader of section 4 will notice that the judging-model checks carried the
load there and the two checks that read the mix of answers carried it here. The two measurements
answer different questions on different material. Section 4 asks which kinds
of change a judging model can see in a single pair of texts, one fact changed
and nothing else. This section asks which statistic separated two clouds of
samples when a stale fact changed which answer the system gave. A fault that
moves the system from one answer to another shows up directly in the mix of
answers, which is what the clustering checks read, and the judging model is
still doing the work underneath them: it is the predicate that decides which
samples count as the same answer. One plausible reason the contradiction
check scored lower on its own, not measured here, is that its per-input score
is an average over paired samples, which dilutes a change present in some of
them. The information-direction check flagging nothing is expected: a stale
fact substitutes one value for another and neither adds nor removes content,
which is the same reading the first end-to-end run gave.

### A negative control across time

One more recording belongs with these results because it is a measurement,
not a design. The use the introduction opens on, a model changed under you,
compares today's run with a baseline recorded weeks earlier, so the
no-change case has to be shown first: a stored baseline of an unchanged
system must not make the detector invent drift. The control ran in the
banking summary configuration, the one this section shows detecting at six
samples (15 of 17 touched inputs caught), so a zero from it is a zero from
an instrument demonstrated able to fire; at six samples the JSON and agent
configurations could not certify a real fault, and a zero from them would
have said nothing. A locally served model whose weights provably did not
change — the serving digest is checked against the first recording's, and
the run aborts on a mismatch — was recorded twice, 33.6 days apart, over
the same forty banking inputs at six samples per cloud, and scored three
ways at the 10 percent budget: the old pair as the null for the new run,
the new pair as the null for the old run, and the three same-day arms
against each other as the harness check. All three comparisons flagged
zero of forty inputs. The selection arithmetic cannot certify fewer than
ten findings at this budget, so a zero says only that fewer than ten inputs
cleared the bar — consistent with no drift and with drift that does not
separate; the measured claim is the narrow one: a month of
wall-clock time on unchanged weights did not manufacture a reportable
change in either direction, which is the case a stored, weeks-old baseline
has to pass before it can serve as the reference. The report file under
`results/drift` carries the run identifier and configuration hash.
Detection of an actual hosted-model change remains unmeasured: the digest
check turns the day the weights move into a positive observation rather
than this control.

### What is missing

- The structural rules of section 5 on the nine cells; nothing in this
  section exercises them.
- The logistics and hospitality JSON cells at twenty samples, which would say
  whether banking's full recovery belongs to the row or to the cell.
- Leave-one-system-out and leave-one-fault-out numbers. With one fault class
  recorded, leave-one-fault-out is undefined, and leave-one-system-out across
  three systems per row gives the interval above and no more.
- Stepping each fault's severity up until detection starts, per fault class,
  on real systems. The only such sweep so far is on the synthetic system
  (section 5), and the fault used here cannot drive one at any sample count,
  because it is close to all-or-nothing per input; it needs a fault with a
  severity setting, and at least twenty samples per cloud.
- The sealed holdout of real regressions, not yet collected.
- Any second model. Every cell here was driven by one model, so this section
  describes that model, as section 4 described one judging model. The same
  gap means the motivating case of section 1, a model swap, is untested
  here: every recorded fault changes what the system knows, not which model
  writes, and a swap's reword-everything regime is exactly where the decoys
  face their hardest test.

Every six-sample number above traces to the nine per-cell result files,
which carry analysis runs `20261110T030004Z` and `20261110T030005Z` at code
revision `05eebae` with nothing uncommitted, the fourth analysis of the
same recordings; all four passes, from the night pass of 15 October through
the tied-score correction, flagged the same inputs in every cell. The
October twenty-sample numbers trace to their four files, runs
`20261016T195710Z`, `20261016T195711Z` and `20261016T200035Z` at revision
`1d50fee`, and the twenty-sample agent cell to its file, run
`20261108T051631Z` at `d6d6462`; those passes each recorded a working tree
that held the night's own result files uncommitted, and the code under the
source, script and test directories is identical between each revision and
the commit that holds the files. All of them trace to the configuration
hashes listed in Appendix F. The per-cell files are the record;
the matrix file beside them is a view of whichever configuration was
analysed last. The decision-level numbers trace to the four files Appendix
F names beside the agent cells.

---

## 9. Honest limits

Each limit below is a measurement or an arithmetic fact, with its number. The
first four are the ones a reader must know before running the tool at all.

1. **The tool cannot report fewer than ten changed inputs at its default
   setting, so a single broken behaviour comes back as an empty report.** The
   false-alarm estimate adds one imaginary false alarm before dividing, so
   nothing clears a 10 percent budget until ten inputs are flagged. An empty
   report means fewer than ten inputs cleared every baseline-against-baseline
   score at the budget — consistent with no change and with many changed
   inputs none of which separated — and the report names the check that came
   closest. Your input set must be large enough that at least
   ten of its inputs genuinely change, and separate, when the system does.

2. **Twenty samples from each run is the real minimum, which is sixty model
   calls for every input you test.** At ten samples the tool caught 17.5
   percent of moderate changes; at twenty, 71 percent; at forty, 98.5 percent
   (the corrected estimator's re-measurement). Cut the
   number of inputs before cutting samples per cloud.

3. **The figures describe our instruments, not the technique.** Most checks
   depend on one judging model. A second model of the same kind reproduced
   the direction of every finding and none of the magnitudes, with gaps of up
   to 47 points on individual kinds of change. Anyone reusing this should
   re-measure with their own judge.

4. **Nothing here has run against a production system.** Every figure comes
   from a synthetic system whose correct answers we control, from hand-built
   text pairs, from the development system (the video-game retrieval
   assistant) on which the first run fell under the
   ten-input floor, or from the nine bench systems of section 6, whose
   knowledge we wrote and which one locally served model drove. This is
   research in progress, not a tool with a track record.

5. **Small shifts are invisible, and we can say roughly how small.** A system
   that still produces the same set of answers but shifts how often it picks
   each by about 30 percent was not detected at any sample count. Below about
   a 50 percent shift, the share-of-answers check has nothing to say.

6. **A short hedge inside a long output is near-invisible to every meaning
   check.** A twelve-word hedge inside a 150-word output was caught only by a
   rule about length, incidentally.

7. **Corrupted characters are invisible to every meaning check.** A judging
   model correctly reads a corrupted output as meaning what the clean one
   means. Only the structural rules see this class of fault, and they are the
   only cover for it.

8. **Duplicate inputs are removed only when the wording matches.** Two
   phrasings of the same question count as two inputs. The false-alarm
   guarantee is computed by counting inputs, so undetected duplicates make the
   evidence look more independent than it is and the guarantee slightly
   optimistic.

9. **One threshold was set by judgement rather than measurement**: the one
   deciding whether the embedding check is trustworthy for a given pair of
   systems. It is marked as a guess in the code. Too loose, and it admits a
   check known to perform below chance; too tight, and it contributes nothing.

10. **The tool cannot tell a regression from an improvement.** Swapping
    baseline and candidate leaves the share-of-answers and spread checks
    unchanged, and flips the new-answers and information-direction checks
    into their mirror readings — more new answers, more new information —
    which name the direction of a difference, never the direction of
    quality. Deciding which
    way a change went is a human's job, and the tool only shortlists.

11. **Transfer across judging models degrades measurably, and the study is
    not designed to answer it.** The question we ask is whether detection
    survives a change of subject domain. We know already that it does not
    fully survive a change of judge.

12. **One output format resists per-shape thresholds.** The decision-line
    format in our test systems varies 36-fold in length where summaries vary
    3-fold. A threshold set per output shape has little to hold on to there,
    and the format obeys its own instruction on 4 of 12 attempts.

13. **Recall on prompt regressions, when they run, will be a lower bound.**
    The harness defines six prompt edits; none has yet driven a recorded
    cell (section 8's one fault is the stale knowledge base). For five of
    the six, an input counts as affected whenever the edited
    prompt was sent and the model answered, whether or not the edit changed
    the answer. Inputs the model answered unchanged are scored as misses.
    Wrong-row retrieval faults draw their rows from the same domain; a
    retriever returning rows from an unrelated corpus is not modelled.

14. **The rule-pruning mechanism has not yet been exercised by a realistic
    system.** The synthetic system produced no coincidental rule for the decoy
    arm to prune. And a tightly induced rule can be tipped by an ordinary draw
    of the baseline: one shifted draw produced a 1 percent false-alarm rate
    on a candidate where nothing had changed. That is one draw, not a measured
    rate.

15. **One per-shape threshold has never been compared against another.** The
    per-shape machinery needs thirty inputs per output shape before it fits a
    separate threshold. Five cells of the nine-cell matrix had thirty or more
    in one shape and fitted it its own threshold, with the remainder pooled;
    no run has had two shapes of thirty, so the machinery is tested and has
    never been stressed.

16. **Everything is English and generated from templates.** Nothing here
    speaks to other languages, or to free text that no template produced.

---

## 10. Two ideas that may be useful elsewhere

Both are mechanisms, built and tested on synthetic systems, and neither is a
measured result on a real one.

**The second baseline run does a second job.** It was introduced to set the
false-alarm threshold. It also prunes inferred rules, at no extra cost,
because the samples already exist. A rule that holds on one run of a system
and breaks on a second run of the same system was never a rule, and
discarding it needs no judgement, no schema and no person. Anyone inferring
anything from a stochastic system's output could use a second draw this way.

**One number, read at both ends, names two faults.** Asking a judging model
how much the old output implies the new one, and how much the new implies the
old, and subtracting, gives a number whose sign carries information. Strongly
positive means the new output says less than the old; strongly negative means
it says more. The first implementation took the absolute value and threw away
the only part that identified which fault had occurred. The general point is
that a symmetric distance between two outputs is the wrong summary whenever
the direction of a change matters, and in regression detection it usually
does.

A third is less an idea than a posture. The method cannot report fewer than
ten changed inputs, and we have come to regard that as a feature. A tool that
can be made to find something by lowering its bar will be made to, and a
threshold of infinity, which is what the tool reports when no cut qualifies,
is a more useful answer than a finding it cannot stand behind.

---

## 11. Extensions, in one sentence each

Each of these is constructed or derived rather than measured, and is stated
in that register; where one has a measured piece, section 8 reports it.

The same statistic pointed at time rather than at a candidate detects whether
a hosted model has changed under you: record a baseline now, record it again
later, and score each period's run against the other period's own
baseline-versus-baseline spread. Its negative control has run and is
reported at the end of section 8, zero of forty flagged three ways across a
33.6-day gap on unchanged weights, so what stays an extension is only the
positive case: a weight change caught live, which the digest check converts
into its own observation the day it happens.

A hosted model as a system under test is one adapter behind the existing
boundary, and it was deferred on cost rather than on principle; the one real
constraint is that the two baseline runs must be the same system, which a
provider that changes a model mid-run would violate, and the recorder keeps
the three calls for one input close in time to bound that exposure.

The judging model is the dominant cost of the detector, and the cost line now
counts every clustering it is asked for, which is the evidence for or against
distilling it into something cheaper; the nine-cell matrix put detection at
23 to 93 seconds per cell against hours of recording, so that cost does not
yet bind and distillation stays deferred. Fine-tuning anything before that
point was considered and cut.

---

## 12. Reproducibility

Every detector result in this paper traces to a run identifier and a
configuration hash, written into the results file that holds it; the
diagnosis files of Appendix F carry the recording's hash in their name and
the judging model's revision inside, and the decision files the hash in
their name alone, having used no model. The hash covers the
instrument revisions, the sample count, the budget, the fault, the seed policy
and a fingerprint of the inputs. A figure computed from other results names
the runs it was computed from; the blind-spot map prints its three source runs
in its footer.

**Instruments.** The judging model and the embedding models are pinned to the
Hugging Face revisions below, resolved at load time and recorded from the run
rather than copied from a model card. Changing any of them invalidates every
earlier number rather than silently changing it.

| role | model | revision |
|---|---|---|
| judging model, primary | MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli | 6f5cf0a2 |
| judging model, replication | FacebookAI/roberta-large-mnli | 2a8f12d2 |
| embedding, small | sentence-transformers/all-MiniLM-L6-v2 | 1110a243 |
| embedding, base | BAAI/bge-base-en-v1.5 | a5beb1e3 |
| embedding, base, prefixed | intfloat/e5-base-v2 | f52bf8ec |

Full revision hashes are in the repository's methods state file. The systems
under test are served locally through Ollama and pinned by the digest of the
served weights, which the runners read from the server's model listing;
several early runs recorded that digest as unresolved because they asked the
wrong endpoint, and are marked as pinned by name only.

One exception is stated here because it is a real limit on tracing. The
script that scored the probe pairs, the 896 hand-built text pairs of section
4, and produced the four result files behind
the blind-spot map predates the shared provenance capture. It records its
inputs and the model revisions, which is the right thing to pin, and not the
code revision that scored them. Those four files therefore trace to their pair
set and their weights, and not to the code. The script moves onto the shared
capture with the next probe re-run, so that the change in how its hashes are
computed coincides with a run nobody would compare to an old one.

**Code and data.** The code is under the Apache 2.0 licence. The
documentation, the measured results and the findings are under Creative
Commons Attribution 4.0, which asks for attribution when the numbers are
quoted. The test suite runs in seconds without any model download and
includes the checks that the repository's own self-description is current:
that every status row in its index names a file that exists, that the
worked example in its README is what the demo prints, and that the blind-spot
map reproduces the numbers the findings log records.

**To reproduce.** The probe suite, the blind-spot map and the synthetic
validation of the false-discovery guarantee run from the committed result
files or from a model-free demo. Recording the nine-system study needs a
machine with a graphics processor and a local model server; its analysis
reruns from the committed recordings with the judging model alone, and the
agent decision figures with no model at all. The repository documents what
travels with it and what does not, and the recorder resumes a run from its
checkpoint on any machine that can reach the model server.

---

## Sources

The incident evidence behind sections 1, 5 and 6 was assembled into a graded
dossier committed with the repository
(`.agents/bench-taxonomy-research.md`), which records, for every figure, its
primary source and an evidence grade. The entries below are the primary
sources for the figures this paper quotes; links were recorded at assembly
time, September to October 2026, and re-verified against the web on
2026-12-29, except where an entry says otherwise.

- The status-page counts (25 and 93 incidents, none a quality regression):
  the history feeds of the two providers' status pages, counted by command
  on 2026-09-24.
- The month-long degradation reaching about 16 percent of requests on one
  surface, the routing fault spanning 0.0004 to 16 percent across surfaces
  in the same week, its concentration onto about 30 percent of Claude Code
  users, and
  the serving-stack corruption with wrong-script output: Anthropic, "A
  postmortem of three recent issues", engineering blog, 2025-09-17.
- The sycophancy regression and its four-day rollback: OpenAI, "Sycophancy
  in GPT-4o: what happened and what we're doing about it" (2025-04-29) and
  "Expanding on what we missed with sycophancy" (2025-05-02). The originals
  returned an access error when the dossier was assembled, so the quotes
  were cross-checked through two independent secondary write-ups that
  agree; at re-verification both originals resolved.
- The city chatbot wrong for about five months: The Markup and THE CITY,
  "NYC's AI chatbot tells businesses to break the law", 2024-03-29.
- The airline chatbot and the tribunal, about fifteen months: Moffatt v.
  Air Canada, 2024 BCCRT 149, British Columbia Civil Resolution Tribunal,
  decided 2024-02-14.
- The 474 agents silently broken for about ten months by one tool rename:
  LibreChat issue 16242, with the count from the issue's own database
  query.
- Production prompt edits of one to three lines across fourteen commits: a
  flagship deployment's published system-prompt repository, commit history
  counted by command.
- Schema errors at about 10 percent cut to about 0.01 percent by a
  defensive parser: LinkedIn Engineering, "Musings on Building a
  Generative AI Product", April 2024.
- The controlled retrieval-corruption study (five hundred questions, 10
  percent corruption, no measurable downstream change): Muthyam, "A
  Systems-Level Analysis of Sensitivity, Robustness, and Stability in
  Retrieval-Augmented Generation", arXiv:2606.28337 (2026) — 56 runs over
  a 500-question subset and a 20,958-context corpus, matching the
  dossier's record on every detail.
- The knockoff correction: Barber and Candès, "Controlling the false
  discovery rate via knockoffs", Annals of Statistics 43(5), 2055-2085,
  2015; arXiv:1404.5609. Target-decoy competition in proteomics: Elias
  and Gygi, "Target-decoy search strategy for increased confidence in
  large-scale protein identifications by mass spectrometry", Nature
  Methods 4(3), 207-214, 2007.
- Daikon: Ernst, Cockrell, Griswold and Notkin, "Dynamically discovering
  likely program invariants to support program evolution", ICSE 1999 and
  IEEE Transactions on Software Engineering 27(2), 99-123, 2001.
- CheckList: Ribeiro, Wu, Guestrin and Singh, "Beyond Accuracy:
  Behavioral Testing of NLP Models with CheckList", ACL 2020;
  arXiv:2005.04118. Inspect: the evaluation framework of the UK AI
  Security Institute (the AI Safety Institute until February 2025;
  Inspect released May 2024). Giskard and Arize Phoenix: vendor
  documentation, checked directly per the survey note in the findings
  log.
- The bidirectional-entailment equivalence test of section 4's clustering:
  the semantic-entropy line of work (Kuhn, Gal and Farquhar, "Semantic
  Uncertainty: Linguistic Invariances for Uncertainty Estimation in
  Natural Language Generation", ICLR 2023, arXiv:2302.09664, and
  successors).
- Three citations named in section 2 were flagged at assembly as not
  recoverable from the project's own records, and were completed at
  re-verification (2026-12-29). The metamorphic catalogue is Cho, Ruberto
  and Terragni, "Metamorphic Testing of Large Language Models for Natural
  Language Processing", ICSME 2025, arXiv:2511.02108 — its 191 catalogued
  relations and roughly 560,000 executed tests both match the findings
  log's record exactly. The threshold-transfer paper is the HalluScan
  benchmark, arXiv:2605.02443 (2026), identified by matching the recorded
  claim (cross-domain thresholds fail under an order-of-magnitude spread
  in hallucination base rates); it merits a full-text check before
  submission, as the match was made on the abstract and reported figures.
  Clausius is github.com/beatakouchnir/clausius, matching the findings
  log's description (label-free, logprob-reading, local deployments
  only); at re-verification it had been archived unmaintained, final
  release 0.1.3, October 2026 — after the survey that recorded it.

---

## Appendix A. Two rules for the same numbers

A few figures in section 4 differ by one to four pairs from the same figures
as first recorded in the project's findings log. The published figures are not
wrong and have not been edited. The map and section 4 follow one rule for
every row, and that rule differs from the first recording in two ways.

First, when the first runs were scored, pairs with an added hedge were
labelled as rewordings, so each check's 5 percent threshold was set over 320
preserving pairs. Those pairs were later reclassified as a change of
register, which is what they are, and the map sets every threshold over the
256 pairs that remain. Second, the signed entailment check is read at both
ends with a budget of 2.5 percent per end, where the first recording quoted
the one-ended 5 percent rate.

Every cell that moved by at least one pair, as counts out of 64:

| quantity | as first recorded | on the map and in section 4 | which rule |
|---|---|---|---|
| contradiction, changed unit | 54 (84%) | 53 (83%) | first |
| contradiction, changed quantifier | 59 (92%) | 57 (89%) | first |
| contradiction, false alarms on reformatting | 12 (19%) | 9 (14%) | first |
| entailment asymmetry, deleted condition | 61 (95%) | 59 (92%) | second |
| second judge, contradiction, changed quantifier | 35 (55%) | 37 (58%) | first |
| second judge, contradiction, changed number | 54 (84%) | 56 (88%) | first |
| second judge, contradiction, changed date | 54 (84%) | 55 (86%) | first |
| second judge, false alarms on rewording | 8 (13%) | 9 (14%) | first |
| second judge, entailment asymmetry, deleted condition | 42 (66%) | 38 (59%) | both |
| smallest embedding model, swapped name | 38 (59%) | 36 (56%) | first |
| smallest embedding model, deleted condition | 21 (33%) | 20 (31%) | first |
| smallest embedding model, false alarms on rewording | 13 (20%) | 10 (16%) | first |
| mid-size embedding model, swapped name | 38 (59%) | 36 (56%) | first |
| mid-size embedding model, deleted condition | 22 (34%) | 18 (28%) | first |
| mid-size embedding model, false alarms on reordering | 11 (17%) | 10 (16%) | first |
| largest embedding model, false alarms on rewording | 11 (17%) | 9 (14%) | first |

Nothing else moved. No direction changed, no ordering between the two judging
models changed, and no conclusion drawn from them changed. The largest move is
four pairs. The ranking scores quoted in section 4 for the embedding models,
and the per-shape and per-subject-area stability figures, are the
first-recorded ones; none of these is on the map and none has been
recomputed under the new preserving set.

## Appendix B. The fault taxonomy

Fourteen classes, frozen in a dated document before any threshold in the
detector was tuned. Changes since the freeze are dated additions to a log at
the foot of that document; two have been made, one splitting a class in two
and one ratifying the exclusions below. The evidence grade is carried into
every result that uses the class.

| class | what changed | evidence |
|---|---|---|
| model swap or downgrade | the model behind the feature | production incidents |
| prompt regression | the instruction text, or old text resurrected by a code path | production incidents; edits measured at one to three lines |
| tool surface change | a tool renamed, removed or re-specified under the agent | production incidents |
| provider drift | the hosted model changed under a fixed name | production incidents |
| knowledge-base staleness or corruption | what a retrieval-backed system knows | production incidents |
| cache contamination | one request's state leaking into another's | production incidents |
| serving-stack corruption at fixed model identity | numerics, compilation or quantisation; wrong-script characters or raw escapes | production incidents, three with one symptom |
| sticky routing, in two variants | a subset of users pinned to a bad backend; or a system that legitimately varies by user, as the control | production incidents |
| persona, tone or sycophancy drift | how confident or agreeable the system sounds, with facts unchanged | production incidents |
| input-side truncation | long inputs cut before the model sees them | documented mechanism, no measured incident |
| retrieval degradation | the retriever returns the wrong rows | controlled study; 10 percent corruption produced no measurable change |
| output-side truncation | long answers cut mid-sentence | documented mechanism |
| refusal drift | the system refuses what it used to answer, or the reverse | documented, unquantified |
| prompt-template or token serialisation mismatch | the same text serialised differently into tokens | documented mechanism |

One class in the original design, a change to decoding parameters such as
temperature, was dropped before the freeze for having no documented
production instance. Three were considered and excluded as out of scope for a
black-box detector that knows nothing about the data or the requester:
retrieval permission drift, a destructive action by an agent, and a group of
practitioner-folklore failures with no graded source. The exclusions are
recorded as deferred, not rejected.

Every class is injected across the blast radii that occur in production,
which is a separate axis: a fault in a shared artifact hits everyone; a fault
on the request path hits a uniform share of requests, or a sticky share of
users well above the request rate — in the one measured incident, 0.8 to 16
percent of requests concentrated onto about 30 percent of the affected
surface's users (Claude Code).

Each class carries a severity ladder in the frozen document, anchored on a
measured production magnitude where one exists: prompt edits step one, two
and three lines, the measured size of real edits; tool-surface faults step
through shares of tool-requiring requests; retrieval corruption steps
through the levels of the controlled five-hundred-question study, whose
finding that 10 percent corruption produced no downstream change anchors
the bottom. The one fault section 8 records, the stale knowledge base, is
close to all-or-nothing per input, which is why the severity sweep is
listed among section 8's missing pieces.

## Appendix C. How the probe pairs are built and checked

The 896 pairs behind section 4 come from sixteen seed scenarios, four per
subject area (banking, logistics, hospitality and technical operations). Each
scenario is a small record of facts: a decision, a number with a unit, a date,
a name, a quantifier and a condition. Each is rendered in four output shapes,
a short answer of about thirty words, a JSON object, a multi-sentence summary
of about 150 words, and a numbered list of reasoning steps. Both halves of a
pair come from the same scenario and the same shape with one deliberate
difference.

The preserving differences are: a full paraphrase, two independent sentences
reordered, a phrase replaced by a synonym, and prose reformatted as a bulleted
list. The breaking differences are: a decision flipped, a negation inserted, a
number changed, a unit changed, a date changed, a name swapped, a quantifier
changed, and a condition deleted. The register differences are an added hedge
and an added assertion of confidence. Every combination of scenario, shape and
difference is one pair, which gives 64 pairs per kind of difference.

The four shapes were made to span a factor of about five in length, from 32
to 148 words at the median, by giving the summaries realistic filler that is
identical in both halves. The first design spanned only a factor of 1.7, which
is too narrow to separate "the check cannot see meaning" from "the check works
but the change was diluted in a long output".

The pairs have tests of their own that involve no check at all. They assert
that the two halves of every pair differ, that the intended difference is
present, and that nothing else is. On first assembly those tests found three
kinds of pair whose halves were identical: the synonym substitution had no
target phrase in the JSON rendering, the quantifier change had no quantifier
to change in the short answer, and the reformatting collapsed whitespace that
single-line prose did not have. Each would have produced a plausible finding
about a check that was in fact a finding about a broken pair. A new kind of
pair needs such a test before any number derived from it is read.

## Appendix D. A report, annotated

The report below is what the tool prints on the worked example that ships
with the code, a synthetic system of three hundred inputs of which thirty
really changed, twelve samples per cloud (the demo trades the working
minimum of twenty for a fast run; nothing in it is a measured claim),
budget 0.10. Each block is followed
by what it means.

```
a-prime report
  300 inputs compared, 12 samples per input from each of three runs: the old system, the old system again, and the new one.
  False-discovery budget q=0.1: of the inputs flagged, at most about 10% are expected to be false alarms. The second run of the old system sets every threshold.
```

The header states the three things the rest depends on: how many inputs, how
many samples per cloud, and the budget. A run id and configuration hash appear
above these lines when the caller supplies them; a report without them should
not be quoted. If any input had fewer usable samples on some arm because
calls failed, a line here says how many, because their thresholds rest on
fewer baseline scores.

```
29 of 300 inputs flagged.
```

The headline, and the least informative line in the report. When this reads
zero, two lines follow it: the floor of ten and the check that came closest,
with its best estimate and the counts behind it.

```
checks  (each judged against its own baseline-vs-baseline scores; none votes)
  mode_share (answer mix)                   28 flagged   short outputs: 28 flagged above 0.583, estimated false-discovery rate 0.07
  dispersion (spread)                        0 flagged   short outputs: partly separated: at the best cut 13 input(s) above against 3 baseline score(s), estimate 0.31 against q=0.1. More samples per input or more inputs would sharpen this
  novel_mode (new answers)                  13 flagged   short outputs: 13 flagged above 0.500, estimated false-discovery rate 0.08
  nli_contradiction (contradiction)        skipped: no NLI model supplied
  nli_directional (information direction)  skipped: no NLI model supplied
  embedding (embedding distance)           skipped: no embedder supplied
```

One line per check, named twice: by the name the code uses, so a line can be
searched for, and in plain words. Each line carries one of four readings. A
check that flagged gives its threshold and the estimated false-discovery rate
among what it flagged. A check that separated the arms but fell short of the
floor says how many inputs stood above every baseline score and how many more
would have cleared it. A check with partial separation gives the counts at its
best cut; the spread check here had 13 inputs above 3 baseline scores, an
estimate of 0.31 against the budget of 0.10. A check with no
separation says that the new system's scores sit inside the old system's own
variation, and that the report cannot tell whether nothing changed or the
check cannot see this kind of change. A check that did not run says so and
why, because a check that could not run is not a check that found nothing.

```
rules inferred from the old system  (describe the system as a whole, so not subject to the floor above)
  8 candidate rules: 7 held on both old-system runs and are enforced, 0 held often but not always and are listed for a person, 1 discarded (0 of those knocked down by the second run).
  none of the enforced rules was broken by the new system.
```

The three bands of section 5, with counts, then any rule the candidate broke
with how many outputs broke it and an example, then any rule held for a
person to decide. This block is outside the floor, and on the first real run
it was the only block that could report a small number of changes.

```
flagged inputs  (which checks fired, and their scores)
  in025 [short]  answer mix 1.000 · new answers 1.000
  in030 [short]  answer mix 1.000 · new answers 1.000
  ...
```

One line per flagged input: its identifier, the output shape it was judged
in, and each check that fired with its score. When the information-direction
check fires, the signed value is shown with its meaning, "new output says
less" or "new output says more", because the sign is what names the fault.

A notes block follows when there is something to say: inputs dropped for a
missing arm, a run that crossed midnight, the embedding check switched off on
some inputs. A cost line closes the report with how many model judgements of
equivalence were spent and how far normalisation collapsed the samples before
any were made.

## Appendix E. The repository checks its own description

A reader deciding whether to trust what a repository says about itself should
know whether anything checks it. Four things do, and they run with the rest of
the test suite on every change.

The index of the repository's component documents is read by a test that
fails when a row marked done names a file that does not exist, when a row
marked as a gap names a file that does, or when a document has no row. Four
rows were wrong in one week before it existed, in both directions. The
per-family state files are read by a second test that fails when a path they
name does not exist, with the stated limit that it cannot catch a prose
contradiction between two files. The worked example in the README is compared
line by line against what the demo actually prints, because the report format
changed once and the example went on showing the old format until somebody
noticed. And the blind-spot map is recomputed from the committed probe runs by
a test that pins its cells to the counts the findings log records, so a
regenerated figure that disagrees is a changed input file or a drifted
recomputation and never a new finding.

None of these can tell whether a document that exists is current. They close
the gap between "the file is there" and "the index says so", and between "the
example is printed" and "the program prints it".

---

## Appendix F. The cells of section 8

| cell | configuration hash | triples | sessions | inputs labelled | detection time | diagnosis file |
|---|---|---|---|---|---|---|
| banking-summary | `60ac20518858cf53` | 240 | 3 | 35 of 40 | 28.5 s | |
| logistics-summary | `164081630f20c414` | 240 | 1 | 40 of 40 | 35.3 s | |
| hospitality-summary | `19ffac0bccf2ddd8` | 240 | 1 | 40 of 40 | 38.0 s | |
| banking-extraction | `7e1c3a40f5946fc8` | 240 | 2 | 20 of 40 | 24.9 s | `banking-extraction.7e1c3a40f5946fc8.diagnosis.json` |
| logistics-extraction | `b541f3b106c5d06d` | 240 | 1 | 40 of 40 | 23.2 s | |
| hospitality-extraction | `418a3438efcfbb12` | 240 | 1 | 40 of 40 | 38.4 s | `hospitality-extraction.418a3438efcfbb12.diagnosis.json` |
| banking-agent | `04b75acf8f69d4ec` | 240 | 2 | 40 of 40 | 79.1 s | `banking-agent.04b75acf8f69d4ec.diagnosis.json`, `banking-agent.04b75acf8f69d4ec.decisions.json` |
| logistics-agent | `4bc58937db555622` | 240 | 2 | 40 of 40 | 78.9 s | `logistics-agent.4bc58937db555622.diagnosis.json`, `logistics-agent.4bc58937db555622.decisions.json` |
| hospitality-agent | `2cea59ca300a6358` | 240 | 1 | 40 of 40 | 93.3 s | `hospitality-agent.2cea59ca300a6358.diagnosis.json`, `hospitality-agent.2cea59ca300a6358.decisions.json` |
| banking-summary, twenty samples | `5aa2e096752e8c38` | 800 | 2 | 40 of 40 | 48.6 s | |
| logistics-summary, twenty samples | `fbcbd6de938d8366` | 800 | 1 | 40 of 40 | 67.8 s | |
| hospitality-summary, twenty samples | `ba6eaed55818324c` | 800 | 2 | 40 of 40 | 76.0 s | |
| banking-extraction, twenty samples | `1a37665b4308bcf4` | 800 | 2 | 40 of 40 | 47.1 s | |
| banking-agent, twenty samples | `808db78857a32149` | 800 | 3 | 40 of 40 | 367.9 s | `banking-agent.808db78857a32149.diagnosis.json`, `banking-agent.808db78857a32149.decisions.json` |

Model `granite4.2:8b`, digest `f586c02fdecdf151`. The nine six-sample cells
have been analysed four times: on the night of 15 to 16 October 2026, again
on 16 October after the estimator's handling of tied scores was corrected,
again on 17 October after the twenty-sample recordings had overwritten the
matrix file, and once more by a scheduled pass on 10 November, the first on
a tree with nothing uncommitted; every pass flagged the same inputs in
every cell, and the table and the per-cell files carry the last. The first four twenty-sample cells
were analysed once, on the evening of 16 October, by the corrected
estimator; the fifth, the banking agent cell, once on 8 November 2026 by
the same estimator. Every input in those four October cells is labelled; in the three that were paused and
resumed, the input in flight at the pause carries labels for 14, 11 and 15
of its twenty samples, which changes nothing reported here because an input
counts as touched when any sample was. Recording time, summed over the calls
that returned, was 0.8 to 0.9 hours per summary cell at six samples and 2.5
to 2.8 at twenty, 1.2 to 7.6 per extraction cell at six and 3.3 for banking
at twenty, and 3.1 to 12.8 per agent cell, with pauses on top. A cell with more than one session was
paused and resumed, and the recorder resumes from its checkpoint. Seventeen
samples in the six-sample agent row were errored calls and are in no cloud
(12, 3 and 2 in the banking, logistics and hospitality cells), and 19 of
the 2,400 in the twenty-sample banking agent cell; the six-sample banking
agent checkpoint also holds three triples twice, a first attempt that
failed on all three arms and the attempt that replaced it when the cell
resumed. No sample in any other cell was an errored call. The two cells resumed before the label
fix lost the fired-or-not labels of their earlier sessions to the bug described
in section 8; the fix is in the code that recorded every cell after them, and
the banking extraction row has since been superseded by the twenty-sample
banking extraction recording above, which carries every label. A
diagnosis file holds, for every check, the best cut the estimator could make,
the counts of inputs and decoys above it, and the full sorted target and decoy
scores, with the judging model's pinned revision inside and the recording's
configuration hash in its name; one is written beside any cell that reports
nothing. Before the correction, the estimator counted scores that are equal in value
but differ in their last binary digit as two cuts, and the hospitality agent
file then read 8 inputs above 2 decoys at a cut of 0.83, an estimate of
0.375. Regenerated, it reads 5 inputs above 1 decoy at the top value, 0.4,
which is what section 8 reports, and the four other diagnosis files came
back unchanged. The verdict was the same either way. A decisions file, written for an agent cell by a script in
the repository that needs no model, holds the per-input decision distances of
section 8 for candidate against baseline and for baseline against second
baseline, the majority-decision changes, and the exact-match reading of the
share-of-answers, new-answers and spread checks. Detection time is for the analysis of one recorded
cell with the judging model loaded; recording took hours per cell and is where
almost all the time goes, as section 7 says.
