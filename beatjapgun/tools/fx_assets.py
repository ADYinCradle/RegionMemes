"""Generate the gun HUD and particle textures and their contact sheet."""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
TEXTURES = ROOT / "beatjapgun/src/main/resources/assets/beatjapgun/textures"
PREVIEW = ROOT / "_preview/fx.png"


def scope_overlay():
    size = 256
    center = (size - 1) / 2
    image = Image.new("RGBA", (size, size))
    pixels = image.load()
    for y in range(size):
        for x in range(size):
            dx, dy = x - center, y - center
            radius = math.hypot(dx, dy)
            if radius < 103:
                continue
            if radius < 112:
                pixels[x, y] = (15, 20, 19, round(255 * ((radius - 103) / 9) ** 2))
                continue
            if radius < 123:
                # The inner steel bevel catches light at the upper left.
                bevel = (12, 23, 33, 32, 23, 17, 13, 12, 14, 19, 12)
                light = max(0, (-dx - dy) / (math.sqrt(2) * radius))
                tone = round(bevel[int(radius) - 112] * (0.65 + 0.60 * light))
                pixels[x, y] = (tone, tone + 2, tone + 1, 255)
                continue
            pixels[x, y] = (0, 0, 0, 255)

    draw = ImageDraw.Draw(image)
    wire = (19, 20, 17, 245)
    for post in ((16, 126, 86, 129), (169, 126, 239, 129), (126, 193, 129, 239)):
        draw.rectangle(post, fill=wire)
    draw.line((86, 127, 169, 127), fill=wire)
    draw.line((127, 79, 127, 193), fill=wire)
    for offset in (10, 20, 30):
        height = 4 if offset == 20 else 2
        for x in (127 - offset, 127 + offset):
            draw.line((x, 127 - height, x, 127 + height), fill=wire)
    for offset, half_width in ((10, 4), (20, 7), (30, 10), (40, 13), (50, 16)):
        y = 127 + offset
        draw.line((127 - half_width, y, 127 + half_width, y), fill=wire)
        if offset in (30, 50):
            for x in (127 - half_width, 127 + half_width):
                draw.line((x, y - 2, x, y), fill=wire)
    return image


def crosshair(strokes):
    image = Image.new("RGBA", (15, 15))
    draw = ImageDraw.Draw(image)
    for stroke in strokes:
        draw.line(stroke, fill=(24, 26, 22, 230), width=3)
        for x, y in (stroke[:2], stroke[2:]):
            draw.rectangle((x - 1, y - 1, x + 1, y + 1), fill=(24, 26, 22, 230))
    for stroke in strokes:
        draw.line(stroke, fill=(242, 239, 222, 255))
    return image


