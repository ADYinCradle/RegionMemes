"""Generate the Eight Immortals table and double bedroll models and textures."""

from itertools import product
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw


TOOLS = Path(__file__).resolve().parent
COMMON = run_path(str(TOOLS / "joke_block_common.py"))
PixelBlock, plank_tile = COMMON["PixelBlock"], COMMON["plank_tile"]
ASSETS = TOOLS.parent / "common/src/main/resources/assets/regional_memes"


def shandong_head_table():
    g = PixelBlock("regional_memes", ASSETS, "shandong_head_table", "wood", [38, 142, 0])
    wood = ("#493020", "#67452d", "#825936", "#986d44", "#ac8054")
    g.tiles["wood"] = plank_tile(wood)
    g.tiles["main"] = g.tiles["wood"].copy()
    draw = ImageDraw.Draw(g.tiles["main"])
    draw.rectangle((0, 0, 14, 14), outline=wood[1])
    draw.line((0, 14, 0, 0, 14, 0), fill=wood[4])

    shadow, dark, body, light, highlight = wood
    post = Image.new("RGB", (16, 16), body)
    draw = ImageDraw.Draw(post)
    draw.line((0, 0, 0, 15), fill=light)
    draw.line((1, 0, 1, 15), fill=dark)
    draw.line((0, 5, 0, 10), fill=body)
    draw.rectangle((4, 0, 12, 6), fill=dark)
    draw.rectangle((5, 1, 11, 5), fill=body, outline=light)
    draw.line((6, 1, 10, 1), fill=highlight)
    draw.line((4, 6, 12, 6), fill=shadow)
    draw.line((6, 3, 7, 3, 8, 4, 9, 3, 10, 3), fill=dark)
    g.tiles["post"] = post

    ceramic = ("#484b43", "#627762", "#a0ac82", "#c7bf96", "#e5ddbd")
    dishes = Image.new("RGB", (16, 16), ceramic[1])
    draw = ImageDraw.Draw(dishes)
    draw.line((0, 0, 3, 0), fill=ceramic[3])
    for x, filling, glint in ((0, "#627841", "#8d9c57"),
                              (5, "#aa5832", "#cd7e43"),
                              (10, "#8d6748", "#bd945d")):
        draw.rectangle((x, 2, x + 3, 4), fill=ceramic[4])
        draw.line((x, 4, x + 3, 4), fill=ceramic[3])
        draw.point([(x, 2), (x + 3, 4)], fill=ceramic[2])
        draw.line((x + 1, 3, x + 2, 3), fill=filling)
        draw.point((x + 2, 3), fill=glint)
    draw.rectangle((0, 6, 2, 8), fill=ceramic[4])
    draw.point((1, 7), fill=ceramic[0])
    draw.point((1, 8), fill=ceramic[3])
    g.tiles["dishes"] = dishes

    b = g.box
    sides = ("north", "south", "east", "west")
    edge = dict.fromkeys(sides, ("wood", [0, 0, 15, 1]))
    apron = dict.fromkeys(sides, ("wood", [0, 1, 13, 3]))
    b((.5, 12, .5), (15.5, 13, 15.5), "wood",
      faces={**edge, "up": ("main", [0, 0, 15, 15])})
    b((1.5, 10.5, 1.5), (14.5, 12, 14.5), "wood", faces=apron)
    posts = dict.fromkeys(sides, ("post", [0, 0, 2, 11]))
    for x, z in product((1.75, 12.5), repeat=2):
        b((x, 0, z), (x + 1.75, 10.5, z + 1.75), "wood", faces=posts)
    rim = dict.fromkeys(sides, ("dishes", [0, 0, 4, 1]))
    for x, z, u in ((2.75, 3, 0), (9.25, 4.5, 5), (5.75, 9.5, 10)):
        b((x, 13, z), (x + 4, 13.5, z + 3), "dishes",
          faces={**rim, "up": ("dishes", [u, 2, u + 4, 5])})

    # The second cell holds the armchair, stool and small bowl.
    seat_edge = dict.fromkeys(sides, ("wood", [0, 0, 9, 1]))
    b((6.5, 7, 19.5), (15.25, 8, 29.75), "wood",
      faces={**seat_edge, "up": ("wood", [1, 0, 10, 10])})
    for x in (6.75, 13.75):
        b((x, 0, 20), (x + 1.25, 10, 21.25), "wood", faces=posts)
        b((x, 0, 28.5), (x + 1.25, 15.5, 29.75), "wood", faces=posts)
        arm = ("wood", [0, 0, 10, 1])
        b((x - .25, 10, 19.5), (x + 1.5, 11, 29.75), "wood",
          faces={"east": arm, "west": arm, "up": ("wood", [0, 0, 2, 10])})
    panel = ("post", [4, 0, 13, 7])
    b((7.75, 9, 28.75), (14, 15, 29.5), "wood", faces={"north": panel, "south": panel})
    b((6.5, 15, 28.25), (15.25, 16, 30), "wood", faces=seat_edge)

    stool_edge = dict.fromkeys(sides, ("wood", [0, 0, 5, 1]))
    b((.75, 3, 24.5), (5.5, 4, 29.5), "wood",
      faces={**stool_edge, "up": ("wood", [0, 0, 5, 5])})
    for x in (1, 4.25):
        b((x, 0, 25), (x + 1, 3, 29), "wood", faces={"east": ("post", [0, 0, 4, 3]),
                                                     "west": ("post", [0, 0, 4, 3])})
    b((1.5, 0, 20), (4.25, 1.25, 22.75), "dishes",
      faces={**rim, "up": ("dishes", [0, 6, 3, 9])})
    return g


