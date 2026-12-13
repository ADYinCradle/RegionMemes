"""平原成年村民的旧蓝布衫。树根运行 python -I beatjap-world/tools/villager_plains.py"""

import argparse
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
CLIENT = ROOT.parents[1] / "_gradle-astra/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
OUTPUT = ROOT / "beatjap-world/src/main/resources/assets/minecraft/textures/entity/villager/type/plains.png"
PREVIEW = ROOT / "_preview/art-villager-plains"

# 靛蓝布从阴面到洗白的折边，米色里布，褐色腰带，墨灰裤与布鞋。
COLORS = {
    "0": "283846", "1": "364d60", "2": "46647a", "3": "57788d", "4": "7092a1",
    "5": "90a9af", "c": "a89575", "C": "d5c5a4",
    "b": "493731", "m": "74523f", "h": "98714e", "H": "bd9668",
    "p": "272e37", "q": "343f4c", "r": "465260", "s": "212224", "t": "696052",
}
INK = {key: (*bytes.fromhex(color), 255) for key, color in COLORS.items()}
INK["."] = (0, 0, 0, 0)

# VillagerModel.jacket，四个竖面按穿着者的右、前、左、后横向连画。
# 右衽从颈下斜向穿着者右侧。原版职业带在 v=54，等级牌在 u=11..12。
# 两侧开衩，外袍最后三行留空，露出独立的裤腿。
JACKET = """
    112211 21c..C12 112211 12111121
    112222 231cC133 222211 23444332
    122222 231C0332 222221 23333332
    122222 23403332 222221 23322332
    122211 24023322 112221 33222233
    122211 10222232 112221 32233223
    112211 01222332 112211 22333322
    112221 01333322 122211 23333222
    122222 02332223 222221 32222332
    211122 01222332 221112 22112223
    mmhhmm mHhmhhmm mmhhmm mhhmmhhm
    bmmmbb bhHmbmmm bbmmmb mbbmmmmb
    111111 1mbh1111 111111 11121111
    222122 2m1m2332 221222 23322232
    322123 2h132333 321223 33322333
    332023 31333323 320233 32333323
    221.12 21222212 21.122 21222212
"""


def plains():
    atlas = Image.new("RGBA", (64, 64))

    def paint(x, y, grid):
        for dy, row in enumerate(grid.strip().splitlines()):
            for dx, key in enumerate("".join(row.split())):
                atlas.putpixel((x + dx, y + dy), INK[key])

    paint(0, 44, JACKET)
    # 内衫与外袍共用上身花色，领口内收一格，保留底皮颈部。
    atlas.paste(atlas.crop((0, 44, 28, 56)), (16, 26))
    for v, u in ((38, 6), (20, 22)):
        for y in range(v, v + 6):
            paint(u, y, "2......2")
    atlas.paste(INK["0"], (30, 20, 38, 26))

    # 对称的两只袖筒共用 4×8×4，肘下压暗，折痕贯穿侧面。
    paint(48, 22, """
        2332 1122
        3443 1112
        3443 2221
        3332 2211
    """)
    paint(44, 26, """
        3333 3433 3222 2333
        3344 3332 2222 2333
        2333 3322 2211 2233
        2232 2233 1112 2222
        1222 3332 1122 2332
        2223 3322 2122 3322
        3233 2223 2222 2223
        2122 1122 1111 1122
    """)
    # 8×4×4 的横臂单独展开。袖口之间直接透出 villager.png 的双手。
    paint(44, 38, """
        232..232 21....12
        321...23 21....12
        341...42 231...32
        341...42 131...31
    """)
    paint(40, 42, """
        2222 341...43 2222 22....22
        1222 351...43 2221 12....21
        1112 34...153 2111 12....21
        1111 23...142 1111 11....11
    """)

    # 裤褶、束口、黑布鞋与千层底。两腿按原版镜像。
    paint(4, 22, """
        pppp ssss
        pppp ssss
        pppp ssss
        pppp ssss
    """)
    paint(0, 26, """
        pppp pppp pppp pppp
        pqqp pqqp pppp pqqp
        pqqq qqqp pppq qqqp
        pqqq qqpp pppq qqqp
        qqqp pqqp pppq qqpq
        pqqq qqrp pppq qrqq
        qrrq qrqp ppqq qrrq
        qqpq rqqp pppq qqqq
        pqqq qqpp pppp pqqp
        qrrq rrrq qqqq qrrq
        ssss spps ssss ssss
        tttt tttt tttt tttt
    """)
    return atlas


