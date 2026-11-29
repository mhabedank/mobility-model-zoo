"""Agreement statistics of pilot-v3 against a hand-computed fixture (feature 025, T022, SC-002)."""

import json
from pathlib import Path

import pytest

from mobility_model_zoo.productdev.jtbd import metrics
from mobility_model_zoo.productdev.jtbd.v3 import agreement as ag

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "v3-agreement"


def _load(name):
    return json.loads((FIXTURE / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def data():
    texts = {cid: v["text"] for cid, v in _load("texts.json").items()}
    return (
        texts,
        {"a": _load("a.json"), "b": _load("b.json")},
        _load("samples.json"),
        _load("expected.json"),
    )


def _score(data, language, resamples=0, seed=0):
    texts, outputs, samples, _ = data
    sets = ag.step_samples(samples[language], "pilot")
    return ag.score_language(texts, outputs, sets, resamples=resamples, seed=seed)


def _close(actual, expected):
    if expected is None:
        return actual is None
    return actual is not None and round(actual, 3) == pytest.approx(expected, abs=1e-9)


@pytest.mark.parametrize("language", ["de", "en"])
def test_figures_match_the_hand_computed_values(data, language):
    result = _score(data, language)
    expected = data[3][language]
    for name, want in expected["figures"].items():
        got = result["figures"][name]
        assert _close(got["estimate"], want["estimate"]), (name, got, want)
        assert got["units"] == want["units"], (name, got, want)


@pytest.mark.parametrize("language", ["de", "en"])
def test_reported_figures_match(data, language):
    result = _score(data, language)
    expected = data[3][language]["reported"]
    for name, want in expected.items():
        got = result["reported"][name]
        if name == "improve_kappa_per_value":
            assert set(got) == set(want)
            assert all(_close(got[v], want[v]) for v in want), (got, want)
        elif name == "actor_type_kappa_per_class":
            assert all(_close(got[c]["estimate"], want[c]) for c in want), (got, want)
        else:
            assert _close(got, want), (name, got, want)


@pytest.mark.parametrize("language", ["de", "en"])
def test_prevalence_invalid_and_excluded(data, language):
    result = _score(data, language)
    expected = data[3][language]
    assert result["link_prevalence"] == expected["link_prevalence"]
    assert result["invalid"] == expected["invalid"]
    assert {ref: v["1"] for ref, v in result["excluded"].items()} == expected["excluded"]


def test_holdout_step_scores_holdout_only():
    samples = {"pilot": ["c1"], "enriched": ["c2"], "holdout": ["c3"]}
    assert ag.step_samples(samples, "holdout") == {"core": ["c3"], "links": ["c3"]}
    assert ag.step_samples(samples, "pilot") == {"core": ["c1"], "links": ["c1", "c2"]}


def test_failed_pass_two_excludes_the_chunk_from_pass_two_fields(data):
    texts, outputs, samples, _ = data
    broken = {ref: dict(v) for ref, v in outputs.items()}
    chunk = dict(broken["b"]["ch-205"])
    chunk["failed_passes"] = ["2"]
    broken["b"]["ch-205"] = chunk
    result = ag.score_language(
        texts, broken, ag.step_samples(samples["de"], "pilot"), resamples=0, seed=0
    )
    assert result["figures"]["kind_kappa"]["units"] == 7  # pass-1 field: unchanged
    assert result["figures"]["mode_masi_alpha"]["n"] == 4  # P5-P7 left out
    assert result["excluded"]["b"]["2"] == ["ch-205"]


def test_bootstrap_resamples_chunks_with_the_recorded_seed(data):
    result = _score(data, "de", resamples=300, seed=20261128)
    per_chunk = [
        ("ch-201", (3, 0, 0)),
        ("ch-202", (1, 1, 1)),
        ("ch-203", (0, 0, 1)),
        ("ch-204", (0, 0, 0)),
        ("ch-205", (3, 0, 0)),
    ]
    low, high = metrics.bootstrap_ci(per_chunk, metrics.f1_stat, 300, 20261128)
    got = result["figures"]["item_matching_f1"]
    assert (got["ci_low"], got["ci_high"]) == (round(low, 6), round(high, 6))
    again = _score(data, "de", resamples=300, seed=20261128)["figures"]["item_matching_f1"]
    assert again == got
    other = _score(data, "de", resamples=300, seed=1)["figures"]["item_matching_f1"]
    assert (other["ci_low"], other["ci_high"]) != (got["ci_low"], got["ci_high"])


def test_masi_distance_and_alpha_edge_cases():
    assert ag.masi(frozenset(), frozenset()) == 0.0
    assert ag.masi(frozenset({"a"}), frozenset()) == 1.0
    assert ag.masi(frozenset({"a"}), frozenset({"a", "b"})) == pytest.approx(2 / 3)
    assert ag.masi_alpha([(frozenset({"a"}), frozenset({"a"}))] * 3) == 1.0


def test_ac1_two_categories():
    pairs = [(True, True), (True, True), (False, True)]
    assert ag.gwet_ac1(pairs, [True, False]) == pytest.approx(7 / 13)
