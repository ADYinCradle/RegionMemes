"""Generate the E4 factory and harbor assets and their Minecraft 26.3 previews."""

import json
import math
import random
from argparse import ArgumentParser
from dataclasses import dataclass, field
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont, ImageOps


MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parent
ASSETS = MOD / "src/main/resources/assets/beatjap"
CLIENT = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
PREFIX = "e4_"
NEAREST = Image.Resampling.NEAREST
FACINGS = {"south": 0, "west": 90, "north": 180, "east": 270}

# Reuse the repository's 26.3 model resolver, UV rasterizer and skin preview.
# Isolated Python deliberately omits the script directory from its import path.
_preview = run_path(str(Path(__file__).with_name("shikumen_assets.py")))
Vanilla, Preview, box, face, put_json, steve_model = (
    _preview[key] for key in ("Vanilla", "Preview", "box", "face", "put_json", "steve_model")
)


@dataclass
class Spec:
    name: str
    zh: str
    en: str
    state: dict
    models: dict
    swatches: tuple[str, ...]
    tiles: dict[str, Image.Image] = field(default_factory=dict)
    pose: str = ""


BRICK = "smoke_blackened_brick"
CHIPPED = BRICK + "_chipped"
WINDOW = "iron_frame_window"
SKYLIGHT = "sawtooth_skylight"
STEEL = "naval_grey_steel"
RUST = STEEL + "_rusted"
DECK = "ship_deck"
DOCK = "dock_ashlar"
WET = DOCK + "_wet"
BOLLARD = "mooring_bollard"
STONEWORK = "ishigaki"
QUOIN = STONEWORK + "_quoin"
MOSS = STONEWORK + "_mossy"
STAIRS = BRICK + "_stairs"
SLAB = DOCK + "_slab"
WALL = STONEWORK + "_wall"


@dataclass(frozen=True)
class StonePalette:
    mortar: str
    shade: str
    body: tuple[str, ...]
    bevel: str
    mark: str


CLAY = StonePalette("#66544a", "#623a30", ("#945b49", "#865242", "#8e5140"), "#a56c55", "#794635")
GRANITE = StonePalette("#555956", "#666a66", ("#818580", "#797f7a", "#858782"), "#92968c", "#707670")
WET_GRANITE = StonePalette("#414a4a", "#4d5758", ("#656f6e", "#606a69", "#6b7471"), "#7b8782", "#556361")
FIELDSTONE = StonePalette("#4f5049", "#62625a", ("#7e8074", "#787970", "#89877b"), "#979588", "#6c7064")

BRICK_COURSES = ((0, (0, 8)), (4, (4, 12)), (8, (1, 9)), (12, (5, 13)))
DOCK_COURSES = ((0, (2, 11)), (8, (6, 15)))
STONE_COURSES = ((0, (1, 8, 14)), (5, (4, 12)), (11, (0, 7, 15)))
QUOIN_COURSES = ((0, (2, 8)), (5, (1, 5)), (11, (0, 9)))


def wrapped_run(draw, x, y, length, color):
    draw.point([((x + step) % 16, y % 16) for step in range(length)], fill=color)


def masonry(palette, courses, seed):
    image = Image.new("RGB", (16, 16), palette.mortar)
    draw = ImageDraw.Draw(image)
    rng = random.Random(seed)
    bottoms = [row for row, _ in courses[1:]] + [16]
    for (top, joints), bottom in zip(courses, bottoms):
        for index, (left, right) in enumerate(zip(joints, (*joints[1:], joints[0] + 16))):
            width = right - left - 1
            if width < 1:
                continue
            body = palette.body[(top + index * 2) % len(palette.body)]
            for y in range(top + 1, bottom - 1):
                wrapped_run(draw, left + 1, y, width, body)
            wrapped_run(draw, left + 1, bottom - 1, width, palette.shade)
            wrapped_run(draw, left + 1, top + 1, max(1, width - 2), palette.bevel)
            for _ in range(2 if width > 6 else 1):
                x = left + rng.randrange(1, width + 1)
                length = min(rng.randrange(1, 4), right - x)
                y = rng.randrange(top + 2, bottom - 1)
                for dx in range(length):
                    if 1 <= (x + dx) % 16 <= 14:
                        draw.point(((x + dx) % 16, y), fill=palette.mark)
    return image


