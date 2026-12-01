"""Build the three soft headgear items and preview the dog-fur hat with Pillow."""

import json
import subprocess
from io import BytesIO
from math import atan2, ceil, cos, degrees, hypot, radians, sin
from pathlib import Path
from random import Random
from runpy import run_path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont


TOOLS = Path(__file__).resolve().parent
WORKTREE = TOOLS.parents[1]
ASSETS = TOOLS.parent / "src/main/resources/assets/beatjap"
TEXTURE = "beatjap:item/headgear_soft_materials"
ATLAS_PATH = ASSETS / "textures/item/headgear_soft_materials.png"
GUN_TOOLS = WORKTREE / "beatjapgun/tools"
ARMORY = run_path(str(GUN_TOOLS / "armory_assets.py"))
PREVIEW = run_path(str(GUN_TOOLS / "preview_models.py"))
cube_uv = run_path(str(TOOLS / "skin_assets.py"))["cube_uv"]
put, transform = ARMORY["put"], ARMORY["transform"]
corners, rasterize = PREVIEW["corners"], PREVIEW["rasterize"]

# FaceBakery's upper-left, upper-right and lower-left UV corners. The model's
# south face is the front, and the horizontal faces use +X for increasing U.
FACE_CORNERS = {**PREVIEW["FACE_CORNERS"], "up": (2, 3, 6), "down": (4, 5, 0)}
LIGHT = {"north": .82, "south": .99, "east": .91, "west": .95, "up": 1.09, "down": .73}
SKIN_FACE = {"north": "back", "south": "front", "east": "left",
             "west": "right", "up": "top", "down": "bottom"}

