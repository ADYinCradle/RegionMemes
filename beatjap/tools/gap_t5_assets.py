"""Generate the T5 architectural blocks and previews from hand-drawn pixel tiles."""

import json
import random
import runpy
from argparse import ArgumentParser
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageColor, ImageDraw


MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjap"
PREVIEW = MOD.parent / "_preview"

# Load the shared cuboid renderer by path to support python -I.
COMMON = runpy.run_path(str(MOD / "tools/city_wall_assets.py"))
CLIENT = COMMON["CLIENT"]
Vanilla = COMMON["Vanilla"]
PreviewRenderer = COMMON["PreviewRenderer"]
block_model = COMMON["block_model"]
cuboid = COMMON["cuboid"]
directional = COMMON["directional"]
variant = COMMON["variant"]
put_json = COMMON["put_json"]
label = COMMON["label"]
instance = COMMON["scene_instance"]
vanilla_state = COMMON["vanilla_state"]

NEAREST = Image.Resampling.NEAREST
IRON_RED = ("#843f34", "#72372e", "#934a3b", "#a25744")
RED_END = ("#753d32", "#65342c", "#8a4b3c", "#99604b")
BLUESTONE = ("#707d80", "#626e73", "#7c898a", "#8b9695")
BLUE_BRICK = ("#67747a", "#59656d", "#758186", "#818d8e")
GATE_STONE = ("#909589", "#7e847a", "#9ca193", "#aaaea1")
EAVE_STONE = ("#676f68", "#575f59", "#777f75", "#899083")
WOOD = ("#744b38", "#58392d", "#895b43", "#a47252")
CURTAIN = ("#793f46", "#60333b", "#89494e", "#9e5b58")


@dataclass
class BlockSpec:
    name: str
    zh: str
    en: str
    tiles: dict[str, Image.Image]
    models: dict[str, dict]
    state: dict
    swatches: tuple[str, ...]


def tile(color):
    return Image.new("RGB", (16, 16), color)


def grain(seed, palette, *, vertical=False, marks=15):
    """Sparse groups of adjacent texels, with strokes continuing across edges."""
    rng = random.Random(seed)
    image = tile(palette[0])
    colors = tuple(ImageColor.getrgb(color) for color in (palette[1], palette[2], palette[2]))
    for _ in range(marks):
        x, y = rng.randrange(16), rng.randrange(16)
        run = rng.randrange(2, 6 if vertical else 5)
        color = rng.choice(colors)
        for step in range(run):
            point = (x, (y + step) % 16) if vertical else ((x + step) % 16, y)
            image.putpixel(point, color)
    return image


def column_tiles(seed):
    side = grain(seed, IRON_RED, vertical=True)
    draw = ImageDraw.Draw(side)
    draw.line((3, 0, 3, 15), fill=IRON_RED[2])
    draw.line((12, 0, 12, 15), fill=IRON_RED[1])
    for y in (2, 8, 13):
        draw.line((5, y, 5, y + 1), fill=IRON_RED[3])
    end = grain(seed + 1, RED_END, marks=8)
    draw = ImageDraw.Draw(end)
    draw.line(((4, 8), (4, 5), (10, 5), (11, 6), (11, 10), (6, 10)), fill=RED_END[1])
    draw.line(((6, 8), (6, 7), (9, 7), (9, 8), (8, 8)), fill=RED_END[2])
    return side, end


def bluestone_tiles(seed):
    side = grain(seed, BLUESTONE)
    draw = ImageDraw.Draw(side)
    for y, color in ((8, BLUESTONE[3]), (9, BLUESTONE[1]), (10, BLUESTONE[2]),
                     (12, BLUESTONE[1]), (13, BLUESTONE[2]), (15, BLUESTONE[1])):
        draw.line((0, y, 15, y), fill=color)
    draw.line((2, 14, 5, 14), fill=BLUESTONE[2])
    draw.line((10, 11, 13, 11), fill=BLUESTONE[2])
    return side, grain(seed + 1, BLUESTONE, marks=20)


