"""Build the Huaxing department store and its offline street and circulation plates."""
import argparse
from functools import cache
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from city_clock import NEIGHBOURS, tree
from city_street import (BEAM, BRICK, CLIENT, INK, LIME, MUTED, OUTPUT, PAPER, PLASTER,
                         RED, ROOT, STONE, TEAL, TILE, WOOD, Lot, Models, Scene,
                         corner_shops, fit, label, lane_houses, side_shop, street)
from humor_v3_structures import preview_font
from structure_nbt import NbtList


PLATES = ROOT / "_preview/art-city-store"
NAME = "華興百貨"
LACQUER = "stripped_mangrove_log"
GREEN = "dark_prismarine"
INLAY = "red_terracotta"
TIMBER = "spruce_planks"
HEIGHT = 15


def shell(b):
    # Ground-floor windows sit two blocks behind the upper floor on both streets.
    b.box((1, 0, 1), (13, 0, 13), STONE)
    b.box((2, 0, 2), (9, 0, 9), TIMBER)
    for i in (8, 9):
        for j in range(8, 14):
            b.put(i, 0, j, INLAY)
            b.put(j, 0, i, INLAY)
    b.shell((1, 1, 1), (10, 4, 10), BRICK)
    b.box((1, 5, 1), (12, 5, 12), LIME)
    b.box((2, 5, 2), (11, 5, 11), TIMBER)
    b.shell((1, 6, 1), (12, 9, 12), BRICK)
    b.box((1, 10, 1), (12, 10, 12), TILE)
    b.box((5, 10, 5), (8, 10, 8), "glass")
    for i in range(1, 13):
        for x, z in ((i, 1), (1, i), (i, 12), (12, i)):
            b.put(x, 10, z, LIME)
            b.put(x, 11, z, BRICK)
            b.slab(x, 12, z, "smooth_sandstone")
        # North and west elevations face the adjoining parcels.
        for x, z in ((i, 1), (1, i)):
            b.put(x, 5, z, PLASTER)
            if i in (2, 3, 5, 6, 8, 9):
                b.window(x, z, 7, 2, x == 1)
                if x == 1 or i < 4:
                    b.window(x, z, 2, 2, x == 1)
            if i <= 10:
                b.put(x, 1, z, STONE)
                b.put(x, 4, z, BEAM)


def frontage(b, east):
    """Repeated paired lights lead into a taller, three-light corner bay."""
    def at(i, depth):
        return (depth, i) if east else (i, depth)

    for i in range(1, 11):
        x, z = at(i, 10)
        b.put(x, 4, z, BEAM)
        if i in (1, 4, 7, 10):
            b.post(x, z, 1, 3, WOOD if i < 7 else LACQUER)
        elif i < 7:
            b.put(x, 1, z, BEAM)
            b.window(x, z, 2, 2, east)
        elif east:
            b.post(x, z, 1, 3, "air")
        else:
            b.door(x, z, hinge="left" if i == 8 else "right", opened=True, wood="dark_oak")
            b.put(x, 3, z, "mangrove_planks")

    for i in range(1, 13):
        x, z = at(i, 12)
        u, v = at(i, 13)
        if i in (1, 4, 7):
            b.put(x, 1, z, STONE)
            b.post(x, z, 2, 3, LIME)
        b.put(x, 4, z, BEAM if i < 7 else "mangrove_planks")
        b.slab(u, 4, v, GREEN, "top")
        b.slab(u, 5, v, "smooth_sandstone", "top")
        if i in (2, 3, 5, 6):
            b.put(x, 6, z, PLASTER)
            b.window(x, z, 7, 3, east)
            b.slab(u, 6, v, "smooth_sandstone", "top")
        if i < 7:
            b.slab(u, 10, v, "smooth_sandstone")
            continue

        # A recessed red frieze with a single ceramic flower on each face.
        b.put(x, 11, z, INLAY)
        b.put(x, 12, z, LIME)
        b.slab(u, 12, v, "smooth_sandstone")
        if i in (7, 11):
            b.post(x, z, 6, 11, BRICK)
            b.post(u, v, 6, 11, LIME)
        if 8 <= i <= 10:
            b.put(x, 6, z, GREEN)
            b.window(x, z, 7, 3, east)
            b.put(x, 10, z, BEAM)
            b.slab(u, 6, v, GREEN, "top")
        if i == 9:
            b.put(x, 11, z, "yellow_glazed_terracotta", facing="east" if east else "south")
        if i == 12:
            b.post(x, z, 6, 12, INLAY)
            b.put(u, 6, v, LIME)
            b.post(u, v, 7, 12, BRICK)
            b.put(u, 13, v, LIME)
            b.put(u, 14, v, GREEN)


