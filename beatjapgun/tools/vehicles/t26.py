"""Chinese-service T-26 Model 1933 with a cylindrical radio turret."""

from math import atan2, cos, degrees, hypot, pi, sin, sqrt, tan

SPEC = {
    "zh_cn": "T-26 轻型坦克",
    "en_us": "T-26 Light Tank",
    "preview_title": "T-26 Light Tank",
    "preview_subtitle": "MODEL 1933 / CHINESE SERVICE",
    "texture_size": 512,
    "texels_per_unit": 1.95,
    "seed": 261933,
}

# Spanish Army Mod. 1933 sheet: hull length 4.62 m, width 2.44 m,
# height to the turret roof 2.24 m, and track width 0.254 m.
HULL_END = 4.62 * 8
FENDER_EDGE = 2.44 * 8
ROOF = 2.24 * 16
RING = (-3.8, 23.05, -6.1)
TRACK_HALF = .254 * 8


def profile_bar(g, bone, name, xa, xb, a, b, thickness, material, overlap=0):
    """Place a flat bar between two (Z, Y) stations."""
    za, ya = a
    zb, yb = b
    y, z = (ya + yb) / 2, (za + zb) / 2
    half_length = hypot(zb - za, yb - ya) / 2 + overlap
    g.box(bone, name, (xa, y - thickness / 2, z - half_length),
          (xb, y + thickness / 2, z + half_length), material,
          axis="x", angle=-degrees(atan2(yb - ya, zb - za)))


def sloped_armor(g, name, half_width, a, b, thickness):
    """Keep the exposed plate on the given slope and fill the hull below it."""
    dz, dy = b[0] - a[0], b[1] - a[1]
    offset = thickness / (2 * hypot(dz, dy))
    centerline = [(z + dy * offset, y - dz * offset) for z, y in (a, b)]
    profile_bar(g, "hull", name, -half_width, half_width, *centerline, thickness, "armor")


def octagon(g, bone, name, center, radius, depth, material, axis="x"):
    """Four crossed cuboids give an octagon with slightly staggered end faces."""
    index = "xyz".index(axis)
    for i, angle in enumerate((0, 45, 90, 135)):
        extents = [0.0, 0.0, 0.0]
        extents[index] = depth / 2 - i * .014
        extents[(index + 1) % 3] = radius
        extents[(index + 2) % 3] = radius * (sqrt(2) - 1)
        g.box(bone, f"{name}_{i + 1}",
              tuple(c - e for c, e in zip(center, extents)),
              tuple(c + e for c, e in zip(center, extents)), material,
              axis=axis, angle=angle, pivot=center)


