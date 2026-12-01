"""Export cuboid vehicle specs to Bedrock geometry, Blockbench, and PNG."""

import argparse
import base64
import json
import re
from collections import defaultdict
from dataclasses import dataclass
from functools import cache
from io import BytesIO
from math import ceil, cos, radians, sin
from pathlib import Path
from random import Random
from runpy import run_path
from uuid import NAMESPACE_URL, uuid5

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

TOOLS = Path(__file__).resolve().parent
WORKTREE = TOOLS.parents[1]
SPECS = TOOLS / "vehicles"
ASSETS = TOOLS.parent / "src/main/resources/assets/beatjapgun"
BONE_NAME = re.compile(
    r"root|hull|turret|gun|track_[lr]|wheel_[a-z0-9_]+|propeller|rudder|"
    r"elevator|aileron_[lr]|gear_[a-z0-9_]+|barrel|trail_[a-z0-9_]+|"
    r"shield|hatch_[a-z0-9_]+"
)
IDENTIFIER = re.compile(r"[a-z][a-z0-9_]*")
# Blockbench cube corners in texture order: upper left, upper right, lower left.
# Bits 0, 1 and 2 select the maximum X, Y and Z coordinates, respectively.
FACE_CORNERS = {
    "north": (3, 2, 1), "south": (6, 7, 4), "east": (7, 3, 5),
    "west": (2, 6, 0), "up": (2, 3, 6), "down": (4, 5, 0),
}


@dataclass(frozen=True)
class Bone:
    name: str
    pivot: tuple
    parent: str | None


@dataclass(frozen=True)
class Cube:
    name: str
    start: tuple
    end: tuple
    material: str
    pivot: tuple
    axis: str | None
    angle: float

    @property
    def rotation(self):
        return [self.angle if axis == self.axis else 0 for axis in "xyz"]

    def corners(self):
        points = [tuple((self.end if i & (1 << axis) else self.start)[axis]
                        for axis in range(3)) for i in range(8)]
        if not self.angle:
            return points
        axis = "xyz".index(self.axis)
        u, v = (axis + 1) % 3, (axis + 2) % 3
        c, s = cos(radians(self.angle)), sin(radians(self.angle))
        rotated = []
        for point in points:
            du, dv = point[u] - self.pivot[u], point[v] - self.pivot[v]
            result = list(point)
            result[u] = self.pivot[u] + du * c - dv * s
            result[v] = self.pivot[v] + du * s + dv * c
            rotated.append(tuple(result))
        return rotated


@dataclass(frozen=True)
class Texel:
    cube: Cube
    face: str
    point: tuple
    u: float
    v: float


class Geometry:
    def __init__(self):
        self.bones = {}
        self.parts = defaultdict(list)
        self.names = set()

    def bone(self, name, pivot=(0, 0, 0), parent="root"):
        if name == "root" and parent == "root":
            parent = None
        if not BONE_NAME.fullmatch(name) or name in self.bones:
            raise ValueError(f"Invalid or duplicate bone: {name}")
        if (name == "root" and parent is not None) or (name != "root" and parent not in self.bones):
            raise ValueError(f"{name}: define its parent bone first")
        self.bones[name] = Bone(name, tuple(pivot), parent)

    def box(self, bone, name, start, end, material, *, axis=None, angle=0, pivot=None):
        if bone not in self.bones or name in self.names:
            raise ValueError(f"{name}: missing bone {bone!r} or duplicate cube name")
        if len(start) != 3 or len(end) != 3 or any(a >= b for a, b in zip(start, end)):
            raise ValueError(f"{name}: cube must have three positive dimensions")
        if axis not in (None, "x", "y", "z") or (angle and axis is None):
            raise ValueError(f"{name}: rotation requires a valid axis")
        center = tuple((a + b) / 2 for a, b in zip(start, end))
        self.parts[bone].append(Cube(name, tuple(start), tuple(end), material,
                                    tuple(pivot) if pivot is not None else center, axis, angle))
        self.names.add(name)

    @property
    def cubes(self):
        return [cube for bone in self.bones for cube in self.parts[bone]]


