"""Generate the two 26.3 repair shops and a contact sheet from vanilla client assets."""

import argparse
from functools import cache
from io import BytesIO
import json
from math import ceil, cos, floor, radians, sin, sqrt
from pathlib import Path
from random import Random
import sys
from zipfile import ZipFile

from PIL import Image, ImageDraw

# Isolated Python does not put the script directory on sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from humor_v3_structures import Structure, preview_font
from generate_templates import county_walls, rural_plaza
from structure_nbt import NbtList


MODULE = Path(__file__).resolve().parents[1]
OUTPUT = MODULE / "src/main/resources/datapacks/arsenal/data/beatjap_world/structure"
PREVIEW = MODULE.parent / "_preview/gi-a6-arsenal-structures.png"
CLIENT_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
SEED = 5023
SIGN_TEXT = "修械所"
DIRECTIONS = ("north", "east", "south", "west")
COUNTY_STATIONS = (
    ((2, 1, 2), "steel_furnace", "east"),
    ((8, 1, 2), "machine_lathe", "west"),
    ((2, 1, 5), "ammo_press", "east"),
    ((8, 1, 5), "workshop", "west"),
)
VILLAGE_STATIONS = (
    ((2, 1, 2), "machine_lathe", "south"),
    ((4, 1, 2), "workshop", "south"),
)
STATIONS = {
    "steel_furnace": ("blast_furnace", {"lit": "false"}, {"lit": "false"}),
    "machine_lathe": ("stonecutter", {"active": "false"}, {}),
    "ammo_press": ("grindstone", {"pressed": "false"}, {"face": "floor"}),
    "workshop": ("crafting_table", {}, {}),
}


def door(building, x, z):
    for y, half in ((1, "lower"), (2, "upper")):
        building.put(x, y, z, "spruce_door", facing="south", half=half,
                     hinge="left", open="false", powered="false")


def lattice(building, x, y, z, wood, *connections):
    building.put(x, y, z, wood + "_fence", waterlogged="false", **{
        direction: str(direction in connections).lower() for direction in DIRECTIONS
    })


def gable_roof(building, stair, eave, ridge, courses, ridge_z, ridge_y):
    """Each course gives the rear z, its height and whether it rises as a stair."""
    width, _, depth = building.size
    for x in range(width):
        for z, y, sloped in courses:
            for zz, facing in ((z, "south"), (depth - 1 - z, "north")):
                if sloped:
                    building.stair(x, y, zz, stair, facing)
                else:
                    building.put(x, y, zz, eave, type="bottom", waterlogged="false")
        building.put(x, ridge_y, ridge_z, ridge, type="bottom", waterlogged="false")


def fit_out(building, stations, placeholders):
    for pos, machine, facing in stations:
        substitute, machine_state, substitute_state = STATIONS[machine]
        block_id = "minecraft:" + substitute if placeholders else "beatjapgun:" + machine
        state = dict(substitute_state if placeholders else machine_state)
        if machine != "workshop":
            state["facing"] = facing
        building.block(pos, block_id, properties=state)


def county_sign(building):
    # Vanilla 26.3 sign lines are text-component compounds, as in igloo/bottom.
    lines = NbtList(dict, tuple({"text": line} for line in ("", SIGN_TEXT, "", "")))
    building.put(5, 3, 8, "spruce_wall_sign", facing="south", waterlogged="false", nbt={
        "id": "minecraft:sign",
        "front_text": {"messages": lines, "filtered_messages": lines, "color": "black"},
    })


def arsenal_workers(building, *positions):
    for pos in positions:
        building.entity(pos, {
            "id": "minecraft:villager",
            "VillagerData": {"type": "minecraft:plains", "profession": "beatjapgun:arsenal_worker", "level": 1},
            "Xp": 1,  # Keep the novice profession while the villager claims a machine.
        })


