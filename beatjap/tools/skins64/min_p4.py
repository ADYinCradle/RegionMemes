"""Paint the six P4 civilian skins. Run with python -I from the worktree root."""

import json
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CIVILIANS = ROOT / "beatjap/src/main/resources/assets/beatjap/textures/entity/civilian"
LANG = ROOT / "_lang_fragment.json"
PREVIEW = ROOT / "_preview/gap_p4.png"

# Isolated Python does not add this directory to sys.path.
PARTS = run_path(str(HERE / "civilian_parts.py"))
PILOT = PARTS["PILOT"]
new_skin = PARTS["new_skin"]
paint_head = PARTS["paint_head"]
hair_bun = PARTS["hair_bun"]
short_jacket = PARTS["short_jacket"]
cross_collar_gown = PARTS["cross_collar_gown"]
trousers = PARTS["trousers"]
rolled_cuffs = PARTS["rolled_cuffs"]
cloth_shoes = PARTS["cloth_shoes"]
mending_patch = PARTS["mending_patch"]

DRY_BLUE = ("343c44", "47535c", "5c6a72", "73848b")
SOOT_BLUE = ("32373e", "424c56", "535f6a", "69737b")
KERCHIEF = ("424748", "575e5f", "717b7b", "889594")
FADED_CLAY = ("463c36", "605047", "78665a", "917e70")
DRAB = ("3c3b35", "514f45", "676253", "7c7565")
DUSTY_FLAX = ("4c4841", "625b50", "776e5f", "958877")
PEBBLE = ("3c4140", "535755", "676b68", "7e827c")
VILLAGE_BLUE = ("34434b", "465c68", "5d7581", "809698")
WALNUT = ("3f382f", "564a3d", "71604c", "8c765b")
BIB_RUSSET = ("593e3a", "794c44", "955d50", "af7461")


def cloth_ramp(skin, cloth):
    skin.colors.update(PILOT["palette"]("0123", " ".join(cloth)))


def head(skin, front, *, tied=False, sides=None):
    paint_head(skin, tied_hair=tied)
    skin.panel("head", {"front": front} | (sides or {}))


def short_sleeves(skin, cloth, *, length):
    """Keep the shared jacket shoulders and raise the cuffs to the upper arm."""
    cloth_ramp(skin, cloth)
    for hand in PARTS["BODY_SIDES"]:
        inside = "left" if hand == "right" else "right"
        sleeve = f"{hand}_sleeve"
        for face, cuff, forearm in (
            ("front", "3322 1101", "LLll LLLl LLlS LLlS LllS lllS llSS"),
            ("back", "3221 1110", "llSS lllS lllS llSS llSS llSS lSSS"),
            (hand, "3332 1100", "LLlS LLlS LllS LllS LLlS lllS llSS"),
            (inside, "2221 1100", "llSS llSS llSS llSS llSS lSSS lSSS"),
        ):
            skin.clear(sleeve, face, (0, length, 4, 12))
            skin.paint(sleeve, face, cuff, (0, length - 2))
            skin.paint(f"{hand}_arm", face, " ".join(forearm.split()[-(12 - length):]),
                       (0, length))


def short_trousers(skin, cloth, *, length):
    trousers(skin, cloth)
    # Keep fabric above the knee, with each leg's hem continuous around the cube.
    for hand in PARTS["BODY_SIDES"]:
        inside = "left" if hand == "right" else "right"
        leg = f"{hand}_leg"
        for face, cuff, shin in (
            ("front", "3322 1101", "LLlS LLlS LllS LllS LLlS LllS lllS"),
            ("back", "3222 1110", "lllS llSS llSS llSS llSS llSS lSSS"),
            (hand, "3322 1100", "LLlS LLlS LllS LllS LLlS LllS llSS"),
            (inside, "2221 1100", "llSS llSS llSS llSS llSS llSS lSSS"),
        ):
            skin.paint(f"{hand}_trouser", face, cuff, (0, length - 2))
            skin.paint(leg, face, " ".join(shin.split()[-(12 - length):]), (0, length))
        skin.paint(leg, "bottom", "llSS lllS llSS SSSS")


def dust(skin, knee):
    """Hand-place a few areas of travel dust on the cuff, knee and jacket hem."""
    skin.colors.update(PILOT["palette"]("de", "817667 9a8a76"))
    skin.paint(f"{knee}_leg", "front", ".d.. ded. dd..", (0, 5))
    skin.paint("right_leg", "back", "dd.. .d..", (0, 8))
    skin.paint("left_arm", "left", "..d. .dd.", (0, 6))
    skin.paint("body", "front", "....dd.. .....d..", (0, 9))


