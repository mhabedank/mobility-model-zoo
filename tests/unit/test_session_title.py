"""Progress bars in session titles and the reminder of skipped steps (scripts/session_title.py)."""

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "session_title.py"
spec = importlib.util.spec_from_file_location("session_title", SCRIPT)
st = importlib.util.module_from_spec(spec)
spec.loader.exec_module(st)


def put(root: Path, rel: str, text: str = "x\n") -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


IDEA = ".specify/assessments/tram-delay/"
BUG = ".specify/bugs/wrong-unit/"
SPEC = "specs/031-tram-delay/"


def test_idea_bar_follows_the_files(tmp_path):
    bars = []
    for name in ("intake", "research", "problem", "concept", "decision"):
        put(tmp_path, f"{IDEA}{name}.md", "- **Verdict**: go\n")
        bars.append(st.bar(tmp_path, "idea", "tram-delay"))
    assert bars == ["I····", "II···", "III··", "IIII·", "IIIII"]


@pytest.mark.parametrize(
    ("decision", "bar"),
    [
        ("- **Verdict**: go", "IIIII"),  # the skill's verdict is a recommendation, the owner decides
        ("- **Verdict**: kill", "IIIII"),
        ("- **Verdict**: needs-clarification", "IIII?"),
        ("- **Verdict**: go\n- **Owner decision**: go, 2026-01-31", "IIII√"),
        ("- **Verdict**: go\n- **Owner decision**: kill, 2026-01-31", "IIII×"),
        ("- **Verdict**: go\n- **Owner decision**: go | kill", "IIIII"),  # no date, not decided
    ],
)
def test_idea_needs_the_owner(tmp_path, decision, bar):
    put(tmp_path, f"{IDEA}decision.md", decision + "\n")
    assert st.bar(tmp_path, "idea", "tram-delay") == bar


def test_spec_bar(tmp_path):
    def bar():
        return st.bar(tmp_path, "spec", "031-tram-delay")

    assert bar() == "·····"
    put(tmp_path, f"{SPEC}spec.md")
    assert bar() == "I····"
    put(tmp_path, f"{SPEC}plan.md")
    assert bar() == "II···"
    put(tmp_path, f"{SPEC}tasks.md", "- [ ] T001\n- [ ] T002\n")
    assert bar() == "III··"
    put(tmp_path, f"{SPEC}tasks.md", "- [X] T001\n- [ ] T002\n")
    assert bar() == "IIII·"
    put(tmp_path, f"{SPEC}tasks.md", "- [X] T001\n- [x] T002\n")
    assert bar() == "IIIII"


def test_bug_bar(tmp_path):
    def bar():
        return st.bar(tmp_path, "bug", "wrong-unit")

    assert bar() == "···"
    put(tmp_path, f"{BUG}assessment.md")
    assert bar() == "I··"
    put(tmp_path, f"{BUG}fix.md")
    assert bar() == "II·"
    put(tmp_path, f"{BUG}test.md", "- **Result**: partial\n")
    assert bar() == "II?"
    put(tmp_path, f"{BUG}test.md", "- **Result**: verified\n")
    assert bar() == "III"


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("Idea tram-delay", ("Idea", "tram-delay")),
        ("Idea IIII√ tram-delay", ("Idea", "tram-delay")),
        ("Spec 031-tram-delay", ("Spec", "031-tram-delay")),
        ("Bug II? wrong-unit", ("Bug", "wrong-unit")),
        ("Zoo", None),
        ("Bug in the release gate", None),
        ("Refactor the benchmark", None),
    ],
)
def test_only_child_titles_are_recognised(text, found):
    m = st.TITLE.match(text)
    assert (m.groups() if m else None) == found


# --- the hook, run as Claude Code runs it ----------------------------------------------------------


class Session:
    def __init__(self, tmp_path: Path):
        self.root = tmp_path / "repo"
        self.root.mkdir()
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        self.transcript = tmp_path / "session.jsonl"
        self.transcript.touch()
        self.env = {**os.environ, "TMPDIR": str(tmp_path), "CLAUDE_PROJECT_DIR": str(self.root)}

    def log(self, kind: str, block: dict) -> None:
        with self.transcript.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"type": kind, "message": {"content": [block]}}) + "\n")

    def tool(self, name: str, **args: str) -> None:
        self.log("assistant", {"type": "tool_use", "name": name, "input": args})

    def hook(self, event: str, title: str | None = None, **more) -> dict | None:
        data = {
            "hook_event_name": event,
            "session_id": "s1",
            "cwd": str(self.root),
            "transcript_path": str(self.transcript),
            **({"session_title": title} if title else {}),
            **more,
        }
        out = subprocess.run(
            [sys.executable, str(SCRIPT), "hook"],
            input=json.dumps(data), capture_output=True, text=True, check=True, env=self.env,
        ).stdout
        return json.loads(out) if out.strip() else None


