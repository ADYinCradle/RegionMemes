"""City centre. Run python -I beatjap-world/tools/city_clock.py [--no-preview]."""
import argparse
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from structure_nbt import Template
from humor_v3_structures import Structure
from city_street import (AIR, BEAM, BRICK, CLIENT, INK, LIME, MUTED, OUTPUT, PAPER, RED,
                         ROOT, STONE, TEAL, Lot, Models, Scene, corner_shops, fit, label,
                         household, street, unit)

PLATES = ROOT / "_preview/art-city-clock"
COPPER = "waxed_oxidized_cut_copper"
SLATE = "polished_deepslate"
HEIGHT = 32
RECEPTION = (6, 1, 3)


class Tower(Lot):
    """A taller NW lot. The other three lots use the same rotation as city_street."""

    def __init__(self):
        Structure.__init__(self, (14, HEIGHT, 14))

    def deck(self, radius, y, material):
        self.box((6 - radius, y, 6 - radius), (6 + radius, y, 6 + radius), material)

    def lip(self, radius, y, material, half="bottom"):
        for i in range(6 - radius, 7 + radius):
            for j in (6 - radius, 6 + radius):
                self.slab(i, y, j, material, half)
                self.slab(j, y, i, material, half)


def lobby(b):
    b.deck(5, 0, STONE)
    b.deck(4, 0, "polished_granite")
    b.deck(3, 0, "smooth_sandstone")
    b.deck(1, 0, "polished_granite")
    b.put(6, 0, 6, "chiseled_sandstone")
    b.shell((1, 1, 1), (11, 5, 11), "cut_sandstone")
    b.deck(5, 5, LIME)
    b.deck(4, 5, BEAM)
    b.deck(3, 5, "spruce_planks")
    b.deck(5, 6, BRICK)
    b.lip(6, 6, LIME)

    for side in (False, True):
        for wall in (1, 11):
            for i in range(1, 12):
                x, z = (wall, i) if side else (i, wall)
                b.put(x, 1, z, STONE)
                if i in (2, 3, 9, 10) or (wall == 1 and 5 <= i <= 7):
                    b.window(x, z, 2, 2, side)
                    b.put(x, 4, z, BEAM)
                elif i in (4, 8):
                    b.box((x, 2, z), (x, 4, z), "quartz_pillar", axis="y")

        # South and east share a three-wide portico and a recessed timber frame.
        for i in range(4, 9):
            x, z = (12, i) if side else (i, 12)
            b.put(x, 5, z, LIME)
            b.slab(x, 6, z, COPPER)
            if i in (4, 8):
                b.lamp(x, 4, z)
                b.post(10 if side else i, i if side else 10, 1, 4, "stripped_dark_oak_log")
            else:
                for j in range(9, 14):
                    x, z = (j, i) if side else (i, j)
                    b.put(x, 0, z, "polished_granite" if i == 6 else STONE)
                    if j == 11:
                        b.post(x, z, 1, 4, "air")
                    if j == 10:
                        b.put(x, 4, z, BEAM)
        b.put(12 if side else 6, 5, 6 if side else 12, "chiseled_sandstone")

    # The clerks have a passage behind the desk and an open end at either side.
    for x in (3, 9):
        b.box((x, 1, 2), (x, 3, 2), "bookshelf")
        b.lamp(x, 4, 7)
    b.box((4, 1, 4), (8, 1, 4), BEAM)
    b.put(6, 1, 4, "cartography_table")
    b.put(4, 2, 4, "potted_azalea_bush")
    b.lamp(8, 2, 4, False)
    b.lamp(6, 4, 6)
    for z in (6, 7, 8):
        b.stair(2, 1, z, "spruce_stairs", "west")


# Read as seen from outside on each elevation. The minute hand reaches the rim.
DIAL = (
    "S###*###S",
    "##..|..##",
    "#...|...#",
    "#...|...#",
    "*...@||.*",
    "#.......#",
    "#.......#",
    "##.....##",
    "S###*###S",
)
MATERIALS = {"S": LIME, "#": SLATE, "*": "yellow_concrete", "@": "yellow_concrete",
             "|": "black_concrete", ".": "smooth_quartz"}


