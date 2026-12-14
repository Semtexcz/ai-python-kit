"""Validate project policy, architecture, and repository layout."""

from __future__ import annotations

import configparser
import re
import subprocess
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

from .dependency_rules import RESERVED_GROUP, validate_verification_requirements
from .docstrings import (
    DOCSTRING_CATEGORIES,
    DOCSTRING_DETAILS,
    DOCSTRING_FORMATS,
    DOCSTRING_SCOPES,
    validate_native_docstrings,
)
from .policy import CONFIG_DIR, Policy, read_toml, repo_path, table, validate_exceptions

PROFILES = frozenset(
    {
        "library",
        "cli",
        "scientific",
        "backend",
        "desktop",
        "automation",
        "data-processing",
    }
)
QUALITY_LEVELS = frozenset({"minimal", "standard", "strict"})
ARCHITECTURE_STYLES = frozenset({"modular", "layered", "hexagonal", "custom"})
GRAPH_MODES = frozenset({"contracts", "flat"})
DEPENDENCY_MODES = frozenset({"reuse-first", "balanced", "minimal", "stdlib-only"})
ANNOTATION_SCOPES = frozenset({"public", "production", "custom"})


TEST_CATEGORIES = frozenset({"unit", "integration", "regression", "property", "end_to_end"})


POLICY_KEYS = frozenset(
    {
        "schema",
        "profiles",
        "quality",
        "project",
        "architecture",
        "dependencies",
        "typing",
        "docstrings",
        "testing",
        "review",
        "exceptions",
    }
)
POLICY_SECTION_KEYS = {
    "project": {"package", "source", "tests", "verify_groups", "verify_extras"},
    "architecture": {"style", "reference", "graph"},
    "dependencies": {
        "runtime",
        "development",
        "approve_runtime_additions",
        "approve_development_additions",
    },
    "typing": {"annotation_scope", "scope_reference"},
    "docstrings": {"format", "scope", "public_detail", "private_detail", "language", "categories"},
    "testing": {"categories", "plugins"},
    "review": {"function_lines", "module_lines"},
}


NATIVE_CONFIG_FILES = (
    "ruff.toml",
    "mypy.ini",
    "flake8.ini",
    "importlinter.ini",
    "gitleaks.toml",
    "pytest.ini",
    "coverage.ini",
)
NATIVE_CONFIG_PATHS = {
    "ruff": "ruff.toml",
    "mypy": "mypy.ini",
    "pytest": "pytest.ini",
    "coverage": "coverage.ini",
}
DUPLICATE_CONFIG_FILES = {
    "ruff.toml": "ruff.toml",
    ".ruff.toml": "ruff.toml",
    "mypy.ini": "mypy.ini",
    ".flake8": "flake8.ini",
    ".coveragerc": "coverage.ini",
    ".gitleaks.toml": "gitleaks.toml",
    "importlinter.ini": "importlinter.ini",
    ".importlinter": "importlinter.ini",
    "pytest.ini": "pytest.ini",
    "tox.ini": "pytest.ini",
}
SUPPORTED_PYTHON_SERIES = ("3.11", "3.12", "3.13", "3.14", "3.15")
PYTHON_PATCH_PATTERN = re.compile(r"^3\.(11|12|13|14|15)\.(0|[1-9][0-9]*)$")
PACKAGE_PATTERN = re.compile(r"^[a-z_][a-z0-9_]*(\.[a-z_][a-z0-9_]*)*$")
VERIFICATION_COMMAND = "just --justfile .ai-python/kit/justfile"


def _require_table(data: dict[str, Any], key: str, problems: list[str]) -> dict[str, Any]:
    value = data.get(key)
    if not isinstance(value, dict):
        problems.append(f"policy: missing [{key}] table or value is not a table")
        return {}
    unknown = value.keys() - POLICY_SECTION_KEYS[key]
    if unknown:
        problems.append(f"policy: [{key}] has unknown keys: {', '.join(sorted(unknown))}")
    return value


def _require_keys(
    table: dict[str, Any], name: str, keys: Iterable[str], problems: list[str]
) -> None:
    for key in keys:
        if key not in table:
            problems.append(f"policy: [{name}] is missing '{key}'")


def _enum(
    table: dict[str, Any],
    name: str,
    key: str,
    choices: frozenset[str],
    problems: list[str],
) -> None:
    value = table.get(key)
    if not isinstance(value, str) or value not in choices:
        problems.append(
            f"policy: [{name}].{key} must be one of {', '.join(sorted(choices))}",
        )


