"""HD uniforms and equipment for the Wei roster."""

import math
from dataclasses import replace


SCARLET = "b14f40"
OCHRE = "e1be68"
BLUE = "507a96"
IVORY = "ede4cb"
BLACK = "393736"
NORTH_CHINA_STAR = (SCARLET, OCHRE, IVORY, BLUE, BLACK)
MANCHUKUO_STAR = (OCHRE, BLACK, IVORY, BLUE, SCARLET)

# Hand-lettered 北京 for a North China garrison, read down the outside of the sleeve.
BEIJING = (
    "..#.#...",
    "#.#.#..#",
    "###.#.#.",
    "..#.##..",
    "..#.#...",
    ".##.#..#",
    "#.#.####",
    "........",
    "...#....",
    "#######.",
    "..###...",
    "..#.#...",
    "..###...",
    ".#.#.#..",
    "#..#..#.",
)


def five_color_badge(panel, y, radius, colors, hd):
    """Color the five enamel points of the cap star."""
    x = 4
    points = []
    for i in range(10):
        angle = (i / 5 - 0.5) * math.pi
        length = radius * (0.46 if i % 2 else 1)
        points.append((x + length * math.cos(angle), y + length * math.sin(angle)))
    hd.radial_mark(panel, x, y + 0.02, 5, radius + 0.19, radius * 0.58, "514236")
    for i, color in enumerate(colors):
        tip = i * 2
        panel.polygon(((x, y), points[tip - 1], points[tip], points[tip + 1]),
                      hd.shade(color))


def garrison_band(sleeve, hd):
    """Wrap a station-marked cloth band around the left upper arm."""
    cloth, ink = "d9cbb0", "423934"
    for side in ("front", "back", "right"):
        panel = sleeve[side]
        panel.fill(cloth, 2.5, 6.25)
        panel.rect((0, 2.5, 4, 3), hd.shade(cloth, panel.tone + 12))
        panel.rect((0, 5.75, 4, 6.25), hd.shade(cloth, panel.tone - 26))
    outer = sleeve["left"]
    outer.polygon(((0, 2.5), (0.5, 2), (3.5, 2), (4, 2.5), (4, 10),
                   (3.5, 10.5), (0.5, 10.5), (0, 10)), hd.shade(cloth, outer.tone))
    outer.rect((0.5, 2, 3.5, 2.5), hd.shade(cloth, outer.tone + 14))
    outer.rect((0.5, 10, 3.5, 10.5), hd.shade(cloth, outer.tone - 31))
    outer.bitmap(0, 2.5, BEIJING, hd.shade(ink))


def soldier_details(parts, spec, hd):
    hat = parts["hat"]
    hd.paint_field_cap(hat, spec.cap, badge=None)
    five_color_badge(hat["front"], 1.32, 1.14, NORTH_CHINA_STAR, hd)
    hd.paint_head(parts["head"], spec.skin, "3c2d25")
    hd.paint_arm(parts["left_arm"], "8f765b", spec.skin)
    worn_trousers = replace(spec, trousers="797466", puttees="696550")
    for limb in ("right_leg", "left_leg"):
        hd.paint_legs(parts[limb], worn_trousers)
    garrison_band(parts["left_sleeve"], hd)

    body, leather = parts["body"], "66543e"
    hd.shoulder_strap(body, 7.3, 6.25, 8.1, "84704d", 0.6)
    hd.ammo_pouch(body["front"], 0.35, 7.25, 2.45, 3.35, leather)
    hd.grenade(body["front"], 6.48, 7.95)
    hd.ammo_pouch(body["back"], 0.4, 7.4, 3.25, 3.45, "777050", "aa925f")


