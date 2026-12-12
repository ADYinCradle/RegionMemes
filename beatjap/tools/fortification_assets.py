"""Generate Beatjap fortification assets and a Pillow contact sheet."""

import json
import math
import random
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjap"
NAMES = {
    "sandbag": ("沙袋", "Sandbag"),
    "sandbag_slab": ("沙袋半砖", "Sandbag Slab"),
    "barbed_wire": ("铁丝网", "Barbed Wire"),
    "ammo_crate": ("木制弹药箱", "Wooden Ammo Crate"),
    "cheval_de_frise": ("木制拒马", "Wooden Cheval de Frise"),
    "tunnel_hatch": ("地道入口", "Tunnel Hatch"),
    "radio": ("老式电子管收音机", "Vacuum Tube Radio"),
}
FACES = ("north", "south", "west", "east", "up", "down")
SIDES = FACES[:4]
FULL_UV = [0, 0, 16, 16]


def put_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def shade(color, offset):
    return tuple(max(0, min(255, channel + offset)) for channel in color)


def grain(seed, colors, seams=(), woven=False, vertical=False):
    rng = random.Random(seed)
    bands = [rng.choice((-9, -5, -3, 0, 1, 4, 7, 10)) for _ in range(16)]
    image = Image.new("RGB", (16, 16))
    for y in range(16):
        for x in range(16):
            across, along = (x, y) if vertical else (y, x)
            band = sum(across >= seam for seam in seams)
            edge = 9 if across - 1 in seams else -29 if across in seams else 0
            if woven:
                detail = rng.randrange(-10, 11) + (4 if (x + y) % 2 else -4)
            else:
                detail = bands[across] + rng.randrange(-5, 6)
                detail += -9 if (along + across * 3) % 13 in (0, 1, 2) else 0
            image.putpixel((x, y), shade(colors[band], detail + edge))
    return image


def sack(draw, bounds, cloth, highlight, shadow):
    x0, y0, x1, y1 = bounds
    draw.polygon(
        [(x0, y0 + 1), (x0 + 1, y0), (x1 - 1, y0), (x1, y0 + 1),
         (x1, y1 - 1), (x1 - 1, y1), (x0 + 1, y1), (x0, y1 - 1)],
        fill=shadow,
    )
    draw.line((x0 + 1, y0 + 1, x1 - 1, y0 + 1), fill=highlight)
    draw.line((x0 + 1, y1 - 1, x1 - 1, y1 - 1), fill=shade(cloth, -7))


def sandbag_tiles():
    side = grain(101, [(164, 139, 92)], woven=True)
    cloth, light, dark = (164, 139, 92), (184, 158, 109), (104, 84, 55)
    # Put seams on a separate layer so the burlap grain stays visible inside each sack.
    seams = Image.new("RGBA", side.size)
    draw = ImageDraw.Draw(seams)
    for bounds in [(-5, 0, 6, 7), (7, 0, 20, 7), (-1, 8, 10, 15), (11, 8, 21, 15)]:
        x0, y0, x1, y1 = bounds
        sack(draw, bounds, cloth, light, dark)
        draw.rectangle((x0 + 1, y0 + 2, x1 - 1, y1 - 2), fill=(0, 0, 0, 0))
        draw.point([(x1 - 1, y0 + 3), (x1 - 1, y0 + 5)], fill=(193, 164, 111))
    side.paste(seams, mask=seams.getchannel("A"))
    top = grain(102, [(172, 146, 97)], woven=True)
    draw = ImageDraw.Draw(top)
    draw.line([(7, 0), (7, 4), (8, 6), (8, 12), (7, 15)], fill=(113, 90, 57))
    draw.line([(8, 0), (8, 4), (9, 6), (9, 12), (8, 15)], fill=(195, 166, 112))
    for x in (0, 15):
        draw.line((x, 2, x, 13), fill=(133, 109, 70))
    for y in (0, 15):
        draw.line((1, y, 6, y), fill=(146, 120, 76))
        draw.line((9, y, 14, y), fill=(146, 120, 76))
    return side, top


