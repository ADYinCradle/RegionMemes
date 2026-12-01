"""Draw the Beatjap skin pilot and render its comparison sheets with Pillow.

Run with Python 3.10+ in isolated mode:
    python -I beatjap/tools/skin_pilot.py

Skin grids use Java's player UVs. Equipment uses Bedrock 1.12 per-face UVs.
One model unit is 1/16 of a block. The grids contain every color choice;
there is no noise, palette randomization or interpolation of texture pixels.
"""

import json
import math
import os
import runpy
import subprocess
from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
PILOT = TOOLS / "skin_pilot"
OUTPUT = PILOT / "out"
SOURCE = PILOT / "sources" / "miku_official_base.png"
PREVIEW = ROOT / "_preview"
OLD_SKINS = "beatjap/src/main/resources/assets/beatjap/textures/entity/soldier"
NEAREST = Image.Resampling.NEAREST

# Share the non-mirrored Java cube layout with the existing skin generator.
cube_uv = runpy.run_path(str(TOOLS / "skin_assets.py"))["cube_uv"]
WALLS = ("right", "front", "left", "back")
SIDES = (*WALLS, "top", "bottom")


def save_texture(image, path):
    # Keep unchanged textures byte-identical across PNG encoder versions.
    try:
        with Image.open(path) as existing:
            if (existing.mode == image.mode and existing.size == image.size
                    and existing.tobytes() == image.tobytes()):
                return
    except OSError:
        pass
    image.save(path)


def palette(keys, colors):
    return {key: "#" + color for key, color in zip(keys, colors.split(), strict=True)}


COMMON = palette(
    "hHiIKMESLlbrRgGtTWwNnQqcaAdDF",
    "26272b 3d3837 674b39 937254 241d20 89534d f1e0ba c18866 "
    "eabd91 dba780 664433 422f25 895940 9b2d32 ec8270 "
    "3f5166 55748a d9e1bd afac91 cbba8d 948769 4c4d40 706750 "
    "473229 b38448 e6bb66 273033 465152 73807a",
)
FABRIC = {
    "japan": palette("01234", "47402d 685d3b 877746 a4955d bfb178"),
    "balu": palette("01234", "323a41 49555d 616f76 7d8b90 9fa9a5"),
    "central": palette("01234", "393c2a 53543a 6b7048 90945e a7ab73"),
    "miku": palette("01234", "4e352a 735134 986a3f bc8e54 d7ad68"),
}
EXTRA = {
    "miku": palette("XYZVJPx", "521b2d 85263b b33349 d65159 ef7c64 f7d79e 634036"),
    "central": palette("XYZ", "5c2931 973d3a cd6753"),
}


@lru_cache
def skin_uv(arm_width):
    return {
        "head": cube_uv(0, 0, 8, 8, 8),
        "hat": cube_uv(32, 0, 8, 8, 8),
        "body": cube_uv(16, 16, 8, 12, 4),
        "jacket": cube_uv(16, 32, 8, 12, 4),
        "right_arm": cube_uv(40, 16, arm_width, 12, 4),
        "right_sleeve": cube_uv(40, 32, arm_width, 12, 4),
        "left_arm": cube_uv(32, 48, arm_width, 12, 4),
        "left_sleeve": cube_uv(48, 48, arm_width, 12, 4),
        "right_leg": cube_uv(0, 16, 4, 12, 4),
        "right_trouser": cube_uv(0, 32, 4, 12, 4),
        "left_leg": cube_uv(16, 48, 4, 12, 4),
        "left_trouser": cube_uv(0, 48, 4, 12, 4),
    }


def pixel_grid(rows, colors, scale=1):
    """A dot is empty. Whitespace separates rows."""
    rows = rows.split()
    tile = Image.new("RGBA", (len(rows[0]), len(rows)))
    if any(len(row) != tile.width for row in rows):
        raise ValueError(f"Uneven pixel grid: {rows!r}")
    rgba = {key: (*bytes.fromhex(color[1:]), 255) for key, color in colors.items()}
    rgba["."] = (0, 0, 0, 0)
    tile.putdata([rgba[key] for row in rows for key in row])
    return tile.resize((tile.width * scale, tile.height * scale), NEAREST) if scale != 1 else tile


class Skin:
    def __init__(self, design, scale, arm_width=4):
        self.scale = scale
        self.uv = skin_uv(arm_width)
        self.image = Image.new("RGBA", (64 * scale, 64 * scale))
        self.colors = COMMON | FABRIC[design] | EXTRA.get(design, {})

    def bounds(self, part, side):
        return tuple(i * self.scale for i in self.uv[part][side])

    def paint(self, part, side, rows, at=(0, 0), fine=False):
        if fine and self.scale == 1:
            return
        unit = 1 if fine else self.scale
        tile = pixel_grid(rows, self.colors, unit)
        x0, y0, x1, y1 = self.bounds(part, side)
        x, y = x0 + at[0] * unit, y0 + at[1] * unit
        if x < x0 or y < y0 or x + tile.width > x1 or y + tile.height > y1:
            raise ValueError(f"{part}/{side} grid {tile.size} at {at} exceeds UV face")
        self.image.alpha_composite(tile, (x, y))

    def clear(self, part, side, rect):
        x0, y0, _, _ = self.bounds(part, side)
        x, y, x1, y1 = (i * self.scale for i in rect)
        self.image.paste((0, 0, 0, 0), (x0 + x, y0 + y, x0 + x1, y0 + y1))

    def panel(self, part, faces):
        for side, rows in faces.items():
            self.paint(part, side, rows)


FACES = {
    "japan": """
        HHHHHhhh HhHhHHhH HLLLlLlH iKLLlLKI ILEKLEKi
        iLLLlLli iLlMMLlI IillllIi
    """,
    "balu": """
        HHHHhhHH HiHhHHhH HLLLLllH ILhLlKhI
        iEKLLEKi iLLLLLli iLLLMllI IiiLLiIi
    """,
    "central": """
        HHHHhHHH HHHhiihH HLLLLllH IHHLlKhI
        iEKLLEKi iLLLLLli iLMMllII IIIiiIih
    """,
}
HAIR = {
    "right": """
        hhhHhhHH hhhhHHHH hhhhHHHH
        hHHHHiHh hhhHLIih hhHHLIhh hhHHIlii hhHhIiiI
    """,
    "left": """
        hhhhhHHH hhhhHHHH hhhHHHHH
        hhiHHHHH hhILhHHh hiILhHHh hIlIhHHh hIIihhhh
    """,
    "back": """
        HHHHHhhh HHHHhhhh HHHHHhHh HHHHHHHh
        hHHHHHhh hHHHHhhh ihhhhHhh IIIiiIhh
    """,
    "top": """
        hhhHHhhh hHHHHhhh HHHHHHhh HHhHHHHh
        HHhHHHHh HHhHHHhh hHHHHhhh hhhhhhhh
    """,
    "bottom": """
        IiilliiI IiiLLiiI iilllIiI IiiIIIII
        IhhhIIhh IhhhhHhh hhhhHhhh hhhhhhhh
    """,
}

