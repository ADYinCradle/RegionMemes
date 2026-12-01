"""Generate the C1 Shikumen resource set and two Minecraft 26.3 previews."""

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

from PIL import Image, ImageDraw, ImageFont, ImageOps


MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parent
ASSETS = MOD / "src/main/resources/assets/beatjap"
CLIENT = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
PREFIX = "shikumen_"
FACINGS = {"south": 0, "west": 90, "north": 180, "east": 270}
SIDES = ("north", "south", "west", "east")
FULL_UV = (0, 0, 16, 16)
NEAREST = Image.Resampling.NEAREST

# Use the existing fortification preview's face orientation and texel rasterizer.
# run_path also works when Python's isolated mode excludes the script directory.
_shared = run_path(str(Path(__file__).with_name("fortification_assets.py")))
face_vertices, paint_face, rotate, put_json = (
    _shared[key] for key in ("face_vertices", "paint_face", "rotate", "put_json")
)


@dataclass
class Spec:
    name: str
    labels: tuple
    state: dict
    models: dict
    tiles: dict
    swatch: str
    previews: tuple
    icon: Image.Image | None = None

    @property
    def id(self):
        return PREFIX + self.name


def loc(name):
    return "beatjap:block/" + PREFIX + name


def variant(name, yaw=0):
    result = {"model": loc(name)}
    if yaw:
        result["y"] = yaw
    return result


def oriented(names):
    """Create variants around a model built with its front toward the south."""
    return {"variants": {
        f"facing={direction}{properties}": variant(model, yaw)
        for direction, yaw in FACINGS.items()
        for properties, model in names
    }}


def default_uv(direction, start, end):
    x0, y0, z0 = start
    x1, y1, z1 = end
    return {
        "north": (16 - x1, 16 - y1, 16 - x0, 16 - y0),
        "south": (x0, 16 - y1, x1, 16 - y0),
        "west": (z0, 16 - y1, z1, 16 - y0),
        "east": (16 - z1, 16 - y1, 16 - z0, 16 - y0),
        "up": (x0, z0, x1, z1),
        "down": (x0, 16 - z1, x1, 16 - z0),
    }[direction]


def box(start, end, material, fronts=None):
    faces = {}
    for direction in (*SIDES, "up", "down"):
        u0, v0, u1, v1 = default_uv(direction, start, end)
        u_shift = max(0, -u0) - max(0, u1 - 16)
        v_shift = max(0, -v0) - max(0, v1 - 16)
        faces[direction] = face(material, (u0 + u_shift, v0 + v_shift, u1 + u_shift, v1 + v_shift))
    faces.update(fronts or {})
    return {"from": start, "to": end, "faces": faces}


def face(name, uv=FULL_UV):
    return {"texture": "#" + name, "uv": uv}


def model(textures, elements):
    tiles = {key: loc(texture) for key, texture in textures.items()}
    return {"parent": "minecraft:block/block", "textures": {"particle": next(iter(tiles.values())), **tiles},
            "elements": elements}


def cube(texture):
    return {"parent": "minecraft:block/cube_all", "textures": {"all": loc(texture)}}


BLUE = ("#687174", "#747d7d", "#60696c", "#5b6265", "#626b6d", "#636e73", "#6d7779")
RED = ("#8a5747", "#9d6753", "#805040", "#754a3e", "#815143", "#905a48", "#955e4b")
WEATHERED = ("#666b67", "#767a72", "#5d615d", "#575c55", "#625f57", "#6b6b63", "#71766c")


def brick_tile(kind, seed):
    rng = random.Random(seed)
    tile = Image.new("RGB", (16, 16))
    draw = ImageDraw.Draw(tile)
    for course in range(4):
        colors = {"blue": BLUE, "red": RED, "mixed": RED if course == 2 else BLUE,
                  "weathered": WEATHERED}[kind]
        body, light, shadow, seam, *tones = colors
        y = course * 4
        mortar = "#837d74" if kind == "red" else "#7c807c"
        draw.line((0, y + 3, 15, y + 3), fill=mortar)
        # The joint pattern and color at the wrapped brick ends match all variants.
        phase = 2 if course % 2 else 6
        for x in range(phase - 8, 16, 8):
            wraps = x < 0 or x + 6 >= 16
            fill = body if wraps else rng.choice([body, body, *tones])
            draw.rectangle((x, y, x + 6, y + 2), fill=fill)
            draw.line((x + 1, y, x + 5, y), fill=light)
            draw.line((x + 1, y + 2, x + 6, y + 2), fill=shadow)
            draw.line((x + 7, y, x + 7, y + 2), fill=mortar)
            draw.point((x + 6, y + 1), fill=seam)
            for _ in range(2):
                px, py = x + rng.randint(1, 5), y + rng.randint(0, 2)
                if 1 <= px <= 14:
                    draw.line((px, py, min(px + 1, 14, x + 5), py), fill=rng.choice(tones))
    if kind == "weathered":
        # A single wear level, with local spalls and patches of mellow mineral deposits.
        x, y = rng.choice(((3, 2), (7, 6), (4, 10), (8, 14)))
        draw.line((x, y - 1, x + 2, y - 1, x + 2, y, x + 4, y), fill="#939184")
        draw.line((x + 1, y, x + 2, y), fill="#b1ac96")
        draw.line((x + 2, y + 1, x + 3, y + 1), fill="#5b5c56")
    return tile


