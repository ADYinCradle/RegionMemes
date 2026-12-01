"""Generate the R7 crops and two previews from the Minecraft 26.3 client jar."""

import json
import math
import random
from argparse import ArgumentParser
from copy import deepcopy
from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parent
ASSETS = MOD / "src/main/resources/assets/beatjap"
CLIENT_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
SIZE = 16
NEAREST = Image.Resampling.NEAREST
FARMLAND_CROSS = "r7_farmland_cross"

FORTIFICATION = run_path(str(MOD / "tools/fortification_assets.py"))
face_vertices = FORTIFICATION["face_vertices"]
paint_face = FORTIFICATION["paint_face"]
rotate = FORTIFICATION["rotate"]
put_json = FORTIFICATION["put_json"]


@dataclass(frozen=True)
class CropSpec:
    name: str
    zh: str
    en: str
    stages: tuple[str, ...]
    tall: bool = False
    flooded: bool = False

    @property
    def block_id(self):
        return "r7_" + self.name

    def model_id(self, age, half=None):
        if half == "upper" and age < 2:
            return self.block_id + "_upper_empty"
        suffix = "_" + half if half else ""
        return f"{self.block_id}_stage{age}{suffix}"


SPECS = (
    CropSpec("sorghum", "高粱", "Sorghum", ("Sprout", "Leafing", "Green head", "Red head"), tall=True),
    CropSpec("corn", "玉米", "Corn", ("Sprout", "Leafing", "Tassel", "Ripe ear"), tall=True),
    CropSpec("rice", "水稻", "Paddy Rice", ("Seedling", "Tillering", "Ripe panicle"), flooded=True),
    CropSpec("millet", "谷子", "Foxtail Millet", ("Sprout", "Leafing", "Ripe spike")),
)

# Shade, body, and clustered highlight for each plant tissue.
SORGHUM = ("#245134", "#42713a", "#6c9148")
CORN = ("#305123", "#537732", "#839c48")
RICE = ("#2d582e", "#4a8139", "#79a84e")
MILLET = ("#46572b", "#6a843a", "#9aa64e")
RUST = ("#66352a", "#98513a", "#bb714b")
GREEN_HEAD = ("#4c5228", "#687740", "#8d9653")
HUSK = ("#425e2b", "#66833b", "#9ca44b")
KERNEL = ("#9f652e", "#dba344", "#efc56b")
RICE_GRAIN = ("#82703d", "#b29c54", "#d3bd73")
MILLET_GRAIN = ("#806132", "#bc954b", "#d8b96c")
WATER_SURFACE = 14


def stalk(draw, path, palette, lit=()):
    draw.line([(x + 1, y) for x, y in path], fill=palette[0])
    draw.line(path, fill=palette[1])
    draw.point(lit, fill=palette[2])


def blade(draw, outline, ridge, palette):
    draw.polygon(outline, fill=palette[0])
    draw.line(ridge, fill=palette[1])
    # The highlight stops short of the leaf tip and leaves its silhouette intact.
    draw.line(ridge[:2], fill=palette[2])


def seedling(draw, base, palette, *, height=5, spread=4):
    x, y = base
    stalk(draw, ((x, y), (x, y - height + 2), (x + 1, y - height)), palette)
    blade(draw, ((x, y - 1), (x - 2, y - 3), (x - spread, y - 4), (x - 2, y - 4),
                 (x, y - 3)), ((x - 2, y - 3), (x - 1, y - 2), (x, y - 1)), palette)
    draw.line(((x + 1, y - 2), (x + 2, y - 4), (x + spread - 1, y - 5)), fill=palette[2])


def sorghum_head(draw, x, y, palette, rng, *, ripe):
    outline = ((x, y), (x + 1, y + 1), (x + 2, y + 3), (x + 1, y + 5),
               (x, y + 5), (x - 1, y + 4), (x - 2, y + 3), (x - 1, y + 1))
    if ripe:
        outline = ((x, y), (x + 1, y), (x + 1, y + 1), *outline[2:])
    draw.polygon(outline, fill=palette[0])
    draw.polygon(((x, y), (x + 1, y + 2), (x, y + 4), (x - 1, y + 3),
                  (x - 1, y + 1)), fill=palette[1])
    draw.point(((x, y + 1), (x + rng.choice((-1, 0)), y + 3)), fill=palette[2])


