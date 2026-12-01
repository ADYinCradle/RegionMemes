"""Generate the R2 farmhouse roofs, inventory sprites, and contact sheets.

Requires Pillow and the Minecraft 26.3 client jar. Pass --client-jar to use a
different location for the same jar.
"""

import json
import math
import random
import runpy
from argparse import ArgumentParser
from copy import deepcopy
from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFilter, ImageFont


MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjap"
PREFIX = "farm_roof_"
CLIENT_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
FACINGS = {"north": 270, "east": 0, "south": 90, "west": 180}
PATTERNS = range(3)
UV = [0, 0, 16, 16]
NEAREST = Image.Resampling.NEAREST


@dataclass(frozen=True)
class Spec:
    material: str
    shape: str
    zh: str
    en: str

    @property
    def key(self):
        suffix = "" if self.shape == "block" else "_" + self.shape
        return PREFIX + self.material + suffix


SPECS = (
    Spec("wheat_thatch", "block", "麦秸黄茅草", "Wheat Thatch"),
    Spec("wheat_thatch", "stairs", "麦秸黄茅草楼梯", "Wheat Thatch Stairs"),
    Spec("wheat_thatch", "slab", "麦秸黄茅草台阶", "Wheat Thatch Slab"),
    Spec("aged_thatch", "block", "陈年灰黄茅草", "Aged Thatch"),
    Spec("aged_thatch", "stairs", "陈年灰黄茅草楼梯", "Aged Thatch Stairs"),
    Spec("aged_thatch", "slab", "陈年灰黄茅草台阶", "Aged Thatch Slab"),
    Spec("gray_tile", "block", "小青瓦", "Gray Pan Tiles"),
    Spec("gray_tile", "stairs", "小青瓦楼梯", "Gray Pan Tile Stairs"),
    Spec("gray_tile", "slab", "小青瓦台阶", "Gray Pan Tile Slab"),
    Spec("gray_tile", "ridge", "小青瓦正脊", "Gray Tile Ridge"),
    Spec("gray_tile", "eave", "小青瓦檐口花边滴水", "Gray Tile Drip Eave"),
)

# Shadow, dry seam, shaded body, body, stalk/rim, and lit tip.
WHEAT = tuple(map(ImageColor.getrgb, ("#776443", "#8d774b", "#a58c55", "#b69b5f", "#c4a96b", "#d0b77d")))
AGED = tuple(map(ImageColor.getrgb, ("#62594a", "#756b56", "#897e63", "#9a8e72", "#a99d80", "#b8ac8d")))
CLAY = tuple(map(ImageColor.getrgb, ("#414747", "#505655", "#5e6462", "#6c7370", "#7b827e", "#878c84")))


def put_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def save_png(path, image):
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def tile_id(material, part, index=0):
    return PREFIX + material + "_" + part + (f"_{index + 1}" if index else "")


def stroke(image, x, y, length, color, *, horizontal=False):
    for step in range(length):
        dx, dy = (step, 0) if horizontal else (0, step)
        image.putpixel(((x + dx) % 16, (y + dy) % 16), color)


def thatch_cover(palette, seed, index):
    image = Image.new("RGB", (16, 16), palette[3])
    # The first pass wraps across both edges. The later, shorter stalks are
    # interior variations, so weighted models share the same edge texels.
    for x, y, length in ((0, 13, 6), (2, 5, 8), (5, 11, 7), (7, 1, 7),
                         (10, 7, 8), (12, 13, 8), (14, 4, 8)):
        stroke(image, x, y, length, palette[2])
        stroke(image, x + 1, y + 2, length - 1, palette[4])
        stroke(image, x - 1, y + length - 2, 3, palette[2])
        stroke(image, x, y + length - 1, 2, palette[1])
    rng = random.Random(seed + index)
    for x in rng.sample(range(2, 14), 10):
        y, length = rng.randrange(2, 12), rng.randrange(2, 5)
        stroke(image, x, y, min(length, 14 - y), palette[rng.choice((2, 2, 4, 4, 5))])
    for x, y in ((1, 3), (4, 8), (9, 13), (13, 3), (15, 10)):
        stroke(image, x, y, 2, palette[4])
    return image


def thatch_side(cover, palette):
    side = cover.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    for x, y, length in ((15, 3, 4), (4, 6, 4), (10, 5, 5),
                         (1, 12, 5), (7, 14, 4), (12, 13, 5)):
        stroke(side, x, y, length, palette[2], horizontal=True)
        stroke(side, x + 1, y + 1, length - 1, palette[1], horizontal=True)
    return side


