"""Page shells of the Web GUI; the data on them comes from the Backend API (static/app.js)."""

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

FRONTEND_DIR = Path(__file__).parent
STATIC_DIR = FRONTEND_DIR / "static"

templates = Jinja2Templates(directory=FRONTEND_DIR / "templates")
router = APIRouter(include_in_schema=False)


@router.get("/")
def home() -> RedirectResponse:
    return RedirectResponse("/rules")


@router.get("/login")
def login(request: Request):
    return templates.TemplateResponse(request, "login.html", {"page": "login", "title": "Log in"})


@router.get("/rules")
def rules(request: Request):
    return templates.TemplateResponse(request, "rules.html", {"page": "rules", "title": "Rules"})


@router.get("/pricing-settings")
def pricing_settings(request: Request):
    return templates.TemplateResponse(request, "pricing.html", {"page": "pricing", "title": "Event pricing"})


@router.get("/change-history")
def change_history(request: Request):
    return templates.TemplateResponse(request, "history.html", {"page": "history", "title": "Change history"})
