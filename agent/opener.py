"""The title page at the start of every video (Sandeep 2027-01-02): channel name + this video's topic for about
2.4 seconds with our own jingle, then the story starts.

It is drawn in the last stage, over moving 3D shots taken from later in the same video, so Blender, the voice and the
timeline don't change. The first frame already shows the name and the topic (Instagram and Facebook use it as the
cover). The page overlaps the silent lead-in of the story, so the first spoken word is not pushed back by a full 2.4 s.

The jingle is synthesised here from sine waves, note by note: no samples and no outside music, so nobody can claim it.

Settings: config.json "opener". A script can set "opener_topic" when its title is not the best line for the page.
"""
import json
import math
import os
import re
import wave

import cairo
import numpy as np

from agent import engine as E

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAVY = (0.043, 0.059, 0.098)   # #0B0F19
WHITE = (1, 1, 1)
CYAN = (0.0, 0.898, 1.0)       # #00E5FF
YELLOW = (1.0, 0.839, 0.039)   # #FFD60A
OUT = 5                        # frames in which the page opens up onto the story


def settings():
    try:
        with open(os.path.join(ROOT, "config.json"), encoding="utf-8") as fh:
            s = json.load(fh).get("opener") or {}
    except (OSError, ValueError):
        s = {}
    return {"enabled": s.get("enabled", True), "seconds": float(s.get("seconds", 2.4)),
            "name": s.get("name", "NEXO"), "tagline": s.get("tagline", "AI AND AUTOMATION")}


