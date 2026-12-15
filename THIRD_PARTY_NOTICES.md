# Third-party notices

The kit's own release license is a maintainer decision and is not set by M1/M2.

## AI Software Engineering Kit

The [complete v0.1.0 export](template/.ai-python/kit/engineering/README.md)
ships at `template/.ai-python/kit/engineering/`. Original material is MIT.
The export retains the [license](template/.ai-python/kit/engineering/LICENSE),
[provenance](template/.ai-python/kit/engineering/SOURCES.md) and
[notices and upstream terms](template/.ai-python/kit/engineering/THIRD_PARTY_NOTICES.md),
including MIT and CC BY 3.0 material. See the [approved snapshot identity](docs/architecture/m2.5-migration-plan.md).

## Vendored Agent Skill

`template/.ai-python/kit/skills/modern-python/` contains an unmodified snapshot of the Trail of Bits `modern-python` skill at commit `149d7b21f4067765b82e67029730b42d228ef4b4`.

- License: Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)
- License text: `template/.ai-python/kit/skills/modern-python/LICENSE`
- Attribution and upstream URL: `template/.ai-python/kit/skills/modern-python/NOTICE.md`
- File hashes: `template/.ai-python/kit/upstream-skills.toml`

## Referenced Agent Skills

Nathan Gage's `python-pytest`, `python-best-practices`, and `python-async-best-practices` skills are referenced by pinned URL and commit. They are not redistributed because the repository states MIT without a copyright and permission notice suitable for redistribution. See `template/.ai-python/kit/upstream-skills.toml` and `docs/skills.md`.

## Tools

Selected tools retain their upstream licenses and notices. Pins, sources, and license identifiers are recorded in [toolchain evidence](docs/reference/toolchain.md). No upstream tool source is vendored in this repository.
