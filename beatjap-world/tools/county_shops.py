"""West-facing county shops. Run from the worktree with python -I beatjap-world/tools/county_shops.py."""

import argparse
from functools import cache
from itertools import pairwise
from math import cos, radians, sin
from pathlib import Path
import sys
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFilter

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_structures import VanillaPreview, lattice
from humor_v3_structures import Structure, preview_font


MODULE = Path(__file__).resolve().parents[1]
COUNTY = MODULE / "src/main/resources/data/beatjap_world/structure/county"
PREVIEW = MODULE.parent / "_preview/art-county-shops"
JAR = MODULE.parents[2] / "_gradle-astra/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
SIZE = (11, 8, 11)
ENTRY = (0, 1, 5)


def slab(b, x, y, z, material, half="bottom"):
    b.put(x, y, z, material + "_slab", type=half, waterlogged="false")


def lamp(b, x, y, z):
    b.put(x, y, z, "lantern", hanging="true", waterlogged="false")


def street_house(ridge, timber, plaster):
    """Structure extends structure_nbt.Template with inclusive boxes and stairs."""
    b = Structure(SIZE)
    b.box((0, 0, 0), (10, 0, 10), "stone_bricks")
    b.box((1, 0, 1), (9, 0, 9), "polished_andesite")
    b.box((0, 1, 0), (10, 7, 10), "air")
    rear = 2 * ridge - 1
    for z in (1, 9):
        b.box((1, 1, z), (rear, 1, z), "tuff_bricks")
        b.box((1, 2, z), (rear, 3, z), plaster)
        b.box((0, 4, z), (rear + 1, 4, z), timber, axis="x")
        b.box((2, 5, z), (rear - 1, 5, z), plaster)
        b.box((4, 6, z), (rear - 3, 6, z), plaster)
        for x in (1, ridge, rear):
            b.box((x, 2, z), (x, 3, z), timber, axis="y")
        for x in (ridge - 1, ridge + 1):
            lattice(b, x, 2, z, "dark_oak", "east", "west")
        lattice(b, ridge, 5, z, "dark_oak", "east", "west")

    b.box((rear, 1, 2), (rear, 1, 8), "tuff_bricks")
    b.box((rear, 2, 2), (rear, 3, 8), plaster)
    for x in (1, rear):
        b.box((x, 4, 2), (x, 4, 8), timber, axis="z")
    for z in (3, 7):
        b.box((2, 4, z), (rear - 1, 4, z), timber, axis="x")
    b.box((ridge, 6, 0), (ridge, 6, 10), timber, axis="z")

    # Shallow tiled pitches parallel to the street, with one projecting course.
    for z in range(11):
        for edge, step, facing in ((0, 1, "east"), (rear + 1, -1, "west")):
            slab(b, edge, 5, z, "deepslate_tile")
            b.stair(edge + step, 5, z, "deepslate_tile_stairs", facing)
            slab(b, edge + 2 * step, 6, z, "deepslate_tile")
            b.stair(edge + 3 * step, 6, z, "deepslate_tile_stairs", facing)
            if ridge == 5:
                b.put(edge + 4 * step, 6, z, "deepslate_tiles")
                slab(b, edge + 4 * step, 7, z, "deepslate_tile")
        if ridge == 5 or z in (0, 10):
            b.put(ridge, 7, z, "polished_deepslate")
        else:
            slab(b, ridge, 7, z, "polished_deepslate")
    return b


