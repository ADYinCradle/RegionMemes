"""Generate the E5 industrial blocks, item sprites, and Minecraft 26.3 previews."""

import json
import math
import random
from argparse import ArgumentParser
from dataclasses import dataclass
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont, ImageOps


MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjap"
PREVIEW = MOD.parent / "_preview"
CLIENT = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
SIDES = ("north", "east", "south", "west")
FACES = (*SIDES, "up", "down")
FULL = (0, 0, 16, 16)
NEAREST = Image.Resampling.NEAREST


def vanilla(jar, path):
    return json.loads(jar.read(f"assets/minecraft/{path}.json"))


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def block_model(name):
    return f"beatjap:block/e5_{name}"


def flecks(seed, colors, count=32, streak=3):
    """Paint sparse, wrapping clusters over one base color."""
    rng = random.Random(seed)
    image = Image.new("RGB", (16, 16), colors[1])
    draw = ImageDraw.Draw(image)
    for _ in range(count):
        x, y = rng.randrange(16), rng.randrange(16)
        color = rng.choice((colors[0], colors[2]))
        for dx in range(rng.randint(1, streak)):
            draw.point(((x + dx) % 16, y), fill=color)
        if rng.randrange(4) == 0:
            draw.point(((x + 1) % 16, (y + 1) % 16), fill=color)
    return image


def chimney_tiles():
    # Each course keeps its joint positions across all three state variants.
    palettes = (
        ("#865445", "#a26652", "#b37860", "#713f36"),
        ("#814e42", "#9b614f", "#ad7059", "#724638"),
        ("#8b5548", "#aa6c58", "#b87b64", "#78463c"),
    )
    result = {}
    for index in range(3):
        rng = random.Random(5021 + index)
        image = Image.new("RGB", (16, 16), "#817269")
        draw = ImageDraw.Draw(image)
        for course, offset in enumerate((0, 4, 0, 4)):
            y = course * 4
            for start in (offset, offset + 8):
                low, base, light, dark = rng.choice(palettes)
                for dy, color in enumerate((light, base, low)):
                    for dx in range(1, 8):
                        draw.point(((start + dx) % 16, y + dy), fill=color)
                nick = rng.randrange(2, 6)
                draw.point(((start + nick) % 16, y + 1), fill=low)
                draw.point(((start + 7) % 16, y + 2), fill=dark)
                draw.point((start % 16, y + 2), fill="#73635a")
        result[f"chimney_brick_{index}"] = image

    crown = flecks(5025, ("#895647", "#a46b55", "#b78065"), 25)
    draw = ImageDraw.Draw(crown)
    for joint in ((3, 3, 12, 3), (3, 12, 12, 12), (3, 4, 3, 11), (12, 4, 12, 11)):
        draw.line(joint, fill="#805b4c")
    for joint in ((8, 0, 8, 3), (0, 7, 3, 7), (12, 8, 15, 8), (6, 12, 6, 15)):
        draw.line(joint, fill="#817269")
    result["chimney_crown"] = crown
    result["chimney_soot"] = flecks(5026, ("#352d2b", "#483831", "#57433b"), 29)
    return result


def pipe_tiles():
    barrel = flecks(5101, ("#46504e", "#545d58", "#636e67"), 20, 3)
    draw = ImageDraw.Draw(barrel)
    draw.line((2, 0, 2, 15), fill="#68736b")
    draw.line((12, 0, 12, 15), fill="#424c49")
    draw.line((4, 3, 4, 6), fill="#606b63")
    draw.line((11, 10, 11, 13), fill="#4b5550")

    flange = Image.new("RGB", (16, 16), "#4c5653")
    draw = ImageDraw.Draw(flange)
    draw.rectangle((0, 1, 15, 11), fill="#626d67")
    draw.line((0, 1, 15, 1), fill="#7c8780")
    draw.line((0, 13, 15, 13), fill="#39423f")
    for x in (3, 11):
        draw.rectangle((x, 5, x + 1, 9), fill="#47524f")
        draw.line((x, 5, x + 1, 5), fill="#848d83")

    socket = Image.new("RGB", (16, 16), "#666f69")
    draw = ImageDraw.Draw(socket)
    draw.line((0, 0, 15, 0), fill="#879087")
    draw.line((0, 15, 15, 15), fill="#404a46")
    draw.rectangle((3, 3, 12, 12), fill="#454e49")
    draw.rectangle((4, 4, 11, 11), fill="#252e2c")
    draw.line((5, 11, 10, 11), fill="#353e39")
    for x, y in ((2, 2), (13, 2), (2, 13), (13, 13)):
        draw.point((x, y), fill="#a0a79a")
    valve = flecks(5104, ("#6d3832", "#944f43", "#ac6553"), 12)
    return {"pipe_body": barrel, "pipe_flange": flange, "pipe_socket": socket, "valve_red": valve}


