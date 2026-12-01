"""Regenerate the six Humor V3 block assets and their Minecraft 26.3 preview.

Run with python -I region-meme/tools/humor_v3_blocks.py. Use --jar if the
26.3 client jar is outside the NeoForm artifact cache.
"""

from argparse import ArgumentParser
from bisect import bisect_right
from json import loads
from pathlib import Path
from random import Random
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "region-meme/common/src/main/resources/assets/regional_memes"
JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
PREVIEW = ROOT / "_preview/humor_v3_blocks.png"
NS = "regional_memes"
BLOCK = f"{NS}:block"
VANILLA = "minecraft"
STONE = "cracked_stone_brick_wall_block"
PLANK = "cracked_plank_wall_block"
GRAFFITI = "fake_id_graffiti"
GRAFFITI_TEXT = "办证 刻章 1XXXXXXXXXX"
LEAVES = "mango_leaves"
FRUIT_LEAVES = "mango_fruit_leaves"
POT = "pottery_jar"
NAMES = {
    STONE: ("开裂的石砖", "Fissured Stone Bricks"),
    PLANK: ("开裂的木板", "Split Oak Planks"),
    GRAFFITI: ("办证刻章喷字", "Permit and Seal Graffiti"),
    LEAVES: ("芒果树叶", "Mango Leaves"),
    FRUIT_LEAVES: ("挂果的芒果树叶", "Fruiting Mango Leaves"),
    POT: ("陶罐", "Pottery Jar"),
}
SIDES = ("north", "east", "south", "west")
WORLD_ANGLES = (33, 135, 0)
SCENE_ANGLES = (32, 148, 0)

# Two glyphs fit in each 16-pixel wall tile. The lettering is drawn at native
# resolution, with separate strokes for the simplified Chinese characters.
GLYPHS = {
    "办": (
        "...#...", "...#...", ".####..", "...##..", ".#.##.#",
        ".#..#.#", "#.#.#..", "..#.#..", ".#..#..", "#..##..",
    ),
    "证": (
        "#......", ".#.####", ".....#.", "##...#.", ".#...##",
        ".#...#.", ".#.#.#.", ".#.#.#.", ".###.#.", "...####",
    ),
    "刻": (
        "..#...#", ".####.#", "..#...#", ".##..##", "...#.##",
        "..#..##", ".#.#..#", "#...#.#", "......#", ".....##",
    ),
    "章": (
        "...#...", ".#####.", "..#.#..", "#######", ".#...#.",
        ".#####.", ".#...#.", ".#####.", "#######", "...#...",
    ),
    "1": (".#.", "##.", ".#.", ".#.", "###"),
    "X": ("#.#", "#.#", ".#.", "#.#", "#.#"),
}


def texture(name, tile):
    if tile.size != (16, 16):
        raise ValueError(f"{name} must be 16×16")
    path = ASSETS / f"textures/block/{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    tile.save(path)


def block(name, model, put, *, item_model=None, wall_mounted=False):
    location = f"{BLOCK}/{name}"
    variants = {"": {"model": location}}
    if wall_mounted:
        variants = {
            f"facing={direction}": {"model": location, **({"y": angle} if angle else {})}
            for direction, angle in zip(SIDES, (0, 90, 180, 270))
        }
    for path, contents in (
        (f"blockstates/{name}", {"variants": variants}),
        (f"models/block/{name}", model),
        (f"models/item/{name}", {"parent": location, **(item_model or {})}),
        (f"items/{name}", {"model": {"type": "minecraft:model", "model": f"{NS}:item/{name}"}}),
    ):
        put(ASSETS / f"{path}.json", contents)


def cube(name, end=None):
    side = f"{BLOCK}/{name}"
    if end:
        return {"parent": "minecraft:block/cube_column", "textures": {"end": end, "side": side}}
    return {"parent": "minecraft:block/cube_all", "textures": {"all": side}}


def crack(tile, main, branch, chips, colors):
    core, shadow, lip = colors
    tile = tile.copy()
    draw = ImageDraw.Draw(tile)
    draw.line([(x + 1, y) for x, y in main[1:-1]], fill=lip)
    draw.line(branch, fill=shadow)
    draw.line(main, fill=core)
    draw.point(chips, fill=shadow)
    return tile


