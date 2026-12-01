"""Generate T2 street paving and civic roof assets for Minecraft 26.3."""

import random
import runpy
from argparse import ArgumentParser
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageColor, ImageDraw


MOD = Path(__file__).resolve().parents[1]
# Reuse the R2 preview renderer so both roofs are compared at the same scale.
R2 = runpy.run_path(str(MOD / "tools/farm_roof_assets.py"))
ASSETS = R2["ASSETS"]
PREFIX = "street_roof_"
TILE = PREFIX + "gray_tube_tile"
FACINGS = {"east": 0, "south": 90, "west": 180, "north": 270}
UV = [0, 0, 16, 16]
NEAREST = Image.Resampling.NEAREST
PATTERNS = range(3)


@dataclass(frozen=True)
class Spec:
    suffix: str
    kind: str
    zh: str
    en: str

    @property
    def key(self):
        return PREFIX + self.suffix


SPECS = (
    Spec("main_flagstone", "paving", "青石板（主街）", "Main Street Flagstones"),
    Spec("alley_flagstone", "paving", "青石板（小巷）", "Alley Flagstones"),
    Spec("brick_paving", "paving", "砖铺路", "Brick Paving"),
    Spec("drain", "drain", "路边排水沟", "Roadside Drain"),
    Spec("gray_tube_tile", "cube", "灰筒瓦", "Gray Tube Tiles"),
    Spec("gray_tube_tile_stairs", "stairs", "灰筒瓦楼梯", "Gray Tube Tile Stairs"),
    Spec("gray_tube_tile_slab", "slab", "灰筒瓦台阶", "Gray Tube Tile Slab"),
    Spec("ridge", "ridge", "正脊", "Main Roof Ridge"),
    Spec("hip_end", "hip_end", "翘角戗脊端", "Upturned Hip Ridge End"),
    Spec("eave", "eave", "带瓦当的檐口", "Medallion Eave"),
)

# Base, joint, deep, shaded, body, worn face, glint.
MAIN = ("#625e53", "#746c5a", "#515955", "#65746f", "#778581", "#8b9890", "#a2aca2")
ALLEY = ("#6e6453", "#82735d", "#515954", "#656f69", "#747f77", "#889187", "#989e8e")
BRICK = ("#64554e", "#726055", "#70524a", "#845f51", "#966c59", "#a97d67", "#b88a72")
# Deep joints through to the light on the crown. The R2 pan tiles are lighter.
CLAY = ("#293033", "#343c40", "#414a4e", "#4b5559", "#576166", "#677176", "#757d7f")


def fill_wrapped(image, x, y, width, height, color):
    rgb = ImageColor.getrgb(color)
    for dy in range(height):
        for dx in range(width):
            image.putpixel(((x + dx) % 16, (y + dy) % 16), rgb)


def flagstones(rows, palette, variation, seed):
    image = Image.new("RGB", (16, 16), palette[0])
    rng = random.Random(seed + variation)
    y = -3
    for row, (height, x, stones) in enumerate(rows):
        if row and variation:
            # Shift a joint inside the tile. Courses across the boundary stay fixed.
            delta = -1 if variation == 1 else 1
            (first_width, first_tone), (second_width, second_tone), *other = stones
            stones = ((first_width + delta, first_tone), (second_width - delta, second_tone), *other)
        for index, (width, tone) in enumerate(stones):
            base = palette[tone]
            fill_wrapped(image, x, y, width - 1, height - 1, base)
            # Long, worn edges and a few irregular chips, with soil in the joints.
            fill_wrapped(image, x + 1, y, width - 3, 1, palette[tone + 1])
            fill_wrapped(image, x + 1, y + height - 2, width - 2, 1, palette[tone - 1])
            fill_wrapped(image, x + width - 2, y + 1, 1, height - 3, palette[tone - 1])
            fill_wrapped(image, x + (row + index) % (width - 1), y + height - 1, 2, 1, palette[1])
            if (row + index) % 2:
                fill_wrapped(image, x, y, 1, 1, palette[1])
            if width >= 6:
                fill_wrapped(image, x + 1, y + 2, width - 4, 1, palette[tone + 1])
                fill_wrapped(image, x + 2, y + 3, width - 5, 1, palette[tone + 1])
            for _ in range(3):
                px = x + rng.randrange(1, width - 1)
                py = y + rng.randrange(1, height - 2)
                if 1 <= px % 16 <= 14 and 1 <= py % 16 <= 14:
                    fill_wrapped(image, px, py, 1, 1, palette[tone + rng.choice((-1, 1))])
            x += width
        y += height
    return image


