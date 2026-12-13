"""针叶林与雪原成年村民冬衣。树根运行 python -I beatjap-world/tools/villager_cold.py"""

import argparse
import json
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[2]
CLIENT = ROOT.parents[1] / "_gradle-astra/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
OUTPUT = ROOT / "beatjap-world/src/main/resources/assets/minecraft/textures/entity/villager/type"
PREVIEW = ROOT / "_preview/art-villager-cold"

# 0–5 棉布，b/m/h/H 束带与包边，p/q/r 裤，s/t 鞋，雪原另用四档羊毛色。
TAIGA = {
    "0": "22383a", "1": "334d4b", "2": "46655e", "3": "59796b",
    "4": "73917d", "5": "98ad90", "b": "4d3027", "m": "85492d",
    "h": "b66c39", "H": "d99a57", "p": "292f38", "q": "414954",
    "r": "59616a", "s": "211f22", "t": "81705b", "c": "cfbb93",
}
SNOW = {
    "0": "181e2b", "1": "242e41", "2": "303f58", "3": "415571",
    "4": "586e88", "5": "758aa0", "b": "38272a", "m": "593b32",
    "h": "84553b", "H": "c28a55", "p": "24232a", "q": "393941",
    "r": "53525a", "s": "1a171d", "t": "665046",
    "a": "8f765d", "c": "bda37d", "C": "dfcca5", "W": "f8eac9",
}

# 26.3 VillagerModel。竖面顺序为穿着者的右、前、左、后，顶底面并排。
# 夹袄右衽，束腰在职业腰带的上下各露一行，结头避开右图侧的等级牌。
TAIGA_COAT = """
    222333 34c..c43 333222 33444433
    233344 342cc244 443332 43222234
    233334 34302343 433332 34433443
    223333 34203333 333322 33333333
    222233 3cH23332 332222 33222233
    122232 20333222 232221 23322332
    122222 02322333 222221 22333322
    222212 Hh234433 212222 23344332
    221122 01333322 221122 32222233
    mhHHhh hHhmhhHH hhHHhm hhhHHhhh
    mmhhhm HmhHhhhm mhhhmm mmhhhhmm
    bmmmmb mhHmbmmm bmmmmb mbbmmmmb
    111111 1mhm1111 111111 11122111
    222123 2h1h2332 321222 23322332
    332134 3H223443 431233 34433443
    343034 32333333 430343 43333334
    122.12 11222211 21.221 11222211
"""
TAIGA_ARM = """
    3444 4544 3323 3443
    3443 4443 3223 3344
    3333 3332 2222 3333
    2232 2233 2112 2332
    2223 3343 3222 2332
    2334 4332 2222 2233
    3323 3322 2122 2223
    2212 2222 1111 1222
"""
TAIGA_HANDS = """
    232..232 31...123
    341...43 21...132
    341...43 21....12
    341...43 11....11
"""
TAIGA_CROSS = """
    2333 341...43 3332 22....22
    2233 351...43 3322 22....22
    1222 34...153 2221 12....21
    1122 23...142 2211 11....11
"""
TAIGA_LEG = """
    pppp pppp pppp pppp
    pqqp pqqp pppp pqqp
    pqqq qqqp pppp pqqq
    pqqq qqpp pppp pqqp
    ppqp pqqp pppp pqqp
    pqqq qrqp pppq qrqq
    qrrq qrqq ppqq qrrq
    qqpq rqqp pppq qqqq
    pppq qqpp pppp pqqp
    qrqq rrrq qqqq qqrq
    ssss spps ssss ssss
    tttt tttt tttt tttt
"""