def stone_tile(seed):
    tile = Image.new("RGB", (16, 16), "#a9a69b")
    draw = ImageDraw.Draw(tile)
    rng = random.Random(seed)
    for _ in range(20):
        x, y = rng.randrange(16), rng.randrange(16)
        width, height = rng.choice(((1, 1), (3, 1), (2, 2), (4, 2)))
        draw.rectangle((x, y, x + width - 1, y + height - 1),
                       fill=rng.choice(("#a09e95", "#b2afa5", "#a4a197", "#b7b3a9")))
    return tile


def stone_trim(kind):
    tile = stone_tile(809 if kind == "jamb" else 813)
    draw = ImageDraw.Draw(tile)
    if kind == "jamb":
        draw.line((0, 0, 0, 15), fill="#777770")
        draw.line((1, 0, 1, 15), fill="#c8c5b9")
        draw.line((12, 0, 12, 15), fill="#918f85")
        draw.line((13, 0, 13, 15), fill="#c7c3b5")
        draw.line((15, 0, 15, 15), fill="#85847b")
    else:
        for y, color in ((4, "#c9c6ba"), (7, "#848179"), (8, "#bcb9ae"),
                         (10, "#d2cdc0"), (13, "#868379"), (15, "#77756f")):
            draw.line((0, y, 15, y), fill=color)
    return tile


def relief_tile(style, width):
    """Draw both leaves of a broad pediment in one composition before cutting its tiles."""
    tile = Image.new("RGBA", (width, 16))
    draw = ImageDraw.Draw(tile)
    c = width // 2
    shade, edge, plaster, light = "#77786e", "#a09e90", "#c6c3b5", "#e0dace"
    if style == "scroll":
        outline = [(0, 11), (2, 9), (4, 9), (7, 6), (c - 3, 3), (c - 1, 2),
                   (c, 2), (c + 2, 3), (width - 8, 6), (width - 5, 9), (width - 3, 9),
                   (width - 1, 11)] if width == 32 else [
            (0, 11), (2, 9), (3, 8), (4, 6), (6, 4), (9, 4),
            (11, 6), (12, 8), (13, 9), (15, 11),
        ]
    else:
        outline = [(0, 10), (1, 8), (2, 8), (2, 6), (width - 3, 6),
                   (width - 3, 8), (width - 2, 8), (width - 1, 10)]
    draw.polygon([*outline, (width - 1, 13), (0, 13)], fill=plaster)
    draw.line(outline, fill=shade)
    draw.line([(x, y + 1) for x, y in outline], fill=light)
    draw.line([(x, y + 2) for x, y in outline], fill=edge)
    draw.rectangle((0, 12, width - 1, 15), fill=edge)
    draw.line((0, 12, width - 1, 12), fill=light)
    draw.line((0, 15, width - 1, 15), fill=shade)
    inset = 5 if width == 32 else 4
    top = 7 if style == "scroll" else 8
    draw.rectangle((c - inset, top, c + inset - 1, 11), fill="#b5b1a4", outline=shade)
    draw.line((c - inset + 1, 11, c + inset - 2, 11), fill=light)
    if style == "scroll":
        scroll = [(2, 11), (4, 10), (5, 8), (7, 8), (8, 9), (7, 10), (6, 10)]
        if width == 16:
            scroll = [(0, 11), (1, 10), (2, 9), (3, 10), (2, 11)]
        for flip in (False, True):
            stroke = [(width - 1 - x if flip else x, y) for x, y in scroll]
            draw.line([(x, y + 1) for x, y in stroke], fill=shade)
            draw.line(stroke, fill=light)
        if width == 32:
            for x, y in ((9, 6), (10, 5), (12, 5), (19, 5), (21, 5), (22, 6), (15, 5), (16, 5)):
                draw.point((x, y), fill=light)
    else:
        for x in (2, width - 3):
            draw.line((x, 9, x, 11), fill=shade)
            draw.line((x + (1 if x == 2 else -1), 9, x + (1 if x == 2 else -1), 11), fill=light)
        if width == 32:
            for x in (6, 9, width - 7, width - 10):
                draw.line((x, 9, x, 11), fill=edge)
    return tile


