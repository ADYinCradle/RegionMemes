"""Generate the four North China civilian skins, language entries and preview.

Run from the worktree root: python -I beatjap/tools/skins64/min_north.py
"""

import json
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "beatjap/src/main/resources/assets/beatjap/textures/entity/civilian"
PREVIEW = ROOT / "_preview/gap_p1.png"
LANG = ROOT / "_lang_fragment.json"

# Isolated Python leaves the script directory off sys.path.
PARTS = run_path(str(HERE / "civilian_parts.py"))
PILOT = PARTS["PILOT"]
new_skin = PARTS["new_skin"]
paint_head = PARTS["paint_head"]
hair_bun = PARTS["hair_bun"]
short_jacket = PARTS["short_jacket"]
cross_collar_gown = PARTS["cross_collar_gown"]
apron = PARTS["apron"]
trousers = PARTS["trousers"]
rolled_cuffs = PARTS["rolled_cuffs"]
cloth_shoes = PARTS["cloth_shoes"]
towel_headwrap = PARTS["towel_headwrap"]
felt_hat = PARTS["felt_hat"]
mending_patch = PARTS["mending_patch"]

INDIGO = PARTS["INDIGO"]
BLUE_GRAY = PARTS["BLUE_GRAY"]
EARTH = PARTS["EARTH"]
STONE = PARTS["STONE"]
CHARCOAL = PARTS["CHARCOAL"]
BLUE_BLACK = ("2e363d", "3b454f", "4b5862", "65727c")
EARTH_GRAY = ("443f39", "5d564c", "746c5e", "938772")
DRY_LINEN = ("625d53", "81796d", "a19886", "bcb29e")
WARM_SKIN = ("ba866e", "dfa989", "edbe9b", "aa7365")


def farmer_a():
    skin = new_skin()
    paint_head(skin)
    trousers(skin, EARTH_GRAY)
    short_jacket(skin, INDIGO)
    rolled_cuffs(skin, EARTH_GRAY)
    cloth_shoes(skin)
    towel_headwrap(skin)
    mending_patch(skin, "left_leg", "front", (0, 3), EARTH)
    return skin.image


def farmer_b():
    skin = new_skin(("ad785d", "cf9873", "e7b487", "995f56"))
    paint_head(skin)
    trousers(skin, BLUE_BLACK)
    short_jacket(skin, EARTH)
    rolled_cuffs(skin, BLUE_BLACK)
    cloth_shoes(skin)
    felt_hat(skin, CHARCOAL)
    mending_patch(skin, "right_arm", "back", (1, 5), EARTH_GRAY)
    mending_patch(skin, "left_leg", "front", (1, 3), BLUE_GRAY)
    return skin.image


def farmwife_a():
    skin = new_skin(WARM_SKIN)
    paint_head(skin, tied_hair=True)
    trousers(skin, CHARCOAL)
    cross_collar_gown(skin, BLUE_GRAY)
    cloth_shoes(skin)
    apron(skin, EARTH)
    hair_bun(skin)
    mending_patch(skin, "left_trouser", "front", (0, 2), EARTH_GRAY)
    return skin.image


def farmwife_b():
    skin = new_skin()
    paint_head(skin, tied_hair=True)
    trousers(skin, STONE)
    cross_collar_gown(skin, EARTH)
    cloth_shoes(skin)
    apron(skin, INDIGO)
    towel_headwrap(skin, DRY_LINEN)
    mending_patch(skin, "left_arm", "left", (1, 5), EARTH_GRAY)
    return skin.image


SAMPLES = (
    ("north_farmer_a", "华北农民", "North China Farmer", "农民 A", "Farmer A", "靛蓝短褂", "Indigo jacket", farmer_a),
    ("north_farmer_b", "华北农民", "North China Farmer", "农民 B", "Farmer B", "土褐短褂", "Earth-brown jacket", farmer_b),
    ("north_farmwife_a", "华北农妇", "North China Farm Woman", "农妇 A", "Farm woman A", "灰蓝大褂", "Slate gown", farmwife_a),
    ("north_farmwife_b", "华北农妇", "North China Farm Woman", "农妇 B", "Farm woman B", "土褐大褂", "Earth-brown gown", farmwife_b),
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


def save_preview(skins):
    sheet = Image.new("RGB", (922, 818), PILOT["PAPER"])
    draw = ImageDraw.Draw(sheet)
    label, card = PILOT["label"], PILOT["player_card"]
    muted = PILOT["MUTED"]
    label(draw, (30, 23), "华北平民", "North China civilians", 32, True)
    label(draw, (32, 66), "64×64 人形皮肤", "64×64 humanoid skins", 15, color=muted)
    draw.line((32, 94, 893, 94), fill=PILOT["RULE"])

    with Image.open(PILOT["OUTPUT"] / "balu_soldier_64.png") as soldier:
        reference = soldier.convert("RGBA")
    columns = [(x, *sample[3:7], skin) for x, sample, skin in
               zip((104, 260, 416, 572), SAMPLES, skins, strict=True)]
    columns.append((750, "试点对照", "Pilot reference", "八路军战士", "Eighth Route Army", reference))
    views = ((139, 0, "正面", "Front"), (361, 180, "背面", "Back"), (583, 45, "斜 45°", "45°"))
    draw.line((733, 105, 733, 792), fill=PILOT["RULE"])

    for x, title, title_en, detail, detail_en, skin in columns:
        label(draw, (x + 72, 103), title, title_en, 17, True, anchor="mt")
        label(draw, (x + 72, 122), detail, detail_en, 13, color=muted, anchor="mt")
        # Pilot renderer uses the vanilla 0.5 head and 0.25 clothing offsets per face.
        faces = list(PILOT["player_faces"](skin))
        for y, yaw, _, _ in views:
            card(sheet, x, y, faces, yaw)

    for y, _, title, title_en in views:
        label(draw, (31, y + 103), title, title_en, 15, color=muted, anchor="lm")
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(PREVIEW)


def main():
    skins = [sample[-1]() for sample in SAMPLES]
    OUT.mkdir(parents=True, exist_ok=True)
    for sample, skin in zip(SAMPLES, skins, strict=True):
        PILOT["save_texture"](skin, OUT / f"{sample[0]}.png")
    save_language()
    save_preview(skins)
    print("Generated four North China civilian skins, language entries and gap_p1.png.")


if __name__ == "__main__":
    main()