def soot_brick(variation, chipped=False):
    image = masonry(CLAY, BRICK_COURSES, 640 + variation)
    draw = ImageDraw.Draw(image)
    stains = (
        ((2, 2, 3), (10, 3, 4), (8, 6, 3), (4, 10, 3), (11, 14, 3)),
        ((4, 3, 3), (6, 6, 3), (10, 10, 4), (2, 11, 4), (7, 14, 2)),
        ((10, 2, 4), (1, 6, 3), (6, 7, 3), (4, 10, 2), (7, 15, 4)),
    )
    for x, y, length in stains[variation]:
        wrapped_run(draw, x, y, length, "#75483b" if y % 4 == 2 else "#694034")
    for x, y in ((7, 1), (12, 6), (2, 9), (13, 14)):
        draw.point((x, y), fill=CLAY.mark)
    if chipped:
        for x, y in ((5, 5), (10, 9), (8, 13)):
            draw.line((x, y, x + 2, y), fill="#594037")
            draw.line((x, y + 1, x + 1, y + 1), fill="#a56c55")
            draw.point((x, y + 2), fill="#693f34")
    return image


def dock_stone(variation, wet=False):
    image = masonry(WET_GRANITE if wet else GRANITE, DOCK_COURSES, 1107 + variation)
    draw = ImageDraw.Draw(image)
    highlights = ((6, 2, 2), (13, 3, 2), (8, 10, 3), (2, 13, 2))
    for x, y, length in highlights:
        wrapped_run(draw, x, y + variation % 2, length, "#82918b" if wet else "#96988d")
    if wet:
        for x, y, length in ((4, 5, 5), (10, 12, 4), (2, 14, 3)):
            wrapped_run(draw, x, y, length, "#596668")
    return image


def fieldstone(variation, moss=False):
    image = masonry(FIELDSTONE, STONE_COURSES, 1912 + variation)
    draw = ImageDraw.Draw(image)
    # Vary the arrises on the largest stones; leave the coursing intact.
    for x, y, length in ((2, 1, 2), (9, 4, 2), (5, 6, 2), (2, 12, 2), (12, 15, 2)):
        wrapped_run(draw, x, y, length, "#777a6f")
    for x, y in ((2, 1), (13, 4), (5, 6), (11, 10), (8, 12), (1, 15)):
        draw.point((x, y), fill=FIELDSTONE.mortar)
    for x, y in ((3, 2), (10, 2), (8, 7), (14, 7), (2, 13), (12, 13)):
        draw.line((x, y, x + 1, y), fill="#898b7e")
    if moss:
        patches = (
            ((1, 2, 4), (12, 5, 3), (6, 11, 5), (13, 14, 2)),
            ((6, 1, 3), (2, 6, 6), (11, 10, 4), (4, 14, 3)),
            ((11, 2, 4), (4, 5, 4), (11, 11, 4), (1, 13, 3)),
        )
        for x, y, length in patches[variation]:
            wrapped_run(draw, x, y, length, "#5e664b")
            wrapped_run(draw, x, y + 1, max(1, length - 2), "#707954")
            wrapped_run(draw, x + 1, y + 2, min(2, length - 1), "#818961")
            if length > 3:
                wrapped_run(draw, x + 3, y - 1, 1, "#6a7550")
    return image


def quoin_tiles():
    image = masonry(FIELDSTONE, QUOIN_COURSES, 2164)
    draw = ImageDraw.Draw(image)
    for top, bottom in ((0, 5), (5, 11), (11, 16)):
        draw.line((15, top + 1, 15, bottom - 2), fill="#a49f90")
        draw.line((14, top + 2, 14, bottom - 2), fill="#8c8c80")
    return image, image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)


