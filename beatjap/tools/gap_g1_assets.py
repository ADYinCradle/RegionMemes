"""Generate G1 wall paintings, multipart cloth banners and their previews."""

import json
import random
from argparse import ArgumentParser
from dataclasses import dataclass
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageDraw, ImageFont


TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
RESOURCES = TOOLS.parent / "src/main/resources"
ASSETS = RESOURCES / "assets/beatjap"
CLIENT = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
BLOCK = 16
NEAREST = Image.Resampling.NEAREST
GLYPHS = run_path(str(TOOLS / "glyphs.py"))
FACING = {"north": 0, "east": 90, "south": 180, "west": 270}


@dataclass(frozen=True)
class Slogan:
    id: str
    lines: tuple[str, ...]
    title: str
    wall: str
    ink: str

    @property
    def blocks(self):
        return max(map(len, self.lines)), len(self.lines)


@dataclass(frozen=True)
class Banner:
    id: str
    text: str
    title: str
    en_title: str
    cloth: tuple[str, str, str]
    ink: str


EARTH, LIME, BRICK = "farm_rammed_earth", "farm_limewash", "farm_blue_bricks"
SLOGANS = (
    Slogan("g1_down_with_japanese_imperialism", ("打倒日本帝國主義",),
           "Down With Japanese Imperialism", EARTH, "#632d29"),
    Slogan("g1_military_civilian_unity", ("軍民團結",),
           "Military-Civilian Unity", LIME, "#86332b"),
    Slogan("g1_military_civilian_cooperation", ("軍民合作",),
           "Military-Civilian Cooperation", EARTH, "#3d2e26"),
    Slogan("g1_resist_to_the_end", ("抗戰到底",),
           "Resist to the End", BRICK, "#f0dec1"),
    Slogan("g1_greater_east_asia_co_prosperity_sphere", ("大東亞共榮圈",),
           "Greater East Asia Co-Prosperity Sphere", BRICK, "#f2e3c9"),
    Slogan("g1_victory_and_nation_building", ("抗戰必勝", "建國必成"),
           "Victory in Resistance, Success in Nation-Building", LIME, "#7b312b"),
    Slogan("g1_sino_japanese_friendship", ("中日親善",),
           "Sino-Japanese Friendship", LIME, "#332e2b"),
)
BANNERS = (
    Banner("g1_red_cloth_banner", "抗戰到底", "紅底白字布橫幅", "Red Cloth Banner",
           ("#7f2926", "#a53831", "#ba4438"), "#f6e8d1"),
    Banner("g1_white_cloth_banner", "中日親善", "白底黑字布橫幅", "White Cloth Banner",
           ("#b5ac96", "#ddd4bf", "#eee5d1"), "#302d2a"),
)


def repeat(tile, columns, rows):
    image = Image.new(tile.mode, (tile.width * columns, tile.height * rows))
    for row in range(rows):
        for column in range(columns):
            image.paste(tile, (column * tile.width, row * tile.height))
    return image


def lettering(image, lines, ink, seed, brushed):
    rng = random.Random(seed)
    for row, line in enumerate(lines):
        x_offset = (image.width - len(line) * BLOCK) // 2
        for column, character in enumerate(line):
            mask = GLYPHS["mask"](character)
            x = x_offset + column * BLOCK + rng.choice((2, 2, 3))
            y = row * BLOCK + (rng.choice((2, 3, 3)) if brushed else 2)
            if brushed:
                # Leave thin chips at stroke tips and dry pigment on the broader strokes.
                bitmap = mask.load()
                for dy in range(mask.height):
                    for dx in range(mask.width):
                        if not bitmap[dx, dy]:
                            continue
                        left = dx > 0 and bitmap[dx - 1, dy]
                        right = dx < mask.width - 1 and bitmap[dx + 1, dy]
                        roll = rng.randrange(48)
                        if roll < 5:
                            mask.putpixel((dx, dy), 175)
                        elif roll == 5 and (left or right):
                            mask.putpixel((dx, dy), 90)
            image.paste(ink, (x, y), mask)


