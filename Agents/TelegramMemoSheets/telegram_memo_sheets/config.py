from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class AppConfig:
    root_dir: Path
    raw: dict[str, Any]

    @property
    def allowed_chat_ids(self) -> set[int]:
        values = self.raw.get("telegram", {}).get("allowed_chat_ids", [])
        return {int(value) for value in values}

    @property
    def ledger_path(self) -> Path:
        return self.resolve_path(self.raw.get("storage", {}).get("ledger_path", "data/telegram_memos.sqlite3"))

    @property
    def offset_path(self) -> Path:
        return self.resolve_path(self.raw.get("telegram", {}).get("offset_path", "data/telegram_offset.txt"))

    @property
    def log_path(self) -> Path:
        return self.resolve_path(self.raw.get("logging", {}).get("log_path", "logs/telegram_memo_sheets.log"))

    @property
    def poll_timeout_seconds(self) -> int:
        return int(self.raw.get("telegram", {}).get("poll_timeout_seconds", 20))

    @property
    def apps_script_webhook_url(self) -> str:
        return str(self.raw.get("apps_script", {}).get("webhook_url", "")).strip()

    @property
    def apps_script_secret_path(self) -> Path:
        return self.resolve_path(
            self.raw.get("apps_script", {}).get("shared_secret_file", "secrets/apps-script-secret.txt")
        )

    @property
    def sheet_name(self) -> str:
        return str(self.raw.get("apps_script", {}).get("sheet_name", "TelegramMemos")).strip()

    def resolve_path(self, value: str | Path) -> Path:
        path = Path(value)
        return path if path.is_absolute() else self.root_dir / path


def load_config(path: str | Path = "config.json") -> AppConfig:
    config_path = Path(path)
    if not config_path.is_absolute():
        config_path = Path.cwd() / config_path
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    raw = json.loads(config_path.read_text(encoding="utf-8"))
    return AppConfig(root_dir=config_path.parent, raw=raw)


def read_telegram_token(config: AppConfig) -> str:
    telegram = config.raw.get("telegram", {})
    env_name = str(telegram.get("bot_token_env", "TELEGRAM_BOT_TOKEN"))
    token = os.environ.get(env_name, "").strip()
    if token:
        return token

    token_file_value = telegram.get("bot_token_file")
    if token_file_value:
        token_file = config.resolve_path(token_file_value)
        if token_file.exists():
            token = token_file.read_text(encoding="utf-8").strip()
            if token:
                return token

    raise RuntimeError(
        f"Telegram bot token not found. Set ${env_name} or create {telegram.get('bot_token_file')}."
    )


def read_apps_script_secret(config: AppConfig) -> str:
    path = config.apps_script_secret_path
    if path.exists():
        secret = path.read_text(encoding="utf-8").strip()
        if secret:
            return secret
    raise RuntimeError(f"Apps Script shared secret not found: {path}")


def redact_secret(value: str, keep: int = 4) -> str:
    if not value:
        return ""
    if len(value) <= keep * 2:
        return "*" * len(value)
    return f"{value[:keep]}...{value[-keep:]}"
