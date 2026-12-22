"""Write today's Short script with Gemini (free key), falling back to Pollinations text."""
import json
import os
import random
import re

import requests

RULES = """Rules:
- Audience: busy adults and small business owners, no tech background. Plain, punchy English.
- Accuracy first: only state things that are well known and true today. No made up numbers, dates,
  prices, product launches or quotes. Name real tools only when they are widely known (for example
  ChatGPT, Gemini, Claude, Copilot, Zapier, Make, Canva, Notion) and only for what they really do.
- No promises of money or guaranteed results, no politics. Nexo is an AI host, so never talk about medical,
  health, legal, tax, investing or other money advice at all (YouTube does not allow AI personas on these).
- Nothing shocking, scary or upsetting made up to get views. No fake urgency.
- Spoken lines are short: hook max 18 words, each point "say" max 28 words, cta max 12 words.
- "headline" is 2 to 4 words for the 3D card. "tag" is the point number as text ("1", "2", "3"),
  or "" when the format is not a list.
- The title is max 45 characters, catchy, no clickbait lies, no emojis.
"""

# Growth rules: what makes a Short get watched to the end, shared and searched. Never at the cost of accuracy.
HOOK_RULES = """Hook and retention rules:
- The hook is the first thing heard. It must make the viewer stay in under 2 seconds: a surprising true
  fact, a clear promise of what they get, a "stop doing X" line, or a direct question about their life.
  Never start with "Hi", "Hey guys", "In this video", "Today we" or the channel name.
- The hook must be honest: the points must fully deliver what the hook and title promise.
- Every point gives one concrete, usable thing (a tool, a step, a phrase to type). No filler or vague advice.
- Order the points so the most surprising or useful one comes last, so people watch to the end.
- The cta is one short line that loops back to the hook's idea so the video replays smoothly. Do not ask for
  likes, shares or subscribes in it (a fixed ending with that ask is added after it). Never invent a "part 2".
- The title is what a person would type in YouTube search, or a clear curiosity line that the video answers.
  Put the main keyword (tool name, job or task) in the first 3 words.
- "comment_question" is one short, easy question viewers can answer in a few words in the comments
  (for example "Which task would you automate first?"). No asking for likes or subscribes in it.
- "tags": 8 search phrases people really type, most specific first.
"""


NEWS_FORMAT = ("AI news, explained: take ONE headline from today's list and explain in plain words what it means "
               "for normal people or small businesses, plus one thing they can do about it")


# The ending every video gets, Shorts and long videos alike (Sandeep's ask: like, share, comment, and subscribe
# if they liked it and don't want to miss the next update). Other video types should call end_cta() too.
END_ASKS = {
    "short": [
        "If this helped, hit like, share it with a friend, and comment below. Subscribe so you never miss the next AI update!",
        "Like this if it helped, share it with someone who needs it, and tell me in the comments. Subscribe so you don't miss the next one!",
        "Found it useful? Like, share and comment. And subscribe so the next AI update comes straight to you!",
    ],
    "long": [
        "If this video helped you, please like it, share it with a friend or your team, and drop your answer in the comments. "
        "And if you don't want to miss the next AI update, subscribe and turn on notifications.",
        "If you got value from this, give it a like, share it with someone who would use it, and tell me in the comments. "
        "Subscribe so you never miss the next AI update.",
    ],
}
END_CARD = {"short": ["LIKE & SHARE", "COMMENT BELOW"], "long": ["LIKE & SHARE", "COMMENT BELOW"]}  # + SUBSCRIBE button


def end_cta(lead="", kind="short", rng=random):
    """The video's last spoken line: the script's own closing line (if any) plus the standard ask."""
    lead = re.sub(r"\s*(please\s+)?(follow|subscribe|like|share)\b.*$", "", (lead or "").strip(), flags=re.I).strip()
    if lead and lead[-1] not in ".!?":
        lead += "."
    return (lead + " " if lead else "") + rng.choice(END_ASKS[kind])


