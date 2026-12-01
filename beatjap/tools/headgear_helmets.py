"""Build the two BeatJap steel helmets and their fitting sheet with Python -I."""

import json
from math import cos, radians, sin, tau
from pathlib import Path
from random import Random
from runpy import run_path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont


TOOLS = Path(__file__).resolve().parent
WORKTREE = TOOLS.parents[1]
ASSETS = TOOLS.parent / "src/main/resources/assets/beatjap"
ATLAS = ASSETS / "textures/item/headgear_helmets_materials.png"
PREVIEW = WORKTREE / "_preview/headgear_helmets.png"
ARMORY_TOOLS = WORKTREE / "beatjapgun/tools"
armory = run_path(str(ARMORY_TOOLS / "armory_assets.py"))
renderer = run_path(str(ARMORY_TOOLS / "preview_models.py"))
skin_uv = run_path(str(TOOLS / "skin_assets.py"))["UV"]
put, transform = armory["put"], armory["transform"]
corners, rasterize = renderer["corners"], renderer["rasterize"]
face_corners = renderer["FACE_CORNERS"]

# MC 26.3 CustomHeadLayer: translate Y -4 px in ModelPart space, turn 180°
# about Y, then scale (.625, -.625, -.625). ItemTransform centres at (8,8,8).
# In upright fitting coordinates the chin is Y=0, the head spans Y=0..8,
# +Z faces forward and +X is the wearer's left. The item faces north in JSON.
HEAD_SCALE = .625
HEAD_LIFT = 4
HEAD = transform([0, 0, 0], [0, 3.2, 0], 1)
HAT_CLEARANCE = 4.52  # PlayerModel's outer skin layer extends from ±4 to ±4.5.
ROOF = 8.52
MODEL_SIDE = {
    "north": "south", "south": "north", "east": "west", "west": "east",
    "up": "up", "down": "down",
}
SKIN_SIDE = {
    "north": "back", "south": "front", "east": "left", "west": "right",
    "up": "top", "down": "bottom",
}
FACE_LIGHT = {"north": .85, "south": .98, "east": .92, "west": .88, "up": 1.00, "down": .77}