def machine_tiles():
    iron = flecks(5201, ("#33483c", "#405b49", "#4b6953"), 27)
    cast = flecks(5202, ("#293c34", "#354b40", "#435c4d"), 23)
    steel = flecks(5203, ("#515754", "#666f6a", "#7c8580"), 25)
    rail = Image.new("RGB", (16, 16), "#717a74")
    draw = ImageDraw.Draw(rail)
    draw.rectangle((0, 1, 15, 7), fill="#929c92")
    draw.rectangle((0, 11, 15, 15), fill="#505a56")
    draw.line((1, 6, 9, 6), fill="#a1aa9f")
    draw.line((11, 8, 15, 8), fill="#838e85")

    lathe = iron.copy()
    draw = ImageDraw.Draw(lathe)
    draw.line((0, 0, 15, 0), fill="#567462")
    draw.rectangle((2, 3, 13, 12), fill="#354a3e")
    draw.line((2, 12, 13, 12), fill="#506956")
    draw.rectangle((5, 5, 10, 10), fill="#796748")
    draw.line((5, 5, 10, 5), fill="#b3a168")
    draw.point([(3, 4), (12, 4), (3, 11), (12, 11)], fill="#708076")

    press = iron.copy()
    draw = ImageDraw.Draw(press)
    draw.line((0, 0, 15, 0), fill="#567462")
    draw.rectangle((4, 3, 11, 12), fill="#304438")
    draw.rectangle((6, 5, 9, 10), fill="#9e8b5b")
    draw.line((6, 5, 9, 5), fill="#b7a474")
    draw.point([(1, 3), (14, 3), (1, 12), (14, 12)], fill="#728479")

    brass = Image.new("RGB", (16, 16), "#86724a")
    draw = ImageDraw.Draw(brass)
    draw.rectangle((2, 2, 13, 7), fill="#af9b63")
    draw.rectangle((3, 10, 13, 14), fill="#655538")
    return {"green_iron": iron, "dark_iron": cast, "steel": steel, "machined_rail": rail,
            "lathe_plate": lathe, "press_plate": press, "brass": brass}


def wood_tiles():
    rng = random.Random(5301)
    bench = Image.new("RGB", (16, 16), "#886541")
    draw = ImageDraw.Draw(bench)
    for row, (low, base, high) in enumerate((("#674b33", "#906a43", "#a17c50"),
                                           ("#715237", "#9a744a", "#ad8757"),
                                           ("#684d34", "#8b6842", "#9c764b"),
                                           ("#725439", "#987349", "#ab8252"))):
        y = row * 4
        draw.rectangle((0, y, 15, y + 3), fill=base)
        draw.line((0, y, 15, y), fill=low)
        draw.line((0, y + 1, 15, y + 1), fill=high)
        joint = (8, 4, 12, 5)[row]
        draw.line((joint, y + 1, joint, y + 3), fill=low)
        for _ in range(3):
            x = rng.randrange(16)
            for dx in range(rng.randint(1, 4)):
                draw.point(((x + dx) % 16, y + 2), fill=base if x == joint else low)
    edge = flecks(5302, ("#5a4331", "#745537", "#876644"), 17)
    draw = ImageDraw.Draw(edge)
    draw.line((0, 0, 15, 0), fill="#98754e")
    draw.line((0, 15, 15, 15), fill="#59412e")

    bark = flecks(5303, ("#40382a", "#594734", "#70583d"), 31).transpose(Image.Transpose.TRANSPOSE)
    draw = ImageDraw.Draw(bark)
    for x, y, length, color in ((2, 11, 9, "#70583d"), (4, 3, 9, "#40382a"),
                                (7, 9, 8, "#796145"), (9, 1, 9, "#4b3c2e"),
                                (12, 12, 9, "#6b5239"), (14, 7, 6, "#41392d")):
        for dy in range(length):
            draw.point((x, (y + dy) % 16), fill=color)
    end = Image.new("RGB", (16, 16), "#594735")
    draw = ImageDraw.Draw(end)
    draw.polygon([(2, 1), (13, 1), (14, 3), (14, 13), (12, 14), (1, 14), (1, 3)], fill="#a08056")
    draw.rectangle((3, 3, 12, 12), fill="#8a6a46")
    draw.rectangle((4, 4, 11, 11), fill="#a38657")
    draw.rectangle((6, 6, 9, 10), fill="#8a6c47")
    draw.line((7, 7, 7, 9), fill="#ae8e5a")
    return {"bench_oak": bench, "bench_edge": edge, "log_bark": bark, "log_end": end}


def soil_tile(seed, colors, stones):
    image = flecks(seed, colors[:3], 38, 3)
    draw = ImageDraw.Draw(image)
    for x, y in stones:
        draw.line((x, y, x + 1, y), fill=colors[3])
        draw.point((x, y + 1), fill=colors[0])
    return image


