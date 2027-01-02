"""Why kicking a ball is hard for a two-legged robot, for scripts with `"scene": "soccer"`.

A small pitch at night with two humanoid robots, a ball and a goal. The pictures show the one foot that carries the
robot, where its weight presses, how the other arm swings against the leg, and how far a ball rolls while a slow robot
still thinks. The robots and the pitch are generic, made-up designs: no maker's product or footage is copied.
Scale: 2.4 units = 1 metre.
Shots: match | foot | balance | swing | lean | ask | late | nexo | panel.
"""
import math
from types import SimpleNamespace

import bpy
from mathutils import Vector

import scene3d as S
from machine3d import M, MachineWorld, kf
from robots3d import Figure

CYAN, ORANGE = (0.0, 0.79, 1.0, 1), (1.0, 0.28, 0.0, 1)
GOAL, BALL = 15.0, 0.3                       # goal line (y), radius of the ball
HIT = 1.0                                    # seconds from the start of a kick until the foot meets the ball
V = Vector
REST = {-1: V((-0.8, 0.25, 2.25)), 1: V((0.8, 0.25, 2.25))}
# the kicking foot (right), the left hand, the right hand: points in the robot's own space
FOOT = [(0.0, V((0.3, -0.25, 0.1))), (0.62, V((0.42, -1.15, 0.95))), (HIT, V((0.3, 0.82, 0.14))), (1.28, V((0.12, 1.5, 1.0))),
        (1.7, V((0.3, 0.7, 0.6))), (2.3, V((0.42, 0.05, 0.05)))]
LEFT = [(0.0, REST[-1]), (0.62, V((-1.25, -0.35, 2.9))), (HIT, V((-0.95, 0.85, 3.0))), (1.28, V((-0.55, 1.05, 3.1))), (2.3, REST[-1])]
RIGHT = [(0.0, REST[1]), (0.62, V((0.95, 0.75, 2.9))), (HIT, V((1.2, -0.45, 2.8))), (1.28, V((1.25, -0.75, 2.8))), (2.3, REST[1])]
LEAN = [(0.0, 0.1), (0.62, 0.16), (HIT, -0.08), (1.28, -0.2), (2.3, 0.05)]
ROLL = [(0.0, 0.0), (0.62, -0.13), (1.28, -0.16), (2.3, 0.0)]


