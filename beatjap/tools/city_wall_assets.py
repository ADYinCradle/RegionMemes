"""Generate the Beatjap T1 city wall assets and both Minecraft 26.3 previews."""

import io
import json
import math
import os
import random
import runpy
from argparse import ArgumentParser
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjap"
PREVIEW = MOD.parent / "_preview"
CLIENT = Path(os.environ["USERPROFILE"]) / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
COMMON = runpy.run_path(str(MOD / "tools/fortification_assets.py"))
FACES = COMMON["FACES"]
put_json = COMMON["put_json"]
face_vertices = COMMON["face_vertices"]
rotate = COMMON["rotate"]
paint_face = COMMON["paint_face"]

BRICKS = "city_wall_bricks"
POCKED = "city_wall_bricks_pocked"
PATCHED = "city_wall_bricks_patched"
STAIRS = "city_wall_brick_stairs"
SLAB = "city_wall_brick_slab"
WALL = "city_wall_brick_wall"
MERLON = "city_wall_merlon"
SPRINGER = "city_wall_arch_springer"
VOUSSOIR = "city_wall_arch_voussoir"
KEYSTONE = "city_wall_arch_keystone"
GATE = "city_wall_gate"

YAW = {"south": 0, "west": 90, "north": 180, "east": 270}
NEAREST = Image.Resampling.NEAREST
FLIP = Image.Transpose.FLIP_LEFT_RIGHT


@dataclass
class BlockSpec:
    name: str
    zh: str
    en: str
    state: dict
    models: dict
    preview_tiles: tuple
    item_model: str
    icon: Image.Image | None = None


def block_ref(name):
    return "beatjap:block/" + name


def variant(name, **rotation):
    return {"model": block_ref(name), **rotation}


def directional(name):
    return {"variants": {
        f"facing={direction}": variant(name, **({"y": angle} if angle else {}))
        for direction, angle in YAW.items()
    }}


def brick_tile(seed):
    rng = random.Random(seed)
    mortar, shaded = "#485057", "#596167"
    image = Image.new("RGB", (16, 16), mortar)
    draw = ImageDraw.Draw(image)
    upper = ("#666e73", "#737c80", "#5b646a", "#697278")
    lower = ("#646d73", "#70797e", "#596269", "#677177")
    for y, runs in ((0, ((0, 14),)), (8, ((0, 6), (8, 15)))):
        face, light, shadow, mid = lower if y else upper
        for x0, x1 in runs:
            # The lower course wraps around the tile, including its palette and edge pixels.
            draw.rectangle((x0, y, x1, y + 6), fill=face)
            draw.line((x0, y, x1, y), fill=light)
            draw.line((x0, y + 6, x1, y + 6), fill=shadow)
            if x1 < 15:
                draw.line((x1, y + 2, x1, y + 6), fill=shadow)
            if x0 or not y:
                draw.line((x0, y + 1, x0, y + 4), fill=mid)
            for _ in range(3):
                x = rng.randrange(max(1, x0 + 1), min(14, x1))
                row = y + rng.choice((2, 3, 4, 5))
                width = rng.randrange(1, min(4, x1 - x + 1))
                draw.line((x, row, x + width - 1, row), fill=rng.choice((shadow, mid, light)))
        joint = 7 if y else 15
        draw.point((joint, y + 1), fill=shaded)
        draw.point((joint, y + 5), fill=shaded)
        x = rng.randrange(2, 11)
        draw.line((x, y + 7, x + 2, y + 7), fill="#50585e")
        if y:
            draw.point((8, y + 1), fill=light)
    return image


def pocked_tile(seed, center):
    image = brick_tile(seed)
    draw = ImageDraw.Draw(image)
    x, y = center
    draw.line((x - 1, y + 1, x, y + 2, x + 1, y + 1), fill="#818990")
    draw.line((x - 1, y, x, y - 1, x + 2, y - 1), fill="#50585e")
    draw.line((x, y, x + 1, y), fill="#363e44")
    draw.point((x, y + 1), fill="#484f55")
    x = 11 if x < 8 else 4
    y = 11 if y < 8 else 3
    draw.point((x, y), fill="#4d565d")
    draw.point((x, y + 1), fill="#798289")
    return image


def patched_tile(seed, bounds):
    image = brick_tile(seed)
    draw = ImageDraw.Draw(image)
    x0, x1 = bounds
    draw.rectangle((x0, 0, x1, 6), fill="#737572")
    draw.line((x0, 0, x1, 0), fill="#858783")
    draw.line((x0, 6, x1, 6), fill="#616765")
    for seam in (value for value in (x0 - 1, x1 + 1) if 1 <= value <= 13):
        draw.line((seam, 0, seam, 6), fill="#4e565a")
        draw.point((seam, 4), fill="#5b646a")
    x = random.Random(seed).randint(x0 + 1, x1 - 3)
    draw.line((x, 2, x + 2, 2, x + 3, 3), fill="#81837b")
    draw.line((x - 1, 5, x + 1, 5), fill="#676e6b")
    return image


