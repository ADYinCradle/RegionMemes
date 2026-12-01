"""Generate T3 shop fittings and preview them against the Minecraft 26.3 client assets."""

import json
import math
import random
from argparse import ArgumentParser
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from runpy import run_path
from typing import Callable
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parent
ASSETS = MOD / "src/main/resources/assets/beatjap"
PREFIX = "shop_fitting_"
CLIENT = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
DIRECTIONS = {"south": 0, "west": 90, "north": 180, "east": 270}
FULL_UV = (0, 0, 16, 16)
PREVIEW_BG = "#e5dfd2"
INK = "#302b26"
MUTED = "#645b50"

# Use the same UV conventions and depth-buffered preview as the fortification set.
fortification = run_path(str(Path(__file__).with_name("fortification_assets.py")))
put_json = fortification["put_json"]
face_vertices = fortification["face_vertices"]
paint_face = fortification["paint_face"]
rotate_element = fortification["rotate"]


def grain(seed, palette, length=5):
    """Sparse, wrapped wood flecks across the grain's horizontal direction."""
    rng = random.Random(seed)
    tile = Image.new("RGB", (16, 16), palette[1])
    draw = ImageDraw.Draw(tile)
    for _ in range(24):
        x, y = rng.randrange(16), rng.randrange(16)
        color = palette[rng.choice((0, 2, 2))]
        for step in range(rng.randint(1, length)):
            draw.point(((x + step) % 16, y), color)
    return tile


def block_tiles():
    patina = grain(301, ("#563a29", "#644531", "#76533c"))
    upright = grain(302, ("#4b3528", "#583e2e", "#694b36")).transpose(Image.Transpose.ROTATE_90)
    seat = grain(303, ("#60432f", "#705039", "#825d42"), 7)
    rail = grain(304, ("#423025", "#50382a", "#624633"), 7)
    boards = grain(305, ("#533a2c", "#6b4b36", "#7a5940"), 7).transpose(Image.Transpose.ROTATE_90)
    draw = ImageDraw.Draw(boards)
    draw.line((5, 0, 5, 15), fill="#72523b", width=4)
    for x in (0, 4, 9, 12):
        draw.line((x, 0, x, 15), fill="#432f23")
        draw.line((x + 1, 0, x + 1, 15), fill="#805e43")
    for x, y, length in ((2, 2, 4), (6, 10, 5), (7, 0, 3), (11, 5, 4), (14, 12, 6)):
        draw.point([(x, (y + i) % 16) for i in range(length)], fill="#5b3e2d")

    panel = grain(306, ("#422c21", "#593c2b", "#694733"), 6)
    draw = ImageDraw.Draw(panel)
    draw.line((0, 1, 15, 1), fill="#735039")
    draw.line((0, 14, 15, 14), fill="#3c291f")
    for x in (1, 9):
        draw.rectangle((x, 3, x + 5, 12), fill="#493124")
        draw.rectangle((x + 1, 4, x + 4, 11), fill="#61422e")
        draw.line((x + 1, 11, x + 4, 11), fill="#74513a")
        draw.line((x + 4, 5, x + 4, 8), fill="#674833")

    iron = grain(307, ("#42413f", "#5a5c5a", "#737571"), 3)
    draw = ImageDraw.Draw(iron)
    draw.line((0, 0, 0, 15), fill="#787b76")
    draw.line((1, 0, 1, 15), fill="#545653")
    draw.point([(0, 4), (0, 11), (1, 7)], fill="#92928a")

    copper = grain(308, ("#9d5e39", "#b87747", "#d5965d"), 4)
    draw = ImageDraw.Draw(copper)
    draw.line((0, 0, 15, 0), fill="#ce925f")
    draw.line((0, 4, 15, 4), fill="#8c5134")
    draw.point([(1, 1), (1, 2), (2, 1)], fill="#e2ad75")

    porcelain = grain(309, ("#c4c9b9", "#e0dfca", "#f2eedb"), 3)
    draw = ImageDraw.Draw(porcelain)
    draw.line((0, 2, 15, 2), fill="#6e8f87")
    draw.line((0, 3, 15, 3), fill="#b0c2b1")
    return {"boards": boards, "rail": rail, "patina": patina, "upright": upright, "seat": seat,
            "panel": panel, "iron": iron, "copper": copper, "porcelain": porcelain}


