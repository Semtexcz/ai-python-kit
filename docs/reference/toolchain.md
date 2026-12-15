# Toolchain evidence

Pinned releases validated on Linux x86-64 with stable CPython 3.11.18,
3.12.16, 3.13.18, 3.14.11, and 3.15.3. License identifiers come from package
metadata or the upstream repository at the reviewed revision. A release record
still needs the maintainer's license and notice review.

## Pins

| Tool | Version | License | Source and install |
| --- | --- | --- | --- |
| Python | 3.15.3 default verification; supported series 3.11–3.15 (3.11.18, 3.12.16, 3.13.18, 3.14.11, 3.15.3 verified); `>=3.11` default compatibility | PSF-2.0 | uv-managed CPython or system interpreter |
| Copier | 9.19.1 | MIT | PyPI: `uv tool install copier==9.19.1` |
| uv | 0.13.15 | MIT OR Apache-2.0 | Astral release / uv installer |
| uv_build | 0.13.9 | MIT OR Apache-2.0 | PyPI build requirement |
| Ruff | 0.17.6 | MIT | PyPI `ruff==0.17.6` |
| mypy | 2.4.1 | MIT | PyPI `mypy==2.4.1` |
| pytest | 9.2.0 | MIT | PyPI `pytest==9.2.0` |
| Complexipy | 9.0.0 | MIT | PyPI `complexipy==9.0.0` |
| coverage.py | 7.17.5 | Apache-2.0 | PyPI `coverage==7.17.5` |
| pytest-socket | 0.8.1 | MIT | PyPI `pytest-socket==0.8.1` |
| pydoclint | 0.12.0 | MIT | PyPI `pydoclint==0.12.0` |
| Flake8 | 7.5.0 | MIT | PyPI `flake8==7.5.0` |
| Grimp | 3.21 | BSD-2-Clause | PyPI `grimp==3.21` |
| Import Linter | 2.17 | BSD-2-Clause | PyPI `import-linter==2.17` |
| deptry | 0.25.1 | MIT | PyPI `deptry==0.25.1` |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause | PyPI `packaging==26.4` |
| pip-audit | 2.10.1 | Apache-2.0 | PyPI `pip-audit==2.10.1` |
| Gitleaks | 8.30.1 | MIT | GitHub release `gitleaks_8.30.1_linux_x64.tar.gz` |
| just | 1.59.0 | CC0-1.0 | `rust-just==1.59.0` or casey/just release binary |
| skills-ref | 0.1.0 | Apache-2.0 | Git `agentskills/agentskills@83021e2be457a9b6679148719c1f6074f0ad975e`, `skills-ref` subdirectory |
| actions/checkout | v7.0.1 | GitHub terms | SHA `3d3c42e5aac5ba805825da76410c181273ba90b1` |
| actions/setup-python | v7.1.0 | GitHub terms | SHA `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` |
| actions/setup-node | v7.1.0 | GitHub terms | SHA `949feb2413d6458794dcd2491c4babbbce0c15c1` |
| astral-sh/setup-uv | v10.4.0 | GitHub terms | SHA `1db35dd8eee11c5894872e0b383ae6c406cf738d` |

The generated project pins the verification group exactly and lets `uv.lock` record the transitive graph. Copier, just, Gitleaks, and `skills-ref` are standalone tools, not runtime project dependencies.

## Documentation maintainer tooling

