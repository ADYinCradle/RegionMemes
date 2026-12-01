"""Generate the twelve C5 storefront signs and their Minecraft 26.3 previews.

Each character occupies one wall-mounted block part. The horizontal signs
read right to left, in the same part order as the G3 plaques. Vertical signs
read top to bottom. Neon overlays bake at light_emission 15. The blocks
themselves need lightLevel 15 at registration to illuminate nearby blocks.
"""

import json
import random
from argparse import ArgumentParser
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageColor, ImageDraw


TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
ASSETS = TOOLS.parent / "src/main/resources/assets/beatjap"
CLIENT_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
TILE = 16
LIGHT = 15
NEAREST = Image.Resampling.NEAREST

GLYPHS = run_path(str(TOOLS / "glyphs.py"))
PLAQUES = run_path(str(TOOLS / "plaque_assets.py"))
RENDERER = run_path(str(TOOLS / "fortification_assets.py"))
put_json = RENDERER["put_json"]

# North-facing wall mounts use the same rotations as the vanilla ladder and G3.
FACINGS = {"north": 0, "east": 90, "south": 180, "west": 270}


@dataclass(frozen=True)
class Finish:
    grain: tuple[str, str, str]
    rim: str
    bevel: str
    ink: str
    fitting: str


FINISHES = {
    "neon": Finish(("#25292d", "#202429", "#2c3035"), "#171a1d", "#4e5355", "#917f68", "#574b3c"),
    "bronze": Finish(("#716040", "#665536", "#7d6b47"), "#403626", "#b09965", "#e9cb88", "#554429"),
    "copper": Finish(("#ae7550", "#9d6546", "#b88259"), "#573d2f", "#d6a37a", "#392821", "#5a7260"),
    "redwood": Finish(("#633b35", "#59342e", "#70433b"), "#362521", "#a36c4d", "#e9cb99", "#b89663"),
    "pine": Finish(("#a8834e", "#987344", "#b79259"), "#5d462c", "#d2ac6d", "#392a23", "#755536"),
    "blue_enamel": Finish(("#3d525b", "#374b54", "#485e66"), "#27343c", "#77888a", "#ede0b8", "#a79976"),
    "cream_enamel": Finish(("#c9b891", "#bbaa84", "#d0c29c"), "#5d5b47", "#e9dcba", "#3c4941", "#766b53"),
}

# Tube core, lit glass highlight, muted edge, and the thinner border tubing.
TUBES = {
    "red": ("#ff7966", "#ffc0a7", "#70333a", "#ad453e"),
    "blue": ("#7bb6ff", "#bae3ff", "#304a73", "#527eb8"),
    "gold": ("#ffd071", "#fff0b9", "#755129", "#b8833b"),
}


@dataclass(frozen=True)
class Sign:
    name: str
    lettering: str
    zh_cn: str
    en_us: str
    finish: str
    vertical: bool = False
    tube: str | None = None
    trim: str = "caps"

    @property
    def id(self):
        return "c5_" + self.name

    @property
    def size(self):
        length = len(self.lettering) * TILE
        return (TILE, length) if self.vertical else (length, TILE)

    def parts(self):
        for part, char in enumerate(self.lettering):
            x = 0 if self.vertical else self.size[0] - (part + 1) * TILE
            y = part * TILE if self.vertical else 0
            yield part, char, x, y

    @property
    def frame(self):
        w, h = self.size
        return (1, 1, w - 2, h - 2 if self.tube else h - 3)


SIGNS = (
    Sign("neon_dance_hall", "舞廳", "舞厅霓虹灯牌", "Dance Hall Neon Sign", "neon", True, "red", "rails"),
    Sign("neon_department_store", "百貨", "百货霓虹灯牌", "Department Store Neon Sign", "neon", True, "gold", "steps"),
    Sign("neon_pharmacy", "藥房", "药房霓虹灯牌", "Pharmacy Neon Sign", "neon", True, "blue"),
    Sign("neon_cigarettes", "香煙", "香烟霓虹灯牌", "Cigarette Shop Neon Sign", "neon", tube="gold"),
    Sign("neon_theatre", "戲院", "戏院霓虹灯牌", "Theatre Neon Sign", "neon", tube="red", trim="steps"),
    Sign("neon_inn", "旅社", "旅社霓虹灯牌", "Inn Neon Sign", "neon", tube="blue", trim="rails"),
    Sign("bank_sign", "銀行", "银行招牌", "Bank Plaque", "bronze"),
    Sign("trade_house_sign", "洋行", "洋行招牌", "Trading House Plaque", "copper"),
    Sign("silk_shop_sign", "綢布莊", "绸布庄招牌", "Silk and Cloth Shop Sign", "redwood"),
    Sign("teahouse_sign", "茶樓", "茶楼招牌", "Teahouse Sign", "pine"),
    Sign("newspaper_sign", "報館", "报馆招牌", "Newspaper Office Sign", "blue_enamel"),
    Sign("dispensary_sign", "藥局", "药局招牌", "Dispensary Sign", "cream_enamel"),
)


