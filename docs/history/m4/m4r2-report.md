# PY-M4R2 final targeted remediation

[PR #3](https://github.com/Semtexcz/ai-python-kit/pull/3) continues from
`6e6ae8df52d5ee019fe63bee09994126e0b9a351`. The
[independent M4R / PY-DOC-01 review](https://github.com/Semtexcz/ai-python-kit/pull/3#pullrequestreview-6351108495)
defines the remediation scope. Local verification targets the clean implementation
revision `4888ff1303c12e5ca5bf04566c4a735e484ee64e`.

## Findings and regressions

| Finding | Reproduction on the reviewed implementation | Correction and verification |
| --- | --- | --- |
| M4R-01 · Baseline hardlink | The rendered canonical ratchet reached the architecture stage, reported regressions, and changed the approved baseline bytes when the output was a hardlink. A direct replay with the same pinned Grimp returned exit 1, changed the baseline, and returned exit 0 on retry. The symlink control was already rejected. | `47f1c4b` rejects hardlinks and symlinks before publication. The rendered checks repeat both alias refusals and then repeat the independent ratchet failure, preserving the original baseline bytes. A separate hardlink to unrelated previous evidence verifies that atomic publication replaces the directory entry without changing the prior inode. |
| M4R-02 · Ruff selection and inheritance | Ruff 0.17.6 omitted PLR1702 under `ALL` with explicit preview selection, but the metric stage failed at 5. An exact native selector inherited from a parent config produced `6 > 4`, while the adapter passed it as advisory. | `5e8ab0d` reads enabled codes and numeric limits from pinned Ruff's `check --show-settings`. A single settings capture drives both measurement thresholds and classification. Native lint keeps project suppressions. The rendered exact/prefix controls reuse an inherited limit of 4 and a native per-file suppression. The exact selector fails metrics and the prefix remains advisory. |
| M4R-03 · Package-directory source roots | Rendered Grimp 3.21 evidence for `source = ["src/example"]` contained six components and three edges, including the two nested test nodes and the edge to a test module. The enclosing-directory control had four components and two edges. | `dca6657` shares a package source resolver across config validation and graph construction and fails unresolved scope. Both rendered layouts exclude those test nodes and their edge. Each reports four components, two edges, fan-out and fan-in of 1 for the tested production edge, and 6/16 reflexive reachability. Each accepts a baseline with its own declared source and test roots. Incompatible scopes still fail. A rendered dotted package also resolved from its own source directory. |
| Lifecycle, documentation CI and PR metadata | An empty isolated uv interpreter directory made the old `validate` instruction fail with the exact-Python diagnostic. The remote had no `v0.1.0` tag. The old documentation job omitted candidate checkout and identity verification, and the PR description still described PY-M3A work in progress. | `4888ff1` documents the reviewed-SHA development route, installs the chosen interpreter before validation, and gives exact exception target forms. Both maintainer jobs now use and assert the same candidate SHA. The hosted PR summary records the remediation and CI handoff. |

The focused 53-test replay passed, including original AST container and exception
coverage. The Ruff settings reader is scoped to the pinned output format and
fails if required sections or limits are missing.

## Local verification

Linux x86-64, CPython 3.15.3, uv 0.13.15, just 1.59.0, Copier 9.19.1,
Ruff 0.17.6, mypy 2.4.1, pytest 9.2.0, Complexipy 9.0.0, Grimp 3.21,
Import Linter 2.17, Gitleaks 8.30.1, pre-commit 4.7.0, Node.js 24.24.0,
markdownlint-cli2 0.24.1, and Lychee 0.24.2.

| Command | Observed outcome |
| --- | --- |
| `UV_OFFLINE=1 just check` with JUnit output | Exit 0. Ruff format, Ruff lint and mypy passed. Pytest reported 226 passed and 64 deselected, with zero skips in JUnit. |
| `UV_OFFLINE=1 uv run --locked pytest -m 'e2e and not network'` with JUnit output | Exit 0. 63 passed and 227 deselected, with zero skips in JUnit. |
| `UV_OFFLINE=1 uv run --locked pytest -q tests/test_architecture_metrics.py::test_python_kit_adapter_dogfoods_architecture_metrics tests/test_metrics_gates.py::test_python_kit_adapter_dogfoods_component_metrics` | 2 passed. The pinned dogfood adapters were also run directly to capture the findings below. |
| `pre-commit run --config .ai-docs/pre-commit-config.yaml --all-files` | Both Markdown lint and offline local-link hooks passed. |
| `just validate-skills` and `sha256sum --strict --check MANIFEST.sha256` in the embedded snapshot | Ten skills validated and all 21 snapshot entries matched. The embedded tree ID is `97584ea517395e5d5d3e062bd858959ca1445cbb`. |
| [Initialize](../../how-to/lifecycle.md#initialize), followed by `uv lock --offline`, canonical `provision` and offline `check` | The documented shell block rendered the exact reviewed SHA and installed Python into an empty managed directory. Validation, provisioning and the canonical check passed. The consumer ran three tests at 100% coverage with unchanged tracked seed bytes. The render contained no Docs Kit files or answers. |
| `git diff --check 6e6ae8df..HEAD` | Passed. The Copier definitions, installed Docs Kit lineage, and approved Engineering Kit snapshot match the reviewed base. |

### Dogfood dispositions

Grimp reported 14 components, 28 edges, no cycles, one isolated component, maximum
fan-in 10, maximum fan-out 9, depth 5 and 55/196 reflexive reachability. Policy
remains the input hub and CLI remains the dispatch hub. The source resolver
removes duplicate lookup logic without adding an import edge.

The metrics gate passed with 58 advisory findings and zero hard violations.
The [earlier dispositions](m4-acceptance.md#pilot-dogfood-and-semantic-review)
apply to unchanged adapter responsibilities. Remeasured changed code is grouped
below for focused review.

| Changed scope | Disposition |
| --- | --- |
| Architecture evidence | `architecture.py` is 406 lines. Its comparison and diagnostic logic stays with the evidence contract. `architecture_report` triggered cognitive complexity 18 and nesting depths 4 and 5 around alias handling, where filesystem errors and the same-file refusal need distinct outcomes. Publication has its own function and keeps the prior inode intact. |
| Package resolution and graph scope | `package_source_path` triggered cognitive complexity 17 for resolving parent and package-directory layouts, de-duplicating aliases and rejecting ambiguity. `_internal_graph` triggered 18 for filtering both endpoints before aggregating. Configuration is 523 lines and `_validate_project` triggered 11. One resolver now supplies both validation and graph lookup. |
| Ruff and CLI | `ruff_hard_limits` triggered cognitive complexity 15 while extracting the five bounded native settings and applying the optional nesting cap. `_ruff_observations` remains the native diagnostic-to-symbol mapper (cognitive 26, 34 statements). The parser and dispatch triggers stay with their existing CLI boundary. |

Live vulnerability lookups and external link retrieval were outside the
deterministic run. Hosted CI verification belongs to the independent reviewer,
who must inspect the exact candidate's documentation job and Python matrix
jobs for 3.11.18, 3.12.16, 3.13.18, 3.14.11 and 3.15.3. Hosted consumer evidence,
pilot exception decisions, C07 receiving artifacts, and the original-material
license grant remain open for acceptance.
