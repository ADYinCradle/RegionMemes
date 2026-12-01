"""Generate N1 terrain assets and two previews using the Minecraft 26.3 client jar."""

import json
import random
from argparse import ArgumentParser
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageColor, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjap"
PREVIEW = MOD.parent / "_preview"
CLIENT_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
NEAREST = Image.Resampling.NEAREST


@dataclass(frozen=True)
class BlockSpec:
    key: str
    zh: str
    en: str
    kind: str
    seed: int

    @property
    def id(self):
        return "n1_" + self.key


SPECS = (
    BlockSpec("scorched_dry_soil", "焦土（干焦）", "Dry Scorched Soil", "ground", 101),
    BlockSpec("scorched_muddy_soil", "焦土（泥泞）", "Muddy Scorched Soil", "ground", 211),
    BlockSpec("scorched_grass_edge", "焦土（焦草边）", "Scorched Grass Edge", "ground", 337),
    BlockSpec("rust_red_gravel", "锈红泥砾（普通）", "Rust-red Mud Gravel", "ground", 421),
    BlockSpec("rust_red_sinking_gravel", "锈红泥砾（陷脚）", "Sinking Rust-red Mud Gravel", "ground", 571),
    BlockSpec("charred_trunk", "焦树干", "Charred Trunk", "column", 631),
    BlockSpec("charred_beam", "焦房梁", "Charred Beam", "column", 743),
    BlockSpec("ash_layer", "灰烬覆盖薄层", "Ash Layer", "snow", 859),
)

def shades(colors):
    return tuple(ImageColor.getrgb(color) for color in colors.split())


DRY = shades("#302b27 #3e3630 #4b4138 #5b4f43 #696057 #7a6b5c")
MUD = shades("#302d2b #373432 #423e3b #4c4640 #565049 #67605a")
GRASS = shades("#35302a #493f34 #52483b #625641 #766649 #887854")
GRAVEL = shades("#423432 #55453d #634f44 #75594b #855f4e #98705a")
SINKING = shades("#3d302b #493832 #59443a #684e41 #795646 #916c56")
ASH = shades("#777067 #827a6f #8e8579 #9a9182 #a89e8e #b3a999")

# Digits select palette entries. A dot preserves the ground beneath the mark.
GRAIN = (("23", ".2"), ("2.2", "11."), ("33",), ("2", "2"), ("1",))
CRUST = (("..33", ".443", "334.", "12.."), ("333..", ".3443", "11432", "..2.."),
         (".43", "43.", "32.", "12."), ("..54", ".342", "22.."))
MUD_PATCH = (("..444.", ".44443", "34443.", "3322.."),
             (".333.", "34443", ".3322"), ("112.", ".115", "..23"),
             (".2223", "12232", ".22.."))
STUBBLE = (("..5", ".44", "3.."), ("5...", "34..", ".443"),
            (".4.", ".54", "3.."), ("4..4", ".53.", "..3."))
PEBBLE = (("..4", ".54", "321"), ("44.", "543", ".21"),
          (".54.", "5432", ".21."), ("54", ".2"), ("43", "32"), ("4", "3", "2"))
RUT = (("..11.", ".1001", "10012", ".112.", "..3.."),
       ("...1.", ".1001", "10012", ".113.", "..3.."))
POWDER = (("..33.", ".3343", "2333.", "22..."), ("33.", ".43", "..3"),
          (".222", "221.", ".2.."), ("..22", "2112", ".12."))


def stamp(image, x, y, rows, palette, flip=False):
    for dy, row in enumerate(rows):
        for dx, value in enumerate(row[::-1] if flip else row):
            if value != ".":
                image.putpixel(((x + dx) % 16, (y + dy) % 16), palette[int(value)])


def scatter(image, rng, count, marks, palette):
    for _ in range(count):
        stamp(image, rng.randrange(16), rng.randrange(16), rng.choice(marks), palette,
              flip=rng.choice((False, True)))


def ground(palette, rng, marks, count):
    tile = Image.new("RGB", (16, 16), palette[2])
    scatter(tile, rng, 27, GRAIN, palette)
    scatter(tile, rng, count, marks, palette)
    return tile


