"""The constitution in force is 4.0.0 (amended 2026-12-20: purpose added, the rules of the JTBD
extraction task moved to its task document, Principle XI stated in one place). Older amendments are
in the git history of the file."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONSTITUTION = ROOT / ".specify" / "memory" / "constitution.md"
JTBD_TASK = ROOT / "topics" / "productdev" / "tasks" / "jtbd.md"


def test_constitution_version():
    text = CONSTITUTION.read_text(encoding="utf-8")
    assert "**Version**: 4.0.0" in text
    assert text.startswith("# mobility-model-zoo Constitution")  # no amendment history in the file
    assert "### XI. No Claude in Model Learning or Extraction" in text


def test_principle_numbers_stay_stable():
    """Specs and code cite the numbers, so a moved principle keeps its heading."""
    numbers = re.findall(r"^### ([IVX]+)\. ", CONSTITUTION.read_text(encoding="utf-8"), re.M)
    assert numbers == ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]


def test_moved_principles_are_in_the_task_document():
    rules = re.findall(r"^### ([IVX]+)\. ", JTBD_TASK.read_text(encoding="utf-8"), re.M)
    assert rules == ["I", "II", "VII", "X"]
