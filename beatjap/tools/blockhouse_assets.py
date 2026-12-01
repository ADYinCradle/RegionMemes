"""Generate the F2 masonry, timberwork, and sheet-metal roofs for Beatjap."""

import json
import math
import random
import runpy
from argparse import ArgumentParser
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFilter


TOOLS = Path(__file__).resolve().parent
MOD = TOOLS.parent
ROOT = MOD.parent
ASSETS = MOD / "src/main/resources/assets/beatjap"
PREFIX = "blockhouse_"
BLOCK = "beatjap:block/"
JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
FACINGS = {"north": 180, "east": 270, "south": 0, "west": 90}
NEAREST = Image.Resampling.NEAREST

# Reuse the existing model renderers by path for isolated Python execution.
ROOF_PREVIEW = runpy.run_path(str(TOOLS / "farm_roof_assets.py"))
WALL_PREVIEW = runpy.run_path(str(TOOLS / "farm_wall_assets.py"))
label = ROOF_PREVIEW["label"]
panel = ROOF_PREVIEW["panel"]
paste = ROOF_PREVIEW["paste"]
vanilla_model = ROOF_PREVIEW["vanilla_model"]
put_json = WALL_PREVIEW["put_json"]
face_vertices = WALL_PREVIEW["face_vertices"]
default_uv = WALL_PREVIEW["default_uv"]
BG, MUTED, GOLD, WELL = (ROOF_PREVIEW[key] for key in ("BG", "MUTED", "GOLD", "WELL"))


class Vanilla(ROOF_PREVIEW["Vanilla"]):
    read_json = ROOF_PREVIEW["Vanilla"].json


@dataclass(frozen=True)
class BlockSpec:
    name: str
    zh: str
    en: str
    shape: str
    variants: int = 1


BLOCKS = (
    BlockSpec("mixed_bricks", "炮楼杂砖", "Mixed Blockhouse Bricks", "brick", 4),
    BlockSpec("mixed_bricks_spalled", "剥落炮楼杂砖", "Spalled Blockhouse Bricks", "brick", 4),
    BlockSpec("mixed_bricks_pocked", "弹孔炮楼杂砖", "Pocked Blockhouse Bricks", "brick", 4),
    BlockSpec("mixed_brick_stairs", "炮楼杂砖楼梯", "Blockhouse Brick Stairs", "stairs", 4),
    BlockSpec("mixed_brick_slab", "炮楼杂砖台阶", "Blockhouse Brick Slab", "slab", 4),
    BlockSpec("wood_railing", "木栏杆直段", "Straight Timber Railing", "rail"),
    BlockSpec("wood_railing_corner", "木栏杆转角柱", "Timber Corner Railing", "corner"),
    BlockSpec("booth_plank_wall", "岗亭木板墙", "Guard Booth Plank Wall", "planks", 4),
    BlockSpec("booth_window", "岗亭窗口", "Guard Booth Window", "window"),
    BlockSpec("booth_iron_roof", "铁皮斜顶", "Sloped Sheet-Iron Roof", "roof", 4),
    BlockSpec("rusted_iron_roof", "锈铁皮屋顶", "Rusted Sheet-Iron Roof", "roof", 4),
)

BRICK_TONES = (
    ("#526164", "#617073", "#6e7b7c"),
    ("#5c6666", "#6e7877", "#7c8580"),
    ("#626360", "#737571", "#81817a"),
    ("#686a62", "#7b7c71", "#898879"),
    ("#485859", "#59676a", "#656f70"),
)
MORTAR = ("#777568", "#828072", "#8c887a")
SOOT = ("#454e4e", "#515958", "#5c615c")


def patterned_name(name, index=0):
    return PREFIX + name + (f"_{index + 1}" if index else "")


