"""The pilot-v3 manifest and state machine (feature 025, T032, contracts/benchmark-manifest-v3.md)."""

import dataclasses
import itertools

import pytest
import yaml
from helpers import pilot
from v3_helpers import copy_v3_fixture

from mobility_model_zoo.productdev.jtbd import guideline_package as gp
from mobility_model_zoo.productdev.jtbd.config import load_settings
from mobility_model_zoo.productdev.jtbd.errors import FrozenHashMismatch, ValidationFailed
from mobility_model_zoo.productdev.jtbd.v3 import bench, decision, passes

LABEL = ("label", "--role", "reference", "--backend", "mock", "--model", "mock-a", "--split")
KEEP = ["relevant", "kind", "quote", "actor_type", "evidence_type", "evidence_scope"]


def test_every_listed_transition_is_allowed_and_no_other():
    for a, b in itertools.product(bench.STATES, repeat=2):
        manifest = {"state": a}
        if (a, b) in bench.TRANSITIONS:
            bench.transition(manifest, b, "test")
            assert manifest["state"] == b and manifest["events"][-1]["event"] == "test"
        else:
            with pytest.raises(ValidationFailed):
                bench.transition(manifest, b, "test")


def test_freeze_records_the_contract_keys_and_runs_once(tmp_path):
    config = copy_v3_fixture(tmp_path)
    settings = load_settings(config)
    manifest = bench.load_manifest(settings)
    assert manifest["state"] == "criteria_frozen"
    for key in (
        *bench.FROZEN_KEYS,
        "frozen_at",
        "runs",
        "outcomes",
        "absent_fields",
        "stopped",
        "revisions",
    ):
        assert key in manifest
    assert len(manifest["chunks"]) == 16 and manifest["package"]["approved_by"] == "Fixture Owner"
    pilot(config, "v3", "freeze-criteria", expect=1)


def _criteria(config):
    path = config.parent / "criteria-pilot-v3.yaml"
    return path, yaml.safe_load(path.read_text())


@pytest.mark.parametrize("change", ["threshold", "extra_key", "no_role_words"])
def test_freeze_refuses_criteria_that_differ_from_the_brief(tmp_path, change):
    config = copy_v3_fixture(tmp_path, freeze=False)
    pilot(config, "v3", "sample")
    path, criteria = _criteria(config)
    if change == "threshold":
        criteria["pilot_thresholds"]["thresholds"]["core"]["kind_kappa"]["floor"] = 0.3
    elif change == "extra_key":
        criteria["min_units"] = 30
    else:
        criteria["role_words"]["en"] = []
    path.write_text(yaml.safe_dump(criteria, allow_unicode=True))
    pilot(config, "v3", "freeze-criteria", expect=1)


def test_real_configs_need_role_word_approval_and_training_datasets(tmp_path):
    config = copy_v3_fixture(tmp_path, freeze=False)
    real = dataclasses.replace(load_settings(config), test_fixture=False)
    with pytest.raises(ValidationFailed, match="owner"):
        bench.check_criteria(real)
    with pytest.raises(ValidationFailed, match="training"):
        bench.check_separation(real)
    path, criteria = _criteria(config)
    criteria["role_words"]["approval"] = "Fixture Owner, 2026-11-29, in a pop-up"
    path.write_text(yaml.safe_dump(criteria, allow_unicode=True))
    bench.check_criteria(dataclasses.replace(load_settings(config), test_fixture=False))


@pytest.mark.parametrize("what", ["chunk", "criteria", "budget", "samples"])
def test_changed_frozen_input_gives_exit_3(tmp_path, what):
    config = copy_v3_fixture(tmp_path)
    work = config.parent
    target = {
        "chunk": work / "store/chunks/ch-101.json",
        "criteria": work / "criteria-pilot-v3.yaml",
        "budget": work / "budget.yaml",
        "samples": work / "benchmarks/mini-v3/samples.json",
    }[what]
    if what == "chunk":
        target.write_text(target.read_text().replace("Im Dorf", "Im Ort"))
    elif what == "samples":
        target.write_text(target.read_text().replace('"seed": 7', '"seed": 8'))
    elif what == "criteria":
        target.write_text(target.read_text().replace("resamples: 200", "resamples: 300"))
    else:  # a YAML comment alone does not change the canonical hash; a value does
        target.write_text(target.read_text().replace("budget_eur: 25", "budget_eur: 30"))
    pilot(config, *LABEL, "pilot", expect=3)


