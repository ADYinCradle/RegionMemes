"""Generate the Beatjap guitar case and its contact sheet with Pillow."""

import json
import math
import random
from array import array
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


WORKTREE = Path(__file__).resolve().parents[2]
ASSETS = WORKTREE / "beatjap/src/main/resources/assets/beatjap"
ITEM = "bangdream_guitar_rifle_case"
ATLAS_SIZE = 256
SKIN_SIZE = (112, 192)
TEXELS = 8
FACES = ("north", "south", "east", "west", "up", "down")
LID_PIVOT = (8, 0, 8.02)
LID_ANGLE = 7.5

# Top and bottom are shared across the trays, rim, liner and molded front.
PROFILE = (
    (-3.7, -3.35, 5.15, 11.0),
    (-3.35, -2.82, 4.2, 11.92),
    (-2.82, -2.05, 3.45, 12.68),
    (-2.05, -.8, 3.02, 13.05),
    (-.8, 1.15, 2.86, 13.16),
    (1.15, 2.18, 3.16, 12.88),
    (2.18, 3.05, 3.7, 12.38),
    (3.05, 4.0, 4.1, 11.9),
    (4.0, 4.95, 4.26, 11.59),
    (4.95, 5.82, 3.91, 11.94),
    (5.82, 6.65, 3.80, 12.12),
    (6.65, 7.45, 4.16, 11.89),
    (7.45, 8.1, 4.95, 11.31),
    (8.1, 8.65, 5.72, 10.58),
    (8.65, 9.1, 6.24, 9.95),
    (9.1, 14.85, 6.50, 9.54),
    (14.85, 15.55, 6.12, 9.88),
    (15.55, 16.2, 5.83, 10.39),
    (16.2, 17.55, 5.74, 10.52),
    (17.55, 18.02, 6.07, 10.2),
    (18.02, 18.3, 6.61, 9.80),
)

MATERIALS = {
    "case_edge": ("a93965", "mold"),
    "case_highlight": ("f477a5", "mold"),
    "rear_edge": ("97325b", "mold"),
    "rubber": ("3e233a", "woven"),
    "liner": ("422c46", "woven"),
    "zipper": ("4b2941", "zipper"),
    "zipper_open": ("874563", "zipper"),
    "webbing": ("57415a", "strap"),
    "metal": ("9895a4", "metal"),
    "pull": ("e6b898", "metal"),
    "blued": ("556273", "metal"),
    "collar": ("82909c", "metal"),
    "sight": ("353743", "metal"),
    "wood": ("845138", "wood"),
    "muzzle": ("788895", "bore"),
    "acrylic_blue": ("38a9b1", "metal"),
    "acrylic_pink": ("e86e87", "metal"),
    "acrylic_purple": ("8b70be", "metal"),
    "acrylic_gold": ("d49944", "metal"),
    "acrylic_green": ("6b9c69", "metal"),
}
BADGES = (
    ("blue", "#77e4df", "#1f6775", "star"),
    ("pink", "#ff9eae", "#8c3159", "cat"),
    ("purple", "#c3a7ff", "#5a4088", "note"),
    ("gold", "#ffcd72", "#855332", "bolt"),
    ("green", "#c2e695", "#4f7359", "heart"),
)


def color_shift(rgb, delta):
    return tuple(min(255, max(0, channel + delta)) for channel in rgb)


def skin_xy(x, y):
    return ((x - 1) * TEXELS, (20 - y) * TEXELS)


def skin_rect(left, low, right, high):
    return (*skin_xy(left, high), *skin_xy(right, low))


def tray_profile(inset):
    for low, high, left, right in PROFILE:
        yield max(low, PROFILE[0][0] + inset), min(high, PROFILE[-1][1] - inset), left + inset, right - inset


