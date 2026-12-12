"""Generate the outer-island machiya and timber wharf candidate and offline plates."""

import argparse
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
MODULE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(MODULE / "tools"))
from structure_nbt import Template
from city_street import Models, Scene, label


OUTPUT = MODULE / "src/main/resources/data/beatjap_world/structure/end/island_wharf.nbt"
DETAILS = MODULE.parent / "_preview/art-end-wharf"
CLIENT = MODULE.parents[2] / "_gradle-astra/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
SIZE = (21, 12, 19)
# Inclusive z and x ranges. Only the last five rows of the deck can cross the lip.
FOOTING = ((0, 0, 11, 13), (1, 9, 1, 19), (10, 10, 1, 18),
           (11, 11, 1, 17), (12, 12, 7, 16), (13, 13, 10, 14))
OVERHANG = (14, 18, 10, 14)
PLASTER = "smooth_quartz"
FRAME = "stripped_dark_oak_log"
TILE = "deepslate_tiles"


class Wharf(Template):
    def put(self, x, y, z, block, **props):
        self.block((x, y, z), "minecraft:" + block, properties=props)

    def slab(self, x, y, z, material="deepslate_tile", half="bottom"):
        self.put(x, y, z, material + "_slab", type=half, waterlogged="false")

    def screen(self, x, y, z, facing, wood="spruce"):
        self.put(x, y, z, wood + "_trapdoor", facing=facing, half="bottom",
                 open="true", powered="false", waterlogged="false")

    def lamp(self, x, y, z, hanging=True):
        self.put(x, y, z, "lantern", hanging="true" if hanging else "false",
                 waterlogged="false")

    def rail(self, x, y, z, sides):
        self.put(x, y, z, "dark_oak_fence", waterlogged="false",
                 **{d: "true" if d[0] in sides else "false"
                    for d in ("north", "east", "south", "west")})

    def paving(self):
        for z0, z1, x0, x1 in (*FOOTING, OVERHANG):
            for z in range(z0, z1 + 1):
                for x in range(x0, x1 + 1):
                    floor = "end_stone_bricks"
                    if (x <= 9 and 2 <= z <= 10) or (x >= 15 and 2 <= z <= 8):
                        floor = "spruce_planks"
                    if 11 <= x <= 13 or (x in (9, 10) and 5 <= z <= 7):
                        floor = "stone_bricks" if x == 12 or z in (0, 6, 11) else "andesite"
                    if x in (10, 14) and 1 <= z <= 11 and floor == "end_stone_bricks":
                        floor = "polished_andesite"
                    self.put(x, 0, z, floor)
                    for y in range(1, SIZE[1]):
                        self.put(x, y, z, "air")

    def gable(self, center, radius, back, eave):
        # Straight 1:2 pitch, a solid tile course below each exposed half slab.
        for z in range(1, back + 2):
            for x in range(center - radius, center + radius + 1):
                rise = radius - abs(x - center)
                y = eave + rise // 2
                if rise == 0:
                    self.slab(x, y, z)
                    continue
                if z in (2, back):
                    for level in range(eave, y):
                        self.put(x, level, z, PLASTER)
                if rise % 2:
                    self.put(x, y, z, TILE)
                else:
                    self.slab(x, y, z)
                    self.put(x, y - 1, z, TILE)
            ridge = eave + radius // 2 + 1
            self.put(center, ridge - 2, z, FRAME, axis="z")
            if z in (1, back + 1):
                self.put(center, ridge, z, "chiseled_deepslate")
                if radius == 5:
                    self.slab(center, ridge + 1, z, "polished_deepslate")
            else:
                self.slab(center, ridge, z, "polished_deepslate")

    def warehouse(self):
        # Two timber bents, a high plaster band and a lower canopy over the sliding doors.
        for z in range(2, 11):
            for x in (1, 9):
                for y in range(1, 6):
                    if z in (2, 4, 8, 10):
                        self.put(x, y, z, FRAME, axis="y")
                    elif y == 4:
                        self.put(x, y, z, FRAME, axis="z")
                    elif x == 1 or z not in (5, 6, 7) or y == 5:
                        self.put(x, y, z, "dark_oak_planks" if y == 1 else PLASTER)
            self.put(5, 6, z, FRAME, axis="z")
            if z in (4, 8):
                for x in range(1, 10):
                    self.put(x, 5, z, FRAME, axis="x")
                self.put(5, 4, z, "iron_chain", axis="y", waterlogged="false")
                self.lamp(5, 3, z)
        for z in (5, 6, 7):
            self.screen(1, 2, z, "east", "acacia")
        for z in (2, 10):
            out = 1 if z == 2 else 11
            facing = "south" if z == 2 else "north"
            for x in range(1, 10):
                for y in range(1, 6):
                    if y == 4:
                        self.put(x, y, z, FRAME, axis="x")
                    elif x in (1, 3, 7, 9):
                        self.put(x, y, z, FRAME, axis="y")
                    elif y == 2 and 4 <= x <= 6:
                        self.screen(x, y, z, facing, "acacia")
                    else:
                        self.put(x, y, z, "dark_oak_planks" if y == 1 else PLASTER)
                self.slab(x, 3, out)
                if x in (1, 3, 7, 9):
                    self.slab(x, 2, out, "dark_oak", "top")
            for x in (2, 8):
                self.lamp(x, 2, out)
            for x in (4, 5, 6):
                self.slab(x, 1, out, "spruce", "top")
        self.gable(5, 5, 10, 6)
        for z in (2, 10):
            for x in (4, 5, 6):
                self.screen(x, 6, z, "south" if z == 2 else "north", "dark_oak")
        for z in range(2, 11):
            self.slab(10, 4, z)
            if z in (4, 8):
                for y in range(1, 4):
                    self.screen(10, y, z, "east")
            if z in (3, 9):
                self.lamp(10, 3, z)
        for z in (5, 6, 7):
            self.put(9, 4, z, "blue_wool")
        self.stores()

    def stores(self):
        # Keep the whole middle bay open. The bales and cases are ordinary solid blocks.
        for z in (3, 9):
            for x in range(2, 9):
                self.slab(x, 3, z, "spruce")
                if x in (2, 6, 8):
                    for y in (1, 2):
                        self.put(x, y, z, FRAME, axis="y")
        for x, y, z in ((3, 1, 3), (4, 1, 3), (4, 2, 3), (5, 1, 3), (4, 1, 4),
                        (2, 1, 8), (3, 1, 8), (3, 2, 8), (7, 1, 9)):
            self.put(x, y, z, "hay_block", axis="x" if z == 3 else "y")
        for x, y, z, block in ((3, 1, 9, "dried_kelp_block"), (4, 1, 9, "dried_kelp_block"),
                               (4, 2, 9, "dried_kelp_block"), (4, 1, 8, "dried_kelp_block"),
                               (7, 1, 3, "blue_wool"), (7, 2, 3, "white_wool"),
                               (7, 1, 4, "blue_wool"), (5, 1, 9, "white_wool")):
            self.put(x, y, z, block)
        for x, y, z in ((5, 1, 4), (6, 1, 8), (7, 1, 8), (7, 2, 8)):
            self.put(x, y, z, "stripped_spruce_log", axis="y")
        self.screen(6, 1, 4, "east")
        self.screen(5, 1, 8, "west")
        for y in (1, 2):
            self.screen(8, y, 8, "east")

    def machiya(self):
        for z in range(2, 9):
            for x in (15, 19):
                for y in range(1, 4):
                    if z in (2, 6, 8):
                        self.put(x, y, z, FRAME, axis="y")
                    elif y == 3:
                        self.put(x, y, z, FRAME, axis="z")
                    elif x == 15 and z in (4, 5):
                        continue
                    elif y == 2 and z in (3, 7):
                        self.screen(x, y, z, "east" if x == 15 else "west", "birch")
                    else:
                        self.put(x, y, z, PLASTER if y == 2 else "spruce_planks")
            self.slab(14, 3, z, "dark_oak", "top")
        for z in (2, 8):
            for x in (16, 17, 18):
                self.put(x, 1, z, "spruce_planks")
                self.screen(x, 2, z, "south" if z == 2 else "north", "birch")
                self.put(x, 3, z, FRAME, axis="x")
        self.gable(17, 3, 8, 4)
        for z in (4, 5):
            self.put(14, 3, z, "red_terracotta")
        for z in (3, 7):
            self.lamp(14, 2, z)
        for z in range(3, 8):
            self.slab(18, 1, z, "spruce", "top")
        self.put(18, 2, 6, "potted_bamboo")
        self.lamp(17, 3, 5)
        for x in (16, 17, 18):
            self.slab(x, 1, 9, "spruce")
        self.put(15, 1, 9, "stripped_spruce_log", axis="y")
        self.put(15, 2, 9, "potted_bamboo")
        for z in (1, 9):
            for x in (15, 19):
                self.slab(x, 3, z, "dark_oak", "top")
            self.lamp(18, 3, z)

    def pier(self):
        for z in range(12, 19):
            for x in range(10, 15):
                if x in (10, 14):
                    self.put(x, 0, z, "spruce_log", axis="y" if z in (12, 15, 18) else "z")
                elif z in (12, 15, 18):
                    self.put(x, 0, z, "stripped_spruce_log", axis="x")
                else:
                    self.put(x, 0, z, "spruce_planks")
        # Wrap both railings across the end and turn outward onto the stone apron.
        rails = {(x, 12) for x in (7, 8, 9, 15, 16)}
        rails.update((x, z) for x in (10, 14) for z in range(12, 19))
        rails.update((x, 18) for x in range(11, 14))
        for x, z in sorted(rails):
            self.rail(x, 1, z, "".join(d for d, dx, dz in
                      (("n", 0, -1), ("s", 0, 1), ("w", -1, 0), ("e", 1, 0))
                      if (x + dx, z + dz) in rails))
        for x in (10, 14):
            for z in (12, 18):
                self.lamp(x, 2, z, False)


