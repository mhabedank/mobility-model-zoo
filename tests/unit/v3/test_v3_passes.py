"""Three-pass labeling of one chunk (feature 025, T015)."""

import json
from types import SimpleNamespace

import pytest
from v3_helpers import copy_v3_fixture

from mobility_model_zoo.productdev.jtbd.config import load_settings
from mobility_model_zoo.productdev.jtbd.corpus.store import chunk_map
from mobility_model_zoo.productdev.jtbd.errors import BackendFailure
from mobility_model_zoo.productdev.jtbd.labeling.base import CallResult
from mobility_model_zoo.productdev.jtbd.v3 import passes


class FakeBackend:
    """Answers per call id (`<chunk>.p<n>`) from a script; a list gives one answer per attempt."""

    temperature = 0.0
    structured_output = "post_validation"
    compliance_route = None
    compliance_backend = "mock"

    def __init__(self, script):
        self.script = {k: (v if isinstance(v, list) else [v]) for k, v in script.items()}
        self.calls = []
        self.deviations = []

    def call(self, system, user, schema, chunk_id):
        self.calls.append(SimpleNamespace(system=system, user=user, schema=schema, chunk_id=chunk_id))
        answers = self.script[chunk_id]
        answer = answers.pop(0) if len(answers) > 1 else answers[0]
        if isinstance(answer, Exception):
            raise answer
        return CallResult(
            raw_body={"content": json.dumps(answer)},
            parsed_candidate=answer,
            model_version="fake-1",
            usage={},
            cost_eur=0.0,
            latency_ms=1.0,
        )


@pytest.fixture
def ctx(tmp_path):
    config = copy_v3_fixture(tmp_path, freeze=False)
    settings = load_settings(config)
    chunks = chunk_map(settings)
    run = tmp_path / "run"
    return settings, chunks, run / "raw", run / "parsed"


def _items(*quotes, kinds=None, actors=None):
    kinds = kinds or ["pain"] * len(quotes)
    actors = actors or ["individual"] * len(quotes)
    return [
        {"kind": k, "quote": q, "actor_type": a, "evidence_type": "opinion", "evidence_scope": "single"}
        for q, k, a in zip(quotes, kinds, actors, strict=True)
    ]


def _attrs(i, **kw):
    base = {
        "index": i,
        "job_kind": None,
        "mode": [],
        "improve": [],
        "states_solution": False,
        "executor_role": None,
        "situation": None,
    }
    return {**base, **kw}


def test_prompt_is_package_files_only(ctx):
    settings, _, _, _ = ctx
    package = settings.v3["package"]
    for n in (1, 2, 3):
        prompt = passes.system_prompt(package, n)
        assert (package / "guideline.md").read_text(encoding="utf-8") in prompt
        for example in sorted((package / "examples").glob("*.yaml")):
            assert example.read_text(encoding="utf-8") in prompt
        assert (package / "instructions" / f"pass{n}.md").read_text(encoding="utf-8") in prompt
        rest = prompt
        for part in [
            package / "guideline.md",
            *sorted((package / "examples").glob("*.yaml")),
            package / "instructions" / f"pass{n}.md",
        ]:
            rest = rest.replace(part.read_text(encoding="utf-8"), "", 1)
        assert set(rest) <= {"\n", "-", " "}  # only separators, no added words


def test_three_passes_merge_locate_and_store(ctx):
    settings, chunks, raw, parsed = ctx
    chunk = chunks["ch-104"]  # Paketbote / Radfahrer
    q0, q1 = "parke ich in zweiter Reihe, weil es keine Ladezonen gibt", "Die Radfahrer ärgern sich"
    backend = FakeBackend(
        {
            "ch-104.p1": {"relevant": True, "items": _items(q0, q1, actors=["worker", "individual"])},
            "ch-104.p2": {
                "items": [
                    _attrs(0, executor_role="Paketbote", improve=["access"]),
                    _attrs(1, executor_role="Radfahrer", mode=["bicycle"]),
                ]
            },
            "ch-104.p3": {"links": [{"from": 0, "to": 1, "relation": "causes"}]},
        }
    )
    error, _, versions = passes.label_chunk_v3(
        backend, passes.prompts(settings), chunk, raw, parsed, retries=0
    )
    assert error == "" and versions == ["fake-1"] * 3
    out = json.loads((parsed / "ch-104.json").read_text())
    assert out["language"] == "de" and out["relevant"] is True
    text = chunk.text
    first = out["items"][0]
    assert text[first["start"] : first["end"]] == q0
    role = first["executor_role"]
    assert text[role["start"] : role["end"]] == "Paketbote"
    assert out["links"] == [{"from": 0, "to": 1, "relation": "causes"}]
    assert sorted(p.name for p in raw.iterdir()) == [
        "ch-104.p1.a1.json",
        "ch-104.p2.a1.json",
        "ch-104.p3.a1.json",
    ]
    # Passes 2 and 3 receive the fixed items as data after the text.
    assert backend.calls[1].user.startswith(text) and q0 in backend.calls[1].user
    assert backend.calls[1].system.endswith(
        (settings.v3["package"] / "instructions/pass2.md").read_text(encoding="utf-8")
    )


