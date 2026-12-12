"""生成行军背包内置资源包及模拟预览。运行 python -I beatjap/tools/field_backpack_assets.py。"""

import json
from math import ceil, cos, floor, radians, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
PACK = MOD / "src/main/resources/resourcepacks/field_backpacks"
NS = "sophisticatedbackpacks"
ASSETS = PACK / "assets" / NS
PREVIEW = MOD.parent / "_preview/art-backpack-field.png"
TIERS = (
    ("backpack", "皮革", "Leather"),
    ("copper_backpack", "铜", "Copper"),
    ("iron_backpack", "铁", "Iron"),
    ("gold_backpack", "金", "Gold"),
    ("diamond_backpack", "钻石", "Diamond"),
    ("netherite_backpack", "下界合金", "Netherite"),
)
SLOTS = {
    "particle": f"{NS}:block/backpack_cloth",
    "cloth": f"{NS}:block/backpack_cloth",
    "border": f"{NS}:block/backpack_border",
    "clips": f"{NS}:block/leather_clips",
}


def pixels(palette, rows):
    colors = [bytes.fromhex(c) for c in palette.split()]
    return Image.frombytes("RGB", (16, 16), b"".join(colors[int(i, 16)] for i in rows))


def canvas():
    # 左上包身，左下翻盖和袋口，右侧风琴褶及顶面。冷灰底中和默认的赭红染色。
    return pixels(
        "354749 496267 597c80 658f92 74a6a9 84bbbe 92ced0 a7e1df bbf0e4 ccf9ef",
        "1233333221123321"
        "2565556652256552"
        "3577666553357653"
        "3566666553356553"
        "3456667652345653"
        "2455566652345652"
        "2355555542245542"
        "2344433441234431"
        "1122222211123321"
        "4778887774122221"
        "3677776673467764"
        "3566666553356663"
        "2455555542356553"
        "1122222211355663"
        "4778877763356553"
        "2334433332245542"
    )


def edging():
    # 上半幅粒面皮及压边使用辅色，下半幅是本色织带、布签和背带。
    # 外接电池与罐体也会采样 border，整张保持不透明。
    return pixels(
        "475255 647679 849798 9eb4b4 bad0ca d4e6da f5fff3 "
        "403526 615239 82734d 9c905f b7aa77 ccbe8a e2d4a4 514733 30281e",
        "3444433455443443"
        "2333322333333332"
        "1454454454544541"
        "1343334333334341"
        "0232223222322320"
        "0122111221122210"
        "2565565555656552"
        "1233332333233321"
        "8cc98bb98cc98bb9"
        "8bc98cb98bc98cb9"
        "8bb98bb98bb98bb9"
        "8ab98ba98ab98ba9"
        "8ab98ab98ab98ab9"
        "8aa98ba98aa98ba9"
        "8ddcccc898888897"
        "8baabb98e77777ef"
    )


# 单面规格为 (纹理槽, 染色索引, UV)。索引 2 归原模组独立的睡袋模型。
def cloth(u, v, w, h):
    return "cloth", 0, (u, v, u + w, v + h)


def hide(u, v, w, h):
    return "border", 1, (u, v, u + w, v + h)


WEB = ("border", None, (0, 8, 4, 14))
TAPE = ("border", None, (4, 8, 8, 14))
LABEL = ("border", None, (0, 14, 8, 16))
RIM = hide(0, 2, 4, 4)
EDGE = hide(3, 4, 2, 2)
# 使用根模型解析的扣件色块。扣框高光和下沿采样同一列的不同位置。
CLIP = ("clips", None, (0, 8, 1, 9))
GLINT = ("clips", None, (0, 8, 1, 8.5))
SHADE = ("clips", None, (0.5, 8.5, 1, 9))


def box(lo, hi, material, **overrides):
    faces = {}
    for side in ("north", "east", "south", "west", "up", "down"):
        surface = overrides.get(side, material)
        if surface is None:
            continue
        slot, tint, uv = surface
        face = {"texture": "#" + slot, "uv": uv}
        if tint is not None:
            face["tintindex"] = tint
        faces[side] = face
    return {"from": lo, "to": hi, "faces": faces}


def clasp(parts, x, y, z, width):
    """扣框两侧露出材质，中央压住深色皮舌。z 为扣框背面。"""
    a, b = x - width / 2, x + width / 2
    parts.append(box((a, y, z - .25), (b, y + 1.375, z + .0625), SHADE,
                     north=CLIP, up=GLINT))
    parts.append(box((x - .375, y + .375, z - .3125), (x + .375, y + 1, z - .25),
                     EDGE, north=hide(4, 2, 1, 2), south=None))


