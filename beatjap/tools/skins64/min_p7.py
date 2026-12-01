"""Paint the P7 police and constables on the pilot's wide 64×64 Java UVs.

Run with python -I beatjap/tools/skins64/min_p7.py. Pass --north-china to
select the five-stripe armband for the same collaborationist texture slot.
Each grid is hand-painted at one character per texel.
"""

import argparse
import json
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "beatjap/src/main/resources/assets/beatjap/textures/entity/civilian"
LANG = ROOT / "_lang_fragment.json"
PREVIEW = ROOT / "_preview/gap_p7.png"

PARTS = run_path(str(HERE / "civilian_parts.py"))
PILOT = PARTS["PILOT"]
palette = PILOT["palette"]
new_skin = PARTS["new_skin"]
trousers = PARTS["trousers"]

WOOL = "24272c 353a43 464d57 565e69"
KHAKI = "675741 877351 a68e64 bca579"
OCCUPATION = "343d37 4a554d 606c60 768176"
NAVY = "222b39 2c3a50 3c4e65 4f627a"
COAT = "222a36 2d394a 3c4b60 506078"
SERVICE_GRAY = ("333937", "454e4c", "586160", "677170")
BLUE_BLACK = ("242933", "303a47", "3d4957", "4d5a66")
RED_WRAP = "562630 7e303c a44149 c15a59"

TRIM = (
    palette("vV", "22252a 43464a")
    | palette("uUj", "2e3237 393e45 4c5158")
    | palette("brR", "3b302b 594439 7a5d47")
    | palette("ad", "bd9c62 8f784f")
    | palette("snf", "92969a 686f78 c0c0b4")
    | palette("wB", "e6dec9 45617c")
)

# HISTORY_CHECK §D.10. The palettes describe the provisional game artwork.
ARMBANDS = {
    "wang": ("kkkk kQqk kQqk kqqk kkkk", "...k ...Q ...Q ...q ...k"),
    "north": ("RRRR YYYY BBBB WWWW kkkk", "...R ...Y ...B ...W ...k"),
}
ARMBAND_COLORS = palette("kQqRYBW", "262626 e3dfd2 c9c6b9 c8102e f2c200 1b3f94 f4f4f0")


def officer(tones, features, face, *, hair=None):
    skin = new_skin(tones)
    skin.colors.update(TRIM | palette("iIhH", features))
    skin.panel("head", PARTS["CROP"] | {"front": face} | (hair or {}))
    return skin


def peaked_cap(skin, cloth, badge, *, band="v", low=False):
    """Add a broad crown, dark band and a raised visor on the hat layer."""
    skin.colors.update(palette("0123", cloth))
    crown = {
        "top": "23333221 33333322 33333222 33332221 33222221 33222211 32222111 22221111",
        "front": "23333322 33333222 22222211",
        "right": "23333332 33333222 33222221",
        "left": "22222221 22221111 22111110",
        "back": "23333221 33322221 22222211",
    }
    skin.panel("head", crown)
    skin.panel("hat", crown | {
        "front": f".333322. 33333222 {band * 8} .VVVVVv.",
        "right": f".333333. 33333222 {band * 8} ......vv",
        "left": f".222222. 22221111 {band * 8} vv......",
        "back": f".333322. 33322221 {band * 8}",
    })
    skin.paint("hat", "front", badge, (3, 1 if low else 0))


def turban(skin):
    """Wrap the head with overlapping cloth folds and a low nape fold."""
    skin.colors.update(palette("0123", RED_WRAP))
    wraps = {
        "top": "23333221 33333322 33233321 32233321 33223221 23322221 33222211 22222111",
        "front": ".332221. 33302322 23330221 12233311 12....11",
        "right": ".333332. 33330122 33012332 30123322 12221111",
        "left": ".222221. 22221122 11223321 11233211 11011111",
        "back": ".333221. 33322221 32332221 23322111 11122110 ...11...",
    }
    for side in PARTS["WALLS"]:
        skin.paint("head", side, "12222211")
    skin.panel("hat", wraps)