def island_wharf():
    site = Wharf(SIZE)
    site.paving()
    site.warehouse()
    site.machiya()
    site.pier()
    return site


# Shift the preview only, leaving room below y=0 for the exposed end-stone cliff.
OFFSET = (6, 5, 6)
VIEWS = {
    "island": ("外岛远望", (31, 13.5, 38), (12, 2.45, 7), 51),
    "north": ("陆侧入巷", (12.4, 2.62, -4.5), (11.7, 3.4, 6), 92),
    "court": ("院中看仓门", (14.45, 2.62, 6.8), (8, 2.93, 6.42), 101),
    "store": ("仓内货架", (9.5, 2.62, 6.75), (3.5, 2.35, 6.1), 93),
    "return": ("桥上回望", (12.5, 2.62, 17.77), (11.65, 3.5, 6), 94),
}


class IslandScene(Scene):
    def light(self, world, normal, rgb, cut):
        light = super().light(world, normal, rgb, cut)
        # Cool reflected light on the cliff, fading towards its underside.
        ground = world[:, 1] < OFFSET[1] + 1.01
        height = world[ground, 1:2] / (OFFSET[1] + 1)
        light[ground] = light[ground] * ((.47, .47, .62) + height * (.38, .36, .31))
        return light


def shore(site, models):
    field = Template((32, 17, 32))
    # Irregular contour, with the tongue of land under the two bridge sills.
    edge = (5, 8, 9, 10, 11, 12, 12, 13, 13, 12, 12, 12, 13, 13, 13,
            13, 13, 13, 13, 13, 13, 12, 12, 12, 11, 10, 10, 8, 7, 5, 2, 1)
    for i, lip in enumerate(edge):
        for j in range(lip + 7):
            dist = min(i, 31 - i, lip + 6 - j, j)
            top = 5 - max(0, i - 27) // 2 - max(0, 4 - i) // 2
            for y in range(max(0, 4 - dist - (5 - top)), top + 1):
                field.block((i, y, j), "minecraft:end_stone")
    for (x, y, z), entry in site._blocks.items():
        field._blocks[x + OFFSET[0], y + OFFSET[1], z + OFFSET[2]] = entry
    return IslandScene(field, models)


