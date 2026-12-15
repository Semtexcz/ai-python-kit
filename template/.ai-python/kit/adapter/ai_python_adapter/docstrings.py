"""Check docstring presence and validate native style selections."""

from __future__ import annotations

import ast
import configparser
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .policy import CONFIG_DIR, AdapterError, Policy, read_toml, table

DOCSTRING_FORMATS = frozenset({"google", "numpy", "sphinx", "pep257"})
DOCSTRING_SCOPES = frozenset({"public", "all", "custom"})
DOCSTRING_DETAILS = frozenset({"summary", "standard", "detailed"})
DOCSTRING_CATEGORIES = frozenset(
    {"modules", "classes", "functions", "methods", "properties", "tests"}
)


def _ruff_convention(path: Path) -> object:
    visited: set[Path] = set()
    while path not in visited:
        visited.add(path)
        config = read_toml(path)
        lint = table(config, "lint")
        for options in (lint, config):
            style = table(options, "pydocstyle")
            if "convention" in style:
                return style["convention"]
        parent = config.get("extend")
        if not isinstance(parent, str) or not parent:
            return None
        path = (path.parent / Path(parent).expanduser()).resolve()
    raise AdapterError(f"{path}: cyclic Ruff config extension")


def validate_native_docstrings(policy: Policy, problems: list[str]) -> None:
    """Check the selected native conventions against policy intent."""
    docs = table(policy.data, "docstrings")
    selected = docs.get("format")
    if not isinstance(selected, str) or selected not in DOCSTRING_FORMATS:
        return
    ruff = policy.root / CONFIG_DIR / "ruff.toml"
    expected = "pep257" if selected == "sphinx" else selected
    if ruff.is_file() and _ruff_convention(ruff.resolve()) != expected:
        problems.append(
            f"{CONFIG_DIR / ruff.name}: docstring convention must be '{expected}' "
            f"for policy format '{selected}'",
        )
    if selected != "pep257":
        _validate_pydoclint(policy.root / CONFIG_DIR / "flake8.ini", docs, selected, problems)


def _validate_pydoclint(
    path: Path, docs: dict[str, Any], selected: str, problems: list[str]
) -> None:
    if not path.is_file():
        return
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read(path, encoding="utf-8")
        style = parser.get("flake8", "style", fallback="")
        skip_private = parser.getboolean(
            "flake8", "skip-checking-private-functions", fallback=False
        )
    except (configparser.Error, ValueError) as exc:
        problems.append(f"{CONFIG_DIR / path.name}: invalid docstring configuration: {exc}")
        return
    if style != selected:
        problems.append(f"{CONFIG_DIR / path.name}: pydoclint docstring style must be '{selected}'")
    scope = docs.get("scope")
    categories = docs.get("categories", [])
    private_scope = scope == "all" or (
        scope == "custom"
        and isinstance(categories, list)
        and any(
            category in ("functions", "methods", "properties", "tests") for category in categories
        )
    )
    if private_scope and docs.get("private_detail") in ("standard", "detailed") and skip_private:
        problems.append(
            f"{CONFIG_DIR / path.name}: set skip-checking-private-functions = False "
            "to check structured docstrings for selected private declarations",
        )


def _is_public_name(name: str) -> bool:
    return not name.startswith("_")


DocNode = ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef


def _has_docstring(node: DocNode) -> bool:
    docstring = ast.get_docstring(node, clean=False)
    return isinstance(docstring, str) and bool(docstring.strip())


def _decorator_name(decorator: ast.expr) -> str:
    if isinstance(decorator, ast.Name):
        return decorator.id
    if isinstance(decorator, ast.Attribute):
        return decorator.attr
    return ""


def _has_decorator(node: ast.FunctionDef | ast.AsyncFunctionDef, name: str) -> bool:
    return any(_decorator_name(item) == name for item in node.decorator_list)