def steel_tile(variation, rusted=False):
    image = Image.new("RGB", (16, 16), "#697b87")
    draw = ImageDraw.Draw(image)
    draw.line((0, 0, 15, 0), fill="#4e5d69")
    draw.line((0, 0, 0, 15), fill="#4e5d69")
    draw.line((1, 1, 15, 1), fill="#7a8b97")
    draw.line((1, 2, 1, 15), fill="#728490")
    for x, y in ((2, 3), (13, 3), (2, 13), (13, 13)):
        draw.point((x, y), fill="#4f606b")
        draw.point((x, y - 1), fill="#8899a3")
    draw.line((5, 5, 10, 5), fill="#70828e")
    draw.line((5, 6, 7, 6), fill="#70828e")
    draw.line((8, 10, 11, 10), fill="#637580")
    draw.line((5, 14, 7, 14), fill="#647681")
    if rusted:
        stains = (((2, 2, 4), (11, 12, 3)), ((10, 2, 5), (2, 11, 2)), ((2, 6, 3), (10, 12, 4)))
        for x, y, length in stains[variation]:
            wrapped_run(draw, x, y, length, "#785c50")
            wrapped_run(draw, x, y + 1, max(1, length - 2), "#8d654d")
            draw.point((x + 1, y + 2), fill="#a37455")
            draw.point((x, y + 2), fill="#73574c")
    return image


def deck_tiles():
    wood = Image.new("RGB", (16, 16), "#A68A5B")
    draw = ImageDraw.Draw(wood)
    rng = random.Random(2603)
    for y, joint in ((0, 6), (4, 14), (8, 3), (12, 10)):
        wrapped_run(draw, 0, y, 16, "#816b4a")
        wrapped_run(draw, 0, y + 1, 16, "#b59b6b")
        draw.line((joint, y + 1, joint, y + 3), fill="#92764f")
        for x in (1, 8, 12):
            wrapped_run(draw, x + rng.randrange(-1, 2), y + rng.randrange(2, 4),
                        rng.randrange(2, 5), "#9d8055")
    top = wood.copy()
    draw = ImageDraw.Draw(top)
    draw.line((0, 0, 0, 15), fill="#775642")
    draw.line((1, 0, 1, 15), fill="#b38357")
    draw.point([(1, y) for y in (2, 7, 12)], fill="#c8a070")
    return top, wood


def glazing(roof=False):
    image = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(image)
    dark, metal, light, glass = "#2d3438", "#49555a", "#66767a", "#9eb9bd"
    draw.rectangle((0, 0, 15, 15), outline=dark)
    draw.line((0, 0, 15, 0), fill=light)
    draw.line((0, 1, 0, 14), fill=metal)
    for x in ((5, 10) if roof else (7,)):
        draw.line((x, 1, x, 14), fill=dark)
        draw.point((x, 1), fill=light)
    y = 9 if not roof else 11
    draw.line((1, y, 14, y), fill=metal)
    draw.line((1, y + 1, 14, y + 1), fill=dark)
    draw.point([(2, 4), (3, 3), (13, 7), (12, 8)], fill=glass)
    draw.point([(3, 2), (13, 6), (2, 12), (12, 12)], fill="#779594")
    return image


def roof_tile():
    image = Image.new("RGB", (16, 16), "#505d61")
    draw = ImageDraw.Draw(image)
    for x in (0, 5, 10, 15):
        draw.line((x, 0, x, 15), fill="#3f494c")
        if x < 15:
            draw.line((x + 1, 0, x + 1, 15), fill="#626f74")
    for x, y, length in ((3, 3, 5), (8, 8, 4), (13, 1, 5), (3, 12, 3), (13, 10, 4)):
        draw.line((x, y, x, y + length - 1), fill="#566468")
    draw.line((0, 0, 15, 0), fill="#626c70")
    draw.line((0, 15, 15, 15), fill="#353f43")
    return image


def bollard_atlas():
    image = Image.new("RGB", (16, 16), "#414749")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 9, 5), fill="#565e60")  # cap top, 10 × 6
    draw.line((0, 0, 9, 0), fill="#6c7576")
    draw.line((1, 5, 8, 5), fill="#303638")
    draw.rectangle((0, 6, 9, 9), fill="#4a5052")  # cap side, 10 × 4
    draw.line((0, 6, 9, 6), fill="#687173")
    draw.line((0, 9, 9, 9), fill="#303638")
    draw.line((1, 8, 3, 8), fill="#6e584b")
    draw.rectangle((0, 10, 7, 15), fill="#565c5b")  # foot, 8 × 6
    draw.line((0, 10, 7, 10), fill="#676e6b")
    for x, y in ((1, 11), (6, 11), (1, 14), (6, 14)):
        draw.point((x, y), fill="#323839")
    draw.rectangle((10, 0, 15, 4), fill="#4b5456")  # shaft, 6 × 5
    draw.line((11, 0, 11, 3), fill="#626b6b")
    draw.line((10, 4, 15, 4), fill="#343b3e")
    draw.rectangle((10, 8, 15, 9), fill="#555c5b")  # foot side, 6 × 2
    draw.line((10, 9, 15, 9), fill="#32383a")
    return image


