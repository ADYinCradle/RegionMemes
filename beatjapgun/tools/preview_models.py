"""Render the generated guns at a common scale in two orthographic views."""
import json
from functools import cache
from math import ceil, cos, floor, radians, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

TOOLS = Path(__file__).resolve().parent
RESOURCES = TOOLS.parent / "src/main/resources"
OUTPUT = TOOLS.parents[1] / "_preview/guns.png"
CELL = (512, 118)
SUPERSAMPLE = 2
# Vertex indices encode the high/low end of each axis in bits 0 through 2.
# For each face: upper left, upper right, lower left in texture space.
FACE_CORNERS = {
    "north": (3, 2, 1), "south": (6, 7, 4), "east": (7, 3, 5),
    "west": (2, 6, 0), "up": (6, 2, 7), "down": (0, 4, 1),
}
FACE_LIGHT = {
    "north": .87, "south": .84, "east": 1.0,
    "west": .90, "up": 1.17, "down": .73,
}


def corners(element):
    points = [
        [element["to" if i & (1 << axis) else "from"][axis] for axis in range(3)]
        for i in range(8)
    ]
    rotation = element.get("rotation")
    if rotation:
        axis = "xyz".index(rotation["axis"])
        u, v = (axis + 1) % 3, (axis + 2) % 3
        angle = radians(rotation["angle"])
        c, s = cos(angle), sin(angle)
        origin = rotation["origin"]
        factor = 1 / c if rotation.get("rescale") else 1
        for point in points:
            du, dv = point[u] - origin[u], point[v] - origin[v]
            point[u] = origin[u] + (du * c - dv * s) * factor
            point[v] = origin[v] + (du * s + dv * c) * factor
    return points


@cache
def material(texture, uv, side, rotation):
    namespace, path = texture.split(":", 1)
    with Image.open(RESOURCES / f"assets/{namespace}/textures/{path}.png") as image:
        u0, v0, u1, v1 = uv
        x0, x1 = (round(u * image.width / 16) for u in sorted((u0, u1)))
        y0, y1 = (round(v * image.height / 16) for v in sorted((v0, v1)))
        tile = image.crop((x0, y0, x1, y1)).convert("RGBA")
    if u1 < u0:
        tile = tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if v1 < v0:
        tile = tile.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    if rotation:
        tile = tile.rotate(rotation, expand=True)
    return ImageEnhance.Brightness(tile).enhance(FACE_LIGHT[side])


def read_model(name):
    path = RESOURCES / f"assets/beatjapgun/models/item/{name}.json"
    model = json.loads(path.read_text(encoding="utf-8"))
    faces = []
    for element in model["elements"]:
        points = corners(element)
        for side, face in element["faces"].items():
            texture = face["texture"]
            while texture.startswith("#"):
                texture = model["textures"][texture[1:]]
            tile = material(texture, tuple(face["uv"]), side, face.get("rotation", 0))
            faces.append((tuple(points[i] for i in FACE_CORNERS[side]), tile))
    return faces


def project(point, yaw, pitch):
    x, y, z = point
    # Rotate about the vertical axis, then elevate the camera. Larger depth is nearer.
    right = -sin(yaw) * x - cos(yaw) * z
    facing = cos(yaw) * x - sin(yaw) * z
    up = cos(pitch) * y - sin(pitch) * facing
    depth = sin(pitch) * y + cos(pitch) * facing
    return right, -up, depth


def bounds(faces):
    xs, ys = [], []
    for (a, b, c), _ in faces:
        for x, y, _ in (a, b, c, (b[0] + c[0] - a[0], b[1] + c[1] - a[1], 0)):
            xs.append(x)
            ys.append(y)
    return min(xs), min(ys), max(xs), max(ys)


