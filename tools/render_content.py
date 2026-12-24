"""Build the readable 30-day packages from content/src/day_XX.json.

Each source file holds the day's vertical video (writer._beats Shorts format, the same file the pipeline renders),
an optional long video (long_writer package format, without the hand-off beat: add_endings builds it on the day),
and the Instagram / Facebook text. This script checks both against the pipeline's own validators and writes:
  content/day_XX.md            everything Sandeep reads, copies and pastes
  content/day_XX_scenes.json   timed scene specs (estimated at Nexo's 185 words a minute)
  content/day_XX_short.json    the validated Short script (pipeline input)
  content/day_XX_long.json     the validated long package (pipeline input, long days only)

    python tools/render_content.py           # all days
    python tools/render_content.py 1 2 3     # some days
"""
import copy
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from agent import growth, long_writer, writer  # noqa: E402

OUT = os.path.join(ROOT, "content")
WPM = 185
BG, WHITE, YELLOW, CYAN = "#0B0F19", "#FFFFFF", "#FFD60A", "#00E5FF"
OVERLAY = {"closeup": "nexo_closeup", "wide": "nexo_wide", "demo": "screen_mockup", "compare": "side_by_side",
           "overlay": "text_overlay", "point": "numbered_point"}


def secs(text, pause=0.25):
    return len(text.split()) / WPM * 60 + pause


def ts(t):
    t = int(round(t))
    return f"{t // 60}:{t % 60:02d}"


def short_scenes(sc):
    t, out = 0.0, []
    for i, b in enumerate(sc["beats"]):
        d = secs(b["say"])
        z0, z1 = (1.0, 1.12) if i % 2 == 0 else (1.12, 1.0)
        out.append({"beat": i + 1, "start_sec": round(t, 1), "end_sec": round(t + d, 1), "camera_zoom": [z0, z1],
                    "overlay_type": "comment_keyword_card" if b.get("end") else OVERLAY.get(b["visual"], "text_overlay"),
                    "on_screen_text": b["text"], "bg_hex": BG,
                    "text_hex": YELLOW if i == 0 or b.get("end") or b["visual"] == "point" else WHITE,
                    "sfx_file": f"sfx/{b['sfx']}.wav"})
        t += d
    return out, t


def long_scenes(pkg):
    t, out, rows = 0.0, [], []
    for c in pkg["chapters"]:
        rows.append((ts(t), c["title"]))
        for j, b in enumerate(c["beats"]):
            d = secs(b["say"], 0.4)
            out.append({"chapter": c["title"], "start_sec": round(t, 1), "end_sec": round(t + d, 1),
                        "visual_type": b["visual"], "on_screen_text": b.get("text", ""),
                        "sfx_cue": "whoosh" if j == 0 else ("pop" if b.get("interrupt") else "none")})
            t += d
    return out, rows, t


def visual_note(b):
    v = b["visual"]
    if v == "screen":
        s = b.get("screen", {})
        return f"SCREEN DEMO ({s.get('app', '')}): " + "; ".join(
            f"{x.get('do')} {x.get('text') or x.get('label') or ''}".strip() for x in s.get("steps", []))
    if v == "diagram":
        return "DIAGRAM: " + " > ".join(b.get("diagram", {}).get("nodes", []))
    if v == "table":
        tb = b.get("table", {})
        return "TABLE: " + " | ".join(tb.get("columns", [])) + " / " + "; ".join(" | ".join(map(str, r)) for r in tb.get("rows", []))
    if v == "callout":
        c = b.get("callout", {})
        return f"CALLOUT: {c.get('title', '')}: {c.get('body', '')}"
    return "NEXO (presenter cutaway)"


def short_md(sc, d, g, label="Daily 9:16 vertical video"):
    scenes, total = short_scenes(sc)
    L = [f"## {label} (about {total:.0f} s, {sum(len(b['say'].split()) for b in sc['beats'])} words)", "",
         f"**Title:** {sc['title']}  ", f"**Comment keyword:** {sc['comment_keyword']}  ",
         f"**Featured tool:** {sc.get('featured_tool') or '-'}", ""]
    if d.get("related"):
        L += [f"**Related video (set in Studio):** {d['related']}", ""]
    L += ["| Time | [VOICEOVER] | [VISUAL/CAMERA] | [ON-SCREEN TEXT] | [SFX] |", "|---|---|---|---|---|"]
    for b, s in zip(sc["beats"], scenes):
        extra = ""
        if b["visual"] == "demo":
            extra = f": types \"{b['demo']['typed']}\", reply \"{b['demo'].get('reply', '')}\""
        if b["visual"] == "compare":
            c = b["compare"]
            extra = f": {c.get('left_label')} \"{c.get('left')}\" vs {c.get('right_label')} \"{c.get('right')}\""
        L.append(f"| {s['start_sec']:.0f}-{s['end_sec']:.0f}s | {b['say']} | {s['overlay_type']}{extra}, zoom "
                 f"{s['camera_zoom'][0]}x to {s['camera_zoom'][1]}x | {b['text']} | {b['sfx']} |")
    a = sc["asset"]
    L += ["", f"**Copy-paste asset ({a['title']}):**", "", "```", a["text"], "```", "",
          "**YouTube description:**", "", "```", growth.metadata(sc, g)[1], "```", "",
          "**YouTube pinned comment (pin it in Studio once the Short is public):**", "", "```",
          growth.first_comment(sc, g) or "", "```", "",
          "**Instagram caption** (keep the first line only once the ManyChat automation for this keyword is live):", "",
          "```", d["ig_caption"], "```", "",
          f"**ManyChat (Instagram, keyword {sc['comment_keyword']}): public reply to the comment:**", "", "```",
          d.get("ig_public_reply", "Sent! Check your DMs."), "```", "",
          "**ManyChat DM:**", "", "```", d["ig_dm"], "```", "",
          "**Facebook Reel caption:**", "", "```", d["fb_caption"], "```", "",
          "**Facebook first comment:**", "", "```", d["fb_first_comment"], "```", ""]
    return L, scenes


