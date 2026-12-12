"""大型阵位显示资源。工作树根目录运行 python -I beatjapgun/tools/emplaced_frames.py。

26.3 CuboidModelElement 允许任意单轴角，from/to 各分量在 [-16,32] 内。
blocks.json 不含 entity/vehicle。只在离线构建时读原图，按面取色块，压到每款
一张 16×16 block/emplaced/<外观 id>。三个独立模型均无额外图集依赖。

接入 EmplacementRenderer 时按外观加载 block/emplaced/<外观 id>/{base,yaw,pitch}。
原实体坐标转为北向方块坐标 P = origin + scale * (x,y,z)，已烘入模型。
中心格地面 (8,0,8)，+X 东、+Y 上、-Z 北，16 单位一格。外层沿用方块朝向。
O = (8,rig.y,rig.z)，D = (0,rig.dy,rig.dz)，给 PoseStack 平移时除以 16。
base 固定，yaw 为 T(O) Ry(state.yaw) T(-O)，pitch 在同轴转向后再做
Rx(state.pitch) 和局部位移 kD，即 T(O) Ry(state.yaw) Rx(state.pitch) T(kD-O)。
这里角度直接用 Java 状态的符号。零姿态水平。展示角与位移为美术试值。
待接入时从 _preview/art-emplaced-frames/rigs.json 取各款 Rig 数值，勿套用首批
的轴心或预倾角。九二式按外观选择模型，共用同一 kind。预览清单不参与资源加载。
"""

import json
from dataclasses import dataclass
from functools import lru_cache
from itertools import product
from math import ceil, cos, dist, hypot, radians, sin
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjapgun"
PREVIEW = MOD.parent / "_preview/art-emplaced-frames"
LAYERS = ("base", "yaw", "pitch")


@dataclass(frozen=True)
class Frame:
    title: str
    scale: float
    z: float
    fixed_hull: tuple
    yaw: int
    pitch: int
    dz: float


# 保持纵横比，给转向和未旋转的 from/to 同时留边。hull 下标按旧 geo 的顺序。
TYPE92 = "type92_infantry_gun"
FRAMES = {
    TYPE92: Frame("九二式步兵炮", 1, 5.6, (0, 1), -22, 12, .64),
    "type41_mountain_gun": Frame("四一式山炮", .82, -5.1, (0, 1), -20, 11, .72),
    "bofors_75mm_mountain_gun": Frame("博福斯山炮", .82, 2.8, (0, 1), -7, 12, .78),
    "type94_37mm_at_gun": Frame("九四式速射炮", 1, 5, (0, 1), -20, 8, .68),
    "pak36": Frame("三七战防炮", .86, 4.5, (0, 1, 4, 6), -12, 8, .73),
    "type96_150mm_howitzer": Frame("九六式十五榴", .435, .4, (0, 1, 8, 9, 24, 25), -17, 13, .85),
    "sfh18": Frame("sFH 18 十五榴", .365, 6, (0, 1, 3, 10, 11, 12, 13, 20, 21, 22, 23),
                   -24, 14, .9),
}
SKINS = (TYPE92, TYPE92 + "_balu", *list(FRAMES)[1:])


def layer_of(kind, bone, index):
    if bone.startswith(("wheel_", "trail_")):
        return "base"
    if bone == "hull":
        return "base" if index in FRAMES[kind].fixed_hull else "yaw"
    if bone == "barrel":
        # 固定轴帽及侧面小件留在转向层，避免随动作从两侧滑出。
        if (kind == "type41_mountain_gun" and 4 <= index < 8
                or kind == TYPE92 and index == 18):
            return "yaw"
        return "pitch"
    return "yaw"  # shield 和两个 hatch_shield_*


def point(frame, x, y, z):
    return [round(n, 7) for n in (8 + frame.scale*x, frame.scale*y, frame.z + frame.scale*z)]


def element(frame, cube):
    # 逆转 VEHICLES.md 所述的 Bedrock 导出。每个长方体至多绕一轴旋转。
    x, y, z = cube["origin"]
    w, h, d = cube["size"]
    box = {"from": point(frame, -x-w, y, z), "to": point(frame, -x, y+h, z+d)}
    if "rotation" in cube:
        px, py, pz = cube["pivot"]
        rx, ry, rz = cube["rotation"]
        axis, angle = next((a, n) for a, n in zip("xyz", (-rx, -ry, rz)) if n)
        box["rotation"] = {"origin": point(frame, -px, py, pz), "axis": axis, "angle": angle}
    return box


