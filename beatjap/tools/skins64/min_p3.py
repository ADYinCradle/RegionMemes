"""Paint the six P3 civilian skins, language fragment, and three-view sheet.

Run from the worktree root: python -I beatjap/tools/skins64/min_p3.py
All color blocks and marks are hand placed. No random input is used.
"""

import json
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "beatjap/src/main/resources/assets/beatjap/textures/entity/civilian"
LANG = ROOT / "_lang_fragment.json"
PREVIEW = ROOT / "_preview/gap_p3.png"

# Isolated mode leaves this directory off sys.path.
PARTS = run_path(str(HERE / "civilian_parts.py"))
PILOT = PARTS["PILOT"]
SIDES = PARTS["BODY_SIDES"]
WALLS = PARTS["WALLS"]
new_skin = PARTS["new_skin"]
paint_head = PARTS["paint_head"]
trousers = PARTS["trousers"]
cloth_shoes = PARTS["cloth_shoes"]

GRAPHITE = ("29292e", "393941", "4b4b52", "606067")
NAVY = ("212b38", "2a3a4b", "364b60", "4e6175")
DARK_FELT = ("282626", "3a3635", "4c4745", "605a55")
WARM_FELT = ("3b302c", "4e4038", "655347", "7b6859")
LEATHER = ("252429", "322f32", "454044", "66594f")
BLUE = ("293c4b", "375463", "486b7e", "628699")
WINE = ("361f29", "512d38", "6b3e48", "8d535d")
JADE = ("1d3532", "294940", "375e51", "4f7766")
LINEN = ("77756d", "929187", "aeab9d", "c8c4b4")
CANVAS = ("4c382c", "71523c", "946e50", "b38a63")
WORK_PANTS = ("363836", "454a46", "575c54", "71756a")


def cloth(skin, colors):
    skin.colors.update(zip("0123", (f"#{color}" for color in colors), strict=True))


def face(skin, rows):
    skin.paint("head", "front", rows)


def bare_arm(skin, hand, sleeve=None):
    inner = "left" if hand == "right" else "right"
    arm = f"{hand}_arm"
    skin.panel(arm, {
        "front": "LLlS LLlS LLlS LLlS LLlS LllS LllS LllS LllS LllS llSS llSS",
        "back": "LllS LllS LllS LllS LllS LllS LllS lllS lllS lllS lllS llSS",
        hand: "LLlS LLlS LLlS LLlS LLlS LLlS LllS LllS LllS LllS LllS lllS",
        inner: "lllS lllS lllS lllS llSS llSS llSS llSS llSS llSS llSS lSSS",
        "top": "LLlS LLLS LLLS LLlS",
        "bottom": "llSS lllS lllS SSSS",
    })
    if sleeve:
        lit, shaded = sleeve
        skin.paint(arm, "top", "3332 3332 3322 3222")
        for side, rows in {"front": lit, "back": shaded, hand: lit, inner: shaded}.items():
            skin.paint(arm, side, rows)
            sleeve_rows = rows.split()
            skin.paint(f"{hand}_sleeve", side, sleeve_rows[-1], (0, len(sleeve_rows) - 1))


def town_hat(skin, felt, band):
    PARTS["felt_hat"](skin, felt)
    skin.colors.update(PILOT["palette"]("uv", band))
    for side, row in {
        "front": "vvvuuuuu", "right": "vvvvvvuu",
        "left": "vuuuuuuu", "back": "vvuuuuuu",
    }.items():
        # Preserve the face's brow row under the single raised brim.
        skin.paint("head", side, row, (0, 1))
        skin.clear("hat", side, (0, 3, 8, 4))
    skin.paint("head", "top", """
        23333221 33333322 33322222 33211221
        33212221 33222211 32222111 22221111
    """)


