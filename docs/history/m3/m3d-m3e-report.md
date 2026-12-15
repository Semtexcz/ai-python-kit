# PY-M3D/E implementation and verification

Verdict: **READY FOR INDEPENDENT REVIEW**

Scope: issues [#5](https://github.com/Semtexcz/ai-python-kit/issues/5) and
[#6](https://github.com/Semtexcz/ai-python-kit/issues/6) on
[PR #3](https://github.com/Semtexcz/ai-python-kit/pull/3) from `4a80bd63`.
Branch `feat/py-m3a-technical-remediation` contains separate implementation
commits `6533360` (#5) and `bfb8eee` (#6). No sibling repository change,
issue closure, merge, release, or v0.1.0 action was performed. The approved
Engineering Kit snapshot remains tree
`97584ea517395e5d5d3e062bd858959ca1445cbb`, manifest SHA-256
`d33a7edc0066ad0a0fe865fbccd059fd46329ccd10e59b16c0da88252dcdba97`.

## Maintainer decisions and design

On 2026-12-15 the maintainer approved the evaluated defaults and tool choice in
the implementation session: existing `function_lines = 60` and
`module_lines = 400` remain review triggers; new hard defaults are
`function_hard_lines = 100` and `module_hard_lines = 600`; review triggers are
cyclomatic `10`, cognitive `10`, arguments `5`, branches `10`, statements `30`,
and nesting `3`; `cognitive_complexity_hard` and `nesting_depth_hard` remain
optional with no mandatory default. Ruff native configuration owns hard rules
for `C901`, `PLR0912`, `PLR0913`, `PLR0915` and preview `PLR1702` when selected;
Complexipy 9.0.0 is pinned for cognitive complexity. Non-failing review triggers
require explicit review disposition; hard metric violations require an exact
human-approved exception with a positive integer `baseline` cap, so new targets
and worsening beyond the approved value fail.

The `metrics` stage in the existing unified recipe measures production files
only with native tools plus the stdlib adapter. It emits location-aware
`REVIEW metrics:` and `EXCEPTION metrics:` lines and fails uncovered hard
limits. Physical lines include comments, docstrings and blank lines; function
spans include decorators and nested spans, and nested functions are measured
separately. Configured test roots and environment/cache/build paths are
excluded; generated code has no implicit exclusion. Duplication detection was
evaluated as advisory only and no mandatory gate or composite score was added;
coverage.py remains test evidence. The adapter split Python compatibility and
adoption preflight plus metric policy/report concerns into cohesive modules so
the new controls dogfood on the kit implementation itself.

Workflow integration uses the existing shared requirements and Python skills
rather than a second language-neutral policy. `python-implement`,
`python-review`, `python-architecture`, `python-audit` and `python-verify`
route bounded changes and remediation to `[review]` thresholds, alternatives,
cohesion/proportionality checks, explicit trigger dispositions and human
exception approval. Root/adoption routing and review evidence make the same
requirements reachable without a long custom prompt or skill activation.
`docs/policies.md`, `docs/verification.md`, `docs/lifecycle.md`,
`docs/toolchain.md`, `docs/skills.md` and the shipped Python references carry
the effective contract.

## Evidence

Environment: Linux x86-64, Git 2.53.0, CPython 3.15.3, uv 0.13.15, Copier
9.19.1, just 1.59.0, Gitleaks 8.30.1, skills-ref 0.1.0, Ruff 0.17.6, Complexipy
9.0.0, mypy 2.4.1, pytest 9.2.0, coverage 7.17.5, Flake8 7.5.0, pydoclint
0.12.0, Import Linter 2.17, deptry 0.25.1, packaging 26.4 and pip-audit 2.10.1.

| Check or scenario | Result |
| --- | --- |
| `just check` on `bfb8eee` | PASS. Ruff format/lint and mypy passed; **190 passed**, 57 deselected. |
| `uv run --locked pytest -m 'e2e and not network'` on `bfb8eee` | PASS. **56 passed**, 191 deselected. Includes rendered clean consumer, synthetic 1,687-line failure, boundary fixtures, adoption, and old-consumer update/rollback migration. |
| `just validate-skills` | PASS. 10 shipped skills validated. |
| `just provision-rendered-tests` | PASS with package-index access; warmed current rendered lock and historical 3.12 fixture, including Complexipy 9.0.0. |
| Metric boundary coverage | Real pinned Ruff and Complexipy fixtures cover below/at/above boundaries for function/module lines, cyclomatic, cognitive, arguments, branches, statements and nesting; guard-clause versus nested semantics; malformed policy, hard-below-trigger, missing/malformed/expired/out-of-scope exceptions and baseline worsening. |
| Lifecycle compatibility | Existing baseline consumer update/rollback test now performs the documented owner-reviewed Complexipy pin/lock migration and coordinated pin removal on rollback; all existing init/adopt/update/rollback assertions pass. |
| Synthetic review controls | 1,687-line module fails `metric=module_lines observed=1687 threshold=600`; cohesive 486-line component passes with `REVIEW metrics` and no exception required; mechanically split 250+250-line tightly coupled modules pass deterministic line checks but are documented as a semantic design finding. |
| Dogfood on kit adapter | The adapter implementation passes hard limits (`exit 0`, no hard errors). Its 32 non-failing review triggers are retained as existing cohesive-helper debt without exceptions; they are listed below for review. |
| Engineering snapshot identity | PASS. `test_engineering_snapshot.py` and `test_provenance.py` confirm approved manifest, snapshot bytes, routes and vendored hashes. |

### Hosted maintainer CI matrix

[Hosted run 49498245163](https://github.com/Semtexcz/ai-python-kit/actions/runs/49498245163)
passed on checked-out revision `bfb8eeeda971342d3d547c2792387b6619076d14`
for all five matrix jobs:

- [3.11.18](https://github.com/Semtexcz/ai-python-kit/actions/runs/49498245163/job/152381751485)
- [3.12.16](https://github.com/Semtexcz/ai-python-kit/actions/runs/49498245163/job/152381751266)
- [3.13.18](https://github.com/Semtexcz/ai-python-kit/actions/runs/49498245163/job/152381751519)
- [3.14.11](https://github.com/Semtexcz/ai-python-kit/actions/runs/49498245163/job/152381751627)
- [3.15.3](https://github.com/Semtexcz/ai-python-kit/actions/runs/49498245163/job/152381751560)

Each job passed the maintainer gate, deterministic rendered regressions,
rendered consumer check on its exact matrix interpreter with Complexipy 9.0.0,
ten skill validations, and the no-skip JUnit assertion: **190 maintainer tests**
and **56 rendered tests** executed per job.

## Dogfood review-trigger dispositions

All items are non-failing review triggers below configured hard limits; no
exception or threshold change is proposed. They remain visible as a follow-up
review queue rather than being cleared by mechanical splitting.

- `cli.py:_paths` (cognitive 25, cyclomatic 11, branches 11), `cli.py:main`
  (cognitive 12, nesting 4): cohesive policy-path projection and CLI boundary
  dispatch; retained for this release, candidate for extraction if next change
  adds responsibility.
- `compatibility.py:_declared_python_minimum` (cognitive 11): small selector
  parser close to the trigger; retained.
- `configuration.py` (module 496; `_known_config_conflicts` cognitive 16;
  `_validate_architecture` cognitive 19, cyclomatic 11, branches 11, statements
  34; `_validate_project` cognitive 11; `_validate_policy_header` cognitive 14):
  split adoption and compatibility concerns already reduced the file from 618
  to 496 lines, below hard 600. The remaining validation helpers stay together
  for one policy/repository authority; `_validate_architecture` is a follow-up
  extraction candidate.
- `dependency_rules.py:_collect_development` (cognitive 24, branches 11,
  nesting 4): one cohesive dependency-group parser; retained with follow-up
  extraction candidate if group handling grows.
- `docstrings.py:_check_function_group` and `_check_module` (arguments 6),
  `_check_class` (cognitive 14), `_literal_module_exports` (cognitive 16),
  `python_files` (cognitive 12): focused AST/docstring helpers within native
  argument hard limit 7; retained.
- `metric_policy.py:_rule_selected` (cognitive 16) and `metrics.py`
  (`_collect_function_spans` 13, `_line_observations` 14,
  `_complexipy_observations` 14, `_ruff_observations` cognitive 26/statements
  35): new cohesive metric helpers under module trigger; retained, with
  `_ruff_observations` a follow-up extraction candidate if more report fields
  are added.
- `policy.py:_validate_exception_record` (cognitive 22, cyclomatic 12, branches
  11) and `reports.py:audit_failures` (cognitive 12): single validation/report
  functions with explicit branches; retained.

## Migration, limitations and remaining findings

- Adding Complexipy 9.0.0 to the reserved verification group requires a
  consumer-owned `pyproject.toml` and `uv.lock` update during overlay update;
  rollback to an older overlay requires coordinated pin removal. Existing
  policy schema 1 files are not rewritten: old triggers keep their meaning and
  omitted hard fields use the approved compatibility behavior documented in
  [lifecycle](../../how-to/lifecycle.md#migrate-component-metrics-and-the-complexipy-pin).
- Complexipy counts nested functions within the enclosing cognitive score;
  line metrics count nested functions separately and in the parent span. Ruff
  `PLR1702` is a preview rule pinned at 0.17.6. Duplication reporting remains
  advisory and is not a mandatory gate; branch coverage remains test evidence.
- Machine validation checks policy shape, exact exception targets, dates,
  baselines and visible output; it cannot authenticate `approved_by` or
  `approval_ref`. Maintainer review and repository protection remain required
  for threshold changes and exception authorization.
- Language-neutral metric semantics belong to
  [ai-software-engineering-kit#4](https://github.com/Semtexcz/ai-software-engineering-kit/issues/4).
  The approved snapshot was preserved unchanged; Python Kit routes to the
  existing shared requirements and owns only Python-specific measurement and
  gate behavior.
- Missing disposition, semantic verdicts, exception authenticity and the
  independent scenario review remain human/independent acceptance work. This
  report records implementation evidence and scenario controls only; it does
  not self-approve acceptance. Independent review of #5/#6, hosted private
  consumer CI, pilot acceptance and release authorization remain pending.