def _learned(insights, headlines, fmt):
    """Extra prompt text from our own results and today's headlines."""
    out = []
    if insights.get("good_hooks"):
        out.append("Hooks that kept viewers watching on this channel (copy the style, never the words):\n"
                   + "\n".join(f"- {h}" for h in insights["good_hooks"]))
    if insights.get("weak_hooks"):
        out.append("Hooks that made viewers swipe away (avoid this style):\n"
                   + "\n".join(f"- {h}" for h in insights["weak_hooks"]))
    if headlines and fmt == NEWS_FORMAT:
        out.append("Today's AI headlines:\n" + "\n".join(f"- {h['title']} ({h['source']})" for h in headlines)
                   + "\nNews rules: pick the headline most useful to a normal person. Only state what the headline "
                     "itself says, credited like \"reports say\" or \"according to <source>\". Never add numbers, "
                     "dates, prices, quotes or details that are not in the headline. Then give practical, general "
                     "context that is true regardless of the details. Skip anything about money advice, health, "
                     "crime or politics.")
    elif headlines:
        out.append("For a timely angle only (optional, never state these as facts): people are talking about\n"
                   + "\n".join(f"- {h['title']}" for h in headlines[:6]))
    return "\n\n".join(out)


def _prompt(fmt, topic, past, extra=""):
    avoid = "; ".join(past[-40:]) or "none"
    return f"""You write scripts for a 20 to 35 second YouTube Short on the channel "AI and Automation".
A friendly 3D robot host named Nexo speaks every line.

Format: {fmt}
Topic: {topic}
Do not repeat these earlier titles: {avoid}

{RULES}
{HOOK_RULES}
{extra}

Return ONLY JSON in this shape:
{{"title": "...", "hook": "...", "points": [{{"tag": "1", "headline": "...", "say": "..."}}],
  "cta": "one line that loops back to the hook", "description": "2 sentence YouTube description with the main keyword",
  "comment_question": "...", "tags": ["8 short search tags"]}}
Use exactly 3 points."""


def _json(text):
    m = re.search(r"\{.*\}", text.strip(), re.S)
    if not m:
        raise ValueError("no JSON")
    d = json.loads(m.group(0))
    pts = [p for p in d.get("points", []) if p.get("say") and p.get("headline")]
    if len(pts) < 2 or not d.get("title") or not d.get("hook"):
        raise ValueError("incomplete script")
    d["points"] = pts[:4]
    d.setdefault("cta", "Follow for a new AI trick every day!")
    d.setdefault("description", d["title"])
    d.setdefault("tags", [])
    return d


def _gemini(cfg, prompt):
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise RuntimeError("GEMINI_API_KEY not set")
    import time
    last = None
    for attempt in range(3):  # Gemini is often busy (503/429) for a minute or two
        for model in cfg.get("gemini_models", ["gemini-flash-latest"]):
            try:
                r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                                  headers={"x-goog-api-key": key},
                                  json={"contents": [{"parts": [{"text": prompt}]}],
                                        "generationConfig": {"temperature": 0.9,
                                                             "responseMimeType": "application/json"}},
                                  timeout=150)
                r.raise_for_status()
                parts = r.json()["candidates"][0]["content"]["parts"]
                return _json("".join(p.get("text", "") for p in parts)), f"gemini:{model}"
            except Exception as e:
                last = e
                print(f"  Gemini {model} failed: {e}")
        time.sleep(30 * (attempt + 1))
    raise RuntimeError(f"Gemini failed: {last}")


def _pollinations(cfg, prompt):
    r = requests.post("https://text.pollinations.ai/openai",
                      json={"model": "openai", "messages": [{"role": "user", "content": prompt}]}, timeout=180)
    r.raise_for_status()
    return _json(r.json()["choices"][0]["message"]["content"]), "pollinations"


def _words(text):
    return {w for w in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(w) > 3}


