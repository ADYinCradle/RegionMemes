"""Generate the six damaged blank items and their comparison sheet."""
import json
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageColor, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "beatjapgun/src/main/resources/assets/beatjapgun"
TEXTURES = ASSETS / "textures/item"
CLIENT = ROOT.parents[1] / "_gradle-astra/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"

# The enamel, rim, emblem and gold strip match the workshop blanks.
PALETTE = {
    "#": "384849", "s": "486467", "o": "69949a", "+": "a8c3bb",
    "X": "f4e5bd", "-": "e8ba6c", "r": "884b37", "R": "c47c4d",
}
PIXELS = {k: ImageColor.getrgb("#" + v) + (255,) for k, v in PALETTE.items()}
PIXELS["."] = (0, 0, 0, 0)

# Each chip cuts through both the painted face and the back of the plate.
BLANKS = [
    ("type_38", "三八式步枪", "Type 38 Rifle", """
................
................
...##...#######.
..#ss#..#sssss#.
.#+++r##R++++s#.
.#+ooRrrsooo+s#.
.#+ooossooXX+s#.
.#+oooooXXXX+s#.
.#+oXXXXXXss+s#.
.#+XXssoooos+s#.
.#+osoooooss+s#.
.#+-------ss+s#.
.#+++++++++++#..
.#############..
.############...
................
"""),
    ("type_99_rifle", "九九式步枪", "Type 99 Rifle", """
................
................
...############.
..#sssssssssss#.
.#+++++++++++s#.
.#+ooooooooo+s#.
.#+ooooooXXX+s#.
.#+oooXXXXXs+s#.
.#+oXXXssXXo+#..
.#+XXsoooosr#...
.#+osoooosrR#...
.#+------ssrR##.
.#+++++++++Rrs#.
.#############..
.############...
................
"""),
    ("type_100", "百式冲锋枪", "Type 100 SMG", """
................
................
...###########..
..#sssssssr##...
.#+++++++Rr#....
.#+ooooosr#.....
.#+ooooooRr###..
.#+oooXXXXXX+s#.
.#+oXXXXXXss+s#.
.#+oXssXoXXo+s#.
.#+ooossosss+s#.
.#+-----ssss+s#.
.#+++++++++++#..
.#############..
.############...
................
"""),
    ("nambu_type14", "南部十四年式手枪", "Type 14 Nambu Pistol", """
................
................
...############.
..#sssssssssss#.
.#+++++++++++s#.
.#+ooooooooo+s#.
.#+oooooXXXo+s#.
..#RrXXXXXXo+s#.
...#rssoXXXs+s#.
...#RrooosXX+s#.
.##rRsooooXX+s#.
.#+---ssssss+s#.
.#+++++++++++#..
.#############..
.############...
................
"""),
    ("type_11_lmg", "大正十一年式轻机枪", "Type 11 LMG", """
................
................
...############.
..#sssssssssss#.
.#+++++++++++s#.
.#+ooooooooo+s#.
.#+oooXXXooX+s#.
.#+oooXXXXXX+s#.
.#+oXXXXsXXs+s#.
.#+XXssoooXs+s#.
.#+osooossss+s#.
.#+----srRss+s#.
.#+++++Rr#rR+s#.
.######r#..###..
.#######...##...
................
"""),
    ("type_96_lmg", "九六式轻机枪", "Type 96 LMG", """
................
................
...######...###.
..#sssss#..#ss#.
.#++++++R##r+s#.
.#+ooooorrRo+s#.
.#+ooooXosso+s#.
.#+ooooXXoXX+s#.
.#+ooXXXXXXX+s#.
.#+XXssosXXs+s#.
.#+osoooosss+s#.
.#+--------s+s#.
.#+++++++++++#..
.#############..
.############...
................
"""),
]


