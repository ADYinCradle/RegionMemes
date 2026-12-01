"""Generate the RegionMemes manhole shield with Python 3.10+ and Pillow 12.

Run from the worktree with python -I region-meme/tools/manhole_shield_assets.py.
"""

import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "region-meme/common/src/main/resources/assets/regional_memes"
ITEM = "manhole_shield"
LOCATION = f"regional_memes:item/{ITEM}"
FACE_SIZE = 128
ATLAS_SIZE = 256
SWATCHES = {
    "rim": (6, (64, 65, 61)),
    "bevel": (54, (91, 89, 78)),
    "weld": (102, (79, 67, 58)),
    "handle": (150, (66, 63, 56)),
    "worn": (198, (107, 102, 89)),
}

# Original tooling marks, drawn on a 16-unit grid and cast into the face.
GLYPHS = {
    "污": (
        [(1, 2), (3, 3)], [(1, 6), (3, 7)], [(1, 14), (4, 10)],
        [(6, 2), (14, 2)], [(5, 6), (15, 6)],
        [(8, 6), (7, 10), (13, 10), (12, 14), (10, 14)],
    ),
    "水": (
        [(8, 1), (8, 14), (6, 14)], [(1, 5), (6, 5), (4, 10), (1, 13)],
        [(14, 4), (10, 8)], [(8, 5), (11, 10), (15, 13)],
    ),
    "郑": (
        [(2, 1), (4, 3)], [(7, 1), (6, 3)], [(1, 4), (8, 4)],
        [(1, 8), (8, 8)], [(5, 4), (4, 10), (1, 14)], [(5, 9), (8, 13)],
        [(10, 15), (10, 2), (15, 2), (13, 6), (15, 9), (14, 11), (12, 11)],
    ),
    "州": (
        [(4, 1), (4, 10), (2, 14)], [(9, 2), (9, 13)], [(14, 1), (14, 15)],
        [(2, 5), (1, 8)], [(6, 5), (7, 8)], [(11, 5), (12, 8)],
    ),
    "市": (
        [(7, 1), (8, 3)], [(1, 4), (15, 4)], [(8, 5), (8, 15)],
        [(3, 13), (3, 7), (13, 7), (13, 12), (11, 12)],
    ),
    "政": (
        [(1, 2), (8, 2)], [(5, 2), (5, 12)], [(2, 6), (2, 12)],
        [(5, 6), (8, 6)], [(1, 13), (8, 12)], [(11, 1), (11, 4), (9, 7)],
        [(10, 4), (15, 4)], [(14, 4), (13, 9), (11, 12), (8, 15)],
        [(10, 7), (12, 11), (15, 15)],
    ),
}


def lettering():
    mask = Image.new("L", (FACE_SIZE, FACE_SIZE))
    pen = ImageDraw.Draw(mask)
    for word, x, y, scale, width in (
        ("污水", 33, 45, 1.83, 4),
        ("郑州市政", 33, 77, 0.89, 1),
    ):
        for char in word:
            for stroke in GLYPHS[char]:
                points = [(round(x + u * scale), round(y + v * scale)) for u, v in stroke]
                pen.line(points, fill=255, width=width, joint="curve")
            x += 18 * scale
    return mask


def clamp(value, low=0, high=1):
    return max(low, min(high, value))


def band(value, start, end, bevel=1):
    return clamp(min(value - start, end - value) / bevel + 0.5)


def patches(x, y, spots):
    return max(1 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2 for cx, cy, rx, ry in spots)


