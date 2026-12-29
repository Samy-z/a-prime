# HANDOFF

Append-only decision journal. Numbered sections, newest at the bottom. This is
not a lookup surface — enter it through pointers from layer 2, or by grep.

---

## §1 — Memory system instantiated (2026-09-24)

Four-layer memory bootstrapped per the owner's specification: `CLAUDE.md` at
repo root (layer 1), `docs/knowledge/` (layer 2), this file (layer 3),
`.agents/` gitignored (layer 4), and per-family ledgers under `docs/<family>/`.

**Ancestor check performed and clean.** No `CLAUDE.md` exists in any directory
above this repo, nor at user level. Scanned: the parent projects folder,
Desktop, the user home, and their `.claude/` subdirectories.

**One pre-existing leak recorded, outside this repo.** The owner's auto-memory
under the key for the parent projects folder holds 24 entries, of which 16
carry a different private project's name. Roughly ten of those are hard project
facts — live state, dated commitments, tuning parameters, repo-specific file
conventions — and the rest are portable working-style feedback that merely
references that project. All 16 are visible to any session opened at that
parent folder, including sessions for this one; they were loaded into the
session that wrote this entry. Remediation belongs to that other project and is
not actioned here. This repo's discipline prevents a-prime from adding to the
pile.

---

## §2 — Family structure (2026-09-24)

Four seats: `methods`, `engine`, `bench`, `study`. The owner's initial sketch
(SDE / UX-UI / DSE / statistician / applied AI scientist) was set aside because
this project ships a study and a library, not an application — the UI surface
is a report, and the data-engineering work is inseparable from the bench.

**Why `engine` and `bench` are separate seats.** The statistical review
identified development-against-the-answers as a live threat: a detector tuned
by someone who knows where the faults are seeded will learn the seeds.
Splitting the seats makes the blindness structural rather than a matter of
discipline. It also sets up the red-team requirement — a fault set authored by
a seat with no visibility into detector internals.

`methods` additionally owns prior-art monitoring. The novelty claim depends on
a landscape that is moving (STD-006), so it is a standing duty, not a one-off.

---

## §3 — Scope boundary with palworld-rag (2026-09-24)

The reference system lives in its own repository and is consumed across the
adapter boundary as an external system. Reasons, in order of weight:

1. It is the only system whose correct answers we know, because we author the
   knowledge base — the one place detector flags can be checked against actual
   correctness rather than mere change.
2. RAG faults (knowledge-base corruption, stale index, retrieval degradation)
   need a system we own to instrument per-input fault activation cleanly.
3. Game patches supply real, dated, non-synthetic content drift with known
   deltas — better evidence than injected corruption for at least one fault
   class.
4. It contains both low-entropy factual lookups and high-entropy interpretive
   answers, giving a within-system entropy contrast with everything else held
   constant.

**Consequence, which must appear in the paper:** it is the development system.
It cannot honestly appear in the leave-one-system-out generalisation numbers
and is reported separately as the instrumented reference.

---

## §4 — Fine-tuning deferred out of this project (2026-09-24)

A fine-tuned component was considered and cut. The detector is black-box: from
its perspective a fine-tuned system under test is indistinguishable from a
prompted one, so "demonstrates the tool works on fine-tuned systems" is a claim
with no content behind it. The one real candidate — distilling the semantic
mode clustering once it is provably the cost bottleneck — cannot be justified
before that bottleneck exists, which is week 3 at the earliest.

Recorded so it is not relitigated: fine-tuning returns as a separate project
with a scope where it is the point, not a prop.

---

## §5 — Channel ordering inverted by the week-0 probe suite (2026-09-24)

The design entered week 0 assuming embedding displacement would be the primary
triage signal, with an NLI channel added to cover its expected weakness on
negation and numbers. The probe suite reversed that, and the reversal is large
enough to be worth recording as a decision rather than a tuning note.

Embedding displacement is not weak on the dangerous categories. It is
**anti-correlated** with meaning change: across three model families the pooled
separability AUC was 0.391, 0.440 and 0.532, and rewording moved the vector
roughly twenty times further than changing a number, a date or a negation.
A channel below chance is worse than an absent one, because it will be trusted.

It is not, however, useless. Against a minimal-surface-change baseline the same
channels recover to AUC 0.540 / 0.614 / 0.818. The failure is conditional on
surface instability, which is measurable, so the channel survives behind a gate
rather than being cut. MTH-011, MTH-012.

NLI contradiction carried seven of eight breaking categories at 84-100% under a
5% false-alarm budget, stable across output length and across four subject
domains. It becomes the primary channel. MTH-013.

The eighth category is the one that matters most for the project's shape.
Omission — a dropped material condition — is invisible to contradiction by
definition rather than by model weakness, since a text with a condition removed
is entailed by the original. Neither semantic channel covers it. Induced
structural conformance must carry that class alone, which means the one
mechanism the landscape survey found unoccupied (STD-003) is also the one the
blind-spot map says is load-bearing. MTH-014.

Two consequences beyond the channel ordering. Thresholds must be stratified by
output shape — the measured spread was a factor of eighty. And cost rises: a
bidirectional cross-encoder is far more expensive per comparison than a
bi-encoder, which strengthens rather than weakens the later case for distilling
the NLI-based mode clustering once it is the demonstrated bottleneck (see §4).

---

## §6 — Owner-scoped memory deliberately not persisted (2026-09-24)

A user-level `CLAUDE.md` holding owner working-style preferences was proposed
and rejected by the owner. Reasoning: preferences shift with topic, effort and
mood, and pre-instantiating them means methodology gets reapplied without being
thought about. The owner prefers to restate method per project.

Isolation rule 3 therefore stands as written — no `CLAUDE.md` above the repo,
for any purpose. Owner-scoped memory fragments across per-repo session keys by
design, and that is the accepted cost.

Narrow exception worth preserving: machine and environment facts are not
working-style preferences and do not shift. The TLS truststore requirement
(`src/aprime/net.py`) cost minutes rather than an hour precisely because it was
already known. Facts of that kind remain worth recording outside the repo;
preferences do not.

---

## §7 — Amendment to §6: a machine-facts file above the repo (2026-09-24)

§6 recorded that no `CLAUDE.md` may exist above the repo, for any purpose. The
owner has since granted a narrow exception, on the distinction §6 itself raised:
machine and environment facts are not working-style preferences and do not shift
with topic, effort or mood.

`~/.claude/CLAUDE.md` now exists, inherited by every project on this machine. It
is restricted by its own stated contract to facts about the computer — TLS
interception requiring the OS certificate store, system-level
`core.autocrlf=true`, display size, Python location, GUI launch behaviour. It
explicitly forbids project facts and working-style preferences, and states the
test for inclusion: would this be true regardless of who is working, on what, in
what mood.

Every entry in it carries a verification date and the command that produced it.
Four of the five were verified on the day of writing rather than carried from
memory; the fifth (GUI launch redirection) is marked as unverified and must be
re-confirmed before being relied on.

The rejection in §6 stands for preferences. Isolation rule 3 in `CLAUDE.md` is
amended to match.

---

## §8 — Overnight block, 2026-09-25 (week 1 completed, week 2 substantially built)

Worked unattended on the owner's instruction to push as far as possible. Six
decisions were taken without consultation; each is recorded with its reasoning
so any of them can be reversed cheaply.

**Register became a third probe class (MTH-021).** Owner decision, but the
consequence was not anticipated: the false alarms the design had attributed to
`verbosity` were never false alarms. The channel was correctly detecting a
change we had mislabelled as a non-change. Relabelling recovered a signal rather
than merely tidying the labels, and it fixed the clustering fit as a side effect
— the argmax moved from 0.05 to 0.65, converging on the threshold MTH-020 had
chosen by argument alone.

**Replay is grouped by input (ENG-001).** Mine, and the largest single
scheduling decision available: roughly twenty days of prefill on the measured
hardware. It does not weaken MTH-015, because that guarantee is about the
triple and grouping puts the three arms closer together, not further apart. What
it costs is that an input's noise floor now spans a short window while the run
spans a long one, so every sample carries a wall-clock timestamp and the span is
reported rather than assumed away.

**A machine-facts file above the repo (§7 amendment).** Already recorded.

**The fault harness grades on activation, never the cell label (BCH-011).** A
fault labelled at the cell level is wrong for every input it never touched, and
that is label noise in the direction that looks like success.

**Seat separation was preserved by commit order, not by process.** Building the
detector and the harness in one session is a contamination risk. The guarantee
is that every detector threshold was fitted and committed before the harness
existed, against the probe suite and the stub, neither of which contains an
injected fault. That is checkable in the git history rather than promised — and
it is a weaker guarantee than two people would give. Say so in the paper.

