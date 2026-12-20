# Idea Intake: scout-large 0.2.0

- **Slug**: scout-large-020
- **Created**: 2026-12-20
- **Source**: repo paths [`roadmap.md`](../../../topics/productdev/research/scout-large-architecture/roadmap.md) and [`opportunity-interface`](../../../topics/productdev/research/opportunity-interface/README.md); the paused spec 025 on branch `claude/025-pilot-v3-benchmark`; two smaller proposals from using 0.1.3; the owner's answers of 2026-12-20
- **Type**: improvement (with a compliance reason)

## Idea (as captured)

From the decision table of the scout-large roadmap (owner, 2026-11-27):

> Clean rebuild (option A) plus the unit-level head on XLM-R-large, calibration and the cheap speed fixes. Backbone comparison, distillation and INT8 come after 0.2.0.

> The output must carry everything the Opportunity Solution Tree and the ODI opportunity landscape need from texts, so nothing is missing later. […] The new outputs go into guideline v3 and 0.2.0, not into a later version.

Field list of 0.2.0: `job_kind`, `executor_role`, `actor_pair`, `mode`, `situation`, `improve`, `states_solution`, `means_end`, `order`, `language`.

Two smaller proposals came from using 0.1.3 on German app-store reviews. They are now questions inside this assessment:

- **Short texts:** cover reviews and forum posts in the benchmark and in training.
- **Thresholds:** let the user set the thresholds and document the score of every sentence.

## Restated

Rebuild scout-large, the model that finds jobs, pains and gains with verbatim quotes in German and English mobility texts: new labeling guideline, new benchmark labeled without Claude, new training labels, a head that decides per sentence or clause, and ten extra fields per item. The open question is whether, and in which size, this serves a step of the owner's real work.

## Origin & Context

- **Raised by**: the owner, as a roadmap after the architecture research (PR #60). The two smaller proposals came from use of the published model.
- **Trigger for the rebuild**: the labeling guideline behind 0.1.x was written by Claude. The owner decided on a clean rebuild ([`D-xi-teacher-labels-0.1.x`](../../../compliance/decisions.yaml), 2026-10-14).
- **Trigger for this assessment**: 0.2.0 went from research straight into spec 025 and was never assessed as an idea. Since constitution 4.0.0 (2026-12-20) a model must name the step of real work it serves, how it is done today and what gets better. The owner handed 0.2.0 back to Ideas on 2026-12-20. Spec 025 is paused until the owner has decided.
- **Step of real work**: "Collect needs from texts and interviews, each with its source", pass 2 step 1 of the [product development concept](../../../topics/productdev/concept.md).

### What the owner said about this step (2026-12-20)

| Question | Answer |
|---|---|
| Which texts did you have in front of you the last time you looked for needs? | app or product reviews; forum, Reddit and comments; reports and studies. Own interviews were offered as a choice and not picked. |
| How did you get the needs out of them? | read them and took notes; asked an AI chat assistant. scout-large was offered and not picked. |
| How long did it take, from text to finished list? | a day or more |
| Why did you not use scout-large 0.1.3? | the results were too poor (often empty, or important passages missing), and it was too cumbersome compared with a chat assistant. "The chat is good enough" was offered and not picked. |
| Which step of the whole process holds you up most today? | finding the needs (offered next to it: getting texts, ordering and counting, checking assumptions) |

After reading the first version of this assessment the owner added: option B sounds good; labels should come from open models that run on the project's own DGX Spark, because paid large models are a worry and slow; and the real obstacle is that it takes days and weeks until there is a result to iterate on.

These are answers from memory, not measurements. The concept asks for a run by hand with the time written down per step; that has not happened. What exists since 2026-12-20 is a look back on one finished market question of the owner (see [research](research.md), "Users & Demand"). It does not replace that run: AI agents had done the analysis, and no time per step was recorded.

## Requirement to carry along

Whatever version follows, **sentence splitting must handle dates ("am 05. Oktober"), abbreviations ("z. B.") and lines without punctuation**. Today the text is split after every `.`, `!`, `?` or `;` that is followed by white space, and at blank lines (`src/mobility_model_zoo/productdev/jtbd/span/units.py`). Dates and abbreviations are therefore cut in two, and lines without punctuation become one single unit. Training uses the same units, so a fix needs a new model version. It belongs to phase 7 of the plan.

## First-Glance Unknowns

- [NEEDS CLARIFICATION: Is finding needs also the slowest step when it is measured, not remembered?]
- [NEEDS CLARIFICATION: Do reviews and forum posts belong in scope, and is there a lawful source for short texts? This has to be settled before task T036 of spec 025, the fetch list of the benchmark.]
- [NEEDS CLARIFICATION: Which of the ten fields does the Opportunity Solution Tree of the concept need, and which serve only Outcome-Driven Innovation, which is on hold?]
- [NEEDS CLARIFICATION: Are thresholds enough, is a slim version enough, or is the full plan needed?]
- [NEEDS CLARIFICATION: Do reviews contain few jobs, or does the model miss them? This needs references that Principle XI permits.]
- [NEEDS CLARIFICATION: Does this come before a model that says whether a passage supports or contradicts a hypothesis? The concept names that one as the first candidate for a new model, and both compete for the same time.]
- [NEEDS CLARIFICATION: 500 or at least 600 chunks per language, and does the cap of EUR 25 hold? Both decisions of spec 025 wait for this assessment.]
