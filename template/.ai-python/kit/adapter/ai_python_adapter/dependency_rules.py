"""Check dependency declarations and project verification versions."""

from __future__ import annotations

import re
from importlib.metadata import PackageNotFoundError, version
from typing import Any

from .policy import Policy, read_toml, table, valid_exceptions

RESERVED_GROUP = "ai-python-kit"
VERIFICATION_TOOL_PINS = {
    "complexipy": "9.0.0",
    "coverage": "7.17.5",
    "deptry": "0.25.1",
    "flake8": "7.5.0",
    "grimp": "3.21",
    "import-linter": "2.17",
    "mypy": "2.4.1",
    "packaging": "26.4",
    "pip-audit": "2.10.1",
    "pydoclint": "0.12.0",
    "pytest": "9.2.0",
    "pytest-socket": "0.8.1",
    "ruff": "0.17.6",
}


def validate_verification_requirements(pyproject: dict[str, Any], problems: list[str]) -> None:
    """Check the reserved group and conflicting uv declarations."""
    _validate_reserved_group(table(pyproject, "dependency-groups"), problems)
    _validate_verification_sources(pyproject, problems)


def _validate_reserved_group(groups: dict[str, Any], problems: list[str]) -> None:
    if RESERVED_GROUP not in groups:
        problems.append(f"policy: pyproject.toml is missing [{RESERVED_GROUP}] group")
        return
    entries = groups[RESERVED_GROUP]
    if not isinstance(entries, list) or not all(isinstance(entry, str) for entry in entries):
        problems.append(f"policy: reserved group '{RESERVED_GROUP}' must be a string list")
        return
    names = [_requirement_name(entry) for entry in entries]
    if len(set(names)) != len(names):
        problems.append(f"policy: reserved group '{RESERVED_GROUP}' has duplicates")
    _validate_verification_inventory(set(names), problems)
    for name, entry in zip(names, entries, strict=True):
        expected = VERIFICATION_TOOL_PINS.get(name)
        if expected is not None and not _matches_pin(entry, expected):
            problems.append(
                f"policy: reserved group '{RESERVED_GROUP}' requires '{name}=={expected}'"
            )


