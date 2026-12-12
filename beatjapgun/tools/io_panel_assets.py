"""Industrial I/O sprites. python -I beatjapgun/tools/io_panel_assets.py [--preview]"""
import argparse
import json
import os
from io import BytesIO
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image


# Reuse the exact metal ramps and pixel primitives of the installed panels.
ui = run_path(str(Path(__file__).with_name("industrial_ui.py")))
IRON, JADE, GOLD, PAPER = (ui[k] for k in ("IRON", "JADE", "GOLD", "PAPER"))
canvas, box, cut, bevel, screw, pixels = (
    ui[k] for k in ("canvas", "box", "cut", "bevel", "screw", "pixels")
)
ROOT = Path(__file__).resolve().parents[2]
GUI = ui["GUI"]
OUT = GUI / "sprites/container/industrial_io"
PREVIEW = ROOT / "_preview"
KEY = "gui.beatjapgun.industrial_io."
WORDS = {
    "title": ("出入料设置", "Item transfer settings"),
    "face_mode": ("%s · %s", "%s · %s"),
    "both": ("进出", "Input and output"),
    "input": ("进料", "Input"),
    "output": ("出料", "Output"),
    "fuel": ("燃料", "Fuel"),
    "off": ("关", "Off"),
    "reset": ("恢复默认", "Reset"),
    "neighbors": ("邻居", "Adj"),
    "copy": ("抄", "C"),
    "paste": ("贴", "P"),
    "neighbors_on": ("隐藏相邻方块", "Hide neighbors"),
    "neighbors_off": ("显示相邻方块", "Show neighbors"),
    "copy_hint": ("抄下六个面的设置", "Copy settings for all six faces"),
    "paste_hint": ("贴上六个面的设置", "Paste settings for all six faces"),
    "paste_empty": ("先抄下出入料设置", "Copy settings first"),
    "reset_hint": ("恢复六个面的默认设置", "Reset all six faces to defaults"),
}


def window():
    im = canvas(168, 78)
    box(im, 0, 0, 168, 78, IRON[0])
    bevel(im, 1, 1, 166, 76, JADE[2], JADE[4], JADE[1])
    # The renderer owns every pixel inside this rim, including its corners.
    bevel(im, 1, 1, 76, 76, IRON[0], IRON[1], IRON[3])
    box(im, 2, 2, 74, 74, (0, 0, 0, 0))
    for x in (1, 69):
        box(im, x, 1, 8, 1, GOLD[3])
        box(im, x, 76, 8, 1, GOLD[4])
    for y in (1, 70):
        box(im, 1, y, 1, 7, GOLD[2])
        box(im, 76, y, 1, 7, GOLD[4])
    box(im, 77, 1, 1, 76, IRON[0])
    box(im, 78, 1, 1, 76, JADE[4])
    # Two-line indicator with a porcelain legend and slotted fasteners.
    cut(im, 80, 3, 86, 28, JADE[0], 2)
    bevel(im, 81, 4, 84, 26, JADE[1], JADE[3], GOLD[1])
    for x in (84, 158):
        screw(im, x, 9)
    box(im, 81, 16, 84, 1, GOLD[3])
    bevel(im, 81, 17, 84, 13, PAPER[4], PAPER[5], PAPER[2])
    bevel(im, 80, 33, 86, 20, IRON[1], JADE[0], JADE[4])
    box(im, 79, 55, 88, 1, JADE[1])
    box(im, 79, 56, 88, 1, JADE[4])
    box(im, 79, 75, 88, 1, GOLD[2])
    return im


