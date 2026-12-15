"""The local and rendered CI preparation routes share locked selections."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from tests.support import assert_stage, run, tool_env

pytestmark = pytest.mark.e2e
KIT = ".ai-python/kit"
RECIPE = f"just --justfile {KIT}/justfile --working-directory ."


def _workflow_provision(project: Path, relative: str) -> str:
    workflow = yaml.load((project / relative).read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
    steps = workflow["jobs"]["verify"]["steps"]
    return next(
        (step["run"] for step in steps if step.get("name") == "Provision locked dependencies"), ""
    )


def select_fixture_dependencies(project: Path) -> None:
    """Add the selected group and extra used by the rendered verification tests."""
    policy = project / ".ai-python/policy.toml"
    policy.write_text(
        policy.read_text(encoding="utf-8")
        .replace("verify_groups = []", 'verify_groups = ["project-tools"]')
        .replace("verify_extras = []", 'verify_extras = ["feature"]'),
        encoding="utf-8",
    )
    manifest = project / "pyproject.toml"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace(
            "dev = []",
            'dev = ["colorama==0.4.6"]\nproject-tools = ["jinja2==3.1.6"]\n\n'
            '[project.optional-dependencies]\nfeature = ["pyyaml==6.0.4"]',
        ),
        encoding="utf-8",
    )
    core = project / "src/example/core.py"
    core.write_text(
        core.read_text(encoding="utf-8").replace(
            "from __future__ import annotations\n",
            "from __future__ import annotations\n\nimport yaml\n\nSAFE_LOAD = yaml.safe_load\n",
        ),
        encoding="utf-8",
    )
    with (project / ".ai-python/config/mypy.ini").open("a", encoding="utf-8") as file:
        file.write("\n[mypy-yaml]\nignore_missing_imports = True\n")


def _installed(project: Path, env: dict[str, str]) -> str:
    result = run(
        [
            project / ".ai-python/.venv/bin/python",
            "-c",
            "from importlib.metadata import distributions; "
            "print(sorted((d.metadata['Name'].lower(), d.version) for d in distributions()))",
        ],
        cwd=project,
        env=env,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_local_and_ci_provision_the_same_locked_groups_and_extras(render, tmp_path: Path) -> None:
    local = render()
    ci_command = _workflow_provision(local, ".github/workflows/ci.yml")
    assert ci_command == f"{RECIPE} provision"
    select_fixture_dependencies(local)
    env = tool_env()
    lock = run(["uv", "lock"], cwd=local, env=env)
    assert lock.returncode == 0, lock.stderr
    locked = (local / "uv.lock").read_bytes()
    ci = tmp_path / "ci"
    shutil.copytree(local, ci)

    environments = []
    for project, prepare in ((local, f"{RECIPE} provision"), (ci, ci_command)):
        provision = run(["bash", "-ec", prepare], cwd=project, env=env)
        assert provision.returncode == 0, provision.stdout + provision.stderr
        installed = _installed(project, env)
        assert "('jinja2', '3.1.6')" in installed
        assert "('pyyaml', '6.0.4')" in installed
        assert "'colorama'" not in installed
        check = run(["bash", "-ec", f"{RECIPE} check"], cwd=project, env=env | {"UV_OFFLINE": "1"})
        assert check.returncode == 0, check.stdout + check.stderr
        assert_stage(check, "tests", "PASS")
        assert _installed(project, env) == installed
        assert (project / "uv.lock").read_bytes() == locked
        environments.append(installed)
    assert environments[0] == environments[1]
    assert (local / ".ai-python/evidence/architecture.json").read_bytes() == (
        ci / ".ai-python/evidence/architecture.json"
    ).read_bytes()


def test_empty_cache_fails_with_provisioning_instructions(
    project_copy: Path, tmp_path: Path
) -> None:
    cold = tool_env({"UV_CACHE_DIR": str(tmp_path / "cold-cache"), "UV_OFFLINE": "1"})
    result = run(["bash", "-ec", f"{RECIPE} check"], cwd=project_copy, env=cold)
    assert result.returncode != 0
    assert_stage(result, "config", "FAIL")
    assert "provision" in result.stderr