class SoccerWorld(MachineWorld):
    shots = {"match": (0.0, 1.0), "foot": (0.25, 0.42), "balance": (0.0, 1.0), "swing": (0.1, 0.5), "lean": (0.1, 0.5),
             "ask": (0.0, 1.0), "late": (0.0, 1.0), "nexo": (0.0, 1.0), "panel": (0.0, 1.0)}
    nexo, lamp_power = (-3.6, -4.6), 1900

    # ------------------------------------------------------------ building
    def hall(self):
        """Artificial grass in two shades, white lines, low boards and floodlights."""
        P = S.mat_plastic
        bpy.ops.mesh.primitive_plane_add(size=500, location=(0, 40, -0.02))
        S.obj_active().data.materials.append(P("ground", (0.02, 0.03, 0.05, 1), 0.95, 0.0))
        a, b, line = P("turf1", (0.02, 0.13, 0.055, 1), 0.95, 0.0), P("turf2", (0.014, 0.095, 0.04, 1), 0.95, 0.0), P("line", (0.75, 0.8, 0.82, 1), 0.9, 0.0)
        self.merged("turf", [((24, 3.0, 0.02), (0, -16.5 + 3 * i, 0.0), a if i % 2 else b) for i in range(13)])
        w = 0.14
        self.merged("lines", [((22, w, 0.012), (0, GOAL, 0.014), line), ((22, w, 0.012), (0, -14, 0.014), line),
                              ((w, 29, 0.012), (-11, 0.5, 0.014), line), ((w, 29, 0.012), (11, 0.5, 0.014), line),
                              ((12, w, 0.012), (0, GOAL - 5.5, 0.014), line), ((w, 5.5, 0.012), (-6, GOAL - 2.75, 0.014), line),
                              ((w, 5.5, 0.012), (6, GOAL - 2.75, 0.014), line)])
        board, edge = P("board", (0.02, 0.05, 0.12, 1), 0.8, 0.0), self.cy
        parts = []
        for x in (-12.6, 12.6):
            parts += [((0.2, 36, 1.7), (x, 2.5, 0.85), board), ((0.24, 36, 0.07), (x, 2.5, 1.74), edge)]
        parts += [((25.4, 0.2, 1.7), (0, 20.5, 0.85), board), ((25.4, 0.24, 0.07), (0, 20.5, 1.74), edge)]
        self.merged("boards", parts)
        lamp, mast = S.mat_emit("flood", (0.8, 0.9, 1, 1), 9), []
        for x, y in ((-11, 24), (11, 24), (-16, 8), (16, 8)):
            mast.append(((0.3, 0.3, 13), (x, y, 6.5), self.dark))
            mast.append(((3.4, 0.3, 1.9), (x, y, 13.4), self.dark))
            mast += [((0.85, 0.1, 0.6), (x - 1.05 + 1.05 * i, y - 0.2, 13.0 + 0.8 * j), lamp) for i in range(3) for j in range(2)]
        self.merged("masts", mast)
        # goal with a net
        post, net, g = P("post", (0.85, 0.87, 0.9, 1), 0.6, 0.0), P("net", (0.35, 0.4, 0.48, 1), 0.9, 0.0), []
        W, Hh, D = 3.9, 4.4, 2.2
        for x in (-W, W):
            g.append(((0.2, 0.2, Hh), (x, GOAL, Hh / 2), post))
        g.append(((2 * W + 0.2, 0.2, 0.2), (0, GOAL, Hh), post))
        for i in range(21):
            g.append(((0.025, 0.025, Hh), (-W + i * W / 10, GOAL + D, Hh / 2), net))
            g.append(((0.025, D, 0.025), (-W + i * W / 10, GOAL + D / 2, Hh), net))
        for i in range(12):
            z = i * Hh / 11
            g.append(((2 * W, 0.025, 0.025), (0, GOAL + D, z), net))
            g += [((0.025, D, 0.025), (x, GOAL + D / 2, z), net) for x in (-W, W)]
        for i in range(6):
            g += [((0.025, 0.025, Hh), (x, GOAL + i * D / 5, Hh / 2), net) for x in (-W, W)]
        self.merged("goal", g)

    def frame(self):
        self.lights = [S.mat_emit("team_a", CYAN, 4), S.mat_emit("team_b", ORANGE, 4)]
        self.a, self.b = (Figure(SimpleNamespace(cy=m, wht=self.wht), n) for m, n in zip(self.lights, ("ra", "rb")))
        bib = S.mat_plastic("bib", (0.75, 0.2, 0.01, 1), 0.7, 0.0)      # second robot: orange chest, so they're easy to tell apart
        for o in self.b.torso.children:
            if o.name.startswith("chest"):
                o.data.materials[0] = bib
        self.ball = self.make_ball("ball", S.mat_plastic("ballw", (0.85, 0.87, 0.9, 1), 0.6, 0.0), self.dark)
        ghost = self.glass("ghost", CYAN[:3], 0.35)
        self.ghost = self.make_ball("ghostball", ghost, ghost)
        # balance marks: box round the standing foot, and the point where the weight presses
        self.safe = S.empty("safe")
        for s, p in (((0.62, 0.07, 0.03), (0, -0.52, 0.05)), ((0.62, 0.07, 0.03), (0, 0.66, 0.05)),
                     ((0.07, 1.25, 0.03), (-0.31, 0.07, 0.05)), ((0.07, 1.25, 0.03), (0.31, 0.07, 0.05))):
            self.box("sf", s, p, self.cy, 0.01, self.safe)
        self.dot = self.rod(0.13, 0.04, (0, 0, 0.07), self.yel)
        self.plumb = [self.rod(0.03, 0.17, (0, 0, 0), self.yel, seg=10) for _ in range(6)]
        self.trail = [S.sphere("tr", 0.06, self.yel, (0, 0, -9), segs=12) for _ in range(22)]
        self.trail2 = [S.sphere("tc", 0.06, self.cy, (0, 0, -9), segs=12) for _ in range(22)]
        # one-metre measure on the grass
        self.ruler = S.empty("ruler")
        self.box("ru", (M, 0.09, 0.03), (M / 2, 0, 0.05), self.yel, 0.01, self.ruler)
        for x in (0, M):
            self.box("re", (0.09, 0.6, 0.03), (x, 0, 0.05), self.yel, 0.01, self.ruler)
        # a remote control that nobody holds, on a stand
        self.remote = S.empty("remote", (0, 0, 0))
        r = self.remote
        self.rod(0.07, 2.3, (0, 0, 1.15), self.steel, r)
        self.rod(0.55, 0.1, (0, 0, 0.06), self.dark, r)
        tilt = S.empty("tilt", (0, 0, 2.45), r)
        tilt.rotation_euler = (0.75, 0, 0)
        body = S.mat_plastic("pad", (0.14, 0.17, 0.24, 1), 0.7, 0.0)
        self.box("pb", (1.5, 0.75, 0.24), (0, 0, 0), body, 0.11, tilt)
        for s in (-1, 1):
            self.box("pg", (0.42, 0.8, 0.26), (s * 0.66, -0.3, -0.02), body, 0.12, tilt)
            self.rod(0.16, 0.1, (s * 0.3, -0.12, 0.15), self.dark, tilt)
            self.rod(0.11, 0.2, (s * 0.3, -0.12, 0.2), self.steel, tilt)
        for i, m in enumerate((self.yel, self.cy, self.red, self.green)):
            x, y = ((0.0, 0.11), (0.11, 0.0), (-0.11, 0.0), (0.0, -0.11))[i]
            self.rod(0.05, 0.08, (0.6 + x, 0.16 + y, 0.14), m, tilt, seg=16)

    def make_ball(self, name, mat, patch):
        root = S.empty(name)
        S.sphere(name + "s", BALL, mat, (0, 0, 0), parent=root, segs=40)
        if patch is not mat:
            g = (1 + 5 ** 0.5) / 2
            for a in (-1, 1):
                for b in (-g, g):
                    for p in ((0, a, b), (a, b, 0), (b, 0, a)):
                        d = V(p).normalized()
                        o = S.sphere("pt", 0.1, patch, d * (BALL - 0.012), (1, 1, 0.2), root, 16)
                        o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        return root

    # ------------------------------------------------------------ movement
    def kick(self, fig, at, yaw, t, wob=0.0):
        """One kick at time t (the foot meets the ball at t = HIT). at: where the standing foot is."""
        feet = {-1: (-0.05, 0.0, 0.0), 1: tuple(kf(t, FOOT))}
        hands = {-1: tuple(kf(t, LEFT)), 1: tuple(kf(t, RIGHT))}
        fig.pose(at, yaw, feet, hands, lean=kf(t, LEAN), drop=0.1, turn=0.25 * math.sin(min(1, max(0, (t - 0.5) / 0.8)) * math.pi))
        fig.root.rotation_euler = (0, kf(t, ROLL) + wob, yaw)

    def spot(self, fig, p):
        return fig.root.matrix_basis @ V(p)

    def jog(self, fig, at, yaw, s, run=1.0):
        feet = Figure.gait(s, 2.3, 0.22, run)
        q = math.sin(s / 2.3 * 2 * math.pi) * run
        hands = {k: (k * 0.78, 0.35 - 0.55 * q * k, 2.55 + 0.15 * q * k) for k in (-1, 1)}
        fig.pose(at, yaw, feet, hands, lean=0.05 + 0.13 * run, drop=0.12 + 0.05 * abs(q), turn=0.1 * q)

    def guard(self, fig, at, yaw, t):
        """Knees bent, arms out, small side steps."""
        q = math.sin(t * 5)
        feet = {k: (k * 0.5, 0.0, 0.12 * max(0.0, q * k)) for k in (-1, 1)}
        hands = {k: (k * 1.25, 0.45, 2.45 + 0.1 * q * k) for k in (-1, 1)}
        fig.pose(at, yaw, feet, hands, lean=0.25, drop=0.32 + 0.04 * abs(q))

    def put_ball(self, p, roll=0.0, axis=0):
        self.ball.location = p
        self.ball.rotation_euler = (-roll / BALL, 0.3, 0) if axis == 0 else (0.3, roll / BALL, 0)

    def run(self, ts, shot):
        for m, c in zip(self.lights, (CYAN, ORANGE)):
            next(n for n in m.node_tree.nodes if n.type == "EMISSION").inputs["Color"].default_value = c
        self.hide(self.ball, False)
        two = shot in ("match", "ask", "nexo", "panel")
        self.hide(self.b.root, not two)
        self.hide(self.ghost, shot != "late")
        self.hide(self.ruler, shot != "late")
        self.hide(self.remote, shot != "ask")
        self.hide(self.safe, shot not in ("foot", "balance"))
        for o in (self.dot, *self.plumb):
            o.hide_render = shot != "balance"
        for o in (*self.trail, *self.trail2):
            o.hide_render = True
        getattr(self, "run_" + (shot if shot not in ("nexo", "panel") else "rest"))(ts)

    def run_match(self, ts):
        """Run up with the ball, kick, and the ball goes past the defender into the goal."""
        plant, speed = 1.45, 4.4
        y = -speed * max(0.0, plant - ts)
        if ts < plant:
            self.jog(self.a, (0, y), 0.0, y + 20)
            self.put_ball((0.3, min(1.25, y + 1.5 + 0.35 * math.sin(ts * 7)), BALL), y)
        else:
            self.kick(self.a, (0, 0), 0.0, 0.45 + (ts - plant))
            f = max(0.0, ts - plant - (HIT - 0.45))
            d = min(f * 15.0, GOAL + 0.3)
            self.put_ball((0.3 + 2.5 * d / GOAL, 1.25 + d, BALL + 1.7 * math.sin(math.pi * min(1, d / GOAL) * 0.75)), d * 0.6)
        x = 0.5 + 0.5 * math.sin(ts * 1.6) - 1.5 * S.ease((ts - 1.9) / 0.5)
        self.guard(self.b, (x, 8.0), math.pi, ts)

    def side_kick(self, ts):
        """Seen from the side: the robot faces +x."""
        self.kick(self.a, (0, 0), -math.pi / 2, ts)
        f = max(0.0, ts - HIT)
        self.put_ball((1.22 + 9.0 * f, -0.3, BALL + 1.6 * f), 9.0 * f, 1)

    def run_foot(self, ts):
        self.side_kick(ts)
        self.safe.location, self.safe.rotation_euler = (0.03, 0.05, 0), (0, 0, -math.pi / 2)

    def dots(self, items, keys, ts, start):
        """Dots along the path that a foot or a hand has taken so far."""
        for i, o in enumerate(items):
            t = start + i * 0.055
            o.hide_render = t > ts or t > 1.35
            if not o.hide_render:
                o.location = self.spot(self.a, V(kf(t, keys)) + V((0, 0.1, 0.16)))

    def run_swing(self, ts):
        self.side_kick(ts)
        bpy.context.view_layer.update()
        self.dots(self.trail, FOOT, ts, 0.3)

    def run_lean(self, ts):
        self.kick(self.a, (0, 0), math.pi, ts)            # towards the camera
        f = max(0.0, ts - HIT)
        self.put_ball((-0.3 - 2.0 * f, -1.25 - 7.0 * f, BALL + 1.0 * f), 7 * f)
        self.hide(self.ball, f > 0.4)                     # past the camera
        self.dots(self.trail2, LEFT, ts, 0.3)
        self.dots(self.trail, FOOT, ts, 0.3)

    def run_balance(self, ts):
        """On one foot: the body wobbles, and the weight must stay over the box."""
        x = 0.15 * math.sin(ts * 2.5) + 0.06 * math.sin(ts * 5.7)
        y = 0.2 * math.sin(ts * 2.0 + 1)
        q = math.sin(ts * 2.5)
        feet = {-1: (-x, -y, 0.0), 1: (0.5, -0.45 + 0.15 * q, 0.75)}
        hands = {k: (k * 1.35, 0.25, 2.95 - 0.45 * k * q) for k in (-1, 1)}
        self.a.pose((-x, -y), math.pi, feet, hands, lean=0.1 - 0.25 * y, drop=0.16, turn=0.08 * q)
        self.safe.location, self.safe.rotation_euler = (0, 0, 0), (0, 0, math.pi)
        self.dot.location = (-x, -y, 0.07)
        for i, o in enumerate(self.plumb):
            o.location = (-x, -y - 0.42, 0.35 + 0.3 * i)
        self.put_ball((1.5, -0.6, BALL), 0.3)

    def run_ask(self, ts):
        q = ts * 1.0
        self.guard(self.a, (-1.7, 1.2), -math.pi / 2 - 0.5, q)
        self.guard(self.b, (1.9, 1.4), math.pi / 2 + 0.5, q + 0.7)
        self.put_ball((0.1 + 0.25 * math.sin(ts * 1.5), 0.6, BALL), 0.25 * math.sin(ts * 1.5), 1)
        self.remote.location = (0.0, -2.9, 0)
        self.remote.scale = (0.68,) * 3

    def run_late(self, ts):
        """A ball rolls past at 2 m/s. The robot kicks where it was half a second ago: one metre behind."""
        seen, v = 1.55, 2 * M * 0.5              # shown at half speed, so that the gap is easy to see
        x = -3.9 + v * ts
        hold = -3.9 + v * (seen + 1.0)           # freeze when the gap is one metre
        x = min(x, hold)
        spot = -3.9 + v * seen
        self.put_ball((x, -1.25, BALL), x, 1)
        self.ghost.location = (min(x, spot), -1.25, BALL)
        self.hide(self.ghost, ts < seen)
        self.hide(self.ruler, ts < seen + 1.0)
        self.ruler.location = (spot, -1.75, 0)
        self.kick(self.a, (spot + 0.3, 0.0), math.pi, kf(ts, [(0.0, 0.1), (seen, 0.62), (seen + 1.0, HIT), (seen + 1.6, 1.28)]))

    def run_rest(self, ts):
        self.guard(self.a, (1.2, 5.5), math.pi + 0.3, ts)
        self.guard(self.b, (4.4, 7.0), math.pi - 0.2, ts + 0.7)
        self.put_ball((2.3, 4.0, BALL))

    # ------------------------------------------------------------ cameras
    def lamp_places(self, shot):
        return (-5, -7, 7), (6, -5, 6)

    def view(self, shot, k, ts, t):
        big = shot == "match"
        for o, q in zip(self.lamps, (1.0, 0.7)):
            o.data.energy, o.data.size = (self.lamp_power * q * (1.9 if big else 1.0), 11 if big else 6)
        if big:
            return (3.0 - 0.9 * k, -12.4 + 3.0 * k, 4.7), (0.4, 2.6, 1.8), 30
        if shot == "foot":
            return (1.5 - 0.8 * k, -6.4 + 0.6 * k, 1.5), (0.25, 0, 0.75), 33
        if shot == "balance":
            return (2.2 - 1.3 * k, -9.6 + 0.7 * k, 3.9), (0, 0, 1.75), 37
        if shot == "swing":
            return (1.6 - 0.8 * k, -10.2 + 0.7 * k, 3.1), (0.35, 0, 1.8), 36
        if shot == "lean":
            return (-2.2 + 1.2 * k, -9.9 + 0.7 * k, 3.3), (-0.1, 0, 1.8), 36
        if shot == "ask":
            return (1.1 - 0.8 * k, -10.6 + 0.9 * k, 4.4), (0.05, 0, 1.8), 30
        if shot == "late":
            return (0.4 + 0.4 * k, -10.6 + 0.8 * k, 4.3), (0.5, 0, 1.6), 30
        return self.nexo_view(shot, k, t)