def sorghum(age):
    image = Image.new("RGBA", (16, 32))
    draw = ImageDraw.Draw(image)
    if age == 0:
        seedling(draw, (5, 31), SORGHUM, spread=3)
        seedling(draw, (10, 31), SORGHUM, height=7, spread=3)
    elif age == 1:
        for path, lit in (
            (((4, 31), (4, 27), (3, 23)), ((4, 29),)),
            (((8, 31), (8, 22), (9, 19)), ((8, 25), (9, 20))),
            (((12, 31), (11, 24), (12, 22)), ((11, 26),)),
        ):
            stalk(draw, path, SORGHUM, lit)
        for outline, ridge in (
            (((5, 29), (3, 26), (0, 25), (2, 24), (4, 25)), ((1, 25), (3, 25), (4, 27))),
            (((8, 25), (6, 22), (3, 20), (6, 20), (8, 22)), ((4, 20), (6, 21), (7, 23))),
            (((8, 27), (10, 24), (14, 23), (15, 25), (12, 25)), ((13, 24), (11, 25), (9, 26))),
            (((12, 30), (13, 27), (15, 26), (15, 28)), ((15, 27), (13, 28), (12, 29))),
        ):
            blade(draw, outline, ridge, SORGHUM)
    else:
        shift = 2 if age == 2 else 0
        heads = ((4, 3 + shift), (8, shift), (12, 5 + shift))
        for (x, y), root, bend in zip(heads, (3, 8, 12), (5, 8, 11)):
            stalk(draw, ((root, 31), (root, 23), (bend, 16), (x, y + 4)), SORGHUM,
                  ((root, 27), (bend, 16), (x, y + 6)))
        # Broad, alternating leaves screen the row at player height.
        for outline, ridge in (
            (((5, 15), (3, 11), (0, 12), (0, 14), (2, 13), (4, 16)), ((1, 12), (3, 13), (5, 15))),
            (((8, 13), (6, 9), (3, 8), (1, 10), (4, 10), (7, 14)), ((3, 9), (5, 10), (7, 12))),
            (((8, 15), (10, 10), (14, 9), (15, 11), (13, 11), (10, 14), (9, 16)),
             ((14, 10), (12, 11), (9, 15))),
            (((11, 19), (12, 15), (15, 13), (15, 16), (13, 17), (12, 20)),
             ((15, 14), (13, 16), (12, 18))),
            (((8, 21), (6, 19), (3, 18), (0, 19), (1, 21), (4, 20), (7, 23)),
             ((1, 19), (4, 19), (7, 21))),
            (((8, 26), (10, 22), (13, 20), (15, 21), (13, 22), (10, 25), (9, 27)),
             ((14, 21), (12, 22), (9, 26))),
            (((3, 26), (0, 22), (0, 25), (2, 27), (3, 29)), ((0, 24), (2, 26), (3, 28))),
            (((12, 28), (14, 24), (15, 24), (15, 26), (13, 29)),
             ((15, 25), (14, 26), (12, 29))),
        ):
            if age == 2:
                outline = tuple((x, y + 2) for x, y in outline)
                ridge = tuple((x, y + 2) for x, y in ridge)
            blade(draw, outline, ridge, SORGHUM)
        rng = random.Random(7010 + age)
        for x, y in heads:
            sorghum_head(draw, x, y, RUST if age == 3 else GREEN_HEAD, rng, ripe=age == 3)
    return image


