"""Original 3D conveyor line, for scripts with `"scene": "conveyor"`. Same warehouse as sorter3d.py.

Two lines merge, some boxes are diverted, the rest pass a buffer of 20 zones and end in a packing machine. Every zone has
its own sensor and motor and stops when the next zone is full, so waiting boxes never touch (zero-pressure accumulation).
Generic design: no maker's logo or exact product is copied.

Scale: 2.4 units = 1 metre, one zone is 0.6 m. The movement is simulated once with fixed steps, so frames can be
rendered in any order. The packing machine stops from STOP[0] to STOP[1].
Shots: queue | zone | eye | stop | merge | divert | red | fill | flow | nexo | panel.
"""
import math
import random

import bpy
from mathutils import Vector

import scene3d as S
from sorter3d import TOP, SorterWorld

Z = 1.5                                   # one zone
V = 1.9                                   # belt speed
Y0 = -20.0                                # centre of main zone 0
MERGE, DIV, BUF = 5, 9, 11                # main zones: where the side line joins, where boxes leave, first buffer zone
LAST = BUF + 20                           # zone inside the packing machine
SIDE, OUT = 7, 6                          # zones on the side line and on the divert line
DT, T_END = 1 / 40, 130.0
FEED, PACK = 4.6, 1.9                     # seconds between new boxes on each line, seconds to pack one box
STOP = (46.0, 86.0)
W = 1.0                                   # half width of the line


def zy(k):
    return Y0 + k * Z


