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

from tests.support import KIT_ROOT, assert_stage, run, tool_env
from tests.test_engineering_snapshot import REQUIREMENTS, _check_routes

KIT = ".ai-python/kit"
ANSWERS = ".copier-answers.ai-python-kit.yml"
EVIDENCE = f"{KIT}/references/evidence.md"
RETIRED = f"{KIT}/bootstrap/README.md"
SNAPSHOT = f"{KIT}/engineering/README.md"
BASELINE = "e589afccd401abf399e196d1437f511e341d752c"
CHECK = "just --justfile .ai-python/kit/justfile --working-directory . check"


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


def _copy(source: Path, destination: Path, mode: str, ref: str = "v0.1.0") -> None:
    result = run(
        [
            sys.executable,
            "-m",
            "copier",
            "copy",
            "--defaults",
            "--vcs-ref",
            ref,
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


def _changed_source(source: Path, *, conflict: bool = False, change_snapshot: bool = False) -> None:
    template = source / "template"
    evidence = template / EVIDENCE
    old = evidence.read_text(encoding="utf-8")
    evidence.write_text(old + "\nTagged update marker.\n", encoding="utf-8")
    if conflict:
        _commit(source, "conflicting upstream edit")
        _git(source, "tag", "v0.2.0")
        return
    (template / RETIRED).unlink()
    if change_snapshot:
        with (template / SNAPSHOT).open("a", encoding="utf-8") as handle:
            handle.write("\nDifferent fixture snapshot.\n")
    (template / f"{KIT}/new.md").write_text("New managed content.\n", encoding="utf-8")
    (template / "README.md.jinja").unlink()
    (template / ".python-version.jinja").write_text("3.99.99\n", encoding="utf-8")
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


def _lifecycle(
    project: Path,
    env: dict[str, str],
    *,
    before_review: str = "",
    verification: str = "",
    before_promote: str = "",
) -> subprocess.CompletedProcess[str]:
    guide = (KIT_ROOT / "docs/how-to/lifecycle.md").read_text(encoding="utf-8")
    steps = {
        (kind, name): body
        for kind, name, body in re.findall(
            r"```bash\n# (lifecycle|update|rollback)-step: (\w+)\n(.*?)\n```", guide, re.S
        )
    }
    script = "\n".join(
        (
            steps["lifecycle", "capture"],
            steps[env["OPERATION"], "stage"],
            before_review,
            steps["lifecycle", "review"],
            verification,
            "APPROVED_TREE=$reviewed_tree",  # Simulate the fixture owner's exact-tree decision.
            before_promote,
            steps["lifecycle", "promote"],
        )
    )
    return run(["bash", "-c", script], cwd=project, env=tool_env(env))


def _procedure(
    source: Path,
    project: Path,
    mode: str,
    *,
    before_review: str = "",
    before_promote: str = "",
    source_id: str | None = None,
) -> subprocess.CompletedProcess[str]:
    return _lifecycle(
        project,
        {
            "OPERATION": "update",
            "SOURCE_ID": source_id or str(source),
            "SOURCE_CHECKOUT": str(source),
            "ADOPTED_REVISION": _git(source, "rev-parse", "v0.1.0"),
            "TARGET_REVISION": _git(source, "rev-parse", "v0.2.0"),
            "CREATION_MODE": mode,
            "COPIER_PYTHON": sys.executable,
            "TMPDIR": str(source.parent),
        },
        before_review=before_review,
        before_promote=before_promote,
    )


def _rollback(
    source: Path,
    project: Path,
    mode: str,
    *,
    before_promote: str = "",
) -> subprocess.CompletedProcess[str]:
    return _lifecycle(
        project,
        {
            "OPERATION": "rollback",
            "SOURCE_ID": str(source),
            "SOURCE_CHECKOUT": str(source),
            "ADOPTED_REVISION": _git(source, "rev-parse", "v0.2.0"),
            "TARGET_REVISION": _git(source, "rev-parse", "v0.1.0"),
            "ROLLBACK_COMMIT": _git(project, "rev-parse", "HEAD"),
            "CREATION_MODE": mode,
            "COPIER_PYTHON": sys.executable,
            "TMPDIR": str(source.parent),
        },
        before_promote=before_promote,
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
    (project / ".python-version").write_text("3.12.16\n", encoding="utf-8")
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
    _changed_source(source, change_snapshot=True)
    result = _procedure(source, project, mode)
    assert result.returncode == 0, result.stdout + result.stderr
    assert _inventory(project, managed=False) == before
    assert (project / ".python-version").read_text(encoding="utf-8") == "3.12.16\n"
    assert "Tagged update marker." in (project / EVIDENCE).read_text()
    assert (project / KIT / "new.md").read_text() == "New managed content.\n"
    assert yaml.safe_load((project / ANSWERS).read_text())["_commit"] == "v0.2.0"
    assert _git(project, "diff", "--name-only", checkpoint, "HEAD").splitlines() == [
        RETIRED,
        SNAPSHOT,
        f"{KIT}/new.md",
        EVIDENCE,
        ANSWERS,
    ]
    result = _rollback(source, project, mode)
    assert result.returncode == 0, result.stdout + result.stderr
    assert (project / ".python-version").read_text(encoding="utf-8") == "3.12.16\n"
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


@pytest.mark.parametrize(
    ("case", "diagnostic"),
    [
        ("ignored", "ignored reserved-path collision"),
        ("untracked", "untracked or ignored reserved-path collision"),
        ("empty-directory", "new path collides with existing data"),
        ("branch", "consumer HEAD or branch changed"),
        ("checkpoint", "consumer HEAD or branch changed"),
        ("index", "the consumer index differs from the checkpoint"),
        ("late-ignored", "ignored reserved-path collision"),
        ("worktree-edit", "staged checkpoint or reviewed files changed"),
        ("staged-edit", "staged checkpoint or reviewed files changed"),
        ("approval", "approval does not identify the reviewed tree"),
    ],
)
def test_rollback_refuses_live_collision_or_stale_approval(
    tmp_path: Path, case: str, diagnostic: str
) -> None:
    source = _kit_source(tmp_path)
    project = tmp_path / "consumer"
    _render(source, project)
    _changed_source(source)
    result = _procedure(source, project, "init")
    assert result.returncode == 0, result.stdout + result.stderr
    checkpoint = _git(project, "rev-parse", "HEAD")
    branch = _git(project, "symbolic-ref", "HEAD")
    before_promote = {
        "branch": 'git -C "$consumer" switch -q -c another-branch',
        "checkpoint": 'git -C "$consumer" commit --allow-empty -qm "later checkpoint"',
        "worktree-edit": f"printf 'changed after review\\n' >> {RETIRED}",
        "staged-edit": f"printf 'changed after review\\n' >> {RETIRED}; git add -- {RETIRED}",
        "approval": "APPROVED_TREE=$checkpoint",
        "index": 'printf "Staged project edit.\\n" >> "$consumer/README.md";'
        ' git -C "$consumer" add -- README.md',
        "late-ignored": f'mkdir -p "$consumer/{KIT}/bootstrap";'
        f' printf "Late ignored data.\\n" > "$consumer/{RETIRED}"',
    }.get(case, "")
    if case in {"ignored", "late-ignored"}:
        excludes = project / ".git/info/exclude"
        with excludes.open("a", encoding="utf-8") as handle:
            handle.write(f"\n/{RETIRED}\n")
    if case in {"ignored", "untracked", "empty-directory"}:
        (project / RETIRED).parent.mkdir(exist_ok=True)
    if case in {"ignored", "untracked"}:
        (project / RETIRED).write_text("Consumer data.\n", encoding="utf-8")
        (project / RETIRED).chmod(0o640)
    if case == "empty-directory":
        (project / RETIRED).mkdir()
    before = _inventory(project, managed=True)
    index = _git(project, "ls-files", "-s")
    status = _git(project, "status", "--porcelain=v1", "--ignored")

    result = _rollback(source, project, "init", before_promote=before_promote)
    assert result.returncode == 1
    assert diagnostic in result.stderr, result.stdout + result.stderr
    after = _inventory(project, managed=True)
    if case == "late-ignored":
        assert after.pop(RETIRED)[1] == b"Late ignored data.\n"
        after.pop(f"{KIT}/bootstrap")
        assert RETIRED in _git(project, "status", "--porcelain=v1", "--ignored", "-uall")
    if case == "index":
        mode, previous = before["README.md"]
        assert after.pop("README.md") == (mode, previous + b"Staged project edit.\n")
        before.pop("README.md")
        assert _git(project, "diff", "--cached", "--name-only") == "README.md"
    else:
        assert _git(project, "ls-files", "-s") == index
    if case not in {"late-ignored", "index"}:
        assert _git(project, "status", "--porcelain=v1", "--ignored") == status
    assert after == before
    if case == "checkpoint":
        assert _git(project, "rev-parse", "HEAD^") == checkpoint
        assert _git(project, "log", "-1", "--format=%s") == "later checkpoint"
    else:
        assert _git(project, "rev-parse", "HEAD") == checkpoint
    expected_branch = "refs/heads/another-branch" if case == "branch" else branch
    assert _git(project, "symbolic-ref", "HEAD") == expected_branch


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


def _adopt_baseline(source: Path, project: Path, proposal: Path) -> None:
    shutil.rmtree(project / ".ai-python")
    (project / ANSWERS).unlink()
    (project / "AGENTS.md").write_text("# Existing project instructions\n", encoding="utf-8")
    (project / "justfile").unlink()
    _commit(project, "existing project before baseline adoption")

    _copy(source, proposal, "adopt", BASELINE)
    preflight = run(
        [sys.executable, proposal / KIT / "adapter/ai_python_policy.py", "adoption-preflight", "."],
        cwd=project,
    )
    assert preflight.returncode == 0, preflight.stdout + preflight.stderr
    shutil.copytree(proposal / ".ai-python", project / ".ai-python")
    shutil.copy2(proposal / ANSWERS, project / ANSWERS)
    shutil.copy2(project / KIT / "bootstrap/adopt/justfile", project / "justfile")
    with (project / "AGENTS.md").open("a", encoding="utf-8") as handle:
        snippet = (project / KIT / "bootstrap/adopt/AGENTS-snippet.md").read_text(encoding="utf-8")
        handle.write(
            "\n## Python engineering workflow"
            + snippet.split("## Python engineering workflow", 1)[1]
        )
    _commit(project, "adopt the original Python Kit baseline")


def _assert_migrated_routes(project: Path) -> None:
    kit = project / KIT
    requirements = kit / "engineering/requirements.md"
    policy_map = kit / "references/engineering-policy.md"
    assert {
        (requirements, ""),
        (policy_map, ""),
        (kit / "references/guardrails.md", ""),
        (kit / "references/evidence.md", ""),
    } <= _check_routes(project / "AGENTS.md")
    assert {(requirements, anchor) for anchor in REQUIREMENTS} <= _check_routes(policy_map)
    assert (kit / "references/scientific.md", "") in _check_routes(policy_map)


@pytest.mark.e2e
@pytest.mark.parametrize("mode", ["init", "adopt"])
def test_original_consumer_update_routing_and_coordinated_rollback(
    tmp_path: Path, mode: str
) -> None:
    if shutil.which("gitleaks") is None:
        pytest.skip("gitleaks is required for baseline-consumer lifecycle verification")
    source = KIT_ROOT
    candidate = _git(source, "rev-parse", "HEAD")
    project = tmp_path / "consumer"
    _copy(source, project, "init", BASELINE)
    _init_repo(project)
    if mode == "adopt":
        _adopt_baseline(source, project, tmp_path / "proposal")

    root = project / "AGENTS.md"
    specific = "\n## Lab rules\n\nRetain manually reviewed instrument calibration records.\n"
    prefix = "## Repository decisions\n\nKeep raw input under versioned fixture ownership.\n\n"
    if mode == "init":
        original = root.read_text(encoding="utf-8")
        root.write_text(
            original.replace("## Authority", prefix + "## Authority", 1), encoding="utf-8"
        )
    with root.open("a", encoding="utf-8") as handle:
        handle.write(specific)
    old_root = root.read_text(encoding="utf-8")
    assert f"`{KIT}/references/`" in old_root
    assert "engineering/requirements.md" not in old_root
    old_entries = {p.relative_to(project) for p in (project / KIT / "references").glob("*.md")}
    old_entries.update(p.relative_to(project) for p in (project / KIT / "skills").rglob("SKILL.md"))
    # Owner-reviewed migration from the baseline minor-only selector to an exact patch
    # and the new verified cognitive-complexity tool pin.
    old_pyproject = (project / "pyproject.toml").read_bytes()
    (project / ".python-version").write_text("3.15.3\n", encoding="utf-8")
    baseline_lock = run(["uv", "lock", "--offline"], cwd=project)
    assert baseline_lock.returncode == 0, baseline_lock.stdout + baseline_lock.stderr
    old_lock = (project / "uv.lock").read_bytes()
    manifest = project / "pyproject.toml"
    manifest_text = manifest.read_text(encoding="utf-8")
    assert '    "coverage==7.17.5",\n' in manifest_text
    manifest.write_text(
        manifest_text.replace(
            '    "coverage==7.17.5",\n',
            '    "complexipy==9.0.0",\n    "coverage==7.17.5",\n    "grimp==3.21",\n',
            1,
        ),
        encoding="utf-8",
    )
    lock = run(["uv", "lock", "--offline"], cwd=project)
    assert lock.returncode == 0, lock.stdout + lock.stderr
    _commit(project, "record project-owned calibration rules, metric pin and lock")
    (project / "untracked measurements").write_text("Measurements.\n", encoding="utf-8")
    baseline_inventory = _inventory(project, managed=True)
    baseline_managed = {
        relative: entry
        for relative, entry in baseline_inventory.items()
        if relative == ANSWERS or relative.startswith(f"{KIT}/")
    }
    owned_paths = _inventory(project, managed=False)

    env = {
        "OPERATION": "update",
        "SOURCE_ID": str(source),
        "SOURCE_CHECKOUT": str(source),
        "ADOPTED_REVISION": BASELINE,
        "TARGET_REVISION": candidate,
        "CREATION_MODE": mode,
        "COPIER_PYTHON": sys.executable,
        "TMPDIR": str(tmp_path),
    }
    result = _lifecycle(project, env, verification=CHECK)
    assert result.returncode == 0, result.stdout + result.stderr
    assert_stage(result, "architecture", "PASS")
    assert_stage(result, "architecture-metrics", "PASS")
    assert_stage(result, "tests", "PASS")
    assert_stage(result, "online.vulnerabilities", "SKIP")
    update = _git(project, "rev-parse", "HEAD")
    assert _inventory(project, managed=False) == owned_paths
    assert root.read_text(encoding="utf-8") == old_root
    assert all((project / path).is_file() for path in old_entries)
    snapshot = "97584ea517395e5d5d3e062bd858959ca1445cbb"
    assert _git(project, "rev-parse", f"HEAD:{KIT}/engineering") == snapshot

    # Simulate the owner's reviewed merge into the maintained route.
    if mode == "init":
        seed = _git(source, "show", f"{candidate}:template/AGENTS.md.jinja")
        start = old_root.index("## Authority")
        heading = "## Authority and required guidance"
        migrated = old_root[:start] + seed[seed.index(heading) :] + "\n" + specific
        assert prefix in migrated
    else:
        current = (project / KIT / "bootstrap/adopt/AGENTS-snippet.md").read_text(encoding="utf-8")
        heading = "## Python engineering workflow"
        block = heading + current.split(heading, 1)[1]
        start = old_root.index(heading)
        end = old_root.index(specific, start)
        migrated = old_root[:start] + block + old_root[end:]
    root.write_text(migrated, encoding="utf-8")
    assert specific in migrated
    assert migrated.count(CHECK) == 1
    _assert_migrated_routes(project)
    _git(project, "add", "--", "AGENTS.md")
    _git(project, "commit", "-qm", "owner-reviewed routing migration")
    assert _git(project, "diff", "--name-only", update, "HEAD") == "AGENTS.md"
    route_review = tmp_path / "route-review"
    _git(project, "worktree", "add", "--detach", str(route_review), "HEAD")
    result = run(["bash", "-ec", CHECK], cwd=route_review, env=tool_env())
    assert result.returncode == 0, result.stdout + result.stderr
    assert_stage(result, "tests", "PASS")
    assert not _git(project, "status", "--porcelain", "--untracked-files=no")

    # Represent a separately reviewed project-owned rollback on a maintenance branch.
    _git(project, "switch", "-qc", "rollback-review")
    root.write_text(old_root, encoding="utf-8")
    manifest.write_bytes(old_pyproject)
    (project / "uv.lock").write_bytes(old_lock)
    _git(project, "add", "--", "AGENTS.md", "pyproject.toml", "uv.lock")
    _git(
        project,
        "commit",
        "-qm",
        "owner-reviewed restoration of baseline routing and metric pin",
    )
    result = _lifecycle(
        project,
        env
        | {
            "OPERATION": "rollback",
            "ADOPTED_REVISION": candidate,
            "TARGET_REVISION": BASELINE,
            "ROLLBACK_COMMIT": update,
        },
        verification=CHECK,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert_stage(result, "architecture", "PASS")
    assert_stage(result, "tests", "PASS")
    assert not (project / KIT / "engineering").exists()
    assert root.read_text(encoding="utf-8") == old_root
    assert manifest.read_bytes() == old_pyproject
    assert (project / "uv.lock").read_bytes() == old_lock
    restored = {
        relative: entry
        for relative, entry in _inventory(project, managed=True).items()
        if relative == ANSWERS or relative.startswith(f"{KIT}/")
    }
    assert restored == baseline_managed
