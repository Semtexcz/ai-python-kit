"""Component metric boundaries, exceptions, and real pinned tool behavior."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.support import (
    ADAPTER_PATH,
    DEFAULT_PYPROJECT,
    KIT_ROOT,
    assert_stage,
    base_policy,
    run,
    tool_env,
    write_full_project,
)

TODAY = "2026-11-24"
RUFF = Path(sys.executable).parent / "ruff"
COMPLEXIPY = Path(sys.executable).parent / "complexipy"


def _project(root: Path, source: str, *, policy_extra: str = "", ruff: str | None = None) -> Path:
    project = write_full_project(
        root,
        policy=base_policy(extra=policy_extra),
        pyproject=DEFAULT_PYPROJECT,
        source_files={"core.py": source},
    )
    if ruff is not None:
        (project / ".ai-python/config/ruff.toml").write_text(ruff, encoding="utf-8")
    return project


def _adapter(project: Path, *arguments: str) -> Any:
    return run(
        [
            sys.executable,
            ADAPTER_PATH,
            "--root",
            project,
            "--today",
            TODAY,
            *arguments,
        ],
        cwd=project,
    )


def _metric_check(project: Path) -> Any:
    paths_result = _adapter(project, "paths", "metrics")
    assert paths_result.returncode == 0, paths_result.stderr
    files = paths_result.stdout.splitlines()
    evidence = project / ".ai-python/evidence"
    cache = project / ".ai-python/cache/complexipy"
    evidence.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    settings = run(
        [RUFF, "check", "--config", ".ai-python/config/ruff.toml", "--show-settings", files[0]],
        cwd=project,
        env=tool_env(),
    )
    assert settings.returncode == 0, settings.stderr
    settings_path = cache.parent / "ruff-metric-settings.txt"
    settings_path.write_text(settings.stdout, encoding="utf-8")
    args_result = _adapter(project, "metric-args", str(settings_path))
    assert args_result.returncode == 0, args_result.stderr
    metric_args = args_result.stdout.splitlines()
    ruff_report = evidence / "metrics-ruff.json"
    complexipy_report = evidence / "metrics-complexipy.json"
    ruff = run(
        [
            RUFF,
            "check",
            "--config",
            ".ai-python/config/ruff.toml",
            "--ignore-noqa",
            "--output-format",
            "json",
            "--output-file",
            str(ruff_report),
            *metric_args,
            *files,
        ],
        cwd=project,
        env=tool_env(),
    )
    assert ruff.returncode in (0, 1), ruff.stdout + ruff.stderr
    complexipy = run(
        [
            COMPLEXIPY,
            "--isolated",
            "--no-ignore",
            "--max-complexity-allowed",
            "999999",
            "--output-format",
            "json",
            "--output",
            str(complexipy_report),
            "--cache-dir",
            str(cache),
            "--color",
            "no",
            "--quiet",
            *files,
        ],
        cwd=project,
        env=tool_env(),
    )
    assert complexipy.returncode == 0, complexipy.stdout + complexipy.stderr
    return _adapter(
        project,
        "metrics",
        str(ruff_report),
        str(complexipy_report),
        str(settings_path),
    )


def _module_source(total_lines: int) -> str:
    lines = [
        '"""Synthetic module."""',
        "",
        "",
        "def identity(value: int) -> int:",
        '    """Return the value."""',
        "    return value",
    ]
    assert total_lines >= len(lines)
    lines.extend(f"# padding {index}" for index in range(total_lines - len(lines)))
    return "\n".join(lines) + "\n"


def _function_source(total_lines: int, name: str = "padded") -> str:
    body = [
        '"""Synthetic function module."""',
        "",
        "",
        f"def {name}(value: int) -> int:",
        '    """Return the value."""',
    ]
    middle = total_lines - 3
    assert middle >= 0
    body.extend(f"    # line {index}" for index in range(middle))
    body.append("    return value")
    return "\n".join(body) + "\n"


def _function_block(total_lines: int, name: str) -> list[str]:
    block = [f"def {name}(value: int) -> int:", '    """Return the value."""']
    middle = total_lines - 3
    assert middle >= 0
    block.extend(f"    # line {index}" for index in range(middle))
    block.append("    return value")
    return block


def _wrapped_function_source(total_lines: int, name: str, container: str) -> str:
    block = _function_block(total_lines, name)
    if container == "module":
        lines = ['"""Synthetic module."""', "", ""]
        lines.extend(block)
    elif container == "except":
        lines = ['"""Synthetic module."""', "", "try:", "    pass", "except Exception:"]
        lines.extend(f"    {line}" if line else "" for line in block)
    elif container == "match":
        lines = ['"""Synthetic module."""', "", "match 1:", "    case 1:"]
        lines.extend(f"        {line}" if line else "" for line in block)
    else:
        raise AssertionError(f"unknown container {container}")
    return "\n".join(lines) + "\n"


def _flat_ifs(count: int, name: str) -> str:
    branches = "\n".join(
        f"    if value == {index}:\n        return {index}" for index in range(count)
    )
    return (
        '"""Flat branch fixture."""\n\n\n'
        f"def {name}(value: int) -> int:\n"
        '    """Return a value by flat branch."""\n'
        f"{branches}\n"
        "    return -1\n"
    )


def _nested_ifs(depth: int, name: str) -> str:
    lines = [
        '"""Nested branch fixture."""',
        "",
        "",
        f"def {name}(value: int) -> int:",
        '    """Nest branches."""',
    ]
    indent = "    "
    for index in range(depth):
        lines.append(f"{indent}if value > {index}:")
        indent += "    "
    lines.append(f"{indent}return {depth}")
    lines.append("    return 0")
    return "\n".join(lines) + "\n"


def _exception(
    *,
    identifier: str = "metric-1",
    rule: str,
    target: str,
    baseline: int,
    expiry: str = "2027-11-20",
) -> str:
    return f"""