def brick_paving(variation):
    image = Image.new("RGB", (16, 16), BRICK[0])
    rng = random.Random(2193 + variation)
    for row, start in enumerate((-3, 1, -3, 1)):
        y = row * 4 - 2
        for index in range(2):
            x = start + index * 8
            tone = (4, 5, 4, 4)[(row + index) % 4]
            fill_wrapped(image, x, y, 7, 3, BRICK[tone])
            fill_wrapped(image, x + 1, y, 5, 1, BRICK[tone + 1])
            fill_wrapped(image, x, y + 2, 7, 1, BRICK[tone - 1])
            fill_wrapped(image, x + 6, y + 1, 1, 1, BRICK[tone - 1])
            if row and index:
                fill_wrapped(image, x + rng.choice((1, 3, 4)), y + 1, 2, 1, BRICK[tone - 1])
        fill_wrapped(image, start + row * 3, y + 3, 2, 1, BRICK[1])
    return image


def road_edge(palette):
    image = Image.new("RGB", (16, 16), palette[3])
    draw = ImageDraw.Draw(image)
    for y, shift in ((0, 5), (7, 11), (13, 3)):
        draw.line((0, y, 15, y), fill=palette[2])
        draw.line((0, y + 1, shift - 1, y + 1), fill=palette[4])
        draw.line((shift + 2, y + 1, 15, y + 1), fill=palette[4])
        draw.line((shift, y + 1, shift, y + 4 if y < 13 else 15), fill=palette[2])
    draw.line((0, 0, 15, 0), fill=palette[4])
    return image


