"""Why a walking robot can't just be switched off, for scripts with `"scene": "safestop"`.

Two sets share the floor: a living room with a humanoid robot (and a person who holds it up), and a bolted-down robot
arm that simply freezes. The robot, the room and the arm are generic, made-up designs: no maker's product or footage is
copied. Scale: 2.4 units = 1 metre.
Shots: kick | cut | arm | balance | lifted | swing | kneel | off | nexo | panel.
"""
import math
from types import SimpleNamespace

import bpy
from mathutils import Vector

import scene3d as S
from machine3d import MachineWorld, kf
from robots3d import Figure

LIFT = 0.62                                  # how far the person holds the robot off the floor
HELD = ("kick", "lifted", "swing")
REST = {-1: (-0.78, 0.22, 2.2), 1: (0.78, 0.22, 2.2)}      # hands of a figure that just stands
CYAN, AMBER, RED = (0.0, 0.79, 1.0, 1), (1.0, 0.5, 0.0, 1), (1.0, 0.05, 0.03, 1)


def mix(a, b, f):
    return tuple(p + (q - p) * f for p, q in zip(a, b))


class SafeStopWorld(MachineWorld):
    shots = {n: (0.0, 1.0) for n in ("kick", "cut", "arm", "balance", "lifted", "swing", "kneel", "off", "nexo", "panel")}
    nexo, lamp_power = (-3.6, -4.6), 1500

    # ------------------------------------------------------------ building
    def frame(self):
        self.strips = [o for o in bpy.data.objects if o.name.startswith("strip")]     # factory lights: only for the arm
        self.room, self.cell = S.empty("room"), S.empty("cell")
        self.build_room()
        self.build_cell()
        self.glowm = S.mat_emit("robot_light", CYAN, 4)      # eyes and chest light: colour shows the robot's state
        self.bot = Figure(SimpleNamespace(cy=self.glowm, wht=self.wht), "bot")
        self.person = Figure(self, "person", person=True)
        self.home_clothes()
        self.marks()

    def home_clothes(self):
        """The shared person wears a safety vest and a cap: here it's a sweater and hair."""
        for o in list(self.person.root.children_recursive):
            if o.name.startswith("strip"):
                bpy.data.objects.remove(o)
        for name, col in (("personv", (0.5, 0.07, 0.06, 1)), ("personc", (0.05, 0.028, 0.018, 1))):
            m = next(m for m in bpy.data.materials if m.name.startswith(name))
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = col

    def build_room(self):
        r, b, P = self.room, self.box, S.mat_plastic
        wall, trim = P("wall", (0.035, 0.05, 0.095, 1), 0.9, 0.0), P("trim", (0.12, 0.15, 0.22, 1), 0.7, 0.0)
        sofa, cush = P("sofa", (0.05, 0.16, 0.22, 1), 0.95, 0.0), P("cush", (0.75, 0.36, 0.05, 1), 0.95, 0.0)
        rug, rug2 = P("rug", (0.1, 0.14, 0.25, 1), 1.0, 0.0), P("rug2", (0.28, 0.34, 0.46, 1), 1.0, 0.0)
        plant, pot = P("plant", (0.03, 0.22, 0.08, 1), 0.8, 0.0), P("pot", (0.5, 0.5, 0.52, 1), 0.7, 0.0)
        warm = S.mat_emit("warm", (1.0, 0.55, 0.2, 1), 5)
        night = S.mat_emit("night", (0.012, 0.035, 0.1, 1), 1.0)
        # floor boards, back wall with a window, side walls
        self.merged("boards", [((2.36, 0.56, 0.06), (-10.6 + 2.4 * i + 1.2 * (j % 2), -9.7 + 0.6 * j, 0.03),
                               self.boards()[(i * 5 + j * 3) % 3]) for i in range(10) for j in range(27)], r)
        b("wl", (24, 0.3, 24), (0, 6.6, 12), wall, 0.02, r)
        for x in (-11.5, 11.5):
            b("ws", (0.3, 17, 24), (x, -1.6, 12), wall, 0.02, r)
        b("sk", (24, 0.12, 0.45), (0, 6.4, 0.25), trim, 0.03, r)
        b("win", (5.4, 0.06, 4.0), (4.2, 6.42, 5.6), night, 0.01, r)
        for x in (1.5, 4.2, 6.9):
            b("wf", (0.16, 0.16, 4.2), (x, 6.36, 5.6), trim, 0.03, r)
        for z in (3.55, 7.65):
            b("wf", (5.6, 0.2, 0.18), (4.2, 6.36, z), trim, 0.03, r)
        lit = []                                 # city lights behind the window
        for i in range(46):
            x, z = 1.8 + (i * 0.731) % 4.9, 3.8 + ((i * 0.377) % 1.0) ** 2 * 2.6
            lit.append(((0.09, 0.02, 0.13), (x, 6.37, z), self.yel if i % 3 else self.cy))
        self.merged("city", lit, r)
        for x, z, w, h, m in ((-5.6, 6.6, 1.7, 2.2, cush), (-3.4, 6.9, 1.3, 1.6, rug2), (-7.6, 6.7, 1.2, 1.6, sofa)):
            b("pf", (w + 0.16, 0.1, h + 0.16), (x, 6.38, z), trim, 0.02, r)
            b("pp", (w - 0.2, 0.06, h - 0.2), (x, 6.31, z), m, 0.02, r)
        # rug
        self.rod(3.9, 0.05, (0, 0, 0.085), rug, r, seg=96)
        self.rod(3.3, 0.05, (0, 0, 0.092), rug2, r, seg=96)
        self.rod(3.1, 0.05, (0, 0, 0.1), rug, r, seg=96)
        # sofa
        b("sb", (6.4, 2.2, 0.75), (-5.6, 4.7, 0.65), sofa, 0.2, r)
        b("sr", (6.4, 0.7, 2.2), (-5.6, 5.7, 1.5), sofa, 0.25, r)
        for x in (-8.7, -2.5):
            b("sa", (0.7, 2.3, 1.6), (x, 4.7, 1.0), sofa, 0.25, r)
        for x in (-7.1, -4.1):
            b("sc", (2.8, 1.8, 0.45), (x, 4.5, 1.2), sofa, 0.18, r)
        for x, a in ((-7.8, 0.25), (-3.5, -0.2)):
            b("cu", (1.1, 0.4, 1.1), (x, 5.05, 1.85), cush, 0.18, r, (-0.25, a, 0))
        # floor lamp, plant, shelf
        self.rod(0.6, 0.1, (8.6, 4.4, 0.12), self.dark, r)
        self.rod(0.06, 5.2, (8.6, 4.4, 2.7), self.steel, r)
        self.rod(0.75, 1.0, (8.6, 4.4, 5.5), warm, r, seg=48)
        self.rod(0.55, 1.0, (0.4, 5.4, 0.55), pot, r, seg=40)
        for i in range(11):
            a = i * 2.4
            o = S.sphere("lf", 0.5, plant, (0.4 + 0.45 * math.cos(a), 5.35 + 0.35 * math.sin(a), 1.7 + 0.17 * i),
                         (0.32, 0.9, 0.5), r, 16)
            o.rotation_euler = (0.7 * math.sin(a), 0.6 * math.cos(a), a)
        # low table with a cup, and a chair: these get kicked
        self.table = S.empty("table", parent=r)
        b("tt", (2.6, 1.5, 0.14), (0, 0, 1.12), self.wood, 0.05, self.table)
        for x in (-1.1, 1.1):
            for y in (-0.55, 0.55):
                b("tl", (0.13, 0.13, 1.05), (x, y, 0.55), self.dark, 0.03, self.table)
        self.rod(0.15, 0.3, (0.5, 0.1, 1.34), self.wht, self.table, seg=24)
        self.chair = S.empty("chair", parent=r)
        b("cs", (1.15, 1.15, 0.16), (0, 0, 1.2), cush, 0.06, self.chair)
        b("cb", (1.15, 0.14, 1.3), (0, 0.55, 2.0), cush, 0.06, self.chair)
        for x in (-0.48, 0.48):
            for y in (-0.48, 0.48):
                b("cl", (0.12, 0.12, 1.2), (x, y, 0.6), self.wood, 0.03, self.chair)

    def boards(self):
        if not hasattr(self, "_boards"):
            self._boards = [S.mat_plastic(f"board{i}", (*c, 1), 0.75, 0.0)
                            for i, c in enumerate(((0.13, 0.085, 0.055), (0.16, 0.105, 0.065), (0.11, 0.07, 0.048)))]
        return self._boards

    def build_cell(self):
        """Robot arm on a base that is bolted to the floor, with a brake light on every joint."""
        c, b = self.cell, self.box
        b("pl", (2.8, 2.8, 0.16), (0, 1, 0.08), self.steel, 0.04, c)
        for x in (-1.1, 1.1):
            for y in (-0.1, 2.1):
                self.rod(0.19, 0.16, (x, y, 0.24), self.dark, c, seg=6)
                self.rod(0.1, 0.34, (x, y, 0.3), self.gold, c, seg=20)
        self.rod(0.95, 0.4, (0, 1, 0.36), self.dark, c, seg=48)
        self.rod(0.72, 1.3, (0, 1, 1.2), self.blue, c, seg=48)
        self.turret = S.rounded_box("tur", (1.2, 1.2, 1.0), 0.25, self.shell, parent=c)
        self.turret.location = (0, 1, 2.2)
        self.ar = self.arm(2.6, 2.4, 0.32)
        self.brakel = S.mat_emit("brake_light", CYAN, 4)
        for o in (self.ar["up"], self.ar["fore"], *self.ar["j"], *self.ar["ring"]):
            o.parent = c
        for o in self.ar["ring"]:
            o.data.materials[0] = self.brakel
            o.scale = (1.12, 1.12, 0.9)
        self.grip = S.empty("grip", parent=c)
        b("gp", (1.3, 0.9, 0.16), (0, 0, -0.5), self.dark, 0.04, self.grip)
        self.rod(0.17, 0.6, (0, 0, -0.25), self.steel, self.grip)
        b("bx", (1.5, 1.2, 1.0), (0, 0, -1.09), self.wood, 0.04, self.grip)
        b("tp", (1.52, 0.2, 1.02), (0, 0, -1.09), self.gold, 0.03, self.grip)
        for x in (-4.2, 4.2):                    # table on each side
            b("tb", (2.4, 2.2, 0.14), (x, 0.2, 1.35), self.steel, 0.04, c)
            for dx in (-1, 1):
                b("tg", (0.16, 1.9, 1.3), (x + dx, 0.2, 0.66), self.blue, 0.03, c)
        for x in range(-7, 8):                   # yellow line round the cell
            b("ln", (0.62, 0.12, 0.02), (x, -2.6, 0.02), self.yel, 0.004, c)

    def marks(self):
        """Balance picture on the rug: the safe area under the feet and the point where the weight presses."""
        self.safe = [self.box("sf", s, p, self.cy, 0.01, self.room) for s, p in
                     (((1.5, 0.07, 0.03), (0, -0.55, 0.15)), ((1.5, 0.07, 0.03), (0, 0.75, 0.15)),
                      ((0.07, 1.37, 0.03), (-0.75, 0.1, 0.15)), ((0.07, 1.37, 0.03), (0.75, 0.1, 0.15)))]
        self.dot = self.rod(0.17, 0.05, (0, 0, 0.17), self.yel, self.room)
        self.plumb = [self.rod(0.03, 0.17, (0, 0, 0.45 + 0.34 * i), self.yel, self.room, seg=10) for i in range(6)]
        self.nofloor = [self.box("nf", (0.08, 0.08, 0.2), (0, 0, 0), self.red, 0.01, self.room) for _ in range(6)]

    # ------------------------------------------------------------ movement
    def light(self, mat, col, power=4.0):
        e = next(n for n in mat.node_tree.nodes if n.type == "EMISSION")
        e.inputs["Color"].default_value, e.inputs["Strength"].default_value = col, power

    def run(self, ts, shot):
        cell = shot == "arm"
        self.hide(self.room, cell)
        self.hide(self.cell, not cell)
        for o in self.strips:
            o.hide_render = not cell
        self.hide(self.bot.root, cell)
        self.hide(self.person.root, shot not in HELD)
        for o in (*self.safe, self.dot, *self.plumb):
            o.hide_render = shot != "balance"
        for o in self.nofloor:
            o.hide_render = shot != "lifted"
        self.chair.location, self.chair.rotation_euler = (3.5, 1.3, 0.06), (0, 0, -0.5)
        self.table.location, self.table.rotation_euler = (-3.9, 1.4, 0.06), (0, 0, 0.15)
        if cell:
            self.run_arm(ts)
        elif shot in HELD:
            self.run_held(ts, shot)
        elif shot == "cut":
            self.run_cut(ts)
        elif shot == "balance":
            self.run_balance(ts)
        else:
            self.run_kneel(ts if shot == "kneel" else 9.0, 9.0 if shot in ("nexo", "panel") else ts if shot == "off" else -1)

    def run_arm(self, ts):
        stop = 1.15                              # the power is cut here: brakes on, nothing moves any more
        q = min(ts, stop)
        x = -3.4 + 4.3 * S.ease(q / 1.9)
        z = 4.0 + 0.9 * math.sin(math.pi * min(1, q / 1.9))
        wrist = Vector((x, -0.9, z))
        self.turret.rotation_euler = (0, 0, self.set_arm(self.ar, Vector((0, 1, 2.6)), wrist))
        self.grip.location = wrist
        self.light(self.brakel, RED if ts > stop else CYAN, 5)

    def run_held(self, ts, shot):
        """The person holds the robot round the waist; its feet look for a floor that isn't there."""
        w, amp = 7.4, {"kick": 1.0, "lifted": 0.35, "swing": 0.95}[shot]
        up = LIFT * (S.ease(ts / 1.1) if shot == "lifted" else 1.0)
        amp *= S.ease((ts - 0.9) / 0.8) if shot == "lifted" else 1.0
        feet = {}
        for s in (-1, 1):
            a = ts * w + (0 if s < 0 else math.pi)
            feet[s] = (s * 0.27, 0.15 + 0.95 * amp * math.sin(a), up + 0.08 + amp * (0.32 + 0.42 * max(0, math.sin(a + 0.5))))
        sway = 0.1 * amp * math.sin(ts * w * 0.5)
        hands = {s: (s * (0.95 + 0.25 * amp), 0.35 + 0.45 * amp * math.sin(ts * w + s), 2.75 + 0.5 * amp * math.cos(ts * w * 0.9 + s))
                 for s in (-1, 1)}
        yaw = -math.pi / 2 + sway                # faces +x, so the camera sees the legs from the side
        self.bot.pose((0.35, 0.0), yaw, feet, hands, lean=0.12 + 0.08 * amp * math.sin(ts * w), drop=-up, turn=sway)
        self.light(self.glowm, AMBER, 5)
        pf = {-1: (-0.36, 0.35 + 0.04 * math.sin(ts * 5), 0.0), 1: (0.36, -0.42, 0.0)}
        ph = {s: (s * 0.33, 0.95, 2.85 + up * 0.35) for s in (-1, 1)}
        self.person.pose((-0.62 + 0.5 * sway, 0.0), yaw - sway * 0.5, pf, ph, lean=-0.1 - 0.5 * abs(sway), drop=0.16)
        if shot == "kick":                       # the chair goes over in the first second
            f = S.ease((ts - 0.35) / 0.55)
            self.chair.location = (2.75 + 1.1 * f, 0.15, 0.06 + 0.45 * f)
            self.chair.rotation_euler = (0, 1.5 * f, -math.pi / 2 + 0.2)
        elif shot == "swing":
            self.chair.location, self.chair.rotation_euler = (3.9, 0.15, 0.51), (0, 1.5, -math.pi / 2 + 0.2)
        for i, o in enumerate(self.nofloor):     # dashes between the feet and the rug
            o.location = (0.15 + 0.4 * (i % 2), -0.27 if i % 2 else 0.27, 0.2 + 0.26 * (i // 2))
            o.hide_render = shot != "lifted" or ts < 1.0 or o.location.z > up

    def run_cut(self, ts):
        """Power off while it stands: the knees give way, then it falls forward."""
        off = 0.55
        t = ts - off
        self.light(self.glowm, CYAN, 4 if t < 0 else 0.0)
        buckle = kf(t, [(0, 0.0), (0.45, 0.75), (0.85, 0.0)])
        p = min(1.0, max(0.0, (t - 0.2) / 0.62)) ** 2
        bounce = 0.07 * math.exp(-5 * max(0, t - 0.82)) * abs(math.sin(14 * max(0, t - 0.82)))
        feet = {s: (s * 0.27, 0.0, 0.08) for s in (-1, 1)}
        hands = {s: mix(REST[s], (s * 0.95, 0.12, 3.3), p) for s in (-1, 1)}
        yaw = -math.pi / 2 - 0.35
        self.bot.pose((-1.6, 0.0), yaw, feet, hands, lean=0.25 * buckle, drop=buckle)
        r = self.bot.root
        r.rotation_euler = (-math.pi / 2 * (p - bounce), 0, yaw)
        r.location.z = r.location.z * (1 - p) + (0.46 + bounce) * p

    def run_balance(self, ts):
        x = 0.42 * math.sin(ts * 2.3) + 0.14 * math.sin(ts * 5.1)
        y = 0.16 * math.sin(ts * 3.1 + 1)
        feet = {s: (s * 0.42 - x, 0.05 - y, 0.08) for s in (-1, 1)}
        hands = {s: (s * (1.0 + 0.2 * abs(x)) - 0.7 * x, 0.3, 2.5 - 0.9 * s * x) for s in (-1, 1)}
        self.bot.pose((x, y), 0.0, feet, hands, lean=0.05 - 0.3 * y, drop=0.14)
        self.bot.root.rotation_euler = (0, 0, math.pi)     # towards the camera
        self.bot.root.location = (-x, -y, self.bot.root.location.z)
        self.light(self.glowm, CYAN, 4)
        self.dot.location = (-x, -y, 0.17)
        for i, o in enumerate(self.plumb):
            o.location = (-x, -y, 0.45 + 0.34 * i)

    def run_kneel(self, ts, off):
        """Safe stop: slow last step, down on one knee, then the lights go out."""
        w, k = S.ease(ts / 1.0), S.ease((ts - 0.8) / 1.3)
        x = -0.9 * (1 - w)
        stand = {-1: (-0.27, 0.0, 0.08), 1: (0.27, 0.0, 0.08)}
        step = 0.3 * math.sin(math.pi * w)
        stand[1] = (0.27, 0.3 * step, 0.08 + 0.5 * step)
        knee = {-1: (-0.3, 0.92, 0.08), 1: (0.3, -1.0, 0.12)}
        feet = {s: mix(stand[s], knee[s], k) for s in (-1, 1)}
        hands = {-1: mix(REST[-1], (-0.42, 0.85, 2.2), k), 1: mix(REST[1], (0.6, 0.5, 1.75), k)}
        self.bot.pose((x, 0.0), -math.pi / 2 - 0.55, feet, hands, lean=0.28 * k, drop=0.04 + 0.92 * k)
        self.light(self.glowm, CYAN, 4 * (1 - S.ease((off - 0.5) / 0.7)) if off >= 0 else 4)

    # ------------------------------------------------------------ cameras
    def lamp_places(self, shot):
        if shot == "arm":
            return (-6, -8, 7), (7, -6, 6)
        return (-5, -7, 6), (6, -6, 5)

    def view(self, shot, k, ts, t):
        if shot == "kick":
            return (1.8 - 0.6 * k, -9.6 + 1.2 * k, 3.2), (0.95, 0.2, 2.45), 30
        if shot == "cut":
            return (0.9 - 0.5 * k, -10.0 + 0.8 * k, 3.4 - 0.5 * k), (-0.3 + 0.6 * k, 0.1, 2.0 - 0.45 * k), 31
        if shot == "arm":
            return (4.2 - 1.4 * k, -10.6 + 0.9 * k, 4.6), (-0.3, 0.6, 2.7), 28
        if shot == "balance":
            return (2.6 - 1.6 * k, -9.4 + 0.8 * k, 4.4), (0, 0, 2.0), 32
        if shot == "lifted":
            return (1.6 - 0.8 * k, -9.4 + 0.4 * k, 2.0), (0.25, 0, 3.05), 31
        if shot == "swing":
            return (4.0 - 1.4 * k, -9.6 + 0.6 * k, 2.4), (0.4, 0, 3.15), 31
        if shot == "kneel":
            return (1.9 - 0.8 * k, -10.2 + 1.1 * k, 3.3), (0.1, 0, 2.0), 33
        if shot == "off":
            return (2.6 - 0.6 * k, -7.4 + 0.7 * k, 3.0), (0.25, 0, 1.75), 35
        return self.nexo_view(shot, k, t)