def face(tile, uv):
    return {"texture": "#" + tile, "uv": uv}


def box(start, end, tile, *, top=None, front=None, overrides=None):
    width, height, depth = (end[i] - start[i] for i in range(3))
    faces = {
        "north": face(tile, (0, 0, width, height)),
        "south": face(front or tile, (0, 0, width, height)),
        "west": face(tile, (0, 0, depth, height)),
        "east": face(tile, (0, 0, depth, height)),
        "up": face(top or tile, (0, 0, width, depth)),
        "down": face(tile, (0, 0, width, depth)),
    }
    faces.update(overrides or {})
    return {"from": start, "to": end, "faces": faces}


def shutter(style, half):
    # The upper and lower courses place their tracks only at the lintel and sill.
    upper = half == "upper"
    track_y = 15 if upper else 0
    parts = [box((0, track_y, z), (16, track_y + 1, z + 1), "rail") for z in (11, 15)]
    if style == "stowed":
        for x, z, reach in ((11, 12.5, 14), (10, 10.25, 15), (11.5, 8, 14)):
            parts.append(box((x, 0, z), (x + 4.5, reach if upper else 16, z + 1.75), "boards"))
        return parts

    width = 16 if style == "closed" else 8
    low, high = (0, 15) if upper else (1, 16)
    v = 16 - high
    parts.append(box((0, low, 12), (width, high, 15), "upright", overrides={
        "north": face("boards", (0, v, width, v + high - low)),
        "south": face("boards", (0, v, width, v + high - low)),
    }))
    return parts


def square_table():
    legs = [box((x, 0, z), (x + 2, 10, z + 2), "upright") for x in (2, 12) for z in (2, 12)]
    return [*legs, box((2, 10, 2), (14, 12, 14), "rail"),
            box((1, 12, 1), (15, 14, 15), "patina")]


def long_bench():
    return [box((x, 0, 6), (x + 2, 5, 10), "upright") for x in (1, 13)] + [
        box((3, 2, 7.5), (13, 3.5, 8.5), "rail"),
        box((0, 5, 5), (16, 7, 11), "patina", top="seat"),
    ]


def tea_set():
    spout = box((1.75, 2.5, 5), (5.25, 3.75, 6.5), "copper")
    spout["rotation"] = {"origin": (5, 3, 5.75), "axis": "z", "angle": -22.5}
    bowl_band = face("porcelain", (0, 1, 3.25, 3.25))
    return [
        box((4, 0, 3.5), (8.5, 3.5, 8), "copper"),
        box((4.5, 3.5, 4), (8, 4.25, 7.5), "copper"),
        box((5.75, 4.25, 5.25), (6.75, 5, 6.25), "copper"),
        spout,
        box((8.5, 2.75, 5.75), (10, 3.5, 6.75), "copper"),
        box((9.4, 1, 5.75), (10.25, 2.75, 6.75), "copper"),
        box((8.5, 1, 5.75), (9.4, 1.75, 6.75), "copper"),
        box((9, 0, 8.5), (13.75, 0.5, 13.25), "porcelain"),
        box((9.75, 0.5, 9.25), (13, 2.75, 12.5), "porcelain", overrides=dict.fromkeys(
            ("north", "south", "west", "east"), bowl_band)),
        box((9.5, 2.75, 9), (13.25, 3.25, 12.75), "porcelain"),
        box((11, 3.25, 10.5), (11.75, 3.75, 11.25), "porcelain"),
    ]


def pawn_counter():
    return [box((0, 0, 3), (16, 2, 13), "rail"),
            box((0, 2, 4), (16, 18, 12), "upright", front="panel"),
            box((0, 18, 2), (16, 20, 14), "patina", top="seat")]


