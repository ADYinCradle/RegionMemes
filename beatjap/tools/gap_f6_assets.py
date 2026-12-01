"""Generate the F6 camouflage blocks and previews using the Minecraft 26.3 client jar."""

import json
import os
import random
import runpy
from argparse import ArgumentParser
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageColor, ImageDraw


TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
ASSETS = ROOT / "beatjap/src/main/resources/assets/beatjap"
PREVIEWS = ROOT / "_preview"
CLIENT_JAR = (Path(os.environ.get("GRADLE_USER_HOME", Path.home() / ".gradle"))
              / "caches/neoformruntime/artifacts/minecraft_26.3_client.jar")
ROOF = runpy.run_path(str(TOOLS / "farm_roof_assets.py"))
Preview, Vanilla = ROOF["Preview"], ROOF["Vanilla"]
put_json, save_png = ROOF["put_json"], ROOF["save_png"]
label, paste, panel = ROOF["label"], ROOF["paste"], ROOF["panel"]
vanilla_model = ROOF["vanilla_model"]

SIDES = ("north", "south", "west", "east")
FULL = (0, 0, 16, 16)
PATTERNS = range(3)
NEAREST = Image.Resampling.NEAREST


@dataclass(frozen=True)
class Spec:
    name: str
    zh: str
    en: str
    swatch: str
    disguises: tuple[str, ...] = ()

    @property
    def id(self):
        return "f6_" + self.name


SPECS = (
    Spec("camouflage_net_flat", "伪装网（平铺）", "Flat Camouflage Net", "f6_net_0"),
    Spec("camouflage_net_hanging", "伪装网（垂挂）", "Hanging Camouflage Net", "f6_net_0"),
    Spec("camouflage_turf_roof", "伪装草皮顶", "Camouflage Turf Roof", "f6_turf_0"),
    Spec("camouflage_shrub", "灌木伪装块", "Camouflage Shrub", "f6_shrub_0"),
    Spec("lookout_slit", "暗哨观察缝块", "Concealed Lookout Slit", "f6_lookout_earth"),
    Spec("hatch_stove", "地道伪装口（灶台）", "Tunnel Hatch (Stove)", "yard_stove_clay",
         ("yard_earthen_stove",)),
    Spec("hatch_well", "地道伪装口（井壁）", "Tunnel Hatch (Well Wall)", "yard_well_masonry",
         ("yard_stone_well",)),
    Spec("hatch_firewood", "地道伪装口（柴垛）", "Tunnel Hatch (Firewood Stack)",
         "r4_yard_firewood_stack_bark", ("r4_yard_firewood_stack",)),
    Spec("hatch_haystack", "地道伪装口（草垛）", "Tunnel Hatch (Haystack)", "r4_yard_straw_pile_top",
         ("r4_yard_straw_pile", "r4_yard_straw_pile_2")),
)

FOLIAGE = (
    (".##.", "####", ".###", "..#."),
    ("..##.", ".####", "###..", ".#..."),
    (".#..", "####", "###."),
    ("##...", ".####", "..###", "...#."),
)


def stamp(tile, x, y, rows, color, *, wrap=True):
    for dy, row in enumerate(rows):
        for dx, pixel in enumerate(row):
            if pixel == "#":
                target = x + dx, y + dy
                if wrap:
                    tile.putpixel((target[0] % 16, target[1] % 16), color)
                elif 1 <= target[0] < 15 and 1 <= target[1] < 15:
                    tile.putpixel(target, color)


def patches(seed, palette, count=23):
    rng = random.Random(seed)
    tile = Image.new("RGBA", (16, 16), palette[0])
    colors = [ImageColor.getcolor(color, "RGBA") for color in palette[1:]]
    for _ in range(count):
        x, y = rng.randrange(16), rng.randrange(16)
        stamp(tile, x, y, rng.choice(FOLIAGE), rng.choice(colors))
    return tile


