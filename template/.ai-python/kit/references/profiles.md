# Python profile guidance

Use the profiles selected in project-owned `.ai-python/policy.toml`.
Initialization seeds a project guide for the selected profiles. Adopted projects
can apply this reference directly and keep their own detailed notes.

## Library

Treat exported names in the configured root package and literal `__all__`
entries as public API. Additive changes need behavioral tests. Incompatible
changes need an explicit review decision and migration note.

## Command line

Keep argument parsing at the boundary. Return meaningful exit codes: `0`
for success, `2` for the parser's usage error, and failure status for
unexpected failures. Test valid and invalid input and the installed console
entry point.

## Scientific computing

Use the [scientific computing reference](scientific.md) for interfaces,
numerical methods and test evidence. The profile recommends NumPy-style
docstrings. The project selects the effective format.

## Backend and API

Keep process, database and network boundaries explicit. Validate request data
before use, keep transactions scoped and make failure behavior visible.
Framework selection stays with the project.

## Desktop application

Keep presentation and event-loop code at the boundary. Keep unbounded work
off the event loop. Inject clocks, filesystem access and external services
where they affect behavior. Toolkit selection stays with the project.

## Automation

Specify inputs, outputs, configuration and failure modes. Prefer idempotent
operations with narrow side effects. Test repeated execution and partial failure
where relevant.

## Data processing

Define the input schema and validation rules before transformation. Keep
transformations deterministic and test representative, boundary and invalid
records. Record ordering and type assumptions that affect results.
