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

## Architecture

Apply [ENG-ARCH-01](../engineering/requirements.md#eng-arch-01) and
[ENG-DES-01](../engineering/requirements.md#eng-des-01).

`[architecture].style` is `modular`, `layered`, `hexagonal`, or `custom`. `[architecture].reference` names the project-owned boundary document. `[architecture].graph` is `contracts` or `flat`.

Use `flat` only when the package has no intended internal boundary and at most one immediate importable production child (excluding `__init__.py`). Record the reason in the reference. Any other layout uses `contracts` with at least one meaningful Import Linter contract. Keep runtime imports and configuration-based coupling consistent with the static graph.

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

## Maintainability and security

Use [ENG-QUAL-01](../engineering/requirements.md#eng-qual-01) and
[ENG-SEC-01](../engineering/requirements.md#eng-sec-01). Ruff owns lint and format
thresholds. `[review].function_lines` and `module_lines` default to 60 and 400
as review triggers. Review the actual risk behind a diagnostic or threshold. Keep a cohesive function intact when a split would only satisfy a threshold.
Use [the Python review checklist](review-checklist.md) for security and
compatibility checks.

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
