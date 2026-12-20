# Decision: scout-large 0.2.0

- **Slug**: scout-large-020
- **Decided**: 2026-12-20
- **Verdict**: go
- **Owner decision**: go, 2026-12-20, for step 1 (the command) and the time measurement; trial training only after the result, step 3 not included
- **Artifacts reviewed**: intake.md, research.md, problem.md, concept.md

The decision covers option B of the [concept](concept.md), a slim 0.2.0 that is usable first and benchmarked afterwards:

- **Released now: step 1**, the command for 0.1.x and the owner's measurement of where the time goes.
- **Not released yet: step 2**, at most three trial rounds. If finding the passages takes at least half of the measured time, the owner is asked for a go; only with that go does the trial start, and it still fetches no text before its two preconditions are met (licence and source records, divided sources; see the handoff). Below half the question does not come up.
- **Not released: step 3**, benchmark and release. It needs a go of its own after the trial.

Revised twice on 2026-12-20. First, after the owner asked for open models on the project's own hardware and for shorter rounds; the first version put the agreement pilot before any training. Then the measurement moved from the first trial round to step 1. The owner had the choice to release the trial at once and chose to measure first.

## Scorecard

| Criterion | Rating | Justification |
|-----------|--------|---------------|
| Problem validity | adequate | A real step of the concept, done recently, a day or more, called the bottleneck by the owner. From memory, not measured. A look back on one other question of the owner points to other steps; it is one case, done by AI agents and without time per step. |
| Evidence strength | adequate for steps 1 and 2, weak for step 3 | The causes of empty results are in the code; that models lose quality on unseen text types is published; licences and labeling speed are read from the source. Not known: where the time goes, whether a local teacher is good enough with guideline v3, and whether two references agree on short texts. |
| Value vs. inaction | adequate | Up to half a day or more per question, and the first block of the path to a product decision. But nothing breaks without it, and how often such a question comes up is not known. |
| Feasibility / appetite | adequate | Training texts, guideline and labeling code exist; a round is about a night of labeling and an hour of training. Missing are the step from labels to training rows and the way for short texts. Step 3 takes weeks. |
| Strategic fit | strong | Active topic, own need first, a step named in the concept, local compute first, and it carries out the owner's decision to rebuild without the Claude-written guideline. |
| Risk posture | adequate | The largest risk, that finding passages is not the slow part, is tested before anything is trained. The trial costs no money and ends after three rounds. Open: the trial has no independent measure of quality, and citizen contributions are not app reviews. |

## Verdict & Rationale

Go, but smaller than planned and the other way round. The need is real and the owner names it as the bottleneck. What has kept it unsolved is the order of the work: guideline, benchmark and agreement come before the first model, so weeks pass without anything to try. The plan also keeps short texts out, carries fields for a method that is on hold, and answers only one of the two reasons why 0.1.3 stays unused.

Option B puts a usable result first. Days of work make 0.1.x less cumbersome, and meanwhile the owner measures where the time goes. If finding is the slow part and the owner gives the go for a trial, an open model on the project's own machine labels training texts overnight, and the owner tries the trained model on a real question, at most three times. No paid model is involved. Only if the owner wants to keep using it does the expensive part follow.

The price is stated openly: a trial model has no number that proves it is better. It may not be published, and neither its labels nor the sources it used may go into the released model. The constitution allows this order only for a technical spike with its own spec, fixed size and fixed budget.

Why not the others:

- **Thresholds only (A)** help with empty results, but not with passages the model does not recognise, and leave the rebuild undone. They are step 1 of B.
- **As planned (C)** puts months before the first benefit and before the first test of the benefit.
- **Pausing (D)** is right about measuring first. B takes that over with the measurement in step 1, but does not wait with the command.

## If go — Handoff to `/speckit-specify`