def arch_tiles():
    # Author the ring as a continuous profile, then sample the 16px model faces.
    # The model bevel rises 10 units in 10 horizontal units before the flat crown.
    facade = Image.new("RGB", (64, 32))
    for row in range(2):
        for column in range(4):
            facade.paste(brick_tile(930 + row * 4 + column), (column * 16, row * 16))
    draw = ImageDraw.Draw(facade)
    draw.polygon(((9, 31), (12, 26), (17, 21), (23, 17), (29, 14), (34, 14),
                  (40, 17), (46, 21), (51, 26), (54, 31), (47, 31), (37, 22),
                  (26, 22), (16, 31)), fill="#535c61")
    stones = (
        (((10, 31), (12, 27), (16, 30), (15, 31)), "#747b7c"),
        (((13, 26), (17, 22), (21, 26), (17, 29)), "#808688"),
        (((18, 21), (23, 18), (26, 22), (22, 25)), "#787f82"),
        (((24, 17), (28, 15), (29, 21), (27, 21)), "#82898a"),
    )
    for points, color in stones:
        draw.polygon(points, fill=color)
        draw.polygon([(63 - x, y) for x, y in points], fill=color)
    draw.polygon(((29, 14), (34, 14), (33, 21), (30, 21)), fill="#8d9391")
    draw.line((30, 14, 33, 14), fill="#a1a6a0")
    draw.line((30, 15, 30, 18), fill="#9ba09b")
    draw.line((32, 20, 33, 20), fill="#798281")
    for points in (((12, 28), (14, 29)), ((14, 26), (17, 23)),
                   ((19, 21), (22, 19)), ((25, 17), (27, 16))):
        draw.line(points, fill="#939a98")
        draw.line([(63 - x, y) for x, y in points], fill="#939a98")
    draw.line((16, 31, 26, 22, 37, 22, 47, 31), fill="#a0a39e")

    slope = Image.new("RGB", (16, 16), "#747b7e")
    root2 = math.sqrt(2)
    for v in range(8):
        for u in range(15):
            height = 7.125 - (v + 0.5)
            x = 16 + (u + 0.5 - height) / root2
            y = 32 - (u + 0.5 + height) / root2
            slope.putpixel((u, v), facade.getpixel((int(x), min(31, int(y)))))

    soffit = Image.new("RGB", (16, 16), "#737a7d")
    draw = ImageDraw.Draw(soffit)
    for y in (0, 8):
        draw.line((0, y, 15, y), fill="#81898b")
        draw.line((0, y + 7, 15, y + 7), fill="#60696d")
    draw.line((2, 3, 6, 3), fill="#7e8788")
    draw.line((9, 12, 13, 12), fill="#6a7276")
    return {
        SPRINGER: facade.crop((0, 16, 16, 32)),
        VOUSSOIR: facade.crop((16, 16, 32, 32)),
        KEYSTONE: facade.crop((16, 0, 32, 16)),
        VOUSSOIR + "_bevel": slope,
        VOUSSOIR + "_soffit": soffit,
    }


