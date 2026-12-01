"""Draw the county-town civilians and their comparison sheet.

Run from the worktree root: python -I beatjap/tools/skins64/min_p2.py
"""

import json
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "beatjap/src/main/resources/assets/beatjap/textures/entity/civilian"
LANG = ROOT / "_lang_fragment.json"
PREVIEW = ROOT / "_preview/gap_p2.png"

# Isolated Python leaves this directory off sys.path.
PARTS = run_path(str(HERE / "civilian_parts.py"))
PILOT = PARTS["PILOT"]
new_skin = PARTS["new_skin"]
paint_head = PARTS["paint_head"]
short_jacket = PARTS["short_jacket"]
cross_collar_gown = PARTS["cross_collar_gown"]
trousers = PARTS["trousers"]
cloth_shoes = PARTS["cloth_shoes"]
apron = PARTS["apron"]
palette = PILOT["palette"]

STRAW = "6c5035 987343 b89655 d9b873"
SATCHEL = "5b4639 806047 a27e58 c6a176"
SILK = "232329 303036 414249 62636b"
COTTON = ("929287", "afafa4", "c9c9bd", "e2e1d5")
SMOKE = ("454849", "5c615f", "767a74", "95988d")
ROBE_BROWN = ("493b36", "625049", "7b655b", "958074")
ROBE_BLUE = ("333d48", "48576a", "586c80", "748799")
TEA_BLUE = ("333f49", "475b6b", "597384", "778d97")
TEA_BROWN = ("493e35", "645344", "806c56", "9d866c")
LINEN = ("786c57", "9d8d73", "bba98a", "d0c1a2")


def straw_hat(skin):
    # The head carries the shallow crown. The transparent shell adds the rim.
    skin.colors.update(palette("6789", STRAW))
    skin.panel("head", {
        "top": """
            78888887 89999987 89988887 89899887
            89888877 88988877 88887777 77777776
        """,
        "front": "89999988 99888887 77766777",
        "right": "88999999 88888998 67777777",
        "left": "88888877 88887777 77766666",
        "back": "88888877 88887777 66667777",
    })
    for side, rim in {
        "front": "89999988 67777776",
        "right": "88889999 66777777",
        "left": "88888877 77777666",
        "back": "88888887 66677776",
    }.items():
        skin.paint("hat", side, rim, (0, 2))


def crossbody_satchel(skin):
    skin.colors.update(palette("5678", SATCHEL))
    skin.panel("jacket", {
        "top": ".86..... .86..... .76..... .76.....",
        "front": """
            .76..... .876.... ..876... ...76...
            ...876.. ....875. ...68876 ...88887
            ...87776 ...65665 ...77765 ....6655
        """,
        "left": ".... .... .... .... .... .... 66.. 887. 776. 565. 765. 555.",
        "back": """
            .....667 ....667. ...667.. ...67...
            ..667... .667.... 667..... 776.....
            766..... 765..... 665..... 55......
        """,
    })


def robe_hem(skin, cloth, *, length, edge):
    """Continue the gown across the waist and both legs on the wide player UVs."""
    skin.colors.update(palette("0123", " ".join(cloth)))
    skin.clear("jacket", "front", (0, 11, 8, 12))
    for side, row in {"right": "3221", "left": "2211", "back": "32222221"}.items():
        skin.paint("body", side, row, (0, 11))
    for leg, front, back, outer, inner in (
        ("right", "3322", "2221", "3322", "2221"),
        ("left", "2221", "3222", "2211", "2221"),
    ):
        inside = "left" if leg == "right" else "right"
        for side, top in {"front": front, "back": back, leg: outer, inside: inner}.items():
            lower = top.replace("3", "2")
            hem = lower.replace("2", "1")
            rows = (top, top, lower, top, lower, lower, lower)[:length - 1]
            skin.paint(f"{leg}_leg", side, " ".join((*rows, hem)))
            skin.paint(f"{leg}_trouser", side, hem, (0, length - 1))

    # The fastening falls off center over the left half of the front hem.
    skin.paint("left_trouser", "front", " ".join(edge), (0, 0))


def silk_waistcoat(skin):
    skin.colors.update(palette("6789", SILK))
    skin.panel("jacket", {
        "top": "888..887 998..887 998..877 887..877",
        "front": """
            88....77 898..877 89876877 89877877
            89866877 88877877 88766877 88777877
            87766776 76666666
        """,
        "back": """
            88888877 89988877 89988877 89888777
            89888777 88887777 88887777 88877777
            88777776 76666666
        """,
        "right": "8888 9998 9988 9888 8888 8887 8887 8877 8777 7666",
        "left": "8877 8877 8877 8777 8777 7777 7777 7776 7776 6666",
    })