def thatch_fringe(edge, palette):
    cutout = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(cutout)
    lengths = (2, 1, 3, 2, 2, 1, 2, 3, 1, 2, 2, 1, 3, 2, 1, 2)
    for x, length in enumerate(lengths):
        draw.point((x, 13), fill=edge.getpixel((x, 15)) + (255,))
        if length > 1:
            draw.point((x, 14), fill=palette[2 if length == 3 else 3])
        if length > 2:
            draw.point((x, 15), fill=palette[1])
    return cutout


def pan_tiles(index):
    image = Image.new("RGB", (16, 16), CLAY[2])
    # Narrow raised cover tiles alternate with open pans. Stagger the laps
    # across the roof, then apply sparse chips within the common tile edges.
    profiles = ((1, 2, 4, 3), (1, 3, 4, 2), (1, 2, 4, 3), (1, 3, 4, 2))
    for course, (offset, profile) in enumerate(zip((0, 3, 1, 5), profiles)):
        x = course * 4
        for column, tone in enumerate(profile):
            stroke(image, x + column, 0, 16, CLAY[tone])
        for seam in (offset, offset + 8):
            for column, tone in enumerate((0, 1, 2, 1)):
                stroke(image, x + column, seam, 1, CLAY[tone])
            stroke(image, x + 2, seam + 1, 1, CLAY[5])
            stroke(image, x + 1, seam + 1, 2, CLAY[3])
    rng = random.Random(2180 + index)
    for x in (2, 5, 6, 9, 10, 13):
        y = rng.randrange(2, 13)
        tone = 3 if x % 4 == 2 else 2
        stroke(image, x, y, 2, CLAY[tone])
    return image


def pan_sides(cover):
    end = Image.new("RGB", (16, 16), CLAY[2])
    for x in range(16):
        for y in range(16):
            end.putpixel((x, y), cover.getpixel((x, (y + 4) % 16)))
        for y in (3, 11):
            end.putpixel((x, y), CLAY[0 if x % 4 == 0 else 1])
    side = Image.new("RGB", (16, 16), CLAY[2])
    for y, offset in ((0, 2), (4, 6), (8, 0), (12, 4)):
        for x in range(16):
            phase = (x + offset) % 8
            stroke(side, x, y, 1, CLAY[4 if phase in (2, 3, 4) else 3])
            stroke(side, x, y + 3, 1, CLAY[1])
            if phase == 0:
                stroke(side, x, y + 1, 2, CLAY[1])
    return side, end


def corner_cover(top, shape):
    # The source stair rises toward east and the second leg toward south.
    # Use the closer slope for a valley, and the farther slope for a hip.
    cover = top.copy()
    for x in range(16):
        for z in range(16):
            if (x < z if shape == "inner" else x > z):
                cover.putpixel((x, z), top.getpixel((z, x)))
    return cover


def tile_trim():
    ridge = Image.new("RGB", (16, 16), CLAY[2])
    draw = ImageDraw.Draw(ridge)
    for x, tone in enumerate((2, 3, 4, 4, 3, 2, 1, 2, 3, 3, 2, 1, 2, 4, 3, 1)):
        draw.line((x, 0, x, 15), fill=CLAY[tone])
    for y in (2, 10):
        draw.line((0, y, 5, y), fill=CLAY[1])
        draw.line((1, y + 1, 4, y + 1), fill=CLAY[4])
        draw.line((6, y + 3, 11, y + 3), fill=CLAY[1])
    draw.line((12, 7, 15, 7), fill=CLAY[1])

    drips = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(drips)
    for x in range(0, 16, 4):
        draw.polygon(((x, 13), (x + 3, 13), (x + 3, 14), (x + 2, 15),
                      (x + 1, 15), (x, 14)), fill=CLAY[2])
        draw.point((x, 13), fill=CLAY[1])
        draw.point((x + 2, 14), fill=CLAY[4])
        draw.point((x + 2, 15), fill=CLAY[1])
    return ridge, drips


def block_textures():
    textures = {}
    for material, palette, seed in (("wheat_thatch", WHEAT, 610), ("aged_thatch", AGED, 1754),
                                     ("gray_tile", CLAY, 2180)):
        clay = material == "gray_tile"
        for index in PATTERNS:
            cover = pan_tiles(index) if clay else thatch_cover(palette, seed, index)
            top = cover.transpose(Image.Transpose.ROTATE_270)
            textures[tile_id(material, "cover", index)] = top
            for shape in ("inner", "outer"):
                textures[tile_id(material, shape, index)] = corner_cover(top, shape)
            if index == 0:
                side, end = pan_sides(cover) if clay else (thatch_side(cover, palette), cover)
                textures[tile_id(material, "side")] = side
                textures[tile_id(material, "end")] = end
                if not clay:
                    textures[tile_id(material, "fringe")] = thatch_fringe(end, palette)
    ridge, drips = tile_trim()
    textures[tile_id("gray_tile", "ridge")] = ridge
    textures[tile_id("gray_tile", "drips")] = drips
    return textures