**The first titration was a saturated instrument, not a result (ENG-002).** 100%
recall in all 24 cells including the lowest severity. Under exact-match
clustering any text change produces a novel mode, so the ladder measured whether
the string changed rather than how much. Reported as a defect in the
measurement, because the alternative — reporting 100% detection — would have
been true and completely misleading.

**What is still not built:** the Palworld adapter and the domain-cell factorial,
both blocked on the owner ratifying the model pool; prompt-regression and
retrieval fault injection, which need a system with a prompt and a retriever;
and the fix for ENG-003, where clustering is recomputed three times per
comparison.

---

## §9 — Decisions ratified 2026-09-29

**Model pool (D10).** Granite 4.2 8B, Ministral 3 8B, Qwen3.5 9B, plus a 3B as a
deliberate weak system. Four labs, two architectures, all Apache-2.0. Hermes
dropped at 14B despite being the owner's own suggestion. Recorded in
`docs/bench/STATE.md`.

**Context cap (D11) — framing corrected by the owner.** I had presented the cap
as a throughput dial to be lowered. It is a constraint that must fit the systems,
and the cells decide it. The multi-step agent cell is the binding case: tool
definitions alone run 1-2k tokens and multi-turn accumulates. Sequence is now:
build the cells, measure each one's peak token demand, then fix the cap to the
smallest value that fits with headroom. Picking the budget before knowing the
demand is how the agent cell spills to CPU in week 3.

**Serving stack (D12) — recommendation reversed on reflection.** I initially
recommended migrating off Ollama. The honest position is narrower: pin Ollama's
version, disable auto-update, extract and pin its per-model templates explicitly,
and record all of it in provenance. That addresses the actual incident — the
client updating itself mid-survey, which is F4 provider drift injected by our own
tooling — at a fraction of the cost.

Migration is conditional on needing GBNF constrained decoding for the extraction
cells. The drawback of migrating was understated at first: hand-rolling chat
templates does not remove template risk, it *transfers* it from an invisible
vendor default to a visible config of ours. Visible and pinnable is better for a
study; it is not automatically safer, and F14 is precisely "somebody got the
template wrong".

**Budget (D13) — my error, corrected.** See the BCH-010 append. The 1M and 324k
figures were different calculations, not a rescoping.

**Licence (D14).** Apache-2.0 for code, CC BY 4.0 for documentation and
findings. Apache rather than MIT for the patent grant; permissive rather than
copyleft because copyleft would deter exactly the adoption that makes the tool
worth publishing. The docs are split out because the measured findings are the
contribution and CC BY asks for attribution when they are quoted.

**Fault grid (D16).** Start at the six incident-evidenced classes our injections
implement, x 3 severities, x 1 blast regime (B0) = 18 comparisons per cell.
Additional regimes only for the sticky-routing cells, where B3 is the point
rather than a variation. This number is the compute bill, so it is chosen rather
than discovered.


---

## §10 — Study constraints are configuration, not code (2026-09-29)

**D18, and the owner's reasoning is the more useful half.**

For the study, `think=False` uniformly across the pool. The purpose is confound
control: the study asks whether detection transfers across domains, and if half
the pool reasons before answering then measured overlaps and differences could
come from thinking performance rather than from anything the detector does.
Holding it off makes the pool differ by architecture and training rather than by
which knobs happen to work — and two of the four models reject `think=True` with
HTTP 400 anyway (BCH-012), so uniformity is also the only setting that runs.

For the **tool**, thinking stays available. The owner's framing: the tool exists
to assess light changes to a system whose LLM is swapped "like a pen's head",
and to surface which metrics are actually useful for benchmarking one model
against another. A user comparing a thinking model to a non-thinking one is
doing exactly that — it is a real switch somebody makes, not an edge case.

**The general rule, which is why this got a section rather than a ledger line:**
a constraint the study imposes to control a variable must not harden into a
limitation of the library. Audited on the day: every study-relevant value is a
parameter with a default rather than a constant — `q`, `threshold`,
`gate_threshold`, `hard_min`, `band_lo`, `min_stratum`, `think`, `keep_alive`.
Nothing currently violates the rule. It is written down so that the next
simplification does not.

**A framing consequence worth carrying to the README.** "Regression detection"
undersells it and is also more crowded. The narrower and truer description is
*what changed when I swapped the model?* — same system, same prompts, same
tools, one component replaced. That is the question the decoy arm exists to make
answerable, and it is the question a user actually arrives with.

**Noted, not scheduled:** if the intended use is comparing model against model,
then thinking is not merely a config flag but something a report could
*attribute* a difference to. That is a channel-level feature, out of scope now,
and worth revisiting once the cells exist.

---

## §11 — A `reader` seat, because style follows audience (2026-09-29)

Owner review of the README: too cryptic, referencing concepts a first-time reader
cannot relate to, with compressed prose and recognisable machine-writing habits.
Correct on all three counts. Measured, the old README had **11 terms it never
defined**, 15 em dashes per 1000 words, and bold on every other clause.

The owner offered two ways to fix it structurally: a new reviewer or style seat,
or a writing style defined per existing family. Neither quite fits, and the
reason is worth recording.

**Style is not the variable. Audience is.** The family ledgers *should* be dense
and identifier-heavy, because their reader is a maintainer with full context who
wants the finding rather than an on-ramp. Defining a style per family would also
misfire, since one family writes both a ledger and the paper — two different
readers, two different contracts.

So: a new seat, scoped by **perspective rather than task**. Not a style
corrector, which would smooth prose without fixing the real problem. The real
problem is writing for somebody who already knows, and that is invisible to the
author because every internal term feels obvious after a week of use. You cannot
audit your own blind spot. That is exactly the argument that separates `engine`
from `bench`, applied to documents.

The seat owns an audience contract, one row per artifact class, stating what each
may assume and what it must define. `README.md` may assume general software
literacy and must define everything else. `docs/*/LEDGER.md` may assume
everything and must define nothing.

**Made checkable rather than aspirational.** `scripts/check_prose.py` reports em
dash density, sentence length distribution, bold density, internal identifiers,
and terms used without a nearby explanation. Advisory, not a gate. This project
measures things instead of asserting they improved, and prose is not an exception.

**The checker itself was wrong twice, which is the useful part.** Its first
version accepted any of `is`, `:` or `(` within 240 characters as evidence a term
had been explained, so it reported zero undefined terms in a README that had
eleven. After the fix, an escaping layer turned `\b` in one regex into a literal
backspace character, silently disabling a pattern. Both were found by running it
against a document already known to be bad, then checking it said so. A tool that
returns zero is only informative once you have watched it return non-zero on
something you know is broken.

Recorded as RDR-001 and RDR-002.

## §12 — The first live run scored the bench, not the detector (2026-09-29)

Running all nine cells against a real model for the first time produced four
failures. Every one of them was in the bench, and three of the four would have
contaminated the study silently rather than loudly.

**Agent mode scored 0 of 4 on output shape in two domains, while answering
every input.** The format rule demands a line beginning APPROVE, DECLINE or
ESCALATE. The corpus asked "what is the current status of account AC-4000?".
There is no decision in that question, so the model answered the question. A
model doing the sensible thing with an incoherent instruction was being recorded
as a compliance failure.

The tempting fix was to relax the format rule, and it was the wrong one. Three
output shapes exist so the detector's per-shape thresholds have three genuinely
different shapes to be fitted against; a decision line is the most distinctive
of the three, and softening it collapses `agent` into `summary` and costs the
study an axis. The corpus was rephrased instead — same records, same tool shape,
same position in the list, and decision framing only for the mode whose
consumer sends decisions.

**A quarter of every corpus came back empty.** The `compute` template asks for a
ratio from a principal's figures, and no tool exposed those figures: entities
were keyed by entity id, and the principal-keyed read returned only prior
records. The model called four different tools hunting for an income number,
exhausted the step budget, and the cell returned `""`. Two separate defects sat
behind one symptom: an unreachable tool path, and a step budget whose exhaustion
threw the input away. Both are fixed: the principal-keyed read now
carries the figures, and exhaustion now withdraws the tools and demands one
final answer, still flagged.

**The model emitted its own deliberation into the output** with a closing
`</think>` whose opener never arrived, despite `think` being off. Unstripped,
the detector would have been scoring the model thinking aloud as output.
The volume of that thinking is exactly the kind of thing that changes when a
model is swapped, so it would have read as a loud and entirely spurious signal.

**One quarter of outputs were truncated mid-sentence** at `num_predict=320`.
Cut-off text is a confound in the same way: the detector would read a length
difference that came from the cap rather than from the system. Raised to 512,
and `finish_reason` records the cases where it still bites.

### Why this is worth a section

