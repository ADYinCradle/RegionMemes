"""Paint the eight local and support skins using the 64 px skin pilot.

Run from the worktree with: python -I beatjap/tools/skins64/gong_local.py
Clothing and kit follow the unit entries in beatjap/tools/skins/gong.py.
"""

import runpy
from pathlib import Path

from PIL import Image, ImageDraw


TOOLS = Path(__file__).resolve().parents[1]
PILOT = runpy.run_path(str(TOOLS / "skin_pilot.py"))
OUTPUT = TOOLS.parent / "src/main/resources/assets/beatjap/textures/entity/soldier/gong"
PREVIEW = PILOT["PREVIEW"] / "skins64_gong_local.png"
palette = PILOT["palette"]

UNITS = {
    "guerrilla": ("游击队员", "Guerrilla"),
    "armed_work_team": ("武工队员", "Armed work team"),
    "militia": ("民兵", "Militia"),
    "children_corps": ("儿童团", "Children’s corps"),
    "nekou_soldier": ("冬装战士", "Winter soldier"),
    "medic": ("卫生员", "Medic"),
    "messenger": ("通讯员", "Messenger"),
    "cook_squad_leader": ("炊事班长", "Cook squad leader"),
}

# The listed kits are painted on the skins. None call for a separate part
# from the shared part list (e.g. a bandolier and a belt pouch are different).
EQUIPMENT = {
    "guerrilla": [],
    "armed_work_team": [],
    "militia": [],
    "children_corps": [],
    "nekou_soldier": [],
    "medic": [],
    "messenger": [],
    "cook_squad_leader": [],
}

# Cloth, trousers, skin / hair, and shoes, each from shadow to light where
# applicable. The original material colors sit among the hand-picked tones.
COLORS = {
    "guerrilla": (
        "343d49 49545f 5d6771 73818a 8b9a9f", "3b4148 4b5059 585d62 6b7378",
        "765439 996a4e b88b66 d2a379 e2b88b 292526 413733", "302e27 464238 5b574b 6e6656",
    ),
    "armed_work_team": (
        "242428 303137 3f4248 50545a 62676c", "2d2c31 37383a 3f4145 505358",
        "80573e a47254 c09070 dca77e e9bd92 272320 3c332e", "282522 35322e 47413a 5a5045",
    ),
    "militia": (
        "52463a 6f5e4c 8b795f a08b70 b4a185", "424137 555244 656352 7a7865",
        "72503b 926248 af825e cc9970 dfad80 2e2926 493b31", "392f27 514638 685844 837058",
    ),
    "children_corps": (
        "503e35 6b5445 866f5c 9c826d b2987d", "37424e 48535f 59616a 6e7984",
        "8d6048 af7959 c99873 e3af87 f0c79a 352b26 554034", "33322f 494844 596069 727a7d",
    ),
    "nekou_soldier": (
        "493831 5c473b 6e594b 866c59 a28671", "373932 454840 51534c 666959",
        "74513e 93664c b48b71 d1a181 e1b690 2b2927 443a32", "2b2824 3e3830 524638 665748",
    ),
    "medic": (
        "49534d 636c63 7d827b 8f998c a7ac98", "414940 555c50 6c7066 808578",
        "7f5943 9e7055 c09473 deb18a eec39b 2e2c2a 493b34", "302d28 44413a 595347 6c6253",
    ),
    "messenger": (
        "3c463c 535e50 6e7767 828e77 99a489", "394238 4d574a 646e5f 798475",
        "7c533b 9a6a4e bb8c69 d7a577 e8ba8d 2c2928 433632", "332f29 4a4339 605345 766757",
    ),
    "cook_squad_leader": (
        "473f37 5e564b 767267 8b8675 a29c86", "3a3d36 4b4e46 5c605a 737568",
        "794e39 9e6549 bc8a68 d7a479 e6b88b 2f2826 4a3a33", "2f2a24 403b34 554b3e 675745",
    ),
}
CAPS = {
    "guerrilla": "8c8275 a69e8a bdb49f d7d1bc eae4cf",
    "nekou_soldier": "3d3229 584638 73604b 90765a ad9272",
    "medic": "434c46 5e675d 7b8078 909b8d a8b0a2",
    "messenger": "424a3f 5a6655 78816f 8d9b82 a2ae90",
    "cook_squad_leader": "494337 635e52 7d7b6c 939180 aaa591",
}
PUTTEES = {
    "nekou_soldier": "8b8873 777464 555247 676557",
    "medic": "b0ad98 9b9986 76756b 8b897a",
    "messenger": "b8b49a a6a288 77745f 939078",
    "cook_squad_leader": "a39d88 928c7a 666455 7d7a6d",
}
BADGES = palette("pPWw", "2a3f9a 1f3c88 f4f4f0 e1dbcb")
LEATHER = palette("brRaA", "73513a 4a3329 9c714d b88a52 dfb978")
CANVAS = palette("zuvV", "725d41 927953 b39a70 c7b08a")
LINEN = palette("jJoO", "887b65 a89a7d c8ba9c e1d3b0")
IRON = palette("kdfF", "2d302e 414743 5b635b 808579")

