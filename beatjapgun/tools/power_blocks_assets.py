"""Generate the gr-a7 generators and gr-a8 grid. Run with python -I and Pillow.

Entity textures are 16×16. UV rectangles are (u0, v0, u1, v1) in pixels,
with exclusive right/bottom edges and the origin at the top left.
The rotors face north by default, turn in the XY plane around the Z axle,
and rotate with the block's facing. Their geometry is supplied by code.

water_wheel.png
  (0, 0, 8, 5)   Rim/spoke broad faces. U runs along the timber.
  (8, 0, 16, 5)  Paddle broad faces. U runs across the wheel (along Z).
  (0, 6, 8, 9)   Rim/spoke/paddle narrow edges. U follows the long edge.
  (8, 6, 12, 10) End grain. Center the 3×3-block wheel on (8, 8, 0).

wind_turbine_blades.png
  (0, 0, 8, 12)  Sail front. V=0 at the tip, V=12 at the hub end.
  (8, 0, 16, 12) Sail back. Same tip-to-root direction.
  (0, 0, 2, 12)  Each long wood edge, tip to root.
  (0, 12, 8, 16) Short ends. Center the four blades on (8, 13, 0).
"""

import argparse
from io import BytesIO
import json
from math import cos, pi, radians, sin
from pathlib import Path
from random import Random
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageEnhance, ImageFont


TOOLS = Path(__file__).resolve().parent
WORKTREE = TOOLS.parents[1]
ASSETS = TOOLS.parent / "src/main/resources/assets/beatjapgun"
CLIENT_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
PREVIEW = WORKTREE / "_preview/art-gr-power.png"
FACING = {"north": 0, "east": 90, "south": 180, "west": 270}
NAMES = {
    "steam_generator": ("蒸汽锅炉发电机", "Steam Boiler Generator"),
    "charcoal_gas_generator": ("木炭煤气发电机", "Charcoal Gas Generator"),
    "diesel_generator": ("柴油发电机", "Diesel Generator"),
    "water_wheel_generator": ("水车发电机", "Water Wheel Generator"),
    "wind_turbine": ("木叶风力发电机", "Wooden-Bladed Wind Turbine"),
    "wire_post": ("接线柱", "Wire Post"),
    "power_cable": ("电缆", "Power Cable"),
    "battery_box": ("铅酸蓄电池组", "Lead-Acid Battery Bank"),
}

IRON = ("#555656", "#4c4e4f", "#5f605c", "#676761", "#585e5d")
GAS = ("#4b5557", "#42494d", "#555d5c", "#626a65", "#51595a")
GREEN = ("#626d51", "#576147", "#6d7758", "#737d60", "#646a55")
OAK = ("#8b693e", "#765433", "#9c7846", "#aa8350", "#5c432c")
DARK_OAK = ("#73563b", "#654931", "#836244", "#91704b", "#513b2b")
COPPER = ("#98664b", "#79492f", "#b58358", "#c39567", "#8b5a40")


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def save_png(path, image):
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def rects(draw, color, *regions):
    for region in regions:
        draw.rectangle(region, fill=color)