def entry(b):
    b.slab(13, 4, 13, GREEN, "top")
    b.slab(13, 5, 13, "smooth_sandstone", "top")
    b.put(13, 6, 13, LIME)
    b.post(13, 13, 7, 12, INLAY)
    for y in (8, 11):
        b.put(13, y, 13, "yellow_glazed_terracotta", facing="south")
    b.box((12, 13, 12), (13, 13, 13), LIME)
    b.box((12, 14, 12), (13, 14, 13), GREEN)
    for x, z in ((2, 11), (6, 11), (11, 2), (11, 6), (11, 11)):
        b.lamp(x, 4, z)
    for x, z in ((8, 12), (11, 12), (12, 8), (12, 11)):
        b.lamp(x, 3, z)
    lines = NbtList(dict, tuple({"text": line} for line in ("", NAME, "", "")))
    b.put(9, 3, 11, "birch_wall_sign", facing="south", waterlogged="false", nbt={
        "id": "minecraft:sign",
        "front_text": {"messages": lines, "filtered_messages": lines, "color": "black"},
    })


def stairs(b):
    # Open the deck one step early so the player's trailing edge clears the soffit.
    for x in (2, 3):
        for y in range(1, 6):
            z = 9 - y
            if y > 1:
                b.post(x, z, 1, y - 1, BEAM)
            b.stair(x, y, z, "spruce_stairs", "north")
        b.box((x, 5, 5), (x, 5, 7), "air")
    for x, z in ((2, 8), (3, 8), (4, 8), (4, 7), (4, 6), (4, 5), (4, 4)):
        b.put(x, 6, z, "dark_oak_fence", waterlogged="false",
              west=str(z == 8).lower(), east=str(x < 4).lower(),
              north=str(x == 4 and z > 4).lower(), south=str(z < 8).lower())


def cabinet(b, start, end, y, fabrics):
    """Inset bolts of cloth, a shelf of ceramics and a projecting timber crown."""
    for x in (start, end):
        b.post(x, 2, y, y + 2)
    b.box((start, y + 3, 2), (end, y + 3, 2), BEAM)
    for x, color in enumerate(fabrics, start + 1):
        b.put(x, y, 2, "flower_pot" if x % 2 else "potted_azalea_bush")
        b.slab(x, y + 1, 2, "dark_oak", "top")
        b.put(x, y + 2, 2, color + "_wool")


def sales_floor(b):
    cabinet(b, 4, 9, 1, ("cyan", "light_blue", "white", "red"))
    # An offset sales counter leaves access to the back on both ends.
    for x in range(5, 9):
        b.put(x, 1, 4, BEAM if x in (5, 8) else "mangrove_planks")
    b.lamp(5, 2, 4, False)
    b.slab(6, 2, 4, "dark_oak")
    b.slab(7, 2, 4, "dark_oak")
    b.put(8, 2, 4, "potted_poppy")
    for x, color in ((6, "red"), (7, "yellow")):
        b.put(x, 1, 6, color + "_wool")
        b.put(x, 2, 6, "glass")
        b.stair(x, 1, 7, "dark_oak_stairs", "south", half="top")
        b.put(x, 2, 7, "flower_pot" if x == 6 else "potted_blue_orchid")
    for x, z in ((4, 5), (9, 5), (6, 8)):
        b.lamp(x, 4, z)


def gallery(b):
    cabinet(b, 5, 10, 6, ("red", "orange", "white", "green"))
    b.stair(6, 6, 5, "spruce_stairs", "west", half="top")
    b.stair(9, 6, 5, "spruce_stairs", "east", half="top")
    for x in (7, 8):
        b.slab(x, 6, 5, "spruce", "top")
    b.lamp(6, 7, 5, False)
    b.put(9, 7, 5, "potted_flowering_azalea_bush")
    # Hanging swatches and seats along the two window walls.
    b.box((2, 8, 9), (2, 8, 11), WOOD, axis="z")
    for z, color in enumerate(("cyan", "orange", "red"), 9):
        b.put(3, 8, z, color + "_wall_banner", facing="east", nbt={"id": "minecraft:banner"})
        b.stair(z, 6, 11, "spruce_stairs", "south")
    for z in (3, 4, 5):
        b.stair(11, 6, z, "spruce_stairs", "east")
    b.box((5, 5, 7), (8, 5, 10), INLAY)
    for x, end in ((6, "west"), (7, "east")):
        for z in (8, 9):
            b.stair(x, 6, z, "dark_oak_stairs", end, half="top")
    b.put(6, 7, 8, "potted_poppy")
    b.put(7, 7, 9, "flower_pot")
    for x, z in ((3, 3), (9, 4), (4, 9), (10, 9)):
        b.lamp(x, 9, z)