def arsenal_county(placeholders):
    building = Structure((11, 8, 9))
    rng = Random(SEED)
    for z in range(1, 8):
        for x in range(1, 10):
            stone = "stone_bricks" if x in (1, 9) or z in (1, 7) else "smooth_stone"
            if stone == "smooth_stone" and rng.randrange(6) == 0:
                stone = "polished_andesite"
            building.put(x, 0, z, stone)
    building.box((4, 0, 8), (6, 0, 8), "stone_bricks")
    building.put(5, 0, 7, "polished_andesite")
    building.shell((1, 1, 1), (9, 3, 7), "tuff_bricks")
    for x in (1, 9):
        for z in (1, 7):
            building.put(x, 1, z, "stone_bricks")
            building.box((x, 2, z), (x, 3, z), "stripped_spruce_log", axis="y")
        for z in (3, 4):
            building.pane(x, 2, z, "north", "south")
    building.box((2, 3, 7), (8, 3, 7), "stripped_spruce_log", axis="x")
    for x in (2, 3, 7, 8):
        building.pane(x, 2, 7, "west", "east")
    for x in (3, 5, 7):
        building.pane(x, 2, 1, "west", "east")
    door(building, 5, 7)
    county_sign(building)

    # The eaves rise half a block per course. The ridge timber supports the pendant.
    building.box((1, 4, 1), (9, 5, 7), "air")
    gable_roof(building, "deepslate_tile_stairs", "deepslate_tile_slab", "polished_deepslate_slab",
               ((0, 4, False), (1, 4, True), (2, 5, False), (3, 5, True)), 4, 6)
    for x in (1, 9):
        building.box((x, 4, 2), (x, 4, 6), "tuff_bricks")
        lattice(building, x, 4, 4, "dark_oak", "north", "south")
        building.put(x, 5, 4, "tuff_bricks")
    building.box((2, 5, 4), (8, 5, 4), "stripped_spruce_log", axis="x")
    building.put(5, 4, 4, "lantern", hanging="true", waterlogged="false")
    building.box((2, 3, 2), (2, 6, 2), "tuff_bricks")
    building.put(2, 7, 2, "deepslate_brick_slab", type="bottom", waterlogged="false")

    fit_out(building, COUNTY_STATIONS, placeholders)
    for x, z in ((3, 2), (7, 2), (3, 5)):
        building.put(x, 1, z, "chest", facing="south", type="single", waterlogged="false",
                     nbt={"id": "minecraft:chest"})
    building.jigsaw((5, 1, 8), "south_up", name="beatjap_world:arsenal/county")
    if not placeholders:
        arsenal_workers(building, (4, 1, 2), (7, 1, 3))
    return building


def arsenal_village(placeholders):
    building = Structure((7, 6, 7))
    rng = Random(SEED)
    building.box((1, 0, 1), (5, 0, 5), "packed_mud")
    for x in range(1, 6):
        for z in range(1, 6):
            if (x in (1, 5) or z in (1, 5)) and rng.randrange(4) == 0:
                building.put(x, 0, z, "mud_bricks")
    building.put(3, 0, 5, "andesite")
    building.shell((1, 1, 1), (5, 2, 5), "packed_mud")
    building.shell((1, 1, 1), (5, 1, 5), "mud_bricks")
    for x in (1, 5):
        for z in (1, 5):
            building.put(x, 2, z, "stripped_spruce_log", axis="y")
    lattice(building, 4, 2, 5, "spruce", "west", "east")
    lattice(building, 3, 2, 1, "spruce", "west", "east")
    for x in (1, 5):
        lattice(building, x, 2, 3, "spruce", "north", "south")
    door(building, 3, 5)

    building.box((1, 3, 2), (5, 4, 4), "air")
    gable_roof(building, "spruce_stairs", "spruce_slab", "spruce_slab",
               ((0, 3, False), (1, 3, True), (2, 4, True)), 3, 5)
    for x in (1, 5):
        building.box((x, 3, 2), (x, 3, 4), "packed_mud")
        building.put(x, 4, 3, "stripped_spruce_log", axis="x")
    building.box((2, 4, 3), (4, 4, 3), "stripped_spruce_log", axis="x")
    building.put(3, 3, 3, "lantern", hanging="true", waterlogged="false")

    fit_out(building, VILLAGE_STATIONS, placeholders)
    building.put(3, 0, 6, "packed_mud")
    building.jigsaw((3, 1, 6), "south_up", name="beatjap_world:arsenal/village")
    if not placeholders:
        arsenal_workers(building, (3, 1, 3))
    return building


# Vanilla models and nearest-neighbor texture sampling keep the preview at block scale.
def asset_path(asset, kind):
    namespace, _, name = asset.rpartition(":")
    extension = ".png" if kind == "textures" else ".json"
    return f"assets/{namespace or 'minecraft'}/{kind}/{name}{extension}"


def matching_state(condition, props):
    return all(props.get(key) in value.split("|") for key, value in condition.items())


