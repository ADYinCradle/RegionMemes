"""Generate the BeatJapGun prop models and preview. Run with Python -I and Pillow."""

import random
from math import cos, radians, sin
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw, ImageFont


TOOLS = Path(__file__).resolve().parent
WORKTREE = TOOLS.parents[1]
ARMORY = run_path(str(TOOLS / "armory_assets.py"))
PREVIEW = run_path(str(TOOLS / "preview_models.py"))
ASSETS = ARMORY["ASSETS"]
put = ARMORY["put"]
transform = ARMORY["transform"]

PROP_TILES = {
    "silk": ("a33028", "cloth"),
    "silk_shadow": ("6c231e", "cloth"),
    "bamboo": ("9e924d", "bamboo"),
    "bamboo_node": ("645c32", "bamboo"),
    "olive_steel": ("4d5341", "paint"),
    "olive_rim": ("6c6d52", "paint"),
    "saber_grip": ("936349", "diamonds"),
    "canvas": ("8c7752", "cloth"),
    "canvas_seam": ("655039", "cloth"),
    "cord": ("baa078", "cord"),
    "stone": ("817c70", "stone"),
    "stone_cut": ("57534c", "stone"),
}
TEXTURES = {
    "atlas": "beatjapgun:item/armory_materials",
    "atlas_2": "beatjapgun:item/armory_materials_2",
    "props": "beatjapgun:item/props_materials",
}


def paint_atlas():
    image = Image.new("RGB", (64, 64))
    for index, (name, (color, finish)) in enumerate(PROP_TILES.items()):
        rng = random.Random(f"beatjapgun:props:{name}")
        x0, y0 = index % 4 * 16, index // 4 * 16
        rgb = tuple(bytes.fromhex(color))
        streaks = [rng.randrange(-12, 13) for _ in range(16)]
        for y in range(16):
            for x in range(16):
                n = rng.randrange(-6, 7)
                if finish == "bamboo":
                    n += streaks[x]
                elif finish == "cloth":
                    n += (6 if x % 2 == y % 2 else -5) + streaks[x] // 3
                elif finish == "cord":
                    n += -16 if (x - y) % 5 == 0 else 5
                elif finish == "diamonds":
                    n += -32 if (x - y) % 8 < 2 or (x + y) % 8 < 2 else 8
                elif finish == "stone":
                    n += rng.choices((-24, -8, 0, 9, 21), (2, 3, 7, 4, 1))[0]
                elif (x in (1, 14) or y in (1, 14)) and rng.randrange(5) == 0:
                    n += 28
                image.putpixel((x0 + x, y0 + y), ARMORY["shade"](rgb, n))
    folder = ASSETS / "textures/item"
    folder.mkdir(parents=True, exist_ok=True)
    image.save(folder / "props_materials.png")


class Geometry:
    def __init__(self):
        self.armory = ARMORY["Geometry"](ARMORY["material_tiles"](ARMORY["load_specs"]()))
        self.props = ARMORY["Geometry"](PROP_TILES)

    def box(self, start, end, tile, *, angle=0, pivot=None, uv_rotation=0, trim_v=False):
        # The gun helper maps each 16 px tile to four model UV units.
        # A separate instance keeps the new page independent of gun tile allocation.
        extra = tile in PROP_TILES
        geometry = self.props if extra else self.armory
        rotation = {"origin": pivot, "axis": "z", "angle": angle} if angle else None
        part = geometry.box(start, end, tile, rotation)
        if extra or uv_rotation or trim_v:
            for side, original in part["faces"].items():
                face = original.copy()
                if extra:
                    face["texture"] = "#props"
                if uv_rotation and side in ("north", "south"):
                    face["rotation"] = uv_rotation
                if trim_v:
                    # Leave out the bright and dark rows on continuous blade faces.
                    u0, v0, u1, v1 = face["uv"]
                    face["uv"] = [u0, v0 + .5, u1, v1 - .25]
                part["faces"][side] = face
        return part

    def upright(self, center, bottom, top, width, depth, tile, **kwargs):
        return self.box([center - width / 2, bottom, 8 - depth / 2],
                        [center + width / 2, top, 8 + depth / 2], tile, **kwargs)

    def rounded_layer(self, bottom, top, radius, tile):
        # Five abutting strips form a stepped, almost circular cross section.
        result = []
        for near, far, half_width in ((-1, -.70, .51), (-.70, -.43, .80),
                                      (-.43, .43, 1), (.43, .70, .80), (.70, 1, .51)):
            result.append(self.box([8 - radius * half_width, bottom, 8 + radius * near],
                                   [8 + radius * half_width, top, 8 + radius * far], tile))
        return result


