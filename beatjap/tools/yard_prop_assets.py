"""Generate the R5 yard props, language fragment, and Minecraft 26.3 previews."""

import math
import os
import random
import sys
from argparse import ArgumentParser
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont, ImageOps

# Isolated Python does not add the script directory to its import path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from farm_door_assets import FACE_LIGHT, Face, Stage, face_corners, render, steve, template, vanilla_image
from fortification_assets import rotate, put_json


MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjap"
PREVIEW = MOD.parent / "_preview"
NEAREST = Image.Resampling.NEAREST
DIRECTIONS = ("north", "east", "south", "west")
FULL_UV = (0, 0, 16, 16)
STONE = ("#65706a", "#747e76", "#818b80")
WOOD = ("#624730", "#79573a", "#896744")
EARTH = ("#957152", "#a4805e", "#b18e6e")
REED = ("#927644", "#aa8c53", "#b9995f")


@dataclass(frozen=True)
class Prop:
    name: str
    zh: str
    en: str
    particle: str
    swatches: tuple[str, str]
    elements: list
    fire: dict | None = None


def field(seed, palette, clusters=18):
    """Lay down short, irregular color clusters that can cross a tile edge."""
    rng = random.Random(seed)
    tile = Image.new("RGB", (16, 16), palette[1])
    draw = ImageDraw.Draw(tile)
    shapes = (
        ((0, 0), (1, 0), (2, 0), (0, 1), (1, 1)),
        ((0, 0), (1, 0), (1, 1), (2, 1), (3, 1)),
        ((0, 0), (0, -1), (1, -1), (1, -2)),
        ((0, 0), (1, 0), (2, 0)),
    )
    for index in range(clusters):
        x, y = rng.randrange(16), rng.randrange(16)
        pixels = rng.choice(shapes)
        draw.point([((x + dx) % 16, (y + dy) % 16) for dx, dy in pixels],
                   fill=palette[0 if index % 2 else 2])
    return tile


def well_tiles(tiles):
    masonry = field(501, STONE, 21)
    draw = ImageDraw.Draw(masonry)
    for y, joints in ((0, (1, 9)), (4, (5, 12)), (8, (3, 10)), (12, (6, 13))):
        draw.line((0, y + 3, 15, y + 3), fill="#545c55")
        draw.line((0, y, 15, y), fill="#858d80")
        for x in joints:
            draw.line((x, y, x, y + 2), fill="#545c55")
            draw.line((x + 1, y + 1, x + 1, y + 2), fill="#818b80")
    for cells in (((2, 2), (3, 2), (2, 3), (3, 3), (4, 3), (4, 4), (5, 4)),
                  ((11, 9), (12, 9), (11, 10), (10, 11), (11, 11), (12, 11), (13, 12)),
                  ((1, 13), (1, 14), (2, 14), (2, 15), (3, 15), (2, 0), (3, 0))):
        draw.point(cells, fill="#61724e")
        draw.point(cells[:2], fill="#75815b")

    cap = field(502, ("#747d74", "#869085", "#98a094"), 21)
    draw = ImageDraw.Draw(cap)
    for line in ((1, 7, 4, 7), (12, 9, 14, 9), (9, 1, 9, 4), (6, 12, 6, 14)):
        draw.line(line, fill="#58635b")
    for line in ((1, 1, 14, 1), (1, 2, 1, 14), (5, 12, 11, 12), (12, 5, 12, 11)):
        draw.line(line, fill="#a0a89a")
    draw.line((4, 4, 11, 4, 11, 11, 4, 11, 4, 4), fill="#68736b")
    draw.point([(2, 5), (3, 5), (3, 6), (3, 10), (12, 12), (13, 12), (13, 13)], fill="#73845d")

    shaft = field(503, ("#353e3e", "#424d49", "#4b5550"), 20)
    water = field(504, ("#233b41", "#29454a", "#304e51"), 16)
    draw = ImageDraw.Draw(water)
    draw.line((5, 6, 8, 6), fill="#406164")
    draw.line((8, 8, 10, 8), fill="#36595b")

    bucket = field(505, ("#7b5336", "#976747", "#a97c54"), 17)
    draw = ImageDraw.Draw(bucket)
    for x in (2, 4, 7, 11, 13):
        draw.line((x, 0, x, 15), fill="#654731")
    for y in (12, 15):
        draw.line((0, y, 15, y), fill="#444845")
        draw.point([(0, y), (6, y), (10, y)], fill="#686f64")
    mouth = bucket.copy()
    draw = ImageDraw.Draw(mouth)
    draw.rectangle((6, 6, 9, 9), fill="#9a7550")
    draw.rectangle((7, 7, 8, 8), fill="#3a2d26")
    draw.line((6, 6, 9, 6), fill="#bea077")

    tiles.update(well_masonry=masonry, well_cap=cap, well_shaft=shaft, well_water=water,
                 well_bucket=bucket, well_bucket_top=mouth)