def _too_similar(sc, recent, n=40, limit=0.5):
    """Title of a recent Short whose title + hook share too many words with this draft, else None."""
    mine = _words(sc.get("title", "") + " " + sc.get("hook", ""))
    for v in list(recent)[-n:]:
        other = _words(v.get("title", "") + " " + v.get("hook", ""))
        if mine and other and len(mine & other) / len(mine | other) > limit:
            return v.get("title")
    return None


def _weighted(rng, items, weights):
    total = sum(weights)
    x = rng.random() * total
    for it, w in zip(items, weights):
        x -= w
        if x <= 0:
            return it
    return items[-1]


def write_script(cfg, past_titles, rng=random, recent=(), insights=None, headlines=None):
    """recent: history entries; topics used in the last 20 videos and the last format are skipped.
    insights: learn.py results (formats that do well are picked more, best hooks are shown as examples).
    headlines: today's AI headlines from trends.py (sometimes a news Short, otherwise only a timely angle)."""
    insights = insights or {}
    used_topics = {v.get("topic") for v in list(recent)[-20:]}
    last_fmt = recent[-1].get("format") if recent else None
    g = cfg.get("learning", {})
    news_w = min(2.0, insights.get("format_weights", {}).get(NEWS_FORMAT, 1.0))
    if headlines and last_fmt != NEWS_FORMAT and rng.random() < g.get("news_share", 0.25) * news_w:
        fmt, topic = NEWS_FORMAT, "today's AI news"
    else:
        fmts = [f for f in cfg["formats"] if f != last_fmt] or cfg["formats"]
        fw = insights.get("format_weights", {})
        explore = g.get("explore", 0.3)  # keep trying every format so a slow start doesn't kill one for good
        if fw and rng.random() >= explore:
            fmt = _weighted(rng, fmts, [max(0.2, fw.get(f, 1.0)) ** 2 for f in fmts])
        else:
            fmt = rng.choice(fmts)
        fresh = [t for t in cfg["topics"] if t not in used_topics] or cfg["topics"]
        topic = rng.choice(fresh)
        good = [t for t in insights.get("good_topics", []) if t and t != "today's AI news"]
        if good and rng.random() < g.get("follow_up_share", 0.2):
            topic = f"a new, different angle on a topic that did well for us: {rng.choice(good)}"
    print(f"  format: {fmt.split(':')[0]} | topic: {topic}")
    prompt = _prompt(fmt, topic, past_titles, _learned(insights, headlines, fmt))
    ask = prompt
    for fn in (_gemini, _gemini, _pollinations):
        try:
            sc, src = fn(cfg, ask)
            if sc["title"].strip().lower() in {t.lower() for t in past_titles}:
                raise ValueError("repeated title")
            twin = _too_similar(sc, recent)
            if twin:  # YouTube's spam policy: no high volumes of similar content with minimal changes
                ask = (prompt + f"\n\nYour draft \"{sc['title']}\" was too close to our earlier Short \"{twin}\". "
                       "Write a clearly different angle, hook and points.")
                raise ValueError(f"too similar to: {twin}")
            sc.update(source=src, format=fmt, topic=topic, cta=end_cta(sc.get("cta"), "short", rng),
                      cta_card=END_CARD["short"])
            print(f"  script from {src}: {sc['title']}")
            return sc
        except Exception as e:
            print(f"  writer failed: {e}")
    # last resort: a ready-made script that has not been used yet, so the day is never skipped
    import glob
    used = {t.lower() for t in past_titles}
    for path in sorted(glob.glob(os.path.join(os.path.dirname(__file__), "..", "samples", "*.json"))):
        sc = json.load(open(path, encoding="utf-8"))
        if sc["title"].lower() not in used:
            sc.update(source="builtin", format="builtin", topic=os.path.basename(path),
                      cta=end_cta(sc.get("cta"), "short", rng), cta_card=END_CARD["short"])
            print(f"  using ready-made script: {sc['title']}")
            return sc
    raise RuntimeError("no script writer worked today and all ready-made scripts are used")


