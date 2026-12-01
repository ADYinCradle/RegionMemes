"""Paint clean, 2x soldier skins in the classic player UV space.

Coordinates are local to each UV face, in 64x64 atlas units. Geometry is
drawn at 4x and area-sampled per face. Use half units for crisp 128px pixels.
"""

import math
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

    def bitmap(self, x, y, rows, color):
        """Stamp '#' pixels from a 128px mask at a half-unit-aligned position."""
        for row, pattern in enumerate(rows):
            for col, mark in enumerate(pattern):
                if mark == "#":
                    left, top = x + col / 2, y + row / 2
                    self.rect((left, top, left + 0.5, top + 0.5), color)

    def fill(self, color, start=0, stop=None):
        """Fill a horizontal region with a flat, face-toned color."""
        stop = self.height if stop is None else stop
        self.rect((0, start, self.width, stop), shade(color, self.tone))

    def fabric(self, color, start=0, stop=None):
        """Lay down cloth with a shoulder light and a single shaded fold."""
        stop = self.height if stop is None else stop
        w = self.width
        self.fill(color, start, stop)
        edge = stop - 1 / self.scale
        self.polygon(((0, start), (w * 0.74, start), (w * 0.40, start + 0.55),
                      (0, start + 0.80)), shade(color, self.tone + 8))
        self.polygon(((w - 0.5, start), (w, start), (w, edge),
                      (w - 1.25, edge), (w - 0.75, (start + stop) / 2)),
                     shade(color, self.tone - 9))


def paint_face(panel, skin, hair, expression="neutral"):
    """Draw the classic block eyebrows, eyes and mouth on flat skin."""
    panel.fill(skin)
    panel.fill(hair, stop=2)
    panel.rect((0, 2, 1, 2.5), shade(hair, panel.tone))
    panel.rect((7, 2, 8, 2.5), shade(hair, panel.tone))

    for x in (1, 5):
        panel.rect((x, 3, x + 2, 3.5), shade(hair, 13))
        if expression == "stern":
            inner = 2.5 if x == 1 else 5
            panel.rect((inner, 3.5, inner + 0.5, 4), shade(hair, 13))
        panel.rect((x, 4, x + 1, 5), shade(skin, 37))
        panel.rect((x + 1, 4, x + 2, 5), shade(hair, 5))
        panel.rect((x + 1, 4, x + 1.5, 4.5), shade(skin, 22))
    panel.rect((3, 6, 5, 6.5), shade(skin, -39))


def paint_head(head, skin, hair, expression="neutral"):
    """Paint all head faces, with the original flat hairline and ears."""
    paint_face(head["front"], skin, hair, expression)
    for side in ("right", "left", "back"):
        panel = head[side]
        panel.fill(skin)
        panel.fill(hair, stop=6 if side == "back" else 4)
        if side != "back":
            x = 1 if side == "left" else 6
            panel.rect((x, 4, x + 1, 5.5), shade(skin, panel.tone + 8))
            panel.rect((x + 0.5, 5, x + 1, 5.5), shade(skin, panel.tone - 10))
    head["top"].fill(hair)
    head["bottom"].fill(skin)


def radial_mark(panel, x, y, points, radius, inner, color):
    """Draw a cap badge or rank star centered at x, y."""
    vertices = []
    for i in range(points * 2):
        angle = math.pi * (i / points - 0.5)
        length = inner if i % 2 else radius
        vertices.append((x + length * math.cos(angle), y + length * math.sin(angle)))
    panel.polygon(vertices, shade(color))


