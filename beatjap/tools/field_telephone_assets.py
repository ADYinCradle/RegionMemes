"""Generate the Beatjap field communications blocks and their preview.

Run python -I beatjap/tools/field_telephone_assets.py from the worktree.
Use --client-jar to override the Minecraft 26.3 jar used for the preview.
"""

import json
import math
import random
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjap"
WORKTREE = MOD.parent
CLIENT_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
PHONE, TELEGRAPH = "field_telephone", "field_telegraph_set"
NAMES = (PHONE, TELEGRAPH)
FACES = ("north", "south", "west", "east", "up", "down")
WOOD = ("#4e3024", "#67422e", "#815637", "#946440", "#ae7950", "#bb8a5a")
CRATE = ("#483b28", "#645038", "#7b6545", "#8c7450", "#a58b5d", "#b19769")
BAKELITE = ("#2d2523", "#453531", "#573f36", "#684b3e", "#7b5a48")
DIAL_EDGE = "#8d8070"
DIAL_PLATE = "#343236"
DIAL_HOLE = "#dccba5"
DIAL_LABEL = "#c1a57b"


def put_json(path, data, compact_elements=False):
    if compact_elements:
        header = {key: value for key, value in data.items() if key != "elements"}
        elements = ",\n".join("    " + json.dumps(part) for part in data["elements"])
        content = json.dumps(header, indent=2)[:-2] + ',\n  "elements": [\n' + elements + "\n  ]\n}"
    else:
        content = json.dumps(data, indent=2, ensure_ascii=False)
    content = (content + "\n").encode("utf-8")
    if path.exists():
        previous = path.read_bytes()
        if b"\r\n" in previous:
            content = content.replace(b"\n", b"\r\n")
        if content == previous:
            return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def panel(image, x, y, width, height, palette, rng, seams=()):
    """Paint grouped grain and a bright upper edge on a wooden panel."""
    dark, shadow, base, warm, light, edge = palette
    draw = ImageDraw.Draw(image)
    draw.rectangle((x, y, x + width - 1, y + height - 1), fill=base)
    for row in range(1, height - 1):
        for _ in range(2):
            start = rng.randrange(1, width - 2)
            end = min(width - 2, start + rng.randrange(2, 6))
            draw.line((x + start, y + row, x + end, y + row), fill=rng.choice((shadow, warm, warm, light)))
    for row in seams:
        draw.line((x, y + row, x + width - 1, y + row), fill=shadow)
        draw.line((x + 1, y + row + 1, x + width - 2, y + row + 1), fill=warm)
    draw.line((x, y, x + width - 1, y), fill=light)
    draw.line((x, y, x, y + height - 1), fill=warm)
    draw.line((x, y + height - 1, x + width - 1, y + height - 1), fill=dark)
    draw.line((x + width - 1, y, x + width - 1, y + height - 1), fill=shadow)
    draw.point((x, y), fill=edge)


