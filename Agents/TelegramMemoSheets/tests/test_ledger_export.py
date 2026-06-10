from __future__ import annotations

import json
import unittest
from datetime import date

from telegram_memo_sheets.ledger import Ledger
from telegram_memo_sheets.normalize import normalize_update
from telegram_memo_sheets.sheets import to_sheet_row
from telegram_memo_sheets.timeutil import kst_day_window, previous_kst_day, previous_noon_window


def make_update(message_id: int, epoch: int, text: str) -> dict:
    return {
        "update_id": message_id,
        "message": {
            "message_id": message_id,
            "date": epoch,
            "from": {"id": 123, "first_name": "Test"},
            "chat": {"id": 123, "type": "private"},
            "text": text,
        },
    }


class LedgerExportTests(unittest.TestCase):
    def test_ledger_queries_kst_date_boundaries(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as tmp:
            ledger = Ledger(Path(tmp) / "ledger.sqlite3")
            before = normalize_update(make_update(1, 1780844399, "before"))
            start = normalize_update(make_update(2, 1780844400, "start https://example.com"))
            end_minus_one = normalize_update(make_update(3, 1780930799, "end"))
            after = normalize_update(make_update(4, 1780930800, "after"))

            for record in (before, start, end_minus_one, after):
                self.assertIsNotNone(record)
                assert record is not None
                ledger.insert(record)

            rows = ledger.query_kst_date(date(2026, 6, 8))
            self.assertEqual([row.message_text for row in rows], ["start https://example.com", "end"])
            self.assertEqual(to_sheet_row(rows[0])[3], "link")

    def test_previous_day_uses_kst(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo

        now = datetime(2026, 6, 9, 12, 0, tzinfo=ZoneInfo("Asia/Seoul"))
        self.assertEqual(previous_kst_day(now), date(2026, 6, 8))
        start, end = kst_day_window(date(2026, 6, 8))
        self.assertEqual(start.isoformat(), "2026-06-08T00:00:00+09:00")
        self.assertEqual(end.isoformat(), "2026-06-09T00:00:00+09:00")

    def test_previous_noon_window_uses_kst(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo

        now = datetime(2026, 6, 10, 13, 0, tzinfo=ZoneInfo("Asia/Seoul"))
        start, end = previous_noon_window(now)
        self.assertEqual(start.isoformat(), "2026-06-09T12:00:00+09:00")
        self.assertEqual(end.isoformat(), "2026-06-10T12:00:00+09:00")

    def test_ledger_queries_custom_kst_window(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from datetime import datetime
        from zoneinfo import ZoneInfo

        with TemporaryDirectory() as tmp:
            ledger = Ledger(Path(tmp) / "ledger.sqlite3")
            before = normalize_update(make_update(10, 1780973999, "before-noon"))
            start = normalize_update(make_update(11, 1780974000, "start-noon"))
            end_minus_one = normalize_update(make_update(12, 1781060399, "before-next-noon"))
            after = normalize_update(make_update(13, 1781060400, "after-next-noon"))

            for record in (before, start, end_minus_one, after):
                self.assertIsNotNone(record)
                assert record is not None
                ledger.insert(record)

            start_dt = datetime(2026, 6, 9, 12, 0, tzinfo=ZoneInfo("Asia/Seoul"))
            end_dt = datetime(2026, 6, 10, 12, 0, tzinfo=ZoneInfo("Asia/Seoul"))
            rows = ledger.query_kst_window(start_dt, end_dt)
            self.assertEqual([row.message_text for row in rows], ["start-noon", "before-next-noon"])

    def test_duplicate_insert_is_ignored(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as tmp:
            ledger = Ledger(Path(tmp) / "ledger.sqlite3")
            record = normalize_update(make_update(1, 1780844400, "same"))
            self.assertIsNotNone(record)
            assert record is not None
            self.assertTrue(ledger.insert(record))
            self.assertFalse(ledger.insert(record))
            rows = ledger.query_kst_date(date(2026, 6, 8))
            self.assertEqual(len(rows), 1)
            self.assertEqual(json.loads(rows[0].raw_update_json)["message"]["message_id"], 1)


if __name__ == "__main__":
    unittest.main()
