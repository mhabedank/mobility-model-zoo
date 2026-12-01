"""Seeded samples of pilot-v3 (feature 025, T030, research R10)."""

import json

import pytest
import yaml
from helpers import pilot
from v3_helpers import FIXTURE_V3, copy_v3_fixture

from mobility_model_zoo.productdev.jtbd.config import load_settings
from mobility_model_zoo.productdev.jtbd.corpus.store import chunk_map
from mobility_model_zoo.productdev.jtbd.v3 import sample as sm

BRIEF = yaml.safe_load((FIXTURE_V3 / "brief.yaml").read_text())
PATTERNS = sm.connective_patterns(BRIEF)
ROLES = ["Paketbote", "Radfahrer"]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Ich nehme das Auto, um pünktlich zu sein.", ("means_end", "um … zu")),
        ("Wir fahren eine Umleitung zu Fuß.", None),  # "Um" inside a word is no connective
        ("Um acht. Ich gehe zu Fuß.", None),  # the parts must be in one sentence
        ("Zuerst Kaffee, danach Zug.", ("order", "zuerst")),
        ("Wegen der Baustelle fährt die Linie 3 eine Umleitung.", None),  # actor_pair without roles
        ("Die Radfahrer ärgern sich, weil die Paketboten parken.", ("actor_pair", "weil")),
        ("I cycle in order to save money.", ("means_end", "in order to")),
        ("Because of the strike the trams stopped.", None),
    ],
)
def test_connectives(text, expected):
    hit = sm.find_connective(text, PATTERNS, ROLES)
    assert (hit and (hit["field"], hit["word"])) == expected or (hit is None and expected is None)


def _draw(tmp_path, seed="7", name="a"):
    config = copy_v3_fixture(tmp_path / name, freeze=False)
    pilot(config, "v3", "sample", "--seed", seed)
    settings = load_settings(config)
    return config, settings, json.loads(sm.samples_path(settings).read_text())


def test_same_seed_same_samples_and_sets_are_disjoint(tmp_path):
    _, settings, first = _draw(tmp_path, name="a")
    _, _, again = _draw(tmp_path, name="b")
    _, _, other = _draw(tmp_path, seed="8", name="c")
    assert first == again and first != other
    chunks = chunk_map(settings)
    for lang in ("de", "en"):
        data = first[lang]
        ids = [c for name in sm.SETS for c in data[name]]
        assert len(ids) == len(set(ids)) == 8  # disjoint and covering the pool
        assert {chunks[c].language for c in ids} == {lang}
        assert len(data["pilot"]) == 4 and len(data["holdout"]) == 1


def test_enriched_chunks_carry_a_connective(tmp_path):
    _, settings, samples = _draw(tmp_path)
    chunks = chunk_map(settings)
    roles = yaml.safe_load(settings.v3["criteria"].read_text())["role_words"]
    for lang in ("de", "en"):
        for cid in samples[lang]["enriched"]:
            hit = sm.find_connective(chunks[cid].text, PATTERNS, roles[lang])
            assert hit and samples[lang]["connectives"][cid] == hit


def test_extend_once_from_the_rest_and_only_before_the_freeze_of_samples(tmp_path):
    config, settings, before = _draw(tmp_path)
    pilot(config, "v3", "extend-enriched")
    pilot(config, "v3", "extend-enriched", expect=1)
    after = json.loads(sm.samples_path(settings).read_text())
    for lang in ("de", "en"):
        new = after[lang]["enriched_extension"]
        assert len(after[lang]["enriched"]) + len(new) <= 2
        assert set(new) <= set(before[lang]["full"])
        assert not set(new) & set(after[lang]["full"])


def test_sample_is_refused_once_frozen(tmp_path):
    config = copy_v3_fixture(tmp_path)
    pilot(config, "v3", "sample", expect=1)


def test_pool_too_small(tmp_path):
    config = copy_v3_fixture(tmp_path, freeze=False)
    raw = yaml.safe_load(config.read_text())
    raw["v3"]["sizes"] = {"pilot": 6, "holdout": 3}
    config.write_text(yaml.safe_dump(raw))
    pilot(config, "v3", "sample", expect=1)


def test_one_inflected_role_is_not_two_roles():
    words = ["Paketbote", "Paketboten", "Radfahrer"]
    assert sm.role_hits("Die Paketboten parken, weil es eng ist.", words) == {"paketbote"}
    assert len(sm.role_hits("Paketboten und Radfahrer", words)) == 2
