"""Read policy inputs and validate scoped exception records."""

from __future__ import annotations

import re
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

POLICY_PATH = Path(".ai-python/policy.toml")
CONFIG_DIR = Path(".ai-python/config")


EXCEPTION_KEYS = frozenset(
    {
        "id",
        "rule",
        "target",
        "reason",
        "owner",
        "approved_by",
        "approved_on",
        "expires_on",
        "approval_ref",
        "baseline",
    }
)

METRIC_RULES = frozenset(
    {
        "metric.function_lines",
        "metric.module_lines",
        "metric.cognitive_complexity",
        "ruff.C901",
        "ruff.PLR0912",
        "ruff.PLR0913",
        "ruff.PLR0915",
        "ruff.PLR1702",
        "architecture.fan_in",
        "architecture.fan_out",
        "architecture.dependency_depth",
    }
)
SYMBOL_TARGET_RULES = frozenset(
    {
        "metric.function_lines",
        "metric.cognitive_complexity",
        "ruff.C901",
        "ruff.PLR0912",
        "ruff.PLR0913",
        "ruff.PLR0915",
        "ruff.PLR1702",
    }
)
PATH_TARGET_RULES = frozenset({"metric.module_lines"})


class AdapterError(Exception):
    """Raised when a required input cannot be read or parsed."""


@dataclass(frozen=True)
class Policy:
    """Parsed policy plus the raw TOML data used by individual checks."""

    root: Path
    data: dict[str, Any]
    today: date

    @property
    def project(self) -> dict[str, Any]:
        """Return the project table."""
        return table(self.data, "project")

    @property
    def exceptions(self) -> list[dict[str, Any]]:
        """Return structurally valid exception records available for matching."""
        records = self.data.get("exceptions", [])
        if not isinstance(records, list):
            return []
        return [record for record in records if isinstance(record, dict)]


def table(data: dict[str, Any], key: str) -> dict[str, Any]:
    """Return a TOML table, or an empty mapping when absent."""
    value = data.get(key)
    return value if isinstance(value, dict) else {}


