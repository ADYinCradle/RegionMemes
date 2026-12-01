"""Generate the E1 Japanese walls, shoji, tatami and Minecraft 26.3 previews."""

import json
import os
import random
import runpy
from argparse import ArgumentParser
from dataclasses import dataclass
from pathlib import Path
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageDraw, ImageFont


MOD = Path(__file__).resolve().parents[1]
ASSETS = MOD / "src/main/resources/assets/beatjap"
PREVIEW = MOD.parent / "_preview"
NEAREST = Image.Resampling.NEAREST
SIDES = ("north", "east", "south", "west")
FRAME = ("#664431", "#866044", "#a07853", "#b08a62")
PAPER = ((224, 215, 192, 220), (233, 224, 201, 225), (241, 233, 212, 229))
CHARCOAL = ("#252321", "#342e2a", "#3d3732", "#48413a", "#554b41")
TEA = ("#493325", "#624633", "#70523e", "#805f47", "#8c6a4f")
STRAW = ("#aa9b6b", "#b3a475", "#bbae7c", "#c6b783")
HERI = ("#5d5941", "#6e694d", "#817958")


@dataclass(frozen=True)
class Spec:
    key: str
    zh: str
    en: str
    seed: int
    finish: str

    @property
    def name(self):
        return "e1_" + self.key


SUGI = (
    Spec("yakisugi_charred", "烧杉板（深焦黑）", "Yakisugi · Charred", 110, "charred"),
    Spec("yakisugi_aged", "烧杉板（旧茶褐）", "Yakisugi · Aged Brown", 111, "aged"),
    Spec("yakisugi_battened", "烧杉板（带横档）", "Yakisugi · Crossbar", 112, "battened"),
)
PLASTER = (
    Spec("shikkui_white", "漆喰白墙（纯白）", "Shikkui · White", 210, "white"),
    Spec("shikkui_wainscot", "漆喰白墙（带腰板）", "Shikkui · Wainscot", 211, "wainscot"),
    Spec("shikkui_weathered", "漆喰白墙（斑驳）", "Shikkui · Weathered", 212, "weathered"),
)
SHOJI = (
    Spec("shoji_sliding_door", "障子（推拉门）", "Shoji · Sliding Door", 310, "sliding"),
    Spec("shoji_lattice_window", "障子（格窗）", "Shoji · Lattice Window", 311, "lattice"),
    Spec("shoji_yukimi", "障子（雪见）", "Shoji · Snow Viewing", 312, "yukimi"),
)
TATAMI = (
    Spec("tatami_horizontal", "榻榻米（横）", "Tatami · Horizontal", 410, "horizontal"),
    Spec("tatami_vertical", "榻榻米（纵）", "Tatami · Vertical", 410, "vertical"),
)
SPECS = (*SUGI, *PLASTER, *SHOJI, *TATAMI)


def wood(seed, palette):
    groove, shadow, base, light, bevel = palette
    tile = Image.new("RGB", (16, 16), base)
    draw = ImageDraw.Draw(tile)
    rng = random.Random(seed)
    for left, right, field in ((0, 5, base), (5, 11, shadow), (11, 16, base)):
        draw.rectangle((left, 0, right - 1, 15), fill=field)
        draw.line((left, 0, left, 15), fill=groove)
        draw.line((right - 1, 0, right - 1, 15), fill=light)
        for _ in range(7):
            x = rng.randrange(left + 1, right - 1)
            y = rng.randrange(16)
            color = rng.choice((shadow, base, light))
            for dy in range(rng.randrange(2, 8)):
                draw.point((x, (y + dy) % 16), fill=color)
        y = rng.randrange(16)
        for dy in range(3):
            draw.point((right - 1, (y + dy) % 16), fill=bevel)
    return tile


def horizontal_rail(tile, y, palette):
    dark, shade, middle, light = palette
    draw = ImageDraw.Draw(tile)
    draw.line((0, y, 15, y), fill=light)
    draw.line((0, y + 1, 15, y + 1), fill=middle)
    draw.line((0, y + 2, 15, y + 2), fill=dark)
    for a, b in ((1, 4), (9, 12), (15, 15)):
        draw.line((a, y + 1, b, y + 1), fill=shade)


