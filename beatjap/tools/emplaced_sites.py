"""在工作树根运行 python -I beatjap/tools/emplaced_sites.py，生成离线布局与看样图。"""

import json
import math
import random
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont, ImageOps


TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
ASSETS = ROOT / "beatjap/src/main/resources/assets/beatjap"
CLIENT = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
LAYOUT = TOOLS / "emplaced_sites.json"
PREVIEW = ROOT / "_preview/art-emplaced-sites.png"
FITTINGS = run_path(str(TOOLS / "fort_fitting_assets.py"))
DIRS = ("north", "east", "south", "west")
CRATE = "beatjap:ammo_crate"
BOTTOM = {"type": "bottom", "waterlogged": "false"}
TILES = {
    "p": ("minecraft:packed_mud", {}),
    "w": ("minecraft:spruce_planks", {}),
    "o": ("minecraft:oak_planks", {}),
    "L": ("minecraft:spruce_log", {"axis": "y"}),
    "R": ("minecraft:spruce_slab", BOTTOM),
    "T": ("minecraft:lantern", {"hanging": "false", "waterlogged": "false"}),
    "C": (CRATE, {}),
    "s": ("beatjap:sandbag_slab", BOTTOM),
    "S": ("beatjap:sandbag", {"facing": "north"}),
    "E": ("beatjap:sandbag", {"facing": "east"}),
}

# 从北到南，依次为支撑面、摆放层、上层。点号不生成方块，也不清除世界中的方块。
def site(name, radius, *layers):
    n = len(layers[0])
    r = n // 2
    blocks = []
    for y, layer in enumerate(layers, -1):
        for z, row in enumerate(layer, -r):
            for x, key in enumerate(row, -r):
                if key != ".":
                    block, state = TILES[key]
                    blocks.append({"pos": [x, y, z], "id": block, "state": state})
    span = range(-radius, radius + 1)
    return {
        "name": name,
        "facing": "north",
        "size": [n, len(layers), n],
        "entry": [0, 0, r],
        "reserved": [[x, 0, z] for z in span for x in span],
        "crate": next(b["pos"] for b in blocks if b["id"] == CRATE),
        "blocks": blocks,
    }


def layouts():
    return {
        "coordinates": "相对 [x,y,z]，东、上、南为正。原点在预留区中心空格，支撑层 y=-1。size 为含支撑层的 [宽,高,深]。",
        "rotation": "以原点为轴，俯视顺时针每次 [x,y,z] → [-z,y,x]。所有坐标与水平 facing 同步旋转。",
        "placement": "仅 blocks 是放置清单。entry 为入口格，reserved 为空位，crate 引用清单中的唯一空箱。未列出的坐标不放置。",
        "sites": {
            "sandbag_machine_gun_shelter": site("沙袋机枪掩体", 0,
                ["wwwww", "wwwww", "wwoww", "wwwww", "wooow"],
                ["LSSSL", "L...L", "E..CE", "E...E", "s...s"],
                ["LT..L", "L...L", ".....", ".....", "....."],
                ["RRRRR", "RRRRR", ".....", ".....", "....."]),
            "mortar_position": site("迫击炮阵地", 0,
                ["..ppp..", ".ppppp.", "ppppppp", "pppoppp", "pppwppp", ".pwwwp.", "..www.."],
                ["..SSS..", ".LS.SL.", "s.....s", "E.C...E", "s.....s", ".S...S.", "..s.s.."],
                ["..sss..", ".T.....", ".......", ".......", ".......", ".......", "......."]),
            "artillery_position": site("炮兵阵地", 1,
                [".wwwwwww.", "wwwwwwwww", "wwwwwwwww", "wwwooowww", "wwwooowww",
                 "wwwooowww", "wwwwwwwww", "wwwwwwwww", ".wwwwwww."],
                [".LSSSSSL.", "E.......E", "E.......E", "E.....C.E", "L.......L",
                 "E.......E", "E.......E", "s.......s", ".Ss...sS."],
                [".Tss.ssT.", ".........", "s.......s", ".........", ".........",
                 ".........", ".........", ".........", "........."]),
        },
    }