BUNDLE = """
    .....Qr.
    ..uvvQr.
    .uUUvvRu
    uUUuRuvu
    UUUuRuvv
    UUuuvrvv
    rPQQRQQr
    rUuQRhvv
    vuuvrvvv
    .vuvrhvv
    ..vvvh..
"""
SMALL_BUNDLE = """
    .....Qr.
    ......r.
    ...uUvQ.
    .uUUuRrv
    vUUuRuvv
    UUuuvrvv
    rPQQRQQr
    rUuQRvvv
    .vuvrvh.
    ..vvvh..
"""


def grass_rope_bundle(skin, wrap, *, small=False):
    """Paint a slung cloth bundle and grass rope in the outer torso layer."""
    skin.colors.update(PILOT["palette"]("hvuU", wrap))
    skin.colors.update(PILOT["palette"]("PrRQ", "524532 796646 9b8259 c3aa77"))
    # A shadow on the base layer hugs the protruding bundle at its lower edge.
    skin.colors["z"] = skin.colors["0"]
    if small:
        skin.paint("body", "back", "..zzzzz. ...zzz..", (0, 8))
    else:
        skin.paint("body", "back", ".zzzzzz. ..zzzz..", (0, 9))
    skin.paint("jacket", "front", """
        .Qr..... .rR..... ..Qr.... ..rR.... ...Qr...
        ....Qr.. ....rR.. .....Qr. ......Qr .......r
    """)
    skin.paint("jacket", "top", ".rQ..... .rQ..... .rQ..... .rQ.....")
    skin.paint("jacket", "left", "...r ..Qr rQR. rr..", (0, 6))
    skin.paint("jacket", "back", SMALL_BUNDLE if small else BUNDLE)


def refugee_man():
    skin = new_skin(("a77861", "c39375", "d5a987", "9d6d5c"))
    head(skin, """
        HHHHhhhh HHHHhHhh HLLLllhh iHbLlKhi
        iEKLLEKi iLLLLlSi iLlMMlSi IiLLLLiI
    """)
    skin.paint("hat", "front", ".HHH.... .HH.....")
    trousers(skin, DRAB)
    short_jacket(skin, DRY_BLUE)
    dust(skin, "right")
    mending_patch(skin, "right_arm", "front", (1, 5), SOOT_BLUE)
    cloth_shoes(skin)
    grass_rope_bundle(skin, "514537 776650 93816a af9c81")
    return skin.image


def refugee_woman():
    skin = new_skin(("ae7e68", "c3947b", "dfb193", "a47769"))
    head(skin, """
        HHHHHHHh HHHHhhhH HHLLLlhH HLbLlbhh
        hEKLLEKh hLLLLlSh hiLMMlSh hIiLLiIh
    """, tied=True)
    # A folded kerchief crosses the forehead and ties clear of the bundle.
    cloth_ramp(skin, KERCHIEF)
    skin.panel("hat", {
        "front": ".333332. 33322221 32....11 2......1 1.......",
        "right": "23333333 23333333 22333221 22221111 1121.... .111....",
        "left": "22222221 22222221 22211111 11...111 1.......",
        "back": "23333221 33322221 33222221 32223321 .223222. ..22111. ....21..",
        "top": """
            23333322 33333322 33333222 33332222
            33332222 33232221 33222221 32222221
        """,
    })
    trousers(skin, SOOT_BLUE)
    cross_collar_gown(skin, FADED_CLAY)
    dust(skin, "left")
    cloth_shoes(skin)
    grass_rope_bundle(skin, "41463e 616658 818375 a4a091", small=True)
    return skin.image


def refugee_elder():
    skin = new_skin(("a6826d", "bd977e", "d5ae91", "9c7567"))
    skin.colors.update(PILOT["palette"]("gGy", "484846 6d6a62 929084"))
    head(skin, """
        GyyGGGGg GGyyGGgg GLLLLllg yGGllGGg
        gEKLLEKg iLLLLlSi iGGLGGSi gyGGGggi
    """, sides={
        "right": "gggGGGyy ggGGGGyy ggGGyyyy gGGGyyGL ggGGyGIL ggGGyGSi ggGGGGgi gggGGGgg",
        "left": "ggggGGGy gggGGGyy ggGGGyyy lgGGGyGG lIggGyGG iSgGGGGg iggGGGgg gggGGggg",
        "back": "GyyGGGGg GGyyGGgg GGGyGGgg GGyyGGgg gGGGGGgg gGGGGggg gggGGggg gggggggg",
        "top": "gggGGGGg gGGyyGGg GGGyyGGg GGGyGGGg GGGyGGgg GGyyGGgg GGGGGggg GGGGGggg",
        "bottom": "giilligg giilligg gggGGggg gggggggg gggggggg gggggggg gggggggg gggggggg",
    })
    skin.paint("hat", "front", ".yy..... ..GG....")
    trousers(skin, PEBBLE)
    cross_collar_gown(skin, DUSTY_FLAX, extend_hem=False)
    dust(skin, "right")
    mending_patch(skin, "left_leg", "left", (0, 4), DRAB)
    cloth_shoes(skin)
    grass_rope_bundle(skin, "493a31 685446 816f5b a28a71")
    return skin.image


