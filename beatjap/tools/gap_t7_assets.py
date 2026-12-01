"""Generate T7 regional building blocks, inventory sprites, and comparison sheets."""

import argparse
import io
import json
import math
import random
import runpy
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageColor, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parent
ASSETS = MOD / "src/main/resources/assets/beatjap"
PREVIEW = ROOT / "_preview"
CLIENT_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"

# Loading by filename also works with Python's isolated mode.
FORTIFICATION = runpy.run_path(str(Path(__file__).with_name("fortification_assets.py")))
put_json = FORTIFICATION["put_json"]
face_vertices = FORTIFICATION["face_vertices"]
paint_face = FORTIFICATION["paint_face"]
rotate = FORTIFICATION["rotate"]

SIDES = ("north", "east", "south", "west")
FACES = (*SIDES, "up", "down")
YAW = dict(zip(SIDES, (0, 90, 180, 270)))
LIGHT = dict(zip(FACES, (0.80, 0.72, 0.86, 0.73, 1.0, 0.57)))
BG, PANEL, INK, MUTED = "#232923", "#303831", "#f0e9d8", "#bac6b8"
NEAREST = Image.Resampling.NEAREST

COLUMN = "t7_arcade_brick_column"
EAVES = "t7_arcade_eaves"
RAIL = "t7_arcade_wooden_railing"
GABLE = "t7_horse_head_gable"
COPING = "t7_dark_tile_coping"
WINDOW = "t7_ice_crackle_window"
CHIMNEY = "t7_ground_set_chimney"


def tile(color):
    return Image.new("RGBA", (16, 16), color)


def masonry(seed, mortar, beds, tones):
    """Four courses with staggered joints and restrained, clustered brick wear."""
    rng = random.Random(seed)
    image = tile(mortar)
    tones = [tuple(ImageColor.getcolor(color, "RGBA") for color in ramp) for ramp in tones]
    for course, offset in enumerate((1, 5, 0, 4)):
        y = 4 * course
        for brick in range(2):
            base, light, dark = tones[beds[2 * course + brick]]
            joint = offset + 8 * brick
            for step in range(1, 8):
                x = (joint + step) % 16
                image.putpixel((x, y), light if step < 6 else base)
                image.putpixel((x, y + 1), base)
                image.putpixel((x, y + 2), dark if 2 <= step <= 6 else base)
            mark = rng.randrange(2, 6)
            for step in (mark, mark + 1):
                image.putpixel(((joint + step) % 16, y + 1), light if brick else dark)
    return image


def washed_stone():
    image = tile("#c8bda4")
    draw = ImageDraw.Draw(image)
    for color, mark in (
        ("#d1c7af", (2, 2, 7, 3)), ("#d1c7af", (12, 9, 15, 10)),
        ("#d1c7af", (0, 9, 1, 10)), ("#d1c7af", (5, 13, 10, 14)),
        ("#bfb39a", (11, 4, 14, 5)), ("#bfb39a", (3, 8, 5, 9)),
        ("#bfb39a", (10, 12, 12, 12)), ("#bfb39a", (7, 5, 9, 5)),
    ):
        draw.rectangle(mark, fill=color)
    return image


def eaves_fascia():
    image = washed_stone()
    draw = ImageDraw.Draw(image)
    for row, color in ((0, "#e0d5ba"), (2, "#918975"), (3, "#d6caaf"),
                       (6, "#b4a68e"), (7, "#a0947f")):
        draw.line((0, row, 15, row), fill=color)
    return image


def woodgrain(vertical=False):
    image = tile("#785636")
    draw = ImageDraw.Draw(image)
    for color, strokes in (
        ("#563b29", ((0, 1, 2), (7, 4, 4), (2, 7, 5), (13, 11, 5), (7, 14, 5))),
        ("#69492f", ((9, 0, 5), (10, 3, 7), (0, 5, 7), (4, 10, 5), (11, 13, 5))),
        ("#916c45", ((3, 2, 5), (13, 6, 5), (8, 8, 6), (0, 12, 5), (2, 15, 5))),
    ):
        for x, y, length in strokes:
            for step in range(length):
                draw.point(((x + step) % 16, y), fill=color)
    return image.transpose(Image.Transpose.ROTATE_90) if vertical else image


def coping_tiles():
    top = tile("#363b3b")
    draw = ImageDraw.Draw(top)
    for row, joint in enumerate((0, 4, 0, 4)):
        y = 4 * row
        for start in (joint, joint + 8):
            for step in range(1, 8):
                x = (start + step) % 16
                draw.point((x, y), fill="#535a58")
                draw.point((x, y + 1), fill="#494f4c")
                draw.point((x, y + 2), fill="#414744")
            draw.point(((start + 1) % 16, y + 2), fill="#363b3b")
    side = tile("#343938")
    draw = ImageDraw.Draw(side)
    for y in (0, 8):
        draw.rectangle((0, y + 1, 15, y + 4), fill="#474e4b")
        draw.line((0, y + 5, 15, y + 5), fill="#565c56")
        draw.line((0, y + 6, 15, y + 6), fill="#292d2d")
        for x in range(0, 16, 4):
            draw.line((x + 1, y + 1, x + 2, y + 1), fill="#6a7067")
            draw.line((x, y + 2, x, y + 4), fill="#323836")
            draw.point((x + 1, y + 3), fill="#58615b")
    return top, side


