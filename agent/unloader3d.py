"""Original 3D truck unloading robot, for scripts with `"scene": "unloader"`.

A mobile robot stands inside a trailer (right wall and roof are cut away in some shots), pulls boxes off the wall of cargo
with a suction pad and lays them on a belt that follows it. One box takes 4.5 s, which is 800 an hour.
Shots: hero | face | grip | belt | fall | follow | over | odd | nexo | panel.
"""
import math
import random

from mathutils import Vector

import scene3d as S
from machine3d import MachineWorld, kf
from robots3d import Figure

CYCLE, COLS, ROWS = 4.5, 5, 6
BW, BD, BH, FLOOR = 1.12, 1.0, 0.98, 1.3      # one box; height of the trailer floor above the hall floor
WALL = 13.0                                   # front of the first wall of boxes (y)
RX, BELT_X, SH = -1.0, 1.75, 3.0              # robot, belt, height of the shoulder above the trailer floor
LOST = 9                                      # this box falls


def spot(i):
    """Boxes leave from the top row down, left to right; then the next wall behind it."""
    w, r, c = i // (COLS * ROWS), (i // COLS) % ROWS, i % COLS
    return Vector(((c - 2) * (BW + 0.02), WALL + BD / 2 + w * (BD + 0.02), FLOOR + (ROWS - 1 - r) * BH + 0.01)), w