def lacquer_tiles():
    door = Image.new("RGB", (16, 32), "#313432")
    draw = ImageDraw.Draw(door)
    for x, shade in ((0, "#252724"), (1, "#4b4c44"), (2, "#3d403b"),
                     (12, "#3b3d37"), (14, "#45453d"), (15, "#202320")):
        draw.line((x, 0, x, 31), fill=shade)
    for top, bottom in ((3, 14), (20, 28)):
        draw.rectangle((3, top, 12, bottom), fill="#252924", outline="#1e221e")
        draw.line((3, bottom, 12, bottom, 12, top + 1), fill="#46473e")
        draw.line((4, top + 1, 4, bottom - 1), fill="#363933")
        draw.line((8, top + 2, 8, bottom - 2), fill="#2b302b")
        draw.line((9, top + 3, 9, bottom - 3), fill="#2f332e")
    for y in (1, 17, 30):
        draw.line((2, y, 13, y), fill="#41443d")
    for x, y, length in ((2, 9, 4), (13, 5, 3), (13, 23, 4), (2, 22, 5), (6, 4, 3)):
        draw.line((x, y, x, y + length), fill="#494a41")
    for y in (5, 25):
        draw.line((0, y, 2, y), fill="#56564d")
    draw.rectangle((10, 15, 12, 18), fill="#66523b")
    draw.point((11, 15), fill="#c6a270")
    draw.line([(10, 17), (9, 18), (9, 20), (10, 21), (12, 21), (13, 20), (13, 18), (12, 17)],
              fill="#936f47")
    draw.line([(10, 17), (9, 18), (9, 19)], fill="#d1a970")
    draw.point((10, 21), fill="#b48e5e")
    return door.crop((0, 0, 16, 16)), door.crop((0, 16, 16, 32))


SHUTTERS = {
    "green": ("#293a31", "#3a5043", "#536956", "#475e4e", "#6c7b63"),
    "brown": ("#352820", "#503a2d", "#6d5340", "#5c4435", "#8b6a4d"),
    "faded": ("#454940", "#60695b", "#828877", "#727a68", "#a08a69"),
}


def shutter_tile(kind):
    recess, base, light, mid, wear = SHUTTERS[kind]
    tile = Image.new("RGB", (16, 16), base)
    draw = ImageDraw.Draw(tile)
    draw.rectangle((1, 1, 14, 14), outline=light)
    draw.line((0, 15, 15, 15, 15, 0), fill=recess)
    draw.rectangle((2, 2, 13, 13), fill=recess)
    for y in (3, 6, 9, 12):
        for x in (2, 8):
            draw.line((x, y, x + 5, y), fill=light)
            draw.line((x, y + 1, x + 5, y + 1), fill=mid)
    draw.line((7, 2, 7, 13), fill=recess)
    draw.line((8, 2, 8, 13), fill=base)
    for x, y in ((2, 4), (13, 4), (2, 11), (13, 11)):
        draw.point((x, y), fill=wear)
    if kind == "faded":
        for bounds in ((3, 3, 5, 3), (9, 10, 11, 10), (3, 12, 3, 13), (14, 7, 14, 9)):
            draw.line(bounds, fill=wear)
    return tile


def at_front(**properties):
    return "facing=south" + "".join(f",{key}={value}" for key, value in properties.items())


class Vanilla:
    def __init__(self, jar):
        self.jar = jar

    def definition(self, resource):
        return json.loads(self.jar.read("assets/minecraft/" + resource + ".json"))

    def tile(self, resource):
        return Image.open(BytesIO(self.jar.read("assets/minecraft/textures/" + resource + ".png"))).convert("RGBA")

    def state(self, block):
        return self.definition("blockstates/" + block)

    def block(self, block):
        return self.definition("models/block/" + block)


def brick_specs(vanilla):
    result = []
    labels = {
        "blue": ("机制清水砖（青）", "Blue Facing Brick"),
        "red": ("机制清水砖（红）", "Red Facing Brick"),
        "mixed": ("机制清水砖（红青间砌）", "Red and Blue Facing Brick"),
        "weathered": ("机制清水砖（旧化）", "Weathered Facing Brick"),
    }
    for index, (kind, names) in enumerate(labels.items()):
        name = kind + "_brick"
        tiles = {
            name if i == 0 else f"{name}_{i + 1}": brick_tile(kind, 823 + index * 10 + i)
            for i in range(4)
        }
        states = {"variants": {"": [variant(tile) for tile in tiles]}}
        result.append(Spec(name, names, states, {tile: cube(tile) for tile in tiles}, tiles, name,
                           ((variant(name),),)))

    # Keep vanilla property combinations, rotations, and UV locks intact.
    def brick_reference(entry):
        base = entry["model"].rsplit("/", 1)[-1]
        target = "blue_brick" if base == "bricks" else base.replace("brick_", "blue_brick_", 1)
        return {**entry, "model": loc(target)}

    for shape, names, suffixes in (
        ("stairs", ("机制青砖楼梯", "Blue Facing Brick Stairs"), ("", "_inner", "_outer")),
        ("slab", ("机制青砖台阶", "Blue Facing Brick Slab"), ("", "_top")),
        ("wall", ("机制青砖墙", "Blue Facing Brick Wall"), ("_post", "_side", "_side_tall", "_inventory")),
    ):
        name = "blue_brick_" + shape
        models = {}
        for suffix in suffixes:
            original = vanilla.block("brick_" + shape + suffix)
            models[name + suffix] = {
                "parent": original["parent"],
                "textures": {key: loc("blue_brick") for key in original["textures"]},
            }
        state = vanilla.state("brick_" + shape)
        if shape == "wall":
            for part in state["multipart"]:
                part["apply"] = brick_reference(part["apply"])
            previews = ((variant(name + "_inventory"),),)
        else:
            state["variants"] = {key: brick_reference(entry) for key, entry in state["variants"].items()}
            key = "facing=east,half=bottom,shape=straight" if shape == "stairs" else "type=bottom"
            previews = ((state["variants"][key],),)
        result.append(Spec(name, names, state, models, {}, "blue_brick", previews))
    return result[:4], result[4:]