def corn(age):
    image = Image.new("RGBA", (16, 32))
    draw = ImageDraw.Draw(image)
    if age == 0:
        seedling(draw, (7, 31), CORN, height=6, spread=4)
        return image

    top = (20, 7, 4)[age - 1]
    stalk(draw, ((7, 31), (7, 23), (8, 17), (8, top)), CORN,
          tuple((x, y) for x, y in ((7, 28), (7, 26), (8, 18), (8, 11), (8, 8)) if y >= top))
    for outline, ridge in (
        (((7, 27), (5, 25), (3, 25), (1, 27), (0, 30), (2, 29), (3, 27), (5, 27), (7, 29)),
         ((3, 26), (5, 26), (6, 28))),
        (((7, 25), (10, 21), (13, 21), (15, 24), (15, 27), (13, 25), (12, 23), (9, 24), (7, 27)),
         ((13, 22), (11, 22), (8, 25))),
        (((8, 22), (5, 19), (2, 19), (0, 21), (1, 23), (3, 21), (5, 21), (8, 24)),
         ((2, 20), (4, 20), (7, 22))),
    ):
        blade(draw, outline, ridge, CORN)
    if age == 1:
        return image

    for outline, ridge in (
        (((8, 18), (10, 14), (13, 13), (15, 14), (15, 16), (13, 15), (10, 17), (8, 20)),
         ((14, 14), (12, 15), (9, 18))),
        (((8, 15), (5, 12), (2, 11), (0, 13), (0, 15), (2, 13), (5, 14), (8, 17)),
         ((2, 12), (4, 13), (7, 15))),
        (((8, 12), (10, 9), (13, 8), (14, 10), (11, 10), (8, 14)),
         ((13, 9), (11, 10), (9, 12))),
    ):
        blade(draw, outline, ridge, CORN)
    if age == 3:
        draw.polygon(((9, 20), (9, 16), (11, 12), (12, 12), (13, 14), (12, 17), (10, 20)),
                     fill=HUSK[0])
        draw.line(((10, 17), (11, 15), (11, 13), (12, 12)), fill=KERNEL[1], width=2)
        draw.point(((11, 13), (11, 15)), fill=KERNEL[2])
        draw.line(((12, 15), (11, 17), (10, 19), (9, 20)), fill=HUSK[1])
    else:
        draw.polygon(((8, 21), (9, 17), (11, 15), (11, 17), (10, 20)), fill=HUSK[1])
    tassel = MILLET_GRAIN if age == 3 else GREEN_HEAD
    draw.line(((8, top + 3), (8, top), (9, top - 3)), fill=tassel[1])
    draw.line(((8, top + 1), (6, top - 1), (5, top - 2)), fill=tassel[0])
    draw.line(((8, top + 1), (10, top), (11, top - 2)), fill=tassel[1])
    draw.point(((9, top - 3), (6, top - 1), (11, top - 2)), fill=tassel[2])
    return image


def rice(age):
    image = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(image)
    shoots = (
        ((5, 15), (5, 11), (3, 8), (2, 7)),
        ((7, 15), (7, 10), (7, 7), (8, 5)),
        ((9, 15), (9, 11), (11, 9), (13, 8)),
        ((11, 15), (11, 12), (13, 11), (14, 10)),
    )
    if age > 0:
        shoots = (
            ((5, 15), (5, 9), (3, 6), (0, 4)),
            ((7, 15), (6, 8), (5, 5), (6, 3)),
            ((9, 15), (9, 9), (10, 5), (11, 3)),
            ((11, 15), (11, 11), (13, 8), (15, 7)),
        )
    for index, path in enumerate(shoots[:3] if age == 0 else shoots):
        draw.line(path, fill=RICE[0])
        draw.line(path[1:], fill=RICE[1])
        draw.line(path[-2:], fill=RICE[2] if index % 2 == 0 else RICE[1])
    if age > 0:
        draw.line(((6, 13), (5, 10), (3, 9), (1, 9)), fill=RICE[1])
        draw.line(((8, 13), (8, 8), (9, 5), (9, 2)), fill=RICE[2])
        draw.line(((10, 13), (12, 10), (14, 10)), fill=RICE[1])
    if age == 2:
        # Arched rachises with separated hanging grains, unlike millet's solid spikes.
        for branch, kernels in (
            (((6, 10), (6, 6), (5, 4), (3, 4), (1, 6)), ((4, 5), (3, 5), (2, 6), (1, 7))),
            (((8, 9), (8, 5), (7, 2), (5, 1), (3, 2)), ((6, 2), (5, 2), (4, 3), (3, 3))),
            (((10, 10), (10, 6), (11, 3), (13, 2), (15, 4)), ((12, 4), (13, 3), (14, 4), (15, 5))),
        ):
            draw.line(branch, fill=RICE_GRAIN[0])
            draw.point(kernels, fill=RICE_GRAIN[1])
            draw.point(kernels[::2], fill=RICE_GRAIN[2])
    return image


