"""Generate the seven P5 civilian skins and their three-view preview.

From the worktree root: python -I beatjap/tools/skins64/min_p5.py
All color marks are hand-placed on the pilot's 64×64 wide-player UVs.
"""

import json
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "beatjap/src/main/resources/assets/beatjap/textures/entity/civilian"
PREVIEW = ROOT / "_preview/gap_p5.png"
LANG = ROOT / "_lang_fragment.json"

PARTS = run_path(str(HERE / "civilian_parts.py"))
PILOT = PARTS["PILOT"]
new_skin = PARTS["new_skin"]
paint_jacket = PARTS["_jacket"]
cloth = PARTS["_cloth"]
trousers = PARTS["trousers"]
cloth_shoes = PARTS["cloth_shoes"]
HANDS = PARTS["BODY_SIDES"]
WALLS = PARTS["WALLS"]

INK_BLUE = ("262e36", "35424f", "455766", "586b7a")
SCHOOL_SLATE = ("31363a", "474e53", "5b646b", "727e84")
SKIRT = ("211f25", "2b2a31", "37363e", "45464f")
DOCK_COAT = ("4a3e35", "66564a", "827063", "9b8975")
MILL_BLOUSE = ("343d42", "485963", "5f737b", "7b8f94")
WORK_APRON = ("575148", "736c60", "8d8373", "aa9d87")
NEWS_DENIM = ("303c46", "414f5d", "536573", "6d808c")


def head(skin, front, panels=None, *, hair):
    """Give the face its own brows and hairline, with no nose or age shading."""
    skin.colors.update(PILOT["palette"]("hHIj", hair))
    skin.panel("head", PILOT["HAIR"] | (panels or {}) | {"front": front})


def student_uniform(skin, jacket, *, right_pocket=False):
    trousers(skin, jacket)
    skin.colors["k"] = "#7f7669" if right_pocket else "#7a8183"
    closure = """
        ..3.32.. ...30... .3.10...
        .00k0... ...10... ...k0...
        ...10... ...k0... ...10...
        ...k0... ...10... ...k0...
    """ if right_pocket else """
        ..3.32.. ...30... ...10.3.
        ...k0.1. ...10... ...k0...
        ...10... ...k0... ...10...
        ...k0... ...10... ...k0...
    """
    paint_jacket(skin, jacket, """
        333SS232 33320222 33220222 33220221
        33220221 33220221 32220221 32320221
        33220211 33220211 32220211 11110110
    """, closure)
    skin.paint("body", "top", "33333322 33lSS322 33000322 32222221")
    skin.paint("jacket", "back", "..3332.. ..111...")
    skin.paint("jacket", "right", "..33 ..10")
    skin.paint("jacket", "left", "22.. 10..")
    cloth_shoes(skin)


def boy_a():
    skin = new_skin(("b7836b", "dda889", "efbf9c", "ab7367"))
    skin.colors["b"] = "#756050"
    head(skin, """
        HHHHhHHH jHHhHHHh HHhLllHH HbrLlbLH
        iEKLLEKi iLLLLlli iLLMllli IiLLLLiI
    """, {
        "top": "hHHHhhhh HjjHhHHh HjjhHHHh HjHhHHHH HHHhHHHh HHhHHHhh HhHHHhhh hHHHhhhh",
        "right": "hhHHHHHH hHHHHHHH hHHHHHHh hHHHHhHi hhHHLlIi hhHHLiIi hhHHIlIi hhhhIiiI",
    }, hair="24272c 3a393b 514345 5c5051")
    student_uniform(skin, INK_BLUE)
    return skin.image


def boy_b():
    skin = new_skin(("a87359", "cb9372", "e4ae89", "a0675c"))
    skin.colors["b"] = "#655b53"
    head(skin, """
        HHHjHHHh hHjHHHHh HhLlHHHh IbLLLbhI
        iEKLLEKi iLLLLlli iLlMMlli hIiLLiIh
    """, {
        "top": "hhhHHhhh hhHHHHHh hHHjHHHh HHjjHHHh HjjHHHHh HHHHHHhh HHhhHhhh hhhhhhhh",
        "left": "hhhhHHHH hhhHHHHH hhHHHHHH hhHHHhHH hIILhHHh hILlhHhh hhIlIhhh hhhIihhh",
    }, hair="292527 423836 584640 65534b")
    student_uniform(skin, SCHOOL_SLATE, right_pocket=True)
    return skin.image