def refugee_child():
    skin = new_skin(("b0846c", "c99c80", "deb497", "a17769"))
    head(skin, """
        HHHHHHhh HHHHHHhh hHHHHLlh hHHLlLli
        iEKLLEKi iLLLLlli iLLMMLSi IiLLLLiI
    """)
    skin.paint("hat", "front", ".HHHH... .HHHh... ..Hh....")
    trousers(skin, DUSTY_FLAX)
    short_jacket(skin, PEBBLE)
    short_sleeves(skin, PEBBLE, length=8)
    rolled_cuffs(skin, DUSTY_FLAX)
    dust(skin, "left")
    cloth_shoes(skin)
    grass_rope_bundle(skin, "58483b 796653 95816a ab987e", small=True)
    return skin.image


def village_boy():
    skin = new_skin(("be8968", "dda780", "efbf93", "a86f5b"))
    head(skin, """
        HHHHHhhh HHhHhhhh HLLLLLlh iLbLlLLh
        iEKLLEKi iLLLLlli iLLMMLli IiLLLLiI
    """)
    skin.paint("hat", "front", "..HHH... .HHh.... .Hh.....")
    short_trousers(skin, WALNUT, length=7)
    short_jacket(skin, VILLAGE_BLUE)
    short_sleeves(skin, VILLAGE_BLUE, length=5)
    mending_patch(skin, "left_leg", "front", (1, 2), DUSTY_FLAX)
    return skin.image


def summer_bib(skin, cloth):
    """Paint a cloth dudou over the torso with neck straps and a tied back."""
    cloth_ramp(skin, cloth)
    skin.colors.update(PILOT["palette"]("cCaA", " ".join(WALNUT)))
    skin.panel("body", {
        "front": """
            LLLllSSS LLLLLllS LLLLLllS LLLLLllS LLLLLllS LLLLLllS
            LLLLLllS LLLLLllS LLLLlllS lLLLLllS AAaaaaaC aCCCCCCc
        """,
        "back": """
            LLLlllSS LLLLlllS LLLLlllS LLLLlllS LLLLlllS LLLLlllS
            LLLLlllS lLLLlllS lLLLlllS lLLllllS AaaaaaCC CCCCCCCc
        """,
        "right": "LLll LLll LLll LLll LLll LLll LLll LLll llll lllS AAaa CCCc",
        "left": "llSS llSS llSS llSS llSS llSS llSS llSS llSS llSS aaaC CCCc",
        "top": "LLLLlllS LLLLLllS LLLLLllS LLLLlllS",
        "bottom": "CCCCCCCc CCCCCCCc CaCCCCCc CCCCCCcc",
    })
    skin.panel("jacket", {
        "front": """
            ..3..1.. ..32.1.. ...33... ..3332.. .333221. .332221.
            33322211 .332221. ..3221.. ...21...
        """,
        "back": "..2..3.. ...23... ...32... ....1...",
        "top": "..3..2.. ..3..2.. ..3..2.. ..3..2..",
    })
    skin.paint("jacket", "right", "2222", (0, 7))
    skin.paint("jacket", "left", "2111", (0, 7))
    skin.paint("jacket", "back", "22233111 ...321.. ..21.1..", (0, 7))
    for hand in PARTS["BODY_SIDES"]:
        inside = "left" if hand == "right" else "right"
        skin.panel(f"{hand}_arm", {
            "front": "LLLl LLLl LLLl LLlS LLlS LLlS LllS LllS LllS LLlS lllS llSS",
            "back": "lllS lllS lllS llSS llSS llSS llSS llSS llSS llSS llSS lSSS",
            hand: "LLlS LLlS LLlS LllS LllS LllS LllS LllS LLlS LllS lllS llSS",
            inside: "llSS llSS llSS llSS llSS llSS llSS llSS llSS llSS lSSS lSSS",
            "top": "LLLl LLLl LLLl LLll",
            "bottom": "llSS lllS lllS SSSS",
        })


def village_girl():
    skin = new_skin(("bd876b", "e0aa87", "f0c19d", "af776a"))
    head(skin, """
        HHHHhHHH HHHHhHHh HHHLllHH HHbLlbhH
        hEKLLEKh hLLLLllh hiLMMLih hIiLLiIh
    """, tied=True)
    hair_bun(skin)
    skin.colors.update(PILOT["palette"]("gG", "744e48 9b7063"))
    skin.panel("hat", {
        "front": """
            ........ .HH..H.. HH....H. H......h
            H......h h......h g......g h......h
        """,
        "right": ".....H.. .....H.. ....HH.. ....HHH. ...HHHh. ...HHhh. ....gG.. ....hh..",
        "left": "..H..... ..H..... ..HH.... .HHH.... .hHHH... .hhhH... ..Gg.... ..hh....",
    })
    short_trousers(skin, WALNUT, length=6)
    summer_bib(skin, BIB_RUSSET)
    return skin.image


