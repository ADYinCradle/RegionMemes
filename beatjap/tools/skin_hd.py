"""Paint HD details in the classic player UV space.

Coordinates are in 64x64 texel units. Paint on a 4x grid and area-sample each
UV face for 2x, so a fractional stroke doesn't jump to a full-width texel.
The classic atlas preserves silhouettes and equipment outside the pilot.
"""

import math
import random
from functools import cache

from PIL import Image, ImageDraw


@cache
def shade(color, shift=0):
    return tuple(max(0, min(255, value + shift)) for value in bytes.fromhex(color))


class Panel:
    """An individual UV face, with drawing clipped at its own edges."""

    def __init__(self, image, scale, tone):
        self.image = image
        self.draw = ImageDraw.Draw(image)
        self.scale = scale
        self.tone = tone
        self.width = image.width / scale
        self.height = image.height / scale

    def xy(self, x, y):
        return int(x * self.scale + 0.5), int(y * self.scale + 0.5)

    def rect(self, box, color):
        x0, y0, x1, y1 = box
        left, top = self.xy(x0, y0)
        right, bottom = self.xy(x1, y1)
        self.draw.rectangle((left, top, max(left, right - 1), max(top, bottom - 1)), fill=color)

    def line(self, points, color, width=0.25):
        self.draw.line([self.xy(*point) for point in points], fill=color,
                       width=max(1, round(width * self.scale)))

    def polygon(self, points, color):
        self.draw.polygon([self.xy(*point) for point in points], fill=color)

    def dot(self, x, y, radius, color):
        self.draw.ellipse((*self.xy(x - radius, y - radius), *self.xy(x + radius, y + radius)),
                          fill=color)

    def material(self, color, start=0, stop=None):
        """Broad lighting across a cloth, skin, or leather panel."""
        stop = self.height if stop is None else stop
        first, last = self.xy(0, start)[1], self.xy(0, stop)[1]
        pixels = self.image.load()
        for y in range(first, last):
            v = (y - first + 0.5) / (last - first)
            for x in range(self.image.width):
                u = (x + 0.5) / self.image.width
                light = 13 * math.sin(math.pi * u) - 5 * u - 10 * v
                pixels[x, y] = (*shade(color, round(self.tone + light)), 255)


def add_grain(face, rng, cloth):
    """Keep detail within opaque pixels so it cannot expand overlay shapes."""
    pixels = face.load()
    for y in range(face.height):
        for x in range(face.width):
            red, green, blue, alpha = pixels[x, y]
            if alpha:
                weave = (2 if (x + y) % 2 else -2) if cloth else 0
                offset = rng.randint(-3, 3) + weave
                pixels[x, y] = tuple(max(0, min(255, c + offset))
                                     for c in (red, green, blue)) + (alpha,)