def rail_tiles():
    front = grain(531, WOOD)
    draw = ImageDraw.Draw(front)
    for y, color in ((2, WOOD[3]), (3, WOOD[2]), (4, WOOD[0]), (5, WOOD[1]),
                     (13, WOOD[3]), (14, WOOD[2]), (15, WOOD[1])):
        draw.line((0, y, 15, y), fill=color)
    for x in (1, 12):
        draw.line((x, 5, x, 12), fill=WOOD[3])
        draw.line((x + 2, 5, x + 2, 12), fill=WOOD[1])
        draw.line(((x + 1, 7), (x + 1, 8), (x + 1, 9)), fill=WOOD[2])
    draw.polygon(((7, 5), (9, 7), (9, 10), (8, 12), (6, 10), (6, 7)), fill=WOOD[1])
    draw.line(((6, 9), (6, 7), (7, 6), (8, 7), (8, 10), (7, 11)), fill=WOOD[3])
    draw.line((7, 8, 7, 9), fill=WOOD[2])
    return front, grain(532, WOOD, marks=12)


def brick_tile(seed):
    image = grain(seed, BLUE_BRICK, marks=26)
    draw = ImageDraw.Draw(image)
    for y, joint in ((0, 7), (8, 15)):
        draw.line((0, y, 15, y), fill=BLUE_BRICK[2])
        draw.line((0, y + 7, 15, y + 7), fill="#515b64")
        draw.line((joint, y, joint, y + 6), fill="#515b64")
        x = (joint + 1) % 16
        draw.line((x, y + 1, x, y + 5), fill=BLUE_BRICK[2])
    return image


def cloud_tile(seed):
    image = brick_tile(seed)
    draw = ImageDraw.Draw(image)
    # A stone tablet set into the brick courses, with a single cloud scroll in relief.
    draw.rectangle((1, 1, 14, 14), fill="#566069")
    draw.rectangle((2, 2, 13, 13), fill="#858e90")
    draw.rectangle((3, 3, 12, 12), fill="#647178")
    draw.line((3, 3, 12, 3, 12, 12), fill="#59636a")
    draw.line((3, 4, 3, 12, 11, 12), fill="#737f83")
    outline = ((3, 9), (5, 9), (4, 8), (4, 7), (6, 5), (8, 5), (9, 6),
               (10, 6), (12, 8), (12, 9), (11, 10), (9, 10), (8, 9),
               (7, 9), (6, 10), (3, 10))
    draw.polygon([(x, y + 1) for x, y in outline], fill="#4e5a62")
    draw.polygon(outline, fill="#8e999a")
    draw.line(((4, 7), (6, 5), (8, 5), (9, 6), (10, 6)), fill="#a6ada8")
    draw.line(((6, 8), (6, 7), (7, 7), (8, 8), (10, 8), (10, 9), (9, 9)), fill="#5d6b73")
    draw.line((3, 9, 5, 9), fill="#a6ada8")
    return image


def stone_post_tiles(seed):
    front = grain(seed, GATE_STONE, vertical=True, marks=18)
    draw = ImageDraw.Draw(front)
    draw.line((2, 0, 2, 15), fill=GATE_STONE[3])
    draw.line((3, 0, 3, 15), fill=GATE_STONE[2])
    draw.line((12, 0, 12, 15), fill=GATE_STONE[1])
    draw.line((13, 0, 13, 15), fill="#6e766e")
    return front, grain(seed + 1, GATE_STONE, marks=20)


def lintel_tile(seed):
    face = grain(seed, GATE_STONE, marks=18)
    draw = ImageDraw.Draw(face)
    for y, color in ((0, GATE_STONE[3]), (2, GATE_STONE[1]), (3, GATE_STONE[3]),
                     (12, GATE_STONE[1]), (14, GATE_STONE[3]), (15, GATE_STONE[1])):
        draw.line((0, y, 15, y), fill=color)
    for x in (0, 8):
        draw.line(((x, 9), (x + 2, 9), (x + 4, 7), (x + 5, 7), (x + 6, 8), (x + 7, 8)),
                  fill="#6e766e", width=1)
        draw.line(((x, 8), (x + 2, 8), (x + 4, 6), (x + 5, 6), (x + 6, 7), (x + 7, 7)),
                  fill=GATE_STONE[3])
        draw.point((x + 4, 9), fill=GATE_STONE[3])
    return face


