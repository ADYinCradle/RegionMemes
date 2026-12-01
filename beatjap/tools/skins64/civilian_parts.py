"""Paint reusable 64×64 civilian parts in the skin pilot's Java UV layout.

Use new_skin(), then paint the head, trousers and jacket. Add cuffs, shoes,
an apron, headwear and patches as needed. Each cloth ramp has four hex colors
ordered from seam shadow to lit cloth. All marks are hand-placed texels.
"""

from pathlib import Path
from runpy import run_path


PILOT = run_path(str(Path(__file__).resolve().parents[1] / "skin_pilot.py"))
Skin = PILOT["Skin"]
WALLS = PILOT["WALLS"]
BODY_SIDES = ("right", "left")

INDIGO = ("303942", "435564", "576e7e", "78909c")
BLUE_GRAY = ("39424b", "505c68", "687786", "87959e")
EARTH = ("484039", "615348", "7b6a58", "97826c")
STONE = ("40413f", "555652", "6b6d65", "86887e")
CHARCOAL = ("302d2c", "413b39", "544b46", "6a5d54")
TOWEL = ("9d9d91", "bdbcb0", "d9d8c9", "eeecdc")
SOLE = ("2c2927", "3d3431", "534640", "93816e")
SUN_TANNED = ("b98364", "d9a47e", "ecbd90", "a16759")


def _cloth(skin, colors):
    skin.colors.update(zip("0123", (f"#{color}" for color in colors), strict=True))


def new_skin(skin_tones=SUN_TANNED):
    """Create a blank wide-arm skin with the pilot's hair and eye palette."""
    skin = Skin("balu", 1)
    skin.colors.update(zip("SlLM", (f"#{color}" for color in skin_tones), strict=True))
    return skin


CROP = PILOT["HAIR"] | {
    "front": """
        HHHHhhHH HHHhHHHH HLLLLllH hILLllIh
        hEKLLEKh iLLLLlli iLlMMlli IiLLLLiI
    """,
}
TIED = PILOT["HAIR"] | {
    "front": """
        HHHHHhhh HhHHHhhh HHHLLlHH HHLLllHH
        hEKLLEKh hLLLLllh hiLMMlih hIiLLiIh
    """,
    "right": """
        hhhHhhHH hhhhHHHH hhhhHHHH hhhhHhHL
        hhhhHhIL hhhhHhSi hhhhHHhh hhhhhhhh
    """,
    "left": """
        hhhhhHHH hhhhHHHH hhhHHHHH lhHHHHHH
        lIhHHHHh iShHHHhh hhHHhhhh hhhhhhhh
    """,
    "back": """
        HHHHHhhh HHHHhhhh HHHHhhhh HHHHhhhh
        hHHHHhhh hHHHhhhh hhHHhhhh hhhhhhhh
    """,
}


def paint_head(skin, *, tied_hair=False):
    """Paint a cartoon face and cropped or pulled-back hair on the base head."""
    skin.panel("head", TIED if tied_hair else CROP)


def hair_bun(skin):
    """Add a small low knot to pulled-back hair on the back of the hat layer."""
    skin.paint("hat", "back", "..HHH... .hHHHh.. .hhhhI.. ..III...", (0, 4))


TORSO = {
    "right": """
        2332 3332 3322 3322 3222 3222
        3221 3221 3221 3221 2211 1110
    """,
    "left": """
        2221 2221 2211 2211 2211 2111
        2211 2111 2110 2110 2110 1110
    """,
    "back": """
        33333221 33333222 33322221 33222221
        33223221 33223221 33222221 32222221
        32322221 32322211 32222111 11111110
    """,
    "top": "33333322 33SSS322 33SSS322 32222221",
    "bottom": "11111110 11111110 12111110 11111100",
}
SLEEVES = {
    "front": """
        3332 3332 3322 3322 3222 3221
        3321 3221 3221 1110 LllS lllS
    """,
    "back": """
        3332 3322 3322 3222 3222 3211
        3211 3211 2211 1110 lllS lllS
    """,
    "outer": """
        3332 3332 3322 3322 3321 3221
        3221 3321 3211 1110 LllS lllS
    """,
    "inner": """
        3221 3221 2221 2211 2211 2211
        2211 2211 2110 1110 llSS llSS
    """,
    "top": "3332 3332 3322 3222",
    "bottom": "llSS lllS lllS SSSS",
}


def _jacket(skin, cloth, front, binding):
    _cloth(skin, cloth)
    skin.panel("body", TORSO | {"front": front})
    skin.paint("jacket", "front", binding)
    skin.paint("jacket", "back", ".33332.. ..22....")
    for hand in BODY_SIDES:
        inner = "left" if hand == "right" else "right"
        skin.panel(f"{hand}_arm", {
            "front": SLEEVES["front"], "back": SLEEVES["back"],
            hand: SLEEVES["outer"], inner: SLEEVES["inner"],
            "top": SLEEVES["top"], "bottom": SLEEVES["bottom"],
        })
        sleeve = f"{hand}_sleeve"
        skin.paint(sleeve, hand, ".33. .32.")
        skin.paint(sleeve, hand, "3322 1100", (0, 8))
        skin.paint(sleeve, "front", "3222 1101", (0, 8))
        skin.paint(sleeve, "back", "3221 1110", (0, 8))
        skin.paint(sleeve, inner, "2221 1100", (0, 8))


def short_jacket(skin, cloth=INDIGO):
    """Draw a waist-length 对襟短褂 with a central opening and cloth toggles."""
    _jacket(skin, cloth, """
        333SS232 33301232 33220222 33220221
        33220221 32220221 32220221 32220221
        33220211 33220211 23320211 11110110
    """, """
        ..3..3.. ..32.2.. ...10... ..231... ...10... ..231...
        ...10... ..231... ...10... ..221... ...10...
    """)


