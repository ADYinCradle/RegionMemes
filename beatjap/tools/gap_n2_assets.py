"""Generate the six N2 blocks and Minecraft 26.3 reference previews."""

import json
import random
from argparse import ArgumentParser
from dataclasses import dataclass
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageColor, ImageDraw


TOOLS = Path(__file__).resolve().parent
MOD = TOOLS.parent
ASSETS = MOD / "src/main/resources/assets/beatjap"
PREVIEW = MOD.parent / "_preview"
N1 = run_path(str(TOOLS / "scorched_terrain_assets.py"))
FORT = run_path(str(TOOLS / "fortification_assets.py"))
NEAREST = Image.Resampling.NEAREST
TURNS = (0, 90, 180, 270)
SIDES = ("north", "east", "south", "west")
LIGHT = {"up": 1.0, "south": 0.88, "east": 0.76}


@dataclass(frozen=True)
class BlockSpec:
    key: str
    zh: str
    en: str
    kind: str
    seed: int

    @property
    def id(self):
        return "n2_" + self.key


SPECS = (
    BlockSpec("bone_soil_sparse", "白骨土（表层散骨）", "Sparse Bone Soil", "ground", 2431),
    BlockSpec("bone_soil_dense", "白骨土（密实骨层）", "Dense Bone Soil", "ground", 5107),
    BlockSpec("bone_soil_charred", "白骨土（焦骨）", "Charred Bone Soil", "ground", 6091),
    BlockSpec("relic_layer", "遗物散落薄层", "Scattered Relics", "relics", 8537),
    BlockSpec("broken_stake", "残木桩", "Broken Stake", "stake", 9631),
    BlockSpec("memorial_stele", "纪念石碑", "Memorial Stele", "stele", 10459),
)

# Within each material, the brightest color is reserved for a short exposed edge.
BONE = ("#655a4d", "#766a58", "#8b7f68", "#9e9178")
DENSE_BONE = ("#63584a", "#746854", "#847861", "#968870")
COAL = ("#3d3731", "#534a41", "#64594c", "#796c5c")
FRAGMENTS = (
    ("3...2", "23332", ".111."),
    ("..32", ".32.", "22..", "1..."),
    ("333.", "2.23", "1..2"),
    ("..3", ".32", "22.", "1.."),
    ("32.", ".22", "..1"),
    ("33", "21"),
    ("2", "1"),
)
# x, z, shape, quarter turns. The dense layer groups adjoining pieces into seams.
SPARSE = (
    ((2, 3, 0, 1), (10, 2, 5, 2), (8, 10, 1, 0), (3, 13, 6, 3), (13, 8, 6, 1)),
    ((9, 2, 1, 1), (3, 7, 3, 0), (9, 11, 0, 0), (1, 2, 5, 0), (5, 13, 6, 1)),
    ((4, 1, 2, 2), (11, 5, 0, 1), (3, 10, 4, 1), (7, 10, 5, 3), (1, 7, 6, 2)),
)
DENSE = (
    ((1, 3, 0, 1), (4, 2, 2, 2), (8, 4, 0, 0), (5, 6, 1, 1), (9, 7, 2, 1),
     (1, 10, 1, 3), (5, 11, 3, 2), (10, 11, 4, 3), (12, 1, 4, 1), (14, 10, 5, 0)),
    ((2, 2, 2, 2), (4, 5, 0, 2), (1, 6, 4, 0), (8, 3, 1, 3), (11, 3, 2, 1),
     (9, 7, 0, 1), (3, 10, 0, 0), (6, 12, 3, 2), (12, 11, 5, 2), (8, 0, 6, 0)),
    ((2, 2, 0, 0), (5, 4, 1, 0), (0, 5, 2, 1), (8, 3, 3, 3), (11, 6, 4, 1),
     (1, 10, 0, 0), (5, 11, 2, 0), (8, 9, 1, 1), (10, 12, 3, 3), (14, 4, 6, 0)),
)
CHARRED = (
    ((2, 3, 2, 0), (7, 6, 1, 2), (10, 3, 4, 1), (3, 10, 4, 1), (10, 12, 5, 3)),
    ((10, 1, 0, 1), (3, 5, 3, 2), (8, 9, 2, 1), (3, 13, 5, 3), (13, 9, 6, 2)),
    ((4, 2, 1, 1), (9, 7, 2, 1), (3, 10, 3, 2), (8, 11, 4, 1), (14, 4, 6, 0)),
)

