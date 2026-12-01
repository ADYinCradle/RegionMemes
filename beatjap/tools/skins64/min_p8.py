"""Paint five 64×64 Japanese home-front civilian skins and their contact sheet.

Run from the worktree root: python -I beatjap/tools/skins64/min_p8.py
All cloth folds and markings are placed by hand in face-local UV grids.
"""

import json
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "beatjap/src/main/resources/assets/beatjap/textures/entity/civilian"
PREVIEW = ROOT / "_preview/gap_p8.png"
LANG = ROOT / "_lang_fragment.json"

PARTS = run_path(str(HERE / "civilian_parts.py"))
PILOT = PARTS["PILOT"]
new_skin = PARTS["new_skin"]
paint_head = PARTS["paint_head"]
hair_bun = PARTS["hair_bun"]
short_jacket = PARTS["short_jacket"]
cross_collar_gown = PARTS["cross_collar_gown"]
trousers = PARTS["trousers"]
cloth_shoes = PARTS["cloth_shoes"]

SIDES = ("right", "left")
WALLS = PILOT["WALLS"]
TOBACCO = ("493f30", "63533d", "7f6b4d", "9d8863")
CAP_BROWN = ("443a31", "5c4c3c", "77634c", "968063")
PLUM = ("453638", "615053", "7a6263", "987d77")
MONPE = ("313d49", "425262", "566b7b", "758998")
INK_BLUE = ("2e3740", "3b4a59", "4f606e", "657989")
SMOCK = ("9a9b91", "b9bab0", "d5d7cb", "eaece1")
WORK_GRAY = ("515454", "696e6d", "828986", "a0a59e")
WORK_TAN = ("3e3a35", "555049", "6d6458", "897d6d")
DONZA = ("27383d", "3a5156", "4c686e", "64848a")
MOSS = ("3c3e33", "525544", "6b6c55", "87856b")
TABI = ("2d2c2a", "414243", "54595a", "8a7c61")


def fabric(skin, colors):
    skin.colors.update(zip("0123", (f"#{color}" for color in colors), strict=True))


def national_uniform():
    # Type B standing turn-down collar, twin breast flaps and civilian buttons.
    # https://search.showakan.go.jp/search/photo/detail.php?id=90020243
    skin = new_skin(("b3876b", "d5a381", "e7b892", "ab765f"))
    paint_head(skin)
    skin.paint("head", "front", """
        HHHHHHhh HHHhhhhh HLLLlllh iHHLlHHi
        iEKLlEKi iLLLLlli iLLMMLli IiLLLLiI
    """)
    trousers(skin, TOBACCO)
    cloth_shoes(skin)
    short_jacket(skin, TOBACCO)
    fabric(skin, TOBACCO)
    skin.paint("body", "front", """
        333SS332 33211222 33321222 33221221
        33221221 33221221 32221221 32221221
        32221221 32221121 32221121 11110110
    """)
    skin.clear("jacket", "front", (0, 0, 8, 12))
    skin.colors["B"] = "#b19368"
    skin.paint("jacket", "front", """
        ..3..2.. ..2311.. ....0... 333.B222
        2B2.0211 211.B110 111.0110 ....B...
        ....0... ....B... ....0...
    """)
    skin.paint("body", "back", "33212221 33212221 32212221 32212211", (0, 7))

    fabric(skin, CAP_BROWN)
    skin.panel("head", {
        "front": "33333322 33322221 32222221",
        "right": "23333333 33333333 33222222",
        "left": "33332222 33222222 22222211",
        "back": "23333322 33332222 32222221",
        "top": """
            23333322 33333332 33333332 33323322
            33323322 33323322 33323321 33222211
        """,
    })
    skin.paint("hat", "front", ".333322. 11000001", (0, 2))
    skin.paint("hat", "right", ".....223 ......10", (0, 2))
    skin.paint("hat", "left", "221..... 01......", (0, 2))
    return skin.image


def monpe_trousers(skin):
    """Use the trouser shell for fullness above the cinched ankle."""
    trousers(skin, MONPE)
    for hand in SIDES:
        inner = "left" if hand == "right" else "right"
        leg, shell = f"{hand}_leg", f"{hand}_trouser"
        if hand == "right":
            front = """
                3332 3322 3322 3322 3322 3222
                3232 2332 1222 .11.
            """
            outer = "2333 3333 3333 3323 3323 3223 3222 3232 2312 .11."
        else:
            front = """
                3222 3222 3222 3221 3221 3221
                2321 2321 2221 .11.
            """
            outer = "2221 2221 2221 2221 2211 2221 2321 2321 2211 .11."
        skin.panel(shell, {
            "front": front,
            hand: outer,
            "back": "3332 3322 3322 3322 3222 3122 3222 2322 2221 .11.",
            inner: "2221 2221 2221 2221 2211 2211 2211 2111 1101 .11.",
        })
        for wall in WALLS:
            skin.paint(leg, wall, "1110 2110", (0, 8))
    cloth_shoes(skin, TABI)


