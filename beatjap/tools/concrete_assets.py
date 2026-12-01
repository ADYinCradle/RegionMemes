"""Generate F1 block assets and previews using the Minecraft 26.3 client jar."""

import itertools
import io
import json
import math
import random
import runpy
from argparse import ArgumentParser
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjap"
PREVIEW = MOD.parent / "_preview"
CLIENT_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
DIRECTIONS = ("north", "east", "south", "west")
FACE_LIGHT = {"north": 0.88, "east": 0.73, "south": 0.88,
              "west": 0.73, "up": 1.0, "down": 0.58}
NEAREST = Image.Resampling.NEAREST


@dataclass(frozen=True)
class BlockSpec:
    suffix: str
    zh: str
    en: str
    form: str
    finish: str = "concrete"
    # Opening coordinates (left, bottom, right, top), at the front and back.
    front: tuple[int, int, int, int] | None = None
    back: tuple[int, int, int, int] | None = None

    @property
    def name(self):
        return "f1_" + self.suffix


HORIZONTAL = ((3, 7, 13, 10), (2, 5, 14, 12))
VERTICAL = ((7, 4, 10, 13), (5, 3, 12, 14))
SPECS = (
    BlockSpec("concrete", "现浇混凝土", "Cast Concrete", "cube"),
    BlockSpec("mossy_concrete", "现浇混凝土（青苔）", "Mossy Cast Concrete", "cube", "mossy"),
    BlockSpec("scorched_concrete", "现浇混凝土（焦黑弹痕）", "Scorched Cast Concrete", "cube", "scorched"),
    BlockSpec("concrete_stairs", "现浇混凝土楼梯", "Cast Concrete Stairs", "stairs"),
    BlockSpec("concrete_slab", "现浇混凝土台阶", "Cast Concrete Slab", "slab"),
    BlockSpec("concrete_wall", "现浇混凝土墙", "Cast Concrete Wall", "wall"),
    BlockSpec("concrete_machine_gun_slit", "混凝土横条机枪口", "Concrete Machine-Gun Slit",
              "slit", "concrete", *HORIZONTAL),
    BlockSpec("concrete_rifle_slit", "混凝土竖条步枪口", "Concrete Rifle Slit",
              "slit", "concrete", *VERTICAL),
    BlockSpec("blue_brick_machine_gun_slit", "青砖横条机枪口", "Blue-Brick Machine-Gun Slit",
              "slit", "brick", *HORIZONTAL),
    BlockSpec("blue_brick_rifle_slit", "青砖竖条步枪口", "Blue-Brick Rifle Slit",
              "slit", "brick", *VERTICAL),
)

CONCRETE = ("#93918a", "#8b8982", "#9a9890", "#83817a", "#a19e95")
MOSS = ("#777e59", "#65714d", "#899064")
SOOT = ("#726e66", "#615b54", "#494541")
CLUSTERS = (
    ("  ## ", "#####", " ####", "  ## "),
    ("###  ", "#####", " ####", "  #  "),
    ("  ##", " ###", "### ", " #  "),
    (" ## ", "####", "### ", "  # "),
)


