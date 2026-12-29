"""Optional field `sub_areas`: schema, vocabulary, K1, query and coverage report (feature 009)."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from mobility_model_zoo.catalog import reports
from mobility_model_zoo.catalog.model import SCHEMA_DIR, load, ordered, vocab
from mobility_model_zoo.catalog.query import select
from mobility_model_zoo.catalog.validate import k1
from mobility_model_zoo.release.cli import app

REPO = Path(__file__).resolve().parents[2]
CONTRACT = REPO / "specs" / "009-mobility-dataset-index" / "contracts" / "entry.schema.json"
STATE = {"scheme": "iso3166-2", "code": "DE-ST"}
CITY = {"scheme": "de-ags", "code": "15003"}


def _entry(catalog_dir, *subs, area="DE", eid="pl-stat-transport-tables"):
    e = load(catalog_dir).entries[eid]
    e["origin_area"] = area
    if subs:
        e["sub_areas"] = list(subs)
    return e


def _fails(entry):
    return [f.line() for f in k1(entry) if f.severity == "fail"]


def test_contract_and_package_schema_are_the_same():
    assert CONTRACT.read_text("utf-8") == (SCHEMA_DIR / "entry.schema.json").read_text("utf-8")


def test_vocabulary():
    v = vocab()
    assert len(v.sub_areas["iso3166-2"]) == 16 == len(set(v.ags_prefixes.values()))
    assert all(code.startswith("DE-") for code in v.sub_areas["iso3166-2"])
    assert all(len(prefix) == 2 and prefix.isdigit() for prefix in v.ags_prefixes.values())
    assert v.ags_prefixes["DE-ST"] == "15"
    districts = v.sub_areas["de-ags"]
    assert all(isinstance(code, str) and code.isdigit() and len(code) in (5, 8) for code in districts)
    assert len([code for code in districts if len(code) == 5 and code.startswith("15")]) == 14
    assert districts["15003"].startswith("Magdeburg")


def test_valid_and_optional(catalog_dir):
    assert _fails(_entry(catalog_dir)) == []
    assert _fails(_entry(catalog_dir, STATE, CITY)) == []


@pytest.mark.parametrize(
    ("sub", "area", "text"),
    [
        ({"scheme": "nuts", "code": "DEE03"}, "DE", "sub_areas[0].scheme"),
        ({"scheme": "iso3166-2", "code": "DE-XX"}, "DE", "not in vocab sub-areas (iso3166-2)"),
        ({"scheme": "de-ags", "code": "15999"}, "DE", "not in vocab sub-areas (de-ags)"),
        ({"scheme": "de-ags", "code": "DE-ST"}, "DE", "not in vocab sub-areas (de-ags)"),
        ({"scheme": "de-ags", "code": 15003}, "DE", "is not of type 'string'"),
        ({"scheme": "de-ags"}, "DE", "'code' is a required property"),
        ({**CITY, "name": "x"}, "DE", "Additional properties"),
        (STATE, "PL", "'DE-ST' is not in origin_area 'PL'"),
        (STATE, "EU", "'DE-ST' is not in origin_area 'EU'"),
        (CITY, "PL", "de-ags needs origin_area 'DE'"),
    ],
)
def test_k1_rejects(catalog_dir, sub, area, text):
    lines = _fails(_entry(catalog_dir, sub, area=area))
    assert any(text in line for line in lines), lines


def test_query_state_includes_its_districts():
    def entry(eid, *subs):
        return {"id": eid, "sub_areas": list(subs)} if subs else {"id": eid}

    entries = [
        entry("city", CITY),
        entry("municipality", {"scheme": "de-ags", "code": "15003000"}),
        entry("none"),
        entry("other-state", {"scheme": "iso3166-2", "code": "DE-SN"}),
        entry("other-district", {"scheme": "de-ags", "code": "14612"}),
        entry("state", STATE),
    ]

    def ids(*codes):
        return [e["id"] for e in select(entries, sub_area=list(codes))]

    assert ids("DE-ST") == ["city", "municipality", "state"]
    assert ids("DE-SN") == ["other-district", "other-state"]
    assert ids("15003") == ["city", "municipality"]
    assert ids("15001", "DE-SN") == ["other-district", "other-state"]
    assert ids("DE-XX") == []
    assert len(ids()) == len(entries)


def _query(catalog_dir, code):
    args = ["catalog", "--catalog", str(catalog_dir), "query", "--sub-area", code, "--format", "ids"]
    return CliRunner().invoke(app, args)


def test_cli_query_and_report(catalog_dir):
    cat = load(catalog_dir)
    assert "sub-national" not in reports.render_coverage(reports.coverage(cat))
    entry = _entry(catalog_dir, CITY)
    keys = list(ordered(entry))
    assert keys.index("sub_areas") == keys.index("origin_area") + 1
    cat.write_entry(entry)
    res = _query(catalog_dir, "DE-ST")
    assert res.exit_code == 0 and res.stdout.split() == [entry["id"]]
    assert _query(catalog_dir, "DE-SN").stdout.split() == []
    rep = reports.coverage(load(catalog_dir))
    assert rep["by_sub_area"] == {"15003": 1}
    assert "## By sub-national area" in reports.render_coverage(rep)