def brick_tile(index, damage):
    rng = random.Random(6620 + index)
    tile = Image.new("RGB", (16, 16), MORTAR[1])
    draw = ImageDraw.Draw(tile)
    # Brick beds line up across panels. Wrapped edge bricks retain the same palette.
    courses = ((0, 4, (3, 10), 1), (4, 8, (6, 12), 0),
               (8, 13, (4, 9), 3), (13, 16, (7, 13), 2))
    for y0, y1, joints, edge_tone in courses:
        mortar_cuts = [(rng.randrange(16), rng.randint(2, 5), rng.choice(MORTAR)) for _ in range(4)]
        for start, length, color in mortar_cuts:
            for x in range(start, start + length):
                draw.point((x % 16, y0), fill=color)
        left, right = (x + rng.choice((-1, 0, 1)) for x in joints)
        bonds = ((left, right, rng.randrange(len(BRICK_TONES))), (right, left + 16, edge_tone))
        for a, b, family in bonds:
            dark, body, light = BRICK_TONES[family]
            for y in range(y0 + 1, y1):
                joint = a + (1 if y == y0 + 1 and y1 - y0 > 3 else 0)
                for x in range(a, b):
                    if x == joint:
                        color = MORTAR[(y + a) % 3]
                    elif y == y1 - 1 or x == b - 1 and y > y0 + 1:
                        color = dark
                    elif y == y0 + 1:
                        color = light
                    else:
                        color = body
                    draw.point((x % 16, y), fill=color)
            for x in range(a + 2, b - 2):
                if rng.randrange(4) == 0:
                    y = rng.randrange(y0 + 1, y1)
                    draw.point((x % 16, y), fill=body)

    x, y = ((5, 5), (10, 9), (4, 10), (9, 2))[index]
    draw.line((x - 1, y, x + 2, y), fill=SOOT[2])
    draw.line((x, y + 1, x + 2, y + 1), fill=SOOT[1])
    draw.point((x + 1, y + 2), fill=SOOT[0])
    x, y = ((10, 11), (5, 2), (8, 6), (4, 14))[index]
    draw.line((x, y, x + 2, y), fill=SOOT[2])
    if damage == "mixed_bricks_spalled":
        x, y = ((7, 3), (4, 10), (9, 9), (7, 6))[index]
        draw.polygon(((x, y), (x + 2, y - 1), (x + 4, y), (x + 4, y + 2),
                      (x + 2, y + 3), (x + 1, y + 2), (x - 1, y + 1)), fill="#646b67")
        draw.line(((x - 1, y + 1), (x + 1, y + 1), (x + 2, y + 2), (x + 3, y + 1)), fill="#a09a86")
        draw.line((x + 1, y, x + 3, y), fill="#8b8b7b")
        draw.point((x + 2, y + 1), fill="#767e77")
    elif damage == "mixed_bricks_pocked":
        pits = (((4, 3), (10, 10)), ((9, 6),), ((4, 6), (11, 12)), ((7, 10),))[index]
        for x, y in pits:
            draw.line((x - 1, y, x + 1, y), fill="#656b65")
            draw.point((x, y - 1), fill="#546260")
            draw.point((x, y), fill="#373f3d")
            draw.point((x, y + 1), fill="#aaa28f")
    return tile


PLANK_TONES = ("#5c4935", "#6a533a", "#795e41", "#846849", "#927453", "#9d7e58")


def plank_tile(index):
    rng = random.Random(6628 + index)
    tile = Image.new("RGB", (16, 16), PLANK_TONES[2])
    draw = ImageDraw.Draw(tile)
    for x0, x1, base in ((0, 4, 3), (4, 9, 2), (9, 13, 3), (13, 16, 2)):
        color = base if x0 in (0, 13) else rng.choice((2, 3, 4))
        draw.rectangle((x0, 0, x1 - 1, 15), fill=PLANK_TONES[color])
        draw.line((x0, 0, x0, 15), fill=PLANK_TONES[0])
        draw.line((x0 + 1, 0, x0 + 1, 15), fill=PLANK_TONES[color + 1])
        for _ in range(3):
            x = rng.randint(x0 + 1, x1 - 1)
            y0 = rng.randrange(16)
            length = rng.randint(2, 5)
            for y in range(y0, y0 + length):
                draw.point((x, y % 16), fill=PLANK_TONES[rng.choice((color, color - 1))])
    return tile


