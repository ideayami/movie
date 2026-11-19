import os
from pathlib import Path

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def upload_video(path: Path, script: dict, settings: dict) -> str:
    creds = Credentials(
        token=None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
        scopes=SCOPES,
    )
    youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)

    privacy = settings.get("youtube_privacy_status", "private")
    if privacy not in {"private", "unlisted", "public"}:
        raise ValueError("Invalid YouTube privacy status.")

    description = script["description"][:4900]
    if "#shorts" not in description.lower():
        description += "\n\n#Shorts"

    body = {
        "snippet": {
            "title": script["title"][:100],
            "description": description,
            "categoryId": settings.get("youtube_category_id", "27"),
            "defaultLanguage": "ja",
            "defaultAudioLanguage": "ja",
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
            # AI disclosure ("altered or synthetic content"). Keep True for AI video.
            "containsSyntheticMedia": bool(
                settings.get("youtube_contains_synthetic_media", True)
            ),
        },
    }
    media = MediaFileUpload(
        str(path), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True
    )
    request = youtube.videos().insert(
        part="snippet,status", body=body, media_body=media
    )
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"YouTube upload: {int(status.progress() * 100)}%")
    return response["id"]
