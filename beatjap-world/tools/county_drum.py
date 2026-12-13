"""North-gate drum pavilion and offline views of its county street corner."""

import argparse
from pathlib import Path
import sys
from zipfile import ZipFile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from arsenal_structures import DIRECTIONS, lattice
from county import county_house, county_walls, plot
from county_shops import lamp, slab
from generate_templates import OUTPUT
from humor_v3_structures import Structure
from city_street import CLIENT, INK, MUTED, PAPER, RED, TEAL, Scene, fit, label
from county_approach import CountyModels
from PIL import Image, ImageDraw
import numpy as np


PLATES = Path(__file__).resolve().parents[2] / "_preview/art-county-drum"


def drum(b):
    # Dark trestles below the axle, a red shell between two pale drumheads.
    b.box((4, 1, 4), (6, 1, 4), "stripped_dark_oak_log", axis="x")
    for x in (3, 7):
        b.box((x, 1, 4), (x, 2, 5), "stripped_dark_oak_log", axis="y")
        b.stair(x, 1, 3, "dark_oak_stairs", "south")
        b.stair(x, 1, 6, "dark_oak_stairs", "north")
        b.put(x, 3, 4, "stripped_spruce_log", axis="x")
        b.put(x, 3, 5, "red_wool")
        slab(b, x, 4, 5, "mangrove")
    for z in (3, 4, 5, 6):
        skin = z in (3, 6)
        edge = "smooth_sandstone" if skin else "mangrove"
        b.box((4, 2, z), (6, 4, z), "smooth_sandstone" if skin else "red_wool")
        for x, inward in ((4, "east"), (6, "west")):
            b.stair(x, 2, z, edge + "_stairs", inward, half="top")
            b.stair(x, 4, z, edge + "_stairs", inward)
        if skin:
            b.put(5, 3, z, "bone_block", axis="z")
            for x, face in ((3, "west"), (7, "east")):
                b.put(x, 3, z, "mangrove_trapdoor", facing=face, half="bottom",
                      open="true", powered="false", waterlogged="false")
            b.put(5, 1, z, "mangrove_trapdoor", facing="south", half="top",
                  open="false", powered="false", waterlogged="false")
    b.put(5, 5, 6, "mangrove_trapdoor", facing="south", half="bottom",
          open="false", powered="false", waterlogged="false")


def roof(b):
    # Recess the upper storey and keep a light well over the drum.
    for x in range(11):
        for z in range(11):
            radius = max(abs(x - 5), abs(z - 5))
            if radius == 5 and min(abs(x - 5), abs(z - 5)) != 4:
                corner = x in (0, 10) and z in (0, 10)
                slab(b, x, 5, z, "deepslate_tile", "top" if corner else "bottom")
            elif radius >= 3:
                b.put(x, 5, z, "deepslate_tiles")
            elif radius == 2:
                b.put(x, 5, z, "stripped_dark_oak_log", axis="x" if z in (3, 7) else "z")
            if radius == 3:
                slab(b, x, 7, z, "deepslate_tile")
            elif radius <= 2:
                b.put(x, 7, z, "deepslate_tiles")
    b.box((2, 7, 5), (8, 7, 5), "polished_deepslate")
    for i in (3, 7):
        for j in (3, 7):
            b.put(i, 6, j, "stripped_mangrove_log", axis="y")
        for j in (4, 5, 6):
            lattice(b, i, 6, j, "dark_oak", "north", "south")
            lattice(b, j, 6, i, "dark_oak", "west", "east")


def drum_tower():
    b = plot("drum_tower")
    # Open the three street-facing edges, retaining the plot's receiver.
    for x in (0, 10):
        b.box((x, 1, 0), (x, 1, 10), "air")
    for x, end in ((0, 3), (7, 10)):
        b.box((x, 1, 10), (end, 3, 10), "air")
    b.box((0, 0, 0), (10, 0, 10), "stone_bricks")
    b.box((1, 0, 1), (9, 0, 9), "polished_andesite")
    b.box((2, 0, 2), (8, 0, 7), "spruce_planks")
    b.box((3, 0, 3), (7, 0, 5), "dark_oak_planks")
    b.box((4, 0, 8), (6, 0, 10), "stone_bricks")
    for x in (1, 9):
        for z in (1, 7):
            b.put(x, 1, z, "polished_tuff")
            b.box((x, 2, z), (x, 3, z), "stripped_mangrove_log", axis="y")
        b.box((x, 4, 0), (x, 4, 8), "stripped_dark_oak_log", axis="z")
        for z, facing in ((2, "north"), (6, "south")):
            b.stair(x, 3, z, "spruce_stairs", facing, half="top")
    b.box((0, 4, 1), (10, 4, 1), "stripped_spruce_log", axis="x")
    b.box((3, 1, 1), (7, 1, 1), "stripped_spruce_log", axis="x")
    for x in range(3, 8):
        lattice(b, x, 2, 1, "dark_oak", "east", "west")
    for x, end, face in ((2, 0, "west"), (8, 10, "east")):
        b.box((x, 1, 1), (x, 3, 1), "stripped_dark_oak_log", axis="y")
        b.box((min(x, end), 4, 7), (max(x, end), 4, 7), "stripped_spruce_log", axis="x")
        b.stair(x, 3, 7, "mangrove_stairs", face, half="top")
        b.put(x, 4, 0, "stripped_dark_oak_log", axis="z")
        lamp(b, x, 3, 0)
        lamp(b, x, 4, 6)
        lamp(b, x, 4, 8)
    roof(b)
    drum(b)
    return b


