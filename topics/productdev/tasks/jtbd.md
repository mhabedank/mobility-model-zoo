# Task: Extraction of jobs, pains and gains (`jtbd`)

Finds what people try to get done (jobs), what gets in their way (pains) and what they would gain, in German and English mobility texts. Every item comes with a verbatim quote. First model: [`scout-large`](https://huggingface.co/mobility-model-zoo/scout-large). Specs: [001 (pilot)](../../../specs/001-jtbd-extraction-pilot/spec.md), [004 (scout-large)](../../../specs/004-production-span-model/spec.md).

## Scope

- **In:** jobs, pains, gains and actors, each with verbatim evidence and an evidence grade, from heterogeneous texts in one problem domain.
- **Out:** merging duplicates, clustering, building personas, prioritizing, and any attribute that is known when a text is collected.

## Rules of this task

These were Principles I, II, VII and X of the constitution until version 4.0.0. They are as binding as a principle for every model of this task. Only the owner changes them; each change is listed under "Changes to the rules".

### I. Problem first, not persona first

- The model MUST NOT receive a persona, user segment or role description.
- The problem domain is either an input or fixed by the training data. If it is fixed, the model card MUST name it.
- Actors (who has the job, pain or gain) MUST be extracted as output fields grounded in the source text, never supplied as input.
- Personas MUST NOT be defined before the extraction. They emerge later, through clustering of extracted items.

Rationale: A persona as input biases the extraction toward what that persona is assumed to need and hides actors nobody anticipated. Discovery starts from the problem.

### II. Grounded evidence over plausibility

- Every extracted item (job, pain, gain, actor) MUST carry at least one verbatim quote from the source text that supports it. Items without a verbatim quote are invalid.
- Evidence grades MUST reflect how directly the text supports the claim, not how plausible or common the claim is in general. When the grade is uncertain, the lower grade MUST be assigned.
- An empty result MUST be accepted as a valid, correct output. Neither prompts, training data nor metrics may penalize a correct empty result or reward filling it.

Rationale: Later steps weigh problems by evidence. A plausible but ungrounded item is worse than no item, because it looks like evidence and is not.

### VII. Metadata over inference

- Anything knowable at collection time (region, source type, date, language and similar attributes) MUST be stored as metadata on the source record.
- The model MUST NOT be asked to predict attributes that are available as metadata.

Rationale: Collected facts are exact and free. Inferred ones are noisy and cost model capacity that belongs to the extraction.

### X. Scope discipline

- The model extracts. It MUST NOT deduplicate, cluster or prioritize.
- These are separate later stages (for example [`jtbd-cluster`](jtbd-cluster.md)) and MUST NOT be folded into the extraction model or its training objective.

Rationale: A narrow task is what makes a small, fast model feasible and measurable.

### Changes to the rules

| Date | Change | Reason |
|---|---|---|
| 2026-12-20 | Moved here from the constitution. Rule I no longer demands the problem domain as an input. | The rules concern one task only. `scout-large` receives only the text; its domain, mobility, is fixed by the training data. |

## Reference

Model-labeled task. The reference is the consensus of two models from different families on a frozen benchmark. Items on which they disagree are contested and reported separately. Every metric is agreement with these models, never accuracy.

The current benchmark is named in [`benchmarks/current`](../benchmarks/current). `pilot-v2` was labeled by a Claude model and a GPT mini model before 2026-10-13 and stays as it is; every new version is labeled without Claude (Principle XI).

## Metrics

- Agreement with the consensus: relevance (kappa), item matching (F1), each label dimension that passed the agreement pilot, and a composite for comparisons.
- Deterministic checks, reported on their own: verbatim quotes, schema validity, internal consistency. Each must be 100%.

## Tool

`uv run jtbd …`, shared by every model of the task. Code: `src/mobility_model_zoo/productdev/jtbd/`. Configuration: `configs/productdev/jtbd/`.

## Hardware budget

Reference hardware: 8 GB RAM, 4 vCPU, no GPU. A text of 9,000 characters takes at most 10 seconds and at most 4 GB of RAM at peak, without a network connection at run time.
