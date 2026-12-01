"""Generate only the five joke weapons, their language fragment and preview."""

import os
import random
from math import cos, pi, radians, sin
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw, ImageFont


TOOLS = Path(__file__).resolve().parent
WORKTREE = TOOLS.parents[1]
PROPS = run_path(str(TOOLS / "props_assets.py"))
ARMORY = PROPS["ARMORY"]
PREVIEW = PROPS["PREVIEW"]
ASSETS = ARMORY["ASSETS"]
GUN_SPECS = TOOLS / "guns/jokes"
FONT = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts/simhei.ttf"
TILE_SIZE = 32
ATLAS_SIZE = 128

TILES = {
    "lacquered_walnut": ("9a5936", "lacquer"),
    "polished_blue": ("58646d", "polish"),
    "polished_steel": ("8b999d", "polish"),
    "seal_red": ("bd3128", "paper"),
    "mukden_tag": ("e6ce9f", "paper"),
    "worn_stock": ("614435", "worn_wood"),
    "worn_steel": ("555d61", "patina"),
    "stock_gouge": ("b18a65", "worn_wood"),
    "white_wrap": ("e9e0cb", "cloth"),
    "tanto_card": ("f4e6cc", "paper"),
    "brown_glaze": ("583021", "glaze"),
    "glaze_rim": ("713e2b", "glaze"),
    "vinegar_label": ("ad3428", "paper"),
    "douzhi_liquid": ("8e9678", "liquid"),
    "glass_headspace": ("bac8b0", "glass"),
    "glass_rim": ("8a9f91", "glass"),
}
TEXTURES = {
    **PROPS["TEXTURES"],
    "jokes": "beatjapgun:item/joke_weapon_materials",
}

NAMES = {
    "mukden_sealed_rifle": (
        "「九一八原封未拆」步枪", "Mukden Rifle, Factory Sealed",
        "东北军原厂，1931 年至今零发射记录。99 新，连同东北三省打包自提。",
        "Northeast Army factory original. Zero rounds fired since 1931. 99% like new. "
        "Pickup only, three northeastern provinces included.",
    ),
    "skyward_rifle": (
        "皇协军「朝天开枪」步枪", "Puppet Army “Shoot the Sky” Rifle",
        "枪管出厂上弯 30 度。主打听个响，混口饭吃。",
        "Factory-bent 30° skyward. Make a little noise, make enough to eat.",
    ),
    "gyokusai_rebate_tanto": (
        "「玉碎」好评返现短刀", "“Glorious Death” Five-Star Cashback Tanto",
        "切完记得给天皇五星好评，截图返现 2 元。",
        "Once you're done cutting, give the Emperor five stars. Screenshot it for ¥2 cashback.",
    ),
    "shanxi_vinegar_molotov": (
        "山西老陈醋燃烧瓶", "Shanxi Aged Vinegar Molotov",
        "酸度超标，碉堡钢板当场腐蚀。剩下的留着蘸饺子。",
        "Too acidic. Eats bunker steel on contact. Save the rest for dipping dumplings.",
    ),
    "douzhi_gas_bomb": (
        "老北京豆汁儿毒气弹", "Old Beijing Douzhi Gas Bomb",
        "鬼子以为遭了生化袭击。北京兵：就差俩焦圈。",
        "The Japanese troops thought it was a bioattack. Beijing soldier: "
        "“Just needs a couple of fried dough rings.”",
    ),
}


