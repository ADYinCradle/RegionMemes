"""北向阵位分件。运行 python -I beatjapgun/tools/emplaced_parts.py。

客户端接口（纯显示）
  独立加载 beatjapgun:block/emplaced/<id>/{base,yaw,pitch}，替代整模绘制。
  保留原方块局部坐标，16 单位 = 1 格，+X 东、+Y 上、-Z 北。着色乘白色。
  RIGS 的三项依次为共用轴心 O、零姿态前向 F、动作峰值位移 D（模型单位）。
  右手系，列向量。Y = T(O) Ry(-yaw) T(-O)，X = T(O) Rx(pitch) T(-O)。
  base 不动，yaw 层使用 Y，pitch 层使用 Y X T(k D)。以格渲染时 O、D 除以 16。
  yaw 从北向东为正，pitch 抬起为正，均为相对角度（度）。82 已内置 45°。
  当前朝向为 Ry(-yaw) Rx(pitch) F。k 平时为 0，动作时短暂置 1 再衰减到 0。
  方块朝向如由外层处理，绕格心 (8,8,8) 整体旋转一次，yaw 只传相对增量。
"""

import json
from math import cos, radians, sin, sqrt
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageChops, ImageDraw, ImageFont

heavy = run_path(str(Path(__file__).with_name("heavy_assets.py")))
renderer = heavy["renderer"]
BLOCK = heavy["ASSETS"] / "models/block"
PREVIEW = heavy["WORKTREE"] / "_preview/art-emplaced-pilot.png"

S = sqrt(.5)
RIGS = {
    "maxim_type24": ((8, 14.5, 10.15), (0, 0, -1), (0, 0, .80)),
    "type92_hmg":   ((8, 14.5, 10.15), (0, 0, -1), (0, 0, .65)),
    "mortar_82":    ((8, 2.48, 13.5), (0, S, -S), (0, -.60 * S, .60 * S)),
}


def split(name, elements):
    # 按 heavy_assets.py 的建模顺序取整组元素，保留各面 UV 及原有元素旋转。
    if name == "mortar_82":
        # 底板与窝座固定，前支架只转向，侧面两块小件与倾斜主体同动。
        return {"base": elements[:11], "yaw": elements[26:34],
                "pitch": elements[11:26] + elements[34:]}
    # 两套共用 tripod() 的前 14 块。仅最上方的黑色横座随水平角转动。
    return {"base": elements[:3] + elements[4:14], "yaw": elements[3:4],
            "pitch": elements[14:]}


def generate(name):
    original = json.loads((BLOCK / f"{name}.json").read_text(encoding="utf-8"))
    parts = {}
    for layer, elements in split(name, original["elements"]).items():
        path = BLOCK / "emplaced" / name / f"{layer}.json"
        heavy["put"](path, dict(original, elements=elements))
        parts[layer] = json.loads(path.read_text(encoding="utf-8"))
    return original, parts


def view(name, parts, yaw=0, pitch=0, kick=0, camera=(128, 19)):
    (ox, oy, oz), _, (dx, dy, dz) = RIGS[name]
    cy, sy = cos(radians(yaw)), sin(radians(yaw))
    cp, sp = cos(radians(pitch)), sin(radians(pitch))
    angles = tuple(map(radians, camera))

    def project(point, layer):
        x, y, z = point
        if layer == "pitch":
            x += kick * dx
            y, z = y + kick * dy - oy, z + kick * dz - oz
            y, z = oy + y * cp - z * sp, oz + y * sp + z * cp
        if layer != "base":
            x, z = x - ox, z - oz
            x, z = ox + x * cy - z * sy, oz + x * sy + z * cy
        return renderer["project"]((x, y, z), *angles)

    faces = []
    for layer, model in parts.items():
        for box in model["elements"]:
            points = [project(p, layer) for p in renderer["corners"](box)]
            for side, face in box["faces"].items():
                vertices = tuple(points[i] for i in renderer["FACE_CORNERS"][side])
                texture = model["textures"][face["texture"][1:]]
                tile = renderer["material"](texture, tuple(face["uv"]), side, 0)
                faces.append((vertices, tile))
    return faces


