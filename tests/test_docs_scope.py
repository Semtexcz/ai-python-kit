"""Maintainer-only Docs Kit adoption and deterministic documentation scope."""

from __future__ import annotations

from pathlib import Path

import yaml

from tests.support import KIT_ROOT

DOCS_KIT_COMMIT = "bb5bd5767bde0688010c6987536ab6264a0e6c46"
ROOT_DOCUMENTS = (
    "README.md",
    "AGENTS.md",
    "PROJECT_INTENT.md",
    "THIRD_PARTY_NOTICES.md",
)
EXCLUDED_TOP_LEVEL = {
    "template",
    ".git",
    ".venv",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    "dist",
    "build",
}


def _globs(arguments: list[str]) -> list[str]:
    result: list[str] = []
    skip_config = False
    for argument in arguments:
        if argument == "--config":
            skip_config = True
            continue
        if skip_config:
            skip_config = False
            continue
        if argument.startswith("--"):
            continue
        result.append(argument)
    return result


def _in_scope(relative: str, pattern: str) -> bool:
    suffix = "/**/*.md"
    if pattern.endswith(suffix):
        prefix = pattern[: -len(suffix)] + "/"
        return relative.startswith(prefix) and relative.endswith(".md")
    return relative == pattern


def _project_markdown() -> list[str]:
    paths = []
    for path in KIT_ROOT.rglob("*.md"):
        relative = path.relative_to(KIT_ROOT)
        if relative.parts[0] in EXCLUDED_TOP_LEVEL:
            continue
        if any(
            part in {".venv", "__pycache__", ".mypy_cache", ".pytest_cache", ".ruff_cache"}
            for part in relative.parts
        ):
            continue
        paths.append(relative.as_posix())
    return sorted(paths)


def test_docs_kit_is_pinned_at_docs_root_and_maintainer_only() -> None:
    answers = yaml.safe_load(
        (KIT_ROOT / ".copier-answers.ai-docs-kit.yml").read_text(encoding="utf-8")
    )
    assert answers["docs_dir"] == "docs"
    assert DOCS_KIT_COMMIT.startswith(answers["_commit"])
    template_files = [
        path.relative_to(KIT_ROOT / "template").as_posix()
        for path in (KIT_ROOT / "template").rglob("*")
    ]
    assert not any(
        path == ".ai-docs"
        or path.startswith(".ai-docs/")
        or path == ".copier-answers.ai-docs-kit.yml"
        for path in template_files
    )
    assert (KIT_ROOT / ".ai-docs/skills/README.md").is_file()
    agents = (KIT_ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert ".ai-docs/skills/README.md" in agents
    assert "docs-review" in agents and "docs-write" in agents and "docs-discover" in agents


def test_docs_checks_cover_every_project_owned_markdown_file() -> None:
    config = yaml.safe_load(
        (KIT_ROOT / ".ai-docs/pre-commit-config.yaml").read_text(encoding="utf-8")
    )
    hooks = {hook["id"]: _globs(hook["args"]) for repo in config["repos"] for hook in repo["hooks"]}
    assert set(hooks) == {"markdownlint-cli2", "lychee-system"}
    markdown_globs = hooks["markdownlint-cli2"]
    assert hooks["lychee-system"] == markdown_globs
    needed = {".ai-docs/**/*.md", "docs/**/*.md", *ROOT_DOCUMENTS}
    assert needed <= set(markdown_globs)
    missing = [
        relative
        for relative in _project_markdown()
        if not any(_in_scope(relative, pattern) for pattern in markdown_globs)
    ]
    assert not missing, (
        "Project Markdown is outside the documentation checks; add explicit hook arguments "
        f"or justify an exclusion in .ai-docs/project.md: {missing}"
    )
    assert (KIT_ROOT / "template/.ai-python/kit/README.md").is_file()
    assert "template/" not in " ".join(markdown_globs)


def test_maintainer_ci_runs_the_pinned_docs_checks() -> None:
    workflow = yaml.safe_load(
        (KIT_ROOT / ".github/workflows/maintainer.yml").read_text(encoding="utf-8")
    )
    job = workflow["jobs"]["documentation"]
    steps = job["steps"]
    verify = workflow["jobs"]["verify"]
    assert (
        workflow["env"]["CANDIDATE_SHA"]
        == "${{ github.event.pull_request.head.sha || github.sha }}"
    )
    for job_steps in (steps, verify["steps"]):
        checkout = next(
            step for step in job_steps if step.get("uses", "").startswith("actions/checkout@")
        )
        assert checkout["with"]["ref"] == "${{ env.CANDIDATE_SHA }}"
        assert any(
            'test "$(git rev-parse HEAD)" = "$CANDIDATE_SHA"' in step.get("run", "")
            for step in job_steps
        )
    text = "\n".join(step.get("run", "") for step in steps)
    env_text = "\n".join(str(value) for step in steps for value in step.get("env", {}).values())
    assert "pre-commit==4.7.0" in text
    assert "pre-commit run --config .ai-docs/pre-commit-config.yaml --all-files" in text
    assert "0.24.2" in env_text
    assert "1f4e0ef7f6554a6ed33dd7ac144fb2e1bbed98598e7af973042fc5cd43951c9a" in env_text
    assert any(
        step.get("uses", "").startswith("actions/setup-node@")
        and step["with"]["node-version"] == "24"
        for step in steps
    )
    assert any(
        step.get("uses", "").startswith("actions/setup-python@")
        and step["with"]["python-version"] == "3.12.16"
        for step in steps
    )
    assert (KIT_ROOT / "justfile").read_text(encoding="utf-8").find("docs-check:") >= 0
    assert Path(KIT_ROOT / "docs/README.md").is_file()
