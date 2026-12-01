"""Generate the nine C4 street fixtures and their Minecraft 26.3 preview sheets."""

import json
import math
import random
from argparse import ArgumentParser
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjap"
PREVIEW = MOD.parent / "_preview"
CLIENT = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
PREFIX = "street_"
SIDES = ("north", "south", "west", "east")
FACES = (*SIDES, "up", "down")
FACING = {"north": 0, "east": 90, "south": 180, "west": 270}
FULL_UV = (0, 0, 16, 16)

common = run_path(str(MOD / "tools/fortification_assets.py"))
face_vertices = common["face_vertices"]
paint_face = common["paint_face"]
rotate = common["rotate"]
put_json = common["put_json"]
stencil = common["stencil"]

IRON = ("#32383b", "#42494c", "#535d60")
IRON_EDGE = ("#3d4446", "#535b5d", "#667173")
GLASS = ("#ceae77", "#ebd6a2", "#fff0c8")
WOOD = ("#513a2a", "#705139", "#89654a")
TAR = ("#292827", "#38332e", "#4a4035")
PORCELAIN = ("#9baba7", "#c4ccc0", "#e9e7d3")
RED = ("#81332c", "#a64336", "#bc5041")
GREEN = ("#22452c", "#2F5D3A", "#3d7047")
GOLD = "#C9A227"
TRIM = ("#63593e", "#87805a", "#a39b6e")
BOOTH = ("#384438", "#4d5a45", "#657356")
TIN = ("#3c4949", "#53615e", "#65746e")
MATERIAL_UV = {"iron", "iron_edge", "pole_wood", "pole_base", "crossarm",
               "hydrant_red", "hydrant_bonnet", "post_cap", "booth_trim"}


@dataclass(frozen=True)
class BlockSpec:
    name: str
    zh: str
    en: str
    tiles: tuple[str, ...]
    state: str

    @property
    def id(self):
        return PREFIX + self.name


SPECS = (
    BlockSpec("lamp_single", "单头铸铁路灯", "Cast-Iron Street Lamp",
              ("iron", "opal"), "lamp"),
    BlockSpec("lamp_bund_double", "外滩双头铸铁路灯", "Bund Double Street Lamp",
              ("iron_edge", "opal"), "lamp_facing"),
    BlockSpec("utility_pole", "木电线杆杆身", "Wood Utility Pole",
              ("pole_wood", "pole_base"), "pole"),
    BlockSpec("utility_crossarm", "木电线杆横担瓷瓶", "Utility Crossarm with Insulators",
              ("crossarm", "porcelain"), "facing"),
    BlockSpec("hydrant", "红色消防栓", "Red Fire Hydrant", ("hydrant_red",), "facing"),
    BlockSpec("post_box", "邮筒", "Green Post Box", ("post_side", "post_front"), "facing"),
    BlockSpec("iron_fence", "铸铁尖头围栏", "Spearhead Iron Fence", ("iron", "spear"), "fence"),
    BlockSpec("booth_window", "巡捕岗亭窗口", "Patrol Booth Window",
              ("booth_board", "booth_glass"), "facing"),
    BlockSpec("booth_roof", "巡捕岗亭顶盖", "Patrol Booth Roof", ("roof_tin", "roof_gable"), "facing"),
)


def mottled(seed, palette, count, direction="x"):
    """Lay short, wrapped clusters on a flat, three-color pixel tile."""
    dark, mid, light = palette
    rng = random.Random(seed)
    tile = Image.new("RGB", (16, 16), mid)
    draw = ImageDraw.Draw(tile)
    for index in range(count):
        x, y = rng.randrange(16), rng.randrange(16)
        length = rng.choice((2, 2, 3, 4))
        for delta in range(length):
            point = ((x + delta) % 16, y) if direction == "x" else (x, (y + delta) % 16)
            draw.point(point, fill=light if index % 3 == 0 else dark)
    return tile


def lamp_tiles():
    iron = mottled(401, IRON, 12, "y")
    edge = mottled(402, IRON_EDGE, 11)
    opal = Image.new("RGB", (16, 16), GLASS[1])
    draw = ImageDraw.Draw(opal)
    draw.rectangle((0, 0, 15, 2), fill=GLASS[0])
    draw.rectangle((0, 13, 15, 15), fill=GLASS[0])
    draw.rectangle((3, 3, 12, 10), fill=GLASS[2])
    draw.line((1, 0, 1, 15), fill=IRON[0])
    draw.line((14, 0, 14, 15), fill=IRON[1])
    draw.line((0, 15, 15, 15), fill=IRON[0])
    return {"iron": iron, "iron_edge": edge, "opal": opal}


