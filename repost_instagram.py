"""Post an already-made Short to Instagram (when the daily run's Instagram upload failed).

    python repost_instagram.py VIDEO.mp4 SCRIPT.json YOUTUBE_ID [--not-before 2026-12-22T21:00:00Z]

Skips if history.json already has an Instagram post for that Short (no duplicates), waits until
--not-before (the YouTube release time) and saves the Instagram id/link into history.json.
"""
import argparse
import calendar
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from agent import facebook, growth, instagram  # noqa: E402
from agent.notify import telegram  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("script")
    ap.add_argument("youtube_id")
    ap.add_argument("--not-before", default="")
    a = ap.parse_args()
    hp = os.path.join(ROOT, "history.json")
    hist = json.load(open(hp, encoding="utf-8"))
    entry = next((v for v in hist["videos"] if v.get("youtube_id") == a.youtube_id), None)
    if entry is None:
        sys.exit(f"{a.youtube_id} is not in history.json")
    if entry.get("instagram_id") and (entry.get("facebook_id") or not facebook.enabled()):
        print("already on Instagram:", entry.get("instagram_url"))
        return
    nb = a.not_before or entry.get("publish_at") or ""
    if nb:
        wait = calendar.timegm(time.strptime(nb, "%Y-%m-%dT%H:%M:%SZ")) - time.time()
        if wait > 0:
            print(f"waiting {wait / 60:.0f} min until {nb}")
            time.sleep(wait)
    sc = json.load(open(a.script, encoding="utf-8"))
    title, desc, _ = growth.metadata(sc, growth.load())
    upd, msgs = {}, []
    if not entry.get("facebook_id") and facebook.enabled():  # Facebook Reel too, if it was missed
        g = growth.load()
        fb_id, fb_state = facebook.post_reel(a.video, title, facebook.caption(title, desc, g.get("fb_hashtags")))
        if fb_id:
            upd.update(facebook_id=fb_id, facebook_state=fb_state)
            msgs.append(f"Facebook Reel ({fb_state}): {facebook.reel_url(fb_id)}")
        else:
            msgs.append(f"Facebook Reel failed: {fb_state}")
        print(" ", msgs[-1])
    if not entry.get("instagram_id"):
        ig_id, info = instagram.post_reel(a.video, instagram.caption(facebook.caption(title, desc, [])))
        if ig_id:
            upd.update(instagram_id=ig_id, instagram_url=info, instagram_pending=False)
            msgs.append(f"Instagram Reel: {info}")
        else:
            msgs.append(f"Instagram Reel failed: {info}")
        print(" ", msgs[-1])
    hist = json.load(open(hp, encoding="utf-8"))  # re-read in case another run saved meanwhile
    for v in hist["videos"]:
        if v.get("youtube_id") == a.youtube_id:
            v.update(upd)
    json.dump(hist, open(hp, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    telegram(f"Re-post of {title}:\n" + "\n".join(msgs))
    if not upd:
        sys.exit("nothing was posted")


if __name__ == "__main__":
    main()
