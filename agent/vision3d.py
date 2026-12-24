"""Original 3D inspection machine, for scripts with `"scene": "vision"`: cameras and AI check small tablets at high speed.

Tablets leave a hopper in two lanes on a vacuum belt. A ring of cameras sees the top and the edge, a laser measures the
height, then an upper vacuum belt takes them over so that cameras below can see the other side. An air jet blows the bad
ones into a red bin, the good ones fall into a drum. Generic design: no maker's logo, footage or exact product is copied.

The tablets are far bigger than in real life and the movement is slowed down. Three makers list up to 600,000 small
tablets an hour for this kind of machine. Shots: rush | pile | cams | macro | laser | under | jet | drum | screen |
nexo | panel. At time 0 the highlighted (chipped) tablet is under the camera ring.
"""
import math
import random

import bpy
from mathutils import Vector

import scene3d as S
from sorter3d import TOP, SorterWorld

V, STEP, N = 3.0, 0.8, 36           # speed, distance between tablets, tablets per lane
LANES = (0.62, -0.62)
R, H = 0.3, 0.2                     # tablet
Y0, Y_A, Y_B0, Y_B1 = -9.0, 4.0, 3.3, 13.0  # tablets appear, end of the lower belt, upper belt
Y_CAM, Y_LAS, Y_LOW, Y_JET = 0.0, 2.3, 7.0, 10.2
BAD = ({0: "chip", 9: "spot", 18: "crack", 27: "chip"}, {5: "crack", 14: "chip", 23: "spot", 31: "crack"})
G = 9.0
WALL = -40.0                        # the board with example pictures