def mill_tiles(tiles):
    bedstone = field(520, ("#65716c", "#78857c", "#89968a"), 23)
    draw = ImageDraw.Draw(bedstone)
    draw.point([(3, 12), (4, 12), (4, 13), (5, 13), (10, 14), (11, 14), (11, 15), (12, 15)],
               fill="#69795c")
    bed = bedstone.copy()
    draw = ImageDraw.Draw(bed)
    draw.line((4, 3, 11, 3, 13, 5, 13, 10, 11, 12, 4, 12, 2, 10, 2, 5, 4, 3),
              fill="#68746d")
    draw.line((4, 12, 11, 12, 13, 10), fill="#909b8f")
    draw.line((4, 6, 6, 5, 9, 5, 11, 6), fill="#849185")
    draw.point([(5, 10), (6, 10), (11, 8), (11, 9), (3, 7)], fill="#919a8c")

    roller = field(521, ("#747c74", "#879084", "#959d91"), 24)
    draw = ImageDraw.Draw(roller)
    # Long facets read along the axle; the scored end has a darker center.
    for y, color in ((3, "#727970"), (4, "#969f91"), (11, "#a1a89b"), (12, "#68746b")):
        draw.line((0, y, 15, y), fill=color)
    end = field(522, ("#7a8379", "#8c958a", "#9fa79a"), 23).convert("RGBA")
    draw = ImageDraw.Draw(end)
    draw.line((5, 4, 10, 4, 11, 5, 11, 10, 10, 11, 5, 11, 4, 10, 4, 5, 5, 4), fill="#606c64")
    draw.line((5, 5, 10, 5), fill="#a2ac9e")
    draw.line((5, 10, 10, 10), fill="#78847a")
    draw.rectangle((7, 7, 8, 8), fill="#525e56")
    for x, dx in ((4, 1), (11, -1)):
        for y, dy in ((4, 1), (11, -1)):
            draw.point([(x, y), (x + dx, y), (x, y + dy)], fill=(0, 0, 0, 0))

    rims = field(523, ("#748076", "#879486", "#9aa497"), 22)
    draw = ImageDraw.Draw(rims)
    for y in (6, 10, 14):
        draw.line((0, y, 15, y), fill="#657269")
        draw.line((0, y + 1, 15, y + 1), fill="#a2afa0")
    for x, y in ((0, 8), (4, 12), (7, 8), (11, 12), (14, 8)):
        draw.line((x, y, x + 1, y), fill="#748076")
    draw.point([(3, 13), (4, 13), (4, 14), (5, 14), (12, 12), (12, 13), (13, 13)], fill="#748368")

    top = field(524, ("#838f85", "#98a498", "#aab4a7"), 20)
    draw = ImageDraw.Draw(top)
    draw.line((5, 4, 10, 4, 11, 5, 11, 10, 10, 11, 5, 11, 4, 10, 4, 5, 5, 4),
              fill="#7a877e")
    draw.line((5, 4, 10, 4), fill="#b0baad")
    draw.rectangle((7, 7, 8, 8), fill="#414e46")
    draw.point([(7, 9), (8, 9), (9, 8)], fill="#aeb7a9")
    for line in ((5, 6, 6, 7), (7, 5, 7, 6), (9, 6, 10, 5), (6, 9, 5, 10), (9, 10, 10, 10)):
        draw.line(line, fill="#838f85")
    tiles.update(roller_bedstone=bedstone, roller_bed=bed, roller_drum=roller, roller_end=end,
                 mill_rims=rims, mill_top=top)


def stove_tiles(tiles):
    clay = field(530, EARTH, 24)
    draw = ImageDraw.Draw(clay)
    draw.line((0, 6, 15, 6), fill="#b49372")
    draw.line((0, 14, 15, 14), fill="#866649")
    for x, y in ((2, 8), (12, 8), (6, 12), (14, 11), (8, 4), (1, 3)):
        draw.line((x, y, x + 1, y), fill="#bd9b76")

    face = clay.copy()
    draw = ImageDraw.Draw(face)
    draw.polygon([(4, 14), (4, 10), (5, 9), (5, 8), (10, 8), (10, 9), (11, 10), (11, 14)],
                 fill="#7b5644")
    draw.line((4, 10, 4, 14), fill="#a16e53")
    draw.line((5, 9, 6, 9, 6, 8, 9, 8), fill="#87634d")
    draw.line((11, 11, 11, 13), fill="#8e654e")

    top = field(531, ("#a27b59", "#b08e69", "#bd9b76"), 24)
    draw = ImageDraw.Draw(top)
    draw.polygon([(5, 2), (10, 2), (13, 5), (13, 10), (10, 13), (5, 13), (2, 10), (2, 5)],
                 fill="#654f3d")
    draw.polygon([(5, 3), (10, 3), (12, 5), (12, 10), (10, 12), (5, 12), (3, 10), (3, 5)],
                 fill="#353938")
    draw.line((3, 7, 3, 5, 5, 3, 10, 3, 11, 4), fill="#656762")
    draw.line((4, 11, 5, 12, 10, 12), fill="#252828")

    lid = field(532, ("#98714a", "#ad8556", "#be9764"), 14)
    draw = ImageDraw.Draw(lid)
    for x in (6, 9):
        draw.line((x, 3, x, 12), fill="#7e5c3e")
        draw.line((x + 1, 4, x + 1, 11), fill="#bb9461")
    draw.line((4, 4, 11, 4), fill="#ca9e6b")
    draw.line((4, 11, 11, 11), fill="#806244")

    hearth = field(533, ("#252021", "#302626", "#3e302a"), 23)
    draw = ImageDraw.Draw(hearth)
    draw.line((5, 14, 6, 13, 8, 13, 9, 14, 10, 14), fill="#62534a")
    draw.point([(5, 13), (8, 14), (10, 13)], fill="#4e433d")

    flame = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(flame)
    draw.line((5, 14, 10, 14), fill="#a75232")
    draw.polygon([(5, 13), (5, 12), (6, 12), (6, 10), (7, 11), (8, 11), (8, 12),
                  (9, 12), (9, 11), (10, 12), (10, 14), (6, 14)], fill="#d7652c")
    draw.line((6, 13, 7, 12, 7, 13, 9, 13, 9, 14, 7, 14), fill="#efaa42")
    draw.point([(7, 13), (8, 14)], fill="#ffe197")
    tiles.update(stove_clay=clay, stove_front=face, stove_top=top, stove_lid=lid,
                 stove_hearth=hearth, stove_flame=flame)