def utility_tiles():
    wood = mottled(411, WOOD, 22, "y")
    draw = ImageDraw.Draw(wood)
    for x, y, length in ((1, 12, 6), (5, 3, 7), (11, 8, 6), (14, 3, 4)):
        for dy in range(length):
            draw.point((x, (y + dy) % 16), fill=WOOD[2])
    foot = wood.copy()
    foot.paste(mottled(412, TAR, 14, "y").crop((0, 10, 16, 16)), (0, 10))
    draw = ImageDraw.Draw(foot)
    draw.point([(0, 9), (1, 9), (8, 9), (12, 9), (13, 9)], fill=TAR[2])
    end = Image.new("RGB", (16, 16), WOOD[2])
    draw = ImageDraw.Draw(end)
    for low, high in ((1, 14), (4, 11), (7, 8)):
        draw.rectangle((low, low, high, high), outline=WOOD[0])
    porcelain = Image.new("RGB", (16, 16), PORCELAIN[1])
    draw = ImageDraw.Draw(porcelain)
    for y in (4, 10, 15):
        draw.line((0, y, 15, y), fill=PORCELAIN[0])
    for y in (0, 5, 11):
        draw.rectangle((0, y, 15, y + 1), fill=PORCELAIN[2])
    return {
        "pole_wood": wood, "pole_base": foot, "pole_end": end,
        "crossarm": wood.transpose(Image.Transpose.ROTATE_90), "porcelain": porcelain,
    }


POST_GLYPHS = (
    ("...#...", ".#####.", ".#.#.#.", ".#####.", "...#...", "...#..."),  # 中
    ("..#.#..", ".#####.", "..#.#..", "#######", ".#.#.#.", "...#..."),  # 華
    ("..##.#.", ".###.##", "#####.#", ".#.#.##", "#####.#", "..#..#."),  # 郵
    ("###..#.", ".#..###", ".#..#.#", "##...#.", ".#..#.#", "###.#.#"),  # 政
)


def cast_tiles():
    red = mottled(421, RED, 10, "y")
    bonnet = mottled(422, ("#973a30", "#b54a3c", "#cb5948"), 9)
    green = mottled(423, GREEN, 11, "y")
    draw = ImageDraw.Draw(green)
    draw.rectangle((0, 0, 15, 1), fill=GOLD)
    draw.line((0, 2, 15, 2), fill=GREEN[0])
    draw.line((0, 15, 15, 15), fill=GREEN[0])
    front = green.copy()
    draw = ImageDraw.Draw(front)
    draw.line((3, 3, 12, 3), fill="#161f16")
    for position, glyph in zip(((0, 4), (8, 4), (0, 10), (8, 10)), POST_GLYPHS):
        stencil(draw, position, glyph, "#dacc99")

    spear = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(spear)
    draw.polygon([(7, 0), (8, 0), (13, 7), (11, 11), (9, 12), (9, 15),
                  (6, 15), (6, 12), (4, 11), (2, 7)], fill=IRON[0])
    draw.polygon([(7, 1), (7, 12), (4, 9), (3, 7)], fill=IRON_EDGE[2])
    draw.polygon([(8, 2), (12, 7), (10, 10), (8, 12)], fill=IRON_EDGE[1])
    cap = mottled(424, GREEN, 11)
    top = cap.convert("RGBA")
    draw = ImageDraw.Draw(top)
    for x in (0, 15):
        for y in (0, 15):
            dx, dy = (1 if x == 0 else -1), (1 if y == 0 else -1)
            draw.point(((x, y), (x + dx, y), (x, y + dy)), fill=(0, 0, 0, 0))
    return {"hydrant_red": red, "hydrant_bonnet": bonnet, "post_side": green,
            "post_front": front, "post_cap": cap, "post_top": top, "spear": spear}


def booth_tiles():
    board = mottled(431, BOOTH, 19)
    draw = ImageDraw.Draw(board)
    for y in (0, 4, 8, 12):
        draw.line((0, y, 15, y), fill=BOOTH[0])
    for y in (1, 5, 9, 13):
        draw.line((0, y, 15, y), fill=BOOTH[2])
    frame = mottled(432, TRIM, 18, "y")
    glass = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(glass)
    glass_edge = "#809a96"
    draw.line((0, 0, 0, 15, 15, 15), fill=glass_edge)
    draw.point([(15, 3), (15, 4), (15, 5), (15, 6)], fill=glass_edge)
    draw.line((2, 6, 6, 2), fill="#b3ccbf")
    draw.line((10, 12, 11, 11), fill="#94b3ac")

    roof = mottled(433, TIN, 20, "y")
    draw = ImageDraw.Draw(roof)
    for x in (2, 6, 10, 14):
        draw.line((x, 0, x, 15), fill=TIN[0])
        draw.line((x + 1, 0, x + 1, 15), fill=TIN[2])
    gable = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(gable)
    draw.polygon([(0, 15), (0, 13), (7, 0), (8, 0), (15, 13), (15, 15)], fill=TIN[0])
    draw.polygon([(2, 15), (7, 3), (8, 3), (13, 15)], fill=TIN[1])
    draw.line((0, 15, 15, 15), fill=TIN[2])
    return {"booth_board": board, "booth_trim": frame, "booth_glass": glass,
            "roof_tin": roof, "roof_gable": gable}


def face(texture, uv=FULL_UV):
    return {"texture": "#" + texture, "uv": uv}


