"""Generate T4 shop signs, cloth flags and lanterns, with two Minecraft 26.3 previews."""

import json
import math
import random
from argparse import ArgumentParser
from dataclasses import dataclass
from io import BytesIO
from itertools import chain
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont


TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
ASSETS = TOOLS.parent / "src/main/resources/assets/beatjap"
PREVIEW = ROOT / "_preview"
CLIENT = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
NEW = "beatjap:block/t4_"
FULL_UV = (0, 0, 16, 16)
DIRECTIONS = {"south": 0, "west": 90, "north": 180, "east": 270}
SIDES = tuple(DIRECTIONS)
FACES = (*SIDES, "up", "down")
WOOD = (0, 0, 4, 16)
IRON = (4, 0, 8, 16)
RIM = (8, 0, 12, 16)
TIN = (12, 0, 16, 16)

stamp = run_path(str(TOOLS / "glyphs.py"))["stamp"]
fort = run_path(str(TOOLS / "fortification_assets.py"))
put_json = fort["put_json"]
face_vertices = fort["face_vertices"]
paint_face = fort["paint_face"]
rotate = fort["rotate"]


@dataclass(frozen=True)
class Finish:
    edge: str
    shade: str
    base: str
    grain: str
    ink: str


CHARCOAL = Finish("#342820", "#44372d", "#524438", "#655446", "#e3c589")
VERMILION = Finish("#432c26", "#62352c", "#783f33", "#8b5141", "#f0d7a3")
PINE = Finish("#35352a", "#3c4534", "#4b553d", "#5f684e", "#ead2a1")
OILED = Finish("#58402b", "#7d5635", "#a3784b", "#b58a59", "#3f2b20")


@dataclass(frozen=True)
class Spec:
    id: str
    zh_cn: str
    en_us: str
    style: str
    glyph: str = ""
    finish: Finish = CHARCOAL
    directional: bool = True

    @property
    def name(self):
        return "t4_" + self.id


SPECS = (
    Spec("wood_sign_tea", "竖式木招牌（茶）", "Tea Sign", "sign", "茶"),
    Spec("wood_sign_wine", "竖式木招牌（酒）", "Wine Sign", "sign", "酒", VERMILION),
    Spec("wood_sign_pawn", "竖式木招牌（當）", "Pawnshop Sign", "sign", "當"),
    Spec("wood_sign_medicine", "竖式木招牌（藥）", "Apothecary Sign", "sign", "藥", PINE),
    Spec("wood_sign_cloth", "竖式木招牌（布）", "Cloth Shop Sign", "sign", "布", OILED),
    Spec("wood_sign_rice", "竖式木招牌（米）", "Rice Shop Sign", "sign", "米", OILED),
    Spec("wood_sign_noodles", "竖式木招牌（麵）", "Noodle Shop Sign", "sign", "麵"),
    Spec("wood_sign_hall", "竖式木招牌（館）", "Dining Hall Sign", "sign", "館", VERMILION),
    Spec("wine_flag", "酒旗", "Wine Flag", "flag", "酒"),
    Spec("cloth_shop_banner", "布招幌", "Cloth Shop Banner", "banner", "布"),
    Spec("paper_lantern", "油纸灯笼（素）", "Plain Oil-Paper Lantern", "paper",
         directional=False),
    Spec("paper_lantern_marked", "油纸灯笼（字号）", "Lettered Oil-Paper Lantern", "paper", "茶"),
    Spec("wall_kerosene_lantern", "壁挂马灯", "Wall-Mounted Kerosene Lantern", "wall"),
)


def face(texture, uv=FULL_UV):
    return {"texture": "#" + texture, "uv": uv}


def box(start, end, texture, uv=FULL_UV, **overrides):
    return {"from": start, "to": end,
            "faces": {**dict.fromkeys(FACES, face(texture, uv)), **overrides}}


