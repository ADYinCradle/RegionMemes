"""九八式甲版配色。运行 python -I beatjapgun/tools/officer_sword_variants.py

底图沿用甲版（佐官、原厂）。手持按原 UV 换整格，物品栏按鞘态叠加透明图。
两类补片互不覆盖。出鞘和入鞘共用刀绪，手持另共用金具。组合只在预览中合成。
"""

from pathlib import Path
from runpy import run_path
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw


# 只借用甲版的色表、UV 和本地模型渲染器，不调用其生成入口或原版对照图。
base = SimpleNamespace(**run_path(str(Path(__file__).with_name("officer_sword_assets.py"))))
ITEM = base.ASSETS / "textures/item"
OUTPUT = ITEM / "officer_sword_variants"
PREVIEW = base.WORKTREE / "_preview/art-officer-variants.png"
STATES = ("drawn", "sheathed")
RANKS = {"field": "佐官", "company": "尉官", "general": "将官"}
TIERS = {"factory": "原厂", "gold": "金", "diamond": "钻石", "netherite": "下界合金", "star": "星"}
SILK_TILES = ("cord", "knot", "fusa")


def colors(values):
    return [base.rgb("#" + value) for value in values.split()]


# 五阶从暗到亮。鞘上金具压低一档，挂环保留窄亮边。各阶沿用甲版像素分块。
METALS = {
    "gold": ("796030 a98a45 d6b85f ebd584 fff0b0", "4e4029 716039 9d8347 c0a65c e7d186"),
    "diamond": ("254653 3e6977 6195a2 8cbec4 c6e8e5", "1f333c 324f59 486f79 65949c 9fc7ca"),
    "netherite": ("251f29 403844 5d5260 827381 b7a5a9", "1e1b22 302b35 453e4b 675b68 978690"),
    "star": ("394758 627486 aabaca d5e0e6 fffae1", "29323d 424f5e 758695 a0b1c0 e0e8ed"),
}
NAVY = colors("172944 28476d 52769e")
GILT = colors("946126 d7a84b f4d986")


def tile_box(name):
    return tuple(int(v * 4) for v in base.uv(name))


def recolor(image, mapping, background=None):
    result = Image.new("RGBA", image.size)
    result.putdata([mapping.get(p, p if background is None else background) for p in image.getdata()])
    return result


def tassel(page, rank):
    patch = Image.new("RGBA", page.size)
    red = [base.SILK[k] for k in ("red_d", "red", "red_l")]
    for name in SILK_TILES:
        box = tile_box(name)
        tile = page.crop(box)
        if rank == "company":
            tile = recolor(tile, dict(zip(red, NAVY)))
        elif name == "fusa":
            tile = recolor(tile, dict(zip(red, GILT)))
        elif name == "cord":
            # 沿原绞线的绯红内股挑出一线金色，外股仍是茶褐。
            for y in range(16):
                for x in range(16):
                    if (x + y) % 6 == 1:
                        tile.putpixel((x, y), GILT[1])
        else:
            for y in (4, 11):
                for x in range(1, 15):
                    tile.putpixel((x, y), GILT[2])
                    tile.putpixel((x, y + 1), GILT[1])
        patch.paste(tile, box)
    return patch


def fittings(page, bright, dark):
    patch = Image.new("RGBA", page.size)
    ramps = {"brass_dark": [bright[0], bright[1], bright[3]],
             "saya_metal": dark, "ring": [dark[1], dark[3], bright[4]]}
    for name in ("brass", "brass_dark", "tsuba_face", "habaki", "saya_metal", "menuki", "ring"):
        box = tile_box(name)
        tile = page.crop(box)
        # 甲版各格独立取色，尤其挂环与刀身共用钢色，不能整页替换。
        shades = sorted(set(tile.getdata()), key=sum)
        ramp = ramps.get(name, bright)
        patch.paste(recolor(tile, dict(zip(shades, ramp))), box)
    return patch


def icon_layer(icon, inks):
    return recolor(icon, {base.rgb(base.SPRITE_COLORS[k]): v for k, v in inks.items()}, base.CLEAR)


def make_layers(page, icons):
    layers = {}
    for rank in ("company", "general"):
        layers[f"tassel_{rank}"] = tassel(page, rank)
    layers["icon_tassel_company"] = icon_layer(icons[0], {"r": NAVY[1], "R": NAVY[2]})
    # 三点中靠柄的一点沿用原红，两点穗尖改金。
    fringe = icon_layer(icons[0], {"r": GILT[1], "R": GILT[2]})
    fringe.putpixel((0, 14), base.CLEAR)
    layers["icon_tassel_general"] = fringe
    for tier, pair in METALS.items():
        bright, dark = map(colors, pair)
        layers[f"metal_{tier}"] = fittings(page, bright, dark)
        inks = {"u": bright[0], "t": bright[2], "T": bright[4], "p": bright[2], "e": dark[4]}
        for state, icon in zip(STATES, icons):
            layers[f"icon_metal_{tier}_{state}"] = icon_layer(icon, inks)
    return layers