def rotate(point, axis, angle, origin):
    coordinates = list(point)
    first, second = {"x": (1, 2), "y": (0, 2), "z": (0, 1)}[axis]
    a, b = coordinates[first] - origin[first], coordinates[second] - origin[second]
    c, s = cos(radians(angle)), sin(radians(angle))
    coordinates[first] = origin[first] + a * c - b * s
    coordinates[second] = origin[second] + a * s + b * c
    return tuple(coordinates)


def face_geometry(low, high, face):
    x, y, z = low
    X, Y, Z = high
    # Vertices in texture order, starting at the top left.
    return {
        "up": (((x, Y, z), (X, Y, z), (X, Y, Z), (x, Y, Z)), (x, z, X, Z)),
        "down": (((x, y, Z), (X, y, Z), (X, y, z), (x, y, z)), (x, 16 - Z, X, 16 - z)),
        "north": (((X, Y, z), (x, Y, z), (x, y, z), (X, y, z)), (16 - X, 16 - Y, 16 - x, 16 - y)),
        "east": (((X, Y, Z), (X, Y, z), (X, y, z), (X, y, Z)), (16 - Z, 16 - Y, 16 - z, 16 - y)),
        "south": (((x, Y, Z), (X, Y, Z), (X, y, Z), (x, y, Z)), (x, 16 - Y, X, 16 - y)),
        "west": (((x, Y, z), (x, Y, Z), (x, y, Z), (x, y, z)), (z, 16 - Y, Z, 16 - y)),
    }[face]


def chest_model(facing):
    # A chest's baked block model has no geometry. Use its single-chest entity atlas.
    def element(low, high, top, front, side):
        faces = {
            face: {"texture": "#chest", "uv": [coord / 4 for coord in uv]}
            for face, uv in {"up": top, "north": front, "south": side, "east": side, "west": side}.items()
        }
        return {"from": low, "to": high, "faces": faces}

    return (
        {"y": DIRECTIONS.index(facing) * 90},
        {"chest": "entity/chest/normal"},
        (
            element((1, 0, 1), (15, 10, 15), (14, 19, 28, 33), (42, 33, 56, 43), (0, 33, 14, 43)),
            element((1, 10, 1), (15, 14, 15), (28, 0, 42, 14), (42, 14, 56, 18), (0, 14, 14, 18)),
            element((7, 7, 0), (9, 11, 1), (1, 0, 3, 1), (1, 1, 3, 5), (0, 1, 1, 5)),
        ),
    )


