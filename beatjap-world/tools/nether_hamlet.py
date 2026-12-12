"""Generate the burnt courtyard and offline plates from the same 26.3 template."""

import argparse
from math import cos, radians, sin
from pathlib import Path
import sys
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFilter

sys.dont_write_bytecode = True
MODULE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE / "tools"))
from arsenal_structures import VanillaPreview
from humor_v3_structures import preview_font
from structure_nbt import Template


OUTPUT = MODULE / "src/main/resources/data/beatjap_world/structure/nether/burnt_courtyard.nbt"
DETAILS = MODULE.parent / "_preview/art-nether-hamlet"
CLIENT = MODULE.parents[2] / "_gradle-astra/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
SIZE = (15, 8, 13)
# Inclusive x spans, in order from north to south. The projecting eave has no footing.
FOOTING = ((8, 9), (1, 9), (1, 13), (1, 13), (1, 13), (1, 12), (1, 12),
           (1, 13), (1, 13), (1, 13), (1, 12), (2, 10), (8, 9))


def courtyard():
    site = Template(SIZE)

    def put(x, y, z, block, **props):
        site.block((x, y, z), "minecraft:" + block, properties=props)

    def slab(x, y, z, stone="deepslate_tile", half="bottom"):
        put(x, y, z, stone + "_slab", type=half, waterlogged="false")

    def timber(x, y, z, axis="y"):
        put(x, y, z, "polished_basalt", axis=axis)

    def post(x, y, z, rails=False):
        side = "true" if rails else "false"
        put(x, y, z, "nether_brick_fence", east=side, west=side,
            north="false", south="false", waterlogged="false")

    # Level paving. The same limits define the cleared volume, leaving sparse margins.
    for z, (left, right) in enumerate(FOOTING):
        for x in range(left, right + 1):
            floor = "gray_terracotta"
            if x <= 7 and z <= 6:
                floor = "deepslate_bricks" if x in (1, 7) or z in (1, 6) else "stone"
            if x in (8, 9) or (x == 7 and z in (4, 5, 6, 9)) or (x == 10 and z in (2, 3, 10)):
                floor = "stone_bricks" if (x + z) % 5 in (0, 1) else "stone"
            put(x, 0, z, floor)
            for y in range(1, SIZE[1]):
                put(x, y, z, "air")
    for x, z in ((8, 2), (9, 7), (8, 11), (6, 6)):
        put(x, 0, z, "cracked_stone_bricks")
    for x, z in ((2, 7), (3, 7), (4, 7), (3, 8), (6, 5), (5, 6),
                 (5, 7), (6, 7), (11, 6), (12, 6), (11, 10)):
        put(x, 0, z, "polished_deepslate")

    # West return, broken back wall and south gable. Pairs of dark rails form the sill.
    for z in range(1, 7):
        for y in range(1, 5):
            put(1, y, z, "deepslate_bricks" if y <= 2 else "light_gray_terracotta")
        timber(1, 4, z, "z")
    for x, height in enumerate((4, 4, 3, 2, 2, 3, 2), 1):
        for y in range(1, height + 1):
            put(x, y, 1, "deepslate_bricks" if y < 3 else "light_gray_terracotta")
    for x in range(1, 5):
        timber(x, 4, 1, "x")
        put(x, 1, 6, "deepslate_bricks")
    for x in (1, 4):
        for y in (2, 3):
            timber(x, y, 6)
    for x in (2, 3):
        post(x, 2, 6, rails=True)
    for x in range(1, 6):
        timber(x, 4, 6, "x")
    for x in (3, 4, 5):
        put(x, 5, 6, "light_gray_terracotta")
    for x, z in ((1, 2), (1, 5), (2, 6), (3, 1), (7, 1)):
        put(x, 1, z, "cracked_deepslate_bricks")
    put(7, 1, 2, "deepslate_bricks")
    slab(7, 1, 6, "deepslate_brick")
    slab(7, 1, 3, "deepslate_brick")

    # Surviving tile courses shorten towards the broken ridge.
    for z in range(2, 8):
        slab(0, 4, z, half="top")
        slab(1, 5, z)
    for x, y, span, facing in ((2, 5, range(3, 8), "east"), (3, 6, range(4, 7), "east"),
                               (5, 6, (6,), "west")):
        for z in span:
            put(x, y, z, "deepslate_tile_stairs", facing=facing, half="bottom",
                shape="straight", waterlogged="false")
    for z in range(4, 8):
        timber(4, 6, z, "z")
        slab(4, 7, z)
    for z in (4, 5):
        timber(3, 5, z, "z")
    timber(1, 4, 7, "z")
    # A fallen section rests inside the yard, clear of the walk to the stove.
    for x in (2, 3, 4):
        timber(x, 1, 8, "x")
    slab(2, 1, 9)
    slab(4, 1, 7)

    # A dry hearth, with fired clay at the back and on the floor of the firebox.
    for x in (5, 7):
        put(x, 1, 3, "bricks")
        slab(x, 2, 3, "stone_brick")
    put(6, 0, 3, "orange_terracotta")
    slab(6, 1, 3, "brick", "top")
    put(6, 2, 3, "cauldron")
    put(6, 1, 2, "orange_terracotta")
    put(6, 2, 2, "bricks")
    for y in (3, 4):
        put(6, y, 2, "deepslate_bricks")
    slab(6, 5, 2)

    # Dry well, recessed bed, stone curb and the chain left on the yoke.
    for x in range(10, 13):
        for z in range(7, 10):
            put(x, 0, z, "stone_bricks")
            if (x, z) != (11, 8):
                slab(x, 1, z, "stone_brick")
    slab(11, 0, 8, "polished_blackstone")
    for x in (10, 12):
        put(x, 1, 8, "stone_bricks")
        for y in (2, 3):
            post(x, y, 8)
    for x in (10, 11, 12):
        timber(x, 4, 8, "x")
    for y in (2, 3):
        put(11, y, 8, "iron_chain", axis="y", waterlogged="false")

    # Low perimeter remnants frame two openings without sealing the lane.
    for x, z in ((1, 7), (1, 9), (1, 10), (2, 11), (3, 11), (4, 11),
                 (7, 11), (10, 11), (11, 2), (12, 2), (13, 2), (13, 3)):
        put(x, 1, z, "deepslate_bricks")
    for x, z in ((1, 10), (2, 11), (3, 11), (10, 11), (12, 2), (13, 3)):
        slab(x, 2, z)
    for x, z in ((1, 8), (5, 11), (10, 2), (13, 4)):
        slab(x, 1, z, "deepslate_brick")
    for x, z in ((7, 11), (13, 2)):
        put(x, 2, z, "cracked_deepslate_bricks")
        slab(x, 3, z)
    return site


