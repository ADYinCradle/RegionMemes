"""Draw the 64 px RI skins and their three-view sheet with the pilot tools.

    python -I beatjap/tools/skins64/ri.py
"""

import runpy
from pathlib import Path

from PIL import Image, ImageDraw


TOOLS = Path(__file__).resolve().parents[1]
ROOT = TOOLS.parents[1]
OUTPUT = TOOLS.parent / "src/main/resources/assets/beatjap/textures/entity/soldier/ri"
PREVIEW = ROOT / "_preview/skins64_ri.png"
PILOT = runpy.run_path(str(TOOLS / "skin_pilot.py"))

Skin = PILOT["Skin"]
palette = PILOT["palette"]
draw_soldier_head = PILOT["draw_soldier_head"]
draw_tunic = PILOT["draw_tunic"]
draw_soldier_arms = PILOT["draw_soldier_arms"]
draw_soldier_legs = PILOT["draw_soldier_legs"]

# Mount assignments for integration. The sheet shows the skin layers.
EQUIPMENT = {
    "ri_private": ["type90_helmet", "backpack_ri", "ammo_pouch_ri", "canteen"],
    "ri_sergeant": ["ammo_pouch_ri", "canteen"],
    "ri_lieutenant": [],
    "ri_colonel": [],
    "ri_general": [],
    "ri_machine_gunner": ["type90_helmet", "canteen"],
    "ri_gas_soldier": ["type90_helmet", "canteen"],
    "ri_sniper": ["canteen"],
    "ri_dog_handler": ["canteen"],
    "ri_kempeitai": [],
    "ri_tokko": [],
    "ri_miku": [],
}
SLIM_ARMS = {"ri_miku"}

PILOT_SKINS = {
    "ri_private": "ri_private_64.png",
    "ri_miku": "miku_uniform_nocap_64.png",
}
TITLES = {
    "ri_private": ("日军步兵", "Infantry"),
    "ri_sergeant": ("军曹", "Sergeant"),
    "ri_lieutenant": ("少尉", "Second lieutenant"),
    "ri_colonel": ("大佐", "Colonel"),
    "ri_general": ("中将", "Lieutenant general"),
    "ri_machine_gunner": ("机枪手", "Machine gunner"),
    "ri_gas_soldier": ("毒气兵", "Gas soldier"),
    "ri_sniper": ("狙击手", "Sniper"),
    "ri_dog_handler": ("军犬兵", "Dog handler"),
    "ri_kempeitai": ("宪兵", "Kempeitai"),
    "ri_tokko": ("特高课", "Tokko"),
    "ri_miku": ("军服初音", "Miku"),
}

# Cloth uses the pilot's existing fold grids. Each face has a distinct brow,
# eye and mouth placement in the central six texels of the pilot head.
PORTRAITS = {
    "ri_sergeant": (
        "483d2c 685638 857045 a38c56 bca46b",
        "28252a 453630 78573e 9d7854 302020 825149 ebd7b4 bd8560 e1b289 cf9c73",
        "KHLLHK EKLLKE LLLLLl LMMLll",
    ),
    "ri_lieutenant": (
        "3b3b2b 57563a 777348 96915d b3a773",
        "25262a 363336 72503b 977763 2b2425 985e53 f3dfc2 c89170 ecc29b dda582",
        "LhLLKL EKLLKE LLlLLl LlMLll",
    ),
    "ri_colonel": (
        "493c2d 665638 877147 a38e5e c1a975",
        "312825 513b2f 7b5941 a37b5a 312321 955747 f1dbb4 c88a67 e5b991 d5a079",
        "HhLLhH EKLLKE LLHHll LlMLll",
    ),
    "ri_general": (
        "363a2b 52533a 6e704a 8d8b59 aba475",
        "343235 645c52 806041 ac8f6e 2e2724 91564d f2dfbe c99a77 e4b992 d4a17d",
        "hHLLHh EKLLKE LLLLll LlMMll",
    ),
    "ri_machine_gunner": (
        "443d2a 625635 817245 a28b55 b9a568",
        "282829 393331 6b4431 98704c 2e2424 985a49 e4c6a4 b17d58 d6a37b c58f67",
        "HHLLKH KELLEK LLlLll LMMLll",
    ),
    "ri_gas_soldier": (
        "423f32 5c5642 7c7454 989068 b0a780",
        "25292c 393b36 71533d 9b775a 302721 90574b eed9b5 b98260 e0b18a cd9b74",
        "LHLLHL EKLLKE LLLlLl LlMLll",
    ),
    "ri_sniper": (
        "373b28 50543a 687148 858a56 a1a36b",
        "25282a 3c3830 6b4832 8b6648 2c241e 8b5143 e4c5a2 b47e59 d6a57d c28c65",
        "LHLLKL KELLKE LLlLll LMMlll",
    ),
    "ri_dog_handler": (
        "45412b 625b39 807747 9c8e59 b5a46f",
        "292629 483831 77513a 9f7a55 2e2423 9b5b4f f3ddbc c78a67 e8b68b d9a27c",
        "HLLLLH EKLLKE LLLLLl LMMlMl",
    ),
    "ri_kempeitai": (
        "403a2d 575039 756846 8d8053 aa996b",
        "29282d 3d3835 73513c a07a57 2a2125 8e534a ebd8b8 c48c69 e4b892 d5a47d",
        "hKLLKh EKLLKE LLLLLl LLMMll",
    ),
    "ri_tokko": (
        "453a31 625345 7b6856 99816b b6a08a",
        "29282a 3f3733 78563f a07b5d 292324 8b554c f2dec4 c78d69 e6be9c d6a683",
        "HKLLHK EKLLKE LLlLLl LMMlLl",
    ),
}