def paint_helmet(hat, color):
    """Draw the M35 shell and its blue-and-white left-side decal."""
    hat["top"].fabric(color)
    for side in ("right", "front", "left", "back"):
        panel = hat[side]
        panel.rect((0, 0, 8, 8), (0, 0, 0, 0))
        rim = 3 if side == "front" else 4
        panel.fill(color, stop=rim)
        if side == "right":
            panel.rect((6, 3, 8, 4), (0, 0, 0, 0))
        elif side == "left":
            panel.rect((0, 3, 2, 4), (0, 0, 0, 0))
        panel.line(((0.5, 1.25), (2, 0.5), (5.5, 0.5), (7.5, 1.25)),
                   shade(color, panel.tone + 16), 0.5)
        start, end = (2, 8) if side == "left" else (0, 6) if side == "right" else (0, 8)
        panel.rect((start, rim - 0.5, end, rim), shade(color, panel.tone - 19))
    left = hat["left"]
    left.polygon(((1, 0.25), (4.05, 0.25), (3.95, 1.95), (2.55, 2.85), (1.1, 1.95)),
                 shade("23384d"))
    left.polygon(((1.25, 0.5), (3.8, 0.5), (3.65, 1.78), (2.55, 2.53), (1.4, 1.78)),
                 shade("3d5b7b"))
    radial_mark(left, 2.55, 1.45, 12, 1.02, 0.52, "f1e7cb")
    left.dot(2.55, 1.45, 0.40, shade("f2e8cd"))


def paint_field_cap(hat, color, *, badge="buttons", neck_flap=None):
    """Draw a three-texel cap with a star or twin buttons and optional flap."""
    for side, panel in hat.items():
        if side == "bottom":
            continue
        panel.rect((0, 0, 8, 8), (0, 0, 0, 0))
        panel.fabric(color, stop=8 if side == "top" else 3)
        if side == "top":
            panel.line(((4, 0.5), (4, 7.5)), shade(color, panel.tone - 10))
            continue
        panel.rect((0, 2, 8, 2.5), shade(color, panel.tone + 5))
        panel.rect((0, 2.5, 8, 3), shade(color, panel.tone - 23))
        if side == "back":
            panel.line(((4, 0), (4, 2)), shade(color, panel.tone - 14))

    front = hat["front"]
    front.rect((1.5, 2, 6.5, 2.5), shade(color, -6))
    if badge == "star":
        star = ("..#..", "..#..", "#####", ".###.", ".#.#.")
        front.bitmap(2.5, 0.5, star, shade("6b5739"))
        front.bitmap(2.5, 0, star, shade("e1c284"))
    elif badge == "buttons":
        for x in (3.35, 4.65):
            button(front, x, 1.25, "555d55", 0.32)
    if neck_flap:
        back = hat["back"]
        back.fill(neck_flap, start=3)
        for x, drift in ((1.4, -0.5), (3.9, 0.1), (6.4, 0.4)):
            back.polygon(((x, 3), (x + 0.35, 3), (x + drift + 0.52, 7.7),
                          (x + drift, 7.7)), shade(neck_flap, back.tone - 13))
            back.line(((x + 0.55, 3), (x + drift + 0.75, 7.5)), shade(neck_flap, back.tone + 6))
        back.rect((0, 7.5, 8, 8), shade(neck_flap, back.tone - 11))
        for side, x in (("left", 5), ("right", 0)):
            panel = hat[side]
            panel.polygon(((x, 3), (x + 2.75, 3), (x + 2.55, 7.45),
                           (x + 0.3, 7.75)), shade(neck_flap, panel.tone))
            edge = x + 1.5
            panel.line(((edge, 3), (edge - 0.15, 7.45)), shade(neck_flap, panel.tone - 13))


def button(panel, x, y, color, radius=0.21, tone=0):
    """Paint a rimmed stud with one highlight."""
    panel.dot(x, y + 0.12, radius, shade(color, tone - 27))
    panel.dot(x, y, radius, shade(color, tone))
    panel.line(((x - radius / 2, y - 0.14), (x, y - 0.14)), shade(color, tone + 28))


def pocket(panel, x, y, width, height, cloth, hardware):
    """Paint a sewn patch pocket and its pointed flap."""
    right, bottom = x + width, y + height
    panel.polygon(((x, y), (right, y), (right, bottom - 0.3), (right - 0.4, bottom),
                   (x + 0.35, bottom), (x, bottom - 0.3)), shade(cloth, -12))
    panel.line(((x + 0.23, y + 1), (x + 0.23, bottom - 0.35),
                (x + 0.6, bottom - 0.2), (right - 0.4, bottom - 0.2)), shade(cloth, 11))
    panel.polygon(((x - 0.12, y), (right + 0.1, y), (right + 0.1, y + 0.62),
                   (x + width / 2, y + 1.08), (x - 0.12, y + 0.62)), shade(cloth, 18))
    panel.line(((x, y + 0.1), (right, y + 0.1)), shade(cloth, 24))
    panel.line(((x, y + 0.65), (x + width / 2, y + 1.02), (right, y + 0.65)), shade(cloth, -19))
    button(panel, x + width / 2, y + 0.52, hardware, 0.16)