# All ground outside FOOTING and all distant ridges belong only to the offline plates.
ENVIRONMENTS = {
    "dark": ("暗色地表", ("gray_concrete", "mud", "gray_terracotta"),
             ("#968d85", "#776f6c", "#615c5b", "#504c4c"), "#302b30"),
    "ash": ("露天红灰", ("light_gray_terracotta", "terracotta", "stone"),
            ("#e1bba2", "#be8b79", "#9f7165", "#835953"), "#b25537"),
}
VIEWS = {
    # size, azimuth from south, elevation, pixels per block, focus height
    "near": ((1728, 1080), 20, 23, 87, 3.25),
    "far": ((1728, 600), 14, 11, 43, 2.8),
    "plan": ((1360, 1200), 0, 90, 80, 1),
}


def ground(renderer, site, materials):
    # Broad contiguous beds of ash, sampled at the native 16 pixels per block.
    tiles = [renderer.texture("block/" + name, 92) for name in materials]
    field = Image.new("RGB", (80 * 16, 128 * 16))
    for j in range(128):
        for i in range(80):
            band = sin(j * .53 + sin(i * .37)) + .6 * cos(i * .51 + j * .23)
            tile = tiles[1 if band > .83 else 2 if band < -1 else 0]
            field.paste(tile, (16 * i, 16 * j))
    for (x, y, z), ((block, props), _) in site._blocks.items():
        if y == 0:
            top = next(tex for verts, tex, *_ in renderer.geometry(block, props)
                       if all(v[1] == verts[0][1] for v in verts) and verts[0][1] > 0)
            field.paste(renderer.texture(top, 103), ((32 + x) * 16, (58 + z) * 16))
    return field


