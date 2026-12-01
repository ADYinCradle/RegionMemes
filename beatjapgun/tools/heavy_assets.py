"""Generate the BeatJapGun heavy-weapon models, materials, translations and preview."""

from math import cos, floor, radians, sin
from pathlib import Path
from random import Random
from runpy import run_path

from PIL import Image, ImageDraw, ImageFont

TOOLS = Path(__file__).resolve().parent
WORKTREE = TOOLS.parents[1]
ASSETS = TOOLS.parent / "src/main/resources/assets/beatjapgun"
TEXTURE = "beatjapgun:block/heavy_materials"

armory = run_path(str(TOOLS / "armory_assets.py"))
put, shade, transform = (armory[name] for name in ("put", "shade", "transform"))
renderer = run_path(str(TOOLS / "preview_models.py"))
corners = renderer["corners"]

MATERIALS = {
    "blued": ("4b5558", "metal"), "steel": ("737d7c", "metal"),
    "black": ("363d3e", "metal"), "bore": ("181e20", "flat"),
    "olive": ("51594a", "metal"), "paint": ("66705a", "metal"),
    "walnut": ("774f33", "wood"), "canvas": ("978761", "cloth"),
    "seam": ("6b5e40", "cloth"), "brass": ("ab8e55", "metal"),
    "copper": ("8f664b", "metal"), "inset": ("404849", "metal"),
}