FACES = {
    "guerrilla": "HHHHHHhh HHHHhHhH HLLLlLlH IhiLlKhI iEKLLEKi iLLLLLli iLLMMllI IiiLLiIi",
    "armed_work_team": "HHHHHHhh hHHHHhhh hhHHLLlh HLILlhiI iEKLLEKi ILLLLlli iLLLMliI IiiLLiIi",
    "militia": "HHhhHHhH HHHHHhhh HLLLlhhH IKhLlHhI iEKLLEKi iLLLllli iLMMlllI IiilIiIi",
    "children_corps": "hHHHHHhh HHHHhHHh HHhLLhhh HhLLlHhH IEKLLEKi iLLLLLli iLLMMLlI IiLLLLiI",
    "nekou_soldier": "HHHHHHhh HHHHhHhH HLLLLlhH IhHLlHhI iEKLLEKi ILLLLlli IiLMMlli IiiLLiIi",
    "medic": "HHHHHHhh HHhHHHhH HLLLLllH IKhLlKhI iEKLLEKi iLLLLLli iLLLMllI IiiLLiIi",
    "messenger": "HHHHHHhh HHhHHhHH HLLLLllH ILhLlHhI IHLLlHiI iEKLLEKi iLLLLlIi IiLMMliI",
    "cook_squad_leader": "HHHHHHhh HHHHHhhh HLLLLllH IHHLLHhi iEKLLEKi iLLLLLli iLMMLliI IiiLLiIi",
}
HAIRSTYLES = {
    "armed_work_team": {
        "top": "hHHHHHhh hHHHHhhh hHHHHHhh HHhHHHhh HHHhHHhh HHHHhHhh hHHHHhhh hhhhhhhh",
        "right": "hHHHHHHH hHHHHHHH hhHHHHHH hHHHHiHh hHHHLIih hhHHLIhh hhHHIlii hhHhIiiI",
        "left": "hhhHHHHH hhhhHHHH hhhhhHHH hhiHHHHH hhILhHHh hiILhHhh hIlIhhhh hIIihhhh",
    },
    "militia": {
        "top": "hhHHHHhh hHHHHhhh HHHHHHhh HHHhHHhh HHHHHhhh hHHHHhhh hhHHhhhh hhhhhhhh",
        "left": "hhhhHHHH hhhHHHHH hhiHHHHH hILihHHH hILlhHHh hIlhHHhh hIIhhhhh hhhhhhhh",
        "back": "HHHHHhhh HHHHHHhh HHHHHHhh HHHHHHhh hHHHHhhh hhHHhhhh IihhhhiI IiiIIiii",
    },
    "children_corps": {
        "top": "hhHHHHhh hHHHHHHh HHHHHHHh HHHHHHhh HHhHHHhh HHhHHHhh HHHHHHhh hhHHHhhh",
        "left": "hhhHHHHH hhHHHHHH hhHHHHHH hhhHHHHH hhILHHHh hIILhHhh hIIlHhhh hIihhhhh",
        "right": "hHHHHHHh HHHHHHHH hHHHHHHH hHHHHHHH hHHHHLIh hhHHLLih hhhhhLIi hhhhhiii",
        "back": "HHHHHHhh HHHHHHhh HHHHHHhh HHHHHHhh HHHHHhhh hHHHHHhh hhHHHhhh hhhhhhhh",
    },
}

