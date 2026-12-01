"""Paint the 64×64 Nationalist soldier skins and their comparison sheet.

Run from the worktree with: python -I beatjap/tools/skins64/guo.py
The face grids contain the actual texels. Dots leave the lower layer visible.
"""

import runpy
from functools import lru_cache
from pathlib import Path
from shutil import copyfile

from PIL import Image, ImageDraw


TOOLS = Path(__file__).resolve().parents[1]
ROOT = TOOLS.parents[1]
PILOT = runpy.run_path(str(TOOLS / "skin_pilot.py"))
PILOT_OUT = TOOLS / "skin_pilot" / "out"
BASELINE = PILOT_OUT / "central_soldier_64.png"
OUTPUT = TOOLS.parent / "src/main/resources/assets/beatjap/textures/entity/soldier/guo"
PREVIEW = ROOT / "_preview" / "skins64_guo.png"

Skin = PILOT["Skin"]
palette = PILOT["palette"]
WALLS = PILOT["WALLS"]
save_texture = PILOT["save_texture"]

EQUIPMENT = {
    "central_soldier": ["m35_helmet", "backpack_guo", "ammo_pouch_cn", "canteen"],
    "central_squad_leader": ["m35_helmet", "ammo_pouch_cn", "canteen"],
    "central_captain": [],
    "central_colonel": [],
    "central_general": [],
    "sichuan_soldier": [],
    "dadao_soldier": ["dadao_sheath"],
    "northeast_army": ["canteen"],
    "expedition_soldier": ["canteen"],
    "military_police": [],
    "juntong_agent": [],
}

# Cloth, hair, and skin swatches, dark to light within each group.
COLORS = {
    "central_squad_leader": ("484735 666745 828356 989861", "28282a 423832", "775649 ae7956 c89368 d9a775 eabd8c"),
    "central_captain": ("57513a 746849 998457 b09a6c", "292525 47352c", "805448 c48b69 d7a078 e8b78c f2c69f"),
    "central_colonel": ("3a372c 555039 77694c 8e7e5b", "25262a 4c4941", "765247 b58060 cd9873 dfac83 ecc199"),
    "central_general": ("363a2b 555940 737653 8a8a61", "323034 595450", "89584f c38a6b d49a73 e4b187 f0c299"),
    "sichuan_soldier": ("4d473d 6e6150 8e7e65 ac9676", "282527 45352b", "694b3f a26e50 b98662 cc9c74 dfb489"),
    "dadao_soldier": ("343e46 515e69 6b7984 8d98a0", "25292e 393b3e", "794e48 b57859 cf9370 dca780 eab98e"),
    "northeast_army": ("3f392f 635846 81745d 9b8a70", "292427 473630", "724b43 ad7557 c68b68 dca47e e8b88f"),
    "expedition_soldier": ("62543d 88754f b19d70 c9b987", "29282a 3b342d", "795242 a97453 c28a61 d59f72 e8b787"),
    "military_police": ("343d31 4e5a45 69775c 849176", "242729 35393a", "79534b b97e62 d29a7b e5b591 f1c7a3"),
    "juntong_agent": ("4d3d33 766049 9a7c5c b79873", "25252a 3e3430", "76534c bb836a d29a79 e4b08a efc29d"),
}

PORTRAITS = {
    "central_squad_leader": "HHHHHhhh HHHHhhHH HLLLLllH iKKLlKhI iEKLlKEi iLLLLlli iLlMMlII IiiLLiIi",
    "central_captain": "hHHHhhhh HHhhhHHH HLLLLllH ILLLlKHi iEKLlKEi iLLLLLli ILMMMLlI IiiLLiiI",
    "central_colonel": "HHHHHhhh HHHHhhhH HLLLLllH IHhLlKhI iEKLlKEi iLLLLlli ILMMMliI IiiLLiiI",
    "central_general": "hHHHHHhh HHhhhHHH HLLLLllH IHHLlHHI iEKLlKEi iLLLLlli iLMMMliI IiiLLiiI",
    "sichuan_soldier": "HHHHHHhh HHHHhhHH HLLLLllH iLHLlHli iEKLlKEi iLLLLlli iLLMMLli IiiLLiiI",
    "dadao_soldier": "HHHHHhhh HHHhhhHH HLLLLllH IHhLlKHI iEKLlKEi iLLLLlli ILMMMLlI IiiLLiiI",
    "northeast_army": "hHHHHHhh HHHHhhHH HLLLLllH IHHLlHHI iEKLlKEi iLLLLlli iLkKklli IiiLLiiI",
    "expedition_soldier": "HHHHhhHH HHHhhhHH HLLLLllH iHLLlHli iKELEKiI iLLLLLli iLMMLllI IiiLLiiI",
    "military_police": "HHHHHHhh HHHHhhHH HLLLLllH IHhLlhHI iEKLlKEi iLLLLlli iLLMMllI IiiLLiiI",
    "juntong_agent": "HHHHHHhh HHHHhhHH HLLLLllH IHHLlHHI jtjjjjTj iLLLLlli iLLMMliI IiiLLiiI",
}


