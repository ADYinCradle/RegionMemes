"""Generate the two arsenal worker profession layers and a five-biome preview.

Run from the worktree with Python 3.10 and Pillow 12:
    python -I beatjapgun/tools/arsenal_worker_assets.py
Use --client-jar if Minecraft 26.3 is cached outside the default Gradle home.
"""

import argparse
import json
import math
from dataclasses import replace
from io import BytesIO
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
TEXTURES = ROOT / "beatjapgun/src/main/resources/assets/beatjapgun/textures/entity"
CLIENT_JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
PREVIEW = ROOT / "_preview/gi-a4-worker-skin.png"
WORKER = "arsenal_worker"
ENTITIES = ("villager", "zombie_villager")
BIOMES = ("plains", "desert", "savanna", "snow", "taiga")

PILOT = run_path(str(ROOT / "beatjap/tools/skin_pilot.py"))
CUBES = {
    "head": (0, 0, 8, 10, 8),
    "hat": (32, 0, 8, 10, 8),
    "rim": (30, 47, 16, 16, 1),
    "nose": (24, 0, 2, 4, 2),
    "body": (16, 20, 8, 12, 6),
    "jacket": (0, 38, 8, 20, 6),
    "arm": (44, 22, 4, 8, 4),
    "zombie_arm": (44, 22, 4, 12, 4),
    "folded_arms": (40, 38, 8, 4, 4),
    "leg": (0, 22, 4, 12, 4),
}
UV = {name: PILOT["cube_uv"](*layout) for name, layout in CUBES.items()}

# Canvas, scuffed leather, webbing and reinforced sleeve covers. Every
# highlight or crease is placed in a fixed grid, with no randomized pixels.
COLORS = {
    "H": "#71838a", "h": "#687b82", "c": "#576b72", "s": "#465960", "d": "#39484f",
    "L": "#a78763", "l": "#906d4d", "m": "#78583f", "b": "#624532", "B": "#49372c",
    "T": "#816c53", "t": "#655440", "r": "#ab946e",
    "Q": "#797c71", "q": "#656b61", "o": "#52584f", "O": "#41483f",
}
ZOMBIE_COLORS = COLORS | {
    "H": "#727c73", "h": "#68776d", "c": "#58685d", "s": "#4b594f", "d": "#3d4a40",
    "L": "#928161", "l": "#806d51", "m": "#6f5c45", "b": "#564635", "B": "#463a2f",
    "T": "#75694f", "t": "#5e5542", "r": "#998b6c",
    "Q": "#737668", "q": "#5c6457", "o": "#4e5548", "O": "#3d463c",
}

FRONT = """
    Htc..stc
    Htc..stc
    hTcscssc
    hTcssTss
    cTLLlTss
    cLLllmBs
    cLllmmBs
    cLllmmBs
    cLlmmbBs
    tTrTTTtt
    lLlmmbbB
    lLmmmmmB
    llmmmlmB
    lmmlmlmB
    lLTTmlmB
    lllmlmbB
    lmmbmmbB
    blmmbbbB
    .bBBBBb.
"""
BACK = """
    HTccccth
    HLhccTtc
    hLTcTtcc
    hhLTtscc
    hhcltssc
    hclTtssc
    hcTcttsc
    cTcscTtc
    cTcssstc
    ttTTTTtt
    sscTtsss
    scTTttss
    sccsTtss
    sccsstss
    dcsssdsd
    dss..dsd
"""
RIGHT = """
    HHHhcc
    Hhhccc
    hhcccc
    hccssc
    hccssT
    ccsssc
    ccsssc
    cssscc
    cssssd
    tTTTTt
    sccsmb
    scssmb
    scssmb
    scsdmb
    dcsdmb
    .s.dmb
    ....mb
    ....mb
    .....b
"""
LEFT = """
    cchhhh
    cccchh
    sccccc
    sscccs
    sssscs
    cscscs
    cscscs
    cssscs
    dssscs
    ttTTtt
    bmscss
    bmscss
    bmscss
    bmscsd
    bmscsd
    bmds..
    bm....
    bm....
    B.....
"""
SHOULDER = """
    Hhhs
    hhcs
    hccs
    cscs
    Qqqo
    qqoo
    qoqO
    OooO
"""
FOLDED = {
    "top": "oQq..qoo Qqq..qqo qo....oo oO....oO",
    "front": "Qqo..qqO qq....qO oQ....oO OO....OO",
    "back": "oqo..qoo qo....qO qo....oO OO....OO",
    "bottom": "oo....oo oO....oO OO....OO OO....OO",
}


