"""Generate processor GUIs and the historical comparison sheet. Run with python -I and Pillow.

GUI textures are 256×256, with a 176×166 panel at (0,0). Coordinates are
relative to the panel. Slot coordinates refer to the top-left of a 16×16
item. Other coordinates refer to the top-left of the sprite or text area.

fuel_generator: fuel slot (55,51), empty bucket result (92,51) for diesel.
  lit_progress (56,33), 14×14. energy_fill (153,23), 8×40.
  Steam only: water_track (135,22), 13×42, and water_fill (139,23), 8×40.
  Diesel only: empty_bucket_slot (89,48), 22×22. Draw this frame before items.
ambient_generator: energy_fill (43,23), 8×40. Efficiency text area (65,25),
  87×36, centered on (108,43).
arc_furnace: inputs (37,35), (57,35); result (111,35).
plate_press: inputs (37,24), (57,24), (37,46), (57,46); result (111,35).
vehicle_part_press: inputs (17,35), (37,35), (57,35); result (111,35).
oil_refinery: ingredients (28,24), (48,24); water bucket (38,47);
  result (111,35). oil_fill (139,23), 8×40. Draw water_bucket_slot at
  (38,47), 16×16, when that slot is empty.
  All four processors use burn_progress (80,35), 24×16, and
  energy_fill (153,23), 8×40.
battery_box: energy_fill (37,21), 18×44. Charge text area (65,25), 87×36,
  centered on (108,43).

Fill burn_progress from the left. Fill lit_progress and all vertical gauges
from the bottom, cropping the source and destination by the same amount.
Draw the optional fuel-generator overlays only for the named variants.
All GUIs use inventory (8,84), 18 px pitch, and hotbar (8,142). The game
draws titles, text and items. Sprites are in textures/gui/sprites/container/<id>/.
"""

import argparse
from io import BytesIO
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont


TOOLS = Path(__file__).resolve().parent
WORKTREE = TOOLS.parents[1]
ASSETS = TOOLS.parent / "src/main/resources/assets/beatjapgun"
CLIENT_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
PREVIEW = WORKTREE / "_preview/art-gr-ui-ammo.png"

INDUSTRY = run_path(str(TOOLS / "industry_machine_assets.py"))
gui_panel = INDUSTRY["gui_panel"]
inset = INDUSTRY["inset"]
slot = INDUSTRY["slot"]
save_png = INDUSTRY["save_png"]

FUEL_SLOT = (55, 51)
FLAME = (56, 33, 14, 14)
DIESEL_OUTPUT = (89, 48)
POWER = (153, 23, 8, 40)
LIQUID = (139, 23, 8, 40)
AMBIENT_POWER = (43, 23, 8, 40)
BATTERY_POWER = (37, 21, 18, 44)
READOUT = (65, 25, 87, 36)
RESULT_SLOT = (111, 35)
ARROW = (80, 35, 24, 16)
WATER_SLOT = (38, 47)
PROCESS_INPUTS = {
    "arc_furnace": ((37, 35), (57, 35)),
    "plate_press": ((37, 24), (57, 24), (37, 46), (57, 46)),
    "vehicle_part_press": ((17, 35), (37, 35), (57, 35)),
    "oil_refinery": ((28, 24), (48, 24), WATER_SLOT),
}

# Discrete enamel tones from top to bottom, each with a lit and shaded edge.
ENERGY = (
    ("#a48744", "#b9a05d", "#796333"),
    ("#a0623d", "#b77c51", "#784633"),
    ("#823e35", "#a05344", "#60312c"),
)
WATER = (("#456b77", "#618895", "#35515c"),)
OIL = (("#775a38", "#9a794a", "#56432d"),)