def make_tiles():
    """Build the archived phone paint and the telegraph's unchanged atlases."""
    rng = random.Random(92033)
    case = Image.new("RGB", (16, 16), WOOD[1])
    panel(case, 0, 0, 12, 8, WOOD, rng, (4,))
    panel(case, 0, 8, 10, 8, WOOD, rng, (4,))
    draw = ImageDraw.Draw(case)
    for y, width in ((0, 12), (8, 10)):
        for x in (0, width - 2):
            draw.rectangle((x, y, x + 1, y + 1), fill="#737477")
            draw.rectangle((x, y + 6, x + 1, y + 7), fill="#514d4a")
            draw.point((x, y), fill="#acaa9f")
    draw.rectangle((5, 0, 6, 2), fill="#a88757")
    draw.line((5, 0, 6, 0), fill="#d3b47c")
    draw.point((6, 2), fill="#65452c")

    deck = Image.new("RGB", (16, 16), "#393536")
    draw = ImageDraw.Draw(deck)
    draw.rectangle((0, 0, 12, 10), fill="#77756d")
    draw.line((0, 0, 12, 0), fill="#a09a8b")
    draw.rectangle((1, 1, 11, 9), fill="#443b32")
    draw.rectangle((2, 2, 10, 8), fill="#65523e")
    draw.rectangle((2, 2, 10, 3), fill="#735d45")
    draw.rectangle((2, 5, 3, 8), fill="#5b4a39")
    draw.rectangle((7, 7, 10, 8), fill="#5b4a39")
    draw.line((2, 9, 10, 9), fill="#564b3d")
    draw.point([(1, 1), (11, 1), (1, 9), (11, 9)], fill="#bdab8b")

    # Hardware atlas: receiver, crank, brass, leather and two lamp lenses.
    fittings = Image.new("RGB", (16, 16), "#262827")
    draw = ImageDraw.Draw(fittings)
    draw.rectangle((0, 0, 6, 1), fill="#4d504d")
    draw.line((0, 0, 6, 0), fill="#6c6e66")
    draw.rectangle((0, 2, 3, 4), fill="#373b3b")
    draw.line((0, 2, 3, 2), fill="#606462")
    draw.rectangle((0, 5, 3, 7), fill="#383e3d")
    draw.line((0, 5, 3, 5), fill="#555b57")
    draw.point([(1, 6), (2, 6)], fill="#77786d")
    draw.line((0, 7, 3, 7), fill="#252929")
    draw.rectangle((5, 3, 7, 5), fill="#686c68")
    draw.line((5, 3, 7, 3), fill="#96968b")
    draw.line((7, 4, 7, 5), fill="#4b5050")
    draw.rectangle((9, 0, 11, 2), fill="#94704a")
    draw.line((9, 0, 11, 0), fill="#cfaa75")
    draw.line((9, 2, 11, 2), fill="#69462e")
    draw.rectangle((9, 4, 11, 6), fill="#5e4131")
    draw.line((9, 4, 11, 4), fill="#8e6247")
    draw.rectangle((13, 0, 15, 2), fill="#354135")
    draw.line((13, 0, 15, 0), fill="#59634a")
    draw.rectangle((13, 4, 15, 6), fill="#91cf61")
    draw.rectangle((14, 4, 15, 5), fill="#d5f58e")
    draw.line((13, 6, 15, 6), fill="#548d43")
    draw.rectangle((5, 7, 7, 8), fill="#c5a77a")
    draw.line((5, 8, 7, 8), fill="#986d43")

    crate = Image.new("RGB", (16, 16), CRATE[1])
    panel(crate, 0, 0, 14, 5, CRATE, rng, (2,))
    panel(crate, 0, 5, 12, 5, CRATE, rng, (2,))
    panel(crate, 0, 10, 14, 6, CRATE, rng, (2, 4))
    draw = ImageDraw.Draw(crate)
    for x in (1, 11):
        draw.rectangle((x, 0, x + 1, 4), fill="#514939")
        draw.line((x, 0, x, 4), fill="#69614b")
        draw.point((x, 1), fill="#a29671")
        draw.line((x, 10, x, 15), fill="#6b5943")
    draw.line((5, 3, 8, 3), fill="#d3bf8f")
    draw.point([(5, 2), (7, 2)], fill="#d3bf8f")

    chassis = Image.new("RGB", (16, 16), "#484d39")
    draw = ImageDraw.Draw(chassis)
    draw.rectangle((0, 0, 11, 4), fill="#6e7453")
    draw.line((0, 0, 11, 0), fill="#91926a")
    draw.line((0, 4, 11, 4), fill="#363d32")
    draw.point([(1, 1), (10, 1)], fill="#b2a886")
    draw.rectangle((2, 1, 5, 3), fill="#333a31")
    draw.line((3, 2, 4, 2), fill="#cbba89")
    for x in (7, 9):
        draw.line((x, 2, x, 3), fill="#464c39")
    draw.rectangle((0, 5, 5, 10), fill="#63694c")
    draw.line((0, 5, 5, 5), fill="#8b8d64")
    draw.line((0, 10, 5, 10), fill="#363d32")
    draw.rectangle((1, 7, 4, 8), fill="#4d5540")
    draw.line((2, 7, 3, 7), fill="#a7a07b")
    draw.rectangle((0, 11, 11, 15), fill="#7b805c")
    draw.line((0, 11, 11, 11), fill="#a09e70")
    draw.line((1, 15, 10, 15), fill="#606346")
    draw.rectangle((2, 12, 5, 13), fill="#a7a17b")
    draw.line((2, 13, 5, 13), fill="#777759")
    return {
        PHONE + "_case": case, PHONE + "_deck": deck, PHONE + "_fittings": fittings,
        TELEGRAPH + "_crate": crate, TELEGRAPH + "_panel": chassis,
    }


