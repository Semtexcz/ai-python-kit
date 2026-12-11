"""Tagged Copier updates through the published, staged ownership procedure."""

from __future__ import annotations

import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from tests.support import KIT_ROOT, run

KIT = ".ai-python/kit"
ANSWERS = ".copier-answers.ai-python-kit.yml"
EVIDENCE = f"{KIT}/references/evidence.md"


def _git(cwd: Path, *arguments: str) -> str:
    result = run(["git", *arguments], cwd=cwd)
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout.strip()


def _commit(path: Path, message: str) -> None:
    _git(path, "add", "-A")
    _git(path, "commit", "-qm", message)


def _init_repo(path: Path) -> None:
    _git(path, "init", "-q")
    _git(path, "config", "user.email", "test@example.invalid")
    _git(path, "config", "user.name", "Test")
    _commit(path, "checkpoint")


def _kit_source(tmp_path: Path) -> Path:
    source = tmp_path / "kit source"
    source.mkdir()
    shutil.copy2(KIT_ROOT / "copier.yml", source / "copier.yml")
    shutil.copy2(KIT_ROOT / "_docstrings.jinja", source / "_docstrings.jinja")
    shutil.copytree(KIT_ROOT / "template", source / "template")
    config = source / "copier.yml"
    previous = config.read_text(encoding="utf-8").split(
        "  # Initialization and adoption seeds become project-owned at promotion.\n"
    )
    assert len(previous) == 2
    _, remaining = previous[1].split("\ndisplay_name:", 1)
    config.write_text(previous[0] + "\ndisplay_name:" + remaining, encoding="utf-8")
    _init_repo(source)
    _git(source, "tag", "v0.1.0")
    shutil.copy2(KIT_ROOT / "copier.yml", config)
    return source