def teahouse():
    b = street_house(4, "stripped_spruce_log", "smooth_sandstone")
    b.box((1, 0, 2), (6, 0, 8), "spruce_planks")
    b.box((0, 0, 4), (7, 0, 6), "polished_andesite")
    b.box((7, 1, 4), (7, 3, 6), "air")
    for z in (3, 7):
        b.box((7, 1, z), (7, 3, z), "stripped_spruce_log", axis="y")
        lamp(b, 1, 3, z)
    b.put(4, 5, 5, "stripped_spruce_log", axis="y")
    lamp(b, 4, 4, 5)

    # An open timber shopfront, two outward-facing benches and tea tables.
    for z in (2, 3, 7, 8):
        b.stair(1, 1, z, "spruce_stairs", "east")
        b.put(0, 4, z, "green_wool")
    for z in (4, 6):
        b.stair(0, 4, z, "spruce_stairs", "north" if z == 4 else "south", half="top")
    for z, seat, back in ((3, 2, "north"), (7, 8, "south")):
        for x in (3, 4):
            b.stair(x, 1, seat, "spruce_stairs", back)
            b.stair(x, 1, z, "oak_stairs", "west" if x == 3 else "east", half="top")
        b.put(3, 2, z, "flower_pot")
    b.put(4, 2, 7, "potted_bamboo")
    b.put(6, 1, 2, "spruce_planks")
    b.put(6, 2, 2, "flower_pot")
    for z in (7, 8):
        b.put(5, 1, z, "spruce_planks")
        sides = ("south",) if z == 7 else ("north", "south")
        lattice(b, 5, 2, z, "spruce", *sides)
    lattice(b, 5, 2, 9, "dark_oak", "east", "west", "north")

    # A walled service court with a water jar and a low flowering canopy.
    for z in range(1, 10):
        for x in range(8, 11):
            if x == 10 or z in (1, 9):
                h = 2 if z in (1, 9) else 1
                b.box((x, 1, z), (x, h, z), "tuff_bricks")
                slab(b, x, h + 1, z, "stone_brick")
    b.put(9, 1, 3, "cauldron")
    b.put(9, 0, 2, "moss_block")
    b.put(9, 1, 2, "azalea")
    b.box((8, 0, 7), (9, 0, 8), "moss_block")
    b.put(8, 1, 8, "flowering_azalea")
    b.box((9, 1, 7), (9, 3, 7), "oak_log", axis="y")
    for x, y, z in ((9, 3, 6), (8, 3, 7), (9, 3, 8), (9, 4, 7), (8, 4, 7), (9, 4, 8)):
        leaves = "flowering_azalea_leaves" if x == 8 or z == 8 else "azalea_leaves"
        b.put(x, y, z, leaves, distance=str(abs(x - 9) + y - 3 + abs(z - 7)),
              persistent="true", waterlogged="false")
    return b


def pawnshop():
    b = street_house(5, "stripped_dark_oak_log", "tuff_bricks")
    b.box((2, 0, 2), (8, 0, 8), "spruce_planks")
    b.box((0, 0, 5), (4, 0, 5), "smooth_stone")
    for z in (2, 3, 7, 8):
        b.put(1, 1, z, "dark_oak_planks")
        for y in (2, 3):
            lattice(b, 1, y, z, "dark_oak", "north", "south")
    for z in (4, 6):
        b.box((1, 1, z), (1, 3, z), "stripped_dark_oak_log", axis="y")
        b.put(0, 3, z, "red_wool")
        lamp(b, 0, 2, z)
    b.box((0, 4, 4), (0, 4, 6), "dark_oak_planks")
    for z in (3, 7):
        b.stair(0, 4, z, "dark_oak_stairs", "south" if z == 3 else "north", half="top")
        lamp(b, 3, 3, z)
    lamp(b, 7, 3, 3)

    # The counter is 1.5 blocks above the floor. Leave z=8 free around its end.
    for z in (2, 7):
        b.box((5, 1, z), (5, 3, z), "stripped_dark_oak_log", axis="y")
    b.box((5, 4, 2), (5, 4, 7), "stripped_dark_oak_log", axis="z")
    for z in range(3, 7):
        b.put(5, 1, z, "dark_oak_planks")
        slab(b, 5, 2, z, "dark_oak")
    for x in (2, 3):
        b.stair(x, 1, 2, "dark_oak_stairs", "north")
    b.put(2, 1, 8, "dark_oak_planks")
    b.put(2, 2, 8, "potted_azalea_bush")
    # Storage without four extra fisherman job sites.
    for z in (2, 3):
        b.put(8, 1, z, "dark_oak_planks")
        b.put(8, 2, z, "bookshelf")
    b.put(8, 1, 5, "bookshelf")
    b.put(8, 2, 5, "flower_pot")
    for x in (7, 8):
        b.put(x, 1, 6, "dark_oak_planks")
        b.put(x, 2, 6, "bookshelf")
    b.put(7, 3, 6, "lantern", hanging="false", waterlogged="false")
    return b