class ConveyorWorld(SorterWorld):
    shots = {"queue": (81.0, 1.0), "zone": (22.0, 1.0), "eye": (26.0, 0.7), "stop": (66.5, 1.0), "merge": (39.4, 1.0),
             "divert": (38.9, 0.8), "red": (44.7, 1.0), "fill": (56.0, 5.0), "flow": (87.0, 1.6), "nexo": (30.0, 1.0), "panel": (30.0, 1.0)}
    nexo = (-3.7, -20.0)

    def sim_time(self, start, rate, lt):
        self.lt = lt
        return start + rate * lt

    # ------------------------------------------------------------ simulation
    @staticmethod
    def place(lane, s):
        """Position on a lane, s in zones. side: from the left into MERGE. main: along +y. out: to the right from DIV."""
        if lane == "side":
            return (s - SIDE) * Z, zy(MERGE)
        if lane == "out":
            return s * Z, zy(DIV)
        return 0.0, zy(s)

    def simulate(self):
        """Every box owns the zone it is in or moves to. It may only start for the next zone when that zone is free."""
        rng = random.Random(4)
        busy, boxes, log, zlog = {}, [], [], []
        feed = {"main": 0.0, "side": 3.0}
        turn, pack, made = "side", 0.0, 0
        n = int(T_END / DT)
        for i in range(n):
            t = i * DT
            stopped = STOP[0] <= t < STOP[1]
            for lane in ("main", "side"):
                if t >= feed[lane] and (lane, 0) not in busy:
                    feed[lane] = t + FEED
                    b = dict(id=made, lane=lane, s=-0.6, k=0, out=made % 4 == 1, kind=rng.randrange(5), born=i, yaw=rng.uniform(-0.05, 0.05))
                    made += 1
                    boxes.append(b)
                    busy[lane, 0] = b
            state = {}
            for b in sorted(boxes, key=lambda b: -b["s"]):
                lane, k = b["lane"], b["k"]
                at = b["s"] >= k - 1e-6
                if at:
                    nxt = (lane, k + 1)
                    if lane == "side" and k == SIDE - 1:
                        nxt = ("main", MERGE)
                    if lane == "main" and k == DIV and b["out"]:
                        nxt = ("out", 1)
                    go = nxt not in busy
                    if nxt == ("main", MERGE):   # merge: the lines take turns, unless the other one is empty
                        other = busy.get(("main", MERGE - 1) if lane == "side" else ("side", SIDE - 1))
                        ready = other is not None and other["s"] >= other["k"] - 0.35
                        go = go and (turn == lane or not ready)
                        if go:
                            turn = "side" if lane == "main" else "main"
                    if lane == "out" and k == OUT:
                        go, nxt = True, None
                    if lane == "main" and k == LAST:
                        go = not stopped and t >= pack
                        nxt = None
                        if go:
                            pack = t + PACK
                    if go:
                        if nxt is None:
                            b["gone"] = i
                            busy.pop((lane, k), None)
                            continue
                        busy[nxt] = b
                        b["free"] = (lane, k)
                        if nxt[0] != lane:
                            b["s"] = MERGE - 1.0 if nxt[0] == "main" else 0.0
                            b["lane2"] = lane
                        b["lane"], b["k"] = nxt
                    else:
                        state[lane, k] = 1
                if b["s"] < b["k"]:
                    b["s"] = min(b["k"], b["s"] + V * DT / Z)
                    f = b.get("free")
                    if f and b["s"] >= b["k"] - 0.42:      # the last zone is empty again
                        if busy.get(f) is b:
                            busy.pop(f)
                        b["free"] = None
            boxes_now = {}
            for b in boxes:
                if "gone" in b:
                    continue
                x, y = self.place(b["lane"], b["s"])
                if b["lane"] == "main" and b["k"] == MERGE and b.get("lane2") == "side":
                    x, y = (b["s"] - MERGE) * Z, zy(MERGE)
                boxes_now[b["id"]] = (x, y)
            boxes = [b for b in boxes if "gone" not in b]
            log.append(boxes_now)
            zlog.append(({z: (1 if state.get(z) else 2) for z in busy}, any(b["lane"] == "out" and b["s"] < 0.9 for b in boxes)))
            for b in boxes:
                self.info[b["id"]] = (b["kind"], b["out"], b["yaw"])
        return log, zlog

    # ------------------------------------------------------------ building
    def roll(self, loc, axis, parent=None, length=2 * W - 0.1):
        o = bpy.data.objects.new("roll", self.roll_mesh)
        bpy.context.collection.objects.link(o)
        o.location, o.parent = loc, parent
        o.rotation_euler = (0, math.pi / 2, 0) if axis == "x" else (math.pi / 2, 0, 0)
        o.scale = (1, 1, length)
        return o

    def zone(self, lane, k):
        """One zone: rollers, rails, status light, sensor. The light is cyan while boxes run and yellow when it stops."""
        x, y = self.place(lane, k)
        along = lane == "main"
        a = "x" if along else "y"
        plain = (lane, k) in (("main", MERGE), ("main", DIV))
        for i in range(6):
            d = (i - 2.5) * Z / 6
            self.roll((x, y + d, TOP - 0.09) if along else (x + d, y, TOP - 0.09), a)
        lamps = []
        for s in (-1, 1):
            if plain and not (k == MERGE and s == 1 or k == DIV and s == -1):
                continue
            size, loc = ((0.1, Z - 0.05, 0.36), (x + s * (W + 0.06), y, TOP - 0.1)) if along else ((Z - 0.05, 0.1, 0.36), (x, y + s * (W + 0.06), TOP - 0.1))
            self.box("rail", size, loc, self.blue, 0.02)
            for mat in (self.cy, self.yel, self.dark):
                sz = (0.05, Z - 0.3, 0.09) if along else (Z - 0.3, 0.05, 0.09)
                lc = (x + s * (W + 0.12), y, TOP - 0.06) if along else (x, y + s * (W + 0.12), TOP - 0.06)
                lamps.append((mat, self.box("lamp", sz, lc, mat, 0.015)))
            if k % 3 == 1:
                self.box("leg", (0.14, 0.14, TOP - 0.25), ((x + s * W, y, (TOP - 0.25) / 2) if along else (x, y + s * W, (TOP - 0.25) / 2)), self.steel)
        if not plain:  # sensor and reflector at the front end of the zone
            f = Z * 0.36
            for s in (-1, 1):
                self.box("eye", (0.16, 0.16, 0.24), ((x + s * (W + 0.1), y + f, TOP + 0.2) if along else (x + f, y + s * (W + 0.1), TOP + 0.2)),
                         self.dark if s < 0 else self.steel, 0.03)
            beam = self.box("beam", ((2 * W, 0.022, 0.022) if along else (0.022, 2 * W, 0.022)), ((x, y + f, TOP + 0.22) if along else (x + f, y, TOP + 0.22)),
                            self.red_beam, 0.004)
        else:
            beam = None
        self.zones[lane, k] = (lamps, beam)

    def frame(self):
        self.info = {}
        self.red_beam = S.mat_emit("beamr", (1, 0.05, 0.03, 1), 5)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.085, depth=1, location=(0, 0, -5), vertices=18)
        o = S.obj_active()
        bpy.ops.object.shade_smooth()
        o.data.materials.append(self.steel)
        self.roll_mesh = o.data
        self.zones = {}
        for k in range(LAST + 1):
            self.zone("main", k)
        for k in range(SIDE):
            self.zone("side", k)
        for k in range(1, OUT + 1):
            self.zone("out", k)
        # small belts that rise between the rollers and carry a box sideways
        self.pop = S.empty("pop", loc=(0, zy(DIV), 0))
        for i in range(3):
            self.box("pb", (2 * W - 0.1, 0.1, 0.16), (0, (i - 1) * Z / 3, TOP - 0.1), self.yel, 0.03, parent=self.pop)
        # start of the lines, packing machine
        shell = S.mat_plastic("cshell", (0.6, 0.65, 0.72, 1), 0.55, 0.0)
        self.box("hood", (2.9, 2.0, 2.0), (0, zy(0) - 1.2, TOP + 0.4), self.dark, 0.12)
        self.box("hood2", (2.0, 2.9, 2.0), (-SIDE * Z - 1.2, zy(MERGE), TOP + 0.4), self.dark, 0.12)
        self.box("cage", (1.6, 2.6, 1.0), (OUT * Z + 1.6, zy(DIV), 0.6), self.steel, 0.05)
        y = zy(LAST) + 0.7
        for s in (-1, 1):
            self.box("pk", (0.5, 4.0, 3.4), (s * 1.6, y + 1.0, 1.7), shell, 0.1)
        self.box("pt", (3.7, 4.0, 0.9), (0, y + 1.0, 3.7), shell, 0.12)
        self.box("pin", (2.7, 0.06, 1.6), (0, y + 0.9, 2.4), self.dark, 0.02)
        self.box("pl", (2.9, 0.05, 0.08), (0, y - 1.02, 3.35), self.cy, 0.02)
        S.text3d("pn", "PACKING", 0.42, self.wht, extrude=0.01, loc=(0, y - 1.03, 3.72), font=self.font)
        self.box("tw", (0.12, 0.12, 0.5), (1.3, y - 0.4, 4.35), self.steel, 0.02)
        off = S.mat_plastic("lampoff", (0.05, 0.06, 0.08, 1), 0.5, 0.0)
        self.tower = {}
        for i, (n, c) in enumerate((("go", (0.05, 1.0, 0.3, 1)), ("stop", (1.0, 0.03, 0.02, 1)))):
            loc = (1.3, y - 0.4, 4.8 + i * 0.52)
            self.tower[n] = [self.box("tl", (0.46, 0.46, 0.5), loc, m, 0.08) for m in (S.mat_emit("lamp" + n, c, 6), off)]
        bpy.ops.object.light_add(type="POINT", location=(1.3, y - 1.6, 5.4))
        self.alarm = S.obj_active()
        self.alarm.data.energy, self.alarm.data.color = 0, (1, 0.05, 0.03)
        self.log, self.zlog = self.simulate()

    def make_cells(self):
        pass

    def make_parcels(self):
        P = S.mat_plastic
        kraft, white = P("kraft", (0.45, 0.25, 0.11, 1), 0.75, 0.0), P("pwhite", (0.78, 0.8, 0.84, 1), 0.6, 0.0)
        gold, teal, ink = P("heroP", (1.0, 0.5, 0.02, 1), 0.55, 0.0), P("cteal", (0.02, 0.4, 0.4, 1), 0.55, 0.0), P("ink", (0.01, 0.01, 0.012, 1), 0.7, 0.0)
        tape = P("tape", (0.7, 0.52, 0.3, 1), 0.45, 0.0)
        kinds = (((1.1, 0.95, 0.75), kraft), ((1.0, 0.85, 0.55), kraft), ((1.2, 1.0, 0.6), white), ((0.95, 0.9, 0.9), kraft), ((1.1, 0.9, 0.5), teal))
        self.bx = {}
        for i, (kind, out, yaw) in self.info.items():
            (sx, sy, sz), mat = kinds[kind]
            root = S.empty(f"box{i}")
            parts = [self.box("b", (sx, sy, sz), (0, 0, sz / 2), gold if out else mat, 0.03, parent=root),
                     self.box("t", (sx + .006, .1, sz + .006), (0, 0, sz / 2), tape, .004, parent=root),
                     self.box("l", (0.4, 0.3, 0.01), (0.22, -0.2, sz + 0.004), white, 0.002, parent=root)]
            parts += [self.box("c", (.02 + .012 * (q % 2), .18, .008), (.1 + q * .06, -.2, sz + .011), ink, .001, parent=root) for q in range(5)]
            root.rotation_euler = (0, 0, yaw)
            self.bx[i] = (root, parts)

    # ------------------------------------------------------------ animation
    def run(self, ts, shot=None):
        i = max(0, min(len(self.log) - 1, int(ts / DT)))
        now, (state, popped) = self.log[i], self.zlog[i]
        for n, (root, parts) in self.bx.items():
            on = n in now
            if on:
                root.location = (*now[n], TOP + (0.05 if popped and abs(now[n][1] - zy(DIV)) < 0.01 and -0.1 < now[n][0] < 1.6 else 0.0))
            for o in parts:
                o.hide_render = not on
        for z, (lamps, beam) in self.zones.items():
            st = state.get(z, 0)
            want = {0: self.dark, 1: self.yel, 2: self.cy}[st]
            for mat, o in lamps:
                o.hide_render = mat is not want
            if beam:
                beam.hide_render = shot not in ("eye", "zone", "stop", "queue")
        self.pop.location.z = 0.13 if popped else 0.0
        red = STOP[0] <= ts < STOP[1]
        for n, on in (("go", not red), ("stop", red)):
            lit, off = self.tower[n]
            lit.hide_render, off.hide_render = not on, on
        self.alarm.data.energy = 260 * (0.6 + 0.4 * math.sin(ts * 7)) if red else 0
        return Vector((0, 0, TOP))

    def view(self, shot, k, h, t):
        nx, ny = self.nexo
        e = zy(LAST)
        if shot == "queue":  # low along the row of waiting boxes
            return (2.7 - 0.7 * k, e - 21.5 + 1.5 * k, 3.7), (0, e - 13.5, TOP + 0.3)
        if shot == "zone":
            return (3.9 - 0.5 * k, zy(BUF + 2) - 5.2 + 0.6 * k, 4.6), (0, zy(BUF + 3), TOP)
        if shot == "eye":
            return (2.6 - 0.3 * k, zy(BUF + 5) - 2.5 + 0.4 * k, 3.0), (0, zy(BUF + 5) + 0.4, TOP + 0.15)
        if shot == "stop":
            return (3.6 - 0.6 * k, e - 20.5 + 1.2 * k, 5.6), (0, e - 13.5, TOP)
        if shot == "merge":
            return (2.7 - 0.6 * k, zy(MERGE) - 8.4 + 0.6 * k, 6.8), (-0.9, zy(MERGE) - 0.2, TOP - 0.2)
        if shot == "divert":
            return (-3.0 + 0.6 * k, zy(DIV) - 5.4 + 0.5 * k, 5.2), (0.7, zy(DIV) + 0.1, TOP)
        if shot == "red":
            return (-2.6 + 0.8 * k, e - 9.6 + 1.0 * k, 4.3), (0.1, e, 3.1)
        if shot == "fill":  # from above the packing machine, the row of waiting boxes grows towards the camera's far end
            return (-3.4 + 0.8 * k, e + 1.0, 10.5), (0, e - 13.0, 1.0)
        if shot == "flow":
            return (3.2 - 0.8 * k, e - 15.0 + 1.5 * k, 5.8), (0, e - 5.0, 2.2)
        if shot == "nexo":
            return (nx - 1.5 + 0.4 * k, ny - 9.2 + 0.9 * k, 3.4), (nx + 0.6, ny, 2.75)
        return (nx - 1.2 + math.sin(t * 0.4) * 0.3, ny - 13.0, 4.7), (nx + 0.8, ny, 4.1)