ATLAS_SIZE = 128
TILE = 32
GUTTER = 2
CONTENT = TILE - 2 * GUTTER
MATERIALS = {
    "bamboo": "bfa366", "bamboo_edge": "b79453", "bamboo_under": "8d7046", "cord": "745940",
    "cloth": "a88e54", "crown": "a48d56", "fur": "b08250", "fur_side": "a6794a",
    "fur_lining": "71533a", "canvas": "565f50", "seal": "3b443b", "steel": "8a8875",
    "lens": "465756", "filter": "606753", "filter_face": "606655", "harness": "57503c",
}
SLOTS = {name: divmod(i, ATLAS_SIZE // TILE) for i, name in enumerate(MATERIALS)}


def paint_atlas():
    atlas = Image.new("RGB", (ATLAS_SIZE, ATLAS_SIZE))
    rng = Random(263031)
    for name, base in MATERIALS.items():
        tile = Image.new("RGB", (CONTENT, CONTENT), f"#{base}")
        draw = ImageDraw.Draw(tile)

        rgb = tuple(bytes.fromhex(base))

        def tone(amount):
            return ARMORY["shade"](rgb, amount)

        if name == "bamboo":
            # Over-under flat strips. Vary whole strips very slightly, never single pixels.
            strips = [rng.choice((-3, 0, 3)) for _ in range(7)]
            for y in range(CONTENT):
                for x in range(CONTENT):
                    across = (x // 4 + y // 4) % 2 == 0
                    rib, strip = (y % 4, x // 4) if across else (x % 4, y // 4)
                    tile.putpixel((x, y), tone((13, 5, 5, -15)[rib] + strips[strip]))
        elif name == "bamboo_edge":
            draw.rectangle((0, 0, 27, 5), fill=tone(21))
            draw.rectangle((0, 23, 27, 27), fill=tone(-25))
            for x in (4, 13, 23):
                draw.line((x, 4, x - 1, 23), fill=tone(-12), width=2)
        elif name == "bamboo_under":
            draw.rectangle((0, 21, 27, 27), fill=tone(-11))
        elif name == "cord":
            draw.rectangle((0, 0, 27, 6), fill=tone(22))
        elif name == "cloth":
            draw.polygon([(0, 0), (27, 0), (27, 4), (13, 8), (0, 7)], fill=tone(8))
            draw.polygon([(0, 24), (16, 25), (27, 21), (27, 27), (0, 27)], fill=tone(-11))
            draw.line((13, 0, 13, 27), fill=tone(-21))
            for y in range(1, CONTENT, 4):
                draw.line((14, y, 14, y + 1), fill=tone(21))
        elif name == "crown":
            draw.rectangle((0, 0, 13, 13), fill=tone(6))
            draw.rectangle((14, 14, 27, 27), fill=tone(-8))
            draw.line((13, 0, 13, 27), fill=tone(-23))
            draw.line((0, 13, 27, 13), fill=tone(-18))
            for t in range(1, CONTENT, 4):
                draw.line((14, t, 14, t + 1), fill=tone(19))
                draw.line((t, 14, t + 1, 14), fill=tone(19))
        elif name == "fur":
            # Wide, stepped clumps across the turned-up brow and neck guard.
            draw.polygon([(0, 2), (8, 2), (8, 5), (11, 5), (11, 10), (7, 10),
                          (7, 14), (3, 14), (3, 11), (0, 11)], fill=tone(22))
            draw.polygon([(19, 4), (25, 4), (25, 8), (27, 8), (27, 14), (22, 14),
                          (22, 17), (17, 17), (17, 12), (15, 12), (15, 8), (19, 8)],
                         fill=tone(22))
            draw.polygon([(0, 20), (4, 20), (4, 16), (10, 16), (10, 19), (14, 19),
                          (14, 24), (18, 24), (18, 27), (0, 27)], fill=tone(-25))
            draw.polygon([(23, 20), (27, 20), (27, 27), (20, 27), (20, 23), (23, 23)],
                         fill=tone(-25))
            draw.rectangle((3, 4, 6, 6), fill=tone(42))
            draw.rectangle((20, 7, 23, 9), fill=tone(42))
        elif name == "fur_side":
            # The wider side faces use compact patches and only a few pale tips.
            draw.polygon([(0, 0), (10, 0), (10, 3), (13, 3), (13, 7), (8, 7),
                          (8, 11), (3, 11), (3, 8), (0, 8)], fill=tone(21))
            draw.polygon([(19, 2), (25, 2), (25, 6), (27, 6), (27, 12), (22, 12),
                          (22, 15), (17, 15), (17, 12), (14, 12), (14, 8), (19, 8)],
                         fill=tone(-24))
            draw.polygon([(4, 13), (10, 13), (10, 16), (14, 16), (14, 21), (9, 21),
                          (9, 24), (3, 24), (3, 20), (0, 20), (0, 16), (4, 16)],
                         fill=tone(-24))
            draw.polygon([(20, 17), (27, 17), (27, 24), (24, 24), (24, 27), (14, 27),
                          (14, 23), (17, 23), (17, 19), (20, 19)], fill=tone(21))
            draw.rectangle((3, 2, 6, 3), fill=tone(41))
            draw.rectangle((20, 19, 23, 20), fill=tone(41))
        elif name == "fur_lining":
            draw.rectangle((0, 0, 27, 7), fill=tone(10))
        elif name == "canvas":
            draw.polygon([(0, 0), (27, 0), (27, 8), (15, 11), (0, 8)], fill=tone(8))
            draw.polygon([(0, 17), (8, 19), (16, 25), (27, 17), (27, 27), (0, 27)],
                         fill=tone(-9))
        elif name in ("seal", "harness"):
            draw.rectangle((0, 0, 27, 5), fill=tone(12))
            draw.rectangle((0, 23, 27, 27), fill=tone(-10))
        elif name == "steel":
            draw.polygon([(0, 0), (27, 0), (27, 6), (0, 13)], fill=tone(35))
            draw.polygon([(0, 21), (27, 15), (27, 27), (0, 27)], fill=tone(-28))
        elif name == "lens":
            draw.polygon([(0, 0), (27, 0), (27, 8), (8, 18), (0, 16)], fill=tone(16))
            draw.polygon([(0, 21), (10, 19), (27, 14), (27, 27), (0, 27)], fill=tone(-17))
            draw.line((4, 11, 8, 6, 13, 4), fill="#9eae9f", width=2)
            draw.point((15, 3), fill="#b6bcb0")
        elif name == "filter":
            draw.rectangle((0, 0, 27, 5), fill=tone(16))
            draw.rectangle((0, 22, 27, 27), fill=tone(-13))
        elif name == "filter_face":
            draw.ellipse((5, 5, 22, 22), fill=tone(-14), outline=tone(10), width=2)
            for x, y in ((13, 8), (8, 12), (13, 13), (18, 12), (10, 17), (16, 17)):
                draw.rectangle((x, y, x + 1, y + 1), fill=tone(-38))

        row, col = SLOTS[name]
        # Extend edge texels through the gutters so mip levels stay within the swatch.
        padded = tile.transform((TILE, TILE), Image.Transform.EXTENT,
                                (-GUTTER, -GUTTER, CONTENT + GUTTER, CONTENT + GUTTER))
        for y in range(TILE):
            for x in range(TILE):
                if GUTTER <= x < TILE - GUTTER and GUTTER <= y < TILE - GUTTER:
                    continue
                u = min(max(x - GUTTER, 0), CONTENT - 1)
                v = min(max(y - GUTTER, 0), CONTENT - 1)
                padded.putpixel((x, y), tile.getpixel((u, v)))
        atlas.paste(padded, (col * TILE, row * TILE))
    ATLAS_PATH.parent.mkdir(parents=True, exist_ok=True)
    atlas.save(ATLAS_PATH)


def uv(name, region=(0, 0, 1, 1)):
    row, col = SLOTS[name]
    origins = (col * TILE + GUTTER, row * TILE + GUTTER) * 2
    return [round((origin + fraction * CONTENT) * 16 / ATLAS_SIZE, 5)
            for origin, fraction in zip(origins, region)]


def planar_uv(name, bounds, field):
    u0, v0, u1, v1 = field
    return uv(name, ((bounds[0] - u0) / (u1 - u0), (bounds[1] - v0) / (v1 - v0),
                     (bounds[2] - u0) / (u1 - u0), (bounds[3] - v0) / (v1 - v0)))


def model_point(point):
    # Design in head pixels with Y up, +Z forward and the neck pivot at (0, 0, 0).
    return [round(value + offset, 4) for value, offset in zip(point, (8, 4, 8))]


def box(start, end, material, overrides=None, rotation=None):
    faces = dict.fromkeys(FACE_CORNERS, material)
    faces.update(overrides or {})
    element = {"from": model_point(start), "to": model_point(end), "faces": {
        side: {"texture": "#materials", "uv": uv(swatch) if isinstance(swatch, str) else swatch}
        for side, swatch in faces.items()
    }}
    if rotation:
        pivot, axis, angle = rotation
        element["rotation"] = {"origin": model_point(pivot), "axis": axis, "angle": round(angle, 4)}
    return element


def strap(start, end, axis, width, thickness, material):
    # Rectangular webbing between two points in the same XY or YZ plane.
    normal = "xyz".index(axis)
    u, v = (normal + 1) % 3, (normal + 2) % 3
    du, dv = end[u] - start[u], end[v] - start[v]
    midpoint = tuple((a + b) / 2 for a, b in zip(start, end))
    half = [thickness / 2] * 3
    half[u], half[v] = hypot(du, dv) / 2 + .07, width / 2
    return box(tuple(p - d for p, d in zip(midpoint, half)),
               tuple(p + d for p, d in zip(midpoint, half)), material,
               rotation=(midpoint, axis, degrees(atan2(dv, du))))


# Cross sections use the same stepped circle at different scales. Neighbouring
# strips share their cut planes, so only the outline reads as a stair step.
ROUND = ((-1, -.89, .43), (-.89, -.73, .64), (-.73, -.52, .80),
         (-.52, -.32, .93), (-.32, .32, 1), (.32, .52, .93),
         (.52, .73, .80), (.73, .89, .64), (.89, 1, .43))
SOFT_SQUARE = ((-1, -.91, .63), (-.91, -.80, .82), (-.80, -.65, .94),
               (-.65, .65, 1), (.65, .80, .94), (.80, .91, .82), (.91, 1, .63))


def hat_layer(y0, y1, rx, rz, material, top, bottom, *, clear=0, bands=ROUND):
    elements = []
    swatch, field = top
    for near, far, width in bands:
        z0, z1, x = near * rz, far * rz, width * rx
        # Reserve a square opening below the crown for the head and its skin overlay.
        cuts = [z0, *(z for z in (-clear, clear) if clear and z0 < z < z1), z1]
        for a, b in zip(cuts, cuts[1:]):
            spans = ((-x, -clear), (clear, x)) if clear and abs((a + b) / 2) < clear else ((-x, x),)
            for left, right in spans:
                if right <= left:
                    continue
                up = planar_uv(swatch, (left, a, right, b), field)
                elements.append(box((left, y0, a), (right, y1, b), material,
                                    {"up": up, "down": bottom}))
    return elements


def douli_hat():
    elements = []
    weave = ("bamboo", (-9.55, -8.83, 9.55, 8.83))
    for y0, y1, rx, rz, edge, clear in (
        (7.20, 7.40, 9.28, 8.66, "bamboo_under", 4.53),
        (7.40, 7.70, 9.49, 8.82, "bamboo_edge", 4.53),
        (7.70, 8.10, 8.35, 7.76, "bamboo_edge", 4.53),
        (8.10, 8.55, 6.94, 6.50, "bamboo_edge", 4.53),
        (8.55, 8.99, 5.63, 5.38, "bamboo_edge", 0),
        (8.99, 9.43, 4.33, 4.15, "bamboo_edge", 0),
        (9.43, 9.88, 3.11, 2.97, "bamboo_edge", 0),
        (9.88, 10.31, 1.99, 1.88, "bamboo_edge", 0),
        (10.31, 10.66, 1.03, .97, "bamboo_edge", 0),
        (10.66, 10.86, .43, .42, "bamboo_edge", 0),
    ):
        elements += hat_layer(y0, y1, rx, rz, edge, weave, "bamboo_under", clear=clear)

    # An inner sweatband sits against the head. One continuous cord runs under the chin.
    for sign in (-1, 1):
        lo, hi = sorted((3.99 * sign, 4.86 * sign))
        elements.append(box((lo, 7.21, -4.55), (hi, 8.40, 4.55), "bamboo_under"))
        lo, hi = sorted((3.99 * sign, 4.61 * sign))
        elements.append(box((-3.99, 7.34, lo), (3.99, 8.40, hi), "bamboo_under"))
        elements.append(strap((4.72 * sign, 7.45, 1.24), (4.72 * sign, 1.26, 4.57),
                              "x", .26, .24, "cord"))
        elements.append(strap((4.72 * sign, 1.26, 4.57), (2.58 * sign, -.26, 4.57),
                              "z", .26, .24, "cord"))
    elements.append(strap((-2.58, -.26, 4.57), (2.58, -.26, 4.57), "z", .26, .24, "cord"))
    elements.append(box((.56, -.49, 4.49), (1.01, -.06, 4.78), "cord"))
    return elements


def dogfur_hat():
    elements = []
    crown = ("crown", (-4.78, -4.68, 4.78, 4.68))
    panels = (-4.78, -10.54, 4.78, -7.05)
    for y0, y1, rx, rz, clear in (
        (7.05, 8.51, 4.78, 4.68, 4.51), (8.51, 9.03, 4.73, 4.62, 0),
        (9.03, 9.52, 4.51, 4.43, 0), (9.52, 9.94, 4.14, 4.09, 0),
        (9.94, 10.29, 3.64, 3.60, 0), (10.29, 10.54, 2.98, 2.96, 0),
    ):
        layer = hat_layer(y0, y1, rx, rz, "cloth", crown, "fur_lining",
                          clear=clear, bands=SOFT_SQUARE)
        for element in layer:
            # Keep the stitched panel continuous across all tiers of the dome.
            x0, _, z0 = (v - 8 for v in element["from"])
            x1, _, z1 = (v - 8 for v in element["to"])
            for face, u0, u1 in (("south", x0, x1), ("north", -x1, -x0),
                                 ("east", -z1, -z0), ("west", z0, z1)):
                element["faces"][face]["uv"] = planar_uv("cloth", (u0, -y1, u1, -y0), panels)
        elements += layer

    # The turned-up brow has a solid front face with a narrow bevel at each lip.
    brow = (-5.24, -8.46, 5.24, -5.10)
    fur_edge = uv("fur_side", (.26, .16, .57, .44))
    for y0, y1, half, front in (
        (5.10, 5.37, 4.96, 5.52), (5.37, 8.21, 5.24, 5.76), (8.21, 8.46, 4.99, 5.56),
    ):
        face = planar_uv("fur", (-half, -y1, half, -y0), brow)
        elements.append(box((-half, y0, 4.38), (half, y1, front), fur_edge,
                            {"south": face, "down": "fur_lining"}))

    # Broad ear flaps hang clear of the cheeks and end just above the chin.
    ear = (-3.53, -7.53, 4.15, -.30)
    for sign, side in ((1, "east"), (-1, "west")):
        for y0, y1, z0, z1, inner, outer in (
            (5.78, 7.53, -4.15, 3.53, 4.32, 5.58),
            (.78, 5.78, -3.44, 3.20, 4.38, 5.76),
            (.30, .78, -3.13, 2.89, 4.54, 5.56),
        ):
            lo, hi = sorted((inner * sign, outer * sign))
            patch = planar_uv("fur_side", (-z1, -y1, -z0, -y0), ear)
            if sign < 0:
                patch = [patch[2], patch[1], patch[0], patch[3]]
            edge = uv("fur_side", (.46, (7.53 - y1) / 7.23, .66, (7.53 - y0) / 7.23))
            elements.append(box((lo, y0, z0), (hi, y1, z1), "fur_lining",
                                {side: patch, "up": fur_edge, "south": edge, "north": edge}))
        x = 5.04 * sign
        elements.append(strap((x, -1.31, 2.80), (x, .51, 2.32), "x", .34, .30, "cord"))

    # A shorter, separately hemmed strip guards the back of the neck.
    guard = (-4.64, -7.41, 4.64, -4.24)
    for y0, y1, half, rear in (
        (4.24, 4.55, 4.24, -5.22), (4.55, 7.08, 4.64, -5.47), (7.08, 7.41, 4.46, -5.29),
    ):
        face = planar_uv("fur", (-half, -y1, half, -y0), guard)
        elements.append(box((-half, y0, rear), (half, y1, -4.38), fur_edge,
                            {"north": face, "down": "fur_lining"}))
    return elements


def disc(cx, cy, radius, z0, z1, wall, face):
    elements = []
    field = (cx - radius, -cy - radius, cx + radius, -cy + radius)
    for low, high, width in ROUND:
        x0, x1 = cx - radius * width, cx + radius * width
        y0, y1 = cy + radius * low, cy + radius * high
        front = planar_uv(face, (x0, -y1, x1, -y0), field)
        elements.append(box((x0, y0, z0), (x1, y1, z1), wall, {"south": front}))
    return elements


def gm30_gas_mask():
    # A dark folded seal surrounds the grey-green rubberized canvas facepiece.
    elements = []
    for y0, y1, half, front in (
        (-.19, .53, 2.45, 4.52), (.53, 1.46, 3.20, 4.73), (1.46, 2.65, 3.77, 4.82),
        (2.65, 6.06, 4.18, 4.80), (6.06, 7.19, 4.10, 4.82),
        (7.19, 7.88, 3.57, 4.77), (7.88, 8.12, 2.83, 4.62),
    ):
        elements.append(box((-half, y0, 3.95), (half, y1, front), "seal"))
    field = (-4.12, -7.96, 4.12, .11)
    for y0, y1, half, front in (
        (-.11, .57, 2.12, 4.69), (.57, 1.55, 2.90, 4.92), (1.55, 2.74, 3.51, 5.09),
        (2.74, 6.08, 3.92, 4.98), (6.08, 7.18, 3.83, 5.00),
        (7.18, 7.78, 3.31, 4.92), (7.78, 7.96, 2.68, 4.72),
    ):
        painted = planar_uv("canvas", (-half, -y1, half, -y0), field)
        elements.append(box((-half, y0, 4.49), (half, y1, front), "canvas", {"south": painted}))

    # Raised nose bridge and two inset, nearly round eyepieces.
    elements.append(box((-.53, 3.80, 4.88), (.53, 6.16, 5.28), "canvas"))
    elements.append(box((-.84, 2.93, 4.95), (.84, 4.55, 5.48), "canvas"))
    for x in (-1.99, 1.99):
        elements += disc(x, 5.42, 1.60, 4.94, 5.34, "seal", "seal")
        elements += disc(x, 5.42, 1.44, 5.32, 5.62, "steel", "steel")
        elements += disc(x, 5.42, 1.13, 5.59, 5.68, "seal", "lens")

    # The mouth fitting, short filter body and rolled front edge are distinct layers.
    elements += disc(0, 2.07, 1.67, 4.94, 5.88, "canvas", "seal")
    elements += disc(0, 2.07, 1.23, 5.84, 6.27, "steel", "steel")
    elements += disc(0, 2.07, 1.75, 6.20, 6.43, "seal", "filter")
    elements += disc(0, 2.07, 1.70, 6.42, 7.70, "filter", "filter")
    elements += disc(0, 2.07, 1.76, 7.68, 7.91, "filter", "steel")
    elements += disc(0, 2.07, 1.46, 7.90, 7.96, "filter", "filter_face")

    for sign in (-1, 1):
        for front_y, rear_y, side_x, thickness in ((6.46, 6.51, 4.35, .61), (1.94, 1.45, 4.20, .40)):
            x = side_x * sign
            elements.append(strap((x, front_y, 4.10), (x, rear_y, -4.35),
                                  "x", .59, thickness, "harness"))
            lo, hi = sorted((3.82 * sign, (side_x + .29) * sign))
            elements.append(box((lo, front_y - .34, 3.28), (hi, front_y + .34, 4.10), "steel"))
            lo, hi = sorted((3.72 * sign, (side_x + thickness / 2 - .03) * sign))
            elements.append(box((lo, rear_y - .29, -4.55), (hi, rear_y + .29, -4.10), "harness"))
    elements.append(strap((-4.37, 6.51, -4.33), (4.13, 1.45, -4.33),
                          "z", .61, .53, "harness"))
    elements.append(strap((-4.13, 1.45, -4.41), (4.37, 6.51, -4.41),
                          "z", .61, .55, "harness"))
    elements.append(box((-.52, 3.65, -4.75), (.52, 4.31, -4.29), "seal"))
    return elements


HEAD = transform([0, 180, 0], [0, 0, 0], 1.6)
HEADGEAR = (
    (douli_hat, "斗笠", "Bamboo Rain Hat", "gong/militia", [30, -24, 0], .85),
    (dogfur_hat, "狗皮帽", "Dog-Fur Hat", "wei/wei_soldier", [17, -25, 0], 1.25),
    (gm30_gas_mask, "防毒面具", "GM30 Gas Mask", "guo/central_soldier", [11, -23, 0], 1.30),
)


def rotate(point, rotation):
    point = list(point)
    # ItemTransform.rotationXYZ applies Z, then Y, then X to a vertex.
    for axis in (2, 1, 0):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        angle = radians(rotation[axis])
        c, s = cos(angle), sin(angle)
        point[u], point[v] = point[u] * c - point[v] * s, point[u] * s + point[v] * c
    return point


def item_point(point, display):
    scaled = [(p - 8) * s for p, s in zip(point, display["scale"])]
    return tuple(p + t for p, t in zip(rotate(scaled, display["rotation"]), display["translation"]))


def worn_point(point, display):
    # CustomHeadLayer shifts -4 head pixels in vanilla's Y-down coordinates,
    # then rotates 180 degrees about Y and scales by (.625, -.625, -.625).
    # Convert back to Y-up and +Z-forward for the skin and model preview.
    x, y, z = item_point(point, display)
    return -.625 * x, 4 + .625 * y, -.625 * z


def framed_display(elements, rotation, width, max_scale, lift=0):
    points = [rotate([v - 8 for v in p], rotation) for element in elements for p in corners(element)]
    limits = [(min(axis), max(axis)) for axis in zip(*points)]
    scale = round(min(max_scale, *(width / (hi - lo) for lo, hi in limits[:2])), 4)
    shift = [-scale * (lo + hi) / 2 for lo, hi in limits]
    shift[1] += lift
    return transform(rotation, [round(v, 4) for v in shift], scale)


def write_assets():
    def write_if_changed(path, data):
        try:
            if json.loads(path.read_bytes()) == data:
                return
        except (FileNotFoundError, UnicodeError, json.JSONDecodeError):
            pass
        put(path, data)

    paint_atlas()
    for build, _, _, _, gui, max_scale in HEADGEAR:
        name = build.__name__
        parts = build()
        display = {
            "gui": framed_display(parts, gui, 14.4, max_scale),
            "ground": framed_display(parts, [0, -18, 0], 14, .32, 3),
            "fixed": framed_display(parts, [0, 0, 0], 14.4, .85),
            "thirdperson_righthand": framed_display(parts, [12, -26, 0], 10, .52, 2.5),
            "thirdperson_lefthand": framed_display(parts, [12, -26, 0], 10, .52, 2.5),
            "firstperson_righthand": framed_display(parts, [7, -27, 4], 11, .57, 2),
            "firstperson_lefthand": framed_display(parts, [7, -27, 4], 11, .57, 2),
            "head": HEAD,
        }
        write_if_changed(ASSETS / f"models/item/{name}.json", {"gui_light": "side",
            "textures": {"materials": TEXTURE, "particle": "#materials"},
            "display": display, "elements": parts})
        write_if_changed(ASSETS / f"items/{name}.json", {"model": {
            "type": "minecraft:model", "model": f"beatjap:item/{name}"}})


def item_faces(model, atlas):
    faces = []
    for element in model["elements"]:
        points = corners(element)
        for side, face in element["faces"].items():
            # Keep the fractional UV crop used by connected weave, fur and lens faces.
            u0, v0, u1, v1 = (v * atlas.width / 16 for v in face["uv"])
            limits = min(u0, u1), min(v0, v1), max(u0, u1), max(v0, v1)
            size = max(1, ceil(abs(u1 - u0) * 3)), max(1, ceil(abs(v1 - v0) * 3))
            tile = atlas.transform(size, Image.Transform.EXTENT, limits, Image.Resampling.NEAREST)
            if u1 < u0:
                tile = tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            vertices = tuple(points[index] for index in FACE_CORNERS[side])
            faces.append((vertices, ImageEnhance.Brightness(tile).enhance(LIGHT[side])))
    return faces


def soldier_faces(skin):
    path = ASSETS / f"textures/entity/soldier/{skin}.png"
    with Image.open(path) as source:
        source = source.convert("RGBA")
        faces = []
        # Vanilla wide model. Include the shoulders as a scale reference for the brim.
        for start, size, uv_origin, deformation in (
            ((-4, 0, -4), (8, 8, 8), (0, 0), 0),
            ((-4, 0, -4), (8, 8, 8), (32, 0), .5),
            ((-4, -12, -2), (8, 12, 4), (16, 16), 0),
            ((-4, -12, -2), (8, 12, 4), (16, 32), .25),
            ((-8, -12, -2), (4, 12, 4), (40, 16), 0),
            ((-8, -12, -2), (4, 12, 4), (40, 32), .25),
            ((4, -12, -2), (4, 12, 4), (32, 48), 0),
            ((4, -12, -2), (4, 12, 4), (48, 48), .25),
        ):
            points = corners({"from": [p - deformation for p in start],
                              "to": [p + n + deformation for p, n in zip(start, size)]})
            regions = cube_uv(*uv_origin, *size)
            for side, indices in FACE_CORNERS.items():
                tile = source.crop(regions[SKIN_FACE[side]])
                if side == "down":
                    tile = tile.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                if tile.getbbox():
                    faces.append((tuple(points[i] for i in indices),
                                  ImageEnhance.Brightness(tile).enhance(LIGHT[side])))
    return faces


def camera(point, yaw, pitch):
    x, y, z = point
    c, s = cos(yaw), sin(yaw)
    right = c * x - s * z
    front = s * x + c * z
    return right, front * sin(pitch) - y * cos(pitch), y * sin(pitch) + front * cos(pitch)


def render(faces, project, size, origin, zoom, supersample):
    width, height = (v * supersample for v in size)
    canvas = Image.new("RGBA", (width, height))
    depths = [float("-inf")] * (width * height)
    for vertices, tile in faces:
        points = [project(point) for point in vertices]
        points = [((origin[0] + x * zoom) * supersample,
                   (origin[1] + y * zoom) * supersample, z) for x, y, z in points]
        a, b, c = points
        area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if area > 1e-8:
            rasterize(canvas, depths, points, tile)
    return canvas.resize(size, Image.Resampling.LANCZOS)


def preview():
    margin, height, gap = 28, 192, 10
    widths = (278, 246, 276, 174)
    sheet = Image.new("RGBA", (sum(widths) + 2 * margin + 3 * gap, 792), "#f3efe6")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=32)
    label = ImageFont.load_default(size=16)
    small = ImageFont.load_default(size=14)
    ink = "#293831"
    draw.text((margin, 19), "RegionMemes / Soft Headgear", font=title, fill=ink)
    draw.line((margin, 65, sheet.width - margin, 65), fill="#a6a899")
    columns = tuple(margin + sum(widths[:i]) + i * gap for i in range(len(widths)))
    for x, width, name in zip(columns, widths, ("Front", "Side", "45°", "Inventory")):
        draw.text((x + width / 2, 81), name, anchor="mt", font=small, fill="#526159")

    with Image.open(ATLAS_PATH) as source:
        atlas = source.convert("RGBA")
    for row, (build, _, english, skin, _, _) in enumerate(HEADGEAR):
        y = 119 + row * 223
        draw.text((margin, y - 18), english, font=label, fill=ink)
        model = json.loads((ASSETS / f"models/item/{build.__name__}.json").read_text(encoding="utf-8"))
        item = item_faces(model, atlas)
        head = model["display"]["head"]
        worn = soldier_faces(skin) + [(tuple(worn_point(p, head) for p in points), tile)
                                     for points, tile in item]
        for x, width in zip(columns, widths):
            draw.rectangle((x, y + 4, x + width - 1, y + height + 3),
                           fill="#e8e6dd", outline="#d6d8cc")
        for x, width, (yaw, pitch) in zip(columns, widths, ((0, 0), (90, 0), (45, 17))):
            image = render(worn, lambda p: camera(p, radians(yaw), radians(pitch)),
                           (width - 2, height - 2), (width / 2 - 1, 145), 12.7, 2)
            sheet.alpha_composite(image, (x + 1, y + 5))

        gui = model["display"]["gui"]

        def gui_camera(point):
            x, y, z = item_point(point, gui)
            return x, -y, z

        icon = render(item, gui_camera, (16, 16), (8, 8), 1, 3).resize((80, 80), Image.Resampling.NEAREST)
        x = columns[-1] + widths[-1] // 2
        show_straps = build is gm30_gas_mask
        mid_y = y + (55 if show_straps else height // 2 + 4)
        draw.rectangle((x - 47, mid_y - 47, x + 46, mid_y + 46), fill="#bdbeb3", outline="#f5f3e8")
        draw.line((x - 47, mid_y + 46, x - 47, mid_y - 47, x + 46, mid_y - 47),
                  fill="#8d9386", width=3)
        sheet.alpha_composite(icon, (x - 40, mid_y - 40))
        if show_straps:
            rear = render(worn, lambda p: camera(p, radians(180), 0),
                          (102, 66), (51, 54), 6.0, 2)
            sheet.alpha_composite(rear, (x - 51, y + 110))
            draw.text((x, y + 179), "Rear straps", anchor="mt", font=small, fill="#526159")

    output = WORKTREE / "_preview/headgear_soft.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(output)
    print(output.relative_to(WORKTREE))


def preview_dogfur():
    model_path = ASSETS / "models/item/dogfur_hat.json"

    def from_head(path):
        return subprocess.check_output(["git", "show", f"HEAD:{path.relative_to(WORKTREE).as_posix()}"],
                                       cwd=WORKTREE)

    new_model = json.loads(model_path.read_text(encoding="utf-8"))
    old_model = json.loads(from_head(model_path))
    with Image.open(ATLAS_PATH) as source:
        atlas = source.convert("RGBA")
    with Image.open(BytesIO(from_head(ATLAS_PATH))) as source:
        old_atlas = source.convert("RGBA")

    margin, gap = 24, 12
    width, height, icon_width = 207, 214, 145
    columns = [margin + i * (width + gap) for i in range(5)]
    sheet = Image.new("RGBA", (columns[-1] + icon_width + margin, 620), "#f3efe6")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=31)
    label = ImageFont.load_default(size=16)
    small = ImageFont.load_default(size=14)
    ink, quiet = "#293831", "#526159"
    draw.text((margin, 16), "RegionMemes / Dog-Fur Hat", font=title, fill=ink)
    draw.line((margin, 61, sheet.width - margin, 61), fill="#a6a899")
    for x, name, panel_width in zip(columns, ("Front", "Side", "Back", "45°", "Inventory"),
                                    (width, width, width, width, icon_width)):
        draw.text((x + panel_width // 2, 78), name, anchor="mt", font=small, fill=quiet)

    soldier = soldier_faces("wei/wei_soldier")
    for y, (caption, model, texture) in zip((129, 385), (
        ("V2", new_model, atlas), ("Previous", old_model, old_atlas),
    )):
        draw.text((margin, y - 25), caption, font=label, fill=ink)
        item = item_faces(model, texture)
        head = model["display"]["head"]
        worn = soldier + [(tuple(worn_point(p, head) for p in points), tile) for points, tile in item]
        for x, (yaw, pitch) in zip(columns, ((0, 0), (90, 0), (180, 0), (45, 17))):
            draw.rectangle((x, y, x + width - 1, y + height - 1),
                           fill="#e8e6dd", outline="#d6d8cc")
            image = render(worn, lambda p: camera(p, radians(yaw), radians(pitch)),
                           (width - 2, height - 2), (width // 2 - 1, 169), 13.8, 2)
            sheet.alpha_composite(image, (x + 1, y + 1))

        gui = model["display"]["gui"]

        def gui_camera(point):
            x, y, z = item_point(point, gui)
            return x, -y, z

        icon = render(item, gui_camera, (16, 16), (8, 8), 1, 3)
        x, cy = columns[-1] + icon_width // 2, y + height // 2
        draw.rectangle((x - 55, cy - 55, x + 54, cy + 54), fill="#bdbeb3", outline="#f5f3e8")
        draw.line((x - 55, cy + 54, x - 55, cy - 55, x + 54, cy - 55), fill="#8d9386", width=3)
        sheet.alpha_composite(icon.resize((96, 96), Image.Resampling.NEAREST), (x - 48, cy - 48))

    output = WORKTREE / "_preview/dogfur_hat_v2.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(output)
    print(output.relative_to(WORKTREE))


if __name__ == "__main__":
    write_assets()
    preview_dogfur()