def gauge_track(width, height):
    # Four pixels at left for the ticks. One pixel around the well for its bevel.
    track = Image.new("RGBA", (width + 5, height + 2))
    draw = ImageDraw.Draw(track)
    inset(draw, (3, 0, width + 4, height + 1), fill="#565656")
    for offset in (0, height // 4, height // 2, 3 * height // 4, height):
        y = min(offset + 1, height)
        draw.line((0, y, 2, y), fill="#777777")
    return track


def gauge_fill(width, height, bands):
    image = Image.new("RGBA", (width, height))
    draw = ImageDraw.Draw(image)
    for i, (base, light, shade) in enumerate(bands):
        top = i * height // len(bands)
        bottom = (i + 1) * height // len(bands) - 1
        draw.rectangle((0, top, width - 1, bottom), fill=base)
        draw.line((0, top, 0, bottom), fill=light)
        draw.line((width - 1, top, width - 1, bottom), fill=shade)
    return image


def add_gauge(panel, bounds, bands):
    x, y, width, height = bounds
    panel.alpha_composite(gauge_track(width, height), (x - 4, y - 1))
    return gauge_fill(width, height, bands)


def readout_panel(bounds):
    panel = gui_panel()
    fill = add_gauge(panel, bounds, ENERGY)
    x, y, w, h = READOUT
    inset(ImageDraw.Draw(panel), (x - 1, y - 1, x + w, y + h),
          fill="#b9b9b9", shadow="#949494", highlight="#e1e1e1")
    return panel, {"energy_fill": fill}


def water_bucket_ghost():
    image = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(image)
    draw.polygon(((3, 5), (5, 4), (10, 4), (12, 5), (10, 12), (5, 12)),
                 fill="#787f80", outline="#666e70")
    draw.rectangle((5, 5, 10, 6), fill="#71888e")
    draw.line((5, 7, 6, 10), fill="#939b9c")
    return image


def machine_guis():
    # Match the existing machines' hand-drawn idle and lit indicators.
    furnace, indicators = INDUSTRY["furnace_gui"]()
    idle_flame = furnace.crop((55, 36, 69, 50))
    idle_arrow = furnace.crop((79, 34, 103, 50))

    panel = gui_panel()
    slot(ImageDraw.Draw(panel), *FUEL_SLOT)
    panel.alpha_composite(idle_flame, FLAME[:2])
    bucket_slot = Image.new("RGBA", (22, 22))
    slot(ImageDraw.Draw(bucket_slot), 3, 3, frame=3)
    yield "fuel_generator", panel, {
        "lit_progress": indicators["lit_progress"],
        "energy_fill": add_gauge(panel, POWER, ENERGY),
        "water_track": gauge_track(*LIQUID[2:]),
        "water_fill": gauge_fill(*LIQUID[2:], WATER),
        "empty_bucket_slot": bucket_slot,
    }

    yield "ambient_generator", *readout_panel(AMBIENT_POWER)

    for name, inputs in PROCESS_INPUTS.items():
        panel = gui_panel()
        draw = ImageDraw.Draw(panel)
        for position in inputs:
            slot(draw, *position)
        slot(draw, *RESULT_SLOT, frame=5)
        panel.alpha_composite(idle_arrow, ARROW[:2])
        sprites = {
            "burn_progress": indicators["burn_progress"],
            "energy_fill": add_gauge(panel, POWER, ENERGY),
        }
        if name == "oil_refinery":
            sprites["oil_fill"] = add_gauge(panel, LIQUID, OIL)
            sprites["water_bucket_slot"] = water_bucket_ghost()
        yield name, panel, sprites

    yield "battery_box", *readout_panel(BATTERY_POWER)


def write_gui(name, panel, sprites):
    root = ASSETS / "textures/gui"
    texture = Image.new("RGBA", (256, 256))
    texture.paste(panel, (0, 0))
    save_png(root / f"container/{name}.png", texture)
    for key, sprite in sprites.items():
        save_png(root / f"sprites/container/{name}/{key}.png", sprite)


def vanilla_texture(jar, path):
    with Image.open(BytesIO(jar.read(f"assets/minecraft/textures/{path}.png"))) as image:
        return image.convert("RGBA")


def item_texture(jar, item):
    if item.startswith("beatjapgun:"):
        with Image.open(ASSETS / f"textures/item/{item.split(':', 1)[1]}.png") as image:
            return image.convert("RGBA")
    return vanilla_texture(jar, f"item/{item}")


def show_fill(panel, sprite, position, fraction, *, from_left=False):
    x, y = position[:2]
    w, h = sprite.size
    if from_left:
        panel.alpha_composite(sprite.crop((0, 0, round(w * fraction), h)), (x, y))
    else:
        top = h - round(h * fraction)
        panel.alpha_composite(sprite.crop((0, top, w, h)), (x, y + top))


def label_panel(panel, title, readout=()):
    draw = ImageDraw.Draw(panel)
    font = ImageFont.load_default(size=9)
    draw.text((8, 5), title, font=font, fill="#404040")
    draw.text((8, 72), "Inventory", font=font, fill="#404040")
    x, y, w, _ = READOUT
    for i, line in enumerate(readout):
        draw.text((x + w // 2, y + 12 + 11 * i), line, font=font,
                  fill="#404040", anchor="mm")


def preview_fuel(jar, gui, title, fuel, variant, energy):
    background, sprites = gui
    panel = background.copy()
    if variant == "steam":
        x, y = LIQUID[:2]
        panel.alpha_composite(sprites["water_track"], (x - 4, y - 1))
        show_fill(panel, sprites["water_fill"], LIQUID, 0.7)
    if variant == "diesel":
        panel.alpha_composite(sprites["empty_bucket_slot"], DIESEL_OUTPUT)
        x, y = DIESEL_OUTPUT
        panel.alpha_composite(item_texture(jar, "bucket"), (x + 3, y + 3))
    panel.alpha_composite(item_texture(jar, fuel), FUEL_SLOT)
    show_fill(panel, sprites["lit_progress"], FLAME, 0.8)
    show_fill(panel, sprites["energy_fill"], POWER, energy)
    label_panel(panel, title)
    return panel


def preview_processor(jar, gui, name, title, items, energy):
    background, sprites = gui
    panel = background.copy()
    for item, position in zip(items, PROCESS_INPUTS[name]):
        panel.alpha_composite(item_texture(jar, item), position)
    if name == "oil_refinery":
        show_fill(panel, sprites["oil_fill"], LIQUID, 0.65)
    if name == "arc_furnace":
        panel.alpha_composite(item_texture(jar, "beatjapgun:steel_ingot"), RESULT_SLOT)
    show_fill(panel, sprites["burn_progress"], ARROW, 0.65, from_left=True)
    show_fill(panel, sprites["energy_fill"], POWER, energy)
    label_panel(panel, title)
    return panel


def preview_meter(gui, title, bounds, level, readout):
    background, sprites = gui
    panel = background.copy()
    show_fill(panel, sprites["energy_fill"], bounds, level)
    label_panel(panel, title, readout)
    return panel


def preview_vanilla(jar):
    panel = vanilla_texture(jar, "gui/container/furnace").crop((0, 0, 176, 166))
    panel.alpha_composite(item_texture(jar, "raw_iron"), (56, 17))
    panel.alpha_composite(item_texture(jar, "coal"), (56, 53))
    panel.alpha_composite(item_texture(jar, "iron_ingot"), (116, 35))
    sprites = "gui/sprites/container/furnace"
    show_fill(panel, vanilla_texture(jar, f"{sprites}/lit_progress"), (56, 36), 0.8)
    show_fill(panel, vanilla_texture(jar, f"{sprites}/burn_progress"), (79, 34), 0.65,
              from_left=True)
    label_panel(panel, "Furnace")
    return panel


def write_preview(client_jar, guis):
    sheet = Image.new("RGBA", (816, 680), "#e9e7e0")
    draw = ImageDraw.Draw(sheet)
    ink, muted = "#292e2c", "#4d5753"
    heading = ImageFont.load_default(size=21)
    caption = ImageFont.load_default(size=13)
    draw.text((22, 13), "Ammunition", fill=ink, font=heading)
    draw.text((22, 167), "Machine interfaces", fill=ink, font=heading)

    with ZipFile(client_jar) as jar:
        for i, (item, title) in enumerate((
            ("beatjapgun:rifle_ammo", "Rifle ammunition"),
            ("beatjapgun:pistol_ammo", "Pistol ammunition"),
            ("arrow", "Arrow · Minecraft"),
            ("firework_rocket", "Firework rocket · Minecraft"),
        )):
            x = 22 + i * 198
            draw.rectangle((x, 44, x + 175, 132), fill="#c6c6c6")
            texture = item_texture(jar, item)
            enlarged = texture.resize((80, 80), Image.Resampling.NEAREST)
            sheet.alpha_composite(enlarged, (x + 40, 48))
            slot(draw, x + 141, 81)
            sheet.alpha_composite(texture, (x + 141, 81))
            draw.text((x + 88, 145), title, fill=muted, font=caption, anchor="mm")

        fuel = guis["fuel_generator"]
        panels = (
            (preview_fuel(jar, fuel, "Steam Boiler", "coal", "steam", 0.85),
             "Fuel generator"),
            (preview_meter(guis["ambient_generator"], "Wind Turbine", AMBIENT_POWER,
                           0.42, ("Efficiency  72%", "+25 FE/t")), "Ambient generator"),
            (preview_processor(jar, guis["arc_furnace"], "arc_furnace", "Arc Furnace",
                               ("raw_iron", "coal"), 0.58), "Arc furnace"),
            (preview_processor(jar, guis["plate_press"], "plate_press", "Plate Press",
                               ("beatjapgun:steel_ingot", "coal", "leather"), 0.77),
             "Plate press"),
            (preview_processor(jar, guis["vehicle_part_press"], "vehicle_part_press",
                               "Heavy Parts Press", ("beatjapgun:steel_ingot", "copper_ingot",
                                                     "redstone"), 0.3), "Heavy parts press"),
            (preview_processor(jar, guis["oil_refinery"], "oil_refinery", "Oil Refinery",
                               ("wheat_seeds", "beetroot_seeds", "water_bucket"), 0.86),
             "Oil refinery"),
            (preview_meter(guis["battery_box"], "Battery Box", BATTERY_POWER, 0.86,
                           ("172,000 / 200,000 FE", "86%")), "Battery box"),
            (preview_vanilla(jar), "Furnace · Minecraft 26.3"),
        )
        for i, (panel, title) in enumerate(panels):
            x = 22 + (i % 4) * 198
            y = 211 + (i // 4) * 188
            draw.text((x, y - 17), title, fill=muted, font=caption)
            sheet.alpha_composite(panel, (x, y))

        draw.text((22, 604), "Fuel generator variants", fill=muted, font=caption)
        for x, panel in (
            (220, preview_fuel(jar, fuel, "Charcoal Gas Generator", "charcoal", "charcoal", 0.54)),
            (418, preview_fuel(jar, fuel, "Diesel Generator", "beatjapgun:diesel_bucket",
                               "diesel", 0.64)),
        ):
            sheet.alpha_composite(panel.crop((0, 0, 176, 72)), (x, 586))

    save_png(PREVIEW, sheet.convert("RGB"))


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR,
                        help="Minecraft 26.3 client JAR for the comparison preview")
    parser.add_argument("--assets-only", action="store_true",
                        help="generate game assets without a client JAR")
    args = parser.parse_args()
    if not args.assets_only and not args.client_jar.is_file():
        parser.error("pass the Minecraft 26.3 --client-jar, or use --assets-only")

    guis = {}
    for name, panel, sprites in machine_guis():
        # The legacy comparison sheet still shows the original power panels.
        if name in PROCESS_INPUTS:
            write_gui(name, panel, sprites)
        guis[name] = (panel, sprites)
    if not args.assets_only:
        write_preview(args.client_jar, guis)


if __name__ == "__main__":
    main()
