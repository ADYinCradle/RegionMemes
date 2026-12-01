"""Early Type 97 Chi-Ha with the compact 57 mm turret and rail aerial."""

from math import atan2, cos, degrees, hypot, pi, sin, sqrt, tan

SPEC = {
    "zh_cn": "九七式中战车（早期型）",
    "en_us": "Type 97 Chi-Ha (Early)",
    "preview_title": "Type 97 Chi-Ha",
    "preview_subtitle": "EARLY TURRET / SHORT 57 MM",
    "texture_size": 512,
    "texels_per_unit": 1.46,
    "seed": 970057,
}


def octagon(g, bone, name, center, radius, depth, material, axis):
    """Four crossed bars form an octagon, with offset end faces to avoid z-fighting."""
    ai = "xyz".index(axis)
    u, v = (ai + 1) % 3, (ai + 2) % 3
    for i, angle in enumerate((0, 45, 90, 135)):
        extent = [0, 0, 0]
        extent[ai] = depth / 2 - .018 * i
        extent[u] = radius
        extent[v] = radius * (sqrt(2) - 1)
        start = tuple(c - e for c, e in zip(center, extent))
        end = tuple(c + e for c, e in zip(center, extent))
        g.box(bone, f"{name}_{i + 1}", start, end, material,
              axis=axis, angle=angle, pivot=center)


def armor_plate(g, name, left, right, a, b, thickness, material):
    """Sloped hull plate between two (Z, Y) stations."""
    z, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    half = hypot(b[0] - a[0], b[1] - a[1]) / 2
    angle = -degrees(atan2(b[1] - a[1], b[0] - a[0]))
    g.box("hull", name, (left, y - thickness / 2, z - half),
          (right, y + thickness / 2, z + half), material, axis="x", angle=angle)


def track(g, side, x):
    bone = f"track_{side}"
    g.bone(bone, (x, 8.8, 0), "hull")
    # Circumference at the pins, starting at the front road wheel.
    line = [(-28.6, .56), (28.5, .56), (33.5, 1.46), (37.8, 4.45),
            (40.5, 8.3), (41.35, 11.4), (40.2, 14.6), (37.8, 16.85),
            (34.9, 17.65), (-34.6, 17.65), (-37.8, 16.9), (-40.3, 14.65),
            (-41.3, 11.6), (-40.65, 8.0), (-37.8, 4.6), (-32.2, 1.48), (-28.6, .56)]
    segments = [(a, b, hypot(b[0] - a[0], b[1] - a[1])) for a, b in zip(line, line[1:])]
    link_count = 44
    step = sum(length for _, _, length in segments) / link_count
    segment, travelled = 0, 0
    for i in range(link_count):
        distance = (i + .5) * step
        while distance >= travelled + segments[segment][2]:
            travelled += segments[segment][2]
            segment += 1
        a, b, length = segments[segment]
        t = (distance - travelled) / length
        z = a[0] + (b[0] - a[0]) * t
        y = a[1] + (b[1] - a[1]) * t
        angle = -atan2(b[1] - a[1], b[0] - a[0])
        half = step * .513
        y = max(y, abs(half * sin(angle)) + .56 * cos(angle))
        g.box(bone, f"{bone}_shoe_{i + 1:02}", (x - 2.68, y - .56, z - half),
              (x + 2.68, y + .56, z + half), "track", axis="x", angle=degrees(angle))


def wheel(g, side, label, x, y, z, radius, material):
    bone = f"wheel_{side}_{label}"
    center = (x, y, z)
    g.bone(bone, center, "hull")
    inner = 12.25 if x > 0 else -12.25
    xa, xb = sorted((x, inner))
    g.box(bone, f"{bone}_axle", (xa, y - .72, z - .72), (xb, y + .72, z + .72), "oiled")
    octagon(g, bone, bone, center, radius, 3.72, material, "x")
    outer = x + (1.94 if x > 0 else -1.94)
    hub = 1.02 if material == "road" else 1.33
    g.box(bone, f"{bone}_hub", (outer - .51, y - hub, z - hub),
          (outer + .51, y + hub, z + hub), "hub", axis="x", angle=45)


