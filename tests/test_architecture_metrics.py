"""Known-value architecture graph metrics, evidence, baselines, and dogfooding."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.support import (
    ADAPTER_PATH,
    DEFAULT_PYPROJECT,
    KIT_ROOT,
    assert_stage,
    base_policy,
    run,
    stage_lines,
    write_full_project,
)

TODAY = "2026-11-24"


def _project(
    root: Path,
    files: dict[str, str],
    *,
    metrics: str = "",
    policy_extra: str = "",
) -> Path:
    extra = policy_extra + metrics
    return write_full_project(
        root,
        policy=base_policy(extra=extra),
        pyproject=DEFAULT_PYPROJECT,
        source_files=files,
    )


def _run(
    project: Path, *arguments: str, output: Path | None = None
) -> tuple[Any, dict[str, Any] | None]:
    report_path = output or project.parent / "architecture-report.json"
    result = run(
        [
            sys.executable,
            str(ADAPTER_PATH),
            "--root",
            str(project),
            "--today",
            TODAY,
            "architecture-metrics",
            "--output",
            str(report_path),
            *arguments,
        ],
        cwd=project,
    )
    report = None
    if report_path.is_file():
        report = json.loads(report_path.read_text(encoding="utf-8"))
    return result, report


def _components(report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {item["name"]: item for item in report["metrics"]["components"]}


def _metrics_table(*lines: str) -> str:
    return "\n[architecture.metrics]\n" + "\n".join(lines) + "\n"


def _exception(
    *,
    identifier: str,
    rule: str,
    target: str,
    baseline: int,
) -> str:
    return f"""