def gate_faces():
    """Draw both leaves before slicing them so bands and grain meet between panels."""
    iron = Image.new("RGB", (32, 48), "#3d4447")
    wood = Image.new("RGB", iron.size, "#514333")
    plate = ImageDraw.Draw(iron)
    rear = ImageDraw.Draw(wood)
    rng = random.Random(984)
    for start in (0, 16):
        for x0, x1, color in ((1, 5, "#454d50"), (6, 10, "#4a5253"), (11, 14, "#454c4d")):
            plate.rectangle((start + x0, 1, start + x1, 46), fill=color)
        for x in (1, 6, 11):
            plate.line((start + x, 2, start + x, 45), fill="#51595a")
        for offset, color in ((1, "#6d5640"), (6, "#775e45"), (11, "#69533f")):
            rear.rectangle((start + offset, 1, min(start + offset + 3, start + 14), 46), fill=color)
            for _ in range(8):
                x = start + offset + rng.randrange(3)
                y = rng.randrange(4, 42)
                rear.line((x, y, x, y + rng.randrange(2, 5)), fill=rng.choice(("#594636", "#836b50")))
        for _ in range(18):
            x, y = start + rng.randrange(2, 13), rng.randrange(3, 45)
            plate.line((x, y, x + rng.randrange(1, 3), y), fill=rng.choice(("#41494c", "#525b5c", "#565c59")))

        for y in (1, 14, 30, 45):
            plate.line((start + 1, y, start + 14, y), fill="#5a6363")
            plate.line((start + 1, y + 1, start + 14, y + 1), fill="#454c4d")
            plate.line((start + 1, y + 2, start + 14, y + 2), fill="#343b3c")
            for x in (3, 7, 11):
                # Each boss is exactly two copper-colored pixels.
                plate.point((start + x, y + 1), fill="#ae835a")
                plate.point((start + x, y + 2), fill="#836244")
        plate.line((start + 1, 0, start + 14, 0), fill="#646c6b")
        plate.line((start + 1, 47, start + 14, 47), fill="#303738")

    for x in (0, 15, 16, 31):
        plate.line((x, 0, x, 47), fill="#313739")
        rear.line((x, 0, x, 47), fill="#40362c")
    for y in (5, 23, 41):
        rear.rectangle((1, y, 14, y + 2), fill="#685039")
        rear.rectangle((17, y, 30, y + 2), fill="#685039")
        for x0 in (1, 17):
            rear.line((x0, y, x0 + 13, y), fill="#947151")
            rear.line((x0, y + 3, x0 + 13, y + 3), fill="#514032")
            rear.point([(x0 + 1, y + 1), (x0 + 12, y + 1)], fill="#383d3b")
    for x in (11, 20):
        plate.rectangle((x - 2, 20, x + 2, 25), fill="#363c3d")
        plate.line((x - 1, 22, x + 1, 22), fill="#815f45")
        plate.line(((x - 1, 24), (x + 1, 24), (x + 2, 25), (x + 2, 27),
                    (x + 1, 28), (x - 1, 28), (x - 2, 27), (x - 2, 25), (x - 1, 24)),
                   fill="#a67d54")
        plate.line((x - 1, 24, x + 1, 24), fill="#ba9367")
        plate.line((x - 1, 28, x + 1, 28), fill="#6f533c")

    edge = Image.new("RGB", (16, 16), "#554636")
    draw = ImageDraw.Draw(edge)
    draw.rectangle((0, 0, 1, 15), fill="#424849")
    draw.rectangle((14, 0, 15, 15), fill="#393f40")
    for x in (4, 10):
        draw.line((x, 2, x, 13), fill="#695541")
    return iron, wood, edge


def gate_icon(front, col):
    icon = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(icon)
    draw.rectangle((3, 2, 13, 14), fill="#2d3334")
    icon.paste(front.resize((10, 12), NEAREST), (3, 2))
    hinge = 2 if col == 0 else 13
    draw.line((hinge, 4, hinge, 5), fill="#5a6262")
    draw.line((hinge, 10, hinge, 11), fill="#5a6262")
    return icon


def cuboid(start, end, texture, **overrides):
    faces = {direction: {"texture": "#" + texture} for direction in FACES}
    faces.update(overrides)
    return {"from": list(start), "to": list(end), "faces": faces}


def surface(texture, uv):
    return {"texture": "#" + texture, "uv": uv}


def block_model(textures, *elements):
    return {"parent": "minecraft:block/block",
            "textures": {"particle": "#" + next(iter(textures)),
                         **{key: block_ref(value) for key, value in textures.items()}},
            "elements": list(elements)}


def paired_faces(texture, width=16, height=16):
    # Match local world x on both faces so rotating a piece 180 degrees mirrors the arch.
    return {"south": surface(texture, [0, 0, width, height]),
            "north": surface(texture, [width, 0, 0, height])}


def masonry_specs(tiles, vanilla):
    for name, zh, en, images in (
        (BRICKS, "大城砖", "Large City Brick", [brick_tile(142 + i) for i in range(4)]),
        (POCKED, "大城砖（弹孔）", "Pocked City Brick", [
            pocked_tile(243 + i, center) for i, center in enumerate(((4, 4), (11, 4), (3, 11), (12, 11)))
        ]),
        (PATCHED, "大城砖（风化补砖）", "Patched City Brick", [
            patched_tile(344 + i, bounds) for i, bounds in enumerate(((0, 14), (0, 5), (9, 14), (0, 8)))
        ]),
    ):
        keys = (name, *(f"{name}_{i}" for i in range(2, 5)))
        tiles.update(zip(keys, images))
        models = {key: {"parent": "minecraft:block/cube_all", "textures": {"all": block_ref(key)}} for key in keys}
        yield BlockSpec(name, zh, en, {"variants": {"": [variant(key) for key in keys]}}, models, keys, name)

    # Use the 26.3 client files as the exact source for shape parents, properties and rotations.
    for name, base, zh, en, suffixes, item_suffix in (
        (STAIRS, "stone_brick_stairs", "大城砖楼梯", "City Brick Stairs", ("", "_inner", "_outer"), ""),
        (SLAB, "stone_brick_slab", "大城砖台阶", "City Brick Slab", ("", "_top"), ""),
        (WALL, "stone_brick_wall", "大城砖墙", "City Brick Wall",
         ("_post", "_side", "_side_tall", "_inventory"), "_inventory"),
    ):
        models = {}
        for suffix in suffixes:
            template = vanilla.model(base + suffix)
            models[name + suffix] = {**template, "textures": dict.fromkeys(template["textures"], block_ref(BRICKS))}
        raw = vanilla.read(f"blockstates/{base}.json").decode("utf-8")
        state = json.loads(raw.replace("minecraft:block/stone_bricks", block_ref(BRICKS))
                          .replace("minecraft:block/" + base, block_ref(name)))
        yield BlockSpec(name, zh, en, state, models, (BRICKS,), name + item_suffix)


