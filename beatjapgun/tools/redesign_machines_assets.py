"""Generate the redesigned industrial blocks, retrofit sides and scope tabs with Pillow.

Run with python -I. The four items use their idle block models in the inventory.
The retrofit sides fit the existing base-face UVs: lathe (0, 9, 16, 16),
ammo press (2, 12, 14, 16). The two 8x8 scope tabs share a hinge at (5, 6).
"""

import argparse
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
PREVIEW = WORKTREE / "_preview/art-gr-machines.png"
NAMES = {
    "arc_furnace": ("电弧炉", "Arc Furnace"),
    "plate_press": ("插板压机", "Plate Press"),
    "vehicle_part_press": ("重型零件机", "Heavy Parts Press"),
    "oil_refinery": ("榨油精炼机", "Oil Refinery"),
}
SCOPE_SPRITES = "textures/gui/sprites/hud"
SIDES = ("north", "south", "west", "east")
IRON = ("#484a49", "#5a5b57", "#3c3e3e", "#666761", "#2a2c2c")
STEEL = ("#585f60", "#6a7070", "#4a5052", "#828786", "#343a3a")
CASTING = ("#55534d", "#666259", "#494743", "#7b7568", "#353330")
ENAMEL = ("#555e4e", "#65705b", "#495346", "#77806b", "#343e34")

# Share the existing machine generator's face mapping and resource readers.
INDUSTRY = run_path(str(TOOLS / "industry_machine_assets.py"))
box = INDUSTRY["box"]
face_uv = INDUSTRY["face_uv"]
save_png = INDUSTRY["save_png"]
save_json = INDUSTRY["save_json"]
rects = INDUSTRY["rectangles"]
rivets = INDUSTRY["rivets"]


def metal(seed, colors):
    base, light, dark, _, _ = colors
    image = Image.new("RGB", (16, 16), base)
    draw = ImageDraw.Draw(image)
    rng = Random("beatjapgun:redesign-machines:" + seed)
    for _ in range(8):
        x, y = rng.randrange(1, 12), rng.randrange(1, 15)
        draw.rectangle((x, y, x + rng.randrange(2, 5), min(14, y + rng.randrange(1, 3))),
                       fill=rng.choice((light, dark)))
    return image


def footing(seed, colors, rim):
    image = metal(seed, colors)
    draw = ImageDraw.Draw(image)
    _, light, _, edge, shadow = colors
    rects(draw, edge, (0, rim, 15, rim))
    rects(draw, light, (1, rim + 1, 14, rim + 1))
    rects(draw, shadow, (0, 15, 15, 15))
    rivets(draw, ((2, 14), (13, 14)), dark=shadow, light=edge)
    return image


def dial(draw, x, y, active):
    draw.rectangle((x, y, x + 4, y + 4), fill="#4d3f30")
    rects(draw, "#a1885d", (x + 1, y, x + 3, y), (x, y + 1, x, y + 3))
    draw.rectangle((x + 1, y + 1, x + 3, y + 3), fill="#c3b691")
    end = (x + 3, y + 1) if active else (x + 1, y + 2)
    draw.line(((x + 2, y + 3), end), fill="#595248")


