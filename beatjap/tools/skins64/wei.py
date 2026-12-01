"""Paint the four Beatjap collaborationist skins on the pilot's wide Java UVs.

Run from the worktree with python -I beatjap/tools/skins64/wei.py.
Each grid is a face or detail drawn at one character per texel.
"""

from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw


PILOT = run_path(str(Path(__file__).resolve().parents[1] / "skin_pilot.py"))
Skin = PILOT["Skin"]
palette = PILOT["palette"]
draw_arms = PILOT["draw_soldier_arms"]
draw_legs = PILOT["draw_soldier_legs"]
ROOT = PILOT["ROOT"]
OUTPUT = ROOT / PILOT["OLD_SKINS"] / "wei"

EQUIPMENT = {
    "wei_soldier": ["ammo_pouch_cn", "canteen"],
    "wei_captain": ["canteen"],
    "wei_translator": [],  # The map case and its strap are on the skin.
    "wei_laotie": ["backpack_guo", "canteen"],
}

# Five-color emblems. The North China badge differs from the yellow-field
# badge on the Manchukuo winter cap.
BADGE = palette("ejWkA", "b55541 536e8f e9dfc2 2f3031 d3a458")
NORTH_CHINA_BADGE = ".e. jAW .k."

BELT = {
    "front": "bRbcbbbb bRaabbbR rrrrrrrr",
    "right": "bbRb rrbr rrrr",
    "left": "bbrb brbr rrrr",
    "back": "bbRbbbbb bRbbbbbr rrrrrrrr",
}


def new_skin(fabric, face, extra):
    skin = Skin("central", 1)
    skin.colors = (PILOT["COMMON"] | palette("01234", fabric)
                   | palette("hHiILlSM", face) | BADGE | extra)
    return skin


def head(skin, front, hat):
    skin.panel("head", PILOT["HAIR"] | {"front": front})
    skin.panel("hat", hat)


def tunic(skin, front, back):
    skin.panel("body", PILOT["TORSO_PANELS"] | {"front": front, "back": back})


def belt(skin):
    for side, rows in BELT.items():
        skin.paint("jacket", side, rows, (0, 7))


def soldier():
    skin = new_skin(
        "504138 705d48 8f7759 aa8e68 c0a67e",
        "29282a 413b34 674937 91684e e3b88c cca078 b88062 89504a",
        palette("56789XYZ", "44382f 65503c 7f654d 9c805d b29a73 484639 61604a 89866a"),
    )
    head(skin, """
        HHHHHHhh HhHhHHhH HLLLLLlH iHHLlKhI
        iEKLLEKi iLLLLLli iLLMMllI IiiLLiIi
    """, {
        "top": PILOT["HAT_TOP"].translate(str.maketrans("01234", "56789")),
        "front": "78899876 88988876 77777766 .655556.",
        "right": "67788887 77788887 66777777 .......5",
        "left": "78887766 88877666 77776665 5.......",
        "back": "67777776 77777666 67766665 .666665.",
    })
    skin.paint("hat", "front", NORTH_CHINA_BADGE, (3, 0))
    tunic(skin, """
        44311333 43322332 43321222 34321221
        33221221 33221321 33221221 33222221
        33322221 32322221 32221211 21111110
    """, """
        43433321 33333221 33323221 33223221
        33223221 32223221 32222211 32322211
        32322221 32322121 32222111 11111110
    """)
    skin.paint("jacket", "front", ".Z100Y.. .XY.YX.. ....a...")
    skin.paint("jacket", "front", "443.4332 331.1221 ..a...b.", (0, 3))
    skin.paint("jacket", "back", "..33.2.. ....2... ....11..", (0, 2))
    belt(skin)
    draw_arms(skin, "wei")
    # A field repair colored close to the replacement trousers.
    skin.paint("left_arm", "back", ".ZZ. .YYX .YXX", (0, 4))
    skin.paint("left_arm", "left", "...Z ..ZY ..YX", (0, 4))
    skin.colors |= palette("01234NnQq", "414339 565947 6e7059 898a6d a2a080 a49779 8c7f64 544c3f 6d6250")
    draw_legs(skin, "wei")
    return skin.image