class Vanilla:
    def __init__(self, jar):
        self.jar = jar

    @lru_cache(maxsize=None)
    def json(self, name):
        return json.loads(self.jar.read(f"assets/minecraft/{name}.json"))

    @lru_cache(maxsize=None)
    def texture(self, name):
        with Image.open(BytesIO(self.jar.read(f"assets/minecraft/textures/{name}.png"))) as image:
            return image.convert("RGBA")


def face(slot, uv=UV):
    return {"texture": "#" + slot, "uv": uv}


def box(start, end, slots):
    return {"from": start, "to": end,
            "faces": {direction: face(slot, uv) for direction, (slot, uv) in slots.items()}}


def hanging_edge(low, high, slot):
    # A double-sided cutout card on the downslope edge, like a vanilla crop.
    return box([0, low, 0], [0, high, 16], {
        "west": (slot, [0, 13, 16, 16]), "east": (slot, [16, 13, 0, 16]),
    })


def roof_elements(vanilla, template):
    elements = deepcopy(vanilla.json("models/block/" + template)["elements"])
    for element in elements:
        for direction in ("west", "east"):
            surface = element["faces"].get(direction)
            if surface is None:
                continue
            surface["texture"] = "#end"
            if direction == "east":
                u0, v0, u1, v1 = surface.get("uv", UV)
                surface["uv"] = [16 - u0, v0, 16 - u1, v1]
    return elements


def model_textures(material, part, index):
    return {"top": "beatjap:block/" + tile_id(material, part, index),
            "bottom": "#top",
            "side": "beatjap:block/" + tile_id(material, "side"),
            "end": "beatjap:block/" + tile_id(material, "end"),
            "particle": "#side"}


def roof_model(vanilla, spec, template, part):
    textures = model_textures(spec.material, part, 0)
    elements = roof_elements(vanilla, template)
    parent = "minecraft:block/" + ("cube_bottom_top" if template == "cube" else template)
    if spec.material.endswith("thatch") and spec.shape == "slab":
        bottom = 8 if template == "slab_top" else 0
        textures["fringe"] = "beatjap:block/" + tile_id(spec.material, "fringe")
        elements.append(hanging_edge(bottom - 3, bottom, "fringe"))
    return {"parent": parent, "textures": textures, "elements": elements}


def trim_model(spec):
    if spec.shape == "ridge":
        textures = {"ridge": "beatjap:block/" + tile_id(spec.material, "ridge"), "particle": "#ridge"}
        elements = []
        for start, end, top_uv, wall_uv, cap_uv in (
            ([2, 0, 0], [14, 3, 16], [0, 0, 12, 16], [0, 4, 16, 7], [1, 11, 13, 14]),
            ([5, 3, 0], [11, 6, 16], [0, 0, 6, 16], [0, 8, 16, 11], [6, 0, 12, 3]),
        ):
            elements.append(box(start, end, {
                "up": ("ridge", top_uv), "down": ("ridge", top_uv),
                "west": ("ridge", wall_uv), "east": ("ridge", wall_uv),
                "north": ("ridge", cap_uv), "south": ("ridge", cap_uv),
            }))
    else:
        textures = model_textures(spec.material, "cover", 0)
        textures["bottom"] = "#side"
        textures["drips"] = "beatjap:block/" + tile_id(spec.material, "drips")
        elements = [
            box([0, 3, 0], [16, 8, 16], {
                "up": ("top", UV), "down": ("bottom", UV),
                "west": ("end", [0, 8, 16, 13]), "east": ("end", [16, 8, 0, 13]),
                "north": ("side", [0, 8, 16, 13]), "south": ("side", [0, 8, 16, 13]),
            }),
            hanging_edge(0, 3, "drips"),
        ]
    return {"parent": "minecraft:block/block", "textures": textures, "elements": elements}


def variants(key, rotations):
    # Keep Minecraft's x/y geometry transforms and let the material rotate
    # with the roof. Vanilla's uvlock would keep the pan tiles world-aligned.
    return [{"model": f"beatjap:block/{variant_key(key, index)}", **rotations} for index in PATTERNS]


def variant_key(key, index):
    return f"{key}_v{index + 1}" if index else key