def furnace_tiles():
    casing = metal("furnace casing", IRON)
    draw = ImageDraw.Draw(casing)
    rects(draw, "#62635e", (0, 6, 15, 6), (2, 7, 2, 11), (5, 11, 10, 11))
    rects(draw, "#323534", (0, 12, 15, 12), (13, 7, 13, 11), (5, 10, 10, 10))
    rivets(draw, ((3, 8), (12, 8), (3, 12), (12, 12)))

    front = casing.copy()
    draw = ImageDraw.Draw(front)
    draw.polygon(((3, 12), (3, 9), (5, 7), (10, 7), (12, 9), (12, 12)), fill="#775044")
    rects(draw, "#9b6953", (5, 7, 7, 7), (9, 7, 10, 7), (4, 8, 4, 9), (3, 10, 3, 11))
    rects(draw, "#503831", (8, 7, 8, 7), (11, 8, 11, 9), (12, 10, 12, 12))
    draw.polygon(((5, 11), (5, 9), (6, 8), (9, 8), (10, 9), (10, 11)), fill="#272625")
    rects(draw, "#58534d", (6, 9, 6, 11), (9, 9, 9, 11), (4, 12, 11, 12))
    rects(draw, "#a28e69", (7, 11, 8, 11))

    lid = metal("furnace lid", IRON)
    draw = ImageDraw.Draw(lid)
    draw.rectangle((0, 0, 15, 15), outline="#72736b")
    draw.rectangle((1, 1, 14, 14), outline="#333533")
    rects(draw, "#5f605a", (0, 4, 15, 4), (3, 9, 12, 9), (2, 13, 13, 13))
    rects(draw, "#303231", (0, 5, 15, 5), (4, 10, 11, 11))
    for x in (3, 7, 11):
        draw.rectangle((x - 1, 5, x + 2, 7), fill="#363633")
        draw.line((x - 1, 5, x + 2, 5), fill="#77746b")

    electrode = Image.new("RGB", (16, 16), "#3b3b39")
    draw = ImageDraw.Draw(electrode)
    rects(draw, "#6c6050", (0, 0, 1, 0))
    rects(draw, "#4d4c49", (0, 1, 0, 3))
    rects(draw, "#8b8474", (0, 1, 1, 1))
    rects(draw, "#66594a", (4, 0, 5, 1))
    rects(draw, "#97795b", (4, 0, 4, 0))

    spark = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(spark)
    draw.line(((0, 1), (1, 0), (2, 0), (3, 1)), fill="#fff8e5")
    draw.line(((4, 0), (5, 1), (6, 1), (7, 0)), fill="#fffef8")
    rects(draw, "#fcf3d7", (1, 3, 2, 3), (5, 3, 6, 3))
    return {"foot": footing("furnace foot", IRON, 13), "casing": casing, "front": front,
            "lid": lid, "electrode": electrode, "spark": spark}


def furnace_model(active):
    parts = [
        box((0, 0, 0), (16, 3, 16), "foot", cull=("down",)),
        box((1, 3, 1), (15, 10, 15), "casing", face_tiles={"north": "front"}),
        box((0, 10, 0), (16, 12, 16), "lid"),
    ]
    for x in (3, 7, 11):
        uv = dict.fromkeys(SIDES, [0, 0, 2, 4])
        uv.update(up=[4, 0, 6, 2], down=[4, 0, 6, 2])
        parts.append(box((x, 12, 5), (x + 2, 16, 7), "electrode", uv=uv))
    if active:
        spark = box((4, 12.65, 5.5), (12, 14.15, 6.5), "spark",
                    uv={"north": [0, 0, 8, 2], "south": [8, 0, 0, 2], "up": [0, 3, 8, 4]})
        spark["faces"] = {face: spark["faces"][face] for face in ("north", "south", "up")}
        spark["light_emission"] = 15
        spark["shade"] = False
        parts.append(spark)
    return parts


def plate_tiles():
    frame = metal("plate frame", STEEL)
    draw = ImageDraw.Draw(frame)
    rects(draw, "#787f7d", (1, 1, 14, 1), (1, 4, 1, 11), (12, 4, 12, 11),
          (4, 4, 9, 4), (6, 6, 6, 11))
    rects(draw, "#3c4343", (1, 3, 14, 3), (3, 4, 3, 12), (14, 4, 14, 12),
          (4, 12, 10, 12), (9, 5, 9, 11))
    rects(draw, "#8f7955", (11, 2, 13, 2))
    rivets(draw, ((2, 3), (13, 3), (2, 6), (13, 6), (2, 12), (13, 12)),
           dark="#343938", light="#92948b")

    head = metal("plate head", IRON)
    draw = ImageDraw.Draw(head)
    rects(draw, "#6b706d", (0, 0, 5, 0), (1, 1, 1, 4))
    rects(draw, "#353a39", (0, 5, 5, 5), (5, 1, 5, 4))
    rects(draw, "#8b9089", (0, 6, 5, 6))
    draw.rectangle((8, 1, 12, 5), outline="#6a6e68", fill="#545a56")
    rects(draw, "#3a3d3a", (9, 2, 12, 2), (10, 3, 11, 4))

    tool = Image.new("RGB", (16, 16), "#798381")
    draw = ImageDraw.Draw(tool)
    rects(draw, "#b3b7ab", (0, 0, 0, 6), (4, 0, 11, 0), (4, 2, 11, 2), (4, 4, 10, 4))
    rects(draw, "#555e5d", (2, 0, 2, 6), (4, 1, 11, 1), (4, 3, 11, 3),
          (4, 8, 11, 8))
    rects(draw, "#646c65", (6, 5, 9, 7))
    rects(draw, "#a3946c", (4, 11, 11, 11))
    return {"foot": footing("plate foot", STEEL, 13), "frame": frame, "head": head, "tool": tool}