def millet(age):
    image = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(image)
    if age == 0:
        seedling(draw, (5, 15), MILLET, height=4, spread=3)
        seedling(draw, (10, 15), MILLET, height=6, spread=3)
        return image

    for path, lit in (
        (((4, 15), (4, 10), (3, 6)), ((4, 11),)),
        (((8, 15), (8, 7), (8, 4)), ((8, 8), (8, 13))),
        (((12, 15), (11, 11), (12, 7)), ((11, 11),)),
    ):
        stalk(draw, path, MILLET, lit)
    for outline, ridge in (
        (((4, 14), (2, 11), (0, 11), (1, 10), (3, 11), (5, 13)),
         ((1, 11), (3, 12), (4, 13))),
        (((8, 13), (6, 10), (3, 9), (3, 8), (6, 9), (8, 11)),
         ((4, 9), (6, 10), (8, 12))),
        (((8, 12), (10, 9), (13, 7), (15, 8), (12, 9), (9, 12)),
         ((14, 8), (12, 8), (9, 11))),
        (((11, 15), (12, 12), (15, 11), (14, 13), (12, 15)),
         ((14, 12), (12, 13), (11, 15))),
    ):
        blade(draw, outline, ridge, MILLET)
    if age == 2:
        for x, y, bend in ((3, 3, -1), (8, 0, 1), (12, 4, 1)):
            draw.polygon(((x + bend, y), (x + bend, y + 1), (x + 1, y + 2), (x + 1, y + 4),
                          (x, y + 6), (x - 1, y + 4), (x - 1, y + 2)), fill=MILLET_GRAIN[0])
            draw.line(((x + bend, y + 1), (x, y + 2), (x, y + 4)), fill=MILLET_GRAIN[1])
            draw.point(((x + bend, y + 1), (x, y + 3)), fill=MILLET_GRAIN[2])
    return image


PAINTERS = {"sorghum": sorghum, "corn": corn, "rice": rice, "millet": millet}


def inventory_icons():
    icons = {spec.name: Image.new("RGBA", (16, 16)) for spec in SPECS}
    draw = ImageDraw.Draw(icons["sorghum"])
    stalk(draw, ((4, 14), (6, 11), (9, 8), (11, 5)), SORGHUM, ((5, 12), (8, 9)))
    blade(draw, ((5, 13), (5, 9), (2, 7), (2, 10), (4, 13)),
          ((3, 9), (4, 10), (5, 12)), SORGHUM)
    blade(draw, ((6, 12), (9, 10), (13, 10), (11, 12), (8, 13)),
          ((12, 11), (9, 11), (7, 12)), SORGHUM)
    rng = random.Random(7100)
    sorghum_head(draw, 8, 3, RUST, rng, ripe=False)
    sorghum_head(draw, 11, 1, RUST, rng, ripe=True)
    draw.point(((9, 4), (11, 4)), fill=RUST[2])

    draw = ImageDraw.Draw(icons["corn"])
    draw.polygon(((3, 13), (5, 8), (10, 3), (13, 2), (14, 3), (14, 6),
                  (9, 12), (5, 14)), fill=KERNEL[0])
    draw.polygon(((5, 11), (6, 8), (11, 3), (13, 3), (13, 6), (8, 11)), fill=KERNEL[1])
    draw.point(((11, 4), (12, 5), (9, 6), (10, 7), (7, 8), (8, 9)), fill=KERNEL[2])
    blade(draw, ((3, 14), (3, 11), (4, 7), (6, 5), (6, 9), (5, 12), (9, 11),
                 (12, 8), (11, 12), (7, 14), (5, 15)),
          ((4, 9), (4, 12), (5, 14), (8, 13), (10, 11)), HUSK)

    draw = ImageDraw.Draw(icons["rice"])
    stalk(draw, ((4, 14), (7, 11), (9, 7), (10, 4)), RICE, ((5, 13), (7, 10)))
    blade(draw, ((5, 13), (3, 10), (3, 6), (5, 8), (6, 11)),
          ((4, 8), (4, 10), (5, 12)), RICE)
    draw.line(((7, 11), (10, 10), (13, 8)), fill=RICE[1])
    for path, grains in (
        (((8, 9), (8, 5), (6, 3), (4, 3), (2, 5)), ((3, 5), (4, 4), (5, 5), (6, 4))),
        (((9, 8), (10, 4), (11, 2), (13, 3), (14, 5)), ((11, 3), (12, 4), (13, 4), (14, 5))),
    ):
        draw.line(path, fill=RICE_GRAIN[0])
        draw.point(grains, fill=RICE_GRAIN[1])
        draw.point(grains[::2], fill=RICE_GRAIN[2])

    draw = ImageDraw.Draw(icons["millet"])
    stalk(draw, ((4, 14), (6, 11), (7, 6)), MILLET, ((5, 12), (6, 10)))
    stalk(draw, ((6, 14), (8, 11), (11, 7)), MILLET, ((8, 11),))
    blade(draw, ((5, 13), (2, 11), (1, 8), (4, 9), (6, 12)),
          ((2, 9), (4, 11), (5, 12)), MILLET)
    for outline, ridge in (
        (((9, 1), (10, 2), (10, 4), (8, 8), (6, 9), (5, 7), (6, 4)),
         ((9, 2), (8, 3), (7, 5), (6, 7))),
        (((13, 4), (14, 5), (13, 8), (11, 10), (9, 10), (9, 7), (11, 5)),
         ((13, 5), (12, 6), (11, 8), (10, 9))),
    ):
        blade(draw, outline, ridge, MILLET_GRAIN)
    return icons


