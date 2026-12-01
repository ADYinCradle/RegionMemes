"""Generate the R3 farm doors, paper panes, and two visual checks from the 26.3 client jar."""

import json
import math
import os
import random
from argparse import ArgumentParser
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageColor, ImageDraw, ImageFont, ImageOps


MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjap"
PREVIEW = MOD.parent / "_preview"
NEAREST = Image.Resampling.NEAREST
WOOD = ("#4c3329", "#674735", "#805c42", "#916b4c")
IRON = ("#343333", "#545550", "#7b7c70", "#a4a393")
PANE_DIRECTIONS = ("north", "east", "south", "west")
PANE_CONNECTIONS = dict.fromkeys(PANE_DIRECTIONS, "false") | {"east": "true", "west": "true"}


@dataclass(frozen=True)
class WindowSpec:
    name: str
    zh: str
    en: str
    seed: int
    mullions: tuple[int, ...]
    rails: tuple[int, ...]
    ornament: str = ""


@dataclass(frozen=True)
class DoorSpec:
    name: str
    zh: str
    en: str
    seed: int
    joints: tuple[int, ...]
    board_colors: tuple[str, ...]
    hardware: str


WINDOWS = (
    WindowSpec("farm_paper_window_straight", "木格纸窗（直棂）", "Straight-Lattice Paper Window", 301, (0, 5, 10), (0,)),
    WindowSpec("farm_paper_window_grid", "木格纸窗（方格）", "Square-Lattice Paper Window", 302, (0, 4, 8, 12), (0, 4, 8, 12)),
    WindowSpec("farm_paper_window_torn", "木格纸窗（破洞）", "Torn Paper Window", 303, (0, 5, 10), (0,), "tear"),
    WindowSpec("farm_paper_window_papercut", "木格纸窗（贴红窗花）", "Red Papercut Window", 304, (0, 8), (0, 8), "flower"),
)
DOORS = (
    DoorSpec("farm_hall_plank_door", "堂屋双开板门", "Main Hall Plank Door", 311, (4, 8, 12),
             ("#9e744c", "#906747", "#a27951", "#956d49"), "hall"),
    DoorSpec("farm_wicket_door", "柴扉", "Roughwood Wicket", 312, (5, 10),
             ("#918065", "#827259", "#988569"), "wicket"),
    DoorSpec("farm_courtyard_gate", "院落大门", "Courtyard Gate", 313, (4, 8, 12),
             ("#79523a", "#6b4834", "#80573d", "#724e38"), "gate"),
)


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def tinted(color, amount):
    return tuple(max(0, min(255, value + amount)) for value in ImageColor.getrgb(color)) + (255,)


def template(jar, kind, name):
    return json.loads(jar.read(f"assets/minecraft/{kind}/{name}.json"))


def vanilla_image(jar, path):
    return Image.open(BytesIO(jar.read(f"assets/minecraft/textures/{path}.png"))).convert("RGBA")


def window_face(spec):
    rng = random.Random(spec.seed)
    sheet = Image.new("RGBA", (16, 16), (217, 202, 157, 218))
    draw = ImageDraw.Draw(sheet)
    paper_light, paper_fold = (228, 213, 173, 228), (199, 182, 134, 213)
    for left, right in zip(spec.mullions, (*spec.mullions[1:], 16)):
        for top, bottom in zip(spec.rails, (*spec.rails[1:], 16)):
            draw.line((left + 1, top + 1, right - 1, top + 1), fill=paper_light)
            draw.line((left + 1, bottom - 1, right - 1, bottom - 1), fill=paper_fold)
            if bottom - top > 5:
                for _ in range(2):
                    x = rng.randrange(left + 1, right - 1)
                    y = rng.randrange(top + 2, bottom - 1)
                    draw.line((x, y, min(x + 1, right - 1), y), fill=rng.choice((paper_light, paper_fold)))

    dark, middle, light, endgrain = WOOD
    for x in spec.mullions:
        draw.line((x, 0, x, 15), fill=middle)
        for y in rng.sample(range(2, 12), 2):
            draw.line((x, y, x, y + 2), fill=light)
    for y in spec.rails:
        draw.line((0, y, 15, y), fill=dark)
        for x in spec.mullions:
            draw.point((x, y), fill=middle)
        x = rng.randrange(1, 12)
        draw.line((x, y, x + 2, y), fill=light)

    if spec.ornament == "tear":
        # Break only the paper between two intact rods. The rim is a folded paper edge.
        draw.polygon([(7, 4), (8, 5), (8, 7), (9, 7), (9, 11), (8, 12),
                      (7, 10), (6, 11), (6, 6)], fill=(174, 153, 111, 245))
        draw.polygon([(7, 5), (7, 7), (8, 7), (9, 8), (9, 10), (8, 11),
                      (7, 9), (6, 10), (6, 7)], fill=(0, 0, 0, 0))
        draw.point([(7, 4), (8, 12), (6, 6)], fill=(238, 224, 185, 246))
        draw.line((12, 12, 13, 13), fill=paper_fold)
    elif spec.ornament == "flower":
        # A four-petal floral paper cut, hand-drawn with openwork at the shoulders.
        rows = (
            ".....r.....",
            "....rHr....",
            "...rH.Hr...",
            "..rHd.dHr..",
            ".rHdrrrdHr.",
            "rH.rrHrr.Hr",
            ".rdrrdrrdr.",
            "..rdd.ddr..",
            "...rd.dr...",
            "....rdr....",
            ".....r.....",
        )
        red = {"r": "#a33530", "H": "#c74b3f", "d": "#862c29"}
        for y, row in enumerate(rows, 3):
            for x, pixel in enumerate(row, 3):
                if pixel in red:
                    draw.point((x, y), fill=red[pixel])
        draw.point((8, 8), fill=endgrain)
    return sheet


