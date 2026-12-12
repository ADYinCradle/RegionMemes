"""176x202 industrial panels. Run with python -I and Pillow.

Player inventory starts at (8,120), hotbar at (8,178). Keep (176,30)
outside the right edge clear for the future side settings tab.
Fuel (17,73), diesel return (119,73), gauge origins (55,44), (152,48).
Battery dial (21,44), cells (96,47). Ambient dials (17,44), (87,44).
"""
from math import cos, radians, sin
from pathlib import Path

from PIL import Image, ImageDraw


TOOLS = Path(__file__).resolve().parent
ASSETS = TOOLS.parent / "src/main/resources/assets/beatjapgun"
GUI = ASSETS / "textures/gui"
SIZE = 176, 202
GEN, BAT, AMBIENT = "fuel_generator", "battery_box", "ambient_generator"

# Cast iron, fired enamel, cast brass and warm porcelain. Ramps run dark to light.
IRON = ("#222525", "#373c3b", "#59615d", "#818881", "#b2b7a9", "#e4e5d3")
JADE = ("#152826", "#203e38", "#30574c", "#427262", "#699480", "#97b5a0")
GOLD = ("#4c3524", "#82552d", "#b67e3e", "#d9a351", "#f2c779", "#ffebac")
COPPER = ("#542e22", "#87412b", "#b96038", "#df8954", "#f8b479", "#ffe7b0")
PAPER = ("#776f58", "#a39b7c", "#c6b795", "#e6d7ac", "#f6eac6", "#fff9dc")
FACE, SHADE, LIGHT = "#cecfc5", "#9b9f96", "#f1f2df"
LIP, DARK = "#f5f5ef", "#41423f"
WELL = "#8b8b87"


def canvas(w, h):
    return Image.new("RGBA", (w, h))


def box(im, x, y, w, h, col):
    im.paste(col, (x, y, x + w, y + h))


def stroke(im, pts, col, width=1):
    ImageDraw.Draw(im).line(pts, fill=col, width=width)


def cut(im, x, y, w, h, col, n=1):
    box(im, x, y + n, w, h - 2 * n, col)
    for i in range(n):
        box(im, x+n-i, y+i, w-2*(n-i), 1, col)
        box(im, x+n-i, y+h-1-i, w-2*(n-i), 1, col)


def bevel(im, x, y, w, h, fill, top, bottom):
    box(im, x, y, w, h, fill)
    stroke(im, [(x, y+h-2), (x, y), (x+w-2, y)], top)
    stroke(im, [(x+1, y+h-1), (x+w-1, y+h-1), (x+w-1, y+1)], bottom)


def metal(im, x, y, w, h, p=IRON, corner=1):
    cut(im, x, y, w, h, p[0], corner)
    bevel(im, x+1, y+1, w-2, h-2, p[2], p[4], p[1])


def screw(im, x, y, p=GOLD):
    cut(im, x, y, 4, 4, p[0])
    box(im, x+1, y, 2, 1, p[4])
    box(im, x+1, y+1, 2, 2, p[3])
    stroke(im, [(x+1, y+2), (x+2, y+1)], p[1])


def pixels(im, x, y, rows, palette):
    for i, row in enumerate(rows):
        for j, c in enumerate(row):
            if c != ".":
                box(im, x+j, y+i, 1, 1, palette[int(c)])


def slot(im, x, y):
    bevel(im, x-1, y-1, 18, 18, WELL, DARK, LIP)


def result(im, x, y):
    # A brass key line sets off the one removable stack from all input wells.
    cut(im, x-6, y-5, 28, 28, LIGHT, 2)
    cut(im, x-6, y-6, 28, 28, IRON[1], 2)
    bevel(im, x-5, y-5, 26, 26, JADE[2], JADE[4], JADE[1])
    bevel(im, x-3, y-3, 22, 22, WELL, DARK, LIP)
    for i in (x-3, x+14):
        box(im, i, y-5, 5, 1, GOLD[4])
        box(im, i, y+20, 5, 1, GOLD[3])


