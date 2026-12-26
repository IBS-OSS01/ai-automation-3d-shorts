"""Original 3D combine harvester at night, for scripts with `"scene": "harvest"`.

The machine stands at the origin, drives towards +Y, and the field moves past it. Cameras on the cab scan the crop ahead,
the machine slows down before a thick part of the field, and one side is open in some shots to show the rotor, the
sieves, the fan and the grain tank. Generic design: no maker's logo, colours or exact product is copied.

Scale: 1 unit = 1 metre. Normal speed 1.7 m/s (6 km/h), slower in thick crop.
Shots: front | cams | map | reel | rotor | sieve | rear | unload | cab | nexo | panel.
"""
import math
import random

import bpy
from mathutils import Vector

import scene3d as S
from robots3d import Figure
from sorter3d import SorterWorld

ROW, KNIFE = 0.4, 6.0                    # distance between rows of crop, where the knife is (y)
FAST, SLOW = 1.7, 0.95
PERIOD, T0, T1 = 144.0, 60.0, 104.0      # the thick part of the field, repeated
SEE = 8.0                                # how far ahead the cameras look
WALL = -60.0
INSIDE = ("rotor", "sieve")


def kf(t, keys):
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if t <= b:
            f = max(0.0, (t - a) / (b - a))
            return tuple(x + (y - x) * f for x, y in zip(va, vb))
    return keys[-1][1]


