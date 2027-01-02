"""Post each Short to a Facebook Page as a Reel (Meta Reels Publishing API).

Needs two GitHub Secrets:
    FB_PAGE_ID     the Page's numeric id
    FB_PAGE_TOKEN  a Page access token with pages_manage_posts, pages_read_engagement, pages_show_list
                   (make one with get_facebook_token.py; it does not expire)
If either is missing, Facebook is skipped and nothing else is affected.

Flow: start session -> upload bytes to rupload.facebook.com -> finish (published now, or scheduled
for the same moment the YouTube Short goes public).
Limits from Meta: 3-90 s, 9:16, min 540x960, 24-60 fps, 30 API posts per Page per 24 h.
"""
import os
import subprocess
import sys
import tempfile
import time

import requests

API = "v25.0"
GRAPH = f"https://graph.facebook.com/{API}"
RUPLOAD = f"https://rupload.facebook.com/video-upload/{API}"


def enabled():
    return bool(os.environ.get("FB_PAGE_ID") and os.environ.get("FB_PAGE_TOKEN"))


def _err(r):
    try:
        e = r.json().get("error", {})
        return f"{r.status_code} {e.get('code', '')}: {e.get('message', r.text[:200])}"
    except Exception:
        return f"{r.status_code}: {r.text[:200]}"


STORY_MAX_S = 59  # Facebook and Instagram video Stories: 60 s at most


def _fb_ready(path, max_s=None):
    """Meta asks for 48 kHz stereo AAC; our mixes are 24 kHz mono-ish. Re-mux audio only (video is copied)."""
    out = os.path.join(tempfile.mkdtemp(), "reel.mp4")
    try:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-c:v", "copy",
                        "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "160k",
                        *(["-t", str(max_s)] if max_s else []),
                        "-movflags", "+faststart", out], check=True)
        return out
    except Exception as e:
        print(f"  (could not re-mux audio for Facebook, sending original: {e})")
        return path


def caption(title, description, hashtags=None):
    """Facebook shows one text block; keep the title on top and drop the YouTube-only lines."""
    keep = [ln for ln in description.splitlines()
            if "sub_confirmation" not in ln and "#shorts" not in ln.lower() and "Reels on Facebook" not in ln]
    import re
    tags = " ".join(["#AI", "#automation", "#reels"] if hashtags is None else hashtags)  # [] = no tags (Instagram adds its own)
    keep = re.sub(r"\n{3,}", "\n\n", "\n".join(keep)).splitlines()
    return (f"{title}\n\n" + "\n".join(keep).strip() + f"\n\n{tags}").strip()[:2200]


_PAGE_TOKEN = {}


def page_token():
    """The Page token to post with. FB_PAGE_TOKEN may hold a Page token, or a system user token (never expires,
    survives password changes): then the Page's own token is fetched from it once per run."""
    if "t" in _PAGE_TOKEN:
        return _PAGE_TOKEN["t"]
    page, tok = os.environ["FB_PAGE_ID"].strip(), os.environ["FB_PAGE_TOKEN"].strip()
    try:
        r = requests.get(f"{GRAPH}/{page}", params={"fields": "access_token", "access_token": tok}, timeout=60)
        derived = r.json().get("access_token") if r.ok else None
    except Exception:
        derived = None
    if derived and derived != tok and os.environ.get("GITHUB_ACTIONS"):
        # GitHub only hides the secret itself, and this repo's logs are public. Goes to stderr, because a step that
        # pipes stdout (e.g. into sed) changes the line, and then GitHub prints the token instead of hiding it.
        print(f"::add-mask::{derived}", file=sys.stderr, flush=True)
    _PAGE_TOKEN["t"] = derived or tok
    return _PAGE_TOKEN["t"]


def comment(object_id, message):
    """Comment on the Page's own Reel as the Page (needs pages_manage_engagement on the token).
    Returns (comment_id, None) or (None, reason). Never raises. Only works once the Reel is live."""
    if not enabled():
        return None, "not set up"
    try:
        r = requests.post(f"{GRAPH}/{object_id}/comments", data={"message": message, "access_token": page_token()},
                          timeout=60)
        if not r.ok:
            return None, _err(r)
        return r.json().get("id"), None
    except Exception as e:
        return None, str(e)[:200]