def eave_tiles():
    rim = grain(572, EAVE_STONE, marks=18)
    draw = ImageDraw.Draw(rim)
    for y, color in ((3, EAVE_STONE[2]), (7, EAVE_STONE[1]), (8, EAVE_STONE[3]),
                     (12, "#4c544e"), (13, EAVE_STONE[2]), (15, EAVE_STONE[1])):
        draw.line((0, y, 15, y), fill=color)
    for x in (0, 4, 8, 12):
        draw.line(((x, 11), (x, 9), (x + 1, 8), (x + 2, 8), (x + 3, 9), (x + 3, 11)),
                  fill=EAVE_STONE[1])
        draw.line((x + 1, 10, x + 2, 10), fill=EAVE_STONE[3])
    roof = grain(573, EAVE_STONE, vertical=True, marks=10)
    draw = ImageDraw.Draw(roof)
    for x in (0, 4, 8, 12):
        draw.line((x, 0, x, 15), fill=EAVE_STONE[1])
        draw.line((x + 1, 0, x + 1, 15), fill=EAVE_STONE[2])
    draw.rectangle((0, 6, 15, 9), fill=EAVE_STONE[2])
    draw.line((0, 6, 15, 6), fill=EAVE_STONE[3])
    draw.line((0, 9, 15, 9), fill=EAVE_STONE[1])
    for x in (3, 7, 11, 15):
        draw.point((x, 7), fill=EAVE_STONE[3])
    return rim, roof


def plaque_tile():
    image = lintel_tile(581)
    draw = ImageDraw.Draw(image)
    draw.rectangle((1, 2, 14, 14), fill="#bbb096")
    draw.rectangle((2, 3, 13, 13), fill="#3c4641")
    draw.line((1, 14, 14, 14), fill="#777b68")

    # One hand-pixelled character, 福. Left radical 礻 and right component 畐.
    glyph = (
        ".#...######",
        "...........",
        "####..####.",
        "...#..#..#.",
        "..#...####.",
        ".###.......",
        "#.#..######",
        "..#..#.#..#",
        "..#..######",
        "..#..#.#..#",
        "..#..######",
    )
    for y, row in enumerate(glyph, start=3):
        for x, pixel in enumerate(row, start=3):
            if pixel == "#":
                draw.point((x, y), fill="#d5c19a")
    return image


def curtain_tiles():
    front = tile(CURTAIN[0])
    draw = ImageDraw.Draw(front)
    for left, right, color in ((1, 2, CURTAIN[2]), (4, 5, CURTAIN[1]), (6, 6, CURTAIN[2]),
                               (7, 8, CURTAIN[3]), (9, 9, CURTAIN[2]), (11, 12, CURTAIN[1]),
                               (13, 14, CURTAIN[2])):
        draw.rectangle((left, 0, right, 15), fill=color)
    for x in (2, 7, 13):
        draw.line((x, 1, x, 4), fill=CURTAIN[3])
        draw.line((x + 1, 11, x + 1, 12), fill=CURTAIN[2])
    draw.line((0, 14, 15, 14), fill="#a7865d")
    draw.line((0, 15, 15, 15), fill="#6c4842")
    valance = grain(593, CURTAIN, marks=8)
    draw = ImageDraw.Draw(valance)
    draw.line((0, 0, 15, 0), fill=CURTAIN[2])
    draw.line((0, 1, 15, 1), fill="#b09265")
    draw.line((0, 2, 15, 2), fill="#70473f")
    for x in (2, 6, 10, 14):
        draw.point((x, 2), fill="#bf9e69")
    return front, valance


