"""Lay out the fitting models and their workshop SVGs on a Pillow contact sheet."""

import re
from math import cos, radians, sin
from xml.etree import ElementTree

from PIL import Image, ImageDraw, ImageFont


PANEL = (305, 352)
MARGIN, GAP, HEADER = 26, 13, 72
SHEET = (4 * PANEL[0] + 3 * GAP + 2 * MARGIN, 2 * PANEL[1] + GAP + HEADER + MARGIN)
INK = "#283937"
CARDS = (
    ("buddy_portrait", "Old Buddy’s Portrait", (("buddy_portrait", "", (-69, 14, -8)),)),
    ("extended_magazine", "Extended Magazine", (("extended_magazine", "", (-62, 16, -7)),)),
    ("scope", "Scope", (("scope", "", (-26, 20, -10)),)),
    ("calibration_screw", "Calibration Screw", (("calibration_screw", "", (-152, 21, -12)),)),
    ("quick_release", "Quick Release", (("quick_release", "", (-59, 20, -8)),)),
    ("bayonet", "Bayonet", (
        ("bayonet", "Drawn", (-66, 29, 27)),
        ("bayonet_sheathed", "Sheathed", (-66, 29, 27)),
    )),
    ("bipod", "Bipod", (
        ("bipod", "Deployed", (-70, 17, 0)),
        ("bipod_folded", "Folded", (-37, 27, -9)),
    )),
    ("sling", "Rifle Sling", (("sling", "", (-68, 19, -9)),)),
)


def model_faces(renderer, name, angles):
    yaw, pitch, roll = map(radians, angles)
    c, s = cos(roll), sin(roll)

    def project(point):
        x, y, z = renderer["project"](point, yaw, pitch)
        return x * c - y * s, x * s + y * c, z

    return [(tuple(project(p) for p in points), texture)
            for points, texture in renderer["read_model"](name)]


def render_model(renderer, faces, extent, scale, size):
    width, height = (side * 2 for side in size)
    x0, y0, x1, y1 = extent
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    image = Image.new("RGBA", (width, height))
    depth = [float("-inf")] * (width * height)
    for points, texture in faces:
        pixels = [((x - cx) * 2 * scale + width / 2, (y - cy) * 2 * scale + height / 2, z)
                  for x, y, z in points]
        renderer["rasterize"](image, depth, pixels, texture)
    return image.resize(size, Image.Resampling.LANCZOS)


def svg_subpaths(data):
    # Fitting artwork uses explicit commands, as required by WorkshopDrawing.
    tokens = iter(re.findall(r"[A-Za-z]|[-+]?(?:\d*\.\d+|\d+)", data))

    def point():
        return float(next(tokens)), float(next(tokens))

    paths = []
    for command in tokens:
        match command:
            case "M":
                paths.append([point()])
            case "L":
                paths[-1].append(point())
            case "H":
                paths[-1].append((float(next(tokens)), paths[-1][-1][1]))
            case "V":
                paths[-1].append((paths[-1][-1][0], float(next(tokens))))
            case "Q":
                start, control, end = paths[-1][-1], point(), point()
                for i in range(1, 13):
                    t = i / 12
                    paths[-1].append(tuple(
                        (1 - t)**2 * a + 2 * t * (1 - t) * b + t**2 * c
                        for a, b, c in zip(start, control, end)
                    ))
            case "Z":
                paths[-1].append(paths[-1][0])
            case _:
                raise ValueError(f"Unsupported fitting preview command {command!r}")
    return paths


def render_line_art(path, size):
    root = ElementTree.parse(path).getroot()
    x0, y0, view_w, view_h = map(float, root.attrib["viewBox"].split())
    width, height = size
    image = Image.new("RGBA", size, "#203438")
    draw = ImageDraw.Draw(image)
    for x in range(10, width, 12):
        draw.line((x, 0, x, height), fill="#294347")
    for y in range(7, height, 12):
        draw.line((0, y, width, y), fill="#294347")

    scale = min((width - 28) / view_w, (height - 14) / view_h, 8)
    left, top = (width - view_w * scale) / 2, (height - view_h * scale) / 2
    strokes = Image.new("RGBA", size)
    draw = ImageDraw.Draw(strokes)
    for element in root.findall("{*}path"):
        weight = max(1, round(scale * float(element.get("stroke-width", root.attrib["stroke-width"]))))
        for points in svg_subpaths(element.attrib["d"]):
            pixels = [(left + (x - x0) * scale, top + (y - y0) * scale) for x, y in points]
            if element.get("data-knockout") == "true":
                draw.polygon(pixels, fill=(0, 0, 0, 0))
            draw.line(pixels, fill=element.attrib["stroke"], width=weight, joint="curve")
    image.alpha_composite(strokes)
    return image


def write_preview(renderer, assets, worktree):
    sheet = Image.new("RGBA", SHEET, "#efede4")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=29)
    label = ImageFont.load_default(size=20)
    small = ImageFont.load_default(size=13)
    draw.text((MARGIN, 17), "BeatJapGun  /  Workshop Fittings", font=title, fill=INK)
    draw.line((MARGIN, 55, SHEET[0] - MARGIN, 55), fill="#8e958a")

    for index, (name, caption, views) in enumerate(CARDS):
        row, col = divmod(index, 4)
        x = MARGIN + col * (PANEL[0] + GAP)
        y = HEADER + row * (PANEL[1] + GAP)
        draw.rounded_rectangle((x, y, x + PANEL[0] - 1, y + PANEL[1] - 1), radius=9,
                               fill="#e4e6df", outline="#bfc8bc")
        draw.text((x + 14, y + 12), caption, font=label, fill=INK)

        size = ((PANEL[0] - 18) // len(views), 180)
        models = [(model_faces(renderer, model, angles), state) for model, state, angles in views]
        extents = [renderer["bounds"](faces) for faces, _ in models]
        scale = min(16, *(min((size[0] - 14) / (r - l), (size[1] - 10) / (b - t))
                          for l, t, r, b in extents))
        for view_index, ((faces, state), extent) in enumerate(zip(models, extents)):
            left = x + 9 + view_index * size[0]
            sheet.alpha_composite(render_model(renderer, faces, extent, scale, size), (left, y + 44))
            if state:
                draw.text((left + size[0] / 2, y + 229), state, anchor="mt", font=small, fill=INK)

        lines = render_line_art(assets / f"workshop/fittings/{name}.svg", (PANEL[0] - 18, 95))
        sheet.alpha_composite(lines, (x + 9, y + 248))

    output = worktree / "_preview/fittings.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(output)
    print(output.relative_to(worktree))
