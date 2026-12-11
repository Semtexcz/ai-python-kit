"""Integrity and local routes for the approved Engineering Kit export."""

from __future__ import annotations

import hashlib
import re
import shutil
import stat
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

import pytest

from tests.support import KIT_ROOT, copier_copy, run

KIT = ".ai-python/kit"
SOURCE = KIT_ROOT / "template" / KIT / "engineering"
APPROVED_MANIFEST = "d33a7edc0066ad0a0fe865fbccd059fd46329ccd10e59b16c0da88252dcdba97"
REQUIREMENTS = {
    "eng-arch-01",
    "eng-des-01",
    "eng-dep-01",
    "eng-test-01",
    "eng-qual-01",
    "eng-con-01",
    "eng-sec-01",
    "eng-rev-01",
    "eng-guard-01",
    "eng-evid-01",
}
LINK = re.compile(r"\[[^\]]+\]\(([^)\s]+)\)")
FENCE = re.compile(r"^```[^\n]*\n.*?^```[ \t]*$", re.MULTILINE | re.DOTALL)
HEADING = re.compile(r"^#{1,6} (.+)$", re.MULTILINE)


def _paths_and_hashes(directory: Path) -> dict[str, str]:
    assert directory.is_dir() and not directory.is_symlink()
    entries = {}
    for path in directory.rglob("*"):
        mode = path.lstat().st_mode
        assert stat.S_ISDIR(mode) or stat.S_ISREG(mode), path
        if stat.S_ISREG(mode):
            assert mode & 0o111 == 0, path
            entries[path.relative_to(directory).as_posix()] = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
    parents = {
        str(parent)
        for relative in entries
        for parent in PurePosixPath(relative).parents
        if parent != PurePosixPath(".")
    }
    assert {
        path.relative_to(directory).as_posix() for path in directory.rglob("*") if path.is_dir()
    } == parents
    return entries


def _verify_approved_export(directory: Path) -> None:
    assert (directory / "FORMAT").read_bytes() == b"1\n", "unsupported export format"
    actual = _paths_and_hashes(directory)
    manifest = directory / "MANIFEST.sha256"
    assert actual.pop(manifest.name) == APPROVED_MANIFEST, "manifest digest is not approved"

    expected = {}
    for line in manifest.read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        path = PurePosixPath(name)
        assert not path.is_absolute() and ".." not in path.parts and str(path) == name
        assert name not in expected
        expected[name] = digest
    assert actual.keys() == expected.keys(), "payload paths differ from the approved manifest"
    mismatches = sorted(path for path in expected if actual[path] != expected[path])
    assert not mismatches, f"payload bytes differ at: {', '.join(mismatches)}"
    assert {"README.md", "SOURCES.md", "THIRD_PARTY_NOTICES.md", "LICENSE"} <= actual.keys()


def test_source_snapshot_matches_approved_manifest() -> None:
    _verify_approved_export(SOURCE)


@pytest.mark.parametrize(
    ("case", "diagnostic"),
    [
        ("payload", "payload bytes differ at: requirements.md"),
        ("manifest", "manifest digest is not approved"),
        ("regenerated-manifest", "manifest digest is not approved"),
        ("format", "unsupported export format"),
    ],
)
def test_candidate_export_cannot_substitute_its_own_identity(
    tmp_path: Path, case: str, diagnostic: str
) -> None:
    prior = _paths_and_hashes(SOURCE)
    proposal = tmp_path / "engineering"
    shutil.copytree(SOURCE, proposal)
    if case in {"payload", "regenerated-manifest"}:
        with (proposal / "requirements.md").open("a", encoding="utf-8") as handle:
            handle.write("\nA divergent requirement.\n")
    if case in {"manifest", "regenerated-manifest"}:
        current = _paths_and_hashes(proposal)
        manifest = proposal / "MANIFEST.sha256"
        items = sorted((name, digest) for name, digest in current.items() if name != manifest.name)
        if case == "manifest":
            items.reverse()
        manifest.write_text(
            "".join(f"{digest}  {name}\n" for name, digest in items),
            encoding="utf-8",
        )
        result = run(["sha256sum", "--strict", "--check", manifest.name], cwd=proposal)
        assert result.returncode == 0, result.stdout + result.stderr
    if case == "format":
        (proposal / "FORMAT").write_bytes(b"2\n")

    with pytest.raises(AssertionError, match=diagnostic):
        _verify_approved_export(proposal)
    assert _paths_and_hashes(SOURCE) == prior