def social(d, sc, g):
    """Instagram and Facebook text, filled from the Short unless the day gives its own."""
    a, kw, q = sc["asset"], sc["comment_keyword"], sc.get("comment_question", "")
    more = d.get("watch") or f"{g.get('channel_url', '')}"
    tags = " ".join(d.get("hashtags") or ["#AI", "#AItools", "#automation", "#productivity"])
    note = "Made with AI: script, voice and Nexo the robot host are AI-generated."
    d.setdefault("ig_caption", f"{sc['beats'][0]['say']}\n\nComment {kw} and I'll DM you the {a['title'].lower()}. "
                               f"Or copy it right here:\n\n{a['text']}\n\n{q}\n\n{note}\n{tags}")
    d.setdefault("ig_public_reply", f"Sent! Check your DMs for the {a['title'].lower()}.")
    d.setdefault("ig_dm", f"Here's the {a['title'].lower()} from the video:\n\n{a['text']}\n\n"
                          f"Replace the (brackets) with your details. Full walkthroughs: {more}")
    d.setdefault("fb_caption", f"{d.get('fb_hook', sc['beats'][0]['say'])}\n\nGrab the {a['title'].lower()} in the "
                               f"first comment.\n\n{q}\n\n{note}")
    d.setdefault("fb_first_comment", f"{a['title']}:\n\n{a['text']}\n\nMore like this: {more}")
    aff = growth.affiliate(sc, g)
    if aff:  # only ever a real link, never a placeholder
        for k in ("ig_dm", "fb_caption", "fb_first_comment"):
            d[k] += "\n\n" + aff


def build(path, g):
    d = json.load(open(path, encoding="utf-8"))
    n = d["day"]
    tag = f"day_{n:02d}"
    if not d.get("short"):  # made in another thread: links only
        L = [f"# Day {n}: {d['weekday']} {d['date']}", ""] + [f"- {x}" for x in d.get("links", [])]
        open(os.path.join(OUT, f"{tag}.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
        return n, 0, 0
    sc = writer._beats(copy.deepcopy(d["short"]))
    social(d, sc, g)
    L = [f"# Day {n}: {d['weekday']} {d['date']}", ""]
    scenes = {}
    if d.get("long_link"):
        L += [f"## Long video: made in another thread", "", d["long_link"], ""]
    pkg = None
    if d.get("long"):
        pkg = long_writer.validate(copy.deepcopy(d["long"]))
        ls, rows, total = long_scenes(pkg)
        scenes["long"] = ls
        chapters = "\n".join(f"{a} {b}" for a, b in rows)
        L += [f"## YouTube long video (about {total / 60:.1f} min, {pkg['words']} words, pillar {pkg['pillar']})", "",
              "**Title options:**", ""] + [f"{i + 1}. {t}" for i, t in enumerate(pkg["titles"])] + [
              "", f"**Thumbnail:** {pkg['thumbnail'].get('words', '')} ({pkg['thumbnail'].get('layout', '')}, accent "
                  f"{pkg['thumbnail'].get('accent', YELLOW)})", "", "**Chapters:**", "", "```", chapters, "```", "",
              "The hand-off beat to the next video is added automatically on the day, pointing only at a public video "
              "or playlist.", "", "### Beat-by-beat script", ""]
        t = 0.0
        for c in pkg["chapters"]:
            L += [f"#### {c['title']}", ""]
            for b in c["beats"]:
                L += [f"- **[{ts(t)}]** [VOICEOVER] {b['say']}  ",
                      f"  [VISUAL: {visual_note(b)}]  ", f"  [ON-SCREEN TEXT] {b.get('text', '')}"]
                t += secs(b["say"], 0.4)
            L.append("")
        L += ["### SEO description", "", "```", long_writer.description(pkg, chapters, g), "```", "",
              "### Pinned comment", "", "```", long_writer.pinned_comment(pkg, g), "```", ""]
        # no "trailer" in the pipeline file: the trailer Short is already pinned for this date in short_plan.json,
        # and longform.yml would queue it again for the next free slot (a duplicate upload)
        out = {k: v for k, v in pkg.items() if k != "trailer"}
        json.dump(out, open(os.path.join(OUT, f"{tag}_long.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    sm, ss = short_md(sc, d, g, "Trailer: 9:16 vertical video (Short + Reel + FB Reel)" if pkg else "Daily 9:16 vertical video")
    L += sm
    scenes["short"] = ss
    # pipeline input: the script BEFORE _beats, so the daily run adds the keyword ending once (short_plan.json)
    json.dump(d["short"], open(os.path.join(OUT, f"{tag}_short.json"), "w", encoding="utf-8"), indent=2,
              ensure_ascii=False)
    json.dump(scenes, open(os.path.join(OUT, f"{tag}_scenes.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    open(os.path.join(OUT, f"{tag}.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    return n, pkg["words"] if pkg else 0, sum(len(b["say"].split()) for b in sc["beats"])


def main():
    g = growth.load()
    want = {int(x) for x in sys.argv[1:]}
    for p in sorted(glob.glob(os.path.join(OUT, "src", "day_*.json"))):
        if want and int(os.path.basename(p)[4:6]) not in want:
            continue
        n, lw, sw = build(p, g)
        print(f"day {n}: short {sw} words" + (f", long {lw} words ({lw / WPM:.1f} min)" if lw else ""))


if __name__ == "__main__":
    main()
