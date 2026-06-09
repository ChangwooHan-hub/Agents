from __future__ import annotations

import unittest

from telegram_memo_sheets.normalize import extract_urls, normalize_update


class NormalizeTests(unittest.TestCase):
    def test_extract_urls_dedupes_and_trims_punctuation(self):
        text = "See https://example.com/a, and https://example.com/a plus https://openai.com/x)."
        self.assertEqual(extract_urls(text), ["https://example.com/a", "https://openai.com/x"])

    def test_normalize_update_text_message(self):
        update = {
            "update_id": 1,
            "message": {
                "message_id": 99,
                "date": 1780930800,
                "from": {"id": 123, "first_name": "Test"},
                "chat": {"id": 123, "type": "private"},
                "text": "note\nhttps://example.com",
            },
        }
        record = normalize_update(update)
        self.assertIsNotNone(record)
        assert record is not None
        self.assertEqual(record.chat_id, 123)
        self.assertEqual(record.message_id, 99)
        self.assertEqual(record.urls, ["https://example.com"])
        self.assertEqual(record.message_text, "note\nhttps://example.com")

    def test_normalize_update_unsupported_message_returns_none(self):
        update = {"update_id": 1, "message": {"message_id": 99, "date": 1780930800, "chat": {"id": 123}}}
        self.assertIsNone(normalize_update(update))


if __name__ == "__main__":
    unittest.main()