def cloth_colors(swatches):
    colors = palette("1234", swatches)
    return colors | {"0": colors["1"]}


def uniform(unit, *, gloves=False):
    skin = Skin("central", 1)
    cloth, hair, complexion = COLORS[unit]
    skin.colors |= cloth_colors(cloth) | palette("hH", hair) | palette("IiSlL", complexion)
    skin.colors |= palette("BokjTtUV", "2a3f9a f4f4f0 513a2c 262932 484c58 666b73 9d7450 d1a468")
    skin.panel("head", PILOT["HAIR"] | {"front": PORTRAITS[unit]})
    skin.panel("body", PILOT["TORSO_PANELS"] | {"front": PILOT["TUNIC_FRONTS"]["central"]})
    face_colors = skin.colors.copy()
    if gloves:
        skin.colors |= palette("IiSlL", "857d69 a29a85 bbb39e d9d2bf ede6d4")
    PILOT["draw_soldier_arms"](skin, "central")
    skin.colors = face_colors
    PILOT["draw_soldier_legs"](skin, "central")
    return skin


# The visor and band wrap onto the hat side faces. Every military cloth cap
# has a blue 2×2 badge with one white texel; the approved pilot is copied as-is.
PEAKED = {
    "top": "12333321 23444332 34443332 34333221 33333221 33232221 23222211 12222110",
    "front": "13344331 234Bo322 233BB221 12222211 .jttTjj.",
    "right": "12233321 23333221 22222211 11111221 ......jj",
    "left": "23333221 33332221 22222211 22111111 jj......",
    "back": "12333221 23322221 22221111 11111110",
}
FIELD_CAP = {
    "top": PILOT["HAT_TOP"],
    "front": "13344331 234Bo321 333BB221 .111111.",
    "right": "12333321 23333221 22222211 .......1",
    "left": "23333221 33332221 12222211 1.......",
    "back": "12233221 23322211 12211111",
}
M35 = {
    "top": PILOT["HAT_TOP"],
    "front": "12344321 23443321 33333221 21111111",
    "right": "12333321 23333221 22222211 11122211 11....11",
    "left": "23333221 3Bo32221 3BB22211 21111111 11....11",
    "back": "12233221 23322211 22222111 11111111 .111111.",
}
FUR_CAP = {
    "top": "12233321 23444432 34433332 34333321 33433321 33332221 23232211 12222110",
    "front": "23444332 34VBo332 VUVBBUUU UUVUUkkk kkkkkkkk",
    "right": "12333321 23333221 UVVUUVUU VUUUUUUU kkkkkkkk kkk..... kk......",
    "left": "23333221 33332221 VUVUUUUU UUUUUkUU kkkkkkkk .....kkk ......kk",
    "back": "12233221 23322221 UVUVUUUU UVUUUUUk UUUUkkkk kkkkkkkk kk....kk",
}
HEADWRAP = {
    "top": "22333321 33444322 34443322 34333321 33322221 33223321 22233211 12222111",
    "front": "23444332 34433322 32112332 111.1122",
    "right": "23333321 33223322 22443311 122211..",
    "left": "23333221 33322221 22233432 11112221 ......21",
    "back": "23333321 33233221 22211332 11223332 ...3442. ....322. .....21.",
}
M1 = {
    "top": "12333321 23444332 34444332 34433321 34433321 33333221 23332211 12222111",
    "front": ".234432. 23444332 34433322 21111111 .k....k.",
    "right": ".233332. 23333321 33322221 21111111 .....k..",
    "left": ".333322. 33332221 33222221 21111111 ..k.....",
    "back": "12233221 23332221 33322221 11111111 .111111.",
}
FEDORA = {
    "top": "12233221 23443321 34433321 33123321 33123321 33233321 23332211 12222110",
    "front": "13344331 23343321 22222211 jttTjjjj .jjjjjj.",
    "right": "12333321 23333221 22222211 tjTjjjjj",
    "left": "23333221 33332221 22222211 tjjjjjjj",
    "back": "12333221 23322221 22221111 tjjjjjjj",
}