def emporium():
    b = Lot()
    shell(b)
    frontage(b, False)
    frontage(b, True)
    entry(b)
    stairs(b)
    sales_floor(b)
    gallery(b)
    return b


def square():
    """Open sightline across the intersection, with shaded benches at the back."""
    b = Lot()
    b.box((2, 0, 2), (12, 0, 12), STONE)
    b.box((4, 0, 4), (11, 0, 11), "polished_granite")
    b.box((5, 0, 5), (10, 0, 10), STONE)
    for x, z in ((4, 10), (10, 4), (4, 4)):
        b.box((x - 1, 0, z - 1), (x + 1, 0, z + 1), "moss_block")
        tree(b, x, z)
    for i in range(6, 9):
        b.stair(i, 1, 4, "spruce_stairs", "north")
        b.stair(4, 1, i, "spruce_stairs", "west")
    for x, z in ((4, 12), (12, 4)):
        b.put(x, 1, z, STONE)
        b.lamp(x, 2, z, False)
    return b


def promenade():
    b = Lot()
    b.box((2, 0, 4), (12, 0, 11), STONE)
    for x in (3, 9):
        tree(b, x, 2)
    for x in (2, 6, 10):
        for z in (5, 9):
            b.put(x, 1, z, STONE)
            b.post(x, z, 2, 3, WOOD)
        b.box((x, 4, 5), (x, 4, 9), BEAM)
    for x in range(1, 12):
        for z in (4, 10):
            b.slab(x, 4, z, GREEN)
        for z in range(5, 10):
            b.slab(x, 5, z, GREEN)
    for z in (5, 9):
        b.box((2, 4, z), (10, 4, z), BEAM)
    for x in (4, 8):
        b.lamp(x, 3, 9)
        for i in range(x - 1, x + 2):
            b.stair(i, 1, 5, "spruce_stairs", "north")
    return b


def department_store():
    # Same first ring and starting anchor as customs_clock, without occupants.
    t = street(HEIGHT, emporium(), side_shop(False), square(), promenade(),
               pools=("homes", "homes", "homes", "bookshop"))
    t.jigsaw((15, 1, 15), "down_north", name="beatjap_world:city/centre")
    return t


class StoreModels(Models):
    """Rasterise the sign text separately from the 16 px block textures."""

    @cache
    def geometry(self, block, props):
        faces = super().geometry(block, props)
        if block != "minecraft:birch_wall_sign":
            return faces
        result = []
        for points, texture, uv, *bounds in faces:
            if bounds != [0, 1, 12, 7]:
                result.append((points, texture, uv))
                continue
            board = self.texture(texture, 100).crop(bounds).resize((64, 32), Image.Resampling.NEAREST)
            ImageDraw.Draw(board).text((32, 12), NAME, font=preview_font(10, bold=True),
                                       anchor="mm", fill="#18120e")
            self.board = np.asarray(board)
            a, b, _, d = np.array(points)
            du, dv = (b - a) / 4, (d - a) / 2
            for j in range(2):
                for i in range(4):
                    p = a + du * i + dv * j
                    quad = (p, p + du, p + du + dv, p + dv)
                    result.append((quad, (i, j), ((0, 0), (16, 0), (16, 16), (0, 16))))
        return result

    @cache
    def pixels(self, texture):
        if isinstance(texture, tuple):
            i, j = texture
            return self.board[j * 16:j * 16 + 16, i * 16:i * 16 + 16]
        return super().pixels(texture)


