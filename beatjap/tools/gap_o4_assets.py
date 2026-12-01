"""Build the O4 adult animal textures and their vanilla-model comparison sheet.

Requires Pillow and the Minecraft 26.3 client jar. The cuboids, poses and UV
islands below are from that client's model layers and are used only for preview.

Integration: draw the dog harness like WolfCollarLayer, with white tint. The
horse tack uses HORSE_SADDLE and replaces its ordinary saddle texture. Draw the
mule pack on the MULE parent model with hasChest enabled. Use COW for yellow
cattle and WARM_COW for the buffalo. The textures are all under textures/entity.
"""

from argparse import ArgumentParser
from bisect import bisect_right
from dataclasses import dataclass
from io import BytesIO
import json
from math import ceil, cos, floor, radians, sin
from pathlib import Path
from random import Random
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "beatjap/src/main/resources/assets/beatjap/textures/entity"
CLIENT = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
SEED = 260304


@dataclass(frozen=True)
class Cube:
    uv: tuple[int, int]
    origin: tuple[float, float, float]
    size: tuple[int, int, int]
    pivot: tuple[float, float, float] = (0, 0, 0)
    pitch: float = 0
    mirror: bool = False
    grow: float = 0
    # Transform an optional child pose before the parent pitch and pivot.
    child: tuple[float, float, float] = (0, 0, 0)
    yaw: float = 0
    roll: float = 0
    child_pitch: float = 0

    def islands(self):
        u, v = self.uv
        w, h, d = self.size
        return {
            "top": (u+d, v, u+d+w, v+d),
            "bottom": (u+d+w, v, u+d+2*w, v+d),
            "west": (u, v+d, u+d, v+d+h),
            "front": (u+d, v+d, u+d+w, v+d+h),
            "east": (u+d+w, v+d, u+2*d+w, v+d+h),
            "back": (u+2*d+w, v+d, u+2*d+2*w, v+d+h),
        }


WOLF_HEAD = Cube((0, 0), (-2, -3, -2), (6, 6, 4), (-1, 13.5, -7))
WOLF_MUZZLE = Cube((0, 10), (-.5, -.001, -5), (3, 3, 4), WOLF_HEAD.pivot)
WOLF_EARS = [Cube((16, 14), (x, -5, 0), (2, 2, 1), WOLF_HEAD.pivot) for x in (-2, 2)]
WOLF_SHOULDER = Cube((21, 0), (-3, -3, -3), (8, 6, 7), (-1, 14, -3), 90)
WOLF_BODY = Cube((18, 14), (-3, -2, -3), (6, 9, 6), (0, 14, 2), 90)
WOLF_TAIL = Cube((9, 18), (0, 0, -1), (2, 8, 2), (-1, 12, 8), 36)
WOLF_LEGS = [
    Cube((0, 18), (0, 0, -1), (2, 8, 2), (x, 16, z), mirror=x < 0)
    for x in (-2.5, .5) for z in (-4, 7)
]
WOLF = [WOLF_HEAD, WOLF_MUZZLE, *WOLF_EARS, WOLF_SHOULDER, WOLF_BODY, WOLF_TAIL, *WOLF_LEGS]

HORSE_BODY = Cube((0, 32), (-5, -8, -17), (10, 10, 22), (0, 11, 5), grow=.05)
HORSE_NECK = Cube((0, 35), (-2.05, -6, -2), (4, 12, 7), (0, 4, -12), 30)
HORSE_HEAD = Cube((0, 13), (-3, -11, -2), (6, 5, 7), HORSE_NECK.pivot, 30)
HORSE_MUZZLE = Cube((0, 25), (-2, -11, -7), (4, 5, 5), HORSE_NECK.pivot, 30)
HORSE_MANE = Cube((56, 36), (-1, -11, 5.01), (2, 16, 2), HORSE_NECK.pivot, 30)
HORSE_TAIL = Cube((42, 36), (-1.5, 0, 0), (3, 14, 4), (0, 6, 7), 30)
HORSE_LEGS = [
    Cube((48, 21), (dx, -1.01, dz), (4, 11, 4), (x, 14, z), mirror=x > 0)
    for x, dx in ((4, -3), (-4, -1)) for z, dz in ((-10, -1.9), (7, -1))
]
HORSE_EARS = [
    Cube((19, 16), (x, -13, 4), (2, 3, 1), HORSE_NECK.pivot, 30, grow=-.001)
    for x in (.55, -2.55)
]
EQUINE = [HORSE_BODY, HORSE_NECK, HORSE_HEAD, HORSE_MUZZLE, HORSE_MANE, HORSE_TAIL, *HORSE_LEGS]
HORSE = EQUINE + HORSE_EARS
MULE_CHESTS = [
    Cube((26, 21), (-4, 0, -2), (8, 8, 3), (x, 3, 5), yaw=yaw)
    for x, yaw in ((6, -90), (-6, 90))
]
MULE = EQUINE + MULE_CHESTS + [
    Cube((0, 12), (-1, -7, 0), (2, 7, 1), HORSE_NECK.pivot, 30,
         child=(x, -10, 4), roll=roll, child_pitch=15)
    for x, roll in ((1.25, 15), (-1.25, -15))
]
SADDLE = Cube((26, 0), (-5, -8, -9), (10, 9, 9), HORSE_BODY.pivot, grow=.5)
HORSE_TACK = [
    SADDLE,
    Cube((1, 1), (-3, -11, -1.9), (6, 5, 6), HORSE_NECK.pivot, 30, grow=.22),
    Cube((19, 0), (-2, -11, -4), (4, 5, 2), HORSE_NECK.pivot, 30, grow=.2),
    *[Cube((29, 5), (x, -9, -6), (1, 2, 2), HORSE_NECK.pivot, 30) for x in (2, -3)],
]

