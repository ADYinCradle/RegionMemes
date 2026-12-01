"""Generate the C2 Bund facade textures, models, language fragment and previews."""

import json
import math
import random
from argparse import ArgumentParser
from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageColor, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjap"
PREVIEW = MOD.parent / "_preview"
CLIENT = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
PREFIX = "bund_"
FACING = {"south": 0, "west": 90, "north": 180, "east": 270}
SIDES = ("north", "south", "east", "west")
FACES = (*SIDES, "up", "down")
FULL_UV = (0, 0, 16, 16)

common = run_path(str(MOD / "tools/fortification_assets.py"))
face_vertices = common["face_vertices"]
paint_face = common["paint_face"]
rotate = common["rotate"]
put_json = common["put_json"]

# Three stone tones per finish, with sparse chisel or mineral marks.
GRANITE = ("#8b847b", "#9e978b", "#b2a99a")
DRESSED = ("#aba497", "#b4ada0", "#bdb6a8")
LIMESTONE = ("#b9b2a2", "#c9c2b0", "#d8cfba")
IRON = ("#30383a", "#47555a", "#67777a")

# Unpainted copper patina shared with the shrine roof. Keep these swatches together.
VERDIGRIS = {
    "underlap": "#30584d", "shadow": "#427666", "mid": "#518a76",
    "light": "#67a08a", "lip": "#7bad94", "mottle": "#5d917b",
}
SLATE = {
    "underlap": "#32383d", "shadow": "#454c53", "mid": "#545d65",
    "light": "#656e77", "lip": "#777e83", "mottle": "#5d646c",
}


@dataclass(frozen=True)
class BlockSpec:
    name: str
    zh: str
    en: str
    tile: str
    kind: str = "cube"

    @property
    def id(self):
        return PREFIX + self.name


SPECS = (
    BlockSpec("granite_rough", "粗面花岗岩基座", "Rough Granite Plinth", "granite_rough"),
    BlockSpec("granite_smooth", "光面花岗岩基座", "Smooth Granite Plinth", "granite_smooth"),
    BlockSpec("granite_belt", "带腰线花岗岩基座", "Banded Granite Plinth", "granite_belt", "facing"),
    BlockSpec("pilaster_base", "古典壁柱柱础", "Pilaster Base", "pilaster_base", "facing"),
    BlockSpec("pilaster_shaft", "古典壁柱柱身", "Fluted Pilaster Shaft", "pilaster_shaft", "facing"),
    BlockSpec("pilaster_capital", "古典壁柱柱头", "Pilaster Capital", "pilaster_capital", "facing"),
    BlockSpec("iron_window", "方格铁框窗身", "Iron Grid Window", "iron_window", "facing"),
    BlockSpec("iron_window_arch", "铁框窗半圆拱顶", "Arched Iron Fanlight", "iron_window_arch", "facing"),
    BlockSpec("verdigris_tiles", "铜绿瓦", "Verdigris Roof Tiles", "verdigris_tiles", "roof"),
    BlockSpec("slate_tiles", "深灰石板瓦", "Dark Slate Roof Tiles", "slate_tiles", "roof"),
    BlockSpec("clock_dial", "大钟表盘", "Tower Clock Dial", "clock_dial", "facing"),
    BlockSpec("granite_damaged", "破损花岗岩基座", "Chipped Granite Plinth", "granite_damaged"),
    BlockSpec("verdigris_tiles_stairs", "铜绿瓦楼梯", "Verdigris Tile Stairs", "verdigris_tiles", "stairs"),
    BlockSpec("verdigris_tiles_slab", "铜绿瓦半砖", "Verdigris Tile Slab", "verdigris_tiles", "slab"),
    BlockSpec("slate_tiles_stairs", "深灰石板瓦楼梯", "Dark Slate Tile Stairs", "slate_tiles", "stairs"),
    BlockSpec("slate_tiles_slab", "深灰石板瓦半砖", "Dark Slate Tile Slab", "slate_tiles", "slab"),
)


def stone(seed, colors, clusters, flecks):
    colors = tuple(map(ImageColor.getrgb, colors))
    dark, mid, light = colors
    image = Image.new("RGB", (16, 16), mid)
    rng = random.Random(seed)

    def stamp(x, y, shape, color):
        for dx, dy in shape:
            image.putpixel(((x + dx) % 16, (y + dy) % 16), color)

    for index in range(clusters):
        x, y = rng.randrange(16), rng.randrange(16)
        length = rng.randrange(2, 5)
        shape = [(dx, 0) for dx in range(length)]
        if index % 3 == 0:
            shape += [(dx, 1) for dx in range(1, length)]
        stamp(x, y, shape, dark if index % 3 == 1 else light)
    for _ in range(flecks):
        stamp(rng.randrange(16), rng.randrange(16), [(0, 0)], rng.choice(colors))
    return image


