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


# Sandeep's standing Shorts rules (22 Dec 2026): zero-fluff hook, one copy-paste asset, 28-38 s, a beat every
# 2-4 s with a changing visual, a comment-keyword ending, and the promised asset in the description and comment.
SHORT_RULES = """Short rules (these replace the line-length rules above):
- HOOK (beat 1): max 12 words, ideally 6 to 8 (said in about 2 seconds). Start with a pattern interrupt, a bold true claim, a specific mistake or a direct
  outcome, e.g. "Stop using this weak ChatGPT prompt. It ruins your output." Never open with a generic question
  ("Did you know", "Think you need", "Have you ever"), "Hi", "Hey guys", "In this video", "Today" or the channel name.
- OPEN-LOOP CHAIN (Sandeep 2026-12-26): hook -> question -> answer -> next question, never a clean stopping point.
  0-4 s HOOK + Q1: a bold concrete claim, number or outcome, then at once a sharp why/how question
  (e.g. "This machine checks 167 tablets a second. But how does it see the bottom?").
  4-13 s: answer Q1 in 1 to 2 crisp lines, then open a harder question 2.
  13-24 s: answer Q2 with a visual (demo, compare or diagram-style point), then tease the payoff.
  24-34 s PAYOFF: ONE specific copy-paste rule, prompt or workflow step. Your last beat ties back to the hook.
  At least 2 beats end with a question mark.
- TOPIC BUCKETS: every Short fits one of: Inside the Machine (physical automation: warehouses, robots, vision
  inspection, factories), Boring Business Automations (invoices, inbox and WhatsApp replies, Make.com or n8n bots),
  or Before vs After AI Tests (side-by-side prompt tests, real email or document checks, tool comparisons).
- ONE ASSET: the video delivers exactly one concrete thing people can use right now: an exact copy-paste prompt,
  a specific tool workflow (numbered steps), or a real before vs after. Never vague advice. Whatever the format,
  build it around that asset. Put the full asset in "asset.text" (max 600 characters; a prompt uses (round brackets)
  for the parts people fill in, never square brackets).
- LENGTH: 8 to 11 beats, 85 to 105 spoken words in total (the fixed 3-second ending beat is added after yours).
  Brisk and energetic, no filler words ("basically", "so", "actually", "really").
- BEATS: each beat is 2 to 4 seconds: "say" 6 to 12 words. "visual" is one of closeup, wide, demo, compare,
  overlay, point, and never the same visual twice in a row. Use at least one demo or compare beat.
  "text" is the on-screen text, 3 to 6 words. "sfx" is one of whoosh, pop, click, ding, bass.
  A demo beat adds "demo": {"app": a widely known tool, "typed": what is typed (max 200 chars),
  "reply": a short believable answer (max 160 chars)}. A compare beat adds "compare": {"left_label": "WEAK" or
  "BEFORE", "left": max 90 chars, "right_label": "STRONG" or "AFTER", "right": max 90 chars}.
  A point beat adds "tag" (number as text) and "headline" (2 to 4 words).
- HONEST: the title and hook promise only what the beats and the asset deliver. Demo replies must be realistic,
  never claim exact numbers or results the tool did not show.
- Your last beat loops back to the hook's idea so the video replays smoothly. Do NOT ask for likes, comments
  or subscribes: a fixed ending beat with a comment keyword is added after yours.
- "comment_keyword": one easy word in capitals linked to the asset (PROMPT, TEMPLATE, STEPS, WORKFLOW).
- "comment_question": one short, easy question viewers can answer in a few words.
- "title": under 55 characters, curiosity-driven but accurate, main keyword (tool, task or job) in the first
  3 words, no emojis, no clickbait.
- "featured_tool": the main tool used, or "".
- "description": 2 SEO sentences with the main keyword. "tags": 8 search phrases people really type.
"""

NEWS_FORMAT = ("AI news, explained: take ONE headline from today's list and explain in plain words what it means "
               "for normal people or small businesses, plus one copy-paste prompt or exact steps to try it today. Prefer "
               "a niche, practical feature launch over big-company drama")


# Endings for older non-beats scripts. Long videos: like, share, comment and subscribe (Sandeep 21 Dec).
# Shorts: one comment-keyword ask of about 3 s, nothing else (Sandeep 23 Dec). Beats scripts use ENDINGS below.
END_ASKS = {
    # Sandeep (23 Dec 2026): Shorts end in at most 3 s with ONE comment-keyword ask, never like/share/subscribe
    "short": ["Comment {kw} for more like this."],
    "long": [
        "If this video helped you, please like it, share it with a friend or your team, and drop your answer in the comments. "
        "And if you don't want to miss the next AI update, subscribe and turn on notifications.",
        "If you got value from this, give it a like, share it with someone who would use it, and tell me in the comments. "
        "Subscribe so you never miss the next AI update.",
    ],
}
END_CARD = {"short": ["COMMENT BELOW", "MORE TIPS DAILY"], "long": ["LIKE & SHARE", "COMMENT BELOW"]}  # + SUBSCRIBE button


