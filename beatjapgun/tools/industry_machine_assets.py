"""Generate the three industrial machines. Run with python -I and Pillow.

GUI textures are 176×166 at textures/gui/container/<id>.png. Slot coordinates
refer to the upper-left of the 16×16 item, relative to the GUI origin.

steel_furnace: inputs (43,17), (65,17), fuel (54,53), result (116,35).
  lit_progress (55,36), 14×14, fill from bottom. burn_progress (79,34),
  24×16, fill from left. Both sprites go over the corresponding gray marks.
machine_lathe: input (18,18), fuel (18,37), blueprint (18,56), result (144,36).
  Recipe grid (44,17), 4×3 at 16×18 per entry. Scroll thumb (111,17) travels
  39 px down. Show blueprint_slot at (18,56) when empty.
ammo_press: case (17,18), powder (17,37), lead (17,56), result (145,25).
  Caliber buttons are 80×16 at (44,17) and (44,35).
  The 38×16 press button is at (133,53).
  The press label uses container.beatjapgun.ammo_press.press.
  Draw the case_slot, powder_slot and lead_slot sprites only when empty.

All GUIs use the vanilla inventory positions: (8,84), 18 px pitch, hotbar
at (8,142). The game draws titles, item stacks and button labels. Overlay
sprites are under textures/gui/sprites/container/<id>/.
"""

import argparse
from io import BytesIO
import json
from math import radians
from pathlib import Path
from random import Random
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageEnhance, ImageFont


TOOLS = Path(__file__).resolve().parent
WORKTREE = TOOLS.parents[1]
ASSETS = TOOLS.parent / "src/main/resources/assets/beatjapgun"
CLIENT_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
PREVIEW = WORKTREE / "_preview/gi-a3-machines.png"
MACHINES = {
    "steel_furnace": ("Steel Furnace", "炼钢炉", "lit", "on", "blast_furnace"),
    "machine_lathe": ("Machine Lathe", "机床", "active", "active", "stonecutter"),
    "ammo_press": ("Ammo Press", "装弹机", "pressed", "pressed", "grindstone"),
}
FACING = {"north": 0, "east": 90, "south": 180, "west": 270}
CALIBER_BUTTONS = ((44, 17), (44, 35))
CALIBER_WIDTH = 80
PRESS_BUTTON = (133, 53)
AMMO_GHOSTS = {"case_slot": (17, 18), "powder_slot": (17, 37), "lead_slot": (17, 56)}
BASE = "#c6c6c6"
WELL = "#8b8b8b"
RECESS = "#373737"


def save_png(path, image):
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def rectangles(draw, color, *areas):
    for area in areas:
        draw.rectangle(area, fill=color)


def cast_iron(name, tones):
    """Lay down a handful of contiguous patches from a fixed five-tone plate."""
    face = Image.new("RGB", (16, 16), tones[0])
    draw = ImageDraw.Draw(face)
    rng = Random("beatjapgun:industry:" + name)
    for _ in range(17):
        x, y = rng.randrange(1, 14), rng.randrange(1, 15)
        draw.rectangle((x, y, min(14, x + rng.randrange(1, 4)), y + rng.randrange(2)),
                       fill=rng.choice(tones[1:]))
    return face


def rivets(draw, points, dark="#303332", light="#a2a29a"):
    for x, y in points:
        draw.point((x, y), fill=dark)
        draw.point((x, y - 1), fill=light)