def paint_face(panel, skin, hair, expression):
    panel.material(skin)
    panel.polygon(((0, 0), (7.75, 0), (7.75, 2.25), (7, 2.75), (6.5, 1.75),
                   (2, 1.75), (1, 2.75), (0, 2.5)), shade(hair))
    panel.polygon(((0, 3), (0.75, 3.75), (0.75, 5.5), (2.15, 7.25), (2.5, 7.75),
                   (0, 7.75)), shade(skin, -19))
    panel.polygon(((7.75, 3), (7.25, 4.25), (7.15, 5.65), (6.05, 7.1), (5.75, 7.75),
                   (7.75, 7.75)), shade(skin, -20))
    panel.polygon(((0.8, 5.15), (2.2, 4.65), (3, 5.15), (2.5, 5.9), (1.3, 5.9)), shade(skin, 10))
    panel.polygon(((5.05, 5.1), (6.1, 4.65), (7.05, 5.15), (6.65, 5.85), (5.6, 5.75)), shade(skin, 4))

    for x, direction in ((1.0, 1), (7.0, -1)):
        brow_tip = 3.65 if expression == "stern" else 3.4
        panel.line(((x, 3.55), (x + 0.55 * direction, 3.25),
                    (x + 2 * direction, brow_tip)), shade(hair, 13), 0.35)
        panel.line(((x + 0.25 * direction, 4.1), (x + 1.75 * direction, 4.2)),
                   shade(hair, 24))
        panel.line(((x + 0.45 * direction, 4.4), (x + 1.65 * direction, 4.4)), shade(skin, 32))
        panel.dot(x + 1.19 * direction, 4.25, 0.24, shade(hair))

    panel.polygon(((3.75, 4.35), (3.35, 5.55), (3.9, 5.8), (4.22, 5.3)), shade(skin, 23))
    panel.line(((4.35, 4.75), (4.65, 5.65), (4.2, 5.8)), shade(skin, -26))
    if expression == "stern":
        panel.line(((2.65, 5.85), (2.5, 6.25)), shade(skin, -16))
        panel.line(((5.15, 5.85), (5.45, 6.25)), shade(skin, -16))
    panel.line(((2.9, 6.65), (3.55, 6.45), (4.4, 6.45), (5.05, 6.63)), shade("815746"))
    panel.line(((3.45, 6.95), (4.5, 6.95)), shade(skin, 9))
    panel.line(((2.5, 7.65), (3.35, 7.35), (4.7, 7.35), (5.5, 7.65)), shade(skin, -9))


def paint_head(head, spec, camp):
    paint_face(head["front"], spec.skin, spec.hair, "stern" if camp == "gong" else "neutral")
    for side in ("right", "left", "back"):
        panel = head[side]
        panel.material(spec.skin)
        if side == "back":
            panel.material(spec.hair, stop=5.9)
            panel.line(((0.25, 5.75), (2, 5.55), (3.8, 6), (5.6, 5.55), (7.75, 5.75)),
                       shade(spec.hair, -8))
            continue
        ear = 6.1 if side == "right" else 1.9
        panel.material(spec.hair, stop=3.75)
        panel.dot(ear, 4.55, 0.63, shade(spec.skin, -7))
        panel.line(((ear - 0.25, 4.25), (ear + 0.3, 4.55), (ear + 0.1, 4.9)), shade(spec.skin, 12))
    head["top"].material(spec.hair)


def radial_mark(panel, x, y, points, radius, inner, color):
    vertices = []
    for i in range(points * 2):
        angle = math.pi * (i / points - 0.5)
        length = inner if i % 2 else radius
        vertices.append((x + length * math.cos(angle), y + length * math.sin(angle)))
    panel.polygon(vertices, shade(color))


def paint_hat(hat, spec, camp):
    if camp == "guo":
        # Keep the M35 shell and side decal footprint from the original UV.
        for side, panel in hat.items():
            if side == "bottom":
                continue
            panel.line(((0.75, 1.25), (2.5, 0.5), (5.25, 0.5), (7.25, 1.35)),
                       shade(spec.cap, 18), 0.45)
            if side == "left":
                panel.polygon(((1.0, 0.1), (3.75, 0.1), (3.65, 1.95), (2.4, 2.85), (1.1, 1.95)),
                              shade("344b60"))
                radial_mark(panel, 2.45, 1.27, 12, 0.87, 0.5, "e0dcc4")
                panel.dot(2.45, 1.27, 0.4, shade("f1ead7"))
        return

    for side, panel in hat.items():
        if side == "bottom":
            continue
        panel.material(spec.cap, stop=8 if side == "top" else 3)
        if side == "top":
            panel.line(((3.75, 0.4), (3.75, 7.6)), shade(spec.cap, 13))
            continue
        panel.line(((0, 2.25), (8, 2.25)), shade(spec.cap, panel.tone - 8))
        panel.line(((0, 2.75), (8, 2.75)), shade(spec.cap, panel.tone - 29))
        if side == "back":
            panel.line(((3.75, 0), (4.25, 2.5)), shade(spec.cap, -16))
            panel.line(((3.25, 1.5), (4.65, 2.25)), shade(spec.cap, 14))

    front = hat["front"]
    front.line(((1, 2.45), (2.5, 2.85), (5.25, 2.85), (7, 2.45)), shade(spec.cap, -33), 0.45)
    if camp == "ri":
        radial_mark(front, 3.8, 1.2, 5, 1.11, 0.51, "d3b877")
        back = hat["back"]
        back.material(spec.neck_flap, start=3)
        for x in (0.8, 2.7, 4.65, 6.7):
            back.line(((x, 3.2), (x - 0.15, 5.55), (x + 0.15, 7.75)), shade(spec.neck_flap, -24), 0.35)
            back.line(((x + 0.4, 3.4), (x + 0.55, 7.35)), shade(spec.neck_flap, 9))
        back.line(((0, 7.6), (8, 7.6)), shade(spec.neck_flap, -24))
        for side, x in (("left", 5), ("right", 0)):
            panel = hat[side]
            panel.polygon(((x, 3), (x + 2.75, 3), (x + 2.55, 7.45),
                           (x + 0.3, 7.75)), shade(spec.neck_flap, panel.tone))
            panel.line(((x + 1.4, 3), (x + 1.15, 7.45)), shade(spec.neck_flap, -17))
    else:
        for x in (3.54, 4.2):
            button(front, x, 1.5, "565b52", 0.17)