# ---------------------------------------------------------------- weekly long video (about 5 minutes)
LONG_TOPICS = [
    "10 free AI tools that save small businesses hours every week",
    "How to automate your whole inbox with AI, step by step",
    "AI agents explained: what they can and cannot do yet",
    "Which jobs AI will change most, and how to stay ahead",
    "Beginner's guide to no code automation with Zapier and Make",
    "How to write prompts that get great answers every time",
    "Using AI safely at work: privacy, accuracy and company rules",
    "How robots and AI are changing warehouses and factories",
    "Build a simple AI customer support helper for your business",
    "AI for content creators: scripts, thumbnails and editing",
    "How large language models actually work, explained simply",
    "Spotting AI fakes: images, voices and videos",
]


def _long_prompt(topic, past):
    avoid = "; ".join(past[-40:]) or "none"
    return f"""You write the script for a 5 minute YouTube video on the channel "AI and Automation".
A friendly 3D robot host named Nexo speaks every line. Topic: {topic}
Do not repeat these earlier titles: {avoid}

{RULES}
Long video rules (these replace the length rules above):
- The hook is 2 or 3 sentences (max 45 words) that promise a clear payoff and make people stay.
- Exactly 5 chapters. Each chapter has a short title (2 to 4 words) and 5 lines.
- Each line has "say" (1 or 2 sentences, max 32 words) and "headline" (2 to 4 words for the 3D card).
- Chapter 5 is a quick recap plus one action the viewer can take today.
- The outro (max 20 words) asks one easy question for the comments. Do not ask for likes, shares or subscribes
  (a fixed ending with that ask is added after it).
- Title max 60 characters.

Return ONLY JSON:
{{"title": "...", "hook": "...", "chapters": [{{"title": "...", "lines": [{{"headline": "...", "say": "..."}}]}}],
  "outro": "...", "description": "3 sentence YouTube description", "tags": ["10 search tags"]}}"""


def to_points(long_sc):
    """Flatten chapters into the hook/points/cta shape the renderer uses. The first card of each
    chapter shows the chapter number and title."""
    pts = []
    for ci, ch in enumerate(long_sc["chapters"], 1):
        for li, ln in enumerate(ch["lines"]):
            pts.append({"tag": str(ci) if li == 0 else "", "headline": ch["title"] if li == 0 else ln["headline"],
                        "say": ln["say"], "chapter": ci if li == 0 else None, "chapter_title": ch["title"]})
    return {"title": long_sc["title"], "hook": long_sc["hook"], "points": pts, "cta": long_sc["outro"],
            "cta_card": END_CARD["long"], "description": long_sc.get("description", ""),
            "tags": long_sc.get("tags", [])}


def write_long_script(cfg, past_titles, rng=random, recent=()):
    used = {v.get("topic") for v in recent}
    topic = rng.choice([t for t in LONG_TOPICS if t not in used] or LONG_TOPICS)
    prompt = _long_prompt(topic, past_titles)
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    import time
    last = None
    for attempt in range(4):
        for model in reversed(cfg.get("gemini_models", ["gemini-flash-latest"])):  # lite first: long prompts time out
            try:
                r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                                  headers={"x-goog-api-key": key},
                                  json={"contents": [{"parts": [{"text": prompt}]}],
                                        "generationConfig": {"temperature": 0.8,
                                                             "responseMimeType": "application/json"}},
                                  timeout=240)
                r.raise_for_status()
                text = "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"])
                d = json.loads(re.search(r"\{.*\}", text, re.S).group(0))
                chs = [c for c in d.get("chapters", []) if c.get("title") and len(c.get("lines", [])) >= 3]
                if len(chs) < 4 or not d.get("title") or not d.get("hook"):
                    raise ValueError("incomplete long script")
                d["chapters"] = chs[:5]
                d["outro"] = end_cta(d.get("outro") or "What would you automate first?", "long", rng)
                d.update(topic=topic, source=f"gemini:{model}")
                print(f"  long script from {model}: {d['title']}")
                return d
            except Exception as e:
                last = e
                print(f"  Gemini {model} failed (long): {e}")
        time.sleep(40 * (attempt + 1))
    raise RuntimeError(f"no long script this week: {last}")
