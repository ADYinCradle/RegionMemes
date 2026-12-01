"""Paint the P6 gentry, Jiangnan farmers, artisans and medical workers.

Run from the worktree root: python -I beatjap/tools/skins64/min_p6.py
"""

import json
from dataclasses import dataclass
from pathlib import Path
from runpy import run_path
from typing import Callable

from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ASSETS = ROOT / "beatjap/src/main/resources/assets/beatjap"
OUT = ASSETS / "textures/entity/civilian"
PREVIEW = ROOT / "_preview/gap_p6.png"
LANG = ROOT / "_lang_fragment.json"

# Isolated Python keeps neighboring scripts off sys.path.
PARTS = run_path(str(HERE / "civilian_parts.py"))
PILOT = PARTS["PILOT"]
Skin = PILOT["Skin"]
WALLS = PARTS["WALLS"]
HANDS = PARTS["BODY_SIDES"]
new_skin = PARTS["new_skin"]
paint_head = PARTS["paint_head"]
trousers = PARTS["trousers"]
short_jacket = PARTS["short_jacket"]
cross_collar_gown = PARTS["cross_collar_gown"]
rolled_cuffs = PARTS["rolled_cuffs"]
cloth_shoes = PARTS["cloth_shoes"]
apron = PARTS["apron"]
towel_headwrap = PARTS["towel_headwrap"]
hair_bun = PARTS["hair_bun"]

CHARCOAL = PARTS["CHARCOAL"]
STONE = PARTS["STONE"]
NAVY_SILK = ("252b37", "323f50", "475970", "61768e")
NAVY_GOWN = ("29323d", "3b4856", "4c5e6e", "647988")
BROWN_SILK = ("362a29", "4d3833", "654a40", "845f4e")
BROWN_GOWN = ("3c3331", "53453f", "69574b", "847062")
INK_CAP = ("202329", "2e313a", "404450", "545863")
RIVER_CLOTH = ("354348", "455b60", "5d7476", "799096")
WET_EARTH = ("3d3a34", "504b40", "6b6353", "857967")
SLATE_BLUE = ("39434f", "4b5e73", "657b91", "8496a6")
FLAX = ("5b5042", "766751", "908068", "ab997c")
RUSSET = ("423231", "654743", "815d53", "9f7566")
FORGE_LEATHER = ("2c2827", "463a34", "5c4c41", "756052")
SMOKE_LINEN = ("4c4a45", "64605a", "817c72", "9c968b")
JOINER_CLOTH = ("3e4446", "505e60", "677676", "829090")
OCHRE_CANVAS = ("5a4937", "786044", "9a7b53", "b69b6f")
HERBAL_GOWN = ("303837", "43524e", "586b60", "748475")
IVORY_COAT = ("979b92", "b8bbb0", "d2d3c5", "ebe9d9")
NURSE_BLUE = ("4b5d6e", "65798a", "8497a7", "a5b4bd")
WHITE_LINEN = ("a2adb0", "c3cdcb", "dbe3de", "f0f1e7")

EQUIPMENT = {
    "p6_jiangnan_farmer": ["douli_hat"],
    "p6_jiangnan_farmwoman": ["douli_hat"],
}


def colors(skin, keys, values):
    skin.colors.update(zip(keys, (f"#{color}" for color in values), strict=True))


def face(skin, front, *, tied=False, hair=None):
    if hair is not None:
        colors(skin, "hH", hair)
    paint_head(skin, tied_hair=tied)
    skin.paint("head", "front", front)


def long_hem(skin, cloth, length, *, open_front=False):
    """Continue a robe or dress across the thighs on all four leg faces."""
    colors(skin, "0123", cloth)
    for hand, front, back, side, inner in (
        ("right", "3332 3322 3322 3232 3222 3222 3221 3221",
         "3222 3222 3222 3222 3222 3221 3221 2221",
         "3323 3322 3322 3322 3222 3222 3221 3221", "2222"),
        ("left", "2221 2221 2221 2221 2221 2221 2221 2211",
         "3332 3322 3322 3322 3222 3222 3222 3221",
         "2212 2211 2211 2211 2111 2111 2111 2110", "2221"),
    ):
        front = front.split()[:length - 1] + ["2211" if hand == "right" else "2110"]
        if open_front:
            front = [row[:3] + "." if hand == "right" else "." + row[1:] for row in front]
        other = "left" if hand == "right" else "right"
        skin.panel(f"{hand}_leg", {
            "front": " ".join(front),
            "back": " ".join(back.split()[:length - 1] + ["2110"]),
            hand: " ".join(side.split()[:length - 1] + ["2110"]),
            other: " ".join([inner] * (length - 1) + ["2110"]),
        })


