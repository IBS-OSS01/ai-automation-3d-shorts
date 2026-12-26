"""The channel's visual rules as data (Sandeep 2026-12-23). agent/scene3d.py builds its materials from these
values, and tools/qa_gate.py checks them before every upload, so the two can never drift apart.
"""

# Floating display boards: flat, unlit face. No reflections or glare over the text.
BOARD = {"shader": "emission", "roughness": 1.0, "specular": 0.0, "clearcoat": 0.0, "bg_hex": "#0B0F19"}
BOARD_TEXT_HEX = ["#FFFFFF", "#FFD60A", "#00E5FF"]
# Sandeep 2026-12-26: every word-by-word caption sits in a dark see-through rounded pill,
# so it stays sharp over bright objects (tablets, paper, white UI screens)
CAPTION_PILL = {"rgba": (11 / 255, 15 / 255, 25 / 255, 0.78), "radius": 28, "pad_x": 30, "pad_y": 22}

# Nexo's body, head and outfit: satin finish, no clearcoat, so there is no blown-out spot on the head.
NEXO = {"roughness": 0.65, "clearcoat": 0.0}

# Dark studio walls and world, with cyan / blue rim light.
STUDIO_HEX = "#0F172A"

# 2D overlays drawn over the video (agent/overlays.py, agent/scenes2d.py): background -> text colours.
OVERLAY_PAIRS = [("#0B0F19", "#FFFFFF"), ("#0B0F19", "#FFD60A"), ("#0B0F19", "#00E5FF"), ("#111827", "#FFFFFF")]


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def linear(h):
    """sRGB hex -> linear RGB, which is what Blender colour sockets take."""
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in hex_rgb(h))


def luminance(h):
    r, g, b = linear(h)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)