def granary_tiles(tiles):
    reed = field(540, REED, 17)
    draw = ImageDraw.Draw(reed)
    # Short over-under strokes advance diagonally and wrap at the face boundaries.
    for y in range(16):
        for x in range(16):
            along = (x - y) % 4
            if along == 0 and (x + y) % 8 < 6:
                draw.point((x, y), fill="#907545")
            if along == 1 and (x + y) % 8 < 5:
                draw.point((x, y), fill="#bfa26b")

    bound = reed.copy()
    draw = ImageDraw.Draw(bound)
    for y in (5, 11):
        draw.line((0, y, 15, y), fill="#776344")
        draw.line((0, y + 1, 15, y + 1), fill="#928054")
        draw.point([(x, y + 1) for x in range(1, 16, 4)], fill="#a48d61")

    thatch = field(541, ("#8f783f", "#a48c4c", "#b59c59"), 18)
    draw = ImageDraw.Draw(thatch)
    for x, y, length in ((0, 1, 5), (2, 6, 8), (4, -1, 5), (6, 8, 5), (8, 2, 7),
                         (10, 10, 6), (12, 3, 5), (14, 6, 7), (15, 12, 6)):
        draw.point([(x, (y + i) % 16) for i in range(length)], fill="#826b3a")
        draw.point([((x + 1) % 16, (y + i) % 16) for i in range(1, length - 1)], fill="#bea462")

    flap = field(542, WOOD, 18)
    draw = ImageDraw.Draw(flap)
    draw.rectangle((6, 6, 10, 9), fill="#806247")
    draw.line((7, 6, 7, 9), fill="#9a7750")
    draw.line((9, 6, 9, 9), fill="#614633")
    draw.line((6, 8, 10, 8), fill="#513d2e")
    draw.point((8, 8), fill="#969077")
    tiles.update(granary_reed=reed, granary_bound=bound, granary_thatch=thatch, granary_flap=flap)


def materials():
    timber = field(550, WOOD, 19)
    draw = ImageDraw.Draw(timber)
    for x, y, length in ((0, 0, 9), (2, 6, 6), (5, 2, 7), (8, 9, 8), (10, 0, 6), (13, 5, 9)):
        draw.point([(x, (y + i) % 16) for i in range(length)], fill="#684b32")
        draw.point([((x + 1) % 16, (y + i) % 16) for i in range(1, length - 1)], fill="#94724d")
    end = field(551, ("#684b32", "#94714d", "#a88358"), 16)
    draw = ImageDraw.Draw(end)
    for inset in (1, 4, 7):
        draw.rectangle((inset, inset, 15 - inset, 15 - inset), outline="#715136")
    rope = field(552, ("#886f4c", "#ab9063", "#bba076"), 14)
    draw = ImageDraw.Draw(rope)
    for y in range(1, 16, 3):
        draw.line((0, y, 15, y), fill="#8f7751")
    iron = field(553, ("#383a39", "#4a4c47", "#646760"), 25)
    tiles = {"timber": timber, "timber_end": end, "rope": rope, "iron": iron}
    well_tiles(tiles)
    mill_tiles(tiles)
    stove_tiles(tiles)
    granary_tiles(tiles)
    return tiles


def surface(material, uv, rotation=0):
    face = {"texture": "#" + material, "uv": uv}
    if rotation:
        face["rotation"] = rotation
    return face


