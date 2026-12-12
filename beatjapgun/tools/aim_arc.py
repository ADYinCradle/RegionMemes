"""曲射阵位界面美术。python -I beatjapgun/tools/aim_arc.py

六块左侧尺共用两种游标和两个中心标志。右侧水平镜像，文字由客户端排版。
预览专用场景用本地 26.3 方块、HUD 和字形合成，不写入资源包。
"""
import json
from functools import cache
from io import BytesIO
from math import sin
from pathlib import Path
from random import Random
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "beatjapgun/src/main/resources/assets/beatjapgun"
OUT = ASSETS / "textures/gui/aim/arc"
PREVIEW = ROOT / "_preview/art-aim-arc"
CACHE = ROOT.parents[1] / "_gradle-astra/caches/neoformruntime"
SEED = 8205
NEAREST = Image.Resampling.NEAREST

# 标题、左尺、预览背景、示例格数。格数只参与预览排字。
VIEWS = [
    ("民二十年式 82 迫击炮", "mortar", "village", 58),
    ("八九式掷弹筒", "light", "grove", 26),
    ("九二式步兵炮", "field", "wall", 42),
    ("没良心炮", "drum", "village", 22),
    ("四一式山炮", "mountain", "grove", 68),
    ("博福斯山炮", "mountain", "snow", 76),
    ("九六式十五榴", "heavy", "snow", 92),
    ("sFH 18 十五榴", "heavy", "wall", 86),
]

INK, EDGE, ALERT = "#111b21ed", "#f0f7f2bc", "#ff6955"


def rail(kind):
    # The slider moves between rows 36 and 60. The right rail mirrors the left.
    image = Image.new("RGBA", (48, 80))
    d = ImageDraw.Draw(image)
    step, length = {"light": (12, 4), "drum": (12, 7), "mortar": (6, 4),
                    "field": (6, 7), "mountain": (4, 4), "heavy": (4, 7)}[kind]
    for shift, color in ((1, EDGE), (0, INK)):
        d.line((24+shift, 36, 24+shift, 60), color)
        for y in range(36, 61, step):
            w = length + (3 if y in (36, 48, 60) else 0)
            d.line((24-w, y+shift, 24, y+shift), color)
    return image


def slider(over):
    image = Image.new("RGBA", (32, 12))
    d = ImageDraw.Draw(image)
    d.polygon(((16, 5), (22, 1), (22, 10), (16, 6)), fill=INK)
    d.polygon(((18, 5), (21, 3), (21, 8), (18, 6)), fill=ALERT if over else EDGE)
    return image


def mark(over):
    image = Image.new("RGBA", (36, 36))
    d = ImageDraw.Draw(image)
    # Leave the central vanilla crosshair unobstructed in both states.
    for x, dx in ((5, 1), (30, -1)):
        for y, dy in ((5, 1), (30, -1)):
            for shift, color in ((1, INK), (0, ALERT if over else EDGE)):
                if over:
                    d.line((x, y+shift, x+5*dx, y+5*dy+shift), color)
                else:
                    d.line((x+shift, y+5*dy, x+shift, y+shift, x+5*dx, y+shift), color)
    return image


def layers():
    result = {kind: rail(kind) for kind in dict.fromkeys(v[1] for v in VIEWS)}
    for over, state in enumerate(("normal", "over")):
        result["slide_"+state] = slider(over)
        result["mark_"+state] = mark(over)
    return result


# 以下只用于合成预览。方块、字形和快捷栏均由 26.3 缓存读取。
COPPER, BRASS, CREAM, FLARE = "#a47142", "#e1af64", "#fff0c5", "#ff9b6b"


@cache
def texture(name):
    data = client.read(f"assets/minecraft/textures/{name}.png")
    return Image.open(BytesIO(data)).convert("RGBA")


