"""Generate the two GI-A5 arsenals' wall plaques and a Minecraft 26.3 preview.

Like G3/G4, each three-block plaque uses facing and part (0, 1, 2).
Seen from the front, part 0 is the rightmost block.
"""

import io
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
from typing import NamedTuple
from zipfile import ZipFile

from PIL import Image, ImageDraw


TOOLS = Path(__file__).resolve().parent
G3 = run_path(str(TOOLS / "plaque_assets.py"))
ASSETS, WORKTREE, VANILLA_JAR = (G3[name] for name in ("ASSETS", "WORKTREE", "VANILLA_JAR"))
PreviewMesh = G3["PreviewMesh"]
text_at, paste_center = G3["text_at"], G3["paste_center"]
NEAREST = Image.Resampling.NEAREST


class Finish(NamedTuple):
    paint: str
    wear: str
    highlight: str
    frame: str
    bevel: str
    ink: str


SPECS = (
    G3["PlaqueSpec"]("arsenal_sign_xiexiesuo", "修械所", "walnut",
                     "修械所牌匾", "Ordnance Repair Shop Plaque"),
    G3["PlaqueSpec"]("arsenal_sign_binggongchang", "兵工廠", "lacquer",
                     "兵工厂牌匾", "Arsenal Plaque"),
)
FINISHES = {
    "walnut": Finish("#cdbd98", "#beab84", "#d8c8a2", "#5e4531", "#a58054", "#362d23"),
    "lacquer": Finish("#3b3d32", "#33362d", "#47483a", "#25251f", "#83724e", "#ddc38b"),
}
# Three compact lettering marks are enough to read as a sign in inventory.
ICON_MARKS = {
    "walnut": (("##.", "##.", "#.#"), ("###", "##.", "#.#"), ("#.#", "##.", "#.#")),
    "lacquer": (("###", "#.#", "#.#"), ("###", ".#.", "###"), (".#.", "##.", "#.#")),
}
WALLS = {
    "walnut": ("tuff_bricks", "polished_tuff", "spruce"),
    "lacquer": ("bricks", "stone_bricks", "dark_oak"),
}
VANILLA_TILES = (
    "tuff_bricks", "polished_tuff", "bricks", "stone_bricks", "deepslate_tiles",
    "spruce_door_bottom", "spruce_door_top", "dark_oak_door_bottom", "dark_oak_door_top",
)


def plaque_face(spec):
    """Paint one continuous face so the grain and bevel cross both joins."""
    finish = FINISHES[spec.style]
    width = spec.columns * 16
    image = Image.new("RGB", (width, 16), finish.frame)
    paint = G3["grain"]((width - 4, 11), (finish.paint, finish.wear, finish.highlight), spec.id)
    image.paste(paint, (2, 2))

    draw = ImageDraw.Draw(image)
    draw.line((2, 1, width - 3, 1), fill=finish.bevel)
    draw.line((3, 2, width - 4, 2), fill=finish.highlight)
    draw.line((3, 12, width - 4, 12), fill=finish.wear)
    for x in (2, width - 3):
        draw.point((x, 6), fill=finish.bevel)
        draw.point((x, 7), fill=finish.frame)
    for _, column, _, character in spec.cells():
        left = column * 16 + (3 if column == 0 else 2)
        G3["stamp"](image, character, (left, 2), finish.ink)
    return image


def inventory_icon(spec):
    finish = FINISHES[spec.style]
    image = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(image)
    draw.rectangle((1, 4, 14, 11), fill=finish.paint, outline=finish.frame)
    draw.line((2, 4, 13, 4), fill=finish.bevel)
    draw.line((2, 5, 13, 5), fill=finish.highlight)
    draw.line((2, 10, 13, 10), fill=finish.wear)
    for x, mark in zip((3, 7, 11), ICON_MARKS[spec.style]):
        for dy, row in enumerate(mark):
            for dx, pixel in enumerate(row):
                if pixel == "#":
                    draw.point((x + dx, 6 + dy), fill=finish.ink)
    return image