# Four hand-shaped silhouettes follow ignition, peak, collapse and embers.
# Each frame contains an orange body, yellow flame and white-hot core.
FLASH_SHAPES = (
    (
        ((15, 3), (18, 10), (24, 6), (22, 12), (29, 13), (24, 16),
         (27, 21), (20, 20), (18, 26), (14, 21), (8, 24), (10, 18),
         (4, 16), (10, 13), (8, 8), (13, 11)),
        ((15, 7), (17, 12), (22, 9), (20, 14), (26, 14), (21, 17),
         (23, 19), (18, 19), (17, 23), (14, 19), (10, 21), (12, 17),
         (7, 16), (12, 14), (11, 11), (14, 13)),
        ((15, 10), (17, 14), (20, 12), (19, 15), (22, 15), (18, 17),
         (17, 20), (15, 18), (12, 19), (13, 17), (10, 16), (14, 15)),
    ),
    (
        ((8, 2), (16, 9), (21, 5), (20, 10), (29, 3), (24, 12),
         (30, 12), (25, 15), (30, 22), (22, 20), (25, 28), (18, 22),
         (16, 29), (13, 22), (5, 26), (9, 19), (2, 20), (7, 15),
         (2, 11), (11, 11)),
        ((10, 6), (16, 12), (20, 8), (19, 13), (26, 7), (22, 14),
         (27, 13), (22, 16), (27, 20), (20, 18), (22, 24), (17, 20),
         (16, 25), (13, 20), (8, 23), (11, 18), (5, 18), (10, 15),
         (6, 12), (13, 13)),
        ((12, 10), (16, 14), (21, 11), (19, 15), (24, 15), (19, 17),
         (22, 19), (18, 18), (18, 21), (15, 19), (14, 22), (13, 18),
         (10, 20), (12, 17), (8, 17), (13, 15)),
    ),
    (
        ((9, 3), (17, 10), (23, 8), (22, 12), (30, 7), (25, 14),
         (28, 16), (22, 18), (26, 25), (19, 21), (17, 26), (15, 22),
         (10, 24), (10, 20), (4, 21), (8, 16), (4, 13), (12, 13)),
        ((12, 7), (16, 12), (21, 11), (20, 15), (25, 12), (23, 15),
         (25, 16), (20, 17), (23, 22), (18, 19), (17, 23), (15, 19),
         (11, 22), (12, 18), (8, 19), (11, 16), (8, 14), (14, 15)),
        ((15, 13), (17, 15), (21, 14), (19, 16), (20, 18), (17, 17),
         (16, 20), (15, 17), (12, 19), (13, 16), (11, 15), (15, 16)),
    ),
    (
        ((11, 7), (17, 12), (21, 12), (20, 15), (24, 14), (21, 17),
         (24, 21), (19, 19), (17, 22), (15, 19), (12, 20), (12, 17),
         (8, 16), (14, 15)),
        ((14, 11), (17, 14), (21, 13), (18, 16), (21, 19), (17, 18),
         (16, 20), (15, 17), (12, 18), (15, 15)),
        ((16, 14), (18, 15), (17, 17), (15, 17)),
    ),
)


