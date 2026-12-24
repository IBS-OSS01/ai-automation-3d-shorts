"""Warehouse robots in 3D, for videos with `"scene": "robots"`. One hall, four kinds of robot:

    pallet shuttle rack -> lift -> AGV (automated pallet truck) -> AMRs that carry shelves to people
    -> a humanoid that moves totes from an AMR to a conveyor

plus a test floor (AGV and AMR meet a box in their way) and a line-up of all four. Generic designs: no maker's logo,
footage or exact product is copied. Scale: 2.4 units = 1 metre, real speeds are the makers' figures.

A beat with visual "machine" or "nexo" picks a camera with "shot" (see SHOTS); "at" and "rate" work as in hub3d.py.
Everything is a pure function of the simulation time, so frames can be rendered in any order.
"""
import math
import random

import bpy
from mathutils import Vector

import hub3d as H
import scene3d as S

M = 2.4                                         # one metre
COLS, LEVELS, DEEP = (-7.4, -3.7, 0.0, 3.7, 7.4), 3, 9
FRONT, LANE, LVL = 44.0, 2.15, 4.7              # rack front, pallet pitch in a lane, height of one level
CROSS, LIFT_X = FRONT - 2.2, 12.6               # rails in front of the lanes, pallet lift
V_SH = 1.5 * M                                  # shuttle with a pallet: 1.5 m/s
POD, ROWS = 2.75, (0.0, 9.0, 18.0)              # shelf pitch, rows of the shelf field (y)
STATION = 5.4                                   # where shelves stop in front of a person (x)
WALK, CHARGE = -44.0, -24.0                      # start of the walking picker's aisle, chargers (y)
HUM, TEST, SHOW = -36.0, -70.0, -112.0          # humanoid cell, test floor, line-up (y)

# shot: (simulation time at the start, speed, where Nexo stands or None)
SHOTS = {
    "hall": (4.0, 1.0, None), "over": (6.0, 1.0, None),
    "rack": (0.0, 0.8, None), "lane": (1.2, 0.8, None), "under": (2.9, 0.45, None), "cross": (6.2, 0.7, None),
    "lift": (10.0, 0.8, None), "aisle": (3.0, 0.9, None),
    "agvpick": (13.2, 0.8, None), "agv": (17.6, 0.8, None), "agvdrop": (25.5, 0.8, None),
    "podlift": (0.0, 0.7, None), "carry": (3.2, 0.8, None), "field": (0.0, 1.0, None), "station": (7.6, 0.7, None),
    "traffic": (5.0, 1.0, None),
    "totes": (0.0, 0.8, None), "grip": (0.4, 0.5, None), "walk": (2.4, 0.6, None), "place": (4.6, 0.6, None),
    "stop": (0.5, 0.8, None), "around": (1.4, 0.8, None), "both": (0.0, 0.9, None),
    "clear": (6.5, 0.9, None), "go": (16.4, 0.8, None), "walker": (0.0, 1.0, None), "steps": (3.0, 0.8, None),
    "charge": (0.0, 0.8, None), "charge2": (6.0, 0.8, None),
    "team": (0.0, 1.0, None), "team2": (0.0, 1.0, None),
    "nexo_team": (0.0, 1.0, (-9.6, SHOW - 6.0)), "nexo_rack": (0.0, 0.8, (-4.4, 34.5)),
    "nexo_field": (3.0, 0.9, (10.4, -8.0)), "nexo_hum": (0.0, 0.8, (-9.5, HUM - 7.5)),
}


def kf(t, keys):
    """Values at time t from [(time, (values...)), ...], eased between neighbours."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if t <= b:
            f = S.ease((t - a) / max(1e-6, b - a))
            return tuple(x + (y - x) * f for x, y in zip(va, vb))
    return keys[-1][1]


def rot(x, y, a):
    c, s = math.cos(a), math.sin(a)
    return x * c - y * s, x * s + y * c


class Figure:
    """A two-legged figure with two-bone arms and legs: the humanoid robot, or a person in a safety vest."""
    THIGH, SHIN, UPPER, FORE = 1.12, 1.1, 0.76, 0.74

    def __init__(self, w, name, person=False):
        P = S.mat_plastic
        if person:
            shell, dark = P(name + "v", (0.95, 0.5, 0.02, 1), 0.7, 0.0), P(name + "t", (0.03, 0.06, 0.16, 1), 0.8, 0.0)
            joint, skin = dark, P(name + "s", (0.42, 0.22, 0.13, 1), 0.6, 0.0)
        else:
            shell, dark = P(name + "w", (0.72, 0.76, 0.82, 1), 0.5, 0.0), P(name + "d", (0.03, 0.035, 0.05, 1), 0.5, 0.0)
            joint, skin = P(name + "j", (0.02, 0.16, 0.24, 1), 0.4, 0.0, 0.4), dark
        self.person = person
        self.root = S.empty(name)
        self.torso = S.empty(name + "to", parent=self.root)
        rb = S.rounded_box
        rb("hip", (0.72, 0.44, 0.36), 0.14, dark, parent=self.root, loc=(0, 0, 2.3))
        rb("waist", (0.46, 0.34, 0.5), 0.14, dark, parent=self.torso, loc=(0, 0, 0.28))
        rb("chest", (1.0, 0.56, 0.95), 0.2, shell, parent=self.torso, loc=(0, 0, 0.92))
        if person:
            for z in (0.72, 1.02):
                rb("strip", (1.02, 0.58, 0.07), 0.02, w.wht, segs=2, parent=self.torso, loc=(0, 0, z))
            S.sphere("head", 0.3, skin, (0, 0, 1.88), (0.92, 1, 1.12), self.torso, 24)
            S.sphere("cap", 0.33, P(name + "c", (0.75, 0.78, 0.82, 1), 0.5, 0.0), (0, -0.02, 2.0), (1, 1.05, 0.72), self.torso, 24)
        else:
            rb("cp", (0.5, 0.05, 0.2), 0.04, w.cy, segs=2, parent=self.torso, loc=(0, 0.28, 1.06))
            rb("pack", (0.7, 0.24, 0.7), 0.1, dark, parent=self.torso, loc=(0, -0.36, 0.95))
            rb("head", (0.5, 0.5, 0.5), 0.17, shell, parent=self.torso, loc=(0, 0.02, 1.88))
            rb("visor", (0.42, 0.08, 0.2), 0.04, dark, segs=3, parent=self.torso, loc=(0, 0.26, 1.9))
            for x in (-0.1, 0.1):
                rb("eye", (0.07, 0.03, 0.07), 0.01, w.cy, segs=2, parent=self.torso, loc=(x, 0.305, 1.9))
        S.sphere("neck", 0.15, dark, (0, 0, 1.5), (1, 1, 1.3), self.torso, 16)
        self.limbs = {}
        for s in (-1, 1):
            up = shell if not person else shell
            self.limbs["arm", s] = (self.bone(name, self.UPPER, 0.15, up), self.bone(name, self.FORE, 0.12, dark if not person else skin),
                                    S.sphere("el", 0.15, joint, parent=self.root, segs=16),
                                    rb("hand", (0.1, 0.24, 0.3), 0.04, dark if not person else skin, segs=3, parent=self.root),
                                    S.sphere("sh", 0.21, joint, parent=self.root, segs=16))
            self.limbs["leg", s] = (self.bone(name, self.THIGH, 0.19, dark), self.bone(name, self.SHIN, 0.15, shell if not person else dark),
                                    S.sphere("kn", 0.18, joint, parent=self.root, segs=16),
                                    rb("foot", (0.32, 0.72, 0.17), 0.07, dark, segs=3, parent=self.root), None)

    def bone(self, name, length, r, mat):
        """Rounded rod along its own z axis, centred."""
        return S.rounded_box(name + "b", (2 * r, 2 * r, length + r), r * 0.85, mat, segs=4, parent=self.root)

    def two_bone(self, key, a, b, l1, l2, bend):
        o1, o2, mid, end, cap = self.limbs[key]
        d = b - a
        L = min(d.length, (l1 + l2) * 0.999)
        u = d.normalized()
        b = a + u * L
        x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
        side = (bend - u * bend.dot(u)).normalized()
        k = a + u * x + side * math.sqrt(max(0.0, l1 * l1 - x * x))
        for o, p, q in ((o1, a, k), (o2, k, b)):
            o.location = (p + q) / 2
            o.rotation_euler = (q - p).to_track_quat("Z", "Y").to_euler()
        mid.location, end.location = k, b
        if cap:
            cap.location = a

    def pose(self, pos, yaw, feet, hands, lean=0.0, drop=0.0, turn=0.0):
        """feet and hands are points in the figure's own space: x to its left hand side (-1) / right (+1), y forward."""
        self.root.location, self.root.rotation_euler = (pos[0], pos[1], -drop), (0, 0, yaw)
        self.torso.location, self.torso.rotation_euler = (0, 0, 2.42), (-lean, 0, turn)
        for s in (-1, 1):
            f = Vector(feet[s]) + Vector((0, 0, drop + 0.2))
            self.two_bone(("leg", s), Vector((s * 0.24, 0, 2.28)), f, self.THIGH, self.SHIN, Vector((0, 1, 0)))
            foot = self.limbs["leg", s][3]
            foot.location = f + Vector((0, 0.12, -0.1))
            sh = Vector((0, 0, 2.42)) + Vector((s * 0.62, math.sin(lean) * 1.28, math.cos(lean) * 1.28))
            self.two_bone(("arm", s), sh, Vector(hands[s]), self.UPPER, self.FORE, Vector((s * 0.7, -0.5, -0.8)))

    @staticmethod
    def gait(s, stride=1.5, width=0.24, moving=1.0):
        """Feet for a body that has walked the distance s: planted half the time, then swinging forward."""
        out = {}
        for i, side in enumerate((-1, 1)):
            u = s / stride + 0.5 * i
            f = u - math.floor(u)
            fwd = (0.25 + S.ease((f - 0.5) / 0.5) - f) * stride
            lift = math.sin(math.pi * (f - 0.5) / 0.5) * 0.24 if f > 0.5 else 0.0
            out[side] = (side * width, fwd * moving, lift * moving)
        return out