def net_tile(index):
    tile = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(tile)
    # Two strands meet at every knot. The second texel bridges the diagonal of
    # each cord so the weave reads as connected at canopy height.
    for y in range(16):
        for x in range(16):
            a, b = (x + y + 2) % 8, (x - y + 2) % 8
            if a == b == 0:
                draw.point((x, y), fill="#988464")
            elif a == 0 or b == 0:
                draw.point((x, y), fill="#75654c" if a == 0 else "#857352")
            elif a == 1 or b == 1:
                draw.point((x, y), fill="#665c47")
    leaves = [ImageColor.getcolor(color, "RGBA") for color in
              ("#566239", "#697848", "#7d8850", "#4b5735", "#898255")]
    rng = random.Random(6160 + index)
    # These strips wrap across tiles. Only the interior bundles change by variant.
    positions = ((-2, 2), (6, -2), (0, 11), (12, 9))
    for i, (x, y) in enumerate(positions):
        stamp(tile, x, y, FOLIAGE[i], leaves[i])
    for i, (x, y) in enumerate(((3, 2), (9, 3), (4, 7), (8, 10), (3, 12), (10, 6))):
        x += rng.choice((-1, 0, 1))
        stamp(tile, x, y, rng.choice(FOLIAGE), leaves[(i + index) % 5], wrap=False)
        stamp(tile, x + 1, y + 1, ("##", ".#"), leaves[(i + index + 1) % 5], wrap=False)
    return tile