def paint_tunic(body, spec, camp):
    """Paint the basic tunic, including the placket and two or four pockets."""
    cloth = spec.cloth
    hardware = {"ri": "8d7951", "guo": "9b845f", "gong": "555c57", "wei": "94754e"}[camp]
    for side, panel in body.items():
        panel.fabric(cloth)
        if side in ("top", "bottom"):
            continue
        tone = panel.tone
        panel.line(((0.2, 11.3), (panel.width - 0.25, 11.3)), shade(cloth, tone - 18))
        panel.line(((0.2, 11.0), (panel.width - 0.25, 11.0)), shade(cloth, tone + 7))
        if side in ("left", "right"):
            panel.line(((0, 6.3), (0.8, 6.65), (1.5, 6.65)), shade(cloth, tone - 7))
    front = body["front"]
    front.rect((3.5, 0, 4.5, 11), shade(cloth, 6))
    front.line(((3.5, 0), (3.5, 11)), shade(cloth, -16))
    front.polygon(((1.15, 0), (3.47, 0), (3.65, 1.2), (2.15, 1.7), (1.1, 0.7)), shade(cloth, 15))
    front.polygon(((4.35, 0), (6.8, 0), (6.85, 0.7), (5.8, 1.7), (4.25, 1.2)), shade(cloth, 9))
    for y in (2.1, 4.1, 6.1, 9.8, 10.8):
        button(front, 3.95, y, hardware, 0.24)
    for x in (0.4, 5.05):
        pocket(front, x, 2.72, 2.55, 2.9, cloth, hardware)
        if spec.pockets == 4:
            pocket(front, x, 8.82, 2.55, 2.22, cloth, hardware)
    back = body["back"]
    back.line(((0, 0.7), (1.75, 1.35), (6.1, 1.35), (8, 0.7)), shade(cloth, -21))
    back.line(((4, 1.6), (4, 11.15)), shade(cloth, -21))
    back.line(((4.35, 1.6), (4.35, 11.15)), shade(cloth, 7))
    back.polygon(((0, 6.4), (2.2, 7.25), (3.6, 7.25), (1.1, 6.15)), shade(cloth, -12))
    for x in (1.0, 1.75, 6.2, 6.95):
        back.line(((x, 10.65), (x + 0.3, 10.65)), shade(cloth, back.tone + 5))


def buckle(panel, y, metal="ad9463"):
    """Paint a framed brass buckle centered on the front belt."""
    panel.rect((3, y, 5, y + 1.5), shade(metal, -31))
    panel.rect((3, y, 5, y + 0.5), shade(metal, 18))
    panel.rect((3.5, y + 0.5, 4.5, y + 1), shade("514032"))
    panel.rect((4, y + 0.5, 4.5, y + 1), shade(metal))


def paint_belt(body, style):
    """Wrap a leather belt around the torso and add its buckle and sling."""
    top = 7.25 if style in ("wide", "sam_browne") else 7.5
    for side in ("front", "back", "left", "right"):
        panel = body[side]
        tone = panel.tone
        panel.rect((0, top, panel.width, 8.75), shade("6b5035", tone))
        panel.line(((0, top), (panel.width, top)), shade("947452", tone))
        panel.line(((0, 8.55), (panel.width, 8.55)), shade("48372a", tone))
    if style == "sam_browne":
        shoulder_strap(body, 1.2, 5.95, 7.8)
    buckle(body["front"], 7.25 if top < 7.5 else 7.5)


