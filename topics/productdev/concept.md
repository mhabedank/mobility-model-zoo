# Product development: the concept

Status: draft 0.1, 2026-12-20. It describes the product process that the models of this topic serve. The [constitution](../../.specify/memory/constitution.md) says why the zoo exists; this document says what `productdev` is working towards. It changes when the process is used and something turns out to be wrong.

## The goal

Get from a mission to the right product faster. Two questions cost the most time and are answered too late today:

1. What do customers and users really need?
2. Which assumptions about the market hold, and how likely is that?

Customer and user are kept apart: one pays, the other uses the product, and their needs can differ.

## The frame

The process starts at the top of a strategy pyramid: what do I want, and why? Each level limits the one below it. Two frameworks work inside the pyramid:

- The [Opportunity Solution Tree](https://www.producttalk.org/opportunity-solution-trees/) (Teresa Torres) leads from a desired outcome through opportunities (needs, pains, desires) and solutions to assumption tests.
- The [assumption map](https://strategyzer.com/library/how-assumptions-mapping-can-focus-your-teams-on-running-experiments-that-matter) (David Bland, Alexander Osterwalder) sorts what must be true by importance and evidence, in three groups: do they want it (desirability), does it pay (viability), can and may we do it (feasibility).

| Level | Question | What happens there |
|---|---|---|
| Mission | Why do we exist? | set by the owner |
| Vision | Where do we want to go? | set by the owner |
| Strategy, pillars | How do we win, and what do we focus on? | **Pass 1:** market assumptions, checked roughly |
| Goals and key results | What do we measure? | one goal becomes the root of a tree |
| *Opportunities (added)* | What do customers and users need on the way to this goal? | **Pass 2:** the tree |
| Initiatives | What do we bet on? | the solutions of the tree; each names its opportunity, its assumptions and their probability |

The pyramid goes from goals straight to initiatives. The opportunities fill that gap.

### Pass 1: is the strategy possible at all?

"How we win" is itself a statement about the market. If it is checked only with the initiatives, a missing niche is found when most of the work is done. Pass 1 takes a few assumptions that carry the strategy and checks them quickly, mostly with data that already exists:

| Assumption | What speaks for or against it |
|---|---|
| Enough people look for this | search volume and its trend |
| Existing products leave a gap | number, quality and features of competitors; complaints that nobody answers |
| Someone pays a price that carries the product | prices of comparable products, complaints about price |
| Customers can be reached at a bearable cost | advertising cost, channels, communities |
| It is allowed and possible | laws, platform rules, own effort |

If an assumption that carries the strategy does not hold, the strategy changes before goals and initiatives are built on it.

### Pass 2: what is needed, and which bet is good?

1. Collect needs from texts and interviews, each with its source.
2. Merge the same needs, order them from broad to specific, and count independent sources.
3. Choose an opportunity that serves the goal.
4. Collect several solutions for it, not just the first one.
5. Write down for each solution what must be true, and place it on the assumption map.
6. Test what is important and poorly supported first, with the cheapest test that could change the decision.
7. Decide: continue, adapt or stop. Results travel upwards and may change the initiative, the goal or the strategy. The mission stays.

## The record: hypotheses with evidence

Both passes use the same record. One hypothesis holds one statement that can turn out to be wrong.

| Field | Content |
|---|---|
| Statement | who, what, under which condition |
| Group | desirability, viability or feasibility |
| Weight | what changes if it is wrong |
| Evidence | for and against, each with source, date and strength |
| Threshold | which result would refute it, written before looking |
| Probability | in coarse steps, see below |
| Next test | the cheapest step that could change the decision |

**Probability.** It starts from a base rate where one is known, not from 50%. Evidence moves it, and what people did counts more than what they said. Coarse steps are enough (very unlikely, unlikely, open, likely, very likely). Every estimate is kept and compared with the outcome later; only this shows whether "likely" is right most of the time. Without evidence the answer is "not known", never "probably fine".

This rule and the early pass on the strategy are additions of this concept. Neither framework defines a probability.

## What the research says

| Finding | Source | Consequence |
|---|---|---|
| Experts rated 559 new product ideas on 37 criteria. The order was good, the confidence was not: 30% of the ideas rated as promising ever reached the market, against 11% of all ideas. Of the ideas they advised against, 96% never did. | [Åstebro and Koehler 2007](https://zenodo.org/records/1067009/files/article.pdf); inventions of individuals in Canada, 1989 to 1993 | simple criteria help; start from the base rate |
| Founders trained to state and test hypotheses ended more ideas and changed direction less erratically (759 firms, four randomized trials). | [Camuffo and others 2024](https://www.ie.edu/research/research-publications/a-scientific-approach-to-entrepreneurial-decision-making-large-scale-replication-and-extension/); only the abstract was read | hypotheses are the core of the record |
| Managers kept a failing product even with clear data. None of the 13 who could write their own stopping rule stopped. With a rule offered from outside 43% stopped, with a new decision maker 55%. | [Boulding, Morgan and Staelin 1997](https://gwern.net/doc/psychology/cognitive-bias/sunk-cost/1997-boulding.pdf); small groups, a simulated case | write the threshold first, and have the decision looked at by someone without the history |
| Language models predict the success of founders poorly: the most precise one was right in 43% of its positive calls and found 7% of the successes. | [benchmark results on VCBench, 2026](https://arxiv.org/pdf/2603.13287); founder profiles, not product ideas | no model predicts success here |

## What models take over

| Step | Help | State |
|---|---|---|
| Find needs in texts | [`scout-large`](tasks/jtbd.md) | published, experimental |
| Merge needs, order them from broad to specific, count them | `cairn-base` ([task](tasks/jtbd-cluster.md)) | in progress |
| **Say whether a passage supports a hypothesis, contradicts it or says nothing about it** | **missing; first candidate for a new model** | idea |
| Read prices and features from web pages | small open models exist; measure them before building one | idea |
| Search volume, advertising cost, calculations | data and code, no model | idea |
| Probability | a calculation that can be followed, no model | idea |
| Mission, strategy, choice of the opportunity, the bet | a person | stays that way |

The missing piece connects the two halves. Today the models say what bothers people, but not what that means for an assumption.

Rules that follow:

- A model finds and sorts evidence. It never decides and never gives a success score.
- Every result keeps its source and a verbatim quote.
- Steps that only need data or arithmetic get no model.
- Principle XI applies: nothing Claude writes or judges becomes training data, a label or a measure for these models.

## Outside for now

- **Outcome-Driven Innovation** needs a survey on importance and satisfaction. It becomes useful when an opportunity has survived both passes.
- Building, launch and growth. The process may reach them later.

## How we find out whether it works

1. **Look back.** Take finished cases and fill in the record with what could be known at the start. Would the process have reached the decision earlier?
2. **Run it once by hand** on one real question, and write down the time per step. The slowest step that a small model could take over is the next model.
3. **Only then build.** If no step fits, no model is built.

The concept fails if the record takes longer than the analysis it replaces, or if looking back shows no decision that would have come earlier.

## Open questions

- What is stored at each level of the pyramid, and in which form?
- Which base rates exist for the market assumptions, beyond the study above?
- Which sources may be used for reviews, prices and search volume, under which terms?
- Which of the fields planned for `scout-large` 0.2.0 does this process need, and which only serve Outcome-Driven Innovation?
