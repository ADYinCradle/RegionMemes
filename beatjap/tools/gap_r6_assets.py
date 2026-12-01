"""Generate the R6 indoor furnishings, inventory sprites, and previews.

Requires Pillow and the Minecraft 26.3 client jar. Use --client-jar to
override the default NeoForm cache location.
"""

import random
import runpy
from argparse import ArgumentParser
from dataclasses import dataclass
from pathlib import Path
from typing import Callable
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFilter, ImageFont


MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjap"
OUTPUT = MOD.parent / "_preview"
CLIENT_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"

# Reuse the renderer that resolves vanilla parents, UVs, and rotations.
_preview_tools = runpy.run_path(str(MOD / "tools/farm_roof_assets.py"))
Preview = _preview_tools["Preview"]
Vanilla = _preview_tools["Vanilla"]
put_json = _preview_tools["put_json"]
save_png = _preview_tools["save_png"]

UV = (0, 0, 16, 16)
FACES = ("north", "south", "west", "east", "up", "down")
FACINGS = {"south": 0, "west": 90, "north": 180, "east": 270}
NEAREST = Image.Resampling.NEAREST

LACQUER = ("#542a23", "#79392e", "#984c39", "#ae6149")
ELM = ("#493323", "#664a32", "#8e6844", "#a98052")
STRAW = ("#745738", "#967647", "#b5975d", "#c6a76c")
STONE = ("#535853", "#696d64", "#818478", "#989a8a")


def face(uv=UV, slot="main", cull=None):
    surface = {"texture": f"#{slot}", "uv": uv}
    if cull:
        surface["cullface"] = cull
    return surface


def box(start, end, uv, **face_uvs):
    return {
        "from": start, "to": end,
        "faces": {direction: face(face_uvs.get(direction, uv)) for direction in FACES},
    }


def block_model(tiles, parts, **options):
    return {
        "parent": "minecraft:block/block",
        "textures": {
            "particle": f"#{next(iter(tiles))}",
            **{slot: f"beatjap:block/{tile}" for slot, tile in tiles.items()},
        },
        "elements": parts,
        **options,
    }


def furniture(key, tile, parts, **options):
    return {key: block_model({"main": key}, parts, **options)}, {key: tile}


def atlas(color):
    image = Image.new("RGB", (16, 16), color)
    return image, ImageDraw.Draw(image)


def patches(draw, marks, color):
    for x, y, width in marks:
        draw.line((x, y, x + width - 1, y), fill=color)


def stencil(draw, x, y, rows, palette):
    for dy, row in enumerate(rows):
        for dx, code in enumerate(row):
            if code != ".":
                draw.point((x + dx, y + dy), fill=palette[code])


def kang_bricks():
    mortar, shadow, body, light = "#56524b", "#66584d", "#827365", "#968474"
    image, draw = atlas(mortar)
    for y, stagger in ((0, 0), (4, 4), (8, 1), (12, 5)):
        for start in (stagger, stagger + 8):
            for offset in range(7):
                x = (start + offset) % 16
                draw.line((x, y, x, y + 2), fill=body)
                if offset in (0, 2, 3, 4):
                    draw.point((x, y), fill=light)
                if offset in (0, 5, 6):
                    draw.point((x, y + 2), fill=shadow)
    draw.point(((4, 2), (12, 1), (8, 5), (2, 10), (6, 14), (14, 13)), fill=shadow)
    return image


