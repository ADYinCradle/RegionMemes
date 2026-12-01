"""Generate all four joke blocks, their name fragment and the combined preview."""

from itertools import product
from pathlib import Path
from runpy import run_path

from PIL import ImageDraw


TOOLS = Path(__file__).resolve().parent
COMMON = run_path(str(TOOLS / "joke_block_common.py"))
ROOT = COMMON["ROOT"]
Block, grain = COMMON["Block"], COMMON["grain"]
ASSETS = TOOLS.parent / "common/src/main/resources/assets/regional_memes"


def table_textures(g):
    g.materials(
        walnut=("#815036", "wood"), post=("#774730", "wood"),
        trim=("#a76843", "wood"), dark=("#4e2f24", "wood"),
        stool=("#ad8150", "wood"), stool_legs=("#805a38", "wood"),
        porcelain=("#e5d9b7", "ceramic"), cobalt=("#476779", "ceramic"),
        crock=("#a58d67", "ceramic"), inner=("#ad9e81", "ceramic"),
        red_clay=("#993d29", "ceramic"), greens=("#526d31", "matte"),
        spring=("#91a551", "matte"), glaze=("#a85832", "ceramic"),
        crisp=("#c8773d", "matte"), dough=("#e2bc74", "matte"),
        broth=("#b77c3e", "ceramic"), dark_chop=("#743b30", "wood"),
    )
    g.tiles["post"] = g.tiles["post"].rotate(90)

    boards = grain("table boards", "#95603e", "wood", (24, 24))
    draw = ImageDraw.Draw(boards)
    for y in (5, 11, 17):
        draw.line((0, y, 23, y), fill="#77492f")
        draw.line((0, y + 1, 23, y + 1), fill="#a5714b")
    g.tiles["boards"] = boards

    carving = grain("chair carving", "#74462e", "wood", (24, 16))
    draw = ImageDraw.Draw(carving)
    motif = [(2, 10), (6, 10), (6, 5), (10, 5), (10, 8), (13, 8), (13, 5),
             (17, 5), (17, 10), (21, 10)]
    draw.line([(x, y + 1) for x, y in motif], fill="#4e2d21")
    draw.line(motif, fill="#ab714b")
    draw.line((3, 13, 20, 13), fill="#9a603d")
    g.tiles["carving"] = carving

    fish = grain("fish platter", "#d8d2ad", "ceramic", (24, 16))
    draw = ImageDraw.Draw(fish)
    draw.ellipse((1, 1, 22, 14), outline="#6c8490")
    draw.polygon([(3, 4), (7, 7), (11, 4), (17, 4), (20, 7), (19, 10),
                  (15, 11), (11, 11), (7, 9), (3, 12)], fill="#9a552e")
    draw.polygon([(8, 8), (11, 5), (17, 5), (19, 7), (17, 9), (12, 10)], fill="#d79552")
    for x in (11, 13, 15):
        draw.line((x, 6, x + 1, 9), fill="#b77540")
    draw.point((17, 6), fill="#422b22")
    draw.line((10, 11, 13, 8), fill="#60763c")
    draw.line((13, 5, 15, 3), fill="#86964a")
    draw.point((15, 12), fill="#9d3e2b")
    g.tiles["fish"] = fish


def dining_furniture(g):
    b = g.box
    b((4.86, 7.48, 1.42), (15.44, 7.75, 11.56), "dark")
    b((4.62, 7.75, 1.18), (15.66, 8.35, 11.8), "walnut", faces={"up": "boards"})
    b((4.79, 8.35, 1.35), (15.49, 8.48, 11.63), "trim", faces={"up": "boards"})
    for z in (1.65, 10.67):
        b((5.37, 6.15, z), (14.9, 7.48, z + .61), "walnut")
        b((5.79, 5.97, z + .05), (14.49, 6.15, z + .56), "trim")
    for x in (5.12, 14.54):
        b((x, 6.15, 2.24), (x + .62, 7.48, 10.72), "walnut")
        b((x + .04, 5.97, 2.67), (x + .57, 6.15, 10.24), "trim")
    for x, z in product((5.66, 14.58), (2.1, 10.85)):
        b((x - .45, .45, z - .45), (x + .45, 6.69, z + .45), "post")
        b((x - .59, 0, z - .59), (x + .59, .55, z + .59), "dark")
        b((x - .55, 5.55, z - .55), (x + .55, 6.57, z + .55), "trim")

    # Armchair at the head of the square table.
    for x, z in product((7.63, 12.1), (12.68, 15.35)):
        b((x - .31, 0, z - .31), (x + .31, 4.24, z + .31), "post")
    b((7.27, 1.49, 12.57), (12.48, 1.78, 12.87), "dark")
    for x in (7.39, 12.09):
        b((x, 1.53, 12.71), (x + .25, 1.81, 15.38), "post")
    b((7.14, 3.87, 12.2), (12.58, 4.49, 15.82), "walnut", faces={"up": "boards"})
    for x in (7.56, 11.74):
        b((x, 4.49, 15.06), (x + .48, 12.71, 15.66), "post")
    for x in (7.16, 12.13):
        b((x, 4.49, 12.63), (x + .34, 6.36, 12.97), "post")
        b((x - .11, 6.36, 12.19), (x + .45, 6.75, 15.58), "trim")
    b((7.92, 7.53, 15.06), (11.93, 7.89, 15.54), "trim")
    b((8.19, 7.88, 15.12), (11.61, 10.07, 15.48), "walnut", faces={"north": "carving"})
    b((7.94, 10.07, 15.03), (11.82, 10.44, 15.61), "trim")
    b((8.55, 10.44, 15.17), (11.27, 11.78, 15.43), "dark", faces={"north": "carving"})
    b((7.2, 12.06, 14.95), (12.57, 12.65, 15.75), "walnut", faces={"north": "carving"})
    b((8.27, 12.65, 14.98), (11.5, 13.05, 15.73), "trim")
    b((8.79, 13.05, 15.05), (10.98, 13.34, 15.67), "walnut")

    for x, z in product((.85, 3.65), (1.2, 3.52)):
        b((x - .23, 0, z - .24), (x + .23, 2.07, z + .24), "stool_legs")
    for z in (1.17, 3.51):
        b((.73, .75, z - .12), (3.79, 1.07, z + .12), "stool_legs")
    b((.43, 1.92, .8), (4.04, 2.16, 3.96), "stool_legs")
    b((.31, 2.16, .68), (4.16, 2.54, 4.07), "stool")
    ground_bowl(g, 1.96, 7.41)