def _property_kind(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    names = {_decorator_name(item) for item in node.decorator_list}
    if "property" in names or "cached_property" in names:
        return "getter"
    if names & {"setter", "getter", "deleter"}:
        return "accessor"
    return ""


@dataclass(frozen=True)
class _DocTarget:
    path: Path
    line: int
    kind: str
    name: str


def _target(path: Path, node: DocNode, kind: str, name: str, missing: list[_DocTarget]) -> None:
    if not _has_docstring(node):
        missing.append(_DocTarget(path, getattr(node, "lineno", 1), kind, name))


def _check_function_group(
    path: Path,
    nodes: Sequence[ast.FunctionDef | ast.AsyncFunctionDef],
    kind: str,
    prefix: str,
    require: bool,
    missing: list[_DocTarget],
) -> None:
    overloads = [node for node in nodes if _has_decorator(node, "overload")]
    if overloads:
        implementations = [node for node in nodes if not _has_decorator(node, "overload")]
        if not implementations:
            return
        nodes = implementations[-1:]
    for node in nodes:
        if require:
            _target(path, node, kind, prefix + node.name, missing)


@dataclass
class _DocContext:
    path: Path
    categories: set[str]
    scope: str
    missing: list[_DocTarget]
    warnings: list[str]


def _check_property_group(
    context: _DocContext,
    class_name: str,
    name: str,
    nodes: Sequence[ast.FunctionDef | ast.AsyncFunctionDef],
    method_public: bool,
) -> None:
    if "properties" not in context.categories:
        return
    getter = next((item for item in nodes if _property_kind(item) == "getter"), None)
    if getter is not None:
        _target(context.path, getter, "property", f"{class_name}.{name}", context.missing)
    elif context.scope in {"all", "custom"} or method_public:
        for item in nodes:
            _target(context.path, item, "property", f"{class_name}.{name}", context.missing)


def _check_method_group(
    context: _DocContext,
    class_name: str,
    name: str,
    nodes: Sequence[ast.FunctionDef | ast.AsyncFunctionDef],
    method_public: bool,
) -> None:
    if "methods" not in context.categories or not (
        context.scope in {"all", "custom"} or method_public
    ):
        return
    if _has_decorator(nodes[0], "overload") and len(nodes) == 1:
        context.warnings.append(f"{context.path}:{nodes[0].lineno}: overload-only method '{name}'")
    _check_function_group(context.path, nodes, "method", f"{class_name}.", True, context.missing)


def _check_class(context: _DocContext, node: ast.ClassDef, *, public: bool) -> None:
    if "classes" in context.categories and (context.scope in {"all", "custom"} or public):
        _target(context.path, node, "class", node.name, context.missing)
    methods: dict[str, list[ast.FunctionDef | ast.AsyncFunctionDef]] = {}
    for child in node.body:
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            methods.setdefault(child.name, []).append(child)
    for name, nodes in sorted(methods.items()):
        method_public = public and _is_public_name(name)
        if context.scope == "public" and not method_public:
            continue
        if _property_kind(nodes[0]):
            _check_property_group(context, node.name, name, nodes, method_public)
        else:
            _check_method_group(context, node.name, name, nodes, method_public)


def _literal_module_exports(
    context: _DocContext, statements: Sequence[ast.stmt]
) -> set[str] | None:
    exports: set[str] | None = None
    for statement in statements:
        if isinstance(statement, ast.Assign):
            targets: Sequence[ast.expr] = statement.targets
        elif isinstance(statement, (ast.AnnAssign, ast.AugAssign)):
            targets = [statement.target]
        else:
            continue
        if not any(isinstance(target, ast.Name) and target.id == "__all__" for target in targets):
            continue
        value = statement.value
        if not isinstance(statement, ast.AugAssign) and isinstance(value, (ast.List, ast.Tuple)):
            names = {
                item.value
                for item in value.elts
                if isinstance(item, ast.Constant) and isinstance(item.value, str)
            }
            if all(
                isinstance(item, ast.Constant) and isinstance(item.value, str)
                for item in value.elts
            ):
                exports = names
                continue
        exports = None
        context.warnings.append(f"{context.path}:{statement.lineno}: dynamic __all__ needs review")
    return exports


def _check_module_statement(
    context: _DocContext,
    statement: ast.stmt,
    *,
    public_module: bool,
    exports: set[str] | None,
) -> None:
    if not isinstance(statement, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
        return
    name = statement.name
    public = public_module and (_is_public_name(name) if exports is None else name in exports)
    if context.scope == "public" and not public:
        return
    if isinstance(statement, ast.ClassDef):
        _check_class(context, statement, public=public)
    elif "functions" in context.categories and not _has_decorator(statement, "overload"):
        _target(context.path, statement, "function", name, context.missing)


def _check_module(
    path: Path,
    relpath: str,
    *,
    scope: str,
    categories: set[str],
    missing: list[_DocTarget],
    warnings: list[str],
) -> None:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except SyntaxError as exc:
        missing.append(_DocTarget(path, exc.lineno or 1, "syntax", relpath))
        return
    public_module = all(not part.startswith("_") for part in Path(relpath).parts[:-1]) and (
        not path.stem.startswith("_") or path.name == "__init__.py"
    )
    context = _DocContext(path, categories, scope, missing, warnings)
    if "modules" in categories and (scope in {"all", "custom"} or public_module):
        _target(path, tree, "module", relpath, missing)
    exports = _literal_module_exports(context, tree.body)
    for statement in tree.body:
        _check_module_statement(context, statement, public_module=public_module, exports=exports)


def python_files(root: Path, paths: Sequence[str]) -> list[Path]:
    """Return sorted Python files under configured source roots."""
    files: set[Path] = set()
    skip = {"__pycache__", "build", "dist", ".venv", ".git"}
    for value in paths:
        base = (root / value).resolve()
        if not base.exists():
            continue
        if base.is_file() and base.suffix == ".py":
            files.add(base)
            continue
        for path in base.rglob("*.py"):
            if any(part in skip or part.startswith(".ai-python") for part in path.parts):
                continue
            files.add(path.resolve())
    return sorted(files)


def missing_docstrings(policy: Policy) -> tuple[list[str], list[str]]:
    """Report missing mandatory docstrings and review warnings.

    Args:
        policy: Parsed policy and project root.

    Returns:
        A tuple of failure messages and non-failing review warnings.
    """
    docstrings = table(policy.data, "docstrings")
    scope = docstrings.get("scope", "public")
    if scope == "public" or scope == "all":
        categories = {"modules", "classes", "functions", "methods", "properties"}
    else:
        categories = set(docstrings.get("categories", []))
    project = table(policy.data, "project")
    source_paths = project.get("source", [])
    test_paths = project.get("tests", [])
    if not isinstance(source_paths, list):
        source_paths = []
    if not isinstance(test_paths, list):
        test_paths = []
    missing: list[_DocTarget] = []
    warnings: list[str] = []
    for path in python_files(policy.root, source_paths):
        _check_module(
            path,
            str(path.relative_to(policy.root.resolve())),
            scope=str(scope),
            categories=categories,
            missing=missing,
            warnings=warnings,
        )
    if scope == "custom" and "tests" in categories:
        test_categories = {"modules", "classes", "functions", "methods"}
        for path in python_files(policy.root, test_paths):
            _check_module(
                path,
                str(path.relative_to(policy.root.resolve())),
                scope="all",
                categories=test_categories,
                missing=missing,
                warnings=warnings,
            )
    failures = [
        f"{item.path.relative_to(policy.root.resolve())}:{item.line}: "
        f"missing {item.kind} docstring for '{item.name}'"
        for item in missing
    ]
    return failures, warnings
