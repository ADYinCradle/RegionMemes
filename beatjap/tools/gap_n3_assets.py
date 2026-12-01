"""Generate Beatjap's N3 block assets and two contact sheets from the 26.3 client jar."""

import json
import math
import random
import runpy
from argparse import ArgumentParser
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont


TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
ASSETS = ROOT / "beatjap/src/main/resources/assets/beatjap"
CLIENT_JAR = (
    Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
)
SIDES = ("north", "south", "west", "east")
FACING_YAW = {"south": 0, "west": 90, "north": 180, "east": 270}
FULL_UV = (0, 0, 16, 16)
LIGHT = dict(up=1.0, south=0.91, north=0.86, west=0.79, east=0.76, down=0.59)

# Use the existing depth-tested, nearest-neighbor Minecraft UV renderer.
FORTIFICATION = runpy.run_path(str(TOOLS / "fortification_assets.py"))
face_vertices = FORTIFICATION["face_vertices"]
paint_face = FORTIFICATION["paint_face"]
rotate = FORTIFICATION["rotate"]
put_json = FORTIFICATION["put_json"]

INK = "#383c38"
IRON_DARK = "#50554e"
IRON = "#686e65"
IRON_LIGHT = "#8d9486"
RUST = "#725d4d"
WOOD_DARK = "#59452f"
WOOD = "#816644"
WOOD_LIGHT = "#9e8056"
PAPER = "#e5ddc7"
BACKGROUND = "#242923"
PANEL = "#353d34"
EDGE = "#536052"


@dataclass
class BlockSpec:
    labels: tuple[str, str]
    models: dict
    state: dict
    swatch: str
    # Each pose names a generated model, its blockstate yaw and its vertical offset.
    pose: tuple[tuple[str, int, int], ...]
    icon: Image.Image


def tile(fill=None):
    return Image.new("RGBA", (16, 16), fill)


def block_id(name):
    return f"beatjap:block/n3_{name}"


def client_image(archive, path):
    return Image.open(BytesIO(archive.read(f"assets/minecraft/textures/{path}.png"))).convert("RGBA")


def strip(draw, x, y, length, color):
    draw.line((x, y, x + length - 1, y), fill=color)


def metal_tiles():
    frame = tile(IRON)
    draw = ImageDraw.Draw(frame)
    rng = random.Random(303)
    for x, y in ((1, 2), (8, 1), (12, 5), (3, 6), (6, 10), (12, 13), (0, 14)):
        strip(draw, x, y, rng.choice((2, 3)), IRON_DARK)
    for x, y in ((5, 3), (9, 7), (1, 11), (10, 15)):
        strip(draw, x, y, 2, "#797f74")
    for x, y in ((3, 6), (13, 6), (1, 14), (9, 11)):
        draw.point((x, y), fill=RUST)

    rod = tile(IRON)
    draw = ImageDraw.Draw(rod)
    # A two-texel highlight/shadow pair suggests round steel on a simple square rod.
    for x in range(0, 16, 4):
        draw.line((x, 0, x, 15), fill=IRON_LIGHT)
        draw.line((x + 2, 0, x + 2, 15), fill=IRON_DARK)
        draw.line((x + 3, 0, x + 3, 15), fill=IRON_DARK)
    draw.point([(1, 4), (5, 11), (9, 6), (13, 14)], fill=RUST)

    rail = frame.copy()
    draw = ImageDraw.Draw(rail)
    for y in range(0, 16, 4):
        strip(draw, 0, y, 16, IRON_LIGHT)
        strip(draw, 0, y + 2, 16, IRON_DARK)
        strip(draw, 0, y + 3, 16, INK)
    draw.point([(2, 1), (13, 1), (6, 9), (14, 13)], fill=RUST)
    fitting = tile(IRON_DARK)
    draw = ImageDraw.Draw(fitting)
    draw.rectangle((0, 0, 3, 3), fill=IRON_DARK)
    draw.line((0, 0, 3, 0), fill=IRON_LIGHT)
    draw.line((0, 3, 3, 3), fill=INK)
    draw.point((1, 1), fill="#a09c84")
    draw.point((2, 2), fill=RUST)
    return {"steel": frame, "rod": rod, "rail": rail, "fitting": fitting}


def wire_tiles():
    wire = tile()
    draw = ImageDraw.Draw(wire)
    # The diagonals are quieter than the three runs, as on the fortification net.
    for x in range(16):
        phase = x % 8
        for y in (4 + phase, 11 - phase):
            draw.point((x, y), fill="#646961")
    for y in (2, 7, 12):
        draw.line((0, y, 3, y, 5, y + 1, 10, y + 1, 12, y, 15, y), fill="#8d9388")
        strip(draw, 5, y + 1, 3, "#b3b7a8")
        for x, height in ((3, y), (11, y + 1)):
            draw.line((x - 1, height + 1, x + 1, height - 1), fill="#8d9388")
            draw.point((x, height), fill="#b3b7a8")

    crown = tile()
    draw = ImageDraw.Draw(crown)
    for y in (4, 10):
        draw.line((0, y, 3, y, 5, y + 1, 9, y + 1, 12, y, 15, y), fill="#8d9388")
        for x, height in ((2, y), (7, y + 1), (13, y)):
            draw.line((x - 1, height + 2, x + 1, height - 2), fill="#8d9388")
            draw.point((x, height), fill="#b3b7a8")

    ceramic = tile(IRON_DARK)
    draw = ImageDraw.Draw(ceramic)
    draw.point((1, 0), fill="#aca99b")
    draw.point((1, 1), fill="#efede0")
    draw.point((1, 2), fill="#77796c")
    return {"wire": wire, "crown": crown, "ceramic": ceramic}