def cracked_walls(assets, put):
    stone = crack(
        assets.texture(VANILLA, "block/stone_bricks"),
        [(2, 0), (4, 2), (4, 4), (7, 5), (6, 7), (9, 8), (10, 10),
         (10, 12), (13, 13), (14, 15)],
        [(10, 11), (8, 11), (7, 13), (5, 13)],
        [(5, 4), (7, 6), (9, 9), (11, 12), (13, 14)],
        ("#4c4847", "#6a6563", "#9c9895"),
    )
    wood = crack(
        assets.texture(VANILLA, "block/oak_planks"),
        [(12, 0), (10, 2), (11, 3), (9, 5), (9, 7), (7, 8), (7, 10),
         (4, 12), (5, 13), (3, 15)],
        [(9, 6), (11, 6), (13, 7), (14, 7)],
        [(10, 4), (8, 7), (8, 9), (5, 12), (2, 15)],
        ("#594025", "#795632", "#ceaa72"),
    )
    for name, tile, vanilla in ((STONE, stone, "stone_bricks"), (PLANK, wood, "oak_planks")):
        texture(name, tile)
        block(name, cube(name, f"minecraft:block/{vanilla}"), put)


def ink_tile(text, *, left, top, advance, seed):
    rng = Random(seed)
    tile = Image.new("RGBA", (16, 16))
    ink = ("#9b392e", "#9b392e", "#903328", "#a84336")
    for i, glyph in enumerate(text):
        for y, row in enumerate(GLYPHS[glyph], top):
            for x, pixel in enumerate(row, left + i * advance):
                if pixel == "#":
                    tile.putpixel((x, y), (*bytes.fromhex(rng.choice(ink)[1:]), 255))
    return tile


def decal_piece(key, left, top, width, height, uv):
    # North faces read from positive to negative X. Leave the wall-facing
    # surface and edges off the mesh, so only the ink itself renders.
    return {
        "from": (16 - left - width, top - height, 15.9375),
        "to": (16 - left, top, 16),
        "shade": False,
        "faces": {"north": {"texture": f"#{key}", "uv": uv}},
    }


def graffiti_icon(stone, title):
    tile = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(tile)
    draw.polygon(((2, 1), (13, 1), (15, 3), (15, 12), (12, 15),
                  (2, 15), (0, 13), (0, 3)), fill="#53504d")
    tile.paste(stone.crop((0, 0, 14, 12)), (1, 2))
    draw.point(((1, 2), (14, 2), (1, 13), (14, 13)), fill="#6a6460")
    tile.alpha_composite(ink_tile(title, left=1, top=2, advance=7, seed=314))
    return tile


def graffiti(assets, put):
    left_word, right_word, number = GRAFFITI_TEXT.split()
    for key, text, left, top, advance, seed in (
        ("left", left_word, 0, 1, 8, 310),
        ("right", right_word, 1, 1, 8, 311),
        ("digits", number[:4], 0, 0, 4, 312),
        ("xs", number[4:8], 0, 0, 4, 313),
    ):
        texture(f"{GRAFFITI}_{key}", ink_tile(text, left=left, top=top, advance=advance, seed=seed))

    elements = [
        decal_piece("left", 0, 15.5, 16, 11, (0, 0, 16, 11)),
        decal_piece("right", 16, 15.5, 16, 11, (0, 0, 16, 11)),
        decal_piece("digits", 1.5, 4.5, 10.75, 3.75, (0, 0, 16, 5)),
        decal_piece("xs", 12.25, 4.5, 10.75, 3.75, (0, 0, 16, 5)),
        decal_piece("xs", 23, 4.5, 8.0625, 3.75, (0, 0, 12, 5)),
    ]
    textures = {key: f"{BLOCK}/{GRAFFITI}_{key}" for key in ("left", "right", "digits", "xs")}
    textures["particle"] = "minecraft:block/stone_bricks"
    model = {"parent": "minecraft:block/block", "ambientocclusion": False,
             "gui_light": "front", "textures": textures, "elements": elements}
    stone = assets.texture(VANILLA, "block/stone_bricks")
    texture(f"{GRAFFITI}_icon", graffiti_icon(stone, left_word))
    block(GRAFFITI, model, put, wall_mounted=True, item_model={
        "parent": "minecraft:item/generated", "textures": {"layer0": f"{BLOCK}/{GRAFFITI}_icon"},
    })


