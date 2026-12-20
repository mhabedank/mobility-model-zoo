# Concept: scout-large 0.2.0

- **Slug**: scout-large-020
- **Created**: 2026-12-20
- **Recommended option**: B, a slim 0.2.0: first usable, then measured
- **Revised**: 2026-12-20, after the owner asked for local models and shorter rounds; again on 2026-12-20, when the owner decided to measure the time before any trial training

## Options

| | A: thresholds only | **B: slim, usable first** | C: as planned | D: pause |
|---|---|---|---|---|
| Faster to the list (goal 1) | a little, untested | yes; where the time goes is measured before any training | untested until the end | no |
| Short texts (goal 2) | fewer empty results, same blind spots | in benchmark and training | benchmark at best | no |
| What the concept needs per need (goal 3) | no | situation, solution or need | all ten fields | no |
| Labels without Claude's guideline (goal 4) | no | yes | yes | no |
| First usable result | days | days for the command; a new model within a week after the measurement, then a better one per round | months | none |
| Less cumbersome | yes, with one command | yes, first step | not planned | no |
| Cash | EUR 0 | EUR 0 until the release, then at most a few euros | up to EUR 25 and more | EUR 0 |
| Appetite | small (days) | medium (weeks) | large (months) | none |

### Option A — Thresholds only

- **Sketch**: 0.1.3 stays as it is. The user can set the two thresholds, the score of every sentence is documented, and one command turns many texts into one list with quote, score and source, best sentences first. No training.
- **Appetite**: small (days).
- **Trade-offs**: helps at once with "often empty" and "too cumbersome". Does nothing about passages the model scores low because it never saw such language. The project can offer the setting but may not recommend a value, because that needs references Principle XI permits. The Claude-written guideline stays behind the model, and sentence splitting stays broken, because both need training.
- **Rabbit holes**: finding "the right threshold" without a reference; growing the command into an app.

### Option B — Slim 0.2.0, usable first

- **Sketch**: turn the order around. First the owner measures where the time goes. If finding the passages is the slow part, they are asked whether a trial should start. With their go they get a trial model within days, use it on a real question and say what is wrong. The benchmark comes when the model has proved useful, and only then.

  | Step | What happens | Costs | Stop if |
  |---|---|---|---|
  | **1. Command and measurement** | *Command*: option A for 0.1.x: settable thresholds, documented scores, one command from many texts to one list. The trial model uses the same command. *Measurement*, at the same time: the owner works through one real question without a new model and writes down four times: getting texts, finding passages, writing down, merging and sorting | EUR 0, no training; one real question of the owner's time | **finding passages takes less than half of the time**: no finder can halve the total, so the question of a trial does not come up. The part that takes most of the time decides what comes next; if it is merging and sorting, `cairn-base` goes first |
  | **2. Trial rounds, at most three** | a technical spike: an open model on the project's own DGX Spark labels at most 800 texts per round with the approved guideline v3, short texts included; the existing architecture is trained on them. The owner uses the result on a real question and notes the same four times, to compare them with the measurement | **only with the owner's go**, which is asked for if finding takes at least half of the measured time; both preconditions below are met before any text is fetched. EUR 0; per round about a night of labeling and an hour of training | **after three rounds the owner does not want to use the model for the next real question** |
  | **3. Measure and release** | only after a go of its own: the smaller spec 025, final labels, the retrained control against the new head, sentence splitting, card, release | weeks; EUR 0 with local references, else at most about EUR 6 | **relevance or items miss their threshold twice**; or the new version does not beat 0.1.3 in both languages |

- **Why the measurement comes before the trial.** An earlier version took the time in the first trial round, while the new model was already helping. A good model makes finding fast, so its share of the time falls, and the rule would have stopped exactly the model that works.
- **How the measurement is done**: the owner does all four parts themselves, by their own reading and sorting. Claude takes no part at any point, because the result is a stop criterion and Principle XI rules Claude out for that; other AI assistants stay out too, so that the times mean one thing. Limit: in daily work the owner also uses an AI assistant, so finding probably looks slower here than it is. The measurement leans towards the trial, and a result just above half is a weak argument for it. The result never starts the trial by itself: it decides only whether the owner is asked. A small real question is enough, because the rule looks at shares.
- **How the trial is judged**: by the owner's own reading and stopwatch, never against the output of a chat assistant. Principle XI rules out such a comparison as a baseline or a stop criterion.
- **Before any text is fetched for the trial** (Principle VI applies to a spike in full):
  - *On record for the CIMT texts*: origin, licence, a source class of its own with a legitimate-interest assessment, opt-out check, removal of personal data, retention. Until the authors answer, the stricter reading counts: CC BY-SA 4.0. That does not block the trial. Both licences allow use and adaptation, and share-alike binds only what is passed on; a trial model never is. The question must be settled before step 3.
  - *Sources divided*: the code treats every source a spike took texts from as spike data and bars it from the training of a released model. So it is written down first which sources the trial may use and which are kept for training and benchmark in step 3. There is room for it: 87 sources behind the stored texts (18 German) and five CIMT processes, each stored as a source of its own.
