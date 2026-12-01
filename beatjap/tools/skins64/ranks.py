"""Generate the 16 four-tier soldier skins and both comparison sheets.

Run from the worktree with: python -I beatjap/tools/skins64/ranks.py
Add --baseline-ref c072565 to render the v1/v2 comparison.
All grids are painted at 1:1 in the classic (four-texel arm) player UV.
"""

import argparse
from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from runpy import run_path
from subprocess import check_output

from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
PILOT = run_path(TOOLS / "skin_pilot.py")
PARTS = run_path(TOOLS / "soldier_parts.py")
GONG = run_path(HERE / "gong_army.py")
GUO = run_path(HERE / "guo.py")
RI = run_path(HERE / "ri.py")
WEI = run_path(HERE / "wei.py")
ROOT = PILOT["ROOT"]
OUTPUT = ROOT / PILOT["OLD_SKINS"]
PREVIEW = ROOT / "_preview/skins_4tier_overview.png"
FAR_COMPARE = PREVIEW.with_name("skins_4tier_far_compare.png")
Skin, palette = PILOT["Skin"], PILOT["palette"]

RANKS = ("soldier", "squad_leader", "captain", "division_commander")
# The squad bandolier supplies the ammunition on the skin itself.
EQUIPMENT = {
    ("gong", "soldier"): ["ammo_pouch_cn"],
    ("gong", "squad_leader"): ["canteen"],
    ("gong", "captain"): [],
    ("gong", "division_commander"): [],
    ("guo", "soldier"): ["m35_helmet", "backpack_guo", "ammo_pouch_cn"],
    ("guo", "squad_leader"): ["canteen"],
    ("guo", "captain"): [],
    ("guo", "division_commander"): [],
    ("ri", "soldier"): ["type90_helmet", "backpack_ri", "ammo_pouch_ri"],
    ("ri", "squad_leader"): ["canteen"],
    ("ri", "captain"): [],
    ("ri", "division_commander"): [],
    ("wei", "soldier"): ["ammo_pouch_cn"],
    ("wei", "squad_leader"): ["canteen"],
    ("wei", "captain"): [],
    ("wei", "division_commander"): [],
}


@dataclass(frozen=True)
class Camp:
    cn: str
    en: str
    design: str
    accent: str
    panel: str
    # Squad cloth, officer cloth, and overcoat, each from seam to lit shoulder.
    cloth: tuple[str, str, str]
    # Double-breasted coat facing, boot leather, and field bandolier.
    facing: str
    boots: str
    bandolier: str
    breeches: str


CAMPS = {
    "gong": Camp(
        "八路军", "Eighth Route Army", "balu", "#657985", "#E4E8E6",
        ("323A3E 4B575C 68757B 829097 99A8AA",
         "2C343A 414F55 596B73 75848C 92A2A6",
         "222A30 303B43 43525C 596A74 75848A"),
        "313D44 536573 758693", "27292B 34373B 4A4E52 686B6B",
        "665744 CCBC91 F2E4BE FFF2D2", "253239 343F46 4A565C 5A6769 708184",
    ),
    "guo": Camp(
        "国军", "National Revolutionary Army", "central", "#62724D", "#E7E9DF",
        ("343A28 4F593A 68744A 828F59 9BA76C",
         "2D3729 435038 5A6949 748461 8D9A72",
         "252E25 334034 455644 5A6C54 768668"),
        "313F30 56684D 7D8E6B", "282A24 35372A 4E4C37 6E674B",
        "605039 C5AC7D EEDBB1 FDF0C9", "2A3025 373F2C 4B5339 5C6545 727952",
    ),
    "ri": Camp(
        "日军", "Imperial Japanese Army", "japan", "#967239", "#EEE6D7",
        ("423420 64502D 8E703D B39151 C9A96A",
         "42331F 634D2C 886838 A1814D BB9C62",
         "38291F 4F3928 684C30 86633D A18051"),
        "4C3426 8F6C44 B18B55", "282320 3C3027 544032 765A46",
        "694A31 C6A372 F0D5A6 FFE9C4", "342A21 473826 614A31 745A37 8D7047",
    ),
    "wei": Camp(
        "皇协军", "Collaborationist Army", "central", "#9A865A", "#EBE8DC",
        ("4A4330 6D6042 92815B B3A072 C9B789",
         "3D3C2E 58543D 777151 948961 ADA677",
         "302B23 453E2E 5B503B 75684A 8E815C"),
        "403628 77684C A09065", "282421 3B3229 574538 75634D",
        "65503A C3AA82 EDDBB1 FFF1CC", "332F26 483F30 5D523C 706344 887856",
    ),
}