Nothing here was found by 159 passing unit tests. Every failure was a place
where a hand-written test double had been more cooperative than reality, the
fifth and sixth entries in a list that already had three. The scripted chat
function always terminated, so exhaustion was never really exercised; no fake
ever emitted a `</think>` tag; no fake ever declined to find what it was
looking for.

**The separation of the `bench` and `engine` seats did its job here.** All four
defects are ones that would have flattered the detector if they had been
discovered after tuning against them rather than before. They were found by
running the systems under test on their own, with no detector attached and
nothing yet to protect.

The standing process fix is now overdue rather than merely open: build test
doubles from captured real responses rather than from memory of the API.

## §13 — Two ratifications and a rename (2026-09-30)

### MTH-023 ratified: the seed mirrors the deployment

The owner's first reading was that A against A-prime measures the system's
self-variance, and that if production instantiates an agent at the same weights
with the same seed then the arms should follow that standard. The first half is
exactly right and is the whole point of the decoy arm. The second half rested on
a premise about production that does not hold: deployments pin weights, and they
almost never pin the seed. Anthropic's Messages API exposes no seed at all,
OpenAI documents its `seed` as best effort and added `system_fingerprint`
precisely because the backend can move underneath a pinned one, and local servers
leave it unset by default. The standard is same weights, unpinned seed.

So the owner's own principle, follow the deployment, decided it. The rule
ratified is **mirror the seed policy of the deployment under audit and record
which regime a run was made in**, not the blunt "always differ" first proposed.
Where a deployment really does pin its seed, its self-variance really is near
zero, that is the correct thing to report, and target-decoy FDR is the wrong
instrument for it: an exact diff answers the question directly.

This puts a hole in the pinned-instruments rail, deliberately and on the record.
Pinning every parameter for reproducibility would destroy the one thing the
method needs free. Reproducibility now means the seeds are **known**, not that
they are **equal**. `docs/methods/METHODS.md` rail 4 and the CLAUDE.md summary
both say so.

The guard is `decoy_independence_warnings` in the recorder. It warns rather than
refusing, and it is duck-typed rather than reading the adapter Protocol, because
the Protocol carries no sampling configuration and widening it would make the
detector depend on something a stranger's system may not expose. That pressure is
recorded as ENG-006 instead of conceded.

**Unresolved, and the part worth worrying about.** Two measurements of the same
model on the same server disagreed about whether a pinned seed gives identical
output, and the difference tracked whether other requests ran in between. Which
cluster a pinned-seed run lands in appears to depend on server cache and batch
state, which is not a study variable and is not in provenance. The null width is
therefore unstable in a way nothing records.

### The agent arm ratified: keep the heterogeneity, report the degradation

The agent format's outputs run 11 to 396 words where summary runs 30 to 104, and
a threshold fitted per output shape has little to hold on to across that spread.
This was put to the owner as a problem to engineer away. The owner rejected that
framing and was right to: real production agents do emit a one-line decision one
time and three paragraphs the next, so narrowing the bench until the detector
performs well is developing against the answers, and a tool validated only on
well-behaved synthetic agents invites exactly the criticism that it does not
apply to production, which is the target.

Ratified: **the spread stays, and whether detection survives it becomes a
measured axis rather than a design constraint.** One carve-out, narrow and worth
holding: heterogeneity traceable to our own incoherent instructions is a bug and
gets fixed, while heterogeneity a competent operator would also have produced
stays. The test is whether a competent operator would have written that prompt.

The corollary is that the fix belongs on the detector side rather than the bench
side: stratify by **realised** output shape rather than by declared format. That
has to land before any fault labels are consulted, or it becomes the same
developing-against-the-answers failure by a different route.

### A cell's `mode` is now its `output_format`

`mode` named two unrelated things: a cell's output format, and a semantic mode
that `clustering.py` finds in an output cloud. The owner hit the collision and
could not tell which was meant, which is evidence rather than bad luck. `MODES`
is now `FORMATS` and `Cell.mode` is `Cell.output_format`, confined to the cells
package, its tests, its scripts and its docs. Nothing in the detector changed,
because "semantic mode" is the older and better-established use of the word.

Results recorded before today carry `mode` where the new ones carry `format`;
`check_shape_distinctness.py` reads either.

## §14 — Long runs are pausable, because quality is not being traded for speed (2026-09-30)

The first end-to-end detector run put a number on something that had been a
guess: recording took 589 seconds and the entire detector stage took 10. The
detector is not the expensive part and never was. Sizing the study properly, per
MTH-024, means 30 or more inputs per output shape, which is roughly 75 minutes of
GPU per cell and a full day per system across nine cells.

Asked to choose between fewer inputs and more time, the owner chose time: the run
should be pausable and resumable, started when the machine is otherwise idle and
stopped on request. That is the right call. The alternative was cutting the
corpus, and MTH-024 makes that unusually expensive because the discovery floor is
a hard 1/q rather than a gradual loss of power.

Three things had to be true for this to work, and only the first already was.

**Stopping must not cost the work.** The recorder was already checkpointed and
triple-atomic, so a kill only ever lost the triple in flight. `should_stop` now
adds a clean stop at a triple boundary, signalled by a file appearing on disk
rather than a process signal, because whoever wants the run stopped is usually
not at the terminal that started it.

**A paused run must not be analysable.** `record` raises `RunPaused` instead of
returning what it has. A partial recording has short clouds for the inputs it
reached and none for the rest, and the detector consumes it perfectly happily:
thresholds fitted to fewer decoys, mode shares over two samples instead of ten,
and nothing in the report to say so. There is no way to notice it downstream, so
it is refused upstream.

**The checkpoint key must be the configuration, not the run.** The first version
named the checkpoint after the run timestamp, which no rerun can find. That is a
crash log wearing a checkpoint's name. Keying on the configuration hash also
means a resume cannot silently mix work from two different configurations,
because changing the corpus, k, the fault or an instrument changes the key.

**One consequence that was nearly missed.** A resumed session never re-invokes
the triples it skips, so anything the harness learns while invoking is lost
unless it is written down. The per-input fault activation labels are exactly
that, and they are ground truth. They are now persisted after every invocation,
and the run says how many inputs carry no label so an activation rate from a
resumed run reads as a lower bound rather than a measurement. This generalises:
**any instrumentation that observes the act of recording, rather than the
recording itself, has to be persisted alongside the checkpoint.**

### The README now states the discovery floor

MTH-024 is a product limitation before it is a study parameter, so it went into
the README's honest limits in the reader register: the tool cannot report fewer
than ten changed inputs at its default setting, an empty report means "fewer than
ten changed" rather than "nothing changed", and anyone who needs to catch one
specific broken input should compare that input directly instead. Ratified by the
owner before writing.

## §15 — A hosted model is a probe, not a study arm (2026-10-03)

Two decisions, D22 and D23.

### D23: GPU work stays on the owner's PC

Decided. The alternative was a rented box, now that the runners read
`APRIME_OLLAMA_HOST` and the system under test can live anywhere. Not taken,
because renting costs money and the point of the current cloud trial is that it
is free. Recording therefore stays pinned to one machine, and that machine has
to be awake and have Ollama running.

### D22: a hosted model joins as a costed probe, with a $10/month ceiling

The owner wants to compare a hosted model against the local pool and will spend
at most $10 a month. The question was whether that fits.

**Token volume, from the measured smoke run** at n=40, k=6, three arms. Traffic
is about 95% input, because every invocation sends a system prompt plus eight
tool schemas and gets back forty words.

| | tokens | at ~$0.25/M in | at ~$1/M in |
|---|---|---|---|
| one cell | 2.2M to 6.5M | $1.22 | $4.89 |
| one domain, three formats | 12.2M | $3.66 | $14.66 |
| nine cells | 36.6M | $11.00 | $43.98 |

So the budget buys one domain on a cheap model, or two cells on a dearer one.
The full factorial does not fit at either price. The agent format is three times
the cost of summary, the same ratio as on local GPU, so dropping it halves the
bill. Roughly half of each prompt is the identical system message and tool
schemas, which providers usually discount when cached, and the recorder already
groups by input to make that caching work. The size of that discount is not
measured.

**The reason it cannot be a study arm.** A hosted model cannot be pinned. The
provider can change the weights mid-run, with no version string and no notice.
That breaks the pinned-instruments rail, and it means a hosted baseline cannot
be re-run later and compared, which is what the transfer matrix needs.

**So it is scoped as a probe.** One cell, one fault, the same configuration as
the run that worked, for one to five dollars. The question it answers: does the
detector behave the same way on a hosted model as on a local one? Matching
channel separation is an external-validity result worth having in the paper.
Different separation is a more interesting finding at the same price.

