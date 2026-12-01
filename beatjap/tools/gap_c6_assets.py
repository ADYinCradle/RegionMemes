"""Generate the C6 shopfront and alley props, icons, and comparison sheets."""

import json
import math
import random
import runpy
from argparse import ArgumentParser
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageColor, ImageDraw, ImageFont


TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
ASSETS = TOOLS.parent / "src/main/resources/assets/beatjap"
CLIENT_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
FULL = (0, 0, 16, 16)
SIDES = ("north", "south", "west", "east")
FACES = (*SIDES, "up", "down")
REDWOOD = ("#452925", "#713831", "#8b493e", "#a96551")
WALNUT = ("#3b2b22", "#604632", "#78573a", "#93704d")
DOOR_WOOD = ("#443026", "#704b34", "#895f40", "#aa7d52")
STEEL = ("#202125", "#34373a", "#4a4e50", "#5b6062")
SEAT = ("#4c2729", "#713b39", "#8d4f47", "#ad6a55")
CANVAS = ("#23292d", "#394247", "#485459", "#5c6667")
BAMBOO = ("#685632", "#967f46", "#b39a5a", "#cbaf69")
GLASS = ("#6d9092", "#9bb9b9", "#bacfc9")
BRASS = ("#76552e", "#ad8248", "#c9a469")
REF = "assets/minecraft"


@dataclass
class Spec:
    key: str
    zh: str
    en: str
    tiles: dict
    models: dict
    states: dict
    icon: Image.Image
    # A preview assembly is a list of (model suffix, position, blockstate yaw).
    assembly: tuple = (("", (0, 0, 0), 0),)
    tile_view: tuple = (0, 16, 16, 8, 8)

    @property
    def id(self):
        return "c6_" + self.key


def blank(color=None):
    return Image.new("RGBA", (16, 16), color)


def grain(seed, palette, vertical=False):
    """Sparse, wrapped two- to five-pixel grain flecks on a flat color."""
    rng = random.Random(seed)
    tile = blank(palette[1])
    for index in range(17):
        x, y = rng.randrange(16), rng.randrange(16)
        color = ImageColor.getrgb(palette[0 if index % 5 == 0 else 2]) + (255,)
        for offset in range(rng.randrange(2, 6)):
            u, v = (x + offset) % 16, y
            tile.putpixel((v, u) if vertical else (u, v), color)
    return tile


def face(texture, uv=FULL):
    return {"texture": "#" + texture, "uv": uv}


def box(start, end, texture, overrides=None, *, only=FACES, rotation=None):
    faces = dict.fromkeys(only, face(texture))
    faces.update(overrides or {})
    part = {"from": start, "to": end, "faces": faces}
    if rotation:
        part["rotation"] = rotation
    return part


def turn(axis, angle, origin):
    return {"axis": axis, "angle": angle, "origin": origin}


def model(elements, tiles, *, cutout=False):
    return {
        "parent": "minecraft:block/block",
        "ambientocclusion": not cutout,
        "textures": {"particle": "#" + next(iter(tiles)),
                     **{slot: "beatjap:block/c6_" + tile for slot, tile in tiles.items()}},
        "elements": elements,
    }


def facing_states(key, *, directional=True):
    model_id = "beatjap:block/c6_" + key
    if not directional:
        return {"": {"model": model_id}}
    return {
        "facing=" + side: {"model": model_id, **({"y": yaw} if yaw else {})}
        for side, yaw in (("south", 0), ("west", 90), ("north", 180), ("east", 270))
    }


def pane_glints(draw, x, y, *, short=False):
    shade, middle, light = GLASS
    draw.line((x, y + 2, x + 2, y), fill=light)
    draw.point((x + 2, y + 1), fill=middle)
    if not short:
        draw.line((x + 1, y + 4, x + 2, y + 3), fill=shade)


def window_icon(palette):
    dark, wood, light, edge = palette
    icon = blank()
    draw = ImageDraw.Draw(icon)
    draw.rectangle((1, 2, 14, 13), fill=dark)
    draw.rectangle((2, 3, 13, 12), fill=wood)
    draw.rectangle((3, 4, 6, 9), fill=(0, 0, 0, 0))
    draw.rectangle((8, 4, 12, 9), fill=(0, 0, 0, 0))
    draw.line((2, 3, 13, 3), fill=edge)
    draw.line((2, 10, 13, 10), fill=light)
    draw.line((3, 12, 12, 12), fill=dark)
    pane_glints(draw, 3, 4, short=True)
    pane_glints(draw, 9, 5, short=True)
    draw.rectangle((0, 13, 15, 14), fill=light)
    draw.line((0, 14, 15, 14), fill=dark)
    return icon