def test_changed_schema_or_instructions_give_exit_3(tmp_path, monkeypatch):
    config = copy_v3_fixture(tmp_path)
    settings = load_settings(config)
    monkeypatch.setattr(passes.v3, "labeler_schema_sha256", lambda n: "0" * 64)
    with pytest.raises(FrozenHashMismatch, match="labeler_schema_sha256"):
        bench.verify(settings)
    monkeypatch.undo()
    pass1 = config.parent / "package/instructions/pass1.md"
    pass1.write_text(pass1.read_text() + "x")
    pilot(config, *LABEL, "pilot", expect=3)  # the package check sees it first


def _decided(fields_by_lang):
    out = {}
    for lang, overrides in fields_by_lang.items():
        fields = {f: {"outcome": decision.PRODUCED} for f in decision.FIELD_NUMBERS}
        fields.update({f: {"outcome": o} for f, o in overrides.items()})
        out[lang] = {"fields": fields}
    return out


def _at_state(settings, state):
    manifest = bench.load_manifest(settings)
    manifest["state"] = state
    bench.save_manifest(settings, manifest)


def test_decide_moves_to_revise_and_the_holdout_redecides_revised_fields_only(tmp_path):
    config = copy_v3_fixture(tmp_path)
    settings = load_settings(config)
    _at_state(settings, "pilot_labeled")
    out = bench.after_decide(settings, "pilot", _decided({"de": {"mode": "revise"}, "en": {}}), KEEP)
    assert out["state"] == "revise"
    pilot(config, *LABEL, "holdout", expect=1)  # locked until the revision is recorded
    pilot(config, "v3", "revise", "--rationale", "mode values merged", expect=1)  # package unchanged

    brief = config.parent / "brief.yaml"
    data = yaml.safe_load(brief.read_text())
    data["pass_instructions"]["pass2"] = (
        "Fixture pass 2, revised: return the attributes of the given items."
    )
    brief.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False))
    gp.assemble(brief, config.parent / "examples.yaml", config.parent / "package")
    pilot(config, "v3", "revise", "--rationale", "mode values merged", expect=7)  # not approved yet
    gp.approve(config.parent / "package", "Fixture Owner")
    result = pilot(config, "v3", "revise", "--rationale", "mode values merged")
    assert result == {"state": "revise", "fields": ["mode"]}
    pilot(config, "v3", "revise", "--rationale", "again", expect=1)  # once only
    manifest = bench.load_manifest(settings)
    assert len(manifest["revisions"]) == 1 and manifest["revisions"][0]["previous_package"]
    pilot(config, *LABEL, "holdout")  # unlocked, on the revised package

    out = bench.after_decide(
        settings,
        "holdout",
        _decided({"de": {"mode": "produced", "kind": "not_produced"}, "en": {}}),
        KEEP,
    )
    manifest = bench.load_manifest(settings)
    assert out["state"] == "decided"
    assert manifest["outcomes"]["de"]["mode"] == "produced"
    assert manifest["outcomes"]["de"]["kind"] == "produced"  # not revised, so not decided again
    assert manifest["stopped"] == {"de": None, "en": None}


def test_keep_always_stop_is_per_language(tmp_path):
    settings = load_settings(copy_v3_fixture(tmp_path))
    _at_state(settings, "pilot_labeled")
    out = bench.after_decide(
        settings, "pilot", _decided({"de": {"kind": "not_produced"}, "en": {}}), KEEP
    )
    assert out["state"] == "decided" and out["stopped"] == {"de": "kind", "en": None}
    assert out["absent_fields"] == {"de": ["kind"], "en": []}


def test_decide_in_the_wrong_state_is_refused(tmp_path):
    settings = load_settings(copy_v3_fixture(tmp_path))
    with pytest.raises(ValidationFailed):
        bench.after_decide(settings, "pilot", _decided({"de": {}, "en": {}}), KEEP)