def face_jobs(cubes, density):
    jobs = []
    for cube in cubes:
        dx, dy, dz = [b - a for a, b in zip(cube.start, cube.end)]
        for face in FACE_CORNERS:
            dims = (dx, dz) if face in ("up", "down") else (dz if face in ("east", "west") else dx, dy)
            w, h = (max(2, ceil(d * density)) for d in dims)
            jobs.append((cube, face, w, h))
    return sorted(jobs, key=lambda job: (max(job[2:]), job[2] * job[3]), reverse=True)


def make_atlas(cubes, spec, paint):
    size = spec["texture_size"]
    if size <= 0 or size & (size - 1):
        raise ValueError("Texture size must be a power of two")
    atlas = Image.new("RGBA", (size, size))
    skyline = [0] * size
    islands = {}
    rng = Random(spec["seed"])
    for cube, face, w, h in face_jobs(cubes, spec.get("texels_per_unit", 1)):
        span = w + 2
        if span > size:
            raise ValueError(f"{cube.name}/{face}: UV island wider than the texture")
        y, x = min((max(skyline[left:left + span]), left) for left in range(size - span + 1))
        if y + h + 2 > size:
            raise ValueError(f"Texture full at {cube.name}/{face}; increase texture_size or lower texels_per_unit")
        skyline[x:x + span] = [y + h + 2] * span
        islands[cube.name, face] = (x + 1, y + 1, x + w + 1, y + h + 1)

        corners = cube.corners()
        a, b, c = (corners[i] for i in FACE_CORNERS[face])
        across = tuple(q - p for p, q in zip(a, b))
        down = tuple(q - p for p, q in zip(a, c))
        tile = Image.new("RGB", (w, h))
        pixels = tile.load()
        for row in range(h):
            v = (row + .5) / h
            for column in range(w):
                u = (column + .5) / w
                point = tuple(p + u * du + v * dv for p, du, dv in zip(a, across, down))
                pixels[column, row] = paint(Texel(cube, face, point, u, v), rng)
        # Extrude edge colors into the one-pixel gutter on all four sides.
        padded = Image.new("RGB", (w + 2, h + 2))
        padded.paste(tile, (1, 1))
        for dest, source in (((0, 1), (0, 0, 1, h)), ((w + 1, 1), (w - 1, 0, w, h)),
                             ((1, 0), (0, 0, w, 1)), ((1, h + 1), (0, h - 1, w, h))):
            padded.paste(tile.crop(source), dest)
        for px, sx in ((0, 0), (w + 1, w - 1)):
            for py, sy in ((0, 0), (h + 1, h - 1)):
                padded.putpixel((px, py), pixels[sx, sy])
        atlas.paste(padded, (x, y))
    return atlas, islands


def model_bounds(cubes):
    points = list(point for cube in cubes for point in cube.corners())
    return tuple(min(col) for col in zip(*points)), tuple(max(col) for col in zip(*points))


