"""Rebuild the four 176x202 electric processors with python -I and Pillow."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from industrial_ui import (COPPER, GOLD, IRON, JADE, LIGHT, SHADE, bevel, box, canvas,
                           common_sprites, cut, ghost, mark, metal, panel, pipe, pixels,
                           power_column, result, save_panel, screw, slot, stroke, track)


ARC, PLATE, PARTS, OIL = "arc_furnace", "plate_press", "vehicle_part_press", "oil_refinery"
# The last slot is the product. Oil has two material slots and a separate water bucket.
SLOTS = {
    ARC: [(10, 53), (31, 53), (111, 53)],
    PLATE: [(10, 45), (31, 45), (10, 66), (31, 66), (111, 53)],
    PARTS: [(10, 45), (31, 45), (20, 66), (111, 53)],
    OIL: [(10, 49), (31, 49), (10, 76), (101, 53)],
}


def emblem(im, kind):
    g = canvas(24, 20)
    if kind == ARC:
        for x in (5, 10, 15):
            pipe(g, x, 1, 8, True, IRON)
        metal(g, 2, 8, 20, 11, IRON)
        metal(g, 1, 6, 22, 5, COPPER)
        box(g, 6, 11, 12, 6, IRON[0])
        for x in (7, 11, 15):
            box(g, x, 12, 2, 4, "#ff9437")
            box(g, x, 14, 2, 2, "#ffec8d")
        box(g, 8, 17, 8, 1, COPPER[3])
    elif kind == OIL:
        pipe(g, 6, 3, 13)
        pipe(g, 15, 3, 14, True)
        metal(g, 2, 3, 9, 15, COPPER, 2)
        for y in (6, 12):
            metal(g, 1, y, 11, 4)
        metal(g, 13, 9, 9, 9, JADE)
        box(g, 16, 11, 3, 5, GOLD[4])
    else:
        for x in (3, 16):
            pipe(g, x, 6, 12, True, IRON)
        pipe(g, 10, 2, 10, True, GOLD)
        metal(g, 1, 3, 22, 6, JADE)
        metal(g, 8, 0, 9, 5)
        metal(g, 7, 10, 10, 4, COPPER)
        metal(g, 1, 15, 22, 5)
        if kind == PARTS:
            cut(g, 13, 2, 10, 10, IRON[0], 2)
            cut(g, 14, 3, 8, 8, GOLD[3], 2)
            screw(g, 16, 5, IRON)
    im.alpha_composite(g, (8, 3))


def slot_hint(which):
    masks = {
        "ingot": [".....0000000.", "....022222220", "...0222222200", "..02222222010",
                  ".022222220110", "000000000110.", "01111111010..", "0111111100...", ".00000000...."],
        "seeds": ["..00.....000.", ".0210...0220.", ".0210..02110.", ".010..01110..",
                  "..0....000...", ".....00...00.", "..00020..0210", ".022110..0110",
                  "011110....00.", ".0000........"],
        "output": [".....00.....", ".....00.....", ".....00.....", "..00000000..", "...000000...",
                   "....0000....", ".....00.....", "00........00", "000000000000"],
    }
    rows = masks[which]
    im = canvas(16, 16)
    pixels(im, (16-len(rows[0]))//2, (16-len(rows))//2, rows, ["#616560", "#717570", "#a7aba1"])
    return im


def arrow(p):
    im = canvas(36, 16)
    for i in range(16):
        d = min(i, 15-i)
        x = 0 if d >= 5 else 24
        box(im, x, i, 25+round(d*1.5)-x, 1, p[0])
        if d:
            box(im, x+1, i, 22+round(d*1.5)-x, 1, p[3] if d == 5 or d == 1 else p[2])
    for i in range(1, 7):
        box(im, 25+round(i*1.5)-2, i, 2, 1, p[3])
        box(im, 25+round(i*1.5)-2, 15-i, 2, 1, p[1])
    box(im, 1, 10, 23, 1, p[1])
    return im


def arc(im, s):
    # Three graphite electrodes in a ceramic-lined crucible.
    for x in (63, 72, 81):
        pipe(im, x, 31, 18, True, IRON)
        metal(im, x-1, 34, 7, 6, COPPER)
    cut(im, 55, 43, 40, 33, SHADE, 2)
    metal(im, 55, 42, 40, 32, IRON, 2)
    metal(im, 52, 40, 46, 7, JADE)
    metal(im, 53, 69, 44, 6)
    for x in (55, 91):
        for y in (41, 70):
            screw(im, x, y)
    for x in (54, 91):
        pipe(im, x, 48, 20, True, COPPER)
    bevel(im, 60, 47, 30, 22, "#252626", IRON[0], IRON[3])
    for x in (63, 72, 81):
        pipe(im, x, 48, 7, True, IRON)
    lit = s["arc_lit"] = canvas(28, 14)
    for x in (4, 13, 22):
        path = [(x, 0), (x-2, 3), (x+1, 3), (x-1, 7)]
        stroke(lit, path, "#49a4ec", 3)
        stroke(lit, path, "#ccf9ff")
        box(lit, x-1, 0, 4, 1, "#a5deea")
    for x, y in ((8, 4), (17, 6), (2, 7), (25, 5), (14, 5), (10, 1)):
        box(lit, x, y, 1, 1, "#ffca58")
    for x in range(28):
        h = (4, 5, 6, 6, 5, 5, 4, 4, 4)[x%9]
        box(lit, x, 14-h, 1, h, "#ff5d15")
        box(lit, x, 14-h, 1, 3, "#ffab1a")
        box(lit, x, 14-h, 1, 1+x%3//2, "#fff286")


def press(im, s, heavy):
    cut(im, 54, 40, 42, 36, SHADE, 2)
    metal(im, 54, 39, 42, 36, IRON, 2)
    bevel(im, 60, 44, 30, 24, "#252626", IRON[0], IRON[3])
    for x in (55, 90):
        pipe(im, x, 46, 23, True, IRON)
        metal(im, x-1, 61, 7, 6, COPPER)
    metal(im, 53, 67, 44, 8, JADE)
    metal(im, 62, 63, 26, 6)
    metal(im, 53, 38, 44, 8, JADE)
    for x in (55, 91):
        for y in (40, 69):
            screw(im, x, y)
    metal(im, 66, 31, 18, 11)
    pipe(im, 64, 34, 22, p=COPPER)
    if heavy:
        for x in (57, 83):
            cut(im, x, 30, 10, 12, IRON[0], 2)
            cut(im, x+1, 31, 8, 10, GOLD[3], 2)
            metal(im, x+2, 33, 6, 6)
    ram = s["ram"] = canvas(22, 12)
    if heavy:
        for x in (2, 15):
            pipe(ram, x, 0, 8, True, GOLD)
    else:
        bevel(ram, 6, 0, 10, 8, GOLD[3], GOLD[5], GOLD[1])
    metal(ram, 0, 6, 22, 6, COPPER)
    box(ram, 3, 10, 16, 1, GOLD[4])


def refinery(im, s):
    # Condenser, still and the diesel level in the output bucket.
    pipe(im, 61, 34, 26)
    pipe(im, 83, 34, 22, True)
    metal(im, 54, 32, 20, 43, COPPER, 3)
    for y in (39, 61):
        metal(im, 53, y, 22, 6)
        for x in (55, 69):
            screw(im, x, y+1)
    metal(im, 60, 46, 8, 14, GOLD)
    metal(im, 78, 44, 15, 31, JADE, 2)
    for y in (49, 55, 61):
        pipe(im, 77, y, 17)
    metal(im, 53, 69, 41, 6)
    track(im, 130, 48, 10, 46, True)
    pixels(im, 131, 32, ["...00...", "...00...", "..0330..", "..0430..", ".043330.",
                         "04333330", "04333330", "03333330", ".022220.", "..0000.."], COPPER)
    oil = s["oil_fill"] = canvas(10, 46)
    box(oil, 0, 0, 10, 46, COPPER[2])
    for x, c in ((0, 1), (1, 5), (2, 4), (8, 1), (9, 0)):
        box(oil, x, 0, 1, 46, COPPER[c])
    for y in (7, 21, 35):
        stroke(oil, [(4, y+2), (6, y)], COPPER[3])
    s["water_bucket_slot"] = ghost("bucket")


def generate():
    for kind, slots in SLOTS.items():
        im = panel(kind)
        emblem(im, kind)
        s = common_sprites()
        s["alert_output"] = mark(28)
        if kind in (ARC, OIL):
            s["alert_slot"] = mark(20)
        pipe(im, 45, 59, 107, p=IRON)
        power_column(im, s)
        for x in ((49,) if kind == OIL else (49, 99, 136)):
            metal(im, x, 57, 5, 9, GOLD)
        y, h = {ARC: (48, 25), PLATE: (41, 45), PARTS: (41, 45), OIL: (45, 24)}[kind]
        cut(im, 6, y+1, 45, h, LIGHT, 2)
        cut(im, 6, y, 45, h, SHADE, 2)
        if kind == OIL:
            cut(im, 6, 73, 24, 24, LIGHT, 2)
            cut(im, 6, 72, 24, 24, SHADE, 2)
        for loc in slots[:-1]:
            slot(im, *loc)
        result(im, *slots[-1])
        if kind == ARC:
            arc(im, s)
        elif kind == OIL:
            refinery(im, s)
        else:
            press(im, s, kind == PARTS)
        im.alpha_composite(arrow(("#767d74", "#858e81", "#a0a697", LIGHT)), (57, 79))
        s["burn_progress"] = arrow(("#284034", "#509739", "#8dcc4e", "#d7ff90"))
        s["burn_stopped"] = arrow(("#60401e", "#aa6c28", "#e8a538", "#ffe9a0"))
        s["input_slot"] = slot_hint("seeds" if kind == OIL else "ingot")
        s["output_slot"] = slot_hint("output")
        save_panel(kind, im, s)


if __name__ == "__main__":
    generate()