def plate_model(active):
    head_uv = dict.fromkeys(SIDES, [0, 0, 6, 7])
    head_uv.update(up=[7, 0, 13, 6], down=[7, 0, 13, 6])
    ram_floor = 6 if active else 8
    die_uv = dict.fromkeys(SIDES, [4, 0, 10, 1])
    die_uv.update(up=[4, 4, 10, 10], down=[4, 4, 10, 10])
    parts = [
        box((0, 0, 2), (16, 3, 14), "foot", cull=("down",)),
        box((1, 3, 5), (4, 12, 13), "frame"),
        box((12, 3, 5), (15, 12, 13), "frame"),
        box((1, 12, 5), (15, 15, 13), "frame"),
        box((5, 9, 3), (11, 16, 9), "head", uv=head_uv),
        box((7, ram_floor, 5), (9, 9, 7), "tool",
            uv=dict.fromkeys(SIDES, [0, 0, 2, 9 - ram_floor])),
        box((5, ram_floor - 1, 3), (11, ram_floor, 9), "tool", uv=die_uv),
        box((4, 3, 2), (12, 4, 10), "tool",
            uv={**dict.fromkeys(SIDES, [4, 1, 12, 2]), "up": [4, 2, 12, 10]}),
    ]
    if active:
        parts.append(box((5, 4, 4), (11, 5, 8), "tool",
                         uv={**dict.fromkeys(SIDES, [4, 11, 10, 12]), "up": [4, 10, 10, 14]}))
    return parts


def flywheel(active):
    image = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(image)
    draw.polygon(((3, 0), (6, 0), (9, 3), (9, 6), (6, 9),
                  (3, 9), (0, 6), (0, 3)), fill="#2f302e")
    draw.polygon(((3, 1), (6, 1), (8, 3), (8, 6), (6, 8),
                  (3, 8), (1, 6), (1, 3)), fill="#80796c")
    draw.line(((1, 3), (3, 1), (6, 1), (8, 3)), fill="#a09987")
    draw.line(((1, 6), (3, 8), (6, 8), (8, 6)), fill="#5d594f")
    draw.polygon(((3, 2), (6, 2), (7, 3), (7, 6), (6, 7),
                  (3, 7), (2, 6), (2, 3)), fill="#403e39")
    if active:
        draw.line(((2, 2), (7, 7)), fill="#6d6a60")
        draw.line(((2, 7), (7, 2)), fill="#878275")
    else:
        rects(draw, "#777166", (4, 2, 5, 7), (2, 4, 7, 5))
    rects(draw, "#a6885c", (4, 4, 5, 5))
    rects(draw, "#d0ae72", (4, 4, 5, 4))

    # The edge UVs crop the tread into the same silhouette as the wheel face.
    rects(draw, "#44423e", (11, 3, 12, 6))
    rects(draw, "#696458", (11, 3, 11, 6))
    return image


def heavy_tiles():
    housing = metal("heavy casting", CASTING)
    draw = ImageDraw.Draw(housing)
    rects(draw, "#777267", (0, 3, 15, 3), (0, 5, 15, 5), (2, 6, 2, 10), (4, 10, 11, 10))
    rects(draw, "#3a3935", (0, 4, 15, 4), (0, 11, 15, 11), (12, 6, 12, 10))
    rivets(draw, ((3, 7), (13, 7), (3, 10), (13, 10)), dark="#34312e", light="#8e8272")

    front = housing.copy()
    draw = ImageDraw.Draw(front)
    rects(draw, "#312f2b", (5, 6, 13, 10))
    rects(draw, "#8b8171", (5, 6, 13, 6), (5, 10, 13, 10))
    rects(draw, "#ac9771", (8, 4, 11, 4))
    rects(draw, "#6a6e66", (6, 7, 12, 7))
    running = front.copy()
    draw = ImageDraw.Draw(running)
    rects(draw, "#312f2b", (6, 7, 12, 7))
    rects(draw, "#8b9188", (6, 8, 12, 9))

    belt = Image.new("RGB", (16, 16), "#48443d")
    draw = ImageDraw.Draw(belt)
    rects(draw, "#292a28", (0, 0, 1, 7), (5, 0, 6, 7), (1, 7, 5, 8))
    rects(draw, "#777064", (1, 0, 1, 5), (5, 1, 5, 5))
    rects(draw, "#786b53", (2, 5, 4, 7))
    rects(draw, "#ad9368", (3, 6, 3, 6))
    return {"foot": footing("heavy foot", CASTING, 12), "housing": housing, "front": front,
            "front_active": running, "belt": belt, "wheel": flywheel(False), "wheel_active": flywheel(True)}


