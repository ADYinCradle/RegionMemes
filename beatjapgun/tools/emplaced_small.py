"""小型阵位美术。工作树根目录运行 python -I beatjapgun/tools/emplaced_small.py。

显示接口同 emplaced_parts.py。模型路径 beatjapgun:block/emplaced/<id>/<层>。
16 单位一格，北 -Z、东 +X、上 +Y。原点为占地西北角地面。八九式 1×1，
没良心炮 2×2（西北格为锚点）。如由外层处理方块朝向，分别绕 (8,0,8)、
(16,0,16) 整体旋转一次，yaw 只传相对角。物品栏八九式仍用原物品。

RIGS = (共用轴心 O, 零姿态前向 F, 动作峰值位移 D)。零姿态已含倾斜。
右手系列向量，Y = T(O) Ry(-yaw) T(-O)，X = T(O) Rx(pitch) T(-O)。
yaw 从北向东为正，pitch 上抬为正，单位度。以格渲染时位移和轴心除以 16。
base 固定，yaw 层用 Y，pitch 层用 Y X T(k D)，k 为 0 → 1 → 0 的短动作。
没良心炮的 payload 是可隐藏的独立包体，已对齐静态姿势。显示时用
Y X T(t LIFT F)，与桶身位移独立。t 从 0 到 1，交接给游戏实体时隐藏，
空状态不绘制。模型乘白色，勿套用手持变换。此处只定义画面，不含游戏逻辑。
"""

import json
from math import asin, atan2, cos, degrees, radians, sin, sqrt
from pathlib import Path
from random import Random
from runpy import run_path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

pilot = run_path(str(Path(__file__).with_name("emplaced_parts.py")))
heavy = pilot["heavy"]
render = pilot["renderer"]
put = heavy["put"]
ASSETS = heavy["ASSETS"]
ROOT = heavy["WORKTREE"]
BLOCK = ASSETS / "models/block/emplaced"
PREVIEW = ROOT / "_preview/art-emplaced-small.png"
SMALL, DRUM = "type89_discharger", "barrel_projector"
TILT = {SMALL: -32, DRUM: -35}
LIFT = 11.5


def rig(name, origin, shift):
    angle = radians(TILT[name])
    forward = (0, cos(angle), sin(angle))
    return origin, forward, tuple(-shift * v for v in forward)