CLOTH = (
    ("..122...", ".123321.", "01231210", "012221..", ".12111..", ".10.0..."),
    ("#3e413c", "#535b54", "#686e63", "#7e8273"),
)
SANDAL = (
    (".122.", "12321", "23132", "21122", ".2332", ".1211", "..00."),
    ("#60503a", "#7b684a", "#95825b", "#af9a6d"),
)
BOWL = (
    (".1221.", "234431", "245541", "134430", ".1001."),
    ("#526463", "#687a77", "#9ba497", "#acb2a1", "#7f8782", "#5c6866"),
)
# x, z, quarter turns for the cloth and sandal, then x and z for the bowl.
RELIC_LAYOUTS = (
    ((1, 1, 0), (10, 2, 0), (5, 10)),
    ((9, 1, 3), (1, 8, 1), (1, 2)),
    ((1, 8, 0), (8, 10, 3), (8, 2)),
)

# Add a single approved traditional character here as a hand-drawn 8 × 7 mask.
INSCRIPTION = ()

STONE = ("#65665f", "#74756d", "#808178", "#8e8e84", "#9b9a8e")
STONE_MARKS = (("11.", ".11"), ("33.", ".32"), ("2..", "223"), ("12", "2."),
               ("33",), ("1",), ("3",))


def mark(rows, colors, turn=0):
    palette = [(*ImageColor.getrgb(color), 255) for color in colors]
    tile = Image.new("RGBA", (len(rows[0]), len(rows)))
    for y, row in enumerate(rows):
        for x, value in enumerate(row):
            if value != ".":
                tile.putpixel((x, y), palette[int(value)])
    return tile.rotate(-turn * 90, expand=True)


def block_texture(name):
    with Image.open(ASSETS / f"textures/block/{name}.png") as image:
        return image.convert("RGBA")


def ground_art(spec, index, n1_materials):
    dry = n1_materials["dry"][index]
    rng = random.Random(spec.seed + index)
    dense = spec.key == "bone_soil_dense"
    charred = spec.key == "bone_soil_charred"
    if charred:
        tile = n1_materials["mud"][index].copy()
        layout, colors = CHARRED[index], COAL
    else:
        tile = dry.copy()
        layout, colors = (DENSE[index], DENSE_BONE) if dense else (SPARSE[index], BONE)
    buried = colors[:3] + (colors[2],)
    for number, (x, y, shape, turn) in enumerate(layout):
        part = mark(FRAGMENTS[shape], buried if dense and number % 3 == 1 else colors, turn)
        tile.paste(part, (x, y), part)
    if dense:
        # Let several low-contrast chips reach the boundary without forming a rim.
        draw = ImageDraw.Draw(tile)
        for x, y in ((0, rng.randrange(2, 15)), (15, rng.randrange(2, 15)),
                     (rng.randrange(2, 15), 0), (rng.randrange(2, 15), 15)):
            draw.point((x, y), fill=colors[1])

    # The exposed vertical face has smaller fragments partly covered by soil.
    side = (n1_materials["mud"][index] if charred else dry).copy()
    side_layout = layout[::2] if dense or charred else layout[1::3]
    for x, y, shape, turn in side_layout:
        part = mark(FRAGMENTS[min(shape + 2, 6)], buried, turn)
        side.paste(part, (x, (y + rng.randint(0, 3)) % 14), part)
    return tile, side


def face(texture, uv, cull=None):
    result = {"texture": "#" + texture, "uv": list(uv)}
    if cull:
        result["cullface"] = cull
    return result