def vanilla_json(client, name):
    return json.loads(client.read(f"assets/minecraft/{name}.json"))


def rice_model(cross, texture):
    model = {"ambientocclusion": False, "textures": {"particle": "#cross", "cross": texture}}
    # Keep the exposed foliage at one model pixel per texel. Stretch only the
    # four root rows under the surface of a source-water cell.
    elements = []
    for bottom, top, v0, v1 in ((0, 12, 12, 16), (12, 24, 0, 12)):
        for element in cross["elements"]:
            part = deepcopy(element)
            part["from"][1] = bottom
            part["to"][1] = top
            for face in part["faces"].values():
                face["uv"] = [0, v0, 16, v1]
            elements.append(part)
    model["elements"] = elements
    return model


def build_assets(client):
    tiles, models, states = {}, {}, {}
    cross = vanilla_json(client, "models/block/cross")
    farmland_cross = deepcopy(cross)
    # Vanilla's crop planes start at -1 to meet the lowered farmland surface.
    # Shift both halves equally so double crops keep a continuous stem.
    for element in farmland_cross["elements"]:
        element["from"][1] -= 1
        element["to"][1] -= 1
    models[FARMLAND_CROSS] = farmland_cross
    for spec in SPECS:
        variants = {}
        painter = PAINTERS[spec.name]
        if spec.tall:
            empty = spec.model_id(0, "upper")
            seedling_texture = spec.model_id(0, "lower")
            models[empty] = {"ambientocclusion": False,
                             "textures": {"particle": f"beatjap:block/{seedling_texture}"}}
        for age in range(len(spec.stages)):
            image = painter(age)
            for half in (("lower", "upper") if spec.tall else (None,)):
                name = spec.model_id(age, half)
                key = f"age={age}" + (f",half={half}" if half else "")
                variants[key] = {"model": f"beatjap:block/{name}"}
                if name in models:
                    continue
                if half:
                    y = 16 if half == "lower" else 0
                    image_tile = image.crop((0, y, 16, y + 16))
                else:
                    image_tile = image
                tiles[name] = image_tile
                texture = f"beatjap:block/{name}"
                models[name] = (rice_model(cross, texture) if spec.flooded else
                                {"parent": f"beatjap:block/{FARMLAND_CROSS}",
                                 "textures": {"cross": texture}})
        # Rice deliberately matches on age alone, as other rendering state
        # (including waterlogging) belongs to the eventual block registration.
        states[spec.block_id] = {"variants": variants}
    return tiles, models, states


def tint(tile, color):
    rgb = ImageChops.multiply(tile.convert("RGB"), Image.new("RGB", tile.size, color))
    rgb.putalpha(tile.getchannel("A"))
    return rgb


def box_faces(start, end):
    return face_vertices({"from": start, "to": end})


