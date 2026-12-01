"""Generate the seven O5 railway block assets and their Minecraft 26.3 previews.

Requires Pillow and the local 26.3 client jar. Run with python -I.
The ballast has a full-height top so the registered block can support vanilla
rail. The crossing pattern is decorative. The signal is a static, two-block
tall model anchored to a single block. Its red face points south before rotation.
"""

import math
import random
import runpy
from argparse import ArgumentParser
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageColor, ImageDraw


TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
ROOFS = runpy.run_path(str(TOOLS / "farm_roof_assets.py"))
stamp = runpy.run_path(str(TOOLS / "glyphs.py"))["stamp"]
ASSETS = ROOFS["ASSETS"]
NEAREST = ROOFS["NEAREST"]
UV = (0, 0, 16, 16)
SEED = 51937
PATTERNS = 4

IVORY = "#e0d6b6"
RED = "#a63a35"
IRON = "#525a55"
WOOD = "#9d784b"
CONCRETE = "#a7a49a"


@dataclass(frozen=True)
class Spec:
    name: str
    zh: str
    en: str
    layout: str

    @property
    def key(self):
        return "o5_" + self.name


SPECS = (
    Spec("ballast_straight", "碎石道床加枕木（直）", "Straight Ballast & Sleepers", "axis"),
    Spec("ballast_crossing", "碎石道床加枕木（交叉）", "Crossing Ballast & Sleepers", "axis"),
    Spec("semaphore_signal", "臂板信号机", "Semaphore Signal", "facing"),
    Spec("platform_iron_truss", "月台雨棚铁桁架", "Platform Canopy Truss", "axis"),
    Spec("concrete_milepost", "混凝土里程碑", "Concrete Kilometer Post", "facing"),
    Spec("wood_direction_sign", "木方向路牌", "Wooden Direction Sign", "facing"),
    Spec("railway_warning_sign", "铁路警示牌", "Railway Warning Sign", "facing"),
)


def wrapped_stroke(image, x, y, color, offsets):
    rgb = ImageColor.getrgb(color)
    for dx, dy in offsets:
        image.putpixel(((x + dx) % 16, (y + dy) % 16), rgb)


def ballast(seed):
    rng = random.Random(seed)
    image = Image.new("RGB", (16, 16), "#77736b")
    for gy in range(0, 16, 4):
        for gx in range(0, 16, 4):
            x, y = gx + rng.randrange(4), gy + rng.randrange(4)
            shadow, mid, light = rng.choice((
                ("#615f59", "#827e75", "#918b80"),
                ("#66615c", "#8a8379", "#989085"),
                ("#676863", "#81817a", "#91918a"),
            ))
            reach = rng.choice((1, 2))
            wrapped_stroke(image, x, y, shadow, [(0, 1), (1, 1), (reach, 0)])
            wrapped_stroke(image, x, y, mid, [(-1, 0), (0, 0), (0, -1), (1, 0)])
            wrapped_stroke(image, x, y, light, [(0, -1)])
    return image


def sleeper(draw, x0, x1, y, phase):
    draw.line((x0, y + 2, x1, y + 2), fill="#5e4c39")
    draw.rectangle((x0, y, x1, y + 1), fill="#7a5a39")
    draw.line((x0 + 1, y, x1 - 1, y), fill="#98734a")
    for x in (x0 + 2, x1 - 2):
        draw.point((x, y + 1), fill="#4e4237")
    if x1 - x0 >= 9:
        draw.line((x0 + 4 + phase, y + 1, x0 + 7 + phase, y + 1), fill="#886341")


def bed_top(index, crossing=False):
    image = ballast(SEED + index)
    draw = ImageDraw.Draw(image)
    if crossing:
        # Longer cross timbers through the center and short perpendicular bearers
        # on the approaches leave a clear opening for the crossing's second axis.
        for y in (5, 9):
            sleeper(draw, 0, 15, y, index % 3)
        image = image.transpose(Image.Transpose.TRANSPOSE)
        draw = ImageDraw.Draw(image)
        for y in (4, 8, 11):
            sleeper(draw, 0, 3, y, 0)
            sleeper(draw, 12, 15, y, 0)
        return image.transpose(Image.Transpose.TRANSPOSE)
    # Match vanilla rail.png's wooden bands so a second set of ties does not
    # appear through the transparent pixels in the installed rail.
    for row, y in enumerate((1, 5, 9, 13)):
        left = 0 if (index + row) % 4 == 0 else 1
        right = 15 if (index + row * 3) % 4 == 1 else 14
        sleeper(draw, left, right, y, index % 3)
    return image


