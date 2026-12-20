# Decision: scout-large 0.2.0

- **Slug**: scout-large-020
- **Decided**: 2026-12-20
- **Verdict**: go
- **Artifacts reviewed**: intake.md, research.md, problem.md, concept.md

The verdict is a recommendation. It covers option B of the [concept](concept.md), a slim 0.2.0 in four steps, and releases **steps 1 to 3 only**. Step 4, training and release, needs a second decision by the owner once the results of steps 2 and 3 are there.

## Scorecard

| Criterion | Rating | Justification |
|-----------|--------|---------------|
| Problem validity | adequate | A real step of the concept, done recently, a day or more, called the bottleneck by the owner. From memory, not measured. |
| Evidence strength | adequate for steps 1 to 3, weak for step 4 | The causes of empty results are in the code; that models lose quality on unseen text types is published; the licences were read at the source. Not known: where the time goes, and whether two references agree on short texts. Steps 2 and 3 exist to find out. |
| Value vs. inaction | adequate | Up to half a day or more per question, and the first block of the path to a product decision. But nothing breaks without it, and how often such a question comes up is not known. |
| Feasibility / appetite | adequate | Steps 1 to 3 take days to a few weeks; guideline and most of the code exist. Step 4 takes weeks. The plan as it was, with ten fields, would be weak. |
| Strategic fit | strong | Active topic, own need first, a step named in the concept, and it carries out the owner's decision to rebuild without the Claude-written guideline. |
| Risk posture | adequate | The two largest risks are tested first, at almost no cost and with limits written down before. Open: citizen contributions are not app reviews, and the benchmark cannot show the difference. |

## Verdict & Rationale

Go, but smaller and in a different order than planned. The need is real and the owner names it as the bottleneck. The plan as it stands does not serve that need well: it keeps short texts out, carries fields for a method that is on hold, and answers only one of the two reasons why 0.1.3 stays unused. It also cannot be carried out for German, because the resource index holds only two German texts.

Option B fixes this. Days of work make 0.1.x more useful now. A stopwatch on the next real question shows whether finding passages takes the time at all; below half, 0.2.0 ends there. A small agreement pilot shows whether two models agree on needs in short texts. Only then does the expensive part start.

Why not the others:

- **Thresholds only (A)** help with empty results, but not with passages the model does not recognise, and leave the rebuild undone. They are step 1 of B.
- **As planned (C)** puts months before the first benefit and before the first test of the benefit.
- **Pausing (D)** is right about measuring first. B takes that over, and uses the time for the pilot, which the rebuild needs anyway.

## If go — Handoff to `/speckit-specify`

- **Problem**: The maintainer needs a day or more to turn reviews, forum posts and reports into a list of needs with sources. scout-large 0.1.3 does not help, because it is often empty or misses passages, and is cumbersome to use.
- **Chosen approach**: option B, slim 0.2.0 in four steps with two gates.
- **In scope**:
  - Step 1, for 0.1.x: thresholds the user can set, the score of every sentence documented, one command from many texts to one list with quote, score and source. No recommended value.
  - Step 2: the owner's stopwatch run on the next real question.
  - Step 3: spec 025, cut down. Short and long texts, reported separately; passes 1 and 2; no links and no link sample; 500 chunks per language; cap of EUR 25 unchanged; guideline package v3 unchanged.
  - Step 4, after a second go: training data with short texts, the retrained control against the new head, sentence splitting for dates, abbreviations and lines without punctuation, an empty result that does not depend on the length of the text, card, release.
- **Fields**: `situation` and `states_solution` in; `executor_role` and `improve` in if they pass the pilot; `mode` and `language` by code; `job_kind`, `actor_pair`, `means_end` and `order` not in 0.2.0.
- **Out of scope**: see [concept](concept.md#out-of-scope-for-the-recommended-option).
- **Success metrics** (proposals until the owner confirms them in a spec): at most half of today's time to the list; at least 90% of the needs the owner finds by reading; at most 10% of short texts with a need come back empty; the owner uses it for the next question.
- **Stop rules**: finding passages takes less than half of the total time (step 2); relevance or items miss their threshold twice (step 3); the new version does not beat 0.1.3 on the new benchmark in both languages (step 4).
- **Carried-forward open questions**:
  - Which English source of short texts is broad enough? Candidates: Vision Zero Safety (Washington DC), NHTSA complaints.
  - Does CC BY hold for the CIMT texts? A short question to the authors, and a source class with its own legitimate-interest assessment.
  - Where do more German long texts come from?
  - How many short texts without a need does the sample have to contain, so that kappa for relevance stays meaningful?
  - Do reviews contain few jobs, or does 0.1.3 miss them? The pilot answers it for citizen contributions.

### Who does what after the owner's go

| Who | What |
|---|---|
| **Build** | a small spec for step 1; amend spec 025 (cut links, add short texts and their way into the corpus, fix T034a, drop the third pass, remove a server address from the branch before any merge) |
| **Zoo** | put the new scope into the roadmap; note in the roadmap of scout-large and in the opportunity interface that the owner's field list of 2026-11-27 is replaced; decide with the owner on a 0.1.x release with step 1 |
| **Ideas** | look for German long texts and English short texts for the resource index; keep the links between needs and "supports or contradicts a hypothesis" as recorded ideas |
| **Owner** | the stopwatch run; the question to the CIMT authors, or the word that a session may draft it |
