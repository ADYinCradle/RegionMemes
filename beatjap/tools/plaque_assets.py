"""Generate G3 plaques, notice boards, their inventory sprites, and previews.

Use one JSON spec per block ID in plaque_specs/. Each part occupies one
block, carries at most one glyph, and has four horizontal facings. Seen from
the front, part 0 is at the upper right; increment down each column and
then move left. Plaques use one row and notice boards use two.
"""

import io
import json
import math
import random
from argparse import ArgumentParser
from dataclasses import dataclass
from functools import partial
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageDraw, ImageFont


TOOLS = Path(__file__).resolve().parent
WORKTREE = TOOLS.parents[1]
ASSETS = TOOLS.parent / "src/main/resources/assets/beatjap"
VANILLA_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
NEAREST = Image.Resampling.NEAREST
GLYPHS = run_path(str(TOOLS / "glyphs.py"))
stamp = GLYPHS["stamp"]
glyph_mask = GLYPHS["mask"]

# base, shadow grain, light grain, rim, upper bevel, ink
FINISHES = {
    "lacquer": ("#29271f", "#23201a", "#343026", "#171611", "#ac844a", "#e6be69"),
    "honey": ("#a97543", "#976537", "#ba8752", "#493320", "#cf9b60", "#39251a"),
    "walnut": ("#946747", "#83593e", "#a6754e", "#463126", "#ba895e", "#2b201b"),
}
# base, scuff, edge, crease
PAPERS = {
    "official": ("#e4c990", "#eed7a3", "#987549", "#c5a06c"),
    "wanted": ("#d8b579", "#e6c992", "#936741", "#bc915c"),
    "donations": ("#dfc99c", "#e9d7ae", "#91714c", "#c4a77d"),
}
FACINGS = {"north": 0, "east": 90, "south": 180, "west": 270}
PALETTE_ORDER = tuple(FINISHES) + tuple(PAPERS)


@dataclass(frozen=True)
class PlaqueSpec:
    id: str
    title: str
    style: str
    zh_cn: str
    en_us: str

    @property
    def notice(self):
        return self.style in PAPERS

    @property
    def rows(self):
        return 2 if self.notice else 1

    @property
    def columns(self):
        return (len(self.title) + self.rows - 1) // self.rows

    def cells(self):
        for part in range(self.rows * self.columns):
            column, row = divmod(part, self.rows)
            yield part, self.columns - column - 1, row, self.title[part:part + 1]


def specs():
    result = [
        PlaqueSpec(path.stem, **json.loads(path.read_text(encoding="utf-8")))
        for path in sorted((TOOLS / "plaque_specs").glob("g3_*.json"))
    ]
    return sorted(result, key=lambda spec: PALETTE_ORDER.index(spec.style))


