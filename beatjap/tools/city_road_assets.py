"""Generate the Beatjap C3 city-road resources and two previews from Minecraft 26.3."""

import json
import math
import random
from argparse import ArgumentParser
from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parent
ASSETS = MOD / "src/main/resources/assets/beatjap"
CLIENT = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
PREFIX = "city_road_"
FACING = ("north", "east", "south", "west")
SIZE = 16
NEAREST = Image.Resampling.NEAREST

# Reuse the fortification generator's face orientation and depth-buffer rasterizer.
FORTIFICATION = run_path(str(MOD / "tools/fortification_assets.py"))
face_vertices = FORTIFICATION["face_vertices"]
paint_face = FORTIFICATION["paint_face"]
rotate = FORTIFICATION["rotate"]
put_json = FORTIFICATION["put_json"]


@dataclass
class BlockSpec:
    name: str
    zh: str
    en: str
    models: dict
    variants: dict
    tops: dict
    default: str = ""


def clusters(seed, palette, counts):
    """Lay small, wrapped pixel clusters over a solid midtone."""
    tile = Image.new("RGBA", (SIZE, SIZE), palette[0])
    rng = random.Random(seed)
    stamps = (
        ((0, 0),), ((0, 0), (1, 0)), ((0, 0), (0, 1)),
        ((0, 0), (1, 0), (2, 0)), ((0, 0), (1, 0), (0, 1)),
        ((0, 0), (-1, 0), (0, 1), (-1, 1)),
    )
    draw = ImageDraw.Draw(tile)
    for color, count in zip(palette[1:], counts):
        for _ in range(count):
            x, y = rng.randrange(SIZE), rng.randrange(SIZE)
            points = [((x + u) % SIZE, (y + v) % SIZE) for u, v in rng.choice(stamps)]
            draw.point(points, fill=color)
    return tile


def patched_asphalt(asphalt, index, polygon):
    # Every repair meets the original surface around the tile perimeter.
    edge = Image.new("1", (SIZE, SIZE))
    ImageDraw.Draw(edge).polygon(polygon, fill=1)
    interior = edge.copy()
    ImageDraw.Draw(interior).polygon([(x, y + 1) for x, y in polygon], fill=0)
    fill = clusters(718 + index, ("#3c3f40", "#383c3f", "#414445", "#464949"), (12, 18, 5))
    tile = asphalt.copy()
    tile.paste(fill, mask=edge)
    tile.paste("#35393a", (0, 0, SIZE, SIZE), interior)
    return tile


def pavement(seed, palette, stagger):
    tile = Image.new("RGBA", (SIZE, SIZE))
    rng = random.Random(seed)
    for row in range(2):
        for column in range(2):
            joint, body, light, shade = palette[(2 * row + column) % len(palette)]
            stone = Image.new("RGBA", (8, 8), joint)
            draw = ImageDraw.Draw(stone)
            draw.rectangle((1, 1, 7, 7), fill=body)
            draw.line((1, 2, 1, rng.randrange(4, 7)), fill=light)
            draw.line((2, 1, rng.randrange(5, 8), 1), fill=light)
            draw.line((2, 7, 7, 7, 7, rng.randrange(3, 5)), fill=shade)
            x, y = rng.randrange(2, 5), rng.randrange(3, 6)
            draw.line((x, y, x + rng.randrange(1, 3), y), fill=shade)
            if stagger:
                draw.point((7, 1), fill=joint)
                draw.point((1, 7), fill=shade)
                draw.point((x + 2, y - 1), fill=light)
            else:
                draw.point((x, y - 1), fill=light)
            x0 = column * 8 - row * stagger
            # Copy the overhanging part of the offset row to the opposite edge.
            tile.paste(stone, (x0, row * 8))
            if x0 < 0:
                tile.paste(stone, (x0 + SIZE, row * 8))
    return tile