HAT_TOP = """
    12223321 23444432 34443332 34333321
    33433321 33323221 23232211 12221110
"""
HAT_SIDES = {
    "right": "12333321 23333221 22222211 0011....",
    "left": "23333221 33332221 12222211 ....1100",
    "back": "12233221 23322211 12211111",
}


def draw_soldier_head(skin, design):
    skin.panel("head", HAIR | {"front": FACES[design]})
    if design == "central":
        skin.colors |= palette("56789", "2b302b 3a453b 526053 687a65 839381")
        skin.panel("hat", {
            "top": HAT_TOP.translate(str.maketrans("01234", "56789")),
            "front": "67888876 78888776 77777766 65555556",
            "left": "78887766 88877666 7tW76666 67566665 55....55",
            "right": "66777887 66677877 66667777 55666676 55....55",
            "back": "67777776 77777666 67766666 56666665 .555555.",
        })
        skin.paint("hat", "left", ".ttt. ttWtt tWWWt ttWtt .ttt.", (4, 4), fine=True)
        skin.paint("hat", "front", ".888888886....", (1, 2), fine=True)
        return

    skin.panel("hat", HAT_SIDES | {"top": HAT_TOP})
    if design == "japan":
        skin.panel("hat", {
            "front": "13344321 233AA321 22233221 .000000.",
            "back": "12233221 23322211 12211111 22321321 23212321 23212321 23.122.1 .1.01..0",
            "left": "23333221 33332221 12222211 0....221 .....221 .....221 .....21. ......1.",
            "right": "12333321 23333221 22222211 122....0 122..... 122..... .12..... .1......",
        })
        skin.paint("hat", "front", "..43A4.. ...AAA.. ...A.A..", (4, 2), fine=True)
        skin.paint("hat", "back", "22...2..2.22.. .23..2..2..2..", (1, 10), fine=True)
    else:
        skin.paint("hat", "front", "13344331 234tW321 33332221 10000001")
        skin.paint("hat", "front", "..3ttt.. ..tWWt.. ..tWWt.. ...tt...", (4, 1), fine=True)
        skin.paint("hat", "top", ".34444. 3444333 3443332", (2, 2), fine=True)

    # A second-res texel breaks each cloth edge where opposing sides meet.
    skin.paint("hat", "left", "...3332211...", (1, 3), fine=True)


TORSO_PANELS = {
    "front": """
        43400433 34311232 33332222 33322221
        33222321 33222321 32223221 33222221
        33222221 32322221 32221211 11111110
    """,
    "right": """
        2343 3333 3323 3233 3232 3232
        3222 3222 3232 3222 2212 1111
    """,
    "left": """
        3322 3221 3221 2211 2111 2211
        2211 2221 2211 2110 2210 1110
    """,
    "back": """
        43333221 33333222 33322221 33323221
        33223221 32223221 32222221 32322211
        32322221 32322121 32222111 11111110
    """,
    "top": "34444433 43000032 33000032 33333322",
    "bottom": "11111110 11111110 12211110 11111100",
}
TUNIC_FRONTS = {
    "japan": """
        43400433 31311212 33221221 33221221
        32221211 33221221 32221221 32222221
        33221221 32321211 32221211 11111110
    """,
    "balu": """
        33400433 34311232 33332222 33232221
        33222221 33222321 32223221 33222221
        33222221 32322221 32221211 11111110
    """,
    "central": """
        43400433 34311232 33332222 33322221
        33222321 32222321 32223221 33222221
        33222221 32322221 32221211 11111110
    """,
}


def draw_tunic(skin, design):
    skin.panel("body", TORSO_PANELS | {"front": TUNIC_FRONTS[design]})
    collars = {
        "japan": ".r100r.. .gr.rg.. ....1...",
        "balu": ".310013. ..32.2.. ....1...",
        "central": ".X100X.. .YZ.ZY.. ....1...",
    }
    skin.paint("jacket", "front", collars[design])
    skin.paint("jacket", "front", "443.a332 332.122. .1...1..",
               (0, 3))
    skin.paint("jacket", "front", ".........aaa.... 334333..rar.3222 .32221..1a..222.",
               (0, 6), fine=True)
    skin.paint("jacket", "front", "bLbcbbb. bRaabbbr rrrrrrrr", (0, 7))
    skin.paint("jacket", "right", "bbRb rrbr rrrr", (0, 7))
    skin.paint("jacket", "left", "bbrb brbr rrrr", (0, 7))
    skin.paint("jacket", "back", "bbRbbbbb bRbbbbbr rrrrrrrr", (0, 7))
    skin.paint("jacket", "front", "...cc Aa.c. Aaac. ..c..", (4, 15), fine=True)

    if design == "japan":
        # Senninbari usually sits under the tunic. A folded end peeks out.
        skin.paint("jacket", "front", "Ww. gt. w..", (0, 9))
        skin.paint("jacket", "front", "WWww Wgww Wtww ww.. ..w.", (0, 18), fine=True)
        skin.paint("jacket", "front", "rgr rtr", (2, 2), fine=True)
        skin.paint("jacket", "front", "rgr rtr", (11, 2), fine=True)
        skin.paint("jacket", "front", "bRr .br", (5, 9))
        skin.paint("jacket", "back", "..3..2.. ....2... ....11..", (0, 2))
    elif design == "balu":
        skin.paint("jacket", "front", "Rb...... .Rr..... ..br.... ...Rb... ....br.. .....Rb. ......br", (0, 1))
        skin.paint("jacket", "back", "......Rb .....br. ....Rb.. ...br... ..Rb.... .br..... Rb......", (0, 1))
        skin.paint("jacket", "front", "bARr .rbr", (3, 9), fine=True)
        # A compact, purely pictorial stick-grenade silhouette on the belt.
        skin.paint("jacket", "left", "..dd .adF .bDD .b.. .r..", (0, 6))
        skin.paint("jacket", "front", "rr..r.nn .r...dn. .....dr.", (0, 9))
        skin.paint("jacket", "front", ".d. .F. .D. .b. ..r", (5, 6))
    else:
        skin.paint("jacket", "front", ".Rb..... .br..... ..Rb.... ...br... ....Rb.. .....br. ......Rb", (0, 0))
        skin.paint("jacket", "back", "bb....bb br....br br....br br....br bR....br br....br br....br", (0, 0))
        skin.paint("jacket", "front", "rr..rr.. bR..Rb.. rr..rr..", (0, 7))
        skin.paint("jacket", "front", "bRaR .bbc YZY.", (0, 2), fine=True)
        skin.paint("jacket", "back", "Rb....bR br....rb", (0, 10))