def button(panel, x, y, color, radius=0.21, tone=0):
    panel.dot(x, y + 0.12, radius, shade(color, tone - 27))
    panel.dot(x, y, radius, shade(color, tone))
    panel.line(((x - radius / 2, y - 0.14), (x, y - 0.14)), shade(color, tone + 28))


def pocket(panel, x, y, width, height, cloth, hardware):
    right, bottom = x + width, y + height
    panel.polygon(((x, y), (right, y), (right, bottom - 0.3), (right - 0.4, bottom),
                   (x + 0.35, bottom), (x, bottom - 0.3)), shade(cloth, -12))
    panel.line(((x + 0.23, y + 1), (x + 0.23, bottom - 0.35),
                (x + 0.6, bottom - 0.2), (right - 0.4, bottom - 0.2)), shade(cloth, 11))
    panel.polygon(((x - 0.12, y), (right + 0.1, y), (right + 0.1, y + 0.62),
                   (x + width / 2, y + 1.08), (x - 0.12, y + 0.62)), shade(cloth, 15))
    panel.line(((x, y + 0.1), (right, y + 0.1)), shade(cloth, 24))
    panel.line(((x, y + 0.65), (x + width / 2, y + 1.02), (right, y + 0.65)), shade(cloth, -19))
    button(panel, x + width / 2, y + 0.52, hardware, 0.16)


def paint_tunic(body, spec, camp):
    cloth = spec.cloth
    hardware = {"ri": "8d7951", "guo": "9b845f", "gong": "555c57", "wei": "94754e"}[camp]
    for side, panel in body.items():
        panel.material(cloth)
        if side in ("top", "bottom"):
            continue
        tone = panel.tone
        panel.line(((0.2, 11.3), (panel.width - 0.25, 11.3)), shade(cloth, tone - 18))
        panel.line(((0.2, 11.0), (panel.width - 0.25, 11.0)), shade(cloth, tone + 9))
        for y in (6.3, 9.8):
            panel.line(((0, y), (0.85, y + 0.3), (1.6, y + 0.2)), shade(cloth, tone - 5))
            panel.line(((panel.width - 1.3, y + 0.45), (panel.width, y)), shade(cloth, tone + 11))
    front = body["front"]
    front.line(((3.55, 0), (3.55, 11)), shade(cloth, -23))
    front.line(((4.3, 1.3), (4.3, 11)), shade(cloth, 18))
    front.polygon(((1.15, 0), (3.47, 0), (3.65, 1.2), (2.15, 1.7), (1.1, 0.7)), shade(cloth, 15))
    front.polygon(((4.35, 0), (6.8, 0), (6.85, 0.7), (5.8, 1.7), (4.25, 1.2)), shade(cloth, 9))
    for y in (2.1, 4.1, 6.1, 9.8, 10.8):
        button(front, 3.9, y, hardware)
    for x in (0.4, 5.05):
        pocket(front, x, 2.72, 2.55, 2.9, cloth, hardware)
        if spec.pockets == 4:
            pocket(front, x, 8.82, 2.55, 2.22, cloth, hardware)
    back = body["back"]
    back.line(((0, 0.7), (1.75, 1.35), (6.1, 1.35), (8, 0.7)), shade(cloth, -21))
    back.line(((4, 1.6), (4, 11.15)), shade(cloth, -21))
    back.line(((4.35, 1.6), (4.35, 11.15)), shade(cloth, 7))
    back.polygon(((0, 6.4), (2.2, 7.25), (3.6, 7.25), (1.1, 6.15)), shade(cloth, -12))