def label(tile, name):
    draw = ImageDraw.Draw(tile)
    if name == "mukden_tag":
        draw.rectangle((1, 1, 30, 30), outline="#aa7951")
        draw.ellipse((14, 2, 17, 5), fill="#78563e")
        draw.text((16, 12), "九一八", font=ImageFont.truetype(str(FONT), 10),
                  fill="#7f2f25", anchor="mm")
        draw.text((16, 23), "原封未拆", font=ImageFont.truetype(str(FONT), 7),
                  fill="#492f24", anchor="mm")
    elif name == "tanto_card":
        draw.rectangle((0, 0, 31, 6), fill="#b43830")
        draw.rectangle((1, 1, 30, 30), outline="#b43830")
        draw.ellipse((14, 2, 17, 5), fill="#f0dcc0")
        draw.text((16, 15), "玉碎", font=ImageFont.truetype(str(FONT), 11),
                  fill="#8f2b27", anchor="mm")
        star = []
        for k in range(10):
            angle = k * pi / 5 - pi / 2
            radius = 1.0 if k % 2 else 2.4
            star.append((radius * cos(angle), radius * sin(angle)))
        for center in (5, 10.5, 16, 21.5, 27):
            draw.polygon([(round(center + x), round(25 + y)) for x, y in star], fill="#b64132")
    elif name == "vinegar_label":
        draw.rectangle((1, 1, 30, 30), outline="#d88d57")
        draw.rectangle((3, 3, 28, 28), outline="#c2633f")
        draw.text((16, 10), "山西", font=ImageFont.truetype(str(FONT), 9),
                  fill="#f5deb1", anchor="mm")
        draw.text((16, 21), "老陈醋", font=ImageFont.truetype(str(FONT), 9),
                  fill="#f5deb1", anchor="mm")


