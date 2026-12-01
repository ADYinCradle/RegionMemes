"""Generate Beatjap's portrait posters, language fragment and comparison preview.

Run with Python 3.10+ and Pillow 12: python -I beatjap/tools/poster_assets.py
Add --prepare-portraits to refresh poster_sources/ from the original 1024x1536
drafts in the worktree's _art_drafts/ directory.
"""

import argparse
import json
import random
from dataclasses import dataclass
from math import atan2, cos, pi, sin
from pathlib import Path
from typing import Callable, Literal

from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont, ImageOps


TOOLS = Path(__file__).resolve().parent
WORKTREE = TOOLS.parents[1]
RESOURCES = TOOLS.parent / "src/main/resources"
BLOCK_PIXELS = 16

# Hand-set 9-pixel glyphs keep the print legible without a system font.
GLYPHS = {
    "團": (
        "#########", "#...#...#", "#.#####.#", "#.#.#.#.#", "#.#####.#",
        "#...#.#.#", "#.#####.#", "#..#..#.#", "#########",
    ),
    "結": (
        ".#....#..", "#...#####", ".#....#..", "#.##.###.", "###......",
        "..#..####", ".##..#..#", "#.#..#..#", "..#..####",
    ),
    "抗": (
        "..#...#..", "..#....#.", "#####....", "..#.#####", ".##......",
        "#.#..###.", "..#..#.#.", "..#..#.##", ".#..#..##",
    ),
    "戰": (
        "##.##.#..", "##.##.#.#", "......##.", "#####.#..", "#.#.#.###",
        "#####.#.#", "..#....#.", "#####.###", "..#..#..#",
    ),
    "到": (
        "#####...#", ".#....#.#", "#..#..#.#", "#####.#.#", "..#...#.#",
        "#####.#.#", "..#.....#", "..###...#", "###....##",
    ),
    "底": (
        "....#....", ".#######.", ".#.......", ".#..#####", ".#.##.#..",
        ".#.#..##.", ".#.#####.", "#..#...##", "#..##.#.#",
    ),
}