# Local (x,z) waypoints. Each line follows the same floor, including the corner
# around the counter. A bed extends southwards from its foot.
SHOPS = {
    "teahouse": {
        "name": "茶馆", "color": "#376552", "bed": (6, 7), "work": (6, 3),
        "routes": (((0, 5), (9, 5)), ((3, 4), (3, 6)), ((6, 4), (6, 6))),
        "captions": ("木檐下两段长凳，正中三格敞开", "东侧小院，炼药锅作水缸，南角栽花树", "两席相对，中廊直通后院"),
    },
    "pawnshop": {
        "name": "当铺", "color": "#963f30", "bed": (8, 7), "work": (8, 4),
        "routes": (((0, 5), (4, 5)), ((4, 3), (4, 8), (6, 8), (6, 3)),
                   ((6, 4), (7, 4)), ((6, 7), (7, 7))),
        "captions": ("深木格窗，双灯之间留一格窄门", "青砖封山，深色瓦脊沿街延伸", "高柜南端留口，内外两侧相通"),
    },
}


def route_cells(shop):
    for route in shop["routes"]:
        for (x, z), (u, v) in pairwise(route):
            for i in range(min(x, u), max(x, u) + 1):
                for j in range(min(z, v), max(z, v) + 1):
                    yield i, j


def check_space(b, shop):
    """Count whole air blocks over the floor after the receiver disappears."""
    x, z = shop["bed"]
    reserved = {(x, z), (x, z + 1), shop["work"]}
    path = set(route_cells(shop))
    assert not path & reserved
    heights = {}
    for x, z in path | reserved:
        assert b._blocks[x, 0, z][0][0] != "minecraft:air"
        clearance = 0
        for y in range(1, SIZE[1]):
            pos = x, y, z
            if pos != ENTRY and b._blocks[pos][0][0] != "minecraft:air":
                break
            clearance += 1
        assert clearance >= (2 if (x, z) == shop["work"] else 3), (x, z, clearance)
        heights[x, z] = clearance
    return min(heights[p] for p in path)


def furnish(b, key):
    b.jigsaw(ENTRY, "west_up", name="beatjap_world:county/" + key)
    x, z = SHOPS[key]["bed"]
    for dz, part in enumerate(("foot", "head")):
        b.put(x, 1, z + dz, "red_bed", facing="south", part=part, occupied="false")
    x, z = SHOPS[key]["work"]
    if key == "teahouse":
        b.put(x, 1, z, "barrel", facing="west", open="false")
    else:
        b.put(x, 1, z, "lectern", facing="west", has_book="false", powered="false",
              nbt={"id": "minecraft:lectern"})
    b.entity((x - 1, 1, z), {"id": "minecraft:villager", "Age": 0})


PAPER, PANEL, INK, MUTED = "#ece8dc", "#faf7ef", "#25332f", "#575f58"
VIEW = (1040, 790)
FONT = cache(preview_font)


def label(draw, xy, text, size, color=INK, bold=False, anchor="lm"):
    draw.text(xy, text, font=FONT(size, bold=bold), anchor=anchor, fill=color)


