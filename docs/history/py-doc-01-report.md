# PY-DOC-01 Docs Kit adoption and documentation refactoring

Branch `feat/py-m3a-technical-remediation` on [PR #3](https://github.com/Semtexcz/ai-python-kit/pull/3),
continuing from `6cadad3f7c4b44a9fc2a0e9fa5f7e30e4a7d7ed2`. The adoption commit
`14df333` installed ai-docs-kit through its native Copier workflow at pinned commit
[`bb5bd5767bde0688010c6987536ab6264a0e6c46`](https://github.com/Semtexcz/ai-docs-kit/commit/bb5bd5767bde0688010c6987536ab6264a0e6c46)
with `docs_dir=docs` and a dedicated answers file. The refactoring commit applies
Docs Kit issues [#7](https://github.com/Semtexcz/ai-docs-kit/issues/7) and
[#8](https://github.com/Semtexcz/ai-docs-kit/issues/8) as documentation architecture
guidance.

## Changes

- Selected `docs` as the canonical documentation root and reduced the root README to
  current entry points and repository layout.
- Added the canonical [documentation index](../README.md) and separated current
  how-to, reference, architecture, governance, and historical evidence directories.
- Moved historical reports, acceptance findings, research, and verification records
  into `docs/history/`, preserved revision-bound content and outcomes, recorded the
  old-to-new path map in [the history index](README.md), and updated affected links.
- Filled `.ai-docs/project.md`, extended `.ai-docs/pre-commit-config.yaml` to all
  project-owned Markdown with explicit `template/` exclusions, integrated the
  documentation skills into `AGENTS.md`, added `just docs-check`, and added the pinned
  documentation job to maintainer CI.
- Kept Docs Kit maintainer-only under `.ai-docs/` and out of `template/`; no generated
  Python consumer files, production behavior, technical contracts, or approved
  Engineering Kit snapshot were changed.

## Verification evidence

Environment: Linux x86-64, CPython 3.15.3, uv 0.13.15, Copier 9.19.1, just 1.59.0,
pre-commit 4.7.0, markdownlint-cli2 0.24.1 through pre-commit, Lychee 0.24.2, and
local Node.js 26.15.0 (maintainer CI pins Node.js 24). Checks ran on the refactoring
change set before publication. Hosted CI was not awaited.

| Command or check | Observed outcome |
| --- | --- |
| Native Copier adoption: `.venv/bin/copier copy --defaults --vcs-ref bb5bd5767bde0688010c6987536ab6264a0e6c46 -d "project_name=AI Python Kit" -d "docs_dir=docs" --answers-file .copier-answers.ai-docs-kit.yml https://github.com/Semtexcz/ai-docs-kit.git .` | Exit 0; installation recorded in `14df3331acd7bbed57e32dcf0daf3b6acd27a946`; existing `docs/` files preserved. |
| `just docs-check` | Exit 0; markdownlint-cli2 and offline Lychee passed over `.ai-docs/`, `docs/`, and the four configured root documents. |
| `UV_OFFLINE=1 just check` | Exit 0; Ruff format/lint and mypy passed on 15 adapter sources; **223 passed**, 58 deselected. Includes the new documentation-scope tests. |
| `UV_OFFLINE=1 uv run --locked pytest -m 'e2e and not network' -q` | Exit 0; **57 passed**, 224 deselected. |
| `just validate-skills` | Exit 0; all ten shipped consumer skills validated. |
| Clean onboarding from a temporary Git snapshot: `copier copy --defaults <source> <staging>`, then `just ... validate`, `uv lock`, `just ... provision`, `just ... check` | Exit 0. Generated consumer contained no `.ai-docs/` directory or Docs Kit answers file; all stages passed offline, with 3 tests and 100% coverage. |
| `sha256sum --strict --check MANIFEST.sha256` in `template/.ai-python/kit/engineering/` | Exit 0; all 21 entries matched the approved snapshot. |

Live network advisory tests were deselected. No generated consumer files, production
behavior, technical contracts, other kit snapshots, or Copier ownership boundaries
were changed; no merge, release, or issue closure was performed.
