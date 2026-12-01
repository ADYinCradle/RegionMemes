"""Generate the workshop's 16×16 ammunition icons and item models."""

import json
from dataclasses import dataclass
from pathlib import Path
from textwrap import dedent

from PIL import Image, ImageDraw, ImageFont


WORKTREE = Path(__file__).resolve().parents[2]
ASSETS = WORKTREE / "beatjapgun/src/main/resources/assets/beatjapgun"
SIZE = 16
SCALE = 8

# Dark contours with brass, copper, blued steel and painted steel ramps.
# Every pixel is placed by hand, so generation needs no randomness.
PALETTE = {
    "o": "#392d25", "b": "#88613d", "m": "#c1945a",
    "g": "#e0b674", "h": "#f5d68f",
    "r": "#88503d", "c": "#b96f50", "a": "#e29c70",
    "d": "#303735", "s": "#48565a", "t": "#667c80",
    "l": "#9baaab", "w": "#ced0b7",
    "k": "#50533a", "v": "#747954", "j": "#a1a47a",
}


@dataclass(frozen=True)
class Icon:
    id: str
    zh: str
    en: str
    label: str
    art: str


ROUNDS = (
    Icon("ammo_792x57_mauser", "7.92×57 毛瑟步枪弹", "7.92×57mm Mauser Rifle Round",
         "7.92x57 Mauser", """
        ............o
        ...........oco
        ..........oaco
        .........oaccro
        ........oaccrro
        .......oaccrro
        ......ohmorro
        .....ohgmboo
        ....ohggmbo
        ...ohggmbo
        ..ohggmbo
        .ogbgmbo
        obmbmbo
        .obmbo
        ..obo
        ...o
    """),
    Icon("ammo_65x50_arisaka", "6.5×50 有坂步枪弹", "6.5×50mm Arisaka Rifle Round",
         "6.5x50 Arisaka", """
        .............o
        ............owo
        ...........olto
        ..........olsto
        .........oltso
        ........ogtso
        .......ohmoo
        ......ohgmo
        .....ohgmbo
        ....ohgmbo
        ...ohgmbo
        .oohgmbo
        oghombo
        .ogmbo
        ..obo
        ...o
    """),
    Icon("ammo_763_mauser", "7.63 毛瑟手枪弹", "7.63mm Mauser Pistol Round",
         "7.63 Mauser", """
        .........oo
        ........oaco
        .......oaccro
        ......oaccroo
        .....ogorro
        ....ohgboo
        ...ohggbo
        ..ohgmbo
        .ogogbo
        obmgbo
        .obbo
        ..oo
    """),
    Icon("ammo_8x22_nambu", "8×22 南部手枪弹", "8×22mm Nambu Pistol Round",
         "8x22 Nambu", """
        ........ooo
        .......owlto
        ......olttsdo
        .....ohossdo
        ....ohgmbdo
        ...ohggmboo
        ..ohggmbo
        .ohggmbo
        obobmbo
        .ogmbo
        ..obo
        ...o
    """),
    Icon("ammo_45_acp", ".45 ACP 手枪弹", ".45 ACP Pistol Round",
         ".45 ACP", """
        .......ooo
        .....ooacco
        ....oahaccrro
        ...ohoaccrrro
        ..ohgmoorrro
        .ohggmmbooo
        ohggmmmbbo
        obbgmmbbbo
        .ohobbboo
        ..ogmboo
        ...ooo
    """),
)

FEED_DEVICES = (
    Icon("mauser_5_round_clip", "毛瑟 5 发桥夹", "Mauser 5-Round Stripper Clip",
         "Mauser 5-round clip", """
        .............o
        ..........o.or
        .......o.oraoro
        ....o.oraorcoho
        .o.oraorcohmoho
        oraorcohmohboho
        orcohmohbohboho
        ohmohbohbohbotd
        ohbohbohbotsltd
        ohbohbotslttssd
        ohbotslttssddd
        otslttssddd
        dttssddd
        .dddd
    """),
    Icon("arisaka_5_round_clip", "有坂 5 发桥夹", "Arisaka 5-Round Stripper Clip",
         "Arisaka 5-round clip", """
        .............d
        ..........d.dl
        .......d.dl.dtd
        ....d.dl.dtdomo
        .d.dl.dtdomoobo
        dl.dtdomooboogo
        dtdomooboogombb
        omooboogombbgbo
        oboogombbgbbbbo
        oombbgbbbbooo
        obghmbbooo
        obmbooo
        .ooo
    """),
    Icon("zb26_magazine", "捷克式弹匣", "ZB-26 Magazine",
         "ZB-26 magazine", """
        .dd
        dtmdd
        dlgmhdd
        .dltsltd
        .dltstsd
        .dltstsd
        ..dlttsd
        ..dltstsd
        ...dlttsd
        ...dltstsd
        ....dlttssd
        .....dlttssd
        .....dtlttssd
        ......dtlttsd
        .......ddddd
    """),
    Icon("thompson_50_round_drum", "汤姆逊 50 发弹鼓", "Thompson 50-Round Drum",
         "Thompson 50-round drum", """
        .....dddd
        .....dltd
        ...dddtlddd
        ..dlttttsssd
        .dlttsssssssd
        dlttssdddstssd
        dltssdltdsstsd
        dltssdtwdsstsd
        dltssdsddsstsd
        dtltssssssstsd
        .dtltssssstsd
        ..dttltttssd
        ...dddddddd
    """),
)