def plank_tile(colors, seed):
    dark, middle, light = colors
    boards = tile(middle)
    draw = ImageDraw.Draw(boards)
    rng = random.Random(seed)
    for row, seam in enumerate((10, 4, 12, 7)):
        y = row * 4
        strip(draw, 0, y, 16, dark)
        draw.line((seam, y + 1, seam, y + 3), fill=dark)
        strip(draw, 0, y + 1, seam - 1, light)
        strip(draw, seam + 1, y + 1, 15 - seam, light)
        x = rng.randrange(1, 12)
        strip(draw, x, y + 1, 3, middle)
        strip(draw, rng.randrange(1, 12), y + 2, rng.choice((2, 3, 4)), light)
        strip(draw, rng.randrange(0, 13), y + 3, rng.choice((2, 3)), dark)
    return boards


def timber_tiles():
    desk = plank_tile(("#694e33", "#886842", "#a48052"), 317)
    deck = plank_tile(("#69563e", "#8a7556", "#a7936d"), 319)
    timber = tile(WOOD)
    draw = ImageDraw.Draw(timber)
    for x, y, end in ((0, 2, 6), (2, 7, 10), (3, 4, 7), (1, 11, 13), (6, 0, 4),
                      (8, 6, 11), (11, 2, 8), (14, 11, 15)):
        draw.line((x, y, x, end), fill=WOOD_DARK)
    for x, y in ((1, 3), (5, 8), (12, 11)):
        draw.line((x, y, x, y + 3), fill=WOOD_LIGHT)

    edge = timber.transpose(Image.Transpose.ROTATE_90)
    draw = ImageDraw.Draw(edge)
    strip(draw, 0, 0, 16, WOOD_LIGHT)
    strip(draw, 0, 3, 16, WOOD_DARK)
    draw.point([(1, 1), (14, 1)], fill="#4e483b")
    drawer = edge.copy()
    draw = ImageDraw.Draw(drawer)
    draw.rectangle((2, 2, 13, 6), fill=WOOD, outline=WOOD_DARK)
    strip(draw, 3, 3, 10, WOOD_LIGHT)
    strip(draw, 6, 4, 4, INK)
    strip(draw, 7, 4, 2, IRON_LIGHT)
    return {"timber": timber, "wood_edge": edge, "desk_planks": desk,
            "bunk_planks": deck, "drawer": drawer}


# Hand-pixelled glyphs, one character per face. Dots leave the enamel visible.
GLYPHS = {
    "gao": (
        ".....#.....",
        ".#########.",
        "...........",
        "...#####...",
        "...#...#...",
        "...#####...",
        "...........",
        ".#########.",
        ".#.......#.",
        ".#..###..#.",
        ".#..###..#.",
        ".#......##.",
    ),
    "ya": (
        ".#########.",
        ".#.####.#..",
        ".#.#..#.#.#",
        ".#.#######.",
        ".#.#..#.#..",
        ".#.####.#..",
        ".#.####.#..",
        ".#.#..##.#.",
        "#..####...#",
        ".....#.....",
        "..#######..",
        ".....#.....",
        ".#########.",
    ),
}


def enamel_tile(glyph):
    image = tile("#c4ac75")
    draw = ImageDraw.Draw(image)
    is_left = glyph == "ya"
    edge, screw = (0, 1) if is_left else (15, 14)
    draw.line((0, 0, 15, 0), fill="#555143")
    draw.line((0, 1, 15, 1), fill="#d3c08e")
    draw.line((0, 15, 15, 15), fill="#555143")
    draw.line((edge, 0, edge, 15), fill="#555143")
    draw.point([(screw, 2), (screw, 13)], fill="#655849")
    draw.line((screw, 14, screw + (2 if is_left else -2), 14), fill="#ab8e5c")
    for row, mask in enumerate(GLYPHS[glyph], start=2):
        for x, dot in enumerate(mask, start=2 if is_left else 3):
            if dot == "#":
                draw.point((x, row), fill="#322d27")
    return image


