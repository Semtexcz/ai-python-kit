"""Preflight checks for adopting the kit into an existing project."""

from __future__ import annotations

import subprocess
from pathlib import Path

from .configuration import _known_config_conflicts


def _git(target: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(target), *args],
        check=False,
        capture_output=True,
        text=True,
    )


def adoption_preflight(target: Path) -> list[str]:
    """Refuse a dirty, colliding, symlinked, or duplicate-config adoption target.

    Checks reuse the read-only native configuration conflict inventory. Tool
    flags and CI checks remain part of the owner's pre-integration review.

    Args:
        target: Existing project directory.

    Returns:
        Human-readable problems.
    """
    problems: list[str] = []
    if not target.is_dir():
        return [f"adoption: target '{target}' is not a directory"]
    inside = _git(target, "rev-parse", "--is-inside-work-tree")
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        return [f"adoption: target '{target}' is not a Git worktree"]
    status = _git(target, "status", "--porcelain")
    if status.returncode != 0:
        problems.append(f"adoption: cannot inspect Git status: {status.stderr.strip()}")
    elif status.stdout.strip():
        problems.append("adoption: target worktree is not clean")
    for relative in (".ai-python", ".copier-answers.ai-python-kit.yml"):
        path = target / relative
        if path.is_symlink():
            problems.append(f"adoption: reserved path '{relative}' is a symlink")
        elif path.exists():
            problems.append(f"adoption: reserved path '{relative}' already exists")
    _known_config_conflicts(target, problems)
    return problems
