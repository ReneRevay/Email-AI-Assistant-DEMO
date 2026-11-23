"""Email Processing Records (DO-EmailProcessingRecords, ART-ProcessedEmailsSQLite) – one record per email (BR-017).

Each record is stored as the contract's EmailProcessingRecord document, keyed by the email's Message-ID.
"""

import json
import sqlite3
from pathlib import Path


class Records:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path, isolation_level=None)
        self._db.execute("create table if not exists records (message_id text primary key, record text not null)")

    def get(self, message_id: str) -> dict | None:
        row = self._db.execute("select record from records where message_id = ?", (message_id,)).fetchone()
        return json.loads(row[0]) if row else None

    def save(self, record: dict) -> None:
        self._db.execute("insert or replace into records (message_id, record) values (?, ?)",
                         (record["messageId"], json.dumps(record, ensure_ascii=False)))

    def all(self) -> list[dict]:
        return [json.loads(row[0]) for row in self._db.execute("select record from records")]