def buckle(panel, y, metal="ad9463"):
    panel.rect((3.15, y, 4.85, y + 1), shade(metal, -28))
    panel.rect((3.4, y + 0.2, 4.6, y + 0.8), shade("604934"))
    panel.line(((3.15, y), (4.62, y), (4.62, y + 0.65)), shade(metal, 18))
    panel.line(((3.4, y + 0.5), (4.35, y + 0.5)), shade(metal))


def paint_belt(body, style):
    top = 7.5 if style in ("wide", "sam_browne") else 7.83
    for side in ("front", "back", "left", "right"):
        panel = body[side]
        tone = panel.tone
        panel.rect((0, top, panel.width, 8.75), shade("6b5035", tone))
        panel.line(((0, top), (panel.width, top)), shade("947452", tone))
        panel.line(((0, 8.55), (panel.width, 8.55)), shade("48372a", tone))
        for x in (0.5, 2.5, 5.6, 7.35):
            panel.line(((x, top + 0.25), (x + 0.2, top + 0.25)), shade("9f7c55", tone))
    if style == "sam_browne":
        strap(body["front"], ((1.2, 0), (5.95, 7.8)))
        strap(body["back"], ((6.8, 0), (2.05, 7.8)))
    buckle(body["front"], 7.64 if top < 7.8 else 7.83)


def strap(panel, points, color="71543a", width=0.56):
    panel.line(points, shade(color, -25), width + 0.25)
    panel.line(points, shade(color, panel.tone), width)
    panel.line(tuple((x - 0.18, y) for x, y in points), shade(color, panel.tone + 22))


def paint_field_pack(body):
    front, back = body["front"], body["back"]
    for x, bend in ((0.96, 0.2), (7.02, -0.2)):
        strap(front, ((x - 0.2, 0), (x, 2), (x + bend, 4.1), (x, 7.7)))
        front.rect((x - 0.37, 5.45, x + 0.38, 6.25), shade("b29561"))
        front.rect((x - 0.16, 5.65, x + 0.17, 6.08), shade("574432"))
    back.polygon(((0.6, 2), (1.4, 1.2), (6.55, 1.2), (7.35, 2),
                  (7.35, 7.6), (6.35, 8.55), (1.45, 8.55), (0.6, 7.65)), shade("584b39"))
    back.rect((1.15, 2.25, 6.8, 7.88), shade("7c7252"))
    back.line(((1.4, 3.65), (1.35, 7.25), (6.5, 7.25), (6.55, 3.65)), shade("a18f64"))
    back.rect((0.35, 1.35, 7.65, 2.9), shade("867658"))
    back.line(((0.45, 1.6), (7.47, 1.6)), shade("b49b6b"), 0.4)
    back.line(((0.45, 2.65), (7.47, 2.65)), shade("5b513c"))
    for x in (1.7, 6.25):
        strap(back, ((x, 1.25), (x + 0.1, 7.95)))
        button(back, x, 5.8, "b39762")
    pocket(back, 4.85, 7.75, 2.5, 2.9, "576051", "9a936c")
    pocket(back, 0.42, 7.9, 2.2, 2.7, "786945", "ab915c")