def rotate(p, center, axis, angle):
    i, j = {"x": (1, 2), "y": (2, 0), "z": (0, 1)}[axis]
    u, v = p[i] - center[i], p[j] - center[j]
    c, s = cos(radians(angle)), sin(radians(angle))
    q = list(p)
    q[i], q[j] = center[i] + c*u - s*v, center[j] + s*u + c*v
    return q


def corners(box):
    points = product(*zip(box["from"], box["to"]))
    if r := box.get("rotation"):
        return [rotate(p, r["origin"], r["axis"], r["angle"]) for p in points]
    return list(points)


def rectangle(face):
    # 原图的顶底面以负宽高存储，转回正向。
    u, v = face["uv"]
    w, h = face["uv_size"]
    return min(u, u+w), min(v, v+h), max(u, u+w), max(v, v+h)


def accents(kind, groups, atlas, texture):
    """右下 8×8 留给原图的大面分色、折线和铆点，避免被全局平均色吃掉。"""
    def stamp(bones, ids, side, x, y, w, h):
        faces = [groups[b][i]["faces"][side] for b in bones.split() for i in ids]
        uv = (x, y, x+w, y+h)
        region = atlas.crop(faces[0]["uv"])
        tile = region.resize((w, h), Image.Resampling.BOX)
        # 对小于一个方块像素的细节，取同一采样区内和底色反差最大的原色。
        base = region.resize((1, 1), Image.Resampling.BOX).getpixel((0, 0))
        for j in range(h):
            for i in range(w):
                rect = (i*region.width//w, j*region.height//h,
                        (i+1)*region.width//w, (j+1)*region.height//h)
                pixels = region.crop(rect).getdata()
                mark = max(pixels, key=lambda p: dist(p, base))
                if dist(mark, base) > 19:
                    tile.putpixel((i, j), mark)
        texture.paste(tile, uv)
        for face in faces:
            face["tile"] = uv

    if kind == TYPE92:
        stamp("shield", [1], "north", 8, 8, 4, 6)
        stamp("shield", [2], "north", 12, 8, 4, 6)
        stamp("shield", [0], "north", 8, 14, 8, 2)
    elif kind == "type41_mountain_gun":
        for x, i in ((8, 0), (12, 6)):
            stamp("shield", [i], "north", x, 8, 4, 8)
    elif kind == "bofors_75mm_mountain_gun":
        stamp("shield", [0, 4], "up", 8, 8, 8, 4)
        stamp("shield", [2, 6], "up", 8, 12, 8, 4)
    elif kind == "type94_37mm_at_gun":
        stamp("shield", [5], "north", 8, 8, 6, 6)
        stamp("shield", [1], "north", 14, 8, 2, 6)
        stamp("shield", [0], "north", 8, 14, 8, 2)
    elif kind == "pak36":
        stamp("shield", [1], "north", 8, 8, 6, 3)
        stamp("shield", [2], "north", 8, 11, 6, 3)
        stamp("shield", [0], "north", 8, 14, 6, 2)
        stamp("wheel_l", range(12, 18), "west", 14, 8, 2, 8)
        for i in range(12, 18):
            groups["wheel_r"][i]["faces"]["east"]["tile"] = (14, 8, 16, 16)
    elif kind == "type96_150mm_howitzer":
        for x, i in ((8, 0), (12, 5)):
            stamp("shield", [i], "north", x, 8, 4, 6)
        stamp("trail_l trail_r", [6], "west", 8, 14, 8, 2)
    elif kind == "sfh18":
        stamp("trail_l trail_r", [1], "west", 8, 8, 8, 4)
        stamp("trail_l trail_r", [1], "east", 8, 12, 8, 4)


def swatches(atlas, boxes):
    """16 个底色保留材质差异，另选 8 种 4×4 纹理。全程无随机采样和抖动。"""
    samples, weights, solids = [], [], []
    for box in boxes:
        for face in box["faces"].values():
            x, y, u, v = face["uv"]
            if not (0 <= x < u <= atlas.width and 0 <= y < v <= atlas.height):
                raise ValueError(face)
            region = atlas.crop((x, y, u, v))
            samples.append(region.resize((4, 4), Image.Resampling.BOX))
            solids.append(region.resize((1, 1), Image.Resampling.BOX).getpixel((0, 0)))
            weights.append(((u-x)*(v-y))**.11)

    def choose(colors, count, selected):
        cost = [min((dist(c, s) for s in selected), default=1) for c in colors]
        result = []
        for _ in range(count):
            k = max(range(len(colors)), key=lambda i: weights[i]*cost[i])
            result.append(k)
            cost = [min(d, dist(c, colors[k])) for c, d in zip(colors, cost)]
        return sorted(result, key=lambda i: sum(colors[i]))

    texture = Image.new("RGB", (16, 16))
    palette = {}
    for i, k in enumerate(choose(solids, 16, [])):
        x, y = 2*(i % 4), 8+2*(i // 4)
        rect = (x, y, x+2, y+2)
        texture.paste(solids[k], rect)
        palette[rect] = solids[k]*16
    colors = [tuple(t.tobytes()) for t in samples]
    for i, k in enumerate(choose(colors, 8, palette.values())):
        x, y = 4*(i % 4), 4*(i // 4)
        rect = (x, y, x+4, y+4)
        texture.paste(samples[k], rect)
        palette[rect] = colors[k]
    faces = (f for box in boxes for f in box["faces"].values())
    for f, c in zip(faces, colors):
        f["tile"] = min(palette, key=lambda r: dist(c, palette[r]))
    return texture


def write_model(path, texture, elements):
    # 每块一行，便于对照原模型序号。
    rows = ",\n    ".join(json.dumps(e, separators=(",", ":")) for e in elements)
    path.write_text('{\n  "ambientocclusion": false,\n  "textures": {"particle": "#skin", "skin": "'
                    + texture + '"},\n  "elements": [\n    ' + rows + '\n  ]\n}\n', encoding="utf-8")


def generate(skin):
    kind = skin.removesuffix("_balu")
    frame = FRAMES[kind]
    geo = json.loads((ASSETS / f"geo/vehicle/{skin}.geo.json").read_text(encoding="utf-8"))
    geometry, = geo["minecraft:geometry"]
    desc = geometry["description"]
    atlas = Image.open(ASSETS / f"textures/entity/vehicle/{skin}.png").convert("RGB")
    if atlas.size != (desc["texture_width"], desc["texture_height"]):
        raise ValueError(skin)

    source, groups = [], {layer: [] for layer in LAYERS}
    bones = {b["name"]: b for b in geometry["bones"]}
    _, oy, oz = point(frame, *bones["barrel"]["pivot"])
    rig = {"y": oy, "z": oz, "dy": 0, "dz": frame.dz}
    by_bone = {}
    for name, bone in bones.items():
        by_bone[name] = []
        for i, cube in enumerate(bone.get("cubes", [])):
            box = element(frame, cube)
            box["faces"] = {s: {"uv": rectangle(f)} for s, f in cube["uv"].items()}
            source.append(box)
            by_bone[name].append(box)
            groups[layer_of(kind, name, i)].append(box)

    root = f"block/emplaced/{skin}"
    texture = swatches(atlas, source)
    accents(kind, by_bone, atlas, texture)
    texture = texture.quantize(20, Image.Quantize.MAXCOVERAGE, dither=Image.Dither.NONE)
    png = ASSETS / f"textures/{root}.png"
    png.parent.mkdir(exist_ok=True, parents=True)
    texture.save(png)
    folder = ASSETS / "models" / root
    folder.mkdir(exist_ok=True, parents=True)
    # 留一份未补脚底的原轮廓作对照。只向下延展两个款式的接地面。
    original = [corners(b) for b in source]
    for box in source:
        if 0 < box["from"][1] < .05:
            box["from"][1] = 0
        box["faces"] = {s: {"uv": f["tile"], "texture": "#skin"}
                        for s, f in box["faces"].items()}
    models = {}
    for layer, elements in groups.items():
        path = folder / f"{layer}.json"
        write_model(path, "beatjapgun:" + root, elements)
        model = json.loads(path.read_text(encoding="utf-8"))
        ref = model["textures"]["skin"].removeprefix("beatjapgun:")
        if ASSETS / f"textures/{ref}.png" != png:
            raise ValueError(ref)
        models[layer] = model["elements"]
    texture = Image.open(png).convert("RGB")
    if texture.size != (16, 16):
        raise ValueError(png)

    info = dict(kind=kind, origin=point(frame, 0, 0, 0), scale=frame.scale, rig=rig,
                model="beatjapgun:" + root + "/", texture="beatjapgun:" + root,
                counts={layer: len(boxes) for layer, boxes in models.items()},
                preview=dict(yaw=frame.yaw, pitch=frame.pitch, kick=1))
    return info, original, models, texture


# 顶点按 (小/大 X, 小/大 Y, 小/大 Z) 排列，面内顺序与 26.3 FaceInfo 一致。
FACES = {
    "north": (6, 4, 0, 2), "south": (3, 1, 5, 7), "east": (7, 5, 4, 6),
    "west": (2, 0, 1, 3), "up": (2, 3, 7, 6), "down": (1, 0, 4, 5),
}
DYES = {"base": (78, 100, 117), "yaw": (38, 151, 133), "pitch": (223, 116, 49)}


def pose(models, rig, yaw=0, pitch=0, kick=0):
    center = (8, rig["y"], rig["z"])
    scene = []
    for layer, boxes in models.items():
        for box in boxes:
            points = corners(box)
            if layer == "pitch":
                points = [rotate((x, y + kick*rig["dy"], z + kick*rig["dz"]), center, "x", pitch)
                          for x, y, z in points]
            if layer != "base":
                points = [rotate(p, center, "y", yaw) for p in points]
            scene.append((layer, points, box["faces"]))
    return scene


def views(models, info):
    end = info["preview"]
    yaw, pitch = end["yaw"], end["pitch"]
    sequence = [(0, 0, 0), (yaw, 0, 0), (yaw, pitch, 0), (yaw, pitch, 1), (0, 0, 0)]
    scenes = [pose(models, info["rig"], *angles) for angles in sequence]
    raw = [n for group in models.values() for b in group for key in ("from", "to") for n in b[key]]
    bounds = [[round(min(axis), 6) + 0., round(max(axis), 6)] for axis in
              zip(*(p for scene in scenes for _, points, _ in scene for p in points))]
    info["xyz"] = bounds
    (x0, x1), (y0, y1), (z0, z1) = bounds
    if min(raw + [x0, z0]) < -16 or max(raw + [x1, y1, z1]) > 32 or y0 != 0:
        raise ValueError((info["model"], min(raw), max(raw), bounds))
    return scenes


def camera(azimuth, elevation):
    a, e = radians(azimuth), radians(elevation)
    sa, ca, se, ce = sin(a), cos(a), sin(e), cos(e)

    def project(p):
        x, y, z = p
        h = sa*x - ca*z
        return -ca*x - sa*z, se*h - ce*y, ce*h + se*y
    return project


def fit(project, points, width, height, margin=0):
    xs, ys, _ = zip(*(project(p) for p in points))
    scale = min((width-2*margin)/(max(xs)-min(xs)), (height-2*margin)/(max(ys)-min(ys)))
    cx, cy = (max(xs)+min(xs))/2, (max(ys)+min(ys))/2

    def screen(p):
        x, y, z = project(p)
        return width/2 + (x-cx)*scale, height/2 + (y-cy)*scale, z
    return screen


def vertices(scene):
    return (p for _, points, _ in scene for p in points)


def light(o, u, v):
    # 从左上方照亮，大平面用统一明暗。法线随模型和各层变化。
    x, y, z = (a-b for a, b in zip(u, o))
    i, j, k = (a-b for a, b in zip(v, o))
    nx, ny, nz = j*z-k*y, k*x-i*z, i*y-j*x
    length = hypot(nx, ny, nz)
    direct = (.44*nx + .80*ny - .40*nz) / length
    return .78 + .17*ny/length + .41*max(0, direct)


def raster(image, depth, quad, texels, w, h):
    """正交投影四边形的深度缓冲。逐行插值，交叠方块不按中心深度排序。"""
    (x, y, z), b, _, a = quad
    ux, uy, uz = a[0]-x, a[1]-y, a[2]-z
    vx, vy, vz = b[0]-x, b[1]-y, b[2]-z
    det = ux*vy - uy*vx
    if det < 1e-7:
        return
    width, height = image.size
    pixels = image.load()
    du, dv = vy/det, -uy/det
    dz = du*uz + dv*vz
    edges = list(zip(quad, quad[1:]+quad[:1]))
    top = max(0, ceil(min(p[1] for p in quad)-.5))
    bottom = min(height, ceil(max(p[1] for p in quad)-.5))
    for row in range(top, bottom):
        sy = row+.5
        xs = [l + (sy-t)*(r-l)/(d-t) for (l, t, _), (r, d, _) in edges
              if t <= sy < d or d <= sy < t]
        left = max(0, ceil(min(xs)-.5))
        right = min(width, ceil(max(xs)-.5))
        u = ((left+.5-x)*vy - (sy-y)*vx)/det
        v = ((sy-y)*ux - (left+.5-x)*uy)/det
        zz = z + u*uz + v*vz
        line = depth[row]
        for col in range(left, right):
            if zz > line[col]:
                line[col] = zz
                pixels[col, row] = texels[min(h-1, int(v*h))*w + min(w-1, int(u*w))]
            zz += dz
            u += du
            v += dv


def render(scene, texture, screen, size, layers=False):
    width, height = size
    image = Image.new("RGBA", size)
    depth = [[-1e6]*width for _ in range(height)]
    for layer, points, faces in scene:
        points2d = [screen(p) for p in points]
        for side, face in faces.items():
            indices = FACES[side]
            tl, bl, _, tr = (points[i] for i in indices)
            shade = light(tl, tr, bl)
            tile = texture.crop(face["uv"])
            colors = [DYES[layer]]*(tile.width*tile.height) if layers else tile.getdata()
            pixels = [tuple(min(255, round(ch*shade)) for ch in rgb) for rgb in colors]
            raster(image, depth, [points2d[i] for i in indices], pixels, *tile.size)
    return image


def shadow(scene, screen, size):
    mask = Image.new("L", size)
    draw = ImageDraw.Draw(mask)
    for _, points, _ in scene:
        floor = [screen((x-.22*y, 0, z+.26*y))[:2] for x, y, z in points]
        for ids in FACES.values():
            draw.polygon([floor[i] for i in ids], 48)
    return mask.filter(ImageFilter.GaussianBlur(size[0]/260))


def profile(boxes):
    # 同一侧视窗口 [-16,32]，不缩放或平移单独的轮廓。
    mask = Image.new("L", (768, 352))
    draw = ImageDraw.Draw(mask)
    for points in boxes:
        xy = [(round((z+16)*16), round(330-y*16)) for x, y, z in points]
        for face in FACES.values():
            draw.polygon([xy[i] for i in face], 255)
    return mask


PAPER, PANEL, INK, GREY = "#f5f3eb", "#e7ebe2", "#183a35", "#50665e"
WARM, ORANGE, LIGHT = "#af4c27", "#ef9351", "#c6d7c9"
LANCZOS = Image.Resampling.LANCZOS


@lru_cache(None)
def font(size, face):
    return ImageFont.truetype({"b": "msyhbd.ttc", "r": "msyh.ttc", "m": "consola.ttf"}[face], size)


def text(draw, x, y, s, size=20, color=INK, face="r", anchor="lm"):
    draw.text((x, y), s, color, font(size, face), anchor=anchor)


def header(sheet, index, title, subtitle):
    draw = ImageDraw.Draw(sheet)
    draw.rectangle((0, 0, sheet.width, 106), INK)
    draw.rectangle((40, 30, 46, 76), ORANGE)
    text(draw, 66, 51, index, 30, ORANGE, "m")
    text(draw, 212, 50, title, 36, PAPER, "b")
    text(draw, sheet.width-42, 52, subtitle, 24, LIGHT, "m", "rm")
    return draw


def plate(scene, tex, project, size, *, center=None):
    w, h = size
    if center:
        # 从后侧观察共轴处，按同样的局部坐标裁切，保留真正的前后遮挡。
        a, b, _ = project(center)
        def screen(p):
            x, y, z = project(p)
            return w+(x-a)*w/8, h+(y-b)*w/8, z
    else:
        screen = fit(project, vertices(scene), w*2, h*2, 50)
    img = render(scene, tex, screen, (w*2, h*2), layers=bool(center))
    board = Image.new("RGB", img.size, PANEL)
    if not center:
        board.paste(INK, (0, 0, *img.size), shadow(scene, screen, img.size))
    board.paste(img, (0, 0), img)
    return board.resize(size, LANCZOS)


def plan(scene, tex):
    # 俯视保持东在右、北在上。斜线阴影只用于主图，不算作占地。
    size = 960
    def screen(p):
        x, y, z = p
        return (x+16)*20, (z+16)*20, y
    tile = Image.new("RGB", (size, size), "#edf0e7")
    draw = ImageDraw.Draw(tile)
    draw.rectangle((320, 320, 639, 639), "#d4e3d6")
    for i in range(0, size, 80):
        color, width = ("#88a093", 3) if i % 320 == 0 else ("#d6dfd3", 2)
        draw.line((0, i, size, i), color, width)
        draw.line((i, 0, i, size), color, width)
    draw.rectangle((1, 1, size-2, size-2), outline=GREY, width=4)
    img = render(scene, tex, screen, tile.size)
    tile.paste(img, (0, 0), img)
    return tile


def animation(scenes, texture):
    size = (784, 516)
    project = camera(-59, 21)
    screen = fit(project, (p for s in scenes for p in vertices(s)), *size, 24)
    frames = [render(s, texture, screen, size) for s in scenes]
    delta = ImageChops.difference(frames[0], frames[-1]).getbbox(alpha_only=False)
    if delta:
        raise ValueError(f"复位像素差异范围 {delta}")
    result = []
    for i, image in enumerate(frames):
        board = Image.new("RGB", size, PANEL)
        board.paste(INK, (0, 0, *size), shadow(scenes[i], screen, size))
        if i == 3:
            board.paste(ORANGE, (0, 0, *size), frames[2])
        board.paste(image, (0, 0), image)
        result.append(board)
    return result


def detail(index, title, skin, info, scene, texture, masks, hero, plan_view, frames):
    sheet = Image.new("RGB", (2096, 1320), PAPER)
    d = header(sheet, f"06 / {index:02}", title, skin)
    rig, end = info["rig"], info["preview"]
    sheet.paste(hero, (40, 136))
    text(d, 66, 171, "北向原姿态", 22, GREY, "b")
    text(d, 1110, 171, f"× {info['scale']:.3f}", 23, GREY, "m", "rm")
    text(d, 1160, 160, "放置网格", 24, INK, "b")
    text(d, 1640, 160, "北 ↑     3 × 3 格", 20, GREY, anchor="rm")
    sheet.paste(plan_view.resize((480, 480), LANCZOS), (1160, 202))
    x, y, z = info["xyz"]
    text(d, 1160, 722, "五帧水平包围盒", 20, GREY)
    text(d, 1640, 722, f"{(x[1]-x[0])/16:.2f} × {(z[1]-z[0])/16:.2f} 格", 22, INK, "b", "rm")
    text(d, 1160, 765, f"最低点  Y = {y[0]:.2f}", 20, GREY)
    text(d, 1640, 765, "每格 16 单位", 20, GREY, anchor="rm")
    for n, caption in enumerate(("原模剪影", "组合剪影")):
        ty = 160+n*192
        text(d, 1676, ty, caption, 21, INK, "b")
        if n:
            text(d, 2056, ty, f"相差 {info['profile_delta_px']} px", 19, GREY, anchor="rm")
        mask = masks[n].resize((368, 169), LANCZOS)
        sheet.paste(GREY if n == 0 else INK, (1680, ty+10, 2048, ty+179), mask)
    text(d, 1676, 545, "层间接缝", 21, INK, "b")
    text(d, 2056, 545, "动作峰值", 19, GREY, anchor="rm")
    seam = plate(scene, texture, camera(132, 14), (380, 220), center=(8, rig["y"], rig["z"]))
    sheet.paste(seam, (1676, 573))
    d.line((40, 824, 2056, 824), "#b9c8bc", 2)
    text(d, 40, 866, "动作序列", 25, INK, "b")
    text(d, 191, 867, "固定视角与比例，橙色残影标出位移前轮廓", 20, GREY)
    for n, name in enumerate(LAYERS):
        x = 1470 + 202*n
        d.rectangle((x, 858, x+17, 875), DYES[name])
        text(d, x+29, 866, f"{name}  {info['counts'][name]}", 21, GREY, "m")
    labels = [("初始", "0°"), ("转向", f"Y  {end['yaw']}°"), ("俯仰", f"X  +{end['pitch']}°"),
              ("动作峰值", "k = 1"), ("复位", "0 px")]
    for n, (caption, value) in enumerate(labels):
        x = 40 + 406*n
        sheet.paste(frames[n].resize((392, 258), LANCZOS), (x, 903))
        text(d, x+4, 1195, f"{n+1:02}   {caption}", 21, INK, "b")
        text(d, x+386, 1196, value, 22, WARM if n == 3 else GREY, "m", "rm")
    d.line((40, 1233, 2056, 1233), "#b9c8bc", 2)
    text(d, 40, 1273, f"模型原点  (8, 0, {info['origin'][2]:g})", 19, GREY)
    text(d, 535, 1273, f"共用轴心  (8, {rig['y']:g}, {rig['z']:g})", 19, GREY)
    text(d, 1130, 1273, f"峰值位移  (0, 0, {rig['dz']:g})", 19, GREY)
    text(d, 2056, 1273, "方块贴图   16 × 16", 19, GREY, anchor="rm")
    sheet.paste(texture.resize((48, 48), Image.Resampling.NEAREST), (1800, 1250))
    sheet.save(PREVIEW / f"{skin}.png")


def overview():
    sheet = Image.new("RGB", (2192, 2372), PAPER)
    d = header(sheet, "R6 / 04", "大型阵位    /    七种模型与八套外观", "REGION MEMES     /     3 × 3")
    for x, label in ((40, "原模剪影"), (349, "北向组合"), (873, "占地 · 北朝上"),
                     (1158, "转向"), (1512, "动作峰值"), (1868, "复位")):
        text(d, x, 147, label, 23, INK, "b")
    return sheet


def main():
    PREVIEW.mkdir(exist_ok=True, parents=True)
    sheet = overview()
    draw = ImageDraw.Draw(sheet)
    rigs = {}
    for index, skin in enumerate(SKINS, 1):
        info, source, models, tex = generate(skin)
        scenes = views(models, info)
        title = FRAMES[info["kind"]].title + (" · 八路" if skin.endswith("_balu") else "")
        masks = [profile(source), profile(points for _, points, _ in scenes[0])]
        info["profile_delta_px"] = ImageChops.difference(*masks).histogram()[255]
        hero = plate(scenes[0], tex, camera(-53, 21), (1094, 657))
        plan_view = plan(scenes[0], tex)
        frames = animation(scenes, tex)
        detail(index, title, skin, info, scenes[3], tex, masks, hero, plan_view, frames)
        rigs[skin] = info
        y = 180 + (index-1)*264
        draw.line((40, y, 2152, y), "#b9c8bc", 2)
        text(draw, 40, y+42, f"{index:02}", 23, WARM, "m")
        text(draw, 88, y+42, title, 22, INK, "b")
        sheet.paste(GREY, (40, y+61, 320, y+189), masks[0].resize((280, 128), LANCZOS))
        text(draw, 40, y+223, f"× {info['scale']:.3f}", 21, GREY, "m")
        sheet.paste(hero.resize((408, 245), LANCZOS), (349, y+10))
        sheet.paste(plan_view.resize((236, 236), LANCZOS), (825, y+14))
        for n, i in enumerate((1, 3, 4)):
            sheet.paste(frames[i].resize((336, 221), LANCZOS), (1106+355*n, y+22))
        print(skin, info["counts"], info["xyz"], "profile delta", info["profile_delta_px"],
              "px, reset 0 px", flush=True)
    text(draw, 40, 2330, "俯视图同尺度，近图按款取景。橙色残影为动作前的位置。", 20, GREY)
    text(draw, 2152, 2330, "BASE    /    YAW    /    PITCH", 21, GREY, "m", "rm")
    sheet.save(PREVIEW.with_suffix(".png"))
    (PREVIEW / "rigs.json").write_text(json.dumps(rigs, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
