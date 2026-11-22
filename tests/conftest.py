import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from rule_config.main import create_app
from rule_config.settings import Settings

REPO = Path(__file__).resolve().parents[1]

# Test users: "setup" prepares the Given state without being one of the actors of a scenario.
TEST_USERS = [
    {"username": "manager1", "role": "manager"},
    {"username": "manager2", "role": "manager"},
    {"username": "setup", "role": "manager"},
    {"username": "reception1", "role": "receptionist"},
]


def password_of(username: str) -> str:
    return f"pw-{username}"


@pytest.fixture
def settings(tmp_path) -> Settings:
    users_file = tmp_path / "users.json"
    users_file.write_text(json.dumps({"users": [{**user, "password": password_of(user["username"])}
                                                for user in TEST_USERS]}), encoding="utf-8")
    # Scenarios start from an empty rule set; only the system section is taken from the shipped initial data.
    shipped = json.loads((REPO / "config" / "rules.initial.json").read_text(encoding="utf-8"))
    initial = tmp_path / "rules.initial.json"
    initial.write_text(json.dumps({"rules": [], "system": shipped["system"]}), encoding="utf-8")
    return Settings(rules_file=tmp_path / "data" / "rules.json",
                    history_file=tmp_path / "data" / "change-history.jsonl",
                    initial_rules_file=initial, users_file=users_file, session_secret="test-secret")


@pytest.fixture
def app(settings):
    return create_app(settings)


@pytest.fixture
def client_for(app):
    """A logged-in client per user (each with its own session cookie); None gives an anonymous client."""
    clients = {}

    def get(username: str | None) -> TestClient:
        if username not in clients:
            client = TestClient(app)
            if username is not None:
                response = client.post("/api/sessions", json={"username": username, "password": password_of(username)})
                assert response.status_code == 200, response.text
            clients[username] = client
        return clients[username]

    return get