def paint_kit(body, camp):
    front, back = body["front"], body["back"]
    if camp == "ri":
        pocket(front, 0.22, 7.55, 2.55, 3.1, "6c5036", "ae8b58")
        pocket(back, 5.05, 7.35, 2.5, 3.55, "70664b", "a29062")
        return
    if camp == "guo":
        paint_field_pack(body)
        return
    strap(front, ((7.45, 0.05), (7.18, 4), (7.63, 7.65)))
    strap(back, ((0.58, 0), (1, 3.2), (2.37, 8.1)))
    pocket(back, 0.25, 7.12, 4.15, 4.4, "74513a", "b18b60")
    pocket(body["left"], 2.15, 7.6, 1.78, 3.85, "6e4e36", "b18b60")
    front.line(((2.65, 1.55), (3.25, 4.55), (4.65, 4.55), (5.3, 1.55)), shade("4c4a3d"))
    front.rect((2.75, 4.6, 5.12, 5.1), shade("4b534e"))
    for x in (3.22, 4.66):
        front.rect((x - 0.45, 4.5, x + 0.48, 6.05), shade("323834"))
        front.line(((x - 0.2, 4.8), (x - 0.2, 5.6)), shade("64706a"))
        front.line(((x - 0.37, 5.85), (x + 0.4, 5.85)), shade("78847e"))


def paint_stock_holster(body, leg):
    strap(body["right"], ((1.7, 8.1), (1.65, 11.8)))
    for side, x in (("front", 0.9), ("right", 1.9), ("back", 3.1)):
        panel = leg[side]
        panel.polygon(((x - 0.8, 0), (x + 0.45, 0), (x + 0.58, 2.65),
                       (x + 0.3, 4.8), (x - 0.43, 5.2), (x - 0.72, 3.75)), shade("765036", panel.tone))
        panel.line(((x - 0.5, 0), (x - 0.35, 3.8)), shade("aa7750", panel.tone))
        panel.line(((x - 0.55, 1.45), (x + 0.48, 1.45)), shade("4f382b", panel.tone))


# Type 98 references: JACAR A03022207000; AWM C965835 and REL29275.
JAPANESE_TABS = {
    "private": (1, False, False),
    "nco": (2, True, False),
    "lieutenant": (2, True, True),
    "colonel": (3, True, True),
    "lieutenant_general": (2, False, False),
}
# Nationalist 1936 Dress Regulations, Plate 16 (PDF pp. 20–22).
# https://commons.wikimedia.org/wiki/File:ROC1935-12-13-1936-01-20Law01422att2.pdf
NATIONALIST_TABS = {"private": (1, 0), "sergeant": (2, 1), "captain": (3, 2),
                   "colonel": (3, 3), "lieutenant_general": (2, 0)}


def rank_style(camp, unit, spec):
    if camp == "ri" and spec.collar_rank in JAPANESE_TABS:
        rank = spec.collar_rank
        count, braid, border = JAPANESE_TABS[rank]
        ground = "a34535" if rank != "lieutenant_general" else "b28b4f"
        metal = "e1bc75"
        stripes = (0.55,) if braid else ()
        if border:
            stripes = (0.14, *stripes, 1.02)
        points = 5
        tape = metal
    elif camp == "guo" and (spec.collar_1936 or unit == "central_soldier"):
        rank = spec.collar_1936 or "private"
        count, bands = NATIONALIST_TABS[rank]
        ground = "913d3b" if rank != "lieutenant_general" else "b49150"
        metal = "cbbb88" if rank in ("private", "sergeant") else "e0c385"
        stripes = {0: (), 1: (0.55,), 2: (0.17, 0.98), 3: (0.16, 0.55, 1.03)}[bands]
        points = 3
        tape = "555765" if rank == "sergeant" else metal
    elif camp == "wei" and not spec.civilian:
        # Interpret the generic wei units as 1940 Nanjing-regulation infantry.
        # Appendix 2/3 and Plate 13: plain enlisted tab, pip and gold trim for officers.
        count = 1
        ground, metal, points = "803c35", "ceb27e", 3
        stripes = (0.13, 0.55, 1.04) if spec.collar_rank else ()
        tape = metal
    else:
        return None
    return ground, metal, count, stripes, tape, points