def dadao(g):
    parts = [
        g.upright(8, 3.2, 10.95, 1.65, 1.55, "zhongzheng_oiled_walnut", uv_rotation=90),
        g.upright(8, 9.9, 11.05, 2.1, 1.85, "blued"),
        g.upright(8, 10.55, 11.25, 4.15, 2, "steel"),
        g.upright(8, 3.0, 4.02, 1.97, 1.87, "blued"),
        g.upright(8, 1.0, 1.42, 1.42, .63, "steel"),
        g.upright(7.28, 1.35, 3.19, .43, .63, "steel"),
        g.upright(8.72, 1.35, 3.19, .43, .63, "steel"),
        g.box([7.2, .76, 7.4], [8.75, 1.45, 8.65], "silk_shadow"),
        g.box([6.35, -2.9, 7.71], [7.58, 1.01, 8.48], "silk",
              angle=-22.5, pivot=[7.55, 1, 8]),
        g.box([8.13, -2.28, 8.28], [9.0, 1.05, 8.67], "silk_shadow",
              angle=22.5, pivot=[8.18, 1, 8]),
        g.box([5.75, -3.72, 7.78], [6.92, -2.64, 8.43], "silk",
              angle=-45, pivot=[6.86, -2.68, 8]),
    ]
    for y0, y1, spine, edge in ((11.25, 13, 6.55, 9.60), (13, 17, 6.43, 10.05),
                                 (17, 21, 6.28, 10.52), (21, 24.25, 6.06, 11.15),
                                 (24.25, 26.6, 5.95, 11.48), (26.6, 28.1, 6.45, 11.21),
                                 (28.1, 29.25, 7.05, 10.65), (29.25, 30.05, 7.84, 9.99)):
        parts += [g.box([spine, y0, 7.42], [edge - .73, y1, 8.58], "steel", trim_v=True),
                  g.box([spine - .10, y0, 7.31], [spine + .42, y1, 8.69], "blued", trim_v=True),
                  g.box([edge - .80, y0, 7.72], [edge, y1, 8.28], "edge", trim_v=True)]
    return parts


def saber_hilt(g):
    return [
        g.upright(8, 3.0, 10.58, 1.74, 1.51, "saber_grip"),
        g.upright(8, 2.66, 3.58, 1.97, 1.75, "olive_steel"),
        g.upright(8, 10.30, 10.82, 1.95, 1.72, "brass"),
        g.upright(8, 10.82, 11.33, 3.65, 2.65, "blued"),
        g.upright(8, 11.33, 12.08, 1.68, 1.36, "brass"),
        g.box([7.7, 5.56, 7.18], [8.25, 6.10, 8.82], "brass"),
        g.box([7.7, 8.52, 7.18], [8.25, 9.06, 8.82], "brass"),
    ]


def type95_saber(g):
    parts = saber_hilt(g)
    for y0, y1, x, width in ((12.08, 17, 8, 1.52), (17, 21.6, 8.09, 1.46),
                            (21.6, 25.5, 8.28, 1.36), (25.5, 28.4, 8.57, 1.22),
                            (28.4, 29.9, 8.89, .99), (29.9, 30.85, 9.18, .70),
                            (30.85, 31.4, 9.43, .35)):
        parts += [g.upright(x, y0, y1, width * .72, .78, "steel", trim_v=True),
                  g.upright(x + width * .36, y0, y1, width * .29, .34, "edge", trim_v=True)]
    return parts


