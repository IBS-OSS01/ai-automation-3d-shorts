"""Full-screen 2D scenes for the 10-15 minute videos (16:9, 1920x1080).

Nexo only appears in short 3D cutaways; everything else is one of these scenes, so a long video renders
fast and every 10-20 seconds the viewer sees a real change: a screen demo with clicks and typing, a workflow
diagram, a comparison table or a zoomed callout. High-contrast palette from agent/overlays.py.
"""
import math

import cairo

from agent import engine as E
from agent.overlays import CHARCOAL, CYAN, GREEN, NAVY, RED, WHITE, YELLOW, _wrap

W, H = 1920, 1080
VISUALS_3D = ("nexo", "machine")  # drawn on top of a Blender frame, everything else is fully 2D
SUB = (0.62, 0.68, 0.78)


def ez(x):
    return E.ease(max(0.0, min(1.0, x)))


def say(c, s, x, y, size, col, a=1.0, bold=True, align="left"):
    c.select_font_face(E.FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    w = c.text_extents(s).x_advance
    c.move_to(x - (w / 2 if align == "center" else (w if align == "right" else 0)), y)
    c.set_source_rgba(*col, a)
    c.show_text(s)
    return w


def _widest(c, text, size):
    c.select_font_face(E.FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(size)
    return max((c.text_extents(w).x_advance for w in text.split()), default=0)


def _fit(c, s, size, width, low=26):
    """Largest font size up to `size` that keeps the text inside `width`."""
    c.select_font_face(E.FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    while size > low:
        c.set_font_size(size)
        if c.text_extents(s).x_advance <= width:
            break
        size -= 2
    return size


def box(c, x, y, w, h, r, fill, a=1.0, edge=None, lw=3):
    E.rrect(c, x, y, w, h, r)
    c.set_source_rgba(*fill, a)
    if edge:
        c.fill_preserve()
        c.set_source_rgba(*edge, a)
        c.set_line_width(lw)
        c.stroke()
    else:
        c.fill()


def background(c, t, accent=CYAN):
    c.set_source_rgb(*NAVY)
    c.paint()
    g = cairo.RadialGradient(W * 0.75, H * 0.2, 50, W * 0.75, H * 0.2, W * 0.8)
    g.add_color_stop_rgba(0, *accent, 0.10)
    g.add_color_stop_rgba(1, *accent, 0.0)
    c.set_source(g)
    c.paint()
    c.set_source_rgba(1, 1, 1, 0.035)
    c.set_line_width(1)
    off = (t * 12) % 80
    for x in range(-80, W + 80, 80):
        c.move_to(x + off, 0)
        c.line_to(x + off, H)
    for y in range(0, H, 80):
        c.move_to(0, y)
        c.line_to(W, y)
    c.stroke()


def heading(c, text, lt, a):
    """On-screen text for the beat, top left, sliding in."""
    if not text:
        return
    k = ez(lt / 0.3)
    x = 110 - (1 - k) * 60
    box(c, x - 30, 52, 12, 64, 6, YELLOW, a * k)
    say(c, text.upper(), x, 100, 46, WHITE, a * k)


# ---------------------------------------------------------------- screen demo
def _steps_times(steps, dur):
    n = max(1, len(steps))
    t0, t1 = 0.4, max(0.8, dur - 0.6)
    return [t0 + (t1 - t0) * i / n for i in range(n)], (t1 - t0) / n


def screen(c, d, lt, dur, a):
    """A believable app window. Steps play in order: click (cursor moves, button flashes), type (text types
    into the input box), output / error / fix (answer bubbles appear)."""
    steps = d.get("steps") or []
    starts, slot = _steps_times(steps, dur)
    X, Y, WW, HH = 160, 150, 1600, 780
    k = ez(lt / 0.35)
    c.save()
    c.translate(0, (1 - k) * 40)
    box(c, X, Y, WW, HH, 26, CHARCOAL, 0.97 * a, CYAN, 4)
    box(c, X, Y, WW, 70, 26, (0.09, 0.12, 0.19), a)
    for i, col in enumerate((RED, YELLOW, GREEN)):
        c.arc(X + 40 + i * 32, Y + 35, 10, 0, 2 * math.pi)
        c.set_source_rgba(*col, a)
        c.fill()
    say(c, (d.get("app") or "AI assistant")[:30], X + WW / 2, Y + 47, 30, WHITE, a, align="center")
    # these are mock-ups, never presented as real recordings
    box(c, X + WW - 250, Y + 16, 230, 40, 12, (0.2, 0.22, 0.28), a)
    say(c, "EXAMPLE SCREEN", X + WW - 135, Y + 44, 22, SUB, a, align="center")
    # sidebar with buttons the clicks can target
    sx, sw = X + 20, 300
    box(c, sx, Y + 90, sw, HH - 110, 18, (0.05, 0.07, 0.12), a)
    clicks = [s for s in steps if s.get("do") == "click"]
    targets = {}
    labels = [s.get("target") or "Button" for s in clicks] or ["New chat"]
    for i, lab in enumerate(labels[:6]):
        by = Y + 115 + i * 78
        targets.setdefault(lab, (sx + 20, by, sw - 40, 58))
        box(c, sx + 20, by, sw - 40, 58, 14, (0.1, 0.14, 0.22), a)
        say(c, lab[:20], sx + 40, by + 38, 26, WHITE, a)
    # main area: input box at the bottom, bubbles above
    mx, mw = sx + sw + 30, WW - sw - 70
    ib = (mx, Y + HH - 120, mw, 90)
    box(c, *ib, 20, (0.05, 0.07, 0.12), a, (0.25, 0.3, 0.4), 2)
    bubbles = []
    cursor = None
    typed_now = ""
    for st, (s0, s) in enumerate(zip(starts, steps)):
        if lt < s0:
            break
        p = (lt - s0) / slot
        do = s.get("do")
        if do == "click":
            tx, ty, tw, th = targets.get(s.get("target") or "Button", (sx + 20, Y + 115, sw - 40, 58))
            cx, cy = tx + tw * 0.6, ty + th * 0.55
            if p < 1:
                cursor = (cx, cy, p)
            if 0.45 < p < 0.8:
                box(c, tx, ty, tw, th, 14, CYAN, a * 0.35, CYAN, 3)
        elif do == "type":
            txt = s.get("text") or ""
            n = int(len(txt) * ez(p / 0.8))
            if p < 1.0:
                typed_now = txt[:n]
            else:
                bubbles.append(("you", txt))
        elif do in ("output", "error", "fix"):
            txt = s.get("text") or ""
            words = txt.split()
            n = max(1, int(len(words) * ez(p / 0.6)))
            bubbles.append((do, " ".join(words[:n])))
    # input box text
    if typed_now:
        lines = _wrap(c, typed_now + ("|" if int(lt * 4) % 2 == 0 else ""), 30, ib[2] - 50, bold=False)
        say(c, lines[-1], ib[0] + 24, ib[1] + 55, 30, WHITE, a, bold=False)
    else:
        say(c, "Message...", ib[0] + 24, ib[1] + 55, 30, SUB, a * 0.7, bold=False)
    # bubbles, newest at the bottom
    y = ib[1] - 24
    for who, txt in reversed(bubbles[-4:]):
        size = 30
        lines = _wrap(c, txt, size, mw * 0.78 - 50, bold=False)[:7]
        bh = len(lines) * size * 1.3 + 36
        if y - bh < Y + 90:
            break
        y -= bh
        col, edge = {"you": ((0.0, 0.33, 0.4), None), "output": ((0.08, 0.11, 0.18), YELLOW),
                     "error": ((0.3, 0.06, 0.08), RED), "fix": ((0.05, 0.25, 0.15), GREEN)}[who]
        bx = mx + (mw * 0.22 if who == "you" else 0)
        box(c, bx, y, mw * 0.78, bh, 18, col, a, edge, 2)
        tag = {"error": "ERROR  ", "fix": "FIXED  "}.get(who)
        for i, ln in enumerate(lines):
            if i == 0 and tag:
                w = say(c, tag, bx + 24, y + 18 + size * 1.05, size, RED if who == "error" else GREEN, a)
                say(c, ln, bx + 24 + w, y + 18 + size * 1.05, size, WHITE, a, bold=False)
            else:
                say(c, ln, bx + 24, y + 18 + size * 1.05 + i * size * 1.3, size, WHITE, a, bold=False)
        y -= 18
    if cursor:
        cx0, cy0 = mx + mw * 0.5, Y + HH * 0.5
        cx, cy, p = cursor
        m = ez(p / 0.5)
        px, py = cx0 + (cx - cx0) * m, cy0 + (cy - cy0) * m
        c.move_to(px, py)
        for dx, dy in ((0, 34), (9, 26), (16, 40), (22, 37), (15, 24), (27, 24)):
            c.line_to(px + dx, py + dy)
        c.close_path()
        c.set_source_rgba(1, 1, 1, a)
        c.fill_preserve()
        c.set_source_rgba(0, 0, 0, a)
        c.set_line_width(2)
        c.stroke()
        if 0.45 < p < 0.8:
            c.arc(cx, cy, 20 + 40 * (p - 0.45), 0, 2 * math.pi)
            c.set_source_rgba(*YELLOW, a * (0.8 - p) * 2.5)
            c.set_line_width(4)
            c.stroke()
    c.restore()


# ---------------------------------------------------------------- diagram
def diagram(c, d, lt, dur, a):
    nodes = (d.get("nodes") or [])[:6]
    if not nodes:
        return
    n = len(nodes)
    # as big as the frame allows: most people watch on a phone
    bw = min(480, (W - 200 - (n - 1) * 80) / n)
    gap = (W - 200 - n * bw) / max(1, n - 1) if n > 1 else 0
    y, bh = 330, 330
    size = 54
    while size > 28 and any(len(_wrap(c, nm, size, bw - 44)) > 3 or _widest(c, nm, size) > bw - 44 for nm in nodes):
        size -= 2
    each = max(0.5, (dur - 1.0) / (n + 1))  # one slot more than boxes, so the caption can be read
    for i, name in enumerate(nodes):
        x = 100 + i * (bw + gap)
        p = ez((lt - 0.3 - i * each) / 0.35)
        if p <= 0:
            continue
        if i > 0:  # arrow from previous node
            x0, x1 = x - gap + 10, x - 10
            q = ez((lt - 0.3 - i * each + 0.25) / 0.5)
            c.set_source_rgba(*CYAN, a)
            c.set_line_width(6)
            c.move_to(x0, y + bh / 2)
            c.line_to(x0 + (x1 - x0) * q, y + bh / 2)
            c.stroke()
            if q > 0.95:
                c.move_to(x1, y + bh / 2)
                c.line_to(x1 - 22, y + bh / 2 - 15)
                c.line_to(x1 - 22, y + bh / 2 + 15)
                c.close_path()
                c.fill()
                dot = (lt * 0.8 + i * 0.3) % 1
                c.arc(x0 + (x1 - x0) * dot, y + bh / 2, 9, 0, 2 * math.pi)
                c.set_source_rgba(*YELLOW, a)
                c.fill()
        c.save()
        c.translate(x + bw / 2, y + bh / 2)
        s = 0.7 + 0.3 * p
        c.scale(s, s)
        box(c, -bw / 2, -bh / 2, bw, bh, 26, CHARCOAL, a * p, CYAN if i % 2 == 0 else YELLOW, 4)
        box(c, -bw / 2 + 24, -bh / 2 + 24, 72, 72, 16, CYAN if i % 2 == 0 else YELLOW, a * p)
        say(c, str(i + 1), -bw / 2 + 60, -bh / 2 + 75, 44, NAVY, a * p, align="center")
        lines = _wrap(c, name, size, bw - 44)[:3]
        step = size * 1.2
        for j, ln in enumerate(lines):
            say(c, ln, 0, 50 + size * 0.35 + (j - (len(lines) - 1) / 2) * step, size, WHITE, a * p, align="center")
        c.restore()
    if d.get("caption"):
        p = ez((lt - 0.3 - n * each) / 0.4)
        for j, ln in enumerate(_wrap(c, d["caption"], 52, W - 300)[:2]):
            say(c, ln, W / 2, 780 + j * 64, 52, YELLOW, a * p, align="center")


# ---------------------------------------------------------------- table
def table(c, d, lt, dur, a):
    cols = (d.get("columns") or [])[:4]
    rows = [r[:4] for r in (d.get("rows") or [])[:6]]
    if not cols:
        return
    nc = len(cols)
    X, Y, WW = 110, 150, W - 220
    cw = [WW * 0.36] + [WW * 0.64 / max(1, nc - 1)] * (nc - 1) if nc > 1 else [WW]
    rh = min(145, 630 / max(1, len(rows)))  # the captions start at y = 900
    box(c, X, Y, WW, 100, 18, (0.0, 0.3, 0.37), a)
    x = X
    for j, h in enumerate(cols):
        say(c, h[:22], x + (30 if j == 0 else cw[j] / 2), Y + 66, _fit(c, h[:22], 48, cw[j] - 40), CYAN if j else WHITE, a,
            align="left" if j == 0 else "center")
        x += cw[j]
    each = max(0.4, (dur - 1.0) / max(1, len(rows)))
    for i, r in enumerate(rows):
        p = ez((lt - 0.4 - i * each) / 0.3)
        if p <= 0:
            continue
        y = Y + 112 + i * rh
        box(c, X - (1 - p) * 40, y, WW, rh - 10, 14, CHARCOAL if i % 2 == 0 else (0.08, 0.11, 0.18), a * p)
        x = X
        for j, cell in enumerate(r):
            s = str(cell)
            low = s.strip().lower()
            col = GREEN if low in ("yes", "free", "best", "✓") else RED if low in ("no", "paid", "✗") else WHITE
            size = _fit(c, s[:34], min(52, rh * 0.48), cw[j] - 50)
            say(c, s[:34], x + (30 if j == 0 else cw[j] / 2), y + (rh - 10) / 2 + size * 0.35, size, col if j else WHITE, a * p,
                bold=j == 0, align="left" if j == 0 else "center")
            x += cw[j] if j < len(cw) else 0


# ---------------------------------------------------------------- callout
def callout(c, d, lt, dur, a):
    k = ez(lt / 0.3)
    s = 1.25 - 0.25 * k
    c.save()
    c.translate(W / 2, H / 2 - 40)
    c.scale(s, s)
    w, h = 1300, 520
    box(c, -w / 2, -h / 2, w, h, 34, CHARCOAL, a * k, YELLOW, 6)
    c.arc(-w / 2 + 110, -h / 2 + 110, 52, 0, 2 * math.pi)
    c.set_source_rgba(*YELLOW, a * k)
    c.fill()
    say(c, "!", -w / 2 + 110, -h / 2 + 132, 70, NAVY, a * k, align="center")
    say(c, (d.get("title") or "").upper()[:34], -w / 2 + 200, -h / 2 + 130, 54, YELLOW, a * k)
    for j, ln in enumerate(_wrap(c, d.get("body") or "", 54, w - 160, bold=False)[:4]):
        say(c, ln, -w / 2 + 80, -h / 2 + 250 + j * 74, 54, WHITE, a * k, bold=False)
    c.restore()


def nexo_label(c, text, lt, a):
    """Text beside Nexo in a cutaway (Nexo is on the left in 16:9)."""
    if not text:
        return
    k = ez(lt / 0.25)
    pop = 1 + 0.2 * (1 - k)
    lines = _wrap(c, text.upper(), 72, 700)[:3]
    c.save()
    c.translate(1380, 420)
    c.scale(pop, pop)
    h = len(lines) * 86 + 70
    box(c, -420, -h / 2, 840, h, 30, NAVY, 0.9 * a * k, YELLOW, 5)
    for j, ln in enumerate(lines):
        say(c, ln, 0, -h / 2 + 100 + j * 86, 72, YELLOW if j == 0 else WHITE, a * k, align="center")
    c.restore()


def machine(c, b, lt, a):
    """Over a full-screen 3D machine: the beat's text top left and, if given, one big number with its unit."""
    if b.get("text"):
        k = ez(lt / 0.3)
        c.select_font_face(E.FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        c.set_font_size(50)
        w = c.text_extents(b["text"].upper()).x_advance
        x = 80 - (1 - k) * 60
        box(c, x, 56, w + 80, 92, 20, NAVY, 0.88 * a * k, YELLOW, 4)
        say(c, b["text"].upper(), x + 40, 120, 50, WHITE, a * k)
    st = b.get("stat") or {}
    if st.get("big"):
        k = ez((lt - 0.5) / 0.35)
        c.select_font_face(E.FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        c.set_font_size(120)
        w = max(c.text_extents(st["big"]).x_advance, len(st.get("small") or "") * 21) + 90
        c.save()
        c.translate(1840 - w / 2, 300)
        c.scale(1.2 - 0.2 * k, 1.2 - 0.2 * k)
        box(c, -w / 2, -120, w, 240, 28, NAVY, 0.9 * a * k, CYAN, 5)
        say(c, st["big"], 0, 18, 120, YELLOW, a * k, align="center")
        say(c, st.get("small") or "", 0, 84, 38, WHITE, a * k, align="center")
        c.restore()


def chapter_card(c, n, title, lt, a):
    """Lower-third at the start of each chapter."""
    if lt > 3.2:
        return
    k = ez(lt / 0.3) * (1 - ez((lt - 2.8) / 0.4))
    x = 90 - (1 - k) * 500
    box(c, x, 820, 760, 110, 20, NAVY, 0.92 * a * k, CYAN, 4)
    say(c, f"CHAPTER {n}", x + 30, 862, 28, CYAN, a * k)
    say(c, title[:34], x + 30, 910, 40, WHITE, a * k)


def draw(c, seg, t):
    """Draw a long-video beat. Returns True when the frame is fully 2D (no Blender frame needed)."""
    b = seg.get("point") or {}
    vis = b.get("visual")
    lt = t - seg["t0"]
    end = seg.get("t_next", seg["t1"] + 0.3)
    dur = max(1.0, end - seg["t0"])
    a = 1.0
    if vis == "nexo":
        nexo_label(c, b.get("text"), lt, a)
        return False
    if vis == "machine":
        machine(c, b, lt, a)
        return False
    background(c, t, YELLOW if vis in ("callout", "table") else CYAN)
    if vis == "screen":
        screen(c, b.get("screen") or {}, lt, dur, a)
    elif vis == "diagram":
        diagram(c, b.get("diagram") or {}, lt, dur, a)
    elif vis == "table":
        table(c, b.get("table") or {}, lt, dur, a)
    elif vis == "callout":
        callout(c, b.get("callout") or {}, lt, dur, a)
    if vis != "callout":
        heading(c, b.get("text"), lt, a)
    return True
