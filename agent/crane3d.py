"""Original 3D storage crane (AS/RS stacker crane), for scripts with `"scene": "crane"`.

Two racks 46 m high with a narrow aisle between them. One crane drives and lifts at the same time, puts the gold pallet
into the right rack, takes a teal pallet out of the left rack and brings it back: one double trip.
Shots: hero | aisle | drive | fork | down | wide | double | rule | nexo | panel.
"""
import random

from mathutils import Vector

import scene3d as S
from machine3d import MachineWorld, kf

HALF, LV, NL, PY, NY = 1.95, 4.4, 25, 2.55, 26       # half aisle, level height, levels, cell width along the aisle, cells
Y0, TOPZ = 6.0, 4.4 * 25                             # first cell, top of the rack
RACK_X = HALF + 1.55                                 # middle of a stored pallet
IN, OUT = (14, 5), (19, 10)                          # (cell, level) of the two jobs
HOME = 1.0


def cell(c, l):
    return Y0 + c * PY, 0.5 + l * LV


# time, y, z of the crane, fork (-1 left .. 1 right)
A, B = cell(*IN), cell(*OUT)
MOVE = [(0, (HOME, 1.4)), (1, (HOME, 1.4)), (9, (A[0], A[1] + 0.35)), (11.4, (A[0], A[1] + 0.35)), (12.0, (A[0], A[1])), (13.8, (A[0], A[1])),
        (19.5, (B[0], B[1])), (21.4, (B[0], B[1])), (22.0, (B[0], B[1] + 0.35)), (23.8, (B[0], B[1] + 0.35)), (39, (HOME, 1.4)), (60, (HOME, 1.4))]
FORK = [(9.2, 0.0), (11.2, 1.0), (12.0, 1.0), (13.7, 0.0), (19.6, 0.0), (21.3, -1.0), (22.1, -1.0), (23.8, 0.0)]