def wall_painting(spec, wall):
    image = repeat(wall, *spec.blocks)
    lettering(image, spec.lines, spec.ink, spec.id, brushed=True)
    return image


def banner_cloth(spec):
    shade, middle, light = spec.cloth
    width = len(spec.text) * BLOCK
    image = Image.new("RGB", (width, BLOCK), middle)
    draw = ImageDraw.Draw(image)
    draw.polygon(((4, 1), (7, 1), (12, 8), (10, 14), (6, 14), (8, 8)), fill=light)
    draw.polygon(((24, 1), (27, 1), (25, 7), (30, 14), (26, 14), (23, 8)), fill=light)
    draw.polygon(((43, 1), (45, 1), (47, 9), (45, 15), (43, 15), (44, 9)), fill=light)
    draw.line(((width - 7, 2), (width - 9, 7), (width - 7, 13)), fill=shade)
    draw.line((1, 1, width - 2, 1), fill=light)
    draw.line((1, 14, width - 2, 14), fill=shade)
    draw.line((1, 3, 1, 12), fill=shade)
    draw.line((width - 2, 3, width - 2, 12), fill=shade)
    for x in (2, width - 3):
        draw.point((x, 2), fill="#6a5042")
        draw.point((x, 3), fill="#b38b62")
    lettering(image, (spec.text,), spec.ink, spec.id, brushed=False)
    return image


def banner_icon(spec):
    shade, middle, light = spec.cloth
    image = Image.new("RGBA", (BLOCK, BLOCK))
    draw = ImageDraw.Draw(image)
    draw.polygon(((1, 5), (5, 4), (9, 5), (14, 4), (14, 11), (9, 12),
                  (5, 11), (1, 12)), fill=middle, outline=shade)
    draw.line(((2, 5), (5, 5), (9, 6), (13, 5)), fill=light)
    draw.line(((4, 6), (4, 10)), fill=light)
    draw.line(((10, 6), (10, 10)), fill=shade)
    for x, y in ((2, 7), (5, 7), (8, 8), (11, 7)):
        draw.point((x + 1, y), fill=spec.ink)
        draw.line((x, y + 1, x + 1, y + 1), fill=spec.ink)
        draw.point((x + 1, y + 2), fill=spec.ink)
    draw.point((1, 5), fill="#745b46")
    draw.point((14, 4), fill="#745b46")
    return image


def banner_parts(spec, cloth, box):
    for part, _ in enumerate(spec.text):
        # As in G3, part zero is leftmost when looking at the north-facing front.
        first, last = part == 0, part == len(spec.text) - 1
        name = f"{spec.id}_{part}"
        x = part * BLOCK
        tile = cloth.crop((x, 0, x + BLOCK, BLOCK))
        element = box((int(last), 1, 14.5), (BLOCK - int(first), 15, BLOCK), "edge", "front")
        if not first:
            del element["faces"]["east"]
        if not last:
            del element["faces"]["west"]
        yield name, tile, {
            "parent": "minecraft:block/block", "ambientocclusion": False,
            "textures": {"front": f"beatjap:block/{name}",
                         "edge": f"beatjap:block/{spec.id}_edge", "particle": "#edge"},
            "elements": [element],
        }


def write_json(path, data):
    contents = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if path.exists():
        previous = path.read_bytes()
        if b"\r\n" in previous:
            contents = contents.replace(b"\n", b"\r\n")
        if contents == previous:
            return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(contents)


def write_assets(paintings, tiles, models, icons):
    for category, images in (("painting", paintings), ("block", tiles), ("item", icons)):
        directory = ASSETS / "textures" / category
        directory.mkdir(parents=True, exist_ok=True)
        for name, image in images.items():
            image.save(directory / f"{name}.png")
    for name, model in models.items():
        write_json(ASSETS / f"models/block/{name}.json", model)
    for spec in BANNERS:
        variants = {}
        for facing, angle in FACING.items():
            for part in range(len(spec.text)):
                variant = {"model": f"beatjap:block/{spec.id}_{part}"}
                if angle:
                    variant["y"] = angle
                variants[f"facing={facing},part={part}"] = variant
        write_json(ASSETS / f"blockstates/{spec.id}.json", {"variants": variants})
        write_json(ASSETS / f"models/item/{spec.id}.json", {
            "parent": "minecraft:item/generated", "textures": {"layer0": f"beatjap:item/{spec.id}"},
        })
        write_json(ASSETS / f"items/{spec.id}.json", {
            "model": {"type": "minecraft:model", "model": f"beatjap:item/{spec.id}"},
        })