def place(scene, child, x0, z0, turns):
    """Rotate a square plot clockwise, then place by its bounding box."""
    sides = {d: DIRECTIONS[(i + turns) % 4] for i, d in enumerate(DIRECTIONS)}
    axes = {"x": "z", "z": "x"} if turns % 2 else {}
    for (x, y, z), ((block, props), _) in child._blocks.items():
        for _ in range(turns):
            x, z = 10 - z, x
        state = {sides.get(k, k): sides.get(v, axes.get(v, v)) for k, v in props}
        scene.block((x0 + x, y, z0 + z), block, properties=state)


def corner(tower):
    # The 32-block lighting window covers county x=21..52, z=0..31.
    scene = Structure((32, 8, 32))
    for (x, y, z), state in county_walls()._blocks.items():
        if 21 <= x <= 52 and z < 32:
            if state[0][0] == "minecraft:grass_block":
                scene.put(x - 21, y, z, "grass_block", snowy="false")
            else:
                scene._blocks[x - 21, y, z] = state
    place(scene, tower, 12, 4, 3)
    place(scene, county_house(), 12, 18, 3)
    return scene


class Dusk(Scene):
    """Approximate lantern pools at dusk from the actual light positions."""
    def light(self, world, normal, rgb, cut):
        warm = np.zeros(len(world))
        for lamp_pos in self.lamps:
            delta = world - lamp_pos
            r2 = np.einsum("ij,ij->i", delta, delta)
            warm += (1 - r2 / 31).clip(min=0) ** 3 * (.55 + .45 * (normal * delta).sum(1).clip(0, 1))
        glow = warm[:, None].clip(0, 1.5)
        ambient = (.3 + .07 * normal[:, 1:2]) * (.72, .93, 1.42)
        return (rgb * (ambient + glow * (1.1, .64, .24)) + glow ** 3 * (22, 9, 2)).clip(0, 255)

    def view(self, size):
        view = self.render(size, (29.4, 2.62, 7.8), (17.5, 4.2, 9.5), fov=74)
        pixels = np.array(view)
        # Match only the background rows of Scene's default daylight sky.
        sky = np.linspace((134, 189, 218), (244, 241, 218), size[1]).astype("uint8")
        y, x = np.nonzero(np.all(pixels == sky[:, None], axis=2))
        pixels[y, x] = np.linspace((22, 36, 70), (83, 99, 133), size[1])[y]
        return Image.fromarray(pixels)


def plan(scene):
    # Twenty by eighteen whole blocks, starting on the wall at county (32,0,0).
    unit = 72
    w, h = 20 * unit, 18 * unit
    image = scene.render((w, h), (21, 24, 9), (21, 0, 9), span=20, cut=2.99)
    d = ImageDraw.Draw(image, "RGBA")
    for x in range(0, w, unit):
        d.line((x, 0, x, h), (255, 255, 255, 65), 2)
    for z in range(0, h, unit):
        d.line((0, z, w, z), (255, 255, 255, 65), 2)
    d.rectangle((unit, 4 * unit, 12 * unit - 1, 15 * unit - 1), outline="#64efce", width=9)
    for x in (14, 18):
        d.line((x * unit, 0, x * unit, h), "#ffe9a9", 6)
    for z in (15, 18):
        d.line((0, min(h - 3, z * unit), 12 * unit, min(h - 3, z * unit)), "#ffe9a9", 6)

    def point(x, z):
        return (x - 31.5) * unit, (z + .5) * unit

    for route in (((47, 0), (47, 9), (40, 9)), ((41, 6), (41, 12)),
                  ((41, 6), (35, 6), (35, 12), (41, 12))):
        pts = [point(*p) for p in route]
        d.line(pts, "#153a37", 22)
        d.line(pts, "#87f9db", 12)
    for x, z, key in ((44, 9, "A"), (43, 9, "B")):
        u, v = point(x, z)
        d.ellipse((u - 31, v - 31, u + 31, v + 31), RED, "white", 4)
        label(d, u, v, key, 40, "white", True, "mm")
    for x, z, name in ((47.5, 1, "北门"), (47.5, 14, "主街  4"), (38, 16, "支巷  3")):
        u, v = point(x, z)
        d.rectangle((u - 115, v - 37, u + 115, v + 37), "#183735e8")
        label(d, u, v, name, 43, "white", True, "mm")
    return image