def end_cta(lead="", kind="short", rng=random, kw="TIPS"):
    """The video's last spoken line: the script's own closing line (if any) plus the standard ask.
    Shorts: only the short keyword ask (about 3 s), never like/share/subscribe."""
    if kind == "short":
        return rng.choice(END_ASKS["short"]).format(kw=re.sub(r"[^A-Z]", "", str(kw).upper())[:12] or "TIPS")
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
    return f"""You are the executive producer, viral scriptwriter and retention editor for the YouTube Shorts
channel "AI and Automation" (@Nexo_AinAutomation). Write a 28 to 38 second Short. A friendly 3D robot host named Nexo
speaks every line.

Format: {fmt}
Topic: {topic}
Do not repeat these earlier titles: {avoid}

{RULES}
{SHORT_RULES}
{extra}

Return ONLY JSON in this shape:
{{"title": "...", "featured_tool": "ChatGPT",
  "asset": {{"kind": "prompt", "title": "short name of the asset", "text": "the full copy-paste prompt"}},
  "beats": [{{"say": "...", "visual": "closeup", "text": "...", "sfx": "whoosh"}},
            {{"say": "...", "visual": "compare", "text": "...", "sfx": "pop",
              "compare": {{"left_label": "WEAK", "left": "...", "right_label": "STRONG", "right": "..."}}}},
            {{"say": "...", "visual": "demo", "text": "...", "sfx": "click",
              "demo": {{"app": "ChatGPT", "typed": "...", "reply": "..."}}}}],
  "comment_keyword": "PROMPT", "comment_question": "...",
  "description": "...", "tags": ["..."]}}"""


VISUALS = {"closeup", "wide", "demo", "compare", "overlay", "point"}
SFX = {"whoosh", "pop", "click", "ding", "bass"}
GENERIC_OPEN = re.compile(r"^\s*(did you know|think you|have you ever|ever wonder|hi\b|hey\b|hello|in this video|"
                          r"today\b|welcome)", re.I)
ENDINGS = {
    "prompt": "Prompt's in the description. Comment {kw} for more.",
    "workflow": "Steps are in the description. Comment {kw} for more.",
    "before_after": "Template's in the description. Comment {kw} for more.",
}


def _beats(d):
    """Check a beat-by-beat script, add the fixed comment-keyword ending, and fill hook/points/cta so the
    older card renderer still works. Raises ValueError when the script breaks the rules."""
    beats = [b for b in d.get("beats", []) if isinstance(b, dict) and b.get("say")]
    if not 6 <= len(beats) <= 12:
        raise ValueError(f"{len(beats)} beats")
    asset = d.get("asset") or {}
    if not (asset.get("text") or "").strip():
        raise ValueError("no copy-paste asset")
    if len(beats[0]["say"].split()) > 13 or GENERIC_OPEN.search(beats[0]["say"]):
        raise ValueError(f"weak hook: {beats[0]['say']}")
    words = sum(len(b["say"].split()) for b in beats)
    if not 65 <= words <= 125:
        raise ValueError(f"{words} spoken words")
    last = None
    for b in beats:
        v = b.get("visual") if b.get("visual") in VISUALS else "wide"
        if v == "demo" and not (b.get("demo") or {}).get("typed"):
            v = "overlay"
        if v == "compare" and not (b.get("compare") or {}).get("right"):
            v = "overlay"
        if v == last:
            v = "closeup" if v != "closeup" else "wide"
        b["visual"], last = v, v
        b["sfx"] = b.get("sfx") if b.get("sfx") in SFX else "whoosh"
        b["text"] = " ".join(str(b.get("text") or b["say"]).split()[:6])
    kw = re.sub(r"[^A-Z]", "", str(d.get("comment_keyword") or "").upper())[:12] or "PROMPT"
    kind = asset.get("kind") if asset.get("kind") in ENDINGS else "prompt"
    end = {"say": ENDINGS[kind].format(kw=kw), "visual": "overlay" if last != "overlay" else "closeup",
           "text": f'COMMENT "{kw}"', "sfx": "ding", "end": True}
    beats.append(end)
    d.update(beats=beats, comment_keyword=kw, asset=dict(asset, kind=kind), hook=beats[0]["say"], cta=end["say"],
             cta_card=[f'COMMENT "{kw}"', "PROMPT BELOW" if kind == "prompt" else "STEPS BELOW"])
    d["points"] = [{"tag": b.get("tag", ""), "headline": b.get("headline") or b["text"], "say": b["say"]}
                   for b in beats[1:-1]]
    return d