def ground_bowl(g, x, z):
    g.layer(x, z, .55, .49, 0, .18, "crock")
    g.layer(x, z, .79, .70, .18, .45, "porcelain")
    g.layer(x, z, .94, .83, .45, .58, "cobalt")
    g.box((x - .64, .58, z - .50), (x + .64, .61, z + .50), "inner")
    for side in (-1, 1):
        dz = z + side * .65
        dx = x + side * .84
        g.box((x - .66, .58, dz - .18), (x + .66, .75, dz + .18), "porcelain")
        g.box((dx - .10, .58, z - .5), (dx + .10, .75, z + .5), "porcelain")


def supper(g):
    def dish(x, z, rx, rz, rim):
        g.layer(x, z, rx * .68, rz * .68, 8.48, 8.62, "crock")
        g.layer(x, z, rx, rz, 8.62, 8.83, rim)
        g.layer(x, z, rx * .95, rz * .93, 8.83, 8.90, "porcelain")

    dish(9.97, 6.47, 1.91, 1.35, "cobalt")
    g.box((8.48, 8.90, 5.71), (11.46, 8.98, 7.23), "porcelain", faces={"up": "fish"})

    dish(7.09, 3.33, 1.34, 1.22, "cobalt")
    for dx, dz, length, height in ((-.47, -.35, .78, .43), (.16, -.43, .69, .34),
                                   (-.30, .30, .86, .39), (.4, .27, .68, .47)):
        x, z = 7.09 + dx, 3.33 + dz
        g.box((x - length / 2, 8.9, z - .3), (x + length / 2, 8.9 + height, z + .3),
              "greens", faces={"up": "spring"}, rotation=((x, 8.9, z), "y", 22.5 if dx > 0 else -22.5))

    dish(13.6, 3.35, 1.34, 1.25, "red_clay")
    for dx, dz, h in ((-.48, -.38, .35), (.32, -.45, .38), (-.43, .31, .32),
                      (.33, .31, .50), (-.04, .02, .55)):
        x, z = 13.6 + dx, 3.35 + dz
        g.box((x - .31, 8.9, z - .26), (x + .31, 8.9 + h, z + .26), "glaze",
              faces={"up": "crisp"}, rotation=((x, 8.9, z), "y", -22.5 if dx > 0 else 22.5))

    dish(7.09, 9.62, 1.45, 1.27, "red_clay")
    for dx, dz in ((-.62, -.24), (.05, -.35), (.65, -.17), (-.41, .39), (.37, .35)):
        x, z = 7.09 + dx, 9.62 + dz
        g.box((x - .29, 8.90, z - .29), (x + .29, 9.24, z + .27), "crisp", faces={"up": "dough"})
        g.box((x - .21, 9.24, z - .23), (x + .18, 9.32, z + .18), "dough")

    dish(13.52, 9.45, 1.36, 1.22, "cobalt")
    g.layer(13.52, 9.45, 1.17, 1.05, 8.9, 9.33, "porcelain")
    g.layer(13.52, 9.45, .95, .84, 9.33, 9.35, "broth")
    for x, z, color in ((13.19, 9.73, "spring"), (13.83, 9.34, "dough"), (13.3, 9.21, "greens")):
        g.box((x - .14, 9.35, z - .1), (x + .14, 9.41, z + .09), color)

    for x, z, angle in ((8.95, 1.88, -22.5), (12.75, 11.1, 22.5)):
        for offset in (-.16, .16):
            g.box((x - 1, 8.48, z + offset), (x + 1, 8.59, z + offset + .09), "dark_chop",
                  rotation=((x, 8.48, z), "y", angle))


