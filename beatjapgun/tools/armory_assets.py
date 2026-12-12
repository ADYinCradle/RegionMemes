"""Build BeatJapGun workshop assets. To add a gun:
1. Add tools/guns/<item_id>.py with a SPEC dict and build(g).
2. Set SPEC["gui_scale"] and return (body, extension, optic) from build(g).
   Use g.box(), g.strip(), and the other Geometry helpers to build the lists.
3. Optionally declare SPEC["tiles"] as {name: ("rrggbb", finish)}.
   The base atlas stays fixed. Extra tiles fill new 64x64 pages by name.
4. Keep registered=False (the default) until Java registers the gun.
   Set blank_recipe to (pattern, keys, trigger) if a registered gun needs one.
5. Run python -I beatjapgun/tools/armory_assets.py to regenerate all specs.
   Add --tier-palettes to generate only the tier assets from the factory models.
   Add --fitting-composite to update only the mounted fittings and gun item definitions.
   Record the front sight in FRONT_SIGHT to give its star variant a luminous dot.
"""
import argparse
import json
import random
from collections.abc import Callable
from dataclasses import dataclass, field
from math import cos, radians, sin
from pathlib import Path
from runpy import run_path
from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1] / "src/main/resources"
ASSETS = ROOT / "assets/beatjapgun"
DATA = ROOT / "data/beatjapgun"
GUNS = Path(__file__).resolve().parent / "guns"
FACES = ("north", "south", "east", "west", "up", "down")
BASE_TILES = {
    "walnut": ("764c32", "wood"), "cherry": ("97593b", "wood"),
    "honey": ("ac794e", "wood"), "umber": ("563829", "wood"),
    "steel": ("646e72", "metal"), "blued": ("444e55", "metal"),
    "edge": ("8a9798", "metal"), "black": ("343a3c", "metal"),
    "brass": ("bc965e", "metal"), "grip": ("926544", "grooves"),
    "vent": ("535f65", "vents"), "inset": ("4d575e", "panel"),
    "enamel": ("426b66", "panel"), "paper": ("e0cda8", "paper"),
    "blue": ("3a6877", "paper"), "glass": ("75b4aa", "glass"),
}
METAL_TONES = ("black", "blued", "inset", "vent", "steel", "brass", "edge")
COMPRESSED_GOLD = "compressed_gold"
TIER_METALS = {
    "gold": ("55431f", "7d6129", "8a6d31", "95773a", "b59449", "bba168", "cbb47c"),
    "diamond": ("26383f", "4a6b7c", "4d7183", "55788a", "5f8294", "678998", "6f95a8"),
    "netherite": ("201e21", "2c2a2e", "302d32", "343136", "3b383d", "413d44", "47434a"),
    "star": ("1a1c1e", "26282b", "323639", "393d41", "4b5055", "72787e", "bfc6cc"),
    COMPRESSED_GOLD: ("5e4a1f", "6e5128", "775a2a", "81612d", "8c6f32", "9d7c3b", "b09048"),
}
GUN_TIERS = ("factory", *TIER_METALS)
# fittings_assets.py also uses this list for its five-column comparison sheet.
TIERS = tuple(tier for tier in GUN_TIERS if tier != COMPRESSED_GOLD)
BASE_TILE_UVS = {name: (i % 4 * 4, i // 4 * 4) for i, name in enumerate(BASE_TILES)}
# The compressed gold gun atlas can reuse three tiles unused by the guns.
ENGRAVED_TILES = {"blued": "enamel", "steel": "paper", "inset": "blue"}
# Lower Y and front Z of the exposed receiver panel on each factory model.
RECEIVER_PANELS = {
    "bayi_carbine": (9.5, 2.12), "bergmann_mp18": (9.5986, 2.05),
    "c96": (8.6, 3.7), "czech_zb26": (7.76, 10.96),
    "hanyang_88": (9.34, 7.52), "liao13_rifle": (10.1758, 5.62),
    "nambu_type14": (8.737, 7.4847), "thompson_m1928": (9.05, -.34),
    "type_100": (9.41, 2.05), "type_11_lmg": (8.15, 2.17),
    "type_38": (10.15, 5.04), "type_96_lmg": (9.48, 7.40),
    "type_99_rifle": (10.0477, 4.4), "zhongzheng_rifle": (9.45, 4.1),
}
# strings[0] is the gun tier. Fitting indices are WorkshopModule ordinals + 1.
# BAYONET and BIPOD follow QUICK_RELEASE when the code registers them.
FITTING_INDEX = {"_extension": 2, "_optic": 3, "_bayonet": 6, "_bipod": 7}
EMPTY_MODEL = {"type": "minecraft:empty"}
# Guard Z, blade center Y, blade length in each gun model's coordinates.
BAYONET_MOUNTS = {
    "liao13_rifle": (-9.73, 7.75, 6.12),
    "type_38": (-9.66, 8.04, 6.19),
    "type_96_lmg": (-4.99, 7.79, 8.4),
    "type_99_rifle": (-7.97, 7.59, 7.59),
    "zhongzheng_rifle": (-8.14, 7.62, 7.13),
}
CHARRED_WOOD = {"walnut": "4a3326", "cherry": "51372b", "honey": "573c2d",
                "umber": "3d2a22", "grip": "50382a"}
GUN_ICON_ANGLES = (9, 13, -31)
# Rear Z of the front sight blade in each factory gun model.
FRONT_SIGHT = {
    "bayi_carbine": -6.8, "bergmann_mp18": -2.91, "c96": -3.78, "czech_zb26": -5.13,
    "hanyang_88": -10.48, "liao13_rifle": -11.07, "nambu_type14": 2.221,
    "thompson_m1928": -7.52, "type_100": -6.01, "type_11_lmg": -8.81, "type_38": -11.28,
    "type_96_lmg": -3.69, "type_99_rifle": -9.1, "zhongzheng_rifle": -8.68,
}


def load_specs():
    specs = []
    for path in sorted(GUNS.glob("*.py")):
        if path.name.startswith("_"):
            continue
        module = run_path(str(path))
        specs.append(GunSpec(path.stem, build=module["build"], **module["SPEC"]))
    return specs


def material_tiles(specs):
    additions = {}
    for spec in specs:
        for name, tile in spec.tiles.items():
            if name in BASE_TILES:
                raise ValueError(f"{spec.name}: {name!r} is already a base material")
            if additions.setdefault(name, tile) != tile:
                raise ValueError(f"{spec.name}: conflicting definitions for material {name!r}")
    return {**BASE_TILES, **dict(sorted(additions.items()))}


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        if "elements" in data:
            # Keep each generated cuboid together for easier geometry review.
            head = json.dumps({k: v for k, v in data.items() if k != "elements"}, indent=2)
            f.write(head[:-2] + ',\n  "elements": [\n    ' +
                    ',\n    '.join(json.dumps(box, separators=(',', ':')) for box in data["elements"]) + '\n  ]\n}\n')
        else:
            f.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def shade(rgb, amount):
    return tuple(max(0, min(255, v + amount)) for v in rgb)


def atlas_key(page):
    return "atlas" if page == 0 else f"atlas_{page+1}"


def atlas_name(key):
    return "armory_materials" + key.removeprefix("atlas")


def atlas(tiles):
    images = []
    base_rng = random.Random(71)
    for index, (name, (base, finish)) in enumerate(tiles.items()):
        page, i = divmod(index, 16)
        if i == 0:
            images.append(Image.new("RGB", (64, 64)))
        image = images[page]
        rng = base_rng if page == 0 else random.Random(name)
        x, y = i % 4 * 16, i // 4 * 16
        rgb = tuple(bytes.fromhex(base))
        for v in range(16):
            grain = rng.randrange(-16, 19) if finish in ("wood", "grooves") else 0
            for u in range(16):
                n = grain + rng.randrange(-5, 7)
                if v in (0, 1): n += 11
                if v == 15: n -= 12
                if finish == "grooves" and v % 4 == 2: n -= 27
                if finish == "vents" and 2 <= v % 7 <= 4 and 2 <= u % 8 <= 5: n -= 49
                if finish == "panel" and (u in (1, 14) or v in (1, 14)): n -= 15
                if finish == "glass" and 7 <= u + v <= 12: n += 36
                image.putpixel((x+u, y+v), shade(rgb, n))
    outputs = [(f"item/{atlas_name(atlas_key(page))}", image)
               for page, image in enumerate(images)]
    outputs.append(("block/workshop_materials", images[0]))
    for name, image in outputs:
        path = ASSETS / f"textures/{name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        image.save(path)


def material_category(finish):
    if finish in ("metal", "vents", "panel", "paint"):
        return "metal"
    if finish in ("wood", "grooves"):
        return "wood"
    return finish


def save_tier_png(image, path):
    # PNG encoders can produce different bytes for the same pixels.
    if path.is_file():
        try:
            with Image.open(path) as current:
                if (current.mode == image.mode and current.size == image.size
                        and current.tobytes() == image.tobytes()):
                    return
        except OSError:
            pass
    image.save(path)


def write_tier_atlases():
    folder = ASSETS / "textures/item"
    with Image.open(folder / "armory_materials.png") as source:
        factory = source.convert("RGB")
    for tier, metals in TIER_METALS.items():
        palette = dict(zip(METAL_TONES, metals))
        if tier == "netherite":
            palette.update(CHARRED_WOOD)
        image = factory.copy()
        for i, (name, (base, finish)) in enumerate(BASE_TILES.items()):
            if name not in palette:
                continue
            x, y = i % 4 * 16, i // 4 * 16
            old_green = bytes.fromhex(base)[1]
            rgb = tuple(bytes.fromhex(palette[name]))
            category = material_category(finish)
            for v in range(16):
                for u in range(16):
                    delta = factory.getpixel((x + u, y + v))[1] - old_green
                    # Keep the grain and stamped relief in broad value steps.
                    if category == "metal":
                        delta = 12 * round(delta / 12)
                        if tier in ("netherite", "star"):
                            delta = round(delta * .65)
                    else:
                        delta = 6 * round(delta / 10)
                    image.putpixel((x + u, y + v), shade(rgb, delta))
        if tier == COMPRESSED_GOLD:
            for finish, engraved in ENGRAVED_TILES.items():
                src_x, src_y = (4 * coordinate for coordinate in BASE_TILE_UVS[finish])
                x, y = (4 * coordinate for coordinate in BASE_TILE_UVS[engraved])
                image.paste(image.crop((src_x, src_y, src_x + 16, src_y + 16)), (x, y))
                ImageDraw.Draw(image).line((x + 7, y + 4, x + 8, y + 4), fill="#c08a4a")
        save_tier_png(image, folder / f"armory_materials_{tier}.png")


def tier_name(name, tier):
    return name if tier == "factory" else f"{name}_{tier}"


def item_model(name):
    return {"type": "minecraft:model", "model": f"beatjapgun:item/{name}"}


def select_model(index, cases, fallback):
    return {"type": "minecraft:select", "property": "minecraft:custom_model_data",
            "index": index, "cases": [{"when": value, "model": model} for value, model in cases],
            "fallback": fallback}


def tier_select(index, model_for, fallback, *, tiers=TIERS, optional=False):
    cases = [(tier, model_for(tier)) for tier in tiers]
    if optional:
        cases.append(("none", EMPTY_MODEL))
    return select_model(index, cases, fallback)


def gun_item_model(spec):
    name = spec.name

    def body_tier(suffix=""):
        return tier_select(0, lambda tier: item_model(tier_name(name, tier) + suffix),
                           item_model(name + suffix), tiers=GUN_TIERS)

    def fitting(suffix, legacy_flag=None):
        fallback = EMPTY_MODEL
        if legacy_flag is not None:
            # Older stacks with only flags render fitted parts in the factory finish.
            fallback = {"type": "minecraft:condition", "property": "minecraft:custom_model_data",
                        "index": legacy_flag, "on_true": item_model(name + suffix),
                        "on_false": EMPTY_MODEL}
        return tier_select(FITTING_INDEX[suffix],
                           lambda tier: item_model(tier_name(name, tier) + suffix),
                           fallback, optional=True)

    body = body_tier()
    if spec.bipod:
        # With no fitted module, retain the original gun's integral support.
        body = select_model(FITTING_INDEX["_bipod"], [(list(TIERS), body_tier("_body"))], body)
    models = [body, fitting("_optic", 0), fitting("_extension", 1)]
    if name in BAYONET_MOUNTS:
        models.append(fitting("_bayonet"))
    if spec.bipod:
        models.append(fitting("_bipod"))
    return {"type": "minecraft:composite", "models": models}


def write_tier_item(name, model_for):
    model = tier_select(0, lambda tier: model_for(tier_name(name, tier)), model_for(name))
    put(ASSETS / f"items/{name}.json", {"model": model})


def material_slots(tiles, prop_tiles=()):
    entries = {(f"#{atlas_key(i // 16)}", i % 4 * 4, i % 16 // 4 * 4): (name, finish)
               for i, (name, (_, finish)) in enumerate(tiles.items())}
    entries.update({("#props", i % 4 * 4, i // 4 * 4): (name, finish)
                    for i, (name, (_, finish)) in enumerate(prop_tiles)})
    return entries


def tier_elements(elements, tier, slots):
    for element in elements:
        span = max(b - a for a, b in zip(element["from"], element["to"]))
        faces = {}
        for side, face in element["faces"].items():
            u0, v0, u1, v1 = face["uv"]
            u, v = 4 * int(min(u0, u1) // 4), 4 * int(min(v0, v1) // 4)
            source = face["texture"]
            name, finish = slots.get((source, u, v), (None, None))
            category = material_category(finish)
            target = name
            if category == "metal" and source != "#atlas":
                target = "blued"
            if tier == "netherite" and category == "wood" and source != "#atlas":
                target = "walnut"
            if tier == "star" and name == "edge" and span > 2.5:
                target = "brass"  # Long trims use matte gray. Nickel is reserved for small hardware.
            if target != name:
                dst_u, dst_v = BASE_TILE_UVS[target]
                face = {**face, "texture": "#atlas", "uv": [
                    u0 - u + dst_u, v0 - v + dst_v, u1 - u + dst_u, v1 - v + dst_v,
                ]}
            faces[side] = face
        yield {**element, "faces": faces}


def reticle(part, size):
    x0, y0, _ = part["from"]
    x1, y1, z = part["to"]
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    r = min(size, (x1 - x0) / 3, (y1 - y0) / 3) / 2
    z = round(z + .012, 4)
    # One tiny south-facing foil insert, using the middle of the nickel tile.
    return {"from": [round(x - r, 4), round(y - r, 4), z],
            "to": [round(x + r, 4), round(y + r, 4), z], "light_emission": 3,
            "faces": {"south": {"uv": [9.75, 5.75, 10.25, 6.25], "texture": "#atlas"}}}


def write_tier_model(name, suffix, model, tier, slots):
    elements = list(tier_elements(model["elements"], tier, slots))
    if tier == COMPRESSED_GOLD and not suffix and name in RECEIVER_PANELS:
        panel = next(part for part in elements
                     if tuple(round(value, 4) for value in part["from"][1:]) == RECEIVER_PANELS[name])
        face = panel["faces"]["east"]
        finish, _ = slots[(face["texture"], *face["uv"][:2])]
        u, v = BASE_TILE_UVS[ENGRAVED_TILES[finish]]
        panel["faces"]["east"] = {**face, "uv": [u, v, u + 4, v + 4]}
    if tier == "star":
        if not suffix and name in FRONT_SIGHT:
            blade = max((part for part in elements if round(part["to"][2], 4) == FRONT_SIGHT[name]),
                        key=lambda part: part["to"][1])
            elements.append(reticle(blade, .15))
        if suffix == "_optic" or name == "scope":
            eyepiece = max(elements, key=lambda part: part["to"][2])
            elements.append(reticle(eyepiece, .24))
    used = {face["texture"].removeprefix("#") for element in elements for face in element["faces"].values()}
    textures = {key: val for key, val in model["textures"].items() if key in used | {"atlas", "particle"}}
    textures["atlas"] = f"beatjapgun:item/armory_materials_{tier}"
    put(ASSETS / f"models/item/{tier_name(name, tier)}{suffix}.json",
        {**model, "textures": textures, "elements": elements})


def project_faces(renderer, name, angles, height_scale=1):
    yaw, pitch, roll = map(radians, angles)
    c, s = cos(roll), sin(roll)

    def project(point):
        x, y, depth = renderer["project"](point, yaw, pitch)
        y *= height_scale
        return x * c - y * s, x * s + y * c, depth

    return [(tuple(project(p) for p in vertices), tile) for vertices, tile in renderer["read_model"](name)]


def raster_model(renderer, faces, size, scale):
    x0, y0, x1, y1 = renderer["bounds"](faces)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    width, height = size
    image = Image.new("RGBA", size)
    depth = [float("-inf")] * (width * height)
    for points, tile in faces:
        vertices = tuple(((x - cx) * scale + width / 2, (y - cy) * scale + height / 2, z)
                         for x, y, z in points)
        renderer["rasterize"](image, depth, vertices, tile)
    return image


def write_tier_icon(name, renderer, angles, height_scale):
    faces = project_faces(renderer, name, angles, height_scale)
    x0, y0, x1, y1 = renderer["bounds"](faces)
    image = raster_model(renderer, faces, (128, 128), 107 / max(x1 - x0, y1 - y0))
    image = image.resize((16, 16), Image.Resampling.BOX)
    silhouette = image.getchannel("A").point(lambda a: 255 if a >= 61 else 0)
    image.putalpha(silhouette)
    image = image.quantize(colors=12, method=Image.Quantize.FASTOCTREE,
                           dither=Image.Dither.NONE).convert("RGBA")
    image.putalpha(silhouette)
    border = silhouette
    for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        border = ImageChops.lighter(border, ImageChops.offset(silhouette, dx, dy))
    outline = Image.new("RGBA", (16, 16), "#211f1e")
    outline.putalpha(border)
    outline.alpha_composite(image)
    folder = ASSETS / "textures/item/icons"
    folder.mkdir(parents=True, exist_ok=True)
    save_tier_png(outline, folder / f"{name}.png")


def write_tier_family(name, suffixes, slots, renderer, angles, *, icon_height=1, tiers=TIERS):
    for suffix in suffixes:
        path = ASSETS / f"models/item/{name}{suffix}.json"
        model = json.loads(path.read_text(encoding="utf-8"))
        for tier in tiers[1:]:
            write_tier_model(name, suffix, model, tier, slots)
    for tier in tiers:
        write_tier_icon(tier_name(name, tier), renderer, angles, icon_height)


def write_gun_tier(spec, g, renderer):
    write_tier_family(spec.name, ("", "_optic", "_extension"), material_slots(g.tiles), renderer,
                      GUN_ICON_ANGLES, icon_height=1.45, tiers=GUN_TIERS)
    write_gun_composite(spec, g)


def write_gun_composite(spec, g):
    name = spec.name
    models = ASSETS / "models/item"
    mount = BAYONET_MOUNTS.get(name)
    if mount or spec.bipod:
        factory = json.loads((models / f"{name}.json").read_text(encoding="utf-8"))
        fittings = {}
        if mount:
            fittings["_bayonet"] = g.bayonet(*mount)
        if spec.bipod:
            fittings["_bipod"] = spec.bipod(g)
            indices = {i for i, part in enumerate(factory["elements"]) if part in fittings["_bipod"]}
            if len(indices) != len(fittings["_bipod"]):
                raise ValueError(f"{name}: the built-in bipod does not match the factory model")
            # Tier recoloring keeps the body element order and appends the star sight.
            for tier in GUN_TIERS:
                body_name = tier_name(name, tier)
                body = json.loads((models / f"{body_name}.json").read_text(encoding="utf-8"))
                body["elements"] = [part for i, part in enumerate(body["elements"]) if i not in indices]
                put(models / f"{body_name}_body.json", body)
        slots = material_slots(g.tiles)
        for suffix, elements in fittings.items():
            model = {**factory, "elements": elements}
            put(models / f"{name}{suffix}.json", model)
            for tier in GUN_TIERS[1:]:
                write_tier_model(name, suffix, model, tier, slots)
    put(ASSETS / f"items/{name}.json", {"model": gun_item_model(spec)})


def write_compressed_gold_preview():
    rows = (("type_38", "Type 38"), ("zhongzheng_rifle", "Zhongzheng"),
            ("bergmann_mp18", "MP18"), ("czech_zb26", "ZB vz. 26"))
    columns = (("gold", "Gold", "#b59449"),
               (COMPRESSED_GOLD, "Compressed Gold", "#8c6f32"),
               ("diamond", "Diamond", "#5f8294"))
    sheet = Image.new("RGBA", (654, 588), "#eee9df")
    draw = ImageDraw.Draw(sheet)
    ink = "#302b23"
    title = ImageFont.load_default(size=25)
    label = ImageFont.load_default(size=15)
    draw.text((24, 20), "BeatJapGun / Gun finishes", font=title, fill=ink)
    draw.line((24, 57, 630, 57), fill="#c9bfb0")
    for column, (_, caption, swatch) in enumerate(columns):
        x = 150 + 160 * column
        draw.rectangle((x, 72, x + 12, 84), fill=swatch)
        draw.text((x + 20, 78), caption, font=label, fill=ink, anchor="lm")
    for row, (name, caption) in enumerate(rows):
        y = 98 + 119 * row
        draw.text((24, y + 54), caption, font=label, fill=ink, anchor="lm")
        for column, (tier, _, _) in enumerate(columns):
            x = 150 + 160 * column
            draw.rectangle((x, y, x + 150, y + 108), fill="#e2dacb")
            with Image.open(ASSETS / f"textures/item/icons/{tier_name(name, tier)}.png") as icon:
                sheet.alpha_composite(icon.resize((96, 96), Image.Resampling.NEAREST), (x + 27, y + 6))
    output = GUNS.parents[2] / "_preview/art-gr-a1.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(output)


class Geometry:
    def __init__(self, tiles):
        self.tiles = tiles
        self.slots = {name: index for index, name in enumerate(tiles)}

    def box(self, start, end, tile, rotation=None):
        page, i = divmod(self.slots[tile], 16)
        u, v = 4*(i % 4), 4*(i // 4)
        face = {"uv": [u, v, u+4, v+4], "texture": "#" + atlas_key(page)}
        out = {"from": start, "to": end, "faces": {side: face for side in FACES}}
        if rotation: out["rotation"] = rotation
        return out

    def strip(self, front, back, bottom, top, width, tile, x=8):
        return self.box([x-width/2, bottom, front], [x+width/2, top, back], tile)

    def tilted_strip(self, front, back, bottom, top, width, tile, pivot, angle, x=8):
        part = self.strip(front, back, bottom, top, width, tile, x)
        part["rotation"] = {"origin": pivot, "axis": "x", "angle": angle}
        return part

    def rounded_strip(self, front, back, bottom, top, width, tile):
        bevel = (top-bottom) * .21
        return [self.strip(front, back, bottom+bevel, top-bevel, width, tile),
                self.strip(front, back, bottom, bottom+bevel, width*.73, tile),
                self.strip(front, back, top-bevel, top, width*.73, tile)]

    def ring(self, z, y, width=1.6):
        return [self.strip(z,z+.82,y,y+.22,width,"edge"), self.strip(z,z+.82,y+.93,y+1.15,width,"blued"),
                self.strip(z,z+.82,y+.20,y+.96,.26,"blued",8-width/2+.13),
                self.strip(z,z+.82,y+.20,y+.96,.26,"blued",8+width/2-.13)]

    def stock(self, start, end, bottom, top, wood):
        length = end-start
        # A tilted wrist blends into the raised comb. Narrow top and bottom faces soften the voxel edges.
        pivot = [8,top-.05,start]
        out = [self.tilted_strip(start-.7, start+length*.46, top-1.18, top+.51, 1.62, wood, pivot, 22.5)]
        for front, back, width, low, high in [
                (.24,.43,1.79,.43,.71),(.41,.58,2.06,.32,.87),(.56,.73,2.19,.2,.98),
                (.71,.87,2.28,.09,1),(.85,1,2.34,0,1)]:
            z0,z1 = start+front*length, start+back*length+.022
            y0,y1 = bottom+low*(top-bottom), bottom+high*(top-bottom)+.42
            out.extend([self.strip(z0,z1,y0+.18,y1-.18,width,wood),
                        self.strip(z0,z1,y0,y0+.18,width-.34,wood),
                        self.strip(z0,z1,y1-.18,y1,width-.32,wood)])
        out.extend(self.rounded_strip(end-.12,end+.11,bottom-.03,top+.43,2.33,"blued"))
        return out

    def guard(self, z, y, length):
        return [self.strip(z,z+.35,y,y+1.45,.55,"blued"),self.strip(z,z+length,y-.15,y+.18,.6,"blued"),
                self.strip(z+length-.3,z+length,y,y+1.45,.55,"blued")]

    def optic(self):
        return [self.strip(4.3,4.95,10.88,12.08,.61,"steel"), self.strip(7,7.6,10.88,12.08,.61,"steel"),
                self.strip(2.8,8.65,11.7,12.85,1.18,"black"), self.strip(2.62,3.45,11.51,13.07,1.52,"blued"),
                self.strip(2.56,2.65,11.69,12.91,1.22,"glass")]

    def bayonet(self, guard, y, length):
        tip = round(guard - length, 2)
        return [
            self.strip(guard - .14, guard + .19, y - .65, y + .72, .69, "blued"),
            self.strip(guard + .12, guard + 2.24, y - .36, y + .18, .62, "walnut"),
            self.strip(guard + 1.99, guard + 2.52, y - .41, y + .26, .70, "blued"),
            self.strip(tip + .85, guard, y - .41, y + .20, .33, "steel"),
            self.strip(tip + .95, guard - .23, y - .46, y - .31, .25, "edge"),
            self.tilted_strip(tip + .07, tip + 1.02, y - .34, y + .04, .28, "steel",
                              [8, y - .15, tip + .97], 22.5),
        ]


@dataclass
class GunSpec:
    name: str
    gui_scale: float
    build: Callable[[Geometry], tuple[list, list, list]]
    registered: bool = False
    blank: bool = True
    blank_mark: int = 4
    blank_recipe: tuple | None = None
    tiles: dict[str, tuple[str, str]] = field(default_factory=dict)
    bipod: Callable[[Geometry], list] | None = None


def transform(rotation, translation, scale):
    return {"rotation":rotation, "translation":translation, "scale":[scale]*3}


def write_body(spec, g):
    name = spec.name
    gui_scale = spec.gui_scale
    elements, extension, optic = spec.build(g)
    display = {
        "gui":transform([18,67,-6],[0,0,0],gui_scale),
        "fixed":transform([0,90,0],[0,0,0],gui_scale),
        "ground":transform([0,68,0],[0,2,0],.46),
        "firstperson_righthand":transform([1,8,0],[-1,1.1,0],.73),
        "firstperson_lefthand":transform([1,-8,0],[-1,1.1,0],.73),
        "thirdperson_righthand":transform([78,0,0],[0,1,1],.72),
        "thirdperson_lefthand":transform([78,0,0],[0,1,1],.72),
    }
    def layer(suffix, geometry):
        path = name+suffix
        textures = {"particle":"#atlas", "atlas":"beatjapgun:item/armory_materials"}
        extra_keys = {face["texture"][1:] for box in geometry for face in box["faces"].values()
                      if face["texture"].startswith("#atlas_")}
        for key in sorted(extra_keys):
            textures[key] = "beatjapgun:item/" + atlas_name(key)
        put(ASSETS/f"models/item/{path}.json", {"textures":textures,"display":display,"elements":geometry})
    layer("", elements)
    layer("_optic", optic)
    layer("_extension", extension)
    renderer = run_path(str(GUNS.parent / "preview_models.py"))
    write_gun_tier(spec, g, renderer)


def bench(g):
    pieces = [g.box([0,11.7,0],[16,13.7,16],"walnut"),g.box([.35,13.7,.35],[15.65,14,15.65],"honey"),
              g.box([1.6,3.1,1.5],[14.4,4.2,14.5],"umber"),g.box([8.7,4.3,2],[14.4,11.8,13.7],"enamel")]
    for x in (1,13):
        for z in (1,13):
            pieces += [g.box([x,0,z],[x+2,11.8,z+2],"walnut"),g.box([x-.15,0,z-.15],[x+2.15,1.4,z+2.15],"blued")]
    for y in (5,8.4):
        pieces += [g.box([9,y,1.7],[13.9,y+2.6,2.1],"enamel"),g.box([10.5,y+1.1,1.49],[12.4,y+1.46,1.71],"brass")]
    pieces += [g.box([2,14,2],[7.4,14.16,7.1],"blue"),g.box([3,14.16,3.1],[6.6,14.3,3.43],"paper"),
               g.box([3,14.16,4.5],[5.3,14.3,4.8],"paper"),g.box([9.0,14,10.3],[14.3,14.7,13.3],"blued"),
               g.box([9.5,14.6,10.5],[10.55,16,13.2],"enamel"),g.box([12.1,14.6,10.5],[13.4,16,13.2],"enamel")]
    put(ASSETS/"models/block/workshop.json",{"parent":"minecraft:block/block",
        "textures":{"particle":"#atlas","atlas":"beatjapgun:block/workshop_materials"},"elements":pieces})
    put(ASSETS/"items/workshop.json",{"model":{"type":"minecraft:model","model":"beatjapgun:block/workshop"}})
    put(ASSETS/"blockstates/workshop.json",{"variants":{"":{"model":"beatjapgun:block/workshop"}}})
    put(DATA/"loot_table/blocks/workshop.json",{"type":"minecraft:block","pools":[{"rolls":1,"entries":[
        {"type":"minecraft:item","name":"beatjapgun:workshop"}],"conditions":[{"condition":"minecraft:survives_explosion"}]}]})
    put(ROOT/"data/minecraft/tags/block/mineable/axe.json",{"replace":False,"values":["beatjapgun:workshop"]})


def portrait_print():
    # A faded paper print on the face of the little wood-backed frame.
    rows = (
        "pppppppppppppppt",
        "pttttppppppttttp",
        "pttttggggggttttp",
        "pttgggghgggggttp",
        "ptgghggkggghggtp",
        "pttkkkkkkkkkkttp",
        "pttthssssshttttp",
        "ptthskssskshtttp",
        "ptthssstssshtttp",
        "pttthssksshttttp",
        "ptttthssshtttttp",
        "pttggghshgggtttp",
        "ptgggkhthkgggttp",
        "ptgggghkhgggggtp",
        "pttttttttttttttp",
        "tppppppppppppppt",
    )
    colors = {"p": "#e5d7bb", "t": "#cbb99b", "g": "#777566", "h": "#695545",
              "k": "#453c35", "s": "#d7b996"}
    image = Image.new("RGB", (16, 16))
    image.putdata([tuple(bytes.fromhex(colors[c][1:])) for row in rows for c in row])
    image.save(ASSETS / "textures/item/buddy_portrait.png")


def fitting_models(g):
    photo = g.box([3, 2, 7], [13, 13, 8.6], "umber")
    photo["faces"]["south"] = {"uv": [0, 0, 16, 16], "texture": "#print"}
    portrait = [photo, g.box([2.7, 1.6, 6.9], [13.3, 2.25, 8.9], "walnut"),
                g.box([2.65, 2, 6.9], [3.15, 13, 8.9], "walnut"),
                g.box([12.85, 2, 6.9], [13.35, 13, 8.9], "walnut"),
                g.box([2.7, 12.8, 6.9], [13.3, 13.3, 8.9], "brass"),
                g.box([6.6, 13.2, 7.35], [7.25, 15.0, 8.1], "brass"),
                g.box([8.75, 13.2, 7.35], [9.4, 15.0, 8.1], "brass"),
                g.box([6.65, 14.7, 7.35], [9.35, 15.3, 8.1], "brass")]

    magazine = [g.box([6.4, 9.5, 6.3], [12.5, 14, 9.8], "blued"),
                g.box([5.5, 6.5, 6.35], [12, 9.6, 9.75], "blued"),
                g.box([4.3, 4.4, 6.4], [10.9, 6.6, 9.7], "blued"),
                g.box([3.4, 2.3, 6.45], [9.7, 4.5, 9.65], "blued"),
                g.box([6.25, 13.1, 6.1], [12.7, 14.25, 10], "steel"),
                g.box([3.0, 1.8, 6.2], [9.9, 2.7, 9.95], "edge")]
    for x in (7.3, 9.9):
        magazine.extend([g.box([x, 9.3, 6.15], [x+.65, 12.6, 9.92], "inset"),
                         g.box([x-.9, 6.8, 6.17], [x-.25, 9.3, 9.9], "inset"),
                         g.box([x-1.9, 4.8, 6.23], [x-1.25, 6.8, 9.84], "inset")])

    scope = [*g.rounded_strip(2.6, 13.4, 7.1, 9.6, 2.9, "blued"),
             *g.rounded_strip(.6, 3.9, 6.25, 10.55, 4.65, "steel"),
             *g.rounded_strip(12.25, 15.4, 6.6, 10.2, 4.15, "blued"),
             g.strip(.45, .67, 6.95, 9.85, 3.35, "glass"),
             g.strip(15.35, 15.6, 7.15, 9.65, 2.9, "glass"),
             g.strip(6.1, 6.9, 5.7, 9.8, 3.0, "steel"), g.strip(10.0, 10.8, 5.7, 9.8, 3.0, "steel"),
             g.strip(5.5, 11.3, 5.2, 5.9, 3.15, "black")]

    screw = [*g.rounded_strip(1.35, 11.5, 6.5, 9.3, 3.0, "steel"),
             *g.rounded_strip(11.1, 14.2, 4.7, 11.15, 6.3, "brass"),
             g.strip(14.15, 14.32, 7.45, 8.25, 4.55, "umber")]
    for z in (2.1, 4.35, 6.6, 8.85):
        screw.extend(g.rounded_strip(z, z+.9, 5.95, 9.8, 3.95, "edge"))

    buckle = [g.box([4.6, 1.7, 7.1], [10.7, 6.5, 8.6], "grip"),
              g.box([3.2, 5.3, 6.5], [11.9, 6.75, 9.0], "blued"),
              g.box([3.1, 6.6, 6.55], [4.5, 12.6, 8.95], "steel"),
              g.box([10.5, 6.6, 6.55], [11.9, 12.6, 8.95], "steel"),
              g.box([3.1, 12, 6.55], [11.9, 13.35, 8.95], "edge"),
              g.box([4.6, 7.6, 8.9], [12.4, 9.1, 10.15], "brass",
                  {"origin": [5.5, 8.35, 9], "axis": "z", "angle": 22.5}),
              g.box([4.55, 7.5, 9.8], [6.45, 9.2, 10.6], "steel")]

    # The same atlas and side lighting as the guns. Frame the small objects for a 16 px inventory cell.
    return {
        "buddy_portrait": (portrait, [-18, 15, -7], 1.02),
        "extended_magazine": (magazine, [-16, 23, -8], 1.02),
        "scope": (scope, [15, 59, -18], 1.0),
        "calibration_screw": (screw, [19, 49, -27], 1.1),
        "quick_release": (buckle, [-12, -22, -13], 1.06),
    }


def write_fitting(name, elements, angle, size):
    textures = {"particle": "#atlas", "atlas": "beatjapgun:item/armory_materials"}
    if name == "buddy_portrait":
        textures["print"] = "beatjapgun:item/buddy_portrait"
    display = {
        "gui": transform(angle, [0, 0, 0], size),
        "fixed": transform([0, 0, 0], [0, 0, 0], .82),
        "ground": transform(angle, [0, 2, 0], .5),
        "firstperson_righthand": transform([0, 18, -8], [1.3, .8, 0], .64),
        "firstperson_lefthand": transform([0, -18, 8], [1.3, .8, 0], .64),
        "thirdperson_righthand": transform([60, 0, 0], [0, 1, 1], .46),
        "thirdperson_lefthand": transform([60, 0, 0], [0, 1, 1], .46),
    }
    put(ASSETS/f"models/item/{name}.json", {"textures": textures, "display": display, "elements": elements})
    put(ASSETS/f"items/{name}.json", {"model": {"type": "minecraft:model", "model": "beatjapgun:item/"+name}})


def sprite(name, blank_mark=None):
    image = Image.new("RGBA", (16,16))
    d = ImageDraw.Draw(image)
    if blank_mark is not None:
        d.polygon([(1,4),(3,2),(14,2),(14,12),(12,14),(1,14)],"#384849")
        d.rectangle((2,4,12,12),fill="#69949a",outline="#a8c3bb")
        d.line([(4,8),(11,6)], fill="#f4e5bd",width=2)
        d.line([(9,7),(10,10) if blank_mark == 0 else (12,8)],fill="#f4e5bd",width=2)
        d.line((3,11,5+blank_mark,11),fill="#e8ba6c")
        d.point((11,4),fill="#eee2c3")
    else:
        for x,y in ((2,6),(6,2),(8,7)):
            d.polygon([(x,y+2),(x+2,y),(x+4,y+1),(x+4,y+6),(x+2,y+8),(x,y+7)],fill="#564635")
            d.rectangle((x+1,y+2,x+3,y+5),fill="#c1945a")
            d.line((x+1,y+2,x+1,y+5),fill="#f5d68f")
    image.save(ASSETS/f"textures/item/{name}.png")
    put(ASSETS/f"models/item/{name}.json",{"parent":"minecraft:item/generated","textures":{"layer0":"beatjapgun:item/"+name}})
    put(ASSETS/f"items/{name}.json",{"model":{"type":"minecraft:model","model":"beatjapgun:item/"+name}})


def write_recipe(name, recipe_type, ingredients, trigger, result, count):
    put(DATA/f"recipe/{name}.json",{"type":recipe_type,"category":"equipment",**ingredients,
        "result":{"id":"beatjapgun:"+result,"count":count}})
    put(DATA/f"advancement/recipes/{name}.json",{"parent":"minecraft:recipes/root",
        "criteria":{"has_material":{"trigger":"minecraft:inventory_changed","conditions":{"items":[{"items":trigger}]}}},
        "rewards":{"recipes":["beatjapgun:"+name]}})


def recipe(name, pattern, keys, trigger, count=1, *, result=None):
    write_recipe(name,"minecraft:crafting_shaped",{"pattern":pattern,"key":keys},trigger,result or name,count)


def industry_recipes():
    iron, copper, steel = ("#c:ingots/"+m for m in ("iron","copper","steel"))
    coil, motor = "beatjapgun:copper_wire_coil", "beatjapgun:electric_motor"
    redstone, planks = "#c:dusts/redstone", "#minecraft:planks"
    bucket, piston, furnace = "minecraft:bucket", "minecraft:piston", "minecraft:furnace"
    recipe("copper_wire_coil",[" C ","CWC"," C "],{"C":copper,"W":"minecraft:stick"},copper)
    recipe("electric_motor",["SCS","RIR","SCS"],{"S":steel,"C":coil,"R":redstone,"I":iron},coil)
    recipe("wrench",["S S"," I "," I "],{"S":steel,"I":iron},steel)
    recipe("iron_plate_insert",["ILI","I I"],{"I":iron,"L":"#c:leathers"},iron)

    recipe("steam_generator",[" B ","SFS"," C "],{"B":bucket,"S":steel,"F":furnace,"C":coil},coil)
    recipe("charcoal_gas_generator",[" K ","SFS"," C "],{"K":"#minecraft:coals","S":steel,"F":furnace,"C":coil},coil)
    recipe("water_wheel_generator",[" P ","PCP","SPS"],{"P":planks,"C":coil,"S":steel},coil)
    recipe("wind_turbine",["P P"," C ","PSP"],{"P":planks,"C":coil,"S":steel},coil)
    recipe("diesel_generator",[" BP","SMS"],{"B":bucket,"P":piston,"S":steel,"M":motor},motor)
    recipe("wire_post",["C","P","I"],{"C":coil,"P":planks,"I":iron},coil,2)
    recipe("power_cable",["PCP"],{"P":"minecraft:paper","C":coil},coil,8)
    recipe("battery_box",[" C ","RIR","SIS"],{"C":coil,"R":redstone,"I":iron,"S":steel},coil)

    recipe("arc_furnace",[" R ","CFC","S S"],{"R":redstone,"C":coil,"F":"minecraft:blast_furnace","S":steel},coil)
    recipe("plate_press",[" P ","SMS","III"],{"P":piston,"S":steel,"M":motor,"I":iron},motor)
    recipe("vehicle_part_press",["SPS"," M ","SPS"],{"S":steel,"P":piston,"M":motor},motor)
    recipe("oil_refinery",[" B ","SMS"," F "],{"B":bucket,"S":steel,"M":motor,"F":furnace},motor)
    recipe("conveyor_belt",["III","BBB","III"],{"I":iron,"B":"#beatjapgun:conveyor_materials"},iron,16)
    recipe("belt_loader",["IHI"," R "],{"I":iron,"H":"minecraft:hopper","R":redstone},"minecraft:hopper",2)
    belt = "beatjapgun:conveyor_belt"
    recipe("sorting_belt",["C","B"],{"C":"minecraft:comparator","B":belt},belt)
    rope = "beatjapgun:steel_rope"
    recipe("steel_rope",["SSS"],{"S":steel},steel,3)
    recipe("ropeway_tower",["I I","L L"],{"I":iron,"L":"#minecraft:logs"},iron)
    recipe("ropeway_station",[" R ","IBI","I I"],{"R":rope,"B":"minecraft:barrel","I":iron},rope)


def recipes():
    industry_recipes()
    iron, copper = ("#c:ingots/"+m for m in ("iron","copper"))
    paper, planks = "minecraft:paper", "#minecraft:planks"
    recipe("workshop",["ICI","WTW","W W"],{"C":copper,"I":iron,"W":planks,"T":"minecraft:crafting_table"},iron)
    ammo_keys = {"C": copper, "N": "#c:nuggets/iron", "G": "#c:gunpowders"}
    recipe("rifle_ammo",["CGN"," GG","NGC"],ammo_keys,copper,16)
    recipe("pistol_ammo",["CG","GN","N "],ammo_keys,copper,16)
    legacy = "beatjapgun:arcade_round"
    write_recipe("rifle_ammo_from_arcade_round","minecraft:crafting_shapeless",{"ingredients":[legacy]},legacy,"rifle_ammo",1)
    recipe("pistol_ammo_from_arcade_round",["A","A"],{"A":legacy},legacy,4,result="pistol_ammo")
    recipe("extended_magazine",["CI"," L"],{"C":copper,"I":iron,"L":"minecraft:leather"},copper)
    recipe("scope",["GC"," A"],{"G":"minecraft:glass_pane","C":copper,"A":"minecraft:amethyst_shard"},"minecraft:glass_pane")
    recipe("buddy_portrait",["PY","GL"],{"P":paper,"Y":"minecraft:yellow_dye","G":"minecraft:green_dye","L":"minecraft:leather"},paper)
    recipe("calibration_screw",[" N","C "],{"N":"minecraft:iron_nugget","C":copper},copper)
    recipe("quick_release",["SN"," C"],{"S":"minecraft:string","N":"minecraft:iron_nugget","C":copper},"minecraft:string")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--tier-palettes", action="store_true",
                      help="Generate only tier textures, models, and item definitions.")
    mode.add_argument("--fitting-composite", action="store_true",
                      help="Generate only mounted fitting models and composite item definitions.")
    args = parser.parse_args()
    specs = load_specs()
    tiles = material_tiles(specs)
    g = Geometry(tiles)
    if args.fitting_composite:
        for spec in specs:
            write_gun_composite(spec, g)
        return
    if args.tier_palettes:
        write_tier_atlases()
        renderer = run_path(str(GUNS.parent / "preview_models.py"))
        for spec in specs:
            write_gun_tier(spec, g, renderer)
        write_compressed_gold_preview()
        return
    atlas(tiles)
    write_tier_atlases()
    for spec in specs:
        write_body(spec, g)
        if spec.blank:
            blank = spec.name + "_blank"
            sprite(blank, spec.blank_mark)
            if spec.registered and spec.blank_recipe is not None:
                recipe(blank, *spec.blank_recipe)
    portrait_print()
    for name, (elements, angle, size) in fitting_models(g).items():
        write_fitting(name, elements, angle, size)
    sprite("arcade_round")
    bench(g)
    recipes()
    run_path(str(GUNS.parent / "fittings_assets.py"))["write_fitting_tiers"]()


if __name__ == "__main__":
    main()