def hull(g):
    g.box("hull", "lower_tub", (-13.0, 5.8, -30.0), (13.0, 15.5, 31.4), "lower")
    g.box("hull", "transmission", (-13.25, 9.0, -35.85), (13.25, 15.05, -29.7), "lower")
    g.box("hull", "nose_plate", (-13.3, 11.9, -HULL_END), (13.3, 15.45, -34.9), "armor")
    profile_bar(g, "hull", "lower_nose", -13.29, 13.29,
                (-36.45, 12.07), (-29.9, 5.94), .83, "lower")
    sloped_armor(g, "glacis", 14.0, (-36.85, 15.43), (-21.82, 20.37), 5.7)
    g.box("hull", "fighting_compartment", (-13.8, 15.12, -21.93),
          (13.8, 22.82, 11.35), "armor")
    g.box("hull", "fighting_deck", (-13.72, 22.74, -19.2),
          (13.72, 23.04, 11.52), "deck")
    g.box("hull", "engine_bay", (-13.83, 13.5, 10.8), (13.83, 18.45, 31.05), "armor")
    g.box("hull", "engine_deck", (-13.72, 18.2, 10.8), (13.72, 18.78, 30.55), "deck")
    sloped_armor(g, "rear_deck_slope", 13.79, (30.31, 18.6), (36.85, 14.69), 5.2)
    g.box("hull", "rear_plate", (-13.3, 9.1, 34.6), (13.3, 14.57, HULL_END), "lower")
    profile_bar(g, "hull", "rear_lower_plate", -13.21, 13.21,
                (31.2, 5.97), (36.68, 9.36), .72, "lower")

    # Driver to the right of the turret; the front visor opens from its upper hinge.
    g.box("hull", "driver_surround", (4.25, 18.75, -23.02), (13.3, 23.42, -18.98), "armor")
    g.bone("hatch_driver", (8.85, 22.93, -23.08), "hull")
    g.box("hatch_driver", "driver_hatch", (4.67, 19.06, -23.36),
          (12.98, 23.14, -22.97), "hatch")
    g.box("hatch_driver", "driver_viewport", (6.05, 21.38, -23.56),
          (11.59, 22.04, -23.28), "slit")
    g.bone("hatch_engine", (-1.25, 18.81, 28.98), "hull")
    g.box("hatch_engine", "engine_access", (-7.1, 18.76, 14.25),
          (4.63, 19.15, 29.03), "hatch")
    g.box("hull", "radiator_grille", (6.25, 18.7, 14.1), (12.3, 19.12, 27.15), "grille")
    for x in (-8.4, 5.5):
        g.box("hull", f"muffler_mount_{'l' if x < 0 else 'r'}",
              (x - .62, 18.24, 29.5), (x + .62, 19.27, 31.63), "steel")
    g.box("hull", "muffler", (-11.8, 19.12, 29.38), (8.9, 20.85, 32.05), "exhaust")
    g.box("hull", "exhaust_tip", (-13.2, 19.42, 30.06), (-11.72, 20.36, 31.4), "steel")

    g.box("hull", "headlamp_mount", (8.18, 16.8, -32.33),
          (9.46, 17.81, -31.38), "steel")
    octagon(g, "hull", "headlamp", (8.82, 18.61, -31.9), 1.16, 1.12, "lamp", "z")
    for side, sign in (("l", -1), ("r", 1)):
        left, right = sorted((sign * 13.35, sign * FENDER_EDGE))
        g.box("hull", f"fender_{side}", (left, 15.9, -30.55), (right, 16.52, 30.92), "fender")
        profile_bar(g, "hull", f"fender_nose_{side}", left, right,
                    (-36.25, 14.62), (-30.49, 16.23), .61, "fender")
        profile_bar(g, "hull", f"fender_tail_{side}", left, right,
                    (30.86, 16.22), (36.04, 14.27), .61, "fender")
        x = sign * 8.42
        g.box("hull", f"tow_lug_{side}", (x - .87, 11.85, -36.91),
              (x + .87, 13.16, -35.89), "steel")
        running_gear(g, side, sign)


def wheel(g, side, label, center, radius, width, material):
    bone = f"wheel_{side}_{label}"
    g.bone(bone, center, "hull")
    octagon(g, bone, f"{bone}_rim", center, radius, width, material)


