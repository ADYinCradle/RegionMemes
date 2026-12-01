"""Generate the T6 county-town blocks, inventory sprites and two 26.3 previews."""

import math
import random
from argparse import ArgumentParser
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
ROOT = MOD.parent
ASSETS = MOD / "src/main/resources/assets/beatjap"
CLIENT = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
SHARED = run_path(str(Path(__file__).with_name("fortification_assets.py")))
put_json = SHARED["put_json"]
face_vertices = SHARED["face_vertices"]
paint_face = SHARED["paint_face"]
rotate = SHARED["rotate"]
FACES = SHARED["FACES"]
SIDES = FACES[:4]
FACINGS = {"south": 0, "west": 90, "north": 180, "east": 270}
NEAREST = Image.Resampling.NEAREST
DRUM_RADIUS = 6
DRUM_FLAT = 2.5
DRUM_DIAGONAL_LENGTH = (DRUM_RADIUS + DRUM_FLAT) / math.sqrt(2)
DRUM_DIAGONAL_WIDTH = (DRUM_RADIUS - DRUM_FLAT) / math.sqrt(2)


@dataclass
class BlockSpec:
    name: str
    zh: str
    en: str
    swatch: str
    elements: list
    sprite: Image.Image

    @property
    def id(self):
        return f"t6_{self.name}"


def material(base, shadow, light, accent, seed, vertical=False, length=5):
    """Lay sparse, wrapping pixel clusters into a field of a single base color."""
    rng = random.Random(seed)
    image = Image.new("RGB", (16, 16), base)
    colors = tuple(ImageColor.getrgb(color) for color in (shadow, light, light, accent))
    for index in range(32):
        x, y = rng.randrange(16), rng.randrange(16)
        color = colors[index % 4]
        for offset in range(rng.randint(1, length)):
            point = ((x + offset) % 16, y) if not vertical else (x, (y + offset) % 16)
            image.putpixel(point, color)
    return image


def planks(colors, seed):
    base, shadow, light, knot, seam = colors
    image = material(base, shadow, light, knot, seed)
    draw = ImageDraw.Draw(image)
    for y, joint in ((0, 3), (4, 11), (8, 5), (12, 14)):
        draw.line((0, y, 15, y), fill=seam)
        draw.line((joint, y + 1, joint, y + 3), fill=shadow)
        draw.point((joint + 1, y + 1), fill=light)
    return image


def stone_tiles(stone):
    tiles = {name: stone.copy() for name in (
        "plinth", "lion_mane", "lion_face", "lion_muzzle", "lion_flank", "lion_paw",
        "lion_ball", "lion_cub", "post_ring", "post_cap",
    )}
    light, ridge, shade, cut = "#a5a59a", "#92968e", "#686e6a", "#555c59"

    draw = ImageDraw.Draw(tiles["plinth"])
    draw.rectangle((1, 3, 14, 14), outline=shade)
    draw.line((1, 2, 14, 2), fill=light)
    draw.line((3, 12, 12, 12), fill=ridge)

    draw = ImageDraw.Draw(tiles["lion_mane"])
    for x, y in ((0, 0), (6, 0), (12, 1), (3, 5), (9, 5), (0, 10), (6, 10), (12, 10)):
        draw.line((x, y + 3, x, y + 1, x + 2, y, x + 4, y + 1), fill=light)
        draw.line((x + 4, y + 1, x + 4, y + 3, x + 2, y + 4, x + 1, y + 3), fill=shade)
        draw.point((x + 2, y + 2), fill=cut)

    draw = ImageDraw.Draw(tiles["lion_face"])
    draw.polygon(((0, 5), (3, 2), (7, 3), (8, 5), (10, 3), (13, 2), (15, 5),
                  (13, 8), (10, 8), (8, 10), (5, 8), (2, 8)), fill=light)
    for x in (2, 10):
        draw.line((x, 6, x + 3, 6), fill=cut)
        draw.rectangle((x + 1, 7, x + 2, 8), fill=cut)
        draw.point((x + 1, 7), fill="#c3c1a9")
    draw.rectangle((6, 4, 9, 6), fill=ridge)
    draw.line((1, 11, 3, 13, 5, 12), fill=shade)
    draw.line((10, 12, 12, 13, 14, 11), fill=shade)

    draw = ImageDraw.Draw(tiles["lion_muzzle"])
    draw.polygon(((1, 3), (5, 1), (10, 1), (14, 3), (14, 8), (11, 11), (4, 11), (1, 8)), fill=ridge)
    draw.polygon(((4, 2), (11, 2), (9, 5), (6, 5)), fill=cut)
    draw.polygon(((2, 7), (5, 7), (7, 8), (8, 8), (10, 7), (13, 7), (11, 12), (4, 12)), fill=cut)
    draw.line((4, 8, 5, 10), fill="#c0bdae")
    draw.line((11, 8, 10, 10), fill="#c0bdae")
    draw.line((4, 12, 11, 12), fill=light)

    draw = ImageDraw.Draw(tiles["lion_flank"])
    tail = ((3, 13), (3, 9), (1, 7), (1, 4), (3, 2), (5, 3), (5, 5), (3, 6))
    draw.line(tail, fill=shade, width=3)
    draw.line(tail, fill=light, width=1)
    draw.arc((7, 5, 17, 16), 80, 255, fill=shade, width=1)

    draw = ImageDraw.Draw(tiles["lion_paw"])
    draw.line((1, 10, 14, 10), fill=light)
    for x in (4, 8, 12):
        draw.line((x, 12, x, 15), fill=cut)

    draw = ImageDraw.Draw(tiles["lion_ball"])
    draw.line((1, 4, 5, 2, 8, 3, 11, 6, 13, 7, 15, 7), fill=light, width=2)
    draw.line((1, 10, 4, 9, 7, 6, 11, 4, 15, 5), fill=shade, width=2)
    draw.line((3, 13, 8, 12, 12, 9, 13, 7, 13, 4), fill=shade)

    draw = ImageDraw.Draw(tiles["lion_cub"])
    draw.rectangle((3, 4, 12, 12), fill=ridge)
    draw.line((3, 5, 3, 3, 6, 4, 10, 4, 12, 3, 12, 5), fill=light)
    draw.point(((5, 7), (10, 7), (7, 9), (8, 9)), fill=cut)

    draw = ImageDraw.Draw(tiles["post_ring"])
    draw.rectangle((6, 2, 9, 5), fill=cut)
    ring = ((6, 3), (9, 3), (11, 5), (11, 9), (9, 12), (6, 12), (4, 9), (4, 5), (6, 3))
    draw.line([(x + 1, y + 1) for x, y in ring], fill=cut, width=2)
    draw.line(ring, fill="#3f443f", width=2)
    draw.line((5, 5, 5, 8, 6, 10), fill="#91928a")

    draw = ImageDraw.Draw(tiles["post_cap"])
    draw.line((2, 6, 7, 3, 13, 6), fill=light, width=2)
    draw.line((2, 7, 2, 10, 7, 13, 13, 10, 13, 7), fill=shade, width=2)
    draw.rectangle((6, 7, 9, 9), fill=ridge)
    return tiles