def monpe_woman():
    # Recut kimono fabric, gathered hems, and a waist-length wrap blouse.
    # https://museum.city.fukuoka.jp/sp/exhibition/537/
    skin = new_skin(("c58c7a", "dea991", "f0c3a5", "bb806f"))
    paint_head(skin, tied_hair=True)
    skin.panel("head", {
        "front": """
            HHHhhhhh HHHHHhhh HHLLllHh HLLllHhh
            HEKLEKhh hLLLLllh hiLMMLlh hiLLLLih
        """,
        "right": """
            hhhHHHHH hhHHHHHH hHHHHHHH hHHHHhHL
            hHHHhhIL hHHHhHSl hHHHhHhi hhhhhhhh
        """,
        "left": """
            hhhhhHHh hhhhHHHh hhhhHHHh HhhhHHHh
            HhhhHHHh lhHHHHhh lhhHHhhh hhhhhhhh
        """,
    })
    skin.paint("hat", "front", "..HHH... .HHH.... .H......", (0, 1))
    monpe_trousers(skin)
    cross_collar_gown(skin, PLUM, extend_hem=False)
    fabric(skin, PLUM)
    skin.paint("jacket", "front", "33333322 21111111", (0, 9))
    skin.paint("jacket", "right", "2333 1111", (0, 9))
    skin.paint("jacket", "left", "2221 1110", (0, 9))
    skin.paint("jacket", "back", "33222221 21111110", (0, 9))
    return skin.image


def defense_association_member():
    # White kappogi and white tasuki from the wearer's right shoulder.
    # https://kameyamarekihaku.jp/content/27kikaku/kikakuten27_webzuroku/27corner3.html
    skin = new_skin(("b37e68", "d9a187", "ebba9e", "a66c62"))
    paint_head(skin, tied_hair=True)
    skin.paint("head", "front", """
        HHHhHHHH HHhhHHHH HhLLLLhH HhILLlIh
        hEKLLEKh hLLLLLlh hiLMMlih hIiLLiIh
    """)
    hair_bun(skin)
    trousers(skin, INK_BLUE)
    cloth_shoes(skin)
    short_jacket(skin, SMOCK)
    skin.colors.update(PILOT["palette"](
        "uvwyabz", "404954 576371 f5f3e6 ded9c8 989589 555962 727681",
    ))
    fabric(skin, SMOCK)
    skin.panel("body", {
        "top": "33333322 33uvv322 33vuv322 32222221",
        "front": """
            33vSSu32 333vu332 33333322 33333222
            33332222 33232222 33232212 33232212
            33232212 33322221 33222221 33222221
        """,
        "back": """
            333vuu22 333uvu22 333uvu21 332uvu21
            332uvu21 332uvu21 332uvu21 332uvu21
            332uvu21 332uvu21 332uvu21 332uvu21
        """,
    })
    skin.clear("jacket", "front", (0, 0, 8, 12))
    skin.clear("jacket", "back", (0, 0, 8, 12))
    skin.panel("jacket", {
        "top": "........ ........ .wy..... .wya....",
        "front": """
            .wya.... .wba.... ..wba... ..wza...
            ...wba.. ...wzya. ....wba. ....wba.
            .....wya .....wya ......ya
        """,
        "back": """
            .....yw. ...3.yy. ..232wya ...3wya.
            ....wya. ...wya.. ...wya.. ..wya...
            ..wya... .wya.... .wya....
        """,
    })
    skin.paint("jacket", "right", "2333 2222", (0, 10))
    skin.paint("jacket", "left", "...w .yw2 yw21 2221", (0, 8))
    for hand in SIDES:
        inner = "left" if hand == "right" else "right"
        sleeve = f"{hand}_sleeve"
        skin.panel(sleeve, {
            "front": "3332 3332 3332 3322 3322 3321 3321 2321 2221 1100",
            "back": "3322 3322 3322 3222 3222 3221 3221 2221 2221 1100",
            hand: "3332 3332 3322 3322 3322 3321 3321 2321 2221 1100",
            inner: "3221 3221 3221 2221 2221 2221 2221 2211 2211 1100",
            "top": "3332 3332 3322 3222",
        })
        # Continue the smock to mid-thigh, with the blue kimono visible below.
        hem = f"{hand}_trouser"
        skin.panel(hem, {
            "front": "3322 3322 3222 3221 2211"
            if hand == "right" else "2221 2221 2221 2221 1110",
            hand: "2333 2333 2233 2222 2211"
            if hand == "right" else "2221 2221 2221 2221 1110",
            "back": "uu21 uu21 uu21 uu21 uu10"
            if hand == "right" else "332u 332u 322u 322u 211u",
            inner: "2221 2221 2221 2221 1110",
        })
    return skin.image