def plaster(seed, weathered=False):
    shadow, base, light = "#e8e4d9", "#edeae1", "#f1eee6"
    tile = Image.new("RGB", (16, 16), base)
    draw = ImageDraw.Draw(tile)
    rng = random.Random(seed)
    for _ in range(18):
        x, y = rng.randrange(16), rng.randrange(16)
        length = rng.choice((2, 3, 3, 4, 5))
        color = rng.choice((shadow, light))
        for dx in range(length):
            draw.point(((x + dx) % 16, y), fill=color)
        draw.point(((x + 1) % 16, (y + 1) % 16), fill=color)
    if weathered:
        # Chalky losses in the finish, with the pale undercoat showing through.
        patches = (
            ((0, 2), (2, 2), (2, 1), (5, 1), (5, 0), (8, 0), (8, 1), (10, 1),
             (10, 3), (8, 3), (8, 4), (4, 4), (4, 3), (0, 3)),
            ((0, 0), (4, 0), (4, 1), (7, 1), (7, 3), (4, 3),
             (4, 2), (2, 2), (2, 1), (0, 1)),
        )
        positions = ((rng.randrange(1, 5), rng.randrange(1, 6)),
                     (rng.randrange(8, 12), rng.randrange(9, 13)))
        for patch, (x, y) in zip(patches, positions):
            for shift in (-16, 0, 16):
                draw.polygon([(x + dx + shift, y + dy) for dx, dy in patch],
                             fill="#d9d2c4")
        draw.line((positions[0][0], 12, positions[0][0] + 2, 12), fill="#e0dacd")
    return tile


def paper_screen(spec, half=""):
    tile = Image.new("RGBA", (16, 16), PAPER[1])
    draw = ImageDraw.Draw(tile)
    dark, wood_mid, wood_light, rim = FRAME
    rng = random.Random(spec.seed + (half == "upper"))
    for _ in range(14):
        x, y = rng.randrange(1, 15), rng.randrange(1, 15)
        draw.line((x, y, min(x + rng.randrange(1, 4), 14), y),
                  fill=rng.choice((PAPER[0], PAPER[2])))

    rails = {"upper": (0, 5, 11), "lower": (1, 7, 14), "": (0, 5, 10, 14)}[half]
    bottom = spec.finish == "yukimi"
    if bottom:
        draw.rectangle((1, 10, 14, 14), fill=(197, 207, 200, 47))
        draw.line((1, 11, 14, 11), fill=(213, 221, 215, 76))
        draw.line((3, 13, 4, 12), fill=(236, 237, 224, 113))
        draw.line((12, 14, 13, 13), fill=(231, 235, 225, 93))
        rails = (0, 5, 9, 15)
        # The thicker raised sash rail meets the exposed lower glass.
        draw.line((1, 10, 14, 10), fill=dark)

    for x in (5, 10):
        last = 9 if bottom else 15
        draw.line((x, 0, x, last), fill=wood_mid)
        draw.line((x, 2, x, 4), fill=wood_light)
        draw.line((x, 7, x, 8), fill=wood_light)
    for y in rails:
        draw.line((0, y, 15, y), fill=wood_mid)
        draw.line((2, y, 4, y), fill=wood_light)
        draw.line((11, y, 13, y), fill=wood_light)

    for x in (0, 15):
        draw.line((x, 0, x, 15), fill=dark)
        draw.line((x, 2, x, 6), fill=wood_light)
        draw.line((x, 9, x, 12), fill=wood_mid)
    if half != "upper":
        draw.line((0, 15, 15, 15), fill=dark)
    else:
        draw.line((1, 0, 14, 0), fill=rim)
    if half == "lower":
        draw.rectangle((12, 2, 14, 4), fill=wood_light)
        draw.rectangle((13, 2, 14, 3), fill=dark)
        draw.point((13, 2), fill="#443228")
    return tile


