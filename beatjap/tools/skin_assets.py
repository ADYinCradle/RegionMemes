"""Generate Beatjap soldier skins with Pillow.

Run from the worktree: python -I beatjap/tools/skin_assets.py --preview
Use --camp to build one spec file independently, or --unit to select one row.
Use --pilot to update the three 128px samples and render their comparison.
Use --scale 1, 2 or 4 to generate an explicit resolution under _compare.
Each camp's SKINS maps unit IDs to keyword arguments for Uniform (one row per unit).
A camp opts units into 128px by default with tools/skins/<camp>_hd*.py (see load_hd_units).
"""

import argparse
import random
import re
import runpy
from dataclasses import dataclass, replace
from functools import cache, partial
from pathlib import Path
from tempfile import NamedTemporaryFile
from types import SimpleNamespace
from typing import Callable, Optional

from PIL import Image, ImageDraw, ImageFont


TOOLS = Path(__file__).resolve().parent
OUTPUT = TOOLS.parent / "src/main/resources/assets/beatjap/textures/entity/soldier"
PREVIEW = TOOLS.parents[1] / "_preview/skins.png"
RI_PREVIEW = PREVIEW.with_name("skins_ri.png")
COMPARE = TOOLS.parents[1] / "_compare"
SKIN_SCALES = (1, 2, 4)
PILOT = {
    ("ri", "ri_private"): (
        "Japanese Army", "Infantry private", ("Cap star", "hat", "front", (1, 0, 7, 3))),
    ("guo", "central_soldier"): (
        "Central Army", "Infantry private", ("Helmet decal", "hat", "left", (0, 0, 6, 4))),
    ("gong", "balu_captain"): (
        "Eighth Route Army", "Company commander", ("Left sleeve", "left_sleeve", "left", (0, 1.5, 4, 9.5))),
}
CAMPS = ("gong", "guo", "ri", "wei")
SIDES = ("right", "front", "left", "back")
TONE = {"right": -10, "front": 3, "left": -5, "back": -7, "top": 12, "bottom": -18}
PATCH_SIDES = ("front", "left", "back")
PATCH_Y = 2
PATCH_HEIGHT = 6

@dataclass(frozen=True)
class Uniform:
    cloth: str
    trousers: str
    skin: str = "bb8d6c"
    hair: str = "302823"
    cap: Optional[str] = None
    puttees: Optional[str] = None
    shoes: str = "413c36"
    pockets: int = 2
    belt: Optional[str] = "leather"  # None, leather, wide, sam_browne
    armband: Optional[tuple[str, ...]] = None  # 12×6 bitmap, front to outside to back
    collar_rank: Optional[str] = None  # see COLLAR_TABS for ranks by camp
    holster: bool = False
    binoculars: bool = False
    headwear: Optional[str] = None  # special hat layer, colored by cap (gong: HEADWEAR, guo: GUO_HEADWEAR)
    jacket: Optional[str] = None
    legwear: Optional[str] = None  # gong: GONG_LEGWEAR, guo: boots, sandals
    breeches: bool = False
    kit: Optional[str] = None  # gong: KITS/SATCHELS, ri: RI_KITS
    armband_ink: str = "44453d"
    collar_1936: Optional[str] = None
    back_gear: Optional[str] = None
    gloves: Optional[str] = None
    outerwear: Optional[str] = None
    patchwork: bool = False
    sunglasses: bool = False
    headgear: Optional[str] = None  # ri: field, helmet, service, fedora
    neck_flap: Optional[str] = None
    tall_boots: bool = False
    cap_style: str = "field"  # wei: field, peaked, fedora
    boots: bool = False
    civilian: bool = False
    hd_details: Optional[Callable[[dict, "Uniform", SimpleNamespace], None]] = None


def cube_uv(u, v, width, height, depth):
    """Pillow crop boxes for the six faces of a non-mirrored ModelPart cube."""
    faces = {
        "top": (u + depth, v, width, depth),
        "bottom": (u + depth + width, v, width, depth),
    }
    for face, length in zip(SIDES, (depth, width, depth, width)):
        faces[face] = (u, v + depth, length, height)
        u += length
    return {face: (x, y, x + w, y + h) for face, (x, y, w, h) in faces.items()}


# JapaneseSoldierRenderer bakes ModelLayers.PLAYER (wide, 64×64) into a
# HumanoidModel. ModelPart renders its children, so the hat, jacket, sleeve
# and pants shells are present.
UV = {
    "head": cube_uv(0, 0, 8, 8, 8),
    "hat": cube_uv(32, 0, 8, 8, 8),
    "body": cube_uv(16, 16, 8, 12, 4),
    "right_arm": cube_uv(40, 16, 4, 12, 4),
    "left_arm": cube_uv(32, 48, 4, 12, 4),
    "right_leg": cube_uv(0, 16, 4, 12, 4),
    "left_leg": cube_uv(16, 48, 4, 12, 4),
    "left_sleeve": cube_uv(48, 48, 4, 12, 4),
    "jacket": cube_uv(16, 32, 8, 12, 4),
    "right_trouser": cube_uv(0, 32, 4, 12, 4),
    "left_trouser": cube_uv(0, 48, 4, 12, 4),
}


def shade(hex_color, amount=0):
    return tuple(max(0, min(255, channel + amount)) for channel in bytes.fromhex(hex_color))


def material(face, side, color, rng, start=0, stop=None):
    """A restrained fabric grain with broad light and a shaded lower edge."""
    stop = face.height if stop is None else stop
    for y in range(start, stop):
        fold = 5 if y == start else -5 if y == stop - 1 else 0
        for x in range(face.width):
            seam = -4 if x == face.width - 1 else 0
            face.putpixel((x, y), (*shade(color, TONE[side] + fold + seam + rng.randint(-3, 3)), 255))


def draw_head(faces, spec, rng):
    for side, face in faces.items():
        material(face, side, spec.skin, rng)
        draw = ImageDraw.Draw(face)
        if side == "top":
            material(face, side, spec.hair, rng)
        if side in SIDES:
            hairline = {"front": 2, "back": 6}.get(side, 4)
            material(face, side, spec.hair, rng, stop=hairline)
        if side in ("left", "right"):
            ear = 1 if side == "left" else 6
            draw.line((ear, 4, ear, 5), fill=shade(spec.skin, 5))
            draw.point((ear, 5), fill=shade(spec.skin, -17))
    draw = ImageDraw.Draw(faces["front"])
    for x in (1, 5):
        draw.line((x, 3, x + 1, 3), fill=shade(spec.hair, 10))
        draw.point((x, 4), fill=shade(spec.skin, 28))
        draw.point((x + 1, 4), fill=shade(spec.hair, 5))
    draw.point((3, 5), fill=shade(spec.skin, 20))
    draw.point((4, 5), fill=shade(spec.skin, -18))
    draw.line((3, 6, 4, 6), fill=shade(spec.skin, -30))
    draw.line((2, 7, 5, 7), fill=shade(spec.skin, -12))
    draw.point((0, 6), fill=shade(spec.skin, -17))
    draw.point((7, 6), fill=shade(spec.skin, -17))


def draw_cap(faces, color, rng):
    material(faces["top"], "top", color, rng)
    top = ImageDraw.Draw(faces["top"])
    top.rectangle((1, 1, 6, 6), outline=shade(color, 3))
    top.line((3, 1, 3, 6), fill=shade(color, 8))
    for side in SIDES:
        face = faces[side]
        material(face, side, color, rng, stop=3)
        draw = ImageDraw.Draw(face)
        draw.line((0, 2, 7, 2), fill=shade(color, TONE[side] - 19))
        if side == "front":
            draw.line((1, 1, 6, 1), fill=shade(color, 12))
            draw.line((1, 2, 6, 2), fill=shade(color, -25))
            draw.point((3, 1), fill=shade(color, -39))
            draw.point((4, 1), fill=shade(color, -34))
        elif side == "back":
            draw.line((3, 0, 3, 2), fill=shade(color, -13))


def draw_helmet(faces, color, style, rng):
    material(faces["top"], "top", color, rng)
    top = ImageDraw.Draw(faces["top"])
    top.arc((0, 0, 7, 7), 180, 330, fill=shade(color, 18))
    for side in SIDES:
        face = faces[side]
        tone = TONE[side]
        draw = ImageDraw.Draw(face)
        depth = 3 if style == "brodie" else 4
        material(face, side, color, rng, stop=depth)
        draw.line((2, 0, 5, 0), fill=shade(color, tone + 16))
        draw.line((0, depth - 1, 7, depth - 1), fill=shade(color, tone - 23))
        if style == "m35":
            if side == "front":
                draw.line((1, 2, 6, 2), fill=shade(color, 10))
                draw.line((1, 3, 6, 3), fill=(0, 0, 0, 0))
            if side in ("left", "right"):
                front = 0 if side == "left" else 7
                inner = 1 if side == "left" else 6
                draw.point((front, 3), fill=(0, 0, 0, 0))
                draw.point((inner, 3), fill=(0, 0, 0, 0))
                draw.point((4, 1), fill=shade(color, tone - 19))
            if side == "left":
                draw.rectangle((1, 0, 3, 2), fill=shade("354c66"))
                draw.point((2, 1), fill=shade("d9ddca"))
        elif style == "m1":
            for x in (0, 7):
                draw.point((x, 0), fill=shade(color, tone - 7))
            draw.line((1, 2, 6, 2), fill=shade(color, tone + 11))
            if side == "front":
                draw.point((0, 4), fill=shade("645638"))
                draw.point((7, 4), fill=shade("645638"))
        else:
            draw.line((0, 1, 7, 1), fill=shade(color, tone + 15))


def draw_guo_peaked_cap(faces, spec, rng):
    color = spec.cap
    general = spec.collar_1936 == "lieutenant_general"
    band = {
        "captain": "56513a", "colonel": "594536", "lieutenant_general": "9a7950",
    }.get(spec.collar_1936, "3f4a3b")
    material(faces["top"], "top", color, rng)
    ImageDraw.Draw(faces["top"]).rectangle((1, 1, 6, 6), outline=shade(color, 5))
    for side in SIDES:
        face = faces[side]
        tone = TONE[side]
        material(face, side, color, rng, stop=2)
        draw = ImageDraw.Draw(face)
        draw.line((0, 1, 7, 1), fill=shade(band, tone))
        if side == "front":
            draw.line((0, 2, 7, 2), fill=shade("322d28"))
            draw.line((1, 2, 6, 2), fill=shade("ae8a4e" if general else "4a4234"))
            draw.rectangle((3, 0, 4, 1), fill=shade("3f5570"))
            draw.line((3, 1, 4, 1), fill=shade("e2dfcc"))
        elif side in ("left", "right"):
            front = 0 if side == "left" else 7
            draw.point((front, 2), fill=shade("322d28", tone))
            draw.point((front, 1), fill=shade("9f8355", tone))


