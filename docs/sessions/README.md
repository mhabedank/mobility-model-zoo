# Sessions

Three permanent Claude Code sessions share the work. Each has one file with its rules; rules for everyone are in [CLAUDE.md](../../CLAUDE.md), and the [constitution](../../.specify/memory/constitution.md) stands above both.

| Title | Does | Rules |
|---|---|---|
| `Zoo` | state, roadmap, releases, "Waiting for you", the workflow | [zoo.md](zoo.md) |
| `Ideas` | takes in ideas, assesses each in a child session | [ideas.md](ideas.md) |
| `Build` | hands out spec numbers, starts specs and bugs as child sessions | [build.md](build.md) |

## Titles of child sessions

A child starts as `Idea <slug>`, `Spec NNN-<name>` or `Bug <slug>`. `scripts/session_title.py` adds a progress bar, one `I` per finished step, read from the files in the repository:

| Title | Steps |
|---|---|
| `Idea IIII· <slug>` | intake, research, define, shape, decide |
| `Spec III·· NNN-<name>` | spec, plan, tasks, implementation started, all tasks done |
| `Bug II· <slug>` | assess, fix, test verified |

| Sign | Meaning |
|---|---|
| `Idea IIIII` | assessment finished, waiting for the owner, whatever the verdict |
| `Idea IIII?` | needs clarification |
| `Idea IIII√`, `Idea IIII×` | the owner decided go or kill |
| `Bug II?` | the test failed or passed only in part |

The hooks in `.claude/settings.json` run the script at the start, at every message and at the end of every answer. At the end they can stop a child once per change: to rename itself, because the sidebar of the desktop app follows only that call, and to catch up on a step whose skill did not run. To see a title by hand: `python3 scripts/session_title.py title idea <slug>`.

## Handovers

An answer triggered by another session's message can only propose a new session, not start it. So a handover arrives at the owner as a card, and one click starts it. If the owner writes `start <slug>` in Ideas or Build, the session starts the child directly.