def roof_assets(vanilla):
    models, states = {}, {}
    stairs = vanilla.json("blockstates/brick_stairs")["variants"]
    slabs = vanilla.json("blockstates/stone_slab")["variants"]
    templates = {
        "block": (("", "cube", "cover"),),
        "slab": (("", "slab", "cover"), ("_top", "slab_top", "cover")),
        "stairs": (("", "stairs", "cover"), ("_inner", "inner_stairs", "inner"),
                   ("_outer", "outer_stairs", "outer")),
    }
    for spec in SPECS:
        key = spec.key
        if spec.shape in ("eave", "ridge"):
            models[key] = trim_model(spec)
            states[key] = {
                f"facing={direction}": {"model": f"beatjap:block/{key}", **({"y": yaw} if yaw else {})}
                for direction, yaw in FACINGS.items()
            }
            continue

        for suffix, template, part in templates[spec.shape]:
            model_key = key + suffix
            models[model_key] = roof_model(vanilla, spec, template, part)
            for index in PATTERNS[1:]:
                models[variant_key(model_key, index)] = {
                    "parent": "beatjap:block/" + model_key,
                    "textures": {"top": "beatjap:block/" + tile_id(spec.material, part, index)},
                }
        if spec.shape == "stairs":
            states[key] = {
                state: variants(key + config["model"].removeprefix("minecraft:block/brick_stairs"),
                                {axis: config[axis] for axis in ("x", "y") if axis in config})
                for state, config in stairs.items()
            }
            continue

        if spec.shape == "slab":
            slab_names = {"minecraft:block/stone_slab": key, "minecraft:block/stone_slab_top": key + "_top",
                          "minecraft:block/stone": PREFIX + spec.material}
            shapes = {state: slab_names[config["model"]] for state, config in slabs.items()}
        else:
            shapes = {"": key}
        states[key] = {
            f"facing={direction}" + ("," + state if state else ""):
                variants(model_key, {"y": yaw} if yaw else {})
            for direction, yaw in FACINGS.items()
            for state, model_key in shapes.items()
        }
    return models, states


_FORTIFICATION = runpy.run_path(str(MOD / "tools/fortification_assets.py"))
face_vertices = _FORTIFICATION["face_vertices"]
paint_face = _FORTIFICATION["paint_face"]
rotate = _FORTIFICATION["rotate"]
LIGHT = {"up": 1.0, "down": 0.61, "south": 0.91, "north": 0.79, "west": 0.81, "east": 0.75}
NORMALS = {"up": (0, 1, 0), "down": (0, -1, 0), "south": (0, 0, 1),
           "north": (0, 0, -1), "east": (1, 0, 0), "west": (-1, 0, 0)}


def turn(point, config, origin=(8, 8, 8)):
    for axis in ("x", "y"):
        if config.get(axis):
            point = rotate(point, {"axis": axis, "angle": -config[axis], "origin": origin})
    return point


def tint(image, color):
    rgb = ImageChops.multiply(image.convert("RGB"), Image.new("RGB", image.size, color))
    rgb.putalpha(image.getchannel("A"))
    return rgb