def timber_tiles():
    oak = planks(("#9a794d", "#89683f", "#aa8857", "#967249", "#745536"), 617)
    spruce = planks(("#755638", "#62472e", "#876545", "#7c5c3b", "#513922"), 618)
    timber = material("#77583a", "#674b32", "#886745", "#7c5e3d", 630, vertical=True)
    frame = material("#6e422f", "#603827", "#80503a", "#774a35", 619, vertical=True)
    cabinet = frame.copy()
    draw = ImageDraw.Draw(cabinet)
    draw.rectangle((0, 0, 15, 15), fill="#49291e")
    for y in range(1, 15, 3):
        for x in range(1, 15, 3):
            draw.rectangle((x, y, x + 1, y + 1), fill="#8e5035")
            draw.point((x, y + 1), fill="#723d2a")
            draw.point((x + 1, y + 1), fill="#ca9a53")
    draw.line((0, 0, 15, 0), fill="#ae734c")

    panel = frame.copy()
    draw = ImageDraw.Draw(panel)
    draw.rectangle((2, 2, 13, 12), outline="#4d2c1f", width=2)
    draw.line((4, 4, 11, 4), fill="#976045")
    draw.line((4, 5, 4, 10), fill="#81513b")
    draw.line((2, 13, 13, 13), fill="#875137")

    end = material("#886640", "#745331", "#a27b4b", "#966f43", 620)
    draw = ImageDraw.Draw(end)
    for bounds in ((1, 2, 14, 13), (4, 4, 11, 11), (6, 6, 9, 9)):
        draw.rectangle(bounds, outline="#715232")

    crates = oak.copy()
    draw = ImageDraw.Draw(crates)
    draw.rectangle((0, 0, 15, 15), outline="#604328", width=2)
    draw.line((2, 13, 13, 2), fill="#ae8b58", width=3)
    draw.point(((2, 2), (13, 2), (2, 13), (13, 13)), fill="#543b28")

    bellows = spruce.copy()
    draw = ImageDraw.Draw(bellows)
    for x in (1, 12):
        draw.rectangle((x, 0, x + 2, 15), fill="#55402b")
        draw.line((x, 0, x, 15), fill="#947148")
        draw.point(((x + 1, 2), (x + 1, 13)), fill="#ad9977")
    valve = bellows.copy()
    draw = ImageDraw.Draw(valve)
    draw.rectangle((4, 4, 11, 11), fill="#43362a")
    draw.rectangle((5, 5, 10, 10), fill="#796146")
    draw.line((5, 6, 10, 6), fill="#a28a62")
    draw.line((6, 9, 9, 9), fill="#44372a")
    return {"oak": oak, "spruce": spruce, "timber": timber, "endgrain": end, "crate": crates,
            "cabinet_wood": frame, "drawers": cabinet, "cabinet_panel": panel,
            "bellows_panel": bellows, "bellows_valve": valve}


def market_tiles():
    canvas = material("#bcb08a", "#ada27e", "#c7bd98", "#b4ab85", 621, vertical=True, length=4)
    roof = canvas.copy()
    draw = ImageDraw.Draw(roof)
    for y in (0, 14):
        draw.rectangle((0, y, 15, y + 1), fill="#8f8a69")
        draw.point([(x, y) for x in range(1, 16, 3)], fill="#d5c6a0")
    for x in (3, 12):
        draw.line((x, 2, x, 13), fill="#a19875")
        draw.line((x + 1, 2, x + 1, 13), fill="#cec39a")

    hem = Image.new("RGB", (16, 16), "#8a8563")
    draw = ImageDraw.Draw(hem)
    draw.rectangle((0, 0, 15, 8), fill="#b9ae86")
    draw.rectangle((0, 9, 15, 12), fill="#526660")
    draw.line((0, 8, 15, 8), fill="#d0c39a")
    draw.line((0, 13, 15, 13), fill="#40534c")
    draw.line((0, 15, 15, 15), fill="#6e6d50")

    crock = material("#776355", "#604c42", "#8e7965", "#806958", 622, length=4)
    draw = ImageDraw.Draw(crock)
    draw.rectangle((0, 3, 15, 6), fill="#9a8062")
    draw.line((0, 7, 15, 7), fill="#67564a")
    draw.line((0, 14, 15, 14), fill="#625046")

    steamer = material("#b08a50", "#997540", "#c9a767", "#b9955b", 623)
    draw = ImageDraw.Draw(steamer)
    for y in (1, 8, 14):
        draw.line((0, y, 15, y), fill="#806039")
        draw.line((0, y + 1, 15, y + 1), fill="#ceb078")
    lid = steamer.copy()
    draw = ImageDraw.Draw(lid)
    draw.rectangle((1, 1, 14, 14), outline="#815f37")
    for x in (4, 7, 10):
        draw.line((x, 3, x, 12), fill="#987640")
    draw.rectangle((5, 6, 10, 9), fill="#72532e")
    draw.line((5, 6, 10, 6), fill="#dec286")

    brazier = Image.new("RGB", (16, 16), "#2b2b2b")
    draw = ImageDraw.Draw(brazier)
    draw.rectangle((1, 1, 14, 14), outline="#46433b", width=2)
    for x, y in ((4, 5), (8, 4), (11, 7), (5, 10), (9, 11)):
        draw.rectangle((x, y, x + 2, y + 1), fill="#50352b")
        draw.point((x + 1, y), fill="#a0301e")

    bowl = Image.new("RGB", (16, 16), "#a4a99b")
    draw = ImageDraw.Draw(bowl)
    draw.rectangle((2, 2, 13, 13), fill="#698078")
    draw.rectangle((4, 4, 11, 11), fill="#3c4d47")
    draw.line((4, 11, 11, 11), fill="#c6c5a7")
    return {"canvas": canvas, "canvas_roof": roof, "canvas_hem": hem, "crock": crock,
            "steamer": steamer, "steamer_lid": lid, "brazier": brazier, "bowl": bowl}