def painted_iron():
    image = Image.new("RGB", (16, 16), IRON)
    draw = ImageDraw.Draw(image)
    draw.line((0, 0, 15, 0), fill="#788078")
    draw.line((0, 2, 9, 2), fill="#626a61")
    draw.line((0, 4, 15, 4), fill="#373f3c")
    draw.line((0, 10, 0, 15), fill="#383e3b")
    draw.line((3, 10, 3, 15), fill="#737a6e")
    draw.line((6, 0, 6, 11), fill="#6a7269")
    draw.line((8, 0, 8, 15), fill="#414944")
    draw.line((11, 1, 11, 7), fill="#626a61")
    for x in (1, 14):
        draw.point((x, 2), fill="#92978b")
        draw.point((x, 3), fill="#3b433e")
    draw.line((9, 5, 13, 5), fill="#79634c")
    draw.point((14, 6), fill="#6c5847")
    return image


def concrete():
    image = Image.new("RGB", (16, 16), CONCRETE)
    draw = ImageDraw.Draw(image)
    draw.line((1, 1, 13, 1), fill="#bcb8ab")
    draw.line((1, 13, 14, 13), fill="#969388")
    draw.line((0, 14, 15, 14), fill="#8b897d")
    draw.line((0, 15, 15, 15), fill="#77786e")
    for x, y, length in ((3, 4, 3), (10, 4, 1), (7, 11, 3), (2, 12, 1), (12, 12, 2)):
        draw.line((x, y, x + length, y), fill="#999588")
    return image


def wood():
    image = Image.new("RGB", (16, 16), WOOD)
    draw = ImageDraw.Draw(image)
    draw.line((0, 1, 15, 1), fill="#c19a61")
    draw.line((0, 13, 15, 13), fill="#755739")
    draw.line((0, 15, 15, 15), fill="#6a4e34")
    for x, y, length, color in (
        (1, 3, 4, "#b18a55"), (9, 3, 6, "#876440"), (1, 6, 6, "#8b6944"),
        (10, 6, 4, "#b18a55"), (7, 10, 8, "#b18a55"), (2, 12, 6, "#8b6944"),
    ):
        draw.line((x, y, x + length - 1, y), fill=color)
    return image


def arm_paint(back=False):
    shade, base, light, stripe = (
        ("#8c8878", "#c4bcaa", "#e4dac2", "#484c46") if back
        else ("#783130", RED, "#c75545", IVORY)
    )
    image = Image.new("RGB", (16, 16), base)
    draw = ImageDraw.Draw(image)
    draw.line((0, 0, 15, 0), fill=light)
    draw.line((0, 3, 15, 3), fill=shade)
    # Opposite sides read upright, so the band is mirrored in the rear UV.
    x = 4 if back else 10
    draw.rectangle((x, 0, x + 2, 3), fill=stripe)
    draw.point((13 if back else 2, 2), fill=shade)
    return image


def railway_textures():
    stone = concrete()
    timber = wood()
    milepost = stone.copy()
    draw = ImageDraw.Draw(milepost)
    draw.rectangle((1, 1, 14, 12), fill="#d3cdbb")
    draw.line((1, 12, 14, 12), fill="#bdb7a7")
    stamp(milepost, "七", (2, 0), "#414440")

    direction = timber.copy()
    draw = ImageDraw.Draw(direction)
    draw.rectangle((11, 2, 15, 12), fill="#81603e")
    draw.line((11, 3, 11, 11), fill="#6a4e34")
    stamp(direction, "驛", (0, 2), "#30251b")
    draw.line((12, 7, 15, 7), fill=IVORY)
    draw.point(((14, 6), (14, 8)), fill=IVORY)
    draw.point(((0, 1), (15, 13)), fill="#554638")

    warning = Image.new("RGB", (16, 16), "#733330")
    draw = ImageDraw.Draw(warning)
    draw.rectangle((1, 1, 14, 14), outline="#c7a889", fill=RED)
    draw.line((3, 3, 8, 3), fill="#b94a40")
    draw.line((9, 13, 13, 13), fill="#903431")
    draw.point(((0, 0), (15, 15)), fill="#5b3931")
    stamp(warning, "止", (2, 2), IVORY)

    lamp = Image.new("RGB", (16, 16), "#363b37")
    draw = ImageDraw.Draw(lamp)
    draw.rectangle((3, 1, 12, 6), fill="#832e2e")
    draw.rectangle((5, 2, 10, 5), fill="#c95c4c")
    draw.line((6, 2, 8, 2), fill="#eb8a65")
    draw.rectangle((3, 9, 12, 14), fill="#384943")
    draw.rectangle((5, 10, 10, 13), fill="#506c62")

    return {
        "iron": painted_iron(), "concrete": stone, "wood": timber,
        "arm": arm_paint(), "arm_back": arm_paint(back=True), "signal_lens": lamp,
        "milepost_face": milepost, "direction_face": direction, "warning_face": warning,
        **{f"ballast_side_{i}": ballast(SEED + 50 + i) for i in range(PATTERNS)},
        **{f"ballast_straight_{i}": bed_top(i) for i in range(PATTERNS)},
        **{f"ballast_crossing_{i}": bed_top(i, crossing=True) for i in range(PATTERNS)},
    }


