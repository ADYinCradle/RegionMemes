"""Generate the flat south-gate approach and its offline county views."""

import argparse
from functools import cache
from pathlib import Path
import sys
from zipfile import ZipFile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from county import county_walls, tree
from humor_v3_structures import Structure
from city_street import CLIENT, INK, MUTED, PAPER, RED, TEAL, Models, Scene, fit, label
import numpy as np
from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "beatjap-world/src/main/resources/data/beatjap_world/structure/county/approach.nbt"
PLATES = ROOT / "_preview/art-county-approach"
ORIGIN = (41, 0, 96)

# North to south, grouped by west verge, carriageway and east verge.
# Full blocks keep the worn edges and the center on the same level.
GROUND = {
    ".": "grass_block", "B": "stone_bricks", "P": "polished_andesite",
    "A": "andesite", "m": "packed_mud", "d": "coarse_dirt",
}
ROWS = (
    "...BB" "PPPP" "BB...",
    "...BB" "PPPP" "BB...",
    "..mmB" "PPPA" "Bm...",
    "..mmB" "APPA" "Bm...",
    ".mmmB" "AAAP" "Bm...",
    ".mmmd" "AAmA" "Bm...",
    ".mmmd" "mAmm" "dm...",
    ".mmmd" "mmmm" "dm...",
    ".mmmd" "mmmm" "dm...",
    "..mdd" "mmmd" "m....",
    "....m" "dmmd" ".....",
    "....." "dmmm" ".....",
    "....." "mmmm" ".....",
)


def stall(b):
    # Two cross beams leave a walk-through bay behind the counter.
    for z, side in ((4, "south"), (8, "north")):
        for x in (1, 3):
            b.put(x, 1, z, "spruce_fence", **{side: "true"})
            b.put(x, 2, z, "spruce_fence")
        b.box((1, 3, z), (3, 3, z), "dark_oak_log", axis="x")
        b.put(4, 3, z, "lantern", hanging="true", waterlogged="false")

    # Shallow plank roof with a red timber fascia and a one-block overhang.
    b.box((1, 4, 4), (3, 4, 8), "oak_planks")
    b.box((2, 5, 3), (2, 5, 9), "spruce_slab", type="bottom", waterlogged="false")
    for x in (0, 4):
        b.box((x, 4, 3), (x, 4, 9), "mangrove_slab", type="bottom", waterlogged="false")
    for z in (3, 9):
        b.box((1, 4, z), (3, 4, z), "mangrove_planks")
    b.box((3, 1, 5), (3, 1, 7), "stripped_spruce_log", axis="z")
    b.put(3, 2, 6, "red_carpet")
    b.box((1, 1, 5), (1, 1, 7), "spruce_planks")
    for z in (5, 7):
        b.put(1, 2, z, "oak_trapdoor", half="bottom", facing="east",
              open="true", powered="false", waterlogged="false")


def approach():
    b = Structure((14, 7, 13))
    for z, row in enumerate(ROWS):
        for x, tile in enumerate(row):
            b.put(x, 0, z, GROUND[tile], **({"snowy": "false"} if tile == "." else {}))
    b.box((0, 1, 0), (13, 6, 12), "air")
    stall(b)
    tree(b, 11, 7, "azalea_leaves")
    for z in (6, 7, 8):
        b.stair(10, 1, z, "spruce_stairs", "east")
    for z in (5, 9):
        b.put(10, 1, z, "dark_oak_slab", type="bottom", waterlogged="false")
    for x, z in ((1, 3), (1, 9), (11, 5), (12, 6), (11, 9)):
        b.put(x, 1, z, "azalea")
    for x, z in ((2, 10), (11, 4), (12, 9)):
        b.put(x, 1, z, "flowering_azalea")
    return b


class CountyModels(Models):
    @cache
    def pixels(self, texture):
        tile = super().pixels(texture)
        if texture.endswith(("grass_block_top", "grass_block_side_overlay")):
            # Approximate a plains biome tint for the client grayscale sprites.
            tile[:, :, :3] = tile[:, :, :3] * (.57, .74, .35)
        return tile


def street_scene(street, wall, start, *, cutaway=False):
    """Use a 32-block camera window with its NW corner at county (32, 0, start)."""
    scene = Structure((32, 8, 32))
    ox, _, oz = ORIGIN
    if not cutaway:
        scene.box((0, 0, oz - start), (31, 0, 31), "grass_block", snowy="false")
    for (x, y, z), state in wall._blocks.items():
        if cutaway and (not 38 <= x < 58 or z < 92):
            continue
        if 32 <= x < 64 and z >= start:
            scene._blocks[x - 32, y, z - start] = state
    for (x, y, z), state in street._blocks.items():
        scene._blocks[x + ox - 32, y, z + oz - start] = state
    return scene