def shell_skin(front):
    rng = random.Random(287 if front else 288)
    mask = Image.new("L", SKIN_SIZE)
    draw = ImageDraw.Draw(mask)
    for low, high, left, right in tray_profile(.18 if front else .22):
        if high > low:
            draw.rectangle(tuple(round(value) for value in skin_rect(left, low, right, high)), fill=255)
    rim = mask.filter(ImageFilter.MinFilter(5)).load()
    slope = mask.filter(ImageFilter.MinFilter(9)).load()
    panel = Image.new("RGB", SKIN_SIZE)
    texture = panel.load()
    for y in range(SKIN_SIZE[1]):
        for x in range(SKIN_SIZE[0]):
            sheen = 11 * math.exp(-((x - 40) / 22) ** 2) - 7 * x / SKIN_SIZE[0]
            base = (224, 87, 139) if front else (185, 65, 113)
            trim = (9 if x < 56 else -20) if not rim[x, y] else (-11 if not slope[x, y] else 0)
            texture[x, y] = color_shift(base, round(sheen + trim) + rng.randrange(-4, 5))
    draw = ImageDraw.Draw(panel)
    # Molded ribs and scuffs remain visible between the individual decals.
    for x, y, length in ((7.23, 13.4, 2.5), (7.59, 13.2, 2.0), (8.96, 13.2, 1.25),
                         (3.72, .63, 1.72), (4.02, .56, 1.1), (11.83, 1.17, 1.27),
                         (6.25, 17.18, .83), (6.68, 17.37, 1.01)):
        px, py = map(round, skin_xy(x, y))
        draw.line((px, py, px, py + round(length * TEXELS)), fill="#f789ad" if front else "#d1638e")
        draw.line((px + 1, py + 1, px + 1, py + round(length * TEXELS)), fill="#bb4777" if front else "#8e335d")
    for _ in range(22):
        x, y = rng.randrange(20, 94), rng.randrange(20, 177)
        if slope[x, y]:
            draw.line((x, y, x + rng.randrange(1, 4), y - 1), fill="#e77da2" if front else "#cd6b90")
    return panel


def draw_icon(draw, kind, center, radius, ink):
    x, y = center

    def poly(points):
        draw.polygon([(x + radius * u, y + radius * v) for u, v in points], fill=ink)

    if kind == "star":
        poly([((1 if i % 2 == 0 else .45) * math.sin(i * math.pi / 5),
               -(1 if i % 2 == 0 else .45) * math.cos(i * math.pi / 5)) for i in range(10)])
    elif kind == "bolt":
        poly(((.05, -1), (-.8, .06), (-.13, .06), (-.34, 1), (.85, -.28), (.15, -.28), (.56, -1)))
    elif kind == "note":
        poly(((0, -.7), (.92, -.95), (.92, .39), (.68, .39), (.68, -.4), (.23, -.28), (.23, .63), (0, .63)))
        draw.ellipse((x - radius * .57, y + radius * .40, x + radius * .22, y + radius * .88), fill=ink)
        draw.ellipse((x + radius * .12, y + radius * .17, x + radius * .91, y + radius * .65), fill=ink)
    elif kind == "cat":
        poly(((-.86, -.87), (-.33, -.55), (.33, -.55), (.86, -.87), (.90, .35), (.55, .68), (-.55, .68), (-.9, .35)))
        draw.point((round(x - radius * .4), round(y)), fill="#fff5de")
        draw.point((round(x + radius * .4), round(y)), fill="#fff5de")
    elif kind == "heart":
        poly(((-.95, -.25), (-.72, -.72), (-.25, -.75), (0, -.42), (.25, -.75), (.72, -.72),
              (.95, -.25), (.65, .25), (0, .91), (-.65, .25)))


def sticker(panel, position, size, angle, paint):
    decal = Image.new("RGBA", size)
    paint(ImageDraw.Draw(decal))
    decal = decal.rotate(angle, Image.Resampling.NEAREST, expand=True)
    cx, cy = skin_xy(*position)
    x, y = round(cx - decal.width / 2), round(cy - decal.height / 2)
    panel.paste("#943b68", (x, y + 1, x + decal.width, y + 1 + decal.height), decal.getchannel("A"))
    panel.paste(decal, (x, y), decal)