def counter_grille():
    # Four pixels above this block's base, it sits flush on the 20-pixel counter.
    return [box((0, 15, 7), (16, 16, 9), "iron"),
            box((0, 4, 7), (1, 15, 9), "iron"),
            box((15, 4, 7), (16, 15, 9), "iron"),
            box((0, 9, 7.25), (16, 10, 8.75), "iron"),
            box((3.75, 4, 7.25), (4.5, 9, 8.75), "iron"),
            box((11.5, 4, 7.25), (12.25, 9, 8.75), "iron"),
            *[box((x, 10, 7.5), (x + 0.85, 15, 8.5), "iron") for x in (3.75, 7.575, 11.5)]]


@dataclass(frozen=True)
class Spec:
    id: str
    zh_cn: str
    en_us: str
    material: str
    build: Callable
    two_halves: bool = False
    directional: bool = True

    @property
    def name(self):
        return PREFIX + self.id


SPECS = (
    Spec("shutter_closed", "排门板（全闭）", "Shop Shutter · Closed", "boards",
         lambda half: shutter("closed", half), two_halves=True),
    Spec("shutter_half_open", "排门板（半开）", "Shop Shutter · Half Open", "boards",
         lambda half: shutter("half_open", half), two_halves=True),
    Spec("shutter_stowed", "排门板（收起）", "Shop Shutter · Stowed", "boards",
         lambda half: shutter("stowed", half), two_halves=True),
    Spec("square_table", "八仙桌", "Eight Immortals Square Table", "patina", square_table, directional=False),
    Spec("long_bench", "长条凳", "Long Bench", "seat", long_bench),
    Spec("tea_set", "茶具摆件", "Gaiwan and Copper Kettle", "porcelain", tea_set),
    Spec("pawn_counter", "当铺高柜台", "Tall Pawnshop Counter", "panel", pawn_counter),
    Spec("counter_grille", "柜台铁栅", "Iron Counter Grille", "iron", counter_grille),
)


def inventory_icon(spec):
    tile = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(tile)
    rect, line, poly = draw.rectangle, draw.line, draw.polygon
    dark, wood, lit, edge = "#402a20", "#694933", "#865e40", "#aa7b52"
    if spec.two_halves:
        if spec.id == "shutter_stowed":
            for x, y in ((8, 3), (9, 2), (10, 1)):
                rect((x, y, x + 2, 13), wood)
                line((x, y, x, 13), lit)
            line((12, 1, 12, 13), dark)
        else:
            right = 12 if spec.id == "shutter_closed" else 7
            rect((3, 1, right, 14), wood)
            for x in range(3, right + 1, 3):
                line((x, 2, x, 13), dark)
                line((x + 1, 2, x + 1, 13), lit)
            if right == 12:
                line((12, 3, 12, 12), dark)
        rect((2, 1, 13, 1), lit)
        rect((2, 14, 13, 14), dark)
        line((3, 13, 12, 13), lit)
    elif spec.id == "square_table":
        for x, y in ((3, 7), (7, 9), (12, 7), (9, 5)):
            rect((x, y, x + 1, y + 4), dark)
            line((x, y, x, y + 3), wood)
        poly([(1, 5), (7, 8), (14, 5), (14, 7), (7, 10), (1, 7)], dark)
        line([(1, 6), (7, 9), (14, 6)], wood)
        poly([(1, 5), (8, 2), (14, 5), (7, 8)], lit)
        line([(2, 5), (8, 2), (13, 5)], edge)
        line((6, 6, 10, 4), wood)
    elif spec.id == "long_bench":
        for x, y in ((2, 9), (11, 6)):
            rect((x, y, x + 1, y + 4), dark)
            line((x, y, x, y + 3), wood)
        line((4, 11, 10, 8), wood)
        poly([(1, 9), (4, 10), (14, 6), (14, 8), (4, 12), (1, 11)], dark)
        line((4, 11, 14, 7), wood)
        poly([(1, 9), (11, 5), (14, 6), (4, 10)], lit)
        line((1, 9, 11, 5), edge)
    elif spec.id == "tea_set":
        copper, highlight, shadow = "#b77a49", "#e1a573", "#794729"
        poly([(0, 4), (2, 4), (3, 7), (5, 8), (4, 10), (2, 8)], shadow)
        line([(1, 5), (2, 7), (4, 8)], copper)
        line([(10, 6), (12, 6), (13, 7), (13, 9), (11, 10)], shadow)
        line((11, 6, 12, 6), highlight)
        poly([(4, 6), (9, 6), (11, 8), (11, 11), (9, 13), (5, 13), (3, 11), (3, 8)], shadow)
        poly([(4, 7), (9, 7), (10, 9), (10, 11), (8, 12), (4, 11)], copper)
        line([(4, 8), (5, 7), (8, 7)], highlight)
        rect((6, 5, 7, 6), shadow)
        draw.point((6, 5), highlight)
        rect((9, 13, 15, 14), "#738b81")
        poly([(9, 10), (14, 10), (15, 11), (14, 13), (10, 13)], "#93a49b")
        rect((10, 11, 14, 12), "#d4d9c6")
        line((10, 10, 14, 10), "#f1edd7")
        draw.point((12, 9), "#f1edd7")
    elif spec.id == "pawn_counter":
        poly([(2, 5), (11, 5), (14, 3), (14, 11), (11, 13), (2, 13)], dark)
        rect((2, 6, 11, 12), wood)
        for x in (3, 7):
            rect((x, 7, x + 2, 11), dark)
            line((x + 1, 8, x + 1, 10), lit)
        poly([(1, 4), (4, 2), (13, 2), (15, 4), (12, 6), (1, 6)], dark)
        poly([(1, 4), (4, 2), (13, 2), (15, 3), (12, 5), (1, 5)], lit)
        line((2, 4, 12, 4), edge)
    else:
        dark, metal, shine = "#444744", "#646863", "#999d92"
        rect((1, 3, 14, 4), dark)
        line((2, 3, 13, 3), shine)
        for x in (1, 4, 7, 10, 13):
            rect((x, 5, x + 1, 9 if x in (7, 10) else 13), dark)
            line((x, 5, x, 9 if x in (7, 10) else 13), metal)
        line((1, 9, 14, 9), metal)
        draw.point([(1, 6), (4, 7), (10, 6), (13, 11)], shine)
    return tile


