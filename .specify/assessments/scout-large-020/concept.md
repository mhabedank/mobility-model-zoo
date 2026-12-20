# Concept: scout-large 0.2.0

- **Slug**: scout-large-020
- **Created**: 2026-12-20
- **Recommended option**: B, a slim 0.2.0 in four steps with two gates

## Options

| | A: thresholds only | **B: slim, in steps** | C: as planned | D: pause |
|---|---|---|---|---|
| Faster to the list (goal 1) | a little, untested | yes, tested before the expensive part | untested until the end | no |
| Short texts (goal 2) | fewer empty results, same blind spots | in benchmark and training | benchmark at best | no |
| What the concept needs per need (goal 3) | no | situation, solution or need | all ten fields | no |
| Labels without Claude's guideline (goal 4) | no | yes | yes | no |
| Less cumbersome | yes, with one command | yes, first step | not planned | no |
| Appetite | small (days) | medium (weeks) | large (months) | none |

### Option A — Thresholds only

- **Sketch**: 0.1.3 stays as it is. The user can set the two thresholds, the score of every sentence is documented, and one command turns many texts into one list with quote, score and source, best sentences first. No training.
- **Appetite**: small (days).
- **Trade-offs**: helps at once with "often empty" and "too cumbersome". Does nothing about passages the model scores low because it never saw such language. The project can offer the setting but may not recommend a value, because that needs references Principle XI permits. The Claude-written guideline stays behind the model, and sentence splitting stays broken, because both need training.
- **Rabbit holes**: finding "the right threshold" without a reference; growing the command into an app.

### Option B — Slim 0.2.0 in four steps

- **Sketch**: start with what helps now and measure before anything expensive starts. Keep the clean rebuild, bring short texts in, and leave out what the concept does not need.

  | Step | What happens | Costs | Stop if |
  |---|---|---|---|
  | **1. Useful now** | option A, for 0.1.x | days, no training | – |
  | **2. Stopwatch** | on the next real question the owner writes down the time per part: getting texts, finding passages, writing down, sorting. If step 1 is done, the ranked list of 0.1.x runs beside it | the owner's day, which the question costs anyway | **finding passages takes less than half of the time**: then no finder can halve the total, and 0.2.0 ends here |
  | **3. Agreement pilot** | the paused spec 025, smaller: short and long texts, no links | at most about EUR 2 and 4 GPU hours per reference for the pilot itself; before it the sources, the open defect T034a and the source class | **relevance or items miss their threshold twice**, as the plan already says |
  | **4. Training and release** | training labels with short texts in them, retrained control against the new head, sentence splitting fixed, card, release | weeks | the new version does not beat 0.1.3 on the new benchmark in both languages |

  Steps 2 and 3 do not wait for each other. Step 4 starts only when both have passed.
- **Appetite**: medium (weeks), with most of it in step 4, after both gates.
- **Trade-offs**: wins an early answer, an early benefit and a smaller labeling job. Gives up links between needs, and the claim to serve ODI. The result is measured on citizen contributions, not on app reviews, and the card has to say so.
- **Rabbit holes**:
  - **Almost every citizen contribution states a need.** Kappa for relevance becomes unstable when nearly all texts are relevant, and relevance can stop the whole pilot. Short texts without a need must be in the sample on purpose.
  - **German long texts** stay scarce: 111 chunks from `pilot-v2` and two papers in the index. Enough for pilot and holdout, not for more.
  - **English short texts** are not settled; two sources are to be checked.
  - Short texts need their own way into the corpus, without the length limit and the four topic words.

### Option C — 0.2.0 as planned

- **Sketch**: the nine phases of the roadmap with all ten fields, three labeling passes, a head for links, soft labels from a second teacher and up to three candidates.
- **Appetite**: large (months).
- **Trade-offs**: everything is in one version and nothing has to be added later. But the fields for ODI serve a method that is on hold, the owner sees the first benefit at the very end, and short texts are not in the plan. German sources for the benchmark are missing here too.
- **Rabbit holes**: three link fields with rare cases and their own sample; agreement on ten fields in two languages; the head for links; the cairn side of the new format.

### Option D — Pause until the process was run by hand

- **Sketch**: spec 025 stays paused. The owner runs the process of the concept once by hand, with the time per step, and decides then.
- **Appetite**: none now.
- **Trade-offs**: exactly what the concept asks for, and no effort is lost. But the agreement pilot answers a different open question, costs almost nothing, and is needed for the clean rebuild anyway. And "often empty" and "too cumbersome" stay although they can be fixed in days.
- **Rabbit holes**: no date; the run never happens because nobody waits for it.