def ground_tiles(spec, index):
    rng = random.Random(spec.seed + index)
    if spec.key == "scorched_dry_soil":
        tile = ground(DRY, rng, CRUST, 16)
        return {"all": tile}
    if spec.key == "scorched_muddy_soil":
        top = ground(MUD, rng, MUD_PATCH, 19)
        side = ground(MUD, rng, MUD_PATCH[:2], 12)
        return {"top": top, "side": side, "bottom": side}
    if spec.key == "scorched_grass_edge":
        top = ground(GRASS, rng, CRUST[:3], 10)
        scatter(top, rng, 17, STUBBLE, GRASS)
        soil = ground(DRY, rng, CRUST, 13)
        side = soil.copy()
        depths = [3, 3, 2, 2, 3, 5, 4, 3, 2, 2, 4, 5, 3, 3, 4, 3]
        shift = rng.randrange(16)
        for x in range(16):
            depth = depths[(x + shift) % 16]
            for y in range(depth):
                color = top.getpixel((x, y)) if y < depth - 1 else GRASS[0]
                side.putpixel((x, y), color)
        return {"top": top, "side": side, "bottom": soil}
    if spec.key == "rust_red_gravel":
        tile = ground(GRAVEL, rng, PEBBLE, 38)
        return {"all": tile}

    top = ground(SINKING, rng, MUD_PATCH[:2], 10)
    scatter(top, rng, 16, PEBBLE[3:], SINKING)
    for x, y in ((1, 3), (9, 1), (7, 9), (14, 12)):
        stamp(top, x + rng.randint(-1, 1), y + rng.randint(-1, 1), rng.choice(RUT), SINKING)
    side = ground(SINKING, rng, PEBBLE[2:], 21)
    return {"top": top, "side": side, "bottom": side}


