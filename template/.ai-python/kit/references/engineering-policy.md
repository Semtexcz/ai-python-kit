# Engineering policy map

Project-owned `AGENTS.md` and `.ai-python/policy.toml` govern local choices.
Apply the [local engineering requirements](../engineering/requirements.md)
within their adopted scope. Use the [task cards](../engineering/tasks.md) for
general design, testing and dependency work. Python requirements apply at the
paths below. Raise any authority or scope conflict before proceeding.
Reviewed upstream recommendations remain advisory.

## Authoritative locations

| Concern | Source |
| --- | --- |
| Profiles, quality preset, module map, review thresholds, exceptions | `.ai-python/policy.toml` |
| Ruff lint and format | `.ai-python/config/ruff.toml` |
| mypy scope and strictness | `.ai-python/config/mypy.ini` |
| pydoclint diagnostics and docstring style | `.ai-python/config/flake8.ini` |
| Import contracts | `.ai-python/config/importlinter.ini` |
| Gitleaks rules and exclusions | `.ai-python/config/gitleaks.toml` |
| pytest markers and options | `.ai-python/config/pytest.ini` |
| Coverage mode and threshold | `.ai-python/config/coverage.ini` |
| Runtime and development declarations | `pyproject.toml` and `uv.lock` |
| Dependency import diagnostics | `[tool.deptry]` in `pyproject.toml` |

Do not duplicate these settings in a second file. The unified check passes native paths explicitly.

## Python compatibility and verification

`pyproject.toml` `[project].requires-python` declares the application compatibility floor. Supported stable CPython series are 3.11 through 3.15; new projects default to `>=3.11` compatibility and an exact `3.15.3` verification selector. The project-owned `.python-version` selects the exact CPython patch used by local verification and consumer CI. It must contain an exact supported patch such as `3.15.3`; minor-only selectors such as `3.12` are rejected. Compatibility-sensitive native tools follow the declared minimum: Ruff `target-version` (`py311` through `py315`) and mypy `python_version` match the lower bound in `requires-python`, not the `.python-version` patch. The kit recipe resolves the installed interpreter from `.python-version` and rejects a resolved interpreter whose reported patch differs.

To migrate an existing minor-only selector: choose and review an exact patch for the supported series, install it with `uv python install X.Y.Z`, replace `.python-version` with that exact patch, leave `requires-python` as the application compatibility declaration unless compatibility intentionally changes, align Ruff and mypy targets with that declared minimum, refresh the lock only when compatibility declarations change, and run provision and check. Copier updates preserve the project-owned `.python-version` selector.

## Ruff presence rules and D1/RUF100 migration

The canonical lint invocation excludes Ruff's `D1` presence family and `D417` because the adapter AST check owns mandatory docstring presence for the policy scope and pydoclint owns structured signatures. Existing source suppressions for those presence rules, such as `# noqa: D100`, are now redundant. When RUF100 is enabled by the project-owned Ruff configuration, the canonical lint invocation reports `RUF100 [*] Unused noqa directive (non-enabled: D100)`. Do not re-enable `D1` or disable `RUF100` or the presence gate. Remove the obsolete `D1` directive in an owner-reviewed change, or approve a narrowly scoped temporary native exception with exact rule, target, owner and expiry. A missing docstring for an in-scope declaration still fails the docstring presence stage.

## Architecture

