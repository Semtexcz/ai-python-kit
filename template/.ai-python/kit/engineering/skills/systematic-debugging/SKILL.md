---
name: systematic-debugging
description: Investigate a defect, test failure or flaky check before proposing a fix. Use when behavior is unexpected, a fix was guessed, or a failure is intermittent. Establishes reproduction, evidence, root cause and regression proof.
license: MIT. See LICENSE and the export's THIRD_PARTY_NOTICES.md.
metadata:
  author: AI Software Engineering Kit (adapted from Superpowers)
  version: "1.0"
---

# Systematic debugging

**Core rule: find the root cause before changing code.** A fix without a cause
is a guess that hides a symptom.

Use this for defects, failing or flaky checks, and behavior you do not
understand. Do not use it to justify a requested behavior change.

## Phase 1: Investigate

**Read the failure completely.** The full error, the first failing assertion,
the stack, exit code and the command that produced it. A truncated message is
not evidence.

**Reproduce, or record the limitation.** Establish the smallest repeatable
sequence and whether it fails every time. If it does not reproduce, gather more
data instead of guessing; a non-reproducing failure is a stated coverage gap,
not a clean result.

**Check what changed.** Diff the code, dependencies, configuration and
environment against the last known good revision. Include generated input,
time zone, locale and platform differences.

**Instrument boundaries, not conclusions.** In a multi-component flow, record
what enters and leaves each boundary, and whether configuration propagates.
Capture enough to locate the failing component, then investigate that component.
Redact secrets, tokens and personal data before writing logs, and keep
diagnostics inside the project's approved logging boundaries. Remove temporary
instrumentation when the investigation ends.

**Trace data flow backward.** When the error appears deep in a call chain, find
where the bad value originated, what passed it, and where it was first created.
Fix at the source. If the trace ends at a boundary you do not control, record
that as the boundary of the defect.

## Phase 2: Compare with what works

Find a similar working path in the same codebase or a reference implementation.
Read the reference completely rather than skimming it. List every difference
between working and broken, including ones that look irrelevant, and identify
which dependency, setting or assumption each one relies on. The cause is
usually in a difference you were about to dismiss.

## Phase 3: Test one hypothesis

State one falsifiable claim: "X is the cause because Y." Test it with the
smallest change or observation that distinguishes it from the alternatives. One
variable at a time. If the result refutes it, discard it and form a new
hypothesis; do not stack a second fix on the first. If you do not understand
something, say so and collect the missing evidence.

For intermittent failures, replace arbitrary sleeps with a bounded wait for the
actual condition, then assert. Keep a real timeout with a clear error, poll at a
sensible interval, and read state inside the loop rather than caching it. If you
must wait for elapsed time, explain why the duration follows from known timing.

## Phase 4: Fix and prove it

1. Write the smallest reproduction as an automated check where the project has
   a test mechanism; otherwise keep a saved script and its output. Derive the
   expected result from the contract, not from the implementation's output.
2. Confirm the check fails for the intended reason before the fix.
3. Make one fix at the root cause. No unrelated cleanup in the same change.
4. Re-run the reproduction and the affected suite. Confirm the failure is gone
   and nothing else regressed.
5. Record the reproduction, hypothesis, commands, revision and outcome.

If three fixes have failed, stop treating it as a local defect. Repeated fixes
that each reveal a new shared-state or coupling problem indicate a design
problem; raise it as an architecture question with the evidence collected.

## Red flags

- "Quick fix now, investigate later", or trying a change to see what happens.
- Several changes at once, so you cannot tell what worked.
- Skipping the failing check because the fix "obviously" works.
- Explaining the symptom instead of the cause.
- A fourth fix attempt without questioning the design.
- Editing tests, tolerances or retries so a failure disappears.

Any of these means return to Phase 1.

## Evidence to keep

The failing revision, the exact command and exit code, the reproduction, the
instrumented observations with their redactions, the hypothesis and its result,
the regression check, and the final command output. Apply
[ENG-EVID-01](../../requirements.md#eng-evid-01). Test expectations and oracle
discipline are in [ENG-TEST-01](../../requirements.md#eng-test-01); never weaken
a check to make it pass ([ENG-GUARD-01](../../requirements.md#eng-guard-01)).

---

Adapted from Superpowers `systematic-debugging` at
`22f0b463e7a5e579904dd6211a520321035526f7` (MIT). Changes: harness-specific
cross-skill calls and the mandatory validation-at-every-layer directive removed;
technique inlined so the skill is self-contained; language-neutral wording;
local `ENG-*` references; redaction, bounded waits, evidence and
authority boundaries added. Full record in the export's `SOURCES.md`.