def metal_tiles():
    iron = material("#494b4b", "#3e4142", "#555857", "#505453", 624)
    anvil = iron.copy()
    draw = ImageDraw.Draw(anvil)
    draw.line((0, 0, 15, 0), fill="#858583")
    draw.line((0, 1, 15, 1), fill="#676b69")

    anvil_top = material("#686c6b", "#5e6260", "#767976", "#6b6f6d", 629)
    draw = ImageDraw.Draw(anvil_top)
    draw.rectangle((3, 7, 4, 8), fill="#3e4142")
    draw.line((3, 9, 4, 9), fill="#858885")

    bronze = material("#85653b", "#765633", "#967448", "#8c6d3d", 625, vertical=True)
    cast = bronze.copy()
    draw = ImageDraw.Draw(cast)
    draw.line((1, 0, 14, 0), fill="#b38d51")
    draw.line((1, 14, 14, 14), fill="#61462a")
    draw.rectangle((4, 3, 11, 11), outline="#735734")
    draw.line((4, 3, 10, 3), fill="#a37e48")
    draw.line((5, 10, 5, 7, 7, 5, 9, 7, 10, 10), fill="#a2804d")
    draw.point(((3, 12), (4, 12), (12, 10), (12, 11)), fill="#617263")

    rim = bronze.copy()
    draw = ImageDraw.Draw(rim)
    draw.rectangle((0, 0, 15, 4), fill="#61472c")
    draw.line((0, 5, 15, 5), fill="#bd975a")
    draw.line((0, 13, 15, 13), fill="#a9824a")
    draw.line((0, 15, 15, 15), fill="#5a452d")
    inside = material("#57442e", "#493a28", "#675137", "#5f482d", 626)
    return {"iron": iron, "anvil_face": anvil, "anvil_top": anvil_top, "bronze": bronze,
            "bell_cast": cast, "bell_rim": rim, "bell_inside": inside}


def drum_tiles():
    lacquer = material("#813e32", "#703127", "#a15542", "#924936", 627, vertical=True)
    stave = material("#93503a", "#7d3c2a", "#a65c41", "#9e5138", 628, length=4)
    draw = ImageDraw.Draw(stave)
    for x in (0, 13):
        draw.rectangle((x, 0, x + 2, 15), fill="#6a382c")
        draw.line((x + 1, 0, x + 1, 15), fill="#a17a52")
        draw.point([(x + 1, y) for y in (3, 8, 13)], fill="#d3a970")
    hide = Image.new("RGB", (16, 16), "#68372c")
    draw = ImageDraw.Draw(hide)
    draw.polygon(((4, 0), (11, 0), (15, 4), (15, 11), (11, 15), (4, 15), (0, 11), (0, 4)),
                 fill="#9a6e48")
    draw.polygon(((4, 1), (11, 1), (14, 4), (14, 11), (11, 14), (4, 14), (1, 11), (1, 4)),
                 fill="#c3a675")
    draw.line((3, 5, 5, 3, 10, 3, 12, 5), fill="#e0c895")
    draw.line((3, 10, 5, 12, 10, 12, 12, 10), fill="#ad8a59")
    draw.line((6, 7, 8, 6, 10, 7), fill="#b89b6b")
    draw.point(((3, 2), (12, 2), (2, 12), (13, 12), (7, 14), (8, 1)), fill="#e0b97b")
    diagonals = {}
    for slope, sign in (("rising", 1), ("falling", -1)):
        mapped = Image.new("RGB", (16, 16))
        for v in range(16):
            for u in range(16):
                x = ((u + 0.5) / 8 - 1) * DRUM_DIAGONAL_LENGTH
                y = (1 - (v + 0.5) / 8) * DRUM_DIAGONAL_WIDTH
                world_x = (x - sign * y) / math.sqrt(2)
                world_y = (sign * x + y) / math.sqrt(2)
                source = (int((1 + world_x / DRUM_RADIUS) * 8), int((1 - world_y / DRUM_RADIUS) * 8))
                mapped.putpixel((u, v), hide.getpixel(source))
        diagonals[f"drum_hide_{slope}"] = mapped
    return {"lacquer": lacquer, "drum_stave": stave, "drum_hide": hide,
            "drum_stave_top": stave.transpose(Image.Transpose.ROTATE_90), **diagonals}


def textures():
    stone = material("#858a83", "#787e77", "#929790", "#898d84", 616, length=4)
    return {"stone": stone, **stone_tiles(stone), **timber_tiles(), **market_tiles(),
            **metal_tiles(), **drum_tiles()}


def face(texture, uv=(0, 0, 16, 16)):
    return {"uv": uv, "texture": f"#{texture}"}


def box(start, end, material_name, **overrides):
    return {"from": start, "to": end,
            "faces": {direction: overrides.get(direction, face(material_name)) for direction in FACES}}


def rotated(part, axis, angle, origin):
    return {**part, "rotation": {"origin": origin, "axis": axis, "angle": angle}}