def heavy_model(active):
    return [
        box((0, 0, 1), (16, 4, 16), "foot", cull=("down",)),
        box((0, 4, 3), (13, 11, 15), "housing",
            face_tiles={"north": "front_active" if active else "front"}),
        box((0, 11, 2), (13, 13, 16), "housing",
            face_tiles={"north": "front_active" if active else "front"}),
        box((13, 4, 5), (15, 13, 12), "belt",
            uv={"east": [0, 0, 7, 9], "west": [0, 0, 7, 9],
                "north": [0, 0, 2, 9], "south": [5, 0, 7, 9]}),
        box((15, 7, 4), (16, 16, 13), "wheel_active" if active else "wheel",
            uv={"east": [0, 0, 10, 10], "west": [10, 0, 0, 10],
                "north": [11, 0, 13, 10], "south": [11, 0, 13, 10],
                "up": [11, 0, 13, 10], "down": [11, 0, 13, 10]}),
    ]


def refinery_tiles():
    shell = metal("tank enamel", ENAMEL)
    draw = ImageDraw.Draw(shell)
    rects(draw, "#383f36", (2, 3, 2, 12), (11, 3, 11, 12), (2, 11, 13, 11), (2, 12, 13, 12))
    rects(draw, "#788171", (3, 3, 12, 3), (3, 4, 3, 10), (12, 4, 12, 10), (2, 11, 13, 11))
    rects(draw, "#858175", (3, 6, 3, 6), (8, 11, 9, 11), (12, 9, 12, 9))
    rivets(draw, ((4, 5), (11, 5), (4, 12), (11, 12)), dark="#3a4438", light="#949685")

    lid = metal("tank lid", ENAMEL)
    draw = ImageDraw.Draw(lid)
    draw.rectangle((1, 2, 12, 13), outline="#737967")
    draw.rectangle((2, 3, 11, 12), outline="#424b40")
    draw.rectangle((5, 5, 9, 9), fill="#444b40")
    rects(draw, "#7f826f", (5, 5, 9, 5), (5, 6, 5, 9))
    rects(draw, "#323a32", (6, 8, 9, 9))
    rects(draw, "#a18758", (6, 6, 8, 6))

    copper = Image.new("RGB", (16, 16), "#76523e")
    draw = ImageDraw.Draw(copper)
    rects(draw, "#a17353", (0, 0, 0, 8), (4, 0, 8, 0), (4, 4, 7, 4))
    rects(draw, "#bb926c", (0, 5, 1, 5), (0, 8, 1, 8), (4, 0, 4, 1), (8, 0, 8, 1),
          (5, 4, 6, 4))
    rects(draw, "#5c4334", (4, 1, 8, 1), (4, 5, 7, 5), (0, 6, 1, 6))

    tiles = {"foot": footing("refinery foot", CASTING, 13), "shell": shell, "lid": lid, "copper": copper}
    for active, suffix in ((False, ""), (True, "_active")):
        front = shell.copy()
        dial(ImageDraw.Draw(front), 6, 5, active)
        window = shell.copy()
        draw = ImageDraw.Draw(window)
        draw.rectangle((8, 4, 11, 10), fill="#3c4239")
        rects(draw, "#9e8b63", (8, 4, 11, 4), (8, 10, 11, 10), (8, 5, 8, 9))
        rects(draw, "#3f5049", (9, 5, 10, 9))
        level = 6 if active else 8
        rects(draw, "#8b6a3e", (9, level, 10, 9))
        rects(draw, "#c4a468", (9, level, 10, level))
        rects(draw, "#9daaa0", (9, 5, 9, level - 1))
        tiles["front" + suffix] = front
        tiles["window" + suffix] = window
    return tiles