def strap(panel, points, color="71543a", width=0.56):
    """Trace a strap along a sequence of local points with a lit edge."""
    panel.line(points, shade(color, -25), width + 0.25)
    panel.line(points, shade(color, panel.tone), width)
    panel.line(tuple((x - 0.18, y) for x, y in points), shade(color, panel.tone + 22))


def shoulder_strap(body, shoulder, hip, y, color="71543a", width=0.56):
    """Route one strap from the front around the shoulder and down the back."""
    strap(body["front"], ((shoulder, 0), (hip, y)), color, width)
    strap(body["top"], ((shoulder, 0), (shoulder, 4)), color, width)
    strap(body["back"], ((8 - shoulder, 0), (8 - hip, y)), color, width)


def ammo_pouch(panel, x, y, width, height, leather="745336", hardware="b49262"):
    """Paint a leather ammunition case with a separate rounded flap."""
    r, b = x + width, y + height
    tone = panel.tone
    panel.polygon(((x, y + 0.45), (x + 0.4, y), (r - 0.4, y), (r, y + 0.45),
                   (r, b - 0.45), (r - 0.45, b), (x + 0.45, b), (x, b - 0.35)),
                  shade(leather, tone - 29))
    panel.rect((x + 0.25, y + 0.65, r - 0.3, b - 0.25), shade(leather, tone))
    panel.polygon(((x, y + 0.35), (x + 0.4, y), (r - 0.4, y), (r, y + 0.35),
                   (r - 0.22, y + 0.95), (r - 0.65, y + 1.3),
                   (x + 0.52, y + 1.3), (x + 0.12, y + 0.95)),
                  shade(leather, tone + 21))
    panel.line(((x + 0.48, y + 1.4), (r - 0.55, y + 1.4)), shade(leather, tone - 24))
    button(panel, x + width / 2, y + 1.04, hardware, 0.25, tone)


def grenade(panel, x, y):
    """Paint the silhouette of a belt-hung stick grenade with wood and metal."""
    tone = panel.tone
    panel.rect((x - 0.5, y + 0.75, x + 0.5, y + 3.5), shade("674833", tone))
    panel.rect((x - 0.5, y + 1, x, y + 3.5), shade("a9794b", tone))
    panel.rect((x - 0.5, y + 3.25, x + 0.5, y + 3.5), shade("44392f", tone))
    panel.polygon(((x - 0.45, y), (x + 0.45, y), (x + 0.78, y + 0.35),
                   (x + 0.78, y + 1.4), (x - 0.78, y + 1.4), (x - 0.78, y + 0.35)),
                  shade("34372c", tone))
    panel.rect((x - 0.5, y + 0.25, x + 0.5, y + 0.55), shade("929272", tone))
    panel.rect((x - 0.75, y + 0.9, x + 0.75, y + 1.15), shade("69624b", tone))


def paint_field_pack(body):
    """Paint a two-strap infantry pack with canvas flap and rear pouches."""
    front, back = body["front"], body["back"]
    for x, bend in ((0.96, 0.2), (7.02, -0.2)):
        strap(front, ((x, 0), (x, 2), (x + bend, 4.1), (x, 7.7)))
        strap(body["top"], ((x, 0), (x, 4)))
        strap(back, ((x, 0), (x, 2)))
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
    ammo_pouch(back, 4.85, 7.75, 2.5, 2.9, "5d6452", "9a936c")
    ammo_pouch(back, 0.42, 7.9, 2.2, 2.7, "80704a", "ab915c")


def binoculars(panel, x=4, y=4.25):
    """Paint the neck cord, bridge and paired barrels of binoculars."""
    panel.line(((x - 1.55, 1.35), (x - 1.35, 3.35), (x - 0.95, y + 0.5)),
               shade("484842"), 0.4)
    panel.line(((x + 1.55, 1.35), (x + 1.35, 3.35), (x + 0.95, y + 0.5)),
               shade("484842"), 0.4)
    panel.rect((x - 1, y + 0.75, x + 1, y + 1.25), shade("35403a"))
    for offset in (-1, 1):
        center = x + offset
        panel.rect((center - 0.42, y, center + 0.42, y + 0.65), shade("353c39"))
        panel.polygon(((center - 0.5, y + 0.55), (center + 0.5, y + 0.55),
                       (center + 0.7, y + 1.95), (center + 0.48, y + 2.15),
                       (center - 0.48, y + 2.15), (center - 0.7, y + 1.95)),
                      shade("303936"))
        panel.line(((center - 0.32, y + 0.65), (center - 0.4, y + 1.55)), shade("778478"), 0.5)
        panel.rect((center - 0.5, y + 1.75, center + 0.5, y + 2), shade("9da89c"))


