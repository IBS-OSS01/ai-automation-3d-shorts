"""A big hall where humanoid robots practise the same job and share what they learn, for scripts with `"scene": "fleet"`.

20 x 20 stations stand in rows. At each one a robot takes plates from a sink and puts them in a rack. Tries fly as
coloured dots to a shared computer (green: worked, red: failed), then the improved instructions fly back (cyan).
The robot, the station and the hall are generic, made-up designs: no maker's product or footage is copied.
Scale: 2.4 units = 1 metre. Shots: hall | drop | upload | update | row | over | ask | nexo | panel.
"""
import math
from types import SimpleNamespace

import bpy
from mathutils import Vector

import scene3d as S
from machine3d import MachineWorld, kf
from robots3d import Figure

COLS, ROWS, DX, DY = 20, 20, 4.4, 6.4        # stations, distance between them
LOW = -100.0                                 # templates wait far below the floor
CYCLE, TOP = 3.4, 2.32                       # seconds a plate, height of the worktop
CORE = Vector((2.0, 13.0, 12.5))
SINK, RACK = Vector((-0.75, 1.32, TOP + 0.12)), Vector((0.8, 1.3, TOP + 0.5))
CYAN, RED, GREEN = (0.0, 0.79, 1.0, 1), (1.0, 0.05, 0.03, 1), (0.05, 1.0, 0.25, 1)


def place(c, r):
    return Vector(((c - (COLS - 1) / 2) * DX, r * DY, 0.0))