RANK_COLORS = palette("XYZVJP", "633632 854239 a25947 a4834f c8a263 ead18d")
KIT_COLORS = palette("xyzvuj", "292a27 383a36 51534a 696c5a 8f9279 aeb29b")

# Type 98 tabs. Each three-texel panel reads from the outer edge to the neck.
# Stars occupy separate brighter texels on the braid or red ground.
# U.S. War Department, TM 30-480 (1942), p. 82. AWM collection C965839.
RANK_TABS = {
    "private": "..Y .ZP .XY",
    "sergeant": "ZYY PVP XYY",
    "lieutenant": "VJJ VPV VJX",
    "colonel": "JPJ PXP VJV",
    "lieutenant_general": "VJJ PJP VVV",
}


def paint_rank(skin, rank):
    rows = RANK_TABS[rank].split()
    skin.paint("jacket", "front", " ".join(f"{row}..{row[::-1]}" for row in rows))


def draw_cap(skin, style):
    if style == "neck_flap":
        return

    for side, (x0, y0, x1, y1) in skin.uv["hat"].items():
        skin.clear("hat", side, (0, 0, x1 - x0, y1 - y0))

    if style == "field":
        skin.panel("hat", PILOT["HAT_SIDES"] | {
            "top": PILOT["HAT_TOP"],
            "front": "13344321 233AA321 22233221 .000000.",
        })
    elif style == "steel":
        skin.colors |= palette("56789", "423923 5d5032 796843 978058 b29a69")
        skin.panel("hat", {
            "top": """
                .667766. 67888776 78998877 78888776
                78887776 77777766 67766665 .666665.
            """,
            "front": ".788876. 78888766 788A8766 67777765 .555555.",
            "right": ".778876. 78887766 78877766 67777765 .555555.",
            "left": ".788766. 78877665 78777665 67776665 .555555.",
            "back": ".677766. 67777665 67776665 66666655 .555555.",
        })
    elif style == "fedora":
        skin.panel("hat", {
            "top": """
                ..yyyy.. .yzzzzx. yzzvvzyx yzyyzzxx
                yzzzzzyx yzzyzyxx .yyyyxx. ..xxxx..
            """,
            "front": ".zzvvzy. yzzvvzyx .yxxxxy. yyyyyyyx .xxxxxx.",
            "right": ".zyzzzy. yzzvvzyx .yxxxxy. yzyyyyyx .xxxxxx.",
            "left": ".zzzyyy. yzzzyyxx .yxxxxx. yyyyyyxx .xxxxxx.",
            "back": ".zzzyyy. yzzzyyxx .yxxxxx. yyyyyyxx .xxxxxx.",
        })
    else:
        skin.panel("hat", {
            "top": PILOT["HAT_TOP"],
            "front": "34444332 3ZZAZZX2 ZZJPJZXY .vzyyyx. .xxxxxx.",
            "right": "34443332 3ZZZZZX2 ZZZYZZXY .111110.",
            "left": "33333221 2ZZZZZX1 ZYZZYYXX .111110.",
            "back": "33333221 2ZZYZZY1 ZZYYZYXX .111110.",
        })
        if style == "general":
            skin.paint("hat", "front", ".JJPPJV.", (0, 3))