def _json(text):
    m = re.search(r"\{.*\}", text.strip(), re.S)
    if not m:
        raise ValueError("no JSON")
    d = json.loads(m.group(0))
    if d.get("beats"):
        if not d.get("title"):
            raise ValueError("no title")
        d["title"] = d["title"].strip()[:60]
        d.setdefault("description", d["title"])
        d.setdefault("tags", [])
        return _beats(d)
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
            sc.update(source=src, format=fmt, topic=topic)
            if not sc.get("beats"):  # old-style script: keep the PR 6 ending
                sc.update(cta=end_cta(sc.get("cta"), "short", rng, sc.get("comment_keyword") or "TIPS"), cta_card=END_CARD["short"])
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
            if sc.get("beats") and not sc["beats"][-1].get("end"):
                sc = _beats(sc)
            sc.update(source="builtin", format="builtin", topic=os.path.basename(path),
                      cta=end_cta(sc.get("cta"), "short", rng, sc.get("comment_keyword") or "TIPS"), cta_card=END_CARD["short"])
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


# ---------------------------------------------------------------- 10 to 15 minute long videos (Sandeep's rules L1-L6)
def write_long_package(cfg, hist, rng=random, topic=None, pillar=None):
    """Full long-video package (see agent/long_writer.py). Pillars rotate A tutorial, B comparison, C ROI workflow;
    the topic is researched from today's AI headlines (niche + trending) unless one is given."""
    from agent import long_writer, trends
    vids = hist.get("videos", []) if isinstance(hist, dict) else list(hist)
    longs = [v for v in vids if v.get("longform")]
    pillar = pillar or "ABC"[len(longs) % 3]
    past = [v["title"] for v in vids if v.get("title")]
    heads = trends.headlines(limit=15)
    why = "given"
    if not topic:  # Sandeep's queued ideas go first, in order, each once
        q = next_queued_long(cfg, vids)
        if q:
            topic, pillar, why = q["topic"], q.get("pillar") or pillar, f"queued: {q.get('asked', 'by Sandeep')}"
    if not topic:
        topic, why = long_writer.pick_topic(cfg, pillar, past, heads, rng)
    import time
    t0 = time.time()
    for attempt in range(2):  # Gemini 503s come in waves: one more full try after a pause, inside prep's 45 min
        try:
            pkg = long_writer.write_long_package(cfg, past, topic, pillar, rng, recent=vids, headlines=heads)
            pkg["topic_why"] = why
            return pkg
        except Exception as e:
            err = e
            print(f"long package attempt {attempt + 1} failed: {str(e)[:200]}")
            if time.time() - t0 > 15 * 60:
                break
            time.sleep(240)
    pkg = banked_long_package(vids)
    if pkg:
        print(f"Gemini is down: using banked package '{pkg['topic']}'")
        return pkg
    raise err


def next_queued_long(cfg, vids):
    """First entry of config.json long_queue that hasn't been made yet (history stores the queue id)."""
    done = {v.get("queue_id") for v in vids if v.get("longform")} | \
           {str(v.get("topic", "")).lower() for v in vids if v.get("longform")}
    for q in cfg.get("long_queue", []):
        if q.get("id") not in done and q.get("topic", "").lower() not in done:
            return q
    return None


def banked_long_package(vids, folder=None):
    """A ready package from samples/long_bank/ whose topic has never been published (never a repeat)."""
    import glob
    from agent import growth, long_writer
    folder = folder or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "samples", "long_bank")
    done = {str(v.get("topic", "")).lower() for v in vids if v.get("longform")}
    done |= {str(v.get("title", "")).lower() for v in vids if v.get("longform")}
    for path in sorted(glob.glob(os.path.join(folder, "*.json"))):
        try:
            pkg = json.load(open(path, encoding="utf-8"))
            if pkg.get("topic", "").lower() in done or (pkg.get("titles") or [""])[0].lower() in done:
                continue
            for c in pkg.get("chapters", []):  # fresh hand-off: the banked one may point at an old video
                c["beats"] = [b for b in c.get("beats", []) if not b.get("handoff")]
            long_writer.validate(pkg)
            pkg["next_video_hint"] = long_writer.pick_next_video(vids, growth.load(), pkg.get("topic", ""))
            long_writer.add_endings(pkg)
            pkg["topic_why"] = f"banked package ({os.path.basename(path)})"
            return pkg
        except Exception as e:
            print(f"  banked package {path} unusable: {str(e)[:160]}")
    return None