def paint(image, part, side, grid, colors, at=(0, 0)):
    """Paint a named UV face from rows of palette keys. A dot is transparent."""
    rows = grid.split()
    width, height = len(rows[0]), len(rows)
    x0, y0, x1, y1 = UV[part][side]
    x, y = x0 + at[0], y0 + at[1]
    if any(len(row) != width for row in rows) or x < x0 or y < y0 or x + width > x1 or y + height > y1:
        raise ValueError(f"Invalid grid for {part}/{side}: {width}x{height} at {at}")
    tile = Image.new("RGBA", (width, height))
    tile.putdata([colors[key] for row in rows for key in row])
    image.paste(tile, (x, y))


def profession_layer(zombie):
    image = Image.new("RGBA", (64, 64))
    palette = ZOMBIE_COLORS if zombie else COLORS
    colors = {key: (*bytes.fromhex(value[1:]), 255) for key, value in palette.items()}
    colors["."] = (0, 0, 0, 0)
    for side, grid in (("front", FRONT), ("back", BACK), ("right", RIGHT), ("left", LEFT)):
        paint(image, "jacket", side, grid, colors)
    paint(image, "jacket", "top", """
        hT...Tch hT...Tcc hcc..csc hcc..csc
        hT...Tsc hT...Tcc
    """, colors)

    arm = "zombie_arm" if zombie else "arm"
    paint(image, arm, "top", "HHhc Hhcc hccs ccss", colors)
    for side in ("front", "back", "right", "left"):
        paint(image, arm, side, SHOULDER, colors)

    if zombie:
        # Loose seams reveal the original biome fabric, and the hands stay green.
        paint(image, arm, "right", "c.s ccs", colors, (1, 2))
        paint(image, arm, "front", "Qqo qOo", colors, (0, 7))
        paint(image, arm, "left", "qoo q.O", colors, (0, 7))
        paint(image, arm, "back", "qoO oOO", colors, (0, 7))
        paint(image, "jacket", "front", "L..m L.bB lmBB", colors, (0, 15))
        paint(image, "jacket", "front", "mb.. bB.. B...", colors, (4, 16))
        paint(image, "jacket", "right", "s..m .s.b ...B", colors, (1, 13))
        paint(image, "jacket", "back", "c.T c.s .ss", colors, (2, 10))
    else:
        # The joined crosspiece is unique to the live villager's folded arms.
        for side, grid in FOLDED.items():
            paint(image, "folded_arms", side, grid, colors)
    return image


def vanilla_texture(jar, entity, name):
    path = f"assets/minecraft/textures/entity/{entity}/{name}.png"
    with Image.open(BytesIO(jar.read(path))) as source:
        if source.size != (64, 64):
            raise ValueError(f"Expected Minecraft 26.3 64x64 UVs: {path} is {source.size}")
        return source.convert("RGBA")


def box(atlas, part, origin, inflate=0, mirror=False, pivot=None, pitch=0):
    rects = UV[part]
    swap = {"right": "left", "left": "right"}
    if mirror:
        rects = {side: rects[swap.get(side, side)] for side in rects}
    for face in PILOT["cube_faces"](origin, CUBES[part][2:], atlas, rects, inflate):
        if mirror:
            face = replace(face, texture=face.texture.transpose(Image.Transpose.FLIP_LEFT_RIGHT))
        if pitch:
            points = tuple(PILOT["rotate_point"](p, pivot, (pitch, 0, 0)) for p in face.corners)
            face = replace(face, corners=points)
        yield face


def worker_faces(atlas, zombie):
    # Adult VillagerModel#createBodyModel and ZombieVillagerModel#createBodyLayer
    # from the 26.3 client, with +Y up and feet at Y=0 for the skin-pilot renderer.
    yield from box(atlas, "head", (-4, 24, -4))
    yield from box(atlas, "hat", (-4, 24, -4), inflate=0.5 if zombie else 0.51)
    yield from box(atlas, "rim", (-8, 16, -6), pivot=(0, 24, 0), pitch=90)
    yield from box(atlas, "nose", (-1, 23, -6))
    yield from box(atlas, "body", (-4, 12, -3))
    yield from box(atlas, "jacket", (-4, 4, -3), inflate=0.05 if zombie else 0.5)
    yield from box(atlas, "leg", (-4, 0, -2))
    yield from box(atlas, "leg", (0, 0, -2), mirror=True)
    if zombie:
        yield from box(atlas, "zombie_arm", (-8, 12, -2), pivot=(-5, 22, 0), pitch=80)
        yield from box(atlas, "zombie_arm", (4, 12, -2), mirror=True, pivot=(5, 22, 0), pitch=80)
    else:
        folded = {"pivot": (0, 21, -1), "pitch": math.degrees(0.75)}
        yield from box(atlas, "arm", (-8, 15, -3), **folded)
        yield from box(atlas, "arm", (4, 15, -3), mirror=True, **folded)
        yield from box(atlas, "folded_arms", (-4, 15, -3), **folded)


