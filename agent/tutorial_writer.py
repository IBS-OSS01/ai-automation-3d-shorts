"""Step-by-step tutorial videos: one subject, explained so viewers can copy the steps and start using AI.

Each step says what to do and, where it helps, shows an exact prompt on screen. All prompts also go into the
YouTube description so viewers can copy and paste them.
Kept in its own file so the Shorts writer (agent/writer.py) can change without touching tutorials.
"""
import json
import os
import random
import re
import time

import requests

from agent import writer

TUTORIAL_TOPICS = [
    "Write professional emails in seconds with free AI",
    "Turn messy meeting notes into a clear action list with AI",
    "Plan your whole week with AI in 10 minutes",
    "Write social media posts for a month with AI",
    "Summarise long PDFs and reports with free AI",
    "Make a simple budget spreadsheet with AI help",
    "Write a CV and cover letter with AI, step by step",
    "Reply to customer reviews politely and fast with AI",
    "Create a simple business plan outline with AI",
    "Learn any new skill faster with an AI tutor",
    "Write product descriptions for an online shop with AI",
    "Prepare for a job interview with AI practice questions",
    "Make a presentation outline and speaker notes with AI",
    "Write a clear company FAQ page with AI",
    "Write a newsletter for your customers with AI",
    "Turn a long video or podcast transcript into notes with AI",
    "Plan healthy weekly meals and a shopping list with AI",
    "Write clear instructions and checklists for your team with AI",
    "Brainstorm business or side project ideas with AI",
    "Research a topic quickly and check sources with AI",
    "Write polite follow-ups and reminders with AI",
    "Create a training quiz for staff or students with AI",
    "Translate and adapt messages for other languages with AI",
    "Plan a trip itinerary with AI, step by step",
    "Write a simple website About page with AI",
    "Organise your to-do list and priorities with AI",
    "Write job ads and interview questions with AI",
    "Make sense of a spreadsheet's data with AI",
    "Write a short story or bedtime story with AI",
    "Create a content calendar for a small business with AI",
]
NEW_TOPIC = ("a new, practical everyday task (work or home) that a beginner can finish with a free AI chat "
             "assistant in 10 minutes, clearly different from every earlier title")


def _prompt(topic, past):
    avoid = "; ".join(past[-40:]) or "none"
    return f"""You write the script for a step-by-step YouTube tutorial on the channel "AI and Automation".
A friendly 3D robot host named Nexo speaks every line. Subject: {topic}
The viewer must be able to follow along on their phone or computer and get a real result by the end,
using a free AI chat assistant (ChatGPT, Gemini, Claude or Copilot all work; do not claim one is required).
Do not repeat these earlier titles: {avoid}

{writer.RULES}
Tutorial rules (these replace the length rules above):
- The hook is 2 sentences (max 40 words): what the viewer will have made by the end, and that they can copy every prompt.
- Exactly 6 steps, in the order the viewer does them. Each step has a short title (2 to 4 words) and exactly 4 lines.
- Each line has "say" (1 or 2 sentences, max 30 words) and "headline" (2 to 4 words for the 3D card).
- At least 4 steps include "prompt": the exact text the viewer types into the AI, written in first person,
  max 220 characters, with (round brackets) for the parts they replace (for example (your business)); never square brackets.
  A step without a prompt is a plain action, such as opening the tool or checking the answer.
- In a step with a prompt, the SECOND line says "Pause and copy this prompt" or similar, and another line says
  what good output looks like and how to improve it with a short follow-up.
- Include one honest tip on checking the AI's answer for mistakes and not pasting private data.
- Step 6 is the finish: put it all together and one thing to try tomorrow.
- The outro (max 25 words) points to the description for every prompt and asks what tutorial they want next.
- Title max 60 characters, starts with the task, for example "Write emails with AI: copy these 5 prompts".

Return ONLY JSON:
{{"title": "...", "hook": "...", "steps": [{{"title": "...", "prompt": "... or empty", "lines": [{{"headline": "...", "say": "..."}}]}}],
  "outro": "...", "description": "2 sentence YouTube description", "tags": ["10 search tags"]}}"""