def silk_magua(skin, silk, gown):
    """Layer a short, center-fastening silk jacket over a full changshan."""
    trousers(skin, CHARCOAL)
    cross_collar_gown(skin, silk, extend_hem=False)
    skin.clear("jacket", "front", (0, 0, 8, 12))
    skin.paint("body", "front", """
        333SS332 33301232 33201222 33201221
        32201221 32201221 32201221 32201221
        22201211
    """)
    skin.panel("jacket", {
        "front": """
            ..3..3.. ..32.2.. ...01... ..231... ...01...
            ..231... ...01... ..221... 22201110
        """,
        "back": ".33322.. ...22...",
    })
    for side, rows in {"right": "3322 1100", "left": "2221 1000",
                       "back": "33222221 11111110"}.items():
        skin.paint("jacket", side, rows, (0, 7))
    long_hem(skin, gown, 8)
    skin.panel("body", {"bottom": "32222221 32222221 32222221 32222221"})
    for side, rows in {
        "front": "33322221 33222221 33222221", "back": "32222221 32222221 32222221",
        "right": "3322 3322 3322", "left": "2221 2221 2211",
    }.items():
        skin.paint("body", side, rows, (0, 9))
    for hand in HANDS:
        skin.paint(f"{hand}_sleeve", "front", "3221 2110", (0, 8))
    cloth_shoes(skin)


def melon_cap(skin, cloth, knot):
    """Draw the cap's fabric panels, narrow band and small crown button."""
    colors(skin, "0123", cloth)
    colors(skin, "aA", knot)
    skin.panel("hat", {
        "top": """
            .222221. 23332221 33332221 332Aa221
            332aa211 32222211 32221110 .221110.
        """,
        "front": ".233321. 23332221 21111110",
        "right": ".233332. 23333222 21111111",
        "left": ".222221. 22222211 11111110",
        "back": ".233221. 23322221 21111110",
    })


def navy_elder():
    skin = new_skin(("bb8c76", "dbab91", "ebc2a7", "a57366"))
    colors(skin, "gG", ("6e6763", "a29b8e"))
    face(skin, """
        HHhhhHHH HHHHHHHH GLLLLllg GLgLLgli
        gEKLlKEg iLLLllli iLlMMlli iilGgiiI
    """, hair=("4c4a49", "74726e"))
    silk_magua(skin, NAVY_SILK, NAVY_GOWN)
    melon_cap(skin, INK_CAP, ("673934", "a46658"))
    return skin


def brown_elder():
    skin = new_skin(("ae7c65", "cf9e7a", "e5b892", "9d695c"))
    colors(skin, "gG", ("62524b", "988478"))
    face(skin, """
        hHHHhhHH HHhHHHHH hLLLLllG iGgLLgGi
        iEKLlKEi iLLLllli iLGggGii IiilliiI
    """, hair=("3a3434", "61514b"))
    silk_magua(skin, BROWN_SILK, BROWN_GOWN)
    melon_cap(skin, ("252222", "342c2c", "493b39", "65504a"), ("6c4d36", "aa8151"))
    return skin


def chin_cord(skin, cord):
    colors(skin, "fF", cord)
    skin.paint("hat", "front", "f......f F......f .F....f. ..F..f.. ...Ff...", (0, 3))
    skin.paint("hat", "right", ".....F.. ......F. .......F", (0, 1))
    skin.paint("hat", "left", "..f..... .f...... f.......", (0, 1))