def material_atlas():
    """Four 4×16 strips for wood, ironwork, oxide-red collars, and dark tin."""
    image = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(image)
    for x, (dark, shade, base, edge) in enumerate((
        ("#4a3125", "#694834", "#855c3d", "#a67a50"),
        ("#2e3030", "#3f4240", "#535853", "#696b61"),
        ("#573227", "#783f2c", "#9e5435", "#c17646"),
        ("#292a28", "#383a36", "#474c44", "#64695d"),
    )):
        u = x * 4
        draw.rectangle((u, 0, u + 3, 15), fill=base)
        draw.line((u, 0, u, 15), fill=shade)
        draw.line((u + 3, 0, u + 3, 15), fill=dark)
        draw.line((u + 1, 1, u + 1, 5), fill=edge)
        draw.line((u + 1, 9, u + 1, 12), fill=edge)
        draw.line((u, 15, u + 3, 15), fill=dark)
    return image


def sign(spec):
    finish = spec.finish
    tile = Image.new("RGBA", (16, 16), finish.edge)
    draw = ImageDraw.Draw(tile)
    draw.rectangle((2, 1, 13, 14), fill=finish.base)
    draw.line((2, 1, 13, 1), fill=finish.grain)
    draw.line((2, 2, 2, 13), fill=finish.grain)
    draw.line((13, 2, 13, 14), fill=finish.shade)
    draw.line((2, 14, 13, 14), fill=finish.shade)
    rng = random.Random(0xB34 + ord(spec.glyph))
    for x in (3, 5, 8, 10, 12):
        y = rng.randrange(3, 11)
        dy = rng.randrange(2, 5)
        draw.line((x, y, x, y + dy), fill=rng.choice((finish.grain, finish.shade)))
    draw.point([(3, 13), (11, 1)], fill=finish.grain)
    stamp(tile, spec.glyph, (2, 2), finish.ink)

    elements = [
        box((4, 11.8, 0), (12, 13.4, 1.4), "fittings", WOOD),
        box((4, 2.1, 0), (12, 3.5, 1.4), "fittings", WOOD),
        box((2.5, 0.5, 1.4), (13.5, 15.5, 3), "fittings", WOOD,
            south=face("front", (1, 0, 15, 16)), north=face("front", (1, 0, 15, 16))),
    ]
    return tile, elements


def fabric(spec):
    dark, shadow, base, raised, hem, ink = (
        ("#233f48", "#294b57", "#345e6c", "#416a74", "#e3d7bc", "#f0e6cd")
        if spec.style == "flag" else
        ("#9e8257", "#b59970", "#c9ae81", "#d8bc8d", "#555e55", "#383633")
    )
    image = Image.new("RGBA", (16, 16), dark)
    draw = ImageDraw.Draw(image)
    draw.rectangle((1, 1, 14, 14), fill=base)
    draw.rectangle((3, 2, 4, 13), fill=shadow)
    draw.line((5, 3, 5, 12), fill=raised)
    draw.line((11, 2, 11, 13), fill=shadow)
    draw.line((12, 3, 12, 11), fill=raised)
    draw.line((3, 14, 12, 14), fill=shadow)
    draw.point([(6, 4), (9, 10), (4, 13), (12, 6)], fill=raised)
    if spec.style == "flag":
        draw.rectangle((1, 1, 14, 14), outline=hem)
    else:
        draw.line((1, 1, 14, 1), fill=hem)
        draw.line((1, 13, 14, 13), fill=hem)
        draw.point([(3, 14), (9, 14), (12, 14)], fill=dark)
    stamp(image, spec.glyph, (2, 2), ink)
    return image


def flag(spec):
    # The pole climbs away from the wall. The two short ties keep the cloth plumb.
    pole = box((7.35, 9.3, 0.5), (8.65, 10.6, 15.4), "fittings", WOOD)
    pole["rotation"] = {"origin": (8, 10, 0), "axis": "x", "angle": -22.5}
    fabric_face = face("front")
    return fabric(spec), [
        box((6.4, 8.8, 0), (9.6, 11.1, 1.25), "fittings", IRON),
        pole,
        box((7.7, 10.4, 5.1), (8.3, 12.2, 5.75), "fittings", WOOD),
        box((7.7, 10.4, 12.65), (8.3, 15.45, 13.3), "fittings", WOOD),
        box((7.6, 0.8, 4.55), (8.4, 10.55, 14.05), "front", (0, 0, 1, 16),
            east=fabric_face, west=fabric_face),
    ]


