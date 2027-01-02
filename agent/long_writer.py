"""Long-form video packages (10 to 15 minutes), following Sandeep's long-video rules (22 Dec 2026).

write_long_package() returns one dict:
  pillar (A tutorial | B tool comparison | C business ROI workflow), titles (3), thumbnail {words, accent, layout},
  chapters [{title, beats}], trailer (a Shorts script in writer._beats format), asset {kind, title, text},
  featured_tool, next_video_hint, description, tags, comment_question.

Each long beat: {say (10 to 20 s), visual, text (max 6 words)} + the sub-object for its visual:
  nexo     3D cutaway, only for hook / transitions / pattern interrupts / punchlines, max ~12 s
  screen   {app, steps: [{do: click, target} | {do: type|output|error|fix, text}]}   (always an EXAMPLE screen)
  diagram  {nodes: 2-6, caption}
  table    {columns: max 4, rows: max 6}
  callout  {title, body: max 160 chars}
The format was agreed with the 3D video thread, which renders it. samples/long_package_example.json is a full example.

Honesty rules built in: screens are labelled as examples by the renderer, comparisons only use documented
features (no invented test results), the voiceover only mentions an affiliate link when growth.json has a real one,
and the promised prompt sheet is in the description and pinned comment the moment the video is public.
"""
import json
import os
import random
import re
import time

import requests

from agent.writer import RULES, _beats

PILLARS = {
    "A": "Step-by-step tutorial: one task done start to finish in a widely used AI tool (high search demand)",
    "B": "Tool comparison: two or three widely known tools compared on the same everyday task, using only their "
         "documented features and plans. Never invent test results, speeds, scores or prices",
    "C": "Practical business ROI workflow: one workflow that saves a small business real time every week",
}
LONG_VISUALS = {"nexo", "machine", "screen", "diagram", "table", "callout"}  # machine: the 3D scene full screen ("scene": "flow" or "hub")
STEP_KINDS = {"click", "type", "output", "error", "fix"}

LONG_RULES = """Long video rules (these replace the line-length rules above):
- Runtime 10 to 15 minutes: 2,100 to 2,600 spoken words in total (Nexo's voice speaks about 185 words a
  minute), clear brisk teaching pace, zero fluff.
  Never "Hey guys", "welcome back" or the channel name as an intro.
- Nexo is the presenter and guide only. Most of the video is screens, diagrams, tables and callouts.
  Nexo beats are only for the hook, transitions, pattern interrupts and punchlines (max 30 words each).
- Every beat is 10 to 20 seconds of speech (25 to 50 words) and a new visual. Never the same visual twice in a
  row. "text" is the on-screen text, max 6 words.
- Visuals and their extra fields:
  nexo: nothing extra.
  screen: {"app": a widely known tool, "steps": 2 to 5 of {"do": "click", "target": "..."} or
          {"do": "type" | "output" | "error" | "fix", "text": "..."}}. Screens are shown as EXAMPLE screens, so
          never claim they are real recordings, and keep outputs believable and modest.
  diagram: {"nodes": 2 to 6 short names, "caption": "..."}
  table: {"columns": up to 4, "rows": up to 6 rows of short cells}
  callout: {"title": "...", "body": max 160 characters}
- Only state features, menus and plans that the tool's own help pages describe. If you are not sure of an exact
  menu name, describe the action in plain words instead. Say who can use a feature if it is limited.
- Mark the pattern-interrupt nexo beats with "interrupt": true. One every 2 to 3 minutes, a mini hook like
  "Now, here is the mistake most people make when..." (never made-up statistics like "90% of people").
- The video gives away ONE free asset: a copy-paste prompt sheet or checklist (max 1,500 characters, (round brackets) for
  the parts people fill in; never square brackets). Say it is in the description and the pinned comment.
- Never mention affiliate or partner links. Never promise anything the video does not deliver.
"""