def customs_house():
    b = Tower()
    lobby(b)
    b.shell((2, 7, 2), (10, 14, 10), BRICK)
    b.deck(3, 11, "spruce_planks")
    for wall in (2, 10):
        for i in (4, 6, 8):
            for sill, height in ((8, 3), (12, 2)):
                b.window(i, wall, sill, height)
                b.window(wall, i, sill, height, True)
            b.put(i, 7, wall, LIME)
            b.put(wall, 7, i, LIME)
            b.put(i, 11, wall, BEAM)
            b.put(wall, 11, i, BEAM)
        for i in (2, 10):
            b.put(i, 14, wall, "cut_sandstone")
    for i in (3, 9):
        for j in (1, 11):
            for x, z in ((i, j), (j, i)):
                b.post(x, z, 7, 13, BRICK)
                b.put(x, 14, z, LIME)
    b.deck(4, 15, LIME)
    b.lip(5, 15, LIME, "top")
    for row, pattern in enumerate(DIAL):
        for x, symbol in enumerate(pattern, 2):
            for i, j in ((x, 10), (10, 12 - x), (12 - x, 2), (2, x)):
                b.put(i, 24 - row, j, MATERIALS[symbol])

    # A square lantern with open sides and a low sheet-copper cap.
    b.deck(4, 25, LIME)
    b.lip(5, 25, LIME)
    b.deck(4, 26, COPPER)
    for x in (4, 8):
        for z in (4, 8):
            b.post(x, z, 27, 28, "cut_sandstone")
    b.deck(2, 29, COPPER)
    b.lip(3, 29, COPPER)
    b.lamp(6, 28, 6)
    b.deck(1, 30, COPPER)
    b.put(6, 31, 6, "waxed_lightning_rod", facing="up", powered="false", waterlogged="false")
    return b


def tree(b, x, z):
    b.put(x, 0, z, "dirt")
    b.post(x, z, 1, 5, "oak_log")
    for y, width in ((4, 2), (5, 2), (6, 1)):
        for dx in range(-width, width + 1):
            for dz in range(-width, width + 1):
                d = abs(dx) + abs(dz)
                if d <= width + 1 and (d or y == 6):
                    b.put(x + dx, y, z + dz, "azalea_leaves", distance=str(d + max(y - 5, 0)),
                          persistent="true", waterlogged="false")


def garden():
    """The two plots east of the street have low paired beds and an open walk."""
    b = Lot()
    for x in (2, 8):
        b.box((x, 0, 2), (x + 3, 0, 10), "moss_block")
        for i in range(x, x + 4):
            b.slab(i, 1, 11, "polished_andesite")
        for z in (3, 6, 9):
            b.put(x + 1, 1, z, "poppy")
    for x, z in ((4, 4), (9, 8)):
        tree(b, x, z)
    for z in (4, 5, 6):
        b.stair(12, 1, z, "spruce_stairs", "west")
    b.put(12, 1, 10, STONE)
    b.lamp(12, 2, 10, False)
    return b


def plaza():
    b = Lot()
    b.box((2, 0, 2), (12, 0, 11), STONE)
    b.box((3, 0, 3), (11, 0, 10), "polished_granite")
    b.box((4, 0, 4), (10, 0, 9), STONE)
    for z in (3, 10):
        tree(b, 3, z)
        for x in (6, 7, 8):
            b.stair(x, 1, z, "spruce_stairs", "north" if z == 3 else "south")
        b.put(11, 1, z, STONE)
        b.lamp(11, 2, z, False)
    return b


def customs_clock() -> Template:
    # Only the first four neighbours are fixed. All their exits use the weighted pool.
    t = street(HEIGHT, customs_house(), garden(), garden(), plaza(),
               pools=("homes", "homes", "homes", "bookshop"))
    # Anchor the crossing, not a rotated corner, inside the eight-chunk reference limit.
    t.jigsaw((15, 1, 15), "down_north", name="beatjap_world:city/centre")
    household(t, RECEPTION, (5, 1, 2), (6, 1, 2))
    return t