def horizon(image, colors):
    w, h = image.size
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, w, h * .32), fill=colors[0])
    for n, color in enumerate(colors[1:]):
        for x in range(0, w, 22):
            u = x / w
            ridge = sin(u * 16 + n * 2) + .55 * sin(u * 31 - n) + .2 * cos(u * 89)
            y = round(9 + n * 4 + ridge * 2 + 2 * sin(u * 3.14))
            draw.rectangle((x, y * 16, x + 22, h * .32), fill=color)
    # Thin ash haze over the vanishing edge of the ground plane.
    for i in range(8):
        y = int(h * (.32 + i * .034))
        box = (0, y, w, int(h * (.32 + (i + 1) * .034)))
        patch = image.crop(box)
        image.paste(Image.blend(patch, Image.new("RGB", patch.size, colors[2]), .08 * (8 - i)), box)


def render(renderer, site, field, environment, view):
    size, azimuth, elevation, scale, focus = VIEWS[view]
    name, _, sky, tint = ENVIRONMENTS[environment]
    # Supersample each nearest-neighbour face before reducing the whole picture.
    w, h = (2 * s for s in size)
    k = 2 * scale
    a, b = sin(radians(azimuth)), cos(radians(azimuth))
    tilt, rise = sin(radians(elevation)), cos(radians(elevation))

    def project(x, y, z):
        dx, dz = x - 7.5, z - 6.5
        return (w / 2 + k * (dx * b - dz * a),
                h / 2 + k * ((dx * a + dz * b) * tilt - (y - focus) * rise))

    ox, oy = project(-32, 1, -58)
    unit = 16 / k
    matrix = (b, a / tilt, -ox * b - oy * a / tilt,
              -a, b / tilt, ox * a - oy * b / tilt)
    image = field.transform((w, h), Image.Transform.AFFINE, tuple(unit * t for t in matrix))
    if view == "far":
        horizon(image, sky)

    # Clip the low well bed and its two visible inner walls to the hole in the plane.
    if view != "plan":
        inside = image.convert("RGBA")
        mouth = Image.new("1", image.size)
        ImageDraw.Draw(mouth).polygon([project(x, 1, z) for x, z in
                                       ((11, 8), (12, 8), (12, 9), (11, 9))], 1)
        for x, z, axis in ((10, 8, 0), (11, 7, 2), (11, 8, 1)):
            state, _ = site._blocks[x, 0, z]
            for verts, texture, uv, *region in renderer.geometry(*state):
                if all(p[axis] == (0.5 if axis == 1 else 1) for p in verts):
                    poly = [project(x + i, j, z + l) for i, j, l in verts]
                    renderer.draw_face(inside, poly, texture, uv, region, 46)
        image.paste(inside, mask=mouth)
        del inside

    shade = Image.new("L", (w, h))
    shadow = ImageDraw.Draw(shade)
    faces = []
    for (x, y, z), ((block, props), _) in site._blocks.items():
        if block == "minecraft:air" or y == 0:
            continue
        for verts, texture, uv, *region in renderer.geometry(block, props):
            points = [(x + u, y + v, z + t) for u, v, t in verts]
            shadow.polygon([project(i - .66 * (j - 1), 1, l - .42 * (j - 1))
                            for i, j, l in points], fill=106)
            poly = [project(*p) for p in points]
            (u, v), (r, s), _, (m, n) = poly
            if (r - u) * (n - v) <= (m - u) * (s - v) + .001:
                continue
            top = all(p[1] == points[0][1] for p in points)
            light = 113 if top else 98 if points[0][2] == points[1][2] else 76
            if z <= 6 and x <= 5 and y < 4:
                light -= 13
            depth = (x * a + z * b) * rise + y * tilt
            center = sum((i * a + l * b) * rise + j * tilt for i, j, l in points)
            faces.append((depth, center, poly, texture, uv, region, light))
    image.paste((15, 12, 19), mask=shade.filter(ImageFilter.GaussianBlur(k * .045)))
    image = image.convert("RGBA")
    for _, _, poly, texture, uv, region, light in sorted(faces, key=lambda f: f[:2]):
        renderer.draw_face(image, poly, texture, uv, region, light)
    image = image.convert("RGB").resize(size, Image.Resampling.LANCZOS)
    image = Image.blend(image, Image.new("RGB", size, tint), .075)
    draw = ImageDraw.Draw(image)
    label = {"near": "东南近景", "far": "南向远景", "plan": "俯视  /  北 ↑"}[view]
    draw.text((30, 22), f"{name}   /   {label}   ·   离线预览", fill="#ffedd3",
              font=preview_font(27, bold=True), stroke_width=2, stroke_fill="#332b29")
    if view == "plan":
        mark_plan(draw, scale)
    return image


