"""Build the three Nationalist-retreat posters with Python 3.10+ and Pillow 12.

Run from the worktree: python -I beatjap/tools/poster_assets_guo.py
Use --prepare-scenes to refresh the scene plates from _art_drafts/ first.
The bundled typefaces are static Noto Sans SC and Noto Serif SC subsets
containing the characters used below.
"""

import argparse
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from random import Random
from typing import Callable

from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont, ImageOps


TOOLS = Path(__file__).resolve().parent
WORKTREE = TOOLS.parents[1]
RESOURCES = TOOLS.parent / "src/main/resources"
SOURCES = TOOLS / "poster_sources"
FONTS = SOURCES / "guo_type"
BLOCKS = (4, 4)
PIXELS_PER_BLOCK = 32
SIZE = tuple(blocks * PIXELS_PER_BLOCK for blocks in BLOCKS)


@dataclass(frozen=True)
class Poster:
    name: str
    title_lines: tuple[str, ...]
    body_lines: tuple[str, ...]
    en_title: str
    en_body: str
    art_box: tuple[int, int, int, int]
    paper: str
    ink: str
    rule: str
    colors: int
    seed: int
    typeset: Callable[[ImageDraw.ImageDraw, "Poster"], None]

    @property
    def art_size(self):
        left, top, right, bottom = self.art_box
        return right - left, bottom - top

    def key(self, field):
        return f"painting.beatjap.{self.name}.{field}"


@lru_cache
def font(size, display=False):
    name = "NotoSerifSC-Black.ttf" if display else "NotoSansSC-Bold.ttf"
    return ImageFont.truetype(FONTS / name, size, layout_engine=ImageFont.Layout.BASIC)


def line_of_type(draw, text, y, size, ink, *, display=False):
    face = font(size, display)
    x = SIZE[0] // 2
    left, _, right, _ = draw.textbbox((x, y), text, font=face, anchor="mt")
    if left < 6 or right > SIZE[0] - 6:
        raise ValueError(f"Insufficient width at {size}px for {text!r}")
    draw.text((x, y), text, font=face, anchor="mt", fill=ink)


def restaurant_copy(draw, poster):
    line_of_type(draw, poster.title_lines[0], 8, 19, poster.ink, display=True)
    for left, right in ((12, 27), (101, 116)):
        draw.line((left, 89, right, 89), fill=poster.rule)
    for y, text in zip((83, 96, 109), poster.body_lines):
        line_of_type(draw, text, y, 13, poster.ink)


def broadsheet_copy(draw, poster):
    draw.rectangle((6, 6, 121, 42), fill=poster.ink)
    draw.line((6, 41, 121, 41), fill=poster.rule)
    for y, fill, text in zip((8, 25), ("#f7e7bc", "#f6ce81"), poster.title_lines):
        line_of_type(draw, text, y, 16, fill)
    line_of_type(draw, poster.body_lines[0], 105, 14, poster.ink)


def travel_copy(draw, poster):
    for left, right in ((11, 29), (98, 116)):
        draw.line((left, 16, right, 16), fill=poster.rule)
        draw.line((left + 4, 20, right - 4, 20), fill=poster.rule)
    line_of_type(draw, poster.title_lines[0], 7, 22, "#9c3226", display=True)
    for y, size, text in zip((85, 97), (12, 11), poster.body_lines[:2]):
        line_of_type(draw, text, y, size, poster.ink)
    draw.rectangle((10, 109, 117, 123), fill=poster.ink)
    line_of_type(draw, poster.body_lines[2], 110, 12, "#f4dfae")


POSTERS = (
    Poster(
        name="changsha_bbq_poster",
        title_lines=("全城自助烧烤",),
        body_lines=("免费点火，", "无需自带木炭，", "鬼子没到先烤熟。"),
        en_title="Citywide Self-Serve BBQ",
        en_body="We light it for free. No charcoal needed. Well done before the Japanese even get here.",
        art_box=(6, 30, 122, 81),
        paper="#edd3a0",
        ink="#6d2721",
        rule="#ad5b2e",
        colors=28,
        seed=1938,
        typeset=restaurant_copy,
    ),
    Poster(
        name="nanjing_last_boat_poster",
        title_lines=("最后一班过江船", "已被总司令抢到"),
        body_lines=("弟兄们死守到底！",),
        en_title="Last Ferry Across the River: Snagged by the Generalissimo",
        en_body="Hold the line to the bitter end, boys!",
        art_box=(6, 44, 122, 101),
        paper="#e4d5b5",
        ink="#1e3d43",
        rule="#a88650",
        colors=28,
        seed=1937,
        typeset=broadsheet_copy,
    ),
    Poster(
        name="press_gang_tour_poster",
        title_lines=("喜报！",),
        body_lines=("您已抽中前线", "深度游免单名额，", "包接不包送。"),
        en_title="Congratulations!",
        en_body="You’ve won a free immersive front-line tour. Pickup included. Getting home is on you.",
        art_box=(6, 31, 122, 84),
        paper="#e6d7a8",
        ink="#234b3d",
        rule="#aa8246",
        colors=32,
        seed=1940,
        typeset=travel_copy,
    ),
)