# 以下只供离线预览。五个有职业的样例分别展示五级标牌。
ROLES = (
    ("none", "无业", "右衽布衫", None),
    ("farmer", "农民", "草帽", "stone"),
    ("shepherd", "牧羊人", "白围裙", "emerald"),
    ("librarian", "图书管理员", "眼镜", "diamond"),
    ("arsenal_worker", "兵工匠", "皮围裙", "gold"),
    ("quartermaster", "国军军需商", "挎包", "iron"),
)
LEVELS = {"stone": "石", "iron": "铁", "gold": "金", "emerald": "绿宝石", "diamond": "钻石"}
VIEWS = (
    # 名称，偏航，俯角，总览起始行，高度，每模型单位的像素数
    ("斜前", 34, 12, 170, 320, 8),
    ("正面", 0, 0, 490, 272, 7),
    ("侧面", 90, 0, 762, 204, 5),
    ("背面", 180, 0, 966, 204, 5),
    ("远看", -23, 7, 1170, 122, 2.5),
)
NAVY = "#253946"
PAPER = "#f6f2e8"
BLUE = "#45647a"


def label(draw, x, y, text, size, color=NAVY, bold=False, anchor="lm"):
    font = ImageFont.truetype("msyhbd.ttc" if bold else "msyh.ttc", size)
    draw.text((x, y), text, font=font, fill=color, anchor=anchor)