def factory_apprentice():
    # Pale shop jacket and upper-arm patch, adapted from an archived work jacket.
    # https://jpsearch.go.jp/item/arc_resource-MWP00820_00
    skin = new_skin(("c99674", "e1ab87", "f0c29a", "b77f65"))
    paint_head(skin)
    skin.paint("head", "front", """
        hhhhHHhh HHHHHhHH HLLLLHlH ILHlHLLh
        iEKLLEKi lLLLLLli iLLLMlli IiLLLLiI
    """)
    trousers(skin, WORK_TAN)
    cloth_shoes(skin, TABI)
    short_jacket(skin, WORK_GRAY)
    fabric(skin, WORK_GRAY)
    skin.colors.update(PILOT["palette"]("UVPX", "b4a993 827766 bbb29d 5f625c"))
    skin.paint("body", "front", """
        333SS332 333UV332 332UV222 33220322
        33220321 33220321 33220321 32220321
        32220321 32220321 32220321 11110110
    """)
    skin.clear("jacket", "front", (0, 0, 8, 12))
    skin.paint("jacket", "front", """
        .33..22. ..32.2.. ..330222 .332.211
        ....0211 ....0110 ....0... ....01..
        ....0... ....01.. ....0...
    """)
    skin.paint("jacket", "back", "33333222 22111111", (0, 2))

    for hand in SIDES:
        arm, sleeve = f"{hand}_arm", f"{hand}_sleeve"
        for wall in WALLS:
            skin.clear(sleeve, wall, (0, 6, 4, 12))
            skin.paint(arm, wall, "LllS LLlS LllS lllS lllS lllS", (0, 6))
            skin.paint(sleeve, wall, "3322 2110" if wall in ("right", "front")
                       else "3221 1110", (0, 5))
    skin.paint("left_sleeve", "left", "PPP. PXP. XXX.", (0, 2))
    skin.paint("left_sleeve", "front", "...P ...P ...X", (0, 2))
    return skin.image


def fisherman():
    # Donza-style sashiko jacket, dark leggings and knotted cloth hachimaki.
    # https://hokkaido-digital-museum.jp/hokkaido/culture/c-02/
    skin = new_skin(("a9795b", "bd8a66", "d9a479", "a16d57"))
    paint_head(skin)
    skin.colors.update(PILOT["palette"]("hH", "292928 4b443a"))
    skin.panel("head", PILOT["HAIR"] | {"front": """
        HHhHHHHh HHHhHHhh HLLLllhH iHHLLHHi
        iEKLLEKi iLLLLlli iLMMLlli IiiLLiiI
    """})
    trousers(skin, MOSS)
    cloth_shoes(skin, TABI)
    cross_collar_gown(skin, DONZA)
    fabric(skin, DONZA)
    skin.colors.update(PILOT["palette"]("ABCF", "a8ae9e cbc9b2 5d7776 839b97"))
    skin.paint("body", "front", """
        333AS332 333BA332 332AB322 332B3222
        33222221 33222221 33222221 33222221
        33222221 33222221 33222221 33222211
    """)
    skin.clear("jacket", "front", (0, 0, 8, 12))
    skin.panel("jacket", {
        "front": """
            ..3..2.. .C30.21. .C30C1.. .C3C1...
            .CC1.... .C1..... .C1..... .C1.....
            33333322 11111110 .C1.....
        """,
        "back": """
            ..3322.. ........ .F.F.F.. ..C.C.C.
            ........ ........ ........ ........
            33222221 11111110
        """,
    })
    for wall in ("right", "left"):
        skin.paint("jacket", wall, "2333 1111" if wall == "right" else "2221 1110", (0, 8))
    for hand in SIDES:
        skin.paint(f"{hand}_sleeve", hand, "F.C.", (0, 8))
        skin.paint(f"{hand}_sleeve", "front", ".F.C", (0, 8))

    fabric(skin, ("838c89", "a2aea8", "c3cdc2", "dde2d4"))
    skin.paint("hat", "front", "33333322 22111111", (0, 2))
    skin.paint("hat", "right", "22233333 11222222", (0, 2))
    skin.paint("hat", "left", "22222221 11111110", (0, 2))
    skin.paint("hat", "back", "22223321 11133211 ...21... ..21.1.. ..1..1..", (0, 2))
    return skin.image