def draw_hat(skin, faces, swatches):
    cap = cloth_colors(swatches)
    skin.colors |= {str(number + 5): cap[str(number)] for number in range(5)}
    cap_keys = str.maketrans("01234", "56789")
    skin.panel("hat", {side: grid.translate(cap_keys) for side, grid in faces.items()})


POCKETS = {
    "service": "443.a332 332.122. .1...1..",
    "officer": "443.a332 3a2.1a2. .1...1..",
    "utility": "443.a332 3a3.2a22 .32.221. .1...1..",
}
BELT = {
    "front": "Rbbaabbb bRrVUrbr rrrrrrrr",
    "right": "bbRb rrbr rrrr",
    "left": "bbrb brbr rrrr",
    "back": "bbRbbbbb bRbbbbbr rrrrrrrr",
}
SHOULDER_STRAP = {
    "front": "Rb...... .Rb..... ..br.... ...Rb... ....br.. .....br. ......br",
    "back": "......Rb .....Rb. ....br.. ...Rb... ..br.... .br..... br......",
    "top": "........ ........ b....... Rb......",
}


def draw_tunic(skin, collar, *, pockets="service", belt=True, strap=False, lower=False):
    skin.paint("jacket", "front", ".310013. ..32.2.. ....1...")
    skin.paint("jacket", "front", POCKETS[pockets], (0, 3))
    skin.paint("jacket", "front", "...a.... ...2.... ...a....", (0, 4))
    skin.paint("jacket", "back", "....32.. ....2... ....2... ....21.. ....2...", (0, 1))
    if belt:
        for side, grid in BELT.items():
            skin.paint("jacket", side, " ".join(grid.split()[:2]) if lower else grid, (0, 7))
    if lower:
        skin.paint("jacket", "front", "33...22. 2a...a21 .2...21.", (0, 9))
    if strap:
        skin.panel("jacket", SHOULDER_STRAP)
    skin.paint("jacket", "front", collar)


# Wartime collar bars and pips are compressed into the two collar ends.
# Reference: The North China Marine, 10 November 1945, rank guide.
RANK = {
    "sergeant": ".X...X.. .VY.YV.. ..Z.Z...",
    "captain": ".YZ.ZY.. .VY.YV.. ..Z.Z...",
    "colonel": ".VZ.ZV.. .YV.VY.. ..V.V...",
    "general": ".VV.VV.. .oV.Vo.. ..V.V...",
}
SHOULDERS = {
    "sergeant": (".43. .2Z.", ".43. .32. .2Z. ...."),
    "captain": (".4V. .32.", ".43. .4V. .32. ...."),
    "colonel": (".VV. .32.", ".4V. .VV. .32. ...."),
    "general": (".VU. .Vo.", ".VV. .Vo. .oV. .UU."),
}


def shoulder_tabs(skin, rank):
    edge, top = SHOULDERS[rank]
    for arm in ("right", "left"):
        part = f"{arm}_sleeve"
        skin.paint(part, arm, edge)
        skin.paint(part, "top", top)


BOOTS = {
    "front": "dDdc dDDc dDDc dDdc dddc cccc",
    "back": "dddc ddDc ddDc ddDc dddc cccc",
    "outside": "DDdc DFdc DDdc DDdc dddc cccc",
    "inside": "ddcc dDdc dddc dddc ddcc cccc",
}


def tall_boots(skin):
    skin.colors |= palette("cdDF", "292721 3e392d 544a38 71614a")
    for hand in ("right", "left"):
        inside = "left" if hand == "right" else "right"
        part, shell = f"{hand}_leg", f"{hand}_trouser"
        for side, cut in (("front", "front"), ("back", "back"), (hand, "outside"), (inside, "inside")):
            skin.paint(part, side, "3221 " + BOOTS[cut], (0, 5))
            skin.clear(shell, side, (0, 5, 4, 12))
            skin.paint(shell, side, ".DD. dddc", (0, 6))