CIVILIAN_FRONTS = {
    "guerrilla": """
        43300332 34311322 43322321 33210221
        33212321 33310321 32312221 33211221
        33210221 32312221 32211211 11111110
    """,
    "armed_work_team": """
        43300332 34301322 33201221 33211221
        33301221 33212321 33201221 32212221
        33201221 32212221 32221111 11111110
    """,
    "militia": """
        43400332 34301322 33322321 33211221
        33301321 33222321 32201121 33222221
        32301221 32221221 32211211 11111110
    """,
    "children_corps": """
        43400332 44301332 33310221 33211221
        33310221 33212321 33210221 33212221
        32210221 33212221 32221211 11111110
    """,
}
QUILT = {
    "front": """
        43400433 33301322 33302321 22101110
        43302331 33302321 22101110 43302331
        33302321 22101110 33212221 11111110
    """,
    "back": """
        43443332 33333221 33332221 22111110
        43333321 33322221 22111110 43333321
        33322221 22111110 33222111 11111110
    """,
    "right": "3443 4332 3322 2111 4322 3322 2111 4322 3322 2111 3222 1111",
    "left": "3322 3221 2221 1100 3221 2221 1100 3221 2221 1100 2211 1110",
}

ARM_FACES = {
    "front": PILOT["SLEEVE_FRONT"],
    "back": PILOT["SLEEVE_BACK"],
    "outside": PILOT["SLEEVE_OUT"],
    "inside": PILOT["SLEEVE_IN"],
}
CUFFS = {"front": "3321 1100", "back": "3221 1100",
         "outside": "4322 2110", "inside": "2211 1000"}
HANDS = {
    "front": ("LLlS", "LLlS", "lLlS", "iLlI", "illI", "IiiI"),
    "back": ("LllS", "LllS", "lllS", "illI", "illI", "IIii"),
    "outside": ("LLlS", "LllS", "LLlS", "LLlS", "SllI", "IilI"),
    "inside": ("llSI", "llSI", "llSS", "llSI", "IlSI", "IiII"),
}
PANTS = {
    "front": "9877 8877 8787 8776 8876 8786 8776 8876 8776 7766",
    "back": "8877 8777 8776 7776 7876 8776 7766 8776 7766 7666",
    "outside": "9887 9887 8877 8776 8776 8786 8776 8776 7766 7766",
    "inside": "8777 8776 7776 7766 7776 7766 7766 7666 7766 7666",
}
SHOES = {
    "front": "FFFF cccc", "back": "cFFc ccdc",
    "outside": "aFFc ddcc", "inside": "FFcc ccdc",
}


def draw_head(skin, unit):
    hair = PILOT["HAIR"] | HAIRSTYLES.get(unit, {})
    skin.panel("head", hair | {"front": FACES[unit]})
    if unit in HAIRSTYLES:
        fringes = {
            "armed_work_team": (".HHH.... HHHHH... HHHH....", "HHHH.... .HH....."),
            "militia": ("...HH... ..HHH... ..HHH...", "..HHH... ...H...."),
            "children_corps": (".HHH.... HHHHH... HHHHH...", "HHHHH... HH.HHH.. .H......"),
        }
        top, front = fringes[unit]
        skin.paint("hat", "top", top, (0, 5))
        skin.paint("hat", "front", front)
        return

    cloth = {key: skin.colors[key] for key in "01234"}
    skin.colors.update(palette("01234", CAPS[unit]))
    if unit == "guerrilla":
        skin.panel("hat", {
            "top": """
                23333322 34444432 34433332 34333221
                33433221 34333221 33322211 22211110
            """,
            "front": "23343321 34444432 44333321 22..1110",
            "right": "23333321 34444332 33333221 22112211 2.......",
            "left": "23333221 34433221 44332221 32211100 .....21. ......2.",
            "back": """
                23333221 34433221 33332221 22112211
                ....341. ...34321 ....231. .....10.
            """,
        })
    elif unit == "nekou_soldier":
        skin.panel("hat", {
            "top": PILOT["HAT_TOP"],
            "front": "23344332 44A33a21 33322221 11111110 2......1 1......0",
            "right": "23333332 34443321 33322221 23222211 321....1 21.....1 10......",
            "left": "23333221 34433221 33222211 32222211 2....321 .....211 ......10",
            "back": "22333221 23333221 33322221 23222211 32222221 22111110 10....10",
        })
    else:
        front = "13344331 234pW321 333pp221 10000001"
        if unit == "cook_squad_leader":
            front = "13344331 23A33a21 33332221 10000001"
        skin.panel("hat", PILOT["HAT_SIDES"] | {"top": PILOT["HAT_TOP"], "front": front})
    skin.colors.update(cloth)