def write_metadata():
    tag_path = RESOURCES / "data/minecraft/tags/painting_variant/placeable.json"
    language_path = ROOT / "_lang_fragment.json"
    tag = json.loads(tag_path.read_text(encoding="utf-8"))
    languages = json.loads(language_path.read_text(encoding="utf-8")) if language_path.exists() else {}
    zh, en = (languages.setdefault(locale, {}) for locale in ("zh_cn", "en_us"))
    for spec in SLOGANS:
        asset_id = f"beatjap:{spec.id}"
        key = f"painting.beatjap.{spec.id}"
        width, height = spec.blocks
        write_json(RESOURCES / f"data/beatjap/painting_variant/{spec.id}.json", {
            "asset_id": asset_id,
            "author": {"color": "gray", "translate": f"{key}.author"},
            "height": height,
            "title": {"color": "yellow", "translate": f"{key}.title"},
            "width": width,
        })
        if asset_id not in tag["values"]:
            tag["values"].append(asset_id)
        zh[f"{key}.title"] = " ".join(spec.lines)
        en[f"{key}.title"] = spec.title
        zh[f"{key}.author"] = "RegionMemes 美術組"
        en[f"{key}.author"] = "RegionMemes Art Team"
    for spec in BANNERS:
        zh[f"block.beatjap.{spec.id}"] = spec.title
        en[f"block.beatjap.{spec.id}"] = spec.en_title
    write_json(tag_path, tag)
    write_json(language_path, languages)


def label(draw, position, value, size=17, color="#e9e4d5"):
    draw.text(position, value, font=ImageFont.load_default(size=size), fill=color)


def enlarged(canvas, sprite, position, scale=3):
    sprite = sprite.resize((sprite.width * scale, sprite.height * scale), NEAREST)
    canvas.paste(sprite, position, sprite if sprite.mode == "RGBA" else None)


def attach_banner(mesh, spec, models, left, bottom):
    for part in range(len(spec.text)):
        model = models[f"{spec.id}_{part}"]
        textures = {key: value.rsplit("/", 1)[-1] for key, value in model["textures"].items()}
        mesh.add(model["elements"][0], textures, (-BLOCK * (left + part + 1), bottom * BLOCK, -BLOCK))


def contact_sheet(paintings, cloths, models, icons, materials, mesh_type, renderer):
    canvas = Image.new("RGB", (1120, 947), "#222925")
    draw = ImageDraw.Draw(canvas)
    label(draw, (25, 16), "G1 / Wall slogans & cloth banners", 29)
    label(draw, (26, 59), "Wall surfaces / 3 x 3 blocks", 17, "#bbc4ba")
    for index, (key, name) in enumerate(((EARTH, "Rammed earth"), (LIME, "Limewash"),
                                         (BRICK, "Small blue bricks"), ("bricks", "Vanilla bricks"),
                                         ("stone_bricks", "Vanilla stone bricks"),
                                         ("spruce_planks", "Vanilla spruce"))):
        x = 26 + index * 182
        enlarged(canvas, repeat(materials[key], 3, 3), (x, 86), scale=2)
        label(draw, (x, 190), name, 15, "#bbc4ba")

    for index, spec in enumerate(SLOGANS):
        column, row = index % 2, index // 2
        x, y = 24 + column * 544, 222 + row * 104
        draw.rectangle((x, y, x + 527, y + 95), fill="#303934")
        label(draw, (x + 12, y + 8), spec.title, 16)
        columns, rows = spec.blocks
        label(draw, (x + 471, y + 9), f"{columns} x {rows}", 14, "#bbc4ba")
        sprite = paintings[spec.id]
        zoom = 2 if rows == 2 else 4
        enlarged(canvas, sprite, (x + 12, y + 28), zoom)

    for index, spec in enumerate(BANNERS):
        x, y = 24 + index * 544, 644
        draw.rectangle((x, y, x + 527, y + 278), fill="#303934")
        label(draw, (x + 12, y + 8), spec.en_title, 18)
        label(draw, (x + 12, y + 35), "3 x 3 repeat", 15, "#bbc4ba")
        enlarged(canvas, repeat(cloths[spec.id], 3, 3), (x + 12, y + 56), 2)
        label(draw, (x + 12, y + 159), "45° block model", 15, "#bbc4ba")
        label(draw, (x + 429, y + 159), "Inventory", 15, "#bbc4ba")
        mesh = mesh_type(materials, renderer)
        attach_banner(mesh, spec, models, 0, 0)
        sprite = mesh.render(135, 23, 3)
        canvas.paste(sprite, (x + 12, y + 180), sprite)
        enlarged(canvas, icons[spec.id], (x + 427, y + 183), 4)
    return canvas


