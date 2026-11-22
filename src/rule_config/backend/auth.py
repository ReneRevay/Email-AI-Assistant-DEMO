"""Fixed mock-up users and password check (ADR-001)."""

import hmac
import json
from dataclasses import dataclass
from pathlib import Path

ROLES = {"manager", "receptionist"}


@dataclass(frozen=True)
class User:
    username: str
    role: str


class Users:
    def __init__(self, entries: list[dict]):
        self._passwords = {}
        self._users = {}
        for entry in entries:
            if entry["role"] not in ROLES:
                raise ValueError(f"Unknown role {entry['role']!r} for user {entry['username']!r}")
            self._passwords[entry["username"]] = entry["password"]
            self._users[entry["username"]] = User(entry["username"], entry["role"])

    @classmethod
    def from_file(cls, path: Path) -> "Users":
        if not path.exists():
            raise FileNotFoundError(f"Users file {path} is missing; copy config/users.example.json and set passwords.")
        return cls(json.loads(path.read_text(encoding="utf-8"))["users"])

    def authenticate(self, username: str, password: str) -> User | None:
        # Compare even for unknown users so the response time does not reveal which usernames exist.
        expected = self._passwords.get(username, "")
        matches = hmac.compare_digest(expected.encode(), password.encode())
        return self._users[username] if matches and username in self._users else None