def model(spec, elements):
    keys = dict.fromkeys(surface["texture"][1:] for part in elements for surface in part["faces"].values())
    return {"parent": "minecraft:block/block", "textures": {"particle": "#" + spec.material,
            **{key: "beatjap:block/" + PREFIX + key for key in (spec.material, *keys)}},
            "elements": elements}


def build_models(spec):
    if spec.two_halves:
        return {half: model(spec, spec.build(half)) for half in ("lower", "upper")}
    return {"": model(spec, spec.build())}


def model_name(spec, half):
    return spec.name + ("_" + half if half else "")


def write_assets(spec, models, icon):
    variants = {}
    faces = DIRECTIONS if spec.directional else {"": 0}
    for half, block in models.items():
        name = model_name(spec, half)
        put_json(ASSETS / "models/block" / (name + ".json"), block)
        for facing, angle in faces.items():
            key = ",".join(part for part in (f"facing={facing}" if facing else "",
                                             f"half={half}" if half else "") if part)
            variant = {"model": "beatjap:block/" + name}
            if angle:
                variant["y"] = angle
            variants[key] = variant

    filename = spec.name + ".json"
    put_json(ASSETS / "blockstates" / filename, {"variants": variants})
    put_json(ASSETS / "models/item" / filename, {"parent": "minecraft:item/generated",
             "textures": {"layer0": "beatjap:item/" + spec.name}})
    put_json(ASSETS / "items" / filename, {"model": {"type": "minecraft:model",
             "model": "beatjap:item/" + spec.name}})
    icon.save(ASSETS / "textures/item" / (spec.name + ".png"))


@dataclass(frozen=True)
class Instance:
    elements: list
    offset: tuple = (0, 0, 0)
    yaw: int = 0


def place(models, key, x=0, y=0, z=0, yaw=0):
    return [Instance(block["elements"], (x, y + 16 * (half == "upper"), z), yaw)
            for half, block in models[key].items()]