class CraneWorld(MachineWorld):
    shots = {"hero": (3.4, 1.0), "aisle": (2.4, 1.0), "drive": (2.0, 1.4), "fork": (9.3, 0.8), "down": (26.0, 1.2), "wide": (14.0, 1.6),
             "double": (9.6, 3.4), "rule": (20.2, 1.4), "nexo": (3.0, 0.5), "panel": (3.0, 0.5)}
    nexo, roof, back = (-4.4, -7.0), TOPZ + 8, 110.0
    lamp_power, side = 3400, 120.0

    def frame(self):
        C = self.carton_mats()
        rng = random.Random(3)
        looks = [("kraft", "dkraft"), ("white", "kraft"), ("dkraft", "kraft"), ("kraft", "kraft")]
        loads = [self.load(f"load{i}", [C[a], C[b]], 3 if i != 1 else 4) for i, (a, b) in enumerate(looks)]
        self.racks = {}
        for s in (-1, 1):
            root = self.racks[s] = S.empty(f"rack{s}")
            parts = []
            x0, x1 = s * (HALF + 0.15), s * (HALF + 2.95)
            for c in range(NY + 1):
                y = Y0 + (c - 0.5) * PY
                for x in (x0, x1):
                    parts.append(((0.16, 0.16, TOPZ + 1), (x, y, TOPZ / 2 + 0.5), self.post))
            for l in range(NL):
                for x in (x0, x1):
                    parts.append(((0.12, NY * PY, 0.24), (x, Y0 + (NY - 1) / 2 * PY, 0.38 + l * LV), self.orange))
            self.merged("rack", parts, root)
            for l in range(NL):
                for c in range(NY):
                    if (s, c, l) in ((1, *IN), (-1, *OUT)) or rng.random() < 0.12:
                        continue
                    self.link("st", loads[rng.randrange(4)].data, root, (s * RACK_X, *cell(c, l)))
        for o in loads:
            o.hide_render = True
        self.gold_load = self.load("goldl", [self.gold, self.gold], 3)
        self.teal_load = self.load("teall", [C["teal"], C["teal"]], 3)
        # rail in the floor and the glowing line beside it
        L = NY * PY + 10
        self.box("rail", (0.3, L, 0.24), (0, L / 2 - 4, 0.12), self.steel, 0.03)
        self.box("rl", (0.06, L, 0.04), (0.9, L / 2 - 4, 0.02), self.cy, 0.01)
        self.box("top", (0.24, L, 0.3), (0, L / 2 - 4, TOPZ + 2.4), self.steel, 0.03)
        # conveyor at the front: pallets arrive here
        for i in range(10):
            self.rod(0.12, 2.8, (RACK_X + 0.5, -4.6 + i * 0.7, 0.85), self.steel, None, "x", 18)
        for x in (RACK_X - 0.95, RACK_X + 1.95):
            self.box("cs", (0.14, 7.4, 0.5), (x, -1.4, 0.75), self.blue, 0.03)
        # crane: base, two masts, carriage with forks
        self.crane = S.empty("crane")
        self.box("base", (1.1, 7.0, 0.8), (0, 0, 0.7), self.shell, 0.12, parent=self.crane)
        self.box("bl", (1.14, 6.4, 0.08), (0, 0, 0.72), self.cy, 0.02, parent=self.crane)
        for y in (-2.8, 2.8):
            self.rod(0.34, 0.36, (0, y, 0.42), self.dark, self.crane, "x")
        for y in (-2.0, 2.0):
            self.box("mast", (0.75, 0.62, TOPZ + 1.4), (0, y, TOPZ / 2 + 1.5), self.gold, 0.06, parent=self.crane)
            self.box("ml", (0.06, 0.06, TOPZ), (-0.4, y - 0.33 if y < 0 else y + 0.33, TOPZ / 2 + 1.5), self.cy, 0.01, parent=self.crane)
        self.box("cap", (0.8, 5.0, 0.6), (0, 0, TOPZ + 2.1), self.shell, 0.08, parent=self.crane)
        self.box("cab", (0.9, 1.0, 2.4), (0, -3.0, 2.2), self.shell, 0.1, parent=self.crane)   # electric cabinet
        self.box("cs", (0.5, 0.04, 0.3), (0, -3.52, 2.7), self.green, 0.01, parent=self.crane)
        self.car = S.empty("car", parent=self.crane)
        self.box("deck", (2.9, 3.0, 0.2), (0, 0, -0.42), self.shell, 0.05, parent=self.car)
        for y in (-1.6, 1.6):
            self.box("side", (1.2, 0.14, 2.2), (0, y, 0.6), self.dark, 0.05, parent=self.car)
            self.box("sl", (1.24, 0.05, 0.07), (0, y * 1.05, 1.5), self.yel, 0.01, parent=self.car)
        self.mid = S.empty("mid", parent=self.car)
        self.forks = S.empty("forks", parent=self.car)
        for y in (-0.5, 0.5):
            self.box("f0", (2.7, 0.34, 0.12), (0, y, -0.26), self.dark, 0.02, parent=self.car)
            self.box("f1", (2.7, 0.28, 0.08), (0, y, -0.16), self.steel, 0.02, parent=self.mid)
            self.box("f2", (2.8, 0.22, 0.1), (0, y, -0.05), self.yel, 0.02, parent=self.forks)
        # arrows that run up the mast while the pallet comes down: power going back
        self.arrows = [S.empty(f"ar{i}", parent=self.crane) for i in range(7)]
        for a in self.arrows:
            for s in (-1, 1):
                self.box("ch", (0.1, 0.75, 0.16), (-0.46, -2.0 + s * 0.24, 0), self.green, 0.02, parent=a, rot=(s * -0.8, 0, 0))

    def load(self, name, mats, layers):
        """Pallet with boxes as one mesh; origin at the bottom."""
        p = [((2.8, 0.3, 0.06), (0, -0.8 + i * 0.4, 0.33), self.wood) for i in range(5)]
        p += [((0.26, 1.92, 0.24), (x, 0, 0.18), self.wood) for x in (-1.25, 0, 1.25)]
        h = 2.7 / layers
        for l in range(layers):
            for ix in range(3):
                for iy in range(2):
                    p.append(((0.88, 0.9, h - 0.05), (-0.93 + ix * 0.93, -0.47 + iy * 0.94, 0.37 + (l + 0.5) * h), mats[(ix + iy + l) % 2]))
                    p.append(((0.3, 0.02, 0.2), (-0.8 + ix * 0.93, -0.925, 0.45 + (l + 0.5) * h), self.carton_mats()["white"])) if iy == 0 else None
        return self.merged(name, p)

    def run(self, ts, shot):
        y, z = kf(ts, [(t, Vector(v)) for t, v in MOVE])
        f = kf(ts, FORK)
        self.crane.location = (0, y, 0)
        self.car.location = (0, 0, z + 0.05)
        self.forks.location, self.mid.location = (f * RACK_X, 0, 0), (f * RACK_X * 0.5, 0, 0)
        on = Vector((f * RACK_X, y, z))
        self.gold_load.location = on if ts < 11.9 else (RACK_X, *cell(*IN))
        self.teal_load.location = on if ts > 21.8 else (-RACK_X, *cell(*OUT))
        self.hide(self.racks[-1], shot in ("hero", "drive", "wide", "double", "down", "fork"))   # cut away, to see the crane
        self.hide(self.racks[1], shot == "rule")
        for i, a in enumerate(self.arrows):
            a.location = (0, 0, z + 2.5 + ((i + self.lt * 1.6) % 7) * 1.5)
            self.hide(a, shot != "down")
        self.now = Vector((0, y, z))

    def lamp_places(self, shot):
        for o, e in zip(self.lamps, (1.0, 0.7)):
            o.data.energy = self.lamp_power * e * {"wide": 45, "hero": 14}.get(shot, 1)
        if shot == "aisle":
            return (-0.8, -9, 5), (0.8, 7, 7)
        if shot == "rule":
            return (6, -6, 8), (4, 5, 6)
        if shot == "wide":
            return (-60, -20, 30), (-50, 30, 10)
        if shot == "hero":
            return (-30, -14, 2), (-24, 6, -14)
        return super().lamp_places(shot)

    def view(self, shot, k, ts, t):
        y, z = self.now.y, self.now.z
        if shot == "hero":                      # low beside the rack, looking up at the whole height
            return (-36.0 + 3.0 * k, -15.0, 3.6), (0, 16.0 + 2.0 * k, 24.0 + 5.0 * k), 26
        if shot == "aisle":                     # inside the aisle, the crane comes closer
            return (-1.2 + 0.3 * k, y - 15.0 + 1.5 * k, z + 4.6), (0.1, y, z + 1.0), 30
        if shot == "drive":                     # left rack cut away: diagonal move
            return (-31.0 + 2 * k, y - 9.0, z + 5.0), (0.0, y, z + 1.5), 35
        if shot == "fork":
            return (-13.0 + 1.2 * k, y - 4.4, z + 4.4), (1.4, y, z + 0.8), 35
        if shot == "down":
            return (-13.0 + 1.0 * k, y - 7.0, z + 5.6), (0, y, z + 3.4), 35
        if shot == "wide":
            return (-92.0 + 4 * k, 30.0, 40.0), (0, 42.0, 40.0), 32
        if shot == "double":
            return (-21.0, y - 8.0, z + 5.0), (0, y, z + 1.2), 35
        if shot == "rule":
            return (15.0 - 1.0 * k, y - 6.0, z + 4.4), (-0.8, y, z + 1.0), 35
        return self.nexo_view(shot, k, t)