GOLD, MINT = "#f3c58b", "#9befe0"
INK, RUST, PAPER = "#302c2b", "#954830", "#f2ece1"


def mark_plan(draw, k):
    def pos(x, z):
        return (round((x + 1) * k), round((z + 1) * k))

    # Trace only exposed edges of the foundation, excluding the eave.
    cells = {(x, z) for z, (lo, hi) in enumerate(FOOTING) for x in range(lo, hi + 1)}
    for x, z in cells:
        for dx, dz in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            if (x + dx, z + dz) in cells:
                continue
            u, v = x + .5 + dx / 2, z + .5 + dz / 2
            draw.line((pos(u - dz / 2, v + dx / 2), pos(u + dz / 2, v - dx / 2)), GOLD, 4)
    for z in range(1, 24):
        draw.line((pos(8.5, z / 2), pos(8.5, z / 2 + .31)), MINT, 6)
    draw.polygon([pos(8.5, .15), pos(8.26, .58), pos(8.74, .58)], fill=MINT)
    for x, z, code, color in ((8, 12, "A", MINT), (6, 3, "1", GOLD), (11, 8, "2", GOLD)):
        a, b = pos(x + .5, z + .5)
        draw.ellipse((a - 29, b - 29, a + 29, b + 29), fill=color, outline=INK, width=3)
        draw.text((a, b - 3), code, font=preview_font(36, bold=True), anchor="mm", fill=INK)
    draw.text(pos(8.5, 13.48), "南口", font=preview_font(32, bold=True), anchor="mm",
              fill=MINT, stroke_width=2, stroke_fill=INK)


def overview(plates):
    sheet = Image.new("RGB", (2100, 1848), PAPER)
    draw = ImageDraw.Draw(sheet)

    def label(x, y, title, size, color=INK, bold=False, align="lm"):
        draw.text((x, y), title, font=preview_font(size, bold=bold), fill=color, anchor=align)

    draw.rectangle((48, 39, 57, 107), fill=RUST)
    label(81, 65, "焦土旧院", 64, bold=True)
    label(395, 80, "露天焦土区    /    废村小院    ·    离线预览", 31)
    label(2052, 55, "BURNT COURTYARD     /     37", 26, RUST, True, "rm")
    label(2052, 95, "Minecraft 26.3     ·     15 × 8 × 13 格", 25, INK, False, "rm")
    for i, env in enumerate(ENVIRONMENTS):
        for key, x, y, width in (("near", 48 + i * 1014, 144, 990),
                                 ("far", 48 + i * 1014, 779, 990),
                                 ("plan", 48 + i * 1324, 1147, 680)):
            plate = plates[env, key]
            height = round(plate.height * width / plate.width)
            sheet.paste(plate.resize((width, height), Image.Resampling.LANCZOS), (x, y))

    label(772, 1192, "地坪与落位", 39, bold=True)
    label(1328, 1196, "北 ↑   东 →", 24, RUST, True, "rm")
    draw.line((772, 1240, 1328, 1240), RUST, 2)
    rows = (
        ("A", "南口锚点    (8, 0, 12)", "旧路沿 −Z 贯穿全院，宽 2 格，无高差。"),
        ("1", "冷灶    (6, 1, 3)", "灶口朝南，橙色陶瓦压在灶膛内。"),
        ("2", "干井    (11, 0, 8)", "井沿高半格，井底低半格，落差 1 格。"),
    )
    for i, (code, title, caption) in enumerate(rows):
        y = 1293 + i * 111
        draw.ellipse((772, y - 22, 816, y + 22), fill=MINT if i == 0 else GOLD)
        label(794, y - 2, code, 26, INK, True, "mm")
        label(836, y, title, 28, bold=True)
        label(836, y + 46, caption, 24)
    draw.line((772, 1602, 1328, 1602), "#bbac99", 2)
    draw.line((772, 1653, 816, 1653), "#d99042", 6)
    label(836, 1650, "基础边界    y = 0", 28, bold=True)
    label(836, 1698, "线内下方需实地支撑，西檐悬挑。", 24)
    draw.line((48, 1775, 2052, 1775), "#bbac99", 2)
    label(48, 1809, "两列共用同一模板。地表、远山及光影仅用于离线展示，未写入下界。", 24)
    label(2052, 1809, "beatjap_world:nether/burnt_courtyard", 24, RUST, True, "rm")
    sheet.save(DETAILS.with_suffix(".png"))


