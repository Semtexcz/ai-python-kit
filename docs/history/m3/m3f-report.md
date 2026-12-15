# PY-M3F final MVP implementation and verification

Verdict: **READY FOR CONSOLIDATED INDEPENDENT ACCEPTANCE**

Scope: issues [#7](https://github.com/Semtexcz/ai-python-kit/issues/7) and
[#8](https://github.com/Semtexcz/ai-python-kit/issues/8) on
[PR #3](https://github.com/Semtexcz/ai-python-kit/pull/3), continuing from
candidate `9d529779`. Branch `feat/py-m3a-technical-remediation` contains
implementation commit `5ca101e7a72a8a8d5075aedb00ce6d012a157d39` (#7) and
`fdba6d7f5c0b163c1203cc986eaf81bfc01d6157` (#8). This report records local
evidence and the non-blocking hosted handoff. No issue was closed, PR merged,
release published or sibling repository changed. The approved Engineering Kit
snapshot remains tree `97584ea517395e5d5d3e062bd858959ca1445cbb` and manifest
SHA-256 `d33a7edc0066ad0a0fe865fbccd059fd46329ccd10e59b16c0da88252dcdba97`.

## Findings and implementation

| Issue | Implementation and evidence |
| --- | --- |
| #7 · Architecture fitness metrics | New adapter modules `architecture.py`, `architecture_graph.py` and `architecture_format.py` reuse the pinned Grimp 3.21 import graph already required transitively by Import Linter 2.17. Grimp is now an explicit pinned verification tool in the reserved `ai-python-kit` group and maintainer `dev` group; no NetworkX, second parser or new runtime dependency was added. `[architecture.metrics]` supports `module`/`package` granularity, optional project-owned baseline JSON and opt-in `ratchet = true`. The unified recipe adds `architecture-metrics` after the native contract stage, writes versioned `.ai-python/evidence/architecture.json`, prints concise `ARCHITECTURE metrics:` lines and supports `--component` drill-down. Definitions cover distinct internal `importer -> imported` fan-in/out, cyclic SCCs with internal edge evidence, instability (undefined for isolated nodes), reflexive propagation cost and condensation dependency depth, with max/nearest-rank p95 and top offenders. Evidence binds revision/worktree identity, policy, scope, exclusions, unknowns and Python/Grimp versions. Baselines compare only matching format/scope/granularity/edge-direction/Grimp identity and distinguish new debt from legacy debt. Ratchet failures require exact approved `architecture.fan_in`, `architecture.fan_out` or `architecture.dependency_depth` exception records with `baseline` caps; worsening above cap fails. Existing Import Linter contracts remain authoritative and unchanged; graph findings are advisory by default. |
| #8 · Non-blocking CI handoff | The Python-specific application of shared contract [AI Software Engineering Kit #5](https://github.com/Semtexcz/ai-software-engineering-kit/issues/5) is documented in `evidence.md`, guardrails, review checklist, examples, skills (`python-implement`, `python-verify`, `python-review`, `python-audit`), root/adoption routing and `docs/verification.md`/`docs/skills.md`. After local verification and authorized publication, the implementer performs one bounded run lookup, records exact candidate SHA, local evidence, run reference if visible, truthful pending/missing/failed/superseded status, required Python 3.11.18–3.15.3 matrix jobs and reviewer responsibility, then finishes without watch/sleep/poll loops. Independent verification checks actual run/job revision and every required matrix job; pending, missing, failed or superseded CI cannot satisfy acceptance. Short prompts and pending/failed/superseded examples are in `references/examples.md`; `tests/test_ci_handoff.py` verifies routing, examples and preserve-canonical-gate workflow. No scheduler, watcher or poller was added; the approved Engineering Kit snapshot was not edited. |

### Architecture metrics dogfood

Running the new report on the Python Kit adapter package itself (synthetic
consumer `example` copy of
`template/.ai-python/kit/adapter/ai_python_adapter`) returned `exit 0`:
14 components, 28 internal edges, max fan-in 10 (`example.policy`), max fan-out
9 (`example.cli`), max condensation dependency depth 5 (`example.cli`),
reflexive propagation cost `0.280612` (`55/196`), zero cyclic SCCs and one
isolated root package node. No ratchet or exception was used. The adapter
modules stay below review/hard size triggers (`architecture.py` 323,
`architecture_graph.py` 286, `architecture_format.py` 116 lines), and the
existing component-metrics dogfood assertion still passes. These graph values
describe cohesive adapter wiring and policy/reference hubs; they are signals,
not an automatic refactor prescription.

### Deferred follow-up and limitations

Git-history change frequency, churn and complexity-weighted hotspots remain the
opt-in follow-up named by #7's delivery sequencing and are not part of the
mandatory offline gate. Static graph limits are explicit in policy and consumer
references: dynamic imports, external packages, symbol re-exports beyond their
static import and runtime/configuration/data coupling need semantic review.
Existing consumers adding the overlay must add `grimp==3.21` and refresh their
lock in a separately reviewed change; coordinated rollback removes it. The
lifecycle migration section and regression fixture cover this transition.

## Local verification

Environment: Linux x86-64, Git 2.53.0, CPython 3.15.3, uv 0.13.15, Copier
9.19.1, just 1.59.0, Gitleaks 8.30.1, skills-ref 0.1.0, Ruff 0.17.6, Complexipy
9.0.0, Grimp 3.21, mypy 2.4.1, pytest 9.2.0, coverage 7.17.5, Flake8 7.5.0,
pydoclint 0.12.0, Import Linter 2.17, deptry 0.25.1, packaging 26.4 and
pip-audit 2.10.1.

These commands ran on implementation candidate
`fdba6d7f5c0b163c1203cc986eaf81bfc01d6157` (report-only successor follows):

| Check or scenario | Result |
| --- | --- |
| `just check` | PASS. Ruff format/lint and mypy passed; **207 passed**, 58 deselected. |
| `uv run --locked pytest -q -m 'e2e and not network'` | PASS. **57 passed**, 208 deselected. Covers rendered clean consumer, contracts, lifecycle init/adopt update and coordinated rollback, provisioning parity (including identical `architecture.json` evidence), archive/updated overlay migration and all #7/#8 scenarios. |
| `just validate-skills` | PASS. 10 shipped skills validated with the pinned validator. |
| `just provision-rendered-tests` | PASS with package-index access; rendered current and historical `>=3.12` fixtures resolved including Grimp 3.21. |
| `git diff --check 9d52977..fdba6d7` | PASS. |
| Engineering snapshot identity | PASS. Tree `97584ea517395e5d5d3e062bd858959ca1445cbb`; `MANIFEST.sha256` SHA-256 `d33a7edc0066ad0a0fe865fbccd059fd46329ccd10e59b16c0da88252dcdba97`; snapshot/provenance tests pass. |

Issue #7 regression coverage includes exact known-value chain, diamond,
isolated/disconnected, cycle, layered and mechanically fragmented fixtures with
repeatable ordering; versioned evidence identity/scope/limits; baseline new vs
legacy debt, incompatible/missing baseline failure, ratchet failures and
approved scoped exceptions plus worsening beyond cap; native contract negative
cases; flat-mode reporting; Python Kit adapter dogfood; and rendered check
failure/skip/parity behavior. #8 coverage checks normal routing,
upstream issue reference, matrix identity 3.11.18–3.15.3, canonical workflow
gates and pending/failed/superseded examples.

## Hosted CI handoff

Implementation candidate: `fdba6d7f5c0b163c1203cc986eaf81bfc01d6157`.
Local verification: PASS as above. Authorized publication completed:
`git push origin HEAD` updated `feat/py-m3a-technical-remediation` from
`9d52977` to `fdba6d7` on PR #3.

One bounded lookup (`gh run list --repo Semtexcz/ai-python-kit --commit
fdba6d7f5c0b163c1203cc986eaf81bfc01d6157 --limit 5 --json ...`) returned `[]`:
the external run was **not visible yet** at handoff time. No watch, sleep or
repeated polling was used. Hosted maintainer matrix jobs for Python 3.11.18,
3.12.16, 3.13.18, 3.14.11 and 3.15.3 are therefore **NOT EXECUTED / pending
visibility** for this report; no hosted pass is claimed. Required next action:
an independent verifier resumes from this handoff, checks the actual run/job
URLs, confirms checked-out revision equals `fdba6d7f5c0b163c1203cc986eaf81bfc01d6157`
and records actual outcomes for all five matrix jobs; the report-bearing
successor commit triggers its own run and follows the same rule. Pending,
missing, failed or superseded CI cannot satisfy acceptance. Independent
acceptance, merge, issue closure and release remain separate maintainer
decisions; MVP scope is frozen after this milestone.