def suit(skin, fabric, tie, *, double_breasted):
    trousers(skin, fabric)
    cloth(skin, fabric)
    skin.colors.update(PILOT["palette"]("uvwxyz", f"c6c6bd e0ddcd {tie} 242329 8c8274 b4a692"))
    front = """
        333SS332 33vwwv32 333vw222 332wu222
        33232221 33232221 33222221 32222221
        33222221 32222221 32222211 11111110
    """ if double_breasted else """
        333SS332 33wvww32 33vwv232 332wu222
        332wu221 332w2221 33232221 32222221
        32232221 32232221 32222211 11111110
    """
    lapels = """
        ..3..3.. ..3..2.. .32312.. .32122..
        ..32.... ...3.... ..y..y.. ........
        .11..11. ..y..y.. ........
    """ if double_breasted else """
        ..3..3.. ..3..2.. .32..12. .32..22.
        .z32.21. ...322.. ....2... ....y...
        .11.2.11 ....2... ....x...
    """
    skin.panel("body", PARTS["TORSO"] | {"front": front})
    skin.panel("jacket", {
        "front": lapels,
        "back": ".33332.. ..222... ........ ........ ...1.... ...1.... ...1.... ...1....",
    })
    for hand in SIDES:
        inner = "left" if hand == "right" else "right"
        sleeves = PARTS["SLEEVES"]
        skin.panel(f"{hand}_arm", {
            "front": sleeves["front"], "back": sleeves["back"],
            hand: sleeves["outer"], inner: sleeves["inner"],
            "top": sleeves["top"], "bottom": sleeves["bottom"],
        })
        for side, cuff in {"front": "3221 1110 vuuu", "back": "3221 1110 uuuv",
                           hand: "3321 1110 uvuu", inner: "2221 1110 uuuu"}.items():
            skin.paint(f"{hand}_sleeve", side, cuff, (0, 7))
        skin.paint(f"{hand}_leg", "front", ".3.. .3.. .3.. .3.. .3.. .2.. .2.. .2.. .2..")
    cloth_shoes(skin, LEATHER)


def clerk_gray():
    skin = new_skin(("b9856e", "dba887", "ecc09c", "9f6459"))
    paint_head(skin)
    face(skin, """
        HHHHHHhh HHhHHHhh hLLLLllh iKLLlLKi
        iEKLLEKi iLLLLlli iLLMMllI IiLLLLiI
    """)
    suit(skin, GRAPHITE, "6d4550", double_breasted=False)
    town_hat(skin, DARK_FELT, "292426 3b3232")
    return skin.image


def clerk_navy():
    skin = new_skin(("aa775c", "cb9471", "e2af86", "8f5b4f"))
    paint_head(skin)
    face(skin, """
        HHHHHhhh HHhHHhhh HLLLLllH hILLlKKh
        hEKLLEKh iLLLLlli iLlMMlli IiiLLiiI
    """)
    suit(skin, NAVY, "636c55", double_breasted=True)
    town_hat(skin, WARM_FELT, "3a2d2c 493735")
    return skin.image


BOB = {
    "top": "hHHHhhhh HHHHHhhh HHHHHhHh HHhHHHHh HhHHHHHh HHHHHHhh HHHHHhHh hhhhhhhh",
    "front": """
        HHHHhHHh HHHhHHHH HHLLLLHH hILLLlIh
        hEKLLEKh hLLLLlSh hILLMlIh hhiLLihh
    """,
    "right": "hhhHHHHH hHHHHHHH HHHHHHHH HHHHHhHL hHHHHhIL hhHHHHhi hhhHHHHh hhhhhhhh",
    "left": "HHHHHHhh HHHHHhhh HHHHHhhh IHHHHHhh lIhHHHhh iIhHHHHh hhhhHHHh hhhhhhhh",
    "back": "HHHHHhhh HHHHHHhh hHHHHHHh hhHHHHHh hHHHHHhh hHHHHhhh hhHHhhhh hhhhhhhh",
}
WAVE = {
    "top": "hHHHHhhh HHHHHHhh HHhHHHHh HHHhhHHh HHHHHhHh hHHHHHHh hHHHHHhh hhhhhhhh",
    "front": """
        HHHHhhhH HHHHHhHH HHHLLLHH hHLLLKIh
        hEKLLEKi iLLLLlli hiLMMlIh hIiLLiIh
    """,
    "right": "hhhHHHHH hHHHHHHH HHHHHHHH HHHHHHhH HHHHHhIL hhHHHhIi hhhHHhhh hhhhhhhh",
    "left": "HHHHHHhh HHHHHHhh HHHHHhhh iHHHHHhh lIhHHHhh lIhHHHhh IhHHHHhh iIhhhhhh",
    "back": "HHHHHhhh HHHHHHhh HHHHHHhh hHHHHHhh hhHHHHhh hhhHHhhh hhhhHhhh hhhhhhhh",
}

SKIRT = {
    "front": """
        12222221 12222221 12223221 12223221
        12333221 12332221 22322221 22322211 11111110
    """,
    "back": """
        22222221 22222221 22222221 22322221
        22322221 22322221 23222211 23222211 11111110
    """,
}
VENTS = {
    "right": "2222 2222 2222 2222 2202 2202 20l2 20l1 10l1",
    "left": "2221 2221 2221 2221 2021 2021 2l01 2l01 1l01",
}
SHORT = ("3332 3322 3222 2221", "3322 3221 3221 2211")
CAP = ("3332 2221", "3322 2211")