def armband(draw):
    draw.rounded_rectangle((0, 0, 49, 21), radius=2, fill="#ffe299")
    draw.rectangle((2, 2, 47, 19), fill="#d89937")
    draw.rectangle((4, 4, 45, 17), fill="#efbf55")
    draw.line((4, 4, 44, 4), fill="#ffe191")
    for x in range(3, 47, 3):
        draw.point((x, 2), fill="#fff1b0")
        draw.point((x, 19), fill="#fff1b0")

    # Hand-drawn simplified Chinese, independent of installed system fonts.
    glyphs = (
        (((5, 0), (4, 2)), ((2, 2), (10, 2), (10, 6), (2, 6), (2, 2)),
         ((2, 4), (10, 4)), ((1, 8), (11, 8)), ((2, 10), (10, 10)), ((0, 12), (12, 12)), ((6, 8), (6, 12))),
        (((0, 4), (5, 4)), ((2, 1), (2, 12)), ((5, 3), (10, 3), (10, 10), (9, 12), (7, 12)),
         ((7, 0), (7, 6), (6, 9), (4, 12)), ((4, 6), (5, 8)), ((11, 6), (12, 9))),
        (((1, 3), (1, 1), (11, 1), (11, 3)), ((2, 4), (10, 4)), ((5, 3), (3, 7), (10, 7)),
         ((6, 6), (6, 12)), ((0, 10), (12, 10))),
    )
    for index, glyph in enumerate(glyphs):
        for stroke in glyph:
            draw.line([(5 + 14 * index + x, 4 + y) for x, y in stroke], fill="#271b27")


def decorate_lid(panel):
    def record(draw):
        draw.ellipse((0, 0, 23, 23), fill="#fff0c9")
        draw.ellipse((2, 2, 21, 21), fill="#343450")
        draw.arc((4, 4, 19, 19), 160, 315, fill="#72e2d6")
        draw.arc((6, 6, 17, 17), 0, 145, fill="#b494ed")
        draw.ellipse((8, 8, 15, 15), fill="#fa8a7f")
        draw.rectangle((11, 11, 12, 12), fill="#343450")

    def cassette(draw):
        draw.rounded_rectangle((0, 0, 29, 16), radius=3, fill="#fff4e5")
        draw.rounded_rectangle((2, 2, 27, 14), radius=2, fill="#5dbace")
        draw.rectangle((4, 4, 25, 6), fill="#c8f7ea")
        draw.rounded_rectangle((6, 7, 23, 11), radius=2, fill="#293b55")
        draw.ellipse((7, 8, 10, 10), fill="#feeeab")
        draw.ellipse((19, 8, 22, 10), fill="#feeeab")
        draw.rectangle((10, 13, 19, 14), fill="#537589")

    def wave(draw):
        draw.rounded_rectangle((0, 0, 21, 10), radius=2, fill="#eee2fa")
        draw.rectangle((2, 2, 19, 8), fill="#614674")
        draw.line(((3, 5), (6, 5), (8, 3), (10, 7), (13, 4), (16, 5), (18, 5)), fill="#9cf6df")

    def ticket(draw):
        draw.polygon(((1, 0), (16, 0), (19, 4), (19, 10), (0, 10), (0, 2)), fill="#fff0d9")
        draw.rectangle((2, 2, 15, 8), fill="#e27c9f")
        for x in (4, 6, 7, 10, 12, 13):
            draw.line((x, 3, x, 7), fill="#5f3d68")
        draw.line((17, 4, 17, 8), fill="#ffc967")

    def icon_decal(kind, size, paper, ink):
        def paint(draw):
            cx, cy = (size[0] - 1) / 2, (size[1] - 1) / 2
            radius = min(cx, cy)
            draw_icon(draw, kind, (cx, cy), radius, "#fff2e5")
            draw_icon(draw, kind, (cx, cy), radius - 2, paper)
            if radius > 7:
                draw.point((int(cx - 1), int(cy - 2)), fill=ink)
        return paint

    sticker(panel, (8.05, 3.32), (50, 22), -5, armband)
    sticker(panel, (5.75, -.22), (24, 24), -5, record)
    sticker(panel, (9.45, -1.32), (30, 17), 10, cassette)
    sticker(panel, (11.34, .93), (19, 21), -11, icon_decal("bolt", (19, 21), "#ad79f1", "#643e90"))
    sticker(panel, (5.95, 6.03), (22, 11), 12, wave)
    sticker(panel, (9.06, 6.70), (20, 11), -10, ticket)
    sticker(panel, (10.91, 5.78), (13, 13), 13, icon_decal("heart", (13, 13), "#fc8d73", "#7e4561"))
    sticker(panel, (7.98, 10.96), (16, 19), -13, icon_decal("note", (16, 19), "#70e9d6", "#315c7d"))
    sticker(panel, (8.04, 14.02), (17, 17), 7, icon_decal("star", (17, 17), "#ffd174", "#c47244"))
    sticker(panel, (8.65, 16.80), (20, 11), -8, wave)
    sticker(panel, (6.9, 16.15), (10, 10), 10, icon_decal("star", (10, 10), "#f9a6cb", "#b45e88"))


