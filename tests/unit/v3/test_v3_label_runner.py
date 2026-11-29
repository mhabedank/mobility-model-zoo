"""`jtbd label` with a v3 config: gates, splits, manifest and estimate (feature 025, T016)."""

import json

from helpers import pilot, run_ids
from v3_helpers import copy_v3_fixture

from mobility_model_zoo.productdev.jtbd.config import load_settings
from mobility_model_zoo.productdev.jtbd.labeling import runner
from mobility_model_zoo.productdev.jtbd.v3 import schema as v3_schema

LABEL = ("label", "--role", "reference", "--backend", "mock", "--model", "mock-a", "--split", "pilot")


def test_mock_run_labels_every_chunk_in_three_passes(tmp_path):
    config = copy_v3_fixture(tmp_path)
    result = pilot(config, *LABEL)
    assert result["status"] == "complete" and result["processed_now"] == 8
    settings = load_settings(config)
    run = settings.runs_dir / run_ids(config)["mock-a"]
    manifest = json.loads((run / "manifest.json").read_text())
    extra = manifest["settings"]
    assert extra["passes"] == [1, 2, 3]
    assert extra["labeler_schema_sha256"] == {
        str(n): v3_schema.labeler_schema_sha256(n) for n in (1, 2, 3)
    }
    assert set(extra["instructions_sha256"]) == {"1", "2", "3"}
    assert len(extra["package_manifest_sha256"]) == 64
    parsed = json.loads((run / "parsed" / "ch-103.json").read_text())
    assert len(parsed["items"]) == 4 and len(parsed["links"]) == 2
    assert json.loads((run / "parsed" / "ch-102.json").read_text())["items"] == []


def test_gates_come_in_order(tmp_path):
    config = copy_v3_fixture(tmp_path, approve=False, freeze=False)
    models = config.parent / "models.yaml"
    models.write_text(
        models.read_text()
        + (
            "- model_id: claude-x\n  family: anthropic-claude\n  backend: mock\n"
            "  host: local\n  role: reference\n"
        )
    )
    pilot(config, "label", "--role", "reference", "--backend", "mock", "--model", "claude-x", expect=7)
    pilot(config, *LABEL, expect=7)  # unapproved package with Claude drafts
    package = config.parent / "package"
    from mobility_model_zoo.productdev.jtbd import guideline_package as gp

    gp.approve(package, "Fixture Owner")
    (package / "instructions" / "pass1.md").write_text("changed\n", encoding="utf-8")
    pilot(config, *LABEL, expect=3)  # changed package


def test_holdout_full_and_v1_splits_are_locked(tmp_path):
    config = copy_v3_fixture(tmp_path)
    base = LABEL[:-2]
    pilot(config, *base, "--split", "holdout", expect=1)
    pilot(config, *base, "--split", "full", expect=1)
    pilot(config, *base, "--split", "main", expect=1)
    pilot(config, *base, "--split", "enriched")  # allowed with the pilot


def test_unfrozen_benchmark_and_v1_freeze_are_refused(tmp_path):
    config = copy_v3_fixture(tmp_path, freeze=False)
    pilot(config, *LABEL, expect=1)
    pilot(config, "freeze", expect=2)


def test_estimate_counts_three_calls_per_chunk(tmp_path):
    config = copy_v3_fixture(tmp_path)
    settings = load_settings(config)
    entry = settings.model("mock-a")
    calls = []
    original = runner.budget.estimate_run

    def spy(settings_, entry_, n, *args):
        calls.append(n)
        return original(settings_, entry_, n, *args)

    runner.budget.estimate_run = spy
    try:
        runner.estimate_for(settings, entry, 8, "pilot")
    finally:
        runner.budget.estimate_run = original
    assert calls == [24]