def burlap_tiles():
    shadow, seam, fold, cloth, light, stitch = (
        "#69563b", "#826b49", "#9b8259", "#ae956b", "#bca378", "#cbb488",
    )
    side = Image.new("RGB", (16, 16), cloth)
    draw = ImageDraw.Draw(side)
    for y, joint in ((0, 8), (8, 4)):
        draw.line((0, y, 15, y), fill=fold)
        draw.line((0, y + 1, 15, y + 1), fill=light)
        draw.line((0, y + 6, 15, y + 6), fill=fold)
        draw.line((0, y + 7, 15, y + 7), fill=seam)
        draw.line((joint, y, joint + 1, y + 2, joint + 1, y + 5, joint, y + 7), fill=shadow)
        draw.line((joint + 2, y + 2, joint + 2, y + 5), fill=light)
        draw.point([(joint + 2, y + 2), (joint + 2, y + 4)], fill=stitch)
    for x, y, length in ((1, 3, 4), (11, 4, 3), (7, 11, 5), (11, 13, 4), (0, 12, 3)):
        draw.line((x, y, x + length - 1, y), fill=fold)
        draw.line((x, y - 1, x + length - 2, y - 1), fill=light)

    top = Image.new("RGB", (16, 16), cloth)
    draw = ImageDraw.Draw(top)
    draw.line((0, 0, 15, 0, 15, 15), fill=fold)
    draw.line((0, 0, 0, 15, 14, 15), fill=light)
    draw.line((8, 0, 8, 5, 9, 6, 9, 10, 8, 11, 8, 15), fill=seam)
    draw.line((9, 1, 9, 5, 10, 6, 10, 10, 9, 11, 9, 14), fill=light)
    draw.point([(9, 2), (10, 6), (10, 9), (9, 13)], fill=stitch)
    for x, y, length in ((2, 3, 4), (11, 4, 3), (2, 9, 5), (11, 11, 3), (3, 13, 4)):
        draw.line((x, y, x + length - 1, y), fill=fold)
        draw.line((x + 1, y - 1, x + length - 1, y - 1), fill=light)
    return side, top


def wire_tile():
    image = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(image)
    shade, iron, light, knot = "#646961", "#8d9388", "#b3b7a8", "#c4c7b7"
    for start, end in (((0, 4), (12, 13)), ((5, 2), (15, 9)),
                       ((0, 11), (10, 3)), ((5, 13), (15, 5))):
        draw.line((start, end), fill=shade)
    for y in (1, 7, 14):
        draw.line((0, y, 3, y, 5, y + 1, 10, y + 1, 12, y, 15, y), fill=iron)
        draw.line((5, y + 1, 8, y + 1), fill=light)
    for x, y in ((3, 1), (12, 1), (6, 8), (13, 7), (3, 14), (10, 15)):
        draw.line((x - 1, y + 1, x + 1, y - 1), fill=iron)
        draw.point((x, y), fill=knot)
    return image


def stencil(draw, position, rows, fill):
    x, y = position
    for dy, row in enumerate(rows):
        for dx, pixel in enumerate(row):
            if pixel == "#":
                draw.point((x + dx, y + dy), fill=fill)