def draw_guo_straw_hat(faces, color, rng):
    material(faces["top"], "top", color, rng)
    top = ImageDraw.Draw(faces["top"])
    for inset in range(3):
        top.ellipse((inset, inset, 7 - inset, 7 - inset), outline=shade(color, 4 - 9 * inset))
    top.rectangle((3, 3, 4, 4), fill=shade(color, 26))
    for side in SIDES:
        face = faces[side]
        tone = TONE[side]
        draw = ImageDraw.Draw(face)
        for y, inset in enumerate((2, 1, 0)):
            for x in range(inset, 8 - inset):
                draw.point((x, y), fill=shade(color, tone + 11 - 9 * y + (x % 2) * 10))
        draw.line((0, 3, 7, 3), fill=shade(color, tone - 37))
    front = ImageDraw.Draw(faces["front"])
    front.point((0, 4), fill=shade("6f5c43"))
    front.point((7, 4), fill=shade("6f5c43"))


def draw_guo_fur_cap(faces, color, rng):
    material(faces["top"], "top", color, rng)
    for side in SIDES:
        face = faces[side]
        tone = TONE[side]
        material(face, side, color, rng, stop=3)
        draw = ImageDraw.Draw(face)
        if side == "front":
            outline = (1, 1, 6, 3)
        elif side == "back":
            outline = (0, 1, 7, 4)
        else:
            outline = (2, 1, 7, 5) if side == "left" else (0, 1, 5, 5)
        x0, y0, x1, y1 = outline
        draw.rectangle(outline, fill=shade(color, tone - 7))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                draw.point((x, y), fill=shade(color, tone + rng.randint(-14, 21)))
        draw.line((x0, y1, x1, y1), fill=shade(color, tone - 16))


def draw_guo_fedora(faces, color, rng):
    material(faces["top"], "top", color, rng)
    top = ImageDraw.Draw(faces["top"])
    top.line((3, 1, 4, 6), fill=shade(color, -13), width=2)
    for side in SIDES:
        face = faces[side]
        tone = TONE[side]
        material(face, side, color, rng, stop=3)
        draw = ImageDraw.Draw(face)
        for x in (0, 7):
            draw.point((x, 0), fill=(0, 0, 0, 0))
        draw.line((1, 1, 6, 1), fill=shade("302c29", tone))
        brim = (0, 2, 7, 2) if side == "back" else ((0, 3), (2, 2), (5, 2), (7, 3))
        draw.line(brim, fill=shade(color, tone + 13))


def draw_sunglasses(face, spec):
    draw = ImageDraw.Draw(face)
    for x in (0, 5):
        draw.rectangle((x, 3, x + 2, 4), fill=shade("25282a"))
        draw.point((x + 1, 3), fill=shade("5c6867"))
    draw.line((3, 3, 4, 3), fill=shade("35332f"))
    draw.line((3, 6, 5, 6), fill=shade(spec.skin, -39))
    draw.point((5, 5), fill=shade(spec.skin, -28))


def draw_army_star(face, color):
    draw = ImageDraw.Draw(face)
    draw.line((2, 1, 4, 1), fill=shade(color, -13))
    draw.line((3, 0, 3, 1), fill=shade(color, 14))
    draw.point((2, 2), fill=shade(color, -21))
    draw.point((4, 2), fill=shade(color, -21))


def draw_field_cap(faces, color, rng):
    draw_cap(faces, color, rng)
    draw_army_star(faces["front"], "bda767")
    back = ImageDraw.Draw(faces["back"])
    back.point((3, 1), fill=shade(color, -26))
    back.point((4, 2), fill=shade(color, 11))


def draw_neck_flap(faces, color, rng):
    material(faces["back"], "back", color, rng, start=3)
    back = ImageDraw.Draw(faces["back"])
    for x in (1, 3, 5, 7):
        back.line((x, 3, x, 7), fill=shade(color, -22))
    for side, x in (("left", 5), ("right", 0)):
        face = faces[side]
        draw = ImageDraw.Draw(face)
        draw.rectangle((x, 3, x + 2, 6), fill=shade(color, TONE[side]))
        draw.line((x, 7, x + 1, 7), fill=shade(color, TONE[side] - 16))


def draw_steel_helmet(faces, head, color, rng):
    material(faces["top"], "top", color, rng)
    top = ImageDraw.Draw(faces["top"])
    top.rectangle((0, 0, 7, 7), outline=shade(color, -5))
    for point in ((2, 3), (5, 3), (2, 4), (5, 4)):
        top.point(point, fill=shade(color, -15))
    for side in SIDES:
        face = faces[side]
        rim = 3 if side == "front" else 4
        material(face, side, color, rng, stop=rim + 1)
        draw = ImageDraw.Draw(face)
        draw.line((0, rim, 7, rim), fill=shade(color, TONE[side] - 25))
        draw.line((1, rim - 1, 6, rim - 1), fill=shade(color, TONE[side] + 3))
        if side in ("left", "right"):
            front_x = 0 if side == "left" else 7
            draw.point((4, 3), fill=shade(color, -21))
            strap = ImageDraw.Draw(head[side])
            strap.line((4, 4, front_x, 7), fill=shade("544937", TONE[side]))
    draw_army_star(faces["front"], "9c884e")
    chin = ImageDraw.Draw(head["front"])
    chin.line((0, 6, 1, 7, 6, 7, 7, 6), fill=shade("534737"))


def draw_brimmed_hat(faces, color, rng, band, piping=None):
    material(faces["top"], "top", color, rng)
    top = ImageDraw.Draw(faces["top"])
    top.rectangle((0, 0, 7, 7), outline=shade(color, -4))
    top.line((2, 3, 5, 3), fill=shade(color, -12))
    service = piping is not None
    for side in SIDES:
        face = faces[side]
        material(face, side, color, rng, stop=2)
        draw = ImageDraw.Draw(face)
        draw.point((0, 0), fill=shade(color, -12))
        draw.point((7, 0), fill=shade(color, -14))
        draw.line((0, 2, 7, 2), fill=shade(band, TONE[side]))
        if service:
            draw.line((0, 1, 7, 1), fill=shade(piping, TONE[side]))
        if side == "front" or not service:
            draw.line((0, 3, 7, 3), fill=shade("302922" if service else "302d2a", TONE[side]))
    if service:
        draw_army_star(faces["front"], "d0ae60")
    else:
        ImageDraw.Draw(faces["left"]).point((1, 2), fill=shade("aaa195", -24))


def draw_ri_headgear(parts, spec, rng):
    if not spec.cap:
        raise ValueError(f"headgear {spec.headgear!r} needs a cap color")
    hat = parts["hat"]
    if spec.headgear == "field":
        draw_field_cap(hat, spec.cap, rng)
    elif spec.headgear == "helmet":
        draw_steel_helmet(hat, parts["head"], spec.cap, rng)
    elif spec.headgear == "service":
        piping = "c0a05c" if spec.collar_rank == "lieutenant_general" else "9a4838"
        draw_brimmed_hat(hat, spec.cap, rng, "82392e", piping)
    elif spec.headgear == "fedora":
        draw_brimmed_hat(hat, spec.cap, rng, "282523")
    else:
        raise ValueError(f"unknown headgear {spec.headgear!r}")
    if spec.neck_flap:
        draw_neck_flap(hat, spec.neck_flap, rng)


def draw_wei_peaked_cap(faces, color, rng):
    draw_cap(faces, color, rng)
    for side in SIDES:
        draw = ImageDraw.Draw(faces[side])
        draw.line((0, 1, 7, 1), fill=shade("62553b", TONE[side]))
    front = ImageDraw.Draw(faces["front"])
    front.line((0, 2, 7, 2), fill=shade("39312a"))
    front.line((1, 2, 6, 2), fill=shade("473b30"))
    front.point((3, 1), fill=shade("d2b575"))
    front.point((4, 1), fill=shade("a88c58"))
    for side, x in (("right", 7), ("left", 0)):
        ImageDraw.Draw(faces[side]).point((x, 2), fill=shade("39312a", TONE[side]))


def draw_wei_fedora(faces, color, rng):
    top = faces["top"]
    material(top, "top", color, rng)
    ImageDraw.Draw(top).rectangle((3, 1, 4, 6), fill=shade(color, -15))
    for side in SIDES:
        face = faces[side]
        tone = TONE[side]
        draw = ImageDraw.Draw(face)
        draw.line((1, 0, 6, 0), fill=shade(color, tone + 7))
        draw.line((1, 1, 6, 1), fill=shade(color, tone - 25))
        draw.line((0, 2, 7, 2), fill=shade(color, tone + 13))
    front = ImageDraw.Draw(faces["front"])
    front.line((2, 0, 5, 0), fill=shade(color, -8))
    front.point((2, 1), fill=shade("9c7953"))


CAP_STYLES = {"field": draw_cap, "peaked": draw_wei_peaked_cap, "fedora": draw_wei_fedora}


def draw_translator_face(faces, spec):
    front = ImageDraw.Draw(faces["front"])
    front.line((0, 3, 2, 3), fill=shade(spec.hair))
    front.line((5, 3, 7, 3), fill=shade(spec.hair))
    front.line((3, 3, 4, 3), fill=shade(spec.skin, 12))
    frame = shade("292827")
    front.line((0, 4, 7, 4), fill=frame)
    for x in (1, 5):
        front.line((x, 5, x + 1, 5), fill=frame)
        front.point((x, 4), fill=shade("666c68"))
    for side, x in (("right", 7), ("left", 0)):
        inward = 1 if x == 0 else -1
        ImageDraw.Draw(faces[side]).line((x, 4, x + 2 * inward, 4), fill=frame)
    front.line((3, 6, 5, 6), fill=shade(spec.skin, -33))
    front.point((5, 7), fill=shade(spec.skin, 11))


def draw_tunic(faces, spec, rng):
    for side, face in faces.items():
        material(face, side, spec.cloth, rng)
    front = ImageDraw.Draw(faces["front"])
    front.line((3, 0, 3, 11), fill=shade(spec.cloth, -15))
    front.line((4, 1, 4, 11), fill=shade(spec.cloth, 8))
    front.line((1, 0, 3, 1), fill=shade(spec.cloth, -26))
    front.line((6, 0, 4, 1), fill=shade(spec.cloth, -26))
    front.point((3, 2), fill=shade(spec.cloth, -25))
    front.point((3, 6), fill=shade(spec.cloth, -26))
    for y in (3, 9) if spec.pockets == 4 else (3,):
        for x in (0, 5):
            front.rectangle((x, y, x + 2, y + 2), fill=shade(spec.cloth, -14))
            front.line((x, y, x + 2, y), fill=shade(spec.cloth, 19))
            front.point((x + 1, y + 1), fill=shade(spec.cloth, -24))
            front.line((x + 1, y + 2, x + 2, y + 2), fill=shade(spec.cloth, -5))
    back = ImageDraw.Draw(faces["back"])
    back.line((1, 1, 6, 1), fill=shade(spec.cloth, 3))
    back.line((3, 2, 3, 10), fill=shade(spec.cloth, -15))
    back.line((4, 2, 4, 10), fill=shade(spec.cloth, -2))
    back.line((1, 10, 6, 10), fill=shade(spec.cloth, -12))