def tall_boots(skin):
    panels = {
        "front": "3332 3322 3232 3221 3221 rrrc DDdc DDdc Dddc dddc FDDc ccca",
        "back": "3322 3222 3221 2221 2211 rcrc Dddc dddc dddc ddcc ddcc ccca",
        "outer": "4332 4332 3332 3221 2211 rrrc FDDc DDdc Dddc Dddc DDdc ccca",
        "inner": "3222 3221 2221 2221 2110 rccc dddc ddcc ddcc ddcc dddc ccca",
    }
    for hand in ("right", "left"):
        inner = "left" if hand == "right" else "right"
        skin.panel(f"{hand}_leg", {
            "front": panels["front"], "back": panels["back"],
            hand: panels["outer"], inner: panels["inner"],
            "top": "3332 3322 3222 2221", "bottom": "cccc cccc ccaa caaa",
        })
        skin.paint(f"{hand}_trouser", "front", "dDdr .D.. .... .... .... .FD.", (0, 5))
        skin.paint(f"{hand}_trouser", hand, "FDdc .D..", (0, 5))


def captain():
    skin = new_skin(
        "384136 4d5746 656f55 80886a 9ca47e",
        "252725 39342f 53372e 754f3c cca078 b98964 a37056 7c453e",
        palette("56789XYZcdDF", "3b332a 5b4b39 7e6b4c 9e8a60 baa57a "
                "573831 824a3b b77251 2b2622 40352c 5c4940 74614f"),
    )
    head(skin, """
        HHHHHHhh HhHHHHHH HLLLLllH IHHLLHHI
        IEKLlKEI iLLLLLli iLLLMMlI IIiLLiIi
    """, {
        "top": "67899876 78999987 89998887 89888876 88888876 88887776 78877765 67776665",
        "front": "78899887 89988876 YYYYYYYY .dccccd.",
        "left": "88887766 98777666 YYYXXX66 c.......",
        "right": "67788887 67778887 66XXYYYY .......d",
        "back": "67888776 77777666 6XXXXXX5 .666665.",
    })
    skin.paint("hat", "front", NORTH_CHINA_BADGE, (3, 0))
    tunic(skin, """
        43400343 34311232 43321222 43321221
        33221221 33221221 32221221 33222221
        33221221 32321221 32221211 11111110
    """, """
        44333321 43333321 33333221 33323221
        33223221 33223221 32222221 33222211
        32322221 32322121 32222111 11111110
    """)
    skin.paint("jacket", "top", "ZZ....ZZ YY....YX XX....XX")
    skin.paint("jacket", "front", "ZXY00YXZ .ZA.AZY. ....a...")
    skin.paint("jacket", "front", "443.3322 3a1.2a11", (0, 3))
    skin.paint("jacket", "front", "332.3221 2a1.1a11", (0, 9))
    skin.paint("jacket", "front", "Rb...... .br..... ..Rb.... ...Rb... ....br.. .....Rb. ......br", (0, 1))
    skin.paint("jacket", "back", "......Rb .....br. ....Rb.. ...br... ..Rb.... .Rr..... Rb......", (0, 1))
    belt(skin)
    skin.paint("jacket", "front", "Rbr..... dbrr.... ddc..... .cc.....", (0, 8))
    skin.paint("jacket", "right", "..Rb ..db ..dc ..cc", (0, 8))
    draw_arms(skin, "wei")
    for hand in ("right", "left"):
        skin.paint(f"{hand}_sleeve", "top", ".ZZ. .YY. .XX.")
        skin.paint(f"{hand}_sleeve", "front", ".ZZ. .YX.")
        skin.paint(f"{hand}_sleeve", hand, ".YY. .XX.")
    skin.colors |= palette("01234", "363c32 495042 5d654e 777e63 92987a")
    tall_boots(skin)
    return skin.image


