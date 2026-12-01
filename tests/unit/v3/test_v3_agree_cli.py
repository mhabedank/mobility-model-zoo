"""`jtbd v3 agree | decide | extend-enriched | report` on the mocked mini corpus (025, T027, T033)."""

import json

from helpers import pilot
from v3_helpers import copy_v3_fixture

from mobility_model_zoo.productdev.jtbd.config import load_settings
from mobility_model_zoo.productdev.jtbd.v3 import bench, passes


def _label(config, model, split):
    pilot(
        config, "label", "--role", "reference", "--backend", "mock", "--model", model, "--split", split
    )


def test_pilot_extension_decide_and_report_chain(tmp_path):
    config = copy_v3_fixture(tmp_path)
    settings = load_settings(config)

    pilot(config, "v3", "agree", "--step", "pilot", expect=1)  # no reference runs yet
    pilot(config, "v3", "decide", "--step", "pilot", expect=1)  # nothing to decide
    for model in ("mock-a", "mock-b"):
        _label(config, model, "pilot")
        _label(config, model, "enriched")
    out = pilot(config, "v3", "agree", "--step", "pilot")
    assert out["languages"] == {"de": {"core": 4, "links": 5}, "en": {"core": 4, "links": 5}}
    assert bench.state(settings) == "pilot_labeled"
    agreement = json.loads((settings.data_dir / "analysis/pilot/agreement.json").read_text())
    assert agreement["bootstrap"]["seed"] == 7 and {r["split"] for r in agreement["runs"]} == {
        "pilot",
        "enriched",
    }
    de = agreement["languages"]["de"]["figures"]["item_matching_f1"]
    assert de["units"] > 0 and de["ci_low"] is not None

    decided = pilot(config, "v3", "decide", "--step", "pilot")
    assert decided["state"] == "pilot_labeled"  # few units: underpowered, so the extension is pending
    manifest = bench.load_manifest(settings)
    assert manifest["outcomes"]["de"]["relevant"] == "underpowered" and manifest["stopped"]["de"] is None
    pilot(config, "v3", "agree", "--step", "extension", expect=1)  # not extended yet

    added = pilot(config, "v3", "extend-enriched")["added"]
    assert added == {"de": 1, "en": 1}
    pilot(config, "v3", "extend-enriched", expect=1)  # once only
    samples = json.loads((passes.bench_dir(settings) / "samples.json").read_text())
    for lang in ("de", "en"):
        data = samples[lang]
        assert len(data["enriched"] + data["enriched_extension"]) == 2
        assert not set(data["enriched_extension"]) & set(data["pilot"] + data["holdout"])
    for model in ("mock-a", "mock-b"):
        _label(config, model, "enriched")
    out = pilot(config, "v3", "agree", "--step", "extension")
    links = {k: v["links"] for k, v in out["languages"].items()}
    assert links == {"de": 6, "en": 6}  # the extension chunks were labeled
    decided = pilot(config, "v3", "decide", "--step", "extension")
    assert decided["state"] == "decided"
    manifest = bench.load_manifest(settings)
    assert manifest["outcomes"]["de"]["relevant"] == "not_measured"
    assert manifest["stopped"] == {"de": "relevant", "en": "relevant"}
    assert "relevant" in manifest["absent_fields"]["de"]
    assert set(manifest["runs"]) == {"pilot", "extension"}

    report = pilot(config, "v3", "report")
    text = (passes.bench_dir(settings) / "report.md").read_text()
    assert report["steps"] == ["pilot", "extension"] and "### German (de)" in text
    assert "Link prevalence" in text and "Total cost: EUR" in text and "pilot_stopped" in text


def test_agree_refuses_an_unknown_step(tmp_path):
    config = copy_v3_fixture(tmp_path)
    pilot(config, "v3", "agree", "--step", "final", expect=1)