def preview_sheet(jar, layers):
    width, height = 150, 164
    left, top, gap = 140, 109, 8
    section = 34
    size = (left + 5 * (width + gap) + 16, top + 6 * (height + gap) + section + 14)
    sheet = Image.new("RGB", size, "#242927")
    draw = ImageDraw.Draw(sheet)
    heading = ImageFont.load_default(size=31)
    caption = ImageFont.load_default(size=15)
    small = ImageFont.load_default(size=13)
    draw.text((21, 14), "Arsenal Worker", font=heading, fill="#f4eddd")
    draw.text((22, 55), "Minecraft 26.3   /   Five biome layers with the vanilla novice badge",
              font=caption, fill="#c9c3b3")
    cards = ("#e1ddd0", "#e8dccc", "#ded9c6", "#dbe3e3", "#d4ddd4")
    for col, biome in enumerate(BIOMES):
        x = left + col * (width + gap)
        draw.text((x + width // 2, 88), biome.title(), font=caption,
                  fill="#f4eddd", anchor="mm")

    views = (("Front", 0, 0), ("Back", 180, 0), ("45°", 45, 10))
    for variant, (entity, profession) in enumerate(layers.items()):
        y0 = top + variant * (3 * (height + gap) + section)
        title = ("Villager", "Zombie villager")[variant]
        draw.text((22, y0 + 12), title, font=caption, fill="#f4eddd")
        base = vanilla_texture(jar, entity, entity)
        badge = vanilla_texture(jar, entity, "profession_level/stone")
        for col, biome in enumerate(BIOMES):
            # The profession leaves the head clear, so vanilla keeps biome hats.
            atlas = Image.alpha_composite(base, vanilla_texture(jar, entity, f"type/{biome}"))
            atlas.alpha_composite(profession)
            atlas.alpha_composite(badge)
            faces = list(worker_faces(atlas, zombie=variant == 1))
            for row, (view, yaw, pitch) in enumerate(views):
                x, y = left + col * (width + gap), y0 + row * (height + gap)
                draw.rounded_rectangle((x, y, x + width - 1, y + height - 1),
                                       radius=8, fill=cards[col])
                draw.ellipse((x + 50, y + 144, x + 100, y + 153), fill="#b9b8aa")
                camera = PILOT["Camera"](yaw, pitch, 3.9, (width / 2, 148))
                render = PILOT["render"](faces, (width, height), camera)
                sheet.paste(render, (x, y), render)
                if col == 0:
                    draw.text((22, y + height // 2), view, font=small, fill="#c9c3b3")
    return sheet


def write_language_fragment():
    path = ROOT / "_lang_fragment.json"
    fragment = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    key = "entity.beatjapgun.villager.arsenal_worker"
    for language, value in (("zh_cn", "兵工匠"), ("en_us", "Arsenal Worker")):
        fragment.setdefault(language, {})[key] = value
    path.write_text(json.dumps(fragment, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client-jar", type=Path, default=CLIENT_JAR)
    args = parser.parse_args()
    if not args.client_jar.is_file():
        parser.error(f"Minecraft 26.3 client JAR not found: {args.client_jar}")

    layers = {entity: profession_layer(zombie=entity == "zombie_villager") for entity in ENTITIES}
    with ZipFile(args.client_jar) as jar:
        sheet = preview_sheet(jar, layers)
    for entity, layer in layers.items():
        path = TEXTURES / entity / "profession" / f"{WORKER}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        layer.save(path)
    write_language_fragment()
    PREVIEW.parent.mkdir(exist_ok=True)
    sheet.save(PREVIEW)
    print(f"Generated {len(layers)} profession layers, language fragment and {PREVIEW.name}.")


if __name__ == "__main__":
    main()
