"""Original 3D linear belt sorter for "How machines work" Shorts.

A script with `"scene": "sorter"` renders here instead of the normal studio. Each beat picks a camera with `"shot"`:
hero | cell | scan | track | divert | slide | back | nexo | panel. `visual` still picks the 2D overlay (agent/overlays.py).

The machine is our own generic design: no maker's logo, footage or exact product is copied.
How it moves: a straight line of narrow belts travels along +Y at a constant speed (1.5 m/s is the most this type does;
2.4 scene units are 1 metre). Each belt can also run sideways (X). A parcel sits on several belts, more for a longer
parcel. At its chute only the belts under it run, and it slides off while the line keeps moving.
"""
import math
import random

import bpy
from mathutils import Vector

import scene3d as S

PITCH = 1.2                 # distance between parcels: 0.5 m
N = 36                      # parcel places on the line
GROUP = 4                   # narrow belts per parcel place
BP = PITCH / GROUP          # distance between belts
Y0 = -11.0                  # where the line starts (inside the infeed hood)
LEN = PITCH * N
SPEED = 3.6                 # scene units per second: 1.5 m/s
BELT_W = 2.0                # belt width across the line
TOP = 1.6                   # height of the belt surface
CHUTE_Y, CHUTE_GAP, CHUTES = 5.0, 2.7, 9
HERO = 7                    # the highlighted parcel always goes to chute 7
LEAD = 1.0                  # the belt fires this far before the chute centre
EDGE, END, Z_END = 1.1, 3.7, 0.5
# shot: (hero position when the shot starts, simulation speed)
SHOTS = {"hero": (8.4, 0.84), "cell": (-8.0, 0.66), "scan": (-2.6, 0.62), "track": (6.4, 0.7), "divert": (10.4, 0.42),
         "slide": (11.9, 0.36), "back": (3.0, 0.84), "nexo": (-6.0, 0.84), "panel": (-2.0, 0.84)}
NEXO = (-3.1, -5.0)         # Nexo hovers beside the line, before the chutes start


def chute_pos(num):
    """Odd numbers are on the right, even on the left. Returns side (+1/-1) and the chute centre."""
    j = (num - 1) // 2
    return (1 if num % 2 else -1), CHUTE_Y + j * CHUTE_GAP


def surface(x):
    """Height of the belt / chute surface at distance x from the middle of the line."""
    if x <= EDGE:
        return TOP
    return TOP - (TOP - Z_END) * min(1, (x - EDGE) / (END - EDGE))


def sideways(tau):
    """Distance moved sideways, tau seconds after the belt fires."""
    if tau <= 0:
        return 0.0
    return 4.4 * tau * tau if tau < 0.5 else 1.1 + 4.0 * (tau - 0.5)


