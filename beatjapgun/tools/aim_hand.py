"""手持瞄准图层。python -I beatjapgun/tools/aim_hand.py --preview 同时生成合成样张。"""
import argparse
import json
import random
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[2]
TEXTURES = ROOT / "beatjapgun/src/main/resources/assets/beatjapgun/textures"
OUTPUT = TEXTURES / "gui/aim/hand"
PREVIEW = ROOT / "_preview/art-aim-hand"
RADIUS = 80
TAB = (52, -60)
INK, EDGE = "#111b21ed", "#f0f7f2bc"


def iron_sight():
    image = Image.new("RGBA", (49, 17))
    d = ImageDraw.Draw(image)
    for sign in (-1, 1):
        x = 24 + sign * 6
        d.line((x - sign, 3, x - sign, 7, x + sign * 9, 7), EDGE)
        d.line((x, 3, x, 6, x + sign * 9, 6), INK)
    d.line((25, 10, 25, 15), EDGE)
    d.line((24, 10, 24, 15), INK)
    d.rectangle((23, 5, 25, 7), outline=INK)
    return image


def scope_rim():
    image = Image.new("RGBA", (161, 161))
    d = ImageDraw.Draw(image)
    d.ellipse((5, 5, 155, 155), outline=EDGE, width=2)
    d.ellipse((5, 5, 155, 155), outline=INK)
    return image


def scope_lines():
    image = Image.new("RGBA", (161, 161))
    d = ImageDraw.Draw(image)
    for sign in (-1, 1):
        for shift, color in ((1, EDGE), (0, INK)):
            d.line((80 + sign * 4, 80 + shift, 80 + sign * 67, 80 + shift), color)
            d.line((80 + shift, 80 + sign * 4, 80 + shift, 80 + sign * 67), color)
    d.rectangle((79, 79, 81, 81), outline=INK)
    return image


# 以下仅用于预览，底图、界面精灵、字体均不写进模组。
CACHE = ROOT.parents[1] / "_gradle-astra/caches/neoformruntime"
SHOTS = ROOT.parents[1] / "_pm/out/build/code-full-332ee3b3/preview"
FARM = ROOT / "beatjap/src/main/resources/assets/beatjap/textures/block"
NEAREST = Image.Resampling.NEAREST


def mc(jar, name):
    return Image.open(BytesIO(jar.read(f"assets/minecraft/textures/{name}.png"))).convert("RGBA")