def post_reel(video_path, title, description, draft=False):
    """Upload a Reel and publish it now (Facebook's scheduler left Reels unpublished in Dec 2026).
    draft=True uploads it as an unpublished draft (for tests; find it in Meta Business Suite).
    Returns (video_id, state_text) or (None, reason) on failure. Never raises."""
    if not enabled():
        print("  (Facebook not set up, skipping Reel)")
        return None, "not set up"
    page, token = os.environ["FB_PAGE_ID"].strip(), page_token()
    try:
        r = requests.post(f"{GRAPH}/{page}/video_reels", data={"upload_phase": "start", "access_token": token}, timeout=60)
        if not r.ok:
            raise RuntimeError("start " + _err(r))
        vid = r.json()["video_id"]

        path = _fb_ready(video_path)
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            r = requests.post(f"{RUPLOAD}/{vid}", data=f,
                              headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size),
                                       "Content-Type": "application/octet-stream"}, timeout=600)
        if not r.ok:
            raise RuntimeError("upload " + _err(r))

        data = {"upload_phase": "finish", "video_id": vid, "access_token": token,
                "title": title[:255], "description": description, "is_ai_generated": "true"}
        state = "published"
        if draft:
            data["video_state"], state = "DRAFT", "draft (not public)"
        if "video_state" not in data:
            data["video_state"] = "PUBLISHED"
        r = requests.post(f"{GRAPH}/{page}/video_reels", data=data, timeout=120)
        if not r.ok:
            raise RuntimeError("finish " + _err(r))
        print(f"  Facebook Reel {vid}: {state}")
        return vid, state
    except Exception as e:
        print(f"  Facebook Reel failed: {e}")
        return None, f"failed: {e}"


def post_story(video_path, publish=True):
    """Share the video to the Page's Story (visible for 24 h). Returns (video_id, text) or (None, reason). Never raises.
    publish=False only uploads the file and never finishes, so nothing becomes visible (used to test the token)."""
    if not enabled():
        return None, "not set up"
    page, token = os.environ["FB_PAGE_ID"].strip(), page_token()
    try:
        r = requests.post(f"{GRAPH}/{page}/video_stories", data={"upload_phase": "start", "access_token": token}, timeout=60)
        if not r.ok:
            raise RuntimeError("start " + _err(r))
        vid = r.json()["video_id"]
        path = _fb_ready(video_path, STORY_MAX_S)
        with open(path, "rb") as f:
            r = requests.post(f"{RUPLOAD}/{vid}", data=f,
                              headers={"Authorization": f"OAuth {token}", "offset": "0",
                                       "file_size": str(os.path.getsize(path)),
                                       "Content-Type": "application/octet-stream"}, timeout=600)
        if not r.ok:
            raise RuntimeError("upload " + _err(r))
        if not publish:
            return vid, "uploaded, not published"
        r = requests.post(f"{GRAPH}/{page}/video_stories", timeout=120,
                          data={"upload_phase": "finish", "video_id": vid, "access_token": token, "is_ai_generated": "true"})
        if not r.ok:
            raise RuntimeError("finish " + _err(r))
        return vid, "shared"
    except RuntimeError as e:
        return None, f"failed: {e}"
    except Exception as e:  # a network error's text can hold the URL with the token
        return None, f"failed: {e.__class__.__name__}"


def check():
    """Confirm the token works for the Page. Returns (ok, text)."""
    if not enabled():
        return False, "FB_PAGE_ID / FB_PAGE_TOKEN secrets are missing"
    page, token = os.environ["FB_PAGE_ID"].strip(), page_token()
    r = requests.get(f"{GRAPH}/{page}", params={"fields": "id,name,username,link,about,description,category,website,cover{source},picture{url,width}",
                                               "access_token": token}, timeout=60)
    if not r.ok:
        return False, "token check failed: " + _err(r)
    j = r.json()
    lines = [f"Page '{j.get('name')}' (id {j.get('id')}) {j.get('link', '')}".strip(),
             f"username: {j.get('username', '-')}",
             f"category: {j.get('category', '-')}",
             f"bio: {j.get('about', '-')}",
             f"description: {(j.get('description') or '-')[:150]}",
             f"website: {j.get('website', '-')}",
             f"cover: {(j.get('cover') or {}).get('source', 'none')}",
             f"picture: {(j.get('picture') or {}).get('data', {}).get('url', 'none')}"]
    return True, "\n".join(lines)