def window_edge():
    edge = Image.new("RGBA", (16, 16), WOOD[1])
    draw = ImageDraw.Draw(edge)
    draw.line((7, 0, 7, 15), fill=WOOD[2])
    draw.line((8, 0, 8, 15), fill=WOOD[0])
    draw.line((7, 4, 7, 7), fill=WOOD[3])
    draw.line((8, 10, 8, 13), fill=WOOD[1])
    return edge


def planks(spec):
    rng = random.Random(spec.seed)
    leaf = Image.new("RGBA", (16, 32))
    draw = ImageDraw.Draw(leaf)
    cuts = (0, *spec.joints, 16)
    for index, (left, right) in enumerate(zip(cuts, cuts[1:])):
        color = spec.board_colors[index]
        draw.rectangle((left, 0, right - 1, 31), fill=color)
        draw.line((left, 0, left, 31), fill=tinted(color, -30))
        draw.line((left + 1, 1, left + 1, 30), fill=tinted(color, 12))
        for start in rng.sample(range(2, 27), 4):
            x = rng.randrange(left + 1, right)
            end = min(30, start + rng.randint(2, 6))
            draw.line((x, start, x, end), fill=tinted(color, rng.choice((-12, 12))))
        y = rng.randrange(5, 22)
        x = right - 2
        draw.line((x, y, x, y + 2), fill=tinted(color, -19))
        draw.point((x + 1, y + 1), fill=tinted(color, 10))
    return leaf


def ring(draw, x, y, large=False):
    black, iron, light, shine = IRON
    draw.point((x + 1, y), fill=shine)
    draw.line((x, y + 1, x + 2, y + 1), fill=black)
    draw.point((x + 1, y + 1), fill=iron)
    if large:
        draw.point([(x - 1, y + 3), (x + 3, y + 3)], fill=black)
        draw.line((x, y + 2, x + 2, y + 2), fill=light)
        draw.line((x, y + 4, x + 2, y + 4), fill=black)
        draw.point([(x, y + 3), (x + 2, y + 3), (x + 1, y + 4)], fill=iron)
    else:
        draw.point([(x, y + 2), (x + 2, y + 2), (x + 1, y + 3)], fill=iron)
        draw.point((x, y + 2), fill=light)