class RobotWorld(H.HubWorld):
    # ------------------------------------------------------------ building
    def studio(self):
        self.stock = bpy.data.collections.new("stock")
        self.groups = {}
        bpy.context.scene.collection.children.link(self.stock)
        H.L.SorterWorld.studio(self)
        for col in self.stock.children:
            self.exclude(col)

    def make_cells(self):
        pass

    def make_parcels(self):
        pass

    def hall(self):
        P = S.mat_plastic
        bpy.ops.mesh.primitive_plane_add(size=600, location=(0, -20, 0))
        S.obj_active().data.materials.append(P("floor", (0.03, 0.038, 0.06, 1), rough=0.6, coat=0.0))
        self.orange = P("rackor", (0.62, 0.17, 0.01, 1), rough=0.55, coat=0.0)
        self.post = P("rackbl", (0.02, 0.10, 0.36, 1), rough=0.55, coat=0.0)
        self.wood = P("wood", (0.42, 0.25, 0.11, 1), rough=0.85, coat=0.0)
        self.shell = P("rshell", (0.72, 0.76, 0.82, 1), rough=0.55, coat=0.0)
        self.red = S.mat_emit("rred", (1.0, 0.05, 0.03, 1), 6)
        self.green = S.mat_emit("rgreen", (0.05, 1.0, 0.25, 1), 4)
        strip = S.mat_emit("strip", (0.75, 0.88, 1, 1), 7)
        self.roof = []
        for i in range(27):
            y = -128 + i * 7
            for x in (-18, -11, 11, 18):
                self.roof.append(self.box(f"strip{i}{x}", (0.25, 4.2, 0.1), (x, y, 17), strip))
            self.roof.append(self.box(f"beam{i}", (60, 0.3, 0.5), (0, y + 3, 18), self.dark))
        for x in (-27, 27):
            self.box(f"side{x}", (0.4, 210, 18), (x, -30, 9), self.dark)
        self.box("endwall", (54, 0.4, 18), (0, 70, 9), self.dark)
        self.wall_racks()
        self.lamps = []
        cols = ((1, .96, .92), (.85, .93, 1), (1, .97, .93), (.8, .9, 1))
        for i in range(14):
            x, y = (-6 if i % 2 == 0 else 7), -124 + i * 13.5
            bpy.ops.object.light_add(type="AREA", location=(x, y, 14.5))
            o = S.obj_active()
            o.data.energy, o.data.size, o.data.color = 7600, 9, cols[i % 4]
            o.rotation_euler = (Vector((0, y + 5, 1)) - Vector(o.location)).to_track_quat("-Z", "Y").to_euler()
            o.visible_glossy = False
            self.lamps.append(o)

    def frame(self):
        self.rack()
        self.trucks()
        self.pods()
        self.humanoid_cell()
        self.test_floor()
        self.lineup()
        self.aisle_walk()

    def wall_racks(self):
        """Ordinary pallet racking along the side walls, one bay is built and copied."""
        self.pallets()
        with self.collection("bay") as col:
            for y in (-3.3, 3.3):
                for x in (-1.1, 1.1):
                    self.box("wu", (0.18, 0.18, 13), (x, y, 6.5), self.post, 0.02)
            for l in range(1, 4):
                for x in (-1.1, 1.1):
                    self.box("wb", (0.12, 6.6, 0.26), (x, 0, l * 4.0 - 0.13), self.orange, 0.02)
        rng = random.Random(8)
        for i in range(29):
            y = -128 + i * 6.6
            for s in (-1, 1):
                self.instance(col, (s * 24.4, y, 0))
                for l in range(4):
                    for q in (-1.6, 1.6):
                        if rng.random() < 0.75:
                            self.instance(self.loads[rng.randrange(3)], (s * 24.4, y + q, l * 4.0), rot=math.pi / 2)

    # ---- pallets
    def pallets(self):
        C = self.carton_mats()
        self.loads = []
        for v, kinds in enumerate((("kraft",), ("white", "kraft"), ("dkraft", "teal"), ("hero",))):
            with self.collection(f"load{v}") as col:
                for i in range(5):
                    self.box("pd", (2.88, 0.3, 0.06), (0, -0.8 + i * 0.4, 0.33), self.wood, 0.01)
                for x in (-1.25, 0, 1.25):
                    self.box("pr", (0.26, 1.92, 0.24), (x, 0, 0.18), self.wood, 0.01)
                rng = random.Random(v)
                for lv in range(3 if v != 1 else 4):
                    h = 0.86 if v != 1 else 0.62
                    for ix in range(3):
                        for iy in range(2):
                            m = self.gold() if kinds[0] == "hero" else C[kinds[(ix + iy + lv) % len(kinds)]]
                            self.box("pc", (0.9, 0.9, h - 0.03), (-0.93 + ix * 0.93, -0.465 + iy * 0.93, 0.37 + h / 2 + lv * h), m, 0.025)
                            if rng.random() < 0.8:
                                self.box("pl", (0.3, 0.012, 0.2), (-0.8 + ix * 0.93, -0.925, 0.45 + h / 2 + lv * h), C["white"], 0.003)
            self.loads.append(col)

    def gold(self):
        if not hasattr(self, "_gold"):
            self._gold = S.mat_plastic("goldp", (1.0, 0.52, 0.01, 1), rough=0.5, coat=0.0)
        return self._gold

    # ---- pallet shuttle rack
    def level(self, l):
        return 0.5 + l * LVL

    def rack(self):
        rail = self.steel
        depth = DEEP * LANE + 0.6
        for i in range(len(COLS) + 1):
            x = COLS[0] - 1.85 + i * 3.7
            for j in range(6):
                self.box(f"up{i}{j}", (0.2, 0.2, LEVELS * LVL + 0.4), (x, FRONT + 0.1 + j * depth / 5, (LEVELS * LVL + 0.4) / 2), self.post, 0.02)
        W = COLS[-1] - COLS[0] + 3.9
        for l in range(LEVELS):
            z = self.level(l)
            for j in range(6):
                self.box(f"bm{l}{j}", (W, 0.14, 0.3), (0, FRONT + 0.1 + j * depth / 5, z - 0.2), self.orange, 0.02)
            for x in COLS:
                for s in (-1, 1):  # the shuttle runs on the inner step, pallets rest on the top edge
                    self.box("lr", (0.34, depth, 0.07), (x + s * 1.38, FRONT + depth / 2, z), rail, 0.01)
                    self.box("lt", (0.1, depth, 0.56), (x + s * 1.5, FRONT + depth / 2, z + 0.28), rail, 0.01)
            for dy in (-1.0, 1.0):  # cross rails in front of the lanes, they reach the lift
                self.box("cr", (LIFT_X - COLS[0] + 1.6, 0.2, 0.12), ((LIFT_X + COLS[0]) / 2, CROSS + dy, z), rail, 0.01)
            if l:
                self.box("cb", (LIFT_X - COLS[0] + 3, 0.16, 0.24), ((LIFT_X + COLS[0]) / 2, CROSS - 1.3, z - 0.22), self.orange, 0.02)
        for i in range(5):
            x = COLS[0] - 1.6 + i * 4.6
            self.box(f"cu{i}", (0.18, 0.18, LEVELS * LVL - 3.9), (x, CROSS - 1.35, (LEVELS * LVL - 3.9) / 2), self.post, 0.02)
        # lift: four posts and a platform
        for sx in (-1, 1):
            for sy in (-1, 1):
                self.box("lp", (0.2, 0.2, LEVELS * LVL + 1.5), (LIFT_X + sx * 1.8, CROSS + sy * 1.45, (LEVELS * LVL + 1.5) / 2), self.dark, 0.03)
                self.box("ll", (0.05, 0.05, LEVELS * LVL + 1.3), (LIFT_X + sx * 1.8, CROSS + sy * 1.58, (LEVELS * LVL + 1.5) / 2), self.cy, 0.01)
        self.box("lh", (3.9, 3.2, 0.3), (LIFT_X, CROSS, LEVELS * LVL + 1.5), self.dark, 0.05)
        self.plat = S.empty("plat")
        self.box("pf", (3.2, 2.5, 0.12), (0, 0, -0.06), self.steel, 0.02, parent=self.plat)
        for s in (-1, 1):
            self.box("pfe", (3.2, 0.06, 0.1), (0, s * 1.25, -0.03), self.yel, 0.01, parent=self.plat)
        # roller conveyor from the lift to the pick-up point
        for i in range(14):
            self.box("ro", (2.9, 0.22, 0.22), (LIFT_X, CROSS - 1.9 - i * 0.42, 0.42), self.steel, 0.1)
        for s in (-1, 1):
            self.box("rs", (0.14, 6.0, 0.4), (LIFT_X + s * 1.6, CROSS - 4.6, 0.36), self.blue, 0.03)
        # stored pallets
        rng = random.Random(12)
        self.stock_items = {}
        for l in range(LEVELS):
            for c, x in enumerate(COLS):
                empty = (4 if (l, c) == (1, 2) else rng.choice((0, 0, 1, 2, 3)))
                for d in range(empty, DEEP):
                    hero = (l, c, d) == (1, 2, 4)
                    o = self.instance(self.loads[3 if hero else rng.randrange(3)], (x, self.depth(d), self.level(l) + 0.56))
                    self.stock_items[l, c, d] = o
        self.hero = self.stock_items[1, 2, 4]
        with self.collection("shuttle") as col:
            self.shuttle_parts()
        self.shuttles = [self.instance(col, (0, 0, 0)) for _ in range(LEVELS)]
        self.sh_col = col
        self.moving = self.instance(self.loads[1], (0, 0, 0))  # a pallet on the top level's shuttle

    def shuttle_parts(self):
        self.box("sb", (2.42, 1.75, 0.3), (0, 0, 0.24), self.shell, 0.06)
        self.box("sd", (2.1, 1.3, 0.05), (0, 0, 0.41), self.dark, 0.02)
        for s in (-1, 1):
            self.box("sl", (2.3, 0.05, 0.08), (0, s * 0.88, 0.26), self.cy, 0.01)
            self.box("sp", (0.3, 1.45, 0.05), (s * 0.85, 0, 0.44), self.yel, 0.01)
            for q in (-0.6, 0.6):
                self.box("sw", (0.12, 0.3, 0.3), (s * 1.22, q, 0.17), self.belt, 0.1)
                self.box("sw2", (0.3, 0.12, 0.3), (q * 1.3, s * 0.86, 0.17), self.belt, 0.1)
        self.box("se", (0.5, 0.04, 0.12), (0, -0.9, 0.27), self.red, 0.01)

    @staticmethod
    def depth(d):
        return FRONT + 1.3 + d * LANE

    # hero cycle, 34 s: lane -> cross rail -> lift -> down -> roller conveyor -> AGV -> shelves
    def hero_cycle(self, ts):
        t = ts % 34.0
        z = self.level(1)
        deep = self.depth(4)
        sx, sy, up = kf(t, [(0, (0, CROSS, 0)), (3.0, (0, deep, 0)), (3.7, (0, deep, 1)), (6.9, (0, CROSS, 1)),
                            (7.4, (0, CROSS, 1)), (10.6, (LIFT_X, CROSS, 1)), (11.2, (LIFT_X, CROSS, 0)),
                            (14.4, (0, CROSS, 0)), (34, (0, CROSS, 0))])
        # the pallet
        if t < 3.7:
            p = (0, deep, z + 0.56 + 0.1 * up)
        elif t < 10.6:
            p = (sx, sy, z + 0.66)
        else:
            lz = kf(t, [(10.6, (z + 0.66,)), (11.3, (z + 0.56,)), (13.6, (0.56,)), (34, (0.56,))])[0]
            y = kf(t, [(13.6, (CROSS,)), (16.4, (CROSS - 6.2,)), (34, (CROSS - 6.2,))])[0]
            p = (LIFT_X, y, lz)
        # the shuttle leaves the lift before the platform goes down
        plat = kf(t, [(0, (0.5,)), (2.0, (0.5,)), (6.0, (z + 0.5,)), (11.3, (z + 0.5,)), (13.6, (0.5,)), (34, (0.5,))])[0]
        return (sx, sy, z), p, plat, t

    # ---- AGV: an automated pallet truck
    def trucks(self):
        with self.collection("agv") as col:
            self.box("ab", (2.3, 2.3, 2.5), (0, 1.75, 1.5), self.shell, 0.22)
            self.box("abl", (2.36, 2.36, 0.5), (0, 1.75, 0.5), self.dark, 0.12)
            self.box("abt", (2.0, 1.6, 0.5), (0, 1.6, 2.9), self.dark, 0.14)
            self.box("ac", (2.38, 0.06, 0.12), (0, 2.92, 0.95), self.cy, 0.02)
            for s in (-1, 1):
                self.box("acs", (0.05, 2.2, 0.1), (s * 1.17, 1.75, 0.95), self.cy, 0.02)
                self.box("am", (0.24, 0.34, 6.0), (s * 0.8, 0.35, 3.1), self.dark, 0.03)
                self.box("ay", (0.5, 0.4, 0.34), (s * 0.95, 2.9, 0.4), self.yel, 0.08)
                self.box("al", (0.3, 2.3, 0.26), (s * 1.0, -0.8, 0.16), self.dark, 0.05)
            self.box("amt", (1.84, 0.3, 0.24), (0, 0.35, 6.05), self.dark, 0.03)
            self.box("apole", (0.12, 0.12, 1.0), (0, 1.5, 3.5), self.dark, 0.02)
            self.box("alas", (0.46, 0.46, 0.4), (0, 1.5, 4.15), self.dark, 0.12)
            self.box("alasl", (0.5, 0.5, 0.08), (0, 1.5, 4.15), self.red, 0.02)
            self.box("alogo", (1.2, 0.03, 0.5), (0, 2.91, 1.9), self.blue, 0.05)
        self.agv_col = col
        with self.collection("fork") as fk:
            self.box("fc", (1.9, 0.14, 0.9), (0, 0.1, 0.55), self.dark, 0.04)
            for s in (-1, 1):
                self.box("ff", (0.34, 2.2, 0.12), (s * 0.62, -1.05, 0.14), self.steel, 0.04)
        self.fork_col = fk
        self.agv, self.fork = self.instance(col, (0, 0, 0)), self.instance(fk, (0, 0, 0))
        for i in range(24):  # planned route, drawn on the floor
            self.box("rt", (0.12, 1.1, 0.015), (16.4, 27 - i * 1.7, 0.012), self.cy, 0.003)
        for s in (-1, 1):  # drop-off place
            self.box("dz", (3.4, 0.1, 0.02), (9.6, -14 + s * 1.7, 0.012), self.yel, 0.003)
        for y in (-12, 4, 20, 34):  # reflectors for the laser
            self.box("rf", (0.1, 0.1, 5), (20.5, y, 2.5), self.steel)
            self.box("rfl", (0.16, 0.16, 1.2), (20.5, y, 4.4), self.wht, 0.02)

    PICK = CROSS - 6.2

    def agv_state(self, ts):
        """x, y, yaw, fork height, loaded. The truck's own +y is forward; its forks point backwards."""
        t = ts % 34.0
        P, pi = self.PICK, math.pi
        x, y, a, f = kf(t, [(0, (16.4, -2, 0, 0)), (6.5, (16.4, 24, 0, 0)), (9.5, (LIFT_X, 27, pi, 0)), (13.5, (LIFT_X, 27.5, pi, 0.40)),
                            (16.8, (LIFT_X, P - 1.55, pi, 0.40)), (17.6, (LIFT_X, P - 1.55, pi, 0.62)), (20.0, (LIFT_X + 0.6, 27, pi, 0.62)),
                            (22.0, (16.4, 21, pi, 0.62)), (26.5, (16.4, -9, pi, 0.62)), (28.6, (16.6, -14, pi * 1.5, 0.62)),
                            (30.8, (11.25, -14, pi * 1.5, 0.62)), (31.4, (11.25, -14, pi * 1.5, 0.0)), (33.0, (16.4, -14, pi * 1.5, 0.0)),
                            (34, (16.4, -13, pi * 2, 0.0))])
        return x, y, a, f, 17.2 < t < 31.2, t

    def place_agv(self, body, fork, x, y, a, f):
        body.location, body.rotation_euler = (x, y, 0), (0, 0, a)
        fork.location, fork.rotation_euler = (x, y, f), (0, 0, a)

    # ---- AMRs that carry shelves
    def amr_parts(self, top=True):
        self.box("rb", (2.0, 2.62, 0.42), (0, 0, 0.36), self.shell, 0.16)
        self.box("rk", (2.06, 2.68, 0.16), (0, 0, 0.24), self.dark, 0.08)
        self.box("rl", (2.08, 2.7, 0.05), (0, 0, 0.36), self.cy, 0.02)
        self.box("re", (1.1, 0.06, 0.12), (0, 1.33, 0.44), self.dark, 0.02)
        if top:
            bpy.ops.mesh.primitive_cylinder_add(radius=0.74, depth=0.08, location=(0, 0, 0.6), vertices=40)
            S.obj_active().data.materials.append(self.dark)
            bpy.ops.mesh.primitive_cylinder_add(radius=0.5, depth=0.085, location=(0, 0, 0.605), vertices=40)
            S.obj_active().data.materials.append(self.yel)

    def pods(self):
        C = self.carton_mats()
        with self.collection("amr") as self.amr_col:
            self.amr_parts()
        self.pod_cols = []
        frame = S.mat_plastic("podf", (0.55, 0.6, 0.68, 1), rough=0.5, coat=0.0, metal=0.3)
        for v in range(3):
            rng = random.Random(40 + v)
            with self.collection(f"pod{v}") as col:
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        self.box("pp", (0.12, 0.12, 5.2), (sx * 1.1, sy * 1.1, 2.6), frame, 0.01)
                for l in range(5):
                    z = 0.95 + l * 0.98
                    self.box("ps", (2.32, 2.32, 0.07), (0, 0, z), frame, 0.01)
                    if l == 4:
                        continue
                    for sy in (-1, 1):
                        x = -1.0
                        while x < 0.8:
                            w = rng.choice((0.42, 0.5, 0.66))
                            if rng.random() < 0.88:
                                h = rng.uniform(0.45, 0.8)
                                m = C[rng.choice(("kraft", "kraft", "dkraft", "white", "teal", "pink"))]
                                self.box("pi", (min(w, 1.02 - x) - 0.05, 0.95, h), (x + w / 2, sy * 0.53, z + 0.04 + h / 2), m, 0.02)
                            x += w
            self.pod_cols.append(col)
        # shelf field: three double rows, codes on the floor, one robot per row
        rng = random.Random(3)
        self.pod_items = {}
        for r, y in enumerate(ROWS):
            for c in range(7):
                for q in (0, 1):
                    x = -19.0 + c * POD
                    self.pod_items[r, c, q] = self.instance(self.pod_cols[rng.randrange(3)], (x, y + q * POD, 0), rot=rng.choice((0, math.pi)))
        for i in range(10):
            for j in range(11):
                self.box("qr", (0.3, 0.3, 0.012), (-19.0 + i * POD, -3.0 + j * POD, 0.008), self.wht, 0.002)
                self.box("qr2", (0.16, 0.16, 0.014), (-19.0 + i * POD, -3.0 + j * POD, 0.009), self.dark, 0.002)
        self.amrs = [self.instance(self.amr_col, (0, 0, 0)) for _ in ROWS]
        self.people = []
        for r, y in enumerate(ROWS):
            yy = y - POD
            for s in (-1, 1):
                self.box("sz", (3.2, 0.1, 0.02), (STATION, yy + s * 1.6, 0.012), self.green, 0.003)
            self.box("tb", (1.5, 2.6, 0.12), (STATION + 4.6, yy, 2.0), self.steel, 0.03)
            for sy in (-1, 1):
                self.box("tl", (1.2, 0.12, 1.95), (STATION + 4.6, yy + sy * 1.1, 1.0), self.dark, 0.02)
                self.tote(f"st{r}{sy}", (STATION + 4.6, yy + sy * 0.65, 2.07))
            self.people.append(Figure(self, f"person{r}", person=True))

    def tote(self, name, loc, col=None):
        """Open plastic box with a little stock in it."""
        if not hasattr(self, "tote_col"):
            C = self.carton_mats()
            body = S.mat_plastic("totem", (0.02, 0.2, 0.62, 1), rough=0.5, coat=0.0)
            with self.collection("tote") as self.tote_col:
                self.box("t0", (1.35, 0.95, 0.06), (0, 0, 0.03), body, 0.01)
                for s in (-1, 1):
                    self.box("t1", (0.06, 0.95, 0.68), (s * 0.66, 0, 0.36), body, 0.02)
                    self.box("t2", (1.35, 0.06, 0.68), (0, s * 0.46, 0.36), body, 0.02)
                    self.box("t3", (0.12, 1.05, 0.08), (s * 0.69, 0, 0.68), body, 0.02)
                for i, m in enumerate(("kraft", "white", "teal")):
                    self.box("ti", (0.36, 0.7, 0.46), (-0.42 + i * 0.42, 0, 0.3), C[m], 0.02)
        return self.instance(self.tote_col, loc)

    def amr_state(self, r, ts):
        """Robot r: under the shelf, lift, out into its aisle, to the person, wait, back, set down. 24 s."""
        t = (ts + r * 5.2) % 24.0
        c = (5, 3, 4)[r]
        hx, hy = -19.0 + c * POD, ROWS[r]
        ay = hy - POD
        free = hx + POD
        x, y, up, a = kf(t, [(0, (free, hy, 0, 0)), (1.6, (hx, hy, 0, 0)), (2.4, (hx, hy, 1, 0)), (4.0, (hx, ay, 1, 0)),
                             (8.6, (STATION, ay, 1, 0)), (15.0, (STATION, ay, 1, 0)), (19.6, (hx, ay, 1, 0)), (21.2, (hx, hy, 1, 0)),
                             (22.0, (hx, hy, 0, 0)), (24.0, (free, hy, 0, 0))])
        side = math.pi / 2 if (t < 2.4 or 4.0 < t < 19.6 or t > 22.0) else 0.0
        return x, y, up, side, c, t

    # ---- humanoid: totes from an AMR to a conveyor
    def humanoid_cell(self):
        self.human = Figure(self, "humanoid")
        with self.collection("amrt") as col:  # AMR with a rack for totes
            self.amr_parts(False)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    self.box("hp", (0.1, 0.1, 2.5), (sx * 0.9, sy * 1.2, 1.8), self.steel, 0.01)
            for z in (1.35, 2.55):
                self.box("hs", (1.95, 2.6, 0.08), (0, 0, z), self.steel, 0.01)
                self.box("hl", (2.0, 0.05, 0.08), (0, 1.3, z), self.cy, 0.01)
        self.tote_amr_col = col
        self.tamr = self.instance(col, (0, 0, 0))
        self.tamr_totes = [self.tote(f"ta{i}", (0, 0, 0)) for i in range(4)]
        self.hand_tote = self.tote("ht", (0, 0, 0))
        x = 4.6
        for i in range(44):  # roller conveyor along y
            self.box("cvr", (1.75, 0.2, 0.2), (x, HUM - 9.5 + i * 0.44, 2.2), self.steel, 0.09)
        for s in (-1, 1):
            self.box("cvs", (0.12, 19.4, 0.42), (x + s * 0.95, HUM, 2.16), self.blue, 0.03)
            self.box("cve", (0.05, 19.4, 0.05), (x + s * 0.98, HUM, 2.4), self.cy, 0.01)
            for i in range(5):
                self.box("cvl", (0.14, 0.14, 2.0), (x + s * 0.9, HUM - 9 + i * 4.5, 1.0), self.dark, 0.02)
        self.conv_totes = [self.tote(f"ct{i}", (0, 0, 0)) for i in range(4)]
        for y0, y1 in ((-5.2, -5.2), (5.2, 5.2)):  # marked work cell
            self.box("wc", (11.5, 0.12, 0.02), (0.6, HUM + y0, 0.012), self.yel, 0.003)
        for s in (-5.2, 6.4):
            self.box("wd", (0.12, 10.4, 0.02), (s, HUM, 0.012), self.yel, 0.003)

    CYC = 9.0
    PX, CX = -1.55, 2.62   # where the humanoid stands at the AMR rack and at the conveyor

    def run_humanoid(self, ts):
        T = self.CYC
        n, t = math.floor(ts / T), ts % T
        # body: grip at the rack, turn and walk to the conveyor, put down, walk back
        x, a = kf(t, [(0, (self.PX, math.pi / 2)), (1.7, (self.PX, math.pi / 2)), (2.6, (self.PX + 0.4, 0.0)), (4.6, (self.CX, -math.pi / 2)),
                      (6.2, (self.CX, -math.pi / 2)), (7.0, (self.CX - 0.4, 0.0)), (T, (self.PX, math.pi / 2))])
        going = kf(t, [(1.7, (0,)), (2.1, (1,)), (4.3, (1,)), (4.7, (0,)), (6.2, (0,)), (6.6, (1,)), (8.7, (1,)), (T, (0,))])[0]
        feet = Figure.gait(1.25 * (abs(x - self.PX) + 1.6 * (S.ease((t - 1.7) / 2.9))) if t < 5.4 else 1.25 * (abs(x - self.CX) + 1.6 * S.ease((t - 6.2) / 2.8)),
                           1.35, moving=going)
        # tote: on the rack (z 2.6), held in front of the chest, on the conveyor (z 2.32)
        hold = kf(t, [(0, (1.62, 2.63)), (0.9, (1.62, 2.63)), (1.3, (1.55, 3.0)), (1.9, (0.98, 2.85)), (4.7, (0.98, 2.85)),
                      (5.3, (1.62, 2.72)), (5.7, (1.7, 2.34)), (T, (1.7, 2.34))])
        fx, fy = rot(0, hold[0], a)
        carried = 0.9 <= t < 5.8
        tote = (x + fx, HUM + fy, hold[1])
        if carried:
            hands = {s: (s * 0.72, hold[0], hold[1] + 0.4) for s in (-1, 1)}
        else:
            swing = 0.25 * going
            rest = {s: (s * 0.72, 0.42 + swing * math.sin(t * 5 + s), 2.35) for s in (-1, 1)}
            if t < 0.9:
                r = S.ease(t / 0.9)
                goal = (1.62, 3.03)
            else:
                r = 1 - S.ease((t - 5.8) / 0.7)
                goal = (1.7, 2.74)
            hands = {s: tuple(p + (q - p) * r for p, q in zip(rest[s], (s * 0.72, goal[0], goal[1]))) for s in (-1, 1)}
        reach = kf(t, [(0, (0.12,)), (0.9, (0.3,)), (1.9, (0.0,)), (4.6, (0.0,)), (5.6, (0.32,)), (6.6, (0.05,)), (T, (0.12,))])[0]
        drop = -0.06 + 0.05 * abs(math.sin(t * 4)) * going + 0.25 * reach
        self.human.pose((x, HUM), a, feet, hands, lean=reach, drop=drop)
        # totes
        self.hand_tote.location, self.hand_tote.rotation_euler = tote, (0, 0, a)
        self.hand_tote.hide_render = not carried
        ry = 0.0
        self.tamr.location = (self.PX - 1.62 - 0.55, HUM + ry, 0)
        for i, o in enumerate(self.tamr_totes):  # rack totes are turned like the one in the hands
            o.location = (self.PX - 1.62, HUM, 2.63) if i == 0 else (self.PX - 1.62 - 0.1, HUM + (0, -0.7, 0.7, 0)[i], 1.43)
            o.rotation_euler = (0, 0, math.pi / 2)
            o.hide_render = (i == 0 and 0.9 <= t < 7.6) or i == 3
        for i, o in enumerate(self.conv_totes):
            s = ts - (i - 2) * T - 5.8 - math.floor((ts - 5.8) / T) * T
            s = (ts - 5.8) - (math.floor((ts - 5.8) / T) - i) * T
            o.location = (4.32, HUM + 0.55 * max(0.0, s - 0.6) * 1.6, 2.34)
            o.rotation_euler = (0, 0, math.pi / 2)
            o.hide_render = o.location.y > HUM + 9.3

    # ---- test floor: a box in the way
    def test_floor(self):
        y0 = TEST
        for i in range(30):
            self.box("tr", (0.14, 0.7, 0.016), (-4.6, y0 - 15 + i, 0.012), self.cy, 0.003)
        C = self.carton_mats()
        self.blocks = []
        for x in (-4.6, 4.6):
            e = S.empty("block", loc=(x, y0 + 4, 0))
            self.box("ob", (1.3, 1.1, 1.1), (0, 0, 0.55), C["kraft"], 0.03, parent=e)
            self.box("obt", (0.2, 1.11, 1.11), (0, 0, 0.55), C["tape"], 0.005, parent=e)
            self.blocks.append(e)
        self.helper = Figure(self, "helper", person=True)
        self.t_agv, self.t_fork = self.instance(self.agv_col, (0, 0, 0)), self.instance(self.fork_col, (0, 0, 0))
        self.t_load = self.instance(self.loads[1], (0, 0, 0))
        self.t_amr = self.instance(self.amr_col, (0, 0, 0))
        self.t_pod = self.instance(self.pod_cols[0], (0, 0, 0))
        self.beam = S.empty("beam")  # warning field in front of the AGV
        for i in range(5):
            self.box("bw", (2.4, 0.12, 0.016), (0, i * 0.55, 0.014), self.red, 0.004, parent=self.beam)
        self.dots = [self.box("pd", (0.26, 0.5, 0.016), (0, 0, 0.012), self.green, 0.004) for _ in range(26)]
        for i, o in enumerate(self.dots):
            y = y0 - 13 + i * 1.15
            o.location, o.rotation_euler = (4.6 + self.bypass(y), y, 0.012), (0, 0, -self.slope(y))

    @staticmethod
    def bypass(y):
        return 3.7 * math.exp(-((y - TEST - 4) / 4.2) ** 4)

    def slope(self, y):
        return math.atan((self.bypass(y + 0.05) - self.bypass(y - 0.05)) / 0.1)

    def run_test(self, ts):
        t = ts % 28.0
        y = kf(t, [(0, (TEST - 13,)), (4.2, (TEST - 2.9,)), (17.0, (TEST - 2.9,)), (24, (TEST + 14,)), (28, (TEST + 16,))])[0]
        # a person comes, takes the box away and the AGV goes on
        by = TEST + 4
        hx = kf(t, [(0, (-16.0,)), (7.0, (-16.0,)), (11.0, (-6.7,)), (13.4, (-6.7,)), (17.4, (-16.0,)), (28, (-16.0,))])[0]
        ha = kf(t, [(0, (-math.pi / 2,)), (13.2, (-math.pi / 2,)), (14.0, (math.pi / 2,)), (28, (math.pi / 2,))])[0]
        go = kf(t, [(7.0, (0,)), (7.4, (1,)), (10.6, (1,)), (11.0, (0,)), (13.2, (0,)), (13.7, (1,)), (17.0, (1,)), (17.4, (0,))])[0]
        bend = kf(t, [(10.8, (0,)), (11.8, (1,)), (12.1, (1,)), (13.1, (0,))])[0]
        up = kf(t, [(12.0, (0,)), (13.1, (1,)), (28, (1,))])[0]
        held = t > 12.0
        bz = 1.9 * up
        fwd = kf(t, [(12.0, (2.1,)), (13.1, (1.05,)), (28, (1.05,))])[0]
        grip = (0.66, fwd if held else 0.4 + 1.7 * bend, bz + 0.7 if held else 2.2 - 1.5 * bend)
        self.helper.pose((hx, by), ha, Figure.gait(abs(hx + 16) + 1.5 * (t > 13.2), 1.7, moving=go),
                         {q: (q * grip[0], grip[1], grip[2]) for q in (-1, 1)}, lean=0.95 * bend, drop=-0.05 + 0.75 * bend)
        ox, oy = rot(0, fwd, ha)
        self.blocks[0].location = (hx + ox, by + oy, bz) if held else (-4.6, by, 0)
        self.blocks[0].rotation_euler = (0, 0, ha + math.pi / 2 if held else 0)
        self.place_agv(self.t_agv, self.t_fork, -4.6, y, 0, 0.5)
        self.t_load.location = (-4.6, y - 1.35, 0.42)
        self.beam.location = (-4.6, y + 3.1, 0)
        on = t < 3.4 or (t * 2) % 1 < 0.6
        for o in self.beam.children:
            o.hide_render = not on or t < 3.0 or t > 17.0
        ya = TEST - 13 + min(t, 14) * 2.15
        self.t_amr.location = self.t_pod.location = (4.6 + self.bypass(ya), ya, 0)
        self.t_pod.location.z = 0.12
        self.t_amr.rotation_euler = self.t_pod.rotation_euler = (0, 0, -self.slope(ya))

    # ---- all four next to each other
    def lineup(self):
        y = SHOW
        self.l_sh = self.instance(self.sh_col, (-6.4, y, 0.55))
        for s in (-1, 1):
            self.box("lsr", (0.34, 5.5, 0.07), (-6.4 + s * 1.3, y, 0.6), self.steel, 0.01)
            self.box("lsb", (0.24, 5.5, 0.5), (-6.4 + s * 1.3, y, 0.28), self.orange, 0.02)
        self.l_shp = self.instance(self.loads[3], (-6.4, y, 1.05))
        self.l_agv, self.l_fork = self.instance(self.agv_col, (0, 0, 0)), self.instance(self.fork_col, (0, 0, 0))
        self.place_agv(self.l_agv, self.l_fork, -1.3, y + 1.4, math.pi, 0.4)
        self.l_load = self.instance(self.loads[1], (-1.3, y + 2.75, 0.32))
        self.l_amr = self.instance(self.amr_col, (3.3, y, 0), rot=math.pi)
        self.l_pod = self.instance(self.pod_cols[1], (3.3, y, 0.12))
        self.l_hum = Figure(self, "lhum")
        self.l_tote = self.tote("lt", (7.4, y - 1.0, 2.85))
        for x in (-6.4, -1.3, 3.3, 7.4):
            self.box("plate", (4.0, 6.4, 0.05), (x, y, 0.02), self.dark, 0.02)
            self.box("platel", (3.8, 0.08, 0.06), (x, y - 3.2, 0.04), self.cy, 0.01)

    # ---- a person who picks on foot, and robots on their chargers
    def aisle_walk(self):
        self.walker = Figure(self, "walker", person=True)
        self.cart = S.empty("cart")
        for z in (0.55, 1.7):
            self.box("ct", (1.5, 2.3, 0.08), (0, 0, z), self.steel, 0.02, parent=self.cart)
        for sx in (-1, 1):
            for sy in (-1, 1):
                self.box("cp", (0.08, 0.08, 2.0), (sx * 0.7, sy * 1.1, 1.1), self.steel, 0.01, parent=self.cart)
                self.box("cw", (0.12, 0.3, 0.3), (sx * 0.65, sy * 0.95, 0.15), self.belt, 0.1, parent=self.cart)
        self.box("ch", (1.5, 0.1, 0.1), (0, -1.25, 2.35), self.blue, 0.03, parent=self.cart)
        for sx in (-1, 1):
            self.box("ch2", (0.08, 0.1, 0.7), (sx * 0.7, -1.2, 2.05), self.blue, 0.02, parent=self.cart)
        self.cart_totes = [self.tote(f"cto{i}", (0, 0, 0)) for i in range(4)]
        self.steps = [self.box("fs", (0.22, 0.5, 0.014), (0, 0, 0.012), self.yel, 0.004) for _ in range(40)]
        for i, o in enumerate(self.steps):
            o.location = (20.2 + (0.26 if i % 2 else -0.26), WALK + i * 0.9, 0.012)
        for i in range(4):
            x = -14 + i * 3.4
            self.box("cs", (1.6, 0.6, 1.5), (x, CHARGE + 2.3, 0.75), self.shell, 0.12)
            self.box("csl", (1.2, 0.04, 0.14), (x, CHARGE + 1.98, 1.15), self.green, 0.02)
            for s in (-1, 1):
                self.box("csz", (0.08, 3.4, 0.015), (x + s * 1.5, CHARGE, 0.012), self.cy, 0.003)
        self.c_amrs = [self.instance(self.amr_col, (-14 + i * 3.4, CHARGE, 0)) for i in range(4)]

    def run_aisle(self, ts):
        y = WALK + 2 + 3.0 * (ts % 11.0)   # 1.25 m/s
        self.walker.pose((20.2, y), 0.0, Figure.gait(y, 1.75), {s: (s * 0.6, 1.15, 2.4) for s in (-1, 1)}, lean=0.1,
                         drop=-0.02 + 0.05 * abs(math.sin(y * math.pi / 1.75)))
        self.cart.location = (20.2, y + 2.4, 0)
        for i, o in enumerate(self.cart_totes):
            o.location = (20.2, y + 2.4 + (-0.55 if i % 2 else 0.55), 0.6 if i < 2 else 1.75)
        for o in self.steps:
            o.hide_render = o.location.y > y
        t = ts % 24.0   # one robot leaves its charger, another one comes
        a = kf(t, [(0, (0,)), (2, (0,)), (6, (-8,)), (24, (-8,))])[0]
        b = kf(t, [(0, (-9,)), (6.5, (-9,)), (11, (0,)), (24, (0,))])[0]
        self.c_amrs[1].location.y, self.c_amrs[2].location.y = CHARGE + a, CHARGE + b

    # ------------------------------------------------------------ animation
    def run_all(self, ts):
        (sx, sy, sz), p, plat, t = self.hero_cycle(ts)
        ax, ay, aa, f, loaded, _ = self.agv_state(ts)
        self.shuttles[1].location = (sx, sy, sz)
        self.plat.location = (LIFT_X, CROSS, plat)
        self.place_agv(self.agv, self.fork, ax, ay, aa, f)
        if t > 17.2:
            if loaded:
                ox, oy = rot(0, -1.55, aa)
                self.hero.location, self.hero.rotation_euler = (ax + ox, ay + oy, f - 0.06), (0, 0, aa)
            else:
                self.hero.location, self.hero.rotation_euler = (9.7, -14, 0.0), (0, 0, math.pi / 2)
        else:
            self.hero.location, self.hero.rotation_euler = p, (0, 0, 0)
        # the other two levels: simple trips
        q = (ts * 0.9 + 4) % 16
        x, y, up = kf(q, [(0, (-7.4, CROSS, 1)), (3.2, (-7.4, FRONT + 0.6, 1)), (4.0, (-7.4, FRONT + 0.6, 0)), (6.0, (-7.4, CROSS, 0)),
                          (9.0, (7.4, CROSS, 0)), (9.6, (7.4, CROSS, 1)), (13.5, (-7.4, CROSS, 1)), (16, (-7.4, CROSS, 1))])
        self.shuttles[2].location = (x, y, self.level(2))
        self.moving.hide_render = True
        self.shuttles[0].location = (kf((ts + 2) % 12, [(0, (7.4,)), (5, (-3.7,)), (7, (-3.7,)), (12, (7.4,))])[0], CROSS, self.level(0))
        for r, o in enumerate(self.amrs):
            x, y, up, a, c, t = self.amr_state(r, ts)
            o.location, o.rotation_euler = (x, y, 0), (0, 0, a)
            pod = self.pod_items[r, c, 0]
            home = t < 1.6 or t > 22.0
            pod.location = (-19.0 + c * POD, ROWS[r], 0) if home else (x, y, 0.14 * up)
            # the person takes items from the shelf while it waits
            busy = 8.8 < t < 14.6
            u = (t - 8.8) % 2.9
            sw = S.ease(u / 0.8) * (1 - S.ease((u - 1.3) / 0.9)) if busy else 0.0
            yaw = math.pi / 2 - (1 - sw) * math.pi if busy else -math.pi / 2
            hz = 2.6 + 0.6 * ((int((t - 8.8) / 2.9) + r) % 3) * sw
            hands = {s: (s * (0.34 if busy else 0.66), 0.55 + 0.75 * sw, hz if busy else 2.0) for s in (-1, 1)}
            self.people[r].pose((STATION + 2.55, ROWS[r] - POD), yaw, {s: (s * 0.26, 0.02 * s, 0) for s in (-1, 1)}, hands, lean=0.12 * sw, drop=-0.06)
        self.run_humanoid(ts)
        self.run_test(ts)
        self.run_aisle(ts)
        turn = math.sin(ts * 0.9)
        self.l_hum.pose((7.4, SHOW), math.pi, {s: (s * 0.26, 0, 0) for s in (-1, 1)},
                        {s: (s * 0.72, 1.0, 3.2 + 0.06 * turn) for s in (-1, 1)}, drop=-0.05 + 0.02 * turn)
        self.l_tote.location = (7.4, SHOW - 1.0, 2.8 + 0.06 * turn)

    def pose(self, t):
        S.World3D.pose(self, t)
        segs = self.tl["segs"]
        seg = segs[0]
        for s in segs:
            if t >= s["t0"] - 0.3:
                seg = s
        t0 = 0.0 if seg is segs[0] else seg["t0"] - 0.3
        lt = t - t0
        dur = max(2.0, seg.get("t_next", seg["t1"] + 0.6) - 0.3 - t0)
        b = seg.get("point") or {}
        shot = b.get("shot") or "nexo_team"
        start, rate, nexo = SHOTS[shot]
        ts = b.get("at", start) + b.get("rate", rate) * lt
        self.run_all(ts)
        k = lt / dur
        k = 0.7 * k + 0.3 * k * k * (3 - 2 * k)
        for o in [self.glow] + list(self.rig.children_recursive):
            o.hide_render = nexo is None
        self.panel = b.get("visual") in ("demo", "compare", "overlay")
        if nexo:
            self.rig.location = (*nexo, 0.65 + math.sin(t * 2.2) * 0.08)
            self.glow.location = (*nexo, 0.01)
        cam, tgt, lens = self.robot_view(shot, k, ts, nexo)
        self.cam.data.lens, self.cam.data.clip_end = lens, 500
        self.cam.location, self.tgt.location = cam, tgt
        near = shot in ("hall", "over", "field", "traffic")
        for o in self.lamps:
            o.hide_render = not near and abs(o.location.y - tgt[1]) > 30
        for o in self.roof:
            o.hide_render = shot in ("over", "traffic", "field")

    def robot_view(self, shot, k, ts, nexo):
        """Camera position, target and lens."""
        if nexo:
            x, y = nexo
            if not self.wide:
                if self.panel:
                    return (x + 0.6, y - 9.4 + 0.8 * k, 3.95), (x + 0.2, y, 3.95), 24.5
                return (x + 0.6, y - 9.4 + 0.8 * k, 3.3), (x + 0.2, y, 2.75), 35
            return (x + 0.6 + 0.4 * k, y - 9.0 + 0.8 * k, 3.3), (x + 2.6, y, 2.6), 44
        w = self.wide
        sh, (px, py, pz), _, _ = self.hero_cycle(ts)
        ax, ay, aa, *_ = self.agv_state(ts)
        z1 = self.level(1)
        if shot == "hall":
            return (21 - 8 * k, -34 + 26 * k, 15 - 2 * k), (-1, 24 + 12 * k, 3), 30
        if shot == "over":
            return (1 + 6 * k, 0, 62), (1 + 6 * k, 10, 0), 34
        if shot == "rack":
            return (-13 + 9 * k, CROSS - 20 + 2 * k, 8.5 + 1.5 * k), (1.5, FRONT, 6.4), 36 if w else 26
        if shot == "lane":  # behind the shuttle, into the lane
            return (0.5 - 0.3 * k, sh[1] - 6.4, z1 + 2.3), (0, sh[1] + 4, z1 + 0.8), 32
        if shot == "under":  # low in front of the lane: the shuttle lifts the pallet and brings it out
            return (1.5 - 0.6 * k, CROSS - 3.6, z1 + 1.5), (0, FRONT + 6, z1 + 1.0), 40
        if shot == "cross":
            return (sh[0] - 3.5 + 1.5 * k, CROSS - 10.5, z1 + 3.4), (sh[0] + 0.6, CROSS + 1, z1 + 1.3), 36
        if shot == "lift":
            return (LIFT_X - 9.0 + 1.5 * k, CROSS - 13.5, 6.4 - 2.0 * k), (LIFT_X - 0.4, py, pz * 0.8 + 1.4), 34
        if shot == "aisle":
            return (-19 + 3 * k, CROSS - 5.5, 12.5 - 1.5 * k), (2, CROSS + 1, 6), 34
        if shot == "agvpick":
            return (LIFT_X - 11.5 + 1.5 * k, 24.5 + 1.5 * k, 4.8), (LIFT_X - 0.4, 32.4, 2.0), 36 if w else 27
        if shot == "agv":  # drives beside it
            return (ax - 8.0 + 1.5 * k, ay - 8.5 + 3 * k, 4.0), (ax, ay + 0.2, 2.4), 38 if w else 28
        if shot == "agvdrop":
            return (8.0 - 1.5 * k, -25 + 1.5 * k, 6.0), (12.4, -13.5, 1.8), 36
        if shot in ("podlift", "carry", "station"):
            x, y, *_ = self.amr_state(0, ts)
            if shot == "podlift":  # close to the floor: it drives under and lifts
                hx = -19.0 + 5 * POD
                return (hx + 4.6 - 0.8 * k, ROWS[0] - 7.2 + 0.6 * k, 1.25), (hx, ROWS[0], 1.5), 38 if w else 26
            if shot == "carry":
                return (x + 6.4 - 1.5 * k, y - 8.2 + 0.6 * k, 3.0 + 0.8 * k), (x, y, 2.3), 38 if w else 28
            return (STATION + 0.5 + 1.5 * k, ROWS[0] - POD - 9.5, 4.6), (STATION + 1.8, ROWS[0] - POD, 2.4), 38 if w else 28
        if shot == "field":
            return (13 - 4 * k, -16 + 2 * k, 13.5), (-6, 8, 0.5), 33
        if shot == "traffic":
            return (-5 + 2 * k, 7, 44), (-5 + 2 * k, 8.2, 0), 36
        if shot == "totes":
            return (0.8 - 1.2 * k, HUM - 11.5 + 0.8 * k, 4.6), (0.7, HUM, 2.3), 36 if w else 26
        if shot == "grip":
            return (0.8 - 0.6 * k, HUM - 4.9, 4.0), (-2.2, HUM, 2.9), 36
        if shot == "walk":
            x = self.human.root.location.x
            return (1.6 - 1.2 * k, HUM - 8.4, 2.6), (x * 0.7 + 0.2, HUM, 2.35), 38 if w else 28
        if shot == "place":
            return (8.6 - 0.8 * k, HUM - 5.0, 4.8), (3.4, HUM + 0.6, 2.6), 36
        if shot == "stop":
            return (-13.0 + 1.0 * k, TEST + 5.0, 3.6), (-4.4, TEST - 0.6, 1.8), 34
        if shot in ("clear", "go"):
            if shot == "go":
                return (3.6 - k, TEST + 13.0, 4.0), (-4.6, self.t_agv.location.y + 0.6, 1.9), 34 if w else 26
            return (-1.0 - 1.5 * k, TEST + 13.5 - 1.5 * k, 4.4), (-7.0 + 1.5 * k, TEST + 1.5, 1.8), 34 if w else 26
        if shot in ("walker", "steps"):
            y = self.walker.root.location.y
            if shot == "walker":
                return (14.0, y + 8.5 - 2 * k, 3.4), (20.0, y + 0.8, 2.3), 38 if w else 28
            return (18.2 - 0.8 * k, y - 9.5, 4.6), (20.2, y + 2, 1.6), 34
        if shot in ("charge", "charge2"):
            return (-1.5 - 2.5 * k, CHARGE - 9.5, 4.4), (-8.4, CHARGE, 0.9), 36
        if shot == "around":
            y = self.t_amr.location.y
            return (15.0 - 2 * k, TEST - 7.5 + 2 * k, 5.6), (5.4, y * 0.5 + (TEST + 2) * 0.5, 1.6), 34
        if shot == "both":
            return (0.6, TEST + 19 - 2 * k, 9.5), (0.6, TEST - 1, 1.0), 34 if w else 24
        if shot == "team2":
            return (11 - 21 * k, SHOW - 10.5, 3.2), (6.4 - 13 * k, SHOW, 2.2), 36
        return (-5 + 5 * k, SHOW - 19 + 1.5 * k, 5.2), (0.5, SHOW, 2.6), 38 if w else 22  # team
