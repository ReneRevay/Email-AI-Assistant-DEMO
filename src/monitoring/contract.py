"""Runtime checks against the approved contracts IFC-Monitoring 0.1.0 and API-InquiryProcessingStatus 0.1.0."""

from pathlib import Path

import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

IFC_ID = "urn:tilia:contract:monitoring:0.1.0"


class ContractViolation(Exception):
    def __init__(self, name: str, errors: list[str]):
        super().__init__(f"{name}: {'; '.join(errors[:3])}")
        self.errors = errors


class Contract:
    def __init__(self, contracts_dir: Path):
        ifc = yaml.safe_load((contracts_dir / "monitoring-0.1.0.yaml").read_text(encoding="utf-8"))
        api = yaml.safe_load((contracts_dir / "inquiry-processing-status-api-0.1.0.yaml").read_text(encoding="utf-8"))
        registry = Registry().with_resource(IFC_ID, Resource.from_contents(ifc, default_specification=DRAFT202012))
        self._validators = {name: Draft202012Validator({"$ref": f"{IFC_ID}#/$defs/{name}"}, registry=registry)
                            for name in ifc["$defs"]}
        self._validators["Status"] = Draft202012Validator(api["components"]["schemas"]["Status"])

    def errors(self, name: str, instance) -> list[str]:
        return [error.message for error in self._validators[name].iter_errors(instance)]

    def check(self, name: str, instance) -> None:
        errors = self.errors(name, instance)
        if errors:
            raise ContractViolation(name, errors)
