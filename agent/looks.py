"""A different look for every Short: colours, studio set, robot outfit, camera move and music.

pick_look(seed) is deterministic, so all 8 render machines build the same scene for one video.
"""
import random

THEMES = {
    "neon": dict(a1=(0.15, 0.85, 1.0), a2=(1.0, 0.2, 0.6), a3=(0.45, 0.25, 1.0), world=(0.03, 0.01, 0.07),
                 wall=((0.35, 0.05, 0.45), (0.01, 0.005, 0.04)), card=((0.16, 0.05, 0.55), (0.01, 0.18, 0.5)),
                 hook=(0.55, 0.04, 0.32), badge=(0.12, 0.03, 0.35)),
    "ocean": dict(a1=(0.1, 0.95, 0.8), a2=(1.0, 0.55, 0.15), a3=(0.1, 0.45, 1.0), world=(0.0, 0.02, 0.06),
                  wall=((0.02, 0.2, 0.4), (0.0, 0.01, 0.04)), card=((0.0, 0.25, 0.45), (0.0, 0.08, 0.3)),
                  hook=(0.0, 0.35, 0.55), badge=(0.6, 0.25, 0.02)),
    "sunset": dict(a1=(1.0, 0.75, 0.2), a2=(1.0, 0.25, 0.35), a3=(0.7, 0.2, 0.9), world=(0.06, 0.01, 0.03),
                   wall=((0.55, 0.12, 0.2), (0.03, 0.0, 0.03)), card=((0.45, 0.06, 0.2), (0.25, 0.04, 0.4)),
                   hook=(0.6, 0.18, 0.05), badge=(0.3, 0.02, 0.15)),
    "matrix": dict(a1=(0.2, 1.0, 0.35), a2=(0.85, 1.0, 0.2), a3=(0.05, 0.6, 0.4), world=(0.0, 0.02, 0.01),
                   wall=((0.02, 0.18, 0.08), (0.0, 0.01, 0.0)), card=((0.02, 0.2, 0.1), (0.0, 0.08, 0.06)),
                   hook=(0.03, 0.3, 0.12), badge=(0.02, 0.15, 0.05)),
    "ice": dict(a1=(0.55, 0.9, 1.0), a2=(0.75, 0.6, 1.0), a3=(1.0, 1.0, 1.0), world=(0.03, 0.05, 0.09),
                wall=((0.2, 0.32, 0.5), (0.02, 0.03, 0.07)), card=((0.08, 0.2, 0.42), (0.15, 0.12, 0.4)),
                hook=(0.12, 0.25, 0.5), badge=(0.25, 0.15, 0.55)),
    "gold": dict(a1=(1.0, 0.78, 0.25), a2=(0.25, 0.75, 1.0), a3=(1.0, 0.5, 0.1), world=(0.02, 0.02, 0.05),
                 wall=((0.25, 0.15, 0.04), (0.01, 0.01, 0.03)), card=((0.06, 0.08, 0.25), (0.02, 0.03, 0.12)),
                 hook=(0.4, 0.25, 0.02), badge=(0.05, 0.06, 0.25)),
    "candy": dict(a1=(1.0, 0.45, 0.8), a2=(0.35, 0.9, 1.0), a3=(1.0, 0.9, 0.3), world=(0.05, 0.02, 0.06),
                  wall=((0.45, 0.15, 0.45), (0.04, 0.01, 0.06)), card=((0.5, 0.1, 0.4), (0.15, 0.1, 0.5)),
                  hook=(0.15, 0.35, 0.6), badge=(0.45, 0.08, 0.3)),
}
# Sandeep 2026-12-23: always the dark studio (#0F172A) with cyan rim light, no beige rooms or white windows.
# Videos still differ by set pieces, floor, camera move, outfit, music and robot position.
ENVS = ["studio"]
SETS = ["rings", "pillars", "arches", "orbits", "screens"]
BITS = ["cube", "sphere", "ico", "torus"]
OUTFITS = ["none", "headphones", "bowtie", "cap", "scarf"]
BODIES = [(0.92, 0.94, 0.98), (0.18, 0.19, 0.24), (0.98, 0.86, 0.7), (0.75, 0.88, 1.0), (1.0, 0.8, 0.88)]
FLOORS = ["grid", "dots", "rings", "lines"]
CAMERAS = ["drift", "orbit_left", "orbit_right", "low", "crane"]
CHORDS = [
    [(220.0, 277.18, 329.63), (196.0, 246.94, 293.66), (174.61, 220.0, 261.63), (196.0, 246.94, 329.63)],
    [(261.63, 329.63, 392.0), (220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (196.0, 246.94, 293.66)],
    [(293.66, 349.23, 440.0), (233.08, 293.66, 349.23), (261.63, 329.63, 392.0), (220.0, 277.18, 329.63)],
    [(196.0, 246.94, 293.66), (164.81, 196.0, 246.94), (130.81, 164.81, 196.0), (146.83, 185.0, 220.0)],
    [(246.94, 311.13, 369.99), (207.65, 246.94, 311.13), (185.0, 233.08, 277.18), (220.0, 277.18, 329.63)],
]


def pick_look(seed, recent=()):
    """recent: looks used lately (list of dicts); avoid repeating the same theme or set back to back."""
    r = random.Random(seed)
    used_themes = [x.get("theme") for x in recent[-4:]]
    used_sets = [x.get("set") for x in recent[-2:]]
    theme = r.choice([t for t in THEMES if t not in used_themes] or list(THEMES))
    used_envs = [x.get("env") for x in recent[-2:]]
    return {
        "seed": seed,
        "env": r.choice([e for e in ENVS if e not in used_envs] or ENVS),
        "theme": theme,
        "set": r.choice([s for s in SETS if s not in used_sets] or SETS),
        "bits": r.choice(BITS),
        "outfit": r.choice(OUTFITS),
        "body": list(r.choice(BODIES)),
        "floor": r.choice(FLOORS),
        "camera": r.choice(CAMERAS),
        "chords": r.randrange(len(CHORDS)),
        "beat": round(r.uniform(0.42, 0.6), 3),
        "robot_x": round(r.choice([-0.6, 0.0, 0.0, 0.6]), 2),
    }


def colors(look):
    return THEMES[look["theme"]]
