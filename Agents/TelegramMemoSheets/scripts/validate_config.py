from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from telegram_memo_sheets.config import (  # noqa: E402
    load_config,
    read_apps_script_secret,
    read_telegram_token,
    redact_secret,
)
from telegram_memo_sheets.ledger import Ledger  # noqa: E402
from telegram_memo_sheets.sheets import SHEET_HEADERS, post_apps_script  # noqa: E402


def validate(config_path: str, check_webhook: bool = False) -> dict:
    config = load_config(config_path)
    issues: list[str] = []
    warnings: list[str] = []

    try:
        token = read_telegram_token(config)
        token_status = f"found:{redact_secret(token)}"
    except Exception as exc:
        token_status = "missing"
        issues.append(str(exc))

    if not config.allowed_chat_ids:
        issues.append(
            "telegram.allowed_chat_ids must contain your Telegram private chat ID. "
            "Send a message to your bot, call getUpdates, then copy message.chat.id."
        )
    if 123456789 in config.allowed_chat_ids:
        issues.append("telegram.allowed_chat_ids still contains the placeholder value 123456789.")

    config.ledger_path.parent.mkdir(parents=True, exist_ok=True)
    Ledger(config.ledger_path).init()

    if not config.apps_script_webhook_url or "YOUR_DEPLOYMENT_ID" in config.apps_script_webhook_url:
        issues.append("apps_script.webhook_url must be replaced with your deployed Apps Script Web App URL.")

    try:
        secret = read_apps_script_secret(config)
        apps_script_secret_status = f"found:{redact_secret(secret)}"
    except Exception as exc:
        apps_script_secret_status = "missing"
        issues.append(str(exc))

    if not config.sheet_name:
        issues.append("apps_script.sheet_name must not be empty.")

    webhook_check = "not_run"
    if check_webhook and not issues:
        try:
            post_apps_script(
                config.apps_script_webhook_url,
                {
                    "secret": read_apps_script_secret(config),
                    "sheet_name": config.sheet_name,
                    "headers": SHEET_HEADERS,
                    "rows": [],
                },
            )
            webhook_check = "ok"
        except Exception as exc:
            webhook_check = "failed"
            issues.append(str(exc))

    if config.log_path.exists() and config.log_path.stat().st_size > 20_000_000:
        warnings.append("Log file is larger than 20 MB; consider rotating it.")

    return {
        "ok": not issues,
        "issues": issues,
        "warnings": warnings,
        "telegram_token": token_status,
        "allowed_chat_ids": sorted(config.allowed_chat_ids),
        "ledger_path": str(config.ledger_path),
        "apps_script_webhook_url_set": bool(
            config.apps_script_webhook_url and "YOUR_DEPLOYMENT_ID" not in config.apps_script_webhook_url
        ),
        "apps_script_secret": apps_script_secret_status,
        "apps_script_secret_path": str(config.apps_script_secret_path),
        "webhook_check": webhook_check,
        "sheet_name": config.sheet_name,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate TelegramMemoSheets configuration.")
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--check-webhook", action="store_true", help="POST an empty payload to Apps Script.")
    args = parser.parse_args()

    result = validate(args.config, check_webhook=args.check_webhook)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
