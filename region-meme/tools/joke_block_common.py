"""Shared model, texture and preview helpers for the four joke blocks."""

import json
from functools import cache
from itertools import product
from math import cos, radians, sin
from pathlib import Path
from random import Random
from runpy import run_path

from PIL import Image, ImageColor, ImageDraw, ImageEnhance, ImageFilter, ImageFont


ROOT = Path(__file__).resolve().parents[2]
ATLAS_SIZE = 128
PADDING = 4
SIDES = ("north", "south", "west", "east", "up", "down")
FACE_LIGHT = dict(zip(SIDES, (.90, .82, .75, .79, 1.06, .59)))


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if "elements" in data:
        header = json.dumps({key: value for key, value in data.items() if key != "elements"}, indent=2)
        parts = ",\n    ".join(json.dumps(part) for part in data["elements"])
        content = header[:-2] + ',\n  "elements": [\n    ' + parts + "\n  ]\n}"
    else:
        content = json.dumps(data, ensure_ascii=False, indent=2)
    path.write_text(content + "\n", encoding="utf-8", newline="\n")


def grain(name, color, finish="matte", size=(12, 12)):
    """Paint a restrained repeatable material, with grain scaled in texels."""
    width, height = size
    base = ImageColor.getrgb(color)
    image = Image.new("RGB", size)
    rng = Random(f"regional-memes:joke-blocks:v1:{name}")
    rows = [rng.randint(-13, 13) for _ in range(height + 1)]
    columns = [rng.randint(-6, 6) for _ in range(width)]
    for x, y in product(range(width), range(height)):
        noise = rng.randint(-4, 4)
        if finish == "wood":
            row = int(y + .75 + .65 * sin(x / 8 + y / 7))
            noise += rows[row] + (5 if row % 5 == 1 else 0)
        elif finish == "cloth":
            noise += (4 if (x + y) % 2 == 0 else -4) + rows[y] // 3
        elif finish == "metal":
            noise += columns[x] + (5 if y < 2 else -5 if y >= height - 2 else 0)
        elif finish == "ceramic":
            noise += (height // 2 - abs(y - height // 3)) // 2
        image.putpixel((x, y), tuple(max(0, min(255, v + noise)) for v in base))
    return image


def plank_tile(palette):
    shadow, dark, body, light, highlight = palette
    tile = Image.new("RGB", (16, 16), body)
    draw = ImageDraw.Draw(tile)
    for y, joint in ((0, 10), (4, 5), (8, 13), (12, 7)):
        draw.line((0, y, 15, y), fill=light)
        draw.line((0, y + 3, 15, y + 3), fill=dark)
        draw.line((joint, y, joint, y + 3), fill=shadow)
        draw.line((joint + 1, y + 1, min(joint + 4, 15), y + 1), fill=highlight)
    for x, y, length in ((2, 2, 5), (9, 6, 6), (4, 10, 6), (1, 14, 4), (11, 13, 4)):
        draw.line((x, y, x + length - 1, y), fill=dark)
    return tile


class Block:
    def __init__(self, namespace, assets, name, particle, gui_angles):
        self.namespace = namespace
        self.assets = assets
        self.name = name
        self.particle = particle
        self.gui_angles = gui_angles
        self.tiles = {}
        self.parts = []

    def materials(self, **materials):
        for name, (color, finish) in materials.items():
            self.tiles[name] = grain(name, color, finish)

    def box(self, lo, hi, material, *, faces=None, rotation=None):
        part = {"from": lo, "to": hi,
                "faces": {side: (faces or {}).get(side, material) for side in SIDES}}
        if rotation:
            origin, axis, angle = rotation
            part["rotation"] = {"origin": origin, "axis": axis, "angle": angle}
        self.parts.append(part)

    def layer(self, x, z, rx, rz, y0, y1, material):
        """Three fitted cuboids give a horizontal piece clipped corners."""
        for near, far, width in ((-1, -.57, .72), (-.57, .57, 1), (.57, 1, .72)):
            self.box((x - rx * width, y0, z + rz * near),
                     (x + rx * width, y1, z + rz * far), material)

    def bake(self):
        atlas, regions = pack_atlas(self.tiles)
        location = f"{self.namespace}:block/{self.name}"
        image_path = self.assets / f"textures/block/{self.name}.png"
        image_path.parent.mkdir(parents=True, exist_ok=True)
        atlas.save(image_path)

        elements = []
        for part in self.parts:
            elements.append({**part, "faces": {
                side: {"texture": "#atlas", "uv": [edge / (ATLAS_SIZE / 16) for edge in regions[tile]]}
                for side, tile in part["faces"].items()
            }})

        # Use a small standalone particle tile so breaking effects show the main material.
        particle_path = self.assets / f"textures/block/{self.name}_particle.png"
        self.tiles[self.particle].resize((16, 16), Image.Resampling.NEAREST).save(particle_path)
        write_json(self.assets / f"blockstates/{self.name}.json", {"variants": {
            f"facing={side}": {"model": location, **({"y": angle} if angle else {})}
            for side, angle in zip(("north", "east", "south", "west"), (0, 90, 180, 270))
        }})
        write_json(self.assets / f"models/block/{self.name}.json", {
            "parent": "minecraft:block/block", "ambientocclusion": False, "gui_light": "side",
            "textures": {"atlas": location, "particle": f"{location}_particle"}, "elements": elements,
        })
        gui = self.write_item_model(elements, location)
        write_json(self.assets / f"items/{self.name}.json", {"model": {
            "type": "minecraft:model", "model": f"{self.namespace}:item/{self.name}",
        }})
        return self.name, elements, atlas, gui

    def write_item_model(self, elements, location, *, embed=False):
        gui = fit_inventory(elements, self.gui_angles)
        model = {"parent": location, "display": {
            "gui": gui,
            "ground": transform([0, 0, 0], [0, 3.5, 0], .32),
            "fixed": transform([0, 180, 0], [0, 1, 0], .75),
            "thirdperson_righthand": transform([70, 135, 0], [0, 2, 0], .36),
            "thirdperson_lefthand": transform([70, 225, 0], [0, 2, 0], .36),
            "firstperson_righthand": transform([0, 135, 0], [0, 2, 0], .45),
            "firstperson_lefthand": transform([0, 225, 0], [0, 2, 0], .45),
        }}
        if embed:
            model["elements"] = elements
        write_json(self.assets / f"models/item/{self.name}.json", model)
        return gui


class PixelBlock(Block):
    def bake(self, *, adjacent_parts=None):
        """Write 16px face tiles and the block and inventory models that use them."""
        location = f"{self.namespace}:block/{self.name}"
        textures = {"particle": f"#{self.particle}"}
        texture_dir = self.assets / "textures/block"
        texture_dir.mkdir(parents=True, exist_ok=True)
        for tile, image in self.tiles.items():
            if image.size != (16, 16):
                raise ValueError(f"{self.name}/{tile} must be 16×16")
            filename = self.name if tile == "main" else f"{self.name}_{tile}"
            if tile == self.particle:
                filename = f"{self.name}_particle"
            textures[tile] = f"{self.namespace}:block/{filename}"
            image.save(texture_dir / f"{filename}.png")

        elements = []
        for part in self.parts:
            faces = {}
            for side, surface in part["faces"].items():
                tile, uv = (surface, [0, 0, 16, 16]) if isinstance(surface, str) else surface
                faces[side] = {"texture": f"#{tile}", "uv": uv}
            elements.append({**part, "faces": faces})
        model = {
            "parent": "minecraft:block/block", "ambientocclusion": False, "gui_light": "side",
            "textures": textures, "elements": elements,
        }
        if adjacent_parts is None:
            write_json(self.assets / f"models/block/{self.name}.json", model)
            self.write_item_model(elements, location)
            return

        # For north-facing placement the second block is one cell south of the first.
        first, second = adjacent_parts
        first_model, second_model = location, f"{location}_{second}"
        write_json(self.assets / f"models/block/{self.name}.json", {
            **model, "elements": [part for part in elements if part["to"][2] <= 16],
        })
        write_json(self.assets / f"models/block/{self.name}_{second}.json", {
            **model, "elements": [translate_part(part, 0, 0, -16)
                                  for part in elements if part["from"][2] >= 16],
        })
        headings = (("north", 0), ("east", 90), ("south", 180), ("west", 270))
        write_json(self.assets / f"blockstates/{self.name}.json", {"variants": {
            f"facing={facing},part={part}": {"model": path, **({"y": angle} if angle else {})}
            for facing, angle in headings
            for part, path in ((first, first_model), (second, second_model))
        }})
        self.write_item_model([translate_part(part, 0, 0, -8) for part in elements], location, embed=True)

def pack_atlas(tiles):
    atlas = Image.new("RGB", (ATLAS_SIZE, ATLAS_SIZE), "#4d4231")
    regions = {}
    x = y = row_height = 0
    for name, tile in sorted(tiles.items(), key=lambda pair: (-pair[1].height, -pair[1].width)):
        width, height = tile.size
        packed_width = width + 2 * PADDING
        packed_height = height + 2 * PADDING
        if x + packed_width > ATLAS_SIZE:
            x, y, row_height = 0, y + row_height, 0
        if y + packed_height > ATLAS_SIZE:
            raise ValueError(f"Material atlas is full at {name}")
        # Extend edge texels into the surrounding mipmap gutter.
        source = tile.load()
        destination = atlas.load()
        for u, v in product(range(packed_width), range(packed_height)):
            tx = min(width - 1, max(0, u - PADDING))
            ty = min(height - 1, max(0, v - PADDING))
            destination[x + u, y + v] = source[tx, ty]
        regions[name] = (x + PADDING, y + PADDING, x + PADDING + width, y + PADDING + height)
        x += packed_width
        row_height = max(row_height, packed_height)
    return atlas, regions


@cache
def renderer():
    return run_path(str(ROOT / "beatjapgun/tools/preview_models.py"))


def translate_part(part, dx, dy, dz):
    offset = (dx, dy, dz)
    shifted = {**part, **{key: [a + b for a, b in zip(part[key], offset)] for key in ("from", "to")}}
    if "rotation" in part:
        rotation = part["rotation"]
        shifted["rotation"] = {**rotation, "origin": [a + b for a, b in zip(rotation["origin"], offset)]}
    return shifted


def transform(rotation, translation, scale):
    return {"rotation": rotation, "translation": translation, "scale": [scale] * 3}


def projection(angles):
    pitch, yaw = map(radians, angles[:2])
    cp, sp, cy, sy = cos(pitch), sin(pitch), cos(yaw), sin(yaw)

    def project(point):
        x, y, z = (value - 8 for value in point)
        depth = z * cy - x * sy
        return x * cy + z * sy, depth * sp - y * cp, y * sp + depth * cp

    return project


def extent(points):
    xs, ys, _ = zip(*points)
    return (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, max(xs) - min(xs), max(ys) - min(ys)


def fit_inventory(elements, angles):
    project = projection(angles)
    points = (project(point) for part in elements for point in renderer()["corners"](part))
    x, y, width, height = extent(points)
    scale = round(13.8 / max(width, height), 3)
    return transform(angles, [round(-x * scale, 3), round(y * scale, 3), 0], scale)


def face_points(part):
    # Upper-left, upper-right, lower-left in Minecraft texture coordinates.
    vertices = renderer()["corners"](part)
    indices = ((3, 2, 1), (6, 7, 4), (2, 6, 0), (7, 3, 5), (2, 3, 6), (4, 5, 0))
    return {side: tuple(vertices[i] for i in triplet) for side, triplet in zip(SIDES, indices)}


def render(elements, atlas, angles, size, scale, center, *, shadow=False):
    project = projection(angles)
    cx, cy = center
    width, height = size
    image = Image.new("RGBA", size)
    depth = [float("-inf")] * (width * height)
    rasterize = renderer()["rasterize"]

    def screen(point):
        x, y, z = project(point)
        return (x - cx) * scale + width / 2, (y - cy) * scale + height / 2, z

    @cache
    def sample(uv, side):
        tile = atlas.crop(tuple(round(edge * ATLAS_SIZE / 16) for edge in uv)).convert("RGBA")
        return ImageEnhance.Brightness(tile).enhance(FACE_LIGHT[side])

    for part in elements:
        for side, points in face_points(part).items():
            projected = tuple(map(screen, points))
            a, b, c = projected
            area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if area > 0:
                rasterize(image, depth, projected, sample(tuple(part["faces"][side]["uv"]), side))
    if not shadow:
        return image

    mask = Image.new("L", size)
    draw = ImageDraw.Draw(mask)
    for part in elements:
        corners = renderer()["corners"](part)
        footprint = [screen((corners[i][0], 0, corners[i][2]))[:2] for i in (0, 1, 5, 4)]
        draw.polygon(footprint, fill=48 if part["from"][1] > 4 else 66)
    backing = Image.new("RGBA", size, "#493d2a")
    backing.putalpha(mask.filter(ImageFilter.GaussianBlur(3.3)))
    backing.alpha_composite(image)
    return backing


def preview(scenes):
    path = ROOT / "_preview/joke_blocks.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet = Image.new("RGBA", (1320, 908), "#efe9dc")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=23)
    label = ImageFont.load_default(size=14)
    for i, (name, elements, atlas, gui) in enumerate(scenes):
        x = 24 + i % 2 * 644
        y = 24 + i // 2 * 440
        draw.rounded_rectangle((x, y, x + 627, y + 419), radius=12, fill="#f8f4e9", outline="#d8cdb7")
        draw.text((x + 21, y + 16), name, font=title, fill="#382f25")
        draw.line((x + 21, y + 51, x + 606, y + 51), fill="#dfd6c4")
        draw.text((x + 21, y + 65), "45°", font=label, fill="#695941")
        draw.text((x + 552, y + 65), "Inventory", font=label, fill="#695941", anchor="mt")

        angles = [39, 135, 0] if i < 2 else [27, 135, 0]
        project = projection(angles)
        points = (project(point) for part in elements for point in renderer()["corners"](part))
        cx, cy, width, height = extent(points)
        world_scale = min(20, 464 / width, 294 / height)
        image = render(elements, atlas, angles, (492, 326), world_scale, (cx, cy - .25), shadow=True)
        sheet.alpha_composite(image, (x + 13, y + 76))

        scale = gui["scale"][0]
        tx, ty, _ = gui["translation"]
        draw.rectangle((x + 506, y + 165, x + 597, y + 256), fill="#8b8b8b")
        draw.line((x + 506, y + 256, x + 506, y + 165, x + 597, y + 165), fill="#414141", width=5)
        draw.line((x + 510, y + 256, x + 597, y + 256, x + 597, y + 170), fill="#d9d9d9", width=5)
        icon = render(elements, atlas, gui["rotation"], (16, 16), scale, (-tx / scale, ty / scale))
        sheet.alpha_composite(icon.resize((80, 80), Image.Resampling.NEAREST), (x + 512, y + 171))
    sheet.convert("RGB").save(path)