def box(start, end, material, overrides=None):
    x0, y0, z0 = start
    x1, y1, z1 = end
    # Crop rather than stretch. Taller elements carry one texel per model unit too.
    v0 = max(0, 16 - y1)
    v1 = v0 + y1 - y0
    uv = {
        "north": (16 - x1, v0, 16 - x0, v1), "south": (x0, v0, x1, v1),
        "west": (z0, v0, z1, v1), "east": (16 - z1, v0, 16 - z0, v1),
        "up": (x0, z0, x1, z1), "down": (x0, 16 - z1, x1, 16 - z0),
    }
    faces = {side: surface(material, rectangle) for side, rectangle in uv.items()}
    faces.update(overrides or {})
    return {"from": start, "to": end, "faces": faces}


def beam(start, end, axis):
    part = box(start, end, "timber")
    dx, dy, dz = (b - a for a, b in zip(start, end))
    if axis == "x":
        for side in ("north", "south", "up", "down"):
            width = dz if side in ("up", "down") else dy
            part["faces"][side] = surface("timber", (4, 0, 4 + width, dx), 90)
        end_faces, w, h = ("west", "east"), dz, dy
    elif axis == "z":
        end_faces, w, h = ("north", "south"), dx, dy
        for side in ("west", "east"):
            part["faces"][side] = surface("timber", (4, 0, 4 + dy, dz), 90)
    else:
        end_faces, w, h = ("up", "down"), dx, dz
    for side in end_faces:
        part["faces"][side] = surface("timber_end", (7 - w / 2, 7 - h / 2, 7 + w / 2, 7 + h / 2))
    return part


def stone_well():
    cap = {
        "up": surface("well_cap", (1, 1, 15, 4)),
        "south": surface("well_shaft", (1, 9, 15, 16)),
    }
    parts = [
        box((1, 0, 1), (15, 7, 4), "well_masonry", cap),
        box((1, 0, 12), (15, 7, 15), "well_masonry", {
            "up": surface("well_cap", (1, 12, 15, 15)),
            "north": surface("well_shaft", (1, 9, 15, 16)),
        }),
        box((1, 0, 4), (4, 7, 12), "well_masonry", {
            "up": surface("well_cap", (1, 4, 4, 12)),
            "east": surface("well_shaft", (4, 9, 12, 16)),
        }),
        box((12, 0, 4), (15, 7, 12), "well_masonry", {
            "up": surface("well_cap", (12, 4, 15, 12)),
            "west": surface("well_shaft", (4, 9, 12, 16)),
        }),
        {"from": (4, 0.5, 4), "to": (12, 0.5, 12),
         "faces": {"up": surface("well_water", (4, 4, 12, 12))}},
        beam((1.5, 7, 6.75), (3.75, 17.75, 9), "y"),
        beam((12.25, 7, 6.75), (14.5, 17.75, 9), "y"),
        beam((3.75, 14.25, 6.25), (12.25, 17.25, 9.5), "x"),
        box((6.75, 14, 6), (9.25, 17.5, 9.75), "rope"),
        box((7.625, 9, 7.625), (8.375, 14, 8.375), "rope"),
        box((6, 5, 6), (10, 9, 10), "well_bucket",
            {"up": surface("well_bucket_top", (6, 6, 10, 10))}),
        box((0.5, 12.75, 7.25), (1.5, 16.25, 8.5), "iron"),
        beam((0, 12.5, 6.5), (1.5, 13.75, 7.75), "x"),
    ]
    return Prop("yard_stone_well", "石井", "Stone Well", "well_masonry", ("well_masonry", "timber"), parts)


def stone_roller():
    def drum_faces(y0, y1, z0, z1, faces, slanted=False):
        part = box((4, y0, z0), (13.5, y1, z1), "roller_drum")
        part["faces"] = {side: part["faces"][side] for side in faces}
        if slanted:
            part["rotation"] = {"origin": (8, 7, 8), "axis": "x", "angle": 45}
        return part

    # Opposite flats share one element. Two rotated elements close the beveled corners.
    corner_outer, corner_inner = 3 * math.sqrt(2), math.sqrt(2)
    ends = drum_faces(3, 11, 4, 12, ("east", "west"))
    ends["from"] = (4.2, 3, 4)
    ends["to"] = (13.3, 11, 12)
    ends["faces"] = dict.fromkeys(("east", "west"), surface("roller_end", (4, 4, 12, 12)))
    parts = [
        box((1, 0, 1), (15, 3, 15), "roller_bedstone", {
            "up": surface("roller_bed", (1, 1, 15, 15)),
        }),
        ends,
        drum_faces(3, 11, 6, 10, ("up", "down")),
        drum_faces(5, 9, 4, 12, ("north", "south")),
        drum_faces(7 - corner_outer, 7 + corner_outer, 8 - corner_inner, 8 + corner_inner,
                   ("up", "down"), slanted=True),
        drum_faces(7 - corner_inner, 7 + corner_inner, 8 - corner_outer, 8 + corner_outer,
                   ("north", "south"), slanted=True),
        beam((2, 6, 7), (14.5, 8, 9), "x"),
        beam((2, 6.5, 0.25), (4, 8.5, 7), "z"),
        box((2, 6.5, 1), (4, 8.5, 2), "iron"),
    ]
    return Prop("yard_stone_roller", "石碾", "Stone Roller Mill", "roller_bedstone",
                ("roller_bedstone", "roller_drum"), parts)