def _string_list(
    table: dict[str, Any],
    name: str,
    key: str,
    problems: list[str],
    *,
    allow_empty: bool = False,
) -> list[str]:
    value = table.get(key)
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        problems.append(f"policy: [{name}].{key} must be an array of strings")
        return []
    if not allow_empty and not value:
        problems.append(f"policy: [{name}].{key} must not be empty")
    if len(set(value)) != len(value):
        problems.append(f"policy: [{name}].{key} must not contain duplicates")
    return value


def _known_config_conflicts(root: Path, problems: list[str]) -> None:
    for name, canonical in DUPLICATE_CONFIG_FILES.items():
        path = root / name
        if path.exists():
            problems.append(
                f"duplicate native configuration '{name}'; redirect it to "
                f"{CONFIG_DIR / canonical} or remove it",
            )
    pyproject_path = root / "pyproject.toml"
    if pyproject_path.exists():
        pyproject = read_toml(pyproject_path)
        tool = table(pyproject, "tool")
        for owner, canonical in NATIVE_CONFIG_PATHS.items():
            section = tool.get(owner)
            if isinstance(section, dict) and section:
                problems.append(
                    f"duplicate [tool.{owner}] in pyproject.toml; move it to "
                    f"{CONFIG_DIR / canonical} or the documented native path",
                )
    setup_cfg = root / "setup.cfg"
    if setup_cfg.exists():
        parser = configparser.ConfigParser()
        parser.read(setup_cfg)
        for section in ("mypy", "flake8", "pytest", "coverage:run", "coverage:report"):
            if parser.has_section(section):
                problems.append(
                    f"duplicate [{section}] in setup.cfg; redirect it to the kit config",
                )


def _declared_python_minimum(pyproject: dict[str, Any], problems: list[str]) -> str | None:
    requires = table(pyproject, "project").get("requires-python")
    if not isinstance(requires, str) or not requires.strip():
        problems.append(
            "policy: pyproject.toml [project].requires-python must declare a supported minimum",
        )
        return None
    minimum: tuple[int, int] | None = None
    for clause in requires.split(","):
        matched = re.fullmatch(r"\s*(>=|~=)\s*(\d+)\.(\d+)(?:\.\d+)?\s*", clause)
        if matched:
            candidate = (int(matched.group(2)), int(matched.group(3)))
            if minimum is None or candidate > minimum:
                minimum = candidate
    if minimum is None:
        problems.append(
            f"policy: pyproject.toml requires-python '{requires}' must declare a supported "
            "lower bound such as '>=3.11'",
        )
        return None
    series = f"{minimum[0]}.{minimum[1]}"
    if series not in SUPPORTED_PYTHON_SERIES:
        problems.append(
            f"policy: pyproject.toml requires-python minimum {series} is unsupported; "
            "supported stable series are 3.11-3.15",
        )
        return None
    return series


def _validate_selector_text(selector: str, minimum: str | None, problems: list[str]) -> None:
    if not PYTHON_PATCH_PATTERN.fullmatch(selector):
        if selector in SUPPORTED_PYTHON_SERIES:
            problems.append(
                f".python-version must select an exact supported CPython patch "
                f"(3.11-3.15), not minor-only '{selector}'; migrate it explicitly per "
                ".ai-python/kit/references/engineering-policy.md"
                "#python-compatibility-and-verification",
            )
        elif re.fullmatch(r"3\.\d+\.\d+", selector):
            problems.append(
                f"unsupported Python version '{selector}' in .python-version; "
                "supported stable series are 3.11-3.15",
            )
        else:
            problems.append(
                f".python-version must select an exact supported CPython patch such as "
                f"3.15.3; found '{selector}'",
            )
        return
    if minimum is not None:
        selected_series = ".".join(selector.split(".")[:2])
        if selected_series < minimum:
            problems.append(
                f".python-version selects Python {selector} below the requires-python "
                f"minimum {minimum}",
            )