def element(start, end, texture, uv, *, cull_bottom=False):
    faces = {direction: face(texture, rectangle) for direction, rectangle in uv.items()}
    if cull_bottom:
        faces["down"]["cullface"] = "down"
    return {"from": list(start), "to": list(end), "faces": faces}


def atlas_box(start, end, side, top, *, front=None, edge=None, cull_bottom=False):
    uv = dict.fromkeys(SIDES, side)
    if front is not None:
        uv["south"] = front
    if edge is not None:
        uv["east"] = edge
        uv["west"] = edge
    uv.update(up=top, down=top)
    return element(start, end, "atlas", uv, cull_bottom=cull_bottom)


def custom_model(ref, parts, *, flat=False):
    model = {
        "parent": "minecraft:block/block",
        "textures": {"particle": "#atlas", "atlas": ref},
        "elements": parts,
    }
    if flat:
        model["ambientocclusion"] = False
    return model


def relic_art(index):
    # Flat, double-sided pixel shapes follow vanilla's flowerbed model.
    atlas = Image.new("RGBA", (16, 16))
    parts = []
    for art, location, height in zip((CLOTH, SANDAL, BOWL), RELIC_LAYOUTS[index], (0.25, 0.5, 1.25)):
        x, z, *turn = location
        tile = mark(*art, *turn)
        w, d = tile.size
        atlas.paste(tile, (x, z), tile)
        parts.append(element((x, height, z), (x + w, height, z + d), "atlas", {
            "up": (x, z, x + w, z + d),
            "down": (x, z + d, x + w, z),
        }))
        if art is BOWL:
            ceramic = (x + 1, z + 4, x + 5, z + 5)
            parts.append(atlas_box((x + 1, 0, z + 1), (x + 5, 1.125, z + 4), ceramic,
                                   ceramic, cull_bottom=True))
    return atlas, parts


def stake_art(spec, index, n1_materials):
    rng = random.Random(spec.seed + index)
    atlas = Image.new("RGBA", (16, 16), "#4b3f33")
    wood = n1_materials["bark"][index]
    atlas.paste(wood.crop((3, 3, 9, 14)), (0, 0))
    atlas.paste(wood.crop((9, 1, 15, 12)), (6, 0))
    atlas.paste(n1_materials["end"][index].crop((3, 3, 9, 8)), (0, 11))
    draw = ImageDraw.Draw(atlas)
    for column in (1, 8):
        height = rng.randint(3, 5)
        draw.line((column, 0, column, height), fill="#6d5842")
        draw.line((column + 1, 1, column + 1, height - 1), fill="#897154")
        draw.point((column, height + 2), fill="#594635")
    draw.line((0, 13, 2, 13, 3, 14, 5, 14), fill="#4e4134")

    width, height, offset, splinter = ((5, 8, 5, 3), (6, 6, 5, 2), (5, 10, 6, 2))[index]
    grain = (0, 0, width, height)
    cross = (0, 11, width, 16)
    lower = atlas_box((offset, 0, 5), (offset + width, height, 10), grain, cross,
                      edge=(6, 1, 11, height + 1), cull_bottom=True)
    upper = atlas_box((offset + 1, height, 5), (offset + width, height + splinter, 7),
                      (1, 0, width, splinter), (1, 12, width, 14), edge=(8, 0, 10, splinter))
    return atlas, [lower, upper]


