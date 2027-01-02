"""Post an already-made Short to Instagram and Facebook at its release time, or later if an upload failed.

    python repost_instagram.py VIDEO.mp4 SCRIPT.json YOUTUBE_ID [--not-before 2026-12-22T21:00:00Z]

Skips if history.json already has an Instagram post for that Short (no duplicates), waits until
--not-before (the YouTube release time) and saves the Instagram id/link into history.json.
Each Reel is also shared to that platform's Story (growth.json "stories"). --story-test uploads the video for both
Stories without publishing anything, to check the token and the file.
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


def save(hp, yid, upd):
    hist = json.load(open(hp, encoding="utf-8"))  # re-read in case another run saved meanwhile
    for v in hist["videos"]:
        if v.get("youtube_id") == yid:
            v.update(upd)
    json.dump(hist, open(hp, "w", encoding="utf-8"), indent=2, ensure_ascii=False)


def stories_due(entry, new=()):
    """[(name, history field, post function)] of the Stories still to share. A Story goes out with its Reel (the Reel's
    history field is in `new`), or as a retry within 24 h of the release, so an old video never turns up as a Story."""
    if not growth.load().get("stories", True) or not facebook.enabled():
        return []
    try:
        fresh = 0 <= time.time() - calendar.timegm(time.strptime(entry["publish_at"], "%Y-%m-%dT%H:%M:%SZ")) < 86400
    except (KeyError, TypeError, ValueError):
        fresh = False
    return [(name, key, post) for name, key, reel, post in
            (("Facebook", "fb_story_id", "facebook_id", facebook.post_story),
             ("Instagram", "ig_story_id", "instagram_id", instagram.post_story))
            if not entry.get(key) and entry.get(reel) and (reel in new or (fresh and entry.get("stories")))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("script")
    ap.add_argument("youtube_id")
    ap.add_argument("--not-before", default="")
    ap.add_argument("--story-test", action="store_true", help="upload for both Stories, publish nothing")
    a = ap.parse_args()
    if a.story_test:
        results = [("Facebook", facebook.post_story(a.video, publish=False)),
                   ("Instagram", instagram.post_story(a.video, publish=False))]
        for name, (sid, info) in results:
            print(f"{name} Story test: {'OK' if sid else 'FAILED'}, {info}")
        sys.exit(0 if all(sid for _, (sid, _) in results) else 1)
    hp = os.path.join(ROOT, "history.json")
    hist = json.load(open(hp, encoding="utf-8"))
    entry = next((v for v in hist["videos"] if v.get("youtube_id") == a.youtube_id), None)
    if entry is None:
        sys.exit(f"{a.youtube_id} is not in history.json")
    if entry.get("instagram_id") and (entry.get("facebook_id") or not facebook.enabled()) and \
            not (entry.get("fb_comment_pending") and not entry.get("fb_comment_id")) and not stories_due(entry):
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
        g, held = growth.load(), entry.get("facebook_pending") or {}
        fb_id, fb_state = facebook.post_reel(a.video, held.get("title") or title, held.get("caption") or
                                             facebook.caption(title, desc, g.get("fb_hashtags")))
        if fb_id:
            upd.update(facebook_id=fb_id, facebook_state=fb_state, facebook_pending=None)
            msgs.append(f"Facebook Reel ({fb_state}): {facebook.reel_url(fb_id)}")
        else:
            msgs.append(f"Facebook Reel failed: {fb_state}")
        print(" ", msgs[-1])
    fb_id = upd.get("facebook_id") or entry.get("facebook_id")
    link_id, label = entry.get("fb_link"), entry.get("fb_link_label") or "Full video on YouTube"
    if not link_id:
        link_id, label = growth.watch_link(hist, entry.get("publish_at"))
    if fb_id and link_id and entry.get("fb_comment_pending") and not entry.get("fb_comment_id"):
        for attempt in range(3):  # a new Reel can take a minute or two to go live
            cid, why = facebook.comment(fb_id, f"{label}: https://youtu.be/{link_id}")
            if cid:
                upd.update(fb_comment_id=cid, fb_comment_pending=False)
                msgs.append(f"Facebook first comment: {label}")
                break
            time.sleep(90)
        else:
            msgs.append(f"Facebook link comment failed: {why}")
        print(" ", msgs[-1])
    if not entry.get("instagram_id"):
        ig_line = growth.ig_bio_line(bool(link_id))
        ig_text = facebook.caption(title, desc, []) + (f"\n\n{ig_line}" if ig_line else "")
        ig_id, info = instagram.post_reel(a.video, instagram.caption(ig_text))
        if ig_id:
            upd.update(instagram_id=ig_id, instagram_url=info, instagram_pending=False)
            msgs.append(f"Instagram Reel: {info}")
        else:
            msgs.append(f"Instagram Reel failed: {info}")
        print(" ", msgs[-1])
    save(hp, a.youtube_id, upd)  # before the Stories, so nothing there can lose the Reel ids
    for name, key, post in stories_due({**entry, **upd}, upd):
        sid, info = post(a.video)
        upd.update({key: sid} if sid else {})
        msgs.append(f"{name} Story: {info}")
        print(" ", msgs[-1])
    save(hp, a.youtube_id, upd)
    telegram(f"Re-post of {title}:\n" + "\n".join(msgs))
    if not upd:
        sys.exit("nothing was posted")


if __name__ == "__main__":
    main()
