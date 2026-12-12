"""Generate the Type 98 officer's sword (shin-gunto) item models, textures and preview.

Run: python -I beatjapgun/tools/officer_sword_assets.py
Writes the two item models, their material page, _lang_fragment.json entries and
_preview/ab_katana.png (side, 45 degree and inventory views plus a size line-up).
"""

import json
import math
import random
import zipfile
from pathlib import Path
from runpy import run_path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


TOOLS = Path(__file__).resolve().parent
WORKTREE = TOOLS.parents[1]
PROPS = run_path(str(TOOLS / "props_assets.py"))
ARMORY = PROPS["ARMORY"]
ASSETS = ARMORY["ASSETS"]
RESOURCES = ASSETS.parents[1]
put = ARMORY["put"]
CLIENT_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
PAGE = "officer_sword_materials"
VARIANTS = "officer_sword_variants"
TASSEL_TILES = ("cord", "knot", "fusa")
METAL_TILES = ("brass", "brass_dark", "tsuba_face", "habaki", "saya_metal", "menuki", "ring")
LAYERS = {
    "tassel": ("sword_tassel", ("company", "general")),
    "metal": ("material_tier", ("gold", "diamond", "netherite", "star")),
}
TILES = ("jigane", "hamon", "mune", "kissaki",
         "brass", "brass_dark", "tsuba_face", "habaki",
         "tsuka", "saya", "saya_metal", "menuki",
         "cord", "fusa", "knot", "ring")
NAMES = {
    "type98_officer_sword": ("九八式军官刀", "Type 98 Officer's Sword"),
    "type98_officer_sword_sheathed": ("九八式军官刀（入鞘）", "Type 98 Officer's Sword (Sheathed)"),
}


# ---------------------------------------------------------------- textures

def rgb(value):
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


BRASS = {k: rgb(v) for k, v in dict(d="#6b4f1f", s="#8c6a2a", b="#b08a3c", l="#cda851", h="#e6c873").items()}
STEEL = {k: rgb(v) for k, v in dict(spine="#5d666c", mune="#6f797f", mune_l="#8a9499", ji_s="#929ba0",
                                       ji="#a5adb1", ji_l="#b1b8bb", ji_h="#bac1c3", nie="#f3f6f4",
                                       ha="#d5dcdb", ha_l="#e4e9e7", edge="#aab3b5").items()}
SAYA = {k: rgb(v) for k, v in dict(d="#3d3625", s="#564c32", b="#6e6240", l="#857852", h="#9c8f64").items()}
FITTING = {k: rgb(v) for k, v in dict(d="#2c291d", s="#423e2b", b="#555038", l="#746e4d", h="#a29a72").items()}
SILK = {k: rgb(v) for k, v in dict(red="#a8342a", red_l="#c44d39", red_d="#6e1c16",
                                     brown="#6d4527", brown_l="#87582f", brown_d="#46291a").items()}
ITO = {k: rgb(v) for k, v in dict(d="#3a2615", b="#5b3c23", l="#785131", h="#946a3f").items()}
SAME = {k: rgb(v) for k, v in dict(b="#e5ddc5", dot="#cec3a4", s="#bdb08e").items()}
CLEAR = (0, 0, 0, 0)


def grid(fill):
    return [[fill] * 16 for _ in range(16)]


def paint_jigane():
    cols = ["ji_s", "ji_s", "ji", "ji", "ji", "ji_l", "ji", "ji", "ji", "ji", "ji_l", "ji", "ji", "ji", "ji_h", "ji_h"]
    return [[STEEL[cols[c]] for c in range(16)] for _ in range(16)]


def hamon_line(row):
    # A gentle notare wave, two crests per tile so each blade segment shows a rhythm.
    return 5 + round(2 * math.sin(2 * math.pi * (row + .5) / 8))


def paint_hamon():
    g = grid(STEEL["ha"])
    for r in range(16):
        line = hamon_line(r)
        for c in range(16):
            if c < line:
                g[r][c] = STEEL["ji_s"] if c == line - 1 else STEEL["ji"]
            elif c == line:
                g[r][c] = STEEL["nie"]
            elif c == 14:
                g[r][c] = STEEL["ha_l"]
            elif c == 15:
                g[r][c] = STEEL["edge"]
    return g


def paint_mune():
    cols = ["spine"] + ["mune"] * 6 + ["mune_l", "mune_l"] + ["mune"] * 6 + ["spine"]
    return [[STEEL[cols[c]] for c in range(16)] for _ in range(16)]


def paint_kissaki():
    # Column 0 is the spine and the tip is the top row. The fukura bulges toward the edge.
    g = grid(CLEAR)
    for r in range(16):
        edge = min(15, round(15.4 * ((r + .7) / 16) ** .55))
        for c in range(edge + 1):
            gap = edge - c
            if c <= 2 and gap >= 2:
                color = STEEL["mune_l"] if c == 1 else STEEL["mune"]
            elif gap == 0:
                color = STEEL["edge"]
            elif gap == 1:
                color = STEEL["ha_l"]
            elif gap <= 4:
                color = STEEL["ha"]
            elif gap == 5:
                color = STEEL["nie"]
            else:
                color = STEEL["ji"]
            g[r][c] = color
    for c in range(3, 16):
        if g[15][c][3]:
            g[15][c] = STEEL["ji_h"] if g[15][c] == STEEL["ji"] else g[15][c]
    return g


