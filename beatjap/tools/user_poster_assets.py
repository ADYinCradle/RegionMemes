"""Generate three Beatjap paintings from fixed ImageGen and glyph sources.

Run with Python 3.10+ and Pillow 12: python -I beatjap/tools/user_poster_assets.py
Use --prepare-sources to rebuild the small sources from _art_drafts/ and the
two Noto SC fonts in --font-dir (Windows Fonts by default).
"""

import argparse
import json
import os
from dataclasses import dataclass
from pathlib import Path
from runpy import run_path
from typing import Callable

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps


TOOLS = Path(__file__).resolve().parent
WORKTREE = TOOLS.parents[1]
RESOURCES = TOOLS.parent / "src/main/resources"
SOURCES = TOOLS / "poster_sources"
GLYPH_SOURCE = SOURCES / "user_poster_glyphs.png"
BLOCK_PIXELS = 32
GLYPH_CELL = 32

legacy = run_path(str(TOOLS / "poster_assets.py"))
paper_grain = legacy["paper_grain"]
pixel_palette = legacy["pixel_palette"]
write_json = legacy["write_json"]


@dataclass(frozen=True)
class Lettering:
    lines: tuple[str, ...]
    face: str
    weight: int
    size: int
    tracking: int = 0

    @property
    def glyphs(self):
        return "".join(dict.fromkeys("".join(self.lines)))


SERIF = "NotoSerifSC-VF.ttf"
SANS = "NotoSansSC-VF.ttf"
NEWS_HEADLINE = "党国邀请您免费游泳！"
LETTERING = {
    "masthead": Lettering(("号外",), SERIF, 900, 24, 3),
    "headline": Lettering((NEWS_HEADLINE[:5], NEWS_HEADLINE[5:]), SERIF, 850, 17),
    "location": Lettering(("地点：花园口",), SANS, 680, 13),
    "concert_title": Lettering(("千本桜",), SERIF, 900, 22, 2),
    "concert_note": Lettering(("慰问公演",), SANS, 700, 12),
    "subtitle": Lettering(("爹，我是刘璐啊",), SANS, 650, 16),
}
GLYPH_ROWS = {style: row * GLYPH_CELL for row, style in enumerate(LETTERING)}


def prepare_glyphs(font_dir):
    columns = max(len(spec.glyphs) for spec in LETTERING.values())
    atlas = Image.new("L", (columns * GLYPH_CELL, len(LETTERING) * GLYPH_CELL))
    draw = ImageDraw.Draw(atlas)
    half = GLYPH_CELL // 2
    for style, spec in LETTERING.items():
        font = ImageFont.truetype(str(font_dir / spec.face), spec.size)
        font.set_variation_by_axes([spec.weight])
        for column, char in enumerate(spec.glyphs):
            center = (column * GLYPH_CELL + half, GLYPH_ROWS[style] + half)
            draw.text(center, char, anchor="mm", font=font, fill=255)
    atlas.save(GLYPH_SOURCE, optimize=True)


def letter(image, atlas, style, x, y, ink, *, line=0, right=False):
    spec = LETTERING[style]
    text = spec.lines[line]
    step = spec.size + spec.tracking
    top = GLYPH_ROWS[style]
    mask = Image.new("L", ((len(text) - 1) * step + GLYPH_CELL, GLYPH_CELL))
    for index, char in enumerate(text):
        left = spec.glyphs.index(char) * GLYPH_CELL
        glyph = atlas.crop((left, top, left + GLYPH_CELL, top + GLYPH_CELL))
        # Use the ink bounds so adjacent padded cells cannot erase one another.
        bounds = glyph.getbbox()
        mask.paste(glyph.crop(bounds), (index * step + bounds[0], bounds[1]))
    mask = mask.crop(mask.getbbox())
    left = x - (mask.width if right else mask.width // 2)
    line_top = y - mask.height // 2
    image.paste(ink, (left, line_top, left + mask.width, line_top + mask.height), mask)


@dataclass(frozen=True)
class Poster:
    name: str
    blocks: tuple[int, int]
    zh_title: str
    en_title: str
    art_box: tuple[int, int, int, int]
    paper: str
    compose: Callable[[Image.Image, Image.Image], None]
    colors: int
    centering: tuple[float, float] = (0.5, 0.5)
    dither: bool = False

    @property
    def pixels(self):
        return tuple(length * BLOCK_PIXELS for length in self.blocks)

    @property
    def art_size(self):
        left, top, right, bottom = self.art_box
        return right - left, bottom - top

    @property
    def source(self):
        return SOURCES / f"{self.name}.png"

    def text_key(self, field):
        return f"painting.beatjap.{self.name}.{field}"


def newspaper(image, glyphs):
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 95, 127), outline="#b49568")
    draw.rectangle((5, 80, 90, 123), outline="#58452f")
    draw.line((5, 4, 90, 4), fill="#48392a")
    draw.line((5, 28, 90, 28), fill="#35271e", width=2)
    for left, right in ((8, 20), (75, 87)):
        draw.line((left, 15, right, 15), fill="#54402b")
        draw.line((left, 18, right, 18), fill="#a58763")
    paper_grain(image, seed=1938, strength=8)
    letter(image, glyphs, "masthead", 48, 16, "#322419")
    letter(image, glyphs, "headline", 48, 39, "#241b15")
    letter(image, glyphs, "headline", 48, 57, "#241b15", line=1)
    letter(image, glyphs, "location", 48, 72, "#38291d")


