"""Original 3D spot welding robots on a car body, for scripts with `"scene": "welder"`.

Three sets share the floor: a car body with four robots and their C-shaped welding guns, a big cut-open view of one
weld (two copper tips, two steel sheets), and two copper tips on stands: a clean one and a worn one that gets trimmed.
The car body is a made-up shape. Scale of the car set: 2.4 units = 1 metre.
Shots: car | squeeze | current | why | hold | worn | trim | count | nexo | panel.
"""
import math

import bpy
from mathutils import Vector

import scene3d as S
from machine3d import MachineWorld, kf

Y0, Y1 = 4.0, 8.0                            # the two sides of the car body
SILL, RAIL = 1.42, 4.98                      # height of the two flanges that get welded
STEP, CYCLE, SPOTS = 0.22, 1.4, 8            # distance between welds, seconds a weld, welds before turning back
CUT, TIPS = ("current", "why", "hold"), ("worn", "trim")
SHEET, CZ = 0.42, 4.1                        # cut view: sheet thickness, height of the joint
ROBOTS = [(-2.3, -1), (0.7, -1), (-1.6, 1), (0.3, 1)]        # first weld x, side of the car


def arch(cx, r=0.98, z=1.7):
    return [(cx + r * math.cos(a), z + r * math.sin(a)) for a in (math.pi * i / 12 for i in range(13))]


OUTLINE = ([(-5.0, 2.3), (-5.05, 3.0), (-4.6, 3.3), (-3.1, 3.55), (-1.75, 4.85), (-0.6, 5.05), (1.5, 5.0), (2.6, 4.6), (3.9, 3.75),
            (4.95, 3.65), (5.1, 2.4), (4.9, 1.7)] + arch(3.5) + [(2.4, 1.35), (-2.4, 1.35)] + arch(-3.5) + [(-4.9, 1.7)])
DOORS = [[(-2.0, 1.8), (-2.05, 3.45), (-1.25, 4.5), (-0.5, 4.68), (0.0, 4.68), (0.0, 1.8)],
         [(0.4, 1.8), (0.4, 4.68), (1.4, 4.64), (2.2, 4.4), (2.95, 3.7), (2.5, 2.85), (2.0, 2.3), (1.95, 1.8)]]


