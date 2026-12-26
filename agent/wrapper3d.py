"""Original 3D semi-automatic pallet wrapper, for scripts with `"scene": "wrapper"`. Same warehouse as sorter3d.py.

A person ties the film to the pallet and presses start. The table turns, the carriage climbs, and two rollers with
different speeds stretch the film before it reaches the boxes. Generic design: no maker's logo or exact product is copied.

Scale: 2.4 units = 1 metre. The table makes 10 turns a minute; suppliers list 3 to 12. Powered pre-stretch of 250 %
means that 1 metre of film becomes 3.5 metres. At time 0 the table starts to turn; the wrap takes 10 turns.
Shots: spin | wide | attach | climb | rollers | film | squeeze | over | nexo | panel.
"""
import math

import bpy
from mathutils import Vector

import scene3d as S
from robots3d import Figure
from sorter3d import SorterWorld

CY = 4.0                                 # the turntable stands at (0, CY)
HX, HY, Z0, LOAD = 1.2, 1.44, 0.62, 3.6  # half pallet, height of the first box, height of the load
OMEGA, TURNS = 2 * math.pi / 6.0, 10
WEB = 1.2                                # film width: 0.5 m
F = Vector((3.15, CY - 0.35))            # where the film leaves the second roller
ROLL, R1, R2 = (4.35, CY + 0.75), (3.75, CY + 0.12), (3.15, CY - 0.2)
STRETCH = 3.5
LOW, HIGH = Z0 - 0.25, Z0 + LOAD - WEB + 0.2


def height(turn):
    """Bottom edge of the film after this many turns."""
    for a, b, z0, z1 in ((0, 2, LOW, LOW), (2, 5, LOW, HIGH), (5, 6.5, HIGH, HIGH), (6.5, 9, HIGH, LOW)):
        if turn < b:
            return z0 + (z1 - z0) * max(0.0, turn - a) / (b - a)
    return LOW