def banner(spec):
    return fabric(spec), [
        box((2.3, 13.7, 0), (3.6, 14.7, 5.2), "fittings", WOOD),
        box((12.4, 13.7, 0), (13.7, 14.7, 5.2), "fittings", WOOD),
        box((0.7, 13.7, 4.8), (15.3, 15, 6.1), "fittings", WOOD),
        box((1.5, 1.4, 5), (14.5, 13.7, 5.8), "front", (0, 0, 1, 16),
            south=face("front"), north=face("front")),
    ]


def paper_body():
    tile = Image.new("RGBA", (16, 16), "#bd8044")
    draw = ImageDraw.Draw(tile)
    draw.rectangle((1, 1, 14, 14), fill="#dba258")
    draw.rectangle((3, 1, 12, 14), fill="#e8b970")
    draw.rectangle((5, 2, 10, 13), fill="#edc682")
    draw.line((4, 1, 11, 1), fill="#f0cd8d")
    draw.line((2, 4, 13, 4), fill="#e6b365")
    draw.line((2, 11, 13, 11), fill="#dcaa62")
    draw.line((3, 12, 12, 12), fill="#edc57f")
    draw.line((2, 14, 13, 14), fill="#d2974f")
    draw.point([(2, 2), (13, 6), (2, 10), (13, 13)], fill="#e2af65")
    return tile


def paper_lantern(spec):
    tile = paper_body()
    if spec.glyph:
        stamp(tile, spec.glyph, (2, 2), "#694431")
    body = box((2.8, 3.1, 2.8), (13.2, 12.15, 13.2), "paper",
               south=face("front"), north=face("front"))
    body.update(shade=False, light_emission=14)
    return tile, [
        box((7.35, 13.15, 7.35), (8.65, 16, 8.65), "fittings", IRON),
        box((4.2, 12.15, 4.2), (11.8, 13.5, 11.8), "fittings", RIM),
        body,
        box((4.45, 1.9, 4.45), (11.55, 3.1, 11.55), "fittings", RIM),
        box((7.2, 0.15, 7.2), (8.8, 1.9, 8.8), "fittings", RIM),
    ]


def glass_body():
    image = Image.new("RGBA", (16, 16), "#816249")
    draw = ImageDraw.Draw(image)
    draw.rectangle((1, 1, 14, 14), fill="#c88b4b")
    draw.rectangle((4, 2, 11, 13), fill="#dfa65b")
    draw.rectangle((6, 6, 9, 12), fill="#efc577")
    draw.polygon([(6, 10), (8, 6), (10, 11), (9, 13), (6, 13)], fill="#f5d999")
    draw.line((7, 12, 8, 12), fill="#fff0bf")
    draw.line((2, 2, 2, 7), fill="#e2b078")
    draw.line((13, 7, 13, 12), fill="#ebbe85")
    draw.line((1, 14, 14, 14), fill="#a26b40")
    return image


def wall_lantern(_spec):
    glass = box((4.9, 3.6, 5.4), (11.1, 9.25, 11), "front")
    glass.update(shade=False, light_emission=13)
    return glass_body(), [
        box((6.1, 9.5, 0), (9.9, 15.1, 1.2), "fittings", IRON),
        box((7.25, 12.2, 0.9), (8.75, 13.6, 9), "fittings", IRON),
        box((7.3, 10.85, 7.3), (8.7, 12.2, 8.7), "fittings", IRON),
        box((4.3, 9.25, 4.9), (11.7, 11.05, 11.55), "fittings", TIN),
        box((3.6, 1.65, 4.2), (12.4, 3.6, 11.9), "fittings", TIN),
        box((3.8, 3.35, 7.25), (5.05, 9.6, 8.6), "fittings", IRON),
        box((10.95, 3.35, 7.25), (12.2, 9.6, 8.6), "fittings", IRON),
        glass,
    ]