[[exceptions]]
id = "{identifier}"
rule = "{rule}"
target = "{target}"
reason = "Approved bounded legacy metric debt."
owner = "platform-team"
approved_by = "maintainer"
approved_on = "2026-11-20"
expires_on = "{expiry}"
approval_ref = "https://example.invalid/decisions/1"
baseline = {baseline}
"""


@pytest.mark.parametrize(
    ("lines", "outcome", "observed", "threshold"),
    [
        (59, "none", 0, 0),
        (60, "none", 0, 0),
        (61, "review", 61, 60),
        (99, "review", 99, 60),
        (100, "review", 100, 60),
        (101, "error", 101, 100),
    ],
)
def test_function_line_boundaries(
    tmp_path: Path, lines: int, outcome: str, observed: int, threshold: int
) -> None:
    project = _project(tmp_path / "project", _function_source(lines))
    result = _metric_check(project)
    combined = result.stdout + result.stderr
    if outcome == "none":
        assert result.returncode == 0, combined
        assert "metric=function_lines" not in combined
        return
    assert "metric=function_lines" in combined
    assert f"observed={observed}" in combined
    assert f"threshold={threshold}" in combined
    assert "symbol=padded" in combined
    assert "rule=metric.function_lines" in combined
    if outcome == "review":
        assert result.returncode == 0, combined
        assert "REVIEW metrics:" in result.stdout
    else:
        assert result.returncode == 1
        assert "error: metrics:" in result.stderr


@pytest.mark.parametrize(
    ("lines", "outcome", "observed", "threshold"),
    [
        (399, "none", 0, 0),
        (400, "none", 0, 0),
        (401, "review", 401, 400),
        (599, "review", 599, 400),
        (600, "review", 600, 400),
        (601, "error", 601, 600),
        (1687, "error", 1687, 600),
    ],
)
def test_module_line_boundaries(
    tmp_path: Path, lines: int, outcome: str, observed: int, threshold: int
) -> None:
    project = _project(tmp_path / "project", _module_source(lines))
    result = _metric_check(project)
    combined = result.stdout + result.stderr
    if outcome == "none":
        assert result.returncode == 0, combined
        assert "metric=module_lines" not in combined
        return
    assert "metric=module_lines" in combined
    assert f"observed={observed}" in combined
    assert f"threshold={threshold}" in combined
    assert "rule=metric.module_lines" in combined
    if outcome == "review":
        assert result.returncode == 0, combined
        assert "REVIEW metrics:" in result.stdout
    else:
        assert result.returncode == 1
        assert "error: metrics:" in result.stderr


def test_legacy_policy_omitting_new_keys_still_enforces_approved_module_hard_limit(
    tmp_path: Path,
) -> None:
    project = _project(tmp_path / "project", _module_source(1687))
    assert "module_hard_lines" not in (project / ".ai-python/policy.toml").read_text()
    result = _metric_check(project)
    combined = result.stdout + result.stderr
    assert result.returncode == 1
    assert "observed=1687" in combined
    assert "threshold=600" in combined
    assert "rule=metric.module_lines" in combined


def test_cognitive_complexity_guard_clauses_versus_nesting(tmp_path: Path) -> None:
    flat = _project(tmp_path / "flat", _flat_ifs(11, "flat_eleven"))
    flat_result = _metric_check(flat)
    assert flat_result.returncode == 0
    assert "metric=cognitive_complexity" in flat_result.stdout
    assert "symbol=flat_eleven" in flat_result.stdout
    assert "observed=11" in flat_result.stdout
    assert "threshold=10" in flat_result.stdout

    boundary = _project(tmp_path / "boundary", _flat_ifs(10, "flat_ten"))
    boundary_result = _metric_check(boundary)
    assert boundary_result.returncode == 0
    assert "metric=cognitive_complexity" not in boundary_result.stdout

    nested = _project(tmp_path / "nested", _nested_ifs(5, "nested_five"))
    nested_result = _metric_check(nested)
    assert nested_result.returncode == 0
    assert "metric=cognitive_complexity" in nested_result.stdout
    assert "symbol=nested_five" in nested_result.stdout
    assert "observed=15" in nested_result.stdout
    assert "threshold=10" in nested_result.stdout

    nested_boundary = _project(tmp_path / "nested-boundary", _nested_ifs(4, "nested_four"))
    nested_boundary_result = _metric_check(nested_boundary)
    assert nested_boundary_result.returncode == 0
    assert "metric=cognitive_complexity" not in nested_boundary_result.stdout


def test_cognitive_hard_limit_exception_baseline_and_scope(tmp_path: Path) -> None:
    source = _nested_ifs(5, "nested_five")
    base_extra = "cognitive_complexity_hard = 12\n"
    without = _project(tmp_path / "without", source, policy_extra=base_extra)
    failed = _metric_check(without)
    combined = failed.stdout + failed.stderr
    assert failed.returncode == 1
    assert "error: metrics:" in failed.stderr
    assert "metric=cognitive_complexity" in combined
    assert "observed=15" in combined
    assert "threshold=12" in combined
    assert "rule=metric.cognitive_complexity" in combined

    target = "src/example/cognitive.py:nested_five"
    approved = _project(
        tmp_path / "approved",
        source,
        policy_extra=base_extra
        + _exception(rule="metric.cognitive_complexity", target=target, baseline=15),
    )
    (approved / "src/example/cognitive.py").write_text(source, encoding="utf-8")
    (approved / "src/example/core.py").unlink()
    passed = _metric_check(approved)
    assert passed.returncode == 0, passed.stdout + passed.stderr
    assert "EXCEPTION metrics:" in passed.stdout
    assert "exception=metric-1" in passed.stdout
    assert "baseline=15" in passed.stdout

    worsened = _project(
        tmp_path / "worsened",
        source,
        policy_extra=base_extra
        + _exception(rule="metric.cognitive_complexity", target=target, baseline=14),
    )
    (worsened / "src/example/cognitive.py").write_text(source, encoding="utf-8")
    (worsened / "src/example/core.py").unlink()
    regression = _metric_check(worsened)
    assert regression.returncode == 1
    assert "worsened or missing approved baseline" in regression.stderr
    assert "exception=metric-1" in regression.stderr

    out_of_scope = _project(
        tmp_path / "out-of-scope",
        source,
        policy_extra=base_extra
        + _exception(
            rule="metric.cognitive_complexity",
            target="src/example/cognitive.py:other",
            baseline=15,
        ),
    )
    (out_of_scope / "src/example/cognitive.py").write_text(source, encoding="utf-8")
    (out_of_scope / "src/example/core.py").unlink()
    refused = _metric_check(out_of_scope)
    assert refused.returncode == 1
    assert "exception=none" in refused.stderr

    expired = _project(
        tmp_path / "expired",
        source,
        policy_extra=base_extra
        + _exception(
            rule="metric.cognitive_complexity",
            target=target,
            baseline=15,
            expiry="2026-01-01",
        ),
    )
    (expired / "src/example/cognitive.py").write_text(source, encoding="utf-8")
    (expired / "src/example/core.py").unlink()
    expired_result = _metric_check(expired)
    assert expired_result.returncode == 1
    validation = _adapter(expired, "validate")
    assert validation.returncode == 1
    assert "expired on" in validation.stderr


@pytest.mark.parametrize(
    ("container", "symbol"),
    [
        ("module", "module_padded"),
        ("except", "except_padded"),
        ("match", "match_padded"),
    ],
)
def test_function_line_hard_limit_covers_statement_containers(
    tmp_path: Path, container: str, symbol: str
) -> None:
    project = _project(
        tmp_path / "project",
        _wrapped_function_source(103, symbol, container),
    )
    result = _metric_check(project)
    combined = result.stdout + result.stderr
    assert result.returncode == 1
    assert "error: metrics:" in result.stderr
    assert "metric=function_lines" in combined
    assert "observed=103" in combined
    assert "threshold=100" in combined
    assert f"symbol={symbol}" in combined
    assert "rule=metric.function_lines" in combined

    boundary_symbol = f"{symbol}_boundary"
    boundary = _project(
        tmp_path / "boundary",
        _wrapped_function_source(100, boundary_symbol, container),
    )
    boundary_result = _metric_check(boundary)
    boundary_combined = boundary_result.stdout + boundary_result.stderr
    assert boundary_result.returncode == 0, boundary_combined
    assert "error: metrics:" not in boundary_result.stderr
    assert "REVIEW metrics:" in boundary_result.stdout
    assert "observed=100" in boundary_combined
    assert "threshold=100" not in boundary_combined


def test_function_line_exception_requires_exact_symbol_scope_and_cap(tmp_path: Path) -> None:
    source = _wrapped_function_source(103, "padded", "module")
    path_only = _project(
        tmp_path / "path-only",
        source,
        policy_extra=_exception(
            rule="metric.function_lines",
            target="src/example/core.py",
            baseline=103,
        ),
    )
    validation = _adapter(path_only, "validate")
    assert validation.returncode == 1
    assert "rule 'metric.function_lines' requires an exact path:symbol target" in (
        validation.stderr
    )
    refused = _metric_check(path_only)
    assert refused.returncode == 1
    assert "exception=none" in refused.stderr

    target = "src/example/core.py:padded"
    approved = _project(
        tmp_path / "approved",
        source,
        policy_extra=_exception(rule="metric.function_lines", target=target, baseline=103),
    )
    passed = _metric_check(approved)
    assert passed.returncode == 0, passed.stdout + passed.stderr
    assert "EXCEPTION metrics:" in passed.stdout
    assert "baseline=103" in passed.stdout

    wrong_symbol = _project(
        tmp_path / "wrong-symbol",
        source,
        policy_extra=_exception(
            rule="metric.function_lines",
            target="src/example/core.py:other",
            baseline=103,
        ),
    )
    wrong = _metric_check(wrong_symbol)
    assert wrong.returncode == 1
    assert "exception=none" in wrong.stderr

    worsened = _project(
        tmp_path / "worsened",
        source,
        policy_extra=_exception(rule="metric.function_lines", target=target, baseline=102),
    )
    regression = _metric_check(worsened)
    assert regression.returncode == 1
    assert "worsened or missing approved baseline" in regression.stderr
    assert "exception=metric-1" in regression.stderr


def test_module_line_exception_keeps_exact_path_target(tmp_path: Path) -> None:
    project = _project(
        tmp_path / "approved",
        _module_source(601),
        policy_extra=_exception(
            rule="metric.module_lines",
            target="src/example/core.py",
            baseline=601,
        ),
    )
    passed = _metric_check(project)
    assert passed.returncode == 0, passed.stdout + passed.stderr
    assert "EXCEPTION metrics:" in passed.stdout
    assert "metric=module_lines" in passed.stdout
    assert "baseline=601" in passed.stdout


def test_native_ruff_review_triggers_and_guard_clause_semantics(tmp_path: Path) -> None:
    source = (
        '"""Ruff metric boundaries."""\n\n\n'
        + _flat_ifs(9, "cyclomatic_ten").split("\n\n\n", 1)[1]
        + "\n\n"
        + _flat_ifs(10, "cyclomatic_eleven").split("\n\n\n", 1)[1]
        + "\n\n"
        + _flat_ifs(10, "branches_ten").split("\n\n\n", 1)[1]
        + "\n\n"
        + _flat_ifs(11, "branches_eleven").split("\n\n\n", 1)[1]
        + "\n\n"
        + "def args_five(a: int, b: int, c: int, d: int, e: int) -> int:\n"
        + '    """Return five arguments."""\n'
        + "    return a + b + c + d + e\n\n\n"
        + "def args_six(a: int, b: int, c: int, d: int, e: int, f: int) -> int:\n"
        + '    """Return six arguments."""\n'
        + "    return a + b + c + d + e + f\n\n\n"
        + "def statements_thirty() -> int:\n"
        + '    """Use thirty statements."""\n'
        + "\n".join(f"    value_{index} = {index}" for index in range(29))
        + "\n    return value_0\n\n\n"
        + "def statements_thirty_one() -> int:\n"
        + '    """Use thirty-one statements."""\n'
        + "\n".join(f"    value_{index} = {index}" for index in range(30))
        + "\n    return value_0\n\n\n"
        + _nested_ifs(4, "nested_four").split("\n\n\n", 1)[1]
        + "\n\n"
        + _nested_ifs(3, "nested_three").split("\n\n\n", 1)[1]
    )
    project = _project(tmp_path / "project", source)
    result = _metric_check(project)
    assert result.returncode == 0, result.stdout + result.stderr
    lines = [line for line in result.stdout.splitlines() if line.startswith("REVIEW metrics:")]

    def mentions(line: str, metric: str, symbol: str) -> bool:
        return f"metric={metric} " in line and f"symbol={symbol} " in line

    def has(line: str, metric: str, symbol: str, observed: int, threshold: int) -> bool:
        return all(
            item in line
            for item in (
                f"metric={metric}",
                f"symbol={symbol} ",
                f"observed={observed}",
                f"threshold={threshold}",
            )
        )

    assert not any(mentions(line, "cyclomatic_complexity", "cyclomatic_ten") for line in lines)
    assert any(has(line, "cyclomatic_complexity", "cyclomatic_eleven", 11, 10) for line in lines)
    assert not any(mentions(line, "branches", "branches_ten") for line in lines)
    assert any(has(line, "branches", "branches_eleven", 11, 10) for line in lines)
    assert not any(mentions(line, "arguments", "args_five") for line in lines)
    assert any(has(line, "arguments", "args_six", 6, 5) for line in lines)
    assert not any(mentions(line, "statements", "statements_thirty") for line in lines)
    assert any(has(line, "statements", "statements_thirty_one", 31, 30) for line in lines)
    assert not any(mentions(line, "nesting_depth", "nested_three") for line in lines)
    assert any(has(line, "nesting_depth", "nested_four", 4, 3) for line in lines)
    assert not any(mentions(line, "cognitive_complexity", "nested_four") for line in lines)


def test_native_ruff_hard_limit_requires_exact_approved_baseline(tmp_path: Path) -> None:
    source = _flat_ifs(10, "complex")
    ruff = (
        'target-version = "py312"\n[lint]\nselect = ["C901"]\n[lint.mccabe]\nmax-complexity = 10\n'
    )
    target = "src/example/core.py:complex"
    failed = _project(tmp_path / "failed", source, ruff=ruff)
    result = _metric_check(failed)
    combined = result.stdout + result.stderr
    assert result.returncode == 1
    assert "error: metrics:" in result.stderr
    assert "metric=cyclomatic_complexity" in combined
    assert "observed=11" in combined
    assert "threshold=10" in combined
    assert "rule=ruff.C901" in combined

    approved = _project(
        tmp_path / "approved",
        source,
        ruff=ruff,
        policy_extra=_exception(rule="ruff.C901", target=target, baseline=11),
    )
    passed = _metric_check(approved)
    assert passed.returncode == 0, passed.stdout + passed.stderr
    assert "EXCEPTION metrics:" in passed.stdout
    assert "exception=metric-1" in passed.stdout

    worsened = _project(
        tmp_path / "worsened",
        source,
        ruff=ruff,
        policy_extra=_exception(rule="ruff.C901", target=target, baseline=10),
    )
    regression = _metric_check(worsened)
    assert regression.returncode == 1
    assert "worsened or missing approved baseline" in regression.stderr

    raised = _project(
        tmp_path / "raised",
        source,
        ruff=(
            'target-version = "py312"\n'
            "[lint]\n"
            'select = ["C901"]\n'
            "[lint.mccabe]\n"
            "max-complexity = 20\n"
        ),
        policy_extra="cyclomatic_complexity = 10\n",
    )
    review_only = _metric_check(raised)
    assert review_only.returncode == 0
    assert "REVIEW metrics:" in review_only.stdout
    assert "metric=cyclomatic_complexity" in review_only.stdout

    (raised / ".ai-python/policy.toml").write_text(
        (raised / ".ai-python/policy.toml")
        .read_text(encoding="utf-8")
        .replace("cyclomatic_complexity = 10", "cyclomatic_complexity = 15"),
        encoding="utf-8",
    )
    quiet = _metric_check(raised)
    assert quiet.returncode == 0
    assert "metric=cyclomatic_complexity" not in quiet.stdout


def test_optional_nesting_hard_limit_uses_policy_threshold(tmp_path: Path) -> None:
    source = _nested_ifs(5, "deep_five")
    target = "src/example/core.py:deep_five"
    failed = _project(tmp_path / "failed", source, policy_extra="nesting_depth_hard = 4\n")
    result = _metric_check(failed)
    combined = result.stdout + result.stderr
    assert result.returncode == 1
    assert "error: metrics:" in result.stderr
    assert "metric=nesting_depth" in combined
    assert "observed=5" in combined
    assert "threshold=4" in combined
    assert "rule=ruff.PLR1702" in combined

    approved = _project(
        tmp_path / "approved",
        source,
        policy_extra="nesting_depth_hard = 4\n"
        + _exception(rule="ruff.PLR1702", target=target, baseline=5),
    )
    passed = _metric_check(approved)
    assert passed.returncode == 0, passed.stdout + passed.stderr
    assert "EXCEPTION metrics:" in passed.stdout


def test_native_ruff_suppression_does_not_bypass_hard_limit_and_exception(
    tmp_path: Path,
) -> None:
    source = _nested_ifs(5, "deep_five")
    ruff = (
        'target-version = "py312"\n'
        "preview = true\n"
        "[lint]\n"
        'select = ["PLR1702"]\n'
        "[lint.per-file-ignores]\n"
        '"src/example/core.py" = ["PLR1702"]\n'
    )
    failed = _project(
        tmp_path / "failed",
        source,
        policy_extra="nesting_depth_hard = 4\n",
        ruff=ruff,
    )
    native = run(
        [
            RUFF,
            "check",
            "--config",
            ".ai-python/config/ruff.toml",
            "src/example/core.py",
        ],
        cwd=failed,
        env=tool_env(),
    )
    assert native.returncode == 0, native.stdout + native.stderr
    result = _metric_check(failed)
    combined = result.stdout + result.stderr
    assert result.returncode == 1
    assert "error: metrics:" in result.stderr
    assert "metric=nesting_depth" in combined
    assert "observed=5" in combined
    assert "threshold=4" in combined
    assert "rule=ruff.PLR1702" in combined

    approved = _project(
        tmp_path / "approved",
        source,
        policy_extra="nesting_depth_hard = 4\n"
        + _exception(rule="ruff.PLR1702", target="src/example/core.py:deep_five", baseline=5),
        ruff=ruff,
    )
    passed = _metric_check(approved)
    assert passed.returncode == 0, passed.stdout + passed.stderr
    assert "EXCEPTION metrics:" in passed.stdout
    assert "exception=metric-1" in passed.stdout


def test_nesting_hard_limit_follows_effective_ruff_preview_selection(tmp_path: Path) -> None:
    source = _nested_ifs(6, "deep_six")
    disabled = _project(
        tmp_path / "disabled",
        source,
        ruff='target-version = "py312"\npreview = false\n[lint]\nselect = ["ALL"]\n',
    )
    result = _metric_check(disabled)
    combined = result.stdout + result.stderr
    assert result.returncode == 0, combined
    assert "error: metrics:" not in result.stderr
    assert "REVIEW metrics:" in result.stdout
    assert "metric=nesting_depth" in combined
    assert "observed=6" in combined
    assert "rule=ruff.PLR1702" in combined
    assert "threshold=5" not in combined

    enabled = _project(
        tmp_path / "enabled",
        source,
        ruff='target-version = "py312"\npreview = true\n[lint]\nselect = ["ALL"]\n',
    )
    enabled_result = _metric_check(enabled)
    enabled_combined = enabled_result.stdout + enabled_result.stderr
    assert enabled_result.returncode == 1
    assert "error: metrics:" in enabled_result.stderr
    assert "metric=nesting_depth" in enabled_combined
    assert "observed=6" in enabled_combined
    assert "threshold=5" in enabled_combined
    assert "rule=ruff.PLR1702" in enabled_combined


@pytest.mark.parametrize(("selector", "hard"), [("ALL", False), ("PLR1702", True)])
def test_nesting_explicit_preview_rules_follow_native_selection(
    tmp_path: Path, selector: str, hard: bool
) -> None:
    project = _project(
        tmp_path / "project",
        _nested_ifs(6, "deep_six"),
        ruff='target-version = "py312"\n[lint]\npreview = true\n'
        f'explicit-preview-rules = true\nselect = ["{selector}"]\n',
    )
    native = _native_ruff(project)
    assert any(item["code"] == "PLR1702" for item in json.loads(native.stdout)) is hard
    assert native.returncode in (0, 1), native.stderr

    result = _metric_check(project)
    assert result.returncode == int(hard), result.stdout + result.stderr
    if hard:
        assert "threshold=5" in result.stderr
    else:
        assert "REVIEW metrics:" in result.stdout
        assert "rule=ruff.PLR1702" in result.stdout


def _native_ruff(project: Path) -> Any:
    return run(
        [
            RUFF,
            "check",
            "--config",
            ".ai-python/config/ruff.toml",
            "--output-format",
            "json",
            "src/example/core.py",
        ],
        cwd=project,
        env=tool_env(),
    )


def test_native_ruff_inheritance_sets_selection_and_limit(tmp_path: Path) -> None:
    project = _project(
        tmp_path / "project",
        _nested_ifs(6, "deep_six"),
        ruff='extend = "base.toml"\n',
    )
    (project / ".ai-python/config/base.toml").write_text(
        'target-version = "py312"\n[lint]\npreview = true\n'
        'explicit-preview-rules = true\nselect = ["PLR1702"]\n'
        "[lint.pylint]\nmax-nested-blocks = 4\n",
        encoding="utf-8",
    )
    native = _native_ruff(project)
    assert native.returncode == 1, native.stdout + native.stderr
    assert [(item["code"], item["message"]) for item in json.loads(native.stdout)] == [
        ("PLR1702", "Too many nested blocks (6 > 4)")
    ]

    result = _metric_check(project)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "rule=ruff.PLR1702" in result.stderr
    assert "threshold=4" in result.stderr


@pytest.mark.e2e
@pytest.mark.parametrize(("selector", "hard"), [("PLR17", False), ("PLR1702", True)])
def test_rendered_metrics_use_inherited_ruff_settings(
    check: Any, project_copy: Path, selector: str, hard: bool
) -> None:
    config = project_copy / ".ai-python/config/ruff.toml"
    original = config.read_text(encoding="utf-8")
    (config.parent / "ruff-base.toml").write_text(
        original.replace(
            "[lint]\n",
            "[lint]\npreview = true\nexplicit-preview-rules = true\n"
            f'extend-select = ["{selector}"]\n',
            1,
        )
        .replace("[lint.pylint]\n", "[lint.pylint]\nmax-nested-blocks = 4\n")
        .replace(
            "[lint.per-file-ignores]\n",
            '[lint.per-file-ignores]\n"src/example/probe.py" = ["PLR1702", "SIM102"]\n',
        ),
        encoding="utf-8",
    )
    target_version = next(
        line for line in original.splitlines() if line.startswith("target-version")
    )
    config.write_text(f'extend = "ruff-base.toml"\n{target_version}\n', encoding="utf-8")
    (project_copy / "src/example/probe.py").write_text(
        _nested_ifs(6, "_deep_six"), encoding="utf-8"
    )
    (project_copy / "tests/test_probe.py").write_text(
        '"""Exercise both outcomes and every branch in the graph fixture."""\n\n'
        "from example.probe import _deep_six\n\n\n"
        "def test_all_nesting_levels() -> None:\n"
        "    for value in range(6):\n"
        "        assert _deep_six(value) == 0\n"
        "    assert _deep_six(6) == 6\n",
        encoding="utf-8",
    )
    policy = project_copy / ".ai-python/policy.toml"
    policy.write_text(
        policy.read_text(encoding="utf-8").replace('graph = "flat"', 'graph = "contracts"', 1),
        encoding="utf-8",
    )

    result = check()
    assert_stage(result, "lint", "PASS")
    assert result.returncode == int(hard), result.stdout + result.stderr
    if hard:
        assert_stage(result, "metrics", "FAIL")
        assert "rule=ruff.PLR1702" in result.stderr + result.stdout
        assert "threshold=4" in result.stderr + result.stdout
    else:
        assert_stage(result, "metrics", "PASS")
        assert "REVIEW metrics:" in result.stdout
        assert "rule=ruff.PLR1702" in result.stdout


def test_python_kit_adapter_dogfoods_component_metrics(tmp_path: Path) -> None:
    project = write_full_project(
        tmp_path / "dogfood",
        policy=base_policy(),
        pyproject=DEFAULT_PYPROJECT,
    )
    shutil.rmtree(project / "src/example")
    shutil.copytree(
        KIT_ROOT / "template/.ai-python/kit/adapter/ai_python_adapter",
        project / "src/example",
    )
    result = _metric_check(project)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "error: metrics:" not in result.stderr
    assert "REVIEW metrics:" in result.stdout