# 棉帽翻起前片，护耳垂到两颊外侧。正面从眉毛所在的 v=13 起全透。
CAP_TOP = """
    22211222
    23322332
    23333332
    33322333
    34322343
    34433443
    33333333
    23322332
"""
CAP = """
    22333223 33322333 32233322 22211222
    23334333 34433443 33343332 23322332
    22223332 aCCCCCCa 23332222 23333332
    1112221a CWWCCWWC a1222111 11222211
    mma1111c ccCCCCcc c1111amm mhhhhhhm
    bba2331a ........ a1332abb bmmmmmmb
    ..a2331. ........ .1332a.. ........
    ..a2321. ........ .1232a.. ........
    ...ccca. ........ .accc... ........
"""
# 雪原长袄的毛领绕肩，在胸前合拢。深色压边沿偏襟延至下摆。
SNOW_COAT = """
    CCCCWW WWC..CWW WWCCCC CWWCCWWC
    cCCCWC CWWccWWC CWCCCc CCCCCCCC
    cccCCc cCWWWWCc cCCccc ccCCCCcc
    2aaca3 3cCWWCc3 3acaa2 3aacca33
    223333 33acCa33 333322 332aa233
    222222 32Hma233 222222 33222233
    212212 32022332 212212 22333322
    122222 23033322 222221 22344332
    222233 3hHh2333 332222 33333333
    221122 22032222 221122 22222222
    mhhmhh hhmhhhhh hhmhhm hhhmmhhh
    bbmmmb mmmbbmmm bmmmbb mbbmmmmb
    111111 11011111 111111 11111111
    222122 22023322 221222 22233222
    233123 3hHh3332 321332 23333332
    233133 33033333 331332 33322333
    332023 23023333 320233 33222233
    221.12 22022222 21.122 22233222
    111.11 11011111 11.111 11111111
"""
SNOW_ARM = """
    CCCC WCCW CCcc CCCC
    acca cCCc caaa ccCa
    2333 3aa3 2222 3aa3
    3343 3333 3222 2333
    2233 3432 2212 2232
    2222 2223 2111 2222
    3233 3343 3222 2333
    2222 3332 2111 2222
"""
SNOW_HANDS = """
    23c..c32 3C...cc3
    23C...C3 2C...ac2
    23C...C3 2c....c2
    33C...C3 1a....a1
"""
SNOW_CROSS = """
    2333 34C...C3 3332 2c....c2
    2233 34W...C3 3322 2c....c2
    1222 3C...CW3 2221 1a....a1
    1112 3C...cc3 2111 1a....a1
"""
SNOW_LEG = """
    pppp pppp pppp pppp
    pqqp pqqp pppp pqqp
    pqqq qqqp pppp pqqp
    pqqp qqpp pppp pqqp
    pqqq qqqp pppp pqqp
    qrrq qrqp ppqq qrrq
    qqpq rqqp pppq qqqq
    pqqq qqpp pppp pqqp
    mmhh hhhm mmmm hhhm
    bmbb bttb bbbb bmbb
    bbbm mttm mbbb bbbb
    ssss ssss ssss ssss
"""


def winter(name):
    snow = name == "snow"
    palette = SNOW if snow else TAIGA
    ink = {k: (*bytes.fromhex(v), 255) for k, v in palette.items()}
    ink["."] = (0, 0, 0, 0)
    atlas = Image.new("RGBA", (64, 64))

    def paint(x, y, grid):
        for dy, row in enumerate(grid.strip().splitlines()):
            for dx, key in enumerate("".join(row.split())):
                atlas.putpixel((x + dx, y + dy), ink[key])

    if snow:
        paint(40, 0, CAP_TOP)
        paint(32, 8, CAP)
    paint(0, 44, SNOW_COAT if snow else TAIGA_COAT)
    # 衣身与外袍的上十二行对齐。外袍底面保持透明，露出两条裤腿。
    atlas.paste(atlas.crop((0, 44, 28, 56)), (16, 26))
    for y in range(6):
        edge = "C......C" if snow else "3......3"
        paint(6, 38 + y, edge)
        paint(22, 20 + y, edge)
    atlas.paste(ink["0"], (30, 20, 38, 26))

    # 两只上臂共用一幅镜像纹理，横臂另有顶、底、四壁。中间空出原版手部。
    shoulder = "WCCW CCWW CWWC CCCC" if snow else "3443 4443 4544 3444"
    paint(48, 22, "\n".join(shoulder.split()))
    atlas.paste(ink["2"], (52, 22, 56, 26))
    paint(44, 26, SNOW_ARM if snow else TAIGA_ARM)
    paint(44, 38, SNOW_HANDS if snow else TAIGA_HANDS)
    paint(40, 42, SNOW_CROSS if snow else TAIGA_CROSS)
    atlas.paste(ink["p"], (4, 22, 8, 26))
    atlas.paste(ink["s"], (8, 22, 12, 26))
    paint(0, 26, SNOW_LEG if snow else TAIGA_LEG)
    return atlas


# 离线看样。复用上一批的排字、棋盘格及其所用的成年村民正交渲染器。
TYPES = {
    "taiga": ("针叶林", "灰绿夹袄  /  暖褐束腰", "#34534b", "#e0e5d9"),
    "snow": ("雪原", "深靛棉袄  /  羊毛翻领", "#2d405a", "#dce5ec"),
}
ROLES = (
    ("none", "无业", None),
    ("farmer", "农民", "stone"),
    ("shepherd", "牧羊人", "emerald"),
    ("librarian", "图书管理员", "diamond"),
    ("arsenal_worker", "兵工匠", "gold"),
)
# 视角、偏航、俯角、行起点、高度、每模型单位像素数
VIEWS = (
    ("斜前", 32, 11, 220, 300, 7.5),
    ("正面", 0, 0, 520, 310, 8),
    ("侧面", 90, 0, 830, 236, 6),
    ("背面", 180, 0, 1066, 236, 6),
    ("远景", -22, 6, 1302, 104, 2),
)
PAPER = "#f7f4ed"
INK = "#1f3039"


