# One list from many texts: `zoo-scout`

`zoo-scout` reads many texts with [scout-large](https://huggingface.co/mobility-model-zoo/scout-large) 0.1.x and writes one list of the jobs, pains and gains it finds: quote, score and source, highest score first. Everything runs on your machine. After the model has been downloaded once (about 2.2 GB), no network is needed.

The command is newer than release 0.1.3, so the install line on the model card does not contain it yet. Until the next release, install from `main`:

```bash
pip install "mobility-model-zoo[text] @ git+https://github.com/mhabedank/mobility-model-zoo@main"
```

## Use it

```bash
zoo-scout reports/ reviews.csv --text-column text --source-column url --out list.csv
```

- **Input:** `.txt` and `.md` files, folders of them (with subfolders), and `.csv` tables with one text per row. Name the column with the text, and the column with the source if there is one. Tables inside a folder are not read; name them directly. Files must be UTF-8.
- **Output:** a `.csv` for a spreadsheet or a `.jsonl` for a program. If your spreadsheet expects semicolons, as Excel in German does, add `--delimiter ';'`.
- An existing list is only overwritten with `--force`.

All options: `zoo-scout --help`. Fields, messages and exit codes: [the contract](../../specs/028-scout-list-command/contracts/cli.md).

Output for invented texts (some columns left out):

| score | kind | quote | source |
|---|---|---|---|
| 0.9977 | pain | Two of the six chargers in the depot are often broken, so drivers start their morning routes with half a battery. | texts/02-depot-charging.txt |
| 0.9961 | pain | Ich möchte mein Rad im Bus mitnehmen, aber der Fahrer lässt es nicht zu. | https://example.org/r/5 |
| 0.9909 | job | Mit dem Lastenrad bringe ich die Kinder in zehn Minuten zur Kita. | texts/03-cargo-bike.txt |

After the list, the command says what happened to every text:

```text
9 texts: 7 with listed sentences, 0 held back by the text threshold, 1 without a sentence at the sentence threshold, 1 empty
sentence threshold 0.5, text threshold 0.69975
11 rows written to list.csv
```

## What the score means

The model splits a text into sentences and clauses. For each one it estimates four probabilities that add up to 1: job, pain, gain, or none of them. The **score is 1 minus the probability of "none"**. It says how strongly the model takes the sentence for a job, pain or gain of any kind. `kind` is the most likely of the three.

- The score is **not a calibrated probability**. A score of 0.9 does not mean that nine of ten such sentences are right.
- It does not say how important, frequent or well supported a need is. The list is sorted by it only so that the sentences the model is surest about come first.
- It depends on the surrounding text. The same sentence can score differently in another text.
- A low score can also mean that the model does not know this kind of language. It was trained mostly on parliamentary texts; reviews and forum posts are less well covered.

## The two thresholds

A sentence is listed only if it passes both:

| Option | What it compares | Stored with 0.1.3 |
|---|---|---|
| `--sentence-threshold` | the score of the sentence itself | 0.5 |
| `--text-threshold` | the **best** score in the whole text. If it is lower, no sentence of that text is listed | 0.69975 |

If a text comes back empty although it has sentences above the sentence threshold, the text threshold held it back. The summary counts these texts. Lowering only the sentence threshold does not bring them back.

Without the options, the values stored with the model apply, and the result is the same as from `SpanExtractor.extract`. They come from tuning on the model's own validation data. **The project recommends no value**: to call one better for your texts would need a reference for such texts, and there is none yet.

To see what a threshold does, write every sentence with its score:

```bash
zoo-scout reports/ --out all.csv --all-sentences
```

`text_score` is the best score in the same text, and `listed` says whether the sentence passes both thresholds. With these two columns you can try other values in a spreadsheet without running the model again.

In Python the same thresholds are arguments: `model.extract(text, unit_threshold=..., relevance_threshold=...)`.

## Know before you use it

- **Sentences can be cut at abbreviations and dates.** The model ends a sentence at every full stop followed by a space, so "ca. 9 Euro" or "05. Oktober" is cut in two, and the parts are scored on their own. The list shows what the model scored. This cannot be fixed for 0.1.x without changing its scores.
- **The list is not complete.** Read it as a start, not as all needs in the texts. The limits on the model card apply.
- **Quotes can contain personal data.** The command does not remove any. Redact before you share a list.
- **CSV only:** a quote or source that begins with `=`, `+`, `-` or `@` gets an apostrophe in front, so that a spreadsheet does not run it as a formula. `.jsonl` keeps every quote unchanged.
- `start` and `end` count characters in the text, or in the table cell, from 0.
