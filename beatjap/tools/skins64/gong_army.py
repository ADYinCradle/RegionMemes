"""Draw the Eighth Route Army and New Fourth Army skins from the 64px pilot.

Run with Python 3.10+ and Pillow: python -I beatjap/tools/skins64/gong_army.py
Each grid is painted at texture resolution, with transparent dots on outer layers.
"""

from dataclasses import dataclass
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw


TOOLS = Path(__file__).resolve().parents[1]
PILOT = run_path(str(TOOLS / "skin_pilot.py"))
OUTPUT = TOOLS.parent / "src/main/resources/assets/beatjap/textures/entity/soldier/gong"
PREVIEW = TOOLS.parents[1] / "_preview/skins64_gong_army.png"
PILOT_SKIN = PILOT["OUTPUT"] / "balu_soldier_64.png"

# The holster, map case and binoculars have no attachment IDs. Their details
# are painted into the jacket. These lists describe the separate pieces only.
EQUIPMENT = {
    "balu_soldier": [],
    "balu_squad_leader": ["ammo_pouch_cn"],
    "balu_platoon_leader": ["canteen"],
    "balu_captain": [],
    "balu_regiment_commander": [],
    "balu_division_commander": [],
    "balu_army_commander": [],
    "n4a_soldier": ["canteen"],
    "n4a_captain": [],
}

NAMES = {
    "balu_soldier": ("八路军战士", "Rifleman"),
    "balu_squad_leader": ("班长", "Squad leader"),
    "balu_platoon_leader": ("排长", "Platoon leader"),
    "balu_captain": ("连长", "Company CO"),
    "balu_regiment_commander": ("团长", "Regiment CO"),
    "balu_division_commander": ("师长", "Division CO"),
    "balu_army_commander": ("总部首长", "HQ commander"),
    "n4a_soldier": ("新四军战士", "Rifleman"),
    "n4a_captain": ("新四军连长", "Company CO"),
}


@dataclass(frozen=True)
class Uniform:
    cloth: str  # Dark seam through lit shoulder, in the pilot's 0–4 order.
    complexion: str  # Hair pair, then face contour, shade, highlight, midtone and lip.
    wraps: str
    face: str
    sun_badge: bool = True


UNIFORMS = {
    "balu_squad_leader": Uniform(
        "373c38 505852 68746b 828d80 9ca597",
        "252324 3b312d 866043 b78360 e6be91 d3a477 885047",
        "c4b594 ad9e7d 706850 8d8062",
        "HHHHhHHH HhHHHHhH HLHLLllH IKhLLKKI iEKLLEKi iLLLllli iLLMMllI IiiLliIi",
        sun_badge=False,
    ),
    "balu_platoon_leader": Uniform(
        "3b4037 555d51 707969 89927e a3ab97",
        "262627 383439 795c45 b6896e edc7a1 d7aa88 8e5950",
        "beb494 a69e80 6c6652 878061",
        "hHHHhhHH HHhHHHHH HHLlllHH ILLLLKhI iEKLlEKi iLLLLlli iLLlMllI IIiLliIi",
    ),
    "balu_captain": Uniform(
        "303833 454f47 5e6a5c 788372 949e89",
        "242527 353031 7c5541 b1785b e0b08b cd9975 8d5047",
        "aea586 9b9275 625f4b 7d765b",
        "HHHHHHhH hHHHHhHH HHLLLLlH IHKKlKHI iLEKlEKi iLLLLlli iLLMMllI IIillIIh",
    ),
    "balu_regiment_commander": Uniform(
        "333b3b 4a5552 646f6a 7e8980 98a298",
        "292b2a 4a4139 886148 b78664 efc294 dbae85 92594b",
        "a1977d 88856c 535248 6c6959",
        "HHHHhHHH HhHHHhHH HHLLLlHH IHKLlHhI iEKLLEKi iLLLLlIi iLlMMllI IIIllIIh",
    ),
    "balu_division_commander": Uniform(
        "2b3539 404e51 566568 707d7b 8a9690",
        "27282b 474144 806149 ae8568 e0c09d caac8c 896057",
        "a3987c 8b8166 5b5746 706a55",
        "HHHHHHHH HHhhhHHH HLLLLllH IHKKlKHI iLEKlKEi iLLLLlIi iLLMMlII IIIiiIIh",
    ),
    "balu_army_commander": Uniform(
        "292f2f 3b4542 515c56 68746b 838d80",
        "272729 4e4947 825c45 ae7e60 e0ad86 ca9874 85534c",
        "a3987c 8b8166 5b5746 706a55",
        "HHHHHHhH HHhHHhHH HHLLLLlH IHhLlHHI iLKKlKEi iLLLLlli iLLLMlII IIIllIIh",
    ),
    "n4a_soldier": Uniform(
        "293a47 43596d 5b748b 7992a8 9bafbf",
        "28272a 433334 916347 c08869 f2caa3 e1ac82 98564a",
        "bfc6bf a3ada8 63747a 81918f",
        "HHHhHHhH HhHHHHHH HLLLllHH IKhLlHHI iEKLKEKi iLLLLLli iLLMMllI IiiLlIIh",
        sun_badge=False,
    ),
    "n4a_captain": Uniform(
        "24313f 354b62 4c647e 697f98 869db1",
        "22242a 35353d 7c5848 b27f63 e8bd9a cfa383 884f4e",
        "aeb8b6 929f9d 596974 747f84",
        "HHHHhhHH HHHhHHHH HHHLLllH IHKKlKhI iLEKLKEi iLLLLlIi iLlMlllI IIiLliIh",
    ),
}

