"""Generate BeatJap's three trinket icons and their 8× review strip.

Run with Python 3.10 and Pillow 12:
    python -I beatjap/tools/trinket_assets.py
"""

import json
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw


MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjap"
SIZE = 32
SCALE = 8

# One-bit lettering stored on the icon's pixel grid. The taller and wider
# warning glyphs retain more strokes on the can's two-line paper label.
GLYPHS = {
    "实": ("..#..", "#####", "#.#.#", "..#..", "#####", ".#.#."),
    "习": ("#####", "....#", ".#..#", "..#.#", "....#", "...##"),
    "期": ("#.#.##", "###.##", "#.#.##", "###.##", "###.#.", "#.#.#."),
    "良": ("..#..", ".####", ".#..#", ".####", ".#.#.", ".#..#", ".##.."),
    "民": ("#####", "#...#", "#####", "#.#..", "#####", "#..#.", "##..#"),
    "S": (".##", "#..", "##.", "..#", "##."),
    "V": ("#.#", "#.#", "#.#", "#.#", ".#."),
    "I": ("#", "#", "#", "#", "#"),
    "P": ("##.", "#.#", "##.", "#..", "#.."),
    "躺": (".#...#..", "###.#.#.", "#.#.####", "###.#..#", "#.#.####", ".##.#..#"),
    "板": (".#...##", "###.#..", ".#..###", "###.#.#", ".#..##.", ".#.#..#"),
    "警": (".#.#.#..", "#####.##", "#..#.#.#", ".###..#.", "...##...",
          ".######.", "..#..#..", "..####.."),
    "告": (".#.#...", ".#####.", "...#...", "#######", ".......", ".#####.", ".#...#.", ".#####."),
}


def letter(draw, content, center, y, ink):
    glyphs = [GLYPHS[char] for char in content]
    width = sum(len(glyph[0]) for glyph in glyphs) + len(glyphs) - 1
    x = center - width // 2
    for glyph in glyphs:
        for row, pixels in enumerate(glyph):
            for col, pixel in enumerate(pixels):
                if pixel == "#":
                    draw.point((x + col, y + row), fill=ink)
        x += len(glyph[0]) + 1


def work_badge():
    image = Image.new("RGBA", (SIZE, SIZE))
    draw = ImageDraw.Draw(image)
    # Woven loop with a narrow turn where the strap meets the metal clip.
    strap = [(14, 1), (19, 1), (23, 3), (24, 6), (22, 9), (18, 12),
             (14, 12), (10, 10), (8, 7), (8, 4), (11, 2)]
    draw.polygon(strap, fill="#2560a4", outline="#172b50")
    draw.polygon([(14, 3), (19, 3), (21, 5), (20, 7), (16, 10),
                  (12, 8), (11, 5)], fill=(0, 0, 0, 0))
    draw.line([(9, 5), (11, 3), (14, 2), (18, 2)], fill="#7ed3f3")
    draw.line([(9, 6), (10, 8), (13, 10)], fill="#4298d5")
    draw.line([(22, 4), (23, 6), (21, 8), (17, 11)], fill="#3b83cf")
    draw.rectangle((14, 9, 17, 12), fill="#5c7682", outline="#192c45")
    draw.line((15, 10, 16, 10), fill="#d1eef0")

    # Frosted plastic, cropped sepia photo, and the blue printed footer.
    draw.polygon([(7, 11), (24, 11), (26, 13), (26, 29), (24, 31),
                  (7, 31), (5, 29), (5, 13)], fill="#e0edf0", outline="#192f4a")
    draw.line([(6, 14), (6, 28)], fill="#fbffff")
    draw.line([(7, 12), (12, 12)], fill="#fbffff")
    draw.line([(25, 14), (25, 29), (24, 30), (8, 30)], fill="#719bb9")
    draw.line((14, 12, 17, 12), fill="#4a627c")
    draw.rectangle((9, 13, 22, 22), fill="#786a61")
    draw.rectangle((10, 14, 21, 21), fill="#c6a88b")
    draw.rectangle((10, 14, 11, 20), fill="#a98b76")
    draw.polygon([(10, 22), (11, 20), (14, 19), (17, 19), (20, 20),
                  (21, 22)], fill="#383743")
    draw.polygon([(14, 19), (18, 19), (17, 22), (15, 22)], fill="#e6d9c8")
    draw.line((16, 20, 16, 22), fill="#725049")
    draw.polygon([(13, 15), (14, 14), (17, 14), (19, 15), (19, 18),
                  (17, 20), (15, 20), (13, 18)], fill="#d7a483")
    draw.line([(13, 16), (13, 15), (14, 14), (17, 14), (19, 15)],
              fill="#342d30")
    draw.point((16, 15), fill="#f4c6a1")
    draw.ellipse((12, 16, 15, 18), outline="#362e31")
    draw.ellipse((16, 16, 19, 18), outline="#362e31")
    draw.line((15, 17, 16, 17), fill="#362e31")
    draw.line((15, 19, 17, 19), fill="#955e53")
    draw.rectangle((6, 23, 25, 29), fill="#30567a")
    letter(draw, "实习期", 16, 24, "#f3faf5")
    return image


