"""Import rules for app/, checked by reading the source with ast (nothing is imported)."""

import ast
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

import pytest

APP = Path(__file__).parent.parent / "app"


def imported_names(path: Path, app: Path) -> set[str]:
    """Absolute dotted names imported by a file, with relative imports resolved."""
    package = path.relative_to(app.parent).parent.parts
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = package[: len(package) - node.level + 1] if node.level else ()
            prefix = [*base, *([node.module] if node.module else [])]
            names.update(".".join([*prefix, alias.name]) for alias in node.names)
    return names


def violations(app: Path) -> list[str]:
    found = []
    graph: dict[str, set[str]] = {}
    for path in sorted(app.rglob("*.py")):
        # app/game/x.py belongs to "game", app/main.py to "main", app/__init__.py to "app".
        first = path.relative_to(app).parts[0]
        owner = "app" if first == "__init__.py" else first.removesuffix(".py")
        for name in sorted(imported_names(path, app)):
            top, *rest = name.split(".")
            where = f"{path.relative_to(app.parent)} imports {name}"
            if top == "app":
                target = rest[0] if rest else "app"
                if target != owner:
                    graph.setdefault(owner, set()).add(target)
                    if owner == "game":
                        found.append(f"game must not import other app code: {where}")
            if owner == "game" and top in {"fastapi", "sqlalchemy", "httpx"}:
                found.append(f"game must stay pure: {where}")
            if top == "httpx" and owner != "llm":
                found.append(f"only llm may import httpx: {where}")
            if top == "sqlalchemy" and owner != "db":
                found.append(f"only db may import sqlalchemy: {where}")
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as error:
        found.append(f"import cycle: {' -> '.join(error.args[1])}")
    return found


def write_app(root: Path, files: dict[str, str]) -> Path:
    app = root / "app"
    for name, source in files.items():
        path = app / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8")
    return app


def test_app_follows_import_rules():
    assert list(APP.rglob("*.py")), "no source files found"
    assert violations(APP) == []


@pytest.mark.parametrize(
    ("files", "expected"),
    [
        ({"game/bad.py": "from app.db import runs"}, "other app code"),
        ({"game/bad.py": "from app import db"}, "other app code"),
        ({"game/bad.py": "from ..db import runs"}, "other app code"),
        ({"game/bad.py": "from fastapi import APIRouter"}, "stay pure"),
        ({"game/bad.py": "import sqlalchemy.orm"}, "stay pure"),
        ({"game/bad.py": "def f():\n    import httpx"}, "stay pure"),
        ({"api/bad.py": "import httpx"}, "only llm"),
        ({"main.py": "from sqlalchemy import select"}, "only db"),
        (
            {"api/a.py": "import app.auth", "auth/b.py": "from app.api import a"},
            "import cycle",
        ),
    ],
)
def test_bad_example_is_caught(tmp_path, files, expected):
    assert any(expected in v for v in violations(write_app(tmp_path, files)))


def test_good_example_is_allowed(tmp_path):
    files = {
        "api/routes.py": "from fastapi import APIRouter\nfrom app.game import score",
        "db/runs.py": "import sqlalchemy\nfrom . import models",
        "game/rules.py": "from .scoring import score",
        "llm/client.py": "import httpx",
    }
    assert violations(write_app(tmp_path, files)) == []
