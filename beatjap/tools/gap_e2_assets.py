"""Generate E2 roof and shopfront assets and preview them with Minecraft 26.3."""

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

from PIL import Image, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parent
ASSETS = MOD / "src/main/resources/assets/beatjap"
CLIENT = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
PREVIEW = ROOT / "_preview"
PREFIX = "e2_"
FACING = {"south": 0, "west": 90, "north": 180, "east": 270}
SIDES = ("north", "south", "east", "west")
LIGHT = {"up": 1, "south": .91, "east": .77, "west": .77, "north": .84, "down": .65}
FULL_UV = (0, 0, 16, 16)
NEAREST = Image.Resampling.NEAREST

common = run_path(str(MOD / "tools/fortification_assets.py"))
put_json = common["put_json"]
face_vertices = common["face_vertices"]
rotate = common["rotate"]
paint_face = common["paint_face"]


@dataclass(frozen=True)
class BlockSpec:
    name: str
    zh: str
    en: str
    tile: str
    kind: str = "facing"

    @property
    def id(self):
        return PREFIX + self.name


SPECS = (
    BlockSpec("ibushi_tiles", "熏瓦", "Ibushi Roof Tiles", "tile_top", "cube"),
    BlockSpec("ibushi_stairs", "熏瓦楼梯", "Ibushi Tile Stairs", "tile_top", "stairs"),
    BlockSpec("ibushi_slab", "熏瓦台阶", "Ibushi Tile Slab", "tile_top", "slab"),
    BlockSpec("ibushi_eave", "熏瓦檐口", "Ibushi Eave", "eave"),
    BlockSpec("ibushi_ridge", "熏瓦正脊", "Ibushi Ridge", "ridge"),
    BlockSpec("onigawara", "鬼瓦端头", "Onigawara Ridge End", "onigawara"),
    BlockSpec("machiya_lattice", "町屋格子窗", "Machiya Lattice Window", "lattice"),
    BlockSpec("noren_indigo", "藏青暖帘", "Indigo Noren", "noren_indigo", "noren"),
    BlockSpec("noren_red", "暗红暖帘", "Dark Red Noren", "noren_red", "noren"),
    BlockSpec("noren_white", "白暖帘", "White Noren", "noren_white", "noren"),
    BlockSpec("noren_tea", "茶色暖帘", "Tea Brown Noren", "noren_tea", "noren"),
    BlockSpec("paper_lantern", "红白纸灯笼", "Red and White Paper Lantern", "paper_lantern", "lantern"),
)

CLAY = ("#414348", "#565960", "#666970", "#7b7e84", "#92959a")
WOOD = ("#3e2a21", "#523a2a", "#654932", "#7b5a3d", "#916d4b")
NOREN = {
    "indigo": (("#263344", "#34465b", "#465970", "#d8d3bc"),
               (".###.", "#...#", "#.#.#", "#...#", ".###.")),
    "red": (("#572f32", "#713b3e", "#874b4b", "#e2c8ad"),
            ("..#..", ".#.#.", "#.#.#", ".#.#.", "..#..")),
    "white": (("#a49982", "#cfbfa3", "#ded1b7", "#53564d"),
              (".#.#.", "#####", ".#.#.", "#####", ".#.#.")),
    "tea": (("#53412d", "#715940", "#8a6e4d", "#e2cfa8"),
            (".#.#.", "#.#.#", ".#.#.", "#.#.#", ".#.#.")),
}


def roof_textures():
    seam, shade, body, light, glint = CLAY
    top = Image.new("RGB", (16, 16), body)
    draw = ImageDraw.Draw(top)
    rng = random.Random(20261202)
    for x in range(0, 16, 4):
        for y in range(-4, 16, 8):
            draw.line((x, y, x, y + 7), fill=shade)
            draw.line((x + 1, y, x + 1, y + 7), fill=light)
            draw.line((x, y + 3, x + 3, y + 3), fill=shade)
            draw.point((x + 1, y + 4), fill=glint)
            draw.point((x + 2, y + 4), fill=light)
            # Keep each fleck inside its tile so the motifs join at block edges.
            offset = rng.choice((0, 1, 5, 6))
            draw.point((x + 2, (y + offset) % 16), fill=light)
    # Wrap the course that crosses the vertical texture boundary.
    for x in range(0, 16, 4):
        draw.line((x, 12, x, 15), fill=shade)
        draw.line((x + 1, 12, x + 1, 15), fill=light)
    side = Image.new("RGB", (16, 16), body)
    draw = ImageDraw.Draw(side)
    for y in (0, 8):
        draw.rectangle((0, y, 15, y + 1), fill=light)
        draw.rectangle((0, y + 6, 15, y + 7), fill=shade)
        draw.line((0, y + 7, 15, y + 7), fill=seam)
        for x in range(0, 16, 4):
            draw.line((x, y + 2, x, y + 6), fill=shade)
            draw.point((x + 1, y), fill=glint)
            draw.point((x + 1, y + 2), fill=light)
    bottom = Image.new("RGB", (16, 16), shade)
    draw = ImageDraw.Draw(bottom)
    for y in (3, 11):
        draw.line((0, y, 15, y), fill=seam)
        draw.line((0, y + 1, 15, y + 1), fill=body)
    for x, y in ((2, 0), (10, 5), (5, 9), (12, 13)):
        draw.line((x, y, x + 2, y), fill=body)
    return {"tile_top": top, "tile_cross": top.transpose(Image.Transpose.ROTATE_90),
            "tile_side": side, "tile_bottom": bottom}