def tab(opened=False, focus=False, disabled=False):
    im = canvas(18, 22)
    p = IRON if disabled else JADE
    edge = "#fffdea" if focus else p[0]
    cut(im, 0, 0, 18, 22, edge, 2)
    box(im, 0, 0, 3, 22, edge)
    bevel(im, 0, 1, 17, 20, p[2], p[4], p[1])
    if opened:
        bevel(im, 0, 1, 17, 20, JADE[1], GOLD[4], GOLD[2])
        box(im, 0, 2, 2, 18, GOLD[3])
    if focus:
        box(im, 0, 1, 16, 1, "#c3f6ae")
        box(im, 16, 2, 1, 18, "#bedacc")
    # An enamel cube between two opposed brass arrows.
    pixels(im, 2, 2, [
        ".........6...",
        ".........66..",
        ".66666666666.",
        ".7777777766..",
        ".....000.6...",
        "...0055500...",
        ".00555555400.",
        ".04405550330.",
        ".04440003330.",
        ".04444033320.",
        ".04444033220.",
        ".00444032200.",
        "...0040200...",
        "...6.000.....",
        "..66.........",
        ".66666666666.",
        "..6677777777.",
        "...6.........",
    ], (p[0], p[1], p[2], p[4], p[5], IRON[5],
        IRON[4] if disabled else GOLD[5], IRON[1] if disabled else GOLD[2]))
    return im


MODES = {
    # Rim, shadow, body, light. Off uses bare cast iron.
    "both": ("#143924", "#27622e", "#4fa34a", "#92d477"),
    "input": ("#112e4d", "#204881", "#3c7dd9", "#81baff"),
    "output": ("#52270d", "#914016", "#e07b24", "#ffc65b"),
    "fuel": ("#481a16", "#83251c", "#c2412d", "#f68558"),
    "off": IRON[:4],
}


def glyphs():
    both = canvas(16, 16)
    pixels(both, 2, 2, [
        "........0...", "........00..", "00000000000.", "00000000000.",
        "........00..", "........0...", "...0........", "..00........",
        ".00000000000", ".00000000000", "..00........", "...0........",
    ], ["white"])
    arrow = canvas(16, 16)
    pixels(arrow, 3, 3, [
        ".0........", "000.......", ".000......", "..000...00", "...000..00",
        "....000.00", ".....00000", "......0000", "...0000000", "...0000000",
    ], ["white"])
    fire = canvas(16, 16)
    pixels(fire, 3, 2, [
        "......0...", ".....00...", "....000...", "...00000..",
        "...00000.0", ".0.00000.0", ".000000000", "00000.0000",
        "0000..0000", "000...000.", ".00....00.", "..00..00..",
    ], ["white"])
    cross = canvas(16, 16)
    for i in range(9):
        for x in (3+i, 11-i):
            box(cross, x, 3+i, 2, 2, "white")
    return {"both": both, "input": arrow, "output": arrow.transpose(Image.Transpose.FLIP_TOP_BOTTOM),
            "fuel": fire, "off": cross}


def mode_tile(glyph, p):
    im = canvas(16, 16)
    cut(im, 0, 0, 16, 16, p[0])
    bevel(im, 1, 1, 14, 14, p[2], p[3], p[1])
    mask = glyph.getchannel("A")
    im.paste(p[1], (0, 1, 16, 17), mask)
    im.alpha_composite(glyph)
    return im


def mode_border(selected):
    im = canvas(16, 20)
    if selected:
        for y in (0, 18):
            bevel(im, 0, y, 16, 2, GOLD[3], GOLD[5], GOLD[2])
        for x in (0, 15):
            box(im, x, 2, 1, 16, GOLD[4])
    else:
        for x in (0, 12):
            for y in (1, 18):
                box(im, x, y, 4, 1, "white")
        for x in (0, 15):
            for y in (1, 15):
                box(im, x, y, 1, 4, "white")
    return im


BUTTONS = {
    "button": (JADE[0], JADE[3], JADE[5], JADE[1]),
    "button_highlighted": ("#fffdea", "#bedacc", "#f7fff3", "#66887a"),
    "button_selected": (GOLD[0], GOLD[4], GOLD[2], GOLD[5]),
    "button_selected_highlighted": ("white", GOLD[5], GOLD[3], PAPER[5]),
    "button_disabled": (IRON[1], IRON[2], IRON[3], "#494e49"),
}


