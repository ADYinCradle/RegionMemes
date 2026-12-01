"""Build the four Ri/Wei hybrid paintings with Python 3.10+ and Pillow 12.

Run: python -I beatjap/tools/posters_ri_wei.py
With the ImageGen originals in _art_drafts/, add --prepare-sources to
rebuild the cropped transparent inputs in tools/poster_sources/ri_wei/.
"""

import argparse
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from math import cos, pi, sin
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


TOOLS = Path(__file__).resolve().parent
LEGACY = run_path(str(TOOLS / "poster_assets.py"))
WORKTREE = LEGACY["WORKTREE"]
RESOURCES = LEGACY["RESOURCES"]
paper_grain = LEGACY["paper_grain"]
pixel_palette = LEGACY["pixel_palette"]
write_json = LEGACY["write_json"]

SOURCES = TOOLS / "poster_sources/ri_wei"
FONT = SOURCES / "NotoSansSC-Poster.ttf"
BLOCKS = (4, 4)
BLOCK_PIXELS = 32
PIXELS = tuple(blocks * BLOCK_PIXELS for blocks in BLOCKS)

ONE_WAY_STAMP = "单程无返程"
PROGRESS = "99.99%"
EXPRESS_LABELS = ("加急", "易碎")
HIRING_STATUS = ("汪先生", "刚刚活跃")


@dataclass(frozen=True)
class Subject:
    position: tuple[int, int]
    size: tuple[int, int]
    colors: int
    alpha_cutoff: int = 96
    crop: tuple[float, float, float, float] | None = None
    dither: bool = False


@dataclass(frozen=True)
class Poster:
    name: str
    zh_title: str
    en_title: str
    zh_body: tuple[str, ...]
    en_body: str
    subject: Subject
    draw: Callable[["Poster", Image.Image], Image.Image]


@lru_cache(maxsize=None)
def font(size, weight):
    face = ImageFont.truetype(str(FONT), size, layout_engine=ImageFont.Layout.BASIC)
    face.set_variation_by_axes([weight])
    return face


def print_text(draw, text, x, y, size, ink, weight=500, anchor="mt"):
    draw.text((x, y), text, fill=ink, font=font(size, weight), anchor=anchor)


def prepare_source(poster):
    path = WORKTREE / "_art_drafts" / f"{poster.name}.png"
    with Image.open(path) as source:
        layer = source.convert("RGBA")
    spec = poster.subject
    # Trim low-opacity fringes from the cutout before reducing it.
    def clean_alpha(value):
        return value if value >= spec.alpha_cutoff else 0

    layer.putalpha(layer.getchannel("A").point(clean_alpha))
    layer = layer.crop(layer.getbbox(alpha_only=True))
    if spec.crop is not None:
        dimensions = (layer.width, layer.height) * 2
        layer = layer.crop(tuple(round(edge * length)
                                 for edge, length in zip(spec.crop, dimensions)))
    layer = layer.resize(tuple(length * 4 for length in spec.size), Image.Resampling.LANCZOS)
    SOURCES.mkdir(parents=True, exist_ok=True)
    layer.save(SOURCES / f"{poster.name}.png", optimize=True)


def render_subject(poster):
    spec = poster.subject
    with Image.open(SOURCES / f"{poster.name}.png") as source:
        layer = source.resize(spec.size, Image.Resampling.LANCZOS)
    alpha = layer.getchannel("A").point(lambda value: value if value >= 56 else 0)
    ink = layer.convert("RGB").filter(ImageFilter.UnsharpMask(radius=0.55, percent=70,
                                                               threshold=4))
    layer = pixel_palette(ink, spec)
    layer.putalpha(alpha)
    return layer


def place_subject(image, poster, layer):
    image.paste(layer, poster.subject.position, layer)


def red_stamp(image, x, y):
    stamp = Image.new("RGBA", (61, 16))
    draw = ImageDraw.Draw(stamp)
    red = "#922b29"
    draw.rounded_rectangle((0, 0, 60, 15), radius=2, fill="#ffe2ab", outline=red)
    print_text(draw, ONE_WAY_STAMP, 30, 3, 11, red, weight=720)
    stamp = stamp.rotate(6, expand=True, resample=Image.Resampling.BICUBIC)
    image.paste(stamp, (x, y), stamp)


