# Evidence examples

These examples show the expected shape. Replace paths, revisions, and findings with actual evidence.

## Implementation report

```text
Change: Reject blank display names in the greeting use case.
Revision: 9a1c2d4
Policy: schema 1; profiles library, cli; quality standard

Implementation:
- Added validation in pkg/core.py and kept the CLI boundary thin.
- Added normal, whitespace, and blank-name tests; the blank-name case is the
  regression case for the reported defect.
- Updated the public docstring; no new dependency.

Verification:
PASS config / format / lint / metrics / types / docs / architecture / dependencies / secrets / tests
SKIP online.vulnerabilities (offline mode)
Coverage: line 100.00%, branch 100.00%
Metric dispositions:
- REVIEW metrics pkg/core.py: function_lines 64 > 60: cohesive validation
  with normal, boundary and error messages; a split would separate one
  precondition from its error contract. Retained.
Exit: 0
Remaining: none.
```

## Architecture metrics evidence

```text
Command: just --justfile .ai-python/kit/justfile --working-directory . check
Revision: 9a1c2d4 (clean)
ARCHITECTURE metrics: scope package=pkg granularity=module components=8 edges=6 revision=9a1c2d4 dirty=no
ARCHITECTURE metrics: summary fan_in max=2 ... dependency_depth max=2 ... propagation_cost=0.265625 ... cyclic_sccs=0 isolated=2
ARCHITECTURE metrics: baseline path=docs/architecture-baseline.json status=compared new_debt=... legacy_debt=pkg.legacy_reader new_components=none removed_components=none regressions=0 propagation_cost_delta=+0.000000
Disposition: one new leaf module adds no internal edge beyond its intended consumer; legacy reader
remains documented debt. Runtime callback coupling reviewed separately. No metric score or
refactor prescription; native Import Linter contracts passed.
```

## Review report

```text
Reviewer: independent reviewer
Revision: 9a1c2d4
Inspected: pkg/core.py, pkg/cli.py, tests/test_greeting.py, policy, tool output

Findings:
1. Major - pkg/cli.py: parser.error() is used for unexpected I/O failure, which
   hides a real error as a usage error. Keep I/O failures distinct.
2. Minor - tests/test_cli.py: the stderr assertion checks only a substring.
   Assert the complete diagnostic where it is stable.

Verified:
- The blank-name regression fails on the parent revision and passes here.
- Architecture and dependency stages passed on the recorded revision.
- Component metrics: no size/complexity trigger applies to pkg/core.py;
  pkg/cli.py remains one cohesive boundary wrapper. No exception claimed.

Disposition: changes requested. No exception is claimed.
```

## Audit report

```text
Scope: repository at 9a1c2d4; profiles library, cli; quality standard
Analyzed: policy, native configs, exceptions, recent changes, gate evidence

Observed:
- One expired dependency exception blocks the dependency gate.
- Coverage threshold is below the quality seed without a recorded baseline.
Recommendations:
- Renew or remove the exception through maintainer approval.
- Record the baseline scope and expiry, or restore the seed threshold.
Unknowns:
- Live advisory freshness was not checked in this offline audit.
Accepted exceptions: none beyond the two pending decisions above.
```

## Verification report

```text
Command: just --justfile .ai-python/kit/justfile --working-directory . check online
Revision: 9a1c2d4 (clean)

PASS config
PASS format
PASS lint
PASS metrics
PASS types
PASS docs
PASS architecture
PASS dependencies
PASS secrets
PASS tests (18 passed)
PASS online (runtime and verification graphs audited; no advisories at 2026-11-24T14:00Z)
Exit: 0

Limits: the online result is scoped to the provider and time above. Semantic
review of test oracles and docstring meaning remains pending.
```

## Non-blocking CI handoff scenarios

Short implementation task prompt:

```text
Implement the bounded change in this checkout, run the canonical local check,
and publish the candidate branch when authorized. Do not wait on remote CI;
finish with a truthful non-blocking handoff.
```

Pending handoff (implementation session finished without waiting):

```text
Candidate SHA: 4f2c1a9d0e8b7a6c5d4e3f2a1b0c9d8e7f6a5b4c (dirty: no)
Local verification: `just --justfile .ai-python/kit/justfile --working-directory . check`
PASS config/format/lint/metrics/types/docs/architecture/architecture-metrics/dependencies/secrets/tests
(42 passed; line 93.1%, branch 88.4%); Exit: 0
Published: pushed branch feat/example at 2026-12-15T10:00Z (authorized)
CI run: https://github.com/example/project/actions/runs/123456 (associated with exact SHA)
Required matrix: Python 3.11.18, 3.12.16, 3.13.18, 3.14.11, 3.15.3 — all PENDING
(SKIP online.vulnerabilities is offline-mode evidence only)
Acceptance: NOT SATISFIED; independent verifier must check actual job results.
Next action: verifier resumes this handoff and checks the run/job logs against
the exact SHA and every required matrix job; merge/release remains unauthorized.
```

Failed and superseded verification outcomes:

```text
Verifier report for 4f2c1a9d0e8b7a6c5d4e3f2a1b0c9d8e7f6a5b4c:
Run https://github.com/example/project/actions/runs/123456
Python 3.11.18 PASS; 3.12.16 FAIL (tests stage exit 1); 3.13.18 PASS;
3.14.11 PASS; 3.15.3 NOT EXECUTED.
Result: NOT ACCEPTED — failed job diagnostic attached; no release or merge.

Verifier report for 5e6f7a8b9c0d1e2f3a4b5c6d7e8f9a0b1c2d3e4f:
Run https://github.com/example/project/actions/runs/123400 was for older SHA
4f2c1a9d0e8b7a6c5d4e3f2a1b0c9d8e7f6a5b4c and is SUPERSEDED.
Result: NOT ACCEPTED — no current run for the candidate; required matrix is NOT EXECUTED.
```

## Negative cases

A negative report is still evidence. Show the passing baseline, the single introduced violation, the failing stage and diagnostic, and the restored baseline. Never report a negative case as passed because a prerequisite failed for another reason.

## Component metric review scenarios

These synthetic consumer shapes show why deterministic thresholds and semantic
review are complementary. They contain no private project code or data.

- **Observed growth pattern (~1,687-line module, 400 trigger/600 hard).** The
  `metrics` stage fails with `metric=module_lines observed=1687 threshold=600`.
  Review does not stop at "split the file": identify the accumulating
  responsibilities, repeated defect sites and state transitions, compare
  simplification and cohesive decomposition with at least one alternative, and
  record why the chosen design is proportionate. Do not add abstractions or
  split by line count merely to clear the gate.
- **Positive control — justified cohesive component.** A 486-line parser with
  one public surface and one bounded responsibility exceeds the 400-line review
  trigger but stays below the 600-line hard limit: the gate reports
  `REVIEW metrics`, exits zero, and review records a reasoned disposition to
  keep it cohesive. No exception is required for a trigger below the hard limit.
- **Negative control — mechanically split, tightly coupled modules.** Two
  250-line modules created by splitting one stateful pipeline pass line
  thresholds, yet both import the same private mutable state and must change in
  lock-step. The green deterministic gate is not architecture acceptance:
  review reports the coupling/fragmentation as a design finding and prefers a
  cohesive boundary or a smaller shared behavior over the mechanical split.
