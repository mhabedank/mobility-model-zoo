"""Helpers for the pilot-v3 tests (feature 025)."""

import shutil
from pathlib import Path

from helpers import pilot

from mobility_model_zoo.productdev.jtbd import guideline_package as gp

FIXTURE_V3 = Path(__file__).resolve().parent / "fixtures" / "mini-corpus-v3"


def copy_v3_fixture(tmp_path: Path, *, approve: bool = True, freeze: bool = True) -> Path:
    """Copy mini-corpus-v3, assemble its package, approve it and freeze; return the config path."""
    work = tmp_path / "mini-v3"
    shutil.copytree(FIXTURE_V3, work)
    gp.assemble(work / "brief.yaml", work / "examples.yaml", work / "package")
    if approve:
        gp.approve(work / "package", "Fixture Owner")
    config = work / "pilot-v3.yaml"
    if freeze:
        pilot(config, "freeze")
    return config