[[exceptions]]
id = "{identifier}"
rule = "{rule}"
target = "{target}"
reason = "Approved bounded architecture ratchet exception."
owner = "platform-team"
approved_by = "maintainer"
approved_on = "2026-11-20"
expires_on = "2027-11-20"
approval_ref = "https://example.invalid/decisions/1"
baseline = {baseline}
"""


def test_known_chain_values_and_repeatable_ordering(tmp_path: Path) -> None:
    project = _project(
        tmp_path / "project",
        {
            "a.py": '"""A."""\n\nfrom example.b import B\n',
            "b.py": '"""B."""\n\nfrom example.c import C\n',
            "c.py": '"""C."""\n\nC = 1\n',
        },
    )
    first, report = _run(project)
    assert first.returncode == 0, first.stderr
    assert report is not None
    components = _components(report)
    assert list(components) == ["example", "example.a", "example.b", "example.c"]
    assert components["example"]["instability"] is None
    assert components["example.a"]["fan_in"] == 0
    assert components["example.a"]["fan_out"] == 1
    assert components["example.a"]["instability"] == 1.0
    assert components["example.a"]["dependency_depth"] == 2
    assert components["example.b"]["fan_in"] == 1
    assert components["example.b"]["fan_out"] == 1
    assert components["example.b"]["instability"] == 0.5
    assert components["example.b"]["dependency_depth"] == 1
    assert components["example.c"]["fan_in"] == 1
    assert components["example.c"]["fan_out"] == 0
    assert components["example.c"]["instability"] == 0.0
    assert components["example.c"]["dependency_depth"] == 0
    summary = report["metrics"]["summary"]
    assert summary["fan_in"] == {"max": 1, "p95": 1}
    assert summary["fan_out"] == {"max": 1, "p95": 1}
    assert summary["instability"] == {"max": 1.0, "p95": 1.0, "undefined": 1}
    assert summary["dependency_depth"] == {"max": 2, "p95": 2}
    assert summary["propagation_cost"] == {
        "reflexive_pairs": 7,
        "nodes": 4,
        "value": 7 / 16,
    }
    assert report["metrics"]["isolated_components"] == ["example"]
    assert report["metrics"]["cyclic_sccs"] == []
    second, report_again = _run(project)
    assert second.returncode == 0, second.stderr
    assert second.stdout == first.stdout
    assert report_again == report


def test_known_diamond_values(tmp_path: Path) -> None:
    project = _project(
        tmp_path / "project",
        {
            "a.py": '"""A."""\n\nfrom example.b import B\nfrom example.c import C\n',
            "b.py": '"""B."""\n\nfrom example.d import D\n',
            "c.py": '"""C."""\n\nfrom example.d import D\n',
            "d.py": '"""D."""\n\nD = 1\n',
        },
    )
    result, report = _run(project)
    assert result.returncode == 0, result.stderr
    assert report is not None
    components = _components(report)
    assert components["example.a"]["fan_out"] == 2
    assert components["example.a"]["dependency_depth"] == 2
    assert components["example.b"]["instability"] == 0.5
    assert components["example.c"]["instability"] == 0.5
    assert components["example.d"]["fan_in"] == 2
    assert components["example.d"]["instability"] == 0.0
    summary = report["metrics"]["summary"]
    assert summary["fan_in"] == {"max": 2, "p95": 2}
    assert summary["fan_out"] == {"max": 2, "p95": 2}
    assert summary["dependency_depth"] == {"max": 2, "p95": 2}
    assert summary["instability"]["max"] == 1.0
    assert summary["propagation_cost"]["reflexive_pairs"] == 10
    assert summary["propagation_cost"]["value"] == 10 / 25


def test_disconnected_and_isolated_nodes_keep_undefined_instability(tmp_path: Path) -> None:
    project = _project(
        tmp_path / "project",
        {
            "a.py": '"""A."""\n\nfrom example.b import B\n',
            "b.py": '"""B."""\n\nB = 1\n',
            "c.py": '"""C."""\n\nC = 1\n',
            "d.py": '"""D."""\n\nD = 1\n',
        },
    )
    result, report = _run(project)
    assert result.returncode == 0, result.stderr
    assert report is not None
    assert report["metrics"]["isolated_components"] == [
        "example",
        "example.c",
        "example.d",
    ]
    components = _components(report)
    for name in ("example", "example.c", "example.d"):
        assert components[name]["instability"] is None
        assert components[name]["fan_in"] == 0
        assert components[name]["fan_out"] == 0
        assert components[name]["dependency_depth"] == 0
    summary = report["metrics"]["summary"]
    assert summary["instability"]["undefined"] == 3
    assert summary["propagation_cost"]["reflexive_pairs"] == 6
    assert summary["propagation_cost"]["value"] == 6 / 25


def test_cycle_scc_and_representative_dependency_evidence(tmp_path: Path) -> None:
    project = _project(
        tmp_path / "project",
        {
            "a.py": '"""A."""\n\nfrom example.b import B\n',
            "b.py": '"""B."""\n\nfrom example.a import A\n',
        },
    )
    result, report = _run(project)
    assert result.returncode == 0, result.stderr
    assert report is not None
    (cycle,) = report["metrics"]["cyclic_sccs"]
    assert cycle == {
        "members": ["example.a", "example.b"],
        "size": 2,
        "edges": [
            {"importer": "example.a", "imported": "example.b"},
            {"importer": "example.b", "imported": "example.a"},
        ],
    }
    components = _components(report)
    assert components["example.a"]["in_cycle"] is True
    assert components["example.a"]["scc_size"] == 2
    assert components["example.a"]["dependency_depth"] == 0
    assert components["example.b"]["instability"] == 0.5
    assert "cycle members=example.a,example.b edges=example.a->example.b;example.b->example.a" in (
        result.stdout
    )


def test_layered_and_mechanically_fragmented_graphs_have_no_score_or_prescription(
    tmp_path: Path,
) -> None:
    layered = _project(
        tmp_path / "layered",
        {
            "domain/__init__.py": '"""Domain."""\n',
            "domain/greeting.py": '"""Greeting."""\n\nVALUE = "hi"\n',
            "application/__init__.py": '"""Application."""\n',
            "application/service.py": (
                '"""Service."""\n\nfrom example.domain.greeting import VALUE\n'
            ),
            "presentation/__init__.py": '"""Presentation."""\n',
            "presentation/cli.py": (
                '"""CLI."""\n\nfrom example.application.service import VALUE\n'
            ),
        },
    )
    result, report = _run(layered)
    assert result.returncode == 0, result.stderr
    assert report is not None
    components = _components(report)
    assert components["example.presentation.cli"]["imports"] == ["example.application.service"]
    assert components["example.application.service"]["imports"] == ["example.domain.greeting"]
    assert components["example.presentation.cli"]["dependency_depth"] == 2
    assert components["example.application.service"]["dependency_depth"] == 1
    assert report["metrics"]["cyclic_sccs"] == []
    assert "dependency_depth max=2 p95=2" in result.stdout

    fragmented = _project(
        tmp_path / "fragmented",
        {
            "core.py": '"""Shared private state."""\n\n_STATE: dict[str, int] = {}\n',
            "steps.py": (
                '"""Lock-step mutation."""\n\nfrom example.core import _STATE\n\n\n'
                'def bump() -> None:\n    """Bump state."""\n'
                '    _STATE["x"] = _STATE.get("x", 0) + 1\n'
            ),
        },
    )
    fragmented_result, fragmented_report = _run(fragmented)
    assert fragmented_result.returncode == 0, fragmented_result.stderr
    assert fragmented_report is not None
    assert fragmented_report["metrics"]["summary"]["fan_out"]["max"] == 1
    assert fragmented_report["metrics"]["summary"]["dependency_depth"]["max"] == 1
    rendered = json.dumps(fragmented_report)
    for forbidden in ("score", "recommendation", "automatic_refactor"):
        assert forbidden not in rendered


def test_versioned_evidence_binds_revision_worktree_scope_tools_and_limits(
    tmp_path: Path,
) -> None:
    project = _project(tmp_path / "project", {"core.py": '"""Core."""\n'})
    git = ("git", "-C", str(project))
    assert run([*git, "init", "-q"], cwd=project).returncode == 0
    assert run([*git, "config", "user.email", "test@example.invalid"], cwd=project).returncode == 0
    assert run([*git, "config", "user.name", "Test"], cwd=project).returncode == 0
    assert run([*git, "add", "-A"], cwd=project).returncode == 0
    assert run([*git, "commit", "-qm", "checkpoint"], cwd=project).returncode == 0
    revision = run([*git, "rev-parse", "HEAD"], cwd=project).stdout.strip()
    first, report = _run(project, output=tmp_path / "report-one.json")
    assert first.returncode == 0, first.stderr
    assert report is not None
    assert report["format_version"] == 1
    assert report["revision"] == {
        "revision": revision,
        "dirty": False,
        "changed_paths": [],
    }
    assert report["scope"]["package"] == "example"
    assert report["scope"]["granularity"] == "module"
    assert report["scope"]["edge_direction"] == "importer -> imported"
    assert report["scope"]["type_checking_imports"] == "included"
    assert "symbol re-exports not expanded" in report["scope"]["reexports"]
    assert report["scope"]["exclusions"]["configured_test_roots"] == ["tests"]
    assert report["policy"]["schema"] == 1
    assert report["policy"]["metrics"] == {
        "granularity": "module",
        "baseline": None,
        "ratchet": False,
    }
    assert report["tools"]["python"] == sys.version.split()[0]
    assert report["tools"]["grimp"] == "3.21"
    assert set(report["unknowns"]) == {
        "dynamic_imports",
        "external_packages",
        "runtime_coupling",
    }
    (project / "src/example/change.py").write_text('"""Change."""\n', encoding="utf-8")
    second, dirty_report = _run(project, output=tmp_path / "report-two.json")
    assert second.returncode == 0, second.stderr
    assert dirty_report is not None
    assert dirty_report["revision"]["dirty"] is True
    assert dirty_report["revision"]["changed_paths"] == ["src/example/change.py"]


def test_baseline_deltas_distinguish_new_and_legacy_debt_and_ratchet_exceptions(
    tmp_path: Path,
) -> None:
    project = _project(
        tmp_path / "project",
        {
            "core.py": '"""Core."""\n',
            "helpers.py": '"""Helpers."""\n\nVALUE = 1\n',
            "legacy.py": '"""Legacy."""\n\nfrom example.legacy_leaf import LEAF\n',
            "legacy_leaf.py": '"""Legacy leaf."""\n\nLEAF = 1\n',
        },
    )
    initial, baseline_report = _run(project)
    assert initial.returncode == 0, initial.stderr
    assert baseline_report is not None
    baseline_path = project / "docs/architecture-baseline.json"
    baseline_path.write_text(json.dumps(baseline_report, indent=2), encoding="utf-8")
    policy_path = project / ".ai-python/policy.toml"
    original_policy = policy_path.read_text(encoding="utf-8")
    policy_path.write_text(
        original_policy
        + _metrics_table(
            'granularity = "module"',
            'baseline = "docs/architecture-baseline.json"',
            "ratchet = false",
        ),
        encoding="utf-8",
    )
    (project / "src/example/third.py").write_text('"""Third."""\n\nTHIRD = 1\n', encoding="utf-8")
    (project / "src/example/helpers.py").write_text(
        '"""Helpers."""\n\nfrom example.third import THIRD\n\nVALUE = THIRD\n',
        encoding="utf-8",
    )
    advisory, report = _run(project, output=tmp_path / "advisory.json")
    assert advisory.returncode == 0, advisory.stderr
    assert report is not None
    changes = report["baseline"]["changes"]
    assert changes["new_components"] == ["example.third"]
    assert changes["removed_components"] == []
    assert changes["regressions"] == [
        {
            "kind": "worsened",
            "component": "example.helpers",
            "metric": "fan_out",
            "baseline": 0,
            "observed": 1,
        },
        {
            "kind": "worsened",
            "component": "example.helpers",
            "metric": "dependency_depth",
            "baseline": 0,
            "observed": 1,
        },
        {
            "kind": "new",
            "component": "example.third",
            "metric": "fan_in",
            "baseline": 0,
            "observed": 1,
        },
    ]
    assert changes["new_debt"] == ["example.helpers", "example.third"]
    assert changes["legacy_debt"] == ["example.legacy", "example.legacy_leaf"]
    assert "new_debt=example.helpers,example.third" in advisory.stdout
    assert "legacy_debt=example.legacy,example.legacy_leaf" in advisory.stdout

    policy_path.write_text(
        policy_path.read_text(encoding="utf-8").replace("ratchet = false", "ratchet = true"),
        encoding="utf-8",
    )
    failed, _ = _run(project, output=tmp_path / "failed.json")
    assert failed.returncode == 1
    assert "error: architecture:" in failed.stderr
    assert "component=example.helpers metric=fan_out" in failed.stderr
    assert "component=example.third metric=fan_in" in failed.stderr
    assert "rule=architecture.fan_out" in failed.stderr

    policy_path.write_text(
        policy_path.read_text(encoding="utf-8")
        + _exception(
            identifier="arch-helpers-out",
            rule="architecture.fan_out",
            target="example.helpers",
            baseline=1,
        )
        + _exception(
            identifier="arch-helpers-depth",
            rule="architecture.dependency_depth",
            target="example.helpers",
            baseline=1,
        )
        + _exception(
            identifier="arch-third-in",
            rule="architecture.fan_in",
            target="example.third",
            baseline=1,
        ),
        encoding="utf-8",
    )
    approved, _ = _run(project, output=tmp_path / "approved.json")
    assert approved.returncode == 0, approved.stdout + approved.stderr
    assert "EXCEPTION architecture:" in approved.stdout
    assert "exception=arch-helpers-out" in approved.stdout
    assert "exception=arch-third-in" in approved.stdout

    (project / "src/example/fourth.py").write_text(
        '"""Fourth."""\n\nFOURTH = 1\n', encoding="utf-8"
    )
    (project / "src/example/helpers.py").write_text(
        '"""Helpers."""\n\nfrom example.fourth import FOURTH\n'
        "from example.third import THIRD\n\nVALUE = THIRD + FOURTH\n",
        encoding="utf-8",
    )
    worsened, _ = _run(project, output=tmp_path / "worsened.json")
    assert worsened.returncode == 1
    assert "baseline_cap=1" in worsened.stderr
    assert "worsened or missing approved baseline" in worsened.stderr


def test_incompatible_or_missing_baseline_never_silently_passes(tmp_path: Path) -> None:
    project = _project(tmp_path / "project", {"core.py": '"""Core."""\n'})
    initial, baseline_report = _run(project)
    assert initial.returncode == 0
    assert baseline_report is not None
    baseline_path = project / "docs/architecture-baseline.json"
    baseline_report["scope"]["package"] = "other"
    baseline_path.write_text(json.dumps(baseline_report), encoding="utf-8")
    policy_path = project / ".ai-python/policy.toml"
    policy_path.write_text(
        policy_path.read_text(encoding="utf-8")
        + _metrics_table(
            'granularity = "module"',
            'baseline = "docs/architecture-baseline.json"',
        ),
        encoding="utf-8",
    )
    incompatible, _ = _run(project)
    assert incompatible.returncode == 1
    assert "scope package 'other' differs from 'example'" in incompatible.stderr

    baseline_path.unlink()
    missing, _ = _run(project)
    assert missing.returncode == 1
    assert "baseline file 'docs/architecture-baseline.json' does not exist" in missing.stderr


def test_baseline_outside_generated_evidence_and_output_alias_refused(tmp_path: Path) -> None:
    project = _project(tmp_path / "project", {"core.py": '"""Core."""\n'})
    baseline_path = project / "docs/architecture-baseline.json"
    generated, report = _run(project, output=baseline_path)
    assert generated.returncode == 0, generated.stderr
    assert report is not None
    policy_path = project / ".ai-python/policy.toml"
    original_policy = policy_path.read_text(encoding="utf-8")
    policy_path.write_text(
        original_policy
        + _metrics_table(
            'granularity = "module"',
            'baseline = "docs/architecture-baseline.json"',
            "ratchet = true",
        ),
        encoding="utf-8",
    )
    baseline_bytes = baseline_path.read_bytes()
    aliased, _ = _run(project, output=baseline_path)
    assert aliased.returncode == 1
    assert "aliases configured baseline" in aliased.stderr
    assert baseline_path.read_bytes() == baseline_bytes

    evidence_path = project / ".ai-python/evidence/architecture.json"
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    other_file = project / "docs/previous-evidence.json"
    previous_bytes = b'{"previous": true}\n'
    other_file.write_bytes(previous_bytes)
    evidence_path.hardlink_to(other_file)

    replaced, new_report = _run(project, output=evidence_path)
    assert replaced.returncode == 0, replaced.stderr
    assert new_report is not None
    assert other_file.read_bytes() == previous_bytes
    assert not evidence_path.samefile(other_file)

    evidence_path.write_text(json.dumps(report), encoding="utf-8")
    evidence_bytes = evidence_path.read_bytes()
    policy_path.write_text(
        original_policy
        + _metrics_table(
            'granularity = "module"',
            'baseline = ".ai-python/evidence/architecture.json"',
            "ratchet = true",
        ),
        encoding="utf-8",
    )
    refused, _ = _run(project, output=tmp_path / "evidence-baseline-report.json")
    assert refused.returncode == 1
    assert "must be outside generated evidence path '.ai-python/evidence'" in refused.stderr
    assert evidence_path.read_bytes() == evidence_bytes


def test_graph_excludes_configured_test_root_under_package(tmp_path: Path) -> None:
    project = _project(
        tmp_path / "project",
        {
            "core.py": (
                '"""Core."""\n\n'
                "from example.helper import VALUE\n"
                "from example.test_area.test_unit import TEST_VALUE\n\n"
                "TOTAL = VALUE + TEST_VALUE\n"
            ),
            "helper.py": '"""Helper."""\n\nVALUE = 1\n',
            "test_area/__init__.py": '"""Configured test package."""\n',
            "test_area/test_unit.py": '"""Test unit."""\n\nTEST_VALUE = 2\n',
        },
    )
    policy_path = project / ".ai-python/policy.toml"
    policy_path.write_text(
        policy_path.read_text(encoding="utf-8").replace(
            'tests = ["tests"]',
            'tests = ["tests", "src/example/test_area"]',
        ),
        encoding="utf-8",
    )
    result, report = _run(project)
    assert result.returncode == 0, result.stderr
    assert report is not None
    assert report["scope"]["exclusions"]["configured_test_roots"] == [
        "tests",
        "src/example/test_area",
    ]
    components = _components(report)
    assert "example.test_area" not in components
    assert "example.test_area.test_unit" not in components
    assert components["example.core"]["imports"] == ["example.helper"]
    assert components["example.helper"]["imported_by"] == ["example.core"]
    assert "test_area" not in json.dumps(report["metrics"]["components"])


def test_baseline_rejects_incompatible_source_and_test_scope(tmp_path: Path) -> None:
    project = _project(tmp_path / "project", {"core.py": '"""Core."""\n'})
    initial, report = _run(project)
    assert initial.returncode == 0, initial.stderr
    assert report is not None
    baseline_path = project / "docs/architecture-baseline.json"
    baseline_path.write_text(json.dumps(report), encoding="utf-8")
    policy_path = project / ".ai-python/policy.toml"
    original_policy = policy_path.read_text(encoding="utf-8")
    policy_path.write_text(
        original_policy
        + _metrics_table(
            'granularity = "module"',
            'baseline = "docs/architecture-baseline.json"',
        ),
        encoding="utf-8",
    )

    mismatched_source = json.loads(json.dumps(report))
    mismatched_source["scope"]["source"] = ["generated"]
    baseline_path.write_text(json.dumps(mismatched_source), encoding="utf-8")
    source_result, _ = _run(project)
    assert source_result.returncode == 1
    assert "scope source ['generated'] differs from ['src']" in source_result.stderr

    missing_exclusions = json.loads(json.dumps(report))
    del missing_exclusions["scope"]["exclusions"]
    baseline_path.write_text(json.dumps(missing_exclusions), encoding="utf-8")
    missing_result, _ = _run(project)
    assert missing_result.returncode == 1
    assert "missing graph scope exclusions" in missing_result.stderr

    baseline_path.write_text(json.dumps(report), encoding="utf-8")
    test_root = project / "src/example/test_area"
    test_root.mkdir()
    (test_root / "__init__.py").write_text('"""Test area."""\n', encoding="utf-8")
    policy_path.write_text(
        policy_path.read_text(encoding="utf-8").replace(
            'tests = ["tests"]',
            'tests = ["tests", "src/example/test_area"]',
        ),
        encoding="utf-8",
    )
    test_result, _ = _run(project)
    assert test_result.returncode == 1
    assert "scope configured_test_roots" in test_result.stderr


def test_python_kit_adapter_dogfoods_architecture_metrics(tmp_path: Path) -> None:
    project = write_full_project(
        tmp_path / "dogfood",
        policy=base_policy(extra=_metrics_table('granularity = "module"')),
        pyproject=DEFAULT_PYPROJECT,
    )
    shutil.rmtree(project / "src/example")
    shutil.copytree(
        KIT_ROOT / "template/.ai-python/kit/adapter/ai_python_adapter",
        project / "src/example",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    result, report = _run(project, output=tmp_path / "dogfood.json")
    assert result.returncode == 0, result.stdout + result.stderr
    assert report is not None
    assert "ARCHITECTURE metrics:" in result.stdout
    assert report["scope"]["package"] == "example"
    assert len(report["metrics"]["components"]) >= 10
    assert report["metrics"]["cyclic_sccs"] == []
    assert report["metrics"]["summary"]["propagation_cost"]["value"] > 0
    assert report["metrics"]["summary"]["dependency_depth"]["max"] >= 2
    assert report["metrics"]["summary"]["fan_out"]["max"] >= 5


def test_architecture_metrics_routes_and_limits_are_documented() -> None:
    kit = KIT_ROOT / "template/.ai-python/kit"
    root_agents = (KIT_ROOT / "template/AGENTS.md.jinja").read_text(encoding="utf-8")
    adopt_agents = (kit / "bootstrap/adopt/AGENTS-snippet.md").read_text(encoding="utf-8")
    for route in (root_agents, adopt_agents):
        assert "architecture graph metrics/baseline deltas" in route
        assert "engineering-policy.md" in route
        assert "evidence.md" in route

    architecture = (kit / "skills/python-architecture/SKILL.md").read_text(encoding="utf-8")
    assert "ARCHITECTURE metrics:" in architecture
    assert ".ai-python/evidence/architecture.json" in architecture
    assert "cyclic SCCs" in architecture and "instability" in architecture
    assert "propagation cost" in architecture and "condensation dependency depth" in architecture
    assert "ratchet = true" in architecture
    assert "not a composite score" in architecture
    assert "automatic refactor prescription" in architecture
    assert (
        "Dynamic imports" in architecture and "runtime/configuration/data coupling" in architecture
    )
    assert "Import Linter contracts stay authoritative" in architecture

    review = (kit / "skills/python-review/SKILL.md").read_text(encoding="utf-8")
    assert "ARCHITECTURE metrics:" in review
    assert "new-debt versus legacy-debt" in review
    assert "runtime coupling" in review
    audit = (kit / "skills/python-audit/SKILL.md").read_text(encoding="utf-8")
    assert "baseline deltas" in audit and "ratchet exceptions" in audit
    verify = (kit / "skills/python-verify/SKILL.md").read_text(encoding="utf-8")
    assert "architecture-metrics" in verify
    assert "ARCHITECTURE metrics:" in verify and "Flat mode skips only" in verify

    policy_map = (kit / "references/engineering-policy.md").read_text(encoding="utf-8")
    assert "Architecture fitness metrics" in policy_map
    assert "reflexive propagation cost" in policy_map
    assert "architecture.fan_in" in policy_map
    checklist = (kit / "references/review-checklist.md").read_text(encoding="utf-8")
    assert "ARCHITECTURE metrics:" in checklist and "not architecture acceptance" in checklist
    evidence = (kit / "references/evidence.md").read_text(encoding="utf-8")
    assert "architecture-metrics" in evidence and "ARCHITECTURE metrics:" in evidence
    exceptions = (kit / "references/exceptions.md").read_text(encoding="utf-8")
    assert "architecture.fan_out" in exceptions and "exact component name" in exceptions
    guardrails = (kit / "references/guardrails.md").read_text(encoding="utf-8")
    assert (
        "architecture-metrics stage" in guardrails
        and "configured architecture baseline" in guardrails
    )
    template_doc = (KIT_ROOT / "template/docs/architecture.md.jinja").read_text(encoding="utf-8")
    assert "## Graph metrics" in template_doc
    assert "TYPE_CHECKING" in template_doc and "semantic review" in template_doc
    assert "composite score" in template_doc


@pytest.mark.e2e
@pytest.mark.parametrize("output_alias", [None, "symlink", "hardlink"])
def test_unified_check_emits_architecture_evidence_and_ratchet_failure(
    check: Any, project_copy: Path, output_alias: str | None
) -> None:
    baseline = check()
    assert baseline.returncode == 0, baseline.stdout + baseline.stderr
    assert_stage(baseline, "architecture-metrics", "PASS")
    evidence = project_copy / ".ai-python/evidence/architecture.json"
    assert evidence.is_file()
    report = json.loads(evidence.read_text(encoding="utf-8"))
    assert report["format_version"] == 1
    assert report["scope"]["package"] == "example"
    assert "ARCHITECTURE metrics:" in baseline.stdout
    assert "baseline status=not-configured" in baseline.stdout

    (project_copy / "docs/architecture-baseline.json").write_text(
        evidence.read_text(encoding="utf-8"), encoding="utf-8"
    )
    policy = project_copy / ".ai-python/policy.toml"
    text = policy.read_text(encoding="utf-8")
    assert 'graph = "flat"' in text
    assert '[architecture.metrics]\ngranularity = "module"' in text
    text = text.replace('graph = "flat"', 'graph = "contracts"', 1)
    text = text.replace(
        '[architecture.metrics]\ngranularity = "module"',
        '[architecture.metrics]\ngranularity = "module"\n'
        'baseline = "docs/architecture-baseline.json"\nratchet = true',
        1,
    )
    policy.write_text(text, encoding="utf-8")
    (project_copy / "src/example/extra.py").write_text(
        '"""Extra behavior."""\n\nfrom __future__ import annotations\n\n\n'
        "def extra_value() -> int:\n"
        '    """Return an extra value.\n\n'
        "    Returns:\n"
        "        The integer one.\n"
        '    """\n'
        "    return 1\n",
        encoding="utf-8",
    )
    core = project_copy / "src/example/core.py"
    core_text = core.read_text(encoding="utf-8").replace(
        "from __future__ import annotations\n",
        "from __future__ import annotations\n\nfrom example.extra import extra_value\n",
        1,
    )
    core.write_text(
        core_text + "\n\ndef extra_summary() -> int:\n"
        '    """Return an extra summary value.\n\n'
        "    Returns:\n"
        "        The extra value.\n"
        '    """\n'
        "    return extra_value()\n",
        encoding="utf-8",
    )
    baseline_path = project_copy / "docs/architecture-baseline.json"
    baseline_bytes = baseline_path.read_bytes()
    if output_alias is not None:
        evidence.unlink()
        if output_alias == "symlink":
            evidence.symlink_to(baseline_path)
        else:
            evidence.hardlink_to(baseline_path)
        for _ in range(2):
            refused = check()
            assert refused.returncode != 0
            assert_stage(refused, "architecture-metrics", "FAIL")
            assert baseline_path.read_bytes() == baseline_bytes
            assert "aliases configured baseline" in refused.stderr
            assert evidence.samefile(baseline_path)
        evidence.unlink()

    result = check()
    assert result.returncode != 0
    assert_stage(result, "architecture-metrics", "FAIL")
    assert "error: architecture:" in result.stderr
    assert "rule=architecture.fan_out" in result.stderr
    assert "rule=architecture.fan_in" in result.stderr
    assert any(line == "NOT EXECUTED dependencies" for line in stage_lines(result))
    assert baseline_path.read_bytes() == baseline_bytes

    repeated = check()
    assert repeated.returncode != 0
    assert_stage(repeated, "architecture-metrics", "FAIL")
    assert "rule=architecture.fan_out" in repeated.stderr
    assert "rule=architecture.fan_in" in repeated.stderr
    assert baseline_path.read_bytes() == baseline_bytes


