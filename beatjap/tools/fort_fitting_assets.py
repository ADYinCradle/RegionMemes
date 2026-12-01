"""Generate the F3 fort fittings, language fragment and two visual previews.

State contract for registration:
Searchlight faces its lens (south at y=0), with lit and pitch=down/up.
Barriers face along the lowered arm (east at y=0). Place part=base at the
anchor and middle, outer, tip one to three cells along facing when closed
or directly above the anchor when open. Move the three linked pieces on
open/close. The base remains in place. Use the vanilla DoorBlock properties
for the ammunition door. The antenna model extends into the cell above.
"""

import json
import os
import random
from argparse import ArgumentParser
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjap"
PREVIEW = MOD.parent / "_preview"
CLIENT_JAR = (Path(os.environ.get("GRADLE_USER_HOME", Path.home() / ".gradle"))
              / "caches/neoformruntime/artifacts/minecraft_26.3_client.jar")
FACES = ("north", "east", "south", "west", "up", "down")
ARM_PARTS = ("base", "middle", "outer", "tip")
ARM_YAW = {"east": 0, "south": 90, "west": 180, "north": 270}
LAMP_YAW = {"south": 0, "west": 90, "north": 180, "east": 270}
NEAREST = Image.Resampling.NEAREST


@dataclass(frozen=True)
class Spec:
    suffix: str
    zh: str
    en: str
    kind: str
    seed: int
    colors: tuple[str, ...] = ()

    @property
    def name(self):
        return "fort_" + self.suffix


SPECS = (
    Spec("searchlight", "探照灯", "Searchlight", "lamp", 31,
         ("#505b52", "#58645a", "#636f62", "#424e47")),
    Spec("checkpoint_barrier_red_white", "检问所升降杆（红白）", "Checkpoint Barrier (Red and White)",
         "arm", 47, ("#B3262B", "#F0F0EA", "#882126", "#c8c7bc")),
    Spec("checkpoint_barrier_black_white", "检问所升降杆（黑白）", "Checkpoint Barrier (Black and White)",
         "arm", 48, ("#1A1A1A", "#F0F0EA", "#343633", "#c8c7bc")),
    Spec("ammo_depot_iron_door", "弹药库铁门", "Ammunition Depot Iron Door", "door", 54,
         ("#3e5949", "#456152", "#4d6858", "#354e42")),
    Spec("fuel_drum_olive", "汽油桶（军绿）", "Olive Fuel Drum", "drum", 62,
         ("#66724b", "#6c7950", "#758158", "#536044", "#404a36", "#989f73")),
    Spec("fuel_drum_rusty", "汽油桶（锈）", "Rusted Fuel Drum", "drum", 63,
         ("#785244", "#875d48", "#986b51", "#68473d", "#513c35", "#b28764")),
    Spec("antenna_mast", "天线杆", "Antenna Mast", "mast", 74,
         ("#58646a", "#637177", "#748289", "#46535c")),
)


def put_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def vanilla_json(jar, path):
    return json.loads(jar.read(f"assets/minecraft/{path}.json"))


def vanilla_image(jar, path):
    return Image.open(BytesIO(jar.read(f"assets/minecraft/textures/{path}.png"))).convert("RGBA")


def painted_tile(seed, palette):
    """Use a few wrapped chips of color so the untrimmed metal tiles cleanly."""
    tile = Image.new("RGBA", (16, 16), palette[0])
    rng = random.Random(seed)
    for row in range(0, 16, 4):
        for column in range(0, 16, 4):
            x, y = column + rng.randrange(4), row + rng.randrange(4)
            length = rng.choice((1, 2, 2, 3))
            color = rng.choices(palette[1:4], weights=(6, 2, 3))[0]
            chip = ImageColor.getrgb(color) + (255,)
            for dx in range(length):
                tile.putpixel(((x + dx) % 16, y), chip)
    return tile


def stencil(draw, origin, rows, palette):
    x, y = origin
    for dy, row in enumerate(rows):
        for dx, pixel in enumerate(row):
            if pixel in palette:
                draw.point((x + dx, y + dy), fill=palette[pixel])


def face(texture, uv=(0, 0, 16, 16), **options):
    return {"texture": "#" + texture, "uv": list(uv), **options}


def box(start, end, surface, **overrides):
    return {"from": list(start), "to": list(end),
            "faces": {side: overrides.get(side, surface) for side in FACES}}


def block_model(spec, slots, elements, **options):
    return {
        "parent": "minecraft:block/block",
        "textures": {"particle": "#" + slots[0],
                     **{slot: f"beatjap:block/{spec.name}_{slot}" for slot in slots}},
        **options,
        "elements": elements,
    }


