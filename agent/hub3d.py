"""One parcel warehouse in 3D, for long videos with `"scene": "hub"`. It joins the machines of the Shorts into one line:

    trucks -> telescopic conveyors -> collector -> singulator -> DWS (measure, weigh, scan) -> linear belt sorter
    -> chutes -> roll cages -> trucks

The singulator (singulator3d.py) and the sorter (sorter3d.py) are reused as they are, each inside its own group, and a
second identical line stands beside the first (a collection instance, so it costs almost no memory). Generic designs:
no maker's logo, footage or exact product is copied. Scale: 2.4 units = 1 metre.

A beat with visual "machine" or "nexo" picks a camera with "shot" (see SHOTS). Optional on a beat: "at" moves the
simulation start and "rate" changes the speed.
"""
import math
import random
from contextlib import contextmanager

import bpy
from mathutils import Vector

import scene3d as S
import singulator3d as G
import sorter3d as L
from sorter3d import TOP

DOORS = (-14.4, -7.2, 0.0, 7.2, 14.4)   # five trucks per line, 3 m apart
WALL, TIP, COLL = -44.0, -56.0, -21.0   # dock wall, end of the boom inside the truck, collector belt
V_UN = 2.4                              # unloading belts: 1 m/s
GAP_UN = V_UN * 3.6                     # one parcel every 3.6 s per door = 1,000 an hour
DWS_Y = 24.0                            # on the singulator's exit belt
OY = G.Y_END + 12.0                     # where the sorter's own y = 0 is
OUT_Y = OY + 50.0                       # outbound dock wall
LINE2 = 40.0                            # the second line stands this far to the right
IN, SING, SORT = 0.0, 0.0, OY

# shot: (simulation time at the start, speed, where Nexo stands or None, part of the building the camera is in)
SHOTS = {
    "fly": (0.0, 1.0, None, "all"), "map": (0.0, 1.0, None, "all"), "two": (0.0, 1.0, None, "all"),
    "doors": (0.0, 0.8, None, "dock"), "truck": (0.0, 0.8, None, "dock"), "boom": (0.0, 0.7, None, "dock"),
    "stack": (0.0, 0.8, None, "dock"), "merge": (0.0, 0.8, None, "dock"),
    "pile": (-5.6, 0.7, None, "sing"), "infeed": (-6.0, 0.35, None, "sing"), "eyes": (-3.9, 0.3, None, "sing"),
    "matrix": (-2.9, 0.35, None, "sing"), "race": (-2.0, 0.28, None, "sing"), "rollers": (-0.1, 0.35, None, "sing"),
    "line": (1.2, 0.45, None, "sing"),
    "dws": (1.6, 0.35, None, "dws"), "scale": (2.6, 0.2, None, "dws"), "tunnel": (4.1, 0.06, None, "dws"),
    "dwsback": (3.0, 0.3, None, "dws"),
    "hero": (2.33, 0.7, None, "sort"), "cell": (-2.4, 0.22, None, "sort"), "scan": (-1.1, 0.35, None, "sort"),
    "track": (1.65, 0.16, None, "sort"), "divert": (3.1, 0.12, None, "sort"), "slide": (3.55, 0.12, None, "sort"),
    "back": (0.83, 0.7, None, "sort"),
    "cages": (0.0, 0.8, None, "load"), "load": (0.0, 0.8, None, "load"), "intruck": (0.0, 0.8, None, "load"),
    "nexo_dock": (0.0, 0.8, (-3.6, -33.0), "dock"), "nexo_sing": (0.0, 0.7, (-5.4, -3.0), "sing"),
    "nexo_dws": (0.0, 0.6, (-4.2, 20.0), "dws"), "nexo_sort": (-1.7, 0.7, (-3.6, OY - 1.0), "sort"),
    "nexo_load": (0.0, 0.8, (-10.8, OUT_Y - 18.0), "load"),
}
SPAN = {"all": (-90, 140), "dock": (-75, -8), "sing": (-30, 34), "dws": (0, 45), "sort": (18, 86), "load": (60, 125)}