def rotary_tiles():
    dark, shadow, body, warm, edge = BAKELITE
    case = Image.new("RGB", (16, 16), body)
    draw = ImageDraw.Draw(case)
    # Molded case lip above a small strip of muted wooden mounting board.
    draw.line((0, 0, 15, 0), fill=edge)
    draw.line((0, 1, 15, 1), fill=warm)
    draw.rectangle((0, 5, 15, 6), fill=shadow)
    draw.line((0, 6, 15, 6), fill=dark)
    draw.rectangle((0, 7, 15, 15), fill="#98704c")
    draw.line((0, 7, 15, 7), fill="#b0895b")
    draw.line((0, 15, 15, 15), fill="#745035")
    for stroke, color in (
        ((2, 9, 10, 9), "#a47b51"), ((8, 10, 14, 10), "#895f41"),
        ((1, 12, 7, 12), "#a47b51"), ((5, 14, 13, 14), "#895f41"),
    ):
        draw.line(stroke, fill=color)

    deck = Image.new("RGB", (16, 16), body)
    draw = ImageDraw.Draw(deck)
    draw.rectangle((0, 0, 15, 11), outline=shadow)
    draw.line((1, 0, 14, 0), fill=edge)
    draw.line((0, 1, 0, 9), fill=warm)
    draw.line((1, 11, 14, 11), fill=dark)
    # The dark dial and its ten ivory number wells are painted on the sloping shell.
    draw.ellipse((2, 1, 12, 11), fill=DIAL_EDGE)
    draw.ellipse((3, 2, 11, 10), fill=DIAL_PLATE)
    draw.point([(7, 2), (9, 3), (11, 5), (11, 7), (9, 9),
                (7, 10), (5, 9), (3, 7), (3, 5), (5, 3)], fill=DIAL_HOLE)
    draw.ellipse((6, 5, 8, 7), fill=DIAL_LABEL)
    draw.point((7, 5), fill="#d6bc8e")
    draw.line((11, 9, 12, 8), fill="#a88762")
    return {PHONE + "_case": case, PHONE + "_deck": deck}


def tile(texture, u, v, width, height):
    return {"texture": "#" + texture, "uv": [u, v, u + width, v + height]}


def cuboid(start, end, surface, **sides):
    return {"from": list(start), "to": list(end),
            "faces": {face: sides.get(face, surface) for face in FACES}}


def turn(part, axis, angle, origin):
    part["rotation"] = {"origin": list(origin), "axis": axis, "angle": angle}
    return part


GRAPHITE = tile("fittings", 0, 2, 4, 3)
RECEIVER = tile("fittings", 0, 0, 7, 2)
CAP = tile("fittings", 0, 5, 4, 3)
STEEL = tile("fittings", 5, 3, 3, 3)
BRASS = tile("fittings", 9, 0, 3, 3)
LEATHER = tile("fittings", 9, 4, 3, 3)
CORD = tile("fittings", 0, 7, 1, 1)


def lamp(x, y, z, connected):
    frame = cuboid((x, y, z), (x + 2, y + .55, z + 1.75), BRASS)
    lens = cuboid((x + .25, y + .55, z + .25), (x + 1.75, y + 1, z + 1.5),
                  tile("fittings", 13, 4 if connected else 0, 3, 3))
    if connected:
        lens["light_emission"] = 15
    return [frame, lens]


def handset(x, y, z, connected):
    receiver = [
        cuboid((x + 1.2, y + 1.05, z + .55), (x + 7.4, y + 2.05, z + 1.95),
               GRAPHITE, up=RECEIVER),
        cuboid((x, y, z), (x + 2.1, y + 1.62, z + 2.5), GRAPHITE, up=CAP, north=CAP),
        cuboid((x + 6.55, y, z), (x + 8.65, y + 1.62, z + 2.5), GRAPHITE, up=CAP, north=CAP),
    ]
    if connected:
        for part in receiver:
            turn(part, "z", -22.5, (x + 7.5, y + 1.35, z + 1.25))
    return receiver