def service_trousers(skin, cloth, *, tall_boots=False, gaiters=False):
    trousers(skin, cloth)
    if tall_boots:
        leather = {"front": "jUUu UUuv UUuv Uuuv jjUv uvvv",
                   "back": "UUuv Uuuv Uuuv uuuv Uuuv vvvv",
                   "outer": "UUUu jUUu jUuv UUuv Uuuv vvvv",
                   "inner": "Uuvv uuvv uuvv uuvv Uuvv vvvv"}
    else:
        leather = {"front": "jUUu uvvv", "back": "Uuuv vvvv",
                   "outer": "UUuv vvvv", "inner": "uuvv vvvv"}
    boot_top = 6 if tall_boots else 10
    for hand in PARTS["BODY_SIDES"]:
        inner = "left" if hand == "right" else "right"
        leg = f"{hand}_leg"
        for side, key in (("front", "front"), ("back", "back"), (hand, "outer"), (inner, "inner")):
            skin.paint(leg, side, leather[key], (0, boot_top))
        skin.paint(leg, "bottom", "uvvv vvvv vvvv vvvv")
        if gaiters:
            shin = f"{hand}_trouser"
            skin.paint(shin, "front", "juUu Ujju ..Uv", (0, 6))
            skin.paint(shin, hand, "jUUv UjUu .U..", (0, 6))


def tunic(skin, cloth, front):
    skin.colors.update(palette("0123", cloth))
    skin.panel("body", PARTS["TORSO"] | {"front": """
        333SS332 33301232 33320222 33220222
        33220221 33220221 32220221 32220221
        33220211 33220211 32220211 11111110
    """})
    skin.paint("jacket", "front", front)
    skin.paint("jacket", "back", ".33332.. ..22....")
    for hand in PARTS["BODY_SIDES"]:
        inner = "left" if hand == "right" else "right"
        sleeves = PARTS["SLEEVES"]
        skin.panel(f"{hand}_arm", {
            "front": sleeves["front"], "back": sleeves["back"],
            hand: sleeves["outer"], inner: sleeves["inner"],
            "top": sleeves["top"], "bottom": sleeves["bottom"],
        })
        skin.paint(f"{hand}_sleeve", "top", ".33. .32. .21.")
        skin.paint(f"{hand}_sleeve", "front", "3222 1101", (0, 8))
        skin.paint(f"{hand}_sleeve", hand, "3322 1100", (0, 8))
        skin.paint(f"{hand}_sleeve", "back", "3221 1110", (0, 8))


def dress_belt(skin, buckle, strap=None):
    if strap:
        light, mid = strap
        front = ["." * x + color + "." * (7 - x)
                 for x, color in enumerate((light, mid, light, mid, light, mid, mid, mid))]
        skin.paint("jacket", "front", " ".join(front))
        skin.paint("jacket", "back", " ".join(row[::-1] for row in front))
        skin.paint("jacket", "top", f"{mid}....... {light}....... {mid}....... {mid}.......")
    for side, rows in {"right": "rrrr bbbb", "left": "rrrb bbbb",
                       "front": f"rrr{buckle}rrr bbbbbbbb", "back": "rrrrrrrb bbbbbbbb"}.items():
        skin.paint("jacket", side, rows, (0, 8))


def republic_winter():
    skin = officer(("bd896e", "d5a284", "eabd9a", "9e6055"), "946b54 6d4f3e 26272d 3b383a", """
        HHHHHHhh HHHHHhhh HHHHhllH iHiLLhHi
        iEKLLEKi iLLLLlSi ilLMMllI IiLLLLiI
    """)
    service_trousers(skin, tuple(WOOL.split()), tall_boots=True)
    tunic(skin, WOOL, """
        ..3002.. .d3v2d.. ...0a... .33.22..
        .20.01.. ....d... ........ ....d...
    """)
    dress_belt(skin, "ad", "Rr")
    peaked_cap(skin, WOOL, "Bw wB")
    return skin.image


def republic_summer():
    skin = officer(("ad7b57", "cd976b", "e7b587", "9b5d45"), "96694b 6e503a 25282b 373536", """
        HHHHHhhh HHHHhhhh HLLHHhlH ihLLLLlI
        iKELLEKi iLLLLlSi ilLLMlli IiLLLLiI
    """, hair={"back": "HHHHhhhh HHHhhhhh HHHHHhhh HHHHhhhh HHHhhhhh iHHHHHhi iihhhiii IiiIIiiI"})
    service_trousers(skin, tuple(KHAKI.split()))
    tunic(skin, KHAKI, """
        ..3SS2.. .331221. ..2101.. ....a...
        333.322. 2d1.2d1. ....d... ....1...
    """)
    dress_belt(skin, "ad", "Rr")
    peaked_cap(skin, KHAKI, "Bw wB", band="1")
    return skin.image