def screen_tile():
    front = grain(610, WOOD, vertical=True, marks=19)
    draw = ImageDraw.Draw(front)
    draw.rectangle((1, 2, 14, 10), fill="#593e33")
    draw.rectangle((2, 2, 13, 9), fill="#a08a63")
    draw.rectangle((2, 3, 13, 8), fill="#af976d")
    for x in (4, 10):
        draw.line(((x, 2), (x, 4), (x + 2, 4), (x + 2, 6), (x, 6), (x, 9)), fill="#5c4031")
        draw.line(((x - 1, 2), (x - 1, 5), (x + 1, 5), (x + 1, 7), (x - 1, 7), (x - 1, 9)),
                  fill="#c0a878")
    draw.line((2, 5, 13, 5), fill="#674735")
    draw.line((2, 6, 13, 6), fill="#967450")
    draw.rectangle((2, 11, 13, 14), fill="#5c3b2e")
    draw.rectangle((3, 12, 12, 13), fill="#895b43")
    draw.line((3, 13, 12, 13), fill="#a26b4b")
    draw.line((0, 1, 15, 1), fill=WOOD[3])
    draw.line((0, 10, 15, 10), fill=WOOD[3])
    draw.line((0, 15, 15, 15), fill=WOOD[1])
    for x in (0, 15):
        draw.line((x, 2, x, 14), fill=WOOD[1])
    return front


def frame(start, end, front="front", trim="trim", **faces):
    return cuboid(start, end, trim, north={"texture": "#" + front}, south={"texture": "#" + front}, **faces)


def single(name, zh, en, images, elements, *, facing=False, swatch="front"):
    name = "t5_" + name
    refs = {key: name + ("" if key == "front" else "_" + key) for key in images}
    model = block_model(refs, *elements)
    state = directional(name) if facing else {"variants": {"": variant(name)}}
    return BlockSpec(name, zh, en, {refs[key]: image for key, image in images.items()},
                     {name: model}, state, (refs[swatch],))


def varied(factory, seeds):
    """Add subtle texel variation while retaining the same trim and silhouette."""
    versions = [factory(seed) for seed in seeds]
    primary = versions[0]
    variants = []
    for index, spec in enumerate(versions, start=1):
        suffix = "" if index == 1 else f"_v{index}"
        model_id = spec.name + suffix
        variants.append(variant(model_id))
        if index == 1:
            continue
        primary.tiles.update({key + suffix: tile for key, tile in spec.tiles.items()})
        model = spec.models[spec.name]
        textures = {key: ref + suffix if ref.startswith("beatjap:") else ref
                    for key, ref in model["textures"].items()}
        primary.models[model_id] = {**model, "textures": textures}
        primary.swatches += tuple(key + suffix for key in spec.swatches)
    primary.state = {"variants": {"": variants}}
    return primary


COLUMN = cuboid((3, 0, 3), (13, 16, 13), "front", up={"texture": "#end"}, down={"texture": "#end"})
BASE = (
    cuboid((0, 0, 0), (16, 3, 16), "front", up={"texture": "#top"}, down={"texture": "#top"}),
    cuboid((1, 3, 1), (15, 6, 15), "front", up={"texture": "#top"}),
    cuboid((2, 6, 2), (14, 8, 14), "front", up={"texture": "#top"}),
    cuboid((3, 8, 3), (13, 16, 13), "shaft", up={"texture": "#end"}),
)
LINTEL = (
    frame((0, 0, 2), (16, 2, 14)),
    frame((0, 2, 3), (16, 13, 13)),
    frame((0, 13, 1), (16, 16, 15)),
)


def red_column(seed):
    side, end = column_tiles(seed)
    return single("red_pillar", "朱红木柱", "Iron-Red Timber Column", {"front": side, "end": end}, (COLUMN,))


def blue_base(seed):
    side, top = bluestone_tiles(seed)
    shaft, end = column_tiles(seed + 10)
    return single("bluestone_base", "青石柱础", "Bluestone Column Base",
                  {"front": side, "top": top, "shaft": shaft, "end": end}, BASE)


def shadow_wall(seed):
    return single("cloud_relief", "照壁中心砖雕", "Cloud-Scroll Screen Wall Relief",
                  {"front": cloud_tile(seed), "trim": brick_tile(seed)},
                  (frame((0, 0, 0), (16, 16, 16)),), facing=True)


def gate_post(seed):
    front, end = stone_post_tiles(seed)
    post = cuboid((2, 0, 2), (14, 16, 14), "front", up={"texture": "#end"}, down={"texture": "#end"})
    return single("paifang_pillar", "石牌坊柱", "Paifang Stone Pier", {"front": front, "end": end}, (post,))


