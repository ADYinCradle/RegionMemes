"""Generate the F4 tent and field furnishings pack and its two art previews."""

import json
import random
import runpy
from argparse import ArgumentParser
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageOps


MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjap"
PREVIEW = MOD.parent / "_preview"
# Reuse the F1 UV, vanilla model, and orthographic preview code under Python -I.
shared = SimpleNamespace(**runpy.run_path(str(MOD / "tools/concrete_assets.py")))
NEAREST = Image.Resampling.NEAREST
DIRECTIONS = ("north", "east", "south", "west")
FULL = (0, 0, 16, 16)
FINISH_SUFFIXES = ("", "_2", "_3")


@dataclass(frozen=True)
class BlockSpec:
    name: str
    zh: str
    en: str
    form: str = "prop"
    material: str = ""
    sample: str = ""

    @property
    def id(self):
        return "f4_" + self.name


SPECS = (
    BlockSpec("olive_canvas_wall", "军绿帆布墙", "Olive Canvas Wall", "wall", "olive"),
    BlockSpec("olive_canvas_roof", "军绿帆布斜顶", "Olive Canvas Roof", "stairs", "olive"),
    BlockSpec("white_canvas_wall", "白帆布墙", "White Canvas Wall", "wall", "white"),
    BlockSpec("white_canvas_roof", "白帆布斜顶", "White Canvas Roof", "stairs", "white"),
    BlockSpec("sand_table", "作战沙盘桌", "Tactical Sand Table", sample="sand_tray"),
    BlockSpec("medical_chest", "医药箱", "Medical Chest", sample="medical_lid"),
    BlockSpec("field_cot", "行军床兼担架", "Field Cot and Stretcher", "cot", sample="cot_foot"),
    BlockSpec("reloading_bench", "复装子弹工作台", "Ammunition Reloading Bench", sample="bench_top"),
)

CANVAS = {
    "olive": ("#5b6343", "#646c49", "#6e7752", "#79815a", "#8b9167"),
    "white": ("#b6ad98", "#c4bba6", "#cfc7b2", "#d9d1bc", "#e6ddc7"),
}
WALNUT = ("#59412c", "#765638", "#83613e", "#916e47", "#a07b50")
CHEST = ("#6b6958", "#a0997d", "#b1a88b", "#bdb496", "#c9bfa0")
IRON = ("#38413d", "#515853", "#646e66", "#899088")
RUST_RED = ("#503a32", "#74483a", "#8d5745", "#a36850")


def grain(draw, rng, dark, light):
    for y in (2, 4, 6, 8, 10, 12, 14):
        x = rng.randrange(1, 14)
        length = rng.choice((1, 2, 3))
        draw.line((x, y, min(14, x + length - 1), y), fill=rng.choice((dark, light)))


def canvas_tile(material, variation=0, roof=False):
    seam, fold, cloth, light, stitch = CANVAS[material]
    rng = random.Random(4425 + variation + 13 * roof)
    result = Image.new("RGBA", (16, 16), cloth)
    draw = ImageDraw.Draw(result)
    grain(draw, rng, fold, light)
    if roof:
        # The pitched surface is pulled taut between its ribs.
        major, hem = ((4, 11), (7, 2), (3, 9))[variation]
        draw.polygon([(1, major + 2), (4, major + 1), (7, major + 1), (9, major),
                      (13, major), (10, major + 1), (7, major + 2), (3, major + 3)], fill=fold)
        draw.line([(2, major + 4), (4, major + 3), (7, major + 3), (10, major + 2)], fill=light)
        draw.line([(3, hem + 1), (8, hem + 1), (10, hem), (14, hem)], fill=fold)
        draw.point([(4, hem + 2), (8, hem + 2), (12, hem + 1)], fill=stitch)
        return result

    creases = (
        ([(2, 14), (3, 11), (3, 8), (5, 4), (5, 8), (4, 11), (4, 13)],
         [(5, 9), (5, 11), (4, 13)]),
        ([(8, 2), (10, 5), (10, 8), (12, 12), (10, 11), (9, 9), (9, 5)],
         [(11, 6), (11, 8), (12, 10)]),
        ([(5, 12), (6, 9), (6, 6), (8, 3), (8, 7), (7, 9), (7, 11)],
         [(8, 7), (8, 9), (7, 11)]),
    )
    shadow, highlight = creases[variation]
    draw.polygon(shadow, fill=fold)
    draw.line(highlight, fill=light)
    draw.line([(13, 3), (12, 6), (12, 8)], fill=fold)
    # Keep the stitched join aligned across all three wall models.
    draw.line((8, 0, 8, 15), fill=fold)
    draw.line((9, 0, 9, 15), fill=light)
    for y in (2, 6, 10, 14):
        draw.point((8, y), fill=seam)
        draw.point((9, y), fill=stitch)
    return result