def lion(left):
    # Left and right are relative to the gate looking out. Each inner paw is raised.
    raised, planted = (3, 10) if left else (10, 3)
    elements = [
        box((0, 0, 0), (16, 2, 16), "stone"),
        box((1, 2, 1), (15, 6, 15), "plinth", up=face("stone")),
        box((2.5, 6, 1.75), (13.5, 15, 10), "lion_flank", up=face("stone"), south=face("stone")),
        box((4, 11.75, 5), (12, 20, 12), "stone", south=face("lion_mane")),
        box((planted, 6, 9), (planted + 3, 16, 14), "stone", south=face("lion_paw")),
        box((raised, 10, 9), (raised + 3, 17, 14), "stone", south=face("lion_paw")),
        box((2, 16.5, 3.5), (14, 26.5, 12), "lion_mane"),
        box((3.75, 18, 7.5), (12.25, 27, 13), "stone", south=face("lion_face")),
        box((4, 18.25, 12.5), (12, 22.1, 15), "stone", south=face("lion_muzzle")),
        box((3, 25.5, 7.5), (5.5, 29, 11.5), "stone"),
        box((10.5, 25.5, 7.5), (13, 29, 11.5), "stone"),
    ]
    if left:
        elements.append(box((2.2, 6, 10), (7.1, 10.25, 15), "lion_ball"))
    else:
        elements.extend((box((9, 6, 10), (14, 8.6, 14), "stone"),
                         box((10, 8.3, 11.5), (13.5, 11, 14.6), "stone", south=face("lion_cub"))))
    return elements


def hitching_post():
    return [
        box((4, 0, 4), (12, 2, 12), "stone"),
        box((5, 2, 5), (11, 13.5, 11), "stone", south=face("post_ring")),
        box((4.5, 13.5, 4.5), (11.5, 16, 11.5), "stone", south=face("post_cap")),
    ]


def medicine_cabinet():
    return [
        box((1, 0, 4), (15, 2, 13), "cabinet_wood"),
        box((1.5, 2, 4.5), (14.5, 9, 12.5), "cabinet_wood", south=face("cabinet_panel")),
        box((1, 9, 4), (15, 27, 13), "cabinet_wood", south=face("drawers")),
        box((0.5, 27, 3.5), (15.5, 29, 13.5), "cabinet_wood"),
    ]


def medicine_counter():
    return [
        box((0, 0, 2), (16, 2, 14), "cabinet_wood"),
        box((0, 2, 2.5), (16, 10, 13.5), "cabinet_wood", south=face("cabinet_panel")),
        box((0, 10, 2.5), (16, 14, 13.5), "cabinet_wood", south=face("drawers", (0, 0, 16, 4))),
        box((0, 14, 1), (16, 16, 15), "cabinet_wood", up=face("spruce")),
    ]


def market_canopy():
    poles = [box((x, 0, z), (x + 1.5, height, z + 1.5), "timber", up=face("endgrain"))
             for x in (0.5, 14) for z, height in ((1.5, 23), (13.5, 18.5))]
    roof = box((0, 20.25, -0.6), (16, 21.5, 16.6), "canvas",
               up=face("canvas_roof"), down=face("canvas_roof"))
    return [*poles,
            rotated(roof, "x", 22.5, (8, 20.25, 8)),
            box((0, 16, 15), (16, 18, 16), "canvas_hem")]


def general_stall():
    return [
        box((1, 0, 3), (15, 8, 13), "spruce", south=face("crate")),
        box((0, 8, 2), (16, 10, 14), "oak"),
        box((1.5, 10, 3), (8, 13, 8), "crate", up=face("oak")),
        box((2, 13, 3.5), (7.5, 14.5, 7.5), "canvas"),
        box((9, 10, 4), (14, 14, 9), "crock", up=face("bowl")),
        box((9.5, 14, 4.5), (13.5, 15, 8.5), "crock", up=face("bowl")),
        box((5, 10, 9), (9.5, 12, 13), "oak", up=face("endgrain")),
    ]


def snack_stall():
    return [
        box((1, 0, 3), (15, 9, 13), "spruce", south=face("cabinet_panel")),
        box((0, 9, 2), (16, 11, 14), "oak"),
        box((1, 11, 3), (7, 13, 10), "iron", up=face("brazier")),
        box((8, 11, 3), (14, 15, 10), "steamer", up=face("steamer_lid")),
        box((4, 11, 10), (7, 12.2, 13), "bowl"),
        box((9, 11, 10), (12, 12.2, 13), "bowl"),
    ]


def court_drum():
    feet = [box((x, 0, 3), (x + 3, 2.2, 13), "lacquer") for x in (0.5, 12.5)]
    uprights = [box((x, 2.2, 6), (x + 2, 13, 10), "lacquer") for x in (1.25, 12.75)]
    # Four intersecting strips close the octagon. Each strip draws only its outer walls
    # and its share of the hide. The tiny depth offsets keep the overlapping skins stable.
    def strip(half_width, half_height, offset, **faces):
        return {"from": (8 - half_width, 14 - half_height, 4 - offset),
                "to": (8 + half_width, 14 + half_height, 12 + offset), "faces": faces}

    r, a = DRUM_RADIUS, DRUM_FLAT
    inset = (1 - a / r) * 8
    horizontal = face("drum_hide", (0, inset, 16, 16 - inset))
    vertical = face("drum_hide", (inset, 0, 16 - inset, 16))
    stave, top = face("drum_stave"), face("drum_stave_top")
    diagonal = (face("drum_hide_rising"), face("drum_hide_falling"))
    sections = [strip(r, a, 0.02, north=horizontal, south=horizontal, east=stave, west=stave),
                strip(a, r, 0.03, north=vertical, south=vertical, up=top, down=top)]
    for index, angle in enumerate((45, -45)):
        part = strip(DRUM_DIAGONAL_LENGTH, DRUM_DIAGONAL_WIDTH, index * 0.01,
                     north=diagonal[1 - index], south=diagonal[index], east=stave, west=stave)
        sections.append(rotated(part, "z", angle, (8, 14, 8)))
    return [*feet, *uprights, box((1, 6, 5.5), (15, 8.5, 10.5), "lacquer"), *sections]