def joinery_tile():
    """Pack the two rails, their edge strips, and the post faces into one tile."""
    tile = Image.new("RGB", (16, 16), PLANK_TONES[1])
    draw = ImageDraw.Draw(tile)
    for y, height in ((0, 3), (3, 2), (5, 2)):
        draw.rectangle((0, y, 15, y + height - 1), fill=PLANK_TONES[2])
        draw.line((0, y, 15, y), fill=PLANK_TONES[4])
        draw.line((0, y + height - 1, 15, y + height - 1), fill=PLANK_TONES[1])
    for x0, x1 in ((2, 5), (9, 12)):
        draw.line((x0, 1, x1, 1), fill=PLANK_TONES[3])
    draw.rectangle((0, 7, 3, 15), fill=PLANK_TONES[2])
    draw.line((1, 7, 1, 13), fill=PLANK_TONES[4])
    draw.line((3, 7, 3, 15), fill=PLANK_TONES[0])
    draw.rectangle((4, 7, 7, 10), fill=PLANK_TONES[4], outline=PLANK_TONES[2])
    draw.point((5, 8), fill=PLANK_TONES[3])
    draw.point((6, 9), fill=PLANK_TONES[3])
    return tile


def window_tile():
    tile = plank_tile(0)
    draw = ImageDraw.Draw(tile)
    draw.rectangle((0, 0, 15, 2), fill="#644e38")
    draw.line((0, 0, 15, 0), fill="#937450")
    draw.rectangle((0, 3, 1, 9), fill="#846746")
    draw.rectangle((14, 3, 15, 9), fill="#846746")
    draw.line((1, 3, 1, 9), fill="#634d37")
    draw.line((14, 3, 14, 9), fill="#634d37")
    draw.line((0, 10, 15, 10), fill="#9a7952")
    draw.line((0, 11, 15, 11), fill="#644e38")
    draw.point(((1, 1), (14, 1)), fill="#53534a")
    return tile