def build_assets():
    tiles, models, icons = {}, {}, {}
    for spec in SPECS:
        board = plaque_face(spec)
        icons[spec.id] = inventory_icon(spec)
        for part, column, row, _ in spec.cells():
            name = f"{spec.id}_{part}"
            x = 16 * column
            tiles[name] = board.crop((x, 0, x + 16, 16))
            models[name] = G3["part_model"](spec, part, column, row)
    return tiles, models, icons


def preview_tiles(vanilla_jar, tiles):
    result = {name: tile.convert("RGBA") for name, tile in tiles.items()}
    with ZipFile(vanilla_jar) as jar:
        for name in VANILLA_TILES:
            data = jar.read(f"assets/minecraft/textures/block/{name}.png")
            with Image.open(io.BytesIO(data)) as source:
                result[name] = source.convert("RGBA")
    for spec in SPECS:
        name = f"g3_plaque_edge_{spec.style}"
        with Image.open(ASSETS / "textures/block" / f"{name}.png") as source:
            result[name] = source.convert("RGBA")
    return result


def facade(mesh, spec, models):
    wall, trim, door = WALLS[spec.style]

    def place(column, row, tile, start=(0, 0, 0), end=(16, 16, 16)):
        element = G3["fit_cuboid"](start, end, tile)
        mesh.add(element, mesh.tiles_by_name, (-16 * (column + 1), 16 * row, 0))

    for column in range(5):
        for row in range(3):
            if column == 2 and row < 2:
                half = "bottom" if row == 0 else "top"
                place(column, row, f"{door}_door_{half}", (0, 0, 3), (16, 16, 6))
            elif column in (0, 4) or row == 0:
                place(column, row, trim)
            else:
                place(column, row, wall)
        place(column, 3, "deepslate_tiles", (0, 0, -2), (16, 4, 16))
    mesh.add_display(spec, models, left=1, bottom=2, back=0)


def contact_sheet(vanilla_jar, tiles, models, icons):
    renderer = run_path(str(TOOLS / "fortification_assets.py"))
    tiles = preview_tiles(vanilla_jar, tiles)
    sheet = Image.new("RGB", (1080, 620), "#252724")
    draw = ImageDraw.Draw(sheet)
    text_at(draw, (26, 16), "Beatjap / Arsenal wall plaques", 26, "#f1e8d6")
    text_at(draw, (27, 49), "Three blocks wide, read from right to left", 15, "#c7c8ba")

    for index, spec in enumerate(SPECS):
        x = 26 + index * 524
        draw.rectangle((x, 83, x + 502, 593), fill="#31352f", outline="#55594d")
        text_at(draw, (x + 20, 98), spec.en_us, 21, "#f1e8d6")

        isolated = PreviewMesh(tiles, renderer)
        isolated.add_display(spec, models)
        front = isolated.render(180, 0, 8)
        paste_center(sheet, front, (x + 20, 132, x + 482, 254))
        draw.line((x + 20, 267, x + 482, 267), fill="#55594d")

        mounted = PreviewMesh(tiles, renderer)
        facade(mounted, spec, models)
        wall = mounted.render(157, 19, 3.7)
        paste_center(sheet, wall, (x + 20, 275, x + 482, 523))

        draw.rectangle((x + 20, 537, x + 60, 577), fill="#252724", outline="#55594d")
        draw.rectangle((x + 67, 537, x + 107, 577), fill="#252724", outline="#55594d")
        icon = icons[spec.id]
        paste_center(sheet, icon, (x + 20, 537, x + 61, 578))
        paste_center(sheet, icon.resize((32, 32), NEAREST), (x + 67, 537, x + 108, 578))
        text_at(draw, (x + 120, 549), "16 x 16 inventory sprite", 14, "#c7c8ba")
    return sheet


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--vanilla-jar", type=Path, default=VANILLA_JAR,
                        help="Minecraft 26.3 client jar for the preview masonry and doors")
    args = parser.parse_args()

    tiles, models, icons = build_assets()
    preview = contact_sheet(args.vanilla_jar, tiles, models, icons)
    G3["write_assets"](SPECS, tiles, models, icons)
    destination = WORKTREE / "_preview" / "gi-a5-arsenal-signs.png"
    destination.parent.mkdir(exist_ok=True)
    preview.save(destination)


if __name__ == "__main__":
    main()
