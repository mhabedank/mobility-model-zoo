# Feature Specification: One list from many texts

**Feature Branch**: `028-scout-list-command`

**Created**: 2027-01-02

**Status**: Draft

**Input**: Step 1 of the approved idea `scout-large-020` (owner decision: go, 2026-12-20, for step 1): thresholds the user can set, the score of every sentence documented, one command from many texts to one list with quote, score and source. No recommended value.

## Context

The maintainer needs a day or more to turn reviews, forum posts and reports into a list of needs with sources. scout-large 0.1.x does not help enough, for two reasons: the result is often empty, and using it means writing a program for every question.

The empty results have a cause that can be made visible. The model scores every sentence, and two thresholds decide what is returned. A sentence must reach the first one. Then the best sentence of the text must reach the second, higher one, or the whole text comes back empty. Today neither threshold can be set, and nothing says that a text was held back.

This feature changes how the published model is used. It does not change the model.

**Step of real work it serves**: finding the passages in collected texts. Today this is done by reading, or with a program written for the occasion.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - From a pile of texts to one list (Priority: P1)

Someone has a folder of reports and a table of reviews. They run one command and get one list. Each row has a quote, its score and the text it comes from, with the highest scores first.

**Why this priority**: This is the cumbersome part of today's use, and it is useful without the other stories.

**Independent Test**: Run the command on a folder and a table of invented texts. Every quote can be found at the stated position in the stated text.

**Acceptance Scenarios**:

1. **Given** a folder with several texts, **When** the command runs, **Then** one list comes out that covers all of them, sorted by score.
2. **Given** a table with one text per row and a column that names the source, **When** the command runs, **Then** each row of the list names that source.
3. **Given** default settings, **When** the command runs, **Then** it lists exactly the passages the model returns today for each text.

---

### User Story 2 - Set the thresholds (Priority: P1)

Someone gets too few passages, or too many. They set the sentence threshold, the text threshold or both, and the command tells them which values were used and how many texts a threshold held back.

**Why this priority**: It addresses the empty results. Without the report on texts held back, lowering only the sentence threshold often seems to do nothing.

**Independent Test**: Run the same texts with different values and compare the lists with the scores.

**Acceptance Scenarios**:

1. **Given** a text whose best sentence lies between both thresholds, **When** the command runs, **Then** the text has no row in the list and the summary counts it as held back by the text threshold.
2. **Given** the same text, **When** the text threshold is lowered to that score, **Then** its passages are listed.
3. **Given** a value outside 0 to 1, **When** the command starts, **Then** it stops with a message before the model is loaded.

---

### User Story 3 - See the score of every sentence (Priority: P2)

Someone wants to know why a passage is missing. They ask for all sentences and get every sentence with its score and whether it passed the thresholds. The documentation says what the score means and what it does not.

**Why this priority**: It makes the thresholds understandable. The list itself works without it.

**Independent Test**: Count the sentences of an invented text and compare with the rows.

**Acceptance Scenarios**:

1. **Given** any texts, **When** all sentences are requested, **Then** each sentence the model scored has one row with its score, the best score of its text, and whether it is in the normal list.
2. **Given** the documentation, **When** a user reads it, **Then** they learn what the score is, that it is not a calibrated probability, how both thresholds work, and that the project recommends no value.

### Edge Cases

