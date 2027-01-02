# Quickstart: validate the feature

Prerequisites: a checkout, an environment with the `text` extra, scout-large v0.1.3 in the local Hugging Face cache. Options and fields: [contracts/cli.md](contracts/cli.md).

1. `uv run pytest tests/unit/span/test_listing.py tests/unit/span/test_extractor.py` passes.
2. Put a few invented texts into a folder and a few into a CSV with the columns `url` and `text`. Run
   `HF_HUB_OFFLINE=1 zoo-scout texts reviews.csv --text-column text --source-column url --out list.csv`.
   One list with both kinds of sources, highest score first, and a summary that accounts for every text.
3. Run it again: it stops, because `list.csv` exists.
4. Add `--sentence-threshold 0 --text-threshold 0` and a new `--out`: every sentence is listed.
5. Use `--all-sentences` with a `.jsonl` file: the rows with `"listed": true` are those of step 2.