def paint_banded_hat(hat, color, band, hd, *, fedora=False):
    """Build the band and brim using the existing hat layer."""
    hd.paint_field_cap(hat, color, badge=None)
    for side in ("front", "right", "left", "back"):
        panel = hat[side]
        panel.fill(band, 1.55, 2.45)
        panel.rect((0, 2.25, 8, 2.5), hd.shade(band, panel.tone - 17))
        if fedora:
            panel.fill(color, 2.5, 3.25)
            panel.rect((0, 2.9, 8, 3.25), hd.shade(color, panel.tone - 23))
        else:
            panel.rect((0, 2.5, 8, 3), hd.shade(band, panel.tone - 26))
    front = hat["front"]
    if fedora:
        top = hat["top"]
        top.polygon(((2.25, 1), (4, 0.45), (5.6, 1.25), (5, 6.6), (3, 7.4)),
                    hd.shade(color, top.tone - 20))
        front.polygon(((1, 0), (3, 0), (3.25, 1.1), (1.65, 1.25)), hd.shade(color, -18))
        front.polygon(((5, 0), (7, 0), (6.4, 1.25), (4.85, 1.05)), hd.shade(color, 9))
        front.line(((0.35, 2.52), (3, 2.9), (5, 2.9), (7.7, 2.52)), hd.shade(color, 20))
    else:
        front.rect((0.75, 2.55, 7.25, 2.95), hd.shade(band, -17))
        for x in (0.75, 7.25):
            hd.button(front, x, 2, "a78e5c", 0.25)


def paint_open_collar(front, cloth, shirt, tie, hd):
    """Draw a shirt, tie, and the contrasting folds of an open lapel."""
    front.polygon(((1.65, 0), (6.35, 0), (5.35, 2.8), (4, 5.45), (2.65, 2.8)),
                  hd.shade(shirt))
    front.polygon(((3.58, 0.9), (4.42, 0.9), (4.27, 1.5), (4.66, 4.1),
                   (4, 5), (3.34, 4.1), (3.73, 1.5)), hd.shade(tie))
    front.line(((3.98, 1.75), (3.78, 3.9)), hd.shade(tie, 18))
    for edge, inward in ((0, 1), (8, -1)):
        front.polygon(((edge + 1.38 * inward, 0), (edge + 2.4 * inward, 0.15),
                       (4, 5.35), (edge + 1.22 * inward, 2.05),
                       (edge + 1.95 * inward, 1.75)), hd.shade(cloth, 18 if edge == 0 else 11))
        front.line(((edge + 1.23 * inward, 2.05), (4, 5.35)), hd.shade(cloth, -18))


def captain_details(parts, spec, hd):
    hd.paint_head(parts["head"], spec.skin, "272722", "stern")
    paint_banded_hat(parts["hat"], spec.cap, "584b34", hd)
    five_color_badge(parts["hat"]["front"], 1.28, 1.18, NORTH_CHINA_STAR, hd)

    body = parts["body"]
    hd.paint_tunic(body, spec, "wei")
    front = body["front"]
    paint_open_collar(front, spec.cloth, "c2b083", "5d563b", hd)
    hd.paint_belt(body, "wide")
    hd.shoulder_strap(body, 0.48, 5.8, 7.88, "6e5138")
    hd.binoculars(front, x=4.65, y=4.8)
    for edge, inward in ((0, 1), (8, -1)):
        front.polygon(((edge + 1.02 * inward, 0.5), (edge + 1.96 * inward, 0.15),
                       (edge + 3.08 * inward, 1.92), (edge + 2.19 * inward, 2.33)),
                      hd.shade("b39969"))
        front.polygon(((edge + 1.24 * inward, 0.56), (edge + 1.86 * inward, 0.35),
                       (edge + 2.89 * inward, 1.84), (edge + 2.26 * inward, 2.12)),
                      hd.shade("873b34"))
        for x, y in ((1.73, 0.87), (2.27, 1.6)):
            hd.radial_mark(front, edge + x * inward, y, 5, 0.39, 0.20, "f0d6a0")
    hd.paint_stock_holster(body, parts["right_leg"])
    for limb in ("right_leg", "left_leg"):
        for side in ("front", "right", "left", "back"):
            panel = parts[limb][side]
            panel.line(((0.25, 5.45), (3.75, 5.45)), hd.shade(spec.shoes, panel.tone + 15))
            if side == "front":
                panel.polygon(((0.55, 6), (1.4, 6), (1.3, 9.2), (0.65, 10.1)),
                              hd.shade(spec.shoes, panel.tone + 12))
    garrison_band(parts["left_sleeve"], hd)


