# Research: One list from many texts

Questions settled by reading the code of the published version; nothing was measured.

## R1 Why results are empty

- **Finding**: `extract` keeps sentences with a score of at least `thresholds.unit`, and returns them only if the best one reaches `thresholds.relevance`. scout-large 0.1.3 ships 0.5 and 0.69975. A text whose best sentence scores 0.6 comes back empty.
- **Decision**: both can be set, and the summary counts texts held back by the second.
- **Alternative**: one setting for both. Rejected: it would hide the difference, and the defaults could not be expressed with it.

## R2 Where the scores come from

- **Finding**: `score_units` already returns every sentence with its score. The score is 1 minus the probability of "none" of the sentence classifier, so it covers job, pain and gain together; the kind is the most likely of the three.
- **Decision**: the command builds on `score_units`. The threshold rule is extracted from `extract` and shared.
- **Alternative**: a second copy of the rule in the command. Rejected: the two could drift apart.

## R3 Dependencies

- **Finding**: `jtbd` does not start with the `text` extra alone; it needs packages of the development install (tried: it stops at python-dotenv).
- **Decision**: a separate script with `argparse`. Torch is imported only after the input was checked, so wrong input fails at once.
- **Alternative**: `jtbd span list`. Rejected by FR-012.

## R4 Spreadsheets

- **Finding**: spreadsheets run or misread cells that begin with `=`, `+`, `-` or `@`. Texts come from strangers, and list items in reviews often begin with a hyphen.
- **Decision**: CSV puts an apostrophe in front of such cells and starts with a byte order mark, so that umlauts survive in Excel. JSON Lines keeps every quote unchanged. The separator can be set, because Excel in German expects a semicolon.
- **Alternative**: leave the cells as they are. Rejected: an unsafe file, and quotes that show as an error.

## R5 Tables as input

- **Decision**: the separator (comma, semicolon or tab) is the one with which the header contains the named text column. A record with more cells than the header stops the run, because it means that a separator inside a text was not quoted and the text would be cut off.
- **Alternative**: guessing the separator from the content. Rejected: it fails on free text.

## R6 Positions

- **Decision**: positions count characters of the decoded text. Line endings are not converted. For a table they count within the cell.

## R7 Sentence splitting

- **Finding**: `units` in `span/units.py` ends a sentence at `.`, `!`, `?` or `;` followed by white space. It therefore cuts at "ca. 9", "z. B." and "05. Oktober". The training rows, `SpanExtractor` and so this command all use it. The model averages the token states of a sentence before it scores it, so other limits give other scores.
- **Decision**: unchanged here. A new rule would change the output of the published 0.1.x and its benchmark results (FR-014, Principle IX). The guide names the limit.
- **Alternative**: joining the parts only in the list. Rejected: the joined quote would have no score of the model, and the list would differ from `extract`.
- **What a fix needs**: a new model version, as the decision record of the idea plans for step 3: the new rule in `units.py`, selected by the `unit_split` value in `span_config.json` (stored today, but not read) so that 0.1.x keeps the old one; training rows rebuilt with it; training, tuning and a benchmark run.
