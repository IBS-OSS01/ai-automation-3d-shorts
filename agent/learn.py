"""Learn from our own numbers: refresh YouTube stats for past Shorts, score them, and write insights.json.

insights.json is read by the script writer on the next run:
  - format_weights: formats that do better get picked more often (some exploring is kept)
  - good_hooks / weak_hooks: real hooks from our best and worst Shorts, so the writer copies what works
  - good_topics: topics of the best Shorts, to make related follow-ups

Everything is best effort. With no YouTube access the old insights.json stays as it is.
"""
import datetime as dt
import json
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "insights.json")
MIN_AGE_H = 20  # a Short needs about a day of testing before its numbers mean much


def load():
    return json.load(open(PATH, encoding="utf-8")) if os.path.exists(PATH) else {}


def _when(v):
    at = v.get("publish_at")
    if at:
        return dt.datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    return dt.datetime.fromisoformat(v["date"]).replace(tzinfo=dt.timezone.utc) if v.get("date") else None


def refresh_stats(videos, yt=None):
    """Fill v["stats"] = {views, likes, comments, avg_view_pct?} for every uploaded Short. Returns how many."""
    ids = [v["youtube_id"] for v in videos if v.get("youtube_id")]
    if not ids:
        return 0
    if yt is None:
        from agent.growth import _client
        yt = _client()
    by_id = {}
    for i in range(0, len(ids), 50):
        r = yt.videos().list(part="statistics", id=",".join(ids[i:i + 50])).execute()
        for it in r.get("items", []):
            s = it.get("statistics", {})
            by_id[it["id"]] = dict(views=int(s.get("viewCount", 0)), likes=int(s.get("likeCount", 0)),
                                   comments=int(s.get("commentCount", 0)))
    _add_retention(by_id)
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    for v in videos:
        if v.get("youtube_id") in by_id:
            v["stats"] = dict(by_id[v["youtube_id"]], at=now)
    return len(by_id)


def _add_retention(by_id):
    """Average % viewed per video from the YouTube Analytics API. Needs the yt-analytics.readonly scope;
    skipped quietly without it."""
    try:
        from googleapiclient.discovery import build
        from agent.growth import _creds
        ya = build("youtubeAnalytics", "v2", credentials=_creds(), cache_discovery=False)
        end = dt.date.today().isoformat()
        start = (dt.date.today() - dt.timedelta(days=90)).isoformat()
        r = ya.reports().query(ids="channel==MINE", startDate=start, endDate=end, dimensions="video",
                               metrics="views,averageViewPercentage", sort="-views", maxResults=200).execute()
        for vid, _views, pct in r.get("rows", []):
            if vid in by_id:
                by_id[vid]["avg_view_pct"] = round(float(pct), 1)
    except Exception as e:
        print(f"  learn: no retention data ({str(e)[:120]})")


def score(v):
    """One number per Short: reach (log views) boosted by likes and comments per view and by retention."""
    s = v.get("stats")
    if not s:
        return None
    when = _when(v)
    if when and (dt.datetime.now(dt.timezone.utc) - when).total_seconds() < MIN_AGE_H * 3600:
        return None
    views = s.get("views", 0)
    eng = (s.get("likes", 0) + 3 * s.get("comments", 0)) / max(views, 30)
    sc = math.log10(1 + views) * (1 + 8 * eng)
    if s.get("avg_view_pct"):
        sc *= min(2.0, s["avg_view_pct"] / 70.0)
    return round(sc, 3)


def build(videos, formats):
    scored = [(score(v), v) for v in videos]
    scored = [(s, v) for s, v in scored if s is not None]
    out = {"updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "scored": len(scored)}
    if not scored:
        return out
    mean = sum(s for s, _ in scored) / len(scored)
    weights = {}
    for f in formats:
        mine = [s for s, v in scored if v.get("format") == f]
        prior = 2  # behave like 2 average videos until a format has its own track record
        weights[f] = round((sum(mine) + prior * mean) / (len(mine) + prior) / max(mean, 1e-6), 3)
    out["format_weights"] = weights
    scored.sort(key=lambda x: x[0], reverse=True)
    with_hook = [(s, v) for s, v in scored if v.get("hook")]
    n = max(1, len(with_hook) // 4)
    out["good_hooks"] = [v["hook"] for _, v in with_hook[:min(5, n)]]
    out["weak_hooks"] = [v["hook"] for _, v in with_hook[-min(3, n):]] if len(with_hook) >= 8 else []
    out["good_topics"] = list(dict.fromkeys(v.get("topic") for _, v in scored[:5] if v.get("topic")))
    out["top"] = [dict(title=v["title"], score=s, **{k: v["stats"].get(k) for k in ("views", "likes", "comments",
                                                                                  "avg_view_pct")})
                  for s, v in scored[:3]]
    return out


def update(hist, cfg):
    """Refresh stats, rebuild insights.json, return a short text summary (or None)."""
    try:
        n = refresh_stats(hist["videos"])
    except Exception as e:
        print(f"  learn: stats skipped ({str(e)[:160]})")
        return None
    from agent.writer import NEWS_FORMAT
    ins = build(hist["videos"], cfg.get("formats", []) + [NEWS_FORMAT])
    json.dump(ins, open(PATH, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print(f"  learn: stats for {n} Shorts, {ins['scored']} old enough to score")
    if not ins.get("top"):
        return None
    lines = ["What's working (last scored Shorts):"]
    lines += [f"- {t['title']}: {t['views']} views, {t['likes']} likes, {t['comments']} comments"
              + (f", {t['avg_view_pct']}% viewed" if t.get("avg_view_pct") else "") for t in ins["top"]]
    best = sorted(ins.get("format_weights", {}).items(), key=lambda x: -x[1])[:2]
    if best:
        lines.append("Picking more of: " + "; ".join(f.split(":")[0] for f, _ in best))
    return "\n".join(lines)