@cache
def block(name, face, light, haze, winter):
    side = face == "front"
    tint = None
    if name == "grass":
        name = "grass_block_side" if face != "top" else "grass_block_top"
    if name.endswith("_log") and face == "top":
        name += "_top"
    if name in ("grass_block_top", "short_grass", "fern"):
        tint = (153, 197, 86)
    if name in ("oak_leaves", "spruce_leaves"):
        tint = (110, 166, 69) if name == "oak_leaves" else (93, 145, 114)
    img = texture("block/"+name).crop((0, 0, 16, 16))
    if tint:
        img = ImageChops.multiply(img, Image.new("RGBA", img.size, tint))
    if name == "grass_block_side":
        overlay = texture("block/grass_block_side_overlay")
        img.alpha_composite(ImageChops.multiply(overlay, Image.new("RGBA", img.size, (153, 197, 86))))
    sun = (1 if face == "top" else .81 if side else .65) * light
    if name == "lantern":
        sun = 1.15
    alpha = img.getchannel("A")
    img = img.convert("RGB").point(lambda c: c*sun)
    if haze:
        sky = (204, 222, 242) if winter else (179, 210, 249)
        img = Image.blend(img, Image.new("RGB", img.size, sky), haze / 100)
    img.putalpha(alpha)
    return img


def landscape(scene):
    """摆放预览用的体素场景。地面为 y=0，沿街道向远处看。"""
    rng = Random(SEED + ["grove", "snow", "wall", "village", "sky"].index(scene))
    cells, shade = {}, {}
    snow = scene == "snow"
    trees = []
    for z in range(3, 73):
        for x in range(-z-3, z+4):
            path = abs(x - 2*sin(z*.24) + 1) < rng.uniform(1.6, 2.4)
            high = int(max(0, min((abs(x)-4)*.5, (z-10)*.22)
                           + 1.7*sin(x*.4) + 1.4*sin(z*.6))) if abs(x)>5 else 0
            if z > 37:
                high += int((z-37)*(.36+.16*sin(x*.21)+.1*sin(x*.48)))
            if scene == "sky":
                high //= 4
            land = "snow" if snow else "grass"
            if path and z < 34:
                land = rng.choice(["gravel", "andesite", "cobblestone"] if scene == "wall"
                                  else ["dirt_path_top"]*6 + ["coarse_dirt", "gravel"])
            for y in range(high-3, high):
                cells[x, y, z] = "dirt"
            cells[x, high-1, z] = land
            if path:
                continue
            if rng.random() < .32:
                cells[x, high, z] = rng.choice(["fern"]*3 if snow else
                    ["short_grass"]*10 + ["fern"]*3 + ["oxeye_daisy", "cornflower", "poppy"])
            density = .055 if scene == "grove" else .018
            if (z > 22 or abs(x)>6) and rng.random() < density:
                trees.append((x, high, z))
    trees.extend([(-5, 0, 10), (6, 0, 14), (-4, 0, 21), (3, 0, 32)])
    if scene == "sky":
        trees = [(x, y, z) for x, y, z in trees if abs(x)>z*.60 or z>48]
    if scene == "village":
        cells[0, -1, 12] = cells[0, -1, 13] = "dirt_path_top"
    if scene == "grove":
        trees.extend([(3, 0, 8), (-3, 0, 15), (4, 0, 19), (0, 0, 25)])
    for x, y, z in trees:
        pine = snow or scene == "grove" or z>38
        log, leaves = ("spruce_log", "spruce_leaves") if pine else ("oak_log", "oak_leaves")
        h = rng.randrange(7, 12) if pine else rng.randrange(5, 8)
        for i in range(h):
            cells[x, y+i, z] = log
        rings = [0, 1, 2, 1, 2, 3, 1, 2] if pine else [1, 2, 2, 2]
        for i, radius in enumerate(rings[:h-2]):
            for a in range(x-radius, x+radius+1):
                for c in range(z-radius, z+radius+1):
                    if radius and abs(a-x)+abs(c-z) >= radius*2 and rng.random()<.92:
                        continue
                    pos = (a, y+h-i, c)
                    cells.setdefault(pos, leaves)
                    shade[a, c] = .73
    if scene in ("village", "snow"):
        # 木柱、白墙、瓦檐和临街的小田。
        for start, z in ((2, 21), (-14, 29)):
            for x in range(start, start+11):
                for c in range(z, z+7):
                    for y in range(12):
                        cells.pop((x, y, c), None)
                    for y in range(5):
                        material = "white_terracotta"
                        if (x-start) in (0, 4, 7, 10) or y == 4:
                            material = "dark_oak_log"
                        elif y == 0:
                            material = "stone_bricks"
                        elif (x-start) in (5, 6):
                            material = "dark_oak_planks"
                        elif y in (2, 3):
                            material = "spruce_trapdoor"
                        cells[x, y, c] = material
            for r in range(5):
                for x in range(start-1, start+12):
                    for c in (z-1+r, z+7-r):
                        cells[x, 5+r, c] = "snow" if snow else "deepslate_tiles"
                        if r == 0 and (x-start)%3 == 0:
                            cells[x, 4, c] = "lantern"
            for x in range(start, start+11):
                for c in range(z-5, z-1):
                    cells[x, -1, c] = "snow" if snow else "farmland"
                    if not snow:
                        cells[x, 0, c] = "wheat_stage7"
    if scene == "wall":
        for x in range(-18, 19):
            for y in range(7 + (abs(x)%5 == 0)):
                stone = rng.choice(["stone_bricks"]*6+["mossy_stone_bricks", "cracked_stone_bricks"])
                cells[x, y, 14] = "deepslate_tiles" if y == 6 else stone
                if x%5 == 0:
                    cells[x, y, 13] = "polished_deepslate"
                if y == 5 and x%5 == 0:
                    cells[x, y, 12] = "lantern"
            if abs(x)>2:
                for z in range(10, 13):
                    if rng.random()<.68:
                        cells[x, 0, z] = "oak_leaves"
        for x in (-2, 2):
            cells[x, 0, 13] = "mossy_cobblestone"
    return cells, shade


