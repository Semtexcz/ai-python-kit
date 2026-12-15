# PY-M5 MVP release record

**RELEASE BLOCKED** as of 2026-12-15. The acceptance baseline for
[PR #3](https://github.com/Semtexcz/ai-python-kit/pull/3) is
`1f22685eff16db7b9965a4b766337b3711176ab1` (tree
`7229e3cb9b40fe3b385b4dc1ecde8536f9c8e6f9`). The
[final independent re-review](https://github.com/Semtexcz/ai-python-kit/pull/3#pullrequestreview-6351859449)
closed the targeted technical findings at that SHA. It confirmed the exact checkout
in all six jobs of [maintainer run 49545047441](https://github.com/Semtexcz/ai-python-kit/actions/runs/49545047441).
The follow-up licensing candidate was verified in a local clone at
`7a379c82624c3cbaae06a5840e5060670d76f61d` (tree
`8f22512afba41a0b921f7de2aa66c53710d87162`). The PR head remains at the reviewed
baseline. This record includes results obtained after the local candidate commit.

## A01–A18

Use the [case definitions](../reference/verification.md#acceptance-cases),
[PY-M4 acceptance](m4/m4-acceptance.md#a01a14-acceptance-matrix),
[PY-M4R2 remediation](m4/m4r2-report.md) and the final independent re-review
for the scope of each carried-forward result.

| Case | Result at the reviewed baseline | Evidence |
| --- | --- | --- |
| A01 | Pass | Render, profiles, invalid configuration, native ownership, exact selector. |
| A02 | Pass | Combined profiles, conflict and override, preset stability. |
| A03 | Pass | Standalone wheel and CLI, canonical starter and five hosted matrix renders. |
| A04 | Pass | Format, native lint and types. Component metrics are covered in A15. |
| A05 | Pass | Mandatory presence, structured signatures, missing plugin, PEP 257 applicability and D1 migration. |
| A06 | Pass | Native import contract positives and negatives, flat skip and invalid flat claim. |
| A07 | Pass | Dependency modes, exact scopes, declaration failures and deptry controls. |
| A08 | Pass | Test selection, socket denial, nonempty checks and coverage. |
| A09 | Pass | Stale locks, redacted secrets and provider controls in prior evidence. Fresh PyPI runtime and verification results below. |
| A10 | Partial | Real pilot preflight, adoption and staged update replayed. Authentic baseline or owner fixes and pilot CI activation are pending. |
| A11 | Pass | Managed updates across both lineages, ownership, overlap refusal and real-pilot rollback in scratch. |
| A12 | Partial | Exact selector parity, six hosted maintainer jobs and local consumer success and stage-specific failure. Separate hosted consumer runs are pending. |
| A13 | Pass | Ten skills and approved snapshot verified. The authorized original-material grant and its rendered redistribution checks are recorded below. |
| A14 | Partial | Structural, scope, cap, expiry and stale-identity controls verified. Authentic pilot and C07 approval evidence is pending. |
| A15 | Pass | Metric boundaries and 1,687-line regression, exact exception controls and effective Ruff settings verified in M4 and focused re-review. |
| A16 | Pass | Bounded routes, metric dispositions and cohesion and scientific controls in [PY-M4 semantic review](m4/m4-acceptance.md#pilot-dogfood-and-semantic-review). |
| A17 | Pass | Known-value graph fixtures, ratchet and scope, preserved baselines on repeated refusal, native contracts and dogfood. |
| A18 | Pass | Independent replay of exact-SHA handoff and pending, failed and superseded outcomes. [PY-M4 issue disposition](m4/m4-acceptance.md#b01b03-and-issue-disposition) |

## C01–C07

The [composition contract](../architecture/m2.5-migration-plan.md#composition-acceptance-criteria)
and [PY-M2.5C matrix](m2.5/m2.5c-report.md#acceptance-matrix) define the evidence.

| Case | Result | Evidence carried forward |
| --- | --- | --- |
| C01 | Pass | Standalone Engineering Kit inventory, hashes and offline routing. |
| C02 | Pass | Tagged standalone Python render and adoption, warmed offline cache and deterministic gates. |
| C03 | Pass | Init and adopt ownership, overlap refusal and checkpoint rollback. |
| C04 | Pass | Both composition orders, independent lineages and legacy Dev Kit overlay negative. |
| C05 | Pass | Snapshot identity and conflict controls, including version and native configuration conflicts. |
| C06 | Pass | Skill validation, provenance, discovery and offline routes. |
| C07 | Partial | Python handoff independently received and checked. Separate original OpenSpec receiving packet, original gate artifacts, receiving verdict and authenticated human approval remain outstanding. |

## PY-M5 verification

The selected-group fixture was rendered from the full baseline SHA using Copier
9.19.1 with Python 3.12.16 on Linux x86-64. It uses group `project-tools` and
extra `feature`. The lock SHA-256 is
`dafe98088007e664c2d9102e716dc489c6e147fb287b2c77ebba2d05ede16dd1`.

| Command or evidence | Result |
| --- | --- |
| `uv lock`, canonical `provision` | Pass. Offline provisioning initially lacked the pinned Complexipy wheel. Package-index provisioning recovered. |
| `just --justfile .ai-python/kit/justfile --working-directory . check` with `UV_OFFLINE=1` | Pass at consumer `2418c3ed5aa65f2e1f1bc1a0b1987431ae313754`, three tests and 100% coverage. The offline audit and flat native import contracts recorded applicability skips. |
| Same offline command with one whitespace mutation | Consumer `da89f533acadcf9d8ac0e821059033549039e49f` passed configuration, exited 1 at format, and reported lint onward as not executed. |
| `just --justfile .ai-python/kit/justfile --working-directory . check online` | Pass at `2418c3ed5aa65f2e1f1bc1a0b1987431ae313754` on 2026-12-15 at 14:30 CET. pip-audit 2.10.1 queried the PyPI advisory service. Runtime audited one distribution (PyYAML 6.0.4). Verification audited 55, including PyYAML, Jinja2 3.1.6 and the reserved verification group. Both reports contain zero advisories and zero skipped distributions. The editable project and Windows-only dependency were outside the audited graph. |
| `uv run --locked pytest -m network -q` with a scratch `--basetemp` | Pass. One live smoke test passed, 289 deselected. |
| [Adoption guide](../how-to/lifecycle.md#adopt) render, preflight and diff blocks | Pass against a clean scratch consumer. The absolute proposal path stayed outside the Git worktree and `git status --porcelain` stayed empty. |
| `UV_OFFLINE=1 uv run --locked pytest tests/test_adoption.py tests/test_docs_scope.py -q` with a scratch `--basetemp` | Six passed with zero skips on replay. The first run had five passes and one failure because the sandbox denied Flake8's worker socket. The replay allowed local IPC and kept uv offline. |
| `pre-commit run --config .ai-docs/pre-commit-config.yaml --all-files` | Markdown lint and offline local links passed using the existing hook cache. |
| `sha256sum --strict --check MANIFEST.sha256` in the embedded Engineering Kit | All 21 entries matched. Git tree `97584ea517395e5d5d3e062bd858959ca1445cbb`, manifest SHA-256 `d33a7edc0066ad0a0fe865fbccd059fd46329ccd10e59b16c0da88252dcdba97`. |
| `git diff --check` and comparison with `1f22685` for `template/`, `copier.yml`, dependency metadata and Docs Kit paths | Pass. The comparison found no differences in those paths. |

## Licensed candidate verification

The maintainer authorized MIT for original AI Python Kit materials on
2026-12-15 under `Copyright (c) 2026 AI Python Kit contributors`. The
[root grant](../../LICENSE) matches the [rendered grant](../../template/.ai-python/kit/LICENSE).
The [source notices](../../THIRD_PARTY_NOTICES.md) and
[overlay notices](../../template/.ai-python/kit/THIRD_PARTY_NOTICES.md) identify
the upstream terms. The Docs Kit license matches the upstream blob
`a67ceb5ff3e21e9f5a8a013cea979e8331942504` at the pinned installation revision.

| Command or evidence | Result at the local licensing candidate |
| --- | --- |
| `UV_OFFLINE=1 just check` with JUnit output | Ruff format and lint, mypy and 226 maintainer tests passed, with 64 deselected. |
| `UV_OFFLINE=1 uv run --locked pytest -m 'e2e and not network'` | The first run exhausted `/tmp`. A replay started before temporary space was reclaimed and cached a failed shared fixture. Fresh processes in `/var/tmp` then passed complementary selections of 22 and 41 cases. The disjoint JUnit case identities match all 63 selected cases, with zero skips, errors or failures. |
| `UV_OFFLINE=1 uv run --locked pytest tests/test_adoption.py tests/test_packaging.py tests/test_engineering_snapshot.py -q` | 13 passed. Init wheel notices match the root grant, adoption carries the overlay notices and preserves the existing root license and manifest, and snapshot integrity passes. |
| `git archive HEAD` | Nine original and upstream license and notice files matched the workspace bytes, including the Docs Kit license and the Engineering Kit and Trail of Bits notices. |
| `UV_OFFLINE=1 uv build` on the synthetic consumer | The source archive and wheel built from it contain byte-identical copies of the MIT notice. Wheel metadata includes `License-File`. The consumer owns the license expression for its project. |
| Canonical `provision`, offline `check`, and `check online` | Passing fixture `d6082ceb6a6de8af7ffa8c91fa929417a825d615` passed the offline and live checks with the same lock hash and CPython 3.12.16. Both live PyPI graphs had zero advisories and zero skipped distributions across 1 runtime and 55 verification distributions on 2026-12-15 at 15:03 CET. |
| Canonical offline `check` with the format mutation | Fixture `1c68a8a25dfdeaffdef6ea742723f4f868750e6d` passed config, failed format with exit 1, and reported later stages as unexecuted. |
| `just validate-skills`, documentation hooks and `git diff --check` | Ten skills and both docs hooks passed. Git confirmed the approved Engineering Kit, Trail of Bits skill, Docs Kit lineage and lock all match the reviewed baseline. |

The licensed fixture, audit JSON and maintainer logs are in
`/tmp/ai-python-kit-m5-mit.lgn6mxbX/`. The rendered logs and JUnit reports are in
`/var/tmp/ai-python-kit-m5-mit.SkVTQRdy/`.
The verified two-ref `hosted-consumer-fixture.bundle` has SHA-256
`5950924f70385ca260d899687ff3d23009f58f0f66b5395ca4701328756fdd96`
and supersedes the earlier bundle for hosted replay.

Audits are point-in-time evidence for the selected Linux graph. Release support
evidence covers Linux x86-64 with stable CPython 3.11–3.15. Windows, macOS, other
architectures and free-threaded builds are outside the verified scope. The audit
JSON and fixture logs are in `/tmp/ai-python-kit-m5.3L8bevWq/` on the verification
host. The verified two-ref `hosted-consumer-fixture.bundle` has SHA-256
`3d3ec3303fcce8833bbf0589883e85a8bbca646165fd1f6f58efaf6f14355a20`.

## Outstanding gates

| Gate | Exact next action |
| --- | --- |
| Hosted consumer CI | Maintainer designates a private disposable Actions repository. Import the verified licensed fixture and run the generated workflow on the passing default branch and the failing PR. Capture checked-out SHAs, interpreter, selected versions, stage results, and the scheduled job's inapplicability on the PR. |
| C07 | Supply the approved OpenSpec receiving packet, objects and native results for base `4abdef5a3adc77399c769b4ed4df9064d99af928` and head `1c6557aa05dd1cf667889635f3d236ee07d116ce`, then obtain a separate receiving verdict and authenticated approval. GitHub returned 422 for the original head and the local Git objects did not contain it. Any requirement deviation requires an explicit maintainer decision. |
| Pilot | Obtain the pilot owner's exact scoped decisions or fixes for the simulated mypy, Ruff and metrics findings in [PY-M4](m4/m4-acceptance.md#pilot-dogfood-and-semantic-review). Review the tox, typing and CI routes with the owner and record hosted pilot activation against the approved content identity. |
| Exact release candidate | Verify the completed successor and its documentation and five Python maintainer jobs. Confirm current audit coverage and obtain final human acceptance. Baseline CI success applies to `1f22685`. |
| Release | After all gates pass, merge the approved SHA, verify main, publish annotated `v0.1.0` and release notes with [installation instructions](../how-to/lifecycle.md#initialize), then close verified issues #4–#8 and retain #1 for post-MVP development. |

Separate hosted consumer and pilot CI, a new exact-candidate hosted run, release
operations and issue closures were unexecuted at this gate.
