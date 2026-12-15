# Kit-managed files

This directory is owned by the AI Python Kit and changes through reviewed Copier updates.

- `justfile` is the unified verification recipe.
- `adapter/ai_python_policy.py` is the narrow read-only policy adapter.
- [Engineering Kit](engineering/README.md) provides the approved static engineering requirements, task cards and shared skills.
- [Python references](references/engineering-policy.md) cover native policy, review, evidence, exceptions and upstream Python guidance.
- `skills/` contains the canonical Agent Skills.
- `bootstrap/` contains initialization and adoption review material.
- `upstream-skills.toml` records upstream provenance and file hashes.

Do not edit kit-managed files for project-specific behavior. Use `.ai-python/policy.toml`, `.ai-python/config/`, `AGENTS.md`, source, tests, and CI for project-owned choices.

## Licensing

The [MIT license](LICENSE) applies to original AI Python Kit materials, including
the initial Python Kit scaffold. Keep the copyright and permission notice with
redistributed copies of those materials. See the [third-party notices](THIRD_PARTY_NOTICES.md)
for the terms and attribution that accompany the bundled works. The consumer
maintainer chooses the license for their own material.

## Engineering snapshot

This copy is the format 1 export from
[AI Software Engineering Kit v0.1.0 at ed89d996634d135ffe1e6943c1ddca9e000601ca](https://github.com/Semtexcz/ai-software-engineering-kit/tree/ed89d996634d135ffe1e6943c1ddca9e000601ca/template/.ai-engineering).
The approved manifest SHA-256 is
`d33a7edc0066ad0a0fe865fbccd059fd46329ccd10e59b16c0da88252dcdba97`.
The local copy contains its [license](engineering/LICENSE),
[provenance](engineering/SOURCES.md) and [notices](engineering/THIRD_PARTY_NOTICES.md).

Use the shared requirements and task cards locally. The embedded adoption and
lifecycle documentation describes the standalone Engineering Kit. For this
installation use the Python Kit's Copier lineage and reviewed update
procedure. The Python Kit maintainer approves refreshes of the complete
snapshot from a reviewed Engineering Kit release.

## Commands

```sh
just --justfile .ai-python/kit/justfile --working-directory . validate
just --justfile .ai-python/kit/justfile --working-directory . check
just --justfile .ai-python/kit/justfile --working-directory . check online
```

The default check is offline and deterministic. `check online` adds live dependency vulnerability data. See `references/evidence.md` for the reporting contract.

## Skill discovery

Open any workflow manually when host discovery is unavailable. Python workflow
entries live in `skills/<name>/SKILL.md`. Optional shared workflows live in
[engineering/skills/](engineering/skills/), including
[engineering-review](engineering/skills/engineering-review/SKILL.md),
[reviewing-code-modularity-skill](engineering/skills/reviewing-code-modularity-skill/SKILL.md),
and [systematic-debugging](engineering/skills/systematic-debugging/SKILL.md).
Read the [shared requirements](engineering/requirements.md) and
[Python policy map](references/engineering-policy.md) regardless of skill
activation.

For automatic discovery, register a single directory per skill name. The
embedded Engineering Kit is the default route for Python projects. If a
standalone Engineering Kit also exists, require identical format, manifest,
paths, file types, modes and bytes. Choose one active shared route and one
discovery location per shared name. Pause activation on divergence or a
duplicate discovery name until the maintainer resolves it. Review local links
when changing the active route.