def picture(scene, view, size):
    _, eye, aim, fov = VIEWS[view]
    image = scene.render(size, np.add(eye, OFFSET), np.add(aim, OFFSET), fov=fov)
    # Replace only the shared street renderer's sky, keeping its depth and lamp lighting.
    pixels = np.array(image)
    sky = np.linspace((134, 189, 218), (244, 241, 218), image.height).astype("uint8")
    void = np.linspace((26, 19, 43), (76, 57, 88), image.height).astype("uint8")
    y, x = np.nonzero((pixels == sky[:, None]).all(axis=2))
    pixels[y, x] = void[y]
    return Image.fromarray(pixels)


PAPER = "#f6f2e9"
INK = "#27243a"
MUTED = "#655f70"
SEAL = "#aa4530"
BASE = "#64f4d1"
BRIDGE = "#ff9367"
ROUTE = "#ffdf74"


def plan(scene):
    # One block of margin around the 21 by 19 section. North is up.
    k = 72
    eye = np.add((10.5, 25, 9.5), OFFSET)
    raw = scene.render((23*k, 21*k), eye, eye - (0, 1, 0), span=23, cut=OFFSET[1] + 2.75)
    pixels = np.array(raw)
    pixels[(pixels == (244, 239, 227)).all(axis=2)] = (42, 35, 60)
    image = Image.fromarray(pixels)
    d = ImageDraw.Draw(image, "RGBA")

    def point(x, z):
        return round((x + 1) * k), round((z + 1) * k)

    def stroke(points, color, width):
        coords = [point(x, z) for x, z in points]
        d.line(coords, fill=INK, width=width + 6, joint="curve")
        d.line(coords, fill=color, width=width, joint="curve")

    def outline(rows, color):
        left, right = [], []
        for z0, z1, x0, x1 in rows:
            left.extend(((x0, z0), (x0, z1 + 1)))
            right.extend(((x1 + 1, z0), (x1 + 1, z1 + 1)))
        stroke(left + right[::-1] + left[:1], color, 9)

    for x, last in ((0, 11), (20, 9)):
        for z in range(1, last + 1):
            d.line((point(x, z + 1), point(x + 1, z)), fill=INK + "90", width=6)
    outline(FOOTING, BASE)
    outline((OVERHANG,), BRIDGE)
    for x in (0, 5, 10, 15, 20):
        label(d, *point(x + .5, -.52), str(x), 32, INK, True, "mm")
    for z in (0, 5, 10, 15, 18):
        label(d, *point(-.5, z + .5), str(z), 32, INK if z < 14 else PAPER, True, "mm")

    stroke([(12.5, 17.5), (12.5, .5)], ROUTE, 13)
    for z in (2.5, 9, 15.5):
        stroke([(12.08, z + .5), (12.5, z), (12.92, z + .5)], ROUTE, 13)
    stroke([(12.5, 6.5), (6.5, 6.5)], PAPER, 9)
    stroke([(7, 6.1), (6.5, 6.5), (7, 6.9)], PAPER, 9)
    for z, letter in ((.5, "A"), (17.5, "C")):
        x0, y0 = point(12.5, z)
        d.ellipse((x0 - 34, y0 - 34, x0 + 34, y0 + 34), fill=ROUTE, outline=INK, width=5)
        label(d, x0, y0, letter, 40, INK, True, "mm")
    for x, z, title in ((8.1, .1, "北   ↑   陆侧"), (4.1, 6.5, "B   仓库"), (17.5, 5.5, "町屋")):
        d.rounded_rectangle((point(x - 1.8, z - .52), point(x + 1.8, z + .52)), 10, INK + "e6")
        label(d, *point(x, z), title, 42, PAPER, True, "mm")

    for z, color, title in ((15.1, BASE, "下方须有支撑"), (16.35, BRIDGE, "允许悬挑  5 格"),
                            (17.6, ROUTE, "C → A   返程"), (18.85, PAPER, "入仓支路")):
        d.line((point(.65, z), point(1.75, z)), color, 12)
        label(d, *point(2.2, z), title, 43, color, True)
    label(d, *point(16, 15.3), "南  /  虚空", 46, PAPER, True)
    label(d, *point(16, 16.6), "斜线为挑檐", 39, PAPER)
    label(d, *point(16, 17.6), "檐下留原地形", 39, PAPER)
    return image