def uv_sheet(name, atlas, label, checker):
    title, style, color, _ = TYPES[name]
    sheet = Image.new("RGB", (1320, 900), PAPER)
    draw = ImageDraw.Draw(sheet)
    draw.rectangle((0, 0, 1319, 91), fill=color)
    label(draw, 40, 44, f"{title}   /   {style}", 29, PAPER, True)
    label(draw, 1278, 44, "类型层原图     64 × 64   RGBA     ·     方格为透明区域", 20, PAPER, anchor="rm")

    def detail(x, y, box, scale):
        part = atlas.crop(box)
        size = (part.width * scale, part.height * scale)
        tile = part.resize(size, Image.Resampling.NEAREST)
        sheet.paste(checker(size, scale), (x, y))
        sheet.paste(tile, (x, y), tile)

    detail(48, 148, (0, 0, 64, 64), 11)
    for i in range(0, 64, 8):
        label(draw, 48 + i * 11, 129, str(i), 15, color, anchor="mm")
        label(draw, 25, 148 + i * 11, str(i), 15, color, anchor="mm")
    for y, text, box, scale in (
        (130, "帽侧与帽沿   /   右 · 前 · 左 · 后", (32, 8, 64, 18), 15),
        (335, "交叉臂   /   上下两面与袖口", (40, 38, 64, 46), 20),
        (550, "下摆与侧衩   /   四面连排", (0, 57, 28, 64), 17),
        (723, "裤脚与鞋   /   两腿镜像共用", (0, 32, 16, 38), 17),
    ):
        label(draw, 797, y, text, 20, color, True)
        detail(797, y + 26, box, scale)
    sheet.save(PREVIEW / f"{name}-uv.png")


