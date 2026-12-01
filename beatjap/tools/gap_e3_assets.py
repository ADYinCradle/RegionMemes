"""Generate the Beatjap E3 shrine blocks, item sprites, and preview sheets.

Run with Python 3.10+ and Pillow 12. The Minecraft 26.3 client jar supplies
only the vanilla models, textures, and Steve used in the previews.
"""

import json
import math
import random
import sys
from argparse import ArgumentParser
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageColor, ImageDraw, ImageFont

# An isolated Python invocation does not put the script directory on sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fortification_assets import FACES, FULL_UV, SIDES, face, face_vertices, paint_face, put_json, rotate, stencil


ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "beatjap/src/main/resources/assets/beatjap"
CLIENT_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
NEAREST = Image.Resampling.NEAREST
FACINGS = {"south": 0, "west": 90, "north": 180, "east": 270}

RED = ("#923525", "#b8482d", "#ce5737", "#de6b44")
CAP = ("#24282a", "#303638", "#3d4242", "#4a4e4b")
BLACK_STONE = ("#313239", "#3d4046", "#4a4d51", "#565958")
GRANITE = ("#66665e", "#797970", "#88887d", "#98978a")
WOOD = ("#583923", "#754b2c", "#895a35", "#a26c40")
HEMP = ("#795b35", "#a57b47", "#c69b59", "#d9b16c")
PAPER = ("#a9aa9d", "#d9dacc", "#f0eee0", "#faf6e9")
SAND = ("#c6beaa", "#d7cfba", "#e2dac7", "#ebe4d2")


def tile(color=None):
    return Image.new("RGBA", (16, 16), color)


def patches(image, seed, colors, count, bounds=(0, 0, 16, 16), runs=(1, 2, 3)):
    """Lay short clusters in a small palette, with no per-pixel color noise."""
    rng = random.Random(seed)
    x0, y0, x1, y1 = bounds
    draw = ImageDraw.Draw(image)
    for _ in range(count):
        x, y = rng.randrange(x0, x1), rng.randrange(y0, y1)
        length = rng.choice(runs)
        draw.line((x, y, min(x + length - 1, x1 - 1), y), fill=rng.choice(colors))


def lacquer():
    side = tile(RED[1])
    draw = ImageDraw.Draw(side)
    draw.rectangle((0, 0, 2, 15), fill=RED[0])
    draw.rectangle((3, 0, 5, 15), fill=RED[2])
    draw.rectangle((13, 0, 15, 15), fill=RED[0])
    draw.line((5, 3, 5, 6), fill=RED[3])
    draw.line((10, 10, 10, 13), fill=RED[2])
    draw.line((12, 5, 12, 8), fill=RED[0])

    beam = tile(RED[1])
    draw = ImageDraw.Draw(beam)
    draw.rectangle((0, 0, 15, 2), fill=RED[2])
    draw.rectangle((0, 12, 15, 15), fill=RED[0])
    draw.line((3, 6, 7, 6), fill=RED[2])
    draw.line((10, 10, 13, 10), fill=RED[0])

    cap = tile(CAP[1])
    draw = ImageDraw.Draw(cap)
    draw.rectangle((0, 0, 15, 3), fill=CAP[2])
    draw.rectangle((0, 11, 15, 15), fill=CAP[0])
    draw.line((3, 5, 6, 5), fill=CAP[3])
    draw.line((10, 7, 12, 7), fill=CAP[2])
    return side, beam, cap


def stone_atlases():
    black = tile(BLACK_STONE[1])
    patches(black, 417, (BLACK_STONE[0], BLACK_STONE[2]), 36)
    draw = ImageDraw.Draw(black)
    draw.line((2, 4, 4, 4, 4, 5), fill=BLACK_STONE[3])
    draw.line((8, 10, 11, 10), fill=BLACK_STONE[2])
    draw.line((11, 11, 14, 11), fill=BLACK_STONE[0])

    stone = tile(GRANITE[1])
    patches(stone, 653, (GRANITE[0], GRANITE[2]), 36)
    draw = ImageDraw.Draw(stone)
    draw.line((0, 0, 9, 0), fill=GRANITE[3])
    draw.line((1, 8, 4, 8, 4, 9), fill=GRANITE[2])
    draw.line((6, 13, 9, 13), fill=GRANITE[0])
    draw.rectangle((10, 0, 15, 5), fill="#55554e")
    draw.line((10, 0, 15, 0), fill=GRANITE[2])
    draw.line((10, 1, 10, 4), fill=GRANITE[0])
    draw.line((15, 1, 15, 4), fill=GRANITE[0])
    draw.rectangle((11, 1, 14, 4), fill="#39342b")
    draw.rectangle((12, 2, 13, 4), fill="#b46f33")
    draw.line((12, 3, 13, 3), fill="#f2bf65")
    draw.point((13, 2), fill="#ffdf8c")
    return black, stone


