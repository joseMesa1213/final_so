"""The layers of the backend, checked on the source: who may import whom.

    api (HTTP) -> services (rules) -> repositories (SQL) -> db (Executor, Transaction)

Only real imports count (read with `ast`, so a module named in a docstring is fine). A failure names the
file, the line and the forbidden import.
"""

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / "src"
PACKAGE = SRC / "smarthive"

# (packages whose modules are checked, modules they must not import, why)
RULES = [
    (
        (
            "services",
            "repositories",
            "schemas",
            "db",
            "alerts",
            "ingest",
            "jobs",
            "media",
            "contracts",
            "demo",
        ),
        ("smarthive.api",),
        "only the HTTP layer and the entry point (cli.py) may depend on the HTTP layer",
    ),
    (
        ("repositories", "db", "schemas", "contracts", "media"),
        ("smarthive.services",),
        "the lower layers do not know the business rules built on them",
    ),
    (
        ("api",),
        ("smarthive.repositories",),
        "routes reach the data through a service, never straight from the SQL",
    ),
    (
        ("db",),
        ("smarthive.repositories", "smarthive.schemas"),
        "the database layer is the bottom one",
    ),
    (
        ("schemas", "contracts"),
        ("smarthive.repositories", "smarthive.db"),
        "API and message models describe data, they do not fetch it",
    ),
]


def _module(root: Path, path: Path) -> str:
    parts = path.relative_to(root).with_suffix("").parts
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def _imports(root: Path, path: Path) -> list[tuple[int, str]]:
    """(line, absolute module name) of every import in the file, relative ones resolved."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    module = _module(root, path)
    package = module if path.name == "__init__.py" else module.rpartition(".")[0]
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found += [(node.lineno, alias.name) for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                anchor = package.split(".")[: len(package.split(".")) - (node.level - 1)]
                base = ".".join([*anchor, base] if base else anchor)
            # `from smarthive import api` imports smarthive.api
            found += [(node.lineno, base)] + [(node.lineno, f"{base}.{a.name}") for a in node.names]
    return found


def _violations(layers: tuple[str, ...], forbidden: tuple[str, ...], root: Path = SRC) -> list[str]:
    """`root` holds the smarthive package."""
    out = []
    for layer in layers:
        for path in sorted((root / "smarthive" / layer).rglob("*.py")):
            for line, name in _imports(root, path):
                if any(name == f or name.startswith(f + ".") for f in forbidden):
                    out.append(f"{path.relative_to(root)}:{line} imports {name}")
    return sorted(set(out))


@pytest.mark.parametrize("layers,forbidden,why", RULES, ids=[r[2] for r in RULES])
def test_layers_only_import_downwards(layers: tuple[str, ...], forbidden: tuple[str, ...], why: str) -> None:
    assert not _violations(layers, forbidden), why


def test_the_rules_look_at_real_packages() -> None:
    """A renamed package would make its rule pass without checking anything."""
    for layers, _forbidden, _why in RULES:
        for layer in layers:
            assert (PACKAGE / layer / "__init__.py").is_file(), f"{layer} is not a package of smarthive"


def test_the_checker_sees_absolute_relative_and_package_imports(tmp_path: Path) -> None:
    services = tmp_path / "smarthive" / "services"
    services.mkdir(parents=True)
    (services / "sample.py").write_text(
        "from smarthive import api\nfrom ..api import deps\nimport smarthive.api.errors\n"
        "from smarthive.apiaries import x\n"  # a name that only starts like api: allowed
        '"""from smarthive.api import deps"""\n'  # text, not an import: allowed
    )
    found = _violations(("services",), ("smarthive.api",), root=tmp_path)
    assert sorted({v.split(":")[1].split()[0] for v in found}) == ["1", "2", "3"]
