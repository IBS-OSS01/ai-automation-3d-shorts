"""Make one 3D AI and Automation Short.

    python make_short.py script.json output/short.mp4 [--tts edge|piper] [--res 720] [--samples 16]
        [--blender-python /path/to/python-with-bpy]

Steps: voice lines -> timeline.json -> Blender renders 3D frames -> captions + progress bar
drawn on top -> music, voice and whooshes mixed -> final 1080x1920 MP4.
"""
import json
import os
import subprocess
import sys
import wave

import cairo
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
from agent import engine as E  # noqa: E402
from make_sample import GAP, SR, music, read, tts, whoosh  # noqa: E402

FPS = 24


def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def voice_and_timeline(script, work, mode, look=None):
    lines = [("hook", script["hook"], None)] + [("point", p["say"], p) for p in script["points"]] + \
            [("cta", script["cta"], None)]
    t, segs, clips = 1.0, [], []  # 1 s for the robot to fly in
    for i, (kind, line, p) in enumerate(lines):
        wp = tts(line, os.path.join(work, f"v{i}.wav"), mode)
        env, dur = E.wav_env(wp, fps=30)
        segs.append(dict(kind=kind, t0=t, t1=t + dur, env=env, words=E.word_times(line, t, dur), point=p))
        clips.append((t, read(wp)))
        t += dur + GAP + float((p or {}).get("hold", 0))  # tutorials: time to copy a prompt
    total = t + 1.6
    for a, b in zip(segs, segs[1:]):
        a["t_next"] = b["t0"]
    env = np.zeros(int(total * 30) + 2)
    for s in segs:
        i0 = int(s["t0"] * 30)
        e = s["env"][: len(env) - i0]
        env[i0:i0 + len(e)] = np.maximum(env[i0:i0 + len(e)], e)
    tl = {"look": look, "aspect": script.get("aspect", "portrait"), "fps": FPS, "total": total, "title": script["title"], "cta": script.get("cta_card", ["FOLLOW FOR", "DAILY AI TIPS"]),
          "segs": [{k: v for k, v in s.items() if k in ("kind", "t0", "t1", "t_next", "point")} for s in segs],
          "env": [round(float(x), 3) for x in env]}
    with open(os.path.join(work, "timeline.json"), "w", encoding="utf-8") as f:
        json.dump(tl, f)
    # audio mix
    voice = np.zeros(int(total * SR))
    for t0, x in clips:
        i0 = int(t0 * SR)
        voice[i0:i0 + len(x)] += x[: len(voice) - i0]
    duck = np.ones_like(voice)
    for s in segs:
        duck[int(s["t0"] * SR):int(s["t1"] * SR)] = 0.4
    duck = np.convolve(duck, np.ones(2400) / 2400, mode="same")
    from agent.looks import CHORDS
    mus = (music(total, chords=CHORDS[look["chords"]], beat=look["beat"]) if look else music(total)) * duck
    for s in segs:
        if s["kind"] != "hook":
            i0 = max(0, int((s["t0"] - 0.4) * SR))
            w = whoosh(int(0.5 * SR))
            mus[i0:i0 + len(w)] += w[: len(mus) - i0]
    final = voice + mus
    final = final / max(1.0, np.abs(final).max() * 1.05)
    ap = os.path.join(work, "mix.wav")
    with wave.open(ap, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((final * 32767).astype(np.int16).tobytes())
    words = [w for s in segs for w in s["words"]]
    return tl, ap, words


def prompt_panel(c, prompt, step, a):
    """A big "copy this prompt" window for tutorial videos. [bracketed] parts are highlighted."""
    if a <= 0 or not prompt:
        return
    land = E.W > E.H
    x, y, w = (1010, 150, 840) if land else (70, 330, E.W - 140)
    size, lh, pad = (40, 54, 40) if land else (46, 62, 44)
    E.text_w(c, "x", size)  # sets the font
    words, lines, cur = prompt.split(), [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if E.text_w(c, t, size) > w - 2 * pad and cur:
            lines.append(cur)
            cur = wd
        else:
            cur = t
    lines.append(cur)
    lines = lines[:9]
    h = 120 + len(lines) * lh + pad
    c.save()
    c.translate(0, (1 - a) * 30)
    E.rrect(c, x, y, w, h, 28)
    c.set_source_rgba(0.04, 0.05, 0.1, 0.94 * a)
    c.fill_preserve()
    c.set_source_rgba(*E.CYAN, 0.9 * a)
    c.set_line_width(4)
    c.stroke()
    E.rrect(c, x + pad, y + 30, 64, 44, 12)
    c.set_source_rgba(*E.PINK, a)
    c.fill()
    E.text(c, str(step), x + pad + 32, y + 64, 32, (1, 1, 1), a, shadow=False)
    E.text(c, "COPY THIS PROMPT", x + pad + 86, y + 64, 32, E.CYAN, a, align="left", shadow=False)
    yy = y + 120 + lh * 0.7
    for ln in lines:
        xx = x + pad
        for wd in ln.split():
            hi = "[" in wd or "]" in wd
            E.text(c, wd, xx, yy, size, E.PINK if hi else (1, 1, 1), a, align="left", shadow=False)
            xx += E.text_w(c, wd + " ", size)
        yy += lh
    c.restore()


def composite(frames_dir, tl, words, audio, out_path):
    """Scale the Blender frames to 1080x1920 and draw captions and the progress bar."""
    if tl.get("look"):
        from agent.looks import THEMES
        th = THEMES[tl["look"]["theme"]]
        E.CYAN, E.PINK = th["a1"], th["a2"]
    if tl.get("aspect") == "landscape":
        E.W, E.H = 1920, 1080
    else:
        E.W, E.H = 1080, 1920
    # Shorts: YouTube covers the bottom ~25% (title, channel) and the right edge (like/comment buttons),
    # so captions sit at 72% height and stay left of the buttons.
    portrait = E.H > E.W
    cap_y = int(E.H * 0.72) if portrait else E.H - 90
    cap_w, cap_x = (E.W - 330, E.W / 2 - 60) if portrait else (E.W - 200, E.W / 2)
    n = int(tl["total"] * FPS)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, E.W, E.H)
    c = cairo.Context(surf)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{E.W}x{E.H}", "-r",
           str(FPS), "-i", "-", "-i", audio, "-c:v", "libx264", "-preset", "medium", "-crf", "19",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out_path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(n):
        t = f / FPS
        img = cairo.ImageSurface.create_from_png(os.path.join(frames_dir, f"f{f:05d}.png"))
        c.save()
        sc = E.W / img.get_width()
        c.scale(sc, sc)
        c.set_source_surface(img, 0, 0)
        c.get_source().set_filter(cairo.FILTER_BEST)
        c.paint()
        c.restore()
        # soft dark band under captions for readability
        band = 300 if portrait else 260
        top = cap_y - band * 0.6 if portrait else E.H - band
        g = cairo.LinearGradient(0, top, 0, top + band)
        g.add_color_stop_rgba(0, 0, 0, 0, 0)
        g.add_color_stop_rgba(0.5, 0, 0, 0, 0.45)
        g.add_color_stop_rgba(1, 0, 0, 0, 0)
        c.set_source(g)
        c.rectangle(0, top, E.W, band)
        c.fill()
        seg = next((sg for sg in tl["segs"] if sg["t0"] - 0.3 <= t < sg.get("t_next", sg["t1"] + 0.3)), None)
        pr = (seg or {}).get("point") or {}
        if pr.get("prompt"):
            fade_in = min(1, (t - seg["t0"] + 0.3) / 0.4)
            nxt = next((sg for sg in tl["segs"] if sg["t0"] > seg["t0"]), None)
            same = nxt and ((nxt.get("point") or {}).get("prompt") == pr["prompt"])
            prev_same = any(sg["t1"] <= seg["t0"] and (sg.get("point") or {}).get("prompt") == pr["prompt"]
                            for sg in tl["segs"])
            end = seg.get("t_next", seg["t1"] + 0.3)
            fade_out = 1 if same else min(1, (end - t) / 0.4)
            prompt_panel(c, pr["prompt"], pr.get("step", ""), min(1 if prev_same else fade_in, fade_out))
        E.captions(c, words, t, cap_y, cap_w, cap_x)
        c.set_source_rgba(1, 1, 1, 0.15)
        E.rrect(c, 60, 60, E.W - 120, 12, 6)
        c.fill()
        g = cairo.LinearGradient(60, 0, E.W - 60, 0)
        g.add_color_stop_rgb(0, *E.CYAN)
        g.add_color_stop_rgb(1, *E.PINK)
        c.set_source(g)
        E.rrect(c, 60, 60, max(12, (E.W - 120) * t / tl["total"]), 12, 6)
        c.fill()
        surf.flush()
        p.stdin.write(bytes(surf.get_data()))
    p.stdin.close()
    p.wait()


def prep(script, work, mode="edge", look=None):
    """Stage 1: voice + timeline + audio mix. Writes words.json so stage 3 can run elsewhere."""
    os.makedirs(work, exist_ok=True)
    tl, audio, words = voice_and_timeline(script, work, mode, look)
    with open(os.path.join(work, "words.json"), "w", encoding="utf-8") as f:
        json.dump(words, f)
    return tl


def render_frames(work, res=540, samples=10, part=None, bpy_python=None):
    """Stage 2: Blender frames. part="k/N" renders a slice so several machines can share the work."""
    cmd = [bpy_python or sys.executable, os.path.join(ROOT, "agent", "scene3d.py"), os.path.join(work, "timeline.json"),
           os.path.join(work, "frames"), "--res", str(res), "--samples", str(samples)]
    if part:
        cmd += ["--part", part]
    subprocess.run(cmd, check=True)


def finish(work, out_path):
    """Stage 3: captions + progress bar on the frames, add the audio, write the MP4."""
    tl = json.load(open(os.path.join(work, "timeline.json"), encoding="utf-8"))
    words = [tuple(w) for w in json.load(open(os.path.join(work, "words.json"), encoding="utf-8"))]
    composite(os.path.join(work, "frames"), tl, words, os.path.join(work, "mix.wav"), out_path)
    return out_path


def make(script, out_path, mode="edge", res=540, samples=10, bpy_python=None):
    work = os.path.splitext(out_path)[0] + "_work"
    prep(script, work, mode)
    render_frames(work, res, samples, None, bpy_python)
    return finish(work, out_path)


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as fh:
        sc = json.load(fh)
    print(make(sc, sys.argv[2], arg("--tts", "edge"), int(arg("--res", 720)), int(arg("--samples", 16)),
               arg("--blender-python", None)))
