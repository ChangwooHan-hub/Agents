from __future__ import annotations

import json
import urllib.error
import urllib.request
from datetime import datetime

from .config import AppConfig, read_apps_script_secret
from .ledger import LedgerRow
from .timeutil import KST


SHEET_HEADERS = [
    "record_id",
    "captured_date",
    "captured_time",
    "type",
    "title_or_summary",
    "url",
    "memo",
    "raw_message",
    "source",
    "telegram_chat_id",
    "telegram_message_id",
    "imported_at",
]


def row_title_or_summary(row: LedgerRow) -> str:
    first_line = row.message_text.splitlines()[0] if row.message_text else ""
    for url in row.urls:
        first_line = first_line.replace(url, "").strip()
    return first_line[:120]


def row_memo(row: LedgerRow) -> str:
    text = row.message_text
    for url in row.urls:
        text = text.replace(url, "").strip()
    return text


def to_sheet_row(row: LedgerRow, imported_at: datetime | None = None) -> list[str]:
    imported = imported_at or datetime.now(KST)
    return [
        row.record_id,
        row.captured_date_kst,
        row.captured_time_kst,
        row.record_type,
        row_title_or_summary(row),
        "\n".join(row.urls),
        row_memo(row),
        row.message_text,
        "telegram",
        str(row.chat_id),
        str(row.message_id),
        imported.isoformat(timespec="seconds"),
    ]


def append_rows(config: AppConfig, rows: list[LedgerRow]) -> tuple[int, list[str], list[str]]:
    imported_at = datetime.now(KST)
    payload = {
        "secret": read_apps_script_secret(config),
        "sheet_name": config.sheet_name,
        "headers": SHEET_HEADERS,
        "rows": [to_sheet_row(row, imported_at) for row in rows],
    }
    response = post_apps_script(config.apps_script_webhook_url, payload)

    inserted_ids = [str(value) for value in response.get("inserted_ids", [])]
    skipped_ids = [str(value) for value in response.get("skipped_ids", [])]
    inserted_count = int(response.get("inserted_count", len(inserted_ids)))
    return inserted_count, inserted_ids, skipped_ids


def post_apps_script(webhook_url: str, payload: dict) -> dict:
    if not webhook_url or "YOUR_DEPLOYMENT_ID" in webhook_url:
        raise RuntimeError("Apps Script webhook_url is not configured.")

    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        webhook_url,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            text = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        hint = ""
        if exc.code in (401, 403):
            hint = (
                " Check the Apps Script Web App deployment: Execute as must be 'Me', "
                "Who has access must be 'Anyone', and config.json must use the /exec Web App URL."
            )
        raise RuntimeError(f"Apps Script HTTP error {exc.code}.{hint} Response: {detail[:1000]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Apps Script request failed: {exc}") from exc

    try:
        result = json.loads(text)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Apps Script returned non-JSON response: {text[:300]}") from exc

    if not result.get("ok"):
        raise RuntimeError(f"Apps Script rejected export: {result}")
    return result
