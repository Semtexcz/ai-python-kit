"""Report advisory Python architecture fitness metrics from Grimp's import graph."""

from __future__ import annotations

import contextlib
import json
import platform
import subprocess
from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

from .architecture_format import format_architecture_lines
from .architecture_graph import build_graph_metrics
from .policy import AdapterError, Policy, repo_path, table, valid_exceptions

REPORT_FORMAT = 1
GRANULARITIES = frozenset({"module", "package"})
GENERATED_EVIDENCE_DIR = Path(".ai-python/evidence")
ARCHITECTURE_METRIC_KEYS = frozenset({"granularity", "baseline", "ratchet"})
METRIC_FIELDS = ("fan_in", "fan_out", "dependency_depth")


@dataclass(frozen=True)
class ArchitectureSettings:
    """Effective architecture graph reporting and ratchet settings."""

    granularity: str
    baseline: str | None
    ratchet: bool


def architecture_settings(policy: Policy) -> ArchitectureSettings:
    """Read optional architecture metrics settings from project policy.

    Args:
        policy: Parsed project policy.

    Returns:
        Resolved reporting settings with documented defaults.

    Raises:
        AdapterError: If the metrics table or a field has an invalid shape.
    """
    architecture = table(policy.data, "architecture")
    if "metrics" not in architecture:
        return ArchitectureSettings(granularity="module", baseline=None, ratchet=False)
    metrics = architecture["metrics"]
    if not isinstance(metrics, dict):
        raise AdapterError("policy: [architecture].metrics must be a table")
    unknown = set(metrics) - ARCHITECTURE_METRIC_KEYS
    if unknown:
        raise AdapterError(
            "policy: [architecture.metrics] has unknown keys: " + ", ".join(sorted(unknown))
        )
    granularity = metrics.get("granularity", "module")
    if not isinstance(granularity, str) or granularity not in GRANULARITIES:
        raise AdapterError("policy: [architecture.metrics].granularity must be module or package")
    baseline = metrics.get("baseline")
    if baseline is not None and (not isinstance(baseline, str) or not baseline.strip()):
        raise AdapterError("policy: [architecture.metrics].baseline must be a non-empty path")
    if isinstance(baseline, str):
        baseline_path = repo_path(policy.root, baseline)
        if baseline_path is not None and is_generated_evidence_path(policy.root, baseline_path):
            raise AdapterError(
                f"policy: [architecture.metrics].baseline '{baseline}' must be outside "
                "generated evidence path '.ai-python/evidence'"
            )
    ratchet = metrics.get("ratchet", False)
    if not isinstance(ratchet, bool):
        raise AdapterError("policy: [architecture.metrics].ratchet must be a boolean")
    if ratchet and baseline is None:
        raise AdapterError("policy: [architecture.metrics].ratchet requires baseline")
    return ArchitectureSettings(granularity=granularity, baseline=baseline, ratchet=ratchet)


def is_generated_evidence_path(root: Path, path: Path) -> bool:
    """Return whether a resolved path is inside the generated evidence directory."""
    evidence_root = (root / GENERATED_EVIDENCE_DIR).resolve()
    resolved = path.resolve()
    return resolved == evidence_root or evidence_root in resolved.parents


def _git_identity(root: Path) -> dict[str, Any]:
    def git(*arguments: str) -> subprocess.CompletedProcess[str] | None:
        try:
            return subprocess.run(
                ["git", "-C", str(root), *arguments],
                check=False,
                capture_output=True,
                text=True,
            )
        except OSError:
            return None

    revision_result = git("rev-parse", "HEAD")
    if revision_result is None or revision_result.returncode != 0:
        return {"revision": None, "dirty": None, "changed_paths": []}
    status_result = git("status", "--porcelain=v1", "--untracked-files=normal")
    if status_result is None or status_result.returncode != 0:
        return {"revision": revision_result.stdout.strip(), "dirty": None, "changed_paths": []}
    changed: list[str] = []
    for line in status_result.stdout.splitlines():
        path = line[3:].strip() if len(line) > 3 else line.strip()
        if path:
            changed.append(path)
    return {
        "revision": revision_result.stdout.strip(),
        "dirty": bool(changed),
        "changed_paths": sorted(changed),
    }


def _tools() -> dict[str, str]:
    try:
        grimp_version = version("grimp")
    except PackageNotFoundError:
        grimp_version = "unknown"
    return {"python": platform.python_version(), "grimp": grimp_version}