def frame_specs():
    stone = "frame_stone"
    jamb, lintel = "jamb", "lintel"
    jamb_models = {}
    for side in ("left", "right"):
        x = 10 if side == "left" else 0
        uv = FULL_UV if side == "left" else (16, 0, 0, 16)
        jamb_models[f"{jamb}_{side}"] = model({"stone": stone, "trim": jamb}, [
            box([x, 0, 0], [x + 6, 16, 16], "stone"),
            box([x, 0, 16], [x + 6, 16, 18], "stone", {"south": face("trim", uv)}),
        ])
    jamb_spec = Spec(jamb, ("门框条石", "Stone Door Jamb"),
                     oriented(tuple((f",side={side}", f"{jamb}_{side}") for side in ("left", "right"))),
                     jamb_models, {jamb: stone_trim(jamb), stone: stone_tile(811)}, jamb,
                     ((variant("jamb_left"),),))
    lintel_model = model({"stone": stone, "trim": lintel}, [
        box([0, 0, 0], [16, 16, 16], "stone", {"south": face("trim")}),
        box([0, 3, 16], [16, 8, 18], "stone", {"south": face("trim", (0, 8, 16, 13))}),
        box([0, 1, 16], [16, 3, 17], "stone", {"south": face("trim", (0, 13, 16, 15))}),
    ])
    lintel_spec = Spec(lintel, ("门楣", "Stone Door Lintel"), oriented((("", lintel),)),
                       {lintel: lintel_model}, {lintel: stone_trim(lintel)}, lintel, ((variant(lintel),),))
    return jamb_spec, lintel_spec


def pediment_spec(style, labels):
    name = "pediment_" + style
    broad = relief_tile(style, 32)
    tiles = {name: relief_tile(style, 16),
             name + "_left": broad.crop((0, 0, 16, 16)), name + "_right": broad.crop((16, 0, 32, 16))}
    models = {}
    for tile in tiles:
        # Two simple mouldings carry the flat, cutout cement relief.
        models[tile] = model({"face": tile, "stone": "frame_stone"}, [
            box([0, 0, 12], [16, 2, 17], "stone", {"south": face("face", (0, 14, 16, 16))}),
            box([0, 2, 13], [16, 4, 18], "stone", {"south": face("face", (0, 12, 16, 14))}),
            {"from": [0, 4, 16], "to": [16, 16, 16], "faces": {
                "south": face("face", (0, 0, 16, 12)), "north": face("face", (16, 0, 0, 12)),
            }},
        ])
        models[tile]["ambientocclusion"] = False
        models[tile]["textures"]["particle"] = loc("frame_stone")
    state = oriented(((",part=single", name), (",part=left", name + "_left"), (",part=right", name + "_right")))
    icon = Image.new("RGBA", (16, 16))
    icon.paste(tiles[name].resize((14, 14), NEAREST), (1, 0))
    return Spec(name, labels, state, models, tiles, name, ((variant(name),),), icon)


def door_spec(vanilla):
    name = "black_lacquer_door"
    state = vanilla.state("spruce_door")
    top, bottom = lacquer_tiles()
    tiles = {name + "_top": top, name + "_bottom": bottom}
    models = {}
    for entry in state["variants"].values():
        original_name = entry["model"].rsplit("/", 1)[-1]
        model_name = original_name.replace("spruce_door", name, 1)
        models[model_name] = {"parent": vanilla.block(original_name)["parent"],
                              "textures": {half: loc(name + "_" + half) for half in ("top", "bottom")}}
        entry["model"] = loc(model_name)

    icon = Image.new("RGBA", (16, 16))
    leaf = Image.new("RGB", (16, 32))
    leaf.paste(top, (0, 0))
    leaf.paste(bottom, (0, 16))
    leaf_icon = leaf.resize((7, 14), NEAREST)
    icon.paste(leaf_icon, (1, 1))
    icon.paste(ImageOps.mirror(leaf_icon), (8, 1))
    draw = ImageDraw.Draw(icon)
    draw.point([(6, 9), (9, 9)], fill="#c39b68")
    previews = tuple(tuple(entry for _, entry in door_placements(state, opened)) for opened in (False, True))
    return Spec(name, ("黑漆厚木双开门", "Black Lacquer Double Door"), state, models, tiles,
                name + "_bottom", previews, icon)


def door_placements(state, opened, x=0, y=0, z=0):
    """The south-visible side of vanilla's north-facing door has the exterior ring."""
    for column, hinge in enumerate(("left", "right")):
        for row, half in enumerate(("lower", "upper")):
            key = f"facing=north,half={half},hinge={hinge},open={str(opened).lower()}"
            yield ((x + column, y + row, z), state["variants"][key])


