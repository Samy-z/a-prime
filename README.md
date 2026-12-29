# a-prime

Given your old system, your new system, and a few hundred of your own inputs,
a-prime reports which inputs changed behaviour and how often that report is
likely to be wrong when it says so. It works from the output text alone: no
labels, no reference answers, no assertions to write by hand.

This repository is also a study. The full write-up, with every number and the
run that produced it, is [the paper](paper/draft.md); this page says what the
tool does, shows it running, and states the limits you need before using it.

## The problem

You swap the model behind an LLM feature. Perhaps you move to something
cheaper, perhaps your provider retires the snapshot you were pinned to, perhaps
you bump a local model by one version. Your unit tests still pass, because they
test your code rather than the model's judgement. You have no labelled data for
your own domain, because almost nobody does. And every output now reads
slightly differently, because the new model phrases things its own way.

So how do you find out what actually broke?

Most teams read fifty outputs and hope. That is not carelessness, it is the
absence of anything better. Across 118 incidents published by the two largest
model providers, not one describes a drop in output quality. Quality
regressions in the wild have run from four days to fifteen months before
anyone noticed, and in the cases that were written up, none was caught by the
operator's own automated tests (failures caught internally are rarely written
up, so that figure carries a selection effect; the paper says so too).

## The idea: run the baseline twice

The hard part is not spotting differences. Differences are everywhere, because
a new model rewords everything. The hard part is knowing which differences
matter, and that needs a sense of how much variation is normal.

So before comparing the old system to the new one, a-prime runs **the old
system against itself**, a second time:

```
                    ┌──► A   (old system)  ─┐
  your inputs  ─────┼──► A′  (old system,   ─┼──► A vs B  : did the new one differ?
                    │        again)          │
                    └──► B   (new system)  ─┘    A vs A′ : how much does the old
                                                           one differ from itself?
```

The second run, `A′`, is a comparison where nothing changed by construction.
Any difference it shows is pure noise. That gives a yardstick: a difference
between the old and new systems only counts if it is bigger than the
difference the old system shows against itself.

This is what makes the false alarm rate knowable. You choose a budget, say "at
most 10% of what you flag may be a false alarm", and the second baseline run
tells the tool where to put its threshold to honour that. There is no
distributional assumption, no p-value, and nothing to calibrate by hand.

See it run, in seconds and with no model downloads, on a synthetic system
whose true changes are known:

```bash
python scripts/demo_detect.py
```

```
a-prime report
  run 20261229T074520Z  config f5cdc7b00927df40  git 35a0ce1f
  300 inputs compared, 12 samples per input from each of three runs: the old system, the old system again, and the new one.
  False-discovery budget q=0.1: of the inputs flagged, at most about 10% are expected to be false alarms. The second run of the old system sets every threshold.

29 of 300 inputs flagged.

checks  (each judged against its own baseline-vs-baseline scores; none votes)
  mode_share (answer mix)                   28 flagged   short outputs: 28 flagged above 0.583, estimated false-discovery rate 0.07
  dispersion (spread)                        0 flagged   short outputs: partly separated: at the best cut 13 input(s) above against 3 baseline score(s), estimate 0.31 against q=0.1. More samples per input or more inputs would sharpen this
  novel_mode (new answers)                  13 flagged   short outputs: 13 flagged above 0.500, estimated false-discovery rate 0.08
  ...

flagged inputs  (which checks fired, and their scores)
  in025 [short]  answer mix 1.000 · new answers 1.000
  in030 [short]  answer mix 1.000 · new answers 1.000
  ...

ground truth (a stub privilege, never available in production):
  28/29 flagged inputs were genuinely changed -> realised FDR 0.034 against q=0.1
  recall 28/30 = 93%
```

The last two lines are the point. Asked for at most 10% false alarms, the tool
produced 3.4%, while catching 28 of the 30 inputs that genuinely changed. And
the `dispersion` line shows the other half of the contract: at the best cut
that check could make, the estimated false-alarm rate was 31% against the 10%
budget, so it reported nothing and said why, rather than lowering its bar
until something appeared. A tool that always finds something is not measuring
anything.

