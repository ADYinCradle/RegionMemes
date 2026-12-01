"""Type 95 Ha-Go in its standard four-road-wheel configuration."""

from math import atan2, cos, degrees, hypot, pi, sin, sqrt, tan


SPEC = {
    "zh_cn": "九五式轻战车",
    "en_us": "Type 95 Ha-Go",
    "preview_subtitle": "LIGHT TANK / 37 MM",
    "texture_size": 512,
    "texels_per_unit": 1.7,
    "seed": 950037,
}

# Envelope in model units (16 units per metre), based on the Ha-Go
# dimensions table and the Australian War Memorial's conserved example.
HALF_WIDTH = 16.56
HALF_LENGTH = 35.04
TRACK_CENTER = 14.52
TRACK_HALF = 2.04
ROAD_STATIONS = (-14.6, -5.2, 5.2, 14.6)


def octagon(g, bone, name, center, radius, depth, material, axis):
    """Cross four bars to give a flat-ended octagonal silhouette."""
    axial = "xyz".index(axis)
    for i in range(4):
        extent = [radius, radius, radius]
        extent[axial] = depth / 2 - .018 * i
        extent[(axial + 2) % 3] = radius * (sqrt(2) - 1)
        g.box(bone, f"{name}_{i + 1}", tuple(c - e for c, e in zip(center, extent)),
              tuple(c + e for c, e in zip(center, extent)), material,
              axis=axis, angle=45 * i, pivot=center)


def section(g, bone, name, left, right, a, b, thickness, material, overlap=0):
    """Span two (Z, Y) points with a plate that runs across X."""
    dz, dy = b[0] - a[0], b[1] - a[1]
    z, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    half = hypot(dz, dy) / 2 + overlap
    g.box(bone, name, (left, y - thickness / 2, z - half),
          (right, y + thickness / 2, z + half), material,
          axis="x", angle=-degrees(atan2(dy, dz)))


def running_gear(g, side, sign):
    track = f"track_{side}"
    x = sign * TRACK_CENTER
    g.bone(track, (x, 8, 0), "hull")
    # The upper run climbs to the front drive wheel and drops to the rear idler.
    line = [
        (-15.2, .58), (15.2, .58), (26.3, 4.45), (30.4, 5.12),
        (32.93, 7.72), (32.97, 11.16), (30.62, 13.93),
        (27.1, 14.87), (-13.7, 16.5), (-26.95, 17.84),
        (-30.95, 17.1), (-33.67, 14.83), (-34.17, 10.98),
        (-31.93, 7.3), (-27.64, 5.17), (-15.2, .58),
    ]
    for i, (a, b) in enumerate(zip(line, line[1:]), 1):
        # Square the bottom run at its ends so the contact patch stays at Y=0.
        overlap = 0 if i in (1, len(line) - 1) else .16
        section(g, track, f"{track}_run_{i:02}", x - TRACK_HALF, x + TRACK_HALF,
                a, b, 1.16, "track", overlap)

    inner, outer = sorted((sign * 10.3, sign * 13.0))
    for index, z in enumerate((-9.9, 9.9), 1):
        spring_end = z + (-9.9 if index == 1 else 9.9)
        za, zb = sorted((z, spring_end))
        g.box("hull", f"{side}_spring_cover_{index}", (inner, 10.4, za),
              (outer, 13.65, zb), "suspension")
        section(g, "hull", f"{side}_bell_crank_{index}", inner, outer,
                (z, 6.2), (z + (-2.4 if index == 1 else 2.4), 11.82), 2.15, "suspension")
        g.box("hull", f"{side}_bogie_beam_{index}", (inner, 4.25, z - 5.0),
              (outer, 6.14, z + 5.0), "suspension")
        # The equalizer is visible on the outer faces of each pair of road wheels.
        xa, xb = sorted((sign * 15.77, sign * 16.46))
        for end, offset in (("front", -4.7), ("rear", 4.7)):
            section(g, "hull", f"{side}_equalizer_{index}_{end}", xa, xb,
                    (z + offset, 5.46), (z, 7.27), 1.14, "link")

    for i, z in enumerate(ROAD_STATIONS, 1):
        wheel(g, side, sign, f"road_{i:02}", 5.46, z, 4.44, "road")
    wheel(g, side, sign, "drive", 12.49, -28.83, 5.05, "drive")
    wheel(g, side, sign, "idler", 9.69, 27.89, 4.72, "idler")
    wheel(g, side, sign, "return_01", 14.21, -12.1, 1.77, "return")
    wheel(g, side, sign, "return_02", 13.26, 11.4, 1.77, "return")


