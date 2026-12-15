---
name: python-verify
description: Run the unified Python verification workflow and report truthful per-stage outcomes, including component metric triggers and exceptions. Use when asked to verify a revision, reproduce a CI failure, confirm a change locally, or determine whether checks are passed, skipped, failed, or not executed.
---

# Python verification

There is one workflow. Do not invent a parallel gate or weaken stage criteria.

## Commands

Offline, deterministic checks:

```sh
just --justfile .ai-python/kit/justfile --working-directory . check
```

Default checks plus live dependency vulnerability data:

```sh
just --justfile .ai-python/kit/justfile --working-directory . check online
```

Policy-only validation before dependencies are installed:

```sh
just --justfile .ai-python/kit/justfile --working-directory . validate
```

## Outcomes

Apply [ENG-EVID-01](../../engineering/requirements.md#eng-evid-01). Use the actual stage exit code and report a missing required stage as not executed. The recipe returns nonzero on required failure. Do not bypass a missing executable, stale lock, missing plugin, unavailable provider or unavailable metrics tool by editing the recipe or thresholds.

The `metrics` stage reports `REVIEW metrics:` triggers with exit zero and `EXCEPTION metrics:` hard-limit findings covered by an exact approved baseline. Passing the stage is deterministic evidence only; record the trigger lines for review disposition and do not claim semantic architecture acceptance from a green gate.

The `architecture-metrics` stage writes versioned `.ai-python/evidence/architecture.json` and `ARCHITECTURE metrics:` lines. Advisory graph findings exit zero; missing/incompatible baselines, tool errors and uncovered opt-in ratchet regressions fail. Flat mode skips only the native contract check, not graph reporting. Record the summary, cycles and baseline new/legacy debt deltas for review.

## Report

Record the revision and dirty status, command and mode, tool versions, each stage and exit code, tests and coverage, review-trigger and architecture-graph dispositions, exception IDs and baselines, and remaining gaps. Use the [evidence format](../../references/evidence.md). A missing disposition is not full acceptance.

Keep online results separate from deterministic offline claims. An online audit describes the provider and time of that run. Offline mode reports online as skipped, not passed.

## Non-blocking CI handoff and independent verification

Follow the [non-blocking CI handoff](../../references/evidence.md#non-blocking-ci-handoff) application of the shared external verification contract. After local verification and authorized publication, record the exact candidate SHA, local results, one bounded CI run lookup reference when visible, required Python 3.11.18–3.15.3 maintainer matrix jobs, truthful status and reviewer responsibility. Do not wait or repeatedly poll remote CI; finish the session when no independent work remains.

When resuming as independent verifier, read the handoff first, confirm the run/job checkout matches the exact candidate SHA, and verify every required matrix job actually passed its canonical gates. Report actual outcomes with run/job references. PENDING, not visible/missing, FAIL or SUPERSEDED CI cannot satisfy acceptance. Hosted results do not authorize merge, release or issue closure.

## Example

Positive: `check` stops at `types` with exit 1, reports later stages as not executed, and preserves the mypy diagnostic.

Negative: running only Ruff and declaring "verification passed", describing an unavailable advisory service as "no vulnerabilities found", or treating a green `metrics` stage with unaddressed `REVIEW metrics:` lines as architecture acceptance.