def _ending(outro):
    """Last line plus the channel's standard like/share/comment/subscribe ask (writer.end_cta, from the growth work)."""
    if hasattr(writer, "end_cta"):
        try:
            return writer.end_cta(outro, "long", random), list(writer.END_CARD["long"])
        except Exception as e:  # never lose a video over the ending
            print("  end_cta failed:", e)
    return f"{outro} If this helped, like, share and subscribe so you don't miss the next one.", ["LIKE, SHARE", "AND SUBSCRIBE"]


def to_points(sc):
    """Flatten steps into the hook/points/cta shape the renderer uses. Lines of a step with a prompt carry the
    prompt (from its second line on) so the video can show it on screen while Nexo explains it."""
    pts = []
    for si, st in enumerate(sc["steps"], 1):
        prompt = (st.get("prompt") or "").strip()
        for li, ln in enumerate(st["lines"]):
            pts.append({"tag": str(si) if li == 0 else "", "headline": st["title"] if li == 0 else ln["headline"],
                        "say": ln["say"], "chapter": si if li == 0 else None,
                        "chapter_title": f"Step {si}: {st['title']}", "step": si,
                        "prompt": prompt if (prompt and li >= 1) else "",
                        "hold": 4.0 if (prompt and li == 1) else 0})
    outro, card = _ending(sc["outro"])
    return {"title": sc["title"], "hook": sc["hook"], "points": pts, "cta": outro, "cta_card": card, "description": sc.get("description", ""),
            "tags": sc.get("tags", [])}


def prompts_text(sc):
    """All prompts as plain text for the YouTube description."""
    out = []
    for si, st in enumerate(sc["steps"], 1):
        p = (st.get("prompt") or "").strip()
        out.append(f"Step {si}: {st['title']}" + (f"\nPrompt: {p}" if p else ""))
    return "\n\n".join(out)


def write_tutorial_script(cfg, past_titles, rng=random, recent=()):
    used = {v.get("topic") for v in recent}
    fresh = [t for t in TUTORIAL_TOPICS if t not in used]
    topic = rng.choice(fresh) if fresh else NEW_TOPIC  # never repeat a subject; Gemini finds a new one
    prompt = _prompt(topic, past_titles)
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    last = None
    for attempt in range(4):
        for model in reversed(cfg.get("gemini_models", ["gemini-flash-latest"])):  # lite first: long prompts time out
            try:
                r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                                  headers={"x-goog-api-key": key},
                                  json={"contents": [{"parts": [{"text": prompt}]}],
                                        "generationConfig": {"temperature": 0.7,
                                                             "responseMimeType": "application/json"}},
                                  timeout=240)
                r.raise_for_status()
                text = "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"])
                d = json.loads(re.search(r"\{.*\}", text, re.S).group(0))
                steps = [s for s in d.get("steps", []) if s.get("title") and len(s.get("lines", [])) >= 2]
                if len(steps) < 5 or not d.get("title") or not d.get("hook"):
                    raise ValueError("incomplete tutorial script")
                if sum(1 for s in steps if (s.get("prompt") or "").strip()) < 3:
                    raise ValueError("tutorial needs at least 3 prompts")
                d["steps"] = steps[:6]
                d.setdefault("outro", "Every prompt is in the description. Which tutorial should I make next?")
                d.update(topic=topic, source=f"gemini:{model}")
                print(f"  tutorial script from {model}: {d['title']}")
                return d
            except Exception as e:
                last = e
                print(f"  Gemini {model} failed (tutorial): {e}")
        time.sleep(40 * (attempt + 1))
    raise RuntimeError(f"no tutorial script this time: {last}")