class StreetView(Scene):
    """Use the street rasterizer with room for the tower and its western neighbour."""

    def __init__(self, template, shops, models):
        self.models = models
        self.lamps = []
        self.solid = np.zeros((68, HEIGHT + 4, 36), np.float32)
        verts, coords, self.names = [], [], []
        for tile, dx, dz in ((shops, 0, 0), (template, 32, -1)):
            for (x, y, z), ((block, props), _) in tile._blocks.items():
                if block in AIR:
                    continue
                x, z = x + dx, z + dz
                faces = models.geometry(block, props)
                # In daylight add a warm glow only inside the lobby.
                if block == "minecraft:lantern" and 33 < x < 43 and 0 < z < 10:
                    self.lamps.append((x + .5, y + .5, z + .5))
                if len(faces) == 6 and block not in ("minecraft:glass", "minecraft:azalea_leaves"):
                    self.solid[x + 2, y + 2, z + 2] = 1
                for points, name, uv, *_ in faces:
                    verts.append(np.asarray(points) + (x, y, z))
                    coords.append(uv)
                    self.names.append(name)
        self.verts = np.array(verts)
        self.uv = np.array(coords)
        a, b, c, d = self.verts.transpose(1, 0, 2)
        normals = np.cross(d - a, b - a)
        self.n = normals / np.linalg.norm(normals, axis=1)[:, None]
        self.center = (a + c) / 2
        self.sun = unit((.36, 1, .62))
        target = np.array((32, 10, 16))
        self.shadow = self.render((2048, 2048), target + self.sun * 70, target,
                                  span=82, cut=HEIGHT, shadow=True)


VIEWS = (
    ("street", (1200, 1600), (17.85, 2.62, 29.4), (6.5, 13, 6.5), 53),
    ("skyline", (1920, 960), (5, 12, 79), (-8, 16, 8), 55),
    ("entrance", (1200, 1200), (6.5, 2.62, 17.5), (6.5, 3.1, 8), 76),
    ("hall", (1600, 960), (7.1, 2.62, 10.1), (5.6, 2.32, 4.6), 88),
)



# Offsets of the rotated NW corners relative to the clock. The western tile
# also appears in the perspective views, unrotated, at (-32, 1).
NEIGHBOURS = (("北", 1, -1, -32), ("东", 2, 32, -1),
              ("南", 3, 1, 32), ("西", 0, -32, 1))


def plan(scene):
    """One orthographic pass for both roofs. Rotate the neighbouring strips as tiles."""
    scale = 32
    roofs = scene.render((64 * scale, 33 * scale), (32, 60, 15.5), (32, 0, 15.5),
                         span=64, cut=HEIGHT)
    side = 32 * scale
    clock = roofs.crop((side, 0, 2 * side, side))
    shops = roofs.crop((0, scale, side, side + scale))
    page = Image.new("RGB", (44 * scale, 44 * scale), PAPER)
    for _, turns, dx, dz in NEIGHBOURS:
        page.paste(shops.rotate(-90 * turns), ((dx + 6) * scale, (dz + 6) * scale))
    page = Image.blend(page, Image.new("RGB", page.size, PAPER), .38)
    page.paste(clock, (6 * scale, 6 * scale))
    draw = ImageDraw.Draw(page, "RGBA")
    draw.rectangle((6 * scale, 6 * scale, 38 * scale - 1, 38 * scale - 1), outline=INK, width=4)
    for direction, _, dx, dz in NEIGHBOURS:
        # Only mark the three common lanes across each seam.
        if dz == -32:
            box, point = (14, -3, 17, 2), (15.5, -4.5)
        elif dx == 32:
            box, point = (30, 14, 35, 17), (36.5, 15.5)
        elif dz == 32:
            box, point = (15, 30, 18, 35), (16.5, 36.5)
        else:
            box, point = (-3, 15, 2, 18), (-4.5, 16.5)
        rect = tuple((n + 6) * scale for n in box)
        draw.rectangle(rect, fill=(13, 113, 107, 112), outline=TEAL, width=5)
        x, y = ((n + 6) * scale for n in point)
        draw.ellipse((x - 37, y - 37, x + 37, y + 37), fill=INK)
        label(draw, x, y - 2, direction, 40, PAPER, True, "mm")
    return page


