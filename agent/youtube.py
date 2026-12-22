"""Step 5: upload the finished video to YouTube (AI and Automation channel)."""
import datetime as dt
import os

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def _creds():
    missing = [k for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN") if not os.environ.get(k)]
    if missing:
        raise RuntimeError("Missing secrets: " + ", ".join(missing))
    return Credentials(
        token=None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        token_uri="https://oauth2.googleapis.com/token",
        scopes=SCOPES,
    )


def upload(video_path, title, description, tags, cfg, lang, slot=0, publish_at=None):
    up = cfg["upload"]
    privacy = os.environ.get("YT_PRIVACY") or up["privacy"]
    if privacy != "scheduled":
        publish_at = None
    if privacy == "scheduled" and publish_at:  # exact time chosen by tools/due_slot.py
        when = dt.datetime.strptime(publish_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
        if when < dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=2):
            publish_at, privacy = None, "public"  # slot time already passed: post now
        else:
            privacy = "private"
    elif privacy == "scheduled":  # upload private now, YouTube makes it public at the slot's local time
        from zoneinfo import ZoneInfo
        tz = ZoneInfo(up.get("publish_tz", "America/New_York"))
        times = up.get("publish_times", ["08:00"])
        hh, mm = (int(x) for x in times[slot % len(times)].split(":"))
        now = dt.datetime.now(tz)
        when = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if when < now + dt.timedelta(minutes=20):
            when += dt.timedelta(days=1)
        publish_at = when.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        privacy = "private"
    yt = build("youtube", "v3", credentials=_creds(), cache_discovery=False)
    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:4900],
            "tags": tags[:15],
            "categoryId": up["category_id"],
            "defaultLanguage": lang,
            "defaultAudioLanguage": lang,
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": up["made_for_kids"],
            "containsSyntheticMedia": up["contains_synthetic_media"],
        },
    }
    if publish_at:
        body["status"]["publishAt"] = publish_at
        print(f"  will go public at {publish_at} (UTC)")
    media = MediaFileUpload(video_path, mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        status, resp = req.next_chunk()
        if status:
            print(f"  uploaded {int(status.progress() * 100)}%")
    vid = resp["id"]
    shown = f"public at {publish_at} UTC" if publish_at else privacy
    print(f"  done: https://youtube.com/shorts/{vid} ({shown})")
    return vid, shown


def set_thumbnail(video_id, path):
    """Custom thumbnail (needs a phone-verified channel). Never fails the run."""
    try:
        yt = build("youtube", "v3", credentials=_creds(), cache_discovery=False)
        yt.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(path, mimetype="image/png")).execute()
        print("  thumbnail set")
        return True
    except Exception as e:
        print("  thumbnail not set:", str(e)[:200])
        return False