def collaboration_police(region):
    skin = officer(("a97560", "c48d72", "dfac87", "8e554f"), "8d624e 62483d 252629 3e3734", """
        HHHHHHhh HHHHhhhh HhLLLllH IHiLLhHI
        IEKLLEKi iLLLLlli iLlMMLlI IIiLLiIi
    """, hair={"left": "hhhhhHHH hhhhHHHH hhhHHHHH hhiHHHHH ihlHhhhH hilHhhhh hilihhhh IIIihhhh"})
    service_trousers(skin, SERVICE_GRAY, tall_boots=True)
    tunic(skin, OCCUPATION, """
        ..2002.. ..d00d.. ...0s... ..3.32..
        ..1.01.. ...0s... ...01... ...0s...
    """)
    dress_belt(skin, "sn")
    peaked_cap(skin, OCCUPATION, ".d ad", low=True)
    outer, front = ARMBANDS[region]
    skin.colors.update(ARMBAND_COLORS)
    skin.paint("left_sleeve", "left", outer, (0, 2))
    skin.paint("left_sleeve", "front", front, (0, 2))
    return skin.image


def concession_tunic(skin, cloth):
    tunic(skin, cloth, """
        ..2002.. ..s00s.. .3.11.2. ..s11s..
        ...11... ..n11n.. ...11... ..n11n..
        ........ ........ ..s01n.. .221111.
    """)
    dress_belt(skin, "fn", "ns")
    # The striped left cuff is visible on both constables in Bristol BL04-86.
    for side, rows in {"front": "fsfs nsnn", "left": "sfsf nnsn", "back": "sfsf nnnn"}.items():
        skin.paint("left_sleeve", side, rows, (0, 8))


def chinese_constable():
    skin = officer(("c58c75", "dca78c", "eec2a2", "995b53"), "9f6f5b 775344 2a282a 433c39", """
        HHHHHHhh HHHHHhhh HHLLLllH iLhLLhii
        iEKLLEKi iLLLLlSi ilLLMllI IiLLLLiI
    """, hair={"right": "hhhHhhHH hhhhHHHH hhhhHHHH hHHHHiHh hhhHLHih hhHHLIhh hhHHLlii hhhIIiii"})
    service_trousers(skin, tuple(NAVY.split()), tall_boots=True, gaiters=True)
    concession_tunic(skin, NAVY)
    peaked_cap(skin, NAVY, ".s nf", low=True)
    return skin.image


def sikh_constable():
    skin = officer(("905337", "ae7147", "ca905e", "834f44"), "794735 56362f 211f22 37302e", """
        HHHHHHhh HHHHHhhh HLLLLllH ihLLLhhi
        IEKLlKEI HLLLlLlh HHhLLhHh hHHHHhhh
    """, hair={
        "right": "hhhHHHHH hhhhHHHH hhhhHHHH hHHHHiHh hhHHLHih hHHHLiHH hHHhhHHH hhHHHhhh",
        "left": "hhhhhHHH hhhhHHHH hhhHHHHH hhiHHHHH hhILhHHh HiILhHHh hHhIhHHh hhhhhhhh",
    })
    service_trousers(skin, BLUE_BLACK)
    concession_tunic(skin, COAT)
    for hand, front, back in (
        ("right", "3332 3322 3322 3222 1111", "3222 3222 3222 3221 1110"),
        ("left", "1221 1221 1221 1211 0110", "3322 3322 3322 3222 1110"),
    ):
        skin.panel(f"{hand}_leg", {"front": front, "back": back, hand: back})
        skin.paint(f"{hand}_trouser", "front", front.split()[-1], (0, 4))
        skin.paint(f"{hand}_trouser", hand, "1110", (0, 4))
    turban(skin)
    return skin.image


NAMES = (
    ("p7_republic_police_winter", "民国警察（黑呢冬装）", "Republic of China Police Officer (Winter)"),
    ("p7_republic_police_summer", "民国警察（卡其夏装）", "Republic of China Police Officer (Summer)"),
    ("p7_collaboration_police", "伪警察", "Collaborationist Police Officer"),
    ("p7_chinese_constable", "华捕", "Chinese Municipal Constable"),
    ("p7_sikh_constable", "印捕", "Sikh Municipal Constable"),
)


def save_language():
    fragment = json.loads(LANG.read_text(encoding="utf-8-sig")) if LANG.exists() else {}
    for language, index in (("zh_cn", 1), ("en_us", 2)):
        entries = fragment.setdefault(language, {})
        entries.update((f"entity.beatjap.{name[0]}", name[index]) for name in NAMES)
    output = json.dumps(fragment, ensure_ascii=False, indent=2) + "\n"
    if not LANG.exists() or LANG.read_text(encoding="utf-8") != output:
        LANG.write_text(output, encoding="utf-8", newline="\n")