def prepare_scene(poster):
    path = WORKTREE / "_art_drafts" / f"{poster.name}.png"
    plate_size = tuple(axis * 3 for axis in poster.art_size)
    with Image.open(path) as source:
        scene = ImageOps.exif_transpose(source).convert("RGB")
    plate = ImageOps.fit(scene, plate_size, method=Image.Resampling.LANCZOS)
    plate.save(SOURCES / f"{poster.name}.png", optimize=True)


def render(poster):
    rng = Random(poster.seed)
    paper = ImageColor.getrgb(poster.paper)
    grain = [rng.choice((-4, -2, 0, 0, 0, 0, 2, 4)) for _ in range(SIZE[0] * SIZE[1])]
    image = Image.new("RGB", SIZE)
    image.putdata([tuple(channel + amount for channel in paper) for amount in grain])

    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 127, 127), outline=poster.ink, width=2)
    draw.rectangle((3, 3, 124, 124), outline=poster.rule)
    left, top, right, bottom = poster.art_box
    draw.rectangle((left - 1, top - 1, right, bottom), outline=poster.ink)
    with Image.open(SOURCES / f"{poster.name}.png") as source:
        scene = source.resize(poster.art_size, Image.Resampling.LANCZOS)
    scene = scene.filter(ImageFilter.UnsharpMask(radius=0.65, percent=85, threshold=3))
    scene = scene.quantize(colors=poster.colors).convert("RGB")
    image.paste(scene, (left, top))
    poster.typeset(draw, poster)
    return image


def variant(poster):
    return {
        "asset_id": f"beatjap:{poster.name}",
        "author": {"color": "gray", "translate": poster.key("author")},
        "height": BLOCKS[1],
        "title": {"color": "yellow", "translate": poster.key("title")},
        "width": BLOCKS[0],
    }


def language_fragment():
    languages = {"zh_cn": {}, "en_us": {}}
    for poster in POSTERS:
        name_key = f"item.beatjap.{poster.name}"
        for locale, title, body, author in (
            ("zh_cn", " ".join(poster.title_lines), "".join(poster.body_lines), "RegionMemes 美术组"),
            ("en_us", poster.en_title, poster.en_body, "RegionMemes Art Team"),
        ):
            languages[locale].update({
                name_key: title,
                f"{name_key}.tooltip": body,
                poster.key("title"): title,
                poster.key("author"): author,
            })
    return languages


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def save_preview(images):
    scale, pad, gap = 3, 20, 18
    width, height = (axis * scale for axis in SIZE)
    total_width = len(images) * (width + gap) - gap + 2 * pad
    preview = Image.new("RGB", (total_width, height + 2 * pad), "#292521")
    for index, image in enumerate(images):
        preview.paste(image.resize((width, height), Image.Resampling.NEAREST),
                      (pad + index * (width + gap), pad))
    path = WORKTREE / "_preview/posters_guo.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    preview.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare-scenes", action="store_true")
    args = parser.parse_args()
    texture_dir = RESOURCES / "assets/beatjap/textures/painting"
    variant_dir = RESOURCES / "data/beatjap/painting_variant"
    texture_dir.mkdir(parents=True, exist_ok=True)
    images = []
    for poster in POSTERS:
        if args.prepare_scenes:
            prepare_scene(poster)
        image = render(poster)
        image.save(texture_dir / f"{poster.name}.png")
        write_json(variant_dir / f"{poster.name}.json", variant(poster))
        images.append(image)
    write_json(WORKTREE / "_lang_fragment.json", language_fragment())
    save_preview(images)


if __name__ == "__main__":
    main()

