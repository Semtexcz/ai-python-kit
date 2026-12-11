# Technical review criteria

Adapted from Google Engineering Practices: *The Standard of Code Review* and
*What to look for in a code review*, revision
`3bb3ec25b3b0199f4940b1aa75f0ac5c5753301c`
(<https://google.github.io/eng-practices/>), © Google, licensed
[CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).

**Changes from the original.** Reduced to technical criteria. Google-specific
change-list workflow, style-guide authority, emergency routing, reviewer-speed
advice, mentoring process and internal links were removed. "CL" is replaced by
"change". Sections were condensed and reordered for standalone use. No new
criteria were added except where a parenthetical names a language-neutral
concern already implied by the source.

## Standard

The purpose of review is to keep the codebase healthy over time while letting
work make progress. Favor approving a change once it definitely improves the
health of the system, even if it is not perfect. There is no perfect code, only
better code. Do not require polish on unimportant points; prefix optional
suggestions with "Nit:".

Nothing here justifies accepting a change that definitely worsens the system.

Technical facts and data overrule opinions and personal preferences. Software
design is almost never a pure style question; weigh it on underlying
principles. If the author shows that several approaches are equally valid,
accept their preference. Otherwise the standard principles of software design
decide. If no other rule applies, consistency with the surrounding code is
acceptable as long as it does not worsen code health.

Resolve disagreement by consensus on these criteria, then escalate to the
project's technical owner. Do not let a change stall unresolved.

## Criteria

**Design.** Do the interactions of the parts make sense? Does the change belong
here rather than in a shared library? Does it integrate with the rest of the
system? Is this the right time to add it? Check that the recorded architecture
decision matches what the code does.

**Functionality.** Does the change do what was intended, and is that intent good
for the people who use the code, both end users and later maintainers? Think
about edge cases, invalid input, concurrency and user-visible behavior. Prefer
observing behavior over reading it when the change is user-facing.

**Complexity.** Is any part more complex than necessary at line, function,
module or system level? "Too complex" means a reader cannot understand it
quickly, or a maintainer is likely to introduce defects when changing it. Watch
for over-engineering: generality or features that no current requirement needs.

**Tests.** Are tests present and appropriate for the change? Are they correct,
sensible and useful? Will they fail when the code is wrong? Do they assert
meaningful behavior rather than the implementation's current output? Are they
maintainable, and are specialized or external runs separated and explicit?

**Naming and comments.** Do names communicate what the item is or does? Do
comments explain why rather than what, and are they accurate? Is unclear code
made simpler instead of documented?

**Documentation.** If the change affects how users build, test, interact with
or release the code, is the associated documentation updated? Are interface
contracts, units, errors and side effects still accurate?

**Consistency and context.** Read enough surrounding code to judge the change in
context. Check affected callers. Does the change improve or degrade overall
system health? Do not accept small, avoidable increases in complexity.

**Safety.** For security, concurrency, privacy, accessibility or
internationalization concerns, ensure a reviewer qualified for that aspect has
covered it. Note explicitly which parts and aspects you reviewed, and which you
did not.

**Good things.** Say what was done well. Recognition is part of improving a
codebase and costs one sentence.
