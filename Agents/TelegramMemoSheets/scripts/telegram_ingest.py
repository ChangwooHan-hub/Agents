from __future__ import annotations

import argparse
import json
import logging
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from telegram_memo_sheets.config import load_config, read_telegram_token  # noqa: E402
from telegram_memo_sheets.ledger import Ledger  # noqa: E402
from telegram_memo_sheets.logging_util import setup_logging  # noqa: E402
from telegram_memo_sheets.normalize import normalize_update  # noqa: E402


def read_offset(path: Path) -> int | None:
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8").strip()
    return int(text) if text else None


def write_offset(path: Path, offset: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(str(offset), encoding="utf-8")


def telegram_get_updates(token: str, offset: int | None, timeout_seconds: int) -> list[dict]:
    params = {"timeout": timeout_seconds, "allowed_updates": json.dumps(["message", "edited_message"])}
    if offset is not None:
        params["offset"] = offset
    url = f"https://api.telegram.org/bot{token}/getUpdates?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(url, timeout=timeout_seconds + 10) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not payload.get("ok"):
        raise RuntimeError(f"Telegram API returned not ok: {payload}")
    return payload.get("result", [])


def process_updates(updates: list[dict], allowed_chat_ids: set[int], ledger: Ledger) -> tuple[int, int, int]:
    inserted = 0
    duplicates = 0
    rejected = 0
    for update in updates:
        record = normalize_update(update)
        if record is None:
            logging.info("Skipped unsupported update_id=%s", update.get("update_id"))
            continue
        if record.chat_id not in allowed_chat_ids:
            rejected += 1
            logging.warning(
                "Rejected unauthorized chat update_id=%s chat_id=%s message_id=%s",
                update.get("update_id"),
                record.chat_id,
                record.message_id,
            )
            continue
        if ledger.insert(record):
            inserted += 1
            logging.info("Inserted record_id=%s message_id=%s", record.record_id, record.message_id)
        else:
            duplicates += 1
            logging.info("Skipped duplicate record_id=%s message_id=%s", record.record_id, record.message_id)
    return inserted, duplicates, rejected


def run_once(config_path: str) -> int:
    config = load_config(config_path)
    setup_logging(config.log_path)
    token = read_telegram_token(config)
    if not config.allowed_chat_ids:
        raise RuntimeError("No allowed Telegram chat IDs configured. Failing closed.")

    offset = read_offset(config.offset_path)
    updates = telegram_get_updates(token, offset, config.poll_timeout_seconds)
    ledger = Ledger(config.ledger_path)
    inserted, duplicates, rejected = process_updates(updates, config.allowed_chat_ids, ledger)
    if updates:
        next_offset = max(int(update["update_id"]) for update in updates) + 1
        write_offset(config.offset_path, next_offset)
    logging.info(
        "Ingest complete updates=%s inserted=%s duplicates=%s rejected=%s",
        len(updates),
        inserted,
        duplicates,
        rejected,
    )
    return inserted


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest Telegram bot messages into the local ledger.")
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--once", action="store_true", help="Poll once and exit.")
    parser.add_argument("--loop", action="store_true", help="Poll forever.")
    parser.add_argument("--sleep-seconds", type=int, default=5)
    args = parser.parse_args()

    if not args.once and not args.loop:
        args.once = True

    if args.once:
        run_once(args.config)
        return 0

    while True:
        try:
            run_once(args.config)
        except Exception:
            logging.exception("Telegram ingest iteration failed")
        time.sleep(args.sleep_seconds)


if __name__ == "__main__":
    raise SystemExit(main())