def draw_suit(faces, spec, rng):
    for side, face in faces.items():
        material(face, side, spec.cloth, rng)
    front = ImageDraw.Draw(faces["front"])
    front.polygon(((2, 0), (5, 0), (4, 5), (3, 5)), fill=shade("d0bda4"))
    front.line((3, 1, 3, 4), fill=shade("834a46"))
    front.line((4, 2, 4, 5), fill=shade("62353a"))
    for x, tip in ((1, 3), (6, 4)):
        front.line((x, 0, x, 2, tip, 5), fill=shade(spec.cloth, 24))
    front.line((3, 6, 3, 11), fill=shade(spec.cloth, -19))
    front.line((4, 6, 4, 11), fill=shade(spec.cloth, 8))
    for y in (7, 9):
        front.point((3, y), fill=shade("827264"))
    front.line((0, 8, 2, 8), fill=shade(spec.cloth, 12))
    front.line((5, 8, 7, 8), fill=shade(spec.cloth, 12))
    front.line((6, 4, 7, 4), fill=shade("bfb2a1"))
    back = ImageDraw.Draw(faces["back"])
    back.line((3, 1, 3, 8), fill=shade(spec.cloth, -17))
    back.line((4, 8, 4, 11), fill=shade(spec.cloth, -19))
    back.line((5, 9, 5, 11), fill=shade(spec.cloth, 7))


# Tab colors and two-by-two marks are readable tier cues at native resolution.
# They can be refined to a specific uniform issue when the unit specs are added.
COLLAR_TABS = {
    "guo": {"junior": ("752f35", "b99c55", ("..", "#.")),
            "field": ("752f35", "ceb46d", ("##", "#.")),
            "general": ("a38140", "efcb76", ("##", ".#"))},
    "ri": {"junior": ("813635", "b89b64", (".#", "..")),
           "field": ("813635", "d4b86c", ("##", "..")),
           "general": ("9d3f36", "e9c87d", ("##", "#.")),
           # Type 98 tab ground, braid, and brighter stars at texture scale.
           "private": ("963f34", "a98d51", ("...", ".+.", "...")),
           "nco": ("943930", "a78849", ("...", "+#+", "...")),
           "lieutenant": ("89382e", "b49755", ("###", "+.+", "#.#")),
           "colonel": ("823329", "a98447", ("###", "+++", "##.")),
           "lieutenant_general": ("bb984e", "be9a4f", ("###", "+.+", "###"))},
    "wei": {"junior": ("713c31", "c9a769", (".#", "#."))},
}


def draw_collar_rank(face, camp, rank):
    ground, braid, pixels = COLLAR_TABS[camp][rank]
    colors = {".": shade(ground), "#": shade(braid), "+": shade(braid, 30)}
    draw = ImageDraw.Draw(face)
    for y, row in enumerate(pixels):
        for x, mark in enumerate(row, start=3 - len(row)):
            draw.point((x, y), fill=colors[mark])
            draw.point((7 - x, y), fill=colors[mark])


def draw_belt(faces, style):
    for side in SIDES:
        face = faces[side]
        draw = ImageDraw.Draw(face)
        if style in ("wide", "sam_browne"):
            draw.line((0, 7, face.width - 1, 7), fill=shade("745338", TONE[side]))
        draw.line((0, 8, face.width - 1, 8), fill=shade("563e2d", TONE[side]))
        if style == "sam_browne" and side in ("front", "back"):
            ends = (1, 0, 6, 7) if side == "front" else (6, 0, 1, 7)
            draw.line(ends, fill=shade("624630", TONE[side]))
    draw = ImageDraw.Draw(faces["front"])
    draw.line((3, 8, 4, 8), fill=shade("b39862"))
    if style in ("wide", "sam_browne"):
        draw.line((3, 7, 4, 7), fill=shade("c3a56d"))


def draw_binoculars(face, strap_top=1):
    draw = ImageDraw.Draw(face)
    draw.line((2, strap_top, 3, 4), fill=shade("443c30"))
    draw.line((5, strap_top, 4, 4), fill=shade("443c30"))
    draw.rectangle((2, 4, 5, 5), fill=shade("303331"))
    draw.point((2, 4), fill=shade("595a50"))
    draw.point((5, 4), fill=shade("595a50"))
    draw.point((3, 5), fill=shade("565e5b"))
    draw.point((4, 5), fill=shade("565e5b"))
    draw.point((2, 6), fill=shade("454e4b"))
    draw.point((5, 6), fill=shade("454e4b"))


def draw_arm(faces, spec, rng):
    for side, face in faces.items():
        material(face, side, spec.cloth, rng)
        if side in SIDES:
            material(face, side, spec.skin, rng, start=10)
            draw = ImageDraw.Draw(face)
            draw.line((0, 9, 3, 9), fill=shade(spec.cloth, TONE[side] - 17))
            draw.point((2, 8), fill=shade(spec.cloth, TONE[side] + 9))
        if side == "bottom":
            material(face, side, spec.skin, rng)