def checker(size, unit):
    canvas = Image.new("RGB", size, "#dedbd2")
    draw = ImageDraw.Draw(canvas)
    for y in range(0, size[1], unit):
        for x in range((y // unit % 2) * unit, size[0], 2 * unit):
            draw.rectangle((x, y, x + unit - 1, y + unit - 1), fill="#efece4")
    return canvas


def uv_sheet(texture):
    sheet = Image.new("RGB", (1200, 810), PAPER)
    draw = ImageDraw.Draw(sheet)
    draw.rectangle((0, 0, 1199, 83), fill=NAVY)
    label(draw, 38, 40, "平原布衫   /   像素展开", 30, PAPER, True)
    label(draw, 1160, 41, "离线预览     64 × 64   RGBA     ·     方格代表透明", 19, PAPER, anchor="rm")

    def detail(x, y, box, scale):
        part = texture.crop(box)
        size = (part.width * scale, part.height * scale)
        sheet.paste(checker(size, scale), (x, y))
        sheet.paste(part.resize(size, Image.Resampling.NEAREST), (x, y),
                    part.getchannel("A").resize(size, Image.Resampling.NEAREST))

    detail(46, 132, (0, 0, 64, 64), 10)
    for i in range(0, 64, 8):
        label(draw, 46 + 10 * i, 113, str(i), 15, BLUE, anchor="mm")
        label(draw, 23, 132 + 10 * i, str(i), 15, BLUE, anchor="mm")
    label(draw, 736, 146, "外袍正面", 22, bold=True)
    label(draw, 974, 146, "裤腿正面", 22, bold=True)
    detail(736, 179, (6, 44, 14, 64), 18)
    detail(974, 179, (4, 26, 8, 38), 18)
    label(draw, 974, 438, "肩袖正面", 22, bold=True)
    detail(974, 470, (48, 26, 52, 34), 18)
    label(draw, 736, 585, "交叉双臂", 22, bold=True)
    detail(736, 635, (44, 42, 52, 46), 18)
    detail(974, 635, (52, 38, 60, 42), 18)
    label(draw, 736, 739, "前面", 18, BLUE)
    label(draw, 974, 739, "底面", 18, BLUE)
    sheet.save(PREVIEW / "uv.png")


def overview():
    sheet = Image.new("RGB", (1440, 1292), PAPER)
    draw = ImageDraw.Draw(sheet)
    draw.rectangle((0, 0, 1439, 99), fill=NAVY)
    label(draw, 36, 47, "平原村民  /  旧蓝布衫", 36, PAPER, True)
    label(draw, 462, 50, "成年类型层    ·    右衽、束腰与深色裤脚", 20, "#c5d4d9")
    label(draw, 1402, 49, "Minecraft 26.3     /     离线预览", 22, PAPER, True, "rm")
    for i, (title, _, _, top, height, scale) in enumerate(VIEWS):
        bg = ("#ded8c9", PAPER, "#e9e6dc", PAPER, "#625346")[i]
        draw.rectangle((0, top, 1439, top + height - 1), fill=bg)
        y = top + height // 2
        label(draw, 36, y - 14, title, 23, PAPER if i == 4 else NAVY, True)
        label(draw, 36, y + 17, f"{scale} ×", 17, PAPER if i == 4 else BLUE)
    for col, (_, role, item, level) in enumerate(ROLES):
        x = 249 + col * 210
        label(draw, x, 120, role, 22, NAVY, True, "mm")
        desc = item + ("  ·  " + LEVELS[level] + "牌" if level else "")
        label(draw, x, 149, desc, 16, BLUE, anchor="mm")
    return sheet


def preview(jar, texture):
    # 复用已核对的 26.3 成年 VillagerModel 和带深度缓冲的正交光栅器。
    # 只加载定义，不调用其他模组的生成入口。
    worker = run_path(str(ROOT / "beatjapgun/tools/arsenal_worker_assets.py"))
    pilot = worker["PILOT"]
    vanilla = worker["vanilla_texture"]
    base = vanilla(jar, "villager", "villager")
    base.alpha_composite(texture)
    sheet = overview()
    draw = ImageDraw.Draw(sheet)
    native = Image.new("RGBA", (4 * 24, len(ROLES) * 40))
    for col, (key, _, _, level) in enumerate(ROLES):
        atlas = base.copy()
        # 类型层没有帽子，full 只会关闭其透明帽区。职业始终按完整模型显示。
        if level:
            if key in ("arsenal_worker", "quartermaster"):
                with Image.open(worker["TEXTURES"] / f"villager/profession/{key}.png") as source:
                    atlas.alpha_composite(source.convert("RGBA"))
            else:
                atlas.alpha_composite(vanilla(jar, "villager", f"profession/{key}"))
            atlas.alpha_composite(vanilla(jar, "villager", f"profession_level/{level}"))
        faces = list(worker["worker_faces"](atlas, zombie=False))
        strip = Image.new("RGBA", (4 * 240, 400))
        for i, (_, yaw, pitch, top, height, scale) in enumerate(VIEWS):
            x = 249 + 210 * col
            foot = top + height - round(2.8 * scale)
            camera = pilot["Camera"](yaw, pitch, scale, (105, foot - top))
            model = pilot["render"](faces, (210, height), camera)
            shade = "#4b4036" if i == 4 else "#c9c3b5" if i == 0 else "#d8d4c9"
            draw.ellipse((x - 6 * scale, foot - scale, x + 6 * scale, foot + scale), fill=shade)
            sheet.paste(model, (x - 105, top), model)
            if i < 4:
                for target, k, row in ((strip, 10, 0), (native, 1, col)):
                    camera = pilot["Camera"](yaw, pitch, k, (12 * k, 37 * k))
                    tile = pilot["render"](faces, (24 * k, 40 * k), camera)
                    target.paste(tile, (i * 24 * k, row * 40 * k))
        strip.save(PREVIEW / f"{key}.png")
    native.save(PREVIEW / "native.png")
    sheet.save(PREVIEW.with_suffix(".png"))
    uv_sheet(texture)


def notes(client):
    command = f'python -I beatjap-world/tools/villager_plains.py --client-jar "{client}"'
    (PREVIEW / "README.md").write_text(f"""# 旧蓝布衫 · 平原成年村民离线预览

从工作树根目录运行，使用 Python 3.10 与 Pillow 12。中文预览使用微软雅黑。

```powershell
{command}
python -I beatjap-world/tools/villager_plains.py --no-preview
```

第一条生成正式资源与预览。第二条只按固定像素表重绘正式资源，无需客户端或其他模组。
唯一入包的图是 `{OUTPUT.relative_to(ROOT).as_posix()}`。
安装可选世界扩展的客户端会对所有平原类型成年村民显示此层，包括原版村庄和已有村民。

## 看图

- 上一级的 art-villager-plains.png 按职业分列。远看一行用较暗背景模拟院落中的明暗对比。
- 每个职业的透明分图从左到右依次为斜前、正面、侧面、背面，同一比例，每模型单位 10 像素。
- native.png 每模型单位 1 像素，行序为无业、农民、牧羊人、图书管理员、兵工匠、国军军需商。
- uv.png 只展开新绘的类型层。左图以 10 倍显示整张图，右图以 18 倍放大局部。

## 分层

1. 26.3 客户端 villager.png 提供脸、鼻子、脖颈和交叉手部。
2. type/plains.png 画内衫、外袍、袖子、裤脚与鞋。外袍正面从 (6,44) 起，末三行留空。
   横臂从 (40,38) 展开，袖口间透出底皮。袖筒与裤腿分别镜像共用贴图。
3. 原版农民、牧羊人、图书管理员及 beatjapgun 的国军军需商为 full 帽，兵工匠无帽声明。
   原版仅在职业无帽，或职业为 partial 且类型帽非 full 时保留类型帽。
   本层头、帽和帽檐全透明。职业层仍用完整模型绘制，保留帽饰、眼镜、围裙和挎包。
4. 无业不叠职业和等级。其他各列依次叠石、绿宝石、钻石、金、铁牌，位置为 (11,54) 起的 2×3 区域。

使用成年村民静止姿势、正交相机和固定面光。仅用于核对轮廓、UV 和遮挡。
自然村光照、行走动作及交易界面留待集成实机核对。
""", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT, help="预览读取的 26.3 客户端")
    parser.add_argument("--no-preview", action="store_true", help="只生成平原成年类型层")
    args = parser.parse_args()
    texture = plains()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    texture.save(OUTPUT)
    if not args.no_preview:
        PREVIEW.mkdir(parents=True, exist_ok=True)
        with ZipFile(args.client_jar) as jar:
            preview(jar, texture)
        notes(args.client_jar)


if __name__ == "__main__":
    main()