def translator_details(parts, spec, hd):
    head = parts["head"]
    hd.paint_head(head, spec.skin, spec.hair)
    face = head["front"]
    face.rect((1, 3, 3, 3.5), hd.shade(spec.skin, face.tone))
    face.rect((1.25, 3, 2.75, 3.5), hd.shade(spec.hair, 17))
    frame = hd.shade("39322d")
    for x in (0.5, 4.7):
        face.line(((x, 5.25), (x, 3.85), (x + 2.75, 3.85), (x + 2.75, 5.25),
                   (x, 5.25)), frame, 0.35)
    face.line(((3.25, 4.25), (4.7, 4.25)), frame, 0.35)
    for side, x, tip in (("right", 7.9, 5.65), ("left", 0.1, 2.35)):
        head[side].line(((x, 4.1), (tip, 4.35)), frame, 0.36)
    paint_banded_hat(parts["hat"], spec.cap, "3e332c", hd, fedora=True)

    body = parts["body"]
    for panel in body.values():
        panel.fabric(spec.cloth)
    front = body["front"]
    front.line(((3.8, 5.25), (3.8, 10.9), (4.35, 11.65)), hd.shade(spec.cloth, -18))
    front.line(((4.22, 5.15), (4.22, 10.8)), hd.shade(spec.cloth, 11))
    paint_open_collar(front, spec.cloth, "d5c6ae", "79504b", hd)
    for x in (0.5, 5):
        front.rect((x, 8.35, x + 2.5, 8.85), hd.shade(spec.cloth, 19))
        front.line(((x, 8.85), (x + 2.5, 8.85)), hd.shade(spec.cloth, -17))
    front.polygon(((5.4, 4.7), (5.65, 4.12), (6.05, 4.35), (6.32, 4.19), (6.55, 4.7)),
                  hd.shade("c7b89c"))
    front.rect((5.15, 4.7, 6.72, 5), hd.shade(spec.cloth, 22))
    for y in (6.75, 8.6, 10.2):
        hd.button(front, 3.94, y, "79675d", 0.22)
    back = body["back"]
    back.line(((4, 0.5), (4, 11.3), (4.75, 11.5)), hd.shade(spec.cloth, -21))
    back.line(((4.35, 8.7), (4.35, 11.25)), hd.shade(spec.cloth, 9))
    hd.map_case(body, "6d503d")
    for limb in ("right", "left"):
        arm = parts[f"{limb}_arm"]
        hd.paint_arm(arm, spec.cloth, spec.skin)
        for side in ("front", "back", "right", "left"):
            arm[side].rect((0, 9.5, 4, 10), hd.shade("c6b79d", arm[side].tone))
        hd.paint_legs(parts[f"{limb}_leg"], spec)