BUILDERS = {"sign": sign, "flag": flag, "banner": banner, "paper": paper_lantern,
            "wall": wall_lantern}


def inventory_icon(spec, tile):
    icon = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(icon)
    if spec.style == "sign":
        draw.rectangle((13, 2, 14, 15), fill=spec.finish.shade)
        draw.line((13, 1, 14, 2), fill=spec.finish.grain)
        icon.paste(tile.crop((1, 0, 14, 15)), (1, 0))
    elif spec.style == "banner":
        icon.paste(tile.crop((1, 1, 15, 15)), (1, 1))
        draw.line((0, 0, 15, 0), fill="#875e3c")
        draw.point([(0, 1), (15, 1)], fill="#513829")
    elif spec.style == "flag":
        draw.line((0, 4, 15, 0), fill="#5e412f", width=2)
        draw.line((0, 3, 15, 0), fill="#9f754c")
        draw.line((12, 1, 12, 3), fill="#926d4d")
        icon.paste(tile.crop((1, 1, 15, 13)), (1, 3))
        icon.paste(tile.crop((1, 14, 15, 15)), (1, 15))
    elif spec.style == "paper":
        draw.line((7, 0, 7, 3), fill="#545148")
        draw.rectangle((4, 2, 10, 3), fill="#ae633e")
        draw.rectangle((4, 13, 10, 14), fill="#8b4c31")
        draw.line((7, 14, 7, 15), fill="#a7593a")
        icon.paste(paper_body().resize((13, 11), Image.Resampling.NEAREST), (1, 3))
        if spec.glyph:
            stamp(icon, spec.glyph, (2, 3), "#694431")
        draw.line((4, 2, 10, 2), fill="#c48251")
    else:
        draw.rectangle((10, 1, 12, 5), fill="#454944")
        draw.line((7, 3, 11, 3), fill="#666b60")
        draw.line((7, 3, 7, 5), fill="#666b60")
        draw.rectangle((4, 5, 10, 6), fill="#343b38")
        draw.line((5, 5, 9, 5), fill="#687064")
        icon.paste(tile.resize((7, 6), Image.Resampling.NEAREST), (4, 7))
        draw.line((3, 7, 3, 12), fill="#565f56")
        draw.line((11, 7, 11, 12), fill="#3d4640")
        draw.rectangle((3, 12, 11, 14), fill="#343b38")
        draw.line((4, 12, 10, 12), fill="#70736a")
    return icon


def block_model(spec, elements):
    textures = {"particle": "#front", "front": NEW + spec.id, "fittings": NEW + "fittings"}
    if spec.style == "paper":
        textures["paper"] = NEW + "paper_lantern"
    return {"parent": "minecraft:block/block", "ambientocclusion": False,
            "textures": textures, "elements": elements}


def write_assets(models, tiles, icons):
    lang = {locale: {} for locale in ("zh_cn", "en_us")}
    for spec in SPECS:
        model_ref = "beatjap:block/" + spec.name
        variants = {"": {"model": model_ref}}
        if spec.directional:
            variants = {f"facing={side}": {"model": model_ref, **({"y": yaw} if yaw else {})}
                        for side, yaw in DIRECTIONS.items()}
        files = {
            "blockstates": {"variants": variants},
            "models/block": models[spec.id],
            "models/item": {"parent": "minecraft:item/generated",
                            "textures": {"layer0": "beatjap:item/" + spec.name}},
            "items": {"model": {"type": "minecraft:model", "model": "beatjap:item/" + spec.name}},
        }
        for directory, payload in files.items():
            put_json(ASSETS / directory / (spec.name + ".json"), payload)
        icons[spec.id].save(ASSETS / "textures/item" / (spec.name + ".png"))
        for locale, entries in lang.items():
            entries["block.beatjap." + spec.name] = getattr(spec, locale)
    for path, tile in tiles.items():
        tile.save(ASSETS / "textures/block" / (path.split("/")[-1] + ".png"))
    put_json(ROOT / "_lang_fragment.json", lang)