def variant(name, yaw=0):
    return {"model": "beatjap:block/" + name, **({"y": yaw} if yaw else {})}


def lens(lit):
    pixels = (
        "..mhmm..",
        ".hmhhmm.",
        "mhhwwhmd",
        "mhwWhmmd",
        ".mmhddd.",
        "..dddd..",
    )
    ramp = ("#262d2b", "#6e8883", "#9fb5a6", "#c0cbbb", "#d6ddcc")
    if lit:
        ramp = ("#a45229", "#d68c3a", "#f6be52", "#ffe698", "#fff7d5")
    tile = Image.new("RGBA", (16, 16), "#303732")
    stencil(ImageDraw.Draw(tile), (0, 0), pixels, dict(zip("dmhwW", ramp)))
    return tile


def searchlight(spec):
    shell = painted_tile(spec.seed, spec.colors)
    hardware = Image.new("RGBA", (16, 16), "#424943")
    draw = ImageDraw.Draw(hardware)
    # The upper-left patch is a cast side panel with a louver and two fasteners.
    draw.rectangle((0, 0, 8, 7), fill="#515d54")
    draw.line((1, 0, 7, 0), fill="#6b7567")
    for y in (2, 4, 6):
        draw.line((2, y, 6, y), fill="#343e38")
        draw.point((7, y), fill="#677263")
    draw.point(((0, 1), (8, 6)), fill="#858c79")
    draw.rectangle((10, 0, 15, 7), fill="#363f3c")
    draw.line((10, 0, 15, 0), fill="#5d6961")
    draw.rectangle((10, 9, 13, 12), fill="#37413d")
    draw.rectangle((11, 10, 12, 11), fill="#7c8573")
    draw.point((11, 10), fill="#a5ac95")
    draw.rectangle((0, 10, 7, 13), fill="#575f56")
    draw.line((0, 10, 7, 10), fill="#798173")
    draw.point(((1, 11), (6, 11)), fill="#a0a38a")
    draw.line((0, 13, 7, 13), fill="#343d38")
    tiles = {"steel": shell, "hardware": hardware, "lens_off": lens(False), "lens_on": lens(True)}
    models, states = {}, {}
    for pitched, angle in (("down", 22.5), ("up", -22.5)):
        for lit, tile in ((False, "lens_off"), (True, "lens_on")):
            name = f"{spec.name}_{'on' if lit else 'off'}_{pitched}"
            dark = face("hardware", (10, 0, 16, 8))
            fixture = [
                box((3, 0, 4), (13, 2, 12), face("hardware", (0, 10, 8, 14))),
                box((6, 2, 6), (10, 4, 10), dark),
                box((3, 4, 7), (13, 5, 9), dark),
                box((3, 5, 7), (4, 10, 9), dark, west=face("hardware", (10, 9, 14, 13))),
                box((12, 5, 7), (13, 10, 9), dark, east=face("hardware", (10, 9, 14, 13))),
            ]
            vent = face("hardware", (0, 0, 9, 8))
            head = [
                box((4, 6, 4), (12, 13, 12), face("steel"), west=vent, east=vent,
                    north=face("hardware", (0, 10, 8, 14))),
                box((3.5, 5.5, 12), (12.5, 13.5, 13.5), dark),
                {"from": [4, 6.5, 13.51], "to": [12, 12.5, 13.51],
                 "faces": {"south": face(tile, (0, 0, 8, 6))},
                 **({"light_emission": 15, "shade": False} if lit else {})},
            ]
            for element in head:
                element["rotation"] = {"origin": [8, 9, 8], "axis": "x", "angle": angle}
            models[name] = block_model(spec, tuple(tiles), fixture + head)
            for facing, yaw in LAMP_YAW.items():
                states[f"facing={facing},lit={str(lit).lower()},pitch={pitched}"] = variant(name, yaw)
    return tiles, models, states


def arm_paint(spec):
    color, white, shade, white_shade = spec.colors
    image = Image.new("RGBA", (16, 16), white)
    draw = ImageDraw.Draw(image)
    for left, main, edge in ((0, color, shade), (6, white, white_shade)):
        # Swatches are arranged in six-texel runs for the eight equal stripes.
        draw.rectangle((left, 0, left + 5, 2), fill=main)
        draw.line((left, 2, left + 5, 2), fill=edge)
        draw.point((left + 4, 1), fill=edge)
    draw.rectangle((12, 0, 15, 3), fill="#4f5651")
    draw.line((12, 0, 15, 0), fill="#778073")
    draw.point((13, 1), fill="#9a9e88")
    # Tall swatches keep the same stripe order for the vertical state.
    for top, main, edge in ((4, color, shade), (10, white, white_shade)):
        draw.rectangle((0, top, 2, top + 5), fill=main)
        draw.line((2, top, 2, top + 5), fill=edge)
        draw.point((1, top + 1), fill=edge)
    return image