def generate():
    sprites = {"window": window(), "tab": tab(), "tab_highlighted": tab(focus=True),
               "tab_open": tab(True), "tab_open_highlighted": tab(True, True),
               "tab_disabled": tab(disabled=True),
               "mode_selected": mode_border(True), "mode_highlighted": mode_border(False)}
    for name, glyph in glyphs().items():
        sprites["face_" + name] = glyph
        sprites["mode_" + name] = mode_tile(glyph, MODES[name])
    OUT.mkdir(parents=True, exist_ok=True)
    for name, colors in BUTTONS.items():
        im = canvas(40, 16)
        box(im, 0, 0, 40, 16, colors[0])
        bevel(im, 1, 1, 38, 14, *colors[1:])
        sprites[name] = im
        write_json(OUT / (name + ".png.mcmeta"), {"gui": {"scaling": {
            "type": "nine_slice", "width": 40, "height": 16, "border": 2}}})
    for name, im in sprites.items():
        im.save(OUT / (name + ".png"))
    write_json(ROOT / "_lang_fragment.json", {
        lang: {KEY + k: pair[i] for k, pair in WORDS.items()}
        for i, lang in enumerate(("zh_cn", "en_us"))})
    return sprites


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# Everything below is for offline proof sheets only.
CACHE = Path(os.environ.get("GRADLE_USER_HOME", Path.home() / ".gradle")) / "caches/neoformruntime"
INK, IVORY = "#383e38", "#fff5d5"
BACK, GLASS = "#1a2523", "#202d2b"


def zoom(im, scale):
    return im.resize((im.width * scale, im.height * scale), Image.Resampling.NEAREST)


def texture(jar, path):
    return Image.open(BytesIO(jar.read("assets/minecraft/textures/" + path + ".png"))).convert("RGBA")