def rolled_sleeves(skin, cuff_row):
    """Continue the bare forearm below the raised fabric cuff."""
    for hand in HANDS:
        sleeve = f"{hand}_sleeve"
        inner = "left" if hand == "right" else "right"
        for side, cuff, arm in (
            ("front", "3322 1101", "LLll LLlS LllS lllS"),
            ("back", "3222 1110", "LllS lllS lllS llSS"),
            (hand, "3332 1100", "LLll LllS LllS lllS"),
            (inner, "2221 1100", "llSS llSS llSS llSS"),
        ):
            start = cuff_row + 2
            skin.clear(sleeve, side, (0, cuff_row, 4, 12))
            skin.paint(sleeve, side, cuff, (0, cuff_row))
            rows = arm.split()[:10 - start]
            skin.paint(f"{hand}_arm", side, " ".join(rows), (0, start))


def school_blouse(skin, blue):
    PARTS["cross_collar_gown"](skin, blue, extend_hem=False)
    # A piped diagonal opening and a flat, short hem.
    skin.paint("jacket", "front", "........ ...3.... ..32.... .32..... 32......")
    skin.paint("jacket", "back", "22222211 11111110", (0, 10))
    skin.paint("jacket", "right", "3222 1110", (0, 10))
    skin.paint("jacket", "left", "2211 1110", (0, 10))
    rolled_sleeves(skin, 6)


def pleated_skirt(skin):
    """Align the pleats across both legs of the standard player silhouette."""
    cloth(skin, SKIRT)
    front = (
        "33222221", "33223221", "33223221", "32123221", "32123211",
        "32123211", "32123211", "21112110",
    )
    back = (
        "33222221", "33222221", "33223221", "32223221", "32223221",
        "32223211", "32223211", "21112110",
    )
    for index, hand in enumerate(HANDS):
        start = index * 4
        inner = "left" if hand == "right" else "right"
        leg, shell = f"{hand}_leg", f"{hand}_trouser"
        panels = {
            "front": " ".join(row[start:start + 4] for row in front),
            "back": " ".join(row[4 - start:8 - start] for row in back),
            hand: "3322 3322 3222 3221 3221 3221 3221 2110" if index == 0 else
                  "2221 2221 2211 2211 2211 2211 2111 1100",
            inner: "2211 2211 2211 2211 2111 2111 2111 1100",
        }
        skin.panel(leg, panels)
        skin.panel(leg, {"top": "3322 3322 3222 2221", "bottom": "1110 1110 1110 1100"})
        skin.panel(shell, panels)
        for side in WALLS:
            skin.paint(leg, side, "LllS WWww wwll wwll", (0, 8))
    cloth_shoes(skin, ("232128", "302d34", "424147", "615b59"))


def girl_bob():
    skin = new_skin(("c28e78", "e1b094", "f1c4a4", "b47870"))
    skin.colors["b"] = "#8b665b"
    head(skin, """
        HHjHHHHh HjjHHHHH LjHHHHHh HbLLlbLH
        HEKLLEKh HLLLLllh hLlMlllh hIiLLiIh
    """, {
        "right": "hHHHHHjH HHHHHjjH HHHHHHjH HjHHHHLL HjHHHHLl HjHHHHhl HHHHHHhh hhHHHhhh",
        "left": "hhHHHHHH hHHHHHHH hHHHHHHH llHHHHHH lIHHHHHh lhHHHHHh hhHHHHhh hhhHHhhh",
        "back": "hHHHHHhh HHjjHHHh HHjjHHHh HHjHHHHh HHjHHHhh HHHHHHhh hHHHHhhh hhHHhhhh",
        "top": "hHHHHHhh HjjHHHHh HjjHHHHh HjjHHHHh HjHHHHHh HHHHHHhh HHHHHhhh hhHHHhhh",
    }, hair="29272d 40383d 564549 655255")
    skin.panel("hat", {
        "right": "........ ........ ........ ........ ..H..... .HH..... .HHH.... ..hhh...",
        "left": "........ ........ ........ ........ .....H.. .....H.. ....HH.. ....hh..",
        "back": "........ ........ ........ ........ .H...... .HH...H. .HHH.HH. ..hhh.h.",
    })
    school_blouse(skin, ("4d6576", "698699", "88a5b5", "a5bfcb"))
    pleated_skirt(skin)
    return skin.image