def paint_atlas():
    image = Image.new("RGB", (ATLAS_SIZE, ATLAS_SIZE))
    for index, (name, (color, finish)) in enumerate(TILES.items()):
        rng = random.Random(f"beatjapgun:jokes:{name}")
        rgb = tuple(bytes.fromhex(color))
        tile = Image.new("RGB", (TILE_SIZE, TILE_SIZE))
        for y in range(TILE_SIZE):
            grain = rng.randrange(-11, 12)
            for x in range(TILE_SIZE):
                noise = rng.randrange(-4, 5)
                if finish in ("lacquer", "worn_wood"):
                    gloss = 21 if finish == "lacquer" and 3 <= y <= 5 else 0
                    noise += grain + gloss - 9 * (y > 26) + 3 * sin((x + y * 4) / 5)
                elif finish in ("polish", "patina"):
                    noise += (25 if finish == "polish" else 11) * (y < 3) - 13 * (y > 27)
                    noise -= 12 * (finish == "patina" and rng.randrange(10) == 0)
                elif finish == "cloth":
                    noise += (5 if x % 2 == y % 2 else -5) + 4 * (y < 4) - 18 * (y > 26)
                elif finish == "glaze":
                    noise += 14 * (4 <= x <= 8) + 7 * (y < 5) - 8 * (x > 25) + .35 * grain
                elif finish in ("liquid", "glass"):
                    noise += 23 * (x in (3, 4)) + 9 * (x == 7) - 12 * (x > 27)
                    if finish == "liquid":
                        noise += 5 * sin(x / 3 + y / 6) + 4 * cos(y / 4)
                        noise += 13 * (y < 2) - 5 * (y > 24)
                        noise -= 14 * (y > 16 and rng.randrange(17) == 0)
                    else:
                        noise += 13 * (y < 5)
                else:
                    noise += 4 * (y < 3) - 5 * (y > 27)
                tile.putpixel((x, y), ARMORY["shade"](rgb, round(noise)))
        label(tile, name)
        image.paste(tile, (index % 4 * TILE_SIZE, index // 4 * TILE_SIZE))
    image.save(ASSETS / "textures/item/joke_weapon_materials.png")


class Geometry(ARMORY["Geometry"]):
    upright = PROPS["Geometry"].upright
    rounded_layer = PROPS["Geometry"].rounded_layer

    def __init__(self, replacements=None):
        super().__init__(ARMORY["BASE_TILES"])
        self.replacements = replacements or {}
        self.joke_tiles = ARMORY["Geometry"](TILES)
        self.prop_tiles = ARMORY["Geometry"](PROPS["PROP_TILES"])

    def box(self, start, end, tile, rotation=None, *, angle=0, pivot=None):
        tile = self.replacements.get(tile, tile)
        if angle:
            rotation = {"origin": pivot, "axis": "z", "angle": angle}
        if tile in TILES:
            geometry, texture = self.joke_tiles, "#jokes"
        elif tile in PROPS["PROP_TILES"]:
            geometry, texture = self.prop_tiles, "#props"
        else:
            return super().box(start, end, tile, rotation)
        part = geometry.box(start, end, tile, rotation)
        for face in part["faces"].values():
            face["texture"] = texture
        return part

    def paint_faces(self, part, tile, *sides):
        decal = self.box(part["from"], part["to"], tile)
        for side in sides:
            part["faces"][side] = decal["faces"][side]


def gyokusai_rebate_tanto(g):
    tag_pivot = [8.81, 4.76, 7.25]
    tag = g.box([9.36, 1.91, 7.18], [11.75, 4.31, 7.28], "paper",
                angle=-12, pivot=tag_pivot)
    g.paint_faces(tag, "tanto_card", "north", "south")
    parts = [
        # A low oval guard and a short wrapped handle keep the profile compact.
        g.upright(8, 3.18, 8.79, 1.69, 1.53, "umber"),
        g.upright(8, 2.97, 3.52, 1.87, 1.72, "blued"),
        g.upright(8, 8.52, 9.03, 1.90, 1.71, "blued"),
        g.upright(8, 9.00, 9.39, 3.16, 2.37, "blued"),
        g.upright(8, 8.96, 9.43, 2.65, 1.94, "steel"),
        g.upright(7.83, 9.43, 10.02, 1.80, 1.20, "brass"),
        g.box([8.47, 4.63, 7.17], [9.92, 4.79, 7.35], "cord",
              angle=-12, pivot=tag_pivot),
        g.box([9.95, 4.16, 7.17], [10.10, 4.72, 7.36], "cord",
              angle=-12, pivot=tag_pivot),
        tag,
    ]
    for y in (3.69, 4.53, 5.37, 6.21, 7.05, 7.89):
        parts.append(g.upright(8, y, y + .69, 1.96, 1.76, "white_wrap",
                               angle=9, pivot=[8, y + .34, 8]))
    for bottom, top, spine, edge in (
        (10.02, 16.90, 6.97, 8.99), (16.90, 18.08, 6.94, 8.94),
        (18.08, 18.88, 6.91, 8.70), (18.88, 19.49, 6.89, 8.35),
        (19.49, 19.99, 6.91, 7.94), (19.99, 20.34, 6.98, 7.53),
        (20.34, 20.53, 7.05, 7.25),
    ):
        bevel = min(.44, (edge - spine) * .6)
        parts += [
            g.box([spine, bottom, 7.60], [edge - bevel, top, 8.40], "steel"),
            g.box([edge - bevel - .035, bottom, 7.80], [edge, top, 8.20], "edge"),
        ]
    return parts


def shanxi_vinegar_molotov(g):
    parts = []
    for bottom, top, radius, tile in (
        (2.45, 2.80, 2.37, "brown_glaze"), (2.80, 3.19, 2.93, "glaze_rim"),
        (3.19, 3.90, 3.26, "brown_glaze"), (3.90, 8.55, 3.57, "brown_glaze"),
        (8.55, 9.40, 3.34, "brown_glaze"), (9.40, 10.20, 2.86, "brown_glaze"),
        (10.20, 10.81, 2.21, "brown_glaze"), (10.81, 11.83, 1.44, "brown_glaze"),
        (11.68, 12.22, 1.77, "glaze_rim"), (12.22, 12.38, 1.55, "umber"),
    ):
        parts += g.rounded_layer(bottom, top, radius, tile)
    sticker = g.box([11.56, 4.06, 6.49], [11.61, 8.22, 9.51], "seal_red")
    g.paint_faces(sticker, "vinegar_label", "east")
    parts += [
        sticker,
        g.box([10.85, 4.26, 6.43], [11.57, 8.04, 6.49], "seal_red"),
        g.box([10.85, 4.26, 9.51], [11.57, 8.04, 9.57], "seal_red"),
        g.upright(8, 12.10, 13.16, 1.48, 1.07, "canvas"),
        g.box([7.68, 12.74, 7.48], [8.94, 14.49, 8.42], "white_wrap",
              {"origin": [8.18, 12.79, 8], "axis": "x", "angle": 28}),
        g.box([8.39, 13.77, 7.69], [9.63, 14.36, 8.34], "white_wrap",
              angle=-18, pivot=[8.58, 13.88, 8]),
        g.box([7.14, 12.48, 7.58], [7.82, 13.37, 8.30], "white_wrap",
              angle=19, pivot=[7.75, 12.72, 8]),
    ]
    return parts


def douzhi_gas_bomb(g):
    parts = []
    # The liquid takes the body of the jar. A cooler, pale band reads as empty glass.
    for bottom, top, radius, tile in (
        (2.63, 2.87, 2.69, "glass_rim"), (2.87, 3.35, 3.12, "glass_rim"),
        (3.35, 8.81, 3.14, "douzhi_liquid"), (8.81, 9.43, 3.14, "glass_headspace"),
        (9.43, 9.92, 2.88, "glass_headspace"), (9.92, 10.43, 2.38, "glass_headspace"),
        (10.43, 10.74, 2.23, "glass_rim"), (10.74, 11.14, 2.52, "blued"),
        (11.14, 11.81, 2.52, "worn_steel"), (11.81, 12.06, 2.32, "steel"),
    ):
        parts += g.rounded_layer(bottom, top, radius, tile)
    for z in (6.92, 7.36, 7.80, 8.24, 8.68, 9.06):
        parts.append(g.box([10.47, 11.05, z], [10.57, 11.74, z + .11], "blued"))
    parts += [
        g.upright(8, 12.03, 12.28, 1.22, 1.15, "blued"),
        g.upright(8, 12.23, 12.64, .60, .66, "worn_steel"),
    ]
    # The pull ring stays open in both orthographic views.
    rotation = {"origin": [8, 12.58, 8], "axis": "z", "angle": -18}
    for bottom, top, near, far in (
        (12.57, 12.84, 7.18, 8.82), (12.80, 13.14, 6.87, 7.45),
        (12.80, 13.14, 8.55, 9.13), (13.12, 14.03, 6.80, 7.12),
        (13.12, 14.03, 8.88, 9.20), (14.00, 14.32, 6.91, 7.45),
        (14.00, 14.32, 8.55, 9.09), (14.29, 14.55, 7.18, 8.82),
    ):
        parts.append(g.box([7.78, bottom, near], [8.22, top, far], "worn_steel", rotation))
    return parts


def gun_display(elements, max_scale):
    frame = PROPS["framed_display"]
    transform = ARMORY["transform"]
    return {
        "gui": frame(elements, [18, 67, -6], 14.3, max_scale),
        "fixed": frame(elements, [0, 90, 0], 14.5, max_scale),
        "ground": frame(elements, [0, 68, 0], 14.5, .46, 2),
        "firstperson_righthand": transform([1, 8, 0], [-1, 1.1, 0], .73),
        "firstperson_lefthand": transform([1, -8, 0], [-1, 1.1, 0], .73),
        "thirdperson_righthand": transform([78, 0, 0], [0, 1, 1], .72),
        "thirdperson_lefthand": transform([78, 0, 0], [0, 1, 1], .72),
    }


def write_model(name, elements, display):
    used = {face["texture"][1:] for part in elements for face in part["faces"].values()}
    textures = {"particle": "#atlas", **{key: TEXTURES[key] for key in sorted(used | {"atlas"})}}
    put = ARMORY["put"]
    put(ASSETS / f"models/item/{name}.json",
        {"textures": textures, "display": display, "elements": elements})
    put(ASSETS / f"items/{name}.json",
        {"model": {"type": "minecraft:model", "model": f"beatjapgun:item/{name}"}})


PANEL = (442, 179)


def render(faces, extent, scale):
    x0, y0, x1, y1 = extent
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    width, height = (2 * side for side in PANEL)
    canvas = Image.new("RGBA", (width, height))
    depths = [float("-inf")] * (width * height)
    for points, tile in faces:
        pixels = [((x - cx) * scale * 2 + width / 2, (y - cy) * scale * 2 + height / 2, z)
                  for x, y, z in points]
        PREVIEW["rasterize"](canvas, depths, pixels, tile)
    return canvas.resize(PANEL, Image.Resampling.LANCZOS)


def write_preview():
    margin, label_width, gap, top = 24, 226, 12, 70
    width = 2 * margin + label_width + 2 * PANEL[0] + gap
    height = top + len(NAMES) * (PANEL[1] + gap) - gap + margin
    sheet = Image.new("RGBA", (width, height), "#eae6db")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=23)
    column = ImageFont.truetype(str(FONT), 19)
    item = ImageFont.truetype(str(FONT), 17)
    draw.text((margin, 30), "BeatJapGun", font=title, fill="#263630", anchor="lm")
    for col, view in enumerate(("侧面", "斜 45°")):
        column_x = margin + label_width + col * (PANEL[0] + gap)
        draw.text((column_x + PANEL[0] / 2, 30), view, font=column, fill="#263630", anchor="mm")
    draw.line((margin, 55, width - margin, 55), fill="#a6a498")

    for row, (name, (chinese, *_)) in enumerate(NAMES.items()):
        y = top + row * (PANEL[1] + gap)
        draw.text((margin, y + PANEL[1] / 2), chinese, font=item, fill="#263630", anchor="lm")
        faces = PREVIEW["read_model"](name)
        views = []
        scale = float("inf")
        side_yaw = 90 if name == "gyokusai_rebate_tanto" else 0
        for yaw, pitch in ((side_yaw, 0), (45, 20)):
            angles = radians(yaw), radians(pitch)
            projected = [(tuple(PREVIEW["project"](p, *angles) for p in points), tile)
                         for points, tile in faces]
            extent = PREVIEW["bounds"](projected)
            x0, y0, x1, y1 = extent
            scale = min(scale, (PANEL[0] - 42) / (x1 - x0), (PANEL[1] - 28) / (y1 - y0))
            views.append((projected, extent))
        for col, (faces, extent) in enumerate(views):
            x = margin + label_width + col * (PANEL[0] + gap)
            draw.rounded_rectangle((x, y, x + PANEL[0] - 1, y + PANEL[1] - 1),
                                   radius=6, fill="#dedfd4", outline="#cccfc1")
            sheet.alpha_composite(render(faces, extent, scale), (x, y))
    output = WORKTREE / "_preview/joke_weapons.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(output)


def main():
    paint_atlas()
    for path in sorted(GUN_SPECS.glob("*.py")):
        module = run_path(str(path))
        spec = ARMORY["GunSpec"](path.stem, build=module["build"], **module["SPEC"])
        elements, _, _ = spec.build(Geometry(module.get("MATERIALS")))
        write_model(spec.name, elements, gun_display(elements, spec.gui_scale))

    geometry = Geometry()
    for build in (gyokusai_rebate_tanto, shanxi_vinegar_molotov, douzhi_gas_bomb):
        elements = build(geometry)
        melee = build is gyokusai_rebate_tanto
        display = PROPS["display"](elements, melee)
        if not melee:
            frame = PROPS["framed_display"]
            display["gui"] = frame(elements, [18, -61, -12], 13.0, 1.02)
            display["fixed"] = frame(elements, [0, -90, 0], 13.4, 1)
        write_model(build.__name__, elements, display)

    lang = {"zh_cn": {}, "en_us": {}}
    for name, (chinese, english, zh_tooltip, en_tooltip) in NAMES.items():
        key = f"item.beatjapgun.{name}"
        lang["zh_cn"].update({key: chinese, f"{key}.tooltip": zh_tooltip})
        lang["en_us"].update({key: english, f"{key}.tooltip": en_tooltip})
    ARMORY["put"](WORKTREE / "_lang_fragment.json", lang)
    write_preview()


if __name__ == "__main__":
    main()
