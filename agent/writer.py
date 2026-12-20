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
- No promises of money or guaranteed results, no medical, legal or financial advice, no politics.
- Spoken lines are short: hook max 18 words, each point "say" max 28 words, cta max 10 words.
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
- The cta is one short line that loops back to the hook's idea so the video replays smoothly, and asks to
  follow. Never invent a "part 2" unless it exists.
- The title is what a person would type in YouTube search, or a clear curiosity line that the video answers.
  Put the main keyword (tool name, job or task) in the first 3 words.
- "comment_question" is one short, easy question viewers can answer in a few words in the comments
  (for example "Which task would you automate first?"). No asking for likes or subscribes in it.
- "tags": 8 search phrases people really type, most specific first.
"""


def _prompt(fmt, topic, past):
    avoid = "; ".join(past[-40:]) or "none"
    return f"""You write scripts for a 20 to 35 second YouTube Short on the channel "AI and Automation".
A friendly 3D robot host named Nexo speaks every line.

Format: {fmt}
Topic: {topic}
Do not repeat these earlier titles: {avoid}

{RULES}
{HOOK_RULES}
Return ONLY JSON in this shape:
{{"title": "...", "hook": "...", "points": [{{"tag": "1", "headline": "...", "say": "..."}}],
  "cta": "Follow for daily AI tricks!", "description": "2 sentence YouTube description with the main keyword",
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


def write_script(cfg, past_titles, rng=random, recent=()):
    """recent: history entries; topics used in the last 20 videos and the last format are skipped."""
    used_topics = {v.get("topic") for v in list(recent)[-20:]}
    last_fmt = recent[-1].get("format") if recent else None
    fmt = rng.choice([f for f in cfg["formats"] if f != last_fmt] or cfg["formats"])
    topic = rng.choice([t for t in cfg["topics"] if t not in used_topics] or cfg["topics"])
    prompt = _prompt(fmt, topic, past_titles)
    for fn in (_gemini, _pollinations):
        try:
            sc, src = fn(cfg, prompt)
            if sc["title"].strip().lower() in {t.lower() for t in past_titles}:
                raise ValueError("repeated title")
            sc.update(source=src, format=fmt, topic=topic)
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
            sc.update(source="builtin", format="builtin", topic=os.path.basename(path))
            print(f"  using ready-made script: {sc['title']}")
            return sc
    raise RuntimeError("no script writer worked today and all ready-made scripts are used")
