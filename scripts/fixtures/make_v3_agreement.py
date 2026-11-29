# ruff: noqa: E501  (fixture data table: long literal lines read better unwrapped)
"""Write the label sets of tests/fixtures/v3-agreement (feature 025, task T021). Deterministic.

All texts are invented. The script only turns quotes and pointers into character offsets; it computes
no statistic. The expected figures in `expected.json` are worked out by hand in the fixture's README.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "v3-agreement"

TEXTS = {
    "ch-201": (
        "de",
        "Der Bus kommt abends nie pünktlich. Ich warte dann oft zwanzig Minuten am Bahnhof. Ich will schnell nach Hause.",
    ),
    "ch-202": (
        "de",
        "Die Tickets sind viel zu teuer für Familien mit Kindern. Wir fahren deshalb lieber mit dem eigenen Auto in die Stadt.",
    ),
    "ch-203": ("de", "Am Wochenende war ich mit dem Rad am See. Es war schön."),
    "ch-204": ("de", "Die Sitzung beginnt um zehn Uhr."),
    "ch-205": (
        "de",
        "Als Paketbote parke ich in zweiter Reihe, weil es keine Ladezonen gibt. Die Radfahrer ärgern sich darüber. Ich will die Pakete pünktlich zustellen.",
    ),
    "ch-211": (
        "en",
        "The last train leaves at eleven, so I often take a taxi home. I want to get home safely.",
    ),
    "ch-212": ("en", "Our company pays for bike leasing. Employees cycle to work more often."),
    "ch-213": ("en", "Because the bridge is closed, delivery vans have to take a detour."),
    "ch-214": ("en", "Nice weather today."),
    "ch-215": ("en", "Meeting at ten."),
}

# Random pilot and enriched link sub-sample, as `jtbd v3 sample` writes them.
SAMPLES = {
    "de": {"pilot": ["ch-201", "ch-202", "ch-203", "ch-204", "ch-205"], "enriched": []},
    "en": {"pilot": ["ch-211", "ch-212", "ch-214", "ch-215"], "enriched": ["ch-213"]},
}


def item(kind, quote, actor, ev, scope, *, job=None, mode=(), improve=(), ss=False, role=None, sit=None):
    return dict(
        kind=kind,
        quote=quote,
        actor_type=actor,
        evidence_type=ev,
        evidence_scope=scope,
        job_kind=job,
        mode=list(mode),
        improve=list(improve),
        states_solution=ss,
        executor_role=role,
        situation=sit,
    )


A = {
    "ch-201": (
        True,
        [
            item(
                "pain",
                "Der Bus kommt abends nie pünktlich",
                "individual",
                "opinion",
                "single",
                mode=["bus"],
                improve=["time"],
                sit="abends",
            ),
            item(
                "pain",
                "Ich warte dann oft zwanzig Minuten am Bahnhof",
                "individual",
                "routine",
                "multiple",
                mode=["bus"],
                improve=["time", "comfort"],
                sit="am Bahnhof",
            ),
            item(
                "job",
                "Ich will schnell nach Hause",
                "individual",
                "opinion",
                "single",
                job="functional",
                improve=["time"],
            ),
        ],
        [(0, 1, "before")],
        {"situation": 1},
    ),
    "ch-202": (
        True,
        [
            item(
                "pain",
                "Die Tickets sind viel zu teuer",
                "individual",
                "opinion",
                "single",
                improve=["cost"],
            ),
            item(
                "job",
                "Wir fahren deshalb lieber mit dem eigenen Auto in die Stadt",
                "individual",
                "routine",
                "multiple",
                job="functional",
                mode=["car"],
                ss=True,
            ),
        ],
        [(0, 1, "before")],
        {},
    ),
    "ch-203": (False, [], [], {}),
    "ch-204": (False, [], [], {}),
    "ch-205": (
        True,
        [
            item(
                "pain",
                "parke ich in zweiter Reihe, weil es keine Ladezonen gibt",
                "worker",
                "routine",
                "multiple",
                mode=["car"],
                improve=["access"],
                ss=True,
                role="Paketbote",
                sit="in zweiter Reihe",
            ),
            item(
                "pain",
                "Die Radfahrer ärgern sich darüber",
                "individual",
                "opinion",
                "single",
                mode=["bicycle"],
                improve=["safety"],
                role="Radfahrer",
            ),
            item(
                "job",
                "Ich will die Pakete pünktlich zustellen",
                "worker",
                "routine",
                "single",
                job="functional",
                mode=["car"],
                improve=["time"],
                ss=True,
                role="Paketbote",
            ),
        ],
        [(0, 1, "causes"), (0, 2, "in_order_to"), (0, 2, "before")],
        {},
    ),
    "ch-211": (
        True,
        [
            item(
                "pain",
                "The last train leaves at eleven",
                "individual",
                "routine",
                "single",
                mode=["train"],
                improve=["time"],
            ),
            item(
                "job",
                "I want to get home safely",
                "individual",
                "opinion",
                "single",
                job="functional",
                improve=["safety"],
            ),
        ],
        [],
        {},
    ),
    "ch-212": (
        True,
        [
            item(
                "gain",
                "Our company pays for bike leasing",
                "organization",
                "observation",
                "single",
                mode=["bicycle"],
                improve=["cost"],
                ss=True,
                role="company",
            ),
            item(
                "gain",
                "Employees cycle to work more often",
                "worker",
                "observation",
                "multiple",
                mode=["bicycle"],
                role="Employees",
            ),
        ],
        [(0, 1, "before")],
        {},
    ),
    "ch-213": (
        True,
        [
            item("pain", "the bridge is closed", "public_sector", "observation", "single"),
            item(
                "pain",
                "delivery vans have to take a detour",
                "worker",
                "observation",
                "single",
                mode=["truck_van"],
            ),
        ],
        [(0, 1, "causes")],
        {},
    ),
    "ch-214": (False, [], [], {}),
    "ch-215": (False, [], [], {}),
}

B = {
    "ch-201": (
        True,
        [
            item(
                "pain",
                "Bus kommt abends nie pünktlich",
                "individual",
                "opinion",
                "single",
                mode=["bus"],
                improve=["time"],
                sit="abends",
            ),
            item(
                "pain",
                "Ich warte dann oft zwanzig Minuten",
                "individual",
                "anecdote",
                "single",
                mode=["bus", "train"],
                improve=["time", "cost"],
                sit="Minuten am Bahnhof",
            ),
            item(
                "job", "schnell nach Hause", "individual", "opinion", "single", job="functional", ss=True
            ),
        ],
        [(0, 1, "during"), (1, 2, "in_order_to")],
        {},
    ),
    "ch-202": (
        True,
        [
            item(
                "pain",
                "Die Tickets sind viel zu teuer für Familien mit Kindern",
                "individual",
                "anecdote",
                "single",
                improve=["cost"],
                sit="mit Kindern",
            ),
            item(
                "job",
                "mit dem eigenen Auto",
                "individual",
                "routine",
                "single",
                job="functional",
                mode=["car"],
            ),
        ],
        [(0, 1, "before")],
        {},
    ),
    "ch-203": (
        True,
        [
            item(
                "gain",
                "Es war schön",
                "individual",
                "opinion",
                "single",
                mode=["bicycle"],
                improve=["environment"],
            ),
        ],
        [],
        {},
    ),
    "ch-204": (False, [], [], {}),
    "ch-205": (
        True,
        [
            item(
                "pain",
                "parke ich in zweiter Reihe",
                "worker",
                "observation",
                "quantified",
                mode=["truck_van"],
                improve=["access"],
                ss=True,
                role="Paketbote",
            ),
            item(
                "gain",
                "Radfahrer ärgern sich",
                "individual",
                "opinion",
                "single",
                mode=["bicycle"],
                improve=["comfort"],
                role="Die Radfahrer",
            ),
            item(
                "job",
                "die Pakete pünktlich zustellen",
                "individual",
                "measurement",
                "single",
                job="emotional",
                improve=["time"],
            ),
        ],
        [(0, 1, "causes"), (0, 2, "before")],
        {},
    ),
    "ch-211": (
        True,
        [
            item(
                "pain",
                "last train leaves at eleven, so I often take a taxi home",
                "individual",
                "routine",
                "single",
                mode=["train", "taxi_ridehailing"],
                improve=["time"],
            ),
            item(
                "job",
                "I want to get home safely",
                "individual",
                "opinion",
                "single",
                job="emotional",
                improve=["safety"],
            ),
        ],
        [],
        {},
    ),
    "ch-212": (
        True,
        [
            item(
                "gain",
                "company pays for bike leasing",
                "organization",
                "measurement",
                "single",
                mode=["bicycle"],
                improve=["cost"],
                ss=True,
                role="Our company",
            ),
            item(
                "gain",
                "Employees cycle to work more often",
                "worker",
                "observation",
                "quantified",
                mode=["bicycle"],
                improve=["environment"],
                role="Employees",
            ),
        ],
        [(0, 1, "before")],
        {},
    ),
    "ch-213": (
        True,
        [
            item("pain", "the bridge is closed", "public_sector", "observation", "single"),
            item(
                "pain",
                "delivery vans have to take a detour",
                "worker",
                "observation",
                "single",
                mode=["truck_van"],
            ),
        ],
        [(0, 1, "causes")],
        {},
    ),
    "ch-214": (
        True,
        [
            item("gain", "Nice weather today", "individual", "opinion", "single"),
        ],
        [],
        {},
    ),
    # ch-215 is missing: reference B has no output for it (an excluded chunk).
}


def pointer(text: str, value: str | None):
    if value is None:
        return None
    start = text.index(value)
    return {"text": value, "start": start, "end": start + len(value)}


def parsed(cid: str, entry) -> dict:
    language, text = TEXTS[cid]
    relevant, items, links, invalid = entry
    out = []
    for it in items:
        start = text.index(it["quote"])
        out.append(
            {
                **it,
                "start": start,
                "end": start + len(it["quote"]),
                "executor_role": pointer(text, it["executor_role"]),
                "situation": pointer(text, it["situation"]),
            }
        )
    return {
        "chunk_id": cid,
        "language": language,
        "relevant": relevant,
        "items": out,
        "links": [{"from": f, "to": t, "relation": r} for f, t, r in links],
        "invalid": {"quote": 0, "executor_role": 0, "situation": 0, "links": 0, **invalid},
        "passes": {},
        "failed_passes": [],
    }


def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    dump = {"ensure_ascii": False, "indent": 1, "sort_keys": True}
    (ROOT / "texts.json").write_text(
        json.dumps({c: {"language": lang, "text": t} for c, (lang, t) in TEXTS.items()}, **dump) + "\n",
        encoding="utf-8",
    )
    (ROOT / "samples.json").write_text(json.dumps(SAMPLES, **dump) + "\n", encoding="utf-8")
    for name, refs in (("a", A), ("b", B)):
        data = {cid: parsed(cid, entry) for cid, entry in refs.items()}
        (ROOT / f"{name}.json").write_text(json.dumps(data, **dump) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