def black_card():
    image = Image.new("RGBA", (SIZE, SIZE))
    draw = ImageDraw.Draw(image)
    draw.polygon([(3, 6), (28, 6), (30, 8), (31, 10), (31, 23),
                  (28, 26), (3, 26), (0, 23), (0, 9)],
                 fill="#131016", outline="#251b19")
    draw.polygon([(3, 7), (28, 7), (30, 9), (30, 22), (28, 24),
                  (3, 24), (1, 22), (1, 9)], fill="#181821")
    draw.polygon([(3, 7), (17, 7), (5, 19), (1, 21), (1, 9)], fill="#292a36")
    draw.polygon([(11, 7), (15, 7), (1, 21), (1, 17)], fill="#363641")
    draw.polygon([(22, 20), (28, 20), (24, 24), (18, 24)], fill="#24212c")
    # Warm metallic bevel, with a glint along the upper-left edge.
    draw.line([(1, 20), (1, 9), (3, 7), (28, 7), (30, 9)],
              fill="#d9aa59")
    draw.line([(2, 9), (3, 8), (12, 8)], fill="#ffe4a3")
    draw.line([(1, 22), (3, 24), (28, 24), (30, 22), (30, 10)],
              fill="#96703e")
    draw.line((5, 25, 27, 25), fill="#5d422c")
    draw.line((6, 10, 25, 10), fill="#645035")
    draw.line((6, 21, 25, 21), fill="#645035")
    draw.point((4, 10), fill="#e9c17a")
    draw.point((27, 21), fill="#e9c17a")
    letter(draw, "良民", 8, 12, "#f6d38b")
    letter(draw, "SVIP", 22, 13, "#f6d38b")
    return image