def stove_tiles():
    shell = tile("#2b2b2b")
    draw = ImageDraw.Draw(shell)
    for x, y in ((7, 1), (0, 4), (10, 4), (4, 8), (12, 11), (1, 14)):
        strip(draw, x, y, 3, "#393934")
    draw.point([(1, 2), (14, 2), (1, 13), (14, 13)], fill="#6b5949")

    firebox = shell.copy()
    draw = ImageDraw.Draw(firebox)
    draw.rectangle((2, 3, 13, 10), fill="#373631", outline="#1d1e1a")
    strip(draw, 3, 4, 10, "#55534b")
    draw.rectangle((4, 6, 11, 8), fill="#24211f")
    draw.point([(6, 7), (9, 7)], fill="#a0301e")
    draw.point((8, 7), fill="#703629")
    draw.line((12, 6, 13, 6, 13, 8), fill="#928675")
    strip(draw, 5, 12, 6, "#181a18")
    strip(draw, 6, 13, 4, "#49463e")

    lid = tile("#41413b")
    draw = ImageDraw.Draw(lid)
    draw.rectangle((0, 0, 15, 15), outline="#262823")
    draw.line((0, 0, 15, 0, 15, 15), fill="#53534a")
    draw.polygon(((5, 4), (10, 4), (12, 6), (12, 10), (10, 12), (5, 12),
                  (3, 10), (3, 6)), fill="#34352f", outline="#20221f")
    draw.line((5, 5, 10, 5, 11, 6), fill="#54554b")

    pipe = tile("#30322e")
    draw = ImageDraw.Draw(pipe)
    draw.line((0, 0, 0, 15), fill="#45473f")
    draw.line((2, 0, 2, 15), fill="#3e4039")
    draw.line((3, 0, 3, 15), fill="#282a27")
    strip(draw, 0, 0, 4, "#57554b")
    strip(draw, 0, 1, 4, "#292a26")
    draw.rectangle((4, 0, 9, 5), fill="#4b4c45")
    draw.rectangle((5, 1, 8, 4), fill="#1e211d")
    return {"stove_shell": shell, "stove_front": firebox, "stove_lid": lid, "pipe": pipe}


def surface(material, uv=FULL_UV):
    return {"texture": "#" + material, "uv": list(uv)}


def box(start, end, material, overrides=None):
    width, height, depth = (min(16, b - a) for a, b in zip(start, end))
    faces = {
        "north": surface(material, (0, 0, width, height)),
        "south": surface(material, (0, 0, width, height)),
        "east": surface(material, (0, 0, depth, height)),
        "west": surface(material, (0, 0, depth, height)),
        "up": surface(material, (0, 0, width, depth)),
        "down": surface(material, (0, 0, width, depth)),
    }
    faces.update(overrides or {})
    return {"from": list(start), "to": list(end), "faces": faces}


def model(material, elements, **options):
    used = {face["texture"][1:] for part in elements for face in part["faces"].values()}
    return {
        "parent": "minecraft:block/block",
        "textures": {"particle": "#" + material, **{key: block_id(key) for key in sorted(used)}},
        **options,
        "elements": elements,
    }


def yaw_variant(name, yaw):
    return {"model": block_id(name), **({"y": yaw} if yaw else {})}


def facing_state(name):
    return {"variants": {f"facing={direction}": yaw_variant(name, yaw)
                         for direction, yaw in FACING_YAW.items()}}


def simple_spec(name, labels, block, swatch, icon):
    return BlockSpec(labels, {name: block}, facing_state(name), swatch, ((name, 0, 0),), icon)


def rod(start, end, index):
    u = (index % 4) * 4
    h = min(16, end[1] - start[1])
    side = surface("rod", (u, 0, u + 2, h))
    return box(start, end, "steel", dict.fromkeys(SIDES, side))


def fitting(start, end):
    return box(start, end, "fitting", dict.fromkeys(SIDES, surface("fitting", (0, 0, 4, 4))))


def gate_leaf(top, hinge_at_far_end):
    # The vanilla iron door rests against X=0 in its unrotated model.
    pieces = [rod((0.85, 0, z), (2.15, 16, z + 1.2), i) for i, z in
              enumerate((2.6, 5.0, 7.4, 9.8, 12.2))]
    for z in (0, 14.4):
        pieces.append(box((0.35, 0, z), (2.65, 16, z + 1.6), "steel"))
    for y in ((0, 14.25) if top else (0, 11.75)):
        rail_face = surface("rail", (0, 0, 16, 4))
        pieces.append(box((0.2, y, 0), (2.8, y + 1.75, 16), "steel",
                          dict.fromkeys(("east", "west"), rail_face)))
    latch_z, pin_z = (1.1, 14.5) if hinge_at_far_end else (12.1, 0.2)
    pin_y = 10.5 if top else 3
    pieces.append(fitting((0, pin_y, pin_z), (3, pin_y + 2.5, pin_z + 1.2)))
    if not top:
        pieces.append(fitting((0, 10.25, latch_z), (3, 13.5, latch_z + 2.8)))
    return model("steel", pieces, ambientocclusion=False)


def gate_pose(variants, opened):
    pose = []
    for half, offset in (("lower", 0), ("upper", 16)):
        variant = variants[f"facing=north,half={half},hinge=left,open={opened}"]
        model_name = variant["model"].removeprefix("beatjap:block/n3_")
        pose.append((model_name, variant.get("y", 0), offset))
    return tuple(pose)


def gate_spec(archive):
    name = "prison_bar_door"
    original = json.loads(archive.read("assets/minecraft/blockstates/iron_door.json"))
    variants, models = {}, {}
    for state, variant in original["variants"].items():
        suffix = variant["model"].removeprefix("minecraft:block/iron_door_")
        model_name = f"{name}_{suffix}"
        variants[state] = yaw_variant(model_name, variant.get("y", 0))
        if model_name not in models:
            top = suffix.startswith("top")
            mirrored = ("right" in suffix) != suffix.endswith("open")
            models[model_name] = gate_leaf(top, mirrored)

    return BlockSpec(("圆钢铁栅牢门", "Round-Bar Cell Door"), models, {"variants": variants},
                     "steel", gate_pose(variants, "false"), gate_icon())