VIEWS = (
    ("gate", "北门入城", "进门向右看，鼓面从街灯与朱柱之间露出。"),
    ("front", "街角望楼", "正中抬梁，檐下三格宽的石砖路直通鼓前。"),
    ("roof", "重檐与支巷", "朝西北俯看，挑檐止于南侧巷口。"),
    ("inside", "步入鼓楼", "木架托起双面鼓，两侧各留一条回廊。"),
    ("dusk", "入夜点灯", "檐下与鼓侧共六盏灯笼，暖光为离线模拟。"),
    ("plan", "北门拼接", "上北下南，隐藏 y ≥ 3。绿线为步行路线。"),
)


def previews(tower, client):
    field = corner(tower)
    size = (1800, 1080)
    with ZipFile(client) as archive:
        models = CountyModels(archive)
        scene = Scene(field, models)
        images = (
            scene.render(size, (28.2, 2.62, 1.2), (19, 4.1, 9.5), fov=87),
            scene.render(size, (30, 2.62, 12.6), (18, 4.35, 9.5), fov=74),
            scene.render(size, (36, 12, 25), (17.5, 3.65, 9.5), span=19.5),
            scene.render(size, (22.65, 2.62, 8.65), (17.5, 3.35, 9.5), fov=97),
            Dusk(field, models).view(size),
            plan(scene),
        )
    PLATES.mkdir(parents=True, exist_ok=True)
    page = Image.new("RGB", (2576, 1520), PAPER)
    d = ImageDraw.Draw(page)
    d.rectangle((56, 40, 68, 108), RED)
    label(d, 94, 71, "北门内街的鼓楼", 56, INK, True)
    label(d, 555, 82, "县城十字街    /    普通城与联动城共用", 29, MUTED)
    label(d, 2520, 53, "第 40 批    ·    离线预览", 29, RED, True, "rm")
    label(d, 2520, 97, "Minecraft 26.3    /    11 × 8 × 11 格", 25, INK, True, "rm")
    for y in (136, 763, 1390):
        d.line((56, y, 2520, y), "#c9c4b6", 2)
    for i, ((key, title, caption), image) in enumerate(zip(VIEWS, images)):
        x, y = 56 + i % 3 * 832, 179 + i // 3 * 627
        label(d, x, y, f"{i+1:02}", 26, RED, True)
        label(d, x + 54, y, title, 32, INK, True)
        label(d, x, y + 45, caption, 23, MUTED)
        if key == "plan":
            page.paste(fit(image, (540, 486)), (x, y + 79))
            for j, (name, datum) in enumerate((
                ("A   城郭向西", "(44, 1, 9)"), ("B   鼓楼向东", "(43, 1, 9)"),
                ("宅地范围", "x  33…43"), ("", "z    4…14"))):
                top = y + 123 + j * 130
                if name:
                    label(d, x + 573, top, name, 25, RED if j < 2 else TEAL, True)
                label(d, x + 573, top + (43 if name else -45), datum, 25)
        else:
            page.paste(fit(image, (800, 480)), (x, y + 79))
        plate = Image.new("RGB", (image.width, image.height + 108), PAPER)
        plate.paste(image, (0, 108))
        pen = ImageDraw.Draw(plate)
        label(pen, 32, 52, title, 38, INK, True)
        label(pen, 238, 54, caption, 25, MUTED)
        label(pen, image.width - 32, 54, "北门鼓楼   /   离线预览", 24, RED, True, "rm")
        plate.save(PLATES / f"{key}.png")
    label(d, 56, 1438, "普通城    16 处宅地  ·  1 座鼓楼  ·  4 座花园", 26, TEAL, True)
    label(d, 888, 1438, "联动城    16 处宅地  ·  1 座鼓楼  ·  3 座花园  ·  1 座修械所", 26, TEAL, True)
    label(d, 2520, 1438, "四向接口及净空已离线核对", 25, INK, True, "rm")
    label(d, 56, 1483, "地坪 y=0，最高方块 y=7。两城均只替换北门西侧花园，保留四门及其他拼图口。", 23, MUTED)
    label(d, 2520, 1483, "重生命令见分图目录《接口说明》    /    未实机拍摄", 23, MUTED, False, "rm")
    page.save(PLATES.with_suffix(".png"))