def _validate_native_python_targets(root: Path, minimum: str, problems: list[str]) -> None:
    ruff_path = root / CONFIG_DIR / "ruff.toml"
    if ruff_path.is_file():
        actual_target = read_toml(ruff_path).get("target-version")
        expected_target = f"py{minimum.replace('.', '')}"
        if actual_target != expected_target:
            problems.append(
                f"{CONFIG_DIR / ruff_path.name}: target-version must be "
                f"'{expected_target}' to match requires-python minimum {minimum}",
            )
    mypy_path = root / CONFIG_DIR / "mypy.ini"
    if mypy_path.is_file():
        parser = configparser.ConfigParser(interpolation=None)
        try:
            parser.read(mypy_path, encoding="utf-8")
        except configparser.Error as exc:
            problems.append(f"{CONFIG_DIR / mypy_path.name}: invalid configuration: {exc}")
        else:
            actual_version = parser.get("mypy", "python_version", fallback="").strip()
            if actual_version != minimum:
                problems.append(
                    f"{CONFIG_DIR / mypy_path.name}: python_version must be '{minimum}' "
                    f"to match requires-python minimum {minimum}",
                )


def _validate_python_compatibility(root: Path, problems: list[str]) -> None:
    pyproject_path = root / "pyproject.toml"
    minimum = (
        _declared_python_minimum(read_toml(pyproject_path), problems)
        if pyproject_path.is_file()
        else None
    )
    selector_path = root / ".python-version"
    if not selector_path.is_file():
        problems.append("policy: missing .python-version exact verification selector")
    else:
        selector = selector_path.read_text(encoding="utf-8").strip()
        _validate_selector_text(selector, minimum, problems)
    if minimum is not None:
        _validate_native_python_targets(root, minimum, problems)


def _package_root(
    root: Path, source_paths: Sequence[str], package: str, problems: list[str]
) -> Path | None:
    package_rel = Path(*package.split("."))
    candidates: list[Path] = []
    for source in source_paths:
        base = root / source
        nested = base / package_rel
        if nested.is_dir():
            candidates.append(nested)
        elif base.is_dir() and base.name == package.split(".")[0]:
            candidates.append(base)
    unique = sorted({path.resolve() for path in candidates})
    if len(unique) > 1:
        problems.append(f"policy: package '{package}' is ambiguous across source roots")
        return None
    return unique[0] if unique else None


def _immediate_children(package_root: Path) -> list[str]:
    children: list[str] = []
    for child in sorted(package_root.iterdir()):
        if child.name == "__init__.py" or child.name.startswith("."):
            continue
        if child.is_file() and child.suffix == ".py":
            children.append(child.stem)
        elif child.is_dir() and (child / "__init__.py").is_file():
            children.append(child.name)
    return children


def _validate_architecture(
    root: Path,
    policy: Policy,
    project: dict[str, Any],
    source_paths: Sequence[str],
    problems: list[str],
) -> None:
    architecture = _require_table(policy.data, "architecture", problems)
    _require_keys(architecture, "architecture", ("style", "reference", "graph"), problems)
    _enum(architecture, "architecture", "style", ARCHITECTURE_STYLES, problems)
    _enum(architecture, "architecture", "graph", GRAPH_MODES, problems)
    reference = architecture.get("reference")
    if isinstance(reference, str) and reference.strip():
        reference_path = repo_path(root, reference)
        if reference_path is None or not reference_path.is_file():
            problems.append(f"policy: architecture.reference '{reference}' is not a file")
        elif not reference_path.read_text(encoding="utf-8").strip():
            problems.append(f"policy: architecture.reference '{reference}' is empty")
    else:
        problems.append("policy: [architecture].reference must be a non-empty path")

    importlinter = root / CONFIG_DIR / "importlinter.ini"
    if not importlinter.is_file():
        problems.append(f"policy: missing native contract file {importlinter}")
        return
    parser = configparser.ConfigParser()
    parser.read(importlinter)
    contracts = [
        section for section in parser.sections() if section.startswith("importlinter:contract:")
    ]
    root_package = parser.get("importlinter", "root_package", fallback="")
    package = project.get("package")
    if root_package != package:
        problems.append(
            f"{importlinter}: root_package '{root_package}' does not match "
            f"policy package '{package}'",
        )
    graph = architecture.get("graph")
    if graph == "contracts" and not contracts:
        problems.append(f"{importlinter}: contract mode requires at least one contract")
    if architecture.get("style") == "custom" and graph != "contracts":
        problems.append('policy: custom architecture requires graph = "contracts"')
    if graph == "flat":
        package_root = _package_root(root, source_paths, str(package), problems)
        if package_root is not None:
            children = _immediate_children(package_root)
            if len(children) > 1:
                problems.append(
                    "policy: flat graph is invalid because the package has "
                    f"{len(children)} immediate importable children ({', '.join(children)}); "
                    'add contracts and set graph = "contracts"',
                )