def granite_courses():
    image = stone(420, GRANITE, 25, 23)
    draw = ImageDraw.Draw(image)
    for y, joint in ((0, 5), (8, 12)):
        draw.line((0, y, 15, y), fill="#7d776e")
        draw.line((0, y + 1, 15, y + 1), fill="#aca396")
        draw.line((joint, y + 1, joint, y + 7), fill="#827b70")
        draw.line((joint + 1, y + 1, joint + 1, y + 5), fill="#b2a99a")
    return image


def chipped_granite(image):
    image = image.copy()
    draw = ImageDraw.Draw(image)
    draw.polygon([(10, 8), (15, 8), (15, 10), (13, 11), (11, 10)], fill="#6c6860")
    draw.line([(11, 11), (12, 12), (13, 12), (15, 11)], fill="#b6ad9b")
    draw.line([(12, 12), (12, 13), (11, 14)], fill="#837b6d")
    draw.point([(4, 4), (6, 5), (9, 13), (8, 14)], fill="#807a70")
    return image


def belt_front(smooth):
    image = smooth.copy()
    draw = ImageDraw.Draw(image)
    for y, color in ((4, "#d2cabb"), (5, "#beb5a4"), (6, "#b3a998"),
                     (7, "#8f877a"), (8, "#82796e"), (9, "#c3baaa"), (10, "#958d80")):
        draw.line((0, y, 15, y), fill=color)
    draw.line((2, 6, 6, 6), fill="#bdb3a3")
    draw.line((11, 6, 14, 6), fill="#aa9f90")
    return image


def pilaster_tiles(stone_tile):
    base, shaft, capital = (stone_tile.copy() for _ in range(3))
    draw = ImageDraw.Draw(shaft)
    for x in (5, 8, 11):
        # A one-texel flute with a light lip to the left.
        draw.line((x - 1, 0, x - 1, 15), fill="#d6cdb8")
        draw.line((x, 0, x, 15), fill="#9f998a")
        draw.point([(x, 3 + x % 3), (x, 11 + x % 2)], fill="#aaa292")
    draw = ImageDraw.Draw(base)
    for y, x0, x1, color in (
        (5, 2, 13, "#e0d5bc"), (7, 2, 13, "#a49a87"), (8, 1, 14, "#d8cdb5"),
        (10, 1, 14, "#aa9e89"), (11, 0, 15, "#e0d5bc"), (15, 0, 15, "#ada28f"),
    ):
        draw.line((x0, y, x1, y), fill=color)
    draw = ImageDraw.Draw(capital)
    for y, x0, x1, color in (
        (2, 0, 15, "#e3dac3"), (5, 0, 15, "#ad9f89"), (6, 1, 14, "#decfb5"),
        (9, 1, 14, "#ad9f89"), (10, 2, 13, "#ddd0b7"), (12, 2, 13, "#aaa08d"),
    ):
        draw.line((x0, y, x1, y), fill=color)
    draw.line((4, 7, 5, 7), fill="#a49a86")
    draw.line((10, 7, 11, 7), fill="#a49a86")
    draw.point([(4, 8), (11, 8)], fill="#e0d6c0")
    return base, shaft, capital


def window_tiles(ashlar, arch):
    pane = Image.new("RGBA", (16, 16))
    surround = ashlar.convert("RGBA")
    surround_draw = ImageDraw.Draw(surround)
    glass = ImageDraw.Draw(pane)
    dark, mid, light = IRON
    edges = (8, 8, 6, 4, 3, 2, 2, 1, *([1] * 8)) if arch else (1,) * 16
    for y, left in enumerate(edges):
        right = 15 - left
        if arch:
            # Project the masonry outline on a single face, with a squared keystone.
            outer = max(0, edges[min(15, y + 2)] - 2)
            surround_draw.line((outer, y, 15 - outer, y),
                               fill="#c2b9a9" if y in (0, 2, 5, 7) else "#a59c8c")
        if left > right:
            continue
        surround_draw.line((left, y, right, y), fill=(0, 0, 0, 0))
        glass.line((left, y, right, y), fill="#56686d" if y < 8 else "#48595e")
        glass.point([(left, y), (right, y), (8, y)], fill=dark)
        glass.point((7, y), fill=mid if y % 6 else light)
        if right - left >= 5 and y in (5, 11):
            glass.point([(left + 2, y), (right - 3, y)], fill="#a5b7b6")
        if right - left >= 5 and y in (6, 12):
            glass.point([(left + 1, y), (right - 4, y)], fill="#839899")
        if y in (0, 7, 15) and (not arch or y in (7, 15)):
            glass.line((left, y, right, y), fill=mid if y == 7 else dark)
    if arch:
        # Color behind the rim stays dark when the inset is viewed obliquely.
        backing = Image.new("RGBA", pane.size, dark)
        pane = Image.alpha_composite(backing, pane)
        surround_draw.line((7, 0, 8, 0), fill="#e0d3b8")
        surround_draw.line((7, 1, 8, 1), fill="#cfc0a6")
        surround_draw.point([(5, 2), (10, 2), (3, 4), (12, 4)], fill="#918778")
    return surround, pane