def countryside(scene):
    # Preview backdrop beyond the street's last cell (camera z=23).
    for x, end, z in ((0, 11, 26), (12, 15, 28), (16, 19, 30), (20, 31, 27)):
        scene.box((x, 1, z), (end, 1, 31), "grass_block", snowy="false")
    for x, z in ((5, 26), (10, 29), (21, 29), (27, 26), (29, 18)):
        tree(scene, x, z, "azalea_leaves")
    for x, z in ((9, 27), (12, 29), (13, 29), (19, 30), (20, 28), (21, 28)):
        scene.put(x, 2, z, "azalea")


def look_back(street, wall, models, size):
    """Continue the view through the gate along the original 96-block avenue."""
    # Scene's light grid holds 32 blocks. The eye stays at county (48, 2.62, 111)
    # while successive windows recede towards the opposite gate.
    fov = 86
    field = Scene(street_scene(street, wall, 80), models)
    view = field.render(size, (16, 2.62, 31), (16, 2.62, 0), fov=fov)
    for start, end in ((48, 80), (16, 48), (0, 16)):
        avenue = Structure((32, 8, 32))
        for (x, y, z), state in wall._blocks.items():
            if 34 <= x < 62 and start <= z < end:
                avenue._blocks[x - 32, y, z - start] = state
        far = Scene(avenue, models).render(size, (16, 2.62, 111 - start), (16, 2.62, 0), fov=fov)
        # Outside the distant window the first column contains only sky.
        sky = np.asarray(far)[:, :1]
        view.paste(far, mask=Image.fromarray(np.all(np.asarray(view) == sky, axis=2)))
    return view


