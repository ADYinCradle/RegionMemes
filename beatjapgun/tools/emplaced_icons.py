"""用手绘像素表生成三套背包资源、双语片段及新旧物品对照图。"""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "beatjapgun/src/main/resources/assets/beatjapgun"
TEXTURES = ASSETS / "textures/item"

# 深色外轮廓，左上受光。每个字符对应一个像素，句点留空。
PALETTE = {
    ".": "00000000", "d": "272e31", "s": "414e56", "t": "627984",
    "l": "94abb2", "w": "d8e7dc", "o": "422d23", "b": "8c542d",
    "m": "bd873f", "g": "e4b655", "h": "ffe597", "k": "4b5436",
    "v": "798453", "j": "b4be7f", "r": "80362a", "c": "c24e32", "a": "fa9163",
}

ICONS = {
    "shell_37mm": ("三七炮弹", "37mm Shell", """
        .............dd.
        ............dlwd
        ..........ddllsd
        .........dlltsd.
        ........dactssd.
        .......oogacrd..
        ......ohhgbro...
        .....ohhgmbo....
        ....ohhgmbo.....
        ...ohggmbo......
        .ohbgmmbo.......
        .oggbmbo........
        ..ombbo.........
        ...ombo.........
        ....oo..........
        ................
    """),
    "shell_standard": ("通用炮弹", "Standard Shell", """
        .......dd.......
        ......dwld......
        ......dltd......
        .....djvvkd.....
        .....djvvkd.....
        ....djjvvvkd....
        ....djvvvkkd....
        ....djvvvkkd....
        ....djvvkkkd....
        ....dvvvkkkd....
        ....dkkksssd....
        ....ohggmmbo....
        ....ohgmmbbo....
        ....obbbbbbo....
        ...ohhggmmbbo...
        ....oooooooo....
    """),
    "shell_heavy": ("重炮弹", "Heavy Shell", """
        ............dd..
        ..........ddlwd.
        ........ddwlggmd
        ......ddlltttbbo
        .....daaltttsso.
        ...ddlaacttsssd.
        ..dwlltacctsssd.
        .dwlltttccrssd..
        dhllttttsrrrsd..
        ohgttttssssrd...
        dlhgmtsssssd....
        dtobgmssssd.....
        .dsobgmssd......
        ..dssbmbd.......
        ...dssobo.......
        ....dddo........
    """),
}

REFERENCES = {
    "type_89_discharger_round": "八九式掷弹筒榴弹",
    "mortar_shell_82mm": "82 mm 迫击炮弹",
}


def sprite(art):
    image = Image.new("RGBA", (16, 16))
    for y, row in enumerate(art.split()):
        for x, symbol in enumerate(row):
            image.putpixel((x, y), tuple(bytes.fromhex(PALETTE[symbol])))
    return image


def write_json(path, content):
    path.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def preview(entries):
    sheet = Image.new("RGB", (960, 356), "#e6e4db")
    draw = ImageDraw.Draw(sheet)
    label = ImageFont.truetype("msyh.ttc", 16)
    small = ImageFont.load_default(size=14)
    ink = "#283633"
    draw.rectangle((580, 0, 959, 355), fill="#d3d6d0")
    draw.rectangle((0, 0, 579, 41), fill="#354840")
    draw.rectangle((580, 0, 959, 41), fill="#495459")
    draw.text((25, 20), "新增物品    /    8×", font=label, anchor="lm", fill="white")
    draw.text((605, 20), "已有物品    /    8×", font=label, anchor="lm", fill="white")

    for i, (key, name, image) in enumerate(entries):
        x = 100 + i * 190
        large = image.resize((128, 128), Image.Resampling.NEAREST)
        sheet.paste(large, (x - 64, 60), large)
        draw.text((x, 212), name, font=label, anchor="mm", fill=ink)
        draw.text((x, 236), key, font=small, anchor="mm", fill="#54615e")

    # 保持五件物品的排列顺序，对照背包原尺寸和去色后的外轮廓。
    draw.rectangle((0, 260, 959, 355), fill="#303635")
    draw.text((25, 307), "原尺寸   1×", font=label, anchor="lm", fill="white")
    draw.text((413, 307), "剪影   3×", font=label, anchor="lm", fill="white")
    for i, (_, _, image) in enumerate(entries):
        x = 145 + i * 18
        draw.rectangle((x, 299, x + 17, 316), fill="#ffffff")
        draw.rectangle((x, 299, x + 16, 315), fill="#373737")
        draw.rectangle((x + 1, 300, x + 16, 315), fill="#8b8b8b")
        sheet.paste(image, (x + 1, 300), image)
        mask = image.getchannel("A").resize((48, 48), Image.Resampling.NEAREST)
        x = 532 + i * 80
        sheet.paste("#ebe8d9", (x, 284, x + 48, 332), mask)

    path = ROOT / "_preview/art-emplaced-ammo.png"
    path.parent.mkdir(exist_ok=True)
    sheet.save(path)


def main():
    names = {"zh_cn": {}, "en_us": {}}
    entries = []
    for key, (zh, en, art) in ICONS.items():
        image = sprite(art)
        image.save(TEXTURES / f"{key}.png")
        resource = f"beatjapgun:item/{key}"
        write_json(ASSETS / "items" / f"{key}.json", {
            "model": {"type": "minecraft:model", "model": resource},
        })
        write_json(ASSETS / "models/item" / f"{key}.json", {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": resource},
        })
        names["zh_cn"][f"item.beatjapgun.{key}"] = zh
        names["en_us"][f"item.beatjapgun.{key}"] = en
        entries.append((key, zh, image))
    write_json(ROOT / "_lang_fragment.json", names)

    for key, name in REFERENCES.items():
        with Image.open(TEXTURES / f"{key}.png") as image:
            entries.append((key, name, image.convert("RGBA")))
    preview(entries)


if __name__ == "__main__":
    main()