def previous_telephone(connected):
    front = tile("case", 0, 0, 12, 8)
    end = tile("case", 0, 8, 10, 8)
    parts = [
        cuboid((2.25, 0, 3.5), (13, 7.05, 12.75), front, east=end, west=end),
        cuboid((2, 7.05, 3.25), (13.25, 8, 13), STEEL, up=tile("deck", 0, 0, 13, 11)),
        # Pull handle, mounted low so the off-hook handset can hang above it.
        cuboid((5.1, 3.05, 2.95), (6, 4.45, 3.5), LEATHER),
        cuboid((9.25, 3.05, 2.95), (10.15, 4.45, 3.5), LEATHER),
        cuboid((5.1, 2.55, 2.65), (10.15, 3.2, 3.5), LEATHER),
        # Offset shaft and dark grip distinguish the side crank from a latch.
        cuboid((13, 3.65, 7.45), (13.55, 5.6, 9.35), STEEL),
        turn(cuboid((13.55, 4.15, 7.95), (14.15, 7.1, 8.85), STEEL),
             "x", 22.5, (13.55, 4.65, 8.4)),
        cuboid((14.02, 6.25, 8.8), (15.2, 7.45, 10.1), GRAPHITE, up=CAP),
        # Contacts and a short line folded over the right lip of the deck.
        cuboid((8.25, 8, 10.1), (9.4, 8.75, 11.3), BRASS),
        cuboid((10.4, 8, 10.1), (11.55, 8.75, 11.3), BRASS),
        cuboid((11.45, 8.1, 10.48), (13.65, 8.47, 10.96), GRAPHITE, north=CORD),
        cuboid((13.26, 5.55, 10.48), (13.65, 8.1, 10.96), GRAPHITE, north=CORD),
        # Catch on the lid edge doubles as the receiver hanger.
        cuboid((9.6, 7.3, 2.8), (11, 8.14, 3.25), BRASS),
    ]
    parts.extend(lamp(3.4, 8, 9.45, connected))
    if connected:
        parts.extend(handset(3.05, 7.05, .4, True))
    else:
        parts.extend(handset(3.05, 8, 4.65, False))
    return block_model(parts, case=PHONE + "_case", deck=PHONE + "_deck")


def rotary_receiver(connected):
    if connected:
        parts = [
            cuboid((13.37, 2.55, 7.05), (14.63, 7.35, 8.25), GRAPHITE, east=RECEIVER),
            cuboid((13.12, .9, 6.5), (15.08, 2.95, 8.8), GRAPHITE, east=CAP, up=CAP),
            cuboid((13.12, 6.95, 6.5), (15.08, 9, 8.8), GRAPHITE, east=CAP, up=CAP),
        ]
        return [turn(part, "x", 22.5, (14.1, 4.95, 7.65)) for part in parts]
    return [
        cuboid((4.15, 7.78, 9.14), (10.95, 8.95, 10.41), GRAPHITE, up=RECEIVER),
        cuboid((2.58, 7.02, 8.62), (4.82, 8.5, 10.93), GRAPHITE, up=CAP, north=CAP),
        cuboid((10.28, 7.02, 8.62), (12.52, 8.5, 10.93), GRAPHITE, up=CAP, north=CAP),
    ]


def telephone(connected):
    shell = tile("case", 0, 0, 16, 7)
    board = tile("case", 0, 7, 16, 9)
    board_edge = tile("case", 0, 13, 16, 3)
    pitch_origin = (7.55, 3.85, 3.23)
    parts = [
        cuboid((1.7, 0, 2.2), (14.05, .78, 12.85), board_edge, up=board),
        cuboid((2.15, .78, 2.74), (12.95, 3.85, 12.05), shell),
        turn(cuboid((2.3, .6, 3.23), (12.8, 4.02, 10.95), shell,
                    up=tile("deck", 0, 0, 16, 12)), "x", -22.5, pitch_origin),
        # Line exits from the rear right and bends back along the mounting board.
        cuboid((12.95, 1.1, 10.64), (14.42, 1.57, 11.12), GRAPHITE, up=CORD),
        cuboid((13.96, .91, 11.12), (14.42, 1.57, 13.48), GRAPHITE, up=CORD),
        cuboid((12.75, 5.36, 7.93), (13.59, 5.86, 8.43), GRAPHITE, up=STEEL),
    ]
    # Two forks sit around the neck of the receiver, leaving the dial face clear.
    for left in (4.92, 9.41):
        parts.extend((
            cuboid((left, 6.25, 8.82), (left + .78, 8.04, 9.23), GRAPHITE, up=STEEL),
            cuboid((left, 6.28, 10.32), (left + .78, 8.04, 10.84), GRAPHITE, up=STEEL),
        ))
    lens = tile("fittings", 13, 4 if connected else 0, 3, 3)
    indicator = cuboid((11.63, 4.01, 3.92), (12.54, 4.23, 4.84), GRAPHITE, up=lens)
    parts.append(turn(indicator, "x", -22.5, pitch_origin))
    if connected:
        indicator["light_emission"] = 15
    parts.extend(rotary_receiver(connected))
    return block_model(parts, case=PHONE + "_case", deck=PHONE + "_deck")


