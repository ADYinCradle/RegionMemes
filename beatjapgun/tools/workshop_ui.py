"""Rebuild just the 304x235 workshop with python -I beatjapgun/tools/workshop_ui.py."""
import json
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace


ui = SimpleNamespace(**run_path(str(Path(__file__).with_name("industrial_ui.py"))))
IRON, JADE, GOLD = ui.IRON, ui.JADE, ui.GOLD
PAPER, GRID, MAJOR = "#091a29", "#172d40", "#284153"


def emblem(im):
    # Workshop bench, plan, vise and drawer pulls.
    g = ui.canvas(24, 20)
    for x in (2, 18):
        ui.metal(g, x, 8, 4, 12, ui.COPPER)
    ui.box(g, 6, 16, 12, 2, GOLD[1])
    for y in (9, 13):
        ui.bevel(g, 10, y, 8, 4, JADE[2], JADE[4], JADE[0])
        ui.box(g, 12, y+1, 4, 1, GOLD[4])
    ui.metal(g, 0, 5, 24, 5, GOLD)
    ui.bevel(g, 2, 4, 9, 5, "#44718a", "#a4d1de", "#233d51")
    ui.box(g, 3, 5, 5, 1, ui.LIGHT)
    ui.box(g, 3, 7, 3, 1, ui.LIGHT)
    ui.box(g, 13, 3, 9, 2, IRON[0])
    for x in (13, 19):
        ui.bevel(g, x, 1, 3, 4, IRON[3], IRON[5], IRON[0])
    im.alpha_composite(g, (8, 3))


def panel():
    im = ui.canvas(304, 235)
    ui.cut(im, 0, 0, 304, 235, "#121413", 3)
    ui.cut(im, 1, 1, 302, 233, "#5c615b", 2)
    ui.cut(im, 1, 1, 300, 231, "#fffff8", 2)
    ui.cut(im, 3, 3, 298, 229, "#c8c8c3")
    ui.box(im, 1, 23, 302, 109, IRON[1])
    ui.bevel(im, 1, 25, 302, 106, ui.FACE, ui.LIGHT, "#7f837b")
    ui.box(im, 2, 26, 1, 103, "#e5e6d9")
    ui.box(im, 300, 26, 2, 104, ui.SHADE)
    ui.box(im, 3, 26, 297, 1, "#b3b6aa")
    ui.box(im, 69, 30, 1, 97, "#a3a89e")
    ui.box(im, 70, 30, 1, 97, "#efeee0")
    ui.box(im, 2, 132, 299, 1, ui.LIP)

    ui.cut(im, 1, 1, 302, 24, JADE[0], 2)
    ui.cut(im, 1, 1, 301, 23, JADE[4], 2)
    ui.cut(im, 3, 3, 299, 21, JADE[1])
    ui.box(im, 3, 3, 297, 19, JADE[2])
    ui.box(im, 3, 3, 297, 1, JADE[3])
    ui.box(im, 3, 23, 298, 1, GOLD[2])
    ui.box(im, 3, 23, 216, 1, GOLD[3])
    for x in (4, 296):
        ui.screw(im, x, 11)
    emblem(im)
    ui.cut(im, 208, 6, 86, 15, JADE[3], 2)
    ui.cut(im, 208, 5, 86, 15, JADE[0], 2)
    ui.cut(im, 209, 6, 84, 13, "#1e312e")

    ui.slot(im, 31, 42)
    for i in range(36):
        ui.slot(im, 72+i%9*18, 155+i//9*18+(4 if i >= 27 else 0))
    for x in (239, 275):
        ui.slot(im, x, 155)
    ui.box(im, 262, 159, 2, 8, IRON[2])
    ui.box(im, 259, 162, 8, 2, IRON[2])
    # Enlarged item preview, separate from the live inventory slots.
    ui.metal(im, 8, 154, 58, 76, JADE, 2)
    ui.bevel(im, 11, 157, 52, 70, ui.WELL, ui.DARK, ui.LIP)
    for x in (11, 56):
        ui.box(im, x, 155, 7, 1, GOLD[4])
        ui.box(im, x, 228, 7, 1, GOLD[3])
    return im


def drawing():
    # Origin (72,28). Keep the original grid phase behind the live SVG layers.
    im = ui.canvas(224, 100)
    ui.metal(im, 0, 0, 224, 100, JADE, 2)
    ui.bevel(im, 2, 2, 220, 96, PAPER, IRON[0], IRON[3])
    for x in range(76, 293, 8):
        ui.box(im, x-72, 3, 1, 94, MAJOR if (x-12)%32 == 0 else GRID)
    for y in range(33, 125, 8):
        ui.box(im, 3, y-28, 218, 1, MAJOR if (y-25)%32 == 0 else GRID)
    for x in (4, 216):
        for y in (4, 92):
            ui.screw(im, x, y)
    return im


def generate():
    s = ui.common_sprites()
    s["drawing"] = drawing()
    s["slot"] = ui.canvas(18, 18)
    ui.slot(s["slot"], 1, 1)
    s["socket"] = s["slot"].copy()
    ui.box(s["socket"], 1, 1, 16, 16, PAPER)
    s["result"] = ui.canvas(28, 29)
    ui.result(s["result"], 6, 6)
    s["alert_slot"], s["alert_output"] = ui.mark(20), ui.mark(28)
    s["match"] = ui.canvas(20, 20)
    for x, dx in ((0, 1), (19, -1)):
        for y, dy in ((0, 1), (19, -1)):
            for i, color in enumerate((JADE[1], "#83cb93")):
                ui.stroke(s["match"], [(x+i*dx, y+5*dy), (x+i*dx, y+i*dy), (x+5*dx, y+i*dy)], color)
    for name, rows in {
        "plus": ["...00...", "...00...", "...00...", "00000000", "00000000", "...00...", "...00...", "...00..."],
        "fitting": ["...0000...", ".00222200.", ".02111110.", "0211001110", "0210..0110",
                    "0210..0110", "0211001110", ".01111110.", ".00111100.", "...0000..."],
        "ingot": [".....0000000.", "....022222220", "...0222222200", "..02222222010",
                  ".022222220110", "000000000110.", "01111111010..", "0111111100...", ".00000000...."],
    }.items():
        s[name] = ui.canvas(16, 16)
        ui.pixels(s[name], (16-len(rows[0]))//2, (16-len(rows))//2, rows, ["#616560", "#717570", "#a7aba1"])

    metadata = {"gui": {"scaling": {"type": "nine_slice", "width": 38, "height": 16, "border": 2}}}
    for name, ramp in (("action", JADE), ("action_highlighted", GOLD), ("action_disabled", IRON)):
        button = s[name] = ui.canvas(38, 16)
        ui.metal(button, 0, 0, 38, 16, ramp)
        if ramp == JADE:
            ui.box(button, 2, 2, 34, 12, JADE[3])
        elif ramp == IRON:
            ui.bevel(button, 0, 0, 38, 16, "#797f76", IRON[2], ui.LIGHT)
    ui.save_panel("workshop", panel(), s)
    for name in ("action", "action_highlighted", "action_disabled"):
        path = ui.GUI / "sprites/container/workshop" / f"{name}.png.mcmeta"
        path.write_text(json.dumps(metadata, indent=2)+"\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    generate()