RANK_LABELS = (
    ("基层", "Infantry"), ("班长", "Squad leader"),
    ("连长", "Company commander"), ("师长", "Division commander"),
)

KIT = palette(
    "cbdDFamwvsO",
    "30271F 694B35 332E28 4D4A3C 79745D B88A53 96724D F2EDE0 B8BAAE D9D9CB 72756E",
)
BADGE = {"B": "#2A3F9A", "W": "#F4F4F0", "U": "#1F3C88"}
FIELD_BELT = {
    "front": "Rbbaabbb bRraabbr rrrrrrrr",
    "back": "bbRbbbbb bRbbbbbr rrrrrrrr",
    "right": "bbRb rbbr rrrr",
    "left": "bbrb brbr rrrr",
}
FIELD_SLING = {
    "top": "Rb...... Rb...... Rb...... Rb......",
    "front": "Rb...... .br..... ..Rb.... ...br... ....Rb.. .....br. ......Rb",
    "back": "......Rb .....br. ....Rb.. ...br... ..Rb.... .br..... Rb......",
}
AMMO_BAND = {
    "top": ".....xCC .....xCC .....xCC .....xCC",
    "front": ".....xCC ....xCCy ...xCC.. ..xCCy.. .xCC.... xCCy.... CCy..... Cz...... y.......",
    "back": "CCx..... yCCx.... .CCx.... .yCCx... ...CCx.. ...yCCx. .....CCx ......Cz",
}
AMMO_BAND_HIP = "zzyC xyyx"
OFFICER_BELT = {
    "top": "pP...... pP...... pP...... pP......",
    "front": "pP...... pPP..... .pPP.... ..pPP... ...pPP.. ....pPP. .....pPP ......pP",
    "back": "......Pp .....PPp ....PPp. ...PPp.. ..PPp... .PPp.... PPp..... Pp......",
}
SAM_BROWNE_WAIST = {
    "front": "PPPPPPPP pppgpppp pppppppp",
    "back": "PPPPPPPP pppppppp pppppppp",
    "right": "PPPP pppp pppp",
    "left": "PPPP pppp pppp",
}
HOLSTER = {
    "front": "..a ..m .bc mmb bbc bcc",
    "left": "a... bm.. mmb. mbc. bbc. cc..",
}
POCKETS = {
    "front": """
        .310013. .321.23. ....1...
        443.3322 3a2.1a21 .2..121. ....a...
        ........ ........ 332.3221 2a2.1a21 .11.110.
    """,
    "back": "...21... ...21... ...21... ...21... ...21... ...21... ...21...",
}


# The split hem continues on the upper leg UVs, below the last torso row.
COAT = {
    "front": """
        KJ4004JK JKJ44JKJ JJK44KJJ
        .JK44K.. ..K44... ..a..a.. ...2.2..
        ..a..a.. ...2.2.. ..a..a.. .2.2..2. 33222332
    """,
    "right": "4433 4333 4332 3332 3332 3322 3322 3222 3222 3221 3221 3221",
    "left": "3332 3322 3322 3222 3221 3221 3221 2221 2221 2221 2211 2211",
    "back": """
        43333221 43333221 43332221 43332221
        43332221 33332221 33332221 43332221
        34333221 33222111 33332221 33332221
    """,
    "top": "44JKJK33 43000032 33000032 33333322",
}


def erase(skin, part):
    for side, (x0, y0, x1, y1) in skin.uv[part].items():
        skin.clear(part, side, (0, 0, x1 - x0, y1 - y0))


def infantry_skin(camp):
    reference = {
        "gong": "balu_soldier_64.png",
        "guo": "central_soldier_64.png",
        "ri": "ri_private_64.png",
    }
    skin = Skin(CAMPS[camp].design, 1)
    if camp == "wei":
        skin.image = WEI["soldier"]()
    else:
        with Image.open(PILOT["OUTPUT"] / reference[camp]) as image:
            skin.image = image.convert("RGBA")
    if camp == "gong":
        skin.image = GONG["paint_soldier_armband"](skin.image)
        skin.colors |= BADGE
        skin.paint("hat", "front", "BW BB", (3, 1))
    # Keep the pilot clothing, but give each rifleman a clean single sling.
    skin.clear("jacket", "front", (0, 0, 8, 12))
    skin.clear("jacket", "back", (0, 0, 8, 12))
    if camp == "wei":
        skin.colors |= palette("01234", "483D2B 6E5D42 8F7759 AA8E68 C0A67E")
    skin.paint("jacket", "front", ".310013. ..32.2.. ....1... 443.a332 332.122.")
    for side, grid in FIELD_BELT.items():
        skin.paint("jacket", side, grid, (0, 7))
    skin.panel("jacket", FIELD_SLING)
    return skin.image


