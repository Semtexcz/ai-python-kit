# Review checklist

Use [ENG-REV-01](../engineering/requirements.md#eng-rev-01) and the shared
[technical review criteria](../engineering/skills/engineering-review/references/review-criteria.md)
for a diff or sampled audit. Use the Python checks below alongside that core
coverage. See the [policy map](engineering-policy.md) for effective settings.

## Change fit and tests

- Trace affected public names, call sites, CLI and failure behavior. Verify
  compatibility and migration notes when the public contract changes.
- Inspect pytest selection, fixture isolation, independent expected results and
  regression evidence. Review socket and clock control, the configured
  coverage scope and applicable [scientific checks](scientific.md).

## Architecture and dependencies

- Compare the actual Python package, runtime imports and project module map to
  the native Import Linter contracts or the recorded reason for flat mode.
- Review uv manifest and lock changes, declared markers, extras and groups,
  transitive use and deptry reports. Keep application dependencies outside the
  reserved `ai-python-kit` verification group.

## Types, docs, and security

- Review `Any`, casts and type ignores at the actual boundary and check narrow
  suppressions and applicable human-approved [exceptions](exceptions.md).
- Review the annotation and docstring scopes, signatures and factual details
  such as units, errors, assumptions and side effects.
- Check scoped Ruff security controls, redacted working-tree secrets evidence
  and, when applicable, the separate live dependency graphs and provider data.

## Evidence and disposition

Bind findings to the reviewed revision and the [Python check evidence](evidence.md).
Check exact exception scope, expiry and human approval. Preserve limits of the
tested Python environment and of a sampled audit.
