"""Build internal component graphs and deterministic architecture metrics."""

from __future__ import annotations

import contextlib
import math
import sys
from collections import deque
from pathlib import Path
from typing import Any

from .policy import AdapterError, Policy, repo_path, table

REVIEW_TOP_LIMIT = 5


def _graph_roots(policy: Policy, package: str) -> list[str]:
    project = table(policy.data, "project")
    sources = project.get("source", [])
    if not isinstance(sources, list):
        return []
    top_level = package.split(".")[0]
    roots: list[str] = []
    for source in sources:
        if not isinstance(source, str):
            continue
        base = repo_path(policy.root, source)
        if base is None:
            continue
        if (base / top_level).is_dir() or (base / f"{top_level}.py").is_file():
            roots.append(str(base))
    return roots


def _test_roots(policy: Policy) -> list[Path]:
    project = table(policy.data, "project")
    tests = project.get("tests", [])
    if not isinstance(tests, list):
        return []
    roots: list[Path] = []
    for value in tests:
        if not isinstance(value, str):
            continue
        resolved = repo_path(policy.root, value)
        if resolved is not None and resolved.exists():
            roots.append(resolved)
    return sorted(set(roots))


def _module_path(roots: list[str], module: str) -> Path | None:
    relative = Path(*module.split("."))
    for root in roots:
        base = Path(root) / relative
        for candidate in (
            base.with_suffix(".py"),
            base / "__init__.py",
            base,
        ):
            if candidate.exists():
                return candidate.resolve()
    return None


def _excluded_module(module: str, roots: list[str], test_roots: list[Path]) -> bool:
    path = _module_path(roots, module)
    if path is None:
        return False
    return any(path == root or root in path.parents for root in test_roots)


def _build_graph(policy: Policy, package: str) -> Any:
    top_level = package.split(".")[0]
    inserted: list[str] = []
    for root in _graph_roots(policy, package):
        if root not in sys.path:
            sys.path.insert(0, root)
            inserted.append(root)
    try:
        import grimp
    except ImportError as exc:
        raise AdapterError(
            "architecture: the pinned grimp verification dependency is not installed"
        ) from exc
    try:
        return grimp.build_graph(
            top_level,
            include_external_packages=False,
            exclude_type_checking_imports=False,
            cache_dir=None,
        )
    except Exception as exc:
        raise AdapterError(
            f"architecture: cannot build import graph for package '{package}': {exc}"
        ) from exc
    finally:
        for root in inserted:
            with contextlib.suppress(ValueError):
                sys.path.remove(root)


def _component_name(module: str, package: str, granularity: str) -> str:
    if granularity == "module" or module == package:
        return module
    relative = module[len(package) + 1 :] if module.startswith(f"{package}.") else module
    return f"{package}.{relative.split('.')[0]}"


def _internal_graph(
    policy: Policy, package: str, granularity: str
) -> tuple[list[str], list[tuple[str, str]], dict[str, str]]:
    roots = _graph_roots(policy, package)
    test_roots = _test_roots(policy)
    graph = _build_graph(policy, package)
    modules = sorted(
        module
        for module in graph.modules
        if (module == package or module.startswith(f"{package}."))
        and not _excluded_module(module, roots, test_roots)
    )
    mapping = {module: _component_name(module, package, granularity) for module in modules}
    components = sorted(set(mapping.values()))
    edges: set[tuple[str, str]] = set()
    for module in modules:
        try:
            imported_modules = graph.find_modules_directly_imported_by(module)
        except Exception as exc:
            raise AdapterError(
                f"architecture: cannot inspect imports of '{module}': {exc}"
            ) from exc
        for imported in sorted(imported_modules):
            if imported not in mapping:
                continue
            importer_component = mapping[module]
            imported_component = mapping[imported]
            if importer_component != imported_component:
                edges.add((importer_component, imported_component))
    return components, sorted(edges), mapping


def _strong_components(
    nodes: list[str], adjacency: dict[str, list[str]], reverse: dict[str, list[str]]
) -> list[list[str]]:
    visited: set[str] = set()
    finish_order: list[str] = []
    for start in nodes:
        if start in visited:
            continue
        visited.add(start)
        stack: list[tuple[str, int]] = [(start, 0)]
        while stack:
            node, index = stack[-1]
            neighbors = adjacency[node]
            if index < len(neighbors):
                stack[-1] = (node, index + 1)
                neighbor = neighbors[index]
                if neighbor not in visited:
                    visited.add(neighbor)
                    stack.append((neighbor, 0))
            else:
                finish_order.append(node)
                stack.pop()
    assigned: set[str] = set()
    components: list[list[str]] = []
    for start in reversed(finish_order):
        if start in assigned:
            continue
        assigned.add(start)
        queue = deque([start])
        members: list[str] = []
        while queue:
            node = queue.popleft()
            members.append(node)
            for neighbor in reverse[node]:
                if neighbor not in assigned:
                    assigned.add(neighbor)
                    queue.append(neighbor)
        components.append(sorted(members))
    return sorted(components)