def muzzle_flash(frame):
    image = Image.new("RGBA", (32, 32))
    draw = ImageDraw.Draw(image)
    outer, middle, core = FLASH_SHAPES[frame]
    opacities = (235, 255, 190, 115)
    draw.line((*outer, outer[0]), fill=(174, 50, 8, opacities[frame] // 2), width=3)
    draw.polygon(outer, fill=(237, 105, 20, opacities[frame]))
    draw.polygon(middle, fill=(255, 183, 49, (255, 255, 230, 156)[frame]))
    draw.polygon(core, fill=(255, 246, 187, (255, 255, 247, 174)[frame]))
    sparks = (
        ((4, 9), (26, 6), (28, 18)),
        ((5, 5), (29, 8), (27, 24), (4, 23), (12, 28), (6, 8)),
        ((6, 7), (27, 5), (28, 21), (7, 24), (21, 26), (3, 16)),
        ((7, 7), (26, 9), (27, 22), (7, 22), (22, 25), (4, 14)),
    )
    for x, y in sparks[frame]:
        draw.point((x, y), fill=(255, 161, 53, opacities[frame] * 3 // 4))
    return image


def bullet_hole(material):
    image = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(image)
    if material == "stone":
        draw.line(((2, 3), (5, 5), (6, 7), (9, 9), (11, 12), (13, 12)),
                  fill=(41, 39, 34, 202))
        draw.line(((3, 12), (5, 10), (8, 9), (11, 6), (12, 3)),
                  fill=(49, 47, 40, 179))
        draw.polygon(((4, 6), (6, 4), (9, 5), (11, 4), (12, 7), (11, 10),
                      (9, 12), (8, 11), (5, 11), (4, 9)), fill=(109, 107, 95, 211))
        draw.polygon(((5, 9), (7, 10), (10, 10), (11, 8), (10, 11), (8, 12), (5, 11)),
                     fill=(174, 168, 149, 226))
        draw.polygon(((6, 6), (9, 6), (10, 8), (9, 10), (6, 9), (5, 8)),
                     fill=(51, 49, 43, 251))
        draw.point(((6, 7), (7, 7), (8, 7), (7, 8), (8, 8)), fill=(23, 22, 20, 255))
        draw.point(((3, 5), (12, 8), (10, 13), (6, 12)), fill=(151, 147, 132, 133))
    elif material == "wood":
        draw.polygon(((1, 6), (6, 6), (8, 5), (11, 6), (14, 6), (12, 8),
                      (14, 9), (10, 9), (8, 11), (6, 10), (2, 10), (4, 8)),
                     fill=(111, 65, 33, 225))
        draw.line(((2, 9), (5, 9), (8, 10), (12, 9), (13, 9)), fill=(208, 147, 82, 249))
        draw.line(((2, 6), (5, 7), (7, 6), (9, 6), (12, 7)), fill=(184, 124, 67, 235))
        draw.polygon(((4, 8), (7, 7), (9, 7), (11, 8), (9, 9), (6, 9)),
                     fill=(65, 36, 22, 255))
        draw.line((6, 8, 9, 8), fill=(29, 19, 13, 255))
        draw.point(((3, 5), (11, 5), (13, 10), (5, 11)), fill=(167, 110, 57, 151))
    else:
        rng = random.Random(613)
        for y in range(2, 14):
            for x in range(2, 14):
                radius = math.hypot((x - 7.5) * 0.91, (y - 7.5) * 1.07)
                if radius + rng.uniform(-1.1, 1.1) > 5.3:
                    continue
                tone = round(34 + min(radius, 4.5) * 14 + rng.randrange(-13, 15))
                alpha = round(max(65, 255 - max(0, radius - 3) * 60))
                draw.point((x, y), fill=(tone, round(tone * 0.70), round(tone * 0.42), alpha))
        draw.polygon(((6, 6), (8, 6), (9, 7), (9, 9), (7, 10), (5, 8)),
                     fill=(61, 40, 23, 251))
        draw.line(((6, 7), (8, 7), (8, 8), (7, 8)), fill=(34, 25, 15, 255))
        draw.point(((5, 9), (6, 10), (9, 10), (11, 8)), fill=(144, 106, 61, 220))
    return image


def poison_gas(frame):
    image = Image.new("RGBA", (32, 32))
    rng = random.Random(1942)
    puff = (
        (9, 17, 4.2, 3.9, 0.85), (14, 12, 4.2, 4.1, 1.05),
        (20, 13, 4.2, 3.5, 0.88), (22, 18, 3.9, 3.2, 0.70),
        (15, 20, 5.6, 3.3, 0.79), (6, 10, 2.8, 2.9, 0.48),
        (24, 9, 2.2, 2.2, 0.32),
    )
    palette = ((89, 102, 42), (113, 128, 47), (139, 152, 55),
               (166, 174, 62), (190, 194, 74), (211, 213, 99))
    expansion = (0.78, 0.95, 1.08, 1.22)[frame]
    opacity = (0.76, 0.95, 0.79, 0.54)[frame]
    for y in range(1, 31):
        for x in range(1, 31):
            u = 15.5 + (x - 15.5 - 0.4 * frame) / expansion
            v = 15.5 + (y - 15.5 + 0.45 * frame) / expansion
            u += math.sin(v * 0.66 + frame * 0.55) * 0.85
            v += math.sin(u * 0.52 - frame * 0.48) * 0.8
            density = max(
                strength * math.exp(-((u - cx) / rx) ** 2 - ((v - cy) / ry) ** 2)
                for cx, cy, rx, ry, strength in puff
            )
            density *= 1 + rng.uniform(-0.10, 0.10)
            alpha = min(1, max(0, (density - 0.13) / 0.79))
            if alpha == 0:
                continue
            light = density * 3.5 + (17 - v) / 4 + math.sin(u * 1.3 + v * 0.8) * 0.55
            color = palette[max(0, min(len(palette) - 1, round(light)))]
            image.putpixel((x, y), (*color, round(255 * opacity * alpha ** 0.73)))
    return image


def checkerboard(size, step):
    image = Image.new("RGBA", size, (166, 165, 153, 255))
    draw = ImageDraw.Draw(image)
    for y in range(0, size[1], step):
        for x in range(0, size[0], step):
            if (x // step + y // step) % 2:
                draw.rectangle((x, y, x + step - 1, y + step - 1), fill=(123, 123, 113, 255))
    return image


def contact_sheet(gui, particles):
    sheet = Image.new("RGBA", (1136, 804), (27, 30, 26, 255))
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=33)
    heading = ImageFont.load_default(size=19)
    caption = ImageFont.load_default(size=14)
    foreground = (235, 233, 215)
    muted = (181, 182, 158)

    def tile(image, x, y, size, step):
        canvas = checkerboard((size, size), step)
        sprite = image.resize((size, size), Image.Resampling.NEAREST)
        canvas.alpha_composite(sprite)
        sheet.alpha_composite(canvas, (x, y))
        draw.rectangle((x - 1, y - 1, x + size, y + size), outline=(93, 98, 77))

    draw.text((32, 21), "Shooting HUD & effects", font=title, fill=foreground)
    draw.line((32, 68, 1104, 68), fill=(93, 98, 77))
    draw.text((32, 81), "Scope overlay", font=heading, fill=foreground)
    draw.text((544, 85), "256 x 256  /  2x", font=caption, fill=muted, anchor="ra")
    tile(gui["scope_overlay"], 32, 111, 512, 32)

    draw.text((32, 642), "Crosshairs", font=heading, fill=foreground)
    draw.text((544, 646), "15 x 15  /  6x", font=caption, fill=muted, anchor="ra")
    for index, weapon in enumerate(("rifle", "smg", "pistol")):
        x = 32 + index * 128
        tile(gui[f"crosshair_{weapon}"], x, 673, 90, 15)
        draw.text((x, 770), weapon.upper() if weapon == "smg" else weapon.title(),
                  font=caption, fill=muted)

    rows = (
        ("Muzzle flash", "muzzle_flash", ("Ignition", "Peak", "Collapse", "Embers"), 4),
        ("Bullet holes", "bullet_hole", ("Stone", "Wood", "Dirt"), 8),
        ("Poison gas", "poison_gas", ("Frame 0", "Frame 1", "Frame 2", "Frame 3"), 4),
    )
    for index, (label, prefix, captions, scale) in enumerate(rows):
        y = 81 + index * 240
        draw.text((568, y), label, font=heading, fill=foreground)
        size = 128 // scale
        draw.text((1104, y + 4), f"{size} x {size}  /  {scale}x", font=caption,
                  fill=muted, anchor="ra")
        for frame, name in enumerate(captions):
            x = 568 + frame * 136
            tile(particles[f"{prefix}_{frame}"], x, y + 30, 128, 16)
            draw.text((x, y + 165), name, font=caption, fill=muted)
    PREVIEW.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(PREVIEW)


def main():
    gui = {
        "scope_overlay": scope_overlay(),
        "crosshair_rifle": crosshair(((7, 2, 7, 5), (7, 9, 7, 12),
                                     (2, 7, 5, 7), (9, 7, 12, 7))),
        "crosshair_smg": crosshair(((2, 4, 4, 4), (2, 4, 2, 6),
                                   (10, 4, 12, 4), (12, 4, 12, 6),
                                   (2, 8, 2, 10), (2, 10, 4, 10),
                                   (12, 8, 12, 10), (10, 10, 12, 10))),
        "crosshair_pistol": crosshair(((7, 7, 7, 7), (3, 8, 3, 10),
                                      (11, 8, 11, 10), (6, 11, 8, 11))),
    }
    particles = {
        **{f"muzzle_flash_{i}": muzzle_flash(i) for i in range(4)},
        **{f"bullet_hole_{i}": bullet_hole(material)
           for i, material in enumerate(("stone", "wood", "dirt"))},
        **{f"poison_gas_{i}": poison_gas(i) for i in range(4)},
    }
    for folder, textures in (("gui", gui), ("particle", particles)):
        directory = TEXTURES / folder
        directory.mkdir(parents=True, exist_ok=True)
        for name, image in textures.items():
            image.save(directory / f"{name}.png")
    contact_sheet(gui, particles)


if __name__ == "__main__":
    main()
