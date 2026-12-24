"""Animated 3D "automation line" for AI Shorts and long videos, with `"scene": "flow"`.

Sandeep (2026-12-24): the machine videos get more views, so AI videos should be visual and moving too, not Nexo
standing and talking. Here an automation is shown as a running production line: items (emails, leads, invoices...)
come out of the first app, ride a belt into a glowing AI machine, come out sorted and ride branch belts into the
apps where they end up, with live counters. Nexo is only the guide, seen in his own short shots.

Script fields (all optional):
  "flow": {"input": "GMAIL", "ai": "AI", "outputs": ["URGENT", "REPLY", "ARCHIVE"], "item": "EMAIL"}
Each beat picks a camera with "shot": overview | input | follow | ai | split | output | nexo | panel.
Without "shot", beats take turns through the machine shots; demo / compare / overlay beats use "panel" (the line
low in the frame, room for the 2D panel above) and the last beat uses "nexo".

Our own generic design: no app logos, only plain words on the signs.
"""
import math
import random

import bpy
from mathutils import Vector

import scene3d as S

SPEED = 2.6                  # belt speed, scene units per second
GAP = 1.55                   # distance between items
IN_Y, AI_Y, JUNC_Y, OUT_Y = 0.0, 8.0, 12.2, 18.0
BRANCH_X = 3.4
SHOT_CYCLE = ["overview", "input", "follow", "ai", "split", "output", "follow", "ai"]
NEXO = (-3.4, 5.2)
OUT_COLS = [(0.0, 0.79, 1.0, 1), (1.0, 0.62, 0.0, 1), (0.95, 0.12, 0.25, 1), (0.25, 0.95, 0.45, 1)]