SLEEVE_FRONT = """
    4333 3332 3332 3322 3232 3232
    3322 3222 3221 1110 LllS illI
"""
SLEEVE_OUT = """
    3443 4333 3332 3322 3222 3321
    3221 3221 2211 1110 LllS SllI
"""
SLEEVE_IN = """
    3221 3221 2221 2221 2211 2211
    2221 2211 2110 1110 llSS IlSI
"""
SLEEVE_BACK = """
    3332 3322 3322 3222 3222 3221
    2221 3221 3211 1110 lllS illI
"""
BALU_PATCH = """
    tttttttttttt WWtWWWWWWtWW WWtWWWttWttt
    WtWtWWtWtWtW WtWtWWttttWt tWWWtWWtWttt
    tWWWtWWtttWt WWWWWWttWttt tttttttttttt
"""
BALU_PATCH_HD = """
    tttttttt tWWWWWWt tWWWWtWt tWWtWtWt tWWtWtWt tWtWWWtt
    ttWWWWWt tWWWWWWt WWWWtWWW tttWtttW tWtttWtW
    tttWttWW WtWWtttW WtttWWtt WtWttttW ttWtWWtW
    ttWttttW tttttttt
"""


def draw_soldier_arms(skin, design):
    for hand in ("right", "left"):
        arm, sleeve = f"{hand}_arm", f"{hand}_sleeve"
        inner = "left" if hand == "right" else "right"
        skin.panel(arm, {
            "front": SLEEVE_FRONT, "back": SLEEVE_BACK,
            hand: SLEEVE_OUT, inner: SLEEVE_IN,
            "top": "4443 4443 4333 3322", "bottom": "iiII iLLI illI IIII",
        })
        skin.paint(sleeve, hand, ".443 .33. .... .... .... .... .... .3.. 122. 100.")
        skin.paint(sleeve, "front", ".34. .... .... .... .... .... .3.. .21. 221. 001.")
        skin.paint(sleeve, "back", "..32 .... .... .... .... .... .... .2.. 221. 110.")
        skin.paint(sleeve, "top", ".44. .44. .33. ....")
        skin.paint(sleeve, hand, ".44. .33. .... .22. 122. 10a.", (2, 13), fine=True)
        skin.paint(arm, "front", "..33... ..332.. ..22... ..2....", (1, 8), fine=True)
        if design == "balu" and hand == "left":
            if skin.scale == 1:
                # Three faces give the standard skin twelve texels around the sleeve.
                for index, side in enumerate(("front", "left", "back")):
                    start = index * 4
                    panel = " ".join(row[start:start + 4] for row in BALU_PATCH.split())
                    skin.paint(sleeve, side, panel, (0, 1))
            else:
                skin.clear(sleeve, "left", (0, 0, 4, 11))
                skin.paint(sleeve, "left", BALU_PATCH_HD, (0, 0), fine=True)
                skin.paint(sleeve, "left", "12222. 10000.", (1, 18), fine=True)
                skin.paint(sleeve, "front", "...W ...w ...t", (0, 2))
        elif design == "central":
            skin.paint(sleeve, hand, ".43. .21.", (0, 0))
            skin.paint(sleeve, hand, ".443. .332. .21..", (2, 0), fine=True)


TROUSER_FRONT = """
    3332 3322 3232 3221 3221
    nNqQ NNQQ NQnQ nqQQ QQQq
    cddc ccca
"""
TROUSER_OUT = """
    4332 4332 3332 3221 2211
    NnQQ NQQq nNqQ NNQQ QQQq
    dddc ccca
"""
TROUSER_BACK = """
    3222 3222 3221 2221 2211
    nqqQ NnQQ NNQQ NQnQ qQQQ
    dddc ccca
"""
WRAP_FRONT = "Nn.. .nN. ...q Nn.. ..qq"
WRAP_OUT = ".Nn. ...N nN.. ..Nq .qq."
WRAP_BACK = "..NQ nQ.. .N.. ..q. qqq."
WRAP_HD = """
    NNnn.... ...nn... ....nnN. ......NN ........
    ......qq NNn..... ..NNn... ....nqq. ......qq
"""


def draw_soldier_legs(skin, design):
    if design == "japan":
        skin.colors |= palette("NnQq", "b3a06e 9a885b 706341 8a794f")
    elif design == "central":
        skin.colors |= palette("NnQq", "a19770 8b825b 655e46 7d7453")
    for hand in ("right", "left"):
        part, shell = f"{hand}_leg", f"{hand}_trouser"
        inner = "left" if hand == "right" else "right"
        side = TROUSER_OUT if design != "balu" else TROUSER_OUT.replace("cdd", "dcd")
        skin.panel(part, {
            "front": TROUSER_FRONT, "back": TROUSER_BACK, hand: side,
            inner: TROUSER_BACK, "top": "3332 3322 3222 2221",
            "bottom": "cccc cccc ccaa caaa",
        })
        skin.paint(shell, "front", ".3.. .3.. .2.. ..2.", (0, 1))
        skin.paint(shell, "front", WRAP_FRONT, (0, 5))
        skin.paint(shell, hand, WRAP_OUT, (0, 5))
        skin.paint(shell, "back", WRAP_BACK, (0, 5))
        skin.paint(shell, inner, ".N.. ...Q nQ.. ..N. .qq.", (0, 5))
        skin.paint(shell, "front", WRAP_HD, (0, 10), fine=True)
        skin.paint(shell, hand, ".NNn.... ..qq.... NN...... ....NNQ.", (0, 10), fine=True)
        skin.paint(shell, "back", "....NnQ. NN...... ...NNn.. ......q.", (0, 10), fine=True)
        if design == "balu":
            skin.paint(part, "front", "dFFd ccac", (0, 10))
            skin.paint(part, hand, "Fddd acca", (0, 10))
            skin.paint(shell, "front", ".dF.", (0, 10))
        else:
            skin.paint(shell, "front", ".dc.", (0, 10))
            skin.paint(part, "front", ".dFFd... .dddd...", (0, 20), fine=True)