def draw_body(skin, unit):
    walls = PILOT["TORSO_PANELS"]
    if unit in CIVILIAN_FRONTS:
        skin.panel("body", walls | {"front": CIVILIAN_FRONTS[unit],
                                    "top": "34444433 43ILlI32 33iLlI32 33333322"})
        skin.paint("jacket", "front", ".4....3. .34..32. ..32.2..")
        skin.paint("jacket", "back", ".44333.. ..332... .......2")
    elif unit == "nekou_soldier":
        skin.panel("body", walls | QUILT)
        skin.paint("jacket", "front", "Jjo..ojJ .JO.OJ.. ..3.2...")
        skin.paint("jacket", "front", "......a. .443.332 ..2...2.", (0, 3))
    else:
        skin.panel("body", walls | {"front": PILOT["TUNIC_FRONTS"]["balu"]})
        skin.paint("jacket", "front", ".310013. ..32.2.. ....1...")
        skin.paint("jacket", "front", "443.a332 332.122. .1...1..", (0, 3))
        skin.paint("jacket", "back", ".43332.. ..332... .....2..")


def draw_arms(skin, unit):
    if unit in ("medic", "messenger", "cook_squad_leader"):
        # The pilot's neutral sleeve panels leave the insignia to this module.
        PILOT["draw_soldier_arms"](skin, "japan")
    else:
        bare = {"militia": 4, "children_corps": 6}.get(unit, 2)
        for hand in ("right", "left"):
            inner = "left" if hand == "right" else "right"
            sides = {"front": "front", "back": "back", hand: "outside", inner: "inside"}
            arm, sleeve = f"{hand}_arm", f"{hand}_sleeve"
            for side, facing in sides.items():
                fabric = ARM_FACES[facing].split()[:12 - bare]
                if unit == "nekou_soldier":
                    fabric[2:8] = ("3322", "2111", "4332", "3322", "2111", "4332")
                    if facing in ("back", "inside"):
                        fabric[2:8] = ("3221", "1100", "3321", "3221", "1100", "3321")
                skin.paint(arm, side, " ".join(fabric + list(HANDS[facing][-bare:])))
                skin.paint(sleeve, side, CUFFS[facing], (0, 10 - bare))
            skin.paint(arm, "top", "4443 4443 4333 3322")
            skin.paint(arm, "bottom", "iiII iLLI illI IIII")
            skin.paint(sleeve, hand, ".443 .33.")
            skin.paint(sleeve, "top", ".44. .44. .33. ....")

    if unit in PUTTEES:
        skin.paint("left_sleeve", "left", "WPPW PPWW WWWP", (0, 1))
    if unit == "medic":
        skin.paint("left_sleeve", "front", "wwgw wggg wwgw", (0, 2))


def draw_legs(skin, unit):
    if unit in PUTTEES:
        skin.colors.update(palette("NnQq", PUTTEES[unit]))
        skin.colors.update(palette("1234", COLORS[unit][1]))
        PILOT["draw_soldier_legs"](skin, "balu")
        return

    shorts = unit == "children_corps"
    for hand in ("right", "left"):
        inner = "left" if hand == "right" else "right"
        sides = {"front": "front", "back": "back", hand: "outside", inner: "inside"}
        leg, outer = f"{hand}_leg", f"{hand}_trouser"
        for side, facing in sides.items():
            fabric = PANTS[facing].split()
            if shorts:
                skin_rows = ("LLlS", "lLlS", "iLlI") if side in ("front", hand) else ("llSS", "llSI", "IlSI")
                fabric[7:] = skin_rows
                skin.paint(outer, side, "8877 6666", (0, 5))
            else:
                skin.paint(outer, side, "8877 7666", (0, 8))
            skin.paint(leg, side, " ".join(fabric) + " " + SHOES[facing])
        skin.paint(leg, "top", "9887 8877 8777 7776")
        skin.paint(leg, "bottom", "cccc cccc ccdd cddd")
        skin.paint(outer, "front", ".9.. .8.. ..8.", (0, 1 if hand == "right" else 2))