def airline(poster, subject):
    image = Image.new("RGB", PIXELS, "#542921")
    draw = ImageDraw.Draw(image)
    draw.rectangle((2, 2, 125, 125), fill="#f8dbaa")
    draw.rectangle((5, 5, 122, 122), outline="#aa5e3c")
    draw.rectangle((6, 6, 121, 29), fill="#922e23")
    draw.rectangle((62, 7, 120, 28), fill="#f6b458")
    draw.line((7, 30, 120, 30), fill="#c87e4f")
    draw.polygon([(6, 69), (78, 31), (120, 31), (6, 91)], fill="#f1bc7e")
    draw.polygon([(24, 97), (121, 46), (121, 60), (50, 97)], fill="#ffe8bb")
    draw.line((6, 96, 121, 96), fill="#a86b48")
    draw.rectangle((6, 97, 121, 121), fill="#ffebc3")
    for x in range(7, 122, 4):
        draw.line((x, 97, x + 1, 97), fill="#c78758")
    paper_grain(image, seed=1944, strength=5)
    place_subject(image, poster, subject)
    red_stamp(image, 59, 78)
    first, offer = poster.zh_title.split(" ")
    print_text(draw, first, 34, 11, 13, "#ffe4ac", weight=720)
    print_text(draw, offer, 91, 10, 14, "#57241e", weight=800)
    for y, line in zip((100, 111), poster.zh_body):
        print_text(draw, line, 64, y, 11, "#552f27", weight=570)
    return image


def rising_sun_progress(poster, subject):
    image = Image.new("RGB", PIXELS, "#edc892")
    draw = ImageDraw.Draw(image)
    red = "#af443a"
    for index in range(16):
        angles = [(index + edge) * pi / 8 for edge in (-0.25, 0.25)]
        tips = [(64 + round(110 * cos(angle)), 63 + round(110 * sin(angle))) for angle in angles]
        draw.polygon([(64, 63), *tips], fill=red)
    draw.ellipse((44, 43, 84, 83), fill=red)
    draw.rectangle((0, 0, 127, 127), outline="#562820", width=2)
    draw.rectangle((3, 3, 124, 124), outline="#efcc94")
    draw.rectangle((8, 8, 119, 31), fill="#6a2926", outline="#f3cb8b")
    draw.rounded_rectangle((7, 42, 120, 78), radius=4, fill="#4e2922", outline="#f9d087")
    draw.rectangle((6, 82, 121, 121), fill="#f9dfad", outline="#bd7d51")
    paper_grain(image, seed=1940, strength=7)
    place_subject(image, poster, subject)
    # A single dark pixel column in the fill keeps the missing sliver visible.
    draw.line((112, 66, 112, 70), fill="#63401e")
    print_text(draw, PROGRESS, 64, 45, 21, "#ffe5a2", weight=790)
    print_text(draw, poster.zh_title, 64, 11, 17, "#ffe8b4", weight=750)
    for y, line in zip((85, 97, 109), poster.zh_body):
        print_text(draw, line, 64, y, 11, "#5b2c23", weight=640)
    return image


def express(poster, subject):
    image = Image.new("RGB", PIXELS, "#152c52")
    draw = ImageDraw.Draw(image)
    draw.rectangle((2, 2, 125, 125), fill="#e2edf0")
    draw.rectangle((4, 4, 123, 121), outline="#6a9cb9")
    draw.rectangle((5, 5, 122, 35), fill="#f6f6e9")
    draw.polygon([(93, 6), (122, 6), (122, 35), (69, 35)], fill="#b4d4e4")
    for offset in (0, 6, 12):
        draw.line((94 - offset, 30, 113 - offset, 10), fill="#709fbf", width=2)
    draw.rectangle((5, 36, 122, 88), fill="#adcfe2")
    draw.polygon([(5, 60), (122, 41), (122, 48), (5, 67)], fill="#d0e6ed")
    draw.polygon([(5, 72), (122, 53), (122, 57), (5, 76)], fill="#beddea")
    draw.rectangle((5, 89, 122, 123), fill="#244a76")
    draw.line((5, 88, 122, 88), fill="#f6f6e9")
    paper_grain(image, seed=1945, strength=5)
    place_subject(image, poster, subject)
    for (x, y, ink), label in zip(((51, 74, "#9c3435"), (74, 76, "#254875")), EXPRESS_LABELS):
        draw.rectangle((x, y, x + 20, y + 10), fill="#fff6df", outline=ink)
        print_text(draw, label, x + 10, y + 2, 8, ink, weight=680)
    print_text(draw, poster.zh_title, 10, 7, 27, "#163868", weight=840, anchor="lt")
    for y, line in zip((90, 101, 112), poster.zh_body):
        print_text(draw, line, 64, y, 11, "#fff8e6", weight=550)
    return image