class SorterWorld(S.World3D):
    shots, nexo = SHOTS, NEXO

    def __init__(self, tl, res=720, samples=16):
        tl["look"] = {**(tl.get("look") or S.pick_look(1)), "env": "studio", "theme": "neon"}  # studio() is the warehouse
        super().__init__(tl, res, samples)
        for m in bpy.data.materials:  # glowing trims are seen but not sampled as lamps: much faster, less noise
            m.cycles.emission_sampling = "NONE"
        c = self.sc.cycles
        c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.adaptive_threshold = 3, 1, 2, 0.08

    def studio(self):
        """Dark warehouse with the sorter running away from the camera."""
        self.sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.012, 0.022, 0.05, 1)
        self.rings, self.movers, self.bits, self.floor_mat = [], [], [], None
        self.steel = S.mat_plastic("steel", (0.32, 0.36, 0.44, 1), rough=0.35, metal=0.7)
        self.dark = S.mat_plastic("dark", (0.02, 0.026, 0.045, 1), rough=0.45, coat=0.2)
        self.belt = S.mat_plastic("belt", (0.018, 0.02, 0.026, 1), rough=0.6, coat=0.0)
        self.stripe = S.mat_plastic("stripe", (0.16, 0.18, 0.22, 1), rough=0.6, coat=0.0)
        self.blue = S.mat_plastic("chute", (0.015, 0.11, 0.42, 1), rough=0.3, coat=0.5)
        self.cy = S.mat_emit("sorter_cyan", (0.0, 0.79, 1.0, 1), 4)
        self.yel = S.mat_emit("sorter_yellow", (1.0, 0.62, 0.0, 1), 4)
        self.wht = S.mat_emit("sorter_white", (1, 1, 1, 1), 3)
        self.hall()
        self.frame()
        self.make_cells()
        self.make_parcels()

    def box(self, name, size, loc, mat, bevel=0.03, parent=None, rot=None):
        """Bevelled box made straight from mesh data: this set has ~900 of them and bpy.ops takes a minute."""
        x, y, z = (v / 2 for v in size)
        me = bpy.data.meshes.new(name)
        me.from_pydata([(i, j, k) for i in (-x, x) for j in (-y, y) for k in (-z, z)], [],
                       [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        me.polygons.foreach_set("use_smooth", [True] * 6)
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        md = o.modifiers.new("bevel", "BEVEL")
        md.width, md.segments, md.limit_method = bevel, 2, "NONE"
        o.location, o.parent = loc, parent
        if rot:
            o.rotation_euler = rot
        return o

    def hall(self):
        bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 20, 0))
        S.obj_active().data.materials.append(S.mat_plastic("floor", (0.03, 0.038, 0.06, 1), rough=0.3, coat=0.3))
        strip = S.mat_emit("strip", (0.75, 0.88, 1, 1), 7)
        for i in range(8):  # ceiling lights and roof beams
            y = -14 + i * 7
            for x in (-6.5, 6.5):
                self.box(f"strip{i}{x}", (0.25, 4.2, 0.1), (x, y, 10), strip)
            self.box(f"beam{i}", (30, 0.3, 0.5), (0, y + 3, 11), self.dark)
        rack = S.mat_plastic("rack", (0.5, 0.16, 0.02, 1), rough=0.4)
        carton = S.mat_plastic("carton", (0.30, 0.17, 0.08, 1), rough=0.75, coat=0.0)
        rng = random.Random(5)
        for side in (-1, 1):  # storage racks along both walls
            for i in range(9):
                y = -10 + i * 5.2
                self.box(f"post{side}{i}", (0.18, 0.18, 7.5), (side * 9.5, y, 3.75), rack)
                for lv in range(3):
                    z = 1.4 + lv * 2.3
                    self.box(f"shelf{side}{i}{lv}", (1.6, 5.2, 0.12), (side * 10.2, y + 2.6, z), self.dark)
                    for k in range(3):
                        if rng.random() < 0.8:
                            h = rng.uniform(0.7, 1.5)
                            self.box(f"ct{side}{i}{lv}{k}", (1.1, 1.3, h),
                                     (side * 10.1, y + 0.9 + k * 1.6, z + 0.06 + h / 2), carton)
        for loc, col, e, size in (((-5, -20, 9), (1, .96, .92), 2300, 5), ((5, -4, 9), (.85, .93, 1), 2100, 6),
                                  ((-5, 8, 9), (1, .97, .93), 2300, 6), ((5, 20, 9), (.8, .9, 1), 2100, 6)):
            bpy.ops.object.light_add(type="AREA", location=loc)
            o = S.obj_active()
            o.data.energy, o.data.size, o.data.color = e, size, col
            o.rotation_euler = (Vector((0, loc[1] + 4, 1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    def frame(self):
        """Rails, infeed hood, scan tunnel, chutes and roll cages."""
        mid = Y0 + LEN / 2
        for side in (-1, 1):
            self.box(f"rail{side}", (0.1, LEN, 0.34), (side * 1.06, mid, TOP - 0.24), self.steel)
            self.box(f"edge{side}", (0.05, LEN, 0.05), (side * 1.08, mid, TOP - 0.05), self.cy, 0.01)
            for i in range(12):
                self.box(f"leg{side}{i}", (0.14, 0.14, TOP - 0.4), (side * 0.9, Y0 + 1 + i * 3.8, (TOP - 0.4) / 2),
                         self.steel)
        self.box("hood", (2.9, 2.2, 1.7), (0, Y0 + 0.2, TOP + 0.35), self.dark, 0.12)
        self.box("hoodline", (2.96, 0.08, 0.1), (0, Y0 - 0.92, TOP + 0.9), self.cy, 0.02)
        self.box("tail", (2.9, 2.2, 1.7), (0, Y0 + LEN - 0.4, TOP + 0.35), self.dark, 0.12)
        # scan tunnel at y = 0
        for side in (-1, 1):
            self.box(f"tun{side}", (0.3, 1.3, 3.5), (side * 1.55, 0, 1.75), self.dark, 0.08)
            self.box(f"tunl{side}", (0.06, 0.06, 1.5), (side * 1.38, -0.67, 2.5), self.cy, 0.02)
        self.box("tuntop", (3.4, 1.3, 0.45), (0, 0, 3.7), self.dark, 0.1)
        S.text3d("scan", "SCAN", 0.36, self.wht, extrude=0.01, loc=(0, -0.68, 3.68), font=self.font)
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 2.5), rotation=(math.radians(90), 0, 0))
        self.laser = S.obj_active()
        self.laser.scale = (2.7, 1.9, 1)
        m = bpy.data.materials.new("laser")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out, mix = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeMixShader")
        em, tr = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeBsdfTransparent")
        em.inputs["Color"].default_value = (1, 0.03, 0.03, 1)
        em.inputs["Strength"].default_value = 5
        mix.name = "mix"
        mix.inputs[0].default_value = 0.12
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
        self.laser.data.materials.append(m)
        run = math.hypot(END - EDGE, TOP - Z_END)
        ang = math.atan2(TOP - Z_END, END - EDGE)
        cx, cz = (EDGE + END) / 2, (TOP + Z_END) / 2
        cage = S.mat_plastic("cage", (0.45, 0.5, 0.58, 1), rough=0.3, metal=0.8)
        for num in range(1, CHUTES * 2 + 1):
            side, y = chute_pos(num)
            hero = num == HERO
            self.box(f"ch{num}", (run, 2.2, 0.06), (side * cx, y, cz - 0.09), self.blue, 0.02, rot=(0, side * ang, 0))
            for dy in (-1.12, 1.12):
                self.box(f"wall{num}{dy}", (run, 0.06, 0.42), (side * cx, y + dy, cz + 0.08),
                         self.yel if hero else self.blue, 0.02, rot=(0, side * ang, 0))
            for dx, dy, sx, sy in ((0, -1.05, 1.5, 0.06), (0, 1.05, 1.5, 0.06), (0.75, 0, 0.06, 2.1)):
                self.box(f"cage{num}{dx}{dy}", (sx, sy, 1.0), (side * (END + 0.75 + dx), y + dy, 0.5), cage, 0.02)
            self.box(f"sign{num}", (1.0, 0.1, 0.72), (side * 5.0, y + 1.0, 2.3), self.dark, 0.05)
            self.box(f"signpost{num}", (0.08, 0.08, 2.0), (side * 5.0, y + 1.05, 1.0), self.steel)
            S.text3d(f"num{num}", str(num), 0.6, self.yel if hero else self.wht, extrude=0.01,
                     loc=(side * 5.0, y + 0.93, 2.28), font=self.font)

    def make_cells(self):
        """Groups of narrow belts. Each belt: steel slat, belt, two light marks that show it running sideways."""
        self.cells = []
        for k in range(N):
            root = S.empty(f"cell{k}")
            belts = []
            for g in range(GROUP):
                y = (g - (GROUP - 1) / 2) * BP
                if k == 0 and g == 0:
                    proto = [self.box("slat", (BELT_W, BP - 0.02, 0.14), (0, y, TOP - 0.2), self.steel, 0.02, parent=root),
                             self.box("belt", (BELT_W - 0.06, BP - 0.07, 0.13), (0, y, TOP - 0.065), self.belt, 0.05,
                                      parent=root)]
                    marks = [self.box(f"mk{i}", (0.07, BP - 0.13, 0.012), (0, y, TOP + 0.002), self.stripe, 0.004,
                                      parent=root) for i in range(2)]
                    self.proto = proto + marks
                else:
                    objs = [self.copy(o, root) for o in self.proto]
                    for o in objs:
                        o.location.y = y
                    marks = objs[2:]
                belts.append((y, marks))
            self.cells.append((root, belts))
        # belts under the highlighted parcel light up while they are its team
        self.team = [self.box(f"team{g}", (BELT_W - 0.1, BP - 0.09, 0.012), (0, y, TOP + 0.002), self.cy, 0.004,
                              parent=self.cells[0][0]) for g, (y, _) in enumerate(self.cells[0][1])]

    @staticmethod
    def copy(o, parent):
        c = o.copy()
        bpy.context.collection.objects.link(c)
        c.parent = parent
        return c

    def make_parcels(self):
        kraft = S.mat_plastic("kraft", (0.42, 0.22, 0.09, 1), rough=0.7, coat=0.0)
        white = S.mat_plastic("pwhite", (0.8, 0.82, 0.85, 1), rough=0.5, coat=0.1)
        pink = S.mat_plastic("poly1", (0.75, 0.06, 0.2, 1), rough=0.3, coat=0.4)
        teal = S.mat_plastic("poly2", (0.02, 0.42, 0.38, 1), rough=0.3, coat=0.4)
        gold = S.mat_plastic("heroP", (1.0, 0.52, 0.01, 1), rough=0.35, coat=0.5)
        ink = S.mat_plastic("ink", (0.01, 0.01, 0.012, 1), rough=0.6, coat=0)
        tape = S.mat_plastic("tape", (0.62, 0.42, 0.2, 1), rough=0.3)
        kinds = [((0.95, 0.8, 0.6), kraft), ((0.7, 0.65, 0.42), white), ((1.0, 0.78, 0.2), pink),
                 ((0.8, 0.8, 0.75), kraft), ((0.95, 0.75, 0.18), teal), ((0.6, 0.55, 0.3), kraft)]
        rng = random.Random(self.look["seed"])
        self.parcels = []
        for k in range(N):
            if k and rng.random() < 0.18:
                self.parcels.append(None)
                continue
            (sx, sy, sz), mat = ((0.95, 0.82, 0.62), gold) if k == 0 else rng.choice(kinds)
            root = S.empty(f"parcel{k}")
            soft = sz < 0.25
            self.box(f"pb{k}", (sx, sy, sz), (0, 0, sz / 2), mat, 0.09 if soft else 0.025, parent=root)
            if not soft:
                self.box(f"tp{k}", (sx + 0.006, 0.09, sz + 0.006), (0, 0, sz / 2), tape, 0.004, parent=root)
            self.box(f"lb{k}", (0.36, 0.28, 0.01), (0.14, -0.14, sz + 0.004), white, 0.002, parent=root)
            for i in range(5):  # barcode
                self.box(f"bc{k}{i}", (0.016 + 0.012 * (i % 2), 0.15, 0.008), (0.03 + i * 0.052, -0.14, sz + 0.011), ink,
                         0.001, parent=root)
            self.parcels.append((root, rng.uniform(-0.12, 0.12) if k else 0.0, sy / 2))
        # floating tag over the tracked parcel
        self.tag = S.empty("tag")
        self.box("tagp", (1.75, 0.08, 0.56), (0, 0, 0), self.dark, 0.08, parent=self.tag)
        self.box("tagr", (1.83, 0.05, 0.64), (0, 0.03, 0), self.yel, 0.09, parent=self.tag)
        S.text3d("tagt", f"CHUTE {HERO}", 0.34, self.wht, extrude=0.008, parent=self.tag, loc=(0, -0.06, -0.01),
                 font=self.font)
        self.box("tagl", (0.03, 0.03, 0.6), (0, 0.03, -0.6), self.yel, 0.005, parent=self.tag)

    def cards(self):
        self.card_objs = []  # text comes from the 2D overlays

    # ------------------------------------------------------------ animation
    def dest(self, k, lap):
        """Which chute this parcel goes to. The hero always goes to chute 7."""
        return HERO if k == 0 else random.Random(k * 977 + lap * 31).randint(1, CHUTES * 2)

    def run(self, ts, shot=None):
        """Put every cell and parcel where it is at simulation time ts. Returns the hero parcel's position."""
        hero = Vector((0, 0, TOP))
        flash = 0.0
        for k, (root, belts) in enumerate(self.cells):
            d = k * PITCH + SPEED * ts - Y0  # the hero (cell 0) is at y = 0 when ts = 0
            lap, y = math.floor(d / LEN), Y0 + d % LEN
            root.location = (0, y, 0)
            off, half = 0.0, 0.0
            if self.parcels[k]:
                p, turn, half = self.parcels[k]
                side, cy = chute_pos(self.dest(k, lap))
                tau = (y - (cy - LEAD)) / SPEED
                x = sideways(tau)
                off = side * sideways(min(tau, 0.6))
                if tau <= 0:
                    p.location, p.rotation_euler = (0, y, TOP + 0.01), (0, 0, turn)
                else:  # keeps some forward speed, then the chute walls stop it
                    py = cy - LEAD + min(LEAD, SPEED * 0.38 * (1 - math.exp(-tau / 0.38)))
                    z = surface(x)
                    if x > END:
                        z = max(0.05, Z_END - 6 * ((x - END) / 4.0) ** 2)
                        x = min(x, END + 0.72)
                    tilt = math.atan2(TOP - Z_END, END - EDGE) * S.ease((x - 0.8) / 0.6)
                    p.location, p.rotation_euler = (side * x, py, z + 0.01), (0, side * tilt, turn)
                gone = tau > 2.2
                for o in p.children:
                    o.hide_render = gone
                if k == 0:
                    hero = p.location.copy()
                if abs(y) < 0.45 and tau <= 0:
                    flash = max(flash, 1 - abs(y) / 0.45)
            w = BELT_W - 0.16
            for g, (gy, marks) in enumerate(belts):
                run = off if abs(gy) < half + 0.1 else 0.0  # only the belts under the parcel run
                for i, m in enumerate(marks):
                    m.location.x = ((0.35 * w + i * w / 2 + run) % w) - w / 2
        self.laser.data.materials[0].node_tree.nodes["mix"].inputs[0].default_value = 0.06 + 0.4 * flash
        return hero

    def pose(self, t):
        super().pose(t)
        seg = self.tl["segs"][0]
        for s in self.tl["segs"]:
            if t >= s["t0"] - 0.2:
                seg = s
        first = seg is self.tl["segs"][0]
        t0 = 0.0 if first else seg["t0"] - 0.2
        lt = t - t0
        b = seg.get("point") or {}
        shot = b.get("shot") or "panel"
        start, rate = self.shots[shot]
        h = self.run(self.sim_time(start, rate, lt), shot)
        k = S.ease(lt / 3.0)
        # Nexo floats in front of the machine and is only in his own shots
        nexo = shot in ("nexo", "panel")
        nx, ny = self.nexo
        self.rig.location = (nx, ny, self.rig.location.z if not first else 0.65)
        self.glow.location = (nx, ny, 0.01)
        for o in [self.glow] + list(self.rig.children_recursive):
            o.hide_render = not nexo
        cam, tgt = self.view(shot, k, h, t)
        self.cam.data.lens = 35
        self.cam.location, self.tgt.location = cam, tgt

    def sim_time(self, start, rate, lt):
        return (start + SPEED * rate * lt) / SPEED

    def view(self, shot, k, h, t):
        """Camera position and target. k eases from 0 to 1 over the shot, h is the highlighted parcel."""
        on_belt = h.y
        tagged = shot in ("track", "divert") and h.x < 1.0
        for o in self.tag.children_recursive:
            o.hide_render = not tagged
        for o in self.team:
            o.hide_render = shot not in ("track", "divert", "slide")
        self.tag.location = (h.x, h.y, h.z + 1.75)
        if shot == "hero":  # high over the line, racing forward
            cam, tgt = (2.6 - 1.4 * k, 0.5 + 3.5 * k, 7.2 - 1.6 * k), (0.4, 11.5 + 2 * k, 1.0)
        elif shot == "cell":  # rides along beside one parcel
            cam, tgt = (3.6 - 0.8 * k, on_belt - 3.8, 4.4 - 0.5 * k), (0, on_belt + 0.3, TOP + 0.5)
        elif shot == "scan":  # in front of the tunnel, the parcel comes past the lens
            cam, tgt = (2.1 - 0.6 * k, -7.2 + 0.9 * k, 4.1), (0, 0.2, 2.35)
        elif shot == "track":  # follows the tagged parcel
            cam, tgt = (-2.6 + 1.0 * k, on_belt - 5.6, 4.9), (0.2, on_belt + 1.2, TOP + 0.75)
        elif shot == "divert":  # looks down on chute 7
            cy = chute_pos(HERO)[1]
            cam, tgt = (-2.0, cy - 5.4 + 0.5 * k, 6.6 - 0.5 * k), (1.2, cy - 0.3, 1.35)
        elif shot == "slide":  # low, at the end of the chute, slow motion
            cy = chute_pos(HERO)[1]
            cam, tgt = (6.3 - 0.5 * k, cy - 3.9, 3.5), (1.5, cy + 0.1, 1.45)
        elif shot == "back":  # from the far end, looking back up the line
            cam, tgt = (-2.8 + 0.8 * k, 25.0 - 2.5 * k, 5.4), (0.3, 12.0, 1.2)
        elif shot == "nexo":
            cam, tgt = (-4.7 + 0.4 * k, -14.2 + 0.9 * k, 3.3), (NEXO[0] + 0.55, NEXO[1], 2.75)
        else:  # panel: Nexo in the lower half, room for a 2D panel above
            cam, tgt = (-4.5 + math.sin(t * 0.4) * 0.3, -18.0, 4.6), (NEXO[0] + 0.7, NEXO[1], 4.1)
        return cam, tgt
