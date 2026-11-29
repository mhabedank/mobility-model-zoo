"""`jtbd v3 agree | decide | report` on the mocked mini corpus (feature 025, T027)."""

import json

from helpers import pilot
from v3_helpers import copy_v3_fixture

from mobility_model_zoo.productdev.jtbd.config import load_settings
from mobility_model_zoo.productdev.jtbd.v3 import passes

SAMPLES = {
    "de": {"pilot": ["ch-101", "ch-102", "ch-103", "ch-104"], "enriched": []},
    "en": {"pilot": ["ch-105", "ch-106", "ch-107", "ch-108"], "enriched": []},
}


def _label(config, model):
    pilot(
        config, "label", "--role", "reference", "--backend", "mock", "--model", model, "--split", "pilot"
    )


def test_agree_decide_report_chain(tmp_path):
    config = copy_v3_fixture(tmp_path)
    settings = load_settings(config)
    bench = passes.bench_dir(settings)
    bench.mkdir(parents=True, exist_ok=True)
    (bench / "samples.json").write_text(json.dumps(SAMPLES))

    pilot(config, "v3", "agree", "--step", "pilot", expect=1)  # no reference runs yet
    _label(config, "mock-a")
    _label(config, "mock-b")
    out = pilot(config, "v3", "agree", "--step", "pilot")
    assert out["languages"] == {"de": {"core": 4, "links": 4}, "en": {"core": 4, "links": 4}}
    agreement = json.loads((settings.data_dir / "analysis/pilot/agreement.json").read_text())
    assert agreement["bootstrap"]["seed"] and {r["split"] for r in agreement["runs"]} == {"pilot"}
    de = agreement["languages"]["de"]["figures"]["item_matching_f1"]
    assert de["units"] > 0 and de["ci_low"] is not None

    decided = pilot(config, "v3", "decide", "--step", "pilot")
    assert set(decided) == {"de", "en"}  # a few units only: keep_always fields underpowered
    decision = json.loads((settings.data_dir / "analysis/pilot/decision.json").read_text())
    assert decision["languages"]["de"]["fields"]["relevant"]["outcome"] == "underpowered"

    report = pilot(config, "v3", "report")
    text = (bench / "report.md").read_text()
    assert report["steps"] == ["pilot"] and "### German (de)" in text and "### English (en)" in text
    assert "Link prevalence" in text and "Total cost: EUR" in text


def test_agree_refuses_an_unknown_step(tmp_path):
    config = copy_v3_fixture(tmp_path)
    pilot(config, "v3", "agree", "--step", "final", expect=1)
