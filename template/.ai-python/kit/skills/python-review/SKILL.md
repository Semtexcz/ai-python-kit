---
name: python-review
description: Review a concrete Python diff independently of its author, checking behavior, tests, docstrings, architecture, dependencies, security, and verification evidence. Use when asked to review a change, assess a pull request, or decide whether a diff is ready for acceptance.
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

4. Verify pytest scope and regression evidence on the parent revision. For Python API and CLI changes, trace caller behavior, types and docstrings together.
5. Check package direction, uv and deptry evidence, suppressions, validation and redacted security results with the Python checklist.

## Report

Use the shared review findings format and attach the [Python evidence](../../references/evidence.md) for the actual revision. Include disposition and remaining gaps.

Do not approve your own change, authenticate an approval, or claim a stage passed without output. A structurally valid exception does not prove authorization; see [exceptions](../../references/exceptions.md).

## Examples

Positive finding: "Major - pkg/cli.py:44: `parser.error` converts an unexpected transport failure into exit 2. Keep unexpected failures distinct and test both paths."

Negative review behavior: accepting a deleted assertion because the new output "looks right", or reporting the lint stage as passed because only the author said so. Require the actual result and the behavior-preserving justification.
