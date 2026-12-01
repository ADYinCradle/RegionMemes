"""Generate Beatjap's classic 64×64 soldier skins with Pillow.

Run from the worktree: python -I beatjap/tools/skin_assets.py --preview
Use --camp to build one spec file independently, or --unit to select one row.
Each camp's SKINS maps unit IDs to keyword arguments for Uniform (one row per unit).
"""

import argparse
import random
import re
import runpy
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Optional

from PIL import Image, ImageDraw, ImageFont


TOOLS = Path(__file__).resolve().parent
OUTPUT = TOOLS.parent / "src/main/resources/assets/beatjap/textures/entity/soldier"
PREVIEW = TOOLS.parents[1] / "_preview/skins.png"
RI_PREVIEW = PREVIEW.with_name("skins_ri.png")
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
    headgear: Optional[str] = None  # field, helmet, service, fedora
    neck_flap: Optional[str] = None
    kit: Optional[str] = None
    tall_boots: bool = False
    armband_ink: str = "44453d"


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
# and pants shells are present. We paint the hat and sleeve patch shells.
UV = {
    "head": cube_uv(0, 0, 8, 8, 8),
    "hat": cube_uv(32, 0, 8, 8, 8),
    "body": cube_uv(16, 16, 8, 12, 4),
    "right_arm": cube_uv(40, 16, 4, 12, 4),
    "left_arm": cube_uv(32, 48, 4, 12, 4),
    "right_leg": cube_uv(0, 16, 4, 12, 4),
    "left_leg": cube_uv(16, 48, 4, 12, 4),
    "left_sleeve": cube_uv(48, 48, 4, 12, 4),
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


def draw_trench_coat(parts, color, rng):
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
        draw_trench_coat(parts, spec.cloth, rng)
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


def build_skin(camp, unit, spec):
    rng = random.Random(f"beatjap/soldier/v1/{camp}/{unit}")
    image = Image.new("RGBA", (64, 64))
    parts = {part: {side: image.crop(box) for side, box in faces.items()}
             for part, faces in UV.items()}

    draw_head(parts["head"], spec, rng)
    if spec.headgear:
        draw_ri_headgear(parts, spec, rng)
    elif spec.cap:
        draw_cap(parts["hat"], spec.cap, rng)
    body = parts["body"]
    draw_tunic(body, spec, rng)
    for side in ("right", "left"):
        draw_arm(parts[f"{side}_arm"], spec, rng)
        leg = parts[f"{side}_leg"]
        draw_leg(leg, spec, rng)
        if spec.tall_boots:
            draw_tall_boots(leg, spec.shoes, rng)
    if spec.belt:
        draw_belt(body, spec.belt)
    if spec.collar_rank:
        draw_collar_rank(body["front"], camp, spec.collar_rank)
    if spec.armband:
        draw_armband(parts["left_sleeve"], spec.armband, spec.armband_ink)
    if spec.binoculars:
        draw_binoculars(body["front"], strap_top=3 if spec.collar_rank == "lieutenant" else 1)
    if spec.holster:
        draw_holster(body, parts["right_leg"])
    if spec.kit:
        draw_ri_kit(parts, spec, rng)

    for part, faces in parts.items():
        for side, face in faces.items():
            image.paste(face, UV[part][side][:2])
    return image


def render_flat(image, side, scale=8):
    view = Image.new("RGBA", (16, 32))
    view.paste(image.crop(UV["head"][side]), (4, 0))
    view.alpha_composite(image.crop(UV["hat"][side]), (4, 0))
    view.paste(image.crop(UV["body"][side]), (4, 8))
    for limb, arm_x, leg_x in (("right", 0, 4), ("left", 12, 8)):
        if side == "back":
            arm_x, leg_x = 12 - arm_x, 12 - leg_x
        view.paste(image.crop(UV[f"{limb}_arm"][side]), (arm_x, 8))
        view.paste(image.crop(UV[f"{limb}_leg"][side]), (leg_x, 20))
        if limb == "left":
            view.alpha_composite(image.crop(UV["left_sleeve"][side]), (arm_x, 8))
    return view.resize((view.width * scale, view.height * scale), Image.Resampling.NEAREST)


def render_patch(image, scale=8):
    patch = Image.new("RGBA", (12, PATCH_HEIGHT))
    for index, side in enumerate(PATCH_SIDES):
        u, v, _, _ = UV["left_sleeve"][side]
        patch.paste(image.crop((u, v + PATCH_Y, u + 4, v + PATCH_Y + PATCH_HEIGHT)), (index * 4, 0))
    return patch.resize((patch.width * scale, patch.height * scale), Image.Resampling.NEAREST)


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
    draw.text((gap + 4, 44), f"64 x 64 textures  /  {scale}x front and back", fill=muted, font=label)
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


def load_specs(camp):
    path = TOOLS / "skins" / f"{camp}.py"
    for unit, fields in runpy.run_path(str(path))["SKINS"].items():
        if not re.fullmatch(r"[a-z0-9_]+", unit):
            raise ValueError(f"{camp}: invalid unit ID {unit!r}")
        spec = Uniform(**fields)
        if spec.pockets not in (2, 4):
            raise ValueError(f"{camp}/{unit}: pockets must be 2 or 4")
        if spec.belt not in (None, "leather", "wide", "sam_browne"):
            raise ValueError(f"{camp}/{unit}: unknown belt {spec.belt!r}")
        if spec.collar_rank and spec.collar_rank not in COLLAR_TABS.get(camp, {}):
            raise ValueError(f"{camp}/{unit}: unsupported collar rank {spec.collar_rank!r}")
        if spec.armband and (len(spec.armband) != PATCH_HEIGHT
                             or any(not re.fullmatch(r"[.#]{12}", row) for row in spec.armband)):
            raise ValueError(f"{camp}/{unit}: armband needs six rows of twelve '.' or '#' pixels")
        yield unit, spec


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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camp", choices=CAMPS, help="load only this camp's spec")
    parser.add_argument("--unit", help="generate only this unit ID")
    parser.add_argument("--preview", action="store_true", help="write _preview/skins.png or the full camp sheet for ri")
    args = parser.parse_args()
    camps = (args.camp,) if args.camp else CAMPS
    selected = [(camp, unit, spec) for camp in camps for unit, spec in load_specs(camp)
                if args.unit is None or args.unit == unit]
    if args.unit and not selected:
        parser.error(f"unknown unit: {args.unit}")

    previews = []
    for camp, unit, spec in selected:
        image = build_skin(camp, unit, spec)
        save_png(image, OUTPUT / camp / f"{unit}.png")
        if args.preview:
            previews.append((camp, unit, image, bool(spec.armband)))
    if previews:
        if args.camp == "ri" and args.unit is None:
            with Image.open(OUTPUT.parent / "japanese_soldier.png") as legacy:
                previews.append(("ri", "japanese_soldier", legacy.convert("RGBA"), False))
            save_png(preview_sheet(previews, scale=6, columns=4), RI_PREVIEW)
        else:
            save_png(preview_sheet(previews), PREVIEW)
    print(f"Generated {len(selected)} soldier skin(s).")


if __name__ == "__main__":
    main()