def shop_window(key, zh, en, palette, seed):
    dark, wood, light, edge = palette
    joinery = grain(seed, palette, vertical=True)
    draw = ImageDraw.Draw(joinery)
    draw.line((0, 0, 15, 0), fill=edge)
    draw.line((0, 1, 15, 1), fill=dark)
    draw.line((1, 2, 1, 11), fill=light)
    draw.line((14, 2, 14, 11), fill=dark)
    draw.line((7, 2, 7, 11), fill=light)
    draw.rectangle((0, 12, 15, 15), fill=wood)
    draw.line((0, 12, 15, 12), fill=edge)
    draw.line((3, 14, 12, 14), fill=dark)
    draw.line((0, 15, 15, 15), fill=dark)

    # The glass sits behind the casing. Its sparse opaque glints follow vanilla
    # cutout glass, keeping the shop interior visible through the clear pixels.
    glass = blank()
    draw = ImageDraw.Draw(glass)
    pane_glints(draw, 3, 4)
    pane_glints(draw, 10, 6, short=True)
    beams = grain(seed + 1, palette)
    draw = ImageDraw.Draw(beams)
    draw.line((0, 0, 15, 0), fill=light)
    draw.line((0, 15, 15, 15), fill=dark)
    elements = []
    for x0, y0, x1, y1, z0, z1 in (
        (0, 14, 16, 16, 9, 13), (0, 0, 16, 4, 8, 15),
        (0, 4, 2, 14, 9, 13), (14, 4, 16, 14, 9, 13),
        (7, 4, 8, 14, 9.8, 12.2),
    ):
        uv = (x0, 16 - y1, x1, 16 - y0)
        elements.append(box((x0, y0, z0), (x1, y1, z1), "edge",
                            {"south": face("wood", uv),
                             "north": face("wood", (x1, uv[1], x0, uv[3]))}))
    elements.append(box((2, 4, 11.5), (14, 14, 11.5), "glass",
                        dict.fromkeys(("north", "south"), face("glass", (2, 2, 14, 12))),
                        only=("north", "south")))
    tiles = {"wood": joinery, "edge": beams, "glass": glass}
    block = model(elements, {name: key + "_" + name for name in tiles}, cutout=True)
    return Spec(key, zh, en, {key + "_" + name: tile for name, tile in tiles.items()},
                {"": block}, facing_states(key), window_icon(palette))


def jar_json(jar, path):
    return json.loads(jar.read(f"{REF}/{path}.json"))


def door(jar):
    key = "glazed_wood_door"
    dark, wood, light, edge = DOOR_WOOD
    top = grain(630, DOOR_WOOD, vertical=True)
    draw = ImageDraw.Draw(top)
    for x0, x1 in ((3, 6), (9, 12)):
        draw.rectangle((x0 - 1, 2, x1 + 1, 13), fill=dark)
        draw.line((x0, 13, x1 + 1, 13), fill=edge)
        draw.rectangle((x0, 3, x1, 12), fill=(0, 0, 0, 0))
        pane_glints(draw, x0, 5 if x0 == 3 else 8, short=True)
    draw.line((1, 1, 14, 1), fill=edge)
    draw.line((0, 15, 15, 15), fill=dark)
    bottom = grain(631, DOOR_WOOD, vertical=True)
    draw = ImageDraw.Draw(bottom)
    for x0, x1 in ((3, 6), (9, 12)):
        draw.rectangle((x0, 5, x1, 12), fill=dark)
        draw.rectangle((x0 + 1, 6, x1 - 1, 11), fill=light)
        draw.line((x0, 13, x1 + 1, 13), fill=edge)
    draw.line((1, 0, 14, 0), fill=light)
    draw.line((0, 15, 15, 15), fill=dark)
    draw.line((12, 2, 14, 2), fill=BRASS[2])
    draw.point((14, 3), fill=BRASS[0])
    for texture, midpoints in ((top, (3, 13)), (bottom, (3, 12))):
        draw = ImageDraw.Draw(texture)
        for y in midpoints:
            draw.line((0, y, 1, y), fill=STEEL[2])
    icon = blank()
    draw = ImageDraw.Draw(icon)
    draw.rectangle((4, 0, 11, 15), fill=dark)
    draw.rectangle((5, 1, 10, 14), fill=wood)
    draw.line((5, 1, 10, 1), fill=edge)
    for x in (6, 9):
        draw.rectangle((x, 2, x + 1, 6), fill=(0, 0, 0, 0))
        draw.point((x, 3), fill=GLASS[2])
        draw.line((x, 10, x, 12), fill=light)
    draw.line((5, 7, 10, 7), fill=edge)
    draw.line((9, 8, 10, 8), fill=BRASS[2])
    draw.line((5, 14, 10, 14), fill=light)

    # Reuse every vanilla DoorBlock variant and its template, including both
    # mirrored hinges and the upper/lower halves. Powered leaves geometry alone.
    variants = jar_json(jar, "blockstates/oak_door")["variants"]
    models = {}
    for variant in variants.values():
        vanilla = variant["model"].removeprefix("minecraft:")
        suffix = vanilla.removeprefix("block/oak_door")
        if suffix not in models:
            template = jar_json(jar, "models/" + vanilla)
            models[suffix] = {"parent": template["parent"], "textures": {
                half: f"beatjap:block/c6_{key}_{half}" for half in ("bottom", "top")
            }}
        variant["model"] = "beatjap:block/c6_" + key + suffix
    assembly = tuple(
        ("_" + model_half + "_left", (0, y, 0), variants[
            f"facing=south,half={half},hinge=left,open=false"].get("y", 0))
        for half, model_half, y in (("lower", "bottom", 0), ("upper", "top", 16))
    )
    return Spec(key, "玻璃木门", "Glazed wooden door", {key + "_top": top, key + "_bottom": bottom},
                models, variants, icon, assembly, (0, 16, 32, 8, 16))


