"""Problem Details (RFC 9457) responses required by the contract design profile."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from rule_config.schemas import CATEGORIES
from rule_config.store import ChangedMeanwhile, NotFound
from rule_config.validator import FieldError, from_schema_error

PROBLEM_JSON = "application/problem+json"


class ApiProblem(Exception):
    def __init__(self, status: int, slug: str, title: str, detail: str, **extra):
        super().__init__(title)
        self.status = status
        self.slug = slug
        self.title = title
        self.detail = detail
        self.extra = extra


def validation_problem(errors: list[FieldError]) -> ApiProblem:
    return ApiProblem(
        422, "validation-failed", "Validation failed", "The change was not saved because it breaks a business rule.",
        errors=[{"field": e.field, "message": e.message, **({"businessRule": e.business_rule} if e.business_rule else {})}
                for e in errors],
    )


def install_problem_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiProblem)
    async def api_problem(request: Request, problem: ApiProblem):
        return _respond(request, problem)

    @app.exception_handler(NotFound)
    async def not_found(request: Request, _: NotFound):
        return _respond(request, ApiProblem(404, "not-found", "Rule not found", "There is no rule with this id."))

    @app.exception_handler(ChangedMeanwhile)
    async def changed_meanwhile(request: Request, conflict: ChangedMeanwhile):
        return _respond(request, ApiProblem(
            409, "changed-meanwhile", "Changed meanwhile",
            f"{conflict.changed_by} changed this at {conflict.changed_at}. Reload and try again.",
            currentVersion=conflict.current_version, changedBy=conflict.changed_by, changedAt=conflict.changed_at,
        ))

    @app.exception_handler(RequestValidationError)
    async def schema_error(request: Request, error: RequestValidationError):
        field_errors = []
        for item in error.errors():
            # Drop "body"/"query" and the discriminator tag, keep the field path.
            path = [str(part) for part in item["loc"][1:] if part not in CATEGORIES]
            field = ".".join(path) or "body"
            if item["loc"][0] == "body":
                field_errors.append(from_schema_error(field, item["type"], item["msg"]))
            else:  # a malformed query or path parameter breaks no business rule
                field_errors.append(FieldError(field, item["msg"], None))
        return _respond(request, validation_problem(field_errors))


def _respond(request: Request, problem: ApiProblem) -> JSONResponse:
    body = {"type": f"/problems/{problem.slug}", "title": problem.title, "status": problem.status,
            "detail": problem.detail, "instance": request.url.path, **problem.extra}
    return JSONResponse(body, status_code=problem.status, media_type=PROBLEM_JSON)