def _call(cfg, prompt, temperature=0.8, tries=3):
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise RuntimeError("GEMINI_API_KEY not set")
    last = None
    for attempt in range(tries):
        for model in reversed(cfg.get("gemini_models", ["gemini-flash-latest"])):  # lite first: long prompts time out
            try:
                r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                                  headers={"x-goog-api-key": key},
                                  json={"contents": [{"parts": [{"text": prompt}]}],
                                        "generationConfig": {"temperature": temperature,
                                                             "responseMimeType": "application/json"}},
                                  timeout=240)
                r.raise_for_status()
                text = "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"])
                return json.loads(re.search(r"\{.*\}", text, re.S).group(0))
            except Exception as e:
                last = e
                print(f"  long writer: {model} failed: {str(e)[:160]}")
        time.sleep(30 * (attempt + 1))
    raise RuntimeError(f"Gemini failed: {last}")


def _outline_prompt(topic, pillar, past, headlines):
    news = ""
    if headlines:
        news = "Recent AI headlines, for a timely angle only:\n" + "\n".join(f"- {h['title']}" for h in headlines[:8])
    return f"""You are the executive producer, technical scriptwriter and growth strategist for the YouTube channel
"AI and Automation" (@Nexo_AinAutomation), hosted by Nexo, a friendly 3D robot. Plan a 10 to 15 minute video.
Pillar: {pillar} = {PILLARS[pillar]}
Topic: {topic}
Do not repeat these earlier titles: {"; ".join(past[-40:]) or "none"}
{news}

{RULES}
{LONG_RULES}
Plan 11 to 13 chapters of 60 to 90 seconds each (about 190 to 230 words each). Chapter 1 is the hook:
0-5 s one bold sentence (max 15 words) with the exact outcome or painful mistake, 5-15 s a preview of the finished
result, 15-30 s the 3 steps they will learn plus a reason to stay to the end (the free asset).

Return ONLY JSON:
{{"titles": ["3 options, under 60 characters, high CTR, search-friendly"],
  "thumbnail": {{"words": "2 to 4 bold words", "accent": "cyan or yellow", "layout": "one sentence"}},
  "featured_tool": "main tool", "chapters": [{{"title": "...", "goal": "what this chapter teaches, 1 sentence"}}],
  "asset": {{"kind": "prompt_sheet", "title": "...", "text": "the full free asset"}},
  "description": "3 SEO sentences with the main keywords", "tags": ["10 search phrases"],
  "comment_question": "one easy question"}}"""


def _chapter_prompt(plan, i, done_words):
    ch = plan["chapters"][i]
    outline = "\n".join(f"{n + 1}. {c['title']}: {c.get('goal', '')}" for n, c in enumerate(plan["chapters"]))
    first = ""
    if i == 0:
        first = ("This is chapter 1: beat 1 is nexo with the bold opening line (max 15 words). Beat 2 is a screen "
                 "previewing the finished result. Beat 3 is a diagram of the 3 steps, and it says the free asset is "
                 "at the end and in the description.")
    return f"""Write chapter {i + 1} of this video as beats. Video: {plan['titles'][0]}
Featured tool: {plan.get('featured_tool', '')}
Free asset: {plan['asset']['title']}
Full outline:
{outline}
Words already written: {done_words}. This chapter: about 190 to 230 words, 5 to 7 beats.
Chapter {i + 1}: {ch['title']}: {ch.get('goal', '')}
{first}
{"" if i + 1 >= len(plan["chapters"]) else "Open loop (Sandeep 2026-12-26): the last beat resolves this chapter's question and at once opens the next chapter's problem as a sharp question, e.g. 'That fixes the scan speed. But what happens when the light changes on a glossy box?' Next chapter: " + plan["chapters"][i + 1]["title"] + ". "}Never open a chapter with "Did you know" or "Have you ever wondered".
Do not end the video in this chapter unless it is the last one; the last chapter recaps in one beat (the hand-off
to the next video is added automatically, so don't write one).

{RULES}
{LONG_RULES}
Return ONLY JSON: {{"beats": [{{"say": "...", "visual": "...", "text": "..."}}]}}"""