def ice_lattice(alternate=False):
    image = tile((0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 15, 15), outline="#503a2b", width=2)
    draw.rectangle((1, 1, 14, 14), outline="#896747")
    draw.line((1, 14, 14, 14, 14, 1), fill="#654a34")

    # Junctions meet in threes, with uneven angles and cell sizes.
    loose = (
        ((5, 1), (7, 5), (5, 9), (7, 13), (6, 14)),
        ((1, 5), (4, 6), (7, 5), (10, 6), (14, 4)),
        ((10, 6), (11, 9), (14, 11)),
        ((1, 11), (5, 9)), ((7, 13), (9, 11), (11, 9)),
        ((9, 11), (11, 14)),
    )
    tall = (
        ((9, 1), (7, 4), (9, 8), (7, 12), (8, 14)),
        ((1, 4), (4, 5), (7, 4)), ((9, 8), (12, 6), (14, 7)),
        ((1, 10), (4, 9), (7, 12), (11, 11), (14, 12)),
        ((4, 9), (4, 5)), ((12, 6), (13, 1)),
    )
    for points in (tall if alternate else loose):
        draw.line(points, fill="#8e6746")
    joints = ((4, 5), (7, 4), (9, 8), (7, 12)) if alternate else ((7, 5), (5, 9), (11, 9), (7, 13))
    draw.point(joints, fill="#a17c53")
    draw.line((2, 0, 6, 0), fill="#694b33")
    draw.line((10, 15, 13, 15), fill="#6a4d34")
    return image


def texture_ref(name):
    return f"beatjap:block/{name}"


def variant(name, **rotation):
    return {"model": texture_ref(name), **rotation}


def box(start, end, material, overrides=None, faces=FACES):
    materials = dict.fromkeys(faces, material)
    materials.update(overrides or {})
    return {
        "from": start, "to": end,
        "faces": {direction: {"texture": f"#{slot}"} for direction, slot in materials.items()},
    }


def model(materials, elements, **options):
    return {
        "parent": "minecraft:block/block",
        "textures": {"particle": "#" + next(iter(materials)), **materials},
        **options, "elements": elements,
    }


def facing_states(name, alternate=""):
    return {"variants": {
        f"facing={direction}": model_choice(name, alternate, **({"y": yaw} if yaw else {}))
        for direction, yaw in YAW.items()
    }}


def model_choice(name, alternate, **rotation):
    first = variant(name, **rotation)
    return [first, variant(alternate, **rotation)] if alternate else first


def state_from_jar(vanilla, name, model_names):
    states = vanilla.json(f"blockstates/{name}.json")
    return {"variants": {
        key: {**value, "model": texture_ref(model_names[value["model"].split("/")[-1]])}
        for key, value in states["variants"].items()
    }}


@dataclass
class BlockSpec:
    name: str
    zh: str
    en: str
    state: dict
    models: dict
    tiles: dict
    swatch: str
    icon_model: str = ""
    alternate_swatch: str = ""


def column_spec():
    tones = (
        ("#986052", "#a56b59", "#8d5649"),
        ("#a26452", "#aa6e58", "#95584a"),
        ("#985d4b", "#a46954", "#8c5447"),
    )
    names = (COLUMN + "_brick", COLUMN + "_brick_alt")
    tiles = {
        names[0]: masonry(70201, "#968777", (1, 0, 2, 1, 0, 1, 1, 2), tones),
        names[1]: masonry(70208, "#968777", (1, 2, 2, 0, 0, 2, 1, 0), tones),
    }
    models = {model_id: model({"brick": texture_ref(name)}, [box((2, 0, 2), (14, 16, 14), "brick")])
              for model_id, name in zip((COLUMN, COLUMN + "_alt"), names)}
    return BlockSpec(COLUMN, "华南骑楼砖柱", "Arcade brick column",
                     {"variants": {"": model_choice(COLUMN, COLUMN + "_alt")}}, models, tiles,
                     texture_ref(names[0]), alternate_swatch=texture_ref(names[1]))


def eaves_spec():
    blocks = model(
        {"fascia": texture_ref(EAVES + "_fascia"), "stone": texture_ref(EAVES + "_stone")},
        [
            box((0, 0, 3), (16, 10, 14), "fascia", dict.fromkeys(("up", "down"), "stone")),
            box((0, 10, 2), (16, 13, 15), "fascia", dict.fromkeys(("up", "down"), "stone")),
            box((0, 13, 1), (16, 16, 16), "fascia", dict.fromkeys(("up", "down"), "stone")),
        ],
    )
    tiles = {EAVES + "_fascia": eaves_fascia(), EAVES + "_stone": washed_stone()}
    return BlockSpec(EAVES, "华南骑楼廊檐", "Arcade eaves", facing_states(EAVES),
                     {EAVES: blocks}, tiles, texture_ref(EAVES + "_fascia"))


