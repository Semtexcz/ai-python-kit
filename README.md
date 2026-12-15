# AI Python Kit

AI Python Kit is a toolkit for maintainers and coding agents who want consistent
engineering quality in new and existing Python projects. It combines project-owned
policy, a Copier overlay, existing verification tools, portable Agent Skills, and
review based on evidence.

## Status

The v0.1.0 candidate is in [PR #3](https://github.com/Semtexcz/ai-python-kit/pull/3).
The independent re-review closed the technical findings at the reviewed revision.
The [PY-M5 release record](docs/history/m5-release-record.md) tracks remaining
acceptance evidence, licensing and maintainer decisions.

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

## Licensing

The [MIT license](LICENSE) covers original AI Python Kit materials. Generated
projects receive the kit's copyright and permission notice in
`.ai-python/kit/LICENSE`. The [third-party notices](THIRD_PARTY_NOTICES.md)
identify bundled works and their terms.

Related work includes [ai-devkit](https://github.com/Semtexcz/ai-devkit),
[ai-project-planner](https://github.com/Semtexcz/ai-project-planner), and
[ai-docs-kit](https://github.com/Semtexcz/ai-docs-kit). The kit follows the open
[Agent Skills specification](https://agentskills.io/specification).
