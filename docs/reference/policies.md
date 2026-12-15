# Engineering policies

This reference defines the project policy values and the checks and review associated with them. Presets and file ownership are specified in the [MVP architecture](../architecture/mvp.md).

The [shared engineering requirements](../../template/.ai-python/kit/engineering/requirements.md)
define general engineering obligations. The
[consumer policy map](../../template/.ai-python/kit/references/engineering-policy.md)
connects them to Python settings.

## Policy schema

Schema 1 rejects unknown root keys and unknown keys in `project`,
`architecture`, `dependencies`, `typing`, `docstrings`, `testing`, and
`review`. Diagnostics name the section and invalid key or type. Optional
review thresholds, a typing scope reference outside custom scope, and docstring
categories outside custom scope may be omitted; omitted review thresholds use
the documented compatibility defaults. Dependency group and extra names belong
to the native project manifest. Exception records keep their specified fields,
exact approval scope, and the optional metric `baseline` cap described below.

## Architecture and component contracts

Set `[architecture].style` to `modular`, `layered`, `hexagonal`, or `custom`. Describe the chosen boundaries and rationale in a project-owned file named by `[architecture].reference`. Configure root package and contracts in `.ai-python/config/importlinter.ini`. Set `[architecture].graph` to `contracts` or `flat`. A modular package with no intended internal boundary and at most one immediate importable production child (excluding `__init__.py`) can use `flat` with a reason recorded in the reference. Other layouts require contracts. Use `layers`, `forbidden`, `independence`, `protected`, and `acyclic_siblings` as appropriate. Enforce at least one meaningful contract in contract mode. Use `acyclic_siblings` for applicable package containers and preserve explicit direction in existing projects by mapping their actual modules. Include negative transitive cases where the selected contract promises indirect detection. [Import Linter contract reference](https://import-linter.readthedocs.io/en/stable/).

| Style | Passing example | Failing example |
| --- | --- | --- |
| Modular | `reports` imports the public `measurement` API. Its independent sibling remains independent. | `measurement` imports `reports` and closes a sibling cycle. |
| Layered | `presentation → application → domain`. Layers match the actual package layout. | `domain → presentation` or a re-export that creates the same forbidden edge. |
| Hexagonal | `adapters.sql → ports`. The composition root wires adapters into application code. | A domain function imports `adapters.sql` directly or through an internal helper. |
| Custom | A documented forbidden contract lets `factory` construct `drivers` while keeping `models` independent of them. | `models → drivers` crosses the project's explicit boundary. |

Use [ENG-ARCH-01](../../template/.ai-python/kit/engineering/requirements.md#eng-arch-01)
and [ENG-DES-01](../../template/.ai-python/kit/engineering/requirements.md#eng-des-01)
for architecture and design review. Inspect runtime imports, callbacks and
configuration coupling alongside the static graph.

For [ENG-CON-01](../../template/.ai-python/kit/engineering/requirements.md#eng-con-01),
use Python types, explicit validation, docstrings and tests to express
applicable preconditions, postconditions and invariants. A converter accepting
positive finite absolute temperatures can document its unit, reject invalid
values with an explicit error and test an independently known conversion.
Use direct component code and tests for runtime validation.

### Architecture fitness metrics

The unified architecture-metrics stage reuses the pinned Grimp 3.21 import graph already required transitively by Import Linter 2.17. It reports advisory graph diagnostics; Import Linter contracts remain the authoritative architecture gates and are neither weakened nor duplicated. A policy may optionally set `[architecture.metrics].granularity` to `module` (default) or `package`, `baseline` to a project-owned comparison report outside generated `.ai-python/evidence` paths, and `ratchet = true` to enforce an approved baseline. Without an explicit ratchet, graph findings and baseline deltas never fail the stage.

The graph covers Python modules under `[project].package` in `[project].source`. Component names use full module names at `module` granularity and the first logical package below the configured package at `package` granularity (the root package module remains its own component). Edges are distinct internal `importer -> imported` direct static imports; self and external edges are excluded. Package `__init__` modules and isolated nodes remain nodes. TYPE_CHECKING-guarded imports are included, matching Import Linter's default, and re-exports are recorded as static module imports without expanding symbols. Dynamic imports, external packages, callbacks, configuration and data coupling are not captured and require semantic review. Configured test roots, including roots inside the package, are filtered from Grimp modules and edges before aggregation; kit/cache/build paths and VCS metadata are outside the package graph.

Definitions are fixed and recorded in the versioned JSON evidence (`format_version = 1`): fan-in counts distinct internal importers, fan-out counts distinct internal imports, instability is `fan_out / (fan_in + fan_out)` and is undefined for isolated nodes, cyclic SCCs list all mutually reachable members with internal dependency edges, reflexive propagation cost is `sum(reachable pairs including self) / node_count^2`, and dependency depth is the longest outgoing path length in the SCC condensation DAG. Summary maxima and p95 use nearest-rank p95 over defined component values, with undefined counts recorded explicitly; top offenders and per-component drill-down are included. Evidence also binds revision/worktree identity, policy settings, Python/Grimp versions, scope, exclusions and unknowns. The `check` stage writes `.ai-python/evidence/architecture.json` and prints concise `ARCHITECTURE metrics:` lines; `architecture-metrics --component NAME` prints a component drill-down.

A configured baseline is compared only when format version, graph scope including declared source and configured test roots, granularity, edge direction and Grimp version match; incompatible or missing baselines fail instead of silently passing. Deltas list new and removed components, per-metric regressions for fan-in, fan-out and dependency depth, new debt versus unchanged legacy debt, and propagation-cost change. Optional ratchet mode fails new or worsened component metrics unless an exact `[[exceptions]]` record with rule `architecture.fan_in`, `architecture.fan_out` or `architecture.dependency_depth`, exact component target and human-approved `baseline` cap covers the observed value; higher values still fail. The baseline file records reviewed scope and tool identity, not human approval; the exception ledger authenticates waivers. No composite score or automatic refactor prescription is produced, and graph metrics do not replace semantic cohesion review. Git-history change frequency, churn and complexity-weighted hotspots remain an opt-in follow-up; they are not part of the mandatory offline gate.

## Dependencies

Set independent `[dependencies].runtime` and `.development` modes along with booleans `approve_runtime_additions` and `approve_development_additions`. Defaults are true for runtime and false for development. All dependency and lock diffs still receive ordinary review.

| Mode | Decision rule |
| --- | --- |
| `reuse-first` | Prefer mature maintained libraries when reuse improves quality or lowers maintenance cost. |
| `balanced` | Decide case by case. Document material tradeoffs. |
| `minimal` | Start with existing functions and the standard library. Require a concrete benefit for a third-party dependency. |
| `stdlib-only` | Reject direct declarations in the scope except exact approved package-name exceptions. All transitive dependencies introduced by exceptions need review. |

Runtime scope includes required and optional published dependencies, regardless of platform markers or current extra selection. Development scope covers all project-owned dependency groups, including unused groups, legacy `tool.uv.dev-dependencies` where present, and group inclusion targets. Build requirements have a distinct scope and receive review. The reserved `ai-python-kit` group contains the exact [release tool set](toolchain.md#pins).
Each entry is an unconditional `name==version` pin. Missing tools, duplicate
names, extra packages, ranges, markers, and direct references fail validation.
Project uv sources and overrides must preserve the reserved declarations. Project groups may not include the reserved group or its inverse. If project rules prohibit even isolated verification tooling, the full v0.1.0 gate set cannot be adopted. Report the incompatible requirement before promotion.

Check declarations using the [packaging requirement parser](https://packaging.pypa.io/en/stable/requirements.html) and normalized distribution names. Check supported static metadata, all direct declarations, named group references, and the reserved group inventory. Reject dynamic dependency metadata and invalid/unresolved group includes. Evaluate runtime uses with deptry on production paths (missing, unused, transitive and dev-only diagnostics). Do not count the kit and tests as runtime usage. Set deptry package/module mappings and individual native exceptions when review identifies false positives. Extras can need explicit usage evidence under the declared verification environment. Dynamic imports, plugins, dependencies used via subprocess, and tool-only development dependencies require review. [deptry diagnostics](https://deptry.com/rules-violations/).

Use [ENG-DEP-01](../../template/.ai-python/kit/engineering/requirements.md#eng-dep-01)
to evaluate reuse, transitive risk and maintenance tradeoffs. Check the
Python standard library against the required capability. Document changed
lock entries and capability conflicts, and route policy conflicts to the
maintainer for a scoped decision.

## Typing

The authoritative mypy config selects checked modules and strictness. Set `no_implicit_optional`, `warn_unused_ignores`, and `warn_redundant_casts` at all levels. Check bodies of untyped definitions. Standard uses `disallow_untyped_defs` on production modules. Strict uses mypy's pinned strict preset plus `disallow_any_explicit`. Projects may select explicit options such as `disallow_untyped_defs`, `disallow_incomplete_defs`, `disallow_any_generics`, `disallow_any_expr`, or module overrides. Use `[typing].annotation_scope` for API intent (`public`, `production`, `custom`) and a project-owned `scope_reference` when custom. Native module enforcement and semantic review cover public-only or per-object distinctions where mypy's options enforce a broader or narrower scope. In validation report the actual checked scope and verify that production paths are covered or have an approved deviation. Ruff's `PGH003` requires specific ignore codes. Review `Any`, a cast, or a type ignore for a demonstrated boundary and narrow it with real types or validation where possible. [mypy options](https://mypy.readthedocs.io/en/stable/config_file.html). [Python typing specification](https://typing.python.org/).

## Docstrings

Set `[docstrings].format` to `google`, `numpy`, `sphinx`, or `pep257`. PEP 257 defines conventions for summary and layout and can be used without a structured field syntax. Google, NumPy, and Sphinx select structured syntax. Set `scope` to `public`, `all`, or `custom`. Set `public_detail` and `private_detail` independently to `summary`, `standard`, or `detailed`. Set `language` to the project language, default `en`.

- Public covers public production modules, classes, functions, methods, and properties. A literal top-level `__all__` identifies public module declarations when present. Otherwise use non-underscore names and public enclosing objects. Report dynamic or ambiguous exports for review.
- All covers public and private production declarations, including explicit special methods. Test files are opt-in. Custom uses a nonempty `categories` array from `modules`, `classes`, `functions`, `methods`, `properties`, and `tests`. Selected categories include both public and private declarations. The `tests` category covers test modules, test classes and test functions/methods in configured test roots. Test fixtures follow ordinary semantic review.
- The presence gate inspects module-level definitions and class bodies with a narrow Python AST adapter, including async variants. Recognize literal property decorators `property`, `cached_property`, and accessor decorators, count an accessor as documented through its property's getter, and normalize overloads to their concrete definition when present. Nested helper functions, generated declarations, dynamically attached methods, and inherited docs need review where relevant. Require a nonempty docstring for matching objects and reject empty or omitted scope. Ruff checks common formatting rules such as D205, D209, D210, and D300, with additional convention-compatible rules owned by native config. The canonical Ruff invocation excludes D1 presence rules and D417 parameter
documentation. The AST check applies the selected presence scope, including for
consumers retaining an older project-owned Ruff seed. pydoclint checks
structured signatures. Existing D1 suppressions such as `# noqa: D100` become
redundant and are reported as Ruff RUF100 unused directives when RUF100 is
enabled; migrate them by removing the redundant directive or approving a
narrowly scoped native exception without re-enabling D1 or disabling RUF100.
See the [Ruff D1 migration procedure](../how-to/lifecycle.md#migrate-ruff-d1-suppressions).
- Run pydoclint as a required Flake8 plugin on regular Python files in the configured source roots and test roots when `tests` is selected, including in-progress source. Select only docstring diagnostics. Seed `DOC001`, `DOC002`, `DOC101`–`DOC104`, `DOC201`, `DOC202`, and `DOC402` in `.ai-python/config/flake8.ini`. Use the matching native pydoclint style
and set Ruff's convention to `google`, `numpy`, or `pep257` for the
corresponding format. Sphinx uses Ruff's `pep257` conventions and pydoclint's
`sphinx` style. Keep short-summary handling enabled. When all or custom scope
selects private callables and private detail is standard or detailed, set
`skip-checking-private-functions = False` in Flake8. Omit diagnostics that mandate annotations or duplicated type hints so this gate composes with any typing level. For PEP 257-only projects, report the structured signature check as skipped by policy and review prose against the signature. The detail distinctions, natural language, completeness, inferred/generated declarations, and factual accuracy are semantic. [Diagnostic reference](https://jsh9.github.io/pydoclint/violation_codes.html).
- Summary states purpose or observable behavior. Standard adds applicable parameters, returns, exceptions and relevant side effects. Detailed also covers applicable pre/postconditions, invariants, units, assumptions, limitations, and examples. Use only applicable material. Update the docstring in the same change as the behavior or signature. For example, a documented argument `distance_m` in a signature accepting `distance_km` fails consistency for supported structured formats. A structurally valid docstring that states the wrong units fails review.

Sources include [PEP 257](https://peps.python.org/pep-0257/), [Google style](https://google.github.io/styleguide/pyguide.html#38-comments-and-docstrings), [NumPy conventions](https://numpydoc.readthedocs.io/en/latest/format.html), [Sphinx fields](https://www.sphinx-doc.org/en/master/usage/domains/python.html#info-field-lists), and [pydoclint options](https://jsh9.github.io/pydoclint/config_options.html).

## Testing

The pytest config declares markers, enables strict marker checking and strict expected failure, and uses importlib import mode for new projects. The command passes test roots from `[project].tests`. Configure `[testing].categories` as a nonempty list drawn from `unit`, `integration`, `regression`, `property`, and `end_to_end`. Defaults include unit and regression. Unmarked tests count as unit. Build the native pytest `-m` expression as the union of selected category marks. When unit is selected, also include tests without any category mark. Qualify tests that depend on live infrastructure, specialized stochastic methods, or performance with the distinct `external`, `stochastic`, or `performance` marker. Subtract these three marks from the resulting selector. Document explicit commands and environment for separate runs. Verify that a default suite executes at least one test. Empty selection fails.

The default command explicitly loads pytest-socket, denies Python socket creation, and enables no network allowlists. The plugin establishes test-process isolation for Python sockets. Native libraries, subprocesses, and plugin opt-outs are outside that guarantee. Review test markers, fixtures and environment for socket exceptions. Run specialized external tests with explicit authorization and separate evidence. Apply [ENG-TEST-01](../../template/.ai-python/kit/engineering/requirements.md#eng-test-01)
using pytest temporary directories, scoped environment patches, clock fixtures
and disposable database resources or transactions. Never use reruns to conceal
a flake.

Use coverage.py native config in `.ai-python/config/coverage.ini` for line/branch mode, source/include/exclude, and the effective `fail_under`. Clear old measurements and report after each successful deterministic run. Review meaningful uncovered branches and threshold changes. Record seeds, dependencies and environment for optional property-based tools such as Hypothesis. [pytest documentation](https://docs.pytest.org/). [pytest-socket](https://github.com/miketheman/pytest-socket). [coverage.py configuration](https://coverage.readthedocs.io/en/latest/config.html).

## Component metrics and maintainability

Use Ruff native config for lint/format, dead local code indicators (`F401`, `F841`), and the hard maintainability rules the project selects: cyclomatic complexity (`C901`), branches (`PLR0912`), arguments (`PLR0913`), statements (`PLR0915`), and nested blocks (`PLR1702`, preview). Ruff owns those hard thresholds and their exact rule codes. Generated projects seed `C901` and, outside minimal quality, `PLR0913`; existing native configuration and stricter gates remain authoritative.

The unified check adds a deterministic `metrics` stage after lint. It measures production Python files only, reports location-aware review triggers without failing, and fails hard-limit violations unless an exact approved exception covers them. It uses pinned native tools for measurement and the policy adapter only for the missing counting, matching and exit behavior:

| Metric | Trigger key (default) | Hard owner and default | Measurement |
| --- | --- | --- | --- |
| Function physical lines | `function_lines` (60) | `function_hard_lines` (100) | Adapter AST span |
| Module physical lines | `module_lines` (400) | `module_hard_lines` (600) | Physical file lines |
| Cyclomatic complexity | `cyclomatic_complexity` (10) | Ruff `C901` `max-complexity` (preset 15/12/10) | Ruff `C901` |
| Arguments | `arguments` (5) | Ruff `PLR0913` `max-args` (preset 7/5) | Ruff `PLR0913` |
| Branches | `branches` (10) | Ruff `PLR0912` `max-branches` when selected | Ruff `PLR0912` |
| Statements | `statements` (30) | Ruff `PLR0915` `max-statements` when selected | Ruff `PLR0915` |
| Cognitive complexity | `cognitive_complexity` (10) | Optional `cognitive_complexity_hard` (unset; no mandatory default) | Complexipy 9.0.0 |
| Nesting depth | `nesting_depth` (3) | Ruff `PLR1702` `max-nested-blocks` when effectively selected including preview, or optional `nesting_depth_hard` | Ruff `PLR1702` preview |

Line counts are physical lines: comments, docstrings and blank lines count. A module counts every physical line. A function spans its decorators or `def` line through the last body statement line; nested functions count inside the enclosing span and are also measured separately. Production scope comes from `[project].source`; configured test roots are subtracted and `.ai-python`, virtual environments, dependency/build caches and VCS metadata are excluded. Test files, fixtures and generated code have no implicit magic exclusion: generated modules count as production unless a scoped exception names the exact path or path:symbol target. Duplication detection was evaluated as advisory only and has no mandatory gate; coverage.py remains test-assurance evidence, not an architecture score. No single composite quality score is produced.

Thresholds are maxima: a finding appears only when the observed value exceeds the configured threshold. Trigger findings print `REVIEW metrics: ...` with file, line, symbol when applicable, observed value, configured threshold, exact target and rule, and normally exit zero. Hard-limit violations print an error and fail the `metrics` stage unless an exact exception matches `rule` and `target` and its approved `baseline` is at least the observed value; an exception-covered violation stays visible as `EXCEPTION metrics: ...`. A missing, expired, mismatched or out-of-scope exception never suppresses a finding, and worsening beyond the approved baseline fails. Hard-limit applicability follows the effective native Ruff selection, including preview and selector precedence. Metric measurement clears native per-file suppressions and inline `noqa` so applicable selected rules reach exact exception matching; the native lint invocation keeps project suppressions.

Metric exception rules are `metric.function_lines` (target path:symbol), `metric.module_lines` (target path), `metric.cognitive_complexity` (target path:symbol), architecture ratchet rules `architecture.fan_in`, `architecture.fan_out`, and `architecture.dependency_depth` (target component), and native codes `ruff.C901`, `ruff.PLR0912`, `ruff.PLR0913`, `ruff.PLR0915`, and `ruff.PLR1702` (target path:symbol). Metric exception records require the positive integer `baseline`; non-metric rules must not use it. The machine validates shape, target form, exact matching, dates and the baseline cap. Human authorization is still required in `approved_by` and `approval_ref`; an agent cannot raise thresholds, disable the stage, add a blanket exclusion or approve its own exception. Existing projects adopt the approved defaults without rewriting old policy files; a configured line trigger above the default hard value keeps its trigger and uses the trigger as the effective compatibility cap until the owner records explicit hard limits. Explicit hard limits must be at least their trigger. Review [ENG-QUAL-01](../../template/.ai-python/kit/engineering/requirements.md#eng-qual-01) and the [review checklist](../../template/.ai-python/kit/references/review-checklist.md); line counts and complexity are signals, not proof of cohesion or correctness. Implementation, refactoring and review workflows route bounded tasks to the policy thresholds, shared requirements and explicit `REVIEW metrics:` dispositions; see the [workflow skills](skills.md). Avoid mechanical splitting to satisfy a number. [Ruff rule index](https://docs.astral.sh/ruff/rules/).

Select Ruff security rules `S102`, `S105`–`S107`, and `S307` as initial controls for risky constructs and hardcoded credentials. Use Gitleaks and the online dependency check specified in [Verification](verification.md). Review configuration and secret boundaries, justified constants, explicit errors
and the public interface under
[ENG-SEC-01](../../template/.ai-python/kit/engineering/requirements.md#eng-sec-01).
Scope assurance to the actual checks, review and advisory data freshness.

## Scientific computing

Keep the [scientific computing reference](../../template/.ai-python/kit/references/scientific.md)
applicable to the Scientific profile, including adoption. NumPy-style docstrings
are the profile recommendation. The project selects the effective docstring
format and approves numerical libraries through Python dependency policy.