def arm_post(spec):
    uniform = Image.new("RGBA", (16, 16), "#655c4b")
    draw = ImageDraw.Draw(uniform)
    rng = random.Random(spec.seed)
    for x in (1, 3, 5, 7, 8, 10, 13, 15):
        y, length = rng.randrange(16), rng.randrange(3, 10)
        color = rng.choice(("#5c5344", "#605746", "#71634e"))
        for dy in range(length):
            draw.point((x, (y + dy) % 16), fill=color)
    return uniform


def arm_beam(index, opened):
    # From the pivot to the tip the arm occupies 48 units, across four cells.
    left, right = (0, 4, 20, 36)[index], (4, 20, 36, 48)[index]
    ends = [left, *(stripe for stripe in range(6, 48, 6) if left < stripe < right), right]
    segments = []
    for start, stop in zip(ends, ends[1:]):
        stripe, texel = divmod(start, 6)
        span = stop - start
        lo = 12 + start - 16 * index
        hi = lo + span
        # No hidden faces between adjacent painted segments or linked cells.
        if opened:
            v = 4 + 6 * (stripe % 2) + 6 - texel
            surface = face("paint", (0, v - span, 3, v))
            beam = box((10.5, lo, 6.5), (13.5, hi, 9.5), surface)
            axial = ("down", "up")
        else:
            u = 6 * (stripe % 2) + texel
            surface = face("paint", (u, 0, u + span, 3))
            beam = box((lo, 10.5, 6.5), (hi, 13.5, 9.5), surface,
                       north=face("paint", (u + span, 0, u, 3)),
                       down=face("paint", (u, 3, u + span, 0)))
            axial = ("west", "east")
        for end, include in zip(axial, (start == 0, stop == 48)):
            if include:
                beam["faces"][end] = face("paint", (12, 0, 16, 4))
            else:
                del beam["faces"][end]
        segments.append(beam)
    return segments


def barrier(spec):
    tiles = {"post": arm_post(spec), "paint": arm_paint(spec)}
    iron = face("paint", (12, 0, 16, 4))
    post = [
        box((8, 0, 4), (16, 2, 12), iron),
        box((10, 2, 6), (14, 12, 10), face("post")),
        box((9, 10, 6), (14, 14, 10), iron),
        box((10.5, 11, 5.5), (13.5, 13, 10.5), iron),
    ]
    models, states = {}, {}
    for opened in (False, True):
        for index, part in enumerate(ARM_PARTS):
            name = f"{spec.name}_{part}_{'up' if opened else 'down'}"
            beam = arm_beam(index, opened)
            models[name] = block_model(spec, tuple(tiles), (post if index == 0 else []) + beam)
            for facing, yaw in ARM_YAW.items():
                states[f"facing={facing},open={str(opened).lower()},part={part}"] = variant(name, yaw)
    return tiles, models, states


def door_half(skin, upper):
    tile = skin.copy()
    draw = ImageDraw.Draw(tile)
    frame, shadow, edge, rivet = "#4c6657", "#293e35", "#6c8371", "#889b85"
    for x in (1, 14):
        draw.line((x, 0, x, 15), fill=frame, width=2)
    draw.line((0, 0, 0, 15), fill=shadow)
    draw.line((15, 0, 15, 15), fill=shadow)
    for y in ((0, 12) if upper else (2, 13)):
        draw.rectangle((1, y, 14, y + 2), fill=frame)
        draw.line((2, y, 13, y), fill=edge)
        draw.line((1, y + 2, 14, y + 2), fill=shadow)
        draw.point(((2, y + 1), (13, y + 1)), fill=rivet)
    if upper:
        stencil(draw, (5, 4), (
            ".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###.",
        ), {"#": "#ece9d8"})
    else:
        draw.rectangle((11, 4, 13, 8), fill=shadow)
        draw.line((11, 5, 11, 7), fill="#8d9582")
        draw.point((12, 6), fill="#a5ad97")
    return tile