def cross_collar_gown(skin, cloth=EARTH, *, extend_hem=True):
    """Draw a right-fastening 斜襟大褂. Paint trousers first for the thigh-length hem."""
    _jacket(skin, cloth, """
        333SS332 33222232 33222222 32222221
        32122221 32222221 32223221 32223221
        33222211 33222211 32222211 32222211
    """, """
        ..3..32. ..2302.. ..302... .302.... 30...... 21......
        10......
    """)
    if extend_hem:
        for hand in BODY_SIDES:
            # The upper trouser texels continue the gown across the waist join.
            front = "3322 3222 1111" if hand == "right" else "2211 2211 1100"
            back = "3221 2221 1110" if hand == "right" else "3222 3222 1111"
            outer = "3221 3221 1110" if hand == "right" else "2211 2111 1100"
            panels = {"front": front, "back": back, hand: outer}
            skin.panel(f"{hand}_leg", panels)
            skin.panel(f"{hand}_trouser", panels)
    else:
        skin.paint("jacket", "front", "11111110", (0, 11))


def apron(skin, cloth=EARTH, *, length=5):
    """Tie a waist apron over the gown, ending 0–8 texels down the legs."""
    folds = (
        ".332221.", "33222211", "33212211", "32212211",
        "32222211", "32222111", "32222111", "32221111",
        "32221111", "32221111", "32211111",
    )
    if not 0 <= length <= 8:
        raise ValueError("Apron length must be between 0 and 8")
    _cloth(skin, cloth)
    panel = ("33333322", *folds[:length + 3], ".211110.")
    waist = 7
    skin.paint("jacket", "front", " ".join(panel[:5]), (0, waist))
    skin.paint("jacket", "right", "2333", (0, waist))
    skin.paint("jacket", "left", "2221", (0, waist))
    skin.paint("jacket", "back", "22233222 ...21... ..21.1.. ..1..1..", (0, waist))
    if not length:
        return
    for index, hand in enumerate(BODY_SIDES):
        start = index * 4
        rows = [row[start:start + 4] for row in panel[5:]]
        skin.paint(f"{hand}_trouser", "front", " ".join(rows))


PANTS = {
    "front": "3332 3332 3322 3322 3222 3321 3211 3221 3221 2211 2211 1110",
    "back": "3322 3322 3222 3222 3221 3221 2211 2211 2211 2211 2111 1100",
    "top": "3332 3322 3222 2221",
    "bottom": "1110 1110 1110 1100",
}


def trousers(skin, cloth=STONE):
    """Lay down plain work trousers with broad folds and darker inner seams."""
    _cloth(skin, cloth)
    for hand in BODY_SIDES:
        inner = "left" if hand == "right" else "right"
        skin.panel(f"{hand}_leg", PANTS | {
            hand: "3332 3332 3322 3222 3222 3321 3321 3221 3221 2211 2211 1110",
            inner: "3221 3221 3221 2211 2211 2211 2111 2111 2111 2110 2110 1100",
        })


def rolled_cuffs(skin, cloth=STONE):
    """Roll both trouser hems on the outer layer and expose the ankles."""
    _cloth(skin, cloth)
    for hand in BODY_SIDES:
        inner = "left" if hand == "right" else "right"
        cuffs = {"front": "3322 1101", "back": "3222 1110",
                 hand: "3332 1100", inner: "2221 1100"}
        for side in WALLS:
            skin.paint(f"{hand}_leg", side, "LllS lllS lllS SllS", (0, 8))
            skin.paint(f"{hand}_trouser", side, cuffs[side], (0, 6))


def cloth_shoes(skin, cloth=SOLE):
    """Paint low cloth shoes with dark vamps and a narrow stitched sole."""
    _cloth(skin, cloth)
    for hand in BODY_SIDES:
        inner = "left" if hand == "right" else "right"
        skin.panel(f"{hand}_leg", {"bottom": "1100 1100 1000 0000"})
        for side, rows in {
            "front": ".22. 2221 3332", "back": ".... 1111 2221",
            hand: "...2 2221 2233" if hand == "right" else "2... 2221 3322",
            inner: ".... 2111 2221",
        }.items():
            skin.paint(f"{hand}_leg", side, rows, (0, 9))


def towel_headwrap(skin, cloth=TOWEL):
    """Wrap a folded towel around the outer head, with the knot at the nape."""
    _cloth(skin, cloth)
    skin.panel("hat", {
        "top": """
            23333321 33333322 33333222 33233221
            32332221 33322221 33322211 33222111
        """,
        "front": "33333322 33222222 22222111 11......",
        "right": "23333333 33333333 22223222 ...11111",
        "left": "22222221 22222211 22211111 11.....1",
        "back": "23333222 33322222 22133211 11232011 ...21... ..221... ..10....",
    })


def felt_hat(skin, cloth=CHARCOAL):
    """Paint a low felt crown on the base head and its brim on the hat layer."""
    _cloth(skin, cloth)
    skin.panel("head", {
        "top": "23333221 33333322 33333222 33332221 33222221 33222211 32222111 22221111",
        "front": "23333322 33332221 22222211",
        "right": "23333332 33333222 33222221",
        "left": "22222221 22222111 22111110",
        "back": "23333221 33322221 22222211",
    })
    for side, brim in {
        "front": "33333322 11000001", "right": "23333222 11110001",
        "left": "22222221 10000000", "back": "22222221 10000001",
    }.items():
        skin.paint("hat", side, brim, (0, 2))


def mending_patch(skin, part, side, at, cloth=EARTH):
    """Sew one small fabric repair at a face-local UV position."""
    _cloth(skin, cloth)
    skin.paint(part, side, "322 211", at)