def bronze_bell():
    inner = face("bell_inside")
    rim = face("bell_rim")
    return [
        box((3.5, 3, 3.5), (12.5, 12, 12.5), "bell_cast", up=face("bronze"), down=inner),
        box((4.5, 12, 4.5), (11.5, 13, 11.5), "bronze"),
        box((5, 13, 7), (6.5, 15, 9), "bronze"),
        box((9.5, 13, 7), (11, 15, 9), "bronze"),
        box((5, 15, 7), (11, 16, 9), "bronze"),
        box((1.5, 1, 1.5), (14.5, 3.5, 4), "bell_rim", south=inner),
        box((1.5, 1, 12), (14.5, 3.5, 14.5), "bell_rim", north=inner),
        box((1.5, 1, 4), (4, 3.5, 12), "bell_rim", east=inner, west=rim),
        box((12, 1, 4), (14.5, 3.5, 12), "bell_rim", west=inner, east=rim),
        box((7, 0, 7), (9, 3, 9), "bell_inside"),
    ]


def box_bellows():
    return [
        box((0.5, 0, 4), (12.5, 8, 12), "bellows_panel",
            south=face("bellows_valve"), east=face("endgrain")),
        box((0, 8, 3.5), (13, 9.5, 12.5), "spruce"),
        box((12, 3.5, 7.25), (15, 4.75, 8.75), "spruce"),
        box((14, 3, 5.5), (16, 5.25, 10.5), "spruce", east=face("endgrain")),
        box((1, 1.2, 11.8), (4.5, 3.5, 15), "iron"),
    ]


def smithing_anvil():
    horn = box((9.75, 11.25, 6), (16, 13.75, 10), "iron", up=face("anvil_top"))
    return [
        box((3, 0, 3), (13, 6, 13), "timber", up=face("endgrain")),
        box((3, 6, 4), (13, 8, 12), "iron"),
        box((4.5, 8, 5.5), (10.5, 10.5, 10.5), "iron"),
        box((1.5, 10.5, 4.5), (11.5, 14, 11.5), "anvil_face", up=face("anvil_top")),
        rotated(horn, "z", -22.5, (10.5, 12.5, 8)),
    ]


def inventory_sprite(name):
    image = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(image)
    rect, poly, line, dot = draw.rectangle, draw.polygon, draw.line, draw.point
    if name in ("lion_left", "lion_right"):
        poly(((3, 14), (3, 11), (4, 10), (4, 6), (3, 5), (3, 3), (5, 1),
              (10, 1), (12, 3), (12, 8), (13, 11), (14, 12), (14, 14)), "#505652")
        rect((4, 12, 13, 13), "#93978f")
        line((5, 14, 12, 14), "#6d726d")
        poly(((4, 4), (6, 2), (10, 2), (11, 4), (11, 7), (9, 9), (5, 8)), "#8f938a")
        rect((5, 9, 10, 11), "#767c75")
        rect((5, 3, 9, 5), "#b0b1a0")
        dot(((5, 4), (8, 4)), "#545a56")
        rect((5, 5, 8, 6), "#a0a291")
        line((6, 6, 8, 6), "#555b56")
        line((6, 8, 6, 11), "#a8aa9d")
        line((10, 3, 10, 7, 9, 8), "#696f69")
        if name == "lion_left":
            rect((9, 10, 11, 11), "#a8a99b")
            dot((10, 10), "#d0cabb")
        else:
            rect((3, 10, 6, 11), "#a2a497")
            dot(((3, 9), (6, 9)), "#babab0")
            dot((4, 10), "#5c625c")
            image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    elif name == "hitching_post":
        poly(((4, 14), (4, 12), (5, 11), (5, 4), (4, 4), (4, 2), (7, 1),
              (10, 2), (10, 5), (9, 5), (9, 11), (11, 12), (11, 14)), "#535a55")
        rect((6, 4, 8, 12), "#899085")
        poly(((5, 2), (7, 1), (9, 2), (9, 3), (5, 3)), "#a4aa9b")
        rect((5, 12, 10, 13), "#9da294")
        draw.ellipse((6, 5, 8, 8), outline="#444945")
        dot((6, 6), "#b0aea4")
    elif name in ("medicine_cabinet", "medicine_counter"):
        tall = name == "medicine_cabinet"
        y = 1 if tall else 5
        poly(((2, y + 1), (5, y), (13, y), (14, y + 2), (14, 13), (12, 15),
              (2, 14)), "#4c2c22")
        rect((3, y + 2, 10, 13), "#733e2c")
        poly(((11, y + 2), (13, y + 1), (13, 12), (11, 14)), "#5d3427")
        line((3, y + 1, 11, y + 1, 13, y), "#b57b4f")
        for row in range(y + 3, 11 if tall else 10, 2):
            for x in (3, 6, 9):
                rect((x, row, x + 1, row + 1), "#965637")
                dot((x + 1, row + 1), "#c99b58")
        line((4, 12, 9, 12), "#986143")
    elif name == "market_canopy":
        rect((2, 6, 3, 14), "#64482e")
        rect((12, 6, 13, 14), "#694c30")
        line((2, 8, 2, 13), "#a17d4e")
        line((12, 8, 12, 13), "#947247")
        poly(((1, 5), (5, 2), (13, 2), (15, 5), (15, 8), (1, 8)), "#756a4e")
        poly(((2, 5), (5, 3), (12, 3), (14, 5)), "#c7bd96")
        line((6, 3, 4, 5), "#a69571")
        line((10, 3, 11, 5), "#d8cda3")
        line((2, 6, 14, 6), "#b4a980")
        line((2, 7, 14, 7), "#587066")
    elif name in ("general_stall", "snack_stall"):
        poly(((1, 8), (4, 6), (14, 6), (15, 8), (14, 10), (14, 13), (11, 15),
              (2, 14), (2, 10), (1, 9)), "#523921")
        rect((3, 10, 11, 13), "#8f6c41")
        poly(((2, 8), (5, 7), (13, 7), (14, 8), (11, 9), (2, 9)), "#bf9b62")
        line((12, 10, 12, 13), "#765733")
        if name == "general_stall":
            rect((3, 5, 8, 7), "#806043")
            rect((4, 4, 7, 5), "#b8ab84")
            poly(((10, 7), (9, 5), (9, 3), (10, 3), (10, 2), (12, 2), (12, 3),
                  (13, 4), (13, 6), (12, 7)), "#736457")
            line((10, 3, 12, 3), "#c0a889")
            line((4, 13, 9, 10), "#ac8853")
        else:
            rect((3, 5, 7, 7), "#484341")
            line((4, 5, 6, 5), "#af4c35")
            poly(((8, 6), (8, 3), (9, 2), (12, 2), (13, 3), (13, 6), (12, 7),
                  (9, 7)), "#8a6538")
            line((9, 3, 12, 3), "#d9b678")
            line((9, 5, 12, 5), "#c39a57")
            line((4, 11, 10, 11), "#6f4c2d")
    elif name == "court_drum":
        rect((2, 8, 3, 13), "#74372d")
        rect((12, 8, 13, 13), "#74372d")
        rect((1, 13, 4, 14), "#8a4836")
        rect((11, 13, 14, 14), "#8a4836")
        line((3, 11, 12, 11), "#a05540")
        poly(((2, 4), (5, 1), (11, 1), (14, 4), (14, 8), (11, 11), (5, 11),
              (2, 8)), "#713a2c")
        poly(((3, 4), (5, 2), (10, 2), (12, 4), (12, 8), (10, 10), (5, 10),
              (3, 8)), "#bd9a63")
        line((4, 5, 6, 3, 9, 3, 11, 5), "#e4c397")
        line((5, 8, 6, 9, 10, 9), "#a68151")
        line((13, 5, 13, 8), "#a6684a")
    elif name == "bronze_bell":
        rect((6, 1, 9, 3), "#705333")
        line((7, 1, 8, 1), "#b38a50")
        poly(((5, 3), (10, 3), (12, 6), (12, 10), (14, 12), (14, 13), (12, 14),
              (3, 14), (1, 13), (1, 12), (3, 10), (3, 6)), "#604830")
        poly(((5, 4), (9, 4), (11, 6), (11, 10), (12, 11), (3, 11), (4, 8),
              (4, 6)), "#987444")
        line((4, 6, 5, 5, 9, 5), "#be985d")
        line((2, 12, 13, 12), "#b28d53")
        line((5, 9, 5, 7, 6, 6), "#af8851")
        dot(((10, 8), (10, 9)), "#697768")
        rect((7, 14, 8, 15), "#6c5031")
    elif name == "box_bellows":
        poly(((1, 6), (4, 3), (11, 3), (12, 5), (12, 7), (15, 7), (15, 10),
              (12, 10), (12, 12), (9, 14), (1, 13)), "#4c3928")
        poly(((2, 6), (5, 4), (11, 4), (10, 6)), "#a78351")
        rect((2, 7, 9, 12), "#795b39")
        line((3, 7, 3, 12), "#af8a57")
        line((8, 7, 8, 12), "#94754a")
        rect((5, 8, 7, 10), "#524332")
        line((11, 8, 14, 8), "#a8885f")
        rect((1, 11, 2, 12), "#60615a")
    elif name == "smithing_anvil":
        poly(((1, 5), (5, 5), (6, 3), (13, 3), (15, 5), (13, 7), (11, 7),
              (11, 9), (12, 10), (12, 14), (3, 14), (3, 10), (5, 9), (5, 7),
              (2, 7)), "#36393a")
        poly(((4, 5), (6, 4), (13, 4), (14, 5), (12, 6), (5, 6)), "#818482")
        line((6, 7, 10, 7), "#5f6261")
        line((5, 9, 11, 9), "#656865")
        rect((4, 11, 11, 13), "#805d3c")
        line((5, 11, 5, 13), "#a07a4d")
        line((10, 11, 10, 13), "#65492e")
    return image