def cast_face(back):
    rng = random.Random(815 if back else 624)
    mask = lettering()
    letters = mask.load()
    size = FACE_SIZE
    height = [[0.0] * size for _ in range(size)]
    patina = [[0.0] * size for _ in range(size)]
    rust = ((-37, -39, 11, 5), (42, 32, 9, 5), (23, -53, 6, 4), (-15, 54, 9, 4))
    if back:
        rust += ((-2, -24, 14, 8), (5, 24, 14, 9), (-33, 32, 13, 8), (34, 45, 12, 6))
    for row in range(size):
        y = row - 63.5
        for col in range(size):
            x = col - 63.5
            radius = math.hypot(x, y)
            h = 0.72 * band(radius, 59.1, 62.8, 1.9)
            if back:
                h += 0.69 * band(radius, 49.7, 54.3, 2)
                h += 0.38 * band(radius, 29.8, 34, 2)
                rib = min(abs(x), abs(y))
                h += 0.73 * band(radius, 11, 52, 3) * band(rib, -2, 3.4, 1.9)
                weld_radius = math.hypot(x * 0.8, (abs(y) - 24) * 1.6)
                h += band(weld_radius, 7.3, 9.8, 1.5) * rng.uniform(0.35, 0.96)
            else:
                h -= 0.37 * band(radius, 58.2, 59.2)
                pitch = (math.atan2(y, x) / math.tau * 30 + (radius - 54) * 0.043) % 1
                h += 1.08 * band(radius, 51.4, 57.5, 1.7) * band(pitch, 0.18, 0.77, 0.20)
                h += 0.74 * band(radius, 45.6, 48.1, 1.4)
                h -= 0.27 * band(radius, 42.4, 44.7, 1.4)
                h += 0.5 * band(radius, 37.5, 39.5, 1.3)
                h += 0.12 * clamp((37 - radius) / 3)
                slot = math.hypot(max(abs(abs(x) - 43) - 0.9, 0), max(abs(y + 1) - 3.1, 0))
                h += 0.41 * band(slot, 1.8, 2.9, 0.9)
                h -= 1.2 * band(slot, -1, 1.65, 1)
                h += letters[col, row] / 255 * (1.26 if row >= 77 else 1.14)
            height[row][col] = h
            patina[row][col] = clamp(patches(x, y, rust) + rng.uniform(-0.36, 0.21))

    image = Image.new("RGB", (size, size))
    base = (65, 65, 61) if back else (69, 71, 67)
    dirt = ((-22, 37, 12, 9), (13, 47, 16, 9), (36, 24, 9, 10))
    for row in range(size):
        for col in range(size):
            h = height[row][col]
            nw = height[max(0, row - 1)][max(0, col - 1)]
            se = height[min(size - 1, row + 1)][min(size - 1, col + 1)]
            grain = rng.randrange(-5, 6) + (rng.randrange(-17, -6) if rng.random() < 0.08 else 0)
            relief = (26 if back else 35) * h + 19 * (se - nw)
            oxide = patina[row][col]
            # Coarse, broken earth stains under the weld and on the lower rear rim.
            mud = clamp(patches(col - 64, row - 64, dirt) + rng.uniform(-0.5, 0.1)) if back else 0
            stain = (31 * oxide + 26 * mud, 4 * oxide + 17 * mud, -14 * oxide + 3 * mud)
            rgb = tuple(round(clamp(c + relief + grain + tint, 0, 255)) for c, tint in zip(base, stain))
            image.putpixel((col, row), rgb)
    return image


def texture_atlas():
    atlas = Image.new("RGB", (ATLAS_SIZE, ATLAS_SIZE), (64, 63, 57))
    atlas.paste(cast_face(False), (0, 0))
    atlas.paste(cast_face(True), (FACE_SIZE, 0))
    rng = random.Random(2603)
    for name, (left, base) in SWATCHES.items():
        for y in range(144, 184):
            for x in range(left - 2, left + 38):
                grain = rng.randrange(-9, 10)
                ridge = 12 if (y - 146) % 9 == 0 and name in ("weld", "handle") else 0
                oxide = (26, 6, -7) if rng.random() < (0.28 if name == "weld" else 0.09) else (0, 0, 0)
                rgb = tuple(c + grain + ridge + rust for c, rust in zip(base, oxide))
                atlas.putpixel((x, y), rgb)
    return atlas


def uv(*pixels):
    return [round(p * 16 / ATLAS_SIZE, 5) for p in pixels]


