# Agent Skills and project guardrails

The kit uses the open [Agent Skills specification](https://agentskills.io/specification) and the [AGENTS.md convention](https://agents.md/). The six workflow skills and the reviewed upstream material are implemented under `.ai-python/kit/skills/`; the overlay renders them into each project.

## Discovery and precedence

The canonical Python copy lives in `.ai-python/kit/skills/<name>/SKILL.md`.
The three shared workflows are imported unchanged with the
[Engineering Kit snapshot](../../template/.ai-python/kit/engineering/README.md)
and have their own `engineering/skills/` location inside the managed overlay. Each folder and frontmatter name match. Write a short description with triggering tasks. Keep workflow text in the entry and task-specific examples or sources in `references/`. Default to documentation-only skills. The maintainer acceptance suite validates structure with the pinned upstream `skills-ref validate` command, outside the consumer tool group. Validation covers the metadata shape. Content, licensing and trust need review. [Reference validator](https://github.com/agentskills/agentskills/tree/main/skills-ref). [Skill authoring guidance](https://learn.chatgpt.com/docs/build-skills).

Generated root `AGENTS.md` identifies the authority, workflow entry point and mandatory guardrails. Adoption adds a reviewed routing block without removing existing instructions. Configure the host to search the canonical location when supported. For hosts that use a project discovery directory such as `.agents/skills`, opt in by linking individual directories where the host and platform support links. Never claim a discovered name without checking for collisions. If native discovery or links are unavailable, read the appropriate `SKILL.md` directly and follow the linked references. Use the [embedded discovery and coexistence rules](../../template/.ai-python/kit/README.md#skill-discovery) for shared skills.

Project instructions and adopted policy govern local choices. Apply the
adopted shared requirements within their scope and the Python references for
their realization. Skills guide task execution, and reviewed optional upstream
recommendations remain advisory. Raise incompatible project rules before acting. Mandatory gates and review requirements apply regardless of skill activation. Reuse the [engineering policies](policies.md) and [verification contract](verification.md) via links.

## Kit workflows

| Skill | Trigger and result |
| --- | --- |
| `python-implement` | Start an authorized change or refactoring. Inspect policy, review thresholds, similar code, alternatives and relevant contracts. Make a small cohesive change with meaningful tests and docstring updates. Invoke verification and record metric-trigger dispositions. After authorized push, record one bounded non-blocking CI handoff rather than waiting on remote runs. |
| `python-review` | Review a concrete diff independently of its author. Inspect code, tests, tool output and component-metric triggers; record a reasoned disposition for each applicable trigger and report actionable findings. For hosted verification, resume the non-blocking handoff and check actual matrix jobs against the exact candidate SHA. A green gate does not substitute for semantic review. |
| `python-audit` | Review project-level engineering risks, scope, metric trends and approved exceptions against actual code and evidence. Reuse the same evidence and findings format as review. |
| `python-verify` | Run the applicable unified check, report stage outcomes plus `REVIEW`/`EXCEPTION` metric and `ARCHITECTURE` graph lines, preserve pending evidence for skipped/unexecuted work, and use the non-blocking CI handoff plus independent exact-SHA matrix verification. |
| `python-architecture` | Select or assess proportionate boundaries, direction, component metrics, advisory graph fitness metrics/baseline deltas and contracts. Reject mechanical splitting; prove static constraints with positive and negative fixtures and do not treat graph metrics as a score or contract replacement. |
| `python-dependencies` | Compare reuse options, evaluate compatibility and approve-through-maintainer workflow, and review manifest and lock changes. |

Keep six small entries for distinct triggers. Share one review checklist for review and audit and one evidence reference for implementation and verification. Route architecture and dependencies only when relevant. Load scientific or asynchronous guidance in context. Upstream skills supplement these entries and do not replace them.

## Non-blocking CI handoff

Implementation and verification workflows apply the shared
[non-blocking external verification contract](https://github.com/Semtexcz/ai-software-engineering-kit/issues/5)
through the Python [evidence reference](../../template/.ai-python/kit/references/evidence.md#non-blocking-ci-handoff)
until a reviewed shared export is available. Root and adoption routing,
`python-implement`, `python-verify`, `python-review` and `python-audit` all
route to truthful candidate-SHA handoff records and independent exact-matrix
verification. Pending, missing, failed or superseded CI is not acceptance; the
embedded Engineering Kit snapshot is unchanged.

## Mandatory guardrails

The generated root and adoption snippet route to
[ENG-GUARD-01](../../template/.ai-python/kit/engineering/requirements.md#eng-guard-01)
and the [Python guardrails](../../template/.ai-python/kit/references/guardrails.md).
Both are reachable locally without skill activation. Repository controls
enforce the existing maintainer review and exception rules below.

## Approvals and exceptions

Keep the exception ledger in project-owned `.ai-python/policy.toml` as `[[exceptions]]` records. Require stable unique nonempty string `id`, exact `rule`, narrow `target` (specific path/object, import pair, dependency name, or baseline threshold), `reason`, accountable `owner`, `approved_by`, date `approved_on`, UTC date `expires_on` (effective through that date), and `approval_ref` pointing to the human decision that identifies the approved scope. Local and CI use current UTC for acceptance and record the date. Test fixtures can freeze the date for repeatable boundary cases. An expired record fails the applicable gate before allowing a violation. An unapproved proposal stays in the change discussion and confers no permission.

For `stdlib-only`, use exact normalized package names, with `rule = "dependency.runtime"` or `"dependency.development"`. Native exceptions use exact rule codes and paths, objects, or import edges. Component-metric exceptions use exact `metric.*` or native Ruff metric rules with `path` or `path:symbol` targets and a positive integer `baseline`; new targets and worsening beyond the baseline still fail. Tool flags and narrow native suppressions apply the exceptions. Records point to the implementing suppression where needed. Maintainers review mappings where tool output has no stable identity. Review dependency additions and lock diffs even when no exception is used. When a policy requires prior approval, capture a scoped human decision before introducing the dependency. Never raise thresholds, disable the metrics stage, add blanket exclusions or self-approve a waiver; the adapter validates structure while a human authenticates approval.

Protect the default branch and require passing CI, a human maintainer review of changes to policy, tool configs, gates, workflows, skills, suppressions and dependency files, and a fresh approval after relevant changes. On GitHub use required checks and owner review with stale reviews dismissed as supported by the repository's rules. For local-only projects the maintainer reviews and accepts the exact change from a separate trusted action. In a permitted repository with no protection, the acceptance report explicitly states that approval is manual. Structural validation verifies scope, dates and references. It cannot authenticate a reviewer or prove that the decision covers the final content. [GitHub rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets).

## Upstream skill provenance

The maintainer source owns `.ai-python/kit/upstream-skills.toml`; Copier carries it beside the skills. Each entry records name, repository, exact path, commit, upstream version when declared, license and notice location, distribution mode, profiles, purpose, incompatibilities, changes, and SHA-256 per included file. Record pinned entries even when linked as references. M2 generates exact file lists and hashes from the candidate snapshot and checks all referenced files before shipping.

| Skill and source | Use and scope | Redistribution and reconciliation |
| --- | --- | --- |
| `modern-python` · Trail of Bits · `plugins/modern-python/skills/modern-python` at `149d7b21f4067765b82e67029730b42d228ef4b4` | Vendored copy for setup, project packaging and uv/Ruff guidance across profiles. | Ships reviewed `SKILL.md`, referenced Markdown, referenced templates, `LICENSE`, `NOTICE.md`, and upstream URL. CC BY-SA 4.0; unmodified. Kit pinning, mypy, dependency approvals, native policy locations and explicit migration authorization take precedence over generic ty, prek and migration advice. [Pinned entry](https://github.com/trailofbits/skills/blob/149d7b21f4067765b82e67029730b42d228ef4b4/plugins/modern-python/skills/modern-python/SKILL.md) · [Pinned license](https://github.com/trailofbits/skills/blob/149d7b21f4067765b82e67029730b42d228ef4b4/LICENSE) |
| `python-pytest` v1.0.0 · Nathan Gage · `skills/python-pytest` at `c5b961b32447e1be7dedea45ef166e74bb987f77` | Pinned reference for testing and review guidance across profiles, especially independent oracles, deterministic concurrency, isolation, and mocking. | MIT is declared, but the repository provides no copyright and permission notice suitable for redistribution. M2 therefore ships a pinned reference only, with no local content. Kit markers, dependency approvals and socket policy govern execution. [Pinned entry](https://github.com/nathan-gage/python-skills/blob/c5b961b32447e1be7dedea45ef166e74bb987f77/skills/python-pytest/SKILL.md) · [Upstream license declaration](https://github.com/nathan-gage/python-skills/blob/c5b961b32447e1be7dedea45ef166e74bb987f77/README.md#license) |
| `python-best-practices` v1.5.0 and `python-async-best-practices` v1.0.0 · Nathan Gage · `skills/python-best-practices` and `skills/python-async-best-practices` at the same commit | Pinned references for Python design/review and optional async backend or desktop work. | MIT declared. Link only, with no local modifications. Use rules as context and respect the project's Python baseline, dependency controls and conventions. [Best practices](https://github.com/nathan-gage/python-skills/blob/c5b961b32447e1be7dedea45ef166e74bb987f77/skills/python-best-practices/SKILL.md) · [Async practices](https://github.com/nathan-gage/python-skills/blob/c5b961b32447e1be7dedea45ef166e74bb987f77/skills/python-async-best-practices/SKILL.md) |

Keep third-party materials under their own notices. Avoid bringing upstream installers, plugin wrappers, extractors and generated evaluation data into the kit. To update, inspect a specific commit on a change branch, compare the exact directories and transitive references, review content/license and policy conflicts, update hashes and notices, validate metadata, then record maintainer approval. Consumers receive revisions via Copier update. Skill activation and verification require no upstream auto-fetch. [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
