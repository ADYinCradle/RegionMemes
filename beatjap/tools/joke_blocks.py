"""Generate BeatJap's Gyokuon radio and Generalissimo telegraph models."""

from argparse import ArgumentParser
from math import cos, radians, sin
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw


TOOLS = Path(__file__).resolve().parent
COMMON = run_path(str(TOOLS.parents[1] / "region-meme/tools/joke_block_common.py"))
Block, PixelBlock, grain = COMMON["Block"], COMMON["PixelBlock"], COMMON["grain"]
ASSETS = TOOLS.parent / "src/main/resources/assets/beatjap"


def gyokuon_radio():
    g = PixelBlock("beatjap", ASSETS, "gyokuon_radio", "wood", [27, 155, 0])
    wood = ("#463022", "#65432d", "#805737", "#96663e", "#ad7b4d")
    shadow, dark, body, light, highlight = wood
    veneer = Image.new("RGB", (16, 16), body)
    draw = ImageDraw.Draw(veneer)
    draw.line((0, 0, 15, 0), fill=highlight)
    draw.line((0, 15, 15, 15), fill=shadow)
    for x, y, length in ((1, 2, 7), (9, 3, 6), (4, 6, 9), (0, 8, 6), (7, 10, 7), (3, 12, 6)):
        draw.line((x, y, x + length - 1, y), fill=light)
        draw.line((x + 2, y + 1, x + length - 1, y + 1), fill=dark)
    g.tiles["wood"] = veneer

    # The speaker, tuning window and frame share the cabinet's north face.
    speaker = ("#58472f", "#715c3e", "#8c7350", "#a78b60", "#b79a6a")
    front = Image.new("RGB", (16, 16), shadow)
    draw = ImageDraw.Draw(front)
    draw.rectangle((2, 3, 13, 10), fill=dark)
    draw.line((1, 2, 14, 2, 14, 10), fill=light)
    draw.line((2, 3, 2, 10), fill=body)
    draw.rectangle((3, 3, 8, 10), fill=speaker[0])
    draw.rectangle((3, 4, 7, 9), fill=speaker[2])
    for y in (4, 6, 8):
        draw.line((3, y, 7, y), fill=speaker[3])
        draw.line((4, y + 1, 6, y + 1), fill=speaker[1])
        draw.point((4 if y == 6 else 6, y), fill=speaker[4])
    draw.rectangle((9, 4, 13, 7), fill="#33362b", outline=speaker[2])
    draw.line((10, 5, 12, 5), fill="#d5b779")
    draw.point((11, 6), fill="#ac703f")
    g.tiles["main"] = front

    top = g.tiles["wood"].copy()
    draw = ImageDraw.Draw(top)
    draw.line((0, 0, 14, 0, 14, 10), fill=highlight)
    draw.line((0, 1, 0, 10, 13, 10), fill=dark)
    # Just the off-white paper and its folded corner survive at block resolution.
    draw.rectangle((2, 2, 6, 5), fill="#a98d61")
    draw.rectangle((2, 2, 6, 4), fill="#dbcca0")
    draw.line((2, 2, 5, 2), fill="#e7d9b3")
    draw.point((6, 4), fill="#b7a47b")
    g.tiles["lid"] = top

    knob = Image.new("RGB", (16, 16), "#30281f")
    draw = ImageDraw.Draw(knob)
    draw.point((0, 0), fill="#a38a5b")
    draw.point((1, 0), fill="#786341")
    draw.point((1, 1), fill="#594936")
    g.tiles["knob"] = knob

    b = g.box
    trim = dict.fromkeys(("north", "south", "east", "west"), ("wood", [0, 15, 15, 16]))
    b((.5, 0, 2.5), (15.5, 1, 13.5), "wood", faces=trim)
    side = ("wood", [1, 1, 11, 11])
    b((1, 1, 3), (15, 11, 13), "wood",
      faces={"north": ("main", [1, 2, 15, 12]), "east": side, "west": side})
    cap = dict.fromkeys(("north", "south", "east", "west"), ("wood", [0, 0, 15, 1]))
    b((.5, 11, 2.5), (15.5, 12, 13.5), "wood",
      faces={**cap, "up": ("lid", [0, 0, 15, 11])})
    for x in (2.5, 5.5):
        b((x, 2, 2), (x + 2, 4, 3), "knob", faces={"north": ("knob", [0, 0, 2, 2])})
    return g


