"""Generate the N4 institutional architecture and its wall-hung flag.

For a south-facing hanging flag, place cloth parts row_col with row 0 at
the top and col 0 at the hoist. Place the six pennant parts in GLYPHS
order directly above row 0. Put the backing wall one block north.
"""

import json
import random
import runpy
from argparse import ArgumentParser
from copy import deepcopy
from dataclasses import dataclass
from math import cos, pi, sin
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjap"
PREVIEWS = MOD.parent / "_preview"
CLIENT = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
COMMON = runpy.run_path(str(MOD / "tools/farm_roof_assets.py"))
Vanilla = COMMON["Vanilla"]
Preview = COMMON["Preview"]
NEAREST = Image.Resampling.NEAREST
SIDES = ("north", "east", "south", "west")
FACES = SIDES + ("up", "down")
FACING = {"east": 0, "south": 90, "west": 180, "north": 270}
SOUTH_FRONT = {"south": 0, "west": 90, "north": 180, "east": 270}
UV = (0, 0, 16, 16)

PLINTH = "n4_stone_plinth"
ARCH = "n4_arch_window_frame"
FACADE = "n4_imperial_facade_stone"
WORN = FACADE + "_damaged"
TILE = "n4_imperial_roof_tile"
STAIRS = TILE + "_stairs"
SLAB = TILE + "_slab"
PILLAR = "n4_entrance_pillar"
FLAG = "n4_wang_wall_flag"
PENNANT = "n4_wang_flag_pennant"


@dataclass(frozen=True)
class BlockSpec:
    key: str
    zh: str
    en: str
    models: dict
    states: dict
    swatches: tuple
    sample: tuple


def ref(name):
    return f"beatjap:block/{name}"


def variant(name, angle=0):
    return {"model": ref(name), **({"y": angle} if angle else {})}


def facing_states(name, facings, parts=None):
    if parts is None:
        return {f"facing={direction}": variant(name, angle) for direction, angle in facings.items()}
    return {
        f"facing={direction},part={part}": variant(model, angle)
        for direction, angle in facings.items()
        for part, model in parts.items()
    }


def cube(tile):
    return {"parent": "minecraft:block/cube_all", "textures": {"all": ref(tile)}}


def stone_variants(name):
    return name, name + "_2", name + "_3"


def custom(slots, elements, **options):
    return {"parent": "minecraft:block/block", "textures": slots, "elements": elements, **options}


def box(start, end, slot, *, front=None, directions=FACES):
    faces = {direction: (slot, UV) for direction in directions}
    if front:
        faces.update({direction: (front, UV) for direction in ("north", "south")})
    return COMMON["box"](start, end, faces)


def wrapped_marks(image, randomizer, colors, count, bounds=(0, 0, 16, 16)):
    """Paint short, connected marks on a repeating surface."""
    x0, y0, x1, y1 = bounds
    draw = ImageDraw.Draw(image)
    for _ in range(count):
        x = randomizer.randrange(x0, x1)
        y = randomizer.randrange(y0, y1)
        color = randomizer.choice(colors)
        length = randomizer.choice((2, 2, 3, 4))
        for offset in range(length):
            draw.point(((x + offset) % 16, y), fill=color)
        if length >= 3 and y + 1 < y1:
            draw.point(((x + 1) % 16, y + 1), fill=color)


def stone_tiles():
    tiles = {}
    top = Image.new("RGB", (16, 16), "#7b807d")
    wrapped_marks(top, random.Random(440), ("#747976", "#858985"), 29)
    tiles[PLINTH + "_top"] = top
    side = Image.new("RGB", (16, 16), "#6d7471")
    wrapped_marks(side, random.Random(441), ("#646c69", "#767c77"), 17, (0, 5, 16, 16))
    draw = ImageDraw.Draw(side)
    for y, color in ((0, "#929690"), (1, "#818783"), (3, "#555e5c"), (4, "#626b67")):
        draw.line((0, y, 15, y), fill=color)
    draw.polygon(((1, 7), (4, 7), (4, 8), (7, 8), (7, 10), (4, 10), (4, 9), (1, 9)), fill="#757c77")
    draw.line(((9, 12), (11, 12), (11, 13), (14, 13)), fill="#626b67")
    tiles[PLINTH] = side

    for index, joints in enumerate(((0, 8), (11, 4), (5, 13))):
        stone = Image.new("RGB", (16, 16), "#9c9d95")
        draw = ImageDraw.Draw(stone)
        wrapped_marks(stone, random.Random(452 + index), ("#94968f", "#a6a79d"), 19)
        # The horizontal course lines run through all variants at the same heights.
        for row, joint in zip((0, 8), joints):
            draw.line((0, row, 15, row), fill="#83877f")
            draw.line((0, row + 1, 15, row + 1), fill="#abaca2")
            draw.line((joint, row + 1, joint, row + 7), fill="#858982")
            draw.line(((joint + 1) % 16, row + 2, (joint + 1) % 16, row + 5), fill="#a8a99f")
        tiles[FACADE if index == 0 else f"{FACADE}_{index + 1}"] = stone

    offsets = ((0, 0), (-3, -8), (2, -7))
    for original, damaged, (offset_x, offset_y) in zip(stone_variants(FACADE), stone_variants(WORN), offsets):
        worn = tiles[original].copy()
        draw = ImageDraw.Draw(worn)
        outline = ((5, 10), (7, 9), (9, 10), (12, 10), (12, 12),
                   (10, 12), (10, 14), (7, 14), (7, 13), (5, 13))
        lip = ((6, 13), (7, 13), (7, 14), (10, 14), (10, 12), (12, 12))
        crack = ((8, 8), (8, 9), (10, 9), (10, 10))
        draw.polygon([(x + offset_x, y + offset_y) for x, y in outline], fill="#7e857d")
        draw.line([(x + offset_x, y + offset_y) for x, y in lip], fill="#aead9f")
        draw.line([(x + offset_x, y + offset_y) for x, y in crack], fill="#757e76")
        tiles[damaged] = worn
    return tiles