def furnace_tiles():
    iron = ("#575857", "#4f5151", "#60605d", "#646360", "#545450")
    side = cast_iron("furnace_side", iron)
    plate = ImageDraw.Draw(side)
    rectangles(plate, "#767773", (0, 0, 15, 0), (0, 2, 1, 12))
    rectangles(plate, "#686863", (2, 1, 13, 1), (2, 12, 13, 12))
    rectangles(plate, "#343738", (0, 3, 15, 3), (14, 4, 15, 13), (0, 15, 15, 15))
    rectangles(plate, "#767571", (0, 13, 15, 13))
    rectangles(plate, "#5d5e5b", (0, 14, 15, 14))
    rivets(plate, ((1, 2), (14, 2), (1, 12), (14, 12)))

    top = cast_iron("furnace_top", iron)
    draw = ImageDraw.Draw(top)
    draw.rectangle((0, 0, 15, 15), outline="#7a7973")
    draw.rectangle((2, 2, 13, 13), outline="#3b3d3d")
    rectangles(draw, "#6c6c66", (3, 3, 12, 3), (3, 4, 3, 12))
    rectangles(draw, "#303334", (6, 5, 10, 5), (5, 8, 11, 8), (6, 11, 10, 11))
    rectangles(draw, "#73736c", (6, 6, 10, 6), (5, 9, 11, 9), (6, 12, 10, 12))
    rivets(draw, ((1, 2), (14, 2), (1, 14), (14, 14)))

    front = side.copy()
    draw = ImageDraw.Draw(front)
    draw.polygon(((3, 12), (3, 7), (5, 5), (10, 5), (12, 7), (12, 12)), fill="#382b28")
    rectangles(draw, "#9f7358", (5, 5, 10, 5), (4, 6, 5, 7), (3, 8, 4, 10))
    rectangles(draw, "#7c5745", (7, 5, 7, 6), (10, 6, 11, 7), (11, 8, 12, 10),
               (3, 11, 4, 12), (11, 11, 12, 12))
    rectangles(draw, "#ad8162", (6, 6, 6, 6), (8, 6, 9, 6), (3, 8, 3, 9))
    rectangles(draw, "#523b34", (4, 8, 4, 9), (11, 10, 12, 10), (4, 11, 4, 12))
    rectangles(draw, "#242121", (5, 8, 10, 11), (6, 7, 9, 7))
    rectangles(draw, "#6a4a39", (5, 12, 10, 12), (6, 8, 6, 11), (9, 8, 9, 11))
    rectangles(draw, "#84624e", (5, 12, 6, 12), (8, 12, 9, 12))

    burning = front.copy()
    draw = ImageDraw.Draw(burning)
    rectangles(draw, "#703b2b", (5, 8, 10, 11), (6, 7, 9, 7))
    draw.polygon(((5, 11), (5, 10), (6, 9), (7, 10), (8, 7),
                  (9, 9), (10, 8), (10, 11)), fill="#b9542e")
    draw.polygon(((5, 11), (6, 10), (7, 11), (8, 8), (9, 10), (10, 10), (10, 11)),
                 fill="#e4873b")
    rectangles(draw, "#f7bf62", (7, 11, 9, 11), (8, 10, 8, 10))
    rectangles(draw, "#b98561", (4, 8, 4, 9), (11, 9, 11, 9), (5, 12, 10, 12))
    return dict(zip(("side", "top", "front", "front_on"), (side, top, front, burning)))


def lathe_tiles():
    iron = ("#565d58", "#505650", "#5b625b", "#626962", "#555b53")
    bed = cast_iron("lathe_bed", iron)
    draw = ImageDraw.Draw(bed)
    rectangles(draw, "#787f73", (0, 9, 15, 9))
    rectangles(draw, "#3b423e", (0, 10, 15, 10), (2, 11, 13, 14), (0, 15, 15, 15))
    rectangles(draw, "#505651", (3, 11, 12, 13))
    rectangles(draw, "#686f65", (3, 11, 9, 11))
    rivets(draw, ((1, 13), (14, 13)))

    ways = cast_iron("lathe_ways", iron)
    draw = ImageDraw.Draw(ways)
    draw.rectangle((0, 0, 15, 15), outline="#798074")
    for z in (5, 10):
        rectangles(draw, "#3b423e", (1, z - 1, 14, z - 1), (1, z + 1, 14, z + 1))
        rectangles(draw, "#90958c", (1, z, 14, z))

    housing = cast_iron("lathe_housing", iron)
    draw = ImageDraw.Draw(housing)
    rectangles(draw, "#777e72", (1, 2, 5, 2), (10, 2, 14, 2))
    rectangles(draw, "#3e453f", (6, 2, 6, 8), (1, 8, 6, 8), (9, 2, 9, 8))

    gauge = housing.copy()
    draw = ImageDraw.Draw(gauge)
    draw.polygon(((2, 4), (3, 3), (4, 3), (5, 4), (5, 6), (4, 7), (3, 7), (2, 6)),
                 fill="#343934")
    rectangles(draw, "#c8bea2", (3, 4, 4, 6))
    draw.point((4, 4), fill="#765148")
    draw.point((3, 5), fill="#56584e")

    ways_metal = ("#777e7c", "#6e7775", "#858c86", "#69726f", "#7f8681")
    chuck = cast_iron("lathe_chuck", ways_metal)
    draw = ImageDraw.Draw(chuck)
    rectangles(draw, "#a1a59b", (0, 3, 15, 4), (0, 8, 15, 8))
    rectangles(draw, "#4b5350", (0, 7, 15, 7))
    rectangles(draw, "#434944", (7, 5, 10, 6))

    # Two facets of the spindle are visible as it changes phase.
    spindle = Image.new("RGB", (16, 16), "#595f5d")
    draw = ImageDraw.Draw(spindle)
    rectangles(draw, "#8e9691", (0, 0, 3, 0))
    rectangles(draw, "#484f4c", (1, 0, 1, 1))
    running = spindle.copy()
    draw = ImageDraw.Draw(running)
    rectangles(draw, "#a2aaa2", (0, 1, 3, 1))
    rectangles(draw, "#656e68", (0, 0, 3, 0))
    rectangles(draw, "#bbc0b5", (1, 1, 3, 1))
    return dict(zip(("bed", "ways", "housing", "gauge", "chuck", "spindle", "spindle_active"),
                    (bed, ways, housing, gauge, chuck, spindle, running)))