def infantry_kit(skin):
    skin.paint("jacket", "front", "RbRb.... brbr.... rrrr....", (0, 8))
    skin.paint("jacket", "back", "br....rb bR....rb br....rb", (0, 2))


def officer_kit(skin, rank):
    draw_tunic(skin, RANK[rank], pockets="officer", strap=True, lower=True)
    shoulder_tabs(skin, rank)
    skin.paint("jacket", "left", ".Rb. bRrb brrc .rc.", (0, 8))


def squad_leader():
    skin = uniform("central_squad_leader")
    draw_hat(skin, M35, "343a31 4a5545 667661 818e74")
    draw_tunic(skin, RANK["sergeant"], lower=True)
    infantry_kit(skin)
    shoulder_tabs(skin, "sergeant")
    # Compact binoculars on a dark neck cord, above the field belt.
    skin.paint("jacket", "front", "..c..c.. ..jTTj.. ..FddF.. ..dccd..", (0, 2))
    return skin


def captain():
    skin = uniform("central_captain")
    draw_hat(skin, PEAKED, "484130 645537 847050 a18d60")
    officer_kit(skin, "captain")
    return skin


def colonel():
    skin = uniform("central_colonel")
    draw_hat(skin, PEAKED | {"front": "13344331 234Bo322 UUVBBUUU 12222211 .jttTjj."},
             "372e27 51402f 6f563f 887053")
    officer_kit(skin, "colonel")
    skin.paint("jacket", "front", ".Vo..... .ZY..... ..Y.....", (0, 4))
    tall_boots(skin)
    return skin


def general():
    skin = uniform("central_general", gloves=True)
    draw_hat(skin, PEAKED | {"front": "13344331 234Bo322 233BB221 UVVVVUUU .jttTjj."},
             "353828 4c5438 697351 87916b")
    officer_kit(skin, "general")
    skin.paint("jacket", "front", ".oVo.... .ZUZ.... ..V.....", (0, 4))
    skin.colors |= palette("pqQs", "30362b 434c38 596346 747c57")
    skin.panel("jacket", {
        "back": """
            .sQQQQp. sQQQQqqp sQQQQqqp sQQQqqqp
            sQQQqqqp QQQQqqqp QQQqqqqp QQQqqqpp
            QQQqqqpp QQqqqqpp QQqqqqpp Qqqqqppp
        """,
        "right": "..sQ ..sQ ..sQ ..QQ ..QQ ..QQ ..QQ .QQQ .QQq .Qqq .Qqq .qqp",
        "left": "Qq.. Qq.. qq.. qq.. qq.. qq.. qp.. qpp. qpp. ppp. ppp. ppp.",
        "top": "ssQQQQqp s......p",
    })
    tall_boots(skin)
    return skin


SANDALS = {
    "front": "nNqQ NNQQ nNqQ lLSi SVqi VUVU Ukkk",
    "back": "nqqQ NnQQ NNQQ lSSi VSSq VUUU kkkk",
    "outside": "NnQQ NQQq nNqQ lLSi lVSi UVUU Ukkk",
    "inside": "nqqQ NnQQ NNQQ lSSi lSVi UUVU kkkk",
}


def sichuan():
    skin = uniform("sichuan_soldier")
    skin.colors |= palette("bRrNnQq", "53432f 816847 42372d a79a80 95876e 6b6151 85765e")
    draw_hat(skin, HEADWRAP, "6f624c 948263 bea782 d9c49c")
    draw_tunic(skin, ".21..21. ..1.21.. ....1...", strap=True)
    skin.paint("jacket", "front", "....V.U. ...UVUU. ...UqUq. ....qq..", (0, 3))
    skin.paint("right_sleeve", "right", ".qQ. Nnq. nqq. .q..", (0, 4))
    skin.paint("left_trouser", "front", "..QQ .nqQ .qq.", (0, 1))
    for hand in ("right", "left"):
        inside = "left" if hand == "right" else "right"
        part, shell = f"{hand}_leg", f"{hand}_trouser"
        for side, cut in (("front", "front"), ("back", "back"), (hand, "outside"), (inside, "inside")):
            skin.paint(part, side, SANDALS[cut], (0, 5))
            skin.clear(shell, side, (0, 5, 4, 12))
        skin.paint(shell, "front", "Nn.. .nN. ...q", (0, 5))
        skin.paint(shell, hand, ".Nn. ...N nQ..", (0, 5))
        skin.paint(shell, "back", "..NQ nQ.. .N..", (0, 5))
        skin.paint(shell, "front", "V..U .VU. V..U", (0, 9))
        skin.paint(part, "bottom", "Ukkk kkkk kkkk kkkk")
    return skin


