from __future__ import annotations

from dataclasses import dataclass

from youtube_drive_study.config import GoogleDriveStudyConfig
from youtube_drive_study.models import GoogleDocUpload, StudyNote


DOC_MIME_TYPE = "application/vnd.google-apps.document"
DRIVE_SCOPES = (
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/documents",
)


def create_google_doc(note: StudyNote, config: GoogleDriveStudyConfig) -> GoogleDocUpload:
    config.require_google_upload()
    drive_service, docs_service = build_google_services(config)
    file_metadata = {
        "name": note.title,
        "mimeType": DOC_MIME_TYPE,
        "parents": [config.drive_folder_id],
    }
    created = drive_service.files().create(
        body=file_metadata,
        fields="id, webViewLink, name",
        supportsAllDrives=True,
    ).execute()

    requests = build_insert_text_requests(note.markdown)
    docs_service.documents().batchUpdate(
        documentId=created["id"],
        body={"requests": requests},
    ).execute()
    return GoogleDocUpload(document_id=created["id"], web_view_link=created.get("webViewLink", ""))


def build_google_services(config: GoogleDriveStudyConfig):
    try:
        from google.oauth2.service_account import Credentials
        from googleapiclient.discovery import build
    except ImportError as exc:
        raise RuntimeError("Google Drive upload requires google-api-python-client and google-auth.") from exc

    credentials = Credentials.from_service_account_file(
        str(config.service_account_file),
        scopes=list(DRIVE_SCOPES),
    )
    drive_service = build("drive", "v3", credentials=credentials, cache_discovery=False)
    docs_service = build("docs", "v1", credentials=credentials, cache_discovery=False)
    return drive_service, docs_service


def build_insert_text_requests(markdown: str) -> list[dict]:
    return [{"insertText": {"location": {"index": 1}, "text": markdown}}]