def block_specs():
    entries = (
        ("lion_left", "石狮子（左）", "Stone Lion (Left)", "stone", lion(True)),
        ("lion_right", "石狮子（右）", "Stone Lion (Right)", "stone", lion(False)),
        ("hitching_post", "拴马桩", "Hitching Post", "stone", hitching_post()),
        ("court_drum", "红架堂鼓", "Red-Framed Court Drum", "lacquer", court_drum()),
        ("medicine_cabinet", "药铺百子柜（整柜）", "Apothecary Drawer Cabinet", "cabinet_wood", medicine_cabinet()),
        ("medicine_counter", "药铺百子柜（柜台）", "Apothecary Drawer Counter", "cabinet_wood", medicine_counter()),
        ("market_canopy", "货摊布棚", "Market Canvas Canopy", "canvas", market_canopy()),
        ("general_stall", "杂货摊", "General Goods Stall", "oak", general_stall()),
        ("snack_stall", "小吃摊", "Snack Stall", "spruce", snack_stall()),
        ("bronze_bell", "铜钟", "Bronze Bell", "bronze", bronze_bell()),
        ("box_bellows", "木风箱", "Wooden Box Bellows", "spruce", box_bellows()),
        ("smithing_anvil", "铁砧", "Smithing Anvil", "iron", smithing_anvil()),
    )
    return [BlockSpec(*entry, inventory_sprite(entry[0])) for entry in entries]