def girl_braids():
    skin = new_skin(("ae7a65", "d39b80", "e8b497", "a56d62"))
    skin.colors.update(PILOT["palette"]("bTy", "7b5145 8b5948 503932"))
    head(skin, """
        jHHhHHHh HHhLHjHH HhLLLlHH HbLLlbLH
        iEKLLEKi HLLLLllh HiLMllih hIiLLiIh
    """, {
        "right": "hhHHHHHH hHHHHHjH HHHHjjHH HHHHHHHL hHHHHHLl hHHHHLli HHHHHHhI HHhHHhhh",
        "left": "hhHHHHHH hHHHHHHH hHHHHHHH lhHHHHHH lIhHHHHH iShHHHHh hhHHHHHh hhHHHhhh",
        "back": "HHHHhHHh HjHHhHHh HjjHHHhh HjjHHHhh HjHHHHhh HHHHHHhh HHhHHhhh HhHHhhhH",
    }, hair="28262a 423631 59453c 6a5145")
    skin.paint("hat", "front", "H......H h......h", (0, 6))
    school_blouse(skin, ("526d7b", "738c99", "91acb8", "aec4cc"))
    skin.paint("jacket", "front", """
        H......H jH....Hh Hj....Hh
        jH....Ih Hj....Hh .T....y.
        .h....h.
    """)
    pleated_skirt(skin)
    return skin.image


def muddy_hem(skin, aproned=False):
    skin.colors.update(PILOT["palette"]("uv", "746253 5d5044"))
    skin.paint("jacket", "back", ".....u.. .u..uuv. .uvu.vvv", (0, 9))
    skin.paint("jacket", "right", "u... vu..", (0, 10))
    skin.paint("jacket", "left", "...u ..uv", (0, 10))
    if aproned:
        skin.paint("left_trouser", "front", "..u. ..uv .uvv", (0, 2))
        skin.paint("right_trouser", "front", "u... uv..", (0, 3))
    else:
        skin.paint("jacket", "front", "......u. .uu...uv .uv..uvv", (0, 9))


def dockworker():
    skin = new_skin(("976c55", "ba8867", "d6a57b", "935a4f"))
    head(skin, """
        HHHHHHhh HHHHHHHh ILLLLllI IbbLLbbI
        iEKLLEKi iLLLLlli iLLMMlli IiLLLLiI
    """, {
        "back": "HHHHHhhh HHHHhhhh hHHHhHhh hHHHHhhh hHHHhhhh hHHhhHhh hhhhhhhh IhhhhhhI",
        "top": "hhHHHHhh hHHHHHHh HHHjjHHh HHHjHHHh HHHHHHHh HHHHHHhh HHhHHhhh hhhhhhhh",
    }, hair="282727 423a35 5b483b 6a5345")
    work_pants = ("30353b", "414c55", "53616a", "6c7781")
    trousers(skin, work_pants)
    PARTS["short_jacket"](skin, DOCK_COAT)
    rolled_sleeves(skin, 4)
    PARTS["rolled_cuffs"](skin, work_pants)
    cloth_shoes(skin)
    # A coarse shoulder cloth drapes over the body's left seam and upper arm.
    cloth(skin, ("847a68", "a49a84", "c2b8a2", "d5cbb6"))
    skin.paint("jacket", "top", "......32 ......32 ......32 ......32")
    skin.paint("left_sleeve", "top", "32.. 32.. 32.. 32..")
    skin.paint("jacket", "front", "......32 ......32 ......32 .....332 .....321 .....320 .....210")
    skin.paint("left_sleeve", "front", "32.. 21.. 1...")
    skin.paint("jacket", "back", "32...... 32...... 332..... 321..... 321..... 320..... 210.....")
    skin.paint("left_sleeve", "back", "..32 ..21 ...1")
    muddy_hem(skin)
    return skin.image