def rasterize(canvas, depth, corners, texture):
    (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = corners
    ux, uy, uz = x1 - x0, y1 - y0, z1 - z0
    vx, vy, vz = x2 - x0, y2 - y0, z2 - z0
    area = ux * vy - uy * vx
    if abs(area) < 1e-8:
        return

    width, height = canvas.size
    left = max(0, floor(min(x0, x1, x2, x0 + ux + vx)))
    right = min(width, ceil(max(x0, x1, x2, x0 + ux + vx)))
    top = max(0, floor(min(y0, y1, y2, y0 + uy + vy)))
    bottom = min(height, ceil(max(y0, y1, y2, y0 + uy + vy)))
    output, pixels = canvas.load(), texture.load()
    tw, th = texture.size
    for y in range(top, bottom):
        dy = y + .5 - y0
        for x in range(left, right):
            dx = x + .5 - x0
            u = (dx * vy - dy * vx) / area
            v = (dy * ux - dx * uy) / area
            if 0 <= u < 1 and 0 <= v < 1:
                z = z0 + u * uz + v * vz
                index = y * width + x
                if z > depth[index]:
                    color = pixels[int(u * tw), int(v * th)]
                    if color[3]:
                        depth[index] = z
                        output[x, y] = color


def render(faces, extent, scale, size=CELL):
    width, height = (length * SUPERSAMPLE for length in size)
    canvas = Image.new("RGBA", (width, height))
    depth = [float("-inf")] * (width * height)
    x0, y0, x1, y1 = extent
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    scale *= SUPERSAMPLE
    for vertices, tile in faces:
        projected = [((x - cx) * scale + width / 2, (y - cy) * scale + height / 2, z)
                     for x, y, z in vertices]
        rasterize(canvas, depth, projected, tile)
    return canvas.resize(size, Image.Resampling.LANCZOS)


def main():
    names = sorted(path.stem for path in (TOOLS / "guns").glob("*.py")
                   if not path.name.startswith("_"))
    angles = ((0, 0), (radians(34), radians(20)))
    rows = []
    scale = float("inf")
    for name in names:
        faces = read_model(name)
        row = []
        for yaw, pitch in angles:
            projected = [(tuple(project(p, yaw, pitch) for p in points), tile)
                         for points, tile in faces]
            extent = bounds(projected)
            x0, y0, x1, y1 = extent
            scale = min(scale, (CELL[0] - 56) / (x1 - x0), (CELL[1] - 20) / (y1 - y0))
            row.append((projected, extent))
        rows.append(row)

    margin, label, gap, header = 24, 168, 12, 64
    width = margin * 2 + label + CELL[0] * 2 + gap
    height = header + (CELL[1] + gap) * len(rows) + margin - gap
    sheet = Image.new("RGBA", (width, height), "#f1efe9")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=18)
    caption = ImageFont.load_default(size=14)
    draw.text((margin, 24), "BeatJapGun", font=title, fill="#233435")
    for col, view in enumerate(("Side", "Three-quarter")):
        x = margin + label + col * (CELL[0] + gap)
        draw.text((x, 26), view, font=caption, fill="#435d60")
    for index, (name, row) in enumerate(zip(names, rows)):
        y = header + index * (CELL[1] + gap)
        draw.text((margin, y + CELL[1] // 2), name.replace("_", " ").title(),
                  anchor="lm", font=caption, fill="#233435")
        for col, (projected, extent) in enumerate(row):
            x = margin + label + col * (CELL[0] + gap)
            draw.rounded_rectangle(
                (x, y, x + CELL[0] - 1, y + CELL[1] - 1), radius=7,
                fill="#e3e9e6", outline="#ced8d3"
            )
            draw.line((x + 12, y + CELL[1] // 2, x + CELL[0] - 13, y + CELL[1] // 2),
                      fill="#d3dcd7")
            sheet.alpha_composite(render(projected, extent, scale), (x, y))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(OUTPUT)
    print(OUTPUT.relative_to(TOOLS.parents[1]))


if __name__ == "__main__":
    main()