INSIGNIA = {"W": "#F4F4F0", "B": "#2A3F9A", "U": "#1F3C88", "V": "#26272B"}
BALU_ARMBAND = "WUUW WUWW WWUW"
N4A_ARMBAND = "WWVW WVWW WVVW"

FIELD_FRONT = """
    .310013. ..32.2.. ....1...
    443.a332 332.122. .1...1.. ....a...
    Rbbbbbbb bRbAacbr rrrrrrrr ....1... ....1...
"""
SERVICE_FRONT = """
    .410013. .321.23. ..1.1...
    433.a332 323.122. .1...1.. ....a...
    RRbbbbbb bbbAacbr rrrrrrrr 32..1.21 .1....1.
"""
COAT_FRONT = """
    .410014. .342243. ..31.13.
    ..a..a.. ..2..1.. ..a..a.. .332.221
    ..a..a.. ..2..1.. ..a..a.. .211.110 11111110
"""

# Each piece follows the folds or seams of the underlying jacket. Front and
# back shoulder straps meet on the same top texels of the outer torso.
FIELD_SLING = {
    "front": "Rb...... .Rr..... ..br.... ...Rb... ....br.. .....Rb. ......br",
    "back": "......Rb .....br. ....Rb.. ...br... ..Rb.... .br..... Rb......",
    "top": "Rb...... Rb...... Rb...... Rb......",
}
OFFICER_SLING = {
    "front": "......Rb .....Rb. .....br. ....Rc.. ...Rb... ..Rb.... .br.....",
    "back": "Rb...... .Rb..... .br..... ..br.... ...Rb... ....Rb.. .....br.",
    "top": "......Rb ......Rb ......Rb ......Rb",
}
CANVAS_SLING = {
    "front": "Nn...... .Nq..... ..nq.... ...Nq... ....nq.. .....Nq. ......nq",
    "back": "......Nn .....nq. ....nq.. ...Nq... ..nq.... .Nq..... nq......",
    "top": "Nn...... Nn...... Nn...... Nn......",
}

# Offset on a single face, these motifs continue onto the neighboring UV side.
HOLSTER_FRONT = ".D. .DA .aR aRb aRb bRr brr"
HOLSTER_SIDE = "D... AR.. Rb.. Rbr. Rbr. Rbr. rr.."
MAP_COLORS = {"x": "#5D4B39", "y": "#806A4E", "z": "#A58C62", "Z": "#C6AB79"}
MAP_FRONT = "ZZzy zzzx yayx yzzx xxxx"
MAP_SIDE = "yzx. yzx. xyz. xyz. xxy."
BINOCULARS = """
    .D....D. ..D..D.. ..d..d.. .dF..Fd.
    .dFddFd. .DFDDFD. .Dd..dD.
"""
BOOTS = {
    "front": "puup uupp uupp vuup vupp pvvv uupp",
    "back": "uupp uuup uppp uppp uupp vupp pppp",
    "outer": "vuup vuup vupp uppp vupp vupp pppp",
}
BOOT_COLORS = {"o": "#252629", "p": "#323234", "u": "#464547", "v": "#65605A"}

