"""Original 3D bottle filler for fizzy drinks, for scripts with `"scene": "filler"`.

Bottles ride in on a belt, a star wheel hands them to a big turning wheel, and each one gets its own filling valve.
On the way round: the valve seals the bottle, gas brings it to the pressure of the tank, the drink runs in, a flow
meter closes the valve, and the gas is let out. A second star wheel carries the bottles under the capper.
A second set shows two test bottles: filled open (it foams over) and filled sealed (it stays calm).
Scale: 6.4 units = 1 metre, a half-litre bottle is 1.5 units high. The wheel is smaller and slower than a real one.
Shots: line | seal | two | fill | meter | vent | top | valves | nexo | panel.
"""
import math

import bpy

import scene3d as S
from machine3d import MachineWorld, kf

R, N, C = 6.0, 48, (0.0, 6.5)                # wheel radius, valves, centre
P = 2 * math.pi * R / N                      # distance between bottles
RS = 2.0                                     # star wheel radius
A0, A1 = math.radians(150), math.radians(390)
STAR, WHEEL, LINE = RS * math.radians(120), R * (A1 - A0), 11.0     # path lengths
LY = C[1] + (R + RS) * 0.5 + RS              # the belts run at this y
SX = (R + RS) * math.cos(math.radians(30))
Z = 1.6                                      # height of the bottle base
OUT = [(0.0, 0.0), (0.22, 0.0), (0.25, 0.05), (0.25, 0.95), (0.2, 1.12), (0.1, 1.32), (0.1, 1.5)]
FULL, LEVELS = 1.2, 60
SPEED = 3.0                                  # units a second: about 4 bottles a second, slow motion
# share of the ride round the wheel: sealed, gas in, drink in, valve shut, gas out
SEAL, GAS, POUR, SHUT, VENT = 0.05, 0.1, 0.2, 0.76, 0.86


def radius(z):
    for (r0, z0), (r1, z1) in zip(OUT[1:], OUT[2:]):
        if z <= z1:
            return r0 + (r1 - r0) * (z - z0) / max(1e-6, z1 - z0)
    return OUT[-1][0]


def place(s):
    """Position on the path at distance s from the start of the infeed belt, and the share of the wheel ride."""
    if s < LINE:
        return -SX - LINE + s, LY, None
    s -= LINE
    if s < STAR:
        a = math.pi / 2 - s / RS
        return -SX + RS * math.cos(a), LY - RS + RS * math.sin(a), None
    s -= STAR
    if s < WHEEL:
        a = A0 + s / R
        return C[0] + R * math.cos(a), C[1] + R * math.sin(a), s / WHEEL
    s -= WHEEL
    if s < STAR:
        a = math.radians(210) - s / RS
        return SX + RS * math.cos(a), LY - RS + RS * math.sin(a), None
    return SX + s - STAR, LY, None


