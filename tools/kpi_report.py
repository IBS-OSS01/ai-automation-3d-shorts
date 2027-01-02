"""Daily Telegram KPI report: one line for each member of the .claude/agents team, with one measured number each.

Sent every evening after the day-end posting status (daily_status.yml). Only numbers that were really read are shown;
a number that can't be read says "no data" and why. This repo's logs are public, so the report itself is never printed
in GitHub Actions, only how many lines had data.

    python tools/kpi_report.py --dry-run   # print only (on your own PC)

A member that stays red for RED_DAYS days in a row is marked for replacement (the rule is in .claude/agents/ceo.md).
"""
import argparse
import datetime as dt
import json
import os
import statistics
import sys
import time
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from agent import facebook, growth, instagram  # noqa: E402
from agent.notify import telegram  # noqa: E402

UTC = dt.timezone.utc
TZ = ZoneInfo("Asia/Kolkata")
CHANNEL = "UCzTD0vWuO8pitnFHdBJNwEw"
STATE = os.path.join(ROOT, "output", "kpi_state.json")  # kept between days by the Actions cache, never committed
RED_DAYS = 7
GOOD, BEHIND, NODATA = "🟢", "🔴", "⚪"
# subscriber milestones: (last day, number)
MILESTONES = [(dt.date(2027, 1, 15), 15), (dt.date(2027, 1, 31), 30), (dt.date(2027, 3, 31), 100)]
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
      "media": "http://search.yahoo.com/mrss/"}


def quiet(what, fn, *args):
    """fn(*args), or None. Prints only the kind of error: Meta and Google error texts can hold tokens."""
    try:
        return fn(*args)
    except Exception as e:
        status = getattr(getattr(e, "response", None), "status_code", "") or getattr(getattr(e, "resp", None), "status", "")
        print(f"  {what}: no data ({e.__class__.__name__} {status})")
        return None


def feed():
    """{youtube id: (views, published)} for the newest 15 videos, from the channel's public feed."""
    for n in range(3):
        r = requests.get("https://www.youtube.com/feeds/videos.xml", params={"channel_id": CHANNEL}, timeout=30)
        if r.ok:
            break
        time.sleep(5)
    r.raise_for_status()
    out = {}
    for e in ET.fromstring(r.content).findall("a:entry", NS):
        stat = e.find(".//media:statistics", NS)
        if stat is not None:
            out[e.findtext("yt:videoId", None, NS)] = (int(stat.get("views", 0)),
                                                      dt.datetime.fromisoformat(e.findtext("a:published", None, NS)))
    return out


def subscribers():
    r = growth._client().channels().list(part="statistics", id=CHANNEL).execute()
    return int(r["items"][0]["statistics"]["subscriberCount"])


def watch_hours(today):
    """Public long-video hours over 365 days. Needs the yt-analytics.readonly permission."""
    from googleapiclient.discovery import build
    ya = build("youtubeAnalytics", "v2", credentials=growth._creds(), cache_discovery=False)
    r = ya.reports().query(ids="channel==MINE", startDate=str(today - dt.timedelta(days=365)), endDate=str(today),
                           metrics="estimatedMinutesWatched", filters="creatorContentType==videoOnDemand").execute()
    return round(sum(row[0] for row in r.get("rows") or []) / 60, 1)


def graph(path, token, **params):
    r = requests.get(f"{facebook.GRAPH}/{path}", params=dict(params, access_token=token), timeout=60)
    r.raise_for_status()
    return r.json()


def followers(obj, token):
    return int(graph(obj, token, fields="followers_count")["followers_count"])


def ig_views(media):
    data = graph(f"{media}/insights", instagram._token(), metric="views")["data"][0]
    return int((data.get("values") or [data.get("total_value")])[0]["value"])