SAMPLES = (
    ("p8_national_uniform", "国民服男子", "Man in National Uniform", "国民服男子", "National Uniform", national_uniform),
    ("p8_monpe_woman", "穿劳动裤（もんぺ）的妇女", "Woman in Monpe Trousers", "劳动裤妇女", "Monpe Trousers", monpe_woman),
    ("p8_defense_association", "国防妇人会", "National Defense Women's Association Member", "国防妇人会", "Women's Association", defense_association_member),
    ("p8_factory_apprentice", "工厂学徒", "Factory Apprentice", "工厂学徒", "Factory Apprentice", factory_apprentice),
    ("p8_fisherman", "渔民", "Fisherman", "渔民", "Fisherman", fisherman),
)


def save_language():
    fragment = json.loads(LANG.read_text(encoding="utf-8-sig")) if LANG.exists() else {}
    for locale, index in (("zh_cn", 1), ("en_us", 2)):
        entries = fragment.setdefault(locale, {})
        for sample in SAMPLES:
            entries[f"entity.beatjap.{sample[0]}"] = sample[index]
    output = json.dumps(fragment, ensure_ascii=False, indent=2) + "\n"
    if not LANG.exists() or LANG.read_text(encoding="utf-8") != output:
        LANG.write_text(output, encoding="utf-8", newline="\n")


def preview_faces(image):
    """Use the pilot's wide-arm pose with 0.5 px shell inflation for this sheet."""
    uv = PILOT["skin_uv"](4)
    boxes = (
        ("head", "hat", (-4, 24, -4), (8, 8, 8)),
        ("body", "jacket", (-4, 12, -2), (8, 12, 4)),
        ("right_arm", "right_sleeve", (-8, 12, -2), (4, 12, 4)),
        ("left_arm", "left_sleeve", (4, 12, -2), (4, 12, 4)),
        ("right_leg", "right_trouser", (-4, 0, -2), (4, 12, 4)),
        ("left_leg", "left_trouser", (0, 0, -2), (4, 12, 4)),
    )
    for part, shell, origin, size in boxes:
        yield from PILOT["cube_faces"](origin, size, image, uv[part])
        yield from PILOT["cube_faces"](origin, size, image, uv[shell], inflate=0.5)


def save_preview(skins):
    sheet = Image.new("RGB", (1086, 804), PILOT["PAPER"])
    draw = ImageDraw.Draw(sheet)
    label, card = PILOT["label"], PILOT["player_card"]
    muted, rule = PILOT["MUTED"], PILOT["RULE"]
    label(draw, (30, 23), "日本本土平民", "Japanese Home-Front Civilians", 32, True)
    label(draw, (32, 67), "P8 · 64×64 人形皮肤", "P8 · 64×64 Humanoid Skins", 15, color=muted)
    draw.line((32, 93, 1054, 93), fill=rule)
    draw.line((900, 108, 900, 770), fill=rule)

    columns = [(sample[3], sample[4], skin)
               for sample, skin in zip(SAMPLES, skins, strict=True)]
    with Image.open(OUT / "north_farmer_a.png") as farmer:
        columns.append(("P1 对照 · 华北农民", "P1 · North China Farmer", farmer.convert("RGBA")))
    views = ((133, 0, "正面", "Front"), (351, 180, "背面", "Back"), (569, 45, "斜 45°", "45°"))
    for x, (title, english, skin) in zip((102, 260, 418, 576, 734, 916), columns, strict=True):
        label(draw, (x + 72, 107), title, english, 15, True, anchor="mt")
        faces = list(preview_faces(skin))
        for y, yaw, _, _ in views:
            card(sheet, x, y, faces, yaw)
    for y, _, title, english in views:
        label(draw, (32, y + 103), title, english, 15, color=muted, anchor="lm")
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(PREVIEW)


def main():
    skins = [sample[-1]() for sample in SAMPLES]
    OUT.mkdir(parents=True, exist_ok=True)
    for sample, skin in zip(SAMPLES, skins, strict=True):
        PILOT["save_texture"](skin, OUT / f"{sample[0]}.png")
    save_language()
    save_preview(skins)
    print("Generated five P8 civilian skins, language entries, and gap_p8.png.")


if __name__ == "__main__":
    main()