def rank_tabs(panel, camp, style):
    ground, metal, count, stripes, tape, points = style
    for mirror in (False, True):
        def x_at(x):
            return 8 - x if mirror else x

        slant = 0.18 if camp == "ri" else 0.0
        panel.polygon(tuple((x_at(x), y) for x, y in
                            ((1.0, 0.13), (3.33, 0.13 + slant), (3.42, 1.45 + slant),
                             (1.08, 1.45))), shade(ground, -24))
        panel.polygon(tuple((x_at(x), y) for x, y in
                            ((1.14, 0.14), (3.15, 0.14 + slant), (3.22, 1.25 + slant),
                             (1.21, 1.25))), shade(ground))
        for y in stripes:
            panel.line(((x_at(1.23), y + 0.13), (x_at(3.14), y + 0.13 + slant)), shade(tape, -29))
        for i in range(count):
            x = 2.17 + (i - (count - 1) / 2) * 0.62
            radial_mark(panel, x_at(x), 0.68 + slant * (x - 1) / 2,
                        points, 0.49 if count == 1 else 0.27, 0.18, metal)


def paint_arm(panel, side, spec, tailored):
    cloth = spec.cloth
    if tailored:
        panel.material(cloth, stop=10)
        panel.material(spec.skin, start=10)
        panel.line(((0.25, 1), (0.6, 4.5), (0.4, 8.65)), shade(cloth, panel.tone - 16))
        panel.line(((0.7, 0.8), (1, 4), (0.85, 7.75)), shade(cloth, panel.tone + 10))
        panel.line(((1.3, 6.75), (2.15, 7.3), (3.65, 7.35)), shade(cloth, panel.tone - 11))
        panel.line(((0.6, 11.6), (1.35, 11.2), (2.5, 11.3)), shade(spec.skin, panel.tone - 16))
    panel.line(((0, 9.25), (4, 9.25)), shade(cloth, panel.tone - 13))
    panel.line(((0, 9.55), (4, 9.55)), shade(cloth, panel.tone + 13))
    if side in ("front", "back"):
        button(panel, 3.4, 9.4, cloth, 0.16, tone=-12)


def paint_foot(panel, side, spec, start):
    shoe, tone = spec.shoes, panel.tone
    panel.material(shoe, start=start)
    panel.line(((0, start + 0.2), (4, start + 0.2)), shade(shoe, tone - 17))
    if side == "front":
        panel.line(((0.45, 11), (1.2, 10.85), (2.8, 10.85), (3.55, 11)), shade(shoe, tone + 24))
        panel.line(((1.35, start + 0.35), (2.65, start + 0.35)), shade(shoe, tone + 17))
        panel.line(((1.48, start + 0.65), (2.5, start + 0.68)), shade(shoe, tone + 30))
    elif side == "back":
        panel.line(((1.9, start + 0.3), (1.85, 11.1)), shade(shoe, tone - 12))
        panel.line(((2.2, start + 0.3), (2.1, 11.1)), shade(shoe, tone + 15))
    else:
        panel.line(((0.3, 10.9), (1.15, 10.68), (2.58, 10.68), (3.75, 10.4)), shade(shoe, tone + 15))
    panel.line(((0, 11.35), (4, 11.35)), shade(shoe, tone + 13))
    panel.rect((0, 11.55, 4, 12), shade(shoe, tone - 21))