def architectural_specs(tiles):
    # Face south for the left side of the arch from its frontage, north for the right.
    # From bottom to top: closed gate (3 rows), springer / voussoir / voussoir / springer,
    # then the two mirrored keystone blocks directly over the voussoirs.
    cap = VOUSSOIR + "_soffit"
    tiles.update(arch_tiles())
    merlon = block_model({"brick": BRICKS, "cap": cap},
                         cuboid((0, 0, 2), (16, 8, 14), "brick"),
                         cuboid((3, 8, 3), (13, 14, 13), "brick"),
                         cuboid((2, 14, 2), (14, 16, 14), "brick",
                                 up={"texture": "#cap"}))
    yield BlockSpec(MERLON, "垛口", "City Wall Merlon", directional(MERLON), {MERLON: merlon}, (BRICKS,), MERLON)

    bevel = cuboid((0, 0, 0.1), (14.1875, 7.125, 15.9), "soffit",
                    **paired_faces("bevel", 14.1875, 7.125))
    bevel["rotation"] = {"origin": [0, 0, 8], "axis": "z", "angle": 45, "rescale": False}
    voussoir = block_model({"brick": BRICKS, "front": VOUSSOIR,
                            "bevel": VOUSSOIR + "_bevel", "soffit": cap},
                           cuboid((0, 10, 0), (16, 16, 16), "brick",
                                   south=surface("front", [0, 0, 16, 6]),
                                   north=surface("front", [16, 0, 0, 6]),
                                   down={"texture": "#soffit"}), bevel)
    for name, zh, en in ((SPRINGER, "拱券石（拱脚）", "Arch Springer"),
                         (VOUSSOIR, "拱券石（拱身）", "Arch Voussoir"),
                         (KEYSTONE, "拱券石（拱心）", "Arch Keystone")):
        model = voussoir if name == VOUSSOIR else block_model(
            {"brick": BRICKS, "front": name}, cuboid((0, 0, 0), (16, 16, 16), "brick", **paired_faces("front"))
        )
        yield BlockSpec(name, zh, en, directional(name), {name: model}, (name,), name)


def gate_specs(tiles):
    front, rear, edge = gate_faces()
    tiles[GATE + "_edge"] = edge
    for row, (level, zh_level) in enumerate((("upper", "上"), ("middle", "中"), ("lower", "下"))):
        for col, (side, zh_side) in enumerate((("left", "左"), ("right", "右"))):
            name = f"{GATE}_{level}_{side}"
            back = name + "_rear"
            crop = (col * 16, row * 16, (col + 1) * 16, (row + 1) * 16)
            tiles[name] = front.crop(crop)
            tiles[back] = rear.crop(crop).transpose(FLIP)
            model = block_model({"front": name, "rear": back, "edge": GATE + "_edge"},
                                cuboid((0, 0, 6), (16, 16, 10), "edge",
                                       south=surface("front", [0, 0, 16, 16]),
                                       north=surface("rear", [0, 0, 16, 16]),
                                       west=surface("edge", [0, 0, 16, 16]),
                                       east=surface("edge", [0, 0, 16, 16]),
                                       up=surface("edge", [0, 0, 16, 16]),
                                       down=surface("edge", [0, 0, 16, 16])))
            yield BlockSpec(name, f"包铁城门板（{zh_side}{zh_level}）",
                            f"Iron-Clad Gate ({level.title()} {side.title()})",
                            directional(name), {name: model}, (name,), name, gate_icon(tiles[name], col))


