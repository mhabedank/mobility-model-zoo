"""`zoo-scout`: reading, thresholds and the written list (feature 028).

Invented texts, a tiny random model and scripted scores: technique only, no judgment on content.
"""

import csv
import json
import subprocess
import sys

import pytest
import yaml

from mobility_model_zoo.productdev.jtbd.span import SpanExtractor, listing
from mobility_model_zoo.productdev.jtbd.span.units import units

A = "Der Bus kommt spät. Ich warte oft."
B = "- The charger is broken; we wait."


class Scripted:
    """Stands in for the model: every sentence gets the next score of its text."""

    dimensions = ["actor_type"]
    thresholds = {"unit": 0.5, "relevance": 0.7}

    def __init__(self, scores):
        self.scores = scores

    def score_units(self, text):
        return [{"start": a, "end": b, "score": s, "kind": "pain", "actor_type": "worker"}
                for (a, b), s in zip(units(text), self.scores[text], strict=True)], 0.5


@pytest.fixture
def scripted(monkeypatch):
    model = Scripted({A: [0.6, 0.9], B: [0.65, 0.2], "Kurz.": [0.1]})
    monkeypatch.setattr(SpanExtractor, "from_pretrained", classmethod(lambda cls, *a, **k: model))
    return model


@pytest.fixture
def no_model(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("the model must not be loaded")

    monkeypatch.setattr(SpanExtractor, "from_pretrained", fail)


@pytest.fixture
def work(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "texts/sub").mkdir(parents=True)
    (tmp_path / "texts/a.txt").write_text(A, encoding="utf-8")
    (tmp_path / "texts/sub/b.md").write_text(B, encoding="utf-8")
    (tmp_path / "texts/c.txt").write_text("Kurz.", encoding="utf-8")
    (tmp_path / "texts/d.txt").write_text(" \n", encoding="utf-8")
    return tmp_path


def run(*args):
    return listing.main([str(a) for a in args])


def read_csv(path, delimiter=","):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle, delimiter=delimiter))


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


# ---- the list ------------------------------------------------------------------------------------
def test_defaults_match_extract_on_files_and_tables(tiny_span_model, work):
    with (work / "r.csv").open("w", encoding="utf-8", newline="") as handle:
        csv.writer(handle).writerows([["url", "text"], ["https://example.org/1", A + "\r\n\r\n" + B]])
    model_dir = tiny_span_model()
    assert run("texts", "r.csv", "--text-column", "text", "--source-column", "url",
               "--out", "list.jsonl", "--model", model_dir) == 0
    rows = read_jsonl(work / "list.jsonl")
    texts = {"texts/a.txt": A, "texts/sub/b.md": B, "texts/c.txt": "Kurz.",
             "https://example.org/1": A + "\r\n\r\n" + B}
    assert {r["source"] for r in rows} == set(texts)
    assert all(texts[r["source"]][r["start"]:r["end"]] == r["quote"] for r in rows)
    assert [r["score"] for r in rows] == sorted((r["score"] for r in rows), reverse=True)
    model = SpanExtractor.from_pretrained(model_dir)
    for source, text in texts.items():
        ours = sorted(({k: v for k, v in r.items() if k != "source"}
                       for r in rows if r["source"] == source), key=lambda r: r["start"])
        assert ours == model.extract(text)["items"]


def test_order_thresholds_and_summary(scripted, work, capsys):
    assert run("texts", "--out", "list.csv") == 0
    rows = read_csv(work / "list.csv")
    assert [(r["score"], r["quote"]) for r in rows] == [
        ("0.9", "Ich warte oft."), ("0.6", "Der Bus kommt spät.")]
    err = capsys.readouterr().err
    assert "4 texts: 1 with listed sentences, 1 held back by the text threshold, " \
           "1 without a sentence at the sentence threshold, 1 empty" in err
    assert "sentence threshold 0.5, text threshold 0.7" in err


def test_each_threshold_can_be_set(scripted, work):
    assert run("texts", "--out", "t.jsonl", "--text-threshold", "0.65") == 0
    assert [r["score"] for r in read_jsonl(work / "t.jsonl")] == [0.9, 0.65, 0.6]
    assert run("texts", "--out", "s.jsonl", "--sentence-threshold", "0.1") == 0
    assert [r["score"] for r in read_jsonl(work / "s.jsonl")] == [0.9, 0.6]
    assert run("texts", "--out", "z.jsonl", "--sentence-threshold", "0", "--text-threshold", "0") == 0
    assert [r["score"] for r in read_jsonl(work / "z.jsonl")] == [0.9, 0.65, 0.6, 0.2, 0.1]


def test_all_sentences_marks_the_normal_list(scripted, work):
    assert run("texts", "--out", "all.csv", "--all-sentences") == 0
    rows = read_csv(work / "all.csv")
    assert [(r["score"], r["text_score"], r["listed"]) for r in rows] == [
        ("0.9", "0.9", "true"), ("0.65", "0.65", "false"), ("0.6", "0.9", "true"),
        ("0.2", "0.65", "false"), ("0.1", "0.1", "false")]


def test_no_rows_is_a_valid_list(scripted, work):
    assert run("texts/c.txt", "--out", "list.csv") == 0
    assert read_csv(work / "list.csv") == []
    assert "score,kind,quote,source,start,end,actor_type" in (work / "list.csv").read_text("utf-8-sig")