def crate_tiles():
    wood = [(113, 102, 62), (125, 110, 66), (107, 99, 60), (118, 106, 63)]
    side = grain(220, wood, (4, 8, 12))
    draw = ImageDraw.Draw(side)
    for x in (0, 13):
        draw.rectangle((x, 0, x + 2, 15), fill=(84, 73, 46))
        draw.line((x + 1, 0, x + 1, 15), fill=(116, 99, 60))
        draw.point([(x + 1, 2), (x + 1, 13)], fill=(164, 153, 113))
    draw.line((0, 0, 15, 0), fill=(150, 129, 80))
    draw.line((0, 15, 15, 15), fill=(72, 62, 37))
    front = side.copy()
    draw = ImageDraw.Draw(front)
    paint = (226, 212, 161)
    stencil(draw, (1, 1), (
        "##..#.#", ".#.....", "##.####", "#..#.##", "##.####", ".#..#..", ".#.####", "#...#..",
    ), paint)
    stencil(draw, (8, 2), (
        ".#...#.", "#######", ".#...#.", ".#.#...", "#..####", ".#.#..#", "#...#.#", "##...##",
    ), paint)
    stencil(draw, (4, 11), ("###", "#.#", "#.#", "###"), (192, 162, 110))
    stencil(draw, (8, 11), ("###", "..#", ".#.", ".#."), (192, 162, 110))
    lid = grain(221, wood, (4, 8, 12), vertical=True)
    draw = ImageDraw.Draw(lid)
    for y in (1, 12):
        draw.rectangle((0, y, 15, y + 2), fill=(91, 77, 46))
        draw.line((0, y, 15, y), fill=(142, 119, 68))
        draw.point([(1, y + 1), (14, y + 1)], fill=(180, 169, 124))
    return front, side, lid


def hatch_tiles():
    wood = [(101, 74, 51), (119, 83, 54), (107, 78, 54), (118, 85, 56)]
    panel = grain(381, wood, (4, 8, 12), vertical=True)
    draw = ImageDraw.Draw(panel)
    for y in (2, 12):
        draw.rectangle((0, y, 15, y + 2), fill=(58, 57, 50))
        draw.line((0, y, 15, y), fill=(120, 116, 96))
        for x in (1, 5, 10, 14):
            draw.point((x, y + 1), fill=(168, 158, 126))
    draw.rectangle((6, 5, 10, 10), fill=(64, 55, 43))
    draw.line([(7, 6), (9, 6), (10, 7), (10, 8), (9, 9), (7, 9), (6, 8), (6, 7), (7, 6)],
              fill=(169, 151, 114))
    draw.line((0, 15, 15, 15), fill=(66, 48, 35))
    edge = grain(382, [(105, 75, 48)])
    draw = ImageDraw.Draw(edge)
    draw.line((0, 13, 15, 13), fill=(61, 46, 34))
    draw.line((0, 15, 15, 15), fill=(134, 100, 65))
    return panel, edge


def radio_tiles():
    cabinet = grain(480, [(101, 58, 36)])
    draw = ImageDraw.Draw(cabinet)
    draw.rectangle((0, 0, 15, 15), outline=(58, 34, 24))
    draw.line((1, 1, 14, 1), fill=(144, 85, 54))
    draw.line((1, 14, 14, 14), fill=(111, 64, 40))
    panel = grain(481, [(70, 43, 29)])
    draw = ImageDraw.Draw(panel)
    draw.rectangle((1, 2, 8, 12), fill=(150, 118, 71), outline=(201, 169, 103))
    draw.rectangle((2, 3, 7, 11), fill=(78, 59, 40))
    for y in (4, 6, 8, 10):
        draw.line((2, y, 7, y), fill=(179, 144, 91))
        draw.point((2, y + 1), fill=(123, 96, 62))
    draw.rectangle((10, 2, 14, 8), fill=(176, 151, 91), outline=(211, 185, 123))
    draw.rectangle((11, 3, 13, 7), fill=(82, 83, 57))
    draw.line((11, 5, 13, 5), fill=(227, 188, 101))
    draw.point((12, 6), fill=(194, 98, 59))
    for x in (10, 13):
        draw.rectangle((x, 10, x + 1, 12), fill=(39, 30, 23))
        draw.point((x, 10), fill=(203, 162, 92))
    return cabinet, panel