## The study

**[Does label-free regression detection transfer across domains?](paper/draft.md)**
*Certifying behaviour change from outputs alone, with false-discovery control
borrowed from proteomics.*

A method like this one is necessarily built and tuned on some material. The
paper asks whether it still works on systems it was never developed against,
as their domain changes with them, which no published work answers. It records
nine systems spanning three domains (banking, logistics, hospitality) and
three output formats (prose summaries, structured JSON, tool-calling agents),
injects one fault class under one locally served model, and lets every
threshold come from each system's own second baseline run. What it found:

- On prose, detection transferred across all three domains: 44 of 52 changed
  inputs caught at six samples per input, and 51 of 56 at twenty, with 3 false
  alarms in 54 flags against a 10% budget. Three systems is too few to
  generalise from; the paper states the 95% lower bound it supports (a
  per-system success rate above 0.29) and claims no more.
- Structured output was a sample-size problem: silent at six samples per
  input, then 21 of 21 changed inputs caught with no false alarm at twenty.
- Agent output stayed silent at every sample count tested, and the diagnosis
  is itself a finding: an agent's run-to-run variation grows as fast as the
  fault signal, so one agent output carries too little information about this
  fault for more sampling to fix.
- Embedding distance, the obvious approach, performed at or below a coin flip
  in all three model families tested, failing exactly on the changes that
  matter most. The tool ships it switched off behind a stability gate.
- What governed detection was output format and samples per input, not
  domain. The paper labels this a finding the study generated rather than set
  out to test.

The paper is written for practitioners, so it explains its own statistics:
what a false discovery rate is, why a second baseline run makes a usable
null, and what it means for one text to entail another.

## Honest limits

The paper's section 9 carries sixteen measured limits. These four are the
ones to know before running the tool at all.

- **The tool cannot report fewer than ten changed inputs at its default
  setting, so a single broken behaviour comes back as an empty report.** The
  false-alarm estimate adds one imaginary false alarm before dividing, so
  nothing clears a 10% budget until ten inputs are flagged. An empty report
  means fewer than ten inputs cleared every baseline-against-baseline score
  at the budget. That is consistent with no change, and also with many
  changed inputs none of which separated, and the two cannot be told apart
  from the report alone; the report names the check that came closest. Your
  input set must be large enough that at least ten of its inputs genuinely
  change, and separate, when the system does. If what you need is to catch
  one specific broken input, compare that input's outputs directly and do not
  use this.

- **Twenty samples from each run is the real minimum, which works out to 60
  model calls for every input you test.** At ten samples per run the tool
  caught 17.5% of moderate changes on the synthetic system; at twenty, 71%;
  at forty, 98.5%. Cut the number of inputs before cutting samples per run.

- **The figures describe our instruments, not the technique.** Most checks
  depend on a model trained to judge whether one piece of text follows from
  another. Substituting a different model of the same kind reproduced the
  direction of every finding and none of the magnitudes, with gaps of up to
  47 percentage points on individual kinds of change. Anyone reusing this
  should re-measure with their own judge.

- **Nothing here has run against a production system.** Every figure comes
  from a synthetic system whose correct answers we control, from hand-built
  text pairs, or from nine bench systems whose knowledge we wrote ourselves.
  This is research in progress rather than a tool with a track record.

## Repository layout

```
src/aprime/        the library
paper/draft.md     the study, written for practitioners
docs/knowledge/    what is currently true, one file per component
docs/*/LEDGER.md   the findings log: each finding with its evidence and what would overturn it
HANDOFF.md         why the design is the way it is
```

```bash
python -m pytest tests/ -q     # the whole suite in seconds, no model downloads
python scripts/demo_detect.py  # the worked example above, no model downloads
```

## Licence

The code is under [Apache 2.0](LICENSE). The documentation and the measured
results are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/),
which asks for attribution if you quote the numbers. See [NOTICE](NOTICE).