class VanillaPreview:
    """Resolve the vanilla block models used by these two templates."""

    def __init__(self, archive):
        self.archive = archive

    @cache
    def model(self, name):
        data = json.loads(self.archive.read(asset_path(name, "models")))
        parent = data.get("parent")
        textures, elements = self.model(parent) if parent else ({}, ())
        return textures | data.get("textures", {}), data.get("elements", elements)

    @cache
    def geometry(self, block, properties):
        state = dict(properties)
        if block == "minecraft:chest":
            models = (chest_model(state["facing"]),)
        else:
            data = json.loads(self.archive.read(asset_path(block, "blockstates")))
            if "variants" in data:
                variants = [variant for key, variant in data["variants"].items()
                            if not key or matching_state(dict(pair.split("=") for pair in key.split(",")), state)]
                if len(variants) != 1:
                    raise ValueError(f"Expected one model for {block} {state}")
            else:
                variants = [part["apply"] for part in data["multipart"]
                            if matching_state(part.get("when", {}), state)]
            variants = [variant[0] if isinstance(variant, list) else variant for variant in variants]
            models = [(variant, *self.model(variant["model"])) for variant in variants]

        faces = []
        for variant, textures, elements in models:
            for element in elements:
                for name, spec in element["faces"].items():
                    vertices, uv = face_geometry(element["from"], element["to"], name)
                    if "rotation" in element:
                        rotation = element["rotation"]
                        vertices = [rotate(v, rotation["axis"], rotation["angle"], rotation["origin"])
                                    for v in vertices]
                    for axis in ("x", "y"):
                        if axis in variant:
                            vertices = [rotate(v, axis, variant[axis], (8, 8, 8)) for v in vertices]
                    texture = spec["texture"]
                    while isinstance(texture, str) and texture.startswith("#"):
                        texture = textures[texture[1:]]
                    if isinstance(texture, dict):
                        texture = texture["sprite"]
                    if block == "minecraft:spruce_wall_sign" and name == "south":
                        texture = "lettered_sign"
                    u0, v0, u1, v1 = spec.get("uv", uv)
                    corners = ((u0, v0), (u1, v0), (u1, v1), (u0, v1))
                    count = (spec.get("rotation", 0) // 90) % 4
                    faces.append((
                        tuple(tuple(value / 16 for value in vertex) for vertex in vertices),
                        texture, corners[count:] + corners[:count],
                        u0, v0, u1, v1,
                    ))
        return faces

    @cache
    def texture(self, name, light):
        source = "block/spruce_sign" if name == "lettered_sign" else name
        tile = Image.open(BytesIO(self.archive.read(asset_path(source, "textures")))).convert("RGBA")
        if name == "lettered_sign":
            tile = tile.resize((128, 128), Image.Resampling.NEAREST)
            ImageDraw.Draw(tile).text((48, 29), SIGN_TEXT, anchor="mm",
                                      font=preview_font(22, bold=True), fill="#211912")
        elif tile.height > tile.width:
            tile = tile.crop((0, 0, tile.width, tile.width))
        ramp = [min(255, round(value * light / 100)) for value in range(256)]
        return tile.point(ramp * 3 + list(range(256)))

    def draw_face(self, image, polygon, texture, uv, region, light):
        a, b, c, d = polygon
        hx, hy = b[0] - a[0], b[1] - a[1]
        vx, vy = d[0] - a[0], d[1] - a[1]
        det = hx * vy - hy * vx
        if abs(det) < 0.001:
            return
        left, top = floor(min(p[0] for p in polygon)), floor(min(p[1] for p in polygon))
        right, bottom = ceil(max(p[0] for p in polygon)), ceil(max(p[1] for p in polygon))
        tile = self.texture(texture, light)
        u0, v0, u1, v1 = region
        factor = tile.width / 16
        cx, cy = round(min(u0, u1) * factor), round(min(v0, v1) * factor)
        tile = tile.crop((cx, cy, round(max(u0, u1) * factor), round(max(v0, v1) * factor)))
        if not tile.width or not tile.height:
            return
        matrix = []
        for i, start in enumerate((cx, cy)):
            along_h = (uv[1][i] - uv[0][i]) * factor
            along_v = (uv[3][i] - uv[0][i]) * factor
            dx = (along_h * vy - along_v * hy) / det
            dy = (along_v * hx - along_h * vx) / det
            matrix.extend((dx, dy, uv[0][i] * factor - start + dx * (left - a[0]) + dy * (top - a[1])))
        patch = tile.transform((right - left, bottom - top), Image.Transform.AFFINE, matrix)
        image.alpha_composite(patch, (left, top))

    def view(self, building, viewport, azimuth, elevation, scale, *, section=False, stations=()):
        width, height = viewport
        vx, vz = sin(radians(azimuth)), cos(radians(azimuth))
        tilt, rise = sin(radians(elevation)), cos(radians(elevation))
        oversample = 2
        factor = scale * oversample

        def project(point):
            x, y, z = point
            offset = x * vx + z * vz
            return x * vz - z * vx, offset * tilt - y * rise, offset * rise + y * tilt

        blocks = []
        for (x, y, z), ((block, properties), _) in building._blocks.items():
            if block == "minecraft:air":
                continue
            if section and (y >= 3 or (y > 0 and (x >= building.size[0] - 2 or z >= building.size[2] - 2))):
                continue
            block_depth = project((x + 0.5, y + 0.5, z + 0.5))[2]
            for vertices, texture, uv, *region in self.geometry(block, properties):
                points = [project((x + dx, y + dy, z + dz)) for dx, dy, dz in vertices]
                a, b, _, d = points
                area = (b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0])
                if area <= 0.00001:
                    continue
                normal_y = ((b[0] - a[0]) * (d[2] - a[2]) - (b[2] - a[2]) * (d[0] - a[0]))
                normal_y = (area * tilt + normal_y * rise) / sqrt(
                    area ** 2 + normal_y ** 2
                    + ((b[1] - a[1]) * (d[2] - a[2]) - (b[2] - a[2]) * (d[1] - a[1])) ** 2)
                light = 108 if normal_y > 0.5 else 93 if abs(b[0] - a[0]) >= abs(b[2] - a[2]) else 80
                depth = sum(p[2] for p in points) / 4
                blocks.append((block_depth, depth, points, texture, uv, region, light))

        pixels = [point for _, _, points, *_ in blocks for point in points]
        center_x = (min(p[0] for p in pixels) + max(p[0] for p in pixels)) / 2
        center_y = (min(p[1] for p in pixels) + max(p[1] for p in pixels)) / 2

        def screen(point):
            return ((point[0] - center_x) * factor + width,
                    (point[1] - center_y) * factor + height)

        image = Image.new("RGBA", (width * oversample, height * oversample), "#f9f6ee")
        blocks.sort(key=lambda face: face[:2])
        for _, _, points, texture, uv, region, light in blocks:
            self.draw_face(image, [screen(point) for point in points], texture, uv, region, light)
        if section:
            draw = ImageDraw.Draw(image)
            font = preview_font(20, bold=True)
            for number, ((x, y, z), _, _) in enumerate(stations, 1):
                px, py = screen(project((x + 0.5, y + 1.29, z + 0.5)))
                draw.ellipse((px - 13, py - 13, px + 13, py + 13), fill="#fbf7ec", outline="#49423a", width=2)
                draw.text((px, py - 1), str(number), font=font, fill="#332f29", anchor="mm")
        return image.convert("RGB").resize(viewport, Image.Resampling.LANCZOS)