def box(start, end, texture, *, sides=FACES, overrides=None, **properties):
    faces = {side: face(texture) for side in sides}
    if texture in MATERIAL_UV:
        dx, _, dz = (high - low for low, high in zip(start, end))
        for side in sides:
            width = dz if side in ("east", "west") else dx
            u0, u1 = (16 - width) / 2, (16 + width) / 2
            if side in ("up", "down"):
                v0, v1 = (16 - dz) / 2, (16 + dz) / 2
            else:
                v0, v1 = 16 - end[1], 16 - start[1]
            faces[side]["uv"] = (u0, v0, u1, v1)
    faces.update(overrides or {})
    return {"from": start, "to": end, "faces": faces, **properties}


def axis_rotation(origin, axis, angle):
    return {"rotation": {"origin": origin, "axis": axis, "angle": angle}}


def model(particle, pieces, *, cutout=False):
    used = {surface["texture"][1:] for piece in pieces for surface in piece["faces"].values()}
    textures = {tile: "beatjap:block/" + PREFIX + tile for tile in sorted(used | {particle})}
    options = {"ambientocclusion": False, "render_type": "minecraft:cutout"} if cutout else {}
    return {"parent": "minecraft:block/block", "textures": {"particle": "#" + particle, **textures},
            **options, "elements": pieces}


def lamp_stem(base):
    if base:
        elements = [
            box((5, 0, 5), (11, 1, 11), "iron_edge"),
            box((5.5, 1, 5.5), (10.5, 2.5, 10.5), "iron"),
            box((6.5, 2.5, 6.5), (9.5, 7, 9.5), "iron"),
            box((6, 7, 6), (10, 8, 10), "iron_edge"),
            box((7, 8, 7), (9, 16, 9), "iron", sides=(*SIDES, "down")),
        ]
    else:
        elements = [box((7, 0, 7), (9, 16, 9), "iron", sides=SIDES)]
    return model("iron", elements)


def lamp_lantern(x):
    return [
        box((x - 1.5, 7.5, 6.5), (x + 1.5, 8.5, 9.5), "iron_edge"),
        box((x - 2, 8.5, 6), (x + 2, 12.5, 10), "opal", sides=SIDES, light_emission=15),
        box((x - 2.5, 12.5, 5.5), (x + 2.5, 13.5, 10.5), "iron"),
        box((x - 1.5, 13.5, 6.5), (x + 1.5, 14.5, 9.5), "iron_edge"),
        box((x - 0.5, 14.5, 7.5), (x + 0.5, 15.5, 8.5), "iron"),
    ]


def lamp_head(double):
    if double:
        elements = [
            box((7, 0, 7), (9, 9, 9), "iron"),
            box((6.75, 1, 6.75), (9.25, 2, 9.25), "iron_edge"),
            box((2.5, 6.5, 7.25), (13.5, 7.5, 8.75), "iron_edge"),
            box((7.5, 3, 7.5), (13.5, 4, 8.5), "iron",
                **axis_rotation((8, 3.5, 8), "z", 45)),
            box((2.5, 3, 7.5), (8.5, 4, 8.5), "iron",
                **axis_rotation((8, 3.5, 8), "z", -45)),
            box((7.4, 9, 7.4), (8.6, 10.25, 8.6), "iron_edge"),
            *lamp_lantern(2.5), *lamp_lantern(13.5),
        ]
    else:
        elements = [
            box((7, 0, 7), (9, 7.5, 9), "iron"),
            box((6.5, 5.5, 6.5), (9.5, 6.5, 9.5), "iron_edge"),
            *lamp_lantern(8),
        ]
    return model("iron", elements)


def pole(base):
    wood = "pole_base" if base else "pole_wood"
    return model(wood, [
        box((6.5, 0, 6.5), (9.5, 16, 9.5), wood,
            overrides={"up": face("pole_end"), "down": face("pole_end")}),
    ])


def crossarm():
    return model("pole_wood", [
        box((6.5, 0, 6.5), (9.5, 11, 9.5), "pole_wood",
            overrides={"up": face("pole_end")}),
        box((1, 7, 7), (15, 9, 9), "crossarm",
            overrides={"west": face("pole_end"), "east": face("pole_end")}),
        box((7, 7.25, 6.75), (9, 8.75, 9.25), "iron_edge"),
        *(box((x - 1, 9, 7), (x + 1, 12, 9), "porcelain",
               overrides={"up": face("porcelain", (2, 0, 14, 3))}) for x in (3, 13)),
        *(box((x - 0.65, 12, 7.35), (x + 0.65, 12.6, 8.65), "porcelain",
               overrides={"up": face("porcelain", (2, 0, 14, 3))}) for x in (3, 13)),
    ])


