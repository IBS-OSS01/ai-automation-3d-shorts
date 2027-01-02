"""10-15 minute videos (16:9): screen demos, diagrams, tables and callouts drawn in 2D, Nexo only in short
3D cutaways, chapters, a custom thumbnail and a trailer Short that links back.

    python longform.py --stage prep [--script samples/long_package_example.json]   # -> output/longform
    python agent/scene3d.py output/longform/timeline.json output/longform/frames --res 540 --part 0/20
    python longform.py --stage finish [--no-upload]

Script format: chapters of beats; visual is nexo | screen | diagram | table | callout (see agent/scenes2d.py).
A package with "scene": "hub" plays in the 3D parcel warehouse (agent/hub3d.py): there, "machine" beats show a machine
full screen, and "machine" and "nexo" beats pick their camera with "shot".
"""
import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import wave

import cairo
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))


def _long_time(cfg):
    """Today's long-video time: an uneven minute that changes daily (tools/post_times.py, Sandeep 2027-01-02)."""
    from zoneinfo import ZoneInfo
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from post_times import long_time
    return long_time(cfg, dt.datetime.now(ZoneInfo(cfg["upload"].get("publish_tz", "Asia/Kolkata"))).date())
sys.path.insert(0, ROOT)
from agent import engine as E  # noqa: E402
from agent import scenes2d as S  # noqa: E402
from agent.opener import Opener, shift  # noqa: E402
from agent.notify import telegram, telegram_video  # noqa: E402
from make_short import FPS, prep, sfx  # noqa: E402
from make_sample import SR  # noqa: E402

JOB = os.path.join(ROOT, "output", "longform")


