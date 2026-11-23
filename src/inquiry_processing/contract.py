"""Runtime checks against the approved contract IFC-InquiryProcessing 0.1.0 (JSON Schema 2020-12)."""

import copy
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

IFC_ID = "urn:tilia:contract:inquiry-processing:0.1.0"
API_ID = "urn:tilia:contract:rule-management-api:0.1.1"


class ContractViolation(Exception):
    def __init__(self, name: str, errors: list[str]):
        super().__init__(f"{name}: {'; '.join(errors[:3])}")
        self.errors = errors


class Contract:
    def __init__(self, contracts_dir: Path):
        self.ifc = yaml.safe_load((contracts_dir / "inquiry-processing-0.1.0.yaml").read_text(encoding="utf-8"))
        api = yaml.safe_load((contracts_dir / "rule-management-api-0.1.1.yaml").read_text(encoding="utf-8"))
        self._registry = Registry().with_resources([
            (IFC_ID, Resource.from_contents(self.ifc, default_specification=DRAFT202012)),
            (API_ID, Resource.from_contents(api, default_specification=DRAFT202012)),
        ])
        self._validators = {}

    def errors(self, name: str, instance) -> list[str]:
        if name not in self._validators:
            self._validators[name] = Draft202012Validator({"$ref": f"{IFC_ID}#/$defs/{name}"}, registry=self._registry)
        return [error.message for error in self._validators[name].iter_errors(instance)]

    def check(self, name: str, instance) -> None:
        errors = self.errors(name, instance)
        if errors:
            raise ContractViolation(name, errors)

    def standalone_schema(self, name: str) -> dict:
        """The definition with the local definitions it uses, for tools that cannot resolve references."""
        definitions, pending = {}, [name]
        while pending:
            current = pending.pop()
            if current in definitions:
                continue
            definitions[current] = copy.deepcopy(self.ifc["$defs"][current])
            pending.extend(_local_refs(definitions[current]))
        schema = definitions.pop(name)
        if definitions:
            schema["$defs"] = definitions
        return schema


def _local_refs(node) -> list[str]:
    if isinstance(node, dict):
        found = [node["$ref"].removeprefix("#/$defs/")] if str(node.get("$ref", "")).startswith("#/$defs/") else []
        return found + [ref for value in node.values() for ref in _local_refs(value)]
    if isinstance(node, list):
        return [ref for value in node for ref in _local_refs(value)]
    return []