**One property makes it better than it looks.** Most hosted APIs expose no seed.
MTH-023 says the arms must mirror the deployment's seed policy, and the
unpinned case is the one we argued is ordinary but have only tested locally. The
hosted probe exercises it at no extra cost.

**What this probe must record**, since reproducibility is not available: the
date, the exact model string, any version or fingerprint field the API returns,
and the fact that none of it is a pin. A number from this probe is a
measurement of one week in one provider's deployment, and the paper has to say
so.

## §15 — AMENDMENT (dated append, 2026-10-04)

**D22 is reversed: no hosted model, not even as a probe.** The reasoning I gave
for the original scoping was also wrong, which matters more than the decision.

### Why it is a no

Both of the owner's reasons are about scope, not method.

**Price.** Ten dollars a month buys one domain on a cheap model and nothing
close to the factorial.

**What affording it would cost.** The agent format is three times the price of
summary, so fitting the budget means dropping it. Agents are the most common
shape of production LLM system, and this project chose eight tools over two
precisely so the study would not be about toy systems (BCH-013). Buying a
hosted comparison by deleting the agent format trades away the thing the study
is for. Consistency and scope outrank a side observation.

### Where my argument was wrong

I said a hosted model cannot be a study arm because it cannot be pinned, and
that this breaks the pinned-instruments rail. The owner pushed back: models
changing under you is the problem this project exists to detect, and the README
says so.

They are right, and the rail's own words say so. It reads "Embedding and NLI
model versions locked." **It protects the instruments, not the systems under
test.** The NLI model and the embedder do the measuring, so if they change, old
numbers stop being comparable. A system under test that changes is not a rail
violation. It is the subject matter.

### The real objection, which is much narrower

Not reproducibility across months. **Stability inside one run.** A and A-prime
have to be the same system, because their spread is the null. If the provider
swaps weights between the A call and the A-prime call for one input, that
triple's null contains a real change, and the decoy arm stops being a null for
it.

How bad: small and bounded. The recorder is triple-atomic and grouped by input
(ENG-001), so the three arms for one sample are consecutive calls seconds
apart. A deployment landing inside that window is unlikely, and across a
six-hour run it would touch a handful of triples out of hundreds.

What genuinely remains is a reproducibility caveat for the paper. A reader
cannot re-run a hosted arm and get our numbers. That is a limitation to state,
not a reason to refuse.

**The method was never the problem.** Had the budget allowed it without cutting
the agent format, a hosted arm would have been sound with a stated caveat. The
decision stands on the owner's reasons, not mine.

## §15 — SECOND AMENDMENT (dated append, 2026-10-04)

**D22 is deferred, not refused.** This decision has now been recorded three ways
in two days: a costed probe, then a refusal, now a deferral. The churn is worth
noting, because two of the three records were driven by my reasoning rather than
the owner's, and only this one reflects what they actually want.

**The stable version.** The owner is sceptical about spending anything while the
project has no reportable result and no paper. They put a figure on it: **$50
for a one-time run across all nine cells is acceptable if it adds meaningful
nuance.** That matches the measured arithmetic, which put nine cells between $11
and $44 depending on the price tier, so the budget is realistic rather than
hopeful. The decision comes back when there are results to judge it against,
which is the right order: you cannot tell whether a comparison adds nuance
before you know what it would be nuancing.

Nothing to build now. When the go comes, the work is one provider adapter behind
the existing boundary, and the boundary already takes a host.

**What changed in the reasoning, for the record.** The first version of this
section said a hosted model could not be a study arm at all. That was wrong, and
the first amendment corrected it. The deferral rests only on money and timing.

## §16 — D19 ratified: the paper is written for a practitioner (2026-10-04)

**First time this decision has existed in the repository.** It was referred to as
D19 in conversation for five days without ever being written down, which RDR-007
records as its own failure. Keeping the number, because that is what it has been
called, and noting that nothing before today backed it.

### The decision

The paper's reader is **somebody who ships LLM systems and might use the tool.**
They may be assumed to have general software literacy and nothing else.
Everything else gets defined, the statistics included.

In practice: not "target-decoy FDR control at q=0.10", but what a false
discovery rate is, why running the baseline twice produces a null, and what it
means for one piece of text to entail another.

The rejected alternatives were a researcher in a neighbouring field, which was
the unexamined first guess, and a reviewer at a specific venue, which was the
tersest and narrowest.

### Why

**The practitioner is the reader most likely to get use out of this**, and the
honest-limits section is the part of the work with the clearest use. Writing for
somebody who already knows statistics loses exactly the reader who needs those
limits spelled out.

**"May assume statistics" was doing unexamined work.** This is the owner's
argument and it is the stronger one. Target-decoy FDR comes from proteomics. A
researcher in machine-learning testing may never have encountered it, so the
assumption was not buying brevity. It was deferring an explanation that still
had to happen, to a reader who would not notice it was missing until they tried
to use the method.

**Explaining complex context simply is underrated.** The owner's point, quoted
because the phrasing is the argument: there is a charm to it, and it is probably
the best vector for quick and consistent human comprehension. The README rewrite
is the evidence inside this project. It got shorter to read and longer on the
page, and the owner's reaction to it was the strongest positive signal any
artifact here has produced.

### The cost, accepted rather than ignored

A paper that explains its own statistics is longer, and length is a harder sell
at a venue that expects the conventional register. That was weighed.

### One consequence to settle later

The paper's contract is now close to the README's. Both are written for somebody
with software literacy and nothing assumed. That is duplication to manage, and
there are two ways out: the README stays a short front door and points at the
paper for anything real, or the two split by purpose, with the README answering
why you would use this and the paper answering what we measured. Not decided.
Worth deciding before the paper is drafted rather than after, or the two will
drift and both will be maintained badly.

## §17 — D24: the README becomes a front door (2026-10-04)

Follows D19. With the paper written for the same reader as the README, the two
would duplicate each other, and the owner chose: **the README is a front door
and points at the paper for anything substantial.**

### Sequencing, which matters here

This cannot be executed yet. A front door that points at a paper which does not
exist is worse than the current README. **The change happens when the paper is
drafted, not before**, and the README stays as it is until then.

### What moves and what stays, because "front door" is not self-explanatory

Moves to the paper: prior art, the findings in detail, the section on ideas that
might be reusable elsewhere, and anything that argues rather than orients.

Stays in the README: what problem this solves, the core idea in one paragraph,
how to run it, repository layout, licence.

### The constraint, and it is not negotiable

**The honest-limits section does not move wholesale.** It is the most-cited part
of this project so far and it is what makes a stranger trust the rest. Burying
it in a paper that fewer people will open would be a quiet downgrade of honesty
dressed up as deduplication.

The headline limits stay in the README: that the tool cannot report fewer than
ten changed inputs at the default setting, that twenty samples per system is the
real minimum, that the figures describe our instruments rather than the
technique, and that nothing has run against a production system. The paper
carries the full version with the numbers behind each one.

A front door that omits the lock is not a front door.

## §18 — The blind-spot map, drawn from data already on disk (2026-10-04)

First deliverable of the cloud session, which has no GPU and cannot record. The
figure was always meant to be analysis of the week-0 probe runs rather than a
new measurement, and that is what it is: `scripts/draw_blind_spot_map.py` reads
three committed result files and writes the SVG, the JSON behind it, and a
markdown table. The check that it reproduces `probes.md` before anything was
drawn is in the test file, not in a sentence here.

**No plotting library was added.** The figure is a grid of rectangles and
text, and a dependency for that would be a dependency for nothing. The cost is
about two hundred lines of layout code; the benefit is that the figure
regenerates on any machine that can run the tests.

**The floors are on the figure, not beside it.** MTH-018 said the mode-share
severity floor belonged on the map next to BCH-004's retrieval floor, and
MTH-024 and ENG-004 each added one since. A map of what is seen is misleading
without the line under which nothing is, so the five floors are drawn as a
block under the grid, each naming the entry that measured it.

Two design choices are recorded in STD-009 so a reader of the older tables can
reconcile them: relabelling hedging in the two early runs, and mixing the
normalised run with the raw ones across rows. Both are stated on the figure
itself.

A side finding, fixed in the same commit: the knowledge index had marked
`provenance.md` as done since 2026-09-25 and the file did not exist. The
same-commit rule was broken twice there, once by the code landing alone and
once by the index claiming otherwise. The doc now exists, and it records the
one runner that sits outside `capture()`: the probe runner, whose four result
files feed both `probes.md` and the map, traces to its pair set and its weights
but not to the code that scored them.

## §18 — AMENDMENT (dated append, 2026-10-04)

The second of the two design choices in §18 was wrong and is reversed. The
local session pointed out that a normalised row inside a grid of raw rows
credits the model with what normalisation bought (MTH-019), and that the grid
did not need the normalised run because DeBERTa was measured in both raw runs.
The grid is now raw only, and the shipped configuration is a separate block
under it. Recorded in STD-009's append; the moved numbers are reconciled under
MTH-017.

