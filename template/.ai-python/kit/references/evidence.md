# Verification evidence

Use [ENG-EVID-01](../engineering/requirements.md#eng-evid-01) and the
[shared evidence record](../engineering/adopt.md#evidence-record).
Interpret Python results using the fields and stage names below.

## Status vocabulary

Use the shared **passed**, **failed**, **skipped** and **not executed** statuses.
A missing required stage is **not executed**.

## Required fields

- Revision or worktree identity and dirty-tree status.
- Policy schema and template revision.
- Interpreter and tool versions.
- Command and mode, for example `just --justfile .ai-python/kit/justfile --working-directory . check`.
- One outcome and exit code per stage: config, format, lint, metrics, types, docs, architecture, architecture-metrics, dependencies, secrets, tests, online.
- Test counts and coverage summary.
- Every applicable component-metric `REVIEW metrics:` trigger with a reasoned disposition, or why the check was unavailable.
- Architecture graph summary, cyclic SCCs, isolated nodes and baseline deltas from `ARCHITECTURE metrics:` or the versioned evidence JSON, with semantic dispositions for meaningful findings.
- Applicable exception IDs, exact scope and metric baselines, including architecture ratchet baselines.
- Remaining findings and unexecuted checks.

## Example

```text
Revision: 4f2c1a9 (dirty: no)
Policy schema: 1; template: v0.1.0
Python: 3.15.3; uv: 0.13.15; just: 1.59.0; Gitleaks: 8.30.1
Command: just --justfile .ai-python/kit/justfile --working-directory . check

PASS config
PASS format
PASS lint
PASS metrics (REVIEW entries and dispositions below)
PASS types
PASS docs
PASS architecture
PASS architecture-metrics (ARCHITECTURE metrics summary/deltas below)
PASS dependencies
PASS secrets
PASS tests (42 passed; line 93.1%, branch 88.4%)
SKIP online.vulnerabilities (offline mode)
Exit: 0
```

Record component metric review evidence alongside gate output: each
`REVIEW metrics:` line needs a reasoned disposition tied to the reviewed
revision, for example cohesive responsibility confirmed, simplification chosen,
or a concrete follow-up finding. Also record the architecture graph summary
(`ARCHITECTURE metrics:`) and any baseline regressions/new debt versus unchanged
legacy debt, explaining why cycles, high fan-in/out or depth are acceptable or
need follow-up; the static graph does not judge runtime or semantic coupling.
List `EXCEPTION metrics:` and `EXCEPTION architecture:` records with their
exception ID and baseline. A missing disposition means semantic acceptance is
not complete even when the deterministic stage passed.

For a failed run, record the failed stage and exit code, then list later stages as not executed. Keep the local result scoped to the measured revision. An online audit is a result for its provider and time, not a permanent claim.

## Non-blocking CI handoff

This is the Python-specific application of the shared
[non-blocking external verification contract](https://github.com/Semtexcz/ai-software-engineering-kit/issues/5).
Until a reviewed shared export is available, keep this Python application in the
kit references; the embedded Engineering Kit snapshot is unchanged. Do not add
a scheduler, watcher or polling framework.

After local verification and authorized publication (push or PR update), an implementation session performs at most one bounded lookup to associate the external run with the exact candidate SHA, for example `gh run list --commit <sha> --limit 1 --json ...` or the PR checks response. If the run is not visible yet, record `not visible yet` rather than waiting. Do not use `gh run watch`, sleeps, or repeated polling to await remote CI. Continue independent local work when useful; when none remains, finish the session with a truthful handoff.

The handoff record contains:

- Exact candidate SHA (and branch or PR reference), plus dirty worktree status.
- Local command, mode, per-stage outcomes, exit code, test/coverage summary and evidence JSON identity when applicable.
- Authorized publication action and whether it completed.
- External CI run URL/ID, or `not visible yet` with one lookup boundary; required matrix jobs for the Python maintainer workflow are Python 3.11.18, 3.12.16, 3.13.18, 3.14.11 and 3.15.3.
- Truthful CI status per run/job using **PENDING**, **PASS**, **FAIL** and **NOT EXECUTED**; a run for an older revision or superseded by a newer push is **SUPERSEDED** and cannot satisfy acceptance.
- Required next action and independent reviewer responsibility. Never infer acceptance from a pending, missing or absent result.

An independent verifier resumes from the handoff and checks the actual external results against the exact candidate SHA and every required matrix job. The run and job logs must show the checked-out revision and actual stage outcomes; pending, missing/not visible, failed or superseded CI cannot satisfy acceptance. A passing run is evidence for that revision and workflow only; semantic review, release authorization, merge and issue closure remain separate maintainer decisions.