def straw_sandals(skin):
    colors(skin, "0123", ("524638", "756044", "93774f", "b69863"))
    for hand in HANDS:
        skin.panel(f"{hand}_leg", {
            "bottom": "3322 3222 2221 2211",
        })
        for side, rows in {"front": "3ll2 LllS 3322", "back": "llll 2221 2211",
                           hand: "2ll3 22lS 3322",
                           ("left" if hand == "right" else "right"): "2ll2 2ll1 2211"}.items():
            skin.paint(f"{hand}_leg", side, rows, (0, 9))


def river_farmer():
    skin = new_skin(("a97254", "c9936c", "dfa77b", "905a49"))
    face(skin, """
        hHHHHHhh hHHHhHHh HLLLlHhh iHKLlhHi
        iEKLlKEi iLLLLlli iLlMllli IiiLLiiI
    """, hair=("282524", "443931"))
    trousers(skin, WET_EARTH)
    short_jacket(skin, RIVER_CLOTH)
    rolled_cuffs(skin, WET_EARTH)
    straw_sandals(skin)
    PARTS["mending_patch"](skin, "right_leg", "front", (0, 3), FLAX)
    chin_cord(skin, ("69503b", "947454"))
    return skin


def river_farmwoman():
    skin = new_skin(("b78066", "d7a081", "eab590", "a96c61"))
    colors(skin, "g", ("574139",))
    face(skin, """
        HHHHHhhh HHHHHHhh HHLLLlHh hHgLLgHi
        hEKLlKEh hiLLLLlh hiLMMlih iIiLLiIi
    """, tied=True, hair=("292932", "443c42"))
    trousers(skin, CHARCOAL)
    cross_collar_gown(skin, SLATE_BLUE, extend_hem=False)
    apron(skin, FLAX, length=3)
    rolled_cuffs(skin, CHARCOAL)
    cloth_shoes(skin)
    hair_bun(skin)
    chin_cord(skin, ("5c493a", "846b54"))
    return skin


def short_sleeves(skin, cloth, hem):
    colors(skin, "0123", cloth)
    lit = "LllS LLlS LLlS LllS LlSS LllS lllS".split()
    shade = "lllS lllS llSS llSS llSS lllS llSS".split()
    for hand in HANDS:
        cuff = f"{hand}_sleeve"
        for side in WALLS:
            skin.clear(cuff, side, (0, hem, 4, 12))
            in_light = side in ("front", "right")
            forearm = lit if in_light else shade
            skin.paint(f"{hand}_arm", side, " ".join(forearm[hem - 5:]), (0, hem))
            skin.paint(cuff, side, "3310" if in_light else "2210", (0, hem - 1))


def forge_apron(skin):
    apron(skin, FORGE_LEATHER, length=7)
    skin.panel("jacket", {
        "front": """
            .3....2. .3....2. .3....2. .332221.
            .332221. .322221. .322111. 33322322
        """,
        "top": ".3....2. .3....2. .3....2. .3....2.",
        "back": """
            .2....3. .2....3. ..2..3.. ..2..3..
            ...23... ...32... ..21.2.. 22233222
        """,
    })
    skin.paint("jacket", "front", "..11.... ..12....", (0, 9))


def blacksmith():
    skin = new_skin(("a57155", "c08b65", "d8a274", "894e42"))
    colors(skin, "g", ("574139",))
    face(skin, """
        hhhhHHHH HHHhhHHH hLLLLllh hHhLLhHh
        hEKLlKEh iLLLllli iggMMgii iiIiiIii
    """)
    trousers(skin, CHARCOAL)
    short_jacket(skin, RUSSET)
    short_sleeves(skin, RUSSET, 6)
    cloth_shoes(skin)
    towel_headwrap(skin, SMOKE_LINEN)
    forge_apron(skin)
    return skin


def carpenter():
    skin = new_skin(("b38262", "d3a07a", "e8b98d", "a06d59"))
    face(skin, """
        HHhhhHHH HHhHHHHH HHHHLLlH HHiLllHh
        HEKLlKEi hLLLLlli iLLLMlli IiiLLiiI
    """, hair=("24282a", "403935"))
    skin.paint("head", "top", """
        hhHHHhhh hHHHhHhh HHHhHHhh HHhHHHHh
        HhHHHHhh hHHHHHhh hHHHHhhh hhhhHHhh
    """)
    trousers(skin, WET_EARTH)
    short_jacket(skin, JOINER_CLOTH)
    short_sleeves(skin, JOINER_CLOTH, 8)
    cloth_shoes(skin)
    apron(skin, OCHRE_CANVAS, length=4)
    colors(skin, "abcde", ("645039", "e0bf88", "624633", "b68a5b", "899491"))
    # A flat wood rule and chisel handle tuck into opposite sides of the pocket.
    skin.paint("jacket", "front", """
        .bc..dc. .bc..dc. .bc..ec. .333321.
        .321221. .322210.
    """, (0, 6))
    skin.paint("jacket", "right", "3333 ..ba ..be .323 .322", (0, 7))
    return skin


