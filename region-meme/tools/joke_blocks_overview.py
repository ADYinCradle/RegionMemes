"""Render the four joke blocks beside their pre-pilot assets and vanilla furniture."""

import json
import os
import subprocess
from argparse import ArgumentParser
from functools import cache
from io import BytesIO
from pathlib import Path
from runpy import run_path
from zipfile import ZipFile

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFont


COMMON = run_path(str(Path(__file__).with_name("joke_block_common.py")))
ROOT = COMMON["ROOT"]
ASSET_ROOTS = {
    "regional_memes": "region-meme/common/src/main/resources",
    "beatjap": "beatjap/src/main/resources",
}
NAMES = (
    ("regional_memes", "shandong_head_table"),
    ("beatjap", "generalissimo_telegraph"),
    ("regional_memes", "chengdu_double_bedroll"),
    ("beatjap", "gyokuon_radio"),
)
PRE_PILOT = "082c50b"
JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_26.3_client.jar"
OUTPUT = ROOT / "_preview/joke_blocks_overview.png"
NEAREST = Image.Resampling.NEAREST
WORLD_ANGLES = (35, 135, 0)


class Assets:
    def __init__(self, jar, revision=None):
        self.jar = jar
        self.revision = revision

    @cache
    def read(self, namespace, path):
        relative = f"assets/{namespace}/{path}"
        if namespace == "minecraft":
            return self.jar.read(relative)
        relative = f"{ASSET_ROOTS[namespace]}/{relative}"
        if self.revision:
            return subprocess.check_output(["git", "show", f"{self.revision}:{relative}"], cwd=ROOT)
        return (ROOT / relative).read_bytes()

    @cache
    def texture(self, namespace, path):
        return Image.open(BytesIO(self.read(namespace, f"textures/{path}.png"))).convert("RGBA")

    @cache
    def model(self, namespace, path):
        model = json.loads(self.read(namespace, f"models/{path}.json"))
        parent = {}
        if "parent" in model:
            parent_ns, parent_path = qualify(namespace, model["parent"])
            parent = self.model(parent_ns, parent_path)
        return {**parent, **model, "textures": {**parent.get("textures", {}), **model.get("textures", {})}}

    @cache
    def surface(self, namespace, path, uv, side, rotation):
        return face_tile(self.texture(namespace, path), uv, side, rotation)

    def faces(self, namespace, path, offset=(0, 0, 0)):
        model = self.model(namespace, path)
        faces = []
        for part in model["elements"]:
            points = COMMON["face_points"](part)
            for side, face in part["faces"].items():
                texture = face["texture"]
                while texture.startswith("#"):
                    texture = model["textures"][texture[1:]]
                texture_ns, texture_path = qualify(namespace, texture)
                tile = self.surface(texture_ns, texture_path, tuple(face.get("uv", (0, 0, 16, 16))),
                                    side, face.get("rotation", 0))
                faces.append((move(points[side], offset), tile))
        return faces


def qualify(namespace, path):
    return tuple(path.split(":", 1)) if ":" in path else (namespace, path)


def shade(tile, side):
    return ImageEnhance.Brightness(tile).enhance(COMMON["FACE_LIGHT"][side])


def face_tile(image, uv, side, rotation):
    u0, v0, u1, v1 = uv
    left, right = sorted((round(u0 * image.width / 16), round(u1 * image.width / 16)))
    top, bottom = sorted((round(v0 * image.height / 16), round(v1 * image.height / 16)))
    tile = image.crop((left, top, right, bottom))
    if u1 < u0:
        tile = tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if v1 < v0:
        tile = tile.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    if rotation:
        tile = tile.rotate(-rotation, expand=True)
    return shade(tile, side)


def move(points, offset):
    return tuple(tuple(a + b for a, b in zip(point, offset)) for point in points)


def visible_faces(faces, angles):
    project = COMMON["projection"](angles)
    visible = []
    for points, tile in faces:
        a, b, c = map(project, points)
        area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if area > 0:
            visible.append(((a, b, c), tile))
    return visible


def bounds(faces):
    points = []
    for (a, b, c), _ in faces:
        points.extend((a, b, c, tuple(bv + cv - av for av, bv, cv in zip(a, b, c))))
    return COMMON["extent"](points)


def screen(point, size, scale, center):
    x, y, z = point
    return ((x - center[0]) * scale + size[0] / 2,
            (y - center[1]) * scale + size[1] / 2, z)


