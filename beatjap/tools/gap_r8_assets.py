"""Generate the R8 yaodong block assets and previews from the Minecraft 26.3 client jar."""

import json
import math
import random
from argparse import ArgumentParser
from dataclasses import dataclass
from itertools import chain
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjap"
PREVIEW = MOD.parent / "_preview"
CLIENT_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
NEAREST = Image.Resampling.NEAREST
FACING = ("north", "east", "south", "west")
WINDOWS = ("r8_lattice_window_left", "r8_lattice_window_center", "r8_lattice_window_right")
WALL_STONE = "r8_yaodong_wall_stone"
DAMAGED = WALL_STONE + "_damaged"
ARCH_STONE = "r8_yaodong_arch_stone"
STAIR = ARCH_STONE + "_stairs"
SLAB = ARCH_STONE + "_slab"
WALL = WALL_STONE + "_wall"
LOESS = "r8_loess_cliff"
CHIMNEY = "r8_roof_chimney"

# Share the existing Minecraft model/UV preview code under python -I.
_shared = run_path(str(Path(__file__).with_name("concrete_assets.py")))
Preview = _shared["Preview"]
render = _shared["render"]
rotate = _shared["rotate"]
steve_faces = _shared["steve_faces"]
wall_entries = _shared["wall_entries"]
vanilla_json = _shared["vanilla_json"]
box_uv = _shared["box_uv"]
json_out = _shared["json_out"]
png_out = _shared["png_out"]


@dataclass(frozen=True)
class BlockSpec:
    name: str
    zh: str
    en: str
    form: str = "cube"


SPECS = (
    BlockSpec(WINDOWS[0], "窑脸半圆大木格窗（左）", "Lattice Window · Left", "window"),
    BlockSpec(WINDOWS[1], "窑脸半圆大木格窗（中）", "Lattice Window · Center", "window"),
    BlockSpec(WINDOWS[2], "窑脸半圆大木格窗（右）", "Lattice Window · Right", "window"),
    BlockSpec(CHIMNEY, "窑顶烟囱口", "Roof Chimney", "chimney"),
    BlockSpec(WALL_STONE, "石箍窑石（墙石）", "Yaodong Wall Stone"),
    BlockSpec(ARCH_STONE, "石箍窑石（拱券石）", "Yaodong Arch Stone"),
    BlockSpec(LOESS, "黄土崖面", "Loess Cliff"),
    BlockSpec(DAMAGED, "石箍窑石（墙石，破损）", "Chipped Yaodong Wall Stone"),
    BlockSpec(STAIR, "石箍窑石（拱券石楼梯）", "Arch Stone Stairs", "stairs"),
    BlockSpec(SLAB, "石箍窑石（拱券石台阶）", "Arch Stone Slab", "slab"),
    BlockSpec(WALL, "石箍窑石（墙石矮墙）", "Yaodong Stone Wall", "wall"),
)

MORTAR = "#746b58"
WALL_COLORS = ("#998d71", "#a79a7e", "#a2957b", "#91866d")
ARCH_COLORS = ("#b2a083", "#baa98c", "#b6a588", "#aa987d")
CLAY_COLORS = ("#ad7e58", "#b68760", "#a47551", "#9a6a49", "#be8f67")


def shade(color, amount):
    channels = (int(color[i:i + 2], 16) for i in (1, 3, 5))
    return tuple(max(0, min(255, value + amount)) for value in channels) + (255,)


def patches(image, rng, light, shadow, count, vertical=False):
    """Stamp small wrapped color clusters, including across the tile edges."""
    for _ in range(count):
        x, y = rng.randrange(16), rng.randrange(16)
        long, short = rng.randint(2, 5), rng.randint(1, 3)
        width, height = (short, long) if vertical else (long, short)
        color = rng.choice((light, shadow, shadow))
        for dy in range(height):
            inset = int(width > 2 and dy == height - 1 and height > 1)
            for dx in range(inset, width):
                image.putpixel(((x + dx) % 16, (y + dy) % 16), color)


