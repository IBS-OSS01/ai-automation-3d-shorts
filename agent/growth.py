"""Growth helpers: title, description and tags for search, the AI disclosure, a first comment and series playlists.

Settings live in growth.json. Everything after the upload is best effort: if YouTube refuses (for example the
token only has the youtube.upload scope), the video is still published and the run carries on.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load():
    p = os.path.join(ROOT, "growth.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


def series(sc, g=None):
    g = g if g is not None else load()
    fmt = (sc.get("format") or "").lower()
    for s in g.get("series", []):
        if fmt.startswith(s["match"].lower()):
            return s["playlist"]
    return g.get("default_playlist")


def metadata(sc, g=None):
    """Return (title, description, tags) for a Short."""
    g = g if g is not None else load()
    title = sc["title"].strip()
    tags = list(dict.fromkeys([t.strip() for t in sc.get("tags", []) if t.strip()] + g.get("base_tags", [])))
    lines = [sc.get("description", "").strip()]
    if sc.get("points"):
        lines.append("")
        lines.append("In this Short:")
        lines += [f"{p.get('tag') or '-'}. {p['headline']}" for p in sc["points"]]
    if sc.get("comment_question"):
        lines += ["", sc["comment_question"].strip()]
    if g.get("channel_url"):
        lines += ["", f"New AI and automation tips every day: {g['channel_url']}?sub_confirmation=1"]
    if g.get("facebook_url"):
        lines.append(f"Reels on Facebook: {g['facebook_url']}")
    if g.get("disclosure"):
        lines += ["", g["disclosure"]]
    lines += ["", " ".join(g.get("hashtags", ["#AI", "#automation"]) + ["#shorts"])]
    desc = "\n".join(lines).strip()
    # YouTube limits: 100 char title, 5000 char description, 500 chars of tags in total
    out, n = [], 0
    for t in tags:
        if n + len(t) + 2 > 480:
            break
        out.append(t)
        n += len(t) + 2
    return title[:100], desc[:4900], out


def first_comment(sc, g=None):
    q = (sc.get("comment_question") or "").strip()
    if not q:
        return None
    # just the question, no reward for answering (YouTube's fake engagement rules) and worded a bit differently
    # each time so it never looks like copy-paste comment spam
    lead = ["", "Quick question: ", "Over to you: ", "I'm curious: "][sum(map(ord, q)) % 4]
    return lead + q


def _creds():
    from google.oauth2.credentials import Credentials
    return Credentials(token=None, refresh_token=os.environ["YT_REFRESH_TOKEN"],
                       client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
                       token_uri="https://oauth2.googleapis.com/token")  # no scopes: use whatever the token has


def _client():
    from googleapiclient.discovery import build
    return build("youtube", "v3", credentials=_creds(), cache_discovery=False)


def _playlist_id(yt, title):
    page = None
    while True:
        r = yt.playlists().list(part="snippet", mine=True, maxResults=50, pageToken=page).execute()
        for p in r.get("items", []):
            if p["snippet"]["title"].strip().lower() == title.lower():
                return p["id"]
        page = r.get("nextPageToken")
        if not page:
            break
    body = {"snippet": {"title": title, "description": f"{title}: short AI and automation videos from AI and Automation."},
            "status": {"privacyStatus": "public"}}
    return yt.playlists().insert(part="snippet,status", body=body).execute()["id"]


def after_upload(video_id, sc, g=None):
    """Add the new Short to its series playlist (works while it is still private and scheduled)."""
    g = g if g is not None else load()
    pl = series(sc, g) if g.get("add_to_playlist") else None
    if not pl:
        return None
    try:
        yt = _client()
        pid = _playlist_id(yt, pl)
        yt.playlistItems().insert(part="snippet", body={"snippet": {
            "playlistId": pid, "resourceId": {"kind": "youtube#video", "videoId": video_id}}}).execute()
        print(f"  growth: added to playlist {pl}")
        return pl
    except Exception as e:
        print(f"  growth: playlist skipped ({_why(e)})")
        return None


def post_pending_comments(videos, g=None, limit=6):
    """A scheduled Short is private until it goes public, and comments only work on public videos. So each run
    posts the first comment on earlier Shorts that are public by now. Marks entries with "commented"."""
    import datetime as dt
    g = g if g is not None else load()
    if not g.get("post_first_comment"):
        return 0
    now = dt.datetime.now(dt.timezone.utc)
    todo = []
    for v in videos:
        if not v.get("youtube_id") or v.get("commented") or not v.get("comment_question"):
            continue
        at = v.get("publish_at")
        if at and dt.datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc) > now:
            continue
        todo.append(v)
    if not todo:
        return 0
    try:
        yt = _client()
    except Exception as e:
        print(f"  growth: no YouTube client ({e})")
        return 0
    n = 0
    for v in todo[-limit:]:
        try:
            yt.commentThreads().insert(part="snippet", body={"snippet": {
                "videoId": v["youtube_id"],
                "topLevelComment": {"snippet": {"textOriginal": first_comment(v, g)}}}}).execute()
            v["commented"] = True
            n += 1
        except Exception as e:
            why = _why(e)
            print(f"  growth: comment on {v['youtube_id']} skipped ({why})")
            if "scope" in why:
                break
    print(f"  growth: posted {n} first comments")
    return n


def _why(e):
    s = str(e)
    if "insufficient" in s.lower() or "403" in s:
        return "token needs the youtube.force-ssl scope: run get_youtube_token.py again and update YT_REFRESH_TOKEN"
    return s[:200]