def swatch(name):
    left, _ = SWATCHES[name]
    return uv(left, 146, left + 36, 182)


def cuboid(start, end, material, sides=("north", "south", "west", "east", "up", "down")):
    faces = {side: {"uv": swatch(material), "texture": "#iron"} for side in sides}
    return {"from": start, "to": end, "faces": faces}


def disc(radius, z_back, z_front, material, show_back):
    # Contiguous quarter-unit bands, merged wherever the stepped widths agree.
    rows = []
    for row in range(64):
        y = row / 4
        dy = y + 0.125 - 8
        half_width = round(4 * math.sqrt(max(0, radius * radius - dy * dy))) / 4
        if half_width == 0:
            continue
        if rows and rows[-1][1] == y and rows[-1][2] == half_width:
            rows[-1] = (rows[-1][0], y + 0.25, half_width)
        else:
            rows.append((y, y + 0.25, half_width))
    for index, (low, high, width) in enumerate(rows):
        sides = ["south", "west", "east"]
        if show_back:
            sides.append("north")
        if not index or width > rows[index - 1][2]:
            sides.append("down")
        if index == len(rows) - 1 or width > rows[index + 1][2]:
            sides.append("up")
        left, right = 8 - width, 8 + width
        part = cuboid([left, low, z_back], [right, high, z_front], material, sides)
        # Sample an uninterrupted casting on both faces. North is mirrored in X.
        if show_back:
            part["faces"]["north"]["uv"] = uv(128 + (16 - right) * 8, (16 - high) * 8,
                                               128 + (16 - left) * 8, (16 - low) * 8)
        part["faces"]["south"]["uv"] = uv(left * 8, (16 - high) * 8, right * 8, (16 - low) * 8)
        yield part


def geometry():
    elements = list(disc(7.98, 7.60, 8.96, "rim", show_back=True))
    elements.extend(disc(7.60, 8.96, 9.29, "bevel", show_back=False))
    for low in (4.44, 10.40):
        elements.extend((
            cuboid([6.83, low, 7.13], [9.17, low + 1.16, 7.61], "weld"),
            cuboid([7.22, low + 0.19, 5.04], [8.78, low + 0.99, 7.18], "handle"),
        ))
    elements.extend((
        cuboid([7.28, 5.03, 4.72], [8.72, 10.97, 5.77], "handle"),
        cuboid([7.49, 5.26, 4.57], [8.51, 10.74, 4.73], "worn"),
        cuboid([7.12, 5.04, 4.64], [8.88, 5.52, 5.83], "weld"),
        cuboid([7.12, 10.45, 4.64], [8.88, 10.94, 5.83], "weld"),
    ))
    return elements


def pose(rotation, translation, scale):
    return {"rotation": rotation, "translation": translation, "scale": [scale] * 3}


# From the 26.3 client's shield and shield_blocking displays. Cuboids are
# centered at (8, 8, 8), so translations account for the different render origin.
# The casting faces south (+Z), matching the shield after the special transform.
IDLE = {
    "thirdperson_righthand": pose([0, 90, 0], [2, -2, 4], 1),
    "thirdperson_lefthand": pose([0, 90, 0], [2, -2, 4], 1),
    "firstperson_righthand": pose([0, 161, 5], [0.5, -3, -5.75], 1.04),
    "firstperson_lefthand": pose([0, 161, 5], [0.5, -3, -5.75], 1.04),
    "gui": pose([12, -19, -5], [0, 0, 0], 0.88),
    "fixed": pose([0, 180, 0], [0, 0, 0], 0.82),
    "on_shelf": pose([0, 0, 0], [0, 7, 0], 0.82),
    "ground": pose([0, 0, 0], [0, 3, 0], 0.36),
}
BLOCKING = {
    "thirdperson_righthand": pose([45, 155, 0], [0.4, -2.2, 0], 1),
    "thirdperson_lefthand": pose([45, 155, 0], [0.9, -1.4, -0.4], 1),
    "firstperson_righthand": pose([4, 170, -8], [-2.7, 1.5, -6.5], 1.10),
    "firstperson_lefthand": pose([4, 170, -8], [-2.7, 1.5, -6.5], 1.10),
}