def window():
    pieces = [box((0, 0, 5), (16, 2, 11), "steel"), box((0, 14, 5), (16, 16, 11), "steel")]
    for x in (0, 14.5):
        pieces.append(box((x, 2, 5), (x + 1.5, 14, 11), "steel"))
    for i, x in enumerate((3, 6, 9, 12)):
        pieces.append(rod((x, 2, 7.35), (x + 1, 14, 8.65), i))
    crossbar = surface("rail", (0, 4, 16, 8))
    pieces.append(box((1.5, 7.25, 7), (14.5, 8.5, 9), "steel",
                      dict.fromkeys(("south", "north"), crossbar)))
    for x in (0.25, 14.75):
        pieces.append(fitting((x, 7.25, 4.75), (x + 1, 8.5, 11.25)))
    return model("steel", pieces, ambientocclusion=False)


def fence_card(y0, y1, material):
    front = surface(material)
    return {"from": [0, y0, 8], "to": [16, y1, 8],
            "faces": dict.fromkeys(("south", "north"), front)}


def electric_post():
    pieces = [fence_card(0, 16, "wire"), box((7, 0, 7), (9, 16, 9), "steel"),
              box((6.5, 0, 6), (9.5, 2.5, 10), "steel")]
    ceramic = surface("ceramic", (0, 0, 3, 3))
    for y in (3, 8, 13):
        pieces.append(box((6.4, y - 0.7, 6.7), (9.6, y + 0.8, 9.3), "steel",
                          dict.fromkeys(SIDES, ceramic)))
    return model("steel", pieces, ambientocclusion=False)


def electric_crown():
    lean = {"origin": [8, 0, 8], "axis": "x", "angle": 22.5}
    card = fence_card(0.5, 9.5, "crown")
    post = box((7.15, 0, 7.15), (8.85, 9.5, 8.85), "steel")
    return model("steel", [{**card, "rotation": lean}, {**post, "rotation": lean}],
                 ambientocclusion=False)


def sign(glyph):
    # Mounted against the block to the north when its printed face looks south.
    return model("steel", [box((0, 3, 0), (16, 13, 0.85), "steel",
                               {"south": surface("sign_" + glyph)})], ambientocclusion=False)


def room_bunk():
    pieces = [box((x, 0, z), (x + width, 23, z + 1.5), "timber")
              for x, width in ((0, 1.4), (14.6, 1.4)) for z in (0.5, 13.9)]
    for y in (3, 19):
        parts = {"up": surface("bunk_planks", (0, 0, 16, 14)),
                 "down": surface("bunk_planks", (0, 0, 16, 14)),
                 "south": surface("wood_edge", (0, 0, 16, 4)),
                 "north": surface("wood_edge", (0, 0, 16, 4))}
        pieces.append(box((0, y, 1), (16, y + 2.2, 15), "wood_edge", parts))
    return model("timber", pieces)


def interrogation_table():
    pieces = [box((x, 0, z), (x + 1.65, 11.4, z + 1.65), "timber")
              for x in (1.9, 12.45) for z in (3.4, 10.95)]
    pieces.append(box((1.8, 8.9, 3.25), (14.2, 11.4, 12.75), "wood_edge",
                      {"south": surface("drawer", (0, 1, 16, 7))}))
    pieces.append(box((0.65, 11.4, 2.25), (15.35, 13, 13.75), "wood_edge",
                      {"up": surface("desk_planks", (0.65, 2.25, 15.35, 13.75))}))
    return model("timber", pieces)


def interrogation_chair():
    pieces = [box((x, 0, 4), (x + 1.2, 16, 5.25), "timber") for x in (4.2, 10.6)]
    pieces.extend(box((x, 0, 11), (x + 1.2, 7.6, 12.15), "timber") for x in (4.2, 10.6))
    pieces.extend([
        box((4.05, 7.6, 4.0), (11.95, 9.05, 12.4), "wood_edge",
            {"up": surface("desk_planks", (4, 4, 12, 12))}),
        box((5.4, 12.6, 4.03), (10.6, 15.65, 5.25), "wood_edge"),
        box((5.4, 3.45, 11.2), (10.6, 4.35, 12.05), "wood_edge"),
    ])
    return model("timber", pieces)


def coal_stove():
    pieces = [box((x, 0, z), (x + 1.25, 1.7, z + 1.25), "stove_shell")
              for x in (3.55, 11.2) for z in (4.85, 10.55)]
    body_uv = dict.fromkeys(SIDES, surface("stove_shell"))
    body_uv["south"] = surface("stove_front")
    pieces.extend([
        box((3.4, 1.7, 4.7), (12.6, 8.7, 11.85), "stove_shell", body_uv),
        box((2.9, 8.7, 4.2), (13.1, 9.55, 12.35), "stove_shell",
            {"up": surface("stove_lid")}),
        box((6.95, 9.55, 4.75), (9.05, 15.2, 6.85), "pipe"),
        box((6.65, 15.2, 4.45), (9.35, 16, 7.15), "pipe",
            {"up": surface("pipe", (4, 0, 10, 6))}),
    ])
    return model("stove_shell", pieces)


