"""Each day's posting times, on an uneven minute that changes from day to day. Standard library only.

Sandeep 2027-01-02: "The posting time also need to be random . Not Carly 6:30  make it 6:42 or 8:17 like that".
Shorts/Reels get a minute inside that weekday's best-time window (the Instagram chart, upload.publish_windows);
long videos get one inside upload.long_window, at least LONG_GAP away from the day's Short. The minute comes from
a hash of the date, so every job (keeper, daily, longform, watchdog, day-end status) works out the same time.
Before upload.random_since the fixed times in config are used unchanged.
"""
import datetime as dt
import hashlib

LONG_GAP = 60  # minutes between a day's long video and its Short


def _mins(hhmm):
    hh, mm = (int(x) for x in hhmm.split(":"))
    return hh * 60 + mm


def _hhmm(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def _draw(day, kind, lo, hi, n=0):
    """A minute in [lo, hi] (minutes after midnight) that is not a multiple of 5, fixed for this date."""
    choices = [m for m in range(lo, hi + 1) if m % 5]
    h = hashlib.sha256(f"{day.isoformat()}|{kind}|{n}".encode()).digest()
    return choices[int.from_bytes(h[:4], "big") % len(choices)]


def _on(up, day):
    since = up.get("random_since")
    return bool(since and up.get("publish_windows") and day.isoformat() >= since)


def short_times(up, day, fixed):
    """Local "HH:MM" Short times for one date; fixed is the old fixed list (used before random_since)."""
    if not _on(up, day):
        return fixed
    lo, hi = up["publish_windows"][day.strftime("%a")]
    return [_hhmm(_draw(day, "short", _mins(lo) + 5, _mins(hi) - 10))]


def long_time(cfg, day):
    """Local "HH:MM" for a long video on this date."""
    up = cfg["upload"]
    fixed = cfg.get("tutorial", {}).get("publish_time") or up.get("long_publish_time", "18:30")
    if not _on(up, day) or not up.get("long_window"):
        return fixed
    lo, hi = (_mins(x) for x in up["long_window"])
    short = [_mins(t) for t in short_times(up, day, [])]
    for n in range(50):
        m = _draw(day, "long", lo, hi, n)
        if all(abs(m - s) >= LONG_GAP for s in short):
            return _hhmm(m)
    return _hhmm(m)