def roof_tiles(palette, seed, folded=False, edge=False):
    image = Image.new("RGB", (16, 16), palette["mid"])
    draw = ImageDraw.Draw(image)
    rng = random.Random(seed)
    # Two staggered courses. The lap and joints wrap at the same phase on each tile.
    for y, offset in ((0, -4), (8, 0)):
        draw.line((0, y, 15, y), fill=palette["underlap"])
        draw.line((0, y + 1, 15, y + 1), fill=palette["lip"])
        draw.line((0, y + 7, 15, y + 7), fill=palette["shadow"])
        for x in (offset % 16, (offset + 8) % 16):
            draw.line((x, y + 1, x, y + 7), fill=palette["shadow"])
            if folded:
                draw.line(((x + 1) % 16, y + 1, (x + 1) % 16, y + 6), fill=palette["light"])
            elif not edge:
                draw.point(((x - 1) % 16, y + 6), fill=palette["shadow"])
        for _ in range(8):
            x, dy = rng.randrange(16), rng.randrange(2, 7)
            if (x - offset) % 8 in (0, 1):
                continue
            color = palette[rng.choice(("mottle", "light", "shadow"))]
            draw.point((x, y + dy), fill=color)
            if (x - offset) % 8 < 6:
                draw.point((x + 1, y + dy), fill=color)
    return image


def clock_tile(stone_tile):
    image = stone_tile.copy()
    draw = ImageDraw.Draw(image)
    # Broad brass ring and four large hour marks keep the dial readable at a distance.
    draw.polygon([(5, 1), (10, 1), (14, 5), (14, 10), (10, 14),
                  (5, 14), (1, 10), (1, 5)], fill="#65523b")
    draw.polygon([(5, 2), (10, 2), (13, 5), (13, 10), (10, 13),
                  (5, 13), (2, 10), (2, 5)], fill="#b69d6c")
    draw.polygon([(5, 3), (10, 3), (12, 5), (12, 10), (10, 12),
                  (5, 12), (3, 10), (3, 5)], fill="#ded2ab")
    draw.line((6, 3, 10, 3), fill="#eee1b9")
    draw.point([(7, 4), (8, 4), (11, 7), (11, 8), (7, 11),
                (8, 11), (4, 7), (4, 8)], fill="#786548")
    draw.line([(5, 6), (7, 8), (10, 5)], fill="#353230")
    draw.point((8, 8), fill="#5b4b36")
    return image


def textures():
    rough = granite_courses()
    smooth = stone(421, DRESSED, 22, 9)
    pale = stone(422, LIMESTONE, 16, 7)
    base, shaft, capital = pilaster_tiles(pale)
    jamb, pane = window_tiles(smooth, arch=False)
    arch, fanlight = window_tiles(smooth, arch=True)
    return {
        "granite_rough": rough, "granite_smooth": smooth, "granite_belt": belt_front(smooth),
        "granite_damaged": chipped_granite(rough), "limestone": pale,
        "pilaster_base": base, "pilaster_shaft": shaft, "pilaster_capital": capital,
        "window_jamb": jamb, "iron_window": pane,
        "window_arch_stone": arch, "iron_window_arch": fanlight,
        "clock_dial": clock_tile(pale),
        "verdigris_tiles": roof_tiles(VERDIGRIS, 423, folded=True),
        "verdigris_eave": roof_tiles(VERDIGRIS, 424, edge=True),
        "slate_tiles": roof_tiles(SLATE, 425),
        "slate_eave": roof_tiles(SLATE, 426, edge=True),
    }


def variant(name, **rotation):
    return {"model": "beatjap:block/" + PREFIX + name, **rotation}


def block_texture(name):
    return "beatjap:block/" + PREFIX + name


def surface(texture, uv=FULL_UV, **options):
    return {"texture": "#" + texture, "uv": uv, **options}


def box(start, end, texture, front=None):
    vertices = face_vertices({"from": start, "to": end})
    faces = {}
    for direction, (top_left, top_right, bottom_left) in vertices.items():
        u0, v0 = face_uv(direction, top_left)
        u1 = face_uv(direction, top_right)[0]
        v1 = face_uv(direction, bottom_left)[1]
        tile = front if front and direction == "south" else texture
        faces[direction] = surface(tile, (u0, v0, u1, v1))
    return {"from": start, "to": end, "faces": faces}