def courtyard(jar, dark):
    """同一视口绘制两种光照背景。按远近叠放方块，地面和侧面做透视投影。"""
    rng = random.Random(332)
    horizon = 358 if dark else 542
    eye, focus = 1.62, 630
    sky = Image.open(SHOTS / "emplacement-seated.png").crop((0, 0, 1280, 310))
    view = Image.new("RGB", (1280, 720), "#688d45")
    view.paste(sky.resize((1280, horizon)), (0, 0))

    @lru_cache(None)
    def tile(name, shade=100):
        if name.startswith("farm_"):
            a = Image.open(FARM / (name + ".png")).convert("RGBA")
        else:
            a = mc(jar, "block/" + name)
        tint = {"grass_block_top": (133, 179, 80), "short_grass": (142, 188, 83),
                "oak_leaves": (110, 160, 65)}.get(name, (255, 255, 255))
        bands = [a.getchannel(i).point(lambda p: p * t * shade / 25500)
                 for i, t in enumerate(tint)]
        return Image.merge("RGBA", (*bands, a.getchannel(3)))

    def plane(tex, x, y, z, side=False):
        # 从屏幕反投影到水平面或侧面，纹理两个轴为横向与纵深。
        c, h, depth = (640, horizon, x) if side else (horizon, 640, eye-y)
        start = eye-y if side else x
        w, t = (720, 1280) if side else view.size
        near, far = focus*depth/z, focus*depth/(z + tex.height/16)
        left = max(0, round(c + min(near, far)))
        right = min(t, round(c + max(near, far)))
        corners = [focus * a / b for a in (start, start + tex.width/16)
                   for b in (z, z + tex.height/16)]
        top = max(0, round(h + min(corners)))
        end = min(w, round(h + max(corners)))
        if left >= right or top >= end:
            return
        delta = left - c
        coeff = (-16*start/delta, 16*depth/delta, 16*(depth*(top-h)/delta-start),
                 -16*z/delta, 0, 16*(focus*depth/delta-z), 1/delta, 0)
        out = tex.transform((right-left, end-top), Image.Transform.PERSPECTIVE, coeff)
        if side:
            view.paste(out, (left, top), out)
        else:
            out = out.transpose(Image.Transpose.TRANSPOSE)
            view.paste(out, (top, left), out)

    ground = Image.new("RGBA", (96*16, 48*16))
    for z in range(1, 49):
        for x in range(-48, 48):
            lane = 3 if dark else 0
            path = abs(x-lane) < 2 or abs(x-lane) == 2 and rng.random() < .45
            name = "dirt_path_top" if path else "grass_block_top"
            shade = 68 if dark and z >= 6 and x < 2 else rng.choice((95, 100, 100))
            ground.paste(tile(name, shade), ((x+48)*16, (z-1)*16))
    plane(ground, -48, 0, 1)

    faces = []

    def block(x, y, z, name, shade=90, height=1, flat=False):
        faces.append((z, abs(x+.5), x, y, name, shade, height, flat))

    def tree(x, z, height):
        for y in range(height):
            block(x, y, z, "oak_log", 65)
        for y, radius in enumerate((2, 2, 1, 1), height-2):
            for dx in range(-radius, radius+1):
                for dz in range(-radius, radius+1):
                    if abs(dx) == abs(dz) == radius and rng.randrange(3):
                        continue
                    block(x+dx, y, z+dz, "oak_leaves", 58 + (y-height+2)*10)

    def house(x0, z, width):
        for i in range(width):
            x = x0+i
            for y in range(4):
                name = "farm_limewash" if y else "farm_blue_bricks"
                if i in (0, width-1, width//2-1, width//2+1):
                    name = "oak_log"
                elif i == width//2 and y < 2:
                    name = "farm_hall_plank_door_" + ("top" if y else "bottom")
                elif i in (2, 3, width-4, width-3) and y in (1, 2):
                    name = "farm_paper_window_" + ("papercut" if y==1 and i%2 else "grid")
                block(x, y, z, name, 70 if y==3 else 90)
        for j in range(5):
            for x in range(x0-1, x0+width+1):
                block(x, 3.5 + j*.5, z-1+j, "farm_roof_gray_tile_side", 80+j*5, .5)

    for x in range(-43, 43):
        for y in range(3):
            block(x, y, 44, "oak_leaves", 82)
    for x in range(-39, 40, 4):
        tree(x, rng.randint(33, 43), rng.randint(5, 10))
    house(-7, 27, 13)
    house(5, 12, 11)
    tree(4, 17, 8)
    tree(-8, 17, 9)
    wall_end = 2 if dark else -4
    for x in range(-14, wall_end):
        for y in range(3):
            name = "farm_chipped_blue_bricks" if rng.randrange(5)==0 else "farm_blue_bricks"
            block(x, y, 9, name, 45 if dark else 78)
        block(x, 3, 8.7, "farm_roof_gray_tile_side", 80, .5)
        block(x, 3.5, 9, "farm_roof_gray_tile_ridge", 100, .5)
    tree(-6 if dark else -7, 7, 7)
    tree(7, 7, 8)
    for _ in range(62):
        x, z = rng.randint(-8, 8), rng.randint(3, 13)
        if abs(x - (3 if dark else 0)) > 1:
            name = "poppy" if rng.random() < .09 else "short_grass"
            block(x, 0, z, name, 90, 1, True)

    solid = {(x, y, z) for z, _, x, y, name, _, height, flat in faces
             if not flat and height == 1 and name != "oak_leaves"}
    for z, _, x, y, name, shade, height, flat in sorted(faces, reverse=True):
        def project(a, b):
            return round(640 + a*focus/z), round(horizon + (eye-b)*focus/z)

        l, t = project(x, y+height)
        r, b = project(x+1, y)
        if l > 1360 or r < -80 or b < -80 or t > 800:
            continue
        if not flat:
            tex = tile(name, int(shade*.76)).resize((16, round(16*height)), NEAREST)
            if x > 0 or x < -1:
                plane(tex.transpose(Image.Transpose.TRANSPOSE), x if x>0 else x+1,
                      y+height, z, True)
            if y + height < eye and (x, y+height, z) not in solid:
                plane(tile(name), x, y+height, z)
            elif y > eye and (x, y-1, z) not in solid:
                plane(tile(name, int(shade*.6)), x, y, z)
        face = tile(name, shade).resize((r-l, b-t), NEAREST)
        view.paste(face, (l, t), face)
    return view



def preview_font():
    # 使用 26.3 索引指定的点阵字，不依赖本机安装的字体。
    assets = CACHE / "assets"
    index = json.loads((assets / "indexes/34.json").read_bytes())
    h = index["objects"]["minecraft/font/unifont.zip"]["hash"]
    with ZipFile(assets / "objects" / h[:2] / h) as font:
        data = font.read(next(name for name in font.namelist() if name.endswith(".hex")))
    return dict(line.split(b":") for line in data.splitlines())


def label(font, text, color, size):
    masks = []
    for letter in text:
        pixels = bytes.fromhex(font[f"{ord(letter):04X}".encode()].decode())
        masks.append(Image.frombytes("1", (len(pixels)//2, 16), pixels))
    mask = Image.new("L", (sum(m.width for m in masks), 16))
    x = 0
    for m in masks:
        mask.paste(m, (x, 0))
        x += m.width
    result = Image.new("RGBA", mask.size, color)
    result.putalpha(mask)
    return result.resize((round(mask.width*size/16), size), NEAREST)


def hotbar(jar):
    hud = Image.new("RGBA", (184, 39))

    def sprite(name, x, y):
        hud.alpha_composite(mc(jar, "gui/sprites/hud/" + name), (x, y))

    for i in range(10):
        for icon in ("heart/container", "heart/full"):
            sprite(icon, 1+i*8, 0)
        for icon in ("food_empty", "food_full"):
            sprite(icon, 174-i*8, 0)
    sprite("experience_bar_background", 1, 10)
    sprite("hotbar", 1, 17)
    sprite("hotbar_selection", 0, 16)
    for slot, name in ((0, "icons/hanyang_88"), (1, "mauser_5_round_clip"), (2, "rifle_ammo")):
        hud.alpha_composite(Image.open(TEXTURES / f"item/{name}.png").convert("RGBA"),
                            (4 + 20*slot, 20))
    for slot, name in ((6, "bread"), (7, "iron_pickaxe"), (8, "apple")):
        hud.alpha_composite(mc(jar, "item/" + name), (4 + 20*slot, 20))
    return hud


def sample(world, layers, hud, font, scoped, state):
    narrow = state == "range"
    scale = 2 if narrow else 3
    if narrow:
        world = world.resize((896, 504), NEAREST).crop((120, 2, 776, 502))
    frame = world.copy()
    w, h = frame.size
    cx, cy = w//2 - scale//2, h//2 - scale//2

    def paste(im, x, y):
        enlarged = im.resize((im.width*scale, im.height*scale), NEAREST)
        frame.paste(enlarged, (cx + x*scale, cy + y*scale), enlarged)

    # 同一份图层用于输出和预览。以下中心色、距离、拨片只模拟现有界面占位。
    if scoped:
        paste(layers["scope_rim"], -RADIUS, -RADIUS)
        paste(layers["scope_lines"], -RADIUS, -RADIUS)
        suffix = "on" if state == "steady" else "off"
        tab = Image.open(TEXTURES / f"gui/sprites/hud/scope_tab_{suffix}.png")
        paste(tab.convert("RGBA"), *TAB)
    else:
        paste(layers["iron_sight"], -24, -6)

    color = {"idle": "#ed5c50" if scoped else "#eeeeee",
             "steady": "#66dd81", "range": "#a0a0a0"}[state]
    paste(Image.new("RGBA", (1, 1), color), 0, 0)
    if narrow:
        for offset, ink in ((1, "#171918"), (0, color)):
            text = label(font, "68 格", ink, 16)
            frame.paste(text, (w//2 - text.width//2 + offset*scale, cy + (12+offset)*scale), text)
    bar = hud.resize((hud.width*scale, hud.height*scale), NEAREST)
    frame.paste(bar, ((w-bar.width)//2, h-bar.height), bar)
    return frame


def comparison(shots, font):
    paper, gold, white, grey = "#172021", "#dcaf70", "#f0e7cf", "#b0c2bd"
    board = Image.new("RGB", (1400, 1720), paper)
    d = ImageDraw.Draw(board)

    def write(x, y, words, color=white, size=16):
        ink = label(font, words, color, size)
        board.paste(ink, (x, y), ink)

    d.rectangle((32, 25, 39, 56), gold)
    write(54, 24, "手持瞄准", white, 32)
    write(208, 36, "同景合成预览   /   青砖院落", grey)
    write(1112, 36, "细线  ·  明暗双色", gold)
    d.line((32, 75, 1367, 75), "#455452")
    for x, mode, title in ((32, "iron", "无镜   机械瞄具"), (712, "scope", "装镜   镜缘与分划")):
        write(x+8, 90, title, gold, 32)
        for key, y, caption in (
            ("sky", 136, "浅天   /   1280×720   /   界面 3 倍"),
            ("wall", 560, "暗墙   /   1280×720   /   界面 3 倍   /   稳态占位"),
            ("narrow", 984, "窄窗   /   656×500   /   界面 2 倍   /   超程文字占位"),
        ):
            shot = shots[key, mode]
            if key != "narrow":
                shot = shot.resize((640, 360), Image.Resampling.LANCZOS)
            board.paste(shot, (x+(656-shot.width)//2, y))
            write(x+8, y+shot.height+13, caption, grey)
        detail = shots["sky", mode].crop((480, 330, 800, 392))
        board.paste(detail.resize((640, 124), NEAREST), (x+8, 1568))
        write(x+8, 1540, "浅天中心局部   /   2 倍", gold)
    board.save(PREVIEW.with_suffix(".png"))


def preview(layers):
    PREVIEW.mkdir(parents=True, exist_ok=True)
    font = preview_font()
    with ZipFile(CACHE / "artifacts/minecraft_26.3_client.jar") as jar:
        hud = hotbar(jar)
        sky, wall = courtyard(jar, False), courtyard(jar, True)
    shots = {}
    for key, world, state in (("sky", sky, "idle"), ("wall", wall, "steady"),
                              ("narrow", wall, "range")):
        for mode in ("iron", "scope"):
            image = sample(world, layers, hud, font, mode == "scope", state)
            image.save(PREVIEW / f"{key}-{mode}.png")
            shots[key, mode] = image
    comparison(shots, font)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true", help="同时生成六张单图和对照拼图")
    args = parser.parse_args()
    layers = {"iron_sight": iron_sight(), "scope_rim": scope_rim(), "scope_lines": scope_lines()}
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, image in layers.items():
        image.save(OUTPUT / f"{name}.png")
    if args.preview:
        preview(layers)


if __name__ == "__main__":
    main()