def eave_texture():
    seam, shade, body, light, glint = CLAY
    tile = Image.new("RGB", (16, 16), shade)
    draw = ImageDraw.Draw(tile)
    for y in (0, 8):
        draw.rectangle((0, y, 15, y + 1), fill=body)
        draw.line((0, y + 5, 15, y + 5), fill=seam)
        draw.line((0, y + 6, 15, y + 6), fill=body)
        for x in range(0, 16, 4):
            draw.rectangle((x, y + 2, x + 2, y + 4), fill=body)
            draw.line((x, y + 3, x, y + 4), fill=seam)
            draw.line((x + 1, y + 2, x + 2, y + 2), fill=light)
            draw.point((x + 2, y + 3), fill=glint)
    return tile


def ridge_texture():
    seam, shade, body, light, glint = CLAY
    tile = Image.new("RGB", (16, 16), body)
    draw = ImageDraw.Draw(tile)
    for y in (0, 8):
        draw.line((0, y + 1, 15, y + 1), fill=light)
        draw.line((0, y + 3, 15, y + 3), fill=seam)
        draw.line((0, y + 4, 15, y + 4), fill=light)
        draw.line((0, y + 6, 15, y + 6), fill=shade)
        for x in (3, 11):
            draw.line((x, y + 4, x, y + 5), fill=shade)
            draw.point(((x + 5) % 16, y + 1), fill=glint)
    return tile


def onigawara_texture():
    seam, shade, body, light, glint = CLAY
    tile = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(tile)
    # One crest silhouette, with the brows and mouth moulded into the face.
    outline = ((3, 13), (3, 8), (2, 6), (4, 7), (5, 5), (7, 4),
               (8, 2), (9, 4), (11, 5), (12, 7), (14, 6), (13, 8), (13, 13))
    draw.polygon(outline, fill=shade)
    draw.line(outline[1:-1], fill=light)
    draw.polygon(((5, 8), (6, 6), (8, 5), (10, 6), (11, 8),
                  (11, 11), (9, 13), (7, 13), (5, 11)), fill=body)
    draw.line(((5, 7), (7, 8), (8, 9), (9, 8), (11, 7)), fill=glint)
    draw.line((5, 9, 7, 9), fill=seam)
    draw.line((9, 9, 11, 9), fill=seam)
    draw.line((8, 9, 8, 10), fill=light)
    draw.line((6, 12, 10, 12), fill=seam)
    draw.point(((7, 11), (9, 11)), fill=light)
    draw.rectangle((3, 14, 13, 15), fill=seam)
    draw.line((3, 14, 13, 14), fill=body)
    return tile


def wood_texture(lattice=False):
    dark, shade, body, light, edge = WOOD
    tile = Image.new("RGB", (16, 16), body)
    draw = ImageDraw.Draw(tile)
    if lattice:
        draw.rectangle((0, 0, 15, 1), fill=light)
        draw.rectangle((0, 14, 15, 15), fill=shade)
        for x in (0, 14):
            draw.rectangle((x, 2, x + 1, 13), fill=shade)
            draw.line((x + 1, 2, x + 1, 13), fill=light)
        for x in (3, 6, 9, 12):
            draw.line((x, 2, x, 13), fill=light)
            draw.line((x, 9, x, 10), fill=edge)
        draw.line((0, 1, 15, 1), fill=shade)
        draw.line((0, 14, 15, 14), fill=light)
        draw.point(((5, 0), (6, 0), (11, 14), (12, 14)), fill=edge)
    else:
        for y in (0, 4, 8, 12):
            draw.line((0, y, 15, y), fill=shade)
            draw.line((0, y + 1, 15, y + 1), fill=light)
        for x, y in ((2, 2), (10, 3), (6, 6), (12, 10), (0, 14), (8, 14)):
            draw.line((x, y, x + 2, y), fill=shade)
        draw.line((0, 15, 15, 15), fill=dark)
    return tile