def read_toml(path: Path) -> dict[str, Any]:
    """Read TOML and expose missing or malformed inputs as adapter errors."""
    try:
        with path.open("rb") as handle:
            return tomllib.load(handle)
    except FileNotFoundError as exc:
        raise AdapterError(f"missing file: {path}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise AdapterError(f"invalid TOML in {path}: {exc}") from exc


def load_policy(root: Path) -> Policy:
    """Load the project policy from the given project root.

    Args:
        root: Repository root containing ``.ai-python/policy.toml``.

    Returns:
        Parsed policy data.

    Raises:
        AdapterError: If the policy file is missing or malformed.
    """
    return Policy(root=root, data=read_toml(root / POLICY_PATH), today=date.today())


def _is_relative_path(value: str) -> bool:
    path = Path(value)
    return bool(value.strip()) and not path.is_absolute() and ".." not in path.parts


def repo_path(root: Path, value: str) -> Path | None:
    """Resolve a relative path confined to the project root."""
    if not _is_relative_path(value):
        return None
    candidate = (root / value).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        return None
    return candidate


def package_source_path(root: Path, sources: Sequence[str], package: str) -> Path:
    """Resolve the configured package from enclosing or package-directory roots."""
    parts = tuple(package.split("."))
    if not all(part.isidentifier() for part in parts):
        raise AdapterError(f"policy: invalid package name '{package}'")

    candidates: dict[Path, Path] = {}
    for source in sources:
        if repo_path(root, source) is None:
            continue
        base = root / source
        paths = [base.joinpath(*parts)]
        for size in range(1, len(parts) + 1):
            if base.parts[-size:] == parts[:size]:
                paths.append(base.joinpath(*parts[size:]))
        for path in paths:
            resolved = path.resolve()
            if resolved.is_relative_to(root.resolve()) and path.is_dir():
                # Keep the importable directory name even when it is a symlink.
                candidates.setdefault(resolved, path)
    if len(candidates) > 1:
        raise AdapterError(f"policy: package '{package}' is ambiguous across source roots")
    if not candidates:
        raise AdapterError(f"policy: package '{package}' was not found under {sources}")
    return next(iter(candidates.values()))


def _parse_date(value: Any, label: str, problems: list[str]) -> date | None:
    if not isinstance(value, str):
        problems.append(f"exception {label}: expected an ISO date string")
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        problems.append(f"exception {label}: invalid ISO date '{value}'")
        return None


def _validate_exception_target(record: dict[str, Any], label: str, problems: list[str]) -> None:
    rule = record.get("rule")
    target = record.get("target")
    if not isinstance(rule, str) or not isinstance(target, str) or not target.strip():
        return
    if rule in SYMBOL_TARGET_RULES:
        path_part, separator, symbol_part = target.partition(":")
        if (
            separator != ":"
            or not path_part.strip()
            or not symbol_part.strip()
            or ":" in symbol_part
        ):
            problems.append(
                f"exception {label}: rule '{rule}' requires an exact path:symbol target"
            )
    elif rule in PATH_TARGET_RULES and ":" in target:
        problems.append(
            f"exception {label}: rule '{rule}' requires an exact path target without a symbol"
        )


def _validate_exception_record(
    record: dict[str, Any], label: str, policy: Policy, problems: list[str]
) -> None:
    missing = (EXCEPTION_KEYS - {"baseline"}) - set(record)
    unknown = set(record) - EXCEPTION_KEYS
    if missing:
        problems.append(f"exception {label}: missing {', '.join(sorted(missing))}")
    if unknown:
        problems.append(f"exception {label}: unknown {', '.join(sorted(unknown))}")
    for key in ("id", "rule", "target", "reason", "owner", "approved_by", "approval_ref"):
        value = record.get(key)
        if not isinstance(value, str) or not value.strip():
            problems.append(f"exception {label}: '{key}' must be a non-empty string")
    rule = record.get("rule")
    if isinstance(rule, str) and re.search(r"\s", rule):
        problems.append(f"exception {label}: rule must not contain whitespace")
    _validate_exception_target(record, label, problems)
    baseline = record.get("baseline")
    if "baseline" in record and (
        not isinstance(baseline, int) or isinstance(baseline, bool) or baseline <= 0
    ):
        problems.append(f"exception {label}: 'baseline' must be a positive integer")
    if isinstance(rule, str):
        if rule in METRIC_RULES and "baseline" not in record:
            problems.append(f"exception {label}: metric rule '{rule}' requires 'baseline'")
        if rule not in METRIC_RULES and "baseline" in record:
            problems.append(f"exception {label}: 'baseline' is only valid for metric rules")
    approved = _parse_date(record.get("approved_on"), f"{label}.approved_on", problems)
    expires = _parse_date(record.get("expires_on"), f"{label}.expires_on", problems)
    if approved and expires and approved > expires:
        problems.append(f"exception {label}: approved_on is after expires_on")
    if expires and expires < policy.today:
        problems.append(
            f"exception {label}: expired on {expires.isoformat()} "
            f"(current UTC date {policy.today.isoformat()})",
        )


def validate_exceptions(policy: Policy, problems: list[str]) -> None:
    """Collect malformed, duplicate, or expired exception records."""
    records = policy.data.get("exceptions", [])
    if records is None:
        return
    if not isinstance(records, list):
        problems.append("policy: exceptions must be an array of tables")
        return
    seen: set[str] = set()
    for index, record in enumerate(records, start=1):
        label = f"#{index}"
        if not isinstance(record, dict):
            problems.append(f"exception {label}: expected a table")
            continue
        _validate_exception_record(record, label, policy, problems)
        identifier = record.get("id")
        if isinstance(identifier, str):
            if identifier in seen:
                problems.append(f"exception {label}: duplicate id '{identifier}'")
            seen.add(identifier)


def valid_exceptions(policy: Policy) -> dict[tuple[str, str], dict[str, Any]]:
    """Index applicable exception records by rule and target."""
    result: dict[tuple[str, str], dict[str, Any]] = {}
    for record in policy.exceptions:
        rule = record.get("rule")
        target = record.get("target")
        expires = record.get("expires_on")
        if not isinstance(rule, str) or not isinstance(target, str):
            continue
        if not isinstance(expires, str):
            continue
        try:
            expired = date.fromisoformat(expires) < policy.today
        except ValueError:
            expired = True
        if not expired:
            result[(rule, target)] = record
    return result