def hydrant():
    return model("hydrant_red", [
        box((4, 0, 4), (12, 1, 12), "hydrant_bonnet"),
        box((5, 1, 5), (11, 8, 11), "hydrant_red"),
        box((4.5, 8, 4.5), (11.5, 9, 11.5), "hydrant_red"),
        box((5.25, 9, 5.25), (10.75, 10.5, 10.75), "hydrant_bonnet"),
        box((7, 10.5, 7), (9, 11.5, 9), "hydrant_red"),
        box((3, 4.5, 6.5), (5, 7.5, 9.5), "hydrant_bonnet"),
        box((11, 4.5, 6.5), (13, 7.5, 9.5), "hydrant_bonnet"),
        box((6, 4, 3), (10, 8, 5), "hydrant_bonnet"),
        box((7, 5, 2.25), (9, 7, 3), "hydrant_red"),
    ])


def post_box():
    lo, hi, bevel = 2.75, 13.25, 1.5
    a, b = lo + bevel, hi - bevel
    wall = [
        box((a, 1, lo), (b, 14, hi), "post_side", sides=("north", "south"),
            overrides={"north": face("post_front")}),
        box((lo, 1, a), (hi, 14, b), "post_side", sides=("west", "east")),
    ]
    for x, z, angle, side in ((lo, lo, 45, "north"), (hi, lo, -45, "north"),
                               (lo, hi, -45, "south"), (hi, hi, 45, "south")):
        # One diagonal plane closes each chamfer. The same gold strip runs all the way around.
        cx = x + (bevel / 2 if x == lo else -bevel / 2)
        cz = z + (bevel / 2 if z == lo else -bevel / 2)
        radius = bevel / math.sqrt(2)
        wall.append(box((cx - radius, 1, cz), (cx + radius, 14, cz), "post_side",
                        sides=(side,), **axis_rotation((cx, 8, cz), "y", angle)))
    return model("post_side", [
        box((3.25, 0, 3.25), (12.75, 1, 12.75), "post_cap"),
        *wall,
        box((lo, 14, lo), (hi, 14, hi), "post_top", sides=("up",)),
        box((5, 14, 5), (11, 15, 11), "post_cap"),
    ], cutout=True)


def spear_tip(x, z, width, low, high):
    radius = width / 2
    return [
        box((x - radius, low, z), (x + radius, high, z), "spear", sides=("north", "south")),
        box((x, low, z - radius), (x, high, z + radius), "spear", sides=("east", "west")),
    ]


def fence_post():
    return model("iron", [
        box((7, 0, 7), (9, 1, 9), "iron_edge"),
        box((7.35, 1, 7.35), (8.65, 12.5, 8.65), "iron"),
        box((7, 11, 7), (9, 12, 9), "iron_edge"),
        *spear_tip(8, 8, 3.8, 12, 16),
    ], cutout=True)


def fence_side():
    return model("iron", [
        *(box((7.55, y, 0), (8.45, y + 0.85, 7.35), "iron_edge",
               sides=("east", "west", "up", "down")) for y in (2.5, 9.5)),
        box((7.6, 2.5, 3.5), (8.4, 12.15, 4.5), "iron"),
        *spear_tip(8, 4, 2.65, 11.95, 15),
    ], cutout=True)


def booth_window():
    panel_uv = (0, 0, 16, 5)
    return model("booth_board", [
        box((0, 0, 0), (16, 5, 2), "booth_board",
            overrides={side: face("booth_board", panel_uv) for side in ("north", "south")}),
        box((0, 5, 0), (16, 6, 2.75), "booth_trim"),
        box((0, 14, 0), (16, 16, 2), "booth_trim"),
        *(box((x0, 6, 0), (x1, 14, 2), "booth_trim")
          for x0, x1 in ((0, 1.5), (7.45, 8.55), (14.5, 16))),
        *(box((x0, 6, 1.25), (x1, 14, 1.25), "booth_glass", sides=("north", "south"))
          for x0, x1 in ((1.5, 7.45), (8.55, 14.5))),
    ], cutout=True)


def booth_roof():
    angle = 22.5
    run = 8 / math.cos(math.radians(angle))
    ridge = 1 + 8 * math.tan(math.radians(angle))
    return model("roof_tin", [
        box((0, 0, 0), (16, 1, 16), "roof_tin"),
        box((0, 1, 0), (16, ridge, 0), "roof_gable", sides=("north",)),
        box((0, 1, 16), (16, ridge, 16), "roof_gable", sides=("south",)),
        box((8 - run, ridge - 0.65, 0), (8, ridge, 16), "roof_tin",
            sides=("north", "south", "west", "up", "down"),
            **axis_rotation((8, ridge, 8), "z", angle)),
        box((8, ridge - 0.65, 0), (8 + run, ridge, 16), "roof_tin",
            sides=("north", "south", "east", "up", "down"),
            **axis_rotation((8, ridge, 8), "z", -angle)),
    ], cutout=True)


def block_models():
    models = {
        "lamp_base": lamp_stem(True), "lamp_shaft": lamp_stem(False),
        "lamp_single": lamp_head(False), "lamp_bund_double": lamp_head(True),
        "utility_pole": pole(True), "utility_pole_shaft": pole(False),
        "utility_crossarm": crossarm(), "hydrant": hydrant(), "post_box": post_box(),
        "iron_fence": fence_post(), "iron_fence_side": fence_side(),
        "booth_window": booth_window(), "booth_roof": booth_roof(),
    }
    return {PREFIX + name: block for name, block in models.items()}