def press_tiles():
    iron = ("#565451", "#4d4c49", "#5d5a54", "#67635b", "#595951")
    base = cast_iron("press_base", iron)
    draw = ImageDraw.Draw(base)
    draw.rectangle((2, 2, 13, 13), outline="#777168")
    rectangles(draw, "#746f66", (2, 12, 13, 12))
    rectangles(draw, "#393936", (2, 15, 13, 15), (9, 8, 12, 11))
    rivets(draw, ((3, 4), (12, 4), (3, 13), (12, 13)))

    frame = cast_iron("press_frame", iron)
    draw = ImageDraw.Draw(frame)
    rectangles(draw, "#7a756b", (3, 1, 10, 1), (3, 4, 3, 11))
    rectangles(draw, "#3d3c38", (3, 3, 10, 3), (5, 4, 5, 11))
    rivets(draw, ((4, 3), (9, 3)), dark="#423c34", light="#a6a091")

    ram = Image.new("RGB", (16, 16), "#858a86")
    draw = ImageDraw.Draw(ram)
    rectangles(draw, "#c0c0b5", (0, 0, 0, 7))
    rectangles(draw, "#626a66", (2, 0, 2, 7), (0, 3, 2, 3))
    rectangles(draw, "#454c48", (0, 4, 2, 4))

    handle = Image.new("RGB", (16, 16), "#656862")
    draw = ImageDraw.Draw(handle)
    rectangles(draw, "#83857b", (0, 0, 8, 0))
    rectangles(draw, "#937443", (6, 0, 8, 1), (6, 2, 8, 3))
    rectangles(draw, "#ba9957", (6, 0, 8, 0), (6, 2, 8, 2))
    rectangles(draw, "#715731", (8, 1, 8, 1), (8, 3, 8, 3))
    return dict(zip(("base", "frame", "ram", "handle"), (base, frame, ram, handle)))


def face_uv(start, end):
    x0, y0, z0 = start
    x1, y1, z1 = end
    return {
        "north": [16 - x1, 16 - y1, 16 - x0, 16 - y0],
        "south": [x0, 16 - y1, x1, 16 - y0],
        "west": [z0, 16 - y1, z1, 16 - y0],
        "east": [16 - z1, 16 - y1, 16 - z0, 16 - y0],
        "up": [x0, z0, x1, z1],
        "down": [x0, 16 - z1, x1, 16 - z0],
    }


def box(start, end, tile, *, face_tiles=None, uv=None, cull=(), rotation=None):
    faces = {}
    for side, default_uv in face_uv(start, end).items():
        material = (face_tiles or {}).get(side, tile)
        faces[side] = {"uv": (uv or {}).get(side, default_uv), "texture": "#" + material}
        if side in cull:
            faces[side]["cullface"] = side
    part = {"from": start, "to": end, "faces": faces}
    if rotation:
        part["rotation"] = rotation
    return part