def telegraph(connected):
    crate_front = tile("crate", 0, 0, 14, 5)
    crate_end = tile("crate", 0, 5, 12, 5)
    panel_front = tile("panel", 0, 0, 12, 5)
    panel_end = tile("panel", 0, 5, 6, 6)
    parts = [
        cuboid((1, 0, 2), (15, 4.35, 14), crate_front, east=crate_end, west=crate_end,
               up=tile("crate", 0, 10, 14, 6)),
        cuboid((2.6, 4.35, 7.6), (13.4, 8.85, 13.35), panel_front,
               east=panel_end, west=panel_end, up=tile("panel", 0, 11, 12, 5)),
        cuboid((9.2, 8.85, 11.75), (10.25, 9.5, 12.8), BRASS),
        cuboid((11.55, 8.85, 11.75), (12.6, 9.5, 12.8), BRASS),
        cuboid((4.1, 4.35, 3.1), (10.2, 4.95, 7.45), LEATHER,
               up=tile("fittings", 5, 7, 3, 2)),
        cuboid((6.2, 4.95, 5.15), (8.1, 6.28, 6.85), BRASS),
        cuboid((6.1, 4.95, 3.5), (8.1, 5.55, 4.6), BRASS),
        cuboid((8, 4.6, 6.55), (8.5, 5.02, 7.7), GRAPHITE),
    ]
    key = [
        cuboid((6.55, 6.14, 3.5), (7.75, 6.74, 7.3), BRASS),
        cuboid((6, 6.74, 3.05), (8.3, 7.35, 4.7), GRAPHITE, up=CAP),
    ]
    if connected:
        for part in key:
            turn(part, "x", -22.5, (7.15, 6.25, 5.95))
    parts.extend(key)
    parts.extend(lamp(10.85, 8.85, 8.35, connected))
    return block_model(parts, crate=TELEGRAPH + "_crate", panel=TELEGRAPH + "_panel")


def block_model(parts, **textures):
    textures.update(particle=next(iter(textures.values())), fittings=PHONE + "_fittings")
    return {"parent": "minecraft:block/block",
            "textures": {key: "beatjap:block/" + name for key, name in textures.items()},
            "elements": parts}


def inventory_icon(name):
    """Paint the archived phone icon and the unchanged telegraph icon."""
    image = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(image)
    polygon = draw.polygon
    if name == PHONE:
        polygon([(1, 7), (5, 4), (13, 5), (14, 7), (14, 11), (10, 14), (1, 12)], fill=WOOD[0])
        polygon([(2, 8), (9, 9), (9, 13), (2, 11)], fill=WOOD[3])
        polygon([(10, 9), (13, 7), (13, 11), (10, 13)], fill=WOOD[1])
        polygon([(1, 7), (5, 4), (13, 5), (14, 7), (10, 10), (1, 8)], fill="#6d6960")
        polygon([(3, 7), (6, 5), (12, 6), (10, 8)], fill="#927d64")
        polygon([(2, 4), (4, 2), (6, 2), (7, 3), (7, 4), (10, 5), (11, 4),
                 (13, 5), (14, 6), (14, 8), (12, 9), (10, 8), (10, 7), (6, 5),
                 (5, 6), (3, 6), (2, 5)], fill="#282c2c")
        draw.line((3, 4, 4, 3, 6, 3), fill="#73766d")
        draw.line((6, 4, 10, 6), fill="#535954")
        draw.line((11, 5, 13, 6), fill="#73766d")
        draw.line((4, 10, 6, 11), fill="#d1a66f")
        draw.line((6, 12, 7, 12), fill=WOOD[1])
        draw.line((13, 10, 14, 9, 14, 8), fill="#999789")
        draw.point((15, 8), fill="#373e3e")
    else:
        polygon([(1, 9), (6, 6), (15, 8), (15, 11), (10, 15), (1, 13)], fill=CRATE[0])
        polygon([(2, 10), (10, 12), (10, 14), (2, 12)], fill=CRATE[3])
        polygon([(11, 12), (14, 9), (14, 11), (11, 13)], fill=CRATE[1])
        polygon([(1, 9), (6, 6), (15, 8), (10, 12)], fill=CRATE[4])
        polygon([(3, 5), (7, 2), (14, 3), (14, 7), (11, 9), (3, 8)], fill="#373d32")
        polygon([(3, 5), (7, 2), (14, 3), (11, 6)], fill="#858762")
        polygon([(4, 6), (10, 7), (10, 8), (4, 7)], fill="#646a4b")
        polygon([(11, 6), (14, 4), (14, 6), (11, 8)], fill="#535b43")
        draw.line((5, 6, 6, 6), fill="#d3c293")
        draw.point([(9, 3), (11, 3)], fill="#cbab74")
        draw.line((7, 9, 8, 10, 10, 10), fill="#d0a970", width=2)
        draw.rectangle((8, 9, 9, 10), fill="#30332f")
        draw.point((8, 9), fill="#5e6056")
        draw.line((3, 11, 4, 11), fill=CRATE[1])
    return image


