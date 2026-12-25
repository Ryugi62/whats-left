import ast
from pathlib import Path

ROOT = Path(__file__).parents[1] / "src" / "whatsleft"
FORBIDDEN = {
    "domain": ("whatsleft.application", "whatsleft.adapters", "json", "gzip", "pathlib", "os"),
    "application": ("whatsleft.adapters", "json", "gzip", "pathlib", "os"),
}


def imports(path):
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            yield from (a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            yield node.module or ""


def test_layers_point_inward():
    for layer, banned in FORBIDDEN.items():
        for path in (ROOT / layer).glob("*.py"):
            for name in imports(path):
                assert not name.startswith(banned), f"{path.name} imports {name}"
