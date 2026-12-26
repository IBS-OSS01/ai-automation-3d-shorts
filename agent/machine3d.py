"""Shared parts for the newer machine scenes (palletiser, storage crane, truck unloader, cube storage).

A scene subclasses MachineWorld, sets `shots` = {name: (simulation time at the start, speed)}, builds its set in
`frame()`, moves it in `run(ts, shot)` and gives cameras in `view(shot, k, ts, t)` as (camera, target[, lens]).
A beat can override the time with "at" and "rate". Everything is a pure function of the simulation time, so frames can
be rendered in any order. Scale: 2.4 units = 1 metre. Generic designs: no maker's logo or exact product is copied.
"""
import math

import bpy
from mathutils import Vector

import hub3d as H
import scene3d as S

M = 2.4                                      # one metre


def kf(t, keys):
    """Smooth value between (time, value) keys. Values are numbers or Vectors."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if t <= b:
            return va + (vb - va) * S.ease((t - a) / max(1e-6, b - a))
    return keys[-1][1]


class MachineWorld(H.HubWorld):
    shots, nexo, roof, back = {}, (-4.4, -5.0), 11.0, 60.0
    lamp_power, side = 2300, 22.0            # side: distance of the side walls

    def studio(self):
        self.sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (*S.STUDIO_LIN, 1)
        self.rings, self.movers, self.bits, self.floor_mat = [], [], [], None
        P = S.mat_plastic
        self.stock = bpy.data.collections.new("stock")
        bpy.context.scene.collection.children.link(self.stock)
        self.steel = P("steel", (0.32, 0.36, 0.44, 1), 0.45, 0.0, 0.5)
        self.dark = P("dark", (0.02, 0.026, 0.045, 1), 0.65, 0.0)
        self.belt = P("belt", (0.018, 0.02, 0.026, 1), 0.6, 0.0)
        self.blue = P("blue", (0.015, 0.11, 0.42, 1), 0.5, 0.0)
        self.shell = P("mshell", (0.66, 0.7, 0.76, 1), 0.5, 0.0)
        self.joint = P("mjoint", (0.012, 0.09, 0.3, 1), 0.5, 0.0)
        self.wood = P("wood", (0.42, 0.25, 0.11, 1), 0.85, 0.0)
        self.orange = P("rackor", (0.62, 0.17, 0.01, 1), 0.55, 0.0)
        self.post = P("rackbl", (0.02, 0.10, 0.36, 1), 0.55, 0.0)
        self.gold = P("goldp", (1.0, 0.52, 0.01, 1), 0.5, 0.0)
        self.rubber = P("rubber", (0.95, 0.5, 0.03, 1), 0.6, 0.0)
        self.cy = S.mat_emit("m_cyan", (0.0, 0.79, 1.0, 1), 4)
        self.yel = S.mat_emit("m_yellow", (1.0, 0.62, 0.0, 1), 4)
        self.wht = S.mat_emit("m_white", (1, 1, 1, 1), 3)
        self.red = S.mat_emit("m_alarm", (1.0, 0.05, 0.03, 1), 6)
        self.green = S.mat_emit("m_green", (0.05, 1.0, 0.25, 1), 4)
        self.hall()
        self.lamps = []                          # two soft lights that stay with the camera target
        for off, col, e in (((-5, -6, 8), (1, .96, .92), 1.0), ((6, -3, 6), (.82, .92, 1), 0.7)):
            bpy.ops.object.light_add(type="AREA", location=off)
            o = S.obj_active()
            o.data.energy, o.data.size, o.data.color = self.lamp_power * e, 6, col
            o.visible_glossy = False
            self.lamps.append(o)
        self.frame()

    def hall(self):
        """Dark hall with light strips under the roof."""
        bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 20, 0))
        S.obj_active().data.materials.append(S.mat_plastic("floor", (0.03, 0.038, 0.06, 1), 0.6, 0.0))
        strip, r = S.mat_emit("strip", (0.75, 0.88, 1, 1), 7), self.roof
        for i in range(int((self.back + 14) / 7)):
            y = -14 + i * 7
            for x in (-13, -6.5, 6.5, 13):
                self.box("strip", (0.25, 4.2, 0.1), (x, y, r), strip)
            self.box("beam", (44, 0.3, 0.5), (0, y + 3, r + 1), self.dark)
        for x in (-self.side, self.side):
            self.box("side", (0.4, self.back + 20, r + 2), (x, self.back / 2 - 10, r / 2 + 1), self.dark)
        self.box("end", (2 * self.side, 0.4, r + 2), (0, self.back, r / 2 + 1), self.dark)

    # ------------------------------------------------------------ parts
    def merged(self, name, parts, parent=None, loc=(0, 0, 0)):
        """Many plain boxes (size, location, material) as one mesh: thousands of parts stay fast."""
        mats, verts, faces, idx = [], [], [], []
        for size, at, mat in parts:
            if mat not in mats:
                mats.append(mat)
            n = len(verts)
            verts += [(at[0] + i * size[0] / 2, at[1] + j * size[1] / 2, at[2] + k * size[2] / 2)
                      for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
            faces += [tuple(n + v for v in f) for f in
                      ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
            idx += [mats.index(mat)] * 6
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        for m in mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", idx)
        return self.link(name, me, parent, loc)

    @staticmethod
    def link(name, me, parent=None, loc=(0, 0, 0)):
        o = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(o)
        o.parent, o.location = parent, loc
        return o

    def rod(self, r, h, loc, mat, parent=None, axis="z", seg=32):
        """Cylinder centred at loc, along the x, y or z axis."""
        rot = {"x": (0, math.pi / 2, 0), "y": (math.pi / 2, 0, 0), "z": (0, 0, 0)}[axis]
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=seg)
        o = S.obj_active()
        bpy.ops.object.shade_smooth()
        o.modifiers.new("e", "EDGE_SPLIT").split_angle = math.radians(40)
        o.data.materials.append(mat)
        o.parent = parent
        return o

    def glass(self, name, col, alpha):
        """See-through film, light beam or marker colour."""
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out, mix, tr, em = (nt.nodes.new("ShaderNode" + n) for n in ("OutputMaterial", "MixShader", "BsdfTransparent", "Emission"))
        em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (*col, 1), 1.0
        mix.inputs[0].default_value = alpha
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
        return m

    def arm(self, l1, l2, r=0.3):
        """Two links and three joints; set_arm() places them."""
        rb = S.rounded_box
        return dict(l=(l1, l2), up=rb("up", (2 * r, 2 * r, l1 + r), r * 0.8, self.shell), fore=rb("fo", (1.6 * r, 1.6 * r, l2 + r), r * 0.62, self.shell),
                    j=[S.sphere("j", q * r, self.joint, segs=32) for q in (1.5, 1.35, 1.05)],
                    ring=[self.rod(q * r, w * r, (0, 0, 0), self.steel, axis="x") for q, w in ((1.1, 3.2), (1.0, 2.9), (0.75, 2.3))])

    @staticmethod
    def set_arm(a, base, wrist):
        l1, l2 = a["l"]
        d = wrist - base
        L = min(d.length, l1 + l2 - 0.01)
        e = d.normalized()
        x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
        side = Vector((0, 0, 1)) - e * e.z
        elbow = base + e * x + side.normalized() * math.sqrt(max(0, l1 * l1 - x * x))
        yaw = math.atan2(d.y, d.x)
        for o, p, q in ((a["up"], base, elbow), (a["fore"], elbow, wrist)):
            o.location = (p + q) / 2
            o.rotation_euler = (q - p).to_track_quat("Z", "Y").to_euler()
        for o, r, p in zip(a["j"], a["ring"], (base, elbow, wrist)):
            o.location = r.location = p
            r.rotation_euler = (math.pi / 2, 0, yaw)
        return yaw

    @staticmethod
    def hide(root, hidden):
        for o in [root] + list(root.children_recursive):
            o.hide_render = hidden

    # ------------------------------------------------------------ animation
    def pose(self, t):
        S.World3D.pose(self, t)
        segs = self.tl["segs"]
        seg = segs[0]
        for s in segs:
            if t >= s["t0"] - 0.2:
                seg = s
        first = seg is segs[0]
        t0 = 0.0 if first else seg["t0"] - 0.2
        self.lt = t - t0
        b = seg.get("point") or {}
        shot = b.get("shot") or "panel"
        start, rate = self.shots[shot]
        ts = b.get("at", start) + b.get("rate", rate) * self.lt
        self.run(ts, shot)
        dur = max(2.0, seg.get("t_next", seg["t1"] + 0.6) - 0.2 - t0)
        k = min(1.0, self.lt / dur)
        k = 0.6 * k + 0.4 * k * k * (3 - 2 * k)
        nexo, (nx, ny) = shot in ("nexo", "panel"), self.nexo
        self.rig.location = (nx, ny, self.rig.location.z if not first else 0.65)
        self.glow.location = (nx, ny, 0.01)
        for o in [self.glow] + list(self.rig.children_recursive):
            o.hide_render = not nexo
        cam, tgt, lens = (*self.view(shot, k, ts, t), 35)[:3]
        self.cam.data.lens, self.cam.data.clip_end = lens, 600
        self.cam.location, self.tgt.location = cam, tgt
        for o, off in zip(self.lamps, self.lamp_places(shot)):
            o.location = Vector(tgt) + Vector(off)
            o.rotation_euler = (-Vector(off)).to_track_quat("-Z", "Y").to_euler()

    def lamp_places(self, shot):
        """Where the two lamps hang, seen from the camera target. Narrow places need their own."""
        return (-5, -6, 8), (6, -3, 6)

    def nexo_view(self, shot, k, t):
        nx, ny = self.nexo
        if shot == "nexo":
            return (nx - 1.5 + 0.4 * k, ny - 9.2 + 0.9 * k, 3.4), (nx + 0.6, ny, 2.75)
        return (nx - 1.2 + math.sin(t * 0.4) * 0.3, ny - 13.0, 4.7), (nx + 0.8, ny, 4.1)