def model(name, particle, tiles, elements=None):
    textures = {tile: f"beatjapgun:block/{name}_{tile}" for tile in tiles}
    textures["particle"] = "#" + particle
    result = {"parent": "minecraft:block/block", "textures": textures}
    if elements is not None:
        result["elements"] = elements
    return result


def furnace_model(lit):
    name = "steel_furnace"
    data = model(name, "side", ("side", "top", "front"))
    data["parent"] = "minecraft:block/orientable"
    if lit:
        data["textures"]["front"] = f"beatjapgun:block/{name}_front_on"
    return data


def lathe_model(active):
    parts = [
        box((0, 0, 0), (16, 7, 16), "bed",
            face_tiles={"up": "ways", "down": "ways", "east": "motor_side", "west": "motor_side"},
            cull=("down", "north", "south", "east", "west")),
        box((9, 7, 4), (15, 14, 12), "housing", face_tiles={"north": "gauge"}),
        box((7, 8, 5), (9, 13, 10), "chuck"),
        box((1, 7, 5), (3, 11, 10), "housing"),
        box((3, 9, 7), (7, 11, 9), "spindle",
            uv={side: [0, 0, 4, 2] for side in ("north", "south", "up", "down")}),
    ]
    data = model("machine_lathe", "bed", ("bed", "ways", "housing", "gauge", "chuck", "spindle", "motor_side"), parts)
    if active:
        data["textures"]["spindle"] = "beatjapgun:block/machine_lathe_spindle_active"
    return data


def press_model(pressed):
    parts = [
        box((2, 0, 2), (14, 4, 14), "base", face_tiles={"east": "motor_side", "west": "motor_side"}, cull=("down",)),
        box((10, 4, 7), (13, 12, 12), "frame"),
        box((5, 12, 6), (13, 15, 12), "frame"),
        box((5, 4, 6), (9, 5, 10), "frame", face_tiles={"up": "ram"},
            uv={"up": [0, 0, 3, 4]}),
        box((6, 5 if pressed else 8, 7), (9, 12, 10), "ram",
            uv={side: [0, 0, 3, 7 if pressed else 4] for side in ("north", "south", "west", "east")}),
        box((2, 12, 4), (11, 13.5, 6.5), "handle",
            uv={"north": [9, 0, 0, 2], "south": [0, 0, 9, 2], "up": [0, 2, 9, 4],
                "down": [0, 2, 9, 4], "west": [6, 0, 9, 2], "east": [0, 0, 3, 2]},
            rotation={"origin": [10, 12.75, 5.25], "axis": "z", "angle": 45 if pressed else 22.5}),
    ]
    return model("ammo_press", "frame", ("base", "frame", "ram", "handle", "motor_side"), parts)


def write_models(name, make_model):
    _, _, prop, suffix, _ = MACHINES[name]
    variants = {}
    parts = []
    for powered, variant_suffix in ((False, ""), (True, "_" + suffix)):
        model_id = name + variant_suffix
        save_json(ASSETS / f"models/block/{model_id}.json", make_model(powered))
        for direction, angle in FACING.items():
            value = {"model": f"beatjapgun:block/{model_id}"}
            if angle:
                value["y"] = angle
            flag = str(powered).lower()
            if name == "steel_furnace":
                variants[f"facing={direction},{prop}={flag}"] = value
            else:
                parts.append({"when": {"facing": direction, prop: flag}, "apply": value})
    if parts:
        parts.append({"when": {"damaged": "true"}, "apply": {"model": "beatjapgun:block/damaged_overlay"}})
    save_json(ASSETS / f"blockstates/{name}.json", {"multipart": parts} if parts else {"variants": variants})


def write_block(name, tiles, make_model):
    write_models(name, make_model)
    save_json(ASSETS / f"items/{name}.json",
              {"model": {"type": "minecraft:model", "model": f"beatjapgun:block/{name}"}})
    for tile, image in tiles.items():
        save_png(ASSETS / f"textures/block/{name}_{tile}.png", image)


def inset(draw, area, fill=WELL, shadow=RECESS, highlight="#ffffff"):
    x, y, right, bottom = area
    draw.rectangle(area, fill=shadow)
    draw.rectangle((x + 1, y + 1, right, bottom), fill=highlight)
    draw.rectangle((x + 1, y + 1, right - 1, bottom - 1), fill=fill)


