# AI Python Kit documentation

This is the canonical documentation index for readers and agents. Start with the
current contract or task route below; historical reports and revision-bound evidence
live separately in the [history index](history/README.md). The managed documentation
evidence policy is [.ai-docs/policy.md](../.ai-docs/policy.md), and project-specific
context is in [.ai-docs/project.md](../.ai-docs/project.md).

For the project's purpose and boundaries, see [Project intent](../PROJECT_INTENT.md).
Repository agent rules are in [AGENTS.md](../AGENTS.md).

## Current documentation

| Topic | Reader need/type | Audience | Path | Evidence entry point |
| --- | --- | --- | --- | --- |
| Start, adopt, update, roll back, or migrate a Python project | How-to | Maintainers and project users | [Project lifecycle](how-to/lifecycle.md) | [MVP architecture](architecture/mvp.md#lifecycle) and [lifecycle tests](../tests/test_lifecycle.py) |
| Update or add a documentation page | How-to | Contributors and agents | [Update the documentation](how-to/update-documentation.md) | [.ai-docs/policy.md](../.ai-docs/policy.md) |
| v0.1.0 product contract, ownership, profiles, and workflows | Architecture/reference | Maintainers and project users | [MVP architecture and lifecycle](architecture/mvp.md) | [Project intent](../PROJECT_INTENT.md) and linked tests |
| Approved composition boundaries and the Engineering Kit export identity | Architecture/decision | Maintainers and reviewers | [M2.5 migration decision](architecture/m2.5-migration-plan.md) | Linking sources in the decision and [snapshot tests](../tests/test_engineering_snapshot.py) |
| Engineering policy values and gate semantics | Reference | Maintainers and project users | [Engineering policies](reference/policies.md) | Template native configuration and adapter tests |
| Verification commands, stages, evidence, and acceptance cases | Reference | Maintainers and project users | [Verification and acceptance](reference/verification.md) | [Maintainer workflow](../.github/workflows/maintainer.yml) and Python tests |
| Python workflow skills, guardrails, and upstream provenance | Reference | Maintainers and agents | [Agent Skills](reference/skills.md) | Template skills, provenance manifest, and skill tests |
| Pinned tool versions, licenses, probes, and limitations | Reference | Maintainers | [Toolchain evidence](reference/toolchain.md) | `pyproject.toml`, `uv.lock`, and maintainer workflow pins |
| Documentation evidence, writing, and review rules | Reference | Contributors and reviewers | [Documentation policy reference](reference/documentation-policy.md) | [.ai-docs/policy.md](../.ai-docs/policy.md) |
| Milestone sequence, status, and exit criteria | Governance | Maintainers | [Implementation plan](governance/implementation-plan.md) | Approved decisions and historical evidence links |
| Historical reports, acceptance records, and research evidence | History index | Reviewers and maintainers | [History and evidence](history/README.md) | Revision-bound records listed there |

## Documentation checks

From the repository root:

```sh
pre-commit run --config .ai-docs/pre-commit-config.yaml --all-files
```

The standalone configuration checks project-owned Markdown: `.ai-docs/**/*.md`,
`docs/**/*.md`, and the root files `README.md`, `AGENTS.md`, `PROJECT_INTENT.md`, and
`THIRD_PARTY_NOTICES.md`. It does not lint `template/`, which contains renderer
seeds, the managed Python overlay, the approved Engineering Kit snapshot, and
vendored upstream skills. Generated caches, environments, and build artifacts are
excluded. See [.ai-docs/project.md](../.ai-docs/project.md#local-policy-additions) for
the scope rationale.

markdownlint-cli2 and Lychee establish Markdown syntax and local reachability only;
they do not establish factual support, reader fit, or semantic completeness. Use the
[documentation review workflow](../.ai-docs/skills/docs-review/SKILL.md) for that.

## Documentation toolkit

AI Python Kit installs ai-docs-kit as a maintainer-only Copier template. Its managed
entry point is [.ai-docs/README.md](../.ai-docs/README.md), with the skill catalog at
[.ai-docs/skills/README.md](../.ai-docs/skills/README.md) and the Copier lineage in
`.copier-answers.ai-docs-kit.yml`. The Docs Kit is not rendered into generated Python
consumers; consumer files come only from `template/`.
