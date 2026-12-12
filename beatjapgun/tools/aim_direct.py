"""直射瞄准界面。工作树根目录运行 python -I beatjapgun/tools/aim_direct.py。"""
from functools import cache
from io import BytesIO
import json
from pathlib import Path
from random import Random
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
TEXTURES = ROOT / "beatjapgun/src/main/resources/assets/beatjapgun/textures"
OUT = TEXTURES / "gui/aim/direct"
PREVIEW = ROOT / "_preview/art-aim-direct"
CACHE = ROOT.parents[1] / "_gradle-astra/caches/neoformruntime"
SITTING = ROOT.parents[1] / "_pm/out/build/code-full-332ee3b3/preview/emplacement-seated.png"
NEAR = Image.Resampling.NEAREST
NAMES = {
    "maxim_type24": "二四式马克沁",
    "type92_hmg": "九二式重机枪",
    "type94_37mm_at_gun": "九四式速射炮",
    "pak36": "三七战防炮",
}

INK, EDGE = "#111b21ed", "#f0f7f2bc"


def mechanical(round_top):
    image = Image.new("RGBA", (96, 64))
    d = ImageDraw.Draw(image)
    for shift, color in ((1, EDGE), (0, INK)):
        y = 31 + shift
        if round_top:
            d.arc((36-shift, 20-shift, 59+shift, 43+shift), 135, 405, fill=color)
        else:
            d.line((37+shift, 27, 37+shift, y, 23, y), color)
            d.line((58-shift, 27, 58-shift, y, 72, y), color)
        d.line((47+shift, 36, 47+shift, 49), color)
    d.rectangle((46, 30, 49, 33), fill=INK)
    d.rectangle((47, 31, 48, 32), fill=EDGE)
    return image


def optic(split):
    image = Image.new("RGBA", (160, 160))
    d = ImageDraw.Draw(image)
    d.ellipse((5, 5, 154, 154), outline=EDGE, width=2)
    d.ellipse((5, 5, 154, 154), outline=INK)
    for start, end in ([(12, 25), (32, 75)] if split else [(12, 75)]):
        for a, b in ((start, end), (159-end, 159-start)):
            d.line((a, 79, b, 79), INK)
            d.line((a, 80, b, 80), EDGE)
            d.line((79, a, 79, b), INK)
            d.line((80, a, 80, b), EDGE)
    d.rectangle((78, 78, 81, 81), fill=INK)
    d.rectangle((79, 79, 80, 80), fill=EDGE)
    return image


# 以下均为预览。只用本地客户端素材，模组目录只接收上面的透明层。
@cache
def vanilla(path):
    return Image.open(BytesIO(JAR.read(f"assets/minecraft/textures/{path}.png"))).convert("RGBA")


@cache
def block(name, light=1.0, mist=0):
    tint = {"oak_leaves": (112, 159, 69), "spruce_leaves": (81, 134, 109),
            "grass_block_top": (148, 193, 84), "short_grass": (148, 193, 84)}
    tile = vanilla("block/" + name).crop((0, 0, 16, 16))
    rgb = tuple(min(255, round(light*c)) for c in tint.get(name, (255, 255, 255)))
    tile = ImageChops.multiply(tile, Image.new("RGBA", tile.size, rgb))
    if mist:
        fog = Image.new("RGBA", tile.size, "#c1dafa")
        fog.putalpha(tile.getchannel("A"))
        tile = Image.blend(tile, fog, mist)
    return tile


def repeat(tile, w, h):
    strip = Image.new("RGBA", (w, h))
    for j in range(0, h, 16):
        for i in range(0, w, 16):
            strip.paste(tile, (i, j))
    return strip


