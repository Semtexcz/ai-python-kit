"""Read-only policy adapter entry point for the AI Python Kit verification workflow."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Sequence
from datetime import date
from pathlib import Path

from .adoption import adoption_preflight
from .architecture import architecture_report
from .configuration import validate_policy
from .dependency_rules import (
    check_dependencies,
    export_runtime_args,
    sync_args,
    verification_version_problems,
)
from .docstrings import missing_docstrings
from .metric_policy import metric_args
from .metrics import metric_report, production_python_files
from .policy import AdapterError, Policy, load_policy, table
from .reports import audit_failures, junit_failures

SPECIAL_TEST_MARKERS = ("external", "stochastic", "performance")


def pytest_selector(policy: Policy) -> str:
    """Build the native pytest ``-m`` expression for selected categories.

    Args:
        policy: Parsed policy.

    Returns:
        A pytest marker expression.

    Raises:
        AdapterError: If no test category is selected.
    """
    testing = table(policy.data, "testing")
    selected = testing.get("categories")
    if not isinstance(selected, list) or not selected:
        raise AdapterError("testing.categories must not be empty")
    categories = [item for item in selected if isinstance(item, str)]
    positive = " or ".join(categories)
    if "unit" in categories:
        excluded = [
            category
            for category in ("integration", "regression", "property", "end_to_end")
            if category not in categories
        ]
        if excluded:
            positive = f"{positive} or (not {' and not '.join(excluded)})"
    negative = " and ".join(f"not {marker}" for marker in SPECIAL_TEST_MARKERS)
    return f"({positive}) and {negative}"


def _paths(policy: Policy, kind: str) -> list[str]:
    project = table(policy.data, "project")
    source = project.get("source", [])
    tests = project.get("tests", [])
    if not isinstance(source, list) or not isinstance(tests, list):
        raise AdapterError("project source and tests must be arrays")
    if kind == "source":
        return [item for item in source if isinstance(item, str)]
    if kind == "tests":
        return [item for item in tests if isinstance(item, str)]
    if kind == "package":
        package = str(project.get("package", ""))
        package_rel = Path(*package.split(".")) if package else Path()
        values: list[str] = []
        for item in source:
            if not isinstance(item, str):
                continue
            # A non-root source directory is already the configured production
            # root. For a repository-root source, narrow to the package to avoid
            # type-checking tests and tooling.
            if Path(item) == Path("."):
                nested = package_rel
                values.append(str(nested) if (policy.root / nested).exists() else item)
            else:
                values.append(item)
        return values
    if kind == "docs":
        docstrings = table(policy.data, "docstrings")
        categories = docstrings.get("categories", [])
        include_tests = (
            docstrings.get("scope") == "custom"
            and isinstance(categories, list)
            and "tests" in categories
        )
        values = [item for item in source if isinstance(item, str)]
        if include_tests:
            values += [item for item in tests if isinstance(item, str)]
        return values
    if kind == "metrics":
        return [
            path.relative_to(policy.root.resolve()).as_posix()
            for path in production_python_files(policy)
        ]
    raise AdapterError(f"unknown path kind: {kind}")


def _architecture_mode(policy: Policy) -> str:
    architecture = table(policy.data, "architecture")
    return str(architecture.get("graph", ""))


def _docstring_format(policy: Policy) -> str:
    return str(table(policy.data, "docstrings").get("format", ""))


def _plugins(policy: Policy) -> list[str]:
    testing = table(policy.data, "testing")
    plugins = testing.get("plugins", [])
    return [item for item in plugins if isinstance(item, str)] if isinstance(plugins, list) else []


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Read-only policy adapter for the AI Python Kit.")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="Project root (default: current directory).",
    )
    parser.add_argument(
        "--today",
        type=date.fromisoformat,
        default=date.today(),
        help="Override the UTC acceptance date for repeatable fixtures.",
    )
    subcommands = parser.add_subparsers(dest="command", required=True)
    subcommands.add_parser("validate", help="Validate policy and native references.")
    subcommands.add_parser("verification-versions", help="Check installed verification versions.")
    subcommands.add_parser("dependencies", help="Check direct dependency policy.")
    subcommands.add_parser("docstrings", help="Check mandatory docstring presence.")
    subcommands.add_parser("pytest-selector", help="Print the pytest marker selector.")
    subcommands.add_parser("architecture-mode", help="Print contracts or flat.")
    subcommands.add_parser("docstring-format", help="Print the selected docstring format.")
    subcommands.add_parser("plugins", help="Print approved pytest plugin import names.")
    subcommands.add_parser("sync-args", help="Print uv sync group and extra arguments.")
    metric_flags = subcommands.add_parser(
        "metric-args", help="Print Ruff flags for component metrics."
    )
    metric_flags.add_argument("ruff_settings", type=Path)
    subcommands.add_parser(
        "export-runtime-args", help="Print uv export extra arguments for runtime audit."
    )
    paths = subcommands.add_parser("paths", help="Print configured paths.")
    paths.add_argument("kind", choices=["source", "tests", "docs", "package", "metrics"])
    metrics = subcommands.add_parser(
        "metrics", help="Report component metrics and enforce hard limits."
    )
    metrics.add_argument("ruff_report", type=Path)
    metrics.add_argument("complexipy_report", type=Path)
    metrics.add_argument("ruff_settings", type=Path)
    architecture = subcommands.add_parser(
        "architecture-metrics", help="Report advisory import-graph architecture metrics."
    )
    architecture.add_argument("--output", type=Path, help="Write versioned JSON evidence here.")
    architecture.add_argument("--component", help="Print drill-down for one exact component.")
    junit = subcommands.add_parser("junit-check", help="Check a JUnit XML report.")
    junit.add_argument("path", type=Path)
    audit = subcommands.add_parser("audit-check", help="Interpret a pip-audit JSON report.")
    audit.add_argument("path", type=Path)
    adoption = subcommands.add_parser(
        "adoption-preflight", help="Refuse an unsafe adoption target."
    )
    adoption.add_argument("target", type=Path)
    return parser


REPORT_COMMANDS = frozenset({"junit-check", "audit-check", "adoption-preflight"})
_PRINTERS: dict[str, Callable[[Policy], list[str]]] = {
    "pytest-selector": lambda policy: [pytest_selector(policy)],
    "architecture-mode": lambda policy: [_architecture_mode(policy)],
    "docstring-format": lambda policy: [_docstring_format(policy)],
    "plugins": _plugins,
    "sync-args": sync_args,
    "export-runtime-args": export_runtime_args,
}


def _report_command(args: argparse.Namespace, root: Path) -> list[str]:
    if args.command == "junit-check":
        return junit_failures(args.path)
    if args.command == "audit-check":
        return audit_failures(args.path)
    target = args.target if args.target.is_absolute() else root / args.target
    return adoption_preflight(target)


def _policy_lines(args: argparse.Namespace, policy: Policy) -> list[str] | None:
    if args.command == "paths":
        return _paths(policy, args.kind)
    if args.command == "metric-args":
        return metric_args(policy, args.ruff_settings)
    printer = _PRINTERS.get(args.command)
    return printer(policy) if printer is not None else None


def _policy_problems(args: argparse.Namespace, policy: Policy) -> list[str]:
    if args.command == "validate":
        return validate_policy(policy)
    if args.command == "dependencies":
        return check_dependencies(policy)
    if args.command == "docstrings":
        problems, warnings = missing_docstrings(policy)
        for warning in warnings:
            print(f"review: {warning}", file=sys.stderr)
        return problems
    if args.command == "metrics":
        visible, problems = metric_report(
            policy, args.ruff_report, args.complexipy_report, args.ruff_settings
        )
        for line in visible:
            print(line)
        return problems
    if args.command == "architecture-metrics":
        output = None
        if args.output is not None:
            output = args.output if args.output.is_absolute() else policy.root / args.output
        visible, problems = architecture_report(policy, output=output, focus=args.component)
        for line in visible:
            print(line)
        return problems
    raise AdapterError(f"unknown command: {args.command}")


def main(argv: Sequence[str] | None = None) -> int:
    """Run a read-only adapter subcommand.

    Args:
        argv: Optional argument list. Defaults to ``sys.argv[1:]``.

    Returns:
        ``0`` when the requested check passes and ``1`` otherwise.
    """
    parser = _build_parser()
    args = parser.parse_args(argv)
    root = args.root.resolve()
    try:
        if args.command == "verification-versions":
            problems = verification_version_problems()
        elif args.command in REPORT_COMMANDS:
            problems = _report_command(args, root)
        else:
            loaded = load_policy(root)
            policy = Policy(root=root, data=loaded.data, today=args.today)
            lines = _policy_lines(args, policy)
            if lines is not None:
                for line in lines:
                    print(line)
                return 0
            problems = _policy_problems(args, policy)
    except AdapterError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if problems:
        for problem in problems:
            print(f"error: {problem}", file=sys.stderr)
        return 1
    return 0