def shandong_head_table():
    g = Block("regional_memes", ASSETS, "shandong_head_table", "walnut", [31, 157, 0])
    table_textures(g)
    dining_furniture(g)
    supper(g)
    return g


def bedroll_textures(g):
    g.materials(
        underside=("#414830", "cloth"), olive=("#626d40", "cloth"),
        edge=("#454f32", "cloth"), fold=("#798153", "cloth"),
        border=("#8b8b5d", "cloth"), cushion=("#a29e72", "cloth"),
        cushion_side=("#7e7d56", "cloth"), welt=("#666746", "cloth"),
        webbing=("#7f6e4a", "cloth"), buckle=("#a39a70", "metal"),
    )
    cover = grain("bedroll cover", "#68764a", "cloth", (40, 40))
    draw = ImageDraw.Draw(cover)
    for x in (4, 15, 25, 35):
        draw.line((x, 0, x, 39), fill="#747f53")
        for y in range(1, 40, 3):
            draw.point((x - 1, y), fill="#596540")
    for x, y in ((6, 6), (30, 9), (2, 16), (20, 21), (32, 29), (7, 39)):
        draw.line([(x, y), (x + 2, y - 1), (x + 5, y - 1)], fill="#798358")
        draw.line([(x + 1, y + 1), (x + 3, y), (x + 5, y)], fill="#5c6841")
    g.tiles["cover"] = cover

    pillow = grain("bedroll pillows", "#b8ad80", "cloth", (20, 16))
    draw = ImageDraw.Draw(pillow)
    draw.line([(1, 10), (2, 12), (6, 14), (14, 14), (17, 12), (18, 10)], fill="#9b9165")
    draw.line([(2, 6), (4, 3), (7, 2), (14, 2), (16, 3)], fill="#c3b98e")
    g.tiles["pillow"] = pillow


def chengdu_double_bedroll():
    g = Block("regional_memes", ASSETS, "chengdu_double_bedroll", "olive", [56, 154, 0])
    bedroll_textures(g)
    b = g.box
    b((1.04, .01, 1.2), (14.96, .33, 14.88), "underside")
    b((1.24, .13, .62), (14.76, .66, 15.42), "olive")
    b((1.54, .11, .43), (14.46, .76, 15.67), "edge")
    b((1.5, .64, 9.94), (14.5, 1.02, 15.48), "fold")
    b((1.39, .55, 1.12), (14.61, 1.41, 9.95), "olive", faces={"up": "cover"})
    b((1.68, .55, .64), (14.32, 1.27, 1.12), "olive", faces={"up": "fold"})
    for low, high in ((1.35, 1.68), (14.32, 14.65)):
        b((low, .46, 1.03), (high, 1.46, 10.28), "edge")
        b((low + .04, 1.46, 1.14), (high - .04, 1.52, 10.28), "border")
    b((1.65, .64, 9.94), (14.35, 1.62, 10.63), "fold")
    b((1.65, 1.56, 10.34), (14.35, 1.69, 10.66), "border")
    b((1.92, 1.37, 9.55), (14.08, 1.49, 9.93), "fold")

    for x in (4.8, 11.2):
        g.layer(x, 13.05, 2.69, 1.68, 1.02, 1.20, "welt")
        g.layer(x, 13.05, 2.62, 1.59, 1.20, 1.80, "cushion_side")
        g.layer(x, 13.05, 2.48, 1.50, 1.80, 1.96, "cushion")
        b((x - 1.9, 1.96, 11.98), (x + 1.9, 2.19, 14.12), "cushion", faces={"up": "pillow"})
    for x in (3.22, 12.78):
        b((x - .25, .32, .39), (x + .25, 1.02, .66), "webbing")
        b((x - .25, 1.27, .65), (x + .25, 1.44, 1.1), "webbing")
        b((x - .25, 1.41, 1.1), (x + .25, 1.49, 2.05), "webbing")
        b((x - .34, 1.48, 1.62), (x + .34, 1.59, 1.92), "buckle")
        b((x - .22, 1.59, 1.73), (x + .22, 1.63, 1.84), "edge")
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
    beatjap = run_path(str(ROOT / "beatjap/tools/joke_blocks.py"))
    blocks = [shandong_head_table(), chengdu_double_bedroll(), *beatjap["blocks"]()]
    scenes = [block.bake() for block in blocks]
    fragment = {"zh_cn": {}, "en_us": {}}
    for namespace, name, zh, en, zh_tip, en_tip in (*LANG, *beatjap["LANG"]):
        key = f"block.{namespace}.{name}"
        fragment["zh_cn"].update({key: zh, f"{key}.tooltip": zh_tip})
        fragment["en_us"].update({key: en, f"{key}.tooltip": en_tip})
    COMMON["write_json"](ROOT / "_lang_fragment.json", fragment)
    COMMON["preview"](scenes)


if __name__ == "__main__":
    main()