def timber(seed, colors=WALNUT, board=True):
    dark, shade, base, mid, light = colors
    rng = random.Random(seed)
    result = Image.new("RGBA", (16, 16), base)
    draw = ImageDraw.Draw(result)
    if board:
        for y, fill in ((0, base), (6, mid), (11, shade)):
            draw.rectangle((0, y, 15, y + (5 if y == 0 else 4)), fill=fill)
            draw.line((0, y, 15, y), fill=light if y else mid)
            if y:
                draw.line((0, y - 1, 15, y - 1), fill=dark)
    for y in (2, 4, 8, 10, 13, 14):
        x = rng.randrange(1, 12)
        draw.line((x, y, x + rng.randrange(1, 5), y), fill=rng.choice((shade, dark, mid)))
    return result


def metal_tile(colors):
    dark, shadow, base, shine = colors
    result = Image.new("RGBA", (16, 16), base)
    draw = ImageDraw.Draw(result)
    draw.line((0, 0, 15, 0), fill=shine)
    draw.rectangle((0, 13, 15, 15), fill=shadow)
    draw.line((0, 15, 15, 15), fill=dark)
    draw.line((2, 4, 8, 4), fill=shine)
    draw.line((9, 10, 14, 10), fill=shadow)
    return result


def sand_tray():
    result = timber(4431)
    draw = ImageDraw.Draw(result)
    draw.rectangle((1, 1, 14, 14), fill="#634e31")
    draw.rectangle((2, 2, 13, 13), fill="#bea57a")
    draw.line((2, 2, 13, 2), fill="#9f875d")
    # Stepped pixels outline the relief levels, with a river in the valley.
    contours = (
        ("#a48e63", "#bfaa78", [(2, 4), (5, 4), (6, 3), (10, 3), (12, 5),
                                (12, 8), (9, 9), (7, 11), (4, 11), (2, 9)]),
        ("#8f7b50", "#b7a06a", [(3, 6), (5, 6), (7, 4), (9, 4), (11, 6),
                                (10, 8), (8, 8), (5, 10), (3, 9)]),
        ("#85784e", "#cbb680", [(4, 7), (6, 7), (7, 5), (9, 5), (10, 6),
                                (8, 7), (6, 9), (4, 9)]),
    )
    for outline, fill, pixels in contours:
        draw.polygon(pixels, fill=fill, outline=outline)
    draw.line([(2, 13), (5, 13), (7, 12), (10, 12), (13, 9)], fill="#667e75")
    draw.point([(7, 12), (10, 12)], fill="#80948a")
    draw.point((6, 8), fill="#955043")
    draw.point((11, 6), fill="#e9d09a")
    draw.line((0, 0, 15, 0), fill="#aa8353")
    draw.line((0, 0, 0, 14), fill="#967147")
    return result