def textures():
    # Half slabs retain their existing textures. The full block has its own face tiles.
    bag_side, bag_top = sandbag_tiles()
    burlap_side, burlap_top = burlap_tiles()
    crate_front, crate_side, crate_lid = crate_tiles()
    hatch_panel, hatch_edge = hatch_tiles()
    radio_case, radio_front = radio_tiles()
    stake = grain(290, [(132, 94, 57)], vertical=True)
    draw = ImageDraw.Draw(stake)
    draw.line((0, 0, 0, 15), fill=(83, 60, 40))
    draw.line((14, 0, 14, 15), fill=(159, 115, 71))
    draw.line([(4, 3), (5, 5), (4, 9), (4, 13)], fill=(105, 73, 45))
    beam = stake.transpose(Image.Transpose.ROTATE_90)
    endgrain = grain(293, [(156, 116, 73)])
    draw = ImageDraw.Draw(endgrain)
    for bounds in ((1, 1, 14, 14), (4, 4, 11, 11), (7, 7, 8, 8)):
        draw.rectangle(bounds, outline=(112, 79, 48))
    return {
        "sandbag_side": bag_side, "sandbag_top": bag_top,
        "sandbag_burlap_side": burlap_side, "sandbag_burlap_top": burlap_top,
        "barbed_wire": wire_tile(),
        "ammo_crate_front": crate_front, "ammo_crate_side": crate_side, "ammo_crate_lid": crate_lid,
        "cheval_de_frise_stake": stake, "cheval_de_frise_beam": beam,
        "cheval_de_frise_end": endgrain,
        "tunnel_hatch_panel": hatch_panel, "tunnel_hatch_edge": hatch_edge,
        "radio_case": radio_case, "radio_front": radio_front,
    }


def face(texture, uv=FULL_UV):
    return {"texture": "#" + texture, "uv": uv}


def box(start, end, texture, overrides=None):
    faces = dict.fromkeys(FACES, face(texture))
    faces.update(overrides or {})
    return {"from": start, "to": end, "faces": faces}


def model(tiles, elements, **options):
    return {
        "parent": "minecraft:block/block",
        "textures": {"particle": "#" + next(iter(tiles)),
                     **{key: "beatjap:block/" + name for key, name in tiles.items()}},
        **options,
        "elements": elements,
    }


def bag_course(bottom):
    parts = []
    for low, high, inset in ((0, 1, 0.4), (1, 7, 0), (7, 8, 0.4)):
        y0, y1 = bottom + low, bottom + high
        faces = {direction: face("side", [inset, 16 - y1, 16 - inset, 16 - y0])
                 for direction in SIDES}
        parts.append(box([inset, y0, inset], [16 - inset, y1, 16 - inset], "top", faces))
    return parts


def sandbag_model():
    burlap = {"side": "sandbag_burlap_side", "top": "sandbag_burlap_top"}
    lower = dict.fromkeys(SIDES, face("side", [0, 8, 16, 16]))
    upper = dict.fromkeys(SIDES, face("side", [0, 0, 16, 8]))
    return model(burlap, [
        box([0, 0, 0], [16, 8, 16], "top", lower),
        box([.5, 8, .5], [15.5, 16, 15.5], "top", upper),
    ])


def wire_model():
    cards = []
    for start, end, directions in (
        ([0.4, 0, 8], [15.6, 16, 8], ("north", "south")),
        ([8, 0, 0.4], [8, 16, 15.6], ("west", "east")),
    ):
        cards.append({
            "from": start, "to": end,
            "rotation": {"origin": [8, 8, 8], "axis": "y", "angle": 45, "rescale": True},
            "shade_direction_override": "up",
            "faces": dict.fromkeys(directions, face("wire")),
        })
    return model({"wire": "barbed_wire"}, cards, ambientocclusion=False)


