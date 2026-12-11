---
name: python-audit
description: Audit a Python project for recurring engineering risks, policy fit, exception scope, gate evidence, and missing controls. Use for project-level health checks, adoption baselines, technical-debt review, or periodic policy audits, not for reviewing a single small diff.
---

# Python audit

Use [ENG-REV-01](../../engineering/requirements.md#eng-rev-01) for a named repository scope and sample. The optional [engineering review workflow](../../engineering/skills/engineering-review/SKILL.md) covers audit findings. Use the [Python checklist](../../references/review-checklist.md) and [evidence format](../../references/evidence.md) for Python scope.

## Scope

1. Identify the analyzed revision, profiles, quality level, architecture style, dependency modes, docstring scope, test categories, and coverage threshold.
2. Inspect policy and native configuration ownership for duplicates or conflicting authority.
3. Inspect architecture contracts and whether the mapped modules match the actual package.
4. Review dependency declarations, lock changes, the reserved verification group, and every exception's scope and expiry.
5. Review gate evidence for the recorded revision, including skipped and not-executed stages.
6. Look for recurring patterns: repeated suppressions, duplicated implementations, weak oracles, flaky tests, hidden failures, undocumented public behavior, and stale baselines.

## Report

Use the shared review findings format. Include Python exception IDs and exact scope, and name the tools, profiles and paths sampled.

Disposition is a recommendation. Approval authenticity and final acceptance remain with the maintainer. Do not grant or renew an exception on the maintainer's behalf.

## Example

Positive: "Two native coverage configurations exist; CI and local checks can disagree. Redirect CI to `.ai-python/config/coverage.ini` and remove the duplicate."

Negative: treating an expired dependency exception as accepted because the TOML is well-formed, or reporting an offline audit as proof of current advisory status.