def stone_mill():
    parts = [
        beam((4, 0, 4), (12, 2, 12), "x"),
        box((1.5, 2, 1.5), (14.5, 6, 14.5), "mill_rims",
            {"up": surface("roller_bed", (1.5, 1.5, 14.5, 14.5))}),
        box((2.5, 6, 2.5), (13.5, 10, 13.5), "mill_rims",
            {"up": surface("mill_top", (2.5, 2.5, 13.5, 13.5))}),
        beam((9, 10, 6), (15, 11, 8), "x"),
        beam((13, 11, 6), (15, 13.5, 8), "y"),
    ]
    return Prop("yard_stone_mill", "石磨", "Hand Quern", "mill_rims", ("mill_rims", "roller_bedstone"), parts)


def earthen_stove():
    parts = [
        box((1, 0, 1), (15, 1, 15), "stove_clay"),
        box((1, 1, 1), (5, 6, 15), "stove_clay", {
            "north": surface("stove_front", (11, 10, 15, 15)),
            "east": surface("stove_hearth", (1, 10, 15, 15)),
        }),
        box((11, 1, 1), (15, 6, 15), "stove_clay", {
            "north": surface("stove_front", (1, 10, 5, 15)),
            "west": surface("stove_hearth", (1, 10, 15, 15)),
        }),
        box((5, 1, 5), (11, 6, 15), "stove_clay",
            {"north": surface("stove_hearth", (5, 10, 11, 15))}),
        box((1, 6, 1), (15, 11, 15), "stove_clay", {
            "north": surface("stove_front", (1, 5, 15, 10)),
            "up": surface("stove_top", (1, 1, 15, 15)),
        }),
        box((4.5, 11, 4.5), (11.5, 12, 11.5), "stove_lid"),
        beam((6.5, 12, 7.5), (9.5, 13, 8.5), "x"),
    ]
    fire = {
        "from": (5, 1, 2.6), "to": (11, 6, 2.6),
        "light_emission": 15, "shade": False,
        "faces": {"north": surface("stove_flame", (5, 10, 11, 15))},
    }
    return Prop("yard_earthen_stove", "土灶台", "Earthen Stove", "stove_clay", ("stove_clay", "timber"), parts, fire)


def reed_granary():
    gable = box((2.5, 8, 4), (13.5, 16, 12), "granary_reed")
    gable["rotation"] = {"origin": (8, 12, 8), "axis": "x", "angle": 45}
    slopes = []
    for angle, z0, z1, uv in ((-45, 0, 8.125, (1, 0, 15, 8.125)), (45, 7.875, 16, (1, 7.875, 15, 16))):
        roof = box((1, 17.1, z0), (15, 18.1, z1), "granary_thatch",
                   {"up": surface("granary_thatch", uv, 180 if angle == 45 else 0)})
        roof["rotation"] = {"origin": (8, 18, 8), "axis": "x", "angle": angle}
        slopes.append(roof)
    parts = [
        box((2, 0, 2), (14, 2, 14), "well_masonry"),
        box((2.5, 2, 2.5), (13.5, 12, 13.5), "granary_bound"),
        box((5.5, 6, 2), (10.5, 10, 2.5), "granary_flap"),
        gable, *slopes,
    ]
    return Prop("yard_reed_granary", "苇席粮囤", "Reed-Mat Granary", "granary_reed",
                ("granary_bound", "granary_thatch"), parts)


def block_model(spec, lit=False):
    elements = [*spec.elements, spec.fire] if lit else spec.elements
    material_names = {face["texture"][1:] for part in elements for face in part["faces"].values()}
    material_names.add(spec.particle)
    return {
        "parent": "minecraft:block/block",
        "textures": {"particle": "#" + spec.particle,
                     **{name: "beatjap:block/yard_" + name for name in sorted(material_names)}},
        "elements": elements,
    }


def blockstates(jar, spec):
    if spec.fire:
        # Copy the eight vanilla furnace keys and model rotations verbatim.
        vanilla = template(jar, "blockstates", "furnace")["variants"]
        return {key: {**apply, "model": f"beatjap:block/{spec.name}" + ("_on" if key.endswith("=true") else "")}
                for key, apply in vanilla.items()}
    return {f"facing={side}": {"model": f"beatjap:block/{spec.name}", **({"y": 90 * i} if i else {})}
            for i, side in enumerate(DIRECTIONS)}


