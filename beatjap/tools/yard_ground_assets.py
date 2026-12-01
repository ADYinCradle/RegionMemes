"""Generate the R4 yard blocks, inventory sprites, and Minecraft 26.3 previews."""

import random
import runpy
from argparse import ArgumentParser
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFilter


TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
ASSETS = TOOLS.parent / "src/main/resources/assets/beatjap"
CLIENT_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
PREVIEWS = ROOT / "_preview"
PREFIX = "r4_yard_"
SIDES = ("north", "south", "west", "east")
FACINGS = ("north", "east", "south", "west")
LOOSE_PILES = ("straw_pile", "corn_pile")
FULL = (0, 0, 16, 16)
NEAREST = Image.Resampling.NEAREST

# Share the existing block model renderer and Steve skin mapping under python -I.
ROOF = runpy.run_path(str(TOOLS / "farm_roof_assets.py"))
Vanilla, Preview = ROOF["Vanilla"], ROOF["Preview"]
put_json, save_png = ROOF["put_json"], ROOF["save_png"]
face, box = ROOF["face"], ROOF["box"]
label, paste, panel = ROOF["label"], ROOF["paste"], ROOF["panel"]
BG, MUTED, GOLD = ROOF["BG"], ROOF["MUTED"], ROOF["GOLD"]
vanilla_model = ROOF["vanilla_model"]


@dataclass(frozen=True)
class Spec:
    name: str
    zh: str
    en: str
    shape: str
    tiles: tuple

    @property
    def id(self):
        return PREFIX + self.name

    def texture(self, slot):
        return self.id + "_" + slot


SPECS = (
    Spec("bamboo_fence", "竹篱笆", "Bamboo Fence", "fence", ("stem", "rail", "end")),
    Spec("branch_fence", "树枝篱笆", "Branch Fence", "fence", ("stem", "rail", "end")),
    Spec("tile_capped_wall", "压瓦土院墙墙头", "Tile-Capped Earth Wall", "wall", ("earth", "tile", "ridge")),
    Spec("packed_dirt_path", "土路（压实）", "Packed Dirt Path", "path", ("top", "side")),
    Spec("gravel_dirt_path", "土路（碎石）", "Gravel Dirt Path", "path", ("top", "side")),
    Spec("threshing_floor", "晒场夯土地面", "Rammed-Earth Threshing Floor", "floor", ("top", "side")),
    Spec("straw_pile", "草垛", "Loose Straw Pile", "pile", ("top", "side")),
    Spec("firewood_stack", "柴垛", "Firewood Stack", "facing_pile", ("bark", "ends")),
    Spec("corn_pile", "玉米垛", "Corn Pile", "pile", ("top", "side")),
    Spec("burlap_sack_pile", "麻袋堆", "Burlap Sack Pile", "pile", ("top", "cloth", "tie")),
)


def tile(color):
    return Image.new("RGBA", (16, 16), color)


def stamp(image, x, y, rows, palette):
    """Wrap a cluster across tile edges so the boundary has no special pixels."""
    for dy, row in enumerate(rows):
        for dx, texel in enumerate(row):
            if texel != ".":
                image.putpixel(((x + dx) % 16, (y + dy) % 16), palette[int(texel)])


def colors(*hex_values):
    return [tuple(bytes.fromhex(value)) + (255,) for value in hex_values]


EARTH = {
    "packed_dirt_path": colors("a09270", "968767", "aa9a78", "b2a180", "8d8062"),
    "gravel_dirt_path": colors("9d9075", "93866e", "a6997d", "b1a285", "897e66"),
    "threshing_floor": colors("b49770", "aa8d68", "bea17a", "c5a77e", "a28662"),
    "wall": colors("aa825a", "9b744f", "b28a63", "bd9469", "926f4e"),
}
STONE = colors("938e7e", "837e71", "aaa594", "b8ac96", "797466")


def ground_surface(name, seed):
    rng = random.Random(seed)
    palette = EARTH[name]
    image = tile(palette[0])
    for shape, count in (
        ((".11.", "1112", ".122"), 7),
        ((".222", "222.", ".21."), 6),
        (("..1.", ".11.", "11.."), 7),
        (("233", "21."), 4),
        (("44",), 4),
    ):
        for _ in range(count):
            stamp(image, rng.randrange(16), rng.randrange(16), shape, palette)
    if name == "gravel_dirt_path":
        # Angular chips lie in the earth, with highlights offset from their shadows.
        for x, y, chip in (
            (1, 2, ("220", "101")), (7, 5, (".20", "204", ".1.")),
            (13, 11, ("20", "01")), (2, 10, ("2", "1")),
            (9, 14, (".22", "201", ".4.")), (14, 1, ("20", "1.")),
            (4, 13, ("21",)), (1, 6, ("0",)), (11, 8, ("2",)),
        ):
            stamp(image, x + rng.randrange(-2, 3), y + rng.randrange(-2, 3), chip, STONE)
    return image