def tatami(spec):
    shade, base, light, glint = STRAW
    tile = Image.new("RGB", (16, 16), base)
    draw = ImageDraw.Draw(tile)
    rng = random.Random(spec.seed)
    for y in range(1, 15):
        draw.line((0, y, 15, y), fill=(base, light, shade, light)[y % 4])
        for _ in range(4):
            x = rng.randrange(16)
            color = rng.choice((shade, base, light, glint))
            for dx in range(rng.randrange(1, 5)):
                draw.point(((x + dx) % 16, y), fill=color)
    for y, color in ((0, HERI[1]), (15, HERI[0])):
        draw.line((0, y, 15, y), fill=color)
        draw.line((3, y, 6, y), fill=HERI[2])
        draw.line((11, y, 13, y), fill=HERI[2])
    if spec.finish == "vertical":
        return tile.transpose(Image.Transpose.ROTATE_90)
    return tile


def texture(name):
    return f"beatjap:block/{name}"


def face(key, uv=(0, 0, 16, 16), **extra):
    return {"texture": "#" + key, "uv": uv, **extra}


def solid_model(side, cap=None):
    if cap is None:
        return {"parent": "minecraft:block/cube_all", "textures": {"all": texture(side)}}
    return {"parent": "minecraft:block/cube_column",
            "textures": {"side": texture(side), "end": texture(cap)}}


def flat_model(start, stop, materials, faces, **options):
    return {"parent": "minecraft:block/block", "textures": materials, **options,
            "elements": [{"from": start, "to": stop, "faces": faces}]}


def screen_model(name, z, slide=0):
    # The open leaf advances one block along the wall in a second track.
    edge = texture("e1_shoji_frame_edge")
    materials = {"particle": "#edge", "edge": edge,
                 "screen": {"sprite": texture(name), "force_translucent": True}}
    faces = {
        "north": face("screen"), "south": face("screen"),
        "east": face("edge", (0, 0, 2, 16)), "west": face("edge", (0, 0, 2, 16)),
        "up": face("edge", (2, 0, 4, 16), rotation=90),
        "down": face("edge", (2, 0, 4, 16), rotation=90),
    }
    return flat_model([slide, 0, z], [slide + 16, 16, z + 2],
                      materials, faces, ambientocclusion=False)


def mat_model(name):
    materials = {"particle": "#top", "top": texture(name), "edge": texture("e1_tatami_edge")}
    faces = {side: face("edge", (0, 15, 16, 16), cullface=side) for side in SIDES}
    faces.update(up=face("top"), down=face("edge", cullface="down"))
    return flat_model([0, 0, 0], [16, 1, 16], materials, faces)


def variant(name, yaw=0):
    model = {"model": "beatjap:block/" + name}
    if yaw:
        model["y"] = yaw
    return model