def test_formula_cells_are_marked_in_csv_only(scripted, work):
    args = ("texts/sub/b.md", "--text-threshold", "0", "--out")
    assert run(*args, "list.csv", "--delimiter", ";") == 0
    assert run(*args, "list.jsonl") == 0
    assert read_csv(work / "list.csv", ";")[0]["quote"] == "'- The charger is broken;"
    assert read_jsonl(work / "list.jsonl")[0]["quote"] == "- The charger is broken;"


@pytest.mark.parametrize("suffix", ["csv", "jsonl"])
def test_special_characters_survive(tmp_path, suffix):
    quote = 'Er sagte: "Nein",\r\ndann; fuhr\nder Bus.\rEnde'
    listing.write_rows(tmp_path / f"l.{suffix}", [{"quote": quote}], ["quote"])
    rows = read_csv(tmp_path / "l.csv") if suffix == "csv" else read_jsonl(tmp_path / "l.jsonl")
    assert rows == [{"quote": quote}]


# ---- reading -------------------------------------------------------------------------------------
@pytest.mark.parametrize("delimiter", [",", ";", "\t"])
def test_table_separators_sources_and_empty_cells(tmp_path, delimiter):
    path = tmp_path / "r.csv"
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        csv.writer(handle, delimiter=delimiter).writerows(
            [["text", "url"], ["Eins, zwei; drei", "u1"], ["Vier", ""], ["", "u3"]])
    got = listing.read_texts([path], "text", "url")
    assert got == [listing.Text("u1", "Eins, zwei; drei"),
                   listing.Text(f"{path.as_posix()}#2", "Vier"), listing.Text("u3", "")]


def test_long_cell_is_read(tmp_path):
    (tmp_path / "r.csv").write_text("text\n" + "a" * 200_000 + "\n")
    assert len(listing.read_texts([tmp_path / "r.csv"], "text")[0].text) == 200_000


def test_file_named_twice_is_read_once_and_other_files_are_reported(work, capsys):
    (work / "texts/r.csv").write_text("text\nx\n")
    (work / "texts/.hidden.txt").write_text("x")
    files = listing.find_files([work / "texts/a.txt", work / "texts"])
    assert [f.name for f in files] == ["a.txt", "c.txt", "d.txt", "b.md"]
    assert "1 other file(s)" in capsys.readouterr().err


@pytest.mark.parametrize(("args", "message"), [
    (["missing.txt"], "does not exist"),
    (["bad.txt"], "not UTF-8"),
    (["x.pdf"], "only .txt"),
    (["empty"], "no .txt or .md files"),
    (["r.csv"], "--text-column"),
    (["r.csv", "--text-column", "body"], "no column 'body'"),
    (["r.csv", "--text-column", "text", "--source-column", "url"], "no column 'url'"),
    (["cut.csv", "--text-column", "text"], "more cells than the header"),
    (["texts", "--out", "old.csv"], "exists"),
    (["texts", "--out", "list.xlsx"], "must end in"),
    (["texts", "--out", "nowhere/list.csv"], "does not exist"),
    (["r.csv", "--text-column", "text", "--out", "r.csv", "--force"], "also an input"),
])
def test_wrong_input_stops_before_the_model(no_model, work, capsys, args, message):
    (work / "bad.txt").write_bytes(b"\xff\xfe\x00")
    (work / "x.pdf").write_bytes(b"x")
    (work / "empty").mkdir()
    (work / "r.csv").write_text("id,text\n1,x\n")
    (work / "cut.csv").write_text("id,text\n1,one, two\n")
    (work / "old.csv").write_text("notes")
    if "--out" not in args:
        args = [*args, "--out", "list.csv"]
    assert run(*args) == 2
    assert message in capsys.readouterr().err
    assert (work / "old.csv").read_text() == "notes"


@pytest.mark.parametrize("value", ["1.5", "-0.1", "nan", "high"])
@pytest.mark.parametrize("option", ["--sentence-threshold", "--text-threshold"])
def test_threshold_outside_0_to_1_is_refused(no_model, work, option, value):
    with pytest.raises(SystemExit) as exc:
        run("texts", "--out", "list.csv", f"{option}={value}")
    assert exc.value.code == 2


def test_force_overwrites(scripted, work):
    (work / "list.csv").write_text("old")
    assert run("texts", "--out", "list.csv", "--force") == 0
    assert len(read_csv(work / "list.csv")) == 2


def test_model_that_cannot_be_loaded(work, capsys):
    assert run("texts", "--out", "list.csv", "--model", work / "texts") == 1
    assert "could not be loaded" in capsys.readouterr().err
    assert not (work / "list.csv").exists()


# ---- package -------------------------------------------------------------------------------------
def test_import_needs_no_development_tools():
    code = ("import sys, mobility_model_zoo.productdev.jtbd.span.listing\n"
            "print([m for m in ('torch', 'pydantic', 'typer', 'yaml', 'pandas') if m in sys.modules])")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "[]"


def test_default_version_is_a_published_release(request):
    path = request.config.rootpath / f"zoo/models/scout-large/releases/{listing.REVISION[1:]}.yaml"
    assert yaml.safe_load(path.read_text())["version"] == listing.REVISION[1:]