def resource(name):
    return "beatjap:block/" + PREFIX + name


def state_model(name, **options):
    return {"model": resource(name), **options}


def cube(tile, **faces):
    return {"parent": "minecraft:block/cube_all", "textures": {
        "all": resource(tile), **{side: resource(name) for side, name in faces.items()},
    }}


def cube_spec(name, zh, en, images):
    tiles = {name if index == 0 else f"{name}_{index + 1}": tile
             for index, tile in enumerate(images)}
    choices = [state_model(key) for key in tiles]
    state = {"variants": {"": choices[0] if len(choices) == 1 else choices}}
    return Spec(name, zh, en, state, {key: cube(key) for key in tiles}, tuple(tiles), tiles)


def shaped_spec(vanilla, name, zh, en, original, material, suffixes, pose):
    # Copy the 26.3 property selectors, multipart rules, rotations and UV locks.
    model_names = {original + suffix: name + suffix for suffix in suffixes}
    if original == "stone_brick_slab":
        model_names["stone_bricks"] = material

    def remap(entry):
        return {**entry, "model": resource(model_names[entry["model"].rsplit("/", 1)[-1]])}

    state = vanilla.state(original)
    if "variants" in state:
        state["variants"] = {key: remap(entry) for key, entry in state["variants"].items()}
    else:
        for part in state["multipart"]:
            part["apply"] = remap(part["apply"])
    models = {}
    for suffix in suffixes:
        template = vanilla.block(original + suffix)
        models[name + suffix] = {**template, "textures": dict.fromkeys(template["textures"], resource(material))}
    return Spec(name, zh, en, state, models, (material,), pose=pose)


def element_model(tiles, *elements, **options):
    textures = {key: resource(name) for key, name in tiles.items()}
    return {"parent": "minecraft:block/block", "textures": {
        "particle": next(iter(textures.values())), **textures,
    }, "elements": elements, **options}


def set_faces(start, end, material, top, side, endgrain):
    faces = {"up": face(material, top), "down": face(material, top)}
    for direction in ("south", "north"):
        faces[direction] = face(material, side)
    for direction in ("east", "west"):
        faces[direction] = face(material, endgrain)
    return box(start, end, material, faces)


def panel(z0, z1, height):
    faces = {
        "south": face("glass"), "north": face("glass"),
        "up": face("glass", (0, 0, 16, 1)), "down": face("glass", (0, 15, 16, 16)),
        "west": face("glass", (0, 0, 1, 16)), "east": face("glass", (15, 0, 16, 16)),
    }
    return box((0, 0, z0), (16, height, z1), "glass", faces)


def oriented_spec(name, zh, en, model, images):
    state = {"variants": {f"facing={direction}": state_model(name, **({"y": angle} if angle else {}))
                          for direction, angle in FACINGS.items()}}
    return Spec(name, zh, en, state, {name: model}, tuple(images), images, "facing=south")


def fitting_specs():
    window = element_model({"glass": WINDOW}, panel(7, 9, 16), ambientocclusion=False)
    yield oriented_spec(WINDOW, "黑铁框大窗", "Black Iron-Framed Window", window, {WINDOW: glazing()})

    roof = SKYLIGHT + "_roof"
    # One 45° roof plate over one upright glazing panel. The rotated plate stays within a block.
    half_run = 7 * math.sqrt(2)
    slope = box((0, 8, 8 - half_run), (16, 8 + math.sqrt(2), 8 + half_run), "roof", {
        "up": face("roof"), "down": face("roof"),
        "north": face("roof", (0, 0, 16, 1)), "south": face("roof", (0, 15, 16, 16)),
        "west": face("roof", (0, 0, 16, 1)), "east": face("roof", (0, 15, 16, 16)),
    })
    slope["rotation"] = {"origin": [8, 8, 8], "axis": "x", "angle": -45, "rescale": False}
    skylight = element_model({"roof": roof, "glass": SKYLIGHT}, slope, panel(14, 16, 15), ambientocclusion=False)
    yield oriented_spec(SKYLIGHT, "锯齿天窗", "Sawtooth Skylight", skylight,
                        {roof: roof_tile(), SKYLIGHT: glazing(roof=True)})

    foot = set_faces((4, 0, 5), (12, 2, 11), "iron", (0, 10, 8, 16), (10, 8, 16, 10), (10, 8, 16, 10))
    shaft = set_faces((6, 2, 6), (10, 7, 10), "iron", (10, 0, 14, 4), (10, 0, 14, 5), (12, 0, 16, 5))
    cap = set_faces((3, 7, 5), (13, 10, 11), "iron", (0, 0, 10, 6), (0, 6, 10, 10), (2, 6, 8, 10))
    yield oriented_spec(BOLLARD, "系缆桩", "Mooring Bollard", element_model({"iron": BOLLARD}, foot, shaft, cap),
                        {BOLLARD: bollard_atlas()})