def cloth_texture(color):
    dark, body, light, print_color = NOREN[color][0]
    tile = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(tile)
    for left, right in ((0, 6), (8, 15)):
        draw.rectangle((left, 2, right, 10), fill=body)
        draw.line((left, 2, right, 2), fill=light)
        draw.line((left + 1, 3, left + 1, 8), fill=light)
        draw.line((right - 1, 4, right - 1, 9), fill=dark)
        draw.line((left, 10, right, 10), fill=dark)
        for y, row in enumerate(NOREN[color][1], start=4):
            for x, pixel in enumerate(row, start=left + 1):
                if pixel == "#":
                    draw.point((x, y), fill=print_color)
    return tile


def lantern_texture():
    tile = Image.new("RGB", (16, 16), "#543631")
    draw = ImageDraw.Draw(tile)
    paper = "#ead9b3"
    draw.rectangle((0, 0, 7, 9), fill=paper)
    draw.rectangle((0, 0, 7, 1), fill="#a34539")
    draw.rectangle((0, 8, 7, 9), fill="#a34539")
    draw.rectangle((1, 1, 6, 1), fill="#bc5544")
    draw.line((1, 8, 6, 8), fill="#bc5544")
    for y in (3, 6):
        draw.line((0, y, 7, y), fill="#c7a986")
    draw.line((0, 2, 0, 7), fill="#cfb58b")
    draw.line((7, 2, 7, 7), fill="#cfb58b")
    draw.line((2, 2, 5, 2), fill="#f1e2c6")
    draw.line((2, 5, 5, 5), fill="#f1e2c6")
    draw.rectangle((8, 0, 15, 5), fill="#6f4937")
    draw.rectangle((9, 1, 14, 4), fill="#8b5d41")
    draw.rectangle((8, 6, 15, 7), fill="#382b29")
    draw.line((9, 6, 14, 6), fill="#986349")
    draw.rectangle((8, 10, 11, 14), fill="#403233")
    draw.line((9, 10, 9, 14), fill="#6a5650")
    return tile


def textures():
    return {
        **roof_textures(),
        "eave": eave_texture(),
        "ridge": ridge_texture(),
        "onigawara": onigawara_texture(),
        "lattice": wood_texture(lattice=True),
        "timber": wood_texture(),
        **{"noren_" + color: cloth_texture(color) for color in NOREN},
        "paper_lantern": lantern_texture(),
    }


def sprite(name):
    return "beatjap:block/" + PREFIX + name


def surface(key, uv):
    return {"texture": "#" + key, "uv": uv}


def face_uv(side, point):
    x, y, z = point
    return {
        "south": (x, 16 - y), "north": (16 - x, 16 - y),
        "east": (16 - z, 16 - y), "west": (z, 16 - y),
        "up": (x, z), "down": (x, 16 - z),
    }[side]


def default_uv(side, points):
    u0, v0 = face_uv(side, points[0])
    u1, _ = face_uv(side, points[1])
    _, v1 = face_uv(side, points[2])
    return u0, v0, u1, v1


def box(start, end, key, overrides=None):
    part = {"from": start, "to": end}
    part["faces"] = {side: surface(key, default_uv(side, points))
                     for side, points in face_vertices(part).items()}
    part["faces"].update(overrides or {})
    return part


def relief(slots, *elements):
    return {"parent": "minecraft:block/block",
            "textures": {"particle": "#" + next(iter(slots)),
                         **{key: sprite(tile) for key, tile in slots.items()}},
            "elements": elements}


def eave_model():
    return relief(
        {"eave": "eave", "top": "tile_top", "base": "tile_bottom"},
        box((0, 4, 0), (16, 8, 16), "base",
            {"up": surface("top", FULL_UV), "south": surface("eave", (0, 8, 16, 12))}),
        box((0, 2, 12), (16, 4, 16), "base",
            {"south": surface("eave", (0, 12, 16, 14))}),
    )


def ridge_parts(along_z=False):
    slots = {"ridge": "ridge", "base": "tile_bottom"}
    parts = []
    for low, high, inset, key in ((0, 2, 3, "base"), (2, 6, 4, "ridge"), (6, 8, 5, "ridge")):
        start, end = (0, low, inset), (16, high, 16 - inset)
        if along_z:
            start, end = start[::-1], end[::-1]
        top = surface(key, (0, 0, 16, 16 - 2 * inset))
        if along_z:
            top["rotation"] = 90
        parts.append(box(start, end, key, {"up": top}))
    return slots, parts