## Recommendation

**Option B.** It takes the stopwatch from D, the quick help from A and the clean rebuild from C, and it puts the two cheapest tests before the expensive part.

- Goal 1 and the measure "time to the list": step 2 gives the baseline, and it can end the project for the price of a stopwatch.
- Goal 2: studies on user feedback show that models do worse on text types they were not trained on. Short texts therefore go into the training data, not only into the benchmark.
- Goal 3: the two fields the concept needs are in. The rest is measured where that costs nothing, or left out.
- Goal 4: guideline v3 with its approval stays as it is, byte for byte. Nothing has to be approved again.

**Before or after a model for "supports or contradicts a hypothesis"?** Before. The owner named finding needs as the bottleneck, guideline and code for it exist, and a passage has to be found before it can speak for or against anything. For the other idea, existing small models should be measured first. If the stopwatch shows that finding is not the slow part, the order turns around.

### What this answers

**Texts.** In scope: short texts of users and citizens (reviews, forum posts, contributions) and long texts (reports, papers, transcripts), reported separately. Out: conversation notes as a text type of their own. App reviews and Reddit are read by the user but do not enter benchmark or training.

**Fields.**

| Field | Decision |
|---|---|
| `situation`, `states_solution` | **in**: the concept needs them |
| `executor_role`, `improve` | **measured in the pilot, in if they pass**: they cost no extra pass. `improve` gives a theme per need, `executor_role` helps with long texts |
| `mode`, `language` | **by code**, no model. The pilot labels show how good a word list for `mode` is |
| `job_kind` | **not produced**: ODI only. The pilot labels it anyway, because it is part of the approved pass 2 |
| `actor_pair`, `means_end`, `order` | **not in 0.2.0**: no third pass, no link sample, no head for links. They can follow in a later version: guideline v3 already defines them, and their pass runs on finished items, so the first two passes need not be repeated. They would need labels, a head and a new model version |

This changes a decision of the owner of 2026-11-27, which confirmed all ten fields for 0.2.0.

**The two open decisions of spec 025.** 500 chunks per language are enough once the links are out: pilot, holdout and one extension of 100 each leave 200. The cap of EUR 25 stays; the references need at most about EUR 6 in total.

**The questions every model assessment must answer.**

- *Problem and user*: finding needs in German and English mobility texts; first user is the maintainer.
- *Reference*: a benchmark labeled by two model families that are not Claude, plus the owner's own marks for time and completeness.
- *Data, licence, usage class*: German citizen contributions under CC BY 4.0 with attribution; English still to be checked; existing training texts. With these the class stays as it is today (commercial use allowed). Texts under CC BY-SA or CC BY-NC stay out of training.
- *Hardware and budget*: as for the task today, 8 GB RAM, 4 vCPU, no GPU, at most 10 seconds and 4 GB for 9,000 characters. EUR 25 for the benchmark.
- *Riskiest assumption*: finding the passages is what takes the day. *Cheapest test*: the stopwatch of step 2. Limit, written down before looking: less than half of the total time means stop.
- *Second riskiest*: two models agree on what a need is in short texts. *Cheapest test*: the pilot of step 3.

### Requirement for step 4

Sentence splitting must handle dates ("am 05. Oktober"), abbreviations ("z. B.") and lines without punctuation. Training uses the same units, so this comes with the new model version, not before. Whether a text counts as empty must no longer depend on how many sentences it has.

## Out of Scope (for the recommended option)

- Links between needs, `job_kind`, anything only ODI asks for
- Merging, counting, ranking (`cairn-base`)
- A second teacher for soft labels
- Conversation notes as a text type of their own
- App reviews or Reddit as data of the project
- An application with a user interface
- A recommended threshold for 0.1.x
- Other backbones, distillation, INT8, more languages

## Assumptions to Validate

- Finding passages takes at least half of the time (step 2)
- The references agree on relevance and items in short texts (step 3)
- Citizen contributions are close enough to reviews and forum posts to help there. The benchmark cannot show this; the owner's own use can
- CC BY holds for the texts of the five CIMT processes; a short question to the authors settles it, and their data pass the usual checks (opt-out, personal data, attribution)
- An English source of short texts exists that is broad enough
- A few thousand training texts are enough. A study on a related task saw no gain beyond about 600 examples