NEEDED_SCOPES = {"pages_manage_posts", "pages_read_engagement", "instagram_basic", "instagram_content_publish"}


def token_status(warn_days=14):
    """Health of FB_PAGE_TOKEN without ever printing it. Returns (level, text), level 'ok', 'warn' or 'fail'.

    Checks with Meta's debug_token: still valid, never-expiring (expires_at 0), Page type, scopes, and
    the separate 90-day "data access" clock (data_access_expires_at). Meta lists pages_manage_posts as a
    permission that doesn't lapse, but reading data (e.g. instagram_basic for the Instagram account lookup)
    can stop when data access expires, so we warn before that date too.
    Uses FB_APP_ID + FB_APP_SECRET for the check when set, otherwise the Page token itself.
    """
    if not enabled():
        return "ok", "Facebook not set up"
    token = os.environ["FB_PAGE_TOKEN"].strip()
    app_id, app_secret = os.environ.get("FB_APP_ID", "").strip(), os.environ.get("FB_APP_SECRET", "").strip()
    checker = f"{app_id}|{app_secret}" if app_id and app_secret else token
    try:
        r = requests.get(f"{GRAPH}/debug_token", params={"input_token": token, "access_token": checker}, timeout=60)
    except Exception as e:
        return "warn", f"Facebook token check could not run: {e.__class__.__name__}"
    if not r.ok:
        return "fail", "Facebook token no longer works: " + _err(r)
    d = r.json().get("data", {})
    if not d.get("is_valid"):
        why = (d.get("error") or {}).get("message", "invalid")
        return "fail", f"Facebook token no longer works: {why}"
    now, day = time.time(), 86400
    problems, level = [], "ok"
    exp = int(d.get("expires_at") or 0)
    if exp:
        left = (exp - now) / day
        when = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(exp))
        problems.append(f"token is short-lived and expires {when} ({left:.1f} days). "
                        "Make a non-expiring one with get_facebook_token.py")
        level = "fail" if left < 3 else "warn"
    dax = int(d.get("data_access_expires_at") or 0)
    if dax and (dax - now) / day < warn_days:
        when = time.strftime("%Y-%m-%d", time.gmtime(dax))
        problems.append(f"Meta's 90-day data access ends {when}: re-run get_facebook_token.py before then "
                        "(Instagram lookups can stop; setting the IG_USER_ID secret avoids that lookup)")
        level = "fail" if (dax - now) / day < 2 else max(level, "warn", key=["ok", "warn", "fail"].index)
    if d.get("type") == "SYSTEM_USER":
        if page_token() == token:
            problems.append("system user token can't get the Page's token: assign the Page to the system user")
            level = max(level, "warn", key=["ok", "warn", "fail"].index)
    elif d.get("type") and d["type"] != "PAGE":
        problems.append(f"token type is {d['type']}, not PAGE")
        level = max(level, "warn", key=["ok", "warn", "fail"].index)
    missing = NEEDED_SCOPES - set(d.get("scopes") or [])
    if d.get("scopes") is not None and missing:
        problems.append("missing permissions: " + ", ".join(sorted(missing)))
        level = max(level, "warn", key=["ok", "warn", "fail"].index)
    if not problems:
        dtxt = time.strftime("%Y-%m-%d", time.gmtime(dax)) if dax else "n/a"
        return "ok", f"Facebook token OK (never expires; data access until {dtxt})"
    return level, "Facebook token " + ("PROBLEM" if level == "fail" else "warning") + ": " + "; ".join(problems)


def reel_url(vid):
    return f"https://www.facebook.com/reel/{vid}"