def rank_base(camp, rank):
    spec = CAMPS[camp]
    cloth = spec.cloth[RANKS.index(rank) - 1]
    if camp == "gong":
        unit = {
            "squad_leader": "balu_squad_leader",
            "captain": "balu_captain",
            "division_commander": "balu_division_commander",
        }[rank]
        skin = Skin("balu", 1)
        look = GONG["UNIFORMS"][unit]
        skin.colors |= palette("hHIiLlM", look.complexion)
        skin.panel("head", PILOT["HAIR"] | {"front": look.face})
    elif camp == "guo":
        unit = {
            "squad_leader": "central_squad_leader",
            "captain": "central_captain",
            "division_commander": "central_general",
        }[rank]
        skin = GUO["uniform"](unit)
    elif camp == "ri":
        unit = {
            "squad_leader": "ri_sergeant",
            "captain": "ri_lieutenant",
            "division_commander": "ri_general",
        }[rank]
        skin = RI["uniform"](unit, "field")
    else:
        skin = WEI["new_skin"](
            cloth,
            "2A2826 433A31 73513E 9D7355 E7BD90 D1A277 B57C5F 875046",
            {},
        )
        skin.panel("head", PILOT["HAIR"] | {
            "front": "HHHHHHhh HhHHHhHH HLLLLllH IHKLlKhI iEKLLEKi iLLLLLli iLLMMllI IiiLLiIi",
        })

    skin.colors |= KIT | BADGE | palette("01234", cloth) | palette("kJK", spec.facing)
    erase(skin, "hat")
    erase(skin, "jacket")
    for hand in ("left", "right"):
        for suffix in ("sleeve", "trouser"):
            erase(skin, f"{hand}_{suffix}")
    skin.panel("body", PILOT["TORSO_PANELS"] | {"front": PILOT["TUNIC_FRONTS"][spec.design]})
    PILOT["draw_soldier_arms"](skin, "japan")
    if rank == "captain":
        skin.colors |= palette("01234", spec.breeches)
    elif camp == "wei":
        skin.colors |= palette("01234", "414339 565947 6E7059 898A6D A2A080")
    PILOT["draw_soldier_legs"](skin, spec.design)
    skin.colors |= palette("01234", cloth)
    if camp == "gong":
        GONG["paint_armband"](skin)
    return skin


def paint_cap(skin, camp, rank):
    if rank == "squad_leader":
        if camp == "ri":
            # Cloth cap and neck curtain remain visible below the steel-helmet line.
            skin.panel("hat", PILOT["HAT_SIDES"] | {
                "top": PILOT["HAT_TOP"],
                "front": "13344321 233AA321 22233221 .000000.",
                "back": "12233221 23322211 12211111 22321321 23212321 23212321 23.122.1 .1.01..0",
                "left": "23333221 33332221 12222211 0....221 .....221 .....221 .....21. ......1.",
                "right": "12333321 23333221 22222211 122....0 122..... 122..... .12..... .1......",
            })
            return
        skin.panel("hat", PILOT["HAT_SIDES"] | {"top": PILOT["HAT_TOP"]})
        skin.paint("hat", "front", "13344331 23433321 33332221 .000000.")
        if camp == "gong":
            skin.paint("hat", "front", "A3A", (2, 1))
        elif camp == "guo":
            skin.paint("hat", "front", "BW BB", (3, 1))
        else:
            skin.colors |= WEI["BADGE"]
            skin.paint("hat", "front", WEI["NORTH_CHINA_BADGE"], (3, 0))
        return

    paint_officer_cap(skin, camp, rank == "division_commander")