@pytest.fixture
def session(tmp_path):
    return Session(tmp_path)


@pytest.mark.parametrize("role", ["Zoo", "Ideas", "Build"])
def test_role_sessions_are_told_their_rules(session, role):
    answer = session.hook("SessionStart", role)
    path = st.ROLES[role]
    assert path in answer["hookSpecificOutput"]["additionalContext"]
    assert (ROOT / path).is_file()
    assert session.hook("Stop", role) is None


def test_other_sessions_are_left_alone(session):
    for event in ("SessionStart", "UserPromptSubmit", "Stop"):
        assert session.hook(event, "Refactor the benchmark") is None
        assert session.hook(event) is None


def test_title_is_set_and_the_rename_is_asked_once(session):
    answer = session.hook("SessionStart", "Idea tram-delay")
    assert answer["hookSpecificOutput"]["sessionTitle"] == "Idea ····· tram-delay"
    assert "docs/sessions/ideas.md" in answer["hookSpecificOutput"]["additionalContext"]
    assert session.hook("UserPromptSubmit", "Idea ····· tram-delay") is None
    assert session.hook("Stop", "Idea ····· tram-delay") is None  # nothing done yet
    session.tool("Skill", skill="speckit-assess-intake")
    put(session.root, f"{IDEA}intake.md")
    stop = session.hook("Stop")  # Stop carries no title; the state knows the idea
    assert stop["decision"] == "block"
    assert '"Idea I···· tram-delay"' in stop["reason"] and "did not run" not in stop["reason"]
    assert session.hook("Stop") is None


def test_a_session_that_renamed_itself_is_not_asked(session):
    session.hook("SessionStart", "Idea tram-delay")
    session.tool("Skill", skill="speckit-assess-intake")
    session.tool(
        "mcp__ccd_session_mgmt__set_session_title", session_id="self", title="Idea I···· tram-delay"
    )
    put(session.root, f"{IDEA}intake.md")
    assert session.hook("Stop") is None


def test_a_skipped_step_is_reminded_once(session):
    put(session.root, f"{SPEC}spec.md")  # from an earlier session, never asked about
    session.hook("SessionStart", "Spec 031-tram-delay")
    put(session.root, f"{SPEC}plan.md")
    stop = session.hook("Stop")
    assert "/speckit-plan" in stop["reason"] and "/speckit-specify" not in stop["reason"]
    assert session.hook("Stop") is None


def test_the_active_stop_hook_never_blocks_again(session):
    session.hook("SessionStart", "Spec 031-tram-delay")
    put(session.root, f"{SPEC}spec.md")
    assert session.hook("Stop", stop_hook_active=True) is None


def test_a_typed_command_and_a_read_skill_count_as_used(session):
    session.hook("SessionStart", "Bug wrong-unit")
    session.log(
        "user", {"type": "text", "text": "<command-name>/speckit-bug-assess</command-name>"}
    )
    session.tool("Read", file_path=".claude/skills/speckit-bug-fix/SKILL.md")
    put(session.root, f"{BUG}assessment.md")
    put(session.root, f"{BUG}fix.md")
    assert "did not run" not in session.hook("Stop")["reason"]


def test_broken_input_is_silent():
    out = subprocess.run(
        [sys.executable, str(SCRIPT), "hook"], input="not json", capture_output=True, text=True
    )
    assert out.returncode == 0 and out.stdout == ""


def test_every_step_names_an_installed_skill():
    for steps in st.STEPS.values():
        for _, skill in steps:
            assert (ROOT / ".claude/skills" / skill / "SKILL.md").is_file(), skill


def test_settings_call_the_script_for_the_three_events():
    hooks = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]
    assert set(hooks) == {"SessionStart", "UserPromptSubmit", "Stop"}
    for groups in hooks.values():
        assert "scripts/session_title.py" in groups[0]["hooks"][0]["command"]