def render(instances, tiles, size, origin, scale):
    image = Image.new("RGBA", size)
    depths = [[-math.inf] * size[0] for _ in range(size[1])]
    light = {"up": 1.0, "south": 0.88, "west": 0.75, "east": 0.74, "north": 0.85, "down": 0.60}
    diagonal = math.sqrt(0.5)
    elevation = math.radians(27)
    rise, run = math.sin(elevation), math.cos(elevation)

    def project(point):
        x, y, z = point
        across, toward = (x - z) * diagonal, (x + z) * diagonal
        return (origin[0] + scale * across, origin[1] + scale * (rise * toward - run * y),
                run * toward + rise * y)

    for instance in instances:
        for part in instance.elements:
            vertices = face_vertices(part)
            for direction, surface in part["faces"].items():
                points = []
                for point in vertices[direction]:
                    if "rotation" in part:
                        point = rotate_element(point, part["rotation"])
                    if instance.yaw:
                        point = rotate_element(point, {"origin": (8, 8, 8), "axis": "y", "angle": -instance.yaw})
                    points.append(project(tuple(a + b for a, b in zip(point, instance.offset))))
                side = direction
                if instance.yaw and direction in DIRECTIONS:
                    side = tuple(DIRECTIONS)[(DIRECTIONS[direction] + instance.yaw) // 90 % 4]
                tile = tiles[surface["texture"][1:]]
                light_side = part.get("shade_direction_override", side)
                paint_face(image, depths, points, tile, surface.get("uv", FULL_UV), light[light_side])
    return image


def tiled(tile):
    result = Image.new("RGB", (48, 48))
    for row in range(3):
        for col in range(3):
            result.paste(tile, (col * 16, row * 16))
    return result.resize((96, 96), Image.Resampling.NEAREST)


def write_sheet(models, tiles, icons):
    sheet = Image.new("RGB", (1504, 775), PREVIEW_BG)
    draw = ImageDraw.Draw(sheet)
    title, body, small = [ImageFont.load_default(size=size) for size in (30, 17, 13)]
    draw.text((25, 16), "Shop fittings", INK, font=title)
    draw.text((1478, 30), "BEATJAP  /  T3", MUTED, font=small, anchor="ra")
    draw.line((25, 62, 1479, 62), fill="#b6aa98")

    preview_tiles = {n: tile.convert("RGBA") for n, tile in tiles.items()}
    preview_tiles["display_floor"] = Image.new("RGBA", (16, 16), "#c5bbaa")
    for index, spec in enumerate(SPECS):
        x, y = 25 + index % 4 * 366, 75 + index // 4 * 266
        draw.rectangle((x, y, x + 354, y + 250), fill="#f1ecdf", outline="#cfc5b4")
        draw.text((x + 13, y + 13), spec.en_us, INK, font=body)
        draw.line((x + 13, y + 38, x + 341, y + 38), fill="#e2d8c8")
        scale, baseline = (5.6, 142) if spec.two_halves else (7, 126)
        if spec.id == "tea_set":
            scale, baseline = 8, 108
        stage = Instance([box((0, -0.7, 0), (16, 0, 16), "display_floor")])
        instances = place(models, spec.id)
        if spec.id == "counter_grille":
            instances = place(models, spec.id, y=-4)
        sprite = render([stage, *instances], preview_tiles, (231, 208), (115, baseline), scale)
        sheet.paste(sprite, (x + 5, y + 42), sprite)
        draw.rectangle((x + 255, y + 49, x + 310, y + 104), fill="#d9cfbe", outline="#cfc5b4")
        icon = icons[spec.id].resize((48, 48), Image.Resampling.NEAREST)
        sheet.paste(icon, (x + 259, y + 53), icon)
        draw.text((x + 283, y + 109), "Inventory", MUTED, font=small, anchor="ma")
        sheet.paste(tiled(tiles[spec.material]), (x + 235, y + 133))
        draw.text((x + 283, y + 232), "3 x 3 texture", MUTED, font=small, anchor="ma")

    draw.text((25, 614), "Block textures  /  3 x 3", INK, font=body)
    for index, (key, label) in enumerate((
        ("boards", "Shutter boards"), ("rail", "Track and apron"), ("patina", "Patinated wood"),
        ("upright", "Upright timber"), ("seat", "Polished plank"), ("panel", "Recessed panels"),
        ("iron", "Forged iron"), ("copper", "Copper"), ("porcelain", "Glazed porcelain"),
    )):
        x = 25 + index * 164
        sheet.paste(tiled(tiles[key]), (x, 645))
        draw.text((x, 746), label, MUTED, font=small)
    sheet.save(ROOT / "_preview/gap_t3.png")


def jar_image(jar, path):
    return Image.open(BytesIO(jar.read("assets/minecraft/textures/" + path + ".png"))).convert("RGBA")


def steve(tiles, skin):
    parts = []
    for name, bounds, size, origin in (
        ("head", (4, 24, 4), (8, 8, 8), (0, 0)),
        ("body", (4, 12, 6), (8, 12, 4), (16, 16)),
        ("right_arm", (0, 12, 6), (4, 12, 4), (40, 16)),
        ("left_arm", (12, 12, 6), (4, 12, 4), (32, 48)),
        ("right_leg", (4, 0, 6), (4, 12, 4), (0, 16)),
        ("left_leg", (8, 0, 6), (4, 12, 4), (16, 48)),
    ):
        w, h, d = size
        u, v = origin
        x, y, z = bounds
        regions = {
            "up": (u + d, v, w, d), "down": (u + d + w, v, w, d),
            "west": (u, v + d, d, h), "south": (u + d, v + d, w, h),
            "east": (u + d + w, v + d, d, h), "north": (u + 2 * d + w, v + d, w, h),
        }
        surfaces = {}
        for side, (i, j, tw, th) in regions.items():
            key = f"steve/{name}/{side}"
            tile = Image.new("RGBA", (16, 16))
            tile.paste(skin.crop((i, j, i + tw, j + th)))
            tiles[key] = tile
            surfaces[side] = face(key, (0, 0, tw, th))
        # Minecraft's wide player model is 32 pixels high before scaling to 1.8 blocks.
        start = (x * .9, y * .9, z * .9)
        end = ((x + w) * .9, (y + h) * .9, (z + d) * .9)
        parts.append({"from": start, "to": end, "faces": surfaces})
    return parts


def write_scene(models, tiles, client):
    with ZipFile(client) as jar:
        preview_tiles = {name: jar_image(jar, "block/" + name).crop(FULL_UV) for name in (
            "stone_bricks", "bricks", "mud_bricks", "smooth_stone", "oak_planks", "spruce_planks",
            "stripped_spruce_log", "stripped_spruce_log_top", "glass", "crafting_table_front",
            "crafting_table_side", "crafting_table_top", "lantern",
        )}
        player = steve(preview_tiles, jar_image(jar, "entity/player/wide/steve"))
        lantern = json.loads(jar.read("assets/minecraft/models/block/template_lantern.json"))["elements"]
    preview_tiles.update({name: tile.convert("RGBA") for name, tile in tiles.items()})
    world = []

    def vanilla(tile, x, y, z, start=(0, 0, 0), end=(16, 16, 16), **faces):
        world.append(Instance([box(start, end, tile, **faces)], (x, y, z)))

    for x in range(10):
        for z in range(5):
            floor = "stone_bricks" if z == 4 else "smooth_stone" if x < 4 else "oak_planks" if x < 7 else "spruce_planks"
            vanilla("stone_bricks", x * 16, -11, z * 16, end=(16, 7, 16))
            vanilla(floor, x * 16, -4, z * 16, end=(16, 4, 16))

    for x in (0, 4):
        for y in (0, 16, 32):
            vanilla("stripped_spruce_log", x * 16, y, 16, (7, 3 if y == 0 else 0, 8), (16, 16, 16),
                    top="stripped_spruce_log_top")
        vanilla("stone_bricks", x * 16, 0, 16, (6, 0, 7), (16, 3, 16))
    for x, key in enumerate(("shutter_closed", "shutter_half_open", "shutter_stowed"), 1):
        world.extend(place(models, key, 16 * x + 1, 0, 16))
        vanilla("spruce_planks", x * 16, 32, 16, (0, 0, 8), (16, 5, 16))
        vanilla("bricks", x * 16, 37, 16, (0, 0, 7), (16, 8, 16))
        vanilla("smooth_stone", x * 16, 45, 16, (0, 0, 6), (16, 3, 16))

    for x in range(5, 10):
        wall = "mud_bricks" if x < 7 else "stone_bricks"
        for y in (0, 16):
            if x in (6, 8) and y == 16:
                vanilla("glass", 16 * x, y, 0, (0, 0, 4), (16, 16, 4))
            else:
                vanilla(wall, 16 * x, y, 0, end=(16, 16, 7))
        vanilla("stripped_spruce_log", 16 * x, 32, 0, end=(16, 4, 8),
                top="stripped_spruce_log_top")

    world.append(Instance(lantern, (23, 0, 47)))
    vanilla("crafting_table_side", 96, 0, 7, top="crafting_table_top", front="crafting_table_front")

    world.extend(place(models, "square_table", 81, 0, 31))
    world.extend(place(models, "tea_set", 81, 14, 31))
    world.extend(place(models, "long_bench", 81, 0, 46))
    world.extend(place(models, "long_bench", 67, 0, 31, yaw=90))
    world.append(Instance(player, (65, 0, 57)))
    for x in (7, 8, 9):
        world.extend(place(models, "pawn_counter", 16 * x, 0, 35))
        world.extend(place(models, "counter_grille", 16 * x, 16, 35))

    size = (1504, 869)
    sheet = Image.new("RGB", size, PREVIEW_BG)
    sprite = render(world, preview_tiles, size, (565, 277), 6.2)
    sheet.paste(sprite, (0, 0), sprite)
    draw = ImageDraw.Draw(sheet)
    title, body, small = [ImageFont.load_default(size=size) for size in (30, 18, 15)]
    draw.text((25, 16), "County-town shopfront and interiors", INK, font=title)
    draw.text((1479, 30), "MINECRAFT 26.3  /  SCALE STUDY", MUTED, font=small, anchor="ra")
    draw.line((25, 62, 1479, 62), fill="#b6aa98")
    draw.text((26, 91), "Shopfront", INK, font=body)
    draw.text((26, 115), "Closed · half open · stowed", MUTED, font=small)
    draw.text((26, 157), "Tea room", INK, font=body)
    draw.text((26, 181), "Square table · long benches · gaiwan and kettle", MUTED, font=small)
    draw.text((26, 223), "Pawnshop", INK, font=body)
    draw.text((26, 247), "Tall counter · iron grille", MUTED, font=small)
    draw.line((25, 829, 1479, 829), fill="#b6aa98")
    draw.text((25, 843), "Vanilla references   Steve · crafting table · lantern · stone bricks · oak and spruce planks",
              MUTED, font=small)
    sheet.save(ROOT / "_preview/gap_t3_scene.png")


def main(client):
    tiles = block_tiles()
    models = {spec.id: build_models(spec) for spec in SPECS}
    icons = {spec.id: inventory_icon(spec) for spec in SPECS}
    for directory in (ASSETS / "textures/block", ASSETS / "textures/item", ROOT / "_preview"):
        directory.mkdir(parents=True, exist_ok=True)
    for key, tile in tiles.items():
        tile.save(ASSETS / "textures/block" / (PREFIX + key + ".png"))
    for spec in SPECS:
        write_assets(spec, models[spec.id], icons[spec.id])
    put_json(ROOT / "_lang_fragment.json", {
        language: {"block.beatjap." + spec.name: getattr(spec, language) for spec in SPECS}
        for language in ("zh_cn", "en_us")
    })
    write_sheet(models, tiles, icons)
    write_scene(models, tiles, client)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT, help="Minecraft 26.3 client JAR for the scene.")
    args = parser.parse_args()
    if not args.client_jar.is_file():
        parser.error(f"Client JAR not found: {args.client_jar}")
    main(args.client_jar)