def dadao():
    skin = uniform("dadao_soldier")
    skin.colors |= palette("XYgG", "5b3339 923e3b c4483b ec7660")
    skin.colors |= palette("CPJf", "2f3031 d1ab72 a59b82 655647")
    draw_hat(skin, FIELD_CAP, "35414b 4b5963 62717a 7b8993")
    draw_tunic(skin, ".X1..1X. ..Y.Y... ....1...", strap=True)
    skin.clear("jacket", "back", (0, 0, 8, 12))
    # The silhouette reads before mounting the separate sheath part.
    skin.paint("jacket", "back", """
        PC...... .PC..... .PJgG... ..Fgg...
        ..Cffg.. ...Cfg.. ...Cff.. rrrrCfCr
        rrrrrCff ......Cf .....Cff ......CC
    """)
    skin.paint("jacket", "left", "...P ...J ..gG ...g", (0, 0))
    skin.paint("left_sleeve", "back", ".... ...G ..Gg ...g")
    return skin


def northeast():
    skin = uniform("northeast_army")
    draw_hat(skin, FUR_CAP, "3b3027 564536 6f5a47 8d745c")
    draw_tunic(skin, ".U1..1U. .1Y.Y1.. ....1...", lower=True)
    skin.paint("jacket", "front", "...U.... ...V.... ....2... ...V....", (0, 3))
    skin.paint("jacket", "back", "3333332. .2222221 ..3..2.. ..3..21.", (0, 1))
    for hand in ("right", "left"):
        skin.paint(f"{hand}_sleeve", hand, ".44. .33. .2..", (0, 0))
        skin.paint(f"{hand}_sleeve", "front", "332. 2111", (0, 8))
    return skin


CANVAS_GAITERS = {
    "front": "3332 3221 NnqQ NnVQ nqUQ nqqQ dDdc dddc",
    "back": "3322 3221 nqqQ nNQQ NnQQ nnqQ dddc dddc",
    "outside": "4332 3221 NnQQ VNqQ UnqQ VnQQ Dddc dddc",
    "inside": "3221 2221 NqqQ nNQQ nnqQ nqqQ dddc dddc",
}


def expedition():
    skin = uniform("expedition_soldier")
    skin.colors |= palette("bRrNnQqUVcdDF", "746747 b3a46e 5d5138 d1bd89 b2a071 7e7050 978760 "
                           "9b8c65 c5b27d 312b23 4c3e30 67523b 80674a")
    draw_hat(skin, M1, "303d36 465448 62715a 829173")
    draw_tunic(skin, ".21..12. ..1.1... ....1...", pockets="utility", lower=True)
    skin.paint("jacket", "front", "Rb....bR Rb....br Rb....br bR....br bR....br br....br br....br")
    skin.paint("jacket", "back", """
        Rb....bR Rb....br RRVVVbbr RUVVVUbr
        RUbbbUbr RUVVUUr. RUUUUUr. rrrrrrr. .rrr.rr.
    """)
    skin.paint("jacket", "top", "........ ........ Rb....bR Rb....bR")
    skin.paint("jacket", "front", "RR..RR.. Rq..Rq.. rr..rr..", (0, 8))
    skin.paint("left_sleeve", "left", ".332 .221 ..1.", (0, 4))
    for hand in ("right", "left"):
        inside = "left" if hand == "right" else "right"
        part, shell = f"{hand}_leg", f"{hand}_trouser"
        for side, cut in (("front", "front"), ("back", "back"), (hand, "outside"), (inside, "inside")):
            skin.paint(part, side, CANVAS_GAITERS[cut], (0, 4))
            skin.clear(shell, side, (0, 5, 4, 12))
        skin.paint(shell, "front", ".N.. .nV. ..U. .qq.", (0, 6))
        skin.paint(shell, hand, ".N.. Vn.. Un.. .q..", (0, 6))
        skin.paint(shell, "back", ".Nn. .... .... .qq.", (0, 6))
    return skin