def gate_icon():
    image = tile()
    draw = ImageDraw.Draw(image)
    for x in (3, 5, 7, 9, 11, 12):
        draw.line((x, 1, x, 14), fill=IRON_DARK if x in (3, 12) else IRON)
        draw.line((x, 2, x, 8), fill=IRON_LIGHT if x not in (3, 12) else IRON)
    for y in (1, 7, 14):
        strip(draw, 3, y, 10, INK)
        strip(draw, 4, y, 7, IRON_LIGHT)
    draw.point((4, 8), fill="#a09c84")
    draw.point((11, 8), fill=RUST)
    return image


def window_icon():
    image = tile()
    draw = ImageDraw.Draw(image)
    draw.rectangle((2, 3, 13, 13), outline=INK, width=2)
    draw.line((3, 12, 3, 4, 12, 4), fill=IRON_LIGHT)
    draw.line((3, 11, 12, 11), fill=IRON)
    for x in (5, 7, 9, 11):
        draw.line((x, 5, x, 10), fill=IRON_LIGHT)
    strip(draw, 4, 8, 8, IRON_DARK)
    draw.point((11, 4), fill=RUST)
    return image


def wire_icon(crown=False):
    image = tile()
    draw = ImageDraw.Draw(image)
    if crown:
        draw.line((6, 14, 6, 10, 8, 2), fill=IRON_DARK, width=2)
        draw.line((7, 12, 7, 10, 9, 2), fill=IRON_LIGHT)
        heights = (4, 8)
    else:
        draw.line((2, 12, 13, 4), fill=IRON_DARK)
        draw.line((2, 4, 13, 12), fill=IRON_DARK)
        draw.rectangle((7, 1, 8, 14), fill=IRON_DARK)
        draw.line((7, 2, 7, 13), fill=IRON)
        heights = (4, 8, 12)
    for y in heights:
        draw.line((1, y, 4, y, 6, y + 1, 9, y + 1, 11, y, 14, y), fill=IRON_LIGHT)
        for x in (3, 12):
            draw.line((x - 1, y + 1, x + 1, y - 1), fill=IRON)
        if not crown:
            draw.point((7, y + 1), fill="#efede0")
    return image


def sign_icon(glyph):
    image = tile()
    plaque = enamel_tile(glyph)
    # Keep the drawn strokes at 1:1 scale in the icon.
    image.paste(plaque.crop((1, 0, 15, 16)), (1, 0))
    draw = ImageDraw.Draw(image)
    for x in (1, 14):
        draw.line((x, 0, x, 15), fill="#555143")
    return image


def furniture_icon(pieces):
    image = tile()
    draw = ImageDraw.Draw(image)
    for color, points in pieces:
        draw.polygon(points, fill=color)
    return image


def bunk_icon():
    pieces = [(WOOD_DARK, [(2, 5), (3, 5), (3, 14), (2, 14)]),
              (WOOD_DARK, [(12, 2), (13, 2), (13, 12), (12, 12)])]
    for y in (3, 9):
        pieces.extend([
            ("#a7936d", [(2, y + 2), (5, y), (13, y), (10, y + 2)]),
            (WOOD, [(2, y + 2), (10, y + 2), (10, y + 3), (2, y + 3)]),
            (WOOD_DARK, [(10, y + 2), (13, y), (13, y + 1), (10, y + 3)]),
        ])
    pieces.append((WOOD, [(10, 5), (11, 5), (11, 14), (10, 14)]))
    return furniture_icon(pieces)


def table_icon():
    return furniture_icon([
        (WOOD_DARK, [(12, 6), (13, 5), (13, 11), (12, 12)]),
        (WOOD, [(3, 7), (4, 7), (4, 13), (3, 13)]),
        (WOOD, [(10, 7), (11, 7), (11, 13), (10, 14)]),
        ("#bb9363", [(2, 6), (6, 3), (14, 3), (10, 6)]),
        ("#9b764c", [(2, 6), (10, 6), (10, 8), (2, 8)]),
        (WOOD_DARK, [(10, 6), (14, 3), (14, 5), (10, 8)]),
        (INK, [(6, 7), (7, 7)]),
    ])


def chair_icon():
    return furniture_icon([
        (WOOD_DARK, [(6, 3), (7, 2), (7, 12), (6, 13)]),
        (WOOD, [(10, 3), (11, 2), (11, 12), (10, 13)]),
        (WOOD_LIGHT, [(6, 4), (7, 2), (11, 2), (10, 4)]),
        (WOOD_DARK, [(4, 9), (5, 9), (5, 14), (4, 14)]),
        (WOOD, [(8, 9), (9, 9), (9, 14), (8, 14)]),
        ("#b18a59", [(4, 9), (6, 7), (11, 7), (9, 9)]),
        (WOOD, [(4, 9), (9, 9), (9, 10), (4, 10)]),
        (WOOD_DARK, [(9, 9), (11, 7), (11, 8), (9, 10)]),
    ])