def shutter_spec(kind, labels):
    name = "shutter_" + kind
    tile = shutter_tile(kind)
    materials = {"panel": name}
    stile_edges = {direction: face("panel", (0, 0, 2, 16)) for direction in ("west", "east")}
    rail_edges = {direction: face("panel", (2, 0, 14, 2)) for direction in ("up", "down")}
    frame = [
        box([0, 0, 10], [2, 16, 14], "panel", stile_edges),
        box([14, 0, 10], [16, 16, 14], "panel", stile_edges),
        box([2, 0, 10], [14, 2, 14], "panel", rail_edges),
        box([2, 14, 10], [14, 16, 14], "panel", rail_edges),
    ]
    inside = (2, 2, 14, 14)
    closed = model(materials, [*frame, box([2, 2, 11], [14, 14, 13], "panel", {
        "south": face("panel", inside), "north": face("panel", inside),
    })])
    opened = model(materials, [*frame,
        box([2, 2, 13], [3, 14, 19], "panel", {"west": face("panel", (2, 2, 8, 14)),
                                               "east": face("panel", (8, 2, 2, 14))}),
        box([13, 2, 13], [14, 14, 19], "panel", {"east": face("panel", (8, 2, 14, 14)),
                                                 "west": face("panel", (14, 2, 8, 14))}),
    ])
    icon = Image.new("RGBA", (16, 16))
    icon.paste(tile.resize((14, 14), NEAREST), (1, 1))
    return Spec(name, labels, oriented(((",open=false", name), (",open=true", name + "_open"))),
                {name: closed, name + "_open": opened}, {name: tile}, name,
                ((variant(name),), (variant(name + "_open"),)), icon)


def specs(vanilla):
    bricks, masonry_shapes = brick_specs(vanilla)
    return [*bricks, *frame_specs(),
            pediment_spec("scroll", ("卷草山花", "Scrollwork Pediment")),
            pediment_spec("square", ("中西合璧方框门头", "Sino-Western Rectangular Pediment")),
            door_spec(vanilla),
            shutter_spec("green", ("木百叶窗（墨绿）", "Dark Green Louvered Window")),
            shutter_spec("brown", ("木百叶窗（深棕）", "Dark Brown Louvered Window")),
            shutter_spec("faded", ("木百叶窗（褪色）", "Faded Louvered Window")),
            *masonry_shapes]


LIGHT = {"up": 1.0, "south": .93, "east": .76, "west": .76, "north": .86, "down": .57}
NORMALS = {"up": (0, 1, 0), "down": (0, -1, 0), "south": (0, 0, 1), "north": (0, 0, -1),
           "east": (1, 0, 0), "west": (-1, 0, 0)}
DIRECTION = {vector: direction for direction, vector in NORMALS.items()}


def transform(point, state):
    for axis in ("x", "y"):
        angle = state.get(axis, 0)
        if angle:
            point = rotate(point, {"axis": axis, "angle": -angle, "origin": (8, 8, 8)})
    return point


def uv_corner(points, direction):
    """Return the rotated face's corner that matches the world UV axes."""
    bounds = {"from": tuple(map(min, zip(*points))), "to": tuple(map(max, zip(*points)))}
    origin = face_vertices(bounds)[direction][0]
    return min(range(4), key=lambda index: math.dist(points[index], origin))


def corners(triple):
    top_left, top_right, bottom_left = triple
    opposite = tuple(b + c - a for a, b, c in zip(*triple))
    return top_left, top_right, opposite, bottom_left