def uniform(unit, cap, rank="private"):
    cloth, face_colors, expression = PORTRAITS[unit]
    skin = Skin("japan", 1)
    skin.colors |= (palette("01234", cloth) | palette("hHiIKMESLl", face_colors)
                    | RANK_COLORS | KIT_COLORS)
    draw_soldier_head(skin, "japan")
    skin.paint("head", "front", expression, (1, 3))
    draw_cap(skin, cap)
    draw_tunic(skin, "japan")
    skin.clear("jacket", "front", (0, 0, 8, 3))
    skin.clear("jacket", "front", (0, 9, 3, 12))
    skin.paint("jacket", "front", "rrr", (0, 9))
    paint_rank(skin, rank)
    draw_soldier_arms(skin, "japan")
    draw_soldier_legs(skin, "japan")
    return skin


def tall_boots(skin, colors):
    skin.colors |= palette("5678", colors)
    fronts = "8765 8765 8775 8765 7765 7765 5665 5555"
    outer = "8765 7765 7675 7675 7675 7665 6765 5555"
    shadow = "7765 7665 7665 7655 7655 6655 5655 5555"
    for hand, inner in (("right", "left"), ("left", "right")):
        leg, overlay = f"{hand}_leg", f"{hand}_trouser"
        for side, rows in {"front": fronts, hand: outer, inner: shadow, "back": shadow}.items():
            skin.clear(overlay, side, (0, 4, 4, 12))
            skin.paint(leg, side, rows, (0, 4))
            skin.paint(overlay, side, "7876 6655", (0, 4))
        skin.paint(leg, "bottom", "5555 5555 5555 5555")
        skin.paint(overlay, "front", ".76. .55.", (0, 10))


def shoulder_belt(skin):
    skin.paint("jacket", "front", """
        ...Rb... ....Rb.. .....Rb. ......Rb ......bb
    """, (0, 3))
    skin.paint("jacket", "top", "Rb...... Rb...... Rb...... Rb......")
    skin.paint("jacket", "back", """
        ......Rb .....Rb. ....Rb.. ...Rb...
        ..Rb.... .Rb..... Rb...... b.......
    """)


def saber(skin):
    skin.paint("jacket", "front", "......bR ......rb .......b", (0, 9))
    skin.paint("jacket", "left", "Rrb. Rrb. bbr.", (0, 9))
    skin.paint("left_trouser", "front", "...a ...b ...c ...c ...c ...c ...a", (0, 0))
    skin.paint("left_trouser", "left", "aR.. br.. cc.. cc.. .cc. .cc. .ab.")


def sergeant():
    skin = uniform("ri_sergeant", "field", "sergeant")
    skin.paint("jacket", "front", "Rr...... Rr...... Rr...... ab......", (0, 3))
    skin.paint("jacket", "back", "......Rr ......Rr ......Rr ......Rb", (0, 2))
    skin.paint("jacket", "right", ".... RRr. Rbb. bbr. .rr.", (0, 7))
    return skin


def lieutenant():
    skin = uniform("ri_lieutenant", "field", "lieutenant")
    tall_boots(skin, "312923 43352a 654938 88644c")
    shoulder_belt(skin)
    # The glasses hang below two slim strap ends.
    skin.paint("jacket", "front", "..b..b.. ..D..D.. ..FyFz.. ..ADaz.. ..cccx..", (0, 2))
    saber(skin)
    return skin


def colonel():
    skin = uniform("ri_colonel", "service", "colonel")
    tall_boots(skin, "312520 493026 694639 88614b")
    shoulder_belt(skin)
    saber(skin)
    skin.paint("jacket", "front", ".....gwt .....rrr", (0, 3))
    return skin


def general():
    skin = uniform("ri_general", "general", "lieutenant_general")
    tall_boots(skin, "292825 393832 4c4740 696258")
    skin.paint("jacket", "front", ".....gwt .....gAt ....Arrr", (0, 3))
    skin.paint("jacket", "front", "bRRrbbb. bRbAabbr rrrrrrrr", (0, 7))
    return skin


def machine_gunner():
    skin = uniform("ri_machine_gunner", "steel")
    # The wide ammunition cases are cut across the chest and flank UVs.
    skin.paint("jacket", "front", """
        Rb....br Rb....br Rb....br
        RRr..Rbr AaR..aaR bRb..bbr bbR..bbr rrr..rrr
    """, (0, 3))
    skin.paint("jacket", "left", "Rrb. bbr. bbr. bbr. rr..", (0, 6))
    skin.paint("jacket", "right", ".rRR .rRb .rRb .rbb .rrr", (0, 6))
    skin.paint("jacket", "back", """
        Rb....br Rb....br Rb....br Rb....br Rb....br
        Rb....br Rb....br Rb....br
    """, (0, 1))
    skin.colors |= palette("5678", "4a3c2d 634e34 82693e a08751")
    skin.paint("jacket", "back", """
        ...RR... .888876. .787765. .566655.
        .677665. .677665. .566655. .555555.
    """, (0, 2))
    return skin


