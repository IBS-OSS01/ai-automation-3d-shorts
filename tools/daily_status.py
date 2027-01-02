"""Day-end Telegram report: is today's Short live on YouTube, Facebook and Instagram, and does Sandeep need to act?

Sent once every evening at about 9:30 PM IST by daily_status.yml (started by keeper.yml). It asks each platform
whether the post is really live instead of trusting history.json alone. On Mon/Wed/Fri it also covers the long
video, which goes to YouTube only.

    python tools/daily_status.py                              # today (IST), send to Telegram
    python tools/daily_status.py --date 2026-12-25 --dry-run  # print only
"""
import argparse
import datetime as dt
import functools
import json
import os
import sys
from zoneinfo import ZoneInfo

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from due_slot import CATCH_UP, GAP, parse, slots  # noqa: E402
from post_times import long_time  # noqa: E402
from watchdog import busy, statuses  # noqa: E402
from agent import facebook, instagram  # noqa: E402
from agent.notify import telegram  # noqa: E402

UTC = dt.timezone.utc
# OK = live, WAIT = still in progress, BAD = needs action, UNSURE = the platform could not be asked
OK, WAIT, BAD, UNSURE = "✅", "⏳", "❌", "❔"
REPOST = "ask Claude to re-post it, or upload it by hand in Meta Business Suite"


def graph(obj, fields, token):
    """(data, None), (None, "gone") when Meta says the post doesn't exist, or (None, error text)."""
    try:
        r = requests.get(f"{facebook.GRAPH}/{obj}", params={"fields": fields, "access_token": token}, timeout=60)
        if r.ok:
            return r.json(), None
        err = r.json().get("error", {})
        if err.get("code") == 100 and err.get("error_subcode") == 33:
            return None, "gone"
        return None, facebook._err(r)
    except Exception as e:  # the exception text can hold the URL with the token, so show only its name
        return None, e.__class__.__name__


def youtube(v, released):
    vid = v["youtube_id"]
    link = f"https://youtu.be/{vid}" if v.get("long") else f"https://youtube.com/shorts/{vid}"
    if not released:
        return WAIT, "goes public at its release time", None
    st = statuses([vid]).get(vid)
    if st == "public":
        return OK, link, None
    if st is None:
        return UNSURE, f"could not check, please look: {link}", None
    return BAD, f"still {st}, not public", f"YouTube: set it to Public in https://studio.youtube.com/video/{vid}/edit"


def facebook_reel(v, released):
    fid = v.get("facebook_id")
    if not fid:
        if not released or busy("repost_instagram.yml"):
            return WAIT, "being posted", None
        return BAD, "not posted", f"Facebook: {REPOST}"
    link = facebook.reel_url(fid)
    if not released:
        return WAIT, "goes public at its release time", None
    if not facebook.enabled():
        return UNSURE, f"could not check, please look: {link}", None
    token = facebook.page_token()
    data, err = graph(fid, "status", token)
    if err == "gone":
        return BAD, "the Reel is no longer on Facebook", f"Facebook: {REPOST}"
    if err:
        return UNSURE, f"could not check ({err}), please look: {link}", None
    status = data.get("status") or {}
    print("  facebook status:", json.dumps(status))
    phase = status.get("publishing_phase") or {}
    if phase.get("publish_status") == "published":
        return OK, link, None
    # Only publish_status counts. A stuck Reel is still listed in published_posts with "published": true, but nobody
    # except the Page's admins can open it (26 and 27 Dec 2026).
    if status.get("video_status") == "error" or phase.get("status") == "error":
        return BAD, "Facebook could not publish the Reel", f"Facebook: {REPOST}"
    if phase.get("publish_status") in ("scheduled", "draft"):
        return BAD, f"still {phase['publish_status']}, not public", f"Facebook: {REPOST}"
    return UNSURE, f"could not confirm it is public, please look: {link}", None


def instagram_reel(v, released):
    mid = v.get("instagram_id")
    if not mid:
        if not released or busy("repost_instagram.yml"):
            return WAIT, "being posted", None
        return BAD, "not posted", f"Instagram: {REPOST}"
    link = v.get("instagram_url") or "https://www.instagram.com/ainautomate.ai/"
    if not instagram.enabled():
        return UNSURE, f"could not check, please look: {link}", None
    data, err = graph(mid, "permalink", instagram._token())
    if err == "gone":
        return BAD, "the Reel is no longer on Instagram", f"Instagram: {REPOST}"
    if err:
        return UNSURE, f"could not check ({err}), please look: {link}", None
    return OK, data.get("permalink") or link, None


def story(name, key, v, released):
    """The same video as a Story on Facebook or Instagram (they disappear after 24 h)."""
    sid, todo = v.get(key), f"{name} Story: open today's Reel in the {name} app and share it to your Story"
    if not sid:
        if not released or busy("repost_instagram.yml"):
            return WAIT, "being shared", None
        return BAD, "not shared", todo
    fb = name == "Facebook"
    data, err = graph(sid, "status" if fb else "permalink", facebook.page_token() if fb else instagram._token())
    if err == "gone":
        return BAD, "no longer there", todo
    if err:
        return UNSURE, f"could not check ({err})", None
    if not fb:
        return OK, "shared", None
    phase = (data.get("status") or {}).get("publishing_phase") or {}
    if phase.get("publish_status") == "published":
        return OK, "shared", None
    if phase.get("status") == "error" or (data.get("status") or {}).get("video_status") == "error":
        return BAD, "Facebook could not publish it", todo
    return UNSURE, "could not confirm it is public, please look", None