def medical_tiles():
    lid = timber(4467, CHEST, board=False)
    draw = ImageDraw.Draw(lid)
    draw.rectangle((0, 0, 15, 15), outline="#8b826b")
    draw.line((1, 1, 14, 1), fill="#d5cbaa")
    draw.rectangle((4, 3, 11, 12), fill="#ddd4b8")
    draw.rectangle((7, 4, 8, 11), fill="#a14339")
    draw.rectangle((5, 7, 10, 8), fill="#a14339")
    draw.line((7, 4, 7, 7), fill="#ba5a49")
    draw.point((5, 7), fill="#ba5a49")
    side = timber(4413, CHEST, board=False)
    draw = ImageDraw.Draw(side)
    draw.line((0, 10, 15, 10), fill="#968e74")
    draw.line((0, 11, 15, 11), fill="#bdb496")
    for x in (1, 13):
        draw.rectangle((x, 0, x + 1, 15), fill="#8e866d")
        draw.line((x, 0, x, 15), fill="#c6b894")
        draw.point([(x + 1, 3), (x + 1, 12)], fill="#6b6a57")
    draw.line((0, 15, 15, 15), fill="#6b6958")
    front = side.copy()
    draw = ImageDraw.Draw(front)
    for x in (4, 10):
        draw.rectangle((x, 0, x + 1, 4), fill="#53574a")
        draw.line((x, 1, x + 1, 1), fill="#9c9f8a")
    return {"medical_lid": lid, "medical_side": side, "medical_front": front}


def cot_tiles():
    result = {}
    palette = ("#958057", "#a48f64", "#b09c71", "#bdab7e", "#cbb98e")
    for end, seed in (("head", 4480), ("foot", 4481)):
        image = Image.new("RGBA", (16, 16), palette[2])
        draw = ImageDraw.Draw(image)
        grain(draw, random.Random(seed), palette[1], palette[3])
        for x in (1, 14):
            draw.line((x, 0, x, 15), fill=palette[0])
        for x in (2, 13):
            draw.line((x, 0, x, 15), fill=palette[3])
            draw.point([(x, y) for y in (2, 6, 10, 14)], fill=palette[4])
        y = 0 if end == "head" else 15
        draw.line((2, y, 13, y), fill=palette[1])
        result["cot_" + end] = image
    cushion = Image.new("RGBA", (16, 16), "#d0bd93")
    draw = ImageDraw.Draw(cushion)
    draw.line((0, 0, 15, 0), fill="#e3d3ad")
    draw.line((0, 15, 15, 15), fill="#ac9a73")
    draw.line((3, 4, 9, 4), fill="#d8c79f")
    result["cot_pillow"] = cushion
    return result


def bench_tiles():
    top = timber(4490)
    draw = ImageDraw.Draw(top)
    draw.rectangle((2, 2, 10, 12), fill="#684b34")
    draw.rectangle((3, 3, 9, 11), fill="#96734f")
    draw.line((4, 8, 8, 8), fill="#a4835a")
    for x, y in ((5, 5), (7, 6), (5, 10)):
        draw.line((x, y, x + 1, y), fill="#a78145")
        draw.point((x, y), fill="#cfad65")
    apron = timber(4491)
    draw = ImageDraw.Draw(apron)
    draw.line((1, 1, 14, 1), fill="#a78053")
    draw.line((0, 15, 15, 15), fill="#553d2a")
    for x in (2, 13):
        draw.point((x, 7), fill="#77776c")
    return {"bench_top": top, "bench_apron": apron,
            "bench_iron": metal_tile(IRON), "bench_red": metal_tile(RUST_RED)}


def textures():
    result = {}
    for material in CANVAS:
        for i, finish in enumerate(FINISH_SUFFIXES, 1):
            result[f"{material}_canvas_{i}"] = canvas_tile(material, i - 1)
            result[material + "_canvas_roof" + finish] = canvas_tile(material, i - 1, roof=True)
    result.update(wood=timber(4410), upright=timber(4411, board=False).transpose(Image.Transpose.ROTATE_90),
                  sand_tray=sand_tray())
    result.update(medical_tiles())
    result.update(cot_tiles())
    result.update(bench_tiles())
    return {"f4_" + key: tile for key, tile in result.items()}


def tile_ref(key):
    return "beatjap:block/f4_" + key


def model_ref(name):
    return "beatjap:block/" + name


def box(start, end, texture, mapped=None, omit=()):
    faces = {}
    for direction in shared.box_uv(start, end):
        if direction in omit:
            continue
        key, uv = (mapped or {}).get(direction, (texture, FULL))
        faces[direction] = {"texture": "#" + key, "uv": uv}
    return {"from": start, "to": end, "faces": faces}