def draw_sling(skin, front, back):
    skin.paint("jacket", "front", front)
    skin.paint("jacket", "back", back)
    skin.paint("jacket", "top", " ".join([front.split()[0]] * 4))


def draw_belt(skin, buckle):
    skin.paint("jacket", "front", buckle, (0, 7))
    skin.paint("jacket", "right", "Rbbr brrr rrrr", (0, 7))
    skin.paint("jacket", "left", "bbbr brrr rrrr", (0, 7))
    skin.paint("jacket", "back", "bRbbbbbr bbbbbbbr rrrrrrrr", (0, 7))


def draw_satchel(skin, medical):
    draw_sling(
        skin,
        ".vr..... .vu..... ..vu.... ..ur.... ...vu... ....vu.. ....ur.. .....vu.",
        ".....uv. .....uv. ....ur.. ....uv.. ...ur... ..uv.... ..uv.... .ur.....",
    )
    if medical:
        skin.paint("jacket", "back", ".OOoj... OgOOoj.. gggOoj.. OgOOJj.. joJJjj.. .jjjj...", (0, 6))
        skin.paint("jacket", "front", "....jOOj ....OOoj ....oaoj .....jjj", (0, 8))
        skin.paint("jacket", "left", "OOoo oOOj oooj jjjj", (0, 8))
    else:
        skin.paint("jacket", "front", "....zVVz ....Vuvz ....uavz .....zzz", (0, 8))
        skin.paint("jacket", "left", "Vuuu vVvz vuuz zzzz", (0, 8))
        skin.paint("jacket", "back", "zVVvvz.. VVVuuz.. zuzauz.. zvvuvz.. zzzzuz.. .zzzz...", (0, 6))


def draw_kit(skin, unit):
    if unit == "guerrilla":
        draw_sling(
            skin,
            ".Rr..... .ARr.... ..aRr... ...ARr.. ...aRb.. ....ARr. ....aRb. .....ARr ......ar",
            ".....rR. .....rR. ....rR.. ...rb... ..rR.... .rb..... rr......",
        )
        skin.paint("jacket", "front", ".....RRa .....bAb .....rrr", (0, 9))
        skin.paint("jacket", "left", "Rbbr bAbr rrrr", (0, 9))
    elif unit == "armed_work_team":
        draw_belt(skin, "bbRAabbr rbbarbbr rrrrrrrr")
        skin.paint("jacket", "front", ".f....f. fk....kd Rr....rR Rb....bR Ab....bA br....rb r......r", (0, 5))
        skin.paint("jacket", "back", "Rr....rR br....rb rb....br rb....br r......r", (0, 7))
        for hand in ("right", "left"):
            skin.paint("jacket", hand, "RbbR aRRa bbbr brrr rrrr", (0, 7))
        skin.paint("right_trouser", "front", "Rb.. br.. r...")
        skin.paint("left_trouser", "front", "..bR ..rb ...r")
    elif unit == "militia":
        draw_sling(
            skin,
            ".vr..... .vr..... ..vr.... ...vr... ...ur... ....vr.. .....vr. .....ur. ......vr",
            ".....kr. .....kd. ....kd.. ....kd.. ...kd... ...kd... ..kr.... ..Rb....",
        )
        skin.paint("jacket", "back", ".ARb.... .Rb..... rRb..... rr......", (0, 8))
    elif unit == "children_corps":
        skin.colors.update(palette("xXGY", "762f37 9f3b3e c54b45 e06a54"))
        skin.paint("jacket", "front", ".GY..GX. ..GYGX.. ..xYGx.. ..GXxG.. ..X..x.. .x......")
        skin.paint("jacket", "back", ".GGGGGX. ..GYGX.. ...GX... ...x....")
        skin.paint("jacket", "top", ".G....X. .G....X. .G....X. .G....X.")
    elif unit == "nekou_soldier":
        draw_belt(skin, "RbbRbbbr rbbArbbr rrrrrrrr")
    elif unit in ("medic", "messenger"):
        draw_satchel(skin, medical=unit == "medic")
    else:
        skin.paint("jacket", "front", "..J..j.. ..O..J.. ..OOoJ.. ..ooOJ.. ..ooJj.. ..oOOj..")
        skin.paint("jacket", "front", ".OooOOj. OoooooJj JOJJJJjj ooJJoojJ oojjjojJ JoJJJjjj", (0, 6))
        skin.paint("jacket", "right", "jjJO", (0, 8))
        skin.paint("jacket", "left", "Jjjj", (0, 8))
        skin.paint("jacket", "back", """
            .J....j. .J....j. ...Fkk..
            ..Fffk.. .FFffdk. Fffddfdk
            Ffdddddk kfddddkk .kdddkk.
            jjkkkkjj ...Jo... ..J..j..
        """)
        skin.paint("jacket", "top", ".J....j. .J....j. .J....j. .J....j.")


