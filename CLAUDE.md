# mobility-model-zoo

An open collection of small machine learning models for mobility, grouped by topic and published on Hugging Face with honest model cards. It has one maintainer, so a small finished step beats a large open one. This repository builds, measures and publishes models. Applications that use them are out of scope here.

## Ground rules

[The constitution](.specify/memory/constitution.md) decides; this list only points to what is needed most often.

- **Claude is a development assistant, never part of model learning (Principle XI, no exceptions).** Nothing Claude writes becomes training data, a label, a gold item, an evaluation judgment or a signal for selecting a model. Claude never performs the task of a zoo model, for example extracting jobs, pains or gains from source texts, not even as a test. The only carve-out is a labeling guideline the owner has approved with hashes. This holds in every role and every step below.
- **Product development comes first.** `productdev` is the active topic; `security` and `condition-monitoring` are maintained, and new models there are only recorded as ideas ("Topic Focus").
- **Publishing is the owner's decision.** Models go out only through the release pipeline, after `zoo check` and the owner's approval of the card ([adding a model](docs/adding-a-model.md)). No session tags, publishes or uploads on its own.
- **Status is honest.** `released` only when all criteria are met, otherwise `experimental` with the missed criteria named (Principle IX).
- **Clean provenance.** Every source, dataset and third-party model has its origin, licence and permitted use on record before it is used; restrictions carry over (Principle VI). Datasets and collected texts never go into git.
- **Frozen stays frozen.** Benchmarks, published versions and `planned` in the roadmap are never edited; a fix is a new version.
- **The repository is public.** No personal data, no credentials, no local paths, nothing about other projects or private matters, also not in commits, pull requests, ideas and bug reports. Drafts and social media material stay outside the repository.
- **Everything in the repository is English.** Talk to the owner in the language they write in.

## Commands

```bash
uv sync --extra jtbd --extra release --extra edge --extra catalog   # ask before the first install
uv run ruff check
uv run pytest tests/unit/test_x.py     # the tests of what you changed; CI picks the rest
uv run zoo validate --all              # model and topic records
uv run zoo roadmap check               # roadmap record and pace reviews
uv run zoo compliance render           # after changes to the register or its templates
uv run zoo compliance check --ci       # licences, notices, personal data, secrets
python3 scripts/next_spec_number.py    # next free spec number (Build only)
```

Layout: [docs/layout.md](docs/layout.md). A new file outside the known folders needs a rule in `scripts/ci/select_tests.py`.

## Spec Kit

- Features: `/speckit-specify`, `/speckit-plan`, `/speckit-tasks`, `/speckit-implement`, in `specs/NNN-<name>/`.
- Ideas: `/speckit-assess-intake`, `-research`, `-define`, `-shape`, `-decide`, in `.specify/assessments/<slug>/`.
- Bugs: `/speckit-bug-assess`, `/speckit-bug-fix`, `/speckit-bug-test`, in `.specify/bugs/<slug>/`.

Run every step by calling its skill, never from memory. A hook reminds once of a step whose skill did not run.

## Sessions

```text
Zoo                     state, roadmap, releases, "Waiting for you", the workflow itself
Ideas                   the only way in for new models, data and website ideas
└── Idea III·· <slug>   one idea, intake to decide
Build                   hands out spec numbers, starts specs and bugs
├── Spec II··· NNN-<name>
└── Bug I·· <slug>
```

The title tells a session its role. Zoo, Ideas and Build read their file in [docs/sessions/](docs/sessions/README.md) at the start and after every summary of the conversation. If a request belongs to another role, say which one instead of doing it.

**Child sessions** (Idea, Spec, Bug):

- An Idea reads `docs/sessions/ideas.md` first, a Spec or Bug `docs/sessions/build.md`.
- One matter, one branch, one pull request. If it turns out to be two, tell the session that started you.
- Anything found on the way that is not part of the matter goes on: an idea to Ideas, a bug to Build. Do not build it into the running branch, even if it would be quick.
- Before reporting a bug, check that it still exists on current `origin/main`.
- A spec uses the number in its start prompt, as `SPECIFY_FEATURE_DIRECTORY=specs/NNN-<name>`. Without a number, ask Build; do not count folders.
- **Merge only on the owner's word**, given for this pull request. Green checks are not a word.
- After the merge the session is done and can be archived.

**Friction** in the workflow (waiting, repeated questions, rules that contradict each other, work done twice): tell Zoo in one or two sentences with an example, then carry on. Zoo keeps the list in [docs/process.md](docs/process.md).