def type95_saber_sheathed(g):
    parts = saber_hilt(g)
    for y0, y1, x, width, depth, finish in (
        (11.48, 13.19, 8, 2.42, 1.77, "blued"), (13.19, 17, 8, 2.22, 1.55, "olive_steel"),
        (17, 21.6, 8.10, 2.15, 1.52, "olive_steel"), (21.6, 25.5, 8.29, 2.08, 1.49, "olive_steel"),
        (25.5, 28.4, 8.57, 1.99, 1.45, "olive_steel"), (28.4, 30.7, 8.88, 1.88, 1.39, "olive_steel"),
        (30.7, 31.74, 9.07, 1.79, 1.42, "blued"), (31.74, 32, 9.15, 1.48, 1.21, "steel"),
    ):
        parts.append(g.upright(x, y0, y1, width, depth, finish))
    parts += [g.upright(8.02, 14.15, 15.2, 2.44, 1.81, "olive_rim"),
              g.box([6.0, 13.92, 7.68], [7.0, 14.28, 8.30], "blued"),
              g.box([5.91, 14.28, 7.68], [6.25, 15.23, 8.30], "steel"),
              g.box([6.0, 15.23, 7.68], [7.0, 15.59, 8.30], "blued")]
    return parts


def spearhead(g, base, profile):
    parts = []
    for height, (width, depth, length) in zip(base, profile):
        parts += [g.upright(8, height, height + length, width, depth, "edge", trim_v=True),
                  g.upright(8, height, height + length, width * .51, depth + .27, "steel", trim_v=True)]
    return parts


def red_tassel_spear(g):
    parts = [
        g.upright(8, -13.25, 24.5, 1.03, 1.02, "walnut", uv_rotation=90),
        g.upright(8, -13.55, -12.25, 1.16, 1.17, "blued"),
        g.upright(8, 21.30, 24.78, 1.24, 1.23, "blued"),
        g.upright(8, 22.17, 23.02, 1.76, 1.75, "silk_shadow"),
        g.box([6.73, 17.7, 7.53], [7.58, 22.44, 8.37], "silk",
              angle=-22.5, pivot=[7.58, 22.44, 8]),
        g.box([7.23, 17.0, 7.11], [8.18, 22.45, 7.75], "silk"),
        g.box([8.18, 18.22, 8.25], [9.04, 22.4, 8.88], "silk_shadow",
              angle=22.5, pivot=[8.29, 22.4, 8]),
        g.box([7.7, 18.82, 8.82], [8.67, 22.63, 9.17], "silk"),
        g.upright(8, 23.82, 24.26, 1.58, 1.53, "steel"),
    ]
    return parts + spearhead(g, (24.78, 25.67, 27.40, 28.98, 30.33, 31.21),
                             ((2.03, .41, .89), (2.9, .43, 1.73), (2.48, .39, 1.58),
                              (1.76, .36, 1.35), (1.06, .29, .88), (.48, .23, .56)))


def bamboo_spear(g):
    parts = [
        g.upright(8, -12.4, 22.85, 1.14, 1.08, "bamboo"),
        g.upright(8, -12.75, -12.4, 1.08, 1.02, "bamboo_node"),
        g.upright(8, 19.52, 22.73, 1.33, 1.28, "cord"),
        g.upright(8, 22.7, 24.42, 1.27, 1.22, "blued"),
    ]
    for height in (-8.5, -2.0, 4.8, 11.3, 17.55):
        parts += [g.upright(8, height, height + .55, 1.31, 1.24, "bamboo_node"),
                  g.upright(8, height + .55, height + .76, 1.23, 1.16, "bamboo")]
    return parts + spearhead(g, (24.42, 25.46, 27.5, 29.13, 30.46),
                             ((1.65, .57, 1.04), (2.07, .52, 2.04), (1.62, .44, 1.63),
                              (1.10, .35, 1.33), (.53, .25, .74)))


def stick_grenade(g):
    return [
        g.upright(8, 1.70, 9.22, 1.96, 1.94, "honey", uv_rotation=90),
        g.upright(8, 2, 3.35, 2.13, 2.12, "walnut", uv_rotation=90),
        *g.rounded_layer(1.25, 2.12, 1.11, "blued"),
        *g.rounded_layer(8.10, 9.28, 1.38, "blued"),
        *g.rounded_layer(9.25, 13.22, 2.36, "olive_steel"),
        *g.rounded_layer(9.26, 9.67, 2.46, "olive_rim"),
        *g.rounded_layer(12.95, 13.42, 2.42, "olive_rim"),
        *g.rounded_layer(13.42, 13.65, 2.17, "olive_steel"),
    ]


