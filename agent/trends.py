"""Today's AI headlines from free public feeds, so scripts can pick a timely angle.

Sources: Google News RSS search and Hacker News (Algolia API). No keys needed. If both fail, returns [] and the
writer simply works from the topic list as before.
"""
import datetime as dt
import html
import re
import xml.etree.ElementTree as ET

import requests

UA = {"User-Agent": "ai-automation-shorts/1.0"}
GNEWS = "https://news.google.com/rss/search"
QUERIES = ["artificial intelligence when:2d", "AI tool launch when:2d", "AI automation jobs when:2d",
           "robotics when:3d"]
SKIP = re.compile(r"\b(stock|shares|earnings|price target|crypto|bitcoin|lawsuit|election|trump|biden|war|killed|"
                  r"dies|death|suicide|porn|nsfw|health|medical|doctor\w*|patient\w*|hospital\w*|cancer|drug|fda|loan|invest\w*|tax|"
                  r"lawyer|court|judge|sued|scam victims)\b", re.I)


def _google_news(q, n=8):
    r = requests.get(GNEWS, params={"q": q, "hl": "en-US", "gl": "US", "ceid": "US:en"}, headers=UA, timeout=20)
    r.raise_for_status()
    out = []
    for it in list(ET.fromstring(r.content).iter("item"))[:n]:
        title = html.unescape(it.findtext("title") or "").strip()
        src = (it.findtext("source") or "").strip()
        if src and title.endswith(" - " + src):
            title = title[: -len(src) - 3]
        if title:
            out.append({"title": title, "source": src or "Google News"})
    return out


def _hacker_news(n=8):
    since = int((dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=2)).timestamp())
    r = requests.get("https://hn.algolia.com/api/v1/search",
                     params={"query": "AI", "tags": "story", "numericFilters": f"created_at_i>{since},points>80",
                             "hitsPerPage": n}, headers=UA, timeout=20)
    r.raise_for_status()
    return [{"title": h["title"], "source": "Hacker News"} for h in r.json().get("hits", []) if h.get("title")]


def headlines(limit=12):
    seen, out = set(), []
    for fn in [lambda q=q: _google_news(q) for q in QUERIES] + [_hacker_news]:
        try:
            for h in fn():
                key = re.sub(r"\W+", " ", h["title"].lower()).strip()[:60]
                if key in seen or SKIP.search(h["title"]):
                    continue
                seen.add(key)
                out.append(h)
        except Exception as e:
            print(f"  trends: a feed failed ({str(e)[:100]})")
    print(f"  trends: {len(out)} headlines")
    return out[:limit]
