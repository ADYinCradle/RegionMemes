"""从工作树根目录运行 python -I beatjapgun/tools/quartermaster_assets.py。"""

import json
from io import BytesIO
from pathlib import Path
from random import Random
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageDraw


# 只取兵工匠的原版 UV、模型和绘图函数，不运行其生成入口。
WORKER = run_path(str(Path(__file__).with_name("arsenal_worker_assets.py")))
PILOT = WORKER["PILOT"]
PREVIEW = WORKER["ROOT"] / "_preview/art-quartermaster.png"
palette = PILOT["palette"]
COLORS = (
    PILOT["FABRIC"]["central"]
    | palette("34", "828356 989861")
    | palette("Bokn", "2a3f9a f4f4f0 292e2c 20212a")  # 帽徽、帽檐和笔杆
    | palette("rR", "973d3a cd6753")         # 领章、账簿包脊
    | palette("dmlh", "402e25 684531 925f3d b18255")  # 皮边、袋盖
    | palette("stT", "726047 a79065 cab487")          # 旧帆布
    | palette("pPg", "c8aa76 f1e0ba e6bb66")          # 纸页、黄铜
)
FADED = (
    COLORS | palette("01234", "333829 494f38 5c6446 727a52 8c9063")
    | palette("BorR", "303e70 cbc7a6 753c31 a25342")
    | palette("dmlh", "392d24 584332 805b3f 99744f")
    | palette("stTpPg", "63573f 93805c b09d74 b09970 d6c9a1 c69e5d")
)

# 帽檐到眉毛留出一行。脸、鼻子和帽圈均不着色。
CAP = {
    "top": """
        12223321 23334332 34333332 34333222
        33332222 33222222 23222221 12222211
    """,
    "front": "23344332 334Bo322 233BB221 1kkkkkk1",
    "right": "12223332 23333333 22222222 1111111k",
    "left": "23333221 33333222 22222221 k1111111",
    "back": "12233221 23333322 22222221 11111111",
}

# 从左肩绕至右髋。账簿横跨正面和右侧，避开正面右半的原版等级章。
COAT = {
    "top": "43222Tt2 33222st2 332222ts 332222ts 332222ts 432223ts",
    "front": """
        43r00rTs
        3rR11Rts
        32321Tt1
        3332Tts1
        211Tts22
        32Tts121
        2Tts2221
        Tts21221
        ts221211
        lllggllm
        ddgddmmd
        PPnr2111
        ppnr2211
        hhng2211
        llnm1211
        lmlm1211
        mmmd1210
        ddd01110
        12100110
        010..000
    """,
    "right": """
        233333
        233332
        223322
        122222
        122221
        122211
        112211
        ts2212
        stt22t
        mhtlll
        dmmddd
        1mdrPP
        1mhrpp
        1mhhhh
        1mlmdl
        1mlmgl
        1dmlmm
        11dddd
        112211
        001110
    """,
    "left": """
        332223
        322222
        222221
        222211
        122211
        122211
        112211
        212211
        112111
        mllmlm
        dmmdmd
        112211
        122211
        122121
        122121
        112211
        112211
        112111
        012111
        001100
    """,
    "back": """
        3tT33333
        3sTt2332
        22sTt222
        222stt22
        3222stt2
        32221stt
        222221st
        1222121s
        11221211
        mllmlllm
        dmmdmmdm
        22211221
        22211221
        12211221
        12211211
        12tt1211
        12st1211
        11211211
        01110110
        000..000
    """,
}

SLEEVE = {
    "top": "2332 3433 3332 3222",
    "front": "3432 3322 3221 2221 2211 1221 1222 1122",
    "right": "3333 2333 2222 2212 2tt2 2st2 1221 1111",
    "back": "2322 3322 2222 2212 2211 2211 1211 1111",
    "left": "2222 2221 2211 2111 2111 1111 1111 1111",
}
FOLDED = {
    "front": "23T..t32 22t..t22 2s...s21 10....01",
    "bottom": "10....01 2s....s1 22T..t21 22t..t21",
    "top": "11s..s11 22t..t21 32T..T22 22t..t22",
    "back": "22t..t22 21t..t21 11s..s11 110..011",
}
FRAYED = {
    "right": "1tt1 tsst s..s ....",
    "front": "12tt ttss s..1 ...0",
    "left": "1tt1 ssst .s.s ...s",
    "back": "11t1 tstt s.s. ..s.",
}