def paint_officer_cap(skin, camp, commander):
    # Use the inflated hat layer for the angular crown and hard peak.
    crown, band = {
        "gong": ("202A32 303C46 455660 566975 6F8490", "2B3942 415462 627985"),
        "guo": ("252C21 384332 526047 6D7B55 879466", "303026 494A33 646648"),
        "ri": ("3E2D1C 63502F 8F713F B19457 C7A969", "652C27 A14936 CB6850"),
        "wei": ("322C23 483D2D 65563B 84724E A18C64", "482D29 72483C 9F6853"),
    }[camp]
    if commander and camp != "gong":
        band = "795831 B68945 DFB867"
    uniform = skin.colors
    skin.colors = uniform | palette("01234", crown) | palette("eot", band)
    skin.colors |= palette("pPg", "232426 373633 575348")
    skin.panel("hat", {
        "top": "12333321 23444432 34444332 34433221 33333221 33332221 23222211 12222110",
        "front": "13444431 34433332 ttttoooe pPPgPPpp",
        "right": "12333210 23333321 eeoooott ......pP",
        "left": "23322210 33322221 toooooee Pp......",
        "back": "12332210 23322221 eoooooee .000000.",
    })
    if camp == "guo" or (camp == "gong" and commander):
        skin.paint("hat", "front", "BW BB", (3, 0))
    elif camp == "ri":
        skin.paint("hat", "front", "A.A .A.", (2, 0))
    elif camp == "wei":
        skin.colors |= WEI["BADGE"]
        skin.paint("hat", "front", WEI["NORTH_CHINA_BADGE"], (3, 0))
    skin.colors = uniform


def paint_squad(skin, camp):
    skin.panel("jacket", POCKETS)
    if camp == "gong":
        skin.paint("jacket", "front", ".310013. ..32.2.. ....1...")
        skin.paint("left_sleeve", "front", ".WWW .WWU .WUU .WWU .WWW", (0, 2))
        skin.paint("left_sleeve", "left", "WWWW UUWW UUUW UUWW WWWW", (0, 2))
    else:
        skin.colors |= palette("LMZ", {
            "guo": "CB5345 832F2E F28068",
            "ri": "C6483B 802C29 F1785B",
            "wei": "BD667B 69364D E795A0",
        }[camp])
        skin.paint("jacket", "front", "MLL00LLM LZZ..ZZL .M....M.")
    for side, grid in FIELD_BELT.items():
        skin.paint("jacket", side, grid, (0, 7))
    skin.colors |= palette("xyzC", CAMPS[camp].bandolier)
    skin.panel("jacket", AMMO_BAND)
    skin.paint("jacket", "right", AMMO_BAND_HIP, (0, 7))
    skin.paint("jacket", "front", "......Fd ......Dd .......m .......c .......m", (0, 6))
    skin.paint("jacket", "left", "FD.. dD.. m... c... m...", (0, 6))


def paint_captain(skin, camp):
    skin.panel("jacket", POCKETS)
    RI["tall_boots"](skin, CAMPS[camp].boots)
    if camp != "gong":
        skin.colors |= palette("XY", {
            "guo": "803A32 B96249", "ri": "77322C B85C45", "wei": "664536 A47253",
        }[camp])
        skin.paint("jacket", "front", ".YX..XY. ..X..X..")
    skin.paint("jacket", "front", HOLSTER["front"], (5, 6))
    skin.paint("jacket", "left", HOLSTER["left"], (0, 6))
    skin.paint("left_trouser", "left", "bc.. cc..", (0, 0))
    skin.paint("left_trouser", "front", "..bc ...c", (0, 0))
    skin.colors |= palette("pPg", "2B231E 493327 A78A59")
    skin.panel("jacket", OFFICER_BELT)
    for side, grid in SAM_BROWNE_WAIST.items():
        skin.paint("jacket", side, grid, (0, 8))


def paint_coat_hem(skin):
    # Keep the lower boot overlay while replacing the upper five rows.
    for hand, inner in (("right", "left"), ("left", "right")):
        leg, shell = f"{hand}_leg", f"{hand}_trouser"
        front = ("3332 3332 3322 3322 221k" if hand == "right"
                 else "2332 2332 2332 k332 k211")
        back = ("3332 3332 3332 3322 221k" if hand == "left"
                else "2332 2332 2332 k322 k211")
        outer = "3332 3332 3322 3321 2211" if hand == "right" else "3321 3321 3221 3221 2111"
        for side, rows in {"front": front, "back": back, hand: outer,
                           inner: "2222 2221 2221 2221 111k"}.items():
            skin.paint(leg, side, rows)
            skin.paint(shell, side, rows)


