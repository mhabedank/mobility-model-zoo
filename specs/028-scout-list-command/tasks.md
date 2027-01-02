# Tasks: One list from many texts

**Input**: Design documents from `specs/028-scout-list-command/`

**Prerequisites**: plan.md, spec.md, research.md, contracts/cli.md

**Tests**: included. They use the tiny random model and invented texts and check technique only (Principle XI).

## Phase 1: Setup

- [X] T001 Add the script entry `zoo-scout` to `pyproject.toml`

## Phase 2: Foundational

- [X] T002 Extract the threshold rule of `extract` into one shared function and let `extract` take optional thresholds, in `src/mobility_model_zoo/productdev/jtbd/span/extractor.py`
- [X] T003 Test in `tests/unit/span/test_extractor.py` that the defaults give the same output as before and that each threshold works on its own

## Phase 3: User Story 1 - From a pile of texts to one list (P1)

**Goal**: one command, one list. **Independent test**: every quote is found at its position in its source.

- [X] T004 [US1] Tests for reading (files, folders, tables, separators, sources, duplicates, wrong input) and writing (order, CSV, JSON Lines, formula cells, existing file) in `tests/unit/span/test_listing.py`
- [X] T005 [US1] Implement reading, scoring and writing in `src/mobility_model_zoo/productdev/jtbd/span/listing.py`

## Phase 4: User Story 2 - Set the thresholds (P1)

**Goal**: both thresholds from the command line, texts held back are counted. **Independent test**: same texts, different values.

- [X] T006 [US2] Tests for both options, values outside 0 to 1 and the summary in `tests/unit/span/test_listing.py`
- [X] T007 [US2] Implement the options and the summary in `src/mobility_model_zoo/productdev/jtbd/span/listing.py`

## Phase 5: User Story 3 - See the score of every sentence (P2)

**Goal**: every sentence on request, and a guide that explains the score. **Independent test**: rows equal scored sentences.

- [X] T008 [US3] Test and implement `--all-sentences` in `tests/unit/span/test_listing.py` and `src/mobility_model_zoo/productdev/jtbd/span/listing.py`
- [X] T009 [US3] Write the guide with the meaning of the score in `topics/productdev/scout-list.md`; link it from `topics/productdev/README.md` and `README.md`

## Phase 6: Polish

- [X] T010 Check that the module needs no development tools (import test in `tests/unit/span/test_listing.py`) and run the command in an environment with the `text` extra only
- [X] T011 Run `specs/028-scout-list-command/quickstart.md` with the cached 0.1.3 on invented texts
- [X] T012 Run ruff, the unit tests, `zoo validate --all` and `zoo compliance check --ci`

## Dependencies

T001 and T002 come first. US2 and US3 extend the module of US1, so the stories are built in order. T009 can run beside the code.

## Implementation Strategy

US1 alone is useful (MVP). US2 follows in the same pull request, because it answers the empty results.