def face(slot, uv=UV):
    return {"texture": "#" + slot, "uv": uv}


def box(start, end, slot, uv=UV, **faces):
    directions = ("north", "south", "west", "east", "up", "down")
    return {"from": start, "to": end, "faces": {**dict.fromkeys(directions, face(slot, uv)), **faces}}


def model(tiles, parts, *, ao=False):
    return {
        "parent": "minecraft:block/block",
        "ambientocclusion": ao,
        "textures": {"particle": "#" + next(iter(tiles)),
                     **{slot: "beatjap:block/o5_" + name for slot, name in tiles.items()}},
        "elements": parts,
    }


def ballast_model(name, index):
    # The same gravel fills the vertical edges and the solid underside.
    tiles = {"stone": f"ballast_side_{index}", "surface": f"{name}_{index}"}
    element = box((0, 0, 0), (16, 16, 16), "stone", up=face("surface"))
    element["faces"] = {direction: {**data, "cullface": direction}
                        for direction, data in element["faces"].items()}
    return model(tiles, [element], ao=True)


def semaphore_model():
    return model(
        {"iron": "iron", "base": "concrete", "front": "arm", "back": "arm_back", "lens": "signal_lens"},
        [
            box((4, 0, 4), (12, 2, 12), "base", (0, 12, 16, 16),
                up=face("base", (2, 2, 14, 13))),
            box((6.5, 2, 6.5), (9.5, 8, 9.5), "iron", (5, 7, 9, 16)),
            box((7, 8, 7), (9, 31, 9), "iron", (5, 0, 9, 16)),
            box((5.6, 5, 7.75), (6.4, 25, 8.75), "iron", (6, 0, 8, 16)),
            box((3.5, 23, 7.25), (7, 30, 9.5), "iron", (0, 8, 4, 16),
                south=face("lens")),
            box((7, 26, 9), (21, 29.5, 10.5), "front", (0, 0, 16, 4),
                north=face("back", (0, 0, 16, 4)),
                up=face("front", (0, 0, 16, 1)), down=face("front", (0, 3, 16, 4))),
            box((7, 26.65, 10.5), (9, 28.85, 11.4), "iron", (0, 1, 4, 4)),
        ],
    )


def truss_model():
    chord = (0, 0, 16, 5)
    parts = [
        box((0, 2, 6.5), (16, 4, 9.5), "iron", chord),
        box((0, 14, 6.5), (16, 16, 9.5), "iron", chord),
    ]
    for x, z, angle in ((8, 8.15, 45), (8, 7.85, -45)):
        half = 6.8 * math.sqrt(2)
        # A narrow depth offset keeps the overlapping diagonals from z-fighting.
        brace = box((x - half, 8.3, z - .65), (x + half, 9.7, z + .65), "iron", (0, 0, 16, 2))
        brace["rotation"] = {"origin": (x, 9, z), "axis": "z", "angle": angle}
        parts.append(brace)
    return model({"iron": "iron"}, parts)


def milepost_model():
    return model({"concrete": "concrete", "marked": "milepost_face"}, [
        box((4, 0, 4), (12, 2, 12), "concrete", (0, 12, 16, 16),
            up=face("concrete", (2, 2, 14, 12))),
        box((5, 2, 5), (11, 11, 11), "concrete",
            south=face("marked", (0, 0, 16, 15))),
        box((4.5, 11, 4.5), (11.5, 12.5, 11.5), "concrete", (1, 0, 15, 3),
            up=face("concrete", (1, 2, 15, 12))),
    ])