def chassis(g):
    hull = "hull"
    g.box(hull, "belly", (-12.75, 6.26, -33.8), (12.75, 16.15, 37.5), "lower")
    g.box(hull, "transmission_case", (-12.7, 10.1, -42), (12.7, 15.9, -31.8), "lower")
    g.box(hull, "nose", (-13.45, 12.05, -44.16), (13.45, 16.02, -40.25), "armor")
    armor_plate(g, "lower_glacis", -13.32, 13.32, (-43.5, 12.55), (-33, 6.65), 1.05, "lower")
    armor_plate(g, "glacis", -15, 15, (-43.38, 15.98), (-25.51, 20.85), 1.35, "armor")
    g.box(hull, "fighting_compartment", (-13.65, 15.25, -26.4), (13.65, 20.66, 36.4), "armor")
    g.box(hull, "roof", (-13.45, 20.56, -25.7), (13.45, 21.14, 38.25), "armor")
    g.box(hull, "stern", (-13.35, 12.05, 36), (13.35, 18.05, 44.16), "armor")
    armor_plate(g, "stern_bevel", -13.33, 13.33, (37.6, 20.83), (43.8, 17.7), 1.06, "armor")
    armor_plate(g, "stern_lower", -12.72, 12.72, (36.1, 6.46), (43.05, 12.4), 1.1, "lower")

    for side, sign in (("l", -1), ("r", 1)):
        def side_box(name, x0, x1, y0, y1, z0, z1, material, **rotation):
            left, right = sorted((sign * x0, sign * x1))
            g.box(hull, f"{side}_{name}", (left, y0, z0), (right, y1, z1), material, **rotation)

        side_box("shoulder", 12.78, 16.38, 17.6, 20.3, -25.65, 37.55,
                 "armor", axis="z", angle=-32 * sign)
        side_box("mudguard", 12.5, 18.64, 17.75, 18.44, -38.6, 40.12, "fender")
        side_box("fender_lip", 18.08, 18.64, 17.24, 17.75, -33.5, 37.35, "lower")
        side_box("fender_nose", 13.0, 18.5, 17.34, 18.02, -42.25, -38.28,
                 "fender", axis="x", angle=-16)
        side_box("fender_tail", 13.0, 18.45, 17.2, 17.95, 39.63, 43.48,
                 "fender", axis="x", angle=13)
        # Mufflers sit over the rear fenders, behind perforated steel shields.
        side_box("muffler_body", 14.75, 17.7, 18.45, 20.8, 24.2, 38.7, "muffler")
        side_box("exhaust_outlet", 15.62, 17.19, 18.77, 20.02, 38.71, 42.19, "pipe")
        side_box("exhaust_inlet", 14.25, 16.9, 18.76, 20.1, 21.1, 24.25, "pipe")
        side_box("muffler_band_front", 14.64, 17.78, 18.39, 20.87, 24.88, 25.62, "oiled")
        side_box("muffler_band_rear", 14.64, 17.78, 18.39, 20.87, 36.65, 37.39, "oiled")
        side_box("deck_grille", 4.18, 11.36, 21.03, 21.6, 22.65, 35.7, "grille")
        side_box("tow_eye", 7.95, 10.1, 11.8, 13.38, -44.05, -42.9, "oiled")
        track(g, side, 15.93 * sign)
        side_box("bogie_rail", 12.45, 15.64, 10.52, 13.4, -20.85, 20.61, "suspension")
        side_box("bogie_cover", 14.35, 15.86, 11.28, 13.22, -13.9, 13.85, "oiled")
        side_box("leading_spring", 13.66, 15.61, 9.37, 11.04, -33.85, -22.13,
                 "spring", axis="x", angle=15)
        side_box("trailing_spring", 13.66, 15.61, 9.37, 11.04, 22.13, 33.85,
                 "spring", axis="x", angle=-15)
        for i, z in enumerate((-27.5, -16.55, -5.5, 5.5, 16.55, 27.5), 1):
            wheel(g, side, f"road_{i:02}", 15.64 * sign, 6.54, z, 5.33, "road")
        wheel(g, side, "drive", 15.58 * sign, 11.2, -34.65, 6.13, "sprocket")
        wheel(g, side, "idler", 15.58 * sign, 10.72, 34.93, 6.05, "idler")
        for i, z in enumerate((-22.3, 0.0, 22.3), 1):
            bone = f"wheel_{side}_return_{i:02}"
            center = (14.55 * sign, 15.06, z)
            g.bone(bone, center, "hull")
            x, y, z = center
            g.box(bone, f"{bone}_body", (x - 1.46, y - 1.48, z - 1.48),
                  (x + 1.46, y + 1.48, z + 1.48), "oiled", axis="x", angle=45)

    g.box(hull, "driver_hood", (3.8, 19.18, -29.05), (13.85, 23.04, -20.1), "armor")
    g.box(hull, "driver_visor", (5.13, 21.2, -29.28), (12.66, 22.35, -28.86), "slit")
    g.box(hull, "bow_mount", (-12.65, 18.72, -27.05), (-6.61, 22.13, -21.15), "armor")
    g.box(hull, "bow_visor", (-11.95, 20.82, -27.22), (-8.37, 21.64, -26.75), "slit")
    g.box(hull, "bow_port", (-10.62, 18.15, -28.3), (-7.25, 20.93, -25.85), "lower")
    g.box(hull, "bow_mg", (-9.52, 19.08, -31.45), (-8.49, 20.12, -27.5), "pipe")
    g.box(hull, "headlamp_case", (-12.75, 16.85, -38.4), (-10.33, 19.02, -36.0), "oiled")
    g.box(hull, "headlamp_glass", (-12.41, 17.18, -38.56), (-10.65, 18.74, -38.3), "glass")
    g.box(hull, "deck_panel", (-3.36, 21.09, 19.24), (3.36, 21.48, 37.68), "armor")
    g.box(hull, "jack_block", (-11.55, 20.94, 12.8), (-6.6, 21.91, 17.61), "grille")
    g.bone("hatch_driver", (5.25, 23.04, -21.44), hull)
    g.box("hatch_driver", "driver_roof_hatch", (5.06, 22.99, -27.38),
          (12.74, 23.47, -20.96), "armor")
    g.bone("hatch_engine", (0, 21.14, 36.8), hull)
    g.box("hatch_engine", "engine_access", (-3.02, 21.4, 23.2),
          (3.02, 21.74, 36.76), "armor")