def floor(scene, upper):
    """Cut away the upper storeys. Draw routes through cell centres in plan space."""
    unit = 80
    page = scene.render((1280, 1280), (8, 38, 8), (8, 0, 8), span=16, cut=8 if upper else 3)
    draw = ImageDraw.Draw(page, "RGBA")

    def path(color, *points):
        line = [((x + .5) * unit, (z + .5) * unit) for x, z in points]
        for fill, width in ((PAPER, 19), (color, 11)):
            draw.line(line, fill, width, joint="curve")
        end = np.array(line[-1])
        direction = np.sign(end - line[-2])
        side = direction[::-1] * (1, -1)
        for fill, r in ((PAPER, 26), (color, 18)):
            tip = end + direction * r
            base = end - direction * r
            draw.polygon([tuple(tip), tuple(base + side * r), tuple(base - side * r)], fill)

    def tag(x, z, text, fill=INK):
        u, v = (x + .5) * unit, (z + .5) * unit
        radius = len(text) * 18 + 14
        draw.rounded_rectangle((u - radius, v - 26, u + radius, v + 26), 8, fill)
        label(draw, u, v - 2, text, 33, PAPER, True, "mm")

    if upper:
        path(RED, (2.5, 6), (2.5, 3))
        path(TEAL, (2.5, 3), (5, 3), (5, 6), (9, 6))
        path(TEAL, (9, 6), (9, 10), (5, 10), (5, 7))
        tag(2.5, 5, "上楼", RED)
        tag(7.5, 5, "陈列台")
        tag(6.5, 8.5, "瓷器")
        tag(3, 10, "布样")
        tag(10, 11, "窗座")
    else:
        path(TEAL, (8, 15), (8, 8), (4, 8), (4, 5))
        path(TEAL, (4, 5), (8, 5), (8, 8), (15, 8))
        path(TEAL, (4, 5), (4, 3), (9, 3), (9, 5))
        path(RED, (4, 8), (4, 9), (2.5, 9), (2.5, 3))
        path("#a06a24", (0, 11), (11, 11), (11, 0))
        tag(2.5, 5, "上楼", RED)
        tag(6.5, 4, "柜台")
        tag(6.5, 6.5, "展柜")
        tag(9, 13, "南门", RED)
        tag(13, 9, "东门", RED)
        tag(4, 11, "骑楼", "#915617")
    tag(13.8, 14.5, "北 ↑")
    return page


def junction(scene, models):
    """Use the exact first-ring lots and rotations selected by the four ports."""
    unit = 32
    side = 32 * unit

    def roof(s):
        return s.render((side, side), (16, 40, 16), (16, 0, 16), span=32)

    shops = roof(Scene(corner_shops(), models))
    homes = roof(Scene(lane_houses(), models))
    page = Image.new("RGB", (56 * unit, 56 * unit), PAPER)
    for direction, turns, dx, dz in NEIGHBOURS:
        tile = shops if direction == "西" else homes
        page.paste(tile.rotate(-90 * turns), ((dx + 12) * unit, (dz + 12) * unit))
    page = Image.blend(page, Image.new("RGB", page.size, PAPER), .32)
    page.paste(roof(scene), (12 * unit, 12 * unit))
    draw = ImageDraw.Draw(page, "RGBA")
    draw.rectangle((384, 384, 1407, 1407), outline=INK, width=5)
    for x, z, w, h in ((14, -4, 3, 8), (28, 14, 8, 3), (15, 28, 3, 8), (-4, 15, 8, 3)):
        u, v = (x + 12) * unit, (z + 12) * unit
        draw.rectangle((u, v, u + w * unit, v + h * unit), "#0e928a88", TEAL, 6)
    for x, z, text in ((6, 6, "北   里弄"), (50, 6, "东   里弄"),
                       (50, 50, "南   里弄"), (6, 50, "西   书店")):
        label(draw, x * unit, z * unit, text, 50, INK, True, "mm")
    return page


VIEWS = (
    ("street", (1568, 1400), (19, 2.62, 26.6), (7, 8.7, 8), 66),
    ("entrance", (1600, 1000), (12, 2.62, 15), (8, 2.7, 10), 77),
    ("inside", (1600, 1000), (9.35, 2.62, 9.4), (5.7, 2.55, 5), 94),
    ("upstairs", (1600, 1000), (10.5, 7.62, 6.5), (5.8, 7.72, 8), 90),
    ("landing", (1600, 1000), (3.1, 7.62, 3.24), (7, 7.4, 7.5), 93),
)

