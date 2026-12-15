set shell := ["bash", "-euo", "pipefail", "-c"]

default:
    @just --list

# Deterministic kit checks without rendered-project or network tests.
check:
    uv run --locked ruff format --check tests template/.ai-python/kit/adapter
    uv run --locked ruff check tests template/.ai-python/kit/adapter
    uv run --locked mypy template/.ai-python/kit/adapter
    uv run --locked pytest -m "not e2e and not network"

# Full local suite including rendered projects and live advisory checks.
check-all:
    uv run --locked ruff format --check tests template/.ai-python/kit/adapter
    uv run --locked ruff check tests template/.ai-python/kit/adapter
    uv run --locked mypy template/.ai-python/kit/adapter
    uv run --locked pytest

# Documentation Markdown lint and local-link checks for project-owned files.
docs-check:
    pre-commit run --config .ai-docs/pre-commit-config.yaml --all-files

# Warm the cache from a committed render and the dependency-selection fixture.
provision-rendered-tests:
    #!/usr/bin/env bash
    set -euo pipefail
    scratch="$(mktemp -d)"
    trap 'rm -rf -- "${scratch}"' EXIT
    uv run --locked --no-sync copier copy --defaults --vcs-ref "$(git rev-parse HEAD)" . "${scratch}/project"
    # Warm lock metadata for the historical >=3.12 lifecycle fixture as well.
    uv run --locked --no-sync copier copy --defaults --vcs-ref "$(git rev-parse HEAD)" \
        -d python_minimum=3.12 -d "python_version=$(<"${scratch}/project/.python-version")" \
        . "${scratch}/baseline-project"
    uv run --locked --no-sync python - "${scratch}/project" <<'PY'
    import sys
    from pathlib import Path

    from tests.test_dependency_provisioning import select_fixture_dependencies

    select_fixture_dependencies(Path(sys.argv[1]))
    PY
    (
        cd "${scratch}/project"
        uv lock
        {{ quote(just_executable()) }} --justfile .ai-python/kit/justfile --working-directory . provision
        # The dependency-mutation tests exercise these exact releases.
        uv pip install --target "${scratch}/fixtures" requests==2.34.2 typing-extensions==4.16.0
    )
    (
        cd "${scratch}/baseline-project"
        UV_PYTHON="$(uv python find "$(<"${scratch}/project/.python-version")")" uv lock
    )

# Validate every shipped skill with the pinned reference validator.
validate-skills:
    #!/usr/bin/env bash
    set -euo pipefail
    validated=0
    for skill in template/.ai-python/kit/{skills,engineering/skills}/*/; do
        if [[ -f "${skill}SKILL.md" ]]; then
            skills-ref validate "${skill}"
            (( validated += 1 ))
        fi
    done
    if (( validated == 0 )); then
        echo "error: no shipped skills found" >&2
        exit 1
    fi