def turret(g):
    center = (2.6, 21.28, -4.64)
    g.bone("turret", center, "hull")

    def box(name, start, end, material="armor"):
        g.box("turret", name, start, end, material)

    octagon(g, "turret", "turret_ring", center, 9.02, .85, "lower", "y")
    # Overlapping clipped plates shape the compact, asymmetrical turret.
    box("turret_spine", (-4.85, 21.63, -18.98), (10.77, 30.37, 9.82))
    box("turret_mid", (-7.45, 21.78, -11.8), (12.75, 30.55, 5.52))
    for name, x, z, angle, length, half in (
        ("turret_front_l", -3.59, -13.58, -24, 11.72, 3.02),
        ("turret_front_r", 9.89, -13.18, 16, 10.24, 2.82),
        ("turret_rear_l", -3.41, 5.31, 34, 8.66, 2.72),
        ("turret_rear_r", 9.75, 5.45, -29, 8.06, 2.91),
    ):
        g.box("turret", name, (x - half, 21.72, z - length / 2),
              (x + half, 30.48, z + length / 2), "armor", axis="y", angle=angle)
    box("turret_roof", (-5.62, 30.23, -12.45), (11.03, 31.07, 8.64))
    box("sight_port", (-4.45, 26.64, -19.04), (-1.18, 27.64, -18.73), "slit")
    box("turret_rear_port", (6.45, 24.85, 9.46), (10.51, 28.34, 10.74), "lower")
    box("turret_rear_mg", (7.82, 25.91, 10.38), (8.92, 27.08, 13.01), "pipe")

    octagon(g, "turret", "cupola", (6.82, 32.79, 3.1), 4.31, 4.08, "cupola", "y")
    g.bone("hatch_commander", (6.82, 34.83, 6.62), "turret")
    octagon(g, "hatch_commander", "cupola_lid", (6.82, 35.24, 3.1), 4.16, .88, "armor", "y")
    g.box("hatch_commander", "cupola_seam", (2.64, 35.61, 2.92),
          (10.88, 35.66, 3.19), "seam")
    g.bone("hatch_loader", (-4.3, 30.83, .65), "turret")
    g.box("hatch_loader", "loader_hatch", (-4.48, 30.88, -6.03), (1.25, 31.5, .7), "armor")

    rail = [(-9.23, 2.6), (-10, -13.35), (-8.1, -19.14), (-4.3, -22.55),
            (10.57, -22.55), (14.19, -19.03), (15.29, -12.45), (14.02, 2.45)]
    for i, ((xa, za), (xb, zb)) in enumerate(zip(rail, rail[1:])):
        x, z = (xa + xb) / 2, (za + zb) / 2
        half = hypot(xb - xa, zb - za) / 2 + .17
        g.box("turret", f"radio_rail_{i + 1}", (x - .33, 32.76, z - half),
              (x + .33, 33.42, z + half), "rail", axis="y",
              angle=degrees(atan2(xb - xa, zb - za)))
    for i, (x, z) in enumerate((rail[0], rail[2], rail[5], rail[7])):
        inward = .5 if x < 0 else -.5
        box(f"radio_foot_{i + 1}", (x - .45 + inward, 27.72, z - .48),
            (x + .45 + inward, 33.03, z + .48), "rail")
        # The feet bracket the turret wall under the overhanging rail.
        x0, x1 = sorted((x, x + 2.9 * inward / .5))
        box(f"radio_bracket_{i + 1}", (x0 - .33, 28.38, z - .45),
            (x1 + .33, 29.1, z + .45), "rail")

    g.bone("gun", (3.15, 26.03, -18.57), "turret")
    g.box("gun", "mantlet", (-.46, 23.33, -20.31), (6.72, 28.55, -17.89), "armor")
    g.box("gun", "sleeve", (1.35, 24.11, -29.08), (4.96, 26.39, -19.95), "sleeve")
    g.box("gun", "sleeve_collar", (1.10, 23.97, -29.34), (5.17, 26.52, -28.41), "oiled")
    g.box("gun", "barrel_stub", (1.88, 25.74, -31.62), (4.42, 27.83, -20.08), "pipe")
    g.box("gun", "muzzle_face", (1.75, 25.62, -31.96), (4.55, 27.96, -31.27), "muzzle")