def millworker():
    skin = new_skin(("b37f69", "d5a084", "edb99a", "aa7165"))
    head(skin, """
        HHHHHHHh HHHHHHhh HHHLLlHH hbrLLbLh
        hEKLLEKh hLLLLllh hiLLMlih hIiLLiIh
    """, PARTS["TIED"], hair="291f23 433638 594948 695653")
    # The scarf is close over the crown, with a short knot at the nape.
    cloth(skin, ("6d6359", "8a8175", "aea595", "c6beab"))
    skin.panel("hat", {
        "top": "33333322 33333322 33332222 33332221 33322221 33222211 33221111 32211111",
        "front": "33333322 33322222 211....1",
        "right": "33333333 33333332 33222221 2221.... 111.....",
        "left": "22222222 22222221 22222211 ...11111 .....111",
        "back": "33332221 33322221 33222221 32222211 21132111 ...321.. ..21.1.. ..1.....",
    })
    trousers(skin, PARTS["CHARCOAL"])
    PARTS["short_jacket"](skin, MILL_BLOUSE)
    rolled_sleeves(skin, 6)
    PARTS["apron"](skin, WORK_APRON, length=5)
    skin.paint("jacket", "front", """
        ..2..1.. ..2..1.. ..3221.. ..3321..
        ..3211.. .332211. .322211. 33333322
    """)
    skin.paint("jacket", "top", "..2..1.. ..2..1.. ..2..1.. ..2..1..")
    skin.paint("jacket", "back", "..2..1.. ..2..1.. ..2..1.. ..2..1.. ..221... ..21....")
    skin.paint("jacket", "front", "....22.. ....11..", (0, 9))
    cloth_shoes(skin)
    muddy_hem(skin, aproned=True)
    return skin.image


def newsboy():
    skin = new_skin(("ba846a", "dda686", "efbd99", "b57a69"))
    skin.colors["g"] = "#cc927b"
    head(skin, """
        HHHHHHhh HHHHHHHh HLLLllHH HLLLLllH
        iLbLLbLi iEKLLEKi iglMMlgi IiLLLLiI
    """, hair="2d2827 443833 5a443a 6c5145")
    cloth(skin, ("393331", "504943", "685e56", "82756a"))
    skin.panel("hat", {
        "top": "23333321 33333332 33333222 33332222 33232321 33223221 32222211 22222110",
        "front": "23333322 33332222 33222221 .110000.",
        "right": "23333332 33333222 32222222 ....1110",
        "left": "22222221 22222211 22221111 0111....",
        "back": "23333222 33322221 22221111",
    })
    trousers(skin, NEWS_DENIM)
    PARTS["short_jacket"](skin, ("6e6257", "8a7d70", "a69a89", "c0b3a0"))
    # Cover the cloth jacket's toggles with a plain light shirt front.
    skin.clear("jacket", "front", (0, 0, 8, 12))
    skin.paint("body", "front", """
        333SS232 33312222 33222222 33222221
        33222221 33222221 32222221 32222221
        32222211 33222111 32222111 11111110
    """)
    cloth(skin, NEWS_DENIM)
    skin.colors.update(PILOT["palette"]("XYZA", "655543 8c765d a48e72 bb9e73"))
    skin.paint("jacket", "front", """
        .Z....Y. .Z....Y. .ZY...Y. ..Y..YX.
        ..Z..Y.. .2A33A1. .333221. .332211.
        33322111 33222111 33222211 22111110
    """)
    skin.paint("jacket", "top", ".Z....Y. .Z....Y. .Z....Y. .Z....Y.")
    skin.paint("jacket", "back", """
        .Y....Z. .YY..YZ. ..Y..Z.. ..YYZ...
        ...Z.... ...Y.... ...Y.... ...X....
        33222221 33222221 32222211 22111110
    """)
    skin.paint("jacket", "right", "2332 3222 2221 1110", (0, 8))
    skin.paint("jacket", "left", "2221 2211 2111 1100", (0, 8))
    cloth_shoes(skin)
    # A folded newspaper wraps one sleeve corner. Gray bars suggest print.
    cloth(skin, ("77746c", "a2a095", "c5bfb0", "e3daca"))
    skin.paint("left_sleeve", "front", "..23 .331 .312 ..21", (0, 5))
    skin.paint("left_sleeve", "left", "32.. 103. 213. 112.", (0, 5))
    return skin.image