def profession_layer(zombie):
    image = Image.new("RGBA", (64, 64))
    swatches = FADED if zombie else COLORS
    colors = {key: (*bytes.fromhex(value[1:]), 255) for key, value in swatches.items()}
    colors["."] = (0, 0, 0, 0)

    def paint(part, face, grid, at=(0, 0)):
        WORKER["paint"](image, part, face, grid, colors, at)

    arm = "zombie_arm" if zombie else "arm"
    for part, faces in (("hat", CAP), ("jacket", COAT), (arm, SLEEVE)):
        for face, grid in faces.items():
            paint(part, face, grid)
    if zombie:
        # 平举臂长 12 像素，最后两行和末端面留给原版手部。
        for face, grid in FRAYED.items():
            paint(arm, face, grid, (0, 6))
        paint(arm, "right", "1. 10", (1, 3))
        paint("hat", "right", "1s 1.", (1, 2))
        paint("jacket", "front", "1.1 0.0 ... ...", (4, 16))
        paint("jacket", "right", "10. 0.. ...", (0, 17))
        paint("jacket", "left", "s1.1 s1.0 01.. .0.. ....", (1, 15))
        paint("jacket", "back", "21. 1.. 0.1", (1, 11))
        paint("jacket", "back", "1.210 ..110 ..0.. .....", (3, 16))
    else:
        paint(arm, "bottom", "1122 1222 1221 1111")
        for face, grid in FOLDED.items():
            paint("folded_arms", face, grid)
    return image


def model(atlas, zombie):
    if not zombie:
        return list(WORKER["worker_faces"](atlas, False))

    # 沿用兵工匠的僵尸村民尺寸，仅把预览的双臂从 80° 调到水平。
    box = WORKER["box"]
    return [
        *box(atlas, "head", (-4, 24, -4)),
        *box(atlas, "hat", (-4, 24, -4), inflate=0.5),
        *box(atlas, "nose", (-1, 23, -6)),
        *box(atlas, "body", (-4, 12, -3)),
        *box(atlas, "jacket", (-4, 4, -3), inflate=0.05),
        *box(atlas, "leg", (-4, 0, -2)),
        *box(atlas, "leg", (0, 0, -2), mirror=True),
        *box(atlas, "zombie_arm", (-8, 12, -2), pivot=(-5, 22, 0), pitch=90),
        *box(atlas, "zombie_arm", (4, 12, -2), mirror=True, pivot=(5, 22, 0), pitch=90),
    ]


def warehouse(jar):
    """预览专用。用本机客户端的方块贴图拼出库房和门前空地。"""
    scene = Image.new("RGB", (240, 76))
    rng = Random(8)

    def block(name):
        path = f"assets/minecraft/textures/block/{name}.png"
        with Image.open(BytesIO(jar.read(path))) as source:
            return source.convert("RGBA").crop((0, 0, 16, 16))

    wall = block("white_terracotta")
    stone = block("stone_bricks")
    timber = block("stripped_spruce_log")
    planks = block("spruce_planks")
    dirt = block("dirt_path_top").resize((16, 5), Image.Resampling.NEAREST)
    for x in range(0, 240, 16):
        for y in (6, 22, 38):
            scene.paste(wall, (x, y))
        scene.paste(stone, (x, 50))
        scene.paste(planks, (x, -8))
    for x in (0, 56, 96, 136, 176, 232):
        for y in (5, 21, 37):
            scene.paste(timber.crop((0, 0, 8, 16)), (x, y))
    for y, half in ((26, "top"), (42, "bottom")):
        door = block("spruce_door_" + half)
        scene.paste(door, (104, y))
        scene.paste(door.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (120, y))
    for x in (104, 120):
        scene.paste(planks, (x, 10))
        scene.paste(planks.crop((0, 0, 16, 2)), (x, 8))
    for y in range(58, 76, 5):
        for x in range(-rng.randrange(16), 240, 16):
            scene.paste(dirt, (x, y))
    shade = ImageDraw.Draw(scene, "RGBA")
    shade.rectangle((0, 7, 239, 10), fill="#30232247")
    shade.rectangle((0, 58, 239, 59), fill="#34241454")
    for x in (0, 224):
        scene.paste(block("barrel_side"), (x, 44))
        shade.rectangle((x, 60, x + 15, 61), fill="#34241454")
    lamp = block("lantern")
    chain = lamp.crop((11, 1, 14, 5))
    body = lamp.crop((0, 0, 6, 9))
    for x in (60, 180):
        scene.paste(chain, (x - 1, 7), chain)
        scene.paste(body, (x - 3, 11), body)
    # 压低远景对比度，使侧身的背带、笔杆与相邻木纹分开。
    scene = Image.blend(scene, Image.new("RGB", scene.size, "#e7ddc4"), 0.34)
    return scene.resize((1440, 456), Image.Resampling.NEAREST)