def wood_tiles(spec, index):
    rng = random.Random(spec.seed + index)
    trunk = spec.key == "charred_trunk"
    palette = shades("#272320 #322d28 #3e3831 #4e453a #625343 #725e48")
    columns = ((2, 3, 1, 0, 2, 4, 3, 1, 0, 2, 3, 2, 4, 3, 1, 2) if trunk else
               (1, 2, 2, 3, 3, 4, 3, 2, 3, 3, 2, 4, 3, 2, 2, 1))
    kinks = (0, 0, 0, 1, 1, 1, 0, 0, 0, -1, -1, -1, -1, 0, 0, 0)
    side = Image.new("RGB", (16, 16))
    for y in range(16):
        for x in range(16):
            # Straight grain where successive logs or beam segments meet.
            bend = kinks[(y + x // 4 + index * 3) % 16] if trunk and 2 <= y <= 13 else 0
            side.putpixel((x, y), palette[columns[(x + bend) % 16]])
    for _ in range(35 if trunk else 23):
        x, y = rng.randrange(16), rng.randrange(1, 15)
        shift = rng.choice((-2, -1, 1, 2) if trunk else (-2, -1, 1))
        baseline = columns[x]
        tone = max(0, min(5, baseline + shift))
        length = rng.randint(1, 4 if trunk else 7)
        for row in range(y, min(15, y + length)):
            side.putpixel((x, row), palette[tone])

    end = Image.new("RGB", (16, 16))
    rings = (4, 5, 5, 4, 3, 4, 3, 2, 1, 0, 0)
    for y in range(16):
        for x in range(16):
            dx, dy = sorted((abs(x - 7), abs(y - 8)), reverse=True)
            distance = dx + int(dy > 3) + int(dy > 5) if trunk else dx + int(dy > 5)
            tone = rings[min(distance, len(rings) - 1)]
            if min(x, y, 15 - x, 15 - y) == 0:
                tone = rng.choice((0, 1))
            end.putpixel((x, y), palette[tone])
    draw = ImageDraw.Draw(end)
    if trunk:
        draw.line(((0, 5), (3, 6), (4, 6), (6, 8)), fill=palette[0])
        draw.line(((10, 15), (10, 12), (9, 11)), fill=palette[1])
        draw.line(((15, 3), (12, 4), (11, 5)), fill=palette[1])
    else:
        draw.line(((2, 14), (4, 12), (4, 11), (6, 9)), fill=palette[1])
        draw.line(((14, 7), (11, 7), (10, 8)), fill=palette[0])
        draw.line(((4, 2), (9, 2)), fill=palette[2])
    return {"side": side, "end": end}


def put_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def model_ref(name):
    return "beatjap:block/" + name


def variant(name, **rotation):
    return {"model": model_ref(name), **rotation}


def yaw_variants(name):
    return [variant(name), *(variant(name, y=turn) for turn in (90, 180, 270))]


def vanilla_texture(archive, path):
    return Image.open(BytesIO(archive.read(f"assets/minecraft/textures/{path}.png"))).convert("RGBA")


def vanilla_json(archive, path):
    return json.loads(archive.read(f"assets/minecraft/{path}.json"))


def write_tiles(name, tiles):
    refs = {}
    for face, tile in tiles.items():
        suffix = "" if face == "all" else "_" + face
        filename = name + suffix
        target = ASSETS / f"textures/block/{filename}.png"
        target.parent.mkdir(parents=True, exist_ok=True)
        tile.save(target)
        refs[face] = model_ref(filename)
    return refs


def block_model(name, parent, refs):
    put_json(ASSETS / f"models/block/{name}.json", {
        "parent": "minecraft:block/" + parent, "textures": refs,
    })


def write_block(spec, archive):
    name = spec.id
    if spec.kind == "ground":
        variants = []
        surfaces = []
        for index in range(3):
            model = name if index == 0 else f"{name}_{index + 1}"
            tiles = ground_tiles(spec, index)
            surfaces.append(tiles)
            if "all" in tiles:
                block_model(model, "cube_all", write_tiles(model, tiles))
            else:
                same_base = tiles["bottom"] is tiles["side"]
                refs = write_tiles(model, {key: tile for key, tile in tiles.items()
                                           if key != "bottom" or not same_base})
                if same_base:
                    refs["bottom"] = refs["side"]
                block_model(model, "cube_bottom_top", refs)
            variants.extend(yaw_variants(model))
        states = {"": variants}
    elif spec.kind == "column":
        states = {f"axis={axis}": [] for axis in "xyz"}
        surfaces = []
        for index in range(3):
            model = name if index == 0 else f"{name}_{index + 1}"
            horizontal = model + "_horizontal"
            tiles = wood_tiles(spec, index)
            surfaces.append(tiles)
            refs = write_tiles(model, tiles)
            block_model(model, "cube_column", refs)
            block_model(horizontal, "cube_column_horizontal", refs)
            states["axis=x"].append(variant(horizontal, x=90, y=90))
            states["axis=y"].append(variant(model))
            states["axis=z"].append(variant(horizontal, x=90))
    else:
        rng = random.Random(spec.seed)
        tiles = {"all": ground(ASH, rng, POWDER, 19)}
        scatter(tiles["all"], rng, 5, (("4",), ("55",)), ASH)
        surfaces = [tiles]
        ref = write_tiles(name, tiles)["all"]
        states = {}
        for layers in range(1, 9):
            model = name if layers == 1 else f"{name}_{layers}"
            if layers < 8:
                snow = vanilla_json(archive, f"models/block/snow_height{layers * 2}")
                snow["textures"] = dict.fromkeys(snow["textures"], ref)
                put_json(ASSETS / f"models/block/{model}.json", snow)
            else:
                block_model(model, "cube_all", {"all": ref})
            states[f"layers={layers}"] = yaw_variants(model)
    put_json(ASSETS / f"blockstates/{name}.json", {"variants": states})
    return surfaces


def write_item(name, icon):
    target = ASSETS / f"textures/item/{name}.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    icon.save(target)
    put_json(ASSETS / f"models/item/{name}.json", {
        "parent": "minecraft:item/generated",
        "textures": {"layer0": "beatjap:item/" + name},
    })
    put_json(ASSETS / f"items/{name}.json", {
        "model": {"type": "minecraft:model", "model": "beatjap:item/" + name},
    })


def faces(tiles, axis="y", height=16):
    """Textures facing the camera, ordered top, south, east."""
    if "end" in tiles:
        end, side = tiles["end"], tiles["side"]
        if axis == "x":
            sideways = side.transpose(Image.Transpose.ROTATE_90)
            return sideways, sideways, end
        if axis == "z":
            return side, end, side.transpose(Image.Transpose.ROTATE_90)
        return end, side, side
    if "all" in tiles:
        tile = tiles["all"]
        edge = tile.crop((0, 16 - height, 16, 16))
        return tile, edge, edge
    return tiles["top"], tiles["side"], tiles["side"]


def project(point, origin, scale):
    x, y, z = point
    return origin[0] + (x - z) * scale, origin[1] + ((x + z) / 2 - y) * scale


def paint_face(canvas, texture, corners, light):
    """Nearest-neighbor affine projection of a texture onto a visible quad."""
    (x, y), (ux, uy), (vx, vy) = corners
    fourth = (ux + vx - x, uy + vy - y)
    left = min(x, ux, vx, fourth[0])
    top = min(y, uy, vy, fourth[1])
    width = max(x, ux, vx, fourth[0]) - left
    height = max(y, uy, vy, fourth[1]) - top
    ux, uy, vx, vy = ux - x, uy - y, vx - x, vy - y
    det = ux * vy - uy * vx
    a, b = texture.width * vy / det, -texture.width * vx / det
    d, e = -texture.height * uy / det, texture.height * ux / det
    transform = (a, b, a * (left - x) + b * (top - y),
                 d, e, d * (left - x) + e * (top - y))
    texture = texture.convert("RGBA")
    if light < 1:
        table = [round(i * light) for i in range(256)]
        texture = texture.point(table * 3 + list(range(256)))
    patch = texture.transform((width, height), Image.Transform.AFFINE, transform, NEAREST)
    canvas.paste(patch, (left, top), patch)


def cuboid(canvas, origin, scale, bounds, textures):
    x, y, z, xx, yy, zz = bounds
    planes = (
        ((x, yy, z), (xx, yy, z), (x, yy, zz)),
        ((x, yy, zz), (xx, yy, zz), (x, y, zz)),
        ((xx, yy, zz), (xx, yy, z), (xx, y, zz)),
    )
    for plane, texture, light in zip(planes, textures, (1, 0.88, 0.74)):
        corners = [tuple(map(round, project(point, origin, scale))) for point in plane]
        paint_face(canvas, texture, corners, light)


def block_sprite(textures, height=16, scale=2):
    canvas = Image.new("RGBA", (32 * scale, (height + 16) * scale))
    cuboid(canvas, (16 * scale, height * scale), scale, (0, 0, 0, 16, height, 16), textures)
    return canvas


def inventory_icon(tiles, height):
    sprite = block_sprite(faces(tiles, height=height), height)
    sprite.thumbnail((14, 14), NEAREST)
    icon = Image.new("RGBA", (16, 16))
    icon.alpha_composite(sprite, ((16 - sprite.width) // 2, (16 - sprite.height) // 2))
    return icon


def paste(canvas, sprite, point):
    canvas.paste(sprite, point, sprite)


def label(draw, position, text, size, fill="#ece5d8", anchor=None):
    draw.text(position, text, font=ImageFont.load_default(size=size), fill=fill, anchor=anchor)


def contact_sheet(surfaces, icons):
    canvas = Image.new("RGB", (1360, 866), "#242421")
    draw = ImageDraw.Draw(canvas)
    label(draw, (26, 17), "N1  /  Scorched Terrain", 29)
    label(draw, (1334, 30), "MINECRAFT 26.3  /  BEATJAP", 15, "#aaa192", "ra")
    for index, spec in enumerate(SPECS):
        left, top = 24 + index % 4 * 332, 72 + index // 4 * 302
        draw.rectangle((left, top, left + 316, top + 286), fill="#383631", outline="#514c42")
        label(draw, (left + 15, top + 13), spec.en, 18)
        label(draw, (left + 15, top + 41), spec.id, 12, "#bcb2a1")
        rows = surfaces[spec.id]
        choices = (0, 2, 1, 1, 0, 2, 2, 1, 0)
        turns = (0, 90, 270, 180, 90, 0, 270, 180, 0)
        for cell, (choice, turn) in enumerate(zip(choices, turns)):
            if spec.kind == "column":
                face = rows[choice]["side"]
            else:
                face = faces(rows[choice % len(rows)])[0].rotate(turn)
            canvas.paste(face.resize((48, 48), NEAREST),
                         (left + 15 + cell % 3 * 48, top + 74 + cell // 3 * 48))
        height = 2 if spec.kind == "snow" else 16
        sprite = block_sprite(faces(rows[0], height=height), height, scale=3)
        paste(canvas, sprite, (left + 190, top + 119 - sprite.height // 2))
        draw.rectangle((left + 209, top + 184, left + 263, top + 238), fill="#aaa197", outline="#c1b8aa")
        paste(canvas, icons[spec.id].resize((48, 48), NEAREST), (left + 213, top + 188))
        tile_label = "3 x 3  /  side" if spec.kind == "column" else "3 x 3  /  top"
        label(draw, (left + 15, top + 249), tile_label, 14, "#bcb2a1")
        label(draw, (left + 236, top + 249), "16 x 16 icon", 14, "#bcb2a1", "ma")

    draw.rectangle((24, 679, 1335, 841), fill="#302f2b", outline="#514c42")
    label(draw, (40, 695), "Wood axes", 17)
    label(draw, (666, 695), "Ash depth", 17)
    for group, spec in enumerate(SPECS[5:7]):
        for i, axis in enumerate("xyz"):
            x = 66 + group * 297 + i * 86
            sprite = block_sprite(faces(surfaces[spec.id][0], axis=axis))
            paste(canvas, sprite, (x - 32, 730))
            label(draw, (x, 806), f"{spec.en.split()[-1]}  {axis}", 13, "#bcb2a1", "ma")
    for i, height in enumerate(range(2, 17, 2)):
        x = 700 + i * 77
        sprite = block_sprite(faces(surfaces[SPECS[-1].id][0], height=height), height)
        paste(canvas, sprite, (x - 32, 794 - sprite.height))
        label(draw, (x, 806), str(i + 1), 13, "#bcb2a1", "ma")
    canvas.save(PREVIEW / "gap_n1.png")


def player_parts(skin, x, y, z):
    # Each skin part uses UVs for the top, front and player's left (visible east).
    parts = (
        ((-4, 24, -4, 4, 32, 4), (0, 0), (8, 8, 8)),
        ((-4, 12, -2, 4, 24, 2), (16, 16), (8, 12, 4)),
        ((-8, 12, -2, -4, 24, 2), (40, 16), (4, 12, 4)),
        ((4, 12, -2, 8, 24, 2), (32, 48), (4, 12, 4)),
        ((-4, 0, -2, 0, 12, 2), (0, 16), (4, 12, 4)),
        ((0, 0, -2, 4, 12, 2), (16, 48), (4, 12, 4)),
    )
    for bounds, (u, v), (w, h, d) in parts:
        top = skin.crop((u + d, v, u + d + w, v + d))
        front = skin.crop((u + d, v + d, u + d + w, v + d + h))
        east = skin.crop((u + d + w, v + d, u + 2 * d + w, v + d + h))
        yield tuple(value + offset for value, offset in zip(bounds, (x, y, z) * 2)), (top, front, east)


def scene(archive, surfaces):
    dry, mud, grass, rust, sink, trunk, beam, ash = (surfaces[spec.id] for spec in SPECS)
    refs = {name: {"all": vanilla_texture(archive, "block/" + name)}
            for name in ("netherrack", "stone_bricks", "cracked_stone_bricks", "gravel", "spruce_planks")}
    skin = vanilla_texture(archive, "entity/player/wide/steve")
    canvas = Image.new("RGB", (1296, 834), "#2a2925")
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((24, 76, 1271, 712), fill="#746c62", outline="#8a8073")
    label(draw, (24, 20), "N1  /  Burned Compound", 29)
    label(draw, (1271, 32), "VANILLA BLOCKS  /  BLOCK-SCALE STEVE", 15, "#c6bbab", "ra")

    # Cells in the cutaway. The netherrack footing is visible below the surface.
    layout = (
        "GGDDDMMMG",
        "GDDDDMRMG",
        "GDDDDRRSR",
        "GDDDRRSRR",
        "GDDDRSSRr",
        "GDDRRSRrG",
        "GGDDRRrGG",
    )
    materials = {"D": dry, "G": grass, "M": mud, "R": rust, "S": sink, "r": [refs["gravel"]]}
    boxes = []

    def place(x, y, z, tile, axis="y", height=16):
        left, bottom, near = x * 16, y * 16, z * 16
        bounds = (left, bottom, near, left + 16, bottom + height, near + 16)
        boxes.append((bounds, faces(tile, axis, height)))

    for z, row in enumerate(layout):
        for x, code in enumerate(row):
            place(x, -1, z, refs["netherrack"])
            tiles = materials[code]
            tile = tiles[(x + 2 * z) % len(tiles)]
            turn = ((x * 3 + z) % 4) * 90
            if turn and code != "r":
                tile = dict(tile)
                top_key = "all" if "all" in tile else "top"
                tile[top_key] = tile[top_key].rotate(turn)
            place(x, 0, z, tile)

    stone, cracked = refs["stone_bricks"], refs["cracked_stone_bricks"]
    for x in range(6):
        place(x, 1, 0, cracked if x in (1, 3) else stone)
    for x in (0, 1, 4, 5):
        place(x, 2, 0, trunk[x % 3] if x in (0, 4) else stone)
    for x in (0, 4):
        place(x, 3, 0, trunk[(x + 1) % 3])
    for x in (1, 2, 3):
        place(x, 3, 0, beam[x % 3], "x")
    place(0, 3, 1, beam[2], "z")
    place(0, 1, 1, cracked)
    place(0, 1, 2, stone)
    place(0, 1, 3, cracked)
    place(0, 2, 1, refs["spruce_planks"])
    for i, (x, y, z, height) in enumerate(((0, 2, 2, 2), (1, 1, 1, 4), (2, 1, 1, 2),
                                           (1, 1, 2, 6), (2, 1, 2, 2))):
        place(x, y, z, {"all": ash[0]["all"].rotate(i * 90)}, height=height)
    place(6, 1, 0, trunk[1])
    place(1, 1, 5, beam[1], "x")
    place(2, 1, 5, beam[2], "x")
    boxes.extend(player_parts(skin, 56, 16, 56))

    # Camera looks down from the south/east. The cutaway and wall share the same projection.
    origin = (600, 273)
    for bounds, textures in sorted(boxes, key=lambda box: sum(box[0][:3])):
        cuboid(canvas, origin, 3, bounds, textures)

    legend = ((dry[0], "Scorched soil"), (mud[0], "Muddy soil"), (grass[0], "Grass edge"),
              (rust[0], "Rust-red gravel"), (sink[0], "Sinking gravel"), (ash[0], "Ash"),
              (refs["netherrack"], "Netherrack"))
    for index, (tile, text) in enumerate(legend):
        x = 24 + index * 179
        canvas.paste(faces(tile)[0].resize((28, 28), NEAREST), (x, 753))
        label(draw, (x + 38, 759), text, 14)
    label(draw, (24, 802), "Charred timber over a ruined stone-brick wall", 15, "#bcb2a1")
    canvas.save(PREVIEW / "gap_n1_scene.png")


def main(client_jar):
    PREVIEW.mkdir(parents=True, exist_ok=True)
    with ZipFile(client_jar) as archive:
        surfaces = {spec.id: write_block(spec, archive) for spec in SPECS}
        icons = {}
        for spec in SPECS:
            height = 2 if spec.kind == "snow" else 16
            icons[spec.id] = inventory_icon(surfaces[spec.id][0], height)
            write_item(spec.id, icons[spec.id])
        contact_sheet(surfaces, icons)
        scene(archive, surfaces)
    put_json(MOD.parent / "_lang_fragment.json", {
        "zh_cn": {"block.beatjap." + spec.id: spec.zh for spec in SPECS},
        "en_us": {"block.beatjap." + spec.id: spec.en for spec in SPECS},
    })


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR)
    main(parser.parse_args().client_jar)