def spectacles(skin):
    skin.colors.update(palette("678", "4a342e 705344 92755e"))
    skin.paint("hat", "front", ".88..88. 7..66..7 6..77..6 .66..66.", (0, 3))
    skin.paint("hat", "right", "..77", (0, 4))
    skin.paint("hat", "left", "77..", (0, 4))


def shoulder_towel(skin, hand, cloth):
    """Fold a towel over the upper sleeve, with one end longer than the other."""
    skin.colors.update(palette("0123", " ".join(cloth)))
    sleeve = f"{hand}_sleeve"
    if hand == "left":
        skin.panel(sleeve, {
            "top": "332. 332. 322. 322.",
            "front": "322. 322. 321. 321. 221. 110.",
            "back": ".322 .322 .221 .110",
        })
    else:
        skin.panel(sleeve, {
            "top": ".332 .332 .322 .322",
            "front": ".332 .322 .321 .221 .110",
            "back": "322. 322. 321. 321. 221. 221. 110.",
        })


def peddler():
    skin = new_skin(("ac7558", "ca936c", "e6b382", "965f4f"))
    paint_head(skin)
    skin.paint("head", "front", """
        HHHHHhhh HHHHHHhh HHLlllhh HhLLlIhH
        HEKLLEKI iLLLLlli iLLMMlli IiLLLLiI
    """)
    trousers(skin, PARTS["STONE"])
    short_jacket(skin, PARTS["INDIGO"])
    cloth_shoes(skin)
    straw_hat(skin)
    crossbody_satchel(skin)
    return skin.image


def shopkeeper():
    skin = new_skin(("b77e61", "d8a37e", "edbf99", "9d655a"))
    paint_head(skin)
    skin.panel("head", {
        "front": """
            HHHHHhhh HHLLLlhh HLLLLllH HIILLIIh
            HEKLLEKi iLLhhlli iLhMMhli IiLLLLiI
        """,
        "top": """
            HHhhhHhh HHHHhhhh HHHHHHhh HHhHHHhh
            HHhHHHhh HHHHHHhh HHHLLhhh HHLLLlhh
        """,
    })
    trousers(skin, PARTS["CHARCOAL"])
    cross_collar_gown(skin, ROBE_BROWN, extend_hem=False)
    robe_hem(skin, ROBE_BROWN, length=8, edge=("1", "1", "0", "1", "1", "1", "0"))
    cloth_shoes(skin)
    silk_waistcoat(skin)
    return skin.image


def bookkeeper():
    skin = new_skin(("c28f75", "dfae8c", "f1c9a6", "b77e72"))
    paint_head(skin)
    skin.panel("head", {
        "front": """
            HHHHhHHH HHHHhHHH HIILLLIH hLLLLllh
            lEKLlKEl iLLLLLli iLLLLlli IiiMMiiI
        """,
        "top": """
            HHHHhHHh HHHHhHHh HHHHhHHh HHHhHHHh
            HHHhHHHh HHhHHHhh HhHHHHhh HHHHhHHH
        """,
    })
    trousers(skin, PARTS["EARTH"])
    cross_collar_gown(skin, ROBE_BLUE, extend_hem=False)
    robe_hem(skin, ROBE_BLUE, length=6, edge=("1", "1", "0", "1", "0"))
    cloth_shoes(skin)
    spectacles(skin)
    return skin.image


def teahouse_white():
    skin = new_skin(("c0876c", "dea482", "edbd96", "a16a61"))
    paint_head(skin)
    skin.panel("head", {
        "front": """
            HHHhhHHH HHHHHHhh hHHHhLlh IHHLLIli
            iEKLLEKi iLLLLLli iLLMMlli IilLLliI
        """,
        "right": """
            HHHHhhHH hhHHHHHH hHHHHHHH hhHHHiHh
            hhHHLIih hhhHLIhh hhhhIlii hhhhIiiI
        """,
    })
    trousers(skin, PARTS["CHARCOAL"])
    short_jacket(skin, COTTON)
    cloth_shoes(skin)
    apron(skin, TEA_BLUE, length=8)
    shoulder_towel(skin, "left", LINEN)
    return skin.image


def teahouse_gray():
    skin = new_skin(("a97760", "c59374", "dda587", "9f6458"))
    paint_head(skin)
    skin.panel("head", {
        "front": """
            hhhhHHHh hhHHHHhh hHLLllHh hIILLIIi
            iEKLLEKi iLLLLLLi iLLLMlli IiLLLLiI
        """,
        "back": """
            hhhhhHHh hhhhHHHh hhHHHHHh hhHHHHhh
            hhhHHHhh Ihhhhhhi IIhhhhiI iiIIIIii
        """,
    })
    trousers(skin, PARTS["BLUE_GRAY"])
    short_jacket(skin, SMOKE)
    cloth_shoes(skin)
    apron(skin, TEA_BROWN, length=8)
    shoulder_towel(skin, "right", PARTS["TOWEL"])
    return skin.image