def write_materials():
    image = Image.new("RGB", (64, 64))
    rng = Random(241928)
    for index, (color, finish) in enumerate(MATERIALS.values()):
        x, y = (index % 4) * 16, (index // 4) * 16
        rgb = tuple(bytes.fromhex(color))
        for v in range(16):
            grain = rng.randrange(-9, 10) if finish == "wood" else 0
            for u in range(16):
                noise = rng.randrange(-4, 5) + grain
                if finish == "metal":
                    noise += 12 * (v == 0) - 9 * (v == 15)
                elif finish == "cloth":
                    noise += 4 * ((u + v) % 2) - 7 * (v in (1, 14))
                image.putpixel((x + u, y + v), shade(rgb, noise))
    path = ASSETS / "textures/block/heavy_materials.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


class Parts:
    slots = {name: index for index, name in enumerate(MATERIALS)}

    def box(self, start, end, material):
        i = self.slots[material]
        u, v = 4 * (i % 4), 4 * (i // 4)
        face = {"uv": [u, v, u + 4, v + 4], "texture": "#materials"}
        return {"from": start, "to": end, "faces": dict.fromkeys(armory["FACES"], face)}

    def strip(self, z0, z1, y, width, height, material, x=8):
        return self.box((x - width / 2, y - height / 2, z0),
                        (x + width / 2, y + height / 2, z1), material)

    def jacket(self, z0, z1, y, width, height, material):
        shoulder = height * .21
        return [
            self.strip(z0, z1, y, width, height - 2 * shoulder, material),
            self.strip(z0, z1, y - (height - shoulder) / 2, width * .71, shoulder, material),
            self.strip(z0, z1, y + (height - shoulder) / 2, width * .71, shoulder, material),
        ]

    def muzzle(self, z, y, size, depth, material):
        lip = size * .19
        middle = size - 2 * lip
        recess = z + depth * .58
        return [
            self.strip(z, z + depth, y - (size - lip) / 2, .73 * size, lip, material),
            self.strip(z, z + depth, y + (size - lip) / 2, .73 * size, lip, material),
            self.strip(z, z + depth, y, lip * 1.4, middle, material, 8 - (size - lip * 1.4) / 2),
            self.strip(z, z + depth, y, lip * 1.4, middle, material, 8 + (size - lip * 1.4) / 2),
            self.strip(recess, recess + .03, y, size * .55, middle, "bore"),
        ]


def rotate(parts, origin, axis, angle):
    rotation = {"origin": origin, "axis": axis, "angle": angle}
    return [dict(part, rotation=rotation) for part in parts]


def support_leg(g, x, y, z, axis, angle, width, material):
    slope = radians(angle)
    drop = (y - .58) / cos(slope)
    foot_x = x + drop * sin(slope) if axis == "z" else x
    foot_z = z - drop * sin(slope) if axis == "x" else z
    shaft = [
        g.box((x - width / 2, y - drop, z - .47), (x + width / 2, y + .32, z + .47), material),
        g.box((x - width / 2 - .17, y - drop * .81, z - .55),
              (x + width / 2 + .17, y - drop * .52, z + .55), "inset"),
    ]
    return [
        *rotate(shaft, (x, y, z), axis, angle),
        g.box((foot_x - width * .94, 0, foot_z - 1.04),
              (foot_x + width * .94, .68, foot_z + 1.04), "black"),
    ]


def tripod(g, width, finish):
    return [
        *g.jacket(7.4, 12.7, 11.95, 3.85, 2.7, finish),
        g.strip(7.0, 13.3, 13.75, 2.25, 1.60, "black"),
        g.strip(7.4, 9.65, 11.15, 2.18, 1.65, "steel"),
        *support_leg(g, 8, 11.35, 8.1, "x", 45, width, finish),
        *support_leg(g, 6.4, 11.35, 11.6, "z", -22.5, width, finish),
        *support_leg(g, 9.6, 11.35, 11.6, "z", 22.5, width, finish),
    ]


def rear_grips(g, z, y, material):
    parts = [g.strip(z, z + .85, y + .45, 4.45, .76, "black")]
    for x in (6.27, 9.73):
        parts.extend([
            g.strip(z - .1, z + 1.11, y - .66, .66, 2.54, "blued", x),
            g.strip(z + .14, z + 1.34, y - .86, .95, 1.9, material, x),
            g.strip(z + .15, z + 1.26, y - 1.88, .86, .27, "black", x),
        ])
    return parts


def belt_tongue(g, x, count):
    end = x + count * .73
    parts = [
        g.box((x, 15.85, 4.55), (end, 16.22, 6.62), "canvas"),
        g.box((x, 15.81, 6.43), (end, 16.26, 6.64), "seam"),
    ]
    for n in range(count):
        center = x + (n + .5) * .73
        parts.extend([
            g.strip(4.11, 5.24, 16.19, .40, .37, "brass", center),
            g.strip(3.82, 4.11, 16.19, .26, .26, "copper", center),
            g.strip(6.18, 6.77, 16.16, .42, .34, "brass", center),
        ])
    return parts


def maxim(g):
    return [
        *tripod(g, 1.30, "olive"),
        # Water jacket, collars and a separate dark opening at the muzzle.
        *g.jacket(-10.3, 5.8, 16.65, 3.90, 3.70, "blued"),
        *g.jacket(-10.85, -9.85, 16.65, 4.08, 3.92, "steel"),
        *g.jacket(4.53, 5.86, 16.65, 4.2, 3.93, "black"),
        *g.jacket(-12.64, -10.75, 16.65, 1.58, 1.58, "blued"),
        *g.muzzle(-13.38, 16.65, 1.54, .84, "steel"),
        g.strip(-9.33, -8.62, 18.62, .93, .52, "black"),
        g.strip(-9.02, -8.74, 19.12, .37, .52, "steel"),
        g.strip(1.1, 1.95, 18.64, 1.17, .49, "steel"),
        # Flat receiver, cover and the twin wooden spade grips.
        g.strip(5.0, 16.06, 16.44, 4.22, 4.48, "blued"),
        g.strip(5.41, 15.5, 18.8, 3.84, .59, "steel"),
        g.strip(7.6, 14.83, 16.74, .15, 2.36, "inset", 10.15),
        g.strip(7.6, 14.83, 16.74, .15, 2.36, "inset", 5.85),
        g.strip(9.2, 10.49, 19.42, 1.2, .82, "black"),
        g.strip(4.11, 6.96, 16.04, 5.09, 1.46, "black"),
        g.strip(15.56, 16.66, 16.35, 4.47, 3.57, "black"),
        *rear_grips(g, 16.35, 16.68, "walnut"),
        # The outboard part of the canvas belt hangs below the feed opening.
        *belt_tongue(g, 1.55, 6),
        *rotate(belt_tongue(g, -5.02, 9), (1.55, 16.04, 5.61), "z", 45),
        g.strip(4.58, 6.57, 15.87, .99, .27, "canvas", 10.86),
    ]


def type92(g):
    parts = [
        *tripod(g, 1.09, "blued"),
        *g.jacket(-11.44, 7.63, 16.34, 1.57, 1.59, "black"),
        *g.muzzle(-12.31, 16.34, 1.62, 1.0, "blued"),
        g.strip(-9.65, -8.48, 16.34, 2.02, 2.18, "blued"),
        g.strip(-9.23, -8.81, 17.67, .51, .66, "steel"),
        g.strip(5.68, 16.18, 16.24, 4.13, 3.54, "blued"),
        g.strip(7.11, 15.83, 18.11, 3.67, .64, "steel"),
        g.strip(11.05, 12.66, 18.73, .79, .72, "black", 7.16),
        g.strip(5.62, 8.72, 16.49, 5.26, 1.07, "black"),
        *rear_grips(g, 15.91, 16.34, "black"),
        # A straight, rigid feed strip and its exposed rows of cartridges.
        g.box((-4.1, 16.27, 6.36), (5.58, 16.59, 7.79), "brass"),
        g.box((-4.1, 16.54, 7.33), (5.58, 16.74, 7.77), "black"),
        g.box((10.38, 16.27, 6.36), (12.22, 16.59, 7.79), "brass"),
    ]
    for n in range(17):
        z = -8.25 + n * .83
        size = 2.68 if n < 8 else 3.08
        parts.extend(g.jacket(z, z + .31, 16.34, size, size, "steel" if n % 3 == 0 else "blued"))
    for n in range(12):
        x = -3.67 + n * .77
        parts.extend([
            g.strip(5.7, 7.64, 16.70, .44, .37, "brass", x),
            g.strip(5.39, 5.70, 16.70, .27, .26, "copper", x),
        ])
    # A carrying lever stands proud of each receiver side.
    for x in (4.73, 11.27):
        for z in (8.73, 12.16):
            parts.append(g.strip(z, z + .53, 16.21, 1.73, .65, "steel", x + (.55 if x < 8 else -.55)))
        parts.extend([
            g.strip(8.62, 12.8, 16.28, .74, .76, "black", x),
            g.strip(9.04, 12.10, 16.48, .76, .46, "steel", x),
        ])
    return parts


def mortar(g):
    pivot = (8, 2.48, 13.5)
    tube = [
        *g.jacket(-9.6, 13.7, 2.48, 2.85, 2.85, "blued"),
        *g.muzzle(-10.55, 2.48, 3.31, 1.09, "steel"),
        *g.jacket(1.47, 2.63, 2.48, 3.39, 3.4, "olive"),
        *g.jacket(10.9, 14.1, 2.48, 3.18, 3.12, "black"),
        g.strip(1.49, 3.13, 2.15, .83, 1.0, "steel", 6.12),
    ]
    return [
        # Baseplate with clipped corners, raised ribs and a central socket.
        g.strip(9.0, 18.8, .44, 10.1, .88, "olive"),
        g.strip(7.7, 9.0, .44, 7.7, .88, "olive"),
        g.strip(18.8, 20.05, .44, 7.7, .88, "olive"),
        g.strip(10.14, 18.92, .96, .67, .57, "paint", 4.19),
        g.strip(10.14, 18.92, .96, .67, .57, "paint", 11.81),
        g.strip(8.58, 9.39, .99, 5.52, .62, "paint"),
        g.strip(18.49, 19.37, .99, 5.52, .62, "paint"),
        *g.jacket(11.46, 16.16, 1.34, 4.55, 1.26, "paint"),
        g.strip(12.19, 15.39, 2.18, 3.36, 1.39, "inset"),
        *rotate(tube, pivot, "x", 45),
        # Two splayed feet link to the tube collar through the crosshead.
        g.strip(4.72, 6.61, 9.53, 3.65, 1.38, "olive"),
        g.strip(5.2, 6.23, 8.33, 1.06, 2.24, "steel"),
        *support_leg(g, 6.64, 8.95, 5.73, "z", -22.5, .91, "paint"),
        *support_leg(g, 9.36, 8.95, 5.73, "z", 22.5, .91, "paint"),
        g.strip(4.78, 6.37, 10.98, 1.28, .92, "black", 5.86),
        g.strip(5.13, 6.04, 11.55, .66, .50, "steel", 5.71),
    ]


def discharger(g):
    return [
        *g.jacket(-4.44, 6.18, 8.0, 2.28, 2.34, "blued"),
        *g.muzzle(-5.18, 8.0, 2.68, .88, "steel"),
        *g.jacket(4.65, 6.77, 8.0, 2.54, 2.62, "black"),
        g.strip(6.73, 14.15, 7.96, .91, .99, "steel"),
        g.strip(6.06, 9.53, 7.15, 1.86, 1.29, "inset"),
        g.strip(7.68, 9.22, 6.37, .57, .94, "black", 8.38),
        g.strip(6.39, 8.85, 8.41, .47, .54, "blued", 9.06),
        g.strip(8.22, 9.1, 8.51, .68, .69, "steel", 9.19),
        g.strip(-4.1, 4.58, 9.12, .14, .22, "steel"),
        # The small, curved base shoe is stepped in thickness at its sides.
        g.strip(13.55, 15.08, 7.96, 2.28, 2.12, "blued"),
        g.strip(14.75, 15.54, 7.98, 4.48, 2.68, "black"),
        g.strip(14.61, 15.32, 7.98, 1.11, 2.21, "olive", 5.37),
        g.strip(14.61, 15.32, 7.98, 1.11, 2.21, "olive", 10.63),
        g.strip(14.49, 15.07, 7.98, .44, 1.57, "steel", 4.62),
        g.strip(14.49, 15.07, 7.98, .44, 1.57, "steel", 11.38),
    ]


def gui_point(point, rotation):
    x, y, z = (coordinate - 8 for coordinate in point)
    pitch, yaw = map(radians, rotation[:2])
    x, z = x * cos(yaw) + z * sin(yaw), z * cos(yaw) - x * sin(yaw)
    y, z = y * cos(pitch) - z * sin(pitch), y * sin(pitch) + z * cos(pitch)
    return x, -y, z


def gui_transform(elements):
    rotation = [25, 136, 0]
    points = [gui_point(p, rotation) for element in elements for p in corners(element)]
    xs, ys, _ = zip(*points)
    scale = floor(14000 / max(max(xs) - min(xs), max(ys) - min(ys))) / 1000
    return transform(rotation, [round(-(max(xs) + min(xs)) * scale / 2, 3),
                                round((max(ys) + min(ys)) * scale / 2, 3), 0], scale)


def write_model(name, elements, is_block):
    for element in elements:
        if not all(-16 <= low < high <= 32 for low, high in zip(element["from"], element["to"])):
            raise ValueError(f"{name}: cuboid outside the model range: {element}")
    textures = {"particle": "#materials", "materials": TEXTURE}
    gui = gui_transform(elements)
    if is_block:
        block = f"beatjapgun:block/{name}"
        put(ASSETS / f"blockstates/{name}.json", {"variants": {
            f"facing={facing}": {"model": block, **({"y": yaw} if yaw else {})}
            for facing, yaw in (("north", 0), ("east", 90), ("south", 180), ("west", 270))
        }})
        put(ASSETS / f"models/block/{name}.json", {
            "parent": "minecraft:block/block", "textures": textures,
            "ambientocclusion": False, "elements": elements,
        })
        model = {"parent": block, "display": {"gui": gui}}
    else:
        model = {
            "parent": "minecraft:item/handheld", "gui_light": "side", "textures": textures,
            "elements": elements, "display": {
                "gui": gui,
                "firstperson_righthand": transform([1, 8, 0], [-1, 1.1, 0], .73),
                "firstperson_lefthand": transform([1, -8, 0], [-1, 1.1, 0], .73),
                "thirdperson_righthand": transform([78, 0, 0], [0, 1, 1], .72),
                "thirdperson_lefthand": transform([78, 0, 0], [0, 1, 1], .72),
            },
        }
    put(ASSETS / f"models/item/{name}.json", model)
    put(ASSETS / f"items/{name}.json", {"model": {
        "type": "minecraft:model", "model": f"beatjapgun:item/{name}",
    }})
    return gui


def render(faces, size, scale, centre):
    width, height = (2 * n for n in size)
    image = Image.new("RGBA", (width, height))
    depth = [float("-inf")] * (width * height)
    cx, cy = centre
    for vertices, tile in faces:
        points = [((x - cx) * scale * 2 + width / 2, (y - cy) * scale * 2 + height / 2, z)
                  for x, y, z in vertices]
        renderer["rasterize"](image, depth, points, tile)
    return image.resize(size, Image.Resampling.LANCZOS)


def preview(models):
    stages = ((182, 426), (620, 426), (1058, 156))
    height, step = 216, 228
    sheet = Image.new("RGBA", (1240, 1008), "#f2efe7")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=25)
    heading = ImageFont.load_default(size=16)
    caption = ImageFont.load_default(size=13)
    draw.text((26, 24), "BeatJapGun heavy weapons", font=title, fill="#263732")
    for (x, width), label in zip(stages, ("Front / left", "Front / right", "Inventory")):
        draw.text((x + width // 2, 64), label, font=caption, fill="#46534b", anchor="mm")

    angles = ((radians(145), radians(24)), (radians(36), radians(26)))
    rows = []
    scale = float("inf")
    for label, elements, gui in models:
        faces = []
        for element in elements:
            points = corners(element)
            for side, face in element["faces"].items():
                vertices = tuple(points[i] for i in renderer["FACE_CORNERS"][side])
                faces.append((vertices, renderer["material"](TEXTURE, tuple(face["uv"]), side, 0)))
        views = [[(tuple(renderer["project"](p, yaw, pitch) for p in vertices), tile)
                  for vertices, tile in faces] for yaw, pitch in angles]
        bounds = [renderer["bounds"](view) for view in views]
        for (x0, y0, x1, y1), (_, width) in zip(bounds, stages):
            scale = min(scale, (width - 36) / (x1 - x0), (height - 26) / (y1 - y0))
        inventory = [(tuple(gui_point(p, gui["rotation"]) for p in vertices), tile)
                     for vertices, tile in faces]
        centres = [((x0 + x1) / 2, (y0 + y1) / 2) for x0, y0, x1, y1 in bounds]
        rows.append((label, views, centres, inventory, gui))

    for row, ((name, kind), views, centres, inventory, gui) in enumerate(rows):
        y = 79 + row * step
        draw.text((26, y + height // 2 - 9), name, font=heading, fill="#263732", anchor="lm")
        draw.text((26, y + height // 2 + 13), kind, font=caption, fill="#546259", anchor="lm")
        gui_scale = gui["scale"][0]
        tx, ty, _ = gui["translation"]
        for (x, width), view, centre, pixels in zip(
            stages, [*views, inventory], [*centres, (-tx / gui_scale, ty / gui_scale)],
            [scale, scale, gui_scale * 8],
        ):
            draw.rounded_rectangle((x, y, x + width - 1, y + height - 1), radius=8,
                                   fill="#e6e9e0", outline="#d5dbcf")
            sheet.alpha_composite(render(view, (width, height), pixels, centre), (x, y))
    path = WORKTREE / "_preview/heavy.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(path)


def main():
    write_materials()
    g = Parts()
    names = {"zh_cn": {}, "en_us": {}}
    models = []
    for name, build, is_block, zh, en, label in (
        ("maxim_type24", maxim, True, "二四式马克沁重机枪", "Type 24 Maxim Heavy Machine Gun",
         ("Type 24 Maxim", "Heavy machine gun")),
        ("type92_hmg", type92, True, "九二式重机枪", "Type 92 Heavy Machine Gun",
         ("Type 92", "Heavy machine gun")),
        ("mortar_82", mortar, True, "民二十年式82毫米迫击炮", "Type 20 82 mm Mortar",
         ("Type 20", "82 mm mortar")),
        ("type89_discharger", discharger, False, "八九式掷弹筒", "Type 89 Grenade Discharger",
         ("Type 89", "Grenade discharger")),
    ):
        elements = build(g)
        gui = write_model(name, elements, is_block)
        key = f"{'block' if is_block else 'item'}.beatjapgun.{name}"
        names["zh_cn"][key] = zh
        names["en_us"][key] = en
        models.append((label, elements, gui))
    put(WORKTREE / "_lang_fragment.json", names)
    preview(models)


if __name__ == "__main__":
    main()