def refinery_model(active):
    suffix = "_active" if active else ""
    return [
        box((1, 0, 1), (15, 3, 15), "foot", cull=("down",)),
        box((2, 3, 3), (12, 13, 13), "shell",
            face_tiles={"north": "front" + suffix, "east": "window" + suffix}),
        box((1, 13, 2), (13, 15, 14), "lid"),
        box((13, 5, 10), (15, 10, 12), "copper", uv=dict.fromkeys(SIDES, [0, 4, 2, 9])),
        box((12, 10, 10), (15, 12, 12), "copper",
            uv={"north": [4, 0, 9, 2], "south": [4, 0, 9, 2], "up": [4, 0, 9, 2],
                "east": [0, 5, 2, 7]}),
        box((12, 3, 9), (16, 5, 13), "copper",
            uv={**dict.fromkeys(SIDES, [4, 4, 8, 6]), "up": [4, 4, 8, 8]}),
    ]


def retrofit_tiles():
    block_textures = ASSETS / "textures/block"
    with Image.open(block_textures / "machine_lathe_bed.png") as source:
        lathe = source.convert("RGB")
    with Image.open(block_textures / "ammo_press_base.png") as source:
        press = source.convert("RGB")
    draw = ImageDraw.Draw(lathe)
    rects(draw, "#383d39", (4, 10, 10, 13), (3, 11, 4, 12), (4, 14, 12, 14))
    rects(draw, "#797f74", (5, 10, 9, 10), (5, 11, 5, 12), (7, 11, 7, 12), (9, 11, 9, 12))
    rects(draw, "#69503d", (10, 11, 12, 13))
    rects(draw, "#be8c62", (11, 11, 12, 11), (12, 13, 12, 13))
    draw = ImageDraw.Draw(press)
    rects(draw, "#343331", (4, 12, 10, 14), (5, 15, 10, 15), (10, 13, 12, 14))
    rects(draw, "#878176", (5, 12, 9, 12), (5, 13, 5, 13), (7, 13, 7, 13), (9, 13, 9, 13))
    rects(draw, "#8e6449", (10, 13, 12, 13))
    rects(draw, "#c89060", (10, 13, 10, 13), (12, 13, 12, 13))
    return lathe, press


def damage_tile():
    image = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(image)
    draw.polygon(((3, 12), (4, 10), (6, 10), (6, 9), (10, 9), (10, 10), (12, 10),
                  (12, 12), (13, 12), (13, 14), (11, 14), (11, 15), (5, 15), (5, 14), (3, 14)),
                 fill=(55, 53, 50, 91))
    draw.polygon(((5, 12), (7, 10), (9, 10), (11, 12), (10, 14), (6, 14)),
                 fill=(48, 46, 44, 139))
    for crack in (
        ((7, 13), (7, 11), (5, 10), (4, 8)),
        ((7, 13), (9, 12), (10, 10), (12, 9)),
        ((7, 13), (5, 12), (2, 13), (1, 12)),
        ((7, 13), (9, 14), (12, 14), (13, 15)),
    ):
        draw.line(crack, fill=(19, 19, 18, 217))
    return image


def scope_tab(active):
    image = Image.new("RGBA", (8, 8))
    draw = ImageDraw.Draw(image)
    rects(draw, "#2e2821", (3, 5, 7, 7), (2, 6, 7, 6))
    rects(draw, "#66533b", (3, 6, 7, 6))
    if active:
        rects(draw, "#413322", (3, 0, 5, 5), (4, 1, 6, 5))
        rects(draw, "#c39e53", (4, 1, 5, 5))
        rects(draw, "#e5c37a", (4, 1, 4, 4))
        rects(draw, "#977343", (5, 2, 5, 5))
    else:
        rects(draw, "#493326", (0, 4, 5, 5))
        rects(draw, "#986b4c", (1, 4, 4, 4))
        rects(draw, "#735139", (1, 5, 4, 5))
    rects(draw, "#a58654" if active else "#8a6448", (5, 6, 5, 6))
    return image