RIGS = {
    SMALL: rig(SMALL, (8, 1.55, 10.7), .52),
    DRUM: rig(DRUM, (16, 14, 16), .55),
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


# 同一行的色块从暗到亮。桶漆、磨亮的包边和木料都保留大块中间色。
COLORS = {
    ".": "00000000", "0": "171f24", "1": "273139", "2": "38454d",
    "3": "4b5c64", "4": "647982", "5": "86989b", "6": "b0c1bb", "7": "dae4cb",
    "a": "273532", "b": "3b5047", "c": "516858", "d": "6e8264",
    "e": "94a178", "f": "b6bf8b", "g": "483128", "h": "674430",
    "i": "885938", "j": "ac7846", "k": "cea066", "l": "f0cf90",
    "r": "7f3225", "s": "b54529", "t": "ef7041",
    "m": "665039", "n": "8c6e49", "o": "aa8c5e", "p": "d6b57b",
}


def pixels(art):
    rows = art.split()
    image = Image.new("RGBA", (len(rows[0]), len(rows)))
    for y, row in enumerate(rows):
        for x, key in enumerate(row):
            image.putpixel((x, y), tuple(bytes.fromhex(COLORS[key])))
    return image


def textures():
    # 左侧为八九式的纵向筒面、端面、侧边小件，右侧为底色与束带。
    small = pixels("""
        4555433245555433
        3444321134444332
        3444321232333321
        3443321222222221
        3443321265554544
        3443321244443332
        3344321145433343
        3343321122221221
        3443321254444443
        3343321132100122
        3343221131000012
        2333221131000012
        deedddcc32100122
        cddcdcbb23333321
        cccbbbbaklkj2132
        abbbbaaaijih1111
    """)
    small.save(ASSETS / f"textures/block/{SMALL}.png")

    # 两套连续的桶皮 UV，靠近边沿留铁锈。深色内壁单独采样最右两列。
    drum = pixels("""
        5556654555544511
        3433342333333222
        dddccciicccbbc22
        cdcccbhccbbcbc22
        deeddcddddddcc22
        bbbbabbbbbbaaa11
        cddccbbcccccbb11
        cddccbbcddcccb11
        cddcccbcdcccbb11
        cccccbbcccccbb11
        cdccbbiicccbbb11
        defddcdddddccc00
        bbbbabbbbbbaaa00
        hcddccbccbcbbb00
        ihcccbabcbbbhh00
        3444332233332200
    """)
    drum.paste(pixels("""
        ccdtccc
        ccdsccc
        tsssssr
        crsssrc
        cssrssc
    """), (0, 6))
    drum.save(ASSETS / f"textures/block/{DRUM}.png")

    # 木纹按行成组，固定短纹的位置。下半张供深铁、端木及布包使用。
    trim = pixels("""
        kkjjjjkkkjjjjjjk
        jjjiiijjjjjiiijj
        iiiiiiiijjjiiiii
        ijjjjiiiiiiijjji
        iiiihhhiiiihiiii
        iiijjjjjiiiihhhi
        hhiihiiiiihiiiii
        ghhhhhghhhhhhggg
        65554443kjjjjjii
        44433332jihhhjii
        34443332jhiihihi
        22211221ihhhhiih
        oooonnnmpppokoog
        oooonnnmpookknoh
        oononmmmookkknoh
        nnonnmmmoookknog
    """)
    rng = Random(8916)
    for row, color in ((2, "j"), (3, "h"), (5, "i"), (6, "h")):
        u = rng.randrange(1, 10)
        trim.paste("#" + COLORS[color], (u, row, u + 3, row + 1))
    trim.paste(pixels("""
        ijih
        jiih
        jiih
        jihh
        jjih
        jiih
        iiih
        ihhg
    """), (12, 0))
    trim.save(ASSETS / f"textures/block/{DRUM}_trim.png")

    icon = pixels("""
        .....111111.....
        ...1166665511...
        ..165211112451..
        ..141000000131..
        ..1c55444443b1..
        ..1edccccccba1..
        .16feeddddddc41.
        .13bbbabbbba121.
        ..1edcctcccba1..
        ..1dtsssssrba1..
        ..1dcctssccba1..
        .15edcscrccbc31.
        .13cddddcccba21.
        ..1ihbbbbbbba1..
        ...1134443211...
        .....111111.....
    """)
    icon.save(ASSETS / f"textures/item/{DRUM}.png")


# UV 在两套主贴图上用 #skin，木框和包体共用 #trim。
def box(low, high, uv, key="skin", **sides):
    faces = {side: {"uv": sides.get(side, uv), "texture": "#" + key}
             for side in render["FACE_CORNERS"]}
    return {"from": low, "to": high, "faces": faces}


def inclined(name, elements):
    rotation = {"origin": RIGS[name][0], "axis": "x", "angle": TILT[name]}
    return [dict(e, rotation=rotation) for e in elements]


def discharger():
    # 低而宽的橄榄色足板，转向座包住细杆。上段保留原手持的冷钢色与浅边。
    olive, iron, dark = (0, 12, 8, 16), (8, 0, 16, 4), (12, 14, 16, 16)
    bright, brass = (8, 4, 16, 8), (8, 14, 12, 16)
    base = [box((5.1, 0, 9.2), (10.9, .64, 12.2), olive)]
    for x in (5.12, 10.22):
        base.append(box((x, .64, 9.3), (x + .66, .96, 12.1), iron))
    yaw = [
        box((6.56, .64, 9.61), (9.44, 1.27, 11.79), dark),
        box((6.92, 1.26, 9.86), (9.08, 2.02, 11.54), iron),
    ]
    pitch = [
        box((7.54, 1.53, 10.24), (8.46, 7.34, 11.16), bright),
        box((7.23, 5.05, 10.5), (8.77, 7.4, 11.94), dark),
        box((6.94, 5.74, 10.13), (7.55, 7.13, 11.5), iron),
        box((6.7, 5.83, 10.44), (7.03, 6.53, 11.2), brass),
        box((6.75, 6.98, 9.45), (9.25, 8.57, 11.95), dark),
        box((6.89, 8.57, 9.59), (9.11, 15.66, 11.81), (0, 0, 8, 12)),
        box((6.82, 8.57, 9.52), (9.18, 8.98, 11.88), iron),
        box((6.77, 15.66, 9.47), (9.23, 16.37, 11.93), bright, up=(8, 8, 16, 14)),
    ]
    return {"base": base, "yaw": yaw, "pitch": inclined(SMALL, pitch)}


def cradle():
    wood, end, post = (0, 0, 12, 8), (8, 8, 16, 12), (12, 0, 16, 8)
    band, edge = (0, 8, 8, 12), (0, 8, 5, 10)
    base = [box((4, 0, z), (28, 1.6, z + 5), wood, "trim", west=end, east=end)
            for z in (8.5, 18.5)]
    yaw = []
    for x in (7.6, 24.4):
        yaw.extend([
            box((x-1.5, 1.6, 7), (x+1.5, 3.75, 25), wood, "trim", north=end, south=end),
            box((x-1.4, 3.75, 13.9), (x+1.4, 14.9, 18.1), post, "trim", up=end),
            box((x-1.52, 12.6, 13.8), (x+1.52, 15.23, 18.2), band, "trim"),
            box((x-2.13, 13.15, 15.15), (x+2.13, 14.85, 16.85), edge, "trim"),
        ])
    return base, yaw


def rotate(point, origin, axis, angle):
    i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[axis]
    c, s = cos(radians(angle)), sin(radians(angle))
    u, v = point[i] - origin[i], point[j] - origin[j]
    result = list(point)
    result[i] = origin[i] + c*u - s*v
    result[j] = origin[j] + s*u + c*v
    return result


def compound(origin, axis, angle):
    # 26.3 的 template_hanging_sign_rot_3 同样使用 XYZ。将局部旋转再随桶倾斜，
    # 以变换后的三根基向量求出客户端所需的 Rz Ry Rx 欧拉角。
    zero = (0, 0, 0)
    x, y, z = [rotate(rotate(p, zero, axis, angle), zero, "x", TILT[DRUM])
               for p in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    angles = (atan2(y[2], z[2]), asin(-x[2]), atan2(x[1], x[0]))
    return {"origin": origin, **{a: round(degrees(v), 6) for a, v in zip("xyz", angles)}}


def barrel():
    # 两种相邻面用不同的漆皮。八片内外壁直接相接，省去接缝内的不可见面。
    panels = []
    half = round(6.75 * (sqrt(2) - 1), 5)
    for n in range(8):
        inset = .012 * (n % 2)  # 相邻面内缘交叠处错开深度
        outer = (0, 0, 7, 16) if n in (1, 5) else (7, 0, 14, 16)
        panel = box((16-half, 4.75+inset, 9.25), (16+half, 23.25-inset, 10.55),
                    outer, south=(14, 0, 16, 16), up=(0, 0, 2, 1), down=(14, 0, 16, 2))
        del panel["faces"]["east"], panel["faces"]["west"]
        panel["rotation"] = compound(RIGS[DRUM][0], "y", 45*n)
        panels.append(panel)
    # 内底三块共面拼接。外轮廓完全由八片桶皮决定。
    floor = [box((x0, 4.8, 16-r), (x1, 19.8, 16+r), (14, 12, 16, 16))
             for x0, x1, r in ((10.5, 12.1, 3.9), (12.1, 19.9, 5.5), (19.9, 21.5, 3.9))]
    return panels + inclined(DRUM, floor)


def payload():
    # 沿用原 satchel_charge 形体。把原物品材质区换到方块的 16px 色板上，
    # 不依赖物品图集或手持显示变换。最下方的布带贴内底。
    source = read(ASSETS / "models/item/satchel_charge.json")
    uv_map = {
        ("#props", 12, 4): (0, 12, 5, 16), ("#props", 0, 8): (5, 12, 8, 16),
        ("#props", 4, 8): (8, 12, 12, 16), ("#atlas", 12, 0): (15, 12, 16, 16),
    }

    def place(point):
        return [round(v + .72*(p-q), 5) for v, p, q in zip((16, 19.8, 16), point, (8, 4.3, 8))]

    parts = []
    for element in source["elements"]:
        low, high = place(element["from"]), place(element["to"])
        face = element["faces"]["north"]
        uv = uv_map[(face["texture"], *face["uv"][:2])]
        if "rotation" in element:
            local = element["rotation"]
            old = place(local["origin"])
            new = rotate(old, RIGS[DRUM][0], "x", TILT[DRUM])
            shift = [b-a for a, b in zip(old, new)]
            low, high = [[round(p+d, 5) for p, d in zip(end, shift)] for end in (low, high)]
            angle = compound([round(v, 5) for v in new], local["axis"], local["angle"])
        else:
            angle = {"origin": RIGS[DRUM][0], "axis": "x", "angle": TILT[DRUM]}
        parts.append(dict(box(low, high, uv, "trim"), rotation=angle))
    return parts


def generate():
    textures()
    base, yaw = cradle()
    drum = {"base": base, "yaw": yaw, "pitch": barrel(), "payload": payload()}
    for name, layers in ((SMALL, discharger()), (DRUM, drum)):
        for layer, elements in layers.items():
            materials = {"skin": f"beatjapgun:block/{name}", "particle": "#skin"}
            if name == DRUM and layer != "pitch":
                materials["trim"] = f"beatjapgun:block/{DRUM}_trim"
            put(BLOCK / name / f"{layer}.json", {
                "parent": "minecraft:block/block", "textures": materials,
                "ambientocclusion": False, "elements": elements,
            })
    path = f"beatjapgun:item/{DRUM}"
    put(ASSETS / f"models/item/{DRUM}.json",
        {"parent": "minecraft:item/generated", "textures": {"layer0": path}})
    put(ASSETS / f"items/{DRUM}.json", {"model": {"type": "minecraft:model", "model": path}})
    names = {}
    for locale, small, drum_name in (("zh_cn", "八九式掷弹筒", "没良心炮"),
                                     ("en_us", "Type 89 Grenade Discharger", "Barrel Projector")):
        names[locale] = {f"block.beatjapgun.{SMALL}": small, f"block.beatjapgun.{DRUM}": drum_name,
                         f"item.beatjapgun.{DRUM}": drum_name}
    put(ROOT / "_lang_fragment.json", names)


def corners(element):
    # 原预览器处理单轴元素。仅本图另行展开 26.3 的多轴旋转。
    rotation = element.get("rotation", {})
    if "x" not in rotation:
        return render["corners"](element)
    points = render["corners"]({"from": element["from"], "to": element["to"]})
    for axis in "xyz":
        points = [rotate(p, rotation["origin"], axis, rotation[axis]) for p in points]
    return points


def frame(name, layers, camera, yaw=0, pitch=0, kick=0, lift=0):
    if name not in RIGS:
        return pilot["view"](name, layers, camera=camera)
    origin, forward, delta = RIGS[name]
    angles = tuple(map(radians, camera))

    def project(p, layer):
        if layer in ("pitch", "payload"):
            offset = [kick*d for d in delta] if layer == "pitch" else [lift*LIFT*v for v in forward]
            p = rotate([x+d for x, d in zip(p, offset)], origin, "x", pitch)
        if layer != "base":
            p = rotate(p, origin, "y", -yaw)
        return render["project"](p, *angles)

    faces = []
    for layer, model in layers.items():
        if layer == "payload" and lift is None:
            continue
        for e in model["elements"]:
            points = [project(p, layer) for p in corners(e)]
            for side, face in e["faces"].items():
                vertices = tuple(points[i] for i in render["FACE_CORNERS"][side])
                texture = model["textures"][face["texture"][1:]]
                tile = render["material"](texture, tuple(face["uv"]), side, 0)
                if name == DRUM and layer == "pitch" and side == "north":
                    # 朝左一侧受光，给八个面分明暗。
                    a, b, _ = vertices
                    tile = ImageEnhance.Brightness(tile).enhance(1.04 + .27*(b[2]-a[2])/5.59)
                faces.append((vertices, tile))
    return faces


def inventory(name):
    if name == DRUM:
        return Image.open(ASSETS / f"textures/item/{DRUM}.png").convert("RGBA")
    gui = read(ASSETS / f"models/item/{SMALL}.json")["display"]["gui"]
    faces = [(tuple(heavy["gui_point"](v, gui["rotation"]) for v in vertices), tile)
             for vertices, tile in render["read_model"](SMALL)]
    tx, ty, _ = gui["translation"]
    s = gui["scale"][0]
    return heavy["render"](faces, (16, 16), s, (-tx/s, ty/s))


def stage(name, layers, size, scale, baseline, camera, pose=(), ghost=False):
    w, h = size
    units = 32 if name == DRUM else 16
    angles = tuple(map(radians, camera))
    cx, cy, _ = render["project"]((units/2, 0, units/2), *angles)
    center = (cx, cy + (h/2-baseline)/scale)
    panel = Image.new("RGB", size, "#e5ebe6")
    draw = ImageDraw.Draw(panel)

    def ground(x, z):
        u, v, _ = render["project"]((x, 0, z), *angles)
        return round(w/2+(u-cx)*scale), round(baseline+(v-cy)*scale)

    for x in range(0, units, 16):
        for z in range(0, units, 16):
            draw.polygon([ground(x, z), ground(x+16, z), ground(x+16, z+16), ground(x, z+16)],
                         fill="#d3ded6", outline="#a8bdb2", width=1)
    if ghost:
        prior = heavy["render"](frame(name, layers, camera, *pose[:2]), size, scale, center)
        panel.paste("#da9560", (0, 0, w, h), prior.getchannel("A"))
    image = heavy["render"](frame(name, layers, camera, *pose), size, scale, center)
    panel.paste(image, (0, 0), image)
    return panel


def preview():
    names = {
        "maxim_type24": "二四式马克沁", "type92_hmg": "九二式重机枪",
        "mortar_82": "民二十年式迫击炮", SMALL: "八九式掷弹筒", DRUM: "没良心炮",
    }
    models = {name: {p.stem: read(p) for p in sorted((BLOCK / name).glob("*.json"))}
              for name in names}
    ink, muted, accent, paper = "#193b35", "#4b685e", "#a44921", "#f8f6ee"
    title = ImageFont.truetype("msyhbd.ttc", 31)
    bold = ImageFont.truetype("msyhbd.ttc", 21)
    small = ImageFont.truetype("msyh.ttc", 16)
    mono = ImageFont.truetype("consola.ttf", 17)
    sheet = Image.new("RGB", (1880, 1320), paper)
    draw = ImageDraw.Draw(sheet)
    draw.rectangle((0, 0, 1879, 81), ink)
    draw.text((32, 40), "地面阵位    /    八九式与没良心炮", "white", title, anchor="lm")
    draw.text((1848, 40), "同尺度对照     ·     每格 120 像素     /     地面方格表示占地", "#e0eadc",
              small, anchor="rm")
    for i, (name, label) in enumerate(names.items()):
        x = 24 + i*368
        sheet.paste(stage(name, models[name], (360, 278), 7.5, 204, (143, 20)), (x, 98))
        tag = "本批" if name in RIGS else "首批"
        draw.text((x+12, 399), tag, accent if name in RIGS else muted, small, anchor="lm")
        draw.text((x+180, 399), label, ink, bold, anchor="mm")
    draw.line((24, 429, 1856, 429), "#b9c7bc", 2)
    draw.text((32, 462), "物品栏", ink, bold, anchor="lm")
    draw.text((249, 462), "原大  /  7 倍", muted, small, anchor="rm")
    for i, (label, note) in enumerate((("放置", "北向"), ("转向", "向东 38°  ·  抬起 8°"),
                                       ("动作峰值", "橙色为前帧轮廓"), ("复位", "同角度  ·  包体隐藏"))):
        x = 266 + i*400
        draw.text((x+12, 462), label, ink, bold, anchor="lm")
        draw.text((x+380, 462), note, muted, small, anchor="rm")
    for j, name in enumerate((SMALL, DRUM)):
        y = 495 + j*400
        scale, baseline = ((16, 301), (8.5, 299))[j]
        draw.text((32, y+27), names[name], ink, bold)
        draw.text((32, y+66), name, muted, mono)
        draw.text((32, y+109), ("1 × 1 格", "2 × 2 格")[j], accent, bold)
        icon = inventory(name)
        for x, factor in ((33, 1), (101, 7)):
            u, v = x+factor, y+222-8*factor
            draw.rectangle((u-factor, v-factor, u+17*factor-1, v+17*factor-1), "#929292")
            draw.rectangle((u, v, u+16*factor-1, v+16*factor-1), "#c6c6c6")
            enlarged = icon.resize((16*factor, 16*factor), Image.Resampling.NEAREST)
            sheet.paste(enlarged, (u, v), enlarged)
        draw.text((32, y+348), f"分帧每格 {scale*16:.0f} 像素", muted, small)
        for i, pose in enumerate(((), (38, 8), (38, 8, 1, 1), (38, 8, 0, None))):
            panel = stage(name, models[name], (392, 390), scale, baseline, (126, 22),
                          pose, ghost=i == 2)
            sheet.paste(panel, (266+i*400, y))
    PREVIEW.parent.mkdir(exist_ok=True)
    sheet.save(PREVIEW)


if __name__ == "__main__":
    generate()
    preview()
    print(PREVIEW)