PLAYER_PARTS = (
    ("head", "hat", (-4, 24, -4), (8, 8, 8)),
    ("body", "jacket", (-4, 12, -2), (8, 12, 4)),
    ("right_arm", "right_sleeve", (-8, 12, -2), (4, 12, 4)),
    ("left_arm", "left_sleeve", (4, 12, -2), (4, 12, 4)),
    ("right_leg", "right_trouser", (-4, 0, -2), (4, 12, 4)),
    ("left_leg", "left_trouser", (0, 0, -2), (4, 12, 4)),
)
PREVIEW_PARTS = {"ammo_pouch_cn": "ammo_pouch", "canteen": "canteen"}


def paint_armband(skin, new_fourth=False):
    skin.paint("left_sleeve", "left", N4A_ARMBAND if new_fourth else BALU_ARMBAND, (0, 2))


def paint_soldier_armband(reference):
    """Replace the pilot's wraparound patch while preserving every other texel."""
    sleeve = PILOT["Skin"]("balu", 1)
    sleeve.colors |= INSIGNIA
    # Both outfits share the same sleeve folds. This version has no insignia.
    PILOT["draw_soldier_arms"](sleeve, "japan")
    paint_armband(sleeve)
    image = reference.copy()
    for side in ("front", "left", "back"):
        x0, y0, x1, _ = sleeve.bounds("left_sleeve", side)
        old_patch = (x0, y0 + 1, x1, y0 + 10)
        image.paste(sleeve.image.crop(old_patch), old_patch)
    return image


def paint_head(skin, uniform):
    PILOT["draw_soldier_head"](skin, "balu")
    skin.paint("head", "front", uniform.face)
    skin.paint("hat", "front", "13344331 23433321 33332221 10000001")
    if uniform.sun_badge:
        skin.paint("hat", "front", "BW BB", (3, 1))
    else:
        skin.paint("hat", "front", "A3A", (2, 2))


def paint_tunic(skin, unit):
    body = PILOT["TORSO_PANELS"] | {"front": PILOT["TUNIC_FRONTS"]["balu"]}
    skin.panel("body", body)
    if unit == "balu_army_commander":
        skin.panel("jacket", {
            "front": COAT_FRONT,
            "right": "..32 ..2. .... .... .... .... .... .... .... .... .21. 1110",
            "left": ".21. ..1. .... .... .... .... .... .... .... .... .11. 1110",
            "back": """
                ..11.... ...1.... ...1.... ...1.... ...1.... ...1....
                ...1.... 33222221 22111110 ...1.... .321..21 11111110
            """,
        })
        return

    field = unit in {"balu_squad_leader", "balu_platoon_leader", "n4a_soldier"}
    skin.paint("jacket", "front", FIELD_FRONT if field else SERVICE_FRONT)
    belts = {"right": "RbRb rrbr rrrr", "left": "bbrb brbr rrrr", "back": "bbRbbbbb bRbbbbbr rrrrrrrr"}
    for side, belt in belts.items():
        skin.paint("jacket", side, belt, (0, 7))

    if unit == "balu_squad_leader":
        skin.panel("jacket", FIELD_SLING)
        skin.paint("jacket", "front", "n....... .n...... ..n..... ...n.... ....n...", (0, 1))
    elif unit == "balu_platoon_leader":
        skin.paint("jacket", "front", HOLSTER_FRONT, (5, 5))
        skin.paint("jacket", "left", HOLSTER_SIDE, (0, 5))
    elif unit == "balu_captain":
        skin.panel("jacket", OFFICER_SLING)
        skin.paint("jacket", "front", ".D. AR. bRa rbR rbR rrb", (0, 6))
        skin.paint("jacket", "right", "...D ..bR ..bR ..rR ..rR ..rr", (0, 6))
    elif unit == "balu_regiment_commander":
        skin.panel("jacket", CANVAS_SLING)
        skin.colors |= MAP_COLORS
        skin.paint("jacket", "front", MAP_FRONT, (4, 7))
        skin.paint("jacket", "left", MAP_SIDE, (0, 7))
    elif unit == "balu_division_commander":
        skin.paint("jacket", "front", BINOCULARS, (0, 1))
    elif unit == "n4a_soldier":
        skin.panel("jacket", CANVAS_SLING)
    elif unit == "n4a_captain":
        skin.panel("jacket", OFFICER_SLING)
        skin.paint("jacket", "front", "Rb. .r. .r.", (0, 5))