def overview(label, levels):
    sheet = Image.new("RGB", (1680, 1406), PAPER)
    draw = ImageDraw.Draw(sheet)
    draw.rectangle((0, 0, 1679, 85), fill=INK)
    label(draw, 32, 41, "寒地村民冬衣", 34, PAPER, True)
    label(draw, 303, 44, "成年村民    /    类型层、职业装与等级牌", 20, "#c7d5d6")
    label(draw, 1648, 42, "Minecraft 26.3     ·     离线预览", 21, PAPER, True, "rm")
    for row, (text, _, _, y, height, scale) in enumerate(VIEWS):
        draw.rectangle((0, y, 1679, y + height - 1), fill=(PAPER, PAPER, "#eae7df", PAPER, "#c2b9a7")[row])
        label(draw, 40, y + height // 2 - 12, text, 20, INK, True, "mm")
        label(draw, 40, y + height // 2 + 18, f"{scale}×", 15, INK, anchor="mm")
    for side, (name, (title, desc, color, tint)) in enumerate(TYPES.items()):
        left = 80 + side * 800
        draw.rectangle((left, 86, left + 799, 147), fill=color)
        draw.rectangle((left, 220, left + 799, 519), fill=tint)
        label(draw, left + 26, 116, title, 26, PAPER, True)
        label(draw, left + 138, 117, desc, 20, PAPER)
        palette = TAIGA if name == "taiga" else SNOW
        for i, key in enumerate("1234mhH" if name == "taiga" else "1234cCW"):
            x = left + 585 + 27 * i
            draw.rectangle((x, 105, x + 25, 129), fill="#" + palette[key])
        for i, (_, role, level) in enumerate(ROLES):
            x = left + 80 + i * 160
            label(draw, x, 171, role, 21, color, True, "mm")
            label(draw, x, 200, levels[level] + "牌" if level else "无等级牌", 15, color, anchor="mm")
    return sheet


def preview(jar, layers):
    plains = run_path(str(Path(__file__).with_name("villager_plains.py")))
    worker = run_path(str(ROOT / "beatjapgun/tools/arsenal_worker_assets.py"))
    pilot = worker["PILOT"]
    vanilla = worker["vanilla_texture"]
    base = vanilla(jar, "villager", "villager")
    sheet = overview(plains["label"], plains["LEVELS"])
    draw = ImageDraw.Draw(sheet)
    native = Image.new("RGBA", (10 * 24, 4 * 40))
    for side, (name, layer) in enumerate(layers.items()):
        uv_sheet(name, layer, plains["label"], plains["checker"])
        for col, (role, _, level) in enumerate(ROLES):
            outfit = layer.copy()
            if role == "arsenal_worker":
                # 兵工匠没有职业帽，保留雪原棉帽。
                with Image.open(worker["TEXTURES"] / "villager/profession/arsenal_worker.png") as image:
                    outfit.alpha_composite(image.convert("RGBA"))
            elif level:
                # 本组原版职业都是 full，先隐藏类型帽，再画职业帽与帽檐。
                outfit.paste((0, 0, 0, 0), (32, 0, 64, 18))
                outfit.alpha_composite(vanilla(jar, "villager", f"profession/{role}"))
            if level:
                outfit.alpha_composite(vanilla(jar, "villager", f"profession_level/{level}"))
            atlas = Image.alpha_composite(base, outfit)
            faces = list(worker["worker_faces"](atlas, zombie=False))
            strip = Image.new("RGBA", (1060, 400))
            index = side * 5 + col
            x = 160 + index * 160
            for i, (_, yaw, pitch, top, height, scale) in enumerate(VIEWS):
                foot = height - round(2.7 * scale)
                camera = pilot["Camera"](yaw, pitch, scale, (80, foot))
                tile = pilot["render"](faces, (160, height), camera)
                draw.ellipse((x - 6 * scale, top + foot - scale, x + 6 * scale, top + foot + scale),
                             fill="#a79c88" if i == 4 else "#c7c7ba" if i == 0 else "#d5d2c9")
                sheet.paste(tile, (x - 80, top), tile)
                if i == 4:
                    strip.paste(tile.crop((30, 0, 130, height)), (960, 370 - foot))
                    continue
                for canvas, k, offset in ((strip, 10, (i * 240, 0)), (native, 1, (index * 24, i * 40))):
                    camera = pilot["Camera"](yaw, pitch, k, (12 * k, 37 * k))
                    canvas.paste(pilot["render"](faces, (24 * k, 40 * k), camera), offset)
            strip.save(PREVIEW / f"{name}-{role}.png")
    native.save(PREVIEW / "native.png")
    sheet.save(PREVIEW.with_suffix(".png"))


def notes(client):
    (PREVIEW / "README.md").write_text(f"""# 寒地成年村民冬衣

从工作树根目录运行。正式资源只需要 Python 和 Pillow。离线预览另用微软雅黑、客户端原版图层、
仓库内的兵工匠职业层及已有村民渲染工具。第一条生成完整预览，第二条仅重绘正式资源。

```powershell
python -I beatjap-world/tools/villager_cold.py --client-jar "{client}"
python -I beatjap-world/tools/villager_cold.py --no-preview
```

## 看图

- 上一级的 art-villager-cold.png 左边是针叶林，右边是雪原。每组依次为无业、农民、牧羊人、图书管理员、兵工匠。
- 各职业分图从左到右为斜前、正面、侧面、背面（10 倍）和远景（2 倍）。native.png 按总览前四行的顺序以 1 倍显示。
- taiga-uv.png 和 snow-uv.png 以 11 倍展开类型层，方格为透明。右侧放大帽沿、交叉双臂、下摆和裤脚。

## 资源与限制

正式目录为 `{OUTPUT.relative_to(ROOT).as_posix()}`。两张 PNG 均为 64×64 RGBA，像素表固定，无随机取样。

- taiga.png 用灰绿布 #59796B、暖褐束腰 #B66C39 与灰蓝裤 #414954，帽区留空。
- snow.png 用深靛布 #303F58、米白毛领 #DFCCA5 与褐靴 #593B32。snow.png.mcmeta 沿用原版 full 声明。
- 原版底层保留脸、鼻子和手。胸前交叉臂从 (40,38) 展开，外袍正面从 (6,44) 起。
  职业装盖在类型层上，等级牌从 (11,54) 起占 2×3。无业不叠牌。兵工匠无职业帽，
  农民、牧羊人和图书管理员的 full 职业帽优先。围裙等职业服饰会遮住部分腰带或下摆。

加载这些资源的客户端会同步改变已有和新出现的 taiga、snow 类型成年村民外观。
类型取决于村民本身，移动到寒地不会触发这套资源改写类型。未改幼年村民、僵尸村民、职业或生成规则。
预览采用静止姿势、正交相机与固定面光。当前村落实际村民类型、游戏光照及走动效果待集成实拍。
""", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT, help="仅供离线预览读取的 26.3 客户端")
    parser.add_argument("--no-preview", action="store_true", help="只重绘正式资源")
    args = parser.parse_args()
    layers = {name: winter(name) for name in TYPES}
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, layer in layers.items():
        layer.save(OUTPUT / f"{name}.png")
    # 与原版 snow 同级。资源覆盖时随 PNG 提供帽子信息。
    metadata = {"villager": {"hat": "full"}}
    (OUTPUT / "snow.png.mcmeta").write_text(json.dumps(metadata, indent=4) + "\n", encoding="utf-8")
    if not args.no_preview:
        PREVIEW.mkdir(parents=True, exist_ok=True)
        with ZipFile(args.client_jar) as jar:
            preview(jar, layers)
        notes(args.client_jar)


if __name__ == "__main__":
    main()