def preview(page, icons, layers):
    models = [base.read_item_model(name) for name in base.NAMES]
    sheet = Image.new("RGBA", (1776, 1556), "#171c22")
    draw = ImageDraw.Draw(sheet)
    ink, muted, accent = "#f1ebdc", "#adb9c2", "#dabc7e"
    panel, line = "#252d36", "#414c56"

    def label(x, y, text, size=18, color=ink, bold=False, anchor="lm"):
        draw.text((x, y), text, font=base.font(size, bold), fill=color, anchor=anchor)

    def inventory(x, y, state, rank, tier, zoom):
        icon = icons[state].copy()
        if rank != "field":
            icon.alpha_composite(layers[f"icon_tassel_{rank}"])
        if tier != "factory":
            icon.alpha_composite(layers[f"icon_metal_{tier}_{STATES[state]}"])
        sheet.alpha_composite(base.slot(icon), (x, y - 9))
        enlarged = icon.resize((16 * zoom, 16 * zoom), Image.Resampling.NEAREST)
        sheet.alpha_composite(base.slot(enlarged), (x + 29, y - 9 * zoom))

    def render(material, state, matrix, size, scale, centre=None):
        model = models[state]
        base._IMAGES[model["textures"]["sword"]] = np.asarray(material, np.float32)
        hand_scale = model["display"]["thirdperson_righthand"]["scale"][0]
        quads = base.view_quads(base.model_faces(model), matrix, scale=hand_scale)
        if centre is None:
            x0, y0, x1, y1 = base.quad_bounds(quads)
            centre = ((x0 + x1) / 2, (y0 + y1) / 2)
        return base.rasterize(size, quads, scale, centre)

    label(36, 51, "九八式军官刀", 39, ink, True)
    label(306, 56, "刀绪与金具配色", 24, accent)
    label(1740, 55, "甲版原稿对照    /    第三人称手持比例  0.85×", 18, muted, anchor="rm")
    draw.line((36, 92, 1740, 92), fill=accent, width=2)
    label(36, 130, "01    刀绪", 25, accent, True)
    label(1740, 130, "原厂金具    ·    上排出鞘，下排入鞘    ·    物品栏原大与 4 倍放大", 17, muted, anchor="rm")
    details = ("绯红   /   甲版原色", "藏蓝", "绯红金纹与金穗")
    for i, (rank, title) in enumerate(RANKS.items()):
        x = 36 + i * 574
        draw.rectangle((x, 166, x + 555, 587), fill=panel)
        label(x + 20, 197, title, 23, ink, True)
        label(x + 89, 198, details[i], 18, muted)
        material = page if rank == "field" else Image.alpha_composite(page, layers[f"tassel_{rank}"])
        for j, name in enumerate(SILK_TILES):
            tile = material.crop(tile_box(name)).resize((32, 32), Image.Resampling.NEAREST)
            sheet.alpha_composite(tile, (x + 428 + 38 * j, 181))
        view = base.rot_x(10) @ base.rot_y(-14) @ base.SIDE_VIEW
        sheet.alpha_composite(render(material, 0, view, (556, 190), 41, (-2.54, -.56)), (x, 220))
        draw.line((x + 18, 410, x + 537, 410), fill=line)
        for state in range(2):
            y = 458 + 83 * state
            inventory(x + 17, y, state, rank, "factory", 4)
            sheet.alpha_composite(render(material, state, base.SIDE_VIEW, (423, 80), 13.8), (x + 126, y - 40))

    label(36, 629, "02    金具", 25, accent, True)
    label(1740, 629, "手持统一用佐官色    ·    每列左出鞘，右入鞘    ·    物品栏原大与 3 倍放大", 17, muted, anchor="rm")
    hand, _, _ = base.display_matrix(models[0], "thirdperson_righthand")
    view = base.rot_z(-3) @ base.rot_x(12) @ base.rot_y(70) @ hand
    for i, (tier, title) in enumerate(TIERS.items()):
        x = 36 + i * 344
        draw.rectangle((x, 666, x + 327, 1519), fill=panel)
        label(x + 18, 698, title, 22, ink, True)
        ramp = [base.BRASS[k] for k in "dsblh"] if tier == "factory" else colors(METALS[tier][0])
        for j, color in enumerate(ramp):
            left = x + 180 + j * 26
            draw.rectangle((left, 688, left + 25, 707), fill=color)
        material = page if tier == "factory" else Image.alpha_composite(page, layers[f"metal_{tier}"])
        for state in range(2):
            left = x + 164 * state
            image = render(material, state, view, (164, 564), 18)
            sheet.alpha_composite(image, (left, 724))
            for row, rank in enumerate(("company", "field", "general")):
                y = 1344 + 64 * row
                label(left + 20, y, RANKS[rank], 16, muted)
                inventory(left + 63, y, state, rank, tier, 3)
        draw.line((x + 18, 1300, x + 309, 1300), fill=line)
    PREVIEW.parent.mkdir(exist_ok=True)
    sheet.convert("RGB").save(PREVIEW)


def main():
    page = Image.open(ITEM / f"{base.PAGE}.png").convert("RGBA")
    icons = [Image.open(ITEM / f"{name}.png").convert("RGBA") for name in base.NAMES]
    layers = make_layers(page, icons)
    OUTPUT.mkdir(exist_ok=True)
    for name, layer in layers.items():
        layer.save(OUTPUT / f"{name}.png")
    preview(page, icons, layers)
    print(f"{len(layers)} PNG  {OUTPUT}\n{PREVIEW}")


if __name__ == "__main__":
    main()