def suit_trousers(skin):
    for hand in ("right", "left"):
        inner = "left" if hand == "right" else "right"
        skin.panel(f"{hand}_leg", {
            "front": "3332 3332 3232 3232 3231 3231 3231 3221 3221 2111 Dddc dccc",
            "back": "3322 3322 3221 3221 3221 2221 2221 2221 2211 1111 dddc dccc",
            hand: "4332 4332 3332 3332 3322 3322 3222 3221 3221 2211 Dddc dccc",
            inner: "3221 3221 3221 2221 2221 2221 2211 2211 2111 1110 dddc cccc",
            "top": "3332 3322 3222 2221", "bottom": "cccc cccc cccc cccc",
        })
        skin.paint(f"{hand}_trouser", "front", ".3.. .3.. .2..", (0, 4))


def translator():
    skin = new_skin(
        "2e2b33 403a43 534c57 6b636f 867b87",
        "272725 3d3730 805a43 a67758 efc69f d9ad87 c38e6d 874f46",
        palette("56789XYZJoOscdDF", "342920 4f4134 6b5746 8c7358 a88a68 "
                "573238 833f47 ab5b59 2c3031 4c5454 b5c4bd e2d4ba 2e2520 494038 5a4d43 756455"),
    )
    head(skin, """
        HHHHHhhh HHHHHhHH HLLLLLlH IHLllKhI
        ioLlLloI JOKJJKOJ ioLLLloI IiiMMiiI
    """, {
        "top": "67766776 78855787 88965787 88865776 88865776 78866776 77877765 67766665",
        "front": "66777766 78877876 .dccccd. 98555586",
        "right": "66677766 67788776 .dccccd. 66778888",
        "left": "67777666 78877766 .dccccc. 88777766",
        "back": "66777666 67777666 .dccccc. 77776665",
    })
    skin.paint("head", "right", "....ooJJ", (0, 5))
    skin.paint("head", "left", "JJoo....", (0, 5))
    tunic(skin, """
        434ss433 433ss432 433ss322 333sY322
        332Y2321 33212221 3321a221 32212221
        32212221 3221a221 32110211 21111110
    """, """
        44333322 43333321 43333221 33323221
        33223221 33223221 32223221 32223221
        32222221 32222121 32222111 21111110
    """)
    skin.paint("jacket", "front", "..s..s.. .43Z.32. .34Y32.. ..4Y2... ..23.... ...2....")
    skin.paint("jacket", "front", ".....ww. .....22.", (0, 3))
    skin.paint("jacket", "front", "Rr...... .Rb..... ..Rb.... ...Rr... ....Rb.. .....br. ......br", (0, 1))
    skin.paint("jacket", "back", "......bR .....br. ....br.. ...br... ..br.... .br..... Rb......", (0, 1))
    skin.paint("jacket", "front", "....RAAb ....RAab ....bbbr ....bAbr ....rrrr", (0, 7))
    skin.paint("jacket", "left", "AAAR aAAb bbbr bRbr rrrr", (0, 7))
    skin.paint("jacket", "back", "bRb..... bAb..... Rbr..... bbr..... rrr.....", (0, 7))
    draw_arms(skin, "wei")
    for hand in ("right", "left"):
        skin.paint(f"{hand}_sleeve", "front", ".1a. .sw.", (0, 8))
        skin.paint(f"{hand}_sleeve", hand, ".... .w..", (0, 8))
    skin.colors |= palette("01234", "292b33 3a3d46 4b4f59 616674 7b7f8a")
    suit_trousers(skin)
    return skin.image