CAPTIONS = {
    "street": ("广场望向百货商店", "红砖转角抬高两格，绿色挑檐绕过南、东两面骑楼。"),
    "entrance": ("南门近景", "红陶铺地直通双扇门，东侧敞口可从另一条街进入。"),
    "inside": ("首层营业厅", "绕过玻璃展柜，可到北侧柜台、货架和西侧木梯。"),
    "upstairs": ("二楼陈列厅", "天窗下的陈列台，西侧挂布样，临街窗下设长座。"),
    "landing": ("回望梯口", "梯口向北，东、南两侧设护栏。楼上脚位 y = 6。"),
    "ground": ("首层动线", "青线环绕展柜，红线上楼，赭色线沿骑楼贯通两街。"),
    "gallery": ("二楼动线", "从北侧平台向东转，绕陈列台走到窗边。"),
    "junction": ("四向拼接", "北向上，外圈为邻块局部。青框标出错位后共用的三格路面。"),
}


def detail(key, picture):
    w, h = picture.size
    page = Image.new("RGB", (w + 96, h + 192), PAPER)
    draw = ImageDraw.Draw(page)
    title, caption = CAPTIONS[key]
    label(draw, 48, 50, "华兴百货    /    " + title, 37, INK, True)
    label(draw, w + 48, 50, "都市街区     43", 27, RED, True, "rm")
    page.paste(picture, (48, 100))
    label(draw, 48, h + 145, caption, 27, MUTED)
    page.save(PLATES / (key + ".png"))


def overview(pictures, size):
    page = Image.new("RGB", (2368, 2144), PAPER)
    draw = ImageDraw.Draw(page)
    draw.rectangle((64, 54, 76, 131), fill=RED)
    label(draw, 103, 86, "华兴百货", 76, INK, True)
    label(draw, 461, 98, "街角骑楼与两层营业厅", 34, TEAL, True)
    label(draw, 2304, 68, "第 43 批    /    都市中心候选", 32, RED, True, "rm")
    label(draw, 2304, 120, f"{size} 格    ·    离线预览    ·    未接入生成池", 26, MUTED, False, "rm")
    layout = (("street", 64, 180, 1120, 1000), ("inside", 1224, 180, 1080, 460),
              ("upstairs", 1224, 720, 1080, 460), ("ground", 64, 1296, 720, 720),
              ("gallery", 824, 1296, 720, 720), ("junction", 1584, 1296, 720, 720))
    for number, (key, x, y, w, h) in enumerate(layout, 1):
        image = pictures[key]
        extra = (image.height - round(image.width * h / w)) // 2
        page.paste(fit(image.crop((0, extra, image.width, image.height - extra)), (w, h)), (x, y))
        title, _ = CAPTIONS[key]
        label(draw, x, y + h + 35, f"0{number}", 28, RED, True)
        label(draw, x + 55, y + h + 34, title, 30, INK, True)
    label(draw, 418, 1215, "南门进店，东门临街。地坪 y = 0，街面视点 y = 2.62。", 25, MUTED)
    label(draw, 64, 2096, "环逛展柜与柜后通道，西侧双宽楼梯上楼。", 25, MUTED)
    label(draw, 824, 2096, "梯口朝北，平层脚位由 y = 1 升至 y = 6。", 25, MUTED)
    label(draw, 1584, 2096, "青框内三格路面连续，四边拼图口同高。", 25, MUTED)
    page.save(PLATES.with_suffix(".png"))