def _requirement_name(entry: str) -> str:
    matched = re.match(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", entry.strip())
    return _normalized_name(matched[0]) if matched else ""


def _matches_pin(entry: str, expected: str) -> bool:
    return re.fullmatch(r"[a-zA-Z0-9_.-]+\s*==\s*" + re.escape(expected), entry.strip()) is not None


def _validate_verification_inventory(names: set[str], problems: list[str]) -> None:
    extra_tools = sorted(names - VERIFICATION_TOOL_PINS.keys())
    missing_tools = sorted(VERIFICATION_TOOL_PINS.keys() - names)
    if extra_tools or missing_tools:
        problems.append(
            f"policy: reserved group '{RESERVED_GROUP}' must contain the exact "
            "verification tool set"
            + (f"; unexpected: {', '.join(extra_tools)}" if extra_tools else "")
            + (f"; missing: {', '.join(missing_tools)}" if missing_tools else ""),
        )


def _validate_verification_sources(pyproject: dict[str, Any], problems: list[str]) -> None:
    uv = table(table(pyproject, "tool"), "uv")
    sources = table(uv, "sources")
    for name in sorted(sources):
        if _normalized_name(name) in VERIFICATION_TOOL_PINS:
            problems.append(f"policy: tool.uv.sources may not redirect verification tool '{name}'")
    overrides = uv.get("override-dependencies", [])
    if isinstance(overrides, list):
        for entry in overrides:
            if isinstance(entry, str) and _requirement_name(entry) in VERIFICATION_TOOL_PINS:
                name = _requirement_name(entry)
                problems.append(f"policy: tool.uv.override-dependencies may not override '{name}'")


def verification_version_problems() -> list[str]:
    """Check exact installed distributions in the selected uv environment."""
    problems: list[str] = []
    for name, expected in VERIFICATION_TOOL_PINS.items():
        try:
            actual = version(name)
        except PackageNotFoundError:
            problems.append(f"verification environment: '{name}=={expected}' is not installed")
        else:
            if actual != expected:
                problems.append(
                    f"verification environment: '{name}' is {actual}; expected {expected}"
                )
    return problems


def _normalized_name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _canonicalize(name: str) -> str:
    from packaging.utils import canonicalize_name

    return canonicalize_name(name)


def _parse_requirements(entries: Any, label: str, problems: list[str]) -> list[tuple[str, str]]:
    from packaging.requirements import InvalidRequirement, Requirement

    parsed: list[tuple[str, str]] = []
    if not isinstance(entries, list):
        problems.append(f"{label}: expected an array of requirement strings")
        return parsed
    for entry in entries:
        if not isinstance(entry, str):
            problems.append(f"{label}: requirement entries must be strings")
            continue
        try:
            requirement = Requirement(entry)
        except InvalidRequirement as exc:
            problems.append(f"{label}: invalid requirement '{entry}': {exc}")
            continue
        parsed.append((_canonicalize(requirement.name), entry))
    return parsed


def check_dependencies(policy: Policy) -> list[str]:
    """Check direct declaration policy independently of deptry import analysis.

    Args:
        policy: Parsed policy and project root.

    Returns:
        Human-readable problems; an empty list means declarations satisfy policy.
    """
    problems: list[str] = []
    pyproject = read_toml(policy.root / "pyproject.toml")
    project = table(pyproject, "project")
    dynamic = project.get("dynamic", [])
    if isinstance(dynamic, list) and (
        "dependencies" in dynamic or "optional-dependencies" in dynamic
    ):
        problems.append("dependencies: dynamic dependency metadata is not supported")
    runtime = _parse_requirements(project.get("dependencies", []), "runtime", problems)
    extras = table(project, "optional-dependencies")
    for extra_name, entries in sorted(extras.items()):
        runtime.extend(_parse_requirements(entries, f"runtime extra '{extra_name}'", problems))

    groups = table(pyproject, "dependency-groups")
    dependency_modes = table(policy.data, "dependencies")
    development = _collect_development(pyproject, groups, problems)
    approved = valid_exceptions(policy)
    _check_stdlib_only("runtime", runtime, dependency_modes, approved, problems)
    _check_stdlib_only("development", development, dependency_modes, approved, problems)
    _check_exception_targets(policy, problems)
    return problems


def _collect_development(
    pyproject: dict[str, Any], groups: dict[str, Any], problems: list[str]
) -> list[tuple[str, str]]:
    development: list[tuple[str, str]] = []
    include_targets: list[str] = []
    for group_name, entries in sorted(groups.items()):
        if group_name == RESERVED_GROUP:
            if isinstance(entries, list) and any(isinstance(entry, dict) for entry in entries):
                problems.append(
                    f"dependencies: reserved group '{RESERVED_GROUP}' must not "
                    "include other groups",
                )
            continue
        if not isinstance(entries, list):
            problems.append(f"dependencies: group '{group_name}' must be an array")
            continue
        for entry in entries:
            if isinstance(entry, str):
                development.extend(
                    _parse_requirements([entry], f"development group '{group_name}'", problems)
                )
            elif isinstance(entry, dict) and set(entry) == {"include-group"}:
                target = entry.get("include-group")
                if not isinstance(target, str) or target not in groups:
                    problems.append(
                        f"dependencies: group '{group_name}' includes unresolved group '{target}'",
                    )
                else:
                    include_targets.append(target)
            else:
                problems.append(
                    f"dependencies: group '{group_name}' has an unsupported entry",
                )
    if RESERVED_GROUP in include_targets:
        problems.append(
            f"dependencies: project groups must not include the reserved '{RESERVED_GROUP}' group",
        )
    tool = table(pyproject, "tool")
    uv_table = table(tool, "uv")
    legacy = uv_table.get("dev-dependencies", [])
    development.extend(_parse_requirements(legacy, "legacy tool.uv.dev-dependencies", problems))
    return development


def _check_stdlib_only(
    scope: str,
    declarations: list[tuple[str, str]],
    modes: dict[str, Any],
    approved: dict[tuple[str, str], dict[str, Any]],
    problems: list[str],
) -> None:
    if modes.get(scope) != "stdlib-only":
        return
    rule = f"dependency.{scope}"
    for name, raw in declarations:
        if (rule, name) not in approved:
            problems.append(
                f"{scope} dependency '{name}' from '{raw}' violates stdlib-only "
                "mode and has no exact approved exception",
            )


def _check_exception_targets(policy: Policy, problems: list[str]) -> None:
    for record in policy.exceptions:
        rule = record.get("rule")
        target = record.get("target")
        if (
            rule in {"dependency.runtime", "dependency.development"}
            and isinstance(target, str)
            and target != _canonicalize(target)
        ):
            problems.append(
                f"exception '{record.get('id')}': dependency target '{target}' "
                "must use the normalized package name",
            )


def export_runtime_args(policy: Policy) -> list[str]:
    """Return uv's native arguments for the selected runtime extras."""
    extras = policy.project.get("verify_extras", [])
    args: list[str] = []
    if isinstance(extras, list):
        for extra in extras:
            if isinstance(extra, str):
                args.extend(["--extra", extra])
    return args


def sync_args(policy: Policy) -> list[str]:
    """Return uv's arguments for the reserved group and project selections."""
    groups = policy.project.get("verify_groups", [])
    args = ["--group", RESERVED_GROUP]
    if isinstance(groups, list):
        for group in groups:
            if isinstance(group, str) and group != RESERVED_GROUP:
                args.extend(["--group", group])
    return args + export_runtime_args(policy)
