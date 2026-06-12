from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class GoogleDriveStudyConfig:
    service_account_file: Path | None
    drive_folder_id: str | None
    transcript_languages: tuple[str, ...]
    output_dir: Path

    @classmethod
    def from_sources(
        cls,
        service_account_file: str | None,
        drive_folder_id: str | None,
        transcript_languages: list[str] | tuple[str, ...] | None,
        output_dir: str | None,
    ) -> "GoogleDriveStudyConfig":
        languages = transcript_languages or read_languages_env()
        env_service_account = os.environ.get("GOOGLE_SERVICE_ACCOUNT_FILE")
        env_folder_id = os.environ.get("GOOGLE_DRIVE_FOLDER_ID")
        env_output_dir = os.environ.get("YOUTUBE_STUDY_OUTPUT_DIR", "output")
        return cls(
            service_account_file=Path(service_account_file or env_service_account).resolve()
            if service_account_file or env_service_account
            else None,
            drive_folder_id=(drive_folder_id or env_folder_id or None),
            transcript_languages=tuple(language.strip() for language in languages if language.strip()),
            output_dir=Path(output_dir or env_output_dir).resolve(),
        )

    def require_google_upload(self) -> None:
        if not self.service_account_file:
            raise RuntimeError("Missing Google service account file. Set GOOGLE_SERVICE_ACCOUNT_FILE or pass --service-account-file.")
        if not self.service_account_file.exists():
            raise RuntimeError(f"Google service account file not found: {self.service_account_file}")
        if not self.drive_folder_id:
            raise RuntimeError("Missing Google Drive folder ID. Set GOOGLE_DRIVE_FOLDER_ID or pass --folder-id.")


@dataclass(frozen=True)
class LocalStudyConfig:
    output_dir: Path
    transcript_languages: tuple[str, ...]
    whisper_model: str
    keep_video: bool
    skip_captures: bool
    skip_slides: bool

    @classmethod
    def from_sources(
        cls,
        output_dir: str | Path | None = None,
        transcript_languages: list[str] | tuple[str, ...] | None = None,
        whisper_model: str | None = None,
        keep_video: bool = True,
        skip_captures: bool = False,
        skip_slides: bool = False,
    ) -> "LocalStudyConfig":
        languages = transcript_languages or read_languages_env()
        return cls(
            output_dir=Path(output_dir or os.environ.get("YOUTUBE_STUDY_OUTPUT_DIR", "output")),
            transcript_languages=tuple(language.strip() for language in languages if language.strip()),
            whisper_model=whisper_model or os.environ.get("YOUTUBE_STUDY_WHISPER_MODEL", "medium"),
            keep_video=keep_video,
            skip_captures=skip_captures,
            skip_slides=skip_slides,
        )


def read_languages_env() -> tuple[str, ...]:
    raw = os.environ.get("YOUTUBE_TRANSCRIPT_LANGUAGES", "ko,en")
    return tuple(part.strip() for part in raw.split(",") if part.strip())