def notes():
    (PLATES / "接口说明.md").write_text(r"""# 北门内街鼓楼 · 第 40 批

六幅图均为 **离线预览**。鼓楼沿用写入 NBT 的同一份方块数据，周边取城郭和南邻住宅，
仅渲染城郭 x=21…52、z=0…31 的局部窗口。无地形、远景和实体，日照与灯光为示意。
gate、front、inside、dusk 的视点高出地面 1.62 格。roof 从东南俯看，plan 为水平切面。

## 拼接与通行

- 宅地由 county.plot 生成，11×8×11。y=0 整层铺实，最高方块 y=7。
  唯一接收端 (5,1,10) 朝 south_up，name 为 `beatjap_world:county/drum_tower`。
  两端 joint 均为 aligned，final_state 均为 minecraft:air。子件无下游连接和实体。
- 父端 A (44,1,9) 朝 west_up，池为 `beatjap_world:county/houses`。
  子件逆时针转 90°，局部 (x,y,z) 落在城郭 (33+z,y,14−x)，B (43,1,9) 朝东。
  鼓面中心 (5,3,6) 落在 (39,3,9)。父子同高，门廊没有门槛。
- plan.png 每格 72 像素，左上角 (32,0,0)，右下角地坪 (51,0,17)。
  绿框内 x=33…43、z=4…14。北墙 z=0，两盏街灯 (44,2)、(44,14) 均在框外。
  南侧 z=15…17 为三格支巷，x=46…49 为四格主街，南邻住宅从 z=18 开始。
- 从 (47,0) 沿主街走到 (47,9)，向西经 A、B 至 (40,9) 鼓前。
  正门三格宽通道至少留四格完整净空。回廊沿 x=35、41 及 z=6、12 围成一圈，
  (40,6)、(40,12) 两处梁托下有两格完整净空，其余回廊至少三格。绿线路径全程同高。
  鼓面以平滑砂岩和骨块表现，红树木活板门作鼓箍，可按原版规则开合。没有鼓声逻辑。

## 本批离线核对

两份父件各与集成基线 0f382655 比较，解压后仅 (44,1,9) 的 target 从 county/garden
改为 county/drum_tower。共用池以权重 1 追加 rigid 子件，旧花园仍按原名匹配。
原四门、街道、店铺和其他 15 个宅地口不变，未改床、工位或居民。

| 城郭 | 宅地 | 鼓楼 | 花园 | (44,1,58) |
| --- | ---: | ---: | ---: | --- |
| 普通 | 16 | 1 | 4 | 花园 |
| 联动 | 16 | 1 | 3 | 修械所 |

按 96×96 外框顺时针旋转，以下为两城共用的 (x,z) 坐标，接口均在 y=1。

| 旋转 | 父端 A | 子端 B | 鼓楼 x | 鼓楼 z |
| --- | --- | --- | --- | --- |
| 0° | (44,9) 西 | (43,9) 东 | 33…43 | 4…14 |
| 90° | (86,44) 北 | (86,43) 南 | 81…91 | 33…43 |
| 180° | (51,86) 东 | (52,86) 西 | 52…62 | 81…91 |
| 270° | (9,51) 南 | (9,52) 北 | 4…14 | 52…62 |

以上为模板与方块核对。实际生成、成品读取和游戏内亮度由负责人在集成版验证。

## 重生

在工作树根目录执行，使用 Python 3.10、Pillow、NumPy。默认从指定的 _gradle-astra 缓存只读 26.3 客户端。

```powershell
python -I beatjap-world/tools/county_drum.py
```

可用 `--client-jar <路径>` 指定客户端，或用 `--no-preview` 只写鼓楼 NBT。
如需重生两个城郭，下列命令将原脚本的输出重定向到临时目录，只取回两个父件。

```powershell
@'
from pathlib import Path
import sys, tempfile, shutil
sys.path.insert(0, "beatjap-world/tools")
import generate_templates, arsenal_structures
for module, filename in ((generate_templates, "walls.nbt"), (arsenal_structures, "walls_arsenal.nbt")):
    with tempfile.TemporaryDirectory(dir=".") as tmp:
        target = module.OUTPUT / "county" / filename
        module.OUTPUT = Path(tmp)
        sys.argv = [module.__file__, "--no-preview"]
        module.main()
        shutil.copyfile(Path(tmp) / "county" / filename, target)
'@ | python -I -B -
```
""", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT)
    parser.add_argument("--preview", action=argparse.BooleanOptionalAction, default=True)
    args = parser.parse_args()
    tower = drum_tower()
    tower.write(OUTPUT / "county/drum_tower.nbt")
    if args.preview:
        previews(tower, args.client_jar)
        notes()


if __name__ == "__main__":
    main()