def wall_tile(index, chipped=False):
    rng = random.Random(800 + index)
    image = Image.new("RGBA", (16, 16), MORTAR)
    draw = ImageDraw.Draw(image)
    for row, joint in enumerate(((4, 11, 7, 13)[index], (12, 3, 11, 5)[index])):
        y = row * 8
        for side, (x0, x1) in enumerate(((0, joint - 1), (joint + 1, 15))):
            base = WALL_COLORS[(index * 3 + row + side) % len(WALL_COLORS)]
            draw.rectangle((x0, y, x1, y + 6), fill=base)
            draw.line((x0, y, x1, y), fill=shade(base, 10))
            draw.line((x0, y + 6, x1, y + 6), fill=shade(base, -12))
            for _ in range(4):
                x, py = rng.randint(x0, x1), rng.randint(y + 1, y + 5)
                length = rng.randint(1, 4)
                draw.line((x, py, min(x + length, x1), py), fill=shade(base, rng.choice((-6, 7))))
        draw.line((0, y + 7, 15, y + 7), fill=MORTAR)
        draw.line(((joint, y), (joint, y + 3), (joint - 1, y + 4), (joint - 1, y + 7)), fill=MORTAR)
        draw.line((joint + 1, y + 1, joint + 1, y + 3), fill="#b1a389")
        draw.point((joint, y + 4), fill="#8e816a")
    if chipped:
        x = (9, 7, 3, 9)[index]
        y = (5, 1, 8, 4)[index]
        draw.polygon(((x - 2, y), (x + 1, y), (x + 2, y - 1), (x + 4, y + 1), (x + 4, y + 3),
                      (x + 1, y + 4), (x + 1, y + 5), (x - 2, y + 5), (x - 3, y + 3)), fill="#847059")
        draw.polygon(((x - 2, y + 1), (x + 1, y + 1), (x + 2, y), (x + 3, y + 2), (x + 2, y + 3),
                      (x, y + 3), (x, y + 4), (x - 2, y + 3)), fill="#695d4d")
        draw.line(((x - 1, y + 5), (x + 1, y + 5), (x + 3, y + 3)), fill="#b4a68b")
        draw.point(((x - 3, y + 7), (x + 2, y + 6)), fill="#8b7960")
    return image


def arch_tile(index):
    rng = random.Random(840 + index)
    image = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(image)
    for row, joint in enumerate(((6, 9, 5)[index], (11, 4, 9)[index])):
        y = row * 8
        left = ARCH_COLORS[(index + row) % 4]
        right = ARCH_COLORS[(index + row + 2) % 4]
        draw.rectangle((0, y, 15, y + 7), fill=right)
        lean = 2 if row == 0 else -2
        draw.polygon(((0, y), (joint, y), (joint + lean, y + 7), (0, y + 7)), fill=left)
        for py in (y + 1, y + 3, y + 5):
            joint_x = joint + round((py - y) * lean / 7)
            for start, stop, color in ((0, joint_x - 1, left), (joint_x + 1, 15, right)):
                x = rng.randint(start, stop)
                draw.line((x, py, min(stop, x + rng.randint(1, 4)), py), fill=shade(color, rng.choice((-7, 7))))
        draw.line((0, y, joint - 1, y), fill=shade(left, 10))
        draw.line((joint + 1, y, 15, y), fill=shade(right, 10))
        draw.line((0, y + 7, 15, y + 7), fill="#87795f")
        draw.line((joint, y, joint + lean, y + 7), fill="#81745d")
        draw.line((joint + 1, y + 1, joint + lean + 1, y + 5), fill=shade(right, 6))
    return image