def wheel(g, side, sign, label, y, z, radius, material):
    bone = f"wheel_{side}_{label}"
    x = sign * TRACK_CENTER
    center = (x, y, z)
    g.bone(bone, center, "hull")
    inner, outer = sorted((sign * 10.9, x))
    g.box(bone, f"{bone}_axle", (inner, y - .52, z - .52),
          (outer, y + .52, z + .52), "suspension")
    octagon(g, bone, bone, center, radius, 2.85, material, "x")
    hub_radius = radius * (.32 if material == "road" else .27)
    hub_x = x + sign * 1.45
    g.box(bone, f"{bone}_hub",
          (hub_x - .40, y - hub_radius, z - hub_radius),
          (hub_x + .40, y + hub_radius, z + hub_radius),
          "hub", axis="x", angle=45)


def chassis(g):
    hull = "hull"
    g.box(hull, "lower_tub", (-11.35, 6.24, -25.7), (11.35, 15.25, 28.7), "lower")
    g.box(hull, "cast_nose", (-11.7, 12.7, -HALF_LENGTH), (11.7, 16.06, -25.0), "armor")
    section(g, hull, "bow_lower_plate", -11.45, 11.45, (-34.55, 13.02), (-25.4, 6.76),
            1.17, "lower")
    section(g, hull, "glacis", -12.25, 12.25, (-34.2, 16.12), (-18.15, 21.65),
            1.22, "armor")
    g.box(hull, "fighting_body", (-13.7, 14.85, -18.5), (13.7, 21.9, 11.8), "armor")
    g.box(hull, "fighting_roof", (-13.45, 21.64, -17.9), (13.45, 22.33, 11.88), "armor")
    g.box(hull, "engine_body", (-12.3, 14.15, 11.72), (12.3, 19.29, 31.3), "armor")
    section(g, hull, "engine_deck", -12.17, 12.17, (11.15, 21.75), (29.06, 19.25),
            1.0, "armor")
    section(g, hull, "stern_upper_plate", -12.22, 12.22, (28.83, 19.26), (34.65, 15.21),
            1.19, "armor")
    g.box(hull, "stern", (-11.88, 11.27, 28.35), (11.88, 15.4, HALF_LENGTH), "armor")
    section(g, hull, "stern_lower_plate", -11.33, 11.33, (28.03, 6.75), (34.63, 11.77),
            1.10, "lower")

    for side, sign in (("l", -1), ("r", 1)):
        rail_left, rail_right = sorted((sign * 11.62, sign * HALF_WIDTH))
        shoulder_left, shoulder_right = sorted((sign * 12.42, sign * 15.84))
        g.box(hull, f"{side}_sponson_bevel", (shoulder_left, 18.55, -17.72),
              (shoulder_right, 21.55, 10.9), "armor", axis="z", angle=-25 * sign)
        g.box(hull, f"{side}_fender", (rail_left, 17.94, -30.53),
              (rail_right, 18.61, 29.91), "fender")
        section(g, hull, f"{side}_fender_nose", rail_left, rail_right,
                (-34.73, 16.84), (-30.35, 18.26), .64, "fender")
        section(g, hull, f"{side}_fender_tail", rail_left, rail_right,
                (29.75, 18.25), (34.42, 16.87), .64, "fender")
        x = sign * 12.42
        g.box(hull, f"{side}_headlamp_case", (x - .98, 18.34, -30.9),
              (x + .98, 20.23, -28.94), "steel")
        g.box(hull, f"{side}_headlamp_lens", (x - .66, 18.67, -31.00),
              (x + .66, 19.88, -30.88), "glass")
        running_gear(g, side, sign)

    g.box(hull, "driver_hood", (1.06, 19.7, -21.18), (11.98, 24.74, -12.82), "armor")
    section(g, hull, "driver_bevel", 11.15, 13.5, (-20.3, 22.55),
            (-13.25, 23.85), 1.42, "armor")
    g.bone("hatch_driver", (6.5, 24.57, -20.97), hull)
    g.box("hatch_driver", "driver_face", (2.77, 20.53, -21.53),
          (10.82, 24.51, -21.06), "armor")
    g.box("hatch_driver", "driver_visor", (4.34, 22.82, -21.75),
          (9.35, 23.5, -21.47), "slit")
    g.box(hull, "driver_hinge", (3.23, 24.30, -21.36), (10.31, 24.86, -20.7), "steel")

    g.box(hull, "bow_casemate", (-12.18, 17.65, -24.86), (-2.45, 21.95, -17.85), "armor")
    section(g, hull, "bow_casemate_crown", -12.17, -2.46, (-24.56, 21.58),
            (-18.05, 22.23), .74, "armor")
    octagon(g, hull, "bow_ball_mount", (-7.59, 19.96, -24.96), 1.63, 1.47, "steel", "z")
    g.box(hull, "bow_mg_shroud", (-8.11, 19.46, -28.7), (-7.07, 20.46, -25.25), "steel")

    # The right-hand air outlet precedes the long muffler. The left guard carries stowage.
    g.box(hull, "side_louvres", (12.23, 18.66, 12.36), (12.77, 21.0, 20.31), "vent")
    octagon(g, hull, "muffler", (14.32, 20.12, 26.1), 1.69, 11.25, "muffler", "z")
    g.box(hull, "muffler_strap_front", (12.66, 18.47, 21.59),
          (15.99, 21.84, 22.22), "strap")
    g.box(hull, "muffler_strap_rear", (12.66, 18.47, 29.91),
          (15.99, 21.84, 30.56), "strap")
    g.box(hull, "tailpipe", (13.77, 19.48, 31.25), (14.87, 20.58, 34.69), "steel")
    g.box(hull, "tool_box", (-16.12, 18.60, 21.16), (-12.38, 20.07, 28.08), "fender")

    g.bone("hatch_engine", (4.51, 19.95, 27.73), hull)
    section(g, "hatch_engine", "engine_access", -.35, 9.37, (14.33, 21.76),
            (27.77, 19.88), .49, "armor")
    section(g, "hatch_engine", "engine_louvre", .7, 8.32, (16.16, 21.78),
            (25.91, 20.42), .35, "vent")