def door_face(spec):
    leaf = planks(spec)
    draw = ImageDraw.Draw(leaf)
    black, iron, light, _ = IRON
    if spec.hardware == "hall":
        for y in (2, 25):
            draw.line((0, y, 15, y), fill="#ab8056")
            draw.line((0, y + 1, 15, y + 1), fill="#875e3e")
            draw.line((0, y + 2, 15, y + 2), fill="#604230")
            draw.point([(2, y + 1), (13, y + 1)], fill="#554033")
        ring(draw, 12, 14)
    elif spec.hardware == "wicket":
        for x, cracks in ((5, ((4, 7), (13, 18))), (10, ((5, 9), (24, 27)))):
            for low, high in cracks:
                draw.line((x, low, x, high), fill=(0, 0, 0, 0))
        brace = [(1, 25), (6, 19), (8, 17), (14, 9)]
        draw.line([(x, y + 1) for x, y in brace], fill="#554835", width=3)
        draw.line(brace, fill="#776349", width=2)
        draw.line(brace, fill="#a28a66")
        for y, left, right in ((8, 1, 14), (26, 0, 14)):
            draw.line((left, y, right, y), fill="#a48c6a")
            draw.line((left, y + 1, right, y + 1), fill="#7e6b51")
            draw.line((left, y + 2, right - 1, y + 2), fill="#5b4d3b")
            draw.point([(3, y + 1), (12, y + 1)], fill="#55483a")
        ring(draw, 11, 14)
    else:
        for y in (5, 23):
            draw.rectangle((0, y, 15, y + 2), fill=iron)
            draw.line((0, y, 15, y), fill="#6b6960")
            draw.line((0, y + 2, 15, y + 2), fill=black)
            draw.point([(2, y + 1), (6, y + 1), (10, y + 1), (14, y + 1)], fill=light)
        draw.rectangle((12, 13, 14, 18), fill="#513b30")
        ring(draw, 12, 13, large=True)
    draw.line((0, 0, 15, 0), fill=tinted(spec.board_colors[0], 14))
    draw.line((0, 31, 15, 31), fill=tinted(spec.board_colors[0], -29))
    return leaf


