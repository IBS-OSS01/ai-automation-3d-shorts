"""Original 3D cube storage, for scripts with `"scene": "cube"`.

Bins stand on top of each other in a grid without aisles, 16 high. Robots drive on the top, lift bins with four bands,
and dig: to reach the gold bin at the bottom they move every bin above it to free places on other stacks.
Shots: top | grid | lift | deep | dig | slow | early | sort | port | nexo | panel.
"""
import math
import random

from mathutils import Vector

import scene3d as S
from machine3d import MachineWorld, kf
from robots3d import Figure

CX, CY, BZ, HIGH = 1.56, 1.1, 0.8, 16          # cell size, bin height, bins in a stack
NX, NY, Y0 = 13, 11, 5.0                       # cells, front of the grid
TOPZ = HIGH * BZ + 0.35                        # the rails
DIG, STEP = 6, 1.5                             # column (front row) with the gold bin, seconds for one bin in this time-lapse


def cell(i, j):
    return (i - (NX - 1) / 2) * CX, Y0 + (j + 0.5) * CY


class CubeWorld(MachineWorld):
    shots = {"top": (3.0, 1.0), "grid": (4.0, 1.0), "lift": (0.0, 0.42), "deep": (-1.0, 0.0), "dig": (STEP * 3, 1.5), "slow": (STEP * 9, 1.6),
             "early": (STEP * 14.9, 0.75), "sort": (8.0, 1.0), "port": (9.0, 1.0), "nexo": (12.0, 1.0), "panel": (12.0, 1.0)}
    nexo, roof, back = (-4.4, -7.0), TOPZ + 14, 60.0
    lamp_power = 3000

    # ------------------------------------------------------------ building
    def bin_parts(self, at, mat, lid):
        """Bin as plain boxes: body, darker rim, handle slot. `at` is the middle of its bottom."""
        x, y, z = at
        return [((CX - 0.2, CY - 0.16, BZ - 0.1), (x, y, z + BZ / 2 - 0.05), mat), ((CX - 0.12, CY - 0.08, 0.1), (x, y, z + BZ - 0.1), lid),
                ((0.4, 0.02, 0.1), (x, y - CY / 2 + 0.075, z + BZ * 0.55), self.dark)]

    def one_bin(self, mat, lid, parent=None):
        return self.merged("bin", self.bin_parts((0, 0, 0), mat, lid), parent)

    def frame(self):
        P = S.mat_plastic
        tones = [P(f"bin{i}", (*c, 1), 0.6, 0.0) for i, c in enumerate(((0.05, 0.13, 0.27), (0.07, 0.17, 0.33), (0.1, 0.2, 0.36), (0.04, 0.1, 0.22)))]
        lid = P("lid", (0.16, 0.22, 0.32, 1), 0.6, 0.0)
        heat = [P(f"heat{i}", (*c, 1), 0.6, 0.0) for i, c in enumerate(((0.95, 0.42, 0.01), (0.8, 0.2, 0.02), (0.22, 0.12, 0.3), (0.06, 0.13, 0.32), (0.04, 0.1, 0.24)))]
        alu = P("alu", (0.5, 0.55, 0.62, 1), 0.45, 0.0, 0.3)
        rng = random.Random(11)
        cool, hot, free = [], [], []
        for i in range(NX):
            for j in range(NY):
                n = HIGH - rng.choice((0, 0, 1, 1, 2, 3))
                x, y = cell(i, j)
                if (i, j) != (DIG, 0):
                    free += [(i, j, l) for l in range(n, HIGH)] if j < 5 and abs(i - DIG) < 5 else []
                for l in range(n):
                    if (i, j) != (DIG, 0) and (j == 0 or i in (0, NX - 1) or l > n - 3 or (i, j) == (DIG, 1)):  # hidden bins are left out
                        cool += self.bin_parts((x, y, 0.1 + l * BZ), tones[rng.randrange(4)], lid)
                    if j == 0 or i in (0, NX - 1) or l > n - 3:
                        d = HIGH - l + rng.choice((-1, 0, 0, 0, 1, 4 if rng.random() < 0.12 else 0))
                        hot += self.bin_parts((x, y, 0.1 + l * BZ), heat[0 if d < 3 else 1 if d < 5 else 2 if d < 8 else 3 if d < 12 else 4], lid)
        self.cool, self.hot = self.merged("cool", cool), self.merged("hot", hot)
        # posts and rails
        parts = []
        W, D = NX * CX, NY * CY
        for i in range(NX + 1):
            x = (i - NX / 2) * CX
            for j in range(NY + 1):
                if j in (0, NY) or i in (0, NX):
                    parts.append(((0.08, 0.08, TOPZ), (x, Y0 + j * CY, TOPZ / 2), alu))
            parts.append(((0.14, D + 0.1, 0.12), (x, Y0 + D / 2, TOPZ), alu))
        for j in range(NY + 1):
            parts.append(((W + 0.1, 0.14, 0.12), (0, Y0 + j * CY, TOPZ), alu))
        self.merged("grid", parts)
        for s in (-1, 1):
            self.box("gl", (W + 0.2, 0.06, 0.06), (0, Y0 + (D if s > 0 else 0) + s * 0.08, TOPZ + 0.02), self.cy, 0.01)
        # the stack that gets dug out: 15 bins above the gold one
        x, y = cell(DIG, 0)
        self.home = [Vector((x, y, 0.1 + l * BZ)) for l in range(HIGH)]
        self.stack = [self.one_bin(self.gold if l == 0 else tones[l % 4], self.wht if l == 0 else lid) for l in range(HIGH)]
        free.sort(key=lambda s: (s[2], abs(s[0] - DIG) + s[1]))
        used, self.slots = set(), []
        for i, j, l in free:                       # lowest free place of a stack first
            if len(self.slots) < HIGH - 1 and (i, j) not in used:
                used.add((i, j))
                self.slots.append(Vector((*cell(i, j), 0.1 + l * BZ)))
        rng.shuffle(self.slots)
        self.halo = S.empty("halo", loc=(x, Y0 + 0.02, 0.1 + BZ / 2))
        for s in (-1, 1):
            self.box("h", (CX + 0.1, 0.06, 0.07), (0, 0, s * BZ / 2), self.yel, 0.01, parent=self.halo)
            self.box("h", (0.07, 0.06, BZ), (s * CX / 2, 0, 0), self.yel, 0.01, parent=self.halo)
        self.bots = [self.shuttle(f"r{i}") for i in range(9)]
        self.port(tones, lid)

    def shuttle(self, name):
        r = S.empty(name)
        w, d, h, z = CX - 0.06, CY - 0.06, 1.15, 0.28
        for s in (-1, 1):
            self.box("rs", (0.12, d, h), (s * (w / 2 - 0.06), 0, z + h / 2), self.shell, 0.04, parent=r)
            self.box("rf", (w, 0.12, 0.62), (0, s * (d / 2 - 0.06), z + h - 0.31), self.joint, 0.04, parent=r)
            for q in (-0.42, 0.42):
                self.rod(0.17, 0.1, (s * (w / 2 + 0.01), q * 0.8, 0.2), self.dark, r, "x", 20)
            self.box("rl", (w * 0.7, 0.03, 0.06), (0, s * (d / 2 + 0.005), z + h - 0.16), self.cy, 0.01, parent=r)
        S.rounded_box("rt", (w, d, 0.3), 0.1, self.shell, parent=r, loc=(0, 0, z + h + 0.1))
        self.box("ry", (0.3, 0.3, 0.05), (0.3, 0, z + h + 0.26), self.yel, 0.02, parent=r)
        bands = S.empty(name + "b")
        for x in (-0.5, 0.5):
            for y in (-0.32, 0.32):
                self.box("bd", (0.07, 0.03, 1.0), (x, y, -0.5), self.wht, 0.005, parent=bands)     # scaled to the length
        plate = self.box("pt", (CX - 0.24, CY - 0.2, 0.08), (0, 0, 0), self.rubber, 0.02)
        return r, bands, plate

    def port(self, tones, lid):
        """Where a person works: the bin comes out on a small conveyor."""
        x, y = cell(NX - 3, 0)[0], Y0 - 1.5
        self.port_at = Vector((x, y, 2.35))
        self.box("pb", (2.3, 2.9, 0.3), (x, y, 2.15), self.shell, 0.06)
        self.box("pc", (2.3, 0.5, 2.0), (x, y + 0.9, 1.05), self.dark, 0.05)
        for s in (-1, 1):
            self.box("ps", (0.12, 2.9, 0.36), (x + s * 1.1, y, 2.4), self.blue, 0.03)
            self.box("pl", (0.03, 2.9, 0.05), (x + s * 1.17, y, 2.46), self.cy, 0.01)
        self.box("scr", (1.2, 0.08, 0.8), (x + 1.9, y + 0.2, 4.0), self.dark, 0.05)
        self.box("scg", (1.0, 0.02, 0.6), (x + 1.9, y + 0.15, 4.0), self.cy, 0.02)
        self.box("scp", (0.1, 0.1, 3.6), (x + 1.9, y + 0.28, 1.8), self.steel, 0.02)
        self.pbins = [self.one_bin(self.gold if i == 0 else tones[i], self.wht if i == 0 else lid) for i in range(3)]
        self.person = Figure(self, "p", person=True)

    # ------------------------------------------------------------ animation
    def carry(self, bot, a, b, u):
        """Robot lifts a bin at a and puts it down at b. Returns the bin's place, or None if the robot doesn't hold it."""
        r, bands, plate = bot
        up = TOPZ + 0.4
        x = kf(u, [(0.42, a.x), (0.62, b.x), (0.9, b.x), (1.0, a.x)])
        y = kf(u, [(0.42, a.y), (0.62, b.y), (0.9, b.y), (1.0, a.y)])
        z = kf(u, [(0.0, up), (0.16, a.z), (0.2, a.z), (0.42, up), (0.62, up), (0.76, b.z), (0.8, b.z), (0.9, up)])
        r.location = (x, y, TOPZ)
        top = z + BZ - 0.04
        plate.location, bands.location = (x, y, top), (x, y, TOPZ + 1.3)
        bands.scale = (1, 1, max(0.05, TOPZ + 1.3 - top))
        return Vector((x, y, z)) if 0.18 < u < 0.78 else None

    def run(self, ts, shot):
        hot = shot == "sort"
        self.hot.hide_render, self.cool.hide_render = not hot, hot
        m = ts / STEP                                    # bins moved so far
        two = shot != "lift"
        for l, o in enumerate(self.stack):
            k = HIGH - 1 - l                             # order in which it is moved
            o.location = self.home[l]
            if l and m >= k + 1:
                o.location = self.slots[k]
            o.hide_render = hot and l > 0
        n = int(max(0, min(HIGH - 1, m // 1)))
        dest = self.slots[n] if n < HIGH - 1 else Vector((*cell(DIG + 3, 0), self.home[0].z))
        if n == HIGH - 1:                                # the gold bin comes up and is carried away
            u = min(0.6, (m - n) * 0.62)
        else:
            u = max(0.0, m - n)
        held = self.carry(self.bots[0], self.home[HIGH - 1 - n], dest, u)
        if held:
            self.stack[HIGH - 1 - n].location = held
        elif u >= 0.78:
            self.stack[HIGH - 1 - n].location = dest
        # the other robots drive along the rails
        for i, bot in enumerate(self.bots[1:]):
            j = 1 + i if i < 7 else 9
            j = min(NY - 1, j + (1 if i > 3 else 0))
            T, ph = 4.6 + 0.37 * i, i * 1.7
            q = ((ts if two else ts * 0.5) + ph + 40) / T
            f = q - math.floor(q)
            a, b = (i * 5) % 6, NX - 1 - (i * 3) % 5
            xa, xb = cell(a, 0)[0], cell(b, 0)[0]
            x = kf(f, [(0.0, xa), (0.36, xb), (0.5, xb), (0.86, xa), (1.0, xa)])
            y = cell(0, j)[1]
            bot[0].location = (x, y, TOPZ)
            down = kf(f, [(0.36, 0.0), (0.42, 1.2), (0.5, 0.0), (0.86, 0.0), (0.92, 1.2), (1.0, 0.0)])
            top = TOPZ + 0.95 - down
            bot[2].location, bot[1].location, bot[1].scale = (x, y, top), (x, y, TOPZ + 1.3), (1, 1, max(0.05, TOPZ + 1.3 - top))
        x, y = cell(DIG, 0)
        self.hide(self.halo, shot != "deep" or (self.lt * 2.4) % 1 > 0.7)
        # port: bins arrive one after the other, the person takes something out
        s = ts / 3.4
        for i, o in enumerate(self.pbins):
            q = (s + i) % 3
            o.location = self.port_at + Vector((0, kf(q, [(0, 1.9), (0.3, -0.5), (0.85, -0.5), (1.1, 1.9)]), 0))
            o.hide_render = q > 1.1
        w = s % 1
        reach = kf(w, [(0.3, 0.0), (0.5, 1.0), (0.62, 1.0), (0.85, 0.0)])
        hands = {i: (i * 0.34, 0.75 + 0.45 * reach, 2.75 - 0.2 * reach + (0.35 if w > 0.62 else 0) * (1 - reach)) for i in (-1, 1)}
        self.person.pose((self.port_at.x, self.port_at.y - 2.6), 0.0, {-1: (-0.3, 0, 0), 1: (0.3, 0.1, 0)}, hands, lean=0.1 + 0.16 * reach)

    def view(self, shot, k, ts, t):
        x, y = cell(DIG, 0)
        if shot == "top":
            return (-7.5 + 2.0 * k, -7.0 + 1.6 * k, TOPZ + 10.5), (0.4, 9.6, TOPZ - 1.6), 30
        if shot == "grid":
            return (-15.0 + 2.4 * k, -15.0 + 1.0 * k, 5.2 + 2.0 * k), (-0.4, 7.0, 7.4), 28
        if shot == "lift":
            return (x - 4.8 + 0.6 * k, -2.6 + 0.4 * k, TOPZ + 3.4), (x + 0.2, y, TOPZ - 0.1), 35
        if shot == "deep":
            return (x - 3.0 + 0.8 * k, -11.0 + 3.0 * k, 9.5 - 6.0 * k), (x, Y0, 9.0 - 7.2 * k), 32
        if shot == "dig":
            return (x - 5.0 + 0.6 * k, -7.6, TOPZ + 1.6 - 1.4 * k), (x + 0.2, Y0, TOPZ - 2.6 - 1.0 * k), 32
        if shot == "slow":
            return (x - 6.6 + 0.8 * k, -17.0, 10.0), (x, Y0, 5.2), 32
        if shot == "early":
            return (x - 4.6 + 0.6 * k, -7.4, TOPZ + 2.6), (x + 0.4, Y0, TOPZ - 1.8), 32
        if shot == "sort":
            return (8.4 - 1.6 * k, -13.0 + 0.8 * k, 13.6), (0.4, Y0, 8.6), 30
        if shot == "port":
            p = self.port_at
            return (p.x - 5.6 + 0.8 * k, p.y - 6.6 + 0.4 * k, 5.6), (p.x + 0.1, p.y - 0.8, 3.1), 32
        return self.nexo_view(shot, k, t)