def paint_commander(skin, camp):
    skin.panel("jacket", COAT)
    if camp == "gong":
        # Unbadged coat and the same unit patch as the other three tiers.
        skin.colors |= palette("xy", "494135 95805A")
        skin.paint("jacket", "front", "333a2221 33232221 332a2221 33232221 332a2221 33232221 332a2221", (0, 5))
        skin.paint("jacket", "front", ".....xyy .....yxy .....yyx .....xxx", (0, 8))
        skin.paint("jacket", "left", "yxx. yyx. yxx. xxx.", (0, 8))
        skin.paint("jacket", "back", "......xy ......xy ....xy.. ....y...", (0, 7))
    else:
        skin.colors |= palette("LMZ", {
            "guo": "ADA15B 844638 5C727A",
            "ri": "B79152 974840 586B65",
            "wei": "B49A5A 985C44 63717B",
        }[camp])
        skin.paint("jacket", "front", "....ZML. ....LMZ.", (0, 3))
        if camp == "guo":
            skin.paint("jacket", "front", "a....... aa...... .ma..... .am..... .m......", (0, 1))
        elif camp == "ri":
            skin.paint("jacket", "front", "a....... am...... .a...... .m......", (0, 1))
    for hand, inner in (("right", "left"), ("left", "right")):
        arm, sleeve = f"{hand}_arm", f"{hand}_sleeve"
        for side in ("front", "back", hand, inner):
            skin.paint(arm, side, "OOOO wssv wwsv ssvv", (0, 8))
            skin.clear(sleeve, side, (0, 8, 4, 12))
            skin.paint(sleeve, side, "2211")
            skin.paint(sleeve, side, "21k1", (0, 8))
        skin.paint(arm, "bottom", "ssvv svvv svvv vvvv")

    RI["tall_boots"](skin, CAMPS[camp].boots)
    paint_coat_hem(skin)


def make_skin(camp, rank):
    if rank == "soldier":
        return infantry_skin(camp)
    skin = rank_base(camp, rank)
    paint_cap(skin, camp, rank)
    painters = {
        "squad_leader": paint_squad,
        "captain": paint_captain,
        "division_commander": paint_commander,
    }
    painters[rank](skin, camp)
    return skin.image


@lru_cache(maxsize=None)
def mounted_part(name):
    # In the rest pose the head and body attachment pivots sit at y=24.
    return tuple(PILOT["Face"](tuple((x, y + 24, z) for x, y, z in face.corners),
                               face.texture, face.shade)
                 for face in PARTS["part_faces"](name))


def preview_faces(image, parts):
    helmet = any(part in PARTS["HEADGEAR_IDS"] for part in parts)
    yield from PILOT["player_faces"](image, equipped=helmet)
    for part in parts:
        yield from mounted_part(part)


def far_sprite(faces):
    return PILOT["render"](faces, (44, 44), PILOT["Camera"](27, 7, 1.1, (22, 40)))


def baseline_far_sprites(ref):
    sprites = {}
    for (camp, rank), parts in EQUIPMENT.items():
        path = OUTPUT / camp / f"rank_{rank}.png"
        blob = check_output(["git", "show", f"{ref}:{path.relative_to(ROOT).as_posix()}"], cwd=ROOT)
        if rank == "squad_leader":
            pouch = "ammo_pouch_ri" if camp == "ri" else "ammo_pouch_cn"
            parts = (pouch, "canteen")
        with Image.open(BytesIO(blob)) as image:
            sprites[camp, rank] = far_sprite(preview_faces(image.convert("RGBA"), parts))
    return sprites


