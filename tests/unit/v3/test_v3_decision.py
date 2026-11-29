"""The decision rule of the brief, one case per branch (feature 025, T023)."""

import copy
from pathlib import Path

import pytest
import yaml

from mobility_model_zoo.productdev.jtbd.v3 import decision as dc

CRITERIA = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "configs/productdev/jtbd/criteria-pilot-v3.yaml").read_text()
)
KEEP = ["relevant", "kind", "quote", "actor_type", "evidence_type", "evidence_scope"]


def fig(estimate, low, units=40):
    return {"estimate": estimate, "ci_low": low, "ci_high": None, "units": units}


def good():
    return fig(0.95, 0.9)


def all_good():
    return {
        name: good() for group in CRITERIA["pilot_thresholds"]["thresholds"].values() for name in group
    }


# kind_kappa: threshold 0.6, floor 0.4
@pytest.mark.parametrize(
    ("figure", "step", "outcome"),
    [
        (fig(0.9, 0.8, units=29), "pilot", dc.UNDERPOWERED),
        (fig(0.9, 0.8, units=29), "extension", dc.NOT_MEASURED),
        (fig(0.9, 0.8, units=29), "holdout", dc.NOT_MEASURED),
        (fig(0.39, 0.2), "pilot", dc.NOT_PRODUCED),
        (fig(0.5, 0.45), "pilot", dc.REVISE),
        (fig(0.5, 0.45), "extension", dc.REVISE),
        (fig(0.5, 0.45), "holdout", dc.NOT_PRODUCED),
        (fig(0.65, 0.5), "holdout", dc.PRODUCED),
        (fig(0.6, 0.39), "pilot", dc.EXTEND),
        (fig(0.6, 0.39), "extension", dc.NOT_PRODUCED),
        (fig(0.6, 0.4), "pilot", dc.PRODUCED),
    ],
)
def test_branches_of_the_rule(figure, step, outcome):
    assert dc.decide("kind", {"kind_kappa": figure}, CRITERIA, step) == outcome


def test_underpowered_comes_before_the_estimate():
    assert (
        dc.decide("kind", {"kind_kappa": fig(0.1, 0.0, units=10)}, CRITERIA, "pilot") == dc.UNDERPOWERED
    )


def test_no_units_is_underpowered_and_no_estimate_is_not_produced():
    assert (
        dc.decide("means_end", {"means_end_f1": fig(None, None, units=0)}, CRITERIA, "pilot")
        == dc.UNDERPOWERED
    )
    assert (
        dc.decide("means_end", {"means_end_f1": fig(None, None, units=40)}, CRITERIA, "pilot")
        == dc.NOT_PRODUCED
    )


def test_field_with_two_numbers_needs_both():
    both = {"executor_role_filled_kappa": good(), "executor_role_token_f1": good()}
    assert dc.decide("executor_role", both, CRITERIA, "pilot") == dc.PRODUCED
    one_low = {**both, "executor_role_token_f1": fig(0.3, 0.2)}
    assert dc.decide("executor_role", one_low, CRITERIA, "pilot") == dc.NOT_PRODUCED
    one_mid = {**both, "executor_role_token_f1": fig(0.5, 0.45)}
    assert dc.decide("executor_role", one_mid, CRITERIA, "pilot") == dc.REVISE


def test_states_solution_true_items_are_counted_by_min_true_items():
    figures = {"states_solution_kappa": good(), "states_solution_true_f1": fig(0.9, 0.8, units=29)}
    assert dc.decide("states_solution", figures, CRITERIA, "pilot") == dc.UNDERPOWERED


def test_keep_always_stop_stops_that_language_only():
    de = all_good()
    de["kind_kappa"] = fig(0.3, 0.2)
    result = dc.decide_all({"de": de, "en": all_good()}, CRITERIA, "pilot", KEEP)
    assert result["de"]["status"] == dc.PILOT_STOPPED and result["de"]["stopped_by"] == ["kind"]
    assert result["en"]["status"] == dc.DECIDED and result["en"]["stopped_by"] == []
    assert "kind" in result["de"]["absent_fields"]


def test_keep_always_stop_counts_not_measured_after_extension():
    de = all_good()
    de["relevance_kappa"] = fig(0.9, 0.8, units=20)
    assert dc.decide_all({"de": de}, CRITERIA, "pilot", KEEP)["de"]["status"] == dc.OPEN
    result = dc.decide_all({"de": de}, CRITERIA, "extension", KEEP)
    assert result["de"]["status"] == dc.PILOT_STOPPED and result["de"]["stopped_by"] == ["relevant"]


def test_per_language_outcomes_are_independent():
    de, en = all_good(), all_good()
    en["mode_masi_alpha"] = fig(0.2, 0.1)
    result = dc.decide_all({"de": de, "en": en}, CRITERIA, "pilot", KEEP)
    assert result["de"]["fields"]["mode"]["outcome"] == dc.PRODUCED
    assert result["en"]["fields"]["mode"]["outcome"] == dc.NOT_PRODUCED
    assert result["en"]["status"] == dc.DECIDED  # mode is not keep_always
    assert result["en"]["absent_fields"] == ["mode"]


def test_job_kind_collapses_before_it_is_dropped():
    figures = all_good()
    figures["job_kind_kappa"] = fig(0.2, 0.1)
    figures["job_kind_collapsed_kappa"] = fig(0.7, 0.5)
    field = dc.decide_all({"de": figures}, CRITERIA, "pilot", KEEP)["de"]["fields"]["job_kind"]
    assert field == {
        "outcome": dc.PRODUCED,
        "collapsed": True,
        "numbers": {"job_kind_collapsed_kappa": dc.PRODUCED},
    }
    figures["job_kind_collapsed_kappa"] = fig(0.2, 0.1)
    field = dc.decide_all({"de": figures}, CRITERIA, "pilot", KEEP)["de"]["fields"]["job_kind"]
    assert field["outcome"] == dc.NOT_PRODUCED and field["collapsed"] is True


def test_any_open_field_keeps_the_language_open():
    figures = all_good()
    figures["order_f1"] = fig(0.6, 0.2)
    result = dc.decide_all({"de": figures}, CRITERIA, "pilot", KEEP)["de"]
    assert result["fields"]["order"]["outcome"] == dc.EXTEND and result["status"] == dc.OPEN


def test_thresholds_come_from_the_criteria_file():
    changed = copy.deepcopy(CRITERIA)
    changed["pilot_thresholds"]["thresholds"]["core"]["kind_kappa"] = {"threshold": 0.9, "floor": 0.8}
    figure = {"kind_kappa": fig(0.7, 0.6)}
    assert dc.decide("kind", figure, CRITERIA, "pilot") == dc.PRODUCED
    assert dc.decide("kind", figure, changed, "pilot") == dc.NOT_PRODUCED


def test_every_threshold_belongs_to_a_field_and_min_units_matches_the_text():
    names = {n for group in CRITERIA["pilot_thresholds"]["thresholds"].values() for n in group}
    assert names == {n for numbers in dc.FIELD_NUMBERS.values() for n in numbers}
    assert f"fewer than {dc.MIN_UNITS}" in CRITERIA["pilot_thresholds"]["decision"]