def running_gear(g, side, sign):
    x = sign * 17.08
    track = f"track_{side}"
    g.bone(track, (x, 7.5, 0), "hull")
    # The short facets wrap the raised sprocket and idler, while a painted link
    # pattern supplies the repeated pitch along the two straight track runs.
    path = [
        (-24.4, .47), (24.7, .47), (29.75, 2.17), (33.72, 4.6),
        (35.38, 7.41), (35.3, 10.31), (33.54, 12.92), (30.3, 14.46),
        (-30.75, 14.75), (-34.1, 13.94), (-36.12, 11.47),
        (-36.55, 8.68), (-35.1, 5.7), (-30.2, 2.31), (-24.4, .47),
    ]
    for i, (a, b) in enumerate(zip(path, path[1:]), 1):
        profile_bar(g, track, f"{track}_run_{i:02}", x - TRACK_HALF, x + TRACK_HALF,
                    a, b, .94, "track", overlap=0 if i in (1, 2, len(path) - 1) else .16)

    wheel(g, side, "drive", (x, 9.55, -31.55), 4.66, 2.86, "sprocket")
    wheel(g, side, "idler", (x, 8.15, 30.65), 4.36, 2.82, "idler")
    for i, z in enumerate((-21.8, -.2, 21.4), 1):
        wheel(g, side, f"return_{i:02}", (x, 12.2, z), 1.88, 2.13, "roller")

    inner, outer = sorted((sign * 13.02, sign * 16.4))
    strut_a, strut_b = sorted((sign * 15.13, sign * 16.30))
    for pair, z in enumerate((-20.75, -6.92, 6.92, 20.75), 1):
        g.box("hull", f"{side}_bogie_{pair}", (inner, 6.9, z - 1.31),
              (outer, 10.38, z + 1.31), "bracket")
        g.box("hull", f"{side}_spring_{pair}", (strut_a, 7.93, z - 4.57),
              (strut_b, 9.45, z + 4.57), "spring")
        for end, offset in enumerate((-3.11, 3.11)):
            profile_bar(g, "hull", f"{side}_arm_{pair}_{end + 1}", strut_a, strut_b,
                        (z, 7.68), (z + offset, 3.78), 1.68, "bracket", .12)
            number = (pair - 1) * 2 + end + 1
            wheel(g, side, f"road_{number:02}", (x, 3.75, z + offset), 3.19, 2.67, "road")


def turret_shell(g):
    # The circular forebody gives way to the elongated, rounded radio bustle.
    # The straight side facets also provide a flat surface for the insignia.
    outline = [
        (-5.6, -10.8), (5.6, -10.8), (8.95, -8.1), (10.7, -4.35),
        (10.7, 5.5), (9.55, 12.1), (6.5, 17.35), (-6.5, 17.35),
        (-9.55, 12.1), (-10.7, 5.5), (-10.7, -4.35), (-8.95, -8.1),
    ]
    x, y, z = RING
    g.box("turret", "turret_roof_core", (x - 7.3, y + .57, z - 7.9),
          (x + 7.3, ROOF, z + 14.25), "turret")
    for i, ((xa, za), (xb, zb)) in enumerate(zip(outline, outline[1:] + outline[:1])):
        dx, dz = xb - xa, zb - za
        length = hypot(dx, dz)
        inset = 3.65
        cx = x + (xa + xb) / 2 - dz * inset / (2 * length)
        cz = z + (za + zb) / 2 + dx * inset / (2 * length)
        # Use separate heights for the coplanar-looking overlaps in the roof.
        # Every outer facet still meets the same roof line at game scale.
        g.box("turret", f"turret_plate_{i:02}",
              (cx - inset / 2, y + .55 - i * .004, cz - length / 2),
              (cx + inset / 2, ROOF - (i + 1) * .004, cz + length / 2),
              "marked" if i in (3, 9) else "turret",
              axis="y", angle=degrees(atan2(dx, dz)))


