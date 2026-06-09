from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from telegram_memo_sheets.sheets import post_apps_script


class FakeResponse:
    def __init__(self, payload: dict):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


class SheetsWebhookTests(unittest.TestCase):
    def test_post_apps_script_returns_json_payload(self):
        with patch("urllib.request.urlopen", return_value=FakeResponse({"ok": True, "inserted_ids": ["abc"]})):
            result = post_apps_script("https://script.google.com/macros/s/test/exec", {"rows": []})
        self.assertEqual(result["inserted_ids"], ["abc"])

    def test_post_apps_script_rejects_placeholder_url(self):
        with self.assertRaises(RuntimeError):
            post_apps_script("https://script.google.com/macros/s/YOUR_DEPLOYMENT_ID/exec", {})

    def test_post_apps_script_rejects_non_ok_response(self):
        with patch("urllib.request.urlopen", return_value=FakeResponse({"ok": False, "error": "unauthorized"})):
            with self.assertRaises(RuntimeError):
                post_apps_script("https://script.google.com/macros/s/test/exec", {})


if __name__ == "__main__":
    unittest.main()