def save_png(image, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def write_assets(specs, tiles):
    for name, image in tiles.items():
        save_png(image, ASSETS / f"textures/block/t6_{name}.png")
    for spec in specs:
        block_ref = f"beatjap:block/{spec.id}"
        item_ref = f"beatjap:item/{spec.id}"
        variants = {f"facing={direction}": {"model": block_ref, **({"y": yaw} if yaw else {})}
                    for direction, yaw in FACINGS.items()}
        materials = sorted({surface["texture"][1:] for part in spec.elements for surface in part["faces"].values()})
        put_json(ASSETS / f"blockstates/{spec.id}.json", {"variants": variants})
        put_json(ASSETS / f"models/block/{spec.id}.json", {
            "parent": "minecraft:block/block",
            "textures": {"particle": f"beatjap:block/t6_{spec.swatch}",
                         **{material: f"beatjap:block/t6_{material}" for material in materials}},
            "elements": spec.elements,
        })
        put_json(ASSETS / f"models/item/{spec.id}.json", {
            "parent": "minecraft:item/generated", "textures": {"layer0": item_ref},
        })
        put_json(ASSETS / f"items/{spec.id}.json", {
            "model": {"type": "minecraft:model", "model": item_ref},
        })
        save_png(spec.sprite, ASSETS / f"textures/item/{spec.id}.png")
    put_json(ROOT / "_lang_fragment.json", {
        "zh_cn": {f"block.beatjap.{spec.id}": spec.zh for spec in specs},
        "en_us": {f"block.beatjap.{spec.id}": spec.en for spec in specs},
    })


class Preview:
    def __init__(self, size, origin, scale, yaw, elevation=29, background=None):
        self.image = Image.new("RGBA", size, background)
        self.depths = [[-math.inf] * size[0] for _ in range(size[1])]
        self.origin = origin
        self.scale = scale
        self.cos_yaw, self.sin_yaw = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        self.cos_elev, self.sin_elev = math.cos(math.radians(elevation)), math.sin(math.radians(elevation))

    def project(self, point):
        x, y, z = point
        across = x * self.cos_yaw - z * self.sin_yaw
        forward = x * self.sin_yaw + z * self.cos_yaw
        return (self.origin[0] + self.scale * across,
                self.origin[1] + self.scale * (self.sin_elev * forward - self.cos_elev * y),
                self.cos_elev * forward + self.sin_elev * y)

    def render(self, elements, tiles, offset=(0, 0, 0), yaw=0):
        light = {"up": 1.0, "south": 0.91, "west": 0.77, "east": 0.76, "north": 0.82, "down": 0.59}
        yaw_rotation = {"axis": "y", "angle": -yaw, "origin": (8, 0, 8)}
        for part in elements:
            vertices = face_vertices(part)
            for direction, surface in part["faces"].items():
                points = vertices[direction]
                if "rotation" in part:
                    points = [rotate(point, part["rotation"]) for point in points]
                if yaw:
                    points = [rotate(point, yaw_rotation) for point in points]
                projected = [self.project(tuple(value + shift for value, shift in zip(point, offset)))
                             for point in points]
                paint_face(self.image, self.depths, projected, tiles[surface["texture"][1:]],
                           surface["uv"], light[direction])


def paste(image, sprite, xy):
    image.paste(sprite, xy, sprite.getchannel("A"))


def contact_sheet(specs, tiles):
    width, height = 1164, 852
    sheet = Image.new("RGB", (width, height), "#242a28")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=34)
    label = ImageFont.load_default(size=17)
    small = ImageFont.load_default(size=12)
    draw.text((22, 15), "County-town furnishings", fill="#f0e6cc", font=title)
    draw.text((23, 56), "BEATJAP / T6   ·   45° MODEL VIEW   ·   3 x 3 MATERIAL SWATCH   ·   INVENTORY SPRITE",
              fill="#b4b8a9", font=small)
    for index, spec in enumerate(specs):
        x, y = 22 + index % 4 * 284, 84 + index // 4 * 250
        draw.rectangle((x, y, x + 267, y + 233), fill="#333b37", outline="#4f5a52")
        draw.line((x + 177, y + 12, x + 177, y + 190), fill="#4f5a52")
        view = Preview((176, 189), (88, 149), 4.65, 45)
        floor = [(px, py) for px, py, _ in map(view.project, ((-8, 0, -8), (8, 0, -8),
                                                               (8, 0, 8), (-8, 0, 8)))]
        ImageDraw.Draw(view.image).polygon(floor, fill="#2a322e", outline="#535c52")
        view.render(spec.elements, tiles, offset=(-8, 0, -8))
        paste(sheet, view.image, (x, y + 5))

        swatch = Image.new("RGB", (48, 48))
        for dy in range(0, 48, 16):
            for dx in range(0, 48, 16):
                swatch.paste(tiles[spec.swatch], (dx, dy))
        sheet.paste(swatch.resize((72, 72), NEAREST), (x + 186, y + 16))
        draw.rectangle((x + 195, y + 112, x + 249, y + 166), fill="#272e2b", outline="#566359")
        paste(sheet, spec.sprite.resize((48, 48), NEAREST), (x + 199, y + 116))
        draw.line((x + 10, y + 197, x + 257, y + 197), fill="#4f5a52")
        draw.text((x + 10, y + 205), spec.en, fill="#eee3c9", font=label)
    save_png(sheet, ROOT / "_preview/gap_t6.png")


def vanilla_texture(client, path):
    with client.open(f"assets/minecraft/textures/{path}.png") as png:
        return Image.open(BytesIO(png.read())).convert("RGBA")


def steve(skin, tiles):
    parts = []
    dimensions = (
        ("head", (4, 24, 4), (8, 8, 8), (0, 0)),
        ("torso", (4, 12, 6), (8, 12, 4), (16, 16)),
        ("right_arm", (0, 12, 6), (4, 12, 4), (40, 16)),
        ("left_arm", (12, 12, 6), (4, 12, 4), (32, 48)),
        ("right_leg", (4, 0, 6), (4, 12, 4), (0, 16)),
        ("left_leg", (8, 0, 6), (4, 12, 4), (16, 48)),
    )
    for name, (x, y, z), (w, h, d), (u, v) in dimensions:
        regions = {
            "south": (u + d, v + d, u + d + w, v + d + h),
            "north": (u + d * 2 + w, v + d, u + d * 2 + w * 2, v + d + h),
            "east": (u + d + w, v + d, u + d * 2 + w, v + d + h),
            "west": (u, v + d, u + d, v + d + h),
            "up": (u + d, v, u + d + w, v + d),
            "down": (u + d + w, v, u + d + w * 2, v + d),
        }
        overrides = {}
        for direction, region in regions.items():
            texture = f"steve_{name}_{direction}"
            tiles[texture] = skin.crop(region).resize((16, 16), NEAREST)
            overrides[direction] = face(texture)
        parts.append(box((x * 0.9, y * 0.9, z * 0.9),
                         ((x + w) * 0.9, (y + h) * 0.9, (z + d) * 0.9), "", **overrides))
    return parts