def face_uv(direction, point):
    x, y, z = point
    return {
        "south": (x, 16 - y), "north": (16 - x, 16 - y),
        "east": (16 - z, 16 - y), "west": (z, 16 - y),
        "up": (x, z), "down": (x, 16 - z),
    }[direction]


def panel(z, key, south=True, north=True):
    faces = {}
    if south:
        faces["south"] = surface(key)
    if north:
        faces["north"] = surface(key, (16, 0, 0, 16))
    return {"from": [0, 0, z], "to": [16, 16, z], "faces": faces}


def relief(tiles, parts, particle="wall", **options):
    return {
        "parent": "minecraft:block/block",
        "textures": {"particle": "#" + particle,
                     **{key: block_texture(tile) for key, tile in tiles.items()}},
        "elements": parts,
        **options,
    }


def granite_belt_model():
    backing = box([0, 0, 0], [16, 16, 16], "wall", "face")
    bands = []
    for y0, y1, depth in ((6, 7, 1), (8, 12, 2)):
        band = box([0, y0, 16], [16, y1, 16 + depth], "wall", "face")
        band["faces"].pop("north")
        for key, uv in {
            "east": (0, 16 - y1, depth, 16 - y0), "west": (0, 16 - y1, depth, 16 - y0),
            "up": (0, 0, 16, depth), "down": (0, 0, 16, depth),
        }.items():
            band["faces"][key]["uv"] = uv
        bands.append(band)
    return relief({"wall": "granite_smooth", "face": "granite_belt"}, [backing, *bands])


def pilaster_model(spec):
    ledges = {
        "pilaster_base": ((0, 0, 16, 5, 3), (1, 5, 15, 8, 2.5), (2, 8, 14, 11, 2.5),
                          (3, 11, 13, 16, 2)),
        "pilaster_shaft": ((3, 0, 13, 16, 2),),
        "pilaster_capital": ((3, 0, 13, 3, 2), (2, 3, 14, 6, 2.5), (1, 6, 15, 10, 2.5),
                             (0, 10, 16, 14, 3)),
    }
    parts = [box([0, 0, 0], [16, 16, 16], "wall")]
    for x0, y0, x1, y1, depth in ledges[spec.name]:
        part = box([x0, y0, 16], [x1, y1, 16 + depth], "stone", "front")
        del part["faces"]["north"]
        for key, uv in {
            "east": (0, 16 - y1, depth, 16 - y0), "west": (0, 16 - y1, depth, 16 - y0),
            "up": (x0, 0, x1, depth), "down": (x0, 0, x1, depth),
        }.items():
            part["faces"][key]["uv"] = uv
        parts.append(part)
    return relief({"wall": "granite_smooth", "stone": "limestone", "front": spec.tile}, parts)


def window_model(arch):
    # Shallow sills keep the glazing visible at a street-level angle. Cutout
    # ashlar masks make the arch without building it from stepped cuboids.
    tiles = {"wall": "granite_smooth",
             "surround": "window_arch_stone" if arch else "window_jamb",
             "glazing": "iron_window_arch" if arch else "iron_window"}
    left = box([0, 0, 12], [1, 16, 16], "wall")
    right = box([15, 0, 12], [16, 16, 16], "wall")
    for jamb in (left, right):
        for direction in ("south", "north"):
            del jamb["faces"][direction]
    parts = [left, right, panel(16, "surround", north=False),
             panel(12, "surround", south=False), panel(14, "glazing")]
    if arch:
        header = box([1, 14, 12], [15, 16, 16], "wall")
        for direction in ("south", "north"):
            del header["faces"][direction]
        parts.append(header)
    return relief(tiles, parts, ambientocclusion=False)


def clock_model():
    backing = box([0, 0, 0], [16, 16, 16], "wall")
    dial = box([1, 1, 16], [15, 15, 17], "stone", "dial")
    del dial["faces"]["north"]
    for direction, uv in {
        "east": (0, 1, 1, 15), "west": (0, 1, 1, 15),
        "up": (1, 0, 15, 1), "down": (1, 0, 15, 1),
    }.items():
        dial["faces"][direction]["uv"] = uv
    return relief({"wall": "granite_smooth", "stone": "limestone", "dial": "clock_dial"},
                  [backing, dial])


@lru_cache(maxsize=None)
def jar_json(jar, entry):
    return json.loads(jar.read("assets/minecraft/" + entry + ".json"))


def roof_slots(tile):
    return {"top": block_texture(tile), "bottom": block_texture(tile),
            "side": block_texture(tile.removesuffix("_tiles") + "_eave")}