def item_icon(name):
    sprite = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(sprite)

    def polygon(points, color):
        draw.polygon(points, fill=color)

    if name == "yard_stone_well":
        polygon([(1, 8), (6, 6), (13, 7), (14, 10), (14, 13), (9, 15), (2, 13)], "#58635b")
        polygon([(1, 8), (7, 6), (13, 7), (14, 9), (8, 11), (2, 10)], "#8e9989")
        polygon([(4, 8), (7, 7), (11, 8), (10, 9), (7, 10), (4, 9)], "#313e3d")
        draw.line((8, 12, 8, 14, 13, 12), fill="#768573")
        draw.point([(3, 11), (4, 12), (12, 11)], fill="#677a4f")
        draw.line((3, 3, 3, 8), fill="#61452f", width=2)
        draw.line((11, 2, 11, 7), fill="#705034", width=2)
        draw.line((2, 3, 12, 1), fill="#9a744c", width=2)
        draw.line((7, 3, 7, 6), fill="#b69a70")
        draw.rectangle((6, 7, 8, 8), fill="#966545")
        draw.line((6, 8, 8, 8), fill="#53534b")
    elif name == "yard_stone_roller":
        polygon([(1, 9), (6, 7), (14, 10), (14, 13), (10, 15), (1, 12)], "#58655c")
        polygon([(1, 9), (6, 7), (14, 10), (10, 12), (1, 10)], "#838f82")
        polygon([(5, 5), (8, 3), (12, 4), (13, 6), (12, 9), (9, 11), (5, 9)], "#737d72")
        polygon([(5, 5), (8, 3), (12, 4), (13, 6), (9, 7)], "#a3aa9b")
        polygon([(5, 5), (9, 6), (9, 10), (7, 11), (5, 9)], "#879284")
        draw.line((2, 8, 3, 7, 6, 8), fill="#a17d50", width=2)
        draw.line((2, 8, 1, 11), fill="#705239", width=2)
        draw.point((7, 8), fill="#535f58")
    elif name == "yard_stone_mill":
        polygon([(3, 11), (8, 10), (13, 12), (13, 14), (8, 15), (3, 14)], "#624a33")
        polygon([(1, 8), (8, 6), (14, 8), (14, 12), (9, 14), (2, 12)], "#67746a")
        polygon([(1, 8), (8, 6), (14, 8), (14, 10), (9, 12), (2, 10)], "#98a396")
        polygon([(2, 6), (8, 4), (13, 6), (13, 9), (9, 11), (2, 9)], "#7b8a7e")
        polygon([(2, 6), (8, 4), (13, 6), (9, 8), (3, 7)], "#aab6a9")
        draw.line((10, 6, 14, 5, 14, 3), fill="#8e6a45", width=2)
        draw.point((7, 6), fill="#4c5a51")
    elif name == "yard_earthen_stove":
        polygon([(1, 6), (7, 3), (14, 5), (14, 12), (8, 15), (1, 12)], "#8a684b")
        polygon([(1, 6), (7, 3), (14, 5), (8, 9)], "#b49370")
        polygon([(8, 9), (14, 5), (14, 12), (8, 15)], "#a27a55")
        polygon([(3, 6), (7, 4), (12, 5), (8, 8)], "#3b3d39")
        polygon([(4, 5), (7, 4), (11, 5), (8, 7), (5, 6)], "#ba905b")
        draw.line((7, 4, 9, 4), fill="#735336")
        polygon([(9, 13), (9, 11), (11, 9), (13, 9), (13, 11)], "#302727")
        draw.point((10, 12), fill="#675348")
    else:
        polygon([(2, 6), (8, 4), (13, 6), (13, 12), (8, 15), (2, 12)], "#8c774e")
        polygon([(2, 6), (8, 8), (8, 14), (2, 12)], "#a98b55")
        polygon([(8, 8), (13, 5), (13, 12), (8, 14)], "#947747")
        polygon([(1, 7), (5, 1), (10, 2), (14, 6), (9, 9), (6, 5), (3, 8)], "#b39a60")
        polygon([(5, 1), (10, 2), (14, 6), (9, 9)], "#9b8146")
        draw.line((5, 2, 2, 7), fill="#c3a973")
        draw.line((2, 11, 8, 13, 13, 11), fill="#74623f")
        draw.line((4, 9, 5, 10, 6, 10), fill="#785b3a")
    return sprite


def write_assets(specs, tiles, models, states, icons):
    block_textures = ASSETS / "textures/block"
    item_textures = ASSETS / "textures/item"
    block_textures.mkdir(parents=True, exist_ok=True)
    item_textures.mkdir(parents=True, exist_ok=True)
    for name, tile in tiles.items():
        tile.save(block_textures / f"yard_{name}.png")
    for name, model in models.items():
        put_json(ASSETS / f"models/block/{name}.json", model)
    for spec in specs:
        name = spec.name
        icons[name].save(item_textures / f"{name}.png")
        put_json(ASSETS / f"blockstates/{name}.json", {"variants": states[name]})
        put_json(ASSETS / f"models/item/{name}.json",
                 {"parent": "minecraft:item/generated", "textures": {"layer0": "beatjap:item/" + name}})
        put_json(ASSETS / f"items/{name}.json",
                 {"model": {"type": "minecraft:model", "model": "beatjap:item/" + name}})
    put_json(MOD.parent / "_lang_fragment.json", {
        lang: {"block.beatjap." + spec.name: getattr(spec, label) for spec in specs}
        for lang, label in (("zh_cn", "zh"), ("en_us", "en"))
    })