def radio_rail(g):
    x, _, z = RING
    points = [
        (-10.8, -8.0), (-12.55, -3.7), (-12.55, 6.55), (-11.7, 12.9),
        (-8.1, 18.95), (8.1, 18.95), (11.7, 12.9), (12.55, 6.55),
        (12.55, -3.7), (10.8, -8.0),
    ]
    for i, ((xa, za), (xb, zb)) in enumerate(zip(points, points[1:]), 1):
        cx, cz = x + (xa + xb) / 2, z + (za + zb) / 2
        half = hypot(xb - xa, zb - za) / 2 + .21
        g.box("turret", f"aerial_{i:02}", (cx - .27, 35.7 + i * .006, cz - half),
              (cx + .27, 36.24 + i * .006, cz + half), "aerial",
              axis="y", angle=degrees(atan2(xb - xa, zb - za)))

    for i, (px, pz, dx, dz) in enumerate((
        (-12.55, -3.7, 2.47, 0), (-12.43, 7.45, 2.48, 0), (-8.1, 18.95, .73, -3.2),
        (8.1, 18.95, -.73, -3.2), (12.43, 7.45, -2.48, 0), (12.55, -3.7, -2.47, 0),
    ), 1):
        cx, cz = x + px, z + pz
        g.box("turret", f"aerial_post_{i}", (cx - .24, 32.93, cz - .24),
              (cx + .24, 35.98, cz + .24), "aerial")
        run = hypot(dx, dz)
        g.box("turret", f"aerial_stay_{i}", (cx + dx / 2 - .26, 32.89, cz + dz / 2 - run / 2 - .16),
              (cx + dx / 2 + .26, 33.41, cz + dz / 2 + run / 2 + .16), "aerial",
              axis="y", angle=degrees(atan2(dx, dz)))


def turret(g):
    x, y, z = RING
    g.bone("turret", RING, "hull")
    octagon(g, "turret", "turret_ring", (x, y + .32, z), 8.64, .76, "lower", "y")
    turret_shell(g)
    radio_rail(g)
    for name, xa, xb, hinge in (
        ("commander", x - 6.83, x - .62, x - 6.72),
        ("loader", x + .20, x + 6.48, x + 6.37),
    ):
        bone = f"hatch_{name}"
        g.bone(bone, (hinge, ROOF + .16, z + 3.2), "turret")
        g.box(bone, f"{name}_roof_hatch", (xa, ROOF - .03, z - 1.5),
              (xb, ROOF + .46, z + 8.1), "hatch")
    octagon(g, "turret", "panoramic_sight", (x - 4.4, 36.46, z - 5.73),
            .94, 1.58, "sight", "y")
    g.box("turret", "ventilator", (x + 2.83, ROOF - .06, z + 9.63),
          (x + 5.55, ROOF + .59, z + 12.15), "vent")

    gx, gy, gz = x + .65, 29.56, z - 10.8
    g.bone("gun", (gx, gy, gz), "turret")
    g.box("gun", "mantlet", (gx - 3.85, gy - 2.55, gz - 1.34),
          (gx + 4.88, gy + 2.75, gz + .22), "mantlet")
    octagon(g, "gun", "gun_collar", (gx, gy, gz - 1.62), 1.31, 1.7, "mantlet", "z")
    g.box("gun", "barrel_shank", (gx - .79, gy - .79, -27.8),
          (gx + .79, gy + .79, gz - 1.9), "barrel")
    g.box("gun", "barrel", (gx - .60, gy - .60, -43.48),
          (gx + .60, gy + .60, -27.66), "barrel")
    g.box("gun", "muzzle", (gx - .61, gy - .61, -43.62),
          (gx + .61, gy + .61, -43.46), "muzzle")
    g.box("gun", "coaxial_port", (gx + 2.7, gy - .66, gz - 1.65),
          (gx + 4.04, gy + .68, gz - 1.25), "slit")
    g.box("gun", "coaxial_jacket", (gx + 3.12, gy - .27, gz - 3.26),
          (gx + 3.64, gy + .25, gz - 1.62), "steel")


def build(g):
    g.bone("root")
    g.bone("hull")
    hull(g)
    turret(g)


COLORS = {
    "armor": (84, 101, 64), "deck": (92, 107, 71), "turret": (87, 103, 65),
    "marked": (87, 103, 65), "fender": (82, 96, 63), "hatch": (96, 111, 73),
    "mantlet": (76, 91, 57), "lower": (67, 79, 55), "aerial": (87, 101, 67),
    "barrel": (76, 88, 57), "muzzle": (102, 107, 81), "bracket": (67, 77, 53),
    "spring": (83, 88, 63), "track": (68, 67, 57), "rubber": (48, 50, 43),
    "steel": (65, 68, 54), "lamp": (82, 96, 65), "slit": (35, 41, 32),
    "grille": (72, 83, 53), "exhaust": (83, 73, 53), "sight": (65, 82, 52),
    "vent": (72, 86, 57),
}