def save_layout():
    # 每块一行，便于直接审阅坐标和状态的差异。
    data = layouts()
    lines = ["{"]
    for key in ("coordinates", "rotation", "placement"):
        lines.append(f'  "{key}": ' + json.dumps(data[key], ensure_ascii=False) + ",")
    lines.append('  "sites": {')
    entries = []
    for key, plan in data["sites"].items():
        blocks = plan.pop("blocks")
        header = ",\n".join(f'      "{k}": ' + json.dumps(v, ensure_ascii=False)
                             for k, v in plan.items())
        rows = ",\n".join("        " + json.dumps(b) for b in blocks)
        entries.append(f'    "{key}": {{\n{header},\n      "blocks": [\n{rows}\n      ]\n    }}')
    lines.extend([",\n".join(entries), "  }", "}"])
    LAYOUT.write_text("\n".join(lines) + "\n", encoding="utf-8")


def turn(pos):
    x, y, z = pos
    return -z, y, x


def neighbors(pos):
    x, y, z = pos
    return ((x-1, y, z), (x+1, y, z), (x, y, z-1), (x, y, z+1))


def check(plan, width, variants):
    blocks = {tuple(b["pos"]): b for b in plan["blocks"]}
    entry, crate = tuple(plan["entry"]), tuple(plan["crate"])
    pad = set(map(tuple, plan["reserved"]))
    span = range(-(width // 2), width // 2 + 1)
    assert pad == {(x, 0, z) for x in span for z in span}
    assert pad.intersection(neighbors(crate))
    assert len(blocks) == len(plan["blocks"])
    assert [p for p, b in blocks.items() if b["id"] == CRATE] == [crate]
    for direction in DIRS:
        floor = {(x, 0, z) for x, y, z in blocks if y == -1}
        assert pad <= floor and not any((x, 0, z) in pad for x, y, z in blocks if y >= 0)
        # 顶棚跨过空格，只需两端有支撑。
        edge = plan["size"][0] // 2
        for (x, y, z), b in blocks.items():
            along = x if direction in ("north", "south") else z
            if y >= 0 and (b["id"] != "minecraft:spruce_slab" or abs(along) == edge):
                assert (x, y-1, z) in blocks
        walk = floor - {(x, 0, z) for x, y, z in blocks if y in (0, 1)}
        assert entry in walk and any(p not in floor for p in neighbors(entry))
        # 中心留空前可走入全部预留格，日后即使占满也能走到箱旁。
        for filled in (False, True):
            allowed = walk - pad if filled else walk
            seen, queue = {entry}, [entry]
            for p in queue:
                for q in neighbors(p):
                    if q in allowed and q not in seen:
                        seen.add(q)
                        queue.append(q)
            assert seen.intersection(neighbors(crate)), direction
            if not filled:
                assert pad <= seen, direction
        turned = {}
        for p, b in blocks.items():
            state = b["state"]
            if "facing" in state:
                facing = DIRS[(DIRS.index(state["facing"]) + 1) % 4]
                state = {"facing": facing}
                assert "facing=" + facing in variants[b["id"]]
            turned[turn(p)] = {"id": b["id"], "state": state}
        blocks = turned
        entry, crate, pad = turn(entry), turn(crate), set(map(turn, pad))


def resources(jar):
    def read(path):
        return json.loads((ASSETS / (path + ".json")).read_text(encoding="utf-8"))

    variants, models, tiles = {}, {}, {}
    for block in dict.fromkeys(block for block, _ in TILES.values()):
        namespace, name = block.split(":")
        if namespace == "beatjap":
            variants[block] = read("blockstates/" + name)["variants"]
            model = models[name] = read("models/block/" + name)
            for tex in model["textures"].values():
                if not tex.startswith("#"):
                    key = tex.split("/")[-1]
                    tiles[key] = Image.open(ASSETS / f"textures/block/{key}.png").convert("RGBA")
        else:
            variants[block] = FITTINGS["vanilla_json"](jar, "blockstates/" + name)["variants"]
    return FITTINGS["Preview"](jar, tiles, models, variants)


def build(view, plan):
    # 沿用仓库的模型继承、UV 与朝向解析。waterlogged 不参与模型选择。
    stage = view.stage()
    cells = {}
    for b in plan["blocks"]:
        key = ",".join(f"{k}={v}" for k, v in b["state"].items() if k != "waterlogged")
        pos = tuple(b["pos"])
        view.block(stage, b["id"], pos, key)
        cells[pos] = stage.faces
        stage.faces = []
    return cells


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y*w-z*v, z*u-x*w, x*v-y*u


def minus(a, b):
    return tuple(x-y for x, y in zip(a, b))


def xy(p):
    return p[0] / p[2], p[1] / p[2]


def paint(image, corners, tex, whole=False):
    # 三个角点是齐次屏幕坐标。逆投影直接用 Pillow 的最近邻采样，保留像素边界。
    p, q, r = corners
    u, v = minus(q, p), minus(r, p)
    den = cross(u, v)
    if sum(a*b for a, b in zip(den, p)) <= 0:
        return
    left, top, right, bottom = 0, 0, *image.size
    if not whole:
        fourth = tuple(a+b for a, b in zip(q, v))
        xs, ys = zip(*map(xy, (p, q, r, fourth)))
        left, top = max(0, math.floor(min(xs))), max(0, math.floor(min(ys)))
        right, bottom = min(right, math.ceil(max(xs))), min(bottom, math.ceil(max(ys)))
        if left >= right or top >= bottom:
            return

    def shift(row):
        a, b, c = row
        return a, b, c + a*left + b*top

    a, b, c = shift(den)
    coefficients = (*(k*tex.width/c for k in shift(cross(v, p))),
                    *(k*tex.height/c for k in shift(cross(p, u))), a/c, b/c)
    patch = tex.transform((right-left, bottom-top), Image.Transform.PERSPECTIVE, coefficients,
                          Image.Resampling.NEAREST)
    image.paste(patch, (left, top), patch)


def surface(face):
    tex = face.texture
    if tuple(face.uv) != (0, 0, 16, 16):
        uv = face.uv
        if uv[0] > uv[2]:
            tex = tex.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            uv = (16-uv[0], uv[1], 16-uv[2], uv[3])
        tex = tex.crop(uv)
    if face.light != 1:
        tex = tex.point([round(i*face.light) for i in range(256)] * 3 + list(range(256)))
    return tex


def meadow(view, cells, n):
    # 草地与花草只作取景背景。图纸支撑面直接使用对应方块的上表面。
    rng = random.Random(8300 + n)
    grass = view.texture("block/grass_block_top")
    grass = ImageOps.colorize(grass.convert("L"), "#24361b", "#98bf60").convert("RGBA")
    meadow = Image.new("RGBA", (65*16, 65*16))
    stamps = [grass.rotate(i*90) for i in range(4)]
    for z in range(65):
        for x in range(65):
            meadow.paste(rng.choice(stamps), (x*16, z*16))
    for (x, y, z), faces in cells.items():
        if y == -1:
            top = next(f for f in faces if all(p[1] == 0 for p in f.points))
            meadow.paste(top.texture, ((x+32)*16, (z+32)*16))
    sprig = view.texture("block/short_grass")
    tinted = ImageOps.colorize(sprig.convert("L"), "#304518", "#add45c").convert("RGBA")
    tinted.putalpha(sprig.getchannel("A"))
    flowers = [view.texture("block/" + name) for name in ("poppy", "dandelion")]
    props = {}
    for z in range(-n-6, n+1):
        for x in range(-n-6, n+7):
            if max(abs(x), abs(z)) <= n//2 or (abs(x) < 2 and z > 0):
                continue
            if rng.random() < .14:
                tile = rng.choice(flowers) if rng.random() < .13 else tinted
                props[x, 0, z] = [view.face(((16*x+1, 16, 16*z+a), (16*x+15, 16, 16*z+b),
                                             (16*x+1, 0, 16*z+a)), tile, 1)
                                  for a, b in ((1, 15), (15, 1))]
    return meadow, props


def perspective(view, plan, cells, size, yaw, pitch):
    n = plan["size"][0]
    width, height = size
    az, el = math.radians(yaw), math.radians(pitch)
    sa, ca, se, ce = math.sin(az), math.cos(az), math.sin(el), math.cos(el)
    distance = 2.1*n
    cx, cz = distance*ce*sa, distance*ce*ca

    def camera(p):
        x, y, z = p
        x, y, z = x/16-.5, y/16, z/16-.5
        along = x*sa + z*ca
        return x*ca-z*sa, along*se-y*ce, distance-along*ce-y*se

    bounds = [xy(camera(p)) for fs in cells.values() for f in fs for p in f.points if p[1] >= 0]
    xs, ys = zip(*bounds)
    focal = min((width-96)/(max(xs)-min(xs)), (height-72)/(max(ys)-min(ys)))
    dx = (width-focal*(max(xs)+min(xs)))/2
    dy = (height-focal*(max(ys)+min(ys)))/2

    def project(p):
        u, v, w = camera(p)
        return u*focal + dx*w, v*focal + dy*w, w

    image = Image.new("RGB", size, "#77984b")
    grass, props = meadow(view, cells, n)
    paint(image, list(map(project, ((-512, 0, -512), (528, 0, -512), (-512, 0, 528)))), grass, True)
    objects = {p: fs for p, fs in cells.items() if p[1] >= 0}
    shadow = Image.new("L", size)
    draw = ImageDraw.Draw(shadow)
    for faces in objects.values():
        for f in faces:
            p, q, r = f.points
            end = tuple(a+b-c for a, b, c in zip(q, r, p))
            draw.polygon([xy(project((x+.46*y, 0, z-.32*y))) for x, y, z in (p, q, end, r)], 90)
    image.paste("#201c2a", mask=shadow)

    def order(pos):
        x, y, z = pos
        return y, -((x-cx)**2 + (z-cz)**2)

    # 同层按离相机由远至近绘制，各模型都在所属体素内。
    objects.update(props)
    for pos in sorted(objects, key=order):
        for face in objects[pos]:
            points = [project(p) for p in face.points]
            if min(p[2] for p in points) > .2:
                paint(image, points, surface(face))
    return image


INK, PAPER, MUTED = "#172c38", "#fcf4df", "#abc0c8"
MINT, GOLD = "#6ff7d5", "#ffc960"
SIZE = (1624, 1962)


def label(image, x, y, text, size, color=PAPER, bold=False, anchor="lm"):
    name = "msyhbd.ttc" if bold else "msyh.ttc"
    font = ImageFont.truetype(str(Path("C:/Windows/Fonts") / name), size)
    ImageDraw.Draw(image).text((x, y), text, fill=color, font=font, anchor=anchor)


def overhead(board, cy, plan, cells):
    n = plan["size"][0]
    step = 432 // n
    side = n*step
    cx = 1328
    x0, z0 = cx-side//2, cy-side//2
    # 俯视沿用同一组模型的最高可见面，包括半砖与灯笼。
    grid = Image.new("RGB", (side, side), "#203846")
    for (x, y, z), faces in cells.items():
        for face in faces:
            corners = [((u/16+n//2)*step, (w/16+n//2)*step, 1) for u, _, w in face.points]
            paint(grid, corners, surface(face))
    board.paste(grid, (x0, z0))
    draw = ImageDraw.Draw(board, "RGBA")
    for i in range(n+1):
        u, v = x0+i*step, z0+i*step
        draw.line((u, z0, u, z0+side), "#e3f4fc95", 1)
        draw.line((x0, v, x0+side, v), "#e3f4fc95", 1)
        if i < n:
            t = str(i-n//2)
            label(board, u+step//2, z0-17, t, 16, MUTED, anchor="mm")
            label(board, x0-18, v+step//2, t, 16, MUTED, anchor="mm")
    label(board, x0+side+19, z0-17, "X", 17, PAPER, True, "mm")
    label(board, x0-18, z0+side+17, "Z", 17, PAPER, True, "mm")
    for group, color in ((plan["reserved"], MINT), ([plan["crate"]], GOLD)):
        for x, _, z in group:
            left, top = x0+(x+n//2)*step, z0+(z+n//2)*step
            box = (left+2, top+2, left+step-2, top+step-2)
            draw.rectangle(box, fill=color+"46", outline=INK, width=5)
            draw.rectangle(box, outline=color, width=3)
    ex, _, ez = plan["entry"]
    u, v = cx+ex*step, z0+(ez+n//2+1)*step
    draw.polygon([(u, v+4), (u-11, v+16), (u+11, v+16)], PAPER)
    label(board, u+19, v+12, "入口", 16)


def sheet(view, plans):
    board = Image.new("RGB", SIZE, INK)
    draw = ImageDraw.Draw(board)
    draw.rectangle((40, 34, 112, 94), GOLD)
    label(board, 76, 63, "08", 35, INK, True, "mm")
    label(board, 134, 61, "一键工事  /  留空场地", 38, bold=True)
    label(board, 546, 68, "Minecraft 26.3    ·    离线预览", 21, MUTED)
    for x, color, text in ((1086, MINT, "预留空格"), (1260, GOLD, "空箱")):
        draw.rectangle((x, 53, x+22, 75), outline=color, width=3)
        label(board, x+36, 63, text, 21)
    label(board, 1584, 63, "俯视  ↑ 北", 21, anchor="rm")
    cameras = [(-16, 28), (22, 30), (-21, 32)]
    for i, ((key, plan), camera) in enumerate(zip(plans.items(), cameras, strict=True)):
        top = 126+i*594
        draw.line((40, top, 1584, top), "#45606c", 2)
        label(board, 40, top+41, f"0{i+1}", 26, GOLD, True)
        label(board, 100, top+40, plan["name"], 29, bold=True)
        label(board, 359, top+42, key, 21, MUTED)
        n, _, d = plan["size"]
        pad = math.isqrt(len(plan["reserved"]))
        label(board, 1086, top+41, f"占地  {n}×{d}", 21, PAPER, True)
        label(board, 1230, top+41, f"预留  {pad}×{pad}", 21, MINT, True)
        label(board, 1584, top+41, f'箱位  {tuple(plan["crate"])}', 21, GOLD, True, "rm")
        cells = build(view, plan)
        board.paste(perspective(view, plan, cells, (1012, 492), *camera), (40, top+77))
        overhead(board, top+327, plan, cells)
    label(board, 40, 1929, "中心空格为原点   /   支撑层 Y = −1   /   网格每格 1 方块", 18, MUTED)
    label(board, 1584, 1929, "彩框、箭头及外围草地仅用于预览", 18, MUTED, anchor="rm")
    return board


def main():
    save_layout()
    plans = json.loads(LAYOUT.read_text(encoding="utf-8"))["sites"]
    with ZipFile(CLIENT) as jar:
        view = resources(jar)
        for plan, width in zip(plans.values(), (1, 1, 3), strict=True):
            check(plan, width, view.states)
            print(plan["name"], plan["size"], len(plan["blocks"]), "块，四向检查通过")
        board = sheet(view, plans)
        for name, tile in view.tiles.items():
            # 26.3 原版灯笼是三帧竖排，模型按首帧 UV 取样。
            assert tile.size == ((16, 48) if name == "minecraft:block/lantern" else (16, 16)), name
        PREVIEW.parent.mkdir(exist_ok=True)
        board.save(PREVIEW)
    with Image.open(PREVIEW) as png:
        assert png.size == SIZE
        print(PREVIEW, png.size)


if __name__ == "__main__":
    main()
