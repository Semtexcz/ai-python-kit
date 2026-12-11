---
name: engineering-review
description: Review a change or audit a bounded repository scope against adopted engineering requirements, project policy, actual tests and recorded evidence. Use for diff review, technical audits, gate coverage and exception checks. Exclude repair, delivery acceptance and release approval.
license: MIT
metadata:
  author: AI Software Engineering Kit
  version: "1.0"
---

# Engineering review

Assess what is actually there. The output is a review record, not an edit, a
merge, an approval or a delivery decision.

## Read first

1. The consumer's `AGENTS.md` route and `docs/engineering-policy.md`.
2. The named requirements in `../../requirements.md`. Do not review against
   remembered versions of the obligations.
3. The existing evidence: diff, test output, gate logs, prior findings and
   exception records. Read what already exists before commissioning new checks.
4. [`references/review-criteria.md`](references/review-criteria.md) for the
   technical lens.

## Establish scope

**Change review:** fix the base and head (commit, branch or supplied diff).
Confirm the diff is the change under review and is not empty; an unavailable
diff is a coverage gap, not a clean result. Note dirty worktree state and any
uncommitted paths, because they are part of what you inspected.

**Audit:** name the repository scope, the sample and how it was selected, and
the risk being examined: recurring defects, gate coverage, exception health, or
a specific subsystem. Sampling is a stated limitation.

Separate problems the change introduced or worsened from existing debt.

## Procedure

1. Read every changed hunk and enough surrounding code to judge it. Trace
   affected callers and interfaces for changed behavior.
2. Compare the change with the effective configuration, not with a description
   of it. Confirm that claims about tests, gates and policy match the files.
3. Check each applicable requirement and record the specific evidence for it.
   Applicable means the project's policy adopted it for this scope; do not
   invent obligations.
4. Verify evidence against `../../requirements.md#eng-evid-01`: revision,
   dirty status, scope, commands, tool versions, exit codes, statuses and gaps.
   A pass without a command or an exit code is unverified. A skipped check is
   not a pass.
5. Re-run a cheap, deterministic check when its recorded result is missing,
   stale or inconsistent with the content. Do not re-run expensive checks
   without saying why.
6. For an audit, look for the same finding recurring, gates that cannot fail,
   checks with no owner, exceptions that expired or do not match the code, and
   scope that no check covers.
7. Stop when the scope is covered or the remaining gaps are stated. Expand only
   to resolve a named uncertainty.

## Findings

Report each finding with:

- **Severity**: blocking, material, minor, or note.
- **Location**: path and line, symbol, or record id.
- **Requirement**: the `ENG-*` id and the breached clause.
- **Basis**: observed code, command output, or a cited decision. Mark inference
  as inference.
- **Impact**: what breaks or becomes harder, for whom.
- **Remedy**: the smallest proportionate action.

Label each item as one of: **violation**, **recommendation**, **approved
exception**, **unknown**. An exception is approved only if a named human
approver, exact content identity, scope and expiry are present. A waiver that
fails those checks is a violation, not an exception.

Zero findings is a valid outcome when the scope and evidence support it. State
the coverage.

## Boundaries

- Do not edit the reviewed code, tests, gates or policy. Repair is a separate,
  authorized task.
- Do not orchestrate reviewers, dispatch subagents, schedule rework or accept
  delivery. Those belong to the project and its delivery integration.
- For a deep structural redesign, hand the finding to
  [`reviewing-code-modularity-skill`](../reviewing-code-modularity-skill/SKILL.md);
  do not re-derive its procedure here.
- Do not approve an exception, merge, release or your own finding.
- Do not claim a check ran when it did not, and do not treat a passing native
  gate as proof of a semantic property.

## Output

One review record:

```markdown
- Scope: <change base..head | audit paths and sample>
- Revision: <commit(s)>; worktree <clean | listed paths>
- Adopted: export format 1, policy <link>
- Requirements applied: <ids>
- Checks read: <command/result ids>; checks run: <command → exit code>
- Findings: <severity, location, requirement, basis, impact, remedy, label>
- Coverage gaps and unknowns: <...>
- Reviewer: <name or agent>; date: <date>
```

Route acceptance, waiver approval and any product decision to the project's
named authority.
