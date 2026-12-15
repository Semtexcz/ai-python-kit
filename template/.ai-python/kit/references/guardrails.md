# Guardrails and authority

## Prohibited agent behavior

Apply [ENG-GUARD-01](../engineering/requirements.md#eng-guard-01) on every
change. Inspect existing behavior, stay within authorized scope, and raise a
conflict before changing scope, gates, policy or architecture contracts.
Keep Python docstrings substantive and use the configured scope and format.

Use exact Ruff rule codes for suppressions and justify `Any`, casts and type
ignores at a demonstrated boundary. Keep suppressions narrow and follow the
[Python exception process](exceptions.md). Tests must expose real behavior.
Default Python tests keep [deterministic isolation](engineering-policy.md#testing)
and reruns must never conceal flakes.

Never block an implementation session waiting on remote CI with `gh run watch`,
sleeps or repeated polling after authorized publication. Use the
[non-blocking handoff](evidence.md#non-blocking-ci-handoff), record pending
status truthfully, and never treat pending, missing, failed or superseded CI as
acceptance. Preserve the canonical local/CI gates and separate release
authorization.

Never raise `[review]` thresholds, disable or bypass the metrics or
architecture-metrics stage, add a blanket path exclusion, silently change a
configured architecture baseline, or approve your own exception or metric
baseline.
Disposition every applicable `REVIEW metrics:` trigger in review evidence, and
do not split files mechanically or fragment one responsibility to satisfy a
number. Machine validation checks record shape, matching, dates and baseline
caps; it cannot authenticate human approval.

## Division of evidence

Use the deterministic, semantic and human approval classes in the
[engineering requirements](../engineering/requirements.md). The Python adapter
validates exception shape, matching, dates and references. The maintainer
authenticates approvals and accepts the exact applicable content.

## Reporting

Cite affected behavior, policy and actual [verification evidence](evidence.md).
