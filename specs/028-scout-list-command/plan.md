# Implementation Plan: One list from many texts

**Branch**: `028-scout-list-command` | **Date**: 2027-01-02 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/028-scout-list-command/spec.md`

## Summary

A small command, `zoo-scout`, reads text files, folders and tables, scores every sentence with the published scout-large and writes one list, highest score first. Both thresholds can be set. The rule that applies them moves into one function that `SpanExtractor.extract` and the command share, so the two cannot drift apart.

## Technical Context

**Language/Version**: Python 3.12

**Primary Dependencies**: the `text` extra (torch, transformers, safetensors) as published; the command itself uses the standard library only

**Storage**: files named by the user

**Testing**: pytest with the tiny random model of feature 004; one real run with the cached 0.1.3 on invented texts

**Target Platform**: macOS and Linux, as for the model

**Project Type**: command line tool in the existing package

**Performance Goals**: none of its own; one model load per run instead of one per text. The time per text is that of the model

**Constraints**: budgets of the task unchanged (8 GB RAM, 4 vCPU, no GPU, at most 10 s and 4 GB for 9,000 characters); no network at run time once the model is cached

**Scale/Scope**: hundreds to a few thousand texts; rows are kept in memory and written at the end

## Constitution Check

| Principle | Result |
|---|---|
| III, IV, VIII | No model, data or benchmark changes, so there is nothing to measure. Output with the published thresholds is unchanged and tested (FR-014). |
| V | Local only. No hosted service. No budget changes. Cash: EUR 0. |
| VI | No source or dataset is added. Test texts are invented. |
| IX | No new model version, no tag, no edit of a published record. The command works with the published files. |
| XI | The feature produces no label, judgment or training data. Claude writes the code; the scores come from scout-large. Tests check technique only (positions, order, counts, files), never whether a passage is a need. No threshold is searched for or recommended. |
| Task rules (`jtbd`) | II: quotes stay verbatim, an empty list is valid. VII: the source is taken from the input, not predicted. X: no merging, counting or ranking of needs; sorting by the model's own score changes only the order. |
| Repository | English, no personal data, no local paths. |

Re-checked after the design: no violations.

## Project Structure

### Documentation (this feature)

```text
specs/028-scout-list-command/
├── spec.md, plan.md, research.md, quickstart.md, tasks.md
├── checklists/requirements.md
└── contracts/cli.md       # command, row format, summary, errors (also the data model)
```

### Source Code (repository root)

```text
src/mobility_model_zoo/productdev/jtbd/span/
├── extractor.py           # shared threshold rule; extract() takes optional thresholds
└── listing.py             # the command: read, score, select, write
pyproject.toml             # script entry zoo-scout
tests/unit/span/test_extractor.py, test_listing.py
topics/productdev/scout-list.md    # user guide with the meaning of the score
README.md, topics/productdev/README.md    # links
```

**Structure Decision**: The command lives next to the inference code in `span/`, which already runs with the `text` extra. The guide belongs to one topic and therefore to `topics/productdev/`.