def grain(size, finish, key):
    """Lay short runs of flat colour across the whole sign before slicing."""
    base, shadow, light = finish.grain
    image = Image.new("RGB", size, base)
    draw = ImageDraw.Draw(image)
    rng = random.Random("gap_c5:" + key)
    w, h = size
    for _ in range(w * h // 44):
        x, y = rng.randrange(w), rng.randrange(h)
        length = rng.choice((1, 2, 3, 5))
        color = rng.choice((shadow, light))
        draw.line((x, y, x + length - 1, y), fill=color)
        if x + length > w:
            draw.line((0, y, x + length - w - 1, y), fill=color)
    return image


def neon_trim(glow, sign, color, spill):
    x0, y0, x1, y1 = sign.frame
    draw = ImageDraw.Draw(glow)
    if sign.vertical:
        if sign.trim == "caps":
            for y in (y0, y1):
                draw.line((x0 + 3, y, x1 - 3, y), fill=color)
            return
        for x in (x0, x1):
            draw.line((x, y0 + 3, x, y1 - 3), fill=color)
            if sign.trim == "steps":
                dx = 1 if x == x0 else -1
                for y, dy in ((y0 + 3, 1), (y1 - 3, -1)):
                    draw.line((x + dx, y, x + dx, y + 2 * dy), fill=spill)
        return
    if sign.trim == "caps":
        for x in (x0, x1):
            draw.line((x, y0 + 3, x, y1 - 3), fill=color)
        return
    for y in (y0, y1):
        draw.line((x0 + 3, y, x1 - 3, y), fill=color)
        if sign.trim == "steps":
            dy = 1 if y == y0 else -1
            for x, dx in ((x0 + 3, 1), (x1 - 3, -1)):
                draw.line((x, y + dy, x + 2 * dx, y + dy), fill=spill)


def sign_face(sign):
    finish = FINISHES[sign.finish]
    front = grain(sign.size, finish, sign.id)
    draw = ImageDraw.Draw(front)
    x0, y0, x1, y1 = sign.frame
    draw.rectangle(sign.frame, outline=finish.rim)
    draw.line((x0 + 1, y0, x1 - 1, y0), fill=finish.bevel)
    for x in (x0 + 1, x1 - 1):
        draw.point([(x, y0 + 1), (x, y1 - 1)], fill=finish.fitting)
    if sign.finish == "copper":
        draw.line((x0 + 2, y1 - 1, x0 + 5, y1 - 1), fill=finish.fitting)
        draw.point((x1 - 2, y0 + 1), fill=finish.fitting)
    elif sign.finish == "bronze":
        draw.line((x0 + 3, y1 - 1, x1 - 3, y1 - 1), fill=finish.grain[2])

    lettering = Image.new("L", sign.size)
    for _, char, x, y in sign.parts():
        GLYPHS["stamp"](lettering, char, (x + 2, y + (3 if sign.tube else 2)), 255)

    if not sign.tube:
        front.paste(finish.ink, mask=lettering)
        return front, None

    core, glint, spill, border = TUBES[sign.tube]
    glow = Image.new("RGBA", sign.size)
    # Add a single low-contrast shoulder on the lower and right sides of the tubes.
    shoulder = Image.new("L", sign.size)
    shoulder.paste(lettering, (0, 1))
    shifted = Image.new("L", sign.size)
    shifted.paste(lettering, (1, 0))
    glow.paste(spill, mask=ImageChops.lighter(shoulder, shifted))
    neon_trim(glow, sign, border, spill)
    glow.paste(core, mask=lettering)
    # A few discrete reflections, at the starts of the upper strokes.
    highlight = (*ImageColor.getrgb(glint), 255)
    for _, _, x, y in sign.parts():
        for row in (y + 4, y + 8, y + 12):
            left = next((u for u in range(x + 2, x + 13) if lettering.getpixel((u, row))), None)
            if left is not None:
                glow.putpixel((left, row), highlight)
    return front, glow


def icon(sign):
    finish = FINISHES[sign.finish]
    image = Image.new("RGBA", (TILE, TILE))
    draw = ImageDraw.Draw(image)
    x0, y0, x1, y1 = (1, 0, 14, 14) if sign.vertical else (0, 1, 15, 14)
    draw.polygon([(x0 + 1, y0), (x1 - 1, y0), (x1, y0 + 1), (x1, y1),
                  (x1 - 1, y1 + 1), (x0 + 2, y1 + 1), (x0, y1 - 1), (x0, y0 + 1)],
                 fill=finish.rim)
    draw.rectangle((x0 + 1, y0 + 1, x1 - 2, y1 - 1), fill=finish.grain[0])
    draw.line((x0 + 2, y0 + 1, x1 - 2, y0 + 1), fill=finish.bevel)
    draw.line((x0 + 2, y1, x1 - 1, y1), fill=finish.grain[1])
    draw.point([(x0 + 1, y0 + 2), (x1 - 2, y1 - 2)], fill=finish.fitting)
    ink = finish.ink
    if sign.tube:
        ink, _, _, trim = TUBES[sign.tube]
        if sign.vertical:
            draw.line((x1 - 1, y0 + 3, x1 - 1, y1 - 2), fill=trim)
        else:
            draw.line((x0 + 3, y1, x1 - 3, y1), fill=trim)
    GLYPHS["stamp"](image, sign.lettering[0], (2, 2 if sign.vertical else 3), ink)
    return image


def block_model(sign, key, x, y):
    left, top, right, bottom = sign.frame
    lo_x, hi_x = max(0, left - x), min(TILE, right + 1 - x)
    lo_y, hi_y = max(0, top - y), min(TILE, bottom + 1 - y)
    start, end = (TILE - hi_x, TILE - hi_y, 13 if sign.tube else 14), (TILE - lo_x, TILE - lo_y, 16)
    body = PLAQUES["box"](start, end, "edge", "front")
    # Adjacent parts are one continuous housing. Keep only the outer end faces.
    for face, joins in (
        ("east", lo_x == 0), ("west", hi_x == TILE),
        ("up", lo_y == 0), ("down", hi_y == TILE),
    ):
        if joins:
            del body["faces"][face]
    textures = {
        "particle": "#edge",
        "edge": f"beatjap:block/c5_edge_{sign.finish}",
        "front": f"beatjap:block/{key}",
    }
    elements = [body]
    if sign.tube:
        textures["tube"] = f"beatjap:block/{key}_tube"
        # A cutout planar face just in front of the dark, non-emissive housing.
        z = start[2] - 0.05
        elements.append({
            "from": (start[0], start[1], z), "to": (end[0], end[1], z),
            "light_emission": LIGHT, "shade_direction_override": "up",
            "faces": {"north": PLAQUES["face"]("tube", (lo_x, lo_y, hi_x, hi_y))},
        })
    return {"parent": "minecraft:block/block", "ambientocclusion": False,
            "textures": textures, "elements": elements}


def build():
    textures = {f"c5_edge_{key}": grain((TILE, TILE), finish, key) for key, finish in FINISHES.items()}
    models = {}
    icons = {}
    for sign in SIGNS:
        front, glow = sign_face(sign)
        icons[sign.id] = icon(sign)
        for part, _, x, y in sign.parts():
            key = f"{sign.id}_{part}"
            crop = (x, y, x + TILE, y + TILE)
            textures[key] = front.crop(crop)
            if glow is not None:
                textures[key + "_tube"] = glow.crop(crop)
            models[key] = block_model(sign, key, x, y)
    return textures, models, icons


def write_assets(textures, models, icons):
    for folder, images in (("block", textures), ("item", icons)):
        directory = ASSETS / "textures" / folder
        directory.mkdir(parents=True, exist_ok=True)
        for name, image in images.items():
            image.save(directory / (name + ".png"))
    for name, model in models.items():
        put_json(ASSETS / "models/block" / (name + ".json"), model)
    for sign in SIGNS:
        name = sign.id + ".json"
        variants = {}
        for facing, angle in FACINGS.items():
            for part, _, _, _ in sign.parts():
                variant = {"model": f"beatjap:block/{sign.id}_{part}"}
                if angle:
                    variant["y"] = angle
                variants[f"facing={facing},part={part}"] = variant
        put_json(ASSETS / "blockstates" / name, {"variants": variants})
        put_json(ASSETS / "models/item" / name, {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": "beatjap:item/" + sign.id},
        })
        put_json(ASSETS / "items" / name, {"model": {
            "type": "minecraft:model", "model": "beatjap:item/" + sign.id,
        }})

    fragment = ROOT / "_lang_fragment.json"
    labels = json.loads(fragment.read_text(encoding="utf-8")) if fragment.exists() else {}
    for locale in ("zh_cn", "en_us"):
        labels.setdefault(locale, {}).update({
            f"block.beatjap.{sign.id}": getattr(sign, locale) for sign in SIGNS
        })
    put_json(fragment, labels)


class SignPreview(PLAQUES["PreviewMesh"]):
    def __init__(self, tiles, ambient=1.0):
        super().__init__(tiles, RENDERER)
        self.lighting = {face: amount * ambient for face, amount in self.lighting.items()}

    def add_sign(self, sign, models, left=0, bottom=0, back=16):
        for part, _, x, y in sign.parts():
            model = models[f"{sign.id}_{part}"]
            materials = {key: value.rsplit("/", 1)[-1] for key, value in model["textures"].items()}
            offset = (-TILE * (left + 1) - x, TILE * bottom + sign.size[1] - TILE - y, back - TILE)
            for element in model["elements"]:
                self.add(element, materials, offset)
                if element.get("light_emission"):
                    vertices, tile, uv, _ = self.surfaces[-1]
                    self.surfaces[-1] = (vertices, tile, uv, 1.0)


def label(draw, xy, value, size, color="#eee7d4"):
    PLAQUES["text_at"](draw, xy, value, size, color)


def contact_sheet(tiles, models, icons):
    cell_w, cell_h = 465, 251
    sheet = Image.new("RGB", (3 * cell_w + 36, 4 * cell_h + 96), "#222728")
    draw = ImageDraw.Draw(sheet)
    label(draw, (22, 14), "C5   /   NEON & STOREFRONT SIGNS", 29)
    label(draw, (23, 54), "3 x 3 wall repeats   ·   45° model view   ·   16 x 16 inventory sprites",
          15, "#adbbb8")
    mount = tiles["stone_bricks"].resize((32, 32), NEAREST)
    for index, sign in enumerate(SIGNS):
        x, y = 18 + index % 3 * cell_w, 88 + index // 3 * cell_h
        draw.rectangle((x, y, x + cell_w - 10, y + cell_h - 11), fill="#303839", outline="#485554")
        label(draw, (x + 13, y + 9), sign.en_us, 19)
        mesh = SignPreview(tiles)
        mesh.add_sign(sign, models)
        cell_size = tuple(length * 2 for length in sign.size)
        repeat = Image.new("RGBA", tuple(3 * length for length in cell_size))
        for row in range(0, repeat.height, 32):
            for column in range(0, repeat.width, 32):
                repeat.paste(mount, (column, row))
        front = mesh.render(180, 0, 2)
        for row in range(0, repeat.height, cell_size[1]):
            for column in range(0, repeat.width, cell_size[0]):
                # Horizontally centred. The 13-pixel unlit fascia sits one pixel higher.
                repeat.paste(front, (column + 2, row + 2), front)
        PLAQUES["paste_center"](sheet, repeat, (x + 11, y + 31, x + 312, y + 229))
        angled = mesh.render(135, 20, 5)
        angled.thumbnail((126, 125), NEAREST)
        PLAQUES["paste_center"](sheet, angled, (x + 315, y + 30, x + 446, y + 162))
        draw.rectangle((x + 354, y + 166, x + 406, y + 218), fill="#222829", outline="#526260")
        enlarged = icons[sign.id].resize((48, 48), NEAREST)
        sheet.paste(enlarged, (x + 356, y + 168), enlarged)
    return sheet


def add_facades(mesh, night):
    # Six four-block bays, using only vanilla materials for masonry, trim and windows.
    def place(tile, x, y, z=0, start=(0, 0, 0), end=(16, 16, 16), **faces):
        offset = (-TILE * (x + 1), TILE * y, TILE * z)
        mesh.add(PLAQUES["fit_cuboid"](start, end, tile, **faces), mesh.tiles_by_name, offset)

    walls = ("stone_bricks", "bricks", "spruce_planks", "oak_planks", "bricks", "stone_bricks")
    for bay, wall in enumerate(walls):
        for col in range(4):
            x = bay * 4 + col
            for y in range(5):
                material = ("smooth_stone" if y == 4 else "stone_bricks") if col == 3 else wall
                storefront = y <= 1 and col < 3
                window = ((y == 3 and col in (0, 2)) or (storefront and y == 1 and col != 1))
                side_column = night and col == 0 and bay % 2 == 0
                if window and not side_column:
                    place("dark_oak_planks", x, y)
                    glass = "iron_bars" if bay == 0 and y == 1 and not night else "glass"
                    place(wall, x, y, start=(1, 1, -1), end=(15, 15, 0), north=glass)
                    place("smooth_stone", x, y, start=(0, 0, -2), end=(16, 2, 0))
                elif storefront and col == 1:
                    door = "spruce_door_top" if y else "spruce_door_bottom"
                    place("dark_oak_planks", x, y, north=door)
                else:
                    place(material if y else "polished_deepslate", x, y)
            place("deepslate_tiles", x, 5, start=(0, 3, -3), end=(16, 8, 16))
            place("smooth_stone", x, 5, start=(0, 0, -5), end=(16, 3, 16))

    for x in range(-1, 25):
        for z in range(-4, 1):
            if z >= -1:
                place("smooth_stone", x, -1, z, start=(0, 8, 0))
            else:
                road = "cobblestone" if (x + z * 3) % 7 in (2, 3) else "stone"
                place(road, x, -1, z, start=(0, 5, 0), end=(16, 14, 16))
    if night:
        for x in range(8, 12):
            place("smooth_stone", x, 5, start=(0, 8, -3), end=(16, 12, 16))
            place("stone_bricks", x, 5, start=(0, 12, 0), end=(16, 16, 16))
    else:
        place("crafting_table_side", 19, 0, -2, north="crafting_table_front", up="crafting_table_top")


def scene_sheet(tiles, models, skin, lantern):
    tiles["lantern"] = tiles["lantern"].crop((0, 0, 16, 16))
    day = SignPreview(tiles.copy())
    night = SignPreview(tiles.copy(), ambient=0.62)
    add_facades(day, night=False)
    add_facades(night, night=True)
    for bay, sign in enumerate(SIGNS[6:]):
        day.add_sign(sign, models, bay * 4 + (sign.size[0] == 32 and bay % 2), 2, back=0)
    for index, sign in enumerate(SIGNS[:6]):
        if sign.vertical:
            night.add_sign(sign, models, index * 8, 2, back=0)
        else:
            night.add_sign(sign, models, (index - 3) * 8 + 4, 2, back=0)
    for x in (3, 11, 19):
        for element in lantern["elements"]:
            night.add(element, {"lantern": "lantern"}, (-16 * (x + 1), 0, -31))
    PLAQUES["add_steve"](day, skin)

    panels = [mesh.render(162, 17, 3.45) for mesh in (day, night)]
    sheet = Image.new("RGB", (max(panel.width for panel in panels) + 60,
                              sum(panel.height for panel in panels) + 166), "#23282a")
    draw = ImageDraw.Draw(sheet)
    label(draw, (30, 17), "C5   /   CITY STOREFRONTS", 30)
    label(draw, (31, 55), "Minecraft 26.3 blocks and Steve at the same scale as the signs", 16, "#b4c1bc")
    y = 92
    for panel, caption, background in zip(
        panels, ("Painted wood, enamel and metal", "Neon at dusk"), ("#454e50", "#29323a")
    ):
        draw.rectangle((24, y, sheet.width - 25, y + panel.height + 22), fill=background)
        label(draw, (35, y + 6), caption, 17)
        sheet.paste(panel, (30, y + 19), panel)
        y += panel.height + 35
    return sheet


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--vanilla-jar", type=Path, default=CLIENT_JAR,
                        help="Minecraft 26.3 client jar used for previews")
    args = parser.parse_args()
    textures, models, icons = build()
    vanilla, skin = PLAQUES["vanilla_art"](args.vanilla_jar)
    with ZipFile(args.vanilla_jar) as jar:
        lantern = json.loads(jar.read("assets/minecraft/models/block/template_lantern.json"))
        for tile in ("lantern", "stone"):
            with Image.open(BytesIO(jar.read(f"assets/minecraft/textures/block/{tile}.png"))) as source:
                vanilla[tile] = source.convert("RGBA")
    tiles = {**vanilla, **{name: image.convert("RGBA") for name, image in textures.items()}}
    preview = ROOT / "_preview"
    preview.mkdir(exist_ok=True)
    contact_sheet(tiles, models, icons).save(preview / "gap_c5.png")
    scene_sheet(tiles, models, skin, lantern).save(preview / "gap_c5_scene.png")
    write_assets(textures, models, icons)


if __name__ == "__main__":
    main()
