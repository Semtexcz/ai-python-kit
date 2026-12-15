# PY-M4R targeted release remediation

Branch `feat/py-m3a-technical-remediation` on [PR #3](https://github.com/Semtexcz/ai-python-kit/pull/3), continuing from `4679f38bfec0a46693270bb7ea1209d59ce95442`. Each finding was reproduced before correction with a scratch project using the pinned adapter and tools, then covered by focused regressions. The four implementation commits are:

- `032303b1406c6c1736b69273562efd1ef27b05de` · M4-01
- `f96752b0971452f6a47a46963a68817c3795f726` · M4-02
- `01c15249ed1d63c7f2beeab757f77f9276fb419a` · M4-03
- `52b336b7f3085a1aab2e3fd2de486c17438b5309` · M4-04

Local deterministic verification ran on implementation candidate `52b336b7f3085a1aab2e3fd2de486c17438b5309`; the report-only successor records this evidence. No issue was closed, PR merged, release published, or self-approval recorded. Native Import Linter contracts, project file ownership, the approved Engineering Kit snapshot and existing lint invocations are unchanged.

## Finding-to-evidence

| Finding | Reproduction before correction | Correction and regression evidence | Result |
| --- | --- | --- | --- |
| M4-01 · Architecture ratchet rewrites its own baseline | Policy validation accepted `.ai-python/evidence/architecture.json` as baseline (`validate` exit 0). A new internal edge made the run exit 1 with four regressions, replaced the baseline bytes, and the identical retry passed exit 0. | `architecture.py` and `configuration.py` reject baselines under generated `.ai-python/evidence` before loading, and refuse an output path that resolves to the configured baseline before any write. `test_config_validation.py` covers evidence-path rejection; `test_architecture_metrics.py` covers output-alias refusal, unchanged baseline bytes, and a repeated unified check rejecting the same regression. | PASS |
| M4-02 · Ruff metric measurement disagrees with effective native policy | A five-level function with `nesting_depth_hard = 4` failed without suppression (exit 1), but a native per-file `PLR1702` ignore made the metric check exit 0 without a ledger entry. With native `select = ["ALL"]` and `preview = false`, native Ruff emitted no `PLR1702` while the metric check failed a six-level function at `threshold=5`. | `metric_policy.py` derives hard-rule applicability from effective Ruff selection, selector precedence and preview mode, and clears native per-file suppressions in measurement while retaining the native lint invocation. `test_metrics_gates.py` covers per-file suppression requiring an exact capped exception, preview-disabled review-only behavior, and a preview-enabled hard-limit positive control. | PASS |
| M4-03 · Function hard-limit coverage and exception contract | A 103-line function failed at module level (exit 1), but the same function under `except` or module-level `match case` passed without a function finding. A path-only `metric.function_lines` exception was rejected while `path:symbol` passed; validation accepted the path-only form. | `metrics.py` traverses every AST child container, including `ExceptHandler` and `match_case`. `policy.py` validates exact `path:symbol` targets for function, cognitive and native Ruff metric exceptions and exact path targets for module lines. `test_metrics_gates.py` covers module/except/match locations, the hard-cap boundary, path-only/wrong-symbol rejection, exact symbol acceptance, baseline cap and module-path positive control; `test_config_validation.py` covers target-form mutations. | PASS |
| M4-04 · Architecture graph reports an exclusion it does not apply | A test root `src/example/test_area` was listed in configured exclusions, yet Grimp components included `example.test_area` and `example.test_area.test_unit` and the production core-to-test edge. A baseline with changed source and test scope was accepted as compatible. | `architecture_graph.py` resolves configured test roots and filters matching modules and their edges before aggregation. `architecture.py` compares declared source and configured test roots in baseline scope compatibility. `test_architecture_metrics.py` covers a test root under the package with a production positive control, missing exclusions, changed source scope and changed test scope. | PASS |

## Local verification

Environment: Linux x86-64, CPython 3.15.3, uv 0.13.15, Ruff 0.17.6, mypy 2.4.1, pytest 9.2.0, Complexipy 9.0.0, Grimp 3.21, just 1.59.0 and skills-ref 0.1.0.

| Command or check | Observed outcome |
| --- | --- |
| `UV_OFFLINE=1 just check` | Exit 0. Ruff format and lint passed, mypy passed on 15 source files, **220 passed**, 58 deselected. |
| `UV_OFFLINE=1 uv run --locked pytest -m 'e2e and not network' -q` | Exit 0. **57 passed**, 221 deselected. Includes rendered unified-check and prior M4-01 baseline-repeat coverage. |
| `UV_OFFLINE=1 uv run --locked pytest tests/test_architecture_metrics.py::test_python_kit_adapter_dogfoods_architecture_metrics tests/test_metrics_gates.py::test_python_kit_adapter_dogfoods_component_metrics -q` | Exit 0. **2 passed**. Affected architecture and component-metric dogfood checks remain green. |
| `just validate-skills` | Exit 0. All ten shipped skills validated. |
| `git diff --check 4679f38..HEAD` | Exit 0. |

Live network advisory tests were deselected by the deterministic selectors and were not rerun. Hosted CI was not awaited; its run reference is reported at handoff. Findings M4-01–M4-04 are remediated; remaining acceptance evidence and maintainer decisions recorded in [m4-acceptance.md](m4-acceptance.md) remain outside this remediation.