def door_icon(spec):
    image = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(image)
    outline = tinted(spec.board_colors[0], -41)
    draw.rectangle((3, 1, 11, 14), fill=outline)
    draw.line((4, 2, 4, 13), fill=tinted(spec.board_colors[0], -16))
    for x in range(5, 11):
        color = spec.board_colors[min((x - 5) // 2, len(spec.board_colors) - 1)]
        draw.line((x, 2, x, 13), fill=tinted(color, 4 if x % 2 else -14))
    draw.line((4, 2, 10, 2), fill=tinted(spec.board_colors[0], 22))
    if spec.hardware == "wicket":
        draw.line((5, 12, 10, 5), fill="#5b4d3b", width=2)
        draw.line((5, 11, 10, 4), fill="#b49a73")
    for y in (4, 11):
        if spec.hardware == "gate":
            draw.line((4, y, 11, y), fill=IRON[1])
            draw.point([(5, y), (8, y)], fill=IRON[2])
        else:
            draw.line((5, y, 10, y), fill=tinted(spec.board_colors[0], 20))
            draw.line((5, y + 1, 10, y + 1), fill=tinted(spec.board_colors[0], -25))
    draw.point((9, 7), fill=IRON[2])
    draw.point([(8, 8), (10, 8), (9, 9)], fill=IRON[1])
    return image


def make_assets(jar):
    models, states, icons, tiles, door_leaves = {}, {}, {}, {}, {}
    window_ref = template(jar, "blockstates", "glass_pane")
    door_ref = template(jar, "blockstates", "oak_door")
    tiles["farm_window_edge"] = window_edge()
    for spec in WINDOWS:
        name = spec.name
        tiles[name] = window_face(spec)
        icons[name] = (f"beatjap:block/{name}", tiles[name])
        sprites = {"edge": "farm_window_edge", "pane": name}
        parts = []
        for part in window_ref["multipart"]:
            apply = part["apply"]
            ref = apply["model"].split("/")[-1]
            target = ref.replace("glass_pane", name, 1)
            source = template(jar, "models/block", ref)
            textures = {key: {**value, "sprite": f"beatjap:block/{sprites[key]}"}
                        for key, value in source["textures"].items()}
            models[target] = {"parent": source["parent"], "textures": textures}
            parts.append({**part, "apply": {**apply, "model": f"beatjap:block/{target}"}})
        states[name] = {"multipart": parts}
    for spec in DOORS:
        name = spec.name
        leaf = door_face(spec)
        door_leaves[name] = leaf
        tiles[f"{name}_top"] = leaf.crop((0, 0, 16, 16))
        tiles[f"{name}_bottom"] = leaf.crop((0, 16, 16, 32))
        icon = door_icon(spec)
        icons[name] = (f"beatjap:item/{name}", icon)
        variants = {}
        for key, apply in door_ref["variants"].items():
            ref = apply["model"].split("/")[-1]
            target = ref.replace("oak_door", name, 1)
            source = template(jar, "models/block", ref)
            models[target] = {"parent": source["parent"],
                              "textures": {half: f"beatjap:block/{name}_{half}" for half in ("bottom", "top")}}
            variants[key] = {**apply, "model": f"beatjap:block/{target}"}
        states[name] = {"variants": variants}
    return models, states, icons, tiles, door_leaves


def write_assets(models, states, icons, tiles):
    for name, image in tiles.items():
        path = ASSETS / f"textures/block/{name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        image.save(path)
    for name, model in models.items():
        write_json(ASSETS / f"models/block/{name}.json", model)
    for name, state in states.items():
        write_json(ASSETS / f"blockstates/{name}.json", state)
    for name, (sprite, icon) in icons.items():
        if sprite.startswith("beatjap:item/"):
            path = ASSETS / f"textures/item/{name}.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            icon.save(path)
        write_json(ASSETS / f"models/item/{name}.json",
                   {"parent": "minecraft:item/generated", "textures": {"layer0": sprite}})
        write_json(ASSETS / f"items/{name}.json",
                   {"model": {"type": "minecraft:model", "model": f"beatjap:item/{name}"}})
    specs = (*WINDOWS, *DOORS)
    write_json(MOD.parent / "_lang_fragment.json", {
        "zh_cn": {f"block.beatjap.{spec.name}": spec.zh for spec in specs},
        "en_us": {f"block.beatjap.{spec.name}": spec.en for spec in specs},
    })


# The contact sheet and wall scene use the same inherited geometry and UVs as the assets.
FACE_LIGHT = {"up": 1.0, "south": 0.91, "east": 0.77, "west": 0.77, "north": 0.85, "down": 0.63}


def face_corners(start, end):
    x, y, z = start
    u, v, w = end
    return {
        "north": ((u, v, z), (x, v, z), (u, y, z)),
        "south": ((x, v, w), (u, v, w), (x, y, w)),
        "west": ((x, v, z), (x, v, w), (x, y, z)),
        "east": ((u, v, w), (u, v, z), (u, y, w)),
        "up": ((x, v, z), (u, v, z), (x, v, w)),
        "down": ((x, y, w), (u, y, w), (x, y, z)),
    }


@dataclass(frozen=True)
class Face:
    points: tuple
    texture: Image.Image
    light: float
    uv: tuple = (0, 0, 16, 16)
    rotation: int = 0


def pane_variants(state, connections):
    for part in state["multipart"]:
        if all(connections[side] == value for side, value in part.get("when", {}).items()):
            yield part["apply"]


class Stage:
    def __init__(self, jar, models, states, tiles):
        self.jar = jar
        self.models = models
        self.states = states
        self.tiles = tiles
        self.parents = {}
        self.faces = []

    def model(self, apply, origin):
        child = self.models[apply["model"].split("/")[-1]]
        parent_name = child["parent"].split("/")[-1]
        if parent_name not in self.parents:
            self.parents[parent_name] = template(self.jar, "models/block", parent_name)
        yaw = round(apply.get("y", 0) / 90) % 4
        for part in self.parents[parent_name]["elements"]:
            corners = face_corners(part["from"], part["to"])
            for side, face in part["faces"].items():
                sprite = child["textures"][face["texture"][1:]]
                if isinstance(sprite, dict):
                    sprite = sprite["sprite"]
                points = []
                for x, y, z in corners[side]:
                    for _ in range(yaw):
                        x, z = 16 - z, x
                    points.append((origin[0] + x, origin[1] + y, origin[2] + z))
                lit_side = side
                if side in PANE_DIRECTIONS:
                    lit_side = PANE_DIRECTIONS[(PANE_DIRECTIONS.index(side) + yaw) % 4]
                self.faces.append(Face(tuple(points), self.tiles[sprite.split("/")[-1]], FACE_LIGHT[lit_side],
                                       tuple(face["uv"]), face.get("rotation", 0)))

    def pane(self, name, x, y, z):
        for apply in pane_variants(self.states[name], PANE_CONNECTIONS):
            self.model(apply, (16 * x, 16 * y, 16 * z))

    def door(self, name, x, y, z, hinge="right", opened=False, facing="south"):
        for dy, half in enumerate(("lower", "upper")):
            key = f"facing={facing},half={half},hinge={hinge},open={str(opened).lower()}"
            self.model(self.states[name]["variants"][key], (16 * x, 16 * (y + dy), 16 * z))

    def box(self, x, y, z, w, h, d, material, top=None, side_uv=None, top_uv=None):
        for side, points in face_corners((16 * x, 16 * y, 16 * z),
                                        (16 * (x + w), 16 * (y + h), 16 * (z + d))).items():
            if isinstance(material, dict):
                sprite = material[side]
            else:
                sprite = self.tiles[top if side == "up" and top else material]
            uv = top_uv if side == "up" else side_uv if side != "down" else None
            self.faces.append(Face(points, sprite, FACE_LIGHT[side], uv or (0, 0, 16, 16)))


def paint_face(pixels, size, depths, translucent, corners, face):
    (x, y, z), (u, v, w), (a, b, c) = corners
    ux, uy, vx, vy = u - x, v - y, a - x, b - y
    area = ux * vy - uy * vx
    if area <= 0.00001:
        return
    width, height = size
    left = max(0, math.floor(min(x, u, a, x + ux + vx)))
    right = min(width, math.ceil(max(x, u, a, x + ux + vx)))
    top = max(0, math.floor(min(y, v, b, y + uy + vy)))
    bottom = min(height, math.ceil(max(y, v, b, y + uy + vy)))
    tw, th = face.texture.size
    texels = face.texture.load()
    u0, v0, u1, v1 = face.uv
    for py in range(top, bottom):
        offset_y = py + 0.5 - y
        for px in range(left, right):
            offset_x = px + 0.5 - x
            s = (offset_x * vy - offset_y * vx) / area
            t = (ux * offset_y - uy * offset_x) / area
            if not (0 <= s < 1 and 0 <= t < 1):
                continue
            rank = z + s * (w - z) + t * (c - z)
            index = py * width + px
            if rank <= depths[index]:
                continue
            for _ in range(face.rotation // 90):
                s, t = t, 1 - s
            tx = min(tw - 1, max(0, int((u0 + s * (u1 - u0)) * tw / 16)))
            ty = min(th - 1, max(0, int((v0 + t * (v1 - v0)) * th / 16)))
            r, g, b, opacity = texels[tx, ty]
            if not opacity:
                continue
            rgb = (round(r * face.light), round(g * face.light), round(b * face.light))
            if opacity == 255:
                pixels[px, py] = rgb
                depths[index] = rank
            else:
                translucent.setdefault(index, []).append((rank, rgb, opacity))


def render(stage, size, background, yaw=45, pitch=25):
    sine, cosine = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
    rise, height = math.sin(math.radians(pitch)), math.cos(math.radians(pitch))

    def project(point):
        x, y, z = point
        distance = x * sine + z * cosine
        return x * cosine - z * sine, rise * distance - height * y, height * distance + rise * y

    projected = [tuple(map(project, face.points)) for face in stage.faces]
    bounds = []
    for p, q, r in projected:
        bounds.extend((p, q, r, (q[0] + r[0] - p[0], q[1] + r[1] - p[1], 0)))
    min_x, min_y = (min(point[axis] for point in bounds) for axis in (0, 1))
    max_x, max_y = (max(point[axis] for point in bounds) for axis in (0, 1))
    width, rows = size
    scale = min((width - 8) / (max_x - min_x), (rows - 8) / (max_y - min_y))
    offset_x = (width - (min_x + max_x) * scale) / 2
    offset_y = (rows - (min_y + max_y) * scale) / 2
    image = Image.new("RGB", size, background)
    pixels = image.load()
    depths = [-math.inf] * (width * rows)
    translucent = {}
    for face, points in zip(stage.faces, projected):
        corners = [(x * scale + offset_x, y * scale + offset_y, z) for x, y, z in points]
        paint_face(pixels, size, depths, translucent, corners, face)
    for index, layers in translucent.items():
        x, y = index % width, index // width
        color = pixels[x, y]
        for depth, rgb, opacity in sorted(layers):
            if depth > depths[index]:
                color = tuple((front * opacity + back * (255 - opacity) + 127) // 255
                              for front, back in zip(rgb, color))
        pixels[x, y] = color
    return image


def load_scene_tiles(jar, tiles):
    names = ("stone_bricks", "packed_mud", "mud_bricks", "spruce_log", "spruce_log_top", "spruce_planks",
             "oak_planks", "deepslate_tiles", "cracked_deepslate_tiles", "coarse_dirt", "dirt", "dirt_path_top",
             "grass_block_top", "grass_block_side", "grass_block_side_overlay", "oak_leaves")
    scene_tiles = dict(tiles)
    for name in names:
        scene_tiles[name] = vanilla_image(jar, f"block/{name}")
    # The client stores the grass top and overlay as greyscale sprites for biome tinting.
    green = "#87a958"
    scene_tiles["grass_block_top"] = ImageOps.colorize(scene_tiles["grass_block_top"].convert("L"), "#223015", green).convert("RGBA")
    overlay = scene_tiles["grass_block_side_overlay"]
    tint = ImageOps.colorize(overlay.convert("L"), "#263417", green).convert("RGBA")
    tint.putalpha(overlay.getchannel("A"))
    scene_tiles["grass_block_side"] = Image.alpha_composite(scene_tiles["grass_block_side"], tint)
    leaves = scene_tiles["oak_leaves"]
    scene_tiles["oak_leaves"] = ImageOps.colorize(leaves.convert("L"), "#354621", "#879e55").convert("RGBA")
    return scene_tiles


def steve(stage, x, z):
    sprite = vanilla_image(stage.jar, "entity/player/wide/steve")

    def limb(left, bottom, width, height, depth, uv):
        u, v = uv
        sides = {
            "west": (u, v + depth, u + depth, v + depth + height),
            "south": (u + depth, v + depth, u + depth + width, v + depth + height),
            "east": (u + depth + width, v + depth, u + 2 * depth + width, v + depth + height),
            "north": (u + 2 * depth + width, v + depth, u + 2 * depth + 2 * width, v + depth + height),
            "up": (u + depth, v, u + depth + width, v + depth),
            "down": (u + depth + width, v, u + depth + 2 * width, v + depth),
        }
        materials = {side: sprite.crop(box) for side, box in sides.items()}
        scale = 0.95 / 16
        stage.box(x + left * scale, bottom * scale, z - depth * scale / 2,
                  width * scale, height * scale, depth * scale, materials)

    limb(-4, 0, 4, 12, 4, (0, 16))
    limb(0, 0, 4, 12, 4, (16, 48))
    limb(-4, 12, 8, 12, 4, (16, 16))
    limb(-8, 12, 4, 12, 4, (40, 16))
    limb(4, 12, 4, 12, 4, (32, 48))
    limb(-4, 24, 8, 8, 8, (0, 0))


def wall_scene(jar, models, states, tiles):
    stage = Stage(jar, models, states, load_scene_tiles(jar, tiles))
    earth = ("coarse_dirt", "packed_mud", "dirt_path_top")
    grass = {side: stage.tiles["grass_block_side"] for side in FACE_LIGHT}
    grass["up"] = stage.tiles["grass_block_top"]
    grass["down"] = stage.tiles["dirt"]
    rng = random.Random(339)
    for x in range(-4, 15):
        for z in range(-5, 6):
            path = (z >= 0 and x in (4, 5, 11, 12)) or (z in (2, 3) and -2 <= x <= 13)
            material = "dirt" if path else grass
            top = rng.choices(earth, weights=(2, 3, 6))[0] if path else None
            stage.box(x, -0.5, z, 1, 0.5, 1, material, top, side_uv=(0, 0, 16, 8))

    for x in range(10):
        for z in range(-4, 1):
            if z == 0 and x in (4, 5):
                stage.box(x, 0, z, 1, 0.42, 1, "oak_planks", side_uv=(0, 9, 16, 16))
            elif z in (-4, 0) or x in (0, 9):
                stage.box(x, 0, z, 1, 0.42, 1, "stone_bricks", side_uv=(0, 0, 16, 7))
            else:
                stage.box(x, 0, z, 1, 0.42, 1, "spruce_planks", side_uv=(0, 9, 16, 16))
        if x not in (4, 5):
            stage.box(x, 0.42, 0, 1, 0.58, 1, "packed_mud", side_uv=(0, 6, 16, 16))

    # Posts, lintel and sills leave two bays on each side of the main hall doors.
    post_material = {side: stage.tiles["spruce_log"] for side in FACE_LIGHT}
    post_material["up"] = stage.tiles["spruce_log_top"]
    post_material["down"] = stage.tiles["spruce_log_top"]
    for x in (0, 3, 6, 9):
        for y in (1, 2):
            stage.box(x, y, 0, 1, 1, 1, post_material)
    for x, spec in zip((1, 2, 7, 8), WINDOWS):
        stage.box(x, 1, 0, 1, 0.25, 1, "spruce_planks", side_uv=(0, 12, 16, 16))
        stage.pane(spec.name, x, 1.25, 0)
        stage.box(x, 2.25, 0, 1, 0.25, 1, "spruce_planks", side_uv=(0, 0, 16, 4))
        stage.box(x, 2.5, 0, 1, 0.5, 1, "packed_mud", side_uv=(0, 0, 16, 8))
    for x, hinge in ((4, "left"), (5, "right")):
        stage.door(DOORS[0].name, x, 0.42, 0, hinge, facing="north")
        stage.box(x, 2.42, 0, 1, 0.58, 1, "spruce_planks", side_uv=(0, 0, 16, 9))
    for x in range(10):
        stage.box(x, 3, 0, 1, 0.5, 1, "spruce_planks", side_uv=(0, 0, 16, 8))
        for y in range(1, 4):
            stage.box(x, y - 0.5, -4, 1, 1, 1, "spruce_planks")
    for z in range(-3, 0):
        for x in (0, 9):
            for y in range(1, 4):
                stage.box(x, y - 0.5, z, 1, 1, 1, "packed_mud")

    # Sample roof and wall surfaces use only vanilla textures.
    for row, (z, base, depth) in enumerate(((-4.5, 3.36, 1.02), (-3.5, 3.86, 1.02),
                                           (-2.5, 4.36, 2.02), (-0.5, 3.86, 1.02), (0.5, 3.36, 1.02))):
        for i in range(11):
            roof = "cracked_deepslate_tiles" if rng.randrange(7) == 0 else "deepslate_tiles"
            x = i - 0.5
            stage.box(x, base, z, 1, 0.5, depth, roof, side_uv=(0, 0, 16, 8))
            if row == 2:
                stage.box(x, 4.86, -1.79, 1, 0.24, 0.57, "deepslate_tiles",
                          side_uv=(0, 0, 16, 4), top_uv=(0, 0, 16, 9))
        if row in (1, 2, 3):
            for x in (0, 9):
                stage.box(x, 3.5, z, 1, base - 3.5, depth, "packed_mud",
                          side_uv=(0, 0, 16, round((base - 3.5) * 16)))

    for x in (-3, -1, 10, 13):
        z = 2 if x < 0 else 0
        stage.box(x, 0, z, 1, 1, 1, "mud_bricks")
        stage.box(x, 1, z, 1, 1.05, 1, "packed_mud")
    stage.door(DOORS[1].name, -2, 0, 2, "left", facing="north")
    for x, hinge in ((11, "left"), (12, "right")):
        stage.door(DOORS[2].name, x, 0, 0, hinge, facing="north")
    for x in (-3, -2, -1, 10, 11, 12, 13):
        z = 2 if x < 0 else 0
        stage.box(x, 2.05, z - 0.05, 1, 0.2, 1.1,
                  "deepslate_tiles" if x < 0 else "spruce_planks", side_uv=(0, 0, 16, 3))

    for x, z, h in ((-3.6, 0, 0.6), (-3.6, -0.65, 0.81), (13.8, -1, 0.92), (13.8, -1.82, 0.72)):
        stage.box(x, 0, z, 0.72, h, 0.82, "oak_leaves")
    steve(stage, 7.2, 2.86)
    return stage


def paste_sprite(board, sprite, position, size):
    sprite = sprite.resize(size, NEAREST)
    board.paste(sprite, position, sprite)


def repeat_face(sprite):
    width, height = sprite.size
    pattern = Image.new("RGBA", (3 * width, 3 * height))
    for row in range(3):
        for column in range(3):
            pattern.paste(sprite, (width * column, height * row))
    return pattern


def contact_sheet(jar, models, states, icons, tiles, leaves):
    backdrop, card, display = "#222a27", "#2e3832", "#525d51"
    ink, muted, line = "#f2e6d0", "#bac4ad", "#4a594d"
    sheet = Image.new("RGB", (1464, 718), backdrop)
    draw = ImageDraw.Draw(sheet)
    title, label, small = (ImageFont.load_default(size=size) for size in (28, 17, 13))
    draw.text((24, 18), "R3 / Farm doors & paper windows", font=title, fill=ink)
    draw.text((25, 53), "Beatjap  /  Minecraft 26.3", font=small, fill=muted)

    for index, spec in enumerate((*WINDOWS, *DOORS)):
        is_door = index >= len(WINDOWS)
        x, y = 24 + (index % 4) * 358, 85 + 250 * is_door
        stop = 322 if is_door else 230
        draw.rectangle((x, y, x + 341, y + stop), fill=card, outline=line)
        draw.text((x + 14, y + 14), spec.en, font=label, fill=ink)
        for dx, name in ((14, "3 x 3"), (121, "45°"), (263, "Item")):
            draw.text((x + dx, y + 48), name, font=small, fill=muted)
        sprite = leaves[spec.name] if is_door else tiles[spec.name]
        face_h = sprite.height * 6
        flat_y = y + 70 + (40 if not is_door else 0)
        draw.rectangle((x + 14, flat_y, x + 109, flat_y + face_h - 1), fill=display)
        paste_sprite(sheet, repeat_face(sprite), (x + 14, flat_y), (96, face_h))
        stage = Stage(jar, models, states, tiles)
        stage.tiles = {**tiles, "stage": Image.new("RGBA", (16, 16), "#6e7160")}
        stage.box(0, -0.1, 0, 1, 0.1, 1, "stage")
        if is_door:
            stage.door(spec.name, 0, 0, 0)
        else:
            stage.pane(spec.name, 0, 0, 0)
        angled_h = 192 if is_door else 138
        sheet.paste(render(stage, (131, angled_h), card), (x + 119, y + 69))
        icon_y = y + (136 if is_door else 113)
        draw.rectangle((x + 263, icon_y, x + 326, icon_y + 63), fill=display, outline=line)
        paste_sprite(sheet, icons[spec.name][1], (x + 263, icon_y), (64, 64))

    x, y = 1098, 335
    draw.rectangle((x, y, x + 341, y + 322), fill=card, outline=line)
    draw.text((x + 14, y + 14), "Main hall doors", font=label, fill=ink)
    for dx, opened, caption in ((12, False, "Closed pair"), (178, True, "Open pair")):
        draw.text((x + dx + 2, y + 48), caption, font=small, fill=muted)
        stage = Stage(jar, models, states, {**tiles, "stage": Image.new("RGBA", (16, 16), "#6e7160")})
        for bx, hinge in ((0, "right"), (1, "left")):
            stage.box(bx, -0.1, 0, 1, 0.1, 1, "stage")
            stage.door(DOORS[0].name, bx, 0, 0, hinge, opened)
        sheet.paste(render(stage, (151, 146), card, yaw=34), (x + dx, y + 69))
    draw.text((x + 14, y + 226), "Vanilla reference", font=small, fill=muted)
    for dx, path, label_text in ((14, "item/spruce_door", "Spruce door"),
                                 (128, "block/glass", "Glass pane"), (243, "block/spruce_planks", "Spruce planks")):
        draw.rectangle((x + dx, y + 246, x + dx + 47, y + 293), fill=display)
        paste_sprite(sheet, vanilla_image(jar, path), (x + dx, y + 246), (48, 48))
        draw.text((x + dx, y + 299), label_text, font=small, fill=muted)
    sheet.save(PREVIEW / "gap_r3.png")


def scene_preview(jar, models, states, tiles):
    background, ink = "#dfe2d3", "#333c31"
    sheet = Image.new("RGB", (1464, 820), background)
    stage = wall_scene(jar, models, states, tiles)
    sheet.paste(render(stage, (1396, 713), background, yaw=25, pitch=25), (34, 90))
    draw = ImageDraw.Draw(sheet)
    draw.text((44, 24), "A farm courtyard", fill=ink, font=ImageFont.load_default(size=32))
    draw.text((45, 65), "Paper windows, main hall doors, roughwood wicket and courtyard gate",
              fill=ink, font=ImageFont.load_default(size=16))
    sheet.save(PREVIEW / "gap_r3_scene.png")


def main(client_jar):
    with ZipFile(client_jar) as jar:
        models, states, icons, tiles, leaves = make_assets(jar)
        write_assets(models, states, icons, tiles)
        PREVIEW.mkdir(exist_ok=True)
        contact_sheet(jar, models, states, icons, tiles, leaves)
        scene_preview(jar, models, states, tiles)


if __name__ == "__main__":
    gradle_cache = Path(os.environ.get("GRADLE_USER_HOME", Path.home() / ".gradle")) / "caches"
    default_jar = gradle_cache / "neoformruntime/artifacts/minecraft_26.3_client.jar"
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=default_jar, help="Minecraft 26.3 client jar")
    main(parser.parse_args().client_jar)