def obstacle_model():
    endgrain = face("end")
    elements = [box([0, 6.8, 6.7], [16, 9.2, 9.3], "beam", {"west": endgrain, "east": endgrain})]
    for x in (4, 12):
        for angle, center in ((45, x - 0.35), (-45, x + 0.35)):
            for y0, y1, width in ((-1.8, 15.1, 2.2), (15.1, 16.8, 1.45), (16.8, 18, 0.7)):
                part = box([center - width / 2, y0, 8 - width / 2],
                           [center + width / 2, y1, 8 + width / 2],
                           "stake", {"up": endgrain, "down": endgrain})
                part["rotation"] = {"origin": [center, 8, 8], "axis": "x", "angle": angle}
                elements.append(part)
    return model({"stake": "cheval_de_frise_stake", "beam": "cheval_de_frise_beam",
                  "end": "cheval_de_frise_end"}, elements)


def hatch_model(start, end, opened=False):
    if opened:
        # Match the orientable vanilla trapdoor: the hinge edge sits at the foot of the lid.
        panel = face("panel", [0, 16, 16, 0])
        faces = dict.fromkeys(("north", "south"), panel)
        faces.update({direction: face("edge", [0, 13, 16, 16]) for direction in ("up", "down")})
        faces.update({direction: face("edge", [13, 0, 16, 16]) for direction in ("east", "west")})
    else:
        faces = dict.fromkeys(SIDES, face("edge", [0, 13, 16, 16]))
        faces["up"] = face("panel", [0, 16, 16, 0])
    return model({"panel": "tunnel_hatch_panel", "edge": "tunnel_hatch_edge"},
                 [box(start, end, "panel", faces)])


def radio_model():
    feet = [box([x, 0, z], [x + 2, 1, z + 2], "cabinet") for x in (2, 12) for z in (4, 10)]
    elements = [
        *feet,
        box([1, 1, 3], [15, 2, 13], "cabinet"),
        box([1.35, 2, 3.3], [14.65, 9.5, 12.7], "cabinet", {"south": face("front")}),
        box([1, 9.5, 3], [15, 10.5, 13], "cabinet"),
    ]
    display = {"gui": {"rotation": [25, 315, 0], "translation": [0, 1, 0], "scale": [0.9] * 3}}
    return model({"cabinet": "radio_case", "front": "radio_front"}, elements, display=display)


def block_models():
    burlap = {"side": "sandbag_side", "top": "sandbag_top"}
    crate = {"side": "ammo_crate_side", "front": "ammo_crate_front", "lid": "ammo_crate_lid"}
    crate_faces = {**dict.fromkeys(("north", "south"), face("front")),
                   **dict.fromkeys(("up", "down"), face("lid"))}
    return {
        "sandbag": sandbag_model(),
        "sandbag_slab": model(burlap, bag_course(0)),
        "sandbag_slab_top": model(burlap, bag_course(8)),
        "barbed_wire": wire_model(),
        "ammo_crate": model(crate, [box([0, 0, 0], [16, 16, 16], "side", crate_faces)]),
        "cheval_de_frise": obstacle_model(),
        "tunnel_hatch": hatch_model([0, 0, 0], [16, 3, 16]),
        "tunnel_hatch_top": hatch_model([0, 13, 0], [16, 16, 16]),
        "tunnel_hatch_open": hatch_model([0, 0, 13], [16, 16, 16], opened=True),
        "radio": radio_model(),
    }


def variant(name, **rotation):
    return {"model": "beatjap:block/" + name, **rotation}