def telegraph_textures(g):
    g.materials(
        enamel=("#4d5851", "metal"), lid=("#69766b", "metal"),
        edge=("#36413b", "metal"), iron=("#303732", "metal"),
        shaft=("#777b6a", "metal"), brass=("#a38448", "metal"),
        brass_rim=("#c0a262", "metal"), bakelite=("#47362f", "matte"),
        wood=("#7f563a", "wood"), wood_dark=("#513629", "wood"),
        paper=("#dfd2aa", "matte"), paper_edges=("#b6a37a", "matte"),
    )

    tape = grain("telegraph tape", "#e3d7b0", "matte", (12, 24))
    draw = ImageDraw.Draw(tape)
    for x in (0, 11):
        draw.line((x, 0, x, 23), fill="#bba980")
    for y in (4, 11, 18):
        draw.line((3, y, 5, y), fill="#8c8064")
        draw.point((8, y), fill="#8c8064")
    g.tiles["tape"] = tape

    sheet = grain("sealed order", "#daceaa", "matte", (24, 28))
    draw = ImageDraw.Draw(sheet)
    draw.line((0, 27, 23, 27), fill="#bea880")
    draw.rectangle((12, 14, 20, 22), outline="#a64a3a")
    draw.line([(14, 20), (14, 16), (18, 16), (18, 20), (16, 20), (16, 18)], fill="#b25543")
    draw.point((18, 19), fill="#b25543")
    g.tiles["seal"] = sheet

    windings = grain("paper spool", "#c7b58a", "wood", (24, 12))
    draw = ImageDraw.Draw(windings)
    for y in (2, 5, 9):
        draw.line((0, y, 23, y), fill="#a89672")
    g.tiles["windings"] = windings


def paper_spool(g, x0, x1, y, z, radius, material):
    for low, high, width in ((-1, -.60, .64), (-.60, .60, 1), (.60, 1, .64)):
        g.box((x0, y + radius * low, z - radius * width), (x1, y + radius * high, z + radius * width), material)


def outgoing_tape(g):
    # Feed from the print slot onto the table in two bends, with matched endpoints.
    y, z = 3.56, 5.16
    g.box((8.05, y, z), (9.76, y + .065, 5.92), "paper_edges", faces={"up": "tape"})
    for length, angle in ((3.18, -45), (2.36, -22.5)):
        g.box((8.05, y, z - length), (9.76, y + .065, z), "paper_edges", faces={"up": "tape"},
              rotation=((8.9, y, z), "x", angle))
        y += length * sin(radians(angle))
        z -= length * cos(radians(angle))
    g.box((8.05, y, .30), (9.76, y + .065, z), "paper_edges", faces={"up": "tape"})


def dispatches(g):
    for x, z, angle, count in ((2.20, 6.83, 22.5, 4), (2.21, 11.3, -22.5, 3)):
        for i in range(count):
            dx = (i % 3 - 1) * .18
            y = i * .115
            g.box((x - 1.34 + dx, y, z - 1.93 + i * .06),
                  (x + 1.34 + dx, y + .13, z + 1.93 + i * .06), "paper_edges",
                  faces={"up": "seal" if i in (0, count - 1) else "paper"},
                  rotation=((x, 0, z), "y", angle))
    g.box((.94, .04, 2.19), (3.54, .15, 4.89), "paper_edges", faces={"up": "seal"},
          rotation=((2.24, .04, 3.54), "y", -22.5))


