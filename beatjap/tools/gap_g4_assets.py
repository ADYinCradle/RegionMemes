"""Generate the G4 sign assets and both previews with Python 3.10 and Pillow 12.

Each ID has four horizontal facings and a G3-style integer part property.
From the front, part 0 starts at the upper right. Parts run down each
column, then move left. Checkpoint parts 3 and 4 are its right and left feet.
"""

import io
import json
import random
from argparse import ArgumentParser
from dataclasses import dataclass
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageDraw


TOOLS = Path(__file__).resolve().parent
PLAQUES = run_path(str(TOOLS / "plaque_assets.py"))
WORKTREE = PLAQUES["WORKTREE"]
ASSETS = PLAQUES["ASSETS"]
VANILLA_JAR = PLAQUES["VANILLA_JAR"]
FACINGS = PLAQUES["FACINGS"]
box, face, put_json = (PLAQUES[name] for name in ("box", "face", "put_json"))
PreviewMesh = PLAQUES["PreviewMesh"]
text_at, paste_center = PLAQUES["text_at"], PLAQUES["paste_center"]
STAMP = run_path(str(TOOLS / "glyphs.py"))["stamp"]
NEAREST = Image.Resampling.NEAREST

# Paint, wear, highlight, nail, ink.
FINISHES = {
    "plaque": ("#e9e4d5", "#d8d1bf", "#f5f0df", "#605546", "#282820"),
    "warning": ("#efe6d4", "#ded3be", "#faf1dc", "#675448", "#9f342e"),
    "checkpoint": ("#ece7d4", "#dcd4bd", "#f7f0da", "#63523f", "#2a2922"),
    "notice": ("#e8dfc6", "#d5c8a7", "#f4ebd1", "#665840", "#2e2b22"),
    "boundary": ("#e1e1d4", "#cbccbe", "#f1eee0", "#5d574a", "#2a2d27"),
}
BOARD_WOOD = ("#84623e", "#735333", "#9b754a")
POST_WOOD = ("#715337", "#61452e", "#866343")
SCENE_TILES = (
    "stone_bricks", "bricks", "spruce_planks", "stripped_spruce_log",
    "stripped_spruce_log_top", "stone", "smooth_stone", "smooth_stone_slab_side",
    "dirt", "grass_block_top", "grass_block_side",
    "grass_block_side_overlay", "oak_door_top", "oak_door_bottom", "iron_bars",
    "crafting_table_front", "crafting_table_side", "crafting_table_top", "oak_planks",
)


@dataclass(frozen=True)
class SignSpec:
    id: str
    title: str
    style: str
    layout: str
    en_us: str

    @property
    def widths(self):
        return {
            "column": (14,),
            "pair": (13, 13),
            "tall_pair": (13, 13),
            "bar": (13, 16, 13),
        }[self.layout]

    @property
    def heights(self):
        if self.layout in ("column", "tall_pair"):
            return (13, 16, 13)
        if self.layout == "bar":
            return (12,)
        return (15, 15) if self.style == "plaque" else (11, 11)

    @property
    def texture_heights(self):
        return tuple(max(13, height) for height in self.heights)

    def cells(self):
        """Yield part, visible column, row, and at most one character."""
        row_count = len(self.heights)
        columns = tuple(reversed(range(len(self.widths))))
        for column in columns:
            for row in range(row_count):
                part = (len(columns) - 1 - column) * row_count + row
                yield part, column, row, self.title[part:part + 1]
        if self.layout == "bar":
            yield 3, 2, 1, ""
            yield 4, 0, 1, ""


def read_specs():
    specs = [
        SignSpec(path.stem, **json.loads(path.read_text(encoding="utf-8")))
        for path in sorted((TOOLS / "gap_g4_specs").glob("g4_*.json"))
    ]
    return sorted(specs, key=lambda sign: (tuple(FINISHES).index(sign.style), -len(sign.title)))


def wood_grain(palette, seed):
    base, dark, light = palette
    tile = Image.new("RGB", (16, 16), base)
    draw = ImageDraw.Draw(tile)
    rng = random.Random(seed)
    for x in range(16):
        y = rng.randrange(16)
        end = y + rng.choice((3, 5, 7, 9))
        for pixel in range(y, end):
            draw.point((x, pixel % 16), fill=dark if x % 3 else light)
    draw.line((1, 1, 1, 10), fill=light)
    draw.line((13, 6, 13, 13), fill=dark)
    return tile