def make_soldier(design, scale):
    skin = Skin(design, scale)
    draw_soldier_head(skin, design)
    draw_tunic(skin, design)
    draw_soldier_arms(skin, design)
    draw_soldier_legs(skin, design)
    return skin.image



MIKU_TUNIC = {
    "front": """
        43300433 43411433 44433332 34333321
        34333221 33333221 33233221 33232221
        33332221 22221110 1Z1Z1Y1X 01Y101X0
    """,
    "right": """
        443J 4333 4333 3333 3332 3232
        3232 3222 3222 2111 1Z1Y 01Y0
    """,
    "left": """
        2332 3222 3221 2211 3221 2211
        2111 2211 2111 1110 1Y1X 01X0
    """,
    "back": """
        43433433 33333322 33333221 33332221
        33332221 33232221 33223221 32232221
        32222221 22222110 1Z1Z1Y1X 01Y101X0
    """,
    "top": "43444433 43000033 33000032 33333332",
    "bottom": "1Y1Y1X1X 01Y101X0 1X1Y1Y1X 01Y101X0",
}
MIKU_CAPE = """
    .JZZZYV. ZJZZZYVY JVZZZYVY ZVZZZYZY
    ZVZZYZZY ZVZZYZZY ZVZZYZZX VZZZYZZX
    VZZYZZYY ZZZYZZYX ZJZZZZYX YVZYZYXX
"""


def make_miku(source):
    if source.size != (64, 64):
        raise ValueError(f"Expected a 64 x 64 Miku source, got {source.size}")
    skin = Skin("miku", 1, arm_width=3)

    # Draw the cap beneath the exact original head and hat pixels. Its empty
    # space leaves the dark headset, bangs and twin-tail ends as in the source.
    skin.panel("hat", {
        "front": ".2333A2. .332.AAA 0......A",
        "right": "....1233 ...12343 ....2221",
        "left": "33221... 333221.. 02221...",
        "top": """
            ........ ..1221.. .234432. .344432.
            .344332. .333322. .233321. ..1111..
        """,
    })
    skin.image.alpha_composite(source.crop((0, 0, 64, 16)), (0, 0))
    skin.panel("body", MIKU_TUNIC)
    skin.paint("jacket", "front", """
        .Y100Y.. .Z4PA4Y. .3..3...
        ...A3... 44.43.3. ....3...
        ...A3... ....3... rRrAabrr .XZZZYX.
    """)
    skin.paint("jacket", "right", "...Y ...V ...Z ...Z ...Y ...Y ...Y ...Y ...X .rXX")
    skin.paint("jacket", "left", "Y... Z... Z... Y... Z... Y... Y... Y... X... XXr.")
    skin.paint("jacket", "back", MIKU_CAPE)
    skin.paint("jacket", "top", "ZZ....ZY Y......X")

    for hand in ("right", "left"):
        arm, sleeve = f"{hand}_arm", f"{hand}_sleeve"
        inner = "left" if hand == "right" else "right"
        skin.panel(arm, {
            "front": "443 443 433 433 333 323 323 322 111 222 ELL LlS",
            "back": "433 333 323 333 323 322 322 321 111 222 LLl lSS",
            hand: "4343 4333 3333 3333 3233 3232 3232 3222 1111 2221 ELLl LllS",
            inner: "3322 3222 3221 3221 3221 2211 3211 2211 1110 2211 LLlS llSS",
            "top": "444 444 433 433", "bottom": "Lll lll llS lSS",
        })
        skin.panel(sleeve, {
            "front": "J3. Y.. ... ... ... ... ... 43. 1A1 0r0",
            hand: ".JZ. .Y3. .... .... .... .... .... .43. 1A11 0r00",
            "back": "..Y ..Z ... ... ... ... ... .3. 1a1 000",
            inner: ".... .... .... .... .... .... .... .... 1111 0000",
            "top": ".J. YZ. .Z. ...",
        })
        leg, shell = f"{hand}_leg", f"{hand}_trouser"
        skin.panel(leg, {
            "front": """
                Z2Z1 Y1Z1 X0Y0 ELll LllS
                b0x0 dxdc dDDc DFdc DFdc DDdc cccc
            """,
            "back": """
                Z2Y1 Z1Y1 Y0X0 LllS llSS
                bxx0 dddc dddc dDdc dDdc dddc cccc
            """,
            hand: """
                Z2Z1 Y1Y1 X0X0 ELlS LllS
                bxx0 dddc ddDc dDFc ddDc dDDc cccc
            """,
            inner: """
                Y2Y1 Y1X1 X0X0 LllS llSS
                x0x0 ddcc ddcc ddcc dddc ddcc cccc
            """,
            "top": "1Z1Y 1Z1Y 1Y1X 1Y1X", "bottom": "cccc cccc cccc cccc",
        })
        skirt_hem = {
            "front": ".Z1. .Y.. Y.X.",
            hand: ".Z1. Y.Y. .X.X",
            inner: ".... .Y.. ..X.",
        }
        skin.panel(shell, skirt_hem | {"back": (
            "ZYXX ZZYX ZYXX ZYX. YX.. X..." if hand == "left"
            else "YZYZ ZZYV XZYV .XZZ ..XY ...X"
        )})
        skin.paint(shell, "front", "xax. .F.. .... .... .... .cc.", (0, 5))
    return skin.image

BEDROCK = {
    "front": "north", "back": "south", "left": "east", "right": "west",
    "top": "up", "bottom": "down",
}
PART_COLORS = {
    "m35": palette("01234tTW", "292f2a 3e483d 505f50 687966 87937c 34516d 426787 e0e4cf"),
    "type90": palette("01234aA", "48391f 68522c 806638 9a7d46 b49a5e c19747 e8c56c"),
    "backpack": palette("01234brRAcQ", "403722 645939 887850 a39264 c0ae79 674731 453025 9b6b44 d0aa65 362c25 716140"),
    "ammo_pouch": palette("01234aA", "3d2921 573b2c 724f39 966749 b18458 b18852 d6af64"),
    "canteen": palette("01234AaBc", "403625 5c4e36 7b6b47 a18d5c c0a774 988368 64533e 343d3c 4d5350"),
}