def road_edge(grain, band):
    edge = grain.copy()
    draw = ImageDraw.Draw(edge)
    for row, color in enumerate(band):
        draw.line((0, row, 15, row), fill=color)
    for x, y, length in ((0, 2, 3), (6, 1, 2), (10, 2, 4), (14, 1, 2)):
        draw.line((x, y, x + length - 1, y), fill=band[y + 1])
    return edge


def top_with(surface, marking, turns):
    tile = surface.copy()
    tile.alpha_composite(marking.rotate(-90 * turns))
    return tile


def drain_marking():
    tile = Image.new("RGBA", (SIZE, SIZE))
    draw = ImageDraw.Draw(tile)
    draw.rectangle((2, 2, 13, 13), fill="#363635")
    draw.rectangle((3, 3, 12, 12), fill="#6b6d69")
    draw.line((3, 12, 12, 12, 12, 3), fill="#484742")
    draw.rectangle((4, 4, 11, 11), fill="#50514d")
    for y in (4, 6, 8, 10):
        draw.line((5, y, 10, y), fill="#252828")
        draw.line((5, y + 1, 9, y + 1), fill="#686a65")
    draw.point(((3, 3), (11, 3), (3, 11), (11, 11)), fill="#838078")
    draw.line((4, 3, 7, 3), fill="#777974")
    return tile


def rail_marking(curved=False):
    tile = Image.new("RGBA", (SIZE, SIZE))
    draw = ImageDraw.Draw(tile)
    for y in range(SIZE):
        for x in range(SIZE):
            # The default curve connects south to east, as in the vanilla rail model.
            # Opposing rail grooves face the track centre in both configurations.
            distance = math.hypot(15.5 - x, 15.5 - y) if curved else 15.5 - x
            shoulder = distance - 11.5 if distance > 8 else 4.5 - distance
            if abs(shoulder) >= 1.5:
                continue
            if shoulder < -0.5:
                color = "#2f3435"
            elif shoulder < 0.5:
                color = "#949b99"
            else:
                color = "#67665d"
                if 1 < x < 14 and 1 < y < 14 and (x + 2 * y) % 7 == 0:
                    color = "#756b5e"
            draw.point((x, y), fill=color)
    return tile


def cube(top, side):
    return {
        "parent": "minecraft:block/cube_bottom_top",
        "textures": {face: "beatjap:block/" + name
                     for face, name in (("top", top), ("side", side), ("bottom", side))},
    }


def model_state(name, **rotation):
    return {"model": "beatjap:block/" + name, **rotation}


def simple_block(key, zh, en, side):
    name = PREFIX + key
    return BlockSpec(name, zh, en, {name: cube(name, side)}, {"": model_state(name)}, {name: name})


def directional_surface(key, zh, en, side, surface, marking, directions, tiles):
    name = PREFIX + key
    models, variants, tops = {}, {}, {}
    for index, (state, suffix) in enumerate(directions):
        entry = name if index == 0 else name + "_" + suffix
        tiles[entry] = top_with(surface, marking, index)
        models[entry] = cube(entry, side)
        variants[state] = model_state(entry)
        tops[entry] = entry
    return BlockSpec(name, zh, en, models, variants, tops, directions[0][0])


def curb_model(pavers, curb, side):
    # The low freestanding granite trim sits on the sidewalk's street-facing edge.
    # Paint the exposed sidewalk only, so the two top surfaces never intersect.
    base = {
        "from": [0, 0, 0], "to": [16, 16, 16],
        "faces": {face: {"texture": "#side", "cullface": face}
                  for face in ("north", "east", "south", "west", "down")},
    }
    walk = {
        "from": [0, 16, 4], "to": [16, 16, 16],
        "faces": {"up": {"uv": [0, 4, 16, 16], "texture": "#walk", "cullface": "up"}},
    }
    edging = {
        "from": [0, 16, 0], "to": [16, 17.25, 4],
        "faces": {
            "up": {"uv": [0, 0, 16, 4], "texture": "#top"},
            "north": {"uv": [0, 0, 16, 2], "texture": "#edge"},
            "south": {"uv": [0, 0, 16, 2], "texture": "#edge"},
            "west": {"uv": [0, 0, 4, 2], "texture": "#edge"},
            "east": {"uv": [0, 0, 4, 2], "texture": "#edge"},
        },
    }
    return {
        "parent": "minecraft:block/block",
        "textures": {"particle": "#top", "top": "beatjap:block/" + curb,
                     "edge": "beatjap:block/" + curb + "_edge",
                     "walk": "beatjap:block/" + pavers, "side": "beatjap:block/" + side},
        "elements": [base, walk, edging],
    }