def make_assets(jar):
    models, states = {}, {}
    for spec in SPECS:
        name = spec.name
        states[name] = {"": variant(name)}
        if spec.kind == "facing":
            states[name] = {
                "facing=" + facing: variant(name, **({"y": angle} if angle else {}))
                for facing, angle in FACING.items()
            }
            if name == "granite_belt":
                models[name] = granite_belt_model()
            elif name.startswith("pilaster_"):
                models[name] = pilaster_model(spec)
            elif name.startswith("iron_window"):
                models[name] = window_model(arch=name.endswith("_arch"))
            else:
                models[name] = clock_model()
        elif spec.kind == "cube":
            models[name] = {"parent": "minecraft:block/cube_all",
                            "textures": {"all": block_texture(spec.tile)}}
        elif spec.kind == "roof":
            models[name] = {"parent": "minecraft:block/cube_bottom_top",
                            "textures": roof_slots(spec.tile)}
        else:
            # Take every key, rotation and uvlock directly from the 26.3 copper family.
            template = "cut_copper_" + spec.kind
            variants = jar_json(jar, "blockstates/" + template)["variants"]
            names = {template: name, "cut_copper": spec.tile}
            for suffix in (("_inner", "_outer") if spec.kind == "stairs" else ("_top",)):
                names[template + suffix] = name + suffix
            states[name] = {}
            for key, entry in variants.items():
                original = entry["model"].rsplit("/", 1)[1]
                replacement = names[original]
                states[name][key] = variant(replacement, **{k: v for k, v in entry.items() if k != "model"})
                if original != "cut_copper" and replacement not in models:
                    parent = jar_json(jar, "models/block/" + original)["parent"]
                    models[replacement] = {"parent": parent, "textures": roof_slots(spec.tile)}
    return models, states


def resolve(jar, models, location):
    namespace, _, path = location.partition(":")
    if not path:
        namespace, path = "minecraft", namespace
    model = models[path.removeprefix("block/bund_")] if namespace == "beatjap" else jar_json(
        jar, "models/" + path)
    if "parent" in model and model["parent"] not in ("block/block", "minecraft:block/block"):
        parent = resolve(jar, models, model["parent"])
        return {**parent, **model,
                "textures": {**parent.get("textures", {}), **model.get("textures", {})}}
    return model


@lru_cache(maxsize=None)
def jar_tile(jar, path):
    with Image.open(BytesIO(jar.read("assets/minecraft/textures/" + path + ".png"))) as image:
        return image.convert("RGBA")


NORMALS = {
    "north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0),
    "up": (0, 1, 0), "down": (0, -1, 0),
}
LIGHT = {"up": 1, "south": .91, "west": .77, "east": .73, "north": .82, "down": .59}


class Preview:
    def __init__(self, jar, models, tiles):
        self.jar, self.models = jar, models
        self.tiles = {name: tile.convert("RGBA") for name, tile in tiles.items()}

    @lru_cache(maxsize=None)
    def faces(self, loc, pitch, yaw, uvlock):
        model = resolve(self.jar, self.models, loc)
        slots = model.get("textures", {})
        rotations = [{"origin": (8, 8, 8), "axis": axis, "angle": angle}
                     for axis, angle in (("x", -pitch), ("y", -yaw)) if angle]

        def apply(point):
            for movement in rotations:
                point = rotate(point, movement)
            return tuple(round(value, 5) for value in point)

        for part in model["elements"]:
            vertices = face_vertices(part)
            for side, face in part["faces"].items():
                sprite = face["texture"]
                while sprite.startswith("#"):
                    sprite = slots[sprite[1:]]
                if isinstance(sprite, dict):
                    sprite = sprite["sprite"]
                if sprite.startswith("beatjap:"):
                    tile = self.tiles[sprite.removeprefix("beatjap:block/bund_")]
                else:
                    tile = jar_tile(self.jar, sprite.removeprefix("minecraft:"))
                original = vertices[side]
                u0, v0 = face_uv(side, original[0])
                u1, _ = face_uv(side, original[1])
                _, v1 = face_uv(side, original[2])
                uv = face.get("uv", (u0, v0, u1, v1))
                normal = NORMALS[side]
                normal = apply(tuple(value + 8 for value in normal))
                side_world = next(key for key, n in NORMALS.items()
                                  if tuple(value - 8 for value in normal) == n)
                points = original
                if "rotation" in part:
                    points = tuple(rotate(point, part["rotation"]) for point in points)
                points = tuple(apply(point) for point in points)

                if uvlock and rotations and side_world in ("up", "down"):
                    # Use the rotated footprint's world-aligned U/V for the roof courses.
                    a, b, c = points
                    corners = (a, b, c, tuple(q + r - p for p, q, r in zip(a, b, c)))
                    by_uv = sorted(corners, key=lambda point: face_uv(side_world, point)[::-1])
                    a, b, c = by_uv[:3]
                    points = (a, b, c)
                    u0, v0 = face_uv(side_world, a)
                    u1, _ = face_uv(side_world, b)
                    _, v1 = face_uv(side_world, c)
                    uv = u0, v0, u1, v1
                else:
                    a, b, c = points
                    d = tuple(q + r - p for p, q, r in zip(a, b, c))
                    corners = (a, b, d, c)
                    turn = face.get("rotation", 0) // 90
                    points = (corners[-turn % 4], corners[(1 - turn) % 4], corners[(3 - turn) % 4])
                yield points, tile, uv, LIGHT[side_world]

    @lru_cache(maxsize=None)
    def mesh(self, loc, pitch, yaw, uvlock):
        return tuple(self.faces(loc, pitch, yaw, uvlock))

    def art(self, size, origin, scale, angle, placements, extra=()):
        image = Image.new("RGBA", size)
        depths = [[-math.inf] * size[0] for _ in range(size[1])]
        yaw = math.radians(angle)
        sine, cosine = math.sin(yaw), math.cos(yaw)
        elevation = math.radians(27 if angle == 45 else 22)
        incline, height = math.sin(elevation), math.cos(elevation)

        def project(point):
            x, y, z = point
            distance = x * sine + z * cosine
            return (origin[0] + scale * (x * cosine - z * sine),
                    origin[1] + scale * (incline * distance - height * y),
                    height * distance + incline * y)

        for (x, y, z), state in placements:
            for points, tile, uv, light in self.mesh(
                    state["model"], state.get("x", 0), state.get("y", 0), state.get("uvlock", False)):
                paint_face(image, depths, [project((px + x * 16, py + y * 16, pz + z * 16))
                                           for px, py, pz in points], tile, uv, light)

        for points, tile, uv, light in extra:
            paint_face(image, depths, list(map(project, points)), tile, uv, light)

        return image, project