def paper_grain(image, seed, strength):
    rng = random.Random(seed)
    for y in range(image.height):
        for x in range(image.width):
            if rng.randrange(5) == 0:
                amount = rng.choice((-strength, -strength // 2, strength // 2))
                pixel = image.getpixel((x, y))
                image.putpixel((x, y), tuple(max(0, min(255, c + amount)) for c in pixel))


def slogan(draw, text, x, y, ink, shadow):
    for char in text:
        glyph = GLYPHS[char]
        for offset, color in ((1, shadow), (0, ink)):
            for row, pixels in enumerate(glyph):
                for col, pixel in enumerate(pixels):
                    if pixel == "#":
                        draw.point((x + col + offset, y + row + offset), fill=color)
        x += 10


def mao_portrait(size, portrait=None):
    image = Image.new("RGB", size, "#b92c24")
    draw = ImageDraw.Draw(image)
    # Alternating warm inks radiate from behind the portrait.
    for index in range(14):
        angles = [(index + step) * 2 * pi / 14 for step in (0.0, 0.40)]
        tips = [(24 + round(69 * cos(a)), 29 + round(69 * sin(a))) for a in angles]
        draw.polygon([(24, 29), *tips], fill="#db4d2a")
    draw.rectangle((1, 1, 46, 62), outline="#ef9c53")
    draw.rectangle((0, 0, 47, 63), outline="#702520")
    draw.line((2, 2, 45, 2), fill="#ffc17a")

    if portrait is None:
        draw_mao(draw)
    else:
        image.paste(portrait, mask=portrait.getchannel("A"))

    draw.rectangle((2, 51, 45, 61), fill="#8d211e")
    draw.line((2, 51, 45, 51), fill="#ed9855")
    slogan(draw, "團結抗戰", 4, 53, "#ffdb96", "#521d1d")
    paper_grain(image, seed=1937, strength=9)
    return image


def draw_mao(draw):
    # Broad shoulders, standing collar and the cap's crown and bill.
    draw.polygon([(3, 51), (8, 44), (15, 41), (18, 37), (29, 37), (34, 41),
                  (41, 44), (45, 50), (45, 53), (3, 53)], fill="#253337")
    draw.polygon([(5, 51), (9, 45), (17, 42), (22, 47), (25, 47), (29, 41),
                  (36, 43), (41, 47), (43, 52)], fill="#526264")
    draw.polygon([(5, 51), (9, 46), (16, 43), (19, 44), (14, 50), (13, 52)],
                 fill="#70817c")
    draw.polygon([(28, 42), (34, 42), (40, 46), (43, 52), (39, 52), (35, 48)],
                 fill="#384a4d")
    draw.polygon([(17, 34), (29, 33), (30, 40), (26, 46), (22, 46), (18, 42)],
                 fill="#8c4538")
    draw.polygon([(21, 38), (29, 35), (29, 40), (25, 44), (22, 42)], fill="#c16c4d")
    draw.polygon([(17, 40), (21, 43), (23, 46), (19, 49), (15, 45)], fill="#86918a")
    draw.polygon([(30, 40), (27, 44), (25, 46), (29, 49), (33, 44)], fill="#586f6e")
    draw.line((24, 47, 24, 52), fill="#243437")
    draw.point((25, 50), fill="#a8a28a")

    # The face turns toward the upper right. Keep the eyes and contours crisp.
    draw.polygon([(11, 18), (15, 14), (30, 14), (34, 18), (34, 23), (36, 27),
                  (34, 31), (34, 36), (30, 40), (25, 42), (19, 40), (15, 36),
                  (11, 33), (9, 28), (10, 24)], fill="#522b28")
    draw.polygon([(13, 21), (17, 17), (30, 17), (33, 21), (32, 24), (35, 27),
                  (33, 30), (33, 35), (30, 39), (25, 40), (20, 39), (16, 35),
                  (15, 31), (12, 31), (10, 28), (11, 25), (13, 25)], fill="#bf6949")
    draw.polygon([(17, 19), (23, 17), (30, 18), (33, 21), (31, 24), (34, 27),
                  (32, 28), (31, 31), (33, 34), (30, 38), (25, 39),
                  (21, 36), (20, 32), (17, 29)], fill="#edab72")
    draw.polygon([(18, 21), (23, 19), (30, 19), (31, 21), (25, 21), (22, 23),
                  (18, 23)], fill="#ffd095")
    draw.polygon([(20, 27), (24, 25), (26, 26), (25, 29), (22, 31), (19, 30)],
                 fill="#f9c28c")
    draw.polygon([(28, 23), (30, 24), (33, 27), (30, 27), (28, 29), (27, 27)],
                 fill="#ffd095")
    draw.line([(19, 24), (22, 23), (25, 23)], fill="#63362b")
    draw.line([(29, 22), (31, 22), (32, 23)], fill="#63362b")
    draw.line((21, 25, 24, 25), fill="#3c2926")
    draw.point((30, 24), fill="#3c2926")
    draw.line([(27, 29), (29, 30), (31, 29)], fill="#a9553d")
    draw.line([(25, 34), (27, 33), (30, 33), (31, 32)], fill="#814632")
    draw.line((27, 35, 30, 35), fill="#ffd095")
    draw.point((28, 38), fill="#a9553d")
    draw.line([(12, 27), (13, 27), (14, 29)], fill="#854332")

    draw.polygon([(9, 21), (9, 14), (12, 9), (17, 7), (26, 6), (31, 8),
                  (34, 12), (34, 16), (38, 18), (37, 20), (31, 21), (21, 20),
                  (15, 22), (12, 25), (10, 24)], fill="#243236")
    draw.polygon([(10, 19), (11, 14), (13, 10), (18, 8), (26, 7), (31, 9),
                  (33, 13), (31, 16), (21, 16), (16, 18), (12, 22)], fill="#607275")
    draw.polygon([(12, 14), (15, 10), (25, 8), (29, 9), (30, 11), (23, 11),
                  (16, 13), (14, 16)], fill="#8d9a8f")
    draw.line([(10, 19), (15, 16), (21, 14), (32, 14)], fill="#435355")
    draw.polygon([(15, 20), (22, 17), (32, 16), (37, 18), (34, 19), (23, 19)],
                 fill="#768781")
    draw.line((27, 13, 29, 13), fill="#303d3f")
    draw.point((28, 12), fill="#a1aa97")
    draw.point((31, 12), fill="#a1aa97")


def generalissimo_portrait(size, portrait=None):
    image = Image.new("RGB", size, "#d8bf8e")
    draw = ImageDraw.Draw(image)
    draw.rectangle((1, 1, 46, 62), outline="#7e6147")
    draw.rectangle((3, 3, 44, 50), fill="#284963")
    draw.polygon([(3, 3), (24, 3), (12, 50), (3, 50)], fill="#305671")
    draw.polygon([(27, 3), (39, 3), (28, 50), (17, 50)], fill="#25435a")
    draw.line((4, 4, 43, 4), fill="#87a199")
    draw.line((4, 4, 4, 50), fill="#789488")

    # A twelve-point white sun in the printed backdrop.
    sun_x = 36 if portrait is None else 37
    sun = []
    for index in range(24):
        angle = index * pi / 12
        radius = 7 if index % 2 == 0 else 4
        sun.append((sun_x + round(radius * cos(angle)), 14 + round(radius * sin(angle))))
    draw.polygon(sun, fill="#e0d4ab")
    draw.ellipse((sun_x - 4, 10, sun_x + 4, 18), outline="#284963")
    draw.ellipse((sun_x - 3, 11, sun_x + 3, 17), fill="#e0d4ab")

    if portrait is None:
        draw_generalissimo(draw)
    else:
        image.paste(portrait, mask=portrait.getchannel("A"))

    # The microphone silhouette makes the speaking pose read at game scale.
    draw.line((42, 47, 35, 33), fill="#222d31", width=2)
    draw.line((41, 45, 36, 36), fill="#879392")
    draw.rounded_rectangle((32, 32, 37, 36), radius=1, fill="#1e2d35")
    draw.line((33, 33, 36, 33), fill="#bdbeaa")
    draw.line((33, 35, 35, 35), fill="#778989")
    draw.rectangle((26, 45, 44, 50), fill="#694535")
    draw.line((26, 45, 44, 45), fill="#d29d68")
    draw.line((28, 48, 44, 48), fill="#85573c")

    draw.line((3, 51, 44, 51), fill="#7e6147")
    slogan(draw, "抗戰到底", 4, 53, "#293a46", "#b99b6d")
    paper_grain(image, seed=1938, strength=11)
    return image


def draw_generalissimo(draw):
    # Tunic and standing collar behind the lectern.
    draw.polygon([(3, 47), (6, 38), (13, 35), (16, 31), (26, 30), (29, 34),
                  (33, 38), (35, 46), (39, 52), (3, 52)], fill="#2c3230")
    draw.polygon([(4, 48), (8, 40), (15, 36), (20, 39), (23, 39), (28, 35),
                  (32, 40), (34, 51), (5, 51)], fill="#6b7150")
    draw.polygon([(8, 40), (15, 37), (18, 39), (15, 44), (13, 51), (5, 51)],
                 fill="#858660")
    draw.polygon([(24, 41), (29, 36), (32, 40), (35, 50), (30, 51)], fill="#4b5543")
    draw.line((22, 41, 22, 50), fill="#343a2d")
    draw.point((23, 44), fill="#b49558")
    draw.point((23, 48), fill="#b49558")
    draw.line((10, 42, 15, 40), fill="#b3a175")
    draw.rectangle((11, 44, 16, 45), fill="#444d3b")
    draw.line((12, 44, 15, 44), fill="#ac935a")

    # High forehead, clipped moustache and three-quarter profile.
    draw.polygon([(13, 16), (16, 12), (21, 10), (26, 11), (29, 14), (30, 18),
                  (29, 21), (31, 25), (30, 27), (30, 31), (27, 35), (24, 35),
                  (24, 38), (18, 39), (16, 34), (13, 30), (11, 25)], fill="#4a342d")
    draw.polygon([(15, 16), (18, 13), (22, 11), (26, 12), (28, 14), (29, 18),
                  (28, 21), (30, 25), (28, 27), (29, 31), (26, 34), (23, 34),
                  (22, 38), (18, 37), (17, 32), (15, 29), (13, 28), (12, 25),
                  (13, 23), (15, 23)], fill="#b47551")
    draw.polygon([(18, 16), (21, 13), (26, 12), (28, 14), (29, 18), (27, 21),
                  (29, 24), (27, 25), (26, 27), (28, 29), (28, 31), (26, 33),
                  (23, 33), (20, 31), (19, 28), (19, 25), (17, 23)], fill="#e5b680")
    draw.polygon([(19, 15), (23, 13), (26, 13), (27, 15), (26, 18), (21, 19),
                  (18, 20)], fill="#f3ca95")
    draw.polygon([(23, 23), (25, 23), (25, 26), (22, 28), (20, 27)], fill="#f3ca95")
    draw.line([(22, 21), (24, 20), (26, 20)], fill="#754d35")
    draw.line((24, 22, 26, 22), fill="#342e29")
    draw.point((26, 23), fill="#946247")
    draw.line([(26, 26), (28, 26), (29, 25)], fill="#965637")
    draw.line([(24, 29), (26, 28), (28, 28)], fill="#48352e")
    draw.line((25, 30, 28, 30), fill="#7f4c37")
    draw.point((26, 32), fill="#f3ca95")
    draw.line([(13, 25), (14, 25), (15, 27)], fill="#875337")
    draw.polygon([(16, 33), (19, 36), (22, 37), (20, 41), (15, 38)], fill="#555a42")
    draw.polygon([(24, 35), (26, 34), (29, 36), (27, 40), (23, 39)], fill="#515945")
    draw.line((16, 36, 19, 39), fill="#a87142")
    draw.line((26, 36, 24, 38), fill="#a87142")

def rising_sun(size):
    image = Image.new("RGB", size)
    center_x, center_y = (size[0] - 1) / 2, (size[1] - 1) / 2
    red = ImageColor.getrgb("#ab302d")
    ivory = ImageColor.getrgb("#e4d5b3")
    for y in range(image.height):
        for x in range(image.width):
            dx, dy = x - center_x, y - center_y
            # One ray fills half of each of the 16 angular sectors.
            phase = (atan2(dy, dx) / (pi / 8) + 0.5) % 1
            color = red if dx * dx + dy * dy <= 8 ** 2 or 0.25 <= phase < 0.75 else ivory
            fold = round(8 * sin((x + y * 0.26) / 5.4) + 5 * sin((y - x * 0.1) / 2.5))
            hem = (8 if x == 0 or y == 0 else -9) if x in (0, 47) or y in (0, 31) else 0
            image.putpixel((x, y), tuple(c + fold + hem for c in color))
    paper_grain(image, seed=1939, strength=10)
    return image


@dataclass(frozen=True)
class Portrait:
    crop: tuple[int, int, int, int]
    outline: tuple[tuple[int, int], ...]
    box: tuple[int, int, int, int]

    @property
    def pixels(self):
        left, top, right, bottom = self.box
        return right - left, bottom - top


@dataclass(frozen=True)
class Poster:
    name: str
    blocks: tuple[int, int]
    zh_title: str
    en_title: str
    mode: Literal["draw", "from_image", "hybrid"]
    source: Callable[..., Image.Image] | Path
    colors: int = 16
    dither: bool = False
    portrait: Portrait | None = None

    @property
    def pixels(self):
        width, height = self.blocks
        return width * BLOCK_PIXELS, height * BLOCK_PIXELS

    def text_key(self, field):
        return f"painting.beatjap.{self.name}.{field}"


# Silhouettes trace the supplied B drafts in their native coordinates.
# The crops end before the draft slogans and above Chiang's draft microphone.
POSTERS = (
    Poster("mao_propaganda", (3, 4), "毛主席宣传海报", "Chairman Mao Propaganda",
           "hybrid", mao_portrait, colors=30, portrait=Portrait(
        crop=(0, 24, 1024, 1176),
        outline=(
            (562, 46), (622, 52), (660, 64), (702, 96), (738, 124),
            (786, 146), (814, 170), (836, 216), (842, 254), (858, 276),
            (892, 308), (906, 342), (908, 370), (900, 398), (880, 418),
            (852, 442), (866, 472), (884, 496), (880, 524), (870, 512),
            (866, 564), (854, 588), (842, 616), (840, 696), (842, 738),
            (840, 764), (826, 780), (818, 818), (804, 858), (780, 902),
            (774, 916), (804, 928), (814, 958), (840, 1008), (858, 1058),
            (896, 1060), (960, 1078), (1022, 1100), (1024, 1290), (-2, 1290),
            (-2, 1158), (54, 1132), (90, 1128), (134, 1104), (184, 1092),
            (194, 1052), (214, 1000), (256, 974), (254, 924), (238, 874),
            (210, 852), (192, 818), (174, 788), (160, 766), (148, 736),
            (138, 706), (138, 670), (116, 650), (100, 626), (94, 604),
            (96, 572), (82, 546), (72, 510), (72, 458), (70, 416),
            (72, 364), (70, 338), (94, 298), (120, 262), (162, 200),
            (204, 154), (244, 136), (294, 96), (350, 70), (410, 66),
            (458, 54), (498, 56),
        ),
        box=(2, 4, 46, 52),
    )),
    Poster("generalissimo_speech", (3, 4), "委员长训话", "The Generalissimo's Address",
           "hybrid", generalissimo_portrait, colors=28, portrait=Portrait(
        crop=(146, 4, 1024, 928),
        outline=(
            (534, 16), (574, 24), (612, 40), (654, 66), (694, 104),
            (732, 158), (750, 204), (764, 248), (772, 296), (772, 334),
            (780, 372), (790, 394), (792, 414), (786, 442), (776, 480),
            (766, 514), (762, 554), (748, 596), (728, 638), (704, 664),
            (676, 686), (670, 724), (690, 736), (706, 784), (728, 866),
            (756, 862), (812, 872), (866, 890), (920, 906), (972, 916),
            (1024, 932), (1024, 1152), (0, 1152), (0, 892), (36, 880),
            (94, 864), (150, 850), (184, 844), (220, 848), (240, 792),
            (254, 750), (270, 710), (286, 700), (286, 646), (282, 592),
            (278, 548), (268, 536), (232, 530), (202, 502), (184, 460),
            (174, 418), (182, 362), (194, 336), (220, 324), (230, 332),
            (228, 304), (234, 254), (250, 210), (268, 168), (306, 120),
            (346, 86), (388, 58), (436, 34), (482, 22),
        ),
        box=(3, 5, 42, 51),
    )),
    Poster("rising_sun_flag", (3, 2), "旭日旗", "Rising Sun Flag", "draw", rising_sun),
)


def pixel_palette(image, poster):
    palette = image.quantize(colors=poster.colors, method=Image.Quantize.MEDIANCUT)
    if poster.dither:
        palette = image.quantize(palette=palette, dither=Image.Dither.FLOYDSTEINBERG)
    return palette.convert("RGB")


def portrait_source(poster):
    return TOOLS / "poster_sources" / f"{poster.name}.png"


def prepare_portrait(poster):
    draft = WORKTREE / "_art_drafts" / f"{poster.name}.png"
    with Image.open(draft) as source:
        rgba = ImageOps.exif_transpose(source).convert("RGBA")
    if rgba.size != (1024, 1536):
        raise ValueError(f"Unexpected draft dimensions for {draft}: {rgba.size}")
    mask = Image.new("L", rgba.size)
    ImageDraw.Draw(mask).polygon(poster.portrait.outline, fill=255)
    # Inset the trace slightly so resampling does not pick up the old backdrop.
    rgba.putalpha(mask.filter(ImageFilter.MinFilter(7)))
    width, height = poster.portrait.pixels
    portrait = rgba.crop(poster.portrait.crop).resize((width * 4, height * 4),
                                                    Image.Resampling.LANCZOS)
    path = portrait_source(poster)
    path.parent.mkdir(parents=True, exist_ok=True)
    portrait.save(path, optimize=True)


def render(poster):
    if poster.mode == "draw":
        return poster.source(poster.pixels)
    if poster.mode == "hybrid":
        with Image.open(portrait_source(poster)) as source:
            portrait = source.resize(poster.portrait.pixels, Image.Resampling.LANCZOS)
        alpha = portrait.getchannel("A").point(lambda value: 0 if value < 56 else value)
        ink = portrait.convert("RGB").filter(ImageFilter.UnsharpMask(radius=0.55, percent=70,
                                                                     threshold=4))
        portrait = pixel_palette(ink, poster)
        portrait.putalpha(alpha)
        layer = Image.new("RGBA", poster.pixels)
        layer.paste(portrait, poster.portrait.box[:2])
        return poster.source(poster.pixels, layer)
    if poster.mode == "from_image":
        with Image.open(TOOLS / poster.source) as source:
            rgba = ImageOps.exif_transpose(source).convert("RGBA")
            paper = Image.new("RGBA", rgba.size, "#e4d5b3")
            flat = Image.alpha_composite(paper, rgba).convert("RGB")
            image = ImageOps.fit(flat, poster.pixels, method=Image.Resampling.LANCZOS)
        return pixel_palette(image, poster)
    raise ValueError(f"Unknown mode for {poster.name}: {poster.mode}")


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def save_preview(comparisons):
    scale = 7
    outer = 28
    gap = 18
    group_gap = 44
    width = 48 * scale
    height = 64 * scale
    group_width = 2 * width + gap
    total_width = len(comparisons) * (group_width + group_gap) - group_gap
    preview = Image.new("RGB", (total_width + outer * 2, height + outer * 2 + 48), "#282726")
    draw = ImageDraw.Draw(preview)
    font = ImageFont.load_default(size=18)
    for index, (poster, old, new) in enumerate(comparisons):
        left = outer + index * (group_width + group_gap)
        draw.text((left + group_width // 2, outer), poster.en_title,
                  anchor="mt", font=font, fill="#f2e8d6")
        y = outer + 29
        for column, (label, image) in enumerate((("A  Drawn", old), ("V2  Hybrid", new))):
            x = left + column * (width + gap)
            large = image.resize((width, height), Image.Resampling.NEAREST)
            draw.rectangle((x - 1, y - 1, x + width, y + height), outline="#746858")
            preview.paste(large, (x, y))
            draw.text((x + width // 2, y + height + 12), label,
                      anchor="mt", font=font, fill="#f2e8d6")
    path = WORKTREE / "_preview/posters_v2.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    preview.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare-portraits", action="store_true")
    args = parser.parse_args()
    texture_dir = RESOURCES / "assets/beatjap/textures/painting"
    texture_dir.mkdir(parents=True, exist_ok=True)
    comparisons = []
    languages = {"zh_cn": {}, "en_us": {}}
    for poster in POSTERS:
        if poster.portrait is not None:
            if args.prepare_portraits:
                prepare_portrait(poster)
            image = render(poster)
            image.save(texture_dir / f"{poster.name}.png")
            comparisons.append((poster, poster.source(poster.pixels), image))
        for locale, title, author in (("zh_cn", poster.zh_title, "RegionMemes 美术组"),
                                      ("en_us", poster.en_title, "RegionMemes Art Team")):
            languages[locale][poster.text_key("title")] = title
            languages[locale][poster.text_key("author")] = author
    write_json(WORKTREE / "_lang_fragment.json", languages)
    save_preview(comparisons)


if __name__ == "__main__":
    main()
