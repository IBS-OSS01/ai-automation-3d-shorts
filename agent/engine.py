"""Render an AI and Automation Short: a 3D-shaded robot host (Nexo) explains points one by one.

Script format:
{
  "title": "3 AI automations that save hours",
  "hook": "spoken first line",
  "points": [{"say": "spoken text", "tag": "1", "headline": "max 4 words", "icon": "mail|chat|bolt|chart|clock|gear|lock|brain|doc|robot"}],
  "cta": "spoken closing line"
}
"""
import math
import subprocess
import wave

import cairo
import numpy as np

W, H = 1080, 1920
FPS = 30
FONT = "DejaVu Sans"
CYAN = (0.25, 0.9, 1.0)
VIOLET = (0.62, 0.42, 1.0)
PINK = (1.0, 0.36, 0.72)


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def back_out(x):
    x = max(0.0, min(1.0, x))
    s = 1.70158
    x -= 1
    return x * x * ((s + 1) * x + s) + 1


def rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    c.close_path()


def ellipse(c, x, y, rx, ry):
    c.save()
    c.translate(x, y)
    c.scale(rx, ry)
    c.arc(0, 0, 1, 0, 2 * math.pi)
    c.restore()


def glow(c, x, y, r, col, a=0.6):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *col, a)
    g.add_color_stop_rgba(1, *col, 0)
    c.set_source(g)
    c.arc(x, y, r, 0, 2 * math.pi)
    c.fill()


def sphere(c, x, y, r, base, light=(1, 1, 1)):
    """A shaded ball: key light top-left, dark bottom-right, rim light, specular dot."""
    g = cairo.RadialGradient(x - r * 0.35, y - r * 0.4, r * 0.05, x, y, r * 1.05)
    hi = tuple(min(1, b * 0.55 + 0.5) for b in base)
    lo = tuple(b * 0.28 for b in base)
    g.add_color_stop_rgb(0, *hi)
    g.add_color_stop_rgb(0.55, *base)
    g.add_color_stop_rgb(1, *lo)
    c.set_source(g)
    c.arc(x, y, r, 0, 2 * math.pi)
    c.fill()
    # rim light (cyan, from the back right)
    g = cairo.RadialGradient(x - r * 0.25, y - r * 0.25, r * 0.8, x, y, r)
    g.add_color_stop_rgba(0, *CYAN, 0)
    g.add_color_stop_rgba(1, *CYAN, 0.35)
    c.set_source(g)
    c.arc(x, y, r, 0, 2 * math.pi)
    c.fill()
    ellipse(c, x - r * 0.38, y - r * 0.45, r * 0.22, r * 0.13)
    c.set_source_rgba(*light, 0.75)
    c.fill()


def text(c, s, x, y, size, col=(1, 1, 1), a=1.0, bold=True, align="center", shadow=True):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    e = c.text_extents(s)
    tx = x - e.x_advance / 2 if align == "center" else x
    if shadow:
        c.move_to(tx + 4, y + 6)
        c.set_source_rgba(0, 0, 0, 0.45 * a)
        c.show_text(s)
    c.move_to(tx, y)
    c.set_source_rgba(*col, a)
    c.show_text(s)
    return e.x_advance


def text_w(c, s, size):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(size)
    return c.text_extents(s).x_advance