- Empty texts and empty table cells produce no row and are counted in the summary.
- A list without rows is a valid result: a file with a header only, and success.
- A file that cannot be read as UTF-8, a missing file, a missing column or a folder without texts stops the run with a message that names it. Nothing is skipped silently.
- An existing output file is not overwritten unless the user says so, because it may hold their notes.
- A quote that starts with a character a spreadsheet reads as a formula must not run as one.
- Quotes with line breaks, separators and quotation marks survive in the list.
- The same file reached twice (named, and inside a folder) is read once.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: One command MUST read many texts and write one list for all of them.
- **FR-002**: Input MUST be any mix of text files, folders (searched with their subfolders) and tables with one text per row. For a table the user names the column with the text and, optionally, the column with the source.
- **FR-003**: Each row MUST hold the verbatim quote, its score, its source, its position in the text, its kind (job, pain, gain) and the attributes the model produces.
- **FR-004**: The source MUST be the path of a file, the value of the source column, or the table's path with the number of the record.
- **FR-005**: Rows MUST be sorted by score, highest first; equal scores keep the order of the input.
- **FR-006**: The user MUST be able to set the sentence threshold and the text threshold independently. Without a setting, the values published with the model apply.
- **FR-007**: No part of the command or its documentation may recommend a value or call one better. The published values are described as what the model ships with.
- **FR-008**: After a run the command MUST report the number of texts, empty texts, texts with rows, texts held back by the text threshold, rows, and both threshold values used.
- **FR-009**: On request the list MUST contain every sentence with its score, the best score of its text and whether it passed both thresholds.
- **FR-010**: The documentation MUST say what the score is, how it is computed, what it does not mean, and how both thresholds act.
- **FR-011**: The list MUST be available for spreadsheets and as one record per line for programs. Only the spreadsheet form may mark a cell that would run as a formula, and this MUST be documented; the other form keeps every quote unchanged.
- **FR-012**: The command MUST work with the installation a user of the model already has, without the project's development tools.
- **FR-013**: All texts MUST stay on the user's machine. Once the model is stored locally, the command MUST work without a network connection.
- **FR-014**: With default settings the published model MUST return exactly what it returned before.
- **FR-015**: Wrong input MUST be reported before the model is loaded.

### Key Entities

- **Text**: content and source.
- **Scored sentence**: position, score, kind and attributes of one sentence or clause.
- **List row**: a scored sentence with its quote and source.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder and a table become one list with one command and without writing a program.
- **SC-002**: 100% of the listed quotes are found at the stated position in the stated source.
- **SC-003**: With default settings the passages are identical to those of the model's existing interface for every test text.
- **SC-004**: With both thresholds at 0, every scored sentence is listed.
- **SC-005**: The summary accounts for every text: with rows, held back, without a passage above the sentence threshold, or empty.

Whether the list saves time is measured by the owner, without Claude, as the decision says. It is not a criterion of this feature.

## Decisions

Technical questions the handoff left open, decided in this spec:

| Question | Decision | Reason |
|---|---|---|
| A new command or part of `jtbd`? | A command of its own, `zoo-scout` | `jtbd` is the build-and-measure tool and needs the development install; the model card names a smaller one (FR-012). |
| What do the thresholds default to? | The values stored with the model | Existing results stay the same. Any other value would be a recommendation. |
| One threshold or two? | Both | Lowering only the first leaves most empty texts empty. |
| How is "the score of every sentence" met? | By documentation and by a list of all sentences on request | The approval asks for the documentation; a user can only follow it with the scores at hand. |
| Which input formats? | Plain text, Markdown, CSV | Reviews usually come as a table, reports as text. PDF, HTML and JSON are left out. |
| Are tables inside folders read? | No, only when named | The column has to be known, and an earlier list in the same folder would be read as input. |
| Which model version by default? | The published 0.1.3, pinned | A list can be repeated. The user can name another version or a local folder. |

## Assumptions

- The user has lawful access to their texts and decides what they do with the list. Quotes can contain personal data; the documentation says so.
- Texts are German or English and about mobility, as the model card says.
- The command reaches users of the published install line with a later 0.1.x release. That release is decided by the owner with Zoo and is not part of this feature.

## Out of Scope

- Training, trial rounds, benchmark, release, a new model version (steps 2 and 3)
- A recommended threshold, or any search for one
- Fetching texts from the web
- Merging, counting or ranking needs
- A user interface
- Changes to sentence splitting, which need a new model version