def textures():
    girder = flecks(5401, ("#465455", "#5b6c6b", "#718180"), 17, 4)
    draw = ImageDraw.Draw(girder)
    draw.line((0, 0, 15, 0), fill="#879694")
    draw.line((0, 15, 15, 15), fill="#425050")
    draw.line((0, 2, 9, 2), fill="#687b78")

    joint = Image.new("RGB", (16, 16), "#546463")
    draw = ImageDraw.Draw(joint)
    draw.rectangle((1, 0, 14, 15), fill="#687876")
    draw.line((1, 0, 1, 15), fill="#829290")
    draw.line((14, 0, 14, 15), fill="#424f50")
    for y in (2, 7, 12):
        draw.rectangle((5, y, 10, y + 2), fill="#475555")
        draw.line((5, y, 10, y), fill="#939e96")

    return {
        **chimney_tiles(), **pipe_tiles(), **machine_tiles(), **wood_tiles(),
        "truss_rail": girder, "truss_joint": joint,
        "earth_side": soil_tile(5501, ("#765b46", "#89684e", "#967459", "#9d8065"),
                               ((1, 5), (7, 2), (12, 7), (5, 11), (13, 14))),
        "earth_top": soil_tile(5502, ("#7e654b", "#917456", "#9d7e5f", "#a58a6e"),
                              ((2, 8), (9, 1), (12, 10), (6, 13))),
    }


def face(material, uv=FULL, rotation=0):
    mapping = {"texture": f"#{material}", "uv": uv}
    if rotation:
        mapping["rotation"] = rotation
    return mapping


def box(start, end, material, *, faces=None, omit=(), rotation=None):
    all_faces = {side: face(material) for side in FACES if side not in omit}
    all_faces.update(faces or {})
    element = {"from": start, "to": end, "faces": all_faces}
    if rotation:
        element["rotation"] = rotation
    return element


def model(particle, elements):
    materials = {particle}
    materials.update(side["texture"][1:] for element in elements for side in element["faces"].values())
    return {"parent": "minecraft:block/block", "textures": {
        "particle": f"#{particle}", **{key: block_model(key) for key in sorted(materials)},
    }, "elements": elements}


def chimney(bricks):
    # Rings stack flush. The open flue comes from the four walls, with soot on the inward faces.
    walls = (
        ((0, 0, 0), (16, 16, 4), {"south": face("chimney_soot")}, ()),
        ((0, 0, 12), (16, 16, 16), {"north": face("chimney_soot")}, ()),
        ((0, 0, 4), (4, 16, 12), {"east": face("chimney_soot")}, ("north", "south")),
        ((12, 0, 4), (16, 16, 12), {"west": face("chimney_soot")}, ("north", "south")),
    )
    pieces = []
    for start, end, inside, omit in walls:
        x, _, z = start
        u, _, w = end
        mapped = {
            "up": face("chimney_crown", (x, z, u, w)),
            "down": face("chimney_crown", (x, 16 - w, u, 16 - z)),
            **inside,
        }
        if not omit:
            mapped["west"] = face(bricks, (z, 0, w, 16))
            mapped["east"] = face(bricks, (16 - w, 0, 16 - z, 16))
        else:
            outer = "west" if x == 0 else "east"
            mapped[outer] = face(bricks, (4, 0, 12, 16))
        pieces.append(box(start, end, bricks, faces=mapped, omit=omit))
    return model(bricks, pieces)


def pipe():
    ends = dict.fromkeys(("up", "down"), face("pipe_socket"))
    flange = {**ends, **dict.fromkeys(SIDES, face("pipe_flange", rotation=90))}
    return model("pipe_body", [
        box((5, 0, 5), (11, 14, 11), "pipe_body", faces={"down": ends["down"]}, omit=("up",)),
        box((4, 14, 4), (12, 16, 12), "pipe_flange", faces=flange),
    ])


def elbow():
    body_x = face("pipe_body", rotation=90)
    socket = face("pipe_socket")
    iron = "dark_iron"
    red = "valve_red"
    return model("pipe_body", [
        box((2, 5, 5), (11, 11, 11), "pipe_body",
            faces=dict.fromkeys(("north", "south", "up", "down"), body_x), omit=("west",)),
        box((5, 5, 11), (11, 11, 14), "pipe_body",
            faces={"up": face("pipe_body"), "down": face("pipe_body"),
                   "east": body_x, "west": body_x}, omit=("north", "south")),
        box((0, 4, 4), (2, 12, 12), "pipe_flange",
            faces={"west": socket}),
        box((4, 4, 14), (12, 12, 16), "pipe_flange",
            faces={"south": socket}),
        box((5.5, 11, 5.5), (10.5, 12.5, 10.5), iron),
        box((7.25, 12.5, 7.25), (8.75, 15.5, 8.75), "steel"),
        box((4.25, 14.75, 4), (11.75, 16, 5.25), red),
        box((4.25, 14.75, 10.75), (11.75, 16, 12), red),
        box((4.25, 14.75, 5.25), (5.5, 16, 10.75), red),
        box((10.5, 14.75, 5.25), (11.75, 16, 10.75), red),
        box((5.5, 14.75, 7.5), (10.5, 16, 8.5), red),
    ])