def tube_cover(variation):
    """Two broad rolls per block, with laps offset across the slope."""
    image = Image.new("RGB", (16, 16), CLAY[2])
    draw = ImageDraw.Draw(image)
    profiles = ((2, 3, 5, 5, 4, 2, 1, 1), (2, 4, 5, 5, 3, 2, 1, 1))
    for row, profile in enumerate(profiles):
        z = 8 * row
        for lane, shade in enumerate(profile):
            draw.line((0, z + lane, 15, z + lane), fill=CLAY[shade])
        laps = ((2, 10), (5, 13))[row]
        for lap in (laps[0] + variation % 2, laps[1] - variation // 2):
            draw.line((lap, z + 1, lap, z + 5), fill=CLAY[2])
            draw.line((lap, z + 2, lap, z + 3), fill=CLAY[3])
            draw.line((lap + 1, z + 2, lap + 1, z + 3), fill=CLAY[6])
            draw.point((lap + 1, z + 4), fill=CLAY[5])
    rng = random.Random(2107 + variation)
    for lane in (1, 3, 4, 9, 11, 12):
        x = rng.choice((4, 6, 7, 8, 12, 14))
        draw.line((x, lane, x + 1, lane), fill=CLAY[profiles[lane // 8][lane % 8] - 1])
    return image


def tube_fascia():
    side = Image.new("RGB", (16, 16), CLAY[2])
    end = Image.new("RGB", (16, 16), CLAY[2])
    side_draw, end_draw = ImageDraw.Draw(side), ImageDraw.Draw(end)
    for y, shift in ((0, 2), (8, 6)):
        side_draw.line((0, y, 15, y), fill=CLAY[4])
        side_draw.line((0, y + 2, 15, y + 2), fill=CLAY[3])
        side_draw.line((0, y + 7, 15, y + 7), fill=CLAY[1])
        for x in (shift, shift + 8):
            side_draw.line((x, y + 1, x, y + 3), fill=CLAY[1])
        end_draw.line((0, y + 3, 15, y + 3), fill=CLAY[1])
        end_draw.line((0, y + 7, 15, y + 7), fill=CLAY[1])
        for x in (0, 8):
            end_draw.line((x + 1, y + 2, x + 2, y, x + 3, y, x + 5, y + 2), fill=CLAY[4])
            end_draw.line((x + 2, y + 2, x + 4, y + 2), fill=CLAY[0])
    return side, end


def drain_atlas():
    image = Image.new("RGB", (16, 16), "#484d47")
    draw = ImageDraw.Draw(image)
    # Curb top at x=0..3 and a damp, recessed bed between the curbs.
    for x, color in enumerate(("#92978b", "#81897e", "#7b847a", "#535d57")):
        draw.line((x, 0, x, 15), fill=color)
    for x, color in enumerate(("#373e3a", "#454d44", "#50584b", "#50564a",
                               "#57594b", "#4c5046", "#444c43", "#353e38"), 4):
        draw.line((x, 0, x, 15), fill=color)
    for y in (5, 13):
        draw.line((0, y, 3, y), fill="#62695d")
        draw.line((0, y + 1, 2, y + 1), fill="#9ba294")
    for x, y in ((6, 2), (9, 6), (6, 9), (7, 14), (9, 3)):
        draw.line((x, y, x + 1, y), fill="#63604f")
    return image


def cornice_atlas():
    image = Image.new("RGB", (16, 16), CLAY[2])
    draw = ImageDraw.Draw(image)
    # Crown, plinth and a small bevel, in separate atlas strips.
    draw.rectangle((0, 0, 15, 5), fill=CLAY[4])
    draw.line((0, 1, 15, 1), fill=CLAY[5])
    draw.line((0, 5, 15, 5), fill=CLAY[2])
    draw.rectangle((0, 8, 15, 10), fill=CLAY[3])
    draw.line((0, 8, 15, 8), fill=CLAY[5])
    draw.line((0, 10, 15, 10), fill=CLAY[1])
    draw.rectangle((0, 12, 15, 15), fill=CLAY[3])
    draw.line((0, 13, 15, 13), fill=CLAY[4])
    draw.line((0, 15, 15, 15), fill=CLAY[0])
    for x in (3, 11):
        draw.line((x, 0, x, 5), fill=CLAY[2])
        draw.point((x + 1, 2), fill=CLAY[5])
        draw.line((x + 1, 8, x + 1, 9), fill=CLAY[2])
    return image


def medallions():
    image = Image.new("RGB", (16, 16), CLAY[1])
    draw = ImageDraw.Draw(image)
    relief = (
        "..444..",
        ".45345.",
        "4536352",
        "4356532",
        "4536352",
        ".42322.",
        "..222..",
    )
    draw.line((0, 8, 15, 8), fill=CLAY[4])
    draw.line((0, 15, 15, 15), fill=CLAY[0])
    for offset in (-1, 7):
        for y, row in enumerate(relief, 9):
            for x, pixel in enumerate(row, offset):
                if pixel != ".":
                    draw.point((x % 16, y), fill=CLAY[int(pixel)])
    return image


def pattern_key(key, index):
    return f"{key}_v{index + 1}" if index else key


def block_textures():
    textures = {}
    streets = (
        ("main_flagstone", ((8, -4, ((9, 4), (7, 3))), (8, 2, ((8, 4), (8, 4)))), MAIN, 2101),
        ("alley_flagstone", ((5, -2, ((5, 3), (6, 4), (5, 3))),
                             (6, 1, ((6, 4), (4, 3), (6, 3))),
                             (5, -5, ((7, 4), (5, 3), (4, 4)))), ALLEY, 2103),
    )
    for name, rows, palette, seed in streets:
        key = PREFIX + name
        textures[key + "_edge"] = road_edge(palette)
        for index in PATTERNS:
            textures[pattern_key(key, index)] = flagstones(rows, palette, index, seed)
    key = PREFIX + "brick_paving"
    textures[key + "_edge"] = road_edge(BRICK)
    for index in PATTERNS:
        textures[pattern_key(key, index)] = brick_paving(index)
        cover = tube_cover(index)
        textures[pattern_key(TILE, index)] = cover
        for corner in ("inner", "outer"):
            textures[pattern_key(TILE + "_" + corner, index)] = R2["corner_cover"](cover, corner)
    textures[TILE + "_side"], textures[TILE + "_end"] = tube_fascia()
    textures[PREFIX + "drain"] = drain_atlas()
    textures[PREFIX + "ridge"] = cornice_atlas()
    textures[PREFIX + "eave"] = medallions()
    return textures


def asset(key):
    return "beatjap:block/" + key


def configured_model(key, **rotations):
    return {"model": asset(key), **rotations}


def variants(key, **rotations):
    return [configured_model(pattern_key(key, index), **rotations) for index in PATTERNS]


def patterned_model(models, key, parent, top, side, bottom, elements=None):
    models[key] = {
        "parent": "minecraft:block/" + parent,
        "textures": {"top": asset(top), "side": asset(side), "bottom": asset(bottom)},
    }
    if elements is not None:
        models[key]["elements"] = elements
    for index in PATTERNS[1:]:
        models[pattern_key(key, index)] = {
            "parent": asset(key), "textures": {"top": asset(pattern_key(top, index))},
        }


def roof_models(vanilla, models, spec):
    templates = {
        "cube": (("", "cube_bottom_top"),),
        "stairs": (("", "stairs"), ("_inner", "inner_stairs"), ("_outer", "outer_stairs")),
        "slab": (("", "slab"), ("_top", "slab_top")),
    }
    source_models = {}
    for suffix, template in templates[spec.kind]:
        source = "cube" if template == "cube_bottom_top" else template
        elements = deepcopy(vanilla.json(f"models/block/{source}")["elements"])
        for element in elements:
            for direction in ("west", "east"):
                surface = element["faces"].get(direction)
                if surface is not None:
                    surface["texture"] = "#end"
                    if direction == "east":
                        u0, v0, u1, v1 = surface.get("uv", UV)
                        surface["uv"] = [16 - u0, v0, 16 - u1, v1]
        top = TILE + suffix if spec.kind == "stairs" else TILE
        key = spec.key + suffix
        patterned_model(models, key, template, top, TILE + "_side", TILE + "_side", elements)
        models[key]["textures"]["end"] = asset(TILE + "_end")
        source_models[suffix] = key

    if spec.kind == "stairs":
        stairs = vanilla.json("blockstates/stone_brick_stairs")["variants"]
        prefix = "minecraft:block/stone_brick_stairs"
        # The directional tiles follow model rotation. Stone-brick uvlock would
        # hold the courses in world coordinates as the slope changes direction.
        return {state: variants(source_models[config["model"].removeprefix(prefix)],
                                **{axis: config[axis] for axis in ("x", "y") if axis in config})
                for state, config in stairs.items()}
    if spec.kind == "slab":
        slabs = vanilla.json("blockstates/stone_brick_slab")["variants"]
        replacements = {"stone_brick_slab": spec.key, "stone_brick_slab_top": spec.key + "_top",
                        "stone_bricks": TILE}
        shapes = {state: replacements[config["model"].split("/")[-1]] for state, config in slabs.items()}
    else:
        shapes = {"": spec.key}
    # Facing matches the R2 roofs. On slabs it augments the vanilla type state.
    return {f"facing={direction}" + (f",{state}" if state else ""):
            variants(key, **({"y": yaw} if yaw else {}))
            for direction, yaw in FACINGS.items() for state, key in shapes.items()}


def trim_model(textures, elements):
    return {"parent": "minecraft:block/block",
            "textures": {"particle": "#" + next(iter(textures)),
                         **{slot: asset(key) for slot, key in textures.items()}},
            "elements": elements}


def drain_model():
    box = R2["box"]
    base_sides = {side: ("stone", [0, 6, 16, 16]) for side in ("north", "south", "west", "east")}
    elements = [box([0, 0, 0], [16, 10, 16], {**base_sides, "up": ("bed", UV), "down": ("stone", UV)})]
    for x, inner, outer, top in ((0, "east", "west", [0, 0, 4, 16]),
                                 (12, "west", "east", [4, 0, 0, 16])):
        elements.append(box([x, 10, 0], [x + 4, 16, 16], {
            "up": ("bed", top), inner: ("stone", [0, 0, 16, 6]),
            outer: ("stone", [0, 0, 16, 6]), "north": ("stone", [x, 0, x + 4, 6]),
            "south": ("stone", [x, 0, x + 4, 6]),
        }))
    for element in elements:
        for direction in ("north", "south", "down"):
            if direction in element["faces"]:
                element["faces"][direction]["cullface"] = direction
    return trim_model({"stone": PREFIX + "alley_flagstone_edge", "bed": PREFIX + "drain"}, elements)


def cornice_box(start, end, wall, top, cap):
    return R2["box"](start, end, {
        "up": ("ridge", top), "down": ("ridge", top),
        "east": ("ridge", wall), "west": ("ridge", wall),
        "north": ("ridge", cap), "south": ("ridge", cap),
    })


def ridge_model():
    return trim_model({"ridge": PREFIX + "ridge"}, [
        cornice_box([2, 0, 0], [14, 2, 16], [0, 8, 16, 10], [0, 8, 12, 11], [0, 13, 12, 15]),
        cornice_box([5, 2, 0], [11, 7, 16], [0, 0, 16, 5], [0, 0, 6, 4], [4, 0, 10, 5]),
    ])


def hip_end_model():
    # Two overlapping beams form the rising line and narrower upturned tip.
    beam = cornice_box([3.5, 0, -0.5], [12.5, 4, 10.5], [0, 0, 11, 4], [0, 0, 9, 11], [3, 0, 12, 4])
    tip = cornice_box([5, 3, 6.5], [11, 6, 14], [4, 0, 12, 3], [4, 0, 10, 8], [6, 12, 12, 15])
    beam["rotation"] = {"origin": [8, 1, 0], "axis": "x", "angle": -22.5}
    tip["rotation"] = {"origin": [8, 5, 8], "axis": "x", "angle": -45}
    return trim_model({"ridge": PREFIX + "ridge"}, [beam, tip])


def eave_model():
    box = R2["box"]
    return trim_model({"top": TILE, "side": TILE + "_side", "end": TILE + "_end", "discs": PREFIX + "eave"}, [
        box([0, 0, 0], [16, 8, 16], {
            "up": ("top", UV), "down": ("side", UV), "north": ("side", [0, 8, 16, 16]),
            "south": ("side", [0, 8, 16, 16]), "east": ("end", [16, 8, 0, 16]),
            "west": ("discs", [0, 8, 16, 16]),
        }),
        box([-0.75, 7.5, 0], [0, 8, 16], {
            "up": ("top", [0, 0, 1, 16]), "down": ("side", [0, 0, 1, 16]),
            "west": ("discs", [0, 8, 16, 9]), "north": ("side", [0, 8, 1, 9]),
            "south": ("side", [0, 8, 1, 9]),
        }),
    ])


def axis_states(key):
    return {"axis=z": configured_model(key), "axis=x": configured_model(key, y=90)}


def facing_states(key, rotations):
    return {f"facing={facing}": configured_model(key, **({"y": yaw} if yaw else {}))
            for facing, yaw in rotations.items()}


def block_assets(vanilla):
    models, states = {}, {}
    for spec in SPECS:
        key = spec.key
        if spec.kind == "paving":
            patterned_model(models, key, "cube_bottom_top", key, key + "_edge", key + "_edge")
            states[key] = {"": variants(key)}
        elif spec.kind in ("cube", "stairs", "slab"):
            states[key] = roof_models(vanilla, models, spec)
        elif spec.kind in ("drain", "ridge"):
            models[key] = drain_model() if spec.kind == "drain" else ridge_model()
            states[key] = axis_states(key)
        elif spec.kind == "hip_end":
            models[key] = hip_end_model()
            states[key] = facing_states(key, {"south": 0, "west": 90, "north": 180, "east": 270})
        else:
            models[key] = eave_model()
            states[key] = facing_states(key, FACINGS)
    return models, states


DEFAULT_STATES = {
    "cube": "facing=east", "stairs": "facing=west,half=bottom,shape=straight",
    "slab": "facing=east,type=bottom", "drain": "axis=z", "ridge": "axis=z",
    "hip_end": "facing=west", "eave": "facing=west",
}


def choose(states, key, state, index=0):
    config = states[key][state]
    return config[index % len(config)] if isinstance(config, list) else config


BACKGROUND = "#222827"
PANEL = "#303734"
WELL = "#262d2b"
TEXT = "#f0e8d7"
MUTED = "#bcc2b6"
GOLD = "#d9b583"
label = R2["label"]
paste = R2["paste"]


def panel(draw, bounds, fill=PANEL):
    draw.rounded_rectangle(bounds, radius=8, fill=fill, outline="#47504a")


def sprite(preview, config, size, *, yaw=45, pitch=33, margin=3):
    return preview.render(((config, (0, 0, 0)),), size, yaw=yaw, pitch=pitch, margin=margin)


def tiled_view(preview, states, spec):
    rng = random.Random(7213)
    state = DEFAULT_STATES.get(spec.kind, "")
    blocks = ((choose(states, spec.key, state, rng.randrange(3)), (x, 0, z))
              for z in range(3) for x in range(3))
    return preview.render(blocks, (96, 96), yaw=0, pitch=90, margin=0)


def facing_views(sheet, draw, preview, states, kind, x, y):
    key = TILE + "_" + kind
    label(draw, "Stair orientations" if kind == "stairs" else "Slab orientations", (x, y), 19)
    for index, facing in enumerate(("north", "east", "south", "west")):
        state = f"facing={facing}" + (",half=bottom,shape=straight" if kind == "stairs" else ",type=bottom")
        left = x + 127 * index
        panel(draw, (left, y + 35, left + 114, y + 151), WELL)
        config = choose(states, key, state)
        paste(sheet, sprite(preview, config, (102, 86)), (left + 6, y + 42))
        label(draw, facing.title(), (left + 57, y + 133), 13, MUTED, "mt")


def contact_sheet(preview, states, icons):
    sheet = Image.new("RGB", (1510, 756), BACKGROUND)
    draw = ImageDraw.Draw(sheet)
    label(draw, "REGIONMEMES  /  BEATJAP  /  T2", (26, 20), 15, GOLD)
    label(draw, "Street paving & civic roofs", (26, 44), 35)
    label(draw, "3 x 3 tiling     /     45° block views     /     16 px inventory icons", (1484, 59), 17, MUTED, "rt")
    for index, spec in enumerate(SPECS):
        x = 26 + 294 * (index % 5)
        y = 100 + 220 * (index // 5)
        panel(draw, (x, y, x + 282, y + 208))
        label(draw, spec.en, (x + 12, y + 13), 16)
        draw.rectangle((x + 11, y + 47, x + 124, y + 160), fill=WELL, outline="#494f46")
        paste(sheet, tiled_view(preview, states, spec), (x + 20, y + 56))
        state = DEFAULT_STATES.get(spec.kind, "")
        view = sprite(preview, choose(states, spec.key, state), (142, 126))
        paste(sheet, view, (x + 132, y + 40))
        label(draw, "3 x 3", (x + 12, y + 175), 13, MUTED)
        panel(draw, (x + 229, y + 156, x + 267, y + 194), "#a29e91")
        paste(sheet, icons[spec.key].resize((32, 32), NEAREST), (x + 232, y + 159))

    draw.line((26, 551, 1484, 551), fill="#47504a")
    facing_views(sheet, draw, preview, states, "stairs", 26, 573)
    facing_views(sheet, draw, preview, states, "slab", 546, 573)
    label(draw, "Corners & slab heights", (1066, 573), 19)
    details = (
        ("stairs", "facing=west,half=bottom,shape=inner_left", "Inner"),
        ("stairs", "facing=east,half=bottom,shape=outer_right", "Outer"),
        ("slab", "facing=east,type=top", "Top"),
        ("slab", "facing=east,type=double", "Double"),
    )
    for index, (kind, state, name) in enumerate(details):
        x = 1066 + 105 * index
        panel(draw, (x, 608, x + 96, 724), WELL)
        config = choose(states, TILE + "_" + kind, state)
        paste(sheet, sprite(preview, config, (86, 82)), (x + 5, 619))
        label(draw, name, (x + 48, 706), 13, MUTED, "mt")
    return sheet


def gatehouse(preview, states):
    vanilla = R2["vanilla_model"]
    R2["preview_grass"](preview)
    R2["add_window"](preview)
    blocks = {}
    rng = random.Random(2178)

    def place(x, y, z, key, state=""):
        blocks[x, y, z] = choose(states, PREFIX + key, state, rng.randrange(3))

    for x in range(-2, 11):
        for z in range(-2, 10):
            if (x, z) in ((-2, 9), (10, -2)):
                continue
            if z == 5 and -1 <= x <= 9 and x != 4:
                place(x, -1, z, "drain", "axis=x")
            elif (z >= 8 and x >= 3) or (z >= 6 and x >= 7):
                place(x, -1, z, "brick_paving")
            elif z >= 6 or (z == 5 and -1 <= x <= 9):
                place(x, -1, z, "main_flagstone")
            elif 0 <= x <= 8 and 0 <= z <= 5:
                place(x, -1, z, "alley_flagstone")
            else:
                blocks[x, -1, z] = {"model": "preview:block/grass"}

    for x in range(1, 8):
        for z in range(5):
            if x not in (1, 7) and z not in (0, 4):
                continue
            for y in range(3):
                if y == 0:
                    material = "stone_bricks"
                elif x in (1, 7) and z in (0, 4):
                    material = "red_terracotta"
                elif z in (0, 4) and y == 2:
                    material = "spruce_planks"
                elif z == 4:
                    material = "stripped_spruce_log"
                else:
                    material = "tuff_bricks"
                blocks[x, y, z] = vanilla(material)
    for x in (1, 7):
        for z in range(1, 4):
            blocks[x, 3, z] = vanilla("spruce_planks")
    blocks[4, 0, 4] = vanilla("spruce_door_bottom_left", y=270)
    blocks[4, 1, 4] = vanilla("spruce_door_top_left", y=270)
    for x in (2, 6):
        blocks[x, 1, 4] = {"model": "preview:block/window", "y": 270}
    for x in (3, 5):
        blocks[x, 2, 5] = vanilla("lantern_hanging")

    corners = {(0, 0): "outer_left", (0, 4): "outer_right", (8, 0): "outer_right", (8, 4): "outer_left"}
    for x in range(9):
        for z, facing in ((0, "south"), (4, "north")):
            shape = corners.get((x, z), "straight")
            place(x, 3, z, "gray_tube_tile_stairs", f"facing={facing},half=bottom,shape={shape}")
        for z, facing in ((1, "south"), (3, "north")):
            if x in (0, 8):
                side = "east" if x == 0 else "west"
                # Fit the shorter hip returns between the low eave and high pitch.
                place(x, 4, z, "gray_tube_tile_slab", f"facing={side},type=bottom")
            else:
                place(x, 4, z, "gray_tube_tile_stairs", f"facing={facing},half=bottom,shape=straight")
        if x in (0, 8):
            side = "east" if x == 0 else "west"
            outward = "west" if x == 0 else "east"
            place(x, 4, 2, "gray_tube_tile_stairs", f"facing={side},half=bottom,shape=straight")
            for z in (-1, 5):
                place(x, 3, z, "hip_end", f"facing={outward}")
        else:
            place(x, 4, 2, "gray_tube_tile", "facing=north")
            place(x, 5, 2, "ridge", "axis=x")
            place(x, 3, -1, "eave", "facing=south")
            place(x, 3, 5, "eave", "facing=north")

    blocks[5.55, 0, 7.25] = R2["add_steve"](preview)
    return ((config, position) for position, config in blocks.items())


def scene_sheet(preview, states):
    sheet = Image.new("RGB", (1460, 853), BACKGROUND)
    draw = ImageDraw.Draw(sheet)
    label(draw, "REGIONMEMES  /  BEATJAP  /  T2", (26, 20), 15, GOLD)
    label(draw, "County gatehouse", (26, 44), 35)
    label(draw, "Minecraft 26.3     /     Steve at block scale", (1434, 59), 17, MUTED, "rt")
    panel(draw, (26, 102, 1105, 827), WELL)
    scene = preview.render(gatehouse(preview, states), (1078, 696), yaw=34, pitch=37, margin=29)
    paste(sheet, scene, (27, 108))
    panel(draw, (1123, 102, 1434, 827))
    label(draw, "Vanilla materials", (1142, 122), 21)
    for index, (model, title) in enumerate((
        ("stone_bricks", "Stone Bricks"), ("bricks", "Bricks"),
        ("spruce_planks", "Spruce Planks"), ("smooth_stone", "Smooth Stone"),
        ("deepslate_tiles", "Deepslate Tiles"), ("lantern", "Lantern"),
    )):
        x, y = 1142 + 142 * (index % 2), 163 + 139 * (index // 2)
        panel(draw, (x, y, x + 128, y + 124), WELL)
        config = R2["vanilla_model"](model)
        paste(sheet, sprite(preview, config, (98, 88)), (x + 15, y + 10))
        label(draw, title, (x + 64, y + 104), 14, MUTED, "mt")

    draw.line((1142, 587, 1415, 587), fill="#525b50")
    label(draw, "Roof tile comparison", (1142, 607), 20)
    with Image.open(ASSETS / "textures/block/farm_roof_gray_tile_cover.png") as r2_cover:
        covers = (preview.texture(asset(TILE)), r2_cover.convert("RGBA"))
    for index, (cover, title) in enumerate(zip(covers, ("T2  Gray tube tiles", "R2  Gray pan tiles"))):
        x = 1142 + index * 142
        paste(sheet, cover.resize((112, 112), NEAREST), (x, 650))
        label(draw, title, (x, 778), 14, MUTED)
    return sheet


def main(client_jar):
    textures = block_textures()
    with ZipFile(client_jar) as jar:
        vanilla = R2["Vanilla"](jar)
        models, states = block_assets(vanilla)
        preview = R2["Preview"](vanilla, models, textures)
        icons = {spec.key: sprite(preview, choose(states, spec.key, DEFAULT_STATES.get(spec.kind, "")),
                                  (16, 16), margin=1) for spec in SPECS}
        contact = contact_sheet(preview, states, icons)
        scene = scene_sheet(preview, states)

    save_png, put_json = R2["save_png"], R2["put_json"]
    for key, image in textures.items():
        save_png(ASSETS / "textures/block" / f"{key}.png", image)
    for key, model in models.items():
        put_json(ASSETS / "models/block" / f"{key}.json", model)
    for spec in SPECS:
        key = spec.key
        put_json(ASSETS / "blockstates" / f"{key}.json", {"variants": states[key]})
        put_json(ASSETS / "items" / f"{key}.json",
                 {"model": {"type": "minecraft:model", "model": "beatjap:item/" + key}})
        put_json(ASSETS / "models/item" / f"{key}.json",
                 {"parent": "minecraft:item/generated", "textures": {"layer0": "beatjap:item/" + key}})
        save_png(ASSETS / "textures/item" / f"{key}.png", icons[key])
    put_json(MOD.parent / "_lang_fragment.json", {
        locale: {"block.beatjap." + spec.key: getattr(spec, name) for spec in SPECS}
        for locale, name in (("zh_cn", "zh"), ("en_us", "en"))
    })
    save_png(MOD.parent / "_preview/gap_t2.png", contact)
    save_png(MOD.parent / "_preview/gap_t2_scene.png", scene)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=R2["CLIENT_JAR"], help="Minecraft 26.3 client jar")
    main(parser.parse_args().client_jar)