def box(name, size, loc, mat, bevel=0.04, parent=None, rot=None):
    x, y, z = (v / 2 for v in size)
    me = bpy.data.meshes.new(name)
    me.from_pydata([(i, j, k) for i in (-x, x) for j in (-y, y) for k in (-z, z)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    me.polygons.foreach_set("use_smooth", [True] * 6)
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if bevel:
        md = o.modifiers.new("bevel", "BEVEL")
        md.width, md.segments, md.limit_method = bevel, 2, "NONE"
    o.location, o.parent = loc, parent
    if rot:
        o.rotation_euler = rot
    return o


class FlowWorld(S.World3D):
    def __init__(self, tl, res=720, samples=16):
        tl["look"] = {**(tl.get("look") or S.pick_look(1)), "env": "studio"}
        f = tl.get("flow") or {}
        self.f = {"input": (f.get("input") or "INBOX").upper()[:10], "ai": (f.get("ai") or "AI").upper()[:8],
                  "outputs": [o.upper()[:9] for o in (f.get("outputs") or ["URGENT", "REPLY", "ARCHIVE"])][:4],
                  "item": (f.get("item") or "EMAIL").upper()[:8]}
        super().__init__(tl, res, samples)
        for m in bpy.data.materials:  # glowing trims are seen but not sampled as lamps: faster, less noise
            m.cycles.emission_sampling = "NONE"
        c = self.sc.cycles
        c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.adaptive_threshold = 3, 1, 2, 0.08

    # ------------------------------------------------------------ build
    def studio(self):
        self.sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (*S.STUDIO_LIN, 1)
        self.rings, self.movers, self.bits, self.floor_mat = [], [], [], None
        self.dark = S.mat_plastic("machine", (0.035, 0.045, 0.075, 1), rough=0.6, coat=0.0)
        self.steel = S.mat_plastic("steel", (0.3, 0.34, 0.42, 1), rough=0.45, coat=0.0, metal=0.6)
        self.beltm = S.mat_plastic("belt", (0.015, 0.017, 0.024, 1), rough=0.7, coat=0.0)
        self.cy = S.mat_emit("flow_cyan", (0.0, 0.79, 1.0, 1), 4)
        self.yel = S.mat_emit("flow_yellow", (1.0, 0.62, 0.0, 1), 4)
        self.wht = S.mat_emit("flow_white", (1, 1, 1, 1), 2.6)
        self.board = S.mat_flat("card", S.NAVY_LIN)  # same unlit board as the studio cards (QA gate checks it)
        bpy.ops.mesh.primitive_plane_add(size=140, location=(0, 10, 0))
        S.obj_active().data.materials.append(S.mat_plastic("floor", (*S.STUDIO_LIN, 1), rough=0.75, coat=0.0))
        grid = S.mat_emit("floor_line", (0.05, 0.25, 0.45, 1), 1.2)
        for i in range(-6, 7):
            box(f"gx{i}", (0.03, 60, 0.005), (i * 3.0, 10, 0.003), grid, bevel=0)
        for j in range(-4, 16):
            box(f"gy{j}", (40, 0.03, 0.005), (0, j * 3.0, 0.003), grid, bevel=0)
        self.paths = self.make_paths()
        self.make_belts()
        self.make_stations()
        self.make_items()
        # light: soft key, cyan and blue rims
        for loc, col, e, size in (((-8, -4, 10), (1, .97, .94), 1500, 9), ((7, 10, 8), (0.0, 0.79, 1.0), 700, 5),
                                  ((-7, 18, 7), (0.2, 0.4, 1.0), 600, 5)):
            bpy.ops.object.light_add(type="AREA", location=loc)
            o = S.obj_active()
            o.data.energy, o.data.size, o.data.color = e, size, col
            o.rotation_euler = (Vector((0, 9, 0.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    def make_paths(self):
        """One polyline per output: out of the input app, through the AI machine, then the branch belt."""
        n = len(self.f["outputs"])
        xs = [0.0] if n == 1 else [-BRANCH_X + 2 * BRANCH_X * i / (n - 1) for i in range(n)]
        out = []
        for x in xs:
            pts = [Vector((0, IN_Y, 0)), Vector((0, JUNC_Y, 0)), Vector((x, JUNC_Y + 3.0, 0)), Vector((x, OUT_Y, 0))]
            segs, total = [], 0.0
            for a, b in zip(pts, pts[1:]):
                L = (b - a).length
                segs.append((a, b, total, L))
                total += L
            out.append({"x": x, "segs": segs, "len": total})
        return out

    def at(self, path, s):
        for a, b, s0, L in path["segs"]:
            if s <= s0 + L:
                return a.lerp(b, (s - s0) / L), (b - a).normalized()
        a, b, s0, L = path["segs"][-1]
        return b.copy(), (b - a).normalized()

    def make_belts(self):
        self.marks = []
        top = 1.0
        done = set()
        for p in self.paths:
            for a, b, s0, L in p["segs"]:
                key = (round(a.x, 2), round(a.y, 2), round(b.x, 2), round(b.y, 2))
                if key in done:
                    continue
                done.add(key)
                mid, d = (a + b) / 2, (b - a).normalized()
                ang = math.atan2(-d.x, d.y)
                box(f"belt{len(done)}", (1.1, L + 0.6, 0.16), (mid.x, mid.y, top - 0.08), self.beltm, rot=(0, 0, ang))
                for side in (-1, 1):  # side rails with a cyan glow strip
                    off = Vector((d.y, -d.x, 0)) * 0.62 * side
                    box(f"rail{len(done)}{side}", (0.1, L + 0.6, 0.22), (mid.x + off.x, mid.y + off.y, top),
                        self.steel, rot=(0, 0, ang))
                    box(f"glow{len(done)}{side}", (0.03, L + 0.6, 0.03), (mid.x + off.x, mid.y + off.y, top + 0.12),
                        self.cy, bevel=0, rot=(0, 0, ang))
                for k in range(int(L / 0.7)):  # moving stripes show the belt running
                    o = box(f"mark{len(done)}_{k}", (0.9, 0.06, 0.01), (0, 0, top + 0.005), S.mat_plastic(
                        "stripe", (0.12, 0.14, 0.18, 1), rough=0.6, coat=0.0), bevel=0, rot=(0, 0, ang))
                    self.marks.append((o, a, b, L, k * 0.7))
                for leg in range(int(L / 2.5) + 1):  # legs
                    q = a.lerp(b, min(1, leg * 2.5 / L))
                    box(f"leg{len(done)}{leg}", (0.12, 0.12, top - 0.16), (q.x, q.y, (top - 0.16) / 2), self.steel)

    def sign(self, name, text, loc, color_mat, width=2.6):
        root = S.empty("sign_" + name, loc)
        box(name + "_board", (width, 0.08, 0.62), (0, 0, 0), self.board, parent=root)
        box(name + "_rim", (width + 0.08, 0.05, 0.7), (0, 0.04, 0), color_mat, bevel=0.02, parent=root)
        S.text3d(name + "_t", text, 0.42 if len(text) <= 7 else 0.34, self.wht, extrude=0.02, parent=root,
                 loc=(0, -0.06, -0.02), font=self.font)
        return root

    def station(self, name, loc, size, label, color, mouth=-1):
        """A machine block. mouth=-1: items go in on the front (-Y) side; +1: they come out at the back."""
        box(name, size, loc, self.dark)
        hole = S.mat_emit(name + "_in", (0.0, 0.0, 0.0, 1), 0)
        box(name + "_mouth", (1.2, 0.05, 0.55), (loc[0], loc[1] + mouth * (size[1] / 2 + 0.01), 1.1), hole, bevel=0)
        box(name + "_strip", (size[0] + 0.02, size[1] + 0.02, 0.06), (loc[0], loc[1], loc[2] + size[2] / 2 - 0.25),
            color)
        # the sign sits on the front face, above the opening, so the top stays free (AI core) and nothing blocks it
        return self.sign(name, label, (loc[0], loc[1] - size[1] / 2 - 0.06, 1.95), color, width=min(2.6, size[0] - 0.1))

    def make_stations(self):
        self.station("in", (0, IN_Y - 0.6, 1.1), (2.4, 2.2, 2.2), self.f["input"], self.cy, mouth=1)
        self.station("ai", (0, AI_Y, 1.3), (2.8, 2.8, 2.6), self.f["ai"] + " MACHINE" if len(self.f["ai"]) <= 3
                     else self.f["ai"], self.yel)
        core_m = S.mat_emit("core", (0.0, 0.79, 1.0, 1), 8)
        self.core = S.sphere("core", 0.55, core_m, loc=(0, AI_Y, 3.55), segs=32)
        self.core_rings = []
        for i in range(2):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.95 + i * 0.3, minor_radius=0.035, location=(0, AI_Y, 3.55))
            o = S.obj_active()
            o.data.materials.append(self.yel if i else self.cy)
            self.core_rings.append(o)
        self.counters = []
        for i, p in enumerate(self.paths):
            col = S.mat_emit(f"out{i}", OUT_COLS[i % 4], 4)
            self.station(f"out{i}", (p["x"], OUT_Y + 1.0, 1.0), (2.2, 2.0, 2.0), self.f["outputs"][i], col)
            cnt = S.text3d(f"count{i}", "0", 0.5, col, extrude=0.03, loc=(p["x"], OUT_Y + 0.3, 2.45), font=self.font)
            self.counters.append(cnt)

    def make_items(self):
        """Raw items (white cards with a cyan line) before the AI machine, coloured tags after it."""
        self.items = []
        raw_m = S.mat_plastic("item", (0.85, 0.88, 0.94, 1), rough=0.65, coat=0.0)
        rng = random.Random(self.look.get("seed", 1))
        n = int(max(p["len"] for p in self.paths) / GAP) + 3
        for k in range(n):
            root = S.empty(f"item{k}")
            raw = box(f"raw{k}", (0.62, 0.42, 0.07), (0, 0, 0.04), raw_m, bevel=0.015, parent=root)
            box(f"rawline{k}", (0.44, 0.04, 0.01), (0, -0.06, 0.08), self.cy, bevel=0, parent=root)
            branch = rng.randrange(len(self.paths))
            done = box(f"tag{k}", (0.58, 0.58, 0.32), (0, 0, 0.16), S.mat_emit(f"tagm{k}", OUT_COLS[branch % 4], 2.2),
                       bevel=0.05, parent=root)
            self.items.append((root, raw, done, branch, rng.uniform(-0.3, 0.3)))
        self.loop = n * GAP

    def robot(self):
        super().robot()
        self.rig.location = (NEXO[0], NEXO[1], 0.65)

    def cards(self):
        self.card_objs = []  # words come from the 2D overlays

    # ------------------------------------------------------------ animation
    def run(self, ts):
        """Move every item along its path at simulation time ts. Returns the positions of the items."""
        pos = []
        top = 1.0
        for k, (root, raw, done, branch, turn) in enumerate(self.items):
            s = (SPEED * ts + k * GAP) % self.loop - 1.0
            p = self.paths[branch]
            hidden = s < 0.9 or s > p["len"] - 1.0 or (AI_Y - 1.5 < s < AI_Y + 1.5)
            v, d = self.at(p, max(0.0, s))
            root.location = (v.x, v.y, top + 0.01)
            root.rotation_euler = (0, 0, math.atan2(-d.x, d.y) + turn)
            after = s > AI_Y
            for o in root.children:
                o.hide_render = hidden or (o is done) != after
            pos.append((k, s, Vector(root.location)))
        for o, a, b, L, off in self.marks:
            q = a.lerp(b, ((off + SPEED * ts) % L) / L)
            o.location.x, o.location.y = q.x, q.y
        for i, c in enumerate(self.counters):
            c.data.body = str(int(ts * SPEED / GAP / len(self.counters)) + 7 + i * 3)
        return pos

    def pose(self, t):
        super().pose(t)
        segs = self.tl["segs"]
        seg, idx = segs[0], 0
        for i, s in enumerate(segs):
            if t >= s["t0"] - 0.2:
                seg, idx = s, i
        t0 = 0.0 if idx == 0 else seg["t0"] - 0.2
        lt = t - t0
        b = seg.get("point") or {}
        shot = b.get("shot")
        if not shot:
            if b.get("visual") == "nexo":  # long videos: Nexo's own cutaway
                shot = "nexo"
            elif b.get("visual") == "machine":
                shot = SHOT_CYCLE[idx % len(SHOT_CYCLE)]
            elif seg["kind"] == "cta":
                shot = "nexo"
            elif b.get("visual") in ("demo", "compare", "overlay"):
                shot = "panel"
            elif seg["kind"] == "hook":
                shot = "overview"
            else:
                shot = SHOT_CYCLE[idx % len(SHOT_CYCLE)]
        pos = self.run(t)
        self.core.scale = [1 + 0.12 * math.sin(t * 6)] * 3
        for i, r in enumerate(self.core_rings):
            r.rotation_euler = (t * (1.3 + i * 0.6), t * (0.7 - i * 0.4), 0)
        nexo = shot in ("nexo", "overview", "panel")
        bob = math.sin(t * 2.2) * 0.08
        self.rig.location = (NEXO[0], NEXO[1], 0.95 + bob)
        self.glow.location = (NEXO[0], NEXO[1], 0.01)
        for o in [self.glow] + list(self.rig.children_recursive):
            o.hide_render = not nexo
        k = S.ease(lt / 3.0)
        # follow: the item that was just leaving the first app when the shot started
        hero = min(pos, key=lambda x: abs(((SPEED * t0 + x[0] * GAP) % self.loop - 1.0) - 1.6))
        h = hero[2]
        if shot == "overview":
            cam, tgt = (-8.5 + 2.0 * k, -5.5 + 1.5 * k, 10.5 - 1.0 * k), (0, 9.5, 0.8)
        elif shot == "input":
            cam, tgt = (-2.8 + 0.6 * k, 5.2 - 0.6 * k, 2.9), (0, 0.4, 1.2)  # behind the line: items come out at you
        elif shot == "follow":
            cam, tgt = (h.x - 2.6, h.y - 4.2, 3.2), (h.x, h.y + 1.2, 1.1)
        elif shot == "ai":
            cam, tgt = (-4.0 + 1.0 * k, AI_Y - 4.8 + 0.8 * k, 3.4 + 0.4 * k), (0, AI_Y, 2.4)
        elif shot == "split":
            cam, tgt = (0.6, JUNC_Y - 3.5 + 1.0 * k, 11.0 - 1.0 * k), (0, JUNC_Y + 3.0, 0.6)
        elif shot == "output":
            cam, tgt = (2.6 - 1.0 * k, OUT_Y - 5.0 + 0.6 * k, 2.8), (0, OUT_Y + 0.6, 1.2)
        elif shot == "nexo" and self.wide:  # 16:9: Nexo on the left, the 2D text panel goes on the right
            cam, tgt = (NEXO[0] + 0.6, NEXO[1] - 7.5 + 0.5 * k, 2.6), (NEXO[0] + 2.4, NEXO[1], 2.0)
        elif shot == "nexo":
            cam, tgt = (NEXO[0] - 0.4, NEXO[1] - 6.0 + 0.6 * k, 2.4), (NEXO[0] + 0.3, NEXO[1], 1.85)
        else:  # panel: the line low in the frame, room for a 2D panel above
            cam, tgt = (-7.5 + math.sin(t * 0.4) * 0.4, -7.5, 12.5), (0, 8.5, 4.2)
        self.cam.data.lens = 35 if not self.wide else 30
        # same 1.0x / 1.12x zoom cut on every beat change as the studio videos
        if not self.wide and idx:
            prev, now = (1.12 if (idx - 1) % 2 else 1.0), (1.12 if idx % 2 else 1.0)
            self.cam.data.lens *= prev + (now - prev) * S.ease(lt / 0.12)
        self.cam.location, self.tgt.location = cam, tgt