def _condensation_depths(
    components: list[list[str]], comp_of: dict[str, int], edges: list[tuple[str, str]]
) -> list[int]:
    dag: dict[int, set[int]] = {index: set() for index in range(len(components))}
    for importer, imported in edges:
        source = comp_of[importer]
        target = comp_of[imported]
        if source != target:
            dag[source].add(target)
    memo: dict[int, int] = {}

    def depth(index: int) -> int:
        if index in memo:
            return memo[index]
        memo[index] = 0
        longest = 0
        for target in sorted(dag[index]):
            longest = max(longest, 1 + depth(target))
        memo[index] = longest
        return longest

    return [depth(index) for index in range(len(components))]


def _max_p95(values: list[int | float]) -> dict[str, int | float | None]:
    if not values:
        return {"max": None, "p95": None}
    ordered = sorted(values)
    rank = math.ceil(0.95 * len(ordered))
    return {"max": ordered[-1], "p95": ordered[rank - 1]}


def _top_offenders(components: dict[str, dict[str, Any]], metric: str) -> list[dict[str, Any]]:
    ranked = []
    for name, record in components.items():
        value = record.get(metric)
        if isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0:
            ranked.append((name, value))
    ranked.sort(key=lambda item: (-item[1], item[0]))
    return [{"component": name, "value": value} for name, value in ranked[:REVIEW_TOP_LIMIT]]


def _graph_metrics(nodes: list[str], edges: list[tuple[str, str]]) -> dict[str, Any]:
    adjacency = {
        node: sorted(imported for importer, imported in edges if importer == node) for node in nodes
    }
    reverse = {
        node: sorted(importer for importer, imported in edges if imported == node) for node in nodes
    }
    sccs = _strong_components(nodes, adjacency, reverse)
    comp_of: dict[str, int] = {}
    for index, members in enumerate(sccs):
        for member in members:
            comp_of[member] = index
    depths = _condensation_depths(sccs, comp_of, edges)
    propagation_pairs = 0
    for start in nodes:
        reachable = {start}
        queue = deque([start])
        while queue:
            current = queue.popleft()
            for neighbor in adjacency[current]:
                if neighbor not in reachable:
                    reachable.add(neighbor)
                    queue.append(neighbor)
        propagation_pairs += len(reachable)
    component_records: dict[str, dict[str, Any]] = {}
    for node in nodes:
        fan_in = len(reverse[node])
        fan_out = len(adjacency[node])
        total = fan_in + fan_out
        members = sccs[comp_of[node]]
        component_records[node] = {
            "name": node,
            "imports": adjacency[node],
            "imported_by": reverse[node],
            "fan_in": fan_in,
            "fan_out": fan_out,
            "instability": (fan_out / total) if total else None,
            "dependency_depth": depths[comp_of[node]],
            "scc_size": len(members),
            "in_cycle": len(members) > 1,
        }
    cyclic: list[dict[str, Any]] = []
    for members in sccs:
        if len(members) <= 1:
            continue
        member_set = set(members)
        cycle_edges = [
            {"importer": importer, "imported": imported}
            for importer, imported in edges
            if importer in member_set and imported in member_set
        ]
        cyclic.append({"members": members, "size": len(members), "edges": cycle_edges})
    cyclic.sort(key=lambda item: item["members"])
    isolated = [
        node
        for node in nodes
        if component_records[node]["fan_in"] == 0 and component_records[node]["fan_out"] == 0
    ]
    defined_instability = [
        record["instability"]
        for record in component_records.values()
        if record["instability"] is not None
    ]
    propagation_value = (propagation_pairs / (len(nodes) ** 2)) if nodes else None
    summary = {
        "fan_in": _max_p95([record["fan_in"] for record in component_records.values()]),
        "fan_out": _max_p95([record["fan_out"] for record in component_records.values()]),
        "instability": {
            **_max_p95(defined_instability),
            "undefined": len(nodes) - len(defined_instability),
        },
        "dependency_depth": _max_p95(
            [record["dependency_depth"] for record in component_records.values()]
        ),
        "propagation_cost": {
            "reflexive_pairs": propagation_pairs,
            "nodes": len(nodes),
            "value": propagation_value,
        },
        "top_offenders": {
            metric: _top_offenders(component_records, metric)
            for metric in ("fan_in", "fan_out", "instability", "dependency_depth")
        },
    }
    return {
        "summary": summary,
        "components": [component_records[node] for node in nodes],
        "cyclic_sccs": cyclic,
        "isolated_components": isolated,
    }


def build_graph_metrics(policy: Policy, package: str, granularity: str) -> dict[str, Any]:
    """Build the internal import graph and compute deterministic graph metrics.

    Args:
        policy: Parsed project policy used to locate configured sources.
        package: Dotted internal production package name.
        granularity: Either ``module`` or ``package`` component granularity.

    Returns:
        Summary, per-component drill-down, cyclic SCCs and isolated components.
    """
    nodes, edges, _mapping = _internal_graph(policy, package, granularity)
    return _graph_metrics(nodes, edges)