class Opener:
    """plan: `frames` of title page, of which the last `overlap` cover the story's silent lead-in."""

    def __init__(self, tl, frames_dir=None):
        self.cfg = settings()
        self.fps = tl["fps"]
        self.frames = int(round(self.cfg["seconds"] * self.fps)) if self.cfg["enabled"] else 0
        first_word = tl["segs"][0]["t0"] if tl.get("segs") else 0
        self.overlap = min(self.frames, max(0, int((first_word - 0.05) * self.fps))) if self.frames else 0
        self.solo = self.frames - self.overlap          # frames added in front of the story
        self.open = min(OUT, self.overlap)              # the last frames, with the story already underneath
        self.shift = self.solo / self.fps               # the story's times move back by this much
        topic = tl.get("opener_topic") or tl.get("title") or ""
        self.topic = re.sub(r"\s*#\w+", "", topic).strip()
        self.back = self._pick(frames_dir) if self.frames and frames_dir else []
        self._cache = (None, None)

    def _pick(self, d):
        """A run of rendered frames from around the middle of the video to play behind the title."""
        have = sorted(int(f[1:6]) for f in (os.listdir(d) if os.path.isdir(d) else []) if re.fullmatch(r"f\d{5}\.png", f))
        if not have:
            return []
        s = set(have)
        want = have[-1] * 0.45
        runs = [f for f in have if f + self.frames - 1 in s and all(f + k in s for k in range(0, self.frames, 6))]
        start = min(runs, key=lambda f: abs(f - want)) if runs else have[0]
        out, cur = [], start
        for k in range(self.frames):
            cur = start + k if start + k in s else cur
            out.append(os.path.join(d, f"f{cur:05d}.png"))
        return out

    def alone(self, story_frame):
        """True while only the title page shows (story_frame is below 0 before the story's first frame)."""
        return story_frame + self.solo < self.frames - self.open

    # ------------------------------------------------------------ picture
    def draw(self, c, f):
        """Draw title-page frame f. In the last OUT frames it opens up, so draw the story underneath first."""
        leave = max(0.0, (f - (self.frames - 1 - self.open)) / (self.open + 1))
        t = f / self.fps
        land = E.W > E.H
        c.save()
        if leave > 0:  # the page splits: top half up, bottom half down
            off = E.ease(leave) * E.H * 0.55
            for y0, sign in ((0, -1), (E.H / 2, 1)):
                c.save()
                c.translate(0, sign * off)
                c.rectangle(0, y0, E.W, E.H / 2)
                c.clip()
                self._page(c, f, t, land)
                c.restore()
                c.set_source_rgba(*CYAN, 1 - leave * 0.5)
                c.rectangle(0, E.H / 2 + sign * off - 4, E.W, 8)
                c.fill()
        else:
            self._page(c, f, t, land)
        c.restore()

    def _page(self, c, f, t, land):
        k = t / max(0.1, self.cfg["seconds"])
        c.set_source_rgb(*NAVY)
        c.paint()
        if self.back:
            path = self.back[min(f, len(self.back) - 1)]
            if self._cache[0] != path:
                self._cache = (path, cairo.ImageSurface.create_from_png(path))
            img = self._cache[1]
            sc = max(E.W / img.get_width(), E.H / img.get_height()) * (1.14 - 0.10 * k)
            c.save()
            c.translate(E.W / 2, E.H / 2)
            c.scale(sc, sc)
            c.set_source_surface(img, -img.get_width() / 2, -img.get_height() / 2)
            c.get_source().set_filter(cairo.FILTER_GOOD)
            c.paint()
            c.restore()
        c.set_source_rgba(*NAVY, 0.50)
        c.rectangle(0, 0, E.W, E.H)
        c.fill()
        cx = E.W / 2
        # channel name
        name, tag = self.cfg["name"].upper(), self.cfg["tagline"].upper()
        ns, ts = (150, 50) if land else (190, 62)
        ny = E.H * (0.27 if land else 0.30)
        g = cairo.LinearGradient(0, ny - ns * 1.9, 0, ny + ns * 1.9)   # dark band, so the name reads over white robots
        for stop, a in ((0, 0), (0.3, 0.72), (0.75, 0.72), (1, 0)):
            g.add_color_stop_rgba(stop, *NAVY, a)
        c.set_source(g)
        c.rectangle(0, ny - ns * 1.9, E.W, ns * 3.8)
        c.fill()
        hit = 1 + 0.10 * math.exp(-t * 9)                       # lands on the first note
        c.save()
        c.translate(cx, ny)
        c.scale(hit, hit)
        self._spaced(c, name, 0, 0, ns, WHITE, ns * 0.10)
        c.restore()
        ty = ny + ts * 1.55
        self._spaced(c, tag, cx, ty, ts, CYAN, ts * 0.10)
        # line that runs outwards under the name
        w = (E.W * (0.22 if land else 0.36)) * (0.35 + 0.65 * E.ease(t / 0.5))
        c.set_source_rgb(*CYAN)
        E.rrect(c, cx - w, ty + ts * 0.55, 2 * w, 8, 4)
        c.fill()
        # topic board: flat navy, yellow and white text, readable from the first frame
        bw = E.W * (0.74 if land else 0.86)
        size, maxl = (116, 3) if land else (108, 4)
        lines = self._wrap(c, self.topic.upper(), size, bw - 110)
        while size > 52 and (len(lines) > maxl or max(E.text_w(c, s, size) for s in lines) > bw - 110):
            size -= 4
            lines = self._wrap(c, self.topic.upper(), size, bw - 110)
        lh = size * 1.18
        bh = len(lines) * lh + 90
        by = E.H * (0.655 if land else 0.575)
        pulse = 1 + 0.035 * math.exp(-((t - 1.25) / 0.09) ** 2)  # beats with the jingle's last chord
        c.save()
        c.translate(cx, by)
        c.scale(pulse, pulse)
        E.rrect(c, -bw / 2, -bh / 2, bw, bh, 36)
        c.set_source_rgba(*NAVY, 0.94)
        c.fill_preserve()
        c.set_source_rgb(*CYAN)
        c.set_line_width(6)
        c.stroke()
        total = sum(len(s) for s in lines) or 1
        lit, seen = total * min(1.0, t / 1.2), 0                 # lines turn yellow one by one with the notes
        for i, s in enumerate(lines):
            col = YELLOW if lit >= seen + 1 or i == 0 else WHITE
            seen += len(s)
            E.text(c, s, 0, -bh / 2 + 45 + lh * i + size * 0.90, size, col, shadow=False)
        c.restore()

    @staticmethod
    def _wrap(c, text, size, width):
        lines, cur = [], ""
        for w in text.split():
            trial = (cur + " " + w).strip()
            if cur and E.text_w(c, trial, size) > width:
                lines.append(cur)
                cur = w
            else:
                cur = trial
        return lines + [cur]

    @staticmethod
    def _spaced(c, s, cx, y, size, col, gap):
        widths = [E.text_w(c, ch, size) for ch in s]
        x = cx - (sum(widths) + gap * (len(s) - 1)) / 2
        for ch, w in zip(s, widths):
            E.text(c, ch, x, y, size, col, align="left")
            x += w + gap

    # ------------------------------------------------------------ sound
    def audio(self, mix_path):
        """Path of a new wav: the jingle, with the story's sound starting `shift` seconds in."""
        if not self.frames:
            return mix_path
        with wave.open(mix_path) as w:
            sr, ch = w.getframerate(), w.getnchannels()
            x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, ch) / 32767
        pad = int(round(self.shift * sr))
        out = np.concatenate([np.zeros((pad, ch), np.float32), x])
        j = jingle(self.cfg["seconds"], sr)[: len(out)]
        out[: len(j)] += j[:, None].astype(np.float32)
        out /= max(1.0, float(np.abs(out).max()) * 1.02)
        p = os.path.splitext(mix_path)[0] + "_opener.wav"
        with wave.open(p, "w") as w:
            w.setnchannels(ch)
            w.setsampwidth(2)
            w.setframerate(sr)
            w.writeframes((out * 32767).astype(np.int16).tobytes())
        return p