def wheel_tile():
    wheel = blank()
    draw = ImageDraw.Draw(wheel)
    outline = [(5, 0), (10, 0), (13, 2), (15, 5), (15, 10), (13, 13),
               (10, 15), (5, 15), (2, 13), (0, 10), (0, 5), (2, 2)]
    inner = [(5, 2), (10, 2), (13, 5), (13, 10), (10, 13), (5, 13), (2, 10), (2, 5)]
    draw.polygon(outline, fill="#222226")
    draw.polygon(inner, fill=(0, 0, 0, 0), outline="#7b7160")
    draw.line((2, 3, 5, 1, 10, 1, 12, 2), fill="#535355")
    for x, y in ((5, 2), (10, 2), (13, 5), (13, 10), (10, 13), (5, 13), (2, 10), (2, 5)):
        draw.line((x, y, 7, 7), fill="#817e73")
    draw.rectangle((6, 6, 9, 9), fill="#383737")
    draw.rectangle((7, 7, 8, 8), fill=BRASS[2])
    return wheel


def cart_tiles():
    body = grain(641, STEEL)
    draw = ImageDraw.Draw(body)
    draw.line((0, 0, 15, 0), fill=STEEL[2])
    draw.line((1, 3, 14, 3), fill=BRASS[1])
    draw.line((1, 14, 14, 14), fill=STEEL[0])
    draw.point((2, 5), fill=BRASS[2])
    metal = grain(642, STEEL)
    seat = grain(643, SEAT)
    draw = ImageDraw.Draw(seat)
    draw.line((0, 0, 15, 0), fill=SEAT[3])
    draw.line((0, 15, 15, 15), fill=SEAT[0])
    for x in (4, 11):
        draw.line((x, 2, x, 13), fill=SEAT[0])
    hood = grain(644, CANVAS, vertical=True)
    draw = ImageDraw.Draw(hood)
    draw.line((0, 0, 15, 0), fill=CANVAS[3])
    draw.line((0, 15, 15, 15), fill=CANVAS[0])
    shaft = blank("#564336")
    draw = ImageDraw.Draw(shaft)
    draw.rectangle((0, 0, 15, 3), fill="#877058")
    draw.rectangle((12, 0, 15, 15), fill=STEEL[0])
    draw.line((12, 0, 12, 15), fill=BRASS[1])
    return {"lacquer": body, "iron": metal, "seat": seat, "wheel": wheel_tile(),
            "shaft": shaft, "shaft_top": shaft.transpose(Image.Transpose.ROTATE_270), "hood": hood}


def cart_icon(hooded):
    icon = blank()
    draw = ImageDraw.Draw(icon)
    draw.line((7, 9, 14, 10, 15, 9), fill="#826346", width=2)
    draw.polygon([(1, 6), (3, 6), (4, 8), (9, 8), (9, 10), (7, 12),
                  (2, 11), (1, 9)], fill=STEEL[0])
    draw.line((2, 7, 4, 9, 8, 9), fill=SEAT[2])
    draw.point((8, 10), fill=BRASS[2])
    if hooded:
        draw.polygon([(1, 8), (1, 4), (3, 2), (6, 2), (8, 4), (8, 5),
                      (4, 4), (3, 5), (3, 7)], fill=CANVAS[0])
        draw.line((2, 4, 3, 3, 6, 3, 7, 4), fill=CANVAS[3])
    draw.polygon([(3, 9), (6, 9), (7, 10), (7, 13), (6, 14), (3, 14),
                  (2, 13), (2, 10)], fill="#242529")
    draw.rectangle((3, 10, 6, 13), outline="#858173")
    draw.point((5, 11), fill=BRASS[2])
    draw.point((4, 12), fill="#a4a097")
    return icon


def rickshaw(hooded, tiles):
    # Wheel, seat and shaft proportions reference Shanghai photographs BL04-16
    # and Ro-n0373. The lacquer and upholstery palettes are artistic choices.
    key = "rickshaw_" + ("half_hood" if hooded else "open")
    elements = [
        box((1, 5.2, 4.6), (15, 6.3, 5.7), "iron"),
        box((2.2, 5.8, 1), (13.8, 7.4, 13), "lacquer"),
        box((3.3, 7.4, 1.3), (12.7, 9.3, 7.8), "seat"),
        box((2.6, 7.4, 0.5), (13.4, 13.9, 3.1), "lacquer"),
        box((3.2, 8.7, 3.08), (12.8, 13.3, 4), "seat",
            rotation=turn("x", -22.5, (8, 9, 3.2))),
        box((3.1, 3.3, 10.5), (12.9, 4.4, 15.1), "iron"),
        box((6.7, 0, 13), (9.3, 4, 14.4), "iron",
            rotation=turn("x", 22.5, (8, 0, 13.7))),
    ]
    for x0, x1, xwheel in ((2.2, 3.5, 0.8), (12.5, 13.8, 15.2)):
        elements.extend([
            box((x0, 6.2, 7.5), (x1, 7.35, 24.2), "shaft",
                {"up": face("shaft_top"), "down": face("shaft_top", (0, 16, 16, 0)),
                 "east": face("shaft", (16, 0, 0, 16)),
                 "north": face("shaft", (3, 0, 0, 16)), "south": face("shaft", (13, 0, 16, 16))},
                rotation=turn("x", 22.5, (8, 7.1, 8))),
            box((x0, 7.4, 1.5), (x1, 10.6, 8.2), "lacquer"),
            box((xwheel - 0.36, 0, -0.8), (xwheel + 0.36, 12, 11.2), "wheel",
                only=("west", "east")),
        ])
    if hooded:
        elements.extend([
            box((2.05, 11.5, 0.05), (13.95, 17, 1.05), "hood"),
            box((1.8, 16.7, 0.05), (14.2, 17.8, 5.5), "hood",
                rotation=turn("x", -45, (8, 17, 0.1))),
            box((1.65, 20, 3.7), (14.35, 21.05, 8.9), "hood",
                rotation=turn("x", 22.5, (8, 21, 4))),
        ])
    else:
        elements.append(box((1.9, 12.2, -0.55), (14.1, 13.6, 1.55), "hood"))
    shared = {slot: "rickshaw_" + slot for slot in tiles}
    # The two specs share materials. Write their textures with the open version.
    own_tiles = {"rickshaw_" + slot: tile for slot, tile in tiles.items()} if not hooded else {}
    return Spec(key, f"黄包车静态摆件（{'半篷' if hooded else '敞篷'}）",
                "Half-hood rickshaw" if hooded else "Open rickshaw", own_tiles,
                {"": model(elements, shared, cutout=True)}, facing_states(key), cart_icon(hooded),
                tile_view=(90, 32, 24, 11.2, 12))