def slot(draw, item_x, item_y, frame=1):
    inset(draw, (item_x - frame, item_y - frame, item_x + 15 + frame, item_y + 15 + frame))


def gui_panel():
    panel = Image.new("RGBA", (176, 166))
    draw = ImageDraw.Draw(panel)
    draw.polygon(((2, 0), (173, 0), (175, 2), (175, 163), (173, 165),
                  (2, 165), (0, 163), (0, 2)), fill="#000000")
    draw.rectangle((1, 1, 174, 164), fill="#555555")
    draw.rectangle((1, 1, 172, 162), fill="#ffffff")
    draw.rectangle((3, 3, 172, 162), fill=BASE)
    draw.point(((1, 1), (174, 1), (1, 164), (174, 164)), fill="#000000")
    for y in (84, 102, 120, 142):
        for x in range(8, 169, 18):
            slot(draw, x, y)
    return panel


def furnace_gui():
    panel = gui_panel()
    draw = ImageDraw.Draw(panel)
    for x, y in ((43, 17), (65, 17), (54, 53)):
        slot(draw, x, y)
    slot(draw, 116, 35, frame=5)
    arrow = ((0, 5), (14, 5), (14, 0), (22, 7), (22, 8), (14, 15), (14, 10), (0, 10))
    idle_arrow = Image.new("RGBA", (24, 16))
    ImageDraw.Draw(idle_arrow).polygon(arrow, fill=WELL)
    progress = idle_arrow.copy()
    draw = ImageDraw.Draw(progress)
    draw.polygon(arrow, fill="#ffffff")
    rectangles(draw, "#686868", (0, 10, 14, 10), (15, 13, 15, 14), (16, 12, 16, 13),
               (17, 11, 17, 12), (18, 10, 18, 11), (19, 9, 19, 10), (20, 8, 20, 9))
    idle_flame = Image.new("RGBA", (14, 14))
    heat = ImageDraw.Draw(idle_flame)
    for x, y in ((1, 2), (5, 0), (9, 3)):
        heat.polygon(((x, 12), (x, y + 5), (x + 1, y + 3), (x + 1, y),
                      (x + 2, y + 2), (x + 2, y + 5), (x + 1, y + 7),
                      (x + 1, 10), (x + 2, 12)), fill=WELL)
    flame = Image.new("RGBA", (14, 14))
    heat = ImageDraw.Draw(flame)
    heat.polygon(((1, 13), (1, 9), (3, 5), (4, 8), (6, 4), (6, 0), (8, 3),
                  (8, 6), (9, 8), (11, 4), (11, 8), (12, 10), (12, 13)), fill="#d84c45")
    heat.polygon(((3, 13), (3, 10), (5, 8), (5, 11), (7, 6), (8, 9),
                  (9, 11), (10, 9), (11, 11), (11, 13)), fill="#ffb600")
    heat.polygon(((5, 13), (6, 11), (7, 9), (9, 13)), fill="#ffff1f")
    panel.alpha_composite(idle_arrow, (79, 34))
    panel.alpha_composite(idle_flame, (55, 36))
    # The filled flame covers the unlit mark while a game-side crop exposes
    # the gray flame above the remaining burn time.
    lit_progress = Image.new("RGBA", flame.size, BASE)
    lit_progress.alpha_composite(flame)
    return panel, {"lit_progress": lit_progress, "burn_progress": progress}


def recipe_button(fill, light, shade):
    image = Image.new("RGBA", (16, 18), fill)
    draw = ImageDraw.Draw(image)
    rectangles(draw, shade, (0, 17, 15, 17), (15, 0, 15, 16))
    rectangles(draw, light, (0, 0, 14, 0), (0, 1, 0, 16))
    return image


def scroll_thumb(enabled):
    image = Image.new("RGBA", (12, 15), "#aaaaaa" if enabled else "#787878")
    draw = ImageDraw.Draw(image)
    rectangles(draw, "#e6e6e6" if enabled else "#9b9b9b", (0, 0, 10, 0), (0, 1, 0, 13))
    rectangles(draw, "#555555", (0, 14, 11, 14), (11, 0, 11, 13))
    return image


