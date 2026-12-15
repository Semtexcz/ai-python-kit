---
name: python-audit
description: Audit a Python project for recurring engineering risks, policy fit, component metrics, exception scope, gate evidence, and missing controls. Use for project-level health checks, adoption baselines, technical-debt review, or periodic policy audits, not for reviewing a single small diff.
---

# Python audit

Use [ENG-REV-01](../../engineering/requirements.md#eng-rev-01) for a named repository scope and sample. The optional [engineering review workflow](../../engineering/skills/engineering-review/SKILL.md) covers audit findings. Use the [Python checklist](../../references/review-checklist.md) and [evidence format](../../references/evidence.md) for Python scope.

## Scope

1. Identify the analyzed revision, profiles, quality level, architecture style, dependency modes, docstring scope, test categories, coverage threshold and `[review]` thresholds.
2. Inspect policy and native configuration ownership for duplicates or conflicting authority.
3. Inspect architecture contracts and whether the mapped modules match the actual package. Review `ARCHITECTURE metrics:` summaries, cyclic SCCs, isolated nodes and baseline deltas, the project-owned baseline scope/tool identity, and whether ratchet exceptions are exact rather than masking new debt.
4. Review component metric triggers, existing design dispositions and size trends. Check that metric exceptions name exact targets, include `baseline`, have not expired and are not masking new or worsening debt through blanket exclusions or weakened thresholds.
5. Review dependency declarations, lock changes, the reserved verification group, and every exception's scope and expiry.
6. Review gate evidence for the recorded revision, including skipped and not-executed stages and missing metric dispositions. Verify CI handoff records use exact candidate SHAs and actual matrix outcomes; pending, missing, failed or superseded runs are not acceptance evidence.
7. Look for recurring patterns: repeated suppressions, duplicated implementations, mechanical splitting, weak oracles, flaky tests, hidden failures, undocumented public behavior, and stale baselines.

## Report

Use the shared review findings format. Include Python exception IDs, exact scope and baselines where applicable, and name the tools, profiles and paths sampled. Distinguish a green deterministic gate from semantic architecture acceptance.

Disposition is a recommendation. Approval authenticity and final acceptance remain with the maintainer. Do not grant or renew an exception on the maintainer's behalf or raise a threshold to clear an audit finding.

## Example

Positive: "Two native coverage configurations exist; CI and local checks can disagree. Redirect CI to `.ai-python/config/coverage.ini` and remove the duplicate." Or: "The module-size trigger at 486 lines is dispositioned as one cohesive codec with one public surface; no split is warranted."

Negative: treating an expired dependency exception as accepted because the TOML is well-formed, accepting a tight 250-line/250-line mechanical split because no metric triggered, or reporting an offline audit as proof of current advisory status.