class Vanilla:
    def __init__(self, archive):
        self.archive = archive

    def read(self, path):
        return self.archive.read("assets/minecraft/" + path)

    @lru_cache(maxsize=None)
    def model(self, name):
        return json.loads(self.read(f"models/{name if '/' in name else 'block/' + name}.json"))

    @lru_cache(maxsize=None)
    def texture(self, name):
        return Image.open(io.BytesIO(self.read(f"textures/{name}.png"))).convert("RGBA")


def write_assets(specs, tiles):
    for name, tile in tiles.items():
        path = ASSETS / f"textures/block/{name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        tile.save(path)
    for spec in specs:
        name = spec.name
        for model_id, model in spec.models.items():
            put_json(ASSETS / f"models/block/{model_id}.json", model)
        put_json(ASSETS / f"blockstates/{name}.json", spec.state)
        item = {"parent": block_ref(spec.item_model)}
        if spec.icon is not None:
            path = ASSETS / f"textures/item/{name}.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            spec.icon.save(path)
            item = {"parent": "minecraft:item/generated", "textures": {"layer0": f"beatjap:item/{name}"}}
        put_json(ASSETS / f"models/item/{name}.json", item)
        put_json(ASSETS / f"items/{name}.json", {"model": {"type": "minecraft:model", "model": f"beatjap:item/{name}"}})
    put_json(MOD.parent / "_lang_fragment.json", {
        "zh_cn": {f"block.beatjap.{spec.name}": spec.zh for spec in specs},
        "en_us": {f"block.beatjap.{spec.name}": spec.en for spec in specs},
    })


NORMALS = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0),
           "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}
LIGHT = {"up": 1, "south": 0.92, "north": 0.86, "east": 0.77, "west": 0.77, "down": 0.65}


def world_uv(direction, point):
    x, y, z = point
    if direction == "up":
        return x, z
    if direction == "down":
        return x, 16 - z
    u = {"north": 16 - x, "south": x, "east": 16 - z, "west": z}[direction]
    return u, 16 - y


class PreviewRenderer:
    def __init__(self, specs, tiles, vanilla):
        self.models = {block_ref(name): model for spec in specs for name, model in spec.models.items()}
        self.tiles = {block_ref(name): tile.convert("RGBA") for name, tile in tiles.items()}
        self.vanilla = vanilla

    @lru_cache(maxsize=None)
    def model(self, reference):
        namespace, _, name = reference.partition(":")
        if namespace == "beatjap":
            model = self.models[reference]
        else:
            model = self.vanilla.model(name if name else namespace)
        parent = model.get("parent")
        if not parent or parent in ("block/block", "minecraft:block/block"):
            return model
        base = self.model(parent)
        return {**base, **model, "textures": {**base.get("textures", {}), **model.get("textures", {})}}

    def texture(self, reference):
        if reference in self.tiles:
            return self.tiles[reference]
        return self.vanilla.texture(reference.removeprefix("minecraft:"))

    def quads(self, state):
        model = self.model(state["model"])
        rotations = tuple({"axis": axis, "origin": (8, 8, 8), "angle": -state[axis]}
                          for axis in ("x", "y") if state.get(axis))
        for element in model["elements"]:
            vertices = face_vertices(element)
            for direction, face in element["faces"].items():
                points = vertices[direction]
                uv = face.get("uv") or (*world_uv(direction, points[0]),
                                         world_uv(direction, points[1])[0], world_uv(direction, points[2])[1])
                normal = NORMALS[direction]
                rotation = element.get("rotation")
                if rotation:
                    points = tuple(rotate(point, rotation) for point in points)
                    normal = rotate(normal, {**rotation, "origin": (0, 0, 0)})
                for rotation in rotations:
                    points = tuple(rotate(point, rotation) for point in points)
                    normal = rotate(normal, {**rotation, "origin": (0, 0, 0)})
                world_face = max(NORMALS, key=lambda key: sum(a * b for a, b in zip(normal, NORMALS[key])))
                if rotations and state.get("uvlock"):
                    # Vanilla shape templates use world-aligned UVs on these rotated faces.
                    a, b, c = points
                    d = tuple(y + z - x for x, y, z in zip(a, b, c))
                    corners = sorted((tuple(round(value, 6) for value in world_uv(world_face, point)), point)
                                     for point in (a, b, c, d))
                    low, high = corners[0][0], corners[3][0]
                    points = (corners[0][1], corners[2][1], corners[1][1])
                    uv = (*low, *high)
                reference = face["texture"]
                while reference.startswith("#"):
                    reference = model["textures"][reference[1:]]
                yield points, self.texture(reference), uv, LIGHT[world_face]

    def render(self, instances, size, *, yaw=45, elevation=30, scale=None, origin=None, margin=12):
        turn, tilt = math.radians(yaw), math.radians(elevation)
        yaw_cos, yaw_sin = math.cos(turn), math.sin(turn)
        tilt_cos, tilt_sin = math.cos(tilt), math.sin(tilt)

        def project(point, offset, model_scale):
            x, y, z = (a * model_scale + b for a, b in zip(point, offset))
            distance = x * yaw_sin + z * yaw_cos
            return x * yaw_cos - z * yaw_sin, distance * tilt_sin - y * tilt_cos, distance * tilt_cos + y * tilt_sin

        surfaces = []
        for state, offset, model_scale in instances:
            for points, tile, uv, light in self.quads(state):
                projected = [project(point, offset, model_scale) for point in points]
                surfaces.append((projected, tile, uv, light))

        width, height = size
        if origin is None:
            bounds = [[], []]
            for ((x0, y0, _), (x1, y1, _), (x2, y2, _)), _, _, _ in surfaces:
                bounds[0].extend((x0, x1, x2, x1 + x2 - x0))
                bounds[1].extend((y0, y1, y2, y1 + y2 - y0))
            left, right = min(bounds[0]), max(bounds[0])
            top, bottom = min(bounds[1]), max(bounds[1])
            scale = scale or min((width - 2 * margin) / (right - left), (height - 2 * margin) / (bottom - top))
            origin = ((width - scale * (left + right)) / 2, (height - scale * (top + bottom)) / 2)

        image = Image.new("RGBA", size)
        depths = [[-math.inf] * width for _ in range(height)]
        for points, tile, uv, light in surfaces:
            paint_face(image, depths, [(origin[0] + x * scale, origin[1] + y * scale, depth)
                                       for x, y, depth in points], tile, uv, light)
        return image