def hiring(poster, subject):
    image = Image.new("RGB", PIXELS, "#183d3c")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((2, 2, 125, 125), radius=5, fill="#e5f1e8",
                           outline="#7db19a")
    draw.rounded_rectangle((5, 5, 122, 16), radius=2, fill="#226451")
    for x in (110, 114, 118):
        draw.point((x, 10), fill="#e5f1e8")
    draw.line([(12, 7), (9, 10), (12, 13)], fill="#e5f1e8")
    draw.line((9, 10, 15, 10), fill="#e5f1e8")
    draw.rounded_rectangle((6, 38, 121, 95), radius=4, fill="#f8fbec",
                           outline="#a6c7b2")
    draw.rectangle((8, 40, 62, 93), fill="#b9d7bf")
    draw.ellipse((14, 41, 56, 83), outline="#d9ecce", width=2)
    draw.line((66, 65, 115, 65), fill="#d4e4d5")
    draw.rectangle((6, 98, 121, 122), fill="#d2e8d8")
    paper_grain(image, seed=1941, strength=4)
    place_subject(image, poster, subject)
    draw.ellipse((67, 72, 73, 78), fill="#338349", outline="#205944")
    draw.point((69, 74), fill="#aee3a1")
    print_text(draw, poster.zh_title, 64, 20, 16, "#165245", weight=840)
    print_text(draw, HIRING_STATUS[0], 67, 48, 14, "#233b37", weight=750, anchor="lt")
    print_text(draw, HIRING_STATUS[1], 76, 70, 10, "#235b43", weight=650, anchor="lt")
    for y, line in zip((100, 111), poster.zh_body):
        print_text(draw, line, 64, y, 11, "#1d443b", weight=590)
    return image


POSTERS = (
    Poster("kamikaze_one_way_poster", "神风特攻 单程特价", "Kamikaze One-Way Sale",
           ("起飞 9.9 元！", "不含降落，不退不改。"),
           "Takeoff: ¥9.90! Landing not included. No refunds, no changes.",
           Subject((7, 28), (111, 66), 36, alpha_cutoff=160), airline),
    Poster("coprosperity_bargain_poster", "大东亚共荣圈", "Greater East Asia Co-Prosperity Sphere",
           ("就差 0.01%！", "快邀请三位", "亚洲邻国帮您砍一刀！"),
           "Just 0.01% to go! Invite three Asian neighbors to help you slash the price!",
           Subject((11, 63), (105, 11), 22), rising_sun_progress),
    Poster("little_boy_express_poster", "次日达", "Next-Day Delivery",
           ("广岛长崎包邮区：", "不用出门，", "阳光直送房顶。"),
           "Free shipping to Hiroshima and Nagasaki: stay home and get sunshine delivered straight to your roof.",
           Subject((6, 35), (116, 54), 38), express),
    Poster("wang_jingwei_hiring_poster", "南京高薪急招！", "Nanjing Is Hiring! Great Pay!",
           ("双休不挨打，", "要求脸皮厚过十公分。"),
           "Weekends off (from beatings). Must have skin over ten centimeters thick.",
           Subject((8, 40), (55, 54), 31, crop=(0.04, 0, 0.96, 0.76)), hiring),
)


def painting_variant(poster):
    key = f"painting.beatjap.{poster.name}"
    return {
        "asset_id": f"beatjap:{poster.name}",
        "author": {"color": "gray", "translate": f"{key}.author"},
        "height": BLOCKS[1],
        "title": {"color": "yellow", "translate": f"{key}.title"},
        "width": BLOCKS[0],
    }


def language_fragment():
    languages = {"zh_cn": {}, "en_us": {}}
    for poster in POSTERS:
        painting = f"painting.beatjap.{poster.name}"
        item = f"item.beatjap.{poster.name}"
        for locale, title, body, author in (
            ("zh_cn", poster.zh_title, "".join(poster.zh_body), "RegionMemes 美术组"),
            ("en_us", poster.en_title, poster.en_body, "RegionMemes Art Team"),
        ):
            languages[locale].update({
                item: title,
                f"{item}.tooltip": body,
                f"{painting}.title": title,
                f"{painting}.author": author,
            })
    return languages


def save_preview(images):
    scale, margin, gutter = 3, 18, 14
    width, height = (length * scale for length in PIXELS)
    sheet = Image.new("RGB", (2 * margin + len(images) * width + (len(images) - 1) * gutter,
                              2 * margin + height), "#272929")
    for index, image in enumerate(images):
        x = margin + index * (width + gutter)
        sheet.paste(image.resize((width, height), Image.Resampling.NEAREST), (x, margin))
    path = WORKTREE / "_preview/posters_ri_wei.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare-sources", action="store_true")
    args = parser.parse_args()
    if args.prepare_sources:
        for poster in POSTERS:
            prepare_source(poster)
    images = [poster.draw(poster, render_subject(poster)) for poster in POSTERS]
    texture_dir = RESOURCES / "assets/beatjap/textures/painting"
    variant_dir = RESOURCES / "data/beatjap/painting_variant"
    texture_dir.mkdir(parents=True, exist_ok=True)
    for poster, image in zip(POSTERS, images):
        image.save(texture_dir / f"{poster.name}.png")
        write_json(variant_dir / f"{poster.name}.json", painting_variant(poster))
    write_json(WORKTREE / "_lang_fragment.json", language_fragment())
    save_preview(images)


if __name__ == "__main__":
    main()