class VisionWorld(SorterWorld):
    shots = {"rush": (0.0, 2.3), "pile": (0.0, 0.7), "cams": (-1.1, 0.42), "macro": (0.3, 0.2), "laser": (0.45, 0.2),
             "under": (1.55, 0.35), "jet": (3.1, 0.2), "drum": (4.0, 0.7), "screen": (0.0, 1.0), "nexo": (0.0, 0.8),
             "panel": (0.0, 0.8)}
    nexo = (-5.4, -7.5)

    def sim_time(self, start, rate, lt):
        self.lt = lt
        return start + rate * lt

    # ------------------------------------------------------------ building
    def hall(self):
        """A clean factory hall: tanks along the walls instead of storage racks."""
        P = S.mat_plastic
        bpy.ops.mesh.primitive_plane_add(size=160, location=(0, 0, 0))
        S.obj_active().data.materials.append(P("floor", (0.03, 0.038, 0.06, 1), rough=0.6, coat=0.0))
        strip = S.mat_emit("strip", (0.75, 0.88, 1, 1), 7)
        self.shell = P("vshell", (0.6, 0.65, 0.72, 1), rough=0.55, coat=0.0)
        self.glow_red = S.mat_emit("vred", (1.0, 0.04, 0.03, 1), 5)
        self.glow_green = S.mat_emit("vgreen", (0.05, 1.0, 0.3, 1), 3)
        for i in range(9):
            y = -20 + i * 7
            for x in (-6.5, 6.5):
                self.box(f"strip{i}{x}", (0.25, 4.2, 0.1), (x, y, 10), strip)
            self.box(f"beam{i}", (30, 0.3, 0.5), (0, y + 3, 11), self.dark)
            for s in (-1, 1):
                bpy.ops.mesh.primitive_cylinder_add(radius=1.7, depth=5.4, location=(s * 10.5, y, 3.6), vertices=40)
                S.obj_active().data.materials.append(self.steel)
                bpy.ops.object.shade_smooth()
                for z in (2.2, 5.0):
                    bpy.ops.mesh.primitive_cylinder_add(radius=1.73, depth=0.08, location=(s * 10.5, y, z), vertices=40)
                    S.obj_active().data.materials.append(self.cy)
                self.box("pipe", (0.3, 7.0, 0.3), (s * 9.2, y, 7.2), self.blue, 0.1)
        for loc, col, e, size in (((-5, -18, 9), (1, .96, .92), 1900, 5), ((5, -5, 9), (.85, .93, 1), 1900, 6),
                                  ((-5, 6, 9), (1, .97, .93), 1900, 6), ((5, 17, 9), (.8, .9, 1), 1900, 6),
                                  ((-3, WALL - 9, 8), (.9, .95, 1), 1300, 6)):
            bpy.ops.object.light_add(type="AREA", location=loc)
            o = S.obj_active()
            o.data.energy, o.data.size, o.data.color = e, size, col
            o.rotation_euler = (Vector((0, loc[1] + 4, 1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    def tablet_mesh(self, chip=False):
        """Round tablet with a slightly domed top and bottom. A chipped one has a bite out of its edge."""
        prof = [(0.0, 1.0), (0.5, 0.97), (0.8, 0.84), (0.94, 0.66), (1.0, 0.45), (1.0, -0.45), (0.94, -0.66), (0.8, -0.84),
                (0.5, -0.97), (0.0, -1.0)]
        n, vs, fs = 40, [], []
        rng = random.Random(4)
        for r, z in prof:
            for i in range(n):
                a = 2 * math.pi * i / n
                q = r
                if chip:
                    da = abs((a - 4.6 + math.pi) % (2 * math.pi) - math.pi)
                    if da < 0.62:
                        q = min(r, 0.5 + 0.4 * (da / 0.62) ** 2 + rng.uniform(-0.03, 0.05))
                vs.append((q * R * math.cos(a), q * R * math.sin(a), z * H / 2))
        for k in range(len(prof) - 1):
            for i in range(n):
                j = (i + 1) % n
                fs.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
        me = bpy.data.meshes.new("tablet")
        me.from_pydata(vs, [], fs)
        me.polygons.foreach_set("use_smooth", [True] * len(fs))
        me.update()
        me.materials.append(self.tab)
        return me

    def tablet(self, kind=None, parent=None, loc=(0, 0, 0)):
        o = bpy.data.objects.new("tab", self.meshes[1 if kind == "chip" else 0])
        bpy.context.collection.objects.link(o)
        o.location, o.parent = loc, parent
        parts = [o, self.box("score", (R * 1.5, 0.018, 0.012), (0, 0, H / 2 - 0.004), self.line, 0.003, parent=o)]
        if kind == "spot":
            for z in (1, -1):
                bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=0.012, location=(0.1, -0.1, z * (H / 2 - 0.005)), vertices=20)
                q = S.obj_active()
                q.data.materials.append(self.ink)
                q.parent = o
                parts.append(q)
        if kind == "crack":
            x, y = -0.2, -0.17
            for i, (dx, dy) in enumerate(((0.12, 0.05), (0.1, -0.05), (0.13, 0.07), (0.07, -0.02))):
                parts.append(self.box("crk", (math.hypot(dx, dy) + 0.02, 0.022, 0.02), (x + dx / 2, y + dy / 2, H / 2 - 0.006),
                                      self.ink, 0.003, parent=o, rot=(0, 0, math.atan2(dy, dx))))
                x, y = x + dx, y + dy
        return o, parts

    def frame(self):
        P = S.mat_plastic
        self.tab, self.line = P("tabw", (0.8, 0.82, 0.86, 1), 0.5, 0.0), P("tabl", (0.36, 0.4, 0.48, 1), 0.7, 0.0)
        self.ink = P("tink", (0.02, 0.015, 0.015, 1), 0.7, 0.0)
        self.meshes = (self.tablet_mesh(), self.tablet_mesh(True))
        # hopper and feeder
        for s in (-1, 1):
            self.box("hs", (0.12, 4.0, 1.5), (s * 1.75, -11.4, 2.3), self.shell, 0.04)
            self.box("ht", (0.14, 4.0, 0.06), (s * 1.75, -11.4, 3.07), self.cy, 0.02)
            self.box("hl", (0.3, 0.3, 1.5), (s * 1.5, -12.6, 0.75), self.dark)
        self.box("hb", (3.5, 0.12, 1.5), (0, -13.4, 2.3), self.shell, 0.04)
        self.box("hf", (3.4, 5.4, 0.14), (0, -10.7, TOP - 0.02), self.steel, 0.03)
        rng = random.Random(6)
        self.heap = []
        for i in range(330):
            y = -13.1 + 3.6 * rng.random()
            top = 1.35 * min(1.0, (-9.2 - y) / 2.0) if y > -11.2 else 1.35
            o, _ = self.tablet(loc=(rng.uniform(-1.4, 1.4), y, TOP + 0.15 + rng.random() * max(0.05, top)))
            o.rotation_euler = (rng.uniform(-0.7, 0.7), rng.uniform(-0.7, 0.7), rng.uniform(0, 6))
            self.heap.append((o, Vector(o.location), rng.uniform(0, 6)))
        # lower belt
        ya = Y0 + 0.8
        self.box("ba", (2.3, Y_A - ya, 0.14), (0, (Y_A + ya) / 2, TOP - 0.07), self.belt)
        self.box("bab", (2.6, Y_A - ya - 0.3, 1.0), (0, (Y_A + ya) / 2, TOP - 0.68), self.shell, 0.08)
        for s in (-1, 1):
            self.box("bat", (0.05, Y_A - ya, 0.06), (s * 1.2, (Y_A + ya) / 2, TOP - 0.05), self.cy, 0.015)
            for y in (-7, -2, 3):
                self.box("leg", (0.3, 0.3, 0.5), (s * 1.0, y, 0.25), self.dark)
        self.holes = [self.box(f"ho{i}", (0.34, 0.34, 0.01), (0, 0, 0), self.stripe, 0.004) for i in range(2 * N)]
        # upper vacuum belt: tablets hang below it
        zb = TOP + H + 0.02
        self.zb = zb
        self.box("bb", (2.1, Y_B1 - Y_B0, 0.12), (0, (Y_B1 + Y_B0) / 2, zb + 0.06), self.belt)
        self.box("bbb", (2.3, Y_B1 - Y_B0 - 0.3, 0.8), (0, (Y_B1 + Y_B0) / 2, zb + 0.54), self.shell, 0.08)
        for s in (-1, 1):
            self.box("bbt", (0.05, Y_B1 - Y_B0, 0.06), (s * 1.17, (Y_B1 + Y_B0) / 2, zb + 0.2), self.cy, 0.015)
            for y in ((8.9, 12.4) if s < 0 else (3.6, 12.4)):
                self.box("bbl", (0.2, 0.2, zb + 0.9), (s * 1.75, y, (zb + 0.9) / 2), self.dark, 0.04)
                self.box("bbx", (0.7, 0.2, 0.2), (s * 1.45, y, zb + 0.8), self.dark, 0.04)
        # camera ring over the lower belt
        before = set(bpy.context.collection.objects)
        for s in (-1, 1):
            self.box("gp", (0.25, 0.5, 3.6), (s * 2.0, Y_CAM, 1.8), self.dark, 0.05)
        self.box("gt", (4.25, 0.5, 0.3), (0, Y_CAM, 3.7), self.dark, 0.06)
        self.box("gl", (3.6, 0.05, 0.07), (0, Y_CAM - 0.27, 3.7), self.cy, 0.02)
        self.flash = []
        for i, a in enumerate((-62, -31, 0, 31, 62)):
            a = math.radians(a)
            self.camera_box((math.sin(a) * 1.75, Y_CAM, TOP + 0.1 + math.cos(a) * 1.75), (0, a, 0))
        self.lamp_bar((0, Y_CAM - 0.62, 2.75), 1.7)
        self.lamp_bar((0, Y_CAM + 0.62, 2.75), 1.7)
        self.ring = [o for o in bpy.context.collection.objects if o not in before]
        # laser that measures the height
        self.box("lz", (0.7, 0.4, 0.5), (0, Y_LAS, 3.5), self.dark, 0.06)
        for s in (-1, 1):
            self.box("lzp", (0.15, 0.3, 2.2), (s * 1.5, Y_LAS, 2.6), self.dark, 0.04)
        self.box("lzt", (3.1, 0.3, 0.15), (0, Y_LAS, 3.7), self.dark, 0.04)
        self.beams = []
        for i in range(9):
            a, b = Vector((0, Y_LAS, 3.25)), Vector((-1.0 + i * 0.25, Y_LAS, TOP + 0.01))
            o = self.box("lb", (0.008, 0.008, (b - a).length), (a + b) / 2, self.glow_red, 0.002)
            o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
            self.beams.append(o)
        self.beams.append(self.box("ll", (2.1, 0.025, 0.012), (0, Y_LAS, TOP + 0.008), self.glow_red, 0.004))
        # cameras below the upper belt
        self.box("lo", (2.6, 1.0, 0.18), (0, Y_LOW, 0.1), self.dark, 0.04)
        for a in (-48, 0, 48):
            a = math.radians(a)
            self.camera_box((math.sin(a) * 1.3, Y_LOW, zb - math.cos(a) * 1.25), (0, math.pi - a, 0), 0.8)
        self.lamp_bar((0, Y_LOW - 0.7, 0.85), 1.5)
        bpy.ops.object.light_add(type="AREA", location=(0, Y_LOW, 0.4), rotation=(math.pi, 0, 0))
        S.obj_active().data.energy, S.obj_active().data.size = 90, 1.6
        self.lamp_bar((0, Y_LOW + 0.7, 0.85), 1.5)
        # air jets and the bin for bad tablets
        self.puffs = []
        for x in LANES:
            self.box("nz", (0.2, 0.2, 0.3), (x, Y_JET, zb - 0.0 + 1.05), self.yel, 0.04)
            e = S.empty("puff", loc=(x, Y_JET, zb - 0.3))
            for i in range(7):
                a = (i - 3) * 0.13
                self.box("pf", (0.022, 0.022, 0.75), (math.sin(a) * 0.4, 0.05 * (i % 2), -0.35), self.cy, 0.008, parent=e, rot=(0, -a, 0))
            self.puffs.append(e)
        for s in (-1, 1):
            self.box("rb", (0.1, 2.6, 0.75), (s * 1.25, Y_JET + 0.9, 0.45), self.shell, 0.03)
            self.box("rbt", (0.12, 2.6, 0.07), (s * 1.25, Y_JET + 0.9, 0.85), self.glow_red, 0.02)
            self.box("rb2", (2.6, 0.1, 0.75), (0, Y_JET + 0.9 + s * 1.3, 0.45), self.shell, 0.03)
            self.box("rbt2", (2.6, 0.12, 0.07), (0, Y_JET + 0.9 + s * 1.3, 0.85), self.glow_red, 0.02)
        for i in range(34):
            o, _ = self.tablet(rng.choice(("chip", "spot", "crack")), loc=(rng.uniform(-0.95, 0.95), Y_JET + 0.9 + rng.uniform(-0.95, 0.95), 0.2 + 0.2 * rng.random()))
            o.rotation_euler = (rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), rng.uniform(0, 6))
        # drum for the good ones
        cy = 14.5
        bpy.ops.mesh.primitive_cylinder_add(radius=1.35, depth=1.2, location=(0, cy, 0.6), vertices=48, end_fill_type="NOTHING")
        d = S.obj_active()
        d.data.materials.append(self.steel)
        md = d.modifiers.new("s", "SOLIDIFY")
        md.thickness = 0.08
        bpy.ops.mesh.primitive_torus_add(major_radius=1.36, minor_radius=0.05, location=(0, cy, 1.2), major_segments=48, minor_segments=8)
        S.obj_active().data.materials.append(self.glow_green)
        for i in range(190):
            a, q = rng.uniform(0, 6.283), 1.0 * math.sqrt(rng.random())
            o, _ = self.tablet(loc=(q * math.cos(a), cy + q * math.sin(a), 0.55 + 0.35 * (1 - q / 1.3) + 0.25 * rng.random()))
            o.rotation_euler = (rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), rng.uniform(0, 6))
        self.board()

    def camera_box(self, loc, rot, k=1.0):
        """Industrial camera that looks along its own -z axis."""
        e = S.empty("cam", loc=loc)
        e.rotation_euler = rot
        self.box("cb", (0.4 * k, 0.4 * k, 0.6 * k), (0, 0, 0.35 * k), self.shell, 0.05, parent=e)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.15 * k, depth=0.34 * k, location=(0, 0, -0.08 * k), vertices=28)
        o = S.obj_active()
        o.data.materials.append(self.dark)
        o.parent = e
        bpy.ops.mesh.primitive_torus_add(major_radius=0.15 * k, minor_radius=0.025 * k, location=(0, 0, -0.25 * k), major_segments=28, minor_segments=8)
        o = S.obj_active()
        o.data.materials.append(self.cy)
        o.parent = e

    def lamp_bar(self, loc, w):
        self.box("lbh", (w + 0.1, 0.16, 0.12), (loc[0], loc[1], loc[2]), self.dark, 0.03)
        self.box("lbw", (w, 0.1, 0.06), (loc[0], loc[1], loc[2] + (-0.06 if loc[2] > TOP else 0.06)), self.wht, 0.02)

    def board(self):
        """Wall of example tablets, checked one after another."""
        back = S.mat_flat("vboard", S.NAVY_LIN)
        self.box("vb", (5.0, 0.2, 7.0), (0, WALL + 0.2, 4.2), back, 0.05)
        for s in (-1, 1):
            self.box("vbe", (0.07, 0.24, 7.1), (s * 2.53, WALL + 0.2, 4.2), self.cy, 0.02)
            self.box("vbf", (5.1, 0.24, 0.07), (0, WALL + 0.2, 4.2 + s * 3.53), self.cy, 0.02)
        self.cells = []
        for i in range(12):
            c, r = i % 3, i // 3
            kind = {4: "chip", 6: "spot", 11: "crack"}.get(i)
            e = S.empty("cell", loc=(-1.6 + c * 1.6, WALL - 0.12, 6.75 - r * 1.7))
            e.rotation_euler = (math.radians(90), 0, 0)
            e.scale = (1.9,) * 3
            self.tablet(kind, parent=e)
            bars = [self.box("vf", sz, loc, self.glow_red if kind else self.glow_green, 0.006, parent=e) for sz, loc in
                    (((0.74, 0.03, 0.03), (0, 0.37, 0.05)), ((0.74, 0.03, 0.03), (0, -0.37, 0.05)),
                     ((0.03, 0.74, 0.03), (0.37, 0, 0.05)), ((0.03, 0.74, 0.03), (-0.37, 0, 0.05)))]
            self.cells.append(bars)
        self.scan = self.box("vs", (4.8, 0.03, 0.05), (0, WALL - 0.35, 3.5), self.cy, 0.01)

    def make_cells(self):
        pass

    def make_parcels(self):
        self.items = []
        rng = random.Random(9)
        for l, x in enumerate(LANES):
            for j in range(N):
                kind = BAD[l].get(j)
                root = S.empty(f"t{l}{j}")
                o, parts = self.tablet(kind, parent=root)
                o.rotation_euler = (0, 0, 0.0 if kind else rng.uniform(-0.5, 0.5))
                f, col = R + 0.06, self.glow_red if kind else self.cy
                det = [self.box("df", sz, loc, col, 0.005, parent=root) for sz, loc in
                       (((2 * f, .025, .025), (0, f, 0)), ((2 * f, .025, .025), (0, -f, 0)), ((.025, 2 * f, .025), (f, 0, 0)),
                        ((.025, 2 * f, .025), (-f, 0, 0)))]
                self.items.append(dict(l=l, j=j, x=x, kind=kind, root=root, parts=parts, det=det, jit=rng.uniform(-0.5, 0.5)))

    # ------------------------------------------------------------ animation
    def run(self, ts, shot=None):
        hero = Vector((LANES[0], 0, TOP))
        fire = [False, False]
        z0 = TOP + H / 2 + 0.005
        for n, it in enumerate(self.items):
            y = Y0 + (V * ts - Y0 + it["j"] * STEP) % (N * STEP)
            x, z, tilt = it["x"], z0, 0.0
            if y < Y0 + 2.2:
                x += it["jit"] * (1 - S.ease((y - Y0) / 2.0))
            hide = False
            if it["kind"] and y > Y_JET:  # blown off the upper belt
                tau = (y - Y_JET) / V
                y = Y_JET + 1.6 * tau
                z = z0 - 3.0 * tau - G / 2 * tau * tau
                tilt = 5.0 * tau
                fire[it["l"]] |= tau < 0.3
                if z < 0.35:
                    hide = tau > 0.5
                    z = max(z, 0.35)
            elif y > Y_B1:
                tau = (y - Y_B1) / V
                z = z0 - G / 2 * tau * tau
                tilt = 3.0 * tau
                hide = z < 0.8
            it["root"].location, it["root"].rotation_euler = (x, y, z), (-tilt, 0, 0)
            for o in it["parts"]:
                o.hide_render = hide
            seen = not hide and ((shot in ("cams", "macro", "laser") and y > Y_CAM) or
                                 (shot in ("under", "jet") and (y > Y_LOW if not it["kind"] else True)))
            for o in it["det"]:
                o.hide_render = not seen
            h = self.holes[n]
            h.location = (it["x"], y, TOP + 0.004) if y < Y_A - 0.2 else (it["x"], y, self.zb - 0.004)
            h.hide_render = hide or y < Y0 + 1.2 or y > Y_B1 - 0.2 or (it["kind"] is not None and y > Y_JET)
            if it["l"] == 0 and it["j"] == 0:
                hero = Vector((x, y, z))
        for e, on in zip(self.puffs, fire):
            for o in e.children:
                o.hide_render = not on
        for o, p, a in self.heap:  # the feeder shakes
            o.location = p + Vector((0.02 * math.sin(ts * 38 + a), 0.03 * math.sin(ts * 31 + a * 2), 0.02 * math.sin(ts * 45 + a)))
        for o in self.beams:
            o.hide_render = shot not in ("laser", "cams", "rush")
        for o in self.ring:  # the ring stands between the camera and the tablet in these shots
            o.hide_render = shot in ("macro", "laser")
        if shot == "screen":
            done = self.lt * 7.0
            for i, bars in enumerate(self.cells):
                for o in bars:
                    o.hide_render = done < i + 1
            self.scan.location.z = 7.5 - 6.6 * ((self.lt * 0.6) % 1)
        return hero

    def view(self, shot, k, h, t):
        nx, ny = self.nexo
        if shot == "rush":  # just above the belt, tablets race away from the camera
            return (1.9 - 0.8 * k, -7.6 + 1.0 * k, 4.0 - 0.3 * k), (0, 0.4, TOP + 0.5)
        if shot == "pile":
            return (2.3 - 1.2 * k, -6.2 - 0.6 * k, 5.2), (0, -11.0, TOP + 0.3)
        if shot == "cams":
            return (3.3 - 0.7 * k, -4.6 + 0.5 * k, 3.5), (0, 0.1, TOP + 0.75)
        if shot == "macro":  # travels with the chipped tablet
            return (h.x + 1.0 - 0.3 * k, h.y - 1.9 + 0.3 * k, h.z + 1.6), (h.x - 0.1, h.y + 0.05, h.z)
        if shot == "laser":
            return (2.1 - 0.5 * k, -0.9 + 0.3 * k, 3.1), (0.1, Y_LAS + 0.1, TOP + 0.4)
        if shot == "under":  # below the upper belt, looking up at the hanging tablets
            return (2.7 - 0.5 * k, Y_LOW - 3.6 + 0.5 * k, 0.75), (0, Y_LOW + 0.2, TOP - 0.1)
        if shot == "jet":
            return (2.9 - 0.4 * k, Y_JET - 2.3, 1.45), (0.3, Y_JET + 0.4, 1.3)
        if shot == "drum":
            return (2.6 - 0.8 * k, 18.8 - 0.6 * k, 4.4), (0, 13.9, 1.0)
        if shot == "screen":
            return (1.2 - 1.4 * k, WALL - 15.0 + 1.5 * k, 4.4), (0, WALL, 3.9)
        if shot == "nexo":
            return (nx - 1.5 + 0.4 * k, ny - 9.2 + 0.9 * k, 3.4), (nx + 0.6, ny, 2.75)
        return (nx - 1.2 + math.sin(t * 0.4) * 0.3, ny - 13.0, 4.7), (nx + 0.8, ny, 4.1)