def ridge_model():
    slots, parts = ridge_parts()
    return relief(slots, *parts)


def onigawara_model():
    slots, parts = ridge_parts(along_z=True)
    crest = {"from": (0, 0, 15.97), "to": (16, 16, 15.97), "faces": {
        "south": surface("crest", FULL_UV),
        "north": surface("crest", (16, 0, 0, 16))}}
    return relief(
        {**slots, "crest": "onigawara"},
        *parts,
        box((4, 4, 13), (12, 10, 15.96), "ridge"),
        crest,
    )


def lattice_model():
    parts = [box((x, 2, 12), (x + 2, 14, 16), "lattice") for x in (0, 14)]
    parts.extend(box((0, y, 12), (16, y + 2, 16), "lattice") for y in (0, 14))
    slat_side = {side: surface("timber", (2, 2, 4, 14)) for side in ("east", "west")}
    parts.extend(box((x, 2, 13), (x + 1, 14, 15), "lattice", slat_side)
                 for x in (3, 6, 9, 12))
    return relief({"lattice": "lattice", "timber": "timber"}, *parts)


def noren_model(tile):
    parts = [box((0, 14, 13), (16, 16, 16), "timber",
                 {"south": surface("timber", (0, 8, 16, 10)),
                  "north": surface("timber", (0, 8, 16, 10))})]
    for left, right, depth in ((0, 7, 15), (8, 16, 14.75)):
        parts.append(box((left, 5, depth - .75), (right, 14, depth), "cloth", {
            "north": surface("cloth", (right, 2, left, 11)),
            "east": surface("cloth", (right - 1, 2, right, 11)),
            "west": surface("cloth", (left, 2, left + 1, 11)),
            "up": surface("cloth", (left, 2, right, 3)),
            "down": surface("cloth", (left, 10, right, 11)),
        }))
    return relief({"cloth": tile, "timber": "timber"}, *parts)


def lantern_model(hanging):
    offset = 0 if hanging else -1
    sides = {side: surface("paper", (0, 0, 8, 10)) for side in SIDES}
    ends = {side: surface("paper", (8, 0, 16, 6)) for side in ("up", "down")}
    collars = {side: surface("paper", (8, 6, 16, 7)) for side in SIDES}
    return relief(
        {"paper": "paper_lantern"},
        box((4, 2 + offset, 4), (12, 12 + offset, 12), "paper", {**sides, **ends}),
        box((5, 1 + offset, 5), (11, 2 + offset, 11), "paper", {**collars, **ends}),
        box((5, 12 + offset, 5), (11, 13 + offset, 11), "paper", {**collars, **ends}),
        box((7.5, 13 + offset, 7.5), (8.5, 16 + offset, 8.5), "paper",
            {side: surface("paper", (9, 10, 10, 13)) for side in LIGHT}),
    )


@lru_cache(maxsize=None)
def jar_json(jar, name):
    return json.loads(jar.read("assets/minecraft/" + name + ".json"))


def variant(name, **options):
    return {"model": sprite(name), **{key: value for key, value in options.items() if value}}


def roof_slots(top):
    return {slot: sprite(tile) for slot, tile in
            (("top", top), ("side", "tile_side"), ("bottom", "tile_bottom"))}


def roof_family(jar):
    models = {"ibushi_tiles": {"parent": "minecraft:block/cube_bottom_top",
                              "textures": roof_slots("tile_top")}}
    states = {"ibushi_tiles": {"": variant("ibushi_tiles")}}
    for kind in ("stairs", "slab"):
        name = "ibushi_" + kind
        vanilla = "stone_brick_" + kind
        states[name] = {}
        for key, entry in jar_json(jar, "blockstates/" + vanilla)["variants"].items():
            original = entry["model"].rsplit("/", 1)[1]
            if original == "stone_bricks":
                target = "ibushi_tiles"
            else:
                target = original.replace(vanilla, name)
                top = "tile_top"
                if kind == "stairs" and not (entry.get("uvlock") and entry.get("y", 0) % 180):
                    # The vanilla stair template rises along X. UV-locked
                    # quarter turns need the Z-running sprite to follow the slope.
                    target += "_cross"
                    top = "tile_cross"
                parent = jar_json(jar, "models/block/" + original)["parent"]
                models[target] = {"parent": parent, "textures": roof_slots(top)}
            states[name][key] = {**entry, "model": sprite(target)}
    return models, states