class Equipment:
    """Packs the actual painted faces into a deterministic, padded UV atlas."""

    def __init__(self, name, mount):
        self.name = name
        self.mount = mount
        self.atlas = Image.new("RGBA", (64, 64))
        self.x = self.y = 1
        self.row_height = 0
        self.bones = [{"name": mount, "pivot": [0, 0, 0], "cubes": []}]
        self.colors = PART_COLORS[name]

    def bone(self, name, pivot, rotation):
        self.bones.append({"name": name, "parent": self.mount, "pivot": pivot,
                           "rotation": rotation, "cubes": []})

    def cube(self, origin, size, base, **art):
        width, height, depth = (max(1, round(n)) for n in size)
        face_sizes = {
            "front": (width, height), "back": (width, height),
            "right": (depth, height), "left": (depth, height),
            "top": (width, depth), "bottom": (width, depth),
        }
        uv = {}
        for side, (w, h) in face_sizes.items():
            rows = art.get(side)
            tile = (pixel_grid(rows, self.colors) if rows else
                    Image.new("RGBA", (w, h), self.colors[base[SIDES.index(side)]]))
            if tile.size != (w, h):
                raise ValueError(f"{self.name} {size} {side}: expected {(w, h)}, got {tile.size}")
            if self.x + w >= self.atlas.width:
                self.x = 1
                self.y += self.row_height + 2
                self.row_height = 0
            self.atlas.paste(tile, (self.x, self.y))
            if self.y + h >= self.atlas.height:
                raise ValueError(f"{self.name} atlas overflow")
            uv[BEDROCK[side]] = {"uv": [self.x, self.y], "uv_size": [w, h]}
            if side == "bottom":
                # Bedrock down UV starts at the opposite corner.
                uv["down"] = {"uv": [self.x + w, self.y + h], "uv_size": [-w, -h]}
            self.x += w + 2
            self.row_height = max(self.row_height, h)
        self.bones[-1]["cubes"].append({"origin": origin, "size": size, "uv": uv})

    def save(self):
        height = 32 if self.y + self.row_height < 32 else 64
        atlas = self.atlas.crop((0, 0, 64, height))
        geometry = {
            "format_version": "1.12.0",
            "minecraft:geometry": [{
                "description": {
                    "identifier": f"geometry.beatjap.{self.name}",
                    "texture_width": atlas.width,
                    "texture_height": atlas.height,
                },
                "bones": self.bones,
            }],
        }
        (OUTPUT / f"{self.name}.geo.json").write_text(
            json.dumps(geometry, indent=2) + "\n", encoding="utf-8"
        )
        save_texture(atlas, OUTPUT / f"{self.name}.png")


def make_helmets():
    m35 = Equipment("m35", "head")
    m35.cube((-4.32, 4.58, -4.27), (8.64, 4.02, 8.54), "132130",
             front="""
                 233333221 334444322 333332221 222222211
             """,
             left="""
                 233333221 33ttT3221 32tWT2221 222t21111
             """,
             right="""
                 122333332 122223332 122222232 111221222
             """,
             back="""
                 233332221 333322221 322222111 211111110
             """,
             top="""
                 122333221 234443321 344444332
                 344443332 444333332 443333322
                 333332221 233332211 122222110
             """)
    m35.cube((-4.50, 4.56, -4.96), (9, 0.62, 5.34), "120130",
             front="233322211", left="22211", right="11222",
             top="222333221 233333221 333333221 333332221 233332211")
    m35.bone("rear_flare", (0, 4.86, 0.04), (10, 0, 0))
    m35.cube((-4.48, 4.02, -0.24), (8.96, 1.93, 5.14), "221221",
             left="22222 11110", right="22222 01111",
             back="223222211 211111110")

    type90 = Equipment("type90", "head")
    type90.cube((-4.28, 4.52, -4.3), (8.56, 4.1, 8.6), "132130",
                front="""
                    123333221 2344A4322 333AaA222 222a1a211
                """,
                left="""
                    123333221 233443222 333332222 222222111
                """,
                right="""
                    122333321 122334332 222233332 111222222
                """,
                back="""
                    122333321 233443321 233332221 122221111
                """,
                top="""
                    122333221 233443321 344443332
                    344444332 344443332 344433322
                    333333221 233322221 122222110
                """)
    type90.cube((-4.5, 4.32, -4.57), (9, 0.7, 9.14), "221130",
                front="233322211", left="232222211", right="112222232",
                back="222222111")
    return m35, type90


def make_field_gear():
    pack = Equipment("backpack", "body")
    pack.cube((-3.2, -9.4, 2.04), (6.4, 7.2, 2.84), "111230",
              back="""
                  344432 343332 332322 332321 332221 322221 211110
              """,
              right="344 333 332 332 323 321 221",
              left="432 332 321 321 221 211 110")
    pack.cube((-3.34, -4.25, 4.56), (6.68, 2.72, 0.6), "121332",
              back="r33333r r32323r rA110Ar")
    pack.cube((-0.44, -8.66, 4.76), (0.88, 4.6, 0.35), "rrbrb0",
              back="R R A b r")
    pack.cube((-3.84, -2.36, 2.27), (7.68, 1.68, 2.9), "112321",
              back="2R433b32 1b222r21", right="443 331", left="332 220",
              top="2R443b32 3R443b32 1b332r21")

    pouch = Equipment("ammo_pouch", "body")
    for x in (-3.68, 0.95):
        pouch.cube((x, -10.68, -3.5), (2.72, 2.66, 1.48), "131230",
                   front="443 3A2 211", left="2 2 1", right="3 3 2")
        pouch.cube((x - 0.13, -8.82, -3.71), (2.98, 0.97, 1.81), "231340",
                   front="4a3", top="443 332", back="321")

    canteen = Equipment("canteen", "body")
    canteen.cube((2.2, -11.08, 2.3), (3.56, 4.35, 1.95), "123230",
                 front="2332 3432 3432 2221", back="2332 3432 3432 2221",
                 left="32 32 22 21", right="33 43 32 22", top="3443 2332")
    canteen.cube((3.01, -6.76, 2.61), (1.36, 0.83, 1.19), "A2a23a")
    canteen.cube((2.88, -6.14, 2.47), (1.62, 0.83, 1.44), "BcBccB",
                 front="cB", back="cB", top="cc")
    canteen.cube((4.8, -10.65, 4.07), (0.8, 3.65, 0.4), "aAaaAa",
                 back="A a a a")
    return pack, pouch, canteen


@dataclass(frozen=True)
class Face:
    # Three corners in UV order: top-left, top-right, bottom-left.
    corners: tuple
    texture: Image.Image
    shade: float