def plaque_tile():
    image = tile("#4a3530")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 15, 15), outline="#5f4028")
    draw.rectangle((1, 1, 14, 14), outline="#ab7c49")
    draw.line((2, 1, 13, 1), fill="#d5a96b")
    draw.line((1, 2, 1, 12), fill="#c59558")
    draw.rectangle((3, 2, 12, 13), fill="#332e2b")
    # 宮, drawn as a single character for a generic shrine plaque.
    stencil(draw, (3, 3), (
        "....#.....",
        ".########.",
        ".#......#.",
        "...####...",
        "...#..#...",
        "...####...",
        "....#.....",
        "..######..",
        "..#....#..",
        "..######..",
    ), "#d9ae6d")
    return image


def hemp_tile():
    image = tile(HEMP[1])
    draw = ImageDraw.Draw(image)
    draw.line((0, 0, 15, 0), fill=HEMP[2])
    draw.rectangle((0, 10, 15, 15), fill=HEMP[0])
    # The braid has a four-pixel period and wraps across joined ends.
    for x in range(-4, 18, 4):
        draw.line((x, 0, x + 1, 4, x + 3, 8, x + 4, 13), fill=HEMP[0])
        draw.line((x + 1, 1, x + 2, 4, x + 4, 8), fill=HEMP[2])
        draw.point((x + 2, 3), fill=HEMP[3])
    return image


def paper_tile():
    image = tile()
    draw = ImageDraw.Draw(image)
    draw.polygon(
        [(3, 0), (7, 0), (7, 4), (10, 4), (10, 8), (13, 8),
         (13, 12), (15, 12), (15, 15), (9, 15), (9, 12), (6, 12),
         (6, 9), (3, 9), (3, 4), (1, 4), (1, 2), (3, 2)],
        fill=PAPER[2],
    )
    for x, y in ((3, 4), (6, 8), (9, 12)):
        draw.line((x, y, x + 3, y), fill=PAPER[0])
        draw.line((x + 1, y + 1, x + 3, y + 1), fill=PAPER[1])
    draw.line((4, 1, 6, 1), fill=PAPER[3])
    return image


def offering_tile():
    image = tile(WOOD[2])
    patches(image, 875, (WOOD[1], WOOD[3]), 18)
    draw = ImageDraw.Draw(image)
    for x in (0, 14):
        draw.rectangle((x, 0, x + 1, 11), fill=WOOD[0])
        draw.point((x + 1, 2), fill="#a59a78")
        draw.point((x + 1, 9), fill="#a59a78")
    draw.line((2, 1, 13, 1), fill=WOOD[3])
    draw.line((2, 10, 13, 10), fill=WOOD[1])
    draw.rectangle((0, 12, 15, 15), fill=WOOD[1])
    draw.line((0, 12, 15, 12), fill=WOOD[3])
    draw.line((2, 14, 6, 14), fill=WOOD[2])
    draw.line((10, 14, 13, 14), fill=WOOD[2])
    draw.rectangle((12, 14, 15, 15), fill="#30231b")
    return image


def ema_tile():
    image = tile()
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 15, 3), fill=WOOD[1])
    draw.line((0, 0, 15, 0), fill=WOOD[3])
    draw.line((1, 2, 5, 2), fill=WOOD[2])
    draw.line((9, 2, 13, 2), fill=WOOD[2])
    # Two rows of five-sided wooden tablets and their ties, in one cutout.
    for x, y, color in ((0, 7, "#d6ad70"), (6, 7, "#c79760"), (12, 6, "#ddba83"),
                        (3, 12, "#d6ad70"), (9, 12, "#c79760")):
        draw.line((x + 1, y - 2, x + 1, y), fill="#e1cf9c")
        draw.polygon([(x, y + 1), (x + 1, y), (x + 2, y),
                      (x + 3, y + 1), (x + 3, y + 3), (x, y + 3)], fill=color)
        draw.line((x, y + 3, x + 3, y + 3), fill="#a1734c")
        draw.point((x + 1, y + 1), fill=WOOD[0])
    return image


def sand_tile(corner=False):
    image = tile(SAND[2])
    rng = random.Random(503)
    colors = [ImageColor.getcolor(color, "RGBA") for color in SAND]
    for y in range(16):
        for x in range(16):
            if corner:
                across = math.hypot(x + 0.5, 15.5 - y)
            else:
                across = y + 0.5
            offset = min(abs(across - radius) for radius in (2, 6, 10, 14))
            color = colors[0] if offset < 0.8 else colors[2]
            if 0 < x < 15 and 0 < y < 15 and rng.randrange(7) == 0:
                color = colors[1] if offset < 0.8 else colors[3]
            image.putpixel((x, y), color)
    return image