def put_json(path, data, elements=()):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as out:
        body = json.dumps(data, ensure_ascii=False, indent=2)
        if elements:
            # Keep each cuboid together, as in the armory asset generator.
            boxes = ",\n    ".join(json.dumps(box, separators=(",", ":")) for box in elements)
            body = body[:-2] + ',\n  "elements": [\n    ' + boxes + "\n  ]\n}"
        out.write(body + "\n")



# Quad corner order from the 26.3 client's FaceInfo (top-left first in UV space).
CORNERS = {
    "north": ((1, 1, 0), (1, 0, 0), (0, 0, 0), (0, 1, 0)),
    "south": ((0, 1, 1), (0, 0, 1), (1, 0, 1), (1, 1, 1)),
    "west": ((0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)),
    "east": ((1, 1, 1), (1, 0, 1), (1, 0, 0), (1, 1, 0)),
    "up": ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)),
    "down": ((0, 0, 1), (0, 0, 0), (1, 0, 0), (1, 0, 1)),
}


def rotate(angles, vertex):
    rx, ry, rz = map(math.radians, angles)
    x, y, z = vertex
    x, y = math.cos(rz) * x - math.sin(rz) * y, math.sin(rz) * x + math.cos(rz) * y
    x, z = math.cos(ry) * x + math.sin(ry) * z, -math.sin(ry) * x + math.cos(ry) * z
    y, z = math.cos(rx) * y - math.sin(rx) * z, math.sin(rx) * y + math.cos(rx) * z
    return x, y, z


def draw_model(canvas, atlas, elements, display, focal, camera_offset, left_hand=False):
    """Project the game's cuboid faces and UVs with nearest-neighbor sampling."""
    width, height = canvas.size
    pixels = canvas.load()
    texels = atlas.load()
    depth = [0.0] * (width * height)
    rx, ry, rz = display["rotation"]
    tx, ty, tz = display["translation"]
    if left_hand:
        ry, rz, tx = -ry, -rz, -tx  # ItemTransform's left-hand correction
    offset = tuple(a + b for a, b in zip((tx, ty, tz), camera_offset))

    def to_camera(vertex):
        centered = tuple((coord - 8) * scale for coord, scale in zip(vertex, display["scale"]))
        return tuple(a + b for a, b in zip(rotate((rx, ry, rz), centered), offset))

    def triangle(a, b, c, light):
        ax, ay, az, au, av = a
        bx, by, bz, bu, bv = b
        cx, cy, cz, cu, cv = c
        det = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(det) < 1e-8:
            return
        for y in range(max(0, math.floor(min(ay, by, cy))), min(height, math.ceil(max(ay, by, cy)))):
            for x in range(max(0, math.floor(min(ax, bx, cx))), min(width, math.ceil(max(ax, bx, cx)))):
                dx, dy = x + 0.5 - cx, y + 0.5 - cy
                wa = ((by - cy) * dx + (cx - bx) * dy) / det
                wb = ((cy - ay) * dx + (ax - cx) * dy) / det
                wc = 1 - wa - wb
                if min(wa, wb, wc) < -1e-8:
                    continue
                za, zb, zc = wa * az, wb * bz, wc * cz
                inv_z = za + zb + zc
                index = y * width + x
                if inv_z > depth[index]:
                    depth[index] = inv_z
                    u = int((za * au + zb * bu + zc * cu) / inv_z)
                    v = int((za * av + zb * bv + zc * cv) / inv_z)
                    rgb = texels[min(u, ATLAS_SIZE - 1), min(v, ATLAS_SIZE - 1)]
                    pixels[x, y] = tuple(round(ch * light) for ch in rgb)

    for box in elements:
        bounds = box["from"], box["to"]
        for face, spec in box["faces"].items():
            corners = [to_camera(tuple(bounds[k][i] for i, k in enumerate(indices))) for indices in CORNERS[face]]
            a, b, c, _ = corners
            ux, uy, uz = (j - i for i, j in zip(a, b))
            vx, vy, vz = (j - i for i, j in zip(a, c))
            normal = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
            if sum(n * p for n, p in zip(normal, a)) >= 0:
                continue
            length = math.hypot(*normal)
            nx, ny, nz = (n / length for n in normal)
            light = 0.79 + 0.21 * clamp(-0.32 * nx + 0.56 * ny + 0.76 * nz)
            u, v, s, t = (p * ATLAS_SIZE / 16 for p in spec["uv"])
            quad = [(width / 2 - focal * x / z, height / 2 + focal * y / z, -1 / z, tu, tv)
                    for (x, y, z), (tu, tv) in zip(corners, ((u, v), (u, t), (s, t), (s, v)))]
            triangle(quad[0], quad[1], quad[2], light)
            triangle(quad[0], quad[2], quad[3], light)


