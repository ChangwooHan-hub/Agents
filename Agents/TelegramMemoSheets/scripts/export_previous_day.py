from __future__ import annotations

import argparse
import csv
import json
import logging
import sys
from datetime import date, datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from telegram_memo_sheets.config import load_config  # noqa: E402
from telegram_memo_sheets.ledger import Ledger, LedgerRow  # noqa: E402
from telegram_memo_sheets.logging_util import setup_logging  # noqa: E402
from telegram_memo_sheets.sheets import SHEET_HEADERS, append_rows, to_sheet_row  # noqa: E402
from telegram_memo_sheets.timeutil import KST, kst_day_window, previous_kst_day  # noqa: E402


def write_preview_csv(path: Path, rows: list[LedgerRow]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(SHEET_HEADERS)
        for row in rows:
            writer.writerow(to_sheet_row(row))


def write_manifest(path: Path, manifest: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def build_manifest(export_date: date, status: str, selected: list[LedgerRow], inserted_ids: list[str], skipped_ids: list[str]) -> dict:
    start, end = kst_day_window(export_date)
    return {
        "status": status,
        "export_date": export_date.isoformat(),
        "window_start_kst": start.isoformat(timespec="seconds"),
        "window_end_kst": end.isoformat(timespec="seconds"),
        "selected_count": len(selected),
        "inserted_count": len(inserted_ids),
        "skipped_count": len(skipped_ids),
        "selected_ids": [row.record_id for row in selected],
        "inserted_ids": inserted_ids,
        "skipped_ids": skipped_ids,
        "created_at_kst": datetime.now(KST).isoformat(timespec="seconds"),
    }


def export(config_path: str, export_date: date, dry_run: bool, preview_path: Path, manifest_path: Path) -> dict:
    config = load_config(config_path)
    setup_logging(config.log_path)
    ledger = Ledger(config.ledger_path)
    rows = ledger.query_kst_date(export_date)
    write_preview_csv(preview_path, rows)

    if not rows:
        manifest = build_manifest(export_date, "no_rows", rows, [], [])
        write_manifest(manifest_path, manifest)
        logging.info("No rows selected for export_date=%s", export_date)
        return manifest

    if dry_run:
        manifest = build_manifest(export_date, "dry_run", rows, [], [])
        write_manifest(manifest_path, manifest)
        logging.info("Dry-run selected_count=%s export_date=%s", len(rows), export_date)
        return manifest

    inserted_count, inserted_ids, skipped_ids = append_rows(config, rows)
    ledger.mark_exported(inserted_ids)
    status = "done" if inserted_count or skipped_ids else "no_new_rows"
    manifest = build_manifest(export_date, status, rows, inserted_ids, skipped_ids)
    write_manifest(manifest_path, manifest)
    logging.info(
        "Export complete export_date=%s selected=%s inserted=%s skipped=%s",
        export_date,
        len(rows),
        len(inserted_ids),
        len(skipped_ids),
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Export previous KST day's Telegram memos to Google Sheets.")
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--date", help="Export date in YYYY-MM-DD. Default: previous KST day.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--preview", default="output/step03_daily_preview.csv")
    parser.add_argument("--manifest", default="output/step04B_export_manifest.json")
    args = parser.parse_args()

    export_date = date.fromisoformat(args.date) if args.date else previous_kst_day()
    config = load_config(args.config)
    preview_path = config.resolve_path(args.preview)
    manifest_path = config.resolve_path(args.manifest)
    manifest = export(args.config, export_date, args.dry_run, preview_path, manifest_path)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