def jingle(seconds=2.4, sr=24000):
    """Our own short tune: a bass hit, five rising plucked notes, a bright chord, and a sweep into the story."""
    n = int(seconds * sr)
    out = np.zeros(n + sr)

    def add(at, x):
        i = int(at * sr)
        m = min(len(x), len(out) - i)
        if m > 0:
            out[i:i + m] += x[:m]

    def pluck(freq, dur, gain, decay):
        tt = np.arange(int(dur * sr)) / sr
        x = sum(g * np.sin(2 * np.pi * freq * h * tt) * np.exp(-tt * decay * (1 + 0.6 * (h - 1)))
                for h, g in ((1, 1.0), (2, 0.45), (3, 0.18), (5, 0.06)))
        return gain * x * np.minimum(1, tt / 0.004)

    def bass(freq, dur, gain):
        tt = np.arange(int(dur * sr)) / sr
        f = freq * (1 + 1.2 * np.exp(-tt * 28))
        return gain * np.tanh(1.7 * np.sin(2 * np.pi * np.cumsum(f) / sr)) * np.exp(-tt * 4) * np.minimum(1, tt / 0.003)

    add(0.0, bass(73.42, 0.9, 0.42))
    for at, f in ((0.0, 587.33), (0.25, 880.0), (0.5, 739.99), (0.75, 987.77), (1.0, 880.0)):
        add(at, pluck(f, 0.7, 0.20, 7))
        add(at + 0.125, pluck(f, 0.5, 0.06, 9))                 # echo
    add(1.25, bass(98.0, 1.1, 0.40))
    for f, g in ((783.99, 0.13), (987.77, 0.12), (1174.66, 0.12), (1479.98, 0.07)):
        add(1.25, pluck(f, 1.15, g, 3.2))
    k = int(0.45 * sr)                                          # sweep while the page opens
    noise = np.random.default_rng(4).standard_normal(k)
    noise = np.convolve(noise, np.ones(8) / 8, mode="same")
    add(seconds - 0.40, 0.22 * noise * np.sin(np.linspace(0, np.pi, k)) ** 2)
    out = out[: n + int(0.1 * sr)]
    fade = int(0.25 * sr)
    out[-fade:] *= np.linspace(1, 0, fade)
    return out * 0.60 / np.abs(out).max()


def shift(tl):
    """Seconds the story starts later because of the title page (for chapter times in descriptions)."""
    return Opener(tl).shift