class HubWorld(G.SingulatorWorld):
    # ------------------------------------------------------------ building
    @contextmanager
    def group(self, name, y=0.0):
        """Everything made inside hangs on one empty, so a whole machine can stand somewhere else in the hall."""
        root = S.empty(name)
        old = set(bpy.data.objects)
        yield root
        for o in bpy.data.objects:
            if o not in old and o is not root and o.parent is None:
                o.parent = root
        root.location = (0, y, 0)
        self.groups[name] = root

    @contextmanager
    def collection(self, name, inside=None):
        """New objects go into this collection. inside=None: only shown through instances."""
        col = bpy.data.collections.new(name)
        (inside or self.stock).children.link(col)
        vl = bpy.context.view_layer
        before = vl.active_layer_collection

        def find(lc):
            return lc if lc.collection == col else next((f for c in lc.children for f in [find(c)] if f), None)
        vl.active_layer_collection = find(vl.layer_collection)
        yield col
        vl.active_layer_collection = before

    def instance(self, col, loc, parent=None, rot=0.0):
        o = bpy.data.objects.new(f"i_{col.name}", None)
        o.instance_type, o.instance_collection = "COLLECTION", col
        o.location, o.rotation_euler, o.parent = loc, (0, 0, rot), parent
        bpy.context.collection.objects.link(o)
        return o

    def studio(self):
        self.groups = {}
        self.stock = bpy.data.collections.new("stock")  # templates: far below the floor, seen only as instances
        bpy.context.scene.collection.children.link(self.stock)
        with self.collection("line", bpy.context.scene.collection) as self.line:
            super().studio()
        self.line2 = bpy.data.objects.new("line2", None)
        self.line2.instance_type, self.line2.instance_collection = "COLLECTION", self.line
        self.line2.location = (LINE2, 0, 0)
        bpy.context.scene.collection.objects.link(self.line2)
        for col in self.stock.children:  # hide the originals, instances ignore this
            self.exclude(col)

    def exclude(self, col):
        def find(lc):
            return lc if lc.collection == col else next((f for c in lc.children for f in [find(c)] if f), None)
        find(bpy.context.view_layer.layer_collection).exclude = True

    def hall(self):
        main = bpy.context.scene.collection
        with self.collection("building", main):
            bpy.ops.mesh.primitive_plane_add(size=500, location=(0, 20, 0))
            S.obj_active().data.materials.append(S.mat_plastic("floor", (0.03, 0.038, 0.06, 1), rough=0.6, coat=0.0))
            rack = S.mat_plastic("rack", (0.5, 0.16, 0.02, 1), rough=0.4)
            carton = S.mat_plastic("carton", (0.30, 0.17, 0.08, 1), rough=0.75, coat=0.0)
            rng = random.Random(5)
            for i in range(17):  # one long row of storage racks along the left wall
                x, y = -21.5, -12 + i * 5.2
                self.box(f"post{i}", (0.18, 0.18, 7.5), (x + 0.7, y, 3.75), rack)
                for lv in range(3):
                    z = 1.4 + lv * 2.3
                    self.box(f"shelf{i}{lv}", (1.6, 5.2, 0.12), (x, y + 2.6, z), self.dark)
                    for k in range(3):
                        if rng.random() < 0.8:
                            h = rng.uniform(0.7, 1.5)
                            self.box(f"ct{i}{lv}{k}", (1.1, 1.3, h), (x, y + 0.9 + k * 1.6, z + 0.06 + h / 2), carton)
            self.box("side0", (0.4, OUT_Y - WALL, 9), (-24, (WALL + OUT_Y) / 2, 4.5), self.dark)
            self.box("side1", (0.4, OUT_Y - WALL, 9), (LINE2 + 24, (WALL + OUT_Y) / 2, 4.5), self.dark)
        with self.collection("roof", main) as self.roof:
            strip = S.mat_emit("strip", (0.75, 0.88, 1, 1), 7)
            for i in range(23):
                y = -44 + i * 7
                for x in (-13, -6.5, 6.5, 13, LINE2 - 13, LINE2 - 6.5, LINE2 + 6.5):
                    self.box(f"strip{i}{x}", (0.25, 4.2, 0.1), (x, y, 10), strip)
                self.box(f"beam{i}", (90, 0.3, 0.5), (LINE2 / 2, y + 3, 11), self.dark)
        self.lamps = []
        cols = ((1, .96, .92), (.85, .93, 1), (1, .97, .93), (.8, .9, 1))
        for i in range(15):  # part of the line, so the second line is lit as well
            x, y = (-5 if i % 2 == 0 else 5), -62 + i * 13.0
            inside = WALL + 2 < y < OUT_Y - 2
            z = 9 if inside else 5.4
            bpy.ops.object.light_add(type="AREA", location=(x if inside else 0, y, z))
            o = S.obj_active()
            o.data.energy, o.data.size, o.data.color = (2300 if inside else 500), 5.5, cols[i % 4]
            o.rotation_euler = (Vector((0, y + (4 if inside else 0), 1)) - Vector(o.location)).to_track_quat("-Z", "Y").to_euler()
            o.visible_glossy = False  # no white blobs on the shiny floor
            self.lamps.append(o)

    def robot(self):
        """Nexo with two cool rim lights from behind that travel with him."""
        super().robot()
        for loc, col in (((2.8, 3.0, 3.6), (0.0, 0.79, 1.0)), ((-2.8, 3.0, 3.2), (0.15, 0.35, 1.0))):
            bpy.ops.object.light_add(type="AREA", location=loc)
            o = S.obj_active()
            o.data.energy, o.data.size, o.data.color = 260, 2.0, col
            o.rotation_euler = (Vector((0, 0, 1.4)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
            o.parent = self.rig
            o.visible_glossy = False

    def frame(self):
        with self.group("sing"):
            G.SingulatorWorld.frame(self)
        with self.group("sort", OY):
            L.SorterWorld.frame(self)
        with self.group("dock"):
            self.dock()
        with self.group("dws"):
            self.dws()
        with self.group("load"):
            self.outbound()
        self.signs()

    def make_cells(self):
        with self.group("sing_cells"):
            G.SingulatorWorld.make_cells(self)
        with self.group("sort_cells", OY):
            L.SorterWorld.make_cells(self)

    def make_parcels(self):
        with self.group("sing_items"):
            G.SingulatorWorld.make_parcels(self)
        with self.group("sort_items", OY):
            L.SorterWorld.make_parcels(self)
        with self.group("dock_items"):
            self.dock_parcels()

    def carton_mats(self):
        if not hasattr(self, "_mats"):
            P = S.mat_plastic
            kraft, white = P("kraft2", (0.42, 0.22, 0.09, 1), 0.7, 0.0), P("white2", (0.8, 0.82, 0.85, 1), 0.5, 0.1)
            dkraft = P("kraft3", (0.30, 0.15, 0.06, 1), 0.7, 0.0)
            pink, teal = P("pink2", (0.75, 0.06, 0.2, 1), 0.3, 0.4), P("teal2", (0.02, 0.42, 0.38, 1), 0.3, 0.4)
            self._mats = dict(kraft=kraft, white=white, dkraft=dkraft, pink=pink, teal=teal,
                              tape=P("tape2", (0.62, 0.42, 0.2, 1), 0.3))
        return self._mats

    def trailer(self, name, filled):
        """Inside of a truck: floor, walls, roof, light strip. Opens at y = 0 and runs to y = -24."""
        M = self.carton_mats()
        panel = S.mat_plastic(f"panel{filled}", (0.42, 0.46, 0.52, 1), rough=0.5, coat=0.1)
        lamp = S.mat_emit(f"trlamp{filled}", (0.9, 0.95, 1, 1), 5)
        with self.collection(name) as col:
            self.box("tf", (5.9, 24, 0.12), (0, -12, 0.06), self.steel)
            self.box("tr", (5.9, 24, 0.12), (0, -12, 6.1), panel)
            self.box("tb", (5.9, 0.12, 6), (0, -24, 3), panel)
            for s in (-1, 1):
                self.box(f"tw{s}", (0.12, 24, 6), (s * 2.95, -12, 3), panel)
                for i in range(8):
                    self.box(f"trib{s}{i}", (0.05, 0.12, 5.9), (s * 2.87, -1.5 - i * 3, 3), self.steel, 0.01)
                self.box(f"tl{s}", (0.1, 20, 0.08), (s * 1.6, -12, 6.0), lamp, 0.01)
            if filled:  # a wall of parcels with some already taken out
                rng = random.Random(9)
                for depth in range(3):
                    x = -2.75
                    while x < 2.5:
                        w = min(rng.choice((0.9, 1.1, 1.35)), 2.8 - x)
                        z = 0.13
                        top = (3.4 + 1.6 * abs(math.sin(x * 1.3 + 0.6))) if depth == 0 else 5.4
                        while z < top:
                            h = rng.choice((0.5, 0.65, 0.85))
                            d = rng.uniform(1.0, 1.3)
                            m = M[rng.choice(("kraft", "kraft", "dkraft", "kraft", "white", "teal"))]
                            y = -16.5 - depth * 1.4 - rng.uniform(0, 0.25)
                            self.box("s", (w - 0.04, d, h - 0.03), (x + w / 2, y, z + h / 2), m, 0.02)
                            if rng.random() < 0.6:
                                self.box("st", (0.09, d + 0.01, h - 0.02), (x + w / 2, y, z + h / 2), M["tape"], 0.004)
                            z += h
                        x += w
        return col

    def dock_wall(self, y, sign):
        """Wall with five open doors, numbers and door lights. sign: which side the hall is on (+1 = towards +y)."""
        wall = S.mat_plastic(f"wall{sign}", (0.05, 0.07, 0.12, 1), rough=0.6, coat=0.0)
        self.box("lintel", (40, 0.4, 3.2), (0, y, 7.6), wall)
        edges = [-20.0] + [e for x in DOORS for e in (x - 2.7, x + 2.7)] + [20.0]
        for i in range(0, len(edges), 2):
            a, b = edges[i], edges[i + 1]
            self.box(f"pier{i}", (b - a, 0.4, 6), ((a + b) / 2, y, 3), wall)
        for n, x in enumerate(DOORS, 1):
            for s in (-1, 1):
                self.box(f"jamb{n}{s}", (0.14, 0.5, 6), (x + s * 2.75, y, 3), self.cy, 0.02)
            self.box(f"head{n}", (5.6, 0.5, 0.14), (x, y, 6.05), self.cy, 0.02)
            o = S.text3d(f"door{sign}{n}", str(n), 1.3, self.wht, extrude=0.01, loc=(x, y + sign * 0.26, 7.3), font=self.font)
            if sign > 0:
                o.rotation_euler = (math.radians(90), 0, math.radians(180))

    def dock(self):
        self.dock_wall(WALL, 1)
        shell = self.trailer("truck_in", True)
        with self.collection("boom") as boom:  # three sections that slide out of each other, belt on top
            for i, (a, b, w, h) in enumerate(((-24.6, -42.0, 2.1, 0.75), (-42.0, -49.5, 1.75, 0.5), (-49.5, TIP, 1.45, 0.3))):
                ln, mid = a - b, (a + b) / 2
                self.box(f"bs{i}", (w, ln, h), (0, mid, TOP - 0.1 - h / 2), self.blue, 0.05)
                self.box(f"bb{i}", (w - 0.35, ln, 0.06), (0, mid, TOP - 0.05), self.belt, 0.02)
                for s in (-1, 1):
                    self.box(f"be{i}{s}", (0.05, ln, 0.05), (s * (w / 2 - 0.06), mid, TOP - 0.03), self.cy, 0.01)
            for y in (-26.5, -33.0, -39.5):
                self.box("bl", (1.7, 0.5, TOP - 0.8), (0, y, (TOP - 0.8) / 2), self.steel)
            self.box("btip", (1.5, 0.3, 0.5), (0, TIP, TOP - 0.3), self.yel, 0.08)
        for x in DOORS:
            self.instance(shell, (x, WALL - 0.2, 0))
            self.instance(boom, (x, 0, 0))
        # collector: two belts that run to the middle, then the bulk belt to the singulator
        self.box("coll", (34, 3.4, 0.14), (0, COLL, TOP - 0.07), self.belt)
        self.box("bulk", (6, 5.0, 0.14), (0, -16.9, TOP - 0.07), self.belt)
        for s in (-1, 1):
            self.box(f"cw{s}", (14, 0.14, 0.7), (s * 10.1, -19.2, TOP + 0.1), self.blue)
            self.box(f"cwt{s}", (14, 0.05, 0.05), (s * 10.1, -19.2, TOP + 0.48), self.cy, 0.01)
            self.box(f"ce{s}", (0.14, 3.6, 0.7), (s * 17.05, COLL, TOP + 0.1), self.blue)
            self.box(f"bw{s}", (0.14, 4.6, 0.7), (s * 3.1, -17.0, TOP + 0.1), self.blue)
            self.box(f"bwt{s}", (0.05, 4.6, 0.05), (s * 3.1, -17.0, TOP + 0.48), self.cy, 0.01)
            for i in range(4):
                self.box(f"cl{s}{i}", (0.18, 2.6, TOP - 0.2), (s * (2 + i * 4.6), COLL, (TOP - 0.2) / 2), self.steel)
        for xa, xb in zip((-17.0,) + tuple(x + 1.15 for x in DOORS), tuple(x - 1.15 for x in DOORS) + (17.0,)):
            if xb - xa > 0.2:  # back wall of the collector between the conveyors
                self.box(f"cb{xa}", (xb - xa, 0.14, 0.7), ((xa + xb) / 2, COLL - 1.75, TOP + 0.1), self.blue)

    def dock_parcels(self):
        """Path of each parcel: out of the truck on the boom, along the collector to the middle, on to the singulator."""
        M = self.carton_mats()
        kinds = [((1.0, 0.95, 0.6), "kraft"), ((0.75, 0.8, 0.42), "white"), ((0.95, 1.1, 0.2), "pink"), ((0.9, 0.85, 0.75), "dkraft"),
                 ((0.85, 1.0, 0.18), "teal"), ((0.7, 0.75, 0.4), "kraft")]
        rng = random.Random(4)
        self.un = []
        for d, x in enumerate(DOORS):
            side = 0 if x == 0 else math.copysign(1, x)
            outer = abs(x) > 10
            lane_y = COLL + (0 if not side else (-0.75 if outer else 0.75))
            lane_x = side * (0.95 if outer else 2.05)
            path = [Vector((x, TIP + 0.5, 0)), Vector((x, lane_y, 0)), Vector((lane_x, lane_y, 0)), Vector((lane_x, -13.6, 0))]
            length = sum((b - a).length for a, b in zip(path, path[1:]))
            n = math.ceil(length / GAP_UN)
            phase = {0: 5.0}.get(side, (0.0 if outer else -2.88) + (4.3 if side > 0 else 0))
            for i in range(n):
                (sx, sy, sz), mat = rng.choice(kinds)
                root = S.empty(f"un{d}{i}")
                self.box("ub", (sx, sy, sz), (0, 0, sz / 2), M[mat], 0.09 if sz < 0.25 else 0.025, parent=root)
                if sz > 0.25:
                    self.box("ut", (sx + .006, .09, sz + .006), (0, 0, sz / 2), M["tape"], .004, parent=root)
                self.box("ul", (0.36, 0.28, 0.01), (0.12, -0.12, sz + 0.004), M["white"], 0.002, parent=root)
                self.un.append((root, path, length, n * GAP_UN, i * GAP_UN + phase, math.radians(rng.uniform(-12, 12))))

    def dws(self):
        """Measuring station on the singulator's exit belt: weighing belt, light curtain, camera tunnel, screen."""
        y = DWS_Y
        self.box("scaleb", (1.95, 2.6, 0.05), (0, y - 3.4, TOP + 0.0), self.steel, 0.02)
        for s in (-1, 1):
            self.box(f"scy{s}", (0.12, 2.6, 0.16), (s * 1.05, y - 3.4, TOP + 0.05), self.yel, 0.02)
            self.box(f"scl{s}", (0.3, 2.4, TOP - 0.3), (s * 0.8, y - 3.4, (TOP - 0.3) / 2), self.dark)
            self.box(f"dp{s}", (0.3, 2.4, 4.6), (s * 1.7, y + 0.2, 2.3), self.dark, 0.08)
            self.box(f"dl{s}", (0.06, 0.08, 2.0), (s * 1.52, y - 1.03, 2.8), self.cy, 0.02)
            self.box(f"dc{s}", (0.4, 0.5, 0.4), (s * 1.35, y - 0.4, 3.7), self.steel, 0.06, rot=(0, s * 0.7, 0))
        self.box("dtop", (3.9, 2.4, 0.5), (0, y + 0.2, 4.75), self.dark, 0.1)
        self.box("dtl", (3.5, 0.08, 0.1), (0, y - 1.05, 4.55), self.cy, 0.02)
        for i in (-0.7, 0.7):
            self.box(f"dh{i}", (0.4, 0.5, 0.45), (i, y - 0.4, 4.35), self.steel, 0.06)
        S.text3d("dwst", "SIZE  WEIGHT  CODE", 0.3, self.wht, extrude=0.01, loc=(0, y - 1.02, 4.8), font=self.font)
        self.curtain = [self.box(f"cu{i}", (3.0, 0.02, 0.02), (0, y - 1.0, TOP + 0.12 + i * 0.3), self.cy, 0.004) for i in range(7)]
        # tag that floats over the measured parcel
        self.mtag = S.empty("mtag")
        self.box("mp", (3.2, 0.08, 1.05), (0, 0, 0), self.dark, 0.08, parent=self.mtag)
        self.box("mr", (3.3, 0.05, 1.15), (0, 0.03, 0), self.yel, 0.09, parent=self.mtag)
        S.text3d("m1", "40 x 35 x 26 cm", 0.36, self.wht, extrude=0.008, parent=self.mtag, loc=(0, -0.06, 0.2), font=self.font)
        S.text3d("m2", "2.4 kg", 0.36, self.yel, extrude=0.008, parent=self.mtag, loc=(0, -0.06, -0.25), font=self.font)
        self.box("ml", (0.03, 0.03, 0.7), (0, 0.03, -0.9), self.yel, 0.005, parent=self.mtag)

    def outbound(self):
        """Roll cages on flat floor robots, going into the trucks."""
        self.dock_wall(OUT_Y, -1)
        shell = self.trailer("truck_out", False)
        M = self.carton_mats()
        bar = S.mat_plastic("cagebar", (0.45, 0.5, 0.58, 1), rough=0.3, metal=0.8)
        with self.collection("cage") as cage:
            self.box("agv", (1.3, 1.7, 0.28), (0, 0, 0.2), self.dark, 0.08)
            self.box("agvl", (1.34, 1.74, 0.05), (0, 0, 0.26), self.cy, 0.02)
            self.box("cf", (1.8, 2.0, 0.08), (0, 0, 0.42), bar, 0.02)
            for sx in (-1, 1):
                for i in range(6):
                    self.box("cv", (0.05, 0.05, 3.2), (sx * 0.88, -0.95 + i * 0.38, 2.0), bar, 0.01)
                for z in (1.2, 2.4, 3.6):
                    self.box("ch", (0.05, 1.95, 0.05), (sx * 0.88, 0, z), bar, 0.01)
            for z in (1.2, 2.4, 3.6):
                self.box("cr", (1.8, 0.05, 0.05), (0, 0.97, z), bar, 0.01)
            rng = random.Random(2)
            z = 0.46
            while z < 2.9:
                h = rng.choice((0.5, 0.62, 0.7))
                for sx in (-0.42, 0.42):
                    for sy in (-0.46, 0.46):
                        m = M[rng.choice(("kraft", "kraft", "dkraft", "white", "teal", "pink"))]
                        self.box("cp", (0.78, 0.86, h - rng.uniform(0.03, 0.12)), (sx, sy, z + h / 2 - 0.03), m, 0.02)
                z += h
        for x in DOORS:
            self.instance(shell, (x, OUT_Y + 0.2, 0), rot=math.pi)
        self.cages = [(self.instance(cage, (x, 0, 0)), x, i, d) for d, x in enumerate(DOORS) for i in range(5)]
        self.parked = [self.instance(cage, (x + 3.6, OUT_Y - 6 - r * 2.6, 0)) for x in DOORS[:-1] for r in range(4)]
        # yellow lane marks on the floor
        for x in DOORS:
            for s in (-1, 1):
                self.box("lane", (0.1, 16, 0.02), (x + s * 1.3, OUT_Y - 9, 0.01), self.yel, 0.004)

    def signs(self):
        """Big step names on the floor, readable from above."""
        self.floor_signs = []
        for n, (txt, y) in enumerate((("UNLOAD", -14), ("SEPARATE", 5), ("MEASURE", DWS_Y - 1), ("SORT", OY + 12), ("LOAD", OUT_Y - 17)), 1):
            for body, size, mat, x, dy in ((str(n), 4.5, self.yel, -9.5, 1.6), (txt, 1.9, self.wht, -9.5, -1.9)):
                o = S.text3d(f"sign{n}{body}", body, size, mat, extrude=0.02, loc=(x, y + dy, 0.03), font=self.font)
                self.floor_signs.append((o, y, dy))

    # ------------------------------------------------------------ animation
    def run_hub(self, ts, shot, lt):
        G.SingulatorWorld.run(self, ts, shot)
        h = Vector((0, 0, 0))
        for root, path, length, period, start, yaw in self.un:
            s = (ts * V_UN + start) % period
            for o in root.children:
                o.hide_render = s > length
            for a, b in zip(path, path[1:]):
                seg = (b - a).length
                if s <= seg:
                    p = a.lerp(b, s / seg)
                    root.location = (p.x, p.y, TOP + 0.01)
                    break
                s -= seg
            root.rotation_euler = (0, 0, yaw)
        for o, x, i, d in self.cages:
            y = OUT_Y - 18 + (ts * 1.7 + i * 7.6 + d * 2.9) % 38
            o.location = (x, y, 0)
        for i, o in enumerate(self.curtain):
            o.hide_render = shot not in ("dws", "scale", "tunnel", "nexo_dws", "dwsback")
        return h

    def pose(self, t):
        S.World3D.pose(self, t)
        segs = self.tl["segs"]
        seg = segs[0]
        for s in segs:
            if t >= s["t0"] - 0.3:  # same moment the long-video compositor changes beat
                seg = s
        t0 = 0.0 if seg is segs[0] else seg["t0"] - 0.3
        lt = t - t0
        dur = max(2.0, seg.get("t_next", seg["t1"] + 0.6) - 0.3 - t0)
        b = seg.get("point") or {}
        shot = b.get("shot") or "nexo_sing"
        start, rate, nexo, part = SHOTS[shot]
        ts = b.get("at", start) + b.get("rate", rate) * lt
        self.run_hub(ts, shot, lt)
        hs = L.SorterWorld.run(self, ts)
        it = self.items[G.HERO]["root"].location
        hg = Vector((it.x, it.y, TOP))
        # the camera moves for the whole beat, so a long shot never stands still
        k = lt / dur
        k = 0.7 * k + 0.3 * k * k * (3 - 2 * k)
        for o in [self.glow] + list(self.rig.children_recursive):
            o.hide_render = nexo is None
        if nexo:
            self.rig.location = (*nexo, 0.65 + math.sin(t * 2.2) * 0.08)
            self.glow.location = (*nexo, 0.01)
        self.show(shot, part)
        self.panel = b.get("visual") in ("demo", "compare", "overlay")
        cam, tgt, lens = self.hub_view(shot, k, hg, hs, nexo, t)
        self.cam.data.lens = lens
        self.cam.data.clip_end = 400
        self.cam.location, self.tgt.location = cam, tgt

    def show(self, shot, part):
        """Only what this camera can see is rendered."""
        if getattr(self, "_shown", None) == shot:
            return
        self._shown = shot
        top = part == "all"
        a, z = SPAN[part]
        for o in self.lamps:
            o.hide_render = not a - 12 < o.location.y < z + 12
        self.roof.hide_render = top
        for o, y, dy in self.floor_signs:  # readable from the camera's side: the map looks across the line
            o.hide_render = not top
            side = shot == "map"
            o.rotation_euler = (0, 0, math.pi / 2 if side else 0)
            o.location.xy = (-10.5 - dy * 1.6, y) if side else (-9.5, y + dy)
            o.scale = [1.7 if side else 1.0] * 3
        self.hood.hide_render = shot == "infeed"

    def hub_view(self, shot, k, hg, hs, nexo, t):
        """Camera position, target and lens for this moment."""
        for o in self.mtag.children:
            o.hide_render = not (shot in ("tunnel", "dwsback") and DWS_Y + 2.2 < hg.y < 33)
        self.mtag.location = (hg.x, hg.y, TOP + 2.0)
        self.mtag.rotation_euler = (0, 0, math.pi - 0.45 if shot == "dwsback" else math.pi * 0.75)
        for o in list(self.tag.children_recursive) + self.team:
            o.hide_render = True
        if nexo:
            x, y = nexo
            if not self.wide:  # Shorts: captions sit at 78% height, so all of Nexo stays above them
                if self.panel:  # and below a 2D panel in the upper half
                    return (x + 0.6, y - 9.4 + 0.8 * k, 3.95), (x + 0.2, y, 3.95), 24.5  # wide lens: a wall is close behind
                return (x + 0.6, y - 9.4 + 0.8 * k, 3.3), (x + 0.2, y, 2.75), 35
            return (x + 0.6 + 0.4 * k, y - 9.0 + 0.8 * k, 3.3), (x + 2.6, y, 2.6), 44
        if shot in ("pile", "infeed", "eyes", "matrix", "race", "rollers", "line"):
            cam, tgt = G.SingulatorWorld.view(self, shot, k, hg, t)
            return cam, tgt, 38
        if shot in ("hero", "cell", "scan", "track", "divert", "slide", "back"):
            cam, tgt = L.SorterWorld.view(self, shot, k, hs, t)
            for o in self.team:  # the belts stop glowing once the parcel has left them
                o.hide_render = o.hide_render or hs.x > 1.3
            return (cam[0], cam[1] + OY, cam[2]), (tgt[0], tgt[1] + OY, tgt[2]), 38
        mid = LINE2 / 2
        if shot == "fly":  # along line 1 from the trucks to the trucks
            y = -66 + 128 * k
            return (3 - 5 * k, y, 21 - 4 * k), (-2, y + 21, 0), 35
        if shot == "map":  # the whole line from above
            return (mid + 62 - 5 * k, 19, 86), (mid - 6, 19, 0), 41
        if shot == "two":
            return (mid + 6 - 12 * k, -84 + 10 * k, 40), (mid, 0, 0), 38
        if shot == "doors":  # inside the hall, along the row of conveyors
            return (17.5 - 5 * k, -26.0, 7.6), (-3, -38, 1.2), 38
        if shot == "truck":  # over the boom into the truck
            return (1.7 - 0.5 * k, -36 - 7 * k, 4.4), (0, -58, 1.9), 36
        if shot == "stack":  # inside the truck, close to the wall of parcels
            return (-1.9 + 0.5 * k, -50.5 - 1.6 * k, 4.2), (0.3, -60, 2.0), 32
        if shot == "boom":  # from inside the truck, parcels run away into the hall
            return (1.9 - 0.3 * k, -57.0 + 3 * k, 3.9), (-0.2, -44, 1.7), 32
        if shot == "merge":  # above the collector
            return (9.0 - 3 * k, -30.5 + 2 * k, 8.8), (0, -19.0, TOP), 36
        if shot == "dws":
            return (5.2 - 0.8 * k, 14.5 + 1.8 * k, 4.6), (0, 22.4, 2.5), 38
        if shot == "scale":  # close to the weighing belt
            return (4.0 - 0.5 * k, 17.0 + 0.8 * k, 3.6), (0, 20.9, TOP + 0.3), 38
        if shot == "tunnel":  # side view, the tag appears
            return (5.6 - 0.8 * k, 30.5 - 0.8 * k, 4.6), (0, 25.6 + 0.8 * k, 2.5), 38
        if shot == "dwsback":
            return (-3.4 + 0.6 * k, 34.5 - 1.0 * k, 4.4), (0, 25.5, 2.4), 38
        if shot == "cages":  # rows of cages in front of the outbound doors
            return (10.5 - 4 * k, OUT_Y - 23 + 2 * k, 6.4), (0, OUT_Y - 4, 1.6), 36
        if shot == "load":  # beside one lane, a cage drives into the truck
            return (1.5, OUT_Y - 12 + 2.5 * k, 4.6), (-0.1, OUT_Y + 3, 1.9), 34
        return (1.9 - 0.4 * k, OUT_Y + 17 - 2 * k, 4.2), (0, OUT_Y - 2, 2.0), 30  # intruck