def cube_faces(origin, size, image, uv, inflate=0):
    x, y, z = (p - inflate for p in origin)
    X, Y, Z = (p + n + inflate for p, n in zip(origin, size))
    corners = {
        "front": ((x, Y, z), (X, Y, z), (x, y, z)),
        "back": ((X, Y, Z), (x, Y, Z), (X, y, Z)),
        "right": ((x, Y, Z), (x, Y, z), (x, y, Z)),
        "left": ((X, Y, z), (X, Y, Z), (X, y, z)),
        "top": ((x, Y, Z), (X, Y, Z), (x, Y, z)),
        "bottom": ((x, y, z), (X, y, z), (x, y, Z)),
    }
    light = {"front": 1, "back": 0.96, "right": 1, "left": 0.95,
             "top": 1.03, "bottom": 0.83}
    for side, rect in uv.items():
        texture = image.crop(rect)
        if texture.getbbox():
            yield Face(corners[side], texture, light[side])


def player_faces(image, slim=False, equipped=False, head_only=False):
    arm = 3 if slim else 4
    scale = image.width // 64
    boxes = [
        ("head", "hat", (-4, 24, -4), (8, 8, 8)),
        ("body", "jacket", (-4, 12, -2), (8, 12, 4)),
        ("right_arm", "right_sleeve", (-4 - arm, 12, -2), (arm, 12, 4)),
        ("left_arm", "left_sleeve", (4, 12, -2), (arm, 12, 4)),
        ("right_leg", "right_trouser", (-4, 0, -2), (4, 12, 4)),
        ("left_leg", "left_trouser", (0, 0, -2), (4, 12, 4)),
    ]
    uv = skin_uv(arm)
    for part, shell, origin, size in boxes[:1] if head_only else boxes:
        shell_inflate = 0.5 if part == "head" else 0.25
        for region, inflate in ((part, 0), (shell, shell_inflate)):
            if not (region == "hat" and equipped):
                rects = {side: tuple(i * scale for i in box) for side, box in uv[region].items()}
                yield from cube_faces(origin, size, image, rects, inflate)


def rotate_point(point, pivot, angles):
    x, y, z = (p - c for p, c in zip(point, pivot))
    ax, ay, az = (math.radians(a) for a in angles)
    y, z = y * math.cos(ax) - z * math.sin(ax), y * math.sin(ax) + z * math.cos(ax)
    x, z = x * math.cos(ay) + z * math.sin(ay), -x * math.sin(ay) + z * math.cos(ay)
    x, y = x * math.cos(az) - y * math.sin(az), x * math.sin(az) + y * math.cos(az)
    return tuple(v + c for v, c in zip((x, y, z), pivot))


def equipment_faces(name, mounted=False):
    geometry = json.loads((OUTPUT / f"{name}.geo.json").read_text(encoding="utf-8"))
    layout = geometry["minecraft:geometry"][0]
    with Image.open(OUTPUT / f"{name}.png") as texture:
        atlas = texture.convert("RGBA")

    for bone in layout["bones"]:
        for cube in bone["cubes"]:
            rects = {}
            for side, direction in BEDROCK.items():
                u, v = cube["uv"][direction]["uv"]
                w, h = cube["uv"][direction]["uv_size"]
                rects[side] = min(u, u + w), min(v, v + h), max(u, u + w), max(v, v + h)
            for face in cube_faces(cube["origin"], cube["size"], atlas, rects):
                points = face.corners
                if "rotation" in bone:
                    points = tuple(rotate_point(p, bone["pivot"], bone["rotation"]) for p in points)
                if mounted:
                    # Both resting Java head and body pivots sit 24 units above the feet.
                    points = tuple((x, y + 24, z) for x, y, z in points)
                yield Face(points, face.texture, face.shade)


@dataclass(frozen=True)
class Camera:
    yaw: float
    pitch: float
    scale: float
    center: tuple

    def project(self, point):
        x, y, z = point
        yaw, pitch = math.radians(self.yaw), math.radians(self.pitch)
        # Java and Bedrock both face -Z in the rest pose shown here.
        across = x * math.cos(yaw) + z * math.sin(yaw)
        near = x * math.sin(yaw) - z * math.cos(yaw)
        vertical = y * math.cos(pitch) - near * math.sin(pitch)
        depth = y * math.sin(pitch) + near * math.cos(pitch)
        return self.center[0] + across * self.scale, self.center[1] - vertical * self.scale, depth


def draw_face(canvas, depth, face, camera):
    # Rasterize in screen space with nearest texel lookup. The depth buffer
    # lets the transparent outer layer, visor and pitched skirt intersect
    # naturally, including at the edges where painter's-order sorting fails.
    x0, y0, z0 = camera.project(face.corners[0])
    x1, y1, z1 = camera.project(face.corners[1])
    x2, y2, z2 = camera.project(face.corners[2])
    ux, uy, uz = x1 - x0, y1 - y0, z1 - z0
    vx, vy, vz = x2 - x0, y2 - y0, z2 - z0
    determinant = ux * vy - uy * vx
    if determinant <= 1e-6:
        return

    x_values = (x0, x1, x2, x0 + ux + vx)
    y_values = (y0, y1, y2, y0 + uy + vy)
    x_lo = max(0, math.floor(min(x_values)))
    x_hi = min(canvas.width, math.ceil(max(x_values)))
    y_lo = max(0, math.floor(min(y_values)))
    y_hi = min(canvas.height, math.ceil(max(y_values)))
    a, b, c, d = (n / determinant for n in (vy, -vx, -uy, ux))
    samples = face.texture.load()
    parent = canvas.load()
    texture_w, texture_h = face.texture.size
    for y in range(y_lo, y_hi):
        dx, dy = x_lo + 0.5 - x0, y + 0.5 - y0
        u, v = a * dx + b * dy, c * dx + d * dy
        for x in range(x_lo, x_hi):
            if 0 <= u < 1 and 0 <= v < 1:
                r, g, b_tex, alpha = samples[int(u * texture_w), int(v * texture_h)]
                index = y * canvas.width + x
                z = z0 + u * uz + v * vz
                if alpha >= 128 and z > depth[index]:
                    depth[index] = z
                    parent[x, y] = (*(min(255, round(value * face.shade)) for value in (r, g, b_tex)), 255)
            u += a
            v += c


def render(faces, size, camera):
    canvas = Image.new("RGBA", size)
    depth = [-math.inf] * (size[0] * size[1])
    for face in faces:
        draw_face(canvas, depth, face, camera)
    return canvas


def render_centered(faces, size, yaw, pitch, scale):
    framing = Camera(yaw, pitch, scale, (0, 0))
    points = [framing.project(p) for face in faces for p in face.corners]
    # Recover the fourth corner for rotated faces so the framing is symmetric.
    points += [framing.project(tuple(p1 + p2 - p0 for p0, p1, p2 in zip(*face.corners)))
               for face in faces]
    x, y, _ = zip(*points)
    center = ((size[0] - min(x) - max(x)) / 2, (size[1] - min(y) - max(y)) / 2)
    return render(faces, size, Camera(yaw, pitch, scale, center))