def make_assets():
    tiles, models, states, faces = {}, {}, {}, {}
    cap = "e1_yakisugi_end"
    tiles[cap] = wood(115, ("#302823", "#494039", "#57493d", "#625648", "#6c6050"))
    for spec in SUGI:
        name = spec.name
        palette = TEA if spec.finish == "aged" else CHARCOAL
        tiles[name] = wood(spec.seed, palette)
        if spec.finish == "battened":
            horizontal_rail(tiles[name], 10, ("#2b211b", "#544033", "#644f3f", "#816750"))
        models[name] = solid_model(name, cap if spec.finish != "aged" else name + "_end")
        if spec.finish == "aged":
            tiles[name + "_end"] = wood(116, ("#47342a", "#6d533e", "#7b5d46", "#87694f", "#987957"))
        states[name] = {"": variant(name)}
        faces[name] = [tiles[name]]

    for spec in PLASTER:
        name = spec.name
        tile = plaster(spec.seed, spec.finish == "weathered")
        tiles[name] = tile
        models[name] = solid_model(name)
        states[name] = {"": variant(name)}
        faces[name] = [tile]
        if spec.finish == "wainscot":
            boards = wood(111, TEA)
            tile.paste(boards.crop((0, 8, 16, 16)), (0, 8))
            horizontal_rail(tile, 7, ("#513a2b", "#684c37", "#846447", "#ac8662"))
            models[name] = solid_model(name, PLASTER[0].name)
        if spec.finish != "wainscot":
            alternatives = [variant(name)]
            for index in (2, 3):
                alt = f"{name}_{index}"
                tiles[alt] = plaster(spec.seed + 10 * index, spec.finish == "weathered")
                models[alt] = solid_model(alt)
                alternatives.append(variant(alt))
                faces[name].append(tiles[alt])
            states[name] = {"": alternatives}

    frame_edge = Image.new("RGB", (16, 16), FRAME[1])
    draw = ImageDraw.Draw(frame_edge)
    draw.line((0, 0, 0, 15), fill=FRAME[0])
    draw.line((2, 0, 2, 15), fill=FRAME[2])
    draw.line((1, 3, 1, 8), fill=FRAME[2])
    tiles["e1_shoji_frame_edge"] = frame_edge
    for spec in SHOJI:
        name = spec.name
        if spec.finish == "sliding":
            leaf = Image.new("RGBA", (16, 32))
            for half, y in (("upper", 0), ("lower", 16)):
                piece = f"{name}_{half}"
                tiles[piece] = paper_screen(spec, half)
                leaf.paste(tiles[piece], (0, y))
                models[piece] = screen_model(piece, z=7)
                models[piece + "_open"] = screen_model(piece, z=9, slide=16)
            faces[name] = [leaf]
            states[name] = {
                f"facing={direction},half={half},open={opened}": variant(
                    f"{name}_{half}{'_open' if opened == 'true' else ''}", 90 * yaw)
                for yaw, direction in enumerate(SIDES)
                for half in ("lower", "upper")
                for opened in ("false", "true")
            }
        else:
            tiles[name] = paper_screen(spec)
            models[name] = screen_model(name, z=1)
            states[name] = {f"facing={direction}": variant(name, 90 * yaw)
                            for yaw, direction in enumerate(SIDES)}
            faces[name] = [tiles[name]]

    edge = Image.new("RGB", (16, 16), "#a8996d")
    draw = ImageDraw.Draw(edge)
    for x in range(0, 16, 4):
        draw.line((x, 15, x + 1, 15), fill="#95855b")
    tiles["e1_tatami_edge"] = edge
    for spec in TATAMI:
        name = spec.name
        tiles[name] = tatami(spec)
        models[name] = mat_model(name)
        states[name] = {"": variant(name)}
        faces[name] = [tiles[name]]
    return tiles, models, states, faces


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")


def save_image(path, tile):
    path.parent.mkdir(parents=True, exist_ok=True)
    tile.save(path)


def write_assets(tiles, models, states, icons):
    for name, tile in tiles.items():
        save_image(ASSETS / "textures/block" / f"{name}.png", tile)
    for name, model in models.items():
        write_json(ASSETS / "models/block" / f"{name}.json", model)
    for spec in SPECS:
        name = spec.name
        write_json(ASSETS / "blockstates" / f"{name}.json", {"variants": states[name]})
        write_json(ASSETS / "items" / f"{name}.json",
                   {"model": {"type": "minecraft:model", "model": f"beatjap:item/{name}"}})
        write_json(ASSETS / "models/item" / f"{name}.json",
                   {"parent": "minecraft:item/generated",
                    "textures": {"layer0": f"beatjap:item/{name}"}})
        save_image(ASSETS / "textures/item" / f"{name}.png", icons[name])
    write_json(MOD.parent / "_lang_fragment.json", {
        "zh_cn": {f"block.beatjap.{spec.name}": spec.zh for spec in SPECS},
        "en_us": {f"block.beatjap.{spec.name}": spec.en for spec in SPECS},
    })