def concert(image, glyphs):
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 95, 127), outline="#713037")
    draw.rectangle((3, 24, 92, 113), outline="#792f3a")
    for left, right in ((7, 11), (84, 88)):
        draw.line((left, 12, right, 12), fill="#9f4c4e")
    draw.line((8, 120, 38, 120), fill="#9f4c4e")
    paper_grain(image, seed=1912, strength=6)
    letter(image, glyphs, "concert_title", 48, 13, "#6e252f")
    letter(image, glyphs, "concert_note", 89, 120, "#61232b", right=True)


def film_still(image, glyphs):
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 127, 95), outline="#524338")
    draw.line((1, 77, 126, 77), fill="#70604e")
    paper_grain(image, seed=1941, strength=4)
    letter(image, glyphs, "subtitle", 64, 86, "#fffaf1")


POSTERS = (
    Poster("huayuankou_free_swim_poster", (3, 4), "花园口号外", "Huayuankou Extra",
           (6, 81, 90, 123), "#e4c997", newspaper, colors=22),
    Poster("senbonzakura_miku_poster", (3, 4), "千本桜", "Senbonzakura",
           (4, 25, 92, 113), "#eec3a9", concert, colors=42),
    Poster("daddy_im_liulu_poster", (4, 3), "爹，我是刘璐啊", "Dad, It's Me, Liu Lu!",
           (2, 2, 126, 77), "#24201d", film_still, colors=44, centering=(0.5, 0.3)),
)


def prepare_sources(font_dir):
    SOURCES.mkdir(parents=True, exist_ok=True)
    for poster in POSTERS:
        draft = WORKTREE / "_art_drafts" / f"{poster.name}.png"
        with Image.open(draft) as source:
            art = ImageOps.fit(ImageOps.exif_transpose(source).convert("RGB"),
                               tuple(3 * length for length in poster.art_size),
                               method=Image.Resampling.LANCZOS, centering=poster.centering)
        art.save(poster.source, optimize=True)
    prepare_glyphs(font_dir)


def render(poster, glyphs):
    with Image.open(poster.source) as source:
        art = source.resize(poster.art_size, Image.Resampling.LANCZOS)
    art = art.filter(ImageFilter.UnsharpMask(radius=0.55, percent=70, threshold=4))
    image = Image.new("RGB", poster.pixels, poster.paper)
    image.paste(pixel_palette(art, poster), poster.art_box[:2])
    poster.compose(image, glyphs)
    return image


def write_painting_data():
    variant_dir = RESOURCES / "data/beatjap/painting_variant"
    tag_path = RESOURCES / "data/minecraft/tags/painting_variant/placeable.json"
    language_path = WORKTREE / "_lang_fragment.json"
    tag = json.loads(tag_path.read_text(encoding="utf-8"))
    languages = (json.loads(language_path.read_text(encoding="utf-8"))
                 if language_path.exists() else {"zh_cn": {}, "en_us": {}})
    added = False
    for poster in POSTERS:
        asset_id = f"beatjap:{poster.name}"
        width, height = poster.blocks
        write_json(variant_dir / f"{poster.name}.json", {
            "asset_id": asset_id,
            "author": {"color": "gray", "translate": poster.text_key("author")},
            "height": height,
            "title": {"color": "yellow", "translate": poster.text_key("title")},
            "width": width,
        })
        if asset_id not in tag["values"]:
            tag["values"].append(asset_id)
            added = True
        for locale, title, author in (
            ("zh_cn", poster.zh_title, "RegionMemes 美术组"),
            ("en_us", poster.en_title, "RegionMemes Art Team"),
        ):
            messages = languages.setdefault(locale, {})
            messages[poster.text_key("title")] = title
            messages[poster.text_key("author")] = author
    if added:
        write_json(tag_path, tag)
    write_json(language_path, languages)


def save_preview(images):
    scale = 4
    padding = gap = 24
    width = sum(image.width * scale for image in images) + gap * (len(images) - 1)
    height = max(image.height * scale for image in images)
    preview = Image.new("RGB", (width + 2 * padding, height + 2 * padding), "#282522")
    draw = ImageDraw.Draw(preview)
    x = padding
    for image in images:
        large = image.resize(tuple(length * scale for length in image.size), Image.Resampling.NEAREST)
        y = padding + (height - large.height) // 2
        draw.rectangle((x - 1, y - 1, x + large.width, y + large.height), outline="#6e6050")
        preview.paste(large, (x, y))
        x += large.width + gap
    path = WORKTREE / "_preview/user_posters.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    preview.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare-sources", action="store_true")
    parser.add_argument("--font-dir", type=Path, default=Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts")
    args = parser.parse_args()
    if args.prepare_sources:
        prepare_sources(args.font_dir)

    texture_dir = RESOURCES / "assets/beatjap/textures/painting"
    images = []
    with Image.open(GLYPH_SOURCE) as glyphs:
        for poster in POSTERS:
            image = render(poster, glyphs)
            image.save(texture_dir / f"{poster.name}.png")
            images.append(image)
    write_painting_data()
    save_preview(images)


if __name__ == "__main__":
    main()
