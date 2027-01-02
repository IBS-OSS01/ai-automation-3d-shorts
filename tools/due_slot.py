"""Decide which Short (if any) this run should make. Standard library only, so it runs in seconds.

GitHub often delays or skips scheduled runs, so the workflow runs every hour and this script picks the
next publish slot that is coming up and not made yet. Each slot gets about four chances.

    python tools/due_slot.py            # writes slot=, publish_at=, skip= to $GITHUB_OUTPUT
    python tools/due_slot.py --manual             # manual run: next free slot
    python tools/due_slot.py --manual --slot 2    # manual run: slot 2 (1-based), next time it comes round
"""
import argparse
import datetime as dt
import json
import os
from zoneinfo import ZoneInfo

from post_times import short_times

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EARLIEST = dt.timedelta(hours=5)    # start at most this long before a slot goes public
LATEST = dt.timedelta(minutes=45)   # a run takes ~20 min, so don't start a slot later than this
GAP = dt.timedelta(hours=4)
CATCH_UP = dt.timedelta(hours=3)    # a slot missed by up to this long is still made, and posted at once         # never put two Shorts closer than this (e.g. next to a manual one)


def parse(s):
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)


def day_times(up, day):
    """Publish times (local "HH:MM") for one local date. publish_times_by_day overrides some weekdays
    (Sandeep 2026-12-26: Instagram best times, Fri 6 PM and Sat 1 PM IST) from by_day_since on."""
    by_day = up.get("publish_times_by_day") or {}
    since = up.get("by_day_since", "")
    fixed = up["publish_times"]
    if by_day and (not since or day.isoformat() >= since):
        fixed = by_day.get(day.strftime("%a"), fixed)
    return short_times(up, day, fixed)  # from random_since: an uneven minute in the day's window


def slots(cfg, now):
    """(index, publish time in UTC) for every slot from yesterday to tomorrow."""
    up = cfg["upload"]
    tz = ZoneInfo(up.get("publish_tz", "America/New_York"))
    local = now.astimezone(tz)
    out = []
    for d in (-1, 0, 1):
        day = local.date() + dt.timedelta(days=d)
        for i, t in enumerate(day_times(up, day)):
            hh, mm = (int(x) for x in t.split(":"))
            out.append((i, dt.datetime(day.year, day.month, day.day, hh, mm, tzinfo=tz).astimezone(dt.timezone.utc)))
    since = up.get("schedule_since")  # slots of an older schedule are never "missed" under the new one
    if since:
        out = [x for x in out if x[1] >= parse(since)]
    return sorted(out, key=lambda x: x[1])


def taken(hist):
    """Publish times of Shorts already made (scheduled ones carry publish_at)."""
    out = []
    for v in hist.get("videos", []):
        if v.get("long"):
            continue  # long videos have their own times and never block a Short slot
        if v.get("publish_at") and (v.get("youtube_id") or v.get("qa_failed")):  # QA-skipped slots stay skipped
            try:
                out.append(parse(v["publish_at"]))
            except ValueError:
                pass
    return out


def pick(cfg, hist, now, slot=None, manual=False):
    """Automatic: the slot going public in 45 min to 5 h that isn't made yet (and not within 4 h of another Short).
    Manual: the given slot next time it comes round, or with no slot the next free one, however far ahead."""
    done = taken(hist)
    for i, when in slots(cfg, now):
        if when < now + LATEST:
            # automatic runs catch up a slot GitHub missed (posted straight away); manual runs never go back
            if manual or slot is not None or when < now - CATCH_UP or any(abs(when - t) < GAP for t in done):
                continue
            return i, when
        if slot is not None:
            if i == slot:
                return i, when
            continue
        free = all(abs(when - t) >= GAP for t in done)
        if free and (manual or when <= now + EARLIEST):
            return i, when
    return None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slot", default="", help="1-based slot for a manual run; blank = next one due")
    ap.add_argument("--manual", action="store_true", help="started by hand: always make one")
    a = ap.parse_args()
    cfg = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8"))
    p = os.path.join(ROOT, "history.json")
    hist = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {"videos": []}
    now = dt.datetime.now(dt.timezone.utc)
    slot = int(a.slot) - 1 if a.slot.strip() else None
    i, when = pick(cfg, hist, now, slot, a.manual)
    lines = ["skip=true"] if i is None else [f"slot={i}", f"publish_at={when:%Y-%m-%dT%H:%M:%SZ}", "skip=false"]
    print("nothing due now" if i is None else f"slot {i + 1} goes public at {when:%Y-%m-%d %H:%M} UTC")
    if os.environ.get("GITHUB_OUTPUT"):
        open(os.environ["GITHUB_OUTPUT"], "a").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
