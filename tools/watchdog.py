"""Hourly check: is every scheduled video made, uploaded and live on time? Silent unless a video was missed.

Run every hour by watchdog.yml (started by keeper.yml). For each Short slot in the last 24 hours and the next
one coming up (and the long video on its days), it says whether the video is live, scheduled, being made, or
missing. Missed Short slots are caught up automatically by tools/due_slot.py (up to 3 hours late), and the
duplicate guard there makes sure nothing is posted twice.
"""
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from due_slot import GAP, parse, slots  # noqa: E402
from post_times import long_time  # noqa: E402
from agent.notify import telegram  # noqa: E402

UTC = dt.timezone.utc
IST = ZoneInfo("Asia/Kolkata")


def fmt(t):
    et = t.astimezone(ZoneInfo("America/New_York"))
    return f"{t.astimezone(IST):%a %-I:%M %p} IST ({et:%-I:%M %p} ET)"


def left(d):
    m = int(d.total_seconds() // 60)
    return f"{m // 60}h {m % 60:02d}m" if m >= 60 else f"{m}m"


def statuses(ids):
    """privacyStatus per video id, or {} if the token can't read it."""
    if not ids:
        return {}
    try:
        from agent.growth import _client
        r = _client().videos().list(part="status", id=",".join(ids[:50])).execute()
        return {it["id"]: it["status"].get("privacyStatus") for it in r.get("items", [])}
    except Exception as e:  # the upload-only token can't read status: ask YouTube's public oEmbed instead
        print("status check via API failed, using public check:", str(e)[:120])
        out = {}
        for i in ids:
            try:
                r = requests.get("https://www.youtube.com/oembed", params={"url": f"https://youtu.be/{i}",
                                 "format": "json"}, timeout=15)
                out[i] = "public" if r.status_code == 200 else ("private" if r.status_code in (401, 403) else None)
            except Exception:
                pass
        return out


def busy(workflow):
    repo, tok = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GH_TOKEN")
    if not repo or not tok:
        return False
    try:
        r = requests.get(f"https://api.github.com/repos/{repo}/actions/workflows/{workflow}/runs?per_page=10",
                         headers={"Authorization": f"Bearer {tok}"}, timeout=20).json()
        return any(x["status"] in ("in_progress", "queued", "waiting") for x in r.get("workflow_runs", []))
    except Exception:
        return False


def main():
    cfg = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8"))
    hist = json.load(open(os.path.join(ROOT, "history.json"), encoding="utf-8"))
    now = dt.datetime.now(UTC)
    made = []
    for v in hist.get("videos", []):
        if (v.get("youtube_id") or v.get("qa_failed")) and v.get("publish_at") and not v.get("long"):
            try:
                made.append((parse(v["publish_at"]), v))
            except ValueError:
                pass
    live = statuses([v["youtube_id"] for t, v in made if v.get("youtube_id") and now - dt.timedelta(days=1) <= t <= now + dt.timedelta(hours=12)])
    lines, problems, alerts = [], 0, 0
    window = [(i, t) for i, t in slots(cfg, now) if now - dt.timedelta(hours=24) <= t <= now + dt.timedelta(hours=9)]
    next_done = False
    for i, t in window:
        match = [v for pt, v in made if abs(pt - t) < GAP]
        v = match[0] if match else None
        if t <= now:
            if not v:
                late = now - t
                if late < dt.timedelta(hours=3):
                    lines.append(f"⚠️ {fmt(t)}: missed, catching up now")
                else:
                    lines.append(f"❌ {fmt(t)}: missed")
                    alerts += 1
                problems += 1
            elif v.get("qa_failed"):
                lines.append(f"⛔ {fmt(t)}: skipped by the QA gate: {'; '.join(v.get('qa_errors', [])[:2])}")
                problems += 1
                alerts += 1
            else:
                st = live.get(v["youtube_id"])
                mark = "✅ live" if st == "public" else (f"⚠️ still {st}" if st else "✅ uploaded")
                if st and st != "public":
                    problems += 1
                lines.append(f"{mark} {fmt(t)}: {v.get('title', '')}")
        elif not next_done:
            next_done = True
            if v:
                state = "uploaded, goes live automatically"
            elif busy("daily.yml"):
                state = "being made right now"
            elif t - now <= dt.timedelta(hours=5):
                state = "starts within 15 minutes"
            else:
                state = f"starts at {fmt(t - dt.timedelta(hours=5))}"
            lines.append(f"⏱ Next Short in {left(t - now)} ({fmt(t)}): {state}")
    # long video days (Mon/Wed/Fri 6:30 PM IST) and Sunday weekly
    et = now.astimezone(ZoneInfo(cfg["upload"].get("publish_tz", "America/New_York")))  # local publish time zone
    if et.isoweekday() in (1, 3, 5):
        today = et.date().isoformat()
        lv = [v for v in hist.get("videos", []) if v.get("long") and v.get("date") == today and v.get("youtube_id")]
        hh, mm = (int(x) for x in long_time(cfg, et.date()).split(":"))
        pub = et.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if lv:
            st = statuses([lv[-1]["youtube_id"]]).get(lv[-1]["youtube_id"]) or lv[-1].get("privacy", "")
            lines.append(f"🎬 Long video today: {lv[-1].get('title', '')} ({lv[-1]['youtube_id']}: {st})")
        elif busy("longform.yml") or busy("weekly.yml") or busy("tutorial.yml"):
            lines.append("🎬 Long video today: being made right now")
        elif not (json.load(open("long_plan.json")) if os.path.exists("long_plan.json") else {}).get(
                now.date().isoformat(), {"approved": True}).get("approved", False):
            lines.append("⏸ Long video today: held until Sandeep approves it (long_plan.json)")
        elif et > pub:
            lines.append("❌ Long video today: not made yet")
            problems += 1
            alerts += 1
        else:
            lines.append(f"🎬 Long video today at {fmt(pub.astimezone(UTC))}: starts by 2:00 PM IST")
    head = "Hourly video check: all on track" if not problems else f"Hourly video check: {problems} need attention"
    msg = head + "\n" + "\n".join(lines)
    print(msg)
    # Sandeep wants Telegram only for posted videos: stay silent unless a video was really missed
    if alerts:
        telegram(msg)


if __name__ == "__main__":
    main()