def rotary_icon():
    image = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(image)
    dark, shadow, _, warm, edge = BAKELITE
    draw.line((13, 9, 14, 10, 14, 12, 15, 13), fill="#323432")
    draw.polygon([(1, 12), (12, 12), (14, 11), (14, 13), (12, 15), (0, 15), (0, 14)],
                 fill="#5b412e")
    draw.line((1, 14, 11, 14), fill="#ab8057")
    draw.line((12, 14, 13, 13), fill="#7a573c")

    draw.polygon([(1, 8), (3, 5), (11, 5), (13, 4), (14, 7), (14, 12),
                  (12, 14), (1, 14)], fill=dark)
    draw.polygon([(2, 8), (4, 5), (11, 5), (12, 7), (12, 12),
                  (11, 13), (2, 13)], fill=warm)
    draw.line((2, 8, 4, 5, 10, 5), fill=edge)
    draw.polygon([(13, 7), (13, 11), (12, 12), (12, 8)], fill=shadow)
    draw.point((12, 7), fill="#687052")

    draw.ellipse((3, 5, 11, 13), fill=DIAL_EDGE)
    draw.ellipse((4, 6, 10, 12), fill=DIAL_PLATE)
    draw.point([(7, 6), (9, 7), (10, 8), (10, 10), (9, 11),
                (7, 12), (5, 11), (4, 10), (4, 8), (5, 7)], fill=DIAL_HOLE)
    draw.ellipse((6, 8, 8, 10), fill=DIAL_LABEL)
    draw.point((7, 8), fill="#d6bc8e")

    draw.line((5, 3, 5, 4, 4, 5), fill="#4a4640")
    draw.line((9, 3, 9, 4, 10, 5), fill="#4a4640")
    draw.polygon([(1, 3), (2, 2), (4, 1), (5, 2), (9, 2), (10, 1), (12, 2),
                  (13, 3), (13, 4), (12, 5), (10, 4), (9, 3), (5, 3), (4, 4), (2, 5), (1, 4)],
                 fill="#282829")
    draw.line((2, 3, 4, 2, 5, 2, 9, 2, 10, 2, 12, 3), fill="#65615a")
    draw.point([(2, 4), (12, 4)], fill="#41403e")
    return image


def generate(models, tiles, icons):
    for directory, images in (("block", tiles), ("item", icons)):
        folder = ASSETS / "textures" / directory
        folder.mkdir(parents=True, exist_ok=True)
        for name, image in images.items():
            path = folder / (name + ".png")
            buffer = BytesIO()
            image.save(buffer, format="PNG")
            content = buffer.getvalue()
            if not path.exists() or path.read_bytes() != content:
                path.write_bytes(content)
    for name, model in models.items():
        put_json(ASSETS / "models/block" / (name + ".json"), model, compact_elements=True)
    for name in NAMES:
        variants = {}
        for rotation, direction in enumerate(("north", "east", "south", "west")):
            for connected in (False, True):
                state = f"connected={str(connected).lower()},facing={direction}"
                suffix = "_connected" if connected else ""
                variant = {"model": "beatjap:block/" + name + suffix}
                if rotation:
                    variant["y"] = rotation * 90
                variants[state] = variant
        put_json(ASSETS / "blockstates" / (name + ".json"), {"variants": variants})
        put_json(ASSETS / "items" / (name + ".json"),
                 {"model": {"type": "minecraft:model", "model": "beatjap:item/" + name}})
        put_json(ASSETS / "models/item" / (name + ".json"),
                 {"parent": "minecraft:item/generated", "textures": {"layer0": "beatjap:item/" + name}})