def silhouettes(name, original, parts):
    # 同一侧视窗口，每格 256 像素。差异计数在缩小贴入拼图之前完成。
    masks = []
    for models in ({"base": original}, parts):
        side = view(name, models, camera=(180, 0))
        image = renderer["render"](side, (-16, -21, 22, 1), 16, (608, 352))
        masks.append(image.getchannel("A").point(lambda a: 255 if a >= 128 else 0))
    delta = ImageChops.difference(*masks).histogram()[255]
    return masks, delta


def preview(rows):
    paper, ink, muted, accent = "#f6f4ed", "#223b35", "#546860", "#a44921"
    margin, label, width, height, gap = 30, 238, 388, 328, 10
    top = 144
    right = margin + label + (width + gap) * 4
    sheet = Image.new("RGB", (right + margin, top + (height + gap) * 3 + 20), paper)
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.truetype("msyhbd.ttc", 30)
    bold = ImageFont.truetype("msyhbd.ttc", 19)
    small = ImageFont.truetype("msyh.ttc", 15)
    mono = ImageFont.truetype("consola.ttf", 16)
    draw.rectangle((0, 0, sheet.width, 77), ink)
    draw.text((margin, 38), "地面阵位   /   分件动作预览", "white", title, anchor="lm")
    draw.text((right, 38), "原材质  ·  固定视角与比例  ·  橙色残影标示动作前位置",
              "#e2e7d9", small, anchor="rm")
    draw.text((margin, 111), "侧面剪影对照", ink, bold, anchor="lm")
    for col, (heading, note) in enumerate((
        ("默认", "北向"), ("转向", "向东 28°"), ("俯仰", "保持转向，再抬起"),
        ("动作峰值", "保持前帧角度"),
    )):
        x = margin + label + gap + col * (width + gap)
        draw.text((x + 12, 111), heading, ink, bold, anchor="lm")
        draw.text((x + width - 12, 111), note, muted, small, anchor="rm")

    # 所有帧使用同一比例，每行共用画框，保留实际的位移量。
    scale = min(min((width - 34) / (r - l), (height - 44) / (b - t))
                for _, _, _, _, (l, t, r, b), _ in rows)
    for row, (name, caption, angle, frames, extent, comparison) in enumerate(rows):
        y = top + row * (height + gap)
        draw.text((margin, y + 12), caption, ink, bold)
        draw.text((margin, y + 43), name, muted, mono)
        masks, delta = comparison
        for i, (mask, text) in enumerate(zip(masks, ("原模", "组合"))):
            line = y + 72 + 106 * i
            draw.text((margin, line + 50), text, muted, small, anchor="lm")
            sheet.paste(ink, (margin + 46, line, margin + 217, line + 99),
                        mask.resize((171, 99), Image.Resampling.LANCZOS))
        draw.text((margin, y + 302), f"剪影差异   {delta} px", accent if delta else ink,
                  small, anchor="lm")
        for col, faces in enumerate(frames):
            x = margin + label + gap + col * (width + gap)
            draw.rectangle((x, y, x + width - 1, y + height - 1), "#e5e9e2")
            image = renderer["render"](faces, extent, scale, (width, height))
            if col == 2:
                draw.text((x + 14, y + 12), f"+{angle}°", muted, mono)
                rest = image.getchannel("A")
            if col == 3:
                sheet.paste("#dfaa7e", (x, y, x + width, y + height), rest)
                draw.text((x + 14, y + 12), "k = 1", accent, mono)
            sheet.paste(image, (x, y), image)
    PREVIEW.parent.mkdir(exist_ok=True)
    sheet.save(PREVIEW)


def main():
    rows = []
    for name, caption, angle in (
        ("maxim_type24", "二四式马克沁", 10),
        ("type92_hmg", "九二式重机枪", 10),
        ("mortar_82", "民二十年式 82 毫米", 7),
    ):
        original, parts = generate(name)
        comparison = silhouettes(name, original, parts)
        poses = [(0, 0, 0), (28, 0, 0), (28, angle, 0), (28, angle, 1)]
        frames = [view(name, parts, *pose) for pose in poses]
        extent = renderer["bounds"]([face for frame in frames for face in frame])
        rows.append((name, caption, angle, frames, extent, comparison))
        print(name, {key: len(m["elements"]) for key, m in parts.items()},
              "silhouette delta (px):", comparison[1])
    preview(rows)


if __name__ == "__main__":
    main()