def interface(site):
    from collections import Counter

    counts = Counter(state[0] for state, _ in site._blocks.values())
    air = counts.pop("minecraft:air")
    spans = "\n".join(f"| {z} | {left}–{right} |" for z, (left, right) in enumerate(FOOTING))
    palette = "\n".join(f"| `{name}` | {count} |" for name, count in sorted(counts.items()))
    notes = f"""# 焦土旧院 · 离线预览与放置接口

资源名 `beatjap_world:nether/burnt_courtyard`。单件 15 × 8 × 13 格，按 X、Y、Z 排列。
原点 (0, 0, 0) 在包围盒西北下角。+X 朝东、+Y 向上、+Z 朝南，坐标区间含两端。

## 建议落位

- 仅供后续露天焦土片区选址。A 是南口西边的路面方块 (8, 0, 12)，没有放置标记方块。
  未旋转时，用目标地表方块坐标减去 A 得到模板原点。旋转时让锚点和两端接路位置一起变换。
- 南口 z=12，北口 z=0。两端均接 x=8–9 的两格宽旧路。全程 y=0 为实心路面，
  行走面在 y=1，南北落差为 0，y=1–7 显式写空气。由 z=4–5 向西可进入灶前。
- 图中 1 为朝南的冷灶 (6, 1, 3)，空炼药锅下的橙色陶瓦不发光。2 为干井 (11, 0, 8)，
  南北井沿顶面 y=1.5，井底顶面 y=0.5，落差 1 格。井架两侧石座顶面 y=2。
- 金线内为 y=0 基础，共 {sum(hi - lo + 1 for lo, hi in FOOTING)} 格。
  选平整干地，使其下方 y=−1 连续承托，南北口与外路齐平。避免洞顶、崖缘和液面。
  西檐 x=0、z=2–7 仅在 y=4 挑出，檐下沿用地形，落位时为檐下留空。
  其余线外位置不写方块。最高瓦脊在 y=7，顶面 y=7.5。

| z（北到南） | 支撑 x 范围 |
| --- | --- |
{spans}

## 原版用料

共 {len(counts)} 种非空气方块，{sum(counts.values())} 格，另有 {air} 格显式空气。磨制玄武岩按梁柱轴向排布，表现烧焦木纹。
所有半砖、楼梯、栅栏及铁链均不含水。模板没有实体、方块实体、拼图连接或事件。

| 方块 ID | 格数 |
| --- | ---: |
{palette}

## 离线图

在工作树根目录运行 `python -I beatjap-world/tools/nether_hamlet.py`。
脚本使用同一 Template 写 NBT 并出图。dark 为暗色地表，ash 为露天红灰，
near、far、plan 分别为近景、远景和正俯视。两列相机参数相同。
贴图与模型只读指定的 26.3 客户端。背景地面、远山与光影为展示效果，俯视标记为后加图注。
尚未接入世界生成，也未进行实机放置。
"""
    (DETAILS / "接口说明.md").write_text(notes, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--client-jar", type=Path, default=CLIENT)
    args = parser.parse_args()
    site = courtyard()
    site.write(OUTPUT)
    if not args.preview:
        return
    DETAILS.mkdir(parents=True, exist_ok=True)
    interface(site)
    plates = {}
    with ZipFile(args.client_jar) as archive:
        renderer = VanillaPreview(archive)
        for env, (_, materials, _, _) in ENVIRONMENTS.items():
            field = ground(renderer, site, materials)
            for view in VIEWS:
                plate = render(renderer, site, field, env, view)
                plate.save(DETAILS / f"{env}-{view}.png")
                plates[env, view] = plate
    overview(plates)


if __name__ == "__main__":
    main()