def variant(name, yaw=0):
    result = {"model": f"beatjap:block/{PREFIX}{name}"}
    if yaw:
        result["y"] = yaw
    return result


def blockstate(spec):
    if spec.state == "fence":
        return {"multipart": [
            {"apply": variant(spec.name)},
            *({"when": {direction: "true"}, "apply": variant("iron_fence_side", yaw)}
              for direction, yaw in FACING.items()),
        ]}
    if spec.state == "pole":
        return {"variants": {
            "base=true": variant(spec.name), "base=false": variant("utility_pole_shaft"),
        }}
    if spec.state == "lamp_facing":
        return {"variants": {
            "part=base": variant("lamp_base"),
            "part=shaft": variant("lamp_shaft"),
            **{f"facing={direction},part=head": variant(spec.name, yaw)
               for direction, yaw in FACING.items()},
        }}
    if spec.state == "lamp":
        return {"variants": {
            "part=base": variant("lamp_base"), "part=shaft": variant("lamp_shaft"),
            "part=head": variant(spec.name),
        }}
    return {"variants": {f"facing={direction}": variant(spec.name, yaw)
                         for direction, yaw in FACING.items()}}


def pixel_icon(rows, palette, left, top):
    icon = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(icon)
    for y, row in enumerate(rows.split()):
        for x, symbol in enumerate(row):
            if symbol != ".":
                draw.point((left + x, top + y), fill=palette[symbol])
    return icon


def icons():
    cast = dict(zip("dml", IRON), h=GLASS[1], w=GLASS[2])
    wood = dict(zip("dml", WOOD), g=TAR[0], h=TAR[1], w=PORCELAIN[2], p=PORCELAIN[0])
    red = dict(zip("dml", RED), h="#dd785c")
    post = dict(zip("dml", GREEN), g=GOLD, b="#172e1e", w="#e0d2a1")
    booth = dict(zip("dml", BOOTH), a=TRIM[0], b=TRIM[1], c=TRIM[2], g="#adc9bd")
    tin = dict(zip("dml", TIN), h="#829087")
    return {
        "lamp_single": pixel_icon("""
            ..d.. .lld. dmmmd dlwhd dwhhd .dmd. ..l.. ..l.. ..m.. ..l.. ..m..
            ..m.. .lmd. .mmd. dmmmd
        """, cast, 5, 0),
        "lamp_bund_double": pixel_icon("""
            ..d.........d.. .lld.......lld. dmmmd..d..dmmmd dlwhd..l..dlwhd dwhhd..m..dwhhd
            .mddllldlllddm. ...dl..m..ld... ....dl.m.ld.... .....dldld..... .......l.......
            .......m....... .......l....... ......lmd...... ......mmd...... .....dmmmd.....
        """, cast, 0, 0),
        "utility_pole": pixel_icon("""
            .lld lmlld lmmd. lmmd. lmdd. llmd. lmmd. lmmd. lmld. lmmd.
            lmmd. hmhd. hhgg. hggg. .gg..
        """, wood, 5, 0),
        "utility_crossarm": pixel_icon("""
            ..w.......w.. .wwp.....wwp. .wpp.....wpp. .wwp..l..wwp. .wp..lmd..wp.
            lllllllmllllm lmmlmmdmmmddm dddddlmdddddd .....lmd..... .....mmd.....
            .....lmd..... .....mmd.....
        """, wood, 1, 2),
        "hydrant": pixel_icon("""
            ....ddd.... ...lhhmd... ..lmmllmd.. ..dmmmmmd.. ...lmmmd... .lhdllmdl..
            dhldmlmmhdm dmldllmmmdm .dddmlmmd.. ..dlhldmd.. ..dlmldmd.. ..dlmdmmd..
            ...dddddd.. ..lmmmmmdd. ..dddddddd.
        """, red, 2, 0),
        "post_box": pixel_icon("""
            ...llll... ..lmmlmd.. .gggggggd. ggggggggdd dllmmmmmdd dlbbbbbldd dwwmlmwmdd
            dlwwmwwmdd dwlmlwmmdd dlmwwmwmdd dwlmlwwmdd dwwmlmwmdd dlmmmlmmdd .dddddddd.
            .lmmmmmmd.
        """, post, 3, 0),
        "iron_fence": pixel_icon("""
            ......l...... ..l..lmd..l.. .lmd..m..lmd. ..m...m...m.. ..m...m...m.. .lllllllllll.
            .dmdmmdmmdmd. ..m...m...m.. ..m...m...m.. ..m...m...m.. .lllllllllll.
            .ddddddddddd. ......m...... .....dmd.....
        """, cast, 1, 1),
        "booth_window": pixel_icon("""
            .aaaaaaaaa. acbccbccbca ab...b...ba ab.g.b.g.ba abg..bg..ba ab...b...ba
            ab...b...ba ab...b...ba accccccccca allmlllmlma amldmmlmmma allmmlllmma
            ammmmmmmmda .ddddddddd.
        """, booth, 2, 1),
        "booth_roof": pixel_icon("""
            ......hll...... .....hllmll.... ....hlmldmlm... ...hlmld.mmlm.. ..hlmld...mmlm.
            .hllldmmmmmmlmm hllllmmmmmmmmmd dmdmdmdmdmdmdmd .ddddddddddddd.
        """, tin, 0, 4),
    }