def when(v):
    try:
        return parse(v["publish_at"])
    except (KeyError, TypeError, ValueError):
        return None


def on_day(v, day, tz):
    t = when(v)
    return (t.astimezone(tz).date() if t else v.get("date")) in (day, day.isoformat())


def video_block(v, now):
    """(heading, [(mark, platform, text, action)]) for one video."""
    kind = "Long video" if v.get("long") else "Short"
    if v.get("qa_failed"):
        why = "; ".join(v.get("qa_errors", [])[:2]) or "see failed_qa/"
        return f"{kind}: {v.get('title', '')}", [
            (BAD, "Not posted", f"stopped by the quality check: {why}", f"{kind}: ask Claude to fix it and post it")]
    t = when(v)
    released = t is None or now >= t
    checks = [("YouTube", youtube)]
    if not v.get("long"):  # long videos are only posted on YouTube
        checks += [("Facebook", facebook_reel), ("Instagram", instagram_reel)]
        if v.get("stories") and facebook.enabled():  # only videos made since Stories were added
            checks += [(f"{n} Story", functools.partial(story, n, k))
                       for n, k in (("Facebook", "fb_story_id"), ("Instagram", "ig_story_id"))]
    rows = []
    for name, check in checks:
        mark, text, action = check(v, released)
        rows.append((mark, name, text, action))
    return f"{kind}: {v.get('title', '')}", rows


def missing(kind, due, workflow, now, catch_up=dt.timedelta(0)):
    """A video that should exist for this day but isn't in history.json."""
    if now < due:
        row = (WAIT, "Not made yet", "it is due later today", None)
    elif busy(workflow):
        row = (WAIT, "Late", "being made right now", None)
    elif now < due + catch_up:
        row = (WAIT, "Late", "the robot is still trying to make it", None)
    else:
        row = (BAD, "Not posted", "no video was made", f"{kind}: ask Claude to check why it was not made")
    return f"{kind}: missing", [row]


def collect(cfg, hist, long_plan, day, now):
    tz = ZoneInfo(cfg["upload"].get("publish_tz", "Asia/Kolkata"))
    vids = [v for v in hist.get("videos", []) if (v.get("youtube_id") or v.get("qa_failed")) and on_day(v, day, tz)]
    shorts, longs = [v for v in vids if not v.get("long")], [v for v in vids if v.get("long")]
    blocks = [video_block(v, now) for v in shorts]
    noon = dt.datetime(day.year, day.month, day.day, 12, tzinfo=tz)
    for _, t in slots(cfg, noon):
        if t.astimezone(tz).date() == day and not any(when(v) and abs(when(v) - t) < GAP for v in shorts):
            blocks.append(missing("Short", t, "daily.yml", now, CATCH_UP))
    blocks += [video_block(v, now) for v in longs]
    if not longs and day.isoweekday() in (1, 3, 5):  # long videos: Mon, Wed and Fri
        if long_plan.get(day.isoformat(), {}).get("approved", True):
            hh, mm = (int(x) for x in long_time(cfg, day).split(":"))
            blocks.append(missing("Long video", noon.replace(hour=hh, minute=mm), "longform.yml", now))
        else:
            blocks.append(("Long video: on hold", [(WAIT, "Held", "waiting for your approval", None)]))
    return blocks


def message(blocks, day):
    rows = [r for _, rs in blocks for r in rs]
    marks = [r[0] for r in rows]
    live = marks.count(OK)
    if not rows:
        head = "Nothing was planned for today."
    elif BAD in marks:
        head = f"🚨 ACTION NEEDED: {marks.count(BAD)} problem{'s' if marks.count(BAD) > 1 else ''}, {live} posted"
    elif UNSURE in marks:
        head = f"❔ PLEASE CHECK: {live} posted, {marks.count(UNSURE)} could not be confirmed"
    elif WAIT in marks:
        head = f"⏳ NOT FINISHED YET: {live} posted, {marks.count(WAIT)} still in progress"
    else:
        head = f"✅ ALL {live} POSTED. Nothing to do."
    out = [f"Day-end status, {day:%a} {day.day} {day:%b}", head]
    for title, rs in blocks:
        out += ["", title] + [f"{mark} {name}: {text}" for mark, name, text, _ in rs]
    actions = [r[3] for r in rows if r[3]]
    if actions:
        out += ["", "What to do:"] + [f"{i}. {a}" for i, a in enumerate(actions, 1)]
    return "\n".join(out)


def load(name, default):
    p = os.path.join(ROOT, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="", help="day to report, YYYY-MM-DD in the publish time zone; blank = today")
    ap.add_argument("--dry-run", action="store_true", help="print the message without sending it")
    a = ap.parse_args()
    cfg = load("config.json", {})
    now = dt.datetime.now(UTC)
    tz = ZoneInfo(cfg["upload"].get("publish_tz", "Asia/Kolkata"))
    day = dt.date.fromisoformat(a.date) if a.date else now.astimezone(tz).date()
    msg = message(collect(cfg, load("history.json", {"videos": []}), load("long_plan.json", {}), day, now), day)
    print(msg)
    if not a.dry_run and not telegram(msg):
        sys.exit("the Telegram message was not sent")  # a failed run is tried again by the keeper


if __name__ == "__main__":
    main()