def stove():
    key = "coal_briquette_stove"
    metal = grain(650, ("#252525", "#2B2B2B", "#3a3937", "#51504b"))
    drum = metal.copy()
    draw = ImageDraw.Draw(drum)
    draw.line((1, 1, 14, 1), fill="#55514a")
    draw.line((0, 2, 15, 2), fill="#202120")
    draw.line((0, 13, 15, 13), fill="#46433c")
    draw.line((0, 15, 15, 15), fill="#202120")
    front = drum.copy()
    draw = ImageDraw.Draw(front)
    draw.rectangle((4, 7, 11, 12), fill="#484641")
    draw.rectangle((5, 8, 10, 11), fill="#191a19")
    draw.line((6, 8, 9, 8), fill="#6d6554")
    draw.line((6, 10, 9, 10), fill="#41332c")
    draw.point((11, 9), fill="#a08a6b")
    mouth = metal.copy()
    draw = ImageDraw.Draw(mouth)
    draw.polygon([(4, 1), (11, 1), (14, 4), (14, 11), (11, 14), (4, 14),
                  (1, 11), (1, 4)], fill="#57534c")
    draw.polygon([(5, 2), (10, 2), (13, 5), (13, 10), (10, 13), (5, 13),
                  (2, 10), (2, 5)], fill="#1e1e1f")
    draw.polygon([(5, 4), (10, 4), (12, 6), (12, 10), (9, 12), (5, 11),
                  (3, 9), (3, 6)], fill="#542b24")
    for x, y in ((5, 5), (8, 6), (10, 8), (6, 9)):
        draw.line((x, y, x + 1, y - 1), fill="#A0301E")
        draw.point((x, y + 1), fill="#261f20")
    draw.line((2, 5, 4, 2, 8, 2), fill="#777268")
    tiles = {"drum": drum, "front": front, "mouth": mouth, "iron": metal}
    block = model([
        box((3.5, 0, 3.5), (12.5, 1.25, 12.5), "iron"),
        box((3, 1.25, 3), (13, 8.5, 13), "drum", {"south": face("front")}),
        box((2.7, 8.5, 2.7), (13.3, 9.5, 13.3), "iron", {"up": face("mouth")}),
        box((1.8, 6.6, 6.1), (3, 7.7, 9.9), "iron"),
        box((13, 6.6, 6.1), (14.2, 7.7, 9.9), "iron"),
    ], {name: key + "_" + name for name in tiles})
    icon = blank()
    draw = ImageDraw.Draw(icon)
    draw.rectangle((3, 7, 12, 13), fill="#202022")
    draw.rectangle((4, 8, 11, 12), fill="#383737")
    draw.rectangle((6, 10, 10, 11), fill="#171815")
    draw.line((2, 8, 3, 8), fill="#777268")
    draw.line((12, 8, 13, 8), fill="#56534c")
    draw.polygon([(5, 3), (10, 3), (13, 5), (13, 7), (10, 9), (5, 9), (2, 7), (2, 5)],
                 fill="#656159")
    draw.polygon([(5, 4), (10, 4), (11, 5), (11, 7), (5, 7), (4, 6)], fill="#282529")
    draw.point((6, 6), fill="#A0301E")
    draw.line((8, 6, 9, 5), fill="#A0301E")
    return Spec(key, "煤球炉", "Coal briquette stove",
                {key + "_" + name: tile for name, tile in tiles.items()},
                {"": block}, facing_states(key), icon)