def recent(hist, now, days=8, min_age_h=24, long=False):
    """Uploaded videos of one kind that have been public for min_age_h hours to `days` days."""
    out = []
    for v in hist.get("videos", []):
        if not v.get("youtube_id") or bool(v.get("long")) != long or not v.get("publish_at"):
            continue
        age = now - dt.datetime.strptime(v["publish_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
        if dt.timedelta(hours=min_age_h) <= age <= dt.timedelta(days=days):
            out.append(v)
    return out


def measure(hist, g, now):
    """Everything the report needs; None where it could not be read."""
    today = now.astimezone(TZ).date()
    views = quiet("YouTube views", feed)
    subs = quiet("YouTube subscribers", subscribers)
    hours = quiet("YouTube watch hours", watch_hours, today)
    fb = ig = reel = None
    if facebook.enabled():
        fb = quiet("Facebook followers", lambda: followers(os.environ["FB_PAGE_ID"].strip(), facebook.page_token()))
        uid = quiet("Instagram account", lambda: instagram.ig_user_id(1)[0])
        ig = quiet("Instagram followers", followers, uid, instagram._token()) if uid else None
        posted = [v["instagram_id"] for v in recent(hist, now) if v.get("instagram_id")]
        got = []
        for m in posted:
            n = quiet("Instagram Reel views", ig_views, m)
            if n is None:
                break  # the permission is missing, so the others would fail too
            got.append(n)
        reel = statistics.median(got) if got and len(got) == len(posted) else None
    def seen(long):
        return [views[v["youtube_id"]][0] for v in recent(hist, now, long=long) if v["youtube_id"] in (views or {})]
    shorts = [v for v in recent(hist, now, min_age_h=4)]
    complete = [v for v in shorts if v.get("facebook_id") and v.get("instagram_id")]
    blocked = [v for v in hist.get("videos", []) if v.get("qa_failed")
               and str(v.get("date", "")) >= str(today - dt.timedelta(days=7))]
    return {"subs": subs, "hours": hours, "fb": fb, "ig": ig, "reel": reel, "shorts": seen(False), "longs": seen(True),
            "feed": views is not None, "posted": (len(complete), len(shorts)), "blocked": len(blocked),
            "products": len(g.get("products") or [])}


def rows(m, today):
    """[(role, mark, text)]: what each member is measured on."""
    goal = next((n for d, n in MILESTONES if today <= d), MILESTONES[-1][1])
    by = next((d for d, _ in MILESTONES if today <= d), MILESTONES[-1][0])

    def row(role, value, good, text, why="could not be read today"):
        return (role, NODATA, f"no data: {why}") if value is None else (role, GOOD if good(value) else BEHIND, text(value))

    token = "needs the new YouTube permission"
    med = lambda xs: statistics.median(xs) if xs else None  # noqa: E731
    sources = [m["feed"], m["subs"] is not None, m["hours"] is not None, m["ig"] is not None, m["reel"] is not None]
    done, all_ = m["posted"]
    return [
        row("CEO", m["subs"], lambda n: n >= goal, lambda n: f"{n} subscribers (target {goal} by {by.day} {by:%b})", token),
        row("CTO", done if all_ else None, lambda n: n == all_,
            lambda n: f"{n} of {all_} recent Shorts on all 3 platforms (target all)", "no recent Shorts"),
        row("YouTube researcher", max(m["shorts"], default=None), lambda n: n >= 500,
            lambda n: f"best Short this week {n} views (target 500)"),
        row("Analyst", sum(sources), lambda n: n == len(sources),
            lambda n: f"{n} of {len(sources)} number sources working (target all)"),
        row("Instagram expert", m["reel"], lambda n: n >= 100,
            lambda n: f"{n:g} views on a typical Reel this week (target 100)", "the Meta token can't read Reel views"),
        row("Marketing", med(m["longs"]), lambda n: n >= 50,
            lambda n: f"{n:g} views on a typical long video this week (target 50)", "no long video old enough"),
        row("Content writer", med(m["shorts"]), lambda n: n >= 150,
            lambda n: f"{n:g} views on a typical Short this week (target 150)"),
        row("Sales", m["products"], lambda n: n >= 1, lambda n: f"{n} products on sale (target 1)"),
        row("Finance", m["hours"], lambda n: n >= 100,
            lambda n: f"{n:g} long-video watch hours in a year (first target 100; ads need 8,000 from 1 Feb)", token),
        row("Trust", m["blocked"], lambda n: n == 0, lambda n: f"{n} videos stopped by the quality check this week (target 0)"),
    ]


def message(rs, m, state, today):
    """The Telegram text. Updates the red streaks in state (running it twice on one day changes nothing)."""
    old = {d: s for d, s in state.get("days", {}).items() if d < str(today)}
    prev = old.get(str(today - dt.timedelta(days=1)), {})
    streak = {role: (prev.get("red", {}).get(role, 0) + 1 if mark == BEHIND else 0) for role, mark, _ in rs}
    count = lambda k: sum(1 for _, mark, _ in rs if mark == k)  # noqa: E731
    out = [f"Team KPI report, {today:%a} {today.day} {today:%b}",
           f"{count(GOOD)} on target, {count(BEHIND)} behind, {count(NODATA)} without data", ""]
    for role, mark, text in rs:
        late = f" [behind for {streak[role]} days]" if streak[role] > 1 else ""
        out.append(f"{mark} {role}: {text}{late}")

    def followers_line(name, key):
        if m[key] is None:
            return f"{name}: no data"
        change = f" ({m[key] - prev[key]:+d} since yesterday)" if prev.get(key) is not None else ""
        return f"{name}: {m[key]}{change}"
    out += ["", "Followers", followers_line("YouTube", "subs"), followers_line("Instagram", "ig"),
            followers_line("Facebook", "fb")]
    due = [r for r, n in streak.items() if n >= RED_DAYS]
    if due:
        out += ["", f"To be replaced at the next Monday review ({RED_DAYS} days behind): " + ", ".join(due)]
    days = dict(sorted(old.items())[-7:])
    days[str(today)] = {"red": streak, "subs": m["subs"], "ig": m["ig"], "fb": m["fb"]}
    state["days"] = days
    return "\n".join(out)


def load(path, default):
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else default


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="print the message without sending it")
    a = ap.parse_args()
    now = dt.datetime.now(UTC)
    today = now.astimezone(TZ).date()
    m = measure(load(os.path.join(ROOT, "history.json"), {"videos": []}), growth.load(), now)
    rs = rows(m, today)
    state = load(STATE, {})
    msg = message(rs, m, state, today)
    if a.dry_run:
        print(msg if not os.environ.get("GITHUB_ACTIONS") else "dry run: not printed in public logs")
        return
    for n in range(4):
        if telegram(msg):
            break
        time.sleep(10 * (n + 1))
    else:
        sys.exit("the KPI report was not sent")
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(state, open(STATE, "w", encoding="utf-8"))
    print(f"KPI report sent: {sum(1 for r in rs if r[1] != NODATA)} of {len(rs)} lines had data")


if __name__ == "__main__":
    main()