def render(renderer, building, azimuth, elevation, *, cut=False, plan=False):
    """Use the repair shop's 26.3 face/UV resolver, including multipart windows."""
    width, height = VIEW
    vx, vz = sin(radians(azimuth)), cos(radians(azimuth))
    tilt, rise = sin(radians(elevation)), cos(radians(elevation))

    def project(x, y, z):
        forward = x * vx + z * vz
        return x * vz - z * vx, forward * tilt - y * rise, forward * rise + y * tilt

    visible = {}
    for (x, y, z), ((name, state), _) in building._blocks.items():
        if name in ("minecraft:air", "minecraft:jigsaw"):
            continue
        if (plan or cut) and y > 2:
            continue
        if cut and y and (z >= 9 or (x <= 1 and z != 1 and name != "minecraft:spruce_stairs")):
            continue
        visible[x, y, z] = name, state

    faces = []
    for (x, y, z), (block, properties) in visible.items():
        depth = project(x, y, z)[2]
        for vertices, texture, uv, *region in renderer.geometry(block, properties):
            points = [project(x + dx, y + dy, z + dz) for dx, dy, dz in vertices]
            a, b, _, d = points
            if (b[0] - a[0]) * (d[1] - a[1]) <= (b[1] - a[1]) * (d[0] - a[0]) + 1e-7:
                continue
            top = all(abs(p[1] - vertices[0][1]) < 1e-6 for p in vertices)
            front = all(abs(p[0] - vertices[0][0]) < 1e-6 for p in vertices)
            light = 113 if top else 108 if front else 83
            if not (cut or plan) and y < 5 and 1 <= z <= 9:
                if (x, 5, z) in visible or (x, 6, z) in visible:
                    light -= 10 if x in (1, 9) or z in (1, 9) else 33
            if top and (x, y + 1, z) in visible:
                light -= 16
            if block == "minecraft:lantern":
                light = 133
            faces.append((depth, sum(p[2] for p in points), points, texture, uv, region, light))

    xs, ys, _ = zip(*(p for face in faces for p in face[2]))
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    scale = 60 if plan else min((width - 96) / (max(xs) - min(xs)), (height - 94) / (max(ys) - min(ys)))

    def screen(p):
        return width + 2 * scale * (p[0] - cx), height + 2 * scale * (p[1] - cy)

    image = Image.new("RGBA", (width * 2, height * 2), PANEL)
    if not plan:
        corners = [screen(project(x, 0, z)) for x, z in ((0, 0), (11, 0), (11, 11), (0, 11))]
        shadow = Image.new("L", image.size)
        ImageDraw.Draw(shadow).polygon([(x + 20, y + 14) for x, y in corners], fill=65)
        image.paste("#423325", (0, 0, *image.size), shadow.filter(ImageFilter.GaussianBlur(20)))
    for _, _, points, texture, uv, region, light in sorted(faces, key=lambda f: f[:2]):
        renderer.draw_face(image, [screen(p) for p in points], texture, uv, region, light)
    return image.convert("RGB").resize(VIEW, Image.Resampling.LANCZOS)