def lathe_gui():
    panel = gui_panel()
    draw = ImageDraw.Draw(panel)
    for y in (18, 37, 56):
        slot(draw, 18, y)
    slot(draw, 144, 36, frame=5)
    inset(draw, (43, 16, 108, 71), "#51493a", highlight="#6b614c")
    inset(draw, (110, 16, 123, 71))
    blueprint = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(blueprint)
    draw.polygon(((4, 3), (10, 3), (12, 5), (12, 12), (4, 12)),
                 fill="#747e83", outline="#646c70")
    rectangles(draw, "#969fa1", (6, 6, 10, 6), (6, 8, 9, 8), (6, 10, 8, 10))
    return panel, {
        "recipe": recipe_button("#a09172", "#e0ca9f", "#544c3b"),
        "recipe_highlighted": recipe_button("#bcb193", "#f0dfb5", "#695d45"),
        "recipe_selected": recipe_button("#967952", "#524531", "#e0ca9f"),
        "scroller": scroll_thumb(True), "scroller_disabled": scroll_thumb(False),
        "blueprint_slot": blueprint,
    }


def press_button(fill, light, shade, border="#000000", width=38):
    image = Image.new("RGBA", (width, 16), border)
    draw = ImageDraw.Draw(image)
    rectangles(draw, fill, (1, 1, width - 2, 14))
    rectangles(draw, light, (1, 1, width - 3, 1), (1, 2, 1, 13))
    rectangles(draw, shade, (1, 14, width - 2, 14), (width - 2, 1, width - 2, 13))
    return image


def ammo_gui():
    panel = gui_panel()
    draw = ImageDraw.Draw(panel)
    for x, y in AMMO_GHOSTS.values():
        slot(draw, x, y)
    slot(draw, 145, 25, frame=5)
    sprites = {
        "button": press_button("#707070", "#a9a9a9", "#515151"),
        "button_highlighted": press_button("#898989", "#c6c6c6", "#606060", "#ffffff"),
        "button_selected": press_button("#746446", "#524735", "#b29a67"),
        "button_disabled": press_button("#565656", "#707070", "#424242"),
    }
    caliber_button = press_button("#707070", "#a9a9a9", "#515151", width=CALIBER_WIDTH)
    for point in CALIBER_BUTTONS:
        panel.alpha_composite(caliber_button, point)
    panel.alpha_composite(sprites["button"], PRESS_BUTTON)

    for name in AMMO_GHOSTS:
        sprites[name] = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(sprites["case_slot"])
    draw.polygon(((6, 3), (9, 3), (9, 5), (10, 7), (10, 12), (5, 12), (5, 7), (6, 5)),
                 fill="#79756b", outline="#6a6761")
    draw.line((6, 11, 9, 11), fill="#a09a8b")
    draw = ImageDraw.Draw(sprites["powder_slot"])
    draw.polygon(((3, 10), (4, 8), (6, 8), (7, 5), (9, 5), (9, 7), (11, 8), (12, 11),
                  (11, 12), (4, 12)), fill="#747474", outline="#656565")
    draw.point(((6, 9), (8, 7), (10, 10)), fill="#a0a0a0")
    draw = ImageDraw.Draw(sprites["lead_slot"])
    draw.polygon(((3, 10), (5, 6), (10, 6), (13, 9), (11, 11), (5, 11)),
                 fill="#777b7c", outline="#666b6c")
    draw.line((5, 7, 10, 7), fill="#9da4a4")
    return panel, sprites


def write_gui(name, panel, sprites):
    save_png(ASSETS / f"textures/gui/container/{name}.png", panel)
    for sprite, image in sprites.items():
        path = ASSETS / f"textures/gui/sprites/container/{name}/{sprite}.png"
        save_png(path, image)
        if name == "ammo_press" and sprite.startswith("button"):
            # The 38-wide button sprites also draw the 80-wide ammo class buttons.
            save_json(path.with_name(path.name + ".mcmeta"), {"gui": {"scaling": {
                "type": "nine_slice", "width": image.width, "height": image.height, "border": 2}}})


def resource(path):
    namespace, _, key = path.rpartition(":")
    return namespace or "minecraft", key