class Preview:
    def __init__(self, vanilla, assets):
        self.vanilla = vanilla
        self.models = {loc(key): value for spec in assets for key, value in spec.models.items()}
        self.tiles = {loc(key): value.convert("RGBA") for spec in assets for key, value in spec.tiles.items()}

    @lru_cache(maxsize=None)
    def resolved(self, resource):
        namespace, path = resource.split(":")
        definition = self.models[resource] if namespace == "beatjap" else self.vanilla.definition("models/" + path)
        if "parent" not in definition:
            return definition
        parent = definition["parent"]
        if ":" not in parent:
            parent = "minecraft:" + parent
        inherited = self.resolved(parent)
        return {**inherited, **definition, "textures": {
            **inherited.get("textures", {}), **definition.get("textures", {}),
        }}

    def tile(self, resource):
        if resource not in self.tiles:
            self.tiles[resource] = self.vanilla.tile(resource.split(":", 1)[-1])
        return self.tiles[resource]

    def read_texture(self, textures, link, tinted=False):
        while link.startswith("#"):
            link = textures[link[1:]]
            if isinstance(link, dict):
                link = link["sprite"]
        if tinted:
            # Fixed plains-like tint for the grayscale vanilla grass texture in the scene.
            key = "display:" + link
            if key not in self.tiles:
                source = self.tile(link)
                result = ImageOps.colorize(source.convert("L"), "#17251a", "#94b967").convert("RGBA")
                result.putalpha(source.getchannel("A"))
                self.tiles[key] = result
            return self.tiles[key]
        return self.tile(link)

    def render(self, placements, size, origin, scale, yaw=45, pitch=25):
        canvas = Image.new("RGBA", size)
        depths = [[-math.inf] * size[0] for _ in range(size[1])]
        a, b = math.radians(yaw), math.radians(pitch)
        cos_yaw, sin_yaw, cos_pitch, sin_pitch = math.cos(a), math.sin(a), math.cos(b), math.sin(b)

        def project(point):
            x, y, z = point
            horizontal = x * sin_yaw + z * cos_yaw
            return (origin[0] + scale * (x * cos_yaw - z * sin_yaw),
                    origin[1] + scale * (horizontal * sin_pitch - y * cos_pitch),
                    horizontal * cos_pitch + y * sin_pitch)

        for position, state in placements:
            block = self.resolved(state["model"])
            offset = tuple(coordinate * 16 for coordinate in position)
            for part in block.get("elements", ()):
                vertices = face_vertices(part)
                for direction, surface in part["faces"].items():
                    points = corners(vertices[direction])
                    if "rotation" in part:
                        points = [rotate(point, part["rotation"]) for point in points]
                    points = [transform(point, state) for point in points]
                    normal = transform(tuple(8 + component for component in NORMALS[direction]), state)
                    world_face = DIRECTION[tuple(round(coordinate - 8) for coordinate in normal)]
                    quarter_turns = surface.get("rotation", 0) // 90
                    if state.get("uvlock"):
                        quarter_turns += uv_corner(points, world_face)
                    selected = (points[(quarter_turns + index) % 4] for index in (0, 1, 3))
                    projected = [project(tuple(a + b for a, b in zip(point, offset))) for point in selected]
                    uv = surface.get("uv", default_uv(direction, part["from"], part["to"]))
                    texture = self.read_texture(block["textures"], surface["texture"], "tintindex" in surface)
                    if "tintindex" in surface and len(block["elements"]) == 2 and part is block["elements"][1]:
                        projected = [(x, y, depth + .0001) for x, y, depth in projected]
                    light = LIGHT[part.get("shade_direction_override", world_face)]
                    paint_face(canvas, depths, projected, texture, uv, light)
        return canvas


def preview_placements(entries):
    positions = ((0, 0, 0),) if len(entries) == 1 else ((0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 0))
    return list(zip(positions, entries))


def fitted(preview, entries, size, yaw=45, pitch=27):
    scale = 5.8 if len(entries) == 1 else 4.8
    sprite = preview.render(preview_placements(entries), (320, 290), (133, 201), scale, yaw, pitch)
    sprite = sprite.crop(sprite.getbbox())
    sprite.thumbnail(size, NEAREST)
    return sprite