def qipao(skin, fabric, *, sleeve=None, motif=None):
    """Continue the fitted body into a long hem with two narrow side vents."""
    cloth(skin, fabric)
    skin.panel("body", {
        "top": "33333322 333SS322 333SS322 32222221",
        "front": """
            333SS332 33332232 33322222 33222221
            23222221 23222221 12222221 12222221
            12232221 12232221 22223221 12222221
        """,
        "back": """
            33333322 33333221 33222221 33222221
            23222221 23222221 12222221 12222221
            12223221 22223221 22222221 22222221
        """,
        "right": "3333 3332 3322 3322 3222 2222 2211 2211 2221 3222 3222 2222",
        "left": "3222 3222 3222 3221 2221 2221 2211 2211 2211 2221 2221 2221",
        "bottom": "22222221 22222221 22222221 22222221",
    })
    skin.panel("jacket", {
        "front": """
            ...33... ..2332.. ..103...
            .103.... 103..... 02...... 1.......
        """,
        "right": ".... .... .... .... ...2 ..22 ..1.",
        "back": "..3332.. ..2221..",
    })

    for index, hand in enumerate(SIDES):
        bare_arm(skin, hand, sleeve)
        inner = "left" if hand == "right" else "right"
        leg = f"{hand}_leg"
        skin.panel(leg, {
            "top": "2222 2222 2222 2222",
            inner: "2221 2221 2221 2221 2221 2221 2221 2221 1110",
            hand: VENTS[hand],
        })
        for side, rows in SKIRT.items():
            # The back of the left leg appears first when viewed from behind.
            start = 4 * (index if side == "front" else 1 - index)
            panel = " ".join(row[start:start + 4] for row in rows.split())
            skin.paint(leg, side, panel)
        for side in WALLS:
            skin.paint(leg, side, "llSS LllS lllS", (0, 9))
        # A short raised line follows the vent without adding a trouser seam.
        vent_edge = ".... .... .... .... ..0. ..0. .0.. .0.. .0.."
        if hand == "left":
            vent_edge = " ".join(row[::-1] for row in vent_edge.split())
        skin.paint(f"{hand}_trouser", hand, vent_edge)
    if motif:
        # Two small woven motifs share the dress's darker middle shade.
        skin.paint("body", "front", motif[0], (4, 6))
        skin.paint("left_leg", "front", motif[1], (0, 3))
    cloth_shoes(skin, LEATHER)


def qipao_blue():
    skin = new_skin(("bd8874", "e0aa90", "f0c3a7", "aa6b68"))
    skin.panel("head", PARTS["TIED"] | BOB)
    skin.panel("hat", {
        "right": "........ ....HH.. ...HHH.. ..HHH... ..HH....",
        "left": "........ .HH..... .HHh.... ..Hh.... ..hh....",
        "back": "........ ..HHH... ...HHH.. ....hh..",
    })
    qipao(skin, BLUE, sleeve=SHORT)
    return skin.image


def qipao_red():
    skin = new_skin(("ba8365", "dca680", "edbe98", "a56160"))
    paint_head(skin, tied_hair=True)
    face(skin, """
        HHHHHHhh HHHHhHhh HHHLLlHH HhILllIH
        hEKLLEKh hLLLLlSh hiLMMlih hIiLLiIh
    """)
    PARTS["hair_bun"](skin)
    qipao(skin, WINE, sleeve=CAP, motif=(".1.. 121. ..1.", "..1. .1.. .11. 1..."))
    return skin.image


def qipao_green():
    skin = new_skin(("ac7a61", "ce9b79", "e7b894", "965b59"))
    skin.colors.update(PILOT["palette"]("hH", "292729 3e3433"))
    skin.panel("head", PARTS["TIED"] | WAVE)
    skin.panel("hat", {
        "front": "........ .HHH.... .HH.....",
        "right": "........ ....HHH. ...HHHH. ..HHHH..",
        "back": "........ ....HHH. ...HHH.. ..HHH...",
    })
    qipao(skin, JADE, motif=("1... .1.. 1.1. .1..", ".1.. 1.1. .1.."))
    return skin.image