class Preview:
    def __init__(self, client, tiles, models, states):
        self.client = client
        self.tiles = {f"beatjap:block/{key}": tile for key, tile in tiles.items()}
        self.models = {f"beatjap:block/{key}": model for key, model in models.items()}
        self.states = states

        grass_color = self.client_image("colormap/grass").getpixel((56, 125))[:3]
        grass_top = tint(self.client_image("block/grass_block_top"), grass_color)
        grass_side = Image.alpha_composite(
            self.client_image("block/grass_block_side"),
            tint(self.client_image("block/grass_block_side_overlay"), grass_color),
        )
        water = self.client_image("block/water_still").crop((0, 0, 16, 16)).convert("RGB")
        water = Image.blend(Image.new("RGB", (16, 16), "#3e717c"), water, 0.23).convert("RGBA")
        water_side = tint(water, (163, 194, 184))
        self.tiles.update({"@grass_top": grass_top, "@grass_side": grass_side,
                           "@water": water, "@water_side": water_side})
        self.models["@grass"] = {"parent": "minecraft:block/cube_bottom_top", "textures": {
            "top": "@grass_top", "side": "@grass_side", "bottom": "minecraft:block/dirt",
        }}
        self.models["@water"] = {"textures": {"top": "@water"}, "elements": [{
            "from": [0, 0, 0], "to": [16, WATER_SURFACE, 16],
            "faces": {"up": {"uv": [0, 0, 16, 16], "texture": "#top"}},
        }]}
        cutaway = deepcopy(self.models["@water"])
        cutaway["textures"]["side"] = "@water_side"
        for side in ("south", "east"):
            cutaway["elements"][0]["faces"][side] = {"uv": [0, 0, 16, 14], "texture": "#side"}
        self.models["@water_cutaway"] = cutaway

    def client_image(self, ref):
        with Image.open(BytesIO(self.client.read(f"assets/minecraft/textures/{ref}.png"))) as image:
            return image.convert("RGBA")

    @lru_cache(maxsize=None)
    def texture(self, ref):
        if ref in self.tiles:
            return self.tiles[ref]
        return self.client_image(ref.removeprefix("minecraft:")).crop((0, 0, 16, 16))

    @lru_cache(maxsize=None)
    def model(self, ref):
        data = self.models.get(ref)
        if data is None:
            data = vanilla_json(self.client, "models/" + ref.removeprefix("minecraft:"))
        inherited, elements = self.model(data["parent"]) if "parent" in data else ({}, [])
        return inherited | data.get("textures", {}), data.get("elements", elements)

    @lru_cache(maxsize=None)
    def surfaces(self, ref):
        textures, elements = self.model(ref)
        surfaces = []
        for part in elements:
            vertices = face_vertices(part)
            for direction, face in part["faces"].items():
                texture = face["texture"]
                while isinstance(texture, str) and texture.startswith("#"):
                    texture = textures[texture[1:]]
                if isinstance(texture, dict):
                    texture = texture["sprite"]
                points = vertices[direction]
                if "rotation" in part:
                    points = tuple(rotate(point, part["rotation"]) for point in points)
                shade = part.get("shade_direction_override", direction)
                surfaces.append((shade, points, self.texture(texture), face.get("uv", (0, 0, 16, 16))))
        return surfaces

    def plant(self, spec, age, x, y, z):
        variants = self.states[spec.block_id]["variants"]
        key = f"age={age}"
        if spec.tall:
            return [(variants[key + ",half=lower"]["model"], x, y, z, 0),
                    (variants[key + ",half=upper"]["model"], x, y + SIZE, z, 0)]
        return [(variants[key]["model"], x, y, z, 0)]

    def steve(self, x, y, z):
        skin = self.client_image("entity/player/wide/steve")
        parts = (
            ((-4, 24, -4), (8, 8, 8), (0, 0)),
            ((-4, 12, -2), (8, 12, 4), (16, 16)),
            ((-8, 12, -2), (4, 12, 4), (40, 16)),
            ((4, 12, -2), (4, 12, 4), (32, 48)),
            ((-4, 0, -2), (4, 12, 4), (0, 16)),
            ((0, 0, -2), (4, 12, 4), (16, 48)),
        )
        surfaces = []
        for start, (w, h, d), (u, v) in parts:
            end = (start[0] + w, start[1] + h, start[2] + d)
            uv = {
                "up": (u + d, v, w, d), "down": (u + d + w, v, w, d),
                "north": (u + 2 * d + w, v + d, w, h), "south": (u + d, v + d, w, h),
                "west": (u + d + w, v + d, d, h), "east": (u, v + d, d, h),
            }
            for side, points in box_faces(start, end).items():
                sx, sy, width, height = uv[side]
                tile = skin.crop((sx, sy, sx + width, sy + height)).resize((16, 16), NEAREST)
                vertices = tuple((px + x, py + y, pz + z) for px, py, pz in points)
                surfaces.append((side, vertices, tile, (0, 0, 16, 16)))
        return surfaces

    def render(self, size, origin, scale, placements, extras=(), *, yaw=34, elevation=32):
        view = Image.new("RGBA", size)
        depths = [[-math.inf] * view.width for _ in range(view.height)]
        sin_yaw, cos_yaw = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
        sin_height = math.sin(math.radians(elevation))
        cos_height = math.cos(math.radians(elevation))

        def project(x, y, z):
            depth = x * sin_yaw + z * cos_yaw
            return (origin[0] + scale * (x * cos_yaw - z * sin_yaw),
                    origin[1] + scale * (depth * sin_height - y * cos_height),
                    depth * cos_height + y * sin_height)

        light = {"up": 1, "down": 0.59, "east": 0.77, "west": 0.77, "north": 0.89, "south": 0.89}
        for ref, x, y, z, angle in placements:
            for direction, points, tile, uv in self.surfaces(ref):
                if angle:
                    rotation = {"axis": "y", "angle": -angle, "origin": (8, 8, 8)}
                    points = tuple(rotate(point, rotation) for point in points)
                projected = [project(px + x, py + y, pz + z) for px, py, pz in points]
                paint_face(view, depths, projected, tile, uv, light[direction])
        for direction, points, tile, uv in extras:
            paint_face(view, depths, [project(*point) for point in points], tile, uv, light[direction])
        return view