def direction_model():
    return model({"wood": "wood", "lettering": "direction_face", "fastening": "iron"}, [
        box((6.5, 0, 6.5), (9.5, 15, 9.5), "wood", (1, 1, 16, 14),
            north=face("wood", (2, 1, 15, 14)), south=face("wood", (2, 1, 15, 14))),
        box((.5, 7.5, 9), (16, 19, 11), "wood", (0, 1, 16, 14),
            south=face("lettering", (0, 1, 16, 14)), up=face("wood", (0, 0, 16, 2)),
            down=face("wood", (0, 13, 16, 15)), east=face("wood", (0, 2, 3, 13)),
            west=face("wood", (0, 2, 3, 13))),
        box((5.5, 10, 6), (10.5, 12, 6.5), "fastening", (0, 0, 5, 4)),
    ])


def warning_model():
    return model({"iron": "iron", "lettering": "warning_face", "base": "concrete"}, [
        box((5, 0, 5), (11, 1, 11), "base", (0, 12, 16, 16),
            up=face("base", (2, 2, 14, 13))),
        box((7, 1, 7), (9, 15.5, 9), "iron", (5, 0, 9, 16)),
        box((2, 8, 9), (14, 20, 10), "iron", (1, 7, 5, 15), south=face("lettering")),
    ])


def block_assets():
    models, states = {}, {}
    builders = {
        "semaphore_signal": semaphore_model, "platform_iron_truss": truss_model,
        "concrete_milepost": milepost_model, "wood_direction_sign": direction_model,
        "railway_warning_sign": warning_model,
    }
    layouts = {
        "axis": {"axis=z": 0, "axis=x": 90},
        "facing": {"facing=north": 180, "facing=east": 270, "facing=south": 0, "facing=west": 90},
    }
    for spec in SPECS:
        if spec.name.startswith("ballast_"):
            names = [f"{spec.key}_{i}" for i in range(PATTERNS)]
            models.update({name: ballast_model(spec.name, i) for i, name in enumerate(names)})
            rotations = layouts[spec.layout]
        else:
            models[spec.key] = builders[spec.name]()
            names = [spec.key]
            # Straight ballast is authored along Z. Canopy trusses span X.
            rotations = {"axis=x": 0, "axis=z": 90} if spec.layout == "axis" else layouts[spec.layout]
        variants = {}
        for state, angle in rotations.items():
            entries = [{"model": "beatjap:block/" + name, **({"y": angle} if angle else {})}
                       for name in names]
            variants[state] = entries if len(entries) > 1 else entries[0]
        states[spec.key] = variants
    return models, states


def choose(states, name, state=None, index=0):
    variants = states["o5_" + name]
    if state is None:
        state = "facing=south" if "facing=south" in variants else next(iter(variants))
    config = variants[state]
    return config[index % len(config)] if isinstance(config, list) else config


def icon_art(preview, textures, states):
    icons = {
        spec.name: ROOFS["block_sprite"](preview, choose(states, spec.name), (16, 16),
                                        yaw=45, pitch=53, margin=1)
        for spec in SPECS if spec.name.startswith("ballast_")
    }

    truss = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(truss)
    draw.line((2, 5, 13, 11), fill="#363e39", width=2)
    draw.line((13, 5, 2, 11), fill="#363e39", width=2)
    draw.line((2, 4, 13, 10), fill="#777f73")
    draw.line((13, 4, 2, 10), fill="#919689")
    for y in (3, 11):
        draw.rectangle((1, y, 14, y + 2), fill="#3c453f")
        draw.line((1, y, 14, y), fill="#858d80")
        draw.point(((2, y + 1), (13, y + 1)), fill="#9b9d90")
    icons["platform_iron_truss"] = truss

    signal = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(signal)
    draw.rectangle((3, 13, 8, 14), fill="#878478")
    draw.line((3, 13, 8, 13), fill="#b7b1a1")
    draw.rectangle((5, 2, 6, 12), fill=IRON)
    draw.line((5, 2, 5, 12), fill="#818479")
    draw.rectangle((3, 3, 4, 6), fill="#353d36")
    draw.point((3, 3), fill="#e17861")
    draw.rectangle((6, 3, 14, 5), fill=RED)
    draw.line((6, 5, 14, 5), fill="#753130")
    draw.line((11, 3, 11, 5), fill=IVORY)
    icons["semaphore_signal"] = signal

    for name, texture, crop, size, xy, post_color in (
        ("wood_direction_sign", "direction_face", (0, 1, 16, 14), (14, 11), (1, 1), "#674b32"),
        ("railway_warning_sign", "warning_face", (0, 0, 16, 16), (12, 12), (2, 1), IRON),
    ):
        icon = Image.new("RGBA", (16, 16))
        draw = ImageDraw.Draw(icon)
        draw.rectangle((7, 6, 8, 14), fill=post_color)
        draw.line((7, 12, 7, 14), fill="#9b947d")
        icon.paste(textures[texture].crop(crop).resize(size, NEAREST), xy)
        icons[name] = icon

    icon = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(icon)
    draw.rectangle((1, 13, 14, 14), fill="#77786e")
    draw.rectangle((2, 2, 13, 13), fill="#979489")
    draw.rectangle((2, 3, 11, 12), fill="#d3cdbb")
    draw.line((1, 2, 14, 2), fill="#e1dbca")
    stamp(icon, "七", (2, 2), "#414440")
    icons["concrete_milepost"] = icon
    return icons