def notes(size):
    text = f"""# 华兴百货 · 都市中心候选

模板 `beatjap_world:city/department_store`，尺寸 {size} 格。局部坐标为 (x,y,z)，
东为 +X，南为 +Z，平面图北向上，范围都含两端。主楼在西北角，东北是低铺，
西南是休息廊，东南是树荫广场。街景视点 (19,2.62,26.6)。

## 从街面到二楼

- 地坪方块 y=0，脚位 y=1。南门 x=8…9、z=10，深色橡木双扇门初始打开，
  门楣 y=3，净高 2 格。东口 x=10、z=8…9，净高 3 格。两条红陶铺地都延至街边。
  骑楼沿 z=11 和 x=11 转弯，通至西、北人行道，最窄 1 格。绕开灯和门牌的沿线净高至少 2 格。
- 展柜 x=6…7、z=6…7。由南门向西沿 z=8 走至 x=4，北转到 z=5 后沿柜前向东，
  从 x=8 转回东出口。北柜 x=5…8、z=4，货架 z=2，柜后 z=3 净宽 1 格，
  可从 x=4、9 进出。首层楼板底面 y=5，平层主通道净高 4 格，吊灯下至少 3 格。
- 从 z=9 转向北，双宽木梯 x=2…3、z=8…4。每一级沿北向升两次半格，
  五级把脚位从 y=1 抬到 y=6。楼板在 x=2…3、z=5…7 留空，z=4 保留最高一级，第一阶高半部脚位 y=2，
  上方至楼板 3 格，跨到第二阶时仍有 2.5 格。平台 z=3，东、南设护栏，沿 z=3 东行。
- 二楼脚位 y=6，屋面 y=10，净高 4 格，吊灯下至少 3 格。沿 x=5 走到 z=6，
  再经 x=9、z=10 绕回陈列台。天窗 x、z=5…8。楼梯只通营业层。

## 接口和落位

按 WORLDGEN_PLAN §2.2 与现有海关钟楼的起始件约定，适用于 `beatjap_world:city/start`
中的 rigid 单模板。路心 (15,1,15) 为 `down_north`，名为 `beatjap_world:city/centre`，
只作起点定位。以下四口 name 与 target 都是 `beatjap_world:city/street`，joint 为 aligned。
所有拼图方块最终替换为空气。x 或 z 为 14…17 时，y=0 是平滑石头，y=1…14 通空。
第一圈沿用钟楼的定向池，后续由邻块接 `beatjap_world:city/blocks`。

| 方位 | 本地口 | 朝向 | 目标池（beatjap_world:city/） | 图示邻块 | 顺时针 | 西北角偏移 (X,Z) | 共用路面 |
|---|---|---|---|---|---|---|---|
| 北 | (15,1,0) | north_up | homes | lane_houses | 90° | (−1,−32) | x=14…16 |
| 东 | (31,1,15) | east_up | homes | lane_houses | 180° | (32,−1) | z=14…16 |
| 南 | (16,1,31) | south_up | homes | lane_houses | 270° | (1,32) | x=15…17 |
| 西 | (0,1,16) | west_up | bookshop | corner_shops | 0° | (−32,1) | z=15…17 |

先绕邻块中心旋转，每 90° 将 (x,z) 映射到 (31−z,x)，再加偏移，地坪同高。
四格街道横向错开一格，接口位于三格重合带中间。拼接图只截取每个邻块靠近本块的 12 格。
模板本身没有居民、工位、容器或战利品，未改任何池，当前不会自然生成。

## 离线复现

工作树根目录，Python 3.10、Pillow、NumPy。第一条生成模板和图版，第二条仅生成模板。

```powershell
python -I beatjap-world/tools/city_store.py
python -I beatjap-world/tools/city_store.py --no-preview
```

默认 --client-jar 指向 {CLIENT}。包内只写 NBT，原版 16×16 材质由游戏提供。
砖墙与白陶瓦配平滑砂岩线脚，深海晶石作绿檐，红陶和黄色带釉陶瓦点缀角柱。
门牌文字、布样静态形态及日照为离线近似。平面图按水平剖切显示，路线和文字为图注。
没有启动游戏，碰撞、区块更新、自然生成与实际地形拼合未实测。
"""
    (PLATES / "接口说明.md").write_text(text, encoding="utf-8")


def preview(template, client):
    PLATES.mkdir(parents=True, exist_ok=True)
    pictures = {}
    with ZipFile(client) as jar:
        models = StoreModels(jar)
        scene = Scene(template, models)
        # Avoid adding the four overlapping porch lights to the daylight pass.
        scene.lamps = [(x, y, z) for x, y, z in scene.lamps if x < 10 and z < 10 or x == z == 11.5]
        for key, (w, h), eye, aim, fov in VIEWS:
            image = scene.render((w * 3 // 2, h * 3 // 2), eye, aim, fov=fov)
            pictures[key] = fit(image, (w, h))
        pictures["ground"] = floor(scene, False)
        pictures["gallery"] = floor(scene, True)
        pictures["junction"] = junction(scene, models)
    size = " × ".join(map(str, template.size))
    for key, image in pictures.items():
        detail(key, image)
    overview(pictures, size)
    notes(size)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT)
    parser.add_argument("--no-preview", action="store_true")
    args = parser.parse_args()
    template = department_store()
    template.write(OUTPUT / "city/department_store.nbt")
    if not args.no_preview:
        preview(template, args.client_jar)


if __name__ == "__main__":
    main()