def bedrock_geometry(model_id, geometry, size, islands):
    low, high = model_bounds(geometry.cubes)
    width = max(abs(low[0]), abs(high[0]), abs(low[2]), abs(high[2]))
    description = {
        "identifier": f"geometry.{model_id}", "texture_width": size, "texture_height": size,
        "visible_bounds_width": ceil((2 * width + 16) / 16),
        "visible_bounds_height": ceil((high[1] - low[1] + 16) / 16),
        "visible_bounds_offset": [0, round((low[1] + high[1]) / 32, 4), 0],
    }
    bones = []
    for bone in geometry.bones.values():
        x, y, z = bone.pivot
        entry = {"name": bone.name, "pivot": [-x, y, z]}
        if bone.parent is not None:
            entry["parent"] = bone.parent
        cubes = []
        for cube in geometry.parts[bone.name]:
            x, y, z = cube.start
            item = {"origin": [-cube.end[0], y, z],
                    "size": [round(b - a, 6) for a, b in zip(cube.start, cube.end)]}
            if cube.angle:
                px, py, pz = cube.pivot
                ax, ay, az = cube.rotation
                item.update(pivot=[-px, py, pz], rotation=[-ax, -ay, az])
            uv = {}
            for face in FACE_CORNERS:
                u, v, U, V = islands[cube.name, face]
                if face in ("up", "down"):
                    u, v, U, V = U, V, u, v
                uv[face] = {"uv": [u, v], "uv_size": [U - u, V - v]}
            item["uv"] = uv
            cubes.append(item)
        if cubes:
            entry["cubes"] = cubes
        bones.append(entry)
    return {"format_version": "1.12.0", "minecraft:geometry": [{"description": description, "bones": bones}]}


def blockbench_project(model_id, geometry, size, islands, png):
    def uid(kind, name):
        return str(uuid5(NAMESPACE_URL, f"beatjapgun/vehicle/{model_id}/{kind}/{name}"))

    def group(bone):
        children = [uid("cube", cube.name) for cube in geometry.parts[bone.name]]
        children += [group(child) for child in geometry.bones.values() if child.parent == bone.name]
        return {"name": bone.name, "origin": bone.pivot, "uuid": uid("bone", bone.name),
                "export": True, "isOpen": bone.name == "root", "children": children}

    elements = []
    for cube in geometry.cubes:
        elements.append({
            "name": cube.name, "type": "cube", "uuid": uid("cube", cube.name),
            "from": cube.start, "to": cube.end, "origin": cube.pivot, "rotation": cube.rotation,
            "box_uv": False, "autouv": 0,
            "faces": {side: {"uv": islands[cube.name, side], "texture": 0} for side in FACE_CORNERS},
        })
    return {
        "meta": {"format_version": "4.10", "model_format": "bedrock", "box_uv": False},
        "name": model_id, "model_identifier": model_id,
        "resolution": {"width": size, "height": size},
        "elements": elements, "outliner": [group(geometry.bones["root"])],
        "textures": [{"name": f"{model_id}.png", "id": "0", "uuid": uid("texture", model_id),
                      "width": size, "height": size, "uv_width": size, "uv_height": size,
                      "internal": True, "mode": "bitmap",
                      "source": "data:image/png;base64," + base64.b64encode(png).decode("ascii")}],
    }


def validate_uv(rectangles, size, expected_count, label):
    occupied = Image.new("1", (size, size))
    for u, v, U, V in rectangles:
        x0, x1 = sorted((u, U))
        y0, y1 = sorted((v, V))
        if not (0 <= x0 < x1 <= size and 0 <= y0 < y1 <= size):
            raise ValueError(f"{label}: UV out of bounds: {(u, v, U, V)}")
        bounds = (x0, y0, x1, y1)
        if occupied.crop(bounds).getbbox():
            raise ValueError(f"{label}: overlapping UV at {bounds}")
        occupied.paste(1, bounds)
    if len(rectangles) != expected_count:
        raise ValueError(f"{label}: expected {expected_count} UV islands, got {len(rectangles)}")