class PreviewFont:
    """Bitmap Latin plus 16x16 Unihex CJK, rasterized at final GUI scale."""

    def __init__(self, jar):
        index = json.loads((CACHE / "assets/indexes/34.json").read_bytes())
        h = index["objects"]["minecraft/font/unifont.zip"]["hash"]
        with ZipFile(CACHE / "assets/objects" / h[:2] / h) as archive:
            data = archive.read(next(n for n in archive.namelist() if n.endswith(".hex")))
        self.hex = dict(row.split(b":") for row in data.splitlines())
        self.font = {" ": (Image.new("L", (1, 1)), 4)}
        for p in json.loads(jar.read("assets/minecraft/font/include/default.json"))["providers"]:
            if p["ascent"] != 7:
                continue
            atlas = texture(jar, p["file"][10:-4]).getchannel("A")
            for j, row in enumerate(p["chars"]):
                for i, ch in enumerate(row):
                    if ch in "0123456789%·×":
                        x, y = 8*i, 8*j
                        mask = atlas.crop((x, y, x+8, y+8))
                        self.font[ch] = mask, mask.getbbox()[2] + 1

    def glyph(self, ch):
        if ch not in self.font:
            bits = bytes.fromhex(self.hex[f"{ord(ch):04X}".encode()].decode())
            self.font[ch] = Image.frombytes("1", (16, 16), bits), 9
        return self.font[ch]

    def draw(self, im, scale, xy, text, color=INK, align="center"):
        x, y = xy
        glyphs = [self.glyph(c) for c in text]
        width = sum(w for _, w in glyphs)
        x -= {"left": 0, "center": width // 2, "right": width}[align]
        for mask, w in glyphs:
            size = scale * (8 if mask.width > 1 else 1)
            im.paste(color, (x*scale, y*scale, x*scale+size, y*scale+size),
                     mask.resize((size, size), Image.Resampling.NEAREST))
            x += w


def machine(jar, expanded):
    im = canvas(194, 202)
    im.alpha_composite(Image.open(GUI / "container/fuel_generator.png"))

    def part(name, x, y, height=None):
        sprite = Image.open(GUI / "sprites/container/fuel_generator" / (name + ".png"))
        if height:
            y += sprite.height - height
            sprite = sprite.crop((0, sprite.height - height, sprite.width, sprite.height))
        im.alpha_composite(sprite, (x, y))

    part("lamp_run", 107, 8)
    if not expanded:
        part("needle_10", 55, 44)
        part("water_track", 117, 32)
        part("energy_fill", 152, 48, 28)
        part("water_fill", 122, 48, 35)
        part("lit_progress", 18, 49, 11)
        im.alpha_composite(texture(jar, "item/coal"), (17, 73))
    items = {0: "iron_ingot", 1: "copper_ingot", 2: "brick", 4: "coal", 5: "charcoal",
             7: "redstone", 8: "stick", 12: "flint", 14: "quartz", 19: "paper", 26: "bucket",
             27: "iron_pickaxe", 28: "iron_axe", 30: "shears", 33: "water_bucket", 35: "bread"}
    for i, item in items.items():
        xy = 8 + 18*(i % 9), 120 + 18*(i // 9) + (4 if i >= 27 else 0)
        im.alpha_composite(texture(jar, "item/" + item), xy)
    return im


CASES = [
    ("closed", "收起", "tab"),
    ("open", "展开", "tab_open"),
    ("hover", "书签悬停", "tab_highlighted"),
    ("fuel", "模式悬停", "tab_open"),
    ("paste", "粘贴悬停", "tab_open"),
]


def compose(jar, font, sprites, case, scale):
    name, label, tab_id = case
    expanded = name in ("open", "fuel", "paste")
    im = machine(jar, expanded)
    im.alpha_composite(sprites[tab_id], (176, 30))
    labels = [((37, 9), "蒸汽锅炉发电机", IVORY, "left"),
              ((141, 9), "发电中", "#c3f6ae"), ((8, 108), "物品栏", INK, "left"),
              ((47, 108), "储能 60%", INK, "left"), ((168, 108), "燃料剩余 60 秒", INK, "right")]
    counts = [(24, 129, 32), (42, 129, 16), (60, 129, 8), (96, 129, 48),
              (150, 129, 24), (168, 129, 4), (42, 165, 12), (168, 187, 11)]
    if expanded:
        box(im, 6, 28, 74, 74, GLASS)
        im.alpha_composite(sprites["window"], (4, 26))
        face, current, status = {
            "open": ("左面", "both", "挨着箱子，收煤炭"),
            "fuel": ("上面", "fuel", "木桶送来木炭"),
            "paste": ("后面", "off", "已关闭物品传输"),
        }[name]
        labels.extend([((127, 33), WORDS["face_mode"][0] % (face, WORDS[current][0]), IVORY),
                       ((127, 46), status)])
        for i, mode in enumerate(MODES):
            x = 85 + 17*i
            im.alpha_composite(sprites["mode_" + mode], (x, 61))
            if mode == current:
                im.alpha_composite(sprites["mode_selected"], (x, 59))
        if name == "fuel":
            im.alpha_composite(sprites["mode_highlighted"], (102, 59))
        # Nine-slice at constant height: preserve the two outer columns on either side.
        for key, x, w in (("reset", 83, 40), ("neighbors", 123, 22),
                          ("copy", 145, 13), ("paste", 158, 13)):
            state, ink = "button", IVORY
            if key == "neighbors" and name != "paste":
                state, ink = "button_selected", "#342516"
            if key == "paste":
                if name == "open":
                    state, ink = "button_disabled", "#c6cbc2"
                elif name == "paste":
                    state, ink = "button_highlighted", "#342516"
            b = sprites[state]
            im.alpha_composite(b.crop((0, 0, w-2, 16)), (x, 84))
            im.alpha_composite(b.crop((38, 0, 40, 16)), (x+w-2, 84))
            labels.append(((x + w//2, 88), WORDS[key][0], ink))
    else:
        labels.extend([((25, 32), "燃料"), ((78, 85), "每刻发电 40")])
        counts.append((33, 82, 12))
    if name == "hover":
        box(im, 128, 52, 54, 16, "#100010")
        bevel(im, 129, 53, 52, 14, "#170c22", "#5000bf", "#28007f")
        labels.append(((155, 56), WORDS["title"][0], "white"))
    im = zoom(im, scale)
    for entry in labels:
        font.draw(im, scale, *entry)
    for x, y, n in counts:
        font.draw(im, scale, (x+1, y+1), str(n), "#3f3f3f", "right")
        font.draw(im, scale, (x, y), str(n), "white", "right")
    card = Image.new("RGB", (216*scale, 232*scale), BACK)
    card.paste(im, (11*scale, 22*scale), im)
    font.draw(card, scale, (11, 7), f"{scale}×  {label}", GOLD[4], "left")
    font.draw(card, scale, (205, 7), "合成预览  非实拍", JADE[5], "right")
    return card


def preview(sprites):
    originals = PREVIEW / "originals"
    originals.mkdir(parents=True, exist_ok=True)
    sheet = Image.new("RGB", (1296, 1400), BACK)
    with ZipFile(CACHE / "artifacts/minecraft_26.3_client.jar") as jar:
        font = PreviewFont(jar)
        for i, case in enumerate(CASES):
            for scale in (2, 3):
                card = compose(jar, font, sprites, case, scale)
                card.save(originals / f"{case[0]}_{scale}x.png")
                if i < 2 and scale == 3:
                    sheet.paste(card, (648*i, 72))
                if i >= 2 and scale == 2:
                    sheet.paste(card, (432*(i-2), 772))
    box(sheet, 0, 0, 1296, 68, JADE[2])
    box(sheet, 0, 68, 1296, 4, GOLD[3])
    font.draw(sheet, 4, (8, 5), "出入料设置  ·  蒸汽锅炉发电机", IVORY, "left")
    font.draw(sheet, 2, (630, 13), "深色留空区为 74×74 三维视窗", PAPER[4], "right")
    box(sheet, 24, 768, 1248, 2, JADE[3])
    box(sheet, 0, 1236, 1296, 164, JADE[1])
    for x, title in ((32, "书签  ·  收起  悬停  展开  悬停  禁用"),
                     (468, "进出  进料  出料  燃料  关"), (884, "邻居  ·  关闭  开启  悬停  禁用")):
        font.draw(sheet, 2, (x//2, 627), title, GOLD[4], "left")
    for i, state in enumerate(("tab", "tab_highlighted", "tab_open", "tab_open_highlighted", "tab_disabled")):
        icon = zoom(sprites[state], 4)
        sheet.paste(icon, (32 + 82*i, 1288), icon)
    for i, mode in enumerate(MODES):
        icon = zoom(sprites["mode_" + mode], 4)
        sheet.paste(icon, (468 + 80*i, 1300), icon)
    for i, key in enumerate(("button", "button_selected", "button_selected_highlighted", "button_disabled")):
        src = sprites[key]
        b = src.crop((0, 0, 22, 16))
        b.paste(src.crop((38, 0, 40, 16)), (20, 0))
        sheet.paste(zoom(b, 4), (884 + i*96, 1300))
        font.draw(sheet, 4, (232+i*24, 329), WORDS["neighbors"][0],
                  (IVORY, "#342516", "#342516", "#c6cbc2")[i])
    sheet.save(PREVIEW / "art-io-tab.png")
    lines = ["# art-io-tab · 离线合成预览，非实拍", "",
             "`python -I beatjapgun/tools/io_panel_assets.py --preview`", "",
             "总图 [art-io-tab.png](art-io-tab.png) 1296×1400。原图中面板原点为 (11,22) 乘以缩放倍率。",
             "预览取自本树 fuel_generator 与本机 26.3 客户端、索引 34 字库。视窗仅铺底色。", ""]
    for name, label, _ in CASES:
        lines.append(f"- {label}  [2×](originals/{name}_2x.png) 432×464 · [3×](originals/{name}_3x.png) 648×696")
    lines.extend(["", "## 精灵导出日志", "", "| 文件 | 宽×高 | 全透明像素 | 半透明像素 |",
                  "|---|---:|---:|---:|"])
    for name, sprite in sorted(sprites.items()):
        hist = sprite.getchannel("A").histogram()
        lines.append(f"| {name}.png | {sprite.width}×{sprite.height} | {hist[0]} | {sum(hist[1:255])} |")
    (PREVIEW / "index.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true", help="Render the local 26.3 proof sheets and index")
    args = parser.parse_args()
    assets = generate()
    print(f"{len(assets)} PNG, {len(BUTTONS)} nine-slice, zh_cn/en_us")
    if args.preview:
        preview(assets)
        print("_preview/art-io-tab.png + originals/ + index.md")