def laotie():
    skin = new_skin(
        "493e2e 615341 7d6d50 998567 b4a17c",
        "343033 4b3e38 794a3d a16851 e8b395 d19a7c c28c73 934d44",
        palette("56789pPxvXYZV", "53432b 715839 927548 b2915b c7a66e "
                "68472f 91603c b98650 d2a471 39454e 526371 738b9d a2b1b9"),
    )
    head(skin, """
        HHHHHhhh HhHhHhhH HLLLLllH IHhLlKhI
        iEKLLEKi iLLLLLli iLLMMllI IiiLLiIi
    """, {
        "top": "67899876 78999987 89998887 89888876 88888876 88878776 78877765 67776665",
        "front": "78899876 89988876 PvvvxxPP xxvvxPPp P......p P......p p......p",
        "right": "67788887 67788877 PPPxvvvx Pxxxvvxx pxvxxxPp .xxvxxPp .PxxxPpp ..pppp..",
        "left": "78887766 88777666 vvvxxPpp xxvxxxPp PxxxPxpp PxxxPPp. pPxxPpp. ..pppp..",
        "back": "67887766 77777666 PxxvxPPp xxPxPPpp PxxxPPpp .PPPPpp. ..p..p..",
    })
    # Compress the four canton stripes into a two-by-two patch.
    skin.paint("hat", "front", "ejA WkA .A.", (3, 1))
    tunic(skin, """
        434XX433 443YY332 43321222 33321221
        33221221 33221211 32221221 33222221
        33221221 32321221 32221211 21111110
    """, """
        44333321 43333221 33333221 33323221
        33223221 33223221 32222221 32222211
        32322221 32222221 32222111 21111110
    """)
    skin.paint("jacket", "front", "bVZXXZVb .ZY..YZ. ..X..X..")
    skin.paint("jacket", "top", "R3....2b 43ZZZZ32 33YYYY32")
    skin.paint("jacket", "back", "..ZZZY.. ...YY... ....X...")
    skin.paint("jacket", "front", "443.3322 33a.12b1 .11..11.", (0, 3))
    belt(skin)
    draw_arms(skin, "wei")
    for hand in ("right", "left"):
        skin.paint(f"{hand}_sleeve", "top", ".Rb. .rb. .r..")
        skin.paint(f"{hand}_sleeve", hand, ".Rb. .r..")
    skin.colors |= palette("01234NnQq", "403c32 575145 706650 8a7e64 a89a7d 9c927a 807761 4e493b 655e4c")
    draw_legs(skin, "wei")
    return skin.image


UNITS = (
    ("wei_soldier", "皇协军士兵", "Infantry", soldier),
    ("wei_captain", "伪军队长", "Captain", captain),
    ("wei_translator", "翻译官", "Interpreter", translator),
    ("wei_laotie", "伪满军「老铁」", "Laotie", laotie),
)


def preview(skins):
    with Image.open(PILOT["OUTPUT"] / "central_soldier_64.png") as reference:
        columns = [("中央军步兵 · 试点", "Central Army / Pilot", reference.convert("RGBA")), *skins]

    first, stride, card_width = 110, 166, 144
    sheet = Image.new("RGB", (first + stride * len(columns) + 8, 806), PILOT["PAPER"])
    draw = ImageDraw.Draw(sheet)
    label = PILOT["label"]
    label(draw, (34, 25), "伪军士兵皮肤", "Collaborationist skins", 32, True)
    label(draw, (35, 67), "64 × 64", "64 × 64", 15, color=PILOT["MUTED"])

    views = ((118, 0, "正面", "Front"), (344, 180, "背面", "Back"), (570, 45, "斜 45°", "45°"))
    for top, _, cn, en in views:
        label(draw, (34, top + 104), cn, en, 15, color=PILOT["MUTED"], anchor="lm")

    for column, (cn, en, skin) in enumerate(columns):
        x = first + column * stride
        label(draw, (x + card_width // 2, 92), cn, en, 15, True, anchor="mt")
        # Match the pilot: expand the head by 0.5 per edge and each
        # total garment dimension by 0.5 (0.25 on either side).
        faces = list(PILOT["player_faces"](skin))
        for top, yaw, _, _ in views:
            PILOT["player_card"](sheet, x, top, faces, yaw)

    directory = ROOT / "_preview"
    directory.mkdir(exist_ok=True)
    PILOT["save_texture"](sheet, directory / "skins64_wei.png")


def main():
    skins = [(unit, cn, en, painter()) for unit, cn, en, painter in UNITS]
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for unit, _, _, skin in skins:
        PILOT["save_texture"](skin, OUTPUT / f"{unit}.png")
    preview([(cn, en, skin) for _, cn, en, skin in skins])
    print("Generated four 64 x 64 Wei skins and _preview/skins64_wei.png.")


if __name__ == "__main__":
    main()