def mango_foliage(assets, put):
    source = assets.texture(VANILLA, "block/jungle_leaves")
    leaves = Image.new("RGBA", (16, 16))
    palette = ("243922", "324b27", "3c572c", "496632", "60773a")
    leaves.putdata([
        (*bytes.fromhex(palette[bisect_right((125, 145, 175, 202), red)]), alpha)
        for red, _, _, alpha in source.get_flattened_data()
    ])
    fruiting = leaves.copy()
    draw = ImageDraw.Draw(fruiting)
    draw.line(((4, 1), (3, 3)), fill="#65763a")
    draw.line(((12, 4), (12, 6)), fill="#7e7f42")
    draw.line(((7, 10), (8, 11)), fill="#738443")
    colors = {"g": "#869642", "o": "#b3af51", "l": "#d7bd56",
              "h": "#ebce70", "m": "#a5873b", "s": "#687c36"}
    for x, y, rows in (
        (1, 3, (".go..", "golh.", "gohls", "solms", ".mlm.", "..m..")),
        (10, 6, (".og.", "olmg", "lhms", "lmm.", ".m..")),
        (7, 11, (".go.", "golg", ".omg", "..s.")),
    ):
        for dy, row in enumerate(rows):
            for dx, pixel in enumerate(row):
                if pixel != ".":
                    draw.point((x + dx, y + dy), fill=colors[pixel])

    for name, tile, ends in ((LEAVES, leaves, None), (FRUIT_LEAVES, fruiting, f"{BLOCK}/{LEAVES}")):
        texture(name, tile)
        put(ASSETS / f"textures/block/{name}.png.mcmeta", {"texture": {"mipmap_strategy": "dark_cutout"}})
        block(name, cube(name, ends), put)


def clay_tiles():
    body = Image.new("RGB", (16, 16), "#866757")
    draw = ImageDraw.Draw(body)
    draw.rectangle((0, 0, 15, 3), fill="#7b5d4c")
    draw.line((0, 2, 15, 2), fill="#a6846b")
    draw.line((0, 4, 15, 4), fill="#9d7a63")
    draw.line((0, 5, 15, 5), fill="#694d41")
    draw.rectangle((2, 7, 3, 12), fill="#765748")
    draw.rectangle((13, 8, 14, 13), fill="#73574b")
    draw.rectangle((4, 7, 10, 7), fill="#977461")
    draw.rectangle((5, 10, 10, 11), fill="#8f6e5b")
    draw.line((3, 12, 12, 12), fill="#a07b63")
    draw.line((2, 13, 13, 13), fill="#694e42")
    draw.rectangle((0, 14, 15, 15), fill="#6e5446")
    draw.line((5, 14, 10, 14), fill="#896952")
    draw.rectangle((0, 0, 4, 0), fill="#55423a")

    top = Image.new("RGB", (16, 16), "#8b6b59")
    draw = ImageDraw.Draw(top)
    draw.rectangle((3, 3, 12, 12), fill="#a17e65")
    draw.rectangle((4, 4, 11, 11), fill="#ad8a70")
    draw.line((5, 5, 10, 5), fill="#c49c7d")
    draw.line((5, 6, 5, 10), fill="#b89577")
    draw.line((6, 10, 10, 10), fill="#97745e")
    draw.rectangle((6, 6, 9, 9), fill="#41342d")
    draw.rectangle((7, 7, 9, 9), fill="#302821")
    return body, top


def clay_box(lo, hi, directions=(*SIDES, "up", "down"), *, inside=None):
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    faces = {}
    for side in directions:
        if side in ("up", "down"):
            faces[side] = {"texture": "#top" if side == "up" else "#body",
                           "uv": (x0, z0, x1, z1)}
        elif side == inside:
            faces[side] = {"texture": "#body", "uv": (0, 0, 4, 1)}
        else:
            low, high = (x0, x1) if side in ("north", "south") else (z0, z1)
            faces[side] = {"texture": "#body", "uv": (low, 16 - y1, high, 16 - y0)}
    if y0 == 0:
        faces["down"]["cullface"] = "down"
    return {"from": lo, "to": hi, "faces": faces}