def make_assets(jar):
    models, states = roof_family(jar)
    decorations = {
        "ibushi_eave": eave_model(),
        "ibushi_ridge": ridge_model(),
        "onigawara": onigawara_model(),
        "machiya_lattice": lattice_model(),
        **{spec.name: noren_model(spec.tile) for spec in SPECS if spec.kind == "noren"},
        "paper_lantern": lantern_model(False),
        "paper_lantern_hanging": lantern_model(True),
    }
    models.update(decorations)
    for spec in SPECS:
        if spec.kind in ("facing", "noren"):
            states[spec.name] = {"facing=" + side: variant(spec.name, y=yaw)
                                 for side, yaw in FACING.items()}
    states["paper_lantern"] = {
        key: {**entry, "model": entry["model"].replace("minecraft:block/lantern", sprite("paper_lantern"))}
        for key, entry in jar_json(jar, "blockstates/lantern")["variants"].items()
    }
    return models, states


@lru_cache(maxsize=None)
def jar_tile(jar, name):
    with Image.open(BytesIO(jar.read("assets/minecraft/textures/" + name + ".png"))) as image:
        return image.convert("RGBA")


class Preview:
    def __init__(self, jar, models, tiles):
        self.jar = jar
        self.models = models
        self.tiles = {name: tile.convert("RGBA") for name, tile in tiles.items()}

    @lru_cache(maxsize=None)
    def resolve(self, location):
        namespace, _, path = location.partition(":")
        if not path:
            namespace, path = "minecraft", namespace
        if namespace == "beatjap":
            model = self.models[path.removeprefix("block/" + PREFIX)]
        else:
            model = jar_json(self.jar, "models/" + path)
        parent = model.get("parent", "block/block")
        if parent in ("block/block", "minecraft:block/block"):
            return model
        inherited = self.resolve(parent)
        return {**inherited, **model, "textures": {
            **inherited.get("textures", {}), **model.get("textures", {})}}

    @lru_cache(maxsize=None)
    def mesh(self, location, pitch=0, yaw=0, uvlock=False):
        model = self.resolve(location)
        slots = model["textures"]
        turns = [{"axis": axis, "angle": -angle, "origin": (8, 8, 8)}
                 for axis, angle in (("x", pitch), ("y", yaw)) if angle]

        def orient(point):
            for turn in turns:
                point = rotate(point, turn)
            return tuple(round(value, 5) for value in point)

        mesh = []
        for part in model["elements"]:
            vertices = face_vertices(part)
            for side, face in part["faces"].items():
                location = face["texture"]
                while isinstance(location, str) and location.startswith("#"):
                    location = slots[location[1:]]
                if isinstance(location, dict):
                    location = location["sprite"]
                if location.startswith("beatjap:"):
                    tile = self.tiles[location.removeprefix("beatjap:block/" + PREFIX)]
                else:
                    tile = jar_tile(self.jar, location.removeprefix("minecraft:"))
                points = vertices[side]
                uv = face.get("uv", default_uv(side, points))
                a, b, c = points
                fourth = tuple(q + r - p for p, q, r in zip(a, b, c))
                corners = (a, b, fourth, c)
                turn = face.get("rotation", 0) // 90
                if "rotation" in part:
                    corners = tuple(rotate(point, part["rotation"]) for point in corners)
                corners = tuple(orient(point) for point in corners)
                axis = {"east": 0, "west": 0, "up": 1, "down": 1, "south": 2, "north": 2}[side]
                normal = [8, 8, 8]
                normal[axis] += 1 if side in ("east", "up", "south") else -1
                transformed = orient(normal)
                positive = ("east", "up", "south")
                negative = ("west", "down", "north")
                side_world = next((positive[i] if coordinate > 8 else negative[i])
                                  for i, coordinate in enumerate(transformed) if coordinate != 8)
                points = corners[-turn % 4], corners[(1 - turn) % 4], corners[(3 - turn) % 4]
                if uvlock and turns:
                    # Stair templates use block-space UVs on their partial faces.
                    points = tuple(sorted(corners, key=lambda p: face_uv(side_world, p)[::-1])[:3])
                    uv = default_uv(side_world, points)
                lighting = part.get("shade_direction_override", side_world)
                mesh.append((points, tile, uv, LIGHT[lighting]))
        return tuple(mesh)

    def render(self, size, origin, scale, placements, *, yaw=45, elevation=28, extra=()):
        picture = Image.new("RGBA", size)
        depths = [[-math.inf] * size[0] for _ in range(size[1])]
        spin = math.radians(yaw)
        tilt = math.radians(elevation)
        sin_yaw, cos_yaw = math.sin(spin), math.cos(spin)
        sin_tilt, cos_tilt = math.sin(tilt), math.cos(tilt)

        def project(point, offset):
            x, y, z = (coordinate + block * 16 for coordinate, block in zip(point, offset))
            depth = x * sin_yaw + z * cos_yaw
            return (origin[0] + scale * (x * cos_yaw - z * sin_yaw),
                    origin[1] + scale * (depth * sin_tilt - y * cos_tilt),
                    depth * cos_tilt + y * sin_tilt)

        for offset, state in placements:
            for points, tile, uv, light in self.mesh(
                    state["model"], state.get("x", 0), state.get("y", 0), state.get("uvlock", False)):
                paint_face(picture, depths, [project(point, offset) for point in points], tile, uv, light)
        for points, tile, uv, light in extra:
            paint_face(picture, depths, [project(point, (0, 0, 0)) for point in points], tile, uv, light)
        return picture

    def sample(self, state, *, yaw=45, elevation=28):
        picture = self.render((138, 132), (69, 91), 5, [((0, 0, 0), state)],
                              yaw=yaw, elevation=elevation)
        return picture.crop(picture.getbbox())

    def front_tile(self, state):
        return self.render((16, 16), (0, 16), 1, [((0, 0, 0), state)], yaw=0, elevation=0)