def draw_text(draw, xy, value, size, fill="#ebebd9", anchor=None):
    draw.text(xy, value, font=ImageFont.load_default(size=size), fill=fill, anchor=anchor)


def deposit(placements, name, x, y, z, angle=0):
    ref = name if name.startswith("@") else "minecraft:block/" + name
    placements.append((ref, SIZE * x, y, SIZE * z, angle))


def contact_sheet(preview, icons):
    sheet = Image.new("RGB", (1324, 792), "#222d27")
    draw = ImageDraw.Draw(sheet)
    draw_text(draw, (32, 23), "North China and Jiangnan crops", 33)
    draw_text(draw, (34, 65), "Beatjap R7   /   Minecraft 26.3   /   16 x 16 cutout textures", 17, "#b9c4ab")
    for index, spec in enumerate(SPECS):
        x = 32 + index % 2 * 640
        y = 104 + index // 2 * 334
        draw.rectangle((x, y, x + 618, y + 315), fill="#2a3830", outline="#586750")
        draw_text(draw, (x + 18, y + 12), spec.en, 25)
        draw_text(draw, (x + 600, y + 18), "2 blocks at maturity" if spec.tall else
                  "Flooded bed" if spec.flooded else "1 block at maturity", 14, "#bbc7a9", "ra")

        draw.rectangle((x + 15, y + 55, x + 270, y + 282), fill="#1e2a23", outline="#455345")
        planting = []
        for row in range(3):
            for col in range(3):
                if spec.flooded:
                    deposit(planting, "mud", col, -30, row)
                    deposit(planting, "@water_cutaway", col, -14, row)
                    ground_y = -14
                else:
                    deposit(planting, "farmland_moist", col, -16, row)
                    ground_y = 0
                planting.extend(preview.plant(spec, len(spec.stages) - 1, col * SIZE, ground_y, row * SIZE))
        plot = preview.render((254, 226), (106, 44 if spec.flooded else 68), 2.66, planting, elevation=45)
        sheet.paste(plot, (x + 16, y + 56), plot)
        draw_text(draw, (x + 143, y + 291), "3 x 3 mature plants   /   45°", 14, "#bbc7a9", "mt")

        stage_count = len(spec.stages)
        first = x + 300 + (4 - stage_count) * 8
        for age, label in enumerate(spec.stages):
            sx = first + age * 76
            draw.rectangle((sx - 1, y + 59, sx + 66, y + 199), fill="#324136", outline="#435449")
            if spec.tall:
                image = Image.new("RGBA", (16, 32))
                image.paste(preview.tiles[f"beatjap:block/{spec.model_id(age, 'lower')}"], (0, 16))
                upper = preview.tiles.get(f"beatjap:block/{spec.model_id(age, 'upper')}")
                if upper:
                    image.paste(upper, (0, 0))
            else:
                image = preview.tiles[f"beatjap:block/{spec.model_id(age)}"]
            art = image.resize((image.width * 4, image.height * 4), NEAREST)
            sheet.paste(art, (sx + 1, y + 193 - art.height), art)
            draw_text(draw, (sx + 32, y + 206), label, 11, "#d9e1c8", "mt")

        draw.rectangle((x + 300, y + 236, x + 362, y + 298), fill="#657063", outline="#8b9582")
        icon = icons[spec.name].resize((48, 48), NEAREST)
        sheet.paste(icon, (x + 308, y + 244), icon)
        draw_text(draw, (x + 376, y + 258), "Inventory sprite", 16, "#dce3cf")
    return sheet