class WrapperWorld(SorterWorld):
    shots = {"spin": (23.0, 1.0), "wide": (9.0, 1.0), "attach": (-3.2, 1.0), "climb": (13.5, 1.0), "rollers": (9.0, 0.55),
             "film": (17.0, 0.7), "squeeze": (47.0, 1.0), "over": (27.0, 3.0), "nexo": (34.0, 1.0), "panel": (34.0, 1.0)}
    nexo = (-4.4, -5.0)

    def sim_time(self, start, rate, lt):
        self.lt = lt
        return start + rate * lt

    # ------------------------------------------------------------ building
    def film_mat(self, name, alpha):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out, mix = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeMixShader")
        tr, bs = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfPrincipled")
        bs.inputs["Base Color"].default_value = (0.35, 0.75, 0.95, 1)
        bs.inputs["Roughness"].default_value = 0.25
        bs.inputs["Emission Color"].default_value = (0.1, 0.6, 0.9, 1)
        bs.inputs["Emission Strength"].default_value = 0.12
        mix.inputs[0].default_value = alpha
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(bs.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
        return m

    def quad(self, name, pts, mat, parent=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in pts], [], [(0, 1, 2, 3)])
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        o.parent = parent
        return o

    @staticmethod
    def sheet(o, a, b, za, zb):
        """Move a film sheet so that it runs from a to b."""
        for v, p in zip(o.data.vertices, ((*a, za), (*b, zb), (*b, zb + WEB), (*a, za + WEB))):
            v.co = p
        o.data.update()

    def drum(self, r, h, xy, mat, parent, z=0.0, seg=32):
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=(xy[0], xy[1], z + h / 2), vertices=seg)
        o = S.obj_active()
        bpy.ops.object.shade_smooth()
        md = o.modifiers.new("edge", "EDGE_SPLIT")
        md.split_angle = math.radians(40)
        o.data.materials.append(mat)
        o.parent = parent
        return o

    def frame(self):
        P = S.mat_plastic
        self.sc.cycles.transparent_max_bounces = 16
        shell = P("wshell", (0.6, 0.65, 0.72, 1), 0.55, 0.0)
        rubber, wood = P("rubber", (0.03, 0.03, 0.035, 1), 0.8, 0.0), P("wood", (0.36, 0.22, 0.1, 1), 0.8, 0.0)
        kraft, tape = P("kraft", (0.45, 0.25, 0.11, 1), 0.75, 0.0), P("tape", (0.7, 0.52, 0.3, 1), 0.45, 0.0)
        label, ink = P("lab", (0.8, 0.82, 0.85, 1), 0.6, 0.0), P("ink", (0.01, 0.01, 0.012, 1), 0.7, 0.0)
        self.film, self.film2 = self.film_mat("film", 0.42), self.film_mat("film2", 0.16)
        # base and turntable
        self.box("base", (4.8, 4.8, 0.12), (0, CY, 0.06), self.dark, 0.05)
        self.box("bridge", (2.6, 1.6, 0.14), (3.4, CY + 0.6, 0.07), self.dark, 0.05)
        self.table = S.empty("table", loc=(0, CY, 0))
        self.drum(2.2, 0.16, (0, 0), self.steel, self.table, 0.13, 64)
        for i in range(12):
            a = i * math.pi / 6
            self.box("tick", (0.34, 0.07, 0.012), (1.98 * math.cos(a), 1.98 * math.sin(a), 0.296), self.cy, 0.004, parent=self.table,
                     rot=(0, 0, a))
        for x in (-0.95, 0, 0.95):
            self.box("pw", (0.24, 2 * HY, 0.2), (x, 0, 0.4), wood, 0.02, parent=self.table)
        for i in range(7):
            self.box("pd", (2 * HX, 0.3, 0.06), (0, -HY + 0.15 + i * (2 * HY - 0.3) / 6, 0.53), wood, 0.01, parent=self.table)
        bx, by, bz = 2 * HX / 2, 2 * HY / 3, LOAD / 4
        for k in range(4):
            for i in range(2):
                for j in range(3):
                    x, y, z = -HX + bx * (i + 0.5), -HY + by * (j + 0.5), Z0 - 0.05 + bz * (k + 0.5)
                    self.box("ct", (bx - 0.03, by - 0.03, bz - 0.02), (x, y, z), kraft, 0.03, parent=self.table)
                    self.box("tp", (bx - 0.02, 0.13, bz - 0.012), (x, y, z), tape, 0.004, parent=self.table)
                    s = 1 if i else -1
                    self.box("lb", (0.01, 0.34, 0.26), (x + s * (bx / 2 - 0.012), y + 0.22, z - 0.1), label, 0.002, parent=self.table)
                    if j != 1:
                        s = 1 if j else -1
                        self.box("lb", (0.42, 0.01, 0.26), (x + 0.24, y + s * (by / 2 - 0.012), z - 0.1), label, 0.002, parent=self.table)
                        for q in range(5):
                            self.box("bc", (0.02 + 0.012 * (q % 2), 0.012, 0.14), (x + 0.12 + q * 0.06, y + s * (by / 2 - 0.012), z - 0.09),
                                     ink, 0.001, parent=self.table)
        # mast with the film carriage
        self.box("mast", (0.7, 0.7, 6.0), (5.25, CY + 0.5, 3.0), shell, 0.1)
        self.box("mtop", (0.8, 0.8, 0.14), (5.25, CY + 0.5, 6.05), self.dark, 0.05)
        self.box("mrail", (0.08, 0.3, 5.4), (4.88, CY + 0.5, 3.1), self.steel, 0.02)
        self.box("mled", (0.05, 0.05, 5.6), (4.89, CY + 0.13, 3.0), self.cy, 0.015)
        self.car = S.empty("carriage")
        self.box("cb", (2.0, 1.9, 0.1), (4.0, CY + 0.25, -0.12), self.dark, 0.04, parent=self.car)
        self.box("cp", (0.12, 1.4, WEB + 0.3), (4.8, CY + 0.4, WEB / 2), self.dark, 0.04, parent=self.car)
        self.drum(0.36, WEB, ROLL, self.film_mat("filmroll", 0.92), self.car)
        self.drum(0.1, WEB + 0.2, ROLL, wood, self.car, -0.05)
        self.rolls = []
        for (x, y), glow in ((R1, self.yel), (R2, self.cy)):
            e = S.empty("rl", loc=(x, y, 0), parent=self.car)
            self.drum(0.17, WEB + 0.04, (0, 0), rubber, e, -0.02)
            self.drum(0.19, 0.07, (0, 0), glow, e, WEB + 0.02)
            for i in range(3):  # stripes that show how fast it turns
                a = i * 2.0944
                self.box("rs", (0.02, 0.07, WEB - 0.1), (0.168 * math.cos(a), 0.168 * math.sin(a), WEB / 2), label, 0.004, parent=e, rot=(0, 0, a))
                self.box("rt", (0.13, 0.05, 0.02), (0.1 * math.cos(a), 0.1 * math.sin(a), WEB + 0.1), self.dark, 0.004, parent=e, rot=(0, 0, a))
            self.rolls.append(e)
        # control post
        self.box("post", (0.24, 0.24, 2.6), (-3.6, CY - 2.6, 1.3), self.dark, 0.05)
        self.box("pan", (0.9, 0.3, 0.7), (-3.6, CY - 2.66, 2.7), shell, 0.08)
        self.box("scr", (0.5, 0.03, 0.34), (-3.72, CY - 2.82, 2.78), self.cy, 0.01)
        self.btn = self.box("btn", (0.16, 0.08, 0.16), (-3.33, CY - 2.83, 2.68), S.mat_emit("go", (0.05, 1.0, 0.3, 1), 3), 0.05)
        self.worker = Figure(self, "worker", person=True)
        # squeeze rings
        self.sq = S.empty("squeeze", loc=(0, CY, 0))
        self.bands = [[self.box("bd", sz, loc, self.yel, 0.015, parent=self.sq) for sz, loc in
                       (((2 * HX + 0.2, 0.05, 0.1), (0, -HY - 0.1, z)), ((2 * HX + 0.2, 0.05, 0.1), (0, HY + 0.1, z)),
                        ((0.05, 2 * HY + 0.2, 0.1), (-HX - 0.1, 0, z)), ((0.05, 2 * HY + 0.2, 0.1), (HX + 0.1, 0, z)))]
                      for z in (1.3, 2.4, 3.5)]
        self.wrap_plan()

    def corners(self, a):
        c, s = math.cos(a), math.sin(a)
        return [Vector((x * c - y * s, CY + x * s + y * c)) for x, y in self.loc]

    def tangent(self, a):
        """The corner of the load that the film touches first, seen from the roller."""
        return max(range(4), key=lambda i: (lambda d: math.atan2(-d.y, -d.x))(self.corners(a)[i] - F))

    def wrap_plan(self):
        """Each time the next corner reaches the film, one side of the load is covered."""
        self.loc = [(-HX - .02, -HY - .02), (HX + .02, -HY - .02), (HX + .02, HY + .02), (-HX - .02, HY + .02)]
        self.layers, self.touch, last, z_last = [], [(0.0, LOW)], self.tangent(0.0), LOW
        n = TURNS * 720
        for i in range(1, n + 1):
            t = i / n * TURNS * 6.0
            c = self.tangent(-OMEGA * t)
            if c != last:
                z, k = height(t / 6.0), 1 + 0.0009 * len(self.layers)
                p, q = [Vector(self.loc[j]) * k for j in (last, c)]
                o = self.quad("lay", ((*p, z_last), (*q, z), (*q, z + WEB), (*p, z_last + WEB)), self.film2, self.table)
                self.layers.append((t, o))
                self.touch.append((t, z))
                last, z_last = c, z
        self.free = self.quad("free", [(0, 0, 0)] * 4, self.film)
        self.seg1 = self.quad("seg1", [(0, 0, 0)] * 4, self.film, self.car)
        self.seg2 = self.quad("seg2", [(0, 0, 0)] * 4, self.film, self.car)
        self.sheet(self.seg1, (ROLL[0] - 0.2, ROLL[1] - 0.3), (R1[0] + 0.12, R1[1] - 0.12), 0, 0)
        self.sheet(self.seg2, (R1[0] - 0.05, R1[1] + 0.17), (R2[0] + 0.05, R2[1] + 0.17), 0, 0)
        self.m1 = [self.box("m1", (0.03, 0.012, WEB), (0, 0, 0), self.dark, 0.002, parent=self.car) for _ in range(9)]
        self.m2 = [self.box("m2", (0.03, 0.012, WEB), (0, 0, 0), self.dark, 0.002) for _ in range(12)]

    def make_cells(self):
        pass

    def make_parcels(self):
        pass

    # ------------------------------------------------------------ animation
    def run(self, ts, shot=None):
        run = max(0.0, min(ts, TURNS * 6.0))
        a = -OMEGA * run
        self.table.rotation_euler = (0, 0, a)
        z = height(run / 6.0)
        self.car.location = (0, 0, z)
        for t, o in self.layers:
            o.hide_render = t > run
        c = self.corners(a)[self.tangent(a)]
        zt = [q for t, q in self.touch if t <= run][-1]
        self.sheet(self.free, F, c, z, zt)
        # film marks: 3.5 times wider apart after the second roller
        pull = 1.75 * run
        a1, b1 = Vector((ROLL[0] - 0.2, ROLL[1] - 0.3)), Vector((R1[0] + 0.12, R1[1] - 0.12))
        gap, length = 0.13, (b1 - a1).length
        for i, o in enumerate(self.m1):
            d = i * gap + (pull / STRETCH) % gap
            p = a1 + (b1 - a1) * min(1, d / length)
            o.location = (p.x, p.y, WEB / 2)
            o.rotation_euler = (0, 0, math.atan2(b1.y - a1.y, b1.x - a1.x))
            o.hide_render = d > length or shot not in ("rollers", "film")
        length = (c - F).length
        for i, o in enumerate(self.m2):
            d = i * gap * STRETCH + pull % (gap * STRETCH)
            f = min(1, d / length)
            p = F + (c - F) * f
            o.location = (p.x, p.y, z + (zt - z) * f + WEB / 2)
            o.rotation_euler = (0, 0, math.atan2(c.y - F.y, c.x - F.x))
            o.hide_render = d > length or shot not in ("rollers", "film")
        self.rolls[0].rotation_euler = (0, 0, pull / STRETCH / 0.17)
        self.rolls[1].rotation_euler = (0, 0, -pull / 0.17)
        self.person(ts, shot)
        on = shot == "squeeze"
        k = 1.35 - 0.33 * S.ease((self.lt % 1.6) / 1.1)
        self.sq.scale, self.sq.rotation_euler = (k, k, 1), (0, 0, a)
        for b in self.bands:
            for o in b:
                o.hide_render = not on
        self.btn.scale = (1, 1, 1)
        return Vector((c.x, c.y, z))

    def person(self, ts, shot):
        feet = {s: (s * 0.26, 0, 0) for s in (-1, 1)}
        if shot == "attach" and ts < -0.5:  # ties the film to the corner of the load
            c = self.corners(0.0)[self.tangent(0.0)]
            w = 0.05 * math.sin(ts * 9)
            self.worker.pose((c.x - 0.2, c.y - 1.5), 0.0, feet, {-1: (0.0, 1.15, 1.35 + w), 1: (0.45, 1.2, 1.2 - w)}, lean=0.5, drop=0.2)
        else:  # at the control post
            push = S.ease((ts + 1.2) / 0.5) * (1 - S.ease((ts - 0.3) / 0.6)) if shot == "attach" else 0.0
            self.worker.pose((-3.75, CY - 4.35), 0.0, feet, {-1: (-0.7, 0.15, 2.0), 1: (0.45, 0.6 + 0.85 * push, 2.2 + 0.45 * push)}, lean=0.06)
        for o in self.worker.root.children_recursive:
            o.hide_render = shot != "attach"

    def view(self, shot, k, h, t):
        nx, ny = self.nexo
        if shot == "spin":  # low and close, the load turns past the lens
            return (-3.4 + 1.5 * k, CY - 7.0 + 0.4 * k, 2.6 + 1.3 * k), (0.7, CY, 2.3)
        if shot == "wide":
            return (-4.6 + 1.0 * k, CY - 14.0 + 1.0 * k, 6.0), (1.0, CY, 2.9)
        if shot == "attach":
            return (4.6 - 0.6 * k, CY - 10.0, 4.4), (0.7, CY - 1.4, 2.3)
        if shot == "climb":
            return (-1.4 - 0.8 * k, CY - 9.2, 1.6 + 2.0 * k), (1.7, CY, 2.7)
        if shot == "rollers":  # looks down on the two rollers
            return (2.1 + 0.3 * k, CY - 2.5 + 0.3 * k, h.z + 4.3), (3.3, CY + 0.05, h.z + 0.55)
        if shot == "film":
            return (3.7 - 0.6 * k, CY - 5.0 + 0.3 * k, h.z + 2.6), (1.9, CY - 0.7, h.z + 0.4)
        if shot == "squeeze":
            return (-4.6 + 1.0 * k, CY - 7.6, 5.0), (0, CY, 2.3)
        if shot == "over":
            return (-3.8 + 1.0 * k, CY - 7.8, 8.6 - 0.8 * k), (0.8, CY, 1.6)
        if shot == "nexo":
            return (nx - 1.5 + 0.4 * k, ny - 9.2 + 0.9 * k, 3.4), (nx + 0.6, ny, 2.75)
        return (nx - 1.2 + math.sin(t * 0.4) * 0.3, ny - 13.0, 4.7), (nx + 0.8, ny, 4.1)
