"""Exact interpreter selector and recipe patch-parity behavior."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from tests.support import run, tool_env


def test_kit_recipe_rejects_resolver_patch_drift(render, tmp_path: Path) -> None:
    project = render()
    selector = "3.12.999"
    (project / ".python-version").write_text(f"{selector}\n", encoding="utf-8")
    real_uv = shutil.which("uv")
    assert real_uv is not None
    fake_bin = tmp_path / "fake-bin"
    fake_bin.mkdir()
    fake_uv = fake_bin / "uv"
    fake_uv.write_text(
        "#!/usr/bin/env bash\n"
        'if [[ "${1:-}" == "python" && "${2:-}" == "find" ]]; then\n'
        f'    printf "%s\\n" "{sys.executable}"\n'
        "    exit 0\n"
        "fi\n"
        f'exec "{real_uv}" "$@"\n',
        encoding="utf-8",
    )
    fake_uv.chmod(0o755)
    just = Path(sys.executable).parent / "just"
    result = run(
        [
            just,
            "--justfile",
            ".ai-python/kit/justfile",
            "--working-directory",
            ".",
            "validate",
        ],
        cwd=project,
        env=tool_env({"PATH": f"{fake_bin}:{tool_env()['PATH']}"}),
    )
    assert result.returncode != 0
    assert f"reports {sys.version_info.major}.{sys.version_info.minor}." in result.stderr
    assert f".python-version requires exact patch {selector}" in result.stderr