def map_case(body, leather="79573d"):
    """Hang a flat map case across the left hip and rear of the torso."""
    shoulder_strap(body, 7.1, 6.0, 7.9, width=0.72)
    back = body["back"]
    back.polygon(((0, 7.15), (4.05, 7.15), (4.23, 10.25),
                  (3.6, 11.25), (0, 11.25)), shade(leather, -29))
    back.rect((0, 7.4, 3.85, 10.95), shade(leather))
    back.polygon(((0, 7.15), (4.12, 7.15), (4.07, 8.55),
                  (3.6, 8.9), (0, 8.95)), shade(leather, 26))
    back.rect((0, 7.25, 3.65, 7.6), shade(leather, 41))
    back.line(((0, 9.05), (3.7, 8.95)), shade(leather, -22))
    for x in (0.95, 3.13):
        strap(back, ((x, 8.1), (x, 10.38)), width=0.4)
        button(back, x, 9.3, "bc9c70", 0.25)
    flank = body["left"]
    flank.rect((2.85, 7.15, 4, 11.25), shade(leather, flank.tone - 20))
    flank.rect((2.85, 7.15, 4, 8.9), shade(leather, flank.tone + 18))


def paint_stock_holster(body, leg):
    """Hang a C96 wooden stock holster from the right belt to the outer thigh."""
    strap(body["right"], ((1.7, 8.1), (1.65, 11.8)))
    clip = body["right"]
    clip.rect((1.25, 9.25, 2.25, 9.85), shade("ad8c60", clip.tone))
    for side, x, lean in (("front", 0.65, 0.26), ("right", 1.65, 0.48), ("back", 3.38, -0.22)):
        panel = leg[side]
        tone = panel.tone
        panel.polygon(((x - 0.8, 0), (x + 0.65, 0), (x + 0.75, 1.6),
                       (x + lean + 0.45, 4.7), (x + lean, 5.15),
                       (x + lean - 0.45, 4.75), (x - 0.75, 2.2)),
                      shade("56392a", tone))
        panel.polygon(((x - 0.5, 0.15), (x + 0.45, 0.15), (x + 0.49, 1.7),
                       (x + lean + 0.25, 4.58), (x + lean - 0.12, 4.83),
                       (x - 0.45, 2.33)), shade("9c6842", tone))
        panel.line(((x - 0.37, 0.3), (x - 0.32, 2), (x + lean - 0.17, 4.2)),
                   shade("be8b5b", tone))
        panel.rect((x - 0.7, 1, x + 0.6, 1.52), shade("49392d", tone))


def paint_rifleman(parts):
    """Fit the Japanese rifleman's front and rear ammunition cases."""
    body = parts["body"]
    ammo_pouch(body["front"], 0.18, 7.4, 2.62, 3.45)
    ammo_pouch(body["back"], 5.0, 7.25, 2.68, 3.55, "807454")


def paint_central_pack(parts):
    """Fit the Central Army infantryman's pack and belt accessory."""
    body = parts["body"]
    paint_field_pack(body)
    grenade(body["front"], 6.83, 8.12)


def paint_company_kit(parts):
    """Fit the company commander's folio, binoculars, and stock holster."""
    body = parts["body"]
    map_case(body)
    binoculars(body["front"])
    paint_stock_holster(body, parts["right_leg"])


HD_KITS = {
    ("ri", "rifleman", None): paint_rifleman,
    ("guo", None, "field_pack"): paint_central_pack,
    ("gong", "gong_captain", None): paint_company_kit,
}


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
    """Resolve the faction's tab palette, trim and rank marks."""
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
    """Place a mirrored pair of tabs with the specified rank marks."""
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
            x = 2.25 + (i - (count - 1) / 2) * 0.62
            radial_mark(panel, x_at(x), 0.8 + slant * (x - 1) / 2,
                        points, 0.65 if count == 1 else 0.29, 0.27 if count == 1 else 0.16, metal)