def village(shade):
    """两个共用的透视布景。前景按方块投影，远景用带雾的树冠和屋檐。"""
    rng = Random(24092)
    sky = Image.open(SITTING).convert("RGB").crop((0, 0, 1280, 305))
    scene = sky.resize((1280, 720), NEAR)
    cx, horizon, focal, eye = 640, (307 if shade else 458), 795, 2.65

    def screen(x, y, z):
        return round(cx + x*focal/z), round(horizon + (eye-y)*focal/z)

    def face(tile, x, y, z, w, h):
        a, b = screen(x, y+h, z)
        c, d = screen(x+w, y, z)
        if c <= 0 or d <= 0 or a >= 1280 or b >= 720:
            return
        scaled = tile.resize((c-a, d-b), NEAR)
        scene.paste(scaled, (a, b), scaled)

    def plane(tile, rect, u, v, den):
        # 在裁剪区域内做逆透视采样。u、v、den 是屏幕坐标的一次式。
        x, y, r, b = rect
        x, y, r, b = max(x, 0), max(y, 0), min(1280, r), min(720, b)
        if x >= r or y >= b:
            return

        def local(abc):
            a, b, c = abc
            return a, b, c+a*(x-cx)+b*(y-horizon)

        k = local(den)[2]
        coeff = tuple(t/k for t in (*local(u), *local(v), *local(den)[:2]))
        part = tile.transform((r-x, b-y), Image.Transform.PERSPECTIVE, coeff, NEAR)
        scene.paste(part, (x, y), part)

    def box(x, y, z, w, h, depth, name, light=.84):
        # 正面、可见侧面和水平面。整数方块及半砖共用 16 像素贴图。
        end, top = z+depth, y+h
        left, right = x, x+w
        pts = [screen(a, b, c) for a in (left, right) for b in (y, top) for c in (z, end)]
        xs, ys = zip(*pts)
        rect = min(xs), min(ys), max(xs), max(ys)
        if max(xs) <= 0 or min(xs) >= 1280 or max(ys) <= 0 or min(ys) >= 720:
            return
        tw, th, td = round(w*16), round(h*16), round(depth*16)
        if right < 0 or left > 0:
            side = right if right < 0 else left
            plane(repeat(block(name, light*.74), td, th), rect,
                  (-16*z, 0, 16*focal*side), (16*(top-eye), 16*side, 0), (1, 0, 0))
        if top < eye or y > eye:
            level = top if top < eye else y
            bright = 1.12 if top < eye else .56
            plane(repeat(block(name, light*bright), tw, td), rect,
                  (16*(eye-level), -16*left, 0), (0, 16*end, -16*focal*(eye-level)), (0, 1, 0))
        face(repeat(block(name, light), tw, th), x, y, z, w, h)

    def tree(x, z, h, mist, name):
        leaf = block(name, .9, mist)
        face(repeat(block("oak_log", .68, mist), 16, 16*h), x, 0, z, 1, h)
        for j, span in enumerate((2, 2, 1, 1)):
            for i in range(-span, span+1):
                if abs(i) == span and j in (0, 3) and rng.random() < .4:
                    continue
                face(block(name, .62, mist), x+i, h-3+j, z-.5, 1, 1)
                face(leaf, x+i, h-3+j, z-1, 1, 1)

    # 远处的缓坡填满树冠下方与近景地平线之间的空隙。
    for i in range(-16, 16):
        slope = rng.choice((3, 4, 4, 5))
        face(repeat(block("oak_leaves", .81, .45), 48, slope*16), 3*i, 0, 45, 3, slope)
    for z, mist in ((80, .67), (52, .42), (35, .23)):
        for x in range(-z, z, 4):
            tree(x, z, rng.randint(3, 6)+int(abs(x)*.18), mist,
                 rng.choice(("oak_leaves", "spruce_leaves")))

    # 土路在草地间略微转弯，近处留出树荫。
    floor = Image.new("RGBA", (48*16, 36*16))
    for z in range(36):
        for x in range(-24, 24):
            distance = abs(x + (z//7 if not shade else 0))
            name = "grass_block_top"
            if distance <= 1 or (distance == 2 and rng.random() < .4):
                name = rng.choice(("dirt_path_top", "dirt_path_top", "coarse_dirt", "gravel"))
            dim = (x > 1 and z < 15) or (-5 <= x < 0 and 7 <= z < 10)
            floor.paste(block(name, .66 if dim else .96), ((x+24)*16, (35-z)*16))
    plane(floor, (0, horizon+1, 1280, 720), (16*eye, 384, 0),
          (0, 576, -16*focal*eye), (0, 1, 0))

    def lantern(x, y, z):
        box(x-.0625, y+.875, z, .125, .625, .125, "dark_oak_log")
        box(x-.3125, y, z, .625, 1, .625, "red_wool", .95)
        box(x-.3125, y+.125, z-.02, .625, .0625, .625, "orange_terracotta")
        box(x-.25, y-.125, z-.04, .5, .125, .5, "dark_oak_planks")
        box(x-.0625, y-.5, z+.125, .125, .375, .125, "red_wool")

    def house(x, z, w, height):
        box(x, 0, z, w, height, 4, "white_terracotta", .93)
        box(x, 0, z-.125, w, 1, 4, "stone_bricks")
        for i in range(1, w, 3):
            box(x+i, 1.5, z-.15, 1, 1.5, .25, "spruce_trapdoor", .7)
        for i in range(0, w+1, 3):
            box(x+i-.25, 0, z-.5, .5, height, .5, "spruce_log")
        box(x-.5, height-.5, z-.625, w+1, .5, 5, "spruce_planks", .65)
        box(x-.5, height, z-.5, w+1, 1, 5, "deepslate_tiles", .87)
        box(x-1, height, z-1, w+2, .5, 6, "polished_deepslate", .94)
        lantern(x+w-.75 if x < 0 else x+.75, height-1.9, z-.9)

    if shade:
        box(-12, 0, 16, 24, 5, 1, "stone_bricks", .51)
        box(-12, 4.5, 15.5, 24, .5, 2, "deepslate_bricks", .8)
        box(-12, 5, 16, 24, .5, 1, "deepslate_tiles")
        for x in (-7, -3, 2, 6):
            box(x, 0, 15.75, .5, 4.5, .5, "stripped_dark_oak_log")
        house(-11, 13, 6, 5)
        house(3.5, 12, 6, 5)
    else:
        box(-26, 0, 33, 52, 2, 1, "stone_bricks", .59)
        box(-26, 2, 32.75, 52, .5, 1.5, "deepslate_bricks", .86)
        box(-4, 0, 30, 6, 3, 2, "spruce_planks", .55)
        box(-4.5, 3, 29.5, 7, .5, 3, "deepslate_tiles")
        for i in (-4, -1, 1.5):
            box(i, 0, 29.75, .5, 3, .5, "spruce_log", .68)
        house(-13, 25, 9, 4)
        house(4, 22, 9, 5)
        tree(-4, 19, 6, .09, "oak_leaves")
        tree(6, 18, 8, .08, "spruce_leaves")
        house(-10, 12, 6, 5)

    for sign in (-1, 1):
        x = 4*sign
        for z in (11, 8, 5):
            for y in (.4, 1):
                box(x, y, z, .25, .25, 3, "spruce_planks")
            box(x-.125, 0, z, .5, 1.5, .5, "oak_log")
        box(x*1.5, 0, 9, 1, 7, 1, "oak_log")
        for j, w in enumerate((4, 5, 5)):
            box(x*1.5-w/2+.5, 4+j, 8-j, w, 1, 3, "oak_leaves", .72+j*.09)

    for i in range(130):
        z = 13-i*.05
        x = rng.choice((-1, 1))*rng.uniform(1.75, 3.7)
        plant = rng.choice(("short_grass",)*12 + ("poppy", "dandelion", "oxeye_daisy"))
        face(block(plant, .78 if x > 0 else .96), x-.5, 0, z, 1, 1)
    return scene



def unifont():
    index = json.loads((CACHE / "artifacts/minecraft_26.3_version_manifest.json").read_bytes())["assetIndex"]["id"]
    assets = json.loads((CACHE / f"assets/indexes/{index}.json").read_bytes())["objects"]
    key = assets["minecraft/font/unifont.zip"]["hash"]
    with ZipFile(CACHE / "assets/objects" / key[:2] / key) as font:
        rows = font.read(next(n for n in font.namelist() if n.endswith(".hex"))).splitlines()
    return {int(k, 16): bytes.fromhex(v) for k, v in (line.decode().split(":") for line in rows)}


def letters(text, hud=False):
    """使用缓存的原版点阵。以两倍逻辑像素排字，保留汉字笔画。"""
    glyphs = []
    for c in text:
        if hud and c == "｜":
            mask = Image.new("L", (8, 16))
            mask.paste(255, (3, 1, 5, 15))
            width = 8
        elif hud and c.isascii():
            x, y = (ord(c)%16)*8, (ord(c)//16)*8
            mask = vanilla("font/ascii").crop((x, y, x+8, y+8)).getchannel("A").resize((16, 16), NEAR)
            width = 8 if c == " " else 12
        else:
            bits = FONT[ord(c)]
            mask = Image.frombytes("1", (len(bits)//2, 16), bits).convert("L")
            width = mask.width
            if hud:
                left, _, right, _ = mask.getbbox()
                mask = mask.crop((left, 0, right, 16))
                width = mask.width + 2
        glyphs.append((mask, width))
    strip = Image.new("L", (sum(w for _, w in glyphs), 16))
    x = 0
    for mask, width in glyphs:
        strip.paste(mask, (x, 0))
        x += width
    return strip


def screenshot(background, texture, status, narrow, ammo):
    scale = 2 if narrow else 3
    w, h = (656, 500) if narrow else (1280, 720)
    frame = background
    if narrow:
        frame = frame.crop((168, 0, 1112, 720)).resize((w, h), NEAR)
    frame = frame.convert("RGBA")
    cx = w//2

    def paste(sprite, x, y):
        img = sprite.resize((sprite.width*scale, sprite.height*scale), NEAR)
        frame.alpha_composite(img, (cx+x*scale, h+y*scale))

    # 同一中心锚点，宽高等比。镜内只留一条动态状态文字。
    layer = texture.resize((texture.width*scale, texture.height*scale), NEAR)
    frame.alpha_composite(layer, (cx-layer.width//2, (h-layer.height)//2))
    mask = letters(status, True)
    mask = mask.resize((round(mask.width*scale/2), 8*scale), NEAR)
    left, y = cx-mask.width//2, h-84*scale
    frame.paste("#3f3f3f", (left+scale, y+scale), mask)
    frame.paste("white", (left, y), mask)

    def hud(name, x, y):
        paste(vanilla("gui/sprites/hud/" + name), x, y)

    hud("hotbar", -91, -22)
    hud("hotbar_selection", -92, -23)
    hud("experience_bar_background", -91, -29)
    for i in range(10):
        for name in ("heart/container", "heart/full"):
            hud(name, -91+8*i, -39)
        for name in ("food_empty", "food_full"):
            hud(name, 82-8*i, -39)
    paste(Image.open(TEXTURES / f"item/{ammo}.png").convert("RGBA").resize((16, 16), NEAR), -68, -19)
    for slot, name in [(3, "bread"), (6, "iron_pickaxe"), (7, "cooked_beef")]:
        paste(vanilla("item/" + name), -88+slot*20, -19)
    paste(vanilla("block/torch"), 72, -19)
    return frame.convert("RGB")


def sheet(shots):
    board = Image.new("RGB", (1792, 1656), "#171d20")
    d = ImageDraw.Draw(board)
    paper, gold, gray = "#f3eddc", "#d9ab72", "#b3c1bd"

    def title(x, y, text, color=paper, size=1, bold=False):
        mask = letters(text)
        mask = mask.resize((mask.width*size, 16*size), NEAR)
        board.paste(color, (x, y), mask)
        if bold:
            board.paste(color, (x+1, y), mask)

    d.rectangle((32, 28, 39, 75), fill=gold)
    title(58, 27, "阵位瞄准", paper, 3, True)
    title(290, 39, "重机枪与直射炮", gold, 2)
    title(1422, 31, "REGION MEMES   /   BEATJAPGUN    R5", gray)
    title(1422, 58, "合成预览    1280 × 720    界面缩放 3 倍", paper)
    d.line((32, 99, 1759, 99), "#505a5a")
    for i, (key, name) in enumerate(NAMES.items()):
        x, y = 32+(i%2)*874, 118+(i//2)*554
        title(x, y, f"0{i+1}", gold, 2, True)
        title(x+52, y, name, paper, 2, True)
        title(x+288, y+10, ("机械瞄具", "机械瞄具", "直射炮镜", "直射炮镜")[i], gray)
        title(x+770, y+10, "浅天" if i in (0, 3) else "暗墙", gold)
        d.rectangle((x-1, y+46, x+854, y+527), outline="#62665e")
        board.paste(shots[key, False].resize((854, 480), NEAR), (x, y+47))
    title(32, 1227, "窄窗对照", gold, 2, True)
    title(198, 1238, "656 × 500    界面缩放 2 倍    视野居中裁取", gray)
    title(1496, 1238, "同款切换明暗背景    等比显示", gray)
    for i, key in enumerate(NAMES):
        x = 32+i*437
        board.paste(shots[key, True].resize((416, 318), NEAR), (x, 1280))
        title(x, 1612, f"0{i+1}   {NAMES[key]}", paper)
    return board


def generate():
    OUT.mkdir(parents=True, exist_ok=True)
    PREVIEW.mkdir(parents=True, exist_ok=True)
    layers = [mechanical(False), mechanical(True), optic(True), optic(False)]
    for key, layer in zip(NAMES, layers):
        layer.save(OUT / f"{key}.png")

    scenes = [village(False), village(True)]
    shots = {}
    zh = json.loads((TEXTURES.parent / "lang/zh_cn.json").read_bytes())
    for i, key in enumerate(NAMES):
        texture = Image.open(OUT / f"{key}.png")
        ammo = "rifle_ammo" if i < 2 else "shell_37mm"
        for narrow in (False, True):
            dark = (i in (1, 2)) != narrow
            distance = "9" if narrow else "16"
            location = zh["emplaced.beatjapgun.distance"] % distance if dark else zh["emplaced.beatjapgun.range"]
            status = zh["emplaced.beatjapgun.status"] % (("186", "28", "1", "1")[i], location,
                                                       zh["emplaced.beatjapgun.ready"])
            frame = screenshot(scenes[dark], texture, status, narrow, ammo)
            shots[key, narrow] = frame
            suffix = "_narrow" if narrow else ""
            frame.save(PREVIEW / f"{key}{suffix}.png")
    sheet(shots).save(PREVIEW.with_suffix(".png"))
    print(PREVIEW.with_suffix(".png"))


if __name__ == "__main__":
    FONT = unifont()
    with ZipFile(CACHE / "artifacts/minecraft_26.3_client.jar") as JAR:
        generate()
