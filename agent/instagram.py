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
import time

import requests

from agent.facebook import GRAPH, _err, _fb_ready, enabled


def _token():
    return os.environ["FB_PAGE_TOKEN"].strip()


def ig_user_id():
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


def post_reel(video_path, text):
    """Upload and publish a Reel. Returns (media_id, permalink_or_reason). Never raises."""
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
        path = _fb_ready(video_path)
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
        print(f"  Instagram Reel failed: {e}")
        return None, f"failed: {e}"