def herbal_satchel(skin):
    colors(skin, "abcd", ("4c3e34", "6a5443", "90735a", "b59a72"))
    # Shoulder-to-hip strap and a folded flap around the side of the bag.
    skin.panel("jacket", {
        "front": """
            .c...... .cb..... ..cb.... ..cb.... ...cb... ...cb...
            ....cb.. .....cb. .....cb. .....dcb .....bda .....baa
        """,
        "back": """
            ......c. .....bc. .....bc. ....bc.. ....bc.. ...bc...
            ...bc... ..bc.... .bc..... ccd..... adb..... aab.....
        """,
        "top": ".c...... .c...... .c...... .c......",
    })
    skin.paint("jacket", "left", "dccc cccb bdbb bbaa", (0, 8))


def traditional_doctor():
    skin = new_skin(("bf8e74", "d9ad8e", "ebc3a2", "a16c5e"))
    colors(skin, "gG", ("665e59", "877c6f"))
    face(skin, """
        hHHHHHhh hHLLLhHh HiLLLLlh iGLllLGi
        iEKggKEi igLgllgi iLLgMlli IiilliiI
    """, hair=("3a3838", "58534d"))
    skin.paint("hat", "front", ".g....g. g..gg..g .gg..gg.", (0, 3))
    trousers(skin, CHARCOAL)
    cross_collar_gown(skin, HERBAL_GOWN, extend_hem=False)
    skin.clear("jacket", "front", (0, 11, 8, 12))
    long_hem(skin, HERBAL_GOWN, 8)
    cloth_shoes(skin)
    herbal_satchel(skin)
    return skin


def western_doctor():
    skin = new_skin(("b8866f", "d7a991", "ebc1a8", "a87167"))
    face(skin, """
        HHHHhHHh HHHHhHhh HLLHlLLh ILhLlKiI
        iEKLlKEi iLLLllli iLlMMlli IiiLLiiI
    """, hair=("272b30", "423d40"))
    trousers(skin, CHARCOAL)
    cross_collar_gown(skin, IVORY_COAT, extend_hem=False)
    skin.clear("jacket", "front", (0, 0, 8, 12))
    colors(skin, "abc", ("454952", "657786", "e8e5d6"))
    skin.paint("body", "front", """
        333SS332 33cbbc32 332ba222 332ba222
        332aa221 332a2221 332a2221 322a2221
        322a2221 322a2221 322aa221 322aa221
    """)
    skin.paint("jacket", "front", """
        ..3..3.. ..33.2.. ..32.2.. ...32... ....2...
        ....2... ....2... .32.2... .21.2.32 ....2.21
    """)
    long_hem(skin, IVORY_COAT, 7, open_front=True)
    cloth_shoes(skin)
    colors(skin, "nmN", ("4a5457", "717c7d", "a4a8a0"))
    skin.paint("jacket", "front", "..N..N.. ..n..n.. ..n..n.. ..m..n.. ...mn... .....m.. .....N..", (0, 2))
    return skin


def nurse_cap(skin):
    colors(skin, "0123", WHITE_LINEN)
    skin.panel("hat", {
        "front": ".233332. 33333222 .222221.",
        "right": ".....23. ....2333 ......22",
        "left": ".221.... 2221.... 211.....",
        "top": "........ ........ ........ ..2222.. .233332. 33333222 33333222 .333322.",
    })