# ---------------------------------------------------------------- background
class Stage:
    def __init__(self, seed=1):
        rng = np.random.default_rng(seed)
        self.orbs = [(rng.uniform(0, W), rng.uniform(0, H * 0.62), rng.uniform(20, 90), rng.uniform(0.2, 1.0),
                      [CYAN, VIOLET, PINK][rng.integers(0, 3)], rng.uniform(0, 6.28)) for _ in range(18)]
        self.stars = [(rng.uniform(0, W), rng.uniform(0, H * 0.55), rng.uniform(1, 3), rng.uniform(0, 6.28))
                      for _ in range(90)]

    def draw(self, c, t):
        hy = H * 0.60
        g = cairo.LinearGradient(0, 0, 0, H)
        g.add_color_stop_rgb(0, 0.03, 0.03, 0.10)
        g.add_color_stop_rgb(0.55, 0.10, 0.05, 0.25)
        g.add_color_stop_rgb(0.60, 0.20, 0.06, 0.32)
        g.add_color_stop_rgb(1, 0.02, 0.02, 0.07)
        c.set_source(g)
        c.paint()
        for x, y, r, ph in self.stars:
            a = 0.35 + 0.35 * math.sin(t * 2 + ph)
            c.set_source_rgba(1, 1, 1, a)
            c.arc(x, y, r, 0, 6.29)
            c.fill()
        for x, y, r, depth, col, ph in self.orbs:  # parallax bokeh
            ox = (x + t * 25 * depth) % (W + 200) - 100
            oy = y + math.sin(t * 0.7 + ph) * 25 * depth
            glow(c, ox, oy, r * 1.6, col, 0.18 * depth)
        glow(c, W / 2, hy, 700, VIOLET, 0.35)  # horizon glow
        # perspective neon floor
        c.save()
        c.rectangle(0, hy, W, H - hy)
        c.clip()
        vx = W / 2
        c.set_line_width(2.5)
        for i in range(-14, 15):
            c.move_to(vx + i * 18, hy)
            c.line_to(vx + i * 260, H)
        c.set_source_rgba(*CYAN, 0.35)
        c.stroke()
        speed = 0.8
        for k in range(18):
            z = k + 1 - (t * speed) % 1
            yy = hy + (H - hy) * (1.4 / z) ** 1.3 * 0.55
            if yy > H:
                continue
            a = min(0.55, 0.08 + (yy - hy) / (H - hy) * 0.7)
            c.move_to(0, yy)
            c.line_to(W, yy)
            c.set_source_rgba(*CYAN, a)
            c.set_line_width(1 + 3 * (yy - hy) / (H - hy))
            c.stroke()
        g = cairo.LinearGradient(0, hy, 0, hy + 160)
        g.add_color_stop_rgba(0, 0.2, 0.06, 0.32, 1)
        g.add_color_stop_rgba(1, 0.2, 0.06, 0.32, 0)
        c.set_source(g)
        c.rectangle(0, hy, W, 160)
        c.fill()
        c.restore()