SHELLS = (
    Icon("mortar_shell_82mm", "82 mm 迫击炮弹", "82mm Mortar Shell",
         "82 mm mortar shell", """
        .........dd
        ........dwwd
        .......dljvkd
        ......djvvkkd
        .....djvvkkd
        ....djvvkkkd
        ...djvvkkkd
        ...dlvkkkdd
        ...dvvkkdd
        ....dvkd
        ...ddsd
        .ddtldt
        dlttsdtsd
        .dtsdsdd
        ..ddd
    """),
    Icon("type_89_discharger_round", "八九式掷弹筒榴弹", "Type 89 Grenade Discharger Round",
         "Type 89 discharger round", """
        ........dd
        .......dltd
        .....ddltssd
        ....dljvkssd
        ...djvvkkksd
        ..djvvkkkksd
        .djvvkkkksd
        .djvvkkksd
        djvvkkksd
        dmhgmmsd
        olttssd
        .dssdd
        ..ddd
    """),
)


def sprite(art):
    rows = dedent(art).strip().splitlines()
    width = max(map(len, rows))
    if width > SIZE or len(rows) > SIZE:
        raise ValueError("Pixel art exceeds the 16×16 canvas")
    left = (SIZE - width) // 2
    top = (SIZE - len(rows)) // 2
    image = Image.new("RGBA", (SIZE, SIZE))
    for y, row in enumerate(rows, top):
        for x, symbol in enumerate(row, left):
            if symbol != ".":
                image.putpixel((x, y), tuple(bytes.fromhex(PALETTE[symbol][1:])) + (255,))
    return image


def put_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def write_icon(icon, image):
    texture = ASSETS / "textures/item" / f"{icon.id}.png"
    texture.parent.mkdir(parents=True, exist_ok=True)
    image.save(texture)

    resource = f"beatjapgun:item/{icon.id}"
    put_json(ASSETS / "models/item" / f"{icon.id}.json", {
        "parent": "minecraft:item/generated",
        "textures": {"layer0": resource},
    })
    put_json(ASSETS / "items" / f"{icon.id}.json", {
        "model": {"type": "minecraft:model", "model": resource},
    })


def write_preview(rows):
    tile_width, tile_height = 176, 164
    width = max(map(len, rows)) * tile_width
    sheet = Image.new("RGB", (width, len(rows) * tile_height + 8), "#d2d0c5")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=14)
    for row_index, row in enumerate(rows):
        left = (width - len(row) * tile_width) // 2
        for column, (icon, image) in enumerate(row):
            center = left + column * tile_width + tile_width // 2
            top = row_index * tile_height + 8
            pixels = image.resize((SIZE * SCALE, SIZE * SCALE), Image.Resampling.NEAREST)
            draw.rectangle((center - 68, top, center + 67, top + 135),
                           fill="#bfbfbb", outline="#aaa99f")
            sheet.paste(pixels, (center - pixels.width // 2, top + 4), pixels)
            draw.text((center, top + 149), icon.label, font=font, fill="#303735", anchor="mm")

    path = WORKTREE / "_preview/ammo.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)


def main():
    names = {"zh_cn": {}, "en_us": {}}
    previews = []
    for group in (ROUNDS, FEED_DEVICES, SHELLS):
        row = []
        for icon in group:
            image = sprite(icon.art)
            write_icon(icon, image)
            key = f"item.beatjapgun.{icon.id}"
            names["zh_cn"][key] = icon.zh
            names["en_us"][key] = icon.en
            row.append((icon, image))
        previews.append(row)
    put_json(WORKTREE / "_lang_fragment.json", names)
    write_preview(previews)


if __name__ == "__main__":
    main()