def block_specs():
    rail, edge = rail_tiles()
    rim, roof = eave_tiles()
    curtain, valance = curtain_tiles()
    stone = grain(568, GATE_STONE, marks=20)
    yield varied(red_column, (510, 511, 512))
    yield varied(blue_base, (520, 521, 522))
    yield single("carved_balustrade", "雕花木栏板", "Carved Timber Balustrade",
                 {"front": rail, "trim": edge}, (
                     frame((0, 0, 5), (16, 3, 11)),
                     frame((0, 11, 5), (16, 14, 11)),
                     *(frame((x0, 3, 6), (x1, 11, 10)) for x0, x1 in ((1, 4), (6, 10), (12, 15))),
                 ), facing=True)
    yield shadow_wall(540)
    yield varied(gate_post, (550, 551, 552))
    yield single("paifang_lintel", "石牌坊额枋", "Paifang Carved Lintel",
                 {"front": lintel_tile(560), "trim": stone}, LINTEL, facing=True)
    yield single("paifang_eave", "石牌坊顶檐", "Paifang Crown Eave",
                 {"front": rim, "roof": roof, "trim": grain(574, EAVE_STONE, marks=12)}, (
                     frame((0, 0, 3), (16, 4, 13)),
                     frame((0, 4, 0), (16, 8, 16), up={"texture": "#roof"}),
                     frame((0, 8, 3), (16, 13, 13), up={"texture": "#roof"}),
                 ), facing=True, swatch="roof")
    yield single("paifang_plaque", "石牌坊匾额心", "Paifang Fortune Plaque",
                 {"front": plaque_tile(), "trim": stone}, LINTEL, facing=True)
    yield single("stage_curtain", "戏台幕布", "Opera Stage Curtain",
                 {"front": curtain, "trim": valance, "edge": grain(594, CURTAIN, vertical=True, marks=8)}, (
                     frame((0, 0, 7), (16, 13, 9), trim="edge"),
                     cuboid((0, 13, 6), (16, 16, 10), "trim"),
                 ), facing=True)
    yield single("carved_screen", "雕花隔扇", "Carved Lattice Screen",
                 {"front": screen_tile(), "trim": grain(611, WOOD, vertical=True)}, (
                     frame((0, 0, 5), (16, 2, 11)),
                     frame((0, 2, 6), (16, 15, 10)),
                     frame((0, 15, 5), (16, 16, 11)),
                 ), facing=True)


def item_icon(renderer, name):
    yaw = 19 if name.endswith(("plaque", "relief", "screen", "balustrade", "curtain")) else 33
    sample = renderer.render([instance(variant(name), 0, 0, 0)], (96, 96), yaw=yaw, elevation=24, margin=6)
    return sample.resize((16, 16), NEAREST)


def write_assets(specs, icons):
    for folder in ("textures/block", "textures/item"):
        (ASSETS / folder).mkdir(parents=True, exist_ok=True)
    fragment_path = MOD.parent / "_lang_fragment.json"
    fragment = json.loads(fragment_path.read_text(encoding="utf-8")) if fragment_path.exists() else {}
    for spec in specs:
        name = spec.name
        for texture_id, image in spec.tiles.items():
            image.save(ASSETS / f"textures/block/{texture_id}.png")
        icons[name].save(ASSETS / f"textures/item/{name}.png")
        for model_id, model in spec.models.items():
            put_json(ASSETS / f"models/block/{model_id}.json", model)
        put_json(ASSETS / f"blockstates/{name}.json", spec.state)
        put_json(ASSETS / f"models/item/{name}.json", {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": f"beatjap:item/{name}"},
        })
        put_json(ASSETS / f"items/{name}.json", {
            "model": {"type": "minecraft:model", "model": f"beatjap:item/{name}"},
        })
        fragment.setdefault("zh_cn", {})[f"block.beatjap.{name}"] = spec.zh
        fragment.setdefault("en_us", {})[f"block.beatjap.{name}"] = spec.en
    put_json(fragment_path, fragment)


PAPER = "#e8e6dc"
CARD = "#f4f0e6"
INK = "#292e2a"
MUTED = "#59625b"
RULE = "#d3d0c4"
SLOT = "#c7c9bf"