def textures():
    tiles = {}
    for index in PATTERNS:
        tiles[f"f6_net_{index}"] = net_tile(index)
        tiles[f"f6_turf_{index}"] = patches(
            6220 + index, ("#64783e", "#566a37", "#708247", "#78864a", "#4d6334"), 32)
        tiles[f"f6_shrub_{index}"] = patches(
            6240 + index, ("#546638", "#435633", "#758646", "#667941", "#5b7238"), 28)

    soil = patches(6230, ("#795e45", "#866b4d", "#715740", "#927656"), 30)
    draw = ImageDraw.Draw(soil)
    fringe = (3, 2, 2, 3, 4, 3, 2, 3, 3, 2, 2, 3, 2, 2, 3, 3)
    colors = ("#687d41", "#65763d", "#738345", "#5a7039")
    for x, length in enumerate(fringe):
        draw.line((x, 0, x, length - 1), fill=colors[(x // 2 + x // 5) % len(colors)])
        draw.point((x, length - 1), fill="#4d6033")
    tiles["f6_turf_side"] = soil

    skirt = patches(6245, ("#536436", "#425432", "#657941", "#718249"), 26)
    pixels = skirt.load()
    edge = (9, 10, 11, 9, 10, 10, 11, 10, 9, 10, 11, 9, 10, 9, 11, 9)
    for x, end in enumerate(edge):
        for y in range(end, 16):
            pixels[x, y] = (0, 0, 0, 0)
    tiles["f6_shrub_skirt"] = skirt
    tiles["f6_lookout_earth"] = patches(
        6260, ("#90765b", "#80674f", "#998065", "#a58969"), 27)
    return tiles


def face(slot, uv=FULL, rotation=0):
    return {"texture": "#" + slot, "uv": uv, **({"rotation": rotation} if rotation else {})}


def cuboid(start, end, slot, **overrides):
    x0, y0, z0 = start
    x1, y1, z1 = end
    return {"from": start, "to": end, "faces": {
        "north": face(slot, (16 - x1, 16 - y1, 16 - x0, 16 - y0)),
        "south": face(slot, (x0, 16 - y1, x1, 16 - y0)),
        "west": face(slot, (z0, 16 - y1, z1, 16 - y0)),
        "east": face(slot, (16 - z1, 16 - y1, 16 - z0, 16 - y0)),
        "up": face(slot, (x0, z0, x1, z1)),
        "down": face(slot, (x0, 16 - z1, x1, 16 - z0)),
        **overrides,
    }}


def block_model(particle, slots, elements, **settings):
    return {"parent": "minecraft:block/block", "textures": {"particle": "#" + particle, **slots},
            "elements": elements, **settings}


def net_model(tile, hanging):
    if hanging:
        element = {"from": (0, 0, 1), "to": (16, 16, 1), "faces": {
            "north": face("net", (16, 0, 0, 16)), "south": face("net"),
        }}
    else:
        element = {"from": (0, 15, 0), "to": (16, 15, 16), "faces": {
            "up": face("net"), "down": face("net", (0, 16, 16, 0)),
        }}
    return block_model("net", {"net": f"beatjap:block/{tile}"}, [element], ambientocclusion=False)


def turf_model(tile):
    side = face("side", (0, 0, 16, 5))
    element = cuboid((0, 0, 0), (16, 5, 16), "cover",
                     **dict.fromkeys(SIDES, side), down=face("dirt"))
    element["faces"]["down"]["cullface"] = "down"
    return block_model("cover", {"cover": f"beatjap:block/{tile}",
                                 "side": "beatjap:block/f6_turf_side",
                                 "dirt": "minecraft:block/dirt"}, [element])


def shrub_model(tile):
    # A low azalea-like leafy skirt and one raised crown over a short woody stem.
    skirt = face("skirt", (0, 0, 16, 11))
    broad = cuboid((0, 2, 0), (16, 10, 16), "leaf", **dict.fromkeys(SIDES, skirt),
                   down=face("skirt", (0, 0, 16, 16)))
    crown = cuboid((2, 10, 3), (12, 13, 13), "leaf")
    stem = cuboid((7, 0, 7), (9, 6, 9), "stem")
    return block_model("leaf", {"leaf": f"beatjap:block/{tile}",
                                "skirt": "beatjap:block/f6_shrub_skirt",
                                "stem": "minecraft:block/spruce_log"}, [broad, crown, stem])


def lookout_model():
    # An actual opening through the earth with old timber on the inside of the reveal.
    lower = cuboid((0, 0, 0), (16, 7, 16), "earth", up=face("lining"))
    upper = cuboid((0, 9, 0), (16, 16, 16), "earth", down=face("lining"))
    west = cuboid((0, 7, 0), (2, 9, 16), "earth", east=face("lining", (0, 7, 16, 9)))
    east = cuboid((14, 7, 0), (16, 9, 16), "earth", west=face("lining", (0, 7, 16, 9)))
    return block_model("earth", {"earth": "beatjap:block/f6_lookout_earth",
                                 "lining": "minecraft:block/dark_oak_planks"},
                       [lower, upper, west, east])


def read_block(path):
    return json.loads((ASSETS / (path + ".json")).read_text(encoding="utf-8"))


def hatch_rim(material):
    # The center and underside remain empty so the structure's shaft can show through.
    return [
        cuboid((1, 0, 1), (15, 2, 2), material),
        cuboid((1, 0, 2), (3, 2, 13), material),
        cuboid((13, 0, 2), (15, 2, 13), material),
    ]


def open_hatch(spec, source, parent):
    if spec.name == "hatch_well":
        # Keep the original stone ring and windlass. The tray is lifted and the bucket raised.
        parts = deepcopy(parent["elements"])
        parts = [part for part in parts if part["faces"].get("up", {}).get("texture") != "#well_water"]
        for part in parts:
            front = part["faces"].get("north", {}).get("texture")
            if front == "#well_bucket":
                for corner in ("from", "to"):
                    part[corner][1] += 5
            elif front == "#rope" and part["from"][1] == 9:
                part["from"][1] = 13.75
        parts.append(cuboid((4, 0.5, 10.5), (12, 8.5, 12), "timber",
                             south=face("well_water", (4, 4, 12, 12))))
    elif spec.name == "hatch_stove":
        parts = hatch_rim("stove_clay") + [
            cuboid((1, 0, 13), (15, 14, 14.5), "stove_clay",
                   north=face("stove_top", (1, 1, 15, 15)),
                   south=face("stove_top", (1, 1, 15, 15), 180)),
            cuboid((4.5, 3.5, 14.5), (11.5, 10.5, 15.4), "stove_lid"),
            cuboid((6.5, 6.5, 15.4), (9.5, 7.5, 16), "timber"),
        ]
    elif spec.name == "hatch_firewood":
        parts = hatch_rim("bark") + [
            cuboid((0.75, 0, 13), (15.25, 14.5, 16), "bark",
                   south=face("bark", FULL, 90), north=face("bark", FULL, 90),
                   east=face("ends", (0, 0, 4, 16)), west=face("ends", (12, 0, 16, 16))),
            cuboid((1, 0, 12), (15, 5.75, 13), "bark",
                   north=face("ends", (0, 8, 16, 16))),
        ]
    else:
        parts = hatch_rim("side") + [
            cuboid((0.5, 0, 13), (15.5, 14, 16), "side", south=face("top"), north=face("top")),
            cuboid((0.75, 1, 12), (10.75, 13, 13), "side", north=face("top")),
        ]
    return {"parent": "beatjap:block/" + source, "elements": parts}


def beatjap_model(name, **rotation):
    return {"model": "beatjap:block/" + name, **rotation}


def block_assets(vanilla):
    models, states, sources = {}, {}, {}
    facings = vanilla.json("blockstates/loom")["variants"]
    turns = vanilla.json("blockstates/dirt_path")["variants"][""]
    trapdoor = read_block("blockstates/tunnel_hatch")["variants"]
    builders = {
        "camouflage_net_flat": (lambda tile: net_model(tile, False), "net"),
        "camouflage_net_hanging": (lambda tile: net_model(tile, True), "net"),
        "camouflage_turf_roof": (turf_model, "turf"),
        "camouflage_shrub": (shrub_model, "shrub"),
    }
    for spec in SPECS:
        if spec.disguises:
            closed, opened = [], []
            for index, source in enumerate(spec.disguises):
                model = sources[source] = read_block("models/block/" + source)
                name = spec.id + ("_2" if index else "")
                open_name = spec.id + "_open" + ("_2" if index else "")
                models[name] = {"parent": "beatjap:block/" + source}
                models[open_name] = open_hatch(spec, source, model)
                closed.append(name)
                opened.append(open_name)
            variants = {}
            for key in trapdoor:
                # Reuse all tunnel_hatch state keys and hinge directions. The decor stays
                # upright in either half, so only the corresponding closed yaw is needed.
                closed_key = key.replace("open=true", "open=false")
                yaw = {key: val for key, val in trapdoor[closed_key].items() if key == "y"}
                choices = [beatjap_model(name, **yaw) for name in
                           (opened if key.endswith("open=true") else closed)]
                variants[key] = choices if len(choices) > 1 else choices[0]
        elif spec.name == "lookout_slit":
            models[spec.id] = lookout_model()
            variants = {key: {**config, **beatjap_model(spec.id)} for key, config in facings.items()}
        else:
            build, material = builders[spec.name]
            names = [spec.id + (f"_{index + 1}" if index else "") for index in PATTERNS]
            for index, name in enumerate(names):
                models[name] = build(f"f6_{material}_{index}")
            if spec.name == "camouflage_net_hanging":
                variants = {key: [{**config, **beatjap_model(name)} for name in names]
                            for key, config in facings.items()}
            elif spec.name == "camouflage_net_flat":
                variants = {"": [beatjap_model(name) for name in names]}
            else:
                variants = {"": [{**turn, **beatjap_model(name)} for name in names for turn in turns]}
        states[spec.id] = {"variants": variants}
    return models, states, sources


def placement(states, name, facing="south", *, pattern=0, opened=False):
    variants = states["f6_" + name]["variants"]
    key = f"facing={facing}"
    if name.startswith("hatch_"):
        key += ",half=bottom,open=" + str(opened).lower()
    choice = variants.get(key, variants.get(""))
    return choice[pattern % len(choice)] if isinstance(choice, list) else choice


def preview_renderer(vanilla, models, sources, tiles):
    sources["farm_blue_bricks"] = read_block("models/block/farm_blue_bricks")
    preview = Preview(vanilla, {**models, **sources}, tiles)
    for model in sources.values():
        for texture in model.get("textures", {}).values():
            if texture.startswith("beatjap:block/"):
                path = ASSETS / f"textures/{texture.removeprefix('beatjap:')}.png"
                with Image.open(path) as tile:
                    preview.textures[texture] = tile.convert("RGBA")
    return preview


def open_on_shaft(config):
    lining = beatjap_model("farm_blue_bricks")
    return [(config, (0, 0, 0)),
            (lining, (0, -1, -1)), (lining, (1, -1, 0)),
            (vanilla_model("ladder"), (0, -1, -0.94))]


def contact_sheet(preview, states, icons):
    sheet = Image.new("RGB", (1616, 822), ROOF["BG"])
    draw = ImageDraw.Draw(sheet)
    label(draw, "F6  /  Camouflage", (24, 18), 29)
    label(draw, "16 x 16 materials and inventory sprites", (1592, 27), 15, ROOF["MUTED"], "rt")
    for index, spec in enumerate(SPECS):
        x, y = 24 + index % 3 * 528, 61 + index // 3 * 250
        panel(draw, (x, y, x + 511, y + 236))
        label(draw, spec.en, (x + 13, y + 12), 19)
        paste(sheet, icons[spec.id].resize((36, 36), NEAREST), (x + 460, y + 6))
        draw.rectangle((x + 14, y + 66, x + 109, y + 161), fill="#5e6456")
        vertical = spec.name in ("camouflage_net_hanging", "lookout_slit")
        tiled = []
        rng = random.Random(6320 + index)
        for row in range(3):
            for col in range(3):
                pattern = rng.randrange(12)
                config = placement(states, spec.name, pattern=pattern)
                slots = preview.model(config["model"])["textures"]
                tile = "beatjap:block/" + spec.swatch
                if spec.name.startswith("camouflage_"):
                    material = next(slot for slot in ("net", "cover", "leaf") if slot in slots)
                    tile = slots[material]
                swatch = preview.texture(tile)
                if "cover" in slots or "leaf" in slots:
                    swatch = swatch.rotate(-config.get("y", 0))
                swatch = swatch.resize((32, 32), NEAREST)
                paste(sheet, swatch, (x + 14 + col * 32, y + 66 + row * 32))
                tiled.append((config, (col, 2 - row, 0) if vertical else (col, 0, row)))
        label(draw, "3 x 3 material", (x + 14, y + 178), 13, ROOF["MUTED"])
        base = placement(states, spec.name)
        if spec.disguises:
            open_config = placement(states, spec.name, opened=True)
            for offset, title, blocks, pitch in ((118, "Closed", [(base, (0, 0, 0))], 35),
                                                 (244, "Open", open_on_shaft(open_config), 49),
                                                 (370, "3 x 3 blocks", tiled, 38)):
                paste(sheet, preview.render(blocks, (126, 129), pitch=pitch), (x + offset, y + 47))
                label(draw, title, (x + offset + 63, y + 184), 13, ROOF["MUTED"], "mt")
        else:
            paste(sheet, preview.render([(base, (0, 0, 0))], (164, 156)), (x + 121, y + 43))
            paste(sheet, preview.render(tiled, (211, 155)), (x + 287, y + 43))
            label(draw, "Placed block", (x + 203, y + 205), 13, ROOF["MUTED"], "mt")
            label(draw, "3 x 3 blocks", (x + 392, y + 205), 13, ROOF["MUTED"], "mt")
    return sheet


def scene_sheet(preview, states):
    ROOF["preview_grass"](preview)
    blocks = []

    def vanilla(name, px, py, pz, **rotation):
        blocks.append((vanilla_model(name, **rotation), (px, py, pz)))

    def place(name, x, y, z, **state):
        blocks.append((placement(states, name, **state), (x, y, z)))

    rng = random.Random(6380)
    for z in range(6):
        for x in range(10):
            if (x, z) == (6, 5):
                continue
            if x <= 1 or (z, x) in ((0, 2), (0, 3), (2, 2), (5, 9)):
                blocks.append(({"model": "preview:block/grass"}, (x, -1, z)))
            else:
                surface = rng.choices(("dirt_path", "packed_mud", "coarse_dirt"), (6, 3, 1))[0]
                vanilla(surface, x, -1, z)

    # A low earthen wall, with sod laid over the roof and bushes continuing the greenery.
    for x in range(3):
        for z in range(3):
            if (x, z) == (1, 2):
                place("lookout_slit", x, 0, z)
            else:
                vanilla("packed_mud", x, 0, z)
            place("camouflage_turf_roof", x, 1, z, pattern=rng.randrange(12))
    for x, z in ((0, 0), (1, 0), (2, 0), (0, 1), (2, 1), (0, 2)):
        place("camouflage_shrub", x, 1.3125, z, pattern=rng.randrange(12))
    place("camouflage_shrub", 0, 0, 3, pattern=2)
    vanilla("spruce_log", 2, 0, 3, x=90)

    # The woven canopy uses original fence posts so its scale is easy to read.
    for x, z in ((3, 0), (5, 0), (3, 2), (5, 2)):
        vanilla("spruce_fence_post", x, 0, z)
        vanilla("spruce_fence_post", x, 1, z)
    for x in range(3, 6):
        for z in range(3):
            place("camouflage_net_flat", x, 1, z, pattern=rng.randrange(3))
    for x in range(3, 6):
        place("camouflage_net_hanging", x, 0, 0, facing="north", pattern=rng.randrange(3))
    blocks.append((beatjap_model("r4_yard_firewood_stack", y=180), (4, 0, 1)))
    place("hatch_firewood", 4, 0, 2)

    # Open-sided farmyard kitchen with original stone, wood and brick around the prop.
    for x in range(6, 10):
        vanilla("stone_bricks" if x % 2 else "mossy_stone_bricks", x, 0, 0)
        vanilla("spruce_planks", x, 1, 0)
        vanilla("deepslate_tile_slab", x, 2, 0)
    for z in (1, 2):
        vanilla("stone_bricks", 9, 0, z)
        vanilla("spruce_log", 9, 1, z, x=90)
        vanilla("deepslate_tile_slab", 9, 2, z)
    vanilla("bricks", 9, 2.5, 0)
    vanilla("smooth_stone_slab", 8, 0, 2)
    place("hatch_stove", 7, 0, 1)
    place("hatch_haystack", 8, 0, 3, pattern=1)
    place("hatch_well", 8, 0, 5)
    blocks.append((ROOF["add_steve"](preview), (3.15, 0, 4.2)))

    # Cut away the front wall of the demonstration shaft to show the three courses and ladder.
    place("hatch_firewood", 6, 0, 5, opened=True)
    for y in (-3, -2, -1):
        for x, z in ((5, 5), (7, 5), (6, 4)):
            blocks.append((beatjap_model("farm_blue_bricks"), (x, y, z)))
        vanilla("ladder", 6, y, 4.065)
    for x in range(5, 8):
        blocks.append((beatjap_model("farm_blue_bricks"), (x, -4, 5)))
    sheet = Image.new("RGB", (1440, 905), "#e7dfcc")
    draw = ImageDraw.Draw(sheet)
    label(draw, "A concealed farmyard", (35, 22), 33, "#2c342d")
    label(draw, "Sod roof and lookout  ·  woven canopy  ·  tunnel entrance", (37, 66), 16, "#51594a")
    paste(sheet, preview.render(blocks, (1380, 781), yaw=-29, pitch=30, margin=8), (30, 93))
    return sheet


def write_assets(models, states, tiles, icons):
    for name, model in models.items():
        put_json(ASSETS / f"models/block/{name}.json", model)
    for name, state in states.items():
        put_json(ASSETS / f"blockstates/{name}.json", state)
        put_json(ASSETS / f"models/item/{name}.json",
                 {"parent": "minecraft:item/generated", "textures": {"layer0": "beatjap:item/" + name}})
        put_json(ASSETS / f"items/{name}.json",
                 {"model": {"type": "minecraft:model", "model": "beatjap:item/" + name}})
        save_png(ASSETS / f"textures/item/{name}.png", icons[name])
    for name, tile in tiles.items():
        save_png(ASSETS / f"textures/block/{name}.png", tile)
    path = ROOT / "_lang_fragment.json"
    lang = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for locale, field in (("zh_cn", "zh"), ("en_us", "en")):
        lang.setdefault(locale, {}).update({f"block.beatjap.{spec.id}": getattr(spec, field) for spec in SPECS})
    put_json(path, lang)


def main(client_jar):
    tiles = textures()
    with ZipFile(client_jar) as jar:
        vanilla = Vanilla(jar)
        models, states, sources = block_assets(vanilla)
        preview = preview_renderer(vanilla, models, sources, tiles)
        views = {"camouflage_net_flat": {"yaw": -36, "pitch": 55},
                 "camouflage_net_hanging": {"yaw": -20, "pitch": 16}}
        icons = {spec.id: preview.render([(placement(states, spec.name), (0, 0, 0))],
                                         (16, 16), margin=1, **views.get(spec.name, {}))
                 for spec in SPECS}
        sheet = contact_sheet(preview, states, icons)
        scene = scene_sheet(preview, states)
    write_assets(models, states, tiles, icons)
    save_png(PREVIEWS / "gap_f6.png", sheet)
    save_png(PREVIEWS / "gap_f6_scene.png", scene)
    print(f"Generated {len(states)} F6 blocks, {len(models)} block models, and two previews.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR,
                        help="Path to the local Minecraft 26.3 client jar.")
    main(parser.parse_args().client_jar)