SAMPLES = (
    ("p4_refugee_man", "难民（男）", "Refugee (Man)", refugee_man, 1),
    ("p4_refugee_woman", "难民（女）", "Refugee (Woman)", refugee_woman, 1),
    ("p4_refugee_elder", "难民（老人）", "Refugee (Elder)", refugee_elder, 1),
    ("p4_refugee_child", "难民（孩童）", "Refugee (Child)", refugee_child, 0.83),
    ("p4_village_boy", "村童（男）", "Village Boy", village_boy, 0.80),
    ("p4_village_girl", "村童（女）", "Village Girl", village_girl, 0.75),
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


def preview_faces(skin):
    # Java player boxes, with a uniform 0.5-unit shell offset for this sheet.
    boxes = (
        ("head", "hat", (-4, 24, -4), (8, 8, 8)),
        ("body", "jacket", (-4, 12, -2), (8, 12, 4)),
        ("right_arm", "right_sleeve", (-8, 12, -2), (4, 12, 4)),
        ("left_arm", "left_sleeve", (4, 12, -2), (4, 12, 4)),
        ("right_leg", "right_trouser", (-4, 0, -2), (4, 12, 4)),
        ("left_leg", "left_trouser", (0, 0, -2), (4, 12, 4)),
    )
    uv = PILOT["skin_uv"](4)
    for base, layer, origin, dimensions in boxes:
        yield from PILOT["cube_faces"](origin, dimensions, skin, uv[base])
        yield from PILOT["cube_faces"](origin, dimensions, skin, uv[layer], inflate=0.5)


def save_preview(skins):
    label = PILOT["label"]
    muted, rule = PILOT["MUTED"], PILOT["RULE"]
    sheet = Image.new("RGB", (1218, 812), PILOT["PAPER"])
    draw = ImageDraw.Draw(sheet)
    label(draw, (28, 22), "難民與村童", "Refugees and village children", 32, True)
    label(draw, (30, 62), "64×64 人形皮膚", "64×64 humanoid skins", 15, color=muted)

    with Image.open(CIVILIANS / "north_farmer_a.png") as farmer:
        reference = farmer.convert("RGBA")
    columns = (77, 231, 385, 539, 700, 854, 1029)
    for x0, x1, cn, en in (
        (77, 683, "難民", "Refugees"),
        (700, 998, "村童", "Village children"),
        (1029, 1173, "P1 對照", "P1 reference"),
    ):
        label(draw, (x0, 87), cn, en, 14, True, color=muted)
        draw.line((x0, 108, x1 - 1, 108), fill=rule)
    views = (
        (130, 0, 0, "正面", "Front"),
        (350, 180, 0, "背面", "Back"),
        (570, 45, 13, "45°", "45°"),
    )
    captions = [(cn.replace("难", "難"), en, scale) for _, cn, en, _, scale in SAMPLES]
    captions.append(("華北農民", "North China Farmer", 1))
    for x, (cn, en, scale), skin in zip(columns, captions, [*skins, reference], strict=True):
        label(draw, (x + 72, 116), cn, en, 13, True, anchor="mm")
        faces = list(preview_faces(skin))
        for row, yaw, pitch, _, _ in views:
            card_top = row + 4
            shade = PILOT["GEAR_BG"] if x == columns[-1] else PILOT["CARD"]
            draw.rounded_rectangle((x, card_top, x + 143, card_top + 208), radius=8, fill=shade)
            radius = 42 * scale
            shadow = "#d2d8cb" if x == columns[-1] else PILOT["SHADOW"]
            draw.ellipse((x + 72 - radius, card_top + 190, x + 72 + radius, card_top + 198),
                         fill=shadow)
            camera = PILOT["Camera"](yaw, pitch, 5.45 * scale, (72, 193))
            figure = PILOT["render"](faces, (144, 209), camera)
            sheet.paste(figure, (x, card_top), figure)
    for row, _, _, cn, en in views:
        label(draw, (28, row + 107), cn, en, 13, color=muted, anchor="lm")
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(PREVIEW)


def main():
    skins = [draw_skin() for _, _, _, draw_skin, _ in SAMPLES]
    for sample, skin in zip(SAMPLES, skins, strict=True):
        PILOT["save_texture"](skin, CIVILIANS / f"{sample[0]}.png")
    save_language()
    save_preview(skins)
    print("Generated six P4 skins, language entries and gap_p4.png.")


if __name__ == "__main__":
    main()