def furniture_model(elements, particle="wood"):
    tiles = {face["texture"][1:] for part in elements for face in part["faces"].values()}
    return {"parent": "minecraft:block/block",
            "textures": {"particle": "#" + particle, **{key: tile_ref(key) for key in sorted(tiles)}},
            "elements": elements}


def wall_model(material, variation):
    start, end = (0, 0, 7), (16, 16, 9)
    uv = shared.box_uv(start, end)
    faces = {direction: ("cloth", FULL) if direction in ("north", "south") else ("edge", uv[direction])
             for direction in uv}
    panel = box(start, end, "cloth", faces)
    for direction in ("west", "east", "up", "down"):
        panel["faces"][direction]["cullface"] = direction
    return {"parent": "minecraft:block/block",
            "textures": {"particle": "#cloth", "cloth": tile_ref(f"{material}_canvas_{variation}"),
                         "edge": tile_ref(material + "_canvas_roof" + FINISH_SUFFIXES[variation - 1])},
            "elements": [panel]}


def sand_table():
    legs = [box((x, 0, z), (x + 2, 11, z + 2), "upright") for x in (2, 12) for z in (2, 12)]
    return furniture_model([
        *legs,
        box((3, 4, 7), (13, 6, 9), "wood"),
        box((0, 11, 0), (16, 14, 16), "wood",
            {**dict.fromkeys(DIRECTIONS, ("wood", (0, 0, 16, 3))), "up": ("sand_tray", FULL)}),
    ])


def medical_chest():
    return furniture_model([
        box((2, 0, 3), (14, 7, 13), "medical_side", {"north": ("medical_front", FULL)}),
        box((1.5, 7, 2.5), (14.5, 8, 13.5), "medical_side", {"up": ("medical_lid", FULL)}),
    ], "medical_side")


def field_cot(head):
    deck = "cot_head" if head else "cot_foot"
    z0, z1 = (2, 16) if head else (0, 14)
    seam = ("south",) if head else ("north",)
    leg_z = 5 if head else 9
    parts = [box((3, 5, z0), (13, 6.5, z1), deck, omit=seam)]
    for x in (2, 12):
        parts.append(box((x, 4.5, 0 if head else z0), (x + 2, 6, z1 if head else 16),
                         "wood", omit=seam))
        parts.append(box((x, 0, leg_z), (x + 2, 4.5, leg_z + 2), "upright"))
    if head:
        parts.append(box((4, 6.5, 3), (12, 8, 7), "cot_pillow"))
    return furniture_model(parts, deck)


def reloading_bench():
    # The painted iron tool is a decorative silhouette at Minecraft scale.
    return furniture_model([
        box((1, 0, 2), (3, 11, 14), "upright"),
        box((13, 0, 2), (15, 11, 14), "upright"),
        box((3, 2, 10), (13, 5, 13), "wood"),
        box((0, 11, 0), (16, 14, 16), "bench_apron", {"up": ("bench_top", FULL)}),
        box((10, 14, 5), (15, 15, 11), "bench_iron"),
        box((10, 15, 5), (11.5, 19.5, 8), "bench_red"),
        box((11.5, 18, 5), (14.5, 19.5, 8), "bench_red"),
        box((13, 16.5, 6), (14, 18, 7), "bench_iron"),
        box((10.25, 15.5, 8), (11.25, 16.5, 12), "bench_iron"),
    ], "bench_apron")


PROPS = {"sand_table": sand_table, "medical_chest": medical_chest, "reloading_bench": reloading_bench}