def gas_soldier():
    skin = uniform("ri_gas_soldier", "steel")
    # The facepiece is on the head base so it stays on with a separate helmet.
    skin.paint("head", "front", """
        .vzyvz.. yuuzuuzy yJuyJuyx .yzyzyy. ..zuyy.. ...xx...
    """, (0, 2))
    skin.clear("hat", "front", (0, 4, 8, 5))
    skin.paint("head", "left", "zzzzzzyy yyxxxxxx", (0, 4))
    skin.paint("head", "right", "yyzzzzzz xxxxxxyy", (0, 4))
    skin.paint("jacket", "front", """
        ..zy.... ...zy... ....zy.. .....zy. .....yzz
        .....uvu .....zvz .....zvz .....zvy ......xx
    """, (0, 1))
    skin.paint("jacket", "left", "yzy. uvzy vzyy vzyy vzyx xx..", (0, 5))
    skin.paint("jacket", "back", "......zy .....zy. ....zy.. ...zy... ..zy.... .zy..... zy......", (0, 0))
    return skin


def sniper():
    skin = uniform("ri_sniper", "field")
    skin.colors |= palette("56789", "3e482b 515a35 647247 788656 98a16d")
    skin.panel("hat", {
        "top": """
            ..77.... .7886... .88766.. ..66776.
            ...67765 ..a6665. .a.55... ........
        """,
        "front": "77...677 876.6788 66..6756 5.....56 ......5.",
        "left": """
            67766... 787765.. 8776655. 76675765
            .6578765 ..a7655. ....55..
        """,
        "back": """
            .677...6 67876.66 77667675 .6577665
            ..a6655. .a..55.. ........
        """,
    })
    skin.panel("jacket", {
        "top": "878...67 776..678 .65..766 .a...65.",
        "back": """
            .78..77. 788.6788 77667765 .6577665
            .a67675. a..655.. ...a.5.. ..a.....
        """,
        "front": """
            8.....77 7.....87 76....76 .65....6
            .a.....5 a.......
        """,
    })
    skin.paint("left_sleeve", "left", "788. 876. .675 .a65 ..a. .a..")
    skin.paint("left_sleeve", "back", "..76 .787 8766 .65. ..a.")
    skin.paint("right_sleeve", "right", ".78. 7786 .765 .65. .a..")
    skin.paint("right_sleeve", "back", "76.. 877. 776. .65. .a..")
    return skin


def dog_handler():
    skin = uniform("ri_dog_handler", "neck_flap")
    skin.colors |= palette("5678", "694c32 8d693b af8954 caa36b")
    # The coil is a single silhouette with a darker inner turn and brass clip.
    skin.paint("jacket", "front", """
        76...... .76..... ..5876.. ..78675. .78..67.
        .76.567. .76..67. ..7876.. ....A...
    """, (0, 2))
    skin.paint("jacket", "back", """
        .......7 ......76 .....76. ....76..
        ...76... ..76.... .76..... .5......
    """, (0, 0))
    skin.paint("jacket", "top", "76...... 76...... 76...... 76......")
    return skin


def kempeitai():
    skin = uniform("ri_kempeitai", "service", "sergeant")
    skin.colors |= palette("~!%", "ede6d2 d6cbb1 a89d89")
    skin.panel("left_sleeve", {
        "front": ".... .... .!~~ !~~~ !~~~ .%!!",
        "left": ".... .... ~ZZ~ ZgYZ ZYZZ !ZZ%",
        "back": ".... .... ~~!. ~!!% ~!!% !!%.",
    })
    skin.paint("jacket", "front", "......bR ......Ab ......bb .......r", (0, 8))
    skin.paint("jacket", "left", "RbR. bAb. bbr. brr. .rr.", (0, 7))
    return skin


