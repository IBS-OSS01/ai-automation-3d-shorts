"""Original 3D robot palletiser, for scripts with `"scene": "palletiser"`.

Two sets share the floor: a robot cell that builds a pallet from a conveyor, and two test stacks under the same weight.
The left stack is laid like bricks (every other layer is turned), the right one has every box corner on a corner.
Boxes are 60 x 40 x 30 cm on a 120 x 100 cm pallet, five in a layer. The robot places one box every 3.6 s (1,000 an hour).
Shots: bricks | corner | column | film | hero | grip | place | over | rule | nexo | panel.
"""
import math
import random

from mathutils import Vector

import scene3d as S
from machine3d import MachineWorld, kf

BOX = (1.44, 0.96, 0.72)
LAYER = [(-0.72, -0.72, 0), (0.72, -0.72, 0), (-0.96, 0.48, 1), (0, 0.48, 1), (0.96, 0.48, 1)]   # x, y, turned
TOP = 0.42                                   # height of the pallet
CYCLE, DONE = 3.6, 11                        # seconds a box, boxes already on the pallet at time 0
PICK, PAL, BASE = Vector((-3.1, 4.0, 1.5)), Vector((2.7, 4.0, 0)), Vector((0.1, 7.2, 2.7))
TOOL = 0.95
TEST = ("bricks", "corner", "column", "film", "rule")


