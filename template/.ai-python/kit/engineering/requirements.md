# Engineering requirements

This file is the normative baseline of the export (contract format 1). Each
`ENG-*` heading below is one stable obligation. Requirement text is mandatory
for the scope the project adopts. Statements labelled **Recommendation** or
**Project choice** are not mandatory by themselves.

Verification classes: **D** deterministic (a native check or recorded command
can decide it), **S** semantic (technical judgment against cited evidence),
**H** human approval (a named person authorizes). **Hybrid** combines the named
modes and needs each one.

Read only the requirements named by your [task route](tasks.md) or review
scope. [Entry point](README.md) · [Policy, adoption and lifecycle](adopt.md) ·
[Provenance](SOURCES.md)

| ID | Obligation | Verification |
| --- | --- | --- |
| [ENG-ARCH-01](#eng-arch-01) | Responsibilities, boundaries and dependency direction | Hybrid D+S |
| [ENG-DES-01](#eng-des-01) | Component focus, encapsulation and abstraction discipline | Hybrid D+S |
| [ENG-DEP-01](#eng-dep-01) | Dependency scope, evaluation and approval | Hybrid D+S+H |
| [ENG-TEST-01](#eng-test-01) | Observable tests, independent oracles and isolation | Hybrid D+S |
| [ENG-QUAL-01](#eng-qual-01) | Readability, complexity and diagnostics | Hybrid D+S |
| [ENG-CON-01](#eng-con-01) | Interface contracts and consistency | Hybrid D+S |
| [ENG-SEC-01](#eng-sec-01) | Proportionate security controls | Hybrid D+S |
| [ENG-REV-01](#eng-rev-01) | Technical review and audit | S |
| [ENG-GUARD-01](#eng-guard-01) | Agent guardrails and honest gates | Hybrid D+S+H |
| [ENG-EVID-01](#eng-evid-01) | Evidence binding and truthful status | Hybrid D+S+H |

## ENG-ARCH-01

**Obligation — record and review architecture where it matters.** Record actual
responsibilities, public boundaries, and dependency direction when architecture
matters. Compare modular, layered, hexagonal, or a documented custom approach
against current complexity. Favor separation of concerns, cohesive components
and low coupling. Avoid circular dependencies. Prefer composition where it
simplifies collaboration. Review runtime, configuration, and indirect coupling
alongside any static graph. Reuse an existing ADR format when the decision
warrants a record.

**Project choice.** Which approach applies, which boundaries are public, and
which native dependency contract or architecture check realizes it. See
[policy choices](adopt.md#project-policy).

**Evidence.** Hybrid D+S. A native dependency or import contract supplies D
where the project configures one. The reviewer assesses proportionality,
dynamic dependencies and the fit between the record and the code. Threshold or
gate changes require authorized review. Route: [design and
architecture](tasks.md#design-and-architecture), [`reviewing-code-modularity-skill`](skills/reviewing-code-modularity-skill/SKILL.md).

## ENG-DES-01

**Obligation — keep design proportionate and behavior-preserving.** Keep
components focused and encapsulated. Apply relevant SOLID principles, KISS,
DRY, and YAGNI using concrete change cost and caller needs. Reuse real shared
behavior and avoid speculative abstraction or merging independently evolving
concerns. Prefer a functional core and isolated I/O or side effects where
appropriate. Assess a refactor against its observable contract, record the
baseline, and verify affected behavior.

**Recommendation.** Name the caller benefit that pays for new indirection.
Keep duplication when separation is cheaper than a wrong shared abstraction.

**Evidence.** Hybrid D+S. D covers behavior evidence before and after a
structural change. S covers designation judgment: focus, cohesion, coupling and
whether the abstraction is justified. Route: [design and
architecture](tasks.md#design-and-architecture), [`reviewing-code-modularity-skill`](skills/reviewing-code-modularity-skill/SKILL.md).

## ENG-DEP-01

**Obligation — evaluate dependencies per scope and record the decision.**
Review runtime, development, build, and verification dependencies separately.
Check existing project and platform capabilities first. Weigh maturity,
maintenance, security, license, transitive risk, API stability, portability,
performance, total ownership cost, and the risk of reimplementation. Record
applicable scope, material manifest and lock changes, and decision authority.
Use vetted implementations for security or complex algorithms. Give language
tools ownership of concrete declarations, packaging, lock and import checks.

**Project choice.** The approved mode per scope (`reuse-first`, `balanced`,
`minimal`, `stdlib-only`, or a native policy), the platform baseline, and the
approval rule. Record it in [project policy](adopt.md#project-policy), not in a
second configuration format.

**Evidence.** Hybrid D+S+H. D is the configured scope, lock and import check.
S is the evaluation and its reasoning. H is the required approval for additions
or exceptions. Route: [dependency
evaluation](tasks.md#dependency-evaluation).

## ENG-TEST-01

**Obligation — test observable behavior with independent expectations.** Design
observable tests with independent expected results. Include applicable normal,
boundary, invalid, and regression cases. A defect correction needs a regression
that demonstrates the prior failure. Select property-based tests and invariant
checks where they meaningfully explore the input space. Limit mocks to
boundaries and check meaningful coverage. Prevent flakes through deterministic
fixtures, controlled time and randomness, isolated mutable state, default
network isolation, and bounded synchronization for concurrency. Record what the
isolation mechanism covers. Keep deliberately external, stochastic, or
performance runs explicit and provide separate evidence. Assess viable nonempty
execution and explain legitimate skips.

**Project choice.** The oracle basis, selected categories, isolation boundaries,
coverage authority and the separate commands for specialized runs. Never derive
an expected result from the implementation under test.

**Evidence.** Hybrid D+S. D covers repeat runs, controls, coverage and nonempty
execution. S covers test quality: oracle independence, case selection,
isolation scope and regression discipline. Route: [test
design](tasks.md#test-design), [`systematic-debugging`](skills/systematic-debugging/SKILL.md).

## ENG-QUAL-01

**Obligation — keep the codebase readable and diagnoses actionable.** Review
names, readability, component size and focus, complexity, duplication, dead
code, configuration ownership, diagnostics, and observability. Keep failures
explicit and protect compatibility when a public contract warrants it.
Configure useful numeric thresholds through the owner of the actual metric.
Record the applicable scope, tradeoff, and debt or exception where warranted.

**Project choice.** Which native diagnostics run, their thresholds and scope,
and which qualitative expectations apply. One effective owner per setting.

**Evidence.** Hybrid D+S. D is configured diagnostics and their exit status. S
is judgment about naming, focus, dead code, compatibility and whether a
threshold measures what the project cares about.

## ENG-CON-01

**Obligation — state and preserve interface contracts.** State behavior, valid
ranges, errors, side effects, and applicable units, assumptions, limitations,
preconditions, postconditions, and invariants at the relevant interface. Use
language-appropriate types and boundary validation. Keep implementation,
interface documentation, and tests consistent when behavior changes. For
numeric results, disclose relevant precision or range limits and justify a
comparison tolerance independently of observed output. Use a project's existing
documentation format.

**Project choice.** Visibility and detail per audience, the native type and
documentation mechanism, and where contracts are recorded. Docs Kit owns
document-engineering conventions; this requirement owns technical content.

**Evidence.** Hybrid D+S. D covers type, consistency and contract checks. S
covers factual review of stated behavior, units, side effects and tolerances.

## ENG-SEC-01

**Obligation — apply proportionate security controls.** Review assets and trust
boundaries, validate inputs, use secure defaults and least privilege, handle
secrets safely, assess dependency risk, and handle failure with useful redacted
diagnostics. Choose controls proportionate to exposure and record limitations of
scanner or advisory evidence. Use the local technical review criteria for
general security work.

**Recommendation.** Start from the exposure and data the change touches. State
what a scanner did not cover rather than treating a clean run as coverage.

**Evidence.** Hybrid D+S. D is applicable scanner, secret, input and advisory
checks with their scope. S is design review of boundaries, defaults, privilege,
redaction and residual risk. Reference material: [review criteria](skills/engineering-review/references/review-criteria.md).

## ENG-REV-01

**Obligation — review the real change or audit a named scope.** Review actual
implementation, test changes, effective configuration and evidence against
correctness, architecture, simplicity, maintainability, testing, contracts,
dependency choices, security, and documentation accuracy. Use a diff for change
review or a named repository scope and sample for a technical audit of recurring
risk, gate coverage and exceptions. Report severity, location, breached
requirement, basis, impact, and proportionate remedy. Distinguish observed
violations, recommendations, approved exceptions, and unknowns. Read existing
evidence before commissioning more checks.

**Boundary.** Verification is S: technical judgment. Review routing, repair,
planning approval, and product acceptance follow their own authorities. This
requirement does not authorize edits, merges or releases.

**Evidence.** S. One review record with scope, revision, criteria, findings and
unknowns. Route: [`engineering-review`](skills/engineering-review/SKILL.md).

## ENG-GUARD-01

**Obligation — agents preserve tests, gates and honest evidence.** Agents must
preserve tests and quality gates. They must never:

- weaken tests to conceal incorrect implementations;
- weaken or disable checks without approval;
- hide errors, failures, or flakes;
- duplicate existing functionality needlessly;
- introduce speculative abstractions or unauthorized dependencies;
- violate approved architecture;
- create filler documentation;
- derive expected results from the implementation under test;
- inflate coverage with low-value tests;
- claim verification without execution evidence;
- approve their own exceptions.

**Project choice.** Execution permissions stay with the project. Language kits
own suppression syntax and native waivers. Written instructions provide
behavioral guidance; they confer no execution or approval authority.

**Evidence.** Hybrid D+S+H. D: native gates detect some violations. S: review
detects intent, concealment and filler. H: a named approver authorizes any
waiver, and an agent cannot authorize its own.

## ENG-EVID-01

**Obligation — bind every claim to its exact conditions.** Bind a claim to the
exact revision or worktree, dirty status, adopted versions, scope, commands and
tool versions, exit and outcomes, relevant results, exceptions, and gaps. Use
**passed**, **failed**, **skipped** with a reason, and **not executed**. In local
review, capture enough diff identity to replay a worktree result. Delivery
integration can require a particular commit. Approval records must identify
applicable content and scope.

**Rules.** Absent output is not a pass. A skipped or unexecuted check is
reported as such. A semantic judgment names its reviewer and basis. An approval
names the approver, the content identity and the scope it covers.

**Evidence.** Hybrid D+S+H. D covers measurable results, identities and hashes.
S covers interpretation and gap disclosure. H covers authenticity of approval.
Template: [evidence record](adopt.md#evidence-record).