BACKGROUND = "#252a25"
CARD = "#31382f"
WELL = "#414a40"
INK = "#ece4d0"
MUTED = "#c2bda9"
GOLD = "#e2b570"
label = ROOFS["label"]
paste = ROOFS["paste"]
sprite = ROOFS["block_sprite"]
vanilla_block = ROOFS["vanilla_model"]


def panel(draw, bounds, fill=CARD):
    draw.rounded_rectangle(bounds, radius=9, fill=fill, outline="#51594d")


def rail(preview, shape):
    return preview.vanilla.json("blockstates/rail")["variants"][f"shape={shape}"]


def tiled_view(preview, states, spec):
    rng = random.Random(SEED + 100)
    if spec.name.startswith("ballast_"):
        blocks = [(choose(states, spec.name, index=rng.randrange(PATTERNS)), (x, 0, z))
                  for z in range(3) for x in range(3)]
        return preview.render(blocks, (114, 114), yaw=0, pitch=90, margin=0)
    tall_signal = spec.name == "semaphore_signal"
    row_step = 2 if tall_signal else 1.3 if spec.layout == "facing" else 1
    blocks = [(choose(states, spec.name), (x * (1.4 if tall_signal else 1), y * row_step, 0))
              for y in range(3) for x in range(3)]
    return preview.render(blocks, (114, 114), yaw=0, pitch=0, margin=4)


def track_sample(preview, states, width, height, *, crossing=False):
    blocks = []
    for x in range(3):
        is_center = crossing and x == 1
        name = "ballast_crossing" if is_center else "ballast_straight"
        blocks.append((choose(states, name, "axis=x", x), (x, 0, 0)))
        blocks.append((rail(preview, "east_west"), (x, 1, 0)))
    return preview.render(blocks, (width, height), yaw=35, pitch=44, margin=4)


def contact_sheet(preview, states, icons):
    sheet = Image.new("RGB", (1470, 568), BACKGROUND)
    draw = ImageDraw.Draw(sheet)
    label(draw, "BEATJAP  /  O5", (23, 20), 15, GOLD)
    label(draw, "Railway & wayside signs", (22, 43), 35, INK)
    label(draw, "3 x 3 tiles   /   45° models   /   16 px inventory sprites", (1448, 57), 17, MUTED, "rt")

    for index, spec in enumerate(SPECS):
        x = 22 + index % 4 * 360
        y = 104 + index // 4 * 224
        panel(draw, (x, y, x + 346, y + 208))
        label(draw, spec.en, (x + 14, y + 13), 19, INK)
        panel(draw, (x + 13, y + 47, x + 136, y + 170), WELL)
        paste(sheet, tiled_view(preview, states, spec), (x + 18, y + 52))
        label(draw, "3 x 3", (x + 15, y + 180), 13, MUTED)
        block = sprite(preview, choose(states, spec.name), (139, 126), yaw=45, pitch=32, margin=3)
        paste(sheet, block, (x + 143, y + 45))
        panel(draw, (x + 285, y + 139, x + 332, y + 186), "#8c8b7a")
        paste(sheet, icons[spec.name].resize((40, 40), NEAREST), (x + 289, y + 143))

    x, y = 1102, 328
    panel(draw, (x, y, x + 346, y + 208))
    label(draw, "Vanilla rail over the beds", (x + 14, y + 13), 19, INK)
    for col, crossing in enumerate((False, True)):
        left = x + 13 + 164 * col
        panel(draw, (left, y + 47, left + 155, y + 170), WELL)
        track = track_sample(preview, states, 147, 113, crossing=crossing)
        paste(sheet, track, (left + 4, y + 51))
        label(draw, "Crossing bed" if crossing else "Straight bed",
              (left + 77, y + 180), 13, MUTED, "mt")
    return sheet