def preview_model(read, name):
    namespace, key = resource(name)
    data = json.loads(read(namespace, f"models/{key}.json"))
    if "parent" in data:
        parent = preview_model(read, data["parent"])
        data = {**parent, **data, "textures": {**parent.get("textures", {}), **data.get("textures", {})}}
    return data


def preview_tile(read, model_data, face, uv):
    name = face["texture"]
    while name.startswith("#"):
        name = model_data["textures"][name[1:]]
    namespace, key = resource(name)
    with Image.open(BytesIO(read(namespace, f"textures/{key}.png"))) as image:
        u0, v0, u1, v1 = (round(value * image.width / 16) for value in uv)
        tile = image.crop((min(u0, u1), min(v0, v1), max(u0, u1), max(v0, v1))).convert("RGBA")
    if u0 > u1:
        tile = tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if v0 > v1:
        tile = tile.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    if face.get("rotation"):
        tile = tile.rotate(face["rotation"], expand=True)
    return tile


def render_block(read, renderer, name):
    model_data = preview_model(read, name)
    face_corners = {**renderer["FACE_CORNERS"], "up": (2, 3, 6), "down": (4, 5, 0)}
    light = {"north": .88, "south": .88, "east": .73, "west": .73, "up": 1, "down": .62}
    image = Image.new("RGBA", (224, 216))
    depth = [float("-inf")] * (image.width * image.height)
    scale = 8.2

    def project(point):
        x, y, z = renderer["project"]((point[0] - 8, point[1], point[2] - 8), radians(59), radians(24))
        return 112 + scale * x, 169 + scale * y, z

    ground = ((0, -.025, 0), (16, -.025, 0), (0, -.025, 16))
    ground_face = {"texture": "minecraft:block/stone_bricks"}
    ground_tile = preview_tile(read, {}, ground_face, (0, 0, 16, 16))
    ground_tile = ImageEnhance.Brightness(ground_tile).enhance(.89)
    renderer["rasterize"](image, depth, tuple(map(project, ground)), ground_tile)
    for element in model_data["elements"]:
        corners = renderer["corners"](element)
        defaults = face_uv(element["from"], element["to"])
        for side, face in element["faces"].items():
            coords = tuple(project(corners[index]) for index in face_corners[side])
            (x0, y0, _), (x1, y1, _), (x2, y2, _) = coords
            if (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0) <= 0:
                continue
            tile = preview_tile(read, model_data, face, face.get("uv", defaults[side]))
            tile = ImageEnhance.Brightness(tile).enhance(light[side])
            renderer["rasterize"](image, depth, coords, tile)
    return image.resize((112, 108), Image.Resampling.LANCZOS)