def stele_art(spec, index):
    rng = random.Random(spec.seed + index)
    atlas = Image.new("RGBA", (16, 16), STONE[2])
    d = ImageDraw.Draw(atlas)
    for _ in range(23):
        x, y = rng.randrange(16), rng.randrange(16)
        part = mark(rng.choice(STONE_MARKS), STONE)
        atlas.paste(part, (x, y), part)
    # Dressed front, separate from the rubble-like grain on the side of the slab.
    d.rectangle((0, 0, 9, 10), fill=STONE[3])
    d.line((0, 1, 0, 10, 9, 10, 9, 0), fill=STONE[1])
    d.line((0, 0, 8, 0), fill=STONE[4])
    d.line((1, 1, 8, 1), fill=STONE[2])
    d.line((1, 9, 8, 9), fill=STONE[4])
    for point in ((1, 2), (8, 8), ((2, 7), (7, 2), (1, 7))[index]):
        d.point(point, fill=STONE[2])
    for y, row in enumerate(INSCRIPTION, start=2):
        for x, pixel in enumerate(row, start=1):
            if pixel == "#":
                d.point((x, y), fill=STONE[0])

    base = atlas_box((2, 0, 4), (14, 2, 12), (1, 14, 13, 16), (10, 3, 16, 11),
                     edge=(1, 14, 9, 16), cull_bottom=True)
    shaft = atlas_box((3, 2, 6), (13, 13, 10), (4, 0, 14, 11), (0, 11, 10, 15),
                      front=(0, 0, 10, 11), edge=(10, 0, 14, 11))
    cap = atlas_box((4, 13, 6), (12, 14, 10), (1, 12, 9, 13), (0, 11, 8, 15),
                    edge=(10, 12, 14, 13))
    return atlas, [base, shaft, cap]


def texture_path(name):
    return f"beatjap:block/{name}"


def render_model_for_cube(model, cube):
    refs = model["textures"]
    return {"textures": {**dict.fromkeys(SIDES, refs["side"]),
                         "up": refs["top"], "down": refs["bottom"]},
            "elements": cube["elements"]}


def make_variants(spec, textures, n1_materials, cube):
    models = []
    for index in range(3):
        name = spec.id if index == 0 else f"{spec.id}_{index + 1}"
        if spec.kind == "ground":
            top, side = ground_art(spec, index, n1_materials)
            top_ref, side_ref = texture_path(name + "_top"), texture_path(name + "_side")
            textures[top_ref], textures[side_ref] = top, side
            dry_name = "n1_scorched_dry_soil" + (f"_{index + 1}" if index else "")
            model = {"parent": "minecraft:block/cube_bottom_top",
                     "textures": {"top": top_ref, "side": side_ref, "bottom": texture_path(dry_name)}}
            render_model = render_model_for_cube(model, cube)
        else:
            if spec.kind == "relics":
                tile, parts = relic_art(index)
            elif spec.kind == "stake":
                tile, parts = stake_art(spec, index, n1_materials)
            else:
                tile, parts = stele_art(spec, index)
            atlas_ref = texture_path(name)
            textures[atlas_ref] = tile
            model = custom_model(atlas_ref, parts, flat=spec.kind == "relics")
            render_model = model

        N1["put_json"](ASSETS / f"models/block/{name}.json", model)
        models.append((name, render_model))
    return models


def write_blockstate(spec, models, facing_template):
    if spec.kind == "stele":
        # The model's decorated face is south, opposite the pumpkin's north face.
        variants = {}
        for state, rotation in facing_template["variants"].items():
            yaw = (rotation.get("y", 0) + 180) % 360
            variants[state] = [N1["variant"](name, **({"y": yaw} if yaw else {})) for name, _ in models]
    else:
        variants = {"": [entry for name, _ in models for entry in N1["yaw_variants"](name)]}
    N1["put_json"](ASSETS / f"blockstates/{spec.id}.json", {"variants": variants})


