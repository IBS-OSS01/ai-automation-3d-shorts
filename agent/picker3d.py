"""Original 3D robot picking station, for scripts with `"scene": "picker"`. Same warehouse as sorter3d.py.

A camera looks into a tote with mixed items, the software marks every item and chooses one spot, and an arm with a
suction cup moves it to the order. Generic design: no maker's logo or exact product is copied.

One pick takes 2.6 seconds, which is the makers' peak rate of about 1,400 picks an hour. At time 0 the first pick starts;
pick number MISS drops its item. Everything is a pure function of the simulation time.
Shots: hero | wide | scan | target | grip | move | fast | over | miss | nexo | panel.
"""
import math
import random

import bpy
from mathutils import Vector

import scene3d as S
from sorter3d import SorterWorld

CYCLE, MISS = 2.6, 8
BASE = Vector((0.0, 5.3, 2.6))           # shoulder of the arm
L1, L2, TOOL = 2.75, 2.65, 1.25
SRC, DST, FLOOR = (-1.9, 2.7), (2.1, 2.7), 1.55
HIGH = 3.75                              # the tip travels at this height


def kf(t, keys):
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if t <= b:
            return va.lerp(vb, S.ease((t - a) / max(1e-6, b - a)))
    return keys[-1][1]


class PickerWorld(SorterWorld):
    shots = {"hero": (CYCLE, 1.0), "wide": (CYCLE * 3, 1.0), "scan": (-3.0, 0.2), "target": (-1.6, 0.1), "grip": (0.1, 0.36),
             "move": (CYCLE * 2.27, 0.45), "fast": (CYCLE * 4, 1.0), "over": (CYCLE * 5.2, 1.0), "miss": (CYCLE * (MISS + 0.3), 0.55),
             "nexo": (CYCLE * 6, 1.0), "panel": (CYCLE * 6, 1.0)}
    nexo = (-4.4, -5.0)

    def sim_time(self, start, rate, lt):
        self.lt = lt
        return start + rate * lt

    # ------------------------------------------------------------ building
    def tote(self, x, y, mat, trim=None):
        w, d, h, z = 2.6, 2.0, 1.15, FLOOR
        self.box("tf", (w, d, 0.08), (x, y, z - 0.04), mat, 0.02)
        for s in (-1, 1):
            self.box("tw", (0.08, d, h), (x + s * w / 2, y, z + h / 2 - 0.04), mat, 0.02)
            self.box("tw", (w, 0.08, h), (x, y + s * d / 2, z + h / 2 - 0.04), mat, 0.02)
            if trim:
                self.box("tt", (0.12, d + 0.1, 0.06), (x + s * w / 2, y, z + h), trim, 0.02)
                self.box("tt", (w + 0.1, 0.12, 0.06), (x, y + s * d / 2, z + h), trim, 0.02)

    def frame(self):
        P = S.mat_plastic
        shell, joint = P("ashell", (0.66, 0.7, 0.76, 1), 0.45, 0.0), P("ajoint", (0.012, 0.09, 0.3, 1), 0.45, 0.0)
        grey, rubber = P("tgrey", (0.16, 0.19, 0.25, 1), 0.7, 0.0), P("cup", (0.95, 0.5, 0.03, 1), 0.6, 0.0)
        self.box("tab", (7.6, 2.9, 0.16), (0.1, 2.7, 1.4), self.dark, 0.05)
        for x in (-3.4, 3.6):
            for y in (1.6, 3.8):
                self.box("tl", (0.18, 0.18, 1.35), (x, y, 0.68), self.steel, 0.03)
        self.box("tled", (7.5, 0.04, 0.06), (0.1, 1.24, 1.4), self.cy, 0.01)
        self.tote(*SRC, self.blue, self.cy)
        self.tote(*DST, grey, self.wht)
        for x in (-6.2, 6.4):                        # waiting totes beside the station
            self.box("sd", (2.9, 7.4, 0.2), (x, 3.0, 1.38), self.steel, 0.04)
            self.box("sdl", (0.05, 7.4, 0.06), (x - 1.47 if x > 0 else x + 1.47, 3.0, 1.38), self.cy, 0.01)
            for y in (0.4, 3.0, 5.6):
                self.tote(x, y, self.blue if x < 0 else grey)
                self.box("fil", (2.2, 1.6, 0.6), (x, y, FLOOR + 0.3), P("fil", (0.3, 0.17, 0.08, 1), 0.8, 0.0), 0.1)
            for y in (-0.2, 6.2):
                self.box("sl", (2.4, 0.2, 1.3), (x, y, 0.65), self.dark, 0.04)
        # arm
        for r, h, z, m in ((0.95, 0.3, 0.15, self.dark), (0.62, 1.7, 1.1, joint), (0.7, 0.12, 1.98, self.cy)):
            bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=(BASE.x, BASE.y, z), vertices=48)
            o = S.obj_active()
            bpy.ops.object.shade_smooth()
            o.modifiers.new("e", "EDGE_SPLIT").split_angle = math.radians(40)
            o.data.materials.append(m)
        rb = S.rounded_box
        self.turret = rb("tur", (1.0, 1.0, 1.0), 0.25, shell)
        self.turret.location = (BASE.x, BASE.y, 2.35)    # rounded_box bakes loc into the mesh
        self.up = rb("up", (0.52, 0.52, L1 + 0.4), 0.22, shell)
        self.fore = rb("fo", (0.42, 0.42, L2 + 0.3), 0.18, shell)
        self.j1, self.j2, self.j3 = (S.sphere("j", r, joint, segs=32) for r in (0.42, 0.38, 0.28))
        self.ring = [self.cylx("rg", r, w) for r, w in ((0.3, 0.9), (0.27, 0.8), (0.2, 0.62))]
        self.tool = S.empty("tool")                  # origin at the tip of the suction cup
        rb("tt", (0.34, 0.34, 0.34), 0.1, joint, parent=self.tool, loc=(0, 0, TOOL - 0.05))
        self.rod("tr", 0.09, 0.85, (0, 0, 0.72), self.steel)
        for i in range(3):
            self.rod("cu", 0.21 - 0.03 * (i % 2), 0.09, (0, 0, 0.06 + 0.09 * i), rubber)
        self.rod("cl", 0.13, 0.07, (0, 0, 0.36), self.cy)
        # camera above the first tote
        self.box("gp", (0.22, 0.22, 6.6), (-3.6, 4.1, 3.3), self.dark, 0.04)
        self.box("ga", (2.0, 0.2, 0.2), (-2.75, 4.1, 6.5), self.dark, 0.04)
        self.box("ga2", (0.2, 1.6, 0.2), (SRC[0], 3.4, 6.5), self.dark, 0.04)
        self.box("cam", (0.6, 0.5, 0.42), (SRC[0], SRC[1], 6.3), shell, 0.08)
        self.box("lens", (0.26, 0.26, 0.12), (SRC[0], SRC[1], 6.06), self.cy, 0.05)
        m = bpy.data.materials.new("cone")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out, mix, tr, em = (nt.nodes.new("ShaderNode" + n) for n in ("OutputMaterial", "MixShader", "BsdfTransparent", "Emission"))
        em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0, 0.79, 1, 1), 1.0
        mix.inputs[0].default_value = 0.07
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
        me = bpy.data.meshes.new("cone")
        c = [(SRC[0] + a * 1.25, SRC[1] + b * 0.95, 2.7) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        me.from_pydata([(SRC[0], SRC[1], 6.0)] + c, [], [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1)])
        me.materials.append(m)
        self.cone = bpy.data.objects.new("cone", me)
        bpy.context.collection.objects.link(self.cone)

    def cylx(self, name, r, w):
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=w, vertices=32)
        o = S.obj_active()
        bpy.ops.object.shade_smooth()
        o.modifiers.new("e", "EDGE_SPLIT").split_angle = math.radians(40)
        o.data.materials.append(self.steel)
        return o

    def rod(self, name, r, h, loc, mat):
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, vertices=28)
        o = S.obj_active()
        bpy.ops.object.shade_smooth()
        o.modifiers.new("e", "EDGE_SPLIT").split_angle = math.radians(40)
        o.data.materials.append(mat)
        o.parent = self.tool

    def make_cells(self):
        pass

    def item(self, kind, i):
        """One product. Returns its root (origin at the bottom) and size."""
        P, r = self.pm, S.empty(f"it{i}")
        if kind == "bottle":                          # lying on its side
            for rad, h, x, m in ((0.24, 0.6, -0.08, P[2]), (0.1, 0.16, 0.3, P[2]), (0.12, 0.12, 0.4, P[5])):
                self.lay(rad, h, (x, 0, 0.24), m, r)
            self.lay(0.245, 0.3, (-0.1, 0, 0.24), P[5], r)
            return r, (0.78, 0.5, 0.48)
        if kind == "can":
            for rad, h, z, m in ((0.27, 0.56, 0.28, P[1]), (0.275, 0.3, 0.28, P[4]), (0.24, 0.02, 0.57, self.steel)):
                bpy.ops.mesh.primitive_cylinder_add(radius=rad, depth=h, location=(0, 0, z), vertices=32)
                self.fin(m, r)
            return r, (0.55, 0.55, 0.58)
        if kind == "bag":
            o = S.rounded_box("bg", (0.74, 0.62, 0.3), 0.14, P[3], parent=r, loc=(0, 0, 0.16))
            o.rotation_euler = (0.05, 0.06, 0)
            self.box("bgl", (0.34, 0.26, 0.01), (0, 0, 0.315), P[5], 0.003, parent=r)
            return r, (0.76, 0.64, 0.32)
        if kind == "ball":
            S.sphere("bl", 0.27, P[0], (0, 0, 0.27), parent=r, segs=32)
            return r, (0.55, 0.55, 0.54)
        sz, m = {"box": ((0.72, 0.6, 0.4), P[0]), "box2": ((0.66, 0.66, 0.5), P[5]), "kraft": ((0.74, 0.58, 0.46), P[6])}[kind]
        self.box("bx", sz, (0, 0, sz[2] / 2), m, 0.03, parent=r)
        self.box("bs", (sz[0] + 0.006, 0.14, sz[2] + 0.006), (0, 0, sz[2] / 2), P[4 if kind == "box" else 1], 0.004, parent=r)
        return r, sz

    def fin(self, m, parent):
        o = S.obj_active()
        bpy.ops.object.shade_smooth()
        o.modifiers.new("e", "EDGE_SPLIT").split_angle = math.radians(40)
        o.data.materials.append(m)
        o.parent = parent

    def lay(self, rad, h, loc, m, parent):
        bpy.ops.mesh.primitive_cylinder_add(radius=rad, depth=h, location=loc, rotation=(0, math.pi / 2, 0), vertices=32)
        self.fin(m, parent)

    def make_parcels(self):
        P = S.mat_plastic
        self.pm = [P(f"it{i}", (*c, 1), 0.5, 0.0) for i, c in enumerate(
            ((0.75, 0.06, 0.12), (0.02, 0.35, 0.6), (0.03, 0.45, 0.25), (0.45, 0.1, 0.5), (0.95, 0.6, 0.05), (0.78, 0.8, 0.84), (0.45, 0.25, 0.11)))]
        kinds = ["box", "bottle", "bag", "can", "kraft", "ball", "bag", "box2", "bottle", "can", "box", "kraft"]
        rng = random.Random(12)
        spots = [(-0.8 + 0.8 * c, 0.45 - 0.9 * r) for r in range(2) for c in range(3)]
        top, low = [4, 1, 3, 0, 5, 2], [1, 3, 5, 0, 4, 2]
        self.items = []
        for i, k in enumerate(kinds):
            root, size = self.item(k, i)
            sx, sy = spots[(top + low)[i]]
            z = FLOOR + (0.55 if i < 6 else 0.01)
            src = Vector((SRC[0] + sx + rng.uniform(-0.04, 0.04), SRC[1] + sy + rng.uniform(-0.04, 0.04), z))
            n = i if i < MISS else i - 1
            dx, dy = spots[n % 6]
            dst = Vector((DST[0] + dx, DST[1] + dy, FLOOR + (0.01 if n < 6 else 0.56)))
            fx, fy, zt = size[0] / 2 + 0.04, size[1] / 2 + 0.04, size[2] + 0.04
            det = [self.box("d", a, b, self.cy, 0.006, parent=root) for a, b in
                   (((2 * fx, .035, .035), (0, -fy, zt)), ((2 * fx, .035, .035), (0, fy, zt)), ((.035, 2 * fy, .035), (-fx, 0, zt)), ((.035, 2 * fy, .035), (fx, 0, zt)))]
            red = [self.box("dr", a, b, self.red_mat(), 0.006, parent=root) for a, b in
                   (((2 * fx, .04, .04), (0, -fy, zt)), ((2 * fx, .04, .04), (0, fy, zt)), ((.04, 2 * fy, .04), (-fx, 0, zt)),
                    ((.04, 2 * fy, .04), (fx, 0, zt)))] if i == MISS else []
            self.items.append(dict(root=root, h=size[2], src=src, dst=dst, yaw=rng.uniform(-0.25, 0.25), det=det, red=red))
        self.aim = S.empty("aim")
        for r, w in ((0.3, 0.025), (0.13, 0.02)):
            bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=w, major_segments=40, minor_segments=8)
            o = S.obj_active()
            o.data.materials.append(self.yel)
            o.parent = self.aim
        for a in range(4):
            c, s = math.cos(a * math.pi / 2), math.sin(a * math.pi / 2)
            self.box("ax", (0.18, 0.03, 0.03), (0.42 * c, 0.42 * s, 0), self.yel, 0.005, parent=self.aim, rot=(0, 0, a * math.pi / 2))

    def red_mat(self):
        if not hasattr(self, "_red"):
            self._red = S.mat_emit("missred", (1, 0.04, 0.03, 1), 5)
        return self._red

    # ------------------------------------------------------------ animation
    def tip(self, ts):
        """Tip of the suction cup, number of the pick, progress of the pick."""
        n = int(max(0, min(len(self.items) - 1, ts // CYCLE)))
        u = ts / CYCLE - n
        it = self.items[n]
        up = Vector((0, 0, it["h"]))
        a, b = it["src"] + up, it["dst"] + up
        a1, b1 = Vector((a.x, a.y, HIGH)), Vector((b.x, b.y, HIGH))
        nxt = self.items[min(n + 1, len(self.items) - 1)]["src"]
        n1 = Vector((nxt.x, nxt.y, HIGH))
        if ts < 0:
            home = Vector((1.4, 3.4, HIGH + 0.3))
            return kf(ts, [(-1.0, home), (0, a1)]), 0, 0.0
        return kf(u, [(0, a1), (0.17, a), (0.25, a), (0.4, a1), (0.66, b1), (0.78, b), (0.83, b), (0.92, b1), (1.0, n1)]), n, u

    def run(self, ts, shot=None):
        tip, n, u = self.tip(ts)
        # arm: two links in the vertical plane through the shoulder and the wrist
        w = tip + Vector((0, 0, TOOL))
        d = w - BASE
        L = min(d.length, L1 + L2 - 0.01)
        e = d.normalized()
        x = (L1 * L1 - L2 * L2 + L * L) / (2 * L)
        side = Vector((0, 0, 1)) - e * e.z
        elbow = BASE + e * x + side.normalized() * math.sqrt(max(0, L1 * L1 - x * x))
        yaw = math.atan2(d.y, d.x)
        for o, p, q in ((self.up, BASE, elbow), (self.fore, elbow, w)):
            o.location = (p + q) / 2
            o.rotation_euler = (q - p).to_track_quat("Z", "Y").to_euler()
        for o, r, p in zip((self.j1, self.j2, self.j3), self.ring, (BASE, elbow, w)):
            o.location = r.location = p
            r.rotation_euler = (math.pi / 2, 0, yaw)
        self.turret.rotation_euler = (0, 0, yaw)
        self.tool.location, self.tool.rotation_euler = tip, (0, 0, yaw)
        for i, it in enumerate(self.items):
            r, h = it["root"], Vector((0, 0, it["h"]))
            r.rotation_euler = (0, 0, it["yaw"])
            if i > n or ts < 0 or (i == n and u < 0.21):
                r.location = it["src"]
            elif i == MISS and (i < n or u > 0.52):    # the seal breaks: it falls on the table between the totes
                t0 = (MISS + 0.52) * CYCLE
                p, tau = self.tip(t0)[0] - h, ts - t0
                z = p.z - 9 * tau * tau
                rest = 1.5
                if z < rest:
                    tb = tau - math.sqrt((p.z - rest) / 9)
                    z = rest + max(0.0, 1.6 * tb - 9 * tb * tb)
                r.location = (min(p.x + 1.0 * tau, 0.45), p.y, z)
                r.rotation_euler = (0, 0, it["yaw"] + min(tau, 0.7) * 2)
            elif i < n or u > 0.8:
                r.location = it["dst"]
            else:
                r.location = tip - h
            seen = ts < 0 and shot in ("scan", "target") and (shot == "target" or self.lt * 7 > i)
            for o in it["det"]:
                o.hide_render = not (seen and i < 6)
            for o in it["red"]:
                o.hide_render = not (i < n or u > 0.62) or i > n
        first = self.items[0]
        k = 1 + 0.12 * math.sin(self.lt * 7)
        self.aim.location, self.aim.scale = first["src"] + Vector((0, 0, first["h"] + 0.06)), (k, k, 1)
        for o in self.aim.children:
            o.hide_render = shot != "target"
        self.cone.hide_render = shot not in ("scan", "wide")
        return tip

    def view(self, shot, k, h, t):
        nx, ny = self.nexo
        if shot == "hero":
            return (-1.6 + 1.4 * k, -6.4 + 0.8 * k, 7.4), (0.1, 3.0, 2.9)
        if shot == "wide":
            return (4.2 - 1.6 * k, -9.0 + 0.8 * k, 6.4), (0, 3.6, 3.0)
        if shot == "scan":
            return (-4.2 + 0.6 * k, -1.9 + 0.3 * k, 6.6), (SRC[0], SRC[1], 3.3)
        if shot == "target":
            return (-2.6 + 0.5 * k, -0.1 + 0.4 * k, 5.6 - 0.4 * k), (SRC[0], SRC[1] + 0.1, 2.2)
        if shot == "grip":
            return (-3.6 + 0.5 * k, -0.9 + 0.3 * k, 4.4), (SRC[0], SRC[1], 2.75)
        if shot == "move":
            return (0.2 + 0.6 * k, -6.6 + 0.4 * k, 6.0), (0.2, 3.0, 3.1)
        if shot == "fast":
            return (3.8 - 1.0 * k, -4.0 + 0.4 * k, 6.2), (0.1, 3.3, 2.7)
        if shot == "over":
            return (-3.6 + 1.2 * k, -4.6, 8.4), (0.1, 2.9, 2.4)
        if shot == "miss":
            return (0.9 - 0.4 * k, -3.0 + 0.3 * k, 5.2), (0.25, 2.8, 2.2)
        if shot == "nexo":
            return (nx - 1.5 + 0.4 * k, ny - 9.2 + 0.9 * k, 3.4), (nx + 0.6, ny, 2.75)
        return (nx - 1.2 + math.sin(t * 0.4) * 0.3, ny - 13.0, 4.7), (nx + 0.8, ny, 4.1)