def backdrop(size, first_person=False):
    image = Image.new("RGB", size)
    pen = ImageDraw.Draw(image)
    top, bottom = ((133, 148, 147), (84, 91, 71)) if first_person else ((139, 135, 123), (102, 100, 93))
    for y in range(size[1]):
        amount = y / (size[1] - 1)
        color = tuple(round(a + (b - a) * amount) for a, b in zip(top, bottom))
        pen.line((0, y, size[0], y), fill=color)
    if first_person:
        cx, cy = size[0] // 2, size[1] // 2
        pen.line((cx - 5, cy, cx + 5, cy), fill="#dadad2")
        pen.line((cx, cy - 5, cx, cy + 5), fill="#dadad2")
    return image


def preview(atlas, elements):
    front = backdrop((398, 398))
    rear = backdrop((398, 398))
    blocking = backdrop((544, 306), first_person=True)
    draw_model(front, atlas, elements, pose(IDLE["gui"]["rotation"], [0, 0, 0], 1), 720, (0, 0, -34))
    draw_model(rear, atlas, elements, pose([12, 155, 7], [0, 0, 0], 1), 720, (0, 0, -34))
    # Vanilla's fully equipped offhand offset in model units, using the shield arm pose.
    focal = blocking.height / (2 * math.tan(math.radians(35)))
    draw_model(blocking, atlas, elements, BLOCKING["firstperson_lefthand"], focal,
               (-0.56 * 16, -0.52 * 16, -0.72 * 16), left_hand=True)

    sheet = Image.new("RGB", (1416, 458), "#262a28")
    pen = ImageDraw.Draw(sheet)
    for label, frame, x in (("Front", front, 18), ("Back", rear, 434), ("First-person block", blocking, 850)):
        pen.text((x, 15), label, fill="#ece5d8", font_size=20)
        sheet.paste(frame, (x, 43 + (398 - frame.height) // 2))
    target = ROOT / "_preview" / f"{ITEM}.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(target)


def main():
    atlas = texture_atlas()
    path = ASSETS / "textures/item" / f"{ITEM}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    atlas.save(path)
    elements = geometry()

    put_json(ASSETS / "models/item" / f"{ITEM}.json", {
        "gui_light": "front",
        "textures": {"particle": LOCATION, "iron": LOCATION},
        "display": IDLE,
    }, elements)
    put_json(ASSETS / "models/item" / f"{ITEM}_blocking.json", {"parent": LOCATION, "display": BLOCKING})
    put_json(ASSETS / "items" / f"{ITEM}.json", {"model": {
        "type": "minecraft:condition",
        "property": "minecraft:using_item",
        "on_false": {"type": "minecraft:model", "model": LOCATION},
        "on_true": {"type": "minecraft:model", "model": f"{LOCATION}_blocking"},
    }})
    key = f"item.regional_memes.{ITEM}"
    put_json(ROOT / "_lang_fragment.json", {"zh_cn": {key: "井盖盾牌"}, "en_us": {key: "Manhole Cover Shield"}})
    preview(atlas, elements)


if __name__ == "__main__":
    main()

