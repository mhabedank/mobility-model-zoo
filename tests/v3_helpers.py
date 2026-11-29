"""Helpers for the pilot-v3 tests (feature 025)."""

import json
import shutil
from pathlib import Path

from helpers import pilot

from mobility_model_zoo.productdev.jtbd import guideline_package as gp

FIXTURE_V3 = Path(__file__).resolve().parent / "fixtures" / "mini-corpus-v3"

# Fixed sets, so the tests know which chunks are labeled (the draw itself is tested in test_v3_sample).
SAMPLES = {
    "seed": 7,
    "sizes": {"pilot": 4, "holdout": 1, "enriched": 1, "enriched_max": 2},
    "extended": False,
    "de": {
        "pilot": ["ch-101", "ch-102", "ch-103", "ch-104"],
        "holdout": ["ch-111"],
        "enriched": ["ch-109"],
        "enriched_extension": [],
        "full": ["ch-110", "ch-112"],
        "connectives": {"ch-109": {"field": "order", "word": "bevor"}},
    },
    "en": {
        "pilot": ["ch-105", "ch-106", "ch-107", "ch-108"],
        "holdout": ["ch-115"],
        "enriched": ["ch-113"],
        "enriched_extension": [],
        "full": ["ch-114", "ch-116"],
        "connectives": {"ch-113": {"field": "order", "word": "before"}},
    },
}


def bench_dir(work: Path) -> Path:
    return work / "benchmarks" / "mini-v3"


def copy_v3_fixture(tmp_path: Path, *, approve: bool = True, freeze: bool = True) -> Path:
    """Copy mini-corpus-v3, assemble and approve its package, write fixed samples and freeze the
    criteria (`jtbd v3 freeze-criteria`); return the config path."""
    work = tmp_path / "mini-v3"
    shutil.copytree(FIXTURE_V3, work)
    gp.assemble(work / "brief.yaml", work / "examples.yaml", work / "package")
    if approve:
        gp.approve(work / "package", "Fixture Owner")
    config = work / "pilot-v3.yaml"
    if freeze:
        bench_dir(work).mkdir(parents=True, exist_ok=True)
        (bench_dir(work) / "samples.json").write_text(json.dumps(SAMPLES, indent=1))
        pilot(config, "v3", "freeze-criteria")
    return config