PAINT = {
    "m35_shell": "5b6558", "m35_crown": "606a5c", "m35_skirt": "515c4e",
    "m35_edge": "636e60", "m35_inner": "3a4138",
    "type90_shell": "81764e", "type90_crown": "8b8157", "type90_skirt": "756d48",
    "type90_edge": "93855a", "type90_inner": "4d4835",
}
MARKS = ("white_sun", "vent", "brass_star")
TILES = {name: (i % 4 * 16, i // 4 * 16) for i, name in enumerate((*PAINT, *MARKS))}


def rays(count, outer, inner, center=(7.5, 7.5)):
    points = []
    for i in range(count * 2):
        angle = tau * i / (count * 2)
        radius = inner if i % 2 else outer
        points.append((round(center[0] + sin(angle) * radius), round(center[1] - cos(angle) * radius)))
    return points


def paint_atlas():
    atlas = Image.new("RGBA", (64, 64))
    rng = Random(35090)
    for name, color in PAINT.items():
        tile = Image.new("RGBA", (16, 16))
        rgb = tuple(bytes.fromhex(color))
        for y in range(16):
            band = 3 if y < 5 else (-3 if y >= 13 else 0)
            for x in range(16):
                grain = rng.choice((-2, 0, 0, 0, 0, 0, 2))
                tone = band + grain
                tile.putpixel((x, y), (*(channel + tone for channel in rgb), 255))
        atlas.paste(tile, TILES[name])

    sun = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(sun)
    draw.ellipse((1, 1, 14, 14), fill="#365775", outline="#274259")
    draw.polygon(rays(12, 5.7, 3.5), fill="#e2e4d5")
    draw.ellipse((4, 4, 11, 11), fill="#365775")
    draw.ellipse((5, 5, 10, 10), fill="#e2e4d5")
    atlas.paste(sun, TILES["white_sun"])

    vent = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(vent)
    draw.ellipse((1, 1, 14, 14), fill="#3f473d")
    draw.ellipse((2, 2, 12, 12), fill="#788073")
    draw.ellipse((4, 4, 11, 11), fill="#5a6457")
    draw.ellipse((5, 5, 10, 10), fill="#30362e")
    atlas.paste(vent, TILES["vent"])

    star = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(star)
    draw.polygon(rays(5, 7.1, 3.2), fill="#8e713b")
    draw.polygon(rays(5, 6.0, 2.7, (7.5, 7.1)), fill="#c6a255")
    draw.polygon([(8, 1), (8, 7), (2, 6), (6, 6)], fill="#dbc080")
    atlas.paste(star, TILES["brass_star"])
    ATLAS.parent.mkdir(parents=True, exist_ok=True)
    atlas.save(ATLAS)


def model_point(point):
    x, y, z = point
    coordinates = (8 - x / HEAD_SCALE, 8 + (y - HEAD_LIFT) / HEAD_SCALE - HEAD["translation"][1],
                   8 - z / HEAD_SCALE)
    return [round(value, 4) for value in coordinates]


def box(start, end, materials):
    a, b = model_point(start), model_point(end)
    faces = {}
    for side, name in materials.items():
        x, y = TILES[name]
        faces[MODEL_SIDE[side]] = {"uv": [x / 4, y / 4, (x + 16) / 4, (y + 16) / 4],
                                   "texture": "#materials"}
    return {"from": list(map(min, a, b)), "to": list(map(max, a, b)), "faces": faces}


def low_profile(width, back, front, corner):
    """Five strips round the outside corners while leaving room for the square head."""
    c = HAT_CLEARANCE
    return ((back, -c, corner), (-c, -3.25, width - .10), (-3.25, 3.25, width),
            (3.25, c, width - .10), (c, front, corner))


def oval_profile(width, depth, center):
    sections = ((-1, -.81, .56), (-.81, -.57, .82), (-.57, -.30, .94),
                (-.30, .30, 1), (.30, .57, .94), (.57, .81, .82), (.81, 1, .56))
    return [(center + a * depth, center + b * depth, w * width) for a, b, w in sections]


def shell_layer(y0, y1, profile, finish, liner, *, hollow=False, front_limit=None):
    faces = dict.fromkeys(MODEL_SIDE, finish)
    faces["down"] = liner
    elements = []
    for back, front, width in profile:
        if front_limit is not None:
            front = min(front, front_limit)
        if front <= back:
            continue
        bands = [(-width, width)]
        if hollow and back >= -HAT_CLEARANCE and front <= HAT_CLEARANCE:
            bands = [(-width, -HAT_CLEARANCE), (HAT_CLEARANCE, width)]
        for left, right in bands:
            if left < right:
                elements.append(box((left, y0, back), (right, y1, front), faces))
    return elements


def side_mark(side, x, y, z, size, tile):
    # Only the outer face of the very thin cuboid is drawn, just off the paint.
    half = size / 2
    return box((x - .008, y - half, z - half), (x + .008, y + half, z + half), {side: tile})


def m35_helmet():
    inner = "m35_inner"
    elements = []
    # The lower edges rise from the rear skirt through the ear cut-out to the peak.
    for low, high, width, back, front, corner, finish, limit in (
        (4.18, 4.38, 4.95, -5.75, 5.08, 3.55, "m35_edge", .56),
        (4.38, 5.02, 5.06, -5.80, 5.08, 3.73, "m35_skirt", 1.22),
        (5.02, 5.24, 5.06, -5.64, 5.08, 3.79, "m35_skirt", 2.62),
        (5.24, 5.45, 5.04, -5.53, 5.17, 3.99, "m35_edge", None),
        (5.45, 6.01, 4.96, -5.32, 5.10, 3.92, "m35_skirt", None),
        (6.01, 6.62, 4.84, -5.08, 4.88, 3.96, "m35_skirt", None),
        (6.62, ROOF, 4.73, -4.77, 4.72, 4.27, "m35_shell", None),
    ):
        elements.extend(shell_layer(low, high, low_profile(width, back, front, corner),
                                    finish, inner, hollow=True, front_limit=limit))
    elements.extend(shell_layer(ROOF, 8.65, low_profile(4.73, -4.77, 4.72, 4.27),
                                "m35_shell", inner))
    for low, high, width, depth, center in (
        (8.65, 9.09, 4.51, 4.51, -.10), (9.09, 9.56, 4.14, 4.17, -.13),
        (9.56, 9.93, 3.54, 3.66, -.17), (9.93, 10.18, 2.70, 2.90, -.21),
    ):
        elements.extend(shell_layer(low, high, oval_profile(width, depth, center),
                                    "m35_crown", inner))
    elements += [side_mark("east", 4.73, 7.51, 1.46, 1.34, "white_sun"),
                 side_mark("east", 4.73, 7.87, -.73, .64, "vent"),
                 side_mark("west", -4.73, 7.87, -.73, .64, "vent")]
    return elements


def type90_helmet():
    inner = "type90_inner"
    elements = []
    for low, high, width, back, front, corner, finish in (
        (5.14, 5.33, 4.90, -4.97, 4.93, 4.03, "type90_edge"),
        (5.33, 5.51, 4.80, -4.87, 4.85, 4.08, "type90_skirt"),
        (5.51, 7.63, 4.75, -4.78, 4.76, 4.28, "type90_shell"),
        (7.63, ROOF, 4.66, -4.70, 4.68, 4.19, "type90_shell"),
    ):
        elements.extend(shell_layer(low, high, low_profile(width, back, front, corner), finish, inner, hollow=True))
    elements.extend(shell_layer(ROOF, 8.65, low_profile(4.66, -4.70, 4.68, 4.17),
                                "type90_shell", inner))
    for low, high, width, depth in (
        (8.65, 9.25, 4.46, 4.44), (9.25, 9.89, 4.08, 4.06), (9.89, 10.43, 3.57, 3.55),
        (10.43, 10.83, 2.93, 2.95), (10.83, 11.10, 2.04, 2.11),
    ):
        elements.extend(shell_layer(low, high, oval_profile(width, depth, -.03), "type90_crown", inner))
    # The small raised vent cap has a dark seat and a bevelled pixel silhouette.
    for low, high, size, finish in ((11.10, 11.19, .46, "type90_skirt"),
                                    (11.19, 11.33, .39, "type90_edge")):
        elements.extend(shell_layer(low, high, oval_profile(size, size, -.05), finish, inner))
    elements.append(box((-.71, 6.06, 4.76), (.71, 7.49, 4.77), {"south": "brass_star"}))
    return elements


HELMETS = (
    (m35_helmet, "M35 钢盔", "M35 Steel Helmet", "guo/central_soldier.png", 145),
    (type90_helmet, "九〇式铁帽", "Type 90 Steel Helmet", "ri/ri_private.png", 155),
)


def rotate_view(point, yaw, pitch):
    return renderer["project"](point, radians(-90 - yaw), radians(pitch))


def display_point(point, rotation):
    return rotate_view(tuple(value - 8 for value in point), rotation[1], rotation[0])


def framed_transform(elements, rotation, max_scale, lift=0):
    points = [display_point(p, rotation) for element in elements for p in corners(element)]
    xs, ys, _ = zip(*points)
    scale = round(min(max_scale, 14.2 / max(max(xs) - min(xs), max(ys) - min(ys))), 4)
    offset = [-(max(xs) + min(xs)) * scale / 2, (max(ys) + min(ys)) * scale / 2 + lift, 0]
    return transform(rotation, [round(value, 4) for value in offset], scale)


def write_model(name, elements, gui_yaw):
    display = {
        "gui": framed_transform(elements, [24, gui_yaw, 0], .92),
        "ground": framed_transform(elements, [0, 160, 0], .45, 2.1),
        "fixed": framed_transform(elements, [0, 180, 0], .84),
        "thirdperson_righthand": transform([65, 148, 0], [0, 2.5, 1], .48),
        "thirdperson_lefthand": transform([65, 148, 0], [0, 2.5, 1], .48),
        "firstperson_righthand": transform([0, 146, 16], [1.13, 2.6, 1.13], .60),
        "firstperson_lefthand": transform([0, 146, 16], [1.13, 2.6, 1.13], .60),
        "head": HEAD,
    }
    put(ASSETS / f"models/item/{name}.json", {
        "gui_light": "side",
        "textures": {"particle": "#materials", "materials": "beatjap:item/headgear_helmets_materials"},
        "display": display, "elements": elements,
    })
    put(ASSETS / f"items/{name}.json", {"model": {"type": "minecraft:model", "model": f"beatjap:item/{name}"}})


def helmet_faces(model, atlas):
    faces = []
    for element in model["elements"]:
        vertices = corners(element)
        for side, face in element["faces"].items():
            uv = [round(n * atlas.width / 16) for n in face["uv"]]
            tile = ImageEnhance.Brightness(atlas.crop(uv)).enhance(FACE_LIGHT[MODEL_SIDE[side]])
            faces.append((tuple(vertices[i] for i in face_corners[side]), tile))
    return faces


def fitting_point(point, head):
    # HEAD has no rotation, so the remaining signs come from the vanilla layer.
    x, y, z = (s * (value - 8) + t for value, s, t in zip(point, head["scale"], head["translation"]))
    return -HEAD_SCALE * x, HEAD_LIFT + HEAD_SCALE * y, -HEAD_SCALE * z


def head_faces(path):
    faces = []
    with Image.open(ASSETS / "textures/entity/soldier" / path) as source:
        skin = source.convert("RGBA")
    for layer, expand in (("head", 0), ("hat", .5)):
        lo, hi = -4 - expand, 4 + expand
        vertices = corners({"from": (lo, -expand, lo), "to": (hi, 8 + expand, hi)})
        for key, region in SKIN_SIDE.items():
            tile = skin.crop(skin_uv[layer][region])
            tile = ImageEnhance.Brightness(tile).enhance(FACE_LIGHT[key])
            faces.append((tuple(vertices[i] for i in face_corners[key]), tile))
    return faces


def render(faces, size, projection, scale, origin, samples=2):
    width, height = (side * samples for side in size)
    canvas = Image.new("RGBA", (width, height))
    depth = [float("-inf")] * (width * height)
    for vertices, tile in faces:
        points = [projection(vertex) for vertex in vertices]
        (ax, ay, _), (bx, by, _), (cx, cy, _) = points
        if (bx - ax) * (cy - ay) <= (by - ay) * (cx - ax):
            continue
        pixels = [((x * scale + origin[0]) * samples, (y * scale + origin[1]) * samples, z)
                  for x, y, z in points]
        rasterize(canvas, depth, pixels, tile)
    return canvas.resize(size, Image.Resampling.LANCZOS)


def write_preview():
    size = (1064, 680)
    sheet = Image.new("RGBA", size, "#edeae1")
    draw = ImageDraw.Draw(sheet)
    heading = ImageFont.load_default(size=29)
    label = ImageFont.load_default(size=16)
    note = ImageFont.load_default(size=13)
    ink, muted = "#252f2a", "#4b5951"
    draw.text((28, 24), "RegionMemes / Steel Helmets", font=heading, fill=ink)
    draw.line((28, 68, 1036, 68), fill="#b4bab0")
    columns = ((28, 236), (276, 236), (524, 276), (812, 224))
    for (x, width), title in zip(columns, ("Front", "Left side", "45°", "Inventory")):
        draw.text((x + width / 2, 89), title, anchor="mm", font=label, fill=muted)

    with Image.open(ATLAS) as source:
        atlas = source.convert("RGBA")
    for index, (build, _, title, skin_path, _) in enumerate(HELMETS):
        y = 111 + index * 271
        draw.text((28, y + 1), title, font=label, fill=ink)
        model = json.loads((ASSETS / f"models/item/{build.__name__}.json").read_text(encoding="utf-8"))
        faces = helmet_faces(model, atlas)
        worn = [(tuple(fitting_point(p, model["display"]["head"]) for p in points), tile) for points, tile in faces]
        worn += head_faces(skin_path)
        for (x, width), (yaw, pitch) in zip(columns, ((0, 2), (-90, 3), (-45, 13))):
            draw.rounded_rectangle((x, y + 25, x + width - 1, y + 243), radius=8, fill="#cfd6cd")
            panel = render(worn, (width, 218), lambda p: rotate_view(p, yaw, pitch), 15.5, (width / 2, 188))
            sheet.alpha_composite(panel, (x, y + 25))

        x, width = columns[-1]
        draw.rounded_rectangle((x, y + 25, x + width - 1, y + 243), radius=8, fill="#cfd6cd")
        gui = model["display"]["gui"]
        tx, ty, _ = gui["translation"]
        icon = render(faces, (32, 32),
                      lambda p: display_point(p, gui["rotation"]), gui["scale"][0] * 2,
                      (16 + tx * 2, 16 - ty * 2), samples=3)
        cx, cy = x + width // 2, y + 128
        draw.rectangle((cx - 54, cy - 54, cx + 53, cy + 53), fill="#b4baad",
                       outline="#9ca497", width=2)
        sheet.alpha_composite(icon.resize((96, 96), Image.Resampling.NEAREST), (cx - 48, cy - 48))
        draw.text((cx, cy + 70), "32 px / 3x", anchor="mm", font=note, fill=muted)

    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(PREVIEW)


def main():
    paint_atlas()
    lang = {"zh_cn": {}, "en_us": {}}
    for build, zh, en, _, yaw in HELMETS:
        name = build.__name__
        write_model(name, build(), yaw)
        key = f"item.beatjap.{name}"
        lang["zh_cn"][key], lang["en_us"][key] = zh, en
    put(WORKTREE / "_lang_fragment.json", lang)
    write_preview()


if __name__ == "__main__":
    main()
