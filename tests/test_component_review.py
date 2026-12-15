"""Workflow routing and semantic-review controls for component metrics."""

from __future__ import annotations

from pathlib import Path

from tests.support import (
    DEFAULT_PYPROJECT,
    KIT_ROOT,
    base_policy,
    write_full_project,
)
from tests.test_metrics_gates import _metric_check, _module_source, _project

KIT = KIT_ROOT / "template/.ai-python/kit"


def _text(relative: str) -> str:
    return (KIT / relative).read_text(encoding="utf-8")


def test_bounded_workflows_route_to_policy_requirements_and_dispositions() -> None:
    root_agents = (KIT_ROOT / "template/AGENTS.md.jinja").read_text(encoding="utf-8")
    adopt_agents = _text("bootstrap/adopt/AGENTS-snippet.md")
    for route in (root_agents, adopt_agents):
        assert "engineering/requirements.md" in route
        assert "engineering-policy.md" in route
        assert "guardrails.md" in route
        assert "evidence.md" in route
        assert "component-metric review triggers" in route
        assert "Do not raise" in route
        assert "human approver" in route

    implement = _text("skills/python-implement/SKILL.md")
    assert "../../engineering/tasks.md#design-and-architecture" in implement
    assert "../../references/engineering-policy.md" in implement
    assert "../../references/evidence.md" in implement
    assert "[review]" in implement
    assert "alternatives" in implement and "proportionate" in implement
    assert "disposition" in implement.lower()
    assert "mechanically split" in implement
    assert "Do not raise thresholds" in implement

    review = _text("skills/python-review/SKILL.md")
    assert "REVIEW metrics:" in review
    assert "missing disposition is not full acceptance" in review
    assert "semantic review" in review and "green" in review.lower()
    assert "mechanically split" in review
    assert "baseline" in review
    assert "approve your own change" in review

    architecture = _text("skills/python-architecture/SKILL.md")
    assert "[review]" in architecture
    assert "Mechanical splitting" in architecture or "mechanical splitting" in architecture
    assert "alternatives" in architecture
    assert "cohesion" in architecture
    assert "reviewing-code-modularity-skill/SKILL.md" in architecture

    audit = _text("skills/python-audit/SKILL.md")
    assert "component metric triggers" in audit
    assert "baseline" in audit
    assert "green deterministic gate" in audit
    assert "mechanical splitting" in audit

    verify = _text("skills/python-verify/SKILL.md")
    assert "REVIEW metrics:" in verify and "EXCEPTION metrics:" in verify
    assert "missing disposition" in verify
    assert "semantic architecture acceptance" in verify

    checklist = " ".join(_text("references/review-checklist.md").split())
    assert "REVIEW metrics:" in checklist
    assert "missing disposition" in checklist
    assert "state transitions" in checklist
    assert "mechanical splitting" in checklist
    assert "green deterministic gate" in checklist

    evidence = " ".join(_text("references/evidence.md").split())
    assert "component-metric `REVIEW metrics:` trigger" in evidence
    assert "metric baselines" in evidence
    assert "missing disposition" in evidence

    guardrails = _text("references/guardrails.md")
    assert "Never raise `[review]` thresholds" in guardrails
    assert "approve your own exception" in guardrails
    assert "authenticate human approval" in guardrails

    examples = _text("references/examples.md")
    assert "1,687-line" in examples
    assert "Positive control" in examples
    assert "Negative control" in examples
    assert "mechanically split" in examples


def test_synthetic_growth_justified_component_and_mechanical_split_controls(
    tmp_path: Path,
) -> None:
    growth = _project(tmp_path / "growth", _module_source(1687))
    growth_result = _metric_check(growth)
    assert growth_result.returncode == 1
    assert "metric=module_lines observed=1687" in growth_result.stderr
    assert "threshold=600" in growth_result.stderr

    cohesive = _project(tmp_path / "cohesive", _module_source(486))
    cohesive_result = _metric_check(cohesive)
    assert cohesive_result.returncode == 0, cohesive_result.stdout + cohesive_result.stderr
    assert "REVIEW metrics:" in cohesive_result.stdout
    assert "metric=module_lines observed=486" in cohesive_result.stdout
    assert "threshold=400" in cohesive_result.stdout
    assert "error: metrics:" not in cohesive_result.stderr

    core_lines = [
        '"""Single pipeline state."""',
        "",
        "_STATE: dict[str, int] = {}",
    ]
    core_lines.extend(
        f"# pipeline state field {index} owned by this transaction engine"
        for index in range(250 - len(core_lines))
    )
    steps_lines = [
        '"""Steps for the same pipeline state."""',
        "",
        "from example.core import _STATE",
        "",
        "",
        "def bump(key: str) -> None:",
        '    """Mutate the private state owned by the sibling module."""',
        "    _STATE[key] = _STATE.get(key, 0) + 1",
    ]
    steps_lines.extend(
        f"# pipeline step {index} requires lock-step edits with core.py"
        for index in range(250 - len(steps_lines))
    )
    split = write_full_project(
        tmp_path / "split",
        policy=base_policy(),
        pyproject=DEFAULT_PYPROJECT,
        source_files={
            "core.py": "\n".join(core_lines) + "\n",
            "steps.py": "\n".join(steps_lines) + "\n",
        },
    )
    split_result = _metric_check(split)
    assert split_result.returncode == 0, split_result.stdout + split_result.stderr
    assert "metric=module_lines" not in split_result.stdout
    assert "metric=function_lines" not in split_result.stdout
    assert "error: metrics:" not in split_result.stderr
    assert (split / "src/example/core.py").read_text(encoding="utf-8").splitlines().__len__() == 250
    assert (split / "src/example/steps.py").read_text(
        encoding="utf-8"
    ).splitlines().__len__() == 250
    assert "from example.core import _STATE" in (split / "src/example/steps.py").read_text(
        encoding="utf-8"
    )