def blockstates():
    states = {name: {"": variant(name)} for name in NAMES}
    facings = (("north", 0), ("east", 90), ("south", 180), ("west", 270))
    for name, front_offset in (("sandbag", 0), ("radio", 180)):
        states[name] = {}
        for direction, angle in facings:
            yaw = (angle + front_offset) % 360
            states[name][f"facing={direction}"] = variant(name, **({"y": yaw} if yaw else {}))
    states["sandbag_slab"] = {
        "type=bottom": variant("sandbag_slab"),
        "type=top": variant("sandbag_slab_top"),
        "type=double": variant("sandbag"),
    }
    hatch = {}
    for direction, angle in facings:
        yaw = {"y": angle} if angle else {}
        for half, closed in (("bottom", "tunnel_hatch"), ("top", "tunnel_hatch_top")):
            hatch[f"facing={direction},half={half},open=false"] = variant(closed, **yaw)
            opened = {"x": 180, "y": (angle + 180) % 360} if half == "top" else yaw
            hatch[f"facing={direction},half={half},open=true"] = variant("tunnel_hatch_open", **opened)
    states["tunnel_hatch"] = hatch
    return states


def face_vertices(part):
    x0, y0, z0 = part["from"]
    x1, y1, z1 = part["to"]
    # Top-left, top-right and bottom-left in Minecraft's face UV orientation.
    return {
        "north": ((x1, y1, z0), (x0, y1, z0), (x1, y0, z0)),
        "south": ((x0, y1, z1), (x1, y1, z1), (x0, y0, z1)),
        "west": ((x0, y1, z0), (x0, y1, z1), (x0, y0, z0)),
        "east": ((x1, y1, z1), (x1, y1, z0), (x1, y0, z1)),
        "up": ((x0, y1, z0), (x1, y1, z0), (x0, y1, z1)),
        "down": ((x0, y0, z1), (x1, y0, z1), (x0, y0, z0)),
    }


def rotate(point, rotation):
    axis = "xyz".index(rotation["axis"])
    a, b = (axis + 1) % 3, (axis + 2) % 3
    origin = rotation["origin"]
    offset = [component - coordinate for component, coordinate in zip(point, origin)]
    angle = math.radians(rotation["angle"])
    sine, cosine = math.sin(angle), math.cos(angle)
    scale = 1 / cosine if rotation.get("rescale") else 1
    offset[a], offset[b] = ((offset[a] * cosine - offset[b] * sine) * scale,
                            (offset[a] * sine + offset[b] * cosine) * scale)
    return tuple(component + coordinate for component, coordinate in zip(offset, origin))


def project(point):
    yaw = math.radians(28)
    x, y, z = point[0] - 8, point[1], point[2] - 8
    distance = x * math.sin(yaw) + z * math.cos(yaw)
    return (138 + 8.5 * (x * math.cos(yaw) - z * math.sin(yaw)),
            175 + 8.5 * (0.5 * distance - math.sqrt(0.75) * y),
            math.sqrt(0.75) * distance + 0.5 * y)


def paint_face(image, depths, projected, texture, uv, light):
    (x, y, depth), (x1, y1, depth1), (x2, y2, depth2) = projected
    dx1, dy1, dx2, dy2 = x1 - x, y1 - y, x2 - x, y2 - y
    area = dx1 * dy2 - dy1 * dx2
    if area <= 0.0001:
        return
    xs, ys = (x, x1, x2, x + dx1 + dx2), (y, y1, y2, y + dy1 + dy2)
    u0, v0, u1, v1 = uv
    pixels = image.load()
    texels = texture.load()
    for py in range(max(0, math.floor(min(ys))), min(image.height, math.ceil(max(ys)))):
        for px in range(max(0, math.floor(min(xs))), min(image.width, math.ceil(max(xs)))):
            ox, oy = px + 0.5 - x, py + 0.5 - y
            s = (ox * dy2 - oy * dx2) / area
            t = (dx1 * oy - dy1 * ox) / area
            if not (0 <= s <= 1 and 0 <= t <= 1):
                continue
            rank = depth + s * (depth1 - depth) + t * (depth2 - depth)
            if rank <= depths[py][px]:
                continue
            tx = min(15, int(u0 + s * (u1 - u0)))
            ty = min(15, int(v0 + t * (v1 - v0)))
            r, g, b, opacity = texels[tx, ty]
            if opacity:
                depths[py][px] = rank
                pixels[px, py] = (int(r * light), int(g * light), int(b * light), opacity)