def make_block(jar, spec):
    name = spec.id
    if spec.form == "stairs":
        models = {}
        for i, finish in enumerate(FINISH_SUFFIXES, 1):
            side = tile_ref(f"{spec.material}_canvas_{i}")
            top = tile_ref(spec.material + "_canvas_roof" + finish)
            for suffix, parent in (("", "stairs"), ("_inner", "inner_stairs"), ("_outer", "outer_stairs")):
                models[name + suffix + finish] = {"parent": "minecraft:block/" + parent,
                                                   "textures": {"side": side, "top": top, "bottom": top}}
        state = shared.adapt_state(jar, "oak_stairs", lambda vanilla: vanilla.replace("oak_stairs", name))
    elif spec.form == "wall":
        models = {name + finish: wall_model(spec.material, i) for i, finish in enumerate(FINISH_SUFFIXES, 1)}
        state = shared.adapt_state(jar, "carved_pumpkin", lambda _: name)
    elif spec.form == "cot":
        models = {f"{name}_{part}": field_cot(part == "head") for part in ("foot", "head")}
        state = shared.adapt_state(jar, "white_bed", lambda vanilla: vanilla.replace("white_bed", name))
    else:
        models = {name: PROPS[spec.name]()}
        state = shared.adapt_state(jar, "carved_pumpkin", lambda _: name)
    if spec.form in ("wall", "stairs"):
        for key, entry in state["variants"].items():
            state["variants"][key] = [{**entry, "model": entry["model"] + finish} for finish in FINISH_SUFFIXES]
    return state, models


def hero_faces(preview, spec):
    if spec.form == "cot":
        yield from preview.faces({"model": model_ref(spec.id + "_head")})
        yield from preview.faces({"model": model_ref(spec.id + "_foot")}, (0, 0, 16))
    else:
        yield from preview.faces({"model": model_ref(spec.id)})


def hero_angle(spec):
    # Show the lower tread on roofs and the clasp on the chest.
    return (225, 30) if spec.form == "stairs" else (135, 32)


def paste(image, sprite, position):
    image.paste(sprite, position, sprite)


def tile_strip(preview, spec):
    rng = random.Random(4497)
    sheet = Image.new("RGBA", (48, 48))
    for row in range(3):
        for col in range(3):
            if spec.form == "wall":
                key = f"{spec.material}_canvas_{rng.randint(1, 3)}"
            elif spec.form == "stairs":
                key = spec.material + "_canvas_roof" + rng.choice(FINISH_SUFFIXES)
            else:
                key = spec.sample
            sheet.paste(preview.texture(tile_ref(key)), (col * 16, row * 16))
    return sheet.resize((96, 96), NEAREST)


INK, MUTED, PAPER, PANEL = "#ede2cc", "#b4ac96", "#272822", "#33362d"