COW_HEAD = Cube((0, 0), (-4, -4, -6), (8, 8, 6), (0, 4, -8))
COW_MUZZLE = Cube((1, 33), (-3, 1, -7), (6, 3, 1), COW_HEAD.pivot)
COW_BODY = Cube((18, 4), (-6, -10, -7), (12, 18, 10), (0, 5, 2), 90)
COW_UDDER = Cube((52, 0), (-2, 2, -8), (4, 6, 1), COW_BODY.pivot, 90)
COW_LEGS = [
    Cube((0, 16), (-2, 0, -2), (4, 12, 4), (x, 12, z), mirror=x > 0)
    for x in (-4, 4) for z in (-5, 7)
]
COW_COMMON = [COW_HEAD, COW_MUZZLE, COW_BODY, COW_UDDER, *COW_LEGS]
COW_HORN = Cube((22, 0), (-5, -5, -5), (1, 3, 1), COW_HEAD.pivot)
WARM_HORNS = [
    Cube((27, 0), (-8, -3, -5), (4, 2, 2), COW_HEAD.pivot),
    Cube((39, 0), (-8, -5, -5), (2, 2, 2), COW_HEAD.pivot),
    Cube((27, 0), (4, -3, -5), (4, 2, 2), COW_HEAD.pivot, mirror=True),
    Cube((39, 0), (6, -5, -5), (2, 2, 2), COW_HEAD.pivot, mirror=True),
]
COW = COW_COMMON + [COW_HORN, Cube((22, 0), (4, -5, -5), (1, 3, 1), COW_HEAD.pivot)]
WARM_COW = COW_COMMON + WARM_HORNS


def vanilla(jar, name):
    return Image.open(BytesIO(jar.read(f"assets/minecraft/textures/entity/{name}.png"))).convert("RGBA")


def patch(atlas, cube, side):
    return atlas.crop(cube.islands()[side])


def put(atlas, cube, side, tile):
    rect = cube.islands()[side]
    if tile.size != (rect[2]-rect[0], rect[3]-rect[1]):
        raise ValueError(f"Wrong tile size for {cube.uv} {side}: {tile.size}")
    atlas.paste(tile, rect[:2])


def swatches(values):
    return [tuple(bytes.fromhex(value)) + (255,) for value in values.split()]


def blocks(tile, marks, palette):
    """Hand-placed texels. Dots leave the underlying paint visible."""
    for y, row in enumerate(marks):
        for x, mark in enumerate(row):
            if mark != ".":
                tile.putpixel((x, y), palette[int(mark)])
    return tile


