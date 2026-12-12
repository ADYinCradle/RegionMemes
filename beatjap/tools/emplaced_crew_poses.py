"""士兵姿态离线稿。运行 python -I beatjap/tools/emplaced_crew_poses.py。

输出同名 JSON 和 _preview 两张图。角度为 ModelPart 的绝对局部角，接入时
在 HumanoidModel.setupAnim 后按权重混合，再让挂件和手持层读取同一组骨骼。
F08 是静态中立参考，实际渲染应在该帧完全交还原版动画。
"""

import json
from functools import cache
from math import ceil, cos, floor, hypot, radians, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
PREVIEW = ROOT / "_preview"
ART = TOOLS.parent / "src/main/resources/assets/beatjap"
SCENERY = ROOT / "beatjapgun/src/main/resources/assets/beatjapgun"
UNITS = TOOLS.parent / "src/main/resources/data/beatjap/beatjap/soldier_unit"
SCALE = 0.9375
ZERO = (0, 0, 0)
PACK = "o2_nationalist_first_aid_packet"

# 头部 X/Y，躯干 X，右臂 X，左臂 X。角度及帧长均为美术暂定。
STUDIES = {
    "guard": ("驻守", "八路军战士", "gong", "maxim_type24", (4, -17, 4, -48, -26)),
    "bow": ("低头", "日军士兵", "ri", "type92_hmg", (43, 0, 17, -39, -46)),
    "offer": ("递交物资", "国军士兵", "guo", "mortar_82", (12, 0, 6, -66, -66)),
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def rotate(point, angles, pivot=ZERO):
    x, y, z = sub(point, pivot)
    a, b, c = map(radians, angles)
    y, z = cos(a)*y - sin(a)*z, sin(a)*y + cos(a)*z
    x, z = cos(b)*x + sin(b)*z, cos(b)*z - sin(b)*x
    x, y = cos(c)*x - sin(c)*y, sin(c)*x + cos(c)*y
    return add((x, y, z), pivot)


def frame(key, tick):
    # 每帧由髋部反求颈、肩轴心。Java 的六个 ModelPart 是同级节点。
    t = tick / 8
    w = 1 - t*t*(3 - 2*t)
    head, turn, lean, right, left = (v*w for v in STUDIES[key][-1])
    body = (lean, 0, 0)
    # 以腰部后缘为轴，俯身时衣摆仍与腿部相接。
    neck = rotate(ZERO, body, (0, 12, 2))
    shoulder = add(neck, rotate((0, 2, 0), body))
    roll = 3 + (4*w if key != "offer" else -3*w)
    bones = {
        "head": (add(neck, (0, 0, -0.022*head)), (head, turn, 0)),
        "body": (neck, body),
        "rightArm": (add(shoulder, (-5, 0, 0)), (right, 0, roll)),
        "leftArm": (add(shoulder, (5, 0, 0)), (left, 0, -roll)),
        "rightLeg": ((-1.9, 12, 0), ZERO),
        "leftLeg": ((1.9, 12, 0), ZERO),
    }
    pose = {k: [round(n, 4) for n in (*pos, *rot)] for k, (pos, rot) in bones.items()}
    return {"frame": tick, "parts": pose}


def pose_data():
    clips = {}
    for key, (title, _, faction, scene, _) in STUDIES.items():
        unit = read(UNITS / f"{faction}_private.json")
        clips[key] = {
            "name": title, "unit": f"beatjap:{faction}_private", "texture": unit["texture"],
            "attachments": unit["parts"], "backdrop": scene,
            "frames": [frame(key, tick) for tick in range(9)],
        }
    # 两臂平行时两掌内缘为 x=±4。图标不透明范围宽 15 像素，等比放入其间。
    clips["offer"]["item"] = {
        "id": f"beatjap:{PACK}", "visibleFrames": [0],
        "mount": "rightArm", "offset": [5, 8.8, 0], "rotationDeg": [66, 0, 0],
        "anchorUV": [8.5, 9], "unitsPerTexel": 8/15,
    }
    return {
        "model": "PLAYER", "scale": SCALE,
        "space": "根节点局部坐标，+X 角色左，+Y 向下，-Z 正前，脚底 Y=24，缩放前每格 16 单位",
        "partFields": ["x", "y", "z", "xRotDeg", "yRotDeg", "zRotDeg"],
        "transform": "T(x,y,z) Rz Ry Rx，列向量，绝对局部变换。物品在挂点后乘同序变换，UV 原点在左上。",
        "timing": "暂定每刻一帧，F00 保持，F01 起空手，F08 回待机。相邻帧线性插值。",
        "clips": clips,
    }


# 所有盒子先按 Y 向上编号。顺序为左上、左下、右下、右上，沿用 SoldierPartModels。
FACES = {
    "north": (2, 0, 1, 3), "south": (7, 5, 4, 6),
    "west": (6, 4, 0, 2), "east": (3, 1, 5, 7),
    "up": (6, 2, 3, 7), "down": (5, 1, 0, 4),
}


def corners(lo, hi, inflate=0):
    return [tuple(hi[j] + inflate if i & (1 << j) else lo[j] - inflate
                  for j in range(3)) for i in range(8)]


@cache
def texture(path):
    image = Image.open(path).convert("RGBA")
    image.filename = path
    return image


def faces(points, tex, uv):
    for name, rect in uv.items():
        yield tuple(points[i] for i in FACES[name]), tex, rect


# PlayerModel.createMesh 宽臂版，原点、尺寸、本体 UV、外层 UV。
SKIN = {
    "head": ((-4, -8, -4), (8, 8, 8), (0, 0), (32, 0)),
    "body": ((-4, 0, -2), (8, 12, 4), (16, 16), (16, 32)),
    "rightArm": ((-3, -2, -2), (4, 12, 4), (40, 16), (40, 32)),
    "leftArm": ((-1, -2, -2), (4, 12, 4), (32, 48), (48, 48)),
    "rightLeg": ((-2, 0, -2), (4, 12, 4), (0, 16), (0, 32)),
    "leftLeg": ((-2, 0, -2), (4, 12, 4), (16, 48), (0, 48)),
}


def skin_uv(u, v, w, h, d):
    return {
        "north": (u+d, v+d, w, h), "south": (u+2*d+w, v+d, w, h),
        "west": (u, v+d, d, h), "east": (u+d+w, v+d, d, h),
        "up": (u+d, v, w, d), "down": (u+d+2*w, v, -w, d),
    }


def mounted(p, bone):
    x, y, z = p
    return add(bone[:3], rotate((x, -y, z), bone[3:]))


def attachment(name, pose):
    tex = texture(ART / f"textures/entity/soldier_part/{name}.png")
    geo = read(ART / f"geo/soldier_part/{name}.geo.json")["minecraft:geometry"][0]
    chain = {}
    for b in geo["bones"]:
        chain[b["name"]] = [b] + (chain[b["parent"]] if "parent" in b else [])
        lineage = chain[b["name"]]
        mount = pose[lineage[-1]["name"]]
        for cube in b.get("cubes", []):
            lo = cube["origin"]
            hi = add(lo, cube["size"])
            pts = corners(lo, hi, cube.get("inflate", b.get("inflate", 0)))
            for node in [cube] + lineage:
                if "rotation" in node:
                    pts = [rotate(p, node["rotation"], node["pivot"]) for p in pts]
            uv = {face: (*m["uv"], *m["uv_size"]) for face, m in cube["uv"].items()}
            yield from faces([mounted(p, mount) for p in pts], tex, uv)


def parcel(item, bone):
    # 沿不透明像素轮廓挤出一像素厚度，斜侧也能看清手和包的交界。
    tex = texture(ART / ("textures/item/" + item["id"].split(":")[1] + ".png"))
    u, v = item["anchorUV"]
    size = item["unitsPerTexel"]
    for y in range(tex.height):
        for x in range(tex.width):
            if tex.getpixel((x, y))[3] == 0:
                continue
            pts = []
            for a, b, c in corners((x-u, v-y-1, -.5), (x+1-u, v-y, .5)):
                local = rotate((a*size, -b*size, c*size), item["rotationDeg"])
                pts.append(add(bone[:3], rotate(add(item["offset"], local), bone[3:])))
            yield from faces(pts, tex, dict.fromkeys(FACES, (x, y, 1, 1)))


def soldier(clip, tick=0):
    skin = texture(ART / clip["texture"].split(":")[1])
    pose = clip["frames"][tick]["parts"]
    for name, (origin, size, base, overlay) in SKIN.items():
        x, y, z = origin
        w, h, d = size
        for uv, inflate in [(base, 0), (overlay, .5 if name == "head" else .25)]:
            pts = corners((x, -y-h, z), (x+w, -y, z+d), inflate)
            yield from faces([mounted(p, pose[name]) for p in pts], skin, skin_uv(*uv, *size))
    for part in clip["attachments"]:
        yield from attachment(part.split(":")[1], pose)
    if "item" in clip and tick in clip["item"]["visibleFrames"]:
        item = clip["item"]
        yield from parcel(item, pose[item["mount"]])


def block(path, origin):
    model = read(path)
    for e in model["elements"]:
        pts = corners(e["from"], e["to"])
        if "rotation" in e:
            rot = e["rotation"]
            angles = tuple(rot["angle"] if a == rot["axis"] else 0 for a in "xyz")
            pts = [rotate(p, angles, rot["origin"]) for p in pts]
        pts = [add(origin, (x, -y, z)) for x, y, z in pts]
        for name, face in e["faces"].items():
            ns, loc = model["textures"][face["texture"][1:]].split(":")
            assets = ART if ns == "beatjap" else SCENERY
            tex = texture(assets / f"textures/{loc}.png")
            u, v, r, b = [n * tex.width/16 for n in face["uv"]]
            uv = (r, b, u-r, v-b) if name == "down" else (u, v, r-u, b-v)
            yield from faces(pts, tex, {name: uv})


def ground():
    # 剖面只保留路面下的 5 像素。
    path = ART / "textures/block"
    for i in range(3):
        for j in range(4):
            x, z = i*16-24, j*16-32
            pts = [(a, -b, c) for a, b, c in corners((x, -5, z), (x+16, 0, z+16))]
            variant = ("", "_2", "_3")[(i+2*j) % 3]
            top = texture(path / f"r4_yard_packed_dirt_path_top{variant}.png")
            side = texture(path / "r4_yard_packed_dirt_path_side.png")
            yield from faces(pts, top, {"up": (0, 0, 16, 16)})
            yield from faces(pts, side, dict.fromkeys(("north", "west"), (0, 1, 16, 5)))


def positioned(clip, tick=0, origin=ZERO):
    for pts, tex, uv in soldier(clip, tick):
        yield [add(origin, (x*SCALE, (y-24)*SCALE, z*SCALE)) for x, y, z in pts], tex, uv


def scene(clip):
    for j, name in enumerate(["sandbag_slab", "sandbag", "sandbag", "sandbag_slab"]):
        yield from block(ART / f"models/block/{name}.json", (8, 0, 16*j-32))
    for layer in ("base", "yaw", "pitch"):
        path = SCENERY / "models/block/emplaced" / clip["backdrop"] / f"{layer}.json"
        yield from block(path, (-9, 0, -16))
    yield from positioned(clip, origin=(-10, 0, 14))


def lighting(a, b):
    # 固定面光，保留纹理本身的色阶。
    x = a[1]*b[2] - a[2]*b[1]
    y = a[2]*b[0] - a[0]*b[2]
    z = a[0]*b[1] - a[1]*b[0]
    length = hypot(x, y, z)
    return round(100 * (.76 + (.075*x + .35*y + .24*z)/length))


@cache
def lit(path, light):
    tex = texture(path)
    table = [min(255, round(n*light/100)) for n in range(256)]
    return tex.point(table*3 + list(range(256))).load()


class View:
    """正交投影。逐像素深度比较，避免帽檐、透明外层和交叠方块按整面排序。"""

    def __init__(self, width, height, center, scale, azimuth, elevation):
        self.image = Image.new("RGBA", (2*width, 2*height))
        self.pixels = self.image.load()
        self.depth = [float("inf")] * (4*width*height)
        self.ox, self.oy = (2*v for v in center)
        self.s = 2*scale
        a, e = map(radians, (azimuth, elevation))
        self.ca, self.sa, self.ce, self.se = cos(a), sin(a), cos(e), sin(e)

    def project(self, point):
        x, y, z = point
        side, far = self.ca*x - self.sa*z, self.sa*x + self.ca*z
        return (self.ox + self.s*side, self.oy + self.s*(self.ce*y-self.se*far),
                self.ce*far + self.se*y)

    def draw(self, geometry):
        width, height = self.image.size
        for (tl, bl, _, tr), tex, (u, v, du, dv) in geometry:
            p, q, r = map(self.project, (tl, tr, bl))
            ax, ay, az = sub(q, p)
            bx, by, bz = sub(r, p)
            det = ax*by - bx*ay
            if det < 1e-7:
                continue
            sample = lit(tex.filename, lighting(sub(tr, tl), sub(bl, tl)))
            x0 = max(0, floor(p[0] + min(ax, 0) + min(bx, 0)))
            x1 = min(width, ceil(p[0] + max(ax, 0) + max(bx, 0)))
            y0 = max(0, floor(p[1] + min(ay, 0) + min(by, 0)))
            y1 = min(height, ceil(p[1] + max(ay, 0) + max(by, 0)))
            for y in range(y0, y1):
                dy = y + .5 - p[1]
                for x in range(x0, x1):
                    dx = x + .5 - p[0]
                    a = (dx*by - dy*bx)/det
                    b = (dy*ax - dx*ay)/det
                    if not (0 <= a < 1 and 0 <= b < 1):
                        continue
                    depth = p[2] + a*az + b*bz
                    idx = y*width + x
                    if depth < self.depth[idx]:
                        color = sample[int(u + a*du), int(v + b*dv)]
                        if color[3]:
                            self.pixels[x, y] = color
                            self.depth[idx] = depth

    def shadow(self, geometry, opacity):
        mask = Image.new("RGBA", self.image.size)
        draw = ImageDraw.Draw(mask)
        for pts, _, _ in geometry:
            draw.polygon([self.project((x-.14*y, 0, z-.23*y))[:2] for x, y, z in pts],
                         (44, 42, 35, opacity))
        self.image.alpha_composite(mask)

    def finish(self):
        w, h = self.image.size
        return self.image.resize((w//2, h//2), Image.Resampling.BOX)


PAPER, INK, MUTED = "#f8f6ee", "#202f30", "#52625f"
RED, RULE, LIGHT = "#af452d", "#bdc3b9", "#f4f1e5"
TINT = ("#dfe8e7", "#eee6d6", "#e3e7d9")
WIDTH, MARGIN, COL, GAP = 2040, 60, 624, 24


@cache
def font(size, style):
    family = {"regular": "msyh.ttc", "bold": "msyhbd.ttc", "num": "consolab.ttf"}
    return ImageFont.truetype(family[style], size)


class Sheet:
    def __init__(self, height, title, page):
        self.im = Image.new("RGB", (WIDTH, height), PAPER)
        self.pen = ImageDraw.Draw(self.im)
        self.pen.rectangle((60, 45, 75, 108), RED)
        self.label(99, 73, title, 55, style="bold")
        self.label(1816, 75, "RegionMemes    /    Minecraft 26.3    /    第七批", 26,
                   MUTED, "rm", "bold")
        self.label(1980, 75, f"{page:02} / 02", 28, RED, "rm", "num")
        self.pen.line((60, 140, 1980, 140), INK, 3)

    def label(self, x, y, text, size, color=INK, anchor="lm", style="regular"):
        self.pen.text((x, y), text, font=font(size, style), fill=color, anchor=anchor)

    def paste(self, view, x, y):
        image = view.finish()
        self.im.paste(image, (x, y), image)


def overview(clips):
    sheet = Sheet(1440, "士兵姿态  /  双角度对照", 1)
    pen, label = sheet.pen, sheet.label
    pen.rectangle((0, 918, WIDTH, 1360), INK)
    label(60, 963, "首批场景  /  静态比例参照", 29, LIGHT, style="bold")
    label(1980, 963, "宽臂模型     × 0.9375     /     皮肤 64 × 64", 23, "#b4c8c3", "rm")
    for i, (key, clip) in enumerate(clips.items()):
        x = MARGIN + i*(COL + GAP)
        name, unit, _, _, angles = STUDIES[key]
        label(x, 205, f"0{i+1}", 38, RED, style="num")
        label(x+64, 203, name, 38, style="bold")
        label(x+82+len(name)*38, 206, "／  " + unit, 25, MUTED)
        pen.rectangle((x, 255, x+COL-1, 795), TINT[i])
        for j, (az, caption) in enumerate([(20, "前侧  20°"), (68, "斜侧  68°")]):
            cx = x + j*312
            label(cx+156, 292, caption, 22, MUTED, "mm", "bold")
            axis = 149 if j == 0 else (139, 97, 116)[i]
            view = View(312, 470, (axis, 435), 13.2, az, 8)
            model = list(positioned(clip))
            view.shadow(model, 46)
            view.draw(model)
            sheet.paste(view, cx, 316)
        label(x+COL/2, 845,
              f"头部 {angles[0]}°     躯干 {angles[2]}°     右臂 {angles[3]}°     左臂 {angles[4]}°",
              24, INK, "mm", "bold")
        if i:
            pen.line((x-12, 1016, x-12, 1308), "#425352", 2)
        view = View(COL, 368, (COL/2, 232), 6.7, 55, 21)
        view.draw(ground())
        view.shadow(positioned(clip, origin=(-10, 0, 14)), 78)
        view.draw(scene(clip))
        sheet.paste(view, x, 978)
    label(60, 1397, "局部 X 轴转角  /  头部正值为低头，手臂负值为前伸。左右以角色自身为准。", 23, MUTED)
    label(1980, 1397, "离线姿态稿     ·     非游戏截图", 22, MUTED, "rm")
    return sheet.im


def details(clips):
    sheet = Sheet(1720, "局部细节  /  回到待机", 2)
    pen, label = sheet.pen, sheet.label
    crops = [
        ("肩线与袖口", 36, 9, (285, 576), 21),
        ("帽檐与背包", 80, 2, (207, 628), 19.5),
        ("双手与急救包", -14, 5, (355, 596), 21),
    ]
    for i, (clip, (text, az, el, center, scale)) in enumerate(zip(clips.values(), crops)):
        x = MARGIN + i*(COL + GAP)
        label(x, 194, f"0{i+1}", 30, RED, style="num")
        label(x+55, 192, text, 30, style="bold")
        pen.rectangle((x, 235, x+COL-1, 615), TINT[i])
        view = View(COL, 381, center, scale, az, el)
        view.draw(positioned(clip))
        sheet.paste(view, x, 235)
    label(60, 685, "回待机分帧", 35, style="bold")
    label(1980, 685, "暂定 8 刻    /    每 2 刻取一帧    /    急救包只在 F00 显示", 24, MUTED, "rm")
    pen.rectangle((60, 736, 1979, 797), INK)
    label(87, 765, "角色状态", 23, LIGHT, style="bold")
    for j, tick in enumerate(range(0, 9, 2)):
        text = ["F00   保持", "F02", "F04", "F06", "F08   待机"][j]
        label(448 + j*340, 765, text, 24, LIGHT, "mm", "bold")
    for i, clip in enumerate(clips.values()):
        y = 798 + i*255
        pen.rectangle((60, y, 276, y+253), TINT[i])
        label(87, y+96, f"0{i+1}", 28, RED, style="num")
        label(87, y+146, clip["name"], 30, style="bold")
        pen.line((60, y+254, 1979, y+254), RULE, 2)
        for j, tick in enumerate(range(0, 9, 2)):
            x = 278+j*340
            view = View(340, 253, (158, 225), 6.55, 54, 6)
            model = list(positioned(clip, tick))
            view.shadow(model, 47)
            view.draw(model)
            sheet.paste(view, x, y)
    label(60, 1610, "模型坐标", 25, RED, style="bold")
    label(217, 1610, "颈部待机原点 (0, 0, 0)     ·     +X 向角色左侧     ·     +Y 向下     ·     −Z 朝前     ·     脚底 Y = 24", 24)
    label(60, 1664, "待机轴心", 25, RED, style="bold")
    label(217, 1664, "右肩 (−5, 2, 0)     ·     左肩 (5, 2, 0)     ·     右髋 (−1.9, 12, 0)     ·     左髋 (1.9, 12, 0)", 24)
    label(1980, 1664, "缩放前 16 单位 = 1 格", 23, MUTED, "rm")
    return sheet.im


def main():
    PREVIEW.mkdir(exist_ok=True)
    data = pose_data()
    path = Path(__file__).with_suffix(".json")
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    clips = read(path)["clips"]
    print(path, flush=True)
    for draw, suffix in [(overview, ""), (details, "-details")]:
        path = PREVIEW / f"art-emplaced-crew{suffix}.png"
        draw(clips).save(path)
        print(path, Image.open(path).size, flush=True)


if __name__ == "__main__":
    main()
