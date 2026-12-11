# Engineering Kit

Language-neutral engineering requirements, short decision routes and three
Agent Skills, distributed as a static file tree through a Copier template.
Nothing in the installed payload executes and reading it requires no network
connection, runtime or additional installation.

**Contract format 1.** Read this page, then open only what your task needs.
Install, update and roll back from a reviewed commit or immutable tag with
native Copier 9.19.1 and Git in a disposable worktree, then promote only the
reviewed candidate commit with a checkpoint-bound fast-forward.
[adopt.md](adopt.md) holds the single authoritative procedure, its supported
preconditions and its safe-refusal contract. The installed tree is ordinary
static Markdown.

## Route

| Need | Open |
| --- | --- |
| The normative baseline | [requirements.md](requirements.md) |
| A concrete decision: design, tests, dependencies | [tasks.md](tasks.md) |
| Install, policy, exceptions, update, rollback | [adopt.md](adopt.md) |
| Where each borrowed file comes from and its terms | [SOURCES.md](SOURCES.md) · [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) |
| A bounded technical review or audit | [`skills/engineering-review`](skills/engineering-review/SKILL.md) |
| A structural or maintainability question | [`skills/reviewing-code-modularity-skill`](skills/reviewing-code-modularity-skill/SKILL.md) |
| Unexpected behavior or a flaky check | [`skills/systematic-debugging`](skills/systematic-debugging/SKILL.md) |

Mandatory obligations are all in [requirements.md](requirements.md). They are
reachable with zero skills activated, with no tool, runtime or network. Skills
add a technique or a review procedure; opening one grants no permission.

## How to apply a requirement

1. Read the project's `docs/engineering-policy.md` for the adopted choices and
   the native settings that realize them.
2. Open the requirement named by your task. Apply its obligation to the
   project's stated scope.
3. Use the project's own tools for the deterministic part. Record the semantic
   part as a review judgment with evidence, and route approvals to a named
   human owner.
4. Record what was actually run, with revision, command, tool version and
   outcome. Do not report an unexecuted check as passed.

The ten obligations cover architecture, design, dependencies, tests, quality,
contracts, security, review, agent guardrails and evidence. Each one states its
verification class: deterministic, semantic, human approval, or a hybrid.

## Boundaries

This export owns engineering obligations, decision routes, review criteria and
the three skills. It does not own source code, tests, CI, root instructions,
project policy, native tool settings, documentation conventions, planning
records, delivery orchestration or acceptance. A project's policy and native
configuration govern what actually executes.

Language kits realize the same obligations with their native tools. A project
may use this export with no language kit at all.

## Provenance and versions

Original kit material is MIT licensed; see [LICENSE](LICENSE). Redistributed
upstream files keep their own terms and are listed with exact revisions,
digests and adaptations in [SOURCES.md](SOURCES.md) and
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). `FORMAT` holds the export
contract version as a single integer. `MANIFEST.sha256` lists every installable
file except itself.

Verify an installed copy before relying on it:

```sh
cd .ai-engineering && sha256sum -c --strict --quiet MANIFEST.sha256
```

The expected digest of `MANIFEST.sha256` belongs in the consumer's adoption
record, outside this tree. [adopt.md](adopt.md) documents install, update,
rollback, conflict handling and offline use.