def _validate_project(root: Path, policy: Policy, problems: list[str]) -> dict[str, Any]:
    project = _require_table(policy.data, "project", problems)
    _require_keys(
        project,
        "project",
        ("package", "source", "tests", "verify_groups", "verify_extras"),
        problems,
    )
    package = project.get("package")
    if not isinstance(package, str) or not PACKAGE_PATTERN.fullmatch(package):
        problems.append("policy: [project].package must be a dotted Python identifier")
        package = ""
    source_paths = _string_list(project, "project", "source", problems)
    test_paths = _string_list(project, "project", "tests", problems)
    for value in source_paths + test_paths:
        resolved = repo_path(root, value)
        if resolved is None or not resolved.exists():
            problems.append(f"policy: path '{value}' is not a real repository path")
    if package and source_paths:
        package_root = _package_root(root, source_paths, package, problems)
        if package_root is None:
            problems.append(
                f"policy: package '{package}' was not found under {source_paths}",
            )

    pyproject_path = root / "pyproject.toml"
    if not pyproject_path.is_file():
        problems.append("policy: missing project pyproject.toml for dependency checks")
        return project
    pyproject = read_toml(pyproject_path)
    project_table = table(pyproject, "project")
    groups = table(pyproject, "dependency-groups")
    extras = table(project_table, "optional-dependencies")
    _validate_verify_targets(project, groups, extras, problems)
    validate_verification_requirements(pyproject, problems)
    return project


def _validate_verify_targets(
    project: dict[str, Any],
    groups: dict[str, Any],
    extras: dict[str, Any],
    problems: list[str],
) -> None:
    verify_groups = _string_list(project, "project", "verify_groups", problems, allow_empty=True)
    verify_extras = _string_list(project, "project", "verify_extras", problems, allow_empty=True)
    if RESERVED_GROUP in verify_groups:
        problems.append(
            f"policy: verify_groups must not list the reserved '{RESERVED_GROUP}' group",
        )
    for group in verify_groups:
        if group != RESERVED_GROUP and group not in groups:
            problems.append(f"policy: verify_groups references unknown group '{group}'")
    for extra in verify_extras:
        if extra not in extras:
            problems.append(f"policy: verify_extras references unknown extra '{extra}'")


def _validate_dependencies_table(policy: Policy, problems: list[str]) -> None:
    dependencies = _require_table(policy.data, "dependencies", problems)
    _enum(dependencies, "dependencies", "runtime", DEPENDENCY_MODES, problems)
    _enum(dependencies, "dependencies", "development", DEPENDENCY_MODES, problems)
    for key in ("approve_runtime_additions", "approve_development_additions"):
        if not isinstance(dependencies.get(key), bool):
            problems.append(f"policy: [dependencies].{key} must be a boolean")


def _validate_typing_table(policy: Policy, problems: list[str]) -> None:
    typing = _require_table(policy.data, "typing", problems)
    _enum(typing, "typing", "annotation_scope", ANNOTATION_SCOPES, problems)
    reference = typing.get("scope_reference", "")
    if not isinstance(reference, str):
        problems.append("policy: [typing].scope_reference must be a string")
        return
    if typing.get("annotation_scope") != "custom":
        return
    if not reference.strip():
        problems.append("policy: custom typing scope requires scope_reference")
        return
    path = repo_path(policy.root, reference)
    if path is None or not path.is_file():
        problems.append(f"policy: typing.scope_reference '{reference}' is not a file")


def _validate_docstring_table(policy: Policy, problems: list[str]) -> None:
    docstrings = _require_table(policy.data, "docstrings", problems)
    _enum(docstrings, "docstrings", "format", DOCSTRING_FORMATS, problems)
    _enum(docstrings, "docstrings", "scope", DOCSTRING_SCOPES, problems)
    _enum(docstrings, "docstrings", "public_detail", DOCSTRING_DETAILS, problems)
    _enum(docstrings, "docstrings", "private_detail", DOCSTRING_DETAILS, problems)
    language = docstrings.get("language")
    if not isinstance(language, str) or not language.strip():
        problems.append("policy: [docstrings].language must be a non-empty string")
    custom = docstrings.get("scope") == "custom"
    if not custom and "categories" not in docstrings:
        return
    categories = _string_list(
        docstrings, "docstrings", "categories", problems, allow_empty=not custom
    )
    unknown = set(categories) - DOCSTRING_CATEGORIES
    if unknown:
        problems.append(
            "policy: [docstrings].categories has unsupported values: " + ", ".join(sorted(unknown)),
        )