def tokko():
    skin = uniform("ri_tokko", "fedora")
    skin.colors |= palette("56789", "343234 464044 5a5352 706563 e0d1b9")
    skin.panel("body", {
        "front": """
            43399333 34395332 33395522 33355221
            33225221 33222221 33212221 33212221
            33222221 32212221 32212211 11111110
        """,
        "top": "34444433 43099032 33000032 33333322",
    })
    for side, (x0, y0, x1, y1) in skin.uv["jacket"].items():
        skin.clear("jacket", side, (0, 0, x1 - x0, y1 - y0))
    skin.panel("jacket", {
        "front": """
            .4....3. 44....32 .43..32. .44322..
            ..43.2.. ...4.... ..y.2.y. 222x2221
            111z1110 ..y.2.y. ....2... ....1...
        """,
        "back": """
            .443333. 44433221 33322111 ....2...
            ....2... ....2... ....2... 22222221
            11111110
        """,
    })
    skin.paint("jacket", "right", "2222 1111", (0, 7))
    skin.paint("jacket", "left", "2221 1110", (0, 7))
    for hand, inner in (("right", "left"), ("left", "right")):
        leg, hem = f"{hand}_leg", f"{hand}_trouser"
        for side in PILOT["WALLS"]:
            skin.clear(hem, side, (0, 0, 4, 12))
            skin.paint(leg, side, "7665 7665 7765 7665 7665 7765 7765 7665 7665 6655 yyxx xxxx")
        skin.paint(leg, "bottom", "xxxx xxxx xxxx xxxx")
        front = "3331 3331 3321 3321 3220 111." if hand == "right" else "1322 1322 1232 1222 0221 .111"
        back = "1332 1332 1322 1322 0221 .111" if hand == "right" else "3321 3321 3221 3221 2210 111."
        skin.panel(hem, {
            "front": front,
            hand: "3322 3322 3222 3221 3221 1111",
            "back": back,
            inner: "2221 2221 2221 2211 2211 1110",
        })
    return skin


DRAW = {
    "ri_sergeant": sergeant,
    "ri_lieutenant": lieutenant,
    "ri_colonel": colonel,
    "ri_general": general,
    "ri_machine_gunner": machine_gunner,
    "ri_gas_soldier": gas_soldier,
    "ri_sniper": sniper,
    "ri_dog_handler": dog_handler,
    "ri_kempeitai": kempeitai,
    "ri_tokko": tokko,
}


def preview(skins):
    label = PILOT["label"]
    card_width, card_height = 132, 170
    column_step, row_step = 140, 178
    left, top = 90, 90
    columns = [(None, ("步兵试点", "Pilot infantry"), skins["ri_private"])]
    columns += [(unit, TITLES[unit], skin) for unit, skin in skins.items()]
    width = left + len(columns) * column_step + 9
    sheet = Image.new("RGB", (width, top + 3 * row_step + 9), PILOT["PAPER"])
    draw = ImageDraw.Draw(sheet)
    label(draw, (24, 19), "日军士兵皮肤 · 64 × 64", "RI soldier skins · 64 × 64", 25, True)

    views = (("正面", "Front", 0, 0), ("背面", "Back", 180, 0), ("斜 45°", "45°", 45, 12))
    for row, (cn, en, _, _) in enumerate(views):
        label(draw, (24, top + row * row_step + card_height // 2), cn, en,
              15, True, color=PILOT["MUTED"], anchor="lm")

    for column, (unit, title, skin) in enumerate(columns):
        x = left + column * column_step
        label(draw, (x + card_width // 2, 64), *title, 15, True, anchor="mt")
        faces = list(PILOT["player_faces"](skin, slim=unit in SLIM_ARMS))
        for row, (_, _, yaw, pitch) in enumerate(views):
            y = top + row * row_step
            color = PILOT["GEAR_BG"] if unit is None else PILOT["CARD"]
            draw.rounded_rectangle((x, y, x + card_width - 1, y + card_height - 1),
                                   radius=7, fill=color)
            camera = PILOT["Camera"](yaw, pitch, 4.68, (card_width / 2, 159))
            figure = PILOT["render"](faces, (card_width, card_height), camera)
            sheet.paste(figure, (x, y), figure)

    PREVIEW.parent.mkdir(exist_ok=True)
    PILOT["save_texture"](sheet, PREVIEW)


def main():
    skins = {}
    for unit in EQUIPMENT:
        target = OUTPUT / f"{unit}.png"
        if unit in PILOT_SKINS:
            source = PILOT["OUTPUT"] / PILOT_SKINS[unit]
            raw = source.read_bytes()
            with Image.open(source) as image:
                skins[unit] = image.convert("RGBA")
            if not target.is_file() or target.read_bytes() != raw:
                target.write_bytes(raw)
        else:
            skins[unit] = DRAW[unit]().image
            PILOT["save_texture"](skins[unit], target)

    preview(skins)
    print(f"Wrote {len(skins)} RI skins and {PREVIEW.name}.")


if __name__ == "__main__":
    main()
