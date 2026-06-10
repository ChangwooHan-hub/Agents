from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path

from .normalize import NormalizedRecord
from .timeutil import kst_day_window


@dataclass(frozen=True)
class LedgerRow:
    record_id: str
    chat_id: int
    message_id: int
    captured_at_utc: str
    captured_at_kst: str
    captured_date_kst: str
    captured_time_kst: str
    sender: str
    message_text: str
    urls: list[str]
    raw_update_json: str
    exported_at_utc: str | None

    @property
    def record_type(self) -> str:
        return "link" if self.urls else "memo"


class Ledger:
    def __init__(self, path: Path):
        self.path = path

    def connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def init(self) -> None:
        conn = self.connect()
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS records (
                    record_id TEXT PRIMARY KEY,
                    chat_id INTEGER NOT NULL,
                    message_id INTEGER NOT NULL,
                    captured_at_utc TEXT NOT NULL,
                    captured_at_kst TEXT NOT NULL,
                    captured_date_kst TEXT NOT NULL,
                    captured_time_kst TEXT NOT NULL,
                    sender TEXT NOT NULL,
                    message_text TEXT NOT NULL,
                    urls_json TEXT NOT NULL,
                    raw_update_json TEXT NOT NULL,
                    created_at_utc TEXT NOT NULL,
                    exported_at_utc TEXT
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_records_captured_kst ON records(captured_at_kst)"
            )
            conn.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS idx_records_chat_message ON records(chat_id, message_id)"
            )
            conn.commit()
        finally:
            conn.close()

    def insert(self, record: NormalizedRecord) -> bool:
        self.init()
        conn = self.connect()
        try:
            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO records (
                    record_id, chat_id, message_id, captured_at_utc, captured_at_kst,
                    captured_date_kst, captured_time_kst, sender, message_text,
                    urls_json, raw_update_json, created_at_utc
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.record_id,
                    record.chat_id,
                    record.message_id,
                    record.captured_at_utc.isoformat(timespec="seconds"),
                    record.captured_at_kst.isoformat(timespec="seconds"),
                    record.captured_at_kst.date().isoformat(),
                    record.captured_at_kst.strftime("%H:%M:%S"),
                    record.sender,
                    record.message_text,
                    json.dumps(record.urls, ensure_ascii=False),
                    json.dumps(record.raw_update, ensure_ascii=False, sort_keys=True),
                    datetime.now(timezone.utc).isoformat(timespec="seconds"),
                ),
            )
            conn.commit()
            return cursor.rowcount == 1
        finally:
            conn.close()

    def query_kst_date(self, target_date: date) -> list[LedgerRow]:
        self.init()
        start, end = kst_day_window(target_date)
        return self.query_kst_window(start, end)

    def query_kst_window(self, start: datetime, end: datetime) -> list[LedgerRow]:
        self.init()
        conn = self.connect()
        try:
            rows = conn.execute(
                """
                SELECT * FROM records
                WHERE captured_at_kst >= ? AND captured_at_kst < ?
                ORDER BY captured_at_kst, record_id
                """,
                (start.isoformat(timespec="seconds"), end.isoformat(timespec="seconds")),
            ).fetchall()
            return [_row_from_sqlite(row) for row in rows]
        finally:
            conn.close()

    def mark_exported(self, record_ids: list[str]) -> None:
        if not record_ids:
            return
        exported_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        self.init()
        conn = self.connect()
        try:
            conn.executemany(
                "UPDATE records SET exported_at_utc = ? WHERE record_id = ?",
                [(exported_at, record_id) for record_id in record_ids],
            )
            conn.commit()
        finally:
            conn.close()


def _row_from_sqlite(row: sqlite3.Row) -> LedgerRow:
    return LedgerRow(
        record_id=row["record_id"],
        chat_id=int(row["chat_id"]),
        message_id=int(row["message_id"]),
        captured_at_utc=row["captured_at_utc"],
        captured_at_kst=row["captured_at_kst"],
        captured_date_kst=row["captured_date_kst"],
        captured_time_kst=row["captured_time_kst"],
        sender=row["sender"],
        message_text=row["message_text"],
        urls=json.loads(row["urls_json"]),
        raw_update_json=row["raw_update_json"],
        exported_at_utc=row["exported_at_utc"],
    )