def _validate_testing_table(policy: Policy, problems: list[str]) -> None:
    testing = _require_table(policy.data, "testing", problems)
    categories = _string_list(testing, "testing", "categories", problems)
    unknown = set(categories) - TEST_CATEGORIES
    if unknown:
        problems.append(
            "policy: [testing].categories has unsupported values: " + ", ".join(sorted(unknown)),
        )
    plugins = _string_list(testing, "testing", "plugins", problems, allow_empty=True)
    if not all(plugin.strip() for plugin in plugins):
        problems.append("policy: [testing].plugins must not contain blank names")


def _validate_review_table(policy: Policy, problems: list[str]) -> None:
    if "review" not in policy.data:
        return
    review = _require_table(policy.data, "review", problems)
    for key in sorted(review.keys() & POLICY_SECTION_KEYS["review"]):
        value = review[key]
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            problems.append(f"policy: [review].{key} must be a positive integer")


def _validate_engineering_tables(policy: Policy, problems: list[str]) -> None:
    _validate_dependencies_table(policy, problems)
    _validate_typing_table(policy, problems)
    _validate_docstring_table(policy, problems)
    _validate_testing_table(policy, problems)
    _validate_review_table(policy, problems)


def _validate_policy_header(data: dict[str, Any], problems: list[str]) -> None:
    unknown = set(data) - POLICY_KEYS
    if unknown:
        problems.append(f"policy: unknown keys: {', '.join(sorted(unknown))}")
    if type(data.get("schema")) is not int or data["schema"] != 1:
        problems.append("policy: schema must be 1")
    profiles = data.get("profiles")
    if not isinstance(profiles, list) or not all(isinstance(profile, str) for profile in profiles):
        problems.append("policy: profiles must be an array of strings")
    else:
        if not profiles:
            problems.append("policy: profiles must not be empty")
        if len(set(profiles)) != len(profiles):
            problems.append("policy: profiles must not contain duplicates")
        unsupported = set(profiles) - PROFILES
        if unsupported:
            problems.append(
                "policy: unsupported profiles: " + ", ".join(sorted(unsupported)),
            )
    quality = data.get("quality")
    if not isinstance(quality, str) or quality not in QUALITY_LEVELS:
        problems.append("policy: quality must be minimal, standard, or strict")


def _validate_native_references(root: Path, problems: list[str]) -> None:
    for name in NATIVE_CONFIG_FILES:
        path = root / CONFIG_DIR / name
        if not path.is_file():
            problems.append(f"policy: missing native config {path}")
    agents = root / "AGENTS.md"
    if not agents.is_file():
        problems.append("policy: missing root AGENTS.md routing instructions")
    elif VERIFICATION_COMMAND not in agents.read_text(encoding="utf-8"):
        problems.append(f"policy: AGENTS.md must reference '{VERIFICATION_COMMAND}'")
    if not (root / ".copier-answers.ai-python-kit.yml").is_file():
        problems.append("policy: missing .copier-answers.ai-python-kit.yml lineage file")


def validate_policy(policy: Policy) -> list[str]:
    """Validate policy shape, cross-references, native files, and exceptions.

    Args:
        policy: Parsed policy and project root.

    Returns:
        Human-readable problems; an empty list means the policy is valid.
    """
    problems: list[str] = []
    _validate_policy_header(policy.data, problems)
    project = _validate_project(policy.root, policy, problems)
    source_paths = project.get("source")
    resolved_sources = (
        [source for source in source_paths if isinstance(source, str)]
        if isinstance(source_paths, list)
        else []
    )
    _validate_architecture(policy.root, policy, project, resolved_sources, problems)
    _validate_engineering_tables(policy, problems)
    validate_exceptions(policy, problems)
    _known_config_conflicts(policy.root, problems)
    _validate_native_references(policy.root, problems)
    validate_native_docstrings(policy, problems)
    _validate_python_compatibility(policy.root, problems)
    return problems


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