@dataclass(frozen=True)
class Sample:
    design: str
    name: str
    label: str
    english: str
    detail: str
    accent: str
    old: str = ""
    gear: tuple = ()


SAMPLES = (
    Sample("miku", "miku_uniform", "军服初音", "Miku", "土黄短外套 · 红披风", "#a83f58"),
    Sample("japan", "ri_private", "日军步兵", "Japanese infantry", "九八式 · 布护颈",
           "#826c3d", "ri/ri_private", ("type90", "canteen")),
    Sample("balu", "balu_soldier", "八路军战士", "Eighth Route Army", "灰布军服 · 八路臂章",
           "#546c7a", "gong/balu_soldier"),
    Sample("central", "central_soldier", "中央军步兵", "Central Army", "德械师 · 橄榄绿军服",
           "#57654c", "guo/central_soldier", ("m35", "backpack", "ammo_pouch", "canteen")),
)

PAPER, CARD, INK, MUTED, RULE = "#f4f0e6", "#eae5d8", "#242b2a", "#5c645e", "#d0ccbe"
GEAR_BG, DARK, SHADOW = "#e4e8df", "#303936", "#dad4c7"
WINDOWS_FONTS = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
FONT_DIRS = (
    (WINDOWS_FONTS, "msyh.ttc", "msyhbd.ttc"),
    (Path("/usr/share/fonts/opentype/noto"), "NotoSansCJK-Regular.ttc", "NotoSansCJK-Bold.ttc"),
    (Path("/System/Library/Fonts"), "PingFang.ttc", "PingFang.ttc"),
)
FONT_FILES = next(((folder / regular, folder / bold) for folder, regular, bold in FONT_DIRS
                   if (folder / regular).is_file() and (folder / bold).is_file()), None)


@lru_cache
def font(size, bold):
    if FONT_FILES:
        return ImageFont.truetype(str(FONT_FILES[bool(bold)]), size)
    try:
        return ImageFont.truetype("DejaVuSans.ttf", size)
    except OSError:
        return ImageFont.load_default(size)


def label(draw, xy, cn, en, size=16, bold=False, color=INK, anchor="lt"):
    draw.text(xy, cn if FONT_FILES else en, font=font(size, bold), fill=color, anchor=anchor)


def sheet_header(draw, title, english, caption, english_caption):
    label(draw, (35, 24), "REGIONMEMES  /  BEATJAP", "REGIONMEMES  /  BEATJAP", 14, True, MUTED)
    label(draw, (34, 49), title, english, 34, True)
    label(draw, (36, 97), caption, english_caption, 15, color=MUTED)


def head_skin_from_git(path):
    git_path = f"HEAD:{OLD_SKINS}/{path}.png"
    raw = subprocess.check_output(["git", "show", git_path], cwd=ROOT)
    with Image.open(BytesIO(raw)) as image:
        return image.convert("RGBA")


def player_card(sheet, left, top, faces, yaw, equipped=False):
    width, height = 144, 209
    draw = ImageDraw.Draw(sheet)
    background = GEAR_BG if equipped else CARD
    draw.rounded_rectangle((left, top, left + width - 1, top + height - 1),
                           radius=8, fill=background)
    draw.ellipse((left + 26, top + 190, left + 118, top + 199),
                 fill="#d2d8cb" if equipped else SHADOW)
    silhouette = render(faces, (width, height),
                        Camera(yaw, 15 if yaw == 45 else 0, 5.48, (width / 2, 193)))
    sheet.paste(silhouette, (left, top), silhouette)