def chengdu_double_bedroll():
    g = PixelBlock("regional_memes", ASSETS, "chengdu_double_bedroll", "canvas", [58, 135, 0])
    shadow, dark, olive, light, binding = ("#3d4828", "#505d34", "#657445", "#738350", "#87925b")
    cover = Image.new("RGB", (16, 16), olive)
    draw = ImageDraw.Draw(cover)
    draw.line((1, 0, 14, 0), fill=dark)
    draw.line((1, 1, 1, 10, 14, 10, 14, 1), fill=dark)
    draw.line((2, 8, 13, 8), fill=shadow)
    draw.line((2, 9, 13, 9), fill=binding)
    for x, y, length in ((3, 2, 4), (10, 3, 3), (6, 5, 5), (2, 6, 3)):
        draw.line((x, y, x + length - 1, y), fill=light)
        draw.line((x + 1, y + 1, x + length - 1, y + 1), fill=dark)
    g.tiles["main"] = cover

    canvas = Image.new("RGB", (16, 16), dark)
    draw = ImageDraw.Draw(canvas)
    draw.line((0, 12, 15, 12), fill=light)
    draw.line((0, 14, 15, 14), fill=olive)
    draw.line((0, 15, 15, 15), fill=shadow)
    draw.rectangle((1, 0, 14, 14), outline=olive)
    draw.line((2, 1, 13, 1), fill=light)
    g.tiles["canvas"] = canvas

    hemp_shadow, hemp_dark, hemp, hemp_light, hemp_high = (
        "#6e6844", "#898057", "#a49b6d", "#b7ac7b", "#c8bb87",
    )
    pillow = Image.new("RGB", (16, 16), hemp_shadow)
    draw = ImageDraw.Draw(pillow)
    draw.rectangle((1, 1, 5, 4), fill=hemp_dark)
    draw.rectangle((1, 1, 5, 3), fill=hemp)
    draw.line((2, 1, 4, 1), fill=hemp_light)
    draw.line((2, 2, 3, 2), fill=hemp_high)
    draw.point((1, 3), fill=hemp_dark)
    draw.line((1, 5, 5, 5), fill=hemp)
    draw.line((2, 5, 4, 5), fill=hemp_light)
    g.tiles["pillow"] = pillow

    b = g.box
    base = dict.fromkeys(("north", "south", "east", "west"), ("canvas", [0, 14, 16, 16]))
    b((.5, 0, 0), (15.5, 1, 16), "canvas", faces=base)
    sides = dict.fromkeys(("north", "south", "east", "west"), ("canvas", [0, 12, 16, 14]))
    b((1, 1, .5), (15, 2.5, 11.5), "canvas", faces={**sides, "up": ("main", [1, 0, 15, 11])})
    seam = dict.fromkeys(("north", "south", "east", "west"), ("pillow", [1, 5, 6, 7]))
    for x in (2, 9):
        b((x, 1, 11.75), (x + 5, 3, 15.75), "canvas",
          faces={**seam, "up": ("pillow", [1, 1, 6, 5])})
    return g


LANG = (
    ("regional_memes", "shandong_head_table", "山东「媳妇不上桌」八仙桌",
     "Shandong ‘No Wives at the Table’ Eight Immortals Table",
     "媳妇不许上桌，鬼子倒先上桌了。", "The wife isn't allowed at the table. The invaders got served first."),
    ("regional_memes", "chengdu_double_bedroll", "成都「好兄弟」双人军用睡袋",
     "Chengdu ‘Just Bros’ Double Army Bedroll",
     "成都军需特供：一个睡袋，两个兄弟，别问。", "Chengdu Quartermaster Special: one sleeping bag, two bros, no questions."),
)


def main():
    shandong_head_table().bake(adjacent_parts=("table", "chair"))
    chengdu_double_bedroll().bake()


if __name__ == "__main__":
    main()