def _fix_beat(b):
    v = b.get("visual")
    if isinstance(v, dict):  # Gemini sometimes nests the visual's object here, e.g. {"type": "screen", ...}
        v = v.get("type") or v.get("kind")
    v = v if isinstance(v, str) and v in LONG_VISUALS else "callout"
    if v == "screen":
        scr = b.get("screen") if isinstance(b.get("screen"), dict) else {}
        steps = [s for s in (scr.get("steps") or []) if isinstance(s, dict) and isinstance(s.get("do"), str)
                 and s["do"] in STEP_KINDS]
        if not steps:
            v = "callout"
        else:
            b["screen"] = {"app": scr.get("app") or "AI assistant", "steps": steps[:5]}
    for k in ("diagram", "table", "callout"):  # Gemini sometimes sends a string or list here
        if not isinstance(b.get(k), dict):
            b.pop(k, None)
    if v == "diagram" and not (isinstance(b.get("diagram", {}).get("nodes"), list)
                               and 2 <= len(b["diagram"]["nodes"]) <= 6):
        v = "callout"
    if v == "table" and not (isinstance(b.get("table", {}).get("rows"), list) and b["table"]["rows"]):
        v = "callout"
    if v == "callout":
        c = b.get("callout") or {}
        b["callout"] = {"title": c.get("title") or b.get("text") or "", "body": (c.get("body") or b["say"])[:160]}
    b["visual"] = v
    b["text"] = " ".join(str(b.get("text") or "").split()[:6]) or " ".join(b["say"].split()[:4]).upper()
    return b


def validate(pkg, min_words=2050, max_words=2700):  # ~11 to 14.5 min at ~186 words a minute (QA gate: >= 10:00)
    """Check and repair a package in place. Raises ValueError when it can't be used."""
    chs = [c for c in pkg.get("chapters", []) if c.get("title") and c.get("beats")]
    if not 8 <= len(chs) <= 15:
        raise ValueError(f"{len(chs)} chapters")
    if not pkg.get("asset", {}).get("text"):
        raise ValueError("no free asset")
    if len(pkg.get("titles", [])) < 1:
        raise ValueError("no titles")
    last = None
    for c in chs:
        beats = []
        for b in c["beats"]:
            if not b.get("say"):
                continue
            b = _fix_beat(b)
            if b["visual"] == last:  # never the same visual twice in a row
                b["visual"] = "diagram" if last != "diagram" and len(b.get("diagram", {}).get("nodes", [])) >= 2 \
                    else ("callout" if last != "callout" else "nexo")
                b = _fix_beat(b) if b["visual"] != "nexo" else b
            last = b["visual"]
            beats.append(b)
        c["beats"] = beats
    first = chs[0]["beats"][0]
    if len(first["say"].split()) > 16:
        raise ValueError(f"opening line too long: {first['say']}")
    words = sum(len(b["say"].split()) for c in chs for b in c["beats"])
    if not min_words <= words <= max_words:
        raise ValueError(f"{words} spoken words")
    pkg["chapters"] = chs
    pkg["titles"] = [t.strip()[:60] for t in pkg["titles"]][:3]
    pkg["words"] = words
    return pkg


def pick_next_video(recent, growth_cfg, topic=""):
    """An existing video or playlist to hand off to, so the voiceover never points at something that isn't there."""
    from agent.writer import _words
    longs = [v for v in recent if v.get("long") and v.get("youtube_id")
             and str(v.get("privacy", "")).startswith("public")  # never point viewers at a private test
             and str(v.get("title", "")).strip()
             and not str(v["title"]).strip().startswith(("(", "["))]  # nor say a placeholder title aloud
    if longs:
        mine = _words(topic)
        best = max(longs, key=lambda v: len(mine & _words(v.get("title", "") + " " + str(v.get("topic", "")))))
        return {"title": best["title"], "youtube_id": best["youtube_id"], "playlist": None}
    pl = growth_cfg.get("default_playlist", "Quick AI Tips")
    for s in growth_cfg.get("series", []):
        if s["match"].lower().startswith(("how to automate", "stop doing")):
            pl = s["playlist"]
    return {"title": f"{pl} (playlist)", "youtube_id": None, "playlist": pl}