def write_machine(name, tiles, make_parts, *, cutout=False):
    multipart = []
    for active in (False, True):
        model_id = name + ("_active" if active else "")
        parts = make_parts(active)
        used_tiles = sorted({face["texture"][1:] for part in parts for face in part["faces"].values()})
        textures = {tile: f"beatjapgun:block/{name}_{tile}" for tile in used_tiles}
        textures["particle"] = "#foot"
        model = {"parent": "minecraft:block/block", "textures": textures, "elements": parts}
        if cutout or (name == "arc_furnace" and active):
            model["render_type"] = "minecraft:cutout"
        save_json(ASSETS / f"models/block/{model_id}.json", model)
        for facing, angle in INDUSTRY["FACING"].items():
            apply = {"model": f"beatjapgun:block/{model_id}"}
            if angle:
                apply["y"] = angle
            multipart.append({"when": {"facing": facing, "active": str(active).lower()}, "apply": apply})
    multipart.append({"when": {"damaged": "true"}, "apply": {"model": "beatjapgun:block/damaged_overlay"}})
    save_json(ASSETS / f"blockstates/{name}.json", {"multipart": multipart})
    save_json(ASSETS / f"items/{name}.json",
              {"model": {"type": "minecraft:model", "model": f"beatjapgun:block/{name}"}})
    for tile, image in tiles.items():
        save_png(ASSETS / f"textures/block/{name}_{tile}.png", image)


def write_additions():
    for name, image in zip(("machine_lathe", "ammo_press"), retrofit_tiles()):
        save_png(ASSETS / f"textures/block/{name}_motor_side.png", image)
    save_png(ASSETS / "textures/block/damaged_overlay.png", damage_tile())
    # The prescribed full-block shell can overhang recessed bodies. Keep soot
    # low on the side walls and sample a clear pixel on the horizontal faces.
    shell_uv = {**dict.fromkeys(SIDES, [0, 0, 16, 16]), "up": [0, 0, 1, 1], "down": [0, 0, 1, 1]}
    shell = box((-0.01, -0.01, -0.01), (16.01, 16.01, 16.01), "damage", uv=shell_uv)
    save_json(ASSETS / "models/block/damaged_overlay.json", {
        "ambientocclusion": False,
        "render_type": "minecraft:translucent",
        "textures": {"damage": "beatjapgun:block/damaged_overlay", "particle": "#damage"},
        "elements": [shell],
    })
    for suffix, active in (("on", True), ("off", False)):
        save_png(ASSETS / f"{SCOPE_SPRITES}/scope_tab_{suffix}.png", scope_tab(active))
    save_json(WORKTREE / "_lang_fragment.json", {
        locale: {f"block.beatjapgun.{name}": labels[index] for name, labels in NAMES.items()}
        for index, locale in enumerate(("zh_cn", "en_us"))
    })


def render_preview(read, renderer, name, size, scale, *, view=(54, 24), damaged=False):
    canvas = Image.new("RGBA", size)
    depth = [float("-inf")] * (size[0] * size[1])
    yaw, pitch = map(radians, view)
    face_corners = {**renderer["FACE_CORNERS"], "up": (2, 3, 6), "down": (4, 5, 0)}
    light = {"north": .89, "south": .89, "east": .77, "west": .77, "up": 1, "down": .64}

    def draw_model(model_id, target):
        data = INDUSTRY["preview_model"](read, model_id)
        for part in data["elements"]:
            points = []
            for x, y, z in renderer["corners"](part):
                px, py, pz = renderer["project"]((x - 8, y - 8, z - 8), yaw, pitch)
                points.append((size[0] / 2 + scale * px, size[1] / 2 + scale * py, pz))
            defaults = face_uv(part["from"], part["to"])
            for side, face in part["faces"].items():
                coords = tuple(points[index] for index in face_corners[side])
                (x0, y0, _), (x1, y1, _), (x2, y2, _) = coords
                if (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0) <= 0:
                    continue
                tile = INDUSTRY["preview_tile"](read, data, face, face.get("uv", defaults[side]))
                if part.get("shade", True):
                    tile = ImageEnhance.Brightness(tile).enhance(light[side])
                renderer["rasterize"](target, depth, coords, tile)

    draw_model(name, canvas)
    if damaged:
        overlay = Image.new("RGBA", size)
        draw_model("beatjapgun:block/damaged_overlay", overlay)
        canvas.alpha_composite(overlay)
    return canvas