def rail_spec():
    block = model(
        {"rail": texture_ref(RAIL + "_rails"), "post": texture_ref(RAIL + "_balusters")},
        [
            box((0, 0, 6), (16, 2, 10), "rail"),
            box((0, 10, 5), (16, 13, 11), "rail"),
            *[box((x, 2, 7), (x + 2, 10, 9), "post") for x in (2, 7, 12)],
        ],
    )
    tiles = {RAIL + "_rails": woodgrain(), RAIL + "_balusters": woodgrain(vertical=True)}
    return BlockSpec(RAIL, "华南骑楼二楼木栏", "Arcade wooden railing", facing_states(RAIL),
                     {RAIL: block}, tiles, texture_ref(RAIL + "_rails"))


def gable_spec(vanilla):
    parents = {"": "stairs", "_inner": "inner_stairs", "_outer": "outer_stairs"}
    plaster = texture_ref("farm_limewash")
    tile_cover = texture_ref("farm_roof_gray_tile_cover")
    models = {
        GABLE + suffix: {
            "parent": f"minecraft:block/{parent}",
            "textures": {"bottom": plaster, "side": plaster, "top": tile_cover},
        }
        for suffix, parent in parents.items()
    }
    names = {"brick_stairs" + suffix: GABLE + suffix for suffix in parents}
    return BlockSpec(GABLE, "江南马头墙阶梯墙头", "Horse-head gable step",
                     state_from_jar(vanilla, "brick_stairs", names), models, {}, plaster)


def coping_spec(vanilla):
    top, side = coping_tiles()
    side_ref, top_ref = texture_ref(COPING + "_side"), texture_ref(COPING + "_top")
    slab_tiles = {"side": side_ref, "top": top_ref, "bottom": top_ref}
    models = {
        COPING: {"parent": "minecraft:block/slab", "textures": slab_tiles},
        COPING + "_top": {"parent": "minecraft:block/slab_top", "textures": slab_tiles},
        COPING + "_double": {"parent": "minecraft:block/cube_bottom_top", "textures": slab_tiles},
    }
    names = {"brick_slab": COPING, "brick_slab_top": COPING + "_top", "bricks": COPING + "_double"}
    return BlockSpec(COPING, "江南马头墙黛瓦压顶", "Dark tile coping slab",
                     state_from_jar(vanilla, "brick_slab", names), models,
                     {COPING + "_top": top, COPING + "_side": side}, top_ref)


def window_spec():
    lattice, alternate, edge = (WINDOW + suffix for suffix in ("_lattice", "_lattice_alt", "_edge"))
    models = {
        name: model({"lattice": texture_ref(grille), "edge": texture_ref(edge)}, [
            box((0, 0, 7), (16, 16, 9), "edge", dict.fromkeys(("north", "south"), "lattice")),
        ], ambientocclusion=False)
        for name, grille in ((WINDOW, lattice), (WINDOW + "_alt", alternate))
    }
    return BlockSpec(
        WINDOW, "江南冰裂纹窗", "Ice-crackle lattice window", facing_states(WINDOW, WINDOW + "_alt"),
        models, {lattice: ice_lattice(), alternate: ice_lattice(alternate=True), edge: woodgrain()},
        texture_ref(lattice), alternate_swatch=texture_ref(alternate),
    )


def chimney_spec():
    tones = (
        ("#66605b", "#797166", "#595450"),
        ("#73685d", "#807366", "#625951"),
        ("#6c625e", "#7a6e65", "#5e5652"),
    )
    brick = masonry(70229, "#817b6d", (1, 0, 0, 1, 0, 2, 1, 0), tones)
    brick_alt = masonry(70231, "#817b6d", (1, 1, 0, 2, 0, 1, 1, 2), tones)
    ash = tile("#373532")
    draw = ImageDraw.Draw(ash)
    draw.rectangle((1, 1, 14, 14), fill="#4c4943")
    draw.rectangle((4, 4, 11, 11), fill="#32302f")
    draw.rectangle((5, 5, 10, 10), fill="#262526")
    draw.line((3, 2, 11, 2), fill="#5c574d")
    tiles = {CHIMNEY + "_brick": brick, CHIMNEY + "_brick_alt": brick_alt, CHIMNEY + "_stone": ash}
    refs = {slot: texture_ref(CHIMNEY + "_" + slot) for slot in ("brick", "stone")}
    shaft = box((3, 0, 3), (13, 16, 13), "brick")
    cap = [
        box((3, 0, 3), (13, 12, 13), "brick", {"up": "stone"}),
        box((2, 12, 2), (14, 16, 5), "stone"),
        box((2, 12, 11), (14, 16, 14), "stone"),
        box((2, 12, 5), (5, 16, 11), "stone"),
        box((11, 12, 5), (14, 16, 11), "stone"),
    ]
    models = {
        CHIMNEY + "_base": model(refs, [
            box((1, 0, 1), (15, 4, 15), "stone"),
            box((3, 4, 3), (13, 16, 13), "brick"),
        ]),
        CHIMNEY: model(refs, [shaft]),
        CHIMNEY + "_alt": model({**refs, "brick": texture_ref(CHIMNEY + "_brick_alt")}, [shaft]),
        CHIMNEY + "_cap": model(refs, cap),
    }
    states = {"variants": {
        "section=base": variant(CHIMNEY + "_base"),
        "section=shaft": model_choice(CHIMNEY, CHIMNEY + "_alt"),
        "section=cap": variant(CHIMNEY + "_cap"),
    }}
    return BlockSpec(CHIMNEY, "东北落地烟囱", "Ground-set chimney", states, models, tiles,
                     texture_ref(CHIMNEY + "_brick"), icon_model=CHIMNEY + "_cap",
                     alternate_swatch=texture_ref(CHIMNEY + "_brick_alt"))