def textures():
    shaft, beam, cap = lacquer()
    black, stone = stone_atlases()
    sand_side = tile(SAND[1])
    patches(sand_side, 877, (SAND[0], SAND[2]), 44, runs=(1, 1, 2))
    return {
        "e3_torii_lacquer": shaft,
        "e3_torii_beam": beam,
        "e3_torii_cap": cap,
        "e3_torii_stone": black,
        "e3_torii_plaque": plaque_tile(),
        "e3_shimenawa": hemp_tile(),
        "e3_shide": paper_tile(),
        "e3_stone_lantern": stone,
        "e3_offering_box": offering_tile(),
        "e3_ema_rack": ema_tile(),
        "e3_white_sand_side": sand_side,
        "e3_white_sand_straight": sand_tile(),
        "e3_white_sand_corner": sand_tile(corner=True),
    }


def box(start, end, material, uv=FULL_UV, *, sides=None, overrides=None, rotation=None):
    faces = {direction: face(material, uv) for direction in FACES}
    if sides:
        faces.update(dict.fromkeys(SIDES, sides))
    faces.update(overrides or {})
    element = {"from": start, "to": end, "faces": faces}
    if rotation:
        element["rotation"] = rotation
    return element


def plane(start, end, material, uv=FULL_UV):
    x0, y0, z0 = start
    x1, y1, _ = end
    u0, v0, u1, v1 = uv
    return {
        "from": (x0, y0, z0), "to": (x1, y1, z0),
        "faces": {"north": face(material, (u1, v0, u0, v1)), "south": face(material, uv)},
    }


def block(material, parts, **options):
    materials = (material,) if isinstance(material, str) else material
    return {
        "parent": "minecraft:block/block",
        "textures": {"particle": "#" + materials[0],
                     **{name: "beatjap:block/e3_" + name for name in materials}},
        **options,
        "elements": parts,
    }


def rotation(axis, angle, origin):
    return {"origin": origin, "axis": axis, "angle": angle}


def pillar(y0=0, y1=16):
    return box((4.5, y0, 4.5), (11.5, y1, 11.5), "torii_lacquer",
               sides=face("torii_lacquer", (0, 16 - y1, 16, 16 - y0)))


def torii_base():
    return block("torii_stone", [
        box((1.5, 0, 1.5), (14.5, 3, 14.5), "torii_stone", (0, 0, 13, 13),
            sides=face("torii_stone", (0, 2, 13, 5))),
        box((3, 3, 3), (13, 6, 13), "torii_stone", (1, 1, 11, 11),
            sides=face("torii_stone", (1, 5, 11, 8))),
        box((4.5, 6, 4.5), (11.5, 16, 11.5), "torii_stone", (0, 5, 7, 15)),
    ])


def beam_span(part, outer, hinge):
    # The ends overlap the straight span by half a texel at the join.
    if part == "left":
        return outer, 16.65, rotation("z", -8.5, (16, hinge, 8))
    if part == "right":
        return -0.65, 16 - outer, rotation("z", 8.5, (0, hinge, 8))
    return 0, 16, None


def upper_beam(part):
    x0, x1, swivel = beam_span(part, 4.5, 10.6)
    cap_x0 = x0 - 0.6 if part == "left" else x0
    cap_x1 = x1 + 0.6 if part == "right" else x1
    parts = [
        box((x0, 5.5, 3.9), (x1, 10.6, 12.1), "torii_beam", rotation=swivel),
        box((cap_x0, 10.6, 2.9), (cap_x1, 13, 13.1), "torii_cap", rotation=swivel),
    ]
    if part == "post":
        parts.append(pillar(y1=5.5))
    return block(("torii_beam", "torii_cap", "torii_lacquer"), parts)


def nuki(part):
    x0, x1 = {"left": (9, 16), "right": (0, 7)}.get(part, (0, 16))
    parts = [box((x0, 12, 5.6), (x1, 16, 10.4), "torii_beam")]
    if part == "post":
        parts.append(pillar())
    return block(("torii_beam", "torii_lacquer"), parts)


def plaque():
    parts = [
        box((5.4, 0, 5.4), (10.6, 21.5, 10.6), "torii_lacquer"),
        box((3.6, 2.8, 10.55), (12.4, 17.8, 11.65), "torii_plaque",
            overrides={"west": face("torii_plaque", (0, 0, 1, 16)),
                       "east": face("torii_plaque", (0, 0, 1, 16)),
                       "up": face("torii_plaque", (0, 0, 16, 1)),
                       "down": face("torii_plaque", (0, 0, 16, 1))}),
    ]
    return block(("torii_plaque", "torii_lacquer"), parts)