def window_tiles():
    stone = Image.new("RGB", (16, 16), "#9d9d91")
    wrapped_marks(stone, random.Random(463), ("#909487", "#aaab9d"), 21)
    face = Image.new("RGBA", (16, 16), "#94978d")
    draw = ImageDraw.Draw(face)
    draw.line((0, 0, 15, 0), fill="#858a81")
    draw.line((0, 1, 15, 1), fill="#a4a69b")
    draw.line((0, 5, 3, 5), fill="#a1a399")
    draw.line((12, 5, 15, 5), fill="#a1a399")
    outside = ((0, 15), (0, 7), (1, 7), (1, 5), (2, 5), (2, 4), (3, 4),
               (3, 3), (5, 3), (5, 2), (7, 2), (7, 1), (8, 1), (8, 2),
               (10, 2), (10, 3), (12, 3), (12, 4), (13, 4), (13, 5),
               (14, 5), (14, 7), (15, 7), (15, 15))
    draw.polygon(outside, fill="#a9a99a")
    for line in (((0, 9), (2, 9), (3, 10)), ((2, 5), (4, 7), (5, 7)),
                 ((5, 3), (6, 5), (6, 6)), ((10, 3), (9, 5), (9, 6)),
                 ((13, 5), (11, 7), (10, 7)), ((15, 9), (13, 9), (12, 10))):
        draw.line(line, fill="#82877d")
    draw.polygon(((2, 15), (2, 9), (3, 9), (3, 7), (4, 7), (4, 6),
                  (6, 6), (6, 5), (9, 5), (9, 6), (11, 6), (11, 7),
                  (12, 7), (12, 9), (13, 9), (13, 15)), fill="#747c71")
    draw.polygon(((3, 15), (3, 10), (4, 10), (4, 8), (5, 8), (5, 7),
                  (7, 7), (7, 6), (8, 6), (8, 7), (10, 7), (10, 8),
                  (11, 8), (11, 10), (12, 10), (12, 15)), fill=(0, 0, 0, 0))
    draw.polygon(((7, 1), (8, 1), (9, 5), (6, 5)), fill="#c0beb0")
    draw.line(((0, 7), (1, 6), (2, 5), (3, 4), (6, 3)), fill="#bbb9aa")
    draw.line((0, 11, 0, 15), fill="#b9b9a9")

    jamb = Image.new("RGB", (16, 16), "#a4a699")
    draw = ImageDraw.Draw(jamb)
    draw.rectangle((11, 0, 15, 15), fill="#8a9084")
    draw.line((2, 0, 2, 15), fill="#b6b7a9")
    draw.line((13, 0, 13, 15), fill="#7b8278")
    draw.line((0, 8, 12, 8), fill="#8f9588")
    draw.line((0, 9, 11, 9), fill="#b3b4a5")
    return {ARCH: face, ARCH + "_stone": stone, ARCH + "_jamb": jamb}


def pillar_tiles():
    shaft = Image.new("RGB", (16, 16), "#a6a69b")
    wrapped_marks(shaft, random.Random(472), ("#9d9f94", "#b1b0a4"), 16, (3, 0, 12, 16))
    draw = ImageDraw.Draw(shaft)
    draw.rectangle((0, 0, 1, 15), fill="#c0beb1")
    draw.line((12, 0, 12, 15), fill="#979b90")
    draw.rectangle((14, 0, 15, 15), fill="#818980")
    mould = Image.new("RGB", (16, 16), "#9b9e92")
    wrapped_marks(mould, random.Random(473), ("#969a8e", "#aaab9d"), 16)
    draw = ImageDraw.Draw(mould)
    draw.line((0, 0, 15, 0), fill="#c1beb1")
    draw.line((0, 1, 15, 1), fill="#adb0a1")
    draw.line((0, 14, 15, 14), fill="#838b82")
    draw.line((0, 15, 15, 15), fill="#747f76")
    return {PILLAR: shaft, PILLAR + "_moulding": mould}