def render(faces, size, scale, center):
    rasterize = COMMON["renderer"]()["rasterize"]
    depth = [float("-inf")] * (size[0] * size[1])
    image = Image.new("RGBA", size)
    for points, tile in faces:
        rasterize(image, depth, tuple(screen(p, size, scale, center) for p in points), tile)
    return image


def world_faces(assets, namespace, name, offset=(0, 0, 0)):
    parts = assets.faces(namespace, f"block/{name}", offset)
    if name == "shandong_head_table" and assets.revision is None:
        x, y, z = offset
        parts += assets.faces(namespace, "block/shandong_head_table_chair", (x, y, z + 16))
    return parts


def steve(assets, offset):
    skin = assets.texture("minecraft", "entity/player/wide/steve")
    boxes = (
        ((4, 24, 4), (12, 32, 12), (0, 0), (8, 8, 8)),
        ((3.65, 23.65, 3.65), (12.35, 32.35, 12.35), (32, 0), (8, 8, 8)),
        ((4, 12, 6), (12, 24, 10), (16, 16), (8, 12, 4)),
        ((12, 12, 6), (16, 24, 10), (40, 16), (4, 12, 4)),
        ((0, 12, 6), (4, 24, 10), (32, 48), (4, 12, 4)),
        ((8, 0, 6), (12, 12, 10), (0, 16), (4, 12, 4)),
        ((4, 0, 6), (8, 12, 10), (16, 48), (4, 12, 4)),
    )
    faces = []
    for lo, hi, (u, v), (w, h, d) in boxes:
        strips = {
            "east": (u, v+d, u+d, v+d+h),
            "north": (u+d, v+d, u+d+w, v+d+h),
            "west": (u+d+w, v+d, u+d+w+d, v+d+h),
            "south": (u+d+w+d, v+d, u+d+w+d+w, v+d+h),
            "up": (u+d, v, u+d+w, v+d),
            "down": (u+d+w, v, u+d+w+w, v+d),
        }
        part = {"from": (lo[0], lo[1] * .9, lo[2]), "to": (hi[0], hi[1] * .9, hi[2])}
        for side, points in COMMON["face_points"](part).items():
            faces.append((move(points, offset), shade(skin.crop(strips[side]), side)))
    return faces


def grass(assets, size):
    tint = Image.new("RGB", (16, 16), "#91bd59")

    def tinted(path):
        image = assets.texture("minecraft", f"block/{path}")
        colored = ImageChops.multiply(image.convert("RGB"), tint)
        colored.putalpha(image.getchannel("A"))
        return colored

    top = shade(tinted("grass_block_top"), "up")
    side = assets.texture("minecraft", "block/grass_block_side").copy()
    side.alpha_composite(tinted("grass_block_side_overlay"))
    north, west = (shade(side, heading) for heading in ("north", "west"))
    terrain = []
    for x in range(size):
        for z in range(size):
            p = COMMON["face_points"]({"from": (16*x, -16, 16*z), "to": (16*x+16, 0, 16*z+16)})
            terrain.append((p["up"], top))
            if z == 0:
                terrain.append((p["north"], north))
            if x == 0:
                terrain.append((p["west"], west))
    return terrain


def scene(assets, size):
    def at(x, z, y=0):
        return (x * 16, y, z * 16)

    furniture = []
    for namespace, name, offset in (
        ("regional_memes", "shandong_head_table", at(3, 2)),
        ("regional_memes", "chengdu_double_bedroll", at(.5, 2.65)),
        ("beatjap", "generalissimo_telegraph", at(4.5, 1, 16)),
        ("beatjap", "gyokuon_radio", at(.9, 4.5, 16)),
    ):
        furniture += world_faces(assets, namespace, name, offset)
    for name, offset in (
        ("crafting_table", at(4.5, 1)), ("barrel", at(.9, 4.5)),
        ("lectern", at(2.2, .25)), ("red_bed_head", at(2.65, 4)),
        ("red_bed_foot", at(2.65, 5)),
    ):
        furniture += assets.faces("minecraft", f"block/{name}", offset)
    furniture += steve(assets, at(4.4, 3.05))

    terrain = visible_faces(grass(assets, 6), WORLD_ANGLES)
    objects = visible_faces(furniture, WORLD_ANGLES)
    cx, cy, width, height = bounds(terrain + objects)
    scale = min((size[0] - 72) / width, (size[1] - 42) / height)
    center = (cx, cy)
    image = render(terrain, size, scale, center)
    contact = Image.new("RGBA", size)
    draw = ImageDraw.Draw(contact)
    project = COMMON["projection"](WORLD_ANGLES)
    for x, z, w, d in ((3.0, 2.0, 1, 1), (3.39, 3.22, .58, .68),
                       (.52, 2.64, .96, 1.02), (4.4, 3.4, 1, .26)):
        polygon = (at(x, z), at(x+w, z), at(x+w, z+d), at(x, z+d))
        draw.polygon([screen(project(p), size, scale, center)[:2] for p in polygon],
                     fill=(38, 52, 23, 72))
    image.alpha_composite(contact)
    image.alpha_composite(render(objects, size, scale, center))
    return image


