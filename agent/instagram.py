"""Post each Short to the Instagram account linked to the Facebook Page, as a Reel.

Uses the same FB_PAGE_ID / FB_PAGE_TOKEN secrets as agent/facebook.py. The token needs
instagram_basic and instagram_content_publish on top of the Page permissions (re-run
get_facebook_token.py with those ticked). Optional secret IG_USER_ID skips the lookup.
Skipped quietly if Facebook isn't set up or no Instagram account is linked.

Flow (Instagram API with Facebook Login, resumable upload): create REELS container ->
upload bytes to rupload.facebook.com/ig-api-upload -> wait for FINISHED -> media_publish.
Instagram's API has no scheduling, so the Reel goes live when the run finishes.
Limit: 100 API posts per account per 24 h.
"""
import os
import subprocess
import tempfile
import time

import requests

from agent.facebook import GRAPH, _err, _fb_ready, enabled


def _token():
    return os.environ["FB_PAGE_TOKEN"].strip()


def ig_user_id(tries=3, wait=10):
    """(account id, username) or (None, why). Meta sometimes leaves a linked account out of its answer for a moment
    (seen on 27 Dec 2026), which would skip that day's Reel, so a failed lookup is tried again."""
    for n in range(tries):
        uid, info = _lookup()
        if uid:
            break
        if n + 1 < tries:
            time.sleep(wait)
    return uid, info


def _lookup():
    if os.environ.get("IG_USER_ID"):
        return os.environ["IG_USER_ID"].strip(), None
    page = os.environ["FB_PAGE_ID"].strip()
    r = requests.get(f"{GRAPH}/{page}", params={"fields": "instagram_business_account{id,username}",
                                                "access_token": _token()}, timeout=60)
    if not r.ok:
        return None, "lookup failed: " + _err(r)
    acct = r.json().get("instagram_business_account")
    if not acct:
        return None, "no Instagram professional account linked to the Page"
    return acct["id"], acct.get("username")


def check():
    if not enabled():
        return False, "Facebook secrets missing"
    uid, name = ig_user_id()
    if not uid:
        return False, name
    r = requests.get(f"{GRAPH}/{uid}/content_publishing_limit", params={"fields": "quota_usage,config",
                                                                        "access_token": _token()}, timeout=60)
    if not r.ok:
        return False, f"account @{name} found, but publishing check failed: " + _err(r)
    return True, f"Instagram @{name} (id {uid}) ready to publish"


def caption(text, hashtags=None):
    tags = " ".join(hashtags or ["#AI", "#AItools", "#automation", "#reels"])
    return (text.strip() + "\n\n" + tags)[:2200]


def _reencode(path):
    """Full re-encode to Instagram's safest format (H.264 high, yuv420p, 30 fps CFR, AAC 48 kHz stereo)."""
    out = os.path.join(tempfile.mkdtemp(), "ig.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-c:v", "libx264", "-profile:v", "high",
                    "-pix_fmt", "yuv420p", "-r", "30", "-g", "60", "-b:v", "6M", "-maxrate", "8M", "-bufsize", "16M",
                    "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "128k", "-movflags", "+faststart", out], check=True)
    return out


def post_reel(video_path, text, attempts=2):
    """Upload and publish a Reel. Returns (media_id, permalink_or_reason). Never raises.
    If Instagram rejects the upload or processing (e.g. ProcessingFailedError), the next attempt uses a
    new container and a fully re-encoded file."""
    why = "not set up"
    for n in range(attempts):
        mid, why = _post_once(video_path if n == 0 else None, text, video_path)
        if mid:
            return mid, why
        if "lookup failed" in why or "not set up" in why or "no Instagram" in why or "publish " in why:
            break  # not a file problem; a retry won't help (and publish errors could duplicate)
        print(f"  Instagram attempt {n + 1} failed, retrying with a re-encoded file")
    return None, why


def _post_once(ready_path, text, original):
    if not enabled():
        return None, "not set up"
    try:
        uid, name = ig_user_id()
        if not uid:
            raise RuntimeError(name)
        token = _token()
        r = requests.post(f"{GRAPH}/{uid}/media", data={"media_type": "REELS", "upload_type": "resumable",
                                                         "caption": text, "share_to_feed": "true",
                                                         "access_token": token}, timeout=60)
        if not r.ok:
            raise RuntimeError("container " + _err(r))
        cid = r.json()["id"]
        path = ready_path and _fb_ready(ready_path) or _reencode(original)
        with open(path, "rb") as f:
            r = requests.post(f"https://rupload.facebook.com/ig-api-upload/{cid}", data=f,
                              headers={"Authorization": f"OAuth {token}", "offset": "0",
                                       "file_size": str(os.path.getsize(path))}, timeout=600)
        if not r.ok:
            raise RuntimeError("upload " + _err(r))
        status = ""
        for _ in range(40):  # up to ~10 min of processing
            time.sleep(15)
            r = requests.get(f"{GRAPH}/{cid}", params={"fields": "status_code,status", "access_token": token}, timeout=60)
            status = r.json().get("status_code", "") if r.ok else ""
            if status in ("FINISHED", "ERROR", "EXPIRED"):
                break
        if status != "FINISHED":
            raise RuntimeError(f"processing ended as {status or 'unknown'}: {r.text[:200]}")
        r = requests.post(f"{GRAPH}/{uid}/media_publish", data={"creation_id": cid, "access_token": token}, timeout=120)
        if not r.ok:
            raise RuntimeError("publish " + _err(r))
        mid = r.json()["id"]
        link = requests.get(f"{GRAPH}/{mid}", params={"fields": "permalink", "access_token": token},
                            timeout=60).json().get("permalink", f"https://www.instagram.com/{name or ''}")
        print(f"  Instagram Reel published: {link}")
        return mid, link
    except Exception as e:
        print(f"  Instagram Reel attempt failed: {e}")
        return None, f"failed: {e}"