def draw_armband(faces, pixels, ink="44453d"):
    bottom = PATCH_Y + PATCH_HEIGHT - 1
    for side in SIDES:
        draw = ImageDraw.Draw(faces[side])
        draw.rectangle((0, PATCH_Y, 3, bottom), fill=shade("bfbea6", TONE[side]))
        draw.line((0, PATCH_Y, 3, PATCH_Y), fill=shade("ceccb4", TONE[side]))
        draw.line((0, bottom, 3, bottom), fill=shade("a5a48e", TONE[side]))
    for y, row in enumerate(pixels, PATCH_Y):
        for x, mark in enumerate(row):
            if mark == "#":
                side = PATCH_SIDES[x // 4]
                faces[side].putpixel((x % 4, y), (*shade(ink, TONE[side]), 255))


def draw_leg(faces, spec, rng):
    for side, face in faces.items():
        material(face, side, spec.trousers, rng)
    for index, side in enumerate(SIDES):
        face = faces[side]
        draw = ImageDraw.Draw(face)
        draw.line((1, 1, 2, 3), fill=shade(spec.trousers, TONE[side] + 9))
        if spec.puttees:
            material(face, side, spec.puttees, rng, start=4, stop=10)
            for x in range(4):
                seam = 5 + (index * 4 + x) // 2 % 3
                for y in (seam, seam + 2):
                    draw.point((x, y), fill=shade(spec.puttees, TONE[side] - 20))
                    draw.point((x, y - 1), fill=shade(spec.puttees, TONE[side] + 9))
        material(face, side, spec.shoes, rng, start=10)
        draw.line((0, 11, 3, 11), fill=shade(spec.shoes, TONE[side] - 16))
        if side == "front":
            draw.line((1, 10, 2, 10), fill=shade(spec.shoes, 15))
    material(faces["bottom"], "bottom", spec.shoes, rng)


def draw_tall_boots(leg, color, rng):
    for side in SIDES:
        face = leg[side]
        material(face, side, color, rng, start=4, stop=10)
        draw = ImageDraw.Draw(face)
        tone = TONE[side]
        draw.line((0, 4, 3, 4), fill=shade(color, tone - 14))
        draw.line((1, 5, 1, 8), fill=shade(color, tone + 11))
        draw.line((0, 9, 2, 9), fill=shade(color, tone - 13))


def draw_wei_boots(faces, color, rng):
    for side in SIDES:
        face = faces[side]
        material(face, side, color, rng, start=5, stop=10)
        tone = TONE[side]
        draw = ImageDraw.Draw(face)
        draw.line((0, 5, 3, 5), fill=shade(color, tone + 13))
        draw.line((1, 6, 1, 9), fill=shade(color, tone + 8))
        draw.line((2, 9, 3, 9), fill=shade(color, tone - 9))


def draw_holster(body, leg):
    draw = ImageDraw.Draw(body["right"])
    draw.rectangle((1, 8, 2, 11), fill=shade("573a2a"))
    draw.point((2, 9), fill=shade("9a704b"))
    draw = ImageDraw.Draw(leg["right"])
    draw.polygon(((0, 0), (3, 0), (3, 3), (2, 5), (1, 5), (0, 3)), fill=shade("70452b"))
    draw.line((1, 0, 1, 4), fill=shade("a16d42"))
    draw.line((2, 1, 2, 4), fill=shade("845435"))
    for side, x in (("front", 0), ("back", 3)):
        draw = ImageDraw.Draw(leg[side])
        draw.line((x, 0, x, 4), fill=shade("77482d"))
        draw.point((x, 1), fill=shade("ac774c"))
        draw.point((x, 4), fill=shade("5d3b28"))
    draw = ImageDraw.Draw(leg["front"])
    draw.line((1, 0, 1, 2), fill=shade("93623c"))


def draw_gong_straw_hat(faces, color, rng):
    material(faces["top"], "top", color, rng)
    top = ImageDraw.Draw(faces["top"])
    top.rectangle((0, 0, 7, 7), outline=shade(color, -25))
    top.rectangle((1, 1, 6, 6), outline=shade(color, 16))
    top.rectangle((2, 2, 5, 5), outline=shade(color, -14))
    top.rectangle((3, 3, 4, 4), fill=shade(color, 25))
    for side in SIDES:
        face = faces[side]
        material(face, side, color, rng, stop=3)
        draw = ImageDraw.Draw(face)
        draw.line((0, 0, 7, 0), fill=shade(color, TONE[side] - 15))
        draw.line((2, 0, 5, 0), fill=shade(color, TONE[side] + 19))
        draw.line((1, 1, 6, 1), fill=shade(color, TONE[side] + 3))
        draw.line((0, 3, 7, 3), fill=shade(color, TONE[side] - 40))
        for x in (1, 3, 6):
            draw.point((x, 2), fill=shade(color, TONE[side] + 23))


def draw_head_towel(faces, color, rng):
    material(faces["top"], "top", color, rng)
    top = ImageDraw.Draw(faces["top"])
    top.line((1, 1, 6, 6), fill=shade(color, -17))
    top.line((2, 1, 7, 6), fill=shade(color, 16))
    for side in SIDES:
        material(faces[side], side, color, rng, stop=3)
        draw = ImageDraw.Draw(faces[side])
        draw.line((0, 2, 7, 2), fill=shade(color, TONE[side] - 20))
        draw.line((1, 1, 6, 0), fill=shade(color, TONE[side] + 18))
    back = ImageDraw.Draw(faces["back"])
    back.line((5, 2, 6, 6), fill=shade(color, -8))
    back.line((5, 2, 3, 5), fill=shade(color, -22))
    back.rectangle((4, 1, 5, 2), fill=shade(color, 19))


def draw_gong_fur_cap(faces, color, rng):
    material(faces["top"], "top", color, rng)
    top = ImageDraw.Draw(faces["top"])
    top.line((0, 4, 7, 4), fill=shade(color, -19))
    top.line((4, 0, 4, 7), fill=shade(color, -19))
    for side in SIDES:
        face = faces[side]
        material(face, side, color, rng, stop=3 if side == "front" else 6)
        draw = ImageDraw.Draw(face)
        if side == "front":
            draw.line((0, 2, 0, 5), fill=shade(color, -16))
            draw.line((7, 2, 7, 5), fill=shade(color, -24))
        brim = 2 if side == "front" else 5
        draw.line((0, brim, 7, brim), fill=shade(color, TONE[side] - 21))
        for x in range(face.width):
            draw.point((x, rng.randrange(1, brim + 1)), fill=shade(color, TONE[side] + rng.randint(9, 27)))


def draw_civilian_jacket(parts, spec, rng):
    color = spec.cloth
    for side, face in parts["body"].items():
        material(face, side, color, rng)
    front = ImageDraw.Draw(parts["body"]["front"])
    front.polygon(((1, 0), (6, 0), (4, 2), (3, 2)), fill=shade(color, -31))
    front.line((3, 2, 3, 11), fill=shade(color, -22))
    front.line((4, 3, 4, 10), fill=shade(color, 9))
    for y in (3, 5, 7, 9):
        front.line((2, y, 5, y), fill=shade(color, -16))
        front.point((4, y), fill=shade(color, 22))
    back = ImageDraw.Draw(parts["body"]["back"])
    back.line((1, 2, 6, 2), fill=shade(color, -14))
    back.line((1, 3, 1, 8), fill=shade(color, -12))
    back.line((6, 4, 6, 9), fill=shade(color, -12))
    back.line((1, 10, 6, 10), fill=shade(color, 4))


def draw_wool_overcoat(parts, spec, rng):
    color = spec.cloth
    front = ImageDraw.Draw(parts["body"]["front"])
    front.polygon(((0, 1), (2, 0), (4, 4), (2, 5)), fill=shade(color, 20))
    front.polygon(((7, 1), (5, 0), (3, 5), (6, 4)), fill=shade(color, 10))
    front.line((3, 5, 3, 11), fill=shade(color, -22))
    for y in (5, 7, 9):
        for x in (2, 5):
            front.point((x, y), fill=shade("7c6e5b"))
    back = ImageDraw.Draw(parts["body"]["back"])
    back.rectangle((1, 7, 6, 8), fill=shade(color, -18))
    back.line((2, 7, 5, 7), fill=shade(color, 9))
    for limb in ("right", "left"):
        for side in SIDES:
            arm = ImageDraw.Draw(parts[f"{limb}_arm"][side])
            arm.line((0, 8, 3, 8), fill=shade(color, TONE[side] + 13))
            leg = parts[f"{limb}_leg"][side]
            material(leg, side, color, rng, stop=4)
            hem = ImageDraw.Draw(leg)
            hem.line((0, 3, 3, 3), fill=shade(color, TONE[side] - 21))
            if side in ("front", "back"):
                edge = 3 if (limb, side) in (("right", "front"), ("left", "back")) else 0
                hem.line((edge, 1, edge, 3), fill=shade(color, TONE[side] - 25))
                hem.point((edge, 3), fill=shade(spec.trousers, TONE[side] - 6))


def draw_quilted_jacket(parts, spec, rng):
    color = spec.cloth
    for part in ("body", "right_arm", "left_arm"):
        for side in SIDES:
            face = parts[part][side]
            height = 12 if part == "body" else 10
            material(face, side, color, rng, stop=height)
            draw = ImageDraw.Draw(face)
            for y in (3, 6, 9):
                draw.line((0, y, face.width - 1, y), fill=shade(color, TONE[side] - 18))
                if y + 1 < height:
                    draw.line((0, y + 1, face.width - 1, y + 1), fill=shade(color, TONE[side] + 8))
    front = ImageDraw.Draw(parts["body"]["front"])
    front.line((3, 1, 3, 11), fill=shade(color, -27))
    for y in (3, 6, 9):
        front.line((2, y, 4, y), fill=shade(color, 16))
    front.line((0, 0, 2, 1), fill=shade("a68a70"))
    front.line((7, 0, 5, 1), fill=shade("a68a70"))


def draw_legwear(faces, spec, rng):
    for side in SIDES:
        face = faces[side]
        draw = ImageDraw.Draw(face)
        if spec.breeches:
            draw.line((0, 0, 1, 2, 2, 3), fill=shade(spec.trousers, TONE[side] + 22))
            draw.line((3, 0, 3, 2, 2, 3), fill=shade(spec.trousers, TONE[side] - 18))
        if spec.legwear == "shorts":
            material(face, side, spec.skin, rng, start=7, stop=10)
            draw.line((0, 6, 3, 6), fill=shade(spec.trousers, TONE[side] - 21))
        elif spec.legwear:
            material(face, side, spec.shoes, rng, start=4, stop=10)
            draw.line((0, 4, 3, 4), fill=shade(spec.shoes, TONE[side] + 23))
            draw.line((1, 5, 1, 9), fill=shade(spec.shoes, TONE[side] + 11))
            if spec.legwear == "leather_puttees":
                for y in (6, 8):
                    draw.line((0, y, 3, y), fill=shade(spec.shoes, TONE[side] - 19))
                if side != "back":
                    draw.point((2, 6), fill=shade("ad9271"))


def draw_belt_pouches(parts):
    for side in ("front", "back"):
        draw = ImageDraw.Draw(parts["body"][side])
        for x in (0, 6):
            draw.rectangle((x, 7, x + 1, 9), fill=shade("574b39", TONE[side]))
            draw.line((x, 7, x + 1, 7), fill=shade("8b7656", TONE[side]))
            draw.point((x + 1, 8), fill=shade("a0855b", TONE[side]))


def draw_shoulder_sling(parts, color):
    body = parts["body"]
    for side, ends in (("front", (1, 0, 6, 9)), ("back", (6, 0, 1, 9))):
        draw = ImageDraw.Draw(body[side])
        draw.line(ends, fill=shade(color, TONE[side] - 22), width=2)
        draw.line(ends, fill=shade(color, TONE[side] + 9))
    ImageDraw.Draw(body["right"]).point((3, 0), fill=shade(color, TONE["right"]))


def draw_satchel(parts, kit):
    color, strap = {
        "map_case": ("a27a53", "74583d"),
        "medical_bag": ("b3a68a", "8d806a"),
        "dispatch_bag": ("94825b", "887550"),
    }[kit]
    draw_hip_satchel(parts, color, strap)


def draw_hip_satchel(parts, color, strap):
    draw_shoulder_sling(parts, strap)
    body = parts["body"]
    for side, x in (("front", 5), ("back", 0)):
        draw = ImageDraw.Draw(body[side])
        draw.rectangle((x, 8, x + 2, 11), fill=shade(color, TONE[side] - 12))
        draw.line((x, 8, x + 2, 8), fill=shade(color, TONE[side] + 25))
        draw.point((x + 1, 9), fill=shade(color, TONE[side] - 40))
    profile = ImageDraw.Draw(body["left"])
    profile.rectangle((0, 7, 3, 11), fill=shade(color, -12))
    profile.line((0, 8, 3, 8), fill=shade(color, 24))
    profile.line((1, 8, 1, 10), fill=shade(color, -36))


def draw_bandolier(parts):
    draw_shoulder_sling(parts, "92704b")
    front = ImageDraw.Draw(parts["body"]["front"])
    for x, y in ((2, 2), (3, 4), (4, 6), (5, 8)):
        front.line((x, y, x + 1, y - 1), fill=shade("c3a370"))
        front.point((x + 1, y), fill=shade("584332"))
    front.rectangle((5, 9, 7, 11), fill=shade("78573c"))
    front.line((5, 9, 7, 9), fill=shade("a27a4d"))


def draw_twin_holsters(parts):
    for side in ("front", "back"):
        draw = ImageDraw.Draw(parts["body"][side])
        for edge, inner in ((0, 1), (7, 6)):
            draw.point((inner, 5), fill=shade("44413b", TONE[side]))
            draw.line((inner, 6, edge, 6), fill=shade("9b7960", TONE[side]))
            draw.rectangle((min(edge, inner), 7, max(edge, inner), 10), fill=shade("785035", TONE[side]))
            draw.line((edge, 8, edge, 11), fill=shade("976748", TONE[side]))
            draw.point((inner, 8), fill=shade("baa07b", TONE[side]))
    for limb, edge in (("right", 0), ("left", 3)):
        draw = ImageDraw.Draw(parts[f"{limb}_leg"]["front"])
        draw.line((edge, 0, edge, 2), fill=shade("785035"))
        draw = ImageDraw.Draw(parts["body"][limb])
        draw.rectangle((0, 7, 3, 11), fill=shade("664730", TONE[limb]))
        draw.line((0, 8, 3, 8), fill=shade("936a48", TONE[limb]))


def draw_rifle_sling(parts):
    draw_shoulder_sling(parts, "766044")
    draw = ImageDraw.Draw(parts["body"]["back"])
    draw.line((6, 0, 2, 7), fill=shade("3b4140"))
    draw.line((5, 1, 2, 7), fill=shade("665c4a"))
    draw.polygon(((2, 6), (3, 8), (2, 11), (0, 10)), fill=shade("774c32"))
    draw.line((1, 10, 2, 8), fill=shade("b08353"))
    draw.line((0, 10, 2, 11), fill=shade("38352c"))


def draw_stick_grenade(face, side, x, y):
    draw = ImageDraw.Draw(face)
    tone = TONE[side]
    draw.point((x + 1, y - 1), fill=shade("514735", tone))
    draw.rectangle((x, y, x + 1, y + 1), fill=shade("50533c", tone))
    draw.point((x, y), fill=shade("777960", tone))
    draw.line((x + 1, y + 2, x + 1, y + 4), fill=shade("9a7048", tone))
    draw.point((x + 1, y + 4), fill=shade("5c4937", tone))


def draw_rifleman_kit(parts):
    draw_rifle_sling(parts)
    body = parts["body"]
    draw_pouch(body["front"], 5, 7, 3, 4, "a29873")
    draw_pouch(body["left"], 0, 7, 2, 4, "928865")
    draw_stick_grenade(body["front"], "front", 0, 7)


def draw_squad_leader_kit(parts):
    draw_shoulder_sling(parts, "846c4e")
    body = parts["body"]
    for x, y in ((1, 1), (2, 3), (3, 5), (4, 7)):
        draw_pouch(body["front"], x, y, 2, 2, "a8976d")
    draw_stick_grenade(body["front"], "front", 0, 7)
    draw_stick_grenade(body["front"], "front", 6, 6)
    draw_stick_grenade(body["back"], "back", 4, 7)


def draw_c96_stock(parts):
    body, leg = parts["body"], parts["right_leg"]
    draw_holster(body, leg)
    profile = ImageDraw.Draw(body["right"])
    profile.line((1, 9, 2, 9), fill=shade("886343"))
    profile.line((2, 10, 3, 11), fill=shade("34332d"))
    # Keep enough of the wood stock visible when the arm covers the hip.
    for side, inner, outer in (("front", 1, 0), ("back", 2, 3)):
        draw = ImageDraw.Draw(leg[side])
        draw.line((inner, 0, inner, 3), fill=shade("9a6943", TONE[side]))
        draw.point((outer, 0), fill=shade("44372b", TONE[side]))


def draw_platoon_leader_kit(parts):
    draw_hip_satchel(parts, "a39e7c", "9b906c")
    draw_c96_stock(parts)


def draw_captain_kit(parts):
    draw_c96_stock(parts)
    body = parts["body"]
    draw_binoculars(body["front"])
    front = ImageDraw.Draw(body["front"])
    for x in (2, 5):
        front.point((x, 4), fill=shade("5f695e"))
        front.point((x, 6), fill=shade("788680"))
    # Hang the folio toward the back so both lower tunic pockets remain visible.
    strap = "69513b"
    front.line((7, 0, 7, 7), fill=shade(strap, TONE["front"]))
    ImageDraw.Draw(body["top"]).line((7, 0, 7, 3), fill=shade(strap, TONE["top"]))
    back = ImageDraw.Draw(body["back"])
    back.line((0, 0, 2, 7), fill=shade(strap, TONE["back"]), width=2)
    back.line((0, 0, 2, 7), fill=shade("8c6d4c"))
    back.polygon(((0, 7), (4, 7), (4, 10), (3, 11), (0, 11)), fill=shade("6e4b34"))
    back.rectangle((0, 7, 4, 8), fill=shade("a27a53"))
    back.line((0, 9, 3, 9), fill=shade("845e40"))
    for x in (1, 3):
        back.line((x, 8, x, 10), fill=shade("563e31"))
        back.point((x, 9), fill=shade("ba986a"))
    side = ImageDraw.Draw(body["left"])
    side.rectangle((2, 7, 3, 11), fill=shade("63452f"))
    side.line((2, 7, 3, 7), fill=shade("9b7550"))


def draw_red_scarf(parts):
    front = ImageDraw.Draw(parts["body"]["front"])
    front.line((1, 0, 3, 2, 4, 2, 6, 0), fill=shade("b74843"), width=2)
    front.line((3, 2, 2, 5), fill=shade("a53637"))
    front.line((4, 2, 5, 4), fill=shade("c84e46"))
    front.point((4, 2), fill=shade("df6b5b"))
    back = ImageDraw.Draw(parts["body"]["back"])
    back.polygon(((1, 0), (6, 0), (5, 2), (3, 3), (2, 2)), fill=shade("a73d3a"))
    back.line((2, 0, 5, 0), fill=shade("ce5d50"))


def draw_apron_and_pot(parts):
    body = parts["body"]
    apron = "c8ba9c"
    front = ImageDraw.Draw(body["front"])
    front.line((2, 0, 3, 2, 4, 2, 5, 0), fill=shade(apron, -18))
    front.polygon(((2, 2), (5, 2), (5, 6), (7, 8), (7, 11), (0, 11), (0, 8), (2, 6)), fill=shade(apron))
    front.line((2, 2, 5, 2), fill=shade(apron, 24))
    front.line((0, 8, 7, 8), fill=shade(apron, -22))
    front.rectangle((2, 9, 5, 10), fill=shade(apron, -29))
    front.line((2, 9, 5, 9), fill=shade(apron, 14))
    for side in ("left", "right", "back"):
        draw = ImageDraw.Draw(body[side])
        draw.line((0, 8, body[side].width - 1, 8), fill=shade(apron, TONE[side] - 13))
    back = ImageDraw.Draw(body["back"])
    back.line((1, 0, 2, 9), fill=shade("a58d69"))
    back.line((6, 0, 5, 9), fill=shade("a58d69"))
    back.ellipse((0, 2, 7, 9), fill=shade("363a3b"), outline=shade("292d2e"))
    back.ellipse((1, 3, 6, 8), fill=shade("2e3232"), outline=shade("5f6662"))
    back.arc((0, 2, 7, 9), 181, 310, fill=shade("8b8e85"))
    back.arc((1, 3, 6, 8), 52, 157, fill=shade("727973"))
    for x in (0, 7):
        back.line((x, 4, x, 6), fill=shade("252828"))
        back.point((x, 5), fill=shade("99988a"))


HEADWEAR = {"straw_hat": draw_gong_straw_hat, "towel": draw_head_towel, "fur_cap": draw_gong_fur_cap}
GUO_HEADWEAR = ("m35", "m1", "brodie", "peaked", "straw", "fur", "fedora")  # dispatched in build_skin
JACKETS = {"civilian": draw_civilian_jacket, "wool_overcoat": draw_wool_overcoat, "quilted": draw_quilted_jacket}
GONG_LEGWEAR = ("shorts", "riding_boots", "leather_puttees")
KITS = {
    "belt_pouches": draw_belt_pouches,
    "bandolier": draw_bandolier,
    "twin_holsters": draw_twin_holsters,
    "rifle_sling": draw_rifle_sling,
    "gong_rifleman": draw_rifleman_kit,
    "gong_squad_leader": draw_squad_leader_kit,
    "gong_platoon_leader": draw_platoon_leader_kit,
    "gong_captain": draw_captain_kit,
    "red_scarf": draw_red_scarf,
    "apron_and_pot": draw_apron_and_pot,
}
SATCHELS = ("map_case", "medical_bag", "dispatch_bag")


# 1936 infantry tabs compressed to three texels across. The patterns
# retain the rank marks, stripe count, and the general officer's gold ground.
COLLAR_1936 = {
    "sergeant": ("8b3b39", "4a5d70", "c6a063", ("*.*", "===", "...")),
    "captain": ("8b3b39", "c7a365", "e7c486", ("***", "...", "===")),
    "colonel": ("843834", "bd9851", "efce84", ("===", "...", "***", "===")),
    "lieutenant_general": ("b99a52", "b99a52", "f8dd92", ("...", "*.*", "...")),
}


def draw_1936_tabs(face, rank):
    ground, stripe, star, rows = COLLAR_1936[rank]
    colors = {".": shade(ground), "=": shade(stripe), "*": shade(star)}
    draw = ImageDraw.Draw(face)
    for y, row in enumerate(rows):
        for x, mark in enumerate(row):
            draw.point((x, y), fill=colors[mark])
            draw.point((7 - x, y), fill=colors[mark])


def draw_field_pack(body):
    front = ImageDraw.Draw(body["front"])
    for x in (1, 6):
        front.line((x, 2, x, 7), fill=shade("645039"))
        front.point((x, 5), fill=shade("a98e5b"))
    back = ImageDraw.Draw(body["back"])
    back.rectangle((1, 2, 6, 8), fill=shade("514331"))
    back.rectangle((2, 3, 5, 7), fill=shade("79704e"))
    back.line((2, 4, 5, 4), fill=shade("958456"))
    back.line((2, 6, 5, 6), fill=shade("65583e"))
    back.line(((0, 7), (0, 2), (1, 1), (6, 1), (7, 2), (7, 7)), fill=shade("93805a"))
    back.line((1, 2, 6, 2), fill=shade("aa9569"))
    for x in (1, 6):
        back.line((x, 1, x, 8), fill=shade("5a4833"))
        back.point((x, 5), fill=shade("af925c"))
    back.rectangle((5, 8, 7, 10), fill=shade("555b4e"))
    back.line((5, 8, 7, 8), fill=shade("838671"))
    back.line((6, 9, 6, 10), fill=shade("6b705e"))
    back.rectangle((0, 8, 2, 10), fill=shade("786845"))
    back.line((0, 8, 2, 8), fill=shade("988153"))


def draw_dadao(body):
    front = ImageDraw.Draw(body["front"])
    front.line((2, 1, 6, 9), fill=shade("82684d"))
    front.point((4, 5), fill=shade("b59a6b"))
    back = ImageDraw.Draw(body["back"])
    back.line((6, 1, 0, 10), fill=shade("80684d"))
    back.polygon(((5, 4), (7, 5), (5, 8), (3, 10), (1, 11), (0, 10), (1, 8)),
                 fill=shade("788581"), outline=shade("39423f"))
    back.line(((1, 10), (3, 9), (5, 7), (6, 5)), fill=shade("babdb0"))
    back.line((6, 0, 5, 4), fill=shade("544032"), width=2)
    back.point((6, 0), fill=shade("ae8959"))
    back.point((6, 2), fill=shade("96724e"))
    back.line((4, 3, 7, 5), fill=shade("a78a60"))


def draw_gloves(faces, color, rng):
    for side in SIDES:
        material(faces[side], side, color, rng, start=10)
        draw = ImageDraw.Draw(faces[side])
        draw.point((3, 11), fill=shade(color, TONE[side] - 15))
    material(faces["bottom"], "bottom", color, rng)


def draw_guo_boots(faces, color, rng):
    for side in SIDES:
        face = faces[side]
        tone = TONE[side]
        material(face, side, color, rng, start=4)
        draw = ImageDraw.Draw(face)
        draw.line((0, 4, 3, 4), fill=shade(color, tone + 20))
        draw.line((0, 5, 3, 5), fill=shade(color, tone - 11))
        draw.line((1, 6, 1, 9), fill=shade(color, tone + 12))
        draw.line((0, 11, 3, 11), fill=shade(color, tone - 19))
        if side == "front":
            draw.line((1, 10, 2, 10), fill=shade(color, tone + 19))


def draw_sandals(faces, spec, rng):
    for side in SIDES:
        face = faces[side]
        tone = TONE[side]
        material(face, side, spec.skin, rng, start=8, stop=11)
        draw = ImageDraw.Draw(face)
        draw.line((0, 11, 3, 11), fill=shade(spec.shoes, tone - 13))
        if side == "front":
            draw.line(((0, 9), (2, 10), (3, 9)), fill=shade(spec.shoes, tone + 30))
        else:
            draw.line((0, 9, 3, 8), fill=shade(spec.shoes, tone + 18))


def draw_patchwork(parts):
    for part, side, box, color in (
        ("body", "front", (0, 9, 2, 11), "a09272"),
        ("body", "back", (5, 3, 7, 6), "6a6252"),
        ("left_arm", "front", (0, 4, 2, 6), "a18c68"),
        ("right_arm", "back", (0, 4, 2, 6), "948363"),
        ("right_leg", "front", (1, 2, 3, 5), "99896c"),
        ("left_leg", "back", (0, 3, 2, 6), "8a7e67"),
    ):
        draw = ImageDraw.Draw(parts[part][side])
        x0, y0, x1, y1 = box
        draw.rectangle(box, fill=shade(color, TONE[side]), outline=shade(color, TONE[side] - 14))
        draw.point((x0, y0 + 1), fill=shade(color, TONE[side] + 22))
        draw.point((x1 - 1, y1), fill=shade(color, TONE[side] + 22))


def draw_cape(parts, rng):
    color = "454e41"
    jacket = parts["jacket"]
    for side in ("back", "left", "right", "top"):
        material(jacket[side], side, color, rng)
    front = ImageDraw.Draw(jacket["front"])
    back = ImageDraw.Draw(jacket["back"])
    for x, inner in ((0, 1), (7, 6)):
        front.line((x, 3, x, 11), fill=shade(color, 18))
        front.line((inner, 6, inner, 11), fill=shade("655142"))
        front.point((x, 3), fill=shade("c5a36b"))
    back.line((1, 1, 6, 1), fill=shade(color, 16))
    back.line((2, 2, 1, 11), fill=shade(color, 12))
    back.line((4, 2, 4, 11), fill=shade(color, -13))
    back.line((6, 3, 7, 11), fill=shade(color, 10))
    for limb, front_edge in (("right", 0), ("left", 3)):
        arm = parts[f"{limb}_arm"]
        material(arm["top"], "top", color, rng)
        for side in SIDES:
            material(arm[side], side, color, rng, stop=2 if side == "front" else 3)
        trouser = parts[f"{limb}_trouser"]
        for side in ("back", limb):
            face = trouser[side]
            material(face, side, color, rng, stop=4)
            draw = ImageDraw.Draw(face)
            draw.line((1, 0, 1, 2), fill=shade(color, TONE[side] + 12))
            draw.line((0, 3, 3, 3), fill=shade(color, TONE[side] - 16))
        front = ImageDraw.Draw(trouser["front"])
        front.line((front_edge, 0, front_edge, 3), fill=shade("655142"))


def draw_guo_trench_coat(parts, spec, rng):
    color = spec.cloth
    jacket = parts["jacket"]
    for side, face in jacket.items():
        material(face, side, color, rng)
    front = ImageDraw.Draw(jacket["front"])
    front.polygon(((2, 0), (5, 0), (4, 4), (3, 4)), fill=shade("d1c7ad"))
    front.line((3, 1, 4, 3), fill=shade("453e37"))
    front.line(((1, 0), (1, 2), (2, 3), (2, 4), (4, 5)), fill=shade(color, 27))
    front.line(((6, 0), (6, 2), (5, 3), (5, 4), (4, 6)), fill=shade(color, -25))
    front.line((0, 8, 7, 8), fill=shade(color, -34))
    front.line((3, 8, 4, 8), fill=shade("bc9b6d"))
    for y in (6, 10):
        front.point((2, y), fill=shade("68503c"))
        front.point((5, y), fill=shade("68503c"))
    back = ImageDraw.Draw(jacket["back"])
    back.line(((0, 2), (2, 3), (5, 3), (7, 2)), fill=shade(color, -23))
    back.line((0, 8, 7, 8), fill=shade(color, -33))
    for limb, vent in (("right", 0), ("left", 3)):
        for side in SIDES:
            face = parts[f"{limb}_trouser"][side]
            tone = TONE[side]
            material(face, side, color, rng, stop=6)
            draw = ImageDraw.Draw(face)
            draw.line((0, 5, 3, 5), fill=shade(color, tone - 21))
            if side == "back":
                draw.line((vent, 2, vent, 5), fill=shade(color, tone - 34))


def draw_pouch(face, x, y, width, height, color):
    draw = ImageDraw.Draw(face)
    end_x, end_y = x + width - 1, y + height - 1
    draw.rectangle((x, y, end_x, end_y), fill=shade(color, -10))
    draw.line((x, y, end_x, y), fill=shade(color, 14))
    draw.line((x, end_y, end_x, end_y), fill=shade(color, -25))
    draw.point((x + width // 2, y + 1), fill=shade(color, 32))


def draw_scabbard(body, leg):
    front = ImageDraw.Draw(body["front"])
    front.line((7, 6, 7, 8), fill=shade("503e32"))
    front.line((6, 9, 7, 9), fill=shade("b19863"))
    front.line((7, 10, 7, 11), fill=shade("534740"))
    ImageDraw.Draw(body["left"]).line((0, 9, 3, 9), fill=shade("8d714c"))
    ImageDraw.Draw(body["back"]).line((0, 9, 0, 11), fill=shade("5a4c3f"))
    for side, start, end in (("front", 3, 3), ("left", 0, 3), ("back", 0, 1)):
        draw = ImageDraw.Draw(leg[side])
        draw.line((start, 0, end, 7), fill=shade("484238", TONE[side]))
        draw.point((start, 0), fill=shade("8d7857", TONE[side]))
        draw.point((end, 7), fill=shade("877357", TONE[side]))


def draw_respirator(parts):
    hat = parts["hat"]
    for side in ("right", "left", "back"):
        ImageDraw.Draw(hat[side]).line((0, 5, 7, 5), fill=shade("3d3d33", TONE[side]))
    mask = ImageDraw.Draw(hat["front"])
    mask.polygon(((1, 3), (6, 3), (7, 5), (6, 6), (4, 7), (3, 7), (1, 6), (0, 5)), fill=shade("433f34"))
    for x in (1, 5):
        mask.rectangle((x, 3, x + 1, 4), fill=shade("7e826e"))
        mask.point((x, 3), fill=shade("a2a38c"))
        mask.point((x + 1, 4), fill=shade("343c38"))
    mask.rectangle((3, 6, 4, 7), fill=shade("272b26"))
    mask.point((3, 6), fill=shade("777964"))
    body = parts["body"]
    draw = ImageDraw.Draw(body["front"])
    draw.line((4, 0, 4, 2, 5, 3, 6, 4, 6, 6), fill=shade("36382e"), width=2)
    for point in ((4, 1), (5, 3), (6, 5)):
        draw.point(point, fill=shade("666b53"))
    draw_pouch(body["front"], 5, 6, 3, 5, "7e7859")
    draw_pouch(body["left"], 0, 6, 3, 5, "756d4f")
    draw_pouch(body["back"], 0, 6, 2, 5, "6d654b")


def draw_foliage(parts, rng):
    clusters = {
        "hat": {"top": ((1, 2), (4, 1), (6, 5), (2, 6)),
                "front": ((0, 2), (6, 1)), "back": ((1, 2), (4, 4), (6, 2)),
                "left": ((2, 2), (5, 4)), "right": ((2, 4), (5, 2))},
        "body": {"top": ((1, 2), (6, 2)), "front": ((0, 4), (6, 3)),
                 "back": ((1, 1), (4, 2), (6, 1), (2, 4), (5, 6), (1, 7))},
        "left_arm": {"front": ((1, 1), (2, 4)), "back": ((1, 3), (2, 6)), "left": ((1, 1), (2, 4))},
        "right_arm": {"front": ((1, 2), (1, 6)), "back": ((2, 1), (1, 5)), "right": ((2, 3), (2, 6))},
    }
    leaf_colors = ("68703f", "78804c", "4c5832", "8a8757", "555d3b")
    for part, sides in clusters.items():
        for side, anchors in sides.items():
            draw = ImageDraw.Draw(parts[part][side])
            for x, y in anchors:
                color = rng.choice(leaf_colors)
                direction = rng.choice((-1, 1))
                tone = TONE[side]
                draw.line((x - direction, y - 1, x, y, x + direction, y + 1), fill=shade(color, tone - 12))
                draw.point((x, y), fill=shade(color, tone + 12))
                draw.point((x + direction, y), fill=shade(color, tone + 4))


def draw_ri_trench_coat(parts, color, rng):
    front_face = parts["body"]["front"]
    material(front_face, "front", color, rng)
    front = ImageDraw.Draw(front_face)
    front.polygon(((2, 0), (5, 0), (4, 4), (3, 4)), fill=shade("b7aba0"))
    front.line((3, 1, 3, 4), fill=shade("44413d"))
    front.line((1, 0, 0, 2, 2, 3, 1, 4, 3, 6), fill=shade(color, 17))
    front.line((6, 0, 7, 2, 5, 3, 6, 4, 4, 6), fill=shade(color, 21))
    front.line((4, 5, 4, 11), fill=shade(color, -19))
    draw_belt(parts["body"], "wide")
    for x in (2, 5):
        for y in (6, 10):
            front.point((x, y), fill=shade("38332e"))
    for limb in ("left", "right"):
        for side, face in parts[f"{limb}_leg"].items():
            if side not in SIDES:
                continue
            material(face, side, color, rng, stop=5)
            draw = ImageDraw.Draw(face)
            tone = TONE[side]
            draw.line((0, 4, 3, 4), fill=shade(color, tone - 23))
            if side in ("front", "back"):
                x = 0 if (limb == "left") == (side == "front") else 3
                draw.line((x, 0, x, 4), fill=shade(color, tone - 18))


def draw_ri_kit(parts, spec, rng):
    body = parts["body"]
    front, back = ImageDraw.Draw(body["front"]), ImageDraw.Draw(body["back"])
    if spec.kit == "rifleman":
        draw_pouch(body["front"], 0, 7, 3, 4, "69523a")
        draw_pouch(body["back"], 5, 7, 3, 4, "6c6245")
    elif spec.kit in ("sergeant", "police"):
        draw_pouch(body["back"], 5, 7, 3, 5, "5e4937")
        if spec.kit == "sergeant":
            draw_pouch(body["front"], 0, 7, 3, 5, "72553d")
    elif spec.kit in ("sword", "colonel"):
        draw_scabbard(body, parts["left_leg"])
        if spec.kit == "colonel":
            ImageDraw.Draw(parts["head"]["front"]).line((2, 6, 5, 6), fill=shade(spec.hair, 3))
            draw_pouch(body["back"], 4, 7, 4, 5, "735037")
    elif spec.kit == "general":
        for x, color in enumerate(("9c5245", "c3a674", "657c72"), start=5):
            front.point((x, 3), fill=shade(color))
        front.point((3, 5), fill=shade("ba9a55"))
        front.point((3, 9), fill=shade("ba9a55"))
        draw_pouch(body["back"], 5, 8, 3, 4, "504133")
    elif spec.kit == "machine_gunner":
        for x in (0, 5):
            front.line((x, 3, x, 7), fill=shade("56503b"))
            back.line((x + 1, 0, x + 1, 8), fill=shade("5d5239"))
            draw_pouch(body["front"], x, 6, 3, 5, "756244")
        draw_pouch(body["back"], 1, 3, 6, 6, "746343")
        back.line((1, 5, 6, 5), fill=shade("574b36"))
        back.line((2, 5, 2, 8), fill=shade("a28c62"))
        back.line((5, 5, 5, 8), fill=shade("a28c62"))
    elif spec.kit == "respirator":
        draw_respirator(parts)
    elif spec.kit == "foliage":
        draw_foliage(parts, rng)
    elif spec.kit == "trench_coat":
        draw_ri_trench_coat(parts, spec.cloth, rng)
    elif spec.kit == "dog_lead":
        front.line((0, 3, 1, 4, 4, 5, 6, 8), fill=shade("563d2c"))
        front.line((2, 4, 4, 5), fill=shade("a58255"))
        front.point((6, 7), fill=shade("bfab7a"))
        back.line((7, 2, 4, 4, 2, 5), fill=shade("654c34"))
        back.ellipse((1, 4, 5, 9), outline=shade("936b43"))
        back.ellipse((2, 5, 4, 8), outline=shade("b28b5d"))
        back.point((3, 9), fill=shade("c6ae78"))
        draw_pouch(body["front"], 0, 8, 3, 4, "79634c")
    else:
        raise ValueError(f"unknown kit {spec.kit!r}")


RI_KITS = ("rifleman", "sergeant", "police", "sword", "colonel", "general",
           "machine_gunner", "respirator", "foliage", "trench_coat", "dog_lead")


def build_skin(camp, unit, spec, scale=1):
    if scale not in SKIN_SCALES:
        raise ValueError(f"skin scale must be 1, 2 or 4, got {scale!r}")
    if scale == 1:
        return build_classic_skin(camp, unit, spec)
    painter = load_hd_painter()
    rank = painter.rank_style(camp, unit, spec)
    image = build_classic_skin(camp, unit, spec, draw_tabs=rank is None)
    detail = partial(spec.hd_details, hd=painter) if spec.hd_details else None
    return painter.refine_skin(image, camp, unit, spec, scale, UV, TONE, rank=rank, paint_details=detail)


@cache
def load_hd_painter():
    # Keep the script entry point usable with Python's isolated mode (-I).
    return SimpleNamespace(**runpy.run_path(str(TOOLS / "skin_hd.py")))


def build_classic_skin(camp, unit, spec, draw_tabs=True):
    rng = random.Random(f"beatjap/soldier/v1/{camp}/{unit}")
    image = Image.new("RGBA", (64, 64))
    parts = {part: {side: image.crop(box) for side, box in faces.items()}
             for part, faces in UV.items()}

    draw_head(parts["head"], spec, rng)
    if spec.sunglasses:
        draw_sunglasses(parts["head"]["front"], spec)
    if spec.civilian:
        draw_translator_face(parts["head"], spec)
    if spec.headwear in HEADWEAR:
        HEADWEAR[spec.headwear](parts["hat"], spec.cap, rng)
    elif spec.headgear:
        draw_ri_headgear(parts, spec, rng)
    elif spec.cap:
        hat = parts["hat"]
        match spec.headwear:
            case "m35" | "m1" | "brodie":
                draw_helmet(hat, spec.cap, spec.headwear, rng)
            case "peaked":
                draw_guo_peaked_cap(hat, spec, rng)
            case "straw":
                draw_guo_straw_hat(hat, spec.cap, rng)
            case "fur":
                draw_guo_fur_cap(hat, spec.cap, rng)
            case "fedora":
                draw_guo_fedora(hat, spec.cap, rng)
            case None:
                CAP_STYLES[spec.cap_style](hat, spec.cap, rng)
            case _:
                raise ValueError(f"unknown headwear: {spec.headwear!r}")
    body = parts["body"]
    if spec.civilian:
        draw_suit(body, spec, rng)
    else:
        draw_tunic(body, spec, rng)
    for side in ("right", "left"):
        draw_arm(parts[f"{side}_arm"], spec, rng)
        leg = parts[f"{side}_leg"]
        draw_leg(leg, spec, rng)
        if spec.breeches or spec.legwear in GONG_LEGWEAR:
            draw_legwear(leg, spec, rng)
        if spec.gloves:
            draw_gloves(parts[f"{side}_arm"], spec.gloves, rng)
        if spec.legwear == "boots":
            draw_guo_boots(leg, spec.shoes, rng)
        elif spec.legwear == "sandals":
            draw_sandals(leg, spec, rng)
        if spec.tall_boots:
            draw_tall_boots(leg, spec.shoes, rng)
        if spec.boots:
            draw_wei_boots(leg, spec.shoes, rng)
    if spec.jacket:
        JACKETS[spec.jacket](parts, spec, rng)
    if spec.belt:
        draw_belt(body, spec.belt)
    if draw_tabs and spec.collar_rank:
        draw_collar_rank(body["front"], camp, spec.collar_rank)
    if spec.armband:
        draw_armband(parts["left_sleeve"], spec.armband, spec.armband_ink)
    if spec.kit in SATCHELS:
        draw_satchel(parts, spec.kit)
    elif spec.kit in KITS:
        KITS[spec.kit](parts)
    if spec.binoculars:
        draw_binoculars(body["front"], strap_top=3 if spec.collar_rank == "lieutenant" else 1)
    if spec.holster:
        draw_holster(body, parts["right_leg"])
    if spec.kit in RI_KITS:
        draw_ri_kit(parts, spec, rng)
    if spec.back_gear == "field_pack":
        draw_field_pack(body)
    elif spec.back_gear == "dadao":
        draw_dadao(body)
    if draw_tabs and spec.collar_1936:
        draw_1936_tabs(body["front"], spec.collar_1936)
    if spec.patchwork:
        draw_patchwork(parts)
    if spec.outerwear == "cape":
        draw_cape(parts, rng)
    elif spec.outerwear == "trench":
        draw_guo_trench_coat(parts, spec, rng)

    for part, faces in parts.items():
        for side, face in faces.items():
            image.paste(face, UV[part][side][:2])
    return image


def render_flat(image, side, scale=8, resample=Image.Resampling.NEAREST):
    texture_scale = image.width // 64
    view = Image.new("RGBA", (16 * texture_scale, 32 * texture_scale))

    def place(part, x, y, overlay=False):
        face = image.crop(tuple(value * texture_scale for value in UV[part][side]))
        position = (x * texture_scale, y * texture_scale)
        if overlay:
            view.alpha_composite(face, position)
        else:
            view.paste(face, position)

    place("head", 4, 0)
    place("hat", 4, 0, overlay=True)
    place("body", 4, 8)
    place("jacket", 4, 8, overlay=True)
    for limb, arm_x, leg_x in (("right", 0, 4), ("left", 12, 8)):
        if side == "back":
            arm_x, leg_x = 12 - arm_x, 12 - leg_x
        place(f"{limb}_arm", arm_x, 8)
        place(f"{limb}_leg", leg_x, 20)
        place(f"{limb}_trouser", leg_x, 20, overlay=True)
        if limb == "left":
            place("left_sleeve", arm_x, 8, overlay=True)
    return view.resize((16 * scale, 32 * scale), resample)


def render_patch(image, scale=8):
    texture_scale = image.width // 64
    patch = Image.new("RGBA", (12 * texture_scale, 12 * texture_scale))
    for index, side in enumerate(PATCH_SIDES):
        box = UV["left_sleeve"][side]
        patch.paste(image.crop(tuple(value * texture_scale for value in box)), (index * 4 * texture_scale, 0))
    bounds = patch.getbbox()
    if not bounds:
        return Image.new("RGBA", (12 * scale, PATCH_HEIGHT * scale))
    patch = patch.crop((0, bounds[1], patch.width, bounds[3]))
    return patch.resize((12 * scale, round(patch.height * scale / texture_scale)), Image.Resampling.NEAREST)


def preview_sheet(skins, scale=8, columns=3):
    view_w, view_h = 16 * scale, 32 * scale
    card_w, card_h, gap, header = 2 * view_w + 58, view_h + 134, 16, 70
    columns = min(columns, len(skins))
    rows = (len(skins) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * (card_w + gap) + gap, header + rows * (card_h + gap)), "#1b2223")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=20)
    unit_font = ImageFont.load_default(size=16)
    label = ImageFont.load_default(size=11)
    ink, muted = "#e4e2d6", "#b2bdb7"
    draw.text((gap + 4, 17), "BEATJAP SOLDIER SKINS", fill=ink, font=title)
    sizes = " / ".join(f"{size} x {size}" for size in sorted({image.width for _, _, image, _ in skins}))
    draw.text((gap + 4, 44), f"{sizes} textures  /  {scale}x front and back", fill=muted, font=label)
    for index, (camp, unit, image, has_patch) in enumerate(skins):
        x = gap + index % columns * (card_w + gap)
        y = header + index // columns * (card_h + gap)
        draw.rounded_rectangle((x, y, x + card_w - 1, y + card_h - 1), radius=8, fill="#293132")
        name = f"{camp.upper()} / {unit.removeprefix(f'{camp}_').replace('_', ' ').upper()}"
        draw.text((x + 16, y + 13), name, fill=ink, font=unit_font)
        draw.line((x + 16, y + 39, x + card_w - 16, y + 39), fill="#465152")
        for dx, side in ((17, "front"), (view_w + 41, "back")):
            center = x + dx + view_w // 2
            draw.text((center, y + 47), side.upper(), fill=muted, font=label, anchor="mt")
            view = render_flat(image, side, scale)
            sheet.paste(view, (x + dx, y + 63), view)
            draw.line((center - 34, y + view_h + 64, center + 34, y + view_h + 64), fill="#465152")
        if has_patch:
            patch = render_patch(image, scale)
            sheet.paste(patch, (x + 20, y + view_h + 76), patch)
            draw.text((x + 31 + patch.width, y + view_h + 76 + (patch.height - 12) // 2),
                      "ARM PATCH / FLAT", fill=muted, font=label)
        elif unit == "japanese_soldier":
            draw.text((x + 20, y + view_h + 76), "HAND-DRAWN REFERENCE", fill=muted, font=label)
    return sheet


def guo_preview_sheet(skins):
    scale = 6
    gap, header, card_w = 12, 64, 222
    central = [skin for skin in skins if skin[1].startswith("central_")]
    others = [skin for skin in skins if not skin[1].startswith("central_")]
    rows = [group[i:i + 6] for group in (central, others) for i in range(0, len(group), 6)]
    row_heights = [247 + 44 * any(skin[3] for skin in row) for row in rows]
    width = max(map(len, rows)) * (card_w + gap) + gap
    sheet = Image.new("RGB", (width, header + sum(row_heights) + gap * len(rows)), "#202625")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=21)
    name_font = ImageFont.load_default(size=15)
    label = ImageFont.load_default(size=11)
    ink, muted = "#eee8d8", "#b6bfb5"
    draw.text((gap, 12), "NATIONALIST FORCES", fill=ink, font=title)
    draw.text((gap, 41), "BEATJAP  /  6x FRONT AND BACK", fill=muted, font=label)
    y = header
    for row, card_h in zip(rows, row_heights):
        x = (width - len(row) * (card_w + gap) + gap) // 2
        for _, unit, skin, has_patch in row:
            draw.rounded_rectangle((x, y, x + card_w - 1, y + card_h - 1), radius=7, fill="#343e3b")
            draw.text((x + card_w // 2, y + 11), unit.replace("_", " ").title(),
                      anchor="mt", fill=ink, font=name_font)
            draw.line((x + 12, y + 31, x + card_w - 12, y + 31), fill="#58635b")
            for dx, side in ((10, "front"), (116, "back")):
                draw.text((x + dx + 48, y + 38), side.upper(), anchor="mt", fill=muted, font=label)
                view = render_flat(skin, side, scale)
                sheet.paste(view, (x + dx, y + 51), view)
            if has_patch:
                patch = render_patch(skin, scale)
                sheet.paste(patch, (x + 22, y + 249), patch)
                draw.text((x + 105, y + 261), "ARM PATCH / FLAT", fill=muted, font=label)
            x += card_w + gap
        y += card_h + gap
    return sheet


def load_hd_units(camp):
    """Return {unit: detail callback or None} for units a camp renders at 128px by default.

    Each tools/skins/<camp>_hd*.py module defines HD = {unit_id: callback or None}.
    Listed units are written at scale 2 when --scale is omitted, and a non-None
    callback replaces that unit's hd_details. Several modules per camp are allowed
    (e.g. gong_hd_balu.py and gong_hd_local.py), but each unit may be claimed once.
    """
    units = {}
    for path in sorted((TOOLS / "skins").glob(f"{camp}_hd*.py")):
        for unit, callback in runpy.run_path(str(path)).get("HD", {}).items():
            if unit in units:
                raise ValueError(f"{path.name}: {camp}/{unit} is already claimed by another HD module")
            units[unit] = callback
    return units


def load_specs(camp):
    path = TOOLS / "skins" / f"{camp}.py"
    hd_units = load_hd_units(camp)
    for unit, fields in runpy.run_path(str(path))["SKINS"].items():
        if not re.fullmatch(r"[a-z0-9_]+", unit):
            raise ValueError(f"{camp}: invalid unit ID {unit!r}")
        spec = Uniform(**fields)
        if hd_units.get(unit):
            spec = replace(spec, hd_details=hd_units[unit])
        if spec.pockets not in (2, 4):
            raise ValueError(f"{camp}/{unit}: pockets must be 2 or 4")
        if spec.belt not in (None, "leather", "wide", "sam_browne"):
            raise ValueError(f"{camp}/{unit}: unknown belt {spec.belt!r}")
        if spec.cap_style not in CAP_STYLES:
            raise ValueError(f"{camp}/{unit}: unknown cap style {spec.cap_style!r}")
        if spec.collar_rank and spec.collar_rank not in COLLAR_TABS.get(camp, {}):
            raise ValueError(f"{camp}/{unit}: unsupported collar rank {spec.collar_rank!r}")
        if spec.armband and (len(spec.armband) != PATCH_HEIGHT
                             or any(not re.fullmatch(r"[.#]{12}", row) for row in spec.armband)):
            raise ValueError(f"{camp}/{unit}: armband needs six rows of twelve '.' or '#' pixels")
        if spec.headwear and (spec.headwear not in (*HEADWEAR, *GUO_HEADWEAR) or not spec.cap):
            raise ValueError(f"{camp}/{unit}: special headwear needs a known type and a cap color")
        if spec.jacket and spec.jacket not in JACKETS:
            raise ValueError(f"{camp}/{unit}: unknown jacket {spec.jacket!r}")
        if spec.legwear not in (None, *GONG_LEGWEAR, "boots", "sandals"):
            raise ValueError(f"{camp}/{unit}: unknown legwear {spec.legwear!r}")
        if spec.kit and spec.kit not in KITS and spec.kit not in SATCHELS and spec.kit not in RI_KITS:
            raise ValueError(f"{camp}/{unit}: unknown kit {spec.kit!r}")
        yield unit, spec
    unknown = set(hd_units) - set(runpy.run_path(str(path))["SKINS"])
    if unknown:
        raise ValueError(f"{camp}: HD modules list unknown units {sorted(unknown)}")


def save_png(image, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    # A same-directory temporary file prevents readers from seeing a partial PNG.
    temp = NamedTemporaryFile(dir=path.parent, prefix=f".{path.stem}-", suffix=".tmp", delete=False)
    try:
        with temp:
            image.save(temp, format="PNG")
        Path(temp.name).replace(path)
    finally:
        Path(temp.name).unlink(missing_ok=True)


def hd_output(scale):
    return COMPARE / "skin_hd" / str(64 * scale)


def pilot_sheet(rows, far=False):
    # 1.875 blocks at 10 blocks, viewed through a 70-degree vertical FOV at
    # 480 px viewport height, projects to roughly 64 px on the image plane.
    view_scale = 2 if far else 6
    view_w, view_h = 16 * view_scale, 32 * view_scale
    left, top, gap = 168, 91, 12
    card_w, card_h = (146 if far else 2 * view_w + 32), view_h + 34
    detail_x = left + 2 * (card_w + gap)
    detail_w = 146
    width = detail_x if far else detail_x + detail_w + gap
    sheet = Image.new("RGB", (width, top + len(rows) * (card_h + gap)), "#202826")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=23)
    body = ImageFont.load_default(size=15)
    small = ImageFont.load_default(size=11)
    ink, muted, label, ground = "#ede9d9", "#b9c7bc", "#303b36", "#c1c5b7"
    resample = Image.Resampling.BOX if far else Image.Resampling.NEAREST
    draw.text((16, 11), "BEATJAP / SOLDIER SKINS", font=title, fill=ink)
    subtitle = ("10-block estimate  /  64 px tall at 480p and 70° vertical FOV"
                if far else "Front and back at the same size  /  192 px character height")
    draw.text((17, 44), subtitle, font=small, fill=muted)
    draw.line((16, 64, sheet.width - gap, 64), fill="#53605a")
    for column, size in enumerate((64, 128)):
        x = left + column * (card_w + gap)
        heading = "64 x 64  Original" if size == 64 else "128 x 128  HD"
        draw.text((x + card_w // 2, 72), heading, font=small, fill=ink, anchor="mt")
    if not far:
        draw.text((detail_x + detail_w // 2, 72), "HD UV details", font=small, fill=ink, anchor="mt")

    for row, (name, role, original, hd, detail_name, detail) in enumerate(rows):
        y = top + row * (card_h + gap)
        draw.text((17, y + 16), name, font=body, fill=ink)
        draw.text((17, y + 39), role, font=small, fill=muted)
        for column, skin in enumerate((original, hd)):
            x = left + column * (card_w + gap)
            draw.rectangle((x, y, x + card_w - 1, y + card_h - 1), fill=ground)
            for side, center in (("front", x + card_w // 4), ("back", x + 3 * card_w // 4)):
                view = render_flat(skin, side, view_scale, resample)
                sheet.paste(view, (center - view_w // 2, y + 9), view)
                draw.text((center, y + view_h + 17), side.upper(), font=small, fill=label, anchor="mt")
        if not far:
            draw.rectangle((detail_x, y, detail_x + detail_w - 1, y + card_h - 1), fill="#353f39")
            enlarged = detail.resize((detail.width * 8, detail.height * 8), Image.Resampling.NEAREST)
            center = detail_x + detail_w // 2
            sheet.paste(enlarged, (center - enlarged.width // 2, y + (card_h - 23 - enlarged.height) // 2), enlarged)
            draw.text((center, y + card_h - 20), detail_name, fill=ink, font=small, anchor="mt")
    return sheet


def build_pilot():
    rows = []
    for (camp, unit), (name, role, detail_spec) in PILOT.items():
        spec = dict(load_specs(camp))[unit]
        original = build_skin(camp, unit, spec, scale=1)
        hd = build_skin(camp, unit, spec, scale=2)
        detail_name, part, side, box = detail_spec
        u, v, _, _ = UV[part][side]
        x0, y0, x1, y1 = box
        detail = hd.crop(tuple(round(value * 2) for value in (u + x0, v + y0, u + x1, v + y1)))
        rows.append((name, role, original, hd, detail_name, detail))
    for (camp, unit), (_, _, _, hd, _, _) in zip(PILOT, rows):
        save_png(hd, OUTPUT / camp / f"{unit}.png")
    save_png(pilot_sheet(rows), PREVIEW.with_name("skin_hd_v2.png"))
    save_png(pilot_sheet(rows, far=True), PREVIEW.with_name("skin_hd_v2_far.png"))
    print("Updated 3 soldier textures to 128 x 128 and wrote both sheets in _preview.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camp", choices=CAMPS, help="load only this camp's spec")
    parser.add_argument("--unit", help="generate only this unit ID")
    parser.add_argument("--scale", type=int, choices=SKIN_SCALES,
                        help="write an explicit resolution to _compare/skin_hd (default: shipped resolutions)")
    parser.add_argument("--pilot", action="store_true",
                        help="write the three 128px samples in place and both comparison sheets")
    parser.add_argument("--preview", action="store_true",
                        help="write _preview/skins.png (skins_guo.png / skins_ri.png for --camp guo / ri)")
    args = parser.parse_args()
    if args.pilot:
        if args.camp or args.unit or args.preview or args.scale is not None:
            parser.error("--pilot already selects the units, resolution and comparison sheets")
        build_pilot()
        return
    camps = (args.camp,) if args.camp else CAMPS
    selected = [(camp, unit, spec) for camp in camps for unit, spec in load_specs(camp)
                if args.unit is None or args.unit == unit]
    hd_default = {(camp, unit) for camp in camps for unit in load_hd_units(camp)} | set(PILOT)
    if args.unit and not selected:
        parser.error(f"unknown unit: {args.unit}")

    output = OUTPUT if args.scale is None else hd_output(args.scale)
    previews = []
    for camp, unit, spec in selected:
        scale = args.scale if args.scale is not None else (2 if (camp, unit) in hd_default else 1)
        image = build_skin(camp, unit, spec, scale)
        save_png(image, output / camp / f"{unit}.png")
        if args.preview:
            previews.append((camp, unit, image, bool(spec.armband)))
    if previews:
        if args.scale is not None:
            save_png(preview_sheet(previews, scale=6), output / "preview.png")
        elif args.camp == "guo":
            save_png(guo_preview_sheet(previews), PREVIEW.with_name("skins_guo.png"))
        elif args.camp == "ri" and args.unit is None:
            with Image.open(OUTPUT.parent / "japanese_soldier.png") as legacy:
                previews.append(("ri", "japanese_soldier", legacy.convert("RGBA"), False))
            save_png(preview_sheet(previews, scale=6, columns=4), RI_PREVIEW)
        else:
            save_png(preview_sheet(previews), PREVIEW)
    print(f"Generated {len(selected)} soldier skin(s).")


if __name__ == "__main__":
    main()