def station_blocks(preview, states):
    """A small B19 platform section built from the exported and vanilla models."""
    blocks = {}
    rng = random.Random(SEED + 200)
    grass = {"model": "preview:block/grass"}

    for x in range(14):
        for z in range(10):
            if (x, z) in ((0, 0), (0, 9), (13, 0), (13, 9)):
                continue
            if z == 6:
                name = "ballast_crossing" if x == 2 else "ballast_straight"
                blocks[x, -1, z] = choose(states, name, "axis=x", rng.randrange(PATTERNS))
                blocks[x, 0, z] = rail(preview, "east_west")
            elif x in (2, 3) and z >= 7:
                blocks[x, -1, z] = vanilla_block("gravel" if x == 2 else "andesite")
            elif 4 <= x <= 11 and 1 <= z <= 5:
                block = "stone_bricks" if z == 5 or x in (4, 11) else "smooth_stone"
                blocks[x, -1, z] = vanilla_block(block)
                if z >= 3:
                    blocks[x, 0, z] = vanilla_block("smooth_stone_slab")
            else:
                blocks[x, -1, z] = grass

    stairs = preview.vanilla.json("blockstates/deepslate_tile_stairs")["variants"]
    for x in range(4, 12):
        for z in (0, 1, 2):
            if z in (0, 2) or x in (4, 11):
                for y in range(3):
                    block = "stone_bricks" if y == 0 else "bricks"
                    if y == 0 and z == 2 and x in (4, 10, 11):
                        block = "cracked_stone_bricks"
                    blocks[x, y, z] = vanilla_block(block)
            if z == 1:
                blocks[x, 3, z] = vanilla_block("deepslate_tiles")
                blocks[x, 4, z] = vanilla_block("deepslate_tile_slab")
            else:
                facing = "south" if z == 0 else "north"
                blocks[x, 3, z] = stairs[f"facing={facing},half=bottom,shape=straight"]

    for x in (5, 6, 9, 10):
        blocks[x, 1, 2] = vanilla_block("glass")
        blocks[x, 2, 2] = vanilla_block("spruce_planks")
    blocks[7, 0, 2] = vanilla_block("spruce_door_bottom_left", y=270)
    blocks[7, 1, 2] = vanilla_block("spruce_door_top_left", y=270)
    blocks[7, 2, 2] = vanilla_block("chiseled_stone_bricks")
    blocks[11, 1, 1] = vanilla_block("glass")

    for x in range(4, 11):
        blocks[x, 3, 5] = choose(states, "platform_iron_truss", "axis=x")
        for z in (3, 4, 5):
            blocks[x, 4, z] = vanilla_block("polished_andesite_slab")
        if x in (4, 7, 10):
            blocks[x, 0, 5] = vanilla_block("smooth_stone")
            for y in (1, 2):
                blocks[x, y, 5] = vanilla_block("polished_blackstone_brick_wall_post")
            for z in (3, 4):
                blocks[x, 3, z] = choose(states, "platform_iron_truss", "axis=z")
    for x in (5, 8):
        blocks[x, 2, 5] = vanilla_block("lantern_hanging")

    for x, z in ((0, 4), (1, 1), (1, 8), (3, 0), (12, 2), (13, 4), (13, 8)):
        blocks[x, 0, z] = {"model": "preview:block/short_grass"}

    blocks[11, 0, 7] = choose(states, "semaphore_signal")
    blocks[12, 0, 8] = choose(states, "concrete_milepost")
    blocks[3, 0, 5] = choose(states, "wood_direction_sign")
    blocks[1, 0, 7] = choose(states, "railway_warning_sign")
    blocks[7.4, 0, 7.75] = ROOFS["add_steve"](preview)
    return [(config, position) for position, config in blocks.items()]