def load(name, default):
    p = os.path.join(ROOT, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


def flatten(raw):
    beats = []
    for ci, ch in enumerate(raw["chapters"], 1):
        for bi, b in enumerate(ch["beats"]):
            b = dict(b)
            b.update(chapter=ci, chapter_title=ch["title"], chapter_start=bi == 0)
            b.setdefault("sfx", "whoosh" if b.get("visual") == "nexo" else None)
            beats.append(b)
    titles = raw.get("titles") or [raw.get("title", "AI tutorial")]
    return {"title": titles[0], "beats": beats, "aspect": "landscape", "hook": beats[0]["say"], "opener_topic": raw.get("opener_topic"),
            "cta_card": ["", ""], "scene": raw.get("scene"), "flow": raw.get("flow"), "lead_in": raw.get("lead_in", 1.0), "description": raw.get("description", ""), "tags": raw.get("tags", [])}


def screen_sfx(tl, mix_path):
    """Pops on clicks and keyboard clicks while text is typed in screen demos."""
    with wave.open(mix_path) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32767
    rng = np.random.default_rng(3)

    def add(at, y):
        i0 = int(at * SR)
        if 0 <= i0 < len(x):
            x[i0:i0 + len(y)] += y[: len(x) - i0] * 0.6

    for s in tl["segs"]:
        b = s.get("point") or {}
        steps = (b.get("screen") or {}).get("steps") or []
        if b.get("visual") != "screen" or not steps:
            continue
        dur = max(1.0, s.get("t_next", s["t1"] + 0.3) - s["t0"])
        starts, slot = S._steps_times(steps, dur)
        for st, s0 in zip(steps, starts):
            t0 = s["t0"] + s0
            if st.get("do") == "click":
                add(t0 + slot * 0.5, sfx("pop", 0.3))
            elif st.get("do") == "type":
                tt = t0
                while tt < t0 + slot * 0.8:
                    add(tt, sfx("click", 0.03) * rng.uniform(0.5, 0.9))
                    tt += rng.uniform(0.06, 0.12)
    x = x / max(1.0, np.abs(x).max() * 1.02)
    with wave.open(mix_path, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def chapters_text(tl):
    out, seen, late = [], set(), shift(tl)  # the title page moves every chapter back a little
    for s in tl["segs"]:
        b = s.get("point") or {}
        if b.get("chapter_start") and b["chapter"] not in seen:
            seen.add(b["chapter"])
            t = 0 if not out else int(s["t0"] + late)
            out.append(f"{t // 60}:{t % 60:02d} {b['chapter_title']}")
    return "\n".join(out)


def nearest_frame(frames_dir, f, cache={}):
    for g in range(f, max(-1, f - 48), -1):
        p = os.path.join(frames_dir, f"f{g:05d}.png")
        if g in cache or os.path.exists(p):
            cache[g] = p
            return p
    return None


def composite(work, out_path):
    tl = json.load(open(os.path.join(work, "timeline.json"), encoding="utf-8"))
    words = [tuple(w) for w in json.load(open(os.path.join(work, "words.json"), encoding="utf-8"))]
    E.W, E.H = 1920, 1080
    frames_dir = os.path.join(work, "frames")
    n = int(tl["total"] * FPS)
    op = Opener(tl, frames_dir)  # title page with the channel name, the topic and the jingle
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, E.W, E.H)
    c = cairo.Context(surf)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", "1920x1080", "-r",
           str(FPS), "-i", "-", "-i", op.audio(os.path.join(work, "mix.wav")), "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "21", "-pix_fmt", "yuv420p",
           "-af", "loudnorm=I=-15:TP=-1.5:LRA=11", "-ar", "48000",  # YouTube turns loud videos down, not quiet ones up
           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
           out_path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    segs = tl["segs"]
    si = 0
    last_img = (None, None)
    for f in range(-op.solo, n):  # below 0 only the title page shows
        if op.alone(f):
            op.draw(c, f + op.solo)
            surf.flush()
            p.stdin.write(bytes(surf.get_data()))
            continue
        t = f / FPS
        while si + 1 < len(segs) and t >= segs[si + 1]["t0"] - 0.3:
            si += 1
        seg = segs[si]
        b = seg.get("point") or {}
        if b.get("visual") in S.VISUALS_3D or t < segs[0]["t0"]:
            path = nearest_frame(frames_dir, f)
            if path:
                if last_img[0] != path:
                    last_img = (path, cairo.ImageSurface.create_from_png(path))
                img = last_img[1]
                c.save()
                sc = E.W / img.get_width()
                c.scale(sc, sc)
                c.set_source_surface(img, 0, 0)
                c.get_source().set_filter(cairo.FILTER_GOOD)
                c.paint()
                c.restore()
            else:
                S.background(c, t)
        S.draw(c, seg, t)
        # chapter lower-third (not on the very first beat: the hook)
        start = next((s for s in segs if (s.get("point") or {}).get("chapter") == b.get("chapter")
                      and (s.get("point") or {}).get("chapter_start")), None)
        if start and b.get("chapter", 1) > 1:
            S.chapter_card(c, b["chapter"], b.get("chapter_title", ""), t - start["t0"], 1.0)
        g = cairo.LinearGradient(0, E.H - 200, 0, E.H)
        g.add_color_stop_rgba(0, 0, 0, 0, 0)
        g.add_color_stop_rgba(1, 0, 0, 0, 0.55)
        c.set_source(g)
        c.rectangle(0, E.H - 200, E.W, 200)
        c.fill()
        E.captions(c, words, t, E.H - 70, E.W - 400, E.W / 2)
        if f + op.solo < op.frames:  # the title page opens up onto the story
            op.draw(c, f + op.solo)
        surf.flush()
        p.stdin.write(bytes(surf.get_data()))
    p.stdin.close()
    p.wait()
    return tl


def thumbnail(work, raw, out):
    """1280x720, high contrast: Nexo on the left, 2-4 bold words on the right."""
    tl = json.load(open(os.path.join(work, "timeline.json"), encoding="utf-8"))
    th = raw.get("thumbnail") or {}
    words = (th.get("words") or raw.get("titles", ["AI"])[0]).upper().split()[:4]
    accent = S.YELLOW if th.get("accent", "yellow") == "yellow" else S.CYAN
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, 1280, 720)
    c = cairo.Context(s)
    c.set_source_rgb(*S.NAVY)
    c.paint()
    nexo = [f for f in tl.get("frames3d", [])]
    pick = nexo[len(nexo) // 8] if nexo else None
    shot = th.get("shot")  # machine videos: show this camera instead of Nexo
    seg = next((s for s in tl["segs"] if shot and (s.get("point") or {}).get("shot") == shot), None)
    if seg:
        pick = int((seg["t0"] + (seg["t1"] - seg["t0"]) * th.get("moment", 0.5)) * FPS)
    path = nearest_frame(os.path.join(work, "frames"), pick) if pick is not None else None
    if path:
        img = cairo.ImageSurface.create_from_png(path)
        c.save()
        sc = 720 / img.get_height()
        c.translate(-img.get_width() * sc * 0.08, 0)
        c.scale(sc, sc)
        c.set_source_surface(img, 0, 0)
        c.paint()
        c.restore()
    g = cairo.LinearGradient(420, 0, 820, 0)
    g.add_color_stop_rgba(0, *S.NAVY, 0)
    g.add_color_stop_rgba(1, *S.NAVY, 0.96)
    c.set_source(g)
    c.rectangle(0, 0, 1280, 720)
    c.fill()
    lines, cur = [], ""
    for w in words:
        if len(cur + " " + w) > 9 and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    size = 150 if len(lines) <= 2 else 118
    y = 360 - (len(lines) - 1) * size * 0.55 + size * 0.35
    for i, ln in enumerate(lines):
        c.select_font_face(E.FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        fs = size
        c.set_font_size(fs)
        while c.text_extents(ln).x_advance > 640 and fs > 60:
            fs -= 8
            c.set_font_size(fs)
        c.move_to(1230 - c.text_extents(ln).x_advance, y + i * size * 1.05)
        c.text_path(ln)
        c.set_source_rgb(0, 0, 0)
        c.set_line_width(14)
        c.stroke_preserve()
        c.set_source_rgb(*(accent if i == 0 else S.WHITE))
        c.fill()
    s.write_to_png(out)
    return out


def with_handoff(raw, hist, now=None):
    """Planned scripts skip the writer, so add what it would: a "Watch next" pick (only a video that is
    already public, never this one or a private duplicate) and the closing hand-off beat. A spoken
    affiliate line already in the script is marked, so add_endings never adds a second one."""
    import re
    from agent import growth, long_writer
    now = now or dt.datetime.now(dt.timezone.utc)
    g = growth.load()
    title = (raw.get("titles") or [raw.get("title", "")])[0]

    def live(v):
        pa = v.get("publish_at")
        if pa:
            return str(v.get("privacy", "")).startswith("public") and \
                dt.datetime.fromisoformat(str(pa).replace("Z", "+00:00")) <= now
        return v.get("privacy") == "public"
    seen = {}
    for v in hist.get("videos", []):
        seen[v.get("title")] = seen.get(v.get("title"), 0) + 1
    # a title uploaded more than once (the Gemini Routines re-uploads) is a duplicate: never send viewers there
    pool = [v for v in hist.get("videos", []) if live(v) and v.get("title") != title and seen[v.get("title")] == 1]
    if not raw.get("next_video_hint"):
        raw["next_video_hint"] = long_writer.pick_next_video(pool, g, raw.get("topic") or title)
    for ch in raw.get("chapters", []):
        for b in ch.get("beats", []):
            if re.search(r"affiliate|commission", b.get("say", ""), re.I):
                b["affiliate"] = True
    long_writer.add_endings(raw, g)
    return raw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["prep", "finish"], required=True)
    ap.add_argument("--no-upload", action="store_true")
    ap.add_argument("--script")
    ap.add_argument("--tts", default="edge")
    a = ap.parse_args()
    cfg = load("config.json", {})
    hist = load("history.json", {"videos": []})
    os.makedirs(JOB, exist_ok=True)
    if a.stage == "prep":
        if a.script:
            raw = with_handoff(json.load(open(a.script, encoding="utf-8")), hist)
        else:
            from agent import writer
            raw = writer.write_long_package(cfg, hist)  # growth work: topic research + full package
        json.dump(raw, open(os.path.join(JOB, "package.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
        sc = flatten(raw)
        from agent.looks import pick_look
        seed = abs(hash((dt.date.today().isoformat(), "longform", sc["title"]))) % 10**8
        look = pick_look(seed, [v.get("look", {}) for v in hist["videos"]])
        sc["look"] = look
        if raw.get("voice_rate"):  # a package can ask for a calmer voice than the Shorts
            os.environ["VOICE_RATE"] = raw["voice_rate"]
        tl = prep(sc, JOB, a.tts, look)
        # only Nexo cutaways (and the fly-in) go through Blender
        frames = set()
        for s in tl["segs"]:
            if (s.get("point") or {}).get("visual") in S.VISUALS_3D:
                frames.update(range(max(0, int((s["t0"] - 0.3) * FPS)), int(s.get("t_next", s["t1"] + 0.3) * FPS) + 1))
        frames.update(range(0, int(tl["segs"][0]["t0"] * FPS) + 1))
        tl["frames3d"] = sorted(f for f in frames if f < int(tl["total"] * FPS))
        json.dump(tl, open(os.path.join(JOB, "timeline.json"), "w", encoding="utf-8"))
        screen_sfx(tl, os.path.join(JOB, "mix.wav"))
        print(f"prepared: {sc['title']} ({tl['total'] / 60:.1f} min, {len(tl['frames3d'])} of "
              f"{int(tl['total'] * FPS)} frames in 3D)")
        return
    raw = json.load(open(os.path.join(JOB, "package.json"), encoding="utf-8"))
    video = os.path.join(ROOT, "output", "nexo_longform.mp4")
    tl = composite(JOB, video)
    thumb = thumbnail(JOB, raw, os.path.join(ROOT, "output", "thumbnail.png"))
    title = (raw.get("titles") or ["AI tutorial"])[0]
    entry = {"date": dt.date.today().isoformat(), "long": True, "longform": True, "tutorial": True, "title": title,
             "titles": raw.get("titles"), "topic": raw.get("topic"), "pillar": raw.get("pillar")}
    if not a.no_upload:
        from agent.youtube import set_thumbnail, upload
        ucfg = json.loads(json.dumps(cfg))
        ucfg["upload"]["publish_times"] = [_long_time(cfg)]
        try:  # one description builder shared with the growth work, so the two can't drift
            from agent import long_writer
            desc = long_writer.description(raw, chapters_text(tl))
        except (ImportError, AttributeError):
            asset = raw.get("asset") or {}
            desc = raw.get("description", "")
            if asset.get("text"):
                desc += f"\n\nFree {asset.get('title', 'prompt sheet')}:\n{asset['text']}"
            desc += f"\n\nChapters:\n{chapters_text(tl)}"
            nv = raw.get("next_video_hint") or {}
            if isinstance(nv, dict) and nv.get("youtube_id"):
                desc += f"\n\nWatch next: {nv.get('title', '')} https://youtu.be/{nv['youtube_id']}"
            desc += ("\n\nScreens shown are example mock-ups. Nexo is an animated AI host; script, voice and "
                     "visuals are made with AI tools.")
        tags = list(dict.fromkeys(raw.get("tags", []) + ["AI tutorial", "AI automation"]))[:15]
        # pre-publish QA gate (Sandeep 2026-12-23): one automatic fix, else skip and log why
        from tools.qa_gate import gate
        asset = raw.get("asset") or {}
        spoken, shown = [], []
        for ch in raw.get("chapters", []):
            for b in ch.get("beats", []):
                spoken.append(b.get("say", ""))
                shown += [str(b.get(k, "")) for k in ("text", "on_screen_text", "headline") if b.get(k)]
        texts = {"title": title, "description": desc[:4900], "tags": "\n".join(tags), "script": "\n".join(spoken),
                 "captions": "\n".join(shown), "asset": asset.get("text", ""),
                 "comment_question": raw.get("comment_question", "")}
        ok, video, texts, qa = gate("long", video, texts, JOB, f"Long video: {title}")
        if not ok:
            entry.update(qa_failed=True, qa_errors=qa[:8])
            hist["videos"].append(entry)
            json.dump(hist, open(os.path.join(ROOT, "history.json"), "w", encoding="utf-8"), indent=2,
                      ensure_ascii=False)
            print("done: skipped by the QA gate (see failed_qa/)")
            return
        title, desc, tags = texts["title"], texts["description"], [t for t in texts["tags"].split("\n") if t]
        if asset.get("text"):
            raw["asset"] = dict(asset, text=texts["asset"])
        entry["title"] = title
        vid, privacy = upload(video, title, desc[:4900], tags, ucfg, "en", 0)
        set_thumbnail(vid, thumb)
        entry.update(youtube_id=vid, privacy=privacy, asset=raw.get("asset"),
                     comment_question=raw.get("comment_question"), featured_tool=raw.get("featured_tool"))
        if privacy.startswith("public at "):
            entry["publish_at"] = privacy.split()[2]  # comments.yml posts the first comment once it's public
        used = {(v.get("title") or "").lower() for v in hist["videos"]}
        if raw.get("trailer") and (raw["trailer"].get("title") or "").lower() in used:
            print("trailer skipped: a Short with that title is already made")
        elif raw.get("trailer") and privacy.startswith("public"):  # next Short slot, links back (not for private tests)
            tr = dict(raw["trailer"])
            tr["related_video"] = vid
            os.makedirs(os.path.join(ROOT, "queue"), exist_ok=True)
            qp = os.path.join(ROOT, "queue", f"trailer-{vid}.json")
            json.dump(tr, open(qp, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
            if os.environ.get("GITHUB_OUTPUT"):
                open(os.environ["GITHUB_OUTPUT"], "a").write(f"trailer=queue/trailer-{vid}.json\n")
        telegram(f"New long video ({privacy}): {title}\nEdit / publish in Studio: "
                 f"https://studio.youtube.com/video/{vid}/edit\nWatch: https://youtu.be/{vid}"
                 + ("\nA 30-40 s trailer Short follows in the next Short slot. Optional: in Studio, set its Related "
                    "video to this one (YouTube doesn't allow that through the API)." if raw.get("trailer") else ""))
    else:
        telegram_video(video, f"Long video test render: {title}")
    hist["videos"].append(entry)
    json.dump(hist, open(os.path.join(ROOT, "history.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print("done:", video)


if __name__ == "__main__":
    main()