def paint_arm(arm, cloth, skin):
    """Paint a plain sleeve, cuff, and flat hand."""
    arm["top"].fabric(cloth)
    arm["bottom"].fill(skin)
    for side in ("right", "front", "left", "back"):
        panel = arm[side]
        tone = panel.tone
        panel.fabric(cloth, stop=10)
        panel.fill(skin, start=10)
        panel.line(((0.5, 1), (0.76, 4.75), (0.5, 8.6)), shade(cloth, tone - 12))
        panel.line(((1.25, 6.65), (2.25, 7), (3.45, 6.95)), shade(cloth, tone - 9))
        panel.rect((0, 9, 4, 9.5), shade(cloth, tone + 7))
        panel.rect((0, 9.5, 4, 10), shade(cloth, tone - 16))
        if side in ("front", "back"):
            button(panel, 3.25, 9.25, cloth, 0.22, tone=-15)


def paint_boot(panel, side, shoe, start=10):
    """Paint a shoe or tall boot with toe cap, seams, and sole."""
    tone = panel.tone
    panel.fill(shoe, start=start)
    panel.rect((0, start, 4, start + 0.5), shade(shoe, tone - 8))
    if side == "front":
        panel.rect((0.5, 11, 3.5, 11.5), shade(shoe, tone + 20))
        panel.rect((1.5, 10.5, 2.5, 11), shade(shoe, tone + 12))
    elif side == "back":
        panel.line(((2, start + 0.5), (2, 11.25)), shade(shoe, tone + 14))
    else:
        panel.line(((0.3, 11.15), (1.35, 10.7), (3.5, 10.75)), shade(shoe, tone + 14))
    panel.rect((0, 11.5, 4, 12), shade(shoe, tone - 21))


def paint_puttees(panel, color, quarter, start=4, stop=10):
    """Draw one quarter of a continuous spiral wrap from start to stop."""
    box = (0, round(start * panel.scale), panel.image.width, round(stop * panel.scale))
    band = Panel(panel.image.crop(box), panel.scale, panel.tone)
    band.fill(color)
    pitch = 1.43
    for turn in range(-1, math.ceil(band.height / pitch)):
        y = (turn + quarter / 4) * pitch + 0.42
        for shift, light, width in ((0, -21, 0.38), (0.43, 12, 0.25)):
            band.line(((0, y + shift), (band.width, y + shift + pitch / 4)),
                      shade(color, panel.tone + light), width)
    band.rect((0, 0, band.width, 0.5), shade(color, panel.tone + 7))
    panel.image.paste(band.image, box[:2])


def paint_legs(leg, spec):
    """Finish one standard trouser leg with wraps or boots from its spec."""
    boot_start = 10
    if spec.tall_boots or spec.legwear in ("boots", "riding_boots"):
        boot_start = 4
    elif spec.boots:
        boot_start = 5
    leg["top"].fabric(spec.trousers)
    for quarter, side in enumerate(("right", "front", "left", "back")):
        panel = leg[side]
        color, tone = spec.trousers, panel.tone
        panel.fabric(color)
        panel.line(((0.75, 0), (1, 1.5), (0.65, 3.65)), shade(color, tone - 13))
        panel.line(((2, 1.1), (2.75, 1.65), (2.55, 3.4)), shade(color, tone + 9))
        if spec.puttees and boot_start == 10:
            paint_puttees(panel, spec.puttees, quarter)
        paint_boot(panel, side, spec.shoes, boot_start)
    bottom = leg["bottom"]
    bottom.fill(spec.shoes)
    for y in (0.75, 1.75, 2.75, 3.55):
        bottom.line(((0.55, y), (3.4, y)), shade(spec.shoes, -25))