class Vanilla:
    def __init__(self, jar):
        self.jar = jar

    @lru_cache(maxsize=None)
    def json(self, path):
        return json.loads(self.jar.read(f"assets/minecraft/{path}"))

    @lru_cache(maxsize=None)
    def image(self, path):
        return Image.open(io.BytesIO(self.jar.read(f"assets/minecraft/textures/{path}.png"))).convert("RGBA")


def split_ref(ref):
    return ref.split(":", 1) if ":" in ref else ("minecraft", ref)


def standard_uv(part, direction):
    x0, y0, z0 = part["from"]
    x1, y1, z1 = part["to"]
    return {
        "north": (16 - x1, 16 - y1, 16 - x0, 16 - y0),
        "south": (x0, 16 - y1, x1, 16 - y0),
        "west": (z0, 16 - y1, z1, 16 - y0),
        "east": (16 - z1, 16 - y1, 16 - z0, 16 - y0),
        "up": (x0, z0, x1, z1),
        "down": (x0, 16 - z1, x1, 16 - z0),
    }[direction]


def state_rotation(point, state):
    for axis in ("x", "y"):
        if state.get(axis):
            point = rotate(point, {"axis": axis, "angle": -state[axis], "origin": (8, 8, 8)})
    return point


class Preview:
    def __init__(self, vanilla, specs):
        self.vanilla = vanilla
        self.models = {name: block for spec in specs for name, block in spec.models.items()}
        self.tiles = {texture_ref(name): image for spec in specs for name, image in spec.tiles.items()}

    @lru_cache(maxsize=None)
    def get_texture(self, ref):
        if ref in self.tiles:
            return self.tiles[ref]
        namespace, path = split_ref(ref)
        if namespace == "minecraft":
            return self.vanilla.image(path)
        return Image.open(ASSETS / "textures" / (path + ".png")).convert("RGBA")

    @lru_cache(maxsize=None)
    def resolve_model(self, ref):
        namespace, path = split_ref(ref)
        if namespace == "minecraft":
            model_data = self.vanilla.json(f"models/{path}.json")
        else:
            name = path.removeprefix("block/")
            model_data = self.models.get(name)
            if model_data is None:
                model_data = json.loads((ASSETS / "models" / (path + ".json")).read_text(encoding="utf-8"))
        if "parent" not in model_data:
            return model_data
        parent = self.resolve_model(model_data["parent"])
        return {**parent, **model_data,
                "textures": {**parent.get("textures", {}), **model_data.get("textures", {})}}

    def bake(self, state, position=(0, 0, 0)):
        model_data = self.resolve_model(state["model"])
        world = []
        for part in model_data["elements"]:
            vertices = face_vertices(part)
            for direction, surface in part["faces"].items():
                ref = surface["texture"]
                while isinstance(ref, str) and ref.startswith("#"):
                    ref = model_data["textures"][ref[1:]]
                if isinstance(ref, dict):
                    ref = ref["sprite"]
                points = vertices[direction]
                if "rotation" in part:
                    points = [rotate(point, part["rotation"]) for point in points]
                points = [state_rotation(point, state) for point in points]
                uv = surface.get("uv", standard_uv(part, direction))
                turns = surface.get("rotation", 0) // 90
                if state.get("uvlock"):
                    # Vanilla planar UV lock keeps the texture aligned to the world axes.
                    face, corner = world_face_corner(points)
                    new_uv = [world_uv(point, face) for point in points]
                    u0, v0 = new_uv[0]
                    u1, v1 = new_uv[1]
                    u2, v2 = new_uv[2]
                    uv = (min(u0, u1, u2), min(v0, v1, v2), max(u0, u1, u2), max(v0, v1, v2))
                    turns = (turns + corner) % 4
                points, uv = orient_face(points, uv, turns)
                world.append((
                    [tuple(value + offset for value, offset in zip(point, position)) for point in points],
                    self.get_texture(ref), uv, LIGHT[turned_side(direction, state)],
                ))
        return world


