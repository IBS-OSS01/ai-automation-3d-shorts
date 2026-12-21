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
import calendar
import os
import subprocess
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


def _fb_ready(path):
    """Meta asks for 48 kHz stereo AAC; our mixes are 24 kHz mono-ish. Re-mux audio only (video is copied)."""
    out = os.path.join(tempfile.mkdtemp(), "reel.mp4")
    try:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-c:v", "copy",
                        "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "160k",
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
    tags = " ".join(hashtags or ["#AI", "#automation", "#reels"])
    keep = re.sub(r"\n{3,}", "\n\n", "\n".join(keep)).splitlines()
    return (f"{title}\n\n" + "\n".join(keep).strip() + f"\n\n{tags}").strip()[:2200]


def post_reel(video_path, title, description, publish_at=None, draft=False):
    """Upload a Reel. publish_at: UTC 'YYYY-MM-DDTHH:MM:SSZ' to schedule, else publish now.
    draft=True uploads it as an unpublished draft (for tests; find it in Meta Business Suite).
    Returns (video_id, state_text) or (None, reason) on failure. Never raises."""
    if not enabled():
        print("  (Facebook not set up, skipping Reel)")
        return None, "not set up"
    page, token = os.environ["FB_PAGE_ID"].strip(), os.environ["FB_PAGE_TOKEN"].strip()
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
        if publish_at:
            ts = calendar.timegm(time.strptime(publish_at, "%Y-%m-%dT%H:%M:%SZ"))
            if ts > time.time() + 15 * 60:  # Meta needs some lead time; otherwise just publish now
                data.update(video_state="SCHEDULED", scheduled_publish_time=str(ts))
                state = f"scheduled for {publish_at} UTC"
        if draft:
            data["video_state"], state = "DRAFT", "draft (not public)"
        if "video_state" not in data:
            data["video_state"] = "PUBLISHED"
        r = requests.post(f"{GRAPH}/{page}/video_reels", data=data, timeout=120)
        if not r.ok and data["video_state"] == "SCHEDULED":
            print(f"  scheduling refused ({_err(r)}), publishing now instead")
            data.pop("scheduled_publish_time")
            data["video_state"], state = "PUBLISHED", "published (scheduling refused)"
            r = requests.post(f"{GRAPH}/{page}/video_reels", data=data, timeout=120)
        if not r.ok:
            raise RuntimeError("finish " + _err(r))
        print(f"  Facebook Reel {vid}: {state}")
        return vid, state
    except Exception as e:
        print(f"  Facebook Reel failed: {e}")
        return None, f"failed: {e}"


def check():
    """Confirm the token works for the Page. Returns (ok, text)."""
    if not enabled():
        return False, "FB_PAGE_ID / FB_PAGE_TOKEN secrets are missing"
    page, token = os.environ["FB_PAGE_ID"].strip(), os.environ["FB_PAGE_TOKEN"].strip()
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


def reel_url(vid):
    return f"https://www.facebook.com/reel/{vid}"