SAMPLES = (
    ("p2_peddler", "货郎", "Peddler", "草帽 · 斜挎布包", "Straw hat · Satchel", peddler),
    ("p2_shopkeeper", "掌柜", "Shopkeeper", "长袍 · 黑绸坎肩", "Long gown · Silk vest", shopkeeper),
    ("p2_bookkeeper", "账房先生", "Bookkeeper", "圆框眼镜", "Round spectacles", bookkeeper),
    ("p2_teahouse_white", "茶馆伙计", "Teahouse Attendant", "白衫 · 蓝围裙", "White shirt · Blue apron", teahouse_white),
    ("p2_teahouse_gray", "茶馆伙计", "Teahouse Attendant", "灰衫 · 褐围裙", "Gray shirt · Brown apron", teahouse_gray),
)


def save_language():
    fragment = json.loads(LANG.read_text(encoding="utf-8-sig")) if LANG.exists() else {}
    for locale, index in (("zh_cn", 1), ("en_us", 2)):
        entries = fragment.setdefault(locale, {})
        entries.update({f"entity.beatjap.{sample[0]}": sample[index] for sample in SAMPLES})
    output = json.dumps(fragment, ensure_ascii=False, indent=2) + "\n"
    if not LANG.exists() or LANG.read_text(encoding="utf-8") != output:
        LANG.write_text(output, encoding="utf-8", newline="\n")


def preview_faces(image):
    """Use the pilot's UV and cameras with a half-texel offset for every shell."""
    uv = PILOT["skin_uv"](4)
    for base, shell, origin, size in (
        ("head", "hat", (-4, 24, -4), (8, 8, 8)),
        ("body", "jacket", (-4, 12, -2), (8, 12, 4)),
        ("right_arm", "right_sleeve", (-8, 12, -2), (4, 12, 4)),
        ("left_arm", "left_sleeve", (4, 12, -2), (4, 12, 4)),
        ("right_leg", "right_trouser", (-4, 0, -2), (4, 12, 4)),
        ("left_leg", "left_trouser", (0, 0, -2), (4, 12, 4)),
    ):
        yield from PILOT["cube_faces"](origin, size, image, uv[base])
        yield from PILOT["cube_faces"](origin, size, image, uv[shell], 0.5)


def save_preview(skins):
    sheet = Image.new("RGB", (1087, 818), PILOT["PAPER"])
    draw = ImageDraw.Draw(sheet)
    label, card = PILOT["label"], PILOT["player_card"]
    muted, rule = PILOT["MUTED"], PILOT["RULE"]
    label(draw, (29, 24), "县城市井", "County-town Civilians", 32, True)
    label(draw, (31, 65), "REGIONMEMES  /  BEATJAP   ·   64×64", "REGIONMEMES  /  BEATJAP   ·   64×64",
          14, color=muted)
    draw.line((30, 92, 1057, 92), fill=rule)

    with Image.open(OUT / "north_farmer_a.png") as farmer:
        reference = farmer.convert("RGBA")
    columns = [(*sample[1:5], skin) for sample, skin in zip(SAMPLES, skins, strict=True)]
    columns.append(("华北农民", "North China Farmer", "P1 画风对照", "P1 reference", reference))
    views = ((143, 0, "正面", "Front"), (365, 180, "背面", "Back"), (587, 45, "斜 45°", "45°"))
    draw.line((895, 105, 895, 796), fill=rule)

    for x, (title, english, detail, detail_en, skin) in zip(
        (104, 260, 416, 572, 728, 912), columns, strict=True
    ):
        label(draw, (x + 72, 103), title, english, 17, True, anchor="mt")
        label(draw, (x + 72, 123), detail, detail_en, 13, color=muted, anchor="mt")
        faces = list(preview_faces(skin))
        for y, yaw, _, _ in views:
            card(sheet, x, y, faces, yaw)

    for y, _, title, english in views:
        label(draw, (30, y + 104), title, english, 15, color=muted, anchor="lm")
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(PREVIEW)


def main():
    skins = [sample[-1]() for sample in SAMPLES]
    OUT.mkdir(parents=True, exist_ok=True)
    for sample, skin in zip(SAMPLES, skins, strict=True):
        PILOT["save_texture"](skin, OUT / f"{sample[0]}.png")
    save_language()
    save_preview(skins)
    print("Generated five county-town civilian skins, language entries and gap_p2.png.")


if __name__ == "__main__":
    main()