def build(g):
    g.bone("root")
    g.bone("hull")
    chassis(g)
    turret(g)


PALETTE = {
    "khaki": (135, 119, 77), "field": (82, 93, 65), "earth": (110, 78, 58),
    "yellow": (191, 156, 79), "oiled": (68, 66, 58), "pipe": (77, 70, 59),
    "rail": (94, 89, 65), "slit": (46, 46, 38), "seam": (58, 54, 45),
    "glass": (187, 178, 137), "hub": (116, 107, 74), "muffler": (103, 84, 64),
    "grille": (90, 86, 61), "track": (77, 73, 62), "muzzle": (91, 85, 72),
    "sleeve": (97, 96, 75), "suspension": (71, 72, 54), "spring": (85, 79, 64),
}


def camouflage(x, y, z):
    # World-space patches and sweeping ochre lines continue across adjacent panels.
    d = sin(.151 * z + .45 * sin(.23 * x) + .215 * y)
    d += .72 * sin(.23 * x - .046 * z + .31 * y) + .32 * cos(.13 * z - .24 * x - .145 * y)
    key = "field" if d > .45 else "earth" if d < -.5 else "khaki"
    stripe = -3.1 + 4.6 * sin(.071 * z + .092 * (y - 20)) + .11 * (y - 20)
    crossing = -4.2 + .45 * x + 3.1 * sin(.20 * x + .091 * y) + .61 * (y - 22)
    if abs(x - stripe) < .86 or abs(z - crossing) < 1.05:
        key = "yellow"
    return PALETTE[key]