SAMPLES = (
    ("p5_male_student_a", "男学生", "Male Student", "男学生 A", "Male student A", "藏青立领", "Ink-blue uniform", boy_a),
    ("p5_male_student_b", "男学生", "Male Student", "男学生 B", "Male student B", "灰呢立领", "Slate uniform", boy_b),
    ("p5_female_student_a", "女学生", "Female Student", "女学生 A", "Female student A", "短发", "Bob", girl_bob),
    ("p5_female_student_b", "女学生", "Female Student", "女学生 B", "Female student B", "麻花辫", "Braids", girl_braids),
    ("p5_dockworker", "码头苦力", "Dock Porter", "码头苦力", "Dock porter", "搭肩粗布", "Shoulder cloth", dockworker),
    ("p5_textile_worker", "纱厂工人", "Textile Mill Worker", "纱厂工人", "Mill worker", "包头巾与围裙", "Scarf and apron", millworker),
    ("p5_newsboy", "报童", "Newsboy", "报童", "Newsboy", "鸭舌帽与背带裤", "Cap and braces", newsboy),
)


def save_language():
    fragment = json.loads(LANG.read_text(encoding="utf-8-sig")) if LANG.exists() else {}
    for locale, index in (("zh_cn", 1), ("en_us", 2)):
        entries = fragment.setdefault(locale, {})
        for sample in SAMPLES:
            entries[f"entity.beatjap.{sample[0]}"] = sample[index]
    encoded = json.dumps(fragment, ensure_ascii=False, indent=2) + "\n"
    if not LANG.exists() or LANG.read_text(encoding="utf-8") != encoded:
        LANG.write_text(encoded, encoding="utf-8", newline="\n")


# Same wide-player rest pose as the pilot, with 0.5 texel of preview padding
# on each face of every outer layer.
PLAYER_BOXES = (
    ("head", "hat", (-4, 24, -4), (8, 8, 8)),
    ("body", "jacket", (-4, 12, -2), (8, 12, 4)),
    ("right_arm", "right_sleeve", (-8, 12, -2), (4, 12, 4)),
    ("left_arm", "left_sleeve", (4, 12, -2), (4, 12, 4)),
    ("right_leg", "right_trouser", (-4, 0, -2), (4, 12, 4)),
    ("left_leg", "left_trouser", (0, 0, -2), (4, 12, 4)),
)


def preview_faces(skin):
    uv = PILOT["skin_uv"](4)
    for base, shell, origin, size in PLAYER_BOXES:
        yield from PILOT["cube_faces"](origin, size, skin, uv[base])
        yield from PILOT["cube_faces"](origin, size, skin, uv[shell], inflate=0.5)


def save_preview(skins):
    sheet = Image.new("RGB", (1322, 812), PILOT["PAPER"])
    draw = ImageDraw.Draw(sheet)
    label, card = PILOT["label"], PILOT["player_card"]
    muted, rule = PILOT["MUTED"], PILOT["RULE"]
    label(draw, (26, 23), "学生与劳工", "Students and Workers", 31, True)
    label(draw, (27, 66), "RegionMemes · 64×64 人形皮肤", "RegionMemes / 64×64 skins", 15, color=muted)
    draw.line((27, 91, 1295, 91), fill=rule)
    draw.line((1141, 102, 1141, 792), fill=rule)

    with Image.open(OUT / "north_farmer_a.png") as farmer:
        reference = farmer.convert("RGBA")
    columns = [(78 + 151 * i, *sample[3:7], skin)
               for i, (sample, skin) in enumerate(zip(SAMPLES, skins, strict=True))]
    columns.append((1151, "华北农民", "North China farmer", "P1 对照", "P1 reference", reference))
    views = ((141, 0, "正面", "Front"), (362, 180, "背面", "Back"), (583, 45, "斜 45°", "45°"))
    for x, title, title_en, detail, detail_en, skin in columns:
        label(draw, (x + 72, 100), title, title_en, 16, True, anchor="mt")
        label(draw, (x + 72, 121), detail, detail_en, 13, color=muted, anchor="mt")
        faces = list(preview_faces(skin))
        for y, yaw, _, _ in views:
            card(sheet, x, y, faces, yaw)
    for y, _, title, title_en in views:
        label(draw, (26, y + 104), title, title_en, 14, color=muted, anchor="lm")

    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    PILOT["save_texture"](sheet, PREVIEW)


def main():
    skins = [sample[-1]() for sample in SAMPLES]
    for sample, skin in zip(SAMPLES, skins, strict=True):
        PILOT["save_texture"](skin, OUT / f"{sample[0]}.png")
    save_language()
    save_preview(skins)
    print(f"Generated {len(skins)} P5 skins, language entries and {PREVIEW.name}.")


if __name__ == "__main__":
    main()