The maintainer-only ai-docs-kit installation at commit
[`bb5bd5767bde0688010c6987536ab6264a0e6c46`](https://github.com/Semtexcz/ai-docs-kit/tree/bb5bd5767bde0688010c6987536ab6264a0e6c46)
runs these additional tools in maintainer CI. Generated Python consumers do not receive
them.

| Tool | Version | Source |
| --- | --- | --- |
| pre-commit | 4.7.0 | PyPI, installed in the documentation job of the [maintainer workflow](../../.github/workflows/maintainer.yml) |
| Node.js | 24 | GitHub Actions `setup-node`, pinned by commit SHA in the maintainer workflow |
| markdownlint-cli2 | 0.24.1 | Pre-commit hook revision `v0.24.1` in [`.ai-docs/pre-commit-config.yaml`](../../.ai-docs/pre-commit-config.yaml) |
| Lychee | 0.24.2 | GitHub release archive with pinned SHA-256 in the maintainer workflow |

The Python patch list was verified against the upstream [Python downloads and
release API](https://www.python.org/downloads/) ([Python 3.15.3 release
record](https://www.python.org/api/v2/downloads/release/?name=Python%203.15.3))
and matching python-build-standalone archives on 2026-12-14. uv was advanced
from 0.13.9 to 0.13.15 because 0.13.9 could not download the current stable
3.14.11 and 3.15.3 CPython archives; 0.13.15 installs all five verified
patches and accepts the existing lock unchanged. All other pinned
verification tools were tested on all five patches; Ruff 0.17.6 accepts
`py311` through `py315` targets, mypy 2.4.1 accepts `python_version` 3.11
through 3.15, and the remaining tool wheels install and execute on all five
interpreters. `uv_build` 0.13.9 builds a wheel on CPython 3.15.3, so no
change was necessary there.

The maintained consumer gate checks the reserved group's exact declarations,
uses uv to establish lock freshness and synchronize the selected resolution,
and checks the resulting distributions via `importlib.metadata`. It also
checks the executing versions of uv and just during configuration and Gitleaks
during the secrets stage. Copier and skills-ref have separate bootstrap pins.
Generated projects seed the pinned `uv_build` requirement and an exact
`.python-version` patch. An adopted project retains its reviewed build
backend. The maintainer GitHub workflow runs a matrix over CPython
3.11.18, 3.12.16, 3.13.18, 3.14.11, and 3.15.3 with uv 0.13.15, uses the
committed tool lock and reviewed bootstrap actions, verifies the Gitleaks
archive digest, and renders a consumer project on each matrix interpreter.

## Commands and observed behavior

| Probe | Result |
| --- | --- |
| `copier copy --defaults`, then `copier update --vcs-ref TAG --conflict rej --skip-answered` between local tags | Refreshes answers and surfaces a `.rej` on overlapping managed content. Use the [scoped staged update](../how-to/lifecycle.md#update) for consumer ownership protection. No Copier tasks are needed. |
| `copier copy -d creation_mode=adopt` | Renders overlay, policy, native config, bootstrap, and lineage only; root seed files including `.python-version` are excluded. |
| `just --justfile .ai-python/kit/justfile --working-directory . validate` | Resolves the exact `.python-version` patch, rejects minor-only selectors or resolved patch drift, and validates policy alongside Ruff/mypy targets matching the `requires-python` minimum. |
| Kit `provision` and `check` | Both use `uv lock --check` and `uv sync --locked --no-default-groups` with the same policy-generated group and extra flags. Check sync runs with `UV_OFFLINE=1`. A stale lock fails in either route. Both resolve the same exact `.python-version` interpreter as consumer CI. |
| `uv export --locked --no-default-groups --no-dev --no-emit-project --no-hashes --format requirements-txt` | Exports runtime and verification graphs for auditing. An empty runtime graph is valid for a project without runtime declarations. |
| `ruff format --check`, `ruff check` with explicit config | Detects formatting, lint, complexity, suppression-code, and security rules at the configured thresholds. |
| `mypy --config-file` with standard and strict seeds | Enforces typed production definitions, check-untyped bodies, implicit optional, unused ignores, redundant casts, and explicit `Any` at strict. |
| `flake8 --require-plugins pydoclint --config` with `style = google\|numpy\|sphinx` | Checks selected `DOC` diagnostics and signatures. `pep257` is reported as a policy skip for the structured check. |
| `lint-imports --config` with layers, forbidden, and acyclic-siblings contracts | Keeps valid directions and reports direct and transitive forbidden edges and cycles. `--config` is deprecated in 2.17 but remains the documented command. |
| `architecture-metrics --output` adapter subcommand | Reuses Grimp 3.21 (already a transitive dependency of Import Linter 2.17, now pinned directly in the reserved verification group) to build the internal package graph and compute deterministic fan-in/out, SCCs, instability, reflexive propagation cost and condensation depth without NetworkX or a second parser. Report and baseline semantics are owned by `[architecture.metrics]`; static graph limits need semantic review. |
| `deptry` with `[tool.deptry]` | Reports missing (`DEP001`), unused (`DEP002`), transitive (`DEP003`), and development-only (`DEP004`) imports on production paths. |
| `pytest` with `-p pytest_socket --disable-socket` and JUnit XML | Denies Python socket creation and exposes zero/all-skipped suites through the adapter. |
| `complexipy --isolated --max-complexity-allowed ... --output-format json` | Measures Sonar/Campbell cognitive complexity per function; the adapter applies policy review thresholds and optional hard limits, with exact baseline exceptions. |
| `coverage run`/`report` with native ConfigParser file | Applies line or branch mode and `fail_under`; a threshold failure stops the tests stage. |
| `gitleaks dir --redact=100 --config` | Detects synthetic provider credentials in the worktree, honors ignored cache/evidence paths, and fails on a broken executable. |
| `pip-audit --no-deps --disable-pip --strict --format json` on exported graphs | Reports advisories, returns nonzero on vulnerability findings, and leaves malformed or skipped provider data visible to the adapter. |
| `skills-ref validate` on every shipped skill | Run metadata validation for the six Python skills, vendored `modern-python`, and three embedded Engineering Kit skills. |

## Known limitations

- Gitleaks scans the current worktree with provider rules; it does not prove history is clean. History scans are separate.
- pytest-socket controls Python socket creation in the test process. Native libraries, subprocesses, and explicit opt-outs are outside that guarantee.
- Import contracts cover statically visible imports. Dynamic imports, symbol re-exports beyond their static import statement and configuration-based coupling need review. Architecture graph metrics use the same static Grimp graph, keep TYPE_CHECKING imports and isolated nodes, and are advisory unless a project opts into baseline ratcheting; they never replace contract gates or semantic cohesion review.
- mypy scope is module-based. Public-only or per-object intent uses `[typing].annotation_scope` plus review.
- pydoclint checks structure and names, not whether the described behavior, units, or assumptions are correct.
- deptry uses static import scanning; plugins, subprocess use, and dynamic imports need review.
- pip-audit results depend on the provider and time of the run. Offline mode does not claim current advisory status.
- Complexipy measures nested functions as part of the enclosing function; line counts measure nested functions both separately and inside the parent span. Ruff `PLR1702` is a preview rule pinned at 0.17.6; policy can opt into a nesting hard limit while generated projects keep review-only nesting by default. Duplication detection remains advisory and has no mandatory gate.
- The supported acceptance target is Linux with stable CPython series
  3.11–3.15; the maintainer matrix executes the verified patch releases on
  Linux x86-64. Non-Linux platforms, other architectures, free-threaded builds,
  pre-release interpreters, and pre-existing consumer pilot coverage on every
  series remain unverified. Existing minor-only `.python-version` consumers
  must complete the [explicit migration](../how-to/lifecycle.md#migrate-existing-python-version-selectors).

Complexipy 9.0.0 was selected for cognitive complexity after comparing a
stdlib reimplementation and evaluating duplication reporting separately. It has
no runtime dependencies and publishes CPython 3.11–3.15 Linux x86-64 wheels.
The pinned probe distinguished flat guard clauses from nested conditionals and
validated boundary behavior for the configured trigger and optional hard limit.
