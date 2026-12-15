"""Policy and native-reference validation on rendered projects."""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from tests.support import ADAPTER_PATH, run


def _replace(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, f"missing fixture text: {old}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def _validate(project: Path) -> object:
    return run(
        [
            sys.executable,
            ADAPTER_PATH,
            "--root",
            project,
            "--today",
            "2026-11-24",
            "validate",
        ],
        cwd=project,
    )


def _remove_agents(project: Path) -> str:
    (project / "AGENTS.md").unlink()
    return "missing root AGENTS.md"


def _remove_agents_command(project: Path) -> str:
    _replace(project / "AGENTS.md", ".ai-python/kit/justfile", "some other command")
    return "AGENTS.md must reference"


def _remove_native_config(project: Path) -> str:
    (project / ".ai-python/config/coverage.ini").unlink()
    return "missing native config"


def _duplicate_root_ruff(project: Path) -> str:
    (project / "ruff.toml").write_text("line-length = 90\n", encoding="utf-8")
    return "duplicate native configuration 'ruff.toml'"


def _duplicate_tool_mypy(project: Path) -> str:
    with (project / "pyproject.toml").open("a", encoding="utf-8") as handle:
        handle.write("\n[tool.mypy]\nstrict = false\n")
    return "duplicate [tool.mypy]"


def _flat_with_two_children(project: Path) -> str:
    (project / "src/example/extra.py").write_text('"""Extra."""\n', encoding="utf-8")
    return "flat graph is invalid"


def _empty_profiles(project: Path) -> str:
    _replace(project / ".ai-python/policy.toml", 'profiles = ["library"]', "profiles = []")
    return "profiles must not be empty"


def _unknown_key(project: Path) -> str:
    _replace(
        project / ".ai-python/policy.toml",
        "schema = 1",
        "schema = 1\nunknown_key = 1",
    )
    return "unknown keys"


def _bad_source_path(project: Path) -> str:
    _replace(
        project / ".ai-python/policy.toml",
        'source = ["src"]',
        'source = ["../src"]',
    )
    return "not a real repository path"


def _bad_package(project: Path) -> str:
    _replace(project / ".ai-python/policy.toml", 'package = "example"', 'package = "Bad-Package"')
    return "dotted Python identifier"


def _missing_architecture_reference(project: Path) -> str:
    _replace(
        project / ".ai-python/policy.toml",
        'reference = "docs/architecture.md"',
        'reference = "docs/missing.md"',
    )
    return "architecture.reference"


def _contracts_without_contract(project: Path) -> str:
    _replace(
        project / ".ai-python/policy.toml",
        'graph = "flat"',
        'graph = "contracts"',
    )
    (project / ".ai-python/config/importlinter.ini").write_text(
        "[importlinter]\nroot_package = example\n", encoding="utf-8"
    )
    return "contract mode requires at least one contract"


def _custom_docstrings_without_categories(project: Path) -> str:
    _replace(
        project / ".ai-python/policy.toml",
        'scope = "public"',
        'scope = "custom"',
    )
    return "categories must not be empty"


def _empty_test_categories(project: Path) -> str:
    _replace(
        project / ".ai-python/policy.toml",
        'categories = ["unit", "regression"]',
        "categories = []",
    )
    return "categories must not be empty"


def _bad_architecture_granularity(project: Path) -> str:
    _replace(
        project / ".ai-python/policy.toml",
        'granularity = "module"',
        'granularity = "file"',
    )
    return "granularity must be module or package"


def _unknown_architecture_metric_key(project: Path) -> str:
    _replace(
        project / ".ai-python/policy.toml",
        'granularity = "module"',
        'granularity = "module"\nunknown_metric = true',
    )
    return "unknown_metric"


def _missing_architecture_baseline(project: Path) -> str:
    _replace(
        project / ".ai-python/policy.toml",
        'granularity = "module"',
        'granularity = "module"\nbaseline = "docs/missing-baseline.json"',
    )
    return "architecture.metrics.baseline 'docs/missing-baseline.json' is not a file"


def _architecture_baseline_in_evidence(project: Path) -> str:
    evidence = project / ".ai-python/evidence/architecture.json"
    evidence.parent.mkdir(parents=True, exist_ok=True)
    evidence.write_text("{}", encoding="utf-8")
    _replace(
        project / ".ai-python/policy.toml",
        'granularity = "module"',
        'granularity = "module"\nbaseline = ".ai-python/evidence/architecture.json"',
    )
    return "must be outside generated evidence path '.ai-python/evidence'"


def _ratchet_without_architecture_baseline(project: Path) -> str:
    _replace(
        project / ".ai-python/policy.toml",
        'granularity = "module"',
        'granularity = "module"\nratchet = true',
    )
    return "ratchet requires baseline"


def _bad_review_threshold(project: Path) -> str:
    _replace(project / ".ai-python/policy.toml", "function_lines = 60", "function_lines = 0")
    return "positive integer"


def _unsupported_profile(project: Path) -> str:
    _replace(
        project / ".ai-python/policy.toml",
        'profiles = ["library"]',
        'profiles = ["library", "quantum"]',
    )
    return "unsupported profiles"


def _bad_quality(project: Path) -> str:
    _replace(project / ".ai-python/policy.toml", 'quality = "standard"', 'quality = "maximum"')
    return "quality must be"


def _incompatible_schema(project: Path) -> str:
    _replace(project / ".ai-python/policy.toml", "schema = 1", "schema = 2")
    return "schema must be 1"


def _missing_answers_file(project: Path) -> str:
    (project / ".copier-answers.ai-python-kit.yml").unlink()
    return "lineage file"


def _expired_exception(project: Path) -> str:
    with (project / ".ai-python/policy.toml").open("a", encoding="utf-8") as handle:
        handle.write(
            """
[[exceptions]]
id = "old"
rule = "ruff.C901"
target = "src/example/core.py:greet"
reason = "Old baseline."
owner = "team"
approved_by = "maintainer"
approved_on = "2025-01-01"
expires_on = "2025-12-31"
approval_ref = "https://example.invalid/1"
baseline = 15
"""
        )
    return "expired on"


def _bad_module_hard_limit(project: Path) -> str:
    _replace(project / ".ai-python/policy.toml", "module_hard_lines = 600", "module_hard_lines = 0")
    return "[review].module_hard_lines must be a positive integer"


def _hard_limit_below_trigger(project: Path) -> str:
    _replace(
        project / ".ai-python/policy.toml", "function_hard_lines = 100", "function_hard_lines = 40"
    )
    return "function_hard_lines must be at least function_lines"


def _optional_hard_limit_below_trigger(project: Path) -> str:
    _replace(
        project / ".ai-python/policy.toml",
        "cognitive_complexity = 10",
        "cognitive_complexity = 10\ncognitive_complexity_hard = 5",
    )
    return "cognitive_complexity_hard must be at least cognitive_complexity"


def _malformed_metric_baseline(project: Path) -> str:
    with (project / ".ai-python/policy.toml").open("a", encoding="utf-8") as handle:
        handle.write(
            """
[[exceptions]]
id = "metric-baseline"
rule = "metric.function_lines"
target = "src/example/core.py:greet"
reason = "Legacy baseline."
owner = "team"
approved_by = "maintainer"
approved_on = "2026-11-20"
expires_on = "2027-11-20"
approval_ref = "https://example.invalid/1"
baseline = 0
"""
        )
    return "'baseline' must be a positive integer"


def _function_path_only_exception(project: Path) -> str:
    with (project / ".ai-python/policy.toml").open("a", encoding="utf-8") as handle:
        handle.write(
            """
[[exceptions]]
id = "function-path-only"
rule = "metric.function_lines"
target = "src/example/core.py"
reason = "Legacy function baseline."
owner = "team"
approved_by = "maintainer"
approved_on = "2026-11-20"
expires_on = "2027-11-20"
approval_ref = "https://example.invalid/1"
baseline = 103
"""
        )
    return "rule 'metric.function_lines' requires an exact path:symbol target"


def _module_symbol_exception(project: Path) -> str:
    with (project / ".ai-python/policy.toml").open("a", encoding="utf-8") as handle:
        handle.write(
            """
[[exceptions]]
id = "module-symbol"
rule = "metric.module_lines"
target = "src/example/core.py:core"
reason = "Legacy module baseline."
owner = "team"
approved_by = "maintainer"
approved_on = "2026-11-20"
expires_on = "2027-11-20"
approval_ref = "https://example.invalid/1"
baseline = 601
"""
        )
    return "rule 'metric.module_lines' requires an exact path target without a symbol"


def _architecture_exception_without_baseline(project: Path) -> str:
    with (project / ".ai-python/policy.toml").open("a", encoding="utf-8") as handle:
        handle.write(
            """
[[exceptions]]
id = "arch-no-baseline"
rule = "architecture.fan_out"
target = "example.core"
reason = "Legacy architecture baseline."
owner = "team"
approved_by = "maintainer"
approved_on = "2026-11-20"
expires_on = "2027-11-20"
approval_ref = "https://example.invalid/1"
"""
        )
    return "metric rule 'architecture.fan_out' requires 'baseline'"


def _metric_exception_without_baseline(project: Path) -> str:
    with (project / ".ai-python/policy.toml").open("a", encoding="utf-8") as handle:
        handle.write(
            """
[[exceptions]]
id = "metric-no-baseline"
rule = "metric.module_lines"
target = "src/example/core.py"
reason = "Legacy baseline."
owner = "team"
approved_by = "maintainer"
approved_on = "2026-11-20"
expires_on = "2027-11-20"
approval_ref = "https://example.invalid/1"
"""
        )
    return "metric rule 'metric.module_lines' requires 'baseline'"


def _non_metric_exception_with_baseline(project: Path) -> str:
    with (project / ".ai-python/policy.toml").open("a", encoding="utf-8") as handle:
        handle.write(
            """
[[exceptions]]
id = "dependency-baseline"
rule = "dependency.runtime"
target = "requests"
reason = "Legacy baseline."
owner = "team"
approved_by = "maintainer"
approved_on = "2026-11-20"
expires_on = "2027-11-20"
approval_ref = "https://example.invalid/1"
baseline = 5
"""
        )
    return "'baseline' is only valid for metric rules"


def _minor_only_selector(project: Path) -> str:
    (project / ".python-version").write_text("3.12\n", encoding="utf-8")
    return "must select an exact supported CPython patch"


def _unsupported_selector(project: Path) -> str:
    (project / ".python-version").write_text("3.10.22\n", encoding="utf-8")
    return "unsupported Python version '3.10.22'"


def _missing_selector(project: Path) -> str:
    (project / ".python-version").unlink()
    return "missing .python-version exact verification selector"


def _selector_older_than_declared_minimum(project: Path) -> str:
    _replace(
        project / "pyproject.toml",
        'requires-python = ">=3.11"',
        'requires-python = ">=3.12"',
    )
    _replace(
        project / ".ai-python/config/ruff.toml",
        'target-version = "py311"',
        'target-version = "py312"',
    )
    _replace(
        project / ".ai-python/config/mypy.ini", "python_version = 3.11", "python_version = 3.12"
    )
    (project / ".python-version").write_text("3.11.18\n", encoding="utf-8")
    return "below the requires-python minimum 3.12"


def _ruff_target_mismatch(project: Path) -> str:
    _replace(
        project / ".ai-python/config/ruff.toml",
        'target-version = "py311"',
        'target-version = "py312"',
    )
    return "target-version must be 'py311'"


def _mypy_target_mismatch(project: Path) -> str:
    _replace(
        project / ".ai-python/config/mypy.ini", "python_version = 3.11", "python_version = 3.12"
    )
    return "python_version must be '3.11'"


def _unsupported_requires_python(project: Path) -> str:
    _replace(
        project / "pyproject.toml",
        'requires-python = ">=3.11"',
        'requires-python = ">=3.10"',
    )
    return "requires-python minimum 3.10 is unsupported"


MUTATIONS: list[tuple[Callable[[Path], str], str]] = [
    (_remove_agents, "missing AGENTS"),
    (_remove_agents_command, "missing command"),
    (_remove_native_config, "missing native config"),
    (_duplicate_root_ruff, "duplicate root config"),
    (_duplicate_tool_mypy, "duplicate pyproject config"),
    (_flat_with_two_children, "flat contract"),
    (_empty_profiles, "empty profiles"),
    (_unknown_key, "unknown key"),
    (_bad_source_path, "unsafe path"),
    (_bad_package, "bad package"),
    (_missing_architecture_reference, "missing reference"),
    (_contracts_without_contract, "contracts"),
    (_custom_docstrings_without_categories, "docstring categories"),
    (_empty_test_categories, "test categories"),
    (_bad_review_threshold, "review threshold"),
    (_bad_module_hard_limit, "review hard limit"),
    (_hard_limit_below_trigger, "hard below trigger"),
    (_optional_hard_limit_below_trigger, "optional hard below trigger"),
    (_bad_architecture_granularity, "architecture granularity"),
    (_unknown_architecture_metric_key, "architecture unknown metric key"),
    (_missing_architecture_baseline, "architecture missing baseline"),
    (_architecture_baseline_in_evidence, "architecture baseline in evidence"),
    (_ratchet_without_architecture_baseline, "architecture ratchet baseline"),
    (_malformed_metric_baseline, "malformed metric baseline"),
    (_function_path_only_exception, "function path-only exception"),
    (_module_symbol_exception, "module symbol exception"),
    (_architecture_exception_without_baseline, "architecture baseline missing"),
    (_metric_exception_without_baseline, "metric baseline missing"),
    (_non_metric_exception_with_baseline, "non-metric baseline"),
    (_unsupported_profile, "unsupported profile"),
    (_bad_quality, "bad quality"),
    (_incompatible_schema, "schema"),
    (_missing_answers_file, "answers"),
    (_expired_exception, "exception expiry"),
    (_minor_only_selector, "minor-only selector"),
    (_unsupported_selector, "unsupported selector"),
    (_missing_selector, "missing selector"),
    (_selector_older_than_declared_minimum, "selector below minimum"),
    (_ruff_target_mismatch, "ruff target mismatch"),
    (_mypy_target_mismatch, "mypy target mismatch"),
    (_unsupported_requires_python, "unsupported requires-python"),
]


def test_rendered_default_policy_is_valid(render: Callable[..., Path]) -> None:
    project = render()
    entry = project / ".ai-python/kit/adapter/ai_python_policy.py"
    result = run([sys.executable, entry, "validate"], cwd=project)
    assert result.returncode == 0, result.stdout + result.stderr
    assert not list(entry.parent.rglob("__pycache__"))


@pytest.mark.parametrize(("mutation", "label"), MUTATIONS, ids=[label for _, label in MUTATIONS])
def test_policy_mutations_fail_with_actionable_diagnostics(
    render: Callable[..., Path], mutation: Callable[[Path], str], label: str
) -> None:
    project = render()
    expected = mutation(project)
    result = _validate(project)
    assert result.returncode == 1, f"{label} unexpectedly passed: {result.stdout}"
    assert expected in result.stderr, f"{label}: expected '{expected}' in:\n{result.stderr}"


@pytest.mark.parametrize(
    "section",
    ("project", "architecture", "dependencies", "typing", "docstrings", "testing", "review"),
)
def test_unknown_nested_policy_key_fails(render, section: str) -> None:
    project = render()
    _replace(
        project / ".ai-python/policy.toml",
        f"[{section}]",
        f"[{section}]\nunknown_option = true",
    )
    result = _validate(project)
    assert result.returncode == 1
    assert f"[{section}]" in result.stderr and "unknown_option" in result.stderr


@pytest.mark.parametrize(
    ("original", "replacement", "diagnostic"),
    (
        ("schema = 1", "schema = true", "schema must be 1"),
        ('quality = "standard"', "quality = []", "quality must be"),
        ('scope_reference = ""', "scope_reference = true", "scope_reference must be a string"),
        ("categories = []", "categories = false", "[docstrings].categories"),
        ("plugins = []", "plugins = false", "[testing].plugins"),
        ("function_lines = 60", "function_lines = true", "[review].function_lines"),
        ("module_hard_lines = 600", "module_hard_lines = true", "[review].module_hard_lines"),
    ),
)
def test_policy_wrong_types_fail(render, original: str, replacement: str, diagnostic: str) -> None:
    project = render()
    _replace(project / ".ai-python/policy.toml", original, replacement)
    result = _validate(project)
    assert result.returncode == 1
    assert diagnostic in result.stderr
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize(
    "declaration", ('"ruff"', '"ruff==0.17.5"', "\"ruff==0.17.6; os_name == 'posix'\"")
)
def test_reserved_tool_requires_unconditional_exact_pin(render, declaration: str) -> None:
    project = render()
    valid = _validate(project)
    assert valid.returncode == 0, valid.stderr
    _replace(project / "pyproject.toml", '"ruff==0.17.6"', declaration)
    invalid = _validate(project)
    assert invalid.returncode == 1
    assert "ruff==0.17.6" in invalid.stderr


def test_optional_policy_fields_and_open_native_names_are_accepted(render) -> None:
    project = render()
    policy = project / ".ai-python/policy.toml"
    _replace(policy, 'scope_reference = ""\n', "")
    _replace(policy, "function_lines = 60\n", "")
    _replace(policy, "verify_groups = []", 'verify_groups = ["project-tools"]')
    _replace(policy, "verify_extras = []", 'verify_extras = ["other-feature"]')
    manifest = project / "pyproject.toml"
    _replace(manifest, "dev = []", "dev = []\nproject-tools = []")
    with manifest.open("a", encoding="utf-8") as file:
        file.write("\n[project.optional-dependencies]\nother-feature = []\n")
    result = _validate(project)
    assert result.returncode == 0, result.stderr


def test_overriding_verification_tool_sources_fails(render) -> None:
    project = render()
    manifest = project / "pyproject.toml"
    with manifest.open("a", encoding="utf-8") as file:
        file.write('\n[tool.uv.sources]\nruff = { path = "../other-ruff" }\n')
    result = _validate(project)
    assert result.returncode == 1
    assert "tool.uv.sources may not redirect verification tool 'ruff'" in result.stderr
