# PY-M3A implementation and verification

The merged baseline was `e4adb4ff210b85192270338d0d288dcca64d9a26`.
Its second parent was the accepted PY-M2.5C candidate
`f032229a973aa1ada78fb8cb15464af056ff1ce2`. The technical candidate was
`328c41107f6a332c15fca50d514adba2841ada8a`. The final documentation-only commit records evidence in [PR #3](https://github.com/Semtexcz/ai-python-kit/pull/3) on
`feat/py-m3a-technical-remediation`.

## Findings and acceptance evidence

Short commit IDs identify the implementation in the PR history. The tests below
assert native outcomes and stage-specific diagnostics.

| Acceptance | Finding and revision | Evidence | Result and limit |
| --- | --- | --- | --- |
| M3A-01 · WP1 adoption CI | `1a82769`. PyYAML rejected the delivered proposal at the literal `{% raw %}` marker. | `tests/test_ci_workflow.py` renders the actual proposal and checks triggers, permission, action expression and canonical command. It verifies adoption creates no root workflow. | PASS |
| M3A-02 · WP1 hexagonal CLI | `1a82769`. The module map named `adapters.cli` while the entry point loaded `cli`. | `tests/test_architecture_contracts.py` checks the documented entry, concrete imports, executable output and passing Import Linter contracts. A forbidden domain-to-adapter import still fails. | PASS |
| M3A-03 · WP2 schema | `7739e5e`. All seven fixed-shape sections previously accepted an unknown key. Boolean schema and unhashable quality mutations also exposed type handling gaps. | `tests/test_config_validation.py` mutates the sections and types, then checks the positive case with optional fields omitted and native group and extra names. Existing exception tests still pass. | PASS |
| M3A-04 · WP2 pins | `7739e5e`. Unpinned and wrong-version Ruff declarations previously passed. | The configuration regressions reject unpinned, wrong-version and conditional declarations and a source redirect. Missing and unexpected group members are covered by dependency tests. The canonical gate verifies locked sync and installed distribution versions separately from uv, just and Gitleaks executable versions. | PASS on the exercised Linux interpreter and pinned release toolchain. |
| M3A-05 · WP3 docstrings | `7cc34ac`. Format mismatches previously passed. Ruff D103 overrode custom presence scope and pydoclint skipped a selected private callable. | `tests/test_docstring_formats.py`, `tests/test_adapter_docstrings.py` and rendered gate tests cover four valid formats, native mismatch, selected and excluded declarations, private signatures, PEP 257 skip, and formatting and structured failures. | PASS for presence, format and signature structure. Accuracy and detail require semantic review. |
| M3A-06 · WP4 provisioning | `3c669ba`. Old CI sync installed the reserved group and omitted the selected Jinja2 group and PyYAML extra. | `tests/test_dependency_provisioning.py` runs the local and rendered CI preparation commands, compares installed versions and unchanged lock bytes, and then runs both canonical gates under IPv4 and IPv6 socket denial. A cold cache and the existing stale-lock regression fail configuration. | PASS locally. Hosted consumer CI belongs to PY-M3B. |
| M3A-07 · WP5 adapter | `66288ba`. Schema, native configuration, dependency rules, AST inspection and report parsing shared one file. | 38 adapter tests and 54 targeted render tests ran before and after the split. Twenty CLI invocations preserved stdout, stderr and exit status, including invalid arguments, empty JUnit execution, an advisory and refused adoption. A rendered direct invocation verifies the shipped modules run without bytecode writes. | PASS. Implementation review used the embedded design card, modularity skill and engineering review criteria. |
| M3A-08 · WP6 maintainer CI | `328c411`. PY-F03. The baseline had no repository-level workflow. | The workflow checks out the exact PR head with full history, warms a committed render and runs the required native commands with nonempty, skip-free test evidence. Local cold-cache provisioning passed. | PASS on the published technical candidate. |
| M3A-09 · WP7 regression | Technical candidate `328c411`. The six remediations affect deterministic verification and Python-side composition. | The commands below include baseline init and adopt migration, staged update and rollback, all new negative cases and the affected composition replay. | PASS. |
| M3A-10 · WP7 identity and ownership | Technical candidate `328c411`. The remediation had to preserve the approved export and existing consumer contracts. | Approved snapshot digest, whole Git tree and format, snapshot mutation tests, and before/after ownership comparisons in both composition orders. | PASS. Real pilot ownership review stays with PY-M3B. |

## Adapter design

Before WP5 the entry script had 1,561 lines after the behavior fixes. It served
as both CLI dispatcher and the implementation of several checks that change
for different reasons. The public script now dispatches to the internal CLI.
Repository and schema checks live in `configuration.py`, dependency policy
and uv argument projection in `dependency_rules.py`, native style and AST
presence in `docstrings.py`, and result interpretation in `reports.py`.
Configuration, dependency and docstring checks share the policy loader and
scoped exceptions. Reporting reads native results independently of policy.
The import direction is from the CLI to the checks and then to policy inputs.
The internal package is shipped by Copier and needs no installation. Policy
preflight runs on the standard library. The dependency check continues to
use the pinned packaging parser in the verification environment.

## Local and hosted verification

Linux x86-64, Git 2.53.0, CPython 3.12.13, Copier 9.19.1, uv 0.13.9, just
1.59.0, Gitleaks 8.30.1, Ruff 0.17.6, mypy 2.4.1, pytest 9.2.0, and
skills-ref 0.1.0 at `83021e2be457a9b6679148719c1f6074f0ad975e`.
The original local tracking branch was stale. The baseline was fetched and
verified against remote main before implementation. Baseline setup initially
hit a read-only just runtime directory and exhausted temporary storage.
Completed runs used a writable runtime directory, a recovered warmed cache,
and fresh disposable test roots. The candidate's provisioning was also run
online against a separate, initially empty uv cache.

| Command | Baseline | Technical candidate |
| --- | --- | --- |
| `just check` | PASS. Ruff, mypy and 120 tests. | PASS. Ruff format and lint, mypy and 140 tests. |
| `uv run --locked pytest -m 'e2e and not network'` | PASS. 45 tests. | PASS. 52 tests. |
| `just validate-skills` | PASS. 10 entries. | PASS. 10 entries. |
| `just provision-rendered-tests` | NOT EXECUTED. Recipe introduced by WP6. | PASS. Online provisioning against a new cache. |

The maintainer count grew by 20 from an adoption YAML check, schema and pin
cases, and a literal export case. The rendered count grew by seven from the
hexagonal CLI, docstring consistency and provisioning cases. The deterministic
selectors exclude one live advisory case. Consumer runs report applicability
skips for flat import graphs, PEP 257 signatures, and offline live advisories.
[Hosted run 48822682191](https://github.com/Semtexcz/ai-python-kit/actions/runs/48822682191)
on `328c41107f6a332c15fca50d514adba2841ada8a` passed on Ubuntu 24.04.
It ran all required stages, reported 140 maintainer and 52 E2E tests without
skips, and validated 10 skills. The workflow logs bind the check to the
checkout SHA. The [PR checks](https://github.com/Semtexcz/ai-python-kit/pull/3/checks)
record the same workflow against the report-bearing successor.

## Composition and handoff

The [C01–C07 record](../m2.5/m2.5c-report.md#acceptance-matrix) remains the original
evidence. The candidate replayed the standalone Library + CLI + Scientific
gate (C02), the baseline init/adopt lifecycle and rollback (C03), both
Python-first and Engineering-first staged composition updates (C04), and
snapshot identity, routing and shipped skill checks (C05–C06). The composition
replay used scratch clones at the two recorded M2.5C consumer checkpoints.
Their scratch answers pointed to the same approved source history in the
local candidate checkout. The updates preserved all other tracked paths and
both Engineering Kit trees in each fixture. The canonical gates ran with
outbound IP sockets denied. The standalone replay also denied reads of all five kit source checkouts with Landlock ABI 8 and rebuilt its environment from cache.

The embedded Engineering Kit is the approved format `1` export from
`v0.1.0` source revision `ed89d996634d135ffe1e6943c1ddca9e000601ca`.
Its tree is `97584ea517395e5d5d3e062bd858959ca1445cbb` and its manifest
SHA-256 is `d33a7edc0066ad0a0fe865fbccd059fd46329ccd10e59b16c0da88252dcdba97`.
The remediation preserves schema 1, the public Python skills, existing
profiles and dependency modes, and the managed path boundary.

C07 remains PARTIAL. The Python gate passed again in the existing delivery
fixture after a staged Python overlay update. The receiving-reviewer verdict and authentic human
approval were NOT EXECUTED. Independent A01–A14 assessment, hosted consumer
CI, a pre-existing pilot with real adoption, update and rollback, live
advisory data, supported interpreter and platform scope, and licensing and
release decisions remain for PY-M3B. Independent acceptance requires separate
maintainer authorization.