def apply_painting(mesh, spec, painting, left, bottom):
    # Use the identical north-face UV orientation and light as the wall behind it.
    vertices = mesh.renderer["face_vertices"]
    for row in range(spec.blocks[1]):
        for column in range(spec.blocks[0]):
            x, y = -BLOCK * (left + column + 1), BLOCK * (bottom + spec.blocks[1] - row - 1)
            surface = vertices({"from": (x, y, -0.01), "to": (x + BLOCK, y + BLOCK, 0)})["north"]
            u, v = column * BLOCK, row * BLOCK
            tile = painting.crop((u, v, u + BLOCK, v + BLOCK)).convert("RGBA")
            mesh.surfaces.append((surface, tile, (0, 0, BLOCK, BLOCK), mesh.lighting["north"]))


def scene_preview(paintings, models, materials, skin, plaque, farm):
    renderer = farm["FORTIFICATION"]
    box = plaque["box"]
    vignettes = []
    for title, description, wall, trim, slogan, banner in (
        ("Rural training yard", "Rammed earth, spruce and stone bricks", EARTH, "spruce_planks",
         SLOGANS[0], BANNERS[0]),
        ("County street", "Blue brick, limewash and stone slabs", BRICK, "stone_bricks",
         SLOGANS[4], BANNERS[1]),
    ):
        mesh = plaque["PreviewMesh"](materials, renderer)
        cap_side, cap_top = (trim, None) if wall == EARTH else ("smooth_stone_slab_side", "smooth_stone")

        def block(column, row, depth, tile, top=None, slab=False):
            element = box((0, 0, 0), (BLOCK, 8 if slab else BLOCK, BLOCK), "side")
            if top:
                element["faces"]["up"]["texture"] = "#top"
            mesh.add(element, {"side": tile, "top": top}, (-BLOCK * (column + 1), BLOCK * row, BLOCK * depth))

        for column in range(10):
            for depth in (-3, -2, -1, 0):
                if wall == EARTH:
                    tile = "dirt" if 1 <= column <= 8 and depth > -3 else "grass_side"
                    block(column, -1, depth, tile, "grass_top" if tile == "grass_side" else None)
                else:
                    block(column, -1, depth, "stone" if depth == -3 else "cobblestone")
            for row, tile in enumerate(("stone_bricks", wall if wall == EARTH else LIME, wall)):
                block(column, row, 0, trim if column in (0, 9) else tile)
            block(column, 3, 0, cap_side, cap_top, slab=True)
        for depth in (1, 2):
            for row in range(3):
                block(9, row, depth, trim if row == 0 else wall)
            block(9, 3, depth, cap_side, cap_top, slab=True)

        apply_painting(mesh, slogan, paintings[slogan.id], 1, 2)
        attach_banner(mesh, banner, models, 3, 1)
        for direction, points, tile, uv in farm["player_mesh"](skin):
            direction = farm["DIRECTIONS"][farm["rotate"](farm["NORMALS"][direction], 0, 180)]
            turned = [farm["block_rotation"](point, 0, 180) for point in points]
            shifted = [(x * 0.9 - 29, y * 0.9, z * 0.9 - 28) for x, y, z in turned]
            mesh.surfaces.append((shifted, tile, uv, mesh.lighting[direction]))
        vignettes.append((title, description, mesh.render(158, 19, 4)))

    width = sum(sprite.width for _, _, sprite in vignettes) + 136
    height = max(sprite.height for _, _, sprite in vignettes) + 208
    canvas = Image.new("RGB", (width, height), "#222925")
    draw = ImageDraw.Draw(canvas)
    label(draw, (28, 18), "G1 / Wall and banner placement", 29)
    label(draw, (28, 57), "Minecraft 26.3 blocks and Steve at the same scale", 17, "#bbc4ba")
    x = 28
    for title, description, sprite in vignettes:
        draw.rectangle((x, 94, x + sprite.width + 24, height - 24), fill="#303934")
        label(draw, (x + 14, 104), title, 21)
        label(draw, (x + 14, 134), description, 16, "#bbc4ba")
        canvas.paste(sprite, (x + 12, 166), sprite)
        x += sprite.width + 56
    return canvas


