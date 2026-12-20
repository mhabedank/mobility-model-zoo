# Problem Definition: scout-large 0.2.0

- **Slug**: scout-large-020
- **Created**: 2026-12-20
- **Inputs used**: intake.md, research.md

## Problem Statement

The maintainer needs a day or more to turn a pile of reviews, forum posts and reports into a list of customer needs with sources, and calls this the slowest step on the way to a product decision. The model built for this step does not help: it often returns nothing for short texts, misses passages, and is more cumbersome to use than a chat assistant, so it stays unused.

## Affected Users & Stakeholders

- **Users**: the maintainer, as a product manager looking for needs in German and English mobility texts — loses a day or more per question, and has no guarantee that a chat assistant quotes correctly or overlooks nothing.
- **Users**: others who download scout-large — the card names reviews and forum posts as intended use, but the model was trained almost only on parliamentary transcripts. Whether anyone else uses it is not known.
- **Stakeholders**: the maintainer as owner — decides on scope, approves guideline, sources and release, and pays with their own time.
- **Stakeholders**: the people who wrote the texts — their contributions may be used only within licence, terms and data protection rules.
- **Stakeholders**: `cairn-base` — merges and counts what this model finds; if needs from short texts are missing here, they are missing there.

## Goals

1. The maintainer gets from a pile of texts to a list of needs with quotes and sources clearly faster than today, without missing more than today.
2. This holds for the texts they really have: short ones (reviews, forum posts) as well as long ones (reports, studies), in German and in English.
3. Each need carries what the next steps of the concept ask for: where or when it arises, and whether it is a need or already a solution.
4. The owner holds something usable in their hands after days, not weeks, and can improve it in short rounds.
5. No paid model is needed to get there.
6. The labels behind the model come from a guideline the owner approved and from models that are not Claude.

## Non-Goals

- Merging, counting and ranking needs. That is the job of `cairn-base` (rule X of the task).
- Outcome-Driven Innovation: no field only because ODI uses it.
- Links between needs inside one text.
- Saying whether a passage supports or contradicts a hypothesis. That stays an idea of its own.
- Own interviews and conversation notes as a text type of their own. The owner does not have them in front of them today.
- An application with a user interface. The repository builds models; a command that reads many texts and writes one list belongs to the model, an app does not.
- More languages, a smaller model, a faster model.

## Success Metrics

All values are proposals. They count only after the owner has confirmed them in a spec.

- **Time to the list**: hours from the pile of texts to the finished list on one real question. Proposed target: at most half of today's time. (baseline: "a day or more", from memory; to be measured)
- **Completeness**: share of the needs the owner found by reading everything that are also in the list made with the model. Proposed target: at least 90%. (baseline: unknown)
- **Time to the first usable result**: days from the start of the trial (after the measurement of step 1) to a trial model the owner can run on their own texts. Proposed target: at most one week. (baseline: more than three weeks since the plan for 0.2.0, without a model)
- **Cash**: proposed target EUR 0 for the trial. (baseline: EUR 4.05 for 0.1.0)
- **Short texts**: share of short texts with at least one need by the reference that come back empty. Proposed target: at most 10%. (baseline: unknown; the owner reports "often empty")
- **Use** (qualitative): the owner uses the model for the next real question without being asked to. (baseline: not used)
- **Reference**: the two reference models agree on relevance and items in short and in long texts, by the thresholds already approved for guideline v3 (relevance kappa 0.75, item F1 0.60). (baseline: never measured with guideline v3)
- **Origin**: no label, example or judgment in the model comes from Claude, apart from the approved guideline. (baseline: not met by 0.1.x)

Every figure of agreement is agreement with two models, not accuracy. Time to the list, completeness and use need the owner as the judge; what they mark themselves is a permitted reference, the answers of a chat assistant are not.

## Cost of Inaction

- The step keeps costing a day or more per question. How often such a question comes up is not known.
- The first building block of the path "from raw texts to a product decision" stays unused by its own maker. By the constitution that is one of the three signs that the zoo was worth the effort.
- 0.1.3 stays online with a card that names reviews and forum posts as intended use and admits further down that it was not trained on them.
- The rebuild without the Claude-written guideline stays undone. There is no deadline; the decision is reviewed on 2027-04-14.
- What would not happen: nothing breaks, no deadline passes, and no other model is blocked. `cairn-base` can go on with today's output format.

## Open Questions

- [NEEDS CLARIFICATION: How long does the step take when measured, and what share of it is reading, what share copying and sorting?]
- [NEEDS CLARIFICATION: How often does such a question come up, per month or per quarter?]
- [NEEDS CLARIFICATION: Do two references agree on needs in short texts?]
- [NEEDS CLARIFICATION: Do reviews contain few jobs, or does 0.1.3 miss them?]
- [NEEDS CLARIFICATION: Which English source of short texts is usable?]
- [NEEDS CLARIFICATION: Does CC BY hold for the CIMT texts next to the CC BY-SA of the annotated corpus?]
