"""Format concise human diagnostics for architecture fitness evidence."""

from __future__ import annotations

from typing import Any

from .policy import AdapterError


def _number(value: Any, *, digits: int = 0) -> str:
    if value is None:
        return "undefined"
    if isinstance(value, float):
        return f"{value:.{digits or 6}f}"
    return str(value)


def _summary_metric(summary: dict[str, Any], metric: str) -> str:
    values = summary.get(metric, {})
    offenders = summary.get("top_offenders", {}).get(metric, [])
    top_text = ",".join(f"{item['component']}:{_number(item['value'])}" for item in offenders)
    text = (
        f"max={_number(values.get('max'))} p95={_number(values.get('p95'))}"
        f" top={top_text or 'none'}"
    )
    if "undefined" in values:
        text += f" undefined={values['undefined']}"
    return text


def _baseline_lines(report: dict[str, Any]) -> list[str]:
    baseline = report["baseline"]
    if not baseline["configured"]:
        return ["ARCHITECTURE metrics: baseline status=not-configured"]
    changes = baseline["changes"]
    delta = changes["propagation_cost_delta"]
    delta_text = "undefined" if delta is None else f"{delta:+.6f}"
    lines = [
        f"ARCHITECTURE metrics: baseline path={baseline['path']} status=compared "
        f"new_debt={','.join(changes['new_debt']) or 'none'} "
        f"legacy_debt={','.join(changes['legacy_debt']) or 'none'} "
        f"new_components={','.join(changes['new_components']) or 'none'} "
        f"removed_components={','.join(changes['removed_components']) or 'none'} "
        f"regressions={len(changes['regressions'])} "
        f"propagation_cost_delta={delta_text}"
    ]
    for regression in changes["regressions"]:
        lines.append(
            f"ARCHITECTURE metrics: regression kind={regression['kind']} "
            f"component={regression['component']} metric={regression['metric']} "
            f"baseline={regression['baseline']} observed={regression['observed']}"
        )
    return lines


def _focus_line(components: dict[str, dict[str, Any]], focus: str) -> str:
    record = components.get(focus)
    if record is None:
        raise AdapterError(f"architecture: unknown component '{focus}'")
    return (
        f"ARCHITECTURE metrics: component name={record['name']} "
        f"fan_in={record['fan_in']} fan_out={record['fan_out']} "
        f"instability={_number(record['instability'])} "
        f"dependency_depth={record['dependency_depth']} "
        f"scc_size={record['scc_size']} in_cycle={str(record['in_cycle']).lower()} "
        f"imports={','.join(record['imports']) or 'none'} "
        f"imported_by={','.join(record['imported_by']) or 'none'}"
    )


def format_architecture_lines(report: dict[str, Any], focus: str | None = None) -> list[str]:
    """Format concise deterministic human diagnostics for architecture evidence.

    Args:
        report: Architecture report from :func:`build_architecture_report`.
        focus: Optional exact component name for drill-down lines.

    Returns:
        Human-readable report lines.
    """
    metrics = report["metrics"]
    summary = metrics["summary"]
    revision = report["revision"]
    revision_text = revision["revision"] or "unversioned"
    dirty_text = "unknown" if revision["dirty"] is None else ("yes" if revision["dirty"] else "no")
    scope = report["scope"]
    components = {item["name"]: item for item in metrics["components"]}
    lines = [
        f"ARCHITECTURE metrics: scope package={scope['package']} "
        f"granularity={scope['granularity']} components={len(components)} "
        f"edges={sum(item['fan_out'] for item in components.values())} "
        f"revision={revision_text} dirty={dirty_text}",
        "ARCHITECTURE metrics: summary "
        f"fan_in {_summary_metric(summary, 'fan_in')} "
        f"fan_out {_summary_metric(summary, 'fan_out')} "
        f"instability {_summary_metric(summary, 'instability')} "
        f"dependency_depth {_summary_metric(summary, 'dependency_depth')} "
        f"propagation_cost={_number(summary['propagation_cost']['value'], digits=6)} "
        f"reflexive_pairs={summary['propagation_cost']['reflexive_pairs']}"
        f"/{summary['propagation_cost']['nodes'] ** 2} "
        f"cyclic_sccs={len(metrics['cyclic_sccs'])} "
        f"isolated={len(metrics['isolated_components'])}",
    ]
    for cycle in metrics["cyclic_sccs"]:
        evidence = ";".join(f"{edge['importer']}->{edge['imported']}" for edge in cycle["edges"])
        lines.append(
            f"ARCHITECTURE metrics: cycle members={','.join(cycle['members'])} edges={evidence}"
        )
    if metrics["isolated_components"]:
        lines.append(
            "ARCHITECTURE metrics: isolated components=" + ",".join(metrics["isolated_components"])
        )
    lines.extend(_baseline_lines(report))
    if focus is not None:
        lines.append(_focus_line(components, focus))
    return lines