class PalletiserWorld(MachineWorld):
    shots = {"bricks": (0.0, 1.0), "corner": (0.0, 1.0), "column": (0.0, 1.0), "film": (0.0, 1.0), "rule": (0.0, 1.0),
             "hero": (0.9, 1.0), "grip": (CYCLE * 0.02, 0.35), "place": (CYCLE * 1.5, 0.5), "over": (CYCLE * 4, 1.6),
             "nexo": (CYCLE * 6, 1.0), "panel": (CYCLE * 6, 1.0)}
    lamp_power = 2600

    # ------------------------------------------------------------ building
    def carton(self, parent, i):
        C = self.carton_mats()
        r = S.empty(f"c{i}", parent=parent)
        self.box("bx", (BOX[0] - 0.03, BOX[1] - 0.03, BOX[2] - 0.02), (0, 0, BOX[2] / 2), C["kraft" if i % 3 else "dkraft"], 0.03, parent=r)
        self.box("tp", (BOX[0] - 0.02, 0.14, BOX[2] - 0.012), (0, 0, BOX[2] / 2), C["tape"], 0.004, parent=r)
        for s in (-1, 1):
            self.box("lb", (0.4, 0.01, 0.26), (0.35, s * (BOX[1] / 2 - 0.012), BOX[2] / 2 - 0.08), C["white"], 0.002, parent=r)
        return r

    def pallet(self, parent, loc):
        p = [((0.3, 2.4, 0.06), (-1.29 + i * 0.43, 0, 0.39), self.wood) for i in range(7)]
        p += [((2.88, 0.24, 0.22), (0, y, 0.25), self.wood) for y in (-1.08, 0, 1.08)]
        p += [((2.88, 0.24, 0.06), (0, y, 0.1), self.wood) for y in (-1.08, 0, 1.08)]
        return self.merged("pallet", p, parent, loc)

    def frame(self):
        self.cell, self.test = S.empty("cell"), S.empty("test")
        self.build_test()
        self.build_cell()

    def build_test(self):
        rng = random.Random(4)
        self.stacks = []
        for n, x in enumerate((-2.35, 2.35)):
            root = S.empty(f"st{n}", loc=(x, 4.0, 0), parent=self.test)
            self.pallet(root, (0, 0, 0))
            boxes = []
            for l in range(5):
                turn = -1 if n == 0 and l % 2 else 1
                for i, (bx, by, q) in enumerate(LAYER):
                    b = self.carton(root, l * 5 + i)
                    b.rotation_euler = (0, 0, math.pi / 2 * q)
                    lines = []
                    for sx in (-1, 1):
                        for sy in (-1, 1):
                            lines.append(self.box("ln", (0.07, 0.07, BOX[2] - 0.05), (sx * (BOX[0] / 2 - 0.02), sy * (BOX[1] / 2 - 0.02), BOX[2] / 2),
                                                  self.red if n == 0 else self.cy, 0.01, parent=b))
                    boxes.append((b, l, bx * turn, by * turn, rng.uniform(-1, 1), lines))
            top = S.empty(f"w{n}", parent=root)
            self.box("pl", (3.0, 2.5, 0.16), (0, 0, 0.08), self.steel, 0.03, parent=top)
            self.box("wt", (2.2, 1.7, 0.95), (0, 0, 0.64), self.dark, 0.08, parent=top)
            self.box("ws", (2.24, 1.74, 0.12), (0, 0, 0.64), self.yel, 0.03, parent=top)
            self.stacks.append((boxes, top))
        self.wrap = S.empty("wrap", loc=(2.35, 4.0, TOP - 0.2), parent=self.test)
        self.box("fl", (2.96, 2.48, 3.75), (0, 0, 1.875), self.glass("film", (0.3, 0.75, 1.0), 0.22), 0.12, parent=self.wrap)
        for i in range(9):
            self.box("fr", (2.99, 2.51, 0.03), (0, 0, 0.25 + i * 0.41), self.glass(f"filmr{i}", (0.7, 0.92, 1.0), 0.5), 0.01, parent=self.wrap)
        self.edge = S.empty("edge", loc=(2.35, 4.0, TOP + 5 * BOX[2] + 0.05), parent=self.test)
        for s in (-1, 1):
            self.box("e", (3.0, 0.07, 0.07), (0, s * 1.24, 0), self.yel, 0.01, parent=self.edge)
            self.box("e", (0.07, 2.5, 0.07), (s * 1.48, 0, 0), self.yel, 0.01, parent=self.edge)

    def build_cell(self):
        c = self.cell
        self.pallet(c, PAL)
        self.boxes = [self.carton(c, i) for i in range(25)]
        self.queue = [self.carton(c, 30 + i) for i in range(7)]
        # infeed conveyor
        self.box("cf", (13.4, 1.5, 0.24), (-9.0, PICK.y, PICK.z - 0.2), self.dark, 0.05, parent=c)
        for i in range(30):
            self.rod(0.09, 1.2, (-15.3 + i * 0.44, PICK.y, PICK.z - 0.09), self.steel, c, "y", 16)
        for s in (-1, 1):
            self.box("cg", (13.4, 0.08, 0.3), (-9.0, PICK.y + s * 0.74, PICK.z - 0.1), self.blue, 0.02, parent=c)
            self.box("cl", (13.4, 0.03, 0.05), (-9.0, PICK.y + s * 0.79, PICK.z - 0.05), self.cy, 0.01, parent=c)
        self.box("cs", (0.12, 1.4, 0.4), (PICK.x + 0.82, PICK.y, PICK.z + 0.1), self.yel, 0.02, parent=c)
        for x in (-14, -9, -4):
            self.box("ck", (0.2, 1.3, PICK.z - 0.3), (x, PICK.y, (PICK.z - 0.3) / 2), self.dark, 0.03, parent=c)
        # robot
        for r, h, z, m in ((1.15, 0.3, 0.15, self.dark), (0.8, 1.6, 1.1, self.joint), (0.88, 0.12, 1.95, self.cy)):
            self.rod(r, h, (BASE.x, BASE.y, z), m, c, seg=48)
        self.tur = S.rounded_box("tur", (1.3, 1.3, 1.1), 0.3, self.shell, parent=c)
        self.tur.location = (BASE.x, BASE.y, 2.45)
        self.a = self.arm(3.5, 3.5, 0.36)
        for o in (self.a["up"], self.a["fore"], *self.a["j"], *self.a["ring"]):
            o.parent = c
        self.tool = S.empty("tool", parent=c)
        self.box("tb", (1.2, 0.8, 0.16), (0, 0, 0.2), self.dark, 0.04, parent=self.tool)
        self.box("tl", (1.22, 0.05, 0.06), (0, -0.4, 0.2), self.cy, 0.01, parent=self.tool)
        self.rod(0.16, 0.75, (0, 0, 0.6), self.steel, self.tool)
        for x in (-0.42, 0, 0.42):
            for y in (-0.24, 0.24):
                self.rod(0.12, 0.14, (x, y, 0.06), self.rubber, self.tool, seg=20)
        # finished pallets behind the cell, painted safety line
        for x, y in ((9.4, 9.0), (9.4, 13.0), (13.4, 9.0), (13.4, 13.0), (-9.5, 12.5), (-13.5, 12.5)):
            parts = [((1.41, 0.93, 0.7) if not q else (0.93, 1.41, 0.7), (bx, by, TOP + (l + 0.5) * BOX[2]), self.carton_mats()["kraft" if (l + i) % 3 else "dkraft"])
                     for l in range(5) for i, (bx, by, q) in enumerate(LAYER)]
            self.merged("full", parts, c, (x, y, 0))
            self.pallet(c, (x, y, 0))
        for s in (-1, 1):
            self.box("sl", (0.12, 9.5, 0.012), (0.4 + s * 5.6, 5.4, 0.01), self.yel, 0.004, parent=c)
        self.box("sl", (11.2, 0.12, 0.012), (0.4, 0.7, 0.01), self.yel, 0.004, parent=c)

    # ------------------------------------------------------------ animation
    def run(self, ts, shot):
        test = shot in TEST
        self.hide(self.cell, test)
        self.hide(self.test, not test)
        if test:
            return self.run_test(shot)
        n = max(0, int(ts // CYCLE))
        u = ts / CYCLE - n
        on = DONE + n
        up = Vector((0, 0, BOX[2]))

        def slot(i):
            x, y, q = LAYER[i % 5]
            return PAL + Vector((x, y, TOP + (i // 5) * BOX[2] + 0.005)), q
        high = max(PICK.z + 2.2, TOP + (min(on, 24) // 5 + 2.4) * BOX[2] + 0.3)
        a = PICK + up
        dst, q = slot(min(on, 24))
        b = dst + up
        a1, b1 = Vector((a.x, a.y, high)), Vector((b.x, b.y, high))
        tip = kf(u, [(0, a1), (0.12, a), (0.2, a), (0.32, a1), (0.55, b1), (0.68, b), (0.74, b), (0.84, b1), (1.0, a1)])
        yaw = kf(u, [(0.3, 0.0), (0.56, q * math.pi / 2), (0.82, q * math.pi / 2), (1.0, 0.0)])
        held = 0.18 < u < 0.71
        for i, o in enumerate(self.boxes):
            p, r = slot(i)
            o.location, o.rotation_euler = p, (0, 0, r * math.pi / 2)
            if i == on and held:
                o.location, o.rotation_euler = tip - up, (0, 0, yaw)
            self.hide(o, i > on or (i == on and u <= 0.18))
        adv = S.ease(max(0.0, (u - 0.3) / 0.45)) if u > 0.18 else 0.0
        for j, o in enumerate(self.queue):       # j = 0 waits at the stop until the robot takes it
            x = PICK.x - (j - (adv if u > 0.18 else 0)) * 1.75
            o.location = (x, PICK.y, PICK.z)
            self.hide(o, j == 0 and u > 0.18)
        self.tool.location, self.tool.rotation_euler = tip, (0, 0, yaw)
        self.tur.rotation_euler = (0, 0, self.set_arm(self.a, BASE, tip + Vector((0, 0, TOOL))))

    def run_test(self, shot):
        lt = self.lt
        for n, (boxes, top) in enumerate(self.stacks):
            s = S.ease((lt - 0.5) / 2.2) if shot == "bricks" else 0.0
            crush = [c * s * (1.0 if n == 0 else 0.08) for c in (0.42, 0.3, 0.15, 0.06, 0.02)]
            z = TOP
            for l in range(5):
                for b, lv, x, y, w, lines in boxes:
                    if lv == l:
                        c = crush[l]
                        b.location, b.scale = (x * (1 + 0.1 * c), y * (1 + 0.1 * c), z), (1 + 0.16 * c, 1 + 0.16 * c, 1 - c * (1 + 0.25 * w))
                        b.rotation_euler = (0.16 * c * w, 0.14 * c * w, b.rotation_euler.z)
                        for o in lines:
                            o.hide_render = shot not in ("corner", "column") or (n == 1) != (shot == "column")
                z += BOX[2] * (1 - crush[l])
            top.location = (0, 0, z + 0.02 + 1.4 * (1 - S.ease(lt / 0.55)) * (shot == "bricks"))
            top.rotation_euler = (0.035 * s * (n == 0), -0.06 * s * (n == 0), 0)
            self.hide(top, shot != "bricks")
        self.hide(self.wrap, shot != "film")
        self.wrap.scale = (1, 1, max(0.03, S.ease(lt / 2.2)))
        self.hide(self.edge, shot != "rule")

    def view(self, shot, k, ts, t):
        if shot == "bricks":
            return (-4.9 + 0.9 * k, -5.4 + 1.6 * k, 4.4), (-1.5 - 0.6 * k, 4.0, 1.75)
        if shot == "corner":
            return (-6.6 + 0.9 * k, -1.2 + 0.4 * k, 4.6), (-2.5, 3.6, 2.35)
        if shot == "column":
            return (6.6 - 0.9 * k, -1.4 + 0.3 * k, 4.6), (2.5, 3.6, 2.35)
        if shot == "film":
            return (6.2 - 1.2 * k, -3.0 + 0.4 * k, 4.2), (2.4, 3.9, 2.3)
        if shot == "rule":
            return (3.6 - 0.8 * k, 0.4 + 0.3 * k, 10.4 - 0.5 * k), (2.35, 3.7, 3.4)
        if shot == "hero":
            return (2.6 - 1.2 * k, -10.4 + 0.9 * k, 7.0), (0.3, 4.6, 2.7), 32
        if shot == "grip":
            return (-6.0 + 0.6 * k, -0.6 + 0.4 * k, 4.6), (PICK.x + 0.1, PICK.y, 2.7)
        if shot == "place":
            return (6.4 - 0.8 * k, -1.0 + 0.3 * k, 6.0), (PAL.x - 0.3, PAL.y, 2.9)
        if shot == "over":
            return (-3.0 + 1.4 * k, -4.6, 10.4), (0.1, 4.4, 1.9)
        return self.nexo_view(shot, k, t)
