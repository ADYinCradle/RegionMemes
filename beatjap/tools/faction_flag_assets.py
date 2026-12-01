"""Generate the G2 faction flags and their Minecraft 26.3 preview sheets."""

import math
import random
import runpy
from argparse import ArgumentParser
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageColor, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjap"
PREVIEW = MOD.parent / "_preview"
CLIENT = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
COMMON = runpy.run_path(str(MOD / "tools/fortification_assets.py"))
FACES = COMMON["FACES"]
face_vertices = COMMON["face_vertices"]
paint_face = COMMON["paint_face"]
put_json = COMMON["put_json"]
stencil = COMMON["stencil"]
NEAREST = Image.Resampling.NEAREST
FULL = (0, 0, 16, 16)
LIGHT = {"up": 1.0, "south": .91, "east": .76, "west": .76, "north": .84, "down": .65}


@dataclass(frozen=True)
class Flag:
    name: str
    zh: str
    en: str
    ground: str
    width: float = 14.4
    rows: int = 16
    wall_width: float = 12.6
    wall_height: float = 18.9
    wall: bool = True


FLAGS = (
    Flag("roc", "青天白日满地红旗", "Blue Sky, White Sun Flag", "#C8202A"),
    Flag("eighth_route", "八路军白布部队旗", "Eighth Route Army Cloth Flag", "#EDEAE0",
         width=12.4, wall_width=9.6, wall_height=20.8),
    Flag("hinomaru", "日之丸旗", "Hinomaru", "#F4F4F0"),
    Flag("rising_sun", "旭日旗", "Rising Sun Flag", "#F4F4F0", wall=False),
    Flag("wang", "汪伪国旗", "Wang Regime Flag", "#C8202A"),
    Flag("five_color", "五色旗", "Five-Color Flag", "#1A1A1A", rows=15),
    Flag("manchukuo", "满洲国旗", "Manchukuo Flag", "#E5B81B"),
    Flag("red_cross", "红十字旗", "Red Cross Flag", "#F4F4F0"),
)

FORMS = {
    "wood": ("木杆", "Wooden Pole"),
    "iron": ("铁杆", "Iron Pole"),
    "wall": ("墙挂竖旗", "Wall Hanging"),
}


@dataclass(frozen=True)
class Spec:
    flag: Flag
    form: str

    @property
    def name(self):
        return f"g2_flag_{self.flag.name}_{self.form}"

    @property
    def cloth(self):
        orientation = "vertical" if self.form == "wall" else "horizontal"
        return f"g2_flag_{self.flag.name}_{orientation}"

    @property
    def label(self):
        zh, en = FORMS[self.form]
        return self.flag.zh + f"（{zh}）", self.flag.en + f" ({en})"


SPECS = tuple(Spec(flag, form) for flag in FLAGS for form in FORMS if form != "wall" or flag.wall)
ROC_BLUE = "#1B2F8A"
WHITE = "#F4F4F0"
FIVE_STRIPES = ("#C8102E", "#F2C200", "#1B3F94", WHITE, "#1A1A1A")
MANCHUKUO_STRIPES = (FIVE_STRIPES[0], *FIVE_STRIPES[2:])
PENNANT_YELLOW = "#E6B800"
PENNANT_INK = "#111111"
PENNANT = ("g2_flag_wang_pennant_hoist", "g2_flag_wang_pennant_fly")

# These are small hand-painted forms for cloth, with square, unfiltered texels.
TROOP_BRUSH = (
    ("...#.#..", "..##.##.", ".##...##", "##.....#"),               # 八
    (".##.#...", ".##.###.", "####.#..", "#.#.####", "###.###."),  # 路
    (".######.", ".#.#.##.", "..#####.", "..#.#.#.", ".######."),  # 軍
)
PENNANT_LETTERING = (
    ("和", 1, 5, ("##..", ".###", "##.#", "####", ".#..")),
    ("平", 6, 5, ("###", "#.#", "###", ".#.", ".#.")),
    ("反", 10, 5, ("###", "#..", "###", "##.", "#.#")),
    ("共", 14, 5, ("#.#", "###", "#.#", "###", "#.#")),
    ("建", 18, 6, (".###", "####", "#.##", ".###")),
    ("國", 23, 6, ("###", "#.#", "###", "###")),
)


def color(value, light=1):
    return tuple(round(channel * light) for channel in ImageColor.getrgb(value))


