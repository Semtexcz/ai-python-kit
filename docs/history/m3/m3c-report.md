# PY-M3C final acceptance remediation

Verdict: **PY-M3C COMPLETE — READY FOR INDEPENDENT RE-REVIEW**

Scope: B01, B02 and B03 from [PY-M3B acceptance](m3b-acceptance.md#findings-and-minimum-closure), on
[PR #3](https://github.com/Semtexcz/ai-python-kit/pull/3). The branch remains
`feat/py-m3a-technical-remediation`; no release, merge, sibling change or
exception approval was performed. The approved Engineering Kit snapshot is
unchanged at tree `97584ea517395e5d5d3e062bd858959ca1445cbb` and manifest
SHA-256 `d33a7edc0066ad0a0fe865fbccd059fd46329ccd10e59b16c0da88252dcdba97`.

## Findings and corrections

| Finding | Correction |
| --- | --- |
| B01 · Python support and reproducibility | Supported stable CPython series are 3.11–3.15. `python_minimum` (default `3.11`) now seeds `requires-python`, Ruff `target-version` (`py311`–`py315`) and mypy `python_version`. `python_version` is a required exact patch (default `3.15.3`) seeding `.python-version`; minor-only, unsupported and below-minimum values fail render or adapter validation. The kit's private `_python` recipe requires an exact supported selector, resolves it offline and rejects a resolved interpreter whose reported patch differs. Local validation/provision/check and consumer CI use that same project-owned selector. New projects default to `requires-python = ">=3.11"` and `.python-version` `3.15.3`. Copier updates preserve the project-owned selector and remain non-interactive for historical answers; existing minor-only selectors have explicit migration instructions. The maintainer workflow now has a five-series matrix and renders/checks a consumer on each matrix interpreter. |
| B02 · Ruff D100/RUF100 migration | [Lifecycle](../../how-to/lifecycle.md#migrate-ruff-d1-suppressions), [policies](../../reference/policies.md), and the shipped [Python policy map](../../../template/.ai-python/kit/references/engineering-policy.md) document the exact `RUF100 [*] Unused noqa directive (non-enabled: D100)` diagnostic when RUF100 is enabled, the owner-reviewed removal or narrowly scoped temporary exception path, and the preserved D1 exclusion plus adapter presence gate. Regression coverage exercises both the failure and restoration after removing the redundant directive. |
| B03 · Adoption preflight and Ruff diagnostic | `adoption-preflight` now reuses the read-only duplicate configuration inventory for root config files and `pyproject.toml` tool sections. Its scope (not tool flags or CI checks) and the required separate pre-integration review are explicit in [MVP ownership](../../architecture/mvp.md#file-ownership), [lifecycle](../../how-to/lifecycle.md#adopt) and the adoption bootstrap checklist. Duplicate `[tool.ruff]` and alias-file diagnostics now name `.ai-python/config/ruff.toml`; other owners name their canonical `.ai-python/config/` file. Regression tests cover preflight rejection for root `ruff.toml` and `[tool.ruff]`/`[tool.coverage]`. |

Current patch patches were verified on 2026-12-14 against the authoritative
[Python downloads page](https://www.python.org/downloads/), the
[Python release API](https://www.python.org/api/v2/downloads/release/?name=Python%203.15.3)
and the corresponding python.org FTP release directories:
**3.11.18, 3.12.16, 3.13.18, 3.14.11, 3.15.3**.

Only one dependency pin changed. uv advanced from 0.13.9 to 0.13.15 because
0.13.9 could not download the current stable 3.14.11 or 3.15.3 CPython
archives; 0.13.15 installs all five verified patches and accepts the existing
lock unchanged. All other verification pins remain unchanged. A compatibility
probe installed and imported the complete pinned group on all five patches;
Ruff 0.17.6 accepted `py311`–`py315`, mypy 2.4.1 accepted `python_version`
3.11–3.15, and `uv_build` 0.13.9 built a wheel on CPython 3.15.3.

## Local verification

Environment: Linux x86-64, Git 2.53.0, CPython 3.15.3, uv 0.13.15, Copier
9.19.1, just 1.59.0, Gitleaks 8.30.1, skills-ref 0.1.0, Ruff 0.17.6, mypy
2.4.1, pytest 9.2.0, coverage 7.17.5, Flake8 7.5.0, pydoclint 0.12.0, Import
Linter 2.17, deptry 0.25.1, packaging 26.4 and pip-audit 2.10.1.

| Command or probe | Result |
| --- | --- |
| `just check` on `8feb824` | PASS. Ruff format/lint and mypy passed; **161 passed**, 56 deselected. |
| `uv run --locked pytest -m 'e2e and not network'` on `a0f7beb` | PASS. **55 passed**, 162 deselected. The final `8feb824` test-helper isolation change was re-verified locally with the lifecycle tests under a simulated `UV_PYTHON=3.11.18` and hosted across all five jobs. |
| `just validate-skills` | PASS. 10 shipped skills validated. |
| Rendered consumer `python_minimum=3.11`, `python_version=3.11.18`, `provision` and `check` | PASS. All required stages passed; executing interpreter reported `3.11.18` matching `.python-version`. |
| Regression coverage | Added positive renders for all five series and negative cases for minor-only/unsupported/below-minimum selectors, native Ruff/mypy mismatch, selector drift reported by the resolver guard, minor-only/unavailable exact selectors in the canonical check, redundant D100 `RUF100`, preflight duplicate configurations, and preserved consumer `.python-version` across Copier update and rollback. |
| `git diff --check 3437788..HEAD` | PASS. |
| Engineering snapshot identity and manifest | PASS. Tree `97584ea517395e5d5d3e062bd858959ca1445cbb`; `sha256sum --strict --check MANIFEST.sha256` passed. |

## Hosted maintainer CI evidence

[Hosted run 49317109507](https://github.com/Semtexcz/ai-python-kit/actions/runs/49317109507)
completed successfully on checked-out revision
`8feb82401147fa0264c2bfb47e24c9dfcacb6d4f` for all five matrix jobs:

- [3.11.18 job](https://github.com/Semtexcz/ai-python-kit/actions/runs/49317109507/job/151750024039)
- [3.12.16 job](https://github.com/Semtexcz/ai-python-kit/actions/runs/49317109507/job/151750024036)
- [3.13.18 job](https://github.com/Semtexcz/ai-python-kit/actions/runs/49317109507/job/151750023301)
- [3.14.11 job](https://github.com/Semtexcz/ai-python-kit/actions/runs/49317109507/job/151750023829)
- [3.15.3 job](https://github.com/Semtexcz/ai-python-kit/actions/runs/49317109507/job/151750023775)

Each job passed the maintainer gate, deterministic rendered regressions, the
rendered consumer check on that matrix interpreter, ten skill validations and
the final JUnit assertion. Each reported **161 maintainer tests** and **55
rendered tests** executed without skips. The rendered consumer step installed
and verified the exact matrix patch (`Using CPython 3.11.18` through
`3.15.3`), ran all canonical offline stages including three tests, and checked
both `.python-version` and the executing environment Python patch. Logs record
uv `0.13.15`, Python matching each matrix entry, just `1.59.0`, Gitleaks
`8.30.1` and skills-ref `0.1.0`.

Two intermediate runs (`49313489632`, `49315296080`) exposed fixture-only
issues: missing cached lock metadata for the historical `>=3.12` lifecycle
fixture and maintainer `UV_PYTHON` leaking into rendered consumer commands.
They were corrected by warming the historical lock metadata in
`provision-rendered-tests` and stripping maintainer `UV_PYTHON` in the test
subprocess helper; the final run above passed all jobs.

## Remaining limitations and unsupported combinations

- Tested scope remains Linux x86-64 with stable CPython patch releases
  3.11.18–3.15.3. Non-Linux systems, other architectures, free-threaded
  builds, pre-release interpreters, Python below 3.11 and series above 3.15
  are unsupported and unverified.
- Hosted consumer evidence covers generated consumers rendered and checked on
  the maintainer matrix. A separate hosted run of the generated workflow in an
  adopted/existing private consumer repository and publication of that fixture
  remain not executed; live online advisory evidence remains point-in-time
  from PY-M3B and was not rerun.
- Existing consumers with a minor-only `.python-version` must perform the
  documented owner-reviewed migration; the kit intentionally refuses patch
  drift rather than silently accepting another installed patch.
- PY-M3B open governance items remain outside this remediation: authentic
  C07 receiving handoff, pilot baseline/exception approval, copyright/license
  decision, independent re-review acceptance, merge, tag and publication.