def paint_legs(skin, unit):
    PILOT["draw_soldier_legs"](skin, "balu")
    if unit not in {"balu_division_commander", "balu_army_commander"}:
        return

    skin.colors |= BOOT_COLORS
    for hand, inner in (("right", "left"), ("left", "right")):
        leg, shell = f"{hand}_leg", f"{hand}_trouser"
        for side, rows in {"front": BOOTS["front"], "back": BOOTS["back"],
                           hand: BOOTS["outer"], inner: BOOTS["back"]}.items():
            skin.clear(shell, side, (0, 5, 4, 12))
            skin.paint(leg, side, rows, (0, 5))
            skin.paint(shell, side, "puu. ...p", (0, 5))
        skin.paint(leg, "bottom", "pppp pppp ppoo pooo")
        if unit == "balu_army_commander":
            skin.paint(leg, "front", "3332 3322 2221 1100")
            skin.paint(leg, "back", "3322 3222 2221 1100")
            skin.paint(leg, hand, "3332 3222 2221 1100")
            for side in ("front", "back", hand):
                skin.clear(shell, side, (0, 0, 4, 4))
                skin.paint(shell, side, "..2. .21. 1110", (0, 1))


def make_skin(unit, uniform):
    skin = PILOT["Skin"]("balu", 1)
    palette = PILOT["palette"]
    skin.colors |= (palette("01234", uniform.cloth) | palette("hHIiLlM", uniform.complexion)
                    | palette("NnQq", uniform.wraps) | INSIGNIA)
    paint_head(skin, uniform)
    paint_tunic(skin, unit)
    PILOT["draw_soldier_arms"](skin, "japan")
    paint_armband(skin, unit.startswith("n4a_"))
    paint_legs(skin, unit)
    return skin.image


def preview_faces(image, parts):
    uv = PILOT["skin_uv"](4)
    cube_faces = PILOT["cube_faces"]
    for base, outer, origin, size in PLAYER_PARTS:
        yield from cube_faces(origin, size, image, uv[base])
        yield from cube_faces(origin, size, image, uv[outer], inflate=0.5)
    for part in parts:
        yield from PILOT["equipment_faces"](PREVIEW_PARTS[part], mounted=True)


def save_preview(reference, skins):
    columns = [("试点基准", "Pilot reference", reference, ())]
    columns += [(*NAMES[unit], image, EQUIPMENT[unit]) for unit, image in skins.items()]
    left, step, top, row_step = 76, 151, 121, 219
    sheet = Image.new("RGB", (left + step * len(columns) + 13, top + 3 * row_step + 1), PILOT["PAPER"])
    draw = ImageDraw.Draw(sheet)
    label = PILOT["label"]
    label(draw, (24, 17), "八路军与新四军 · 64×64 士兵皮肤", "Eighth Route Army & New Fourth Army · 64×64 skins", 28, True)
    for first, count, cn, en, color in (
        (0, 1, "试点", "Pilot", "#7E8A90"),
        (1, 7, "八路军", "Eighth Route Army", "#68766C"),
        (8, 2, "新四军", "New Fourth Army", "#587287"),
    ):
        x = left + step * first
        label(draw, (x + 2, 57), cn, en, 17, True)
        draw.line((x, 83, x + count * step - 8, 83), fill=color, width=2)
    for row, (cn, en) in enumerate((("正面", "Front"), ("背面", "Back"), ("左斜 45°", "Left 45°"))):
        label(draw, (66, top + row * row_step + 100), cn, en, 13, color=PILOT["MUTED"], anchor="rm")
    for col, (cn, en, image, parts) in enumerate(columns):
        x = left + col * step
        label(draw, (x + 72, 93), cn, en, 13, True, anchor="mt")
        faces = list(preview_faces(image, parts))
        for row, yaw in enumerate((0, 180, 45)):
            PILOT["player_card"](sheet, x, top + row * row_step, faces, yaw)
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(PREVIEW)


def main():
    with Image.open(PILOT_SKIN) as image:
        reference = image.convert("RGBA")
    skins = {"balu_soldier": paint_soldier_armband(reference)}
    skins.update((unit, make_skin(unit, uniform)) for unit, uniform in UNIFORMS.items())
    for unit, image in skins.items():
        PILOT["save_texture"](image, OUTPUT / f"{unit}.png")
    save_preview(reference, skins)
    print(f"Generated {len(skins)} skins and {PREVIEW.name}")


if __name__ == "__main__":
    main()