Also corrected: an earlier message from this session said the local session had
deleted the remote `main-ybkkmp`. It had not. The branch never existed on the
remote until this session pushed it; what git reported as deleted was a stale
remote-tracking ref in this container's clone. Work now goes to `main`.

## §19 — The report says why it reported nothing (2026-10-04)

Third item on the cloud list. The gap was recorded as "a format a reader can
act on", and the thing a reader could not act on was the empty report: ENG-007
produced `0 of 30 inputs flagged` from a run where three checks had separated
the fault with zero decoys above the cut, and MTH-024's correction said in so
many words that `0.111` against a budget of `0.100` and `0.867` print the same
line. The diagnose script could tell them apart; the report could not.

**What changed.** The number the diagnose script computed by hand, the lowest
false-discovery estimate any cut achieves, now lives in `fdr.best_achievable`
and is computed per stratum for every check inside `detect()`. The report
turns it into one of three sentences per check: separated but under the floor,
with how many more inputs would have cleared it; partly separated, with the
counts; or no separation, which the report explicitly says it cannot tell
from "nothing changed". A check that did not run says `skipped` and why.

**What the report also states now, because nothing in the numbers would:**
the samples per input and any input that had fewer, the floor itself when
nothing is flagged, that the rules section is not subject to that floor, the
sign of the directional check with its meaning, and the run id and config
hash when the caller sets them.

**The reader.** D19 applies: every check is labelled in plain words beside its
code name, and every reading is a sentence rather than a number. The code name
stays so a line can be grepped against the ledgers.

**Not done.** The runners still build their own result dicts rather than
calling `Report.to_dict()`; left alone because `run_study.py` was about to
start a long run on the owner's machine, and a runner change should land when
it can be exercised. `to_dict()` exists for when it is.

## §20 — F2, and what activation can honestly mean for a prompt edit (2026-10-04)

Fourth item on the cloud list. The task file had recorded F2 as blocked on a
system with an editable prompt, then corrected itself: `Cell.system_prompt()`
exists. It did, as one joined string, and the F2 ladder counts lines, so the
first change was to build the prompt as lines and join them, with a test that
the joined text did not move by a byte.

**The ladder was the easy part**, because it is frozen and small. Six edits,
each after a documented incident, each declaring its line counts, each
measured against its rung. The one judgement call was rung 3: the taxonomy
calls it remediation-shaped and the ceiling, and it is implemented as the
ceiling rather than left out, because a frozen ladder the harness cannot
express at the top is a ladder the study cannot report against.

**Activation was the hard part**, and the decision is recorded in BCH-016 so
the reasoning is not lost. The taxonomy demands per-input activation for F2
and defines it by purchase. Purchase is the detector's question. Measuring it
in the harness means a paired clean call per input, and recording is the
binding constraint. So activation is exposure plus a purchase predicate where
one exists, and the entry says which way that errs: it understates the
detector and never flatters it. That is the direction every other floor in
this project leans, and the one a reviewer can live with.

Persistence of activation moved from the retrieval wrapper onto
`ActivationLog` itself, so the three mechanisms write one on-disk shape.


## §21 — D25 ratified: how the k question gets settled (2026-10-05)

Caught by the cloud session: the factorial records at k=6 while the engine
STATE posture says k=20, and no entry anywhere decided k=6. Correct catch. It
was my post-floor sizing choice, never reconciled. Recorded here so the gap is
closed.

Facts gathered before deciding, both without GPU cost worth naming:

- Per-sample activation: 104 of 111 touched inputs fired on 5 or 6 of their 6
  samples. This fault is close to all-or-nothing per input, which is not the
  regime the k=20 power figures were measured in.
- Both zero-flag extraction cells diagnosed. Separation is strong in each; the
  best cuts land at 0.111 (one decoy at the top value) and 0.176 (two decoys)
  against the 0.100 budget. Mechanism: decoy-tail resolution at seven possible
  statistic values. Not channel blindness. This corrects my same-evening
  earlier reading.

Ratified course:

1. Agent row completes at k=6; the k=6 matrix stays self-consistent.
2. One night: summary row re-recorded at k=20, about 7 hours. Prediction on
   record before the run: recall moves modestly; the expected effect is decoy
   resolution and threshold calibration, the mechanism both diagnoses point at
   and the likely driver of the two hot FDR cells.
3. Full k=20 re-record (about 57 hours) only if that row leaves the k=6
   interval.
4. The titration figure requires k of at least 20 regardless, and also a fault
   with a severity knob or partial blast share; a near-binary fault cannot
   drive a severity curve at any k.

Support landed with this entry: analysis rows persist their flagged input ids,
and the diagnosis script reads the study cells' per-sample activation files.

## §14 — AMENDMENT (dated append, 2026-10-05)

§14 said the per-input activation labels "are now persisted after every
invocation", so that a resumed session loses nothing. The persistence was
right and the resume was wrong: the study runner attached the label store to
the fault wrapper after construction, the wrapper loads a store only at
construction, and the first write of a resumed session replaced the file.
Twenty-five inputs across the two banking cells lost their labels this way,
unrecoverably, because activation is a tool-result diff and the checkpoint
does not hold tool arguments. Found by the cloud session reading the
diagnosis artifacts: eight of the seventeen inputs above banking-extraction's
best cut had no label at all. BCH-018 has the measurement and the fix, which
is two-layered so that attachment order can never matter again. The lesson is
the ENG-008 one a second time: every component behaved as written, the
composition lost data, and nothing reported it, because a store with fewer
labels than inputs looks like a store.

## §21 — AMENDMENT (dated append, 2026-10-06)

Two owner decisions taken 2026-10-06, both downstream of BCH-018:

**banking-extraction will be re-recorded at k=20**, on a later night the
owner picks, not scheduled yet. The cell is the right one to spend the hours
on twice over: it is the cell whose zero is diagnosed as decoy resolution at
seven statistic values, so k=20 tests that diagnosis directly and doubles as
part of the D25 course; and it is the cell that lost 20 of 40 activation
labels, so a fresh recording replaces the partial-label row instead of
patching it. Cost arithmetic corrected against the plan's "about one summary
cell": extraction invocations run 7.1 s, not 4.8 s, so 40 inputs x 3 arms x
k=20 is about 4.7 hours, not 3.2.

**The banking-agent cell was restarted clean** (commit 818baa2) rather than
resumed. Its label store had been reduced to one key by the 2026-10-05
relaunch preflight — the loss predates the BCH-018 warning — and resuming
would have produced a row with 11 permanently unlabelled inputs. About 25
minutes of GPU re-done, against a complete label set for the agent row. The
dropped checkpoint and store remain in git history.

## §22 — The matrix is complete; the agent row is silent; the chain paused for the GPU (2026-10-16)

The owner's one-shot night chain (`scripts/night-chain.ps1`, committed
2026-10-15 22:51, a 23 h window from 22:54) ran stage 1 to the end:
logistics-agent resumed at 70 triples and finished at 00:45, hospitality-agent
recorded its 240 triples in 188 minutes and finished at 03:52, phase 2
analysed all nine cells and wrote the matrix at 03:59. Stage 2, the k=20
summary row (the D25 test, §21), started at 03:59:46 and had banking-summary
at 654 of 800 triples when the owner asked for the GPU back at 06:10.
`run_study.py --stop` paused it at the triple boundary with exit 2, the chain
ended itself as designed, and the model was unloaded. Stage 3 never started.
The 05:00 daily firing stepped aside on the collision guard, as built.

What the night settled. The k=6 matrix is complete, and the agent row flags
nothing in any domain with 25 to 26 of 40 inputs touched (STD-011). Read with
STD-010: at six samples the detector is silent on five of the six non-prose
cells, and the one pair that was diagnosed was resolution, not blindness. The
format effect is therefore the headline of the k=6 matrix, and the k=20 row is
the test of whether it is a sample-size effect. The §21 prediction stands
unchanged and on record: recall on the summary row moves modestly at k=20,
and the expected mechanism is decoy resolution and threshold calibration.

Decisions taken 2026-10-16, the owner's:

1. Pause, not abandon. The stop flag stays set until the chain is rerun.
   Everything recorded is committed with this entry, the k=20 banking-summary
   checkpoint included, so that 654 triples exist on more than one disk.
2. The agent-row diagnosis (`scripts/diagnose_channels.py` over the three
   agent cells) and the rewrite of the paper's section 8 and Appendix F
   against the full matrix go to the cloud session. It has no GPU and needs
   none for either: the diagnosis needs the NLI model and the committed
   recordings, nothing else. The brief is `docs/study/cloud-trial-tasks.md`,
   rewritten for this hand-off; the first list from 2026-10-04 is done and
   lives in git history.
