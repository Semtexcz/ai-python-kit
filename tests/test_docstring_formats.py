"""Real pydoclint behavior for each supported structured docstring format."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from tests.support import assert_stage, copier_copy, run, tool_env

pytestmark = pytest.mark.e2e

FORMATS = {
    "google": ("    name: Display name to greet.", "    nombre: Display name to greet."),
    "numpy": ("name : str", "nombre : str"),
    "sphinx": (":param name: Display name to greet.", ":param nombre: Display name to greet."),
}


def _project(tmp_path: Path, docstring_format: str) -> Path:
    project = copier_copy(
        tmp_path / docstring_format,
        quality="minimal",
        docstring_format=docstring_format,
        display_name=f"Docs {docstring_format}",
        distribution_name=f"docs-{docstring_format}",
        package=f"docs_{docstring_format}",
    )
    lock = run(["uv", "lock"], cwd=project, env=tool_env())
    assert lock.returncode == 0, lock.stdout + lock.stderr
    return project


def _check(project: Path) -> object:
    just = Path(sys.executable).parent / "just"
    return run(
        [
            just,
            "--justfile",
            ".ai-python/kit/justfile",
            "--working-directory",
            ".",
            "check",
        ],
        cwd=project,
        env=tool_env(),
    )


@pytest.mark.parametrize("docstring_format", sorted(FORMATS))
def test_wrong_argument_name_fails_structured_docstring_check(
    tmp_path: Path, docstring_format: str
) -> None:
    project = _project(tmp_path, docstring_format)
    positive = _check(project)
    assert positive.returncode == 0, positive.stdout + positive.stderr
    assert_stage(positive, "docs", "PASS")
    old, new = FORMATS[docstring_format]
    core = project / f"src/docs_{docstring_format}/core.py"
    text = core.read_text(encoding="utf-8")
    assert old in text
    core.write_text(text.replace(old, new, 1), encoding="utf-8")
    result = _check(project)
    assert result.returncode != 0
    assert_stage(result, "docs", "FAIL")
    assert "DOC" in result.stdout + result.stderr


def test_pep257_reports_the_structured_check_as_skipped(tmp_path: Path) -> None:
    project = _project(tmp_path, "pep257")
    result = _check(project)
    assert result.returncode == 0, result.stdout + result.stderr
    assert any(line.startswith("SKIP docs.pydoclint") for line in result.stdout.splitlines())


@pytest.mark.parametrize(
    ("relative", "old", "new", "diagnostic"),
    (
        (".ai-python/policy.toml", 'format = "google"', 'format = "pep257"', "ruff.toml"),
        (".ai-python/config/flake8.ini", "style = google", "style = numpy", "flake8.ini"),
    ),
)
def test_native_docstring_format_mismatch_fails(
    render, relative: str, old: str, new: str, diagnostic: str
) -> None:
    project = render()
    path = project / relative
    path.write_text(path.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    result = run(
        [sys.executable, ".ai-python/kit/adapter/ai_python_policy.py", "validate"], cwd=project
    )
    assert result.returncode == 1, result.stdout + result.stderr
    assert "docstring" in result.stderr and diagnostic in result.stderr


def test_custom_scope_controls_presence_instead_of_ruff(tmp_path: Path) -> None:
    project = _project(tmp_path, "google")
    path = project / ".ai-python/policy.toml"
    original = path.read_text(encoding="utf-8")
    path.write_text(
        original.replace('\nscope = "public"', '\nscope = "custom"').replace(
            "categories = []", 'categories = ["classes"]', 1
        ),
        encoding="utf-8",
    )
    core = project / "src/docs_google/core.py"
    source = core.read_text(encoding="utf-8")
    start = source.index('    """')
    end = source.index('    """\n', start + 7) + len('    """\n')
    core.write_text(source[:start] + source[end:], encoding="utf-8")
    passes = _check(project)
    assert passes.returncode == 0, passes.stdout + passes.stderr
    assert_stage(passes, "docs", "PASS")
    path.write_text(original, encoding="utf-8")
    fails = _check(project)
    assert fails.returncode != 0
    assert_stage(fails, "docs", "FAIL")
    assert "missing function docstring for 'greet'" in fails.stderr


def test_private_structured_docs_respect_policy_and_native_settings(tmp_path: Path) -> None:
    project = _project(tmp_path, "google")
    policy = project / ".ai-python/policy.toml"
    policy.write_text(
        policy.read_text(encoding="utf-8")
        .replace('\nscope = "public"', '\nscope = "all"')
        .replace('private_detail = "summary"', 'private_detail = "detailed"'),
        encoding="utf-8",
    )
    core = project / "src/docs_google/core.py"
    with core.open("a", encoding="utf-8") as file:
        file.write(
            "\n\ndef _helper(name: str) -> str:\n"
            '    """Return a name.\n\n'
            "    Args:\n        wrong: The name.\n\n"
            '    Returns:\n        The name.\n    """\n'
            "    return name\n"
        )
    fails_config = _check(project)
    assert_stage(fails_config, "config", "FAIL")
    assert "skip-checking-private-functions" in fails_config.stderr
    flake8 = project / ".ai-python/config/flake8.ini"
    flake8.write_text(
        flake8.read_text(encoding="utf-8").replace(
            "skip-checking-private-functions = True", "skip-checking-private-functions = False"
        ),
        encoding="utf-8",
    )
    fails_docs = _check(project)
    assert_stage(fails_docs, "docs", "FAIL")
    assert "DOC102" in fails_docs.stdout or "DOC103" in fails_docs.stdout