def grain(size, palette, rng):
    """Quiet clusters, with a shared midtone between lit and shaded locks."""
    tile = Image.new("RGBA", size, palette[1])
    draw = ImageDraw.Draw(tile)
    for _ in range(max(1, size[0]*size[1]//13)):
        x, y = rng.randrange(size[0]), rng.randrange(size[1])
        draw.line((x, y, x+rng.choice((1, 1, 2)), y), fill=palette[rng.choice((0, 2))])
    return tile


def fold_profile(atlas, cube, profile):
    """Place a head-to-tail profile on both sides of a 90° body part."""
    side = profile.transpose(Image.Transpose.TRANSPOSE)
    put(atlas, cube, "west", side)
    put(atlas, cube, "east", side.transpose(Image.Transpose.FLIP_LEFT_RIGHT))


def shepherd(source, dark):
    rng = Random(SEED + dark)
    charcoal = swatches("191819 262326 332e2d 3e3631")
    tan = swatches("654131 82563b a46d49 bd8658" if dark else "785135 ab7946 c88d52 e0ab6e")
    cream = swatches("88603f a67b52 bc9263" if dark else "ac7948 c79b60 e1b87d")
    atlas = Image.new("RGBA", source.size)
    for cube, palette in (
        (WOLF_HEAD, tan), (WOLF_SHOULDER, tan), (WOLF_BODY, tan), (WOLF_MUZZLE, charcoal),
        (WOLF_EARS[0], charcoal), (WOLF_LEGS[0], tan), (WOLF_TAIL, charcoal),
    ):
        for face in cube.islands():
            put(atlas, cube, face, grain(patch(atlas, cube, face).size, palette, rng))

    # Dark saddle and pale forechest wrap around the same three body seams.
    black = (charcoal[0], charcoal[1], charcoal[2]) if not dark else swatches("261e1c 382a24 48342a")
    for cube, edge in (
        (WOLF_SHOULDER, [2, 3, 3, 4, 5, 5] if dark else [1, 2, 3, 4, 5, 5]),
        (WOLF_BODY, [4, 5, 5, 4, 4, 3, 3, 2, 2] if dark else [4, 4, 5, 5, 4, 4, 3, 3, 2]),
    ):
        w, length, height = cube.size
        profile = grain((length, height), tan, rng)
        mantle = grain(profile.size, black, rng)
        for x, y in enumerate(edge):
            profile.paste(mantle.crop((x, 0, x+1, y)), (x, 0))
            if x % 3 != 1:
                profile.putpixel((x, y), tan[0])
        fold_profile(atlas, cube, profile)
        put(atlas, cube, "back", grain((w, length), black, rng))
        put(atlas, cube, "front", grain((w, length), cream, rng))
        for face, stripe in (("top", edge[0]), ("bottom", edge[-1])):
            end = grain((w, height), cream if cube is WOLF_SHOULDER else tan, rng)
            end.paste(grain((w, stripe), black, rng), (0, 0))
            put(atlas, cube, face, end)

    face = patch(atlas, WOLF_HEAD, "front")
    brow = (charcoal[0], charcoal[1], tan[0], tan[3], charcoal[2],
            (231, 199, 137, 255), cream[2])
    blocks(face, ("221122", "351153", "301103", "221122", "661166", "662266"), brow)
    put(atlas, WOLF_HEAD, "front", face)
    put(atlas, WOLF_HEAD, "top", blocks(
        grain((6, 4), black, rng), ("......", "......", "2....2", "22..22"), brow,
    ))
    for side, rows in (
        ("west", ("4112", "2233", ".230", "...2", "6...", "66..")),
        ("east", ("2114", "3322", "032.", "2...", "...6", "..66")),
    ):
        put(atlas, WOLF_HEAD, side, blocks(patch(atlas, WOLF_HEAD, side), rows, brow))

    muzzle = (charcoal[0], charcoal[1], charcoal[2], charcoal[3], tan[0], cream[0])
    put(atlas, WOLF_MUZZLE, "front", blocks(
        patch(atlas, WOLF_MUZZLE, "front"), ("101", "222", "010"), muzzle,
    ))
    put(atlas, WOLF_MUZZLE, "top", blocks(
        patch(atlas, WOLF_MUZZLE, "top"), ("242", "333", "222", "010"), muzzle,
    ))
    for side, rows in (
        ("west", ("3211", "4322", "5000")),
        ("east", ("1123", "2234", "0005")),
    ):
        put(atlas, WOLF_MUZZLE, side, blocks(patch(atlas, WOLF_MUZZLE, side), rows, muzzle))
    put(atlas, WOLF_EARS[0], "front", blocks(
        patch(atlas, WOLF_EARS[0], "front"), ("11", "43"), muzzle,
    ))
    for side in ("west", "front", "east", "back"):
        leg = patch(atlas, WOLF_LEGS[0], side)
        blocks(leg, ("..", "..", "..", "43", "44", "45", "44", "22"), muzzle)
        put(atlas, WOLF_LEGS[0], side, leg)
        tail = patch(atlas, WOLF_TAIL, side)
        rows = ("..", "..", "3.", "3.", "2.", "..", "11", "00")
        if side == "front":
            rows = ("44", "44", "44", "43", "33", "22", "11", "00")
        put(atlas, WOLF_TAIL, side, blocks(tail, rows, muzzle))
    return atlas


def dog_harness(collar):
    atlas = Image.new("RGBA", collar.size)
    leather = swatches("322821 57422c 795d3d 8b7147")
    brass = swatches("7d613b b99a59")
    for y in range(collar.height):
        for x in range(collar.width):
            r, _, _, a = collar.getpixel((x, y))
            if a:
                atlas.putpixel((x, y), leather[2 if r >= 175 else 1])

    # The collar follows vanilla; the chest and girth share the same upper body.
    # Keep both broad tan cheeks and the darker saddle visible.
    shoulder = WOLF_SHOULDER
    top = patch(atlas, shoulder, "back")
    draw = ImageDraw.Draw(top)
    draw.line((0, 0, 0, 4), fill=leather[1])
    draw.line((7, 0, 7, 4), fill=leather[1])
    draw.rectangle((0, 4, 7, 5), fill=leather[1])
    draw.line((0, 4, 7, 4), fill=leather[3])
    put(atlas, shoulder, "back", top)
    for side, a, b in (("west", 0, 6), ("east", 6, 0)):
        tile = patch(atlas, shoulder, side)
        draw = ImageDraw.Draw(tile)
        draw.line((a, 1, a, 3), fill=leather[1])
        draw.line((a, 4, b, 4), fill=leather[3])
        draw.line((a, 5, b, 5), fill=leather[1])
        draw.line((2, 4, 3, 4), fill=brass[1])
        draw.line((2, 5, 3, 5), fill=brass[0])
        put(atlas, shoulder, side, tile)
    underside = patch(atlas, shoulder, "front")
    draw = ImageDraw.Draw(underside)
    draw.rectangle((0, 4, 7, 5), fill=leather[1])
    draw.line((3, 0, 3, 4), fill=leather[1])
    put(atlas, shoulder, "front", underside)
    return atlas


def repalette(source, palette, thresholds):
    result = Image.new("RGBA", source.size)
    original, pixels = source.load(), result.load()
    for y in range(source.height):
        for x in range(source.width):
            r, g, b, a = original[x, y]
            if a:
                luma = (3*r + 4*g + b) // 8
                pixels[x, y] = palette[bisect_right(thresholds, luma)][:3] + (a,)
    return result


def charger(source, dark):
    coat = swatches("302420 412f28 52382c 654639 785445" if dark else
                    "472520 64352a 814433 974f38 ad6344")
    levels = (14, 22, 27, 31) if dark else (43, 52, 66, 83)
    atlas = repalette(source, coat, levels)
    hair = swatches("201d1d 2a2523 39302c 473936")
    hair_levels = (9, 15, 24) if dark else (47, 65, 91)
    for cube in (HORSE_MANE, HORSE_TAIL):
        for side in cube.islands():
            put(atlas, cube, side, repalette(patch(source, cube, side), hair, hair_levels))

    # Eyes keep the small original glint. Shaded stockings end in hard hooves.
    for side, eye in (("west", 3), ("east", 3)):
        face = patch(atlas, HORSE_HEAD, side)
        face.putpixel((eye, 1), (221, 206, 175, 255))
        face.putpixel((eye+1 if side == "west" else eye-1, 1), hair[0])
        put(atlas, HORSE_HEAD, side, face)
    for side in ("west", "front", "east", "back"):
        leg = patch(atlas, HORSE_LEGS[0], side)
        blocks(leg, ("....", "....", "....", "....", ".3..", "33.3", "2322",
                     "2222", "1221", "3323", "2112"), hair)
        put(atlas, HORSE_LEGS[0], side, leg)
    snout = patch(atlas, HORSE_MUZZLE, "front")
    blocks(snout, ("....", "3..3", "1301", "2322", "2212"), hair)
    put(atlas, HORSE_MUZZLE, "front", snout)
    if not dark:
        bridge = patch(atlas, HORSE_HEAD, "top")
        d = ImageDraw.Draw(bridge)
        d.line((2, 5, 3, 5), fill=(210, 168, 122, 255))
        d.point((3, 6), fill=(233, 199, 157, 255))
        put(atlas, HORSE_HEAD, "top", bridge)
    return atlas


def service_saddle(source):
    leather = swatches("352923 49362c 5d4535 745640 907251 ad9065")
    canvas = swatches("4b4937 625d43 777050 9a8b64")
    iron = swatches("555047 7d7562 b2a387")
    atlas = repalette(source, leather, (57, 64, 76, 92, 106))
    seat = patch(atlas, SADDLE, "top")
    blocks(seat, ("2333333332", "3444444443", "3222222223", "3211111123",
                  "3211111123", "3211111123", "3222222223", "3434444343",
                  "2333443332"), leather)
    put(atlas, SADDLE, "top", seat)
    for side in ("west", "east"):
        flap = patch(atlas, SADDLE, side)
        original = patch(source, SADDLE, side)
        blocks(flap, (
            "332222233", "322242223", "322242223", "312242213", ".1334331.",
            "....4....", "....4....", ".........", ".........",
        ), canvas + [leather[1]])
        # Preserve the original silver stirrup wrapped around a narrow strap.
        for y in range(6, 9):
            for x in range(9):
                r, g, _, a = original.getpixel((x, y))
                if a and r-g < 18:
                    flap.putpixel((x, y), iron[2 if r >= 110 else 1])
        put(atlas, SADDLE, side, flap)
    for side in ("front", "back"):
        edge = patch(atlas, SADDLE, side)
        draw = ImageDraw.Draw(edge)
        draw.line((0, 0, 9, 0), fill=leather[3])
        draw.line((0, 1, 9, 1), fill=canvas[2])
        put(atlas, SADDLE, side, edge)
    return atlas


def mule_and_pack(source):
    base = source.copy()
    pack = Image.new("RGBA", source.size)
    crate = MULE_CHESTS[0]
    canvas = swatches("333124 494831 605d3d 756f48 87805a 9b926b")
    leather = swatches("413126 574431 856f4b ad935e")
    for side, rect in crate.islands().items():
        base.paste((0, 0, 0, 0), rect)
        width, height = rect[2]-rect[0], rect[3]-rect[1]
        tile = Image.new("RGBA", (width, height), canvas[2])
        draw = ImageDraw.Draw(tile)
        draw.line((0, 0, width-1, 0), fill=canvas[4])
        draw.line((0, height-1, width-1, height-1), fill=canvas[0])
        if side in ("west", "east"):
            draw.line((0, 1, 0, height-2), fill=canvas[1])
            draw.line((width-1, 1, width-1, height-2), fill=canvas[3])
            draw.line((0, 3, width-1, 3), fill=canvas[0])
        if side in ("front", "top"):
            for x in (1, 6):
                draw.line((x, 0, x, height-1), fill=leather[1])
                draw.point((x, 0), fill=leather[2])
        if side == "front":  # Outward face of both vanilla chest boxes.
            blocks(tile, ("......", "..44..", ".3443.", "000000", "......",
                          "..33..", "......", "......"), canvas)
            for x in (1, 6):
                draw.point((x, 3), fill=leather[3])
                draw.point((x, 4), fill=leather[2])
        put(pack, crate, side, tile)

    # Fold the pack blanket across the spine, aligned above the chest lids.
    pad = patch(pack, HORSE_BODY, "top")
    draw = ImageDraw.Draw(pad)
    draw.rectangle((0, 1, 9, 9), fill=canvas[2])
    draw.line((0, 1, 9, 1), fill=canvas[0])
    draw.line((0, 9, 9, 9), fill=canvas[0])
    for y in (3, 7):
        draw.line((0, y, 9, y), fill=leather[1])
    draw.line((2, 5, 7, 5), fill=canvas[3])
    put(pack, HORSE_BODY, "top", pad)
    return base, pack


def cattle(warm, buffalo):
    # Warm and temperate cows share the body, muzzle and leg islands.
    coat = swatches("393837 454643 535450 62635c 75726a 858478" if buffalo else
                    "805536 9b693f b47d49 c99559 dea96b e9bd82")
    neutral = swatches("201f20 2e2d2d 454541 65645b 928b78 e1d6b7" if buffalo else
                       "332720 45342a 635043 8a7156 c6a580 f1dfbb")
    atlas = repalette(warm, coat, (76, 83, 90, 120, 153))
    for side in COW_HEAD.islands():
        face = patch(atlas, COW_HEAD, side)
        if side == "front":
            marks = ("..4334..", ".443344.", "433..334", "401..104",
                     "...33...", "...33...", "..3333..", "..3333..")
        elif side == "west":
            marks = ("......", "......", ".....3", "....34", "....34", ".....3", "...333", "..3333")
        elif side == "east":
            marks = ("......", "......", "3.....", "43....", "43....", "3.....", "333...", "3333..")
        else:
            continue
        if not buffalo and side == "front":
            marks = ("........", "........", "........", ".01..10.", "...44...",
                     "..4444..", ".444444.", ".444444.")
        if buffalo or side == "front":
            blocks(face, marks, neutral)
        if side == "front":
            for x in (2, 5):
                face.putpixel((x, 3), neutral[5])
        put(atlas, COW_HEAD, side, face)

    nose = patch(atlas, COW_MUZZLE, "front")
    blocks(nose, ("344443", "401104", "343343") if buffalo else
                 ("444444", "411114", "343343"), neutral)
    put(atlas, COW_MUZZLE, "front", nose)
    for side in ("top", "west", "east"):
        tile = patch(atlas, COW_MUZZLE, side)
        put(atlas, COW_MUZZLE, side, Image.new("RGBA", tile.size, neutral[3 if buffalo else 4]))

    for side in ("west", "front", "east", "back"):
        leg = patch(atlas, COW_LEGS[0], side)
        blocks(leg, ("....",)*6 + ("....", ".3..", "3333", "3223", "2112", "1001") if buffalo else
               ("....",)*8 + ("....", "3..3", "3223", "2112"), neutral)
        put(atlas, COW_LEGS[0], side, leg)
    for side in COW_UDDER.islands():
        udder = patch(warm, COW_UDDER, side)
        palette = swatches("4a4140 5b4d47 725f56" if buffalo else "9c6f55 b58a6c cca486")
        put(atlas, COW_UDDER, side, repalette(udder, palette, (139, 174)))

    rng = Random(SEED + 3 + buffalo)
    if buffalo:
        for cube, shades in (
            (WARM_HORNS[0], "53524d 8b8879 a6a294"),
            (WARM_HORNS[1], "343533 565850 79796d"),
        ):
            palette = swatches(shades)
            for side in cube.islands():
                tile = patch(atlas, cube, side)
                put(atlas, cube, side, grain(tile.size, palette, rng))
    else:
        for cube in WARM_HORNS[:2]:
            for rect in cube.islands().values():
                atlas.paste((0, 0, 0, 0), rect)
        for side in COW_HORN.islands():
            tile = patch(atlas, COW_HORN, side)
            palette = swatches("756551 a38865 d0b78d")
            put(atlas, COW_HORN, side, grain(tile.size, palette, rng))
    return atlas

def add(a, b):
    return tuple(x+y for x, y in zip(a, b))


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def rotate(point, pitch, yaw=0, roll=0):
    x, y, z = point
    if pitch:
        c, s = cos(radians(pitch)), sin(radians(pitch))
        y, z = y*c-z*s, y*s+z*c
    if yaw:
        c, s = cos(radians(yaw)), sin(radians(yaw))
        x, z = x*c+z*s, -x*s+z*c
    if roll:
        c, s = cos(radians(roll)), sin(radians(roll))
        x, y = x*c-y*s, x*s+y*c
    return x, y, z


# Per-face corners at the atlas's top left, top right and bottom left.
FACES = {
    "top": (4, 5, 0, (0, -1, 0)), "bottom": (7, 6, 3, (0, 1, 0)),
    "west": (4, 0, 7, (-1, 0, 0)), "front": (0, 1, 3, (0, 0, -1)),
    "east": (1, 5, 2, (1, 0, 0)), "back": (5, 4, 6, (0, 0, 1)),
}


def surfaces(cube, atlas, view, horizontal, vertical):
    x, y, z = cube.origin
    w, h, d = cube.size
    g = cube.grow
    x0, x1 = x-g, x+w+g
    if cube.mirror:
        x0, x1 = x1, x0
    y0, y1, z0, z1 = y-g, y+h+g, z-g, z+d+g
    corners = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]

    def pose(point, normal=False):
        point = rotate(point, cube.child_pitch, cube.yaw, cube.roll)
        if normal:
            return rotate(point, cube.pitch)
        return add(rotate(add(point, cube.child), cube.pitch), cube.pivot)

    projected = [tuple(dot(axis, pose(corner)) for axis in (horizontal, vertical, view)) for corner in corners]
    for side, (i, j, k, normal) in FACES.items():
        nx, ny, nz = normal
        if cube.mirror:
            nx = -nx
        normal = pose((nx, ny, nz), normal=True)
        if dot(normal, view) <= 1e-6:
            continue
        tile = patch(atlas, cube, side)
        if tile.getbbox():
            light = min(1, .82 + .16*max(0, -normal[1]) + .085*max(0, -normal[2]) + .06*max(0, -normal[0]))
            yield projected[i], projected[j], projected[k], tile, light


def raster_face(canvas, depth, a, b, c, tile, light):
    """Draw an affine, nearest-neighbour quad with the model's cutout alpha."""
    ax, ay, az = a
    bx, by, bz = (b[i]-a[i] for i in range(3))
    cx, cy, cz = (c[i]-a[i] for i in range(3))
    area = bx*cy-by*cx
    if abs(area) < 1e-6:
        return
    pixels, texels = canvas.load(), tile.load()
    width, height = canvas.size
    scale_x, scale_y = tile.size
    for y in range(max(0, floor(ay+min(0, by)+min(0, cy))),
                   min(height, ceil(ay+max(0, by)+max(0, cy)))):
        for x in range(max(0, floor(ax+min(0, bx)+min(0, cx))),
                       min(width, ceil(ax+max(0, bx)+max(0, cx)))):
            dx, dy = x+.5-ax, y+.5-ay
            u, v = (cy*dx-cx*dy)/area, (bx*dy-by*dx)/area
            if not (0 <= u < 1 and 0 <= v < 1):
                continue
            z = az+u*bz+v*cz
            index = y*width+x
            if z <= depth[index]:
                continue
            r, g, b, alpha = texels[int(u*scale_x), int(v*scale_y)]
            if alpha >= 128:
                pixels[x, y] = round(r*light), round(g*light), round(b*light)
                depth[index] = z


def render(layers, size, scale, angle, background):
    yaw, pitch = radians(angle), radians(6 if angle == 0 else 16)
    cy, sy, cp, sp = cos(yaw), sin(yaw), cos(pitch), sin(pitch)
    view, hor, vert = (-cy*cp, -sp, -sy*cp), (-sy, 0, cy), (-cy*sp, cp, -sy*sp)
    faces = [face for cubes, atlas in layers for cube in cubes for face in surfaces(cube, atlas, view, hor, vert)]
    points = [point for a, b, c, _, _ in faces for point in (a, b, c, add(b, tuple(c[i]-a[i] for i in range(3))))]
    x_lo, x_hi = min(p[0] for p in points), max(p[0] for p in points)
    y_lo, y_hi = min(p[1] for p in points), max(p[1] for p in points)
    width, height = size
    scale = min(scale, (width-23)/(x_hi-x_lo), (height-22)/(y_hi-y_lo))
    left, top = (width-(x_hi+x_lo)*scale)/2, height-14-y_hi*scale
    tile = Image.new("RGB", size, background)
    spread = (x_hi-x_lo)*scale*.35
    ImageDraw.Draw(tile).ellipse((width/2-spread, height-20, width/2+spread, height-8), fill="#c8c2b2")
    depth = [float("-inf")] * (width*height)
    for a, b, c, texture, light in faces:
        projected = [(x*scale+left, y*scale+top, z) for x, y, z in (a, b, c)]
        raster_face(tile, depth, *projected, texture, light)
    return tile


@dataclass
class Animal:
    directory: str
    id: str
    zh: str
    en: str
    scale: float
    cubes: list
    body: Image.Image
    original: Image.Image
    layer: Image.Image | None = None
    original_layer: Image.Image | None = None
    equipment_cubes: list | None = None

    def scene(self, original):
        body = self.original if original else self.body
        layer = self.original_layer if original else self.layer
        if layer is None:
            return [(self.cubes, body)]
        if self.equipment_cubes is not None:
            return [(self.cubes, body), (self.equipment_cubes, layer)]
        return [(self.cubes, Image.alpha_composite(body, layer))]


def preview(animals, font_path):
    label_w, tile_w, tile_h = 174, 277, 191
    margin, gap, header = 34, 9, 103
    width = 2*margin + label_w + 4*tile_w + 4*gap
    height = header + len(animals)*(tile_h+gap) + 30
    sheet = Image.new("RGB", (width, height), "#f5f1e8")
    draw = ImageDraw.Draw(sheet)
    font = lambda size: ImageFont.truetype(str(font_path), size)
    title, headings, names = font(29), font(17), font(19)
    foreground = "#272b26"
    draw.text((margin, 24), "O4  动物换皮", font=title, fill=foreground)
    draw.text((width-margin, 35), "Minecraft 26.3", font=headings, fill="#616052", anchor="ra")
    for i, caption in enumerate(("换皮 · 侧面", "换皮 · 45°", "原版 · 侧面", "原版 · 45°")):
        x = margin + label_w + gap + i*(tile_w+gap)
        draw.text((x+tile_w/2, 77), caption, font=headings, fill=foreground, anchor="ma")
    draw.line((margin, 66, width-margin, 66), fill="#b4ac98", width=1)
    for row, animal in enumerate(animals):
        y = header + row*(tile_h+gap)
        draw.text((margin+3, y+tile_h/2), animal.zh, font=names, fill=foreground, anchor="lm")
        draw.line((margin, y+tile_h+4, margin+label_w, y+tile_h+4), fill="#d6cebc")
        for i in range(4):
            x = margin + label_w + gap + i*(tile_w+gap)
            scene = animal.scene(original=i >= 2)
            tile = render(scene, (tile_w, tile_h), animal.scale, 45*(i % 2), "#e4dece")
            sheet.paste(tile, (x, y))
    return sheet


def generate(jar, font_path):
    wolf = vanilla(jar, "wolf/wolf_tame")
    woods_wolf = vanilla(jar, "wolf/wolf_woods_tame")
    collar = vanilla(jar, "wolf/wolf_collar")
    red_collar = ImageChops.multiply(collar, Image.new("RGBA", collar.size, (176, 46, 38, 255)))
    harness = dog_harness(collar)
    chestnut = vanilla(jar, "horse/horse_chestnut")
    dark_horse = vanilla(jar, "horse/horse_darkbrown")
    saddle = vanilla(jar, "equipment/horse_saddle/saddle")
    military_saddle = service_saddle(saddle)
    mule = vanilla(jar, "horse/mule")
    mule_base, ammo_pack = mule_and_pack(mule)
    warm_cow = vanilla(jar, "cow/cow_warm")
    temperate_cow = vanilla(jar, "cow/cow_temperate")
    animals = [
        Animal("wolf", "o4_military_dog_blackback", "军犬（黑背）", "Black-Backed Military Dog",
               8.7, WOLF, shepherd(wolf, False), wolf, harness, red_collar),
        Animal("wolf", "o4_military_dog_dark_brown", "军犬（深褐）", "Dark Brown Military Dog",
               8.7, WOLF, shepherd(woods_wolf, True), woods_wolf, harness, red_collar),
        Animal("horse", "o4_military_horse_chestnut", "军马（枣红）", "Red Bay Military Horse",
               5.85, HORSE, charger(chestnut, False), chestnut, military_saddle, saddle, HORSE_TACK),
        Animal("horse", "o4_military_horse_dark_brown", "军马（深棕）", "Dark Brown Military Horse",
               5.85, HORSE, charger(dark_horse, True), dark_horse, military_saddle, saddle, HORSE_TACK),
        Animal("horse", "o4_pack_mule", "驮骡", "Pack Mule",
               5.85*.92/1.1, MULE, mule_base, mule, ammo_pack),
        Animal("cow", "o4_yellow_cattle", "黄牛", "Yellow Cattle",
               7.1, COW, cattle(warm_cow, False), temperate_cow),
        Animal("cow", "o4_water_buffalo", "水牛", "Water Buffalo",
               7.1, WARM_COW, cattle(warm_cow, True), warm_cow),
    ]
    textures = {f"{a.directory}/{a.id}": a.body for a in animals}
    textures.update({
        "wolf/o4_military_dog_harness": harness,
        "horse/o4_military_horse_saddle": military_saddle,
        "horse/o4_mule_ammo_pack": ammo_pack,
    })
    for name, atlas in textures.items():
        path = (ASSETS / name).with_suffix(".png")
        path.parent.mkdir(parents=True, exist_ok=True)
        atlas.save(path)

    lang_path = ROOT / "_lang_fragment.json"
    lang = json.loads(lang_path.read_text(encoding="utf-8")) if lang_path.exists() else {}
    for locale, field in (("zh_cn", "zh"), ("en_us", "en")):
        lang.setdefault(locale, {}).update({f"entity.beatjap.{a.id}": getattr(a, field) for a in animals})
    lang_path.write_text(json.dumps(lang, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    preview_path = ROOT / "_preview/gap_o4.png"
    preview_path.parent.mkdir(parents=True, exist_ok=True)
    preview(animals, font_path).save(preview_path)
    print(f"Generated {len(textures)} atlases, {len(animals)} entity names in two locales, and {preview_path.name}.")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT, help="path to the 26.3 client jar")
    parser.add_argument("--font", type=Path, default=Path("C:/Windows/Fonts/msyh.ttc"), help="preview font with Chinese glyphs")
    args = parser.parse_args()
    with ZipFile(args.client_jar) as jar:
        generate(jar, args.font)


if __name__ == "__main__":
    main()