def turret(g):
    bone = "turret"
    g.bone(bone, (-3.42, 22.48, -3.1), "hull")
    octagon(g, bone, "turret_ring", (-3.42, 22.56, -3.1), 7.3, .63, "lower", "y")

    g.box(bone, "turret_core", (-8.68, 22.79, -10.18), (2.24, 33.94, 6.35), "armor")
    g.box(bone, "turret_crown", (-8.18, 33.76, -10.08), (2.12, 34.15, 6.39), "armor")
    # The flat face leans back. Behind it, the clipped perimeter tapers towards the roof.
    section(g, bone, "turret_face", -9.65, 2.62, (-12.08, 22.85), (-10.53, 33.93),
            .95, "turret_wall")
    outline = [
        (2.82, -12.46), (5.29, -8.42), (5.56, 1.65),
        (3.85, 6.05), (-.83, 9.67), (-6.2, 9.75), (-10.54, 7.13),
        (-12.42, 2.32), (-12.68, -6.96), (-9.85, -12.46),
    ]
    cx, cz = -3.42, -1.35
    for band, (bottom, top, scale) in enumerate((
        (22.78, 26.11, 1.00), (26.11, 29.35, .946),
        (29.35, 32.31, .888), (32.31, 34.00, .837),
    ), 1):
        for i, ((xa, za), (xb, zb)) in enumerate(zip(outline, outline[1:]), 1):
            dx, dz = xb - xa, zb - za
            half = hypot(dx, dz) * scale / 2 + .09
            x = cx + ((xa + xb) / 2 - cx) * scale
            z = cz + ((za + zb) / 2 - cz) * scale
            g.box(bone, f"turret_panel_{i:02}_{band}", (x - 3.85, bottom, z - half),
                  (x, top, z + half), "turret_wall",
                  axis="y", angle=degrees(atan2(dx, dz)), pivot=(x, (top + bottom) / 2, z))

    # Split round lid with each leaf hinged at the opposite outer edge.
    x, z = -4.46, .55
    octagon(g, bone, "cupola", (x, 34.63, z), 5.3, 1.68, "cupola", "y")
    for label, sign in (("l", -1), ("r", 1)):
        lid = f"hatch_commander_{label}"
        edge = x + 4.79 * sign
        g.bone(lid, (edge, 35.57, z), bone)
        for i, (reach, half) in enumerate(((2.62, 5.16), (4.11, 3.81), (5.02, 2.40)), 1):
            xa, xb = sorted((x + sign * .075, x + sign * reach))
            g.box(lid, f"{lid}_plate_{i}", (xa, 35.39, z - half),
                  (xb, 36.48 - .065 * (i - 1), z + half), "armor")
        g.box(lid, f"{lid}_hinge", (edge - .26, 35.45, z - 1.39),
              (edge + .26, 36.06, z + 1.39), "steel")

    port = (1.21, 27.54, 7.75)
    x, y, z = port
    for name, lo, hi, half_w, half_h, material in (
        ("turret_mg_mount", -1.02, .9, 1.55, 1.43, "steel"),
        ("turret_mg_shroud", .45, 3.98, .50, .50, "steel"),
    ):
        g.box(bone, name, (x - half_w, y - half_h, z + lo),
              (x + half_w, y + half_h, z + hi), material, axis="y", angle=38, pivot=port)

    x, y, z = -3.56, 28.54, -11.86
    g.bone("gun", (x, y, z), bone)
    g.box("gun", "mantlet", (x - 2.55, 25.91, -14.25),
          (x + 2.55, 30.98, -11.18), "mantlet")
    g.box("gun", "barrel_collar", (x - 1.10, y - 1.10, -16.8),
          (x + 1.10, y + 1.10, -14.14), "steel")
    g.box("gun", "barrel", (x - .63, y - .63, -30.13),
          (x + .63, y + .63, -16.56), "steel")
    g.box("gun", "muzzle", (x - .76, y - .76, -30.73),
          (x + .76, y + .76, -29.93), "muzzle")