def detail(name, title, image):
    page = Image.new("RGB", (image.width, image.height + 108), PAPER)
    d = ImageDraw.Draw(page)
    label(d, 34, 52, title, 44, INK, True)
    label(d, image.width - 34, 52, "末地外岛    /    离线预览", 31, SEAL, True, "rm")
    page.paste(image, (0, 108))
    page.save(DETAILS / (name + ".png"))


def overview(images):
    page = Image.new("RGB", (2304, 1440), PAPER)
    d = ImageDraw.Draw(page)
    d.rectangle((48, 39, 58, 99), fill=SEAL)
    label(d, 82, 65, "末地外岛   /   町屋仓栈与木栈桥", 55, INK, True)
    label(d, 2256, 64, "第 38 批      ·      港镇候选      /      离线预览", 32, SEAL, True, "rm")
    d.line((48, 133, 2256, 133), "#c8c1b6", 2)

    def panel(x, y, name, size, title, note):
        page.paste(images[name].resize(size, Image.Resampling.LANCZOS), (x, y))
        label(d, x, y + size[1] + 35, title, 30, INK, True)
        label(d, x + size[0], y + size[1] + 35, note, 23, MUTED, False, "rm")

    panel(48, 162, "island", (1344, 756), "外岛远望", "21 × 12 × 19 格    /    末地石岛岸仅用于示意")
    panel(1428, 162, "plan", (828, 756), "支撑与返程", "地坪 y=0    /    北口锚点 A (12, 1, 0)")
    for i, (name, note) in enumerate((("north", "北口向南"), ("court", "门洞宽 3 格"),
                                     ("store", "中间留出通道"), ("return", "直行回北口"))):
        panel(48 + i * 560, 1000, name, (528, 297), VIEWS[name][0], note)
    d.line((48, 1369, 2256, 1369), "#c8c1b6", 2)
    label(d, 48, 1400, "beatjap_world:end/island_wharf", 23, MUTED)
    label(d, 2256, 1400, "原版 26.3 方块与材质    /    示意光照    /    未接入自然生成", 23, MUTED, False, "rm")
    page.save(DETAILS.with_suffix(".png"))