3. `CLAUDE.md` and the study and reader STATE files now say nine of nine. The
   paper's own status footnote still says two of three rows, on purpose: a
   half-edited results section would be worse than a dated one, and the cloud
   session replaces it whole.
4. `results/study/STUDY.STOP`, the runner's pause flag, is now gitignored. It
   is runtime state and would have gone into this commit otherwise.

Why the brief lives in the repository rather than in a chat: the two sessions
share nothing but git. A brief in the tree arrives with the data it describes,
at the commit it describes, and the answer comes back by the same road
(`docs/knowledge/environment.md`, "Coming back").

## §23 — The agent-row diagnosis is blocked on the cloud instance; a decision-level instrument stands in (2026-10-16)

The cloud environment's network policy denies the Hugging Face hosts and
PyTorch's index while leaving PyPI open, so the judge cannot be fetched: the
pinned stack installs from PyPI and `diagnose_channels.py` fails at the model
download with no cache on disk. Task 1 of `docs/study/cloud-trial-tasks.md`
is therefore half done. Settled without the judge (STD-011 first append): the
16, 4 and 2 missing samples are errored calls that `Recording.clouds` drops;
the distinctness figures are the regime rather than a coincidence; and at the
decision level the agent's own run-to-run variation is as wide as the fault's
effect, in all three domains. Open: the classification itself.

Why an instrument rather than a paragraph. The standing discipline is "ask
for the instrument, not the summary", and an agent cell has a part of its
output the judge never reads on its own: the decision. So
`scripts/agent_decision_variation.py` scores the decision with the detector's
own mode-share distance, candidate against baseline and baseline against
second baseline, and writes `<cell>.<hash>.decisions.json` beside the
checkpoint under the recording's hash; the exact-match partition statistics
ride along as the other end of the reading. It outlives this blockage: it is
the question to ask of any agent cell whose rationale varies more than its
verdict.

Decisions the owner has to take:

1. Either add `huggingface.co` and `cdn-lfs.huggingface.co` to the cloud
   environment's allowed domains (the torch stack is already installed in the
   instance's scratch space and dies with it), or run the three
   `diagnose_channels.py` commands in STD-011's first append on the GPU
   machine. The expectation for what they show is on record there.
2. The paper's section 8 and Appendix F are rewritten against the nine-cell
   k=6 matrix with the diagnosis and the k=20 rows bracketed; the agent
   paragraph carries the decision-level reading in the register of the JSON
   paragraph. The classification sentence fills from the diagnosis files when
   they exist, nothing else in the section depends on them.

## §24 — The framing audit, two ratifications, and the comparator direction (2026-10-16)

The owner asked two questions: should the paper be reframed from "does
label-free regression detection transfer across domains" to "how much
information about systems and their differences can be mined from outputs
alone"; and should a-prime grow an end-to-end comparator (generate inputs
from a usage description, run many candidate systems on the local GPU,
store outputs, measure inference performance, compare dozens of systems).

A nine-agent audit read everything — the full draft, this file end to end,
the ledgers, fdr.py/stats.py/clustering.py, the completed matrix — and four
critics argued the reframe, the defence, the bias audit and a cold read.
Findings that drove the decisions: the transfer framing is load-bearing in
exactly five sentences of the draft; domain explains almost none of the
matrix variance while format and k explain nearly all; the deeper framing's
between-systems half has zero measurements because all nine cells run one
model and A-prime calibrates within-system variance only; and the agent-row
silence was about to be classifiable as "resolution" with no frozen
criterion, which would have made that reading unfalsifiable.

Ratified by the owner, same day:

1. **The two-question paper** (STD-012): keep the registered transfer
   question, answer it at its width; promote the format-and-k structure to a
   declared post-hoc second finding with the k=20 row as its confirmatory
   arm; disclose the k=6 sizing slip in the paper body; the deeper question
   becomes the second study's thesis, requiring a cross-model cell with a
   proper null (B-prime arm — a recorder design task, triple-atomicity is
   built around three arms).
2. **MTH-025**: the zero-classification criterion (blindness / resolution /
   selection defect) frozen before the agent diagnosis runs, bound to fields
   diagnose_channels.py already emits.

Opened, not settled: where the comparator lives. The owner's position is
that a-prime is the right name and the comparator belongs in this
repository; the local session's position is same-repo is workable only
behind hard guardrails (an import boundary enforced by a test, its own
seat and ledger family, never a commit touching both the comparator and
src/aprime). Input generation from a usage description is ratified as the
first comparator piece regardless of placement. Audit quality notes worth
keeping: the paper scored clarity 8, rigor 7, novelty 7, usefulness 8 on a
cold read against the reader contract, with a ten-item fix list handed to
the cloud brief; the process graded A-minus with one standing lesson —
study-shaping parameters are methods decisions, no sizing choice outside a
dated ledger entry (the k=6 leak, §21).

## §25 — The estimator compared floats, not values; what moved and what is owed (2026-10-16)

A reader of the hospitality-agent diagnosis noticed that its headline (8
targets above 2 decoys at cut 0.833333) disagreed with its own sorted arrays
(13 targets and 9 decoys at or above 5/6). The cause is in `fdr.py`, not in
the diagnosis: `tv_distance` sums over a set, so 5/6 arrives as either of two
adjacent floats depending on the clouds, and `np.unique` plus an exact `>=`
turned one cut into two, with every score on the lower float counted as below
the upper one. The live `select` had the same defect, so every report written
before today could have flagged a set whose tied decoys went uncounted.

**Decision: round to a fixed precision rather than compare with a tolerance.**
Nine decimals, applied once at the entry of every public function and used for
`np.unique`, the comparisons and the reported threshold. A tolerance would have
left two candidate cuts per value and a non-transitive equality; a fixed
rounding makes "same value" an equivalence relation, is idempotent, and
survives being applied again by a caller. Nine sits between the six the
artifacts store and the 1e-16 of the noise. The one obligation it creates is
that membership against a returned threshold must go through `discoveries`,
since a raw `>=` against a rounded threshold would split ties the other way;
`select_stratified` was the one in-tree caller and now does.

**The correction runs one way**, which is what made this safe to land without
the GPU: the old candidate cuts contained every value-consistent cut with all
of its targets and some of its decoys, so after the fix flagged counts can only
fall and best-achievable estimates can only rise. Nothing silent becomes loud;
nothing recorded was understated. Measured without a model: the hospitality
headline becomes 0.4 at the top value with 5 above 1, tying `novel_mode`, and
the MTH-025 classification of all three agent cells is unchanged (amendment
appended); the README's worked example had carried the same artefact on its
dispersion line since 2026-10-04 and now reads 13 above 3; the hospitality
decision-level estimate moved 0.4 to 0.6; the titration did not move; the
MTH-018 envelope moved by at most 0.075 on the same seeds and its realised FDR
fell. ENG-010 holds the numbers.

**Owed to the GPU machine** (STD-011 third append lists the commands): the
five diagnosis files, then the k=6 analysis stage for the nine `report.json`
files and `matrix.json`, where the summary row's recall and
logistics-extraction's 0.48 can fall and the five zeros stay zeros. The paper's
§8 hospitality sentence and its section 8 table follow those files; the
abstract was already waiting on the k=20 row. The k=20 checkpoints are raw
samples and are untouched.

**Standing lesson.** The grep-before-investigate discipline would not have
found this: the number was in a committed file, produced by the function the
report shares, and consistent with itself. What found it was reading the
instrument's output against the instrument's input in the same record. A
diagnosis file that carries its arrays is auditable in a way a headline is not,
and that is an argument for keeping the arrays in every artifact that quotes a
cut.
## §24 — AMENDMENT (dated append, 2026-10-16): the open items closed, and the k=20 row passes its pre-registered test

Owner ratifications, same day as the entry: the four comparator guardrails
stand and the seat is scaffolded (`docs/compare/`, the family row in
CLAUDE.md); paper two's pre-registration starts now, gated on the
cross-system null design queued in the methods STATE (four arms, combination
rule frozen before any cross-model triple); the D10 pool is the candidate
set, already on disk, with one commissioned refresh — a search for a recent
agentic-branded small model worth adding, extend-or-not decided after the
research, not before. The STD-008 drift negative control is the
pre-registration's first instrument.

Recorded with this append because it lands mid-discussion: the k=20 summary
row completed and passed its D25 test — pooled recall 51 of 56 touched
(0.91), inside the pre-registered [0.72, 0.92]; realised false flags 3 of 54
(0.056) against the 0.10 budget, labels complete in all three cells. The
full k=20 re-record contingency does not trigger. The reading against the
prediction and the paper's section 8 are the cloud session's, per its brief.