def contact_sheet(preview, states, icons):
    sheet = Image.new("RGB", (1230, 928), PAPER)
    pen = ImageDraw.Draw(sheet)
    pen.text((22, 13), "F4   /   TENTS & FIELD FURNISHINGS", font=shared.font(26), fill=INK)
    pen.text((23, 47), "3 x 3 surface samples   ·   45° block views   ·   16 px inventory art",
             font=shared.font(15), fill=MUTED)
    slot = shared.vanilla_tile(preview.jar, "gui/sprites/container/slot").resize((36, 36), NEAREST)
    for i, spec in enumerate(SPECS):
        x, y = 22 + 298 * (i % 4), 76 + 227 * (i // 4)
        pen.rectangle((x, y, x + 287, y + 214), fill=PANEL, outline="#4c5143")
        pen.text((x + 12, y + 10), spec.en, font=shared.font(18), fill=INK)
        paste(sheet, tile_strip(preview, spec), (x + 12, y + 52))
        hero = shared.render(hero_faces(preview, spec), (160, 135), *hero_angle(spec), 5.2)
        paste(sheet, hero, (x + 116, y + 37))
        paste(sheet, slot, (x + 42, y + 159))
        paste(sheet, icons[spec.id].resize((32, 32), NEAREST), (x + 44, y + 161))
    pen.text((22, 542), "ROOF ORIENTATION", font=shared.font(21), fill=INK)
    pen.text((22, 573), "Straight stairs, lower and upper half   /   vanilla spruce slab for comparison",
             font=shared.font(15), fill=MUTED)
    for index, direction in enumerate(DIRECTIONS):
        pen.text((294 + index * 227, 605), direction.capitalize(), font=shared.font(17), fill=INK)
    slab = shared.vanilla_json(preview.jar, "blockstates/spruce_slab")["variants"]
    for row, (label, roof) in enumerate((("Olive canvas", "f4_olive_canvas_roof"),
                                          ("White canvas", "f4_white_canvas_roof"),
                                          ("Vanilla spruce slab", ""))):
        y = 634 + 91 * row
        pen.rectangle((22, y, 1207, y + 84), fill=PANEL, outline="#4c5143")
        pen.text((37, y + 32), label, font=shared.font(17), fill=INK)
        for i, direction in enumerate(DIRECTIONS):
            for j, (half, slab_type) in enumerate((("bottom", "bottom"), ("top", "top"))):
                if roof:
                    entry = states[roof]["variants"][f"facing={direction},half={half},shape=straight"][0]
                else:
                    entry = {**slab["type=" + slab_type], "y": 90 * i}
                sprite = shared.render(preview.faces(entry), (91, 70), 225, 29, 3.1)
                paste(sheet, sprite, (255 + i * 227 + j * 95, y + 7))
    return sheet


def scene_references(preview):
    preview.models["f1_concrete"] = json.loads(
        (ASSETS / "models/block/f1_concrete.json").read_text(encoding="utf-8"))
    for name in ("f1_concrete_top", "f1_concrete_side", "f1_brick_side",
                 "sandbag_burlap_top", "sandbag_burlap_side"):
        with Image.open(ASSETS / "textures/block" / f"{name}.png") as tile:
            preview.tiles["beatjap:block/" + name] = tile.convert("RGBA")
    preview.models["f4_preview_bricks"] = {
        "parent": "minecraft:block/cube_all", "textures": {"all": "beatjap:block/f1_brick_side"},
    }
    # Flatten the two vanilla grass layers into a tinted preview-only cube.
    grass = preview.texture("minecraft:block/grass_block_top").convert("L")
    preview.tiles["preview:grass_top"] = ImageOps.colorize(grass, "#364425", "#95ab62").convert("RGBA")
    soil = preview.texture("minecraft:block/grass_block_side").copy()
    overlay = preview.texture("minecraft:block/grass_block_side_overlay")
    turf = ImageOps.colorize(overlay.convert("L"), "#364425", "#95ab62").convert("RGBA")
    soil.paste(turf, (0, 0), overlay.getchannel("A"))
    preview.tiles["preview:grass_side"] = soil
    preview.models["f4_preview_grass"] = {
        "parent": "minecraft:block/cube_bottom_top",
        "textures": {"top": "preview:grass_top", "side": "preview:grass_side",
                     "bottom": "minecraft:block/dirt"},
    }
    preview.models["sandbag"] = json.loads(
        (ASSETS / "models/block/sandbag.json").read_text(encoding="utf-8"))


def scene_sheet(preview, states):
    scene_references(preview)
    layout = []
    rng = random.Random(4521)

    def place(x, y, z, model, **rotation):
        layout.append(({"model": model, **rotation}, (16 * x, 16 * y, 16 * z)))

    def place_f4(x, y, z, name, properties):
        variant = states["f4_" + name]["variants"][properties]
        entry = rng.choice(variant) if isinstance(variant, list) else variant
        layout.append((entry, (16 * x, 16 * y, 16 * z)))

    for x in range(18):
        for z in range(8):
            if z in (2, 3, 4, 5) and x in (*range(2, 8), *range(10, 16)):
                floor = "minecraft:block/spruce_planks"
            elif z == 1 or (x in (8, 9) and z in (2, 3)):
                floor = "minecraft:block/coarse_dirt"
            else:
                floor = model_ref("f4_preview_grass")
            place(x, -1, z, floor)

    for color, left in (("olive", 10), ("white", 2)):
        wall, roof = color + "_canvas_wall", color + "_canvas_roof"
        for i in range(6):
            height = min(i, 5 - i)
            facing = "east" if i < 3 else "west"
            for z in range(2, 6):
                place_f4(left + i, 2 + height, z, roof, f"facing={facing},half=bottom,shape=straight")
            for y in range(2 + height):
                place_f4(left + i, y, 5, wall, "facing=north")
        for y in range(2):
            for z in range(2, 5):
                place_f4(left, y, z, wall, "facing=east")
            place_f4(left + 5, y, 4, wall, "facing=east")
            place(left + 5, y, 2, "minecraft:block/spruce_fence_post")

    place_f4(12, 0, 3, "sand_table", "facing=north")
    place(13, 0, 4, "minecraft:block/lantern")
    for x in (4, 6):
        place_f4(x, 0, 3, "field_cot", "facing=south,part=head")
        place_f4(x, 0, 2, "field_cot", "facing=south,part=foot")
    place_f4(5, 0, 2, "medical_chest", "facing=north")
    place_f4(1, 0, 1, "reloading_bench", "facing=north")
    place(0, 0, 5, "minecraft:block/crafting_table")
    place(0, 0, 3, "minecraft:block/anvil")
    place(1, 0, 4, "minecraft:block/lantern")
    place(17, 0, 1, "minecraft:block/bricks")
    place(16, 0, 2, model_ref("f1_concrete"))
    place(17, 0, 2, "minecraft:block/stone_bricks")
    place(17, 0, 3, model_ref("f4_preview_bricks"))
    place(16, 0, 4, model_ref("sandbag"))
    place(16, 0, 5, model_ref("sandbag"))

    faces = [face for entry, offset in layout for face in preview.faces(entry, offset)]
    faces.extend(shared.steve_faces(preview, (8.3 * 16, 0, .65 * 16)))
    sheet = Image.new("RGB", (1410, 755), PAPER)
    pen = ImageDraw.Draw(sheet)
    pen.text((24, 16), "F4   /   FIELD CAMP", font=shared.font(30), fill=INK)
    pen.text((25, 54), "Command tent, field aid station and outdoor workshop", font=shared.font(16), fill=MUTED)
    pen.rectangle((22, 86, 1387, 678), fill="#3a3e32", outline="#515747")
    render = shared.render(faces, (1364, 591), 151, 29, 4.55, padding=15)
    paste(sheet, render, (23, 87))
    pen.text((25, 705), "Scale and materials  /  Vanilla Steve, spruce planks, bricks, stone bricks, anvil and lantern",
             font=shared.font(16), fill=MUTED)
    pen.text((25, 728), "Beatjap references  /  Cast concrete, blue brick and burlap sandbags",
             font=shared.font(16), fill=MUTED)
    return sheet


def main(jar):
    tiles = textures()
    models, states = {}, {}
    for spec in SPECS:
        states[spec.id], block_models = make_block(jar, spec)
        models.update(block_models)
    preview = shared.Preview(jar, models.copy(), tiles)
    icons = {spec.id: shared.render(hero_faces(preview, spec), (16, 16), *hero_angle(spec), 1, padding=1)
             for spec in SPECS}
    contact = contact_sheet(preview, states, icons)
    scene = scene_sheet(preview, states)

    for name, texture in tiles.items():
        shared.png_out(ASSETS / f"textures/block/{name}.png", texture)
    for name, model in models.items():
        shared.json_out(ASSETS / f"models/block/{name}.json", model)
    for spec in SPECS:
        name = spec.id
        shared.json_out(ASSETS / f"blockstates/{name}.json", states[name])
        shared.json_out(ASSETS / f"models/item/{name}.json",
                        {"parent": "minecraft:item/generated", "textures": {"layer0": "beatjap:item/" + name}})
        shared.json_out(ASSETS / f"items/{name}.json",
                        {"model": {"type": "minecraft:model", "model": "beatjap:item/" + name}})
        shared.png_out(ASSETS / f"textures/item/{name}.png", icons[name])
    shared.json_out(MOD.parent / "_lang_fragment.json", {
        locale: {"block.beatjap." + spec.id: getattr(spec, attr) for spec in SPECS}
        for locale, attr in (("zh_cn", "zh"), ("en_us", "en"))
    })
    shared.png_out(PREVIEW / "gap_f4.png", contact)
    shared.png_out(PREVIEW / "gap_f4_scene.png", scene)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=shared.CLIENT_JAR, help="Minecraft 26.3 client jar")
    with ZipFile(parser.parse_args().client_jar) as client_jar:
        main(client_jar)