@dataclass(frozen=True)
class Placed:
    model: dict
    position: tuple[float, float, float]
    yaw: int = 0


def assemble(models, name, position=(0, 0, 0), yaw=0):
    """Compose preview placements in block units using the emitted states' rotations."""
    x, y, z = position

    def at(piece, dy=0, angle=yaw):
        return Placed(models[PREFIX + piece], (x, y + dy, z), angle)

    if name in ("lamp_single", "lamp_bund_double"):
        return [at("lamp_base"), at("lamp_shaft", 1), at(name, 2)]
    if name == "utility_pole":
        return [at(name), at("utility_pole_shaft", 1)]
    if name == "iron_fence":
        return [at(name), at("iron_fence_side", angle=90), at("iron_fence_side", angle=270)]
    return [at(name)]


def world_faces(placements):
    for placed in placements:
        yaw = {"origin": (8, 8, 8), "axis": "y", "angle": -placed.yaw}
        for part in placed.model["elements"]:
            for side, vertices in face_vertices(part).items():
                if side not in part["faces"]:
                    continue
                face_spec = part["faces"][side]
                if "rotation" in part:
                    vertices = tuple(rotate(point, part["rotation"]) for point in vertices)
                if placed.yaw:
                    vertices = tuple(rotate(point, yaw) for point in vertices)
                points = tuple(tuple(component + 16 * offset
                                     for component, offset in zip(point, placed.position))
                               for point in vertices)
                texture = placed.model["textures"][face_spec["texture"][1:]]
                dx, dy, dz = (b - a for a, b in zip(*points[:2]))
                ex, ey, ez = (b - a for a, b in zip(points[0], points[2]))
                nx, ny, nz = ez * dy - ey * dz, ex * dz - ez * dx, ey * dx - ex * dy
                length = math.sqrt(nx * nx + ny * ny + nz * nz)
                if not length:
                    continue
                # UV coordinates run down the face, so the outward normal is the reverse cross product.
                light = 0.82 - (0.065 * nx + 0.18 * ny + 0.105 * nz) / length
                if part.get("light_emission"):
                    light = 1
                yield points, texture, face_spec.get("uv", FULL_UV), light


def render(placements, textures, size, *, yaw=45, pitch=27, margin=8, bounds=()):
    width, height = size
    image = Image.new("RGBA", size)
    depths = [[-math.inf] * width for _ in range(height)]
    faces = list(world_faces(placements))
    ya, pi = math.radians(yaw), math.radians(pitch)
    sy, cy, sp, cp = math.sin(ya), math.cos(ya), math.sin(pi), math.cos(pi)

    def space(point):
        x, y, z = point
        reach = x * sy + z * cy
        return x * cy - z * sy, reach * sp - y * cp, reach * cp + y * sp

    projected = [list(map(space, points)) for points, _, _, _ in faces]
    extents = list(map(space, bounds))
    for tl, tr, bl in projected:
        extents.extend((tl, tr, bl, tuple(b + c - a for a, b, c in zip(tl, tr, bl))))
    left, top, _ = map(min, zip(*extents))
    right, bottom, _ = map(max, zip(*extents))
    scale = min((width - margin * 2) / (right - left), (height - margin * 2) / (bottom - top))
    cx, cy = (width - scale * (right + left)) / 2, (height - scale * (bottom + top)) / 2
    for points, (_, texture, uv, light) in zip(projected, faces):
        coords = [(cx + scale * x, cy + scale * y, depth) for x, y, depth in points]
        paint_face(image, depths, coords, textures[texture], uv, light)
    return image


def tiled(tile, repeats, zoom, background):
    size = 16 * zoom
    tile = tile.resize((size, size), Image.Resampling.NEAREST)
    sheet = Image.new("RGB", (repeats * size, repeats * size), background)
    for y in range(repeats):
        for x in range(repeats):
            sheet.paste(tile, (x * size, y * size), tile)
    return sheet