def soil_side(name, seed):
    path = name.endswith("path")
    image = ground_surface("wall" if path else name, seed)
    palette = EARTH["wall" if path else name]
    draw = ImageDraw.Draw(image)
    for x, y, end in ((-2, 3, 4), (6, 4, 12), (13, 3, 18), (1, 8, 7), (10, 9, 15),
                      (-2, 12, 3), (5, 13, 11), (13, 12, 18)):
        draw.line((x, y, end, y), fill=palette[1])
        draw.line((x + 1, y - 1, end - 1, y - 1), fill=palette[2])
    if path:
        # An exposed, compressed shoulder at the rim of the lowered path.
        palette = EARTH[name]
        draw.rectangle((0, 0, 15, 2), fill=palette[0])
        for x, y, shape in ((0, 1, ("222.", "...1")), (5, 1, (".22221", "11..1.")),
                            (12, 1, ("2222", "1..1")), (9, 3, ("11..0",))):
            stamp(image, x, y, shape, palette)
    return image


def bamboo_tiles():
    palette = colors("a5995c", "837947", "bbb071", "cfc083", "6d6744")
    stem = tile(palette[0])
    draw = ImageDraw.Draw(stem)
    for x, color, y0, y1 in ((0, 1, 0, 15), (2, 2, 0, 15), (3, 2, 3, 10),
                              (4, 3, 0, 7), (7, 1, 6, 15), (9, 2, 0, 4),
                              (11, 2, 8, 15), (13, 1, 0, 15), (15, 4, 0, 15)):
        draw.line((x, y0, x, y1), fill=palette[color])
    for y in (5, 12):
        draw.line((0, y, 15, y), fill=palette[1])
        draw.line((2, y - 1, 12, y - 1), fill=palette[3])
        draw.point([(0, y), (14, y), (15, y)], fill=palette[4])

    rail = tile(palette[0])
    draw = ImageDraw.Draw(rail)
    draw.rectangle((0, 0, 15, 4), fill=palette[2])
    draw.rectangle((0, 11, 15, 15), fill=palette[1])
    for x in (3, 12):
        draw.line((x, 1, x, 14), fill=palette[1])
        draw.line((x + 1, 2, x + 1, 11), fill=palette[3])
    draw.line((5, 6, 10, 6), fill=palette[2])

    end = tile(palette[2])
    draw = ImageDraw.Draw(end)
    draw.rectangle((1, 1, 14, 14), outline=palette[1], width=2)
    draw.rectangle((4, 4, 11, 11), fill=palette[4])
    draw.line((5, 10, 10, 10), fill=palette[1])
    return stem, rail, end


def branch_tiles():
    palette = colors("806344", "6d533a", "937350", "a7835a", "5b4935")
    stem = tile(palette[0])
    draw = ImageDraw.Draw(stem)
    for points, index, width in (
        (((0, 0), (1, 6), (0, 15)), 1, 2), (((3, 0), (3, 7), (4, 15)), 2, 2),
        (((6, 0), (7, 4), (6, 8), (6, 13)), 1, 1), (((9, 5), (9, 15)), 2, 2),
        (((12, 0), (11, 4), (12, 8), (12, 15)), 1, 2), (((15, 0), (14, 9), (15, 15)), 4, 1),
        (((4, 8), (4, 12), (5, 14)), 3, 1), (((10, 2), (11, 4), (10, 6)), 4, 1),
    ):
        draw.line(points, fill=palette[index], width=width)
    draw.point((11, 5), fill=palette[3])
    rail = stem.transpose(Image.Transpose.ROTATE_90)
    draw = ImageDraw.Draw(rail)
    draw.line((0, 3, 5, 3, 8, 5, 12, 5, 15, 4), fill=palette[2], width=2)
    end = tile(palette[1])
    draw = ImageDraw.Draw(end)
    draw.polygon(((3, 1), (10, 1), (14, 4), (14, 10), (10, 14), (3, 14), (1, 10), (1, 4)),
                 fill=palette[2])
    draw.line((4, 4, 9, 4, 11, 7, 10, 10, 5, 10, 3, 8), fill=palette[3], width=2)
    draw.line((7, 6, 8, 9, 11, 11), fill=palette[4])
    return stem, rail, end