def iron_door(spec, jar):
    skin = painted_tile(spec.seed, spec.colors)
    tiles = {"steel": skin, "top": door_half(skin, True), "bottom": door_half(skin, False)}
    states = vanilla_json(jar, "blockstates/iron_door")["variants"]
    models = {}
    for entry in states.values():
        original = entry["model"]
        name = original.split("/")[-1].replace("iron_door", spec.name, 1)
        if name not in models:
            template = vanilla_json(jar, "models/" + original.removeprefix("minecraft:"))
            models[name] = {
                **template,
                "textures": {"particle": f"beatjap:block/{spec.name}_steel",
                             **{key: f"beatjap:block/{spec.name}_{key}" for key in ("top", "bottom")}},
            }
        entry["model"] = "beatjap:block/" + name
    return tiles, models, states


def fuel_drum(spec):
    base, mid, light, shadow, dark, bright = spec.colors
    rusty = spec.suffix.endswith("rusty")
    surface = (base, "#815645", "#895d47", "#704c40") if rusty else spec.colors
    steel = painted_tile(spec.seed, surface)
    side = steel.copy()
    draw = ImageDraw.Draw(side)
    draw.line((2, 2, 2, 13), fill=shadow)
    draw.line((3, 2, 3, 13), fill=mid)
    draw.line((12, 2, 12, 13), fill=shadow)
    if rusty:
        draw.polygon(((4, 2), (7, 2), (7, 4), (6, 4), (6, 7), (4, 7)), fill="#694539")
        draw.line((4, 2, 4, 4), fill="#a36e4f")
        draw.polygon(((9, 8), (11, 8), (11, 13), (7, 13), (7, 12), (9, 12)), fill="#966142")
        draw.line((9, 8, 9, 9), fill="#b07a54")
        draw.point(((4, 12), (8, 7)), fill="#a36e4f")
    else:
        draw.line((5, 4, 7, 4), fill=light)
        draw.point((8, 5), fill=light)
    for y in (5, 10):
        draw.line((2, y, 12, y), fill=light)
        draw.line((2, y + 1, 12, y + 1), fill=shadow)
    rim = Image.new("RGBA", (16, 16), dark)
    draw = ImageDraw.Draw(rim)
    draw.line((0, 0, 15, 0), fill=light)
    draw.line((1, 1, 14, 1), fill=mid)
    draw.point(((2, 1), (13, 1)), fill=shadow)
    lid = steel.copy()
    draw = ImageDraw.Draw(lid)
    draw.rectangle((2, 2, 13, 13), fill=mid, outline=dark)
    draw.rectangle((3, 3, 12, 12), outline=light)
    draw.rectangle((4, 4, 11, 11), fill=base)
    draw.line((4, 11, 11, 11), fill=shadow)
    draw.rectangle((5, 5, 7, 7), fill=dark)
    draw.rectangle((5, 5, 6, 6), fill=bright)
    draw.point((10, 9), fill=bright)
    draw.point((11, 9), fill=dark)
    tiles = {"steel": steel, "body": side, "rim": rim, "lid": lid}
    band = face("rim", (2, 0, 14, 2))
    cap = face("lid", (2, 2, 14, 14))
    model = block_model(spec, tuple(tiles), [
        box((2.5, 0, 2.5), (13.5, 1.5, 13.5), band, down=face("steel"), up=face("steel")),
        box((3, 1.5, 3), (13, 13.5, 13), face("body", (2, 2, 13, 14))),
        box((2.5, 13.5, 2.5), (13.5, 15, 13.5), band, up=cap, down=face("steel")),
    ])
    return tiles, {spec.name: model}, {"": variant(spec.name)}


def antenna(spec):
    base, mid, edge, dark = spec.colors
    steel = painted_tile(spec.seed, spec.colors)
    atlas = Image.new("RGBA", (16, 16), base)
    draw = ImageDraw.Draw(atlas)
    draw.rectangle((0, 0, 3, 15), fill=mid)
    draw.line((0, 0, 0, 15), fill=edge)
    draw.line((2, 0, 2, 15), fill=dark)
    draw.line((0, 7, 2, 7), fill="#96a39e")
    draw.rectangle((4, 0, 10, 2), fill=dark)
    draw.line((4, 0, 10, 0), fill=edge)
    draw.point(((5, 1), (9, 1)), fill="#a0a9a0")
    draw.rectangle((4, 4, 13, 5), fill="#6f7d80")
    draw.line((4, 5, 13, 5), fill="#455356")
    draw.line((4, 4, 4, 5), fill="#c0b493")
    draw.line((13, 4, 13, 5), fill="#c0b493")
    draw.rectangle((4, 7, 8, 9), fill="#b5ab8c")
    draw.line((4, 9, 8, 9), fill="#746951")
    tiles = {"steel": steel, "fittings": atlas}
    foot = face("fittings", (4, 0, 11, 3))
    cross = face("fittings", (4, 4, 14, 6))
    insulator = face("fittings", (4, 7, 9, 10))
    model = block_model(spec, tuple(tiles), [
        box((5, 0, 5), (11, 1.5, 11), foot, up=face("steel")),
        box((7, 1.5, 7), (9, 23, 9), face("fittings", (0, 0, 3, 16))),
        box((7.4, 23, 7.4), (8.6, 31, 8.6), face("fittings", (0, 0, 3, 16))),
        box((7.3, 22.3, 7.3), (8.7, 24, 8.7), insulator),
        box((3, 26, 7.5), (13, 27, 8.5), cross),
    ])
    return tiles, {spec.name: model}, {"": variant(spec.name)}


