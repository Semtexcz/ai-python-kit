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

## Architecture and component metrics

- Explicitly identify every `REVIEW metrics:` trigger from the unified check
  (function/module lines, cyclomatic/cognitive complexity, arguments, branches,
  statements, nesting depth) and record a reasoned disposition for the reviewed
  revision. If the stage could not run, state why; a missing disposition is not
  full acceptance.
- Evaluate responsibilities, cohesion, coupling, dependency direction, state
  transitions, size trends and public surface, not only line counts. For
  substantial growth, repeated defects or complex stateful I/O, compare
  simplification and existing alternatives before accepting another mechanism.
- Keep a justified cohesive component even above a review trigger. Reject
  mechanical splitting into tightly coupled fragments; a green metrics stage
  does not prove cohesion. Check `EXCEPTION metrics:` baselines and exact scope,
  and verify human approval rather than trusting a valid-looking record.
- Compare the actual Python package, runtime imports and project module map to
  the native Import Linter contracts or the recorded reason for flat mode.
- Review `ARCHITECTURE metrics:` summary, cycles, isolated nodes and baseline
  deltas or `.ai-python/evidence/architecture.json`: confirm new debt is not
  mistaken for legacy debt, ratchet findings use exact human-approved
  exceptions, and static fan-in/out, instability, propagation cost and depth
  are interpreted with runtime and semantic coupling. A green advisory report is
  not architecture acceptance and no score prescribes a refactor.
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
Check exact exception scope, baseline, expiry and human approval. For hosted
verification, match the handoff's candidate SHA and required Python 3.11–3.15
matrix jobs to actual run/job outcomes and reject pending, missing, failed or
superseded CI as acceptance evidence. Preserve limits of the tested Python
environment and of a sampled audit. A green deterministic gate cannot substitute
for semantic review or maintainer acceptance.