def icon(preview, spec, state, tiles):
    if spec.name.startswith("iron_window"):
        background = tiles["window_arch_stone" if spec.name.endswith("_arch") else "window_jamb"]
        # The item sprite shows the join between stone, iron and glass at native resolution.
        return Image.alpha_composite(tiles[spec.tile], background)
    picture, _ = preview.art((144, 144), (72, 105), 4.6, 32, [((0, 0, 0), state)])
    picture = picture.crop(picture.getbbox())
    picture.thumbnail((14, 14), Image.Resampling.NEAREST)
    output = Image.new("RGBA", (16, 16))
    output.paste(picture, ((16 - picture.width) // 2, (16 - picture.height) // 2))
    return output


def view_states(spec, states):
    variants = states[spec.name]
    if spec.kind == "facing":
        return [("", variants["facing=south"])]
    if spec.kind == "stairs":
        return [(face.upper(), variants[f"facing={face},half=bottom,shape=straight"])
                for face in ("south", "east", "north", "west")]
    if spec.kind == "slab":
        return [(face.upper(), {**variants["type=bottom"], "y": (angle * 90) % 360})
                for angle, face in enumerate(("south", "east", "north", "west"))]
    return [("", variants[""])]


def tile_sheet(preview, states, icons):
    sheet = Image.new("RGB", (1256, 1089), "#1f292b")
    draw = ImageDraw.Draw(sheet)
    text = "#e9e1cf"
    muted = "#adb9b2"
    font_large = ImageFont.load_default(size=30)
    font_label = ImageFont.load_default(size=17)
    font_small = ImageFont.load_default(size=12)
    draw.text((24, 14), "C2  /  BUND FACADE", fill=text, font=font_large)
    draw.text((25, 53), "3 x 3 texture repeat     /     45-degree model     /     16 px inventory sprite",
              fill=muted, font=font_small)
    for index, spec in enumerate(SPECS):
        x, y = 20 + index % 4 * 308, 82 + index // 4 * 248
        draw.rectangle((x, y, x + 291, y + 231), fill="#2e3b3b", outline="#465451")
        draw.text((x + 12, y + 9), spec.en, fill=text, font=font_label)
        tile = preview.tiles[spec.tile]
        if spec.name.startswith("iron_window"):
            tile = icons[spec.name]
        repeated = Image.new("RGBA", (48, 48))
        for row in range(3):
            for column in range(3):
                repeated.paste(tile, (column * 16, row * 16))
        draw.rectangle((x + 11, y + 39, x + 156, y + 184), fill="#51615f")
        repeat = repeated.resize((144, 144), Image.Resampling.NEAREST)
        sheet.paste(repeat, (x + 12, y + 40), repeat)
        if spec.kind == "roof":
            side = preview.tiles[spec.tile.removesuffix("_tiles") + "_eave"]
            sheet.paste(side.resize((26, 26), Image.Resampling.NEAREST), (x + 58, y + 194))
            draw.text((x + 92, y + 200), "Eave", fill=muted, font=font_small)
        draw.rectangle((x + 11, y + 192, x + 44, y + 225), fill="#233032", outline="#495a57")
        item = icons[spec.name].resize((32, 32), Image.Resampling.NEAREST)
        sheet.paste(item, (x + 12, y + 193), item)
        views = view_states(spec, states)
        for view, (direction, state) in enumerate(views):
            if direction:
                ox, oy = x + 161 + view % 2 * 61, y + 40 + view // 2 * 85
                image, _ = preview.art((60, 59), (30, 41), 2.12, 45, [((0, 0, 0), state)])
                draw.text((ox + 30, oy + 59), direction, fill=muted, font=font_small, anchor="mt")
            else:
                ox, oy = x + 164, y + 56
                image, _ = preview.art((114, 130), (59, 96), 4.45, 45, [((0, 0, 0), state)])
            sheet.paste(image, (ox, oy), image)
    sheet.save(PREVIEW / "gap_c2.png")


def steve_mesh(jar, x, y, z):
    skin = jar_tile(jar, "entity/player/wide/steve")
    # Model-space bounds and UV net origins for the vanilla wide player. Lift the
    # arms off the torso by a texel so the silhouette reads against the stone.
    for start, end, uv in (
        ((4, 24, 4), (12, 32, 12), (0, 0)),
        ((4, 12, 6), (12, 24, 10), (16, 16)),
        ((-1, 12, 6), (3, 24, 10), (40, 16)),
        ((13, 12, 6), (17, 24, 10), (32, 48)),
        ((4, 0, 6), (8, 12, 10), (0, 16)),
        ((8, 0, 6), (12, 12, 10), (16, 48)),
    ):
        width, height, depth = (hi - lo for lo, hi in zip(start, end))
        u, v = uv
        sides = {
            "east": (u, v + depth, depth, height),
            "south": (u + depth, v + depth, width, height),
            "west": (u + depth + width, v + depth, depth, height),
            "north": (u + 2 * depth + width, v + depth, width, height),
            "up": (u + depth, v, width, depth),
            "down": (u + depth + width, v, width, depth),
        }
        for side, points in face_vertices({"from": start, "to": end}).items():
            u0, v0, tw, th = sides[side]
            patch = skin.crop((u0, v0, u0 + tw, v0 + th))
            tile = Image.new("RGBA", (16, 16))
            tile.paste(patch, (0, 0))
            absolute = tuple((px + x * 16, py + y * 16, pz + z * 16) for px, py, pz in points)
            yield absolute, tile, (0, 0, tw, th), LIGHT[side]


def scene(preview, states):
    placements = {}

    def bund(x, y, z, name, key=""):
        placements[(x, y, z)] = states[name][key]

    def vanilla(x, y, z, name, /, **options):
        placements[(x, y, z)] = {"model": "minecraft:block/" + name, **options}

    def facing(x, y, z, name, face="south"):
        bund(x, y, z, name, "facing=" + face)

    def stair(x, y, z, material, face, shape="straight"):
        bund(x, y, z, material + "_stairs", f"facing={face},half=bottom,shape={shape}")

    # Raised stone plinth, public steps and smooth-stone paving.
    for x in range(-1, 14):
        for z in range(-5, 5):
            vanilla(x, -2, z, "stone_bricks")
            vanilla(x, -1, z, "smooth_stone")
    for x in range(5, 8):
        for z in (1, 2):
            if z == 1:
                vanilla(x, 0, z, "stone_brick_stairs", y=270, uvlock=True)
            else:
                vanilla(x, 0, z, "smooth_stone_slab")
    for x in (-1, 13):
        for z in (0, 1, 2):
            vanilla(x, 0, z, "bricks" if z == 2 else "stone_bricks")

    # Four piers frame the side windows and the central entrance.
    for x in range(13):
        for z in (0, -4):
            for y in range(6):
                bund(x, y, z, "granite_smooth")
            bund(x, 0, z, "granite_rough")
    for z in (-3, -2, -1):
        for x in (0, 12):
            for y in range(6):
                bund(x, y, z, "granite_rough" if y == 0 else "granite_smooth")
    bund(11, 0, 0, "granite_damaged")
    for x in range(13):
        for y in (1, 5):
            facing(x, y, 0, "granite_belt")
    for z in (-3, -2, -1):
        for y in (1, 5):
            facing(12, y, z, "granite_belt", "east")

    for x in (0, 4, 8, 12):
        for y, part in ((2, "base"), (3, "shaft"), (4, "capital")):
            facing(x, y, 0, "pilaster_" + part)
    for x in (2, 10):
        facing(x, 2, 0, "iron_window")
        facing(x, 3, 0, "iron_window")
        facing(x, 4, 0, "iron_window_arch")
    for y in (2, 3, 4):
        facing(12, y, -2, "iron_window_arch" if y == 4 else "iron_window", "east")
    vanilla(6, 1, 0, "spruce_door_bottom_left", y=270)
    vanilla(6, 2, 0, "spruce_door_top_left", y=270)
    facing(6, 3, 0, "iron_window_arch")
    vanilla(6, 4, 0, "chiseled_stone_bricks")

    for x in range(13):
        for y, front, back in ((6, 0, -4), (7, -1, -3)):
            stair(x, y, front, "slate_tiles", "north")
            stair(x, y, back, "slate_tiles", "south")
        for z in (-3, -2, -1):
            bund(x, 6, z, "slate_tiles")
        bund(x, 7, -2, "slate_tiles")
        bund(x, 8, -2, "slate_tiles_slab", "type=bottom")

    # Small copper-roofed center bay with a front-facing clock.
    for x in (5, 6, 7):
        for z in (-1, 0):
            for y in (6, 7):
                bund(x, y, z, "granite_smooth")
            facing(x, 8, z, "granite_belt")
    facing(6, 7, 0, "clock_dial")
    for x, z, face, shape in (
        (5, 0, "north", "outer_right"), (6, 0, "north", "straight"),
        (7, 0, "north", "outer_left"), (5, -2, "south", "outer_left"),
        (6, -2, "south", "straight"), (7, -2, "south", "outer_right"),
        (5, -1, "east", "straight"), (7, -1, "west", "straight"),
    ):
        stair(x, 9, z, "verdigris_tiles", face, shape)
    bund(6, 9, -1, "verdigris_tiles")
    bund(6, 10, -1, "verdigris_tiles_slab", "type=bottom")

    # In-world vanilla material swatches on the same pavement as the facade.
    for index, name in enumerate(("stone_bricks", "polished_granite", "deepslate_tiles",
                                  "oxidized_cut_copper")):
        vanilla(8 + index * 1.5, 0, 3.4, name)

    size = (1360, 1000)
    image, project = preview.art(size, (307, 592), 3.72, 28, tuple(placements.items()),
                                 steve_mesh(preview.jar, 4.1, 0, 3.15))
    panel_image = Image.new("RGB", size, "#202b2e")
    draw = ImageDraw.Draw(panel_image)
    draw.rectangle((20, 20, 1339, 979), outline="#4b5b5a")
    draw.text((47, 42), "C2  /  BUND FACADE", fill="#e9e1cf", font=ImageFont.load_default(size=32))
    draw.text((48, 88), "Stone plinth, pilasters and iron fanlights",
              fill="#aebbb6", font=ImageFont.load_default(size=16))
    panel_image.paste(image, (0, 0), image)
    for x, z, label in ((4.5, 3.85, "Steve"), (8.5, 4.2, "Stone bricks"),
                        (10, 4.2, "Polished granite"), (11.5, 4.2, "Deepslate tiles"),
                        (13, 4.2, "Oxidized copper")):
        px, py, _ = project((x * 16, -1, z * 16))
        draw.text((px, py + 11), label, fill="#e2daca", anchor="mt", stroke_width=2,
                  stroke_fill="#252f30", font=ImageFont.load_default(size=13))
    draw.text((48, 949), "Reference blocks and Steve from the Minecraft 26.3 client",
              fill="#aebbb6", font=ImageFont.load_default(size=14))
    panel_image.save(PREVIEW / "gap_c2_scene.png")


def write_assets(models, states, tiles, icons):
    for folder in ("block", "item"):
        path = ASSETS / "textures" / folder
        path.mkdir(parents=True, exist_ok=True)
        images = tiles if folder == "block" else icons
        for name, tile in images.items():
            tile.save(path / (PREFIX + name + ".png"))

    for name, model in models.items():
        put_json(ASSETS / f"models/block/{PREFIX}{name}.json", model)
    for spec in SPECS:
        put_json(ASSETS / f"blockstates/{spec.id}.json", {"variants": states[spec.name]})
        put_json(ASSETS / f"models/item/{spec.id}.json", {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": "beatjap:item/" + spec.id},
        })
        put_json(ASSETS / f"items/{spec.id}.json", {
            "model": {"type": "minecraft:model", "model": "beatjap:item/" + spec.id},
        })
    put_json(MOD.parent / "_lang_fragment.json", {
        "zh_cn": {"block.beatjap." + spec.id: spec.zh for spec in SPECS},
        "en_us": {"block.beatjap." + spec.id: spec.en for spec in SPECS},
    })


def main(client):
    with ZipFile(client) as jar:
        models, states = make_assets(jar)
        tiles = textures()
        preview = Preview(jar, models, tiles)
        icons = {spec.name: icon(preview, spec, view_states(spec, states)[0][1], preview.tiles)
                 for spec in SPECS}
        write_assets(models, states, tiles, icons)
        PREVIEW.mkdir(parents=True, exist_ok=True)
        tile_sheet(preview, states, icons)
        scene(preview, states)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT, help="Minecraft 26.3 client jar")
    main(parser.parse_args().client_jar)
