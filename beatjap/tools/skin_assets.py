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
    collar_rank: Optional[str] = None  # camp-specific rank tabs
    holster: bool = False
    binoculars: bool = False
    cap_style: str = "field"  # field, peaked, fedora
    boots: bool = False
    civilian: bool = False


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


def draw_peaked_cap(faces, color, rng):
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


def draw_fedora(faces, color, rng):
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


CAP_STYLES = {"field": draw_cap, "peaked": draw_peaked_cap, "fedora": draw_fedora}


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
           "general": ("9d3f36", "e9c87d", ("##", "#."))},
    "wei": {"junior": ("713c31", "c9a769", (".#", "#."))},
}


def draw_collar_rank(face, camp, rank):
    ground, braid, pixels = COLLAR_TABS[camp][rank]
    draw = ImageDraw.Draw(face)
    for y, row in enumerate(pixels):
        for x, mark in enumerate(row):
            color = braid if mark == "#" else ground
            draw.point((1 + x, y), fill=shade(color))
            draw.point((6 - x, y), fill=shade(color))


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


def draw_binoculars(face):
    draw = ImageDraw.Draw(face)
    draw.line((2, 1, 3, 4), fill=shade("443c30"))
    draw.line((5, 1, 4, 4), fill=shade("443c30"))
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


def draw_armband(faces, pixels):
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
                faces[side].putpixel((x % 4, y), (*shade("44453d", TONE[side]), 255))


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


def draw_boots(faces, color, rng):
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


def build_skin(camp, unit, spec):
    rng = random.Random(f"beatjap/soldier/v1/{camp}/{unit}")
    image = Image.new("RGBA", (64, 64))
    parts = {part: {side: image.crop(box) for side, box in faces.items()}
             for part, faces in UV.items()}

    draw_head(parts["head"], spec, rng)
    if spec.civilian:
        draw_translator_face(parts["head"], spec)
    if spec.cap:
        CAP_STYLES[spec.cap_style](parts["hat"], spec.cap, rng)
    body = parts["body"]
    if spec.civilian:
        draw_suit(body, spec, rng)
    else:
        draw_tunic(body, spec, rng)
    for side in ("right", "left"):
        draw_arm(parts[f"{side}_arm"], spec, rng)
        leg = parts[f"{side}_leg"]
        draw_leg(leg, spec, rng)
        if spec.boots:
            draw_boots(leg, spec.shoes, rng)
    if spec.belt:
        draw_belt(body, spec.belt)
    if spec.collar_rank:
        draw_collar_rank(body["front"], camp, spec.collar_rank)
    if spec.armband:
        draw_armband(parts["left_sleeve"], spec.armband)
    if spec.binoculars:
        draw_binoculars(body["front"])
    if spec.holster:
        draw_holster(body, parts["right_leg"])

    for part, faces in parts.items():
        for side, face in faces.items():
            image.paste(face, UV[part][side][:2])
    return image


def render_flat(image, side):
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
    return view.resize((128, 256), Image.Resampling.NEAREST)


def render_patch(image):
    patch = Image.new("RGBA", (12, PATCH_HEIGHT))
    for index, side in enumerate(PATCH_SIDES):
        u, v, _, _ = UV["left_sleeve"][side]
        patch.paste(image.crop((u, v + PATCH_Y, u + 4, v + PATCH_Y + PATCH_HEIGHT)), (index * 4, 0))
    return patch.resize((96, 48), Image.Resampling.NEAREST)


def preview_sheet(skins):
    card_w, card_h, gap, header = 314, 390, 16, 70
    columns = min(3, len(skins))
    rows = (len(skins) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * (card_w + gap) + gap, header + rows * (card_h + gap)), "#1b2223")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=20)
    unit_font = ImageFont.load_default(size=16)
    label = ImageFont.load_default(size=11)
    ink, muted = "#e4e2d6", "#b2bdb7"
    draw.text((gap + 4, 17), "BEATJAP SOLDIER SKINS", fill=ink, font=title)
    draw.text((gap + 4, 44), "64 x 64 textures  /  8x front and back", fill=muted, font=label)
    for index, (camp, unit, image, has_patch) in enumerate(skins):
        x = gap + index % columns * (card_w + gap)
        y = header + index // columns * (card_h + gap)
        draw.rounded_rectangle((x, y, x + card_w - 1, y + card_h - 1), radius=8, fill="#293132")
        name = f"{camp.upper()} / {unit.replace('_', ' ').upper()}"
        draw.text((x + 16, y + 13), name, fill=ink, font=unit_font)
        draw.line((x + 16, y + 39, x + card_w - 16, y + 39), fill="#465152")
        for dx, side in ((17, "front"), (169, "back")):
            draw.text((x + dx + 64, y + 47), side.upper(), fill=muted, font=label, anchor="mt")
            view = render_flat(image, side)
            sheet.paste(view, (x + dx, y + 63), view)
            draw.line((x + dx + 30, y + 320, x + dx + 98, y + 320), fill="#465152")
        if has_patch:
            patch = render_patch(image)
            sheet.paste(patch, (x + 20, y + 332), patch)
            draw.text((x + 127, y + 350), "ARM PATCH / FLAT", fill=muted, font=label)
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
        if spec.cap_style not in CAP_STYLES:
            raise ValueError(f"{camp}/{unit}: unknown cap style {spec.cap_style!r}")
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
    parser.add_argument("--preview", action="store_true", help="write the shared _preview/skins.png sheet")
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
        save_png(preview_sheet(previews), PREVIEW)
    print(f"Generated {len(selected)} soldier skin(s).")


if __name__ == "__main__":
    main()