def stove_icon():
    image = furniture_icon([
        ("#292a26", [(4, 10), (5, 10), (5, 14), (4, 14)]),
        ("#292a26", [(10, 10), (11, 9), (11, 13), (10, 14)]),
        ("#292a26", [(3, 7), (11, 7), (11, 12), (3, 12)]),
        ("#3d3d36", [(11, 7), (13, 5), (13, 10), (11, 12)]),
        ("#55554b", [(3, 7), (5, 5), (13, 5), (11, 7)]),
        ("#44443e", [(8, 1), (10, 1), (10, 5), (9, 6), (8, 6)]),
        ("#666357", [(8, 1), (10, 1), (10, 2), (8, 2)]),
        ("#555047", [(5, 8), (9, 8), (9, 10), (5, 10)]),
        ("#24211f", [(6, 9), (8, 9)]),
    ])
    ImageDraw.Draw(image).point((7, 9), fill="#a0301e")
    return image


def build_specs(archive):
    specs = {"prison_bar_door": gate_spec(archive)}
    entries = (
        ("cell_barred_window", ("牢房铁窗", "Barred Cell Window"), window(), "steel", window_icon()),
        ("electric_barbed_wire_post", ("通电铁丝网（带绝缘子立柱）", "Electrified Barbed Wire Post"),
         electric_post(), "wire", wire_icon()),
        ("electric_barbed_wire_crown", ("通电铁丝网（顶部倒刺）", "Electrified Barbed Wire Crown"),
         electric_crown(), "crown", wire_icon(crown=True)),
        ("high_voltage_sign_gao", ("高压警示铁牌（高）", "High-Voltage Iron Sign · 高"), sign("gao"),
         "sign_gao", sign_icon("gao")),
        ("high_voltage_sign_ya", ("高压警示铁牌（壓）", "High-Voltage Iron Sign · 壓"), sign("ya"),
         "sign_ya", sign_icon("ya")),
        ("wooden_bunk", ("双层木通铺", "Double-Tier Wooden Bunk"), room_bunk(), "bunk_planks", bunk_icon()),
        ("interrogation_table", ("审讯桌", "Interrogation Table"), interrogation_table(), "desk_planks", table_icon()),
        ("interrogation_chair", ("审讯椅", "Interrogation Chair"), interrogation_chair(), "timber", chair_icon()),
        ("sheet_metal_coal_stove", ("铁皮煤炉加烟囱管", "Sheet-Metal Coal Stove with Flue"),
         coal_stove(), "stove_shell", stove_icon()),
    )
    for name, labels, block, swatch, icon in entries:
        specs[name] = simple_spec(name, labels, block, swatch, icon)
    return specs


def build_tiles():
    return {**metal_tiles(), **wire_tiles(), **timber_tiles(), **stove_tiles(),
            **{f"sign_{glyph}": enamel_tile(glyph) for glyph in GLYPHS}}


def write_assets(specs, tiles):
    for name, pixels in tiles.items():
        path = ASSETS / f"textures/block/n3_{name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        pixels.save(path)
    for name, spec in specs.items():
        identifier = "n3_" + name
        for model_name, block in spec.models.items():
            put_json(ASSETS / f"models/block/n3_{model_name}.json", block)
        put_json(ASSETS / f"blockstates/{identifier}.json", spec.state)
        put_json(ASSETS / f"models/item/{identifier}.json", {
            "parent": "minecraft:item/generated", "textures": {"layer0": f"beatjap:item/{identifier}"},
        })
        put_json(ASSETS / f"items/{identifier}.json", {
            "model": {"type": "minecraft:model", "model": f"beatjap:item/{identifier}"},
        })
        path = ASSETS / f"textures/item/{identifier}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        spec.icon.save(path)
    put_json(ROOT / "_lang_fragment.json", {
        locale: {f"block.beatjap.n3_{name}": spec.labels[index] for name, spec in specs.items()}
        for index, locale in enumerate(("zh_cn", "en_us"))
    })