def lathe():
    dark, green, rail = "dark_iron", "green_iron", "machined_rail"
    return model(green, [
        box((0.5, 0, 2), (6, 6, 13), dark),
        box((10.5, 0, 2), (15.5, 6, 13), dark),
        box((0, 6, 1.5), (16, 8.5, 13.5), dark,
            faces={"up": face(rail), "south": face(rail), "north": face(rail)}),
        box((0.5, 8.5, 3), (5.75, 15, 12), green, faces={"south": face("lathe_plate")}),
        box((5.75, 10.5, 5.5), (7.25, 14.5, 9.5), "steel"),
        box((7.25, 12, 7), (11.25, 13, 8), rail),
        box((11.25, 8.5, 4.5), (15.5, 13.75, 10.5), green),
        box((7.5, 8.5, 5.5), (11.25, 10, 13.25), green),
        box((8, 10, 8.5), (10.5, 11.5, 11), "steel"),
        box((8.25, 8.25, 13.25), (10.25, 10.25, 14.5), "brass"),
    ])


def press():
    dark, green, steel = "dark_iron", "green_iron", "steel"
    return model(green, [
        box((2, 0, 2), (14, 2, 15), dark),
        box((3.5, 2, 3), (12.5, 7, 13.5), green),
        box((3.5, 7, 3), (12.5, 19, 7), green),
        box((3, 7, 7), (13, 9.25, 14), steel, faces={"south": face("machined_rail")}),
        box((2.5, 17, 2.5), (13.5, 23, 13.5), green, faces={"south": face("press_plate")}),
        box((6, 11.75, 8.75), (10, 17, 12.75), steel),
        box((13.5, 17.75, 7), (15, 21.75, 11), dark),
        box((14, 15, 8.25), (15.25, 18.5, 9.5), "brass",
            rotation={"origin": (14.625, 18, 8.875), "axis": "x", "angle": -22.5}),
    ])


def bench():
    wood = "bench_edge"
    corners = ((1.5, 2), (12, 2), (1.5, 11.5), (12, 11.5))
    legs = [box((x, 0, z), (x + 2.5, 12, z + 2.5), wood) for x, z in corners]
    return model("bench_oak", [*legs,
        box((4, 4, 2.5), (12, 6, 4), wood),
        box((0, 12, 0.5), (16, 14, 15), wood, faces={"up": face("bench_oak")}),
        # Two loose, decorative steel blanks on the worktop.
        box((2, 14, 4), (12, 15.5, 5.5), "steel", faces={"up": face("machined_rail")}),
        box((5, 14, 9.5), (14, 15.5, 11), "steel", faces={"up": face("machined_rail")}),
    ])


def truss():
    rail, joint = "truss_rail", "truss_joint"
    diagonal = []
    for x, angle in ((4, 45), (12, -45)):
        diagonal.append(box((x - 5.1, 7.25, 7.25), (x + 5.1, 8.75, 8.75), rail,
                            rotation={"origin": (x, 8, 8), "axis": "z", "angle": angle}))
    return model(rail, [
        box((0, 1, 5.5), (16, 4, 10.5), rail),
        box((0, 12, 5.5), (16, 15, 10.5), rail),
        box((0, 4, 6.75), (1.5, 12, 9.25), joint),
        *diagonal,
    ])


def log_frame():
    bark, end = "log_bark", "log_end"
    capped = dict.fromkeys(("up", "down"), face(end))
    across = dict.fromkeys(FACES, face(bark, rotation=90))
    across.update(dict.fromkeys(("west", "east"), face(end)))
    return model(bark, [
        box((0, 0, 10.5), (2.75, 29.5, 15.5), bark, faces=capped),
        box((13.25, 0, 10.5), (16, 29.5, 15.5), bark, faces=capped),
        box((0, 29.5, 10), (16, 32, 16), bark, faces=across),
    ])


@dataclass(frozen=True)
class BlockSpec:
    name: str
    zh: str
    en: str
    swatches: tuple
    models: dict
    variants: dict
    sample: str = ""


def select_variants(jar, template, replacements):
    return {
        key: {**value, "model": block_model(replacements[value["model"].rsplit("/", 1)[-1]])}
        for key, value in vanilla(jar, f"blockstates/{template}")["variants"].items()
    }