def ground_plan(scene, unit):
    """Cut below the canopy, keeping each cell at a fixed pixel scale."""
    center = (16, 0, 17.5)
    plan = scene.render((14 * unit, 13 * unit), (16, 24, 17.5), center, span=14, cut=2.99)
    w, h = plan.size
    d = ImageDraw.Draw(plan, "RGBA")
    for x in range(unit, w, unit):
        d.line((x, 0, x, h), (255, 255, 255, 80), 1)
    for z in range(unit, h, unit):
        d.line((0, z, w, z), (255, 255, 255, 80), 1)
    d.rectangle((0, 0, w - 1, h - 1), outline=TEAL, width=unit // 10)
    for x in (5 * unit, 9 * unit):
        d.line((x, 0, x, h), "#fff1be", unit // 12)
    for z, tag in ((0, "A"), (12, "B")):
        x, y = 6.5 * unit, (z + .5) * unit
        r = unit * .41
        d.ellipse((x - r, y - r, x + r, y + r), RED, "white", unit // 20)
        label(d, x, y, tag, int(unit * .56), "white", True, "mm")
    return plan


def heading(d, x, y, number, title, note):
    label(d, x, y, number, 26, RED, True)
    label(d, x + 56, y, title, 31, INK, True)
    label(d, x, y + 46, note, 23, MUTED)


def detail(key, title, picture, caption):
    w, h = picture.size
    page = Image.new("RGB", (w + 112, h + 220), PAPER)
    d = ImageDraw.Draw(page)
    label(d, 56, 57, title, 39, INK, True)
    label(d, w + 56, 58, "关厢小街   /   离线预览", 25, RED, True, "rm")
    page.paste(picture, (56, 110))
    label(d, 56, h + 164, caption, 25, MUTED)
    page.save(PLATES / (key + ".png"))


def overview(gate, plan, outward, inward):
    page = Image.new("RGB", (2048, 1664), PAPER)
    d = ImageDraw.Draw(page)
    d.rectangle((64, 45, 74, 115), RED)
    label(d, 101, 77, "南门外的关厢小街", 58, INK, True)
    label(d, 650, 86, "县城   /   平地候选", 29, MUTED)
    label(d, 1984, 56, "第 39 批     ·     离线预览", 26, RED, True, "rm")
    label(d, 1984, 101, "宽 14 格    ×    长 13 格    /    高 7 格", 27, INK, True, "rm")
    for y in (150, 968, 1586):
        d.line((64, y, 1984, y), "#c6c3b4", 2)

    heading(d, 64, 201, "01", "南门拼接", "旧城南墙止于 z=95，新街从 z=96 起铺。城门与城内路面仅供对照。")
    page.paste(fit(gate, (1216, 684)), (64, 270))
    d.line((1322, 188, 1322, 921), "#c6c3b4", 2)
    heading(d, 1368, 201, "02", "支撑范围", "上北下南。绿框内 182 格均需支撑，浅线间为四格通道。")
    page.paste(plan, (1368, 286))
    label(d, 1368, 905, "A   接城门  (6, 1, 0)", 25, RED, True)
    label(d, 1984, 905, "B   街尾  (6, 1, 12)", 25, RED, True, "rm")

    for x, picture, num, title, note in (
        (64, outward, "03", "穿门出城", "向南走，石板路逐渐过渡到夯土路。"),
        (1040, inward, "04", "沿街回望", "西侧檐下设摊，东侧树下留长凳。"),
    ):
        label(d, x, 1020, num, 26, RED, True)
        label(d, x + 56, 1020, title, 31, INK, True)
        label(d, x + 227, 1022, note, 24, MUTED)
        page.paste(fit(picture, (944, 531)), (x, 1048))
    label(d, 64, 1623, "通道  x=5…8，z=0…12    /    地坪  y=0    /    净空  y=1…6", 24, TEAL, True)
    label(d, 1984, 1623, "仅适用有支撑的平地    ·    未接生成池", 24, MUTED, False, "rm")
    page.save(PLATES.with_suffix(".png"))


def previews(street, client):
    PLATES.mkdir(parents=True, exist_ok=True)
    wall = county_walls()
    with ZipFile(client) as archive:
        models = CountyModels(archive)
        model = Scene(street_scene(street, wall, 85, cutaway=True), models)
        gate = model.render((2432, 1368), (24, 18.4, 46), (16, 1.85, 14.5), span=26)
        plan = ground_plan(model, 96)
        small_plan = ground_plan(model, 44)
        field = street_scene(street, wall, 85)
        countryside(field)
        size = (2240, 1260)
        outward = Scene(field, models).render(size, (16, 2.62, 8.6), (16, 2.45, 18), fov=88)
        inward = look_back(street, wall, models, size)
    detail("gate", "南门拼接   /   从东南看向城内", gate,
           "新街原点在旧城 (41, 0, 96)。门洞沿用 county.py 的南门，城墙和墙内四排地面只作参照。")
    detail("support", "支撑范围   /   北在上，南在下", plan,
           "每格 96 像素，隐藏 y≥3。绿框内均需支撑，浅线间净宽四格。A (6, 1, 0) 接城门，B (6, 1, 12) 接街尾。")
    detail("outward", "路人出城   /   朝南", outward,
           "视点高出路面 1.62 格。城门外从抛光安山岩接到安山岩，再转为夯泥和砂土。街尾以外的草坡、树木仅作背景。")
    detail("inward", "沿街回望   /   朝北", inward,
           "从街尾外看向南门，门洞内可见原有十字街。左侧摊棚止于 x=4，右侧树冠始于 x=9。")
    overview(gate, small_plan, outward, inward)


def notes():
    (PLATES / "接口说明.md").write_text("""# 县城关厢小街 · 平地候选

模板 `beatjap_world:county/approach` 的尺寸按 X、Y、Z 排列为 **14 × 7 × 13**。
以南门为基准，北端贴城墙，沿 +Z 向南出城。下文坐标均为方块坐标，范围含两端。

## 落位和净空

- 地坪方块在 y=0。整片 x=0…13、z=0…12 的 **182 格** 都要在 y=−1 有连续、平整、干燥的实体支撑，包括摊棚和树下。模板不写地基。放置前还需确认上方允许清空，街尾外有同高的可走地面。
- x=5…8、z=0…12 是四格宽的连续路面，均为整方块。y=1…6 显式留空，接原门洞时门梁下 y=1…4 净空四格。两端齐平。
- 西侧摊棚占 x=0…4、z=3…9，东侧树冠占 x=9…13、z=5…9。长凳朝西。无职业工位、容器、战利品或实体。
- A 是北端接收点 (6, 1, 0)，朝北。B 是街尾 (6, 1, 12)，朝南。下段若延伸，首格对接 (6, 1, 13)。A、B 现在均为空气，没有拼图方块。

## 相对旧城的四向落位

沿用 `county.py` 的 96 × 96 城郭坐标。南门原点偏移 (41, 0, 96)，首排落在旧城外，
对应旧城 x=46…49 的门洞。旋转时同时转动方块朝向和接口，以 A 对齐门外第一格。
表中是 **旧城坐标系的 (x, z)**，地坪 y=0，接口 y=1。原点列指局部 (0, 0, 0) 旋转后的落点。

| 俯视顺时针 | 门 | 原点 | 墙上门洞参考格 | A | B | 需要支撑的 x × z |
|---|---|---|---|---|---|---|
| 0° | 南 | (41, 96) | (47, 95) | (47, 96) | (47, 108) | 41…54 × 96…108 |
| 90° | 西 | (−1, 41) | (0, 47) | (−1, 47) | (−13, 47) | −13…−1 × 41…54 |
| 180° | 北 | (54, −1) | (48, 0) | (48, −1) | (48, −13) | 41…54 × −13…−1 |
| 270° | 东 | (96, 54) | (95, 48) | (96, 48) | (108, 48) | 96…108 × 41…54 |

## 离线预览范围

`gate.png` 将新街与原城郭南门按实际偏移拼接。`support.png` 隐藏 y≥3 的屋面、树冠等，
以绿框标出支撑范围。`outward.png` 和 `inward.png` 采用路面上方 1.62 格的视点。
城郭与街外地形只参与渲染，草色和光照为离线近似值。

本件未接生成池，未作游戏内自然生成验证。临空、积水和坡地应跳过此件，另由地形逻辑处理。
""", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-preview", action="store_true")
    parser.add_argument("--client-jar", type=Path, default=CLIENT)
    args = parser.parse_args()
    street = approach()
    street.write(OUTPUT)
    print(OUTPUT, street.size)
    if not args.no_preview:
        previews(street, args.client_jar)
        notes()
        print(PLATES)


if __name__ == "__main__":
    main()
