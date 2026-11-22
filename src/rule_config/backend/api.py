"""Backend API (AI-BackendAPI): the 11 operations of contract API-RuleManagement 0.1.1.

Optional rule fields without a value are left out of responses; the contract does not allow null for them.

Authorization per operation (BR-008): reads need a session (manager or receptionist), changes need the manager.
The system section of the rule set is not reachable through any operation (BR-007).
"""

from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Query, Request, Response

from rule_config.backend.auth import User
from rule_config.backend.problems import ApiProblem, validation_problem
from rule_config.schemas import (
    Category, ChangeHistoryEntry, Credentials, PricingSettings, PricingSettingsUpdate, Rule, RuleContent,
    RuleUpdate, Session,
)
from rule_config.store import ChangedMeanwhile, RuleStore
from rule_config.validator import validate_rule

router = APIRouter(prefix="/api")


def get_store(request: Request) -> RuleStore:
    return request.app.state.store


def current_user(request: Request) -> User:
    user = request.session.get("user")
    if not user:
        raise ApiProblem(401, "not-logged-in", "Not logged in", "Log in to read or change rules.")
    return User(**user)


def manager_only(user: Annotated[User, Depends(current_user)]) -> User:
    if user.role != "manager":
        raise ApiProblem(403, "forbidden", "Not allowed", "Only the manager may change rules.")
    return user


Store = Annotated[RuleStore, Depends(get_store)]
Reader = Annotated[User, Depends(current_user)]
Manager = Annotated[User, Depends(manager_only)]
RuleId = Annotated[str, Path(alias="ruleId")]


# --- sessions ---

@router.post("/sessions", operation_id="createSession", response_model=Session, tags=["sessions"])
def create_session(credentials: Credentials, request: Request) -> Session:
    user = request.app.state.users.authenticate(credentials.username, credentials.password)
    if user is None:
        raise ApiProblem(401, "invalid-credentials", "Login failed", "Unknown user or wrong password.")
    request.session["user"] = {"username": user.username, "role": user.role}
    return Session(username=user.username, role=user.role)


@router.get("/sessions/current", operation_id="getCurrentSession", response_model=Session, tags=["sessions"])
def get_current_session(user: Reader) -> Session:
    return Session(username=user.username, role=user.role)


@router.delete("/sessions/current", operation_id="deleteCurrentSession", status_code=204, tags=["sessions"])
def delete_current_session(request: Request, _: Reader) -> Response:
    request.session.clear()
    return Response(status_code=204)


# --- rules ---

@router.get("/rules", operation_id="listRules", response_model=list[Rule], tags=["rules"],
            response_model_exclude_none=True)
def list_rules(store: Store, _: Reader, category: Category | None = None) -> list[dict]:
    return store.list_rules(category)


@router.post("/rules", operation_id="createRule", response_model=Rule, status_code=201, tags=["rules"],
             response_model_exclude_none=True)
def create_rule(content: Annotated[RuleContent, Body(discriminator="category")],
                response: Response, store: Store, user: Manager) -> dict:
    payload = content.model_dump(mode="json", exclude_none=True)
    with store.locked():
        errors = validate_rule(payload, store.list_rules())
        if errors:
            raise validation_problem(errors)
        rule = store.create_rule(payload, user.username)
    response.headers["Location"] = f"/api/rules/{rule['id']}"
    return rule


@router.get("/rules/{ruleId}", operation_id="getRule", response_model=Rule, tags=["rules"],
            response_model_exclude_none=True)
def get_rule(rule_id: RuleId, store: Store, _: Reader) -> dict:
    return store.get_rule(rule_id)


@router.put("/rules/{ruleId}", operation_id="updateRule", response_model=Rule, tags=["rules"],
            response_model_exclude_none=True)
def update_rule(rule_id: RuleId, update: Annotated[RuleUpdate, Body(discriminator="category")],
                store: Store, user: Manager) -> dict:
    payload = update.model_dump(mode="json", exclude_none=True, exclude={"version"})
    with store.locked():
        current = store.get_rule(rule_id)
        if current["version"] != update.version:
            raise ChangedMeanwhile(current)
        errors = validate_rule(payload, store.list_rules(), current)
        if errors:
            raise validation_problem(errors)
        return store.update_rule(rule_id, payload, update.version, user.username)


@router.delete("/rules/{ruleId}", operation_id="deleteRule", status_code=204, tags=["rules"])
def delete_rule(rule_id: RuleId, version: Annotated[int, Query(ge=1)],
                store: Store, user: Manager) -> Response:
    store.delete_rule(rule_id, version, user.username)
    return Response(status_code=204)


# --- pricing settings ---

@router.get("/pricing-settings", operation_id="getPricingSettings", response_model=PricingSettings,
            tags=["pricing-settings"])
def get_pricing_settings(store: Store, _: Reader) -> dict:
    return store.get_pricing_settings()


@router.put("/pricing-settings", operation_id="updatePricingSettings", response_model=PricingSettings,
            tags=["pricing-settings"])
def update_pricing_settings(update: PricingSettingsUpdate, store: Store, user: Manager) -> dict:
    values = update.model_dump(exclude={"version"})
    return store.update_pricing_settings(values, update.version, user.username)


# --- change history ---

@router.get("/change-history-entries", operation_id="listChangeHistoryEntries",
            response_model=list[ChangeHistoryEntry], tags=["change-history"])
def list_change_history_entries(store: Store, _: Reader,
                                rule_id: Annotated[str | None, Query(alias="ruleId")] = None) -> list[dict]:
    return store.list_history(rule_id)
