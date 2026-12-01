"""Generate BeatJap's three trinket icons and their 1×, 2×, and 8× preview.

Run with Python 3.10 and Pillow 12:
    python -I beatjap/tools/trinket_assets.py
"""

from pathlib import Path

from PIL import Image, ImageDraw


MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjap"
SIZE = 32
# Each # is one opaque pixel at the texture's native resolution.
GLYPHS = {
    "实": (
        "...#...",
        ".#####.",
        ".#...#.",
        "..#....",
        "...#...",
        "#######",
        "...#...",
        ".##.##.",
    ),
    "习": (
        ".#####.",
        ".....#.",
        "..#..#.",
        "...#.#.",
        ".....#.",
        "...#.#.",
        ".##..#.",
        "....##.",
    ),
    "期": (
        ".#.#..###",
        "#####.#.#",
        ".#.#..###",
        ".###..#.#",
        ".#.#..###",
        "#####.#.#",
        ".#.#..#.#",
        "#...##..#",
    ),
    "良": (
        "...#...",
        ".####..",
        ".#..#..",
        ".####..",
        ".#..#..",
        ".####.#",
        ".#.#.#.",
        ".##.###",
    ),
    "民": (
        ".#####.",
        ".#...#.",
        ".#####.",
        ".#.#...",
        "#######",
        ".#..#..",
        ".#...#.",
        ".##...#",
    ),
    "躺": (
        ".#.....#..",
        "###..#.#.#",
        "#.#..#####",
        "###..#...#",
        "#.#..#.###",
        "####.#.#.#",
        ".##..#.###",
        "#.#..#...#",
    ),
    "板": (
        ".#...##",
        ".#..#..",
        "###.#..",
        ".##.###",
        "##..#.#",
        ".#..##.",
        ".#.#.#.",
        ".##.#.#",
    ),
    "警": (
        ".#.#...#..",
        "#####..###",
        ".##.#.#.#.",
        "##.#.#.#.#",
        ".########.",
        "..........",
        "..######..",
        "..#....#..",
        "..######..",
    ),
    "告": (
        ".#.#...",
        ".#####.",
        "#..#...",
        "#######",
        ".......",
        ".#####.",
        ".#...#.",
        ".#####.",
    ),
    "S": (".##", "#..", "##.", "..#", "##."),
    "V": ("#.#", "#.#", "#.#", "#.#", ".#."),
    "I": ("#", "#", "#", "#", "#"),
    "P": ("##.", "#.#", "##.", "#..", "#.."),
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
    # Frosted plastic, cropped sepia photo, and the blue printed footer.
    draw.polygon([(3, 9), (28, 9), (30, 11), (30, 29), (28, 31),
                  (3, 31), (1, 29), (1, 11)], fill="#e0edf0", outline="#192f4a")
    draw.line([(2, 12), (2, 28)], fill="#fbffff")
    draw.line([(4, 10), (12, 10)], fill="#fbffff")
    draw.line((29, 12, 29, 20), fill="#719bb9")
    draw.rectangle((14, 8, 17, 11), fill="#5c7682", outline="#192c45")
    draw.line((15, 9, 16, 9), fill="#d1eef0")
    draw.rectangle((9, 11, 22, 20), fill="#786a61")
    draw.rectangle((10, 12, 21, 19), fill="#c6a88b")
    draw.rectangle((10, 12, 11, 18), fill="#a98b76")
    draw.polygon([(10, 20), (11, 18), (14, 17), (17, 17), (20, 18),
                  (21, 20)], fill="#383743")
    draw.polygon([(14, 17), (18, 17), (17, 20), (15, 20)], fill="#e6d9c8")
    draw.line((16, 18, 16, 20), fill="#725049")
    draw.polygon([(13, 13), (14, 12), (17, 12), (19, 13), (19, 16),
                  (17, 18), (15, 18), (13, 16)], fill="#d7a483")
    draw.line([(13, 14), (13, 13), (14, 12), (17, 12), (19, 13)],
              fill="#342d30")
    draw.point((16, 13), fill="#f4c6a1")
    draw.ellipse((12, 14, 15, 16), outline="#362e31")
    draw.ellipse((16, 14, 19, 16), outline="#362e31")
    draw.line((15, 15, 16, 15), fill="#362e31")
    draw.line((15, 17, 17, 17), fill="#955e53")
    draw.rectangle((3, 21, 29, 29), fill="#254968")
    draw.line((4, 30, 28, 30), fill="#254968")
    letter(draw, "实习期", 16, 22, "#f3faf5")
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
    draw.line([(2, 9), (3, 8), (8, 8)], fill="#ffe4a3")
    draw.line([(1, 22), (3, 24), (28, 24), (30, 22), (30, 10)],
              fill="#96703e")
    draw.line((5, 25, 27, 25), fill="#5d422c")
    draw.line((4, 20, 7, 20), fill="#8c6a41")
    draw.line((24, 20, 27, 20), fill="#8c6a41")
    letter(draw, "良民", 16, 9, "#ffe4a3")
    letter(draw, "SVIP", 16, 18, "#e9bf72")
    return image


def mushroom_can():
    image = Image.new("RGBA", (SIZE, SIZE))
    draw = ImageDraw.Draw(image)
    # The rolled-back lid and the back of the open mouth sit behind the caps.
    draw.polygon([(20, 8), (22, 5), (26, 1), (29, 0), (31, 1),
                  (31, 4), (28, 8), (25, 10)],
                 fill="#849da2", outline="#233743")
    draw.line([(22, 7), (26, 3), (29, 1), (30, 2)], fill="#e7efe5")
    draw.line([(25, 7), (28, 4), (29, 3)], fill="#b7cbc7")
    draw.line([(26, 8), (29, 6), (30, 4)], fill="#4c6a73")
    draw.polygon([(0, 9), (3, 7), (8, 6), (23, 6), (28, 7), (31, 9),
                  (31, 28), (29, 30), (24, 31), (7, 31), (2, 30), (0, 28)],
                 fill="#728f96", outline="#233743")
    draw.polygon([(2, 9), (7, 7), (24, 7), (29, 9), (25, 10), (6, 10)],
                 fill="#242c3e")

    # Violet caps and blue bruising on the stems inside the opening.
    draw.polygon([(15, 5), (20, 5), (19, 8), (19, 9), (15, 9)],
                 fill="#839bd0", outline="#3a3e69")
    draw.line([(17, 6), (17, 7), (16, 8)], fill="#c3cae9")
    draw.polygon([(9, 5), (12, 2), (16, 1), (20, 1), (23, 3), (24, 5),
                  (21, 7), (13, 7), (10, 6)], fill="#5968b2", outline="#312c57")
    draw.line([(11, 4), (14, 3), (18, 2), (20, 2)], fill="#b4afea")
    draw.line([(13, 6), (20, 6), (22, 5)], fill="#9476bd")
    draw.polygon([(7, 6), (10, 6), (11, 9), (8, 9)],
                 fill="#ab9bc6", outline="#4e3e68")
    draw.polygon([(2, 7), (5, 4), (9, 3), (12, 4), (14, 6), (14, 7),
                  (11, 8), (5, 8)], fill="#7851a4", outline="#3a3058")
    draw.line([(4, 6), (7, 4), (9, 4), (11, 5)], fill="#bd9cd9")
    draw.line((6, 7, 11, 7), fill="#a37cbc")

    # A broad paper face wraps into shadow at the sides of the tin.
    draw.line((1, 11, 1, 27), fill="#abc1c0")
    draw.line((30, 11, 30, 27), fill="#465e69")
    draw.rectangle((2, 10, 29, 29), fill="#f6e4b9")
    draw.line((2, 11, 2, 28), fill="#d8bd8d")
    draw.line((29, 11, 29, 28), fill="#c7a57c")
    draw.line((4, 29, 27, 29), fill="#ddc298")
    draw.line([(1, 9), (5, 10), (26, 10), (30, 9)], fill="#e4eee2")
    draw.line([(1, 28), (4, 29), (8, 30), (23, 30), (27, 29), (30, 28)],
              fill="#aac3c1")
    draw.line((9, 30, 22, 30), fill="#e4eee2")
    letter(draw, "躺板板", 16, 11, "#612632")
    letter(draw, "警告", 16, 20, "#612632")
    return image


def main():
    trinkets = (
        ("puyi_work_badge", work_badge()),
        ("liangmin_black_card", black_card()),
        ("jianshouqing_can", mushroom_can()),
    )
    texture_dir = ASSETS / "textures/item"
    texture_dir.mkdir(parents=True, exist_ok=True)
    for name, icon in trinkets:
        icon.save(texture_dir / f"{name}.png")

    scales = (1, 2, 8)
    margin = 8
    width = SIZE * max(scales) * len(trinkets) + margin * (len(trinkets) + 1)
    height = SIZE * sum(scales) + margin * (len(scales) + 1)
    preview = Image.new("RGB", (width, height), "#555961")
    y = margin
    for scale in scales:
        side = SIZE * scale
        row_width = side * len(trinkets) + margin * (len(trinkets) - 1)
        x = (width - row_width) // 2
        for _, icon in trinkets:
            zoomed = icon.resize((side, side), Image.Resampling.NEAREST)
            preview.paste(zoomed, (x, y), zoomed)
            x += side + margin
        y += side + margin

    preview_dir = MOD.parent / "_preview"
    preview_dir.mkdir(exist_ok=True)
    preview.save(preview_dir / "small_items_v2.png")


if __name__ == "__main__":
    main()