def quarter_turn(x, z, yaw):
    return ((x, z), (16 - z, x), (16 - x, 16 - z), (z, 16 - x))[yaw // 90]


class Preview:
    """Project the generated cuboids and flat faces at 45 degrees with depth testing."""

    def __init__(self, size, origin, scale, textures):
        self.image = Image.new("RGBA", size)
        self.depths = [[float("-inf")] * size[0] for _ in range(size[1])]
        self.origin = origin
        self.scale = scale
        self.textures = textures

    def paint(self, direction, points, texture, uv, at, yaw=0):
        if direction in SIDES:
            direction = SIDES[(SIDES.index(direction) + yaw // 90) % 4]
        if direction not in LIGHT:
            return
        projected = []
        for x, y, z in points:
            x, z = quarter_turn(x, z, yaw)
            x, y, z = (x + at[0], y + at[1], z + at[2])
            u, v = N1["project"]((x, y, z), self.origin, self.scale)
            projected.append((u, v, x + y + z))
        FORT["paint_face"](self.image, self.depths, projected, texture, uv, LIGHT[direction])

    def add(self, model, at=(0, 0, 0), yaw=0):
        for part in model["elements"]:
            vertices = FORT["face_vertices"](part)
            for direction, surface in part["faces"].items():
                ref = model["textures"][surface["texture"][1:]]
                self.paint(direction, vertices[direction], self.textures[ref],
                           surface.get("uv", FORT["FULL_UV"]), at, yaw)

    def player(self, skin, at):
        for bounds, faces in N1["player_parts"](skin, *at):
            vertices = FORT["face_vertices"]({"from": bounds[:3], "to": bounds[3:]})
            for direction, image in zip(LIGHT, faces):
                self.paint(direction, vertices[direction], image.resize((16, 16), NEAREST),
                           FORT["FULL_UV"], (0, 0, 0))


def sprite(model, textures):
    preview = Preview((108, 108), (54, 56), 3, textures)
    preview.add(model)
    return preview.image.crop(preview.image.getbbox())


def inventory_sprite(spec, model, textures):
    if spec.kind == "relics":
        return textures[model["textures"]["atlas"]].copy()
    image = sprite(model, textures)
    image.thumbnail((14, 14), NEAREST)
    icon = Image.new("RGBA", (16, 16))
    icon.alpha_composite(image, ((16 - image.width) // 2, (16 - image.height) // 2))
    return icon


def tile_view(spec, model, textures, soil, turn):
    if spec.kind == "ground":
        return textures[model["textures"]["up"]].rotate(-turn)
    atlas = textures[model["textures"]["atlas"]]
    if spec.kind == "relics":
        return Image.alpha_composite(soil, atlas.rotate(-turn))
    front = Image.new("RGBA", (16, 16), "#4c473f")
    for part in model["elements"]:
        rect = part["faces"]["south"]["uv"]
        x, y, _ = part["from"]
        xx, yy, _ = part["to"]
        front.paste(atlas.crop(rect).resize((xx - x, yy - y), NEAREST), (x, 16 - yy))
    return front


def contact_sheet(models, textures, icons, soils):
    label = N1["label"]
    canvas = Image.new("RGB", (1200, 678), "#242521")
    draw = ImageDraw.Draw(canvas)
    label(draw, (28, 21), "N2 / Mass Grave Site", 32)
    label(draw, (1172, 35), "BEATJAP   /   MINECRAFT 26.3", 14, "#bcb4a5", "ra")
    choices = (0, 2, 1, 0, 1, 2, 1, 2, 0)
    turns = (0, 90, 270, 180, 90, 0, 270, 180, 0)
    for i, spec in enumerate(SPECS):
        x, y = 28 + (i % 3) * 388, 77 + (i // 3) * 291
        draw.rectangle((x, y, x + 367, y + 272), fill="#32322d", outline="#514e44")
        label(draw, (x + 17, y + 13), spec.en, 23)
        label(draw, (x + 17, y + 45), spec.id, 13, "#bcb4a5")
        variants = models[spec.id]
        draw.rectangle((x + 16, y + 72, x + 161, y + 217), outline="#60594e")
        for cell, (choice, turn) in enumerate(zip(choices, turns)):
            tile = tile_view(spec, variants[choice][1], textures, soils[choice], turn)
            canvas.paste(tile.resize((48, 48), NEAREST), (x + 17 + cell % 3 * 48, y + 73 + cell // 3 * 48))

        shot = sprite(variants[0][1], textures)
        canvas.paste(shot, (x + 268 - shot.width // 2, y + 123 - shot.height // 2), shot)
        dark_slot = (x + 242, y + 175)
        draw.rectangle((*dark_slot, dark_slot[0] + 51, dark_slot[1] + 51), fill="#aaa091", outline="#b9ae9e")
        icon = icons[spec.id].resize((48, 48), NEAREST)
        canvas.paste(icon, (dark_slot[0] + 2, dark_slot[1] + 2), icon)
        view = {"ground": "top", "relics": "on scorched soil", "stake": "front", "stele": "front"}[spec.kind]
        label(draw, (x + 17, y + 238), "3 x 3 / " + view, 15, "#d2c7b6")
        label(draw, (x + 268, y + 238), "16 x 16 icon", 15, "#d2c7b6", "ma")
    canvas.save(PREVIEW / "gap_n2.png")


def scene(archive, models, textures, cube):
    refs = ("netherrack", "stone_bricks", "cracked_stone_bricks", "spruce_planks",
            "smooth_stone", "coarse_dirt", "andesite")
    vanilla = {}
    for name in refs:
        ref = f"minecraft:block/{name}"
        textures[ref] = N1["vanilla_texture"](archive, f"block/{name}")
        vanilla[name] = {"textures": dict.fromkeys((*SIDES, "up", "down"), ref), "elements": cube["elements"]}
    wire_ref = texture_path("barbed_wire")
    textures[wire_ref] = block_texture("barbed_wire")
    wire = {"textures": {"wire": wire_ref}, "elements": [
        element((0, 0, 8), (16, 9, 8), "wire", {"south": (0, 0, 16, 9), "north": (0, 0, 16, 9)}),
    ]}
    dry = []
    for index in range(3):
        key = "n1_scorched_dry_soil" + (f"_{index + 1}" if index else "")
        ref = texture_path(key)
        dry.append({"textures": dict.fromkeys((*SIDES, "up", "down"), ref), "elements": cube["elements"]})

    label = N1["label"]
    canvas = Image.new("RGB", (1320, 858), "#242521")
    draw = ImageDraw.Draw(canvas)
    label(draw, (28, 20), "B26 / Mass Grave Site", 34)
    label(draw, (1292, 37), "CUTAWAY   /   BLOCK SCALE", 15, "#bcb4a5", "ra")
    draw.rectangle((28, 80, 1291, 748), fill="#676158", outline="#8c8374")
    world = Preview(canvas.size, (618, 269), 2.24, textures)
    # The nearer edges are cut away for the view into the pit.
    levels = (
        "555444444333",
        "544333332222",
        "443222211111",
        "432111001111",
        "321000000111",
        "321000000111",
        "211000000011",
        "211000000011",
        "110000000001",
        "110000000001",
    )
    bone_soil = (
        "............",
        "............",
        "............",
        ".......s....",
        "....scscc...",
        "...sddcss...",
        "...sddss....",
        "....sdss....",
        "...sssc.....",
        "............",
    )
    by_symbol = dict(zip("sdc", SPECS[:3]))

    def place(model, x, y, z, turn=0):
        world.add(model, (x * 16, y * 16, z * 16), turn)

    def decoration(spec, x, y, z, index=0, yaw=0):
        place(models[spec.id][index][1], x, y, z, yaw)

    for z, row in enumerate(levels):
        for x, step in enumerate(row):
            height = int(step)
            variant = (x * 7 + z * 11) % 3
            turn = TURNS[(x * 3 + z) % 4]
            for layer in range(-2, height - 1):
                material = vanilla["netherrack"] if layer == -2 else dry[(variant + layer) % 3]
                place(material, x, layer, z, turn)
            floor = bone_soil[z][x]
            if floor != ".":
                decoration(by_symbol[floor], x, height - 1, z, variant, turn)
            else:
                top = vanilla["coarse_dirt"] if (x, z) in ((2, 8), (3, 9), (10, 7), (9, 5)) else dry[variant]
                place(top, x, height - 1, z, turn)

    relic, stake, stele = SPECS[3:]
    for x, z, index, yaw in ((4, 5, 0, 90), (7, 4, 2, 180), (6, 7, 1, 0), (4, 8, 2, 270)):
        decoration(relic, x, 0, z, index, yaw)
    for x, y, z, index, yaw in ((2, 3, 2, 1, 0), (4, 2, 2, 0, 90), (6, 2, 2, 2, 0),
                                 (2, 1, 5, 2, 180), (9, 1, 5, 1, 90), (0, 2, 7, 0, 0)):
        decoration(stake, x, y, z, index, yaw)
    place(wire, 5, 2, 2)
    place(wire, 6, 2, 2)
    place(vanilla["spruce_planks"], 1, 1, 7)
    place(vanilla["spruce_planks"], 1, 1, 6)
    place(vanilla["stone_bricks"], 10, 1, 5)
    place(vanilla["cracked_stone_bricks"], 11, 1, 5)
    place(vanilla["andesite"], 11, 1, 6)
    place(vanilla["smooth_stone"], 10, 1, 6)
    decoration(stele, 10, 2, 6)
    world.player(N1["vanilla_texture"](archive, "entity/player/wide/steve"), (11 * 16 + 8, 16, 8 * 16 + 10))
    canvas.paste(world.image, (0, 0), world.image)

    materials = (("stone_bricks", "Stone bricks"), ("spruce_planks", "Spruce planks"),
                 ("smooth_stone", "Smooth stone"), ("coarse_dirt", "Coarse dirt"),
                 ("netherrack", "Netherrack"))
    label(draw, (30, 771), "Vanilla references", 16, "#d2c7b6")
    for index, (name, text) in enumerate(materials):
        x = 31 + index * 228
        tile = textures[f"minecraft:block/{name}"].resize((28, 28), NEAREST)
        canvas.paste(tile, (x, 803))
        label(draw, (x + 37, 809), text, 16)
    label(draw, (1291, 810), "Steve at block scale", 16, "#bcb4a5", "ra")
    canvas.save(PREVIEW / "gap_n2_scene.png")


def main(client_jar):
    PREVIEW.mkdir(parents=True, exist_ok=True)
    suffixes = ("", "_2", "_3")
    names = {"dry": "n1_scorched_dry_soil{}", "mud": "n1_scorched_muddy_soil{}_top",
             "bark": "n1_charred_trunk{}_side", "end": "n1_charred_trunk{}_end"}
    n1_materials = {key: [block_texture(pattern.format(suffix)) for suffix in suffixes]
                    for key, pattern in names.items()}
    existing = {texture_path(names["dry"].format(suffix)): image
                for suffix, image in zip(suffixes, n1_materials["dry"])}
    textures = dict(existing)
    with ZipFile(client_jar) as archive:
        cube = N1["vanilla_json"](archive, "models/block/cube")
        facing = N1["vanilla_json"](archive, "blockstates/carved_pumpkin")
        models, icons = {}, {}
        for spec in SPECS:
            variants = make_variants(spec, textures, n1_materials, cube)
            models[spec.id] = variants
            write_blockstate(spec, variants, facing)
            icon = inventory_sprite(spec, variants[0][1], textures)
            N1["write_item"](spec.id, icon)
            icons[spec.id] = icon
        for ref in textures.keys() - existing.keys():
            path = ASSETS / "textures" / (ref.split(":")[1] + ".png")
            path.parent.mkdir(parents=True, exist_ok=True)
            textures[ref].save(path)
        contact_sheet(models, textures, icons, n1_materials["dry"])
        scene(archive, models, textures, cube)

    # Other units' fragments can coexist when the PM assembles assets in one tree.
    fragment = MOD.parent / "_lang_fragment.json"
    terms = json.loads(fragment.read_text(encoding="utf-8")) if fragment.exists() else {}
    for language, attribute in (("zh_cn", "zh"), ("en_us", "en")):
        terms.setdefault(language, {}).update({f"block.beatjap.{spec.id}": getattr(spec, attribute) for spec in SPECS})
    N1["put_json"](fragment, terms)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=N1["CLIENT_JAR"])
    main(parser.parse_args().client_jar)