def preview_sheet(models, textures, sprites):
    sheet = Image.new("RGB", (1152, 835), "#262d2b")
    draw = ImageDraw.Draw(sheet)
    heading = ImageFont.load_default(size=29)
    label = ImageFont.load_default(size=18)
    small = ImageFont.load_default(size=12)
    draw.text((25, 18), "Beatjap  /  Street fixtures", fill="#f3e7d0", font=heading)
    draw.text((26, 58), "C4     45-degree views  /  3 by 3 texture repeats  /  16 px inventory sprites",
              fill="#c1c3b0", font=small)
    for index, spec in enumerate(SPECS):
        x, y = 24 + 370 * (index % 3), 86 + 245 * (index // 3)
        draw.rectangle((x, y, x + 363, y + 232), fill="#36413d", outline="#59655a")
        draw.text((x + 12, y + 10), spec.en, fill="#f2e8cf", font=label)
        draw.line((x + 12, y + 39, x + 351, y + 39), fill="#535f54")
        draw.rectangle((x + 9, y + 46, x + 170, y + 223), fill="#515e55")

        angle = 180 if spec.state == "facing" else 0
        placed = assemble(models, spec.name, yaw=angle)
        height = 48 if spec.state.startswith("lamp") else 32 if spec.state == "pole" else 16
        frame = ((0, 0, 0), (16, 0, 0), (0, 0, 16), (16, 0, 16), (8, height, 8))
        sprite = render(placed, textures, (166, 170), bounds=frame)
        sheet.paste(sprite, (x + 6, y + 44), sprite)
        for j, key in enumerate(spec.tiles):
            zoom = 1 if j else 2
            repeat = tiled(textures[f"beatjap:block/{PREFIX}{key}"], 3, zoom, "#242d29")
            at_x = x + (290 if j else 181)
            sheet.paste(repeat, (at_x, y + 52))
            draw.rectangle((at_x - 1, y + 51, at_x + repeat.width, y + 52 + repeat.height),
                           outline="#56665d")
            if key == "post_front":
                detail = tiled(textures[f"beatjap:block/{PREFIX}{key}"], 1, 3, "#242d29")
                sheet.paste(detail, (at_x, y + 112))
        draw.rectangle((x + 289, y + 168, x + 338, y + 217), fill="#29332f", outline="#56665d")
        item = sprites[spec.name].resize((48, 48), Image.Resampling.NEAREST)
        sheet.paste(item, (x + 290, y + 169), item)
    sheet.save(PREVIEW / "gap_c4.png")


def vanilla_scene_assets(client):
    with ZipFile(client) as jar:
        def read_model(name):
            data = json.loads(jar.read(f"assets/minecraft/models/{name}.json"))
            parent = data.get("parent", "").removeprefix("minecraft:")
            if "elements" not in data and parent:
                template = read_model(parent)
                data["elements"] = template["elements"]
                data["textures"] = template.get("textures", {}) | data.get("textures", {})
            return data

        textures = {}
        models = {
            name: read_model("block/" + name)
            for name in ("lantern", "smooth_stone_slab", "spruce_door_bottom_left", "spruce_door_top_left")
        }
        materials = ("stone", "bricks", "stone_bricks", "smooth_stone", "spruce_planks")
        for name in materials:
            models[name] = {
                "textures": {"all": "minecraft:block/" + name},
                "elements": [box((0, 0, 0), (16, 16, 16), "all")],
            }

        references = {texture for block in models.values() for texture in block["textures"].values()
                      if texture.startswith("minecraft:")}
        for texture in sorted(references):
            name = texture.removeprefix("minecraft:")
            textures[texture] = Image.open(
                BytesIO(jar.read(f"assets/minecraft/textures/{name}.png"))
            ).convert("RGBA").crop((0, 0, 16, 16))
        skin = Image.open(BytesIO(jar.read("assets/minecraft/textures/entity/player/wide/steve.png")))
        steve, skin_tiles = steve_model(skin.convert("RGBA"))
        textures.update(skin_tiles)
        models["steve"] = steve
    return models, textures


def steve_model(skin):
    """Build the wide Steve model with the corresponding base-layer skin slices."""
    skin_tiles = {}
    elements = []
    parts = (
        ("head", (4, 24, 4), (8, 8, 8), (0, 0)),
        ("body", (4, 12, 6), (8, 12, 4), (16, 16)),
        ("arm_right", (0, 12, 6), (4, 12, 4), (40, 16)),
        ("arm_left", (12, 12, 6), (4, 12, 4), (32, 48)),
        ("leg_right", (4, 0, 6), (4, 12, 4), (0, 16)),
        ("leg_left", (8, 0, 6), (4, 12, 4), (16, 48)),
    )
    for name, origin, (w, h, d), (u, v) in parts:
        left, front, right, back = u, u + d, u + d + w, u + 2 * d + w
        top, sides, bottom = v, v + d, v + d + h
        slices = {
            "west": (left, sides, front, bottom),
            "south": (front, sides, right, bottom),
            "east": (right, sides, back, bottom),
            "north": (back, sides, back + w, bottom),
            "up": (front, top, right, sides),
            "down": (right, top, right + w, sides),
        }
        for side, area in slices.items():
            skin_tiles[f"preview:steve/{name}/{side}"] = skin.crop(area).resize(
                (16, 16), Image.Resampling.NEAREST)
        x, y, z = origin
        end = (x + w, y + h, z + d)

        def scale(point):
            px, py, pz = point
            return 8 + (px - 8) * 0.9375, py * 0.9375, 8 + (pz - 8) * 0.9375

        faces = {side: face(f"{name}/{side}") for side in slices}
        elements.append(box(scale(origin), scale(end), "", sides=(), overrides=faces))
    steve = {"textures": {key.removeprefix("preview:steve/"): key for key in skin_tiles},
             "elements": elements}
    return steve, skin_tiles


def preview_scene(models, textures, client):
    vanilla, vanilla_tiles = vanilla_scene_assets(client)
    parts = []

    def block(name, x, y, z, yaw=0):
        parts.append(Placed(vanilla[name], (x, y, z), yaw))

    def fixture(name, x, y, z, yaw=0):
        parts.extend(assemble(models, name, (x, y, z), yaw))

    # A narrow pavement beside a brick courtyard and a two-bay booth canopy.
    for z in range(6):
        for x in range(14):
            material = "smooth_stone" if z < 4 else "stone"
            block(material, x, -1, z)
    for x in range(8):
        if x == 4:
            block("spruce_door_bottom_left", x, 0, 0, 270)
            block("spruce_door_top_left", x, 1, 0, 270)
        else:
            block("stone_bricks", x, 0, 0)
            block("bricks" if 0 < x < 7 else "stone_bricks", x, 1, 0)
        if 0 < x < 7:
            block("smooth_stone_slab", x, 2, 0)
    block("lantern", 0, 2, 0)
    block("spruce_planks", 11, 0, 1)
    block("spruce_planks", 11, 1, 1)
    block("spruce_planks", 11, 0, 2)
    fixture("booth_window", 11, 1, 2, 180)
    fixture("booth_roof", 11, 2, 1)
    fixture("booth_roof", 11, 2, 2)

    fixture("lamp_single", 1, 0, 3)
    fixture("lamp_bund_double", 7, 0, 3)
    fixture("post_box", 3, 0, 3, 180)
    fixture("hydrant", 5, 0, 3, 180)
    fixture("utility_pole", 12, 0, 0)
    parts.append(Placed(models[PREFIX + "utility_pole_shaft"], (12, 2, 0)))
    fixture("utility_crossarm", 12, 3, 0)
    for x in (8, 9, 10):
        parts.append(Placed(models[PREFIX + "iron_fence"], (x, 0, 2)))
        for neighbor, yaw in ((x + 1, 90), (x - 1, 270)):
            if 8 <= neighbor <= 10:
                parts.append(Placed(models[PREFIX + "iron_fence_side"], (x, 0, 2), yaw))
    block("steve", 6, 0, 3.2, 15)

    sheet = Image.new("RGB", (1200, 655), "#ccc4ae")
    draw = ImageDraw.Draw(sheet)
    draw.rectangle((0, 0, 1199, 84), fill="#293631")
    draw.text((28, 18), "C4  /  Street corner", fill="#f7ebd3", font=ImageFont.load_default(size=30))
    draw.text((29, 55), "Minecraft 26.3 material and scale comparison", fill="#c3cbb8",
              font=ImageFont.load_default(size=15))
    sprite = render(parts, textures | vanilla_tiles, (1160, 524), yaw=34, pitch=29, margin=12)
    sheet.paste(sprite, (20, 88), sprite)
    draw.line((27, 614, 1173, 614), fill="#9b9a85")
    draw.text((28, 625), "Vanilla brick, stone, spruce, lantern and Steve",
              fill="#34433a", font=ImageFont.load_default(size=15))
    sheet.save(PREVIEW / "gap_c4_scene.png")


def generate(client):
    tiles = lamp_tiles() | utility_tiles() | cast_tiles() | booth_tiles()
    models = block_models()
    sprites = icons()
    for name, tile in tiles.items():
        path = ASSETS / f"textures/block/{PREFIX}{name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        tile.save(path)
    for name, block in models.items():
        put_json(ASSETS / f"models/block/{name}.json", block)
    for spec in SPECS:
        sprite_path = ASSETS / f"textures/item/{spec.id}.png"
        sprite_path.parent.mkdir(parents=True, exist_ok=True)
        sprites[spec.name].save(sprite_path)
        put_json(ASSETS / f"blockstates/{spec.id}.json", blockstate(spec))
        put_json(ASSETS / f"models/item/{spec.id}.json", {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": "beatjap:item/" + spec.id},
        })
        put_json(ASSETS / f"items/{spec.id}.json", {
            "model": {"type": "minecraft:model", "model": "beatjap:item/" + spec.id},
        })
    put_json(MOD.parent / "_lang_fragment.json", {
        "zh_cn": {f"block.beatjap.{spec.id}": spec.zh for spec in SPECS},
        "en_us": {f"block.beatjap.{spec.id}": spec.en for spec in SPECS},
    })
    PREVIEW.mkdir(exist_ok=True)
    textures = {f"beatjap:block/{PREFIX}{name}": tile.convert("RGBA") for name, tile in tiles.items()}
    preview_sheet(models, textures, sprites)
    preview_scene(models, textures, client)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT,
                        help="Path to the Minecraft 26.3 client jar used by the scene preview")
    args = parser.parse_args()
    if not args.client_jar.is_file():
        parser.error(f"Minecraft 26.3 client jar not found at {args.client_jar}")
    generate(args.client_jar)