# ---------------------------------------------------------------- robot host
def robot(c, x, y, s, t, talk=0.0, blink=0.0, mood="happy", wave_arm=0.0, point=0.0, look=0.0):
    """Nexo: a friendly hovering robot with glossy shading."""
    bob = math.sin(t * 2.2) * 14
    y = y + bob
    tilt = math.sin(t * 1.3) * 0.04 + look * 0.08
    # floor shadow + hover glow
    glow(c, x, y + 470 * s - bob, 230 * s, CYAN, 0.30)
    ellipse(c, x, y + 480 * s - bob, (170 - bob * 0.8) * s, 34 * s)
    c.set_source_rgba(0, 0, 0, 0.45)
    c.fill()
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    c.rotate(tilt)
    # thruster flame
    fl = 60 + 18 * math.sin(t * 30)
    g = cairo.LinearGradient(0, 330, 0, 330 + fl)
    g.add_color_stop_rgba(0, *CYAN, 0.9)
    g.add_color_stop_rgba(1, *VIOLET, 0)
    c.set_source(g)
    c.move_to(-45, 330)
    c.curve_to(-30, 330 + fl * 0.6, -8, 330 + fl, 0, 330 + fl)
    c.curve_to(8, 330 + fl, 30, 330 + fl * 0.6, 45, 330)
    c.close_path()
    c.fill()
    # body (egg)
    g = cairo.RadialGradient(-70, 110, 20, 0, 200, 230)
    g.add_color_stop_rgb(0, 1, 1, 1)
    g.add_color_stop_rgb(0.5, 0.86, 0.89, 0.96)
    g.add_color_stop_rgb(1, 0.38, 0.40, 0.55)
    c.set_source(g)
    ellipse(c, 0, 210, 165, 150)
    c.fill()
    # chest light
    pulse = 0.6 + 0.4 * math.sin(t * 4)
    glow(c, 0, 220, 70, CYAN, 0.5 * pulse)
    sphere(c, 0, 220, 28, (0.2, 0.75, 0.95))
    # belt
    c.set_source_rgba(0.25, 0.27, 0.40, 0.6)
    ellipse(c, 0, 300, 120, 22)
    c.fill()

    # arms: floating hands
    def hand(side, lift, swing):
        hx = side * 205 + swing * side * 20
        hy = 230 - lift
        c.set_line_width(14)
        c.set_source_rgba(0.55, 0.58, 0.72, 1)
        c.move_to(side * 150, 210)
        c.curve_to(side * 185, 215, hx - side * 20, hy + 30, hx, hy)
        c.stroke()
        sphere(c, hx, hy, 40, (0.88, 0.9, 0.98))
    wv = math.sin(t * 12) if wave_arm > 0 else 0
    hand(-1, 30 + math.sin(t * 2.5) * 10, 0)
    hand(1, 30 + wave_arm * 210 + point * 120 + wv * 25 * wave_arm, wv * wave_arm)
    # neck
    c.set_source_rgb(0.45, 0.47, 0.62)
    rrect(c, -40, 40, 80, 40, 14)
    c.fill()
    # head
    c.save()
    c.rotate(math.sin(t * 1.7) * 0.05 + look * 0.1)
    g = cairo.LinearGradient(-200, -200, 200, 100)
    g.add_color_stop_rgb(0, 1, 1, 1)
    g.add_color_stop_rgb(0.45, 0.88, 0.91, 0.98)
    g.add_color_stop_rgb(1, 0.42, 0.44, 0.60)
    c.set_source(g)
    rrect(c, -190, -170, 380, 230, 95)
    c.fill()
    # ear pods
    for side in (-1, 1):
        sphere(c, side * 200, -55, 42, (0.55, 0.45, 0.95))
        glow(c, side * 200, -55, 30, CYAN, 0.25 * pulse)
    # antenna
    c.set_line_width(8)
    c.set_source_rgb(0.5, 0.52, 0.66)
    sway = math.sin(t * 3) * 12
    c.move_to(0, -170)
    c.curve_to(0, -210, sway, -230, sway, -255)
    c.stroke()
    glow(c, sway, -265, 50, PINK, 0.6 * pulse)
    sphere(c, sway, -265, 20, PINK)
    # visor glass
    g = cairo.LinearGradient(0, -140, 0, 30)
    g.add_color_stop_rgb(0, 0.10, 0.12, 0.25)
    g.add_color_stop_rgb(1, 0.02, 0.03, 0.08)
    c.set_source(g)
    rrect(c, -155, -138, 310, 168, 75)
    c.fill()
    # eyes
    eh = 50 * (1 - blink)
    for side in (-1, 1):
        ex = side * 68 + look * 25
        ey = -70
        glow(c, ex, ey, 70, CYAN, 0.35)
        c.set_source_rgb(*CYAN)
        if mood == "joy":
            c.set_line_width(13)
            c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.arc(ex, ey + 12, 26, math.pi * 1.1, math.pi * 1.9)
            c.stroke()
        elif mood == "wow":
            c.arc(ex, ey, 30, 0, 6.29)
            c.fill()
        else:
            rrect(c, ex - 22, ey - max(eh, 6) / 2, 44, max(eh, 6), min(22, max(eh, 6) / 2))
            c.fill()
    # mouth: LED equalizer driven by voice
    bars = 7
    for i in range(bars):
        bx = -63 + i * 21
        amp = talk * (0.45 + 0.55 * abs(math.sin(t * 22 + i * 1.7)))
        bh = 6 + 34 * amp * (1 - abs(i - 3) / 4.5)
        c.set_source_rgba(*CYAN, 0.95)
        rrect(c, bx - 6, -2 - bh / 2, 12, bh, 6)
        c.fill()
    if talk < 0.05:
        c.set_line_width(7)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.arc(0, -18, 34, math.pi * 0.2, math.pi * 0.8)
        c.set_source_rgba(*CYAN, 0.9)
        c.stroke()
    # glass reflection
    c.save()
    rrect(c, -155, -138, 310, 168, 75)
    c.clip()
    g = cairo.LinearGradient(-150, -140, 60, 40)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.22)
    g.add_color_stop_rgba(0.35, 1, 1, 1, 0.05)
    g.add_color_stop_rgba(0.36, 1, 1, 1, 0)
    c.set_source(g)
    c.paint()
    c.restore()
    # head specular
    ellipse(c, -110, -140, 55, 16)
    c.set_source_rgba(1, 1, 1, 0.8)
    c.fill()
    c.restore()
    c.restore()