def item_icon(spec):
    icon = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(icon)
    ink, flash = "#26302c", "#a4ab90"
    if spec.kind == "lamp":
        draw.polygon(((2, 12), (2, 11), (5, 11), (5, 8), (3, 8), (3, 4), (7, 2),
                      (11, 2), (14, 4), (14, 8), (12, 10), (8, 10), (8, 12), (10, 12),
                      (10, 14), (2, 14)), fill=ink)
        draw.polygon(((4, 4), (8, 3), (8, 7), (5, 8), (4, 7)), fill="#626f61")
        draw.polygon(((10, 3), (12, 3), (13, 4), (13, 7), (11, 9), (9, 8), (9, 5)), fill="#93a89c")
        draw.line((10, 5, 11, 4, 12, 4), fill="#d2ddc7")
        draw.point((12, 7), fill="#607973")
        draw.line((6, 9, 6, 12), fill="#687466")
        draw.line((3, 12, 8, 12), fill="#7e8776")
        draw.line((3, 13, 9, 13), fill="#505a4d")
    elif spec.kind == "arm":
        draw.polygon(((2, 4), (14, 4), (14, 8), (5, 8), (5, 13), (6, 13), (6, 15),
                      (1, 15), (1, 13), (2, 13)), fill=ink)
        draw.line((3, 7, 3, 13), fill="#8d7b62")
        main, white, edge, white_edge = spec.colors
        for stripe, x in enumerate(range(3, 14)):
            draw.line((x, 5, x, 6), fill=main if (stripe // 2) % 2 == 0 else white)
            draw.point((x, 7), fill=edge if (stripe // 2) % 2 == 0 else white_edge)
        draw.point((3, 7), fill="#a4a590")
        draw.line((2, 14, 5, 14), fill="#60695e")
    elif spec.kind == "door":
        draw.polygon(((3, 1), (11, 1), (13, 3), (13, 15), (3, 15)), fill=ink)
        draw.rectangle((4, 2, 11, 14), fill="#3d584a")
        draw.line((4, 2, 10, 2), fill="#80917a")
        draw.line((4, 3, 4, 14), fill="#607763")
        draw.line((12, 4, 12, 14), fill="#344a40")
        draw.line((5, 9, 11, 9), fill="#293f35")
        draw.point(((5, 3), (10, 3), (5, 8), (10, 8), (5, 13), (10, 12)), fill=flash)
        stencil(draw, (6, 4), ("###", "#.#", "###", "#.#", "###"), {"#": "#e5e4d1"})
        draw.line((5, 14, 11, 14), fill="#617761")
    elif spec.kind == "drum":
        base, mid, light, shadow, dark, bright = spec.colors
        draw.polygon(((5, 1), (10, 1), (13, 3), (13, 12), (10, 15), (5, 15), (2, 12),
                      (2, 3)), fill=dark)
        draw.polygon(((5, 2), (10, 2), (12, 3), (12, 4), (10, 5), (5, 5), (3, 4), (3, 3)),
                     fill=light)
        draw.line((6, 3, 8, 3), fill=dark)
        draw.point((6, 3), fill=bright)
        draw.polygon(((3, 5), (5, 6), (10, 6), (12, 5), (12, 11), (10, 13), (5, 13), (3, 11)),
                     fill=base)
        draw.line((11, 6, 11, 11), fill=shadow)
        draw.line((4, 7, 5, 8, 10, 8, 11, 7), fill=light)
        draw.line((4, 10, 5, 11, 10, 11, 11, 10), fill=mid)
        draw.line((5, 14, 10, 14), fill=shadow)
    else:
        draw.line((8, 1, 8, 12), fill=ink, width=3)
        draw.line((3, 4, 12, 4), fill=ink, width=3)
        draw.line((8, 1, 8, 11), fill="#869498")
        draw.line((3, 4, 12, 4), fill="#849090")
        draw.point(((3, 4), (12, 4), (8, 6)), fill="#c2b69a")
        draw.polygon(((7, 11), (9, 11), (12, 13), (12, 14), (4, 14), (4, 13)), fill=ink)
        draw.line((5, 13, 11, 13), fill="#687574")
    return icon


def make_assets(jar):
    builders = {"lamp": searchlight, "arm": barrier, "drum": fuel_drum, "mast": antenna}
    tiles, models, states, icons = {}, {}, {}, {}
    for spec in SPECS:
        if spec.kind == "door":
            spec_tiles, spec_models, spec_states = iron_door(spec, jar)
        else:
            spec_tiles, spec_models, spec_states = builders[spec.kind](spec)
        tiles.update({f"{spec.name}_{slot}": texture for slot, texture in spec_tiles.items()})
        models.update(spec_models)
        states[spec.name] = spec_states
        icons[spec.name] = item_icon(spec)
    return tiles, models, states, icons


def save_png(path, tile):
    path.parent.mkdir(parents=True, exist_ok=True)
    tile.save(path)


def write_assets(tiles, models, states, icons):
    for name, tile in tiles.items():
        save_png(ASSETS / f"textures/block/{name}.png", tile)
    for name, model in models.items():
        put_json(ASSETS / f"models/block/{name}.json", model)
    for name, variants in states.items():
        put_json(ASSETS / f"blockstates/{name}.json", {"variants": variants})
        save_png(ASSETS / f"textures/item/{name}.png", icons[name])
        put_json(ASSETS / f"models/item/{name}.json",
                 {"parent": "minecraft:item/generated", "textures": {"layer0": f"beatjap:item/{name}"}})
        put_json(ASSETS / f"items/{name}.json",
                 {"model": {"type": "minecraft:model", "model": f"beatjap:item/{name}"}})
    put_json(MOD.parent / "_lang_fragment.json", {
        "zh_cn": {f"block.beatjap.{spec.name}": spec.zh for spec in SPECS},
        "en_us": {f"block.beatjap.{spec.name}": spec.en for spec in SPECS},
    })


class Preview:
    def __init__(self, jar, tiles, models, states):
        # Run the existing generators as libraries under Python -I.
        helpers = run_path(str(MOD / "tools/farm_door_assets.py"))
        self.make_stage = helpers["Stage"]
        self.draw_stage = helpers["render"]
        self.face = helpers["Face"]
        self.corners = helpers["face_corners"]
        self.light = helpers["FACE_LIGHT"]
        self.steve = helpers["steve"]
        self.rotate = run_path(str(MOD / "tools/fortification_assets.py"))["rotate"]
        self.jar, self.models, self.states = jar, models, states
        self.tiles = {"beatjap:block/" + key: value for key, value in tiles.items()}
        self.resolved = {}

    def stage(self):
        return self.make_stage(self.jar, self.models, self.states, self.tiles)

    def model(self, key):
        if key not in self.resolved:
            if key.startswith("beatjap:"):
                child = self.models[key.split("/")[-1]]
            else:
                child = vanilla_json(self.jar, "models/" + key.removeprefix("minecraft:"))
            parent = child.get("parent", "").removeprefix("minecraft:")
            if parent and parent != "block/block":
                inherited = self.model("minecraft:" + parent)
                child = {**inherited, **child, "textures": {
                    **inherited.get("textures", {}), **child.get("textures", {}),
                }}
            self.resolved[key] = child
        return self.resolved[key]

    def texture(self, key):
        if ":" not in key:
            key = "minecraft:" + key
        if key not in self.tiles:
            self.tiles[key] = vanilla_image(self.jar, key.removeprefix("minecraft:"))
        return self.tiles[key]

    def place(self, stage, placement, xyz):
        model = self.model(placement["model"])
        textures = model["textures"]
        yaw = placement.get("y", 0) // 90
        for element in model["elements"]:
            corners = self.corners(element["from"], element["to"])
            for side, info in element["faces"].items():
                sprite = info["texture"]
                while sprite.startswith("#"):
                    sprite = textures[sprite[1:]]
                points = corners[side]
                if "rotation" in element:
                    points = tuple(self.rotate(point, element["rotation"]) for point in points)
                rotated = []
                for x, y, z in points:
                    for _ in range(yaw):
                        x, z = 16 - z, x
                    rotated.append(tuple(value + cell * 16 for value, cell in zip((x, y, z), xyz)))
                lit_side = side
                if side in FACES[:4]:
                    lit_side = FACES[(FACES.index(side) + yaw) % 4]
                light = 1.0 if element.get("light_emission") else self.light[
                    element.get("shade_direction_override", lit_side)]
                stage.faces.append(self.face(tuple(rotated), self.texture(sprite), light,
                                             info.get("uv", (0, 0, 16, 16)), info.get("rotation", 0)))

    def block(self, stage, name, xyz, state=""):
        self.place(stage, self.states[name][state], xyz)

    def vanilla(self, stage, name, xyz):
        self.place(stage, {"model": f"minecraft:block/{name}"}, xyz)

    def door(self, stage, name, xyz, opened=False):
        x, y, z = xyz
        for dy, half in enumerate(("lower", "upper")):
            state = f"facing=north,half={half},hinge=left,open={str(opened).lower()}"
            self.block(stage, name, (x, y + dy, z), state)

    def barrier(self, stage, name, xyz, opened=False):
        x, y, z = xyz
        for i, part in enumerate(ARM_PARTS):
            point = (x, y + i, z) if opened else (x + i, y, z)
            self.block(stage, name, point, f"facing=east,open={str(opened).lower()},part={part}")


PAPER, CARD, LINE = "#eae6da", "#f8f5eb", "#d5cfc0"
INK, QUIET, FIELD = "#282f2a", "#596259", "#717e74"


def label(draw, text, position, size, color=INK, anchor="lt"):
    draw.text(position, text, font=ImageFont.load_default(size=size), fill=color, anchor=anchor)


def tile_sample(tile):
    crop = Image.new("RGBA", (48, 48))
    for j in range(3):
        for i in range(3):
            crop.paste(tile, (i * 16, j * 16))
    return crop.resize((96, 96), NEAREST)


def object_view(preview, board, position, size, caption, place, **camera):
    stage = preview.stage()
    place(stage)
    board.paste(preview.draw_stage(stage, size, FIELD, **camera), position)
    x, y = position
    label(ImageDraw.Draw(board), caption, (x + size[0] // 2, y + size[1] + 10), 15, QUIET, "mt")


def contact_sheet(preview, tiles, icons):
    sheet = Image.new("RGB", (1488, 852), PAPER)
    draw = ImageDraw.Draw(sheet)
    label(draw, "Fortification fittings", (28, 21), 35)
    label(draw, "BEATJAP   /   F3", (1460, 31), 17, QUIET, "rt")
    draw.line((28, 68, 1460, 68), fill=LINE)
    positions = ((28, 86, 708), (28, 331, 708), (752, 331, 708), (752, 86, 708),
                 (28, 576, 466), (511, 576, 466), (994, 576, 466))
    titles = ("Searchlight", "Checkpoint barrier / red and white", "Checkpoint barrier / black and white",
              "Ammunition depot iron door", "Fuel drum / olive", "Fuel drum / rusted", "Antenna mast")
    for spec, title, (x, y, width) in zip(SPECS, titles, positions):
        name = spec.name
        draw.rectangle((x, y, x + width, y + 228), fill=CARD, outline=LINE)
        label(draw, title, (x + 15, y + 14), 21)
        slot = "post" if spec.kind == "arm" else "steel"
        sheet.paste(tile_sample(tiles[f"{name}_{slot}"]), (x + 16, y + 55))
        label(draw, "3 x 3 material", (x + 16, y + 161), 13, QUIET)
        icon = icons[name].resize((48, 48), NEAREST)
        draw.rectangle((x + width - 73, y + 58, x + width - 16, y + 115), fill="#c7cdbd")
        sheet.paste(icon, (x + width - 68, y + 63), icon)
        label(draw, "Item", (x + width - 44, y + 126), 13, QUIET, "mt")
        model_x, model_y = x + 132, y + 55
        if spec.kind == "lamp":
            for index, (lit, pitch) in enumerate(((False, "down"), (False, "up"),
                                                  (True, "down"), (True, "up"))):
                state = f"facing=south,lit={str(lit).lower()},pitch={pitch}"
                object_view(preview, sheet, (model_x + 121 * index, model_y), (112, 117),
                            f"{'Lit' if lit else 'Unlit'} / {pitch}",
                            lambda stage: preview.block(stage, name, (0, 0, 0), state))
        elif spec.kind == "door":
            for index, opened in enumerate((False, True)):
                object_view(preview, sheet, (model_x + 235 * index, model_y), (215, 139),
                            "Open" if opened else "Closed",
                            lambda stage: preview.door(stage, name, (0, 0, 0), opened))
        elif spec.kind == "arm":
            for index, opened in enumerate((False, True)):
                object_view(preview, sheet, (model_x + 236 * index, model_y), (215, 139),
                            "Raised" if opened else "Lowered",
                            lambda stage: preview.barrier(stage, name, (0, 0, 0), opened))
        else:
            object_view(preview, sheet, (model_x, model_y), (242, 139),
                        "45° block view", lambda stage: preview.block(stage, name, (0, 0, 0)))
    save_png(PREVIEW / "gap_f3.png", sheet)


def depot_scene(preview):
    stage = preview.stage()
    # A road checkpoint beside a small ammunition store, on a cutaway terrain base.
    dirt = preview.texture("block/dirt")
    grass_top = preview.texture("block/grass_block_top")
    grass_side = preview.texture("block/grass_block_side").copy()
    overlay = preview.texture("block/grass_block_side_overlay")
    tint = Image.new("RGBA", (16, 16), "#8bac57")
    grass_top = ImageChops.multiply(grass_top, tint)
    grass_side.alpha_composite(ImageChops.multiply(overlay, tint))
    terrain = dict.fromkeys(FACES, grass_side) | {"up": grass_top, "down": dirt}
    for z in range(-2, 7):
        for x in range(-2, 12):
            if x in (6, 7, 8):
                surface = "gravel" if (x + 2 * z) % 5 < 2 else "coarse_dirt"
                preview.vanilla(stage, surface, (x, -1, z))
            elif -1 <= x <= 5 and 2 <= z <= 4:
                surface = "cobblestone" if (x + z * 2) % 4 < 2 else "stone"
                preview.vanilla(stage, surface, (x, -1, z))
            else:
                stage.box(x, -1, z, 1, 1, 1, terrain)

    for y in range(3):
        for z in range(-1, 3):
            for x in range(-1, 5):
                if z in (-1, 2) or x in (-1, 4):
                    if (x, z) == (1, 2) and y < 2:
                        continue
                    if z == 2 and x in (0, 2) and y < 2:
                        material = "polished_andesite"
                    elif z == 2 and y == 2:
                        material = "smooth_stone"
                    elif (x + z * 2 + y) % 7 in (2, 4):
                        material = "cracked_stone_bricks"
                    else:
                        material = "stone_bricks"
                    preview.vanilla(stage, material, (x, y, z))
    for z in range(-1, 3):
        for x in range(-1, 5):
            preview.vanilla(stage, "stone_brick_slab", (x, 3, z))
    preview.door(stage, SPECS[3].name, (1, 0, 2))
    preview.block(stage, SPECS[0].name, (3, 3.5, 2), "facing=south,lit=true,pitch=down")
    preview.block(stage, SPECS[6].name, (0, 3.5, 0))
    preview.block(stage, SPECS[4].name, (2.5, 0, 3.05))
    preview.block(stage, SPECS[5].name, (3.4, 0, 3.6))
    preview.steve(stage, -.15, 3.85)

    preview.vanilla(stage, "spruce_planks", (9, 0, 0))
    preview.vanilla(stage, "spruce_planks", (10, 0, 0))
    preview.vanilla(stage, "spruce_planks", (10, 1, 0))
    preview.vanilla(stage, "barrel", (9, 0, 1))
    preview.vanilla(stage, "lantern", (9, 1, 1))
    for x in (9, 10):
        preview.vanilla(stage, "spruce_slab", (x, 2, 0))
    preview.barrier(stage, SPECS[1].name, (5, 0, 4))
    preview.barrier(stage, SPECS[2].name, (9, 0, 2), opened=True)

    sky = "#a4afa0"
    sheet = Image.new("RGB", (1376, 735), PAPER)
    draw = ImageDraw.Draw(sheet)
    label(draw, "Depot and road checkpoint", (24, 19), 33)
    label(draw, "BEATJAP   /   F3", (1352, 32), 17, QUIET, "rt")
    scene = preview.draw_stage(stage, (1328, 646), sky, yaw=31, pitch=25)
    sheet.paste(scene, (24, 65))
    save_png(PREVIEW / "gap_f3_scene.png", sheet)


def main(jar_path):
    with ZipFile(jar_path) as jar:
        tiles, models, states, icons = make_assets(jar)
        preview = Preview(jar, tiles, models, states)
        contact_sheet(preview, tiles, icons)
        depot_scene(preview)
        write_assets(tiles, models, states, icons)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR, help="Minecraft 26.3 client jar")
    main(parser.parse_args().client_jar)