- **What is still missing for the first round**: the step from labels of guideline v3 to training rows, and the short texts. 1,100 redacted training texts, the guideline and the labeling code exist.
- **What may change between rounds**: the mix of texts, the teacher and its settings, the thresholds. The owner says what is missing or wrong; no session reads the texts to judge the model.
- **Local models**: teacher from GLM-4.7-Flash or gpt-oss-120b; a short run on about 20 texts decides by speed and valid output which one starts. For step 3, Qwen 3.8 and the one of the two that did not teach can be the references, so that no text leaves the own network and nothing is paid. That replaces DeepSeek as a reference and needs the owner's word (`D-references-frontier`).
- **Appetite**: medium (weeks) in total, but small (days) for step 1 and again small (days) from the measurement to the first new model the owner can use.
- **Trade-offs**: wins a result to iterate on, at no cost. Gives up a number that proves the trial model is better; until step 3 there is only the owner's own impression and the count of empty results. Labels and model of the trial may not be released or reused, and neither may the sources it used. Step 3 labels texts from the sources kept for it. With a local teacher that costs a night, not money, but there are fewer texts for both.
- **Rabbit holes**:
  - **Rounds without an end.** Three, then a decision. The trial says whether the owner wants to go on; it never counts as a passed pilot or benchmark.
  - **A local teacher may be too weak.** For cairn the first attempt failed, and reasoning had to be turned on, which takes longer.
  - **The machine.** Earlier runs hung or lost the connection. Runs must be able to resume.
  - **Almost every citizen contribution states a need.** The model must also see short texts without one, or it finds needs everywhere. In step 3, kappa for relevance becomes unstable if nearly all texts are relevant.
  - **The rule that a teacher shares no family with a reference** holds for the whole registry in the code. cairn uses GLM and gpt-oss as teachers, so making one of them a reference here needs a small change there.
  - German long texts stay scarce, and English short texts are not settled.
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

**Option B.** The model misses its purpose today not for lack of a benchmark, but because nobody can use it and improve it in short rounds. B puts the first usable result at the front and the proof behind it.

- Goals 1 and 4: the measurement in step 1 gives the baseline and can end the project before anything is trained. After step 2 the owner knows from their own use whether the model saves time.
- Goal 2: studies on user feedback show that models do worse on text types they were not trained on. Short texts therefore go into the training data from the first round.
- Goal 3: the two fields the concept needs are labeled from the first round. The trial model may start without them if that makes it faster.
- Goal 5: labels from open models on the own machine cost nothing.
- Goal 6: guideline v3 with its approval stays as it is, byte for byte. Nothing has to be approved again.

The first version of this concept put the agreement pilot before any training. That is the rule for a release, and it stays in step 3. For a trial that is never published the constitution allows the other order.

**Before or after a model for "supports or contradicts a hypothesis"?** Before. The owner named finding needs as the bottleneck, guideline and code for it exist, and a passage has to be found before it can speak for or against anything. For the other idea, existing small models should be measured first. If the measurement shows that finding is not the slow part, the step that takes the time decides what comes next. That need not be this idea: the one case looked back on does not support it as the first candidate, and the missing model step there was merging needs across texts, the job of `cairn-base` (see [research](research.md), "Users & Demand").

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

**The two open decisions of spec 025.** 500 chunks per language are enough once the links are out: pilot, holdout and one extension of 100 each leave 200. The cap of EUR 25 stays as an upper limit; with local references nothing of it is needed, with DeepSeek at most about EUR 6. Spec 025 stays paused until step 3.

**The questions every model assessment must answer.**

- *Problem and user*: finding needs in German and English mobility texts; first user is the maintainer.
- *Reference*: a benchmark labeled by two model families that are not Claude, plus the owner's own marks for time and completeness.
- *Data, licence, usage class*: German citizen contributions under CC BY 4.0 with attribution; English still to be checked; existing training texts. With these the class stays as it is today (commercial use allowed). Texts under CC BY-SA or CC BY-NC stay out of the training of a released model; the trial may use the CIMT texts while their licence is being settled.
- *Hardware and budget*: as for the task today, 8 GB RAM, 4 vCPU, no GPU, at most 10 seconds and 4 GB for 9,000 characters. EUR 0 for the trial, at most EUR 25 for the benchmark.
- *Riskiest assumption*: finding the passages is what takes the day. *Cheapest test*: the measurement in step 1, before any training. Limit, written down before looking: less than half of the total time means no trial; at least half means that the owner is asked for a go.
- *Second riskiest*: two models agree on what a need is in short texts. *Cheapest test*: the pilot of step 3. The trial takes this risk on purpose, because it is cheap to repeat.

### Requirement for step 3

Sentence splitting must handle dates ("am 05. Oktober"), abbreviations ("z. B.") and lines without punctuation. Training uses the same units, so this comes with the new model version. The trial may already try it. Whether a text counts as empty must no longer depend on how many sentences it has.

## Out of Scope (for the recommended option)

- Links between needs, `job_kind`, anything only ODI asks for
- Merging, counting, ranking (`cairn-base`)
- A second teacher for soft labels
- Paid models as teachers
- Publishing anything from the trial
- Conversation notes as a text type of their own
- App reviews or Reddit as data of the project
- An application with a user interface
- A recommended threshold for 0.1.x
- Other backbones, distillation, INT8, more languages

## Assumptions to Validate

- Finding passages takes at least half of the time (step 1)
- A local teacher with guideline v3 gives labels good enough for a useful trial model (step 2)
- The references agree on relevance and items in short texts (step 3)
- Citizen contributions are close enough to reviews and forum posts to help there. The benchmark cannot show this; the owner's own use can
- CC BY holds for the texts of the five CIMT processes (before step 3); a short question to the authors settles it. Their data pass the usual checks on opt-out, personal data and attribution (before step 2)
- The sources are enough for trial, training and benchmark once they are divided
- An English source of short texts exists that is broad enough
- A few thousand training texts are enough. A study on a related task saw no gain beyond about 600 examples
