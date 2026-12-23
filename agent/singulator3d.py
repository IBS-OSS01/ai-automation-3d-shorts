"""Original 3D parcel singulator, for scripts with `"scene": "singulator"`. Same warehouse as sorter3d.py.

A mixed bulk flow comes in on a wide belt. Cameras find each parcel, a grid of small belts gives every parcel its own
speed so that parcels side by side leave one after another, angled rollers bring them to the middle, and they run out
in single file with even spacing. Generic design: no maker's logo, footage or exact product is copied.

Scale: 2.4 units = 1 metre. The line leaves at 2 m/s with a parcel every 0.72 m, which is 10,000 parcels an hour.
Shots: pile | infeed | eyes | matrix | race | rollers | line | nexo | panel.
"""
import math
import random

import bpy
from mathutils import Vector

import scene3d as S
from sorter3d import TOP, SorterWorld

V_IN, V_OUT = 2.4, 4.8          # 1 m/s in, 2 m/s out
SPACING = 0.72 * 2.4            # front to front, after singulation
STEP = SPACING / V_OUT          # seconds between parcels leaving
ACROSS, CLUSTERS = 3, 11        # parcels side by side, groups on the machine
Y_START, YS, YE, Y_ROLL, Y_END = -14.0, -4.0, 5.6, 11.6, 34.0
COLS, ROWS = 6, 8
CW, RL = 1.0, (YE - YS) / ROWS  # one small belt
HALF = COLS * CW / 2
BASE = 2.3                      # seconds the first parcel of a group needs to cross the grid
HERO = 2                        # last to leave in its group, so it is the one that waits


def hermite(u, d, y0, y1, v0, v1):
    a, b = u * u * u, u * u
    return (2 * a - 3 * b + 1) * y0 + (a - 2 * b + u) * d * v0 + (3 * b - 2 * a) * y1 + (a - b) * d * v1