@dataclass(frozen=True)
class Instance:
    model: dict
    offset: tuple = (0, 0, 0)
    yaw: int = 0


def texture_ref(model, ref):
    while ref.startswith("#"):
        ref = model["textures"][ref[1:]]
    return ref


def render(instances, tiles, scale, max_size, yaw=45, elevation=23):
    """Rasterize the exported cuboids with nearest-neighbor UVs and a depth buffer."""
    pitch, yaw = math.radians(elevation), math.radians(yaw)
    rise, run = math.sin(pitch), math.cos(pitch)
    across, toward = math.cos(yaw), math.sin(yaw)
    lights = {"up": 1.0, "south": 0.91, "east": 0.76, "north": 0.87,
              "west": 0.78, "down": 0.63}

    def project(point):
        x, y, z = point
        depth = x * toward + z * across
        return (x * across - z * toward, rise * depth - run * y, run * depth + rise * y)

    surfaces = []
    for instance in instances:
        turn = {"origin": (8, 8, 8), "axis": "y", "angle": -instance.yaw}
        for part in instance.model["elements"]:
            vertices = face_vertices(part)
            for direction, surface in part["faces"].items():
                points = list(vertices[direction])
                if part.get("rotation"):
                    points = [rotate(p, part["rotation"]) for p in points]
                if instance.yaw:
                    points = [rotate(p, turn) for p in points]
                if surface.get("rotation"):
                    a, b, c = points
                    d = tuple(bv + cv - av for av, bv, cv in zip(a, b, c))
                    corners = [a, b, d, c]
                    index = (-surface["rotation"] // 90) % 4
                    points = [corners[index], corners[(index + 1) % 4], corners[index - 1]]
                points = [project(tuple(a + b for a, b in zip(p, instance.offset))) for p in points]
                side = direction
                if side in DIRECTIONS:
                    side = SIDES[(DIRECTIONS[side] + instance.yaw) // 90 % 4]
                light = lights[side] if part.get("shade", True) else 1.0
                tile = tiles[texture_ref(instance.model, surface["texture"])]
                surfaces.append((points, tile, surface.get("uv", FULL_UV), light))

    bounds = []
    for (a, b, c), *_ in surfaces:
        d = tuple(bv + cv - av for av, bv, cv in zip(a, b, c))
        bounds.extend((a, b, c, d))
    xs, ys, _ = zip(*bounds)
    left, top = min(xs), min(ys)
    width, height = max(xs) - left, max(ys) - top
    scale = min(scale, (max_size[0] - 2) / width, (max_size[1] - 2) / height)
    image = Image.new("RGBA", (math.ceil(width * scale) + 2, math.ceil(height * scale) + 2))
    depths = [[-math.inf] * image.width for _ in range(image.height)]
    for points, tile, uv, light in surfaces:
        projected = [(1 + scale * (x - left), 1 + scale * (y - top), depth)
                     for x, y, depth in points]
        paint_face(image, depths, projected, tile, uv, light)
    return image.crop(image.getbbox())


def tile_grid(tile):
    mosaic = Image.new("RGBA", (48, 48))
    for y in range(0, 48, 16):
        for x in range(0, 48, 16):
            mosaic.paste(tile, (x, y))
    return mosaic.resize((72, 72), Image.Resampling.NEAREST)


def fonts():
    return tuple(ImageFont.load_default(size=size) for size in (33, 17, 13))


def contact_sheet(models, tiles, icons, jar):
    board = Image.new("RGB", (1136, 914), "#e7dfcf")
    draw = ImageDraw.Draw(board)
    title, label, small = fonts()
    draw.text((24, 17), "Shop Signs & Lanterns", "#2b302a", font=title)
    draw.text((1112, 40), "BEATJAP  /  T4", "#6d624f", font=small, anchor="ra")
    draw.line((24, 66, 1112, 66), fill="#ad9f88")

    for i, spec in enumerate(SPECS):
        x, y = 24 + i % 4 * 274, 81 + i // 4 * 202
        draw.rectangle((x, y, x + 265, y + 191), fill="#f4efe3", outline="#cdbfa7")
        heading = "Wall Kerosene Lantern" if spec.style == "wall" else spec.en_us
        draw.text((x + 13, y + 10), heading, "#2b302a", font=label)
        draw.line((x + 13, y + 35, x + 251, y + 35), fill="#ddd2bc")
        sprite = render([Instance(models[spec.id])], tiles, 7.3, (154, 123),
                        elevation=16 if spec.style == "flag" else 23)
        center_x = x + 87
        sprite_y = y + 49 + (123 - sprite.height) // 2
        shadow_y = sprite_y + sprite.height + 2
        draw.ellipse((center_x - 43, shadow_y, center_x + 43, shadow_y + 8), fill="#e6dcc8")
        board.paste(sprite, (center_x - sprite.width // 2, sprite_y), sprite)
        draw.rectangle((x + 189, y + 46, x + 228, y + 85), fill="#e6dcc8")
        icon = icons[spec.id].resize((36, 36), Image.Resampling.NEAREST)
        board.paste(icon, (x + 191, y + 48), icon)
        draw.text((x + 209, y + 88), "Inventory", "#665f50", font=small, anchor="ma")
        board.paste(tile_grid(tiles[NEW + spec.id]), (x + 173, y + 104))
        draw.text((x + 209, y + 177), "3 x 3", "#665f50", font=small, anchor="ma")

    draw.rectangle((298, 687, 1111, 878), fill="#f4efe3", outline="#cdbfa7")
    draw.text((312, 697), "Fittings atlas", "#2b302a", font=label)
    draw.text((496, 697), "Vanilla materials", "#2b302a", font=label)
    draw.line((312, 722, 1097, 722), fill="#ddd2bc")
    draw.line((472, 732, 472, 863), fill="#ddd2bc")
    board.paste(tile_grid(tiles[NEW + "fittings"]), (312, 740))
    draw.text((312, 824), "3 x 3", "#665f50", font=small)
    examples = (
        ("block/spruce_planks", "Spruce planks"),
        ("block/stone_bricks", "Stone bricks"),
        ("block/bricks", "Bricks"),
        ("block/iron_bars", "Iron bars"),
        ("item/lantern", "Lantern icon"),
    )
    for index, (path, name) in enumerate(examples):
        x = 496 + 120 * index
        draw.rectangle((x, 740, x + 71, 811), fill="#e6dcc8")
        tile = jar_texture(jar, path).crop((0, 0, 16, 16)).resize((72, 72), Image.Resampling.NEAREST)
        board.paste(tile, (x, 740), tile)
        draw.text((x, 824), name, "#665f50", font=small)
    board.save(PREVIEW / "gap_t4.png")


def jar_texture(jar, path):
    return Image.open(BytesIO(jar.read("assets/minecraft/textures/" + path + ".png"))).convert("RGBA")


class Vanilla:
    """Use the jar's geometry (including inherited elements) and source texels in the scene."""

    def __init__(self, jar, tiles):
        self.jar = jar
        self.tiles = tiles
        self.models = {}

    def read(self, path):
        return json.loads(self.jar.read("assets/minecraft/" + path + ".json"))

    def model(self, ref):
        name = ref.split(":")[-1]
        if name not in self.models:
            local = self.read("models/" + name)
            parent = self.model(local["parent"]) if "parent" in local else {}
            textures = {**parent.get("textures", {}), **local.get("textures", {})}
            self.models[name] = {**parent, **local, "textures": textures}
        return self.models[name]

    def block(self, name, x, y, z, state=None, yaw=0):
        ref = "minecraft:block/" + name
        if state:
            variant = self.read("blockstates/" + name)["variants"][state]
            ref, yaw = variant["model"], variant.get("y", 0)
        model = self.model(ref)
        for part in model["elements"]:
            for surface in part["faces"].values():
                tile = texture_ref(model, surface["texture"])
                if tile not in self.tiles:
                    image = jar_texture(self.jar, tile.split(":")[-1])
                    self.tiles[tile] = image.crop((0, 0, 16, 16))
        return Instance(model, (16 * x, 16 * y, 16 * z), yaw)

    def connected(self, name, x, y, z, **state):
        parts = self.read("blockstates/" + name)["multipart"]
        return [self.block(entry["apply"]["model"].split("/")[-1], x, y, z,
                           yaw=entry["apply"].get("y", 0))
                for entry in parts
                if all(state.get(key, "false") == value
                       for key, value in entry.get("when", {}).items())]


def steve(jar, tiles):
    skin = jar_texture(jar, "entity/player/wide/steve")
    # Keep Steve at the vanilla player's 1.8-block height.
    parts = run_path(str(TOOLS / "shop_fitting_assets.py"))["steve"](tiles, skin)
    textures = {key: key for key in tiles if key.startswith("steve/")}
    return {"textures": textures, "elements": parts}


def county_storefront(vanilla, models, player):
    block = vanilla.block
    scene = [block("stone_bricks" if z < 1 else "smooth_stone", x, -1, z)
             for x in range(9) for z in range(-1, 4)]
    for x in range(9):
        teahouse = x < 5
        plank = "spruce_planks" if teahouse else "stone_bricks"
        lower = "stripped_spruce_log" if x in (0, 4) else plank
        scene.append(block(lower, x, 0, 0))
        scene.append(block("black_terracotta" if x in (7, 8) else lower, x, 1, 0))
        scene.append(block("spruce_planks", x, 2, 0))
        if teahouse:
            scene.append(block("deepslate_tile_stairs", x, 3, 1,
                               "facing=north,half=bottom,shape=straight"))
            facade = "bricks" if x in (1, 3) else "stripped_spruce_log"
            scene.append(block(facade, x, 3, 0))
            scene.append(block(facade, x, 4, 0))
            scene.append(block("deepslate_tile_stairs", x, 5, 0,
                               "facing=north,half=bottom,shape=straight"))
            scene.append(block("deepslate_tile_slab", x, 5, -1, "type=top"))
        else:
            scene.append(block("deepslate_tile_stairs", x, 3, 0,
                               "facing=north,half=bottom,shape=straight"))
            scene.append(block("deepslate_tile_slab", x, 3, -1, "type=top"))

    for x in (1, 3):
        scene.append(block("spruce_trapdoor_bottom", x, 1, 1, yaw=90))
        scene.append(block("spruce_trapdoor", x, 4, 1, "facing=south,half=bottom,open=true"))
        scene.append(block("spruce_slab", x, 4, 1, "type=bottom"))
    for x in (2, 6):
        scene.extend((block("spruce_door_bottom_left", x, 0, 1, yaw=90),
                      block("spruce_door_top_left", x, 1, 1, yaw=90)))
    scene.extend(chain.from_iterable(vanilla.connected("iron_bars", x, 1, 1,
                                                       east="true", west="true")
                                     for x in (7, 8)))
    scene.extend((
        Instance(models["wood_sign_tea"], (0, 16, 16)),
        Instance(models["wood_sign_pawn"], (80, 16, 16)),
        Instance(models["wine_flag"], (64, 16, 16)),
        Instance(models["cloth_shop_banner"], (32, 32, 16)),
        Instance(models["paper_lantern_marked"], (16, 32, 16)),
        Instance(models["paper_lantern"], (48, 32, 16)),
        block("lantern", 7, 0, 2, "hanging=false"),
        block("spruce_slab", 1, 0, 2, "type=bottom"),
        block("crafting_table", 0, 0, 1),
        Instance(player, (37, 0, 42)),
    ))
    return scene


def outpost(vanilla, models):
    block = vanilla.block
    scene = [block("cobblestone" if z < 1 else "dirt", x, -1, z)
             for x in range(3) for z in range(-1, 3)]
    for x in range(3):
        post = "stripped_spruce_log" if x != 1 else "spruce_planks"
        scene.extend((block(post, x, 0, 0), block(post, x, 1, 0),
                      block("spruce_stairs", x, 2, 0,
                            "facing=north,half=bottom,shape=straight"),
                      block("spruce_slab", x, 2, -1, "type=top")))
    scene.extend((
        block("spruce_door_bottom_left", 1, 0, 1, yaw=90),
        block("spruce_door_top_left", 1, 1, 1, yaw=90),
        Instance(models["wall_kerosene_lantern"], (32, 16, 16)),
    ))
    scene.extend(vanilla.connected("spruce_fence", 0, 0, 1, south="true"))
    scene.extend(vanilla.connected("spruce_fence", 0, 0, 2, north="true"))
    return scene


def scene_sheet(models, tiles, jar):
    sheet = Image.new("RGB", (1400, 868), "#e7dfcf")
    draw = ImageDraw.Draw(sheet)
    title, label, small = fonts()
    draw.text((24, 17), "County Street Fixtures", "#2b302a", font=title)
    draw.text((1376, 40), "BEATJAP  /  T4", "#6d624f", font=small, anchor="ra")
    draw.line((24, 66, 1376, 66), fill="#ad9f88")
    panels = (
        ((24, 82, 914, 804), "Teahouse and pawnshop", "B10 / B12 / B13", "#d7d6be"),
        ((929, 82, 1376, 804), "Timber checkpoint", "A19", "#d8d2bc"),
    )
    vanilla = Vanilla(jar, tiles)
    player = steve(jar, tiles)
    clips = (
        (county_storefront(vanilla, models, player), 4.8, 30),
        (outpost(vanilla, models), 5.6, 34),
    )
    for ((x, y, right, bottom), heading, source, background), clip in zip(panels, clips):
        draw.rectangle((x, y, right, bottom), fill=background, outline="#b6a88d")
        draw.rectangle((x + 1, y + 1, right - 1, y + 42), fill="#f3eee1")
        draw.text((x + 14, y + 12), heading, "#2b302a", font=label)
        draw.text((right - 15, y + 14), source, "#6d624f", font=small, anchor="ra")
        instances, scale, yaw = clip
        art = render(instances, tiles, scale, (right - x - 48, bottom - y - 91),
                     yaw=yaw, elevation=24)
        sheet.paste(art, (x + (right - x - art.width) // 2,
                          y + 43 + (bottom - y - 43 - art.height) // 2), art)
    draw.text((25, 825), "Minecraft 26.3 references   Steve · stone bricks · spruce · lantern · crafting table",
              "#665f50", font=small)
    sheet.save(PREVIEW / "gap_t4_scene.png")


def main(client):
    models, icons = {}, {}
    tiles = {NEW + "fittings": material_atlas()}
    for spec in SPECS:
        tile, elements = BUILDERS[spec.style](spec)
        models[spec.id] = block_model(spec, elements)
        tiles[NEW + spec.id] = tile
        icons[spec.id] = inventory_icon(spec, tile)
    for directory in (ASSETS / "textures/block", ASSETS / "textures/item", PREVIEW):
        directory.mkdir(parents=True, exist_ok=True)
    with ZipFile(client) as jar:
        contact_sheet(models, tiles, icons, jar)
        scene_sheet(models, tiles.copy(), jar)
    write_assets(models, tiles, icons)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT,
                        help="Path to the Minecraft 26.3 client jar used for the preview.")
    args = parser.parse_args()
    if not args.client_jar.is_file():
        parser.error(f"Client JAR not found: {args.client_jar}")
    main(args.client_jar)
