"""Hace cumplir las reglas de arquitectura de docs/architecture.md."""
import ast
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "cara"

#: Qué capas del proyecto puede importar cada capa (siempre de arriba hacia abajo).
ALLOWED_LAYERS = {
    "core": {"core"},
    "audio": {"core", "audio"},
    "render": {"core", "render"},
    "app": {"core", "audio", "render", "app", "settings"},
    "settings": {"settings"},
}
#: Librerías externas permitidas por capa. El resto de capas solo usa la biblioteca estándar.
ALLOWED_EXTERNAL = {"audio": {"numpy"}, "render": {"pygame"}, "app": {"pygame"}}
MAX_LINES = 300


def modules():
    for path in sorted(PACKAGE.rglob("*.py")):
        parts = list(path.relative_to(ROOT).with_suffix("").parts)
        yield path, parts


def layer_of(parts):
    return parts[1] if len(parts) > 1 else "top"


def imported_modules(path, parts):
    """Nombres absolutos (``cara.core.model``, ``numpy``...) que importa un archivo."""
    package = parts if path.name == "__init__.py" else parts[:-1]
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name
        elif isinstance(node, ast.ImportFrom):
            base = package[: len(package) - (node.level - 1)] if node.level else []
            yield ".".join(base + (node.module.split(".") if node.module else []))


class ArchitectureTest(unittest.TestCase):
    def test_layers_only_import_what_they_are_allowed_to(self):
        for path, parts in modules():
            layer = layer_of(parts)
            if layer not in ALLOWED_LAYERS:                # cli, __init__ y __main__ lo conocen todo
                continue
            for name in imported_modules(path, parts):
                top = name.split(".")[0]
                where = f"{'/'.join(parts)} importa {name}"
                if top == "cara":
                    target = name.split(".")[1] if "." in name else "top"
                    if target in ALLOWED_LAYERS or target == "top":
                        self.assertIn(target, ALLOWED_LAYERS[layer], where)
                elif top not in sys.stdlib_module_names:
                    self.assertIn(top, ALLOWED_EXTERNAL.get(layer, set()), where)

    def test_nothing_below_app_imports_app(self):
        for path, parts in modules():
            if layer_of(parts) in {"core", "audio", "render"}:
                for name in imported_modules(path, parts):
                    self.assertFalse(name.startswith("cara.app"), f"{'/'.join(parts)} importa {name}")

    def test_every_module_is_documented(self):
        missing = []
        for path, _ in modules():
            tree = ast.parse(path.read_text())
            if not ast.get_docstring(tree):
                missing.append(f"{path.relative_to(ROOT)}: módulo")
            for node in ast.walk(tree):
                public = isinstance(node, ast.ClassDef | ast.FunctionDef) and not node.name.startswith("_")
                if public and not ast.get_docstring(node):
                    missing.append(f"{path.relative_to(ROOT)}:{node.lineno} {node.name}")
        self.assertEqual(missing, [], "faltan docstrings")

    def test_files_stay_small(self):
        for path in [*PACKAGE.rglob("*.py"), *(ROOT / "tests").rglob("*.py")]:
            lines = len(path.read_text().splitlines())
            self.assertLessEqual(lines, MAX_LINES, f"{path.relative_to(ROOT)} tiene {lines} líneas")


if __name__ == "__main__":
    unittest.main()