def add_model(stage, model, x, y, z, turns=0):
    """Place the published geometry and its UVs into the preview."""
    for part in model["elements"]:
        corners = face_corners(part["from"], part["to"])
        for side, face in part["faces"].items():
            points = []
            for point in corners[side]:
                if "rotation" in part:
                    point = rotate(point, part["rotation"])
                px, py, pz = point
                for _ in range(turns):
                    px, pz = 16 - pz, px
                points.append((px + 16 * x, py + 16 * y, pz + 16 * z))
            light_side = DIRECTIONS[(DIRECTIONS.index(side) + turns) % 4] if side in DIRECTIONS else side
            if "rotation" in part and side in ("up", "down") and part["rotation"]["axis"] == "x":
                light = 0.92 if side == "up" else 0.73
            else:
                light = FACE_LIGHT[light_side]
            if part.get("light_emission"):
                light = 1
            sprite = model["textures"][face["texture"][1:]].split("/")[-1]
            stage.faces.append(Face(tuple(points), stage.tiles[sprite], light,
                                    tuple(face.get("uv", FULL_UV)), face.get("rotation", 0)))


def add_prop(stage, models, states, spec, x, z, facing="north", lit=False):
    key = f"facing={facing}"
    if spec.fire:
        key += f",lit={str(lit).lower()}"
    variant = states[spec.name][key]
    name = variant["model"].split("/")[-1]
    add_model(stage, models[name], x, 0, z, variant.get("y", 0) // 90)


def repeat_tile(tile):
    swatch = Image.new("RGB", (48, 48))
    for row in range(3):
        for column in range(3):
            swatch.paste(tile, (16 * column, 16 * row))
    return swatch.resize((96, 96), NEAREST)


def contact_sheet(jar, specs, models, states, tiles, icons):
    background, card, edge = "#232925", "#302f29", "#524d40"
    ink, muted = "#f3e9d2", "#c1ba9f"
    sheet = Image.new("RGB", (1336, 700), background)
    draw = ImageDraw.Draw(sheet)
    title, label, small = (ImageFont.load_default(size=size) for size in (30, 18, 12))
    draw.text((26, 16), "R5  /  Courtyard props", fill=ink, font=title)
    draw.text((27, 55), "Beatjap  ·  Minecraft 26.3", fill=muted, font=small)

    for index, (spec, lit) in enumerate((spec, lit) for spec in specs
                                        for lit in ((False, True) if spec.fire else (False,))):
        x, y = 24 + 432 * (index % 3), 81 + 302 * (index // 3)
        draw.rectangle((x, y, x + 414, y + 286), fill=card, outline=edge)
        name = spec.en + ((" · Lit" if lit else " · Unlit") if spec.fire else "")
        draw.text((x + 14, y + 12), name, fill=ink, font=label)
        draw.text((x + 15, y + 40), "3 x 3 material tiles", fill=muted, font=small)
        for t, dy in zip(spec.swatches, (62, 171)):
            sheet.paste(repeat_tile(tiles["yard_" + t]), (x + 14, y + dy))

        stage = Stage(jar, models, states, tiles)
        stage.box(0, -0.075, 0, 1, 0.075, 1, "stage")
        add_prop(stage, models, states, spec, 0, 0, lit=lit)
        draw.text((x + 135, y + 40), "45° block view", fill=muted, font=small)
        sheet.paste(render(stage, (218, 206), card, yaw=225, pitch=24), (x + 118, y + 61))

        draw.text((x + 350, y + 131), "Item", fill=muted, font=small)
        draw.rectangle((x + 343, y + 150, x + 399, y + 206), fill="#a8a18b", outline="#77705e")
        sprite = icons[spec.name].resize((48, 48), NEAREST)
        sheet.paste(sprite, (x + 348, y + 155), sprite)
    sheet.save(PREVIEW / "gap_r5.png")


def scene_preview(jar, specs, models, states, tiles):
    backdrop = "#e5dfcb"
    tiles = dict(tiles)
    native = ("dirt", "coarse_dirt", "dirt_path_top", "grass_block_side", "grass_block_top",
              "grass_block_side_overlay", "packed_mud", "mud_bricks", "stone_bricks", "mossy_stone_bricks",
              "spruce_log", "spruce_log_top", "spruce_planks", "spruce_door_bottom", "spruce_door_top",
              "deepslate_tiles", "smooth_stone", "lantern")
    for name in native:
        tiles[name] = vanilla_image(jar, f"block/{name}")
    tiles["lantern"] = tiles["lantern"].crop((0, 0, 16, 16))
    tiles["grass_block_top"] = ImageOps.colorize(tiles["grass_block_top"].convert("L"),
                                                "#2f4021", "#8da461").convert("RGBA")
    overlay = tiles["grass_block_side_overlay"]
    grass_tint = ImageOps.colorize(overlay.convert("L"), "#28391b", "#91a45e").convert("RGBA")
    grass_tint.putalpha(overlay.getchannel("A"))
    grass_side = Image.alpha_composite(tiles["grass_block_side"], grass_tint)

    stage = Stage(jar, models, states, tiles)
    ground = random.Random(599)
    for z in range(7):
        for x in range(10):
            top = ground.choices(("dirt_path_top", "packed_mud", "coarse_dirt"), (8, 3, 1))[0]
            if (x, z) in ((0, 4), (0, 5), (1, 6), (0, 6), (9, 0), (9, 5), (9, 6), (8, 6)):
                stage.box(x, -0.5, z, 1, 0.5, 1,
                          {**dict.fromkeys(FACE_LIGHT, grass_side), "up": tiles["grass_block_top"]},
                          side_uv=(0, 0, 16, 8))
            else:
                stage.box(x, -0.5, z, 1, 0.5, 1, "dirt", top=top, side_uv=(0, 3, 16, 11))

    # The west end is a courtyard wall and the east end is a cutaway kitchen frontage.
    for x in range(10):
        stage.box(x, 0, 0, 1, 1, 1, "mossy_stone_bricks" if x in (0, 3, 8) else "stone_bricks")
        stage.box(x, 1, 0, 1, 1, 1, "mud_bricks" if x in (5, 9) else "packed_mud")
        if x < 5:
            stage.box(x, 2, 0, 1, 0.5, 1, "deepslate_tiles", side_uv=(0, 8, 16, 16))
    for z in (1, 2):
        stage.box(0, 0, z, 1, 1, 1, "stone_bricks")
        stage.box(0, 1, z, 1, 1, 1, "packed_mud")
        stage.box(0, 2, z, 1, 0.5, 1, "deepslate_tiles", side_uv=(0, 8, 16, 16))
    for x in range(5, 10):
        stage.box(x, 2, 0, 1, 1, 1, "spruce_log" if x in (5, 9) else "spruce_planks",
                  top="spruce_log_top" if x in (5, 9) else None)
        stage.box(x, 3, 0, 1, 0.5, 1, "deepslate_tiles", side_uv=(0, 8, 16, 16))
        stage.box(x, 2.5, 1, 1, 0.5, 1, "deepslate_tiles", side_uv=(0, 8, 16, 16))
    for x in (5, 9):
        stage.box(x, 0, 1, 0.24, 2.5, 0.24, "spruce_log", top="spruce_log_top", top_uv=(6, 6, 10, 10))
    for y, upper in enumerate(("bottom", "top")):
        stage.box(6, y, 1, 1, 1, 0.1875, f"spruce_door_{upper}")

    lantern = template(jar, "models/block", "template_lantern")
    lantern["textures"]["lantern"] = "minecraft:block/lantern"
    add_model(stage, lantern, 7.9, 0.5, 1.05)
    stage.box(7.9, 0, 1.05, 1, 0.5, 1, "smooth_stone", side_uv=(0, 8, 16, 16))
    for spec, x, z, facing in zip(specs, (1.55, 2.85, 4.65, 6.7, 8.75), (3, 4.95, 3.65, 2.25, 4.1),
                                  ("south", "south", "east", "south", "south")):
        add_prop(stage, models, states, spec, x, z, facing, lit=bool(spec.fire))
    steve(stage, 6.95, 5.65)

    sheet = Image.new("RGB", (1440, 866), backdrop)
    draw = ImageDraw.Draw(sheet)
    draw.text((37, 23), "A North China farmyard", fill="#343a31", font=ImageFont.load_default(size=34))
    draw.text((39, 67), "R5 yard props beside Minecraft 26.3 stone, soil, timber and Steve",
              fill="#505548", font=ImageFont.load_default(size=16))
    sheet.paste(render(stage, (1384, 753), backdrop, yaw=-36, pitch=29), (28, 91))
    sheet.save(PREVIEW / "gap_r5_scene.png")


def main(client_jar):
    specs = (stone_well(), stone_roller(), stone_mill(), earthen_stove(), reed_granary())
    tiles = materials()
    icons = {spec.name: item_icon(spec.name) for spec in specs}
    models = {spec.name: block_model(spec) for spec in specs}
    models.update({spec.name + "_on": block_model(spec, lit=True) for spec in specs if spec.fire})
    with ZipFile(client_jar) as jar:
        states = {spec.name: blockstates(jar, spec) for spec in specs}
        write_assets(specs, tiles, models, states, icons)
        PREVIEW.mkdir(exist_ok=True)
        display_tiles = {"yard_" + name: tile.convert("RGBA") for name, tile in tiles.items()}
        display_tiles["stage"] = Image.new("RGBA", (16, 16), "#656053")
        contact_sheet(jar, specs, models, states, display_tiles, icons)
        scene_preview(jar, specs, models, states, display_tiles)


if __name__ == "__main__":
    cache = Path(os.environ.get("GRADLE_USER_HOME", Path.home() / ".gradle")) / "caches"
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path,
                        default=cache / "neoformruntime/artifacts/minecraft_26.3_client.jar",
                        help="Path to the Minecraft 26.3 client jar")
    main(parser.parse_args().client_jar)