def test_invalid_pointer_is_emptied_and_counted_without_retry(ctx):
    settings, chunks, raw, parsed = ctx
    chunk = chunks["ch-101"]
    backend = FakeBackend(
        {
            "ch-101.p1": {"relevant": True, "items": _items("der letzte Bus um 18 Uhr")},
            "ch-101.p2": {"items": [_attrs(0, situation="am Bahnhof")]},  # not in the text
        }
    )
    error, _, _ = passes.label_chunk_v3(backend, passes.prompts(settings), chunk, raw, parsed, retries=2)
    out = json.loads((parsed / "ch-101.json").read_text())
    assert error == "" and out["items"][0]["situation"] is None and out["invalid"]["situation"] == 1
    assert [c.chunk_id for c in backend.calls] == ["ch-101.p1", "ch-101.p2"]  # no retry, no pass 3


def test_pass3_skipped_below_two_items_and_empty_result(ctx):
    settings, chunks, raw, parsed = ctx
    backend = FakeBackend({"ch-102.p1": {"relevant": False, "items": []}})
    error, _, _ = passes.label_chunk_v3(
        backend, passes.prompts(settings), chunks["ch-102"], raw, parsed, retries=0
    )
    out = json.loads((parsed / "ch-102.json").read_text())
    assert error == "" and out["items"] == [] and out["links"] == []
    assert [c.chunk_id for c in backend.calls] == ["ch-102.p1"]


def test_raw_attempts_are_kept_and_pass_failures_handled(ctx):
    settings, chunks, raw, parsed = ctx
    chunk = chunks["ch-101"]
    backend = FakeBackend(
        {
            "ch-101.p1": [
                {"relevant": True, "items": [{"kind": "wish"}]},  # schema invalid, then good
                {"relevant": True, "items": _items("der letzte Bus um 18 Uhr", "Abends komme ich")},
            ],
            "ch-101.p2": BackendFailure("down"),
            "ch-101.p3": {"links": []},
        }
    )
    error, _, _ = passes.label_chunk_v3(backend, passes.prompts(settings), chunk, raw, parsed, retries=1)
    out = json.loads((parsed / "ch-101.json").read_text())
    assert error == "" and out["failed_passes"] == ["2"]
    assert all(i["mode"] == [] for i in out["items"])  # pass 2 failed: attributes stay empty
    names = sorted(p.name for p in raw.iterdir())
    assert names[:2] == ["ch-101.p1.a1.json", "ch-101.p1.a2.json"]
    assert "ch-101.p2.a2.json" in names  # two attempts at pass 2, both kept


def test_pass1_failure_excludes_the_chunk(ctx):
    settings, chunks, raw, parsed = ctx
    backend = FakeBackend({"ch-101.p1": BackendFailure("down")})
    error, _, _ = passes.label_chunk_v3(
        backend, passes.prompts(settings), chunks["ch-101"], raw, parsed, retries=1
    )
    assert error.startswith("pass 1") and not (parsed / "ch-101.json").exists()


def test_links_breaking_a_rule_are_dropped_and_counted(ctx):
    settings, chunks, raw, parsed = ctx
    chunk = chunks["ch-104"]
    q0, q1 = "parke ich in zweiter Reihe, weil es keine Ladezonen gibt", "Die Radfahrer ärgern sich"
    backend = FakeBackend(
        {
            "ch-104.p1": {"relevant": True, "items": _items(q0, q1, actors=["worker", "individual"])},
            "ch-104.p2": {"items": [_attrs(0), _attrs(1)]},
            "ch-104.p3": {
                "links": [
                    {"from": 0, "to": 1, "relation": "in_order_to"},  # different actors
                    {"from": 1, "to": 0, "relation": "during"},  # later item first
                    {"from": 0, "to": 0, "relation": "before"},  # self link
                    {"from": 0, "to": 1, "relation": "causes"},
                ]
            },
        }
    )
    passes.label_chunk_v3(backend, passes.prompts(settings), chunk, raw, parsed, retries=0)
    out = json.loads((parsed / "ch-104.json").read_text())
    assert out["links"] == [{"from": 0, "to": 1, "relation": "causes"}] and out["invalid"]["links"] == 3


def test_language_detection_fallback():
    assert passes.detect_language("Der Bus kommt nicht und die Bahn ist zu spät.") == "de"
    assert passes.detect_language("The bus does not come and the train is late.") == "en"
