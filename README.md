# AI Python Kit

AI Python Kit is a toolkit for maintainers and coding agents who want consistent
engineering quality in new and existing Python projects. It combines project-owned
policy, a Copier overlay, existing verification tools, portable Agent Skills, and
review based on evidence.

## Status

v0.1.0 candidate on `feat/py-m3a-technical-remediation` for PR #3. PY-M4R
remediation and PY-DOC-01 documentation adoption/refactoring are complete locally;
independent final review, merge, and release remain separate decisions. Revision-bound
reports and acceptance evidence are listed in the
[history index](docs/history/README.md).

## Start here

Use the [documentation index](docs/README.md) for all current contracts, procedures,
reference pages, and historical evidence. Common starting points:

- [Project lifecycle](docs/how-to/lifecycle.md) — prerequisites and staged
  initialize, adopt, update, migration, and rollback procedures.
- [MVP architecture and lifecycle](docs/architecture/mvp.md) — v0.1.0 contract and
  file ownership.
- [Verification and acceptance](docs/reference/verification.md) — canonical check,
  stages, evidence, and acceptance cases.
- [Agent instructions](AGENTS.md) and [Project intent](PROJECT_INTENT.md) —
  repository rules and purpose.

## Repository layout

- `copier.yml` and `template/` produce the namespaced Python overlay consumed by
  generated projects.
- `.ai-docs/` and `.copier-answers.ai-docs-kit.yml` are the maintainer-only ai-docs-kit
  installation; they are not rendered into Python consumers.
- `docs/` holds the canonical documentation index, categorized current documentation,
  governance, and historical evidence.
- `tests/` verifies the template, adapter, lifecycle, skills, documentation scope, and
  real-tool gates.
- The kit itself uses `pyproject.toml`, `uv.lock`, `justfile`, and
  `.github/workflows/maintainer.yml` for maintainer checks.

Related work includes [ai-devkit](https://github.com/Semtexcz/ai-devkit),
[ai-project-planner](https://github.com/Semtexcz/ai-project-planner), and
[ai-docs-kit](https://github.com/Semtexcz/ai-docs-kit). The kit follows the open
[Agent Skills specification](https://agentskills.io/specification).
