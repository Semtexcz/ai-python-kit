# AI Python Kit

AI Python Kit is a toolkit for maintainers and coding agents who want consistent engineering quality in new and existing Python projects. It combines project-owned policy, a Copier overlay, existing verification tools, portable Agent Skills, and review based on evidence.

**Status** · PY-M3F final MVP candidate (architecture fitness metrics and
non-blocking CI handoff). The [M3F report](docs/m3f-report.md) records the
#7/#8 implementation, dogfood, local verification, migration impact and
non-blocking hosted handoff; the [M3D/E report](docs/m3d-m3e-report.md) records
the prior #5/#6 component-metrics work. MVP scope is frozen for consolidated
independent acceptance; review, merge, issue closure and release decisions
remain separate.

The kit supports project initialization, adoption, and tagged updates with Copier. Composable profiles guide engineering choices. The local and CI workflow runs the same checks, and maintainers retain authority over policy exceptions and acceptance.

## Start here

| Document | Purpose |
| --- | --- |
| [Project intent](PROJECT_INTENT.md) | Purpose, success criteria, and ecosystem boundaries |
| [Agent instructions](AGENTS.md) | Repository rules and required reading |
| [MVP architecture and lifecycle](docs/mvp.md) | Requirements, configuration ownership, profiles, and workflows |
| [Project lifecycle](docs/lifecycle.md) | Initialize, adopt, update, conflict, and rollback procedures |
| [Engineering policies](docs/policies.md) | Architecture, dependencies, typing, documentation, and testing |
| [Verification and acceptance](docs/verification.md) | Commands, review evidence, and acceptance cases |
| [Agent Skills](docs/skills.md) | Discovery, guardrails, and upstream provenance |
| [Toolchain evidence](docs/toolchain.md) | Pinned versions, licenses, probes, and limitations |
| [Upstream research and decisions](docs/upstream.md) | Candidate evaluations and reuse opportunities |
| [Implementation plan](docs/implementation-plan.md) | M0–M3 scope and exit criteria |
| [M0 report](docs/m0-report.md) | Readiness verdict, traceability, and open risks |
| [M1/M2 report](docs/m1-m2-report.md) | Implementation, traceability, evidence, and M3 handoff |
| [M3A report](docs/m3a-report.md) | Technical remediation and independent acceptance handoff |
| [M3B acceptance](docs/m3b-acceptance.md) | Independent MVP acceptance findings |
| [M3C report](docs/m3c-report.md) | Final acceptance remediation, verification, and hosted matrix evidence |
| [M3D/E report](docs/m3d-m3e-report.md) | Component metrics, modularity review workflow, and verification evidence |
| [M3F report](docs/m3f-report.md) | Architecture fitness metrics, non-blocking CI handoff, final MVP verification evidence |

## Repository layout

- `copier.yml` and `template/` produce the namespaced overlay.
- `tests/` verifies the template, adapter, lifecycle, skills, and real-tool gates.
- `docs/` holds the contract, operational guidance, and evidence.
- The kit itself uses `pyproject.toml`, `uv.lock`, and the root `justfile` for maintainer checks.

Related work includes [ai-devkit](https://github.com/Semtexcz/ai-devkit), [ai-project-planner](https://github.com/Semtexcz/ai-project-planner), and [ai-docs-kit](https://github.com/Semtexcz/ai-docs-kit). The kit follows the open [Agent Skills specification](https://agentskills.io/specification).
