"""Generate Beatjap's R1 farm walls using the local Minecraft 26.3 client JAR."""

import json
import math
import random
import runpy
from argparse import ArgumentParser
from dataclasses import dataclass
from functools import cache
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageDraw, ImageFont


TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
ASSETS = TOOLS.parent / "src/main/resources/assets/beatjap"
CLIENT = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
PREVIEW = ROOT / "_preview"
VANILLA = "minecraft:block/"
CUSTOM = "beatjap:block/"
NEAREST = Image.Resampling.NEAREST

# Load the existing Pillow renderer by path so this also works under python -I.
FORTIFICATION = runpy.run_path(str(TOOLS / "fortification_assets.py"))
face_vertices = FORTIFICATION["face_vertices"]
paint_face = FORTIFICATION["paint_face"]
put_json = FORTIFICATION["put_json"]


@dataclass(frozen=True)
class BlockSpec:
    name: str
    chinese: str
    english: str
    material: str
    shape: str = "cube"

    @property
    def id(self):
        return "farm_" + self.name

    @property
    def tile(self):
        return "farm_" + self.material


BLOCKS = (
    BlockSpec("rammed_earth", "夯土墙（干）", "Dry Rammed Earth", "rammed_earth"),
    BlockSpec("damp_rammed_earth", "夯土墙（潮）", "Damp Rammed Earth", "damp_rammed_earth"),
    BlockSpec("adobe_bricks", "土坯砖墙", "Adobe Bricks", "adobe_bricks"),
    BlockSpec("blue_bricks", "民居小青砖", "Small Blue Bricks", "blue_bricks"),
    BlockSpec("chipped_blue_bricks", "破损民居小青砖", "Chipped Small Blue Bricks", "chipped_blue_bricks"),
    BlockSpec("limewash", "白灰墙", "Limewash", "limewash"),
    BlockSpec("worn_limewash", "泥污剥落白灰墙", "Mud-stained Limewash", "worn_limewash"),
    BlockSpec("rammed_earth_stairs", "夯土楼梯", "Rammed Earth Stairs", "rammed_earth", "stairs"),
    BlockSpec("rammed_earth_slab", "夯土台阶", "Rammed Earth Slab", "rammed_earth", "slab"),
    BlockSpec("rammed_earth_wall", "夯土矮墙", "Rammed Earth Wall", "rammed_earth", "wall"),
    BlockSpec("blue_brick_stairs", "民居小青砖楼梯", "Small Blue Brick Stairs", "blue_bricks", "stairs"),
    BlockSpec("blue_brick_slab", "民居小青砖台阶", "Small Blue Brick Slab", "blue_bricks", "slab"),
    BlockSpec("blue_brick_wall", "民居小青砖矮墙", "Small Blue Brick Wall", "blue_bricks", "wall"),
    BlockSpec("limewash_stairs", "白灰楼梯", "Limewash Stairs", "limewash", "stairs"),
    BlockSpec("limewash_slab", "白灰台阶", "Limewash Slab", "limewash", "slab"),
    BlockSpec("limewash_wall", "白灰矮墙", "Limewash Wall", "limewash", "wall"),
)

TEMPLATE_IDS = {
    "cube": ("bricks",),
    "stairs": ("brick_stairs", "brick_stairs_inner", "brick_stairs_outer"),
    "slab": ("brick_slab", "brick_slab_top", "bricks"),
    "wall": ("brick_wall", "brick_wall_post", "brick_wall_side", "brick_wall_side_tall", "brick_wall_inventory"),
}


def strokes(image, x, y, rows, colors):
    """Stamp a small pixel cluster on the repeating tile, including across edges."""
    for dy, row in enumerate(rows):
        for dx, pixel in enumerate(row):
            if pixel != ".":
                image.putpixel(((x + dx) % 16, (y + dy) % 16), colors[int(pixel)])