def paint(sample, rng):
    cube, side, (x, y, z), u, v = sample.cube, sample.face, sample.point, sample.u, sample.v
    material = cube.material
    noise = rng.randint(-4, 4) + 3 * (sin(.51 * x + .41 * z) + cos(.71 * y - .24 * z))
    if material in ("armor", "cupola", "fender", "lower"):
        color = camouflage(x, y, z)
        noise += {"armor": 0, "cupola": 1, "fender": -7, "lower": -22}[material]
        noise += 5 * (min(u, v, 1 - u, 1 - v) < .055) - 4 * (v > .89 and side != "up")
        if cube.name == "nose" and side == "north":
            # The small front plate star is painted on the atlas with a period metal finish.
            sx, sy = (u - .49) * 26.9, (.52 - v) * 3.97
            radius, angle = hypot(sx, sy), atan2(sx, sy)
            within = (angle + pi / 5) % (2 * pi / 5) - pi / 5
            tip = .95 / (cos(within) + tan(2 * pi / 5) * abs(sin(within)))
            if radius < tip:
                color = (192, 157, 83)
        if material == "cupola" and side not in ("up", "down"):
            noise -= 38 * (33.48 < y < 34.17 and .27 < u < .73)
    elif material in ("road", "sprocket", "idler"):
        py, pz = cube.pivot[1:]
        r = hypot(y - py, z - pz) / ((cube.end[1] - cube.start[1]) / 2)
        color = (104, 98, 70) if r < .74 else (61, 62, 53)
        noise += 17 * (.71 < r < .81) - 12 * (.36 < r < .53)
        if material != "road":
            spoke = cos(8 * atan2(y - py, z - pz))
            noise += 15 * (.32 < r < .85 and spoke > .25)
            noise += 15 * (material == "sprocket" and .86 < r)
    else:
        color = PALETTE[material]
        if material == "track":
            if side in ("up", "down"):
                noise += 32 * (.21 < v < .67 and .10 < u < .91) - 17 * (v < .16 or v > .83)
                noise += 11 * (.42 < u < .58 and v > .28)
            else:
                noise += 24 * (.22 < u < .74) - 12 * (u < .15 or u > .85)
        elif material in ("grille", "muffler") and side in ("up", "east", "west"):
            noise -= 28 * (int(z * 1.14) % 3 != 0) + 11 * (min(u, v, 1 - u, 1 - v) < .1)
        elif material in ("pipe", "muzzle") and side in ("north", "south"):
            if hypot(u - .5, v - .5) < (.29 if material == "muzzle" else .34):
                color = (34, 32, 27)
        elif material == "spring":
            noise += 20 if int((z + y * .45) * 1.6) % 2 else -16
        elif material == "sleeve":
            noise += 12 * (side == "up") + 8 * (v < .25) - 15 * (v > .73)
        elif material == "slit":
            noise -= 13 * (.09 < u < .91 and .23 < v < .77)
    return tuple(max(0, min(255, round(channel + noise))) for channel in color)