def wall_tiles():
    soil = soil_side("wall", 416)
    dark, base, light, clay = "#515752", "#666e66", "#787e73", "#8a897a"
    cap = tile(base)
    ridge = tile(base)
    cap_draw, ridge_draw = ImageDraw.Draw(cap), ImageDraw.Draw(ridge)
    for y, stripe in enumerate((base, light, light, base, dark, base, base, dark,
                                 dark, base, base, dark, base, light, light, base)):
        cap_draw.line((0, y, 15, y), fill=stripe)
        ridge_draw.line((0, y, 15, y), fill=light if stripe == dark else base)
    draw = ImageDraw.Draw(cap)
    for x in (2, 13):
        draw.line((x, 0, x, 15), fill=dark)
        for y in (1, 6, 9, 14):
            draw.point((x, y), fill=light)
    for y, x in ((2, 6), (5, 10), (10, 5), (13, 9)):
        draw.line((x, y, x + 2, y), fill=clay if y in (2, 13) else light)
    draw = ImageDraw.Draw(ridge)
    draw.rectangle((5, 0, 10, 15), fill=light)
    for y in (3, 4, 11, 12):
        draw.line((5, y, 10, y), fill=base)
    draw.line((5, 0, 5, 15), fill=clay)
    draw.line((10, 0, 10, 15), fill=base)
    return soil, cap, ridge


def straw_tile(seed, top):
    rng = random.Random(seed)
    palette = colors("bea163", "ab8e54", "c9ac6c", "d5b976", "9e804d")
    image = tile(palette[0] if top else palette[1])
    for shape, count in ((("...222.", ".222...", "22.....", "......."), 6),
                         (("....11", "..11..", "11...."), 6),
                         (("222", "..22", "...2"), 7),
                         (("...3", ".33.", "3..."), 6),
                         (("..44", "44.."), 4), (("33",), 4)):
        for _ in range(count):
            x, y = rng.randrange(16), rng.randrange(16)
            pattern = shape if rng.randrange(3) else tuple(row[::-1] for row in shape)
            stamp(image, x, y, pattern, palette)
    return image