def pottery(put, fit_inventory):
    body, top = clay_tiles()
    texture(POT, body)
    texture(f"{POT}_top", top)
    elements = [
        clay_box((4, 0, 4), (12, 2, 12)),
        clay_box((2, 2, 2), (14, 10, 14)),
        clay_box((3, 10, 3), (13, 12, 13)),
        clay_box((5, 12, 5), (11, 14, 6), ("north", "south", "east", "west", "up"), inside="south"),
        clay_box((5, 12, 10), (11, 14, 11), ("north", "south", "east", "west", "up"), inside="north"),
        clay_box((5, 12, 6), (6, 14, 10), ("east", "west", "up"), inside="east"),
        clay_box((10, 12, 6), (11, 14, 10), ("east", "west", "up"), inside="west"),
    ]
    model = {"parent": "minecraft:block/block", "textures": {
        "body": f"{BLOCK}/{POT}", "top": f"{BLOCK}/{POT}_top", "particle": "#body",
    }, "elements": elements}
    block(POT, model, put, item_model={"display": {"gui": fit_inventory(elements, (32, 135, 0))}})


def language(put):
    put(ROOT / "_lang_fragment.json", {
        locale: {f"block.{NS}.{name}": labels[index] for name, labels in NAMES.items()}
        for index, locale in enumerate(("zh_cn", "en_us"))
    })


def at(x, z, y=0):
    return (16 * x, 16 * y, 16 * z)


def sample_faces(assets, name):
    faces = assets.faces(NS, f"block/{name}")
    if name == GRAFFITI:
        for x in (-1, 0):
            faces += assets.faces(VANILLA, "block/stone_bricks", at(x, 1))
    return faces


def courtyard(assets, helper, size):
    faces = helper["grass"](assets, 9)

    def place(name, x, z, y=0, *, namespace=VANILLA):
        faces.extend(assets.faces(namespace, f"block/{name}", at(x, z, y)))

    # A stone plinth and oak course under a spruce cap. The graffiti starts
    # in cell 5 and spans cell 4, on the north side of both support blocks.
    for x in range(4, 9):
        place(STONE if x == 7 else "stone_bricks", x, 6, namespace=NS if x == 7 else VANILLA)
        place("stone_bricks", x, 6, 1)
        place(PLANK if x == 7 else "oak_planks", x, 6, 2, namespace=NS if x == 7 else VANILLA)
        place("spruce_slab", x, 6, 3)
    place(GRAFFITI, 5, 5, 1, namespace=NS)
    place("crafting_table", 8, 5)

    for x, z in ((4, 0), (4, 1), (3, 1), (4, 2), (3, 2), (4, 3), (4, 4), (5, 4), (5, 5)):
        for points, tile in assets.faces(VANILLA, "block/coarse_dirt", at(x, z, -.997)):
            if all(y > 0 for _, y, _ in points):
                faces.append((points, tile))

    for y in range(4):
        place("jungle_log", 2, 6, y)
    canopy = (
        (3, ((1, 5), (2, 4), (2, 6), (3, 5))),
        (4, ((0, 5), (1, 4), (1, 5), (1, 6), (2, 3), (2, 4), (2, 5), (2, 6),
             (2, 7), (3, 4), (3, 5), (3, 6), (4, 5))),
        (5, ((1, 5), (1, 6), (2, 4), (2, 5), (2, 6), (3, 5))),
    )
    fruiting = {(1, 5, 3), (2, 4, 3), (0, 5, 4), (2, 3, 4), (3, 4, 4)}
    for y, cells in canopy:
        for x, z in cells:
            name = FRUIT_LEAVES if (x, z, y) in fruiting else LEAVES
            place(name, x, z + 1, y, namespace=NS)

    place(POT, 5.3, 3.4, namespace=NS)
    faces.extend(helper["steve"](assets, at(3.85, 3.15)))
    return fitted(faces, helper, size, SCENE_ANGLES, padding=(82, 48))