class Preview:
    """Resolve the same blockstate, model, and texture slots used by the pack."""

    def __init__(self, vanilla, models, textures):
        self.vanilla = vanilla
        self.models = {"beatjap:block/" + name: model for name, model in models.items()}
        self.textures = {"beatjap:block/" + name: image.convert("RGBA") for name, image in textures.items()}

    @lru_cache(maxsize=None)
    def model(self, location):
        namespace, name = location.split(":")
        raw = (self.vanilla.json(f"models/{name}") if namespace == "minecraft"
               else self.models[location])
        parent = {}
        if "parent" in raw:
            location = raw["parent"]
            parent = self.model(location if ":" in location else "minecraft:" + location)
        return {**parent, **raw, "textures": {**parent.get("textures", {}), **raw.get("textures", {})}}

    @lru_cache(maxsize=None)
    def texture(self, location):
        if location in self.textures:
            return self.textures[location]
        return self.vanilla.texture(location.removeprefix("minecraft:")).crop((0, 0, 16, 16))

    def surfaces(self, config, position):
        model = self.model(config["model"])
        textures = model["textures"]
        offset = tuple(coordinate * 16 for coordinate in position)
        for element in model["elements"]:
            vertices = face_vertices(element)
            for direction, surface in element["faces"].items():
                locations = vertices[direction]
                rotation = element.get("rotation")
                if rotation:
                    locations = tuple(rotate(point, rotation) for point in locations)
                points = tuple(tuple(a + b for a, b in zip(turn(point, config), offset))
                               for point in locations)
                uv = surface.get("uv", UV)
                if surface.get("rotation"):
                    p, q, r = points
                    fourth = tuple(b + c - a for a, b, c in zip(p, q, r))
                    order = (p, q, fourth, r)
                    step = surface["rotation"] // 90
                    points = (order[step], order[(step + 1) % 4], order[(step - 1) % 4])
                slot = surface["texture"]
                while isinstance(slot, str) and slot.startswith("#"):
                    slot = textures[slot[1:]]
                if isinstance(slot, dict):
                    slot = slot["sprite"]
                texture = self.texture(slot)
                shade_direction = element.get("shade_direction_override", direction)
                normal = turn(NORMALS[shade_direction], config, (0, 0, 0))
                lighting = next(light for key, light in LIGHT.items()
                                if tuple(round(value) for value in normal) == NORMALS[key])
                yield points, texture, uv, lighting

    def render(self, blocks, size, *, yaw=-45, pitch=32, margin=4):
        yaw, pitch = math.radians(yaw), math.radians(pitch)
        sy, cy, sp, cp = math.sin(yaw), math.cos(yaw), math.sin(pitch), math.cos(pitch)

        def project(point):
            x, y, z = point
            distance = x * sy + z * cy
            return (x * cy - z * sy, distance * sp - y * cp, distance * cp + y * sp)

        surfaces, xs, ys = [], [], []
        for config, position in blocks:
            for points, texture, uv, lighting in self.surfaces(config, position):
                projected = tuple(map(project, points))
                p, q, r = projected
                if (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]) <= 1e-5:
                    continue
                xs.extend((p[0], q[0], r[0], q[0] + r[0] - p[0]))
                ys.extend((p[1], q[1], r[1], q[1] + r[1] - p[1]))
                surfaces.append((projected, texture, uv, lighting))
        width, height = size
        scale = min((width - 2 * margin) / max(1, max(xs) - min(xs)),
                    (height - 2 * margin) / max(1, max(ys) - min(ys)))
        cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
        image = Image.new("RGBA", size)
        depth = [[-math.inf] * width for _ in range(height)]
        for points, texture, uv, lighting in surfaces:
            projected = [((x - cx) * scale + width / 2, (y - cy) * scale + height / 2, z)
                         for x, y, z in points]
            paint_face(image, depth, projected, texture, uv, lighting)
        return image


def choose(states, name, facing="east", index=0, *, shape="straight", half="bottom", slab="bottom"):
    state = f"facing={facing}"
    if name.endswith("_stairs"):
        state += f",half={half},shape={shape}"
    elif name.endswith("_slab"):
        state += f",type={slab}"
    config = states[name][state]
    return config[index % len(config)] if isinstance(config, list) else config


def block_sprite(preview, config, size, **view):
    return preview.render(((config, (0, 0, 0)),), size, **view)


BG = "#202725"
CARD = "#2a322f"
WELL = "#1c2422"
FRAME = "#414b44"
TEXT = "#ede5d5"
MUTED = "#bdc1af"
GOLD = "#d5b47b"


@lru_cache(maxsize=None)
def font(size):
    return ImageFont.load_default(size=size)


def label(draw, text, position, size, color=TEXT, anchor="lt"):
    draw.text(position, text, font=font(size), fill=color, anchor=anchor)


def paste(sheet, image, xy):
    sheet.paste(image, xy, image)


def panel(draw, bounds, fill=CARD):
    draw.rounded_rectangle(bounds, radius=9, fill=fill, outline=FRAME)


