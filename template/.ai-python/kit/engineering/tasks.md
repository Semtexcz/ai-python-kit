# Task cards

Three decision routes. Open the card that matches the task, follow its
references, and apply only the requirements it names. Cards are guidance for a
bounded decision; they create no approval authority. The [requirements
baseline](requirements.md) remains normative.

| Card | Use for |
| --- | --- |
| [Design and architecture](#design-and-architecture) | New component, boundary change, structural refactor, architecture choice |
| [Test design](#test-design) | New behavior, defect regression, flaky check, coverage or isolation decision |
| [Dependency evaluation](#dependency-evaluation) | Adding, replacing or approving a runtime, build, development or verification dependency |

## Design and architecture

**Use when** a change adds a component, moves a boundary, changes dependency
direction, or proposes a structural refactor.

1. Read the project policy and any existing architecture decision for the
   affected area. Record the current responsibilities, public surface and
   callers from the actual code.
2. State the constraint that forces a decision: change cost, coupling, test
   seam, runtime dependency, or a planned requirement. If none exists, record
   "no change" and stop.
3. Compare the smallest viable option with the current structure and at most
   two alternatives. Name the cost of each: new indirection, migration, tests,
   and caller updates.
4. Choose one. Record what the component owns, what it hides, its public
   surface, and the direction of dependencies.
5. For a refactor, record the observable contract and a baseline check before
   editing. Preserve behavior unless the project requested a change.
6. Verify with the project's own checks. Name affected callers and the
   architecture check that applies, if any.

**Record:** constraint, options, decision, owned/hidden responsibilities,
public surface, dependency direction, affected callers, verification, residual
risk. Use the project's ADR format when the decision is durable; do not create
an ADR for a local change.

**Done when** the decision is traceable to code and a check, and no speculative
layer was added for a single implementation.

**Requirements:** [ENG-ARCH-01](requirements.md#eng-arch-01),
[ENG-DES-01](requirements.md#eng-des-01), [ENG-CON-01](requirements.md#eng-con-01),
[ENG-QUAL-01](requirements.md#eng-qual-01). Skill: [`reviewing-code-modularity-skill`](skills/reviewing-code-modularity-skill/SKILL.md).

## Test design

**Use when** behavior is added or changed, a defect is corrected, a check is
flaky, or coverage and isolation need a decision.

1. State the observable behavior and where its expected result comes from: a
   written contract, a specification, a hand-computed value, or an independent
   reference. Never copy the expectation from the implementation under test.
2. Select cases: normal, boundary, invalid input, and a regression for a
   corrected defect. Add property or invariant checks where they explore the
   input space better than examples.
3. Choose the narrowest level that observes the behavior. Limit mocks to real
   boundaries and say what each mock hides.
4. Control time, randomness, network, shared state and concurrency. Record what
   the isolation covers and what it does not.
5. Run the default suite. Confirm nonempty execution; explain any skip. Keep
   external, stochastic and performance runs as separate, explicit commands.
6. For a defect, show the new regression failing before the fix and passing
   after it. Save both outcomes.

**Record:** oracle basis, cases, level, isolation scope, command and version,
pass/fail/skip counts, regression before/after, residual gaps.

**Done when** expectations are independent, the suite runs deterministically,
and the evidence distinguishes what ran from what did not.

**Requirements:** [ENG-TEST-01](requirements.md#eng-test-01),
[ENG-CON-01](requirements.md#eng-con-01), [ENG-EVID-01](requirements.md#eng-evid-01),
[ENG-GUARD-01](requirements.md#eng-guard-01). Skill: [`systematic-debugging`](skills/systematic-debugging/SKILL.md).

## Dependency evaluation

**Use when** a change adds, replaces, upgrades or approves a dependency in any
scope.

1. Name the scope: runtime, development, build, or verification. Check what the
   project, its platform or its standard library already provides.
2. State the mode from policy (`reuse-first`, `balanced`, `minimal`,
   `stdlib-only`, or native policy) and the approval rule for this scope.
3. Compare the candidate with reuse and with doing without: maturity,
   maintenance activity, security record, license, transitive weight, API
   stability, portability, performance and total ownership cost.
4. For `stdlib-only` or `minimal`, record the concrete benefit that justifies
   the addition. For security or complex algorithms, prefer a vetted
   implementation over a local one.
5. Record the exact declaration, lock change, resolved transitives and the
   native check that will verify scope. Do not create a parallel dependency
   configuration.
6. Obtain the required human approval for the addition or exception, with
   content identity and scope.

**Record:** scope, mode, alternatives, cost comparison, license and security
notes, resolved changes, verification, approver and date.

**Done when** the declaration is owned by the native language tool, the lock or
manifest change is reviewed, and the approval covers the actual resolved set.

**Requirements:** [ENG-DEP-01](requirements.md#eng-dep-01),
[ENG-SEC-01](requirements.md#eng-sec-01), [ENG-EVID-01](requirements.md#eng-evid-01),
[ENG-GUARD-01](requirements.md#eng-guard-01).
