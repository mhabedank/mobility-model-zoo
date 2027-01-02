# Contract: `zoo-scout`

```text
zoo-scout INPUT [INPUT ...] --out FILE
          [--text-column NAME] [--source-column NAME]
          [--sentence-threshold X] [--text-threshold X] [--all-sentences]
          [--delimiter C] [--force]
          [--model NAME_OR_DIR] [--revision TAG] [--device cpu|mps|cuda]
```

## Input

| Input | Read as | Source |
|---|---|---|
| `.txt`, `.md` | one text | the path as given |
| folder | every `.txt` and `.md` in it and its subfolders, sorted by path; hidden files are left out | folder as given plus the path inside it |
| `.csv` | one text per record, from `--text-column` | value of `--source-column`; without it, or if the cell is empty, `<path>#<record>` (first record after the header is 1) |

UTF-8, with or without a byte order mark. A file reached twice is read once.

## Options

| Option | Default |
|---|---|
| `--sentence-threshold` | `thresholds.unit` of the model (0.5 in 0.1.3) |
| `--text-threshold` | `thresholds.relevance` of the model (0.69975 in 0.1.3) |
| `--model`, `--revision` | `mobility-model-zoo/scout-large`, `v0.1.3`. Another `--model` is loaded without a revision unless one is given |
| `--device` | `cpu` |
| `--delimiter` | `,` (output of CSV only) |

A text yields rows if its best sentence reaches the sentence threshold **and** the text threshold; then every sentence at or above the sentence threshold is a row.

## Output

`--out` ends in `.csv` or `.jsonl`. Sorted by score, highest first; equal scores keep the input order.

| Field | Meaning |
|---|---|
| `score` | 0 to 1, rounded to 4 digits; thresholds are applied before rounding |
| `kind` | `job`, `pain` or `gain` |
| `quote` | verbatim |
| `source` | see above |
| `start`, `end` | characters in the text; `text[start:end]` is the quote |
| `actor_type`, `evidence_type`, `evidence_scope` | as in `jtbd-span-v1`; only those the model produces |
| `text_score` | only with `--all-sentences`: the best score in the same text |
| `listed` | only with `--all-sentences`: whether the row is in the normal list (`true`, `false`) |

CSV: UTF-8 with byte order mark, header row. A quote or source that begins with `=`, `+`, `-`, `@`, tab or carriage return gets an apostrophe in front. JSON Lines: one object per row, unchanged text.

## Messages

Progress and the summary go to stderr, nothing to stdout. The summary names the texts, the empty ones, those with rows, those held back by the text threshold, those without a sentence at the sentence threshold, the rows, and both threshold values. These four groups of texts add up to all texts.

| Exit code | Meaning |
|---|---|
| 0 | list written, also if it has no rows |
| 1 | the model could not be loaded |
| 2 | wrong input or option; found before the model is loaded |

## Python

`SpanExtractor.extract(text, *, unit_threshold=None, relevance_threshold=None)`. `None` takes the value of the model. The output format `jtbd-span-v1` does not change.