def write_preview(client_jar):
    renderer = run_path(str(TOOLS / "preview_models.py"))
    sheet = Image.new("RGBA", (1136, 1040), "#efece3")
    draw = ImageDraw.Draw(sheet)
    dark, muted, line, card = "#282e29", "#505951", "#c5c8bb", "#e2e4da"
    title, heading, label = (ImageFont.load_default(size=size) for size in (35, 17, 13))

    def caption(x, y, text):
        draw.text((x, y), text, font=label, fill=muted, anchor="mm")

    with ZipFile(client_jar) as jar:
        def read(namespace, path):
            if namespace == "minecraft":
                return jar.read(f"assets/minecraft/{path}")
            return (ASSETS / path).read_bytes()

        def specimen(name, center, size, scale, *, view=(54, 24), damaged=False):
            image = render_preview(read, renderer, name, size, scale, view=view, damaged=damaged)
            sheet.alpha_composite(image, (center[0] - size[0] // 2, center[1] - size[1] // 2))

        draw.text((28, 19), "BeatJapGun industrial machines", font=title, fill=dark)
        draw.text((30, 67), "Minecraft 26.3  /  Four one-block machines and workshop details",
                  font=label, fill=muted)
        for center, text in ((232, "Inventory · 16 px"), (410, "Idle"), (600, "Working"),
                             (811, "Side · Idle"), (1004, "Side · Working")):
            caption(center, 104, text)
        for i, (name, (_, english)) in enumerate(NAMES.items()):
            y = 119 + 133 * i
            draw.rectangle((28, y, 1107, y + 124), fill=card)
            draw.line((28, y, 1107, y), fill=line)
            draw.text((42, y + 40), english, font=heading, fill=dark)
            draw.text((42, y + 65), name, font=label, fill=muted)
            model_id = f"beatjapgun:block/{name}"
            icon = render_preview(read, renderer, model_id, (80, 80), 3.125, view=(45, 30))
            icon = icon.resize((16, 16), Image.Resampling.BOX)
            sheet.alpha_composite(icon.resize((80, 80), Image.Resampling.NEAREST), (192, y + 22))
            for model, main_x, side_x in ((model_id, 410, 811), (model_id + "_active", 600, 1004)):
                specimen(model, (main_x, y + 63), (164, 122), 5.6)
                specimen(model, (side_x, y + 63), (125, 110), 5, view=(0, 0))

        draw.text((30, 656), "Damage and vanilla comparison", font=heading, fill=dark)
        comparison = (
            ("beatjapgun:block/arc_furnace", "Damaged arc furnace", True),
            ("beatjapgun:block/vehicle_part_press", "Damaged heavy press", True),
            ("minecraft:block/blast_furnace", "Blast furnace", False),
            ("minecraft:block/furnace", "Furnace", False),
            ("minecraft:block/anvil", "Anvil", False),
        )
        for i, (model, name, damaged) in enumerate(comparison):
            x = 30 + 219 * i
            draw.rectangle((x, 685, x + 200, 824), fill=card)
            specimen(model, (x + 100, 742), (150, 112), 5.25, damaged=damaged)
            caption(x + 100, 806, name)

    draw.text((30, 845), "Motor side textures and scope tabs", font=heading, fill=dark)
    examples = (
        ("textures/block/machine_lathe_motor_side.png", "Lathe motor"),
        ("textures/block/ammo_press_motor_side.png", "Ammo press motor"),
        (f"{SCOPE_SPRITES}/scope_tab_on.png", "Tab upright"),
        (f"{SCOPE_SPRITES}/scope_tab_off.png", "Tab folded"),
    )
    for i, (path, name) in enumerate(examples):
        x = 30 + 275 * i
        draw.rectangle((x, 877, x + 250, 1011), fill=card)
        with Image.open(ASSETS / path) as source:
            sprite = source.convert("RGBA").resize((80, 80), Image.Resampling.NEAREST)
        matte = "#343531" if i >= 2 else "#73756b"
        draw.rectangle((x + 85, 888, x + 164, 967), fill=matte)
        sheet.alpha_composite(sprite, (x + 85, 888))
        caption(x + 125, 989, name)
    save_png(PREVIEW, sheet.convert("RGB"))
    print(PREVIEW.relative_to(WORKTREE))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR,
                        help="Minecraft 26.3 client JAR for the comparison preview")
    parser.add_argument("--assets-only", action="store_true", help="skip the comparison preview")
    args = parser.parse_args()
    if not args.assets_only and not args.client_jar.is_file():
        parser.error("pass the Minecraft 26.3 --client-jar, or use --assets-only")

    write_machine("arc_furnace", furnace_tiles(), furnace_model)
    write_machine("plate_press", plate_tiles(), plate_model)
    write_machine("vehicle_part_press", heavy_tiles(), heavy_model, cutout=True)
    write_machine("oil_refinery", refinery_tiles(), refinery_model)
    write_additions()
    if not args.assets_only:
        write_preview(args.client_jar)


if __name__ == "__main__":
    main()