def render_contact_sheet(buildings, jar):
    sheet = Image.new("RGB", (1840, 960), "#eae5d8")
    draw = ImageDraw.Draw(sheet)
    ink, muted, rule = "#293831", "#5a6157", "#d1cabc"
    title = preview_font(50, bold=True)
    subhead = preview_font(32, bold=True)
    caption = preview_font(19)
    draw.text((48, 28), "修械所", fill=ink, font=title)
    draw.text((232, 53), "Minecraft 26.3 · 四向外观与室内剖视 · 原版占位", fill=muted, font=caption)
    draw.line((48, 102, 1792, 102), fill=rule, width=2)

    rows = (
        ("县城修械所", "11 × 9 格 · 青砖瓦房", COUNTY_STATIONS, "① 炼钢炉   ② 机床   ③ 装弹机   ④ 工坊"),
        ("大村修械所", "7 × 7 格 · 土坯房", VILLAGE_STATIONS, "① 机床   ② 工坊"),
    )
    views = (("东南 · 正门", 22, 15), ("西南 · 正门", -47, 20),
             ("西北 · 后墙", -145, 27), ("东北 · 后墙", 125, 27))
    with ZipFile(jar) as archive:
        renderer = VanillaPreview(archive)
        for row, (building, (name, detail, stations, legend)) in enumerate(zip(buildings, rows)):
            y = 126 + row * 412
            draw.text((48, y), name, fill=ink, font=subhead)
            draw.text((261, y + 12), detail, fill=muted, font=caption)
            scale = 20 if row == 0 else 28
            for column, (label, azimuth, elevation) in enumerate(views):
                x = 48 + column * 327
                sheet.paste(renderer.view(building, (311, 280), azimuth, elevation, scale), (x, y + 61))
                draw.text((x + 12, y + 352), label, fill=muted, font=caption)
            x = 1356
            view = renderer.view(building, (436, 280), 33, 54, 25 if row == 0 else 35,
                                 section=True, stations=stations)
            sheet.paste(view, (x, y + 61))
            draw.text((x + 12, y + 74), "室内剖视", fill=ink, font=caption)
            draw.text((x + 12, y + 352), legend, fill=muted, font=caption)
            if row == 0:
                draw.line((48, y + 392, 1792, y + 392), fill=rule, width=1)
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(PREVIEW)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--placeholders", action=argparse.BooleanOptionalAction, default=False,
                        help="use vanilla substitutes in the NBT (the preview always shows substitutes)")
    parser.add_argument("--preview", action=argparse.BooleanOptionalAction, default=True,
                        help="render the contact sheet")
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR,
                        help="26.3 Minecraft client jar used to render the preview")
    args = parser.parse_args()
    builders = (arsenal_county, arsenal_village)
    buildings = [build(args.placeholders) for build in builders]
    if args.preview:
        previews = buildings if args.placeholders else [build(True) for build in builders]
        render_contact_sheet(previews, args.client_jar)
    for build, building in zip(builders, buildings):
        building.write(OUTPUT / "arsenal" / f"{build.__name__}.nbt")
    county_walls(arsenal=True).write(OUTPUT / "county/walls_arsenal.nbt")
    rural_plaza(Random(SEED), large=True).write(OUTPUT / "rural/plaza_large.nbt")


if __name__ == "__main__":
    main()