class FleetWorld(MachineWorld):
    shots = {"hall": (0.0, 1.0), "drop": (0.0, 1.0), "upload": (0.0, 1.0), "update": (0.0, 1.0), "row": (0.4, 1.0),
             "over": (0.0, 1.0), "ask": (0.2, 0.6), "nexo": (0.0, 1.0), "panel": (0.0, 1.0)}
    nexo, lamp_power = (-3.4, -7.2), 2100

    def hall(self):
        r, back, side = 22.0, ROWS * DY + 14, COLS * DX / 2 + 8
        bpy.ops.mesh.primitive_plane_add(size=700, location=(0, 60, 0))
        S.obj_active().data.materials.append(S.mat_plastic("floor", (0.035, 0.045, 0.075, 1), 0.7, 0.0))
        strip = S.mat_emit("strip", (0.75, 0.88, 1, 1), 9)
        self.roofs = [self.merged("strips", [((0.35, 5.0, 0.1), (x, y, r), strip) for y in range(-8, int(back), 9)
                                             for x in range(-44, 45, 11)])]
        self.roofs.append(self.merged("beams", [((2 * side, 0.4, 0.7), (0, y + 4.5, r + 1), self.dark)
                                                for y in range(-8, int(back), 9)]))
        self.box("end", (2 * side, 0.4, r + 2), (0, back, r / 2), self.dark)
        for x in (-side, side):
            self.box("side", (0.4, back + 40, r + 2), (x, back / 2 - 20, r / 2), self.dark)

    # ------------------------------------------------------------ building
    def frame(self):
        P = S.mat_plastic
        self.white = P("ware", (0.8, 0.82, 0.85, 1), 0.5, 0.0)
        self.top = P("worktop", (0.3, 0.33, 0.38, 1), 0.6, 0.0)
        self.front = P("front", (0.05, 0.1, 0.19, 1), 0.7, 0.0)
        self.eye = S.mat_emit("hero_light", CYAN, 4)
        cols = []
        with self.collection("station") as col:
            self.station()
        col.instance_offset = (0, 0, LOW)
        for i in range(4):                       # four robots in different moments; the other 396 are copies
            with self.collection(f"worker{i}") as w:
                f = Figure(self, f"w{i}")
                p = self.plate(f"wp{i}")
            w.instance_offset = (0, 0, LOW)
            cols.append((w, f, p))
        self.workers = cols
        self.hero = Figure(SimpleNamespace(cy=self.eye, wht=self.wht), "hero")
        self.hero_plate = self.plate("hp")
        self.spots = []
        for r in range(ROWS):
            for c in range(COLS):
                at = place(c, r)
                self.instance(col, at, rot=math.pi)
                self.spots.append(at)
                if (c, r) != (COLS // 2, 0):
                    self.instance(cols[(c * 7 + r * 5 + (c * r) % 3) % 4][0], at, rot=math.pi)
        self.home = place(COLS // 2, 0)
        self.shards = []
        for i in range(22):
            o = self.box("shard", (0.1 + 0.05 * (i % 4), 0.1 + 0.04 * (i % 3), 0.03), (0, 0, 0), self.white, 0.005)
            self.shards.append(o)
        # the shared computer under the roof
        self.core = S.empty("core", CORE)
        self.box("cr", (5.6, 2.2, 3.4), (0, 0, 0), self.dark, 0.12, self.core)
        for i in range(5):
            self.box("cs", (5.0, 0.1, 0.12), (0, -1.12, -1.2 + 0.6 * i), self.cy, 0.02, self.core)
        for z in (-1.9, 1.9):
            self.box("ce", (6.0, 2.5, 0.16), (0, 0, z), self.cy, 0.04, self.core)
        me = {}
        for name, m in (("g", self.green), ("r", self.red), ("c", self.cy)):
            s = S.sphere("dot", 0.24, m, (0, 0, LOW), segs=12)
            me[name] = s.data
            s.hide_render = True
        self.dots = []
        for i, at in enumerate(self.spots):      # one dot a station: about one try in four fails, as an example
            bad = (i * 7 + i // 9) % 4 == 0 or at == self.home
            self.dots.append((at, self.link("up", me["r" if bad else "g"]), self.link("dn", me["c"]), (i * 0.618) % 1.0))

    def plate(self, name):
        root = S.empty(name)
        self.rod(0.36, 0.05, (0, 0, 0), self.white, root, seg=28)
        self.rod(0.25, 0.06, (0, 0, 0.012), self.top, root, seg=28)
        return root

    def station(self):
        """Kitchen counter with a sink (left), a rack with plates (right) and a dishwasher door."""
        parts, z = [], LOW
        w, y = 3.3, 1.45
        parts.append(((w, 1.2, TOP - 0.24), (0, y, z + TOP / 2), self.front))
        parts.append(((w + 0.1, 1.3, 0.12), (0, y, z + TOP - 0.06), self.top))
        parts.append(((w + 0.1, 0.05, 0.05), (0, y + 0.66, z + TOP - 0.05), self.cy))
        parts.append(((1.25, 0.04, 1.6), (0.8, y + 0.62, z + 1.15), self.steel))          # dishwasher, seen from the aisle
        parts.append(((0.9, 0.06, 0.07), (0.8, y + 0.67, z + 1.75), self.shell))
        for x in (-1.42, -0.08):                                                          # sink
            parts.append(((0.08, 0.95, 0.3), (x, y - 0.05, z + TOP + 0.1), self.steel))
        for yy in (y - 0.5, y + 0.42):
            parts.append(((1.42, 0.08, 0.3), (-0.75, yy, z + TOP + 0.1), self.steel))
        parts.append(((0.09, 0.09, 0.95), (-0.75, y + 0.5, z + TOP + 0.45), self.shell))  # tap
        parts.append(((0.09, 0.55, 0.09), (-0.75, y + 0.25, z + TOP + 0.9), self.shell))
        for x in (0.15, 1.45):                                                            # rack
            parts.append(((0.05, 0.95, 0.24), (x, y - 0.1, z + TOP + 0.12), self.blue))
        for yy in (y - 0.56, y + 0.36):
            parts.append(((1.32, 0.05, 0.24), (0.8, yy, z + TOP + 0.12), self.blue))
        self.merged("st", parts)
        for i in range(3):                                                                # clean plates, standing
            self.rod(0.36, 0.05, (0.36 + 0.17 * i, y - 0.1, z + TOP + 0.42), self.white, None, "x", 24)
        for i in range(3):                                                                # dirty plates in the sink
            self.rod(0.36, 0.05, (-0.75, y - 0.05, z + TOP + 0.06 + 0.07 * i), self.white, None, "z", 24)

    # ------------------------------------------------------------ movement
    def work(self, fig, plate, t, at=None, z=0.0, slip=None):
        """One plate from the sink to the rack. at: a real robot at this station; else a template at height z."""
        u = (t % CYCLE) / CYCLE
        way = kf(u, [(0.0, SINK), (0.12, SINK), (0.3, SINK + Vector((0.2, -0.3, 0.75))), (0.52, RACK + Vector((0, -0.2, 0.55))),
                     (0.66, RACK), (0.74, RACK), (0.86, Vector((0.3, 0.75, 3.1))), (1.0, SINK)])
        carry = 0.08 < u < 0.7
        tilt = kf(u, [(0.0, 0.0), (0.3, 0.0), (0.52, 1.0), (1.0, 1.0)])
        turn = 0.35 * (way.x / 0.8)
        hold = Vector((0.36, -0.08, 0.16))
        rest = Vector((-0.72, 0.75, 2.75 + 0.1 * math.sin(t * 2)))
        hands = {1: tuple(way + hold * (0.7 if carry else 0.9)), -1: tuple(rest)}
        lean = 0.26 + 0.06 * math.sin(u * 2 * math.pi)
        feet = {s: (s * 0.27, 0.06 * s, 0.0) for s in (-1, 1)}
        yaw = math.pi if at is not None else 0.0
        fig.pose(at if at is not None else (0, 0), yaw, feet, hands, lean=lean, drop=0.05, turn=-0.4 * turn)
        root = fig.root
        root.location.z += z
        p = way.copy()
        plate.rotation_euler = (0, math.pi / 2 * tilt, 0)
        if at is not None:
            p = Vector((at.x - p.x, at.y - p.y, p.z))
            plate.rotation_euler = (0, -math.pi / 2 * tilt, 0)
        p.z += z
        plate.location = p
        self.hide(plate, not carry)

    def run(self, ts, shot):
        for i, (_, f, p) in enumerate(self.workers):
            self.work(f, p, ts + i * CYCLE / 4 + 0.3, None, LOW)
        for o in self.roofs:
            o.hide_render = shot == "over"
        self.run_hero(ts, shot)
        up, dn = shot == "upload", shot == "update"
        for at, a, b, ph in self.dots:
            a.hide_render, b.hide_render = not up, not dn
            if up or dn:
                start = at + Vector((0, 0, 5.3))
                f = (ts * 0.32 + ph) % 1.0       # a steady stream: in to the computer, or out of it
                p = start.lerp(CORE, f if up else 1 - f)
                p.z += 2.6 * math.sin(math.pi * f)
                o = a if up else b
                o.location = p
                o.hide_render = (f if up else 1 - f) > 0.93
        self.core.rotation_euler = (0, 0, 0)
        self.hide(self.core, shot not in ("upload", "update"))

    def run_hero(self, ts, shot):
        drop = shot == "drop"
        slip = 1.0                               # seconds until the plate slips
        t = min(ts, slip) + 0.35 if drop else ts + 0.3
        self.work(self.hero, self.hero_plate, t, self.home)
        e = next(n for n in self.eye.node_tree.nodes if n.type == "EMISSION")
        e.inputs["Color"].default_value = RED if drop and ts > slip + 0.35 else CYAN
        e.inputs["Strength"].default_value = 5
        age = ts - slip
        floor = Vector((self.home.x + 0.15, self.home.y - 2.75, 0.03))
        crash = 0.62
        for o in self.shards:
            o.hide_render = not (drop and age > crash)
        if drop and age > 0:
            start = self.hero_plate.location.copy()
            self.hide(self.hero_plate, age > crash)
            f = age / crash
            self.hero_plate.location = (start.x + (floor.x - start.x) * f, start.y + (floor.y - start.y) * f,
                                        start.z + 1.6 * f * (1 - f) + (floor.z - start.z) * f * f)
            self.hero_plate.rotation_euler = (5.0 * f, 2.0 * f, 0)
            b = max(0.0, age - crash)
            for i, o in enumerate(self.shards):
                a, v = i * 2.39996, 1.3 + 0.9 * ((i * 5) % 7) / 7
                d = v * (1 - math.exp(-2.6 * b)) / 1.5
                o.location = floor + Vector((d * math.cos(a), d * math.sin(a), max(0.0, (1.5 + 0.3 * (i % 5)) * b - 5.5 * b * b)))
                s = min(b, 0.45)
                o.rotation_euler = (8 * s * math.sin(a), 8 * s, a + 5 * s)

    # ------------------------------------------------------------ cameras
    def lamp_places(self, shot):
        if shot == "over":
            return (-26, -20, 60), (26, 20, 60)
        if shot in ("upload", "update"):
            return (-14, -44, 16), (14, -14, 16)
        if shot == "hall":
            return (-16, -16, 16), (16, 0, 17)
        return (-5, -7, 7), (6, -6, 6)

    def view(self, shot, k, ts, t):
        h = self.home
        for o in self.lamps:                     # the big views need far more light than one station
            big = shot in ("hall", "over", "upload", "update")
            o.data.energy, o.data.size = (150000, 90) if shot == "over" else (26000, 22) if big else (self.lamp_power * (1.0 if o is self.lamps[0] else 0.7), 6)
        if shot == "hall":
            return (h.x - 8 + 7 * k, -13.0 + 3 * k, 5.4 + 5.0 * k), (h.x - 1, 14 + 4 * k, 2.2), 28
        if shot == "drop":
            return (h.x - 1.9 + 0.6 * k, -10.6 + 0.5 * k, 3.9), (h.x, -0.9, 1.75), 32
        if shot == "upload":
            return (h.x - 5 + 4 * k, -20 + 2 * k, 10.5), (1.5, 13, 7.6), 32
        if shot == "update":
            return (h.x + 6 - 4 * k, -17 + 2 * k, 8.5 + 1.5 * k), (2.0, 13, 7.8), 31
        if shot == "row":
            return (h.x - 7.5 + 2.5 * k, -7.6, 4.4), (h.x + 1.8 + 1.5 * k, 0.5, 2.6), 28
        if shot == "over":
            return (0, 58, 60 + 40 * k), (0, 60, 0), 32
        if shot == "ask":
            return (h.x + 1.9 - 0.8 * k, -8.2 + 0.9 * k, 3.9), (h.x, 0, 2.95), 32
        return self.nexo_view(shot, k, t)