def flag_color(flag, x, y, aspect):
    """Read the flag design in face coordinates, accounting for stretched texels."""
    if flag.name in ("roc", "wang") and x < .5 and y < .5:
        # Twelve rays radiate from the white sun in the canton.
        dx, dy = (x - .25) * aspect, y - .25
        ray = abs((math.atan2(dy, dx) * 6 / math.pi + .5) % 1 - .5) * 2
        radius = min(.5 * aspect, .5) * (.43 - .24 * ray)
        return WHITE if math.hypot(dx, dy) <= radius else ROC_BLUE
    if flag.name in ("hinomaru", "rising_sun"):
        center = .5 if flag.name == "hinomaru" else .41
        dx, dy = (x - center) * aspect, y - .5
        if dx * dx + dy * dy <= .3 ** 2:
            return "#BC002D" if flag.name == "hinomaru" else "#B8222C"
        if flag.name == "rising_sun":
            sector = math.atan2(dy, dx) * 8 / math.pi
            return "#B8222C" if abs((sector + .5) % 1 - .5) < .27 else flag.ground
    if flag.name == "five_color":
        return FIVE_STRIPES[int(y * 5)]
    if flag.name == "manchukuo" and x < .5 and y < .5:
        return MANCHUKUO_STRIPES[int(y * 8)]
    if flag.name == "red_cross":
        dx, dy = abs(x - .5) * aspect, abs(y - .5)
        if max(dx, dy) < .275 and min(dx, dy) < .096:
            return "#C71B2D"
    return flag.ground