def mushroom_can(rng):
    image = Image.new("RGBA", (SIZE, SIZE))
    draw = ImageDraw.Draw(image)
    # The folded lid sits behind the caps. The bright front lip stays in
    # front of their stems so the mushrooms appear inside the tin.
    draw.polygon([(19, 12), (19, 8), (23, 4), (27, 2), (30, 3),
                  (30, 6), (28, 10), (25, 13)],
                 fill="#637f84", outline="#263743")
    draw.line([(21, 8), (24, 5), (28, 3), (29, 4)], fill="#d8e5dc")
    draw.line([(22, 10), (25, 7), (28, 5)], fill="#afc5c3")
    draw.line([(24, 12), (27, 10), (29, 6)], fill="#3e555e")
    draw.polygon([(2, 13), (5, 10), (11, 9), (21, 9), (27, 10), (30, 13),
                  (30, 27), (28, 30), (23, 31), (8, 31), (3, 29), (1, 27),
                  (1, 15)], fill="#759296", outline="#23343d")
    draw.polygon([(3, 13), (7, 11), (23, 11), (28, 12), (29, 14),
                  (25, 16), (7, 16), (3, 15)], fill="#302d43")
    draw.polygon([(27, 15), (29, 14), (29, 27), (26, 29), (26, 16)],
                 fill="#4b666d")
    draw.line((3, 15, 3, 27), fill="#bdcebf")

    # Overlapping caps in indigo and blue-violet, with bruised blue stems.
    draw.polygon([(9, 8), (11, 8), (11, 11), (13, 14), (10, 15),
                  (8, 12)], fill="#b6afd1", outline="#494463")
    draw.polygon([(3, 9), (4, 7), (7, 5), (11, 5), (14, 7), (15, 9),
                  (12, 11), (6, 11)], fill="#594285", outline="#2c2749")
    draw.line([(4, 9), (6, 7), (9, 6), (11, 6)], fill="#8a8ed1")
    draw.line((7, 10, 12, 10), fill="#ac83c3")
    draw.polygon([(17, 7), (21, 7), (21, 10), (19, 14), (19, 15), (15, 15),
                  (15, 13), (17, 10)], fill="#8da6d4", outline="#383859")
    draw.line([(18, 9), (18, 11), (16, 14)], fill="#d2cee3")
    draw.polygon([(11, 7), (12, 5), (15, 3), (20, 2), (24, 3), (27, 6),
                  (27, 7), (24, 9), (16, 10), (12, 9)],
                 fill="#5964ad", outline="#30294f")
    draw.polygon([(13, 6), (16, 4), (20, 3), (23, 4), (25, 6),
                  (20, 5), (17, 5)], fill="#a9a0e0")
    draw.line([(12, 8), (16, 9), (21, 8), (24, 8), (26, 7)],
              fill="#9368ad")
    draw.point((19, 4), fill="#d1caef")
    draw.line([(2, 13), (4, 14), (8, 15), (23, 15), (28, 14), (30, 13)],
              fill="#e0ecdf")
    draw.line([(2, 14), (5, 16), (25, 16), (29, 15)], fill="#54767a")

    draw.polygon([(4, 16), (8, 17), (24, 17), (27, 16), (27, 27),
                  (24, 29), (7, 29), (4, 27)], fill="#baa37c")
    draw.rectangle((4, 15, 27, 29), fill="#eddeb1")
    draw.line((4, 16, 4, 27), fill="#f9ecc2")
    draw.line((27, 16, 27, 27), fill="#c3aa7f")
    draw.line((4, 29, 5, 29), fill="#baa37c")
    draw.line((26, 29, 27, 29), fill="#baa37c")
    for x, y in rng.sample([(x, y) for y in range(16, 29) for x in range(6, 26)], 15):
        draw.point((x, y), fill="#e1cc9f")
    letter(draw, "躺板板", 16, 15, "#782e2c")
    letter(draw, "警告", 16, 22, "#782e2c")
    draw.line([(3, 28), (6, 30), (24, 30), (28, 28)], fill="#9ab8b7")
    draw.line((10, 30, 20, 30), fill="#d1e3d6")
    return image


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def main():
    rng = Random(263)
    trinkets = (
        (
            "puyi_work_badge", work_badge(),
            "溥仪「打工皇帝」工牌", "职位：伪满洲国皇帝（实习期，无实权）",
            "Puyi’s “Clock-In Emperor” Badge",
            "Position: Emperor of Manchukuo (Intern, no real power)",
        ),
        (
            "liangmin_black_card", black_card(),
            "良民证黑金卡", "大日本良民 SVIP：进城免排队，永久免搜身。",
            "Good Citizen Black Card",
            "Imperial Japan Good Citizen SVIP: Skip the line into town. No searches, ever.",
        ),
        (
            "jianshouqing_can", mushroom_can(rng),
            "云南见手青罐头", "没炒熟别吃。吃了满屏鬼子都变成跳舞的小人。",
            "Canned Yunnan Blue-Staining Boletes",
            "Don’t eat it undercooked. Eat it and every Japanese soldier on-screen turns into a tiny dancer.",
        ),
    )
    texture_dir = ASSETS / "textures/item"
    texture_dir.mkdir(parents=True, exist_ok=True)
    languages = {"zh_cn": {}, "en_us": {}}
    preview = Image.new("RGB", (SIZE * len(trinkets) * SCALE, SIZE * SCALE), "#555961")

    for index, (name, icon, zh_name, zh_tip, en_name, en_tip) in enumerate(trinkets):
        resource = f"beatjap:item/{name}"
        icon.save(texture_dir / f"{name}.png")
        save_json(ASSETS / f"items/{name}.json", {
            "model": {"type": "minecraft:model", "model": resource},
        })
        save_json(ASSETS / f"models/item/{name}.json", {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": resource},
        })
        key = f"item.beatjap.{name}"
        languages["zh_cn"].update({key: zh_name, key + ".tooltip": zh_tip})
        languages["en_us"].update({key: en_name, key + ".tooltip": en_tip})
        zoomed = icon.resize((SIZE * SCALE, SIZE * SCALE), Image.Resampling.NEAREST)
        preview.paste(zoomed, (index * SIZE * SCALE, 0), zoomed)

    save_json(MOD.parent / "_lang_fragment.json", languages)
    preview_dir = MOD.parent / "_preview"
    preview_dir.mkdir(exist_ok=True)
    preview.save(preview_dir / "small_items.png")


if __name__ == "__main__":
    main()