def scene_sheet(preview, states):
    sheet = Image.new("RGB", (1536, 790), BACKGROUND)
    draw = ImageDraw.Draw(sheet)
    label(draw, "BEATJAP  /  O5", (24, 20), 15, GOLD)
    label(draw, "Railway station platform", (22, 43), 36, INK)
    label(draw, "B19 station study", (1512, 57), 17, MUTED, "rt")
    panel(draw, (22, 104, 1195, 766), "#556256")
    ROOFS["preview_grass"](preview)
    build = station_blocks(preview, states)
    hero = preview.render(build, (1160, 636), yaw=33, pitch=28, margin=26)
    paste(sheet, hero, (28, 113))
    label(draw, "Vanilla stone, brick & timber  /  Steve at block scale", (42, 736), 16, INK)

    panel(draw, (1214, 104, 1512, 449))
    label(draw, "Railway props at player scale", (1228, 119), 19, INK)
    panel(draw, (1227, 156, 1499, 433), WELL)
    lineup = [(choose(states, name), (x, 0, 0.4)) for name, x in (
        ("railway_warning_sign", 0.1), ("wood_direction_sign", 1.27),
        ("semaphore_signal", 3.55), ("concrete_milepost", 5.1),
    )]
    lineup.append(({"model": "preview:block/steve"}, (2.5, 0, 0.6)))
    for x in range(6):
        for z in range(2):
            materials = ("stone_bricks", "smooth_stone", "spruce_planks")
            lineup.append((vanilla_block(materials[x % 3]), (x, -1, z)))
    prop_study = preview.render(lineup, (266, 269), yaw=27, pitch=22, margin=7)
    paste(sheet, prop_study, (1230, 161))

    panel(draw, (1214, 467, 1512, 766))
    label(draw, "Rail over crossing sleepers", (1228, 480), 19, INK)
    for col, installed in enumerate((False, True)):
        x = 1227 + 141 * col
        panel(draw, (x, 514, x + 131, 702), WELL)
        bed = choose(states, "ballast_crossing", "axis=x", 1)
        blocks = [(bed, (0, 0, 0))]
        if installed:
            blocks.append((rail(preview, "east_west"), (0, 1, 0)))
        track = preview.render(blocks, (122, 137), yaw=28, pitch=58, margin=5)
        paste(sheet, track, (x + 4, 530))
        label(draw, "Bare bed" if not installed else "Rail installed", (x + 65, 679), 13, MUTED, "mt")
    label(draw, "One vanilla rail runs across the crossing bed.", (1229, 734), 13, MUTED)
    return sheet


def main(client_jar):
    textures = railway_textures()
    models, states = block_assets()
    with ZipFile(client_jar) as jar:
        preview = ROOFS["Preview"](ROOFS["Vanilla"](jar), models,
                                   {"o5_" + name: image for name, image in textures.items()})
        icons = icon_art(preview, textures, states)
        contact = contact_sheet(preview, states, icons)
        scene = scene_sheet(preview, states)

    save_png, put_json = ROOFS["save_png"], ROOFS["put_json"]
    for name, image in textures.items():
        save_png(ASSETS / "textures/block" / f"o5_{name}.png", image)
    for key, body in models.items():
        put_json(ASSETS / "models/block" / f"{key}.json", body)
    for spec in SPECS:
        key = spec.key
        put_json(ASSETS / "blockstates" / f"{key}.json", {"variants": states[key]})
        put_json(ASSETS / "models/item" / f"{key}.json",
                 {"parent": "minecraft:item/generated", "textures": {"layer0": "beatjap:item/" + key}})
        put_json(ASSETS / "items" / f"{key}.json",
                 {"model": {"type": "minecraft:model", "model": "beatjap:item/" + key}})
        save_png(ASSETS / "textures/item" / f"{key}.png", icons[spec.name])
    put_json(ROOT / "_lang_fragment.json", {
        locale: {"block.beatjap." + spec.key: getattr(spec, field) for spec in SPECS}
        for locale, field in (("zh_cn", "zh"), ("en_us", "en"))
    })
    save_png(ROOT / "_preview/gap_o5.png", contact)
    save_png(ROOT / "_preview/gap_o5_scene.png", scene)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=ROOFS["CLIENT_JAR"],
                        help="path to the local Minecraft 26.3 client jar")
    main(parser.parse_args().client_jar)
