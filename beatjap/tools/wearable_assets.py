"""Generate BeatJap's five wearables and their contact sheet.

Run with Python 3.10+ and Pillow 12: python -I beatjap/tools/wearable_assets.py
The painted Chinese lettering uses the Windows Microsoft YaHei Bold font.
"""

import json
import math
import random
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFont, ImageOps


WORKTREE = Path(__file__).resolve().parents[2]
ASSETS = WORKTREE / "beatjap/src/main/resources/assets/beatjap"
NS = "beatjap"
SEED = 24701
TEXEL = 8
ATLAS_SIZE = (64 * TEXEL, 32 * TEXEL)
ICON_SIZE = (64, 64)
CLEAR = (0, 0, 0, 0)
SIDES = ("west", "front", "east", "back")
TONE = {"west": -11, "front": 3, "east": -6, "back": -5, "top": 10, "bottom": -23}

# MC 26.3 LayerDefinitions, HumanoidModel.createBaseArmorMesh and ModelPart.Cube.
PARTS = {"body": (16, 16, 8, 12, 4), "arm": (40, 16, 4, 12, 4), "leg": (0, 16, 4, 12, 4)}


def rgba(size):
    return Image.new("RGBA", size)


@lru_cache
def color(value):
    return ImageColor.getrgb(value)


def shade(value, light):
    return tuple(max(0, min(255, int(c + light))) for c in color(value))


def cloth(size, base, rng, tone=0):
    image = rgba(size)
    pix = image.load()
    width, height = size
    for y in range(height):
        for x in range(width):
            fold = 4 * math.cos(x * math.tau / width) - 5 * y / height
            grain = rng.randint(-3, 3) + 2 * ((x + y) % 2)
            pix[x, y] = (*shade(base, tone + fold + grain), 255)
    return image


def uv_faces(part):
    u, v, w, h, d = PARTS[part]
    faces = {"top": (u + d, v, w, d), "bottom": (u + d + w, v, w, d)}
    for side, width in zip(SIDES, (d, w, d, w)):
        faces[side] = (u, v + d, width, h)
        u += width
    return {side: tuple(c * TEXEL for c in box) for side, box in faces.items()}


def part_surfaces(part, paint):
    return {side: paint(side, (w, h)) for side, (_, _, w, h) in uv_faces(part).items()}


def add_part(atlas, part, surfaces):
    for side, (x, y, _, _) in uv_faces(part).items():
        atlas.paste(surfaces[side], (x, y))


@lru_cache
def font(size):
    return ImageFont.truetype("msyhbd.ttc", size)


@lru_cache
def glyph(character, size):
    # Oversample before fitting each character into a square inked cell.
    image = Image.new("L", (112, 112))
    ImageDraw.Draw(image).text((56, 56), character, font=font(88), fill=255, anchor="mm")
    image = image.crop(image.getbbox())
    image.thumbnail((size, size), Image.Resampling.LANCZOS)
    return image.point(lambda ink: 255 if ink >= 104 else 0)


def lettering(image, lines, x, y, size, ink, gap=2, leading=2):
    for line in lines:
        width = len(line) * (size + gap) - gap
        start = x - width // 2
        for index, character in enumerate(line):
            mask = glyph(character, size)
            left = start + index * (size + gap) + (size - mask.width) // 2
            top = y + (size - mask.height) // 2
            image.paste(ink, (left, top, left + mask.width, top + mask.height), mask)
        y += size + leading


def foliage(draw, x, y, scale, turn):
    leaves = (
        ((-16, 0), (-23, -4), (-23, -12), (-15, -11), (-13, -5)),
        ((-11, 5), (-17, 5), (-22, 13), (-13, 12), (-8, 7)),
        ((11, 4), (19, 1), (24, 6), (18, 12), (10, 10)),
        ((9, -3), (15, -9), (16, -16), (21, -13), (20, -8), (15, -3)),
    )
    for index, points in enumerate(leaves):
        shape = [(round(x + px * scale * turn), round(y + py * scale)) for px, py in points]
        draw.polygon(shape, fill=("#27663d", "#438248", "#285c37", "#57914a")[index])
        draw.line((shape[0], shape[2]), fill="#7a9d54")