def military_police():
    skin = uniform("military_police", gloves=True)
    draw_hat(skin, PEAKED, "28372f 3d5045 58715e 768a73")
    draw_tunic(skin, ".j1..1j. .TDEDT.. ....1...", lower=True)
    skin.colors |= palette("XYZWw", "772d3a a54447 c36661 e8e1cd b9b5a4")
    skin.paint("left_sleeve", "front", "..XY ..YW ..Yw ..YX", (0, 2))
    skin.paint("left_sleeve", "left", "YZZY WwWY WYWw XXYX", (0, 2))
    skin.paint("left_sleeve", "back", "YX.. Ww.. wW.. XY..", (0, 2))
    skin.paint("jacket", "front", "WWWaWWww wwwUwwww", (0, 7))
    skin.paint("jacket", "right", "WWWW wwww", (0, 7))
    skin.paint("jacket", "left", "Wwww wwww", (0, 7))
    skin.paint("jacket", "back", "WWWwwwww wwwwwwww", (0, 7))
    tall_boots(skin)
    return skin


TRENCH = {
    "front": """
        .3LWw2.. .43YW21. ..43Y2.. ..3433..
        .33r32.. ...323.. 33r3322. 32r3322.
        33r3321. 33r3221. 32r3221. 21r2221.
    """,
    "back": """
        .44333.. 44333321 43333221 3333322.
        .333322. .332222. ..32.... .332222.
        .332221. .332221. .322221. .222211.
    """,
    "right": "..44 .44. .33. .3.. .... .... .... .32. .32. .22. .21. .21.",
    "left": "32.. .32. .22. .2.. .... .... .... .22. .21. .21. .21. .11.",
    "top": ".44..33. 43....32 43....32 .333322.",
}


def juntong():
    skin = uniform("juntong_agent")
    skin.colors |= palette("YWw", "854c45 e9d4ae bfa687")
    draw_hat(skin, FEDORA, "292725 453c34 615248 807064")
    skin.panel("jacket", TRENCH)
    skin.colors |= palette("pqQs", "2e2a29 43403d 57504a 6c6155")
    for hand in ("right", "left"):
        part, shell = f"{hand}_leg", f"{hand}_trouser"
        inside = "left" if hand == "right" else "right"
        cuts = {
            "front": "sQQq QQQq QQqq QQqq QQqq Qqqq QQqp Qqqp Qqqp qqpp jTTj jjjj",
            "back": "QQQq QQQq QQqq QQqq Qqqq Qqqq Qqqp Qqqp qqpp qqpp TTjj jjjj",
            hand: "ssQq sQQq QQqq QQqq QQqq QQqp Qqqp Qqqp qqpp qqpp TTTj jjjj",
            inside: "QQqq Qqqq Qqqp Qqqp Qqqp qqpp qqpp qqpp qqpp qqpp TTjj jjjj",
        }
        skin.panel(part, cuts | {"top": "sQQq QQqq QQqq Qqqq", "bottom": "jjjj jjjj jjjj jjjj"})
        for side in WALLS:
            skin.clear(shell, side, (0, 0, 4, 12))
        skin.paint(f"{hand}_sleeve", "front", "3332 2r21 1111", (0, 7))
        skin.paint(f"{hand}_sleeve", hand, ".332 2r21 1111", (0, 7))
    skin.panel("right_trouser", {"front": "333r 332r 221. 11..", "back": "2221 2211 2111 111.",
                                  "right": "3332 3322 2221 1111"})
    skin.panel("left_trouser", {"front": "3322 3222 .211 .111", "back": "2222 2221 2211 .111",
                                 "left": "2221 2221 2211 1111"})
    return skin


UNITS = (
    ("central_soldier", "中央军步兵", "Central infantry", None),
    ("central_squad_leader", "中央军班长", "Squad leader", squad_leader),
    ("central_captain", "中央军上尉", "Captain", captain),
    ("central_colonel", "中央军上校", "Colonel", colonel),
    ("central_general", "中央军将官", "General", general),
    ("sichuan_soldier", "川军士兵", "Sichuan infantry", sichuan),
    ("dadao_soldier", "二十九军大刀队", "29th Army", dadao),
    ("northeast_army", "东北军士兵", "Northeast Army", northeast),
    ("expedition_soldier", "中国远征军", "Expeditionary Force", expedition),
    ("military_police", "宪兵", "Military police", military_police),
    ("juntong_agent", "军统特务", "Juntong agent", juntong),
)