def hanging_cloth():
    shirt = blank()
    draw = ImageDraw.Draw(shirt)
    draw.polygon([(4, 0), (11, 0), (15, 4), (15, 7), (13, 8), (12, 7),
                  (12, 14), (10, 15), (3, 15), (3, 7), (1, 8), (0, 7), (0, 4)],
                 fill="#b5aa8d", outline="#8d8068")
    draw.line((1, 4, 4, 1, 6, 1), fill="#e1d7b9")
    draw.line((9, 1, 11, 1, 14, 4), fill="#d5c8a8")
    draw.line((5, 0, 7, 2, 9, 2, 11, 0), fill="#82755f")
    draw.line((8, 3, 8, 13), fill="#9a8b72")
    draw.line((5, 5, 5, 13), fill="#d5c8a8")
    draw.point((8, 6), fill="#dfd1b2")
    draw.point((8, 10), fill="#dfd1b2")
    trousers = blank()
    draw = ImageDraw.Draw(trousers)
    draw.polygon([(1, 0), (14, 0), (15, 3), (15, 14), (13, 15), (9, 15),
                  (8, 8), (6, 8), (6, 14), (1, 14), (0, 12), (0, 2)],
                 fill="#536677", outline="#394956")
    draw.line((1, 1, 13, 1), fill="#78898f")
    draw.line((3, 3, 2, 11), fill="#687c87")
    draw.line((11, 3, 12, 12), fill="#687c87")
    draw.line((1, 13, 5, 13), fill="#809095")
    draw.line((10, 14, 13, 14), fill="#809095")
    return shirt, trousers


def bamboo_pole(dressed):
    key = "bamboo_clothes_pole_" + ("hung" if dressed else "empty")
    shaft = blank(BAMBOO[1])
    draw = ImageDraw.Draw(shaft)
    draw.rectangle((0, 0, 15, 4), fill=BAMBOO[3])
    draw.rectangle((0, 5, 15, 10), fill=BAMBOO[2])
    draw.rectangle((0, 13, 15, 15), fill=BAMBOO[0])
    for x in (4, 12):
        draw.line((x, 1, x, 14), fill=BAMBOO[0])
        draw.line((x + 1, 1, x + 1, 10), fill=BAMBOO[3])
    shades = {slot: "bamboo_pole_" + slot for slot in ("shaft", "end")}
    elements = [box((0, 11.4, 7.35), (16, 12.7, 8.65), "shaft",
                    {"east": face("end"), "west": face("end"),
                     "north": face("shaft", (16, 0, 0, 16)),
                     "up": face("shaft", (0, 0, 16, 5)),
                     "down": face("shaft", (0, 11, 16, 16))})]
    tiles = {}
    if dressed:
        shirt, trousers = hanging_cloth()
        tiles = {key + "_shirt": shirt, key + "_trousers": trousers}
        shades.update({name: key + "_" + name for name in ("shirt", "trousers")})
        for x0, x1, y0, z, name in ((0.75, 8.6, 4.15, 8.6, "shirt"),
                                     (9.45, 15.25, 3.0, 8.9, "trousers")):
            elements.append(box((x0, y0, z), (x1, 12.35, z), name, only=("south", "north")))
    else:
        end = blank(BAMBOO[1])
        draw = ImageDraw.Draw(end)
        draw.rectangle((3, 3, 12, 12), outline=BAMBOO[3], width=2)
        draw.rectangle((6, 6, 9, 9), fill=BAMBOO[0])
        tiles = {"bamboo_pole_shaft": shaft, "bamboo_pole_end": end}

    icon = blank()
    draw = ImageDraw.Draw(icon)
    if dressed:
        draw.polygon([(3, 5), (7, 3), (10, 5), (10, 8), (8, 8), (8, 12),
                      (3, 12), (3, 8), (1, 8), (1, 6)], fill="#b5aa8d", outline="#82755f")
        draw.line((4, 6, 4, 10), fill="#e1d7b9")
        draw.polygon([(10, 4), (14, 4), (14, 12), (13, 12), (12, 9),
                      (11, 12), (9, 12), (9, 6)], fill="#536677", outline="#394956")
        draw.line((11, 6, 11, 8), fill="#78898f")
    else:
        draw.line((1, 11, 14, 4), fill=BAMBOO[0], width=3)
        draw.line((2, 10, 14, 4), fill=BAMBOO[3])
        for x, y in ((5, 8), (10, 6)):
            draw.line((x, y, x + 1, y + 1), fill=BAMBOO[1])
    if dressed:
        draw.line((0, 4, 15, 4), fill=BAMBOO[0], width=2)
        draw.line((0, 4, 15, 4), fill=BAMBOO[2])
        draw.point((6, 4), fill=BAMBOO[0])
        draw.point((12, 4), fill=BAMBOO[0])
    return Spec(key, f"晾衣竹竿（{'挂衣' if dressed else '空'}）",
                "Bamboo clothes pole · laundry" if dressed else "Bamboo clothes pole · bare",
                tiles, {"": model(elements, shades, cutout=dressed)}, facing_states(key), icon)


def make_specs(jar):
    shared_cart_tiles = cart_tiles()
    return (
        shop_window("shop_window_dark_redwood", "商铺橱窗（深红木）", "Shop window · dark red wood",
                    REDWOOD, 610),
        shop_window("shop_window_walnut", "商铺橱窗（胡桃木）", "Shop window · walnut",
                    WALNUT, 620),
        door(jar),
        stove(),
        rickshaw(False, shared_cart_tiles),
        rickshaw(True, shared_cart_tiles),
        bamboo_pole(False),
        bamboo_pole(True),
    )