def floor_plan(renderer, b, shop, headroom):
    image = render(renderer, b, 0, 90, plan=True)
    draw = ImageDraw.Draw(image, "RGBA")
    left, top = 190, 65

    def center(x, z):
        return left + 60 * x + 30, top + 60 * z + 30

    for i in range(12):
        x, z = left + 60 * i, top + 60 * i
        draw.line((x, top, x, top + 660), "#faf7ef55")
        draw.line((left, z, left + 660, z), "#faf7ef55")
        if i < 11:
            label(draw, (x + 30, 39), str(i), 20, MUTED, anchor="mm")
            label(draw, (166, z + 30), str(i), 20, MUTED, anchor="mm")
    label(draw, (882, 39), "东  +X", 22, bold=True)
    label(draw, (155, 756), "南  +Z", 22, bold=True)
    label(draw, (48, 360), "西街", 29, shop["color"], True)
    label(draw, (48, 398), "入口", 24)
    for route in shop["routes"]:
        points = [center(*p) for p in route]
        for width, color in ((15, "#184642"), (9, "#8ef4d9")):
            draw.line(points, color, width, joint="curve")
            for x, y in points:
                r = width // 2
                draw.ellipse((x-r, y-r, x+r, y+r), fill=color)
    x, y = center(0, 5)
    draw.polygon(((x-19, y-17), (x+11, y), (x-19, y+17)), fill="#fff4cd", outline=INK, width=2)
    for (x, z), h, name, color in ((shop["work"], 1, "工", "#ffd377"), (shop["bed"], 2, "床", "#b3d8ff")):
        u, v = center(x, z)
        draw.rectangle((u-25, v-25, u+25, v-35+60*h), fill=color+"dd", outline=INK, width=2)
        label(draw, (u, v+30*(h-1)), name, 25, bold=True, anchor="mm")
    for y, text, color in ((265, "通路", "#8ef4d9"), (327, "床位", "#b3d8ff"), (389, "工作位", "#ffd377")):
        draw.rectangle((877, y-10, 897, y+10), fill=color, outline=INK)
        label(draw, (910, y), text, 24)
    label(draw, (877, 484), "沿线净高", 23, MUTED)
    label(draw, (877, 526), f"≥ {headroom} 格", 29, shop["color"], True)
    label(draw, (520, 755), "北向上    /    标色为床和主工位", 22, MUTED, anchor="mm")
    return image


def draw_sheet(sheet, title, note):
    draw = ImageDraw.Draw(sheet)
    edge = sheet.width - 48
    label(draw, (48, 63), title, 49, bold=True)
    label(draw, (edge, 63), "离线预览    /    Minecraft 26.3", 26, MUTED, anchor="rm")
    draw.line((48, 113, edge, 113), fill="#bcb6a7", width=2)
    label(draw, (48, 150), note, 25, MUTED)
    return draw