def overview(assets, old):
    font_dir = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    title = ImageFont.truetype(str(font_dir / "msyhbd.ttc"), 46)
    name_font = ImageFont.truetype(str(font_dir / "msyhbd.ttc"), 26)
    label = ImageFont.truetype(str(font_dir / "msyh.ttc"), 20)
    tooltip = ImageFont.truetype(str(font_dir / "msyh.ttc"), 18)
    sheet = Image.new("RGBA", (1220, 1662), "#f3f1ea")
    draw = ImageDraw.Draw(sheet)
    ink, muted = "#25302d", "#5e6861"
    draw.text((48, 32), "四个幽默方块", font=title, fill=ink)
    draw.text((50, 97), "RegionMemes  /  Minecraft 26.3", font=label, fill=muted)
    for x, heading in ((527, "试点前"), (835, "本版 · 45°"), (1091, "物品栏")):
        draw.text((x, 145), heading, font=label, fill=ink, anchor="mt")
    for i, (ns, name) in enumerate(NAMES):
        y = 184 + 178 * i
        draw.line((48, y, 1172, y), fill="#d3d8cf")
        lang = json.loads(assets.read(ns, "lang/zh_cn.json"))
        key = f"block.{ns}.{name}"
        draw.text((50, y + 55), lang[key], font=name_font, fill=ink)
        draw.text((50, y + 99), lang[f"{key}.tooltip"], font=tooltip, fill=muted)
        for x, version in ((380, old), (688, assets)):
            faces = visible_faces(world_faces(version, ns, name), WORLD_ANGLES)
            cx, cy, _, _ = bounds(faces)
            sheet.alpha_composite(render(faces, (294, 165), 5.45, (cx, cy)), (x, y + 6))
        slot_x, slot_y = 1048, y + 44
        draw.rectangle((slot_x, slot_y, slot_x+85, slot_y+85), fill="#898989")
        draw.line((slot_x+1, slot_y+85, slot_x+1, slot_y+1, slot_x+85, slot_y+1),
                  width=3, fill="#484848")
        draw.line((slot_x+2, slot_y+84, slot_x+84, slot_y+84, slot_x+84, slot_y+2),
                  width=3, fill="#dedede")
        gui = assets.model(ns, f"item/{name}")["display"]["gui"]
        scale = gui["scale"][0]
        tx, ty, _ = gui["translation"]
        faces = visible_faces(assets.faces(ns, f"item/{name}"), gui["rotation"])
        icon = render(faces, (16, 16), scale, (-tx / scale, ty / scale))
        sheet.alpha_composite(icon.resize((80, 80), NEAREST), (slot_x + 3, slot_y + 3))
    draw.line((48, 896, 1172, 896), fill="#d3d8cf")
    draw.text((50, 923), "原版草地上的尺度对照", font=name_font, fill=ink)
    draw.text((51, 965), "Steve · 工作台 · 讲台 · 红床 · 木桶", font=tooltip, fill=muted)
    draw.rounded_rectangle((48, 1004, 1172, 1614), radius=12, fill="#e4ebe7")
    sheet.alpha_composite(scene(assets, (1124, 609)), (48, 1005))
    return sheet.convert("RGB")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--jar", type=Path, default=JAR)
    args = parser.parse_args()
    with ZipFile(args.jar) as jar:
        sheet = overview(Assets(jar), Assets(jar, PRE_PILOT))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUTPUT)


if __name__ == "__main__":
    main()