def metal_tile(index, rusted):
    rng = random.Random(6640 + index)
    steel = (("#5b6464", "#737c7c", "#828c8a", "#687575") if rusted
             else ("#616c6c", "#7a8787", "#899594", "#6f7b7c"))
    oxide = ("#66534b", "#865c49", "#a4795e", "#775748")
    tile = Image.new("RGB", (16, 16))
    draw = ImageDraw.Draw(tile)
    for x in range(16):
        draw.line((x, 0, x, 15), fill=steel[x % 4])
    for lane in range(4):
        x = lane * 4 + 1
        for _ in range(3):
            y = rng.randrange(16)
            for dy in range(rng.randint(2, 4)):
                draw.point((x, (y + dy) % 16), fill=steel[3])
    worn = (
        ((8, 1, 7, 9), (2, 8, 4, 6), (11, 12, 6, 5)),
        ((5, 8, 7, 10), (12, 1, 4, 7), (0, 10, 3, 5)),
        ((0, 0, 8, 7), (7, 6, 5, 8), (12, 13, 6, 5)),
        ((11, 4, 6, 10), (2, 3, 5, 4), (3, 12, 7, 6)),
    )
    flecks = ((3, 3, 2, 3), (10, 12, 2, 3), (0, 9, 2, 3), (13, 4, 2, 3))
    patches = worn[index] if rusted else (flecks[index],)
    for x0, y0, width, height in patches:
        drift = rng.choice((-1, 1)) if rusted else 0
        for dy in range(height):
            cap = min(dy, height - 1 - dy)
            left = 2 if cap == 0 and width >= 5 else int(cap <= 1)
            right = max(left + 1, width - int(cap <= 1))
            for dx in range(left, right):
                x, y = (x0 + dx + drift * (dy // 4)) % 16, (y0 + dy) % 16
                draw.point((x, y), fill=oxide[x % 4])
    return tile


def block_textures():
    textures = {
        patterned_name("wood_joinery"): joinery_tile(),
        patterned_name("booth_window"): window_tile(),
    }
    for spec in BLOCKS:
        for index in range(spec.variants):
            name = patterned_name(spec.name, index)
            if spec.shape == "brick":
                textures[name] = brick_tile(index, spec.name)
            elif spec.shape == "planks":
                textures[name] = plank_tile(index)
            elif spec.shape == "roof":
                textures[name] = metal_tile(index, spec.name == "rusted_iron_roof")
    return textures


def box(start, end, texture, uvs=None):
    part = {"from": list(start), "to": list(end)}
    vertices = face_vertices(part)
    part["faces"] = {side: {"texture": "#" + texture,
                           "uv": list(uvs[side] if uvs and side in uvs else default_uv(side, points))}
                     for side, points in vertices.items()}
    return part


def rail_beam(start, end, *, along_z):
    y0, y1 = (0, 3) if end[1] == 16 else (3, 5)
    coordinate = 2 if along_z else 0
    u0, u1 = start[coordinate], end[coordinate]
    along = (u0, y0, u1, y1)
    across = (4, 7, 7, 10)
    top = (u0, 5, u1, 7)
    model = box(start, end, "all", {"north": along, "south": along, "west": across, "east": across,
                                    "up": top, "down": top})
    if along_z:
        for side, uv in (("west", along), ("east", along), ("north", across), ("south", across)):
            model["faces"][side]["uv"] = list(uv)
        for side in ("up", "down"):
            model["faces"][side]["rotation"] = 90
    return model


def rail_parts(corner):
    post_uv = {side: (0, 7, 4, 16) for side in ("north", "south", "east", "west")}
    post_uv.update(up=(4, 7, 8, 11), down=(4, 7, 8, 11))
    if corner:
        parts = [box((6, 0, 6), (10, 16, 10), "all", post_uv)]
        for low, high in ((6, 8), (13, 16)):
            parts.append(rail_beam((7, low, 0), (9, high, 6), along_z=True))
            parts.append(rail_beam((10, low, 7), (16, high, 9), along_z=False))
        return parts
    return [box((6.5, 0, 6), (9.5, 15, 10), "all", post_uv),
            rail_beam((0, 6, 7), (16, 8, 9), along_z=False),
            rail_beam((0, 13, 7), (16, 16, 9), along_z=False)]


def window_parts():
    parts = []
    for x0, y0, x1, y1 in ((0, 0, 16, 6), (0, 13, 16, 16), (0, 6, 2, 13), (14, 6, 16, 13)):
        v0, v1 = 16 - y1, 16 - y0
        parts.append(box((x0, y0, 12), (x1, y1, 16), "all", {
            "south": (x0, v0, x1, v1), "north": (x1, v0, x0, v1),
            "west": (0, v0, 4, v1), "east": (0, v0, 4, v1),
            "up": (x0, 8, x1, 12), "down": (x0, 10, x1, 14),
        }))
    return parts


def roof_parts():
    # Rotate one thin sheet. Its upper surface still meets both grid edges exactly,
    # including when two neighboring sheets are offset vertically by one block.
    reach = 8 * math.sqrt(2)
    sheet = box((0, 6.75, 8 - reach), (16, 8, 8 + reach), "all", {
        "up": (0, 0, 16, 16), "down": (0, 16, 16, 0),
        "north": (16, 0, 0, 1), "south": (0, 15, 16, 16),
        "west": (0, 0, 16, 1), "east": (16, 0, 0, 1),
    })
    sheet["rotation"] = {"origin": [8, 8, 8], "axis": "x", "angle": 45}
    return [sheet]


def cube(texture):
    return {"parent": "minecraft:block/cube_all", "textures": {"all": BLOCK + texture}}


def fitted(texture, parts):
    return {"parent": "minecraft:block/block", "textures": {"all": BLOCK + texture, "particle": "#all"},
            "elements": parts}


def weighted_model(names, options):
    variants = [{**options, "model": BLOCK + name} for name in names]
    return variants if len(variants) > 1 else variants[0]


def vanilla_masonry(vanilla, spec):
    source = "brick_" + spec.shape
    states = vanilla.json("blockstates/" + source)["variants"]
    models, replacements = {}, {}
    for location in dict.fromkeys(variant["model"] for variant in states.values()):
        reference = location.removeprefix("minecraft:block/")
        if reference == "bricks":
            names = [patterned_name("mixed_bricks", index) for index in range(spec.variants)]
        else:
            suffix = reference.removeprefix(source)
            names = [patterned_name(spec.name, index) + suffix for index in range(spec.variants)]
            template = vanilla.json("models/block/" + reference)
            for index, name in enumerate(names):
                textures = dict.fromkeys(template["textures"], BLOCK + patterned_name("mixed_bricks", index))
                models[name] = {"parent": template["parent"], "textures": textures}
        replacements[location] = names
    variants = {state: weighted_model(replacements[variant["model"]], variant)
                for state, variant in states.items()}
    return models, variants


def block_models(vanilla):
    models, states = {}, {}
    for spec in BLOCKS:
        key = patterned_name(spec.name)
        if spec.shape in ("stairs", "slab"):
            masonry_models, states[key] = vanilla_masonry(vanilla, spec)
            models.update(masonry_models)
            continue
        names = [patterned_name(spec.name, index) for index in range(spec.variants)]
        for name in names:
            if spec.shape in ("brick", "planks"):
                models[name] = cube(name)
            elif spec.shape in ("rail", "corner"):
                models[name] = fitted(patterned_name("wood_joinery"), rail_parts(spec.shape == "corner"))
            elif spec.shape == "window":
                models[name] = fitted(name, window_parts())
            elif spec.shape == "roof":
                models[name] = fitted(name, roof_parts())
        if spec.shape in ("brick", "planks"):
            states[key] = {"": weighted_model(names, {})}
        else:
            states[key] = {f"facing={side}": weighted_model(names, {"y": yaw} if yaw else {})
                           for side, yaw in FACINGS.items()}
    return models, states


class Preview(ROOF_PREVIEW["Preview"]):
    def __init__(self, vanilla, models, tiles):
        super().__init__(vanilla, models, tiles)
        # The wall renderer handles the original Minecraft quarter-turn UV locks.
        self.masonry = WALL_PREVIEW["PreviewModels"](vanilla, models, {
            key: self.textures[BLOCK + key] for key in tiles
        })

    def surfaces(self, config, position):
        if not config.get("uvlock"):
            yield from super().surfaces(config, position)
            return
        for direction, vertices, tile, uv in self.masonry.variant(config):
            points = tuple(tuple(a + b * 16 for a, b in zip(point, position)) for point in vertices)
            yield points, tile, uv, ROOF_PREVIEW["LIGHT"][direction]


def choose(states, name, *, facing="south", index=0, height="bottom", shape="straight"):
    variants = states[patterned_name(name)]
    if "" in variants:
        variant = variants[""]
    elif f"type={height}" in variants:
        variant = variants[f"type={height}"]
    elif f"facing={facing}" in variants:
        variant = variants[f"facing={facing}"]
    else:
        variant = variants[f"facing={facing},half={height},shape={shape}"]
    return variant[index % len(variant)] if isinstance(variant, list) else variant


def block_view(preview, config, size, *, yaw=45, pitch=30, margin=5):
    return preview.render([(config, (0, 0, 0))], size, yaw=yaw, pitch=pitch, margin=margin)


def tiled_view(preview, states, spec):
    rng = random.Random(6661)
    placement = []
    view = {"yaw": 0, "pitch": 0}
    for row in range(3):
        for x in range(3):
            config = choose(states, spec.name, index=rng.randrange(spec.variants))
            if spec.shape == "roof":
                position = (x, 2 - row, row)
                view = {"yaw": 0, "pitch": 45}
            elif spec.shape in ("slab", "stairs"):
                position = (x, 0, row)
                view = {"yaw": 0, "pitch": 65}
            elif spec.shape == "corner":
                position = (x, 2 - row, 0)
                view = {"yaw": 30, "pitch": 15}
            else:
                position = (x, 2 - row, 0)
            placement.append((config, position))
    return preview.render(placement, (140, 140), margin=2, **view)


def material_comparison(sheet, draw, x, y):
    label(draw, "Blue brick comparison", (x + 14, y + 13), 20)
    materials = (("farm_blue_bricks", "R1 · Farmhouse"), ("city_wall_bricks", "T1 · City wall"),
                 ("shikumen_blue_brick", "C1 · Shikumen"), ("blockhouse_mixed_bricks", "F2 · Blockhouse"))
    for index, (texture, name) in enumerate(materials):
        if texture.startswith(PREFIX):
            tile = brick_tile(0, "mixed_bricks")
        else:
            with Image.open(ASSETS / f"textures/block/{texture}.png") as image:
                tile = image.copy()
        left = x + 14 + index * 121
        draw.rectangle((left, y + 49, left + 106, y + 151), fill=WELL)
        paste(sheet, tile.convert("RGBA").resize((96, 96), NEAREST), (left + 5, y + 53))
        label(draw, name, (left + 53, y + 159), 13, MUTED, "mt")


def contact_sheet(preview, states, icons):
    sheet = Image.new("RGB", (1578, 1003), BG)
    draw = ImageDraw.Draw(sheet)
    label(draw, "REGIONMEMES  /  BEATJAP  /  F2", (24, 22), 15, GOLD)
    label(draw, "Blockhouse brickwork and timber", (24, 46), 35)
    label(draw, "3 x 3 tiling   /   45° views   /   16 px inventory sprites", (1554, 58), 16, MUTED, "rt")

    for index, spec in enumerate(BLOCKS):
        column, row = index % 3, index // 3
        x, y = 24 + 516 * column, 104 + 220 * row
        panel(draw, (x, y, x + 497, y + 202))
        label(draw, spec.en, (x + 14, y + 13), 21)
        draw.rectangle((x + 448, y + 9, x + 487, y + 48), fill=WELL)
        paste(sheet, icons[spec.name].resize((32, 32), NEAREST), (x + 452, y + 13))
        draw.rectangle((x + 13, y + 47, x + 154, y + 188), fill=WELL)
        paste(sheet, tiled_view(preview, states, spec), (x + 14, y + 48))
        if spec.shape in ("stairs", "slab"):
            for i, facing in enumerate(FACINGS):
                left = x + 161 + 83 * i
                config = choose(states, spec.name, facing=facing)
                yaw = 45 if spec.shape == "stairs" else (225, 315, 45, 135)[i]
                paste(sheet, block_view(preview, config, (81, 88), yaw=yaw), (left, y + 61))
                label(draw, facing.upper(), (left + 40, y + 154), 12, MUTED, "mt")
            caption = "Block facing" if spec.shape == "stairs" else "Camera view · bottom slab"
            label(draw, caption, (x + 327, y + 178), 14, GOLD, "mt")
        else:
            yaw = -45 if spec.shape == "corner" else 45
            config = choose(states, spec.name)
            paste(sheet, block_view(preview, config, (144, 144), yaw=yaw), (x + 169, y + 45))
            if spec.shape == "window":
                label(draw, "Open timber frame", (x + 480, y + 177), 14, MUTED, "rt")
            elif spec.shape == "roof":
                side = block_view(preview, config, (88, 88), yaw=90, pitch=0)
                paste(sheet, side, (x + 363, y + 61))
                label(draw, "Side elevation", (x + 407, y + 156), 14, MUTED, "mt")

    x, y = 1056, 764
    panel(draw, (x, y, x + 497, y + 202))
    material_comparison(sheet, draw, x, y)
    return sheet


def place_tower(blocks, states, rng):
    full = "mixed_bricks"
    for x in range(5):
        for z in range(4):
            if x not in (0, 4) and z not in (0, 3):
                continue
            for y in range(4):
                name = rng.choices((full, full + "_spalled", full + "_pocked"), (16, 3, 2))[0]
                blocks[x, y, z] = choose(states, name, index=rng.randrange(4))
            inward = "east" if x == 0 else "west" if x == 4 else "north" if z == 3 else "south"
            corner = x in (0, 4) and z in (0, 3)
            if corner:
                direction = {(0, 0): "south", (4, 0): "west", (4, 3): "north", (0, 3): "east"}[x, z]
                config = choose(states, "mixed_brick_stairs", facing=direction,
                                shape="outer_left", index=rng.randrange(4))
            else:
                config = choose(states, "mixed_brick_stairs", facing=inward, index=rng.randrange(4))
            blocks[x, 4, z] = config

    for x in range(1, 4):
        for z in range(3):
            blocks[x, 4, z] = choose(states, full, index=rng.randrange(4))
            if (x, z) != (2, 1):
                for y in (5, 6):
                    blocks[x, y, z] = choose(states, full, index=rng.randrange(4))
                blocks[x, 7, z] = choose(states, "mixed_brick_slab", index=rng.randrange(4))
            else:
                blocks[x, 6, z] = vanilla_model("spruce_planks")
    for y, door in enumerate(("bottom", "top")):
        blocks[2, y, 3] = vanilla_model(f"spruce_door_{door}_left", y=90)
    for position in ((2, 3, 3), (4, 3, 1), (2, 6, 2)):
        del blocks[position]
    blocks[2, 8, 1] = vanilla_model("lantern")


def place_booth(blocks, states, rng):
    for x in range(7, 11):
        for z in range(2, 6):
            blocks[x, -1, z] = vanilla_model("spruce_planks")
            if x in (7, 10) or z in (2, 5):
                for y in range(2):
                    name = "booth_plank_wall"
                    blocks[x, y, z] = choose(states, name, index=rng.randrange(4))
                if x in (7, 10) and z in (3, 4):
                    blocks[x, 2, z] = choose(states, "booth_plank_wall", index=rng.randrange(4))
            y, facing = {2: (2, "north"), 3: (3, "north"), 4: (3, "south"), 5: (2, "south")}[z]
            blocks[x, y, z] = choose(states, "booth_iron_roof", facing=facing, index=rng.randrange(4))

    blocks[8, 1, 5] = choose(states, "booth_window")
    blocks[10, 1, 4] = choose(states, "booth_window", facing="east")
    for y, door in enumerate(("bottom", "top")):
        blocks[9, y, 5] = vanilla_model(f"spruce_door_{door}_left", y=90)
    for x in range(7, 11):
        for z in (6, 7):
            blocks[x, -1, z] = vanilla_model("spruce_planks")
    blocks[7, 0, 7] = choose(states, "wood_railing_corner")
    blocks[8, 0, 7] = choose(states, "wood_railing")
    blocks[7, 0, 6] = choose(states, "wood_railing", facing="west")
    blocks[10, 0, 7] = vanilla_model("lantern")


def place_rusted_shelter(blocks, states, rng):
    for x in range(12, 16):
        for z, facing in ((1, "north"), (2, "south")):
            blocks[x, 2, z] = choose(states, "rusted_iron_roof", facing=facing, index=rng.randrange(4))
            blocks[x, -1, z] = vanilla_model("spruce_planks")
            for y in range(2):
                if x in (12, 15):
                    blocks[x, y, z] = vanilla_model("stripped_spruce_log")
                elif z == 1:
                    blocks[x, y, z] = choose(states, "booth_plank_wall", index=rng.randrange(4))
    blocks[14, 0, 2] = vanilla_model("barrel")


def site(preview, states):
    rng = random.Random(6670)
    ROOF_PREVIEW["preview_grass"](preview)
    blocks = {}
    for x in range(-1, 17):
        for z in range(-2, 9):
            if (x in (-1, 16) and z in (-2, 8)) or (x, z) in ((15, 8), (0, 8), (0, -2)):
                continue
            if (5 <= x <= 6 or z == 7 and x < 7) and z >= 0:
                config = vanilla_model("dirt_path", y=rng.choice(tuple(FACINGS.values())))
            else:
                config = {"model": "preview:block/grass", "y": rng.choice(tuple(FACINGS.values()))}
            blocks[x, -1, z] = config

    place_tower(blocks, states, rng)
    place_booth(blocks, states, rng)
    place_rusted_shelter(blocks, states, rng)
    for x, z in ((-1, 2), (0, 6), (3, 0), (4, 7), (6, 4), (11, 6), (13, 5), (15, 4), (16, 3)):
        blocks[x, 0, z] = {"model": "preview:block/short_grass"}
    for i, name in enumerate(("stone_bricks", "spruce_planks", "smooth_stone")):
        blocks[1 + i, 0, 6] = vanilla_model(name)
    blocks[6, 0, 6] = ROOF_PREVIEW["add_steve"](preview)
    return [(config, position) for position, config in blocks.items()]


def scene_sheet(preview, states):
    sheet = Image.new("RGB", (1280, 968), BG)
    draw = ImageDraw.Draw(sheet)
    label(draw, "REGIONMEMES  /  BEATJAP  /  F2", (26, 20), 15, GOLD)
    label(draw, "Blockhouse and guard booth", (26, 45), 35)
    label(draw, "Mixed brick   /   Sawn timber   /   Sheet iron", (1254, 57), 17, MUTED, "rt")
    panel(draw, (24, 101, 1255, 805), "#2e3632")

    scene = preview.render(site(preview, states), (1190, 669), yaw=31, pitch=30, margin=12)
    shadow = Image.new("RGBA", scene.size, "#121b17")
    shadow.putalpha(scene.getchannel("A").filter(ImageFilter.GaussianBlur(10)).point(lambda a: a // 2))
    paste(sheet, shadow, (48, 133))
    paste(sheet, scene, (45, 115))

    label(draw, "MINECRAFT 26.3", (28, 837), 15, GOLD)
    label(draw, "Vanilla references", (28, 861), 23)
    refs = (("bricks", "Bricks"), ("stone_bricks", "Stone Bricks"),
            ("oak_planks", "Oak Planks"), ("spruce_planks", "Spruce Planks"),
            ("smooth_stone", "Smooth Stone"), ("grass", "Grass Block"), ("lantern", "Lantern"))
    for i, (name, title) in enumerate(refs):
        x = 224 + 148 * i
        panel(draw, (x, 829, x + 142, 943))
        config = {"model": "preview:block/grass"} if name == "grass" else vanilla_model(name)
        paste(sheet, block_view(preview, config, (78, 78)), (x + 32, 836))
        label(draw, title, (x + 71, 918), 14, MUTED, "mt")
    return sheet


def save_png(path, image):
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def main(client_jar):
    with ZipFile(client_jar) as jar:
        vanilla = Vanilla(jar)
        tiles = block_textures()
        models, states = block_models(vanilla)
        preview = Preview(vanilla, models, tiles)
        icons = {}
        for spec in BLOCKS:
            facing = "east" if spec.shape == "stairs" else "south"
            yaw = -45 if spec.shape == "corner" else 45
            icons[spec.name] = block_view(preview, choose(states, spec.name, facing=facing), (16, 16),
                                          yaw=yaw, margin=1)
        contact = contact_sheet(preview, states, icons)
        scene = scene_sheet(preview, states)

    for name, tile in tiles.items():
        save_png(ASSETS / f"textures/block/{name}.png", tile)
    for name, model in models.items():
        put_json(ASSETS / f"models/block/{name}.json", model)
    for spec in BLOCKS:
        key = patterned_name(spec.name)
        put_json(ASSETS / f"blockstates/{key}.json", {"variants": states[key]})
        put_json(ASSETS / f"items/{key}.json", {
            "model": {"type": "minecraft:model", "model": "beatjap:item/" + key},
        })
        put_json(ASSETS / f"models/item/{key}.json", {
            "parent": "minecraft:item/generated", "textures": {"layer0": "beatjap:item/" + key},
        })
        save_png(ASSETS / f"textures/item/{key}.png", icons[spec.name])

    fragment = ROOT / "_lang_fragment.json"
    translations = json.loads(fragment.read_text(encoding="utf-8")) if fragment.exists() else {}
    for locale, attribute in (("zh_cn", "zh"), ("en_us", "en")):
        translations.setdefault(locale, {}).update({
            "block.beatjap." + patterned_name(spec.name): getattr(spec, attribute) for spec in BLOCKS
        })
    put_json(fragment, translations)
    save_png(ROOT / "_preview/gap_f2.png", contact)
    save_png(ROOT / "_preview/gap_f2_scene.png", scene)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=JAR)
    main(parser.parse_args().client_jar)