def shimenawa(center=False):
    material = "shimenawa"
    if not center:
        return block(material, [box((0, 3, 6.5), (16, 6, 9.5), material)])
    parts = [
        box((0, 3, 6.5), (5.65, 6, 9.5), material, (0, 0, 6, 16),
            rotation=rotation("z", -10, (0, 4.5, 8))),
        box((5.05, 1.9, 6.15), (10.95, 5.08, 9.85), material, (5, 0, 11, 16)),
        box((10.35, 3, 6.5), (16, 6, 9.5), material, (10, 0, 16, 16),
            rotation=rotation("z", 10, (16, 4.5, 8))),
        box((7.05, 1.6, 5.95), (8.95, 5.4, 10.05), material, (2, 0, 5, 16)),
    ]
    return block(material, parts)


def lantern(tall):
    material = "stone_lantern"
    aperture = face(material, (10, 0, 16, 6))

    def stone(x0, x1, y0, y1, side_uv=(0, 0, 9, 6)):
        return box((x0, y0, x0), (x1, y1, x1), material, (0, 6, 10, 16),
                   sides=face(material, side_uv))

    if tall:
        parts = [
            stone(2.8, 13.2, 0, 2), stone(4.3, 11.7, 2, 4),
            stone(6, 10, 4, 13.6, (1, 5, 5, 15)),
        ]
        sill, roof, rim = 13.6, 20.4, 2
    else:
        parts = [box((x, 0, z), (x + 2.3, 3.3, z + 2.3), material, (0, 5, 4, 10))
                 for x in (3.65, 10.05) for z in (3.65, 10.05)]
        sill, roof, rim = 3.3, 10.1, 0.8

    parts += [
        stone(3.75, 12.25, sill, sill + 1.55),
        box((5, sill + 1.55, 5), (11, roof, 11), material, (0, 6, 10, 16), sides=aperture),
        stone(rim, 16 - rim, roof, roof + 1.35, (0, 6, 10, 8)),
        stone(rim + 1.7, 14.3 - rim, roof + 1.35, roof + 2.9, (0, 0, 9, 4)),
        stone(6.5, 9.5, roof + 2.9, roof + 4.7, (1, 8, 5, 12)),
    ]
    return block(material, parts)


def offering_box():
    material = "offering_box"
    rail = (0, 12, 12, 14)
    body = box((1.5, 1.7, 3), (14.5, 8.9, 13), material, (0, 0, 16, 12),
               overrides={"up": face(material, (13, 14, 15, 16)),
                          "west": face(material, (2, 0, 13, 12)),
                          "east": face(material, (2, 0, 13, 12))})
    parts = [
        box((2.4, 0, 3.5), (4.3, 1.7, 12.5), material, rail),
        box((11.7, 0, 3.5), (13.6, 1.7, 12.5), material, rail),
        body,
        box((1, 8.9, 2.5), (15, 11.3, 4.25), material, rail),
        box((1, 8.9, 11.75), (15, 11.3, 13.5), material, rail),
    ]
    for x in (1, 4.4, 7.7, 11, 13.6):
        parts.append(box((x, 9.1, 4.25), (x + 1.4, 11.3, 11.75), material, rail))
    return block(material, parts)


def ema_rack():
    material = "ema_rack"
    post = (4, 0, 8, 4)
    rail = (0, 0, 16, 4)
    return block(material, [
        box((1, 0, 6.2), (3, 17.8, 9.2), material, post),
        box((13, 0, 6.2), (15, 17.8, 9.2), material, post),
        box((2.5, 13.15, 7), (13.5, 14.5, 9), material, rail),
        box((2.5, 7.95, 7), (13.5, 9.2, 9), material, rail),
        box((0, 17.35, 5), (16, 19.1, 10.8), material, rail),
        plane((2.15, 4, 9.35), (13.85, 15.65, 9.35), material, (0, 4, 16, 16)),
    ], ambientocclusion=False)


def sand_block(material):
    return {
        "parent": "minecraft:block/cube_bottom_top",
        "textures": {"side": "beatjap:block/e3_white_sand_side",
                     "bottom": "beatjap:block/e3_white_sand_side",
                     "top": "beatjap:block/e3_" + material},
    }