def equipment(name, zh, en, swatch, geometry, *, variants=None, sample=""):
    models = {name: geometry}
    return BlockSpec(name, zh, en, (swatch,), models,
                     variants if variants is not None else {"": {"model": block_model(name)}}, sample)


def make_specs(jar):
    def facing(name):
        return select_variants(jar, "anvil", {"anvil": name})

    stack = "brick_chimney_segment"
    bricks = tuple(f"chimney_brick_{i}" for i in range(3))
    stack_pieces = {f"{stack}_{i}": chimney(material) for i, material in enumerate(bricks)}
    shafts = [{"model": block_model(name), "weight": weight}
              for name, weight in zip(stack_pieces, (4, 3, 3))]
    soil = {"bottom": block_model("earth_side"), "side": block_model("earth_side"),
            "top": block_model("earth_top")}
    stairs, slab = "earth_cover_stairs", "earth_cover_slab"
    stair_names = {f"brick_stairs{suffix}": f"{stairs}{suffix}" for suffix in ("", "_inner", "_outer")}
    slab_names = {"stone_brick_slab": slab, "stone_brick_slab_top": slab + "_top",
                  "stone_bricks": slab + "_double"}
    stair_models = {target: {"parent": vanilla(jar, f"models/block/{source}")["parent"],
                             "textures": soil} for source, target in stair_names.items()}
    slab_models = {slab_names[source]: {"parent": vanilla(jar, f"models/block/{source}")["parent"],
                                       "textures": soil}
                  for source in ("stone_brick_slab", "stone_brick_slab_top")}
    slab_models[slab + "_double"] = {"parent": "minecraft:block/cube_bottom_top", "textures": soil}
    run = "steam_pipe_straight"
    return (
        BlockSpec(stack, "砖烟囱段", "Brick Chimney Segment", bricks, stack_pieces, {"": shafts}),
        equipment(run, "蒸汽管（直）", "Straight Steam Pipe", "pipe_body", pipe(),
                  variants=select_variants(jar, "oak_log", {"oak_log": run, "oak_log_horizontal": run}),
                  sample="axis=x"),
        equipment("steam_pipe_valve_elbow", "蒸汽管（阀门弯头）", "Steam Pipe Valve Elbow",
                  "pipe_flange", elbow(), variants=facing("steam_pipe_valve_elbow"), sample="facing=south"),
        equipment("lathe", "车床", "Lathe", "green_iron", lathe(),
                  variants=facing("lathe"), sample="facing=south"),
        equipment("punch_press", "冲床", "Punch Press", "dark_iron", press(),
                  variants=facing("punch_press"), sample="facing=south"),
        equipment("assembly_bench", "装配台", "Assembly Bench", "bench_oak", bench(),
                  variants=facing("assembly_bench"), sample="facing=south"),
        equipment("gantry_truss", "龙门吊钢桁架", "Steel Gantry Truss", "truss_rail", truss(),
                  variants=facing("gantry_truss"), sample="facing=south"),
        equipment("log_door_frame", "防空壕圆木门框", "Log Shelter Door Frame", "log_bark", log_frame(),
                  variants=facing("log_door_frame"), sample="facing=south"),
        BlockSpec(stairs, "覆土坡", "Earth-Covered Slope", ("earth_side",), stair_models,
                  select_variants(jar, "brick_stairs", stair_names), "facing=west,half=bottom,shape=straight"),
        BlockSpec(slab, "覆土坡台阶", "Earth-Covered Slab", ("earth_top",), slab_models,
                  select_variants(jar, "stone_brick_slab", slab_names), "type=bottom"),
    )