def floor_plan(scene):
    page = scene.render((1024, 1024), (40, 40, 7), (40, 0, 7), span=16, cut=4)
    draw = ImageDraw.Draw(page, "RGBA")
    for rect in ((5, 5, 8, 14), (8, 5, 14, 8)):
        draw.rectangle(tuple(i * 64 for i in rect), fill=(12, 112, 110, 80))
    draw.line([(416, 1010), (416, 416), (1010, 416)], fill=PAPER, width=10)
    draw.polygon(((984, 394), (1016, 416), (984, 438)), fill=PAPER)
    draw.polygon(((394, 984), (416, 1016), (438, 984)), fill=PAPER)
    x, _, z = RECEPTION
    u, v = x * 64 + 32, z * 64 + 32
    draw.ellipse((u - 30, v - 30, u + 30, v + 30), fill=RED, outline=PAPER, width=3)
    label(draw, u, v - 2, "R1", 26, PAPER, True, "mm")
    return page


CAPTIONS = {
    "street": ("街对面仰视", "西北街角的砖塔，四面表针固定在三点。"),
    "skyline": ("街区天际线", "左侧书店最高到 y=12，右侧钟楼顶针到 y=31。"),
    "entrance": ("步行入口", "从南门直达柜台，向右可穿到东街。"),
    "plan": ("四向接路", "北向上，青色标出错位后重合的三格。"),
    "hall": ("接待门厅", "北窗下留出柜后通道，西侧是等候长椅。"),
    "floor": ("首层剖面", "R1 为住户初始位置，青色通道宽三格，净高至少三格。"),
}


def detail(key, picture):
    title, caption = CAPTIONS[key]
    w, h = picture.size
    sheet = Image.new("RGB", (w + 96, h + 190), PAPER)
    draw = ImageDraw.Draw(sheet)
    label(draw, 48, 54, "海关钟楼   /   " + title, 37, INK, True)
    label(draw, w + 48, 54, "离线预览", 26, RED, True, "rm")
    sheet.paste(picture, (48, 100))
    label(draw, 48, h + 143, caption, 25, MUTED)
    sheet.save(PLATES / (key + ".png"))


def overview(pictures, size):
    page = Image.new("RGB", (2304, 1624), PAPER)
    draw = ImageDraw.Draw(page)
    draw.rectangle((64, 49, 75, 131), fill=RED)
    label(draw, 100, 84, "海关钟楼", 74, INK, True)
    label(draw, 459, 94, "都市中心起始街区", 34, TEAL, True)
    label(draw, 2238, 71, "第 39 批    /    离线预览", 32, RED, True, "rm")
    label(draw, 2238, 119, f"{size} 格     ·     地坪 y=0", 25, MUTED, False, "rm")
    layout = (("street", 64, 184, 960, 1280), ("skyline", 1064, 184, 1176, 588),
              ("entrance", 1064, 892, 572, 572), ("plan", 1668, 892, 572, 572))
    for i, (key, x, y, w, h) in enumerate(layout, 1):
        page.paste(fit(pictures[key], (w, h)), (x, y))
        title, caption = CAPTIONS[key]
        label(draw, x, y + h + 39, f"0{i}", 29, RED, True)
        label(draw, x + 58, y + h + 38, title, 32, INK, True)
        label(draw, x, y + h + 87, caption, 25, MUTED)
    draw.line((64, 1593, 2240, 1593), fill=TEAL, width=3)
    page.save(PLATES.with_suffix(".png"))