def previews(buildings, heights, client_jar):
    overview = Image.new("RGB", (2176, 1534), PAPER)
    index = draw_sheet(overview, "县城十字街   /   茶馆与当铺",
                       "每栋 11 × 8 × 11 格（X × Y × Z）    ·    西向入口 (0, 1, 5)    ·    west_up    ·    地坪 Y = 0    ·    图中已将拼图口还原为空气")
    with ZipFile(client_jar) as jar:
        renderer = VanillaPreview(jar)
        for row, (key, b) in enumerate(buildings.items()):
            shop = SHOPS[key]
            name, accent = shop["name"], shop["color"]
            detail = Image.new("RGB", (2200, 1984), PAPER)
            draw = draw_sheet(detail, f"0{row+1}    {name}   /   县城十字街",
                              "11 × 8 × 11 格（X × Y × Z）    ·    西向入口 (0, 1, 5)    ·    west_up    ·    地坪 Y = 0    ·    室内切去屋面、西侧门脸和南墙")
            bx, bz = shop["bed"]
            wx, wz = shop["work"]
            notes = (*shop["captions"], f"床 ({bx}, 1, {bz}) 至 ({bx}, 1, {bz+1})    工作位 ({wx}, 1, {wz})")
            labels = ("街口望入", "斜上方", "室内切面", "通行平面")
            views = (render(renderer, b, -104, 8),
                     render(renderer, b, *((123, 35) if row == 0 else (-53, 24))),
                     render(renderer, b, -57, 48, cut=True),
                     floor_plan(renderer, b, shop, heights[key]))
            base = 193 + row * 655
            index.rectangle((48, base+6, 58, base+43), fill=accent)
            label(index, (78, base+23), name, 37, accent, True)
            label(index, (2128, base+23), f"入口至室内净高 ≥ {heights[key]} 格", 24, MUTED, anchor="rm")
            for col, (view, title, note) in enumerate(zip(views, labels, notes)):
                x, y = 48 + (col % 2) * 1064, 210 + (col // 2) * 881
                label(draw, (x, y+18), title, 31, accent, True)
                label(draw, (x+172, y+20), note, 24, MUTED)
                detail.paste(view, (x, y+58))
                if col < 3:
                    px = 48 + 700 * col
                    overview.paste(view.resize((680, 517), Image.Resampling.LANCZOS), (px, base+61))
                    label(index, (px, base+611), title, 25, accent, True)
                    label(index, (px+132, base+611), note, 22)
            detail.save(PREVIEW / f"{key}.png")
    overview.save(PREVIEW.with_suffix(".png"))


def write_notes(buildings, heights):
    notes = [
        "# 县城十字街 · 茶馆与当铺",
        "",
        "离线预览，使用同一份模板方块和 26.3 客户端原版模型。光照和阴影为示意，未实机拼接。",
        "在工作树根目录执行 `python -I beatjap-world/tools/county_shops.py`，同时生成两份 NBT、总览、分图和本说明。",
        "",
        "## 普通县城与兵工厂县城的共用宅地",
        "",
        "- 局部坐标按 (x,y,z)，从西北角地坪 (0,0,0) 起算。+X 向东进深，+Z 向南沿街，+Y 向上。范围含端点。",
        "- 每间面宽 11、进深 11，含挑檐与院墙。整块 11×8×11 空间独占，y=0 铺地，y=1…7 为建筑净空。相邻同侧地块中心距至少 11 格。",
        "- 两种城郭父件均高 8 格，实体墙高出地坪 4 格。",
        f"- 唯一接收端 {ENTRY}，朝 west_up，name 分别为 `beatjap_world:county/teahouse`、`beatjap_world:county/pawnshop`，joint 为 aligned，落成为 minecraft:air。",
        "- 未旋转时父端在相对子件 (-1,1,5) 朝 east_up，target 对应接收端 name。街面与 y=0 齐平，沿入口至少留 1 格宽、3 格高的通路。",
        "- 每间一名无业成年村民，床脚在北、床头在南。茶馆木桶和后院炼药锅、当铺讲台可认领。木楼梯只作座椅装饰。",
        "",
    ]
    for key, b in buildings.items():
        shop = SHOPS[key]
        x, z = shop["bed"]
        u, v = shop["work"]
        palette = sorted({state[0].removeprefix("minecraft:") for state, _ in b._blocks.values()})
        notes.extend([
            f"## {shop['name']} · county/{key}.nbt",
            "",
            f"- 床脚 {(x, 1, z)}，床头 {(x, 1, z+1)}。工作位 {(u, 1, v)}。",
            f"- 分图 `{key}.png` 的青色路线均有连续地坪，逐格上方至少 {heights[key]} 个完整空气格。",
            ("- 正面长凳 x=1、z=2…3 和 7…8。主路 z=5、x=0…9，穿过两席直达后院。"
             if key == "teahouse" else
             "- 门洞 x=1、z=5。柜面 x=5、z=3…6，高出地坪 1.5 格。由客侧 x=4 经南端 (5,1,8) 到内侧 x=6，两侧可沿 z=3…8 通行。"),
            f"- 原版方块 {len(palette)} 种（含空气和拼图口，省略 minecraft:） " + "、".join(palette) + "。",
            "",
        ])
    (PREVIEW / "接口说明.md").write_text("\n".join(notes), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--client-jar", type=Path, default=JAR)
    args = parser.parse_args()
    buildings = {"teahouse": teahouse(), "pawnshop": pawnshop()}
    heights = {key: check_space(b, SHOPS[key]) for key, b in buildings.items()}
    for key, b in buildings.items():
        furnish(b, key)
        b.write(COUNTY / f"{key}.nbt")
    if not args.preview:
        return
    PREVIEW.mkdir(parents=True, exist_ok=True)
    previews(buildings, heights, args.client_jar)
    write_notes(buildings, heights)


if __name__ == "__main__":
    main()