def roof_tiles():
    # HISTORY_CHECK D.11 gives the base gray-green. X is the uphill axis.
    top = Image.new("RGB", (16, 16), "#4e5f55")
    end = Image.new("RGB", (16, 16), "#4e5f55")
    side = Image.new("RGB", (16, 16), "#4e5f55")
    td, ed, sd = map(ImageDraw.Draw, (top, end, side))
    for z in range(0, 16, 4):
        td.line((0, z, 15, z), fill="#404f47")
        td.line((0, z + 1, 15, z + 1), fill="#627267")
        for joint in (3 + (z // 4 % 2) * 2, 11 + (z // 4 % 2) * 2):
            td.line((joint, z + 1, joint, z + 3), fill="#45564d")
            td.line((joint + 1, z + 1, joint + 2, z + 1), fill="#69796e")
    for y in (0, 8):
        for x in range(0, 16, 4):
            ed.point((x + 1, y + 1), fill="#65766a")
            ed.line((x + 1, y + 2, x + 2, y + 2), fill="#57695e")
            ed.line((x, y + 3, x, y + 5), fill="#46574e")
        ed.line((0, y + 6, 15, y + 6), fill="#47594f")
        ed.line((0, y + 7, 15, y + 7), fill="#404f47")
        sd.line((0, y, 15, y), fill="#5d7064")
        sd.line((0, y + 6, 15, y + 6), fill="#45564d")
        sd.line((0, y + 7, 15, y + 7), fill="#384940")
        for x in (0, 8):
            sd.line((x + 3, y + 1, x + 3, y + 5), fill="#44574c")
            sd.line((x + 4, y + 2, x + 6, y + 2), fill="#596c60")
    corner_cover = COMMON["corner_cover"]
    return {TILE: top, TILE + "_edge": end, TILE + "_side": side,
            TILE + "_inner": corner_cover(top, "inner"), TILE + "_outer": corner_cover(top, "outer")}


# Hand-drawn 9x9 bitmaps, in hanging order from the hoist to the fly.
GLYPHS = (
    ("he",  "和", ("..#......", "##...####", "..#..#..#", "####.#..#", "..#..#..#",
                   ".###.#..#", "#.#..#..#", "..#..####", "..#......")),
    ("ping", "平", ("#########", "....#....", ".#..#..#.", "..#.#.#..", "....#....",
                    "#########", "....#....", "....#....", "....#....")),
    ("fan", "反", ("....####.", ".###.....", ".#.......", ".#######.", ".##...#..",
                   ".#.#..#..", ".#..##...", "#..#..#..", "#.#....##")),
    ("gong", "共", ("..#...#..", "..#...#..", ".#######.", "..#...#..", "..#...#..",
                    "#########", ".........", "..#...#..", "##.....##")),
    ("jian", "建", ("##...#...", "..#..###.", ".#.######", ".#..###..", "##.#####.",
                    "#.#..#...", ".##.#####", ".##..#...", "#..######")),
    ("guo", "國", ("#########", "#....#..#", "#.#######", "#....#..#", "#.##.#..#",
                   "#.#.##.##", "#.##..#.#", "#...##..#", "#########")),
)
FLAG_WIDTH = 6
FLAG_HEIGHT = 4
PENNANT_HEIGHT = 28
PENNANT_DROP = 4


def flag_tiles():
    width, height = FLAG_WIDTH * 16, FLAG_HEIGHT * 16
    flag = Image.new("RGB", (width, height), "#c8202a")
    draw = ImageDraw.Draw(flag)
    draw.rectangle((0, 0, width // 2 - 1, height // 2 - 1), fill="#1b2f8a")
    center_x, center_y = (width // 4 - 1, height // 4 - 1)
    # Twelve white rays around a sun with a blue clearance ring.
    for ray in range(12):
        angle = ray * pi / 6
        points = [(round(center_x + cos(angle + offset) * radius),
                   round(center_y + sin(angle + offset) * radius))
                  for offset, radius in ((-0.24, 7.5), (0, 12), (0.24, 7.5))]
        draw.polygon(points, fill="#f4f4f0")
    draw.ellipse((center_x - 7, center_y - 7, center_x + 7, center_y + 7), fill="#1b2f8a")
    draw.ellipse((center_x - 5, center_y - 5, center_x + 5, center_y + 5), fill="#f4f4f0")
    for x0, x1 in ((5, 8), (34, 42), (64, 72), (91, 95)):
        for y in range(height):
            for x in range(x0 + int(y > 39), x1):
                flag.putpixel((x, y), tuple(max(0, c - 20) for c in flag.getpixel((x, y))))
    draw.line((0, height - 1, width - 1, height - 1), fill="#9e2428")
    draw.line((0, 0, 0, height // 2 - 1), fill="#31459b")
    draw.line((0, height // 2, 0, height - 1), fill="#dc3d40")
    tiles = {f"{FLAG}_{row}_{col}": flag.crop((col * 16, row * 16, (col + 1) * 16, (row + 1) * 16))
             for row in range(FLAG_HEIGHT) for col in range(FLAG_WIDTH)}

    for col, (part, _, glyph) in enumerate(GLYPHS):
        # Each glyph keeps its own 16px tile. The triangle narrows in world space.
        height = PENNANT_HEIGHT - PENNANT_DROP * col
        fabric = pennant_tile(height)
        draw = ImageDraw.Draw(fabric)
        for y, line in enumerate(glyph):
            for x, pixel in enumerate(line):
                if pixel == "#":
                    draw.point((x + 3, y + 2), fill="#111111")
        tiles[f"{PENNANT}_{part}"] = fabric
    tiles[PENNANT + "_tip"] = pennant_tile(PENNANT_DROP)
    return tiles


def pennant_tile(height):
    fabric = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(fabric)
    for x in range(16):
        edge = round(15 * (height - PENNANT_DROP * x / 16) / height)
        draw.line((x, 0, x, edge), fill="#e6b800")
        draw.point((x, edge), fill="#b9900b")
        if edge > 2:
            draw.point((x, 0), fill="#f2cc39")
    return fabric


def stone_specs():
    plinth = {"parent": "minecraft:block/cube_bottom_top", "textures": {
        "top": ref(PLINTH + "_top"), "bottom": ref(PLINTH + "_top"), "side": ref(PLINTH),
    }}
    facade = {key: cube(key) for key in stone_variants(FACADE)}
    worn = {key: cube(key) for key in stone_variants(WORN)}
    stone = {"stone": ref(ARCH + "_stone"), "jamb": ref(ARCH + "_jamb"),
             "front": ref(ARCH), "particle": "#stone"}
    # The arched part uses a two-sided cutout. Straight jambs and sill have depth.
    arch_top = box((0, 0, 15.5), (16, 16, 15.5), "front", directions=("north", "south"))
    arch_jamb = (
        box((0, 2, 12), (3, 16, 16), "stone", front="jamb"),
        box((13, 2, 12), (16, 16, 16), "stone", front="jamb"),
        box((0, 0, 11.5), (16, 2, 17), "stone"),
    )
    arch_parts = {"arch": ARCH, "jamb": ARCH + "_jamb"}
    arch_models = {ARCH: custom(stone, [arch_top], ambientocclusion=False),
                   ARCH + "_jamb": custom(stone, list(arch_jamb))}

    pole = {"shaft": ref(PILLAR), "mould": ref(PILLAR + "_moulding"), "particle": "#mould"}
    shaft = box((3, 0, 3), (13, 16, 13), "shaft")
    pillar_parts = {part: f"{PILLAR}_{part}" for part in ("base", "shaft", "cap")}
    pillar_models = {
        pillar_parts["base"]: custom(pole, [
            box((1, 0, 1), (15, 3, 15), "mould"),
            box((2, 3, 2), (14, 5, 14), "mould"),
            box((3, 5, 3), (13, 16, 13), "shaft"),
        ]),
        pillar_parts["shaft"]: custom(pole, [shaft]),
        pillar_parts["cap"]: custom(pole, [
            box((3, 0, 3), (13, 11, 13), "shaft"),
            box((2, 11, 2), (14, 13, 14), "mould"),
            box((1, 13, 1), (15, 16, 15), "mould"),
        ]),
    }
    return [
        BlockSpec(PLINTH, "石勒脚", "Stone Plinth", {PLINTH: plinth}, {"": variant(PLINTH)},
                  (PLINTH,), ((variant(PLINTH), (0, 0, 0)),)),
        BlockSpec(ARCH, "拱窗框", "Arched Window Frame", arch_models,
                  facing_states(ARCH, SOUTH_FRONT, arch_parts), (ARCH,),
                  ((variant(ARCH + "_jamb"), (0, 0, 0)), (variant(ARCH), (0, 1, 0)))),
        BlockSpec(FACADE, "灰石帝冠式立面石", "Imperial Crown Ashlar", facade,
                  {"": [{"model": ref(key), "weight": 2 if key == FACADE else 1} for key in facade]},
                  tuple(facade), ((variant(FACADE), (0, 0, 0)),)),
        BlockSpec(PILLAR, "门前石柱", "Entrance Stone Pillar", pillar_models,
                  {f"part={part}": variant(name) for part, name in pillar_parts.items()},
                  (PILLAR,), tuple((variant(name), (0, y, 0)) for y, name in enumerate(pillar_parts.values()))),
        BlockSpec(WORN, "破损灰石帝冠式立面石", "Damaged Imperial Crown Ashlar", worn,
                  {"": [variant(key) for key in worn]}, tuple(worn), ((variant(WORN), (0, 0, 0)),)),
    ]


def roof_model(vanilla, template, top=TILE):
    elements = deepcopy(vanilla.json("models/block/" + template)["elements"])
    for element in elements:
        for direction in ("east", "west"):
            face = element["faces"].get(direction)
            if face is None:
                continue
            face["texture"] = "#end"
            if direction == "east":
                u0, v0, u1, v1 = face.get("uv", UV)
                face["uv"] = [16 - u0, v0, 16 - u1, v1]
    parent = "cube_bottom_top" if template == "cube" else template
    return {"parent": "minecraft:block/" + parent, "elements": elements,
            "textures": {"top": ref(top), "bottom": ref(TILE), "side": ref(TILE + "_side"),
                         "end": ref(TILE + "_edge"), "particle": "#side"}}


def roof_specs(vanilla):
    stairs = vanilla.json("blockstates/brick_stairs")["variants"]
    slabs = vanilla.json("blockstates/stone_slab")["variants"]
    # Minecraft's X and Y transforms are copied verbatim. Ribbed UVs turn with the slope.
    stair_states = {
        state: {"model": ref(STAIRS + config["model"].removeprefix("minecraft:block/brick_stairs")),
                **{axis: config[axis] for axis in ("x", "y") if axis in config}}
        for state, config in stairs.items()
    }
    stair_models = {STAIRS: roof_model(vanilla, "stairs"),
                    STAIRS + "_inner": roof_model(vanilla, "inner_stairs", TILE + "_inner"),
                    STAIRS + "_outer": roof_model(vanilla, "outer_stairs", TILE + "_outer")}
    slab_models = {SLAB: roof_model(vanilla, "slab"), SLAB + "_top": roof_model(vanilla, "slab_top")}
    slab_names = {"minecraft:block/stone_slab": SLAB, "minecraft:block/stone_slab_top": SLAB + "_top",
                  "minecraft:block/stone": TILE}
    slab_states = {
        f"facing={direction},{state}": variant(slab_names[config["model"]], angle)
        for direction, angle in FACING.items()
        for state, config in slabs.items()
    }
    return [
        BlockSpec(TILE, "帝冠式屋瓦", "Imperial Crown Roof Tiles", {TILE: roof_model(vanilla, "cube")},
                  facing_states(TILE, FACING), (TILE,), ((variant(TILE), (0, 0, 0)),)),
        BlockSpec(STAIRS, "帝冠式屋瓦楼梯", "Imperial Crown Roof Tile Stairs", stair_models,
                  stair_states, (TILE,), ((stair_states["facing=north,half=bottom,shape=straight"], (0, 0, 0)),)),
        BlockSpec(SLAB, "帝冠式屋瓦台阶", "Imperial Crown Roof Tile Slab", slab_models,
                  slab_states, (TILE,), ((variant(SLAB), (0, 0, 0)),)),
    ]


def cloth_card(left, bottom, right, top, slot):
    # Panel sits against the wall behind this cell. Mirror the UV on its reverse.
    return COMMON["box"]((left, bottom, 0.5), (right, top, 0.5), {
        "south": (slot, UV), "north": (slot, (16, 0, 0, 16)),
    })


def cloth_piece(tile, *, column=None):
    if column is None:
        elements = [cloth_card(0, 0, 16, 16, "cloth")]
    else:
        top = 1 + PENNANT_HEIGHT
        bottom = 1 + PENNANT_DROP * column
        elements = [cloth_card(0, bottom, 16, top, "cloth")]
    slots = {"cloth": ref(tile), "particle": "#cloth"}
    if column == FLAG_WIDTH - 1:
        elements.append(cloth_card(16, top - PENNANT_DROP, 32, top, "tip"))
        slots["tip"] = ref(PENNANT + "_tip")
    return custom(slots, elements, ambientocclusion=False)


def flag_specs():
    flag_parts = {f"{row}_{col}": f"{FLAG}_{row}_{col}"
                  for row in range(FLAG_HEIGHT) for col in range(FLAG_WIDTH)}
    pennant_parts = {part: f"{PENNANT}_{part}" for part, _, _ in GLYPHS}
    flag_models = {tile: cloth_piece(tile) for tile in flag_parts.values()}
    pennant_models = {tile: cloth_piece(tile, column=col) for col, tile in enumerate(pennant_parts.values())}
    flag_sample = tuple((variant(flag_parts[f"{row}_{col}"]), (col, FLAG_HEIGHT - 1 - row, 0))
                        for row in range(FLAG_HEIGHT) for col in range(FLAG_WIDTH))
    pennant_sample = tuple((variant(tile), (x, 0, 0)) for x, tile in enumerate(pennant_parts.values()))
    return [
        BlockSpec(FLAG, "汪伪机关挂旗", "Wang Regime Wall Flag", flag_models,
                  facing_states(FLAG, SOUTH_FRONT, flag_parts), (flag_parts["2_4"],), flag_sample),
        BlockSpec(PENNANT, "汪伪挂旗黄布条", "Wang Regime Flag Pennant", pennant_models,
                  facing_states(PENNANT, SOUTH_FRONT, pennant_parts), tuple(pennant_parts.values()), pennant_sample),
    ]


def vanilla_block(name, **transforms):
    return {"model": "minecraft:block/" + name, **transforms}


def c1_references(preview):
    """Load the existing C1 block and its weighted models for the mockup."""
    key = "shikumen_blue_brick"
    state = json.loads((ASSETS / f"blockstates/{key}.json").read_text(encoding="utf-8"))
    options = state["variants"][""]
    for config in options:
        location = config["model"]
        model = json.loads((ASSETS / f"models/{location.split(':')[1]}.json").read_text(encoding="utf-8"))
        preview.models[location] = model
        for tile_name in model["textures"].values():
            if tile_name.startswith("beatjap:"):
                tile_path = ASSETS / f"textures/{tile_name.split(':')[1]}.png"
                with Image.open(tile_path) as tile:
                    preview.textures[tile_name] = tile.convert("RGBA")
    return options


def state_for(spec, *, direction="east", part=None, kind="bottom", shape="straight"):
    if spec.key == STAIRS:
        return spec.states[f"facing={direction},half={kind},shape={shape}"]
    if spec.key == SLAB:
        return spec.states[f"facing={direction},type={kind}"]
    if part:
        return spec.states[f"facing={direction},part={part}"]
    return spec.states[f"facing={direction}"]


def hip_roof(blocks, specs, left, right, back, front, floor, layers):
    """Place each roof course with inward slopes and vanilla outer corners."""
    for y in range(floor, floor + layers):
        for x in range(left, right + 1):
            for z in range(back, front + 1):
                direction = ("east" if x == left else "west" if x == right else
                             "south" if z == back else "north" if z == front else None)
                corner = {
                    (left, back): "east", (right, back): "south",
                    (right, front): "west", (left, front): "north",
                }.get((x, z))
                if corner:
                    config = state_for(specs[STAIRS], direction=corner, shape="outer_right")
                elif direction:
                    config = state_for(specs[STAIRS], direction=direction)
                else:
                    config = state_for(specs[TILE], direction="north")
                blocks[x, y, z] = config
        left, right, back, front = left + 1, right - 1, back + 1, front - 1
    for x in range(left, right + 1):
        for z in range(back, front + 1):
            blocks[x, floor + layers, z] = state_for(specs[SLAB], direction="north")


def wall_demo(preview, specs, c1, steve):
    rng = random.Random(485)
    blocks = {}
    for x in range(-2, 19):
        for z in range(-1, 11):
            is_path = (6 <= x <= 10 and z >= 7) or z == 10
            material = vanilla_block(rng.choice(("stone_bricks", "smooth_stone"))) if is_path else {
                "model": "preview:block/grass"
            }
            blocks[x, -1, z] = material

    for x in range(17):
        for z in range(7):
            if x not in (0, 16) and z not in (0, 6):
                continue
            for y in range(5):
                key = PLINTH if y == 0 else FACADE if y == 4 or x in (0, 6, 10, 16) else None
                if key == FACADE:
                    config = rng.choices(specs[FACADE].states[""], weights=(2, 1, 1))[0]
                else:
                    config = variant(key) if key else rng.choice(c1)
                blocks[x, y, z] = config

    extras = []
    for x in (1, 3, 5, 11, 13, 15):
        for y, part in ((2, "jamb"), (3, "arch")):
            blocks[x, y, 6] = state_for(specs[ARCH], direction="south", part=part)
            extras.append((vanilla_block("glass_pane_side", y=90), (x, y, 5.7)))
            extras.append((vanilla_block("iron_bars_side_alt", y=90), (x, y, 5.72)))
            blocks[x, y, 5] = vanilla_block("polished_blackstone")
        blocks[x, 1, 6] = variant(WORN if x == 13 else FACADE)

    # The raised entry and three crowned roofs echo the former headquarters' silhouette.
    for x in range(6, 11):
        blocks[x, 0, 7] = variant(PLINTH)
        blocks[x, 4, 7] = variant(FACADE)
        blocks[x, 3, 7] = variant(FACADE)
    for x in (6, 10):
        for y in (1, 2):
            blocks[x, y, 7] = variant(FACADE + "_2")
    for y, section in ((1, "bottom"), (2, "top")):
        for x, swing in ((7, "left"), (8, "right")):
            blocks[x, y, 6] = vanilla_block(f"spruce_door_{section}_{swing}", y=270)
        blocks[9, y, 6] = variant(FACADE)
    for x in (6, 10):
        for y, part in enumerate(("base", "shaft", "cap"), start=1):
            blocks[x, y, 8] = specs[PILLAR].states[f"part={part}"]
    for x in range(7, 10):
        blocks[x, 0, 8] = vanilla_block("stone_brick_stairs", y=270)
        blocks[x, 0, 9] = vanilla_block("smooth_stone_slab")
    blocks[6, 0, 10] = vanilla_block("lantern")
    blocks[10, 0, 10] = vanilla_block("lantern")

    for left, right, top in ((0, 4, 6), (5, 11, 8), (12, 16, 6)):
        for y in range(5, top):
            for x in range(left, right + 1):
                for z in range(1, 6):
                    if x not in (left, right) and z not in (1, 5):
                        continue
                    stone = variant(FACADE)
                    if z == 5 and x in (left + 2, right - 2) and y == top - 2:
                        stone = vanilla_block("glass")
                    blocks[x, y, z] = stone
        hip_roof(blocks, specs, left, right, 0, 6, top, 2)

    for x in (-1, 17):
        for z in (0, 3, 6, 8):
            blocks[x, 0, z] = {"model": "preview:block/short_grass"}
    for x in (1, 2, 3, 13, 14, 15):
        blocks[x, 0, 8] = {"model": "preview:block/oak_leaves"}
    extras.append((steve, (11.4, 0, 9.35)))
    return [(config, position) for position, config in blocks.items()] + extras


def installed_flag(specs, c1):
    wall = [(c1[(x * 7 + y) % len(c1)], (x, y, -1))
            for x in range(-1, 7) for y in range(6)]
    wall.extend(specs[FLAG].sample)
    wall.extend((config, (x, FLAG_HEIGHT + y, z))
                for config, (x, y, z) in specs[PENNANT].sample)
    return wall


BG = "#e6e7de"
PAPER = "#f3f3eb"
WELL = "#d8dfd3"
INK = "#253530"
MUTED = "#546a60"
ACCENT = "#99672d"


def label(draw, xy, text, size, fill=INK, anchor="lt"):
    draw.text(xy, text, font=ImageFont.load_default(size=size), fill=fill, anchor=anchor)


def panel(draw, bounds, fill=PAPER):
    draw.rounded_rectangle(bounds, radius=12, fill=fill)


def paste(sheet, tile, xy):
    rgba = tile.convert("RGBA")
    sheet.paste(rgba, xy, rgba)


def tiling(tiles, names, zoom=3):
    rng = random.Random(490)
    image = Image.new("RGBA", (48, 48))
    for y in range(3):
        for x in range(3):
            image.paste(tiles[rng.choice(names)].convert("RGBA"), (16 * x, 16 * y))
    return image.resize((48 * zoom, 48 * zoom), NEAREST)


def inventory(draw, sheet, icon, x, y):
    draw.rectangle((x, y, x + 45, y + 45), fill="#838581")
    draw.line((x, y, x + 45, y), fill="#353b35", width=2)
    draw.line((x, y, x, y + 45), fill="#353b35", width=2)
    draw.line((x, y + 45, x + 45, y + 45), fill="#f2f3ea", width=2)
    draw.line((x + 45, y, x + 45, y + 45), fill="#f2f3ea", width=2)
    paste(sheet, icon.resize((32, 32), NEAREST), (x + 7, y + 7))


def contact_sheet(preview, specs, tiles, icons):
    sheet = Image.new("RGB", (1376, 1040), BG)
    draw = ImageDraw.Draw(sheet)
    label(draw, (28, 23), "N4   /   INSTITUTIONAL ARCHITECTURE", 32)
    label(draw, (28, 64), "16 px materials   /   3 x 3 tiling   /   45° block and inventory views", 17, MUTED)
    order = (PLINTH, FACADE, ARCH, PILLAR, WORN, TILE, STAIRS, SLAB)
    for index, key in enumerate(order):
        spec = specs[key]
        x, y = 28 + index % 4 * 334, 102 + index // 4 * 216
        panel(draw, (x, y, x + 317, y + 199))
        label(draw, (x + 13, y + 12), spec.en, 18)
        draw.rectangle((x + 13, y + 44, x + 156, y + 187), fill=WELL)
        paste(sheet, tiling(tiles, spec.swatches), (x + 13, y + 44))
        block = preview.render(spec.sample, (142, 104), yaw=45, margin=4)
        paste(sheet, block, (x + 166, y + 43))
        inventory(draw, sheet, icons[key], x + 214, y + 143)

    panel(draw, (28, 534, 1347, 790))
    label(draw, (43, 548), "ROOF TILE ORIENTATION", 18, ACCENT)
    label(draw, (48, 628), "STAIRS", 14, MUTED)
    label(draw, (48, 733), "SLAB", 14, MUTED)
    for index, direction in enumerate(("north", "east", "south", "west")):
        x = 153 + 161 * index
        label(draw, (x + 43, 579), direction.upper(), 14, MUTED)
        for key, y in ((STAIRS, 599), (SLAB, 692)):
            config = state_for(specs[key], direction=direction)
            tile = preview.render(((config, (0, 0, 0)),), (138, 87), yaw=45, margin=5)
            paste(sheet, tile, (x, y))
    draw.line((810, 575, 810, 774), fill="#cdd7ca")
    for index, (shape, half, title) in enumerate((
        ("inner_right", "bottom", "INNER"), ("outer_right", "bottom", "OUTER"),
        ("straight", "top", "TOP HALF"),
    )):
        x = 820 + index * 169
        label(draw, (x + 38, 605), title, 14, MUTED)
        config = state_for(specs[STAIRS], direction="south", kind=half, shape=shape)
        view = preview.render(((config, (0, 0, 0)),), (149, 112), yaw=45, margin=6)
        paste(sheet, view, (x, 630))

    panel(draw, (28, 806, 1347, 1013))
    label(draw, (43, 820), "WALL FLAG AND INSCRIBED PENNANT", 18, ACCENT)
    paste(sheet, tiling(tiles, specs[FLAG].swatches, zoom=2), (45, 871))
    draw.rectangle((154, 855, 530, 996), fill=WELL)
    flag_and_pennant = [*specs[FLAG].sample, *((config, (x, y + FLAG_HEIGHT, z))
                                                for config, (x, y, z) in specs[PENNANT].sample)]
    view = preview.render(flag_and_pennant, (356, 139), yaw=45, margin=5)
    paste(sheet, view, (164, 856))
    inventory(draw, sheet, icons[FLAG], 545, 865)
    inventory(draw, sheet, icons[PENNANT], 545, 928)
    for i, name in enumerate(specs[PENNANT].swatches):
        x = 615 + i * 119
        draw.rectangle((x, 872, x + 95, 967), fill=WELL)
        paste(sheet, tiling(tiles, (name,), zoom=2), (x, 872))
        label(draw, (x + 20, 975), GLYPHS[i][0].upper(), 14, MUTED)
    return sheet


def scene_sheet(preview, specs):
    c1 = c1_references(preview)
    COMMON["preview_grass"](preview)
    steve = COMMON["add_steve"](preview)
    sheet = Image.new("RGB", (1440, 950), BG)
    draw = ImageDraw.Draw(sheet)
    label(draw, (28, 23), "N4   /   IMPERIAL CROWN OFFICE", 34)
    label(draw, (28, 68), "B28   /   Architectural mockup with C1 blue brick and Minecraft 26.3 references", 18, MUTED)
    panel(draw, (28, 105, 1411, 673), WELL)
    view = preview.render(wall_demo(preview, specs, c1, steve), (1364, 551), yaw=21, pitch=27, margin=12)
    paste(sheet, view, (38, 114))

    panel(draw, (28, 690, 566, 925))
    label(draw, (43, 706), "WALL FLAG ASSEMBLY", 17, ACCENT)
    view = preview.render(installed_flag(specs, c1), (503, 192), yaw=8, pitch=5, margin=4)
    paste(sheet, view, (44, 730))
    panel(draw, (584, 690, 1411, 925))
    label(draw, (600, 706), "MATERIALS AT ONE BLOCK SCALE", 17, ACCENT)
    row = (
        ("N4 ashlar", variant(FACADE)), ("C1 blue brick", c1[0]), ("Stone bricks", vanilla_block("stone_bricks")),
        ("Smooth stone", vanilla_block("smooth_stone")), ("Spruce planks", vanilla_block("spruce_planks")),
        ("Grass block", {"model": "preview:block/grass"}), ("Steve", steve),
    )
    lineup = [(config, (index * 1.67, 0, 0)) for index, (_, config) in enumerate(row)]
    view = preview.render(lineup, (786, 158), yaw=0, pitch=24, margin=10)
    paste(sheet, view, (605, 731))
    for i, (name, _) in enumerate(row):
        label(draw, (662 + i * 112, 891), name, 15, MUTED, anchor="mt")
    return sheet


def item_icons(preview, specs):
    icons = {}
    for key, spec in specs.items():
        if key == FLAG:
            sample = spec.sample
            yaw = 0
        elif key == PENNANT:
            sample = (spec.sample[0],)
            yaw = 0
        elif key == ARCH:
            sample = spec.sample
            yaw = 12
        elif key == PILLAR:
            sample = (spec.sample[0],)
            yaw = 45
        else:
            sample = spec.sample
            yaw = 45
        icons[key] = preview.render(sample, (16, 16), yaw=yaw, pitch=27, margin=1)
    return icons


def put_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def save_png(path, image):
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def write_assets(specs, models, tiles, icons):
    for name, model in models.items():
        put_json(ASSETS / f"models/block/{name}.json", model)
    for name, tile in tiles.items():
        save_png(ASSETS / f"textures/block/{name}.png", tile)
    for key, spec in specs.items():
        put_json(ASSETS / f"blockstates/{key}.json", {"variants": spec.states})
        put_json(ASSETS / f"models/item/{key}.json", {
            "parent": "minecraft:item/generated", "textures": {"layer0": f"beatjap:item/{key}"},
        })
        put_json(ASSETS / f"items/{key}.json", {
            "model": {"type": "minecraft:model", "model": f"beatjap:item/{key}"},
        })
        save_png(ASSETS / f"textures/item/{key}.png", icons[key])

    fragment = MOD.parent / "_lang_fragment.json"
    language = json.loads(fragment.read_text(encoding="utf-8")) if fragment.is_file() else {}
    for locale, attribute in (("zh_cn", "zh"), ("en_us", "en")):
        names = language.setdefault(locale, {})
        names.update({f"block.beatjap.{key}": getattr(spec, attribute) for key, spec in specs.items()})
    put_json(fragment, language)


def main(client_jar):
    with ZipFile(client_jar) as jar:
        vanilla = Vanilla(jar)
        tiles = {**stone_tiles(), **window_tiles(), **pillar_tiles(), **roof_tiles(), **flag_tiles()}
        specs = {spec.key: spec for spec in (*stone_specs(), *roof_specs(vanilla), *flag_specs())}
        models = {name: model for spec in specs.values() for name, model in spec.models.items()}
        preview = Preview(vanilla, models, tiles)
        icons = item_icons(preview, specs)
        contact = contact_sheet(preview, specs, tiles, icons)
        scene = scene_sheet(preview, specs)
    write_assets(specs, models, tiles, icons)
    save_png(PREVIEWS / "gap_n4.png", contact)
    save_png(PREVIEWS / "gap_n4_scene.png", scene)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT)
    main(parser.parse_args().client_jar)