def earth_tile(palette):
    colors = [tuple(bytes.fromhex(color)) for color in palette.split()]
    image = Image.new("RGBA", (16, 16), colors[0])
    rng = random.Random(810)
    lifts = (
        (0, 6, "111111..11111...", "...22222.....122"),
        (4, 1, "11111111...111..", "..222.222......2"),
        (8, 11, "11111..111111...", "1...222....222.."),
        (12, 4, "11111....111111.", "..222.......222."),
    )
    for y, offset, seam, lip in lifts:
        # Each lift has a broken compression line and a backing highlight.
        strokes(image, offset, y, (seam, lip), colors)
        for x in (offset + 1, offset + 8):
            width = rng.choice((2, 3, 4))
            strokes(image, x, y + rng.choice((2, 3)), ("2" * width,), colors)
    for x, y, rows in ((2, 2, ("..3", "33.")), (11, 5, ("3..", ".33")), (15, 11, ("33",))):
        strokes(image, x, y, rows, colors)
    return image


def brick_tile(palette, height, chipped=False):
    colors = [tuple(bytes.fromhex(color)) for color in palette.split()]
    mortar, seam, body, shade, light, soft, clay = colors
    image = Image.new("RGBA", (16, 16), mortar)
    rng = random.Random(4129 if height == 4 else 998)
    for i, y in enumerate(range(0, 16, height)):
        width = 8 if height == 4 else 16
        offset = (1, 5, 1, 5)[i] if height == 4 else (2, 10)[i]
        for n, x in enumerate(range(offset, offset + 16, width)):
            strokes(image, x, y + 1, tuple("1" + "0" * (width - 1) for _ in range(height - 1)), (body, seam))
            lead = rng.choice((1, 2, 3))
            strokes(image, x + lead, y + 1, ("0" * rng.randint(3, width - lead),), (light,))
            strokes(image, x + 1, y + height - 1, ("0" * rng.randint(width // 2, width - 1),), (shade,))
            strokes(image, x + rng.randint(2, width - 4), y + 2, ("00",), (soft,))
            if height == 8:
                strokes(image, x + 3, y + 3, ("...00", ".000.", "00..."), (soft,))
                strokes(image, x + 11, y + 4, (".000", "11.."), (light, shade))
            if (i + n) % 2 == 0:
                strokes(image, x + 4, y, ("0..0",), (seam,))
    if chipped:
        wear = (mortar, clay, shade)
        strokes(image, 7, 2, ("..21", ".111", "..2."), wear)
        strokes(image, 12, 9, ("100.", "2110", "..2."), wear)
        strokes(image, 5, 13, ("02.", ".2."), wear)
    return image


def lime_tiles():
    colors = [tuple(bytes.fromhex(color)) for color in "e5decb ddd5c2 ede6d4 cfc1a7 b7a082 9d8266".split()]
    clean = Image.new("RGBA", (16, 16), colors[0])
    for x, y, rows in (
        (13, 1, (".111.", "11111", "..11.", "...22")),
        (5, 2, (".22", "222", "22.")),
        (4, 6, ("..111.", ".11111", "1111..", "..22..")),
        (12, 7, (".222", "2222", "..2.")),
        (14, 12, (".11.", "1111", "..11", ".22.")),
        (5, 13, (".11111", "1111..", "..2..2")),
    ):
        strokes(clean, x, y, rows, colors)
    worn = clean.copy()
    for x, y, rows in (
        (14, 9, ("...3..", "......", "..3...", ".333..", ".3433.", "344543", ".4554.")),
        (6, 11, ("..3...", "...3..", "..3443", ".34443", "34454.")),
        (4, 10, (".1", "3.")),
        (13, 15, ("3",)),
    ):
        strokes(worn, x, y, rows, colors)
    return clean, worn


def textures():
    limewash, worn = lime_tiles()
    blue = "9ca09e 888f91 707d83 606d74 829094 77868b 858278"
    return {
        "farm_rammed_earth": earth_tile("ac8057 96704e b68a5f c3a172"),
        "farm_damp_rammed_earth": earth_tile("806346 6d553e 8a6b4d 9b855f"),
        "farm_adobe_bricks": brick_tile("8e765c 7e654e a88b6a 987859 b89a76 b09370 a79b7d", 8),
        "farm_blue_bricks": brick_tile(blue, 4),
        "farm_chipped_blue_bricks": brick_tile(blue, 4, chipped=True),
        "farm_limewash": limewash,
        "farm_worn_limewash": worn,
    }


class ClientAssets:
    def __init__(self, jar):
        self.jar = jar

    @cache
    def read_json(self, resource):
        return json.loads(self.jar.read(f"assets/minecraft/{resource}.json"))

    @cache
    def texture(self, resource):
        data = self.jar.read(f"assets/minecraft/textures/{resource}.png")
        with Image.open(BytesIO(data)) as png:
            return png.convert("RGBA")


def generate_models(client):
    models, states, inventory = {}, {}, {}
    for spec in BLOCKS:
        template, *parts = TEMPLATE_IDS[spec.shape]
        base = "farm_" + spec.material
        if spec.shape == "cube":
            replacements = {"bricks": spec.id}
        else:
            replacements = {name: spec.id + name[len(template):] for name in parts if name != "bricks"}
            if spec.shape != "wall":
                replacements[template] = spec.id
            if spec.shape == "slab":
                replacements["bricks"] = base

        for source, target in replacements.items():
            model = client.read_json(f"models/block/{source}")
            models[target] = {**model, "textures": dict.fromkeys(model["textures"], CUSTOM + spec.tile)}

        original = client.read_json(f"blockstates/{template}")

        def replacement(variant):
            return {**variant, "model": CUSTOM + replacements[variant["model"].removeprefix(VANILLA)]}

        if "variants" in original:
            states[spec.id] = {"variants": {key: replacement(value) for key, value in original["variants"].items()}}
        else:
            states[spec.id] = {"multipart": [{**part, "apply": replacement(part["apply"])} for part in original["multipart"]]}

        source_item = client.read_json(f"items/{template}")["model"]["model"].removeprefix(VANILLA)
        inventory[spec.id] = CUSTOM + replacements[source_item]
    return models, states, inventory


NORMALS = {
    "north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0),
    "east": (1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0),
}
DIRECTIONS = {axis: name for name, axis in NORMALS.items()}
LIGHT = {"up": 1.0, "south": 0.87, "east": 0.76, "north": 0.87, "west": 0.76, "down": 0.63}


def rotate(xyz, pitch, yaw):
    x, y, z = xyz
    for _ in range(pitch // 90):
        y, z = z, -y
    for _ in range(yaw // 90):
        x, z = -z, x
    return x, y, z


def block_rotation(point, pitch, yaw):
    return tuple(value + 8 for value in rotate(tuple(value - 8 for value in point), pitch, yaw))


def default_uv(direction, vertices):
    def uv(p):
        x, y, z = p
        return {
            "north": (16 - x, 16 - y), "south": (x, 16 - y),
            "west": (z, 16 - y), "east": (16 - z, 16 - y),
            "up": (x, z), "down": (x, 16 - z),
        }[direction]

    u0, v0 = uv(vertices[0])
    return (u0, v0, uv(vertices[1])[0], uv(vertices[2])[1])


class PreviewModels:
    def __init__(self, client, models, tiles):
        self.client = client
        self.models = {CUSTOM + name: model for name, model in models.items()}
        self.tiles = {CUSTOM + name: tile for name, tile in tiles.items()}

    @cache
    def resolve(self, resource):
        model = self.models.get(resource)
        if model is None:
            model = self.client.read_json("models/" + resource.removeprefix("minecraft:"))
        parent = model.get("parent")
        if not parent:
            return model
        inherited = self.resolve(parent if ":" in parent else "minecraft:" + parent)
        return {**inherited, **model, "textures": {**inherited.get("textures", {}), **model.get("textures", {})}}

    @cache
    def texture(self, resource):
        if resource in self.tiles:
            return self.tiles[resource]
        return self.client.texture(resource.removeprefix("minecraft:"))

    @cache
    def mesh(self, model, pitch=0, yaw=0, uvlock=False):
        model = self.resolve(model)
        result = []
        for part in model["elements"]:
            vertices = face_vertices(part)
            a, b = (block_rotation(part[key], pitch, yaw) for key in ("from", "to"))
            rotated = face_vertices({"from": tuple(map(min, a, b)), "to": tuple(map(max, a, b))})
            for side, face in part["faces"].items():
                texture = face["texture"]
                while texture.startswith("#"):
                    texture = model["textures"][texture[1:]]
                direction = DIRECTIONS[rotate(NORMALS[side], pitch, yaw)]
                if uvlock:
                    points = rotated[direction]
                    uv = default_uv(direction, points)
                else:
                    points = tuple(block_rotation(point, pitch, yaw) for point in vertices[side])
                    uv = face.get("uv", default_uv(side, vertices[side]))
                turns = face.get("rotation", 0) // 90
                if turns:
                    p, q, r = points
                    s = tuple(qi + ri - pi for pi, qi, ri in zip(p, q, r))
                    ring = (p, q, s, r)
                    points = (ring[turns], ring[(turns + 1) % 4], ring[(turns - 1) % 4])
                result.append((direction, points, self.texture(texture), uv))
        return result

    def variant(self, state):
        return self.mesh(state["model"], state.get("x", 0), state.get("y", 0), state.get("uvlock", False))


def render(placements, size, origin, scale, yaw=45):
    canvas = Image.new("RGBA", size)
    depths = [[-math.inf] * canvas.width for _ in range(canvas.height)]
    sine, cosine = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
    elevation = math.sqrt(0.75)
    for mesh, (dx, dy, dz) in placements:
        for direction, points, tile, uv in mesh:
            projected = []
            for x, y, z in points:
                x, y, z = x + dx, y + dy, z + dz
                away = x * sine + z * cosine
                projected.append((origin[0] + scale * (x * cosine - z * sine),
                                  origin[1] + scale * (0.5 * away - elevation * y),
                                  elevation * away + 0.5 * y))
            paint_face(canvas, depths, projected, tile, uv, LIGHT[direction])
    return canvas


def item_icon(mesh, profile=False):
    # Use the vanilla block-item view, with the stair nosing or wall run visible.
    quarter = 1 if profile else 0
    adjusted = [(DIRECTIONS[rotate(NORMALS[direction], 0, quarter * 90)],
                 tuple(block_rotation(point, 0, quarter * 90) for point in points), tile, uv)
                for direction, points, tile, uv in mesh]
    return render([(adjusted, (-8, -8, -8))], (16, 16), (8, 8), 0.65)


def write_assets(models, states, inventory, tiles, icons):
    for kind, images in (("block", tiles), ("item", icons)):
        directory = ASSETS / "textures" / kind
        directory.mkdir(parents=True, exist_ok=True)
        for name, image in images.items():
            image.save(directory / (name + ".png"))
    for name, model in models.items():
        put_json(ASSETS / f"models/block/{name}.json", model)
    for spec in BLOCKS:
        name = spec.id
        icon = "beatjap:item/" + name
        put_json(ASSETS / f"blockstates/{name}.json", states[name])
        put_json(ASSETS / f"models/item/{name}.json", {"parent": "minecraft:item/generated", "textures": {"layer0": icon}})
        put_json(ASSETS / f"items/{name}.json", {"model": {
            "type": "minecraft:select", "property": "minecraft:display_context",
            "cases": [{"when": "gui", "model": {"type": "minecraft:model", "model": icon}}],
            "fallback": {"type": "minecraft:model", "model": inventory[name]},
        }})
    put_json(ROOT / "_lang_fragment.json", {
        language: {"block.beatjap." + spec.id: getattr(spec, field) for spec in BLOCKS}
        for language, field in (("zh_cn", "chinese"), ("en_us", "english"))
    })


BACKGROUND, PANEL, BORDER = "#292d28", "#353a33", "#4d564a"
INK, MUTED = "#efe9d8", "#b9beae"


def text(draw, x, y, label, size=17, fill=INK):
    draw.text((x, y), label, fill=fill, font=ImageFont.load_default(size=size))


def paste(canvas, image, xy):
    canvas.paste(image, xy, image)


def tiled(texture, zoom):
    image = Image.new("RGBA", (48, 48))
    for y in range(3):
        for x in range(3):
            image.paste(texture, (x * 16, y * 16))
    return image.resize((48 * zoom, 48 * zoom), NEAREST)


def sheet_preview(preview, states, inventory, icons):
    sheet = Image.new("RGB", (1460, 1236), BACKGROUND)
    draw = ImageDraw.Draw(sheet)
    text(draw, 22, 15, "Farm walls", 31)
    text(draw, 22, 57, "Surface tiling and block models", 17, MUTED)
    for i, spec in enumerate(BLOCKS[:7]):
        x, y = 22 + i % 4 * 356, 94 + i // 4 * 218
        draw.rectangle((x, y, x + 347, y + 209), fill=PANEL, outline=BORDER)
        text(draw, x + 12, y + 8, spec.english, 19)
        paste(sheet, tiled(preview.texture(CUSTOM + spec.tile), 3), (x + 12, y + 38))
        block = render([(preview.mesh(inventory[spec.id]), (-8, 0, -8))], (132, 136), (66, 103), 5.3)
        paste(sheet, block, (x + 167, y + 36))
        draw.rectangle((x + 301, y + 84, x + 339, y + 122), fill=BACKGROUND, outline=BORDER)
        paste(sheet, icons[spec.id].resize((32, 32), NEAREST), (x + 305, y + 88))
        text(draw, x + 12, y + 184, "3 x 3", 12, MUTED)
        text(draw, x + 187, y + 184, "45 deg", 12, MUTED)
        text(draw, x + 304, y + 125, "Item", 12, MUTED)

    x, y = 1090, 312
    draw.rectangle((x, y, x + 347, y + 209), fill=PANEL, outline=BORDER)
    text(draw, x + 12, y + 8, "Minecraft 26.3", 19)
    for i, name in enumerate(("bricks", "stone_bricks", "mud_bricks", "packed_mud", "oak_planks", "calcite")):
        left, top = x + 12 + i % 3 * 114, y + 38 + i // 3 * 82
        paste(sheet, preview.texture("block/" + name).resize((56, 56), NEAREST), (left, top))
        text(draw, left, top + 57, name.replace("_", " ").capitalize(), 12, MUTED)

    text(draw, 22, 535, "Stairs, slabs and walls", 24)
    text(draw, 22, 567, "Stair facings and slab views shown left to right. Slabs have no facing property.", 15, MUTED)
    for i, spec in enumerate(BLOCKS[7:]):
        x, y = 22 + i % 3 * 475, 596 + i // 3 * 210
        draw.rectangle((x, y, x + 465, y + 199), fill=PANEL, outline=BORDER)
        text(draw, x + 12, y + 8, spec.english, 18)
        paste(sheet, tiled(preview.texture(CUSTOM + spec.tile), 2), (x + 12, y + 48))
        text(draw, x + 12, y + 147, "3 x 3", 12, MUTED)
        draw.rectangle((x + 12, y + 166, x + 103, y + 190), fill=BACKGROUND, outline=BORDER)
        paste(sheet, icons[spec.id], (x + 16, y + 170))
        text(draw, x + 37, y + 169, "Item", 13, MUTED)
        if spec.shape == "wall":
            multipart = states[spec.id]["multipart"]
            choices = (
                (preview.variant(multipart[0]["apply"]), "Post"),
                (preview.variant(multipart[1]["apply"]) + preview.variant(multipart[3]["apply"]), "Low"),
                (preview.variant(multipart[0]["apply"]) + preview.variant(multipart[6]["apply"]), "Tall corner"),
                (preview.mesh(inventory[spec.id]), "Item model"),
            )
        else:
            facings = ("north", "east", "south", "west")
            if spec.shape == "stairs":
                choices = [(preview.variant(states[spec.id]["variants"][f"facing={f},half=bottom,shape=straight"]), f)
                           for f in facings]
            else:
                choices = [(preview.mesh(inventory[spec.id], yaw=90 * i), f + " view") for i, f in enumerate(facings)]
        for j, (mesh, label) in enumerate(choices):
            left = x + 114 + j * 87
            sprite = render([(mesh, (-8, 0, -8))], (85, 97), (42, 84), 3.65)
            paste(sheet, sprite, (left, y + 41))
            text(draw, left + 5, y + 141, label.capitalize(), 13, MUTED)
    sheet.save(PREVIEW / "gap_r1.png")


def player_mesh(skin):
    mesh = []
    # Standard wide player UV layout, in skin pixels. 16 world units = one block.
    for bounds, (u, v) in (
        (((4, 24, 4), (12, 32, 12)), (0, 0)),
        (((4, 12, 6), (12, 24, 10)), (16, 16)),
        (((0, 12, 6), (4, 24, 10)), (40, 16)),
        (((12, 12, 6), (16, 24, 10)), (32, 48)),
        (((4, 0, 6), (8, 12, 10)), (0, 16)),
        (((8, 0, 6), (12, 12, 10)), (16, 48)),
    ):
        start, end = bounds
        w, h, d = (high - low for low, high in zip(start, end))
        offsets = {"west": (0, d, d, h), "south": (d, d, w, h), "east": (d+w, d, d, h),
                   "north": (2*d+w, d, w, h), "up": (d, 0, w, d), "down": (d+w, 0, w, d)}
        for direction, points in face_vertices({"from": start, "to": end}).items():
            x, y, width, height = offsets[direction]
            tile = skin.crop((u+x, v+y, u+x+width, v+y+height)).resize((16, 16), NEAREST)
            mesh.append((direction, points, tile, (0, 0, 16, 16)))
    return mesh


def scene_preview(client, preview, states):
    placements = []

    def place(mesh, x, y, z):
        placements.append((mesh, (16 * x, 16 * y, 16 * z)))

    def block(name, x, y, z):
        prefix = CUSTOM if name.startswith("farm_") else VANILLA
        place(preview.mesh(prefix + name), x, y, z)

    tint = Image.new("RGB", (16, 16), "#91bd59")
    grass = preview.resolve(VANILLA + "grass_block")["elements"][0]
    grass = {**grass, "faces": {name: {**face, "texture": "#" + name} for name, face in grass["faces"].items()}}
    top = ImageChops.multiply(client.texture("block/grass_block_top").convert("RGB"), tint).convert("RGBA")
    side = client.texture("block/grass_block_side").copy()
    overlay = client.texture("block/grass_block_side_overlay")
    dyed = ImageChops.multiply(overlay.convert("RGB"), tint).convert("RGBA")
    dyed.putalpha(overlay.getchannel("A"))
    side.alpha_composite(dyed)
    preview.tiles.update({"grass_top": top, "grass_side": side})
    preview.models["preview_grass"] = {"elements": [grass], "textures": {
        **dict.fromkeys(("north", "east", "south", "west"), "grass_side"), "up": "grass_top", "down": "block/dirt",
    }}
    for x in range(11):
        for z in range(9):
            if z >= 5 and (x == 5 or (x == 6 and z < 8)):
                block("dirt_path", x, -1, z)
            elif z == 7 and x in (7, 8):
                block("gravel", x, -1, z)
            else:
                place(preview.mesh("preview_grass"), x, -1, z)

    # Limewashed frontage with a blue-brick sill, adobe end wall and a spruce roof.
    for x in range(2, 9):
        for z in range(1, 5):
            if x not in (2, 8) and z not in (1, 4):
                continue
            for y in range(3):
                if z == 4 and ((x == 5 and y >= 1) or (x in (3, 7) and y == 1)):
                    continue
                if x in (2, 8) and z in (1, 4):
                    name = "spruce_log"
                elif z == 4:
                    name = ("farm_chipped_blue_bricks" if x == 7 else "farm_blue_bricks") if y == 0 else "farm_limewash"
                    if x in (4, 6) and y == 1:
                        name = "farm_worn_limewash"
                else:
                    name = "farm_adobe_bricks"
                block(name, x, y, z)
    for x in (2, 8):
        for z in (2, 3):
            block("farm_adobe_bricks", x, 3, z)
    for z, facing, height in ((1, "south", 3), (2, "south", 4), (3, "north", 4), (4, "north", 3)):
        roof = client.read_json("blockstates/spruce_stairs")["variants"][f"facing={facing},half=bottom,shape=straight"]
        for x in range(1, 10):
            place(preview.variant(roof), x, height, z)
    for y, half in enumerate(("lower", "upper"), start=1):
        door = client.read_json("blockstates/spruce_door")["variants"][f"facing=north,half={half},hinge=left,open=false"]
        place(preview.variant(door), 5, y, 4)
    shutters = client.read_json("blockstates/spruce_trapdoor")["variants"]["facing=north,half=bottom,open=true"]
    for x in (3, 7):
        place(preview.variant(shutters), x, 1, 4)

    for x in (0, 1, 2):
        block("farm_damp_rammed_earth" if x < 2 else "farm_rammed_earth", x, 0, 6)
        block("farm_rammed_earth", x, 1, 6)
        place(preview.variant(states["farm_rammed_earth_slab"]["variants"]["type=bottom"]), x, 2, 6)
    for x in (5, 6):
        front_step = states["farm_blue_brick_stairs"]["variants"]["facing=north,half=bottom,shape=straight"]
        place(preview.variant(front_step), x, 0, 5)
    wall = states["farm_blue_brick_wall"]["multipart"]
    for z in (5, 6, 7):
        mesh = preview.variant(wall[0]["apply"])
        if z < 7:
            mesh += preview.variant(wall[3]["apply"])
        if z > 5:
            mesh += preview.variant(wall[1]["apply"])
        place(mesh, 9, 0, z)
    block("cobblestone", 3, 0, 8)
    block("stone_bricks", 4, 0, 8)
    block("oak_planks", 2, 0, 8)
    place(player_mesh(client.texture("entity/player/wide/steve")), 6.5, 0, 7.4)

    canvas = Image.new("RGB", (1220, 950), "#c9d0bd")
    draw = ImageDraw.Draw(canvas)
    text(draw, 39, 25, "Farm courtyard", 36, "#28352e")
    text(draw, 40, 76, "Rammed earth courtyard wall, blue-brick steps and limewashed frontage", 19, "#384a3d")
    sprite = render(placements, canvas.size, (571, 333), 4.45)
    paste(canvas, sprite, (0, 0))
    text(draw, 40, 906, "Scale reference: vanilla Steve, spruce, oak planks, cobblestone and stone bricks", 17, "#384a3d")
    canvas.save(PREVIEW / "gap_r1_scene.png")


def main(client_jar):
    with ZipFile(client_jar) as jar:
        client = ClientAssets(jar)
        tiles = textures()
        models, states, inventory = generate_models(client)
        preview = PreviewModels(client, models, tiles)
        icons = {spec.id: item_icon(preview.mesh(inventory[spec.id]), spec.shape in ("stairs", "wall")) for spec in BLOCKS}
        write_assets(models, states, inventory, tiles, icons)
        PREVIEW.mkdir(exist_ok=True)
        sheet_preview(preview, states, inventory, icons)
        scene_preview(client, preview, states)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT, help="Path to the Minecraft 26.3 client JAR")
    main(parser.parse_args().client_jar)