def type97_grenade(g):
    parts = [
        *g.rounded_layer(3.38, 4.25, 2.23, "blued"),
        *g.rounded_layer(4.25, 10.5, 2.53, "black"),
        *g.rounded_layer(10.5, 11.22, 2.24, "blued"),
        *g.rounded_layer(11.22, 11.87, 1.35, "steel"),
        *g.rounded_layer(11.87, 13.09, 1.12, "brass"),
        g.box([6.71, 12.57, 7.74], [9.34, 12.93, 8.25], "steel"),
        g.box([5.61, 12.39, 7.70], [6.75, 12.81, 8.23], "blued"),
    ]
    for y in (4.44, 6.46, 8.48):
        for side in (-1, 1):
            low, high = sorted((8 + side * 1.75, 8 + side * 2.74))
            for offset in (-1.12, 0, 1.12):
                a, b = 8 + offset - .47, 8 + offset + .47
                parts += [g.box([a, y, low], [b, y + 1.72, high], "blued"),
                          g.box([low, y, a], [high, y + 1.72, b], "blued")]
            inner, outer = sorted((8 + side * 1.44, 8 + side * 2.25))
            for corner in (-1, 1):
                near, far = sorted((8 + corner * 1.45, 8 + corner * 2.23))
                parts.append(g.box([inner, y, near], [outer, y + 1.72, far], "blued"))
    return parts


def satchel_charge(g):
    parts = [
        g.box([2.25, 5.02, 4.68], [13.75, 10.38, 11.32], "canvas"),
        g.box([2.69, 4.58, 5.16], [13.31, 5.03, 10.84], "canvas_seam"),
        g.box([2.65, 10.38, 5.02], [13.36, 11.03, 10.97], "canvas"),
        g.box([3.09, 10.49, 4.49], [12.06, 10.94, 4.96], "canvas_seam"),
        g.box([3.23, 7.72, 4.52], [12.19, 8.06, 4.7], "canvas_seam"),
        g.box([2.14, 7.45, 5.15], [13.86, 7.91, 10.88], "canvas_seam"),
        g.box([5.22, 11.02, 7.62], [10.79, 11.29, 8.33], "cord"),
        g.box([7.52, 11.24, 7.51], [8.56, 11.91, 8.63], "cord"),
        g.box([11.74, 10.12, 6.26], [12.12, 12.80, 6.69], "umber",
              angle=-22.5, pivot=[11.92, 10.42, 6.47]),
        g.box([12.56, 12.25, 6.26], [12.96, 13.34, 6.69], "cord",
              angle=-45, pivot=[12.77, 12.46, 6.47]),
    ]
    for x in (5.22, 10.15):
        parts += [
            g.box([x, 4.3, 4.35], [x + .65, 11.30, 4.77], "cord"),
            g.box([x, 4.3, 11.22], [x + .65, 11.30, 11.64], "cord"),
            g.box([x, 11.06, 4.77], [x + .65, 11.30, 11.22], "cord"),
            g.box([x, 4.30, 4.77], [x + .65, 4.62, 11.22], "cord"),
        ]
    return parts


def watermelon_mine(g):
    parts = [
        *g.rounded_layer(5.38, 5.78, 5.85, "blued"),
        *g.rounded_layer(5.78, 6.42, 6.05, "steel"),
        *g.rounded_layer(6.42, 7.52, 5.81, "olive_steel"),
        *g.rounded_layer(7.52, 8.57, 5.00, "olive_steel"),
        *g.rounded_layer(8.57, 9.31, 4.06, "olive_rim"),
        *g.rounded_layer(9.31, 9.71, 2.85, "olive_steel"),
        *g.rounded_layer(9.71, 10.00, 1.86, "blued"),
    ]
    for x in (5.33, 8, 10.67):
        parts += [g.box([x - .27, 6.55, 2.01], [x + .27, 7.50, 2.29], "olive_rim"),
                  g.box([x - .27, 6.55, 13.71], [x + .27, 7.50, 13.99], "olive_rim")]
    for z in (6.12, 8, 9.88):
        parts += [g.box([2.01, 6.55, z - .27], [2.29, 7.50, z + .27], "olive_rim"),
                  g.box([13.71, 6.55, z - .27], [13.99, 7.50, z + .27], "olive_rim")]
    return parts