# Reuse the in-repo Pillow rasterizer and its UV-mapped vanilla player for both previews.
_preview = run_path(str(MOD / "tools/farm_door_assets.py"))
Face, Stage = _preview["Face"], _preview["Stage"]
face_corners, render = _preview["face_corners"], _preview["render"]
vanilla_image, steve = _preview["vanilla_image"], _preview["steve"]
LIGHT = _preview["FACE_LIGHT"]
NORMAL = {"north": (0, 0, -1), "east": (1, 0, 0), "south": (0, 0, 1),
          "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}


def vanilla_ref(name):
    return name if ":" in name else f"minecraft:{name}"


class Resources:
    def __init__(self, jar, specs, tiles):
        self.jar = jar
        self.models = {block_model(name): geometry for spec in specs for name, geometry in spec.models.items()}
        self.tiles = {block_model(name): tile.convert("RGBA") for name, tile in tiles.items()}
        self.resolved = {}

    def model(self, name):
        name = vanilla_ref(name)
        if name not in self.resolved:
            if name not in self.models:
                self.models[name] = vanilla(self.jar, f"models/{name.partition(':')[2]}")
            child = self.models[name]
            parent_parts, parent_textures = self.model(child["parent"]) if "parent" in child else ((), {})
            self.resolved[name] = (child.get("elements", parent_parts),
                                   {**parent_textures, **child.get("textures", {})})
        return self.resolved[name]

    def tile(self, name):
        name = vanilla_ref(name)
        if name not in self.tiles:
            tile = vanilla_image(self.jar, name.partition(":")[2])
            # Model tinting in the workshop scene uses one temperate biome palette.
            if name.endswith(("/grass_block_top", "/grass_block_side_overlay")):
                tint = ImageOps.colorize(tile.convert("L"), "#283819", "#9dbf63").convert("RGBA")
                tint.putalpha(tile.getchannel("A"))
                tile = tint
            self.tiles[name] = tile
        return self.tiles[name]


def automatic_uv(side, start, end):
    x, y, z = start
    u, v, w = end
    return {
        "north": (16 - u, 16 - v, 16 - x, 16 - y),
        "south": (x, 16 - v, u, 16 - y),
        "west": (z, 16 - v, w, 16 - y),
        "east": (16 - w, 16 - v, 16 - z, 16 - y),
        "up": (x, z, u, w), "down": (x, 16 - w, u, 16 - z),
    }[side]


def rotate(point, origin, axis, angle):
    x, y, z = (p - o for p, o in zip(point, origin))
    sin, cos = math.sin(math.radians(angle)), math.cos(math.radians(angle))
    if axis == "x":
        y, z = cos * y - sin * z, sin * y + cos * z
    elif axis == "y":
        x, z = cos * x + sin * z, -sin * x + cos * z
    else:
        x, y = cos * x - sin * y, sin * x + cos * y
    return tuple(p + o for p, o in zip((x, y, z), origin))


def variant_turn(point, entry, origin=(8, 8, 8)):
    for axis in ("x", "y"):
        if entry.get(axis):
            point = rotate(point, origin, axis, -entry[axis])
    return point


def face_direction(point):
    return max(NORMAL, key=lambda side: sum(a * b for a, b in zip(NORMAL[side], point)))


class PreviewStage(Stage):
    def __init__(self, resources):
        self.resources = resources
        self.jar = resources.jar
        self.tiles = resources.tiles
        self.faces = []

    def place(self, entry, x=0, y=0, z=0):
        elements, materials = self.resources.model(entry["model"])
        offset = (16 * x, 16 * y, 16 * z)
        for element in elements:
            start, end = element["from"], element["to"]
            corners = face_corners(start, end)
            turn = element.get("rotation")
            for side, mapping in element["faces"].items():
                material = mapping["texture"]
                while material.startswith("#"):
                    material = materials[material[1:]]
                    if isinstance(material, dict):
                        material = material["sprite"]
                points = corners[side]
                normal = NORMAL[side]
                if turn:
                    points = tuple(rotate(p, turn["origin"], turn["axis"], turn["angle"]) for p in points)
                    normal = rotate(normal, (0, 0, 0), turn["axis"], turn["angle"])

                points = tuple(variant_turn(p, entry) for p in points)
                direction = face_direction(variant_turn(normal, entry, (0, 0, 0)))
                uv = tuple(mapping.get("uv", automatic_uv(side, start, end)))
                rotation = mapping.get("rotation", 0)
                # The terrain templates use Minecraft's world-aligned UVs on rotated faces.
                if entry.get("uvlock") and not turn:
                    points = orient_uv_locked(points, direction)
                    bounds = tuple(tuple(round(select(p[i] for p in points), 6) for i in range(3))
                                   for select in (min, max))
                    uv = automatic_uv(direction, *bounds)
                points = tuple(tuple(a + b for a, b in zip(p, offset)) for p in points)
                if material.endswith("/grass_block_side_overlay"):
                    points = tuple(tuple(a + b * 0.002 for a, b in zip(p, NORMAL[direction])) for p in points)
                self.faces.append(Face(points, self.resources.tile(material), LIGHT[direction], uv, rotation))

    def vanilla_block(self, name, x, y, z):
        self.place({"model": f"minecraft:block/{name}"}, x, y, z)


def orient_uv_locked(points, side):
    a, b, c = points
    fourth = tuple(bi + ci - ai for ai, bi, ci in zip(a, b, c))
    quad = (a, b, c, fourth)
    low, high = (tuple(select(p[i] for p in quad) for i in range(3)) for select in (min, max))
    return face_corners(low, high)[side]


def representative(spec):
    entry = spec.variants[spec.sample]
    return entry[0] if isinstance(entry, list) else entry


def item_icon(resources, spec):
    stage = PreviewStage(resources)
    stage.place(representative(spec))
    key = (255, 0, 255)
    projected = render(stage, (52, 52), key, yaw=45, pitch=30).resize((16, 16), NEAREST)
    icon = projected.convert("RGBA")
    draw = ImageDraw.Draw(icon)
    for y in range(16):
        for x in range(16):
            if projected.getpixel((x, y)) == key:
                draw.point((x, y), fill=(0, 0, 0, 0))
    return icon


def tiled_material(resources, spec):
    panel = Image.new("RGB", (48, 48))
    for y in range(3):
        for x in range(3):
            swatch = spec.swatches[(x + 2 * y) % len(spec.swatches)]
            panel.paste(resources.tile(block_model(swatch)), (16 * x, 16 * y))
    return panel.resize((144, 144), NEAREST)


def repeated_blocks(resources, spec):
    stage = PreviewStage(resources)
    row_variants = spec.variants[spec.sample]
    for j in range(3):
        for i in range(3):
            if isinstance(row_variants, list):
                stage.place(row_variants[(i + 2 * j) % len(row_variants)], i, j, 0)
            else:
                stage.place(row_variants, i, 0, j)
    return stage


BG, CARD, WELL = "#242c2c", "#303a39", "#455250"
LINE, TEXT, MUTED = "#505f5b", "#f3ebda", "#bfc9bb"


def label(draw, position, text, size, fill=TEXT):
    draw.text(position, text, font=ImageFont.load_default(size=size), fill=fill)


def contact_sheet(resources, specs, icons):
    sheet = Image.new("RGB", (1400, 1292), BG)
    draw = ImageDraw.Draw(sheet)
    label(draw, (23, 15), "Beatjap / E5 Industrial Equipment", 30)
    label(draw, (24, 52), "16 x 16 material tiles   /   45 degree block views   /   inventory sprites", 15, MUTED)
    for index, spec in enumerate(specs):
        x, y = 22 + index % 2 * 683, 84 + index // 2 * 195
        draw.rectangle((x, y, x + 672, y + 185), fill=CARD, outline=LINE)
        label(draw, (x + 14, y + 8), spec.en, 19)
        sheet.paste(tiled_material(resources, spec), (x + 14, y + 34))
        single = PreviewStage(resources)
        single.place(representative(spec))
        sheet.paste(render(single, (155, 124), WELL, yaw=45, pitch=27), (x + 169, y + 34))
        sheet.paste(render(repeated_blocks(resources, spec), (225, 124), WELL, yaw=45, pitch=27),
                    (x + 336, y + 34))
        label(draw, (x + 169, y + 163), "45 degree", 13, MUTED)
        label(draw, (x + 336, y + 163), "3 x 3 blocks", 13, MUTED)
        icon = icons[spec.name].resize((64, 64), NEAREST)
        draw.rectangle((x + 582, y + 57, x + 645, y + 120), fill="#89918a", outline="#6b7870")
        sheet.paste(icon, (x + 582, y + 57), icon)
        label(draw, (x + 581, y + 163), "Inventory", 13, MUTED)

    stair, slab = specs[-2:]
    y = 1067
    for column, (spec, title) in enumerate(((stair, "Earth-covered stairs / four facings"),
                                            (slab, "Earth-covered slab / four viewing sides"))):
        x = 22 + column * 683
        draw.rectangle((x, y, x + 672, y + 203), fill=CARD, outline=LINE)
        label(draw, (x + 14, y + 9), title, 19)
        for index, side in enumerate(SIDES):
            stage = PreviewStage(resources)
            if column == 0:
                stage.place(stair.variants[f"facing={side},half=bottom,shape=straight"])
                yaw = 45
            else:
                stage.place(slab.variants["type=bottom"])
                yaw = 225 - index * 90
            left = x + 14 + 162 * index
            sheet.paste(render(stage, (152, 122), WELL, yaw=yaw, pitch=29), (left, y + 41))
            label(draw, (left, y + 171), side.title(), 14, MUTED)
    return sheet


def workshop_scene(resources, specs):
    stage = PreviewStage(resources)
    by_name = {spec.name: spec for spec in specs}

    def place(name, position, key=None):
        spec = by_name[name]
        state = representative(spec) if key is None else spec.variants[key]
        stage.place(state, *position)

    rng = random.Random(5601)
    for x in range(14):
        for z in range(7):
            if z in (0, 6) or x in (0, 13):
                material = "stone_bricks"
            elif x <= 7:
                material = "spruce_planks" if z >= 2 else "smooth_stone"
            elif x < 10 and z < 4:
                material = "smooth_stone"
            else:
                material = rng.choice(("coarse_dirt", "dirt", "dirt", "packed_mud"))
            tile = f"minecraft:block/{material}"
            resources.tile(tile)
            stage.box(x, -0.5, z, 1, 0.5, 1, tile, side_uv=(0, 0, 16, 8))

    stack = by_name["brick_chimney_segment"].variants[""]
    for y in range(5):
        stage.place(stack[(2 * y) % len(stack)], 0, y, 0)
    for x in range(1, 8):
        for y in (0, 1, 2):
            if x in (2, 3, 5, 6) and y == 1:
                stage.vanilla_block("glass", x, y, 0)
            else:
                stage.vanilla_block("bricks", x, y, 0)
        stage.vanilla_block("stone_brick_slab", x, 3, 0)
    for x in (0, 7):
        stage.vanilla_block("stone_bricks", x, 0, 1)
    stage.vanilla_block("crafting_table", 0, 0, 3)
    stage.vanilla_block("lantern", 7, 1, 1)

    for x in range(1, 5):
        place("steam_pipe_straight", (x, 2, 0.86), "axis=x")
    place("steam_pipe_valve_elbow", (5, 2, 0.86))
    place("steam_pipe_straight", (5, 2, 1.86), "axis=z")
    plate = block_model("truss_joint")
    for x in (1.3, 4.1):
        stage.box(x, 2.36, 0.96, 0.23, 0.23, 0.42, plate)

    place("lathe", (1.5, 0, 2.2))
    place("punch_press", (4.35, 0, 2.05))
    place("assembly_bench", (6.95, 0, 3.6))
    steve(stage, 5.3, 5.0)

    for x in (8, 12):
        stage.vanilla_block("smooth_stone_slab", x, 0, 1)
        stage.box(x + 0.375, 0.5, 1.34375, 0.25, 2.63, 0.3125, plate)
    for x in range(8, 13):
        place("gantry_truss", (x, 2.9, 1))
    stage.vanilla_block("stone_bricks", 11, 0, 2)
    stage.vanilla_block("lantern", 11, 1, 2)

    for x in (9, 10, 11, 12, 13):
        if x not in (9, 13):
            stage.vanilla_block("grass_block", x, 0, 3)
            stage.vanilla_block("dirt", x, 1, 3)
        for z in (4, 5):
            if x in (10, 12):
                place("earth_cover_slab", (x, 0, z), "type=double")
                place("earth_cover_slab", (x, 1, z), "type=double")
            if x in (9, 13) and z == 5:
                facing = "east" if x == 9 else "west"
                place("earth_cover_stairs", (x, 0, z), f"facing={facing},half=bottom,shape=straight")
    for x in (10, 11, 12):
        place("earth_cover_slab", (x, 2, 5), "type=bottom")
        place("earth_cover_stairs", (x, 2, 4), "facing=north,half=bottom,shape=straight")
    place("log_door_frame", (11, 0, 5))

    sheet = Image.new("RGB", (1480, 872), BG)
    draw = ImageDraw.Draw(sheet)
    label(draw, (25, 16), "Beatjap / Workshop, loading bay and earth shelter", 30)
    label(draw, (27, 55), "Minecraft 26.3 brick, glass, stone slabs, spruce and Steve for comparison", 15, MUTED)
    sheet.paste(render(stage, (1432, 751), "#53625d", yaw=38, pitch=27), (24, 88))
    return sheet


def write_assets(specs, tiles, icons):
    for folder, images in (("block", tiles), ("item", icons)):
        directory = ASSETS / "textures" / folder
        directory.mkdir(parents=True, exist_ok=True)
        for name, image in images.items():
            image.save(directory / f"e5_{name}.png")

    for spec in specs:
        block_id = f"e5_{spec.name}"
        write_json(ASSETS / f"blockstates/{block_id}.json", {"variants": spec.variants})
        for name, geometry in spec.models.items():
            write_json(ASSETS / f"models/block/e5_{name}.json", geometry)
        write_json(ASSETS / f"models/item/{block_id}.json", {
            "parent": "minecraft:item/generated", "textures": {"layer0": f"beatjap:item/{block_id}"},
        })
        write_json(ASSETS / f"items/{block_id}.json", {
            "model": {"type": "minecraft:model", "model": f"beatjap:item/{block_id}"},
        })
    write_json(MOD.parent / "_lang_fragment.json", {
        "zh_cn": {f"block.beatjap.e5_{spec.name}": spec.zh for spec in specs},
        "en_us": {f"block.beatjap.e5_{spec.name}": spec.en for spec in specs},
    })


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT, help="Path to the Minecraft 26.3 client jar")
    args = parser.parse_args()
    with ZipFile(args.client_jar) as jar:
        specs, tiles = make_specs(jar), textures()
        resources = Resources(jar, specs, tiles)
        icons = {spec.name: item_icon(resources, spec) for spec in specs}
        PREVIEW.mkdir(exist_ok=True)
        contact_sheet(resources, specs, icons).save(PREVIEW / "gap_e5.png")
        workshop_scene(resources, specs).save(PREVIEW / "gap_e5_scene.png")
    write_assets(specs, tiles, icons)
    print(f"Generated {len(specs)} E5 blocks, {len(tiles)} block textures, {len(icons)} item sprites and two previews.")


if __name__ == "__main__":
    main()