class Preview:
    """Draw the generated models and the jar's original models with the same camera."""

    def __init__(self, jar, tiles):
        self.jar = jar
        self.tiles = {"beatjap:block/" + name: image.convert("RGBA") for name, image in tiles.items()}
        existing = run_path(str(MOD / "tools/fortification_assets.py"))
        self.face_vertices = existing["face_vertices"]
        self.rotate = existing["rotate"]
        self.paint_face = existing["paint_face"]

    def read_vanilla(self, directory, name, suffix):
        name = name.removeprefix("minecraft:")
        return self.jar.read(f"assets/minecraft/{directory}/{name}.{suffix}")

    def vanilla_model(self, name):
        current = json.loads(self.read_vanilla("models", name, "json"))
        parent = current.get("parent", "").removeprefix("minecraft:")
        if parent and parent != "block/block":
            inherited = self.vanilla_model(parent)
            current = {**inherited, **current,
                       "textures": {**inherited.get("textures", {}), **current.get("textures", {})}}
        return current

    def texture(self, name, tinted=False):
        if ":" not in name:
            name = "minecraft:" + name
        key = (name, tinted) if tinted else name
        if key not in self.tiles:
            image = Image.open(BytesIO(self.read_vanilla("textures", name, "png"))).convert("RGBA")
            if tinted:
                # Approximate the game's plains biome tint on the original grayscale grass pixels.
                color = Image.new("RGBA", image.size, "#91bd59")
                image = ImageChops.multiply(image, color)
            self.tiles[key] = image
        return self.tiles[key]

    def render(self, image, entries, origin, scale):
        depths = [[-math.inf] * image.width for _ in range(image.height)]
        lighting = {"up": 1.0, "north": .88, "east": .75, "west": .75, "south": .88, "down": .58}
        diagonal = math.sqrt(.5)
        cosine = math.sqrt(.75)

        def project(point):
            x, y, z = point
            distance = diagonal * (x - z)
            return (origin[0] - scale * diagonal * (x + z),
                    origin[1] + scale * (.5 * distance - cosine * y),
                    cosine * distance + .5 * y)

        for model, (ox, oy, oz) in entries:
            textures = model["textures"]
            for part in model["elements"]:
                vertices = self.face_vertices(part)
                shade_override = part.get("shade_direction_override")
                for direction, face in part["faces"].items():
                    tl, tr, bl = vertices[direction]
                    br = tuple(b + c - a for a, b, c in zip(tl, tr, bl))
                    corners = (tl, tr, br, bl)
                    # A face rotation moves the texture's upper left clockwise around its quad.
                    index = face.get("rotation", 0) // 90
                    points = [corners[(index + corner) % 4] for corner in (0, 1, 3)]
                    if "rotation" in part:
                        points = [self.rotate(point, part["rotation"]) for point in points]
                    projected = [project((x + ox, y + oy, z + oz)) for x, y, z in points]
                    name = face["texture"]
                    while name.startswith("#"):
                        name = textures[name[1:]]
                    texture = self.texture(name, "tintindex" in face)
                    shade = 1 if part.get("light_emission") else lighting[shade_override or direction]
                    uv = face.get("uv", [0, 0, 16, 16])
                    self.paint_face(image, depths, projected, texture, uv, shade)

    def steve(self):
        skin = self.texture("entity/player/wide/steve")
        parts = []
        textures = {}
        # Vanilla wide-arm skin boxes, scaled to the 1.8-block player height.
        specs = (
            ("head", (4, 24, 4), (8, 8, 8), (0, 0)),
            ("torso", (4, 12, 6), (8, 12, 4), (16, 16)),
            ("arm_a", (0, 12, 6), (4, 12, 4), (40, 16)),
            ("arm_b", (12, 12, 6), (4, 12, 4), (32, 48)),
            ("leg_a", (4, 0, 6), (4, 12, 4), (0, 16)),
            ("leg_b", (8, 0, 6), (4, 12, 4), (16, 48)),
        )
        scale = 1.8 * 16 / 32
        for label, low, (width, height, depth), (u, v) in specs:
            high = tuple(a + b for a, b in zip(low, (width, height, depth)))
            part = {"from": [p * scale for p in low], "to": [p * scale for p in high], "faces": {}}
            rectangles = {
                "north": (u + depth, v + depth, width, height),
                "east": (u + depth + width, v + depth, depth, height),
                "south": (u + 2 * depth + width, v + depth, width, height),
                "west": (u, v + depth, depth, height),
                "up": (u + depth, v, width, depth),
                "down": (u + depth + width, v, width, depth),
            }
            for face, (x, y, w, h) in rectangles.items():
                name = label + "_" + face
                textures[name] = "preview:" + name
                self.tiles[textures[name]] = skin.crop((x, y, x + w, y + h)).resize((16, 16), Image.Resampling.NEAREST)
                part["faces"][face] = tile(name, 0, 0, 16, 16)
            parts.append(part)
        return {"textures": textures, "elements": parts}

    def scene(self, models):
        grass = self.vanilla_model("block/grass_block")
        # Composite the tinted overlay onto the side tile before drawing the terrain.
        # The original model uses two coplanar faces, which the preview depth buffer would merge.
        side = self.texture(grass["textures"]["side"]).copy()
        side.alpha_composite(self.texture(grass["textures"]["overlay"], tinted=True))
        self.tiles["preview:grass_side"] = side
        grass["textures"]["side"] = "preview:grass_side"
        grass["elements"] = [grass["elements"][0]]
        grass["elements"][0]["from"][1] = 12
        entries = [(grass, (x * 16, -16, z * 16)) for x in range(5) for z in range(5)]
        entries.extend([
            (self.vanilla_model("block/crafting_table"), (16, 0, 56)),
            (self.vanilla_model("block/lectern"), (4, 0, 29)),
            (self.vanilla_model("block/jukebox"), (48, 0, 55)),
            (self.vanilla_model("block/lantern"), (48, 16, 55)),
            (self.steve(), (22, 0, 34)),
            (models[PHONE], (16, 16, 55)),
            (models[PHONE + "_connected"], (53, 0, 25)),
        ])
        scene = Image.new("RGB", (1032, 428), "#333831")
        scale = 5.8
        self.render(scene, entries, (516 + 80 * scale * math.sqrt(.5), 225), scale)
        return scene