def backdrop(scene, size):
    """用方块面纹理做透视合成，窄窗沿用相同的垂直视场。"""
    w, h = size
    winter = scene == "snow"
    sky = "#bad6f4" if winter else "#b6d6fb" if scene == "sky" else "#91c1fc"
    canvas = Image.new("RGB", size, sky)
    pen = ImageDraw.Draw(canvas)
    for x, y, width in ((.08,.09,.27), (.22,.06,.18), (.58,.14,.41), (.7,.11,.2), (.42,.19,.14),
                        (.1,.37,.19), (.23,.34,.19), (.53,.44,.34), (.67,.41,.25)):
        xx, yy = round(w*x), round(h*y)
        end = xx+round(w*width)
        pen.rectangle((xx, yy, end, yy+h//34), "#d5e6f8")
        pen.rectangle((xx, yy, end, yy+h//85), "#f6fafc")
    cells, shade = landscape(scene)
    ox, oy = w/2, h*{"village":.31, "snow":.35, "wall":.44, "grove":.29, "sky":.78}[scene]
    f = .91*h
    eye = 2.6 if scene!="wall" else 2
    plants = {"poppy", "oxeye_daisy", "fern", "short_grass", "cornflower", "wheat_stage7", "lantern"}

    # 用面所在的平面求逆映射，只采样可见矩形内的纹素。
    def surface(tile, a, b, z, horizontal):
        u, v = (a, a+1) if horizontal else (a, a)
        t, s = (b, b) if horizontal else (b, b+1)
        left = max(0, int(ox + min(u*f/z, u*f/(z+1))))
        right = min(w, int(ox + max(v*f/z, v*f/(z+1)))+1)
        top = max(0, int(oy + min(t*f/z, t*f/(z+1))))
        bottom = min(h, int(oy + max(s*f/z, s*f/(z+1)))+1)
        if left >= right or top >= bottom:
            return
        x0, y0 = left-ox, top-oy
        if horizontal:
            coeff = (b, -a, b*x0-a*y0, 0, z+1, (z+1)*y0-b*f, 0, 1)
            divisor = y0
        else:
            coeff = (-z, 0, a*f-z*x0, -b, a, a*y0-b*x0, 1, 0)
            divisor = x0
        matrix = [n*(16 if i<6 else 1)/divisor for i, n in enumerate(coeff)]
        face = tile.transform((right-left, bottom-top), Image.Transform.PERSPECTIVE, matrix)
        canvas.paste(face, (left, top), face)

    def solid(x, y, z):
        return (x, y, z) in cells and cells[x, y, z] not in plants

    for x, y, z in sorted(cells, key=lambda p: (-p[2], -abs(p[0]), -abs(p[1]-eye))):
        a, b = x-.5, eye-y-1
        if abs(x)-.5 > w*(z+1)/(2*f) or oy+b*f/(z+1)>h or oy+(b+1)*f/(z+1)<0:
            continue
        name = cells[x, y, z]
        mist = min(86, max(0, (z-14)//3*5))
        light = shade.get((x, z), 1) if y <= 1 else 1
        if scene == "wall" and z <= 14:
            light *= .55 if y>0 else .69
        if scene == "grove":
            light *= .72
        def tile(face):
            return block(name, face, light, mist, winter)
        if name not in plants:
            if b>0 and not solid(x, y+1, z):
                surface(tile("top"), a, b, z, True)
            if b+1<0 and not solid(x, y-1, z):
                surface(tile("bottom"), a, b+1, z, True)
            if x and not solid(x-1 if x>0 else x+1, y, z):
                surface(tile("side"), a if x>0 else a+1, b, z, False)
        if name in plants or not solid(x, y, z-1):
            scale = f / (z+.5 if name in plants else z)
            l, t = round(ox+a*scale), round(oy+b*scale)
            r, bot = round(ox+(a+1)*scale), round(oy+(b+1)*scale)
            face = tile("front").resize((r-l, bot-t), NEAREST)
            canvas.paste(face, (l, t), face)
    return canvas


def font():
    files = CACHE / "assets"
    index = json.loads((files / "indexes/34.json").read_bytes())
    key = index["objects"]["minecraft/font/unifont.zip"]["hash"]
    with ZipFile(files / "objects" / key[:2] / key) as archive:
        data = archive.read(next(name for name in archive.namelist() if name.endswith(".hex")))
    return {int(k, 16): bytes.fromhex(v.decode()) for k, v in
            (row.split(b":") for row in data.splitlines())}


@cache
def letter(char):
    n = ord(char)
    if char == " ":
        return Image.new("L", (8, 16))
    if n < 127:
        x, y = n%16*8, n//16*8
        glyph = texture("font/ascii").getchannel("A").crop((x, y, x+8, y+8))
        width = glyph.getbbox()[2]
        return glyph.crop((0, 0, width+1, 8)).resize((2*width+2, 16), NEAREST)
    bits = glyphs[n]
    width = len(bits)//2
    glyph = Image.frombytes("1", (width, 16), bits).convert("L")
    if char == "｜":
        glyph = glyph.crop((5, 0, 11, 16))
    return glyph.crop((0, 0, glyph.width+2, 16))


def label(img, x, y, text, height, color=CREAM, align="left", shadow=0):
    chars = [letter(c) for c in text]
    mask = Image.new("L", (sum(g.width for g in chars), 16))
    offset = 0
    for glyph in chars:
        mask.paste(glyph, (offset, 0))
        offset += glyph.width
    mask = mask.resize((round(mask.width*height/16), height), NEAREST)
    x -= {"left": 0, "center": mask.width//2, "right": mask.width}[align]
    if shadow:
        img.paste("#373737", (x+shadow, y+shadow), mask)
    img.paste(color, (x, y), mask)


def scaled(sprite, scale):
    return sprite.resize((sprite.width*scale, sprite.height*scale), NEAREST)


def compose(world, art, view, over, scale):
    img = world.copy()
    name, kind, scene, distance = VIEWS[view]
    w, h = img.size
    cx, cy = w//2, h//2
    state = "over" if over else "normal"
    def put(sprite, x, y):
        tile = scaled(sprite, scale)
        img.paste(tile, (x, y), tile)

    def pair(sprite, x, y):
        put(sprite, cx+x*scale, cy+y*scale)
        put(ImageOps.mirror(sprite), cx-(x+sprite.width)*scale, cy+y*scale)

    pair(art[kind], -96, -48)
    # 美术示例位置，无游戏计算。
    dy = -12 if over else (0, -7, -6, 0, -10, -5, -12, -4)[view]
    pair(art["slide_"+state], -86, dy-6)
    put(art["mark_"+state], cx-18*scale, cy-18*scale)

    def hud(key):
        return texture("gui/sprites/hud/"+key)

    cross = scaled(hud("crosshair"), scale)
    pos = (cx-cross.width//2, cy-cross.height//2)
    rect = (*pos, pos[0]+cross.width, pos[1]+cross.height)
    img.paste(ImageOps.invert(img.crop(rect)), pos, cross)
    for n in range(10):
        for heart, food in (("container", "empty"), ("full", "full")):
            put(hud("heart/"+heart), cx+(-91+n*8)*scale, h-39*scale)
            put(hud("food_"+food), cx+(82-n*8)*scale, h-39*scale)
    put(hud("experience_bar_background"), cx-91*scale, h-29*scale)
    put(hud("hotbar"), cx-91*scale, h-22*scale)
    put(hud("hotbar_selection"), cx-92*scale, h-23*scale)
    impact = lang["range"] if over else lang["distance"] % distance
    status = lang["status"] % (1, impact, lang["ready"])
    label(img, cx, h-84*scale, status, scale*8, "#ffffff", "center", scale)
    return img


def sheet(views, narrow):
    """八个阵位与窄窗。右下角是同一组截图的局部，方便审阅描边。"""
    paper, quiet = "#202524", "#b6bcae"
    board = Image.new("RGB", (1392, 2400), paper)
    d = ImageDraw.Draw(board)
    d.rectangle((0, 0, 1391, 7), COPPER)
    d.rectangle((40, 40, 47, 87), BRASS)
    label(board, 68, 40, "曲射阵位", 48)
    label(board, 322, 56, "落点与超程", 32, BRASS)
    label(board, 1352, 34, "RegionMemes   /   第五批", 16, quiet, "right")
    label(board, 1352, 68, "界面合成预览   1280 × 720", 16, CREAM, "right")
    for index, (img, over, scale) in enumerate(views):
        x = 40 + index%2*672
        y = 122 + index//2*432
        d.line((x, y, x+639, y), "#535c56", 2)
        label(board, x, y+15, VIEWS[index][0], 24)
        tag = ("超程" if over else "正常") + f"   /   {scale} 倍"
        label(board, x+640, y+19, tag, 16, FLARE if over else BRASS, "right")
        board.paste(img.resize((640, 360), Image.Resampling.BOX), (x, y+54))
    board.paste(narrow, (40, 1860))
    x = 736
    d.rectangle((x, 1860, x+615, 1863), COPPER)
    label(board, x, 1890, "窄窗与标志细节", 32)
    label(board, x, 1948, "左图   656 × 500   /   2 倍   /   九六式十五榴", 16, quiet)
    for i, idx in enumerate((0, 4)):
        xx = x+i*316
        img, over, scale = views[idx]
        box = (640-36*scale, 360-30*scale, 640+36*scale, 360+22*scale)
        board.paste(img.crop(box).resize((288, 208), NEAREST), (xx, 2004))
        label(board, xx, 2236, ("超程   红色斜线" if over else "正常   四角细线"), 24,
              FLARE if over else BRASS)
    d.line((x, 2290, x+615, 2290), "#535c56", 2)
    label(board, x, 2310, "左右侧尺对称，中央保留原版准星。", 16, quiet)
    label(board, x, 2342, "文字随游戏状态变化，快捷栏上方留空。", 16, quiet)
    board.save(PREVIEW.with_suffix(".png"))


def preview(art):
    worlds = {name: backdrop(name, (1280, 720)) for name in ("village", "grove", "snow", "wall", "sky")}
    views = []
    for i, (_, kind, scene, _) in enumerate(VIEWS):
        scale = (3, 3, 2, 3, 3, 2, 3, 3)[i]
        for over in (False, True):
            world = worlds["sky"] if over and i in (0, 3, 5) else worlds[scene]
            img = compose(world, art, i, over, scale)
            state = "over" if over else "normal"
            img.save(PREVIEW / f"{i+1:02}_{kind}_{state}_{scale}x.png")
            if over == (i in (1, 3, 4, 7)):
                views.append((img, over, scale))
    narrow = backdrop("grove", (656, 500))
    for over in (False, True):
        sample = compose(narrow, art, 6, over, 2)
        sample.save(PREVIEW / ("narrow_over_2x.png" if over else "narrow_normal_2x.png"))
        if not over:
            sheet(views, sample)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    PREVIEW.mkdir(parents=True, exist_ok=True)
    art = layers()
    for key, image in art.items():
        image.save(OUT / f"{key}.png")
    zh = json.loads((ASSETS / "lang/zh_cn.json").read_bytes())
    lang = {key: zh["emplaced.beatjapgun."+key] for key in ("status", "distance", "range", "ready")}
    glyphs = font()
    with ZipFile(CACHE / "artifacts/minecraft_26.3_client.jar") as client:
        preview(art)
