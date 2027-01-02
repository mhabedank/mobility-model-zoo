"""`zoo-scout`: many texts in, one list with quote, score and source out (feature 028).

Contract: specs/028-scout-list-command/contracts/cli.md. Runs with the `text` extra, so this
module imports the standard library only; torch is imported when the input has been checked.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

MODEL = "mobility-model-zoo/scout-large"
REVISION = "v0.1.3"
TEXT_SUFFIXES = (".txt", ".md")
OUT_SUFFIXES = (".csv", ".jsonl")
# A spreadsheet reads a cell that begins with one of these as a formula.
FORMULA_START = ("=", "+", "-", "@", "\t", "\r")
PROGRESS_EVERY = 25


class InputError(Exception):
    """Wrong input or option, found before the model is loaded."""


@dataclass(frozen=True)
class Text:
    source: str
    text: str


@dataclass
class Listing:
    rows: list[dict[str, Any]] = field(default_factory=list)
    texts: int = 0
    empty: int = 0
    with_rows: int = 0
    held_back: int = 0
    below: int = 0


def _log(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


# ---- reading -------------------------------------------------------------------------------------
def _decode(path: Path) -> str:
    try:
        # From bytes: reading as text would convert line endings and shift the positions.
        return path.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise InputError(f"{path} is not UTF-8 text") from exc
    except OSError as exc:
        raise InputError(f"cannot read {path}: {exc.strerror}") from exc


def _folder(folder: Path) -> list[Path]:
    files = sorted(
        p
        for p in folder.rglob("*")
        if p.is_file() and not any(part.startswith(".") for part in p.relative_to(folder).parts)
    )
    texts = [p for p in files if p.suffix.lower() in TEXT_SUFFIXES]
    if not texts:
        raise InputError(f"no {' or '.join(TEXT_SUFFIXES)} files in {folder}")
    if others := [p for p in files if p not in set(texts)]:
        kinds = ", ".join(sorted({p.suffix.lower() or "no suffix" for p in others}))
        _log(f"note: {len(others)} other file(s) in {folder} not read ({kinds}); name a .csv directly")
    return texts


def _table(path: Path, text_column: str | None, source_column: str | None) -> Iterator[Text]:
    if text_column is None:
        raise InputError(f"{path} is a table; name the column with the text (--text-column)")
    content = _decode(path)
    csv.field_size_limit(max(csv.field_size_limit(), len(content) + 1))
    try:
        for delimiter in ",;\t":
            reader = csv.DictReader(io.StringIO(content, newline=""), delimiter=delimiter)
            header = list(reader.fieldnames or [])
            if text_column in header:
                break
        else:
            first_line = (content.splitlines() or [""])[0][:200]
            raise InputError(f"{path} has no column {text_column!r}; its first line is: {first_line}")
        if source_column is not None and source_column not in header:
            raise InputError(f"{path} has no column {source_column!r}; columns: {', '.join(header)}")
        for number, record in enumerate(reader, start=1):
            if None in record:  # more cells than the header: the text would be cut off
                raise InputError(
                    f"{path}, record {number} has more cells than the header; "
                    f"texts that contain {delimiter!r} must be in quotation marks"
                )
            source = (record[source_column] or "").strip() if source_column else ""
            yield Text(source or f"{path.as_posix()}#{number}", record[text_column] or "")
    except csv.Error as exc:
        raise InputError(f"{path} is not a readable table: {exc}") from exc


def find_files(inputs: list[Path]) -> list[Path]:
    """The files behind `inputs`, each once, in the order given."""
    found: dict[Path, Path] = {}
    for path in inputs:
        if path.is_dir():
            files = _folder(path)
        elif not path.exists():
            raise InputError(f"{path} does not exist")
        elif path.suffix.lower() in (*TEXT_SUFFIXES, ".csv"):
            files = [path]
        else:
            raise InputError(f"{path}: only .txt, .md and .csv files and folders can be read")
        for file in files:
            found.setdefault(file.resolve(), file)
    return list(found.values())


def read_texts(
    files: list[Path], text_column: str | None = None, source_column: str | None = None
) -> list[Text]:
    texts: list[Text] = []
    for file in files:
        if file.suffix.lower() == ".csv":
            texts += _table(file, text_column, source_column)
        else:
            texts.append(Text(file.as_posix(), _decode(file)))
    return texts


# ---- scoring -------------------------------------------------------------------------------------
def build_listing(
    model: Any,
    texts: list[Text],
    sentence_threshold: float,
    text_threshold: float,
    all_sentences: bool = False,
) -> Listing:
    """Score every text and collect the rows, highest score first."""
    from mobility_model_zoo.productdev.jtbd.span.extractor import SCORE_DIGITS, select_units

    result = Listing(texts=len(texts))
    ranked: list[tuple[float, dict[str, Any]]] = []
    for number, item in enumerate(texts, start=1):
        scored = model.score_units(item.text)[0] if item.text.strip() else []
        kept, relevant = select_units(scored, sentence_threshold, text_threshold)
        if not scored:
            result.empty += 1
        elif not kept:
            result.below += 1
        elif not relevant:
            result.held_back += 1
        else:
            result.with_rows += 1
        listed = {u["start"] for u in kept} if relevant else set()
        text_score = max((u["score"] for u in scored), default=0.0)
        for unit in scored:
            if not all_sentences and unit["start"] not in listed:
                continue
            row = {
                "score": round(unit["score"], SCORE_DIGITS),
                "kind": unit["kind"],
                "quote": item.text[unit["start"] : unit["end"]],
                "source": item.source,
                "start": unit["start"],
                "end": unit["end"],
                **{d: unit[d] for d in model.dimensions},
            }
            if all_sentences:
                row["text_score"] = round(text_score, SCORE_DIGITS)
                row["listed"] = unit["start"] in listed
            ranked.append((unit["score"], row))
        if number % PROGRESS_EVERY == 0 and number < len(texts):
            _log(f"{number} of {len(texts)} texts read")
    ranked.sort(key=lambda pair: -pair[0])  # stable: equal scores keep the input order
    result.rows = [row for _, row in ranked]
    return result


# ---- writing -------------------------------------------------------------------------------------
def _cell(value: Any) -> Any:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str) and value.startswith(FORMULA_START):
        return "'" + value
    return value


def write_rows(path: Path, rows: list[dict[str, Any]], columns: list[str], delimiter: str = ",") -> None:
    if path.suffix.lower() == ".jsonl":
        with path.open("w", encoding="utf-8", newline="\n") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        return
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle, delimiter=delimiter)
        writer.writerow(columns)
        writer.writerows([_cell(row[c]) for c in columns] for row in rows)


# ---- command -------------------------------------------------------------------------------------
def _threshold(value: str) -> float:
    try:
        number = float(value)
    except ValueError:
        number = -1.0
    if not 0.0 <= number <= 1.0:
        raise argparse.ArgumentTypeError(f"{value!r} is not a number from 0 to 1")
    return number


def _delimiter(value: str) -> str:
    if len(value) != 1 or value in '"\r\n':
        raise argparse.ArgumentTypeError("must be one character, for example ';'")
    return value


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="zoo-scout",
        description="Read many texts with scout-large and write one list of the jobs, pains and gains "
        "it finds, with quote, score and source, highest score first. Everything runs on this machine.",
        epilog="What score and thresholds mean: topics/productdev/scout-list.md in the repository.",
    )
    parser.add_argument(
        "inputs", nargs="+", type=Path, metavar="INPUT", help=".txt or .md file, folder of them, or .csv"
    )
    parser.add_argument("--out", type=Path, required=True, help="the list: a .csv or .jsonl file")
    parser.add_argument("--text-column", help="column with the text (.csv input)")
    parser.add_argument("--source-column", help="column that names the source (.csv input)")
    parser.add_argument(
        "--sentence-threshold",
        type=_threshold,
        metavar="X",
        help="lowest score of a listed sentence, 0 to 1 (default: the value stored with the model)",
    )
    parser.add_argument(
        "--text-threshold",
        type=_threshold,
        metavar="X",
        help="score the best sentence of a text must reach before any of its sentences is listed, "
        "0 to 1 (default: the value stored with the model)",
    )
    parser.add_argument(
        "--all-sentences", action="store_true", help="write every sentence with its score"
    )
    parser.add_argument(
        "--delimiter", type=_delimiter, default=",", help="separator of the .csv list (default ,)"
    )
    parser.add_argument("--force", action="store_true", help="overwrite an existing list")
    parser.add_argument("--model", default=MODEL, help=f"repository or folder (default {MODEL})")
    parser.add_argument("--revision", help=f"version of the model (default {REVISION} of {MODEL})")
    parser.add_argument("--device", choices=("cpu", "mps", "cuda"), default="cpu")
    return parser


def _check_out(out: Path, force: bool, files: list[Path]) -> None:
    if out.suffix.lower() not in OUT_SUFFIXES:
        raise InputError(f"--out must end in {' or '.join(OUT_SUFFIXES)}")
    if not out.parent.is_dir():
        raise InputError(f"the folder {out.parent} does not exist")
    if out.is_dir():
        raise InputError(f"{out} is a folder")
    if out.resolve() in {f.resolve() for f in files}:
        raise InputError(f"{out} is also an input")
    if out.exists() and not force:
        raise InputError(f"{out} exists; choose another name or overwrite it with --force")


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        files = find_files(args.inputs)
        _check_out(args.out, args.force, files)
        texts = read_texts(files, args.text_column, args.source_column)
    except InputError as exc:
        _log(f"error: {exc}")
        return 2

    revision = args.revision or (REVISION if args.model == MODEL else None)
    _log(f"loading {args.model}{f' {revision}' if revision else ''}")
    try:
        from mobility_model_zoo.productdev.jtbd.span.extractor import SpanExtractor

        model = SpanExtractor.from_pretrained(args.model, revision=revision, device=args.device)
    except (ImportError, OSError, ValueError, RuntimeError) as exc:
        _log(f"error: the model could not be loaded: {exc}")
        return 1

    defaults = model.thresholds
    sentence = defaults["unit"] if args.sentence_threshold is None else args.sentence_threshold
    text = defaults["relevance"] if args.text_threshold is None else args.text_threshold
    result = build_listing(model, texts, sentence, text, args.all_sentences)
    columns = ["score", "kind", "quote", "source", "start", "end", *model.dimensions]
    if args.all_sentences:
        columns += ["text_score", "listed"]
    write_rows(args.out, result.rows, columns, args.delimiter)
    _log(
        f"{result.texts} texts: {result.with_rows} with listed sentences, "
        f"{result.held_back} held back by the text threshold, "
        f"{result.below} without a sentence at the sentence threshold, {result.empty} empty\n"
        f"sentence threshold {sentence:g}, text threshold {text:g}\n"
        f"{len(result.rows)} rows written to {args.out}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