# The full inscription fits the outside face of the sleeve in one view.
BALU_GLYPH = (
    "..#..#..",
    "..#..#..",
    ".#....#.",
    "#......#",
    "........",
    "###..#..",
    "#.#..###",
    "###.#.#.",
    ".#...#..",
    "##..#.#.",
    ".#...###",
    "##...#.#",
    "###..###",
)


def paint_armband(sleeve, glyph, ink="44453d", cloth="cfccb6"):
    """Paint a wrap with an eight-pixel-wide inscription on its outside face."""
    top, bottom = 1.5, 9.5
    if len(glyph) > 14 or any(len(row) != 8 or set(row) - {".", "#"} for row in glyph):
        raise ValueError("HD armband needs up to 14 rows of eight '.' or '#' pixels")
    for side in ("right", "front", "left", "back"):
        panel = sleeve[side]
        panel.rect((0, 0, 4, panel.height), (0, 0, 0, 0))
        panel.rect((0, 2.5, 4, 7.5), shade(cloth, panel.tone - 16))
        panel.rect((0, 7.5, 4, 8), shade(cloth, panel.tone - 27))
    outer = sleeve["left"]
    outer.fill(cloth, top, bottom)
    outer.rect((0, top, 4, top + 0.5), shade(cloth, outer.tone + 14))
    outer.rect((0, bottom - 0.5, 4, bottom), shade(cloth, outer.tone - 23))
    start = top + ((16 - len(glyph)) // 2) / 2
    outer.bitmap(0, start, glyph, shade(ink, outer.tone))


def refine_skin(base, camp, unit, spec, scale, uv, tones, *, rank, paint_details=None):
    """Repaint supported parts, then compose the HD atlas face by face."""
    paint_scale = 4
    canvas = base.resize((64 * paint_scale, 64 * paint_scale), Image.Resampling.NEAREST)
    panels = {}
    for part, sides in uv.items():
        panels[part] = {}
        for side, box in sides.items():
            scaled = tuple(value * paint_scale for value in box)
            panels[part][side] = Panel(canvas.crop(scaled), paint_scale, tones[side])

    kit = HD_KITS.get((camp, spec.kit, spec.back_gear))
    plain_cloth = not any((spec.jacket, spec.outerwear, spec.civilian, spec.patchwork))
    legacy_gear = spec.holster or spec.binoculars or ((spec.kit or spec.back_gear) and not kit)
    if not (spec.civilian or spec.sunglasses or spec.kit in ("respirator", "colonel")
            or spec.headgear == "helmet"):
        paint_head(panels["head"], spec.skin, spec.hair, "stern" if spec.kit == "gong_captain" else "neutral")
    hat = panels["hat"]
    if spec.headwear == "m35":
        paint_helmet(hat, spec.cap)
    elif spec.headgear == "field":
        paint_field_cap(hat, spec.cap, badge="star", neck_flap=spec.neck_flap)
    elif spec.cap and not (spec.headgear or spec.headwear) and spec.cap_style == "field":
        paint_field_cap(hat, spec.cap)
    body = panels["body"]
    if plain_cloth and (paint_details or not legacy_gear):
        paint_tunic(body, spec, camp)
        if spec.belt:
            paint_belt(body, spec.belt)
        for limb in ("right", "left"):
            if not spec.gloves:
                paint_arm(panels[f"{limb}_arm"], spec.cloth, spec.skin)
            if not spec.breeches and spec.legwear in (None, "boots", "riding_boots"):
                paint_legs(panels[f"{limb}_leg"], spec)
        if kit:
            kit(panels)
    if rank:
        rank_tabs(body["front"], camp, rank)
    if camp == "gong" and unit.startswith("balu_") and spec.armband:
        paint_armband(panels["left_sleeve"], BALU_GLYPH, spec.armband_ink)
    if paint_details:
        paint_details(panels, spec)

    image = Image.new("RGBA", (64 * scale, 64 * scale))
    for part, sides in uv.items():
        for side, box in sides.items():
            face = panels[part][side].image
            if scale < paint_scale:
                width, height = (box[2] - box[0]) * scale, (box[3] - box[1]) * scale
                face = face.resize((width, height), Image.Resampling.BOX)
            image.paste(face, (box[0] * scale, box[1] * scale))
    return image