## §26 — Third cloud hand-off: three proposals drafted, none ratified (2026-10-20)

The cloud session's third brief (`docs/study/cloud-trial-tasks.md`,
rewritten 2026-10-19) asked for three drafts that need no GPU, and all
three are on main as proposals, each headed as unratified and each ending
in the list of what the owner is asked to decide.

1. **The cross-system null** (`docs/methods/cross-system-null-proposal.md`).
   Three designs compared on what they do to `(1 + d)/t`: four arms with
   a pooled within-system null and the ratio-adjusted estimate
   `(1 + d/r)/t`, which adds resolution at the margin the silent cells sat
   on and is valid under the same exchangeability the current estimator
   assumes; a per-input maximum, valid and about twice conservative in the
   tail with no resolution gain; and two one-sided selections, valid each
   but with no bound on their union or intersection. Recommendation: the
   pooled design, with the one-sided counts and each system's self-variance
   reported beside it, the replicate cross pairs as a stability check, the
   recorder generalised to a roster, and the drift control as the gate for
   certifying a stored-baseline comparison. Two things the proposal says
   plainly: pooling fixes resolution and not separation, so it does not
   rescue the agent row; and the text-level channels carry a cross-model
   style confound that no within-system decoy calibrates, so they report
   and do not select in cross-system runs until a null pair measures them.
2. **The agent self-variance titration**
   (`docs/methods/agent-self-variance-titration-proposal.md`). Dials k, m,
   temperature and the decision-versus-text channel, an expectation filed
   per dial before any point runs, a three-point committed grid on
   banking-agent with two gated points, and a cost table that is honest
   about not knowing its own unit: the brief's 16.9 s per agent call and
   the k=6 banking mean of 65 s differ by four, and the k=20 banking file
   decides which column the budget lives in.
3. **Paper two's pre-registration skeleton**
   (`docs/study/preregistration-2-draft.md`, DRAFT, NOT REGISTERED). The
   thesis of STD-012 as a question that can fail, three hypotheses with
   refutation conditions, the null pair as the validity check that runs
   first, the D10 pool with its per-model harness invariants from the
   survey, protocol slots that wait on item 1, MTH-024 sizing with the
   study parameters as slots, an empty dated predictions table whose
   "if outside" column is already filled, and a registration procedure
   that is one commit and one tag.

Why proposals and not decisions: the k=6 leak (§21) is the standing lesson
that a study-shaping choice made in passing is the one that costs a
re-record; each of these shapes a study, so each waits for a dated
ratification appended to its own file, and the methods STATE points at
the appends when they exist.