def material(name, width, height, colors, *, grain=False):
    """Palette clusters live in the top-left, at one texel per model pixel."""
    image = Image.new("RGB", (16, 16), colors[0])
    draw = ImageDraw.Draw(image)
    rng = Random("beatjapgun:gr-a7-a8:" + name)
    for _ in range(max(2, width * height // (13 if grain else 10))):
        x, y = rng.randrange(width), rng.randrange(height)
        end_x = min(width - 1, x + rng.randrange(2, 7) if grain else x + rng.randrange(1, 4))
        end_y = y if grain else min(height - 1, y + rng.randrange(2))
        draw.rectangle((x, y, end_x, end_y), fill=rng.choice(colors[1:]))
    return image


def edge(image, width, height, highlight, shadow):
    draw = ImageDraw.Draw(image)
    rects(draw, highlight, (0, 0, width - 1, 0), (0, 0, 0, height - 1))
    rects(draw, shadow, (width - 1, 1, width - 1, height - 1), (0, height - 1, width - 1, height - 1))


def rivets(draw, *points):
    for x, y in points:
        draw.point((x, y), fill="#323436")
        draw.point((x, y - 1), fill="#93938b")


def gauge(draw, x, y):
    # Five-pixel gauge with a square brass bezel and clipped corners.
    rects(draw, "#493b2c", (x + 1, y, x + 3, y + 4), (x, y + 1, x + 4, y + 3))
    rects(draw, "#c19d62", (x + 1, y, x + 3, y), (x, y + 1, x, y + 3))
    rects(draw, "#d8ca9c", (x + 1, y + 1, x + 3, y + 3))
    rects(draw, "#9b7851", (x + 1, y + 4, x + 3, y + 4), (x + 4, y + 1, x + 4, y + 3))
    draw.point((x + 3, y + 1), fill="#9c5040")
    draw.point((x + 2, y + 2), fill="#4f4234")


def cuboid(start, end, side, *, front=None, top=None, sides=None, uv=None, omit=()):
    width, height, depth = (b - a for a, b in zip(start, end))
    sizes = {
        "north": (width, height), "east": (depth, height),
        "south": (width, height), "west": (depth, height),
        "up": (width, depth), "down": (width, depth),
    }
    tiles = {"north": front or side, "up": top or side, **(sides or {})}
    faces = {
        face: {"texture": "#" + tiles.get(face, side), "uv": (uv or {}).get(face, [0, 0, w, h])}
        for face, (w, h) in sizes.items() if face not in omit
    }
    return {"from": start, "to": end, "faces": faces}


def full_uv(width, height):
    return {face: [0, 0, width, height] for face in (*FACING, "up", "down")}


def brickwork():
    image = Image.new("RGB", (16, 16), "#79716a")
    draw = ImageDraw.Draw(image)
    rng = Random("beatjapgun:steam-masonry")
    for y in (0, 3, 6, 9, 12, 15):
        for x in range(-3 if y % 2 else 0, 16, 6):
            tone = rng.choice(("#995d49", "#8d5446", "#a56750", "#985845"))
            draw.rectangle((x, y, x + 4, y + 1), fill=tone)
            draw.line((x, y, x + 3, y), fill="#ad755d")
    return image


def steam_generator():
    brick = brickwork()
    hearth = brick.copy()
    draw = ImageDraw.Draw(hearth)
    rects(draw, "#473e37", (3, 0, 10, 5), (4, 6, 9, 6))
    rects(draw, "#77706a", (4, 0, 9, 0), (3, 1, 3, 3))
    rects(draw, "#2c2a27", (4, 2, 9, 4))
    rects(draw, "#594339", (4, 5, 9, 5))
    draw.point((3, 4), fill="#947054")

    shell = material("boiler", 12, 8, IRON)
    draw = ImageDraw.Draw(shell)
    rects(draw, "#82817a", (0, 0, 11, 0), (0, 1, 1, 1), (10, 1, 11, 1))
    rects(draw, "#3c3d3d", (0, 2, 1, 6), (10, 2, 11, 6), (0, 7, 11, 7))
    rects(draw, "#6d6a60", (2, 6, 9, 6))
    rivets(draw, (1, 2), (10, 2), (1, 6), (10, 6))
    panel = shell.copy()
    gauge(ImageDraw.Draw(panel), 3, 1)

    cap = material("boiler_lid", 12, 12, IRON)
    draw = ImageDraw.Draw(cap)
    edge(cap, 12, 12, "#88847a", "#3e4141")
    draw.rectangle((3, 3, 8, 8), outline="#3a3d3e")
    rects(draw, "#77776f", (4, 4, 7, 4), (4, 5, 4, 7))
    rivets(draw, (1, 2), (10, 2), (1, 10), (10, 10))

    embers = Image.new("RGB", (16, 16), "#713d2d")
    draw = ImageDraw.Draw(embers)
    rects(draw, "#4a3028", (0, 0, 1, 0), (4, 0, 5, 1))
    rects(draw, "#bd592e", (1, 1, 4, 2), (3, 0, 3, 0))
    rects(draw, "#e68c43", (1, 2, 5, 2), (3, 1, 3, 1))
    rects(draw, "#f2bb69", (2, 2, 3, 2))

    body = [
        cuboid((1, 0, 1), (15, 7, 15), "brick", front="hearth"),
        cuboid((2, 7, 2), (14, 15, 14), "shell", front="panel", top="cap"),
        cuboid((6, 15, 6), (10, 16, 10), "iron", uv=full_uv(4, 4)),
    ]
    fire = cuboid((5, 2, .99), (11, 5, .99), "embers", omit=("south", "up", "down", "east", "west"))
    fire["light_emission"] = 8
    tiles = dict(brick=brick, hearth=hearth, shell=shell, panel=panel, cap=cap, embers=embers)
    return tiles, body, [*body, fire], "shell"


def charcoal_gas_generator():
    tank = material("gas_tank", 10, 10, GAS)
    draw = ImageDraw.Draw(tank)
    rects(draw, "#69716e", (0, 0, 9, 0), (1, 2, 1, 6), (2, 8, 8, 8))
    rects(draw, "#383e40", (0, 1, 0, 8), (9, 1, 9, 9), (0, 9, 8, 9))
    rects(draw, "#60564b", (0, 7, 9, 7))
    front = tank.copy()
    draw = ImageDraw.Draw(front)
    rects(draw, "#323638", (2, 2, 7, 5))
    rects(draw, "#646160", (2, 2, 7, 2), (2, 3, 2, 4))
    rects(draw, "#987953", (6, 3, 8, 3), (7, 4, 7, 4))
    rivets(draw, (1, 8), (8, 8))

    lid = material("gas_lid", 10, 10, GAS)
    draw = ImageDraw.Draw(lid)
    edge(lid, 10, 10, "#757b72", "#363c3f")
    rects(draw, "#353b3d", (2, 1, 7, 5))
    rects(draw, "#555a57", (3, 2, 6, 4))
    rects(draw, "#a17a52", (4, 3, 5, 3))

    stack = material("stack", 4, 4, IRON)
    draw = ImageDraw.Draw(stack)
    edge(stack, 4, 4, "#827d72", "#3b3d3d")
    rects(draw, "#2d2b28", (1, 1, 2, 2))
    body = [
        cuboid((2, 0, 2), (14, 2, 14), "iron"),
        cuboid((3, 2, 3), (13, 12, 13), "tank", front="front", top="lid"),
        cuboid((8, 12, 8), (11, 15, 11), "iron"),
        cuboid((7, 15, 7), (11, 16, 11), "iron", top="stack",
               uv={face: [0, 0, 4, 1] for face in FACING}),
    ]
    return dict(tank=tank, front=front, lid=lid, stack=stack), body, body, "tank"


def diesel_generator():
    green = material("engine_enamel", 10, 10, GREEN)
    edge(green, 10, 10, "#879070", "#414939")
    draw = ImageDraw.Draw(green)
    rects(draw, "#4d573e", (1, 2, 8, 2), (1, 7, 8, 7))
    rects(draw, "#798063", (2, 3, 7, 3))
    rects(draw, "#777661", (1, 5, 2, 5), (8, 6, 8, 6))

    cylinder = material("cylinder", 8, 6, GREEN)
    draw = ImageDraw.Draw(cylinder)
    for x in (1, 3, 5):
        rects(draw, "#414b38", (x, 0, x, 5))
        rects(draw, "#82896a", (x + 1, 0, x + 1, 4))
    rects(draw, "#303530", (0, 5, 7, 5))

    wheel = Image.new("RGB", (16, 16), "#373d38")
    draw = ImageDraw.Draw(wheel)
    draw.polygon(((3, 0), (6, 0), (9, 3), (9, 6), (6, 9), (3, 9), (0, 6), (0, 3)), fill="#777b70")
    draw.polygon(((3, 1), (6, 1), (8, 3), (8, 6), (6, 8), (3, 8), (1, 6), (1, 3)), fill="#252b29")
    rects(draw, "#a0a095", (3, 0, 6, 0), (0, 3, 0, 5))
    rects(draw, "#555b55", (9, 4, 9, 6), (3, 9, 6, 9))
    spokes = (
        [(2, 4), (7, 4), (4, 2), (4, 7)],
        [(2, 2), (7, 7), (2, 7), (7, 2)],
    )
    frame = wheel.copy()
    for tile, paths in zip((wheel, frame), spokes):
        draw = ImageDraw.Draw(tile)
        draw.line(paths[:2], fill="#716d5e")
        draw.line(paths[2:], fill="#716d5e")
        rects(draw, "#a89677", (4, 4, 5, 5))
        draw.point((5, 5), fill="#60584c")
    animation = Image.new("RGB", (16, 32))
    animation.paste(wheel, (0, 0))
    animation.paste(frame, (0, 16))

    skid = material("diesel_skid", 14, 13, IRON)
    rects(ImageDraw.Draw(skid), "#7e7e71", (0, 0, 13, 0), (0, 12, 13, 12))
    body = [
        cuboid((1, 0, 2), (15, 2, 15), "iron", top="skid"),
        cuboid((2, 2, 8), (15, 9, 14), "green",
               uv={face: [0, 0, 10, 7] for face in ("north", "south")}),
        cuboid((6, 5, 5), (14, 11, 12), "green", front="cylinder", top="cylinder",
               uv={"up": [0, 0, 8, 6]}),
        cuboid((9, 11, 10), (12, 13, 13), "iron"),
        cuboid((1, 2, 3), (11, 12, 5), "iron", front="wheel"),
    ]
    tiles = dict(green=green, cylinder=cylinder, wheel=wheel, wheel_active=animation, skid=skid)
    return tiles, body, body, "green"


def water_wheel_generator():
    boards = material("water_box", 12, 10, OAK, grain=True)
    draw = ImageDraw.Draw(boards)
    rects(draw, "#b38d57", (0, 0, 11, 0), (2, 4, 10, 4), (2, 7, 10, 7))
    rects(draw, "#62492f", (0, 3, 11, 3), (0, 6, 11, 6), (0, 9, 11, 9))
    rects(draw, "#705239", (10, 1, 11, 9), (0, 1, 0, 8))
    rects(draw, "#9c784e", (1, 1, 1, 8), (10, 1, 10, 8))
    rivets(draw, (1, 2), (10, 2), (1, 8), (10, 8))

    top = material("water_lid", 12, 11, OAK, grain=True)
    draw = ImageDraw.Draw(top)
    rects(draw, "#684c35", (0, 3, 11, 3), (0, 7, 11, 7))
    rects(draw, "#555651", (2, 0, 3, 10), (8, 0, 9, 10))
    rects(draw, "#77776c", (2, 0, 2, 10), (8, 0, 8, 10))
    rivets(draw, (2, 2), (8, 2), (2, 9), (8, 9))

    bearing = material("water_bearing", 6, 6, IRON)
    edge(bearing, 6, 6, "#8c8b7e", "#303333")
    rects(ImageDraw.Draw(bearing), "#3e3c35", (1, 1, 4, 4))
    body = [
        cuboid((1, 0, 3), (4, 3, 15), "timber"),
        cuboid((12, 0, 3), (15, 3, 15), "timber"),
        cuboid((2, 3, 4), (14, 13, 15), "boards", top="top"),
        cuboid((5, 5, 2), (11, 11, 4), "iron", front="bearing"),
        cuboid((6, 6, 0), (10, 10, 2), "shaft", uv=full_uv(4, 4)),
    ]
    return dict(boards=boards, top=top, bearing=bearing), body, body, "boards"


def wind_turbine():
    mast = material("wind_mast", 13, 4, DARK_OAK, grain=True).transpose(Image.Transpose.TRANSPOSE)
    draw = ImageDraw.Draw(mast)
    rects(draw, "#a38158", (0, 0, 0, 12))
    rects(draw, "#523c29", (3, 0, 3, 12))
    rects(draw, "#535550", (0, 9, 3, 10))
    rects(draw, "#797a6d", (0, 9, 3, 9))

    nacelle = material("wind_case", 11, 6, OAK, grain=True)
    draw = ImageDraw.Draw(nacelle)
    rects(draw, "#d0a773", (0, 0, 10, 0), (2, 3, 9, 3))
    rects(draw, "#735033", (0, 2, 10, 2), (0, 5, 10, 5))
    rects(draw, "#565b57", (0, 0, 1, 5), (9, 0, 10, 5))
    rivets(draw, (1, 3), (9, 3))
    roof = material("wind_roof", 10, 12, IRON)
    draw = ImageDraw.Draw(roof)
    edge(roof, 10, 12, "#8c8c7e", "#363a3a")
    rects(draw, "#72746b", (2, 1, 2, 10), (7, 1, 7, 10))
    body = [
        cuboid((5, 0, 6), (11, 2, 12), "iron"),
        cuboid((6, 2, 7), (10, 13, 11), "mast"),
        cuboid((4, 10, 3), (12, 15, 14), "nacelle", front="iron"),
        cuboid((3, 15, 2), (13, 16, 14), "iron", top="roof"),
        cuboid((6, 11, 0), (10, 15, 3), "shaft", uv=full_uv(4, 4)),
    ]
    return dict(mast=mast, nacelle=nacelle, roof=roof), body, body, "nacelle"


def entity_tiles():
    wheel = Image.new("RGB", (16, 16), "#66482e")
    draw = ImageDraw.Draw(wheel)
    rects(draw, "#8e673c", (0, 1, 7, 3), (0, 6, 7, 7))
    rects(draw, "#aa814c", (0, 0, 7, 0), (4, 1, 6, 1), (2, 6, 6, 6))
    rects(draw, "#745336", (3, 2, 6, 2), (0, 3, 2, 3), (0, 8, 7, 8))
    rects(draw, "#ae844e", (8, 0, 15, 4))
    rects(draw, "#c29a60", (8, 0, 15, 0), (10, 2, 12, 2), (13, 3, 15, 3))
    rects(draw, "#91693d", (8, 4, 15, 4), (9, 3, 10, 3), (13, 1, 14, 1), (9, 7, 11, 8))
    rects(draw, "#a47d4f", (8, 6, 11, 6), (8, 7, 8, 8))
    rivets(draw, (1, 2), (6, 2))

    sails = Image.new("RGB", (16, 16), "#806345")
    draw = ImageDraw.Draw(sails)
    for u, cloth, seam in ((0, "#c7b78f", "#9b8e6e"), (8, "#b3a383", "#8f8265")):
        rects(draw, cloth, (u + 2, 1, u + 6, 10))
        rects(draw, seam, (u + 2, 4, u + 6, 4), (u + 2, 8, u + 6, 8), (u + 6, 1, u + 6, 10))
        rects(draw, "#64503a", (u + 1, 0, u + 1, 11), (u + 7, 0, u + 7, 11))
        rects(draw, "#a28255", (u, 1, u, 10), (u + 2, 0, u + 6, 0), (u + 2, 11, u + 6, 11))
        rects(draw, "#d2c29c", (u + 3, 2, u + 4, 2), (u + 3, 6, u + 5, 6))
        draw.point((u, 10), fill="#555550")
    rects(draw, "#a9885a", (0, 12, 7, 12), (2, 14, 5, 14))
    rects(draw, "#584634", (0, 15, 7, 15))
    return {"water_wheel": wheel, "wind_turbine_blades": sails}


def wire_post():
    post = material("wire_post", 12, 4, DARK_OAK, grain=True).transpose(Image.Transpose.TRANSPOSE)
    edge(post, 4, 12, "#9a774e", "#4b3929")
    arm = material("wire_crossarm", 12, 3, OAK, grain=True)
    rects(ImageDraw.Draw(arm), "#bc945e", (0, 0, 11, 0))
    mount = material("wire_wall_mount", 8, 10, DARK_OAK)
    edge(mount, 8, 10, "#a17b50", "#4a392c")
    rivets(ImageDraw.Draw(mount), (1, 2), (6, 2), (1, 8), (6, 8))
    porcelain = Image.new("RGB", (16, 16), "#d9d4bf")
    draw = ImageDraw.Draw(porcelain)
    rects(draw, "#efead5", (0, 0, 2, 0))
    rects(draw, "#aaa99e", (0, 1, 2, 1), (2, 2, 2, 3))
    rects(draw, "#c3c0ae", (0, 3, 2, 3))
    rects(draw, "#725642", (1, 5, 2, 5))
    rects(draw, "#aa8259", (1, 6, 2, 6))

    stand = [
        cuboid((6, 0, 6), (10, 11, 10), "post"),
        cuboid((2, 10, 6), (14, 12, 10), "arm", top="timber"),
    ]
    wall = [
        cuboid((4, 3, 14), (12, 13, 16), "mount"),
        cuboid((6, 6, 9), (10, 9, 14), "timber"),
        cuboid((2, 7, 7), (14, 9, 10), "arm", top="timber"),
    ]
    for parts, y, z in ((stand, 12, 6.5), (wall, 9, 7)):
        for x in (3, 10):
            parts.append(cuboid((x, y, z), (x + 3, y + 4, z + 3), "porcelain",
                               uv={"up": [0, 4, 3, 7]}))
    return dict(post=post, arm=arm, mount=mount, porcelain=porcelain), stand, wall


def power_cable():
    rubber = Image.new("RGB", (16, 16), "#272a2a")
    draw = ImageDraw.Draw(rubber)
    rects(draw, "#454a49", (0, 0, 0, 5), (4, 0, 7, 0))
    rects(draw, "#393e3e", (1, 0, 1, 5), (4, 1, 7, 2))
    rects(draw, "#4c504d", (5, 1, 6, 1))
    rects(draw, "#1d2020", (4, 3, 7, 3))
    rects(draw, "#84634b", (5, 0, 6, 0), (5, 3, 6, 3))
    rects(draw, "#b58a64", (5, 0, 5, 0))
    coupling = material("cable_coupling", 4, 2, COPPER)
    rects(ImageDraw.Draw(coupling), "#b07f58", (0, 0, 3, 0))
    rects(ImageDraw.Draw(coupling), "#71482f", (0, 1, 3, 1))
    center = [
        cuboid((6, 0, 6), (10, 2, 10), "rubber", uv={"up": [4, 0, 8, 4]}),
    ]
    arm = [
        cuboid((7, 0, 0), (9, 1, 4), "rubber", uv={"up": [0, 0, 2, 4]},
               omit=("north", "south")),
        cuboid((6.5, 0, 4), (9.5, 1.5, 6), "coupling", uv=full_uv(3, 2)),
    ]
    return dict(rubber=rubber, coupling=coupling), center, arm


def battery_box():
    frame = material("battery_wood", 14, 10, DARK_OAK, grain=True)
    draw = ImageDraw.Draw(frame)
    rects(draw, "#a07951", (0, 0, 13, 0), (1, 1, 1, 8), (12, 1, 12, 8))
    rects(draw, "#4b3828", (0, 9, 13, 9), (13, 1, 13, 8))
    glass = frame.copy()
    draw = ImageDraw.Draw(glass)
    rects(draw, "#343d3d", (2, 2, 11, 7))
    rects(draw, "#525f5d", (3, 3, 10, 6))
    for x in (3, 6, 9):
        rects(draw, "#848d85", (x, 3, x + 1, 6))
        rects(draw, "#636e68", (x + 1, 4, x + 1, 6))
    rects(draw, "#b2bab0", (3, 2, 6, 2), (3, 3, 3, 4), (10, 3, 10, 3))
    rects(draw, "#647b77", (3, 7, 10, 7), (11, 3, 11, 6))
    rivets(draw, (1, 2), (12, 2), (1, 8), (12, 8))

    lid = material("battery_lid", 14, 12, DARK_OAK, grain=True)
    draw = ImageDraw.Draw(lid)
    edge(lid, 14, 12, "#ac8357", "#513a27")
    rects(draw, "#4a4840", (2, 2, 11, 9))
    rects(draw, "#636055", (3, 3, 6, 8), (8, 3, 10, 8))
    rects(draw, "#353933", (7, 3, 7, 8))
    terminal = material("battery_terminals", 3, 3, COPPER)
    rects(ImageDraw.Draw(terminal), "#c39b6e", (0, 0, 2, 0), (0, 1, 0, 1))
    rects(ImageDraw.Draw(terminal), "#684c3d", (2, 1, 2, 2))
    body = [
        cuboid((1, 0, 2), (15, 10, 14), "frame", front="glass", sides={"south": "glass"}),
        cuboid((1, 10, 2), (15, 12, 14), "timber", top="lid"),
        cuboid((4, 12, 6), (7, 14, 9), "terminal"),
        cuboid((9, 12, 6), (12, 14, 9), "terminal"),
    ]
    return dict(frame=frame, glass=glass, lid=lid, terminal=terminal), body


def apply_model(name, angle=0):
    data = {"model": f"beatjapgun:block/{name}"}
    if angle:
        data["y"] = angle
    return data


def machine_state(name, powered=True):
    parts = []
    for direction, angle in FACING.items():
        for state in ("false", "true") if powered else (None,):
            match = {"facing": direction}
            if state is not None:
                match["active"] = state
            model = name + "_active" if state == "true" else name
            parts.append({"when": match, "apply": apply_model(model, angle)})
    parts.append({"when": {"damaged": "true"}, "apply": apply_model("damaged_overlay")})
    return {"multipart": parts}


def write_model(name, parts, particle, materials, *, display=None):
    used = {face["texture"][1:] for part in parts for face in part["faces"].values()}
    textures = {material: f"beatjapgun:block/{materials[material]}" for material in sorted(used)}
    textures["particle"] = "#" + particle
    model = {"parent": "minecraft:block/block", "textures": textures, "elements": parts}
    if display:
        model["display"] = display
    save_json(ASSETS / f"models/block/{name}.json", model)


def write_textures(name, tiles):
    materials = {"iron": "power_cast_iron", "timber": "power_timber", "shaft": "power_shaft"}
    for tile, image in tiles.items():
        materials[tile] = f"{name}_{tile}"
        save_png(ASSETS / f"textures/block/{materials[tile]}.png", image)
    return materials


def write_wire_post_state():
    # Facing names the supporting wall. The unrotated mount rests against the south face.
    variants = {"facing=up": apply_model("wire_post")}
    for direction, angle in FACING.items():
        variants[f"facing={direction}"] = apply_model("wire_post_wall", (angle + 180) % 360)
    save_json(ASSETS / "blockstates/wire_post.json", {"variants": variants})


def write_assets():
    iron = material("cast_iron", 16, 16, IRON)
    rects(ImageDraw.Draw(iron), "#72746e", (0, 0, 15, 0))
    timber = material("endless_timber", 16, 16, DARK_OAK, grain=True)
    rects(ImageDraw.Draw(timber), "#97734d", (0, 0, 15, 0), (1, 3, 12, 3))
    shaft = material("shaft", 4, 4, IRON)
    edge(shaft, 4, 4, "#a3a094", "#393d3c")
    rects(ImageDraw.Draw(shaft), "#9e8863", (1, 1, 2, 2))
    write_textures("power", dict(cast_iron=iron, timber=timber, shaft=shaft))

    for make in (steam_generator, charcoal_gas_generator, diesel_generator, water_wheel_generator, wind_turbine):
        name = make.__name__
        tiles, idle, active, particle = make()
        materials = write_textures(name, tiles)
        write_model(name, idle, particle, materials)
        if active is not idle:
            write_model(name + "_active", active, particle, materials)
        else:
            # Smoke and rotor motion are supplied by code. The diesel also
            # retains the same geometry while replacing the flywheel sprite.
            live_model = {"parent": f"beatjapgun:block/{name}"}
            if name == "diesel_generator":
                live_model["textures"] = {"wheel": "beatjapgun:block/diesel_generator_wheel_active"}
            save_json(ASSETS / f"models/block/{name}_active.json", live_model)
        save_json(ASSETS / f"blockstates/{name}.json", machine_state(name))

    save_json(ASSETS / "textures/block/diesel_generator_wheel_active.png.mcmeta",
              {"animation": {"frametime": 2, "frames": [0, 1]}})
    for name, image in entity_tiles().items():
        save_png(ASSETS / f"textures/entity/{name}.png", image)

    tiles, stand, wall = wire_post()
    materials = write_textures("wire_post", tiles)
    write_model("wire_post", stand, "post", materials)
    write_model("wire_post_wall", wall, "mount", materials)
    write_wire_post_state()

    tiles, center, arm = power_cable()
    materials = write_textures("power_cable", tiles)
    # Keep the ground cable recognizable in the inventory.
    write_model("power_cable", center, "rubber", materials, display={"gui": {
        "rotation": [30, 225, 0], "translation": [0, 8, 0], "scale": [1.3, 1.3, 1.3],
    }})
    write_model("power_cable_side", arm, "rubber", materials)
    cable = [{"apply": apply_model("power_cable")}]
    for direction, angle in FACING.items():
        cable.append({"when": {direction: "true"}, "apply": apply_model("power_cable_side", angle)})
    save_json(ASSETS / "blockstates/power_cable.json", {"multipart": cable})

    tiles, body = battery_box()
    materials = write_textures("battery_box", tiles)
    write_model("battery_box", body, "frame", materials)
    save_json(ASSETS / "blockstates/battery_box.json", machine_state("battery_box", powered=False))

    for name in NAMES:
        save_json(ASSETS / f"items/{name}.json",
                  {"model": {"type": "minecraft:model", **apply_model(name)}})
    save_json(WORKTREE / "_lang_fragment.json",
              {locale: {f"block.beatjapgun.{name}": labels[index] for name, labels in NAMES.items()}
               for index, locale in enumerate(("zh_cn", "en_us"))})


def rotated(parts, axis, angle, origin):
    return [{**part, "rotation": {"origin": origin, "axis": axis, "angle": angle}} for part in parts]


def wheel_preview(active):
    """Approximate the code-rendered 3×3 wheel with the documented atlas."""
    origin = (8, 8, 0)
    phase = 15 if active else 0
    rim_uv = full_uv(8, 5)
    for face in ("up", "down", "east", "west"):
        rim_uv[face] = [0, 6, 8, 9]
    paddle_uv = full_uv(8, 5)
    for face in ("up", "down", "east", "west"):
        paddle_uv[face] = [8, 0, 16, 5]
    for face in ("north", "south"):
        paddle_uv[face] = [8, 6, 12, 10]
    pieces = [
        cuboid((2.15, 27.25, -8), (13.85, 29.5, -6.5), "rotor", uv=rim_uv),
        cuboid((2.15, 27.25, -2.5), (13.85, 29.5, -1), "rotor", uv=rim_uv),
        cuboid((6.4, 24.5, -6.5), (9.6, 28.5, -2.5), "rotor", uv=paddle_uv),
    ]
    for face in ("up", "down"):
        pieces[2]["faces"][face]["rotation"] = 90
    parts = [cuboid((5.5, 5.5, -9), (10.5, 10.5, 0), "shaft", uv=full_uv(4, 4))]
    for angle in range(0, 360, 30):
        parts.extend(rotated(pieces, "z", angle + phase, origin))
    spoke = cuboid((7, 9, -8), (9, 28, -6.5), "rotor", uv=rim_uv)
    for face in ("north", "south", "east", "west"):
        spoke["faces"][face]["rotation"] = 90
    for angle in range(0, 360, 90):
        parts.extend(rotated([spoke], "z", angle + phase, origin))
    return parts


def sail_preview(active):
    origin = (8, 13, 0)
    sail_uv = full_uv(2, 12)
    sail_uv.update(north=[0, 0, 8, 12], south=[8, 0, 16, 12], up=[0, 12, 8, 16], down=[0, 12, 8, 16])
    sail = cuboid((8, 15, -3), (13.5, 33, -1), "rotor", uv=sail_uv)
    parts = [cuboid((6, 11, -4), (10, 15, 0), "shaft", uv=full_uv(4, 4))]
    for angle in range(18 if active else 0, 360, 90):
        parts.extend(rotated([sail], "z", angle, origin))
    return parts


def write_preview(client_jar):
    renderer = run_path(str(TOOLS / "preview_models.py"))
    existing = run_path(str(TOOLS / "industry_machine_assets.py"))
    face_corners = {**renderer["FACE_CORNERS"], "up": (2, 3, 6), "down": (4, 5, 0)}
    light = {"north": .89, "south": .89, "east": .73, "west": .73, "up": 1, "down": .61}

    with ZipFile(client_jar) as jar:
        def read(namespace, path):
            if namespace == "minecraft":
                return jar.read(f"assets/minecraft/{path}")
            return (ASSETS / path).read_bytes()

        def texture(model, face, uv):
            name = face["texture"]
            while name.startswith("#"):
                name = model["textures"][name[1:]]
            namespace, key = existing["resource"](name)
            with Image.open(BytesIO(read(namespace, f"textures/{key}.png"))) as atlas:
                frame_y = 16 if key == "block/diesel_generator_wheel_active" else 0
                u0, v0, u1, v1 = [round(value * atlas.width / 16) for value in uv]
                tile = atlas.crop((min(u0, u1), frame_y + min(v0, v1),
                                  max(u0, u1), frame_y + max(v0, v1))).convert("RGBA")
            if u0 > u1:
                tile = tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            if v0 > v1:
                tile = tile.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            return tile.rotate(face.get("rotation", 0), expand=True)

        def render(name, *, size=(154, 147), yaw=57, pitch=27, scale=6, center_y=8,
                   inventory=False, joined=False, rotor=None, smoke=False):
            model = existing["preview_model"](read, name)
            parts = model["elements"].copy()
            offset_y = 0
            if inventory:
                gui = model["display"]["gui"]
                pitch, yaw, _ = gui["rotation"]
                yaw -= 180
                scale = gui["scale"][0]
                offset_y = gui["translation"][1]
            if joined:
                arm = existing["preview_model"](read, "beatjapgun:block/power_cable_side")
                model["textures"].update(arm["textures"])
                for angle in FACING.values():
                    parts.extend(rotated(arm["elements"], "y", -angle, (8, 0, 8)))
            if rotor:
                active = name.endswith("_active")
                if rotor == "water_wheel":
                    parts.extend(wheel_preview(active))
                else:
                    parts.extend(sail_preview(active))
                model["textures"].update(rotor=f"beatjapgun:entity/{rotor}", shaft="beatjapgun:block/power_shaft")

            canvas = Image.new("RGBA", size)
            depth = [float("-inf")] * (size[0] * size[1])

            def project(point):
                x, y, z = renderer["project"]((point[0] - 8, point[1] - center_y, point[2] - 8),
                                              radians(yaw), radians(pitch))
                return x * scale + size[0] / 2, y * scale + size[1] / 2 - offset_y, z

            for part in parts:
                corners = renderer["corners"](part)
                defaults = existing["face_uv"](part["from"], part["to"])
                for side, face in part["faces"].items():
                    points = tuple(project(corners[index]) for index in face_corners[side])
                    (x0, y0, _), (x1, y1, _), (x2, y2, _) = points
                    if (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0) <= 0:
                        continue
                    tile = texture(model, face, face.get("uv", defaults[side]))
                    brightness = 1 if part.get("light_emission") else light[side]
                    renderer["rasterize"](canvas, depth, points, ImageEnhance.Brightness(tile).enhance(brightness))

            if smoke:
                draw = ImageDraw.Draw(canvas)
                for point, width, color in (
                    ((9, 17, 9), 5, "#72746c"), ((9.5, 18.4, 9), 7, "#85867c"),
                    ((10.4, 19.7, 9.5), 9, "#a2a398"),
                ):
                    x, y, _ = project(point)
                    rects(draw, color, (x - width / 2, y - 2, x + width / 2, y + 1),
                          (x - width / 2 + 2, y - 3, x + width / 2 - 2, y + 2))
            return canvas

        ink, muted = "#303631", "#62675d"
        sheet = Image.new("RGBA", (1380, 1272), "#eae7dc")
        draw = ImageDraw.Draw(sheet)
        title, heading, label = (ImageFont.load_default(size=size) for size in (33, 19, 14))
        draw.text((24, 20), "BeatJapGun  /  Power generation and grid", font=title, fill=ink)
        draw.text((25, 66), "Minecraft 26.3  /  Block models, inventory thumbnails and operating states",
                  font=label, fill=muted)

        generators = {
            "steam_generator": ("Embers in the brick firebox", None),
            "charcoal_gas_generator": ("Chimney smoke shown in preview", None),
            "diesel_generator": ("Second flywheel frame shown", None),
            "water_wheel_generator": ("3 x 3 wheel shown at reduced scale", "water_wheel"),
            "wind_turbine": ("Four canvas-covered blades shown at reduced scale", "wind_turbine_blades"),
        }
        order = ("steam_generator", "charcoal_gas_generator", "diesel_generator", "water_wheel_generator",
                 "wind_turbine", "wire_post", "power_cable", "battery_box")
        for index, name in enumerate(order):
            x = 24 + (index % 2) * 674
            y = 99 + (index // 2) * 231
            model_id = f"beatjapgun:block/{name}"
            draw.rounded_rectangle((x, y, x + 657, y + 217), radius=9, fill="#f4f1e7", outline="#d3cfc2")
            draw.text((x + 14, y + 11), NAMES[name][1], font=heading, fill=ink)
            draw.rectangle((x + 13, y + 41, x + 644, y + 187), fill="#e3e4da")
            item = render(model_id, size=(16, 16), inventory=True)
            draw.rectangle((x + 50, y + 82, x + 113, y + 145), fill="#b4b5aa", outline="#969b8f")
            sheet.alpha_composite(item.resize((64, 64), Image.Resampling.NEAREST), (x + 50, y + 82))
            captions = ["Inventory", "East side", "Idle", "Working"]
            sheet.alpha_composite(render(model_id, yaw=0, pitch=0, center_y=7), (x + 164, y + 41))
            if name in generators:
                note, rotor = generators[name]
                options = {}
                if rotor:
                    options = {"rotor": rotor, "scale": 3.05, "center_y": 11 if name == "wind_turbine" else 2}
                left = render(model_id, **options)
                right = render(model_id + "_active", smoke=name == "charcoal_gas_generator", **options)
            elif name == "wire_post":
                captions[2:] = ["Standing", "North-facing wall mount"]
                left = render(model_id)
                right = render(model_id + "_wall", center_y=8, yaw=68)
                note = ""
            elif name == "power_cable":
                captions[2:] = ["Isolated", "Four connections"]
                left = render(model_id, center_y=2)
                right = render(model_id, center_y=2, joined=True)
                note = ""
            else:
                captions[2:] = ["Terminals", "Lead plates"]
                left = render(model_id, pitch=44)
                right = render(model_id, yaw=85, pitch=14)
                note = ""
            sheet.alpha_composite(left, (x + 322, y + 41))
            sheet.alpha_composite(right, (x + 480, y + 41))
            for column, caption in enumerate(captions):
                draw.text((x + 82 + column * 158, y + 194), caption, font=label, fill=muted, anchor="mt")
            if note:
                draw.text((x + 643, y + 15), note, font=label, fill=muted, anchor="rt")

        reference_y = 1029
        draw.rounded_rectangle((24, reference_y, 1355, 1247), radius=9,
                               fill="#f4f1e7", outline="#d3cfc2")
        draw.text((39, reference_y + 13), "Vanilla palette and scale", font=heading, fill=ink)
        draw.rectangle((38, reference_y + 42, 1341, reference_y + 188), fill="#e3e4da")
        for index, name in enumerate(("blast_furnace", "furnace", "anvil")):
            x = 212 + index * 400
            sheet.alpha_composite(render(f"minecraft:block/{name}"), (x, reference_y + 42))
            draw.text((x + 77, reference_y + 195), name.replace("_", " ").title(),
                      font=label, fill=muted, anchor="mt")

    save_png(PREVIEW, sheet.convert("RGB"))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR, help="Minecraft 26.3 jar for the preview")
    parser.add_argument("--assets-only", action="store_true", help="skip the comparison preview")
    args = parser.parse_args()
    if not args.assets_only and not args.client_jar.is_file():
        parser.error("pass the Minecraft 26.3 --client-jar, or use --assets-only")

    write_assets()
    if not args.assets_only:
        write_preview(args.client_jar)
        print(PREVIEW.relative_to(WORKTREE))


if __name__ == "__main__":
    main()