def put_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def grain(size, palette, seed):
    """Broken, horizontal grain in three flat shades."""
    base, dark, light = palette
    image = Image.new("RGB", size, base)
    draw = ImageDraw.Draw(image)
    rng = random.Random(seed)
    width, height = size
    for y in range(height):
        for _ in range(max(1, width // 13)):
            x = rng.randrange(width)
            length = rng.choice((2, 3, 4, 6, 9))
            draw.line((x, y, min(x + length, width - 1), y), fill=rng.choice((dark, light)))
    return image


def plaque_front(spec):
    base, dark, light, rim, bevel, ink = FINISHES[spec.style]
    width = 16 * spec.columns
    image = grain((width, 16), (base, dark, light), spec.id)
    draw = ImageDraw.Draw(image)
    draw.rectangle((1, 1, width - 2, 13), outline=rim)
    draw.line((2, 1, width - 3, 1), fill=bevel)
    if spec.style == "lacquer":
        draw.line((2, 2, 2, 12), fill="#735631")
        draw.line((width - 3, 2, width - 3, 12, 2, 12), fill="#735631")
        draw.point((2, 2), fill="#cb9d56")
        draw.point((width - 3, 2), fill="#cb9d56")
    else:
        draw.line((2, 2, 2, 12), fill=light)
        draw.line((3, 12, width - 3, 12), fill=dark)
        draw.point((3, 7), fill=rim)
        draw.point((width - 4, 7), fill=rim)
    for _, column, _, char in spec.cells():
        stamp(image, char, (16 * column + 3, 2), ink)
    return image


def portrait(draw, x, y):
    """An ink silhouette on the wanted broadside."""
    draw.rectangle((x, y, x + 9, y + 8), outline="#a67d51")
    draw.polygon(
        [(x + 1, y + 7), (x + 3, y + 5), (x + 4, y + 5), (x + 3, y + 3),
         (x + 4, y + 1), (x + 6, y + 1), (x + 7, y + 3), (x + 6, y + 5),
         (x + 8, y + 6), (x + 8, y + 7)],
        fill="#684d37",
    )
    draw.point((x + 6, y + 4), fill="#caa16d")


def ledger(draw, x, y):
    pale, ink, red = "#b29870", "#816a4a", "#a35140"
    draw.rectangle((x, y, x + 9, y + 8), outline=pale)
    draw.line((x + 4, y, x + 4, y + 8), fill=pale)
    for dy in (2, 4, 6):
        draw.line((x + 1, y + dy, x + 2, y + dy), fill=ink)
        draw.line((x + 6, y + dy, x + 8, y + dy), fill=red if dy == 6 else ink)


def notice_front(spec):
    width = 16 * spec.columns
    wood = grain((width, 32), ("#775033", "#65452f", "#895f3b"), spec.id)
    draw = ImageDraw.Draw(wood)
    draw.rectangle((1, 1, width - 2, 30), outline="#483120")
    draw.line((2, 2, 2, 29), fill="#a6794b")
    draw.line((width - 3, 3, width - 3, 29, 3, 29), fill="#523720")
    draw.line((2, 29, width - 3, 29), fill="#a5794e")

    paper, light, edge, crease = PAPERS[spec.style]
    paper_x = 3 if spec.style != "wanted" else 4
    right = width - 1 - paper_x
    draw.polygon(
        [(paper_x, 4), (paper_x + 1, 3), (right, 3), (right, 26),
         (right - 2, 28), (paper_x + 1, 28), (paper_x, 27)],
        fill=paper, outline=edge,
    )
    draw.line((paper_x + 1, 5, paper_x + 1, 23), fill=light)
    draw.line((right, 8, right, 25), fill=crease)
    draw.line((paper_x + 2, 27, right - 2, 27), fill=crease)
    for start in (paper_x + 4, right - 5):
        draw.point((start, 4), fill="#5c4631")
    draw.polygon([(right - 2, 28), (right - 2, 26), (right, 26)], fill=light)

    if spec.style == "official":
        seal_x = width // 2 - 2
        draw.rectangle((seal_x, 21, seal_x + 3, 24), outline="#a14c38")
        draw.point((seal_x + 1, 22), fill="#a14c38")
    elif spec.style == "wanted":
        portrait(draw, 5, 18)
    else:
        ledger(draw, 5, 18)
        draw.rectangle((28, 21, 30, 23), outline="#a14c38")

    for _, column, row, char in spec.cells():
        if char:
            stamp(wood, char, (16 * column + 3, 5 if row == 0 else 17), "#423026")
    return wood


def roof_tile():
    tile = Image.new("RGB", (16, 16), "#4e5150")
    draw = ImageDraw.Draw(tile)
    for x in range(0, 16, 4):
        draw.line((x, 0, x, 15), fill="#363c3d")
        draw.line((x + 1, 0, x + 1, 15), fill="#656968")
        draw.line((x + 3, 0, x + 3, 15), fill="#414746")
    for x, y in ((0, 2), (4, 10), (8, 5), (12, 12)):
        draw.line((x + 1, y, x + 2, y), fill="#55595a")
    return tile


def icon(spec):
    image = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(image)
    if spec.notice:
        paper, light, edge, _ = PAPERS[spec.style]
        draw.rectangle((2, 4, 13, 14), fill="#805731", outline="#473124")
        draw.line((3, 13, 12, 13), fill="#a47649")
        draw.rectangle((4, 5, 11, 12), fill=paper, outline=edge)
        draw.line((5, 6, 10, 6), fill=light)
        draw.point([(4, 5), (11, 5)], fill="#5c4330")
        draw.polygon([(2, 2), (13, 2), (14, 4), (1, 4)], fill="#515858", outline="#333938")
        for x in (3, 6, 9, 12):
            draw.point((x, 3), fill="#717674")
        if spec.style == "wanted":
            draw.polygon([(5, 11), (7, 9), (7, 7), (8, 7), (9, 8),
                          (9, 9), (10, 10), (10, 11)], fill="#6b4e38")
        elif spec.style == "official":
            for x, length in ((5, 3), (7, 4), (9, 2)):
                draw.line((x, 7, x, 7 + length), fill="#785d42")
            draw.rectangle((9, 10, 10, 11), fill="#a14c38")
        else:
            draw.line((7, 7, 7, 11), fill="#b29870")
            for y in (7, 9, 11):
                draw.line((5, y, 6, y), fill="#785d42")
                draw.line((8, y, 10, y), fill="#a14c38" if y == 11 else "#947851")
    else:
        base, dark, light, rim, bevel, ink = FINISHES[spec.style]
        draw.polygon([(2, 2), (13, 2), (14, 3), (14, 12), (13, 13),
                      (2, 13), (1, 12), (1, 3)], fill=base, outline=rim)
        draw.line((2, 3, 13, 3), fill=bevel)
        draw.line((2, 4, 2, 11, 13, 11), fill=dark if spec.style != "lacquer" else "#6d502d")
        draw.line((11, 6, 12, 6), fill=light)
        representative = glyph_mask(spec.title[0]).resize((7, 7), NEAREST)
        image.paste(ink, (4, 4), representative)
    return image


def face(texture, uv):
    return {"texture": "#" + texture, "uv": list(uv)}


def box(start, end, texture, north=None):
    x0, y0, z0 = start
    x1, y1, z1 = end
    top, bottom = 16 - y1, 16 - y0
    uvs = {
        "north": (16 - x1, top, 16 - x0, bottom),
        "south": (x0, top, x1, bottom),
        "west": (z0, top, z1, bottom),
        "east": (16 - z1, top, 16 - z0, bottom),
        "up": (x0, z0, x1, z1),
        "down": (x0, 16 - z1, x1, 16 - z0),
    }
    faces = {direction: face(texture, uv) for direction, uv in uvs.items()}
    if north:
        faces["north"] = face(north, uvs["north"])
    return {"from": list(start), "to": list(end), "faces": faces}


def junctions(elements, column, columns):
    # The visible left edge of a north-facing wall is the model's east face.
    for part in elements:
        if column and part["to"][0] == 16:
            part["faces"].pop("east")
        if column < columns - 1 and part["from"][0] == 0:
            part["faces"].pop("west")


def part_model(spec, part, column, row):
    right_inset = int(column == spec.columns - 1)
    left_edge = 16 - int(column == 0)
    textures = {
        "front": f"beatjap:block/{spec.id}_{part}",
        "wood": f"beatjap:block/g3_plaque_edge_{spec.style if not spec.notice else 'notice'}",
        "particle": "#wood",
    }
    if spec.notice:
        low, high = (0, 16) if row == 0 else (1, 16)
        elements = [box((right_inset, low, 13), (left_edge, high, 16), "wood", "front")]
        if row == 0:
            textures["roof"] = "beatjap:block/g3_notice_gray_tiles"
            roof = box((0, 14.25, 9.5), (16, 16, 15.3), "roof")
            roof["rotation"] = {"origin": [8, 14.25, 15.3], "axis": "x", "angle": -22.5}
            elements[0]["faces"].pop("down")
            elements.append(roof)
        else:
            elements[0]["faces"].pop("up")
            elements.append(box((right_inset, 1, 12), (left_edge, 3, 13), "wood", "front"))
    else:
        elements = [
            box((right_inset, 2, 14), (left_edge, 15, 16), "wood", "front"),
            box((2 * right_inset, 3, 13), (16 - 2 * (16 - left_edge), 14, 14), "wood", "front"),
        ]
    junctions(elements, column, spec.columns)
    return {"parent": "minecraft:block/block", "ambientocclusion": False,
            "textures": textures, "elements": elements}


def build(specifications):
    tiles = {
        "g3_plaque_edge_" + style: grain((16, 16), palette[:3], "g3_edge_" + style)
        for style, palette in FINISHES.items()
    }
    tiles["g3_plaque_edge_notice"] = grain((16, 16), ("#775033", "#65452f", "#895f3b"), "g3_notice")
    tiles["g3_notice_gray_tiles"] = roof_tile()
    models, icons = {}, {}
    for spec in specifications:
        front = notice_front(spec) if spec.notice else plaque_front(spec)
        icons[spec.id] = icon(spec)
        for part, column, row, _ in spec.cells():
            key = f"{spec.id}_{part}"
            x, y = column * 16, row * 16
            tiles[key] = front.crop((x, y, x + 16, y + 16))
            models[key] = part_model(spec, part, column, row)
    return tiles, models, icons


def write_assets(specifications, tiles, models, icons):
    for directory, images in (("block", tiles), ("item", icons)):
        folder = ASSETS / "textures" / directory
        folder.mkdir(parents=True, exist_ok=True)
        for key, texture in images.items():
            texture.save(folder / (key + ".png"))
    for key, model in models.items():
        put_json(ASSETS / "models/block" / (key + ".json"), model)

    for spec in specifications:
        name = spec.id + ".json"
        variants = {}
        for facing, angle in FACINGS.items():
            for part, _, _, _ in spec.cells():
                model = {"model": f"beatjap:block/{spec.id}_{part}"}
                if angle:
                    model["y"] = angle
                variants[f"facing={facing},part={part}"] = model
        put_json(ASSETS / "blockstates" / name, {"variants": variants})
        put_json(ASSETS / "models/item" / name, {
            "parent": "minecraft:item/generated", "textures": {"layer0": f"beatjap:item/{spec.id}"},
        })
        put_json(ASSETS / "items" / name, {
            "model": {"type": "minecraft:model", "model": f"beatjap:item/{spec.id}"},
        })
    put_json(WORKTREE / "_lang_fragment.json", {
        locale: {f"block.beatjap.{spec.id}": getattr(spec, locale) for spec in specifications}
        for locale in ("zh_cn", "en_us")
    })


class PreviewMesh:
    """Composite the same cuboids and UVs that are written to block models."""

    lighting = {"north": 0.92, "south": 0.82, "east": 0.76,
                "west": 0.76, "up": 1.0, "down": 0.67}

    def __init__(self, tiles, renderer):
        self.tiles = tiles
        self.tiles_by_name = {name: name for name in tiles}
        self.renderer = renderer
        self.surfaces = []

    def add(self, element, materials, offset):
        vertices = self.renderer["face_vertices"](element)
        for direction, surface in element["faces"].items():
            points = vertices[direction]
            if "rotation" in element:
                points = [self.renderer["rotate"](point, element["rotation"]) for point in points]
            shifted = [tuple(component + delta for component, delta in zip(point, offset))
                       for point in points]
            tile = self.tiles[materials[surface["texture"][1:]]]
            self.surfaces.append((shifted, tile, surface["uv"], self.lighting[direction]))

    def add_display(self, spec, models, left=0, bottom=0, back=16):
        for part, column, row, _ in spec.cells():
            model = models[f"{spec.id}_{part}"]
            materials = {key: value.rsplit("/", 1)[-1] for key, value in model["textures"].items()}
            offset = (-16 * (left + column + 1), 16 * (bottom + spec.rows - row - 1), back - 16)
            for element in model["elements"]:
                self.add(element, materials, offset)

    def render(self, yaw, pitch, scale, padding=0):
        sine, cosine = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
        rise, run = math.sin(math.radians(pitch)), math.cos(math.radians(pitch))

        def project(point):
            x, y, z = point
            distance = x * sine + z * cosine
            return ((x * cosine - z * sine) * scale,
                    (rise * distance - run * y) * scale, run * distance + rise * y)

        projected = [(list(map(project, vertices)), tile, uv, light)
                     for vertices, tile, uv, light in self.surfaces]
        bounds = []
        for (first, second, third), _, _, _ in projected:
            bounds.extend((first, second, third,
                           tuple(b + c - a for a, b, c in zip(first, second, third))))
        x0 = math.floor(min(point[0] for point in bounds) + 1e-8) - padding
        y0 = math.floor(min(point[1] for point in bounds) + 1e-8) - padding
        x1 = math.ceil(max(point[0] for point in bounds) - 1e-8) + padding
        y1 = math.ceil(max(point[1] for point in bounds) - 1e-8) + padding
        image = Image.new("RGBA", (x1 - x0, y1 - y0))
        depths = [[-math.inf] * image.width for _ in range(image.height)]
        for points, tile, uv, light in projected:
            projected_face = [(x - x0, y - y0, z) for x, y, z in points]
            self.renderer["paint_face"](image, depths, projected_face, tile, uv, light)
        return image


def text_at(draw, xy, text, size, fill):
    draw.text(xy, text, fill=fill, font=ImageFont.load_default(size=size))


def paste_center(canvas, sprite, bounds):
    x0, y0, x1, y1 = bounds
    position = ((x0 + x1 - sprite.width) // 2, (y0 + y1 - sprite.height) // 2)
    canvas.paste(sprite, position, sprite)


def repeated_wall(mesh, spec, vanilla):
    tile = vanilla.resize((32, 32), NEAREST)
    repeat_w, repeat_h = spec.columns * 32, spec.rows * 32
    wall = Image.new("RGBA", (3 * repeat_w, 3 * repeat_h))
    for y in range(0, wall.height, 32):
        for x in range(0, wall.width, 32):
            wall.paste(tile, (x, y))
    frontal = mesh.render(180, 0, 2)
    for y in range(0, wall.height, repeat_h):
        for x in range(0, wall.width, repeat_w):
            paste_center(wall, frontal, (x, y, x + repeat_w, y + repeat_h))
    return wall


def contact_sheet(specifications, tiles, models, icons, renderer):
    cell_w, cell_h = 488, 253
    sheet = Image.new("RGB", (3 * cell_w + 48, 3 * cell_h + 112), "#202521")
    draw = ImageDraw.Draw(sheet)
    text_at(draw, (24, 15), "BEATJAP  /  G3  /  PLAQUES & NOTICE BOARDS", 27, "#eee7d4")
    text_at(draw, (25, 53), "3 x 3 wall repeat     /     45-degree block models     /     16 x 16 inventory sprites",
            15, "#becebc")
    for index, spec in enumerate(specifications):
        x, y = 24 + index % 3 * cell_w, 84 + index // 3 * cell_h
        draw.rectangle((x, y, x + cell_w - 12, y + cell_h - 12), fill="#303930", outline="#596454")
        text_at(draw, (x + 12, y + 9), spec.en_us, 19, "#f0e5cc")
        mesh = PreviewMesh(tiles, renderer)
        mesh.add_display(spec, models)
        vanilla = tiles["stone_bricks"] if spec.style != "honey" else tiles["spruce_planks"]
        repeated = repeated_wall(mesh, spec, vanilla)
        paste_center(sheet, repeated, (x + 4, y + 37, x + 297, y + 231))
        angled = mesh.render(135, 20, 4.4, padding=1)
        paste_center(sheet, angled, (x + 299, y + 34, x + 471, y + 176))
        draw.rectangle((x + 361, y + 179, x + 413, y + 231), fill="#1d241e", outline="#5b6957")
        enlarged_icon = icons[spec.id].resize((48, 48), NEAREST)
        paste_center(sheet, enlarged_icon, (x + 361, y + 179, x + 414, y + 232))
    return sheet


SCENE_TILES = (
    "bricks", "stone_bricks", "cracked_stone_bricks", "oak_planks", "spruce_planks",
    "stripped_spruce_log", "dark_oak_planks", "cobblestone", "smooth_stone",
    "smooth_stone_slab_side", "deepslate_tiles", "polished_deepslate",
    "spruce_door_top", "spruce_door_bottom", "glass", "iron_bars", "coarse_dirt",
    "grass_block_top", "grass_block_side", "grass_block_side_overlay", "crafting_table_front",
    "crafting_table_top", "crafting_table_side",
)


def vanilla_art(jar):
    def texture(archive, relative):
        with Image.open(io.BytesIO(archive.read(f"assets/minecraft/textures/{relative}.png"))) as source:
            return source.convert("RGBA")

    with ZipFile(jar) as archive:
        tiles = {name: texture(archive, f"block/{name}") for name in SCENE_TILES}
        skin = texture(archive, "entity/player/wide/steve")

    # Vanilla grass textures have neutral tint masks. Give the scene a plains tint.
    tint = (145, 189, 89)
    for name in ("grass_block_top", "grass_block_side_overlay"):
        tint_layer = Image.new("RGBA", tiles[name].size, tint + (255,))
        tiles[name] = ImageChops.multiply(tiles[name], tint_layer)
    tiles["grass_block_side"].alpha_composite(tiles["grass_block_side_overlay"])
    return tiles, skin


def fit_cuboid(start, end, default, **surfaces):
    # Preview-only scenery uses the same face geometry and specified texel crops.
    element = box(start, end, default)
    for surface in element["faces"].values():
        u0, v0, u1, v1 = surface["uv"]
        width, height = min(16, u1 - u0), min(16, v1 - v0)
        u0, v0 = max(0, min(u0, 16 - width)), max(0, min(v0, 16 - height))
        surface["uv"] = [u0, v0, u0 + width, v0 + height]
    for face_name, texture in surfaces.items():
        element["faces"][face_name]["texture"] = "#" + texture
    return element


def build_wall(mesh):
    def place(start, end, tile, column, row, **faces):
        mesh.add(fit_cuboid(start, end, tile, **faces), mesh.tiles_by_name,
                 (-16 * (column + 1), 16 * row, 0))

    cell = partial(place, (0, 0, 0), (16, 16, 16))
    for column in range(21):
        for row in range(4):
            if 7 <= column <= 15:
                if row < 3:
                    tile = "cracked_stone_bricks" if (column, row) in ((9, 0), (12, 2), (15, 1)) else "stone_bricks"
                    cell(tile, column, row)
                continue
            main_gate = column <= 6
            if row <= 1:
                if column in (3, 19):
                    place((0, 0, 3), (16, 16, 16), "spruce_planks", column, row,
                          north="spruce_door_" + ("bottom" if row == 0 else "top"))
                elif row == 1 and column in (2, 4, 17, 18):
                    cell("dark_oak_planks", column, row)
                    place((0, 0, -1), (16, 16, 0), "dark_oak_planks", column, row,
                          north="iron_bars" if main_gate else "glass")
                    place((0, 0, -2), (16, 2, 0), "stripped_spruce_log", column, row)
                elif column in (0, 1, 5, 6, 16, 20):
                    cell("stone_bricks" if row == 0 else "stripped_spruce_log", column, row)
                else:
                    cell("bricks" if main_gate else "oak_planks", column, row)
            else:
                cell("bricks" if main_gate else "oak_planks", column, row)
                if column in (0, 6, 16, 20):
                    place((2, 0, -2), (14, 16, 0), "stripped_spruce_log", column, row)

        if 7 <= column <= 15:
            place((0, 0, -2), (16, 5, 16), "smooth_stone_slab_side", column, 3, up="smooth_stone")
        else:
            place((0, 0, -3), (16, 3, 16), "dark_oak_planks", column, 4)
            place((0, 3, -6), (16, 7, 16), "deepslate_tiles", column, 4)
            place((0, 7, 1), (16, 12, 16), "deepslate_tiles", column, 4)
            place((0, 12, 9), (16, 15, 16), "polished_deepslate", column, 4)
            place((0, 13, -1), (16, 16, 0), "dark_oak_planks", column, 2)

    for column in range(21):
        for row in range(-4, 2):
            x, z = -16 * (column + 1), 16 * row
            ground = "smooth_stone" if row >= -1 else "cobblestone"
            faces = {}
            if (column + 3 * row) % 13 == 0 and row < -1:
                ground = "coarse_dirt"
            if column in (0, 1, 19, 20) and row < -1:
                ground, faces = "grass_block_side", {"up": "grass_block_top"}
            mesh.add(fit_cuboid((0, 8, 0), (16, 16, 16), ground, **faces), mesh.tiles_by_name, (x, -16, z))
    mesh.add(fit_cuboid((0, 0, 0), (16, 16, 16), "crafting_table_side",
                        north="crafting_table_front", up="crafting_table_top", down="oak_planks"),
             mesh.tiles_by_name, (-16 * 21, 0, -33))


def add_steve(mesh, skin):
    # Standard wide-arm Steve base layer. The 32 skin texels are 1.8 blocks tall.
    limbs = {
        "head": ((8, 8, 8), (4, 24, 0), (0, 0)),
        "body": ((8, 12, 4), (4, 12, 2), (16, 16)),
        "right_arm": ((4, 12, 4), (12, 12, 2), (40, 16)),
        "left_arm": ((4, 12, 4), (0, 12, 2), (32, 48)),
        "right_leg": ((4, 12, 4), (8, 0, 2), (0, 16)),
        "left_leg": ((4, 12, 4), (4, 0, 2), (16, 48)),
    }
    player_location = (-16 * 7, 0, -48)
    for name, ((width, height, depth), start, (u, v)) in limbs.items():
        end = tuple(base + length for base, length in zip(start, (width, height, depth)))
        element = box(tuple(axis * 0.9 for axis in start), tuple(axis * 0.9 for axis in end), name)
        skin_regions = {
            "north": (u + depth, v + depth, width, height),
            "south": (u + 2 * depth + width, v + depth, width, height),
            "east": (u, v + depth, depth, height),
            "west": (u + depth + width, v + depth, depth, height),
            "up": (u + depth, v, width, depth),
            "down": (u + depth + width, v, width, depth),
        }
        materials = {}
        for direction, (x, y, w, h) in skin_regions.items():
            key = f"steve_{name}_{direction}"
            tile = Image.new("RGBA", (16, 16))
            tile.paste(skin.crop((x, y, x + w, y + h)), (0, 0))
            mesh.tiles[key] = tile
            materials[key] = key
            element["faces"][direction] = face(key, (0, 0, w, h))
        mesh.add(element, materials, player_location)


def street_scene(specifications, tiles, models, skin, renderer):
    mesh = PreviewMesh(tiles, renderer)
    build_wall(mesh)
    by_id = {spec.id: spec for spec in specifications}
    for key, left, bottom in (
        ("g3_plaque_county_government", 2, 3),
        ("g3_notice_government", 7, 1),
        ("g3_notice_wanted", 10, 1),
        ("g3_notice_donations", 13, 1),
        ("g3_plaque_teahouse", 17, 3),
    ):
        mesh.add_display(by_id[key], models, left, bottom, back=0)
    add_steve(mesh, skin)

    sprite = mesh.render(158, 19, 4.6)
    scene = Image.new("RGB", (sprite.width + 72, sprite.height + 136), "#252c26")
    draw = ImageDraw.Draw(scene)
    text_at(draw, (36, 19), "BEATJAP  /  G3  /  COUNTY STREET", 27, "#eee7d4")
    text_at(draw, (37, 59), "County government gate, public notices and a teahouse", 16, "#becebc")
    scene.paste(sprite, (36, 93), sprite)
    text_at(draw, (37, scene.height - 28), "Vanilla Minecraft 26.3 blocks and Steve at matching scale",
            15, "#becebc")
    return scene


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--vanilla-jar", type=Path, default=VANILLA_JAR,
                        help="Minecraft 26.3 client jar used for preview materials and Steve")
    args = parser.parse_args()

    specifications = specs()
    tiles, models, icons = build(specifications)
    vanilla, skin = vanilla_art(args.vanilla_jar)
    renderer = run_path(str(TOOLS / "fortification_assets.py"))
    preview_tiles = {**vanilla, **{name: tile.convert("RGBA") for name, tile in tiles.items()}}
    contact = contact_sheet(specifications, preview_tiles, models, icons, renderer)
    scene = street_scene(specifications, preview_tiles, models, skin, renderer)

    write_assets(specifications, tiles, models, icons)
    preview = WORKTREE / "_preview"
    preview.mkdir(parents=True, exist_ok=True)
    contact.save(preview / "gap_g3.png")
    scene.save(preview / "gap_g3_scene.png")


if __name__ == "__main__":
    main()