- **Problem**: The maintainer needs a day or more to turn reviews, forum posts and reports into a list of needs with sources. scout-large 0.1.3 does not help, because it is often empty or misses passages, and is cumbersome to use.
- **Chosen approach**: option B, slim 0.2.0, usable first and measured afterwards.
- **In scope**:
  - Step 1, for 0.1.x: thresholds the user can set, the score of every sentence documented, one command from many texts to one list with quote, score and source. No recommended value.
  - Also step 1, done by the owner: one real question without a new model, with the time for getting texts, finding passages, writing down, and merging and sorting. No Claude at any point and no other AI assistant, because the result is a stop criterion (Principle XI). In daily work the owner also uses an assistant, so finding probably looks slower than it is, and a result just above half is a weak argument for training. Only the four times and their shares are recorded here, not the question.
  - Step 2, not released yet: only with the owner's go, which is asked for if finding passages takes at least half of the measured time. A technical spike with its own spec, at most three rounds, at most 800 texts each, EUR 0. A local teacher (GLM-4.7-Flash or gpt-oss-120b, whichever does better in speed and valid output on about 20 texts) labels with guideline v3, passes 1 and 2; short texts from the first round; existing architecture; the command of step 1 runs the result. The owner tries each model on a real question, notes the same four times, and judges it by their own reading, not against the output of a chat assistant (Principle XI).
  - Preconditions of step 2, before any text is fetched: (a) the CIMT texts are on record as Principle VI asks, with origin, licence (CC BY-SA 4.0 as the stricter reading until the authors answer), their own source class with a legitimate-interest assessment, opt-out and personal data checks; (b) it is written down which sources the trial uses and which are kept for step 3, because sources used by a spike are barred from the training of a released model.
  - Step 3, not released, after a go of its own: spec 025, cut down. Short and long texts, reported separately; passes 1 and 2; no links and no link sample; 500 chunks per language; cap of EUR 25 as upper limit; guideline package v3 unchanged. Then final labels, the retrained control against the new head, sentence splitting for dates, abbreviations and lines without punctuation, an empty result that does not depend on the length of the text, card, release.
- **Fields**: `situation` and `states_solution` in; `executor_role` and `improve` in if they pass the pilot; `mode` and `language` by code; `job_kind`, `actor_pair`, `means_end` and `order` not in 0.2.0.
- **Out of scope**: see [concept](concept.md#out-of-scope-for-the-recommended-option).
- **Success metrics** (proposals until the owner confirms them in a spec): a trial model in the owner's hands within a week after the start of step 2; EUR 0 until step 3; at most half of today's time to the list; at least 90% of the needs the owner finds by reading; at most 10% of short texts with a need come back empty; the owner uses it for the next question.
- **Stop rules**: finding passages takes less than half of the total time (step 1), then the question of a trial does not come up and the part that takes most of the time decides what comes next, `cairn-base` if it is merging and sorting; after three rounds the owner does not want to use the model for the next real question (step 2); relevance or items miss their threshold twice (step 3); the new version does not beat 0.1.3 on the new benchmark in both languages (step 3).
- **Carried-forward open questions**:
  - Are the references of step 3 local as well (Qwen 3.8 and the model that did not teach) instead of DeepSeek? No cost and no text leaves the own network, but it changes `D-references-frontier` and needs the owner's word. It can wait until step 3.
  - Which English source of short texts is broad enough? Candidates: Vision Zero Safety (Washington DC), NHTSA complaints.
  - Does CC BY hold for the CIMT texts? A short question to the authors. It does not block the trial, which is never released, but must be settled before step 3: under CC BY-SA the released model would have to be share-alike, or do without these texts.
  - Where do more German long texts come from?
  - How many short texts without a need does the sample have to contain, so that kappa for relevance stays meaningful?
  - Do reviews contain few jobs, or does 0.1.3 miss them? The pilot answers it for citizen contributions.

### Who does what

| Who | What |
|---|---|
| **Build** | now: a small spec for the command of step 1. Nothing for step 2 yet; only after the measurement and the owner's go for the trial: a spike spec for step 2, which takes the labeling code of guideline v3 from the branch of spec 025 and starts with the two preconditions. Spec 025 itself stays paused; before step 3 it is amended (cut links, add short texts, fix T034a, drop the third pass, remove a server address from the branch before any merge) |
| **Zoo** | put the new scope into the roadmap; note in the roadmap of scout-large and in the opportunity interface that the owner's field list of 2026-11-27 is replaced; decide with the owner on a 0.1.x release with step 1 |
| **Ideas** | add the result of the measurement to this record and pass it on to Build; look for German long texts and English short texts for the resource index; keep the links between needs and "supports or contradicts a hypothesis" as recorded ideas |
| **Owner** | now: one real question, done without Claude or another AI assistant, with the four times written down; a small one is enough. After the measurement, if finding takes at least half of the time: decide whether the trial starts. If it does: try each model on a real question and say in one or two sentences what is wrong; the question to the CIMT authors, or the word that a session may draft it |