def pipe(im, x, y, length, vertical=False, p=COPPER):
    for a, tone in enumerate((0, 4, 2, 1, 0)):
        if vertical:
            box(im, x+a, y, 1, length, p[tone])
        else:
            box(im, x, y+a, length, 1, p[tone])


def emblem(im, kind):
    """A different hand-pixelled side elevation on every nameplate."""
    g = canvas(24, 20)
    cut(g, 1, 17, 22, 3, JADE[0])
    if kind == GEN:
        pipe(g, 5, 2, 14, True, IRON)
        bevel(g, 4, 1, 7, 3, IRON[2], IRON[5], IRON[0])
        pipe(g, 16, 4, 9, True)
        metal(g, 2, 8, 19, 11, IRON)
        metal(g, 1, 6, 14, 5, GOLD)
        box(g, 4, 11, 8, 6, IRON[0])
        pixels(g, 5, 11, ["...2..", ".232..", ".342.2", "244432", "234432"], COPPER)
        cut(g, 13, 9, 10, 9, IRON[0], 2)
        cut(g, 14, 10, 8, 7, GOLD[3], 2)
        cut(g, 15, 11, 6, 5, JADE[1])
        box(g, 17, 12, 2, 3, GOLD[5])
    elif kind == BAT:
        for x, p in ((4, COPPER), (15, IRON)):
            metal(g, x, 2, 5, 6, p)
        metal(g, 2, 7, 20, 12)
        for x in (4, 10, 16):
            bevel(g, x, 9, 4, 8, GOLD[3], GOLD[5], GOLD[1])
            box(g, x+1, 10, 2, 2, JADE[1])
        metal(g, 1, 5, 22, 5, JADE)
        box(g, 2, 6, 20, 1, JADE[5])
    elif kind == AMBIENT:
        metal(g, 9, 8, 6, 11, IRON)
        metal(g, 5, 16, 14, 4, JADE)
        for dx, dy in ((-7, -7), (7, -7), (7, 7), (-7, 7)):
            stroke(g, [(12, 9), (12+dx, 9+dy)], GOLD[1], 3)
            stroke(g, [(12+dx//2, 9+dy//2), (12+dx, 9+dy)], GOLD[4], 3)
        metal(g, 9, 6, 7, 7, JADE)
        screw(g, 11, 8)
    im.alpha_composite(g, (8, 3))


def panel(kind):
    im = canvas(*SIZE)
    cut(im, 0, 0, 176, 202, "#121413", 3)
    cut(im, 1, 1, 174, 200, "#5c615b", 2)
    cut(im, 1, 1, 172, 198, "#fffff8", 2)
    cut(im, 3, 3, 170, 196, "#c8c8c3")
    box(im, 1, 23, 174, 81, IRON[1])
    bevel(im, 1, 25, 174, 78, FACE, LIGHT, "#7f837b")
    box(im, 2, 26, 1, 75, "#e5e6d9")
    box(im, 172, 26, 2, 76, SHADE)
    box(im, 3, 26, 169, 1, "#b3b6aa")
    # Rolled lip of the inventory tray. Keep the vanilla 18px pitch and 4px break.
    box(im, 2, 104, 171, 1, LIP)
    for i in range(36):
        slot(im, 8+i%9*18, 120+i//9*18+(4 if i >= 27 else 0))
    cut(im, 1, 1, 174, 24, JADE[0], 2)
    cut(im, 1, 1, 173, 23, JADE[4], 2)
    cut(im, 3, 3, 171, 21, JADE[1])
    box(im, 3, 3, 169, 19, JADE[2])
    box(im, 3, 3, 169, 1, JADE[3])
    box(im, 3, 23, 170, 1, GOLD[2])
    box(im, 3, 23, 112, 1, GOLD[3])
    for x in (4, 168):
        screw(im, x, 11)
    emblem(im, kind)
    cut(im, 104, 6, 62, 15, JADE[3], 2)
    cut(im, 104, 5, 62, 15, JADE[0], 2)
    cut(im, 105, 6, 60, 13, "#1e312e")
    return im


LAMPS = {
    "run": ("#295031", "#46984f", "#7bda58", "#c9fc78", "#ffffd0"),
    "idle": ("#354743", "#50655e", "#84928b", "#b4c7b7", "#f1f8ee"),
    "wait": ("#7c3b20", "#c16b27", "#ffac33", "#ffdf67", "#fff7bd"),
    "stop": ("#721f1b", "#b33824", "#f55937", "#ff8b51", "#ffe7bc"),
}


def lamp(name):
    im = canvas(9, 9)
    pixels(im, 0, 0, ["..11111..", ".1100011.", "110555201", "105664321",
                     "105444421", "104443321", "110232201", ".1100011.", "..11111.."],
           [IRON[0], GOLD[2], *LAMPS[name]])
    return im


def mark(width, height=None):
    height = height or width
    im = canvas(width, height)
    for x, a in ((0, 1), (width-1, -1)):
        for y, b in ((0, 1), (height-1, -1)):
            for i, c in enumerate(("#862c1b", "#ff7846")):
                stroke(im, [(x+i*a, y+min(5, height//3)*b), (x+i*a, y+i*b), (x+5*a, y+i*b)], c)
    return im


def bolt(im, x, y):
    pixels(im, x, y, ["...0000", "..0540.", ".0540..", ".04300.", "0544440", "000340.",
                      "..040..", ".030...", ".00...."], GOLD)


def track(im, x, y, w, h, water=False):
    metal(im, x-5, y-4, w+10, h+8)
    bevel(im, x-1, y-1, w+2, h+2, "#2f3837", "#151f20", IRON[3])
    for i in range(11):
        j = y+round((h-1)*i/10)
        box(im, x-3, j, 2 if i%2 == 0 else 1, 1, PAPER[4 if i%2 == 0 else 1])
        if not water:
            box(im, x, j, w, 1, "#222a29")
    for i in (y-3, y+h+1):
        box(im, x-2, i, w+4, 1, GOLD[3])


def liquid(w, h, water=False, horizontal=False):
    im = canvas(w, h)
    p = (("#176599", "#2789cf", "#43b5ed", "#92e9ff", "#d4faff") if water else
         ("#914316", "#d4791d", "#f7a626", "#ffda4a", "#fff297"))
    box(im, 0, 0, w, h, p[2])
    if horizontal:
        for y, k in enumerate((4, 3, 2, 1, 0)):
            box(im, 0, y, w, 1, p[k])
        for x in range(5, w, 6):
            box(im, x, 0, 1, h, IRON[1])
    else:
        for x, c in ((0, 1), (1, 4), (2, 3), (w-2, 1), (w-1, 0)):
            box(im, x, 0, 1, h, p[c])
        for i in range(10):
            y = round(i*(h-1)/10)
            if water:
                if i%3 == 1:
                    stroke(im, [(4, y+3), (6, y+1)], p[3])
            else:
                box(im, 0, y+1, w-1, 1, p[3])
                box(im, 0, y, w, 1, IRON[1])
    return im


def power_column(im, sprites):
    track(im, 152, 48, 10, 46)
    bolt(im, 153, 32)
    sprites["energy_fill"] = liquid(10, 46)
    sprites["alert_gauge"] = mark(20, 54)


def common_sprites():
    return {"lamp_"+name: lamp(name) for name in LAMPS}


def polar(cx, cy, r, division):
    a = radians(6*(division-10))
    return cx + round(r*sin(a)), cy - round(r*cos(a))


def dial(im, sprites, x, y):
    # Bakelite housing, brass bezel, ivory scale. Only the pointer changes.
    cut(im, x, y+2, 66, 46, SHADE, 3)
    metal(im, x, y, 66, 46, IRON, 2)
    cut(im, x+3, y+3, 60, 40, GOLD[0], 2)
    cut(im, x+4, y+4, 58, 38, GOLD[2], 2)
    cut(im, x+4, y+4, 57, 37, GOLD[4], 2)
    cut(im, x+5, y+5, 56, 36, GOLD[3], 2)
    cut(im, x+6, y+6, 54, 34, IRON[1], 2)
    cut(im, x+7, y+7, 52, 32, PAPER[2])
    cut(im, x+7, y+9, 52, 30, PAPER[4])
    box(im, x+8, y+37, 50, 2, PAPER[3])
    cx, cy = x+33, y+35
    for i in range(21):
        p = JADE[3] if i >= 18 else IRON[1]
        stroke(im, [polar(cx, cy, 24, i), polar(cx, cy, 19 if i%5 == 0 else 22, i)], p)
    for i in range(20):
        stroke(im, [polar(cx, cy, 25, i), polar(cx, cy, 25, i+1)],
               IRON[2] if i < 17 else JADE[3])
    for a in (x+2, x+60):
        for b in (y+2, y+40):
            screw(im, a, b)
    for i in range(11):
        s = canvas(46, 28)
        q = polar(23, 23, 21, 2*i)
        stroke(s, [(24, 24), (q[0]+1, q[1]+1)], PAPER[2])
        stroke(s, [(23, 23), q], "#792e1e", 2)
        stroke(s, [(23, 23), q], "#d84128")
        cut(s, 19, 19, 9, 9, IRON[0], 2)
        cut(s, 20, 20, 7, 7, IRON[2], 2)
        screw(s, 21, 21)
        sprites[f"needle_{i}"] = s


def ghost(which):
    masks = {
        "coal": ["....0000....", "..0011110...", ".011221110..", ".0122111110.",
                 "011111101110", "011110001110", ".0110000110.", "..00000000.."],
        "bucket": ["000000000000", "022222222220", ".0111111110.", ".0211111110.",
                   ".0211111110.", "..02111110..", "..02111110..", "..01111110..", "...000000..."],
    }
    rows = masks[which]
    im = canvas(16, 16)
    pixels(im, (16-len(rows[0]))//2, (16-len(rows))//2, rows, ["#616560", "#717570", "#a7aba1"])
    return im


def generator(im, s):
    s["alert_slot"], s["alert_output"] = mark(20), mark(28)
    pipe(im, 25, 52, 31)
    pipe(im, 106, 52, 50)
    power_column(im, s)
    for x in (39, 112, 140):
        metal(im, x, 50, 5, 9, GOLD)
    # Firebox sits directly above the fuel well.
    cut(im, 10, 44, 30, 52, SHADE, 2)
    metal(im, 10, 43, 30, 52, IRON, 2)
    bevel(im, 14, 46, 22, 20, "#292c29", IRON[0], IRON[3])
    for x in (12, 36):
        for y in (46, 62):
            box(im, x, y, 2, 2, GOLD[3])
    pipe(im, 10, 66, 30, p=IRON)
    bevel(im, 15, 71, 20, 20, GOLD[2], GOLD[4], GOLD[1])
    slot(im, 17, 73)
    dial(im, s, 45, 32)
    fire = ["........3.....", ".......43.....", "......443.....", ".....34423....",
            "....344423..3.", "..3.344433..3.", ".333444443.33.", ".344445443343.",
            ".344455444443.", "34444555444443", "34445555544443", ".345555555543.",
            "..3455555543..", "....344443...."]
    pixels(im, 18, 49, fire, IRON[:3]+("#434746", "#505452", "#61655e"))
    s["lit_progress"] = canvas(14, 14)
    pixels(s["lit_progress"], 0, 0, fire, IRON[:3]+("#e5521d", "#ffa315", "#fff064"))
    water = s["water_track"] = canvas(20, 66)
    track(water, 5, 16, 10, 46, True)
    pixels(water, 6, 0, ["...00...", "...00...", "..0330..", "..0430..", ".043330.",
                         "04333330", "04333330", "03333330", ".022220.", "..0000.."],
           ["#21445a", "#285573", "#397eb6", "#48a8de", "#beefff"])
    s["water_fill"] = liquid(10, 46, True)
    bucket = s["empty_bucket_slot"] = canvas(28, 56)
    pipe(bucket, 12, 13, 22, True)
    metal(bucket, 10, 9, 9, 6, GOLD)
    result(bucket, 6, 34)
    coil = s["coil"] = canvas(20, 30)
    metal(coil, 2, 0, 16, 30)
    for y in range(4, 26, 5):
        pipe(coil, 0, y, 20)
    for k in ("coal", "bucket"):
        s[k+"_slot"] = ghost(k)


def battery(im, s):
    pipe(im, 72, 57, 26, p=IRON)
    metal(im, 79, 55, 6, 9, GOLD)
    dial(im, s, 11, 32)
    # Three linked cells, one charge level. Transparent gutters preserve the frame.
    cut(im, 89, 39, 76, 41, SHADE, 2)
    metal(im, 89, 38, 76, 40, JADE, 2)
    for x, p in ((96, COPPER), (149, IRON)):
        metal(im, x, 31, 9, 10, p)
        pipe(im, x-2, 34, 13, p=p)
    for x in (110, 133):
        metal(im, x, 35, 11, 6, GOLD)
    pipe(im, 88, 40, 78, p=IRON)
    pipe(im, 88, 73, 78, p=IRON)
    fill = s["energy_fill"] = canvas(62, 24)
    for x in (96, 119, 142):
        bevel(im, x-2, 45, 20, 28, GOLD[1], GOLD[3], GOLD[0])
        bevel(im, x-1, 46, 18, 26, "#293432", IRON[0], IRON[4])
        for i in range(4):
            box(im, x, 47+i*6, 16, 1, "#1e2524")
        box(im, x+1, 47, 2, 24, "#475759")
        segment = canvas(16, 24)
        for i in range(4):
            box(segment, 0, i*6, 16, 6, GOLD[1])
            box(segment, 0, i*6+1, 15, 1, GOLD[4])
            box(segment, 0, i*6+2, 15, 3, "#f6aa23")
            box(segment, 0, i*6+5, 15, 1, "#d4791d")
            box(segment, 1, i*6+1, 2, 5, "#ffeb86")
        fill.alpha_composite(segment, (x-96, 0))
    for x in (90, 160):
        for y in (40, 73):
            screw(im, x, y)
    for mode in ("open", "locked"):
        icon = s["lock_"+mode] = canvas(10, 10)
        p = COPPER if mode == "locked" else IRON
        x = 2 if mode == "locked" else 4
        stroke(icon, [(x, 5), (x, 1), (x+1, 0), (x+4, 0), (x+5, 1), (x+5, 3)], p[1])
        metal(icon, 0, 4, 9, 6, p)
        box(icon, 4, 6, 1, 2, p[0])


def ambient(im, s):
    pipe(im, 64, 52, 92)
    power_column(im, s)
    del s["alert_gauge"]
    dial(im, s, 7, 32)
    dial(im, s, 77, 32)


def save_panel(kind, im, sprites):
    dst = GUI / "sprites/container" / kind
    dst.mkdir(exist_ok=True, parents=True)
    im.save(GUI / "container" / f"{kind}.png")
    for name, sprite in sprites.items():
        sprite.save(dst / f"{name}.png")


if __name__ == "__main__":
    for kind, draw in ((GEN, generator), (BAT, battery), (AMBIENT, ambient)):
        background = panel(kind)
        sprites = common_sprites()
        draw(background, sprites)
        save_panel(kind, background, sprites)
