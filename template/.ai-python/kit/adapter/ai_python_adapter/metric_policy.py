"""Resolve component metric policy and project native tool arguments."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .policy import CONFIG_DIR, AdapterError, Policy, read_toml, table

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

# code, metric label, policy trigger key, rule id, section/option, Ruff default
RUFF_METRICS = (
    (
        "C901",
        "cyclomatic_complexity",
        "cyclomatic_complexity",
        "ruff.C901",
        "mccabe",
        "max-complexity",
        10,
    ),
    ("PLR0912", "branches", "branches", "ruff.PLR0912", "pylint", "max-branches", 12),
    ("PLR0913", "arguments", "arguments", "ruff.PLR0913", "pylint", "max-args", 5),
    ("PLR0915", "statements", "statements", "ruff.PLR0915", "pylint", "max-statements", 50),
    ("PLR1702", "nesting_depth", "nesting_depth", "ruff.PLR1702", "pylint", "max-nested-blocks", 5),
)
RUFF_BY_CODE = {entry[0]: entry for entry in RUFF_METRICS}
RUFF_PREVIEW_RULES = frozenset({"PLR1702"})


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


def _ruff_config(policy: Policy) -> dict[str, Any]:
    path = policy.root / CONFIG_DIR / "ruff.toml"
    return read_toml(path) if path.is_file() else {}


def _rule_prefix_match(pattern: str, code: str) -> bool:
    return pattern == "ALL" or code == pattern or code.startswith(pattern)


def _selector_specificity(pattern: str) -> int:
    return 0 if pattern == "ALL" else len(pattern)


def _preview_enabled(config: dict[str, Any]) -> bool:
    lint = table(config, "lint")
    preview = lint.get("preview")
    if isinstance(preview, bool):
        return preview
    return config.get("preview") is True


def _rule_selected(config: dict[str, Any], code: str) -> bool:
    """Return whether Ruff effectively selects a rule under native settings."""
    if code in RUFF_PREVIEW_RULES and not _preview_enabled(config):
        return False
    containers = [container for container in (config, table(config, "lint")) if container]
    enabled = -1
    disabled = -1
    for container in containers:
        for key in ("select", "extend-select"):
            values = container.get(key)
            if isinstance(values, list):
                for pattern in values:
                    if isinstance(pattern, str) and _rule_prefix_match(pattern, code):
                        enabled = max(enabled, _selector_specificity(pattern))
        for key in ("ignore", "extend-ignore"):
            values = container.get(key)
            if isinstance(values, list):
                for pattern in values:
                    if isinstance(pattern, str) and _rule_prefix_match(pattern, code):
                        disabled = max(disabled, _selector_specificity(pattern))
    return enabled >= 0 and enabled > disabled


def _ruff_configured_limit(config: dict[str, Any], section: str, option: str, default: int) -> int:
    for container in (table(config, "lint"), config):
        section_table = table(container, section)
        value = section_table.get(option)
        if isinstance(value, int) and not isinstance(value, bool) and value > 0:
            return value
    return default


def ruff_hard_limits(policy: Policy, settings: ReviewSettings) -> dict[str, int | None]:
    """Return effective native and policy hard limits for Ruff metric rules."""
    config = _ruff_config(policy)
    result: dict[str, int | None] = {}
    for code, _metric, _key, _rule, section, option, default in RUFF_METRICS:
        hard = (
            _ruff_configured_limit(config, section, option, default)
            if _rule_selected(config, code)
            else None
        )
        if code == "PLR1702" and settings.nesting_depth_hard is not None:
            hard = (
                settings.nesting_depth_hard
                if hard is None
                else min(hard, settings.nesting_depth_hard)
            )
        result[code] = hard
    return result


def metric_args(policy: Policy) -> list[str]:
    """Return native Ruff flags that measure all component metric rules.

    The Ruff configuration establishes hard limits when a rule is selected.
    Policy review triggers lower the measurement threshold to the stricter of
    the trigger and hard limit so both outcomes are visible from one report.
    """
    settings = review_settings(policy)
    hard_limits = ruff_hard_limits(policy, settings)
    args = [
        "--select",
        ",".join(entry[0] for entry in RUFF_METRICS),
        "--preview",
        "--config",
        "lint.per-file-ignores={}",
        "--config",
        "lint.extend-per-file-ignores={}",
    ]
    for code, _metric, key, _rule, section, option, _default in RUFF_METRICS:
        trigger = int(getattr(settings, key))
        hard = hard_limits[code]
        allowed = min(trigger, hard) if hard is not None else trigger
        args.extend(["--config", f"lint.{section}.{option}={allowed}"])
    return args
