"""Interpret native verification reports."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path


def junit_failures(path: Path) -> list[str]:
    """Fail a run with zero executed tests, including an all-skipped suite.

    Args:
        path: JUnit XML report written by pytest.

    Returns:
        Human-readable problems.
    """
    try:
        tree = ET.parse(path)
    except (OSError, ET.ParseError) as exc:
        return [f"junit: cannot read {path}: {exc}"]
    cases = tree.getroot().iter("testcase")
    total = 0
    executed = 0
    for case in cases:
        total += 1
        if case.find("skipped") is None:
            executed += 1
    if total == 0:
        return ["junit: the selected suite collected no tests"]
    if executed == 0:
        return ["junit: every selected test was skipped; zero tests executed"]
    return []


def audit_failures(path: Path) -> list[str]:
    """Interpret a pip-audit JSON report without performing an audit.

    Args:
        path: JSON report written by pip-audit.

    Returns:
        Human-readable problems.
    """
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"audit: cannot read {path}: {exc}"]
    dependencies = payload.get("dependencies")
    if not isinstance(dependencies, list):
        return ["audit: report has no dependencies array; provider data is unavailable"]
    problems: list[str] = []
    for dependency in dependencies:
        if not isinstance(dependency, dict):
            problems.append("audit: malformed dependency record")
            continue
        name = dependency.get("name", "unknown")
        skip_reason = dependency.get("skip_reason")
        if skip_reason:
            problems.append(f"audit: {name} was skipped: {skip_reason}")
        for vulnerability in dependency.get("vulns", []):
            if isinstance(vulnerability, dict):
                problems.append(
                    f"audit: {name} {dependency.get('version', '')} has "
                    f"{vulnerability.get('id', 'an advisory')}"
                )
    return problems