def detail_image(sheet, draw, tile, x, y, size):
    draw.rounded_rectangle((x, y, x + size[0] - 1, y + size[1] - 1), radius=6, fill=CARD)
    tile.thumbnail((size[0] - 8, size[1] - 8), NEAREST)
    sheet.paste(tile, (x + (size[0] - tile.width) // 2, y + (size[1] - tile.height) // 2), tile)


def miku_details(sheet, draw, top, skin):
    faces = list(player_faces(skin, slim=True))
    for x, yaw, pitch, cn, en in (
        (810, 45, 21, "64 × 64 · 帽徽与领口", "64 x 64 / Cap and collar"),
        (1110, 155, 14, "64 × 64 · 披风背面", "64 x 64 / Cape"),
    ):
        draw.rounded_rectangle((x, top, x + 297, top + 208), radius=8, fill="#efe7dc")
        label(draw, (x + 15, top + 15), cn, en, 14, True, MUTED)
        detail = render(faces, (206, 183), Camera(yaw, pitch, 8.7, (112, 296)))
        sheet.paste(detail, (x + 78, top + 12), detail)


def miku_nocap_sheet(source, uniform, nocap):
    sheet = Image.new("RGB", (610, 816), PAPER)
    draw = ImageDraw.Draw(sheet)
    label(draw, (34, 26), "军服初音 · 帽饰对照", "Miku in uniform", 32, True)

    for left, skin, cn, en in (
        (102, source, "用户底图", "Original"),
        (266, uniform, "军服戴帽版", "Uniform with cap"),
        (430, nocap, "军服无帽版", "Uniform without cap"),
    ):
        label(draw, (left + 72, 86), cn, en, 17, True, anchor="mt")
        faces = list(player_faces(skin, slim=True))
        for top, yaw in ((114, 0), (343, 180), (572, 45)):
            player_card(sheet, left, top, faces, yaw)

    for top, cn, en in ((114, "正面", "Front"), (343, "背面", "Back"), (572, "斜 45°", "45°")):
        label(draw, (34, top + 104), cn, en, 15, color=MUTED, anchor="lm")

    sheet.save(PREVIEW / "miku_nocap.png")


def skin_sheet(samples, source):
    width = 1456
    sheet = Image.new("RGB", (width, 1152), PAPER)
    draw = ImageDraw.Draw(sheet)
    sheet_header(draw, "士兵皮肤重做试点", "Soldier skin pilot",
                 "同尺度对照 · 玩家皮肤第二层与独立装备部件",
                 "Same scale across resolutions / player skin layers and separate equipment")
    columns = (200, 356, 505, 654, 810, 959, 1108, 1264)
    groups = (
        (0, 0, "旧版 / 底图", "Previous / source"),
        (1, 3, "64 × 64", "64 × 64"),
        (4, 6, "128 × 128", "128 × 128"),
        (7, 7, "装备上身", "Equipped"),
    )
    for first, last, cn, en in groups:
        start, end = columns[first], columns[last] + 143
        label(draw, (start + 2, 124), cn, en, 17, True)
        draw.line((start, 150, end, 150), fill=RULE, width=2)
    for column, (cn, en) in zip(columns, (
        ("正面", "Front"), ("正面", "Front"), ("背面", "Back"), ("45°", "45°"),
        ("正面", "Front"), ("背面", "Back"), ("45°", "45°"), ("45°", "45°"),
    )):
        label(draw, (column + 71, 158), cn, en, 13, color=MUTED, anchor="mt")

    for row, (sample, standard, high) in enumerate(samples):
        top = 181 + row * 238
        draw.rounded_rectangle((35, top + 17, 38, top + 54), radius=1, fill=sample.accent)
        label(draw, (48, top + 17), sample.label, sample.english, 22, True)
        label(draw, (49, top + 49), sample.detail, "", 13, color=MUTED)
        if row > 0:
            draw.line((33, top - 12, width - 35, top - 12), fill=RULE)

        slim = sample.design == "miku"
        old = head_skin_from_git(sample.old) if sample.old else source
        player_card(sheet, columns[0], top, list(player_faces(old, slim)), 0)
        for variant, begin in ((standard, 1), (high, 4)):
            if variant is None:
                continue
            faces = list(player_faces(variant, slim))
            for column, yaw in zip(columns[begin:begin + 3], (0, 180, 45)):
                player_card(sheet, column, top, faces, yaw)
        if sample.gear:
            faces = list(player_faces(high, equipped=True))
            for part in sample.gear:
                faces.extend(equipment_faces(part, mounted=True))
            player_card(sheet, columns[7], top, faces, 45, equipped=True)
            text = ("九〇式铁帽", "Type 90") if sample.design == "japan" else ("M35 钢盔", "M35")
            label(draw, (columns[7] + 72, top + 211), *text, 12, color=MUTED, anchor="mt")

        if slim:
            miku_details(sheet, draw, top, standard)
        if sample.design == "balu":
            label(draw, (49, top + 90), "左袖臂章", "Left sleeve", 14, True)
            faces = skin_uv(4)["left_sleeve"]
            u, v, _, _ = faces["front"]
            tile = standard.crop((u, v + 1, u + 12, v + 10)).resize((60, 45), NEAREST)
            detail_image(sheet, draw, tile, 46, top + 113, (75, 82))
            u, v, _, _ = (coordinate * 2 for coordinate in faces["left"])
            tile = high.crop((u, v, u + 8, v + 18)).resize((32, 72), NEAREST)
            detail_image(sheet, draw, tile, 128, top + 113, (49, 82))
            label(draw, (83, top + 200), "64", "64", 13, color=MUTED, anchor="mt")
            label(draw, (152, top + 200), "128", "128", 13, color=MUTED, anchor="mt")

    sheet.save(PREVIEW / "skin_pilot.png")


PART_TITLES = (
    ("m35", "M35 钢盔", "M35 helmet", "head", 45),
    ("type90", "九〇式铁帽", "Type 90 helmet", "head", 45),
    ("backpack", "帆布背包", "Canvas backpack", "body", 135),
    ("ammo_pouch", "弹药盒", "Ammunition pouches", "body", 45),
    ("canteen", "水壶", "Canteen", "body", 135),
)


def parts_sheet(japan, central):
    sheet = Image.new("RGB", (1336, 663), PAPER)
    draw = ImageDraw.Draw(sheet)
    sheet_header(draw, "士兵装备部件", "Soldier equipment",
                 "部件 45° · 钢盔上头侧视", "45° equipment views / helmet profiles on the head")
    for index, (name, cn, en, mount, yaw) in enumerate(PART_TITLES):
        x = 35 + 255 * index
        draw.rounded_rectangle((x, 130, x + 244, 362), radius=9, fill=CARD)
        draw.ellipse((x + 63, 287, x + 182, 299), fill=SHADOW)
        model = render_centered(list(equipment_faces(name)), (245, 163), yaw, 24, 13)
        sheet.paste(model, (x, 127), model)
        label(draw, (x + 122, 317), cn, en, 19, True, anchor="mt")
        label(draw, (x + 122, 343), mount, mount, 13, color=MUTED, anchor="mt")

    for x, name, cn, en, skin in (
        (35, "m35", "M35 钢盔", "M35 helmet", central),
        (676, "type90", "九〇式铁帽", "Type 90 helmet", japan),
    ):
        draw.rounded_rectangle((x, 383, x + 624, 629), radius=9, fill="#e5e8df")
        label(draw, (x + 20, 400), cn, en, 19, True)
        label(draw, (x + 20, 429), "左侧 · 90°", "Left profile / 90°", 13, color=MUTED)
        head_faces = list(player_faces(skin, equipped=True, head_only=True))
        helmet_faces = list(equipment_faces(name, mounted=True))
        # Both profiles share the same position and scale.
        size = (210, 196)
        camera = Camera(90, 0, 18, (105, 616))
        profile = render(head_faces + helmet_faces, size, camera)
        outline = render(head_faces, size, camera).getchannel("A")
        helmet = render(helmet_faces, size, camera).getchannel("A")
        sheet.paste(profile, (x + 190, 422), profile)
        sheet.paste("#a6afa0", (x + 384, 422, x + 594, 618), outline)
        sheet.paste(DARK, (x + 384, 422, x + 594, 618), helmet)

    sheet.save(PREVIEW / "skin_pilot_parts.png")


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    PREVIEW.mkdir(parents=True, exist_ok=True)
    with Image.open(SOURCE) as reference:
        source = reference.convert("RGBA")

    samples = []
    for sample in SAMPLES:
        if sample.design == "miku":
            standard, high = make_miku(source), None
            nocap = standard.copy()
            # Copy both head layers, including the source's transparent texels.
            head_atlas = (0, 0, 64, 16)
            nocap.paste(source.crop(head_atlas), head_atlas)
            save_texture(nocap, OUTPUT / "miku_uniform_nocap_64.png")
            miku_nocap_sheet(source, standard, nocap)
        else:
            standard, high = (make_soldier(sample.design, scale) for scale in (1, 2))
        for image in (standard, high):
            if image:
                save_texture(image, OUTPUT / f"{sample.name}_{image.width}.png")
        samples.append((sample, standard, high))

    for gear in make_helmets() + make_field_gear():
        gear.save()

    skin_sheet(samples, source)
    parts_sheet(samples[1][2], samples[3][2])
    print("Generated 8 skins, 5 geometry/texture pairs and 3 preview sheets.")


if __name__ == "__main__":
    main()