def preview_sheet(jar, layers):
    scene = warehouse(jar)
    sheet = Image.new("RGB", (1440, 1280), "#f2eee1")
    draw = ImageDraw.Draw(sheet)
    dark, gold, paper = "#24332e", "#e4be74", "#f5f1e2"

    def label(x, y, title, size, color=dark, bold=False, anchor="mm"):
        draw.text((x, y), title, fill=color, font=PILOT["font"](size, bold), anchor=anchor)

    draw.rectangle((0, 0, 1439, 599), fill=dark)
    draw.rectangle((34, 26, 41, 61), fill=gold)
    label(59, 41, "国军军需商", 35, paper, True, "lm")
    label(259, 45, "村民职业外观", 21, gold, anchor="lm")
    label(1404, 44, "Minecraft 26.3    /    beatjapgun:quartermaster", 20, paper, anchor="rm")
    draw.rectangle((0, 600, 1439, 647), fill="#dad8c8")
    draw.rectangle((0, 964, 1439, 1279), fill="#e8e6d9")
    label(85, 622, "平原 · 新手", 18, "#56614f")
    views = (("正面", 0, 0), ("右侧", -90, 0), ("背面", 180, 0),
             ("左侧", 90, 0), ("斜前方", -38, 10))
    for j, (name, _, _) in enumerate(views):
        label(294 + j * 254, 622, name, 19, bold=True)

    for row, (entity, layer) in enumerate(layers.items()):
        zombie = entity == "zombie_villager"
        y = 648 + row * 316
        label(85, y + 156, "僵尸村民" if zombie else "村民", 24, bold=True)
        draw.rectangle((60, y + 188, 110, y + 191), fill="#a17c47")
        texture = WORKER["vanilla_texture"]
        base = texture(jar, entity, entity)
        base.alpha_composite(texture(jar, entity, "type/plains"))
        badge = texture(jar, entity, "profession_level/stone")
        with Image.open(WORKER["TEXTURES"] / entity / "profession/arsenal_worker.png") as src:
            worker = src.convert("RGBA")
        for col, (name, profession) in enumerate((("军需商", layer), ("兵工匠", worker))):
            atlas = Image.alpha_composite(base, profession)
            atlas.alpha_composite(badge)
            faces = model(atlas, zombie)
            x = (216, 516, 924, 1224)[2 * row + col]
            label(x, 570, name, 22, gold if col == 0 else paper, True)
            ImageDraw.Draw(scene, "RGBA").ellipse((x - 84, 389, x + 84, 425), "#2a1b1770")
            camera = PILOT["Camera"](26 if col else -26, 8, 10, (145, 407))
            figure = PILOT["render"](faces, (290, 456), camera)
            scene.paste(figure, (x - 145, 0), figure)
            if col == 0:
                for j, (_, yaw, pitch) in enumerate(views):
                    cx = 294 + 254 * j
                    draw.ellipse((cx - 54, y + 290, cx + 54, y + 301), fill="#cdcab9")
                    camera = PILOT["Camera"](yaw, pitch, 8, (127, 295))
                    figure = PILOT["render"](faces, (254, 316), camera)
                    sheet.paste(figure, (cx - 127, y), figure)
    sheet.paste(scene, (0, 88))
    return sheet


def main():
    layers = {entity: profession_layer(entity == "zombie_villager") for entity in WORKER["ENTITIES"]}
    with ZipFile(WORKER["CLIENT_JAR"]) as jar:
        sheet = preview_sheet(jar, layers)
        for entity, layer in layers.items():
            path = WORKER["TEXTURES"] / entity / "profession/quartermaster.png"
            layer.save(path)
            # 与原版图书管理员相同，完整的职业帽要隐藏群系帽饰。
            source = f"assets/minecraft/textures/entity/{entity}/profession/librarian.png.mcmeta"
            meta = json.loads(jar.read(source))
            path.with_suffix(".png.mcmeta").write_text(json.dumps(meta, indent=4) + "\n", encoding="utf-8")
    PREVIEW.parent.mkdir(exist_ok=True)
    sheet.save(PREVIEW)
    print(PREVIEW)


if __name__ == "__main__":
    main()