def scene(specs, tiles, client):
    sheet = Image.new("RGB", (1380, 758), "#242a28")
    draw = ImageDraw.Draw(sheet)
    draw.text((32, 17), "A county-town street", fill="#f0e6cc", font=ImageFont.load_default(size=35))
    draw.text((34, 61), "BEATJAP / T6   ·   COURTHOUSE GATE, APOTHECARY, MARKET AND SMITHY",
              fill="#b4b8a9", font=ImageFont.load_default(size=14))

    terrain = ("stone", "stone_bricks", "smooth_stone", "spruce_log", "spruce_log_top",
               "spruce_planks", "dark_oak_planks", "deepslate_tiles", "packed_mud", "grass_block_side", "grass_block_top",
               "spruce_door_bottom", "spruce_door_top", "iron_bars")
    vanilla = {f"mc_{name}": vanilla_texture(client, f"block/{name}") for name in terrain}
    grass = vanilla["mc_grass_block_top"]
    vanilla["mc_grass_block_top"] = ImageChops.multiply(grass, Image.new("RGBA", grass.size, (148, 199, 89, 255)))
    tiles = {**tiles, **vanilla}
    player = steve(vanilla_texture(client, "entity/player/wide/steve"), tiles)
    by_name = {spec.name: spec.elements for spec in specs}
    view = Preview((1320, 614), (281, 205), 3.55, 25, elevation=29, background="#323d37")
    footprint = ((0, -10, 0), (288, -10, 0), (288, -10, 96), (0, -10, 96))
    ImageDraw.Draw(view.image).polygon([(x + 22, y + 9) for x, y, _ in map(view.project, footprint)], fill="#2b352f")

    def place(elements, x, y, z, yaw=0):
        view.render(elements, tiles, offset=(x * 16, y, z * 16), yaw=yaw)

    def masonry(name, x, y, z, high=16, top=None, **overrides):
        if top:
            overrides["up"] = face(f"mc_{top}")
        place([box((0, 0, 0), (16, high, 16), f"mc_{name}", **overrides)], x, y, z)

    def log(x, y, z):
        masonry("spruce_log", x, y, z, top="spruce_log_top", down=face("mc_spruce_log_top"))

    for x in range(18):
        for z in range(6):
            if (x in (0, 17) and z != 4) or (z == 5 and x % 7 in (0, 1, 2)):
                masonry("grass_block_side", x, -10, z, high=10, top="grass_block_top")
            elif z in (0, 1, 2) or (z == 3 and x in range(5, 11)):
                paving = "stone_bricks" if (x + z) % 4 else "smooth_stone"
                masonry("stone", x, -10, z, high=10, top=paving)
            else:
                masonry("stone", x, -10, z, high=10, top="packed_mud")

    # Shopfront at the left. The open bay keeps the drawer furniture in view.
    for x in range(1, 5):
        masonry("stone_bricks", x, 0, 0)
        masonry("spruce_planks", x, 16, 0)
        for z in (0, 1):
            masonry("dark_oak_planks", x, 32, z, high=7)
        masonry("dark_oak_planks", x, 39, 0, high=6)
    for x in (1, 4):
        for y in (0, 16):
            log(x, y, 1)
    place(by_name["medicine_cabinet"], 2, 0, 1.1)
    place(by_name["medicine_cabinet"], 3, 0, 1.1)
    place(by_name["medicine_counter"], 2, 0, 2.05)
    place(by_name["medicine_counter"], 3, 0, 2.05)

    # Courthouse posts and masonry, with the gate open behind the guardian pair.
    for x in (5, 9):
        for y in (0, 16, 32):
            masonry("stone_bricks", x, y, 0)
            log(x, y, 1)
    for x in (6, 7, 8):
        masonry("smooth_stone", x, 0, 2, high=3)
        masonry("stone_bricks", x, 0, -1)
        masonry("spruce_planks", x, 16, -1)
        for y, name in ((0, "spruce_door_bottom"), (16, "spruce_door_top")):
            if x != 7:
                place([box((0, 0, 7), (16, 16, 10), f"mc_{name}")], x, y, 0.55)
    for x in range(5, 10):
        masonry("spruce_planks", x, 40, 1, high=8)
        for z in range(3):
            masonry("deepslate_tiles", x, 48, z, high=6)
        masonry("deepslate_tiles", x, 54, 1, high=8)
    place(by_name["lion_right"], 5, 0, 2.85)
    place(by_name["lion_left"], 9, 0, 2.85)
    place(by_name["court_drum"], 4, 0, 2.65)
    place(by_name["hitching_post"], 10, 0, 3.75)
    place(by_name["bronze_bell"], 8, 19.2, 1.81)
    place([box((1, 0, 0), (3, 13, 2), "iron")], 8.375, 35, 2.25)

    for x, name in ((11, "general_stall"), (12, "snack_stall")):
        place(by_name["market_canopy"], x, 0, 2.22)
        place(by_name[name], x, 0, 2.32)

    # The forge borrows the yard's timber and shows the anvil and piston bellows at work height.
    for x in range(13, 17):
        masonry("stone_bricks", x, 0, 0)
        masonry("spruce_planks", x, 16, 0)
        for z in (0, 1):
            masonry("dark_oak_planks", x, 32, z, high=7)
        masonry("dark_oak_planks", x, 39, 0, high=6)
    for x in (13, 16):
        for y in (0, 16):
            log(x, y, 1)
    place([box((0, 0, 7), (16, 16, 9), "mc_iron_bars",
               south=face("mc_iron_bars"), north=face("mc_iron_bars"))], 16, 16, 1.65)
    place(by_name["smithing_anvil"], 14, 0, 2.4)
    masonry("stone_bricks", 15, 0, 1.9, high=8)
    place(by_name["box_bellows"], 15, 8, 1.9)
    place(player, 7.25, 0, 4.2, yaw=0)

    paste(sheet, view.image, (30, 90))
    draw.rectangle((30, 90, 1349, 703), outline="#526059")
    draw.text((33, 721), "Scale reference: vanilla Steve  ·  stone bricks, spruce, grass and doors from Minecraft 26.3",
              fill="#c7c7b3", font=ImageFont.load_default(size=15))
    save_png(sheet, ROOT / "_preview/gap_t6_scene.png")


def main(client_path):
    specs = block_specs()
    tiles = textures()
    with ZipFile(client_path) as client:
        write_assets(specs, tiles)
        preview_tiles = {name: image.convert("RGBA") for name, image in tiles.items()}
        contact_sheet(specs, preview_tiles)
        scene(specs, preview_tiles, client)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT, help="Minecraft 26.3 client jar for scene references")
    main(parser.parse_args().client_jar)
