"""Validate Python compatibility declarations and native tool targets."""

from __future__ import annotations

import configparser
import re
from pathlib import Path
from typing import Any

from .policy import CONFIG_DIR, read_toml, table

SUPPORTED_PYTHON_SERIES = ("3.11", "3.12", "3.13", "3.14", "3.15")
PYTHON_PATCH_PATTERN = re.compile(r"^3\.(11|12|13|14|15)\.(0|[1-9][0-9]*)$")


def _declared_python_minimum(pyproject: dict[str, Any], problems: list[str]) -> str | None:
    requires = table(pyproject, "project").get("requires-python")
    if not isinstance(requires, str) or not requires.strip():
        problems.append(
            "policy: pyproject.toml [project].requires-python must declare a supported minimum",
        )
        return None
    minimum: tuple[int, int] | None = None
    for clause in requires.split(","):
        matched = re.fullmatch(r"\s*(>=|~=)\s*(\d+)\.(\d+)(?:\.\d+)?\s*", clause)
        if matched:
            candidate = (int(matched.group(2)), int(matched.group(3)))
            if minimum is None or candidate > minimum:
                minimum = candidate
    if minimum is None:
        problems.append(
            f"policy: pyproject.toml requires-python '{requires}' must declare a supported "
            "lower bound such as '>=3.11'",
        )
        return None
    series = f"{minimum[0]}.{minimum[1]}"
    if series not in SUPPORTED_PYTHON_SERIES:
        problems.append(
            f"policy: pyproject.toml requires-python minimum {series} is unsupported; "
            "supported stable series are 3.11-3.15",
        )
        return None
    return series


def _validate_selector_text(selector: str, minimum: str | None, problems: list[str]) -> None:
    if not PYTHON_PATCH_PATTERN.fullmatch(selector):
        if selector in SUPPORTED_PYTHON_SERIES:
            problems.append(
                f".python-version must select an exact supported CPython patch "
                f"(3.11-3.15), not minor-only '{selector}'; migrate it explicitly per "
                ".ai-python/kit/references/engineering-policy.md"
                "#python-compatibility-and-verification",
            )
        elif re.fullmatch(r"3\.\d+\.\d+", selector):
            problems.append(
                f"unsupported Python version '{selector}' in .python-version; "
                "supported stable series are 3.11-3.15",
            )
        else:
            problems.append(
                f".python-version must select an exact supported CPython patch such as "
                f"3.15.3; found '{selector}'",
            )
        return
    if minimum is not None:
        selected_series = ".".join(selector.split(".")[:2])
        if selected_series < minimum:
            problems.append(
                f".python-version selects Python {selector} below the requires-python "
                f"minimum {minimum}",
            )


def _validate_native_python_targets(root: Path, minimum: str, problems: list[str]) -> None:
    ruff_path = root / CONFIG_DIR / "ruff.toml"
    if ruff_path.is_file():
        actual_target = read_toml(ruff_path).get("target-version")
        expected_target = f"py{minimum.replace('.', '')}"
        if actual_target != expected_target:
            problems.append(
                f"{CONFIG_DIR / ruff_path.name}: target-version must be "
                f"'{expected_target}' to match requires-python minimum {minimum}",
            )
    mypy_path = root / CONFIG_DIR / "mypy.ini"
    if mypy_path.is_file():
        parser = configparser.ConfigParser(interpolation=None)
        try:
            parser.read(mypy_path, encoding="utf-8")
        except configparser.Error as exc:
            problems.append(f"{CONFIG_DIR / mypy_path.name}: invalid configuration: {exc}")
        else:
            actual_version = parser.get("mypy", "python_version", fallback="").strip()
            if actual_version != minimum:
                problems.append(
                    f"{CONFIG_DIR / mypy_path.name}: python_version must be '{minimum}' "
                    f"to match requires-python minimum {minimum}",
                )


def validate_python_compatibility(root: Path, problems: list[str]) -> None:
    """Check declared Python support, selector patch and native tool targets."""
    pyproject_path = root / "pyproject.toml"
    minimum = (
        _declared_python_minimum(read_toml(pyproject_path), problems)
        if pyproject_path.is_file()
        else None
    )
    selector_path = root / ".python-version"
    if not selector_path.is_file():
        problems.append("policy: missing .python-version exact verification selector")
    else:
        selector = selector_path.read_text(encoding="utf-8").strip()
        _validate_selector_text(selector, minimum, problems)
    if minimum is not None:
        _validate_native_python_targets(root, minimum, problems)