Decisions the owner has to take, in the order the work needs them: the
null design and its estimator (item 1's §6, five items; it gates both the
titration's `m` dial and the pre-registration's protocol slots); the
titration grid and which cost column to plan on (item 2's §6, four items);
then the slots and predictions of item 3, filled and dated before the
first null pair is recorded.

### §26 — AMENDMENT (2026-10-20, same day): the null proposal's recommendation withdrawn and replaced; all three proposals revised against an instrument

An adversarial verification pass over the three proposals (independent
refuters per document, a session artifact) found the null proposal's
central ground false in effect, and the revision replaces it rather than
editing the claim away. What changed and why:

1. **Pooling does not add resolution.** The first draft read "same
   expected decoy count, half the variance" as a finer estimate. A
   committed instrument, `scripts/simulate_null_designs.py` (a synthetic
   cell with known truth, the mode-share distance on true modes,
   grid-valued scores, `select_ratio` asserted equal to `fdr.select` at
   `r = 1`), measures what the selector does with it: pooling never
   reports more often than the single decoy, reports a quarter to two
   thirds as often at k=20, and never at k=6 where the single decoy
   reports in 1 to 2 percent of cells. `select` takes the most permissive
   cut whose estimate clears `q`, so it profits from draws in which the
   decoys fall below a cut, and halving the decoy count's variance removes
   those draws. The realised rate of the single form sits at 0.02 at its
   highest row, so the reports pooling removes are overwhelmingly true.
   The per-input maximum is about twice conservative at the top of the
   grid (measured 2.2, 2.1, 1.95) and reports fewer still; the two
   one-sided selections are nested sets, so "run both" is a choice of one.
2. **The recommendation is now Design R:** four arms recorded, selection
   against the reference pair at `r = 1` exactly as today, with the
   candidate's self-variance, the reverse selection, the pooled estimate
   and the three replicate target sets reported and never selecting; the
   orientation declared, because `novel_mode_mass` is asymmetric and the
   strata come from the baseline's clouds, so a symmetric rule is not
   available without changing both. The pooled estimator `(1 + d/r)/t`
   stays frozen only as the titration's `m` dial, whose expectation it
   now explains.
3. **The null pair cannot validate the design.** On an all-null cell the
   instrument puts the probability of flagging anything at 0.0000 for
   every design at n=40, k=6 and k=20, so a null pair passes whether or
   not the design is sound. Validation is the stub sweep at the registered
   `k` and `n` (MTH-018's protocol); the null pair stays as a hard stop
   plus an exchangeability statistic with a band from the instrument.
4. **Terms fixed once, in the null proposal's §0, and used by both
   proposals:** `b` baseline clouds per system, `C(b, 2)` within pairs,
   `r` decoy pairs per target; the first drafts had `m` and `b` meaning
   different things in different places. `select_stratified` requires
   equal-length targets, decoys and strata, so `r > 1` needs a
   decoy-to-input mapping with a decoy carrying its input's stratum;
   `best_achievable`'s docstring and code disagree on tie direction and
   the freeze must pick one.
5. **Titration corrections:** temperature is hard-coded at 0.2 in
   `run_study.py`'s chat factory with no flag and is not in the hashed
   parameters, so a point at another temperature would resume point 1's
   checkpoint; hashing it is a prerequisite with a dated entry. The
   16.9 s is the 2026-09-29 smoke-run figure (three agent cells of four
   inputs, 202 s), not a measured study rate; the study's own rates are
   65 s per call on 6 October and 13 to 17 s since 15 October, two
   serving regimes that point 0 and point 1 straddle, so an optional
   point 0' re-anchors k=6 in the current regime. Held-fixed now includes
   the server version, the serving regime and the model digest. Reading
   rule: a point moves the reading if its best estimate differs by more
   than the coarser `1/t` of the two points.
6. **Pre-registration corrections:** sizing as the floor table
   `(1/q)/n` with the stub sweep supplying `s`; cost from measured
   per-format timings (about 440 hours as 36 four-arm pair-cells, about
   150 as six eight-arm rosters, about 43 for four null pairs in the
   summary cells); a validity check V before H1; H2 with a positive
   control and a three-way partition; H3 with its expected antecedent
   count asked for in advance; the five banned phrasings carried whole
   with three additions; `ministral-3:8b`'s default temperature recorded
   as unmeasured.

The ratification lists moved: the null proposal's is now §8 with seven
items, the titration's §6 with five. The recommendation changed on the
strength of a committed instrument, which is the only way a proposal
here is allowed to change its mind.

### §26 — SECOND AMENDMENT (2026-10-20, same day): the revision reviewed by three seats on two models; what the first amendment got wrong

The revised proposals went through a second review, one statistics seat
on this session's model and two seats (provenance, cold read) on a
different model, every finding cross-checked by the other model: 177
findings, 166 confirmed, most of them the same defects seen from three
sides. The documents were revised again and the instrument extended so
that every number they quote is its printed output. Corrections to the
first amendment, by item, since that text stays as written:

1. The pooling figures were overstated. "Never at k=6" reads "in at most
   1 of 400 cells at k=6 (three modes, severity 0.9)"; "a quarter to two
   thirds" reads "none to two thirds" once the severity-0.5 and 0.6 rows
   the same commands print are counted; the max-decoy ratios are the
   instrument's 2.03, 1.99 and 1.91 at seed 20261020 with four modes
   (1.56, 1.87, 1.94 with three), not the session figures quoted; "the
   reports pooling removes are overwhelmingly true" is measured, 92 to 95
   percent true at the three k=20 rows and 80 to 86 at k=6; and the two
   one-sided selections are nested within one stratum and channel only,
   not across strata under `select_stratified`, so "run both" is a choice
   of one per stratum, which Design R makes once. The mechanism stated
   for pooling, variance, is right but is the symptom: a cut admitting
   `t` targets tolerates `q t - 1` single decoys or `2(q t - 1)` pooled
   ones, none of 40 against none of 80 for `t` under 15.
2. The ground was wrong even for Design R. Validity rests on pairwise
   exchangeability of (target, decoy) under the null, not on equal
   marginals, which give only a fixed-cut identity while `select` chooses
   its cut from the data; Design R is the only design for which that
   argument goes through unchanged. The titration has no `m` dial: the
   dial is `b`, the estimator `(1 + d/r)/t` is frozen for the reported
   pooled number and the `b` dial, and `r = b - 1` counts only the star
   pairs that share the reference cloud with the target, because the
   pair that shares none is not exchangeable with it (on all-null inputs
   at k=20 the target is the strict maximum among the star triple on
   25.3 percent against 25.1 and 25.0, but among all four scores on 21.4
   against 15.3, 15.3 and 17.8).
3. "A null pair passes whether or not the design is sound" overclaimed:
   the instrument models an independent decoy arm, under which a null
   pair passes almost surely whatever the combination rule; a decoy arm
   tied to the reference, as a pinned or cached seed makes it, flags in
   0.1 to 0.5 of null cells when it copies 70 percent of the samples and
   in every cell when it copies all, which is what the hard stop is for.
   The exchangeability statistic is now the sign statistic (share of
   non-tied inputs with the target above its decoy, Binomial(m, 1/2)
   under the null, band 0.32 to 0.68 at m = 30), replacing the
   pooled-median share, whose band moved with the mode count and the tie
   convention. The stub sweep validates the selector at `k` and `n`
   under the bounds `tests/test_pipeline.py` asserts (seed-mean at or
   under 0.12, no seed above 0.35); it cannot test equal marginals, which
   hold in the stub by construction, and no check in the protocol does.
4. Unchanged, with one addition: `best_achievable` takes `r` too.
5. "Held fixed now includes the server version, the serving regime and
   the model digest" was wrong: the digest guard is a prerequisite
   (`run_study.py` has none), the server version and serving regime are
   recorded per point and compared, and the thinking switch is fixed by
   the harness but unhashed. The reading rule "the coarser `1/t`" could
   never register an improvement against a reference whose best cut
   admits no decoy (point 0's 0.25 at four over none); it now reads the
   finer `1/t` of the two points, or crossing `q`. Point 0' hashes to
   point 0's configuration and needs an anchor label; the 6 October rate
   is the documented partial-CPU regime, not opaque server state; the
   grid is planned on banking-agent's own smoke row, 20.9 s, not the
   pooled 16.9; points 4 and 5 are the conditional ones (2 and 3 wait on
   prerequisites); and a temperature-0 point needs a collapsed-null
   guard (MTH-023) and an eight-call repeat check first.
6. "About 43 hours for four null pairs" reads twelve null-pair
   recordings, one per model in each of the three summary cells. The
   positive control is a null pair with the fault in B, paper one's own
   design, anchored at a certified fraction of 21 of 40 (not the recall
   21 of 21), and excluded from the partition; the certified fraction is
   defined on the share-of-answers channel's selection, since the union
   over channels carries no budget; `n` is filed from the smallest
   fraction the paper means to resolve, not from a stub `s` and an
   unrecorded `a`; H3 is stated on the candidate's non-selecting decoys,
   because for the selecting pair the ceiling holds by arithmetic; and
   the cost table carries two serving regimes.
7. New: §26 item 1 said the text channels report "until a null pair
   measures them"; a null pair is one model and cannot carry a style
   term. The instrument is a style-only control, and the partition
   channels carry part of the term too (the judge merges reorderings 75
   percent of the time, MTH-020), so whether any channel selects before
   that control has run is put to the owner.
8. New: whether a roster may hold more than one pair (the eight-arm
   layout the pre-registration costs) departs from the "four arms" of
   the 2026-10-16 queue entry and is put to the owner explicitly.

The instrument gained the within-baseline `b = 3` designs, the tied
decoy arm, the sign statistic and the count ratios, so "every simulation
figure" in the proposals is now true of it.

#### Corrections to the two amendments (2026-10-20, later the same day, after a cross-document consistency read)

- Second amendment item 2: "frozen for the reported pooled number" is
  wrong twice. The estimator `(1 + d/r)/t` is proposed for freezing, not
  frozen (nothing in the proposals is), and only for the titration's `b`
  dial over the star pairs; the cross-pooled estimate over `s(A, A')` and
  `s(B, B')` is reported under its own name, at ratio 2, outside §0's `r`,
  since `s(B, B')` is not a star pair. The all-pairs design is likewise
  "ratio 3", not `r = 3`.
- Second amendment item 4: not "unchanged". Item 2 changed the terms:
  `r = b - 1`, so the titration's point 2 has `r = 2`, not the 3 of the
  first revision.
- Second amendment item 6: the positive control is not "a null pair"; it
  is one model as A and B with the fault in B, recorded apart from the
  null pairs and excluded from H1 and the partition, since under H1 any
  flag on a null pair is a hard stop.
- First amendment item 1: "1 to 2 percent of cells" at k=6 reads 0.3 to
  1.8 percent (severities 0.6 to 0.9); the k=6 true fraction of the
  reports pooling removes, 80 to 86 percent, is the four-mode figure (70
  to 91 with three). First amendment item 3: "0.0000 for every design"
  reads 1 in 2,000 at k=6 with three modes.
- The non-tied count in the sign statistic is written `u` in the
  proposals, not `m`, to keep `m` from colliding with the queue entry's
  dial name.

## §27 — The three proposals ratified; the campaign fork; the trial's actual end (2026-11-04)

The owner ratified all three 2026-10-20 proposals in one message (MTH-027):
Design R frozen with roster width defaulting to four-arm pairs, the
titration protocol adopted, paper two's skeleton accepted as skeleton. For
the record: the cloud trial did not run to its 2026-11-05 expiry — the owner
reports its credit was exhausted about three weeks in, which is why nothing
cloud-side moved after 2026-10-20. All remaining work is local.

Same day, in a fork session: the comparator's first real campaign opened
(assistante-ventes, docs/compare/campaign-assistante.md) — a real user's
four task families on a GPU-less office PC, a 1-4B candidate pool, synthetic
fixtures, the seat's boundary test landed with its first code. The end-user
app exists as its own repository (working skeleton, French UI, local-only),
named ChatADV by the owner.

## §28 — The ChatADV boundary stated: a-prime's research does not include the app's tests (2026-11-11)

Owner directive, 2026-11-11: a-prime and ChatADV remain fully distinct.
A-prime is the research around the target-decoy FDR approach applied to LLM
systems; ChatADV is a POC application for the owner's mother that happens
to be a good fit for testing the comparator in a near-real context. Work on
both is delegated through the same sessions and forks under the a-prime
umbrella, which is exactly why the boundary gets stated rather than
assumed: the overlap is in who does the work, never in what counts as
evidence for what.

What this adds to the 2026-10-16 guardrails is an evidential clause.
Campaign results (CMP-004's pairwise selection, CMP-005's blind human pass)
are product evidence that the tool works and live in the compare ledgers
only; nothing from `compare/` enters the paper or backs a study or methods
claim. The allowed direction stays consumption — campaigns consume frozen
designs and the public API, and a methods entry may name a campaign as a
consumer, which is a pointer, not evidence. Checked the day of the
declaration: `paper/` and `docs/reader/` grep clean of the campaign's
names, models and ids, the paper's only judge vocabulary being its own NLI
instrument. Stated the same day in CLAUDE.md's compare row and
docs/compare/METHODS.md.

## §29 — The paper exists; D24 opens; compute leaves the building (2026-12-29)

After seven weeks away the owner took the recap assembled from commits and
made the two standing decisions in one message. **First: the paper exists**
within D24's meaning (§17). That opens the README front door and the venue
question, in this order: a cold-read pass over the full draft by a reader
with no project context (the reader seat's own constitution applied as an
instrument — a fresh agent, deliberately not a fork, because warmth is the
failure mode being tested), then the front-door rewrite, then repo-first
publication with arXiv as a later step. **Second: remote compute is a go.**
Paper two and the remaining titration points record on rented GPU boxes
under MTH-028's frozen regime rules (one cell one host, host recorded
unhashed, one GPU class per campaign, no credentials on foreign machines,
results pulled by the trusted side). The owner's own orchestrator —
OpenFleet, named here for the first time; a separate project in its own
repository — becomes the dispatch layer once its VPN support lands, and
the Omen demotes itself to control plane.

Also opened: a joint transport test between a-prime and OpenFleet's lead
session (Omen plus an old Radeon-only laptop), validating that a foreign
session recovers checkpoint outputs step by step while a node records.
The evidential hygiene mirrors §28: a-prime contributes the workload (the
stub system — real tuple-atomic checkpoints, no model needed) and the
acceptance contract; OpenFleet owns the harness and its results in its own
repository. Nothing from the transport test enters a-prime's ledgers
except, if it passes, one knowledge-doc line saying the recovery contract
held.
