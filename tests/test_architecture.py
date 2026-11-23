"""Allowed dependencies between components (spec/application/components.yaml)."""

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
PACKAGES = ("rule_config", "inquiry_processing")

# Component -> modules of this repository it may import.
ALLOWED = {
    # rule configuration application (slice 1)
    "rule_config/frontend": set(),  # only through the Backend API (INT-001)
    "rule_config/backend": {"rule_config.schemas", "rule_config.store", "rule_config.validator", "rule_config.backend"},
    "rule_config/validator.py": set(),
    "rule_config/store.py": set(),
    "rule_config/schemas.py": set(),
    # inquiry processing application (slice 2); reads the rule set only through the file (INT-004)
    "inquiry_processing/application.py": {"inquiry_processing.validator", "inquiry_processing.contract",
                                          "inquiry_processing.language_model", "inquiry_processing.mailbox",
                                          "inquiry_processing.records"},
    "inquiry_processing/mailbox.py": set(),
    "inquiry_processing/language_model.py": {"inquiry_processing.contract"},
    "inquiry_processing/validator.py": set(),
    "inquiry_processing/records.py": set(),
    "inquiry_processing/contract.py": set(),
}


def imported_modules(path: Path) -> set[str]:
    modules = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom) and node.module in PACKAGES:  # from package import module
            modules.update(f"{node.module}.{alias.name}" for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
        elif isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
    return {module for module in modules if module.startswith(PACKAGES)}


@pytest.mark.parametrize("component", sorted(ALLOWED))
def test_component_imports_only_allowed_components(component):
    files = sorted((SRC / component).rglob("*.py")) if (SRC / component).is_dir() else [SRC / component]
    for path in files:
        forbidden = {module for module in imported_modules(path)
                     if not any(module == allowed or module.startswith(allowed + ".") for allowed in ALLOWED[component])}
        assert not forbidden, f"{path.relative_to(SRC)} imports {forbidden}"


def test_inquiry_processing_does_not_import_the_rule_configuration_application():
    for path in sorted((SRC / "inquiry_processing").rglob("*.py")):
        assert not any(module.startswith("rule_config") for module in imported_modules(path)), path.name