def put_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def write_assets(specs):
    def save_texture(kind, name, image):
        path = ASSETS / f"textures/{kind}/{name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        image.save(path)

    for spec in specs:
        for tile, image in spec.tiles.items():
            save_texture("block", "c6_" + tile, image)
        for suffix, block in spec.models.items():
            put_json(ASSETS / f"models/block/{spec.id}{suffix}.json", block)
        put_json(ASSETS / f"blockstates/{spec.id}.json", {"variants": spec.states})
        save_texture("item", spec.id, spec.icon)
        put_json(ASSETS / f"models/item/{spec.id}.json", {
            "parent": "minecraft:item/generated",
            "textures": {"layer0": "beatjap:item/" + spec.id},
        })
        put_json(ASSETS / f"items/{spec.id}.json", {
            "model": {"type": "minecraft:model", "model": "beatjap:item/" + spec.id},
        })
    path = ROOT / "_lang_fragment.json"
    fragment = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    for locale, field in (("zh_cn", "zh"), ("en_us", "en")):
        fragment.setdefault(locale, {}).update({
            "block.beatjap." + spec.id: getattr(spec, field) for spec in specs
        })
    put_json(path, fragment)


class PreviewAssets:
    def __init__(self, jar, specs):
        self.jar = jar
        self.geometry = runpy.run_path(str(TOOLS / "fortification_assets.py"))
        self.models = {
            f"beatjap:block/{spec.id}{suffix}": block
            for spec in specs for suffix, block in spec.models.items()
        }
        self.textures = {
            "beatjap:block/c6_" + name: tile for spec in specs for name, tile in spec.tiles.items()
        }

    def texture(self, resource):
        namespace, name = resource.split(":", 1) if ":" in resource else ("minecraft", resource)
        key = namespace + ":" + name
        if key not in self.textures:
            image = Image.open(BytesIO(self.jar.read(f"assets/{namespace}/textures/{name}.png")))
            with image:
                tile = image.convert("RGBA")
            if name.startswith("block/") and tile.height > tile.width:
                tile = tile.crop((0, 0, tile.width, tile.width))
            self.textures[key] = tile
        return self.textures[key]

    def block(self, resource):
        if ":" not in resource:
            resource = "minecraft:" + resource
        if resource not in self.models:
            namespace, name = resource.split(":", 1)
            self.models[resource] = json.loads(self.jar.read(f"assets/{namespace}/models/{name}.json"))
        block = self.models[resource]
        if "elements" in block:
            return block
        parent = self.block(block["parent"])
        return {**parent, **block, "textures": {**parent.get("textures", {}), **block.get("textures", {})}}

    def scene_parts(self, spec, position=(0, 0, 0), yaw=0):
        for suffix, offset, angle in spec.assembly:
            yield self.block("beatjap:block/" + spec.id + suffix), tuple(
                base + local for base, local in zip(position, offset)
            ), (angle + yaw) % 360