Apply [ENG-ARCH-01](../engineering/requirements.md#eng-arch-01) and
[ENG-DES-01](../engineering/requirements.md#eng-des-01).

`[architecture].style` is `modular`, `layered`, `hexagonal`, or `custom`. `[architecture].reference` names the project-owned boundary document. `[architecture].graph` is `contracts` or `flat`.

Use `flat` only when the package has no intended internal boundary and at most one immediate importable production child (excluding `__init__.py`). Record the reason in the reference. Any other layout uses `contracts` with at least one meaningful Import Linter contract. Keep runtime imports and configuration-based coupling consistent with the static graph.

### Architecture fitness metrics

The unified `architecture-metrics` stage builds the internal package graph with Grimp and writes versioned `.ai-python/evidence/architecture.json`. `[architecture.metrics].granularity` selects `module` (default) or logical `package` components; `importer -> imported` edges are distinct internal static imports, with package `__init__` and isolated nodes included, TYPE_CHECKING imports included, re-exports recorded as their static module imports, configured test roots filtered before aggregation, and external/dynamic/runtime coupling excluded or left to semantic review. Definitions: distinct fan-in/fan-out, cyclic SCCs with internal dependency evidence, instability `fan_out/(fan_in+fan_out)` undefined for isolated nodes, reflexive propagation cost `sum(reachable including self)/N²`, and dependency depth as the longest outgoing path in the SCC condensation DAG. Summary max/nearest-rank p95, top offenders and per-component drill-down are reported; no composite score or refactor prescription is produced.

Graph findings, cycles and baseline deltas are advisory by default while Import Linter remains the architecture gate. `[architecture.metrics].baseline` names a project-owned comparison JSON outside generated `.ai-python/evidence` paths; compatibility requires matching format, graph scope including declared source and configured test roots, granularity and Grimp version. Deltas distinguish new debt from unchanged legacy debt. `ratchet = true` requires that baseline and fails new or worsened component fan-in, fan-out or dependency depth unless an exact approved `[[exceptions]]` record with `architecture.fan_in`, `architecture.fan_out` or `architecture.dependency_depth`, component target and `baseline` cap covers it. Recomputed values above the cap fail; visible covered findings print `EXCEPTION architecture:`. Missing or incompatible baselines never silently pass. Review every `ARCHITECTURE metrics:` summary, cycle and baseline-delta line for semantic suitability; do not game metrics or split cohesive modules mechanically.

## Dependencies

Apply [ENG-DEP-01](../engineering/requirements.md#eng-dep-01). Evaluate runtime,
development, build and verification scopes independently. The defaults are
balanced runtime with prior addition approval and reuse-first development,
where prior addition approval is opt-in. All dependency and lock diffs need
ordinary review.

Runtime and development modes are independent: `reuse-first`, `balanced`, `minimal`, or `stdlib-only`. The reserved `ai-python-kit` group contains verification tools only. Project groups must not include it, and it must not contain application dependencies.

For `stdlib-only`, every direct declaration in that scope needs an exact normalized-package exception with rule `dependency.runtime` or `dependency.development`. Markers and extras do not exempt a declaration. Transitive dependencies introduced by an approved exception still need review. deptry checks missing, unused, transitive, and development-only imports in production code.

## Typing

Apply [ENG-CON-01](../engineering/requirements.md#eng-con-01) to Python types,
validation and contracts. Use explicit code and behavioral tests for
Python-specific preconditions, postconditions and invariants.

`[typing].annotation_scope` records API intent. The mypy configuration is authoritative for checked modules and strictness. All levels check untyped bodies, implicit optional, unused ignores, and redundant casts. Standard requires definitions on production modules. Strict enables the pinned strict preset and explicit-`Any` diagnostics.

Review every `Any`, cast, and ignore for a demonstrated boundary. Prefer real types or validation. Ruff `PGH003` requires a specific rule code on a suppression.

## Docstrings

`[docstrings].format` is `google`, `numpy`, `sphinx`, or `pep257`. `scope` is `public`, `all`, or `custom`; `custom` requires a nonempty `categories` list from `modules`, `classes`, `functions`, `methods`, `properties`, and `tests`. `public_detail` and `private_detail` are independent.

The adapter checks nonempty presence for the effective scope, including async definitions and property getters. Flake8 with pydoclint checks structured signatures except for `pep257`, where the structured check is skipped by policy. Semantic review covers meaning, completeness, units, and factual accuracy. A structurally valid docstring with the wrong units is still wrong.

## Testing

`[testing].categories` selects `unit`, `integration`, `regression`, `property`, and `end_to_end`. Unit and regression are the defaults. Unmarked tests count as unit. `external`, `stochastic`, and `performance` are always excluded from the default selector. Add approved plugin import names to `[testing].plugins`.

Apply [ENG-TEST-01](../engineering/requirements.md#eng-test-01).
Use pytest fixtures such as `tmp_path` and scoped environment patches for
isolation. The default check denies Python socket creation through
pytest-socket. Native libraries, subprocesses and explicit opt-outs are outside
that guarantee. Review those boundaries and use authorized separate runs for
external tests. Empty and all-skipped execution fail. Coverage uses native
`branch` and `fail_under` settings.

## Component metrics and maintainability

Use [ENG-QUAL-01](../engineering/requirements.md#eng-qual-01) and
[ENG-SEC-01](../engineering/requirements.md#eng-sec-01). Ruff owns lint,
format and selected hard complexity/argument/branch/statement/nesting rules.
`[review]` owns two levels: review triggers and hard limits. Existing
`function_lines` (60) and `module_lines` (400) remain review triggers; separate
`function_hard_lines` (100) and `module_hard_lines` (600) are hard limits.
Trigger metrics also cover cyclomatic complexity (10), cognitive complexity
(10), arguments (5), branches (10), statements (30), and nesting depth (3).
`cognitive_complexity_hard` and `nesting_depth_hard` are optional and have no
mandatory default. The project policy file records effective values; the
Python Kit `docs/policies.md` defines complete semantics.

Line counts are physical lines including comments, docstrings and blank lines.
A function span runs from decorators or `def` through its last body statement;
nested functions count in the parent and separately. Only `[project].source`
production files are measured; configured test roots and kit/cache/build paths
are excluded. Generated code counts unless a scoped human-approved exception
names the exact path or path:symbol target.

The unified check reports `REVIEW metrics:` findings for triggers (exit 0) and
fails hard limits unless an exact `[[exceptions]]` record has rule, target,
owner, human approval, expiry and a `baseline` cap at least as high as the
observed value. Hard-limit applicability follows effective native Ruff
selection, including preview and selector precedence; metric measurement clears
per-file suppressions and inline `noqa` while native lint keeps them. Covered
violations remain visible as `EXCEPTION metrics:`.
Metric rules are `metric.function_lines`, `metric.module_lines`,
`metric.cognitive_complexity`, `architecture.fan_in`, `architecture.fan_out`,
`architecture.dependency_depth`, and native `ruff.C901`, `ruff.PLR0912`,
`ruff.PLR0913`, `ruff.PLR0915`, and `ruff.PLR1702`. Function, cognitive and
native Ruff exceptions use exact `path:symbol` targets; module exceptions use
exact path targets; architecture exceptions use exact component names.
Disposition every applicable trigger in review evidence; a green gate does not
prove cohesion or make mechanical splitting acceptable. Keep a cohesive
function or module intact when a split would only satisfy a threshold. Machine
validation cannot authenticate approval; agents cannot raise thresholds,
disable checks or approve their own exceptions. Use the
[implementation](../skills/python-implement/SKILL.md) and
[review](../skills/python-review/SKILL.md) workflows when changing or reviewing
structure, and [the Python review checklist](review-checklist.md) for semantic,
security and compatibility checks.

## Profiles

Use the [Python profile guidance](profiles.md) for the applicable project policy
profiles. Initialization seeds the project-owned `docs/engineering-guidance.md`
with links for the selected profiles. Apply the
[scientific computing reference](scientific.md) whenever the Scientific profile
applies, including in an adopted project.

## Exceptions

Policy exceptions are `[[exceptions]]` records in `.ai-python/policy.toml`. They require an exact rule and target, a reason, an owner, a human approver, dates, and an approval reference. Expired records fail verification. See [exceptions](exceptions.md).

## Verification limits

Follow [ENG-GUARD-01](../engineering/requirements.md#eng-guard-01),
[ENG-REV-01](../engineering/requirements.md#eng-rev-01) and
[ENG-EVID-01](../engineering/requirements.md#eng-evid-01) through the
[guardrails](guardrails.md), [checklist](review-checklist.md) and
[evidence reference](evidence.md).

The check proves only the recorded revision and measured scope. It cannot authenticate an approver, judge intent, prove scientific correctness, or inspect external advisory freshness in offline mode. Runtime coupling, test quality, docstring meaning, dependency tradeoffs, and design suitability need review.
