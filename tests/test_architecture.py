"""Allowed dependencies between components (spec/application/components.yaml)."""

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src" / "rule_config"

# Component -> modules it may import from this application.
ALLOWED = {
    "frontend": set(),  # only through the Backend API (INT-001)
    "backend": {"rule_config.schemas", "rule_config.store", "rule_config.validator", "rule_config.backend"},
    "validator.py": set(),
    "store.py": set(),
    "schemas.py": set(),
}


def imported_modules(path: Path) -> set[str]:
    modules = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
        elif isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
    return {module for module in modules if module.startswith("rule_config")}


@pytest.mark.parametrize("component", sorted(ALLOWED))
def test_component_imports_only_allowed_components(component):
    files = sorted((SRC / component).rglob("*.py")) if (SRC / component).is_dir() else [SRC / component]
    for path in files:
        forbidden = {module for module in imported_modules(path)
                     if not any(module == allowed or module.startswith(allowed + ".") for allowed in ALLOWED[component])}
        assert not forbidden, f"{path.relative_to(SRC)} imports {forbidden}"