def torii_icon(kind):
    sprite = tile()
    draw = ImageDraw.Draw(sprite)
    if kind == "pillar":
        draw.polygon([(5, 2), (9, 1), (11, 3), (11, 13), (8, 15), (5, 14)], fill=RED[0])
        draw.rectangle((5, 3, 8, 13), fill=RED[1])
        draw.line((6, 3, 6, 12), fill=RED[2])
        draw.line((6, 2, 9, 2), fill=RED[3])
    elif kind == "base":
        draw.polygon([(1, 11), (8, 8), (14, 11), (14, 13), (8, 15), (1, 13)], fill=BLACK_STONE[0])
        draw.polygon([(1, 11), (8, 8), (14, 11), (8, 13)], fill=BLACK_STONE[3])
        draw.polygon([(4, 8), (8, 6), (12, 8), (12, 10), (8, 12), (4, 10)], fill=BLACK_STONE[2])
        draw.polygon([(5, 3), (8, 2), (10, 3), (10, 9), (8, 10), (5, 8)], fill=BLACK_STONE[0])
        draw.rectangle((5, 4, 7, 8), fill=BLACK_STONE[2])
        draw.line((6, 3, 9, 3), fill=BLACK_STONE[3])
    elif kind == "upper":
        draw.polygon([(1, 6), (5, 8), (10, 7), (14, 4), (14, 8), (11, 10),
                      (5, 11), (1, 9)], fill=RED[0])
        draw.line((2, 8, 5, 10, 10, 9, 13, 7), fill=RED[2], width=2)
        draw.polygon([(0, 5), (5, 7), (10, 6), (15, 3), (15, 5), (11, 8),
                      (5, 9), (0, 7)], fill=CAP[0])
        draw.line((0, 5, 5, 7, 10, 6, 15, 3), fill=CAP[3])
    elif kind == "nuki":
        draw.polygon([(1, 9), (12, 4), (14, 5), (14, 7), (3, 12), (1, 11)], fill=RED[0])
        draw.line((2, 9, 12, 5), fill=RED[3], width=2)
        draw.line((3, 10, 13, 6), fill=RED[1])
    else:
        draw.rectangle((6, 0, 9, 15), fill=RED[0])
        draw.line((6, 1, 6, 14), fill=RED[2])
        plaque = plaque_tile().resize((8, 12), NEAREST)
        sprite.paste(plaque, (4, 2), plaque)
    return sprite