def interface(site):
    supported = sum((z1 - z0 + 1) * (x1 - x0 + 1) for z0, z1, x0, x1 in FOOTING)
    rows = "\n".join(f"| {a}–{b} | {lo}–{hi} |" if a != b else f"| {a} | {lo}–{hi} |"
                     for a, b, lo, hi in FOOTING)
    size = " × ".join(map(str, site.size))
    notes = f"""# 末地外岛 · 町屋仓栈与木栈桥

离线预览，候选模板 `beatjap_world:end/island_wharf`。尺寸 {size} 格（X、Y、Z）。
原点为包围盒西北下角。+X 向东、+Y 向上、+Z 向南，区间均含两端。
北接岛内，南临虚空。地坪方块 y=0，脚底 y=1。最高处为西仓脊端半砖，顶面 y=10.5。

## 落位接口

选干燥平坦、北侧有连续步行空间的外岛岸段。北口锚点 A 是脚部格 (12, 1, 0)，
对应地坪块 (12, 0, 0)。未旋转时，将目标路面方块坐标减去 (12, 0, 0) 得到模板原点。
若旋转，入口、支撑范围和悬挑方向随结构一起旋转。图上标记均不写入结构。

青线内共 {supported} 格，要求 y=−1 有连续实地支撑。北侧 x=11–13、z=−1 应与入口齐平，
并向岛内延续。若仓房、院坪或桥根下有断崖、洞口或液面，另选位置。

| z（北至南） | 必须支撑的 x |
| --- | --- |
{rows}

- 橙线内 x=10–14、z=14–18 是唯一可向虚空悬挑的桥面。桥根 z=12–13 压在岸上。
- 斜线为仅在高处伸出的瓦檐。西仓 x=0、z=1–11 在 y=6 挑出，东屋 x=20、z=1–9 在 y=4 挑出。
  这两带保留地表，选址时应给屋檐留空。
- 青线和橙线内写入地坪及 y=1–11 的建筑或空气。外侧除了两带挑檐均不写方块。
  预览中的末地石岛岸、虚空底色和灯光效果不写入 NBT。

## 通行与净空

- 从 A 沿 x=11–13 向南，经石院上桥，走到 C (12, 1, 17) 停步。
  由 C 朝北沿黄色箭头原路返回。z=0–17 全程同高，净宽 3 格，y=1–11 留空。
  两侧护栏在 x=10、14，z=12–18。z=18 横栏封住尽头。
- 在 (12, 1, 6) 朝西转入仓库 B，门洞 x=9、z=5–7，宽 3 格、高 3 格。
  x=2–10、z=5–7 的 y=1–3 无障碍，货垛和架子分列两侧。从同一门洞回院。
- 东侧町屋从 x=15、z=4–5 进入。门前至室内 x=14–17、z=4–5，净高至少 2 格。
  模板无实体、容器、战利品、拼图连接或事件，未接入自然生成，未做实机落位或返程测试。

## 复现

在工作树根目录运行（Python 3.10、Pillow、NumPy）。

```powershell
python -I beatjap-world/tools/end_wharf.py
python -I beatjap-world/tools/end_wharf.py --no-preview
```

首条命令输出 NBT、总览及本目录细节，第二条只重写 NBT。
预览从写入 NBT 的同一份 Template 读取方块，用指定 26.3 客户端 JAR 的原版模型及材质离线渲染。
island 为东南远景。north、court、store、return 均为 y=2.62 的步行视角，
依次展示北口、仓门、室内和桥上回望。plan 为上北下南的水平剖视，显示至 y=2 层，保留护栏与通道。
"""
    (DETAILS / "接口说明.md").write_text(notes, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--client-jar", type=Path, default=CLIENT)
    args = parser.parse_args()
    site = island_wharf()
    site.write(OUTPUT)
    if not args.preview:
        return

    DETAILS.mkdir(parents=True, exist_ok=True)
    interface(site)
    images = {}
    with ZipFile(args.client_jar) as archive:
        scene = shore(site, Models(archive))
        for name, (title, *_) in VIEWS.items():
            size = (2688, 1512) if name == "island" else (1920, 1080)
            images[name] = picture(scene, name, size)
            detail(name, title, images[name])
        images["plan"] = plan(scene)
        detail("plan", "俯视剖面   /   支撑范围与返程", images["plan"])
    overview(images)


if __name__ == "__main__":
    main()