def check_outputs(geo_path, bb_path, png_path, geometry, size):
    bedrock = json.loads(geo_path.read_text(encoding="utf-8"))["minecraft:geometry"][0]
    project = json.loads(bb_path.read_text(encoding="utf-8"))
    bones = {bone["name"]: bone.get("parent") for bone in bedrock["bones"]}
    expected_bones = {bone.name: bone.parent for bone in geometry.bones.values()}
    project_bones, project_cubes = {}, []

    def read_group(group, parent=None):
        project_bones[group["name"]] = parent
        for child in group["children"]:
            if isinstance(child, str):
                project_cubes.append(child)
            else:
                read_group(child, group["name"])

    read_group(project["outliner"][0])
    cuboids = [cube for bone in bedrock["bones"] for cube in bone.get("cubes", [])]
    count = len(geometry.names)
    if bones != expected_bones or project_bones != expected_bones:
        raise ValueError("Exported bone names or parents differ from the spec")
    if len(cuboids) != count or sorted(project_cubes) != sorted(el["uuid"] for el in project["elements"]):
        raise ValueError("Exported cuboids differ from the outliner or spec")
    geo_uvs = []
    for cube in cuboids:
        for face in cube["uv"].values():
            u, v = face["uv"]
            w, h = face["uv_size"]
            geo_uvs.append((u, v, u + w, v + h))
    bb_uvs = [tuple(face["uv"]) for el in project["elements"] for face in el["faces"].values()]
    validate_uv(geo_uvs, size, count * 6, "Bedrock")
    validate_uv(bb_uvs, size, count * 6, "Blockbench")
    if [(min(u, U), min(v, V), max(u, U), max(v, V)) for u, v, U, V in geo_uvs] != bb_uvs:
        raise ValueError("Bedrock and Blockbench UV islands differ")
    with Image.open(png_path) as atlas:
        if atlas.size != (size, size):
            raise ValueError(f"Expected {size}×{size} PNG; got {atlas.size}")
    low, high = model_bounds(geometry.cubes)
    x, y, z = ((b - a) / 16 for a, b in zip(low, high))
    print(f"{geo_path.name}: {len(bones)} bones, {count} cuboids, {len(geo_uvs)} UV islands, "
          f"{size}x{size} PNG, L/W/H {z:.2f}/{x:.2f}/{y:.2f} m")


@cache
def preview_font(name, size):
    path = Path("C:/Windows/Fonts") / name
    return ImageFont.truetype(str(path), size) if path.exists() else ImageFont.load_default(size)


def draw_soldier(draw, center, ground, scale):
    # Ground-to-helmet height is 32 model units, the same scale as the profiles.
    outline = [
        (-2.6, 32), (1.5, 32), (3.2, 30.2), (3.4, 28.5), (4.0, 28.1),
        (2.8, 27.4), (2.6, 25.3), (1.3, 24.7), (4.1, 23), (4.9, 19.3),
        (5.5, 14.5), (3.2, 14.2), (2.5, 18.4), (2.8, 13.9), (2.4, 10),
        (3.7, 3.3), (5.1, 1.6), (5, 0), (1.2, 0), (.3, 2), (-.7, 9.1),
        (-1.4, 12.2), (-2.1, 7.8), (-3.2, 1.5), (-3.3, 0), (-7.1, 0),
        (-7.3, 1.4), (-5.9, 2.7), (-5.6, 9.4), (-4.7, 14.3), (-5.6, 16.2),
        (-6.4, 17.9), (-6.2, 22.6), (-3.4, 24), (-1.6, 25.4), (-2.4, 27.4),
        (-3.7, 28.1), (-3.8, 29.5),
    ]
    draw.polygon([(center + x * scale, ground - y * scale) for x, y in outline], fill="#4f5547")


def camera_points(corners, yaw, pitch):
    a, b = radians(yaw), radians(pitch)
    ca, sa, cb, sb = cos(a), sin(a), cos(b), sin(b)
    points = []
    for x, y, z in corners:
        horizontal = -sa * x - ca * z
        forward = ca * x - sa * z
        points.append((horizontal, -cb * y + sb * forward, sb * y + cb * forward))
    return points