def contact_sheet(preview, states, icons):
    sheet = Image.new("RGB", (1512, 892), BG)
    draw = ImageDraw.Draw(sheet)
    label(draw, "REGIONMEMES  /  BEATJAP    ·    R2", (24, 22), 15, GOLD)
    label(draw, "Farmhouse roofs", (24, 47), 35)
    label(draw, "3 x 3 tiling   /   45° views   /   16 px inventory sprites", (1488, 59), 17, MUTED, "rt")

    for i, spec in enumerate(SPECS):
        column, row = divmod(i, 3) if i < 9 else (i - 9, 3)
        x, y = 24 + 492 * column, 105 + 190 * row
        panel(draw, (x, y, x + 479, y + 174))
        label(draw, spec.en, (x + 13, y + 12), 19)
        draw.rectangle((x + 428, y + 7, x + 466, y + 45), fill=WELL, outline=FRAME)
        paste(sheet, icons[spec.key].resize((32, 32), NEAREST), (x + 432, y + 11))
        draw.rectangle((x + 12, y + 48, x + 121, y + 157), fill=WELL, outline=FRAME)
        blocks = [(choose(states, spec.key, index=(a + 2 * b) % 3), (a, 0, b))
                  for a in range(3) for b in range(3)]
        tiled = preview.render(blocks, (96, 96), yaw=0, pitch=90, margin=0).resize((104, 104), NEAREST)
        paste(sheet, tiled, (x + 15, y + 51))
        if spec.shape in ("stairs", "slab"):
            for j, direction in enumerate(FACINGS):
                dx = x + 130 + 85 * j
                view = block_sprite(preview, choose(states, spec.key, direction), (80, 88), margin=3)
                paste(sheet, view, (dx, y + 49))
                label(draw, direction[0].upper(), (dx + 40, y + 145), 13, MUTED, "mt")
        else:
            view = block_sprite(preview, choose(states, spec.key), (119, 116), margin=5)
            paste(sheet, view, (x + 143, y + 43))
            if spec.shape == "eave":
                cutout = preview.texture("beatjap:block/" + tile_id(spec.material, "drips")).crop((0, 13, 16, 16))
                label(draw, "Drip edge", (x + 290, y + 75), 14, MUTED)
                draw.rectangle((x + 285, y + 98, x + 425, y + 132), fill=WELL)
                paste(sheet, cutout.resize((128, 24), NEAREST), (x + 291, y + 103))
            if spec.shape == "block":
                for j, part in enumerate(("side", "end")):
                    face_tile = preview.texture("beatjap:block/" + tile_id(spec.material, part))
                    paste(sheet, face_tile.resize((56, 56), NEAREST), (x + 289 + 83 * j, y + 68))
                    label(draw, ("Rake", "Eave")[j], (x + 317 + 83 * j, y + 133), 13, MUTED, "mt")

    x, y = 1008, 675
    panel(draw, (x, y, x + 479, y + 174))
    label(draw, "Tile corners and straw eave", (x + 13, y + 12), 19)
    tile = PREFIX + "gray_tile_stairs"
    for j, shape in enumerate(("inner_left", "outer_right")):
        view = block_sprite(preview, choose(states, tile, "south", shape=shape), (106, 96))
        paste(sheet, view, (x + 19 + j * 119, y + 46))
        label(draw, ("Inside", "Outside")[j], (x + 72 + j * 119, y + 147), 13, MUTED, "mt")
    for j, material in enumerate(("wheat_thatch", "aged_thatch")):
        swatch = preview.texture("beatjap:block/" + tile_id(material, "fringe")).crop((0, 13, 16, 16))
        draw.rectangle((x + 277, y + 60 + 43 * j, x + 448, y + 98 + 43 * j), fill=WELL)
        paste(sheet, swatch.resize((160, 30), NEAREST), (x + 283, y + 64 + 43 * j))
    return sheet


def vanilla_model(name, **rotation):
    return {"model": "minecraft:block/" + name, **rotation}


def preview_grass(preview):
    textures = preview.vanilla
    plain_side = textures.texture("block/grass_block_side")
    colored_rim = tint(textures.texture("block/grass_block_side_overlay"), "#89ad57")
    preview.textures["preview:block/grass_side"] = Image.alpha_composite(plain_side, colored_rim)
    preview.textures["preview:block/grass_top"] = tint(textures.texture("block/grass_block_top"), "#89ad57")
    preview.models["preview:block/grass"] = {
        "parent": "minecraft:block/cube_bottom_top",
        "textures": {"top": "preview:block/grass_top", "bottom": "minecraft:block/dirt",
                     "side": "preview:block/grass_side"},
    }
    for name, slot in (("oak_leaves", "all"), ("short_grass", "cross")):
        preview.textures["preview:block/" + name] = tint(textures.texture("block/" + name), "#8eac59")
        preview.models["preview:block/" + name] = {
            "parent": "minecraft:block/" + name, "textures": {slot: "preview:block/" + name},
        }


def add_steve(preview):
    skin = preview.vanilla.texture("entity/player/wide/steve")
    textures, parts = {}, []
    for name, origin, size, atlas in (
        ("head", (4, 24, 4), (8, 8, 8), (0, 0)),
        ("body", (4, 12, 6), (8, 12, 4), (16, 16)),
        ("right_arm", (0, 12, 6), (4, 12, 4), (40, 16)),
        ("left_arm", (12, 12, 6), (4, 12, 4), (32, 48)),
        ("right_leg", (4, 0, 6), (4, 12, 4), (0, 16)),
        ("left_leg", (8, 0, 6), (4, 12, 4), (16, 48)),
    ):
        w, h, d = size
        u, v = atlas
        slots = {}
        for direction, (x, y, width, height) in {
            "up": (u + d, v, w, d), "down": (u + d + w, v, w, d),
            "west": (u, v + d, d, h), "south": (u + d, v + d, w, h),
            "east": (u + d + w, v + d, d, h), "north": (u + 2 * d + w, v + d, w, h),
        }.items():
            slot = name + "_" + direction
            texture = "preview:block/steve_" + slot
            preview.textures[texture] = skin.crop((x, y, x + width, y + height)).resize((16, 16), NEAREST)
            textures[slot] = texture
            slots[direction] = (slot, UV)
        start = [coordinate * 0.9375 for coordinate in origin]
        end = [(coordinate + length) * 0.9375 for coordinate, length in zip(origin, size)]
        parts.append(box(start, end, slots))
    model = "preview:block/steve"
    preview.models[model] = {"textures": textures, "elements": parts}
    return {"model": model}