def world_uv(point, face):
    x, y, z = point
    return {
        "north": (16 - x, 16 - y), "south": (x, 16 - y),
        "west": (z, 16 - y), "east": (16 - z, 16 - y),
        "up": (x, z), "down": (x, 16 - z),
    }[face]


def direction_of(vector):
    index = max(range(3), key=lambda i: abs(vector[i]))
    return (("west", "east"), ("down", "up"), ("north", "south"))[index][vector[index] > 0]


def turned_side(direction, state):
    if not (state.get("x") or state.get("y")):
        return direction
    axis, sign = {
        "north": (2, -1), "east": (0, 1), "south": (2, 1),
        "west": (0, -1), "up": (1, 1), "down": (1, -1),
    }[direction]
    normal_tip = [8, 8, 8]
    normal_tip[axis] += sign
    return direction_of([value - 8 for value in state_rotation(normal_tip, state)])


def world_face_corner(points):
    a, b, c = points
    u = [right - left for right, left in zip(b, a)]
    v = [bottom - top for bottom, top in zip(c, a)]
    face = direction_of([v[(i + 1) % 3] * u[(i + 2) % 3] - v[(i + 2) % 3] * u[(i + 1) % 3]
                         for i in range(3)])
    uv = [world_uv(point, face) for point in points]
    u0, v0 = uv[0]
    right = any(u_coord < u0 - 0.01 for u_coord, _ in uv)
    bottom = any(v_coord < v0 - 0.01 for _, v_coord in uv)
    return face, {(False, False): 0, (True, False): 1, (True, True): 2, (False, True): 3}[right, bottom]


def orient_face(points, uv, turns):
    """Express a quarter-turn by moving the rasterizer's start corner."""
    if not turns:
        return points, uv
    a, b, c = points
    d = tuple(right + bottom - start for start, right, bottom in zip(a, b, c))
    corners = (a, b, d, c)
    start = (-turns) % 4
    return (corners[start], corners[(start + 1) % 4], corners[(start - 1) % 4]), uv


def render(surfaces, size, scale, center, yaw=45, rise=26):
    image = Image.new("RGBA", size)
    depths = [[-math.inf] * image.width for _ in range(image.height)]
    angle, incline = map(math.radians, (yaw, rise))
    sin_yaw, cos_yaw = math.sin(angle), math.cos(angle)
    sin_rise, cos_rise = math.sin(incline), math.cos(incline)
    cx, cy = center
    for vertices, texture, uv, light in surfaces:
        projected = []
        for x, y, z in vertices:
            distance = x * sin_yaw + z * cos_yaw
            projected.append((
                cx + scale * (x * cos_yaw - z * sin_yaw),
                cy + scale * (distance * sin_rise - y * cos_rise),
                distance * cos_rise + y * sin_rise,
            ))
        paint_face(image, depths, projected, texture, uv, light)
    return image


