"""Compare the original gun assets with the composite item definitions."""

import json
from math import radians
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw, ImageFont


TOOLS = Path(__file__).resolve().parent
ARMORY = run_path(str(TOOLS / "armory_assets.py"))
RENDERER = run_path(str(TOOLS / "preview_models.py"))
CELL = (336, 142)
FITTING_INDEX = ARMORY["FITTING_INDEX"]
TIERS = {
    "factory": ("Steel", "#737d80"), "gold": ("Gold", "#b59449"),
    "diamond": ("Diamond", "#5f8294"), "netherite": ("Netherite", "#47434a"),
    "star": ("Star", "#a9b2b6"),
}
PARTS = {"_optic": "scope", "_extension": "mag", "_bayonet": "bayonet", "_bipod": "bipod"}
ROWS = (
    ("zhongzheng_rifle", "Zhongzheng", 18, "factory", {"_optic": "gold", "_bayonet": "diamond"}),
    ("type_38", "Type 38", 18, "netherite", {"_optic": "star", "_extension": "gold"}),
    ("czech_zb26", "ZB vz.26", 164, "diamond", {"_optic": "gold", "_extension": "factory", "_bipod": "netherite"}),
    ("type_96_lmg", "Type 96", 164, "gold", {"_optic": "diamond", "_bayonet": "netherite", "_bipod": "star"}),
)


def visible_models(node, strings, flags):
    match node["type"]:
        case "minecraft:model":
            yield node["model"].removeprefix("beatjapgun:item/")
        case "minecraft:composite":
            for child in node["models"]:
                yield from visible_models(child, strings, flags)
        case "minecraft:select":
            value = strings[node["index"]] if node["index"] < len(strings) else None
            for case in node["cases"]:
                when = case["when"]
                if value in (when if isinstance(when, list) else [when]):
                    yield from visible_models(case["model"], strings, flags)
                    break
            else:
                yield from visible_models(node["fallback"], strings, flags)
        case "minecraft:condition":
            index = node["index"]
            branch = "on_true" if index < len(flags) and flags[index] else "on_false"
            yield from visible_models(node[branch], strings, flags)
        case "minecraft:empty":
            return
        case _:
            raise ValueError(f"Unexpected item model: {node['type']}")


def model_data(name, tier="factory", fitted=None):
    strings = [tier] + ["none"] * max(FITTING_INDEX.values())
    for part, finish in (fitted or {}).items():
        strings[FITTING_INDEX[part]] = finish
    path = ARMORY["ASSETS"] / f"items/{name}.json"
    definition = json.loads(path.read_text(encoding="utf-8"))
    return tuple(visible_models(definition["model"], strings, ()))


def project_models(names, yaw, pitch):
    project = RENDERER["project"]
    return [(tuple(project(p, yaw, pitch) for p in points), tile)
            for name in names for points, tile in RENDERER["read_model"](name)]


def comparison(groups, yaw, pitch):
    projected = [project_models(names, yaw, pitch) for names in groups]
    extent = RENDERER["bounds"]([face for group in projected for face in group])
    x0, y0, x1, y1 = extent
    scale = min((CELL[0] - 30) / (x1 - x0), (CELL[1] - 16) / (y1 - y0))
    return [RENDERER["render"](group, extent, scale, CELL) for group in projected]


def check_factory_pixels():
    specs = ARMORY["load_specs"]()
    for spec in specs:
        legacy_names = (spec.name,)
        new_names = model_data(spec.name)
        for yaw, pitch in ((0, 0), (radians(162), radians(17))):
            before, after = comparison((legacy_names, new_names), yaw, pitch)
            if before.tobytes() != after.tobytes():
                raise ValueError(f"Factory pixels differ: {spec.name}")
    return len(specs)


def write_sheet():
    margin, label, gap, header = 24, 114, 8, 113
    row_height = CELL[1] + 40
    columns = ("Original factory", "Composite / no fittings", "Original fitting positions", "Composite / mixed tiers")
    width = 2 * margin + label + len(columns) * CELL[0] + (len(columns) - 1) * gap
    height = header + len(ROWS) * row_height + margin
    paper, ink, muted, slate = "#efede5", "#243431", "#4c5e57", "#dfe5de"
    sheet = Image.new("RGBA", (width, height), paper)
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=25)
    heading = ImageFont.load_default(size=16)
    caption = ImageFont.load_default(size=13)
    draw.text((margin, 17), "RegionMemes / Mounted finishes", font=title, fill=ink)
    draw.text((margin, 52), "Factory check and fitting alignment at a shared scale per gun.",
              font=caption, fill=muted)
    draw.line((margin, 76, width - margin, 76), fill="#a5aea3")
    for col, text in enumerate(columns):
        x = margin + label + col * (CELL[0] + gap)
        draw.text((x + 9, 88), text, font=heading, fill=ink)

    for row, (name, label_text, yaw, body, fitted) in enumerate(ROWS):
        legacy_fitted = (name, *(name + part for part in ("_optic", "_extension") if part in fitted))
        groups = ((name,), model_data(name), legacy_fitted, model_data(name, body, fitted))
        images = comparison(groups, radians(yaw), radians(14))
        y = header + row * row_height
        draw.text((margin, y + CELL[1] // 2), label_text, anchor="lm", font=heading, fill=ink)
        for col, image in enumerate(images):
            x = margin + label + col * (CELL[0] + gap)
            draw.rounded_rectangle((x, y, x + CELL[0] - 1, y + CELL[1] - 1),
                                   radius=6, fill=slate, outline="#c1cbc1")
            if yaw > 90:
                image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            sheet.alpha_composite(image, (x, y))
        left = margin + label + (len(columns) - 1) * (CELL[0] + gap) + 8
        x, baseline = left, y + CELL[1] + 12
        for finish, part in ((body, "body"), *((tier, PARTS[part]) for part, tier in fitted.items())):
            tier_label, color = TIERS[finish]
            text = f"{tier_label} {part}"
            text_width = caption.getlength(text)
            if x + 12 + text_width > width - margin:
                x, baseline = left, baseline + 16
            draw.rounded_rectangle((x, baseline - 4, x + 8, baseline + 4), radius=2, fill=color)
            draw.text((x + 12, baseline), text, anchor="lm", font=caption, fill=muted)
            x += int(text_width) + 19

    output = TOOLS.parents[1] / "_preview/gi-a1b-fitting-composite.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(output)
    print(output.relative_to(TOOLS.parents[1]))


if __name__ == "__main__":
    count = check_factory_pixels()
    print(f"Factory renders match pixel for pixel: {count} guns, 2 views each.")
    write_sheet()