def reed_mat(index, rim):
    dark, shade, body, light = STRAW
    image, draw = atlas(body)
    # Opposite edges share the same weave phase in all three top textures.
    for x in range(1, 16, 4):
        for y in range(0, 16, 4):
            offset = (x // 4 + y // 4) % 2
            draw.line((x + offset, y, x + offset, y + 2), fill=shade)
            draw.point((x + offset + 1, y + 1), fill=light)
    rng = random.Random(193712 + index)
    for _ in range(7):
        x, y = rng.randrange(2, 13), rng.randrange(2, 12)
        draw.line((x, y, x + rng.choice((0, 1)), y), fill=rng.choice((shade, light)))
    if rim:
        draw.line((0, 13, 15, 13), fill=light)
        draw.rectangle((0, 14, 15, 15), fill="#897053")
        patches(draw, ((1, 14, 2), (6, 14, 4), (12, 14, 2)), "#a28861")
        draw.point(((3, 15), (10, 15), (14, 15)), fill=dark)
    return image


def kang(key, rim):
    models, tiles = {}, {}
    sides = {"brick": "r6_kang_bricks"}
    if rim:
        cap = kang_bricks()
        draw = ImageDraw.Draw(cap)
        draw.line((0, 0, 15, 0), fill="#97816a")
        draw.line((0, 1, 15, 1), fill="#735e50")
        draw.line((0, 2, 15, 2), fill="#66584d")
        tiles[key + "_fascia"] = cap
        sides["rim"] = key + "_fascia"
    part = {
        "from": (0, 0, 0), "to": (16, 16, 16),
        "faces": {direction: face(slot=(
            "top" if direction == "up" else "rim" if direction == "south" and rim else "brick"
        ), cull=direction) for direction in FACES},
    }
    for index, suffix in enumerate(("", "_v2", "_v3")):
        name = key + suffix
        tiles[name] = reed_mat(index, rim)
        models[name] = block_model({**sides, "top": name}, [part])
    return models, tiles


def kang_edge(key):
    return kang(key, rim=True)


def kang_mat(key):
    return kang(key, rim=False)


def kang_table(key):
    dark, wood, red, light = LACQUER
    tile, draw = atlas(wood)
    draw.rectangle((0, 0, 13, 9), fill=red)
    draw.rectangle((1, 1, 12, 8), fill=wood, outline=dark)
    draw.rectangle((2, 2, 11, 7), fill=red)
    patches(draw, ((0, 0, 14), (2, 2, 10), (1, 9, 12)), light)
    patches(draw, ((3, 4, 4), (8, 6, 3)), "#884233")
    draw.rectangle((0, 10, 13, 11), fill=dark)
    patches(draw, ((0, 10, 14), (1, 12, 2), (5, 12, 4), (11, 12, 2)), red)
    draw.rectangle((14, 0, 15, 4), fill=dark)
    draw.line((14, 0, 14, 3), fill=red)
    draw.point((15, 0), fill=wood)
    parts = [
        box((1, 5, 3), (15, 7, 13), (0, 10, 14, 12), up=(0, 0, 14, 10), down=(0, 0, 14, 10)),
        box((4, 3, 10), (12, 5, 11), (0, 11, 14, 13)),
        box((4, 3, 5), (12, 5, 6), (0, 11, 14, 13)),
    ]
    parts.extend(box((x, 0, z), (x + 2, 5, z + 2), (14, 0, 16, 5))
                 for x in (2, 12) for z in (5, 9))
    return furniture(key, tile, parts)


def shrine(key):
    dark, wood, red, light = "#482a23", "#66382b", "#844932", "#a66344"
    tile, draw = atlas(wood)
    # The facade occupies the same pixel coordinates as its south-facing pieces.
    draw.rectangle((4, 4, 11, 13), fill="#55342b")
    draw.rectangle((5, 5, 10, 12), outline="#724a36")
    draw.rectangle((6, 6, 9, 11), fill="#604031")
    draw.line((10, 6, 10, 11), fill=dark)
    for x in (2, 12):
        draw.rectangle((x, 4, x + 1, 13), fill=red)
        draw.line((x, 5, x, 12), fill=light)
        draw.point((x + 1, 9), fill=wood)
        draw.point((x, 13), fill=dark)
    draw.rectangle((1, 1, 14, 3), fill=red)
    draw.rectangle((2, 3, 13, 3), fill=dark)
    patches(draw, ((2, 1, 12), (2, 14, 12)), light)
    draw.rectangle((1, 15, 14, 15), fill=dark)
    draw.line((0, 5, 0, 12), fill=dark)
    draw.line((15, 5, 15, 12), fill=red)
    parts = [
        box((1, 0, 3), (15, 2, 14), (1, 14, 15, 16), up=(1, 0, 15, 8)),
        box((2, 2, 4), (14, 13, 6), (4, 4, 12, 14), south=(2, 3, 14, 14)),
        box((2, 2, 6), (4, 13, 13), (0, 3, 4, 14), south=(2, 3, 4, 14)),
        box((12, 2, 6), (14, 13, 13), (12, 3, 16, 14), south=(12, 3, 14, 14)),
        box((1, 13, 3), (15, 15, 14), (1, 1, 15, 3), down=(2, 3, 14, 4)),
        box((0, 15, 2), (16, 16, 15), (1, 2, 15, 3), up=(0, 1, 16, 6)),
    ]
    return furniture(key, tile, parts, ambientocclusion=False)


def tablet(key):
    black, shadow, bevel, gold = "#24201e", "#312723", "#493a2f", "#c4a167"
    tile, draw = atlas(black)
    draw.rectangle((4, 3, 11, 12), outline=shadow)
    draw.line((4, 4, 4, 11), fill=bevel)
    draw.line((5, 3, 10, 3), fill=bevel)
    # One hand-drawn traditional character (祖), abbreviated at pixel scale.
    stencil(draw, 5, 4, (
        ".#.###.",
        "...#.#.",
        "##.#.#.",
        ".#.###.",
        "##.#.#.",
        ".#.###.",
        ".#.#.#.",
        ".#.####",
    ), {"#": gold})
    draw.point(((6, 4), (10, 11)), fill="#d7b47a")
    draw.rectangle((4, 14, 11, 15), fill=shadow)
    draw.line((4, 14, 10, 14), fill=bevel)
    parts = [
        box((3, 0, 2), (13, 2, 8), (3, 14, 13, 16), up=(3, 0, 13, 3)),
        box((5, 2, 3), (11, 3, 5), (5, 13, 11, 15)),
        box((4, 3, 2), (12, 13, 6), (0, 3, 4, 13), south=(4, 3, 12, 13)),
        box((5, 13, 2), (11, 14, 6), (5, 2, 11, 4)),
    ]
    return furniture(key, tile, parts, ambientocclusion=False)


def altar(key):
    dark, wood, red, light = LACQUER
    bronze_dark, bronze, brass = "#55523d", "#807046", "#b59756"
    tile, draw = atlas(wood)
    draw.rectangle((0, 0, 13, 3), fill=red)
    draw.rectangle((1, 1, 12, 2), fill=wood)
    draw.line((0, 0, 13, 0), fill=light)
    draw.rectangle((0, 4, 13, 6), fill=dark)
    patches(draw, ((0, 4, 14), (2, 5, 3), (9, 5, 3)), red)
    draw.rectangle((0, 7, 3, 15), fill=dark)
    draw.line((1, 7, 1, 14), fill=red)
    draw.line((2, 8, 2, 12), fill=wood)
    draw.rectangle((4, 8, 9, 11), fill=bronze, outline=bronze_dark)
    draw.line((5, 8, 8, 8), fill=brass)
    draw.rectangle((12, 8, 15, 9), fill=brass)
    draw.line((12, 9, 15, 9), fill=bronze)
    draw.rectangle((8, 12, 15, 15), fill=brass)
    draw.rectangle((9, 13, 14, 14), fill="#494435")
    draw.point(((10, 13), (12, 14), (14, 13)), fill="#75634b")
    draw.line((11, 6, 11, 9), fill="#a45c3e")
    draw.point((11, 6), fill="#bc8758")
    parts = [
        box((1, 14, 2), (15, 16, 14), (0, 4, 14, 6), up=(0, 0, 14, 4)),
        box((2, 11, 11), (14, 14, 13), (0, 4, 14, 7)),
        box((2, 11, 3), (14, 14, 5), (0, 4, 14, 7)),
    ]
    parts.extend(box((x, 0, z), (x + 2, 14, z + 2), (0, 7, 3, 16))
                 for x in (2, 12) for z in (3, 11))
    parts.extend(box((x, 16, z), (x + 1, 17, z + 1), (4, 10, 5, 11))
                 for x in (5, 10) for z in (9, 13))
    parts.extend((
        box((5, 17, 9), (11, 21, 14), (4, 8, 10, 12)),
        box((4, 21, 8), (12, 22, 14), (12, 8, 16, 10), up=(8, 12, 16, 16)),
        box((4, 19, 10), (5, 21, 12), (12, 8, 14, 10)),
        box((11, 19, 10), (12, 21, 12), (14, 8, 16, 10)),
        box((6.75, 22, 10.75), (7.25, 25, 11.25), (11, 6, 12, 10)),
        box((8.75, 22, 11.25), (9.25, 24, 11.75), (11, 6, 12, 10)),
    ))
    return furniture(key, tile, parts)


def wall_plane(depth):
    return {
        "from": (0, 0, depth), "to": (16, 16, depth),
        "faces": {"north": face((16, 0, 0, 16)), "south": face()},
    }


def rack(key, garden):
    dark, wood, light, shine = ELM
    iron_dark, iron, iron_light = "#484945", "#777d76", "#a0a79a"
    tile = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(tile)
    draw.rectangle((1, 4, 14, 7), fill=wood)
    draw.line((1, 4, 14, 4), fill=light)
    draw.line((1, 7, 14, 7), fill=dark)
    draw.point(((2, 5), (13, 5)), fill=iron_light)
    if garden:
        draw.line((5, 4, 5, 13), fill=dark, width=2)
        draw.line((4, 5, 4, 12), fill=shine)
        draw.rectangle((2, 1, 7, 2), fill=iron)
        draw.line((3, 1, 6, 1), fill=iron_light)
        for x in (2, 4, 6):
            draw.line((x, 3, x, 4), fill=iron_dark)
        draw.line((10, 14, 11, 5), fill=dark, width=2)
        draw.line((10, 13, 11, 5), fill=shine)
        draw.polygon(((10, 3), (14, 3), (13, 6), (10, 6)), fill=iron_dark)
        draw.line((10, 3, 13, 3), fill=iron_light)
        draw.line((11, 4, 13, 4), fill=iron)
    else:
        draw.line((4, 3, 5, 11), fill=dark, width=2)
        draw.line((4, 4, 5, 10), fill=shine)
        draw.rectangle((3, 2, 5, 3), fill=light)
        draw.polygon(((3, 10), (7, 10), (7, 13), (5, 15), (3, 13)), fill=iron_dark)
        draw.line((3, 10, 6, 10), fill=iron_light)
        draw.line((4, 11, 4, 13, 5, 14), fill=iron)
        draw.line((10, 8, 12, 13), fill=dark, width=2)
        draw.line((10, 9, 12, 13), fill=shine)
        draw.line((10, 8, 9, 6, 10, 3, 12, 2, 13, 3), fill=iron_dark, width=2)
        draw.line((10, 7, 10, 5, 11, 3, 12, 3), fill=iron_light)
    parts = [
        box((1, 8, 0), (15, 12, 2), (1, 4, 15, 8), up=(1, 4, 15, 5), down=(1, 7, 15, 8)),
        wall_plane(2.25),
    ]
    return furniture(key, tile, parts, ambientocclusion=False)


def garden_rack(key):
    return rack(key, garden=True)


def harvest_rack(key):
    return rack(key, garden=False)


def hanging_crop(key, tile):
    hook = box((7, 15, 0), (9, 16, 1.75), (7, 0, 9, 1))
    return furniture(key, tile, [hook, wall_plane(1.75)], ambientocclusion=False)


def corn(key):
    tile = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(tile)
    husk, pale, cord = "#83764e", "#b5a375", "#ccb88a"
    draw.line((7, 0, 9, 0, 9, 2, 7, 3, 7, 0), fill=cord)
    draw.line((3, 6, 7, 2, 11, 5), fill=husk)
    draw.line((7, 2, 8, 6), fill=pale)
    stencil(draw, 0, 4, (
        "..h........h....",
        "..hH......hH....",
        "..hHG....hHGh...",
        ".hGYG....hYGg...",
        ".hYYG....hGYg...",
        ".hGYg..h.hGgg...",
        ".hYgg..HG.ggg...",
        "..Gg..hGYG.g....",
        "..g...hYGG......",
        "......hGYg......",
        ".......Ggg......",
        "........g.......",
    ), {"h": husk, "H": pale, "Y": "#ddb15d", "G": "#be8e43", "g": "#8f6635"})
    draw.rectangle((6, 2, 9, 3), fill="#a28959")
    draw.line((7, 2, 8, 2), fill=cord)
    return hanging_crop(key, tile)


def chilies(key):
    tile = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(tile)
    stem, dry, cord = "#746342", "#a68c5b", "#c6ae80"
    draw.line((7, 0, 9, 0, 9, 2, 7, 3, 7, 0), fill=cord)
    draw.line((7, 2, 8, 12), fill=dry)
    for twig in ((7, 3, 3, 4), (8, 4, 12, 5), (7, 6, 5, 7), (8, 8, 10, 9), (8, 10, 6, 12)):
        draw.line(twig, fill=stem)
    stencil(draw, 0, 4, (
        "...r............",
        "..Lrs......rs...",
        "..Rrs.......Lrs.",
        ".rRs.Lr.....Rrs.",
        ".Rs..Rrs....rs..",
        ".....Rrs.rs.....",
        "....Rrs..Lr.....",
        "....rs...Rrs....",
        "......Lr.Rrs....",
        "......Rr.rRs....",
        ".....rs..rs.....",
        "....s...........",
    ), {"s": "#7b3529", "r": "#a74733", "R": "#bf5237", "L": "#d67549"})
    draw.line((7, 2, 9, 2), fill=cord)
    return hanging_crop(key, tile)


def trough(key):
    dark, shade, stone, light = STONE
    tile, draw = atlas(stone)
    draw.rectangle((0, 0, 15, 2), fill=light)
    patches(draw, ((2, 1, 3), (7, 0, 5), (12, 2, 3)), stone)
    draw.rectangle((0, 3, 15, 5), fill=shade)
    patches(draw, ((1, 3, 4), (8, 4, 3), (12, 3, 3)), stone)
    draw.rectangle((0, 5, 15, 5), fill=dark)
    patches(draw, ((1, 7, 4), (10, 7, 3), (6, 8, 3), (3, 9, 3)), light)
    patches(draw, ((5, 9, 3), (1, 11, 5), (10, 10, 4), (12, 12, 3)), shade)
    patches(draw, ((0, 13, 15), (3, 14, 10)), dark)
    parts = [box((1, 0, 3), (15, 2, 13), (0, 12, 14, 14), up=(0, 3, 14, 6))]
    for z in (3, 11):
        parts.append(box((1, 2, z), (15, 7, z + 2), (0, 7, 14, 12),
                         up=(0, 0, 14, 2), **({"south": (0, 3, 14, 6)} if z == 3
                                              else {"north": (0, 3, 14, 6)})))
    for x in (1, 13):
        parts.append(box((x, 2, 5), (x + 2, 7, 11), (4, 8, 10, 13),
                         up=(0, 0, 6, 2), **({"east": (0, 3, 6, 6)} if x == 1
                                             else {"west": (0, 3, 6, 6)})))
    return furniture(key, tile, parts)


def nest(key):
    dark, shade, straw, light = STRAW
    tile, draw = atlas(shade)
    draw.rectangle((0, 0, 12, 2), fill=straw)
    patches(draw, ((1, 0, 4), (7, 1, 5), (3, 2, 3)), light)
    draw.line((2, 2, 4, 1, 6, 1), fill=light)
    draw.line((7, 2, 9, 1, 12, 1), fill=light)
    patches(draw, ((1, 2, 2), (6, 1, 2), (10, 2, 2)), dark)
    patches(draw, ((0, 4, 4), (4, 3, 6), (8, 5, 3)), straw)
    patches(draw, ((4, 5, 3), (1, 6, 7), (9, 6, 3)), dark)
    draw.rectangle((0, 8, 12, 15), fill=dark)
    patches(draw, ((0, 8, 6), (2, 12, 5), (7, 10, 5), (6, 14, 6)), shade)
    patches(draw, ((3, 9, 4), (8, 13, 4), (4, 15, 5)), straw)
    draw.rectangle((13, 0, 15, 2), fill="#d4c7ab")
    draw.line((13, 0, 15, 0), fill="#eee2c8")
    draw.point((15, 2), fill="#bcac8b")
    parts = [
        box((3, 0, 3), (13, 2, 13), (0, 4, 12, 7), up=(0, 8, 12, 16)),
        box((4, 2, 2.5), (12, 4, 6), (0, 3, 12, 6), up=(0, 0, 12, 3)),
        box((4, 2, 10), (12, 3.75, 13.5), (1, 3, 13, 6), up=(1, 0, 13, 3)),
        box((2, 2, 6), (5, 4, 10), (2, 4, 8, 7), up=(1, 0, 6, 3)),
        box((11, 2, 6), (14, 4, 10), (5, 3, 11, 6), up=(6, 0, 11, 3)),
        box((6, 2, 7), (8, 4, 9), (13, 0, 15, 3), up=(13, 0, 15, 2)),
        box((9, 2, 8), (11, 4, 10), (14, 0, 16, 3), up=(13, 0, 15, 2)),
    ]
    return furniture(key, tile, parts)


@dataclass(frozen=True)
class Spec:
    stem: str
    zh: str
    en: str
    placement: str
    draw: Callable

    @property
    def key(self):
        return "r6_" + self.stem


SPECS = (
    Spec("kang_edge", "火炕（炕沿）", "Kang Hearth Edge", "kang", kang_edge),
    Spec("kang_mat", "火炕（席面）", "Kang Reed Mat", "kang", kang_mat),
    Spec("kang_table", "红漆炕桌", "Red Lacquer Kang Table", "floor", kang_table),
    Spec("shrine", "神龛", "Wooden Shrine", "floor", shrine),
    Spec("ancestor_tablet", "祖宗牌位", "Ancestral Tablet", "floor", tablet),
    Spec("incense_altar", "香案", "Bronze Censer Altar", "floor", altar),
    Spec("tool_rack_garden", "农具架（耙与锄）", "Hoe & Rake Rack", "wall", garden_rack),
    Spec("tool_rack_harvest", "农具架（铲与镰）", "Spade & Sickle Rack", "wall", harvest_rack),
    Spec("corn_string", "玉米串", "Hanging Maize", "wall", corn),
    Spec("chili_string", "辣椒串", "Hanging Chillies", "wall", chilies),
    Spec("stone_trough", "石槽", "Stone Trough", "floor", trough),
    Spec("straw_chicken_nest", "草鸡窝", "Straw Chicken Nest", "floor", nest),
)


def model_config(name, facing):
    angle = FACINGS[facing]
    return {"model": f"beatjap:block/{name}", **({"y": angle} if angle else {})}


def build_assets():
    models, states = {}, {}
    textures = {"r6_kang_bricks": kang_bricks()}
    for spec in SPECS:
        block_models, block_textures = spec.draw(spec.key)
        models.update(block_models)
        textures.update(block_textures)
        variants = {}
        for facing in FACINGS:
            choices = [model_config(name, facing) for name in block_models]
            variants[f"facing={facing}"] = choices if len(choices) > 1 else choices[0]
        states[spec.key] = {"variants": variants}
    return models, states, textures


def placed(states, stem, x=0, y=0, z=0, *, facing="south", index=0):
    config = states[f"r6_{stem}"]["variants"][f"facing={facing}"]
    if isinstance(config, list):
        config = config[index % len(config)]
    return config, (x, y, z)


def vanilla_block(name, x, y, z, **rotation):
    return {"model": f"minecraft:block/{name}", **rotation}, (x, y, z)


def make_icons(preview, states, textures):
    icons = {}
    for spec in SPECS:
        if spec.placement == "wall":
            icons[spec.key] = textures[spec.key].copy()
            continue
        yaw = 18 if spec.stem in ("ancestor_tablet", "incense_altar", "shrine") else 36
        rendered = preview.render([placed(states, spec.stem)], (64, 64), yaw=yaw, pitch=28, margin=5)
        icons[spec.key] = rendered.resize((16, 16), NEAREST)
    return icons


PAPER = "#202523"
PANEL = "#292e2a"
WELL = "#343a34"
RULE = "#4b5249"
INK = "#eee6d4"
QUIET = "#bdc0ae"
GOLD = "#d3b17a"


def label(draw, position, content, size, color=INK, anchor="lt"):
    draw.text(position, content, fill=color, font=ImageFont.load_default(size=size), anchor=anchor)


def paste(sheet, sprite, position):
    sheet.paste(sprite, position, sprite)


def checker(draw, x, y, size):
    step = size // 4
    for row in range(4):
        for col in range(4):
            left, top = x + col * step, y + row * step
            fill = "#57584e" if (row + col) % 2 else "#454940"
            draw.rectangle((left, top, left + step - 1, top + step - 1), fill=fill)
    draw.rectangle((x - 1, y - 1, x + size, y + size), outline=RULE)


def mosaic(preview, states, spec):
    if spec.placement == "wall":
        placements = [
            vanilla_block("smooth_sandstone", col, row, -1)
            for row in range(3) for col in range(3)
        ]
        placements += [placed(states, spec.stem, col, row, 0) for row in range(3) for col in range(3)]
        return preview.render(placements, (188, 151), yaw=12, pitch=11, margin=5)

    choices = ((0, 1, 2), (2, 0, 1), (1, 2, 0))
    placements = [
        placed(states, spec.stem, col, 0, row, index=choices[row][col])
        for row in range(3) for col in range(3)
    ]
    if spec.placement == "floor":
        placements += [vanilla_block("oak_planks", col, -1, row) for row in range(3) for col in range(3)]
    return preview.render(placements, (188, 151), yaw=35, pitch=41, margin=5)


def contact_sheet(preview, states, icons):
    sheet = Image.new("RGB", (1280, 1120), PAPER)
    draw = ImageDraw.Draw(sheet)
    label(draw, (25, 16), "REGIONMEMES  /  BEATJAP  /  R6", 13, GOLD)
    label(draw, (25, 36), "Indoor furnishings", 30)
    label(draw, (1255, 47), "3 x 3 assembly     /     45° model     /     16 px inventory", 15, QUIET, "rt")
    for index, spec in enumerate(SPECS):
        x, y = 25 + index % 3 * 414, 83 + index // 3 * 214
        draw.rectangle((x, y, x + 401, y + 202), fill=PANEL, outline=RULE)
        label(draw, (x + 13, y + 11), spec.en, 18)
        draw.rectangle((x + 12, y + 39, x + 199, y + 189), fill=WELL)
        draw.rectangle((x + 209, y + 39, x + 388, y + 189), fill=WELL)
        paste(sheet, mosaic(preview, states, spec), (x + 12, y + 39))
        sprite = preview.render([placed(states, spec.stem)], (111, 132), yaw=45, pitch=30, margin=6)
        paste(sheet, sprite, (x + 210, y + 49))
        checker(draw, x + 331, y + 85, 48)
        paste(sheet, icons[spec.key].resize((48, 48), NEAREST), (x + 331, y + 85))

    x, y = 25, 946
    draw.rectangle((x, y, 1255, 1094), fill=PANEL, outline=RULE)
    label(draw, (x + 14, y + 12), "Kang platform orientations", 17)
    label(draw, (x + 14, y + 39), "Edge and reed mat", 14, QUIET)
    for index, facing in enumerate(FACINGS):
        start = x + 270 + index * 238
        draw.rectangle((start, y + 11, start + 205, y + 136), fill=WELL)
        forward = {"south": (0, 1), "west": (-1, 0), "north": (0, -1), "east": (1, 0)}[facing]
        pair = [placed(states, "kang_mat", facing=facing),
                placed(states, "kang_edge", forward[0], 0, forward[1], facing=facing)]
        sprite = preview.render(pair, (177, 97), yaw=39, pitch=38, margin=3)
        paste(sheet, sprite, (start + 14, y + 14))
        label(draw, (start + 102, y + 117), facing.capitalize(), 13, QUIET, "mt")
    return sheet


def skin_uv(u, v, width, height, depth):
    top = u + depth
    left = top + width
    back = left + depth
    side = v + depth
    return {
        "up": (top, v, left, side),
        "down": (left, v, left + width, side),
        "west": (u, side, top, side + height),
        "south": (top, side, left, side + height),
        "east": (left, side, back, side + height),
        "north": (back, side, back + width, side + height),
    }


def load_steve(preview, vanilla):
    skin = vanilla.texture("entity/player/wide/steve")
    textures, elements = {}, []
    # Classic wide player proportions, at the same scale as the room blocks.
    parts = (
        ("head", (4, 24, 4), (8, 8, 8), (0, 0), (32, 0), 0.5),
        ("body", (4, 12, 6), (8, 12, 4), (16, 16), (16, 32), 0.25),
        ("right_arm", (0, 12, 6), (4, 12, 4), (40, 16), (40, 32), 0.25),
        ("left_arm", (12, 12, 6), (4, 12, 4), (32, 48), (48, 48), 0.25),
        ("right_leg", (4, 0, 6), (4, 12, 4), (0, 16), (0, 32), 0.25),
        ("left_leg", (8, 0, 6), (4, 12, 4), (16, 48), (0, 48), 0.25),
    )
    for part, start, size, inner, outer, inflate in parts:
        for layer, coordinates, extra in (("skin", inner, 0), ("overlay", outer, inflate)):
            surfaces = {}
            for direction, region in skin_uv(*coordinates, *size).items():
                strip = skin.crop(region)
                if not strip.getbbox():
                    continue
                slot = f"{part}_{layer}_{direction}"
                sprite = Image.new("RGBA", (16, 16))
                sprite.paste(strip)
                textures[slot] = f"preview:block/steve_{slot}"
                preview.textures[textures[slot]] = sprite
                surfaces[direction] = face((0, 0, *strip.size), slot)
            if surfaces:
                elements.append({
                    "from": [(value - extra) * 0.9375 for value in start],
                    "to": [(value + extent + extra) * 0.9375 for value, extent in zip(start, size)],
                    "faces": surfaces,
                })
    preview.models["preview:block/steve"] = {"textures": textures, "elements": elements}


def wall_glass(vanilla, x, y, z):
    rules = vanilla.json("blockstates/glass_pane")["multipart"]
    joins = {"east": "true", "west": "true", "north": "false", "south": "false"}
    return [
        (rule["apply"], (x, y, z)) for rule in rules
        if all(joins[direction] == value for direction, value in rule.get("when", {}).items())
    ]


def farmhouse(states, vanilla):
    objects = [vanilla_block("oak_planks", x, -1, z) for x in range(8) for z in range(4)]
    log = vanilla.json("blockstates/stripped_spruce_log")["variants"]
    for x in range(8):
        for y in range(4):
            if y == 3:
                objects.append((log["axis=x"], (x, y, -1)))
            elif x in (0, 4, 7):
                objects.append((log["axis=y"], (x, y, -1)))
            elif y == 0:
                objects.append(vanilla_block("stone_bricks", x, y, -1))
            elif y == 2 and x in (5, 6):
                objects.extend(wall_glass(vanilla, x, y, -1))
            else:
                objects.append(vanilla_block("smooth_sandstone", x, y, -1))
    for z in range(2):
        for y in range(3):
            material = "stone_bricks" if y == 0 else "smooth_sandstone"
            objects.append(vanilla_block(material, -1, y, z))
    for x in range(3):
        objects.extend((placed(states, "kang_mat", x, 0, 0, index=x),
                        placed(states, "kang_edge", x, 0, 1, index=2 - x)))
    objects.extend((
        placed(states, "kang_table", 1, 1, 0),
        placed(states, "corn_string", 1, 2, 0),
        placed(states, "chili_string", 2, 2, 0),
        placed(states, "tool_rack_garden", 5, 1, 0),
        placed(states, "tool_rack_harvest", 6, 1, 0),
        placed(states, "stone_trough", 6, 0, 2),
        placed(states, "straw_chicken_nest", 5, 0, 1),
        vanilla_block("crafting_table", 7, 0, 0),
        vanilla_block("lantern", 7, 1, 0),
        ({"model": "preview:block/steve", "y": 341}, (3.35, 0, 1.6)),
    ))
    return objects


def ancestral_hall(states, vanilla):
    objects = [vanilla_block("polished_andesite", x, -1, z) for x in range(5) for z in range(3)]
    log = vanilla.json("blockstates/stripped_spruce_log")["variants"]
    for x in range(5):
        for y in range(4):
            if y == 3:
                objects.append((log["axis=x"], (x, y, -1)))
            elif x in (0, 4):
                objects.append((log["axis=y"], (x, y, -1)))
            else:
                objects.append(vanilla_block("smooth_sandstone", x, y, -1))
    for x in range(1, 4):
        objects.append(vanilla_block("stone_bricks", x, 0, 0))
    objects.extend((
        placed(states, "shrine", 2, 1, 0),
        placed(states, "ancestor_tablet", 2, 1, 1),
        placed(states, "incense_altar", 2, 0, 1),
        vanilla_block("lantern", 1, 1, 0),
        vanilla_block("lantern", 3, 1, 0),
    ))
    return objects


def lifted_scene(sheet, preview, blocks, position, size, *, yaw, pitch):
    rendered = preview.render(blocks, size, yaw=yaw, pitch=pitch, margin=13)
    shadow = Image.new("RGBA", rendered.size, "#101512")
    shadow.putalpha(rendered.getchannel("A").filter(ImageFilter.GaussianBlur(6)).point(lambda px: px // 2))
    paste(sheet, shadow, (position[0], position[1] + 7))
    paste(sheet, rendered, position)


def scene_sheet(preview, states, vanilla):
    sheet = Image.new("RGB", (1192, 688), PAPER)
    draw = ImageDraw.Draw(sheet)
    label(draw, (26, 16), "REGIONMEMES  /  BEATJAP  /  R6", 13, GOLD)
    label(draw, (26, 37), "Farmhouse and ancestral hall", 29)
    for bounds, title in (((26, 84, 668, 556), "Farmhouse"), ((682, 84, 1166, 556), "Ancestral hall")):
        draw.rectangle(bounds, fill=PANEL, outline=RULE)
        label(draw, (bounds[0] + 15, bounds[1] + 12), title, 18)
    lifted_scene(sheet, preview, farmhouse(states, vanilla), (35, 111), (624, 432), yaw=26, pitch=26)
    lifted_scene(sheet, preview, ancestral_hall(states, vanilla), (689, 111), (470, 432), yaw=19, pitch=25)

    label(draw, (26, 582), "MINECRAFT 26.3", 13, GOLD)
    label(draw, (26, 603), "Vanilla references", 21)
    references = (("bricks", "Bricks"), ("stone_bricks", "Stone bricks"), ("oak_planks", "Oak planks"),
                  ("spruce_planks", "Spruce planks"), ("smooth_stone", "Smooth stone"))
    for index, (name, title) in enumerate(references):
        x = 214 + index * 192
        draw.rectangle((x, 573, x + 184, 660), fill=PANEL, outline=RULE)
        sprite = preview.render([vanilla_block(name, 0, 0, 0)], (74, 70), yaw=45, pitch=30, margin=3)
        paste(sheet, sprite, (x + 9, 582))
        label(draw, (x + 90, 616), title, 14, QUIET, "lm")
    return sheet


def main(client_jar):
    models, states, textures = build_assets()
    with ZipFile(client_jar) as jar:
        vanilla = Vanilla(jar)
        preview = Preview(vanilla, models, textures)
        icons = make_icons(preview, states, textures)
        contact = contact_sheet(preview, states, icons)
        load_steve(preview, vanilla)
        scene = scene_sheet(preview, states, vanilla)

    for key, image in textures.items():
        save_png(ASSETS / f"textures/block/{key}.png", image)
    for key, model in models.items():
        put_json(ASSETS / f"models/block/{key}.json", model)
    for spec in SPECS:
        key = spec.key
        put_json(ASSETS / f"blockstates/{key}.json", states[key])
        put_json(ASSETS / f"items/{key}.json",
                 {"model": {"type": "minecraft:model", "model": f"beatjap:item/{key}"}})
        put_json(ASSETS / f"models/item/{key}.json",
                 {"parent": "minecraft:item/generated", "textures": {"layer0": f"beatjap:item/{key}"}})
        save_png(ASSETS / f"textures/item/{key}.png", icons[key])
    put_json(MOD.parent / "_lang_fragment.json", {
        locale: {f"block.beatjap.{spec.key}": getattr(spec, attribute) for spec in SPECS}
        for locale, attribute in (("zh_cn", "zh"), ("en_us", "en"))
    })
    save_png(OUTPUT / "gap_r6.png", contact)
    save_png(OUTPUT / "gap_r6_scene.png", scene)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR)
    main(parser.parse_args().client_jar)