def stone_mine(g):
    return [
        g.box([3.23, 5.48, 4.18], [12.74, 8.52, 12.03], "stone_cut"),
        g.box([2.68, 6.28, 5.18], [3.23, 8.91, 10.23], "stone"),
        g.box([3.23, 7.14, 3.63], [10.17, 8.92, 4.18], "stone"),
        g.box([12.74, 6.92, 5.26], [13.18, 8.88, 10.41], "stone_cut"),
        g.box([4.02, 6.84, 12.03], [11.06, 9.01, 12.57], "stone"),
        g.box([3.50, 8.52, 4.27], [6.32, 9.78, 11.82], "stone"),
        g.box([9.59, 8.52, 4.75], [12.46, 9.61, 11.49], "stone"),
        g.box([6.32, 8.52, 4.28], [9.59, 9.65, 6.56], "stone"),
        g.box([6.32, 8.52, 9.48], [9.59, 9.31, 11.70], "stone"),
        g.box([6.66, 8.53, 6.91], [9.25, 8.91, 9.15], "stone_cut"),
        g.box([4.10, 9.78, 5.22], [5.49, 10.08, 6.04], "stone"),
        g.box([10.35, 9.61, 9.90], [11.66, 9.86, 10.78], "stone"),
    ]


# A scabbard model is kept alongside the bare blade as a model-only variant.
MELEE = (
    (dadao, "二十九军大刀", "29th Army Dadao"),
    (type95_saber, "九五式军刀", "Type 95 Saber"),
    (type95_saber_sheathed, "", "Type 95 Saber (Sheathed)"),
    (red_tassel_spear, "红缨枪", "Red-Tassel Spear"),
    (bamboo_spear, "梭镖", "Bamboo Spear"),
)
THROWABLES = (
    (stick_grenade, "二四式木柄手榴弹", "Type 24 Stick Grenade"),
    (type97_grenade, "九七式手雷", "Type 97 Grenade"),
    (satchel_charge, "炸药包", "Satchel Charge"),
    (watermelon_mine, "西瓜雷", "Watermelon Mine"),
    (stone_mine, "石雷", "Stone Mine"),
)


def rotate(point, rotation):
    point = list(point)
    # Minecraft's rotationXYZ applies Z, then Y, then X to a model point.
    for axis in (2, 1, 0):
        a, b = (axis + 1) % 3, (axis + 2) % 3
        c, s = cos(radians(rotation[axis])), sin(radians(rotation[axis]))
        point[a], point[b] = point[a] * c - point[b] * s, point[a] * s + point[b] * c
    return point


def framed_display(elements, rotation, width, max_scale, lift=0):
    projected = [rotate([v - 8 for v in corner], rotation)
                 for element in elements for corner in PREVIEW["corners"](element)]
    limits = [(min(axis), max(axis)) for axis in zip(*projected)]
    scale = round(min(max_scale, *(width / (hi - lo) for lo, hi in limits[:2])), 4)
    shift = [-scale * (lo + hi) / 2 for lo, hi in limits]
    shift[1] += lift
    return transform(rotation, [round(value, 4) for value in shift], scale)


def display(elements, melee):
    if melee:
        # The vanilla 26.3 handheld blade is drawn at 45 degrees on its sprite.
        # These blades grow along +Y from the grip, so remove that in-plane angle.
        return {
            "gui": framed_display(elements, [12, -24, -39], 14.1, .90),
            "fixed": framed_display(elements, [0, 180, 42], 14.4, .90),
            "ground": framed_display(elements, [30, -18, -54], 13, .50, 2),
            "thirdperson_righthand": transform([0, -90, 10], [0, 4, .5], .85),
            "thirdperson_lefthand": transform([0, 90, -10], [0, 4, .5], .85),
            "firstperson_righthand": transform([0, -90, -20], [1.13, 3.2, 1.13], .68),
            "firstperson_lefthand": transform([0, 90, 20], [1.13, 3.2, 1.13], .68),
        }
    # Ground and hand scales follow 26.3 snowball and egg (item/generated).
    # A small yaw shows the depth that a generated sprite does not have.
    return {
        "gui": framed_display(elements, [24, -32, -12], 13.0, 1.02),
        "fixed": framed_display(elements, [0, 180, 0], 13.4, 1),
        "ground": framed_display(elements, [0, -25, 0], 14, .50, 2),
        "thirdperson_righthand": transform([0, -20, 0], [0, 3, 1], .55),
        "thirdperson_lefthand": transform([0, 20, 0], [0, 3, 1], .55),
        "firstperson_righthand": transform([0, -55, 25], [1.13, 3.2, 1.13], .68),
        "firstperson_lefthand": transform([0, 55, -25], [1.13, 3.2, 1.13], .68),
    }