class FillerWorld(MachineWorld):
    shots = {"line": (0.0, 1.5), "seal": (1.0, 0.45), "two": (0.0, 1.0), "fill": (3.0, 0.6), "meter": (0.0, 1.0),
             "vent": (5.0, 0.5), "top": (6.0, 1.4), "valves": (7.0, 0.7), "nexo": (9.0, 0.8), "panel": (9.0, 0.8)}
    lamp_power = 2000

    # ------------------------------------------------------------ building
    def lathe(self, prof, mat, parent=None, loc=(0, 0, 0), seg=28, name="lathe"):
        """Round part from a (radius, height) outline, as a mesh object."""
        return self.link(name, self.lathe_mesh(prof, mat, seg), parent, loc)

    @staticmethod
    def lathe_mesh(prof, mat, seg=28):
        v = [(r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z) for r, z in prof for i in range(seg)]
        f = [(j * seg + i, j * seg + (i + 1) % seg, (j + 1) * seg + (i + 1) % seg, (j + 1) * seg + i)
             for j in range(len(prof) - 1) for i in range(seg)]
        me = bpy.data.meshes.new("lathe")
        me.from_pydata(v, [], f)
        me.materials.append(mat)
        me.polygons.foreach_set("use_smooth", [True] * len(f))
        return me

    def clear(self):
        """Clear bottle plastic: mostly see-through, with a soft shine."""
        m = self.glass("pet", (0.6, 0.85, 1.0), 0.13)
        nt = m.node_tree
        mix = next(n for n in nt.nodes if n.type == "MIX_SHADER")
        gl = nt.nodes.new("ShaderNodeBsdfGlossy")
        gl.inputs["Roughness"].default_value = 0.25
        nt.links.new(gl.outputs[0], mix.inputs[2])
        mix.inputs[0].default_value = 0.2
        return m

    def frame(self):
        self.drink = S.mat_plastic("drink", (1.0, 0.27, 0.01, 1), 0.4, 0.0)
        self.foam = S.mat_plastic("foam", (1.0, 0.8, 0.5, 1), 0.8, 0.0)
        self.pet, self.gasm = self.clear(), self.glass("gas", (0.0, 0.79, 1.0), 0.42)
        self.puffm = self.glass("puff", (0.75, 0.95, 1.0), 0.3)
        self.shell_me = self.lathe_mesh(OUT, self.pet)
        self.levels = []
        for i in range(LEVELS + 1):
            top = 0.04 + (FULL - 0.04) * i / LEVELS
            zs = [z for _, z in OUT[2:] if z < top] + [top]
            self.levels.append(self.lathe_mesh([(0, 0.02), (radius(0.02) * 0.9, 0.02)] + [(radius(z) * 0.91, z) for z in zs] + [(0, top)], self.drink, 24))
        self.gas_me = self.lathe_mesh([(0, 0.03)] + [(radius(z) * 0.86, z) for z in (0.03, 0.05, 0.95, 1.12, 1.32, 1.46)] + [(0, 1.46)], self.gasm, 24)
        self.cap_me = self.lathe_mesh([(0, 1.56), (0.12, 1.56), (0.125, 1.54), (0.125, 1.4), (0.1, 1.4)], S.mat_plastic("cap", (0.0, 0.3, 0.75, 1), 0.5, 0.0), 24)
        self.plant, self.test = S.empty("plant"), S.empty("test")
        self.build_wheel()
        self.build_lines()
        self.build_test()

    def bottle(self, parent):
        r = S.empty("b", parent=parent)
        return dict(root=r, shell=self.link("sh", self.shell_me, r), drink=self.link("dr", self.levels[0], r),
                    gas=self.link("ga", self.gas_me, r), cap=self.link("cp", self.cap_me, r))

    def build_wheel(self):
        c = self.plant
        at = (*C, 0)
        self.lathe([(0, 0), (5.2, 0), (5.2, 1.1), (5.0, 1.2), (0, 1.2)], self.shell, c, at, 96, "base")
        self.lathe([(5.22, 0.72), (5.24, 0.72), (5.24, 0.8), (5.22, 0.8)], self.cy, c, at, 96, "bline")
        self.lathe([(0, 1.2), (1.5, 1.2), (1.5, 4.6), (0, 4.6)], self.joint, c, at, 64, "column")
        self.mast = self.lathe([(0, 4.6), (1.5, 4.6), (1.5, 7.2), (0, 7.2)], self.joint, c, at, 64, "mast")
        self.wheel = S.empty("wheel", loc=at, parent=c)
        w = self.wheel
        self.lathe([(1.5, 1.25), (6.3, 1.25), (6.3, 1.55), (1.5, 1.55)], self.steel, w, seg=96, name="table")
        self.lid = S.empty("lid", parent=w)      # the tank ring: lifted off in the shot from above
        self.lathe([(4.5, 5.3), (6.6, 5.3), (6.75, 5.45), (6.75, 6.7), (6.5, 6.9), (4.5, 6.9), (4.5, 5.3)], self.shell, self.lid, seg=96, name="tank")
        self.lathe([(6.76, 6.0), (6.78, 6.0), (6.78, 6.1), (6.76, 6.1)], self.cy, self.lid, seg=96, name="tline")
        for i in range(6):
            a = i * math.pi / 3
            self.box("sp", (4.8, 0.4, 0.3), (3.0 * math.cos(a), 3.0 * math.sin(a), 6.2), self.dark, 0.03, self.lid, (0, 0, a))
        body = self.lathe_mesh([(0, 0), (0.13, 0), (0.17, 0.05), (0.17, 0.4), (0.09, 0.46), (0.09, 0.8), (0.24, 0.84), (0.24, 1.5), (0.1, 1.56), (0.1, 2.4)], self.steel, 24)
        ring = self.lathe_mesh([(0.171, 0.12), (0.185, 0.12), (0.185, 0.26), (0.171, 0.26)], self.rubber, 24)
        lit = S.mat_emit("m_fill", (1.0, 0.45, 0.0, 1), 1.0), S.mat_emit("m_full", (0.02, 0.8, 0.15, 1), 1.0)
        self.valves = []
        for i in range(N):
            v = S.empty("v", parent=w)
            a = 2 * math.pi * i / N
            v.location, v.rotation_euler = (R * math.cos(a), R * math.sin(a), 0), (0, 0, a)
            head = S.empty("h", parent=v)
            self.link("vb", body, head)
            self.link("vr", ring, head)
            # the flow meter: a dark window with a bar that grows with the drink
            self.box("mw", (0.1, 0.36, 0.62), (0.24, 0, 1.17), self.dark, 0.03, parent=head)
            bars = [self.box("mb", (0.03, 0.2, 0.5), (0.3, 0, 0.92), m, 0.005, parent=head) for m in lit]
            for b in bars:
                for q in b.data.vertices:
                    q.co.z += 0.25
            self.box("ck", (0.5, 0.34, 0.05), (-0.18, 0, Z + 1.24), self.dark, 0.01, parent=v)
            jet = self.rod(0.035, 1.0, (0, 0, 0), self.drink, v, seg=12)
            puffs = [S.sphere("pf", 0.09, self.puffm, segs=16) for _ in range(3)]
            for p in puffs:
                p.parent = v
            self.valves.append((v, head, bars, jet, puffs))

    def build_lines(self):
        c = self.plant
        self.stars = []
        for s in (-1, 1):
            x, y = s * SX, LY - RS
            self.lathe([(0, 0), (1.0, 0), (1.0, Z - 0.2), (0, Z - 0.2)], self.shell, c, (x, y, 0), 48)
            st = S.empty("star", loc=(x, y, 0), parent=c)
            for z, m in ((Z + 0.3, self.blue), (Z + 0.95, self.blue)):
                self.lathe([(0, z), (1.72, z), (1.72, z + 0.1), (0, z + 0.1)], m, st, seg=64)
                n = round(2 * math.pi * RS / P)
                for i in range(n):
                    a = 2 * math.pi * (i + 0.5) / n
                    self.box("to", (0.5, 0.2, 0.1), (1.85 * math.cos(a), 1.85 * math.sin(a), z + 0.05), self.yel if z < Z + 0.5 else m, 0.02, st, (0, 0, a))
            self.lathe([(0, Z), (0.3, Z), (0.3, Z + 2), (0, Z + 2)], self.steel, st, seg=32)
            self.stars.append(st)
            m = x + s * LINE / 2
            self.box("bl", (LINE + 1.5, 0.7, 0.16), (m - s * 0.75, LY, Z - 0.09), self.belt, 0.03, parent=c)
            for q in (-1, 1):
                self.box("bs", (LINE + 0.5, 0.07, 0.3), (m, LY + q * 0.4, Z - 0.14), self.steel, 0.02, parent=c)
                self.box("br", (LINE, 0.05, 0.05), (m, LY + q * 0.36, Z + 0.62), self.steel, 0.01, parent=c)
            for i in range(4):
                self.box("bg", (0.2, 0.7, Z - 0.2), (x + s * (1.5 + i * 3), LY, (Z - 0.2) / 2), self.dark, 0.03, parent=c)
        # capper over the second star wheel
        st = self.stars[1]
        self.lathe([(0, 3.9), (2.25, 3.9), (2.25, 5.2), (1.9, 5.5), (0, 5.5)], self.shell, st, seg=64)
        self.lathe([(2.26, 4.5), (2.28, 4.5), (2.28, 4.6), (2.26, 4.6)], self.cy, st, seg=64)
        n = round(2 * math.pi * RS / P)
        for i in range(n):
            a = 2 * math.pi * i / n
            self.rod(0.11, 0.75, (RS * math.cos(a), RS * math.sin(a), 3.56), self.steel, st, seg=20)
        self.count = int((2 * LINE + 2 * STAR + WHEEL) / P)
        self.bottles = [self.bottle(c) for _ in range(self.count)]

    def build_test(self):
        c = self.test
        self.big = []
        for n, x in enumerate((-1.75, 1.75)):
            root = S.empty("big", loc=(x, 4.0, 1.0), parent=c)
            root.scale = (2.6,) * 3
            self.lathe([(0, -0.38), (0.45, -0.38), (0.45, -0.03), (0.42, 0), (0, 0)], self.shell, root, seg=64)
            self.lathe([(0.451, -0.2), (0.46, -0.2), (0.46, -0.15), (0.451, -0.15)], self.red if n == 0 else self.cy, root, seg=64)
            b = self.bottle(root)
            jet = self.rod(0.03, 1.0, (0, 0, 0), self.drink, root, seg=16)
            head = S.empty("bh", parent=root)
            self.lathe([(0, 0), (0.13, 0), (0.17, 0.05), (0.17, 0.4), (0.09, 0.46), (0.09, 1.6), (0, 1.6)], self.steel, head, seg=32)
            if n:
                self.lathe([(0.171, 0.1), (0.19, 0.1), (0.19, 0.26), (0.171, 0.26)], self.rubber, head, seg=32)
            head.location = (0, 0, 1.44 if n else 1.95)
            self.big.append((b, jet))
        root = self.big[0][0]["root"]
        g = 2.399963
        self.froth = []                      # foam: (ball, height, angle, radius on the bottle, start)
        for i in range(150):
            if i < 60:
                z, r, start = 0.75 + 0.75 * i / 60, None, 0.25 + 0.55 * i / 60
            elif i < 90:
                z, r, start = 1.5 + 0.16 * ((i * 7) % 10) / 10, 0.13 * ((i * 3) % 10) / 10, 1.0 + 0.02 * (i - 60)
            else:
                z, r, start = 1.45 - 1.3 * (i - 90) / 60, -1, 1.45 + 1.5 * (i - 90) / 60
            o = S.sphere("fo", 0.045 + 0.018 * (i * 5 % 7) / 7, self.foam, segs=12)
            o.parent = root
            rr = radius(z) * 0.62 if r is None else (radius(z) + 0.02 if r < 0 else r)
            a = i * g if r is None or r >= 0 else -math.pi / 2 + 0.75 * math.sin(i * g)
            self.froth.append((o, z, a, rr, start))
        self.beads = []                      # a few small bubbles that stay in the calm bottle
        for i in range(16):
            o = S.sphere("be", 0.012, self.wht, segs=10)
            o.parent = self.big[1][0]["root"]
            self.beads.append((o, i * g, 0.05 + 0.055 * i, 0.235))

    # ------------------------------------------------------------ animation
    @staticmethod
    def level(q):
        return max(0.0, min(1.0, (q - POUR) / (SHUT - POUR)))

    def run(self, ts, shot):
        self.hide(self.plant, shot == "two")
        self.hide(self.test, shot != "two")
        if shot == "two":
            return self.run_test()
        s0 = (SPEED * ts) % P
        rot = A0 + (s0 - (LINE + STAR)) / R    # valve j stands over the bottle with the same place on the path
        self.wheel.rotation_euler = (0, 0, rot)
        for st, off in zip(self.stars, (math.pi / 2 + LINE / RS, math.radians(210) + (LINE + STAR + WHEEL) / RS)):
            st.rotation_euler = (0, 0, off - s0 / RS)
        above = shot == "top"
        for o in (self.lid, self.mast):
            self.hide(o, above)
        for i, b in enumerate(self.bottles):
            s = i * P + s0
            x, y, q = place(s)
            b["root"].location = (x, y, Z)
            done = s > LINE + STAR + WHEEL
            lv = 1.0 if done else self.level(q) if q is not None else 0.0
            b["drink"].data = self.levels[round(lv * LEVELS)]
            b["drink"].hide_render = lv <= 0
            b["gas"].hide_render = not (q is not None and GAS < q < VENT + 0.08)
            b["gas"].scale = (1, 1, 1) if q is None else (1, 1, max(0.05, min(1.0, (q - GAS) / 0.05)))
            b["cap"].hide_render = s < LINE + STAR + WHEEL + STAR * 0.5
        for j, (v, head, bars, jet, puffs) in enumerate(self.valves):
            a = (rot + 2 * math.pi * j / N - A0) % (2 * math.pi)
            q = a / (A1 - A0)
            down = kf(q, [(0.01, 0.0), (SEAL, 1.0), (0.96, 1.0), (0.995, 0.0)]) if q < 1 else 0.0
            head.location = (0, 0, Z + 1.72 - 0.26 * down)
            lv = self.level(q) if q < 1 else 0.0
            for b, on in zip(bars, (0 < lv < 1, lv >= 1)):
                b.hide_render, b.scale = not on, (1, 1, max(0.03, lv))
            if above:
                self.hide(head, True)
            top = Z + 0.04 + (FULL - 0.04) * lv
            jet.hide_render = not 0 < lv < 1
            jet.location, jet.scale = (0, 0, (top + Z + 1.5) / 2), (1, 1, Z + 1.5 - top)
            for k, p in enumerate(puffs):
                u = (q - VENT) / 0.09 * 1.6 - k * 0.3
                p.hide_render = not (q < 1 and 0 < u < 1)
                p.location, p.scale = (0.25 + 0.75 * u, 0, Z + 1.62 + 0.25 * u), (0.5 + 1.6 * u,) * 3

    def run_test(self):
        lt = self.lt
        for n, (b, jet) in enumerate(self.big):
            lv = S.ease(lt / 3.4) * 0.85 if n else min(0.5, lt / 2.4)
            b["drink"].data = self.levels[round(lv * LEVELS)]
            b["cap"].hide_render = True
            b["gas"].hide_render = n == 0
            top = 0.04 + (FULL - 0.04) * lv
            end = 1.46 if n else 1.95
            jet.location, jet.scale = (0, 0, (top + end) / 2), (1, 1, end - top)
            jet.hide_render = n == 0 and lt > 1.3
        for o, z, a, r, start in self.froth:
            g = S.ease((lt * 1.25 - start) / 0.4)
            o.hide_render = g <= 0
            o.location, o.scale = (r * math.cos(a), r * math.sin(a), z), (g,) * 3
        lv = 0.04 + (FULL - 0.04) * S.ease(lt / 3.4) * 0.85
        for o, a, z, r in self.beads:
            z = (z + 0.12 * lt) % 0.9
            o.hide_render = z > lv - 0.03
            o.location = (r * math.cos(a), r * math.sin(a), z + 0.03)

    def lamp_places(self, shot):
        if shot in ("seal", "fill", "meter", "vent", "valves"):
            return (-4, -7, 2.5), (5, -6, 3.5)
        if shot == "two":
            return (-6, -6, 5), (6, -5, 5)
        return (-6, -9, 7), (8, -6, 7)

    def view(self, shot, k, ts, t):
        def rim(a, r, z):
            a = math.radians(a)
            return C[0] + r * math.cos(a), C[1] + r * math.sin(a), z
        if shot == "line":
            return (-3.2 + 2.6 * k, -9.5 + 2.2 * k, 5.2 - 0.6 * k), (0.0, 4.0, 3.5), 34
        if shot == "seal":
            return rim(186 + 8 * k, 12.2, 4.0), rim(188 + 6 * k, 6.0, 3.3)
        if shot == "two":
            return (0.5 - 1.0 * k, -8.2 + 0.7 * k, 4.6), (0, 4.0, 3.6)
        if shot == "fill":
            return rim(238 + 14 * k, 12.0, 3.6), rim(240 + 12 * k, 6.0, 3.2)
        if shot == "meter":
            return rim(319 + 13 * k, 10.6, 4.3), rim(322 + 13 * k, 6.0, 3.8)
        if shot == "vent":
            return rim(352 + 8 * k, 11.4, 4.4), rim(358 + 6 * k, 6.0, 3.4)
        if shot == "top":
            return (-1.5 + 3.0 * k, -8.6 + 1.0 * k, 10.8), (0, 6.2, 1.6), 29
        if shot == "valves":
            return rim(262 + 10 * k, 11.6, 2.3), rim(272 + 10 * k, 6.0, 3.9)
        return self.nexo_view(shot, k, t)
