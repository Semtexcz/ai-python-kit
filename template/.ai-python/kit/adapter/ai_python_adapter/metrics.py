"""Measure component metrics and enforce project-owned review and hard thresholds."""

from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .docstrings import python_files
from .metric_policy import RUFF_BY_CODE, ReviewSettings, review_settings, ruff_hard_limits
from .policy import AdapterError, Policy, table, valid_exceptions

METRIC_MESSAGE = re.compile(r"\((\d+) > (\d+)\)$")


@dataclass(frozen=True)
class FunctionSpan:
    """A function definition span in a production Python file."""

    path: str
    symbol: str
    line: int
    start: int
    end: int
    physical_lines: int


@dataclass(frozen=True)
class MetricObservation:
    """A measured metric value compared with configured thresholds."""

    metric: str
    rule: str
    path: str
    symbol: str | None
    line: int
    observed: int
    trigger: int
    hard: int | None


def _relative_path(policy: Policy, path: Path) -> str:
    try:
        return path.resolve().relative_to(policy.root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def production_python_files(policy: Policy) -> list[Path]:
    """Return sorted production Python files, excluding configured test roots."""
    project = table(policy.data, "project")
    source_paths = project.get("source", [])
    test_paths = project.get("tests", [])
    sources = (
        [item for item in source_paths if isinstance(item, str)]
        if isinstance(source_paths, list)
        else []
    )
    tests = (
        [item for item in test_paths if isinstance(item, str)]
        if isinstance(test_paths, list)
        else []
    )
    test_roots = sorted(
        {(policy.root / test).resolve() for test in tests if (policy.root / test).is_dir()}
    )
    result: list[Path] = []
    for path in python_files(policy.root, sources):
        resolved = path.resolve()
        if any(root == resolved or root in resolved.parents for root in test_roots):
            continue
        result.append(resolved)
    return sorted(set(result))


def _child_statements(node: ast.AST) -> list[ast.stmt]:
    return [
        child for child in ast.iter_child_nodes(node) if isinstance(child, (ast.stmt, ast.ClassDef))
    ]


def _collect_function_spans(
    node: ast.AST,
    prefix: str,
    spans: list[FunctionSpan],
    *,
    path: str,
) -> None:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        symbol = f"{prefix}.{node.name}" if prefix else node.name
        decorators = [item.lineno for item in node.decorator_list]
        start = min(decorators + [node.lineno])
        end = node.end_lineno or node.lineno
        spans.append(
            FunctionSpan(
                path=path,
                symbol=symbol,
                line=start,
                start=start,
                end=end,
                physical_lines=end - start + 1,
            )
        )
        for child in _child_statements(node):
            _collect_function_spans(child, symbol, spans, path=path)
        return
    if isinstance(node, ast.ClassDef):
        symbol = f"{prefix}.{node.name}" if prefix else node.name
        for child in node.body:
            _collect_function_spans(child, symbol, spans, path=path)
        return
    for child in _child_statements(node):
        _collect_function_spans(child, prefix, spans, path=path)


def _parse_functions(policy: Policy, path: Path) -> list[FunctionSpan]:
    rel = _relative_path(policy, path)
    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
    except (OSError, SyntaxError, UnicodeDecodeError) as exc:
        raise AdapterError(f"metrics: cannot parse {rel}: {exc}") from exc
    spans: list[FunctionSpan] = []
    _collect_function_spans(tree, "", spans, path=rel)
    return spans


def _module_lines(path: Path) -> int:
    try:
        return len(path.read_text(encoding="utf-8").splitlines())
    except (OSError, UnicodeDecodeError) as exc:
        raise AdapterError(f"metrics: cannot read {path}: {exc}") from exc


def _line_observations(policy: Policy, settings: ReviewSettings) -> list[MetricObservation]:
    observations: list[MetricObservation] = []
    for path in production_python_files(policy):
        rel = _relative_path(policy, path)
        module_count = _module_lines(path)
        if module_count > min(settings.module_lines, settings.module_hard_lines):
            observations.append(
                MetricObservation(
                    metric="module_lines",
                    rule="metric.module_lines",
                    path=rel,
                    symbol=None,
                    line=1,
                    observed=module_count,
                    trigger=settings.module_lines,
                    hard=settings.module_hard_lines,
                )
            )
        spans = _parse_functions(policy, path)
        best: dict[str, FunctionSpan] = {}
        for span in spans:
            current = best.get(span.symbol)
            if current is None or span.physical_lines > current.physical_lines:
                best[span.symbol] = span
        for symbol, span in sorted(best.items()):
            if span.physical_lines > min(settings.function_lines, settings.function_hard_lines):
                observations.append(
                    MetricObservation(
                        metric="function_lines",
                        rule="metric.function_lines",
                        path=rel,
                        symbol=symbol,
                        line=span.line,
                        observed=span.physical_lines,
                        trigger=settings.function_lines,
                        hard=settings.function_hard_lines,
                    )
                )
    return observations


def _read_report(path: Path, label: str) -> list[dict[str, Any]]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AdapterError(f"metrics: cannot read {label} report {path}: {exc}") from exc
    if not isinstance(payload, list) or not all(isinstance(item, dict) for item in payload):
        raise AdapterError(f"metrics: {label} report must be a JSON array of objects")
    return payload


def _function_lookup(policy: Policy, spans: list[FunctionSpan], line: int) -> str | None:
    exact = [span for span in spans if span.line == line]
    if exact:
        return min(exact, key=lambda span: span.end - span.start).symbol
    containing = [span for span in spans if span.start <= line <= span.end]
    if containing:
        return min(containing, key=lambda span: span.end - span.start).symbol
    return None


def _ruff_observations(
    policy: Policy, settings: ReviewSettings, report_path: Path
) -> list[MetricObservation]:
    report = _read_report(report_path, "Ruff metric")
    hard_limits = ruff_hard_limits(policy, settings)
    spans_by_path: dict[str, list[FunctionSpan]] = {}
    observations: list[MetricObservation] = []
    for entry in report:
        code = entry.get("code")
        if not isinstance(code, str) or code not in RUFF_BY_CODE:
            continue
        _code, metric, key, rule, _section, _option, _default = RUFF_BY_CODE[code]
        message = entry.get("message")
        matched = METRIC_MESSAGE.search(message) if isinstance(message, str) else None
        if matched is None:
            raise AdapterError(f"metrics: malformed Ruff {code} diagnostic: {message!r}")
        observed = int(matched.group(1))
        filename = entry.get("filename")
        location = entry.get("location")
        row = location.get("row") if isinstance(location, dict) else None
        if not isinstance(filename, str) or not isinstance(row, int):
            raise AdapterError(f"metrics: malformed Ruff {code} location")
        path = Path(filename)
        if not path.is_absolute():
            path = policy.root / path
        rel = _relative_path(policy, path)
        spans = spans_by_path.get(rel)
        if spans is None:
            full = policy.root / rel
            spans = _parse_functions(policy, full) if full.is_file() else []
            spans_by_path[rel] = spans
        symbol = _function_lookup(policy, spans, row)
        if symbol is None and code == "C901" and isinstance(message, str):
            matched_name = re.search(r"`([^`]+)`", message)
            if matched_name is not None:
                symbol = matched_name.group(1).replace("::", ".")
        trigger = int(getattr(settings, key))
        hard = hard_limits[code]
        observations.append(
            MetricObservation(
                metric=metric,
                rule=rule,
                path=rel,
                symbol=symbol,
                line=row,
                observed=observed,
                trigger=trigger,
                hard=hard,
            )
        )
    return observations


def _complexipy_observations(
    policy: Policy, settings: ReviewSettings, report_path: Path
) -> list[MetricObservation]:
    report = _read_report(report_path, "Complexipy")
    spans_by_path: dict[str, list[FunctionSpan]] = {}
    observations: list[MetricObservation] = []
    for entry in report:
        complexity = entry.get("complexity")
        filename = entry.get("path", entry.get("file_name"))
        line_start = entry.get("line_start")
        function_name = entry.get("function_name", "")
        if (
            not isinstance(complexity, int)
            or isinstance(complexity, bool)
            or not isinstance(filename, str)
            or not isinstance(line_start, int)
        ):
            raise AdapterError("metrics: malformed Complexipy report entry")
        path = Path(filename)
        if not path.is_absolute():
            path = policy.root / path
        rel = _relative_path(policy, path)
        spans = spans_by_path.get(rel)
        if spans is None:
            full = policy.root / rel
            spans = _parse_functions(policy, full) if full.is_file() else []
            spans_by_path[rel] = spans
        symbol = _function_lookup(policy, spans, line_start)
        if symbol is None and isinstance(function_name, str) and function_name:
            symbol = function_name.replace("::", ".")
        observations.append(
            MetricObservation(
                metric="cognitive_complexity",
                rule="metric.cognitive_complexity",
                path=rel,
                symbol=symbol,
                line=line_start,
                observed=complexity,
                trigger=settings.cognitive_complexity,
                hard=settings.cognitive_complexity_hard,
            )
        )
    return observations


def _location(observation: MetricObservation) -> str:
    location = f"{observation.path}:{observation.line}"
    if observation.symbol is not None:
        location += f" symbol={observation.symbol}"
    return location


def _target(observation: MetricObservation) -> str:
    if observation.symbol is None:
        return observation.path
    return f"{observation.path}:{observation.symbol}"


def _classify(
    item: MetricObservation, exception: dict[str, Any] | None
) -> tuple[str | None, str | None]:
    target = _target(item)
    exception_id = str(exception.get("id")) if exception is not None else "none"
    is_hard = item.hard is not None and item.observed > item.hard
    if not is_hard and item.observed <= item.trigger:
        return None, None
    detail = (
        f"{_location(item)} metric={item.metric} observed={item.observed} "
        f"target={target} rule={item.rule} exception={exception_id}"
    )
    if not is_hard:
        return f"REVIEW metrics: {detail} threshold={item.trigger}", None
    hard = item.hard if item.hard is not None else item.observed
    if exception is None:
        problem = f"metrics: {detail} threshold={hard} review_threshold={item.trigger}"
        return None, problem
    baseline = exception.get("baseline")
    if (
        not isinstance(baseline, int)
        or isinstance(baseline, bool)
        or baseline <= 0
        or item.observed > baseline
    ):
        problem = (
            f"metrics: {detail} threshold={hard} review_threshold={item.trigger} "
            f"baseline={baseline!r} (worsened or missing approved baseline)"
        )
        return None, problem
    covered = (
        f"EXCEPTION metrics: {detail} threshold={hard} "
        f"review_threshold={item.trigger} baseline={baseline}"
    )
    return covered, None


def metric_report(
    policy: Policy, ruff_report: Path, complexipy_report: Path
) -> tuple[list[str], list[str]]:
    """Return visible review lines and failing hard-limit diagnostics.

    Args:
        policy: Parsed project policy.
        ruff_report: JSON diagnostics from native Ruff metric rules.
        complexipy_report: JSON report from Complexipy.

    Returns:
        A tuple of non-failing review/exception lines and hard-limit problems.
    """
    settings = review_settings(policy)
    observations = (
        _line_observations(policy, settings)
        + _ruff_observations(policy, settings, ruff_report)
        + _complexipy_observations(policy, settings, complexipy_report)
    )
    approved = valid_exceptions(policy)
    visible: list[str] = []
    problems: list[str] = []
    ordered = sorted(
        observations,
        key=lambda obs: (obs.path, obs.line, obs.metric, obs.rule, obs.symbol or ""),
    )
    for item in ordered:
        exception = approved.get((item.rule, _target(item)))
        line, problem = _classify(item, exception)
        if line is not None:
            visible.append(line)
        if problem is not None:
            problems.append(problem)
    return visible, problems