def firewood_tiles():
    bark = tile("#886745")
    draw = ImageDraw.Draw(bark)
    for start, end, x, joint in (
        (0, 4, 1, 7), (5, 8, 5, 3), (9, 12, 9, 11), (13, 15, 14, 5),
    ):
        draw.rectangle((start, 0, end, 15), fill="#8d6b49")
        draw.line((start, 0, start, 15), fill="#654c37")
        draw.line((x, 0, x, joint, min(x + 1, end), joint + 2, min(x + 1, end), 15),
                  fill="#a38056")
        draw.line((end, joint, end, min(joint + 4, 15)), fill="#76583f")
    side = tile("#604d36")
    draw = ImageDraw.Draw(side)
    for x, y, w, h, fill in (
        (0, 1, 4, 7, "#b9854b"), (5, 0, 6, 7, "#bc9360"), (11, 1, 5, 7, "#aa804f"),
        (0, 9, 5, 7, "#ba8f57"), (5, 8, 6, 8, "#c59a62"), (11, 9, 5, 7, "#b08654"),
    ):
        r, b = x + w - 1, y + h - 1
        draw.polygon(((x + 1, y), (r - 1, y), (r, y + 2), (r, b - 1),
                      (r - 1, b), (x + 1, b), (x, b - 1), (x, y + 2)), fill=fill)
        draw.line((x + 1, y + 1, r - 1, y + 1, r, y + 2), fill="#d1ad75")
        draw.line((x + 1, b - 1, r - 1, b - 1), fill="#8e6645")
        draw.line((x + 1, y + 3, x + 1, b - 2, r - 1, b - 2), fill="#a2774e")
        draw.point((x + w // 2, y + 3), fill="#866140")
    return bark, side


def corn_tile(seed, top):
    rng = random.Random(seed)
    image = tile("#aa9560" if top else "#958252")
    husk = colors("9b8857", "b3a26c", "c1af79", "88764c")
    for x, y, shape in (
        (0, 1, ("....1", "..11.", "11...", "3....")), (9, 4, ("...2", ".11.", "10..")),
        (4, 7, ("22..", ".110", "..3.")), (13, 12, (".22.", "11..", "3...")),
        (7, 12, ("..11", "11..", ".33.")), (0, 9, ("2...", ".11.", "..03")),
        (11, 0, ("..1", "01.", "3..")), (2, 14, ("..2", "11.", "30.")),
    ):
        stamp(image, x, y, shape, husk)
    ear = colors("ae7b42", "ce974d", "e5b964", "f1ca73", "b5a16a")
    locations = ((0, 0), (8, 1), (13, 6), (4, 6), (8, 11), (0, 11)) if top else (
        (0, 1), (8, 0), (12, 6), (2, 6), (6, 10), (12, 12), (0, 12),
    )
    patterns = (
        ("..23.", ".322.", ".2321", "23210", "22104", ".014.", "..4.."),
        ("..222...", ".323221.", "12223210", ".1121104", "...00044"),
        ("...23.", "..3221", ".23210", "221104", ".0104.", "..44.."),
    )
    for i, (x, y) in enumerate(locations):
        pattern = patterns[i % len(patterns)]
        if (i + seed) % 2 == 0:
            pattern = tuple(row[::-1] for row in pattern)
        stamp(image, x + rng.randrange(-1, 2), y + rng.randrange(-1, 2), pattern, ear)
    return image


def burlap_tiles():
    edge, shadow, cloth, lit, stitch, twine = "#917240", "#a78a4e", "#bd9e5f", "#d0b477", "#dac18a", "#775e39"
    side = tile(cloth)
    draw = ImageDraw.Draw(side)
    draw.polygon(((0, 0), (5, 0), (3, 3), (2, 7), (2, 12), (5, 15), (0, 15)), fill=shadow)
    draw.polygon(((12, 0), (15, 0), (15, 15), (10, 15), (13, 11), (13, 5)), fill=shadow)
    draw.line((0, 2, 0, 13, 2, 15, 13, 15, 15, 13), fill=edge)
    draw.polygon(((6, 2), (10, 1), (12, 4), (12, 8), (10, 9), (10, 6), (7, 4)), fill=lit)
    draw.line((3, 12, 4, 13, 7, 13), fill=lit)
    for x, y, size in ((5, 5, 4), (6, 8, 5), (3, 10, 3), (8, 11, 3), (11, 13, 2), (3, 3, 2)):
        draw.line((x, y, x + size - 1, y), fill=shadow)
        draw.point((x + 1, y - 1), fill=stitch)
    top = tile(cloth)
    draw = ImageDraw.Draw(top)
    draw.polygon(((1, 4), (4, 1), (11, 1), (14, 4), (14, 11), (11, 14), (4, 14), (1, 11)),
                 fill=lit)
    for points in (((2, 11), (5, 9), (6, 7)), ((10, 7), (12, 9), (14, 9)),
                   ((6, 6), (5, 4), (5, 2)), ((8, 9), (8, 12), (10, 14))):
        draw.line(points, fill=shadow, width=1)
    draw.rectangle((5, 6, 10, 10), fill=cloth)
    tie = tile(lit)
    draw = ImageDraw.Draw(tie)
    draw.rectangle((0, 7, 15, 12), fill=twine)
    draw.rectangle((0, 7, 15, 8), fill=edge)
    draw.line((2, 2, 3, 6), fill=cloth, width=3)
    draw.line((10, 1, 11, 6), fill=stitch, width=3)
    return top, side, tie


def textures():
    treatments = {
        "bamboo_fence": bamboo_tiles(), "branch_fence": branch_tiles(),
        "tile_capped_wall": wall_tiles(), "straw_pile": (straw_tile(441, True), straw_tile(442, False)),
        "firewood_stack": firewood_tiles(), "corn_pile": (corn_tile(447, True), corn_tile(448, False)),
        "burlap_sack_pile": burlap_tiles(),
    }
    alternates = {
        "straw_pile": (straw_tile(443, True), straw_tile(444, False)),
        "corn_pile": (corn_tile(450, True), corn_tile(451, False)),
    }
    images = {}
    for index, spec in enumerate(SPECS):
        if spec.shape in ("floor", "path"):
            seed = 420 + index * 11
            treatments[spec.name] = (ground_surface(spec.name, seed), soil_side(spec.name, seed + 4))
            for variant in range(1, 3):
                images[spec.texture(f"top_{variant + 1}")] = ground_surface(spec.name, seed + variant)
        for slot, image in zip(spec.tiles, treatments[spec.name]):
            images[spec.texture(slot)] = image
        if spec.name in alternates:
            for slot, image in zip(spec.tiles, alternates[spec.name]):
                images[spec.texture(slot + "_2")] = image
    return images


def model(spec, elements, particle=None):
    slots = {slot: "beatjap:block/" + spec.texture(slot) for slot in spec.tiles}
    return {"parent": "minecraft:block/block",
            "textures": {"particle": "#" + (particle or spec.tiles[0]), **slots},
            "elements": elements}


def cuboid(start, end, side, top, *, front=None, vertical_uv=FULL):
    faces = dict.fromkeys(SIDES, (side, vertical_uv))
    faces.update(up=(top, FULL), down=(side, FULL))
    if front:
        faces.update(north=(front, vertical_uv), south=(front, vertical_uv))
    return box(start, end, faces)


def fence_geometry(spec, vanilla):
    bamboo = spec.name == "bamboo_fence"
    shape = vanilla.json("models/block/fence_post")["elements"][0]
    start, end = shape["from"], shape["to"]
    post = cuboid(start, end, "stem", "end")
    post["faces"]["down"] = face("end")
    for side in ("up", "down"):
        post["faces"][side]["cullface"] = side

    rails = []
    for number, segment in enumerate(vanilla.json("models/block/fence_side")["elements"]):
        (x0, y0, z0), (x1, y1, _) = segment["from"], segment["to"]
        depth = 6.25
        if bamboo:
            y0 += 1
            y1 -= 0.25
        elif number == 1:
            y1 -= 0.5
            x0 -= 0.5
        rail = box((x0, y0, z0), (x1, y1, depth), {
            "west": ("rail", (1, 2, 15, 14)), "east": ("rail", (15, 2, 1, 14)),
            "up": ("rail", (2, 1, 6, 15)), "down": ("rail", (9, 1, 13, 15)),
            "north": ("end", FULL),
        })
        rail["faces"]["north"]["cullface"] = "north"
        rails.append(rail)
    if bamboo:
        peg = cuboid((7.35, 2, 2.0), (8.65, 15.75, 3.6), "stem", "end")
    else:
        peg = cuboid((8.25, 4, 2.6), (9.5, 13, 4.2), "stem", "end")
        peg["rotation"] = {"origin": [9, 8.5, 3.4], "axis": "x", "angle": 22.5}
    return {"_post": model(spec, [post]), "_side": model(spec, [*rails, peg])}


def wall_layer(start, end, slot, *, arm=False, base=False):
    (x0, y0, z0), (x1, y1, z1) = start, end
    faces = {
        "north": (slot, (16 - x1, 16 - y1, 16 - x0, 16 - y0)),
        "south": (slot, (x0, 16 - y1, x1, 16 - y0)),
        "west": (slot, (z0, 16 - y1, z1, 16 - y0)),
        "east": (slot, (16 - z1, 16 - y1, 16 - z0, 16 - y0)),
        "down": (slot, (x0, 16 - z1, x1, 16 - z0)),
    }
    if not base:
        faces["up"] = (slot, (x0, z0, x1, z1))
    element = box(start, end, faces)
    if arm:
        element["faces"]["north"]["cullface"] = "north"
    if base:
        element["faces"]["down"]["cullface"] = "down"
    if y1 == 16 and not base:
        element["faces"]["up"]["cullface"] = "up"
    return element


def wall_geometry(spec, vanilla):
    parts = {}
    for suffix, template in (("_post", "post"), ("_side", "side"), ("_side_tall", "side_tall")):
        arm = suffix != "_post"
        shape = vanilla.json("models/block/template_wall_" + template)["elements"][0]
        start = shape["from"]
        x1, height, z1 = shape["to"]
        # Keep the mortar edge and cover tiles above the packed-earth core.
        # A raised center cap covers both arms where a WallBlock creates a corner.
        if suffix == "_side_tall":
            height -= 0.5
        apron = ((3, 0), (13, z1)) if arm else ((1.5, 1.5), (14.5, 14.5))
        crest = ((6, 0), (10, z1)) if arm else ((4, 4), (12, 12))
        (ax0, az0), (ax1, az1) = apron
        (cx0, cz0), (cx1, cz1) = crest
        zone = ((height - 2.5), (height - 1))
        elements = [
            wall_layer(start, (x1, zone[0], z1), "earth", arm=arm, base=True),
            wall_layer((ax0, zone[0], az0), (ax1, zone[1], az1), "tile", arm=arm),
            wall_layer((cx0, zone[1], cz0), (cx1, height, cz1), "ridge", arm=arm),
        ]
        parts[suffix] = model(spec, elements)
    return parts


def pile_geometry(spec):
    if spec.name == "straw_pile":
        return [
            cuboid((0.5, 0, 0.75), (15.5, 3, 15.25), "side", "top", vertical_uv=(0, 10, 16, 16)),
            cuboid((1.25, 3, 1.25), (10.75, 9.25, 13.75), "side", "top", vertical_uv=(0, 1, 16, 10)),
            cuboid((10.5, 3, 2.25), (14.5, 6.5, 14.5), "side", "top", vertical_uv=(4, 7, 16, 12)),
        ]
    if spec.name == "firewood_stack":
        courses = []
        for start, end, crop in (
            ((0.75, 0, 0.75), (15.25, 6.25, 15.25), (0, 8, 16, 16)),
            ((2, 6.25, 1.5), (13.75, 12, 15.5), (0, 0, 16, 8)),
        ):
            part = cuboid(start, end, "bark", "bark", front="ends", vertical_uv=crop)
            for direction in ("west", "east"):
                part["faces"][direction] = {**face("bark"), "rotation": 90}
            courses.append(part)
        return courses
    if spec.name == "corn_pile":
        return [
            cuboid((1, 0, 2.5), (15, 5.25, 14.75), "side", "top", vertical_uv=(0, 7, 16, 16)),
            cuboid((1.75, 5.25, 2), (12.75, 11.25, 11.25), "side", "top", vertical_uv=(2, 0, 16, 10)),
        ]

    sacks = []
    for x0, z0, x1, z1, height in ((4.5, 0.5, 12, 7.75, 13.5),
                                    (0.5, 7.5, 7.75, 15.25, 10),
                                    (8, 7.25, 15.5, 14.75, 11.75)):
        x, z = (x0 + x1) / 2, (z0 + z1) / 2
        sacks.extend((
            cuboid((x0, 0, z0), (x1, height - 1.25, z1), "cloth", "top"),
            cuboid((x0 + 0.6, height - 1.25, z0 + 0.6),
                   (x1 - 0.6, height, z1 - 0.6), "top", "top"),
            cuboid((x - 1.15, height, z - 1.15), (x + 1.15, height + 1.75, z + 1.15), "tie", "top"),
        ))
    return sacks


def config(model_id, **rotation):
    return {"model": "beatjap:block/" + model_id, **rotation}


def multipart_state(vanilla, spec, template):
    source = vanilla.json("blockstates/" + template)["multipart"]
    parts = []
    for part in source:
        choice = part["apply"]
        suffix = choice["model"].removeprefix("minecraft:block/" + template)
        # The bamboo nodes, wood grain, and tile courses turn with the connected arm.
        apply = config(spec.id + suffix, **{key: choice[key] for key in ("x", "y") if key in choice})
        parts.append({**part, "apply": apply})
    return {"multipart": parts}


def block_assets(vanilla):
    models, states = {}, {}
    path_model = vanilla.json("models/block/dirt_path")
    path_rotations = vanilla.json("blockstates/dirt_path")["variants"][""]
    facing = vanilla.json("blockstates/loom")["variants"]
    for spec in SPECS:
        if spec.shape in ("fence", "wall"):
            if spec.shape == "fence":
                geometry = fence_geometry(spec, vanilla)
                template = "oak_fence"
            else:
                geometry = wall_geometry(spec, vanilla)
                template = "brick_wall"
            models.update({spec.id + suffix: entry for suffix, entry in geometry.items()})
            states[spec.id] = multipart_state(vanilla, spec, template)
            continue
        if spec.shape in ("path", "floor"):
            source = (path_model if spec.shape == "path" else
                      {"parent": "minecraft:block/cube_bottom_top"})
            choices = []
            for suffix in ("", "_2", "_3"):
                name = spec.id + suffix
                top = spec.texture("top" + suffix)
                side = spec.texture("side")
                models[name] = {**source, "textures": {
                    "top": "beatjap:block/" + top, "side": "beatjap:block/" + side,
                    "bottom": "minecraft:block/dirt",
                }}
                for rotation in path_rotations:
                    choices.append({**rotation, **config(name)})
            states[spec.id] = {"variants": {"": choices}}
            continue
        original = model(spec, pile_geometry(spec))
        models[spec.id] = original
        if spec.shape == "facing_pile":
            variants = {key: {**entry, **config(spec.id)} for key, entry in facing.items()}
        else:
            ids = [spec.id]
            if spec.name in LOOSE_PILES:
                alternate = spec.id + "_2"
                replacement = {slot: "beatjap:block/" + spec.texture(slot + "_2") for slot in spec.tiles}
                models[alternate] = {**original, "textures": {**original["textures"], **replacement}}
                ids.append(alternate)
            variants = {"": [{**entry, **config(name)} for name in ids for entry in path_rotations]}
        states[spec.id] = {"variants": variants}
    return models, states


def connected(state, directions, *, post=True, tall=()):
    properties = {"up": "true" if post else "false"}
    for direction in directions:
        properties[direction] = ("true", "tall" if direction in tall else "low")
    return [part["apply"] for part in state["multipart"]
            if all(value in properties.get(key, ())
                   for key, value in part.get("when", {}).items())]


def placed(state, position=(0, 0, 0), *, index=0, facing="north"):
    variants = state["variants"]
    choices = variants.get("")
    if choices is None:
        choice = variants["facing=" + facing]
    else:
        choice = choices[index % len(choices)]
    return choice, position


def display_blocks(spec, state):
    if spec.shape in ("fence", "wall"):
        directions = ("north", "south") if spec.shape == "wall" else ("east", "south")
        return [(entry, (0, 0, 0)) for entry in connected(state, directions)]
    facing = "east" if spec.shape == "facing_pile" else "north"
    return [placed(state, facing=facing)]


def repeat_tiles(spec, tiles):
    primary = {"fence": "stem", "wall": "tile", "facing_pile": "ends"}.get(spec.shape, "top")
    options = [tiles[spec.texture(primary)]]
    if spec.shape in ("path", "floor"):
        options.extend((tiles[spec.texture("top_2")], tiles[spec.texture("top_3")]))
    elif spec.name in LOOSE_PILES:
        options.append(tiles[spec.texture("top_2")])
    collage = Image.new("RGBA", (48, 48))
    for i, index in enumerate((0, 1, 0, 2, 0, 2, 1, 2, 1)):
        texture = options[index % len(options)]
        if len(options) > 1 or spec.shape == "pile":
            texture = texture.rotate(90 * ((i * 5 + index) % 4))
        collage.paste(texture, (i % 3 * 16, i // 3 * 16))
    return collage.resize((144, 144), NEAREST)


def inventory_cell(draw, x, y):
    draw.rectangle((x, y, x + 61, y + 61), fill="#899080")
    draw.rectangle((x + 2, y + 2, x + 61, y + 61), fill="#b9bdad")
    draw.rectangle((x + 2, y + 2, x + 59, y + 59), fill="#767e72")


def sheet_preview(preview, states, tiles, icons):
    sheet = Image.new("RGB", (1336, 930), BG)
    draw = ImageDraw.Draw(sheet)
    label(draw, "REGIONMEMES  /  BEATJAP", (22, 17), 14, GOLD)
    label(draw, "R4  Yard ground & storage", (22, 40), 32)
    label(draw, "45° block views  /  3 x 3 texture repeats  /  16 px inventory sprites",
          (1310, 53), 15, MUTED, "rt")
    for i, spec in enumerate(SPECS):
        x, y = 22 + i % 5 * 260, 88 + i // 5 * 350
        panel(draw, (x, y, x + 250, y + 337))
        label(draw, spec.en, (x + 12, y + 13), 15)
        image = preview.render(display_blocks(spec, states[spec.id]), (224, 137), margin=7)
        paste(sheet, image, (x + 13, y + 37))
        draw.line((x + 12, y + 175, x + 238, y + 175), fill="#414b44")
        paste(sheet, repeat_tiles(spec, tiles), (x + 12, y + 185))
        inventory_cell(draw, x + 173, y + 216)
        paste(sheet, icons[spec.id].resize((48, 48), NEAREST), (x + 180, y + 223))
        label(draw, "Inventory", (x + 204, y + 289), 13, MUTED, "mt")

    wall_id, wood_id = PREFIX + "tile_capped_wall", PREFIX + "firewood_stack"
    for name, title, x0 in ((wall_id, "Wall arms", 22), (wood_id, "Firewood facing", 672)):
        panel(draw, (x0, 792, x0 + 640, 908))
        label(draw, title, (x0 + 13, 804), 15, GOLD)
        for i, direction in enumerate(FACINGS):
            x = x0 + 118 + i * 123
            if name == wall_id:
                blocks = [(entry, (0, 0, 0)) for entry in connected(states[name], (direction,))]
            else:
                blocks = [placed(states[name], facing=direction)]
            paste(sheet, preview.render(blocks, (90, 79), margin=5), (x, 797))
            label(draw, direction.capitalize(), (x + 45, 882), 12, MUTED, "mt")
    return sheet


def layout(preview, states):
    rng = random.Random(457)
    blocks = []
    grass = {"model": "preview:block/grass"}
    packed, gravel, floor = (states[PREFIX + name] for name in
                             ("packed_dirt_path", "gravel_dirt_path", "threshing_floor"))
    # One open farmyard surrounded by a narrow verge and a capped L-shaped wall.
    for z in range(8):
        for x in range(10):
            if (x, z) in ((0, 7), (9, 7), (0, 0), (9, 0)):
                continue
            position = (x, -1, z)
            if z >= 4 and x in (4, 5):
                road = gravel if z in (6, 7) or (x, z) == (5, 5) else packed
                blocks.append(placed(road, position, index=rng.randrange(12)))
            elif 1 <= x <= 8 and 1 <= z <= 6:
                blocks.append(placed(floor, position, index=rng.randrange(12)))
            else:
                blocks.append((grass, position))

    wall_spec = next(spec for spec in SPECS if spec.name == "tile_capped_wall")
    base_model = "preview:block/earth_base"
    texture = "beatjap:block/" + wall_spec.texture("earth")
    preview.models[base_model] = {
        "textures": {"earth": texture},
        "elements": [cuboid((0, 0, 4), (16, 16, 12), "earth", "earth")],
    }
    wall = states[wall_spec.id]
    for x in range(1, 9):
        pos = (x, 1, 1)
        if x < 8:
            blocks.append(({"model": base_model}, (x, 0, 1)))
        directions = ("east",) if x == 1 else ("west", "south") if x == 8 else ("west", "east")
        blocks.extend((entry, pos) for entry in connected(wall, directions, post=x in (1, 8)))
    blocks.append(({"model": base_model, "y": 90}, (8, 0, 1)))
    blocks.append(({"model": base_model, "y": 90}, (8, 0, 2)))
    blocks.extend((entry, (8, 1, 2)) for entry in connected(wall, ("north", "south"), post=False))
    blocks.extend((entry, (8, 0, 3)) for entry in connected(wall, ("north",)))

    for name, x_start, x_end, z in (
        ("bamboo_fence", 0, 2, 5), ("branch_fence", 6, 8, 6),
    ):
        for x in range(x_start, x_end + 1):
            directions = tuple(side for side, joins in (("west", x > x_start), ("east", x < x_end))
                               if joins)
            blocks.extend((entry, (x, 0, z)) for entry in connected(states[PREFIX + name], directions))

    for name, position, facing, index in (
        ("straw_pile", (1.45, 0, 3.3), "north", 0),
        ("straw_pile", (2.4, 0, 2.95), "north", 6),
        ("firewood_stack", (5.1, 0, 1.65), "north", 0),
        ("firewood_stack", (6.1, 0, 1.65), "north", 0),
        ("corn_pile", (6.0, 0, 3.35), "north", 1),
        ("corn_pile", (7.0, 0, 3.35), "north", 6),
        ("burlap_sack_pile", (6.4, 0, 4.8), "north", 3),
    ):
        blocks.append(placed(states[PREFIX + name], position, index=index, facing=facing))

    for name, position in (
        ("hay_block", (0.1, 0, 2.35)), ("cobblestone", (2.95, 0, 1.5)),
        ("spruce_planks", (3.95, 0, 1.5)), ("lantern", (3.95, 1, 1.5)),
        ("stone_bricks", (8.95, 0, 3.65)), ("oak_planks", (8.95, 0, 4.65)),
        ("short_grass", (0, 0, 1.5)), ("short_grass", (0, 0, 6.5)),
        ("short_grass", (9, 0, 5)), ("short_grass", (8.8, 0, 1)),
    ):
        entry = {"model": "preview:block/short_grass"} if name == "short_grass" else vanilla_model(name)
        blocks.append((entry, position))
    blocks.append((ROOF["add_steve"](preview), (3.8, 0, 3.9)))
    return blocks


def scene_preview(preview, states):
    ROOF["preview_grass"](preview)
    scene = preview.render(layout(preview, states), (1266, 637), yaw=-35, pitch=34, margin=18)
    sheet = Image.new("RGB", (1336, 912), BG)
    draw = ImageDraw.Draw(sheet)
    label(draw, "REGIONMEMES  /  BEATJAP    ·    R4", (22, 17), 14, GOLD)
    label(draw, "A farmhouse threshing yard", (22, 40), 34)
    label(draw, "Courtyard wall  /  village paths  /  crop storage", (1314, 56), 16, MUTED, "rt")
    panel(draw, (22, 90, 1314, 748), "#2e3932")
    shadow = Image.new("RGBA", scene.size, "#122018")
    shadow.putalpha(scene.getchannel("A").filter(ImageFilter.GaussianBlur(12)).point(lambda a: a // 2))
    paste(sheet, shadow, (35, 115))
    paste(sheet, scene, (35, 94))

    label(draw, "MINECRAFT 26.3", (22, 779), 14, GOLD)
    label(draw, "Vanilla references", (22, 803), 22)
    for i, (name, title) in enumerate((
        ("oak_planks", "Oak Planks"), ("spruce_planks", "Spruce Planks"),
        ("brick_wall_inventory", "Brick Wall"), ("dirt_path", "Dirt Path"),
        ("hay_block", "Hay Bale"), ("oak_log", "Oak Log"),
        ("lantern", "Lantern"),
    )):
        x = 212 + i * 158
        panel(draw, (x, 766, x + 145, 888))
        image = preview.render([(vanilla_model(name), (0, 0, 0))], (85, 82), margin=5)
        paste(sheet, image, (x + 30, 772))
        label(draw, title, (x + 72, 861), 14, MUTED, "mt")
    return sheet


def write_assets(models, states, tiles, icons):
    for name, image in tiles.items():
        save_png(ASSETS / f"textures/block/{name}.png", image)
    for name, block in models.items():
        put_json(ASSETS / f"models/block/{name}.json", block)
    for spec in SPECS:
        name = spec.id
        put_json(ASSETS / f"blockstates/{name}.json", states[name])
        put_json(ASSETS / f"models/item/{name}.json",
                 {"parent": "minecraft:item/generated", "textures": {"layer0": "beatjap:item/" + name}})
        put_json(ASSETS / f"items/{name}.json",
                 {"model": {"type": "minecraft:model", "model": "beatjap:item/" + name}})
        save_png(ASSETS / f"textures/item/{name}.png", icons[name])
    put_json(ROOT / "_lang_fragment.json", {
        locale: {"block.beatjap." + spec.id: getattr(spec, field) for spec in SPECS}
        for locale, field in (("zh_cn", "zh"), ("en_us", "en"))
    })


def main(client_jar):
    tiles = textures()
    with ZipFile(client_jar) as jar:
        vanilla = Vanilla(jar)
        models, states = block_assets(vanilla)
        preview = Preview(vanilla, models, tiles)
        icons = {spec.id: preview.render(display_blocks(spec, states[spec.id]), (16, 16), margin=1)
                 for spec in SPECS}
        sheet = sheet_preview(preview, states, tiles, icons)
        scene = scene_preview(preview, states)
    write_assets(models, states, tiles, icons)
    save_png(PREVIEWS / "gap_r4.png", sheet)
    save_png(PREVIEWS / "gap_r4_scene.png", scene)
    print(f"Generated {len(states)} R4 blocks, {len(models)} block models, and two previews.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR,
                        help="Path to the local Minecraft 26.3 client jar.")
    main(parser.parse_args().client_jar)