def roundel_sample(horizontal, vertical, ground):
    radius = hypot(horizontal, vertical)
    if radius >= 3.15:
        return ground
    angle = atan2(horizontal, vertical)
    sector = (angle + pi / 12) % (pi / 6) - pi / 12
    tip = 2.63 / (cos(sector) + tan(5 * pi / 12) * abs(sin(sector)))
    if radius < 1.27 or 1.50 < radius < tip:
        return (219, 218, 198)
    return (45, 70, 112)


def roundel(horizontal, vertical, ground):
    # Supersample the fine white rays and the edge of the painted roundel.
    offsets = (-.375, -.125, .125, .375)
    density = SPEC["texels_per_unit"]
    samples = [roundel_sample(horizontal + dx / density, vertical + dy / density, ground)
               for dx in offsets for dy in offsets]
    return tuple(round(sum(channel) / len(samples)) for channel in zip(*samples))


def paint(sample, rng):
    cube, face, (x, y, z), u, v = sample.cube, sample.face, sample.point, sample.u, sample.v
    material = cube.material
    side_face = face not in ("up", "down")
    edge = min(u, v, 1 - u, 1 - v)
    color = COLORS.get(material, COLORS["armor"])
    tone = 0

    if material in ("armor", "deck", "turret", "marked", "hatch", "fender", "lower", "mantlet"):
        if side_face:
            tone += 4 if v < .085 else -7 if v > .87 else 0
        if material == "hatch" and face == "up":
            tone -= 11 * (edge < .075)
            tone += 11 * (.15 < u < .31 and .15 < v < .26)
        if material == "marked" and face in ("east", "west"):
            dx, dy = z - (RING[2] + .47), y - 29.82
            if hypot(dx, dy) < 3.44:
                return roundel(dx, dy, color)
        if cube.name == "glacis" and face == "up":
            tone -= 12 * (.22 < v < .27 or .72 < v < .77)
        if material == "fender" and face == "up" and min(u, 1 - u) < .13:
            tone += 8
        if edge < .085 and rng.random() < .043:
            tone += 9
    elif material in ("road", "roller", "sprocket", "idler"):
        dy, dz = y - cube.pivot[1], z - cube.pivot[2]
        radius = hypot(dy, dz) / ((cube.end[1] - cube.start[1]) / 2)
        if radius > .77:
            color = COLORS["rubber"] if material in ("road", "roller") else COLORS["steel"]
            tone += 9 * (.78 < radius < .88)
        elif radius < .31:
            color = (115, 124, 84) if radius < .22 else (70, 83, 56)
        else:
            color = (83, 98, 64)
            if material in ("sprocket", "idler") and cos(7 * atan2(dy, dz)) < -.14:
                color = (52, 60, 44)
    elif material == "track":
        length = cube.end[2] - cube.start[2]
        phase = (v if not side_face else u) * max(1, round(length / 1.71)) % 1
        if face in ("up", "down"):
            tone += 11 if .25 < phase < .78 and .11 < u < .91 else -5
        elif face in ("east", "west"):
            tone += 12 if .18 < phase < .66 else -6
        else:
            tone -= 5
    elif material == "spring":
        tone += 9 if side_face and v < .43 else -6
    elif material == "grille" and face == "up":
        tone -= 31 * (.11 < u < .89 and int(v * 17) % 2 == 1)
    elif material == "lamp" and face == "north":
        if hypot(x - 8.82, y - 18.61) < .84:
            color = (183, 176, 137)
    elif material == "muzzle" and face == "north":
        color = (35, 39, 31) if hypot(u - .5, v - .5) < .39 else COLORS["muzzle"]
    elif material == "barrel" and face == "up":
        tone += 9
    return tuple(channel + tone for channel in color)
