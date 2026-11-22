"""Contract tests: the implementation against the approved contract API-RuleManagement 0.1.1."""

from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

CONTRACT_FILE = Path(__file__).resolve().parents[1] / "spec/contracts/approved/rule-management-api-0.1.1.yaml"
CONTRACT = yaml.safe_load(CONTRACT_FILE.read_text(encoding="utf-8"))
REGISTRY = Registry().with_resource("urn:contract", Resource.from_contents(CONTRACT, default_specification=DRAFT202012))
METHODS = ("get", "post", "put", "delete")


def contract_operations():
    for path, item in CONTRACT["paths"].items():
        for method in METHODS:
            if method in item:
                yield item[method]["operationId"], method.upper(), "/api" + path, item[method]


OPERATIONS = {op_id: (method, path, spec) for op_id, method, path, spec in contract_operations()}


def pointer(*parts) -> str:
    return "/".join(str(part).replace("~", "~0").replace("/", "~1") for part in parts)


def check(operation_id: str, response) -> None:
    """The status is declared for the operation and the body matches the declared schema."""
    method, path, spec = OPERATIONS[operation_id]
    declared = spec["responses"]
    status = str(response.status_code)
    assert status in declared, f"{operation_id} returned undeclared status {status}: {response.text}"
    location = ["paths", path.removeprefix("/api"), method.lower(), "responses", status]
    declared_response = declared[status]
    if "$ref" in declared_response:
        location = declared_response["$ref"].removeprefix("#/").split("/")
        declared_response = CONTRACT["components"]["responses"][location[-1]]
    if "content" not in declared_response:
        assert response.content == b""
        return
    [(media_type, _)] = declared_response["content"].items()
    assert response.headers["content-type"].split(";")[0] == media_type
    schema = {"$ref": "urn:contract#/" + pointer(*location, "content", media_type, "schema")}
    errors = list(Draft202012Validator(schema, registry=REGISTRY).iter_errors(response.json()))
    assert not errors, f"{operation_id} {status}: {errors[0].message}"


def test_every_contract_operation_is_implemented(app):
    implemented = {operation["operationId"]: (method.upper(), path)
                   for path, item in app.openapi()["paths"].items() for method, operation in item.items()}
    expected = {op_id: (method, path) for op_id, (method, path, _) in OPERATIONS.items()}
    assert implemented == expected


def test_responses_match_the_contract(client_for):
    anonymous, manager, receptionist = client_for(None), client_for("manager1"), client_for("reception1")
    other_manager = client_for("manager2")

    check("createSession", anonymous.post("/api/sessions", json={"username": "manager1", "password": "wrong"}))
    check("createSession", anonymous.post("/api/sessions", json={"username": ""}))
    check("getCurrentSession", manager.get("/api/sessions/current"))
    check("getCurrentSession", anonymous.get("/api/sessions/current"))
    check("listRules", anonymous.get("/api/rules"))

    created = manager.post("/api/rules", json={"category": "room_price", "roomType": "double",
                                               "basePricePerNightEur": 110})
    check("createRule", created)
    assert created.headers["location"] == f"/api/rules/{created.json()['id']}"
    rule_id = created.json()["id"]
    for content in ({"category": "hotel_information", "title": "Wi-Fi", "text": "Free in all rooms."},
                    {"category": "opening_hours", "appliesTo": "reception", "days": ["mon"], "fromTime": "07:00",
                     "toTime": "22:00"},
                    {"category": "event", "name": "Festival", "startDate": "2027-05-04", "endDate": "2027-05-06"},
                    {"category": "service", "name": "Pool", "available": False}):
        check("createRule", manager.post("/api/rules", json=content))
    check("createRule", manager.post("/api/rules", json={"category": "room_price", "roomType": "x",
                                                         "basePricePerNightEur": 0}))
    check("createRule", receptionist.post("/api/rules", json={"category": "service", "name": "Gym", "available": True}))
    check("createRule", anonymous.post("/api/rules", json={"category": "service", "name": "Gym", "available": True}))

    check("listRules", receptionist.get("/api/rules"))
    check("listRules", receptionist.get("/api/rules", params={"category": "event"}))
    check("listRules", receptionist.get("/api/rules", params={"category": "spa"}))  # 422 (0.1.1)
    check("getRule", receptionist.get(f"/api/rules/{rule_id}"))
    check("getRule", receptionist.get("/api/rules/system"))

    update = {"category": "room_price", "roomType": "double", "basePricePerNightEur": 115, "version": 1}
    check("updateRule", manager.put(f"/api/rules/{rule_id}", json=update))
    check("updateRule", other_manager.put(f"/api/rules/{rule_id}", json=update))  # 409
    check("updateRule", manager.put(f"/api/rules/{rule_id}", json={**update, "version": 2, "category": "service",
                                                                   "name": "x", "available": True}))  # 422
    check("updateRule", receptionist.put(f"/api/rules/{rule_id}", json=update))
    check("updateRule", manager.put("/api/rules/missing", json=update))

    check("deleteRule", manager.delete(f"/api/rules/{rule_id}"))  # 422, version missing (0.1.1)
    check("deleteRule", manager.delete(f"/api/rules/{rule_id}", params={"version": 1}))  # 409
    check("deleteRule", receptionist.delete(f"/api/rules/{rule_id}", params={"version": 2}))
    check("deleteRule", manager.delete(f"/api/rules/{rule_id}", params={"version": 2}))
    check("deleteRule", manager.delete(f"/api/rules/{rule_id}", params={"version": 2}))  # 404

    check("getPricingSettings", receptionist.get("/api/pricing-settings"))
    pricing = {"eventPricingWindowDays": 21, "maximumEventPriceIncreasePercent": 20, "version": 1}
    check("updatePricingSettings", manager.put("/api/pricing-settings", json=pricing))
    check("updatePricingSettings", other_manager.put("/api/pricing-settings", json=pricing))  # 409
    check("updatePricingSettings", manager.put("/api/pricing-settings", json={**pricing, "version": 2,
                                                                              "eventPricingWindowDays": 400}))
    check("updatePricingSettings", receptionist.put("/api/pricing-settings", json=pricing))
    check("getPricingSettings", manager.get("/api/pricing-settings"))

    check("listChangeHistoryEntries", receptionist.get("/api/change-history-entries"))
    check("listChangeHistoryEntries", receptionist.get("/api/change-history-entries",
                                                       params={"ruleId": "pricing-settings"}))

    check("deleteCurrentSession", receptionist.delete("/api/sessions/current"))
    check("deleteCurrentSession", receptionist.delete("/api/sessions/current"))  # 401 after logout


@pytest.mark.parametrize("operation_id", sorted(OPERATIONS))
def test_operation_has_a_mapping(operation_id):
    mapping = yaml.safe_load((CONTRACT_FILE.parent / "contract-mapping-0.1.1.yaml").read_text(encoding="utf-8"))
    assert operation_id in {operation["operation_id"] for operation in mapping["operations"]}