# Reuse the existing Pillow scene renderer. run_path works under python -I.
_renderer = runpy.run_path(str(MOD / "tools/farm_door_assets.py"))
Stage = _renderer["Stage"]
Face = _renderer["Face"]
FACE_LIGHT = _renderer["FACE_LIGHT"]
face_corners = _renderer["face_corners"]
render = _renderer["render"]
vanilla_image = _renderer["vanilla_image"]
load_scene_tiles = _renderer["load_scene_tiles"]
steve = _renderer["steve"]
paste_sprite = _renderer["paste_sprite"]


def place(stage, use, position):
    model = stage.models[use["model"].rsplit("/", 1)[-1]]
    materials = model["textures"]
    origin = tuple(coordinate * 16 for coordinate in position)
    turns = use.get("y", 0) // 90
    if "elements" not in model:
        side = stage.tiles[(materials.get("side") or materials["all"]).rsplit("/", 1)[-1]]
        end = stage.tiles[materials["end"].rsplit("/", 1)[-1]] if "end" in materials else side
        textures = dict.fromkeys(SIDES, side) | {"up": end, "down": end}
        stage.box(*position, 1, 1, 1, textures)
        return
    for element in model["elements"]:
        corners = face_corners(element["from"], element["to"])
        for side, surface in element["faces"].items():
            resource = materials[surface["texture"][1:]]
            if isinstance(resource, dict):
                resource = resource["sprite"]
            sprite = stage.tiles[resource.rsplit("/", 1)[-1]]
            vertices = []
            for x, y, z in corners[side]:
                for _ in range(turns):
                    x, z = 16 - z, x
                vertices.append((x + origin[0], y + origin[1], z + origin[2]))
            lit_side = SIDES[(SIDES.index(side) + turns) % 4] if side in SIDES else side
            stage.faces.append(Face(tuple(vertices), sprite, FACE_LIGHT[lit_side],
                                    surface["uv"], surface.get("rotation", 0)))


def place_door(stage, states, position, facing="north", opened=False):
    x, y, z = position
    options = states[SHOJI[0].name]
    for dy, half in enumerate(("lower", "upper")):
        use = options[f"facing={facing},half={half},open={str(opened).lower()}"]
        place(stage, use, (x, y + dy, z))


