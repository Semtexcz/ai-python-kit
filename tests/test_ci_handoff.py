"""Non-blocking CI handoff routing, matrix demonstration, and truthful examples."""

from __future__ import annotations

import yaml

from tests.support import KIT_ROOT

KIT = KIT_ROOT / "template/.ai-python/kit"
UPSTREAM = "https://github.com/Semtexcz/ai-software-engineering-kit/issues/5"
MATRIX = ("3.11.18", "3.12.16", "3.13.18", "3.14.11", "3.15.3")


def _text(relative: str) -> str:
    return (KIT_ROOT / relative).read_text(encoding="utf-8")


def test_normal_routing_discovers_nonblocking_handoff_contract() -> None:
    root_agents = _text("template/AGENTS.md.jinja")
    adopt_agents = _text("template/.ai-python/kit/bootstrap/adopt/AGENTS-snippet.md")
    link = ".ai-python/kit/references/evidence.md#non-blocking-ci-handoff"
    for route in (root_agents, adopt_agents):
        assert link in route
        assert "candidate SHA" in route
        assert "one bounded CI run reference" in route
        assert "truthful pending status" in route
        assert "do not wait or poll for remote CI" in route
        assert "exact SHA and required matrix" in route

    implement = _text("template/.ai-python/kit/skills/python-implement/SKILL.md")
    assert "Non-blocking CI handoff" in implement
    assert "../../references/evidence.md#non-blocking-ci-handoff" in implement
    assert "at most one bounded lookup" in implement
    assert "gh run watch" in implement and "repeatedly poll" in implement
    assert "PENDING/PASS/FAIL/NOT EXECUTED/SUPERSEDED" in implement
    assert "Python 3.11–3.15" in implement
    assert "not acceptance" in implement

    verify = _text("template/.ai-python/kit/skills/python-verify/SKILL.md")
    assert "Non-blocking CI handoff and independent verification" in verify
    assert "../../references/evidence.md#non-blocking-ci-handoff" in verify
    assert "matches the exact candidate SHA" in verify
    assert "every required matrix job" in verify
    assert "PENDING, not visible/missing, FAIL or SUPERSEDED CI cannot satisfy acceptance" in verify
    assert "Do not wait or repeatedly poll" in verify

    review = _text("template/.ai-python/kit/skills/python-review/SKILL.md")
    assert "../../references/evidence.md#non-blocking-ci-handoff" in review
    assert "required Python 3.11–3.15 matrix jobs" in review
    assert "Pending, missing/not visible, failed or superseded CI cannot satisfy acceptance" in (
        review
    )
    audit = _text("template/.ai-python/kit/skills/python-audit/SKILL.md")
    assert "pending, missing, failed or superseded runs are not acceptance evidence" in audit

    evidence = _text("template/.ai-python/kit/references/evidence.md")
    assert "## Non-blocking CI handoff" in evidence
    assert UPSTREAM in evidence
    assert "embedded Engineering Kit snapshot is unchanged" in evidence
    assert "scheduler, watcher or polling framework" in evidence
    assert "at most one bounded lookup" in evidence
    assert "`gh run watch`, sleeps, or repeated polling" in evidence
    assert "**PENDING**, **PASS**, **FAIL** and **NOT EXECUTED**" in evidence
    assert "**SUPERSEDED**" in evidence
    assert "Never infer acceptance from a pending, missing or absent result" in evidence
    for version in MATRIX:
        assert version in evidence
    assert "release authorization, merge and issue closure remain separate" in evidence

    guardrails = _text("template/.ai-python/kit/references/guardrails.md")
    assert "Never block an implementation session waiting on remote CI" in guardrails
    assert "gh run watch" in guardrails and "repeated polling" in guardrails
    assert "evidence.md#non-blocking-ci-handoff" in guardrails
    checklist = _text("template/.ai-python/kit/references/review-checklist.md")
    assert "reject pending, missing, failed or" in checklist
    assert "superseded CI as acceptance evidence" in checklist

    verification = _text("docs/reference/verification.md")
    assert UPSTREAM in verification
    assert "Non-blocking CI handoff" in verification
    assert "Pending, missing/not visible, failed or superseded CI cannot satisfy acceptance" in (
        verification
    )
    skills = _text("docs/reference/skills.md")
    assert UPSTREAM in skills
    assert "Non-blocking CI handoff" in skills


def test_maintainer_matrix_and_short_prompt_examples_demonstrate_handoff() -> None:
    workflow = yaml.safe_load(_text(".github/workflows/maintainer.yml"))
    verify = workflow["jobs"]["verify"]
    matrix = verify["strategy"]["matrix"]["include"]
    assert tuple(item["python"] for item in matrix) == MATRIX
    assert tuple(item["minimum"] for item in matrix) == tuple(v[:4] for v in MATRIX)
    text = _text(".github/workflows/maintainer.yml")
    assert "CANDIDATE_SHA: ${{ github.event.pull_request.head.sha || github.sha }}" in text
    assert "ref: ${{ env.CANDIDATE_SHA }}" in text
    assert 'test "$(git rev-parse HEAD)" = "$CANDIDATE_SHA"' in text
    assert "just check" in text
    assert "pytest -m 'e2e and not network'" in text
    assert "just --justfile .ai-python/kit/justfile --working-directory . check" in text
    assert "just validate-skills" in text
    assert "confirm every selected test executed" in text.lower()

    examples = _text("template/.ai-python/kit/references/examples.md")
    assert "## Non-blocking CI handoff scenarios" in examples
    assert "Short implementation task prompt:" in examples
    assert "Do not wait on remote CI" in examples
    assert "Pending handoff" in examples
    assert "all PENDING" in examples
    assert "Acceptance: NOT SATISFIED" in examples
    assert "Failed and superseded verification outcomes" in examples
    assert "NOT ACCEPTED" in examples
    assert "SUPERSEDED" in examples
    assert "NOT EXECUTED" in examples
    assert "3.12.16 FAIL" in examples