def paint_metal(palette, rng, base="b"):
    g = grid(palette[base])
    for c in range(16):
        g[0][c] = palette["h"]
        g[1][c] = palette["l"]
        g[14][c] = palette["s"]
        g[15][c] = palette["d"] if base == "b" else palette["s"]
    for r in range(2, 14):
        g[r][0] = palette["l"]
        g[r][15] = palette["s"]
    for _ in range(9):
        r, c = rng.randrange(3, 13), rng.randrange(2, 14)
        g[r][c] = palette[rng.choice("ls")]
    return g


def paint_brass_dark():
    g = grid(BRASS["s"])
    for c in range(16):
        g[0][c] = BRASS["l"]
        g[15][c] = BRASS["d"]
    return g


def paint_tsuba_face():
    g = paint_metal(BRASS, random.Random("tsuba"))
    for r in range(16):
        g[r][0] = g[r][15] = BRASS["s"]
    for x0, y0 in ((2, 3), (11, 3), (2, 11), (11, 11)):
        for dx in range(3):
            g[y0][x0 + dx] = BRASS["d"]
            g[y0 + 1][x0 + dx] = BRASS["h"] if dx else BRASS["d"]
    return g


def paint_habaki():
    palette = {k: rgb(v) for k, v in dict(d="#6e421c", s="#8a5626", b="#b6793a", l="#d89c55", h="#efc07a").items()}
    g = grid(palette["b"])
    for r in range(16):
        for c in range(16):
            if (c + r) % 5 == 0:
                g[r][c] = palette["s"]
            elif (c + r) % 5 == 1:
                g[r][c] = palette["l"]
    for c in range(16):
        g[0][c] = palette["h"]
        g[15][c] = palette["d"]
    return g