def material_tile(base, finish, rng):
    tile = Image.new("RGB", (16, 16))
    rgb = tuple(bytes.fromhex(base))
    for y in range(16):
        for x in range(16):
            n = rng.randrange(-4, 5)
            if finish in ("woven", "strap"):
                n += 5 if (x + y) % 2 else -8
            if finish == "strap" and x in (2, 13) and y % 5 < 3:
                n += 34
            if finish in ("metal", "mold"):
                n += 13 if x < 3 else -7 if x > 12 else 0
            if finish == "wood":
                n += (x * 17 + x * x) % 26 - 12
            tile.putpixel((x, y), color_shift(rgb, n))
    draw = ImageDraw.Draw(tile)
    if finish == "zipper":
        draw.rectangle((5, 0, 11, 15), fill="#362238")
        for y in range(0, 16, 4):
            draw.line((5, y, 9, y), fill="#bd97a1")
            draw.line((7, y + 2, 11, y + 2), fill="#e1adad")
    elif finish == "bore":
        draw.ellipse((2, 2, 13, 13), fill="#414c5f")
        draw.ellipse((4, 4, 11, 11), fill="#1f202a")
        draw.arc((2, 2, 13, 13), 25, 166, fill="#b2b7bc")
    return tile


def create_atlas():
    atlas = Image.new("RGB", (ATLAS_SIZE, ATLAS_SIZE), "#64394e")
    lid = shell_skin(front=True)
    decorate_lid(lid)
    atlas.paste(lid, (0, 0))
    atlas.paste(shell_skin(front=False), (112, 0))
    slots = {}
    for index, (name, (rgb, finish)) in enumerate(MATERIALS.items()):
        x, y = 224 + 16 * (index % 2), 16 * (index // 2)
        atlas.paste(material_tile(rgb, finish, random.Random(770 + index)), (x, y))
        slots[name] = (x, y, x + 16, y + 16)
    for index, (name, paper, ink, icon) in enumerate(BADGES):
        x, y = 2 + index * 20, 194
        charm = Image.new("RGB", (16, 16), ink)
        draw = ImageDraw.Draw(charm)
        draw.ellipse((0, 0, 15, 15), fill=paper)
        draw.arc((1, 1, 14, 14), 195, 285, fill="#fff6e5", width=2)
        draw_icon(draw, icon, (7.5, 8), 4.5, ink)
        draw.point((5, 2), fill="#fff9f7")
        atlas.paste(charm, (x, y))
        slots[f"charm_{name}"] = (x, y, x + 16, y + 16)
    return atlas, slots


def pack_uv(rect):
    return [round(value * 16 / ATLAS_SIZE, 5) for value in rect]


class Geometry:
    def __init__(self, slots):
        self.slots = slots
        self.elements = []

    def box(self, start, end, material, faces=None, rotation=None):
        faces = faces or {}
        element = {"from": [round(v, 4) for v in start], "to": [round(v, 4) for v in end], "faces": {}}
        for side in FACES:
            tile = faces.get(side, material)
            rect = self.slots[tile] if isinstance(tile, str) else tile
            element["faces"][side] = {"uv": pack_uv(rect), "texture": "#atlas"}
        if rotation:
            element["rotation"] = rotation
        self.elements.append(element)

    def tray(self, depth, material, inset=0, face=None, rotation=None):
        for low, high, left, right in tray_profile(inset):
            if high <= low:
                continue
            faces = {}
            if face == "south":
                faces[face] = skin_rect(left, low, right, high)
            elif face == "north":
                rect = skin_rect(16 - right, low, 16 - left, high)
                faces[face] = tuple(value + 112 if i % 2 == 0 else value for i, value in enumerate(rect))
            self.box((left, low, depth[0]), (right, high, depth[1]), material, faces, rotation)

    def ribbon(self, start, end, depth, width, material):
        x, y = start
        dx, dy = end[0] - x, end[1] - y
        angle = math.degrees(math.atan2(-dx, dy))
        rotation = {"origin": [x, y, depth[0]], "axis": "z", "angle": round(angle, 4)}
        self.box((x - width / 2, y - .09, depth[0]),
                 (x + width / 2, y + math.hypot(dx, dy) + .09, depth[1]), material, rotation=rotation)

    def charm(self, x, y, name):
        u, v, _, _ = self.slots[f"charm_{name}"]
        size = .99
        for top, bottom, inset in ((0, 2, 5), (2, 4, 2), (4, 12, 0), (12, 14, 2), (14, 16, 5)):
            front = (u + inset, v + top, u + 16 - inset, v + bottom)
            left = x + (inset - 8) * size / 16
            right = x + (8 - inset) * size / 16
            self.box((left, y + (8 - bottom) * size / 16, 8.61), (right, y + (8 - top) * size / 16, 8.78),
                     f"acrylic_{name}", {"south": front, "north": front})


def build_case(g):
    tilt = {"origin": LID_PIVOT, "axis": "x", "angle": LID_ANGLE}
    g.tray((4.9, 5.16), "rear_edge", inset=.22, face="north")
    g.tray((5.16, 7.54), "rear_edge")
    g.tray((7.54, 7.98), "rubber")
    g.tray((7.97, 8.06), "liner", inset=.22)
    for low, high, left, right in PROFILE:
        if high <= 8.1:
            # Below the slider, the zip tape still joins the front and rear trays.
            depth = max(8.13, 8.04 + high * math.sin(math.radians(LID_ANGLE)))
            g.box((left + .07, low, 7.98), (right - .07, high, depth), "zipper")
        else:
            g.box((left + .12, low, 7.96), (right - .12, high, 8.14), "zipper_open")
    g.tray((8.02, 8.3), "rubber", rotation=tilt)
    g.tray((8.3, 9.11), "case_edge", rotation=tilt)
    g.tray((9.11, 9.38), "case_highlight", inset=.18, face="south", rotation=tilt)

    # Recessed carry handle opposite the shoulder strap.
    for low, high in ((1.24, 1.81), (4.0, 4.55)):
        g.box((1.76, low, 6.12), (4.47, high, 7.19), "rubber")
        g.box((1.73, low + .09, 6.18), (2.33, high - .08, 7.23), "metal")
    g.box((1.4, 1.63, 6.14), (2.06, 4.14, 7.16), "rubber")
    g.box((1.3, 2.0, 6.23), (1.53, 3.8, 7.11), "webbing")

    # Open pull and the two bright end stops on the lid and tray rims.
    g.box((10.63, 7.57, 8.45), (11.19, 8.12, 9.29), "metal")
    g.ribbon((11.48, 6.89), (11.1, 7.7), (9.19, 9.47), .38, "pull")
    g.box((10.15, 16.64, 7.93), (10.49, 17.16, 8.19), "metal")
    g.box((10.13, 16.65, 8.01), (10.40, 17.13, 8.33), "metal", rotation=tilt)


def build_barrel(g):
    # Visible sleeve, muzzle collar, offset sight and a sliver of the fore-end.
    g.box((8.53, 12.65, 8.28), (9.45, 18.83, 9.14), "wood")
    g.box((8.71, 17.65, 8.47), (9.41, 19.01, 8.97), "wood")
    g.box((7.64, 13.77, 8.4), (8.84, 20.93, 9.21), "blued")
    g.box((7.81, 13.77, 8.22), (8.67, 20.93, 9.39), "blued")
    g.box((7.57, 20.86, 8.21), (8.91, 21.28, 9.39), "collar", {"up": "muzzle"})
    g.box((7.59, 18.45, 8.20), (9.48, 18.88, 9.37), "sight")
    g.box((8.98, 18.86, 8.50), (9.20, 19.96, 8.77), "collar")
    g.box((7.30, 19.73, 8.52), (7.69, 20.2, 9.08), "blued")
    g.box((7.05, 19.81, 8.68), (7.33, 20.09, 8.94), "sight")


def build_strap(g):
    path = ((12.05, -.95), (13.18, -.65), (13.94, .39), (14.02, 2.31),
            (13.33, 6.49), (12.26, 9.46), (10.72, 12.2), (9.48, 12.63))
    for start, end in zip(path, path[1:]):
        g.ribbon(start, end, (7.82, 8.24), .69, "webbing")
    g.box((9.15, 12.31, 7.45), (9.98, 12.91, 8.31), "metal")
    g.box((11.89, -1.23, 7.53), (12.52, -.68, 8.45), "metal")
    g.ribbon((11.79, 9.6), (11.52, 10.21), (8.25, 8.47), .94, "metal")
    g.ribbon((11.85, 9.73), (11.65, 10.11), (8.46, 8.49), .58, "webbing")
    charm_centers = ((13.06, 8.55), (13.62, 7.45), (14.13, 6.28), (14.36, 5.10), (14.59, 3.90))
    for (x, y), (name, _, _, _) in zip(charm_centers, BADGES):
        g.ribbon((x - .04, y + .36), (x - .49, y + .76), (8.14, 8.73), .16, "metal")
        g.box((x - .11, y + .32, 8.55), (x + .11, y + .57, 8.8), "metal")
        g.charm(x, y, name)


def transform(rotation, translation, scale):
    return {"rotation": rotation, "translation": translation, "scale": [scale] * 3}


DISPLAY = {
    "gui": transform([18, -26, -32], [-.04, .25, 0], .64),
    "fixed": transform([0, 0, -22], [0, -.35, 0], .55),
    "ground": transform([67, 0, -13], [0, 3.2, 0], .44),
    "firstperson_righthand": transform([27, -22, -37], [1.9, -2.5, 1], .66),
    "firstperson_lefthand": transform([27, -22, -37], [1.9, -2.5, 1], .66),
    "thirdperson_righthand": transform([88, -10, -38], [2.0, -1.9, 2.1], .80),
    "thirdperson_lefthand": transform([88, -10, -38], [2.0, -1.9, 2.1], .80),
}


def put_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if "elements" in data:
        head = json.dumps({k: v for k, v in data.items() if k != "elements"}, indent=2)
        boxes = ",\n    ".join(json.dumps(box, separators=(",", ":")) for box in data["elements"])
        content = head[:-2] + ',\n  "elements": [\n    ' + boxes + "\n  ]\n}"
    else:
        content = json.dumps(data, ensure_ascii=False, indent=2)
    path.write_text(content + "\n", encoding="utf-8", newline="\n")


def rotate(vector, axis, angle):
    x, y, z = vector
    radians = math.radians(angle)
    s, c = math.sin(radians), math.cos(radians)
    if axis == "x":
        return x, c * y - s * z, s * y + c * z
    if axis == "y":
        return c * x + s * z, y, c * z - s * x
    return c * x - s * y, s * x + c * y, z


def view_position(vertex, element_rotation, display):
    if element_rotation:
        pivot = element_rotation["origin"]
        offset = tuple(v - origin for v, origin in zip(vertex, pivot))
        turned = rotate(offset, element_rotation["axis"], element_rotation["angle"])
        vertex = tuple(v + origin for v, origin in zip(turned, pivot))
    adjusted = tuple((v - 8) * scale for v, scale in zip(vertex, display["scale"]))
    for axis, angle in reversed(tuple(zip("xyz", display["rotation"]))):
        adjusted = rotate(adjusted, axis, angle)
    return tuple(v + shift for v, shift in zip(adjusted, display["translation"]))


def view_faces(elements, display):
    for element in elements:
        x0, y0, z0 = element["from"]
        x1, y1, z1 = element["to"]
        # Each triple is the top left, top right and bottom left of its texture.
        corners = {
            "south": ((x0, y1, z1), (x1, y1, z1), (x0, y0, z1)),
            "north": ((x1, y1, z0), (x0, y1, z0), (x1, y0, z0)),
            "east": ((x1, y1, z1), (x1, y1, z0), (x1, y0, z1)),
            "west": ((x0, y1, z0), (x0, y1, z1), (x0, y0, z0)),
            "up": ((x0, y1, z0), (x1, y1, z0), (x0, y1, z1)),
            "down": ((x0, y0, z1), (x1, y0, z1), (x0, y0, z0)),
        }
        for name, face in element["faces"].items():
            vertices = tuple(view_position(vertex, element.get("rotation"), display) for vertex in corners[name])
            yield vertices, tuple(value * ATLAS_SIZE / 16 for value in face["uv"])


def render_view(atlas, elements, size, display, pixels_per_unit, center=None):
    """Preview the emitted cuboids with orthographic UV mapping and a depth buffer."""
    sampling = 2
    w, h = (dimension * sampling for dimension in size)
    layer = Image.new("RGBA", (w, h))
    pixels = layer.load()
    texels = atlas.load()
    depth = array("f", [-100.0]) * (w * h)
    factor = pixels_per_unit * sampling
    faces = list(view_faces(elements, display))
    if center is None:
        all_points = [vertex for vertices, _ in faces for vertex in vertices]
        middle = [(min(p[i] for p in all_points) + max(p[i] for p in all_points)) / 2 for i in range(2)]
        cx, cy = w / 2 - middle[0] * factor, h / 2 + middle[1] * factor
    else:
        cx, cy = (value * sampling for value in center)

    for (a, b, c), (u0, v0, u1, v1) in faces:
        ax, ay = cx + a[0] * factor, cy - a[1] * factor
        ux, uy, uz = (b[0] - a[0]) * factor, (a[1] - b[1]) * factor, b[2] - a[2]
        vx, vy, vz = (c[0] - a[0]) * factor, (a[1] - c[1]) * factor, c[2] - a[2]
        det = ux * vy - uy * vx
        if det < .001:
            continue
        xs, ys = (ax, ax + ux, ax + vx, ax + ux + vx), (ay, ay + uy, ay + vy, ay + uy + vy)
        left, right = max(0, math.floor(min(xs))), min(w, math.ceil(max(xs)))
        top, bottom = max(0, math.floor(min(ys))), min(h, math.ceil(max(ys)))
        # Projected cross product with a light above and left of the viewer.
        nx = (uy * vz - uz * vy) * factor
        ny = (uz * vx - ux * vz) * factor
        light = (-.32 * nx - .58 * ny + .75 * det) / math.sqrt(nx * nx + ny * ny + det * det)
        gain = .72 + .35 * max(0, light)
        for y in range(top, bottom):
            py = y + .5 - ay
            for x in range(left, right):
                px = x + .5 - ax
                u = (px * vy - py * vx) / det
                v = (py * ux - px * uy) / det
                if 0 <= u < 1 and 0 <= v < 1:
                    index = y * w + x
                    z = a[2] + u * uz + v * vz
                    if z > depth[index] + .00001:
                        depth[index] = z
                        rgb = texels[int(u0 + u * (u1 - u0)), int(v0 + v * (v1 - v0))]
                        pixels[x, y] = (*(min(255, round(channel * gain)) for channel in rgb), 255)
    return layer.resize(size, Image.Resampling.LANCZOS)


def save_preview(atlas, elements):
    sheet = Image.new("RGB", (1180, 568), "#161522")
    draw = ImageDraw.Draw(sheet)
    draw.text((22, 15), "GUITAR RIFLE CASE", font=ImageFont.load_default(size=18), fill="#f5dae5")
    draw.text((1158, 19), "BEATJAP / ITEM MODEL", anchor="ra", font=ImageFont.load_default(size=12), fill="#b4a0b7")
    size = (370, 500)
    views = (
        ("SIDE", transform([0, 0, 0], [0, 0, 0], 1), 17.7),
        ("45 DEG", transform([11, -45, 0], [0, 0, 0], 1), 17.7),
        ("GUI", DISPLAY["gui"], 16),
    )
    for index, (label, display, pixels_per_unit) in enumerate(views):
        x, y = 19 + index * 386, 48
        panel = Image.new("RGB", size, "#242031")
        panel_draw = ImageDraw.Draw(panel)
        for row in range(size[1]):
            tone = round(8 * math.sin(math.pi * row / size[1]))
            panel_draw.line((0, row, size[0] - 1, row), fill=(32 + tone, 28 + tone, 44 + tone))
        panel_draw.rectangle((0, 0, size[0] - 1, size[1] - 1), outline="#4e3c55")
        panel_draw.text((13, 12), label, font=ImageFont.load_default(size=13), fill="#dac9d8")
        center = None
        if label == "GUI":
            center = (185, 250)
            panel_draw.rectangle((55, 120, 314, 379), fill="#1b1927", outline="#5a485e", width=2)
            panel_draw.line((57, 377, 312, 377), fill="#776376")
            panel_draw.line((312, 122, 312, 377), fill="#776376")
        item = render_view(atlas, elements, size, display, pixels_per_unit, center)
        panel.paste(item, mask=item.getchannel("A"))
        sheet.paste(panel, (x, y))
    path = WORKTREE / "_preview/guitar_case.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)


def main():
    atlas, slots = create_atlas()
    geometry = Geometry(slots)
    build_case(geometry)
    build_barrel(geometry)
    build_strap(geometry)

    model = f"beatjap:item/{ITEM}"
    put_json(ASSETS / f"items/{ITEM}.json", {"model": {"type": "minecraft:model", "model": model}})
    put_json(ASSETS / f"models/item/{ITEM}.json", {
        "gui_light": "front",
        "textures": {"atlas": model, "particle": "#atlas"},
        "display": DISPLAY,
        "elements": geometry.elements,
    })
    texture = ASSETS / f"textures/item/{ITEM}.png"
    texture.parent.mkdir(parents=True, exist_ok=True)
    atlas.save(texture)
    key = f"item.beatjap.{ITEM}"
    put_json(WORKTREE / "_lang_fragment.json", {
        "zh_cn": {key: "邦邦人皇协军吉他盒"},
        "en_us": {key: "Bang Dream Fan's Puppet Army Guitar Case"},
    })
    save_preview(atlas, geometry.elements)


if __name__ == "__main__":
    main()