def write_model(name, elements, melee, item):
    used = {face["texture"][1:] for part in elements for face in part["faces"].values()}
    textures = {"particle": "#atlas", **{key: TEXTURES[key] for key in sorted(used | {"atlas"})}}
    put(ASSETS / f"models/item/{name}.json",
        {"textures": textures, "display": display(elements, melee), "elements": elements})
    if item:
        put(ASSETS / f"items/{name}.json",
            {"model": {"type": "minecraft:model", "model": f"beatjapgun:item/{name}"}})


PANEL = (263, 308)
SHEET_SIZE = (1435, 778)


def preview_model(name, melee):
    # Reuse the armory orthographic projector and texture-aware depth rasterizer.
    yaw, pitch = radians(64), radians(17 if melee else 27)
    roll = radians(30 if melee else 0)
    c, s = cos(roll), sin(roll)

    def project(point):
        x, y, z = PREVIEW["project"](point, yaw, pitch)
        return x * c - y * s, x * s + y * c, z

    faces = [(tuple(project(p) for p in points), tile) for points, tile in PREVIEW["read_model"](name)]
    x0, y0, x1, y1 = PREVIEW["bounds"](faces)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    width, height = (2 * side for side in PANEL)
    scale = 2 * (6.15 if melee else 17.2)
    canvas = Image.new("RGBA", (width, height))
    depths = [float("-inf")] * (width * height)
    rasterize = PREVIEW["rasterize"]
    for points, tile in faces:
        pixels = [((x - cx) * scale + width / 2, (y - cy) * scale + height / 2, z)
                  for x, y, z in points]
        rasterize(canvas, depths, pixels, tile)
    return canvas.resize(PANEL, Image.Resampling.LANCZOS)


def write_preview():
    sheet = Image.new("RGBA", SHEET_SIZE, "#efebe0")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=31)
    label = ImageFont.load_default(size=17)
    ink = "#263632"
    draw.text((24, 17), "RegionMemes  /  BeatJapGun Props", font=title, fill=ink)
    draw.line((24, 58, SHEET_SIZE[0] - 24, 58), fill="#827d68")
    for row, group in enumerate((MELEE, THROWABLES)):
        y = 75 + row * 345
        for col, (build, _, english) in enumerate(group):
            x = 24 + col * 281
            draw.rounded_rectangle((x, y, x + PANEL[0] - 1, y + PANEL[1] + 25),
                                   radius=8, fill="#e3e1d6", outline="#cbc8b9")
            draw.line((x + 14, y + PANEL[1] - 9, x + PANEL[0] - 14, y + PANEL[1] - 9),
                      fill="#cbc8b9")
            sheet.alpha_composite(preview_model(build.__name__, row == 0), (x, y - 6))
            draw.text((x + PANEL[0] / 2, y + PANEL[1] + 7), english,
                      anchor="mm", font=label, fill=ink)
    output = WORKTREE / "_preview/props.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(output)


def main():
    geometry = Geometry()
    paint_atlas()
    lang = {"zh_cn": {}, "en_us": {}}
    for group in (MELEE, THROWABLES):
        for build, chinese, english in group:
            name = build.__name__
            write_model(name, build(geometry), group is MELEE, bool(chinese))
            if chinese:
                key = f"item.beatjapgun.{name}"
                lang["zh_cn"][key] = chinese
                lang["en_us"][key] = english
    put(WORKTREE / "_lang_fragment.json", lang)
    write_preview()


if __name__ == "__main__":
    main()