# ---------------------------------------------------------------- icons
def icon(c, name, x, y, r, t):
    c.save()
    c.translate(x, y)
    c.set_line_width(r * 0.12)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_source_rgb(1, 1, 1)
    if name == "mail":
        rrect(c, -r, -r * 0.65, 2 * r, 1.3 * r, r * 0.15)
        c.stroke()
        c.move_to(-r, -r * 0.6)
        c.line_to(0, r * 0.1)
        c.line_to(r, -r * 0.6)
        c.stroke()
    elif name == "chat":
        rrect(c, -r, -r * 0.8, 2 * r, 1.3 * r, r * 0.35)
        c.stroke()
        c.move_to(-r * 0.4, r * 0.5)
        c.line_to(-r * 0.6, r * 0.95)
        c.line_to(0, r * 0.5)
        c.stroke()
        for i in (-1, 0, 1):
            c.arc(i * r * 0.45, -r * 0.15, r * 0.1, 0, 6.29)
            c.fill()
    elif name == "bolt":
        c.move_to(r * 0.2, -r)
        c.line_to(-r * 0.55, r * 0.1)
        c.line_to(0, r * 0.1)
        c.line_to(-r * 0.2, r)
        c.line_to(r * 0.55, -r * 0.15)
        c.line_to(0, -r * 0.15)
        c.close_path()
        c.fill()
    elif name == "chart":
        for i, hgt in enumerate((0.5, 0.9, 1.4, 1.9)):
            grow = ease(t * 1.5 - i * 0.15)
            rrect(c, -r + i * r * 0.52, r - hgt * r * grow, r * 0.36, max(1, hgt * r * grow), r * 0.06)
            c.fill()
    elif name == "clock":
        c.arc(0, 0, r, 0, 6.29)
        c.stroke()
        a = t * 3
        c.move_to(0, 0)
        c.line_to(math.sin(a) * r * 0.7, -math.cos(a) * r * 0.7)
        c.move_to(0, 0)
        c.line_to(r * 0.45, 0)
        c.stroke()
    elif name == "gear":
        c.rotate(t)
        for i in range(8):
            c.save()
            c.rotate(i * math.pi / 4)
            c.rectangle(-r * 0.16, -r * 1.05, r * 0.32, r * 0.4)
            c.fill()
            c.restore()
        c.arc(0, 0, r * 0.72, 0, 6.29)
        c.stroke()
        c.arc(0, 0, r * 0.25, 0, 6.29)
        c.fill()
    elif name == "lock":
        rrect(c, -r * 0.8, -r * 0.1, r * 1.6, r * 1.1, r * 0.2)
        c.fill()
        c.arc(0, -r * 0.15, r * 0.5, math.pi, 0)
        c.stroke()
    elif name == "doc":
        rrect(c, -r * 0.75, -r, r * 1.5, 2 * r, r * 0.15)
        c.stroke()
        for i in range(4):
            c.move_to(-r * 0.45, -r * 0.5 + i * r * 0.35)
            c.line_to(r * (0.45 if i < 3 else 0.1), -r * 0.5 + i * r * 0.35)
        c.stroke()
    elif name == "brain":
        for dx, dy, rr in ((-0.4, -0.3, 0.5), (0.4, -0.3, 0.5), (-0.45, 0.3, 0.45), (0.45, 0.3, 0.45)):
            c.arc(dx * r, dy * r, rr * r, 0, 6.29)
            c.stroke()
        c.move_to(0, -r * 0.8)
        c.line_to(0, r * 0.75)
        c.stroke()
    else:  # robot
        rrect(c, -r * 0.8, -r * 0.6, r * 1.6, r * 1.2, r * 0.3)
        c.stroke()
        c.arc(-r * 0.35, -r * 0.05, r * 0.15, 0, 6.29)
        c.arc(r * 0.35, -r * 0.05, r * 0.15, 0, 6.29)
        c.fill()
        c.move_to(0, -r * 0.6)
        c.line_to(0, -r * 0.95)
        c.stroke()
    c.restore()


