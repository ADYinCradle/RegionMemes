"""Generate BeatJap's Gyokuon radio and Generalissimo telegraph models."""

from itertools import product
from math import cos, radians, sin
from pathlib import Path
from runpy import run_path

from PIL import ImageDraw


TOOLS = Path(__file__).resolve().parent
COMMON = run_path(str(TOOLS.parents[1] / "region-meme/tools/joke_block_common.py"))
Block, grain = COMMON["Block"], COMMON["grain"]
ASSETS = TOOLS.parent / "src/main/resources/assets/beatjap"


# Single-texel strokes drawn directly into the note. Each glyph fits 13 × 13 texels.
GLYPHS = {
    "皇": (
        ((6, 0), (5, 2)), ((2, 2), (10, 2), (10, 6), (2, 6), (2, 2)), ((2, 4), (10, 4)),
        ((2, 8), (10, 8)), ((3, 10), (9, 10)), ((6, 8), (6, 12)), ((0, 12), (12, 12)),
    ),
    "军": (
        ((0, 4), (0, 1), (12, 1), (12, 4)), ((5, 4), (10, 4)), ((5, 3), (3, 7), (10, 7)),
        ((7, 5), (7, 12)), ((1, 10), (11, 10)),
    ),
    "大": (
        ((1, 4), (11, 4)), ((6, 0), (6, 5), (5, 8), (3, 10), (0, 12)),
        ((6, 5), (8, 9), (12, 12)),
    ),
    "会": (
        ((0, 5), (3, 3), (6, 0), (9, 3), (12, 5)), ((4, 5), (8, 5)), ((1, 7), (11, 7)),
        ((5, 7), (2, 11), (10, 11)), ((8, 9), (11, 12)),
    ),
    "员": (
        ((3, 0), (9, 0), (9, 3), (3, 3), (3, 0)), ((2, 9), (2, 5), (10, 5), (10, 9)),
        ((6, 6), (6, 8), (4, 10), (0, 12)), ((8, 10), (12, 12)),
    ),
}


def radio_note():
    note = grain("radio note", "#e1d3a8", "matte", (80, 19))
    draw = ImageDraw.Draw(note)
    draw.line((0, 18, 79, 18), fill="#b6a475")
    draw.polygon(((75, 18), (79, 14), (79, 18)), fill="#a99465")
    draw.line((0, 0, 79, 0), fill="#eadfbc")
    for i, character in enumerate("皇军大会员"):
        for stroke in GLYPHS[character]:
            draw.line([(x + 4 + i * 15, y + 3) for x, y in stroke], fill="#35261d")
    return note


def radio_textures(g):
    g.materials(
        walnut=("#835135", "wood"), end_grain=("#70452e", "wood"),
        polished=("#a27047", "wood"), base=("#432c25", "wood"),
        bronze=("#ac8750", "metal"), shadow=("#382820", "matte"),
        knob=("#704932", "matte"), bakelite=("#52372a", "matte"),
        tape=("#c0a677", "cloth"),
    )
    g.tiles["end_grain"] = g.tiles["end_grain"].rotate(90)
    g.tiles["note"] = radio_note()

    speaker = grain("radio speaker", "#725936", "cloth", (32, 24))
    draw = ImageDraw.Draw(speaker)
    for x, y in product(range(1, 32, 2), range(1, 24, 2)):
        draw.point((x - (y % 4 == 1), y), fill="#524126")
    g.tiles["speaker"] = speaker

    dial = grain("glass tuning scale", "#333a32", "matte", (24, 12))
    draw = ImageDraw.Draw(dial)
    draw.rectangle((1, 1, 22, 10), outline="#a58651")
    for x in range(3, 22, 2):
        draw.line((x, 3, x, 6 if x % 4 == 3 else 4), fill="#d2b676")
    draw.line((4, 8, 19, 8), fill="#897a57")
    draw.line((15, 2, 15, 8), fill="#cc7443")
    g.tiles["dial"] = dial


def dial_knob(g, x, y, z, radius):
    for lo, hi, r, material in ((z, z + .23, radius, "bakelite"),
                                (z - .26, z, radius * .83, "knob")):
        g.box((x - r, y - r * .62, lo), (x + r, y + r * .62, hi), material)
        for sign in (-1, 1):
            low, high = sorted((y + sign * r * .62, y + sign * r))
            g.box((x - r * .62, low, lo), (x + r * .62, high, hi), material)
    g.box((x - .095, y + .2, z - .29), (x + .095, y + .43, z - .26), "bronze")


def gyokuon_radio():
    g = Block("beatjap", ASSETS, "gyokuon_radio", "walnut", [24, 153, 0])
    radio_textures(g)
    b = g.box
    b((1.04, 0, 3.34), (14.96, .46, 12.68), "base")
    b((1.28, .46, 3.1), (14.72, .80, 12.63), "polished")
    b((1.62, .80, 3.44), (14.38, 8.73, 12.35), "walnut",
      faces={"west": "end_grain", "east": "end_grain"})
    b((1.85, 8.73, 3.63), (14.15, 9.28, 12.11), "walnut")
    b((2.24, 9.28, 3.92), (13.76, 9.58, 11.77), "polished")
    b((2.68, 9.58, 4.25), (13.32, 9.72, 11.48), "walnut")

    b((2.11, 1.26, 3.05), (13.89, 8.36, 3.46), "base")
    b((2.32, 1.47, 2.99), (13.68, 8.14, 3.05), "bronze")
    b((2.47, 1.62, 2.94), (13.53, 7.99, 2.99), "walnut")
    for x in (1.66, 13.72):
        b((x, .92, 3.20), (x + .62, 8.62, 3.49), "polished")
    b((2.12, 8.34, 3.16), (13.88, 8.56, 3.48), "polished")

    b((6.54, 1.89, 2.82), (13.30, 7.78, 2.97), "shadow")
    b((6.78, 2.10, 2.77), (13.06, 7.63, 2.83), "speaker")
    for x in (6.9, 8.37, 9.91, 11.46, 12.68):
        b((x, 2.17, 2.61), (x + .24, 7.55, 2.78), "bakelite")
        b((x + .045, 2.31, 2.57), (x + .19, 7.43, 2.61), "polished")
    for y in (2.04, 7.52):
        b((6.70, y, 2.57), (13.16, y + .18, 2.82), "bronze")

    b((6.22, 1.60, 2.68), (6.53, 8.01, 2.97), "polished")
    b((2.77, 5.24, 2.79), (6.04, 7.31, 2.97), "bakelite")
    b((2.93, 5.4, 2.73), (5.88, 7.15, 2.79), "bronze", faces={"north": "dial"})
    for x in (3.28, 5.36):
        dial_knob(g, x, 3.09, 2.71, .68)

    b((6.58, 4.33, 2.44), (13.18, 6.12, 2.63), "tape", faces={"north": "note"})
    b((6.57, 5.75, 2.39), (6.83, 6.26, 2.44), "tape")
    b((12.98, 4.22, 2.39), (13.19, 4.63, 2.44), "tape")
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
    for block in blocks():
        block.bake()
