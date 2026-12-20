#!/usr/bin/env python3
"""Progress bars in the titles of Claude Code child sessions, and a reminder of skipped steps.

  Idea IIII· <slug>      .specify/assessments/<slug>/   intake, research, define, shape, decide
  Spec III·· NNN-<name>  specs/NNN-<name>/              specify, plan, tasks, implement, all done
  Bug  II· <slug>        .specify/bugs/<slug>/          assess, fix, test

One `I` per finished step. The bar is read from the files of the idea, spec or bug, never from the
memory of the session. The signs are explained in docs/sessions/README.md.

Usage:
  session_title.py hook                          Claude Code hook (SessionStart, UserPromptSubmit,
                                                 Stop), JSON on stdin; see .claude/settings.json
  session_title.py title <idea|spec|bug> <slug>  print the title

The hook runs with the Python of the system, so this file needs only the standard library and must
keep working on Python 3.9.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

TITLE = re.compile(r"^(Idea|Spec|Bug)\s+(?:[I·?√×]{3,5}\s+)?([a-z0-9][a-z0-9-]*)$")
ROLES = {
    "Zoo": "docs/sessions/zoo.md",
    "Ideas": "docs/sessions/ideas.md",
    "Build": "docs/sessions/build.md",
}
CHILD_RULES = {"idea": ROLES["Ideas"], "spec": ROLES["Build"], "bug": ROLES["Build"]}
# The file each skill writes, in the order of the pipeline.
STEPS = {
    "idea": (
        ("intake.md", "speckit-assess-intake"),
        ("research.md", "speckit-assess-research"),
        ("problem.md", "speckit-assess-define"),
        ("concept.md", "speckit-assess-shape"),
        ("decision.md", "speckit-assess-decide"),
    ),
    "spec": (
        ("spec.md", "speckit-specify"),
        ("plan.md", "speckit-plan"),
        ("tasks.md", "speckit-tasks"),
    ),
    "bug": (
        ("assessment.md", "speckit-bug-assess"),
        ("fix.md", "speckit-bug-fix"),
        ("test.md", "speckit-bug-test"),
    ),
}


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def folder(root: Path, kind: str, slug: str) -> Path:
    if kind == "spec":
        return root / "specs" / slug
    return root / ".specify" / {"idea": "assessments", "bug": "bugs"}[kind] / slug


def bar(root: Path, kind: str, slug: str) -> str:
    """The progress bar. The last step present counts, so a skipped optional step leaves no gap."""
    d = folder(root, kind, slug)
    done = 0
    for i, (name, _) in enumerate(STEPS[kind], start=1):
        if (d / name).exists():
            done = i
    if kind == "bug":
        if done == 3 and not re.search(r"\*\*Result\*\*:\s*verified", read(d / "test.md"), re.I):
            return "II?"
        return "I" * done + "·" * (3 - done)
    if kind == "idea" and done == 5:
        decision = read(d / "decision.md")
        # Written only after the owner decided, with the date; it outranks the verdict of the skill.
        owner = re.search(r"\*\*Owner decision\*\*:\s*(go|kill)\b.*\d{4}-\d\d-\d\d", decision, re.I)
        if owner:
            return "IIII√" if owner.group(1).lower() == "go" else "IIII×"
        if re.search(r"\*\*Verdict\*\*:\s*needs-clarification", decision, re.I):
            return "IIII?"
    if kind == "spec" and done == 3:
        tasks = re.findall(r"^\s*- \[([ xX])\]", read(d / "tasks.md"), re.M)
        finished = sum(t != " " for t in tasks)
        done = 3 if not finished else 5 if finished == len(tasks) else 4
    return "I" * done + "·" * (5 - done)


def title(root: Path, kind: str, slug: str) -> str:
    return f"{kind.capitalize()} {bar(root, kind, slug)} {slug}"


def steps_present(root: Path, kind: str, slug: str) -> list[str]:
    d = folder(root, kind, slug)
    found = [skill for name, skill in STEPS[kind] if (d / name).exists()]
    if kind == "spec" and re.search(r"^\s*- \[[xX]\]", read(d / "tasks.md"), re.M):
        found.append("speckit-implement")
    return found


def entries(path: Path, needle: str):
    """The JSON entries of a transcript whose line contains `needle`."""
    try:
        with path.open(encoding="utf-8", errors="ignore") as f:
            for line in f:
                if needle in line:
                    try:
                        entry = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(entry, dict):
                        yield entry
    except OSError:
        return


def blocks(entry: dict) -> list[dict]:
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return [b for b in content or [] if isinstance(b, dict)]


def session_title(data: dict, transcript: Path | None) -> str | None:
    """The hook input does not always carry the title; the transcript then has it."""
    current = data.get("session_title")
    if not current and transcript:
        for entry in entries(transcript, '"custom-title"'):
            if entry.get("type") == "custom-title":
                current = entry.get("customTitle") or current
    return current.strip() if current else None


def renamed_to(transcript: Path | None) -> str | None:
    """The last title the session gave itself. The sidebar of the desktop app follows this call, not
    the title a hook returns."""
    last = None
    for entry in entries(transcript, "set_session_title") if transcript else ():
        for b in blocks(entry):
            args = b.get("input") or {}
            if str(b.get("name", "")).endswith("set_session_title") and args.get("session_id") == "self":
                last = args.get("title") or last
    return last


def skills_used(transcript: Path) -> set[str]:
    """Spec Kit skills the session or one of its subagents called. Reading SKILL.md counts too."""
    used: set[str] = set()
    for file in (transcript, *sorted((transcript.with_suffix("") / "subagents").glob("**/*.jsonl"))):
        for entry in entries(file, "speckit-"):
            for b in blocks(entry):
                args = b.get("input") or {}
                if entry.get("type") == "user" and b.get("type") == "text":
                    typed = r"<command-name>/?(speckit-[a-z-]+)</command-name>"
                    used.update(re.findall(typed, b.get("text", "")))
                elif b.get("name") == "Skill":
                    used.add(str(args.get("skill", "")).lstrip("/"))
                elif b.get("name") in ("Read", "Bash"):
                    text = str(args.get("file_path") or args.get("command") or "")
                    if not re.search(r"\bgit (diff|log|show|add)\b", text):
                        used.update(re.findall(r"skills/(speckit-[a-z-]+)/SKILL\.md", text))
    return used


def state_file(session_id: str) -> Path:
    d = Path(tempfile.gettempdir()) / "zoo-session-title"
    d.mkdir(exist_ok=True)
    return d / (re.sub(r"[^A-Za-z0-9_-]", "_", session_id) + ".json")


def project_root(cwd: str | None) -> Path:
    for d in (cwd, os.environ.get("CLAUDE_PROJECT_DIR")):
        if d:
            top = subprocess.run(
                ["git", "-C", d, "rev-parse", "--show-toplevel"], capture_output=True, text=True
            ).stdout.strip()
            if top:
                return Path(top)
    return Path(cwd or ".")


def run_hook(data: dict) -> dict | None:
    """The JSON a hook call answers with, None for no answer."""
    event = data.get("hook_event_name", "")
    root = project_root(data.get("cwd"))
    path = data.get("transcript_path")
    transcript = Path(path) if path and Path(path).exists() else None
    current = session_title(data, transcript) or ""

    if current in ROLES:
        if event != "SessionStart":
            return None
        hint = f"Your role is {current}. Read {ROLES[current]} in full before you work."
        return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": hint}}

    file = state_file(str(data.get("session_id") or "none"))
    try:
        state = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    m = TITLE.match(current)
    if m:
        kind, slug = m.group(1).lower(), m.group(2)
    elif not current and state:
        kind, slug = state["kind"], state["slug"]
    else:
        return None
    present = steps_present(root, kind, slug)
    if (state.get("kind"), state.get("slug")) != (kind, slug):
        # What is there at the first call was made by another session and is never asked about.
        state = {"kind": kind, "slug": slug, "known": present, "asked_title": None}
    new = title(root, kind, slug)
    answer = None

    if event in ("SessionStart", "UserPromptSubmit"):
        out = {"sessionTitle": new} if new != current else {}
        if event == "SessionStart":
            out["additionalContext"] = f"Read {CHILD_RULES[kind]} before you work; it also binds you."
        if out:
            answer = {"hookSpecificOutput": {"hookEventName": event, **out}}
    elif event == "Stop" and not data.get("stop_hook_active"):
        reasons = []
        added = [s for s in present if s not in state["known"]]
        if added and transcript:
            used = skills_used(transcript)
            skipped = [s for s in added if s not in used]
            state["known"] = state["known"] + added  # each step is checked once
            if skipped:
                reasons.append(
                    f"{slug} has a result whose skill did not run in this session: "
                    + ", ".join(f"/{s}" for s in skipped)
                    + ". Call the skill now and compare what exists with its instructions: catch up on "
                    "prerequisites and checks, add what is missing, do not rewrite what is good. If the "
                    "step was left out for a reason, state the reason in one sentence. This reminder "
                    "comes once per step."
                )
        if present and new not in (state["asked_title"], renamed_to(transcript)):
            state["asked_title"] = new
            reasons.append(
                f'Progress changed. Rename this session to "{new}" with '
                'mcp__ccd_session_mgmt__set_session_title (session_id "self") if that tool exists; '
                "otherwise ignore this."
            )
        if reasons:
            answer = {"decision": "block", "reason": "\n\n".join(reasons)}
    file.write_text(json.dumps(state), encoding="utf-8")
    return answer


def main(argv: list[str]) -> int:
    if argv[1:] == ["hook"]:
        try:
            data = json.load(sys.stdin)
        except ValueError:
            return 0
        answer = run_hook(data)
        if answer:
            print(json.dumps(answer))
        return 0
    if len(argv) == 4 and argv[1] == "title" and argv[2] in STEPS:
        print(title(project_root(os.getcwd()), argv[2], argv[3]))
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
