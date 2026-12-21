"""Real-world sets for Nexo: office, server room, city rooftop at night, living room.

Built from simple shapes with Blender materials. build(world, kind) fills world.rings, world.movers,
world.bits and world.blinkers so the animation code works the same as in the neon studio.
"""
import math
import random

import bpy
from mathutils import Vector


def _obj():
    return bpy.context.view_layer.objects.active


def mat(name, color, rough=0.5, metal=0.0, emit=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m


def wood(name, c0=(0.35, 0.2, 0.1), c1=(0.22, 0.12, 0.06)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.inputs["Scale"].default_value = 3
    wave.inputs["Distortion"].default_value = 6
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*c0, 1)
    ramp.color_ramp.elements[1].color = (*c1, 1)
    nt.links.new(wave.outputs["Fac"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.35
    return m


def windows_mat(name, lit=(1.0, 0.8, 0.45), wall=(0.03, 0.035, 0.05), scale=6.0, strength=3.0):
    """Building facade: brick texture gives a grid of windows, some lit."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = 0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    # brick texture reads X and Y only; walls face the camera, so feed it (x + y, z)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    add = nt.nodes.new("ShaderNodeMath")
    add.operation = "ADD"
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    nt.links.new(sep.outputs["X"], add.inputs[0])
    nt.links.new(sep.outputs["Y"], add.inputs[1])
    nt.links.new(add.outputs[0], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    nt.links.new(comb.outputs[0], br.inputs["Vector"])
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Brick Width"].default_value = 12.0 / scale
    br.inputs["Row Height"].default_value = 9.0 / scale
    br.inputs["Mortar Size"].default_value = 0.35 * 12.0 / scale
    br.inputs["Bias"].default_value = 0.3
    br.inputs["Color1"].default_value = (*lit, 1)
    br.inputs["Color2"].default_value = (lit[0] * 0.15, lit[1] * 0.15, lit[2] * 0.2, 1)
    br.inputs["Mortar"].default_value = (*wall, 1)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    nt.links.new(br.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def box(name, size, loc, m, bevel=0.02, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = _obj()
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        md = o.modifiers.new("b", "BEVEL")
        md.width = bevel
        md.segments = 3
    o.data.materials.append(m)
    return o


def cyl(name, r, depth, loc, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=32)
    o = _obj()
    o.name = name
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    return o


def ball(name, r, loc, m, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=24, ring_count=12)
    o = _obj()
    o.name = name
    o.scale = scale
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    return o


def area(loc, energy, size, color, target=(0, 0, 1.5)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    o = _obj()
    o.data.energy = energy
    o.data.size = size
    o.data.color = color
    d = Vector(target) - Vector(loc)
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return o


def plant(x, y, s=1.0):
    pot = mat("pot", (0.75, 0.42, 0.3), 0.6)
    leaf = mat("leaf", (0.12, 0.45, 0.15), 0.5)
    cyl("pot", 0.25 * s, 0.45 * s, (x, y, 0.225 * s), pot)
    r = random.Random(int(x * 10 + y))
    for i in range(7):
        ball(f"leaf{i}", 0.22 * s, (x + r.uniform(-0.2, 0.2) * s, y + r.uniform(-0.2, 0.2) * s,
                                     (0.6 + r.uniform(0, 0.5)) * s), leaf, (1, 1, 1.4))


def world_color(color, strength=1.0):
    w = bpy.context.scene.world
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*color, 1)
    bg.inputs["Strength"].default_value = strength


def office(W, A1, A2):
    world_color((0.02, 0.025, 0.04), 0.6)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 6, 0))
    _obj().data.materials.append(wood("floor", (0.42, 0.27, 0.15), (0.3, 0.18, 0.09)))
    wallm = mat("wall", (0.78, 0.74, 0.68), 0.8)
    box("backwall", (30, 0.3, 12), (0, 8, 6), wallm, 0)
    # big window with the city at dusk
    box("window", (9, 0.1, 4.2), (0, 7.8, 4.4), windows_mat("city", scale=14, strength=2.5), 0)
    frame = mat("frame", (0.12, 0.12, 0.14), 0.4, 0.6)
    for x in (-4.6, -1.5, 1.5, 4.6):
        box(f"mull{x}", (0.12, 0.2, 4.4), (x, 7.7, 4.4), frame, 0)
    box("sill", (9.4, 0.4, 0.15), (0, 7.6, 2.25), frame, 0.02)
    # desk with laptop and monitor
    deskm = wood("desk", (0.55, 0.4, 0.25), (0.45, 0.3, 0.18))
    box("desktop", (3.2, 1.3, 0.1), (3.6, 2.6, 1.15), deskm)
    for dx in (-1.4, 1.4):
        box(f"leg{dx}", (0.08, 1.1, 1.1), (3.6 + dx, 2.6, 0.57), frame, 0.01)
    screen = mat("screen", (0.02, 0.02, 0.03), 0.2, emit=A1[:3], strength=2.5)
    box("monitor", (1.5, 0.06, 0.9), (3.6, 2.95, 1.85), screen, 0.02)
    box("stand", (0.1, 0.1, 0.4), (3.6, 3.0, 1.35), frame, 0)
    box("laptop", (0.9, 0.6, 0.03), (2.7, 2.4, 1.22), frame, 0.01)
    box("lapscreen", (0.9, 0.03, 0.6), (2.7, 2.7, 1.52), screen, 0.01, rot=(math.radians(-10), 0, 0))
    ball("mug", 0.09, (4.6, 2.3, 1.28), mat("mug", A2[:3], 0.3), (1, 1, 1.3))
    # shelves with books on the left wall area
    for k, z in enumerate((2.2, 3.2, 4.2)):
        box(f"shelf{k}", (2.2, 0.4, 0.06), (-4.5, 7.6, z), deskm)
        r = random.Random(k)
        x = -5.4
        while x < -3.6:
            w = r.uniform(0.08, 0.16)
            h = r.uniform(0.3, 0.45)
            col = r.choice([(0.7, 0.15, 0.12), (0.12, 0.3, 0.6), (0.85, 0.7, 0.2), (0.15, 0.45, 0.3), (0.9, 0.9, 0.85)])
            box(f"book{k}{x:.2f}", (w, 0.3, h), (x, 7.55, z + h / 2 + 0.03), mat("b", col, 0.6), 0.005)
            x += w + 0.02
    plant(-2.6, 3.6, 1.6)
    plant(5.4, 4.5, 1.2)
    # ceiling panel lights
    area((0, 0, 7.5), 900, 6, (1, 0.96, 0.9))
    area((-4, -5, 5), 600, 4, (1, 0.95, 0.9))
    area((5, 4, 4), 300, 3, A1[:3])
    W.blinkers = []


def server_room(W, A1, A2):
    world_color((0.0, 0.005, 0.015), 0.3)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 6, 0))
    fl = bpy.data.materials.new("tiles")
    fl.use_nodes = True
    nt = fl.node_tree
    b = nt.nodes["Principled BSDF"]
    ch = nt.nodes.new("ShaderNodeTexChecker")
    ch.inputs["Scale"].default_value = 24
    ch.inputs["Color1"].default_value = (0.12, 0.13, 0.15, 1)
    ch.inputs["Color2"].default_value = (0.08, 0.09, 0.1, 1)
    nt.links.new(ch.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.2
    _obj().data.materials.append(fl)
    rack = mat("rack", (0.04, 0.045, 0.05), 0.35, 0.7)
    r = random.Random(3)
    W.blinkers = []
    leds = [mat(f"led{i}", (0, 0, 0), emit=c, strength=8) for i, c in
            enumerate([A1[:3], (0.2, 1, 0.3), (1, 0.6, 0.1), A2[:3]])]
    for side in (-1, 1):
        for k in range(6):
            x, y = side * 3.4, 1.0 + k * 1.6
            box(f"rack{side}{k}", (1.0, 1.4, 4.2), (x, y, 2.1), rack, 0.02)
            for j in range(10):
                led = box(f"l{side}{k}{j}", (0.05, 0.05, 0.05), (x - side * 0.52, y + r.uniform(-0.5, 0.5),
                                                                 0.5 + j * 0.36), r.choice(leds), 0)
                W.blinkers.append((led, r.uniform(0, 6.28), r.uniform(1.5, 5)))
    box("endwall", (12, 0.3, 8), (0, 12, 4), mat("ew", (0.05, 0.06, 0.08), 0.6), 0)
    for k in range(6):
        box(f"strip{k}", (0.12, 1.4, 0.04), (0, 1 + k * 1.8, 5.2), mat(f"s{k}", (0, 0, 0), emit=A1[:3], strength=6), 0)
    area((0, -3, 6), 500, 5, (0.8, 0.9, 1.0))
    area((0, 6, 5.5), 300, 6, A1[:3])


def city_night(W, A1, A2):
    world_color((0.015, 0.02, 0.06), 1.0)
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 4, 0))
    conc = bpy.data.materials.new("roof")
    conc.use_nodes = True
    nt = conc.node_tree
    b = nt.nodes["Principled BSDF"]
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 8
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.18, 0.18, 0.2, 1)
    ramp.color_ramp.elements[1].color = (0.28, 0.28, 0.3, 1)
    nt.links.new(nz.outputs["Fac"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.3
    _obj().data.materials.append(conc)
    metal = mat("rail", (0.5, 0.52, 0.55), 0.3, 0.9)
    box("rail", (14, 0.06, 0.06), (0, 5.5, 1.1), metal, 0)
    for x in range(-7, 8):
        box(f"post{x}", (0.05, 0.05, 1.1), (x, 5.5, 0.55), metal, 0)
    r = random.Random(7)
    for i in range(26):  # skyline
        w, d, h = r.uniform(1.5, 4), r.uniform(1.5, 4), r.uniform(5, 26)
        x, y = r.uniform(-24, 24), r.uniform(16, 45)
        box(f"bld{i}", (w, d, h), (x, y, h / 2 - 2), windows_mat(f"w{i}", lit=r.choice(
            [(1, 0.8, 0.45), (0.7, 0.85, 1), (1, 0.9, 0.7)]), scale=r.uniform(10, 16), strength=r.uniform(2, 4)), 0)
    # sky gradient wall + moon
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 60, 15), rotation=(math.radians(90), 0, 0))
    sky = _obj()
    sky.scale = (140, 60, 1)
    m = bpy.data.materials.new("sky")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.5, 0.18, 0.35, 1)
    ramp.color_ramp.elements[1].color = (0.01, 0.02, 0.08, 1)
    ramp.color_ramp.elements[1].position = 0.6
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Y"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], em.inputs["Color"])
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs[0], out.inputs[0])
    sky.data.materials.append(m)
    ball("moon", 2.2, (14, 58, 24), mat("moon", (0, 0, 0), emit=(1, 0.95, 0.85), strength=4))
    # string lights over the roof
    W.blinkers = []
    bulbs = mat("bulb", (0, 0, 0), emit=(1, 0.75, 0.4), strength=12)
    for i in range(18):
        x = -6 + i * 0.7
        z = 4.6 - 0.5 * math.sin(math.pi * i / 17)
        b_ = ball(f"bulb{i}", 0.06, (x, 3.5, z), bulbs)
        W.blinkers.append((b_, i * 0.7, 2.0))
    area((-3, -5, 5), 700, 4, (0.85, 0.9, 1.0))
    area((4, 3, 3), 400, 3, A2[:3])


def living_room(W, A1, A2):
    world_color((0.05, 0.045, 0.04), 0.5)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 6, 0))
    _obj().data.materials.append(wood("floor", (0.5, 0.33, 0.2), (0.38, 0.24, 0.13)))
    wallc = random.Random(int(A1[0] * 100)).choice([(0.85, 0.78, 0.66), (0.62, 0.72, 0.7), (0.78, 0.66, 0.62)])
    box("backwall", (30, 0.3, 12), (0, 7, 6), mat("wall", wallc, 0.85), 0)
    rug = mat("rug", A2[:3], 0.9)
    box("rug", (5, 3.5, 0.03), (0, 1.5, 0.02), rug, 0.1)
    sofa = mat("sofa", (0.25, 0.3, 0.42), 0.8)
    box("seat", (4.2, 1.4, 0.55), (-0.3, 5.6, 0.45), sofa, 0.15)
    box("back", (4.2, 0.45, 1.2), (-0.3, 6.35, 1.0), sofa, 0.18)
    for x in (-2.5, 1.9):
        box(f"arm{x}", (0.45, 1.5, 0.85), (x, 5.6, 0.6), sofa, 0.18)
    for x, c in ((-1.3, A1[:3]), (0.7, A2[:3])):
        box(f"pillow{x}", (0.7, 0.25, 0.6), (x, 5.95, 1.05), mat(f"p{x}", c, 0.9), 0.15, rot=(math.radians(-12), 0, 0))
    tv = mat("tv", (0.01, 0.01, 0.01), 0.2, emit=A1[:3], strength=1.5)
    box("tv", (2.8, 0.08, 1.6), (4.2, 6.8, 3.0), tv, 0.02)
    # floor lamp
    metal = mat("lampm", (0.1, 0.1, 0.1), 0.3, 0.8)
    cyl("lpole", 0.03, 2.6, (-4.0, 5.2, 1.3), metal)
    cyl("lshade", 0.35, 0.45, (-4.0, 5.2, 2.7), mat("shade", (0, 0, 0), emit=(1, 0.8, 0.55), strength=5))
    bpy.ops.object.light_add(type="POINT", location=(-4.0, 5.0, 2.5))
    _obj().data.energy = 250
    _obj().data.color = (1, 0.8, 0.55)
    # window with daylight
    box("win", (3, 0.1, 2.4), (-0.3, 6.84, 3.6), mat("winm", (0, 0, 0), emit=(0.75, 0.85, 1.0), strength=3), 0)
    plant(3.0, 5.4, 1.5)
    box("table", (1.6, 0.9, 0.08), (0.4, 2.6, 0.55), wood("tbl", (0.4, 0.25, 0.14), (0.3, 0.18, 0.1)))
    ball("cup", 0.08, (0.6, 2.6, 0.66), mat("cup", (0.95, 0.95, 0.95), 0.2), (1, 1, 1.2))
    area((0, -4, 6), 700, 5, (1, 0.93, 0.85))
    area((-3, 3, 5), 300, 3, (1, 0.85, 0.65))
    W.blinkers = []


BUILDERS = {"office": office, "server_room": server_room, "city_night": city_night, "living_room": living_room}


def build(W, kind, A1, A2):
    W.rings, W.movers, W.bits = [], [], []
    BUILDERS[kind](W, A1, A2)


def animate(W, t):
    for o, ph, sp in getattr(W, "blinkers", []):
        on = math.sin(t * sp + ph) > -0.3
        o.hide_render = not on
