"""South-facing county yamen and offline views from the east gate."""

import argparse
from functools import cache
from pathlib import Path
import sys
from zipfile import ZipFile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_structures import lattice
from city_street import CLIENT, INK, MUTED, PAPER, RED, TEAL, Scene, fit, label
from county import county_house, county_walls, plot
from county_approach import CountyModels
from county_drum import place
from county_shops import lamp, slab
from generate_templates import OUTPUT
from humor_v3_structures import Structure, preview_font
from structure_nbt import NbtList
import numpy as np
from PIL import Image, ImageDraw


PLATES = Path(__file__).resolve().parents[2] / "_preview/art-county-yamen"
PLAQUE = "县署"


def forecourt(b):
    # Return the brick wings behind the jambs, leaving the receiver in the paving axis.
    for edge, end, post in ((0, 2, 3), (10, 8, 7)):
        for z in range(6, 10):
            b.box((edge, 1, z), (edge, 2, z), "tuff_bricks")
            slab(b, edge, 3, z, "deepslate_tile")
        for x in range(min(edge, end), max(edge, end) + 1):
            b.box((x, 1, 10), (x, 2, 10), "tuff_bricks")
            slab(b, x, 3, 10, "deepslate_tile")
        b.box((end, 1, 9), (end, 3, 9), "tuff_bricks")
        b.put(end, 1, 10, "polished_tuff")
        b.put(end, 2, 10, "chiseled_tuff_bricks")
        b.put(end, 3, 10, "polished_tuff")
        b.box((end, 4, 8), (end, 4, 10), "stripped_spruce_log", axis="z")
        b.put(post, 1, 9, "polished_tuff")
        b.box((post, 2, 9), (post, 3, 9), "stripped_dark_oak_log", axis="y")
        b.box((post, 1, 10), (post, 2, 10), "air")
        b.box((post, 4, 8), (post, 4, 10), "stripped_dark_oak_log", axis="z")
        lamp(b, post, 3, 10)
        b.box((end - 1, 0, 7), (end + 1, 0, 8), "moss_block")
        b.put(end, 1, 8, "azalea")
        b.put((edge + end) // 2, 1, 7, "flowering_azalea")

    b.box((4, 4, 9), (6, 4, 9), "stripped_dark_oak_log", axis="x")
    for x, side in ((4, "west"), (6, "east")):
        b.stair(x, 3, 9, "dark_oak_stairs", side, half="top")
    for x in range(2, 9):
        if x in (2, 8):
            b.box((x, 5, 8), (x, 5, 10), "deepslate_tiles")
        else:
            b.put(x, 5, 9, "deepslate_tiles")
            for z in (8, 10):
                slab(b, x, 5, z, "deepslate_tile")
    lines = NbtList(dict, tuple({"text": line} for line in ("", PLAQUE, "", "")))
    b.put(5, 4, 10, "birch_wall_sign", facing="south", waterlogged="false", nbt={
        "id": "minecraft:sign",
        "front_text": {"messages": lines, "filtered_messages": lines, "color": "black"},
    })


def hall(b):
    # Three bays with a continuous sill only under the two lattice windows.
    b.box((0, 1, 0), (10, 3, 0), "smooth_sandstone")
    b.box((0, 4, 0), (10, 4, 0), "stripped_dark_oak_log", axis="x")
    b.box((0, 4, 5), (10, 4, 5), "stripped_spruce_log", axis="x")
    for x in (0, 10):
        b.box((x, 1, 1), (x, 1, 4), "tuff_bricks")
        b.box((x, 2, 1), (x, 3, 4), "smooth_sandstone")
        b.box((x, 4, 1), (x, 4, 4), "stripped_spruce_log", axis="z")
        b.box((x, 5, 2), (x, 5, 4), "smooth_sandstone")
        for z in (2, 3):
            lattice(b, x, 2, z, "dark_oak", "north", "south")
    for x in (0, 3, 7, 10):
        for z in (0, 5):
            b.put(x, 1, z, "polished_tuff")
            b.box((x, 2, z), (x, 3, z), "stripped_dark_oak_log", axis="y")
    for x in (1, 2, 8, 9):
        b.put(x, 1, 5, "stripped_spruce_log", axis="x")
        for y in (2, 3):
            lattice(b, x, y, 5, "dark_oak", "east", "west")
    for x in (3, 7):
        b.box((x, 4, 1), (x, 4, 6), "stripped_dark_oak_log", axis="z")
        lamp(b, x, 3, 6)
        lamp(b, x, 3, 2)
    b.box((0, 5, 3), (10, 5, 3), "stripped_spruce_log", axis="x")
    for x in range(11):
        for z, face, step in ((0, "south", 1), (6, "north", -1)):
            slab(b, x, 5, z, "deepslate_tile")
            b.stair(x, 5, z + step, "deepslate_tile_stairs", face)
            b.stair(x, 6, z + step * 2, "deepslate_tile_stairs", face)
        b.put(x, 6, 3, "deepslate_tiles")
        if x in (0, 10):
            b.put(x, 7, 3, "polished_deepslate")
        else:
            slab(b, x, 7, 3, "polished_deepslate")


def furnishings(b):
    # A low writing table, loose paper and a brush cup. Two isolated bookcases.
    for x, face in ((4, "west"), (6, "east")):
        b.stair(x, 1, 2, "dark_oak_stairs", face, half="top")
        b.box((x, 2, 1), (x, 3, 1), "birch_trapdoor", facing="south", half="bottom",
              open="true", powered="false", waterlogged="false")
    b.box((5, 1, 0), (5, 3, 0), "red_terracotta")
    b.stair(5, 1, 1, "spruce_stairs", "north")
    slab(b, 5, 1, 2, "dark_oak", "top")
    b.put(4, 2, 2, "red_carpet")
    b.put(5, 2, 2, "white_carpet")
    b.put(6, 2, 2, "flower_pot")
    for x in (2, 8):
        b.put(x, 1, 1, "spruce_planks")
        b.put(x, 2, 1, "bookshelf")
        slab(b, x, 3, 1, "dark_oak")
        for dx, face in ((-1, "west"), (1, "east")):
            b.box((x + dx, 1, 1), (x + dx, 2, 1), "dark_oak_trapdoor", facing=face,
                  half="bottom", open="true", powered="false", waterlogged="false")


def yamen():
    b = plot("yamen")
    b.box((0, 0, 0), (10, 0, 10), "stone_bricks")
    b.box((1, 0, 1), (9, 0, 5), "spruce_planks")
    b.box((4, 0, 6), (6, 0, 10), "polished_andesite")
    forecourt(b)
    hall(b)
    furnishings(b)
    return b


def street(building):
    # The renderer uses a 32-block lighting window starting at county (64, 31).
    field = Structure((32, 8, 32))
    for (x, y, z), state in county_walls()._blocks.items():
        if x >= 64 and 31 <= z <= 62:
            field._blocks[x - 64, y, z - 31] = state
    place(field, building, 17, 2, 0)
    place(field, county_house(court=True), 3, 2, 0)
    place(field, county_house(), 3, 21, 2)
    return field


class YamenModels(CountyModels):
    """Show the sign's second line on its actual south face in the offline renderer."""

    @cache
    def geometry(self, block, props):
        faces = super().geometry(block, props)
        if block != "minecraft:birch_wall_sign":
            return faces
        # Scene samples 16 px per quad. Split just the sign front to keep the glyphs legible.
        result = []
        for points, texture, uv, *bounds in faces:
            if bounds != [0, 1, 12, 7]:
                result.append((points, texture, uv))
                continue
            board = self.texture(texture, 100).crop(bounds).resize((64, 32), Image.Resampling.NEAREST)
            ImageDraw.Draw(board).text((32, 12), PLAQUE, font=preview_font(10), anchor="mm", fill="#19130e")
            self.board = np.asarray(board)
            a, b, _, d = np.array(points)
            du, dv = (b - a) / 4, (d - a) / 2
            for j in range(2):
                for i in range(4):
                    p = a + du * i + dv * j
                    result.append(((p, p + du, p + du + dv, p + dv), (i, j),
                                   ((0, 0), (16, 0), (16, 16), (0, 16))))
        return result

    @cache
    def pixels(self, texture):
        if isinstance(texture, tuple):
            i, j = texture
            return self.board[j * 16:j * 16 + 16, i * 16:i * 16 + 16]
        return super().pixels(texture)


def plan(scene):
    # County x=78..95 and z=32..49. Show the top faces of the y=2 layer.
    unit, extent = 80, 1440
    crop = scene.render((extent, extent), (23, 24, 10), (23, 0, 10), span=18, cut=3)
    image = Image.new("RGB", (1600, 1600), INK)
    image.paste(crop, (unit, unit))
    d = ImageDraw.Draw(image, "RGBA")

    def point(x, z):
        return (x - 76.5) * unit, (z - 30.5) * unit

    for i in range(18):
        u, v = point(78 + i, 32 + i)
        d.line((u - 40, 80, u - 40, 1520), "#ffffff48", 2)
        d.line((80, v - 40, 1520, v - 40), "#ffffff48", 2)
        label(d, u, 40, str(78 + i), 31, PAPER, True, "mm")
        label(d, 40, v, str(32 + i), 31, PAPER, True, "mm")
    label(d, 1560, 40, "X", 32, "#84ecd4", True, "mm")
    label(d, 40, 1560, "Z", 32, "#84ecd4", True, "mm")
    label(d, 1560, 800, "↑", 55, PAPER, True, "mm")
    label(d, 1560, 865, "北", 35, PAPER, True, "mm")
    label(d, 800, 1560, "城郭坐标    /    每格 1 方块    /    地坪 y = 0", 32, PAPER, True, "mm")
    d.rectangle((point(80.5, 32.5), point(91.5, 43.5)), outline="#85f5d4", width=8)
    route = [point(95, 47), point(86, 47), point(86, 36)]
    for color, width in ((INK, 24), ("#85f5d4", 12)):
        d.line(route, color, width)
    u, v = route[-1]
    d.polygon(((u, v - 25), (u + 25, v + 18), (u - 25, v + 18)), "#85f5d4", INK, 4)
    for z, key in ((44, "A"), (43, "B")):
        u, v = point(86, z)
        d.ellipse((u - 33, v - 33, u + 33, v + 33), RED, PAPER, 4)
        label(d, u, v, key, 40, "white", True, "mm")
    for x in (81, 93):
        u, v = point(x, 44)
        d.ellipse((u - 37, v - 37, u + 37, v + 37), outline="#ffda7f", width=7)
    for x, z, text in ((89.5, 37, "正堂"), (83, 40, "小院"), (82, 47, "主街"), (94, 48.4, "东门")):
        u, v = point(x, z)
        d.rounded_rectangle((u - 76, v - 34, u + 76, v + 34), 8, "#183735eb")
        label(d, u, v, text, 38, "white", True, "mm")
    return image


VIEWS = (
    ("gate", "沿街望县署", "门廊退进灰砖墙内一格，双灯之间悬木匾。"),
    ("inside", "走入正堂", "案上铺纸，背后两座文书架分列东西。"),
    ("east", "东门进街", "从东门向西，过第一盏街灯向右转。"),
    ("court", "穿过小院", "石路穿院，正堂两边的木格窗透光。"),
    ("back", "院门回望", "从堂前看向主街，杜鹃沿墙栽在两侧。"),
    ("roof", "街角屋顶", "正堂一条东西向长脊，门廊短檐低两格。"),
    ("plan", "坐标俯视", "上北下南，隐藏 y ≥ 3 的方块。"),
)


def previews(building, client):
    size = (1800, 1080)
    with ZipFile(client) as jar:
        scene = Scene(street(building), YamenModels(jar))
        images = (
            scene.render(size, (22.5, 2.62, 21.2), (22.5, 3.52, 10), fov=77),
            scene.render(size, (22.72, 2.62, 7.54), (22.35, 2.6, 3), fov=103),
            scene.render(size, (29.96, 2.62, 19.85), (23.8, 3.27, 11.6), fov=81),
            scene.render(size, (22.5, 2.62, 12.05), (22.5, 2.6, 6.35), fov=104),
            scene.render(size, (21.35, 2.62, 7.7), (24.6, 2.65, 12.6), fov=103),
            scene.render(size, (13, 18, 33), (22.5, 2.84, 7.7), span=23.5),
            plan(scene),
        )
    PLATES.mkdir(parents=True, exist_ok=True)
    page = Image.new("RGB", (2400, 2256), PAPER)
    d = ImageDraw.Draw(page)
    d.rectangle((48, 40, 61, 109), RED)
    label(d, 86, 70, "东门内街的县署", 56, INK, True)
    label(d, 540, 82, "县城十字街    /    普通城与联动城共用", 28, MUTED)
    label(d, 2352, 51, "第 41 批    ·    离线预览", 29, RED, True, "rm")
    label(d, 2352, 96, "Minecraft 26.3    /    11 × 8 × 11 格", 24, INK, True, "rm")
    for y in (138, 945, 1518, 2166):
        d.line((48, y, 2352, y), "#c9c4b6", 2)

    slots = ((48, 188, 1140), (1212, 188, 1140),
             (48, 992, 750), (825, 992, 750), (1602, 992, 750),
             (48, 1564, 900), (975, 1564, 540))
    for i, ((key, title, caption), image, (x, y, width)) in enumerate(zip(VIEWS, images, slots), 1):
        label(d, x, y, f"{i:02}", 25, RED, True)
        label(d, x + 48, y, title, 32, INK, True)
        if i < 7:
            label(d, x + 239, y + 3, caption, 21, MUTED)
        page.paste(fit(image, (width, width * image.height // image.width)), (x, y + 40))
        plate = Image.new("RGB", (image.width, image.height + 108), PAPER)
        plate.paste(image, (0, 108))
        pen = ImageDraw.Draw(plate)
        label(pen, 34, 52, title, 38, INK, True)
        label(pen, 275, 54, caption, 26, MUTED)
        label(pen, image.width - 34, 54, "东门县署    /    离线预览", 25, RED, True, "rm")
        plate.save(PLATES / f"{key}.png")

    label(d, 1570, 1564, "从东门走到案前", 32, INK, True)
    label(d, 1570, 1642, "沿主街走到 (86, 47)，向北经 A、B 两口，", 28, INK)
    label(d, 1570, 1690, "穿过小院，到 (86, 36) 公案前。", 28, INK)
    label(d, 1570, 1760, "上北下南，绿框为宅地，绿线为步行路线，黄圈为街灯。", 25, MUTED)
    for i, (name, value) in enumerate((
        ("A   城郭向北", "(86, 1, 44)"), ("B   县署向南", "(86, 1, 43)"),
        ("宅地边界", "x 81…91   /   z 33…43"), ("通道净宽", "3 格，地坪与主街齐平"))):
        x = 1570 + i % 2 * 400
        y = 1860 + i // 2 * 160
        label(d, x, y, name, 26, RED if i < 2 else TEAL, True)
        label(d, x, y + 55, value, 29, INK, True)
    label(d, 48, 2209, "两城各有 16 处宅地、1 座鼓楼和 1 处县署。普通城保留 3 座花园，联动城保留 2 座花园和修械所。", 25, TEAL, True)
    label(d, 2352, 2209, "模板渲染    /    光照与匾字为模拟", 24, MUTED, False, "rm")
    page.save(PLATES.with_suffix(".png"))


def notes():
    (PLATES / "接口说明.md").write_text(r"""# 东门内街县署 · 第 41 批

总图及七幅分图均为 **离线预览**。县署取自写入 NBT 的同一份方块数据。城郭窗口为
x=64…95、z=31…62，西邻为院宅，西南为民居。两种城郭在此处布局一致。
未加载地形、实体或窗口外的远景。日照、灯光及木匾字形为模拟，实际生成与显示由负责人集成后验证。

## 沿街入堂

- east 从东门向西看，gate 从街对面看院门，court 在门廊看向正堂，inside 在堂口看公案，
  back 从堂前回望院门。这五张的视点都在地坪上方 1.62 格。roof 从西南俯看两条屋脊。
- plan 隐去 y≥3，图上朝北，左上方块 (78,32)，右下 (95,49)，每格 80 像素。
  绿框为宅地，黄圈为 (81,44)、(93,44) 两盏街灯。图中 A、B 标注拼接前的位置。
- 从东门 (95,47) 沿主街往西走到 (86,47)，向北经 A、B，走到公案前 (86,36)。
  x=85…87、z=36…44 的地坪均为 y=0 整块。拼接后中线至少有三格净空，两侧梁托下至少两格。
  公案在 x=85…87、z=35，地毯和空花盆表现案布、纸张与笔筒。
- 东西文书架各用一块普通书架，中心位于 (83,2,34)、(89,2,34)。柜侧与屏风用木活板门，
  保留原版开合。仅有建筑陈设，没有容器、工作站、床位、居民或自定义交互。

## 接口

共用池 `beatjap_world:county/houses` 以权重 1 追加 rigid 子件。父端 A 朝 north_up，
target 与子端 B 的 name 同为 `beatjap_world:county/yamen`。县署复用 `county.plot`，
11×8×11，地坪 y=0，最高 y=7。唯一接收口 (5,1,10) 朝 south_up，无下游口。
两个接口均为 aligned，final_state 均为 minecraft:air。未旋转时局部 (x,y,z) 映射到城郭 (81+x,y,33+z)。

以下为 96×96 城郭外框内的坐标，按顺时针旋转，A、B 均在 y=1。

| 旋转 | A 城郭 (x,z) | B 县署 (x,z) | 县署 x | 县署 z |
| --- | --- | --- | --- | --- |
| 0° | (86,44) 北 | (86,43) 南 | 81…91 | 33…43 |
| 90° | (51,86) 东 | (52,86) 西 | 52…62 | 81…91 |
| 180° | (9,51) 南 | (9,52) 北 | 4…14 | 52…62 |
| 270° | (44,9) 西 | (43,9) 东 | 33…43 | 4…14 |

两份父件已与本工作树生成前的 af4e1b84 基线逐字节比较。解压后仅 (86,1,44) 的
target 从 county/garden 改为 county/yamen。四门、主街、支巷及其他 15 个接口保留。

| 城郭 | 宅地 | 县署 | 鼓楼 | 花园 | (44,1,58) |
| --- | ---: | ---: | ---: | ---: | --- |
| 普通 | 16 | 1 | 1 | 3 | 花园 |
| 联动 | 16 | 1 | 1 | 2 | 修械所 |

## 重生命令

在工作树根目录用 PowerShell 执行，依赖 Python 3.10、Pillow 和 NumPy。客户端只读。

```powershell
python -I beatjap-world/tools/county_yamen.py --client-jar "D:\Arron_DOC\Desktop\整合包\_gradle-astra\caches\neoformruntime\artifacts\minecraft_26.3_client.jar"
```

也可用 `python -I beatjap-world/tools/county_yamen.py --no-preview` 只写子件。
下列命令让原生成器写到工作树内的临时目录，只取回两个父件。为避免本机 gzip 写入异常，仅限制本次 Python 进程使用单核。

```powershell
@'
import ctypes
k = ctypes.windll.kernel32
assert k.SetProcessAffinityMask(ctypes.c_void_p(-1), 1)
from pathlib import Path
import sys, tempfile, shutil
sys.path.insert(0, "beatjap-world/tools")
import generate_templates, arsenal_structures
for module, name in ((generate_templates, "walls.nbt"), (arsenal_structures, "walls_arsenal.nbt")):
    target = module.OUTPUT / "county" / name
    with tempfile.TemporaryDirectory(dir=".") as tmp:
        module.OUTPUT = Path(tmp)
        sys.argv = [module.__file__, "--no-preview"]
        module.main()
        src = Path(tmp) / "county" / name
        shutil.copyfile(src, target)
'@ | python -I -B -
```
""", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT)
    parser.add_argument("--preview", action=argparse.BooleanOptionalAction, default=True)
    args = parser.parse_args()
    building = yamen()
    building.write(OUTPUT / "county/yamen.nbt")
    if args.preview:
        previews(building, args.client_jar)
        notes()


if __name__ == "__main__":
    main()