def make_skin(unit):
    cloth, pants, head, shoes = COLORS[unit]
    skin = PILOT["Skin"]("balu", 1)
    skin.colors.update(
        palette("01234", cloth) | palette("6789", pants) | palette("IiSlLhH", head)
        | BADGES | CANVAS | LINEN | LEATHER | {"g": "#a63a3b"}
    )
    draw_head(skin, unit)
    draw_body(skin, unit)
    draw_arms(skin, unit)

    # The pilot uses a/A as both leather and sole colors. Use the local shoe
    # shades only while painting the legs and the front welt.
    skin.colors.update(palette("dcFa", shoes))
    draw_legs(skin, unit)
    skin.colors.update(IRON | LEATHER)
    draw_kit(skin, unit)
    return skin.image


def save_preview(textures):
    with Image.open(PILOT["OUTPUT"] / "balu_soldier_64.png") as reference:
        columns = [(("八路军 · 试点", "Pilot · 8th Route Army"), reference.convert("RGBA"))]
    columns.extend((UNITS[unit], texture) for unit, texture in textures.items())
    views = (
        (("正面", "Front"), 0, 0),
        (("背面", "Back"), 180, 0),
        (("斜视 45°", "45° view"), 45, 15),
    )
    left, top, width, height, gap = 79, 91, 111, 179, 6
    sheet = Image.new("RGB", (left + len(columns) * (width + gap) + 11,
                             top + len(views) * (height + gap) + 10), PILOT["PAPER"])
    draw = ImageDraw.Draw(sheet)
    label = PILOT["label"]
    label(draw, (16, 10), "地方武装与后勤", "Local and support units", size=26, bold=True)
    label(draw, (17, 43), "BEATJAP   /   64 × 64", "BEATJAP   /   64 × 64", size=13, color=PILOT["MUTED"])
    for index, (name, texture) in enumerate(columns):
        x = left + index * (width + gap)
        label(draw, (x + width // 2, 66), *name, size=13, bold=True, anchor="mt")
        faces = list(PILOT["player_faces"](texture))
        for row, (view_name, yaw, pitch) in enumerate(views):
            y = top + row * (height + gap)
            if index == 0:
                label(draw, (17, y + height // 2 - 7), *view_name, size=13, color=PILOT["MUTED"])
            background = PILOT["GEAR_BG"] if index == 0 else PILOT["CARD"]
            draw.rounded_rectangle((x, y, x + width - 1, y + height - 1), radius=6, fill=background)
            draw.ellipse((x + 32, y + 168, x + width - 33, y + 173), fill=PILOT["SHADOW"])
            camera = PILOT["Camera"](yaw, pitch, 5.0, (width / 2, 169))
            view = PILOT["render"](faces, (width, height), camera)
            sheet.paste(view, (x, y), view)
    PREVIEW.parent.mkdir(exist_ok=True)
    PILOT["save_texture"](sheet, PREVIEW)


def main():
    textures = {unit: make_skin(unit) for unit in UNITS}
    for unit, texture in textures.items():
        PILOT["save_texture"](texture, OUTPUT / f"{unit}.png")
    save_preview(textures)
    print(f"Generated {len(textures)} skins and {PREVIEW.name}.")


if __name__ == "__main__":
    main()