# ---------------------------------------------------------------- 3D card
def card(c, cx, cy, w, h, t_in, t, tag, headline, icon_name, out=0.0):
    """Glass panel that flips in on the Y axis with depth shadow."""
    p = back_out(t_in / 0.6)
    if p <= 0:
        return
    ang = (1 - p) * 1.3 + out * 1.4  # radians around Y
    sx = max(0.02, math.cos(ang))
    fade = (1 - out)
    float_y = math.sin(t * 1.6) * 10
    c.save()
    c.translate(cx, cy + float_y)
    # fake perspective: scale x, skew y depending on rotation side
    m = cairo.Matrix(sx, math.sin(ang) * 0.18, 0, 1, 0, 0)
    c.transform(m)
    c.translate(0, math.sin(t * 1.1) * 4)
    # depth shadow
    c.set_source_rgba(0, 0, 0, 0.45 * fade)
    rrect(c, -w / 2 + 18, -h / 2 + 30, w, h, 40)
    c.fill()
    # card body gradient
    g = cairo.LinearGradient(-w / 2, -h / 2, w / 2, h / 2)
    g.add_color_stop_rgba(0, 0.35, 0.24, 0.85, 0.92 * fade)
    g.add_color_stop_rgba(1, 0.08, 0.45, 0.75, 0.92 * fade)
    c.set_source(g)
    rrect(c, -w / 2, -h / 2, w, h, 40)
    c.fill()
    # thickness edge
    c.set_source_rgba(*CYAN, 0.9 * fade)
    c.set_line_width(5)
    rrect(c, -w / 2, -h / 2, w, h, 40)
    c.stroke()
    # sheen sweep
    c.save()
    rrect(c, -w / 2, -h / 2, w, h, 40)
    c.clip()
    sweep = ((t_in * 0.7) % 3) * w * 1.2 - w
    g = cairo.LinearGradient(sweep - 120, 0, sweep + 120, 0)
    g.add_color_stop_rgba(0, 1, 1, 1, 0)
    g.add_color_stop_rgba(0.5, 1, 1, 1, 0.22 * fade)
    g.add_color_stop_rgba(1, 1, 1, 1, 0)
    c.set_source(g)
    c.paint()
    g = cairo.LinearGradient(0, -h / 2, 0, 0)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.18 * fade)
    g.add_color_stop_rgba(1, 1, 1, 1, 0)
    c.set_source(g)
    c.rectangle(-w / 2, -h / 2, w, h / 2)
    c.fill()
    c.restore()
    # tag badge
    if tag:
        sphere(c, -w / 2 + 95, -h / 2 + 95, 58, (1.0, 0.36, 0.72))
        text(c, tag, -w / 2 + 95, -h / 2 + 118, 64, a=fade)
    # icon
    glow(c, w / 2 - 120, -h / 2 + 110, 90, CYAN, 0.35 * fade)
    icon(c, icon_name, w / 2 - 120, -h / 2 + 110, 55, t_in)
    # headline (wrap to 2 lines)
    words = headline.upper().split()
    size = 92
    lines, cur = [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if text_w(c, trial, size) > w - 90 and cur:
            lines.append(cur)
            cur = wd
        else:
            cur = trial
    lines.append(cur)
    while any(text_w(c, ln, size) > w - 90 for ln in lines) and size > 50:
        size -= 6
    y0 = 40 - (len(lines) - 1) * size * 0.55 + 30
    for i, ln in enumerate(lines):
        text(c, ln, 0, y0 + i * size * 1.1, size, a=fade)
    c.restore()


# ---------------------------------------------------------------- captions
def captions(c, words, t, y, max_w=None, cx=None):
    """Show the current 3-5 word chunk, highlight the spoken word."""
    max_w = max_w or W - 100
    cx = W / 2 if cx is None else cx
    if not words:
        return
    cur = [i for i, w in enumerate(words) if w[1] <= t < w[2] + 0.25]
    if not cur:
        return
    i = cur[-1]
    chunk = 4
    s = (i // chunk) * chunk
    group = words[s:s + chunk]
    size = 76
    gap = 22
    widths = [text_w(c, g[0].upper(), size) for g in group]
    total = sum(widths) + gap * (len(group) - 1)
    while total > max_w and size > 40:
        size -= 4
        widths = [text_w(c, g[0].upper(), size) for g in group]
        total = sum(widths) + gap * (len(group) - 1)
    x = cx - total / 2
    # dark rounded pill behind the whole chunk (style.CAPTION_PILL), so captions read over bright frames
    from agent import style as _style
    pill = _style.CAPTION_PILL
    c.set_source_rgba(*pill["rgba"])
    rrect(c, x - 14 - pill["pad_x"], y - size * 0.85 - pill["pad_y"],
          total + 28 + 2 * pill["pad_x"], size * 1.12 + 2 * pill["pad_y"], pill["radius"])
    c.fill()
    for k, (g, wd) in enumerate(zip(group, widths)):
        active = s + k == i
        pop = 1 + 0.12 * (1 - ease((t - g[1]) / 0.15)) if active else 1
        c.save()
        c.translate(x + wd / 2, y)
        c.scale(pop, pop)
        if active:  # high contrast: yellow box, dark text
            c.set_source_rgba(1.0, 0.839, 0.039, 0.97)
            rrect(c, -wd / 2 - 14, -size * 0.85, wd + 28, size * 1.12, 18)
            c.fill()
        # outline
        c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        c.set_font_size(size)
        c.move_to(-wd / 2, 0)
        c.text_path(g[0].upper())
        c.set_source_rgb(0.05, 0.03, 0.12)
        c.set_line_width(10)
        if active:  # dark letters on the yellow box, no outline (it turned the word into a smudge)
            c.set_source_rgb(0.043, 0.059, 0.098)
        else:
            c.stroke_preserve()
            c.set_source_rgb(1, 1, 1)
        c.fill()
        c.restore()
        x += wd + gap


# ---------------------------------------------------------------- audio helpers
def wav_env(path, fps=FPS):
    with wave.open(path) as w:
        sr = w.getframerate()
        n = w.getnframes()
        data = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768
        if w.getnchannels() == 2:
            data = data.reshape(-1, 2).mean(1)
    hop = sr // fps
    frames = len(data) // hop + 1
    env = np.array([np.sqrt(np.mean(data[i * hop:(i + 1) * hop] ** 2) + 1e-9) for i in range(frames)])
    env = env / (env.max() + 1e-9)
    return np.clip(env * 1.6, 0, 1), len(data) / sr


def word_times(textline, t0, dur):
    words = textline.split()
    weights = [len(w) + 2 for w in words]
    tot = sum(weights)
    out, acc = [], t0
    for w, k in zip(words, weights):
        d = dur * k / tot
        out.append((w, acc, acc + d))
        acc += d
    return out


# ---------------------------------------------------------------- the video
class Short:
    def __init__(self, script, segs, total):
        """segs: list of dicts {kind, t0, t1, env(array), words, point(optional)}"""
        self.script, self.segs, self.total = script, segs, total
        self.stage = Stage(7)
        self.words = [w for s in segs for w in s["words"]]
        self.env = np.zeros(int(total * FPS) + 2)
        for s in segs:
            i0 = int(s["t0"] * FPS)
            e = s["env"][: len(self.env) - i0]
            self.env[i0:i0 + len(e)] = np.maximum(self.env[i0:i0 + len(e)], e)

    def frame(self, c, t):
        self.stage.draw(c, t)
        fi = int(t * FPS)
        talk = float(np.mean(self.env[max(0, fi - 1):fi + 2])) if fi < len(self.env) else 0.0
        blink = 1.0 if (t % 3.7) < 0.12 else 0.0
        seg = None
        for s in self.segs:
            if t >= s["t0"] - 0.2:
                seg = s
        kind = seg["kind"] if seg else "hook"
        mood, wave_arm, point, look = "happy", 0.0, 0.0, 0.0
        lt = t - seg["t0"] if seg else t
        if kind == "hook":
            wave_arm = ease(lt / 0.4) * (1 - ease((lt - 2.0) / 0.4))
            mood = "wow" if lt < 0.6 else "happy"
        elif kind == "point":
            point = ease(lt / 0.3) * (1 - ease((lt - 1.2) / 0.3))
            look = -0.6 * point
        elif kind == "cta":
            mood = "joy"
            wave_arm = ease(lt / 0.4)
        # intro: robot flies in from below
        enter = back_out(t / 0.9)
        ry = 1290 + (1 - enter) * 900
        # title banner at top during hook
        if kind == "hook":
            self.title(c, t, lt)
        for s in self.segs:
            if s["kind"] != "point":
                continue
            if s["t0"] - 0.2 <= t:
                nxt = s.get("t_next", self.total)
                out = ease((t - (nxt - 0.35)) / 0.35)
                if out < 1:
                    p = s["point"]
                    card(c, W / 2, 560, 900, 520, t - s["t0"] + 0.2, t, p.get("tag", ""), p["headline"],
                         p.get("icon", "bolt"), out)
        if kind == "cta":
            self.cta(c, t, lt)
        robot(c, W / 2 + 40, ry, 0.95, t, talk=talk, blink=blink, mood=mood, wave_arm=wave_arm, point=point,
              look=look)
        captions(c, self.words, t, 1765)
        # progress bar
        c.set_source_rgba(1, 1, 1, 0.15)
        rrect(c, 60, 60, W - 120, 12, 6)
        c.fill()
        g = cairo.LinearGradient(60, 0, W - 60, 0)
        g.add_color_stop_rgb(0, *CYAN)
        g.add_color_stop_rgb(1, *PINK)
        c.set_source(g)
        rrect(c, 60, 60, max(12, (W - 120) * t / self.total), 12, 6)
        c.fill()

    def title(self, c, t, lt):
        p = back_out(lt / 0.7)
        title = self.script["title"].upper()
        size = 104
        words = title.split()
        lines, cur = [], ""
        for wd in words:
            trial = (cur + " " + wd).strip()
            if text_w(c, trial, size) > W - 260 and cur:
                lines.append(cur)
                cur = wd
            else:
                cur = trial
        lines.append(cur)
        c.save()
        c.translate(W / 2, 520)
        c.scale(p, p)
        c.rotate((1 - p) * -0.2)
        bh = len(lines) * size * 1.15 + 90
        c.set_source_rgba(0, 0, 0, 0.4)
        rrect(c, -W / 2 + 70 + 16, -bh / 2 + 26, W - 140, bh, 46)
        c.fill()
        g = cairo.LinearGradient(-W / 2, 0, W / 2, 0)
        g.add_color_stop_rgb(0, *VIOLET)
        g.add_color_stop_rgb(1, *PINK)
        c.set_source(g)
        rrect(c, -W / 2 + 70, -bh / 2, W - 140, bh, 46)
        c.fill()
        g = cairo.LinearGradient(0, -bh / 2, 0, 0)
        g.add_color_stop_rgba(0, 1, 1, 1, 0.3)
        g.add_color_stop_rgba(1, 1, 1, 1, 0)
        c.set_source(g)
        rrect(c, -W / 2 + 70, -bh / 2, W - 140, bh / 2, 46)
        c.fill()
        y0 = -bh / 2 + 45 + size * 0.85
        for i, ln in enumerate(lines):
            text(c, ln, 0, y0 + i * size * 1.15, size)
        c.restore()
        # sparkles
        for k in range(10):
            a = k * 0.628 + lt * 0.8
            rr = 470 + 40 * math.sin(lt * 3 + k)
            glow(c, W / 2 + math.cos(a) * rr, 520 + math.sin(a) * rr * 0.45, 26, [CYAN, PINK, VIOLET][k % 3],
                 0.8 * (1 - ease((lt - 3) / 1)))

    def cta(self, c, t, lt):
        p = back_out(lt / 0.6)
        c.save()
        c.translate(W / 2, 520)
        c.scale(p, p)
        text(c, "FOLLOW FOR", 0, -130, 84)
        text(c, "DAILY AI TIPS", 0, -30, 104, col=CYAN)
        pulse = 1 + 0.05 * math.sin(lt * 8)
        c.scale(pulse, pulse)
        c.set_source_rgba(0, 0, 0, 0.4)
        rrect(c, -260 + 12, 50 + 20, 520, 140, 70)
        c.fill()
        g = cairo.LinearGradient(0, 50, 0, 190)
        g.add_color_stop_rgb(0, 1, 0.25, 0.3)
        g.add_color_stop_rgb(1, 0.75, 0.05, 0.12)
        c.set_source(g)
        rrect(c, -260, 50, 520, 140, 70)
        c.fill()
        text(c, "SUBSCRIBE", 0, 145, 72)
        c.restore()


def render(short, out_path, audio_path):
    n = int(short.total * FPS)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(surf)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r",
           str(FPS), "-i", "-", "-i", audio_path, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out_path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        c.save()
        short.frame(c, i / FPS)
        c.restore()
        surf.flush()
        p.stdin.write(bytes(surf.get_data()))
    p.stdin.close()
    p.wait()
    return out_path