def main(client_jar):
    plaque = run_path(str(TOOLS / "plaque_assets.py"))
    farm = run_path(str(TOOLS / "farm_wall_assets.py"))
    walls = {}
    for name in (EARTH, LIME, BRICK):
        with Image.open(ASSETS / f"textures/block/{name}.png") as source:
            if source.size != (BLOCK, BLOCK):
                raise ValueError(f"Expected 16×16 R1 texture: {name}")
            walls[name] = source.convert("RGB")
    paintings = {spec.id: wall_painting(spec, walls[spec.wall]) for spec in SLOGANS}
    cloths, tiles, models, icons = {}, {}, {}, {}
    for spec in BANNERS:
        cloth = banner_cloth(spec)
        cloths[spec.id] = cloth
        icons[spec.id] = banner_icon(spec)
        edge = Image.new("RGB", (BLOCK, BLOCK), spec.cloth[1])
        draw = ImageDraw.Draw(edge)
        draw.line((0, 0, 15, 0), fill=spec.cloth[2])
        draw.line((0, 15, 15, 15), fill=spec.cloth[0])
        tiles[f"{spec.id}_edge"] = edge
        for key, tile, model in banner_parts(spec, cloth, plaque["box"]):
            tiles[key] = tile
            models[key] = model

    materials = {name: tile.convert("RGBA") for name, tile in {**walls, **tiles}.items()}
    with ZipFile(client_jar) as jar:
        vanilla = farm["ClientAssets"](jar)
        for name in ("bricks", "stone_bricks", "spruce_planks", "smooth_stone", "smooth_stone_slab_side",
                     "stone", "cobblestone", "dirt"):
            materials[name] = vanilla.texture(f"block/{name}")
        skin = vanilla.texture("entity/player/wide/steve")
        tint = Image.new("RGBA", (BLOCK, BLOCK), "#91bd59")
        materials["grass_top"] = ImageChops.multiply(vanilla.texture("block/grass_block_top"), tint)
        grass_side = vanilla.texture("block/grass_block_side").copy()
        grass_side.alpha_composite(ImageChops.multiply(vanilla.texture("block/grass_block_side_overlay"), tint))
        materials["grass_side"] = grass_side

    sheet = contact_sheet(paintings, cloths, models, icons, materials, plaque["PreviewMesh"], farm["FORTIFICATION"])
    scene = scene_preview(paintings, models, materials, skin, plaque, farm)
    write_assets(paintings, tiles, models, icons)
    write_metadata()
    preview = ROOT / "_preview"
    preview.mkdir(exist_ok=True)
    sheet.save(preview / "gap_g1.png")
    scene.save(preview / "gap_g1_scene.png")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT,
                        help="Minecraft 26.3 client jar for preview materials and Steve")
    main(parser.parse_args().client_jar)