def fitted_icon(surfaces, yaw):
    large = render(surfaces, (96, 96), 2.5, (48, 65), yaw=yaw)
    cropped = large.crop(large.getbbox())
    cropped.thumbnail((15, 15), NEAREST)
    icon = Image.new("RGBA", (16, 16))
    icon.alpha_composite(cropped, ((16 - cropped.width) // 2, (16 - cropped.height) // 2))
    return icon


def inventory_icon(spec, preview):
    if spec.name == WINDOW:
        return preview.get_texture(spec.swatch)
    model_id = spec.icon_model or spec.name
    return fitted_icon(preview.bake(variant(model_id), (-8, 0, -8)), 45)


def tiling(tiles, scale):
    grid = Image.new("RGBA", (48, 48), "#444c44")
    for index, image in enumerate(tiles):
        grid.alpha_composite(image, (index % 3 * 16, index // 3 * 16))
    return grid.resize((48 * scale, 48 * scale), NEAREST)


def label(draw, point, message, size=14, color=INK):
    draw.text(point, message, font=ImageFont.load_default(size=size), fill=color)


def card(draw, bounds):
    draw.rounded_rectangle(bounds, radius=10, fill=PANEL, outline="#4a554c")


def inspect_sheet(preview, specs, icons):
    sheet = Image.new("RGBA", (1472, 1090), BG)
    draw = ImageDraw.Draw(sheet)
    label(draw, (25, 17), "Beatjap / Regional building blocks", 30)
    label(draw, (27, 60), "3 x 3 material swatches  ·  45° model views  ·  16 x 16 inventory sprites", 16, MUTED)
    for index, spec in enumerate(specs):
        x, y = 24 + index % 4 * 359, 97 + index // 4 * 307
        card(draw, (x, y, x + 345, y + 292))
        label(draw, (x + 13, y + 10), spec.en, 19)
        refs = (spec.swatch, spec.alternate_swatch or spec.swatch)
        swatch = tiling([preview.get_texture(refs[i]) for i in (0, 1, 0, 0, 0, 1, 1, 0, 1)], 3)
        sheet.alpha_composite(swatch, (x + 13, y + 52))
        name = spec.icon_model or spec.name
        mesh = preview.bake(variant(name), (-8, 0, -8))
        sprite = render(mesh, (176, 158), 5.8, (88, 115))
        sheet.alpha_composite(sprite, (x + 163, y + 51))
        label(draw, (x + 13, y + 248), "Inventory", 14, MUTED)
        draw.rounded_rectangle((x + 84, y + 216, x + 150, y + 282),
                               radius=5, fill="#444943", outline="#687166")
        sheet.alpha_composite(icons[spec.name].resize((64, 64), NEAREST), (x + 85, y + 217))
        if spec.name == CHIMNEY:
            for i, (part, title) in enumerate(((CHIMNEY + "_base", "Base"), (CHIMNEY, "Shaft"),
                                               (CHIMNEY + "_cap", "Cap"))):
                mesh = preview.bake(variant(part), (-8, 0, -8))
                image = render(mesh, (56, 55), 2.0, (28, 42))
                sheet.alpha_composite(image, (x + 164 + 56 * i, y + 208))
                label(draw, (x + 172 + 56 * i, y + 267), title, 12, MUTED)

    x, y = 24 + 3 * 359, 404
    card(draw, (x, y, x + 345, y + 292))
    label(draw, (x + 13, y + 10), "Vanilla 26.3 textures", 19)
    samples = (("bricks", "Bricks"), ("stone_bricks", "Stone bricks"),
               ("spruce_planks", "Spruce planks"), ("oak_trapdoor", "Oak trapdoor"))
    for i, (name, title) in enumerate(samples):
        px, py = x + 23 + i % 2 * 167, y + 56 + i // 2 * 113
        sample = preview.vanilla.image(f"block/{name}").resize((64, 64), NEAREST)
        sheet.alpha_composite(sample, (px, py))
        label(draw, (px, py + 69), title, 14, MUTED)

    # Use all four viewing directions for the non-directional slab.
    gable = next(spec for spec in specs if spec.name == GABLE)
    for index, (title, suffix) in enumerate((("Gable stair", "straight"), ("Tile coping", "slab"))):
        x, y = 24 + 718 * index, 720
        card(draw, (x, y, x + 704, 1067))
        caption = "Straight stair · bottom" if index == 0 else "Slab · four camera angles"
        label(draw, (x + 14, y + 11), title, 20)
        label(draw, (x + 14, y + 47), caption, 15, MUTED)
        for i, (direction, yaw) in enumerate(YAW.items()):
            key = f"facing={direction},half=bottom,shape={suffix}"
            state = variant(COPING) if index else gable.state["variants"][key]
            mesh = preview.bake(state, (-8, 0, -8))
            sprite = render(mesh, (163, 145), 5.1, (82, 104), yaw=45 + yaw if index else 45)
            sheet.alpha_composite(sprite, (x + 12 + 172 * i, y + 62))
            label(draw, (x + 66 + 172 * i, y + 199), direction.title(), 14, MUTED)
        if index == 0:
            examples = [(f"facing=east,half={half},shape={shape}", name) for half, shape, name in (
                ("top", "straight", "Top half"), ("bottom", "inner_right", "Inner corner"),
                ("bottom", "outer_left", "Outer corner"),
            )]
            examples = [(gable.state["variants"][key], name) for key, name in examples]
        else:
            examples = [(variant(name), title) for name, title in (
                (COPING, "Bottom"), (COPING + "_top", "Top"), (COPING + "_double", "Double"),
            )]
        for i, (state, name) in enumerate(examples):
            mesh = preview.bake(state, (-8, 0, -8))
            sprite = render(mesh, (76, 75), 2.65, (38, 54))
            sheet.alpha_composite(sprite, (x + 23 + 229 * i, y + 237))
            label(draw, (x + 104 + 229 * i, y + 262), name, 14, MUTED)

    sheet.convert("RGB").save(PREVIEW / "gap_t7.png")


class Scene:
    def __init__(self, preview, center):
        self.preview = preview
        self.center = center
        self.blocks = {}

    def place(self, name, x, level, z, **rotation):
        ref = name if ":" in name else texture_ref(name)
        self.blocks[x, level, z] = {"model": ref, **rotation}

    def door(self, x, z):
        states = self.preview.vanilla.json("blockstates/oak_door.json")["variants"]
        for y, half in enumerate(("lower", "upper")):
            self.blocks[x, y, z] = states[f"facing=south,half={half},hinge=left,open=false"]

    def ground(self, width, depth, material):
        for x in range(width):
            for z in range(-1, depth):
                self.place(material(x, z), x, -1, z)

    def offset(self, x, y, z):
        cx, cz = self.center
        return ((x - cx) * 16, y * 16, (z - cz) * 16)

    def mesh(self):
        return [surface for (x, y, z), state in self.blocks.items()
                for surface in self.preview.bake(state, self.offset(x, y, z))]


PLASTER = "farm_limewash"
FARM_BRICK = "farm_blue_bricks"
ROOF_SLAB = "farm_roof_gray_tile_slab"
ROOF_STAIR = "farm_roof_gray_tile_stairs"
BRICKS = "minecraft:block/bricks"
STONE_BRICKS = "minecraft:block/stone_bricks"
SMOOTH_STONE = "minecraft:block/smooth_stone"
SPRUCE = "minecraft:block/spruce_planks"
DIRT = "minecraft:block/dirt"
MOSS = "minecraft:block/moss_block"
SNOW = "minecraft:block/snow_block"


def arcade_scene(preview):
    scene = Scene(preview, (2.5, 1.6))
    scene.ground(5, 4, lambda x, z: SMOOTH_STONE if z == 3 and x % 3 else STONE_BRICKS)
    for x in range(5):
        for y in range(5):
            scene.place(FARM_BRICK if y < 2 else PLASTER, x, y, 0)
        scene.place(ROOF_SLAB, x, 5, 0)
        scene.place(ROOF_SLAB, x, 5, 1)
        scene.place(SMOOTH_STONE, x, 2, 1)
        scene.place(PLASTER, x, 3, 1)
        scene.place(PLASTER, x, 4, 1)
        scene.place(EAVES, x, 2, 2)
        scene.place(COLUMN if x in (0, 4) else RAIL, x, 3, 2)
    for x in (0, 4):
        for y in (0, 1):
            scene.place(COLUMN + ("_alt" if y else ""), x, y, 2)
    for x in (1, 3):
        scene.place("minecraft:block/glass", x, 4, 1)
        scene.place(SPRUCE, x, 4, 0)
    scene.door(2, 0)
    return scene.mesh() + steve_mesh(preview.vanilla, scene.offset(3.7, 0, 3.5))


def jiangnan_scene(preview, gable):
    scene = Scene(preview, (3.5, 1.4))
    scene.ground(7, 4, lambda x, z: (MOSS if (x + z) % 3 else DIRT) if z != 3 else SMOOTH_STONE)
    for x, height in enumerate((2, 3, 3, 4, 3, 3, 2)):
        scene.place(FARM_BRICK, x, 0, 2)
        for y in range(1, height):
            scene.place(PLASTER, x, y, 2)
        if x not in (1, 5):
            scene.place(COPING, x, height, 2)

        roof_level, roof = (
            (1, ROOF_STAIR), (2, ROOF_SLAB), (2, ROOF_STAIR), (3, ROOF_SLAB),
            (2, ROOF_STAIR), (2, ROOF_SLAB), (1, ROOF_STAIR),
        )[x]
        for z in (0, 1):
            scene.place(FARM_BRICK, x, 0, z)
            for y in range(1, roof_level):
                scene.place(PLASTER, x, y, z)
            scene.place(roof, x, roof_level, z, y=180 if x > 3 and roof == ROOF_STAIR else 0)
    for x, facing in ((1, "east"), (5, "west")):
        key = f"facing={facing},half=bottom,shape=straight"
        scene.blocks[x, 2, 2] = gable.state["variants"][key]
    scene.place(WINDOW, 2, 1, 2)
    scene.place(WINDOW + "_alt", 4, 1, 2)
    scene.place(SPRUCE, 2, 1, 1)
    scene.place(SPRUCE, 4, 1, 1)
    return scene.mesh()


def northeast_scene(preview):
    scene = Scene(preview, (2.55, 1.3))
    scene.ground(5, 4, lambda x, z: DIRT if (x, z) in ((1, 3), (2, 3)) else SNOW)
    for x in range(4):
        for z in range(3):
            if x in (0, 3) or z in (0, 2):
                scene.place(FARM_BRICK, x, 0, z)
                scene.place(PLASTER, x, 1, z)
            if z == 1:
                scene.place(ROOF_SLAB, x, 3, z)
                if x in (0, 3):
                    scene.place(PLASTER, x, 2, z)
            else:
                scene.place(ROOF_STAIR, x, 2, z, y=90 if z == 0 else 270)
    scene.door(1, 2)
    scene.place("minecraft:block/glass", 2, 1, 2)
    scene.place(SPRUCE, 2, 1, 0)
    scene.place(STONE_BRICKS, 1, -1, 3)
    for y, suffix in enumerate(("_base", "_alt", "", "_cap")):
        scene.place(CHIMNEY + suffix, 4, y, 1)
    return scene.mesh()


def skin_uv(u, v, width, height, depth):
    return {
        "up": (u + depth, v, u + depth + width, v + depth),
        "down": (u + depth + width, v, u + depth + 2 * width, v + depth),
        "west": (u, v + depth, u + depth, v + depth + height),
        "south": (u + depth, v + depth, u + depth + width, v + depth + height),
        "east": (u + depth + width, v + depth, u + 2 * depth + width, v + depth + height),
        "north": (u + 2 * depth + width, v + depth, u + 2 * depth + 2 * width, v + depth + height),
    }


def steve_mesh(vanilla, center):
    skin = vanilla.image("entity/player/wide/steve")
    surfaces = []
    parts = (
        ((-4, 24, -4), (8, 8, 8), (0, 0)),
        ((-4, 12, -2), (8, 12, 4), (16, 16)),
        ((-8, 12, -2), (4, 12, 4), (40, 16)),
        ((4, 12, -2), (4, 12, 4), (32, 48)),
        ((-4, 0, -2), (4, 12, 4), (0, 16)),
        ((0, 0, -2), (4, 12, 4), (16, 48)),
    )
    for start, dimensions, (u, v) in parts:
        end = tuple(low + size for low, size in zip(start, dimensions))
        part = {"from": start, "to": end}
        for direction, points in face_vertices(part).items():
            texel_box = skin_uv(u, v, *dimensions)[direction]
            crop = skin.crop(texel_box)
            patch = tile((0, 0, 0, 0))
            patch.paste(crop)
            points = [tuple(offset + coordinate * 0.9 for offset, coordinate in zip(center, point))
                      for point in points]
            surfaces.append((points, patch, (0, 0, crop.width, crop.height), LIGHT[direction]))
    return surfaces


def scene_sheet(preview, specs):
    gable = next(spec for spec in specs if spec.name == GABLE)
    rooms = (
        ("South China", "Arcade · brick posts, eaves and a timber balcony", arcade_scene(preview)),
        ("Jiangnan", "Stepped gable · dark coping and ice-crackle windows", jiangnan_scene(preview, gable)),
        ("Northeast", "Farmhouse · ground-set chimney beside the gable", northeast_scene(preview)),
    )
    sheet = Image.new("RGBA", (1520, 663), BG)
    draw = ImageDraw.Draw(sheet)
    label(draw, (25, 17), "Beatjap / Regional building studies", 30)
    label(draw, (27, 60), "Same block scale in all three vignettes", 16, MUTED)
    for i, (region, caption, surfaces) in enumerate(rooms):
        x = 24 + i * 493
        card(draw, (x, 98, x + 483, 543))
        label(draw, (x + 15, 109), region, 21)
        label(draw, (x + 15, 141), caption, 15, MUTED)
        art = render(surfaces, (479, 377), 2.65, (239, 264), yaw=32, rise=27)
        sheet.alpha_composite(art, (x + 2, 155))

    label(draw, (31, 584), "Vanilla references", 19)
    label(draw, (32, 611), "Steve shown beside the arcade", 14, MUTED)
    for i, (ref, title) in enumerate(((BRICKS, "Bricks"), (STONE_BRICKS, "Stone bricks"),
                                     (SPRUCE, "Spruce planks"), (SMOOTH_STONE, "Smooth stone"))):
        x = 350 + 276 * i
        art = render(preview.bake({"model": ref}, (-8, 0, -8)),
                     (74, 68), 2.6, (37, 51), yaw=32, rise=27)
        sheet.alpha_composite(art, (x, 561))
        label(draw, (x + 82, 591), title, 15, MUTED)

    sheet.convert("RGB").save(PREVIEW / "gap_t7_scene.png")


def save_png(path, image):
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def write_assets(specs, icons):
    for spec in specs:
        name = spec.name
        for tile_name, image in spec.tiles.items():
            save_png(ASSETS / f"textures/block/{tile_name}.png", image)
        for model_name, data in spec.models.items():
            put_json(ASSETS / f"models/block/{model_name}.json", data)
        put_json(ASSETS / f"blockstates/{name}.json", spec.state)
        put_json(ASSETS / f"items/{name}.json",
                 {"model": {"type": "minecraft:model", "model": f"beatjap:item/{name}"}})
        put_json(ASSETS / f"models/item/{name}.json", {
            "parent": "minecraft:item/generated", "textures": {"layer0": f"beatjap:item/{name}"},
        })
        save_png(ASSETS / f"textures/item/{name}.png", icons[name])
    put_json(ROOT / "_lang_fragment.json", {
        language: {f"block.beatjap.{spec.name}": getattr(spec, attribute) for spec in specs}
        for language, attribute in (("zh_cn", "zh"), ("en_us", "en"))
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR,
                        help="Path to the Minecraft 26.3 client jar.")
    args = parser.parse_args()
    with ZipFile(args.client_jar) as jar:
        vanilla = Vanilla(jar)
        specs = (
            column_spec(), eaves_spec(), rail_spec(), gable_spec(vanilla),
            coping_spec(vanilla), window_spec(), chimney_spec(),
        )
        preview = Preview(vanilla, specs)
        icons = {spec.name: inventory_icon(spec, preview) for spec in specs}
        PREVIEW.mkdir(exist_ok=True)
        inspect_sheet(preview, specs, icons)
        scene_sheet(preview, specs)
        write_assets(specs, icons)


if __name__ == "__main__":
    main()