def paint_tsuka():
    def window(c, r):
        dx = abs(c - 7.5)
        return dx + r + .5 <= 5 or dx + 15.5 - r <= 5

    g = grid(ITO["b"])
    for r in range(16):
        for c in range(16):
            if window(c, r):
                g[r][c] = SAME["dot"] if (c * 3 + r * 5) % 7 == 0 else SAME["b"]
                continue
            near = any(0 <= c + dx < 16 and 0 <= r + dy < 16 and window(c + dx, r + dy)
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            over = (c < 8) == (r < 8)
            if near:
                g[r][c] = ITO["d"]
            elif over:
                g[r][c] = ITO["h"] if (c - r) % 3 == 0 else ITO["l"]
            else:
                g[r][c] = ITO["d"] if (c + r) % 3 == 0 else ITO["b"]
    # The over strand casts a short shadow on the under strand at the crossing.
    for r in range(5, 11):
        for c in range(16):
            if not ((c < 8) == (r < 8)) and not window(c, r):
                side = c + (1 if c < 8 else -1)
                if 0 <= side < 16 and (side < 8) == (r < 8):
                    g[r][c] = ITO["d"]
    return g


def paint_saya():
    cols = "dsbblhhlbbbbsssd"
    return [[SAYA[cols[c]] for c in range(16)] for _ in range(16)]


def paint_fitting():
    g = grid(FITTING["b"])
    for c in range(16):
        g[0][c] = FITTING["h"]
        g[1][c] = FITTING["l"]
        g[14][c] = FITTING["s"]
        g[15][c] = FITTING["d"]
    for r in range(2, 14):
        g[r][0] = FITTING["l"]
        g[r][15] = FITTING["s"]
    return g


def paint_menuki():
    g = grid(BRASS["s"])
    for r in range(16):
        for c in range(16):
            x, y = c - 7.5, r - 7.5
            radius = math.hypot(x, y)
            angle = math.atan2(y, x) + math.pi / 2
            petal = 6.6 * (.72 + .28 * math.cos(5 * angle))
            notch = abs(math.sin(2.5 * angle)) < .16 and radius > 4.6
            if radius < 1.6:
                g[r][c] = BRASS["d"]
            elif radius < petal and not notch:
                g[r][c] = BRASS["h"] if y < -1 and radius < petal - 1.4 else BRASS["l"]
                if radius > petal - 1.1:
                    g[r][c] = BRASS["b"]
    return g


def paint_cord():
    order = ("red", "red", "red_d", "brown", "brown_l", "brown_d")
    return [[SILK[order[(c + r) % 6]] for c in range(16)] for r in range(16)]


def paint_fusa():
    g = grid(CLEAR)
    strands = ("brown", "brown_l", "red", "red_l")
    for r in range(16):
        for c in range(16):
            color = SILK[strands[c % 4]]
            if r < 2:
                color = SILK["brown_d"] if c % 4 < 2 else SILK["red_d"]
            elif r >= 13:
                color = SILK["brown_d"] if c % 4 < 2 else SILK["red_d"]
            g[r][c] = color
        if r == 15:
            for c in range(16):
                if c % 3 == 1:
                    g[r][c] = CLEAR
    return g


def paint_knot():
    g = grid(SILK["red"])
    for r in range(16):
        for c in range(16):
            g[r][c] = (SILK["red_l"], SILK["red"], SILK["red"], SILK["red_d"])[r % 4]
        g[r][0] = g[r][15] = SILK["red_d"]
    return g


def paint_ring():
    g = grid(STEEL["mune"])
    for c in range(16):
        g[0][c] = g[1][c] = STEEL["ji_h"]
        g[15][c] = STEEL["spine"]
    return g


PAINTERS = {
    "jigane": paint_jigane, "hamon": paint_hamon, "mune": paint_mune, "kissaki": paint_kissaki,
    "brass": lambda: paint_metal(BRASS, random.Random("brass")), "brass_dark": paint_brass_dark,
    "tsuba_face": paint_tsuba_face, "habaki": paint_habaki, "tsuka": paint_tsuka, "saya": paint_saya,
    "saya_metal": paint_fitting, "menuki": paint_menuki, "cord": paint_cord, "fusa": paint_fusa,
    "knot": paint_knot, "ring": paint_ring,
}


def material_page():
    page = Image.new("RGBA", (64, 64))
    for index, name in enumerate(TILES):
        tile = PAINTERS[name]()
        x0, y0 = index % 4 * 16, index // 4 * 16
        for r, row in enumerate(tile):
            for c, color in enumerate(row):
                page.putpixel((x0 + c, y0 + r), color)
    return page


# ---------------------------------------------------------------- geometry

SIDES = ("north", "south", "east", "west", "up", "down")


def uv(tile, cols=(0, 16), rows=(0, 16), mirror=False):
    index = TILES.index(tile)
    u, v = index % 4 * 4, index // 4 * 4
    u0, u1 = u + cols[0] / 4, u + cols[1] / 4
    if mirror:
        u0, u1 = u1, u0
    return [u0, v + rows[0] / 4, u1, v + rows[1] / 4]


def cube(start, end, tile, *, angle=0, origin=None, omit=(), faces=None, mirror=True):
    """One cuboid. The north face mirrors its tile so asymmetric patterns match the south face."""
    faces = faces or {}
    out = {}
    for side in SIDES:
        if side in omit:
            continue
        spec = faces.get(side, tile)
        if isinstance(spec, str):
            spec = {"tile": spec}
        key = spec["tile"]
        layer = "tassel" if key in TASSEL_TILES else "metal" if key in METAL_TILES else "sword"
        out[side] = {"uv": uv(spec["tile"], spec.get("cols", (0, 16)), spec.get("rows", (0, 16)),
                              mirror and side == "north"),
                     "texture": "#" + layer}
    element = {"from": [round(v, 4) for v in start], "to": [round(v, 4) for v in end], "faces": out}
    if angle:
        element["rotation"] = {"origin": [round(v, 4) for v in origin], "axis": "z", "angle": round(angle, 3)}
    return element


# Blade centre line: (length, z-rotation). Positive angles lean toward the spine (-X),
# so the edge (+X) sits on the convex side like a real katana.
SEGMENTS = ((3.25, 0.0), (3.1, .9), (3.05, 2.0), (3.0, 3.2), (2.95, 4.5), (2.9, 5.9))
TIP = (1.95, 7.1)
BLADE_BASE = 11.2


def centre_line():
    x, y = 8.0, BLADE_BASE
    for length, angle in SEGMENTS + (TIP,):
        yield x, y, length, angle
        x -= length * math.sin(math.radians(angle))
        y += length * math.cos(math.radians(angle))


def hilt():
    parts = [
        # Sarute loop and the helmet-shaped pommel cap.
        cube([7.55, 1.02, 7.84], [8.45, 1.22, 8.16], "brass"),
        cube([7.55, 1.2, 7.84], [7.77, 1.75, 8.16], "brass_dark"),
        cube([8.23, 1.2, 7.84], [8.45, 1.75, 8.16], "brass_dark"),
        cube([7.25, 1.72, 7.42], [8.75, 1.98, 8.58], "brass_dark"),
        cube([7.05, 1.98, 7.24], [8.95, 2.95, 8.76], "brass"),
    ]
    for k in range(4):
        y0 = 2.95 + k * 1.77
        parts.append(cube([7.17, y0, 7.32], [8.83, y0 + 1.77, 8.68], "tsuka"))
    middle = 2.95 + 2 * 1.77
    parts += [
        cube([7.6, middle - .4, 7.27], [8.4, middle + .4, 8.73], "brass",
             faces={"north": "menuki", "south": "menuki"}),
        cube([7.06, 10.03, 7.22], [8.94, 10.5, 8.78], "brass"),
        cube([7.0, 10.5, 7.16], [9.0, 10.62, 8.84], "brass_dark"),
        # Quince-shaped (mokko) tsuba: two crossing plates give the lobed outline.
        cube([6.3, 10.62, 6.94], [9.7, 11.08, 9.06], "brass",
             faces={"up": "tsuba_face", "down": "tsuba_face"}),
        cube([6.66, 10.65, 6.58], [9.34, 11.05, 9.42], "brass"),
        cube([7.02, 11.08, 7.18], [8.98, 11.2, 8.82], "brass_dark"),
    ]
    # Field-grade tassel (brown and red). It leans toward the edge so it hangs down in hand and in the GUI.
    pivot = dict(angle=36, origin=[8, 1.1, 8])
    parts += [
        cube([7.56, -.05, 7.86], [7.86, 1.15, 8.14], "cord", **pivot),
        cube([8.14, -.05, 7.86], [8.44, 1.15, 8.14], "cord", **pivot),
        cube([7.42, -.65, 7.48], [8.58, .05, 8.52], "knot", **pivot),
        cube([7.38, -2.85, 7.44], [8.62, -.6, 8.56], "fusa", omit=("down",), **pivot),
        cube([7.28, -2.9, 7.34], [8.72, -1.85, 8.66], "fusa", omit=("down",), **pivot),
    ]
    return parts


def type98_officer_sword():
    parts = hilt()
    parts.append(cube([7.18, 11.15, 7.62], [8.82, 12.05, 8.38], "habaki"))
    line = list(centre_line())
    for index, (x, y, length, angle) in enumerate(line[:-1]):
        width = 1.42 - .045 * index
        overlap = .06 if index else 0
        jitter = .006 * (index % 2)
        spine, ridge = x - width / 2, x - width / 2 + .24
        shinogi, edge = ridge + .38 * width, x + width / 2
        rot = dict(angle=angle, origin=[x, y, 8])
        for x0, x1, depth, tile, extra in (
            (spine, ridge, .38, "mune", {}),
            (ridge, shinogi, .44, "jigane", {}),
            (shinogi, edge, .30, "hamon", {"east": {"tile": "hamon", "cols": (14, 16)}}),
        ):
            depth += jitter
            parts.append(cube([x0, y - overlap, 8 - depth / 2], [x1, y + length, 8 + depth / 2],
                              tile, faces=extra, **rot))
    x, y, length, angle = line[-1]
    width = 1.42 - .045 * (len(line) - 2)
    parts.append(cube([x - width / 2, y - .05, 7.83], [x + width / 2, y + length, 8.17], "kissaki",
                      omit=("east", "up", "down"),
                      faces={"west": {"tile": "kissaki", "cols": (0, 2), "rows": (4, 16)}},
                      angle=angle, origin=[x, y, 8]))
    return parts


def type98_officer_sword_sheathed():
    parts = hilt()
    line = list(centre_line())
    for index, (x, y, length, angle) in enumerate(line):
        last = index == len(line) - 1
        width = 1.86 - .035 * index
        depth = 1.16 - .022 * index + .006 * (index % 2)
        overlap = .06 if index else 0
        length = 2.3 if last else length
        rot = dict(angle=angle, origin=[x, y, 8])
        parts.append(cube([x - width / 2, y - overlap, 8 - depth / 2],
                          [x + width / 2, y + length, 8 + depth / 2], "saya", **rot))
        if index == 0:
            for y0, y1 in ((y, y + .75), (y + 2.05, y + 2.72)):
                parts.append(cube([x - width / 2 - .1, y0, 8 - depth / 2 - .09],
                                  [x + width / 2 + .1, y1, 8 + depth / 2 + .09], "saya_metal"))
            # Single hanger (Type 98): lug and ring on the spine side.
            side = x - width / 2
            parts += [
                cube([side - .42, y + 2.12, 7.82], [side, y + 2.65, 8.18], "saya_metal"),
                cube([side - 1.22, y + 1.85, 7.85], [side - .97, y + 2.95, 8.15], "ring"),
                cube([side - 1.22, y + 2.72, 7.85], [side - .35, y + 2.95, 8.15], "ring"),
                cube([side - 1.22, y + 1.85, 7.85], [side - .35, y + 2.08, 8.15], "ring"),
            ]
        if last:
            parts += [
                cube([x - width / 2 - .07, y + 1.15, 8 - depth / 2 - .06],
                     [x + width / 2 + .07, y + length, 8 + depth / 2 + .06], "saya_metal", **rot),
                cube([x - width / 2 + .25, y + length, 8 - depth / 2 + .16],
                     [x + width / 2 - .25, y + length + .25, 8 + depth / 2 - .16], "saya_metal", **rot),
            ]
    return parts


BUILDS = (type98_officer_sword, type98_officer_sword_sheathed)

# Inventory sprites. Like the vanilla trident and spyglass, the GUI shows a flat 16 px
# sprite while hands, item frames and the ground keep the 3D model. A 30-unit blade is
# only about one GUI pixel wide when the model itself is shrunk into a slot.
SPRITE_COLORS = {
    "a": "#3b4247", "c": "#16191b", "m": "#9aa3a8", "h": "#dfe6e6", "w": "#ffffff",
    "t": "#b08a3c", "T": "#e6c873", "u": "#6b4f1f", "k": "#2a1d0c", "p": "#c88a45",
    "i": "#5b3c23", "j": "#946a3f", "s": "#e5ddc5", "r": "#a8342a", "R": "#d0573f",
    "f": "#3d3625", "g": "#6e6240", "G": "#8f8257", "e": "#a29a72",
}
HILT_ROWS = (
    "..kk............",
    "..kTk...........",
    "...kTt..........",
    "...kiTtuk.......",
    "..kjsjkk........",
    ".ksjsk..........",
    "kTtjk...........",
    "RkTk............",
    "rR..............",
)
SPRITES = {
    "type98_officer_sword": (
        ".............ac.",
        "............ahc.",
        "............amhc",
        "...........amhc.",
        "..........amhc..",
        ".........amwc...",
        "........amhc....",
        ".......amhc.....",
        "......pphc......",
        "......pkc.......",
    ),
    "type98_officer_sword_sheathed": (
        ".............ff.",
        "............feef",
        "............fGgf",
        "...........fGgf.",
        "..........fGgf..",
        ".........fGgf...",
        "........feef....",
        ".......fGgf.....",
        "......feef......",
        "......fef.......",
    ),
}


def sprite_image(name):
    rows = list(SPRITES[name])
    hilt = list(HILT_ROWS)
    image = Image.new("RGBA", (16, 16))
    # Rows 7-9 of the blade overlap the top of the hilt block; the hilt wins where both paint.
    layers = [(0, rows), (7, hilt)]
    for top, block in layers:
        for dy, row in enumerate(block):
            assert len(row) == 16, (name, top + dy, row)
            for x, key in enumerate(row):
                if key != ".":
                    image.putpixel((x, top + dy), rgb(SPRITE_COLORS[key]))
    return image


def write_layer(name, state, layer, elements):
    folder = ASSETS / "models/item" / VARIANTS
    parent = f"{layer}_{state}"
    put(folder / f"{parent}.json", {"parent": f"beatjapgun:item/{name}", "elements": elements})
    component, values = LAYERS[layer]
    held, icons = [], []
    for value in values:
        patch = f"{layer}_{value}"
        model = f"{patch}_{state}"
        put(folder / f"{model}.json", {
            "parent": f"beatjapgun:item/{VARIANTS}/{parent}",
            "textures": {layer: f"beatjapgun:item/{VARIANTS}/{patch}"},
        })
        held.append({"when": value, "model": ARMORY["item_model"](f"{VARIANTS}/{model}")})
        # The two transparent sprites sit in front of the original 16px icon.
        sprite = patch if layer == "tassel" else model
        put(folder / f"icon_{model}.json", {
            "parent": "minecraft:item/generated",
            "textures": {"particle": f"beatjapgun:item/{name}", "layer0": f"beatjapgun:item/{VARIANTS}/icon_{sprite}"},
            "display": {"gui": {"translation": [0, 0, 1 if layer == "tassel" else 2]}},
        })
        icons.append({"when": value, "model": ARMORY["item_model"](f"{VARIANTS}/icon_{model}")})
    select = {"type": "minecraft:select", "property": "minecraft:component", "component": f"beatjapgun:{component}"}
    return ({**select, "cases": held, "fallback": ARMORY["item_model"](f"{VARIANTS}/{parent}")},
            {**select, "cases": icons, "fallback": ARMORY["EMPTY_MODEL"]})


def write_models():
    for build in BUILDS:
        name = build.__name__
        state = "sheathed" if name.endswith("_sheathed") else "drawn"
        elements = build()
        parts = {key: [] for key in ("sword", *LAYERS)}
        for element in elements:
            for corner in (element["from"], element["to"]):
                assert all(-16 <= v <= 32 for v in corner), (name, corner)
            # Keep each cuboid in exactly one layer, with the full sword's transforms.
            slot, = {face["texture"][1:] for face in element["faces"].values()}
            parts[slot].append(element)
        put(ASSETS / f"models/item/{name}.json", {
            "textures": {"particle": "#sword", "sword": f"beatjapgun:item/{PAGE}", "tassel": "#sword", "metal": "#sword"},
            "display": PROPS["display"](elements, True),
            "elements": parts["sword"],
        })
        put(ASSETS / f"models/item/{name}_icon.json",
            {"parent": "minecraft:item/generated", "textures": {"layer0": f"beatjapgun:item/{name}"}})
        held = [ARMORY["item_model"](name)]
        icons = [ARMORY["item_model"](name + "_icon")]
        for layer in LAYERS:
            part, icon = write_layer(name, state, layer, parts[layer])
            held.append(part)
            icons.append(icon)
        put(ASSETS / f"items/{name}.json", {"model": {
            "type": "minecraft:select",
            "property": "minecraft:display_context",
            "cases": [{"when": ["gui"],
                       "model": {"type": "minecraft:composite", "models": icons}}],
            "fallback": {"type": "minecraft:composite", "models": held},
        }})


def write_assets():
    write_models()
    folder = ASSETS / "textures/item"
    folder.mkdir(parents=True, exist_ok=True)
    material_page().save(folder / f"{PAGE}.png")
    for name in NAMES:
        sprite_image(name).save(folder / f"{name}.png")
    path = WORKTREE / "_lang_fragment.json"
    lang = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    for index, language in enumerate(("zh_cn", "en_us")):
        bucket = lang.setdefault(language, {})
        for name, labels in NAMES.items():
            bucket[f"item.beatjapgun.{name}"] = labels[index]
    path.write_text(json.dumps(lang, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


# ---------------------------------------------------------------- preview renderer

FACE_VERTS = {
    "north": ((1, 1, 0), (0, 1, 0), (1, 0, 0)), "south": ((0, 1, 1), (1, 1, 1), (0, 0, 1)),
    "west": ((0, 1, 0), (0, 1, 1), (0, 0, 0)), "east": ((1, 1, 1), (1, 1, 0), (1, 0, 1)),
    "up": ((0, 1, 0), (1, 1, 0), (0, 1, 1)), "down": ((0, 0, 1), (1, 0, 1), (0, 0, 0)),
}
_IMAGES = {}


def load_texture(identifier):
    if identifier not in _IMAGES:
        namespace, path = identifier.split(":", 1) if ":" in identifier else ("minecraft", identifier)
        if namespace == "minecraft":
            with zipfile.ZipFile(CLIENT_JAR) as jar:
                with jar.open(f"assets/minecraft/textures/{path}.png") as handle:
                    image = Image.open(handle).convert("RGBA")
        else:
            image = Image.open(RESOURCES / f"assets/{namespace}/textures/{path}.png").convert("RGBA")
        _IMAGES[identifier] = np.asarray(image).astype(np.float32)
    return _IMAGES[identifier]


def crop(image, face_uv):
    h, w = image.shape[:2]
    u0, v0, u1, v1 = face_uv
    x0, x1 = sorted((u0 * w / 16, u1 * w / 16))
    y0, y1 = sorted((v0 * h / 16, v1 * h / 16))
    x0, y0 = int(math.floor(x0 + 1e-6)), int(math.floor(y0 + 1e-6))
    x1, y1 = max(x0 + 1, int(math.ceil(x1 - 1e-6))), max(y0 + 1, int(math.ceil(y1 - 1e-6)))
    tile = image[y0:y1, x0:x1]
    if u1 < u0:
        tile = tile[:, ::-1]
    if v1 < v0:
        tile = tile[::-1]
    return tile


def rotate_element(point, rotation):
    axis = "xyz".index(rotation["axis"])
    a, b = (axis + 1) % 3, (axis + 2) % 3
    angle = math.radians(rotation["angle"])
    c, s = math.cos(angle), math.sin(angle)
    origin = rotation["origin"]
    out = list(point)
    da, db = point[a] - origin[a], point[b] - origin[b]
    out[a] = origin[a] + da * c - db * s
    out[b] = origin[b] + da * s + db * c
    return out


def model_faces(model):
    """Yield (three corners in model units, texture tile) for each face of a loaded model."""
    for element in model["elements"]:
        lo, hi = element["from"], element["to"]
        for side, face in element["faces"].items():
            corners = []
            for pick in FACE_VERTS[side]:
                point = [hi[i] if pick[i] else lo[i] for i in range(3)]
                if "rotation" in element:
                    point = rotate_element(point, element["rotation"])
                corners.append(point)
            texture = face["texture"]
            while texture.startswith("#"):
                texture = model["textures"][texture[1:]]
            tile = crop(load_texture(texture), face.get("uv", [0, 0, 16, 16]))
            yield corners, tile


def read_item_model(name, namespace="beatjapgun"):
    model = json.loads((RESOURCES / f"assets/{namespace}/models/item/{name}.json").read_text(encoding="utf-8"))
    if name in NAMES:
        state = "sheathed" if name.endswith("_sheathed") else "drawn"
        for layer in LAYERS:
            model["elements"].extend(read_item_model(f"{VARIANTS}/{layer}_{state}")["elements"])
    return model


def rot_x(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_y(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_z(deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


LIGHT_A = np.array([-.38, .80, .46]) / np.linalg.norm([-.38, .80, .46])
LIGHT_B = np.array([.55, .15, .82]) / np.linalg.norm([.55, .15, .82])


def view_quads(faces, matrix, offset=(0, 0, 0), scale=1.0):
    """Transform faces to a right-handed view space (x right, y up, z toward the viewer)."""
    quads = []
    for corners, tile in faces:
        points = [matrix @ ((np.array(p, float) - 8) * scale) + offset for p in corners]
        normal = np.cross(points[2] - points[0], points[1] - points[0])
        length = np.linalg.norm(normal)
        if length < 1e-9 or normal[2] / length <= 1e-4:
            continue
        normal /= length
        light = min(1.0, .46 + .52 * max(0, normal @ LIGHT_A) + .16 * max(0, normal @ LIGHT_B))
        quads.append((points, tile, light))
    return quads


def quad_bounds(quads):
    xs, ys = [], []
    for points, _, _ in quads:
        a, b, c = points
        for p in (a, b, c, b + c - a):
            xs.append(p[0])
            ys.append(p[1])
    return min(xs), min(ys), max(xs), max(ys)


def rasterize(size, quads, scale, centre, supersample=2):
    width, height = size[0] * supersample, size[1] * supersample
    color = np.zeros((height, width, 4), np.float32)
    depth = np.full((height, width), -np.inf, np.float32)
    k = scale * supersample
    cx, cy = centre
    for points, tile, light in quads:
        screen = [((p[0] - cx) * k + width / 2, (cy - p[1]) * k + height / 2, p[2]) for p in points]
        (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = screen
        ux, uy, uz = x1 - x0, y1 - y0, z1 - z0
        vx, vy, vz = x2 - x0, y2 - y0, z2 - z0
        det = ux * vy - uy * vx
        if abs(det) < 1e-9:
            continue
        xs = (x0, x1, x2, x0 + ux + vx)
        ys = (y0, y1, y2, y0 + uy + vy)
        left, right = max(0, int(math.floor(min(xs)))), min(width, int(math.ceil(max(xs))))
        top, bottom = max(0, int(math.floor(min(ys)))), min(height, int(math.ceil(max(ys))))
        if left >= right or top >= bottom:
            continue
        gy, gx = np.mgrid[top:bottom, left:right].astype(np.float32)
        dx, dy = gx + .5 - x0, gy + .5 - y0
        s = (dx * vy - dy * vx) / det
        t = (ux * dy - uy * dx) / det
        inside = (s >= 0) & (s < 1) & (t >= 0) & (t < 1)
        z = z0 + s * uz + t * vz
        region = depth[top:bottom, left:right]
        inside &= z > region
        th, tw = tile.shape[:2]
        texel = tile[np.clip((t * th).astype(int), 0, th - 1), np.clip((s * tw).astype(int), 0, tw - 1)]
        inside &= texel[..., 3] > 8
        rgb_out = texel[..., :3] * light
        target = color[top:bottom, left:right]
        target[inside, :3] = rgb_out[inside]
        target[inside, 3] = 255
        region[inside] = z[inside]
    image = Image.fromarray(np.clip(color, 0, 255).astype(np.uint8), "RGBA")
    if supersample > 1:
        image = image.resize(size, Image.Resampling.LANCZOS)
    return image


def fit_render(quads, size, margin=10, max_scale=None, scale=None):
    x0, y0, x1, y1 = quad_bounds(quads)
    if scale is None:
        scale = min((size[0] - 2 * margin) / (x1 - x0), (size[1] - 2 * margin) / (y1 - y0))
        if max_scale:
            scale = min(scale, max_scale)
    return rasterize(size, quads, scale, ((x0 + x1) / 2, (y0 + y1) / 2)), scale


SIDE_VIEW = rot_z(-90)                       # Blade to the right, spine up, edge down.
OBLIQUE_VIEW = rot_y(-45) @ rot_x(24) @ rot_z(-90)


def display_matrix(model, slot):
    entry = model.get("display", {}).get(slot, {})
    rx, ry, rz = entry.get("rotation", (0, 0, 0))
    scale = entry.get("scale", (1, 1, 1))[0]
    translation = np.array(entry.get("translation", (0, 0, 0)), float)
    return rot_x(rx) @ rot_y(ry) @ rot_z(rz), scale, translation


def gui_icon(model, gui_scale=4):
    """Render like the inventory does: 16 GUI px per block, no smoothing."""
    matrix, scale, translation = display_matrix(model, "gui")
    quads = view_quads(model_faces(model), matrix, translation, scale)
    size = 16 * gui_scale
    return rasterize((size, size), quads, gui_scale, (0, 0), supersample=1)


def sprite_model(texture):
    """A vanilla handheld item: its sprite as an extruded card."""
    return {"textures": {"layer0": texture}, "elements": [{
        "from": [0, 0, 7.5], "to": [16, 16, 8.5],
        "faces": {"south": {"uv": [0, 0, 16, 16], "texture": "#layer0"},
                  "north": {"uv": [16, 0, 0, 16], "texture": "#layer0"}}}]}


def sprite_icon(texture, gui_scale=4):
    image = Image.fromarray(load_texture(texture).astype(np.uint8), "RGBA")
    return image.resize((16 * gui_scale, 16 * gui_scale), Image.Resampling.NEAREST)


# ---------------------------------------------------------------- preview sheet

BG, CARD, CARD_EDGE = "#1d2024", "#292d32", "#3a3f45"
INK, MUTED, ACCENT = "#ece6d6", "#9ea6a8", "#c9a456"


def font(size, bold=False):
    names = ("msyhbd.ttc", "simhei.ttf") if bold else ("msyh.ttc", "simhei.ttf")
    for name in names:
        path = Path("C:/Windows/Fonts") / name
        if path.is_file():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default(size=size)


def slot(icon, scale=2):
    """A vanilla-style inventory slot (18 GUI px) around a 16 px item icon."""
    gui = icon.width // 16
    cell = 18 * gui
    box = Image.new("RGBA", (cell, cell), "#8b8b8b")
    draw = ImageDraw.Draw(box)
    draw.rectangle((0, 0, cell - 1, gui - 1), fill="#373737")
    draw.rectangle((0, 0, gui - 1, cell - 1), fill="#373737")
    draw.rectangle((0, cell - gui, cell - 1, cell - 1), fill="#ffffff")
    draw.rectangle((cell - gui, 0, cell - 1, cell - 1), fill="#ffffff")
    box.alpha_composite(icon, (gui, gui))
    return box.resize((cell * scale // 2, cell * scale // 2), Image.Resampling.NEAREST)


def card(draw, box, title=None):
    draw.rounded_rectangle(box, radius=10, fill=CARD, outline=CARD_EDGE)
    if title:
        draw.text((box[0] + 16, box[1] + 10), title, font=font(17), fill=MUTED)


def write_preview():
    swords = {name: read_item_model(name) for name in NAMES}
    saber = read_item_model("type95_saber")
    saber_sheathed = read_item_model("type95_saber_sheathed")
    iron = sprite_model("minecraft:item/iron_sword")

    sheet = Image.new("RGBA", (1600, 1220), BG)
    draw = ImageDraw.Draw(sheet)
    draw.text((36, 24), "九八式军官刀", font=font(38, True), fill=INK)
    draw.text((290, 38), "Type 98 Shin-guntō  ·  beatjapgun:type98_officer_sword / _sheathed",
              font=font(18), fill=MUTED)
    draw.line((36, 86, 1564, 86), fill=ACCENT, width=2)

    rows = (("出鞘", "type98_officer_sword"), ("入鞘", "type98_officer_sword_sheathed"))
    side_size, oblique_size = (860, 230), (420, 230)
    shared_scale = None
    for row, (label, name) in enumerate(rows):
        model = swords[name]
        y = 108 + row * 300
        draw.text((36, y + 4), label, font=font(26, True), fill=ACCENT)
        quads = view_quads(model_faces(model), SIDE_VIEW)
        if shared_scale is None:
            x0, y0, x1, y1 = quad_bounds(quads)
            shared_scale = min((side_size[0] - 40) / (x1 - x0), (side_size[1] - 30) / (y1 - y0))
        card(draw, (36, y + 44, 36 + side_size[0], y + 44 + side_size[1] + 8), "侧面")
        image, _ = fit_render(quads, side_size, scale=shared_scale)
        sheet.alpha_composite(image, (36, y + 52))
        ox = 36 + side_size[0] + 20
        card(draw, (ox, y + 44, ox + oblique_size[0], y + 44 + oblique_size[1] + 8), "斜 45°")
        image, _ = fit_render(view_quads(model_faces(model), OBLIQUE_VIEW), oblique_size,
                              margin=26, max_scale=shared_scale)
        sheet.alpha_composite(image, (ox, y + 52))
        gx = ox + oblique_size[0] + 20
        card(draw, (gx, y + 44, 1564, y + 44 + oblique_size[1] + 8), "物品栏（GUI ×4）")
        icon = slot(sprite_icon(f"beatjapgun:item/{name}"), 2)
        sheet.alpha_composite(icon, (gx + (1564 - gx - icon.width) // 2, y + 44 + (238 - icon.height) // 2 + 10))

    # Size line-up at third-person hand scale (all three use 0.85 in thirdperson_righthand).
    y = 712
    draw.text((36, y), "对比", font=font(26, True), fill=ACCENT)
    draw.text((110, y + 9), "手持比例（第三人称 0.85×，同一像素/单位）与物品栏", font=font(17), fill=MUTED)
    card(draw, (36, y + 44, 1036, 1190))
    lineup = (
        ("原版铁剑", iron, rot_z(-45)),
        ("九五式士官刀（现有）", saber, SIDE_VIEW),
        ("九八式军官刀", swords["type98_officer_sword"], SIDE_VIEW),
        ("九八式军官刀（入鞘）", swords["type98_officer_sword_sheathed"], SIDE_VIEW),
    )
    unit = 22.0
    for index, (title, model, matrix) in enumerate(lineup):
        ty = y + 66 + index * 104
        draw.text((58, ty + 38), title, font=font(18), fill=INK)
        quads = view_quads(model_faces(model), matrix, scale=.85)
        x0, y0, x1, y1 = quad_bounds(quads)
        image = rasterize((760, 100), quads, unit, (x0 + (760 / 2) / unit, (y0 + y1) / 2))
        sheet.alpha_composite(image, (256, ty))
    # One block for scale.
    bar_y, bar_x = y + 62, 1012 - 16 * unit
    draw.line((bar_x, bar_y, 1012, bar_y), fill=ACCENT, width=3)
    for tick in (bar_x, 1012):
        draw.line((tick, bar_y - 5, tick, bar_y + 5), fill=ACCENT, width=2)
    draw.text((bar_x - 10, bar_y), "1 方块 =", anchor="rm", font=font(15), fill=MUTED)

    card(draw, (1056, y + 44, 1564, 1190), "物品栏并排（GUI ×4）")
    icons = (("铁剑", sprite_icon("minecraft:item/iron_sword")),
             ("九五式", gui_icon(saber)), ("九五式·鞘", gui_icon(saber_sheathed)),
             ("九八式", sprite_icon("beatjapgun:item/type98_officer_sword")),
             ("九八式·鞘", sprite_icon("beatjapgun:item/type98_officer_sword_sheathed")))
    for index, (title, icon) in enumerate(icons):
        cell = slot(icon, 2)
        col, row = index % 3, index // 3
        x = 1084 + col * 160
        cy = y + 96 + row * 180
        sheet.alpha_composite(cell, (x, cy))
        draw.text((x + cell.width / 2, cy + cell.height + 16), title, anchor="mm", font=font(16), fill=INK)
    output = WORKTREE / "_preview/ab_katana.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(output)
    print(output)


def main():
    write_assets()
    write_preview()


if __name__ == "__main__":
    main()
