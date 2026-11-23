"""Inquiry handling rules configuration application – assembles frontend and backend into one app (ADR-002).

Run with: uvicorn rule_config.main:create_app --factory
"""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from rule_config.backend import api
from rule_config.backend.auth import Users
from rule_config.backend.problems import install_problem_handlers
from rule_config.frontend import pages
from rule_config.settings import Settings
from rule_config.store import RuleStore


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    app = FastAPI(title="Tilia Rule Management – Backend API", version="0.1.1",
                  docs_url="/api/docs", redoc_url=None, openapi_url="/api/openapi.json",
                  swagger_ui_oauth2_redirect_url=None)
    app.state.store = RuleStore(settings.rules_file, settings.history_file, settings.initial_rules_file)
    app.state.store.get_pricing_settings()  # create the rule set at startup, so other containers can read it (INT-004)
    app.state.users = Users.from_file(settings.users_file)
    # max_age=None: the session ends at logout or when the browser is closed (ADR-001).
    app.add_middleware(SessionMiddleware, secret_key=settings.session_secret, session_cookie="tilia_session",
                       max_age=None, same_site="lax")
    install_problem_handlers(app)
    app.include_router(api.router)
    app.include_router(pages.router)
    app.mount("/static", StaticFiles(directory=pages.STATIC_DIR), name="static")
    return app