def notes(template, size):
    lines = [
        "# 海关钟楼 · 都市中心（离线预览）", "",
        f"`beatjap_world:city/customs_clock`，尺寸 {size} 格。局部坐标按 (x,y,z) 排列，"
        "范围均含两端。东为 +X，南为 +Z。地坪 y=0，脚位 y=1，步行镜头 y=2.62。", "",
        "## 空间与通路", "",
        "- 西北角门厅外墙 x、z=1…11，挑檐伸至 0…12。表盘 y=16…24，中心 y=20，"
        "南、东、北、西四面都是静态三点。铜顶上方的顶针位于 (6,31,6)。上层无登楼通道。",
        "- 西南广场铺地 x=2…11、z=19…29。沿 x=5…7 从 z=26 向北走，"
        "穿过 z=17…14 主街和 z=11 南门，到 z=5 柜前。全程平地，三格宽，至少三格净高。",
        "- 东门在 x=11、z=5…7。从柜前往东沿 z=5…7 走到 x=14…17 主街。"
        "南、东入口的木过梁在 y=4，下方 y=1…3 净空，转角 x、z=5…7 同样畅通。",
        "- 接待柜台 x=4…8、z=4，正中为制图台。"
        f"柜后 R1 {RECEPTION} 生成一名无业成年人，床尾 (5,1,2) 朝向床头 (6,1,2)。"
        "沿 z=3、x=3…9 横向通行，两端可从 x=3 或 9 绕过柜台，净高至少三格。"
        "职业和床位由村民自行认领。", "",
        "## 拼图口与旋转", "",
        "沿用 city_street.street 从 city_block 读取的路面与接口。"
        "x 或 z 落在 14…17 的整条路为平滑石头。路心 (15,1,15) 的 city/centre 只定位起点。"
        "定位点和四个接口均替换为空气，道路上方 y=1…31 净空。", "",
        "| 方向 | 局部坐标 | orientation | name | target | pool | joint | final_state |",
        "|---|---|---|---|---|---|---|---|",
    ]
    ports = [(pos, dict(props)["orientation"], nbt)
             for pos, ((block, props), nbt) in template._blocks.items()
             if block == "minecraft:jigsaw" and nbt["name"] == "beatjap_world:city/street"]
    for pos, facing, nbt in ports:
        direction = {"north_up": "北", "east_up": "东", "south_up": "南", "west_up": "西"}[facing]
        fields = [nbt[k] for k in ("name", "target", "pool", "joint", "final_state")]
        lines.append("| " + " | ".join((direction, str(pos), facing, *fields)) + " |")
    lines += [
        "", "俯视图以钟楼为中心，淡色边带为现有 corner_shops 的旋转示例。"
        "邻块先绕自身顺时针旋转，每 90° 对应 (x,z) → (31−z,x)，再加西北角偏移。"
        "北、东侧 14…17 与 13…16 相交，南、西侧与 15…18 相交。", "",
        "| 方位 | 旋转 | 西北角偏移 (X,Z) | 接缝共用三格 |",
        "|---|---|---|---|",
    ]
    for (direction, turns, dx, dz), crossing in zip(NEIGHBOURS, ("x=14…16", "z=14…16", "x=15…17", "z=15…17")):
        lines.append(f"| {direction} | {turns * 90}° | ({dx},{dz}) | {crossing} |")
    lines += [
        "", "## 复现", "",
        "在工作树根目录使用 Python 3.10、NumPy、Pillow。", "",
        "```powershell", "python -I beatjap-world/tools/city_clock.py",
        "python -I beatjap-world/tools/city_clock.py --no-preview", "```", "",
        "第一条生成 NBT 和预览，第二条只写 NBT。所有钟楼图直接使用写出 NBT 的方块数据。"
        "取材于指定的 26.3 客户端 jar。透视图西邻来自 corner_shops()，书店与钟楼使用相同地坪和比例。"
        "光影为离线近似，拼接图和首层剖面上的文字与色块仅为图注。", "",
        "钟楼西侧接书店，其余三侧接有住户的里弄。四个邻块再从 city/blocks 池向外扩展。",
    ]
    (PLATES / "接口说明.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def preview(template, client):
    PLATES.mkdir(parents=True, exist_ok=True)
    pictures = {}
    offset = np.array((32, 0, -1))
    with ZipFile(client) as jar:
        scene = StreetView(template, corner_shops(), Models(jar))
        for key, (w, h), eye, aim, fov in VIEWS:
            image = scene.render((w * 3 // 2, h * 3 // 2), offset + eye, offset + aim,
                                 fov=fov, cut=HEIGHT)
            pictures[key] = fit(image, (w, h))
        pictures["plan"] = plan(scene)
        pictures["floor"] = floor_plan(scene)
    size = " × ".join(map(str, template.size))
    for key, picture in pictures.items():
        detail(key, picture)
    overview(pictures, size)
    notes(template, size)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--client-jar", type=Path, default=CLIENT)
    args = parser.parse_args()
    template = customs_clock()
    template.write(OUTPUT / "city/customs_clock.nbt")
    if args.preview:
        preview(template, args.client_jar)


if __name__ == "__main__":
    main()