def positioned_model(block, translation=(0, 0, 0), yaw=0):
    for part in block["elements"]:
        vertices = face_vertices(part)
        for direction, surface_data in part["faces"].items():
            points = vertices[direction]
            if "rotation" in part:
                points = [rotate(point, part["rotation"]) for point in points]
            if yaw:
                # A blockstate's Y rotation is clockwise when viewed from above.
                rotation = {"origin": (8, 8, 8), "axis": "y", "angle": -yaw}
                points = [rotate(point, rotation) for point in points]
            points = [tuple(value + offset for value, offset in zip(point, translation)) for point in points]
            a, b, c = points
            fourth = tuple(b_value + c_value - a_value for a_value, b_value, c_value in zip(a, b, c))
            lit_side = direction
            if direction in SIDES:
                clockwise = ("south", "west", "north", "east")
                lit_side = clockwise[(clockwise.index(direction) + yaw // 90) % 4]
            texture = block["textures"][surface_data["texture"][1:]]
            yield (*points, fourth), texture, surface_data["uv"], LIGHT[lit_side]


def render(scene, textures, size, yaw=45, elevation=27, padding=12, max_scale=None):
    sin_yaw, cos_yaw = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
    sin_pitch, cos_pitch = math.sin(math.radians(elevation)), math.cos(math.radians(elevation))

    def project(point):
        x, y, z = point
        distance = x * sin_yaw + z * cos_yaw
        return (x * cos_yaw - z * sin_yaw, distance * sin_pitch - y * cos_pitch,
                distance * cos_pitch + y * sin_pitch)

    faces = [(tuple(map(project, points)), texture, uv, light)
             for block, position, angle in scene
             for points, texture, uv, light in positioned_model(block, position, angle)]
    xs = [point[0] for points, *_ in faces for point in points]
    ys = [point[1] for points, *_ in faces for point in points]
    width, height = max(xs) - min(xs), max(ys) - min(ys)
    scale = min((size[0] - 2 * padding) / width, (size[1] - 2 * padding) / height)
    if max_scale is not None:
        scale = min(scale, max_scale)
    ox = size[0] / 2 - (min(xs) + max(xs)) * scale / 2
    oy = size[1] / 2 - (min(ys) + max(ys)) * scale / 2
    image = Image.new("RGBA", size)
    depths = [[-math.inf] * image.width for _ in range(image.height)]
    for points, texture, uv, light in faces:
        scaled = [(ox + x * scale, oy + y * scale, depth) for x, y, depth in points[:3]]
        paint_face(image, depths, scaled, textures[texture], uv, light)
    return image


def preview_pose(spec, position=(0, 0, 0), yaw=0, pose=None):
    x, y, z = position
    return [(spec.models[name], (x, y + offset, z), (angle + yaw) % 360)
            for name, angle, offset in (spec.pose if pose is None else pose)]


def contact_sheet(specs, tiles, textures, output):
    sheet = Image.new("RGB", (1200, 1134), BACKGROUND)
    draw = ImageDraw.Draw(sheet)
    draw.text((24, 19), "Beatjap  /  Cellblock and camp", font=ImageFont.load_default(size=24), fill=PAPER)
    draw.text((24, 51), "3 x 3 tiles   /   45° block views   /   16 x 16 inventory sprites",
              font=ImageFont.load_default(size=15), fill="#b9c2ae")
    for index, (name, spec) in enumerate(specs.items()):
        x, y = 23 + index % 2 * 581, 83 + index // 2 * 207
        draw.rectangle((x, y, x + 573, y + 198), fill=PANEL, outline=EDGE)
        label = spec.labels[1].split(" · ")[0]
        if name.startswith("high_voltage_sign"):
            label += " / left" if name.endswith("ya") else " / right"
        draw.text((x + 16, y + 10), label, font=ImageFont.load_default(size=17), fill=PAPER)

        swatch = tiles[spec.swatch].resize((48, 48), Image.Resampling.NEAREST)
        draw.rectangle((x + 16, y + 39, x + 161, y + 184), fill="#252e29", outline=EDGE)
        for row in range(3):
            for col in range(3):
                sheet.paste(swatch, (x + 17 + col * 48, y + 40 + row * 48), swatch)

        if name == "prison_bar_door":
            opened = gate_pose(spec.state["variants"], "true")
            for offset, pose, description in ((171, spec.pose, "Closed"), (313, opened, "Open")):
                artwork = render(preview_pose(spec, pose=pose), textures, (140, 140))
                sheet.paste(artwork, (x + offset, y + 31), artwork)
                draw.text((x + offset + 70, y + 183), description, anchor="ms",
                          font=ImageFont.load_default(size=13), fill="#b9c2ae")
        else:
            artwork = render(preview_pose(spec), textures, (298, 157), max_scale=7)
            sheet.paste(artwork, (x + 165, y + 34), artwork)
        draw.rectangle((x + 480, y + 67, x + 552, y + 139), fill="#283129", outline=EDGE)
        sprite = spec.icon.resize((64, 64), Image.Resampling.NEAREST)
        sheet.paste(sprite, (x + 485, y + 72), sprite)
        draw.text((x + 497, y + 149), "16 px", font=ImageFont.load_default(size=13), fill="#b9c2ae")
    sheet.save(output / "gap_n3.png")


def vanilla_cube(archive, textures, side, top=None, bottom=None):
    source = {"side": side, "top": top or side, "bottom": bottom or side}
    ids = {face: "minecraft:block/" + name for face, name in source.items()}
    for face, name in source.items():
        if ids[face] not in textures:
            textures[ids[face]] = client_image(archive, "block/" + name)
            if name == "grass_block_top":
                # Apply a plains-like tint to the greyscale grass colormap input.
                texture = textures[ids[face]]
                grey = texture.getchannel("R")
                colors = tuple(grey.point(lambda value, factor=factor: int(value * factor))
                               for factor in (0.58, 0.79, 0.42))
                textures[ids[face]] = Image.merge("RGBA", (*colors, texture.getchannel("A")))
    faces = {"up": surface("top"), "down": surface("bottom")}
    return {"textures": ids, "elements": [box((0, 0, 0), (16, 16, 16), "side", faces)]}


def steve_model(archive, textures):
    skin = client_image(archive, "entity/player/wide/steve")
    body = [
        ("head", (-4, 24, -4), (4, 32, 4), 0, 0),
        ("body", (-4, 12, -2), (4, 24, 2), 16, 16),
        ("right_arm", (-8, 12, -2), (-4, 24, 2), 40, 16),
        ("left_arm", (4, 12, -2), (8, 24, 2), 32, 48),
        ("right_leg", (-4, 0, -2), (0, 12, 2), 0, 16),
        ("left_leg", (0, 0, -2), (4, 12, 2), 16, 48),
    ]
    model_textures, parts = {}, []
    for name, start, end, u, v in body:
        width, height, depth = (b - a for a, b in zip(start, end))
        uv = {
            "west": (u, v + depth, depth, height),
            "south": (u + depth, v + depth, width, height),
            "east": (u + depth + width, v + depth, depth, height),
            "north": (u + 2 * depth + width, v + depth, width, height),
            "up": (u + depth, v, width, depth),
            "down": (u + depth + width, v, width, depth),
        }
        faces = {}
        for direction, (x, y, w, h) in uv.items():
            key = f"{name}_{direction}"
            texture = "steve:" + key
            textures[texture] = skin.crop((x, y, x + w, y + h)).resize((16, 16), Image.Resampling.NEAREST)
            model_textures[key] = texture
            faces[direction] = surface(key)
        parts.append(box(tuple(value * 0.9 for value in start), tuple(value * 0.9 for value in end),
                         "unused", faces))
    return {"textures": model_textures, "elements": parts}


def compound_scene(specs, archive, textures, output):
    brick = vanilla_cube(archive, textures, "stone_bricks")
    cobble = vanilla_cube(archive, textures, "cobblestone")
    floor = vanilla_cube(archive, textures, "smooth_stone")
    spruce = vanilla_cube(archive, textures, "spruce_planks")
    oak = vanilla_cube(archive, textures, "oak_planks")
    grass = vanilla_cube(archive, textures, "grass_block_side", "grass_block_top", "dirt")
    steve = steve_model(archive, textures)

    yard = [(grass if z == 3 or (z == 2 and x >= 5) else floor, (16 * x, -16, 16 * z), 0)
            for x in range(8) for z in range(4)]
    for x in range(7):
        for y in range(3):
            position = (16 * x, 16 * y, 0)
            if x == 2 and y < 2:
                if y == 0:
                    yard.extend(preview_pose(specs["prison_bar_door"], position))
            elif x in (4, 5) and y == 1:
                yard.extend(preview_pose(specs["cell_barred_window"], position))
            else:
                yard.append((cobble if (x, y) in {(0, 0), (6, 0)} else brick, position, 0))
    for x, glyph in ((0, "ya"), (1, "gao")):
        yard.extend(preview_pose(specs["high_voltage_sign_" + glyph], (16 * x, 16, 16)))
    for x in range(4, 8):
        yard.extend(preview_pose(specs["electric_barbed_wire_post"], (16 * x, 0, 23)))
        yard.extend(preview_pose(specs["electric_barbed_wire_crown"], (16 * x, 16, 23)))
    yard.append((steve, (20, 0, 37), 0))

    room = [(floor if (x, z) == (5, 1) else oak, (16 * x, -16, 16 * z), 0)
            for x in range(6) for z in range(5)]
    for x in range(6):
        for y in range(3):
            if (x, y) in ((3, 1), (4, 1)):
                room.extend(preview_pose(specs["cell_barred_window"], (16 * x, 16 * y, 0)))
            else:
                room.append((spruce, (16 * x, 16 * y, 0), 0))
    for z in range(1, 4):
        for y in range(3):
            room.append((spruce, (0, 16 * y, 16 * z), 0))
    for x in (1, 2, 3):
        room.extend(preview_pose(specs["wooden_bunk"], (16 * x, 0, 16)))
    room.extend(preview_pose(specs["sheet_metal_coal_stove"], (80, 0, 16)))
    room.extend(preview_pose(specs["interrogation_table"], (48, 0, 48)))
    room.extend(preview_pose(specs["interrogation_chair"], (48, 0, 64), yaw=180))

    canvas = Image.new("RGB", (1470, 621), BACKGROUND)
    draw = ImageDraw.Draw(canvas)
    draw.text((24, 16), "Beatjap  /  Walls and barracks", font=ImageFont.load_default(size=27), fill=PAPER)
    for x, scene, title, yaw in ((24, yard, "Cellblock and perimeter", 26),
                                 (741, room, "Barracks interior", 35)):
        draw.rectangle((x, 65, x + 705, 598), fill=PANEL, outline=EDGE)
        draw.text((x + 16, 79), title, font=ImageFont.load_default(size=20), fill=PAPER)
        image = render(scene, textures, (690, 480), yaw=yaw, padding=11)
        canvas.paste(image, (x + 8, 109), image)
    canvas.save(output / "gap_n3_scene.png")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR,
                        help="Path to the Minecraft 26.3 client jar in the NeoForm cache.")
    args = parser.parse_args()
    output = ROOT / "_preview"
    output.mkdir(parents=True, exist_ok=True)
    with ZipFile(args.client_jar) as archive:
        specs = build_specs(archive)
        tiles = build_tiles()
        textures = {block_id(name): image for name, image in tiles.items()}
        write_assets(specs, tiles)
        contact_sheet(specs, tiles, textures, output)
        compound_scene(specs, archive, textures, output)


if __name__ == "__main__":
    main()