def assets():
    asphalt, patched, setts, pavers, curb = (
        PREFIX + key for key in ("asphalt", "patched_asphalt", "granite_setts",
                                 "concrete_pavers", "granite_curb")
    )
    asphalt_edge, sett_edge, concrete_edge = asphalt + "_side", setts + "_side", pavers + "_side"
    tiles = {
        asphalt: clusters(751, ("#484b4c", "#454849", "#4c4f4f", "#515352", "#404546"), (33, 32, 6, 5)),
        setts: pavement(742, (
            ("#5d5d59", "#787570", "#88847e", "#6e6b65"),
            ("#5d5d59", "#7c7470", "#8c8280", "#706866"),
            ("#5d5d59", "#726f67", "#827d72", "#69665f"),
            ("#5d5d59", "#787a77", "#878982", "#6b6e6a"),
        ), stagger=4),
        pavers: pavement(743, (
            ("#8d8c84", "#a8a79e", "#b4b2a8", "#9d9b92"),
            ("#8d8c84", "#a6a59d", "#b1afa5", "#9c9a91"),
        ), stagger=0),
        asphalt_edge: road_edge(
            clusters(744, ("#595852", "#53534e", "#616058", "#66645a"), (24, 31, 7)),
            ("#4b4e4d", "#484b4c", "#414648", "#4d4e48"),
        ),
        sett_edge: road_edge(
            clusters(745, ("#67655e", "#615f59", "#706c63", "#777165"), (25, 32, 7)),
            ("#827e75", "#75716b", "#6c6961", "#55534f"),
        ),
        concrete_edge: road_edge(
            clusters(746, ("#929087", "#8d8b84", "#99978c", "#a19d91"), (23, 31, 7)),
            ("#adaba0", "#a5a498", "#9a988e", "#85847b"),
        ),
        curb: clusters(747, ("#a3a198", "#aead9f", "#9a9890", "#b4b0a6"), (22, 26, 8)),
        curb + "_edge": clusters(748, ("#82817b", "#8c8980", "#7a7972", "#95928a"), (22, 29, 6)),
    }
    draw = ImageDraw.Draw(tiles[curb])
    draw.line((0, 0, 15, 0), fill="#bebbb0")
    draw.line((0, 3, 15, 3), fill="#88877e")
    draw.line((0, 0, 3, 0), fill="#b5b2a7")
    draw.line((10, 0, 12, 0), fill="#b5b2a7")
    draw = ImageDraw.Draw(tiles[curb + "_edge"])
    draw.line((0, 1, 15, 1), fill="#77776e")

    repairs = (
        ((2, 4), (4, 3), (10, 3), (11, 5), (13, 5), (13, 9), (10, 10), (10, 12), (4, 12), (2, 10)),
        ((4, 2), (10, 2), (10, 4), (12, 4), (12, 8), (10, 8), (9, 10), (5, 10), (5, 8), (3, 7)),
        ((2, 7), (4, 7), (4, 5), (10, 5), (10, 7), (13, 8), (13, 11), (11, 13), (3, 13)),
        ((2, 3), (7, 3), (7, 5), (10, 5), (10, 7), (13, 8), (13, 11), (7, 11), (5, 9), (3, 9)),
    )
    patch_tops = (patched, patched + "_b", patched + "_c", patched + "_d")
    for index, (name, polygon) in enumerate(zip(patch_tops, repairs)):
        tiles[name] = patched_asphalt(tiles[asphalt], index, polygon)
    patch_spec = BlockSpec(
        patched, "柏油路（旧补丁）", "Patched Asphalt Road",
        {name: cube(name, asphalt_edge) for name in patch_tops},
        {"": [model_state(name) for name in patch_tops]}, {name: name for name in patch_tops},
    )
    curb_top = tiles[pavers].copy()
    curb_top.paste(tiles[curb].crop((0, 0, SIZE, 4)), (0, 0))
    tiles["@curb_top"] = curb_top  # Preview only; the model uses its two material tiles.
    curb_spec = BlockSpec(
        curb, "花岗岩路缘石", "Granite Curb",
        {curb: curb_model(pavers, curb, concrete_edge)},
        {f"facing={face}": model_state(curb, **({"y": i * 90} if i else {}))
         for i, face in enumerate(FACING)},
        {curb: "@curb_top"}, "facing=north",
    )
    axis = (("axis=z", "z"), ("axis=x", "x"))
    corners = (("facing=south", "se"), ("facing=west", "sw"),
               ("facing=north", "nw"), ("facing=east", "ne"))
    straight = rail_marking()
    specs = (
        simple_block("asphalt", "柏油路（新）", "Asphalt Road", asphalt_edge),
        patch_spec,
        simple_block("granite_setts", "弹格路", "Granite Sett Road", sett_edge),
        simple_block("concrete_pavers", "水泥人行道方砖", "Concrete Sidewalk Pavers", concrete_edge),
        curb_spec,
        directional_surface("cast_iron_grate", "铸铁雨水篦子", "Cast-iron Drain Grate",
                            asphalt_edge, tiles[asphalt], drain_marking(), axis, tiles),
        directional_surface("asphalt_tram_straight", "电车轨道（嵌柏油直）", "Asphalt Tram Track",
                            asphalt_edge, tiles[asphalt], straight, axis, tiles),
        directional_surface("asphalt_tram_corner", "电车轨道（嵌柏油弯）", "Asphalt Tram Curve",
                            asphalt_edge, tiles[asphalt], rail_marking(curved=True), corners, tiles),
        directional_surface("granite_tram_straight", "电车轨道（嵌弹格直）", "Granite Sett Tram Track",
                            sett_edge, tiles[setts], straight, axis, tiles),
    )
    return tiles, specs