def preview_faces(image):
    """Render every outer layer half a texel wider along each face normal."""
    parts = (
        ("head", "hat", (-4, 24, -4), (8, 8, 8)),
        ("body", "jacket", (-4, 12, -2), (8, 12, 4)),
        ("right_arm", "right_sleeve", (-8, 12, -2), (4, 12, 4)),
        ("left_arm", "left_sleeve", (4, 12, -2), (4, 12, 4)),
        ("right_leg", "right_trouser", (-4, 0, -2), (4, 12, 4)),
        ("left_leg", "left_trouser", (0, 0, -2), (4, 12, 4)),
    )
    uv = PILOT["skin_uv"](4)
    for base, outer, origin, size in parts:
        yield from PILOT["cube_faces"](origin, size, image, uv[base])
        yield from PILOT["cube_faces"](origin, size, image, uv[outer], inflate=0.5)


def save_preview(skins, region):
    sheet = Image.new("RGB", (1048, 909), PILOT["PAPER"])
    draw = ImageDraw.Draw(sheet)
    label, card = PILOT["label"], PILOT["player_card"]
    muted, rule = PILOT["MUTED"], PILOT["RULE"]
    label(draw, (32, 23), "警察與巡捕", "Police and constables", 32, True)
    label(draw, (34, 65), "P7 · 64×64 人形皮膚", "P7 · 64×64 humanoid skins", 15, color=muted)
    draw.line((32, 94, 1016, 94), fill=rule)
    draw.line((845, 104, 845, 792), fill=rule)

    with Image.open(OUT / "north_farmer_a.png") as farmer:
        reference = farmer.convert("RGBA")
    armband_labels = {"wang": ("汪偽區", "Wang regime"), "north": ("華北區", "North China")}
    columns = (
        (76, "民國警察", "Republican police", "黑呢冬裝", "Black wool uniform"),
        (230, "民國警察", "Republican police", "卡其夏裝", "Khaki uniform"),
        (384, "偽警察", "Collaborationist", *armband_labels[region]),
        (538, "華捕", "Chinese constable", "公共租界", "International Settlement"),
        (692, "印捕", "Sikh constable", "公共租界", "International Settlement"),
        (872, "華北農民", "North China farmer", "P1 對照", "P1 reference"),
    )
    views = ((138, 0, "正面", "Front"), (360, 180, "背面", "Back"), (582, 45, "斜 45°", "45°"))
    for (x, title, title_en, detail, detail_en), skin in zip(columns, (*skins, reference), strict=True):
        label(draw, (x + 72, 102), title, title_en, 17, True, anchor="mt")
        label(draw, (x + 72, 121), detail, detail_en, 13, color=muted, anchor="mt")
        faces = list(preview_faces(skin))
        for y, yaw, _, _ in views:
            card(sheet, x, y, faces, yaw)
    for y, _, title, title_en in views:
        label(draw, (23, y + 103), title, title_en, 14, color=muted, anchor="lm")

    draw.line((32, 811, 1016, 811), fill=rule)
    label(draw, (34, 837), "偽警察臂章 · 暫定", "Provisional armbands", 17, True)
    label(draw, (34, 865), "帽徽與臂章以色塊表現", "Badges are drawn as color blocks", 13, color=muted)
    for x, key in ((304, "wang"), (494, "north")):
        caption, caption_en = armband_labels[key]
        block = PILOT["pixel_grid"](ARMBANDS[key][0], ARMBAND_COLORS, 9)
        sheet.paste(block, (x, 833), block)
        label(draw, (x + 49, 855), caption, caption_en, 16, anchor="lm")
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(PREVIEW)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--north-china", action="store_true", help="use the North China armband")
    region = "north" if parser.parse_args().north_china else "wang"
    skins = (republic_winter(), republic_summer(), collaboration_police(region),
             chinese_constable(), sikh_constable())
    OUT.mkdir(parents=True, exist_ok=True)
    for (asset_id, _, _), skin in zip(NAMES, skins, strict=True):
        PILOT["save_texture"](skin, OUT / f"{asset_id}.png")
    save_language()
    save_preview(skins, region)
    print(f"Generated five P7 skins ({region} armband), language entries and gap_p7.png.")


if __name__ == "__main__":
    main()