def sprite(rows):
    lines = rows.strip().splitlines()
    assert len(lines) == 16 and all(len(line) == 16 for line in lines)
    image = Image.new("RGBA", (16, 16))
    image.putdata([PIXELS[p] for line in lines for p in line])
    return image


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def preview(items):
    sheet = Image.new("RGB", (1152, 606), "#f4f1e8")
    draw = ImageDraw.Draw(sheet)
    ink, muted, accent = "#243c3d", "#526866", "#964a2f"
    regular = ImageFont.truetype("msyh.ttc", 16)
    bold = ImageFont.truetype("msyhbd.ttc", 18)
    title = ImageFont.truetype("msyhbd.ttc", 30)

    def slot(icon, x, y, scale):
        side = 16 * scale
        left = x - side // 2
        draw.rectangle((left - 4, y - 4, left + side + 3, y + side + 3), "#8b8b8b")
        draw.line((left - 4, y - 4, left + side + 3, y - 4), "#545454", 2)
        draw.line((left - 4, y - 4, left - 4, y + side + 3), "#545454", 2)
        draw.line((left - 4, y + side + 3, left + side + 3, y + side + 3), "white", 2)
        draw.line((left + side + 3, y - 4, left + side + 3, y + side + 3), "white", 2)
        tile = icon.resize((side, side), Image.Resampling.NEAREST)
        sheet.paste(tile, (left, y), tile)

    draw.text((36, 22), "损坏的枪身毛坯", ink, title)
    draw.text((1116, 35), "BeatJapGun   /   Minecraft 26.3", muted, bold, anchor="ra")
    draw.line((36, 80, 1115, 80), "#bdc9c2", 2)
    draw.text((36, 96), "物品图标", accent, bold)
    draw.text((1116, 98), "16 × 16 原尺寸   /   最近邻放大 10×", muted, regular, anchor="ra")
    for i, (label, icon) in enumerate(items):
        x = 126 + 180 * i
        draw.text((x, 144), label, ink, regular, anchor="mm")
        slot(icon, x, 171, 1)
        slot(icon, x, 210, 10)

    refs = [("C96", "c96"), ("中正式", "zhongzheng_rifle"), ("捷克式", "czech_zb26")]
    samples = [(label, Image.open(TEXTURES / f"{name}_blank.png").convert("RGBA"))
               for label, name in refs]
    with ZipFile(CLIENT) as jar:
        for label, name in [("铁锭", "iron_ingot"), ("粗铁", "raw_iron"), ("下界合金碎片", "netherite_scrap")]:
            png = jar.read(f"assets/minecraft/textures/item/{name}.png")
            samples.append((label, Image.open(BytesIO(png)).convert("RGBA")))

    draw.line((36, 400, 1115, 400), "#bdc9c2", 2)
    draw.text((36, 415), "现有正常毛坯   /   6×", muted, bold)
    draw.text((588, 415), "原版材料   /   6×", muted, bold)
    draw.line((576, 418, 576, 580), "#bdc9c2", 2)
    for i, (label, icon) in enumerate(samples):
        x = 126 + 180 * i
        slot(icon, x, 457, 6)
        draw.text((x, 578), label, ink, regular, anchor="mm")
    folder = ROOT / "_preview"
    folder.mkdir(exist_ok=True)
    sheet.save(folder / "art-gr-repair.png")


def main():
    lang = {"zh_cn": {}, "en_us": {}}
    items = []
    for base, zh, en, rows in BLANKS:
        name = base + "_damaged_blank"
        ref = "beatjapgun:item/" + name
        icon = sprite(rows)
        icon.save(TEXTURES / f"{name}.png")
        write_json(ASSETS / f"items/{name}.json", {
            "model": {"type": "minecraft:model", "model": ref},
        })
        write_json(ASSETS / f"models/item/{name}.json", {
            "parent": "minecraft:item/generated", "textures": {"layer0": ref},
        })
        key = "item.beatjapgun." + name
        lang["zh_cn"][key] = f"损坏的{zh}枪身毛坯"
        lang["en_us"][key] = f"Damaged {en} Body Blank"
        items.append((zh, icon))
    write_json(ROOT / "_lang_fragment.json", lang)
    preview(items)


if __name__ == "__main__":
    main()