def _slug(heading: str) -> str:
    return re.sub(r"[^\w -]", "", heading.lower()).replace(" ", "-")


def _check_routes(path: Path) -> set[tuple[Path, str]]:
    routes = set()
    body = FENCE.sub("", path.read_text(encoding="utf-8"))
    for link in LINK.findall(body):
        target = urlsplit(link)
        if target.scheme or target.netloc:
            continue
        destination = (path.parent / target.path).resolve() if target.path else path.resolve()
        assert destination.exists(), f"{path}: broken path {link}"
        if target.fragment:
            headings = HEADING.findall(FENCE.sub("", destination.read_text(encoding="utf-8")))
            assert target.fragment in {_slug(heading) for heading in headings}, (
                f"{path}: broken anchor {link}"
            )
        routes.add((destination, target.fragment))
    return routes


def test_broken_mandatory_anchor_is_visible_before_activation(tmp_path: Path) -> None:
    project = copier_copy(tmp_path / "project")
    path = project / KIT / "references/engineering-policy.md"
    original = path.read_text(encoding="utf-8")
    assert (project / KIT / "engineering/requirements.md", "eng-arch-01") in _check_routes(path)

    proposal = tmp_path / "proposed-kit"
    shutil.copytree(project / KIT, proposal)
    requirements = proposal / "engineering/requirements.md"
    requirements.write_text(
        requirements.read_text(encoding="utf-8").replace("## ENG-ARCH-01", "## Renamed")
    )
    with pytest.raises(AssertionError, match=r"broken anchor .*#eng-arch-01"):
        _check_routes(proposal / "references/engineering-policy.md")
    assert path.read_text(encoding="utf-8") == original
    _verify_approved_export(project / KIT / "engineering")


@pytest.mark.parametrize("mode", ["init", "adopt"])
def test_render_carries_snapshot_and_routes_without_skill_activation(
    tmp_path: Path,
    mode: str,
) -> None:
    project = copier_copy(tmp_path / mode, creation_mode=mode, profile_scientific=True)
    kit = project / KIT
    engineering = kit / "engineering"
    assert _paths_and_hashes(engineering) == _paths_and_hashes(SOURCE)
    assert not (project / ".ai-engineering").exists()
    assert not (project / ".copier-answers.ai-engineering.yml").exists()

    root = project / "AGENTS.md"
    if mode == "adopt":
        assert not root.exists()
        snippet = (kit / "bootstrap/adopt/AGENTS-snippet.md").read_text(encoding="utf-8")
        root.write_text(
            "## Python engineering workflow"
            + snippet.split("## Python engineering workflow", 1)[1],
            encoding="utf-8",
        )
    initial = _check_routes(root)
    requirements = engineering / "requirements.md"
    policy_map = kit / "references/engineering-policy.md"
    assert {
        (requirements, ""),
        (policy_map, ""),
        (kit / "references/guardrails.md", ""),
        (kit / "references/evidence.md", ""),
    } <= initial
    mapped = _check_routes(policy_map)
    assert {(requirements, anchor) for anchor in REQUIREMENTS} <= mapped
    assert (kit / "references/profiles.md", "") in mapped
    assert (kit / "references/scientific.md", "") in mapped
    assert (kit / "references/scientific.md", "") in _check_routes(kit / "references/profiles.md")
    for folder in (engineering, kit / "references", kit / "skills"):
        for path in folder.rglob("*.md"):
            _check_routes(path)
    _check_routes(kit / "README.md")
    if mode == "init":
        _check_routes(project / "docs/engineering-guidance.md")
