"""Resolve component metric policy and project native tool arguments."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .policy import AdapterError, Policy, table

REVIEW_DEFAULTS = {
    "function_lines": 60,
    "module_lines": 400,
    "function_hard_lines": 100,
    "module_hard_lines": 600,
    "cyclomatic_complexity": 10,
    "cognitive_complexity": 10,
    "arguments": 5,
    "branches": 10,
    "statements": 30,
    "nesting_depth": 3,
}
OPTIONAL_REVIEW_KEYS = frozenset({"cognitive_complexity_hard", "nesting_depth_hard"})
REVIEW_KEYS = frozenset(REVIEW_DEFAULTS) | OPTIONAL_REVIEW_KEYS

# code, metric label, policy trigger key, rule id, Ruff section and option
RUFF_METRICS = (
    (
        "C901",
        "cyclomatic_complexity",
        "cyclomatic_complexity",
        "ruff.C901",
        "mccabe",
        "max-complexity",
    ),
    ("PLR0912", "branches", "branches", "ruff.PLR0912", "pylint", "max-branches"),
    ("PLR0913", "arguments", "arguments", "ruff.PLR0913", "pylint", "max-args"),
    ("PLR0915", "statements", "statements", "ruff.PLR0915", "pylint", "max-statements"),
    ("PLR1702", "nesting_depth", "nesting_depth", "ruff.PLR1702", "pylint", "max-nested-blocks"),
)
RUFF_BY_CODE = {entry[0]: entry for entry in RUFF_METRICS}
ENABLED_RULES = re.compile(r"^linter\.rules\.enabled = \[(.*?)]$", re.MULTILINE | re.DOTALL)
RULE_ENTRY = re.compile(r"\s*[\w-]+(?: \(([A-Z]+[0-9]+)\))?,")


@dataclass(frozen=True)
class ReviewSettings:
    """Effective review triggers and hard limits for component metrics."""

    function_lines: int
    module_lines: int
    function_hard_lines: int
    module_hard_lines: int
    cyclomatic_complexity: int
    cognitive_complexity: int
    arguments: int
    branches: int
    statements: int
    nesting_depth: int
    cognitive_complexity_hard: int | None
    nesting_depth_hard: int | None


def _positive_int(value: Any, label: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise AdapterError(f"policy: [review].{label} must be a positive integer")
    return value


def _optional_positive_int(review: dict[str, Any], key: str) -> int | None:
    if key not in review:
        return None
    return _positive_int(review[key], key)


def review_settings(policy: Policy) -> ReviewSettings:
    """Resolve effective review triggers and hard limits from policy."""
    review = table(policy.data, "review")
    values = {
        key: _positive_int(review.get(key, default), key)
        for key, default in REVIEW_DEFAULTS.items()
    }
    function_hard = (
        _optional_positive_int(review, "function_hard_lines")
        if "function_hard_lines" in review
        else max(REVIEW_DEFAULTS["function_hard_lines"], values["function_lines"])
    )
    module_hard = (
        _optional_positive_int(review, "module_hard_lines")
        if "module_hard_lines" in review
        else max(REVIEW_DEFAULTS["module_hard_lines"], values["module_lines"])
    )
    if function_hard is None or module_hard is None:
        raise AdapterError("policy: [review] hard limits must be positive integers")
    return ReviewSettings(
        function_lines=values["function_lines"],
        module_lines=values["module_lines"],
        function_hard_lines=function_hard,
        module_hard_lines=module_hard,
        cyclomatic_complexity=values["cyclomatic_complexity"],
        cognitive_complexity=values["cognitive_complexity"],
        arguments=values["arguments"],
        branches=values["branches"],
        statements=values["statements"],
        nesting_depth=values["nesting_depth"],
        cognitive_complexity_hard=_optional_positive_int(review, "cognitive_complexity_hard"),
        nesting_depth_hard=_optional_positive_int(review, "nesting_depth_hard"),
    )


def ruff_hard_limits(path: Path, settings: ReviewSettings) -> dict[str, int | None]:
    """Read metric fields from the pinned Ruff check --show-settings output."""
    try:
        native = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise AdapterError(f"metrics: cannot read effective Ruff settings {path}: {exc}") from exc
    rules = ENABLED_RULES.search(native)
    if rules is None:
        raise AdapterError("metrics: Ruff settings are missing the enabled rules")
    enabled: set[str] = set()
    for line in rules[1].strip("\n").splitlines():
        match = RULE_ENTRY.fullmatch(line)
        if match is None:
            raise AdapterError(f"metrics: invalid enabled rule in Ruff settings: {line!r}")
        if match[1] is not None:
            enabled.add(match[1])

    limits: dict[str, int | None] = {}
    for code, _metric, _key, _rule, section, option in RUFF_METRICS:
        setting = f"linter.{section}.{option.replace('-', '_')}"
        value = re.search(rf"^{re.escape(setting)} = ([0-9]+)$", native, re.MULTILINE)
        if value is None:
            raise AdapterError(f"metrics: Ruff settings are missing a numeric {setting}")
        limits[code] = int(value[1]) if code in enabled else None

    native_nesting = limits["PLR1702"]
    policy_nesting = settings.nesting_depth_hard
    if policy_nesting is not None:
        limits["PLR1702"] = (
            policy_nesting if native_nesting is None else min(native_nesting, policy_nesting)
        )
    return limits


def metric_args(policy: Policy, ruff_settings: Path) -> list[str]:
    """Measure each metric at the stricter of its review trigger and hard limit."""
    settings = review_settings(policy)
    hard_limits = ruff_hard_limits(ruff_settings, settings)
    args = [
        "--select",
        ",".join(entry[0] for entry in RUFF_METRICS),
        "--preview",
        # Measure the exact metric codes even when native lint suppresses them.
        "--config",
        "lint.ignore=[]",
        "--config",
        "lint.extend-ignore=[]",
        "--config",
        "lint.extend-select=[]",
        "--config",
        "lint.per-file-ignores={}",
        "--config",
        "lint.extend-per-file-ignores={}",
    ]
    for code, _metric, key, _rule, section, option in RUFF_METRICS:
        trigger = int(getattr(settings, key))
        hard = hard_limits[code]
        allowed = min(trigger, hard) if hard is not None else trigger
        args.extend(["--config", f"lint.{section}.{option}={allowed}"])
    return args
