from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from .timeutil import telegram_epoch_to_utc, to_kst


URL_RE = re.compile(r"https?://[^\s<>()\"']+", flags=re.IGNORECASE)


@dataclass(frozen=True)
class NormalizedRecord:
    record_id: str
    chat_id: int
    message_id: int
    captured_at_utc: datetime
    captured_at_kst: datetime
    sender: str
    message_text: str
    urls: list[str]
    raw_update: dict[str, Any]

    @property
    def record_type(self) -> str:
        return "link" if self.urls else "memo"


def normalize_whitespace(text: str) -> str:
    lines = [line.strip() for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    return "\n".join(line for line in lines if line)


def _message_from_update(update: dict[str, Any]) -> dict[str, Any] | None:
    for key in ("message", "edited_message"):
        value = update.get(key)
        if isinstance(value, dict):
            return value
    return None


def _sender_name(message: dict[str, Any]) -> str:
    sender = message.get("from") or {}
    username = sender.get("username")
    first = sender.get("first_name", "")
    last = sender.get("last_name", "")
    display = " ".join(part for part in (first, last) if part).strip()
    return username or display or str(sender.get("id", "unknown"))


def _extract_entity_urls(text: str, entities: list[dict[str, Any]] | None) -> list[str]:
    urls: list[str] = []
    if not entities:
        return urls
    for entity in entities:
        if entity.get("type") == "text_link" and entity.get("url"):
            urls.append(str(entity["url"]))
        elif entity.get("type") == "url":
            offset = int(entity.get("offset", 0))
            length = int(entity.get("length", 0))
            urls.append(text[offset : offset + length])
    return urls


def extract_urls(text: str, entities: list[dict[str, Any]] | None = None) -> list[str]:
    urls = _extract_entity_urls(text, entities)
    urls.extend(URL_RE.findall(text))

    deduped: list[str] = []
    seen: set[str] = set()
    for url in urls:
        cleaned = url.rstrip(".,;:)]}>'\"")
        if cleaned and cleaned not in seen:
            deduped.append(cleaned)
            seen.add(cleaned)
    return deduped


def normalize_update(update: dict[str, Any]) -> NormalizedRecord | None:
    message = _message_from_update(update)
    if not message:
        return None

    text = message.get("text")
    entities = message.get("entities")
    if text is None:
        text = message.get("caption")
        entities = message.get("caption_entities")
    if text is None:
        return None

    normalized_text = normalize_whitespace(str(text))
    if not normalized_text:
        return None

    chat = message.get("chat") or {}
    chat_id = int(chat["id"])
    message_id = int(message["message_id"])
    captured_at_utc = telegram_epoch_to_utc(int(message["date"]))
    captured_at_kst = to_kst(captured_at_utc)
    urls = extract_urls(normalized_text, entities)
    sender = _sender_name(message)
    record_id = build_record_id(chat_id, message_id, captured_at_utc.isoformat(), normalized_text)

    return NormalizedRecord(
        record_id=record_id,
        chat_id=chat_id,
        message_id=message_id,
        captured_at_utc=captured_at_utc,
        captured_at_kst=captured_at_kst,
        sender=sender,
        message_text=normalized_text,
        urls=urls,
        raw_update=update,
    )


def build_record_id(chat_id: int, message_id: int, captured_at_utc: str, message_text: str) -> str:
    payload = json.dumps(
        {
            "chat_id": chat_id,
            "message_id": message_id,
            "captured_at_utc": captured_at_utc,
            "message_text": message_text,
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]