class Preview:
    """Orthographic, nearest-texel rasterization of Minecraft model faces."""

    def __init__(self, assets, size, anchor, target, pixels, yaw=45, pitch=25):
        self.assets = assets
        self.face_vertices = assets.geometry["face_vertices"]
        self.rotate = assets.geometry["rotate"]
        self.image = Image.new("RGBA", size)
        self.depths = [-math.inf] * (size[0] * size[1])
        self.pixels = self.image.load()
        self.width, self.height = size
        self.anchor = anchor
        self.target = target
        self.scale = pixels
        self.sin_y, self.cos_y = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
        self.sin_p, self.cos_p = math.sin(math.radians(pitch)), math.cos(math.radians(pitch))

    def project(self, point):
        x, y, z = (component - target for component, target in zip(point, self.target))
        distance = x * self.sin_y + z * self.cos_y
        return (self.anchor[0] + self.scale * (x * self.cos_y - z * self.sin_y),
                self.anchor[1] + self.scale * (distance * self.sin_p - y * self.cos_p),
                distance * self.cos_p + y * self.sin_p)

    @staticmethod
    def light(points):
        a, b, c = points
        right = [t - s for s, t in zip(a, b)]
        down = [t - s for s, t in zip(a, c)]
        normal = [right[(i + 2) % 3] * down[(i + 1) % 3]
                  - right[(i + 1) % 3] * down[(i + 2) % 3] for i in range(3)]
        length = sum(abs(component) for component in normal)
        if length == 0:
            return 1
        x, y, z = (component / length for component in normal)
        return (0.81 * abs(x) + (max(y, 0) + 0.60 * max(-y, 0))
                + (0.92 * max(z, 0) + 0.85 * max(-z, 0)))

    def draw_face(self, projected, texture, uv, rotation, light):
        (x, y, z), (bx, by, bz), (cx, cy, cz) = projected
        ux, uy = bx - x, by - y
        vx, vy = cx - x, cy - y
        area = ux * vy - uy * vx
        if area < 1e-7:
            return
        x_range = (x, bx, cx, x + ux + vx)
        y_range = (y, by, cy, y + uy + vy)
        bounds = (max(0, math.floor(min(x_range))), max(0, math.floor(min(y_range))),
                  min(self.width, math.ceil(max(x_range))), min(self.height, math.ceil(max(y_range))))
        u0, v0, u1, v1 = uv
        texels = texture.load()
        for py in range(bounds[1], bounds[3]):
            for px in range(bounds[0], bounds[2]):
                dx, dy = px + 0.5 - x, py + 0.5 - y
                s = (dx * vy - dy * vx) / area
                t = (ux * dy - uy * dx) / area
                if not (0 <= s < 1 and 0 <= t < 1):
                    continue
                depth = z + (bz - z) * s + (cz - z) * t
                index = py * self.width + px
                if depth <= self.depths[index]:
                    continue
                u, v = ((s, t), (t, 1 - s), (1 - s, 1 - t), (1 - t, s))[rotation // 90]
                tx = min(texture.width - 1, int((u0 + (u1 - u0) * u) * texture.width / 16))
                ty = min(texture.height - 1, int((v0 + (v1 - v0) * v) * texture.height / 16))
                r, g, b, alpha = texels[tx, ty]
                if alpha >= 128:
                    self.pixels[px, py] = (round(r * light), round(g * light), round(b * light), 255)
                    self.depths[index] = depth

    def add(self, block, position=(0, 0, 0), yaw=0):
        textures = block["textures"]
        for part in block["elements"]:
            vertices = self.face_vertices(part)
            for side, surface in part["faces"].items():
                points = vertices[side]
                if "rotation" in part:
                    points = tuple(self.rotate(point, part["rotation"]) for point in points)
                if yaw:
                    points = tuple(self.rotate(point, turn("y", -yaw, (8, 8, 8))) for point in points)
                points = tuple(tuple(a + b for a, b in zip(point, position)) for point in points)
                texture = surface["texture"]
                while texture.startswith("#"):
                    texture = textures[texture[1:]]
                light = 1 if part.get("shade_direction_override") == "up" else self.light(points)
                self.draw_face(tuple(map(self.project, points)), self.assets.texture(texture),
                               surface.get("uv", FULL), surface.get("rotation", 0), light)


def label(draw, xy, title, size, color, *, anchor=None):
    draw.text(xy, title, font=ImageFont.load_default(size=size), fill=color, anchor=anchor)


def catalog(assets, specs, out):
    card_w, card_h = 328, 394
    sheet = Image.new("RGBA", (1424, 912), "#263035")
    draw = ImageDraw.Draw(sheet)
    label(draw, (34, 20), "C6   /   ALLEY & SHOP FIXTURES", 31, "#f4ead8")
    label(draw, (35, 60), "BEATJAP    /    45-DEGREE MODEL   /   3 x 3 PLACEMENT   /   16 PX ITEM SPRITE",
          14, "#bdc8c5")
    for i, spec in enumerate(specs):
        x = 34 + i % 4 * (card_w + 14)
        y = 94 + i // 4 * (card_h + 14)
        draw.rounded_rectangle((x, y, x + card_w - 1, y + card_h - 1), radius=7, fill="#dfdbcb")
        label(draw, (x + 13, y + 12), spec.en, 20, "#2c3536")
        label(draw, (x + 14, y + 39), spec.id, 11, "#5c6260")
        draw.rectangle((x + 12, y + 62, x + 315, y + 212), fill="#afb1a1", outline="#999d8f")
        is_door = spec.key == "glazed_wood_door"
        is_cart = spec.key.startswith("rickshaw")
        hero = Preview(assets, (302, 149), (151, 119 if is_cart else 122), (8, 0, 10 if is_cart else 8),
                       3.45 if is_door else 3.8 if is_cart else 5.5)
        for block, pos, yaw in assets.scene_parts(spec):
            hero.add(block, pos, yaw)
        sheet.alpha_composite(hero.image, (x + 13, y + 63))
        draw.line((x + 12, y + 222, x + 315, y + 222), fill="#b8b6a9")
        label(draw, (x + 14, y + 231), "3 x 3 PLACEMENT", 11, "#5c6260")
        label(draw, (x + 196, y + 231), "ITEM SPRITE", 11, "#5c6260")
        draw.rectangle((x + 13, y + 249, x + 157, y + 381), fill="#aaa99a", outline="#929385")
        yaw, tile_width, tile_height, target_z, target_y = spec.tile_view
        zoom = min(48 / tile_width, 44 / tile_height)
        tw, th = round(tile_width * zoom), round(tile_height * zoom)
        tile = Preview(assets, (tw, th), (tw / 2, th / 2), (8, target_y, target_z), zoom, yaw=yaw, pitch=0)
        for block, pos, angle in assets.scene_parts(spec):
            tile.add(block, pos, angle)
        for row in range(3):
            for col in range(3):
                sheet.alpha_composite(tile.image, (
                    x + 13 + (145 - tw * 3) // 2 + col * tw,
                    y + 249 + (133 - th * 3) // 2 + row * th,
                ))
        draw.rectangle((x + 196, y + 263, x + 288, y + 355), fill="#888a7d", outline="#73776d")
        draw.line((x + 197, y + 264, x + 287, y + 264), fill="#62665d")
        draw.line((x + 197, y + 354, x + 287, y + 354), fill="#bcbcaa")
        sheet.alpha_composite(spec.icon.resize((80, 80), Image.Resampling.NEAREST), (x + 202, y + 269))
    sheet.convert("RGB").save(out)


def vanilla_cube(texture):
    return {"textures": {"surface": "minecraft:block/" + texture}, "elements": [
        box((0, 0, 0), (16, 16, 16), "surface")
    ]}


def steve_model():
    elements = []
    for bounds, (u, v), width, depth, height in (
        (((4, 24, 4), (12, 32, 12)), (0, 0), 8, 8, 8),
        (((4, 12, 6), (12, 24, 10)), (16, 16), 8, 4, 12),
        (((0, 12, 6), (4, 24, 10)), (32, 48), 4, 4, 12),
        (((12, 12, 6), (16, 24, 10)), (40, 16), 4, 4, 12),
        (((4, 0, 6), (8, 12, 10)), (16, 48), 4, 4, 12),
        (((8, 0, 6), (12, 12, 10)), (0, 16), 4, 4, 12),
    ):
        y = v + depth
        x = u + depth
        coords = {
            "west": (u, y, x, y + height),
            "south": (x, y, x + width, y + height),
            "east": (x + width, y, x + width + depth, y + height),
            "north": (x + width + depth, y, x + width * 2 + depth, y + height),
            "up": (x, v, x + width, y),
            "down": (x + width, v, x + width * 2, y),
        }
        elements.append(box(*bounds, "skin", {
            side: face("skin", tuple(component / 4 for component in uv)) for side, uv in coords.items()
        }))
    return {"textures": {"skin": "minecraft:entity/player/wide/steve"}, "elements": elements}


def alley_scene(assets, specs, out):
    specs = {spec.key: spec for spec in specs}
    sheet = Image.new("RGBA", (1320, 872), "#263035")
    draw = ImageDraw.Draw(sheet)
    label(draw, (39, 29), "SHOPFRONT & SIDE COURT", 37, "#f4ead8")
    label(draw, (41, 79), "C6   /   BEATJAP   /   VANILLA 26.3 SCALE COMPARISON", 14, "#bdc8c5")
    draw.rounded_rectangle((36, 113, 1283, 794), radius=8, fill="#969d90")
    scene = Preview(assets, (1242, 676), (648, 359), (86, 5, 36), 4.7, yaw=32, pitch=25)
    brick = vanilla_cube("bricks")
    stone = vanilla_cube("stone_bricks")
    pavement = vanilla_cube("smooth_stone")
    plank = vanilla_cube("spruce_planks")

    # Cutaway pavement, the shop façade, and the return wall around the side court.
    for x in range(11):
        for z in range(6):
            if x >= 7 and z == 0:
                continue
            scene.add(pavement if z >= 3 else stone, (x * 16, -16, z * 16))
    for x in range(7):
        for y in (0, 16):
            scene.add(plank, (x * 16, y, 0))
        scene.add(brick, (x * 16, 32, 16))
        if x != 3:
            scene.add(stone, (x * 16, 0, 16))
        if x in (0, 6):
            scene.add(brick, (x * 16, 16, 16))
    coping = assets.block("minecraft:block/stone_brick_slab")
    for x in range(7):
        scene.add(coping, (x * 16, 48, 15))
    for x in range(7, 11):
        scene.add(brick, (x * 16, 0, 16))
        scene.add(coping, (x * 16, 16, 16))
    for z in range(2, 4):
        scene.add(brick, (160, 0, z * 16))
        scene.add(coping, (160, 16, z * 16))

    def place(name, x, y, z, yaw=0):
        for block, pos, angle in assets.scene_parts(specs[name], (x, y, z), yaw):
            scene.add(block, pos, angle)

    for x in (16, 32, 64, 80):
        place("shop_window_dark_redwood" if x < 48 else "shop_window_walnut", x, 16, 16)
    place("glazed_wood_door", 48, 0, 16, 180)

    post = {"textures": {"wood": "minecraft:block/spruce_planks"}, "elements": [
        box((6, 0, 6), (10, 16, 10), "wood"),
    ]}
    for x in (104, 152):
        for y in (0, 16):
            scene.add(post, (x, y, 32))
    place("bamboo_clothes_pole_empty", 112, 16, 32)
    place("bamboo_clothes_pole_hung", 128, 16, 32)
    place("bamboo_clothes_pole_empty", 144, 16, 32)
    place("coal_briquette_stove", 128, 0, 29)
    place("rickshaw_open", 21, 0, 51, 0)
    place("rickshaw_half_hood", 72, 0, 54)
    scene.add(steve_model(), (105, 0, 58), 0)
    scene.add(assets.block("minecraft:block/lantern"), (153, 24, 19))

    sheet.alpha_composite(scene.image, (39, 116))
    label(draw, (43, 820), "Vanilla brick, stone brick, smooth stone, spruce, lantern and Steve",
          17, "#e3e5d6")
    label(draw, (1277, 820), "1 BLOCK = 16 MODEL UNITS", 14, "#bdc8c5", anchor="ra")
    sheet.convert("RGB").save(out)


def main(client_jar):
    with ZipFile(client_jar) as jar:
        version = json.loads(jar.read("version.json"))
        if version["id"] != "26.3":
            raise ValueError(f"Expected the 26.3 client jar, got {version['id']}")
        specs = make_specs(jar)
        write_assets(specs)
        assets = PreviewAssets(jar, specs)
        output = ROOT / "_preview"
        output.mkdir(exist_ok=True)
        catalog(assets, specs, output / "gap_c6.png")
        alley_scene(assets, specs, output / "gap_c6_scene.png")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR, help="Path to the Minecraft 26.3 client jar")
    main(parser.parse_args().client_jar)