def inventory_icon(spec, preview):
    if spec.icon is not None:
        return spec.icon
    sprite = fitted(preview, spec.previews[0], (14, 14))
    icon = Image.new("RGBA", (16, 16))
    icon.paste(sprite, ((16 - sprite.width) // 2, (16 - sprite.height) // 2))
    return icon


def texel_grid(tiles, step=3):
    sheet = Image.new("RGBA", (48, 48))
    for index in range(9):
        tile = tiles[(index * 7 + index // 3) % len(tiles)]
        sheet.paste(tile, ((index % 3) * 16, (index // 3) * 16))
    return sheet.resize((48 * step, 48 * step), NEAREST)


@lru_cache(maxsize=None)
def font(size):
    return ImageFont.load_default(size=size)


def text(draw, xy, label, size=15, color="#e9e6dc"):
    draw.text(xy, label, font=font(size), fill=color)


def center_paste(sheet, tile, x, y):
    sheet.paste(tile, (x - tile.width // 2, y - tile.height // 2), tile)


def gallery(preview, assets):
    width, card_width, card_height = 1492, 470, 199
    sheet = Image.new("RGB", (width, 1310), "#262d2d")
    draw = ImageDraw.Draw(sheet)
    text(draw, (28, 19), "Shikumen", 31)
    text(draw, (31, 57), "BEATJAP  /  C1     16 x 16 px    |    3 x 3 tiling, placed blocks, inventory", 15, "#a9b6ad")

    for index, spec in enumerate(assets):
        x = 28 + index % 3 * 482
        y = 91 + index // 3 * 209
        draw.rectangle((x, y, x + card_width, y + card_height), fill="#343d3b", outline="#46504c")
        text(draw, (x + 13, y + 10), spec.labels[1], 17)
        draw.rectangle((x + 13, y + 42, x + 156, y + 185), fill="#56625a")
        swatches = [preview.tiles[loc(key)] for key in spec.tiles
                    if key == spec.swatch or key.removeprefix(spec.swatch + "_").isdigit()]
        if not swatches:
            swatches = [preview.tiles[loc(spec.swatch)]]
        tiled = texel_grid(swatches)
        sheet.paste(tiled, (x + 13, y + 42), tiled)
        if len(spec.previews) == 1:
            sprite = fitted(preview, spec.previews[0], (155, 130))
            center_paste(sheet, sprite, x + 273, y + 115)
        else:
            for column, (entries, label) in enumerate(zip(spec.previews, ("Closed", "Open"))):
                sprite = fitted(preview, entries, (96, 117))
                center_paste(sheet, sprite, x + 222 + 102 * column, y + 103)
                text(draw, (x + 200 + 103 * column, y + 168), label, 13, "#bbc4bb")
        draw.rounded_rectangle((x + 396, y + 83, x + 453, y + 140), 4, fill="#58645d", outline="#728178")
        center_paste(sheet, spec.icon.resize((48, 48), NEAREST), x + 425, y + 112)

    stairs, slab, wall = assets[-3:]
    y = 1148
    text(draw, (29, y), "Stair and slab orientations", 19)
    text(draw, (850, y), "Wall connections", 19)
    for index, direction in enumerate(("north", "east", "south", "west")):
        x = 33 + index * 197
        text(draw, (x + 51, y + 31), direction.title(), 14, "#c3ccc2")
        stair = stairs.state["variants"][f"facing={direction},half=bottom,shape=straight"]
        bottom = slab.state["variants"]["type=bottom"]
        for col, entry in enumerate((stair, {**bottom, "y": FACINGS[direction]})):
            center_paste(sheet, fitted(preview, (entry,), (81, 83)), x + 50 + 78 * col, y + 97)
    parts = [entry["apply"] for entry in wall.state["multipart"] if entry["when"] in (
        {"up": "true"}, {"east": "low"}, {"south": "tall"},
    )]
    connected = preview.render([((0, 0, 0), entry) for entry in parts], (105, 92), (52, 61), 3.2)
    center_paste(sheet, connected.crop(connected.getbbox()), 870, y + 97)
    text(draw, (938, y + 65), "Post + low side + tall side", 15, "#c3ccc2")
    text(draw, (938, y + 92), "Slab views show rotation for comparison.", 15, "#adb9ac")
    return sheet


def vanilla_variant(name):
    return {"model": "minecraft:block/" + name}


def steve_model(preview):
    skin = preview.vanilla.tile("entity/player/wide/steve")
    elements = []
    textures = {}
    # Minecraft's wide skin uses separate UV islands for the left arm and leg.
    body_parts = (
        ("head", (0, 0), (4, 24, 4), (8, 8, 8)),
        ("body", (16, 16), (4, 12, 6), (8, 12, 4)),
        ("right_arm", (40, 16), (0, 12, 6), (4, 12, 4)),
        ("left_arm", (32, 48), (12, 12, 6), (4, 12, 4)),
        ("right_leg", (0, 16), (4, 0, 6), (4, 12, 4)),
        ("left_leg", (16, 48), (8, 0, 6), (4, 12, 4)),
    )
    for name, (u, v), position, (w, h, d) in body_parts:
        rectangles = {
            "west": (u, v + d, d, h), "south": (u + d, v + d, w, h),
            "east": (u + d + w, v + d, d, h), "north": (u + d + w + d, v + d, w, h),
            "up": (u + d, v, w, d), "down": (u + d + w, v, w, d),
        }
        faces = {}
        for direction, (x, y, width, height) in rectangles.items():
            key = name + "_" + direction
            resource = "display:" + key
            tile = Image.new("RGBA", (16, 16))
            tile.paste(skin.crop((x, y, x + width, y + height)))
            preview.tiles[resource] = tile
            textures[key] = resource
            faces[direction] = face(key, (0, 0, width, height))
        end = tuple(a + b for a, b in zip(position, (w, h, d)))
        elements.append({"from": [a * .9 for a in position], "to": [a * .9 for a in end], "faces": faces})
    resource = "beatjap:block/display_steve"
    preview.models[resource] = {"textures": textures, "elements": elements}
    return {"model": resource}


def scene_placements(preview, assets):
    by_name = {spec.name: spec for spec in assets}

    def use(name, key=""):
        entry = by_name[name].state["variants"][key]
        return entry[0] if isinstance(entry, list) else entry

    def blue(x, y, z):
        entries = by_name["blue_brick"].state["variants"][""]
        return entries[(x * 53 + y * 19 + z * 31 + x * y) % len(entries)]

    placements = {}
    doors = (2, 8)
    windows = {1: "green", 2: "green", 5: "brown", 6: "brown", 9: "faded", 10: "faded"}
    for x in range(12):
        for y in range(7):
            if y == 4:
                wall = use("mixed_brick")
            elif (x, y) in ((0, 0), (1, 0), (5, 0), (11, 0), (5, 1), (0, 1), (7, 5)):
                wall = use("weathered_brick")
            else:
                wall = blue(x, y, 0)
            placements[x, y, 0] = wall

    # The wall turns around the second bay, with a recessed interior behind open shutters.
    for z in range(-3, 0):
        for y in range(7):
            placements[11, y, z] = use("mixed_brick") if y == 4 else blue(11, y, z)
    for x, kind in windows.items():
        opened = x in (2, 5, 6, 9)
        placements[x, 5, 0] = use("shutter_" + kind, at_front(open=str(opened).lower()))
    for x in range(11):
        placements[x, 5, -1] = vanilla_variant("black_terracotta")
    for x, style in zip(doors, ("scroll", "square")):
        placements.update(door_placements(by_name["black_lacquer_door"].state, False, x=x))
        for side, column in (("left", x - 1), ("right", x + 2)):
            for y in (0, 1, 2):
                placements[column, y, 0] = use("jamb", at_front(side=side))
                placements[column, y, -1] = blue(column, y, -1)
        for part, column in (("left", x), ("right", x + 1)):
            placements[column, 2, 0] = use("lintel", at_front())
            placements[column, 3, 0] = use("pediment_" + style, at_front(part=part))
            placements[column, 3, -1] = blue(column, 3, -1)

    roof = preview.vanilla.state("deepslate_tile_stairs")["variants"]
    for x in range(12):
        placements[x, 6, 0] = use("red_brick")
        placements[x, 7, 0] = roof["facing=north,half=bottom,shape=straight"]
        placements[x, 7, -1] = vanilla_variant("deepslate_tiles")
        placements[x, 8, -1] = vanilla_variant("deepslate_tile_slab")
        placements[x, 7, -2] = vanilla_variant("deepslate_tiles")
        placements[x, 7, -3] = roof["facing=south,half=bottom,shape=straight"]
    for z in range(-3, 4):
        for x in range(-1, 13):
            name = "smooth_stone" if (z in (0, 1) and 0 <= x <= 11) else "stone_bricks"
            if (x, z) in ((-1, 2), (-1, 3), (0, 3), (11, 3), (12, 2), (12, 3)):
                name = "grass_block"
            placements[x, -1, z] = vanilla_variant(name)

    placements[5, 0, 2] = steve_model(preview)
    placements[0, 0, 1] = vanilla_variant("stone_bricks")
    placements[0, 1, 1] = vanilla_variant("lantern")
    placements[11, 0, 1] = use("blue_brick_slab", "type=bottom")
    return placements.items()


def scene(preview, assets):
    sheet = Image.new("RGB", (1210, 994), "#252e2f")
    draw = ImageDraw.Draw(sheet)
    text(draw, (37, 24), "Shikumen alley", 35)
    text(draw, (40, 69), "BEATJAP  /  C1     Two adjoining bays with a red brick stringcourse", 16, "#b2bfb4")
    field = (37, 111, 1173, 813)
    draw.rectangle(field, fill="#bfc7ba", outline="#52655e")
    model_image = preview.render(scene_placements(preview, assets), (1130, 698), (285, 514), 3.4, yaw=19, pitch=17)
    sheet.paste(model_image, (40, 113), model_image)

    text(draw, (40, 837), "Minecraft 26.3 references", 19)
    for i, (name, label) in enumerate((
        ("bricks", "Bricks"), ("stone_bricks", "Stone bricks"), ("smooth_stone", "Smooth stone"),
        ("spruce_planks", "Spruce planks"), ("spruce_door_top", "Spruce door"), ("lantern", "Lantern"),
    )):
        x = 42 + i * 187
        draw.rectangle((x, 874, x + 76, 950), fill="#3f4c47", outline="#52655e")
        sprite = fitted(preview, (vanilla_variant(name),), (70, 68)) if name != "spruce_door_top" else (
            preview.tile("minecraft:block/" + name).resize((48, 48), NEAREST))
        center_paste(sheet, sprite, x + 38, 912)
        text(draw, (x + 85, 903), label, 15, "#d7ddd1")
    return sheet


def write_assets(assets):
    (ASSETS / "textures/block").mkdir(parents=True, exist_ok=True)
    (ASSETS / "textures/item").mkdir(parents=True, exist_ok=True)
    for spec in assets:
        name = spec.id
        put_json(ASSETS / f"blockstates/{name}.json", spec.state)
        put_json(ASSETS / f"items/{name}.json", {
            "model": {"type": "minecraft:model", "model": "beatjap:item/" + name},
        })
        put_json(ASSETS / f"models/item/{name}.json", {
            "parent": "minecraft:item/generated", "textures": {"layer0": "beatjap:item/" + name},
        })
        for model_name, definition in spec.models.items():
            put_json(ASSETS / f"models/block/{PREFIX}{model_name}.json", definition)
        for texture_name, tile in spec.tiles.items():
            tile.save(ASSETS / f"textures/block/{PREFIX}{texture_name}.png")
        spec.icon.save(ASSETS / f"textures/item/{name}.png")

    put_json(ROOT / "_lang_fragment.json", {
        locale: {"block.beatjap." + spec.id: spec.labels[index] for spec in assets}
        for index, locale in enumerate(("zh_cn", "en_us"))
    })


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT, help="Minecraft 26.3 client JAR")
    args = parser.parse_args()
    if not args.client_jar.is_file():
        parser.error(f"client JAR not found: {args.client_jar}")
    with ZipFile(args.client_jar) as jar:
        vanilla = Vanilla(jar)
        assets = specs(vanilla)
        preview = Preview(vanilla, assets)
        for spec in assets:
            spec.icon = inventory_icon(spec, preview)
        overview, mockup = gallery(preview, assets), scene(preview, assets)
        write_assets(assets)
        output = ROOT / "_preview"
        output.mkdir(exist_ok=True)
        overview.save(output / "gap_c1.png")
        mockup.save(output / "gap_c1_scene.png")
    print(f"Generated {len(assets)} Shikumen block specs and 2 previews.")


if __name__ == "__main__":
    main()