# The preview uses the approved pilot fittings where there is a matching part.
PILOT_PARTS = {
    "m35_helmet": "m35",
    "backpack_guo": "backpack",
    "ammo_pouch_cn": "ammo_pouch",
    "canteen": "canteen",
}
BOXES = (
    ("head", "hat", (-4, 24, -4), (8, 8, 8)),
    ("body", "jacket", (-4, 12, -2), (8, 12, 4)),
    ("right_arm", "right_sleeve", (-8, 12, -2), (4, 12, 4)),
    ("left_arm", "left_sleeve", (4, 12, -2), (4, 12, 4)),
    ("right_leg", "right_trouser", (-4, 0, -2), (4, 12, 4)),
    ("left_leg", "left_trouser", (0, 0, -2), (4, 12, 4)),
)


@lru_cache
def preview_part(name):
    return tuple(PILOT["equipment_faces"](name, mounted=True))


def preview_faces(image, parts):
    uv = PILOT["skin_uv"](4)
    for base, shell, origin, size in BOXES:
        yield from PILOT["cube_faces"](origin, size, image, uv[base])
        if shell != "hat" or "m35_helmet" not in parts:
            yield from PILOT["cube_faces"](origin, size, image, uv[shell], inflate=0.5)
    for part in parts:
        if part in PILOT_PARTS:
            yield from preview_part(PILOT_PARTS[part])


def preview_sheet(images):
    columns = [("试点基准", "Pilot reference", images["central_soldier"], ())]
    columns += [(cn, en, images[unit], EQUIPMENT[unit]) for unit, cn, en, _ in UNITS]
    views = (("正面", "Front", 0, 0), ("背面", "Back", 180, 0), ("斜 45°", "45°", 45, 15))
    left, top, width, height, gap = 75, 110, 127, 180, 7
    sheet = Image.new("RGB", (left + (width + gap) * len(columns) + 16,
                              top + (height + gap) * len(views) + 16), PILOT["PAPER"])
    draw = ImageDraw.Draw(sheet)
    label = PILOT["label"]
    label(draw, (25, 21), "国军士兵皮肤", "Nationalist soldiers", 29, True)
    label(draw, (26, 59), "64×64  ·  中央军试点对照", "64×64  ·  Central Army pilot comparison",
          13, color=PILOT["MUTED"])

    for row, (cn, en, _, _) in enumerate(views):
        label(draw, (24, top + row * (height + gap) + height // 2), cn, en, 13, True, anchor="lm")
    for column, (cn, en, image, parts) in enumerate(columns):
        x = left + column * (width + gap)
        background = PILOT["GEAR_BG"] if column == 0 else PILOT["CARD"]
        label(draw, (x + width // 2, top - 15), cn, en, 14, True, anchor="mm")
        faces = tuple(preview_faces(image, parts))
        for row, (_, _, yaw, pitch) in enumerate(views):
            y = top + row * (height + gap)
            draw.rounded_rectangle((x, y, x + width - 1, y + height - 1), radius=7, fill=background)
            draw.ellipse((x + 23, y + 161, x + width - 23, y + 171), fill=PILOT["SHADOW"])
            camera = PILOT["Camera"](yaw, pitch, 4.8, (width / 2, 165))
            sprite = PILOT["render"](faces, (width, height), camera)
            sheet.paste(sprite, (x, y), sprite)
    return sheet


def main():
    with Image.open(BASELINE) as source:
        images = {"central_soldier": source.convert("RGBA")}
    for unit, _, _, draw in UNITS:
        if draw is not None:
            images[unit] = draw().image

    sheet = preview_sheet(images)
    copyfile(BASELINE, OUTPUT / "central_soldier.png")
    for unit, image in images.items():
        if unit != "central_soldier":
            save_texture(image, OUTPUT / f"{unit}.png")
    PREVIEW.parent.mkdir(exist_ok=True)
    save_texture(sheet, PREVIEW)
    print(f"Generated {len(images)} 64×64 skins and {PREVIEW.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