def block_icon(jar, models, tiles, spec):
    stage = Stage(jar, models, {}, tiles)
    place(stage, variant(spec.name), (0, 0, 0))
    key = (255, 0, 255)
    angled = render(stage, (72, 72), key, yaw=45, pitch=30)
    alpha = ImageChops.difference(angled, Image.new("RGB", angled.size, key)).convert("L")
    alpha = alpha.point(lambda value: 255 if value else 0)
    sprite = angled.convert("RGBA")
    sprite.putalpha(alpha)
    sprite = sprite.crop(alpha.getbbox())
    sprite.thumbnail((14, 14), NEAREST)
    icon = Image.new("RGBA", (16, 16))
    icon.paste(sprite, ((16 - sprite.width) // 2, (16 - sprite.height) // 2))
    return icon


def screen_icon(spec):
    sprite = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(sprite)
    dark, middle, light, rim = FRAME
    if spec.finish == "sliding":
        bounds = (4, 0, 11, 15)
        draw.rectangle(bounds, fill=dark)
        for y0, y1 in ((1, 2), (4, 5), (7, 8), (10, 11), (13, 14)):
            draw.rectangle((5, y0, 10, y1), fill=PAPER[2])
            draw.line((5, y1, 10, y1), fill=PAPER[1])
        draw.line((7, 1, 7, 14), fill=middle)
        draw.line((4, 1, 4, 14), fill=middle)
        draw.line((4, 0, 11, 0), fill=light)
        draw.point((10, 9), fill="#4a3327")
    else:
        draw.rectangle((1, 2, 14, 13), fill=dark)
        draw.line((1, 2, 14, 2), fill=rim)
        draw.line((1, 3, 1, 12), fill=light)
        for y0, y1 in ((3, 5), (7, 8), (10, 12)):
            for x0, x1 in ((2, 4), (6, 9), (11, 13)):
                draw.rectangle((x0, y0, x1, y1), fill=PAPER[2])
                draw.line((x0, y1, x1, y1), fill=PAPER[0])
        if spec.finish == "yukimi":
            draw.rectangle((2, 10, 13, 12), fill=(203, 218, 210, 95))
            draw.line((3, 12, 4, 11), fill=(237, 243, 226, 169))
            draw.point((11, 11), fill=(237, 243, 226, 150))
    return sprite


def mat_icon(tile, vertical):
    sprite = Image.new("RGBA", (16, 16))
    sprite.paste(tile.resize((14, 8), NEAREST), (1, 4))
    draw = ImageDraw.Draw(sprite)
    draw.line((1, 4, 14, 4), fill=HERI[1])
    draw.line((1, 11, 14, 11), fill=HERI[0])
    draw.line((1, 12, 14, 12), fill=STRAW[0])
    draw.line((1, 5, 1, 10), fill=STRAW[2])
    if vertical:
        return sprite.transpose(Image.Transpose.ROTATE_90)
    return sprite


def tile_grid(sprites):
    width, height = sprites[0].size
    quilt = Image.new("RGBA", (width * 3, height * 3))
    order = ((0, 1, 2), (2, 0, 1), (1, 2, 0))
    for y, row in enumerate(order):
        for x, index in enumerate(row):
            quilt.paste(sprites[index % len(sprites)], (x * width, y * height))
    return quilt


def contact_sheet(jar, models, states, tiles, faces, icons):
    backdrop, card, slate, edge = "#242321", "#302e2a", "#57584f", "#4b4840"
    ink, muted = "#f4ebd9", "#c1bbaa"
    sheet = Image.new("RGB", (1228, 1123), backdrop)
    draw = ImageDraw.Draw(sheet)
    title, label, small = (ImageFont.load_default(size=size) for size in (31, 19, 13))
    draw.text((20, 16), "E1 / Japanese walls, shoji & tatami", font=title, fill=ink)
    draw.text((22, 52), "Beatjap  /  Minecraft 26.3", font=small, fill=muted)
    display_tiles = dict(tiles, plinth=Image.new("RGBA", (16, 16), "#656258"))

    for index, spec in enumerate(SPECS):
        name = spec.name
        x, y = 20 + index % 3 * 398, 80 + index // 3 * 256
        draw.rectangle((x, y, x + 389, y + 247), fill=card, outline=edge)
        draw.text((x + 12, y + 11), spec.en, font=label, fill=ink)
        for dx, label_text in ((12, "3 x 3"), (168, "45°"), (322, "Inventory")):
            draw.text((x + dx, y + 40), label_text, font=small, fill=muted)

        grid = tile_grid(faces[name])
        w, h = (96, 192) if spec.finish == "sliding" else (144, 144)
        top = y + 56 + (192 - h) // 2
        draw.rectangle((x + 12, top, x + 12 + w - 1, top + h - 1), fill=slate)
        paste_sprite(sheet, grid, (x + 12, top), (w, h))
        angled = Stage(jar, models, states, display_tiles)
        if spec in (*SHOJI, *TATAMI):
            angled.box(0, -0.125, 0, 1, 0.125, 1, "plinth")
        if spec.finish == "sliding":
            place_door(angled, states, (0, 0, 0))
        else:
            use = states[name]["facing=south"] if spec in SHOJI else variant(name)
            place(angled, use, (0, 0, 0))
        size = (150, 184) if spec.finish == "sliding" else (150, 148)
        sheet.paste(render(angled, size, card), (x + 160, y + 56 + (192 - size[1]) // 2))
        draw.rectangle((x + 322, y + 119, x + 369, y + 166), fill=slate, outline=edge)
        paste_sprite(sheet, icons[name], (x + 322, y + 119), (48, 48))

    x, y = 816, 848
    draw.rectangle((x, y, x + 389, y + 247), fill=card, outline=edge)
    draw.text((x + 12, y + 11), "Shoji · Sliding Track", font=label, fill=ink)
    for dx, opened, caption in ((12, False, "Closed"), (203, True, "Slid open")):
        draw.text((x + dx, y + 40), caption, font=small, fill=muted)
        stage = Stage(jar, models, states, display_tiles)
        for column in (0, 1):
            stage.box(column, -0.125, 0, 1, 0.125, 1, "plinth")
        place_door(stage, states, (0, 0, 0), opened=opened)
        place_door(stage, states, (1, 0, 0))
        sheet.paste(render(stage, (171, 173), card, yaw=35), (x + dx, y + 62))
    sheet.save(PREVIEW / "gap_e1.png")


def room_scene(jar, models, states, tiles):
    stage = Stage(jar, models, states, load_scene_tiles(jar, tiles))
    for name in ("smooth_stone", "smooth_stone_slab_side", "stripped_spruce_log",
                 "stripped_spruce_log_top"):
        stage.tiles[name] = vanilla_image(jar, f"block/{name}")
    grass = dict.fromkeys(SIDES, stage.tiles["grass_block_side"])
    grass.update(up=stage.tiles["grass_block_top"], down=stage.tiles["dirt"])
    for x in range(-1, 11):
        for z in range(-3, 6):
            path = z in (4, 5) and 5 <= x <= 9
            ground = "stone_bricks" if path else grass
            stage.box(x, -0.5, z, 1, 0.5, 1, ground, side_uv=(0, 0, 16, 8))

    # Stone foundation, spruce sill and the exposed room floor.
    for x in range(9):
        for z in range(-2, 1):
            stage.box(x, 0, z, 1, 0.5, 1, "stone_bricks", side_uv=(0, 0, 16, 8))
    for x in range(6):
        for z in range(1, 4):
            stage.box(x, 0, z, 1, 0.375, 1, "stone_bricks", side_uv=(0, 2, 16, 8))
            stage.box(x, 0.375, z, 1, 0.125, 1, "spruce_planks", side_uv=(0, 0, 16, 2))
    for x in range(1, 5):
        for z in range(1, 4):
            mat = TATAMI[1] if x >= 3 and z < 3 else TATAMI[0]
            place(stage, variant(mat.name), (x, 0.5, z))

    lower = (SUGI[2], SUGI[2], SUGI[0], None, None, PLASTER[1],
             PLASTER[1], PLASTER[1], SUGI[1])
    middle = (SHOJI[1], SHOJI[1], PLASTER[0], None, None, PLASTER[0],
              SHOJI[2], SHOJI[2], PLASTER[2])
    for y, row in ((0.5, lower), (1.5, middle)):
        for x, spec in enumerate(row):
            if spec:
                use = states[spec.name]["facing=south"] if spec in SHOJI else variant(spec.name)
                place(stage, use, (x, y, 0))
    for x in (3, 4):
        place_door(stage, states, (x, 0.5, 0))
    for x in range(9):
        top = PLASTER[2] if x == 8 else PLASTER[0]
        place(stage, variant(top.name), (x, 2.5, 0))
        for y in (0.5, 1.5, 2.5):
            stage.box(x, y, -2, 1, 1, 1, "spruce_planks")
    for x, material in ((0, SUGI[0]), (8, SUGI[1])):
        for y in (0.5, 1.5, 2.5):
            place(stage, variant(material.name), (x, y, -1))

    timber = dict.fromkeys(SIDES, stage.tiles["stripped_spruce_log"])
    timber.update(up=stage.tiles["stripped_spruce_log_top"],
                  down=stage.tiles["stripped_spruce_log_top"])
    for x in (0, 3, 6, 9):
        stage.box(x - 0.125, 0.5, 0.75, 0.25, 3, 0.375, timber, side_uv=(5, 0, 9, 16))
    for x in range(9):
        stage.box(x, 2.375, 0.75, 1, 0.125, 0.375, "spruce_planks", side_uv=(0, 0, 16, 2))
        stage.box(x, 3.375, 0.75, 1, 0.25, 0.375, "spruce_planks", side_uv=(0, 0, 16, 4))

    # Vanilla deepslate courses give the wall a roof for scale without expanding E1.
    roof_courses = ((-2.375, 3.5, 1), (-1.375, 4, 1), (-0.375, 4.5, 0.5),
                    (0.125, 4, 1), (1.125, 3.5, 0.5))
    rng = random.Random(129)
    for z, y, span in roof_courses:
        for column in range(10):
            tile = "cracked_deepslate_tiles" if rng.randrange(8) == 0 else "deepslate_tiles"
            stage.box(column - 0.5, y, z, 1, 0.5, span, tile, side_uv=(0, 0, 16, 8))
    for x in (0, 8):
        stage.box(x, 3.5, -1.375, 1, 0.5, 2.5, "spruce_planks", side_uv=(0, 0, 16, 8))
        stage.box(x, 4, -0.375, 1, 0.5, 0.5, "spruce_planks", side_uv=(0, 0, 16, 8))

    for x, z in ((4, 4), (5, 4), (8, 3)):
        stage.box(x, 0, z, 1, 0.25, 0.625, "smooth_stone_slab_side",
                  top="smooth_stone", side_uv=(0, 8, 16, 12))
    for x, z, height in ((-0.75, 0.5, 0.75), (-0.65, 1.15, 0.5),
                         (9.35, -0.6, 0.875), (9.55, 0.25, 0.625)):
        stage.box(x, 0, z, 0.625, height, 0.625, "oak_leaves")
    steve(stage, 7.4, 3.8)
    return stage


def scene_preview(jar, models, states, tiles):
    backdrop, ink, muted = "#e9e6da", "#35362e", "#625e51"
    sheet = Image.new("RGB", (1336, 870), backdrop)
    stage = room_scene(jar, models, states, tiles)
    sheet.paste(render(stage, (1280, 664), backdrop, yaw=27, pitch=29), (28, 83))
    draw = ImageDraw.Draw(sheet)
    title, subtitle, small = (ImageFont.load_default(size=size) for size in (32, 16, 14))
    draw.text((32, 21), "Shoji & tatami room", font=title, fill=ink)
    draw.text((33, 62), "Yakisugi siding, shikkui panels and a stone foundation", font=subtitle, fill=muted)
    draw.line((32, 761, 1304, 761), fill="#cbc5b4")
    draw.text((32, 783), "Minecraft 26.3 references", font=small, fill=muted)
    for x, sprite, name in ((251, "stone_bricks", "Stone Bricks"),
                            (458, "spruce_planks", "Spruce Planks"),
                            (665, "deepslate_tiles", "Deepslate Tiles"),
                            (872, "smooth_stone", "Smooth Stone"),
                            (1079, "grass_block_top", "Grass Block")):
        paste_sprite(sheet, stage.tiles[sprite], (x, 781), (48, 48))
        draw.text((x + 59, 794), name, font=small, fill=ink)
    sheet.save(PREVIEW / "gap_e1_scene.png")


def main(client_jar):
    tiles, models, states, faces = make_assets()
    rgba = {name: tile.convert("RGBA") for name, tile in tiles.items()}
    with ZipFile(client_jar) as jar:
        icons = {spec.name: block_icon(jar, models, rgba, spec) for spec in (*SUGI, *PLASTER)}
        icons.update({spec.name: screen_icon(spec) for spec in SHOJI})
        icons.update({spec.name: mat_icon(tiles[TATAMI[0].name], spec.finish == "vertical")
                      for spec in TATAMI})
        write_assets(tiles, models, states, icons)
        PREVIEW.mkdir(exist_ok=True)
        contact_sheet(jar, models, states, rgba, faces, icons)
        scene_preview(jar, models, states, rgba)


if __name__ == "__main__":
    gradle_cache = Path(os.environ.get("GRADLE_USER_HOME", Path.home() / ".gradle")) / "caches"
    default_jar = gradle_cache / "neoformruntime/artifacts/minecraft_26.3_client.jar"
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=default_jar, help="Minecraft 26.3 client jar")
    main(parser.parse_args().client_jar)