def views(spec, states):
    variants = states[spec.name]
    if spec.kind == "stairs":
        return [(side, variants[f"facing={side},half=bottom,shape=straight"])
                for side in FACING]
    if spec.kind == "slab":
        # Slabs have type, not facing. Turn the sample in the sheet only.
        return [(side, {**variants["type=bottom"], "y": angle})
                for side, angle in FACING.items()]
    if spec.kind == "lantern":
        return [("", variants["hanging=true"])]
    return [("", variants.get("facing=south", variants.get("")))]


def item_icon(preview, spec, state):
    # Preserve the thin silhouette and crest pixels on the flatter shopfront items.
    if spec.kind == "noren":
        icon = Image.new("RGBA", (16, 16))
        fabric = preview.tiles[spec.tile].crop((0, 2, 16, 11))
        icon.paste(preview.tiles["timber"].crop((0, 8, 16, 10)), (0, 2))
        icon.paste(fabric, (0, 4))
        return icon
    if spec.name == "machiya_lattice":
        return preview.front_tile(state)
    if spec.name == "onigawara":
        picture = preview.sample(state, yaw=0, elevation=0)
        picture.thumbnail((14, 14), NEAREST)
    elif spec.kind == "lantern":
        picture = preview.sample(state, yaw=22, elevation=15)
        picture.thumbnail((14, 14), NEAREST)
    else:
        picture = preview.sample(state)
        picture.thumbnail((14, 14), Image.Resampling.BOX)
        # Resolve subpixel roof ridges to a fixed sprite palette at inventory size.
        swatches = ((51, 54, 59), (65, 67, 72), (80, 82, 89), (95, 98, 105),
                    (112, 115, 122), (129, 132, 138), (148, 151, 155))
        pixels = picture.load()
        for y in range(picture.height):
            for x in range(picture.width):
                r, g, b, opacity = pixels[x, y]
                color = min(swatches, key=lambda c: (r - c[0]) ** 2 + (g - c[1]) ** 2 + (b - c[2]) ** 2)
                pixels[x, y] = (*color, 255) if opacity >= 128 else (0, 0, 0, 0)
    icon = Image.new("RGBA", (16, 16))
    icon.paste(picture, ((16 - picture.width) // 2, (16 - picture.height) // 2))
    return icon


INK = "#e9e2d5"
MUTED = "#b3b5ae"
ACCENT = "#e1b68a"
PAGE = "#242b2e"
PANEL = "#30383a"
BORDER = "#4c5656"


def label(draw, xy, value, size=13, color=INK, anchor=None):
    draw.text(xy, value, font=ImageFont.load_default(size), fill=color, anchor=anchor)


def centered(sheet, picture, bounds):
    x, y, width, height = bounds
    picture = picture.copy()
    picture.thumbnail((width, height), NEAREST)
    sheet.paste(picture, (x + (width - picture.width) // 2, y + (height - picture.height) // 2), picture)


def tile_sheet(preview, states, icons):
    sheet = Image.new("RGB", (1260, 1120), PAGE)
    draw = ImageDraw.Draw(sheet)
    label(draw, (32, 19), "E2  /  REGIONMEMES", 13, ACCENT)
    label(draw, (32, 37), "Roof tiles & shopfronts", 35)
    label(draw, (33, 86), "Minecraft 26.3    /    3 x 3 tiles, 45° models and inventory sprites", 15, MUTED)
    for index, spec in enumerate(SPECS):
        x, y = 32 + index % 3 * 403, 120 + index // 3 * 244
        draw.rounded_rectangle((x, y, x + 390, y + 232), 7, fill=PANEL, outline=BORDER)
        label(draw, (x + 17, y + 12), spec.en, 18)
        label(draw, (x + 21, y + 42), "3 x 3", 11, MUTED)
        label(draw, (x + 197, y + 42), "45°", 11, MUTED, "mt")
        label(draw, (x + 327, y + 42), "Inventory", 11, MUTED, "mt")
        spec_views = views(spec, states)
        main = spec_views[0][1]
        tile = preview.tiles[spec.tile]
        if spec.kind in ("noren", "lantern") or spec.name in ("machiya_lattice", "onigawara"):
            tile = preview.front_tile(main)
        native = tile.resize((32, 32), NEAREST)
        draw.rectangle((x + 18, y + 57, x + 117, y + 156), fill="#232a2c", outline=BORDER)
        for ty in range(3):
            for tx in range(3):
                sheet.paste(native, (x + 20 + tx * 32, y + 59 + ty * 32), native)
        centered(sheet, preview.sample(main), (x + 130, y + 52, 134, 113))
        draw.rectangle((x + 297, y + 68, x + 357, y + 128), fill="#23292b", outline=BORDER)
        icon = icons[spec.name].resize((48, 48), NEAREST)
        sheet.paste(icon, (x + 304, y + 75), icon)
        draw.line((x + 18, y + 170, x + 372, y + 170), fill=BORDER)
        if len(spec_views) == 4:
            for col, (side, state) in enumerate(spec_views):
                marker = x + 63 + col * 86
                centered(sheet, preview.sample(state), (marker - 23, y + 175, 46, 35))
                label(draw, (marker, y + 215), side[0].upper(), 11, MUTED, "mt")
        else:
            label(draw, (x + 20, y + 189), spec.id, 13, MUTED)
    sheet.save(PREVIEW / "gap_e2.png")


def steve_mesh(jar, position):
    skin = jar_tile(jar, "entity/player/wide/steve")
    for start, end, (u, v) in (
        ((4, 24, 4), (12, 32, 12), (0, 0)),
        ((4, 12, 6), (12, 24, 10), (16, 16)),
        ((-0.5, 12, 6), (3.5, 24, 10), (40, 16)),
        ((12.5, 12, 6), (16.5, 24, 10), (32, 48)),
        ((4, 0, 6), (8, 12, 10), (0, 16)),
        ((8, 0, 6), (12, 12, 10), (16, 48)),
    ):
        width, height, depth = (high - low for low, high in zip(start, end))
        maps = {
            "east": (u, v + depth, depth, height),
            "south": (u + depth, v + depth, width, height),
            "west": (u + depth + width, v + depth, depth, height),
            "north": (u + 2 * depth + width, v + depth, width, height),
            "up": (u + depth, v, width, depth),
            "down": (u + depth + width, v, width, depth),
        }
        for side, points in face_vertices({"from": start, "to": end}).items():
            u0, v0, w, h = maps[side]
            patch = skin.crop((u0, v0, u0 + w, v0 + h))
            tile = Image.new("RGBA", (16, 16))
            tile.paste(patch, (0, 0))
            absolute = tuple(tuple(c + shift * 16 for c, shift in zip(p, position)) for p in points)
            yield absolute, tile, (0, 0, w, h), LIGHT[side]


def scene(preview, states):
    placements = {}

    def vanilla(x, y, z, name, **turn):
        placements[x, y, z] = {"model": "minecraft:block/" + name, **turn}

    def custom(x, y, z, name, key=""):
        placements[x, y, z] = states[name][key]

    for x in range(-2, 14):
        for z in range(-2, 8):
            ground = "stone_bricks" if z in (4, 5, 7) else "smooth_stone" if z == 6 else "cobblestone"
            vanilla(x, -1, z, ground)
    for x in range(9):
        for z in range(5):
            if x in (0, 8) or z in (0, 4):
                post = x in (0, 8) and z in (0, 4)
                for y, name in enumerate(("dark_oak_planks", "spruce_planks", "smooth_quartz")):
                    vanilla(x, y, z, "stripped_spruce_log" if post else name)
            if x not in (0, 8) and z in (1, 2, 3):
                vanilla(x, -1, z, "spruce_planks")
        vanilla(x, 1, 1, "dark_oak_planks")
    for x in (0, 8):
        for z in range(1, 4):
            name = "stripped_spruce_log" if z == 2 else "smooth_quartz"
            vanilla(x, 3, z, name)
    for x in (1, 2, 6, 7):
        custom(x, 1, 4, "machiya_lattice", "facing=south")
    for z in (1, 2, 3):
        if z != 2:
            custom(8, 1, z, "machiya_lattice", "facing=east")
        vanilla(7, 1, z, "dark_oak_planks")
    for x in (3, 4, 5):
        del placements[x, 0, 4]
        custom(x, 1, 4, "noren_indigo", "facing=south")
        vanilla(x, -1, 4, "spruce_planks")
    for x in (2, 6):
        custom(x, 2, 5, "paper_lantern", "hanging=true")
    for x in range(-1, 10):
        custom(x, 3, -1, "ibushi_eave", "facing=north")
        custom(x, 3, 5, "ibushi_eave", "facing=south")
        for y, z, facing in ((3, 0, "south"), (3, 4, "north"), (4, 1, "south"), (4, 3, "north")):
            custom(x, y, z, "ibushi_stairs", f"facing={facing},half=bottom,shape=straight")
        custom(x, 4, 2, "ibushi_tiles")
        if x == -1:
            custom(x, 5, 2, "onigawara", "facing=west")
        elif x == 9:
            custom(x, 5, 2, "onigawara", "facing=east")
        else:
            custom(x, 5, 2, "ibushi_ridge", "facing=south")
    vanilla(11, 0, 3, "stone_bricks")
    vanilla(12, 0, 3, "spruce_planks")
    vanilla(12, 0, 2, "smooth_stone")
    vanilla(12, 1, 2, "lantern")

    sheet = Image.new("RGB", (1280, 900), PAGE)
    draw = ImageDraw.Draw(sheet)
    label(draw, (43, 24), "E2  /  REGIONMEMES", 13, ACCENT)
    label(draw, (42, 43), "Machiya shopfront", 40)
    label(draw, (45, 95), "Ibushi roof, latticework, indigo noren and red-and-white paper lanterns", 16, MUTED)
    draw.rounded_rectangle((42, 129, 1237, 814), 9, fill="#2d3838", outline=BORDER)
    art = preview.render((1194, 684), (361, 307), 3.46, placements.items(), yaw=26, elevation=25,
                         extra=steve_mesh(preview.jar, (11.15, 0, 5.3)))
    sheet.paste(art, (43, 130), art)
    label(draw, (45, 843), "VANILLA 26.3", 13, ACCENT)
    for x, tile, name in (
        (177, "stone_bricks", "Stone bricks"),
        (388, "spruce_planks", "Spruce planks"),
        (599, "smooth_stone", "Smooth stone"),
        (810, "lantern", "Lantern"),
        (1008, "entity/player/wide/steve", "Steve"),
    ):
        if name == "Steve":
            icon = jar_tile(preview.jar, tile).crop((8, 8, 16, 16)).resize((26, 26), NEAREST)
        else:
            icon = jar_tile(preview.jar, "block/" + tile).crop((0, 0, 16, 16)).resize((26, 26), NEAREST)
        sheet.paste(icon, (x, 837), icon)
        label(draw, (x + 36, 841), name, 14, INK)
    sheet.save(PREVIEW / "gap_e2_scene.png")


def write_assets(models, states, tiles, icons):
    for folder, images in (("block", tiles), ("item", icons)):
        destination = ASSETS / "textures" / folder
        destination.mkdir(parents=True, exist_ok=True)
        for name, tile in images.items():
            tile.save(destination / f"{PREFIX}{name}.png")
    for name, model in models.items():
        put_json(ASSETS / f"models/block/{PREFIX}{name}.json", model)
    for spec in SPECS:
        item = "beatjap:item/" + spec.id
        put_json(ASSETS / f"blockstates/{spec.id}.json", {"variants": states[spec.name]})
        put_json(ASSETS / f"models/item/{spec.id}.json", {
            "parent": "minecraft:item/generated", "textures": {"layer0": item}})
        put_json(ASSETS / f"items/{spec.id}.json", {"model": {"type": "minecraft:model", "model": item}})
    fragment = ROOT / "_lang_fragment.json"
    labels = json.loads(fragment.read_text(encoding="utf-8")) if fragment.exists() else {}
    for locale, attribute in (("zh_cn", "zh"), ("en_us", "en")):
        labels.setdefault(locale, {}).update(
            {"block.beatjap." + spec.id: getattr(spec, attribute) for spec in SPECS})
    put_json(fragment, labels)


def main(client):
    with ZipFile(client) as jar:
        models, states = make_assets(jar)
        tiles = textures()
        preview = Preview(jar, models, tiles)
        icons = {spec.name: item_icon(preview, spec, views(spec, states)[0][1]) for spec in SPECS}
        PREVIEW.mkdir(parents=True, exist_ok=True)
        tile_sheet(preview, states, icons)
        scene(preview, states)
        write_assets(models, states, tiles, icons)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT, help="Minecraft 26.3 client jar")
    main(parser.parse_args().client_jar)
