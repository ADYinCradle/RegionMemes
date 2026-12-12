"""176x202 machining panels. Run with python -I and Pillow.

The inventory starts at (8,120), hotbar at (8,178).
Steel furnace: inputs (11,53), (32,53), fuel (68,73), result (141,53).
Flame (69,49), 14x14 from below. Arrow (95,53), 36x16 from the left.
"""
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace


TOOLS = Path(__file__).resolve().parent
ui = SimpleNamespace(**run_path(str(TOOLS / "industrial_ui.py")))
LATHE, PRESS, FURNACE = "machine_lathe", "ammo_press", "steel_furnace"
SLOTS = {
    LATHE: [(21, 43), (21, 62), (141, 47), (21, 81), (131, 81), (151, 81)],
    PRESS: [(21, 43), (21, 62), (21, 81), (141, 47)],
    FURNACE: [(11, 53), (32, 53), (68, 73), (141, 53)]
}


def emblem(im, kind):
    g = ui.canvas(24, 20)
    if kind == LATHE:
        ui.metal(g, 1, 5, 8, 11, ui.JADE)
        ui.metal(g, 7, 4, 5, 9)
        ui.bevel(g, 11, 7, 8, 3, ui.GOLD[3], ui.GOLD[5], ui.GOLD[0])
        ui.metal(g, 17, 6, 5, 10, ui.JADE)
        ui.pipe(g, 1, 13, 22, p=ui.IRON)
        ui.box(g, 3, 17, 4, 2, ui.IRON[2])
        ui.box(g, 17, 17, 4, 2, ui.IRON[2])
        ui.screw(g, 11, 12)
        ui.box(g, 3, 7, 2, 2, ui.GOLD[5])
        ui.pixels(g, 12, 1, ["..4..", "4.3.4", ".3.3."], ui.GOLD)
    elif kind == PRESS:
        ui.pipe(g, 4, 5, 12, True, ui.IRON)
        ui.pipe(g, 15, 5, 12, True, ui.IRON)
        ui.pipe(g, 9, 3, 9, True, ui.GOLD)
        ui.metal(g, 2, 2, 19, 6, ui.JADE)
        ui.metal(g, 8, 0, 7, 5, ui.IRON)
        ui.box(g, 8, 10, 7, 2, ui.GOLD[4])
        ui.box(g, 8, 12, 7, 1, ui.GOLD[0])
        ui.metal(g, 2, 15, 19, 5, ui.IRON)
        ui.stroke(g, [(18, 6), (22, 2)], ui.GOLD[4], 2)
        ui.box(g, 21, 0, 3, 3, ui.COPPER[3])
    else:
        ui.pipe(g, 6, 1, 8, True, ui.IRON)
        ui.metal(g, 5, 0, 8, 4, ui.IRON)
        ui.metal(g, 3, 6, 18, 13, ui.IRON)
        ui.metal(g, 2, 5, 20, 5, ui.COPPER)
        ui.bevel(g, 6, 10, 12, 8, ui.IRON[0], ui.IRON[1], ui.GOLD[2])
        ui.pixels(g, 8, 10, ["....2...", "...32...", "..232.2.", "2.34322.",
                          "32344332", "34454443", ".455554."], ui.COPPER)
    im.alpha_composite(g, (8, 3))