def save_preview(faces, far):
    paper, ink, muted, rule = "#F5F2E9", "#252C2A", "#53605A", "#D5D6C9"
    sheet = Image.new("RGB", (1264, 1136), paper)
    draw = ImageDraw.Draw(sheet)
    label = PILOT["label"]
    camera, render = PILOT["Camera"], PILOT["render"]

    label(draw, (38, 26), "REGIONMEMES  /  BEATJAP", "REGIONMEMES  /  BEATJAP", 15, True, muted)
    label(draw, (35, 50), "四阵营 · 士兵职级", "Soldier ranks by faction", 43, True, ink)
    label(draw, (1227, 79), "16 套皮肤  /  64 × 64", "16 skins  /  64 × 64", 17, False, muted, "ra")
    draw.line((36, 113, 1228, 113), fill=ink, width=2)

    first, step, width = 176, 266, 254
    for column, (cn, en) in enumerate(RANK_LABELS):
        x = first + step * column
        label(draw, (x + width // 2, 128), cn, en, 22, True, ink, "mt")
        label(draw, (x + 64, 157), "正面", "Front", 13, False, muted, "mt")
        label(draw, (x + 190, 157), "斜 45°", "45°", 13, False, muted, "mt")

    for row, (camp, spec) in enumerate(CAMPS.items()):
        y = 181 + row * 192
        draw.rectangle((36, y + 62, 40, y + 108), fill=spec.accent)
        label(draw, (51, y + 59), spec.cn, spec.en, 23, True, ink)
        # Use short names here to fit the faction rail at its reading size.
        short = {"gong": "8th Route Army", "guo": "Nationalist Army",
                 "ri": "Japanese Army", "wei": "Collaborationists"}[camp]
        label(draw, (52, y + 92), short, short, 13, False, muted)
        for column, rank in enumerate(RANKS):
            x = first + step * column
            draw.rounded_rectangle((x, y, x + width, y + 181), radius=9, fill=spec.panel)
            draw.line((x + width // 2, y + 22, x + width // 2, y + 158), fill=paper)
            for offset, yaw, pitch in ((0, 0, 0), (126, 45, 11)):
                draw.ellipse((x + offset + 25, y + 161, x + offset + 103, y + 173), fill=rule)
                view = render(faces[camp, rank], (127, 180), camera(yaw, pitch, 4.75, (63, 166)))
                sheet.paste(view, (x + offset, y), view)

    draw.line((36, 956, 1228, 956), fill=ink, width=2)
    label(draw, (37, 975), "10 格外", "10 blocks away", 24, True, ink)
    label(draw, (37, 1011), "角色高约 36 px", "Approx. 36 px tall", 13, False, muted)
    for group, (camp, spec) in enumerate(CAMPS.items()):
        x = first + group * step
        draw.rounded_rectangle((x, 979, x + width, 1102), radius=8, fill=spec.panel)
        label(draw, (x + width // 2, 991), spec.cn, spec.en, 15, True, ink, "mt")
        for column, (rank, (cn, en)) in enumerate(zip(RANKS, RANK_LABELS, strict=True)):
            center = x + 36 + column * 61
            sprite = far[camp, rank]
            sheet.paste(sprite, (center - 22, 1015), sprite)
            label(draw, (center, 1068), cn, en, 13, False, muted, "mt")

    PILOT["save_texture"](sheet, PREVIEW)


def save_far_compare(old, new):
    paper, ink, muted = "#F5F2E9", "#252C2A", "#53605A"
    sheet = Image.new("RGB", (1264, 228), paper)
    draw = ImageDraw.Draw(sheet)
    label = PILOT["label"]
    label(draw, (35, 23), "10 格外 · 四职级对比", "10 blocks away", 29, True, ink)
    label(draw, (1227, 37), "角色高约 36 px", "Approx. 36 px tall", 15, False, muted, "ra")
    draw.line((36, 65, 1228, 65), fill=ink, width=2)
    label(draw, (37, 123), "旧版", "Before", 19, True, muted)
    label(draw, (37, 181), "新版", "After", 19, True, ink)
    for group, (camp, spec) in enumerate(CAMPS.items()):
        x = 176 + group * 266
        draw.rounded_rectangle((x, 79, x + 254, 214), radius=8, fill=spec.panel)
        label(draw, (x + 127, 89), spec.cn, spec.en, 15, True, ink, "mt")
        draw.line((x + 14, 157, x + 240, 157), fill=paper)
        for column, rank in enumerate(RANKS):
            left = x + 14 + column * 61
            for top, sprites in ((107, old), (165, new)):
                sprite = sprites[camp, rank]
                sheet.paste(sprite, (left, top), sprite)
    PILOT["save_texture"](sheet, FAR_COMPARE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-ref", help="Git revision of the original four-tier skins")
    args = parser.parse_args()
    old = baseline_far_sprites(args.baseline_ref) if args.baseline_ref else None

    skins = {(camp, rank): make_skin(camp, rank) for camp in CAMPS for rank in RANKS}
    for (camp, rank), skin in skins.items():
        target = OUTPUT / camp / f"rank_{rank}.png"
        target.parent.mkdir(parents=True, exist_ok=True)
        PILOT["save_texture"](skin, target)
    faces = {key: tuple(preview_faces(skin, EQUIPMENT[key])) for key, skin in skins.items()}
    far = {key: far_sprite(model) for key, model in faces.items()}
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    save_preview(faces, far)
    print(f"Generated {len(skins)} skins and {PREVIEW.relative_to(ROOT)}")
    if old is not None:
        save_far_compare(old, far)
        print(f"Generated {FAR_COMPARE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