def loess_tile(index, top=False):
    rng = random.Random((930 if top else 910) + index)
    base, light, dark, fissure, crest = CLAY_COLORS
    image = Image.new("RGBA", (16, 16), base)
    patches(image, rng, shade(light, 0), shade(dark, 0), 19 if top else 15, vertical=not top)
    draw = ImageDraw.Draw(image)
    if top:
        for x, y in ((2, 3), (10, 6), (6, 13), (14, 1)):
            draw.line((x, y, x + 1, y), fill=crest)
        return image

    # Pairs of soft, tapered erosion lines sit amid broader clay color patches.
    for x, y, length, lean in (
        ((4, 2, 13, -1), (12, 11, 8, 1)), ((11, 0, 12, -1), (3, 9, 9, 1)),
        ((7, 7, 12, 1), (13, 1, 7, -1)), ((3, 4, 10, 1), (12, 12, 10, -1)),
    )[index]:
        for dy in range(length):
            px = (x + (lean if dy >= length // 2 else 0)) % 16
            py = (y + dy) % 16
            draw.point((px, py), fill=fissure if 2 <= dy < length - 2 else dark)
            if 2 <= dy < length - 1:
                draw.point(((px + 1) % 16, py), fill=light)
        if length >= 11:
            for step in (0, 1, 2):
                draw.point(((x - 1 - step // 2) % 16, (y + length // 2 + step) % 16), fill=dark)
    return image


def window_panels(tiles):
    image = Image.new("RGBA", (48, 16))
    for column in range(3):
        image.paste(tiles[tile_id(WALL_STONE, column)], (column * 16, 0))
    pixels = image.load()
    rng = random.Random(864)
    ring = ("#c5b292", "#bbab8d", "#cbb997", "#b8a688", "#c6b598")
    paper = ("#d4be94", "#ddc9a0", "#c9b58e", "#d8c5a1")
    for y in range(16):
        for x in range(48):
            dx, rise = x - 23.5, 15.25 - y
            outer = math.hypot(dx / 20, rise / 15.2)
            if outer > 1:
                continue
            inner = math.hypot(dx / 16.8, rise / 12.35)
            if inner > 1:
                joint = math.atan2(rise / 15.2, dx / 20) * 8 / math.pi + 0.5
                color = ring[int(joint) % len(ring)]
                if abs(joint - round(joint)) < 0.06 and outer < 0.99:
                    color = "#8f7d62"
                elif outer > 0.94 and rise > 1:
                    color = "#a29175"
                pixels[x, y] = shade(color, 0)
            elif inner > 0.88 or y >= 14:
                color = "#6f5032" if y != 14 else "#986f45"
                pixels[x, y] = shade(color, 0)
            else:
                # The frame crosses both joints with a continuous sill; no doubled mullions.
                cell = ((x - 8) // 4 + ((y + 1) // 4) * 3) % len(paper)
                color = paper[cell]
                if x in (23, 24) or (x - 10) % 4 == 0 or y in (6, 10):
                    color = "#785737" if (x + y) % 7 else "#88643e"
                elif inner > 0.79 or rng.randrange(13) == 0:
                    color = paper[(cell + 2) % len(paper)]
                pixels[x, y] = shade(color, 0)
    for column, name in enumerate(WINDOWS):
        tiles[name] = image.crop((column * 16, 0, (column + 1) * 16, 16))
    return image


def chimney_tiles():
    stone = wall_tile(2)
    draw = ImageDraw.Draw(stone)
    draw.rectangle((0, 3, 15, 4), fill="#8a806c")
    draw.line((0, 3, 15, 3), fill="#b2a386")
    draw.line((0, 5, 15, 5), fill="#786e5c")
    rim = Image.new("RGBA", (16, 16), "#a3957c")
    draw = ImageDraw.Draw(rim)
    draw.rectangle((3, 3, 12, 12), outline="#b4a689")
    draw.rectangle((5, 5, 10, 10), outline="#776b5b")
    draw.line((3, 8, 5, 8), fill="#8a7d67")
    draw.line((10, 7, 12, 7), fill="#8a7d67")
    draw.line((8, 3, 8, 5), fill="#8a7d67")
    draw.line((7, 10, 7, 12), fill="#8a7d67")
    soot = Image.new("RGBA", (16, 16), "#4b4035")
    draw = ImageDraw.Draw(soot)
    draw.rectangle((0, 4, 15, 6), fill="#625447")
    draw.line((0, 8, 15, 8), fill="#3e352e")
    draw.rectangle((6, 10, 9, 14), fill="#392f28")
    return {CHIMNEY: stone, CHIMNEY + "_rim": rim, CHIMNEY + "_soot": soot}


def tile_id(name, index):
    return name if index == 0 else f"{name}_{index + 1}"


def make_tiles():
    tiles = {}
    for index in range(4):
        tiles[tile_id(LOESS, index)] = loess_tile(index)
        tiles[tile_id(LOESS + "_top", index)] = loess_tile(index, top=True)
        tiles[tile_id(WALL_STONE, index)] = wall_tile(index)
        tiles[tile_id(DAMAGED, index)] = wall_tile(index, chipped=True)
    for index in range(3):
        tiles[tile_id(ARCH_STONE, index)] = arch_tile(index)
    tiles[ARCH_STONE + "_top"] = arch_tile(1)
    joined_window = window_panels(tiles)
    tiles.update(chimney_tiles())
    return tiles, joined_window


def block_ref(name):
    return "beatjap:block/" + name


def entry(name, **rotation):
    return {"model": block_ref(name), **rotation}


def child(parent, **textures):
    return {"parent": "minecraft:block/" + parent,
            "textures": {key: block_ref(value) for key, value in textures.items()}}


def element(start, end, faces):
    uv = box_uv(start, end)
    return {"from": list(start), "to": list(end),
            "faces": {face: {"texture": "#" + key, "uv": uv[face]} for face, key in faces.items()}}


def window_model(name):
    faces = {"north": "front", "south": "front", "up": "edge", "down": "edge", "west": "edge", "east": "edge"}
    panel = element((0, 0, 12), (16, 16, 15), faces)
    # Align the back artwork with the same world coordinates as the front artwork.
    panel["faces"]["north"]["uv"] = [16, 0, 0, 16]
    for direction in ("west", "east", "up", "down"):
        panel["faces"][direction]["cullface"] = direction
    model = child("block", particle=WALL_STONE, edge=WALL_STONE, front=name)
    return {**model, "elements": [panel]}


def chimney_model():
    shell = []
    for x0, x1, z0, z1, outside, inside in (
        (3, 13, 3, 6, "north", "south"), (3, 13, 10, 13, "south", "north"),
        (3, 6, 6, 10, "west", "east"), (10, 13, 6, 10, "east", "west"),
    ):
        faces = {outside: "side", inside: "soot", "up": "rim", "down": "side"}
        if outside in ("north", "south"):
            faces.update(east="side", west="side")
        shell.append(element((x0, 0, z0), (x1, 13, z1), faces))
    shell.append(element((6, 0, 6), (10, 2, 10), {"up": "soot", "down": "side"}))
    return {**child("block", particle=CHIMNEY, side=CHIMNEY, rim=CHIMNEY + "_rim", soot=CHIMNEY + "_soot"),
            "elements": shell}


def masonry_shape(jar, spec):
    basis, suffixes, side, top = {
        "stairs": ("stone_brick_stairs", ("", "_inner", "_outer"), ARCH_STONE, ARCH_STONE + "_top"),
        "slab": ("stone_brick_slab", ("", "_top"), ARCH_STONE, ARCH_STONE + "_top"),
        "wall": ("stone_brick_wall", ("_post", "_side", "_side_tall", "_inventory"), WALL_STONE, WALL_STONE),
    }[spec.form]
    state = vanilla_json(jar, "blockstates/" + basis)
    variants = state["variants"].values() if "variants" in state else (part["apply"] for part in state["multipart"])
    for variant in variants:
        original = variant["model"].split("/")[-1]
        variant["model"] = block_ref(ARCH_STONE if original == "stone_bricks" else original.replace(basis, spec.name))
    models = {}
    for suffix in suffixes:
        original = vanilla_json(jar, "models/block/" + basis + suffix)
        textures = {key: block_ref(top if key in ("top", "bottom") else side) for key in original["textures"]}
        models[spec.name + suffix] = {**original, "textures": textures}
    return state, models


def make_block(jar, spec):
    name = spec.name
    if spec.form == "window":
        facings = {"facing=" + side: entry(name, **({"y": yaw} if yaw else {}))
                   for side, yaw in zip(FACING, (180, 270, 0, 90))}
        return {"variants": facings}, {name: window_model(name)}
    if spec.form == "chimney":
        return {"variants": {"": entry(name)}}, {name: chimney_model()}
    if spec.form != "cube":
        return masonry_shape(jar, spec)
    models = {}
    for index in range(3 if name == ARCH_STONE else 4):
        tile = tile_id(name, index)
        if name in (LOESS, ARCH_STONE):
            top = tile_id(name + "_top", index if name == LOESS else 0)
            models[tile] = child("cube_bottom_top", side=tile, top=top, bottom=top)
        else:
            models[tile] = child("cube_all", all=tile)
    return {"variants": {"": [entry(key) for key in models]}}, models


def default_entry(spec):
    return entry(spec.name + ("_inventory" if spec.form == "wall" else ""))


def full_card(sheet, sprite, x, y):
    sheet.paste(sprite, (x, y), sprite)


def caption(draw, x, y, text, size=15, color="#c1b5a1"):
    draw.text((x, y), text, font=ImageFont.load_default(size=size), fill=color)


def flat_grid(preview, spec, state):
    rng = random.Random(862)
    for row in range(3):
        for col in range(3):
            offset = (16 * col, 16 * row, 0)
            if spec.form == "cube":
                entries = (rng.choice(state["variants"][""]),)
            elif spec.form == "wall":
                entries = wall_entries(state, up="true", east="low", west="low")
            else:
                entries = (default_entry(spec),)
            for item in entries:
                yield from preview.faces(item, offset)


def contact_sheet(preview, states, icons, window):
    sheet = Image.new("RGB", (1456, 1060), "#262721")
    draw = ImageDraw.Draw(sheet)
    ink, panel, rule = "#f3e9d6", "#32332b", "#524f42"
    caption(draw, 30, 22, "R8   Yaodong building blocks", 33, ink)
    caption(draw, 32, 68, "BEATJAP  /  NORTHWEST LOESS DWELLINGS", 15)
    slot = preview.texture("minecraft:gui/sprites/container/slot").resize((40, 40), NEAREST)

    for index, spec in enumerate(SPECS):
        x, y = 30 + (index % 4) * 353, 108 + (index // 4) * 204
        draw.rectangle((x, y, x + 336, y + 186), fill=panel)
        caption(draw, x + 14, y + 10, spec.en, 19, ink)
        draw.line((x + 14, y + 39, x + 321, y + 39), fill=rule)
        draw.rectangle((x + 14, y + 53, x + 109, y + 148), fill="#282a24")
        yaw, pitch = (-18, 42) if spec.form in ("stairs", "slab", "wall") else (0, 0)
        tiles = render(flat_grid(preview, spec, states[spec.name]), (96, 96), yaw, pitch, 2, padding=0)
        full_card(sheet, tiles, x + 14, y + 53)
        hero_yaw = -45 if spec.form == "stairs" else 45
        hero = render(preview.faces(default_entry(spec)), (142, 112), hero_yaw, 29, 4.5)
        full_card(sheet, hero, x + 112, y + 47)
        full_card(sheet, slot, x + 270, y + 79)
        full_card(sheet, icons[spec.name].resize((32, 32), NEAREST), x + 274, y + 83)
        caption(draw, x + 14, y + 158, "3 x 3", 14)
        caption(draw, x + 165, y + 158, "45° view", 14)
        caption(draw, x + 263, y + 131, "Inventory", 14)

    x, y = 1089, 516
    draw.rectangle((x, y, x + 336, y + 186), fill=panel)
    caption(draw, x + 14, y + 10, "Assembled window", 19, ink)
    draw.line((x + 14, y + 39, x + 321, y + 39), fill=rule)
    sheet.paste(window.resize((288, 96), NEAREST), (x + 24, y + 54))
    for col, label in enumerate(("Left", "Center", "Right")):
        caption(draw, x + 57 + 96 * col, y + 158, label, 14)

    caption(draw, 31, 727, "Arch stone stairs", 22, ink)
    caption(draw, 736, 727, "Arch stone slab", 22, ink)
    caption(draw, 921, 733, "Camera views of each slab height", 14)
    stairs, slabs = (states[name]["variants"] for name in (STAIR, SLAB))
    for column, facing in enumerate(FACING):
        for group, start in (("stairs", 30), ("slab", 736)):
            x, y = start + 176 * column, 763
            draw.rectangle((x, y, x + 161, y + 270), fill=panel)
            caption(draw, x + 13, y + 8, facing.title(), 17, ink)
            for row, kind in enumerate(("bottom", "top", "straight") if group == "stairs"
                                       else ("bottom", "top", "double")):
                if group == "stairs":
                    model = (stairs[f"facing={facing},half={kind},shape=straight"],) if kind != "straight" else (
                        stairs[f"facing={facing},half=bottom,shape=inner_left"],
                        stairs[f"facing={facing},half=bottom,shape=outer_left"],
                    )
                    yaw = -42
                else:
                    model, yaw = (slabs[f"type={kind}"],), -42 + 90 * column
                yy = y + 32 + 75 * row
                for i, part in enumerate(model):
                    width = 67 if len(model) == 2 else 85
                    sprite = render(preview.faces(part), (width, 69), yaw, 29, 2.85, padding=2)
                    full_card(sheet, sprite, x + 5 + 69 * i, yy)
                if len(model) == 2:
                    caption(draw, x + 17, yy + 62, "Inner", 12)
                    caption(draw, x + 91, yy + 62, "Outer", 12)
                else:
                    caption(draw, x + 93, yy + 27, kind.title(), 14)
    return sheet


def scene_faces(preview, states):
    rng = random.Random(83046)
    placements = {}

    def material(name, x, y, z):
        variants = states[name]["variants"][""]
        placements[x, y, z] = rng.choice(variants) if isinstance(variants, list) else variants

    def vanilla(name, x, y, z):
        placements[x, y, z] = {"model": "minecraft:block/" + name}

    # Dry biome grass uses the source tiles with a single biome tint.
    grass = preview.texture("minecraft:block/grass_block_top")
    overlay = preview.texture("minecraft:block/grass_block_side_overlay")
    tint = Image.new("RGBA", (16, 16), "#a9ad68")
    grass_side = preview.texture("minecraft:block/grass_block_side").copy()
    grass_side.alpha_composite(ImageChops.multiply(overlay, tint))
    preview.tiles["r8_preview:grass_top"] = ImageChops.multiply(grass, tint)
    preview.tiles["r8_preview:grass_side"] = grass_side
    preview.models["r8_preview_grass"] = {
        "parent": "minecraft:block/cube_bottom_top",
        "textures": {"top": "r8_preview:grass_top", "side": "r8_preview:grass_side",
                     "bottom": "minecraft:block/dirt"},
    }
    grassy_edges = {(0, -3), (0, -2), (1, -2), (0, 3), (0, 4), (1, 5), (2, 5),
                    (12, 5), (13, 5), (14, 4), (14, 3), (14, 1)}
    coarse_edges = {(0, 5), (1, 4), (4, 5), (5, 2), (9, 2), (11, 5), (13, 4), (14, 5)}
    for x in range(15):
        for z in range(-3, 6):
            if (x, z) in grassy_edges:
                placements[x, -1, z] = entry("r8_preview_grass")
            elif (x, z) in coarse_edges:
                vanilla("coarse_dirt", x, -1, z)
            elif z >= 3 and 3 <= x <= 11:
                vanilla("dirt_path", x, -1, z)
            elif z >= 2:
                vanilla("packed_mud", x, -1, z)
            else:
                material(LOESS, x, -1, z)

    # Three equal openings cut into a cliff whose ledges run back in staggered courses.
    contours = {
        1: (1, 3, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 3, 2, 1),
        0: (2, 4, 4, 5, 5, 5, 4, 5, 5, 5, 4, 4, 4, 3, 2),
        -1: (3, 4, 5, 5, 6, 6, 5, 6, 6, 5, 5, 5, 4, 3, 3),
        -2: (2, 4, 5, 5, 6, 6, 6, 6, 6, 6, 5, 4, 4, 3, 2),
    }
    for z, heights in contours.items():
        for x, height in enumerate(heights):
            for y in range(height):
                material(LOESS, x, y, z)

    south = "facing=south"
    stairs, slabs = (states[name]["variants"] for name in (STAIR, SLAB))
    doors = vanilla_json(preview.jar, "blockstates/spruce_door")["variants"]
    for center in (3, 7, 11):
        for x in range(center - 2, center + 3):
            for y in range(3):
                material(WALL_STONE, x, y, 1)
        for x in (center - 1, center + 1):
            material(ARCH_STONE, x, 0, 1)
            vanilla("spruce_trapdoor_open", x, 1, 1)
        for y, half in enumerate(("lower", "upper")):
            placements[center, y, 1] = doors[f"{south},half={half},hinge=left,open=false"]
        for index, window in enumerate(WINDOWS):
            placements[center - 1 + index, 2, 1] = states[window]["variants"][south]
        placements[center, -1, 2] = stairs["facing=north,half=bottom,shape=straight"]
        material(CHIMNEY, center, contours[-1][center], -1)
    material(DAMAGED, 1, 0, 1)
    material(DAMAGED, 9, 1, 1)
    material(DAMAGED, 13, 0, 1)

    # Leave an entrance to the forecourt. Native wall geometry frames the reference blocks.
    for x in (4, 5, 9, 10):
        placements[x, 0, 5] = slabs["type=bottom"]
        vanilla("packed_mud", x, -1, 5)
    vanilla("stone_bricks", 1, 0, 3)
    vanilla("oak_planks", 2, 0, 3)
    vanilla("sand", 3, 0, 4)
    vanilla("packed_mud", 3, -1, 4)

    pieces = [preview.faces(value, (16 * x, 16 * y, 16 * z))
              for (x, y, z), value in placements.items()]
    for x, connections in ((1, {"up": "true", "east": "low"}),
                           (2, {"east": "low", "west": "low"}),
                           (3, {"up": "true", "west": "low"}),
                           (11, {"up": "true", "east": "low"}),
                           (12, {"east": "low", "west": "low"}),
                           (13, {"up": "true", "west": "low"})):
        for value in wall_entries(states[WALL], **connections):
            pieces.append(preview.faces(value, (16 * x, 0, 80)))
    return chain.from_iterable(pieces)


def steve_facing_south(preview, offset=(0, 0, 0)):
    # The vanilla skin faces north; turn Steve toward the courtyard.
    for points, texture, uv, light in steve_faces(preview, (0, 0, 0)):
        turned = [rotate(point, 0, 180, 8) for point in points]
        yield [tuple(value + delta for value, delta in zip(point, offset)) for point in turned], texture, uv, light


def scene_sheet(preview, states, window):
    sheet = Image.new("RGB", (1520, 868), "#dfd8ca")
    draw = ImageDraw.Draw(sheet)
    draw.rectangle((0, 0, 1520, 102), fill="#272921")
    caption(draw, 32, 18, "R8   Yaodong courtyard", 37, "#f5ead6")
    caption(draw, 34, 65, "Three cave dwellings set into a loess cliff", 17, "#c7bba7")
    draw.rectangle((24, 121, 1130, 839), fill="#e9e2d3")
    world = chain(scene_faces(preview, states), steve_facing_south(preview, (120, 0, 49)))
    hero = render(world, (1108, 703), 23, 22, 5.9, padding=26)
    full_card(sheet, hero, 24, 122)

    x = 1164
    dark, muted = "#37372d", "#675b4a"
    caption(draw, x, 143, "Three-part cave window", 24, dark)
    caption(draw, x, 181, "Paper panes and dense wood lattice", 15, muted)
    sheet.paste(window.resize((300, 100), NEAREST), (x, 213))
    for column, label in enumerate(("Left", "Center", "Right")):
        caption(draw, x + 25 + column * 100, 326, label, 15, muted)
    draw.line((x, 365, 1485, 365), fill="#b9ab95")
    caption(draw, x, 386, "Cliff and stonework", 23, dark)
    caption(draw, x, 425, "BEATJAP", 12, muted)
    caption(draw, x + 158, 425, "VANILLA", 12, muted)
    examples = ((LOESS, "Loess cliff"), ("minecraft:block/sand", "Sand"),
                (WALL_STONE, "Wall stone"), ("minecraft:block/stone_bricks", "Stone bricks"),
                (ARCH_STONE, "Arch stone"), ("minecraft:block/oak_planks", "Oak planks"))
    for i, (texture, label) in enumerate(examples):
        xx, yy = x + 158 * (i % 2), 448 + 50 * (i // 2)
        ref = texture if ":" in texture else block_ref(texture)
        full_card(sheet, preview.texture(ref).resize((38, 38), NEAREST), xx, yy)
        caption(draw, xx + 47, yy + 11, label, 15, muted)
    draw.line((x, 613, 1485, 613), fill="#b9ab95")
    caption(draw, x, 634, "Vanilla scale reference", 22, dark)
    steve = steve_facing_south(preview)
    stone = preview.faces({"model": "minecraft:block/stone_bricks"}, (33, 0, -12))
    scale = render(chain(steve, stone), (251, 129), 23, 22, 4, padding=5)
    full_card(sheet, scale, x + 1, 677)
    caption(draw, x + 48, 810, "Steve", 14, muted)
    caption(draw, x + 143, 810, "Stone Bricks", 14, muted)
    return sheet


def write_assets(states, models, tiles, icons):
    for name, texture in tiles.items():
        png_out(ASSETS / "textures/block" / f"{name}.png", texture)
    for name, model in models.items():
        json_out(ASSETS / "models/block" / f"{name}.json", model)
    for spec in SPECS:
        name = spec.name
        png_out(ASSETS / "textures/item" / f"{name}.png", icons[name])
        json_out(ASSETS / "blockstates" / f"{name}.json", states[name])
        json_out(ASSETS / "models/item" / f"{name}.json",
                 {"parent": "minecraft:item/generated", "textures": {"layer0": f"beatjap:item/{name}"}})
        json_out(ASSETS / "items" / f"{name}.json",
                 {"model": {"type": "minecraft:model", "model": f"beatjap:item/{name}"}})

    lang_file = MOD.parent / "_lang_fragment.json"
    lang = json.loads(lang_file.read_text(encoding="utf-8")) if lang_file.exists() else {}
    for language, field in (("zh_cn", "zh"), ("en_us", "en")):
        lang.setdefault(language, {}).update({f"block.beatjap.{spec.name}": getattr(spec, field) for spec in SPECS})
    json_out(lang_file, lang)


def main(jar):
    tiles, joined = make_tiles()
    states, models, icons = {}, {}, {}
    for spec in SPECS:
        states[spec.name], variants = make_block(jar, spec)
        models.update(variants)
    preview = Preview(jar, models.copy(), tiles)
    for spec in SPECS:
        yaw, pitch = (17, 11) if spec.form == "window" else (45, 30)
        if spec.form == "stairs":
            yaw = -45
        icons[spec.name] = render(preview.faces(default_entry(spec)), (16, 16), yaw, pitch, 1, padding=1)

    contact = contact_sheet(preview, states, icons, joined)
    scene = scene_sheet(preview, states, joined)
    write_assets(states, models, tiles, icons)
    png_out(PREVIEW / "gap_r8.png", contact)
    png_out(PREVIEW / "gap_r8_scene.png", scene)
    print(f"Generated {len(SPECS)} block specs, {len(tiles)} textures and two R8 previews.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR,
                        help="path to the Minecraft 26.3 client jar")
    with ZipFile(parser.parse_args().client_jar) as archive:
        main(archive)