def rope_icon(center=False):
    sprite = tile()
    draw = ImageDraw.Draw(sprite)
    if center:
        curve = (1, 6, 5, 8, 10, 8, 14, 6)
    else:
        curve = (1, 9, 14, 6)
    draw.line(curve, fill=HEMP[0], width=5)
    draw.line(tuple(value - 1 if index % 2 else value for index, value in enumerate(curve)),
              fill=HEMP[2], width=2)
    for x in (2, 5, 8, 11, 14):
        y = (5 + min(x, 15 - x) // 2) if center else (8 - x // 5)
        draw.line((x - 1, y, x + 1, y + 2), fill=HEMP[1])
    if center:
        draw.rectangle((7, 6, 8, 10), fill=HEMP[1])
        draw.line((7, 6, 7, 9), fill=HEMP[3])
    return sprite


def lantern_icon(tall):
    sprite = tile()
    draw = ImageDraw.Draw(sprite)
    y = 1 if tall else 3
    if tall:
        draw.rectangle((4, 13, 11, 14), fill=GRANITE[0])
        draw.rectangle((6, 8, 9, 12), fill=GRANITE[1])
        draw.line((6, 9, 6, 12), fill=GRANITE[2])
    else:
        for x in (4, 9):
            draw.rectangle((x, 10, x + 2, 13), fill=GRANITE[0])
            draw.line((x, 11, x, 12), fill=GRANITE[2])
    draw.rectangle((4, y + 7, 11, y + 8), fill=GRANITE[2])
    draw.rectangle((5, y + 3, 10, y + 6), fill="#4a4539")
    draw.rectangle((7, y + 4, 8, y + 6), fill="#d38f49")
    draw.point((8, y + 4), fill="#ffdf8c")
    margin = 2 if tall else 1
    draw.polygon([(margin, y + 2), (5, y), (10, y), (15 - margin, y + 2),
                  (15 - margin, y + 3), (margin, y + 3)], fill=GRANITE[0])
    draw.line((margin, y + 2, 5, y, 10, y, 15 - margin, y + 2), fill=GRANITE[2])
    draw.line((7, y, 8, max(0, y - 1)), fill=GRANITE[3])
    return sprite


def furniture_icon(kind):
    sprite = tile()
    draw = ImageDraw.Draw(sprite)
    if kind == "offering":
        draw.rectangle((3, 11, 5, 14), fill=WOOD[0])
        draw.rectangle((11, 10, 13, 13), fill=WOOD[0])
        draw.polygon([(1, 6), (10, 7), (14, 4), (14, 11), (10, 13), (1, 11)], fill=WOOD[0])
        draw.polygon([(2, 6), (9, 7), (9, 11), (2, 10)], fill=WOOD[2])
        draw.line((2, 8, 8, 9), fill=WOOD[1])
        draw.polygon([(1, 6), (5, 3), (14, 4), (10, 7)], fill="#3a2a21")
        for x in (1, 4, 7, 10):
            draw.line((x, 6 + (x >= 7), x + 4, 3 + (x >= 7)), fill=WOOD[3])
    else:
        draw.rectangle((2, 3, 3, 14), fill=WOOD[0])
        draw.rectangle((12, 3, 13, 14), fill=WOOD[0])
        draw.rectangle((1, 2, 14, 3), fill=WOOD[2])
        draw.line((2, 2, 13, 2), fill=WOOD[3])
        draw.line((3, 6, 12, 6), fill=WOOD[1])
        draw.line((3, 10, 12, 10), fill=WOOD[1])
        for x, y in ((4, 6), (8, 6), (5, 10), (9, 10)):
            draw.polygon([(x, y + 1), (x + 1, y), (x + 2, y + 1),
                          (x + 2, y + 2), (x, y + 2)], fill="#d6ad70")
            draw.point((x + 1, y + 2), fill="#a1734c")
    return sprite


def sand_icon(corner):
    sprite = tile()
    draw = ImageDraw.Draw(sprite)
    draw.polygon([(0, 5), (8, 2), (15, 5), (15, 11), (8, 14), (0, 11)], fill=SAND[0])
    draw.polygon([(0, 6), (8, 9), (8, 14), (0, 11)], fill=SAND[1])
    draw.polygon([(0, 5), (8, 2), (15, 5), (8, 9)], fill=SAND[3])
    for x in (0, 3, 6):
        if corner:
            draw.line((x + 1, 5 + x // 3, x + 4, 4 + x // 3, x + 6, 4 + x // 3),
                      fill=SAND[0])
        else:
            draw.line((x + 1, 5 + x // 3, x + 8, 3 + x // 3), fill=SAND[0])
    return sprite


@dataclass
class Spec:
    name: str
    zh: str
    en: str
    group: str
    models: dict
    icon: Image.Image
    tile: str
    facing: bool = False
    tile_uv: tuple = tuple(FULL_UV)

    @property
    def block_id(self):
        return "e3_" + self.name

    def model_id(self, part="center"):
        return self.block_id if part == "center" else self.block_id + "_" + part

    def blockstate(self):
        variants = {}
        for part in self.models:
            for facing, angle in (FACINGS.items() if self.facing else (("", 0),)):
                properties = [f"facing={facing}"] if facing else []
                if len(self.models) > 1:
                    properties.append(f"part={part}")
                variant = {"model": "beatjap:block/" + self.model_id(part)}
                if angle:
                    variant["y"] = angle
                variants[",".join(properties)] = variant
        return {"variants": variants}


def specs(tiles):
    parts = ("center", "left", "right", "post")
    return [
        Spec("torii_pillar", "鸟居朱柱", "Torii Vermilion Pillar", "TORII",
             {"center": block("torii_lacquer", [pillar()])}, torii_icon("pillar"), "torii_lacquer"),
        Spec("torii_stone_base", "鸟居黑色石座", "Torii Black Stone Base", "TORII",
             {"center": torii_base()}, torii_icon("base"), "torii_stone"),
        Spec("torii_upper_beam", "鸟居上横梁", "Torii Upper Beam", "TORII",
             {part: upper_beam(part) for part in parts}, torii_icon("upper"), "torii_cap", True),
        Spec("torii_nuki", "鸟居贯", "Torii Tie Beam", "TORII",
             {part: nuki(part) for part in parts}, torii_icon("nuki"), "torii_beam", True),
        Spec("torii_plaque", "鸟居额束", "Torii Plaque Strut", "TORII",
             {"center": plaque()}, torii_icon("plaque"), "torii_plaque", True),
        Spec("shimenawa_straight", "注连绳直段", "Shimenawa Straight", "SHRINE FITTINGS",
             {"center": shimenawa()}, rope_icon(), "shimenawa", True),
        Spec("shimenawa_center", "注连绳居中段", "Shimenawa Center", "SHRINE FITTINGS",
             {"center": shimenawa(center=True)}, rope_icon(center=True), "shimenawa", True),
        Spec("shide", "纸垂", "Shide Paper Streamer", "SHRINE FITTINGS",
             {"center": block("shide", [plane((3.5, 3.25, 8), (12.5, 19.5, 8), "shide")],
                              ambientocclusion=False)}, tiles["e3_shide"].copy(), "shide", True),
        Spec("stone_lantern_tall", "高石灯笼", "Tall Stone Lantern", "SHRINE FITTINGS",
             {"center": lantern(tall=True)}, lantern_icon(tall=True), "stone_lantern",
             tile_uv=(0, 6, 10, 16)),
        Spec("stone_lantern_low", "低石灯笼", "Low Stone Lantern", "SHRINE FITTINGS",
             {"center": lantern(tall=False)}, lantern_icon(tall=False), "stone_lantern",
             tile_uv=(0, 6, 10, 16)),
        Spec("offering_box", "赛钱箱", "Shrine Offering Box", "SHRINE FITTINGS",
             {"center": offering_box()}, furniture_icon("offering"), "offering_box", True),
        Spec("ema_rack", "绘马架", "Ema Rack", "COURTYARD",
             {"center": ema_rack()}, furniture_icon("ema"), "ema_rack", True),
        Spec("white_sand_straight", "枯山水白砂直纹", "Raked White Sand Straight", "COURTYARD",
             {"center": sand_block("white_sand_straight")}, sand_icon(corner=False),
             "white_sand_straight", True),
        Spec("white_sand_corner", "枯山水白砂转角", "Raked White Sand Corner", "COURTYARD",
             {"center": sand_block("white_sand_corner")}, sand_icon(corner=True),
             "white_sand_corner", True),
    ]


class Vanilla:
    """Resolve the few vanilla block models reused in the preview."""

    def __init__(self, archive):
        self.archive = archive
        self.models = {}
        self.tiles = {}

    def json(self, path):
        return json.loads(self.archive.read("assets/minecraft/" + path + ".json"))

    def image(self, path):
        return Image.open(BytesIO(self.archive.read("assets/minecraft/textures/" + path + ".png"))).convert("RGBA")

    def model(self, path):
        path = path.removeprefix("minecraft:")
        if path not in self.models:
            current = self.json("models/" + path)
            parent = self.model(current["parent"]) if "parent" in current else {}
            self.models[path] = {**parent, **current,
                                 "textures": {**parent.get("textures", {}), **current.get("textures", {})}}
        return self.models[path]

    def block(self, name):
        return self.model("block/" + name)

    def stair(self, name, facing):
        state = self.json("blockstates/" + name)
        variant = state["variants"][f"facing={facing},half=bottom,shape=straight"]
        return self.model(variant["model"]), variant.get("y", 0)

    def texture(self, path):
        if path not in self.tiles:
            image = self.image(path.removeprefix("minecraft:"))
            self.tiles[path] = image.crop((0, 0, 16, 16))
        return self.tiles[path]


DAYLIGHT = {"up": 1.05, "down": 0.58, "south": 0.91, "north": 0.76, "east": 0.74, "west": 0.81}


class PreviewRender:
    def __init__(self, size, origin, block_size, tiles, vanilla, yaw=45, elevation=30):
        self.image = Image.new("RGBA", size)
        self.depths = [[-math.inf] * size[0] for _ in range(size[1])]
        self.origin = origin
        self.scale = block_size / 16
        self.tiles = tiles
        self.vanilla = vanilla
        self.sin_yaw, self.cos_yaw = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
        self.sin_elevation = math.sin(math.radians(elevation))
        self.cos_elevation = math.cos(math.radians(elevation))

    def project(self, point):
        x, y, z = point
        distance = x * self.sin_yaw + z * self.cos_yaw
        horizontal = x * self.cos_yaw - z * self.sin_yaw
        vertical = self.sin_elevation * distance - self.cos_elevation * y
        return (self.origin[0] + self.scale * horizontal,
                self.origin[1] + self.scale * vertical,
                self.cos_elevation * distance + self.sin_elevation * y)

    def draw(self, model, offset=(0, 0, 0), yaw=0):
        if "elements" not in model:
            parent = self.vanilla.model(model["parent"])
            model = {**parent, **model, "textures": {**parent["textures"], **model["textures"]}}
        materials = model["textures"]
        facing = rotation("y", -yaw, (8, 8, 8))
        for part in model["elements"]:
            vertices = face_vertices(part)
            for direction, surface in part["faces"].items():
                texture_id = surface["texture"]
                while texture_id.startswith("#"):
                    texture_id = materials[texture_id[1:]]
                texture = self.tiles.get(texture_id)
                if texture is None:
                    texture = self.vanilla.texture(texture_id)
                projected = []
                for point in vertices[direction]:
                    if "rotation" in part:
                        point = rotate(point, part["rotation"])
                    if yaw:
                        point = rotate(point, facing)
                    projected.append(self.project(tuple(a + b for a, b in zip(point, offset))))
                side = part.get("shade_direction_override", direction)
                if side in ("south", "west", "north", "east"):
                    sides = ("south", "west", "north", "east")
                    side = sides[(sides.index(side) + yaw // 90) % 4]
                light = DAYLIGHT[side]
                if surface.get("uv") == (10, 0, 16, 6) and texture_id == "beatjap:block/e3_stone_lantern":
                    light = max(0.96, light)
                paint_face(self.image, self.depths, projected, texture, surface.get("uv", FULL_UV), min(1, light))


def font(size):
    return ImageFont.load_default(size=size)


def paste_centered(sheet, image, center, max_size=None):
    image = image.crop(image.getbbox())
    if max_size:
        image.thumbnail(max_size, NEAREST)
    xy = (center[0] - image.width // 2, center[1] - image.height // 2)
    sheet.paste(image, xy, image)


def repeat_tile(texture, scale=2):
    sample = texture.resize((16 * scale, 16 * scale), NEAREST)
    image = Image.new("RGBA", (sample.width * 3, sample.height * 3))
    for y in range(3):
        for x in range(3):
            image.paste(sample, (x * sample.width, y * sample.height))
    return image


def card_frame(draw, xy, group, title):
    x, y = xy
    draw.rounded_rectangle((x, y, x + 337, y + 244), radius=8, fill="#292e2b", outline="#40463d")
    draw.text((x + 15, y + 12), group, font=font(11), fill="#d3aa75")
    draw.text((x + 15, y + 29), title, font=font(23), fill="#f3eadb")


def make_catalog(spec_list, tiles, vanilla, preview_tiles, output):
    sheet = Image.new("RGB", (1456, 1160), "#1b211e")
    draw = ImageDraw.Draw(sheet)
    draw.text((32, 17), "BEATJAP  /  E3", font=font(14), fill="#d3aa75")
    draw.text((30, 35), "Shrine blocks", font=font(43), fill="#f3eadb")
    draw.text((1421, 50), "14 BLOCKS  /  MINECRAFT 26.3", anchor="ra", font=font(16), fill="#c5c8b6")
    draw.line((32, 93, 1423, 93), fill="#4a5045")

    for i, spec in enumerate(spec_list):
        x, y = 32 + i % 4 * 352, 109 + i // 4 * 258
        card_frame(draw, (x, y), spec.group, spec.en)
        panel = PreviewRender((232, 230), (116, 171), 99, preview_tiles, vanilla)
        panel.draw(spec.models["center"], offset=(-8, 0, -8))
        paste_centered(sheet, panel.image, (x + 117, y + 143), (191, 145))
        if spec.name == "torii_upper_beam":
            # Use actual end variants in the assembly card below.
            draw.text((x + 117, y + 224), "CENTER SECTION", anchor="mm", font=font(10), fill="#aeb3a2")
        tile_image = tiles["e3_" + spec.tile]
        if spec.tile_uv != tuple(FULL_UV):
            tile_image = tile_image.crop(spec.tile_uv)
        repeated = repeat_tile(tile_image)
        draw.rectangle((x + 223, y + 66, x + 320, y + 163), fill="#202621", outline="#484e42")
        sheet.paste(repeated, (x + 224, y + 67), repeated)
        draw.text((x + 224, y + 170), "3 × 3 TILE", font=font(10), fill="#b8bcab")
        draw.rounded_rectangle((x + 223, y + 189, x + 263, y + 229), radius=4,
                               fill="#353c34", outline="#50594b")
        sprite = spec.icon.resize((32, 32), NEAREST)
        sheet.paste(sprite, (x + 228, y + 194), sprite)
        draw.text((x + 271, y + 202), "ITEM", font=font(11), fill="#e9e0cd")
        draw.text((x + 271, y + 216), "16 × 16", font=font(10), fill="#b8bcab")

    x, y = 32 + 2 * 352, 109 + 3 * 258
    card_frame(draw, (x, y), "TORII", "Joined beam sections")
    by_name = {spec.name: spec for spec in spec_list}
    panel = PreviewRender((349, 190), (35, 60), 66, preview_tiles, vanilla, yaw=23, elevation=19)
    for j, part in enumerate(("left", "post", "center", "post", "right")):
        panel.draw(by_name["torii_upper_beam"].models[part], (j * 16, 12, 0))
        panel.draw(by_name["torii_nuki"].models[part], (j * 16, -6, 0))
    paste_centered(sheet, panel.image, (x + 169, y + 143), (308, 145))
    draw.text((x + 169, y + 222), "END  /  POST  /  CENTER  /  POST  /  END", anchor="mm",
              font=font(11), fill="#b8bcab")

    x += 352
    card_frame(draw, (x, y), "COURTYARD", "Joined rake lines")
    layout = Image.new("RGB", (48, 48), "#353b35")
    for col, row, turn in ((0, 0, 0), (1, 0, 0), (2, 0, 0), (2, 1, 1), (2, 2, 1)):
        name = "corner" if col == 2 and row == 0 else "straight"
        texture = tiles["e3_white_sand_" + name]
        if turn:
            texture = texture.transpose(Image.Transpose.ROTATE_90)
        layout.paste(texture, (col * 16, row * 16))
    sheet.paste(layout.resize((144, 144), NEAREST), (x + 97, y + 64))
    draw.text((x + 169, y + 224), "STRAIGHT  /  QUARTER TURN  /  STRAIGHT", anchor="mm",
              font=font(11), fill="#b8bcab")
    sheet.save(output / "gap_e3.png")