def ghost(which):
    masks = {
        "ingot": [".....0000000.", "....022222220", "...0222222200", "..02222222010",
                  ".022222220110", "000000000110.", "01111111010..", "0111111100...", ".00000000...."],
        "blueprint": ["000000000...", "0222222210..", "02000000210.", "022222222210", "020002002210",
                      "020202022210", "020002222210", "022222000210", "020022222210", "022222222210",
                      "011111111110", ".0000000000."],
        "template": ["..0000000..", ".011222110.", "01222022210", "01220002210", "01201010210",
                     "01211011210", "01211011210", "01211111210", "01122222110", ".000000000."],
        "base": ["......0......", "....00200....", "..002222200..", "0022222222200",
                 "0100222220010", "0111002001110", "0111110111110", "0111110111110", "0011110111100",
                 "..001101100..", "....00000...."],
        "case": ["..00000..", "..02110..", ".0211110.", ".0211110.", ".0211110.", ".0211110.",
                 ".0211110.", ".0211110.", ".0111110.", "022222110", "000000000"],
        "powder": [".....00.....", "....0220....", "....0210....", "...022110...", ".002211210..",
                   "02111111110.", "011112111110", ".0000111000.", ".....000...."],
        "output": [".....00.....", ".....00.....", ".....00.....", "..00000000..", "...000000...",
                   "....0000....", ".....00.....", "00........00", "000000000000"],
    }
    rows = masks[which]
    im = ui.canvas(16, 16)
    ui.pixels(im, (16-len(rows[0]))//2, (16-len(rows))//2, rows, ["#616560", "#717570", "#a7aba1"])
    return im


def arrow(p):
    im = ui.canvas(36, 16)
    for i in range(16):
        d = min(i, 15-i)
        x = 0 if d >= 5 else 24
        ui.box(im, x, i, 25+round(d*1.5)-x, 1, p[0])
        if d:
            ui.box(im, x+1, i, 22+round(d*1.5)-x, 1, p[3] if d == 5 or d == 1 else p[2])
    for i in range(1, 7):
        ui.box(im, 25+round(i*1.5)-2, i, 2, 1, p[3])
        ui.box(im, 25+round(i*1.5)-2, 15-i, 2, 1, p[1])
    ui.box(im, 1, 10, 23, 1, p[1])
    return im


def button(state, w, h):
    # The existing press .mcmeta uses nine-slice with a two-pixel border.
    im = ui.canvas(w, h)
    p = {"": ("#444843", "#b1b5aa", "#e7ecda", "#737c73"),
         "_selected": ("#674015", "#e5ba64", "#fff29f", "#ce8825"),
         "_highlighted": ("#fffdea", "#bedacc", "#f7fff3", "#66887a"),
         "_disabled": ("#60635c", "#858a82", "#9b9e96", "#777b72")}[state]
    ui.box(im, 0, 0, w, h, p[0])
    ui.bevel(im, 1, 1, w-2, h-2, *p[1:])
    return im


def controls(im, s, kind):
    # Recessed list with a shared input column, result bezel and travel indicator.
    for x in (40, 127):
        ui.box(im, x, 32, 1, 65, "#a3a89e")
        ui.box(im, x+1, 32, 1, 65, "#efeee0")
    for i, pos in enumerate(SLOTS[kind]):
        (ui.result if i == (2 if kind == LATHE else 3) else ui.slot)(im, *pos)
    ui.bevel(im, 131, 71, 36, 7, ui.IRON[1], ui.IRON[0], ui.LIGHT)
    for name, p in (("progress", ("#d1fa8d", "#90d457", "#76c445", "#568f38", "#3c6834")),
                    ("progress_stopped", ("#ffef9b", "#ffc553", "#e6a245", "#b57932", "#885c29"))):
        s[name] = ui.canvas(34, 5)
        for y, c in enumerate(p):
            ui.box(s[name], 0, y, 34, 1, c)
    ui.bolt(im, 43, 108)
    ui.bevel(im, 52, 109, 31, 7, ui.IRON[1], ui.IRON[0], ui.LIGHT)
    s["energy_fill"] = ui.liquid(29, 5, horizontal=True)
    s["alert_gauge"] = ui.mark(33, 9)
    s["output_slot"] = ghost("output")
    states = ("", "_selected", "_highlighted", "_disabled")
    if kind == LATHE:
        ui.bevel(im, 43, 42, 82, 56, "#585f56", ui.IRON[1], ui.LIP)
        for i in range(12):
            ui.bevel(im, 44+i%4*18, 43+i//4*18, 18, 18, "#80867c", "#747a70", "#899083")
        ui.box(im, 117, 43, 7, 54, "#454d47")
        for state in states:
            s["recipe"+state] = button(state, 18, 18)
        for state in ("", "_disabled"):
            t = s["scroller"+state] = button(state, 8, 15)
            for y in (5, 7, 9):
                ui.box(t, 2, y, 4, 1, ui.IRON[3] if state else ui.IRON[2])
        for name in ("blueprint", "template", "base", "coal", "ingot"):
            s[name+"_slot"] = ui.ghost(name) if name == "coal" else ghost(name)
        # On short lists replace the vacant third row with the selected result.
        caption = s["recipe_caption"] = ui.canvas(82, 19)
        ui.box(caption, 0, 0, 82, 19, ui.FACE)
        ui.box(caption, 0, 0, 82, 1, ui.LIP)
        stamps = [
            ["....000000.", "...03333330", "..032222300", ".0322223000", "0000000010.",
             "011111010..", "00000000..."],
            [".....0.....", "....00.....", "...020.....", "...0210.0..", ".01022100..",
             ".02232220..", "0023332210.", "0133333210.", ".01333210..", "..000000..."],
            [".0000000...", ".03333300..", ".030003030.", ".033333000.", ".030003330.",
             ".033333330.", ".030000030.", ".033333330.", ".000000000."]]
        for stamp, y in zip(stamps, (48, 65, 85)):
            ui.pixels(im, 7, y, stamp, ["#555f56", "#79847b", "#a2ab9e", ui.LIGHT])
        for x in (131, 151):
            ui.box(im, x, 98, 16, 1, ui.GOLD[2])
    else:
        ui.bevel(im, 43, 42, 82, 40, "#404a43", ui.IRON[1], ui.LIP)
        for state in states:
            s["button"+state] = button(state, 38, 16)
        for state, p in (("", ui.JADE), ("_highlighted", ui.GOLD), ("_disabled", ui.IRON)):
            t = s["press"+state] = ui.canvas(38, 16)
            ui.metal(t, 0, 0, 38, 16, p)
            if not state:
                ui.box(t, 2, 2, 34, 12, ui.JADE[3])
            elif state == "_disabled":
                ui.bevel(t, 0, 0, 38, 16, "#797f76", ui.IRON[2], ui.LIGHT)
        for name in ("case", "powder", "ingot"):
            s[("lead" if name == "ingot" else name)+"_slot"] = ghost(name)
        t = s["unused_slot"] = ui.canvas(16, 16)
        ui.box(t, 0, 0, 16, 16, "#777a74")
        for i in range(-12, 16, 5):
            ui.stroke(t, [(i, 15), (i+15, 0)], "#62645e", 2)


def furnace(im, s):
    ui.pipe(im, 46, 59, 24, p=ui.IRON)
    ui.metal(im, 54, 57, 5, 9, ui.GOLD)
    ui.cut(im, 7, 49, 45, 25, ui.LIGHT, 2)
    ui.cut(im, 7, 48, 45, 25, ui.SHADE, 2)
    for loc in SLOTS[FURNACE][:2]:
        ui.slot(im, *loc)
    ui.result(im, *SLOTS[FURNACE][3])
    # The firebox above the fuel well matches the fuel generator.
    ui.cut(im, 61, 44, 30, 52, ui.SHADE, 2)
    ui.metal(im, 61, 43, 30, 52, ui.IRON, 2)
    ui.bevel(im, 65, 46, 22, 20, "#292c29", ui.IRON[0], ui.IRON[3])
    for x in (63, 87):
        for y in (46, 62):
            ui.box(im, x, y, 2, 2, ui.GOLD[3])
    ui.pipe(im, 61, 66, 30, p=ui.IRON)
    ui.bevel(im, 66, 71, 20, 20, ui.GOLD[2], ui.GOLD[4], ui.GOLD[1])
    ui.slot(im, *SLOTS[FURNACE][2])
    fire = ["........3.....", ".......43.....", "......443.....", ".....34423....",
            "....344423..3.", "..3.344433..3.", ".333444443.33.", ".344445443343.",
            ".344455444443.", "34444555444443", "34445555544443", ".345555555543.",
            "..3455555543..", "....344443...."]
    ui.pixels(im, 69, 49, fire, ui.IRON[:3]+("#434746", "#505452", "#61655e"))
    s["lit_progress"] = ui.canvas(14, 14)
    ui.pixels(s["lit_progress"], 0, 0, fire, ui.IRON[:3]+("#e5521d", "#ffa315", "#fff064"))
    im.alpha_composite(arrow(("#767d74", "#858e81", "#a0a697", ui.LIGHT)), (95, 53))
    s["burn_progress"] = arrow(("#284034", "#509739", "#8dcc4e", "#d7ff90"))
    s["burn_stopped"] = arrow(("#60401e", "#aa6c28", "#e8a538", "#ffe9a0"))
    s["input_slot"] = ghost("ingot")
    s["output_slot"] = ghost("output")
    s["coal_slot"] = ui.ghost("coal")


def make_gui(kind):
    im = ui.panel(kind)
    emblem(im, kind)
    sprites = ui.common_sprites()
    sprites["alert_slot"], sprites["alert_output"] = ui.mark(20), ui.mark(28)
    if kind == FURNACE:
        furnace(im, sprites)
    else:
        controls(im, sprites, kind)
    return im, sprites


if __name__ == "__main__":
    write_gui = run_path(str(TOOLS / "industry_machine_assets.py"))["write_gui"]
    for kind in SLOTS:
        write_gui(kind, *make_gui(kind))