def make_preview(path, spec, geometry, atlas, islands):
    rasterize = run_path(str(TOOLS / "preview_models.py"))["rasterize"]
    page = Image.new("RGB", (1440, 896), "#ede8db")
    draw = ImageDraw.Draw(page)
    display = preview_font("segoeuib.ttf", 44)
    mono = preview_font("consola.ttf", 16)
    small = preview_font("consola.ttf", 14)
    ink, secondary, rule = "#29372e", "#565e50", "#cbc5b5"
    draw.text((54, 27), spec.get("preview_title", spec["en_us"]), font=display, fill=ink)
    draw.text((57, 83), spec.get("preview_subtitle", ""), font=mono, fill=secondary)
    draw.text((1386, 51), "REGIONMEMES / VEHICLES", font=mono, fill=secondary, anchor="ra")
    draw.line((55, 114, 1386, 114), fill=rule)

    low, high = model_bounds(geometry.cubes)
    light = (.34, .82, -.46)
    views = [
        ("SIDE", (55, 136, 743, 454), 0, 0),
        ("FRONT", (765, 136, 1386, 454), 90, 0),
        ("TOP", (55, 477, 743, 814), 0, 90),
        ("FRONT QUARTER / 45°", (765, 477, 1386, 814), 45, 24),
    ]
    corners = [(cube, cube.corners()) for cube in geometry.cubes]
    scale = min(5.72, 488 / max(b - a for a, b in zip(low, high)))
    projections = []
    for label, bounds, yaw, pitch in views:
        projected = [(cube, vertices, camera_points(vertices, yaw, pitch)) for cube, vertices in corners]
        xs, ys, _ = zip(*(point for _, _, points in projected for point in points))
        xmin, xmax, ymin, ymax = min(xs), max(xs), min(ys), max(ys)
        left, top, right, bottom = bounds
        side_room = 12.8 if label == "SIDE" else 0
        side_gap = 22 if side_room else 0
        fit_height = max(32, -ymin) if pitch == 0 else ymax - ymin
        usable_height = 210 if pitch == 0 else bottom - top - 63
        scale = min(scale, (right - left - 42 - side_gap) / (xmax - xmin + side_room),
                    usable_height / fit_height)
        projections.append((label, bounds, pitch, projected, (xmin, xmax, ymin, ymax)))

    for label, (left, top, right, bottom), pitch, cubes, (xmin, xmax, ymin, ymax) in projections:
        reserved = 12.8 * scale + 22 if label == "SIDE" else 0
        ox = (left + right + reserved - scale * (xmin + xmax)) / 2
        oy = top + 253 if pitch == 0 else (top + 44 + bottom - 19 - scale * (ymin + ymax)) / 2
        draw.rounded_rectangle((left, top, right, bottom), radius=9, fill="#f7f3e8", outline=rule)
        draw.text((left + 20, top + 17), label, font=mono, fill=ink)
        if pitch == 0:
            draw.line((left + 19, oy, right - 19, oy), fill=rule)
        elif pitch == 90:
            draw.line((left + 19, oy, right - 19, oy), fill="#e8e2d4")
        else:
            shadow_width = .45 * (xmax - xmin) * scale
            center = (left + right) / 2
            foot = min(oy + scale * ymax - 16, bottom - 26)
            draw.ellipse((center - shadow_width, foot - 78, center + shadow_width, foot), fill="#eee8db")

        layer = Image.new("RGBA", ((right - left) * 2, (bottom - top) * 2))
        depth = [float("-inf")] * (layer.width * layer.height)
        for cube, vertices, points in cubes:
            projected = [((ox - left + scale * x) * 2, (oy - top + scale * y) * 2, z)
                         for x, y, z in points]
            for side, (i, j, k) in FACE_CORNERS.items():
                p, q, r = projected[i], projected[j], projected[k]
                det = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
                # The texture winding is clockwise on the camera-facing side.
                if det <= 1e-6:
                    continue
                s, t, u = vertices[i], vertices[j], vertices[k]
                across = [b - a for a, b in zip(s, t)]
                down = [b - a for a, b in zip(s, u)]
                nx, ny, nz = (down[(j + 1) % 3] * across[(j + 2) % 3]
                              - down[(j + 2) % 3] * across[(j + 1) % 3] for j in range(3))
                normal = (nx * nx + ny * ny + nz * nz) ** .5
                facing_light = sum(n * l for n, l in zip((nx, ny, nz), light)) / normal
                tile = ImageEnhance.Brightness(atlas.crop(islands[cube.name, side])).enhance(
                    .87 + .26 * facing_light)
                rasterize(layer, depth, (p, q, r), tile)
        layer = layer.resize((right - left, bottom - top), Image.Resampling.LANCZOS)
        page.paste(layer, (left, top), layer)
        if label == "SIDE":
            soldier_x = ox + scale * xmin - (5.5 * scale + 22)
            draw_soldier(draw, soldier_x, oy, scale)
            draw.text((soldier_x - 1, oy + 14), "2 m", font=small, fill=secondary, anchor="ma")

    x, y, z = ((b - a) / 16 for a, b in zip(low, high))
    draw.text((56, 843), f"{z:.2f} m L   /   {x:.2f} m W   /   {y:.2f} m H", font=mono, fill=ink)
    tick = 16 * scale
    start = 1386 - 2 * tick
    for i in range(2):
        draw.rectangle((start + i * tick, 848, start + (i + 1) * tick, 853),
                       fill=ink if i == 0 else "#b5ac97")
    for i, label in enumerate(("0", "1", "2 m")):
        draw.text((start + i * tick, 858), label, font=small, fill=secondary, anchor="ma")
    path.parent.mkdir(parents=True, exist_ok=True)
    page.save(path)