def _copy(source: Path, destination: Path, mode: str) -> None:
    result = run(
        [
            sys.executable,
            "-m",
            "copier",
            "copy",
            "--defaults",
            "--vcs-ref",
            "v0.1.0",
            "-d",
            f"creation_mode={mode}",
            source,
            destination,
        ],
        cwd=destination.parent,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def _render(source: Path, project: Path, mode: str = "init") -> None:
    _copy(source, project, "init")
    if mode == "adopt":
        proposal = project.with_name("proposal")
        _copy(source, proposal, "adopt")
        shutil.rmtree(project / KIT)
        shutil.copytree(proposal / KIT, project / KIT)
        shutil.copy2(proposal / ANSWERS, project / ANSWERS)
    _init_repo(project)


def _changed_source(source: Path, *, conflict: bool = False) -> None:
    template = source / "template"
    evidence = template / EVIDENCE
    old = evidence.read_text(encoding="utf-8")
    evidence.write_text(old + "\nTagged update marker.\n", encoding="utf-8")
    if conflict:
        _commit(source, "conflicting upstream edit")
        _git(source, "tag", "v0.2.0")
        return
    (template / f"{KIT}/new.md").write_text("New managed content.\n", encoding="utf-8")
    (template / "README.md.jinja").unlink()
    (template / ".python-version.jinja").chmod(0o755)
    for relative in (
        "AGENTS.md.jinja",
        ".ai-python/policy.toml.jinja",
        ".ai-python/config/ruff.toml.jinja",
        "src/{{ package_path }}/core.py.jinja",
    ):
        (template / relative).write_text("Changed upstream seed.\n", encoding="utf-8")
    (template / "new-project-seed").write_text("Unowned.\n", encoding="utf-8")
    (template / ".ai-python/config/new-native-seed").write_text("Unowned.\n", encoding="utf-8")
    _commit(source, "change managed files and project-owned seeds")
    _git(source, "tag", "v0.2.0")


def _procedure(
    source: Path,
    project: Path,
    mode: str,
    *,
    before_review: str = "",
    before_promote: str = "",
    source_id: str | None = None,
) -> subprocess.CompletedProcess[str]:
    guide = (KIT_ROOT / "docs/lifecycle.md").read_text(encoding="utf-8")
    steps = dict(re.findall(r"```bash\n# update-step: (\w+)\n(.*?)\n```", guide, re.S))
    assert set(steps) == {"stage", "review", "promote"}
    script = "\n".join(
        (steps["stage"], before_review, steps["review"], before_promote, steps["promote"])
    )
    return run(
        ["bash", "-c", script],
        cwd=project,
        env={
            "SOURCE_ID": source_id or str(source),
            "SOURCE_CHECKOUT": str(source),
            "ADOPTED_REVISION": _git(source, "rev-parse", "v0.1.0"),
            "TARGET_REVISION": _git(source, "rev-parse", "v0.2.0"),
            "CREATION_MODE": mode,
            "COPIER_PYTHON": sys.executable,
            "TMPDIR": str(source.parent),
        },
    )


def _inventory(project: Path, *, managed: bool) -> dict[str, tuple[int, bytes]]:
    inventory = {}
    for current, directories, files in os.walk(project):
        parent = Path(current)
        if parent == project:
            directories.remove(".git")
        if not managed and parent == project / ".ai-python":
            directories.remove("kit")
        for name in (*directories, *files):
            path = parent / name
            relative = path.relative_to(project).as_posix()
            if not managed and relative in (ANSWERS, KIT):
                continue
            mode = path.lstat().st_mode
            data = path.read_bytes() if stat.S_ISREG(mode) else b""
            if stat.S_ISLNK(mode):
                data = str(path.readlink()).encode()
            inventory[relative] = (mode, data)
    return inventory


@pytest.mark.parametrize("mode", ["init", "adopt"])
def test_tagged_update_preserves_project_owned_files(tmp_path: Path, mode: str) -> None:
    source = _kit_source(tmp_path)
    project = tmp_path / "consumer project"
    _render(source, project, mode)
    (project / "AGENTS.md").write_text("Locally owned instructions.\n")
    (project / "tests/test_greeting.py").unlink()
    (project / ".ai-python/config/ruff.toml").write_text("# Local native configuration.\n")
    (project / ".ai-docs").mkdir()
    (project / ".ai-docs/notes").write_text("Other kit.\n")
    (project / "uv.lock").write_text("Consumer lock.\n")
    with (project / ".gitignore").open("a") as handle:
        handle.write("\nignored-data\n")
    _commit(project, "reviewed consumer changes")
    (project / "new-project-seed").write_text("Untracked consumer data.\n")
    (project / "ignored-data").write_text("Ignored consumer data.\n")
    (project / "unrelated-empty-directory").mkdir()
    (project / "consumer-link").symlink_to("AGENTS.md")
    before = _inventory(project, managed=False)
    checkpoint = _git(project, "rev-parse", "HEAD")

    before_update = _inventory(project, managed=True)
    _changed_source(source)
    result = _procedure(source, project, mode)
    assert result.returncode == 0, result.stdout + result.stderr
    assert _inventory(project, managed=False) == before
    assert "Tagged update marker." in (project / EVIDENCE).read_text()
    assert (project / KIT / "new.md").read_text() == "New managed content.\n"
    assert yaml.safe_load((project / ANSWERS).read_text())["_commit"] == "v0.2.0"
    assert _git(project, "diff", "--name-only", checkpoint, "HEAD").splitlines() == [
        f"{KIT}/new.md",
        EVIDENCE,
        ANSWERS,
    ]
    _git(project, "revert", "--no-edit", "HEAD")
    assert _inventory(project, managed=True) == before_update


def test_update_conflict_is_visible_and_live_checkpoint_is_preserved(tmp_path: Path) -> None:
    source = _kit_source(tmp_path)
    project = tmp_path / "consumer"
    _render(source, project)
    with (project / EVIDENCE).open("a", encoding="utf-8") as handle:
        handle.write("\nLocal project customization.\n")
    _commit(project, "local customization")
    _changed_source(source, conflict=True)

    before = _inventory(project, managed=True)
    checkpoint = _git(project, "rev-parse", "HEAD")
    result = _procedure(source, project, "init")
    assert result.returncode != 0
    assert "resolve Copier rejects in staging" in result.stderr
    rejects = list(tmp_path.glob(f"tmp.*/project/{EVIDENCE}.rej"))
    assert len(rejects) == 1
    assert "Local project customization." in rejects[0].read_text()
    assert _inventory(project, managed=True) == before
    assert _git(project, "rev-parse", "HEAD") == checkpoint
    assert not _git(project, "status", "--porcelain")


@pytest.mark.parametrize(
    ("case", "diagnostic"),
    [
        ("source", "differs from the approved source"),
        ("lineage", "differs from the approved lineage"),
        ("symlink", "non-regular reserved path"),
        ("ignored", "ignored reserved-path collision"),
        ("empty-directory", "new path collides with existing data"),
        ("unexpected", "unexpected project-owned changes"),
        ("marker", "resolve conflict markers in staging"),
        ("changed-review", "staged checkpoint or reviewed files changed"),
    ],
)
def test_update_refuses_unsafe_candidate_or_lineage(
    tmp_path: Path,
    case: str,
    diagnostic: str,
) -> None:
    source = _kit_source(tmp_path)
    project = tmp_path / "consumer"
    _render(source, project)
    _changed_source(source)
    if case == "symlink":
        (project / KIT / "link").symlink_to("../../AGENTS.md")
    if case == "ignored":
        with (project / ".gitignore").open("a") as handle:
            handle.write(f"\n/{KIT}/new.md\n")
        _commit(project, "reviewed ignore")
        (project / KIT / "new.md").write_text("Ignored local data.\n")
    if case == "empty-directory":
        (project / KIT / "new.md").mkdir()

    before = _inventory(project, managed=True)
    checkpoint = _git(project, "rev-parse", "HEAD")
    result = _procedure(
        source,
        project,
        "adopt" if case == "lineage" else "init",
        source_id="wrong-kit" if case == "source" else None,
        before_review={
            "unexpected": "printf 'Unexpected data\\n' >> README.md",
            "marker": "printf '<<<<<<< conflict\\n' >> \"$kit/new.md\"",
        }.get(case, ""),
        before_promote="printf 'Changed after review\\n' >> \"$kit/new.md\""
        if case == "changed-review"
        else "",
    )
    assert result.returncode != 0
    assert diagnostic in result.stderr, result.stdout + result.stderr
    assert _inventory(project, managed=True) == before
    assert _git(project, "rev-parse", "HEAD") == checkpoint


def test_incompatible_policy_schema_fails_before_acceptance(tmp_path: Path) -> None:
    source = _kit_source(tmp_path)
    project = tmp_path / "project"
    _render(source, project)
    policy = project / ".ai-python/policy.toml"
    policy.write_text(
        policy.read_text(encoding="utf-8").replace("schema = 1", "schema = 2"),
        encoding="utf-8",
    )
    result = run(
        [sys.executable, ".ai-python/kit/adapter/ai_python_policy.py", "validate"],
        cwd=project,
    )
    assert result.returncode == 1
    assert "schema must be 1" in result.stderr