def swatch_grid(spec, scale=3):
    sheet = Image.new("RGB", (48, 48))
    rng = random.Random(626)
    order = [rng.choice(spec.swatches) for _ in range(9)]
    order[:len(spec.swatches)] = spec.swatches
    for index, tile_name in enumerate(order):
        sheet.paste(spec.tiles[tile_name], (index % 3 * 16, index // 3 * 16))
    return sheet.resize((48 * scale, 48 * scale), NEAREST)


def gallery(specs, icons, renderer):
    sheet = Image.new("RGB", (1024, 1244), PAPER)
    draw = ImageDraw.Draw(sheet)
    label(draw, (24, 18), "Beatjap  /  Timber and stone architecture", 28, INK)
    label(draw, (24, 53), "Minecraft 26.3  ·  3 x 3 repeats, 45° models, and 16 px inventory sprites", 16, MUTED)
    for index, spec in enumerate(specs):
        x, y = 24 + index % 2 * 494, 91 + index // 2 * 197
        draw.rectangle((x, y, x + 481, y + 185), fill=CARD, outline=RULE)
        label(draw, (x + 12, y + 7), spec.en, 17, INK)
        sheet.paste(swatch_grid(spec), (x + 12, y + 31))
        draw.line((x + 168, y + 32, x + 168, y + 174), fill=RULE)
        model = renderer.render([instance(variant(spec.name), 0, 0, 0)], (218, 148), scale=5.4, margin=6)
        sheet.paste(model, (x + 173, y + 29), model)
        ix, iy = x + 412, y + 78
        draw.rectangle((ix - 5, iy - 5, ix + 52, iy + 52), fill=SLOT, outline=RULE)
        icon = icons[spec.name].resize((48, 48), NEAREST)
        sheet.paste(icon, (ix, iy), icon)

    eave = next(spec for spec in specs if spec.name == "t5_paifang_eave")
    draw.rectangle((24, 1076, 998, 1220), fill=CARD, outline=RULE)
    label(draw, (35, 1090), "Paifang eave", 18, INK)
    label(draw, (35, 1117), "Cardinal facings", 15, MUTED)
    for index, name in enumerate(("north", "east", "south", "west")):
        x = 233 + index * 184
        state = eave.state["variants"]["facing=" + name]
        sample = renderer.render([instance(state, 0, 0, 0)], (165, 109), scale=4.45)
        sheet.paste(sample, (x, 1082), sample)
        label(draw, (x + 82, 1195), name.title(), 14, MUTED, anchor="mt")
    sheet.save(PREVIEW / "gap_t5.png")


def vanilla_variants(vanilla, name):
    return json.loads(vanilla.read(f"blockstates/{name}.json"))["variants"]


def opera_courtyard(renderer, grass, steve):
    courtyard = []
    brick = vanilla_state("stone_bricks")
    paving = vanilla_state("polished_andesite")
    beam = vanilla_state("dark_oak_planks")
    tile_block = vanilla_state("deepslate_tiles")
    slab = vanilla_variants(renderer.vanilla, "deepslate_tile_slab")["type=bottom"]
    steps = vanilla_variants(renderer.vanilla, "deepslate_tile_stairs")
    stairs = {facing: steps[f"facing={facing},half=bottom,shape=straight"] for facing in ("north", "south")}
    stair_entry = vanilla_variants(renderer.vanilla, "stone_brick_stairs")[
        "facing=north,half=bottom,shape=straight"
    ]
    courtyard.extend(instance(paving if 2 <= x <= 8 and 4 <= z <= 6 else grass, x, -1, z)
                     for x in range(13) for z in range(-1, 7))
    courtyard.extend(instance(brick, x, 0, z) for x in range(1, 8) for z in range(4))
    courtyard.append(instance(stair_entry, 4, 0, 4))
    for x in (1, 7):
        for z in (0, 3):
            courtyard.append(instance(variant("t5_bluestone_base"), x, 1, z))
            for y in (2, 3):
                suffix = "_v2" if (x + y + z) % 3 == 0 else "_v3"
                courtyard.append(instance(variant("t5_red_pillar" + suffix), x, y, z))
    courtyard.extend(instance(beam, x, 4, z) for x in range(1, 8) for z in range(4))
    for x in range(9):
        for z, y, facing in ((-1, 4, "south"), (0, 5, "south"), (3, 5, "north"), (4, 4, "north")):
            courtyard.append(instance(stairs[facing], x, y, z))
        for z in (1, 2):
            courtyard.append(instance(tile_block, x, 5, z))
            courtyard.append(instance(slab, x, 6, z))
    courtyard.extend(instance(variant("t5_stage_curtain"), x, 3, 3) for x in range(3, 6))
    courtyard.extend(instance(variant("t5_carved_screen"), x, y, 1) for x in (2, 6) for y in (1, 2))
    courtyard.extend(instance(variant("t5_carved_balustrade"), x, 1, 3) for x in (2, 3, 5, 6))

    for x in range(9, 12):
        for y in (0, 1, 2):
            state = variant("t5_cloud_relief") if (x, y) == (10, 1) else brick
            courtyard.append(instance(state, x, y, 3))
        courtyard.append(instance(slab, x, 3, 3))
    courtyard.append(instance(steve, 8, 0, 5))
    return courtyard


def three_bay_gate(grass):
    ground = vanilla_state("stone_bricks")
    pier_base = vanilla_state("polished_andesite")
    gate = [instance(ground if 0 <= x <= 8 and z in (0, 1) else grass, x, -1, z)
            for x in range(-1, 10) for z in range(-1, 3)]
    for x in (0, 2, 6, 8):
        gate.append(instance(pier_base, x, 0, 0))
        gate.extend(instance(variant("t5_paifang_pillar" + suffix), x, y, 0)
                    for y, suffix in ((1, ""), (2, "_v2")))
    for x in (0, 1, 2, 6, 7, 8):
        gate.append(instance(variant("t5_paifang_lintel"), x, 3, 0))
    for x in range(9):
        y = 4 if 2 <= x <= 6 else 3
        if y == 4:
            beam = "t5_paifang_plaque" if x == 4 else "t5_paifang_lintel"
            gate.append(instance(variant(beam), x, y, 0))
        gate.append(instance(variant("t5_paifang_eave"), x, y + 1, 0))
    return gate


def scene_preview(renderer):
    grass = COMMON["scene_grass"](renderer)
    steve = COMMON["scene_steve"](renderer)
    sheet = Image.new("RGB", (1536, 696), PAPER)
    draw = ImageDraw.Draw(sheet)
    label(draw, (24, 17), "Beatjap  /  Architecture in use", 30, INK)
    label(draw, (25, 57), "Vanilla Minecraft 26.3 stone, roofing, grass and Steve", 17, MUTED)
    scenes = (
        (24, 886, "Opera stage and cloud screen wall", opera_courtyard(renderer, grass, steve), 19, 17),
        (926, 586, "Three-bay stone paifang", three_bay_gate(grass), 15, 18),
    )
    for x, width, title, objects, yaw, elevation in scenes:
        draw.rectangle((x, 93, x + width, 667), fill="#d5ddd5", outline=RULE)
        draw.rectangle((x + 1, 94, x + width - 1, 127), fill=CARD)
        label(draw, (x + 12, 101), title, 17, INK)
        sprite = renderer.render(objects, (width - 10, 529), yaw=yaw, elevation=elevation, margin=22)
        sheet.paste(sprite, (x + 5, 132), sprite)
    sheet.save(PREVIEW / "gap_t5_scene.png")


def main(jar):
    with ZipFile(jar) as archive:
        version = json.loads(archive.read("version.json"))["id"]
        if version != "26.3":
            raise ValueError(f"Expected the Minecraft 26.3 client jar, got {version}")
        specs = list(block_specs())
        tiles = {name: image for spec in specs for name, image in spec.tiles.items()}
        renderer = PreviewRenderer(specs, tiles, Vanilla(archive))
        icons = {spec.name: item_icon(renderer, spec.name) for spec in specs}
        PREVIEW.mkdir(parents=True, exist_ok=True)
        gallery(specs, icons, renderer)
        scene_preview(renderer)
        write_assets(specs, icons)
    print(f"Generated {len(specs)} T5 blocks, {len(tiles)} block textures and {len(icons)} item icons.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT, help="Minecraft 26.3 client jar (NeoForm cache by default).")
    main(parser.parse_args().client_jar)