def main_bag():
    # 北面朝外，南面贴背。主袋保留 x=3/13、z=5/11 的挂接面。
    body = cloth(0, 0, 10, 9)
    side = cloth(10, 0, 6, 9)
    lid = cloth(0, 9, 10, 5)
    parts = [
        box((3, 0, 5), (13, 8.75, 11), body, east=side, west=side,
            up=None, down=hide(3, 0, 10, 6)),
        box((3, 8.75, 4.625), (13, 13.25, 11), lid, up=cloth(0, 1, 10, 6),
            east=cloth(2, 9, 6, 5), west=cloth(2, 9, 6, 5), down=EDGE),
        box((3, 8.125, 4.75), (13, 8.75, 5), EDGE, north=hide(2, 6, 10, 2),
            up=None, south=None),
        box((6.5, 10, 4.5625), (9.5, 10.875, 4.625), EDGE, north=LABEL, south=None),
    ]
    for x in (5, 11):
        a, b = x - .75, x + .75
        # 织带上表面与睡袋绑带下表面相接，提环留在睡袋后方。
        parts.append(box((a, 8.75, 4.375), (b, 13.375, 10.9375), EDGE,
                         north=WEB, up=TAPE, down=None))
        parts.append(box((a, 6.125, 4.375), (b, 8.75, 5), EDGE,
                         north=RIM, south=None, up=None))
        clasp(parts, x, 7.375, 4.375, 2)
    for x in (6.25, 9):
        parts.append(box((x, 13.25, 8), (x + .75, 14.125, 8.75), RIM,
                         up=None, down=None))
    parts.append(box((6.25, 14.125, 8), (9.75, 14.75, 8.75), RIM, up=hide(2, 0, 5, 1)))
    return parts


def pocket(side=False):
    # 以前方为局部北面，侧袋在输出前绕 Y 转到对应一侧。
    half, height, seam = (2.5, 9.75, 7.25) if side else (4, 5.5, 3.5)
    a, b = 8 - half, 8 + half
    skin = cloth(10, 0, 6, 9) if side else cloth(1, 4, 8, 5)
    flap = cloth(2, 9, 6, 5) if side else cloth(1, 14, 8, 2)
    parts = [
        box((a, .5, 3), (b, seam, 5), cloth(10, 1, 2, 7),
            north=skin, south=None, up=None, down=EDGE),
        box((a, seam, 2.75), (b, height, 5), cloth(3, 9, 3, 5),
            north=flap, south=None, up=cloth(1, 1, 8, 2), down=EDGE),
        box((a, .125, 3), (b, .5, 5), EDGE, north=hide(1, 6, 8, 2), south=None, up=None),
        box((7.25, seam - 1.75, 2.625), (8.75, seam, 3), EDGE, north=RIM, south=None, up=None),
        box((7.25, seam, 2.625), (8.75, height + .0625, 5), EDGE,
            north=TAPE, up=WEB, south=None, down=None),
    ]
    clasp(parts, 8, seam - .875, 2.625, 2)
    return parts


def side_pocket(left):
    turns = ("north", "east", "south", "west")
    step = 1 if left else -1
    rotate = {d: turns[(i + step) % 4] for i, d in enumerate(turns)}
    parts = pocket(side=True)
    for part in parts:
        (x, y, z), (u, v, w) = part["from"], part["to"]
        if left:
            part["from"], part["to"] = (18 - w, y, x), (18 - z, v, u)
        else:
            part["from"], part["to"] = (z - 2, y, 16 - u), (w - 2, v, 16 - x)
        part["faces"] = {rotate.get(d, d): face for d, face in part["faces"].items()}
        if "up" in part["faces"]:
            part["faces"]["up"]["rotation"] = 90 if left else 270
    return parts


def harness():
    # 加载器只在非背负状态绘制整个 straps 部件。
    parts = []
    for x in (5, 11):
        a, b = x - .875, x + .875
        parts.extend([
            box((a, 1, 11), (b, 12.625, 11.625), cloth(1, 0, 1, 9),
                north=None, south=WEB, up=TAPE, down=EDGE),
            box((a, 1, 11.625), (b, 4.5, 11.875), EDGE, north=None, south=RIM),
            box((a - .125, 3.375, 11.8125), (b + .125, 4.25, 12), SHADE,
                south=CLIP, up=GLINT),
        ])
    return parts


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def generate():
    parts = {"base": main_bag(), "front_pouch": pocket(), "left_pouch": side_pocket(True),
             "right_pouch": side_pocket(False), "straps": harness()}
    textures = {"cloth": canvas(), "border": edging()}
    write_json(PACK / "pack.mcmeta", {"pack": {
        "description": "行军背包 · Field Backpacks", "min_format": [97, 1], "max_format": [97, 1],
    }})
    for name, elements in parts.items():
        write_json(ASSETS / f"models/block/backpack_{name}.json",
                   {"textures": SLOTS, "elements": elements})
    folder = ASSETS / "textures/block"
    folder.mkdir(parents=True, exist_ok=True)
    for name, texture in textures.items():
        texture.save(folder / f"backpack_{name}.png")
    zh, en = {}, {}
    for item, cn, english in TIERS:
        for kind in ("item", "block"):
            key = f"{kind}.{NS}.{item}"
            zh[key], en[key] = cn + "行军背包", english + " Field Backpack"
    write_json(ASSETS / "lang/zh_cn.json", zh)
    write_json(ASSETS / "lang/en_us.json", en)
    return parts, textures


