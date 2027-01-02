"""Blender (bpy) 3D scene for AI and Automation Shorts.

Run with the Python that has the `bpy` package:
    python agent/scene3d.py timeline.json out_frames/ [--res 720] [--samples 16] [--only 10,50,90]

timeline.json (written by make_short.py):
{"fps": 24, "total": 25.7, "title": "...", "cta": ["FOLLOW FOR", "DAILY AI TIPS"],
 "segs": [{"kind": "hook|point|cta", "t0": 0.6, "t1": 4.1, "t_next": 4.4,
           "point": {"tag": "1", "headline": "Inbox on autopilot"}}],
 "env": [0.0, 0.3, ...]}   # mouth openness per video frame
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from looks import THEMES, pick_look  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = os.path.join(HERE, "..", "assets", "fonts", "NotoSans-Bold.ttf")
CYAN = (0.15, 0.85, 1.0, 1)
VIOLET = (0.45, 0.25, 1.0, 1)
PINK = (1.0, 0.2, 0.6, 1)
WHITE = (0.92, 0.94, 0.98, 1)
import style  # noqa: E402  the channel's visual rules, also checked by tools/qa_gate.py
NAVY_LIN = (*style.linear(style.BOARD["bg_hex"]), 1)   # #0B0F19 board face (linear)
STUDIO_LIN = style.linear(style.STUDIO_HEX)           # #0F172A dark studio walls and world (linear)
NEXO_ROUGH = style.NEXO["roughness"]


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def back_out(x):
    x = max(0.0, min(1.0, x))
    s = 1.70158
    x -= 1
    return x * x * ((s + 1) * x + s) + 1


# ---------------------------------------------------------------- materials
def mat_plastic(name, color, rough=0.28, coat=0.6, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.08
    return m


def mat_emit(name, color, strength=4.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = color
    e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs[0], out.inputs[0])
    return m


def mat_flat(name, color, strength=1.0):
    """Unlit board face: pure emission, so it never shows reflections or glare over its text
    (Sandeep's rule: roughness 1, specular/IOR 0, clearcoat 0, no lighting on the screen)."""
    return mat_emit(name, color, strength)


def mat_glass_dark(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.01, 0.012, 0.03, 1)
    b.inputs["Roughness"].default_value = 0.4   # soft, so the face visor shows no hard glare
    b.inputs["Coat Weight"].default_value = 0.0
    return m


def mat_card(name, c0=(0.16, 0.05, 0.55), c1=(0.01, 0.18, 0.5)):
    """Glossy panel with a violet to blue gradient that glows a little."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*c0, 1)
    ramp.color_ramp.elements[1].color = (*c1, 1)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["X"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
    nt.links.new(ramp.outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.25
    b.inputs["Roughness"].default_value = 0.25
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.03
    return m


def mat_floor(kind="grid"):
    m = bpy.data.materials.new("floor")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*STUDIO_LIN, 1)
    bsdf.inputs["Roughness"].default_value = 0.55
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = CYAN
    em.inputs["Strength"].default_value = 1.3
    mix = nt.nodes.new("ShaderNodeMixShader")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    off = nt.nodes.new("ShaderNodeValue")
    off.name = "scroll"
    off.outputs[0].default_value = 0.0
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    addy = nt.nodes.new("ShaderNodeMath")
    addy.operation = "ADD"
    nt.links.new(sep.outputs["Y"], addy.inputs[0])
    nt.links.new(off.outputs[0], addy.inputs[1])

    def line(sock, width=0.022):
        sc = nt.nodes.new("ShaderNodeMath")
        sc.operation = "MULTIPLY"
        sc.inputs[1].default_value = 0.8
        nt.links.new(sock, sc.inputs[0])
        fr = nt.nodes.new("ShaderNodeMath")
        fr.operation = "FRACT"
        nt.links.new(sc.outputs[0], fr.inputs[0])
        lt = nt.nodes.new("ShaderNodeMath")
        lt.operation = "LESS_THAN"
        lt.inputs[1].default_value = width
        nt.links.new(fr.outputs[0], lt.inputs[0])
        return lt.outputs[0]
    mx = nt.nodes.new("ShaderNodeMath")
    if kind == "rings":  # concentric circles that ripple outwards
        cl = nt.nodes.new("ShaderNodeVectorMath")
        cl.operation = "LENGTH"
        nt.links.new(tc.outputs["Object"], cl.inputs[0])
        ad = nt.nodes.new("ShaderNodeMath")
        ad.operation = "ADD"
        nt.links.new(cl.outputs["Value"], ad.inputs[0])
        nt.links.new(off.outputs[0], ad.inputs[1])
        mx.operation = "MAXIMUM"
        nt.links.new(line(ad.outputs[0]), mx.inputs[0])
        mx.inputs[1].default_value = 0
    elif kind == "lines":  # only lines running towards the camera
        mx.operation = "MAXIMUM"
        nt.links.new(line(sep.outputs["X"]), mx.inputs[0])
        mx.inputs[1].default_value = 0
    elif kind == "dots":  # glowing dots where grid lines would cross
        mx.operation = "MINIMUM"
        nt.links.new(line(sep.outputs["X"], 0.09), mx.inputs[0])
        nt.links.new(line(addy.outputs[0], 0.09), mx.inputs[1])
    else:
        mx.operation = "MAXIMUM"
        nt.links.new(line(sep.outputs["X"]), mx.inputs[0])
        nt.links.new(line(addy.outputs[0]), mx.inputs[1])
    # fade lines with distance from the centre so the far floor melts into the haze
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], ln.inputs[0])
    fade = nt.nodes.new("ShaderNodeMapRange")
    fade.inputs["From Min"].default_value = 4
    fade.inputs["From Max"].default_value = 22
    fade.inputs["To Min"].default_value = 1
    fade.inputs["To Max"].default_value = 0
    nt.links.new(ln.outputs["Value"], fade.inputs["Value"])
    fm = nt.nodes.new("ShaderNodeMath")
    fm.operation = "MULTIPLY"
    nt.links.new(mx.outputs[0], fm.inputs[0])
    nt.links.new(fade.outputs[0], fm.inputs[1])
    nt.links.new(fm.outputs[0], mix.inputs[0])
    nt.links.new(bsdf.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    return m


# ---------------------------------------------------------------- geometry helpers
def obj_active():
    return bpy.context.view_layer.objects.active


def rounded_box(name, size, bevel, mat, segs=6, parent=None, loc=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = obj_active()
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    md = o.modifiers.new("bevel", "BEVEL")
    md.width = bevel
    md.segments = segs
    md.limit_method = "NONE"
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def sphere(name, r, mat, loc=(0, 0, 0), scale=(1, 1, 1), parent=None, segs=48):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=segs, ring_count=segs // 2)
    o = obj_active()
    o.name = name
    o.scale = scale
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    o.location = loc
    if parent:
        o.parent = parent
    return o


def text3d(name, body, size, mat, extrude=0.04, parent=None, loc=(0, 0, 0), font=None):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.bevel_depth = 0.008
    cu.bevel_resolution = 2
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.space_line = 0.9
    if font:
        cu.font = font
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    o.rotation_euler = (math.radians(90), 0, 0)
    o.location = loc
    if parent:
        o.parent = parent
    return o


def wrap(text, max_chars):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > max_chars and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    return "\n".join(lines)


# ---------------------------------------------------------------- build the world
class World3D:
    def __init__(self, tl, res=720, samples=16):
        self.tl = tl
        global CYAN, PINK, VIOLET, WHITE
        self.look = tl.get("look") or pick_look(1)
        th = THEMES[self.look["theme"]]
        self.th = th
        CYAN, PINK, VIOLET = (*th["a1"], 1), (*th["a2"], 1), (*th["a3"], 1)
        WHITE = (*self.look["body"], 1)
        self.rx = self.look.get("robot_x", 0.0)
        self.wide = tl.get("aspect") == "landscape"  # weekly long video: 16:9, robot left, cards right
        self.card_xz = (2.55, 3.35) if self.wide else (0.0, 5.45)
        if self.wide:
            self.rx = -3.0
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = self.sc = bpy.context.scene
        sc.render.engine = "CYCLES"
        sc.cycles.device = "CPU"
        sc.cycles.samples = samples
        sc.cycles.use_denoising = True
        sc.cycles.max_bounces = 4
        sc.cycles.diffuse_bounces = 2
        sc.cycles.glossy_bounces = 2
        sc.cycles.transmission_bounces = 2
        sc.cycles.use_adaptive_sampling = True
        sc.cycles.adaptive_threshold = 0.05
        sc.cycles.denoising_prefilter = "FAST"
        sc.render.use_persistent_data = True
        if tl.get("aspect") == "landscape":
            sc.render.resolution_x, sc.render.resolution_y = int(res * 16 / 9), res
        else:
            sc.render.resolution_x, sc.render.resolution_y = res, int(res * 16 / 9)
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_mode = "RGB"
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Punchy"
        self.font = bpy.data.fonts.load(FONT_PATH) if os.path.exists(FONT_PATH) else None
        self.world()
        env = self.look.get("env", "studio")
        if env == "studio":
            self.studio()
        else:
            import envs
            self.floor_mat = None
            envs.build(self, env, CYAN, PINK)
        self.robot()
        self.cards()
        self.camera()

    def world(self):
        w = bpy.data.worlds.new("w")
        self.sc.world = w
        w.use_nodes = True
        bg = w.node_tree.nodes["Background"]
        bg.inputs["Color"].default_value = (*STUDIO_LIN, 1)
        bg.inputs["Strength"].default_value = 1.0

    def studio(self):
        bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 6, 0))
        self.floor = obj_active()
        self.floor_mat = mat_floor(self.look["floor"])
        self.floor.data.materials.append(self.floor_mat)
        # glowing backdrop: big emissive gradient wall far behind
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 22, 8), rotation=(math.radians(90), 0, 0))
        wall = obj_active()
        wall.scale = (60, 30, 1)
        m = bpy.data.materials.new("wall")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.35
        ramp.color_ramp.elements[0].color = (*[c * 1.6 for c in STUDIO_LIN], 1)
        ramp.color_ramp.elements[1].position = 0.75
        ramp.color_ramp.elements[1].color = (*STUDIO_LIN, 1)
        nt.links.new(tc.outputs["Generated"], sep.inputs[0])
        nt.links.new(sep.outputs["Y"], ramp.inputs[0])
        nt.links.new(ramp.outputs[0], em.inputs["Color"])
        em.inputs["Strength"].default_value = 1.0
        nt.links.new(em.outputs[0], out.inputs[0])
        wall.data.materials.append(m)
        self.set_pieces()
        # floating data cubes
        random.seed(self.look["seed"])
        self.bits = []
        for i in range(26):
            col = random.choice([CYAN, PINK, VIOLET])
            loc = Vector((random.uniform(-7, 7), random.uniform(3, 14), random.uniform(0.5, 9)))
            s = random.uniform(0.06, 0.18)
            o = self.bit(f"bit{i}", s, mat_emit(f"bitm{i}", col, 5), loc)
            self.bits.append((o, loc.copy(), random.uniform(0, 6.28), random.uniform(0.3, 1.0)))
        # lights
        bpy.ops.object.light_add(type="AREA", location=(-3.5, -5, 6))
        key = obj_active()
        key.data.energy = 650   # soft key: big and dim, no hot spot on Nexo's head
        key.data.size = 9
        key.data.color = (1, 0.95, 0.95)
        key.rotation_euler = (math.radians(50), 0, math.radians(-30))
        # subtle cyan / blue rim lights from behind
        for loc, col in (((3.2, 3.5, 4.2), (0.0, 0.79, 1.0)), ((-3.2, 3.5, 3.6), (0.15, 0.35, 1.0))):
            bpy.ops.object.light_add(type="AREA", location=loc)
            o = obj_active()
            o.data.energy = 380
            o.data.size = 3
            o.data.color = col
            d = Vector((0, 0, 2.2)) - Vector(loc)
            o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

    def bit(self, name, s, mat, loc):
        kind = self.look["bits"]
        if kind == "sphere":
            return sphere(name, s * 0.6, mat, loc=loc, segs=16)
        if kind == "ico":
            bpy.ops.mesh.primitive_ico_sphere_add(radius=s * 0.7, subdivisions=1, location=loc)
        elif kind == "torus":
            bpy.ops.mesh.primitive_torus_add(major_radius=s * 0.6, minor_radius=s * 0.18, location=loc,
                                             major_segments=24, minor_segments=8)
        else:
            return rounded_box(name, (s, s, s), s * 0.2, mat, segs=2, loc=loc)
        o = obj_active()
        o.name = name
        o.data.materials.append(mat)
        return o

    def set_pieces(self):
        """The big glowing shapes behind Nexo: one of five different sets per video."""
        kind = self.look["set"]
        self.rings, self.movers = [], []
        cols = [CYAN, PINK, VIOLET]
        if kind == "rings":
            for i, r in enumerate((3.2, 4.1, 5.0)):
                bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.035, location=(0, 7 + i * 1.5, 3.4),
                                                 rotation=(math.radians(90), 0, 0), major_segments=128)
                o = obj_active()
                o.data.materials.append(mat_emit(f"ring{i}", cols[i], 6))
                self.rings.append(o)
        elif kind == "pillars":
            for i in range(8):
                a = math.radians(-70 + i * 20)
                x, y = math.sin(a) * 7, 8 + math.cos(a) * 3
                bpy.ops.mesh.primitive_cylinder_add(radius=0.12, depth=9, location=(x, y, 4.5))
                o = obj_active()
                o.data.materials.append(mat_emit(f"pil{i}", cols[i % 3], 5))
                self.movers.append((o, "pulse", i))
        elif kind == "arches":
            for i in range(6):
                bpy.ops.mesh.primitive_torus_add(major_radius=5.5, minor_radius=0.05, location=(0, 4 + i * 3, 0),
                                                 rotation=(math.radians(90), 0, 0), major_segments=96)
                o = obj_active()
                o.data.materials.append(mat_emit(f"arch{i}", cols[i % 3], 5))
                self.movers.append((o, "tunnel", i))
        elif kind == "orbits":
            for i, r in enumerate((2.6, 3.3)):
                bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.015, location=(self.rx, 0.5, 2.0),
                                                 rotation=(math.radians(75), math.radians(10 - i * 25), 0),
                                                 major_segments=128)
                ring = obj_active()
                ring.data.materials.append(mat_emit(f"orb_r{i}", cols[i], 4))
                o = sphere(f"orb{i}", 0.16, mat_emit(f"orb{i}m", cols[i + 1], 8), segs=24)
                self.movers.append((o, ("orbit", r, ring.rotation_euler.copy()), i))
        else:  # screens: floating glowing frames like holograms
            for i in range(7):
                x = random.Random(i).uniform(-6, 6)
                bpy.ops.mesh.primitive_plane_add(size=1, location=(x, 9 + i * 1.3, 2 + (i % 3) * 2.2),
                                                 rotation=(math.radians(90), 0, math.radians(random.Random(i).uniform(-30, 30))))
                o = obj_active()
                o.scale = (2.2, 1.3, 1)
                md = o.modifiers.new("w", "WIREFRAME")
                md.thickness = 0.04
                o.data.materials.append(mat_emit(f"scr{i}", cols[i % 3], 5))
                self.movers.append((o, "float", i))

    def outfit(self, white):
        kind = self.look["outfit"]
        acc = mat_plastic("outfit", PINK, rough=NEXO_ROUGH, coat=style.NEXO["clearcoat"])
        if kind == "headphones":
            bpy.ops.mesh.primitive_torus_add(major_radius=0.82, minor_radius=0.05, location=(0, 0, 0.45),
                                             rotation=(math.radians(90), 0, 0))
            band = obj_active()
            band.data.materials.append(acc)
            band.parent = self.head
            for side in (-1, 1):
                sphere(f"cup{side}", 0.24, acc, loc=(side * 0.82, 0, 0.42), scale=(0.55, 1, 1), parent=self.head)
        elif kind == "bowtie":
            for side in (-1, 1):
                bpy.ops.mesh.primitive_cone_add(radius1=0.12, depth=0.22, location=(side * 0.11, -0.5, 1.08),
                                                rotation=(0, math.radians(90 * -side), 0))
                o = obj_active()
                o.data.materials.append(acc)
                o.parent = self.rig
            sphere("knot", 0.06, acc, loc=(0, -0.53, 1.08), parent=self.rig)
        elif kind == "cap":
            sphere("cap", 0.62, acc, loc=(0, 0.05, 0.86), scale=(1.15, 0.95, 0.5), parent=self.head)
            rounded_box("brim", (0.8, 0.55, 0.05), 0.02, acc, segs=2, parent=self.head, loc=(0, -0.6, 0.9))
        elif kind == "scarf":
            bpy.ops.mesh.primitive_torus_add(major_radius=0.3, minor_radius=0.1, location=(0, 0, 1.12))
            o = obj_active()
            o.data.materials.append(acc)
            o.parent = self.rig
            rounded_box("tail", (0.16, 0.06, 0.45), 0.05, acc, segs=2, parent=self.rig, loc=(0.18, -0.38, 0.85))

    def robot(self):
        # satin finish (Sandeep 2026-12-23): roughness 0.65, no clearcoat, so no blown-out spot on the head
        white = mat_plastic("white", WHITE, rough=NEXO_ROUGH, coat=style.NEXO["clearcoat"])
        grey = mat_plastic("grey", (0.25, 0.27, 0.38, 1), rough=NEXO_ROUGH, coat=style.NEXO["clearcoat"], metal=0.3)
        purple = mat_plastic("purple", VIOLET, rough=NEXO_ROUGH, coat=style.NEXO["clearcoat"], metal=0.1)
        cyan = mat_emit("cyan", CYAN, 9)
        pink = mat_emit("pink", PINK, 10)
        self.rig = empty("rig", (self.rx, 0, 0.9))
        self.rig.scale = (1.3, 1.3, 1.3)
        # hover glow disc + light
        bpy.ops.mesh.primitive_circle_add(radius=0.75, fill_type="NGON", location=(self.rx, 0, 0.01))
        self.glow = obj_active()
        gm = bpy.data.materials.new("glowdisc")
        gm.use_nodes = True
        nt = gm.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = CYAN
        em.inputs["Strength"].default_value = 1.5
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        tc = nt.nodes.new("ShaderNodeTexCoord")
        grad = nt.nodes.new("ShaderNodeTexGradient")
        grad.gradient_type = "SPHERICAL"
        nt.links.new(tc.outputs["Object"], grad.inputs[0])
        nt.links.new(grad.outputs["Fac"], mix.inputs[0])
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
        self.glow.data.materials.append(gm)
        bpy.ops.object.light_add(type="POINT", location=(0, 0, 0.5))
        self.glow_light = obj_active()
        self.glow_light.data.energy = 120
        self.glow_light.data.color = (0.2, 0.85, 1)
        self.glow_light.parent = self.rig
        # body (egg)
        sphere("body", 0.62, white, loc=(0, 0, 0.55), scale=(1, 0.9, 0.92), parent=self.rig)
        sphere("chest", 0.12, cyan, loc=(0, -0.53, 0.6), scale=(1, 0.5, 1), parent=self.rig)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.5, minor_radius=0.04, location=(0, 0, 0.18))
        belt = obj_active()
        belt.data.materials.append(grey)
        belt.parent = self.rig
        # thruster
        bpy.ops.mesh.primitive_cone_add(radius1=0.16, radius2=0.02, depth=0.45, location=(0, 0, -0.12),
                                        rotation=(math.pi, 0, 0))
        self.flame = obj_active()
        self.flame.data.materials.append(mat_emit("flame", CYAN, 12))
        self.flame.parent = self.rig
        # neck + head pivot
        bpy.ops.mesh.primitive_cylinder_add(radius=0.14, depth=0.25, location=(0, 0, 1.15))
        neck = obj_active()
        neck.data.materials.append(grey)
        neck.parent = self.rig
        self.head = empty("head", (0, 0, 1.25), parent=self.rig)
        rounded_box("skull", (1.5, 1.0, 0.95), 0.32, white, segs=8, parent=self.head, loc=(0, 0, 0.42))
        rounded_box("visor", (1.24, 0.1, 0.68), 0.22, mat_glass_dark("visor"), segs=8, parent=self.head,
                    loc=(0, -0.47, 0.42))
        self.eyes = []
        for side in (-1, 1):
            e = sphere(f"eye{side}", 0.075, cyan, loc=(side * 0.25, -0.53, 0.5), scale=(1.0, 0.4, 1.4),
                       parent=self.head, segs=24)
            self.eyes.append(e)
            sphere(f"ear{side}", 0.17, purple, loc=(side * 0.8, 0, 0.42), scale=(0.6, 1, 1), parent=self.head)
        self.mouth = []
        for i in range(7):
            # made at the origin, then moved: scaling a bar then grows it in place (it used to fly up the face)
            o = rounded_box(f"m{i}", (0.04, 0.03, 0.035), 0.015, cyan, segs=2, parent=self.head)
            o.location = (-0.15 + i * 0.05, -0.53, 0.25)
            self.mouth.append(o)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.025, depth=0.35, location=(0, 0, 1.05))
        ant = obj_active()
        ant.data.materials.append(grey)
        ant.parent = self.head
        self.ant_tip = sphere("tip", 0.08, pink, loc=(0, 0, 1.25), parent=self.head, segs=24)
        # hands
        self.hands = [sphere(f"hand{s}", 0.17, white, loc=(s * 0.85, -0.05, 0.6), parent=self.rig)
                      for s in (-1, 1)]
        for h in self.hands:
            ring = sphere(h.name + "c", 0.08, purple, loc=(0, 0, 0), parent=h, segs=24)
            ring.location = (0, 0, 0.12)
        self.outfit(white)

    def cards(self):
        self.card_objs = []
        # high contrast (channel rule): dark navy panels, cyan rim, white / yellow / cyan text
        cardm = mat_flat("card", NAVY_LIN)  # #0B0F19, unlit
        rim = mat_emit("rim", (0.0, 0.79, 1.0, 1), 5)
        txt = mat_emit("txt", (1, 1, 1, 1), 3.2)
        txt_cyan = mat_emit("txtc", (0.0, 0.79, 1.0, 1), 4)
        txt_yel = mat_emit("txty", (1.0, 0.67, 0.003, 1), 2.2)
        badge = mat_flat("badge", (0.0, 0.79, 1.0, 1), 1.0)
        red = mat_flat("red", (0.85, 0.03, 0.08, 1), 1.0)
        pinkm = cardm
        for seg in self.tl["segs"]:
            vis = (seg.get("point") or {}).get("visual")
            if vis and vis not in ("wide", "point"):
                continue  # close-ups, demos, comparisons and punch-ins use 2D overlays instead of a 3D card
            root = empty("card_" + seg["kind"], (0, 0, 5.15))
            if seg["kind"] in ("point", "beat"):
                p = seg["point"]
                rounded_box("panel", (4.3, 0.18, 2.3), 0.3, cardm, segs=6, parent=root)
                rounded_box("rimp", (4.42, 0.12, 2.42), 0.33, rim, segs=6, parent=root, loc=(0, 0.06, 0))
                head = wrap(p["headline"].upper(), 14)
                n = head.count("\n") + 1
                size = 0.62 if n == 1 else 0.52
                text3d("hl", head, size, txt, parent=root, loc=(0.25, -0.13, -0.15), font=self.font)
                if p.get("tag"):
                    sphere("badge", 0.42, badge, loc=(-1.85, -0.2, 0.85), parent=root)
                    text3d("tag", p["tag"], 0.55, txt, parent=root, loc=(-1.85, -0.72, 0.83), font=self.font)
            elif seg["kind"] == "hook":
                rounded_box("panel", (4.4, 0.2, 2.6), 0.35, pinkm, segs=6, parent=root)
                rounded_box("rimp", (4.52, 0.12, 2.72), 0.38, rim, segs=6, parent=root, loc=(0, 0.06, 0))
                t = wrap(self.tl["title"].upper(), 16)
                n = t.count("\n") + 1
                text3d("ttl", t, 0.5 if n <= 3 else 0.42, txt_yel, parent=root, loc=(0, -0.14, 0), font=self.font)
            else:
                a, b = self.tl.get("cta", ["FOLLOW FOR", "DAILY AI TIPS"])
                text3d("c1", a, 0.5, txt, parent=root, loc=(0, 0, 0.95), font=self.font)
                text3d("c2", b, 0.68, txt_cyan, parent=root, loc=(0, 0, 0.15), font=self.font)
                rounded_box("btn", (3.0, 0.3, 0.85), 0.42, red, segs=8, parent=root, loc=(0, 0, -0.9))
                kw = self.tl.get("keyword")
                lab = "PROMPT BELOW" if kw else "FOLLOW"
                text3d("c3", lab, 0.45 if len(lab) <= 10 else 0.34, txt, parent=root, loc=(0, -0.2, -0.92), font=self.font)
            self.card_objs.append((seg, root))

    def camera(self):
        tgt = empty("target", (0, 0, 3.0 if self.wide else 3.15))
        self.tgt, self.tgt_base = tgt, tuple(tgt.location)
        cd = bpy.data.cameras.new("cam")
        cd.lens = 50 if self.wide else 35
        self.lens0 = cd.lens
        cd.sensor_fit = "VERTICAL"
        cd.sensor_height = 36
        cd.dof.use_dof = False
        cd.dof.focus_object = self.rig
        cd.dof.aperture_fstop = 4.0
        self.cam = bpy.data.objects.new("cam", cd)
        bpy.context.collection.objects.link(self.cam)
        self.cam.location = (0, -10.5, 3.6)
        c = self.cam.constraints.new("TRACK_TO")
        c.target = tgt
        c.track_axis = "TRACK_NEGATIVE_Z"
        c.up_axis = "UP_Y"
        self.sc.camera = self.cam

    # ------------------------------------------------------------ per-frame animation
    def pose(self, t):
        tl = self.tl
        fps = tl["fps"]
        env = tl["env"]
        vf = int(t * 30)
        talk = sum(env[max(0, vf - 1):vf + 2]) / 3 if vf < len(env) else 0.0
        seg = None
        for s in tl["segs"]:
            if t >= s["t0"] - 0.2:
                seg = s
        kind = seg["kind"] if seg else "hook"
        lt = t - seg["t0"] if seg else t
        # robot flies in at the start
        enter = back_out(t / 1.0)
        bob = math.sin(t * 2.2) * 0.08
        self.rig.location = (self.rx, 0, 0.65 + bob - (1 - enter) * 4.5)
        self.rig.rotation_euler = (0, math.sin(t * 1.3) * 0.04, math.sin(t * 0.9) * 0.12)
        self.glow.scale = [0.8 - bob * 1.5] * 3
        self.flame.scale = (1, 1, 0.8 + 0.25 * math.sin(t * 40))
        look = 0.0
        wave = 0.0
        point = 0.0
        squint = 0.0
        if kind == "hook":
            wave = ease(lt / 0.4) * (1 - ease((lt - 2.2) / 0.4))
        elif kind in ("point", "beat"):
            point = ease(lt / 0.3) * (1 - ease((lt - 1.4) / 0.4))
            look = point
        elif kind == "cta":
            wave = ease(lt / 0.4)
            squint = 0.55
        self.head.rotation_euler = (look * 0.25 + math.sin(t * 1.7) * 0.03, math.sin(t * 1.1) * 0.06,
                                    math.sin(t * 0.8) * 0.1)
        blink = 1.0 if (t % 3.6) < 0.11 else 0.0
        for e in self.eyes:
            e.scale = (1.0, 0.4, max(0.12, 1.4 * (1 - blink) * (1 - squint)))
        for i, m in enumerate(self.mouth):
            amp = talk * (0.45 + 0.55 * abs(math.sin(t * 21 + i * 1.7)))
            m.scale = (1, 1, 1 + 3.0 * amp * (1 - abs(i - 3) / 4.5))
        self.ant_tip.location = (math.sin(t * 3) * 0.05, 0, 1.25)
        lh, rh = self.hands
        lh.location = (-0.85, -0.05, 0.6 + math.sin(t * 2.5) * 0.05)
        wv = math.sin(t * 12) * wave
        rh.location = (0.85 + wv * 0.12 + point * 0.15 + wave * 0.15, -0.05 - point * 0.3 - wave * 0.35,
                       0.6 + wave * 0.75 + point * 0.75 + math.sin(t * 2.5 + 1) * 0.05)
        # world motion
        if self.floor_mat is not None:
            self.floor_mat.node_tree.nodes["scroll"].outputs[0].default_value = -t * 1.2
        else:
            import envs
            envs.animate(self, t)
        for o, how, i in self.movers:
            if how == "pulse":
                o.scale = (1, 1, 0.85 + 0.15 * math.sin(t * 1.5 + i))
            elif how == "tunnel":  # arches slide towards the camera and loop
                y = 4 + ((i * 3 - t * 1.2) % 18)
                o.location = (0, y, 0)
            elif how == "float":
                o.location.z += math.sin(t * 0.8 + i) * 0.004
                o.rotation_euler.z += 0.002 * (1 if i % 2 else -1)
            else:  # orbit
                _, r, rot = how
                a = t * (0.9 + 0.3 * i) + i * 2
                v = Vector((math.cos(a) * r, math.sin(a) * r, 0))
                v.rotate(rot)
                o.location = Vector((self.rx, 0.5, 2.0)) + v
        for i, r in enumerate(self.rings):
            r.rotation_euler = (math.radians(90) + math.sin(t * 0.5 + i) * 0.15, math.sin(t * 0.4 + i) * 0.2, 0)
            r.scale = [1 + 0.03 * math.sin(t * 2 + i)] * 3
        for o, base, ph, sp in self.bits:
            o.location = (base.x + math.sin(t * sp + ph) * 0.3, base.y, base.z + math.sin(t * sp * 1.3 + ph) * 0.4)
            o.rotation_euler = (t * sp, t * sp * 0.7, 0)
        # cards: flip in, float, flip out
        for s, root in self.card_objs:
            start = s["t0"] - 0.25
            nxt = s.get("t_next", tl["total"] + 5)
            vis = start <= t < nxt
            for ch in [root] + list(root.children_recursive):
                ch.hide_render = not vis
            if not vis:
                continue
            p = back_out((t - start) / 0.6)
            out = ease((t - (nxt - 0.35)) / 0.35)
            root.rotation_euler = (math.sin(t * 1.2) * 0.04, 0, (1 - p) * 1.6 - out * 1.6 + math.sin(t * 0.9) * 0.05)
            sc = max(0.001, (0.6 + 0.4 * p) * (1 - 0.4 * out))
            root.scale = (sc, sc, sc)
            root.location = (self.card_xz[0], 0, self.card_xz[1] + math.sin(t * 1.6) * 0.06)
        # camera drift + push-in on each point
        push = 0.0
        if kind in ("point", "beat"):
            push = ease(lt / 0.8) * 0.9
        cam = self.look.get("camera", "drift")
        x, y, z = math.sin(t * 0.35) * 0.8, -10.5 + push, 3.6 + math.sin(t * 0.5) * 0.15
        if cam in ("orbit_left", "orbit_right"):
            a = (1 if cam == "orbit_left" else -1) * (-0.25 + 0.5 * t / tl["total"])
            x, y = math.sin(a) * (10.5 - push), -math.cos(a) * (10.5 - push)
        elif cam == "low":
            z = 1.6 + math.sin(t * 0.5) * 0.1
        elif cam == "crane":
            z = 6.0 - 2.4 * ease(t / tl["total"])
        tgt = self.tgt_base
        vis = ((seg or {}).get("point") or {}).get("visual")
        if vis == "closeup":  # hard cut to Nexo's face, slow push
            x, y, z = self.rx + math.sin(t * 0.6) * 0.25, -7.8 + ease(lt / 2.5) * 0.6, 2.6
            tgt = (self.rx, 0, 2.55)
        elif vis == "wide":  # pull back: whole set, card on top
            x, y, z = math.sin(t * 0.3) * 1.2, -13.8 + push * 0.5, 4.4
            tgt = (0, 0, 3.4)
        elif vis == "nexo":  # long-video cutaway: Nexo on the left, text panel on the right (2D)
            pi = ((seg or {}).get("point") or {}).get("interrupt")
            punch = ease(lt / 0.25) * (1.6 if pi else 0.5)
            x, y, z = self.rx + 0.4 + math.sin(t * 0.5) * 0.2, -9.0 + punch, 2.9
            tgt = (self.rx + 1.9, 0, 2.5)
        elif vis in ("demo", "compare", "overlay"):  # Nexo small in the lower half, panel above
            x, y, z = self.rx * 0.5 + math.sin(t * 0.4) * 0.4, -12.5, 4.6
            tgt = (self.rx * 0.5, 0, 4.3)
        if not self.wide and vis != "nexo":
            # Shorts: aim the camera lower so Nexo sits in the upper-middle of the frame and the word-by-word
            # captions (lower safe zone, ~78% height) fall on the floor in front of him, never on his face or chest
            dz = {"closeup": 0.8, "demo": 0.9, "compare": 0.9, "overlay": 0.9}.get(vis, 1.15)
            tgt = (tgt[0], tgt[1], tgt[2] - dz)
            if vis in ("demo", "compare", "overlay"):
                y -= 1.5
        self.tgt.location = tgt
        self.cam.location = (x + (0 if (self.wide or vis) else self.rx * 0.5), y, z)
        # zoom cut on every slide change: alternate 1.0x / 1.12x with a very quick ease, so the frame keeps moving
        if not self.wide:
            k = tl["segs"].index(seg) if seg in tl["segs"] else 0
            prev = 1.12 if (k - 1) % 2 else 1.0
            now = 1.12 if k % 2 else 1.0
            z = prev + (now - prev) * ease(lt / 0.12) if k else now
            self.cam.data.lens = self.lens0 * z

    def material_report(self):
        """The real material settings in this scene, for the pre-publish QA gate (tools/qa_gate.py)."""
        out = {}
        for m in bpy.data.materials:
            if not m.use_nodes:
                continue
            nodes = m.node_tree.nodes
            b = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
            if b is None and any(n.type == "EMISSION" for n in nodes):
                out[m.name] = {"shader": "emission"}
            elif b is not None:
                out[m.name] = {"shader": "principled", "roughness": round(b.inputs["Roughness"].default_value, 3),
                               "clearcoat": round(b.inputs["Coat Weight"].default_value, 3),
                               "specular": round(b.inputs["Specular IOR Level"].default_value, 3)}
        return out

    def render(self, outdir, only=None):
        os.makedirs(outdir, exist_ok=True)
        with open(os.path.join(outdir, "qa_materials.json"), "w") as fh:
            json.dump(self.material_report(), fh)
        fps = self.tl["fps"]
        n = int(self.tl["total"] * fps)
        frames = only if only else range(n)
        for f in frames:
            path = os.path.join(outdir, f"f{f:05d}.png")
            if os.path.exists(path):
                continue  # resume support
            self.pose(f / fps)
            self.sc.render.filepath = path
            bpy.ops.render.render(write_still=True)
            print(f"frame {f + 1}/{n}", flush=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    tl = json.load(open(args[0], encoding="utf-8"))
    out = args[1]
    res = int(args[args.index("--res") + 1]) if "--res" in args else 720
    samples = int(args[args.index("--samples") + 1]) if "--samples" in args else 16
    only = [int(x) for x in args[args.index("--only") + 1].split(",")] if "--only" in args else None
    if "--part" in args:  # k/N: render every N-th frame starting at k (for parallel GitHub jobs)
        k, n_parts = (int(x) for x in args[args.index("--part") + 1].split("/"))
        todo = tl.get("frames3d") or list(range(int(tl["total"] * tl["fps"])))  # long videos: only Nexo frames
        only = todo[k::n_parts]
    if tl.get("scene") == "sorter":  # machine explainers have their own set and cameras
        from sorter3d import SorterWorld as World3D  # noqa: F811
    elif tl.get("scene") == "singulator":
        from singulator3d import SingulatorWorld as World3D  # noqa: F811
    elif tl.get("scene") == "vision":  # cameras and AI checking tablets
        from vision3d import VisionWorld as World3D  # noqa: F811
    elif tl.get("scene") == "wrapper":  # semi-automatic pallet wrapper
        from wrapper3d import WrapperWorld as World3D  # noqa: F811
    elif tl.get("scene") == "picker":  # robot arm that picks single items from a tote
        from picker3d import PickerWorld as World3D  # noqa: F811
    elif tl.get("scene") == "harvest":  # combine harvester at night, with cameras
        from harvest3d import HarvestWorld as World3D  # noqa: F811
    elif tl.get("scene") == "conveyor":  # line that merges, diverts and buffers boxes
        from conveyor3d import ConveyorWorld as World3D  # noqa: F811
    elif tl.get("scene") == "filler":  # bottle filler for fizzy drinks
        from filler3d import FillerWorld as World3D  # noqa: F811
    elif tl.get("scene") == "welder":  # spot welding robots on a car body
        from welder3d import WelderWorld as World3D  # noqa: F811
    elif tl.get("scene") == "safestop":  # why a walking robot can't just be switched off
        from safestop3d import SafeStopWorld as World3D  # noqa: F811
    elif tl.get("scene") == "soccer":  # why kicking a ball is hard for a two-legged robot
        from soccer3d import SoccerWorld as World3D  # noqa: F811
    elif tl.get("scene") == "fleet":  # 400 robots that practise one job and share what they learn
        from fleet3d import FleetWorld as World3D  # noqa: F811
    elif tl.get("scene") == "palletiser":  # robot palletiser, and two test stacks
        from palletiser3d import PalletiserWorld as World3D  # noqa: F811
    elif tl.get("scene") == "crane":  # storage crane between two high racks
        from crane3d import CraneWorld as World3D  # noqa: F811
    elif tl.get("scene") == "unloader":  # robot that empties a truck
        from unloader3d import UnloaderWorld as World3D  # noqa: F811
    elif tl.get("scene") == "cube":  # bins in a grid without aisles, robots on top
        from cube3d import CubeWorld as World3D  # noqa: F811
    elif tl.get("scene") == "robots":  # AMR, AGV, pallet shuttle and humanoid
        from robots3d import RobotWorld as World3D  # noqa: F811
    elif tl.get("scene") == "flow":  # AI automations shown as a running line of machines
        from flow3d import FlowWorld as World3D  # noqa: F811
    elif tl.get("scene") == "hub":  # the whole warehouse, for long videos
        from hub3d import HubWorld as World3D  # noqa: F811
    W3 = World3D(tl, res, samples)
    W3.render(out, only)