def render(block, tiles):
    image = Image.new("RGBA", (276, 240))
    depths = [[-math.inf] * image.width for _ in range(image.height)]
    lighting = {"up": 1.0, "south": 0.88, "west": 0.77, "east": 0.73, "north": 0.82, "down": 0.62}
    for part in block["elements"]:
        vertices = face_vertices(part)
        for direction, surface in part["faces"].items():
            points = vertices[direction]
            if "rotation" in part:
                points = [rotate(point, part["rotation"]) for point in points]
            texture_id = block["textures"][surface["texture"][1:]].split("/")[-1]
            light = lighting[part.get("shade_direction_override", direction)]
            paint_face(image, depths, list(map(project, points)), tiles[texture_id], surface["uv"], light)
    return image


def make_preview(models, tiles):
    tiles = {name: image.convert("RGBA") for name, image in tiles.items()}
    labels = (
        ("sandbag", "Sandbag"), ("sandbag_slab", "Sandbag slab"),
        ("barbed_wire", "Barbed wire"), ("ammo_crate", "Ammo crate"),
        ("cheval_de_frise", "Cheval de frise"), ("tunnel_hatch", "Tunnel hatch · closed"),
        ("tunnel_hatch_open", "Tunnel hatch · open"), ("radio", "Vacuum tube radio"),
    )
    sheet = Image.new("RGB", (1192, 646), "#242823")
    draw = ImageDraw.Draw(sheet)
    draw.text((22, 14), "Beatjap  /  Fortification blocks",
              fill="#ece6cf", font=ImageFont.load_default(size=25))
    for index, (name, label) in enumerate(labels):
        x = 22 + index % 4 * 288
        y = 58 + index // 4 * 288
        draw.rectangle((x, y, x + 275, y + 273), fill="#363b33", outline="#54594c")
        floor = [(x + round(px), y + round(py)) for px, py, _ in
                 map(project, ((0, 0, 0), (16, 0, 0), (16, 0, 16), (0, 0, 16)))]
        draw.polygon(floor, fill="#2e332c", outline="#4b5044")
        sprite = render(models[name], tiles)
        sheet.paste(sprite, (x, y), sprite)
        draw.text((x + 14, y + 244), label, fill="#e7dfc7", font=ImageFont.load_default(size=17))
    output = MOD.parent / "_preview/blocks.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output)


def main(pilot=False):
    tiles = textures()
    models = block_models()
    if pilot:
        tiles = {name: tiles[name] for name in ("sandbag_burlap_side", "sandbag_burlap_top", "barbed_wire")}
        models = {name: models[name] for name in ("sandbag", "barbed_wire")}
    else:
        redraw = run_path(str(Path(__file__).with_name("fortification_redraw.py")))
        new_tiles, new_models = redraw["assets"]()
        tiles.update(new_tiles)
        models.update(new_models)
    for name, texture in tiles.items():
        path = ASSETS / f"textures/block/{name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        texture.save(path)
    for name, block in models.items():
        put_json(ASSETS / f"models/block/{name}.json", block)
    if pilot:
        return
    for name, states in blockstates().items():
        put_json(ASSETS / f"blockstates/{name}.json", {"variants": states})
        put_json(ASSETS / f"items/{name}.json",
                 {"model": {"type": "minecraft:model", "model": "beatjap:item/" + name}})
        put_json(ASSETS / f"models/item/{name}.json", {"parent": "beatjap:block/" + name})
    put_json(MOD.parent / "_lang_fragment.json", {
        language: {"block.beatjap." + name: label[index] for name, label in NAMES.items()}
        for index, language in enumerate(("zh_cn", "en_us"))
    })
    make_preview(models, tiles)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", action="store_true", help="Only generate the full sandbag and barbed wire.")
    main(pilot=parser.parse_args().pilot)