def paint_legs(legs, spec, tailored):
    for index, side in enumerate(("right", "front", "left", "back")):
        panel = legs[side]
        color, tone = spec.trousers, panel.tone
        if tailored:
            panel.material(color, stop=4)
            panel.line(((0.7, 0), (1.1, 1.6), (0.65, 3.75)), shade(color, tone - 15))
            panel.line(((2, 0.55), (2.75, 1.8), (2.65, 3.65)), shade(color, tone + 12))
        if spec.puttees:
            wrap = spec.puttees
            panel.material(wrap, start=4, stop=10)
            # Four faces are successive quarters of one continuous wrap.
            for y in (4.22, 5.67, 7.12, 8.57, 10.02):
                y0 = y + index * 1.45 / 4
                for delta, color in ((0, shade(wrap, tone - 20)), (0.26, shade(wrap, tone + 14))):
                    for x in range(4 * panel.scale):
                        v = y0 + (x / (4 * panel.scale)) * (1.45 / 4) + delta
                        if 4 <= v < 10:
                            panel.rect((x / panel.scale, v, (x + 1) / panel.scale,
                                        min(10, v + 0.2)), color)
            panel.line(((0, 4.05), (4, 4.05)), shade(wrap, tone + 7))
        boot_start = 4 if spec.tall_boots or spec.legwear in ("boots", "riding_boots") else 5 if spec.boots else 10
        if spec.legwear != "sandals":
            paint_foot(panel, side, spec, boot_start)
    if spec.legwear != "sandals":
        bottom = legs["bottom"]
        bottom.material(spec.shoes)
        for y in (0.65, 1.65, 2.65, 3.55):
            bottom.line(((0.55, y), (3.4, y)), shade(spec.shoes, -25))


def paint_armband(panel):
    # The existing characters remain wrapped over the three exposed sleeve faces.
    panel.line(((0, 2), (4, 2)), shade("d2cfb4", panel.tone))
    panel.line(((0, 7.75), (4, 7.75)), shade("9e9e87", panel.tone))


def refine_skin(base, camp, unit, spec, scale, uv, tones, *, pilot, rank):
    paint_scale = 4
    canvas = base.resize((64 * paint_scale, 64 * paint_scale), Image.Resampling.NEAREST)
    panels = {}
    for part, sides in uv.items():
        panels[part] = {}
        for side, box in sides.items():
            scaled = tuple(value * paint_scale for value in box)
            panels[part][side] = Panel(canvas.crop(scaled), paint_scale, tones[side])

    tailored = pilot or (not any((spec.jacket, spec.outerwear, spec.civilian, spec.patchwork,
                                  spec.kit, spec.back_gear, spec.binoculars, spec.holster)))
    if pilot:
        paint_head(panels["head"], spec, camp)
        paint_hat(panels["hat"], spec, camp)
    elif not (spec.civilian or spec.sunglasses or spec.kit == "respirator"
              or spec.headgear == "helmet" or unit == "ri_colonel"):
        paint_face(panels["head"]["front"], spec.skin, spec.hair, "neutral")
    body = panels["body"]
    if tailored:
        paint_tunic(body, spec, camp)
        if spec.belt:
            paint_belt(body, spec.belt)
    if pilot:
        paint_kit(body, camp)
    if rank:
        rank_tabs(body["front"], camp, rank)

    for limb in ("right", "left"):
        for side in ("front", "back", "left", "right"):
            if not (spec.jacket or spec.outerwear or spec.gloves or spec.civilian):
                paint_arm(panels[f"{limb}_arm"][side], side, spec, tailored)
        paint_legs(panels[f"{limb}_leg"], spec, tailored)
    if spec.armband:
        for side in ("front", "back", "left"):
            paint_armband(panels["left_sleeve"][side])
    if pilot and camp == "gong":
        paint_stock_holster(body, panels["right_leg"])

    image = Image.new("RGBA", (64 * scale, 64 * scale))
    for part, sides in uv.items():
        for side, box in sides.items():
            face = panels[part][side].image
            if scale < paint_scale:
                width, height = (box[2] - box[0]) * scale, (box[3] - box[1]) * scale
                face = face.resize((width, height), Image.Resampling.BOX)
            rng = random.Random(f"beatjap/soldier/hd/{camp}/{unit}/{part}/{side}/{scale}")
            add_grain(face, rng, cloth=part != "head")
            image.paste(face, (box[0] * scale, box[1] * scale))
    return image