class SingulatorWorld(SorterWorld):
    # shot: (simulation time when the shot starts, speed). At time 0 the highlighted parcel leaves the grid.
    shots = {"pile": (-5.6, 0.9), "infeed": (-6.0, 0.6), "eyes": (-3.9, 0.45), "matrix": (-2.9, 0.5),
             "race": (-2.0, 0.42), "rollers": (-0.1, 0.4), "line": (1.2, 0.55), "nexo": (0.0, 0.8), "panel": (0.0, 0.8)}
    nexo = (-5.4, -7.5)

    def sim_time(self, start, rate, lt):
        return start + rate * lt

    def frame(self):
        rail = self.blue
        self.box("infeed", (HALF * 2, YS - Y_START, 0.14), (0, (YS + Y_START) / 2, TOP - 0.07), self.belt)
        self.flow = [self.box(f"fl{i}", (HALF * 2 - 0.3, 0.05, 0.01), (0, 0, TOP + 0.004), self.stripe, 0.004)
                     for i in range(9)]
        length = YE - Y_START
        for side in (-1, 1):
            self.box(f"wall{side}", (0.16, length, 0.95), (side * (HALF + 0.12), Y_START + length / 2, TOP + 0.12), rail)
            self.box(f"trim{side}", (0.06, length, 0.06), (side * (HALF + 0.12), Y_START + length / 2, TOP + 0.62), self.cy,
                     0.015)
            # funnel walls beside the rollers
            run = math.hypot(Y_ROLL - YE, HALF - 1.0)
            ang = math.atan2(HALF - 1.0, Y_ROLL - YE)
            mid = (side * (HALF + 1.24) / 2, (YE + Y_ROLL) / 2)
            self.box(f"fun{side}", (0.14, run, 0.8), (*mid, TOP + 0.05), rail, rot=(0, 0, side * ang))
            self.box(f"funt{side}", (0.06, run, 0.06), (*mid, TOP + 0.47), self.cy, 0.015, rot=(0, 0, side * ang))
            self.box(f"out{side}", (0.1, Y_END - Y_ROLL, 0.4), (side * 1.02, (Y_END + Y_ROLL) / 2, TOP - 0.1), rail)
            self.box(f"outt{side}", (0.05, Y_END - Y_ROLL, 0.05), (side * 1.02, (Y_END + Y_ROLL) / 2, TOP + 0.12), self.cy,
                     0.012)
            for i in range(6):
                self.box(f"leg{side}{i}", (0.18, 0.18, TOP - 0.3), (side * (HALF - 0.1), Y_START + 1 + i * 3.7,
                                                                  (TOP - 0.3) / 2), self.steel)
            for i in range(6):
                self.box(f"olg{side}{i}", (0.14, 0.14, TOP - 0.3), (side * 0.85, Y_ROLL + 1 + i * 4, (TOP - 0.3) / 2),
                         self.steel)
        self.box("bed", (HALF * 2, YE - YS, 0.2), (0, (YS + YE) / 2, TOP - 0.24), self.steel)
        self.box("rbed", (HALF * 2 - 0.6, 1.6, 0.1), (0, YE + 0.9, TOP - 0.3), self.dark)
        self.box("outbelt", (1.9, Y_END - Y_ROLL, 0.14), (0, (Y_END + Y_ROLL) / 2, TOP - 0.07), self.belt)
        self.oflow = [self.box(f"of{i}", (1.7, 0.05, 0.01), (0, 0, TOP + 0.004), self.stripe, 0.004) for i in range(13)]
        self.hood = self.box("hood", (HALF * 2 + 0.7, 1.4, 2.0), (0, Y_START - 0.2, TOP + 0.6), self.dark, 0.12)
        self.box("tail", (2.6, 1.6, 1.8), (0, Y_END, TOP + 0.3), self.dark, 0.12)
        # rollers angled towards the middle
        n = 19
        for i in range(n):
            y = YE + 0.2 + i * (Y_ROLL - YE - 0.3) / (n - 1)
            w = HALF - (HALF - 1.0) * (y - YE) / (Y_ROLL - YE)
            for side in (-1, 1):
                bpy.ops.mesh.primitive_cylinder_add(radius=0.1, depth=w * 1.0, vertices=16,
                                                    location=(side * w / 2, y, TOP - 0.1),
                                                    rotation=(0, math.radians(90), side * math.radians(14)))
                o = S.obj_active()
                bpy.ops.object.shade_smooth()
                o.data.materials.append(self.steel)
        # camera bridge over the start of the grid
        for side in (-1, 1):
            self.box(f"gan{side}", (0.3, 0.4, 6.2), (side * (HALF + 0.7), -2.4, 3.1), self.dark, 0.06)
        self.box("gantop", (HALF * 2 + 1.7, 0.45, 0.4), (0, -2.4, 6.2), self.dark, 0.08)
        self.box("ganled", (HALF * 2 + 1.2, 0.06, 0.08), (0, -2.65, 6.2), self.cy, 0.02)
        for i, x in enumerate((-2, 0, 2)):
            self.box(f"cam{i}", (0.55, 0.55, 0.7), (x, -2.4, 5.7), self.steel, 0.08)
            self.box(f"lens{i}", (0.28, 0.28, 0.12), (x, -2.4, 5.32), self.cy, 0.05)

    def make_cells(self):
        """The grid: every small belt has two marks (its movement) and two glow plates (fast = cyan, slow = yellow)."""
        self.grid = []
        for c in range(COLS):
            for r in range(ROWS):
                x, y = -HALF + CW * (c + 0.5), YS + RL * (r + 0.5)
                self.box(f"gb{c}{r}", (CW - 0.08, RL - 0.08, 0.13), (x, y, TOP - 0.065), self.belt, 0.04)
                marks = [self.box(f"gm{c}{r}{i}", (CW - 0.3, 0.06, 0.01), (x, y, TOP + 0.003), self.stripe, 0.003)
                         for i in range(2)]
                glow = [self.box(f"gg{c}{r}{i}", (CW - 0.14, RL - 0.14, 0.008), (x, y, TOP + 0.002), m, 0.003)
                        for i, m in enumerate((self.cy, self.yel))]
                self.grid.append((x, y, marks, glow))

    def make_parcels(self):
        P = S.mat_plastic
        kraft, white = P("kraft", (0.42, 0.22, 0.09, 1), 0.7, 0.0), P("pwhite", (0.8, 0.82, 0.85, 1), 0.5, 0.1)
        pink, teal = P("poly1", (0.75, 0.06, 0.2, 1), 0.3, 0.4), P("poly2", (0.02, 0.42, 0.38, 1), 0.3, 0.4)
        gold, ink = P("heroP", (1.0, 0.52, 0.01, 1), 0.35, 0.5), P("ink", (0.01, 0.01, 0.012, 1), 0.6, 0)
        tape = P("tape", (0.62, 0.42, 0.2, 1), 0.3)
        kinds = [((0.95, 0.85, 0.6), kraft), ((0.75, 0.7, 0.42), white), ((1.0, 0.85, 0.2), pink), ((0.85, 0.85, 0.7), kraft),
                 ((0.95, 0.8, 0.18), teal), ((0.65, 0.6, 0.35), kraft)]
        rng = random.Random(11)
        self.items = []
        for g in range(CLUSTERS):
            lanes = [-2.0, 0.0, 2.0]
            rng.shuffle(lanes)
            if g == 0:
                lanes = [0.0, -2.0, 2.0]
            for r in range(ACROSS):
                m = g * ACROSS + r
                hero = m == HERO
                (sx, sy, sz), mat = ((0.95, 0.85, 0.62), gold) if hero else rng.choice(kinds)
                root = S.empty(f"item{m}")
                soft = sz < 0.25
                body = [self.box(f"b{m}", (sx, sy, sz), (0, 0, sz / 2), mat, 0.09 if soft else 0.025, parent=root)]
                if not soft:
                    body.append(self.box(f"t{m}", (sx + .006, .09, sz + .006), (0, 0, sz / 2), tape, .004, parent=root))
                body.append(self.box(f"l{m}", (0.36, 0.28, 0.01), (0.12, -0.12, sz + 0.004), white, 0.002, parent=root))
                body += [self.box(f"c{m}{i}", (.016 + .012 * (i % 2), .15, .008), (.01 + i * .052, -.12, sz + .011), ink, .001,
                                  parent=root) for i in range(5)]
                # detection frame drawn by the cameras
                fx, fy = sx / 2 + 0.1, sy / 2 + 0.1
                col = self.yel if hero else self.cy
                det = [self.box(f"d{m}{i}", sz2, loc, col, 0.008, parent=root) for i, (sz2, loc) in enumerate(
                    (((2 * fx, .045, .045), (0, -fy, sz + .06)), ((2 * fx, .045, .045), (0, fy, sz + .06)),
                     ((.045, 2 * fy, .045), (-fx, 0, sz + .06)), ((.045, 2 * fy, .045), (fx, 0, sz + .06))))]
                self.items.append(dict(m=m, root=root, body=body, det=det, r=r, sx=sx, sy=sy,
                                       x=lanes[r] + rng.uniform(-0.3, 0.3), jit=rng.uniform(-0.28, 0.28),
                                       yaw=math.radians(rng.uniform(-38, 38))))

    def place(self, it, ts):
        """Position, speed and turn of one parcel. Times repeat every CLUSTERS groups."""
        period = CLUSTERS * ACROSS * STEP
        t_out = (it["m"] - HERO) * STEP
        d = BASE + it["r"] * STEP + it["jit"] / V_IN  # time it gets on the grid: longer = it waits
        t0 = t_out - d - (YS - Y_START) / V_IN        # when it appears at the infeed
        t = t0 + (ts - t0) % period
        if t < t_out - d:
            y, v = YS + V_IN * (t - (t_out - d)), V_IN
        elif t < t_out:
            u = (t - (t_out - d)) / d
            y = hermite(u, d, YS, YE, V_IN, V_OUT)
            v = (hermite(u + 0.01, d, YS, YE, V_IN, V_OUT) - y) / (0.01 * d)
        else:
            y, v = YE + V_OUT * (t - t_out), V_OUT
        k = S.ease((y - YE + 0.2) / (Y_ROLL - YE - 0.6))
        return it["x"] * (1 - k), y, v, it["yaw"] * (1 - k)

    def run(self, ts, shot=None):
        hero, on = Vector((0, 0, TOP)), []
        for it in self.items:
            x, y, v, yaw = self.place(it, ts)
            it["root"].location, it["root"].rotation_euler = (x, y, TOP + 0.01), (0, 0, yaw)
            gone = y > Y_END - 0.2
            for o in it["body"]:
                o.hide_render = gone
            seen = shot in ("eyes", "matrix", "race") and -4.6 < y < YE - 0.3
            for o in it["det"]:
                o.hide_render = not seen
            if YS - 0.5 < y < YE + 0.5:
                on.append((x, y, v, it["sx"] / 2, it["sy"] / 2))
            if it["m"] == HERO:
                hero = Vector((x, y, TOP))
        for x, y, marks, glow in self.grid:
            hit = [p for p in on if abs(p[0] - x) < p[3] + CW / 2 - 0.12 and abs(p[1] - y) < p[4] + RL / 2 - 0.12]
            p = min(hit, key=lambda q: abs(q[1] - y)) if hit else None
            off = p[1] if p else ts * 3.2
            for i, mk in enumerate(marks):
                mk.location.y = y + ((off + i * RL / 2) % (RL - 0.16)) - (RL - 0.16) / 2
            lit = p is not None and shot in ("matrix", "race", "pile")
            glow[0].hide_render = not (lit and p[2] >= 3.5)
            glow[1].hide_render = not (lit and p[2] < 3.5)
        n = len(self.flow)
        for i, o in enumerate(self.flow):
            span = YS - Y_START
            o.location.y = Y_START + (i * span / n + ts * V_IN) % span
        for i, o in enumerate(self.oflow):
            span = Y_END - Y_ROLL
            o.location.y = Y_ROLL + (i * span / len(self.oflow) + ts * V_OUT) % span
        return hero

    def view(self, shot, k, h, t):
        nx, ny = self.nexo
        self.hood.hide_render = shot == "infeed"  # it blocks this camera
        if shot == "pile":  # over the pile, flying towards the single line
            return (2.6 - 2.0 * k, -14.5 + 3.5 * k, 8.6 - 0.6 * k), (0, 0.5 + 2.0 * k, 0.9)
        if shot == "infeed":
            return (5.6 - 0.8 * k, h.y - 4.6, 5.0), (0.3, h.y + 0.6, TOP)
        if shot == "eyes":  # under the camera bridge
            return (4.4 - 0.8 * k, -10.6 + 0.8 * k, 5.6), (0, -1.9, 3.1)
        if shot == "matrix":  # looking down on the grid
            return (0.6, -1.6 + 0.8 * k, 10.8 - 0.6 * k), (0.2, 2.3 + 0.8 * k, TOP)
        if shot == "race":
            return (7.2 - 0.6 * k, -1.8 + 1.0 * k, 5.8), (0.9, 0.3 + 1.9 * k, TOP + 0.1)
        if shot == "rollers":
            return (-3.0 + 0.8 * k, 2.2 + 1.2 * k, 6.8), (0.2, 9.4, TOP)
        if shot == "line":  # low beside the single file, looking back at the grid
            return (3.4 - 0.4 * k, 22.5 - 1.2 * k, 4.0), (-0.2, 14.5, TOP + 0.2)
        if shot == "nexo":
            return (nx - 1.5 + 0.4 * k, ny - 9.2 + 0.9 * k, 3.4), (nx + 0.6, ny, 2.75)
        return (nx - 1.2 + math.sin(t * 0.4) * 0.3, ny - 13.0, 4.7), (nx + 0.8, ny, 4.1)