def build(g):
    g.bone("root")
    g.bone("hull")
    chassis(g)
    turret(g)


PALETTE = {
    "khaki": (144, 126, 82), "green": (85, 96, 64), "brown": (114, 80, 58),
    "ochre": (185, 150, 74), "steel": (75, 72, 60), "slit": (43, 43, 35),
    "glass": (183, 179, 149), "muffler": (102, 79, 59), "strap": (77, 67, 53),
    "suspension": (93, 90, 67), "link": (117, 109, 80), "hub": (123, 114, 85), "vent": (90, 88, 65),
    "track": (80, 77, 67), "muzzle": (96, 89, 74),
}
ARMOR_SHIFT = {
    "armor": 0, "turret_wall": 0, "mantlet": -7, "cupola": -3,
    "fender": -7, "lower": -21,
}


def camouflage(x, y, z):
    field = sin(.133 * z + .15 * y + .43 * sin(.24 * x))
    field += .70 * sin(.2 * x - .065 * z + .19 * y) + .28 * cos(.29 * x + .12 * z)
    color = "green" if field > .40 else "brown" if field < -.42 else "khaki"
    stripe = -2.7 + 5.6 * sin(.080 * z + .105 * (y - 21)) - .20 * (y - 21)
    crossing = 1.7 + .64 * x + 2.9 * sin(.20 * x + .14 * y) - .69 * (y - 22)
    if abs(x - stripe) < .74 or abs(z - crossing) < .90:
        color = "ochre"
    return PALETTE[color]


def paint(sample, rng):
    cube, face, (x, y, z), u, v = sample.cube, sample.face, sample.point, sample.u, sample.v
    material = cube.material
    shade = 3 if face == "up" else -4
    if material in ARMOR_SHIFT:
        color = camouflage(x, y, z)
        shade += ARMOR_SHIFT[material]
        if material != "turret_wall" and face not in ("up", "down"):
            shade += 7 * (v < .045) - 10 * (v > .94)
        if material == "turret_wall" and face == "east" and cube.name.startswith("turret_panel_"):
            if 30.4 < y < 31.1 and .31 < u < .69 and cube.name.split("_")[2] in {"01", "02", "06", "08", "09"}:
                color = PALETTE["slit"]
            if 32.9 < y < 33.4 and abs((u * 4) % 1 - .5) < .14:
                shade += 10
        if cube.name == "cast_nose" and face == "north":
            # The small five-point front badge shares the sample vehicle's dull brass finish.
            sx, sy = x, y - 14.55
            angle = (atan2(sx, sy) + pi / 5) % (2 * pi / 5) - pi / 5
            tip = 1.02 / (cos(angle) + tan(2 * pi / 5) * abs(sin(angle)))
            if hypot(sx, sy) < tip:
                color = (188, 151, 76)
    elif material in {"road", "drive", "idler", "return"}:
        py, pz = cube.pivot[1:]
        radius = (cube.end[1] - cube.start[1]) / 2
        r = hypot(y - py, z - pz) / radius
        color = (108, 105, 77) if r < .78 else (59, 60, 52)
        shade += 15 * (.70 < r < .79) - 12 * (.35 < r < .51)
        if material in {"drive", "idler"}:
            color = (99, 101, 70) if material == "drive" else (112, 91, 69)
            spoke = cos(6 * atan2(y - py, z - pz))
            shade -= 28 * (.39 < r < .76 and spoke < .31)
            shade += 12 * (r >= .80)
    else:
        color = PALETTE[material]
        if material == "track":
            length = cube.end[2] - cube.start[2]
            rows = max(1, round(length / 1.52))
            along = v if face in ("up", "down") else u
            phase = along * rows % 1
            shade -= 19 * (phase < .26)
            shade += 21 * (.32 < phase < .74 and (face not in ("up", "down") or .14 < u < .86))
        elif material == "vent":
            phase = v if face in ("up", "down") else u
            shade -= 40 * ((phase * 7) % 1 < .48)
        elif material == "muzzle" and face == "north":
            shade -= 49 * (hypot(u - .5, v - .5) < .31)
        elif material == "muffler":
            shade -= 11 * (u < .2 or v > .84)

    wear = rng.choice((-4, 0, 0, 0, 0, 0, 4))
    return tuple(max(0, min(255, channel + shade + wear)) for channel in color)