def add_endings(pkg, growth_cfg=None):
    """The fixed hand-off beat, and the affiliate mention only when a real link exists."""
    from agent import growth
    g = growth_cfg if growth_cfg is not None else growth.load()
    hint = pkg.get("next_video_hint") or {"title": "our next video", "playlist": None}
    name = hint.get("playlist") and f"our {hint['playlist']} playlist" or f"\"{hint['title']}\""
    last = pkg["chapters"][-1]["beats"]
    if not last[-1].get("handoff"):
        say = f"Now watch {name} next. It's linked in the description, so you can keep building while it's fresh."
        v = "callout" if last[-1]["visual"] != "callout" else "nexo"
        last.append({"say": say, "visual": v, "text": "WATCH NEXT", "handoff": True,
                     "callout": {"title": "Watch next", "body": f"{hint['title']}: linked in the description."}})
    aff = growth.affiliate(pkg, g)
    if aff and not any(b.get("affiliate") for c in pkg["chapters"] for b in c["beats"]):
        mid = pkg["chapters"][len(pkg["chapters"]) // 2]["beats"]
        tool = pkg.get("featured_tool")
        v = "callout" if mid[-1]["visual"] != "callout" else "nexo"
        mid.append({"say": f"If you want to follow along, the link to {tool} is in the description and the pinned "
                           f"comment. It's an affiliate link, so I may earn a small commission at no extra cost to you.",
                    "visual": v, "text": f"{tool.upper()} LINK BELOW", "affiliate": True,
                    "callout": {"title": tool, "body": "Link in the description (affiliate link)."}})
    return pkg


def description(pkg, chapters_text="", growth_cfg=None):
    """YouTube description: SEO lines, the free asset, chapters, next video, affiliate, disclosure."""
    from agent import growth
    g = growth_cfg if growth_cfg is not None else growth.load()
    lines = [pkg.get("description", "").strip()]
    a = pkg.get("asset") or {}
    if a.get("text"):
        lines += ["", f"FREE: {a.get('title', 'Prompt sheet')} (copy it, replace the parts in brackets)", a["text"].strip()]
    if chapters_text:
        lines += ["", "Chapters:", chapters_text.strip()]
    h = pkg.get("next_video_hint") or {}
    if h.get("youtube_id"):
        lines += ["", f"Watch next: {h['title']}: https://youtu.be/{h['youtube_id']}"]
    elif h.get("playlist"):
        lines += ["", f"Watch next: the {h['playlist']} playlist on {g.get('channel_url', 'our channel')}/playlists"]
    aff = growth.affiliate(pkg, g)
    if aff:
        lines += ["", aff]
    if g.get("channel_url"):
        lines += ["", f"New AI and automation videos every week: {g['channel_url']}?sub_confirmation=1"]
    if g.get("disclosure"):
        lines += ["", g["disclosure"] + " On-screen app screens are illustrated examples, not recordings."]
    lines += ["", " ".join(g.get("hashtags", ["#AI", "#automation"]))]
    return "\n".join(lines)[:4900]


def pinned_comment(pkg, growth_cfg=None):
    from agent import growth
    g = growth_cfg if growth_cfg is not None else growth.load()
    a = pkg.get("asset") or {}
    out = [f"FREE {a.get('title', 'prompt sheet')}:", a.get("text", "").strip()]
    aff = growth.affiliate(pkg, g)
    if aff:
        out += ["", aff]
    if pkg.get("comment_question"):
        out += ["", pkg["comment_question"]]
    return "\n".join(out)[:9000]


SEED_TOPICS = {
    "A": ["Build a custom GPT for your small business, step by step", "Automate Gmail labels and replies with Gemini",
          "Turn meeting recordings into action items with AI", "Make a full presentation from one prompt",
          "Write and schedule a month of social posts with AI", "Build a no-code AI workflow in Zapier"],
    "B": ["ChatGPT vs Gemini vs Claude for writing business emails", "Zapier vs Make vs n8n for your first automation",
          "Free AI meeting note takers compared", "Canva AI vs Adobe Express for quick marketing graphics",
          "Copilot vs Gemini inside your office apps", "AI website builders compared for small businesses"],
    "C": ["An AI customer-support inbox for a small shop", "Automate invoice follow-ups end to end",
          "A weekly sales report that writes itself", "Turn customer reviews into weekly improvement ideas",
          "An AI onboarding checklist for new clients", "Lead capture form to CRM to reply email, automated"],
}


def pick_topic(cfg, pillar, past_titles, headlines, rng=random):
    """Research step: pick a niche, trending topic from today's AI headlines that fits the pillar and can be taught
    from the tool's own documentation. Falls back to an unused seed topic."""
    used = {t.lower() for t in past_titles}
    seeds = [t for t in SEED_TOPICS[pillar] if t.lower() not in used] or SEED_TOPICS[pillar]
    if headlines:
        try:
            d = _call(cfg, f"""Pick the topic for a 10 to 15 minute YouTube video on "AI and Automation" (small business
and everyday users). Pillar: {pillar} = {PILLARS[pillar]}.
It must be NICHE (few good videos exist yet) and TRENDING (a feature or tool from the headlines below), widely
available or clearly labelled with who can use it, documented on the maker's own help pages, and useful at work.
Never health, legal, money advice, politics or company drama. Avoid these earlier titles: {"; ".join(past_titles[-30:])}
Headlines:
{chr(10).join("- " + h["title"] for h in headlines[:15])}
If nothing fits, use one of: {"; ".join(seeds)}
Return ONLY JSON: {{"topic": "specific video topic", "why": "one sentence: why niche and trending"}}""", tries=1)
            if d.get("topic"):
                print(f"  long topic: {d['topic']} ({d.get('why', '')})")
                return d["topic"], d.get("why", "")
        except Exception as e:
            print(f"  topic research failed: {str(e)[:120]}")
    return rng.choice(seeds), "seed topic (no usable headlines today)"


def write_long_package(cfg, past_titles, topic, pillar=None, rng=random, recent=(), headlines=None, growth_cfg=None):
    from agent import growth
    from agent.writer import _prompt
    g = growth_cfg if growth_cfg is not None else growth.load()
    pillar = pillar if pillar in PILLARS else rng.choice(list(PILLARS))
    plan = _call(cfg, _outline_prompt(topic, pillar, past_titles, headlines))
    if not plan.get("chapters") or not (plan.get("asset") or {}).get("text") or not plan.get("titles"):
        raise ValueError("incomplete outline")
    chapters, words = [], 0
    for i in range(len(plan["chapters"][:13])):
        d = _call(cfg, _chapter_prompt(plan, i, words), temperature=0.7)
        beats = [b for b in d.get("beats", []) if isinstance(b, dict) and b.get("say")]
        chapters.append({"title": plan["chapters"][i]["title"], "beats": beats})
        words += sum(len(b["say"].split()) for b in beats)
    pkg = dict(plan, pillar=pillar, topic=topic, chapters=chapters)
    pkg["next_video_hint"] = pick_next_video(recent, g, topic)
    validate(pkg)
    add_endings(pkg, g)
    # the trailer Short: the best moment, in the regular Shorts beats format, pointing back to this video
    tr_prompt = _prompt("Trailer for our new long video: one strong moment from it as a stand-alone Short, ending "
                        "with a beat saying the full video is on our channel",
                        f"{pkg['titles'][0]}. Key idea: {plan['chapters'][2].get('goal', '')}", past_titles)
    for _ in range(3):
        try:
            tr = _call(cfg, tr_prompt, tries=1)
            tr.setdefault("description", pkg.get("description", ""))
            tr.setdefault("tags", pkg.get("tags", []))
            pkg["trailer"] = _beats(tr)
            break
        except Exception as e:
            print(f"  trailer failed: {str(e)[:160]}")
    return pkg