def farm_scene(preview):
    sheet = Image.new("RGB", (1324, 852), "#222d27")
    draw = ImageDraw.Draw(sheet)
    draw_text(draw, (34, 22), "Field plots and farm shed", 34)
    draw_text(draw, (36, 66), "Tall sorghum and corn at left   /   Foxtail millet and a flooded rice paddy at right",
              17, "#bec9b0")
    draw.rectangle((24, 101, 1299, 802), fill="#303f35", outline="#56664e")
    draw_text(draw, (34, 818), "Scale and materials   /   Vanilla Steve, farmland, mud, grass, stone brick and spruce",
              16, "#bec9b0")

    placements = []
    sorghum_spec, corn_spec, rice_spec, millet_spec = SPECS
    for z in range(9):
        for x in range(14):
            if 7 <= x <= 12 and 5 <= z <= 7:
                deposit(placements, "mud", x, -31, z)
                deposit(placements, "@water", x, -15, z)
                if x != 10 or z == 6:
                    age = 2 if z < 7 else 1 if x in (9, 11) else 0
                    placements.extend(preview.plant(rice_spec, age, x * SIZE, -15, z * SIZE))
                continue

            crop = None
            if 1 <= x <= 4 and 1 <= z <= 3:
                crop = sorghum_spec
            elif 1 <= x <= 4 and 5 <= z <= 7:
                crop = corn_spec
            elif 7 <= x <= 9 and 1 <= z <= 3:
                crop = millet_spec
            if crop:
                deposit(placements, "farmland_moist", x, -16, z)
                age = len(crop.stages) - 1
                if (x, z) in ((1, 2), (3, 2), (1, 6), (4, 7), (8, 1)):
                    age -= 1
                placements.extend(preview.plant(crop, age, x * SIZE, 0, z * SIZE))
            elif 10 <= x and z <= 2:
                deposit(placements, "cobblestone", x, -16, z)
            elif x in (5, 6) or (z == 4 and 0 < x < 13):
                deposit(placements, "dirt_path", x, -16, z)
            elif z == 8 and 7 <= x <= 12:
                deposit(placements, "stone_bricks", x, -16, z)
            else:
                deposit(placements, "@grass", x, -16, z)

    stairs = vanilla_json(preview.client, "blockstates/spruce_stairs")["variants"]
    for x in range(10, 14):
        deposit(placements, "spruce_planks", x, 0, 0)
        deposit(placements, "spruce_planks", x, 16, 0)
        for z, facing in ((0, "south"), (2, "north")):
            state = stairs[f"facing={facing},half=bottom,shape=straight"]
            ref = state["model"].removeprefix("minecraft:block/")
            deposit(placements, ref, x, 32, z, state.get("y", 0))
        deposit(placements, "spruce_slab", x, 48, 1)
    for x in (10, 13):
        for y in (0, 16):
            deposit(placements, "stripped_spruce_log", x, y, 2)
    for x, z in ((11, 1), (12, 1)):
        deposit(placements, "hay_block", x, 0, z)
    deposit(placements, "stone_brick_slab", 12, 0, 4)
    deposit(placements, "stone_brick_slab", 13, 0, 4)

    player = preview.steve(5.55 * SIZE, -1, 3.72 * SIZE)
    art = preview.render(sheet.size, (417, 199), 4.25, placements, player, elevation=29)
    sheet.paste(art, (0, 0), art)
    return sheet


def save_png(path, image):
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def main(client_path):
    icons = inventory_icons()
    with ZipFile(client_path) as client:
        tiles, models, states = build_assets(client)
        preview = Preview(client, tiles, models, states)
        sheet = contact_sheet(preview, icons)
        scene = farm_scene(preview)

    for name, texture in tiles.items():
        save_png(ASSETS / f"textures/block/{name}.png", texture)
    for name, model in models.items():
        put_json(ASSETS / f"models/block/{name}.json", model)
    for spec in SPECS:
        name = spec.block_id
        put_json(ASSETS / f"blockstates/{name}.json", states[name])
        put_json(ASSETS / f"models/item/{name}.json", {"parent": "minecraft:item/generated",
                                                     "textures": {"layer0": f"beatjap:item/{name}"}})
        put_json(ASSETS / f"items/{name}.json", {"model": {"type": "minecraft:model",
                                                         "model": f"beatjap:item/{name}"}})
        save_png(ASSETS / f"textures/item/{name}.png", icons[spec.name])

    fragment = {language: {f"block.beatjap.{spec.block_id}": getattr(spec, label) for spec in SPECS}
                for language, label in (("zh_cn", "zh"), ("en_us", "en"))}
    put_json(ROOT / "_lang_fragment.json", fragment)
    save_png(ROOT / "_preview/gap_r7.png", sheet)
    save_png(ROOT / "_preview/gap_r7_scene.png", scene)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR, help="Minecraft 26.3 client jar")
    main(parser.parse_args().client_jar)
