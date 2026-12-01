"""Hand-drawn bitmap lettering shared by the Beatjap asset generators.

Add one UTF-8 file per character in tools/glyphs/, named with its uppercase
Unicode code point (for example U8336.txt for 茶). Each file has eleven rows
of eleven pixels. Use # for ink and . for a blank pixel. Load this module
with runpy.run_path() from generators invoked with python -I.
"""

from functools import lru_cache
from pathlib import Path

from PIL import Image


SIZE = 11
SPECS = Path(__file__).with_suffix("")


@lru_cache(maxsize=None)
def rows(character):
    """Read the immutable bitmap rows for one character."""
    if len(character) != 1:
        raise ValueError(f"Expected one character, got {character!r}")
    path = SPECS / f"U{ord(character):04X}.txt"
    if not path.is_file():
        raise FileNotFoundError(f"Missing glyph for {character!r}: {path}")
    bitmap = tuple(path.read_text(encoding="utf-8").splitlines())
    if (len(bitmap) != SIZE
            or any(len(row) != SIZE or set(row) - {"#", "."} for row in bitmap)
            or not any("#" in row for row in bitmap)):
        raise ValueError(f"{path}: expected an {SIZE}×{SIZE} bitmap using # and .")
    return bitmap


def mask(character):
    """Return a fresh Pillow mask in which ink pixels are opaque."""
    image = Image.new("L", (SIZE, SIZE))
    image.putdata([255 if pixel == "#" else 0 for row in rows(character) for pixel in row])
    return image


def stamp(image, character, xy, ink):
    """Stamp a native-resolution glyph onto a Pillow image at xy."""
    image.paste(ink, xy, mask(character))