def end_grain():
    tile = Image.new("RGB", (16, 16), POST_WOOD[0])
    draw = ImageDraw.Draw(tile)
    for inset, color in ((1, POST_WOOD[1]), (4, POST_WOOD[2]), (6, POST_WOOD[1])):
        draw.rectangle((inset, inset, 15 - inset, 15 - inset), outline=color)
    return tile


def paint_plate(spec):
    """Draw the continuous face before taking the one-glyph crops."""
    base, wear, highlight, nail, ink = FINISHES[spec.style]
    width, height = sum(spec.widths), sum(spec.texture_heights)
    image = Image.new("RGB", (width, height), base)
    draw = ImageDraw.Draw(image)
    rng = random.Random("g4 paint " + spec.id)
    for _ in range(width * height // 33):
        x, y = rng.randrange(1, width - 1), rng.randrange(2, height - 3)
        draw.line((x, y, x, min(y + rng.randrange(3), height - 3)),
                  fill=rng.choice((wear, highlight)))

    if spec.style == "notice":
        draw.line((0, 0, width - 1, 0, width - 1, height - 1, 0, height - 1, 0, 0),
                  fill=BOARD_WOOD[0])
        draw.polygon(((width - 4, height - 2), (width - 2, height - 4),
                      (width - 2, height - 2)), fill=wear)
        draw.point((width - 3, height - 2), fill=highlight)
    else:
        draw.line((0, height - 2, 0, 0, width - 1, 0), fill=highlight)
        draw.line((width - 1, 1, width - 1, height - 1, 0, height - 1), fill=wear)
        draw.point(((0, height - 1), (width - 1, height - 1)), fill=BOARD_WOOD[2])
    for x in (1, width - 2):
        for y in (2, height - 3):
            draw.point((x, y), fill=nail)

    for _, column, row, character in spec.cells():
        if character:
            x = sum(spec.widths[:column]) + (spec.widths[column] - 11) // 2
            y = sum(spec.texture_heights[:row]) + (spec.texture_heights[row] - 11) // 2
            STAMP(image, character, (x, y), ink)
    return image


def inventory_icon(spec):
    """Use the vanilla sign silhouette with a few pixels of implied lettering."""
    base, wear, highlight, nail, ink = FINISHES[spec.style]
    image = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(image)
    if spec.layout == "bar":
        left, top, right, bottom = 1, 3, 14, 9
    elif spec.layout == "column":
        left, top, right, bottom = 4, 1, 10, 14
    elif spec.style == "plaque":
        left, top, right, bottom = 3, 1, 12, 14
    else:
        left, top, right, bottom = 2, 2, 13, 11

    shadow, light_wood = POST_WOOD[1], POST_WOOD[2]
    if spec.style != "plaque":
        posts = (left + 2, right - 3) if spec.style in ("checkpoint", "notice") else (7,)
        for x in posts:
            draw.rectangle((x, bottom, x + 1, 14), fill=shadow)
            draw.line((x, bottom, x, 13), fill=light_wood)
    draw.rectangle((left, top, right, bottom), outline=shadow, fill=base)
    draw.line((left + 1, top + 1, right - 1, top + 1), fill=highlight)
    draw.line((right - 1, top + 2, right - 1, bottom - 1, left + 1, bottom - 1), fill=wear)
    draw.point((left + 1, top + 1), fill=nail)
    draw.point((right - 1, bottom - 1), fill=nail)

    marks = (
        ((2, 2), (3, 2), (3, 3), (2, 4), (3, 4)),
        ((2, 2), (3, 2), (2, 3), (2, 4), (3, 4)),
        ((2, 2), (3, 2), (2, 3), (3, 3), (3, 4)),
    )
    for part, column, row, character in spec.cells():
        if character:
            # The narrow sprites share a visual vocabulary with oak_sign.png.
            x = left + column * (4 if spec.layout == "bar" else 5)
            y = top + row * 4 - int(spec.style != "plaque" and row > 0)
            for dx, dy in marks[(ord(character) + part) % len(marks)]:
                draw.point((x + dx, y + dy), fill=ink)
    return image


def plate_bounds(spec, column, row):
    width = spec.widths[column]
    height = spec.heights[row]
    if len(spec.widths) == 1:
        x0 = (16 - width) // 2
    else:
        x0 = 16 - width if column == len(spec.widths) - 1 else 0
    y0 = 16 - height if row and row == len(spec.heights) - 1 else 0
    if spec.layout == "bar":
        y0 = 3
    return x0, y0, x0 + width, y0 + height


def join_parts(element, spec, column, row):
    x0, y0, _ = element["from"]
    x1, y1, _ = element["to"]
    surfaces = element["faces"]
    if x0 == 0 and column < len(spec.widths) - 1:
        surfaces.pop("west")
    if x1 == 16 and column:
        surfaces.pop("east")
    if y0 == 0 and row < len(spec.heights) - 1:
        surfaces.pop("down")
    if y1 == 16 and row:
        surfaces.pop("up")


def post_box(x0, x1, y0, y1, z0, z1):
    post = box((x0, y0, z0), (x1, y1, z1), "post")
    uv = (6, 6, 6 + x1 - x0, 6 + z1 - z0)
    post["faces"].update(up=face("end", uv), down=face("end", uv))
    return post


def posts(spec, column, row, bounds):
    x0, y0, x1, y1 = bounds
    if spec.style == "plaque":
        z0, z1 = 14, 16
    else:
        z0, z1 = 6, 10
        if row == len(spec.heights) - 1:
            y0 = 0

    if spec.style in ("checkpoint", "notice"):
        if column == 1 and spec.layout == "bar":
            return []
        x = (x0 + x1) // 2
        post = post_box(x - 2, x + 2, y0, y1, z0, z1)
        join_parts(post, spec, column, row)
        if spec.layout == "bar":
            post["faces"].pop("down")
        return [post]

    left, right = (6, 10) if len(spec.widths) == 1 else ((0, 2) if column == 0 else (14, 16))
    post = post_box(left, right, y0, y1, z0, z1)
    join_parts(post, spec, column, row)
    return [post]


def part_model(spec, part, column, row):
    textures = {
        "wood": "beatjap:block/g4_board_edge",
        "post": "beatjap:block/g4_post",
        "end": "beatjap:block/g4_post_end",
        "particle": "#wood",
    }
    if row == len(spec.heights):
        x0, _, x1, _ = plate_bounds(spec, column, 0)
        x = (x0 + x1) // 2
        post = post_box(x - 2, x + 2, 0, 16, 6, 10)
        post["faces"].pop("up")
        elements = [post]
        textures["particle"] = "#post"
    else:
        bounds = plate_bounds(spec, column, row)
        x0, y0, x1, y1 = bounds
        z = 12 if spec.style == "plaque" else 4
        textures["front"] = f"beatjap:block/{spec.id}_{part}"
        board = box((x0, y0, z), (x1, y1, z + 2), "wood")
        board["faces"]["north"] = face("front", (0, 0, x1 - x0, spec.texture_heights[row]))
        join_parts(board, spec, column, row)
        elements = [board, *posts(spec, column, row, bounds)]
    return {"parent": "minecraft:block/block", "ambientocclusion": False,
            "textures": textures, "elements": elements}


def build(specifications):
    tiles = {
        "g4_board_edge": wood_grain(BOARD_WOOD, 404),
        "g4_post": wood_grain(POST_WOOD, 419),
        "g4_post_end": end_grain(),
    }
    models, icons = {}, {}
    for spec in specifications:
        plate = paint_plate(spec)
        icons[spec.id] = inventory_icon(spec)
        for part, column, row, _ in spec.cells():
            key = f"{spec.id}_{part}"
            models[key] = part_model(spec, part, column, row)
            if row < len(spec.heights):
                x, y = sum(spec.widths[:column]), sum(spec.texture_heights[:row])
                width, height = spec.widths[column], spec.texture_heights[row]
                tile = Image.new("RGB", (16, 16), FINISHES[spec.style][0])
                tile.paste(plate.crop((x, y, x + width, y + height)), (0, 0))
                tiles[key] = tile
    return tiles, models, icons


def write_assets(specifications, tiles, models, icons):
    for directory, images in (("block", tiles), ("item", icons)):
        folder = ASSETS / "textures" / directory
        folder.mkdir(parents=True, exist_ok=True)
        for name, image in images.items():
            image.save(folder / f"{name}.png")
    for key, model in models.items():
        put_json(ASSETS / "models/block" / f"{key}.json", model)

    for spec in specifications:
        path = spec.id + ".json"
        variants = {}
        for facing, angle in FACINGS.items():
            for part, _, _, _ in spec.cells():
                variant = {"model": f"beatjap:block/{spec.id}_{part}"}
                if angle:
                    variant["y"] = angle
                variants[f"facing={facing},part={part}"] = variant
        put_json(ASSETS / "blockstates" / path, {"variants": variants})
        put_json(ASSETS / "models/item" / path, {
            "parent": "minecraft:item/generated", "textures": {"layer0": f"beatjap:item/{spec.id}"},
        })
        put_json(ASSETS / "items" / path, {
            "model": {"type": "minecraft:model", "model": f"beatjap:item/{spec.id}"},
        })

    put_json(WORKTREE / "_lang_fragment.json", {
        "zh_cn": {f"block.beatjap.{spec.id}": spec.title for spec in specifications},
        "en_us": {f"block.beatjap.{spec.id}": spec.en_us for spec in specifications},
    })


def vanilla_art(path):
    def read_texture(archive, name):
        with Image.open(io.BytesIO(archive.read(f"assets/minecraft/textures/{name}.png"))) as source:
            return source.convert("RGBA")

    with ZipFile(path) as archive:
        tiles = {name: read_texture(archive, f"block/{name}") for name in SCENE_TILES}
        skin = read_texture(archive, "entity/player/wide/steve")
    tint = Image.new("RGBA", (16, 16), (145, 189, 89, 255))
    for name in ("grass_block_top", "grass_block_side_overlay"):
        tiles[name] = ImageChops.multiply(tiles[name], tint)
    tiles["grass_block_side"].alpha_composite(tiles["grass_block_side_overlay"])
    return tiles, skin


def add_sign(mesh, spec, models, column=0, ground=0, z=0):
    row_count = len(spec.heights) + int(spec.layout == "bar")
    for part, x, y, _ in spec.cells():
        model = models[f"{spec.id}_{part}"]
        materials = {key: value.rsplit("/", 1)[-1] for key, value in model["textures"].items()}
        depth = z - 16 if spec.style == "plaque" else z
        offset = (-16 * (column + x + 1), ground + 16 * (row_count - 1 - y), depth)
        for element in model["elements"]:
            mesh.add(element, materials, offset)


def repeats(mesh, background):
    front = mesh.render(180, 0, 1.38)
    step_x, step_y = front.width + 8, front.height + 8
    wall = Image.new("RGBA", (step_x * 3, step_y * 3))
    tile = background.resize((24, 24), NEAREST)
    for y in range(0, wall.height, 24):
        for x in range(0, wall.width, 24):
            wall.paste(tile, (x, y))
    for row in range(3):
        for column in range(3):
            wall.alpha_composite(front, (4 + step_x * column, 4 + step_y * row))
    return wall


def contact_sheet(specifications, tiles, models, icons, renderer):
    cell_w, cell_h = 353, 257
    sheet = Image.new("RGB", (4 * cell_w + 44, 2 * cell_h + 97), "#252923")
    draw = ImageDraw.Draw(sheet)
    text_at(draw, (22, 14), "Beatjap / G4 Occupation Signs", 28, "#f3ead6")
    text_at(draw, (24, 53), "3 x 3 repeats   /   45-degree block views   /   16 x 16 inventory sprites",
            15, "#c3c8b6")
    for index, spec in enumerate(specifications):
        x, y = 22 + index % 4 * cell_w, 79 + index // 4 * cell_h
        draw.rectangle((x, y, x + cell_w - 12, y + cell_h - 12), fill="#343b32", outline="#596254")
        text_at(draw, (x + 12, y + 10), spec.en_us, 18, "#f3ead6")
        mesh = PreviewMesh(tiles, renderer)
        add_sign(mesh, spec, models)
        material = tiles["spruce_planks" if spec.style == "plaque" else "stone_bricks"]
        repeat = repeats(mesh, material)
        paste_center(sheet, repeat, (x + 8, y + 40, x + 221, y + 240))

        angled = mesh.render(135, 18, 3.25)
        paste_center(sheet, angled, (x + 224, y + 39, x + 337, y + 181))
        draw.rectangle((x + 256, y + 190, x + 305, y + 239), fill="#252923", outline="#596254")
        icon = icons[spec.id].resize((48, 48), NEAREST)
        paste_center(sheet, icon, (x + 256, y + 190, x + 306, y + 240))
    return sheet


def example_scene(specifications, tiles, models, skin, renderer):
    mesh = PreviewMesh(tiles, renderer)
    fit_cuboid = PLAQUES["fit_cuboid"]

    def place(column, row, depth, texture, bounds=((0, 0, 0), (16, 16, 16)), **surfaces):
        offset = (-16 * (column + 1), 16 * row, depth)
        mesh.add(fit_cuboid(*bounds, texture, **surfaces), mesh.tiles_by_name, offset)

    for column in range(13):
        for depth in range(-64, 33, 16):
            base = ((0, 7, 0), (16, 16, 16))
            if column in (0, 11, 12) and depth < 16:
                place(column, -1, depth, "grass_block_side", base, up="grass_block_top", down="dirt")
            else:
                ground = "smooth_stone" if depth == -16 and 1 <= column <= 5 else "stone"
                place(column, -1, depth, ground, base)

    for column in range(6):
        for row in range(3):
            if column in (0, 5):
                place(column, row, 0, "stripped_spruce_log", up="stripped_spruce_log_top")
            elif column == 3 and row < 2:
                door = f"oak_door_{'bottom' if row == 0 else 'top'}"
                place(column, row, 3, door, ((0, 0, 0), (16, 16, 3)))
                place(column, row, 15, "spruce_planks", ((0, 0, 0), (16, 16, 1)))
            elif column == 4 and row == 1:
                place(column, row, 3, "iron_bars", ((0, 0, 0), (16, 16, 1)))
                place(column, row, 15, "spruce_planks", ((0, 0, 0), (16, 16, 1)))
            else:
                place(column, row, 0, "stone_bricks" if row == 0 else "bricks")
        place(column, 3, -3, "smooth_stone_slab_side", ((0, 0, 0), (16, 5, 16)),
              up="smooth_stone", down="smooth_stone")
        place(column, 3, 13, "smooth_stone_slab_side", ((0, 0, 0), (16, 5, 16)),
              up="smooth_stone", down="smooth_stone")

    for column in range(8, 13):
        for row in range(2):
            place(column, row, 19, "stone_bricks")
        place(column, 2, 19, "smooth_stone_slab_side", ((0, 0, 0), (16, 5, 16)),
              up="smooth_stone", down="smooth_stone")
    place(0, 0, -56, "crafting_table_side", north="crafting_table_front",
          up="crafting_table_top", down="oak_planks")

    by_id = {spec.id: spec for spec in specifications}
    for name, column, ground, depth in (
        ("g4_peace_maintenance", 0, 7, 0),
        ("g4_guard_unit", 5, 5, 0),
        ("g4_checkpoint", 8, 0, -3),
        ("g4_no_entry", 10, 0, -46),
    ):
        add_sign(mesh, by_id[name], models, column, ground, depth)
    PLAQUES["add_steve"](mesh, skin)

    sprite = mesh.render(154, 19, 5.0)
    scene = Image.new("RGB", (sprite.width + 48, sprite.height + 117), "#353b32")
    draw = ImageDraw.Draw(scene)
    text_at(draw, (24, 15), "Beatjap / G4 Checkpoint", 29, "#f3ead6")
    text_at(draw, (26, 54), "Wall plaques and freestanding signs beside vanilla blocks and Steve",
            16, "#c3c8b6")
    scene.paste(sprite, (24, 87), sprite)
    return scene


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--vanilla-jar", type=Path, default=VANILLA_JAR,
                        help="Minecraft 26.3 client jar used for preview materials and Steve")
    args = parser.parse_args()

    specifications = read_specs()
    tiles, models, icons = build(specifications)
    vanilla, skin = vanilla_art(args.vanilla_jar)
    renderer = run_path(str(TOOLS / "fortification_assets.py"))
    preview_tiles = {**vanilla, **{name: tile.convert("RGBA") for name, tile in tiles.items()}}
    contact = contact_sheet(specifications, preview_tiles, models, icons, renderer)
    scene = example_scene(specifications, preview_tiles, models, skin, renderer)
    write_assets(specifications, tiles, models, icons)
    preview = WORKTREE / "_preview"
    preview.mkdir(parents=True, exist_ok=True)
    contact.save(preview / "gap_g4.png")
    scene.save(preview / "gap_g4_scene.png")


if __name__ == "__main__":
    main()
