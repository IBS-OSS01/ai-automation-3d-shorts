"""2D overlays drawn over the Blender frames for beat-by-beat Shorts: on-screen text, big text punch-ins,
a mock AI chat demo (split screen) and before/after comparison cards.

High-contrast palette only (dark navy panels, white / cyan / yellow text), and everything stays inside the
mobile safe zone: clear of the top progress bar, the bottom ~28% (captions, YouTube title) and the right-edge
buttons.
"""
import math

import cairo

from agent import engine as E

NAVY = (0.043, 0.059, 0.098)      # #0B0F19
CHARCOAL = (0.067, 0.094, 0.153)  # #111827
WHITE = (1, 1, 1)
CYAN = (0.0, 0.898, 1.0)          # #00E5FF
YELLOW = (1.0, 0.839, 0.039)      # #FFD60A
RED = (1.0, 0.27, 0.32)
GREEN = (0.13, 0.9, 0.55)


def zone():
    """x0, x1, y0, y1 of the safe area for panels (portrait or landscape)."""
    if E.H > E.W:
        return 60, E.W - 170, 210, int(E.H * 0.47)
    return E.W * 0.5, E.W - 80, 140, E.H - 240


def _ease(x):
    return E.ease(max(0.0, min(1.0, x)))


def _wrap(c, text, size, width, bold=True):
    c.select_font_face(E.FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if c.text_extents(t).x_advance > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def _say(c, s, x, y, size, col, a=1.0, bold=True):
    c.select_font_face(E.FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    c.move_to(x, y)
    c.set_source_rgba(*col, a)
    c.show_text(s)


def _panel(c, x, y, w, h, a, edge=CYAN, r=30):
    E.rrect(c, x, y, w, h, r)
    c.set_source_rgba(*NAVY, 0.93 * a)
    c.fill_preserve()
    c.set_source_rgba(*edge, 0.95 * a)
    c.set_line_width(5)
    c.stroke()


def label(c, text, lt, a):
    """On-screen text (3 to 6 words) in a dark pill at the top of the safe zone, popping in."""
    if not text or a <= 0:
        return
    x0, x1, y0, _ = zone()
    size = 64
    lines = _wrap(c, text.upper(), size, x1 - x0 - 80)
    while len(lines) > 2 and size > 44:
        size -= 6
        lines = _wrap(c, text.upper(), size, x1 - x0 - 80)
    lines = lines[:2]
    c.select_font_face(E.FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(size)
    w = max(c.text_extents(s).x_advance for s in lines) + 80
    h = len(lines) * size * 1.2 + 50
    cx = (x0 + x1) / 2
    pop = 1 + 0.25 * (1 - _ease(lt / 0.18))
    c.save()
    c.translate(cx, y0 + h / 2)
    c.scale(pop, pop)
    _panel(c, -w / 2, -h / 2, w, h, a, YELLOW, 26)
    for i, s in enumerate(lines):
        tw = c.text_extents(s).x_advance
        _say(c, s, -tw / 2, -h / 2 + 25 + size * (i + 0.9) * 1.1, size, YELLOW if i == 0 else WHITE, a)
    c.restore()


def punch(c, text, lt, a):
    """Big bold text punch-in in the middle of the safe zone."""
    if not text or a <= 0:
        return
    x0, x1, y0, y1 = zone()
    size = 120
    words = text.upper().split()
    lines = _wrap(c, " ".join(words), size, x1 - x0 - 60)
    while len(lines) > 3 and size > 70:
        size -= 10
        lines = _wrap(c, " ".join(words), size, x1 - x0 - 60)
    k = _ease(lt / 0.22)
    sc = 1.6 - 0.6 * k
    cy = (y0 + y1) / 2
    c.save()
    c.translate((x0 + x1) / 2, cy)
    c.scale(sc, sc)
    h = len(lines) * size * 1.08 + 60
    E.rrect(c, -(x1 - x0) / 2, -h / 2, x1 - x0, h, 34)
    c.set_source_rgba(*NAVY, 0.9 * a * k)
    c.fill()
    for i, s in enumerate(lines):
        c.select_font_face(E.FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        c.set_font_size(size)
        tw = c.text_extents(s).x_advance
        y = -h / 2 + 30 + size * (i + 0.85) * 1.08
        c.move_to(-tw / 2, y)
        c.text_path(s)
        c.set_source_rgba(0, 0, 0, a)
        c.set_line_width(12)
        c.stroke_preserve()
        c.set_source_rgba(*(CYAN if i == len(lines) - 1 else WHITE), a)
        c.fill()
    c.restore()


def demo(c, d, lt, dur, a):
    """Mock AI chat window: the prompt types itself in, then the answer appears (split screen with Nexo below)."""
    if not d or a <= 0:
        return
    x0, x1, y0, y1 = zone()
    w, h = x1 - x0, y1 - y0
    slide = 1 - _ease(lt / 0.25)
    c.save()
    c.translate(-slide * (w + 100), 0)
    _panel(c, x0, y0, w, h, a, CYAN)
    # title bar
    E.rrect(c, x0, y0, w, 86, 30)
    c.set_source_rgba(*CHARCOAL, a)
    c.fill()
    for i, col in enumerate((RED, YELLOW, GREEN)):
        c.arc(x0 + 44 + i * 36, y0 + 43, 11, 0, 2 * math.pi)
        c.set_source_rgba(*col, a)
        c.fill()
    _say(c, (d.get("app") or "AI chat")[:22], x0 + 160, y0 + 58, 40, WHITE, a)
    # typed prompt
    typed = d.get("typed") or ""
    t_type = max(0.6, dur * 0.55)
    n = int(len(typed) * _ease((lt - 0.2) / t_type)) if lt > 0.2 else 0
    shown = typed[:n]
    size = 36
    pad = 34
    lines = _wrap(c, shown + ("|" if n < len(typed) and int(lt * 4) % 2 == 0 else ""), size, w - 2 * pad - 60, bold=False)
    lines = lines[-6:]
    bh = max(1, len(lines)) * size * 1.25 + 40
    by = y0 + 120
    E.rrect(c, x0 + 60, by, w - pad - 60, bh, 24)
    c.set_source_rgba(0.0, 0.35, 0.42, 0.95 * a)
    c.fill()
    for i, s in enumerate(lines):
        _say(c, s, x0 + 60 + pad - 10, by + 22 + size * (i + 0.85) * 1.2, size, WHITE, a, bold=False)
    # reply
    reply = d.get("reply") or ""
    ra = _ease((lt - 0.2 - t_type - 0.15) / 0.3)
    if reply and ra > 0:
        ry = by + bh + 30
        rl = _wrap(c, reply, size, w - 2 * pad - 60, bold=False)
        rl = rl[: max(1, int((y1 - ry - 40) / (size * 1.25)))]
        rh = len(rl) * size * 1.25 + 40
        E.rrect(c, x0 + pad, ry, w - pad - 60, rh, 24)
        c.set_source_rgba(*CHARCOAL, 0.98 * a * ra)
        c.fill_preserve()
        c.set_source_rgba(*YELLOW, 0.8 * a * ra)
        c.set_line_width(3)
        c.stroke()
        for i, s in enumerate(rl):
            _say(c, s, x0 + pad + 24, ry + 22 + size * (i + 0.85) * 1.2, size, WHITE, a * ra, bold=False)
    c.restore()


def compare(c, d, lt, dur, a):
    """Before/after (or weak/strong) cards, stacked: the second one slams in a beat later."""
    if not d or a <= 0:
        return
    x0, x1, y0, y1 = zone()
    w = x1 - x0
    gap = 26
    hh = (y1 - y0 - gap) / 2
    for k, (lab, txt, col) in enumerate(((d.get("left_label") or "BEFORE", d.get("left") or "", RED),
                                         (d.get("right_label") or "AFTER", d.get("right") or "", GREEN))):
        t_in = 0.0 if k == 0 else max(0.5, dur * 0.42)
        p = _ease((lt - t_in) / 0.22)
        if p <= 0:
            continue
        y = y0 + k * (hh + gap)
        c.save()
        c.translate(x0 + w / 2, y + hh / 2)
        s = 1.3 - 0.3 * p
        c.scale(s, s)
        _panel(c, -w / 2, -hh / 2, w, hh, a * p, col, 28)
        c.select_font_face(E.FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        c.set_font_size(40)
        lw = c.text_extents(lab.upper()).x_advance + 50
        E.rrect(c, -w / 2 + 30, -hh / 2 + 26, lw, 62, 16)
        c.set_source_rgba(*col, a * p)
        c.fill()
        _say(c, lab.upper(), -w / 2 + 55, -hh / 2 + 72, 40, NAVY, a * p)
        size = 44
        lines = _wrap(c, txt, size, w - 80)
        while len(lines) * size * 1.22 > hh - 130 and size > 30:
            size -= 4
            lines = _wrap(c, txt, size, w - 80)
        for i, ln in enumerate(lines):
            _say(c, ln, -w / 2 + 40, -hh / 2 + 130 + size * (i + 0.8) * 1.22, size, WHITE if k else (0.85, 0.87, 0.9), a * p)
        c.restore()


def draw(c, seg, t):
    """Draw whatever this beat needs. seg is a timeline segment whose point is a beat dict."""
    b = (seg or {}).get("point") or {}
    vis = b.get("visual")
    if not vis:
        return
    lt = t - seg["t0"]
    end = seg.get("t_next", seg["t1"] + 0.3)
    dur = max(0.8, end - seg["t0"])
    a = min(1.0, (lt + 0.15) / 0.15, (end - t) / 0.12)
    if a <= 0:
        return
    if vis == "demo":
        demo(c, b.get("demo"), lt, dur, a)
    elif vis == "compare":
        compare(c, b.get("compare"), lt, dur, a)
    elif vis == "overlay":
        punch(c, b.get("text"), lt, a)
    elif vis == "closeup":
        label(c, b.get("text"), lt, a)