def cloth_tile(flag, vertical, seed):
    image = Image.new("RGBA", (16, 16))
    mask = Image.new("1", (16, 16))
    if flag.name == "eighth_route":
        pen = ImageDraw.Draw(mask)
        for y, glyph in zip((1, 5, 10), TROOP_BRUSH):
            stencil(pen, (4 if vertical else 3, y), glyph, 1)

    rng = random.Random(seed)
    width = flag.wall_width if vertical else flag.width
    height = flag.wall_height if vertical else flag.width * 2 / 3
    # Concentrate creases into a few long shapes, as on the vanilla banner cloth.
    for y in range(flag.rows):
        for x in range(16):
            base = flag_color(flag, (x + .5) / 16, (y + .5) / flag.rows, width / height)
            if mask.getpixel((x, y)):
                base = "#24385D"
            if vertical:
                fold = 3 + (y // 6)
                near_fold = x in (fold, fold + 1)
                far_fold = x in (12, 13) and y > 3
            else:
                fold = (4, 4, 5, 6, 6, 5, 4, 4)[x // 2]
                near_fold = x > 1 and y == fold
                far_fold = x > 7 and y == fold + 1
            hem = (x == 0 or y == flag.rows - 1) if vertical else (y == flag.rows - 1 or x == 15)
            light = .80 if near_fold or hem else .92 if far_fold else 1
            if rng.randrange(19) == 0 and light == 1:
                light = .96
            image.putpixel((x, y), (*color(base, light), 255))
    if flag.rows < 16:
        # Pad the unused UV row so the lower hem stays opaque in mipmaps.
        image.paste(image.crop((0, flag.rows - 1, 16, flag.rows)), (0, flag.rows))
    return image


def pennant_tiles():
    image = Image.new("RGBA", (32, 16))
    draw = ImageDraw.Draw(image)
    draw.polygon([(0, 0), (31, 8), (0, 15)], fill=PENNANT_YELLOW)
    draw.line((0, 15, 31, 8), fill=color(PENNANT_YELLOW, .78))
    draw.line((0, 0, 27, 7), fill=color(PENNANT_YELLOW, .92))
    for _, x, y, glyph in PENNANT_LETTERING:
        stencil(draw, (x, y), glyph, PENNANT_INK)
    return image


def hardware_tiles():
    # Two swatches for each material share one sheet: the shaft and its fittings.
    wood = Image.new("RGBA", (16, 16), "#6b5235")
    draw = ImageDraw.Draw(wood)
    draw.rectangle((0, 0, 3, 15), fill="#815c36")
    draw.line((0, 0, 0, 15), fill="#aa7d49")
    draw.line((3, 0, 3, 15), fill="#61452c")
    for x, y, end in ((1, 1, 5), (2, 6, 10), (1, 12, 15)):
        draw.line((x, y, x, end), fill="#976c40")
    draw.rectangle((4, 0, 7, 15), fill="#6b5235")
    draw.line((4, 0, 4, 15), fill="#876a42")
    draw.line((7, 0, 7, 15), fill="#4c3b2a")
    draw.line((5, 2, 6, 2), fill="#96784f")

    iron = Image.new("RGBA", (16, 16), "#535956")
    draw = ImageDraw.Draw(iron)
    draw.rectangle((0, 0, 3, 15), fill="#757979")
    draw.line((0, 0, 0, 15), fill="#a6aba7")
    draw.line((3, 0, 3, 15), fill="#555b5a")
    draw.line((1, 2, 1, 7), fill="#8f9692")
    draw.line((2, 9, 2, 12), fill="#686e6d")
    draw.rectangle((4, 0, 7, 15), fill="#535956")
    draw.line((4, 0, 4, 15), fill="#848b84")
    draw.line((7, 0, 7, 15), fill="#3b413e")
    draw.point((5, 4), fill="#a6aba7")
    return {"g2_flag_woodwork": wood, "g2_flag_ironwork": iron}


def surface(slot, uv=FULL, **options):
    return {"texture": "#" + slot, "uv": uv, **options}


def cuboid(start, end, slot, uv=FULL, **overrides):
    faces = dict.fromkeys(FACES, surface(slot, uv))
    faces.update(overrides)
    return {"from": start, "to": end, "faces": faces}


def hardware(start, end, material, fitting=False, across=False):
    u = 4 if fitting else 0
    part = cuboid(start, end, material, (u, 0, u + 4, 16),
                  up=surface(material, (u, 1, u + 4, 5)),
                  down=surface(material, (u, 1, u + 4, 5)))
    if across:
        for side in ("north", "south", "up", "down"):
            part["faces"][side] = surface(material, (u, 0, u + 4, 16), rotation=90)
        for side in ("west", "east"):
            part["faces"][side] = surface(material, (u, 1, u + 4, 5))
    return part


def cloth_panel(x, top, z, width, height, rows):
    return cuboid((x, top - height, z), (x + width, top, z + .38), "cloth",
                  (0, 0, 16, rows), north=surface("cloth", (16, 0, 0, rows)),
                  west=surface("cloth", (0, 0, 1, rows)),
                  east=surface("cloth", (15, 0, 16, rows)),
                  up=surface("cloth", (0, 0, 16, 1)),
                  down=surface("cloth", (0, rows - 1, 16, rows)))


def pennant_elements(x, low, high, z, width):
    panels = []
    for index, slot in enumerate(("pennant_hoist", "pennant_fly")):
        left = x + index * width / 2
        right = x + (index + 1) * width / 2
        panels.append({"from": (left, low, z), "to": (right, high, z),
                       "shade_direction_override": "south",
                       "faces": {"south": surface(slot), "north": surface(slot, (16, 0, 0, 16))}})
    return panels


def block_model(spec):
    flag = spec.flag
    pennant = flag.name == "wang"
    if spec.form == "wall":
        x = (16 - flag.wall_width) / 2
        top = 10.6 if pennant else 14.3
        parts = [hardware((.8, 14.15, 1.25), (15.2, 15.2, 2.35), "wood", across=True)]
        for left in (1.1, 13.6):
            parts.append(hardware((left, 13.85, 0), (left + 1.3, 15.45, 2.55), "iron", fitting=True))
        if pennant:
            for left in (x, 15.2 - x):
                parts.append(hardware((left, top, 1.7), (left + .55, 14.4, 2.05), "wood", fitting=True))
            parts.extend(pennant_elements(x, 10.95, 14.15, 2.07, flag.wall_width / 3))
        parts.append(cloth_panel(x, top, 1.65, flag.wall_width, flag.wall_height, flag.rows))
    else:
        material = spec.form
        x = 1.6
        top = 25.85 if pennant else 28.5
        lo, hi = (0, 2.05) if material == "wood" else (.2, 1.85)
        parts = [
            hardware((.08, 0, 6.55), (2.7, .6, 9.45), material, fitting=True),
            hardware((lo, .6, 7.35), (hi, 2.1, 8.65), material, fitting=True),
            hardware((.56, 2.1, 7.46), (1.64, 30.15, 8.54), material),
            hardware((.31, 29.95, 7.21), (1.89, 31, 8.79), material, fitting=True),
            cloth_panel(x, top, 7.85, flag.width, flag.width * 2 / 3, flag.rows),
        ]
        for y in (top - .75, top - flag.width * 2 / 3 + .75):
            parts.append(hardware((.45, y, 7.34), (1.82, y + .38, 8.66), "iron", fitting=True))
        if pennant:
            parts.extend(pennant_elements(x, 26.35, 29.65, 8.04, flag.width / 3))

    textures = {"particle": "#cloth", "cloth": "beatjap:block/" + spec.cloth}
    for material in ("wood", "iron"):
        if any(face["texture"] == "#" + material for part in parts for face in part["faces"].values()):
            textures[material] = f"beatjap:block/g2_flag_{material}work"
    if pennant:
        textures.update({slot: "beatjap:block/" + name
                         for slot, name in zip(("pennant_hoist", "pennant_fly"), PENNANT)})
    return {"parent": "minecraft:block/block", "ambientocclusion": False,
            "textures": textures, "elements": parts}


def icon(spec, cloth, pennant):
    image = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(image)
    fabric = cloth.crop((0, 0, 16, spec.flag.rows))
    if spec.form == "wall":
        width = 7 if spec.flag.name == "eighth_route" else 10
        left = (16 - width) // 2
        draw.line((left - 1, 2, left + width, 2), fill="#ac7d49")
        draw.point(((left - 1, 2), (left + width, 2)), fill="#666b67")
        if spec.flag.name == "wang":
            draw.line((left, 3, left, 5), fill="#815c36")
            draw.line((left + width - 1, 3, left + width - 1, 5), fill="#815c36")
            draw.polygon(((left, 3), (left + 4, 4), (left, 5)), fill=PENNANT_YELLOW)
            draw.point((left + 1, 4), fill=PENNANT_INK)
            image.paste(fabric.resize((width, 9), NEAREST), (left, 6))
        else:
            image.paste(fabric.resize((width, 12), NEAREST), (left, 3))
    else:
        dark, middle, pale = (("#624329", "#8f633a", "#b0834f") if spec.form == "wood"
                              else ("#464d4c", "#767c7b", "#a9aca5"))
        draw.line((1, 1, 1, 14), fill=dark)
        draw.line((2, 2, 2, 14), fill=middle)
        draw.line((0, 15, 3, 15), fill=dark)
        draw.line((0, 0, 2, 0), fill=pale)
        top = 5 if spec.flag.name == "wang" else 2
        width = 11 if spec.flag.name == "eighth_route" else 13
        image.paste(fabric.resize((width, 8), NEAREST), (3, top))
        if spec.flag.name == "wang":
            tiny = pennant.resize((6, 4), NEAREST)
            image.paste(tiny, (3, 1), tiny)
        draw.point(((2, top), (2, top + 7)), fill=pale)
    return image


class Preview:
    def __init__(self, size, tiles, origin, scale, yaw, elevation):
        self.image = Image.new("RGBA", size)
        self.depths = [[-math.inf] * size[0] for _ in range(size[1])]
        self.tiles = tiles
        self.origin = origin
        self.scale = scale
        self.sine, self.cosine = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
        self.incline = math.sin(math.radians(elevation))
        self.height = math.cos(math.radians(elevation))

    def project(self, point):
        x, y, z = point
        distance = x * self.sine + z * self.cosine
        ox, oy = self.origin
        return (ox + self.scale * (x * self.cosine - z * self.sine),
                oy + self.scale * (self.incline * distance - self.height * y),
                self.height * distance + self.incline * y)

    def draw(self, parts, materials=None, offset=(0, 0, 0)):
        for part in parts:
            vertices = face_vertices(part)
            for side, face in part["faces"].items():
                a, b, c = vertices[side]
                points = a, b, c
                if "rotation" in face:
                    fourth = tuple(q + r - p for p, q, r in zip(a, b, c))
                    corners = a, b, fourth, c
                    turn = face["rotation"] // 90
                    points = tuple(corners[(index - turn) % 4] for index in (0, 1, 3))
                points = [self.project(tuple(p + shift for p, shift in zip(point, offset))) for point in points]
                slot = face["texture"][1:]
                texture = materials[slot].split("/")[-1] if materials else slot
                light = LIGHT[part.get("shade_direction_override", side)]
                paint_face(self.image, self.depths, points, self.tiles[texture], face["uv"], light)

    def place(self, model, x=0, y=0, z=0):
        self.draw(model["elements"], model["textures"], (x * 16, y * 16, z * 16))

    def block(self, tile, x, y, z, **surfaces):
        part = cuboid((0, 0, 0), (16, 16, 16), tile, **surfaces)
        self.draw([part], offset=(x * 16, y * 16, z * 16))


def read_tile(jar, path):
    with Image.open(BytesIO(jar.read("assets/minecraft/textures/" + path + ".png"))) as image:
        return image.convert("RGBA")


def vanilla_tiles(jar):
    names = ("bricks", "stone_bricks", "spruce_planks", "stripped_spruce_log", "glass",
             "iron_bars", "oak_door_top", "oak_door_bottom", "dirt", "grass_block_side",
             "smooth_stone", "white_wool")
    tiles = {name: read_tile(jar, "block/" + name) for name in names}
    tint = (116, 150, 72)
    top = read_tile(jar, "block/grass_block_top")
    overlay = read_tile(jar, "block/grass_block_side_overlay")
    for image in (top, overlay):
        image.putdata([tuple(channel * value // 255 for channel, value in zip(pixel, tint)) + (pixel[3],)
                       for pixel in image.getdata()])
    tiles["grass_block_top"] = top
    tiles["grass_block_side"].alpha_composite(overlay)
    return tiles


def paste(sheet, picture, pos):
    sheet.paste(picture, pos, picture)


def font(size):
    return ImageFont.load_default(size=size)


INK = "#f1e7cf"
MUTED = "#abb6ad"
ACCENT = "#d9b77a"
BACKGROUND = "#192326"
PANEL = "#253134"
EDGE = "#425154"


def tile_preview(model, form, tiles):
    is_wall = form == "wall"
    scale = 1.12 if is_wall else .95
    view = Preview((94, 104), tiles, (20 if is_wall else 16, 84 if is_wall else 97), scale, 0, 0)
    spacing = 24 if is_wall else 32
    if is_wall:
        for row in range(-1, 5):
            for column in range(-2, 5):
                view.block("stone_bricks", column, row, -1)
    for row in range(3):
        for column in range(3):
            view.place(model, column * (1 if is_wall else 1.35), row * spacing / 16)
    return view.image


def model_preview(model, form, tiles):
    is_wall = form == "wall"
    view = Preview((101, 121), tiles, (55, 70 if is_wall else 104), 3.4, 45, 23)
    if is_wall:
        view.block("stone_bricks", 0, 0, -1)
        view.block("stone_bricks", 0, -1, -1)
    else:
        view.block("smooth_stone", 0, -1, 0)
    view.place(model)
    return view.image


def contact_sheet(models, tiles, icons):
    sheet = Image.new("RGB", (1412, 702), BACKGROUND)
    draw = ImageDraw.Draw(sheet)
    draw.text((25, 21), "G2 / Faction flags", fill=INK, font=font(31))
    draw.text((26, 63), "BEATJAP    /    MINECRAFT 26.3", fill=ACCENT, font=font(15))
    draw.text((1386, 32), "45° block view  ·  16 px item  ·  3 × 3 placement", anchor="ra", fill=MUTED, font=font(16))

    for index, flag in enumerate(FLAGS):
        root_x, root_y = 22 + index % 4 * 346, 99 + index // 4 * 292
        draw.rectangle((root_x, root_y, root_x + 329, root_y + 276), fill=PANEL, outline=EDGE)
        draw.rectangle((root_x + 1, root_y + 1, root_x + 328, root_y + 3), fill=flag.ground)
        draw.text((root_x + 11, root_y + 12), flag.en, fill=INK, font=font(19))
        for col, form in enumerate(FORMS):
            if form == "wall" and not flag.wall:
                draw.text((root_x + 275, root_y + 117), "Existing\nwall painting", anchor="mm",
                          align="center", fill=MUTED, font=font(12))
                continue
            spec = Spec(flag, form)
            x, y = root_x + 9 + 105 * col, root_y + 44
            draw.rectangle((x, y, x + 101, y + 120), fill="#334144")
            draw.rectangle((x + 4, y + 126, x + 97, y + 229), fill="#2c393b")
            paste(sheet, model_preview(models[spec.name], form, tiles), (x, y))
            draw.rectangle((x + 66, y + 84, x + 99, y + 117), fill="#45514f", outline="#596663")
            paste(sheet, icons[spec.name].resize((32, 32), NEAREST), (x + 67, y + 85))
            draw.text((x + 5, y + 5), {"wood": "WOOD", "iron": "IRON", "wall": "WALL"}[form],
                      fill=INK, font=font(11))
            paste(sheet, tile_preview(models[spec.name], form, tiles), (x + 4, y + 126))
    sheet.save(PREVIEW / "gap_g2.png")


def player(view, skin, position):
    # Wide Steve's vanilla cuboid UV layout, including the outer skin layer.
    body = (
        ("head", (-4, 24, -4), (4, 32, 4), (0, 0), (32, 0)),
        ("body", (-4, 12, -2), (4, 24, 2), (16, 16), (16, 32)),
        ("right_arm", (-8, 12, -2), (-4, 24, 2), (40, 16), (40, 32)),
        ("left_arm", (4, 12, -2), (8, 24, 2), (32, 48), (48, 48)),
        ("right_leg", (-4, 0, -2), (0, 12, 2), (0, 16), (0, 32)),
        ("left_leg", (0, 0, -2), (4, 12, 2), (16, 48), (0, 48)),
    )
    parts = []
    for name, start, end, base, outer in body:
        w, h, d = (b - a for a, b in zip(start, end))
        for layer, (u, v) in enumerate((base, outer)):
            patch = f"steve_{name}_{layer}_"
            expand = .32 if layer else 0
            part = cuboid(tuple(.91 * (axis - expand) for axis in start),
                          tuple(.91 * (axis + expand) for axis in end), patch)
            rects = {
                "up": (u + d, v, w, d), "down": (u + d + w, v, w, d),
                "west": (u, v + d, d, h), "south": (u + d, v + d, w, h),
                "east": (u + d + w, v + d, d, h), "north": (u + 2 * d + w, v + d, w, h),
            }
            for side, (x, y, width, height) in rects.items():
                tile = Image.new("RGBA", (16, 16))
                tile.paste(skin.crop((x, y, x + width, y + height)), (0, 0))
                view.tiles[patch + side] = tile
                part["faces"][side] = surface(patch + side, (0, 0, width, height))
            parts.append(part)
    view.draw(parts, offset=position)


def terrain(view, width, paved):
    for x in range(-1, width + 1):
        for z in range(-2, 4):
            if (x, z) in paved:
                view.block("smooth_stone", x, -1, z)
            else:
                view.block("grass_block_side", x, -1, z,
                           up=surface("grass_block_top"), down=surface("dirt"))


def door(view, x):
    for height, tile in enumerate(("oak_door_bottom", "oak_door_top")):
        part = cuboid((0, 0, 12), (16, 16, 15), tile, (0, 0, 3, 16),
                      south=surface(tile), north=surface(tile, (16, 0, 0, 16)))
        view.draw([part], offset=(16 * x, 16 * height, 0))


def window(view, tile, x, y):
    # Reuse the vanilla metal bars or window glass on a thin, double-sided plane.
    faces = {"south": surface(tile), "north": surface(tile, (16, 0, 0, 16))}
    view.draw([{"from": (0, 0, 14), "to": (16, 16, 14), "faces": faces}], offset=(16 * x, 16 * y, 0))


def outpost(view, models, skin):
    terrain(view, 7, {(x, z) for x in (2, 3, 4) for z in (1, 2, 3)})
    for x in range(7):
        for y in range(3):
            if x == 3 and y < 2:
                continue
            if (x, y) == (1, 1):
                window(view, "iron_bars", x, y)
                view.block("spruce_planks", x, y, -1)
                continue
            view.block("stone_bricks" if y == 0 or x in (0, 6) else "bricks", x, y, 0)
    for x in range(7):
        for z in (-2, -1):
            view.block("stone_bricks", x, 2, z)
            if x in (0, 6):
                for y in (0, 1):
                    view.block("stone_bricks" if y == 0 else "bricks", x, y, z)
    for x in (0, 2, 6):
        view.block("stone_bricks", x, 3, 0)
    door(view, 3)
    view.place(models["g2_flag_hinomaru_iron"], 4, 3, 0)
    view.place(models["g2_flag_hinomaru_wall"], 5, 1, 1)
    player(view, skin, (50, 0, 35))


def aid_station(view, models):
    terrain(view, 5, {(x, 1) for x in range(4)})
    for x in range(5):
        for y in (0, 1):
            if x == 1:
                continue
            if x == 2 and y == 1:
                window(view, "glass", x, y)
                view.block("spruce_planks", x, y, -1)
                continue
            tile = "stripped_spruce_log" if x in (0, 4) else "white_wool"
            view.block(tile, x, y, 0)
    for z in (-2, -1, 0):
        for x in range(5):
            view.block("spruce_planks", x, 2, z)
            if x in (0, 4) and z < 0:
                for y in (0, 1):
                    view.block("white_wool", x, y, z)
    door(view, 1)
    view.place(models["g2_flag_red_cross_wall"], 3, 1, 1)
    view.place(models["g2_flag_red_cross_wood"], 5, 0, 1)


def scene_sheet(jar, models, tiles):
    sheet = Image.new("RGB", (1260, 662), BACKGROUND)
    draw = ImageDraw.Draw(sheet)
    draw.text((26, 22), "G2 / Flags in place", fill=INK, font=font(31))
    draw.text((27, 62), "BEATJAP    /    MINECRAFT 26.3", fill=ACCENT, font=font(15))
    draw.text((1234, 29), "Vanilla blocks and wide Steve skin", anchor="ra", fill=MUTED, font=font(16))
    cards = (
        (24, 653, (153, 284), "Brick outpost", "Hinomaru · iron pole and wall hanging"),
        (690, 546, (154, 284), "Field aid station", "Red Cross · wall hanging and wooden pole"),
    )
    skin = read_tile(jar, "entity/player/wide/steve")
    for index, (left, width, origin, title, subtitle) in enumerate(cards):
        draw.rectangle((left, 100, left + width, 630), fill=PANEL, outline=EDGE)
        draw.rectangle((left + 11, 157, left + width - 11, 616), fill="#374647")
        draw.text((left + 13, 114), title, fill=INK, font=font(22))
        draw.text((left + width - 13, 124), subtitle, anchor="ra", fill=MUTED, font=font(13))
        view = Preview((width - 22, 458), tiles, origin, 3.35, 23, 23)
        if index == 0:
            outpost(view, models, skin)
        else:
            aid_station(view, models)
        paste(sheet, view.image, (left + 11, 157))
    sheet.save(PREVIEW / "gap_g2_scene.png")


def save_assets(tiles, models, icons):
    for family, sprites in (("block", tiles), ("item", icons)):
        directory = ASSETS / "textures" / family
        directory.mkdir(parents=True, exist_ok=True)
        for name, sprite in sprites.items():
            sprite.save(directory / (name + ".png"))

    yaw = {"south": 0, "west": 90, "north": 180, "east": 270}
    for spec in SPECS:
        name = spec.name
        variants = {"facing=" + direction: {"model": "beatjap:block/" + name,
                                           **({"y": turn} if turn else {})}
                    for direction, turn in yaw.items()}
        put_json(ASSETS / f"blockstates/{name}.json", {"variants": variants})
        put_json(ASSETS / f"models/block/{name}.json", models[name])
        put_json(ASSETS / f"models/item/{name}.json", {
            "parent": "minecraft:item/generated", "textures": {"layer0": "beatjap:item/" + name},
        })
        put_json(ASSETS / f"items/{name}.json", {
            "model": {"type": "minecraft:model", "model": "beatjap:item/" + name},
        })
    put_json(MOD.parent / "_lang_fragment.json", {
        language: {"block.beatjap." + spec.name: spec.label[index] for spec in SPECS}
        for index, language in enumerate(("zh_cn", "en_us"))
    })


def main(client_jar):
    tiles = hardware_tiles()
    pennant = pennant_tiles()
    for index, name in enumerate(PENNANT):
        tiles[name] = pennant.crop((16 * index, 0, 16 * (index + 1), 16))
    for index, flag in enumerate(FLAGS):
        for vertical in (False, True) if flag.wall else (False,):
            spec = Spec(flag, "wall" if vertical else "wood")
            tiles[spec.cloth] = cloth_tile(flag, vertical, seed=12630 + index * 2 + vertical)
    models = {spec.name: block_model(spec) for spec in SPECS}
    icons = {spec.name: icon(spec, tiles[spec.cloth], pennant) for spec in SPECS}

    with ZipFile(client_jar) as jar:
        preview_tiles = {**tiles, **vanilla_tiles(jar)}
        PREVIEW.mkdir(exist_ok=True)
        save_assets(tiles, models, icons)
        contact_sheet(models, preview_tiles, icons)
        scene_sheet(jar, models, preview_tiles)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT, help="Minecraft 26.3 client jar for previews.")
    main(parser.parse_args().client_jar)