def json_out(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8", newline="\n")


def png_out(path, image):
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def vanilla_json(jar, path):
    return json.loads(jar.read("assets/minecraft/" + path + ".json"))


def vanilla_tile(jar, path):
    return Image.open(io.BytesIO(jar.read("assets/minecraft/textures/" + path + ".png"))).convert("RGBA")


def stamp(draw, x, y, shape, color):
    for row, line in enumerate(shape):
        for col, mark in enumerate(line):
            if mark == "#":
                draw.point(((x + col) % 16, (y + row) % 16), fill=color)


def concrete_tile(finish, variant, top):
    rng = random.Random(6100 + variant * 43 + top * 17)
    base, shade, light, pore, ridge = CONCRETE
    image = Image.new("RGB", (16, 16), base)
    draw = ImageDraw.Draw(image)
    for x, y in ((0, 1), (6, 0), (11, 2), (4, 6), (9, 7), (1, 11), (11, 12), (6, 14)):
        stamp(draw, x + rng.randrange(-1, 2), y + rng.randrange(-1, 2),
              rng.choice(CLUSTERS), rng.choice((shade, light)))
    if not top:
        # The formwork courses line up across neighboring tiles.
        for y in (3, 9, 14):
            draw.line((0, y, 15, y), fill=light)
            x = rng.randrange(3, 10)
            draw.line((x, y, x + 3, y), fill=ridge)
            x = rng.randrange(2, 11)
            draw.line((x, y - 1, x + 3, y - 1), fill=shade)
    for _ in range(9):
        x, y = rng.randrange(16), rng.randrange(16)
        if top or y not in (3, 9, 14):
            draw.point((x, y), fill=rng.choice((pore, light)))
    if finish == "mossy":
        growth = (
            ((0, 11, 2), (2, 11, 0), (6, 12, 3), (12, 6, 2), (2, 4, 2)),
            ((1, 6, 3), (7, 4, 1), (10, 5, 0), (11, 8, 3), (5, 13, 2)),
            ((3, 8, 2), (5, 10, 1), (8, 11, 0), (11, 12, 3), (9, 1, 2)),
        )
        for x, y, shape in growth[variant]:
            y = (y + 6 * top) % 16
            stamp(draw, x, y, CLUSTERS[shape], MOSS[0])
            stamp(draw, x + 1, y + 1, (" ##", "###"), MOSS[1])
            stamp(draw, x + 2, y + 1, ("##",), MOSS[2])
    if finish == "scorched":
        marks = (
            ((3, 4, 0), (7, 7, 2), (5, 12, 3)),
            ((10, 2, 3), (3, 9, 1), (10, 12, 2)),
            ((7, 5, 0), (9, 7, 2), (3, 13, 3)),
        )
        for x, y, shape in marks[variant]:
            y = (y + 4 * top) % 16
            stamp(draw, x - 1, y - 1, CLUSTERS[shape], SOOT[0])
            stamp(draw, x, y, ("##", " ##"), SOOT[1])
            stamp(draw, x, y, ("#",), SOOT[2])
            stamp(draw, x, y + 2, (" ##",), shade)
    return image.convert("RGBA")


def brick_tile():
    image = Image.new("RGB", (16, 16), "#797a75")
    draw = ImageDraw.Draw(image)
    palettes = (
        ("#626969", "#717979", "#51595a"),
        ("#596163", "#687173", "#4c5456"),
        ("#686e6e", "#767d7b", "#565e60"),
    )
    rng = random.Random(6217)
    for row, offset in enumerate((3, 0, 5, 1)):
        for start, width in ((offset, 9), (offset + 9, 7)):
            clay, light, shade = rng.choice(palettes)
            for col in range(1, width):
                x, y = (start + col) % 16, row * 4
                draw.point((x, y), fill=light if col < width - 1 else clay)
                draw.point((x, y + 1), fill=clay)
                draw.point((x, y + 2), fill=shade if col > 2 else clay)
            x = (start + rng.randrange(2, width - 2)) % 16
            stamp(draw, x, row * 4 + 1, ("##", " #"), light)
    return image.convert("RGBA")


def tile_name(finish, surface, variant=0):
    suffix = f"_{variant + 1}" if variant else ""
    return f"f1_{finish}_{surface}{suffix}"


def tiles_for_pack():
    tiles = {}
    for finish in ("concrete", "mossy", "scorched"):
        for i in range(3):
            for top in (False, True):
                tiles[tile_name(finish, "top" if top else "side", i)] = concrete_tile(finish, i, top)
    tiles[tile_name("brick", "side")] = brick_tile()
    for finish, base, dark, light in (("concrete", "#494741", "#3f3d38", "#514e47"),
                                     ("brick", "#333839", "#2a3031", "#404544")):
        image = Image.new("RGBA", (16, 16), base)
        draw = ImageDraw.Draw(image)
        stamp(draw, 0, 1, CLUSTERS[0], dark)
        stamp(draw, 7, 6, CLUSTERS[1], light)
        stamp(draw, 10, 12, CLUSTERS[2], dark)
        stamp(draw, 2, 10, CLUSTERS[3], dark)
        tiles[tile_name(finish, "reveal")] = image
    return tiles


def tile_ref(finish, surface, variant=0):
    return "beatjap:block/" + tile_name(finish, surface, variant)


def cube_model(finish, index=0):
    side, top = tile_ref(finish, "side", index), tile_ref(finish, "top", index)
    return {"parent": "minecraft:block/cube_bottom_top",
            "textures": {"side": side, "top": top, "bottom": top}}


def box_uv(start, end):
    x0, y0, z0 = start
    x1, y1, z1 = end
    v0, v1 = 16 - y1, 16 - y0
    return {"north": [16 - x1, v0, 16 - x0, v1], "south": [x0, v0, x1, v1],
            "west": [z0, v0, z1, v1], "east": [16 - z1, v0, 16 - z0, v1],
            "up": [x0, z0, x1, z1], "down": [x0, 16 - z1, x1, 16 - z0]}


def slit_model(spec):
    elements = []
    for z0, z1, opening in ((0, 4, spec.front), (4, 16, spec.back)):
        left, bottom, right, top = opening
        if spec.front == HORIZONTAL[0]:
            frame = ((0, 0, 16, bottom, "up"), (0, top, 16, 16, "down"),
                     (0, bottom, left, top, "east"), (right, bottom, 16, top, "west"))
        else:
            frame = ((0, 0, left, 16, "east"), (right, 0, 16, 16, "west"),
                     (left, 0, right, bottom, "up"), (left, top, right, 16, "down"))
        for x0, y0, x1, y1, reveal_face in frame:
            start, end = [x0, y0, z0], [x1, y1, z1]
            boundary = {"north": z0 == 0, "south": z1 == 16, "west": x0 == 0,
                        "east": x1 == 16, "up": y1 == 16, "down": y0 == 0}
            faces = {}
            for face, uv in box_uv(start, end).items():
                if boundary[face]:
                    texture = "cap" if face in ("up", "down") else "side"
                    faces[face] = {"uv": uv, "texture": "#" + texture, "cullface": face}
                elif face == reveal_face or (face == "south" and z0 == 0):
                    faces[face] = {"uv": uv, "texture": "#reveal"}
            elements.append({"from": start, "to": end, "faces": faces})
    side = tile_ref(spec.finish, "side")
    cap = side if spec.finish == "brick" else tile_ref(spec.finish, "top")
    return {"parent": "minecraft:block/block",
            "textures": {"particle": "#side", "side": side, "cap": cap,
                         "reveal": tile_ref(spec.finish, "reveal")},
            "elements": elements}


def adapt_state(jar, template, rename):
    state = vanilla_json(jar, "blockstates/" + template)
    if "variants" in state:
        entries = state["variants"].values()
    else:
        entries = (part["apply"] for part in state["multipart"])
    for entry in entries:
        vanilla_name = entry["model"].split("/")[-1]
        entry["model"] = "beatjap:block/" + rename(vanilla_name)
    return state


def make_block(jar, spec):
    name = spec.name
    side, top = tile_ref(spec.finish, "side"), tile_ref(spec.finish, "top")
    surfaces = {"side": side, "top": top, "bottom": top}

    def child(parent, textures):
        return {"parent": "minecraft:block/" + parent, "textures": textures}

    if spec.form == "cube":
        models = {name + (f"_{i + 1}" if i else ""): cube_model(spec.finish, i) for i in range(3)}
        state = {"variants": {"": [{"model": "beatjap:block/" + key} for key in models]}}
    elif spec.form == "slit":
        models = {name: slit_model(spec)}
        state = adapt_state(jar, "carved_pumpkin", lambda _: name)
    elif spec.form == "stairs":
        models = {name + suffix: child(parent, surfaces) for suffix, parent in
                  (("", "stairs"), ("_inner", "inner_stairs"), ("_outer", "outer_stairs"))}
        state = adapt_state(jar, "stone_brick_stairs", lambda old: old.replace("stone_brick_stairs", name))
    elif spec.form == "slab":
        models = {name: child("slab", surfaces), name + "_top": child("slab_top", surfaces)}
        state = adapt_state(jar, "stone_brick_slab",
                            lambda old: "f1_concrete" if old == "stone_bricks"
                            else old.replace("stone_brick_slab", name))
    else:
        models = {name + "_" + suffix: child(parent, {"wall": side}) for suffix, parent in
                  (("post", "template_wall_post"), ("side", "template_wall_side"),
                   ("side_tall", "template_wall_side_tall"), ("inventory", "wall_inventory"))}
        state = adapt_state(jar, "stone_brick_wall", lambda old: old.replace("stone_brick_wall", name))
    return state, models


def font(size):
    return ImageFont.load_default(size=size)


def rotate(point, x_turn, y_turn, center):
    x, y, z = (value - center for value in point)
    if x_turn:
        y, z = -y, -z
    for _ in range(y_turn // 90):
        x, z = -z, x
    return (x + center, y + center, z + center)


class Preview:
    def __init__(self, jar, models, tiles):
        self.jar = jar
        self.models = models
        self.tiles = {"beatjap:block/" + name: img for name, img in tiles.items()}
        # Share Minecraft face ordering with the existing fortification preview.
        self.vertices = runpy.run_path(str(MOD / "tools/fortification_assets.py"))["face_vertices"]

    def model_data(self, key):
        namespace, path = key.split(":") if ":" in key else ("minecraft", key)
        if namespace == "beatjap":
            return self.models[path.split("/")[-1]]
        return vanilla_json(self.jar, "models/" + path)

    def resolve(self, key):
        texture_refs = {}
        elements = None
        while key:
            model = self.model_data(key)
            if elements is None:
                elements = model.get("elements")
            for name, value in model.get("textures", {}).items():
                texture_refs.setdefault(name, value)
            key = model.get("parent")
        return elements, texture_refs

    def texture(self, key):
        if key not in self.tiles:
            self.tiles[key] = vanilla_tile(self.jar, key.split(":")[-1])
        return self.tiles[key]

    def faces(self, entry, offset=(0, 0, 0), pieces=None, textures=None):
        if pieces is None:
            pieces, textures = self.resolve(entry["model"])
        x_turn, y_turn = entry.get("x", 0), entry.get("y", 0)
        for piece in pieces:
            coordinates = self.vertices(piece)
            defaults = box_uv(piece["from"], piece["to"])
            for face, surface in piece["faces"].items():
                key = surface["texture"]
                while key.startswith("#"):
                    key = textures[key[1:]]
                direction = face
                if x_turn:
                    direction = {"north": "south", "south": "north",
                                 "up": "down", "down": "up"}.get(direction, direction)
                if direction in DIRECTIONS:
                    direction = DIRECTIONS[(DIRECTIONS.index(direction) + y_turn // 90) % 4]
                a, b, c = (rotate(p, x_turn, y_turn, 8) for p in coordinates[face])
                points = (a, b, c, tuple(bi + ci - ai for ai, bi, ci in zip(a, b, c)))
                uv = surface.get("uv", defaults[face])
                if entry.get("uvlock"):
                    # Regenerate the quad's UVs in world orientation.
                    low, high = ([fn(axis) for axis in zip(*points)] for fn in (min, max))
                    quad = self.vertices({"from": low, "to": high})[direction]
                    aligned = (*quad, tuple(bi + ci - ai for ai, bi, ci in zip(*quad)))
                    u0, v0, u1, v1 = box_uv(low, high)[direction]
                    uv_points = ((u0, v0), (u1, v0), (u0, v1), (u1, v1))
                    uv = [uv_points[aligned.index(p)] for p in points[:3]]
                else:
                    u0, v0, u1, v1 = uv
                    uv = [(u0, v0), (u1, v0), (u0, v1)]
                world = [tuple(p + delta for p, delta in zip(point, offset)) for point in points[:3]]
                yield world, self.texture(key), uv, FACE_LIGHT[direction]


def render(faces, canvas, yaw, pitch, scale, padding=2):
    yaw, pitch = math.radians(yaw), math.radians(pitch)
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    quads, all_x, all_y = [], [], []
    for points, texture, uv, light in faces:
        projected = []
        for x, y, z in points:
            distance = sy * x + cy * z
            projected.append((cy * x - sy * z, sp * distance - cp * y, cp * distance + sp * y))
        (x, y, depth), (x1, y1, depth1), (x2, y2, depth2) = projected
        xs, ys = (x, x1, x2, x1 + x2 - x), (y, y1, y2, y1 + y2 - y)
        all_x.extend(xs)
        all_y.extend(ys)
        quads.append((projected, texture, uv, light))
    width, height = canvas
    x0, x1, y0, y1 = min(all_x), max(all_x), min(all_y), max(all_y)
    scale = min(scale, (width - padding * 2) / (x1 - x0), (height - padding * 2) / (y1 - y0))
    ox = (width - (x0 + x1) * scale) / 2
    oy = (height - (y0 + y1) * scale) / 2
    image = Image.new("RGBA", canvas)
    depths = [[-math.inf] * width for _ in range(height)]
    pixels = image.load()
    for points, texture, uv, light in quads:
        (x, y, depth), (x1, y1, depth1), (x2, y2, depth2) = points
        dx1, dy1, dx2, dy2 = ((x1 - x) * scale, (y1 - y) * scale, (x2 - x) * scale, (y2 - y) * scale)
        area = dx1 * dy2 - dy1 * dx2
        if area <= 0.0001:
            continue
        x, y = x * scale + ox, y * scale + oy
        xs, ys = (x, x + dx1, x + dx2, x + dx1 + dx2), (y, y + dy1, y + dy2, y + dy1 + dy2)
        texels = texture.load()
        (u, v), (u1, v1), (u2, v2) = uv
        for py in range(max(0, math.floor(min(ys))), min(height, math.ceil(max(ys)))):
            for px in range(max(0, math.floor(min(xs))), min(width, math.ceil(max(xs)))):
                dx, dy = px + 0.5 - x, py + 0.5 - y
                s = (dx * dy2 - dy * dx2) / area
                t = (dx1 * dy - dy1 * dx) / area
                if not (0 <= s <= 1 and 0 <= t <= 1):
                    continue
                rank = depth + s * (depth1 - depth) + t * (depth2 - depth)
                if rank <= depths[py][px]:
                    continue
                tx = min(texture.width - 1, int(u + s * (u1 - u) + t * (u2 - u)))
                ty = min(texture.height - 1, int(v + s * (v1 - v) + t * (v2 - v)))
                r, g, b, alpha = texels[tx, ty]
                if alpha:
                    depths[py][px] = rank
                    pixels[px, py] = (round(r * light), round(g * light), round(b * light), alpha)
    return image


def model_entry(name):
    return {"model": "beatjap:block/" + name}


def default_entry(spec):
    return model_entry(spec.name + ("_inventory" if spec.form == "wall" else ""))


def hero_angles(spec):
    if spec.form == "stairs":
        return 225, 30
    if spec.form == "slit":
        return 135, 19
    return 135, 30


def inventory_icon(preview, spec):
    # Keep the slit legible at inventory size with a shallower pitch and yaw.
    yaw, pitch = (158, 13) if spec.form == "slit" else hero_angles(spec)
    return render(preview.faces(default_entry(spec)), (16, 16), yaw, pitch, 0.8, padding=1)


def paste_sprite(panel, sprite, position):
    panel.paste(sprite, position, sprite)


def wall_entries(state, **conditions):
    for part in state["multipart"]:
        if all(conditions.get(side) == value for side, value in part["when"].items()):
            yield part["apply"]


def front_tiles(preview, spec, state, rng):
    for row in range(3):
        for col in range(3):
            if spec.form == "cube":
                entries = [rng.choice(state["variants"][""])]
            elif spec.form == "wall":
                entries = wall_entries(state, up="true", east="low", west="low")
            else:
                entries = [default_entry(spec)]
            for entry in entries:
                yield from preview.faces(entry, (16 * col, 16 * row, 0))


def contact_sheet(preview, states, icons):
    panel = Image.new("RGB", (1544, 845), "#202825")
    draw = ImageDraw.Draw(panel)
    ink, muted = "#f2eee3", "#b7c1b8"
    draw.text((24, 17), "F1   Cast concrete & firing slits", font=font(30), fill=ink)
    draw.text((25, 58), "BEATJAP   /   16 x 16 surfaces and inventory art", font=font(16), fill=muted)
    slot = vanilla_tile(preview.jar, "gui/sprites/container/slot").resize((36, 36), NEAREST)
    rng = random.Random(6311)
    for i, spec in enumerate(SPECS):
        x, y = 24 + (i % 5) * 302, 94 + (i // 5) * 256
        draw.rectangle((x, y, x + 287, y + 239), fill="#313b36")
        draw.text((x + 12, y + 10), spec.en, font=font(17), fill=ink)
        draw.line((x + 12, y + 36, x + 275, y + 36), fill="#515e54")
        draw.rectangle((x + 12, y + 53, x + 107, y + 148), fill="#252b27")
        tile = render(front_tiles(preview, spec, states[spec.name], rng), (96, 96), 180, 0, 2, padding=0)
        paste_sprite(panel, tile, (x + 12, y + 53))
        hero = render(preview.faces(default_entry(spec)), (164, 120), *hero_angles(spec), 4.7)
        paste_sprite(panel, hero, (x + 114, y + 42))
        draw.text((x + 12, y + 155), "3 x 3 front", font=font(13), fill=muted)
        draw.text((x + 168, y + 165), "45° view", font=font(13), fill=muted)
        paste_sprite(panel, slot, (x + 12, y + 190))
        paste_sprite(panel, icons[spec.name].resize((32, 32), NEAREST), (x + 14, y + 192))
        draw.text((x + 55, y + 200), "Inventory", font=font(13), fill=muted)
        if spec.form == "slit":
            rear = render(preview.faces(default_entry(spec)), (55, 54), 18, 8, 2.7)
            paste_sprite(panel, rear, (x + 139, y + 183))
            draw.text((x + 200, y + 199), "Inner face", font=font(13), fill=muted)
    draw.text((24, 608), "Stairs", font=font(18), fill=ink)
    draw.text((791, 608), "Slab   /   four views of each height", font=font(18), fill=ink)
    for col, face in enumerate(DIRECTIONS):
        for form, left in (("stairs", 24), ("slab", 791)):
            x = left + col * 180
            draw.rectangle((x, 637, x + 171, 816), fill="#313b36")
            draw.text((x + 10, 645), face.title(), font=font(15), fill=ink)
            variants = states["f1_concrete_" + form]["variants"]
            if form == "stairs":
                for row, half in enumerate(("bottom", "top")):
                    entry = variants[f"facing={face},half={half},shape=straight"]
                    sprite = render(preview.faces(entry), (76, 67), 135, 29, 2.6)
                    paste_sprite(panel, sprite, (x + 16, 667 + row * 69))
                    draw.text((x + 100, 696 + row * 69), half.title(), font=font(13), fill=muted)
            else:
                for row, kind in enumerate(("bottom", "top", "double")):
                    sprite = render(preview.faces(variants["type=" + kind]), (58, 48),
                                    135 + col * 90, 29, 1.9)
                    paste_sprite(panel, sprite, (x + 20, 667 + row * 48))
                    draw.text((x + 91, 683 + row * 48), kind.title(), font=font(13), fill=muted)
    return panel


def steve_faces(preview, offset):
    skin = "minecraft:entity/player/wide/steve"
    parts = []
    for start, dimensions, tex in (
        ((4, 24, 4), (8, 8, 8), (0, 0)), ((4, 12, 6), (8, 12, 4), (16, 16)),
        ((12, 12, 6), (4, 12, 4), (40, 16)), ((0, 12, 6), (4, 12, 4), (32, 48)),
        ((8, 0, 6), (4, 12, 4), (0, 16)), ((4, 0, 6), (4, 12, 4), (16, 48)),
    ):
        w, h, d = dimensions
        u, v = tex
        top, bottom = [u + d, v, u + d + w, v + d], [u + d + w, v, u + 2 * w + d, v + d]
        side_uv = (
            ("east", u, d), ("north", u + d, w),
            ("west", u + d + w, d), ("south", u + 2 * d + w, w),
        )
        faces = {face: {"texture": skin, "uv": [x, v + d, x + span, v + d + h]}
                 for face, x, span in side_uv}
        faces.update(up={"texture": skin, "uv": top}, down={"texture": skin, "uv": bottom})
        parts.append({"from": start, "to": [a + b for a, b in zip(start, dimensions)], "faces": faces})
    return preview.faces({}, offset, parts, {})


def scene_sheet(preview, states):
    panel = Image.new("RGB", (1296, 844), "#d8ddd3")
    draw = ImageDraw.Draw(panel)
    draw.rectangle((0, 706, 1296, 844), fill="#27322c")
    draw.text((34, 22), "F1   Field wall", font=font(35), fill="#26322d")
    draw.text((36, 68), "Cast concrete, blue-brick openings and vanilla scale references",
              font=font(17), fill="#425249")
    placements = {}

    def place(x, y, z, name):
        entry = {"model": name} if ":" in name else model_entry("f1_" + name)
        placements[x, y, z] = entry

    # Planks frame the sample opening. Grass, dirt and stone establish scale and palette.
    grass = preview.texture("minecraft:block/grass_block_top")
    tint = ImageChops.multiply(grass, Image.new("RGBA", grass.size, (126, 170, 79, 255)))
    preview.tiles["f1_preview:grass"] = tint
    preview.models["preview_grass"] = {
        "parent": "minecraft:block/cube_bottom_top",
        "textures": {"top": "f1_preview:grass", "side": "minecraft:block/grass_block_side",
                     "bottom": "minecraft:block/dirt"},
    }
    preview.models["preview_masonry"] = {
        "parent": "minecraft:block/cube_all", "textures": {"all": tile_ref("brick", "side")},
    }
    for x in range(12):
        for z in range(-2, 5):
            place(x, -1, z, "beatjap:block/preview_grass")
    for x, z in ((2, -1), (3, -1), (4, -1), (5, -1), (6, -1), (3, 0), (2, 0), (1, 0), (2, -2)):
        place(x, -1, z, "minecraft:block/dirt")
    for x in range(5, 11):
        for z in range(1, 4):
            for y in range(3):
                place(x, y, z, "concrete" + ("_2" if (x + y + z) % 3 == 0 else ""))
        place(x, 3, 1, "concrete_slab")
        place(x, 3, 2, "beatjap:block/preview_grass")
        place(x, 3, 3, "beatjap:block/preview_grass")
    for x, y, suffix in ((5, 0, "mossy_concrete"), (7, 0, "mossy_concrete_2"),
                         (10, 0, "mossy_concrete_3"), (9, 2, "scorched_concrete"),
                         (6, 1, "concrete_rifle_slit"), (8, 1, "concrete_machine_gun_slit")):
        place(x, y, 1, suffix)
    # Show daylight behind both concrete openings.
    for x in (6, 8):
        for z in (2, 3):
            placements.pop((x, 1, z))
    for x in range(1, 5):
        for y in range(2):
            place(x, y, 1, "beatjap:block/preview_masonry")
        place(x, 2, 1, "concrete_slab")
    place(1, 1, 1, "blue_brick_machine_gun_slit")
    place(4, 1, 1, "blue_brick_rifle_slit")
    for y in (0, 1):
        place(2, y, 1, "minecraft:block/spruce_planks")
    place(2, 0, 0, "minecraft:block/stone_bricks")
    place(0, 0, 2, "minecraft:block/stone_bricks")
    place(0, 0, 3, "minecraft:block/stone")
    place(1, 0, 3, "minecraft:block/oak_planks")
    placements[10, 3, 1] = states["f1_concrete_stairs"]["variants"]["facing=south,half=bottom,shape=straight"]

    wall = states["f1_concrete_wall"]
    chunks = [preview.faces(entry, (x * 16, y * 16, z * 16))
              for (x, y, z), entry in placements.items()]
    for x, flags in ((7, {"up": "true", "east": "low"}), (8, {"west": "low", "east": "low"}),
                     (9, {"up": "true", "west": "low"})):
        for entry in wall_entries(wall, **flags):
            chunks.append(preview.faces(entry, (x * 16, 64, 32)))
    chunks.append(steve_faces(preview, (53, 0, -21)))
    scene = render(itertools.chain.from_iterable(chunks), (1260, 669), 151, 24, 5.4, padding=22)
    paste_sprite(panel, scene, (18, 82))
    legend = (("concrete", "side", "Cast concrete"), ("mossy", "side", "Mossy cast concrete"),
              ("scorched", "side", "Scorched cast concrete"), ("brick", "side", "Blue brick"),
              ("", "", "Vanilla Steve"))
    for i, (finish, face, label) in enumerate(legend):
        x = 36 + 247 * i
        img = preview.texture(tile_ref(finish, face)) if finish else (
            preview.texture("minecraft:entity/player/wide/steve").crop((8, 8, 16, 16)))
        paste_sprite(panel, img.resize((38, 38), NEAREST), (x, 770))
        draw.text((x + 49, 779), label, font=font(17), fill="#eeeade")
    return panel


def main(jar):
    textures = tiles_for_pack()
    states, models = {}, {}
    for spec in SPECS:
        states[spec.name], block_models = make_block(jar, spec)
        models.update(block_models)
    preview = Preview(jar, models.copy(), textures)
    icons = {spec.name: inventory_icon(preview, spec) for spec in SPECS}
    sheet = contact_sheet(preview, states, icons)
    scene = scene_sheet(preview, states)

    for name, tile in textures.items():
        png_out(ASSETS / "textures/block" / f"{name}.png", tile)
    for name, model in models.items():
        json_out(ASSETS / "models/block" / f"{name}.json", model)
    for spec in SPECS:
        name = spec.name
        json_out(ASSETS / "blockstates" / f"{name}.json", states[name])
        json_out(ASSETS / "models/item" / f"{name}.json",
                 {"parent": "minecraft:item/generated", "textures": {"layer0": "beatjap:item/" + name}})
        json_out(ASSETS / "items" / f"{name}.json",
                 {"model": {"type": "minecraft:model", "model": "beatjap:item/" + name}})
        png_out(ASSETS / "textures/item" / f"{name}.png", icons[name])
    json_out(MOD.parent / "_lang_fragment.json",
             {language: {"block.beatjap." + spec.name: getattr(spec, attr) for spec in SPECS}
              for language, attr in (("zh_cn", "zh"), ("en_us", "en"))})
    png_out(PREVIEW / "gap_f1.png", sheet)
    png_out(PREVIEW / "gap_f1_scene.png", scene)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR, help="Path to the MC 26.3 client jar.")
    with ZipFile(parser.parse_args().client_jar) as client_jar:
        main(client_jar)