def gui_example(read, name):
    def texture(path):
        namespace, key = resource(path)
        with Image.open(BytesIO(read(namespace, f"textures/{key}.png"))) as image:
            return image.convert("RGBA")

    def sprite(key):
        return texture(f"beatjapgun:gui/sprites/container/{name}/{key}")

    panel = texture(f"beatjapgun:gui/container/{name}")
    draw = ImageDraw.Draw(panel)
    font = ImageFont.load_default(size=9)
    draw.text((8, 4), MACHINES[name][0], font=font, fill="#404040")
    draw.text((8, 71), "Inventory", font=font, fill="#404040")
    if name == "steel_furnace":
        for item, point in (("iron_ingot", (43, 17)), ("coal", (65, 17)), ("charcoal", (54, 53))):
            panel.alpha_composite(texture(f"item/{item}"), point)
        panel.alpha_composite(sprite("lit_progress"), (55, 36))
        panel.alpha_composite(sprite("burn_progress").crop((0, 0, 19, 16)), (79, 34))
    elif name == "machine_lathe":
        panel.alpha_composite(texture("item/iron_ingot"), (18, 18))
        panel.alpha_composite(texture("item/coal"), (18, 37))
        panel.alpha_composite(sprite("blueprint_slot"), (18, 56))
        for i, item in enumerate(("iron_ingot", "iron_nugget", "stick", "copper_ingot", "paper", "brick")):
            x, y = 44 + 16 * (i % 4), 17 + 18 * (i // 4)
            panel.alpha_composite(sprite("recipe_selected" if i == 0 else "recipe"), (x, y))
            panel.alpha_composite(texture(f"item/{item}"), (x, y + 1))
        panel.alpha_composite(sprite("scroller_disabled"), (111, 17))
    else:
        for key, point in AMMO_GHOSTS.items():
            panel.alpha_composite(sprite(key), point)
        panel.alpha_composite(press_button("#746446", "#524735", "#b29a67", width=CALIBER_WIDTH), CALIBER_BUTTONS[0])
        panel.alpha_composite(sprite("button_disabled"), PRESS_BUTTON)
        for (x, y), label in zip(CALIBER_BUTTONS, ("Rifle Round", "Pistol Round")):
            draw.text((x + CALIBER_WIDTH // 2, y + 7), label, font=font, anchor="mm", fill="#ffffff")
        draw.text((PRESS_BUTTON[0] + 19, PRESS_BUTTON[1] + 7), "Press", font=font, anchor="mm", fill="#ffffff")
    return panel.resize((352, 332), Image.Resampling.NEAREST)


def write_preview(client_jar):
    renderer = run_path(str(TOOLS / "preview_models.py"))
    sheet = Image.new("RGBA", (1144, 604), "#eeece5")
    draw = ImageDraw.Draw(sheet)
    headline = ImageFont.load_default(size=28)
    section = ImageFont.load_default(size=17)
    label = ImageFont.load_default(size=12)
    ink, muted = "#292e2c", "#535d5a"
    draw.text((28, 17), "BeatJapGun industrial machines", fill=ink, font=headline)
    draw.text((29, 52), "Minecraft 26.3 client references  /  Orthographic models at the same scale",
              fill=muted, font=label)

    with ZipFile(client_jar) as jar:
        def read(namespace, path):
            if namespace == "minecraft":
                return jar.read(f"assets/minecraft/{path}")
            return (ASSETS / path).read_bytes()

        for i, (name, (title, _, _, suffix, vanilla)) in enumerate(MACHINES.items()):
            x = 28 + i * 368
            draw.text((x, 84), title, fill=ink, font=section)
            draw.rectangle((x, 110, x + 351, 247), fill="#e2e3db")
            specimens = (
                (f"minecraft:block/{vanilla}", vanilla.replace("_", " ").title()),
                (f"beatjapgun:block/{name}", "Idle"),
                (f"beatjapgun:block/{name}_{suffix}", "Working"),
            )
            for col, (model_id, caption) in enumerate(specimens):
                left = x + 4 + col * 116
                sheet.alpha_composite(render_block(read, renderer, model_id), (left, 111))
                draw.text((left + 56, 230), caption, fill=muted, font=label, anchor="mm")
            sheet.alpha_composite(gui_example(read, name), (x, 259))
    save_png(PREVIEW, sheet.convert("RGB"))
    print(PREVIEW.relative_to(WORKTREE))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR,
                        help="Minecraft 26.3 client JAR for the vanilla comparison preview")
    parser.add_argument("--assets-only", action="store_true", help="generate game assets without a client JAR")
    parser.add_argument("--retrofit-only", action="store_true", help="only write lathe and press models and blockstates")
    args = parser.parse_args()
    if args.retrofit_only:
        write_models("machine_lathe", lathe_model)
        write_models("ammo_press", press_model)
        return
    if not args.assets_only and not args.client_jar.is_file():
        parser.error("pass the Minecraft 26.3 --client-jar, or use --assets-only")

    for name, tiles, make_model in (
        ("steel_furnace", furnace_tiles(), furnace_model),
        ("machine_lathe", lathe_tiles(), lathe_model),
        ("ammo_press", press_tiles(), press_model),
    ):
        write_block(name, tiles, make_model)

    for name, make_gui in zip(MACHINES, (furnace_gui, lathe_gui, ammo_gui)):
        write_gui(name, *make_gui())

    translations = {
        locale: {f"block.beatjapgun.{name}": labels[language] for name, labels in MACHINES.items()}
        for locale, language in (("zh_cn", 1), ("en_us", 0))
    }
    translations["zh_cn"]["container.beatjapgun.ammo_press.press"] = "压制"
    translations["en_us"]["container.beatjapgun.ammo_press.press"] = "Press"
    save_json(WORKTREE / "_lang_fragment.json", translations)
    if not args.assets_only:
        write_preview(args.client_jar)


if __name__ == "__main__":
    main()