def make_preview(jar, models, tiles, icon, previous_tiles):
    current = Preview(jar, tiles)
    previous = Preview(jar, previous_tiles)
    board = Image.new("RGB", (1080, 790), "#222621")
    draw = ImageDraw.Draw(board)
    title = ImageFont.load_default(size=30)
    heading = ImageFont.load_default(size=21)
    label = ImageFont.load_default(size=15)
    cream = "#f0e8d5"
    draw.text((24, 17), "Field telephone", fill=cream, font=title)

    for index, (caption, preview, pair, sprite) in enumerate((
        ("Rotary dial", current, (models[PHONE], models[PHONE + "_connected"]), icon),
        ("Previous model", previous, tuple(previous_telephone(state) for state in (False, True)),
         inventory_icon(PHONE)),
    )):
        x = 24 + index * 524
        draw.text((x, 69), caption, fill=cream, font=heading)
        for position, (model, state) in enumerate(zip(pair, ("On hook", "Off hook"))):
            card = Image.new("RGB", (195, 172), "#afa78e")
            preview.render(card, [(model, (0, 0, 0))], (209, 121), 9.9)
            left = x + position * 203
            board.paste(card, (left, 101))
            draw.text((left, 281), state, fill=cream, font=label)
        slot_x = x + 407
        draw.rectangle((slot_x, 101, slot_x + 99, 201), fill="#8b8b8b", outline="#d3d3d3", width=3)
        draw.line((slot_x + 2, 199, slot_x + 2, 103, slot_x + 96, 103), fill="#4c4c4c", width=3)
        enlarged = sprite.resize((80, 80), Image.Resampling.NEAREST)
        board.paste(enlarged, (slot_x + 10, 111), enlarged)
        draw.text((slot_x, 211), "Inventory", fill=cream, font=label)
        draw.rectangle((slot_x, 237, slot_x + 19, 256), fill="#8b8b8b", outline="#4c4c4c")
        board.paste(sprite, (slot_x + 2, 239), sprite)

    draw.text((24, 312), "Block scale in Minecraft 26.3", fill=cream, font=heading)
    board.paste(current.scene(models), (24, 343))
    output = WORKTREE / "_preview/field_telephone_v2.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    board.save(output)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR)
    args = parser.parse_args()
    previous_tiles = make_tiles()
    tiles = {**previous_tiles, **rotary_tiles()}
    models = {
        name + ("_connected" if connected else ""): make_model(connected)
        for name, make_model in ((PHONE, telephone), (TELEGRAPH, telegraph))
        for connected in (False, True)
    }
    icons = {PHONE: rotary_icon(), TELEGRAPH: inventory_icon(TELEGRAPH)}
    with ZipFile(args.client_jar) as jar:
        generate(models, tiles, icons)
        make_preview(jar, models, tiles, icons[PHONE], previous_tiles)


if __name__ == "__main__":
    main()