def _baseline_candidates(report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {item["name"]: item for item in report["metrics"]["components"]}


def _same_scope_values(left: Any, right: Any) -> bool:
    if (
        isinstance(left, list)
        and isinstance(right, list)
        and all(isinstance(item, str) for item in left)
        and all(isinstance(item, str) for item in right)
    ):
        return sorted(left) == sorted(right)
    return left == right


def _compare_baseline(
    current: dict[str, Any], baseline: dict[str, Any], path: str
) -> dict[str, Any]:
    if not isinstance(baseline, dict) or baseline.get("format_version") != REPORT_FORMAT:
        raise AdapterError(f"architecture: baseline '{path}' has an unsupported format version")
    baseline_scope = baseline.get("scope")
    current_scope = current["scope"]
    if not isinstance(baseline_scope, dict):
        raise AdapterError(f"architecture: baseline '{path}' is missing graph scope")
    for key in ("package", "granularity", "edge_direction"):
        if baseline_scope.get(key) != current_scope.get(key):
            raise AdapterError(
                f"architecture: baseline '{path}' scope {key} "
                f"{baseline_scope.get(key)!r} differs from {current_scope.get(key)!r}"
            )
    if not _same_scope_values(baseline_scope.get("source"), current_scope.get("source")):
        raise AdapterError(
            f"architecture: baseline '{path}' scope source "
            f"{baseline_scope.get('source')!r} differs from {current_scope.get('source')!r}"
        )
    baseline_exclusions = baseline_scope.get("exclusions")
    current_exclusions = current_scope.get("exclusions")
    if not isinstance(baseline_exclusions, dict):
        raise AdapterError(f"architecture: baseline '{path}' is missing graph scope exclusions")
    baseline_tests = baseline_exclusions.get("configured_test_roots")
    current_tests = (
        current_exclusions.get("configured_test_roots")
        if isinstance(current_exclusions, dict)
        else None
    )
    if not _same_scope_values(baseline_tests, current_tests):
        raise AdapterError(
            f"architecture: baseline '{path}' scope configured_test_roots "
            f"{baseline_tests!r} differs from {current_tests!r}"
        )
    baseline_tools = baseline.get("tools")
    grimp_version = baseline_tools.get("grimp") if isinstance(baseline_tools, dict) else None
    if grimp_version != current["tools"]["grimp"]:
        raise AdapterError(
            f"architecture: baseline '{path}' was produced with a different Grimp version"
        )
    base_components = _baseline_candidates(baseline)
    current_components = _baseline_candidates(current)
    new_components = sorted(set(current_components) - set(base_components))
    removed_components = sorted(set(base_components) - set(current_components))
    regressions: list[dict[str, Any]] = []
    for name in sorted(current_components):
        record = current_components[name]
        prior = base_components.get(name)
        for metric in METRIC_FIELDS:
            observed = record[metric]
            baseline_value = prior[metric] if prior is not None else 0
            if observed > baseline_value:
                regressions.append(
                    {
                        "kind": "new" if prior is None else "worsened",
                        "component": name,
                        "metric": metric,
                        "baseline": baseline_value,
                        "observed": observed,
                    }
                )
    new_debt = sorted({item["component"] for item in regressions})
    legacy_debt = sorted(
        name
        for name, record in current_components.items()
        if name in base_components
        and name not in new_debt
        and any(record[metric] > 0 for metric in METRIC_FIELDS)
    )
    current_cost = current["metrics"]["summary"]["propagation_cost"]["value"]
    baseline_summary = baseline.get("metrics", {}).get("summary", {})
    baseline_cost = baseline_summary.get("propagation_cost", {}).get("value")
    cost_delta = (
        current_cost - baseline_cost
        if isinstance(current_cost, (int, float)) and isinstance(baseline_cost, (int, float))
        else None
    )
    revision = baseline.get("revision", {})
    return {
        "configured": True,
        "path": path,
        "compatible": True,
        "baseline_revision": revision.get("revision") if isinstance(revision, dict) else None,
        "changes": {
            "new_components": new_components,
            "removed_components": removed_components,
            "regressions": regressions,
            "new_debt": new_debt,
            "legacy_debt": legacy_debt,
            "propagation_cost_delta": cost_delta,
        },
    }


def _load_baseline(
    policy: Policy, settings: ArchitectureSettings, report: dict[str, Any]
) -> dict[str, Any]:
    if settings.baseline is None:
        return {"configured": False, "path": None, "compatible": None, "changes": None}
    path = repo_path(policy.root, settings.baseline)
    if path is None or not path.is_file():
        raise AdapterError(f"architecture: baseline file '{settings.baseline}' does not exist")
    try:
        baseline = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AdapterError(
            f"architecture: cannot read baseline '{settings.baseline}': {exc}"
        ) from exc
    return _compare_baseline(report, baseline, settings.baseline)


def build_architecture_report(policy: Policy) -> dict[str, Any]:
    """Build the deterministic versioned architecture evidence for a project.

    Args:
        policy: Parsed project policy.

    Returns:
        Versioned report containing scope, identity, policy, tools and metrics.
    """
    settings = architecture_settings(policy)
    project = table(policy.data, "project")
    package = str(project.get("package", ""))
    if settings.granularity not in GRANULARITIES or not package:
        raise AdapterError("architecture: invalid package or metrics granularity")
    architecture = table(policy.data, "architecture")
    metrics = build_graph_metrics(policy, package, settings.granularity)
    sources = project.get("source", [])
    tests = project.get("tests", [])
    report: dict[str, Any] = {
        "format_version": REPORT_FORMAT,
        "scope": {
            "package": package,
            "source": sources if isinstance(sources, list) else [],
            "granularity": settings.granularity,
            "edge_direction": "importer -> imported",
            "internal_scope": "modules under the configured package",
            "type_checking_imports": "included",
            "reexports": "static module imports counted; symbol re-exports not expanded",
            "exclusions": {
                "configured_test_roots": tests if isinstance(tests, list) else [],
                "outside_package": "repository files outside the package are not graph nodes",
                "ignored": [".ai-python", "virtual environments", "caches", "VCS metadata"],
            },
        },
        "revision": _git_identity(policy.root),
        "policy": {
            "schema": policy.data.get("schema"),
            "quality": policy.data.get("quality"),
            "style": architecture.get("style"),
            "graph": architecture.get("graph"),
            "reference": architecture.get("reference"),
            "metrics": {
                "granularity": settings.granularity,
                "baseline": settings.baseline,
                "ratchet": settings.ratchet,
            },
        },
        "tools": _tools(),
        "unknowns": {
            "dynamic_imports": "not detected by static import scanning",
            "external_packages": "excluded from internal graph metrics",
            "runtime_coupling": (
                "callbacks, configuration and data coupling require semantic review"
            ),
        },
        "metrics": metrics,
        "baseline": {"configured": False, "path": None, "compatible": None, "changes": None},
    }
    report["baseline"] = _load_baseline(policy, settings, report)
    return report


def _ratchet_lines_and_problems(
    policy: Policy, report: dict[str, Any], settings: ArchitectureSettings
) -> tuple[list[str], list[str]]:
    if not settings.ratchet or not report["baseline"]["configured"]:
        return [], []
    approved = valid_exceptions(policy)
    visible: list[str] = []
    problems: list[str] = []
    for regression in report["baseline"]["changes"]["regressions"]:
        rule = f"architecture.{regression['metric']}"
        target = regression["component"]
        exception = approved.get((rule, target))
        exception_id = str(exception.get("id")) if exception is not None else "none"
        detail = (
            f"component={target} metric={regression['metric']} "
            f"observed={regression['observed']} baseline={regression['baseline']} "
            f"rule={rule} exception={exception_id}"
        )
        if exception is None:
            problems.append(f"architecture: {detail} (new or worsened debt over approved baseline)")
            continue
        cap = exception.get("baseline")
        if (
            not isinstance(cap, int)
            or isinstance(cap, bool)
            or cap <= 0
            or regression["observed"] > cap
        ):
            problems.append(
                f"architecture: {detail} baseline_cap={cap!r} "
                "(worsened or missing approved baseline)"
            )
            continue
        visible.append(f"EXCEPTION architecture: {detail} baseline_cap={cap}")
    return visible, problems


def _write_evidence(output: Path, report: dict[str, Any]) -> None:
    temporary = None
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=output.parent, delete=False
        ) as stream:
            temporary = Path(stream.name)
            json.dump(report, stream, indent=2, sort_keys=True)
            stream.write("\n")
        temporary.replace(output)
    except OSError as exc:
        raise AdapterError(f"architecture: cannot write evidence {output}: {exc}") from exc
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def architecture_report(
    policy: Policy, *, output: Path | None = None, focus: str | None = None
) -> tuple[list[str], list[str]]:
    """Generate architecture evidence, human diagnostics and ratchet problems.

    Args:
        policy: Parsed project policy.
        output: Optional path for the machine-readable JSON report.
        focus: Optional exact component name for drill-down diagnostics.

    Returns:
        Visible diagnostics and failing ratchet problems.
    """
    settings = architecture_settings(policy)
    if output is not None:
        output = output if output.is_absolute() else policy.root / output
        if settings.baseline is not None:
            baseline_path = repo_path(policy.root, settings.baseline)
            if baseline_path is not None:
                # Resolved names identify symlinks. Inode identity also detects hardlinks.
                try:
                    aliases_baseline = output.resolve() == baseline_path
                    with contextlib.suppress(FileNotFoundError):
                        aliases_baseline = aliases_baseline or output.samefile(baseline_path)
                except (OSError, RuntimeError) as exc:
                    raise AdapterError(
                        f"architecture: cannot compare output {output}: {exc}"
                    ) from exc
                if aliases_baseline:
                    raise AdapterError(
                        f"architecture: output '{output}' aliases configured baseline "
                        f"'{settings.baseline}'"
                    )
    report = build_architecture_report(policy)
    lines = format_architecture_lines(report, focus)
    if output is not None:
        _write_evidence(output, report)
    exception_lines, problems = _ratchet_lines_and_problems(policy, report, settings)
    return lines + exception_lines, problems