# 以下仅绘制检视图。扣件为手选的模拟色，不向资源包写入扣件贴图。
METALS = (
    "d79b5d ad6b3f 95522e 643521", "ffc295 e79060 ba6347 83402d",
    "fffcec d2d3c9 b4b9b4 777b78", "fff19a ffc643 e6a129 ac6b21",
    "b7ffef 5ee3dc 28bdbf 15757b", "a6989b 70616b 4b424e 2f2831",
)
DEFAULT = ("cc613a", "622e1a")
DYED = ("b09a64", "613f30")


def colors(textures, tier, dyes):
    table = {}
    for key, index in (("cloth", 0), ("border", 1), ("border", None)):
        tint = bytes.fromhex(dyes[index]) if index is not None else (255,) * 3
        table["#" + key, index] = [
            tuple(c * t // 255 for c, t in zip(pixel, tint))
            for pixel in textures[key].get_flattened_data()
        ]
    table["#clips", None] = [tuple(bytes.fromhex(c)) for c in METALS[tier].split()]
    return table


def figure(table):
    """仅供对照比例的方块人，面向 +Z。"""
    parts = []

    def solid(lo, hi, color):
        table["#" + color, None] = [tuple(bytes.fromhex(color))]
        parts.append(box(lo, hi, (color, None, (0, 0, 1, 1))))

    solid((4, 0, 11), (12, 12, 15), "596763")
    for x in (0, 12):
        solid((x, 2, 11), (x + 4, 10.75, 15), "697872")
        solid((x, 0, 11), (x + 4, 1, 15), "bc8c62")
        solid((x, 1, 11), (x + 4, 2, 15.125), "485955")
        solid((x, 10.75, 10.875), (x + 4, 12.125, 15.125), "7b8880")
    solid((4, -12, 11), (12, 0, 15), "424f4f")
    solid((4, 12, 9), (12, 20, 17), "bd916b")
    solid((3.9375, 13, 8.9375), (12.0625, 19, 14), "403631")
    solid((3.75, 17.5, 8.75), (12.25, 20.25, 17.25), "718079")
    solid((3.75, 16.5, 8.75), (12.25, 17.5, 17.25), "536461")
    solid((4, 16.5, 17.25), (12, 17, 18.75), "42514e")
    return parts


def render(parts, textures, size, scale, yaw, pitch, tier=2, worn=False, dyes=DEFAULT,
           center=(8, 7, 7)):
    """按模型面及 UV 正交投影，逐像素比较深度。只需可见面和侧袋顶面的 UV 旋转。"""
    table = colors(textures, tier, dyes)
    elements = [p for name, group in parts.items() if not worn or name != "straps" for p in group]
    if worn:
        elements += figure(table)
    w, h = size
    out = Image.new("RGBA", size)
    dest = out.load()
    depth = [-1e6] * (w * h)
    sy, cy = sin(radians(yaw)), cos(radians(yaw))
    sp, cp = sin(radians(pitch)), cos(radians(pitch))

    def project(x, y, z):
        x, y, z = x - center[0], y - center[1], z - center[2]
        near = sy * x - cy * z
        return (w / 2 - scale * (cy * x + sy * z), h / 2 + scale * (near * sp - y * cp),
                near * cp + y * sp)

    for element in elements:
        x, y, z = element["from"]
        a, b, c = element["to"]
        planes = [
            ("up", (x, b, z), (a, b, z), (x, b, c), 1.0),
            ("north", (a, b, z), (x, b, z), (a, y, z), .92) if cy > 0 else
            ("south", (x, b, c), (a, b, c), (x, y, c), .92),
            ("east", (a, b, z), (a, b, c), (a, y, z), .72) if sy > 0 else
            ("west", (x, b, c), (x, b, z), (x, y, c), .72),
        ]
        for side, start, right, bottom, light in planes:
            face = element["faces"].get(side)
            if not face:
                continue
            ox, oy, oz = project(*start)
            rx, ry, rz = project(*right)
            bx, by, bz = project(*bottom)
            ux, uy, uz = rx - ox, ry - oy, rz - oz
            vx, vy, vz = bx - ox, by - oy, bz - oz
            det = ux * vy - uy * vx
            if abs(det) < 1e-6:
                continue
            slot = face["texture"]
            samples = table[slot, face.get("tintindex")]
            if slot == "#clips":
                u, v, u1, v1 = face["uv"]
                u, v, u1, v1 = 2*u, 2*(v-8), 2*u1, 2*(v1-8)
            else:
                u, v, u1, v1 = face["uv"]
            row = int(len(samples) ** .5)
            palette = [tuple(int(n * light) for n in rgb) + (255,) for rgb in samples]
            rotation = face.get("rotation")
            xs, ys = (ox, rx, bx, rx + vx), (oy, ry, by, ry + vy)
            for j in range(max(0, floor(min(ys))), min(h, ceil(max(ys)))):
                dy = j + .5 - oy
                for i in range(max(0, floor(min(xs))), min(w, ceil(max(xs)))):
                    dx = i + .5 - ox
                    s = (dx * vy - dy * vx) / det
                    t = (dy * ux - dx * uy) / det
                    if not (0 <= s < 1 and 0 <= t < 1):
                        continue
                    d = oz + uz * s + vz * t
                    k = j * w + i
                    if d <= depth[k]:
                        continue
                    depth[k] = d
                    if rotation == 90:
                        s, t = t, 1 - s
                    elif rotation == 270:
                        s, t = 1 - t, s
                    dest[i, j] = palette[int(v + t*(v1-v))*row + int(u + s*(u1-u))]
    return out


def preview(parts, textures):
    sheet = Image.new("RGB", (1560, 1070), "#f3f0e6")
    draw = ImageDraw.Draw(sheet)
    ink, olive, cream = "#25372f", "#606b52", "#f8f4df"

    def label(x, y, title, size, color=ink, anchor="lm", bold=False):
        font = ImageFont.truetype("msyhbd.ttc" if bold else "msyh.ttc", size)
        draw.text((x, y), title, font=font, fill=color, anchor=anchor)

    def paste(im, x, y):
        sheet.paste(im, (x - im.width // 2, y - im.height // 2), im)

    draw.rectangle((0, 0, 1560, 105), fill=ink)
    label(46, 51, "行军背包", 44, cream, bold=True)
    label(260, 56, "FIELD BACKPACKS", 25, "#cebb8f", bold=True)
    label(1513, 51, "精妙背包   /   26.3      ·      外观模拟预览", 23, cream, "rm")
    for x, title in ((290, "地面放置   /   铁 · 默认色"), (780, "背负   /   铜 · 橄榄染色"),
                     (1270, "贴背面   /   铁 · 双肩带")):
        label(x, 151, title, 23, ink, "mm", True)
    for x in (535, 1025):
        draw.line((x, 144, x, 565), fill="#d1cebd", width=2)
    for x, angle in ((290, 27), (1270, 154)):
        draw.ellipse((x - 169, 497, x + 169, 549), fill="#dedac9")
        paste(render(parts, textures, (460, 408), 21.5, angle, 19), x, 365)
    paste(render(parts, textures, (475, 391), 15.5, -24, 12, 1, True, DYED, (8, 9, 10)), 780, 372)
    draw.rectangle((0, 594, 1560, 991), fill="#e5e2d4")
    label(47, 631, "六档扣件", 26, bold=True)
    label(1513, 630, "同一默认染色    /    下排为物品栏视角", 20, olive, "rm")
    for tier, (_, cn, _) in enumerate(TIERS):
        x = 170 + tier * 244
        paste(render(parts, textures, (235, 213), 12, 17, 12, tier), x, 774)
        draw.rectangle((x - 95, 885, x - 16, 964), fill="#454744")
        draw.rectangle((x - 91, 889, x - 16, 964), fill="#faf8ea")
        draw.rectangle((x - 91, 889, x - 20, 960), fill="#969791")
        icon = render(parts, textures, (36, 36), .9 * 36 / 16, 45, 30, tier,
                      center=(8, 8 - 1.25 / (.9*cos(radians(30))), 8))
        paste(icon.resize((72, 72), Image.Resampling.NEAREST), x - 55, 925)
        label(x + 4, 924, cn, 22, ink, bold=True)
    label(46, 1030, "扣件用自绘色样模拟。尚未实装验证资源加载、实际染色、背负位置及电池、罐子、展示物和睡袋的组合。", 20, olive)
    PREVIEW.parent.mkdir(exist_ok=True)
    sheet.save(PREVIEW)


if __name__ == "__main__":
    preview(*generate())
