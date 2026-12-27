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
    asset = sc.get("asset") or {}
    if asset.get("text"):  # the copy-paste prompt / steps promised in the video, always here at publish time
        label = {"prompt": "Copy-paste prompt", "workflow": "Steps", "before_after": "Template"}.get(asset.get("kind"),
                                                                                                   "Copy this")
        lines += ["", f"{label}{': ' + asset['title'] if asset.get('title') else ''}", asset["text"].strip()]
    aff = affiliate(sc, g)
    if aff:
        lines += ["", aff]
    if sc.get("points") and not asset.get("text"):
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


def affiliate(sc, g=None):
    """Affiliate line for the featured tool, only when Sandeep has added a real link for it in growth.json
    ("affiliate_links": {"Make": "https://..."}). Never a placeholder. Always says it is an affiliate link."""
    g = g if g is not None else load()
    tool = (sc.get("featured_tool") or "").strip()
    links = {k.lower(): v for k, v in (g.get("affiliate_links") or {}).items() if str(v).startswith("http")}
    if not tool or tool.lower() not in links:
        return None
    return f"Try {tool}: {links[tool.lower()]} (affiliate link: I may earn a small commission at no extra cost to you)"


def first_comment(sc, g=None):
    q = (sc.get("comment_question") or "").strip()
    asset = sc.get("asset") or {}
    if asset.get("text"):
        # the asset itself, so the comment really holds what the video promised (pin it in YouTube Studio)
        out = [f"{asset.get('title') or 'The prompt from the video'}:", asset["text"].strip()]
        aff = affiliate(sc, g)
        if aff:
            out += ["", aff]
        if q:
            out += ["", q]
        return "\n".join(out)[:9000]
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
        if not v.get("youtube_id") or v.get("commented") or not (v.get("comment_question") or v.get("asset")):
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
            if _has_own_comment(yt, v["youtube_id"]):  # another run already posted it
                v["commented"] = True
                continue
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


_ME = {}


def _has_own_comment(yt, video_id):
    if "id" not in _ME:
        _ME["id"] = yt.channels().list(part="id", mine=True).execute()["items"][0]["id"]
    r = yt.commentThreads().list(part="snippet", videoId=video_id, maxResults=50, order="time").execute()
    return any(t["snippet"]["topLevelComment"]["snippet"].get("authorChannelId", {}).get("value") == _ME["id"]
               for t in r.get("items", []))


def _why(e):
    s = str(e)
    if "insufficient" in s.lower() or "403" in s:
        return "token needs the youtube.force-ssl scope: run get_youtube_token.py again and update YT_REFRESH_TOKEN"
    return s[:200]


def watch_link(hist, publish_at, related=None):
    """(youtube_id, label) of the long video a Facebook / Instagram Reel should send people to (Sandeep 2026-12-27:
    "link to long videos, not Shorts", they count toward watch hours). A trailer's own long video if public,
    else the newest long video that is public by publish_at and was uploaded once (no re-upload duplicates).
    (None, "") when there is none."""
    if related:
        return related, "Full video on YouTube"
    seen = {}
    for v in hist.get("videos", []):
        seen[v.get("title")] = seen.get(v.get("title"), 0) + 1
    for v in reversed(hist.get("videos", [])):
        pa = str(v.get("publish_at") or "")
        if (v.get("long") and v.get("youtube_id") and str(v.get("privacy", "")).startswith("public")
                and pa and (not publish_at or pa <= publish_at) and seen.get(v.get("title")) == 1):
            return v["youtube_id"], "Watch next on YouTube"
    return None, ""


def ig_bio_line(has_long, g=None):
    """Caption line for Instagram, only once Sandeep has put the YouTube link in the bio (growth.json
    ig_bio_has_youtube): Instagram caption links can't be tapped."""
    g = g or load()
    if not g.get("ig_bio_has_youtube"):
        return ""
    return "Full video on YouTube: link in bio." if has_long else "More on YouTube: link in bio."