class WelderWorld(MachineWorld):
    shots = {"car": (0.4, 1.0), "squeeze": (1.1, 0.3), "current": (0.0, 1.0), "why": (0.0, 1.0), "hold": (0.0, 1.0),
             "worn": (0.0, 1.0), "trim": (0.0, 1.0), "count": (6.0, 1.0), "nexo": (9.0, 1.0), "panel": (9.0, 1.0)}
    lamp_power = 2300

    # ------------------------------------------------------------ building
    def frame(self):
        self.copper = S.mat_plastic("copper", (0.72, 0.25, 0.09, 1), 0.38, 0.0)
        self.sheetm = S.mat_plastic("sheet", (0.42, 0.46, 0.53, 1), 0.45, 0.0)
        self.sheet2 = S.mat_plastic("sheet2", (0.27, 0.31, 0.39, 1), 0.45, 0.0)
        self.hot = [S.mat_emit(f"hot{i}", c, e) for i, (c, e) in
                    enumerate((((1.0, 0.1, 0.01, 1), 1.3), ((1.0, 0.33, 0.02, 1), 2.0), ((1.0, 0.75, 0.3, 1), 3.5)))]
        self.spotm = S.mat_emit("spot", (1.0, 0.5, 0.03, 1), 2.2)
        self.car, self.cut, self.tips = S.empty("car"), S.empty("cut"), S.empty("tips")
        self.build_car()
        self.build_robots()
        self.build_cut()
        self.build_tips()

    def plate(self, y):
        """One side of the car body: an outline with two door openings."""
        cu = bpy.data.curves.new("side", "CURVE")
        cu.dimensions, cu.fill_mode, cu.extrude, cu.bevel_depth = "2D", "BOTH", 0.06, 0.025
        for pts in (OUTLINE, *DOORS):
            sp = cu.splines.new("POLY")
            sp.points.add(len(pts) - 1)
            for p, (x, z) in zip(sp.points, pts):
                p.co = (x, z, 0, 1)
            sp.use_cyclic_u = True
        cu.materials.append(self.sheetm)
        o = self.link("side", cu, self.car, (0, y, 0))
        o.rotation_euler = (math.pi / 2, 0, 0)

    def build_car(self):
        c, w = self.car, Y1 - Y0
        mid = (Y0 + Y1) / 2
        for y in (Y0, Y1):
            self.plate(y)
        b = self.box
        b("roof", (2.7, w, 0.08), (0.25, mid, 5.02), self.sheetm, 0.03, c)
        b("floor", (9.2, w, 0.1), (0, mid, 1.5), self.sheet2, 0.03, c)
        for x, z, h in ((-3.1, 2.6, 1.7), (3.9, 2.8, 1.6), (-4.9, 2.4, 0.5), (4.95, 2.6, 0.9)):
            b("cross", (0.1, w, h), (x, mid, z), self.sheet2, 0.03, c)
        b("tunnel", (5.4, 0.8, 0.4), (0, mid, 1.75), self.sheet2, 0.08, c)
        for s, y in ((-1, Y0), (1, Y1)):         # the flanges where the guns work
            b("fs", (4.9, 0.36, 0.07), (0, y + s * 0.2, SILL), self.sheetm, 0.01, c)
            b("fr", (3.6, 0.32, 0.06), (0.1, y + s * 0.18, RAIL), self.sheetm, 0.01, c)
        for x in (-3.0, 0, 3.0):                 # skid and stands
            b("st", (0.4, 3.2, 0.25), (x, mid, 1.2), self.yel if x == 0 else self.dark, 0.05, c)
            for y in (mid - 1.2, mid + 1.2):
                b("sl", (0.3, 0.3, 1.1), (x, y, 0.55), self.blue, 0.04, c)
        b("rail", (30, 0.3, 0.2), (0, mid - 1.2, 0.1), self.steel, 0.03, c)
        b("rail", (30, 0.3, 0.2), (0, mid + 1.2, 0.1), self.steel, 0.03, c)
        dots = []                                # spot welds along every edge of the near side
        for pts, grow in ((OUTLINE, -0.15), (DOORS[0], 0.13), (DOORS[1], 0.13)):
            cx, cz = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
            for (x0, z0), (x1, z1) in zip(pts, pts[1:] + pts[:1]):
                d = math.hypot(x1 - x0, z1 - z0)
                nx, nz = (z1 - z0) / d, -(x1 - x0) / d
                if (nx * ((x0 + x1) / 2 - cx) + nz * ((z0 + z1) / 2 - cz)) < 0:
                    nx, nz = -nx, -nz
                n = max(1, round(d / 0.24))
                dots += [(x0 + (x1 - x0) * i / n + nx * grow, z0 + (z1 - z0) * i / n + nz * grow) for i in range(n)]
        dots.sort()
        self.dots = []                           # small groups that light up from front to back
        for i in range(0, len(dots), 4):
            parts = [((0.075, 0.03, 0.075), (x, Y0 - 0.1, z), self.spotm) for x, z in dots[i:i + 4]]
            self.dots.append(self.merged("dots", parts, c))
        self.row = [b("rd", (0.09, 0.09, 0.03), (ROBOTS[r][0] + i * STEP, Y0 - 0.28, SILL + 0.04), self.spotm, 0.01, c)
                    for r in (0, 1) for i in range(SPOTS)]

    def build_robots(self):
        c = self.car
        self.bots = []
        for x0, s in ROBOTS:
            base = Vector((x0 + (SPOTS - 1) * STEP / 2, Y0 - 5.2 if s < 0 else Y1 + 4.6, 2.3))
            for r, h, z, m in ((1.0, 0.3, 0.15, self.dark), (0.7, 1.4, 0.95, self.joint), (0.76, 0.1, 1.65, self.cy)):
                self.rod(r, h, (base.x, base.y, z), m, c, seg=48)
            tur = S.rounded_box("tur", (1.1, 1.1, 0.9), 0.25, self.shell, parent=c)
            tur.location = (base.x, base.y, 2.1)
            a = self.arm(2.75, 2.75, 0.29)
            for o in (a["up"], a["fore"], *a["j"], *a["ring"]):
                o.parent = c
            g = S.empty("gun", parent=c)         # the tips are at the origin, the gun reaches back along -y
            if s > 0:
                g.rotation_euler = (0, 0, math.pi)
            self.box("gb", (0.6, 0.7, 1.15), (0, -1.65, 0), self.blue, 0.1, g)
            self.box("gt", (0.64, 0.3, 0.12), (0, -1.65, 0.2), self.yel, 0.02, g)
            self.box("gl", (0.26, 1.7, 0.26), (0, -0.72, -0.78), self.steel, 0.05, g)
            self.rod(0.13, 0.42, (0, 0, -0.55), self.steel, g, seg=24)
            self.lathe2(g, -1, (0, 0, -0.04), 0.13)
            up = S.empty("gu", parent=g)
            self.box("ga", (0.26, 1.7, 0.26), (0, -0.72, 0.78), self.steel, 0.05, up)
            self.rod(0.13, 0.42, (0, 0, 0.55), self.steel, up, seg=24)
            self.lathe2(up, 1, (0, 0, 0.04), 0.13)
            for x in (-0.09, 0.09):              # water hoses
                self.rod(0.045, 1.5, (x, -0.75, 0.96), self.cy if x > 0 else self.rubber, up, "y", 12)
            flash = S.sphere("fl", 0.13, self.hot[2], segs=20)
            flash.parent = g
            sparks = [self.box("sk", (0.022, 0.022, 0.15), (0, 0, 0), self.hot[2 if i % 3 else 1], 0, g) for i in range(26)]
            self.bots.append((x0, s, base, tur, a, g, up, flash, sparks))

    def lathe2(self, parent, sign, loc, r):
        """Small round copper tip, pointing down (sign 1) or up (sign -1)."""
        prof = [(0, 0), (0.45 * r, 0), (0.8 * r, 0.25 * r), (r, 0.8 * r), (r, 2.6 * r), (0, 2.6 * r)]
        return self.turned([(a, b * sign) for a, b in prof], self.copper, parent, loc, 24)

    def turned(self, prof, mat, parent, loc=(0, 0, 0), seg=64, sweep=2 * math.pi):
        """Round part from a (radius, height) outline. sweep pi gives the half behind the cut."""
        full = sweep > 6.28
        n = seg if full else seg + 1
        v = [(r * math.cos(sweep * i / seg), r * math.sin(sweep * i / seg), z) for r, z in prof for i in range(n)]
        f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
             for j in range(len(prof) - 1) for i in range(seg)]
        me = bpy.data.meshes.new("turned")
        me.from_pydata(v, [], f)
        me.materials.append(mat)
        o = self.link("turned", me, parent, loc)
        me.polygons.foreach_set("use_smooth", [True] * len(f))
        o.modifiers.new("e", "EDGE_SPLIT").split_angle = math.radians(35)
        return o

    def face(self, prof, mat, parent, y=0.0):
        """Flat cut surface of a round part, in the plane of the cut."""
        v = [(s * r, y, z) for r, z in prof for s in (-1, 1)]
        me = bpy.data.meshes.new("face")
        me.from_pydata(v, [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(prof) - 1)])
        me.materials.append(mat)
        return self.link("face", me, parent)

    def build_cut(self):
        c = self.cut
        cutm = S.mat_plastic("cutface", (0.8, 0.24, 0.07, 1), 0.7, 0.0)
        water = S.mat_emit("water", (0.0, 0.32, 0.85, 1), 0.9)
        self.elec = []
        for s in (1, -1):
            e = S.empty("el", parent=c)
            prof = [(0.0, 0), (0.55, 0), (0.95, 0.3), (1.15, 0.9), (1.15, 5.5), (0.0, 5.5)]
            prof = [(r, z * s) for r, z in prof]
            self.turned(prof, self.copper, e, sweep=math.pi)
            self.face([(max(r, 0.001), z) for r, z in prof[1:-1]], cutm, e, -0.005)
            self.face([(r, z * s) for r, z in ((0.25, 0.85), (0.45, 1.0), (0.45, 5.5))], water, e, -0.02)
            self.face([(r, z * s) for r, z in ((0.13, 1.35), (0.13, 5.5))], self.steel, e, -0.03)
            drops = []
            for i in range(14):
                o = S.sphere("dp", 0.06, self.wht, segs=10)
                o.parent = e
                drops.append(o)
            self.elec.append((s, e, drops))
        self.plates = [self.box("sheet", (9.0, 3.0, SHEET - 0.02), (0, 1.5, CZ + s * SHEET / 2), m, 0.01, c)
                       for s, m in ((1, self.sheetm), (-1, self.sheet2))]
        self.nugget = []
        for i, (w, h, m) in enumerate(((0.95, 0.36, self.hot[0]), (0.78, 0.28, self.hot[1]), (0.55, 0.18, self.hot[2]))):
            o = S.sphere("ng", 1.0, m, segs=48)
            o.parent, o.location = c, (0, -0.01, CZ)
            self.nugget.append((o, w, h, 0.03 + 0.012 * i))
        self.solid = S.sphere("sd", 1.0, S.mat_plastic("solid", (0.62, 0.68, 0.76, 1), 0.4, 0.0), segs=48)
        self.solid.parent, self.solid.location, self.solid.scale = c, (0, -0.01, CZ), (0.8, 0.03, 0.29)
        self.flow = [self.box("cu", (0.09, 0.04, 0.42), (0, -0.09, 0), self.yel, 0.02, c) for _ in range(36)]
        for x in (-3.6, 3.6):
            self.box("vb", (0.7, 1.4, CZ - SHEET), (x, 1.6, (CZ - SHEET) / 2), self.dark, 0.06, c)

    def build_tips(self):
        c = self.tips
        clean = [(0, 2.0), (0.42, 1.98), (0.72, 1.8), (0.92, 1.35), (0.95, 0.9), (0.95, 0)]
        worn = [(0, 1.62), (0.7, 1.6), (1.02, 1.55), (1.14, 1.42), (1.08, 1.24), (0.95, 1.1), (0.95, 0)]
        dirty = S.mat_plastic("dirty", (0.11, 0.075, 0.06, 1), 0.85, 0.0)
        self.stand = []
        for i, x in enumerate((-1.75, 1.75)):
            r = S.empty("tr", loc=(x, 4.0, 1.7), parent=c)
            self.turned([(0, -1.7), (1.5, -1.7), (1.5, -1.45), (1.2, -1.35), (1.2, 0), (0, 0)], self.shell, r)
            self.turned([(1.21, -0.7), (1.23, -0.7), (1.23, -0.55), (1.21, -0.55)], self.red if i else self.cy, r)
            shapes = [self.turned(clean, self.copper, r)]
            self.turned([(0.96, 0.25), (1.0, 0.25), (1.0, 0.4), (0.96, 0.4)], self.steel, r)
            if i:
                w = S.empty("wr", parent=r)
                self.turned(worn, self.copper, w)
                self.turned([(0, 1.635), (0.62, 1.63), (0.8, 1.585), (0.8, 1.5)], dirty, w)
                for k in range(9):
                    a, q = k * 2.4, 0.3 + 0.08 * k
                    p = S.sphere("pit", 0.07 + 0.02 * (k % 3), self.steel if k % 2 else dirty, segs=12)
                    p.parent, p.location, p.scale = w, (q * math.cos(a), q * math.sin(a), 1.62 - 0.05 * (q > 0.75)), (1.4, 1, 0.45)
                shapes.append(w)
            self.stand.append((r, shapes))
        self.tool = S.empty("cutter", parent=c)
        self.turned([(0.35, 0.0), (1.5, 0.0), (1.6, 0.1), (1.6, 0.55), (1.5, 0.65), (0.35, 0.65), (0.35, 0.0)], self.blue, self.tool)
        self.turned([(1.61, 0.28), (1.63, 0.28), (1.63, 0.38), (1.61, 0.38)], self.cy, self.tool)
        self.turned([(0, 0.6), (0.4, 0.6), (0.4, 4.5), (0, 4.5)], self.steel, self.tool)
        for i in range(4):
            a = i * math.pi / 2
            self.box("bd", (0.85, 0.12, 0.35), (0.75 * math.cos(a), 0.75 * math.sin(a), -0.02), self.steel, 0.02, self.tool, (0, 0, a))
            self.box("by", (0.3, 0.3, 0.2), (1.6 * math.cos(a), 1.6 * math.sin(a), 0.33), self.yel, 0.04, self.tool, (0, 0, a))
        self.chips = [self.box("ch", (0.2, 0.05, 0.02), (0, 0, 0), self.copper, 0, c) for _ in range(46)]

    # ------------------------------------------------------------ animation
    def run(self, ts, shot):
        cut, tips = shot in CUT, shot in TIPS
        self.hide(self.cut, not cut)
        self.hide(self.tips, not tips)
        self.hide(self.car, cut or tips)
        if cut:
            self.run_cut(shot)
        elif tips:
            self.run_tips(shot)
        else:
            self.run_car(ts, shot)

    def run_car(self, ts, shot):
        for i, o in enumerate(self.dots):
            o.hide_render = shot == "car" and i / len(self.dots) > 0.1 + self.lt / 3.0
        done = [0, 0]
        for j, (x0, s, base, tur, a, g, up, flash, sparks) in enumerate(self.bots):
            q = ts / CYCLE + j * 0.27
            n, u = int(q), q - int(q)
            i = n % SPOTS
            nxt = (n + 1) % SPOTS
            if j < 2:
                done[j] = i + (u > 0.45)
            move = S.ease((u - 0.72) / 0.28)
            pos = i + (nxt - i) * move
            y, z = (Y0 - 0.28, SILL) if s < 0 else (Y1 + 0.26, RAIL)
            tip = Vector((x0 + pos * STEP, y, z))
            gap = kf(u, [(0.0, 0.34), (0.18, 0.0), (0.58, 0.0), (0.72, 0.34)])
            g.location, up.location = tip, (0, 0, gap)
            wrist = tip + Vector((0, s * 2.05, 0.0))
            tur.rotation_euler = (0, 0, self.set_arm(a, base, wrist))
            on = 0.24 < u < 0.46
            flash.hide_render = not on
            flash.scale = (1 + 0.25 * math.sin(ts * 60),) * 3
            for k, o in enumerate(sparks):
                age = (u - 0.24) * CYCLE - (k % 6) * 0.045
                o.hide_render = not 0 < age < 0.42
                if not o.hide_render:
                    b, v = k * 2.39996, 2.2 + 1.6 * ((k * 7) % 5) / 5
                    d = Vector((math.cos(b) * v, math.sin(b) * v - 0.6, 0.9 + 0.5 * (k % 4) - 6.0 * age))
                    o.location = Vector((d.x * age, d.y * age, (0.9 + 0.5 * (k % 4)) * age - 3.0 * age * age))
                    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        for i, o in enumerate(self.row):
            o.hide_render = shot != "count" and i % SPOTS >= done[i // SPOTS]

    def run_cut(self, shot):
        lt = self.lt
        if shot == "current":
            gap = 1.1 * (1 - S.ease(lt / 0.7))
            on, heat = lt > 0.9, S.ease((lt - 1.0) / 2.4)
        elif shot == "why":
            gap, on, heat = 0.0, True, 0.9 + 0.1 * math.sin(lt * 5)
        else:
            gap, on, heat = 0.0, lt < 0.25, 1.0
        for s, e, drops in self.elec:
            e.location = (0, 0, CZ + s * (SHEET + gap))
            for i, o in enumerate(drops):        # water: down the middle pipe, back up along the outside
                q = (i / len(drops) + lt * 0.5) % 1.0
                inner = q < 0.5
                x = 0.0 if inner else (0.29 if i % 2 else -0.29)
                z = 4.6 - 7.0 * q if inner else 1.1 + 7.0 * (q - 0.5)
                o.location = (x, -0.06, z * s)
        cool = S.ease((lt - 0.3) / 1.9) if shot == "hold" else 0.0
        for i, (o, w, h, d) in enumerate(self.nugget):
            g = max(0.0, min(1.0, heat * 1.5 - 0.25 * i)) * max(0.0, 1 - cool * (1.9 - 0.45 * (2 - i) * 0.9))
            o.hide_render = g < 0.02
            o.scale = (w * g, d, h * g)
        self.solid.hide_render = cool < 0.05
        for i, o in enumerate(self.flow):
            z = CZ + 4.6 - ((i // 2) * 0.51 + lt * 5.0) % 9.2
            o.hide_render = not on
            o.location = (-0.75 if i % 2 else 0.75, -0.09, z)
            if abs(z - CZ) < 1.3:                # squeezes together through the tip
                o.location.x *= 0.45 + 0.55 * abs(z - CZ) / 1.3

    def run_tips(self, shot):
        lt = self.lt
        trim = shot == "trim"
        r, (clean, worn) = self.stand[1][0], self.stand[1][1]
        down = kf(lt, [(0.0, 1.0), (0.6, 0.0), (2.4, 0.0), (3.0, 1.0)]) if trim else 1.0
        fresh = trim and lt > 1.5
        clean.hide_render = not fresh
        self.hide(worn, fresh)
        self.hide(self.tool, not trim)
        self.tool.location = r.location + Vector((0, 0, 1.75 + 1.9 * down))
        self.tool.rotation_euler = (0, 0, lt * 13)
        for i, o in enumerate(self.chips):
            age = lt - 0.7 - i * 0.036
            o.hide_render = not (trim and 0 < age < 1.3)
            if not o.hide_render:
                a, v = i * 2.4, 1.1 + 0.25 * (i % 4)
                d = 1.3 + v * age
                o.location = r.location + Vector((d * math.cos(a), d * math.sin(a), max(-1.68, 1.6 + 1.2 * age - 4.5 * age * age)))
                o.rotation_euler = (a + 6 * age, 3 * age, a)

    def lamp_places(self, shot):
        if shot in CUT:
            return (-6, -8, 4), (6, -8, 5)
        if shot in TIPS:
            return (-6, -6, 6), (6, -5, 5)
        if shot == "squeeze":
            return (-5, -5, 4), (5, -4, 5)
        return (-6, -9, 8), (8, -6, 8)

    def view(self, shot, k, ts, t):
        if shot == "car":
            return (-10.5 + 2.0 * k, -8.6 + 0.6 * k, 7.6 - 0.8 * k), (-0.9 + 0.5 * k, 4.6, 2.7), 32
        if shot == "squeeze":
            x = ROBOTS[0][0] + 0.3
            return (x - 3.7 + 0.6 * k, -0.2 + 0.3 * k, 3.2), (x + 0.1, 3.5, 1.6), 36
        if shot == "current":
            return (-1.6 + 1.4 * k, -10.4 + 1.2 * k, 5.0), (0, 0.4, 4.0)
        if shot == "why":
            return (0.9 - 0.7 * k, -8.0 + 0.8 * k, 4.8), (0, 0.4, 4.3)
        if shot == "hold":
            return (0.5 - 0.5 * k, -6.6 + 0.8 * k, 4.5), (0, 0.4, 4.0)
        if shot == "worn":
            return (-0.3 + 0.9 * k, -7.6 + 0.9 * k, 6.4), (0.05 + 0.15 * k, 4.0, 2.6)
        if shot == "trim":
            return (2.9 - 1.2 * k, -4.6 + 0.6 * k, 5.6), (1.5, 4.0, 3.0)
        if shot == "count":
            return (10.6 - 1.6 * k, -8.6 + 0.6 * k, 7.8), (0.6, 4.6, 3.9), 31
        return self.nexo_view(shot, k, t)