def nurse():
    skin = new_skin(("c28f76", "e0ad93", "f0c6a9", "aa7168"))
    face(skin, """
        HHHHHhhh HHhHHHHh HhHLLLhh hLhLLhLh
        hEKLlKEh hiLLLLlh hiLMMlih hIiLLiIh
    """, tied=True, hair=("252830", "413a3c"))
    trousers(skin, ("998e7d", "b2a393", "c5b5a2", "ddcab3"))
    cross_collar_gown(skin, NURSE_BLUE, extend_hem=False)
    short_sleeves(skin, NURSE_BLUE, 5)
    skin.clear("jacket", "front", (0, 0, 8, 12))
    long_hem(skin, NURSE_BLUE, 7)
    apron(skin, WHITE_LINEN, length=5)
    skin.panel("jacket", {
        "front": """
            .3....2. .3....2. .3....2. .3....2.
            .333322. .333322. .332221.
        """,
        "top": ".3....2. .3....2. .3....2. .3....2.",
        "back": """
            .2....3. .2....3. ..2..3.. ..2..3..
            ...23... ...32... ..21.2..
        """,
    })
    cloth_shoes(skin, ("26282c", "393941", "505057", "817d79"))
    hair_bun(skin)
    nurse_cap(skin)
    return skin


@dataclass(frozen=True)
class Sample:
    key: str
    chinese: str
    english: str
    detail: str
    detail_en: str
    make: Callable[[], Skin]


SAMPLES = (
    Sample("p6_gentry_navy", "乡绅族老", "Clan Elder", "藏青马褂", "Navy silk", navy_elder),
    Sample("p6_gentry_brown", "乡绅族老", "Clan Elder", "深棕马褂", "Brown silk", brown_elder),
    Sample("p6_jiangnan_farmer", "江南农民（男）", "Jiangnan Farmer", "布褂 · 草履", "Cloth jacket", river_farmer),
    Sample("p6_jiangnan_farmwoman", "江南农民（女）", "Jiangnan Farm Woman", "斜襟 · 布围裙", "Cloth apron", river_farmwoman),
    Sample("p6_blacksmith", "铁匠", "Blacksmith", "皮围裙 · 卷袖", "Leather apron", blacksmith),
    Sample("p6_carpenter", "木匠", "Carpenter", "木尺 · 凿柄", "Rule and chisel", carpenter),
    Sample("p6_traditional_doctor", "中医", "Chinese Medicine Doctor", "长衫 · 药包", "Herb bag", traditional_doctor),
    Sample("p6_western_doctor", "西医", "Western Medicine Doctor", "白大褂 · 听诊器", "Stethoscope", western_doctor),
    Sample("p6_nurse", "护士", "Nurse", "白帽 · 系带围裙", "Cap and apron", nurse),
)


def save_language():
    fragment = json.loads(LANG.read_text(encoding="utf-8-sig")) if LANG.exists() else {}
    for locale, name in (("zh_cn", "chinese"), ("en_us", "english")):
        entries = fragment.setdefault(locale, {})
        for sample in SAMPLES:
            entries[f"entity.beatjap.{sample.key}"] = getattr(sample, name)
    output = json.dumps(fragment, ensure_ascii=False, indent=2) + "\n"
    if not LANG.exists() or LANG.read_text(encoding="utf-8") != output:
        LANG.write_text(output, encoding="utf-8", newline="\n")


def preview_player(image):
    """Use the pilot's wide-arm pose with a half-texel shell on every layer."""
    uv = PILOT["skin_uv"](4)
    cube_faces = PILOT["cube_faces"]
    for base, overlay, origin, size in (
        ("head", "hat", (-4, 24, -4), (8, 8, 8)),
        ("body", "jacket", (-4, 12, -2), (8, 12, 4)),
        ("right_arm", "right_sleeve", (-8, 12, -2), (4, 12, 4)),
        ("left_arm", "left_sleeve", (4, 12, -2), (4, 12, 4)),
        ("right_leg", "right_trouser", (-4, 0, -2), (4, 12, 4)),
        ("left_leg", "left_trouser", (0, 0, -2), (4, 12, 4)),
    ):
        yield from cube_faces(origin, size, image, uv[base])
        yield from cube_faces(origin, size, image, uv[overlay], inflate=0.5)