class Preview:
    def __init__(self, client, tiles, specs):
        self.client = client
        self.tiles = {"beatjap:block/" + name: tile for name, tile in tiles.items()}
        self.models = {"beatjap:block/" + name: model
                       for spec in specs for name, model in spec.models.items()}

    @lru_cache(maxsize=None)
    def texture(self, ref):
        if ref in self.tiles:
            return self.tiles[ref]
        path = ref.removeprefix("minecraft:")
        return self.image_from_client("textures/" + path + ".png").crop((0, 0, SIZE, SIZE))

    def image_from_client(self, path):
        return Image.open(BytesIO(self.client.read("assets/minecraft/" + path))).convert("RGBA")

    @lru_cache(maxsize=None)
    def model(self, ref):
        data = self.models.get(ref)
        if data is None:
            path = ref.removeprefix("minecraft:")
            data = json.loads(self.client.read(f"assets/minecraft/models/{path}.json"))
        textures, elements = {}, []
        if "parent" in data:
            textures, elements = self.model(data["parent"])
        return textures | data.get("textures", {}), data.get("elements", elements)

    @lru_cache(maxsize=None)
    def surfaces(self, ref):
        textures, elements = self.model(ref)
        developed = []
        for part in elements:
            for face, surface in part["faces"].items():
                points = face_vertices(part)[face]
                if "rotation" in part:
                    points = tuple(rotate(point, part["rotation"]) for point in points)
                texture = surface["texture"]
                while isinstance(texture, str) and texture.startswith("#"):
                    texture = textures[texture[1:]]
                if isinstance(texture, dict):
                    texture = texture["sprite"]
                developed.append((face, points, self.texture(texture),
                                  surface.get("uv", (0, 0, SIZE, SIZE))))
        return developed

    def render(self, size, origin, scale, placements, extras=(), elevation=38, vertical_scale=1):
        view = Image.new("RGBA", size)
        depths = [[-math.inf] * view.width for _ in range(view.height)]
        height = math.radians(elevation)
        sine, cosine = math.sin(height), math.cos(height)

        def project(point):
            x, y, z = point
            y *= vertical_scale
            depth = (x + z) / math.sqrt(2)
            return (origin[0] + scale * (x - z) / math.sqrt(2),
                    origin[1] + scale * (sine * depth - cosine * y),
                    cosine * depth + sine * y)

        light = {"up": 1, "down": 0.62, "east": 0.80, "west": 0.80, "north": 0.91, "south": 0.91}
        for instance, x, y, z in placements:
            angle = instance.get("y", 0)
            yaw = {"axis": "y", "angle": -angle, "origin": (8, 8, 8)}
            for face, points, tile, uv in self.surfaces(instance["model"]):
                if angle:
                    points = tuple(rotate(point, yaw) for point in points)
                    if face in FACING:
                        face = FACING[(FACING.index(face) + angle // 90) % 4]
                projected = [project((px + x, py + y, pz + z)) for px, py, pz in points]
                paint_face(view, depths, projected, tile, uv, light[face])
        for face, points, tile in extras:
            paint_face(view, depths, list(map(project, points)), tile, (0, 0, SIZE, SIZE), light[face])
        return view

    def block(self, instance, size, scale, elevation=38):
        return self.render((size, size), (size / 2, size / 2 + 2), scale,
                           [(instance, -8, -8, -8)], elevation=elevation)


def state(spec, key=None, index=0):
    entry = spec.variants[spec.default if key is None else key]
    return entry[index % len(entry)] if isinstance(entry, list) else entry


def top_tile(preview, spec, instance):
    name = instance["model"].rsplit("/", 1)[1]
    return preview.tiles["beatjap:block/" + spec.tops[name]].rotate(-instance.get("y", 0))


def stamp_panel(preview, spec):
    mosaic = Image.new("RGBA", (3 * SIZE, 3 * SIZE))
    samples = (0, 2, 1, 3, 1, 0, 2, 0, 3)
    for i, sample in enumerate(samples):
        mosaic.paste(top_tile(preview, spec, state(spec, index=sample)), (i % 3 * SIZE, i // 3 * SIZE))
    return mosaic


def inventory_icon(preview, spec):
    # Compress the vertical axis in the icon so the road surface has room to read.
    key = "facing=south" if spec.name == PREFIX + "granite_curb" else None
    model = state(spec, key)
    image = preview.render((16, 16), (8, 8), 0.61,
                           [(model, -8, -8, -8)], elevation=53, vertical_scale=0.63)
    return image


def contact_sheet(preview, specs, icons):
    sheet = Image.new("RGB", (1256, 1018), "#202723")
    draw = ImageDraw.Draw(sheet)
    text, secondary, border = "#f2ede1", "#b5bcb0", "#515a50"
    title = ImageFont.load_default(size=29)
    medium = ImageFont.load_default(size=17)
    small = ImageFont.load_default(size=13)
    draw.text((22, 13), "Beatjap / C3 City Roads", fill=text, font=title)
    draw.text((23, 50), "3 x 3 paving  /  45° block views  /  16 px inventory sprites",
              fill=secondary, font=small)

    for i, (spec, icon) in enumerate(zip(specs, icons)):
        x, y = 22 + i % 3 * 410, 80 + i // 3 * 307
        draw.rectangle((x, y, x + 390, y + 290), fill="#2b332d", outline=border)
        draw.text((x + 14, y + 11), spec.en, fill=text, font=medium)
        mosaic = stamp_panel(preview, spec).resize((144, 144), NEAREST)
        sheet.paste(mosaic, (x + 14, y + 42))
        sprite = preview.block(state(spec), 131, 4.90)
        sheet.paste(sprite, (x + 167, y + 46), sprite)
        draw.rectangle((x + 306, y + 78, x + 374, y + 146), fill="#474d43", outline=border)
        enlarged = icon.resize((64, 64), NEAREST)
        sheet.paste(enlarged, (x + 309, y + 81), enlarged)
        for dx, label in ((14, "3 x 3 TOP"), (182, "45° BLOCK"), (307, "INVENTORY")):
            draw.text((x + dx, y + 194), label, fill=secondary, font=small)
        if len(spec.variants) > 1:
            draw.line((x + 14, y + 220, x + 376, y + 220), fill=border)
            for j, key in enumerate(spec.variants):
                dx = x + 14 + j * 88
                sprite = preview.block(state(spec, key), 47, 1.83)
                sheet.paste(sprite, (dx, y + 228), sprite)
                label = key.split("=")[1]
                if spec.name.endswith("asphalt_tram_corner"):
                    label = ("SE", "SW", "NW", "NE")[j]
                draw.text((dx + 46, y + 241), label.upper(), fill=secondary, font=small)
    return sheet


def steve(preview, position):
    skin = preview.image_from_client("textures/entity/player/wide/steve.png")
    # Standard wide-player base-layer UV nets. The six parts reach 32 model pixels.
    boxes = (
        ((-4, 24, -4), (8, 8, 8), (0, 0)),
        ((-4, 12, -2), (8, 12, 4), (16, 16)),
        ((-8, 12, -2), (4, 12, 4), (40, 16)),
        ((4, 12, -2), (4, 12, 4), (32, 48)),
        ((-4, 0, -2), (4, 12, 4), (0, 16)),
        ((0, 0, -2), (4, 12, 4), (16, 48)),
    )
    surfaces = []
    for start, (width, height, depth), (u, v) in boxes:
        end = tuple(a + b for a, b in zip(start, (width, height, depth)))
        uv = {
            "up": (u + depth, v, width, depth),
            "down": (u + depth + width, v, width, depth),
            "west": (u + depth + width, v + depth, depth, height),
            "east": (u, v + depth, depth, height),
            "south": (u + depth, v + depth, width, height),
            "north": (u + 2 * depth + width, v + depth, width, height),
        }
        for face, points in face_vertices({"from": start, "to": end}).items():
            x, y, w, h = uv[face]
            tile = skin.crop((x, y, x + w, y + h)).resize((SIZE, SIZE), NEAREST)
            placed = [tuple(a + b for a, b in zip(point, position)) for point in points]
            surfaces.append((face, placed, tile))
    return surfaces


def street_scene(preview, specs):
    sheet = Image.new("RGB", (1240, 980), "#252d28")
    draw = ImageDraw.Draw(sheet)
    draw.rectangle((21, 75, 1218, 929), fill="#364139", outline="#5b6558")
    draw.text((24, 15), "Street corner / Beatjap C3", font=ImageFont.load_default(size=31), fill="#f2ede1")
    draw.text((25, 948), "Vanilla reference  /  Brick, stone brick, dark oak, glass and Steve",
              font=ImageFont.load_default(size=16), fill="#b5bcb0")
    placements = []
    road = {spec.name.removeprefix(PREFIX): spec for spec in specs}

    def add(instance, x, y, z):
        placements.append((instance, x * SIZE, y * SIZE, z * SIZE))

    def vanilla(name, x, y, z, yaw=0):
        add({"model": "minecraft:block/" + name, "y": yaw}, x, y, z)

    for z in range(6):
        for x in range(10):
            if z < 2:
                name, key = "concrete_pavers", None
            elif z == 2:
                name, key = "granite_curb", "facing=south"
            elif z == 3 and x == 2:
                name, key = "cast_iron_grate", "axis=x"
            elif z == 4 and x < 7:
                name, key = "asphalt_tram_straight", "axis=x"
            elif z == 4 and x == 7:
                name, key = "asphalt_tram_corner", "facing=west"
            elif z == 5 and x == 7:
                name, key = "granite_tram_straight", "axis=z"
            elif x >= 8 or (z == 5 and x == 6):
                name, key = "granite_setts", None
            elif (x, z) in ((0, 3), (3, 5), (4, 5), (6, 3)):
                name, key = "patched_asphalt", None
            else:
                name, key = "asphalt", None
            add(state(road[name], key, index=(x + 3 * z) % 4), x, 0, z)

    for x in range(9):
        for y in range(1, 5):
            if x in (0, 4, 8):
                vanilla("stone_bricks", x, y, 0)
            elif y in (1, 2) and x in (1, 5):
                half = "bottom" if y == 1 else "top"
                vanilla(f"dark_oak_door_{half}_left", x, y, 0, yaw=90)
            elif y == 2 and x in (2, 3, 6, 7):
                vanilla("glass", x, y, 0)
                vanilla("dark_oak_planks", x, y, -0.4)
            elif y == 1:
                vanilla("polished_andesite", x, y, 0)
            else:
                vanilla("bricks", x, y, 0)
        vanilla("stone_brick_slab", x, 5, 0)
        if x in (1, 2, 3):
            vanilla("spruce_slab", x, 3.15, 0.86)
    for y in range(1, 5):
        vanilla("bricks", 8, y, -1)
    vanilla("stone_brick_slab", 8, 5, -1)
    vanilla("lantern", 4, 1, 1.05)
    player = steve(preview, (5.62 * SIZE, SIZE, 1.70 * SIZE))
    art = preview.render(sheet.size, (515, 440), 4.65, placements, player, elevation=34)
    sheet.paste(art, (0, 0), art)
    return sheet


def main(client_path):
    tiles, specs = assets()
    with ZipFile(client_path) as client:
        preview = Preview(client, tiles, specs)
        icons = [inventory_icon(preview, spec) for spec in specs]
        sheet = contact_sheet(preview, specs, icons)
        scene = street_scene(preview, specs)

    for name, tile in tiles.items():
        if not name.startswith("@"):
            path = ASSETS / "textures/block" / (name + ".png")
            path.parent.mkdir(parents=True, exist_ok=True)
            tile.save(path)

    icon_dir = ASSETS / "textures/item"
    icon_dir.mkdir(parents=True, exist_ok=True)
    for spec, icon in zip(specs, icons):
        for name, model in spec.models.items():
            put_json(ASSETS / "models/block" / (name + ".json"), model)
        put_json(ASSETS / "blockstates" / (spec.name + ".json"), {"variants": spec.variants})
        put_json(ASSETS / "items" / (spec.name + ".json"),
                 {"model": {"type": "minecraft:model", "model": "beatjap:item/" + spec.name}})
        put_json(ASSETS / "models/item" / (spec.name + ".json"), {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": "beatjap:item/" + spec.name},
        })
        icon.save(icon_dir / (spec.name + ".png"))

    lang_path = ROOT / "_lang_fragment.json"
    lang = json.loads(lang_path.read_text(encoding="utf-8")) if lang_path.exists() else {}
    for language, attribute in (("zh_cn", "zh"), ("en_us", "en")):
        lang.setdefault(language, {}).update({
            "block.beatjap." + spec.name: getattr(spec, attribute) for spec in specs
        })
    put_json(lang_path, lang)
    previews = ROOT / "_preview"
    previews.mkdir(exist_ok=True)
    sheet.save(previews / "gap_c3.png")
    scene.save(previews / "gap_c3_scene.png")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT,
                        help="Path to the Minecraft 26.3 client JAR for the preview references.")
    main(parser.parse_args().client_jar)