def paint_fur_cap(hat, color, hd):
    """Fit cloth crown, fur brow and lowered ear flaps to the hat UV."""
    fur = "a77b4c"
    shade = hd.shade
    top = hat["top"]
    top.fabric(color)
    for x in (0, 8):
        top.line(((4, 0), (4, 4), (x, 7.5)), shade(color, top.tone - 16))
    top.line(((4.45, 0.45), (4.45, 3.8)), shade(color, top.tone + 12))

    front = hat["front"]
    front.fabric(color, stop=1.2)
    front.polygon(((0, 1.25), (0.8, 0.65), (3.1, 0.54), (4.8, 0.75), (6.85, 0.6),
                   (8, 1.25), (8, 7.1), (7.35, 7.65), (7, 6.25), (7.05, 3.5),
                   (5.5, 2.9), (2.6, 2.9), (0.95, 3.5), (1, 6.25),
                   (0.65, 7.65), (0, 7.1)), shade(fur, -23))
    front.polygon(((0, 1.35), (1.25, 0.85), (3.1, 0.75), (4.8, 0.96), (6.8, 0.88),
                   (8, 1.45), (8, 3.35), (6.75, 3.1), (5.45, 2.54), (2.5, 2.55),
                   (1.0, 3.08), (0, 3.35)), shade(fur, 14))
    front.polygon(((0.65, 1.3), (2.65, 0.93), (3.3, 1.08), (2.75, 1.85),
                   (1.4, 2.15), (0.35, 1.95)), shade(fur, 37))
    front.polygon(((5.3, 1.3), (6.85, 1.18), (8, 1.65), (8, 2.6), (6.52, 2.35)),
                  shade(fur, -4))
    five_color_badge(front, 1.77, 1.12, MANCHUKUO_STAR, hd)

    for side, mirrored in (("right", True), ("left", False)):
        panel = hat[side]
        tone = panel.tone
        panel.fabric(color, stop=3)
        panel.line(((0, 0.55), (4, 0.25), (8, 0.55)), shade(color, tone + 13))
        for points, light in (
            (((0, 1.25), (2.5, 1.8), (4.75, 1.8), (8, 2.25), (8, 6.8),
              (4.6, 7.05), (2, 7.75), (0, 7.1)), -23),
            (((0, 1.4), (2.5, 2), (4.75, 2.05), (8, 2.5), (8, 6.25),
              (4.55, 6.53), (1.95, 7.3), (0, 6.7)), 7),
            (((0, 2.2), (2.3, 2.65), (3.6, 2.45), (4.65, 3.75), (3.45, 4.75),
              (1.05, 4.35), (0, 4.8)), 28),
            (((3.05, 5.65), (5, 4.9), (6.25, 5.45), (8, 5.25), (8, 6.22),
              (4.55, 6.53), (2.9, 6.98)), -11),
        ):
            panel.polygon(tuple((8 - x if mirrored else x, y) for x, y in points),
                          shade(fur, tone + light))

    back = hat["back"]
    back.fabric(color, stop=3)
    back.line(((4, 0), (4, 2.5)), shade(color, back.tone - 18))
    back.polygon(((0, 2.25), (2.5, 2.65), (5.45, 2.65), (8, 2.25), (8, 6.8),
                  (6.7, 7.1), (4.1, 7.25), (1, 7), (0, 6.8)), shade(fur, back.tone - 23))
    back.polygon(((0, 2.5), (2.5, 2.85), (5.45, 2.85), (8, 2.5), (8, 6.25),
                  (5.5, 6.75), (2.6, 6.53), (0, 6.25)), shade(fur, back.tone + 6))
    back.polygon(((0, 3.08), (2.05, 3.1), (3.1, 3.85), (2.35, 4.8),
                  (0.8, 4.52), (0, 4.72)), shade(fur, back.tone + 24))
    back.polygon(((4.35, 3.1), (6.45, 3.02), (8, 3.5), (8, 4.4),
                  (6.4, 4.75), (5.24, 4.38)), shade(fur, back.tone - 11))


def laotie_details(parts, spec, hd):
    paint_fur_cap(parts["hat"], spec.cap, hd)
    hd.paint_head(parts["head"], spec.skin, spec.hair, "stern")

    body = parts["body"]
    hd.paint_tunic(body, spec, "wei")
    hd.paint_belt(body, spec.belt)
    front = body["front"]
    # The high blue-grey stand collar belongs to his old Northeastern Army tunic.
    front.polygon(((1.5, 0), (6.5, 0), (6.44, 0.85), (5.7, 1.62), (4.43, 2.32),
                   (3.57, 2.32), (2.18, 1.62), (1.5, 0.85)), hd.shade("464e56"))
    for x, direction in ((1.75, 1), (6.25, -1)):
        front.polygon(((x, 0), (x + 2 * direction, 0.36), (x + 2 * direction, 1.91),
                       (x + 0.7 * direction, 1.35), (x, 0.65)), hd.shade("738799"))
        front.line(((x, 0.13), (x + 1.86 * direction, 0.52)), hd.shade("9aa5ab"), 0.31)
    hd.button(front, 4, 1.5, "9b8b66", 0.22)
    tag = body["top"]
    for x in (0.65, 7.35):
        tag.rect((x - 0.5, 0.75, x + 0.5, 3.3), hd.shade("71443e", tag.tone))
        hd.radial_mark(tag, x, 1.55, 5, 0.38, 0.19, OCHRE)
        front.rect((x - 0.5, 0, x + 0.5, 0.51), hd.shade("71443e"))
    hd.ammo_pouch(front, 5.2, 7.4, 2.45, 3.5, "686049", "b3a471")
    hd.ammo_pouch(body["back"], 0.6, 7.5, 2.55, 3.35, "686049", "b3a471")


HD = {
    "wei_soldier": soldier_details,
    "wei_captain": captain_details,
    "wei_translator": translator_details,
    "wei_laotie": laotie_details,
}