def add_window(preview):
    preview.models["preview:block/window"] = {
        "textures": {"shutter": "minecraft:block/oak_trapdoor", "wood": "minecraft:block/spruce_planks"},
        "elements": [
            box([0, 0, 0], [0, 16, 16], {"west": ("shutter", UV)}),
            box([2, 0, 0], [3, 16, 16], {"west": ("wood", UV)}),
        ],
    }


def farmhouse(blocks, states, x0, z0, length, material):
    clay = material == "gray_tile"
    y_roof = 3 if clay else 2
    wall = "white_terracotta" if clay else "packed_mud"
    stone = "stone_bricks" if clay else "mud_bricks"
    xz = ((x, z) for x in range(5) for z in range(length)
          if x in (0, 4) or z in (0, length - 1))
    for x, z in xz:
        corner = x in (0, 4) and z in (0, length - 1)
        for y in range(y_roof):
            block = "stripped_spruce_log" if corner else wall if y else stone
            blocks[x0 + x, y, z0 + z] = vanilla_model(block)
    for y, half in enumerate(("bottom", "top")):
        blocks[x0, y, z0 + length // 2] = vanilla_model(f"oak_door_{half}_left")
    for x, y, z, angle in ((0, 1, 1, 0), (2, 1, length - 1, 270)):
        blocks[x0 + x, y, z0 + z] = {"model": "preview:block/window", "y": angle}

    for z in (z0, z0 + length - 1):
        for x in range(1, 4):
            blocks[x0 + x, y_roof, z] = vanilla_model("spruce_planks" if x != 2 else wall)

    roof = PREFIX + material
    for z in range(z0 - 1, z0 + length + 1):
        for x, y, facing in ((0, y_roof, "east"), (1, y_roof + 1, "east"),
                              (3, y_roof + 1, "west"), (4, y_roof, "west")):
            blocks[x0 + x, y, z] = choose(states, roof + "_stairs", facing, index=x + 2 * z)
        blocks[x0 + 2, y_roof + 1, z] = choose(states, roof, index=z + 1)
        crest = "_ridge" if clay else "_slab"
        blocks[x0 + 2, y_roof + 2, z] = choose(states, roof + crest, index=2 * z)
        for x, facing in ((-1, "east"), (5, "west")):
            trim = "_eave" if clay else "_slab"
            blocks[x0 + x, y_roof, z] = choose(states, roof + trim, facing, index=x + z)


def village(preview, states):
    preview_grass(preview)
    add_window(preview)
    blocks = {}
    rng = random.Random(2603)
    for x in range(-3, 15):
        for z in range(-2, 8):
            if (x, z) in ((-3, -2), (14, -2), (14, 7), (-3, 7)):
                continue
            if (x in (-2, -1) and 1 <= z <= 6) or (z in (5, 6) and 0 <= x <= 9):
                blocks[x, -1, z] = vanilla_model("dirt_path", y=rng.choice(tuple(FACINGS.values())))
            else:
                blocks[x, -1, z] = {"model": "preview:block/grass", "y": rng.choice(tuple(FACINGS.values()))}

    farmhouse(blocks, states, 0, 0, 5, "gray_tile")
    farmhouse(blocks, states, 9, 0, 5, "wheat_thatch")
    aged = PREFIX + "aged_thatch"
    for z in range(5, 8):
        blocks[11, 2, z] = choose(states, aged + "_slab", "north", index=z)
        blocks[12, 2, z] = choose(states, aged + "_slab", "north", index=z + 1)
    for x, z in ((11, 7), (12, 7)):
        for y in range(2):
            blocks[x, y, z] = vanilla_model("spruce_fence_post")
    blocks[12, 0, 6] = vanilla_model("barrel")
    blocks[11, 0, 5] = vanilla_model("hay_block")
    blocks[12, 0, 5] = vanilla_model("hay_block_horizontal", x=90, y=90)

    for x, z in ((6, 3), (7, 3), (6, 4), (7, 4)):
        blocks[x, -1, z] = vanilla_model("farmland")
        blocks[x, 0, z] = vanilla_model(f"wheat_stage{rng.choice((4, 5, 6, 7))}")
    for x, z in ((-2, -1), (-3, 4), (2, 7), (4, 7), (6, 7), (8, 7), (10, 7), (13, 6), (14, 3)):
        blocks[x, 0, z] = {"model": "preview:block/short_grass"}
    blocks[-2, 0, 3] = vanilla_model("lantern")
    blocks[9, 0, 6] = vanilla_model("lantern")
    blocks[7, 0, 0] = vanilla_model("oak_log")
    blocks[7, 1, 0] = vanilla_model("oak_log")
    for x, y, z in ((7, 2, 0), (7, 3, 0), (6, 2, 0), (8, 2, 0), (7, 2, -1), (7, 2, 1), (6, 2, 1)):
        blocks[x, y, z] = {"model": "preview:block/oak_leaves"}
    blocks[6, 0, 6] = add_steve(preview)
    return [(config, position) for position, config in blocks.items()]


def scene_sheet(preview, states):
    sheet = Image.new("RGB", (1440, 882), BG)
    draw = ImageDraw.Draw(sheet)
    label(draw, "REGIONMEMES  /  BEATJAP    ·    R2", (27, 21), 15, GOLD)
    label(draw, "Roofs in the village", (27, 46), 35)
    label(draw, "Gray pan tiles   /   Wheat thatch   /   Aged thatch", (1413, 59), 17, MUTED, "rt")
    panel(draw, (26, 102, 1413, 731), "#29332e")
    layout = village(preview, states)
    scene = preview.render(layout, (1350, 600), yaw=-34, pitch=29, margin=10)
    shadow = Image.new("RGBA", scene.size, "#0e1915")
    shadow.putalpha(scene.getchannel("A").filter(ImageFilter.GaussianBlur(9)).point(lambda a: a * 3 // 5))
    paste(sheet, shadow, (48, 124))
    paste(sheet, scene, (45, 110))
    label(draw, "MINECRAFT 26.3", (27, 756), 15, GOLD)
    label(draw, "Vanilla references", (27, 783), 22)
    for i, (name, title) in enumerate((
        ("bricks", "Bricks"), ("stone_bricks", "Stone Bricks"), ("oak_planks", "Oak Planks"),
        ("spruce_planks", "Spruce Planks"), ("hay_block", "Hay Bale"), ("grass", "Grass Block"),
        ("lantern", "Lantern"),
    )):
        x = 245 + i * 166
        panel(draw, (x, 745, x + 155, 858))
        config = {"model": "preview:block/grass"} if name == "grass" else vanilla_model(name)
        view = block_sprite(preview, config, (77, 76))
        paste(sheet, view, (x + 39, 752))
        label(draw, title, (x + 77, 834), 14, MUTED, "mt")
    return sheet


def main(client_jar):
    with ZipFile(client_jar) as jar:
        vanilla = Vanilla(jar)
        textures = block_textures()
        models, states = roof_assets(vanilla)
        preview = Preview(vanilla, models, textures)
        icons = {spec.key: block_sprite(preview, choose(states, spec.key), (16, 16), margin=1)
                 for spec in SPECS}
        contact = contact_sheet(preview, states, icons)
        scene = scene_sheet(preview, states)

    for name, image in textures.items():
        save_png(ASSETS / f"textures/block/{name}.png", image)
    for key, model in models.items():
        put_json(ASSETS / f"models/block/{key}.json", model)
    for spec in SPECS:
        key = spec.key
        put_json(ASSETS / f"blockstates/{key}.json", {"variants": states[key]})
        put_json(ASSETS / f"items/{key}.json",
                 {"model": {"type": "minecraft:model", "model": "beatjap:item/" + key}})
        put_json(ASSETS / f"models/item/{key}.json",
                 {"parent": "minecraft:item/generated", "textures": {"layer0": "beatjap:item/" + key}})
        save_png(ASSETS / f"textures/item/{key}.png", icons[key])
    put_json(MOD.parent / "_lang_fragment.json", {
        locale: {"block.beatjap." + spec.key: getattr(spec, name) for spec in SPECS}
        for locale, name in (("zh_cn", "zh"), ("en_us", "en"))
    })
    save_png(MOD.parent / "_preview/gap_r2.png", contact)
    save_png(MOD.parent / "_preview/gap_r2_scene.png", scene)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR)
    main(parser.parse_args().client_jar)
