---
name: python-review
description: Review a concrete Python diff independently of its author, checking behavior, tests, docstrings, architecture, component metrics, dependencies, security, and verification evidence. Use when asked to review a change, assess a pull request, or decide whether a diff is ready for acceptance.
---

# Python review

Apply [ENG-REV-01](../../engineering/requirements.md#eng-rev-01) and use the [engineering review workflow](../../engineering/skills/engineering-review/SKILL.md) when helpful. The [Python checklist](../../references/review-checklist.md) adds language and gate coverage.

## Workflow

1. Establish the base and reviewed revision. Inspect the diff, affected files, and call sites.
2. Read `.ai-python/policy.toml`, the architecture reference, and applicable exceptions.
3. Run or inspect the unified check on the reviewed revision when it is available and safe to execute:

   ```sh
   just --justfile .ai-python/kit/justfile --working-directory . check
   ```

4. Explicitly identify every applicable `REVIEW metrics:` component-size or complexity trigger and record a reasoned disposition. Explain why a check is unavailable when it could not run; a missing disposition is not full acceptance. Green lint/tests or a passing metrics stage does not substitute for semantic review.
5. Assess component responsibilities, cohesion, dependency direction, coupling, state transitions, size trends, public surface and proportionality. Evaluate simplification and existing alternatives for substantial growth or repeated defects, not only file length. A cohesive component may justify a review trigger; mechanically split but tightly coupled modules remain a design finding even when the deterministic gate is green. Inspect `ARCHITECTURE metrics:` summary, cycles, isolated nodes and baseline new-debt versus legacy-debt deltas; confirm configured ratchet findings have exact human-approved exceptions and interpret the static graph alongside runtime coupling.
6. Verify pytest scope and regression evidence on the parent revision. For Python API and CLI changes, trace caller behavior, types and docstrings together.
7. Check package direction, uv and deptry evidence, suppressions, validation and redacted security results with the Python checklist. Check that metric exceptions have exact scope, an approved `baseline`, expiry and plausible human authorization.
8. For hosted verification, resume from the [non-blocking CI handoff](../../references/evidence.md#non-blocking-ci-handoff): match the candidate SHA and required Python 3.11–3.15 matrix jobs to actual run/job logs and record real outcomes. Pending, missing/not visible, failed or superseded CI cannot satisfy acceptance; do not infer hosted results from local runs.

## Report

Use the shared review findings format and attach the [Python evidence](../../references/evidence.md) for the actual revision. Include every applicable metric trigger, its disposition, exception IDs and remaining gaps.

Do not approve your own change, authenticate an approval, or claim a stage passed without output. A structurally valid exception does not prove authorization; see [exceptions](../../references/exceptions.md).

## Examples

Positive finding: "Major - pkg/cli.py:44: `parser.error` converts an unexpected transport failure into exit 2. Keep unexpected failures distinct and test both paths."

Positive disposition: "REVIEW metrics module_lines 486 in pkg/imports.py: one cohesive import-graph parser; splitting by line count would duplicate rule state. Accepted for this revision; no exception."

Negative review behavior: accepting a deleted assertion because the new output "looks right", reporting the lint stage as passed because only the author said so, waiving `REVIEW metrics:` lines because tests pass, or accepting a 250-line/250-line mechanical split whose two modules share private mutable state. Require the actual result, the behavior-preserving justification and a reasoned design disposition.
