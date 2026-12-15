---
name: python-implement
description: Implement an authorized Python change with project policy, meaningful tests, docstring updates, component metrics, and verification evidence. Use when starting or continuing a scoped code change, fixing a defect, refactoring a component, adding tested behavior, or updating project source and tests.
---

# Python implementation

## Before changing code

1. Read `AGENTS.md`, `.ai-python/policy.toml`, and the architecture reference named by `[architecture].reference`.
2. Inspect the existing implementation, tests, call sites, and native configuration. Follow the [shared design card](../../engineering/tasks.md#design-and-architecture) when changing structure.
3. Record the `[review]` size/complexity triggers and applicable hard limits. For substantial growth, repeated defects, or complex stateful I/O, compare simplification and existing alternatives before adding another mechanism; record why the chosen design is proportionate.
4. Confirm the change is inside authorized scope. Raise a conflict in authority, policy, or scope instead of working around it.
5. Read [engineering policy](../../references/engineering-policy.md) and, for exceptions, [exceptions](../../references/exceptions.md).

## Make the change

- Keep one cohesive behavior change per increment. Decompose by responsibility, not by line count; a mechanically split but tightly coupled design is not progress.
- Apply the [test design card](../../engineering/tasks.md#test-design) in pytest using the project markers and fixtures. For a defect or flaky failure, use the optional [systematic debugging workflow](../../engineering/skills/systematic-debugging/SKILL.md) to reproduce it and prove the regression before the fix.
- Update the docstring in the same change as behavior or signature. Use the configured format and scope.
- Keep the architecture direction intact. Change `importlinter.ini` and the architecture reference only with an explicit project decision. Review `ARCHITECTURE metrics:` graph diagnostics and any baseline delta; do not weaken a baseline/ratchet or approve an architecture exception yourself.
- Prefer the standard library and existing functions. If a dependency is needed, stop and follow [python-dependencies](../python-dependencies/SKILL.md) and the approval process.
- Avoid broad `# noqa`, `Any`, casts, or type ignores. A narrow suppression needs a rule code and a documented reason.
- Do not raise thresholds, disable the metrics stage, add blanket exclusions, or approve your own exception. If a legacy hard-limit baseline is genuinely required, stop for maintainer approval of an exact scoped exception with `baseline` and expiry.

## Verify and report

Run the unified check:

```sh
just --justfile .ai-python/kit/justfile --working-directory . check
```

Use the [Python evidence format](../../references/evidence.md) to report per-stage outcomes, tests, coverage, component-metric `REVIEW`/`EXCEPTION` lines, `ARCHITECTURE metrics:` summary/baseline deltas, dispositions and gaps. The [review checklist](../../references/review-checklist.md) lists the semantic questions behind the deterministic triggers.

If a required check fails, fix the implementation or raise the conflict. Do not weaken the gate, delete a meaningful test, or lower a threshold to obtain a pass. See [guardrails](../../references/guardrails.md).

## Non-blocking CI handoff

After local verification passes and publication is authorized, push/update the candidate and make at most one bounded lookup to associate the remote run with the exact candidate SHA. If no run is visible yet, record that fact. Do not wait on `gh run watch`, sleep or repeatedly poll remote CI. Continue independent useful work, or finish the session with the [non-blocking handoff record](../../references/evidence.md#non-blocking-ci-handoff): candidate SHA, local results, CI run URL/ID if available, required Python 3.11–3.15 matrix jobs, truthful PENDING/PASS/FAIL/NOT EXECUTED/SUPERSEDED status, next action and reviewer responsibility. Pending or missing CI is not acceptance; release authorization and merge remain separate.

## Example

Positive: add a blank-name rejection in the core function, extend the normal and boundary tests, update the public docstring, run the check, and disposition the new module-size trigger with the cohesive responsibility that requires it.

Negative: edit only the test to accept the current output, add `# noqa: C901` to a genuinely complex function, split one responsibility across tightly coupled files to evade a line trigger, or add `requests` without a dependency review. Stop and correct the approach instead.