class UnloaderWorld(MachineWorld):
    shots = {"hero": (CYCLE * 2, 1.0), "face": (CYCLE * 5 - 1.0, 0.3), "grip": (CYCLE * 5 + 0.2, 0.42), "belt": (CYCLE * 6 + 1.6, 0.7),
             "fall": (CYCLE * LOST + 1.5, 1.0), "follow": (CYCLE * 29 - 2.6, 1.0), "over": (CYCLE * 13, 2.0),
             "odd": (0.0, 1.0), "nexo": (CYCLE * 14, 1.0), "panel": (CYCLE * 14, 1.0)}
    nexo, roof = (-4.6, -11.0), 19.0
    lamp_power = 2400

    # ------------------------------------------------------------ building
    def frame(self):
        P = S.mat_plastic
        C = self.carton_mats()
        panel = P("tpanel", (0.42, 0.46, 0.52, 1), 0.6, 0.0)
        W, L, H = 6.0, 30.0, 6.6
        y0 = 1.0
        self.box("tf", (W, L, 0.3), (0, y0 + L / 2, FLOOR - 0.15), P("tfloor", (0.2, 0.13, 0.07, 1), 0.8, 0.0), 0.02)
        self.left = S.empty("left")
        self.right, self.top = S.empty("right"), S.empty("top")
        for s, r in ((-1, self.left), (1, self.right)):
            self.box("tw", (0.14, L, H), (s * (W / 2 + 0.07), y0 + L / 2, FLOOR + H / 2), panel, 0.02, parent=r)
            for i in range(14):
                self.box("rib", (0.08, 0.14, H), (s * (W / 2 - 0.02), y0 + 1 + i * 2.15, FLOOR + H / 2), self.steel, 0.02, parent=r)
        self.box("tr", (W + 0.3, L, 0.14), (0, y0 + L / 2, FLOOR + H + 0.07), panel, 0.02, parent=self.top)
        for i in range(5):
            self.box("tl", (0.2, 3.0, 0.06), (0, y0 + 3 + i * 5.5, FLOOR + H - 0.05), self.wht, 0.01, parent=self.top)
        self.box("tb", (W, 0.14, H), (0, y0 + L, FLOOR + H / 2), panel, 0.02)
        for x in (-W / 2, W / 2):
            self.box("fr", (0.34, 0.3, H + 0.4), (x * 1.06, y0, FLOOR + H / 2), self.dark, 0.04)
            self.box("fl", (0.06, 0.06, H), (x * 1.06, y0 - 0.17, FLOOR + H / 2), self.yel, 0.01)
        self.box("fr", (W + 0.8, 0.3, 0.4), (0, y0, FLOOR + H + 0.2), self.dark, 0.04, parent=self.top)
        self.box("dock", (24, 9, FLOOR), (0, y0 - 4.6, FLOOR / 2), self.dark, 0.05)       # loading dock
        self.box("de", (24, 0.1, 0.1), (0, y0 - 0.12, FLOOR), self.yel, 0.02)
        # cargo: the first two walls move, the rest is one mesh
        rng = random.Random(7)
        mats = [C["kraft"], C["dkraft"], C["kraft"], C["white"]]
        self.boxes = []
        for i in range(COLS * ROWS * 2):
            r = S.empty(f"b{i}")
            m = mats[rng.randrange(4)]
            self.box("bx", (BW - 0.03, BD - 0.02, BH - 0.02), (0, 0, BH / 2), m, 0.03, parent=r)
            self.box("tp", (0.14, BD - 0.008, BH - 0.01), (0, 0, BH / 2), C["tape"], 0.003, parent=r)
            self.box("lb", (0.34, 0.012, 0.24), (0.27, -BD / 2 + 0.006, BH * 0.68), C["white"], 0.002, parent=r)
            det = [self.box("d", a, b, self.cy, 0.005, parent=r) for a, b in
                   (((BW, .03, .05), (0, -BD / 2 - 0.02, 0.04)), ((BW, .03, .05), (0, -BD / 2 - 0.02, BH - 0.04)),
                    ((.05, .03, BH), (-BW / 2 + 0.03, -BD / 2 - 0.02, BH / 2)), ((.05, .03, BH), (BW / 2 - 0.03, -BD / 2 - 0.02, BH / 2)))]
            self.boxes.append((r, det))
        self.rest = self.merged("rest", [((BW - 0.03, BD - 0.02, BH - 0.02), tuple(spot(i)[0] + Vector((0, 0, BH / 2))), mats[rng.randrange(4)])
                                         for i in range(COLS * ROWS * 2, COLS * ROWS * 13)])
        self.robot_parts()
        self.belt_parts()
        self.odd_load(C)
        self.person = Figure(self, "p", person=True)

    def robot_parts(self):
        rb = S.rounded_box
        b = self.base = S.empty("base")
        rb("bd", (2.5, 3.0, 0.75), 0.18, self.joint, parent=b, loc=(0, 0, 0.7))
        self.box("bl", (2.52, 2.6, 0.07), (0, 0, 0.55), self.cy, 0.02, parent=b)
        for x in (-1.0, 1.0):
            for y in (-1.1, 1.1):
                self.rod(0.34, 0.36, (x, y, 0.34), self.dark, b, "x")
        self.tur = S.empty("tur", parent=b)
        rb("tb", (1.5, 1.5, 0.5), 0.2, self.shell, parent=self.tur, loc=(0, 0, 1.3))
        rb("sh", (1.0, 1.0, 1.5), 0.25, self.shell, parent=self.tur, loc=(0, 0, 2.1))
        rb("mast", (0.4, 0.4, 3.6), 0.1, self.dark, parent=self.tur, loc=(-0.2, -0.75, 3.2))   # camera mast
        for z in (3.6, 4.7):
            rb("cam", (0.7, 0.34, 0.3), 0.08, self.shell, parent=self.tur, loc=(-0.2, -0.55, z))
            self.box("ln", (0.46, 0.04, 0.12), (-0.2, -0.36, z), self.cy, 0.01, parent=self.tur)
        self.a = self.arm(2.9, 2.9, 0.3)
        self.tool = S.empty("tool")                       # origin on the pad, +y is where the pad looks
        self.box("pad", (0.92, 0.16, 0.8), (0, -0.16, 0), self.dark, 0.04, parent=self.tool)
        self.box("pl", (0.94, 0.05, 0.05), (0, -0.16, 0.38), self.cy, 0.01, parent=self.tool)
        self.rod(0.16, 0.5, (0, -0.45, 0), self.steel, self.tool, "y")
        for x in (-0.3, 0, 0.3):
            for z in (-0.24, 0, 0.24):
                self.rod(0.1, 0.1, (x, -0.05, z), self.rubber, self.tool, "y", 18)

    def belt_parts(self):
        """Telescopic belt: a fixed part on the dock and an inner part that follows the robot."""
        self.tele = S.empty("tele")
        for name, w, z, L, y, par in (("o", 1.7, 0.95, 9.0, -3.4, None), ("i", 1.4, 1.12, 16.0, -8.0, self.tele)):
            Z = FLOOR + z
            self.box(name + "b", (w - 0.2, L, 0.12), (BELT_X, y, Z), self.belt, 0.03, parent=par)
            for s in (-1, 1):
                self.box(name + "s", (0.12, L, 0.42), (BELT_X + s * w / 2, y, Z - 0.08), self.blue if par else self.shell, 0.03, parent=par)
                self.box(name + "l", (0.03, L, 0.05), (BELT_X + s * (w / 2 + 0.07), y, Z), self.cy, 0.01, parent=par)
        for y in (-6.5, -1.0):
            self.box("leg", (1.4, 0.3, 0.8), (BELT_X, y, FLOOR + 0.4), self.dark, 0.04)
        self.box("il", (1.2, 0.3, 0.9), (BELT_X, -0.6, FLOOR + 0.45), self.dark, 0.04, parent=self.tele)
        self.nose = self.rod(0.12, 1.3, (BELT_X, 0.0, FLOOR + 1.08), self.steel, self.tele, "x")

    def odd_load(self, C):
        """What the robot leaves to people: bags, a barrel, loose tyres."""
        P = S.mat_plastic
        self.odd = S.empty("odd")
        sack, drum, tyre = P("sack", (0.62, 0.55, 0.42, 1), 0.9, 0.0), P("drum", (0.02, 0.2, 0.5, 1), 0.5, 0.0), P("tyre", (0.02, 0.02, 0.024, 1), 0.8, 0.0)
        for i, (x, y, z, r) in enumerate(((-1.9, 9.0, 0.3, 0.1), (-1.8, 9.1, 0.85, -0.12), (-1.95, 9.0, 1.4, 0.06), (-1.7, 8.9, 1.95, 0.2))):
            o = S.rounded_box("bag", (1.7, 1.1, 0.58), 0.24, sack, parent=self.odd, loc=(0, 0, 0))
            o.location, o.rotation_euler = (x, y, FLOOR + z), (0.03, 0.04 * (-1) ** i, r)
        self.rod(0.62, 1.9, (0.1, 9.3, FLOOR + 0.95), drum, self.odd, seg=40)
        for z in (0.1, 0.65, 1.25, 1.85):
            self.rod(0.65, 0.07, (0.1, 9.3, FLOOR + z), self.steel, self.odd, seg=40)
        import bpy
        for i, z in enumerate((0.26, 0.76, 1.26)):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.62, minor_radius=0.27, major_segments=48, minor_segments=16)
            o = S.obj_active()
            bpy.ops.object.shade_smooth()
            o.data.materials.append(tyre)
            o.parent, o.location = self.odd, (1.85 + 0.06 * (-1) ** i, 9.0, FLOOR + z)

    # ------------------------------------------------------------ animation
    def advance(self, ts):
        """How far robot and belt have moved in: one box depth when a whole wall is gone."""
        return kf(ts, [(CYCLE * 29.85, 0.0), (CYCLE * 30 + 1.0, BD + 0.02)])

    def tip(self, i, ts):
        """Pad position, yaw and pitch while box i is moved; u runs from 0 to 1."""
        u = ts / CYCLE - i
        adv = self.advance(ts)
        p, _ = spot(i)
        mid = Vector((0, 0, BH / 2))
        a = p + mid + Vector((0, -BD / 2 - 0.02, 0))
        out = a + Vector((0, -1.0, 0.12))
        near = a + Vector((0, -0.7, 0))
        # over the belt the pad looks to the right, the box hangs in front of it
        b = Vector((BELT_X - BD / 2 - 0.02, WALL - 5.4 + adv, FLOOR + 1.2 + BH / 2))
        b1 = b + Vector((-0.15, 0.2, 0.9))
        n, _ = spot(i + 1)
        nx = n + mid + Vector((0, -BD / 2 - 0.72, 0))
        pos = kf(u, [(0, near), (0.12, a), (0.2, a), (0.34, out), (0.56, b1), (0.68, b), (0.74, b), (0.82, b + Vector((-0.5, 0.2, 0.5))), (1.0, nx)])
        yaw = kf(u, [(0.3, 0.0), (0.56, -math.pi / 2), (0.76, -math.pi / 2), (0.97, 0.0)])
        return pos, yaw, u

    def rescue(self, ts):
        """The lost box: slips off, lies on the floor, is taken from the floor and laid on the belt."""
        s = ts - CYCLE * LOST
        p, _ = spot(LOST)
        drop = 1.75
        start, _, _ = self.tip(LOST, CYCLE * LOST + drop)
        rest = Vector((start.x + 0.35, start.y + BD / 2 - 0.2, FLOOR + 0.01))
        fz = start.z - BH / 2 - 10 * max(0.0, s - drop) ** 2
        t1 = drop + math.sqrt((start.z - BH / 2 - FLOOR) / 10)
        lie = rest + Vector((0, -BD / 2 - 0.02, BH / 2))
        belt = Vector((BELT_X - BD / 2 - 0.02, WALL - 5.4, FLOOR + 1.2 + BH / 2))
        pos = kf(s, [(drop, start), (drop + 0.5, start + Vector((0, -0.5, 0.1))), (drop + 1.3, lie + Vector((0, -0.8, 0.1))), (drop + 1.8, lie),
                     (drop + 2.1, lie), (drop + 2.7, lie + Vector((0, -0.4, 1.5))), (drop + 3.5, belt + Vector((-0.1, 0.2, 0.8))), (drop + 4.0, belt)])
        yaw = kf(s, [(drop + 2.3, 0.0), (drop + 3.5, -math.pi / 2)])
        if s < drop:
            return None
        if s < t1:
            box = Vector((rest.x - 0.35 * (1 - (s - drop) / (t1 - drop)), rest.y, max(FLOOR + 0.01, fz)))
            return pos, yaw, box, 0.0, 0.5 * (s - drop) / (t1 - drop)
        b = s - t1
        box = rest + Vector((0, 0, max(0.0, 1.8 * b - 10 * b * b)))
        tilt = 0.5 * max(0.0, 1 - b / 0.25)
        if s > drop + 1.95:
            return pos, yaw, None, yaw, 0.0
        return pos, yaw, box, 0.0, tilt

    def run(self, ts, shot):
        odd = shot == "odd"
        i = max(0, int(ts // CYCLE))
        adv = self.advance(ts)
        pos, yaw, u = self.tip(i, ts)
        res = self.rescue(ts) if shot == "fall" else None
        if res:
            pos, yaw = res[0], res[1]
        fwd = Vector((-math.sin(yaw), math.cos(yaw), 0))
        ry = WALL - 6.0 + adv
        for j, (r, det) in enumerate(self.boxes):
            p, w = spot(j)
            r.location, r.rotation_euler = p, (0, 0, 0)
            gone = False
            if j == i and res:
                if res[2] is not None:
                    r.location, r.rotation_euler = res[2], (res[4], 0.4 * res[4], res[3])
                else:
                    r.location, r.rotation_euler = pos + fwd * (BD / 2 + 0.02) - Vector((0, 0, BH / 2)), (0, 0, yaw)
            elif j == i and 0.16 < u < 0.71:
                r.location, r.rotation_euler = pos + fwd * (BD / 2 + 0.02) - Vector((0, 0, BH / 2)), (0, 0, yaw)
            elif j < i or (j == i and u >= 0.71):      # on the belt, on its way to the dock
                back = (ts - (j + 0.71) * CYCLE) * 1.9
                y = WALL - 5.4 + self.advance((j + 0.71) * CYCLE) - back
                r.location, r.rotation_euler = (BELT_X, y, FLOOR + (1.2 if y > -0.6 else 1.03)), (0, 0, -math.pi / 2)
                gone = y < -7.5 or (shot == "fall" and j == LOST)
            self.hide(r, gone or odd)
            seen = shot == "face" and w == 0 and j >= i and self.lt * 14 > (j - i)
            for o in det:
                o.hide_render = odd or gone or not (seen or (shot == "grip" and j == i))
        self.rest.hide_render = odd
        self.base.location = (RX, ry, FLOOR)
        self.tele.location = (0, WALL - 4.4 + adv, 0)
        self.tool.location, self.tool.rotation_euler = pos, (0, 0, yaw)
        base = Vector((RX, ry, FLOOR + SH))
        a = self.set_arm(self.a, base, pos - fwd * 0.72)
        self.tur.rotation_euler = (0, 0, a - math.pi / 2)
        self.hide(self.odd, not odd)
        self.hide(self.right, shot not in ("face", "nexo", "panel", "hero"))
        self.hide(self.top, shot not in ("face", "nexo", "panel"))
        self.hide(self.tele, odd)
        # a person clears the odd loads
        self.hide(self.person.root, not odd)
        if odd:
            s = math.sin(ts * 2.0)
            self.person.pose((-0.6, 6.0), 0.35, {-1: (-0.3, 0, 0), 1: (0.3, 0.1, 0)},
                             {-1: (-0.5, 1.0, 2.3 + 0.12 * s), 1: (0.5, 1.0, 2.3 + 0.12 * s)}, lean=0.12 + 0.03 * s)
            self.person.root.location.z += FLOOR
        for o in (self.base, self.tool, self.a["up"], self.a["fore"], *self.a["j"], *self.a["ring"]):
            self.hide(o, odd)

    def view(self, shot, k, ts, t):
        ry = WALL - 6.0 + self.advance(ts)
        if shot == "hero":
            return (0.9 - 0.3 * k, -4.6 + 1.6 * k, 9.2), (0.0, 9.0, 3.9), 30
        if shot == "face":
            return (2.3 - 0.4 * k, ry - 3.4 + 0.6 * k, 6.6), (-0.1, WALL, 4.5), 26
        if shot == "grip":
            return (3.3, WALL - 5.2 + 0.4 * k, 7.4), (-0.3, WALL - 0.4, 6.4), 30
        if shot == "belt":
            return (7.6 - 0.8 * k, ry - 4.6, 7.4), (0.6, ry + 1.6, 3.9), 32
        if shot == "fall":
            return (7.4 - 0.6 * k, ry - 1.6, 6.2), (0.1, ry + 4.0, 2.5), 28
        if shot == "follow":
            return (12.6 - 0.8 * k, ry - 5.4, 7.6), (0.0, ry + 1.4, 3.9), 32
        if shot == "over":
            return (9.6 - 1.4 * k, -3.6, 14.4), (0.2, 6.8, 2.6), 32
        if shot == "odd":
            return (4.6 - 0.8 * k, 0.2 + 0.3 * k, 6.0), (-0.3, 8.6, 2.5), 30
        return self.nexo_view(shot, k, t)

    def lamp_places(self, shot):
        for o, e in zip(self.lamps, (1.0, 0.7)):
            o.data.energy = self.lamp_power * e * (0.45 if shot in ("hero", "face") else 1)
        if shot in ("hero", "face", "nexo", "panel"):          # one lamp inside the trailer
            y = 10.5 if shot in ("nexo", "panel") else -4.5
            return (-3, -6, 7) if y > 0 else (0.3, y, 2.0), (3.5, y + 4, 1.5) if y > 0 else (-0.8, -6.5, 1.2)
        return super().lamp_places(shot)