def put_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def export(model_id, preview):
    module = run_path(str(SPECS / f"{model_id}.py"))
    spec = module["SPEC"]
    geometry = Geometry()
    module["build"](geometry)
    if "root" not in geometry.bones or not 0 < len(geometry.names) < 300:
        raise ValueError(f"{model_id}: requires a root bone and 1–299 cuboids")
    size = spec["texture_size"]
    atlas, islands = make_atlas(geometry.cubes, spec, module["paint"])
    png = BytesIO()
    atlas.save(png, format="PNG")
    png_bytes = png.getvalue()

    geo_path = ASSETS / f"geo/vehicle/{model_id}.geo.json"
    bb_path = SPECS / f"out/{model_id}.bbmodel"
    png_path = ASSETS / f"textures/entity/vehicle/{model_id}.png"
    put_json(geo_path, bedrock_geometry(model_id, geometry, size, islands))
    put_json(bb_path, blockbench_project(model_id, geometry, size, islands, png_bytes))
    png_path.parent.mkdir(parents=True, exist_ok=True)
    png_path.write_bytes(png_bytes)
    check_outputs(geo_path, bb_path, png_path, geometry, size)
    if preview:
        make_preview(WORKTREE / f"_preview/{model_id}.png", spec, geometry, atlas, islands)
    return {locale: spec[locale] for locale in ("zh_cn", "en_us")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids", nargs="*", help="spec IDs (defaults to all vehicles)")
    parser.add_argument("--preview", action="store_true", help="also render the four-view sheet")
    args = parser.parse_args()
    models = args.ids or sorted(p.stem for p in SPECS.glob("*.py") if not p.stem.startswith("_"))
    for model_id in models:
        if not IDENTIFIER.fullmatch(model_id) or not (SPECS / f"{model_id}.py").is_file():
            parser.error(f"unknown vehicle spec: {model_id}")
    lang_path = WORKTREE / "_lang_fragment.json"
    lang = json.loads(lang_path.read_text(encoding="utf-8")) if lang_path.exists() else {}
    for model_id in models:
        for locale, name in export(model_id, args.preview).items():
            lang.setdefault(locale, {})[f"entity.beatjapgun.{model_id}"] = name
    put_json(lang_path, lang)


if __name__ == "__main__":
    main()