def specs(vanilla):
    yield cube_spec(BRICK, "军工厂烟熏红砖", "Smoke-Blackened Factory Brick", [soot_brick(i) for i in range(3)])
    yield cube_spec(CHIPPED, "军工厂烟熏红砖（破损）", "Chipped Factory Brick", [soot_brick(0, chipped=True)])
    yield from fitting_specs()
    yield cube_spec(STEEL, "海军灰钢板（标准）", "Naval Grey Steel Plate", [steel_tile(0)])
    yield cube_spec(RUST, "海军灰钢板（锈）", "Rusted Naval Grey Steel Plate",
                    [steel_tile(i, rusted=True) for i in range(3)])
    deck_top, deck_wood = deck_tiles()
    deck_side = DECK + "_side"
    yield oriented_spec(DECK, "舰甲板", "Ship Deck", cube(deck_side, up=DECK), {DECK: deck_top, deck_side: deck_wood})
    yield cube_spec(DOCK, "码头条石（干）", "Dry Quay Ashlar", [dock_stone(i) for i in range(3)])
    yield cube_spec(WET, "码头条石（湿）", "Wet Quay Ashlar", [dock_stone(i, wet=True) for i in range(3)])
    yield cube_spec(STONEWORK, "石垣（平砌）", "Coursed Ishigaki", [fieldstone(i) for i in range(3)])
    quoin, other_face = quoin_tiles()
    mirrored = QUOIN + "_east"
    corner = cube(STONEWORK, south=QUOIN, east=mirrored)
    yield oriented_spec(QUOIN, "石垣（角石）", "Ishigaki Quoin", corner, {QUOIN: quoin, mirrored: other_face})
    yield cube_spec(MOSS, "石垣（长苔）", "Mossy Ishigaki", [fieldstone(i, moss=True) for i in range(3)])
    yield shaped_spec(vanilla, STAIRS, "军工厂烟熏红砖楼梯", "Factory Brick Stairs",
                      "brick_stairs", BRICK, ("", "_inner", "_outer"), "facing=north,half=bottom,shape=straight")
    yield shaped_spec(vanilla, SLAB, "码头条石台阶", "Quay Ashlar Slab", "stone_brick_slab", DOCK,
                      ("", "_top"), "type=bottom")
    yield shaped_spec(vanilla, WALL, "石垣墙", "Ishigaki Wall", "stone_brick_wall", STONEWORK,
                      ("_post", "_side", "_side_tall", "_inventory"), "_inventory")


def preview_pose(spec):
    if spec.name == WALL:
        return state_model(WALL + spec.pose)
    entry = spec.state["variants"][spec.pose]
    return entry[0] if isinstance(entry, list) else entry


def text(draw, xy, label, size, color="#ede9e0", **options):
    draw.text(xy, label, fill=color, font=ImageFont.load_default(size=size), **options)


def paste(canvas, sprite, xy):
    canvas.paste(sprite, xy, sprite if sprite.mode == "RGBA" else None)