def generalissimo_telegraph():
    g = Block("beatjap", ASSETS, "generalissimo_telegraph", "enamel", [34, 144, 0])
    telegraph_textures(g)
    b = g.box
    b((4.35, 0, 3.52), (15.68, .39, 13.94), "wood_dark")
    b((4.56, .39, 3.66), (15.47, .96, 13.73), "wood")
    b((4.78, .96, 3.88), (15.25, 1.09, 13.52), "wood")
    b((5.24, 1.09, 5.17), (14.85, 1.64, 12.97), "iron")
    b((5.48, 1.64, 5.51), (14.61, 4.61, 12.66), "enamel")
    b((5.35, 4.61, 5.38), (14.73, 4.88, 12.78), "edge")

    # Dark mouth of the print assembly, with a pale strip coming through it.
    b((7.11, 3.18, 5.12), (10.72, 4.44, 5.54), "iron")
    b((7.32, 3.42, 5.07), (10.51, 4.11, 5.12), "bakelite")
    b((7.26, 4.08, 4.94), (10.57, 4.36, 5.16), "brass")
    for x in (6.79, 10.81):
        b((x, 3.32, 5.09), (x + .29, 4.44, 5.57), "shaft")

    # Recorder cover, flywheel and the exposed blank-paper spool.
    b((7.75, 4.88, 6.41), (14.06, 6.16, 11.95), "enamel")
    b((8.02, 6.16, 6.69), (13.82, 6.46, 11.68), "lid")
    b((8.49, 6.46, 7.04), (13.39, 6.61, 11.3), "enamel")
    for z in (7.29, 7.67, 8.05, 8.43, 8.81):
        b((11.02, 6.61, z), (13.09, 6.68, z + .13), "edge")
    b((4.9, 4.68, 7.21), (5.53, 5.81, 12.68), "edge")
    for z in (7.37, 12.22):
        b((4.98, 5.46, z), (5.46, 6.23, z + .34), "brass")
    paper_spool(g, 4.60, 4.93, 6.11, 9.98, .64, "brass_rim")
    paper_spool(g, 4.93, 5.24, 6.11, 9.98, 1.78, "edge")
    paper_spool(g, 5.24, 5.44, 6.11, 9.98, 1.67, "brass")
    paper_spool(g, 5.44, 7.33, 6.11, 9.98, 1.43, "windings")
    paper_spool(g, 7.33, 7.55, 6.11, 9.98, 1.74, "brass")
    b((7.54, 5.88, 9.67), (7.85, 6.34, 10.29), "shaft")

    b((11.82, 1.08, 3.03), (14.57, 1.22, 5.44), "wood_dark")
    b((12.08, 1.22, 3.22), (14.38, 1.47, 5.48), "bakelite")
    b((13.04, 1.47, 4.65), (13.53, 2.02, 5.19), "brass")
    b((13.08, 1.9, 3.69), (13.49, 2.12, 5.26), "brass",
      rotation=((13.28, 1.9, 4.86), "x", -22.5))
    b((12.75, 1.53, 3.51), (13.81, 1.85, 4.07), "bakelite")
    for x in (5.65, 14.28):
        for z in (5.68, 12.31):
            b((x - .13, 4.88, z - .13), (x + .13, 4.99, z + .13), "shaft")

    outgoing_tape(g)
    dispatches(g)
    return g


LANG = (
    ("beatjap", "gyokuon_radio", "玉音放送收音机", "Gyokuon Broadcast Radio",
     "杂音太大听不懂？6 元解锁白话版：我们投降了。",
     "Can't hear over the static? Pay ¥6 to unlock plain English: We surrender."),
    ("beatjap", "generalissimo_telegraph", "委员长「手谕」电报机", "Generalissimo's ‘Personal Orders’ Telegraph",
     "叮！重庆来电：二班机枪手往左挪半米。", "Ding! Cable from Chongqing: Second Squad machine gunner, scoot half a metre left."),
)


def blocks():
    return gyokuon_radio(), generalissimo_telegraph()


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", action="store_true", help="Only generate the Gyokuon radio.")
    for block in (gyokuon_radio(),) if parser.parse_args().pilot else blocks():
        block.bake()