def puller():
    skin = new_skin(("9f6950", "be8760", "d6a277", "844e44"))
    paint_head(skin)
    face(skin, """
        hHHHhHHh HHHhHHHH hLLLLllh iKKLlKIh
        iEKLLEKi iLLLLlli iLLLMllI IiLLLLiI
    """)
    trousers(skin, WORK_PANTS)
    PARTS["rolled_cuffs"](skin, WORK_PANTS)
    cloth_shoes(skin)

    cloth(skin, LINEN)
    skin.panel("body", PARTS["TORSO"] | {
        "front": "333SS332 333SS332 33322322 33222222 33222221 33222221 "
                 "32222221 32222221 32222221 32222221 32222211 11111110",
    })
    for hand in SIDES:
        bare_arm(skin, hand, ("3332 3332 3322 2232 1110", "3332 3322 3222 2221 1110"))

    cloth(skin, CANVAS)
    skin.panel("jacket", {
        "front": """
            33....21 33....21 32....21 322..221
            332..221 332..221 3322.221 3322.221
            3222.221 3212.211 3222.211 111..110
        """,
        "back": """
            33....21 33222221 33322221 33322221
            33322221 33222221 33222221 33222221
            33222221 32222221 32222211 11111110
        """,
        "right": ".33. .33. ..22 ...2 2..2 2222 2322 2332 2322 2322 2221 1100",
        "left": ".22. .22. 22.. 2... 2..2 2221 2221 2221 2221 2211 2211 1100",
    })
    skin.colors.update(PILOT["palette"]("uvwxy", "342924 827b6b b2a997 c5bcaa d6cdbb"))
    # The stamped 27 is a fictional number, legible in a 7×5 field.
    skin.paint("jacket", "back", "uuu.uuu ..u...u uuu..u. u....u. uuu..u.", (0, 4))
    skin.paint("jacket", "front", ".yyx. .yxx. .yxx. .xww. ..wv. ..v..")
    skin.paint("jacket", "top", ".yyx.... .yyx.... .yxx.... .yxx....")
    skin.paint("jacket", "back", "....wxy. .....wx. ......v.")
    return skin.image


SAMPLES = (
    ("p3_clerk_gray", "洋行职员", "Trading House Clerk", "深灰西装", "Charcoal suit", clerk_gray),
    ("p3_clerk_navy", "洋行职员", "Trading House Clerk", "藏青西装", "Navy suit", clerk_navy),
    ("p3_qipao_blue", "旗袍女士", "Woman in Qipao", "素蓝旗袍", "Plain blue", qipao_blue),
    ("p3_qipao_red", "旗袍女士", "Woman in Qipao", "暗红旗袍", "Deep red", qipao_red),
    ("p3_qipao_green", "旗袍女士", "Woman in Qipao", "墨绿旗袍", "Dark green", qipao_green),
    ("p3_rickshaw_puller", "黄包车夫", "Rickshaw Puller", "背印 27 号", "No. 27 vest", puller),
)


def save_language():
    fragment = json.loads(LANG.read_text(encoding="utf-8-sig")) if LANG.exists() else {}
    for locale, index in (("zh_cn", 1), ("en_us", 2)):
        entries = fragment.setdefault(locale, {})
        for sample in SAMPLES:
            entries[f"entity.beatjap.{sample[0]}"] = sample[index]
    LANG.write_text(json.dumps(fragment, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def preview_faces(image):
    # Fixed wide-arm player pose, with a half-texel offset on every outer face.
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
    sheet = Image.new("RGB", (1218, 811), PILOT["PAPER"])
    draw = ImageDraw.Draw(sheet)
    label, card = PILOT["label"], PILOT["player_card"]
    muted, rule = PILOT["MUTED"], PILOT["RULE"]
    label(draw, (28, 23), "都市职员、旗袍与车夫", "City clerks, qipao and a rickshaw puller", 31, True)
    label(draw, (30, 66), "P3  /  64×64 人形皮肤", "P3  /  64×64 humanoid skins", 15, color=muted)
    draw.line((29, 92, 1189, 92), fill=rule)
    draw.line((1034, 105, 1034, 785), fill=rule)

    with Image.open(OUT / "north_farmer_a.png") as farmer:
        reference = farmer.convert("RGBA")
    columns = [(96 + i * 156, *sample[1:5], skin) for i, (sample, skin) in
               enumerate(zip(SAMPLES, skins, strict=True))]
    columns.append((1048, "华北农民", "North China farmer", "P1 画风对照", "P1 reference", reference))
    views = ((137, 0, "正面", "Front"), (357, 180, "背面", "Back"), (577, 45, "斜 45°", "45°"))

    for x, title, title_en, detail, detail_en, skin in columns:
        label(draw, (x + 72, 102), title, title_en, 16, True, anchor="mt")
        label(draw, (x + 72, 121), detail, detail_en, 13, color=muted, anchor="mt")
        faces = list(preview_faces(skin))
        for y, yaw, _, _ in views:
            card(sheet, x, y, faces, yaw)
    for y, _, title, title_en in views:
        label(draw, (29, y + 103), title, title_en, 15, color=muted, anchor="lm")

    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(PREVIEW)


def main():
    skins = [sample[-1]() for sample in SAMPLES]
    OUT.mkdir(parents=True, exist_ok=True)
    for sample, skin in zip(SAMPLES, skins, strict=True):
        PILOT["save_texture"](skin, OUT / f"{sample[0]}.png")
    save_language()
    save_preview(skins)
    print("Generated six P3 skins, their language entries, and gap_p3.png.")


if __name__ == "__main__":
    main()