class HarvestWorld(SorterWorld):
    shots = {"front": (23.5, 1.0), "cams": (24.0, 1.0), "map": (0.0, 1.0), "reel": (8.0, 0.8), "rotor": (10.0, 0.6),
             "sieve": (12.0, 0.6), "rear": (14.0, 1.0), "unload": (16.0, 1.0), "cab": (18.0, 1.0), "nexo": (5.0, 1.0), "panel": (5.0, 1.0)}
    nexo = (-3.6, -10.0)

    def sim_time(self, start, rate, lt):
        self.lt = lt
        return start + rate * lt

    # ------------------------------------------------------------ building
    def hall(self):
        """A field at night: dark soil and work lights."""
        P = S.mat_plastic
        bpy.ops.mesh.primitive_plane_add(size=240, location=(0, 20, 0))
        S.obj_active().data.materials.append(P("soil", (0.035, 0.026, 0.02, 1), 0.95, 0.0))
        self.shell, self.navy = P("hshell", (0.62, 0.66, 0.72, 1), 0.45, 0.0), P("hnavy", (0.012, 0.09, 0.3, 1), 0.45, 0.0)
        self.tyre = P("tyre", (0.012, 0.012, 0.014, 1), 0.85, 0.0)
        self.crop, self.crop2 = P("crop", (0.62, 0.4, 0.1, 1), 0.8, 0.0), P("cropT", (0.55, 0.47, 0.07, 1), 0.8, 0.0)
        self.straw, self.grain = P("straw", (0.7, 0.52, 0.2, 1), 0.8, 0.0), P("grain", (0.95, 0.52, 0.08, 1), 0.6, 0.0)
        self.lamp = S.mat_emit("hlamp", (1, 0.95, 0.85, 1), 9)
        for loc, tgt, col, e, size in (((-9, -9, 11), (0, 0, 1), (.8, .9, 1), 2300, 6), ((9, 3, 9), (0, 1, 1), (1, .95, .88), 1700, 5),
                                       ((0, 5, 7), (0, 14, 0), (1, .93, .8), 1500, 3), ((-7, 20, 9), (0, 8, 1), (.75, .88, 1), 2000, 6),
                                       ((8, 30, 10), (2, 22, 0), (1, .9, .75), 1500, 6), ((-7, -19, 7), (-3.6, -10, 2), (.95, .97, 1), 700, 4),
                                       ((-3, WALL - 9, 7), (0, WALL, 3), (.9, .95, 1), 500, 6)):
            bpy.ops.object.light_add(type="AREA", location=loc)
            o = S.obj_active()
            o.data.energy, o.data.size, o.data.color = e, size, col
            o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    def stalks(self, width, per, h, seed, mat, ears=True):
        """One row of crop as a single mesh: thin stalks with an ear on top."""
        rng, vs, fs = random.Random(seed), [], []
        for i in range(int(width / per)):
            x, y = -width / 2 + per * (i + rng.random()), rng.uniform(-ROW / 2, ROW / 2)
            z = h * rng.uniform(0.86, 1.08)
            dx, dy = (rng.uniform(-0.09, 0.09), rng.uniform(-0.09, 0.09)) if ears else (0, 0)
            a, r = rng.uniform(0, 6.28), 0.013
            n = len(vs)
            for zz, ox, oy in ((0, 0, 0), (z, dx, dy)):
                vs += [(x + ox + r * math.cos(a + j * 2.094), y + oy + r * math.sin(a + j * 2.094), zz) for j in range(3)]
            fs += [(n + j, n + (j + 1) % 3, n + 3 + (j + 1) % 3, n + 3 + j) for j in range(3)]
            if ears:
                n, c = len(vs), Vector((x + dx, y + dy, z))
                d = Vector((dx * 1.6, dy * 1.6, 0.17))
                vs += [tuple(c), tuple(c + d)] + [tuple(c + d * 0.42 + Vector((0.032 * math.cos(a + j * 1.571), 0.032 * math.sin(a + j * 1.571), 0)))
                                                  for j in range(4)]
                fs += [f for j in range(4) for f in ((n, n + 2 + (j + 1) % 4, n + 2 + j), (n + 1, n + 2 + j, n + 2 + (j + 1) % 4))]
        me = bpy.data.meshes.new("row")
        me.from_pydata(vs, [], fs)
        me.materials.append(mat)
        return me

    def link(self, name, me, parent=None):
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        o.parent = parent
        return o

    def cyl(self, r, d, loc, axis, mat, parent=None, seg=32):
        rot = {"x": (0, math.pi / 2, 0), "y": (math.pi / 2, 0, 0), "z": (0, 0, 0)}[axis]
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=loc, rotation=rot, vertices=seg)
        o = S.obj_active()
        bpy.ops.object.shade_smooth()
        o.modifiers.new("edge", "EDGE_SPLIT").split_angle = math.radians(40)
        o.data.materials.append(mat)
        o.parent = parent
        return o

    def pile(self, loc, n=36):
        """Heap of grain that fits a rectangular box: a bumpy sheet, highest in the middle."""
        rng, c = random.Random(8), [2 * i / n - 1 for i in range(n + 1)]
        vs = [(x, y, 0.35 + 0.65 * (math.cos(x * 1.5) * math.cos(y * 1.5)) ** 0.8 + rng.uniform(-0.012, 0.012)) for x in c for y in c]
        me = bpy.data.meshes.new("pile")
        me.from_pydata(vs, [], [(i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1, i * (n + 1) + j + 1) for i in range(n) for j in range(n)])
        me.materials.append(self.grain)
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        o = self.link("pile", me)
        o.location = loc
        return o

    def frame(self):
        self.sc.cycles.transparent_max_bounces = 12
        # crop: rows in front of the knife, rows on the right that stay for the next pass, stubble behind and on the left
        thin = [self.stalks(8.0, 0.062, 0.95, i, self.crop) for i in range(3)]
        thick = [self.stalks(8.0, 0.036, 1.25, 10 + i, self.crop2) for i in range(3)]
        side = [self.stalks(9.0, 0.075, 0.95, 20 + i, self.crop) for i in range(3)]
        side2 = [self.stalks(9.0, 0.042, 1.25, 30 + i, self.crop2) for i in range(3)]
        stub = [self.stalks(17.0, 0.11, 0.16, 40 + i, self.straw, False) for i in range(3)]
        self.rows = []
        for kind, x, y0, y1, a, b in (("swath", 0, 5.2, 34, thin, thick), ("side", 8.7, -14, 34, side, side2), ("stub", -4.4, -20, 5.6, stub, stub)):
            n = int((y1 - y0) / ROW)
            for i in range(n):
                o = self.link(kind, a[0])
                self.rows.append((kind, o, x, y0, i, n, a, b))
        self.body()
        self.header()
        self.inside()
        self.trailer()
        before = set(bpy.context.collection.objects)
        self.map_board()
        self.board = [o for o in bpy.context.collection.objects if o not in before]
        # speed table: distance driven after every 1/20 s
        self.dist, d = [0.0], 0.0
        for _ in range(20 * 200):
            ahead = (d + KNIFE) % PERIOD
            f = S.ease((ahead - (T0 - SEE - 1.0)) / 4.0) * (1 - S.ease((ahead - T1) / 3.0))
            d += (FAST + (SLOW - FAST) * f) / 20
            self.dist.append(d)

    def driven(self, ts):
        i = max(0.0, ts) * 20
        k = min(int(i), len(self.dist) - 2)
        return self.dist[k] + (self.dist[k + 1] - self.dist[k]) * (i - k)

    def body(self):
        b = self.box
        self.open = []                                          # parts that disappear when the side is opened
        b("left", (0.08, 6.4, 2.1), (-1.6, -1.2, 2.45), self.shell, 0.03)
        self.open.append(b("right", (0.08, 6.4, 2.1), (1.6, -1.2, 2.45), self.shell, 0.03))
        self.open.append(b("rband", (0.03, 6.0, 0.3), (1.655, -1.2, 2.2), self.navy, 0.01))
        self.open.append(b("rled", (0.03, 5.8, 0.05), (1.66, -1.2, 2.45), self.cy, 0.01))
        b("lband", (0.03, 6.0, 0.3), (-1.655, -1.2, 2.2), self.navy, 0.01)
        b("lled", (0.03, 5.8, 0.05), (-1.66, -1.2, 2.45), self.cy, 0.01)
        b("floor", (3.2, 6.4, 0.1), (0, -1.2, 0.98), self.dark)
        for x in (-1.45, 1.45):
            b("sill", (0.2, 6.6, 0.24), (x, -1.2, 1.05), self.dark, 0.04)
        b("frontw", (3.2, 0.1, 2.3), (0, 2.0, 2.35), self.navy, 0.03)
        b("backt", (3.2, 0.1, 0.8), (0, -4.4, 3.15), self.navy, 0.03)
        b("hood", (3.2, 2.6, 0.12), (0, -3.1, 3.52), self.shell, 0.04)
        for x in (-1.0, 1.0):
            b("tl", (0.3, 0.04, 0.12), (x, -4.47, 3.3), S.mat_emit("tail", (1, 0.05, 0.03, 1), 4), 0.02)
        # wheels
        self.wheels = []
        for x, y, r, w in ((1.95, 1.3, 1.0, 0.75), (-1.95, 1.3, 1.0, 0.75), (1.75, -3.3, 0.68, 0.5), (-1.75, -3.3, 0.68, 0.5)):
            e = S.empty("wheel", loc=(x, y, r))
            self.cyl(r * 0.93, w, (0, 0, 0), "x", self.tyre, e, 40)
            self.cyl(r * 0.5, w + 0.04, (0, 0, 0), "x", self.shell, e, 28)
            self.cyl(r * 0.16, w + 0.1, (0, 0, 0), "x", self.navy, e, 16)
            for i in range(18):
                a = i * math.pi / 9
                b("lug", (w * 0.98, 0.09, 0.14), (0, math.cos(a) * r * 0.94, math.sin(a) * r * 0.94), self.tyre, 0.02, parent=e, rot=(a, 0, 0.35 * (-1) ** i))
            self.wheels.append((e, r))
        b("axle", (3.4, 0.3, 0.3), (0, 1.3, 0.95), self.dark)
        b("axle2", (3.0, 0.24, 0.24), (0, -3.3, 0.7), self.dark)
        # cab
        g = bpy.data.materials.new("cabglass")
        g.use_nodes = True
        nt = g.node_tree
        nt.nodes.clear()
        out, mix, tr, gl = (nt.nodes.new("ShaderNode" + n) for n in ("OutputMaterial", "MixShader", "BsdfTransparent", "BsdfGlossy"))
        gl.inputs["Color"].default_value, gl.inputs["Roughness"].default_value = (0.5, 0.75, 0.9, 1), 0.12
        mix.inputs[0].default_value = 0.1
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(gl.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
        b("cabb", (2.1, 1.6, 0.5), (0, 2.85, 1.95), self.navy, 0.08)
        b("cabr", (2.3, 2.0, 0.22), (0, 2.85, 4.0), self.shell, 0.08)
        for x in (-1.0, 1.0):
            for y in (2.1, 3.6):
                b("cabp", (0.09, 0.09, 1.8), (x, y, 3.05), self.dark, 0.02)
            b("cabg", (0.02, 1.45, 1.75), (x, 2.85, 3.05), g, 0.005)
        b("cabf", (1.95, 0.02, 1.75), (0, 3.62, 3.05), g, 0.005)
        b("cabk", (2.0, 0.06, 1.75), (0, 2.08, 3.05), self.dark, 0.02)
        for x in (-0.85, -0.5, 0.5, 0.85):
            b("light", (0.24, 0.06, 0.14), (x, 3.87, 4.0), self.lamp, 0.03)
        self.cams = []
        for x in (-0.22, 0.22):
            b("cam", (0.26, 0.3, 0.24), (x, 3.85, 4.25), self.dark, 0.04)
            self.cyl(0.085, 0.06, (x, 4.02, 4.25), "y", self.cy, None, 20)
            self.cams.append(Vector((x, 4.05, 4.25)))
        seat = S.empty("seat", loc=(0, 2.65, 1.62))
        seat.scale = (0.45,) * 3
        self.driver = Figure(self, "driver", person=True)
        self.driver.root.parent = seat
        b("seatb", (0.7, 0.14, 0.9), (0, 2.3, 2.75), self.dark, 0.05)
        b("scr", (0.04, 0.34, 0.26), (0.62, 3.2, 2.75), self.cy, 0.01, rot=(0, 0, -0.7))
        b("wheelp", (0.06, 0.3, 0.06), (0, 3.35, 2.45), self.dark, 0.02, rot=(0.7, 0, 0))
        bpy.ops.mesh.primitive_torus_add(major_radius=0.2, minor_radius=0.025, location=(0, 3.25, 2.62), rotation=(-0.6, 0, 0))
        S.obj_active().data.materials.append(self.tyre)
        bpy.ops.object.light_add(type="AREA", location=(0, 3.1, 3.8))
        S.obj_active().data.energy, S.obj_active().data.size = 26, 0.9
        # grain tank on top, unloading pipe
        for sz, loc in (((3.3, 0.08, 0.9), (0, 1.75, 3.95)), ((3.3, 0.08, 0.9), (0, -1.75, 3.95)), ((0.08, 3.5, 0.9), (1.62, 0, 3.95)), ((0.08, 3.5, 0.9), (-1.62, 0, 3.95))):
            b("tank", sz, loc, self.navy, 0.02)
        b("tfl", (3.2, 3.4, 0.08), (0, 0, 3.48), self.dark)
        self.heap = self.pile((0, 0, 3.6))
        self.pipe = S.empty("pipe", loc=(-1.75, 0.6, 3.75))
        self.cyl(0.2, 0.9, (-1.75, 0.6, 3.4), "z", self.shell)
        self.cyl(0.19, 4.6, (0, -2.3, 0.3), "y", self.shell, self.pipe)
        b("spout", (0.42, 0.42, 0.5), (0, -4.6, 0.15), self.navy, 0.08, parent=self.pipe)
        # scan fans of the two cameras
        m = bpy.data.materials.new("fan")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out, mix, tr, em = (nt.nodes.new("ShaderNode" + n) for n in ("OutputMaterial", "MixShader", "BsdfTransparent", "Emission"))
        em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (0, 0.79, 1, 1), 1.2
        mix.inputs[0].default_value = 0.13
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
        me = bpy.data.meshes.new("fan")
        me.from_pydata([(0, 4.05, 4.25), (-3.9, KNIFE + SEE, 1.2), (3.9, KNIFE + SEE, 1.2)], [], [(0, 1, 2)])
        me.materials.append(m)
        self.fan = [self.link("fan", me)]
        e = S.empty("scan")
        self.scan = e
        self.fan.append(b("scanl", (7.8, 0.07, 0.07), (0, 0, 0), self.cy, 0.02, parent=e))
        for x in (-3.9, 3.9):
            self.fan.append(b("scanr", (0.05, SEE, 0.05), (x, KNIFE + SEE / 2, 1.35), self.cy, 0.02))
        self.fan.append(b("scane", (7.8, 0.05, 0.05), (0, KNIFE + SEE, 1.35), self.cy, 0.02))

    def header(self):
        b = self.box
        b("feeder", (1.3, 2.8, 0.75), (0, 3.5, 1.25), self.shell, 0.06, rot=(-0.32, 0, 0))
        b("hback", (8.0, 0.12, 1.15), (0, 4.65, 0.85), self.navy, 0.03)
        b("htop", (8.0, 0.2, 0.12), (0, 4.65, 1.45), self.shell, 0.03)
        b("hled", (7.6, 0.04, 0.05), (0, 4.53, 1.45), self.cy, 0.01)
        b("hfl", (8.0, 1.35, 0.08), (0, 5.3, 0.22), self.steel, 0.02)
        for x in (-4.0, 4.0):
            b("hside", (0.1, 1.5, 1.0), (x, 5.3, 0.72), self.navy, 0.05)
            b("div", (0.12, 1.0, 0.16), (x, 6.4, 0.32), self.yel, 0.05, rot=(-0.15, 0, 0))
            b("arm", (0.1, 1.6, 0.12), (x * 0.985, 5.3, 1.62), self.steel, 0.03, rot=(-0.12, 0, 0))
        # auger with a spiral that brings the crop to the middle
        self.aug = S.empty("auger", loc=(0, 5.05, 0.68))
        self.cyl(0.2, 7.8, (0, 0, 0), "x", self.steel, self.aug)
        for s in (-1, 1):
            for i in range(66):
                a, x = i * 0.42, s * (0.7 + i * 0.047)
                b("fl", (0.04, 0.16, 0.2), (x, 0.27 * math.cos(s * a), 0.27 * math.sin(s * a)), self.yel, 0.01, parent=self.aug, rot=(s * a + math.pi / 2, 0, 0))
        self.reel = S.empty("reel", loc=(0, 5.75, 1.6))
        self.cyl(0.07, 7.8, (0, 0, 0), "x", self.steel, self.reel)
        self.bats = []
        for i in range(6):
            a = i * math.pi / 3
            e = S.empty("bat", loc=(0, 0.72 * math.cos(a), 0.72 * math.sin(a)), parent=self.reel)
            b("bt", (7.7, 0.09, 0.09), (0, 0, 0), self.cy if i % 2 else self.shell, 0.02, parent=e)
            for j in range(26):
                b("tine", (0.025, 0.025, 0.34), (-3.75 + j * 0.3, 0, -0.18), self.steel, 0.005, parent=e)
            for x in (-3.7, -1.25, 1.25, 3.7):
                b("spoke", (0.05, 0.72, 0.05), (x, 0.36 * math.cos(a), 0.36 * math.sin(a)), self.steel, 0.01, parent=self.reel, rot=(a, 0, 0))
            self.bats.append(e)
        self.knife = S.empty("knife", loc=(0, KNIFE, 0.24))
        for i in range(52):
            b("kn", (0.09, 0.09, 0.03), (-3.9 + i * 0.153, 0.02, 0), self.wht, 0.004, parent=self.knife, rot=(0, 0, math.pi / 4))
            b("gd", (0.035, 0.24, 0.05), (-3.82 + i * 0.153, KNIFE + 0.06, 0.2), self.dark, 0.008)

    def inside(self):
        b = self.box
        self.rotor = S.empty("rotor", loc=(0, -1.2, 2.62))
        self.cyl(0.36, 5.2, (0, 0, 0), "y", self.steel, self.rotor)
        for i in range(74):
            a = i * 0.34
            b("rb", (0.12, 0.13, 0.24), (0.42 * math.cos(a), 2.5 - i * 0.068, 0.42 * math.sin(a)), self.yel, 0.02, parent=self.rotor, rot=(0, -a, 0))
        for i in range(9):   # the grate below the rotor
            a = math.radians(200 + i * 17.5)
            b("gr", (0.05, 5.0, 0.05), (0.68 * math.cos(a), -1.2, 2.62 + 0.68 * math.sin(a)), self.blue, 0.01)
        self.sieves = []
        for z in (1.78, 1.45):
            e = S.empty("sieve", loc=(0, -1.6, z))
            for x in (-1.35, 1.35):
                b("sf", (0.07, 4.6, 0.12), (x, 0, 0), self.cy, 0.02, parent=e)
            for i in range(24):
                b("sl", (2.7, 0.1, 0.02), (0, -2.2 + i * 0.19, 0), self.steel, 0.005, parent=e, rot=(0.5, 0, 0))
            self.sieves.append(e)
        self.wind = S.empty("wind", loc=(0, 1.35, 1.55))
        for i in range(6):
            a = i * math.pi / 3
            b("bl", (2.6, 0.03, 0.4), (0, 0.24 * math.cos(a), 0.24 * math.sin(a)), self.cy, 0.01, parent=self.wind, rot=(a + math.pi / 2, 0, 0))
        self.cyl(0.05, 2.8, (0, 0, 0), "x", self.steel, self.wind)
        # clean grain goes up on the left side, spout into the tank
        b("elev", (0.3, 0.4, 3.3), (-1.35, 0.95, 2.6), self.steel, 0.04)
        rng = random.Random(3)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.04, segments=10, ring_count=6, location=(0, 0, -5))
        seed = S.obj_active()
        seed.scale = (0.8, 1.5, 0.8)
        seed.data.materials.append(self.grain)
        bpy.ops.object.shade_smooth()

        def many(n):
            r = []
            for _ in range(n):
                o = self.link("g", seed.data)
                o.scale = seed.scale
                r.append((o, rng.random(), rng.uniform(-1, 1), rng.random()))
            return r
        self.falling, self.filling, self.pouring = many(420), many(70), many(260)
        flake = self.box("flake", (0.02, 0.11, 0.035), (0, 0, -5), self.straw, 0.003)
        stalk = self.box("stalk", (0.022, 0.4, 0.022), (0, 0, -5), self.straw, 0.004)
        self.chaff = [(self.link("c", flake.data), rng.random(), rng.uniform(-1, 1), rng.random()) for _ in range(170)]
        self.thrown = [(self.link("s", stalk.data), rng.random(), rng.uniform(-1, 1), rng.random()) for _ in range(230)]

    def trailer(self):
        b, x = self.box, -6.4
        self.tr = []
        for sz, loc in (((2.6, 0.1, 1.5), (x, 3.0, 1.95)), ((2.6, 0.1, 1.5), (x, -2.6, 1.95)), ((0.1, 5.6, 1.5), (x - 1.3, 0.2, 1.95)),
                        ((0.1, 5.6, 1.5), (x + 1.3, 0.2, 1.95)), ((2.6, 5.6, 0.12), (x, 0.2, 1.2))):
            self.tr.append(b("tb", sz, loc, self.blue, 0.03))
        for y in (3.0, -2.6):
            self.tr.append(b("tt", (2.7, 0.12, 0.08), (x, y, 2.72), self.cy, 0.02))
        for s in (-1.3, 1.3):
            self.tr.append(b("tt", (0.12, 5.7, 0.08), (x + s, 0.2, 2.72), self.cy, 0.02))
        self.tr.append(b("td", (0.2, 3.0, 0.2), (x, 4.4, 0.95), self.dark, 0.03))
        for sx in (-1.1, 1.1):
            for y in (-1.3, 0.0):
                self.tr.append(self.cyl(0.58, 0.4, (x + sx, y, 0.58), "x", self.tyre))
        self.theap = self.pile((x, 0.2, 1.5))
        self.tr.append(self.theap)

    def map_board(self):
        """Field map made from satellite pictures: brighter means thicker crop."""
        self.box("mb", (5.4, 0.2, 7.6), (0, WALL + 0.2, 4.2), S.mat_flat("mapboard", S.NAVY_LIN), 0.05)
        for s in (-1, 1):
            self.box("mbe", (0.07, 0.24, 7.7), (s * 2.73, WALL + 0.2, 4.2), self.cy, 0.02)
            self.box("mbf", (5.5, 0.24, 0.07), (0, WALL + 0.2, 4.2 + s * 3.83), self.cy, 0.02)
        cols = [S.mat_flat(f"mf{i}", c) for i, c in enumerate(((0.16, 0.1, 0.02, 1), (0.2, 0.2, 0.02, 1), (0.1, 0.27, 0.03, 1), (0.03, 0.42, 0.08, 1), (0.0, 0.62, 0.2, 1)))]
        for c in range(10):
            for r in range(14):
                x, z = -2.25 + c * 0.5, 0.95 + r * 0.5
                q = math.exp(-((x - 0.7) ** 2 / 1.6 + (z - 5.3) ** 2 / 2.2)) + 0.6 * math.exp(-((x + 1.6) ** 2 / 0.9 + (z - 2.4) ** 2 / 1.4)) + 0.1 * math.sin(c * 2.1 + r * 1.3)
                self.box("mc", (0.46, 0.05, 0.46), (x, WALL + 0.07, z), cols[max(0, min(4, int(q * 5 + 0.7)))], 0.02)
        self.dot = S.empty("dot", loc=(0.25, WALL - 0.05, 1.5))
        for sz, loc, m in (((0.3, 0.08, 0.5), (0, 0, 0), self.wht), ((0.9, 0.08, 0.14), (0, 0, 0.36), self.yel)):
            self.box("dt", sz, loc, m, 0.03, parent=self.dot)
        self.ahead = [self.box("da", (0.9, 0.05, 0.05), (0.25, WALL - 0.05, 2 + i * 0.35), self.wht, 0.01) for i in range(9)]

    def make_cells(self):
        pass

    def make_parcels(self):
        pass

    # ------------------------------------------------------------ animation
    @staticmethod
    def hide(objs, off):
        for o in objs:
            o.hide_render = off

    def run(self, ts, shot=None):
        d = self.driven(ts)
        inside = shot in INSIDE
        for kind, o, x, y0, i, n, a, b in self.rows:
            # the field stands still in the world: row number m sits at m * ROW, the machine has driven d
            first = math.ceil((d + y0) / ROW)
            m = first + (i - first) % n
            y = m * ROW - d
            thick = T0 <= (m * ROW) % PERIOD < T1
            me = (b if thick else a)[m % 3]
            if o.data is not me:
                o.data = me
            lean = 0.0
            if kind == "swath":
                lean = 0.75 * S.ease((KNIFE + 0.5 - y) / 1.1)
            else:
                lean = 0.03 * math.sin(m * 1.7 + ts * 2)
            o.location, o.rotation_euler = (x, y, 0), (lean, 0, 0)
            o.hide_render = (kind == "side" and (inside or (shot == "reel" and y < 8))) or (kind == "swath" and y < 5.3)
        self.hide(self.open, inside)
        for e, r in self.wheels:
            e.rotation_euler = (-d / r, 0, 0)
        self.hide([o for e, _ in self.wheels[::2] for o in e.children], inside)
        turn = d * 1.7
        self.reel.rotation_euler = (-turn, 0, 0)
        for e in self.bats:
            e.rotation_euler = (turn - 0.25, 0, 0)       # tines keep pointing down
        self.aug.rotation_euler = (-ts * 9, 0, 0)
        self.knife.location.x = 0.06 * math.sin(ts * 40)
        self.rotor.rotation_euler = (0, ts * 9, 0)
        self.wind.rotation_euler = (ts * 14, 0, 0)
        for i, e in enumerate(self.sieves):
            e.location.y = -1.6 + 0.05 * math.sin(ts * 26 + i * math.pi)
        for o, p, x, q in self.falling:                  # rotor -> sieve -> sieve -> floor -> elevator
            u = (ts * 0.42 + p) % 1
            y = 0.9 - 4.2 * q
            keys = [(0, (x * 0.45, y, 2.0)), (0.12, (x * 0.8, y, 1.84)), (0.2, (x * 0.85, y - 0.2, 1.95)), (0.27, (x * 0.9, y - 0.3, 1.82)),
                    (0.36, (x * 0.9, y - 0.32, 1.52)), (0.43, (x * 0.92, y - 0.3, 1.6)), (0.5, (x * 0.94, y - 0.26, 1.48)), (0.6, (x, y - 0.1, 1.07)),
                    (1, (x * 1.1 - 0.1, min(0.9, y + 1.6), 1.07))]
            o.location = kf(u, keys)
        for o, p, x, q in self.filling:                  # out of the elevator into the tank
            u = (ts * 1.3 + p) % 1
            o.location = (-1.2 + 1.1 * u + 0.08 * x, 0.95 - 0.7 * u + 0.1 * (q - 0.5), 4.35 + 0.35 * u - 0.9 * u * u)
        full = shot == "unload"
        level = 0.55 if not full else 0.5 - 0.05 * self.lt
        self.heap.scale = (1.57, 1.7, 0.6 + level)
        out = not (shot == "unload")
        self.pipe.rotation_euler = (0, 0, -math.pi / 2) if not out else (0, 0, 0.0)
        for o, p, x, q in self.pouring:
            u = (ts * 1.5 + p) % 1
            a = 6.283 * q
            r = 0.14 * abs(x) * (1 + 0.6 * u)
            o.location = (-6.35 + r * math.cos(a), 0.6 + r * math.sin(a), 3.75 - 0.3 * u - 1.35 * u * u)
            o.hide_render = out
        self.hide(self.tr, out)
        self.theap.scale = (1.25, 2.75, 0.95 + 0.1 * self.lt)
        for o, p, x, q in self.chaff:                    # light bits, blown out of the back
            u = (ts * 0.8 + p) % 1
            y = 0.6 - 3.6 * q
            o.location = (x * 1.2, y - 6.5 * u, 1.85 + 0.35 * math.sin(3 * u + q * 5) * u - 0.9 * max(0, u - 0.5))
            o.rotation_euler = (u * 14 + q * 6, u * 9, q * 6)
        for o, p, x, q in self.thrown:
            u = (ts * 0.75 + p) % 1
            tau = u * 1.33
            o.location = (x * (1.1 + 1.6 * u), -4.2 - 3.6 * tau, max(0.18, 1.9 + (0.6 * q) + 0.7 * tau - 3.2 * tau * tau))
            o.rotation_euler = (u * 7 + q * 6, u * 5 * x, q * 6.3)
        self.driver.pose((0, 0), 0.0, {s: (s * 0.3, 0.7, 0) for s in (-1, 1)}, {-1: (-0.35, 1.15, 2.6), 1: (0.5, 1.0, 2.5)}, lean=0.05,
                         turn=0.18 * math.sin(ts * 0.9))
        on = shot in ("cams", "front")
        self.hide(self.fan, not on)
        self.scan.location = (0, KNIFE + 0.4 + (SEE - 0.4) * ((ts * 0.55) % 1), 1.36)
        self.hide(self.board, shot != "map")     # it stands behind the machine
        z = 1.5 + 0.35 * (ts if shot == "map" else 0)
        self.dot.location.z = z
        for i, o in enumerate(self.ahead):
            o.location.z = z + 0.9 + 0.3 * i
            o.scale.x = 1.0
            o.hide_render = i / 9 > (self.lt * 0.9) % 1.2
        return Vector((0, KNIFE, 1.0))

    def view(self, shot, k, h, t):
        nx, ny = self.nexo
        if shot == "front":  # low in the crop ahead of the machine, it comes closer
            return (-3.6 + 1.6 * k, 17.5 - 3.5 * k, 3.4), (0.2, 4.0, 2.2)
        if shot == "cams":  # over the cab roof, looking where the cameras look
            return (-3.3 + 1.2 * k, -3.0 + 1.2 * k, 7.6), (0, 9.0, 1.4)
        if shot == "map":
            return (1.0 - 1.2 * k, WALL - 15.5 + 1.5 * k, 4.4), (0, WALL, 3.9)
        if shot == "reel":
            return (7.2 - 0.8 * k, 9.0 - 0.6 * k, 2.5), (2.2, 5.5, 0.9)
        if shot == "rotor":
            return (6.4 - 0.6 * k, 0.6 - 1.0 * k, 3.6), (0, -1.0, 2.2)
        if shot == "sieve":
            return (6.8 - 0.6 * k, 0.6 - 0.6 * k, 3.0), (0, 0.5, 1.65)
        if shot == "rear":
            return (4.6 - 1.4 * k, -11.6 + 0.8 * k, 5.6), (0, -2.5, 2.2)
        if shot == "unload":
            return (-10.6 + 1.0 * k, -8.6 + 0.8 * k, 6.6), (-4.6, 0.6, 3.5)
        if shot == "cab":
            return (-2.6 + 0.8 * k, 8.2 - 0.6 * k, 3.7), (0, 2.8, 3.0)
        if shot == "nexo":
            return (nx - 1.5 + 0.4 * k, ny - 9.2 + 0.9 * k, 3.4), (nx + 0.6, ny, 2.75)
        return (nx - 1.2 + math.sin(t * 0.4) * 0.3, ny - 13.0, 4.7), (nx + 0.8, ny, 4.1)
