# Project documentation context

This file is seeded once and then owned by this repository. Keep it short; link
evidence instead of copying it. The managed baseline policy lives in
[policy.md](policy.md) and is not repeated here.

## Project

- Name: AI Python Kit
- Purpose: Provide project-owned Python engineering policy, a Copier overlay,
  portable Agent Skills, and deterministic verification for maintainers and coding
  agents. See [Project intent](../PROJECT_INTENT.md).
- Audience: Maintainers of Python projects and the people and agents contributing to
  them.
- Primary language for documentation: English.
- Documentation root: `docs`

## Terminology

| Term | Meaning in this project | Source |
| --- | --- | --- |
| Canonical check | The pinned Python verification entry point run locally and in CI | [Verification](../docs/reference/verification.md#entry-point) |
| Engineering Kit snapshot | Approved static copy of AI Software Engineering Kit v0.1.0 inside the Python overlay | [Migration decision](../docs/architecture/m2.5-migration-plan.md) |
| Maintainer-only | Installed in this repository for its maintainers and excluded from generated Python consumers | [Copier configuration](../copier.yml) and `.copier-answers.ai-docs-kit.yml` |
| Python overlay | Managed files under `.ai-python/kit/` rendered from `template/` | [MVP architecture](../docs/architecture/mvp.md#file-ownership) |

## Evidence locations

| Evidence kind | Location | Notes |
| --- | --- | --- |
| Source code or implementation | `copier.yml`, `template/` | Renderer, policy adapter, native configuration seeds, and shipped skills. |
| Configuration and defaults | `pyproject.toml`, `uv.lock`, `justfile`, `.github/workflows/maintainer.yml` | Maintainer Python gates and CI; project defaults live in templates. |
| Tests or verification records | `tests/`, `docs/reference/verification.md`, `docs/history/` | Deterministic Python tests, gate contract, and revision-bound historical evidence. |
| Operational records or policies | `PROJECT_INTENT.md`, `docs/reference/policies.md`, `docs/architecture/mvp.md`, `.ai-docs/policy.md` | Current authority and managed documentation evidence policy. |
| Decision records | `docs/architecture/m2.5-migration-plan.md`, `docs/history/research/upstream.md` | Approved composition decision and historical selection research. |
| Requirements or specifications | `docs/architecture/mvp.md`, `docs/governance/implementation-plan.md` | Current product contract and milestone sequence. |

## Existing documentation

| Existing entry point | Audience | Notes |
| --- | --- | --- |
| [docs/README.md](../docs/README.md) | Maintainers, users, and agents | Canonical documentation index and route map. |
| [PROJECT_INTENT.md](../PROJECT_INTENT.md) | Maintainers and agents | Purpose, principles, success criteria, and ecosystem boundaries. |
| [AGENTS.md](../AGENTS.md) | Agents and maintainers | Repository rules, required reading, and documentation routing. |

## Optional integrations

| Toolkit or reference | Status | Entry point |
| --- | --- | --- |
| OpenSpec requirements | Absent | No `openspec/specs/` tree is installed. |
| Planning toolkit artifacts | Absent | Planning status is project-owned in [the implementation plan](../docs/governance/implementation-plan.md). |
| Development toolkit artifacts | Embedded snapshot only | The approved Engineering Kit export is at `template/.ai-python/kit/engineering/README.md`; no standalone Dev Kit overlay is installed. |
| AI Docs Kit | Installed, maintainer-only | [.ai-docs/README.md](README.md) and `.copier-answers.ai-docs-kit.yml`; not rendered into Python consumers. |

## Local policy additions

These additions extend scope without relaxing the managed evidence policy:

- The documentation root is `docs`. Current user documentation, architecture,
  development governance, and historical evidence use separate category paths.
- `.ai-docs/pre-commit-config.yaml` checks `.ai-docs/**/*.md`, `docs/**/*.md`, and
  the root files `README.md`, `AGENTS.md`, `PROJECT_INTENT.md`, and
  `THIRD_PARTY_NOTICES.md` with both markdownlint-cli2 and Lychee.
- `template/` is excluded from documentation lint and link checks because it holds
  renderer seeds, the managed Python overlay, the approved Engineering Kit snapshot,
  and vendored upstream skills with their own validation and provenance contracts.
  `.git`, virtual environments, caches, and generated artifacts are also excluded.
- Historical records are read-only evidence by default. Correcting a broken link or
  lint violation must not rewrite historical outcomes or revision identities.
- Docs Kit content and answers are maintainer-only and stay outside `template/` so
  generated Python consumers do not receive them.

## Known unknowns

- Original-material license grant and holder: maintainer decision pending; see
  [Third-party notices](../THIRD_PARTY_NOTICES.md).
- Release approval and publication: maintainer decision pending after independent
  review.
- Platforms other than Linux x86-64 with stable CPython 3.11–3.15: unverified; see
  [Toolchain limitations](../docs/reference/toolchain.md#known-limitations).