def preview_headgear(name):
    """Mount the repository's head-relative Bedrock cubes at the pilot head pivot."""
    geometry = ASSETS / "geo/soldier_part" / f"{name}.geo.json"
    bones = json.loads(geometry.read_text(encoding="utf-8"))["minecraft:geometry"][0]["bones"]
    with Image.open(ASSETS / "textures/entity/soldier_part" / f"{name}.png") as image:
        atlas = image.convert("RGBA")
    Face = PILOT["Face"]
    for bone in bones:
        for cube in bone["cubes"]:
            x, y, z = cube["origin"]
            for side, direction in PILOT["BEDROCK"].items():
                face_uv = cube["uv"][direction]
                u, v = face_uv["uv"]
                w, h = face_uv["uv_size"]
                rect = (min(u, u + w), min(v, v + h), max(u, u + w), max(v, v + h))
                for face in PILOT["cube_faces"]((x, y + 24, z), cube["size"], atlas, {side: rect}):
                    texture = face.texture
                    if w < 0:
                        texture = texture.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                    if h < 0:
                        texture = texture.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                    yield Face(face.corners, texture, face.shade)


VIEWS = ((0, "正面", "Front"), (180, "背面", "Back"), (45, "斜 45°", "45°"))


def draw_view(sheet, draw, x, y, faces, view):
    yaw, title, english = view
    width, height = 93, 169
    draw.rounded_rectangle((x, y, x + width - 1, y + height - 1), 6, fill=PILOT["CARD"])
    draw.ellipse((x + 20, y + 157, x + width - 20, y + 164), fill=PILOT["SHADOW"])
    camera = PILOT["Camera"](yaw, 15 if yaw == 45 else 0, 4.35, (width / 2, 157))
    model = PILOT["render"](faces, (width, height), camera)
    sheet.paste(model, (x, y), model)
    PILOT["label"](draw, (x + width // 2, y + height + 5), title, english, 12,
                   color=PILOT["MUTED"], anchor="mt")


def save_preview(skins):
    sheet = Image.new("RGB", (1070, 777), PILOT["PAPER"])
    draw = ImageDraw.Draw(sheet)
    label, rule, muted = PILOT["label"], PILOT["RULE"], PILOT["MUTED"]
    label(draw, (23, 18), "乡绅与地方职业", "Gentry and local trades", 28, True)
    label(draw, (24, 56), "64×64 人形皮肤 · 江南农民挂载立体斗笠", "64×64 skins · Jiangnan farmers shown with the mounted straw hat", 14, color=muted)
    draw.line((22, 82, 1048, 82), fill=rule)
    draw.line((931, 94, 931, 750), fill=rule)

    hats = {name: tuple(preview_headgear(name)) for name in sorted({
        name for equipment in EQUIPMENT.values() for name in equipment
    })}
    for index, (sample, skin) in enumerate(zip(SAMPLES, skins, strict=True)):
        x = 24 + (index % 3) * 303
        y = 97 + (index // 3) * 222
        label(draw, (x, y), sample.chinese, sample.english, 16, True)
        label(draw, (x + 289, y + 2), sample.detail, sample.detail_en, 12, color=muted, anchor="rt")
        faces = list(preview_player(skin))
        for name in EQUIPMENT.get(sample.key, ()):
            faces.extend(hats[name])
        for column, view in enumerate(VIEWS):
            draw_view(sheet, draw, x + column * 98, y + 23, faces, view)

    with Image.open(OUT / "north_farmer_a.png") as p1_farmer:
        reference = list(preview_player(p1_farmer.convert("RGBA")))
    label(draw, (999, 97), "P1 画风对照", "P1 reference", 16, True, anchor="mt")
    label(draw, (999, 119), "华北农民", "North China Farmer", 12, color=muted, anchor="mt")
    for index, view in enumerate(VIEWS):
        draw_view(sheet, draw, 953, 144 + index * 200, reference, view)

    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(PREVIEW)


def main():
    skins = [sample.make().image for sample in SAMPLES]
    OUT.mkdir(parents=True, exist_ok=True)
    for sample, skin in zip(SAMPLES, skins, strict=True):
        PILOT["save_texture"](skin, OUT / f"{sample.key}.png")
    save_language()
    save_preview(skins)
    print(f"Generated {len(skins)} civilian skins, language entries and {PREVIEW.name}.")


if __name__ == "__main__":
    main()