def center(canvas, sprite, xy):
    paste(canvas, sprite, (xy[0] - sprite.width // 2, xy[1] - sprite.height // 2))


def model_sprite(preview, state, size, yaw=45, pitch=30):
    entries = state if isinstance(state, tuple) else (state,)
    sprite = preview.render([((0, 0, 0), entry) for entry in entries], (216, 216), (108, 148), 5.5, yaw, pitch)
    sprite = sprite.crop(sprite.getbbox())
    sprite.thumbnail(size, NEAREST)
    return sprite


def inventory_icon(preview, spec):
    icon = Image.new("RGBA", (16, 16))
    yaw = 22 if spec.name == WINDOW else 45
    pitch = 48 if spec.name == SKYLIGHT else 28
    sprite = model_sprite(preview, preview_pose(spec), (14, 14), yaw, pitch)
    icon.paste(sprite, ((16 - sprite.width) // 2, (16 - sprite.height) // 2))
    return icon


def tiled_sample(preview, spec):
    if spec.name == BOLLARD:
        sprite = model_sprite(preview, preview_pose(spec), (13, 13), pitch=62)
        tile = Image.new("RGBA", (16, 16))
        center(tile, sprite, (8, 8))
        tiles = [tile]
    else:
        keys = spec.swatches if "" in spec.state.get("variants", {}) else spec.swatches[:1]
        tiles = [preview.tile(resource(key)) for key in keys]
    sample = Image.new("RGBA", (48, 48))
    order = (0, 2, 1, 1, 0, 2, 2, 1, 0)
    for index, choice in enumerate(order):
        sample.paste(tiles[choice % len(tiles)], (16 * (index % 3), 16 * (index // 3)))
    return sample.resize((144, 144), NEAREST)


BACKGROUND = "#1c2429"
PANEL = "#29343a"
INSET = "#202b31"
LINE = "#415057"
MUTED = "#aebdc0"
GOLD = "#d0ad78"


def framed_sample(draw, x, y, width, height):
    draw.rectangle((x - 1, y - 1, x + width, y + height), fill=INSET, outline=LINE)


def asset_card(canvas, draw, preview, spec, icon, x, y):
    draw.rectangle((x, y, x + 330, y + 191), fill=PANEL, outline=LINE)
    text(draw, (x + 12, y + 10), spec.en, 17)
    framed_sample(draw, x + 12, y + 34, 144, 144)
    paste(canvas, tiled_sample(preview, spec), (x + 12, y + 34))
    pitch = 48 if spec.name == SKYLIGHT else 30
    sprite = model_sprite(preview, preview_pose(spec), (100, 120), pitch=pitch)
    center(canvas, sprite, (x + 215, y + 105))
    framed_sample(draw, x + 270, y + 81, 48, 48)
    paste(canvas, icon.resize((48, 48), NEAREST), (x + 270, y + 81))


def orientation_strip(canvas, draw, preview, assets, y):
    for col, name in enumerate((STAIRS, SLAB, WALL)):
        x = 20 + col * 454
        draw.rectangle((x, y, x + 440, y + 137), fill=PANEL, outline=LINE)
        text(draw, (x + 11, y + 10), assets[name].en, 16)
        if name == WALL:
            parts = wall_parts(assets[WALL])
            post = parts["up", "true"]
            samples = ((post,), (post, parts["east", "low"]), (post, parts["north", "low"], parts["south", "tall"]))
            views = [(label, sample, 45) for label, sample in zip(("Post", "Low", "Low + tall"), samples)]
        elif name == STAIRS:
            variants = assets[name].state["variants"]
            views = [(direction.title(), variants[f"facing={direction},half=bottom,shape=straight"], 45)
                     for direction in ("north", "east", "south", "west")]
        else:
            views = [(label, preview_pose(assets[name]), yaw)
                     for label, yaw in zip(("NE", "SE", "SW", "NW"), (135, 45, -45, -135))]
        for index, (label, state, yaw) in enumerate(views):
            position = x + 54 + index * 105
            center(canvas, model_sprite(preview, state, (75, 72), yaw), (position, y + 70))
            text(draw, (position, y + 120), label, 13, MUTED, anchor="mm")


def wall_parts(spec):
    return {next(iter(part["when"].items())): part["apply"] for part in spec.state["multipart"]}


def gallery(preview, assets, icons):
    canvas = Image.new("RGB", (1390, 1053), BACKGROUND)
    draw = ImageDraw.Draw(canvas)
    text(draw, (20, 13), "E4  /  Factory and harbor masonry", 28)
    text(draw, (21, 50), "3 x 3 surface sample   ·   45° block view   ·   16 x 16 inventory icon", 15, MUTED)
    order = (
        BRICK, CHIPPED, WINDOW, SKYLIGHT,
        STEEL, RUST, DECK, BOLLARD,
        DOCK, WET, STONEWORK, QUOIN,
        MOSS, STAIRS, SLAB, WALL,
    )
    for index, name in enumerate(order):
        x, y = 20 + 340 * (index % 4), 77 + 199 * (index // 4)
        asset_card(canvas, draw, preview, assets[name], icons[name], x, y)
    text(draw, (21, 877), "Placement checks", 19, GOLD)
    orientation_strip(canvas, draw, preview, assets, 904)
    return canvas


def vanilla_model(name):
    return {"model": "minecraft:block/" + name}


def water_model(preview):
    identifier = "beatjap:block/e4_preview_water"
    texture = "display:e4_water"
    original = preview.vanilla.tile("block/water_still").crop((0, 0, 16, 16)).convert("L")
    preview.tiles[texture] = ImageOps.colorize(original, "#204954", "#53808a").convert("RGBA")
    preview.models[identifier] = {"textures": {"water": texture}, "elements": [
        {"from": (0, 4, 0), "to": (16, 4, 16), "faces": {"up": face("water")}},
    ]}
    return {"model": identifier}



def scene_blocks(preview, assets):
    blocks = {}

    def put(x, y, z, state):
        blocks[x, y, z] = state

    def block(x, y, z, name, facing="south"):
        variants = assets[name].state["variants"]
        entry = variants[""] if "" in variants else variants[f"facing={facing}"]
        if isinstance(entry, list):
            entry = entry[(x * 11 + y * 13 + z * 7) % len(entry)]
        put(x, y, z, entry)

    water = water_model(preview)
    for z in range(8):
        for x in range(13):
            if x < 9 and z < 7:
                name = WET if x == 8 or (z == 6 and x > 2) else STONEWORK
                block(x, -1, z, name)
                if (x >= 5 and z >= 4) or x >= 6:
                    block(x, 0, z, DOCK)
                else:
                    ground = "smooth_stone" if x < 6 and z < 4 else "stone"
                    put(x, 0, z, vanilla_model(ground))
            elif x >= 4:
                put(x, -1, z, water)

    # Brick shell, factory windows, and a recessed door and light at the loading bay.
    for y in range(1, 4):
        for x in range(6):
            for z in range(4):
                if x not in (0, 5) and z not in (0, 3):
                    continue
                if x == 4 and z == 3 and y <= 2:
                    continue
                if y >= 2 and z == 3 and x in (1, 2):
                    block(x, y, z, WINDOW)
                elif y == 2 and x == 5 and z in (1, 2):
                    block(x, y, z, WINDOW, "east")
                else:
                    block(x, y, z, CHIPPED if (x, y, z) in ((3, 1, 3), (5, 3, 2)) else BRICK)
    for x in range(6):
        for z in range(4):
            block(x, 4, z, SKYLIGHT)
    for y in (4, 5, 6):
        block(0, y, 0, BRICK)
    put(0, 7, 0, vanilla_model("brick_wall_post"))
    put(4, 3, 3.66, vanilla_model("lantern"))
    put(4, 0, 4, vanilla_model("smooth_stone"))

    for x in range(6, 9):
        for z in range(3):
            block(x, 1, z, STEEL if (x + z) % 3 else RUST)
    stairs = assets[STAIRS].state["variants"]["facing=north,half=bottom,shape=straight"]
    put(6, 1, 3, stairs)
    put(8, 1, 3, preview_pose(assets[SLAB]))
    block(8, 1, 5, BOLLARD)
    block(8, 1, 6, BOLLARD)

    for x in (10, 11):
        for z in range(2, 6):
            block(x, -1, z, RUST if (x + z) % 3 == 0 else STEEL)
            block(x, 0, z, DECK, "east")
    block(10, 1, 2, BOLLARD, "east")

    block(0, 0, 6, STONEWORK)
    block(1, 0, 6, MOSS)
    block(2, 0, 6, QUOIN)
    block(2, 0, 5, STONEWORK)
    put(1, 0, 5, vanilla_model("grass_block"))
    put(0, 0, 5, vanilla_model("grass_block"))
    put(2, 0, 4, vanilla_model("oak_planks"))
    put(3, 0, 5, vanilla_model("stone_bricks"))
    put(6.3, 1, 4.6, steve_model(preview))

    wall = wall_parts(assets[WALL])
    retaining_wall = [
        ((x, 1, 6), wall[part])
        for x, direction in ((0, "east"), (1, "west"))
        for part in (("up", "true"), (direction, "low"))
    ]
    return [*blocks.items(), *retaining_wall]


def scene(preview, assets):
    canvas = Image.new("RGB", (1240, 1032), BACKGROUND)
    draw = ImageDraw.Draw(canvas)
    text(draw, (28, 18), "Factory loading quay", 32)
    text(draw, (30, 59), "Sawtooth brick shed, stone quay and timber deck", 17, MUTED)
    framed_sample(draw, 28, 93, 1184, 824)
    stage = preview.render(scene_blocks(preview, assets), (1370, 1180), (465, 450), 4.1, yaw=50, pitch=43)
    stage = stage.crop(stage.getbbox())
    stage.thumbnail((1118, 766), NEAREST)
    center(canvas, stage, (620, 505))
    text(draw, (29, 943), "Minecraft 26.3 references", 19, GOLD)
    text(draw, (30, 973), "Steve and vanilla ground blocks are shown at the same scale as E4.", 14, MUTED)
    references = (
        ("bricks", "Bricks"), ("stone_bricks", "Stone bricks"), ("mossy_stone_bricks", "Mossy stone bricks"),
        ("oak_planks", "Oak planks"), ("iron_block", "Iron block"), ("glass", "Glass"),
    )
    for index, (name, label) in enumerate(references):
        x = 482 + 112 * index
        framed_sample(draw, x, 945, 48, 48)
        tile = preview.vanilla.tile("block/" + name).crop((0, 0, 16, 16))
        paste(canvas, tile.resize((48, 48), NEAREST), (x, 945))
        text(draw, (x + 24, 1006), label, 12, MUTED, anchor="mt")
    return canvas


def write_assets(assets, icons):
    for spec in assets.values():
        name = PREFIX + spec.name
        put_json(ASSETS / f"blockstates/{name}.json", spec.state)
        put_json(ASSETS / f"items/{name}.json", {
            "model": {"type": "minecraft:model", "model": "beatjap:item/" + name},
        })
        put_json(ASSETS / f"models/item/{name}.json", {
            "parent": "minecraft:item/generated", "textures": {"layer0": "beatjap:item/" + name},
        })
        for key, definition in spec.models.items():
            put_json(ASSETS / f"models/block/{PREFIX}{key}.json", definition)
        for key, tile in spec.tiles.items():
            tile.save(ASSETS / f"textures/block/{PREFIX}{key}.png")
        icons[spec.name].save(ASSETS / f"textures/item/{name}.png")

    put_json(ROOT / "_lang_fragment.json", {
        locale: {f"block.beatjap.{PREFIX}{spec.name}": getattr(spec, attr) for spec in assets.values()}
        for locale, attr in (("zh_cn", "zh"), ("en_us", "en"))
    })


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT, help="Path to the Minecraft 26.3 client JAR")
    jar_path = parser.parse_args().client_jar
    if not jar_path.is_file():
        parser.error(f"client JAR not found: {jar_path}")
    with ZipFile(jar_path) as jar:
        vanilla = Vanilla(jar)
        assets = {spec.name: spec for spec in specs(vanilla)}
        preview = Preview(vanilla, ())
        for spec in assets.values():
            preview.models.update({resource(name): model for name, model in spec.models.items()})
            preview.tiles.update({resource(name): tile.convert("RGBA") for name, tile in spec.tiles.items()})
        icons = {name: inventory_icon(preview, spec) for name, spec in assets.items()}
        overview, assembly = gallery(preview, assets, icons), scene(preview, assets)

    for folder in ("textures/block", "textures/item"):
        (ASSETS / folder).mkdir(parents=True, exist_ok=True)
    write_assets(assets, icons)
    previews = ROOT / "_preview"
    previews.mkdir(exist_ok=True)
    overview.save(previews / "gap_e4.png")
    assembly.save(previews / "gap_e4_scene.png")
    print(f"Generated {len(assets)} E4 block specs and 2 previews.")


if __name__ == "__main__":
    main()