@pytest.mark.e2e
@pytest.mark.parametrize("source", ["src", "src/example"])
def test_rendered_graph_excludes_nested_tests_and_binds_source_scope(
    check: Any, project_copy: Path, source: str
) -> None:
    package = project_copy / "src/example"
    test_root = package / "test_area"
    test_root.mkdir()
    (test_root / "__init__.py").write_text('"""Nested tests."""\n', encoding="utf-8")
    (test_root / "test_values.py").write_text('"""Test data."""\n\nVALUE = 2\n', encoding="utf-8")
    (package / "helper.py").write_text('"""Production helper."""\n\nVALUE = 1\n', encoding="utf-8")
    (package / "graph_probe.py").write_text(
        '"""Known graph edges."""\n\n'
        "from example.helper import VALUE\n"
        "from example.test_area.test_values import VALUE as TEST_VALUE\n\n"
        "TOTAL = VALUE + TEST_VALUE\n",
        encoding="utf-8",
    )
    (project_copy / "tests/test_graph_probe.py").write_text(
        '"""Exercise the graph fixture under the canonical coverage gate."""\n\n'
        "from example.graph_probe import TOTAL\n\n\n"
        "def test_graph_fixture_value() -> None:\n"
        "    assert TOTAL == 3\n",
        encoding="utf-8",
    )
    policy = project_copy / ".ai-python/policy.toml"
    original = policy.read_text(encoding="utf-8")
    selected = (
        original.replace('source = ["src"]', f'source = ["{source}"]', 1)
        .replace('tests = ["tests"]', 'tests = ["tests", "src/example/test_area"]', 1)
        .replace('graph = "flat"', 'graph = "contracts"', 1)
    )
    policy.write_text(selected, encoding="utf-8")

    evidence = project_copy / ".ai-python/evidence/architecture.json"
    result = check()
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(evidence.read_text(encoding="utf-8"))
    assert report["scope"]["source"] == [source]
    assert report["scope"]["exclusions"]["configured_test_roots"] == [
        "tests",
        "src/example/test_area",
    ]
    components = _components(report)
    assert sorted(components) == [
        "example",
        "example.core",
        "example.graph_probe",
        "example.helper",
    ]
    assert components["example.graph_probe"]["imports"] == ["example.helper"]
    assert components["example.graph_probe"]["fan_out"] == 1
    assert components["example.helper"]["fan_in"] == 1
    assert report["metrics"]["summary"]["propagation_cost"] == {
        "reflexive_pairs": 6,
        "nodes": 4,
        "value": 6 / 16,
    }

    (project_copy / "docs/architecture-baseline.json").write_bytes(evidence.read_bytes())
    policy.write_text(
        selected.replace(
            '[architecture.metrics]\ngranularity = "module"',
            '[architecture.metrics]\ngranularity = "module"\n'
            'baseline = "docs/architecture-baseline.json"\nratchet = true',
            1,
        ),
        encoding="utf-8",
    )
    compatible = check()
    assert compatible.returncode == 0, compatible.stdout + compatible.stderr
    current = json.loads(evidence.read_text(encoding="utf-8"))
    assert current["baseline"]["compatible"] is True
    assert current["baseline"]["changes"]["regressions"] == []
