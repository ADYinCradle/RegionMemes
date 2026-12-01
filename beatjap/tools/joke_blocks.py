"""Generate BeatJap's Gyokuon radio and Generalissimo telegraph models."""

from argparse import ArgumentParser
from math import sqrt
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw


TOOLS = Path(__file__).resolve().parent
COMMON = run_path(str(TOOLS.parents[1] / "region-meme/tools/joke_block_common.py"))
PixelBlock = COMMON["PixelBlock"]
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


def generalissimo_telegraph():
    g = PixelBlock("beatjap", ASSETS, "generalissimo_telegraph", "case", [34, 144, 0])
    iron, shadow, enamel, light, brass = ("#252d2b", "#394440", "#4f5d54", "#67756a", "#af9256")
    ink, edge, paper, lit = ("#992e29", "#ad9871", "#d9c8a0", "#f1e3ba")

    case = Image.new("RGB", (16, 16), enamel)
    draw = ImageDraw.Draw(case)
    draw.line((0, 0, 15, 0), fill=light)
    draw.line((0, 4, 15, 4), fill=shadow)
    draw.line((0, 5, 15, 5), fill=iron)
    for x in (2, 4, 6):
        draw.line((x, 2, x, 3), fill=shadow)
    draw.point([(1, 1), (8, 1)], fill=brass)
    g.tiles["case"] = case

    front = Image.new("RGB", (16, 16), enamel)
    draw = ImageDraw.Draw(front)
    draw.line((0, 0, 9, 0), fill=light)
    draw.line((0, 5, 9, 5), fill=shadow)
    draw.rectangle((3, 1, 7, 3), fill=iron)
    draw.line((4, 1, 6, 1), fill=brass)
    draw.line((4, 3, 6, 3), fill=shadow)
    draw.point((1, 2), fill=brass)
    draw.point((8, 4), fill=iron)
    g.tiles["main"] = front

    lid = Image.new("RGB", (16, 16), light)
    draw = ImageDraw.Draw(lid)
    draw.rectangle((0, 0, 8, 5), outline=shadow)
    draw.line((0, 0, 8, 0), fill="#849187")
    draw.rectangle((1, 2, 3, 4), fill=paper)
    draw.line((1, 2, 3, 2), fill=lit)
    draw.line((1, 4, 3, 4), fill=edge)
    for x in (5, 7):
        draw.line((x, 2, x, 4), fill=shadow)
    g.tiles["lid"] = lid

    wood = Image.new("RGB", (16, 16), "#795433")
    draw = ImageDraw.Draw(wood)
    draw.line((0, 0, 15, 0), fill="#a47a4b")
    draw.line((0, 1, 15, 1), fill="#553b2b")
    draw.rectangle((2, 5, 10, 6), fill="#89623e")
    draw.line((5, 10, 12, 10), fill="#68462e")
    g.tiles["base"] = wood

    slip = Image.new("RGB", (16, 16), paper)
    draw = ImageDraw.Draw(slip)
    draw.line((0, 0, 0, 6), fill=lit)
    draw.line((2, 0, 2, 6), fill=edge)
    draw.point((1, 1), fill="#b7a681")
    draw.rectangle((5, 0, 8, 4), fill=lit)
    draw.line((5, 4, 8, 4), fill=edge)
    draw.rectangle((6, 1, 7, 2), fill=ink)
    draw.point((7, 2), fill="#bd5546")
    draw.line((5, 6, 9, 6), fill=edge)
    draw.line((5, 7, 9, 7), fill=lit)
    draw.line((5, 8, 9, 8), fill=edge)
    g.tiles["slip"] = slip

    b = g.box
    sides = ("north", "south", "east", "west")
    plinth_edge = dict.fromkeys(sides, ("base", [0, 0, 11, 2]))
    b((4.75, 0, 4.5), (16, 1, 15.25), "base", faces=plinth_edge)
    side = dict.fromkeys(sides, ("case", [0, 0, 10, 6]))
    b((5.375, 1, 5.5), (15.5, 6, 14.5), "case",
      faces={**side, "north": ("main", [0, 0, 10, 6]), "up": ("case", [0, 0, 10, 9])})
    b((6, 6, 7.25), (15, 7.5, 13.25), "case",
      faces={"up": ("lid", [0, 0, 9, 6]), **dict.fromkeys(sides, ("case", [0, 4, 9, 6]))})

    # One diagonal fold leads out from the feed slot to the flat end on the ground.
    slot_y, slot_z = 3.6, 5.52
    length = 4.5
    reach = length / sqrt(2)
    fold_z, fold_y = slot_z - reach, slot_y - reach
    tape = ("slip", [0, 2, 3, 7])
    b((9.5, slot_y, slot_z - length), (12.25, slot_y + .10, slot_z), "slip",
      faces={"up": tape}, rotation=((9.5, slot_y, slot_z), "x", -45))
    b((9.5, 0, .5), (12.25, fold_y, fold_z), "slip",
      faces={"up": ("slip", [0, 0, 3, 2]), **dict.fromkeys(sides, ("slip", [5, 6, 8, 7]))})

    layers = dict.fromkeys(sides, ("slip", [5, 6, 10, 9]))
    b((.5, 0, 4.5), (4.5, .65, 9.5), "slip", faces=layers)
    b((.75, .65, 4.25), (4.75, .95, 9.25), "slip",
      faces={**layers, "up": ("slip", [5, 0, 9, 5])})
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