def peony(draw, x, y, scale, pale, turn):
    foliage(draw, x, y, scale, turn)
    palette = ("#77212d", "#cf5357", "#ed806d", "#ffd09a") if not pale else (
        "#a13742", "#e48373", "#f4ae93", "#ffe0ab"
    )
    for ring, (radius, petal, count) in enumerate(((8, 7, 7), (6, 5.2, 6), (3.3, 3.3, 5))):
        for index in range(count):
            angle = math.tau * index / count + ring * 0.45
            cx = x + radius * math.cos(angle) * scale
            cy = y + radius * math.sin(angle) * scale * 0.86
            r = petal * scale
            box = tuple(round(v) for v in (cx-r, cy-r*0.8, cx+r, cy+r*0.8))
            draw.ellipse(box, fill=palette[ring])
    r = max(1, round(3 * scale))
    draw.arc((x-r, y-r, x+r, y+r), 190, 350, fill=palette[-1], width=max(1, r//2))
    draw.point((x + 1, y), fill="#ffd68b")


def floral(size, rng, tone=0, offset=0, scale=1.0):
    image = cloth(size, "#a82734", rng, tone)
    draw = ImageDraw.Draw(image)
    step_x, step_y = round(41 * scale), round(35 * scale)
    for row, y in enumerate(range(7, image.height + step_y, step_y)):
        for col, x in enumerate(range(-step_x, image.width + step_x, step_x)):
            center = x + (row % 2) * (step_x // 2) + offset % step_x
            pale = (row + col) % 3 != 0
            peony(draw, center, y, scale, pale, 1 if col % 2 else -1)
    return image


def draw_pear(draw, x, y, scale=1):
    def shape(points):
        return [(round(x + px * scale), round(y + py * scale)) for px, py in points]

    draw.polygon(shape(((-7, 2), (-8, -4), (-6, -8), (-4, -9), (-2, -14),
                        (3, -14), (5, -10), (7, -9), (9, -4), (8, 3), (4, 6), (-4, 5))),
                 fill="#302329")
    draw.polygon(shape(((-6, -4), (-4, -8), (-2, -8), (0, -12), (4, -10), (6, -6),
                        (4, 1), (-3, 3))), fill="#554043")
    draw.line(shape(((1, -13), (2, -17), (5, -18))), fill="#8d7250", width=max(1, round(scale)))
    for point in ((-4, -5), (-3, -7), (-2, -7), (-1, -11), (2, -9), (4, -5), (-5, -2)):
        draw.point(shape((point,))[0], fill="#e0d6c1")


def quilt(draw, size, y_marks):
    width, height = size
    for y in y_marks:
        if y + 1 >= height:
            continue
        draw.line((0, y, width - 1, y), fill="#762731")
        for x in range(2, width, 5):
            draw.line((x, y + 1, min(width - 1, x + 2), y + 1), fill="#d06459")


def floral_body(side, size, rng):
    image = floral(size, rng, TONE[side], offset=3 * list(TONE).index(side))
    draw = ImageDraw.Draw(image)
    width, height = size
    if side in SIDES:
        quilt(draw, size, (27, 51, 75))
        draw.rectangle((0, height - 8, width - 1, height - 1), fill="#642932")
        draw.line((0, height - 7, width - 1, height - 7), fill="#cf6756", width=2)
    if side == "front":
        draw.polygon(((21, 0), (43, 0), (37, 17), (35, 87), (28, 87), (27, 17)), fill="#5b2930")
        draw.polygon(((26, 0), (38, 0), (34, 12), (30, 12)), fill=CLEAR)
        draw.line((35, 19, 33, 86), fill="#d86b58", width=2)
        for y in (23, 39, 55, 71):
            draw.rounded_rectangle((24, y, 36, y + 3), radius=1, fill="#542b30")
            draw.rectangle((27, y, 32, y + 1), fill="#b97a51")
        draw_pear(draw, 49, 68, 0.95)
        draw.polygon(((39, 67), (59, 69), (58, 83), (53, 87), (41, 84)), fill="#8a2c39")
        draw.line((39, 67, 59, 69), fill="#532731", width=3)
        draw.line((42, 71, 56, 73), fill="#d96f64", width=2)
        draw.arc((44, 75, 56, 85), 160, 300, fill="#dd8363", width=2)
    elif side == "back":
        draw.polygon(((15, 0), (49, 0), (46, 7), (37, 12), (26, 12), (17, 7)), fill="#672b34")
        draw.line((17, 7, 26, 12, 37, 12, 46, 7), fill="#dc7d61", width=2)
        draw.line((31, 15, 31, 87), fill="#762731", width=2)
    elif side == "top":
        draw.polygon(((24, 31), (40, 31), (41, 25), (36, 20), (28, 20), (23, 25)), fill="#672b34")
        draw.polygon(((28, 31), (36, 31), (37, 27), (34, 24), (30, 24), (27, 27)), fill=CLEAR)
    return image


def floral_sleeve(side, size, rng):
    image = floral(size, rng, TONE[side] - 5, scale=0.8)
    draw = ImageDraw.Draw(image)
    if side in SIDES:
        quilt(draw, size, (17, 42, 66, 87))
        draw.rectangle((0, 84, 31, 92), fill="#632d35")
        draw.line((0, 85, 31, 85), fill="#bf6255", width=2)
        draw.rectangle((0, 93, 31, 95), fill=CLEAR)
    elif side == "bottom":
        return rgba(size)
    return image


def floral_icon(rng):
    icon = rgba(ICON_SIZE)
    silhouette = ((15, 9), (25, 6), (39, 6), (49, 9), (61, 22), (55, 45),
                  (47, 43), (47, 56), (40, 59), (23, 59), (16, 57), (16, 43),
                  (8, 45), (2, 22))
    draw = ImageDraw.Draw(icon)
    draw.polygon(silhouette, fill="#452a30")
    mask = Image.new("L", ICON_SIZE)
    ImageDraw.Draw(mask).polygon(((16, 11), (26, 8), (38, 8), (48, 11), (59, 23),
                                  (54, 42), (46, 40), (45, 55), (38, 57), (24, 57),
                                  (18, 55), (17, 40), (9, 42), (4, 23)), fill=255)
    icon.paste(floral(ICON_SIZE, rng, offset=16, scale=0.72), (0, 0), mask)
    draw.line((19, 17, 17, 40), fill="#6e2833", width=2)
    draw.line((45, 17, 46, 39), fill="#6e2833", width=2)
    draw.polygon(((24, 8), (28, 6), (32, 12), (36, 6), (40, 8), (36, 19),
                  (35, 56), (28, 56), (29, 19)), fill="#682a34")
    draw.line((33, 17, 32, 55), fill="#df7662", width=2)
    for y in (24, 34, 44, 52):
        draw.line((27, y, 35, y), fill="#d29966", width=2)
    draw_pear(draw, 41, 45, 0.59)
    draw.polygon(((35, 44), (46, 45), (45, 52), (41, 55), (35, 53)), fill="#873241")
    draw.line((35, 44, 46, 45), fill="#4e2731", width=2)
    draw.line((36, 46, 45, 47), fill="#e3826b")
    return icon


TITLE = ("五年", "抗战", "三年", "模拟")


def book(image, x, y, width, height, *, title=False, bright=True):
    draw = ImageDraw.Draw(image)
    right, bottom = x + width - 1, y + height - 1
    spine = "#442c51" if bright else "#352739"
    cover = "#775388" if bright else "#594067"
    edge = "#a277aa" if bright else "#795783"
    draw.polygon(((x+3, y), (right-1, y), (right, y+2), (right, bottom-3),
                  (right-3, bottom), (x+1, bottom), (x, bottom-3), (x, y+3)), fill=spine)
    draw.polygon(((x+4, y+2), (right-5, y+2), (right-5, bottom-7), (x+4, bottom-5)), fill=cover)
    draw.line((x+5, y+2, right-5, y+2), fill=edge, width=2)
    draw.line((x+4, y+4, x+4, bottom-7), fill=edge)
    draw.polygon(((right-4, y+5), (right-1, y+7), (right-1, bottom-4),
                  (x+5, bottom-1), (x+5, bottom-4), (right-4, bottom-7)),
                 fill="#e6d3b1" if bright else "#c0a988")
    draw.line((x+6, bottom-2, right-3, bottom-5, right-3, y+8), fill="#a48b79")
    if title:
        size = min((width - 12)//2, (height - 16)//4)
        lettering(image, TITLE, x + width//2, y + 5, size, "#fff1d6", gap=2, leading=1)
    else:
        draw.line((right-14, y+12, right-6, y+12), fill=edge, width=2)
        draw.line((right-12, y+17, right-5, y+17), fill="#cab39f")


def webbing(draw, points, light="#978365", dark="#494039", width=6):
    draw.line(points, fill=dark, width=width + 2, joint="curve")
    draw.line(points, fill=light, width=width, joint="curve")


def textbook_body(side, size):
    image = rgba(size)
    draw = ImageDraw.Draw(image)
    if side == "front":
        webbing(draw, ((8, 0), (11, 19), (13, 84)), width=5)
        webbing(draw, ((54, 0), (49, 24), (47, 84)), width=5)
        webbing(draw, ((0, 73), (63, 73)), width=6)
        draw.rounded_rectangle((2, 22, 62, 82), radius=6, fill="#342b31")
        book(image, 29, 20, 34, 57, bright=False)
        book(image, 3, 14, 38, 66, title=True)
        webbing(draw, ((5, 76), (59, 73)), width=5)
        draw.rectangle((45, 70, 53, 77), outline="#c3a877", width=2)
    elif side == "back":
        webbing(draw, ((7, 0), (13, 23), (49, 83)), width=5)
        webbing(draw, ((56, 0), (49, 23), (15, 83)), width=5)
        webbing(draw, ((0, 73), (63, 73)), width=6)
        draw.rectangle((27, 47, 36, 55), outline="#c3a877", width=2)
    elif side in ("west", "east"):
        webbing(draw, ((0, 73), (31, 73)), width=6)
    elif side == "top":
        webbing(draw, ((7, 0), (8, 31)), width=5)
        webbing(draw, ((56, 0), (54, 31)), width=5)
    return image


def textbook_icon():
    icon = rgba(ICON_SIZE)
    draw = ImageDraw.Draw(icon)
    webbing(draw, ((12, 3), (12, 57), (19, 60), (44, 60), (51, 54), (51, 6)), width=4)
    book(icon, 29, 8, 30, 49, bright=False)
    book(icon, 5, 4, 40, 54, title=True)
    webbing(draw, ((6, 52), (56, 49)), width=4)
    draw.rectangle((45, 46, 52, 53), outline="#cbab75", width=2)
    return icon


KHAKI = "#94835a"
VEST_EDGE = "#875222"
VEST_GOLD = "#f3c539"
VEST_LIGHT = "#ffdd48"
VEST_INK = "#322822"
DELIVERY = ("皇军", "急送")


def reflective_band(draw, width, y, light, band="#e2d5a1"):
    draw.rectangle((0, y, width - 1, y + 7), fill="#74572f")
    draw.rectangle((0, y + 1, width - 1, y + 5), fill=band)
    draw.line((0, y + 1, width - 1, y + 1), fill=light)


def delivery_body(side, size, rng):
    image = cloth(size, KHAKI, rng, TONE[side])
    draw = ImageDraw.Draw(image)
    width, _ = size
    if side == "front":
        draw.polygon(((0, 21), (10, 3), (16, 1), (22, 18), (29, 32), (29, 84),
                      (0, 84)), fill=VEST_EDGE)
        draw.polygon(((63, 21), (53, 3), (47, 1), (41, 18), (34, 32), (34, 84),
                      (63, 84)), fill=VEST_EDGE)
        draw.polygon(((0, 24), (11, 7), (15, 4), (20, 20), (27, 33), (27, 81),
                      (0, 81)), fill=VEST_LIGHT)
        draw.polygon(((63, 24), (52, 7), (48, 4), (43, 20), (36, 33), (36, 81),
                      (63, 81)), fill=VEST_GOLD)
        draw.polygon(((20, 5), (29, 11), (25, 17), (20, 12)), fill="#963d35")
        draw.polygon(((43, 5), (34, 11), (38, 17), (43, 12)), fill="#963d35")
        draw.point((25, 12), fill="#d7b46a")
        draw.point((38, 12), fill="#d7b46a")
        draw.line((31, 15, 31, 94), fill="#665c40", width=2)
        draw.rectangle((7, 45, 20, 53), fill="#d68e26")
        draw.line((7, 45, 20, 45), fill="#ffe17a", width=2)
        draw.rectangle((44, 54, 58, 64), fill="#d98c24")
        draw.line((44, 54, 58, 54), fill="#e9a326", width=2)
        reflective_band(draw, width, 70, "#f7eac1")
        draw.line((31, 70, 31, 77), fill="#5d4a38", width=5)
        draw.line((31, 80, 31, 88), fill="#c09c65")
    elif side == "back":
        draw.polygon(((0, 21), (12, 5), (18, 0), (45, 0), (51, 5), (63, 21),
                      (63, 84), (0, 84)), fill=VEST_EDGE)
        draw.polygon(((0, 25), (13, 8), (19, 2), (44, 2), (50, 8), (63, 25),
                      (63, 81), (0, 81)), fill=VEST_GOLD)
        draw.polygon(((5, 25), (17, 9), (46, 9), (58, 25), (57, 67), (7, 67)), fill=VEST_LIGHT)
        draw.line((18, 14, 45, 14), fill="#f1aa32", width=2)
        lettering(image, DELIVERY, 32, 26, 16, VEST_INK)
        reflective_band(draw, width, 70, "#f7eac1")
    elif side in ("west", "east"):
        draw.rectangle((0, 30, 31, 84), fill=VEST_EDGE)
        draw.rectangle((0, 33, 31, 81), fill=shade(VEST_GOLD, TONE[side] - 12))
        draw.line((16, 35, 16, 67), fill="#bd7c2c", width=2)
        reflective_band(draw, width, 70, "#d9c899", "#bcaa7e")
    elif side == "top":
        for x in (11, 46):
            draw.rectangle((x, 0, x + 6, 31), fill=VEST_GOLD)
            draw.line((x, 0, x, 31), fill="#ad742b")
    return image


def uniform_sleeve(side, size, rng):
    if side == "bottom":
        return rgba(size)
    image = cloth(size, KHAKI, rng, TONE[side] - 3)
    draw = ImageDraw.Draw(image)
    if side in SIDES:
        draw.line((0, 13, 31, 13), fill="#786746", width=2)
        draw.rectangle((0, 70, 31, 79), fill="#6d5e43")
        draw.line((0, 71, 31, 71), fill="#aa9466", width=2)
        draw.rectangle((0, 80, 31, 95), fill=CLEAR)
        if side == "back":
            draw.rectangle((22, 74, 24, 76), fill="#bca47b")
    return image


def delivery_icon(rng):
    icon = rgba(ICON_SIZE)
    draw = ImageDraw.Draw(icon)
    draw.polygon(((14, 9), (24, 7), (40, 7), (50, 9), (60, 21), (61, 42),
                  (50, 45), (47, 55), (18, 55), (15, 45), (3, 42), (4, 21)),
                 fill="#4b4131")
    material = cloth(ICON_SIZE, KHAKI, rng)
    mask = Image.new("L", ICON_SIZE)
    ImageDraw.Draw(mask).polygon(((15, 11), (25, 9), (39, 9), (49, 11), (58, 22),
                                  (59, 40), (48, 42), (47, 54), (17, 54), (16, 42),
                                  (5, 40), (6, 22)), fill=255)
    icon.paste(material, (0, 0), mask)
    for x in (5, 50):
        draw.line((x, 37, x + 8, 39), fill="#62553d", width=3)
    draw.polygon(((17, 9), (24, 6), (28, 11), (36, 11), (40, 6), (47, 9),
                  (47, 21), (53, 27), (54, 55), (50, 59), (14, 59), (10, 55),
                  (10, 27), (17, 21)), fill=VEST_EDGE)
    draw.polygon(((19, 10), (23, 8), (28, 13), (36, 13), (41, 8), (45, 10),
                  (45, 22), (51, 28), (52, 54), (49, 57), (15, 57), (12, 54),
                  (12, 28), (19, 22)), fill=VEST_GOLD)
    draw.polygon(((18, 29), (24, 16), (40, 16), (46, 29), (46, 48), (18, 48)),
                 fill=VEST_LIGHT)
    draw.rectangle((12, 49, 51, 54), fill="#d7ca9c")
    draw.line((12, 49, 51, 49), fill="#fff0be")
    lettering(icon, DELIVERY, 32, 22, 11, VEST_INK, leading=2)
    return icon


def sun_badge(draw, x, y, radius):
    draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill="#2d4c77")
    points = []
    for index in range(24):
        angle = index * math.tau / 24 - math.pi / 2
        distance = radius * (0.78 if index % 2 == 0 else 0.42)
        points.append((round(x + math.cos(angle) * distance), round(y + math.sin(angle) * distance)))
    draw.polygon(points, fill="#f8f3de")
    inner = round(radius * 0.40)
    draw.ellipse((x-inner, y-inner, x+inner, y+inner), fill="#f8f3de")


def lightning(draw, x, y):
    draw.polygon(((x+3, y), (x+8, y), (x+5, y+5), (x+8, y+5),
                  (x, y+13), (x+2, y+7), (x-1, y+7)), fill="#b84343")


def shoe_side(side, size, rng):
    if side == "top":
        return rgba(size)
    image = cloth(size, "#eae6d8", rng, TONE[side])
    draw = ImageDraw.Draw(image)
    width, height = size
    if side == "bottom":
        draw.rectangle((0, 0, width - 1, height - 1), fill="#9a805b")
        for y in range(2, height, 5):
            draw.line((2, y, 15, y + 2, 29, y), fill="#675844", width=2)
        return image
    if side == "front":
        draw.rectangle((0, 0, 31, 71), fill=CLEAR)
        draw.polygon(((0, 72), (4, 68), (27, 68), (31, 72), (31, 81), (0, 81)), fill="#ddd9cc")
        draw.rectangle((8, 68, 23, 83), fill="#b9b6ae")
        for y in (71, 75, 79, 83):
            draw.line((9, y + 1, 22, y), fill="#fffaf0", width=2)
        draw.arc((4, 80, 27, 94), 182, 355, fill="#b4a99a", width=2)
    elif side == "back":
        draw.rectangle((0, 0, 31, 68), fill=CLEAR)
        draw.line((0, 69, 31, 69), fill="#8b857d", width=2)
        draw.line((15, 71, 15, 84), fill="#c7c0af")
        lightning(draw, 7, 72)
        lightning(draw, 18, 72)
    else:
        form = ((0, 68), (8, 68), (15, 70), (26, 75), (31, 76))
        if side == "east":
            form = tuple((31-x, y) for x, y in reversed(form))
        draw.polygon(((0, 0), (31, 0), *reversed(form)), fill=CLEAR)
        draw.line(form, fill="#918d83", width=2)
        draw.line((1, 85, 30, 83), fill="#b6aba0", width=2)
        if side == "west":
            sun_badge(draw, 12, 77, 7)
    draw.rectangle((0, 87, 31, 95), fill="#c5b69b")
    draw.line((0, 87, 31, 87), fill="#756f62", width=2)
    draw.line((0, 89, 31, 89), fill="#f3ecd8", width=2)
    draw.line((0, 94, 31, 94), fill="#a59377", width=2)
    return image


def sneaker(draw, x, y, bright):
    outline = ((1, 6), (5, 3), (13, 5), (20, 1), (28, 2), (34, 11),
               (44, 14), (48, 18), (47, 24), (43, 27), (3, 27), (0, 24))

    def shift(points):
        return [(x + px, y + py) for px, py in points]

    draw.polygon(shift(outline), fill="#4c4641")
    draw.polygon(shift(((2, 7), (6, 5), (13, 7), (21, 3), (27, 4), (33, 13),
                        (43, 16), (46, 19), (44, 22), (2, 22))),
                 fill="#eeeade" if bright else "#bbb8b0")
    draw.polygon(shift(((27, 6), (33, 13), (42, 16), (44, 19), (37, 20), (30, 16))),
                 fill="#c0bdb4")
    for px, py in ((25, 7), (28, 10), (30, 13)):
        draw.line(shift(((px-3, py+1), (px+3, py-1))), fill="#fff9e9", width=2)
    draw.line(shift(((2, 20), (31, 20), (43, 21))), fill="#8a8174")
    draw.polygon(shift(((2, 21), (46, 21), (45, 24), (42, 25), (3, 25), (2, 24))),
                 fill="#d8ceb6" if bright else "#ad9d84")
    draw.line(shift(((3, 22), (43, 22))), fill="#fff5d9")
    sun_badge(draw, x+16, y+13, 6)
    draw.line(shift(((6, 10), (4, 16))), fill="#b84343", width=2)
    draw.line(shift(((9, 11), (7, 16))), fill="#b84343", width=2)


def shoes_icon():
    icon = rgba(ICON_SIZE)
    draw = ImageDraw.Draw(icon)
    sneaker(draw, 3, 11, False)
    sneaker(draw, 13, 27, True)
    return icon


RING_TEXT = ("花园口", "水上世界")
RING_INK = "#332d28"
RING_LIGHT = "#f5e9cd"
RING_YELLOW = "#ecc343"
RING_WHITE_PANELS = ((0, 10), (54, 81), (111, 133), (180, 192))


def ring_color(x):
    return RING_LIGHT if any(left <= x < right for left, right in RING_WHITE_PANELS) else RING_YELLOW


def ring_surface(side, size, rng):
    image = rgba(size)
    width, height = size
    pixels = image.load()
    if side in SIDES:
        offset = {"front": 0, "east": 64, "back": 96, "west": 160}[side]
        for x in range(width):
            arch = math.sin(math.pi * (x + 0.5) / width)
            upper = round(70 - 7 * arch)
            for y in range(upper, height):
                profile = (y - upper) / (height - upper)
                rounding = 25 * math.sin(profile * math.pi) - 61 * profile**4
                edge = -25 if y == upper or y == height - 1 else 0
                base = ring_color(offset + x)
                pixels[x, y] = (*shade(base, rounding + edge + TONE[side] + rng.randint(-2, 2)), 255)
        if side == "front":
            lettering(image, RING_TEXT, 32, 67, 11, RING_INK, gap=1, leading=1)
        if side == "back":
            draw = ImageDraw.Draw(image)
            draw.ellipse((41, 74, 49, 82), fill="#847344")
            draw.ellipse((42, 74, 48, 80), fill="#f6e2a9")
            draw.point((44, 77), fill="#755e39")
    elif side == "bottom":
        # The exposed underside is only the rim around the torso.
        for x in range(width):
            for y in range(height):
                if x < 7 or x >= width - 7 or y < 5 or y >= height - 5:
                    base = ring_color(x if y >= height // 2 else 159 - x)
                    pixels[x, y] = (*shade(base, -56 + rng.randint(-2, 2)), 255)
    return image


def ring_icon(rng):
    icon = rgba(ICON_SIZE)
    pixels = icon.load()
    for y in range(ICON_SIZE[1]):
        for x in range(ICON_SIZE[0]):
            outer = math.hypot((x-31.5)/29, (y-33)/23)
            inner = math.hypot((x-31.5)/15.5, (y-26)/9.5)
            if outer > 1 or inner < 1:
                continue
            angle = math.atan2((y-28)/14, (x-31.5)/22)
            bands = abs(math.sin((angle - 0.39) * 2))
            base = RING_LIGHT if bands < 0.45 else RING_YELLOW
            if abs(angle - math.pi/2) < 0.58:
                base = RING_YELLOW
            perimeter = -47 if outer > 0.965 or inner < 1.14 else 0
            light = 15 - 61 * max(0, (y-43)/13)**1.3 - 22 * (x/63)**2
            pixels[x, y] = (*shade(base, light + perimeter + rng.randint(-2, 2)), 255)
    draw = ImageDraw.Draw(icon)
    draw.arc((6, 13, 56, 50), 203, 292, fill="#fff3cb", width=2)
    lettering(icon, RING_TEXT, 32, 37, 8, RING_INK, gap=1, leading=1)
    return icon


@dataclass(frozen=True)
class Wearable:
    id: str
    slot: str
    name: tuple[str, ...]
    tooltip: str
    english: str
    english_tooltip: str
    art: str


WEARABLES = (
    Wearable(
        "dongbei_floral_ghillie", "chest", ("东北大花袄", "吉利服"),
        "鬼子进屯一眼瞎，以为热炕头成精了。",
        "Dongbei Floral Ghillie Coat",
        "The raiders got one eyeful and swore the heated brick bed had come to life.",
        "floral",
    ),
    Wearable(
        "hengshui_textbook_armor", "chest", ("衡水《五年抗战三年模拟》", "胸甲"),
        "挡得住子弹，炮击间隙还能背两道大题。",
        "Hengshui Chestplate: Five Years of Resistance, Three Years of Mock Exams",
        "Stops bullets. Memorize two essay answers between shellings.",
        "textbook",
    ),
    Wearable(
        "imperial_delivery_vest", "chest", ("皇军急送", "马甲"),
        "进村扫荡 30 分钟必达，专抢土鸡。",
        "Imperial Army Express Vest",
        "Village raid in 30 minutes or less. Free-range chickens only.",
        "delivery",
    ),
    Wearable(
        "strategic_retreat_shoes", "feet", ("战略转进", "跑鞋"),
        "冲锋移速 -20%，撤退移速 +300%。",
        "Strategic Retreat Running Shoes",
        "Charge speed -20%. Retreat speed +300%.",
        "shoes",
    ),
    Wearable(
        "huayuankou_swim_ring", "chest", ("花园口水上乐园", "救生圈"),
        "黄河水上世界开园赠品。鬼子绕道走了，老乡还在水里。",
        "Huayuankou Water Park Swim Ring",
        "Yellow River Water World grand-opening freebie. The invaders went around. The villagers are still in the water.",
        "ring",
    ),
)


def artwork(kind, rng):
    atlas = rgba(ATLAS_SIZE)
    if kind == "floral":
        add_part(atlas, "body", part_surfaces("body", lambda side, size: floral_body(side, size, rng)))
        add_part(atlas, "arm", part_surfaces("arm", lambda side, size: floral_sleeve(side, size, rng)))
        return atlas, floral_icon(rng)
    if kind == "textbook":
        add_part(atlas, "body", part_surfaces("body", textbook_body))
        return atlas, textbook_icon()
    if kind == "delivery":
        add_part(atlas, "body", part_surfaces("body", lambda side, size: delivery_body(side, size, rng)))
        add_part(atlas, "arm", part_surfaces("arm", lambda side, size: uniform_sleeve(side, size, rng)))
        return atlas, delivery_icon(rng)
    if kind == "shoes":
        add_part(atlas, "leg", part_surfaces("leg", lambda side, size: shoe_side(side, size, rng)))
        return atlas, shoes_icon()
    if kind == "ring":
        add_part(atlas, "body", part_surfaces("body", lambda side, size: ring_surface(side, size, rng)))
        return atlas, ring_icon(rng)
    raise ValueError(f"Unknown wearable artwork: {kind}")


def save_png(path, image):
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, optimize=True)


def save_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def save_wearable(item, atlas, icon):
    key = item.id
    texture = f"{NS}:{key}"
    model = f"{NS}:item/{key}"
    save_png(ASSETS / f"textures/entity/equipment/humanoid/{key}.png", atlas)
    save_png(ASSETS / f"textures/item/{key}.png", icon)
    save_json(ASSETS / f"equipment/{key}.json", {"layers": {"humanoid": [{"texture": texture}]}})
    save_json(ASSETS / f"items/{key}.json", {"model": {"type": "minecraft:model", "model": model}})
    save_json(ASSETS / f"models/item/{key}.json", {
        "parent": "minecraft:item/generated",
        "textures": {"layer0": model},
    })


def language_fragment():
    fragment = {"zh_cn": {}, "en_us": {}}
    for item in WEARABLES:
        key = f"item.{NS}.{item.id}"
        fragment["zh_cn"].update({key: "".join(item.name), key + ".tooltip": item.tooltip})
        fragment["en_us"].update({key: item.english, key + ".tooltip": item.english_tooltip})
    return fragment


# Orthographic preview of the adult classic-player cuboids, including the
# 26.3 outer armor deformation (legs use the extra -0.1 in createBaseArmorMesh).
@dataclass(frozen=True)
class Cuboid:
    kind: str
    center: tuple[float, float, float]
    size: tuple[float, float, float]
    mirror: bool = False

    def grown(self, amount):
        return Cuboid(self.kind, self.center, tuple(length + 2 * amount for length in self.size), self.mirror)

    def corners(self, side):
        x, y, z = self.center
        w, h, d = (length / 2 for length in self.size)
        x0, x1 = x - w, x + w
        y0, y1 = y - h, y + h
        z0, z1 = z - d, z + d
        return {
            "front": ((x0, y0, z0), (x1, y0, z0), (x0, y1, z0)),
            "back": ((x1, y0, z1), (x0, y0, z1), (x1, y1, z1)),
            "west": ((x0, y0, z1), (x0, y0, z0), (x0, y1, z1)),
            "east": ((x1, y0, z0), (x1, y0, z1), (x1, y1, z0)),
            "top": ((x0, y0, z1), (x1, y0, z1), (x0, y0, z0)),
        }[side]


MANNEQUIN = (
    Cuboid("head", (0, -4, 0), (8, 8, 8)),
    Cuboid("body", (0, 6, 0), (8, 12, 4)),
    Cuboid("arm", (-6, 6, 0), (4, 12, 4)),
    Cuboid("arm", (6, 6, 0), (4, 12, 4), mirror=True),
    Cuboid("leg", (-1.9, 18, 0), (4, 12, 4)),
    Cuboid("leg", (1.9, 18, 0), (4, 12, 4), mirror=True),
)
SKIN = "#ad8d76"


def mannequin_face(part, side, size, rng):
    base = {"head": SKIN, "body": "#a7a496", "arm": "#a7a496", "leg": "#535954"}[part]
    image = cloth(size, base, rng, TONE[side])
    draw = ImageDraw.Draw(image)
    w, h = size
    if part == "head":
        hairline = {"top": h - 1, "front": 15, "back": h - 10, "west": 31, "east": 31}[side]
        draw.rectangle((0, 0, w - 1, hairline), fill=shade("#3d3833", TONE[side]))
        if side == "front":
            draw.polygon(((0, 15), (13, 14), (12, 22), (4, 27), (0, 27)), fill="#423a33")
            draw.polygon(((33, 13), (63, 13), (63, 29), (48, 20)), fill="#3d3833")
            for x in (10, 43):
                draw.rectangle((x, 31, x + 10, 33), fill="#655249")
                draw.rectangle((x, 36, x + 11, 39), fill="#ddd0bd")
                draw.rectangle((x + 4, 36, x + 8, 40), fill="#49423a")
            draw.rectangle((29, 39, 33, 49), fill="#b99b7e")
            draw.line((29, 54, 38, 54), fill="#76594e", width=2)
        elif side in ("west", "east"):
            ear_x = 45 if side == "west" else 18
            draw.rounded_rectangle((ear_x - 3, 34, ear_x + 5, 46), radius=3, fill="#b3977e")
    elif part == "body" and side in SIDES:
        draw.line((w // 2, 12, w // 2, h - 1), fill="#827e73")
        draw.rectangle((0, h-6, w-1, h-1), fill="#878476")
    elif part == "arm" and side in SIDES:
        draw.rectangle((0, 66, w-1, h-1), fill=shade(SKIN, TONE[side]))
        draw.line((0, 65, w-1, 65), fill="#79766b", width=2)
    elif part == "leg" and side in SIDES:
        draw.line((6, 1, 6, 65), fill="#434a47")
        draw.rectangle((0, 76, w-1, h-1), fill=shade("#3e3b36", TONE[side]))
    return image


def mannequin_textures():
    rng = random.Random(SEED)
    sizes = {"head": (8, 8, 8), "body": (8, 12, 4), "arm": (4, 12, 4), "leg": (4, 12, 4)}
    textures = {}
    for part, (w, h, d) in sizes.items():
        face_sizes = {"front": (w, h), "back": (w, h), "west": (d, h), "east": (d, h), "top": (w, d)}
        textures[part] = {side: mannequin_face(part, side, (width*TEXEL, height*TEXEL), rng)
                          for side, (width, height) in face_sizes.items()}
    return textures


def atlas_textures(atlas):
    textures = {}
    for part in PARTS:
        textures[part] = {side: atlas.crop((x, y, x + w, y + h))
                          for side, (x, y, w, h) in uv_faces(part).items()}
    return textures


def project_face(canvas, depth, texture, corners):
    if not texture.getbbox():
        return
    (x, y, z), (rx, ry, rz), (bx, by, bz) = corners
    ux, uy, uz = rx - x, ry - y, rz - z
    vx, vy, vz = bx - x, by - y, bz - z
    inv_area = 1 / (ux * vy - uy * vx)
    xs = (x, rx, bx, rx + vx)
    ys = (y, ry, by, ry + vy)
    width, height = canvas.size
    tex = texture.load()
    output = canvas.load()
    for py in range(max(0, math.floor(min(ys))), min(height, math.ceil(max(ys)))):
        dy = py + 0.5 - y
        for px in range(max(0, math.floor(min(xs))), min(width, math.ceil(max(xs)))):
            dx = px + 0.5 - x
            u = (vy * dx - vx * dy) * inv_area
            v = (ux * dy - uy * dx) * inv_area
            if not (0 <= u < 1 and 0 <= v < 1):
                continue
            sample = tex[int(u * texture.width), int(v * texture.height)]
            distance = z + u * uz + v * vz
            index = py * width + px
            if sample[3] and distance < depth[index]:
                depth[index] = distance
                output[px, py] = sample


def dressed_mannequin(base, armor, slot, back):
    image = rgba((212, 347))
    depth = [math.inf] * (image.width * image.height)
    yaw = math.radians(154 if back else 19)
    pitch = math.radians(11)
    cx, sx, cy, sy = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    visible = ("west" if sx > 0 else "east", "front" if cx > 0 else "back", "top")
    flip_side = {"west": "east", "east": "west"}

    def project(point):
        x, y, z = point
        rotated_depth = sx * x + cx * z
        return 106 + 10 * (cx*x - sx*z), 91 + 10 * (cy*y - sy*rotated_depth), sy*y + cy*rotated_depth

    def render(cube, layers):
        # The idle pose separates the expanded limb meshes and shows their seams.
        sign = -1 if cube.center[0] < 0 else 1
        pivot_x, pivot_y, degrees = {"arm": (5, 2, 10), "leg": (1.9, 12, 7)}.get(cube.kind, (0, 0, 0))
        pivot_x *= sign
        angle = math.radians(-sign * degrees)
        sine, cosine = math.sin(angle), math.cos(angle)
        swing = math.radians(sign * 5) if cube.kind == "arm" else 0
        swing_sine, swing_cosine = math.sin(swing), math.cos(swing)

        def posed(point):
            x, y, z = point
            dx, dy = x - pivot_x, y - pivot_y
            rotated_y = sine*dx + cosine*dy
            return (
                pivot_x + cosine*dx - sine*dy,
                pivot_y + swing_cosine*rotated_y - swing_sine*z,
                swing_sine*rotated_y + swing_cosine*z,
            )

        for side in visible:
            source = flip_side.get(side, side) if cube.mirror else side
            texture = layers[cube.kind][source]
            if cube.mirror:
                texture = ImageOps.mirror(texture)
            corners = tuple(project(posed(p)) for p in cube.corners(side))
            project_face(image, depth, texture, corners)

    covered = {"body", "arm"} if slot == "chest" else {"leg"}
    for cube in MANNEQUIN:
        render(cube, base)
        if cube.kind in covered:
            render(cube.grown(0.9 if cube.kind == "leg" else 1), armor)
    return image


def preview(artifacts):
    col_width, left, top = 225, 100, 94
    region_width = col_width * len(artifacts)
    rows = ((top, 351), (top + 354, 351), (top + 708, 114))
    sheet = Image.new("RGB", (left + region_width + 24, rows[-1][0] + rows[-1][1] + 25), "#e9e6dc")
    draw = ImageDraw.Draw(sheet)
    draw.text((22, 18), "穿戴装备预览", font=font(22), fill="#31372f")
    draw.line((22, 51, sheet.width - 24, 51), fill="#bab8ab", width=1)
    for (y, height), label in zip(rows, ("正面", "背面", "物品图标")):
        draw.rectangle((left, y, left + region_width - 1, y + height - 1), fill="#f4f0e6")
        draw.text((22, y + 17), label, font=font(16), fill="#4e554a")
    base = mannequin_textures()
    for index, (item, atlas, icon) in enumerate(artifacts):
        x = left + index * col_width
        center = x + col_width // 2
        header = "".join(item.name)
        if len(header) >= 14:
            for row, line in enumerate(item.name):
                draw.text((center, 63 + 17 * row), line, font=font(14), fill="#31372f", anchor="mm")
        else:
            draw.text((center, 71), header, font=font(16), fill="#31372f", anchor="mm")
        if index > 0:
            draw.line((x, top, x, rows[-1][0] + rows[-1][1] - 1), fill="#d7d4c8")
        armor = atlas_textures(atlas)
        for (y, _), back in zip(rows, (False, True)):
            draw.ellipse((center - 61, y + 326, center + 61, y + 340), fill="#e4ded1")
            figure = dressed_mannequin(base, armor, item.slot, back)
            sheet.paste(figure, (center - figure.width // 2, y), figure)
        image = icon.resize((100, 100), Image.Resampling.NEAREST)
        sheet.paste(image, (center - image.width // 2, rows[-1][0] + 7), image)
    return sheet


def main():
    artifacts = []
    for i, item in enumerate(WEARABLES):
        atlas, icon = artwork(item.art, random.Random(SEED + i))
        save_wearable(item, atlas, icon)
        artifacts.append((item, atlas, icon))
    save_json(WORKTREE / "_lang_fragment.json", language_fragment())
    save_png(WORKTREE / "_preview/wearables.png", preview(artifacts))
    print(f"Generated {len(artifacts)} wearables, _lang_fragment.json and _preview/wearables.png")


if __name__ == "__main__":
    main()