def fitted(faces, helper, size, angles, padding):
    faces = helper["visible_faces"](faces, angles)
    cx, cy, w, h = helper["bounds"](faces)
    scale = min((size[0] - padding[0]) / w, (size[1] - padding[1]) / h)
    return helper["render"](faces, size, scale, (cx, cy))


def inventory(assets, helper, name):
    path = f"item/{name}"
    item = loads(assets.read(NS, f"models/{path}.json"))
    if item["parent"] == "minecraft:item/generated":
        namespace, texture_path = helper["qualify"](NS, item["textures"]["layer0"])
        return assets.texture(namespace, texture_path)
    gui = assets.model(NS, path)["display"]["gui"]
    scale = gui["scale"][0]
    tx, ty, _ = gui["translation"]
    faces = helper["visible_faces"](assets.faces(NS, path), gui["rotation"])
    return helper["render"](faces, (16, 16), scale, (-tx / scale, ty / scale))


def preview(assets, helper):
    font_dir = Path("C:/Windows/Fonts")
    title = ImageFont.truetype(str(font_dir / "msyhbd.ttc"), 45)
    heading = ImageFont.truetype(str(font_dir / "msyhbd.ttc"), 26)
    label = ImageFont.truetype(str(font_dir / "msyh.ttc"), 17)
    sheet = Image.new("RGBA", (1272, 1490), "#f3efe6")
    draw = ImageDraw.Draw(sheet)
    ink, muted = "#282e26", "#5a6454"
    draw.text((38, 23), "地域黑第三轮 · 方块", fill=ink, font=title)
    draw.text((40, 88), "RegionMemes  /  Minecraft 26.3", fill=muted, font=label)
    draw.text((1233, 88), "45° 方块预览 · 16×16 物品栏图标", fill=muted, font=label, anchor="ra")

    for i, (name, (zh, _)) in enumerate(NAMES.items()):
        x, y = 38 + (i % 3) * 404, 129 + (i // 3) * 281
        draw.rounded_rectangle((x, y, x + 388, y + 265), radius=14, fill="#fbf9f2", outline="#dbd7ca")
        draw.text((x + 19, y + 15), zh, fill=ink, font=heading)
        draw.line((x + 19, y + 56, x + 369, y + 56), fill="#e2ded1")
        faces = sample_faces(assets, name)
        height = 142 if name == GRAFFITI else 199
        sample = fitted(faces, helper, (255, height), WORLD_ANGLES, padding=(28, 14))
        sheet.alpha_composite(sample, (x + 8, y + 58))
        if name == GRAFFITI:
            front = fitted(faces, helper, (255, 52), (0, 180, 0), padding=(8, 2))
            sheet.alpha_composite(front, (x + 8, y + 204))

        sx, sy = x + 280, y + 112
        draw.rectangle((sx, sy, sx + 85, sy + 85), fill="#8b8b8b")
        draw.line((sx, sy + 83, sx, sy, sx + 84, sy), width=3, fill="#444444")
        draw.line((sx + 2, sy + 85, sx + 85, sy + 85, sx + 85, sy + 1), width=3, fill="#dedede")
        icon = inventory(assets, helper, name).resize((80, 80), Image.Resampling.NEAREST)
        sheet.alpha_composite(icon, (sx + 3, sy + 3))

    draw.text((40, 705), "村居小院", fill=ink, font=heading)
    draw.rounded_rectangle((38, 753, 1234, 1451), radius=15, fill="#dfe9df")
    sheet.alpha_composite(courtyard(assets, helper, (1196, 697)), (38, 753))
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(PREVIEW)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--jar", type=Path, default=JAR)
    args = parser.parse_args()
    helper = run_path(str(Path(__file__).with_name("joke_blocks_overview.py")))
    put = helper["COMMON"]["write_json"]
    fit_inventory = helper["COMMON"]["fit_inventory"]
    with ZipFile(args.jar) as jar:
        assets = helper["Assets"](jar)
        cracked_walls(assets, put)
        graffiti(assets, put)
        mango_foliage(assets, put)
        pottery(put, fit_inventory)
        language(put)
        preview(assets, helper)
    print(f"Generated {len(NAMES)} blocks and {PREVIEW.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
