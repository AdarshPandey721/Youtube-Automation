"""Upload full_story.mp4 (+ thumbnail) and auto-cut Shorts to YouTube with scheduled publish times."""

from __future__ import annotations

import argparse
import datetime
import json
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.json"
CLIENT_SECRET = ROOT / "client_secret.json"
TOKEN_PATH = ROOT / "token.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def get_youtube_client():
    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CLIENT_SECRET.exists():
                raise SystemExit(f"Missing {CLIENT_SECRET}. Download OAuth Desktop JSON from Google Cloud Console.")
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET), SCOPES)
            creds = flow.run_local_server(port=0)
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds)


def next_utc_iso(ist_hhmm: str) -> str:
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    now = datetime.datetime.now(ist)
    hh, mm = map(int, ist_hhmm.split(":"))
    target = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if target <= now + datetime.timedelta(minutes=15):
        target += datetime.timedelta(days=1)
    return target.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def upload_video(
    youtube,
    video_path: Path,
    title: str,
    description: str,
    tags: list[str],
    category_id: str,
    privacy_status: str,
    publish_at: str | None = None,
    thumbnail_path: Path | None = None,
    contains_synthetic: bool = False,
) -> str:
    status = {
        "privacyStatus": "private" if publish_at else privacy_status,
        "selfDeclaredMadeForKids": False,
        "containsSyntheticMedia": bool(contains_synthetic),
    }
    if publish_at:
        status["publishAt"] = publish_at

    body = {
        "snippet": {
            "title": title[:100],
            "description": description,
            "tags": tags,
            "categoryId": category_id,
            "defaultLanguage": "hi",
        },
        "status": status,
    }
    media = MediaFileUpload(str(video_path), chunksize=-1, resumable=True)
    req = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid_id = resp["id"]
    print(f"Uploaded: https://www.youtube.com/watch?v={vid_id}")

    if thumbnail_path and thumbnail_path.exists():
        youtube.thumbnails().set(
            videoId=vid_id,
            media_body=MediaFileUpload(str(thumbnail_path)),
        ).execute()
        print("Thumbnail set.")
    return vid_id


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", required=True)
    ap.add_argument("--schedule", action="store_true", help="Schedule publishAt times from config.json")
    args = ap.parse_args()

    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    yt_cfg = cfg["youtube"]
    job_dir = Path(args.job).resolve()
    project = json.loads((job_dir / "project.json").read_text(encoding="utf-8"))
    meta = project["youtube"]

    youtube = get_youtube_client()
    times = yt_cfg.get("publish_schedule_hours_ist", ["18:00", "20:00", "21:30", "22:30"])

    full_mp4 = job_dir / "renders" / "full_story.mp4"
    thumb = job_dir / "renders" / "thumbnail.jpg"
    upload_video(
        youtube,
        full_mp4,
        meta["title"],
        meta["description"],
        meta["tags"],
        yt_cfg.get("category_id", "24"),
        yt_cfg.get("privacy_status", "private"),
        publish_at=next_utc_iso(times[0]) if args.schedule else None,
        thumbnail_path=thumb,
        contains_synthetic=yt_cfg.get("contains_synthetic_media", False),
    )

    for idx, short_mp4 in enumerate(sorted((job_dir / "renders").glob("short_*.mp4")), start=1):
        hooks = meta.get("shorts_hooks", [])
        hook = hooks[idx - 1] if idx - 1 < len(hooks) else f"Part {idx}"
        s_title = f"{project['title_hi']} | {hook} #shorts #hindihorror"
        s_desc = f"{meta['description']}\n\n#shorts #horrorstories #bhootiyakahani"
        pub = next_utc_iso(times[idx]) if (args.schedule and idx < len(times)) else None
        upload_video(
            youtube,
            short_mp4,
            s_title,
            s_desc,
            meta["tags"] + ["shorts"],
            yt_cfg.get("category_id", "24"),
            yt_cfg.get("privacy_status", "private"),
            publish_at=pub,
            contains_synthetic=yt_cfg.get("contains_synthetic_media", False),
        )


if __name__ == "__main__":
    main()