PAPER = "#e9e6dd"
INK = "#303936"
SECONDARY = "#596563"
CARD = "#f5f2e9"
SCENE_SKY = "#cbd5d1"


@lru_cache(maxsize=None)
def font(size):
    return ImageFont.load_default(size=size)


def label(draw, xy, text, size=17, fill=INK, **options):
    draw.text(xy, text, font=font(size), fill=fill, **options)


def paste(sheet, image, position):
    sheet.paste(image, position, image.getchannel("A"))


def tiled_preview(names, tiles, seed, scale=3):
    rng = random.Random(seed)
    grid = Image.new("RGB", (48, 48))
    order = [rng.randrange(len(names)) for _ in range(9)]
    for index, texture_index in enumerate(order):
        grid.paste(tiles[names[texture_index]], (index % 3 * 16, index // 3 * 16))
    return grid.resize((48 * scale, 48 * scale), NEAREST)


def asset_preview(specs, tiles, renderer):
    sheet = Image.new("RGB", (1320, 1115), PAPER)
    draw = ImageDraw.Draw(sheet)
    label(draw, (24, 15), "T1  /  City Wall & Gate", 31)
    label(draw, (26, 58), "3 x 3 face tiling     /     45-degree block view     /     16-pixel inventory icon", 16, SECONDARY)
    for index, spec in enumerate(specs):
        x, y = 24 + index % 4 * 320, 88 + index // 4 * 206
        draw.rectangle((x, y, x + 310, y + 194), fill=CARD)
        sheet.paste(tiled_preview(spec.preview_tiles, tiles, 682 + index), (x + 10, y + 10))
        paste(sheet, renderer.render([(variant(spec.item_model), (0, 0, 0), 1)], (147, 114)), (x + 157, y + 8))
        icon = spec.icon if spec.icon is not None else renderer.render(
            [(variant(spec.item_model), (0, 0, 0), 1)], (16, 16), margin=1)
        draw.rectangle((x + 207, y + 117, x + 255, y + 164), fill="#d9dbd1", outline="#c4c9be")
        paste(sheet, icon.resize((48, 48), NEAREST), (x + 207, y + 117))
        label(draw, (x + 10, y + 167), spec.en, 17)

    states = {spec.name: spec.state for spec in specs}
    y = 923
    groups = (
        ("Stairs", [states[STAIRS]["variants"][f"facing={side},half=bottom,shape=straight"]
                    for side in ("north", "east", "south", "west")]),
        ("Slab", [variant(SLAB, y=YAW[side], uvlock=True) for side in ("north", "east", "south", "west")]),
        ("Shape details", [states[STAIRS]["variants"][f"facing=east,half={half},shape={shape}"]
                           for half, shape in (("bottom", "inner_right"), ("bottom", "outer_right"),
                                               ("top", "straight"))]
         + [states[SLAB]["variants"]["type=top"]]),
    )
    for index, (title, states) in enumerate(groups):
        x = 24 + 427 * index
        draw.rectangle((x, y, x + 415, y + 166), fill=CARD)
        label(draw, (x + 11, y + 11), title, 18)
        labels = ("N", "E", "S", "W") if index < 2 else ("Inner", "Outer", "Top stair", "Top slab")
        for column, (state, caption) in enumerate(zip(states, labels)):
            x0 = x + 10 + 101 * column
            # A common unit scale and vertical anchor make slab halves comparable.
            image = renderer.render([(state, (0, 0, 0), 1)], (96, 100),
                                    scale=3.55, origin=(48, 55))
            paste(sheet, image, (x0, y + 37))
            label(draw, (x0 + 48, y + 137), caption, 15, SECONDARY, anchor="mt")
    sheet.save(PREVIEW / "gap_t1.png")


def scene_instance(state, x, y, z, scale=1):
    return state, (16 * x, 16 * y, 16 * z), scale


def vanilla_state(name):
    return {"model": "minecraft:block/" + name}


def scene_grass(renderer):
    vanilla = renderer.vanilla
    to_grass = lambda tile: ImageChops.multiply(tile, Image.new("RGBA", tile.size, "#91bd59"))
    top = to_grass(vanilla.texture("block/grass_block_top"))
    side = Image.alpha_composite(vanilla.texture("block/grass_block_side"),
                                 to_grass(vanilla.texture("block/grass_block_side_overlay")))
    renderer.tiles.update({block_ref("preview_grass_top"): top, block_ref("preview_grass_side"): side})
    name = "city_wall_preview_grass"
    renderer.models[block_ref(name)] = {
        "parent": "minecraft:block/cube_bottom_top",
        "textures": {"top": block_ref("preview_grass_top"), "side": block_ref("preview_grass_side"),
                     "bottom": "minecraft:block/dirt"},
    }
    return variant(name)


def scene_steve(renderer):
    skin = renderer.vanilla.texture("entity/player/wide/steve")
    textures = {}
    parts = []
    for name, start, size, atlas in (
        ("head", (4, 24, 4), (8, 8, 8), (0, 0)),
        ("body", (4, 12, 6), (8, 12, 4), (16, 16)),
        ("right_arm", (0, 12, 6), (4, 12, 4), (40, 16)),
        ("left_arm", (12, 12, 6), (4, 12, 4), (32, 48)),
        ("right_leg", (4, 0, 6), (4, 12, 4), (0, 16)),
        ("left_leg", (8, 0, 6), (4, 12, 4), (16, 48)),
    ):
        u, v = atlas
        w, h, d = size
        side = v + d
        patches = {
            "south": (u + d, side, w, h), "north": (u + 2 * d + w, side, w, h),
            "west": (u, side, d, h), "east": (u + d + w, side, d, h),
            "up": (u + d, v, w, d), "down": (u + d + w, v, w, d),
        }
        faces = {}
        for direction, (x, y, width, height) in patches.items():
            key = f"preview_steve_{name}_{direction}"
            renderer.tiles[block_ref(key)] = skin.crop((x, y, x + width, y + height)).resize((16, 16), NEAREST)
            textures[key] = key
            faces[direction] = surface(key, [0, 0, 16, 16])
        parts.append({"from": start, "to": tuple(a + b for a, b in zip(start, size)), "faces": faces})
    renderer.models[block_ref("preview_steve")] = block_model(textures, *parts)
    return variant("preview_steve")


def arch_state(name, right):
    return variant(name, y=180) if right else variant(name)


def gate_leaves(left, depth):
    return [scene_instance(variant(f"{GATE}_{level}_{side}"), left + column, y, depth)
            for column, side in enumerate(("left", "right"))
            for y, level in enumerate(("lower", "middle", "upper"))]


def gate_opening(*, left, depth, closed, lintel=False):
    parts = gate_leaves(left, depth) if closed else []
    for column, side in enumerate(("left", "right")):
        x = left + column
        right = side == "right"
        shoulder = variant(BRICKS) if lintel else arch_state(VOUSSOIR, right)
        parts.append(scene_instance(shoulder, x, 3, depth))
        if lintel:
            parts.append(scene_instance(variant(SLAB + "_top"), x, 2, depth))
        parts.append(scene_instance(arch_state(KEYSTONE, right), x, 4, depth))
        foot_x = left + 2 if right else left - 1
        parts.append(scene_instance(arch_state(SPRINGER, right), foot_x, 3, depth))
    return parts


def example_wall(renderer):
    instances = []
    grass = scene_grass(renderer)
    rng = random.Random(658)

    for x in range(-1, 13):
        for z in range(-3, 7):
            if x in (5, 6) or (z >= 3 and x in (4, 7)):
                material = vanilla_state(rng.choices(("stone_bricks", "cobblestone", "smooth_stone"), (6, 3, 1))[0])
            elif (x, z) in ((4, 2), (7, 3), (3, 5), (8, 5), (-1, 1), (11, 4)):
                material = vanilla_state("dirt")
            else:
                material = grass
            instances.append(scene_instance(material, x, -1, z))

    blemishes = {(1, 2): POCKED, (2, 2): POCKED + "_2", (2, 1): POCKED + "_3",
                 (3, 1): PATCHED, (8, 0): PATCHED + "_3", (10, 1): PATCHED + "_4"}
    for depth in (-2, -1, 0):
        instances.extend(gate_opening(left=5, depth=depth, closed=depth == 0, lintel=depth == -1))
        for x in range(12):
            crown = 5 if 4 <= x <= 7 else 4
            for y in range(crown):
                if x in (5, 6) or (y == 3 and x in (4, 7)):
                    continue
                model = BRICKS + rng.choice(("", "_2", "_3", "_4"))
                if depth == 0:
                    model = blemishes.get((x, y), model)
                instances.append(scene_instance(variant(model), x, y, depth))
            if depth in (-2, 0):
                instances.append(scene_instance(variant(MERLON), x, crown, depth))

    # Vanilla blocks share the ground plane with the new block set and the 1.875-block Steve model.
    instances.extend((scene_instance(vanilla_state("spruce_planks"), 1, 0, 2),
                      scene_instance(vanilla_state("stone_bricks"), 10, 0, 2),
                      scene_instance(vanilla_state("bricks"), 11, 0, 2),
                      scene_instance(scene_steve(renderer), 7.9, 0, 2.2, 0.9375)))
    return instances


def scene_preview(renderer):
    sheet = Image.new("RGB", (1320, 748), PAPER)
    draw = ImageDraw.Draw(sheet)
    label(draw, (24, 16), "T1  /  County Gate", 32)
    label(draw, (26, 60), "Minecraft 26.3  /  Wall segment with a recessed 2 x 3 iron-clad gate", 17, SECONDARY)

    draw.rectangle((24, 99, 1004, 716), fill=SCENE_SKY)
    image = renderer.render(example_wall(renderer), (981, 617), yaw=19, elevation=22, margin=16)
    paste(sheet, image, (24, 99))

    draw.rectangle((1018, 99, 1296, 513), fill=CARD)
    label(draw, (1034, 112), "Gate assembly", 20)
    opening = gate_opening(left=1, depth=0, closed=False)
    for x in (0, 3):
        for y in (0, 1, 2, 4):
            opening.append(scene_instance(variant(BRICKS), x, y, 0))
    detail = renderer.render(opening, (259, 227), yaw=11, elevation=6, margin=10)
    paste(sheet, detail, (1028, 145))
    label(draw, (1148, 374), "Arch with the gate removed", 15, SECONDARY, anchor="mt")
    leaves = gate_leaves(0, 0)
    for idx, (yaw, caption) in enumerate(((12, "Iron face"), (168, "Timber back"))):
        sprite = renderer.render(leaves, (110, 93), yaw=yaw, elevation=3, margin=4)
        paste(sheet, sprite, (1042 + 114 * idx, 391))
        label(draw, (1097 + 114 * idx, 485), caption, 14, SECONDARY, anchor="mt")

    draw.rectangle((1018, 526, 1296, 716), fill=CARD)
    label(draw, (1034, 539), "Vanilla comparison", 20)
    for idx, (name, caption) in enumerate((("stone_bricks", "Stone bricks"), ("bricks", "Bricks"),
                                          ("spruce_planks", "Spruce"))):
        sprite = renderer.render([(vanilla_state(name), (0, 0, 0), 1)], (77, 84), margin=5)
        paste(sheet, sprite, (1034 + 85 * idx, 573))
        label(draw, (1072 + 85 * idx, 660), caption, 13, SECONDARY, anchor="mt")
    label(draw, (1034, 690), "Steve  /  Wide texture from client JAR", 13, SECONDARY)
    sheet.save(PREVIEW / "gap_t1_scene.png")


def main(jar):
    with ZipFile(jar) as archive:
        vanilla = Vanilla(archive)
        tiles = {}
        specs = [*masonry_specs(tiles, vanilla), *architectural_specs(tiles), *gate_specs(tiles)]
        write_assets(specs, tiles)
        PREVIEW.mkdir(parents=True, exist_ok=True)
        renderer = PreviewRenderer(specs, tiles, vanilla)
        asset_preview(specs, tiles, renderer)
        scene_preview(renderer)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT, help="Minecraft 26.3 client JAR (defaults to the NeoForm cache).")
    main(parser.parse_args().client_jar)
