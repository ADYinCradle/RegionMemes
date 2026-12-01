"""Chinese Nationalist Mk.E Alternative B, standard early Tiger Company pattern.

Overall 4.877 × 2.413 × 2.159 m, including fenders and muffler:
https://derela.pl/vae.htm
Chinese production details and markings: https://derela.pl/vae2.htm
Right-side number 65: https://commons.wikimedia.org/wiki/File:Vickers_Mark_E_Type_B_in_Chinese_service.jpg
Left-side Tiger Company marking: https://commons.wikimedia.org/wiki/File:Vickers_Mark_E_in_Chinese_service_1937.jpg
"""

from math import atan2, cos, degrees, hypot, pi, sin, sqrt


SPEC = {
    "zh_cn": "维克斯 6 吨坦克",
    "en_us": "Vickers 6-Ton Tank",
    "preview_title": "Vickers 6-Ton Tank",
    "preview_subtitle": "MARK E / TYPE B / CHINESE NATIONALIST SERVICE",
    "texture_size": 512,
    "texels_per_unit": 1.92,
    "seed": 193706,
}

TURRET_X, TURRET_Z = -4.8, -8.1
TURRET_RADIUS = 10.95
WHEEL_X = 16.36
TRACK_HALF_WIDTH = 1.84


def octagon(g, bone, name, center, radius, depth, material, axis):
    """Cross four bars for a beveled outline. Stagger their end faces."""
    ax = "xyz".index(axis)
    for i, angle in enumerate((0, 45, 90, 135)):
        half = [0, 0, 0]
        half[ax] = depth / 2 - .018 * i
        half[(ax + 1) % 3] = radius
        half[(ax + 2) % 3] = radius * (sqrt(2) - 1)
        g.box(bone, f"{name}_{i}", tuple(p - h for p, h in zip(center, half)),
              tuple(p + h for p, h in zip(center, half)), material,
              axis=axis, angle=angle, pivot=center)


def span(g, bone, name, left, right, a, b, thickness, material, lap=0):
    """Place a plate at a pitch defined by two (Z, Y) stations."""
    dz, dy = b[0] - a[0], b[1] - a[1]
    z, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    half = hypot(dz, dy) / 2 + lap
    g.box(bone, name, (left, y - thickness / 2, z - half),
          (right, y + thickness / 2, z + half), material,
          axis="x", angle=-degrees(atan2(dy, dz)))


def chassis(g):
    hull = "hull"
    g.box(hull, "belly", (-13.45, 6.10, -25.7), (13.45, 15.7, 30.0), "lower")
    g.box(hull, "transmission_case", (-13.8, 11.8, -37.55), (13.8, 16.76, -24.5), "lower")
    span(g, hull, "lower_glacis", -13.79, 13.79, (-38.27, 14.80), (-24.5, 6.6), 1.0, "lower")
    span(g, hull, "nose", -14.14, 14.14, (-38.29, 14.48), (-38.03, 16.51), .89, "armor")
    span(g, hull, "bow_side_armor", -14.12, 14.12, (-37.39, 14.84), (-23.43, 18.45), 3.92, "armor")
    span(g, hull, "upper_glacis", -14.23, 14.23, (-38.07, 16.51), (-23.35, 20.31), .95, "armor")
    g.box(hull, "fighting_compartment", (-14.35, 15.35, -23.75), (14.35, 22.18, 8.92), "armor")
    g.box(hull, "fighting_roof", (-14.42, 21.94, -23.81), (14.42, 22.46, 8.98), "armor")

    # Low engine cover with a central horizontal intake and a separate aft outlet.
    g.box(hull, "engine_case", (-13.65, 11.15, 8.88), (13.65, 17.43, 33.62), "armor")
    g.box(hull, "engine_deck", (-13.78, 17.32, 8.90), (13.78, 17.84, 33.90), "armor")
    span(g, hull, "rear_heel", -13.37, 13.37, (29.0, 6.7), (33.83, 11.47), 1.03, "lower")
    g.bone("hatch_engine", (0, 17.88, 13.0), hull)
    g.box("hatch_engine", "engine_lid", (-7.78, 17.83, 12.82), (7.78, 18.34, 27.9), "armor")
    g.box("hatch_engine", "intake_louvers", (-5.65, 18.31, 15.16), (5.65, 18.65, 24.94), "intake")
    g.box(hull, "aft_air_outlet", (-11.77, 17.78, 27.95), (-2.2, 18.64, 31.65), "outlet")
    g.box(hull, "tool_case", (-13.04, 17.73, 12.7), (-8.65, 19.09, 22.6), "case")
    g.box(hull, "exhaust_neck", (8.56, 14.88, 32.93), (10.36, 16.68, 36.45), "metal")
    g.box(hull, "muffler_hanger", (-3.52, 14.40, 33.47), (-1.82, 15.59, 36.87), "metal")
    octagon(g, hull, "transverse_muffler", (3.55, 15.98, 36.71), 1.88, 16.4, "exhaust", "x")
    g.box(hull, "tailpipe", (-5.96, 15.08, 36.18), (-4.16, 16.88, 39.33), "pipe")

    span(g, hull, "driver_brow", 5.15, 13.88, (-26.67, 19.20), (-25.12, 23.91), 1.04, "armor")
    g.box(hull, "driver_hood", (5.25, 19.87, -25.62), (13.87, 23.90, -15.26), "armor")
    span(g, hull, "driver_visor", 6.49, 12.24, (-26.21, 22.30), (-25.88, 23.29), .33, "visor")
    g.bone("hatch_driver", (9.52, 23.92, -15.68), hull)
    g.box("hatch_driver", "driver_lid", (5.70, 23.87, -24.19), (13.44, 24.41, -15.63), "armor")


def tracks(g, side, x):
    bone = f"track_{side}"
    g.bone(bone, (x, 8.0, 0), "hull")
    # The return run is nearly flat and the shoes ride over raised end wheels.
    pins = [(-23.35, .58), (23.35, .58), (28.42, 2.74), (32.05, 4.23),
            (34.35, 6.66), (35.30, 9.52), (34.38, 12.37), (32.10, 14.35),
            (29.35, 15.06), (-29.06, 15.06), (-32.07, 14.74), (-34.32, 13.16),
            (-35.59, 10.1), (-34.92, 7.14), (-32.50, 4.65), (-27.75, 2.52), (-23.35, .58)]
    for i, (a, b) in enumerate(zip(pins, pins[1:]), 1):
        # Keep local Z oriented consistently along the two level runs.
        a, b = sorted((a, b))
        if min(a[1], b[1]) == .58 and a[1] != b[1]:
            a, b = ((z, max(y, .76)) for z, y in (a, b))
        span(g, bone, f"{bone}_{i:02}", x - TRACK_HALF_WIDTH, x + TRACK_HALF_WIDTH,
             a, b, 1.16, "track", lap=.24)


def wheel(g, side, label, x, y, z, radius, material):
    bone = f"wheel_{side}_{label}"
    center = (x, y, z)
    g.bone(bone, center, "hull")
    depth = 1.64 if material == "return" else 2.7
    octagon(g, bone, bone, center, radius, depth, material, "x")
    if material != "return":
        outer = x + (depth / 2 if x > 0 else -depth / 2)
        hub = .20 * radius
        g.box(bone, f"{bone}_hub", (outer - .20, y - hub, z - hub),
              (outer + .20, y + hub, z + hub), "hub", axis="x", angle=45)


def running_gear(g, side, sign):
    x = sign * WHEEL_X

    def side_box(name, x0, x1, y0, y1, z0, z1, material, **rotation):
        left, right = sorted((sign * x0, sign * x1))
        g.box("hull", f"{side}_{name}", (left, y0, z0), (right, y1, z1), material, **rotation)

    side_box("fender", 13.54, 18.29, 16.16, 16.72, -33.8, 33.84, "fender")
    side_box("front_flap", 13.75, 18.28, 15.13, 15.69, -37.64, -33.48, "fender", axis="x", angle=-33)
    side_box("rear_flap", 13.6, 18.3, 15.71, 16.25, 33.66, 36.95, "fender", axis="x", angle=16)
    side_box("tow_lug", 8.6, 10.55, 12.1, 13.57, -37.18, -35.27, "metal")
    side_box("lamp_base", 14.87, 17.0, 16.55, 18.34, -32.47, -30.57, "armor")
    side_box("lamp", 15.19, 16.68, 17.09, 18.08, -32.65, -32.43, "glass")

    for bogie, z in enumerate((-19.35, -6.5, 6.5, 19.35), 1):
        side_box(f"spring_seat_{bogie}", 13.3, 19.304, 7.08, 9.23, z - 1.24, z + 1.24, "lower")
        side_box(f"leaf_stack_{bogie}", 16.05, 18.97, 7.37, 8.83, z - 4.38, z + 4.38, "spring")
        side_box(f"bogie_arm_{bogie}_front", 15.21, 16.83, 5.26, 6.93, z - 3.77, z + .22,
                 "lower", axis="x", angle=-31)
        side_box(f"bogie_arm_{bogie}_rear", 15.21, 16.83, 5.26, 6.93, z - .22, z + 3.77,
                 "lower", axis="x", angle=31)
        for i, offset in enumerate((-2.88, 2.88), 2 * bogie - 1):
            wheel(g, side, f"road_{i:02}", x, 3.82, z + offset, 2.69, "road")
    wheel(g, side, "drive", x, 10.03, -30.36, 4.92, "drive")
    wheel(g, side, "idler", x, 9.61, 29.81, 4.93, "idler")
    for i, z in enumerate((-21.0, -7.0, 7.0, 21.0), 1):
        wheel(g, side, f"return_{i:02}", x, 13.11, z, 1.53, "return")
    tracks(g, side, x)


def turret(g):
    x, z = TURRET_X, TURRET_Z
    g.bone("turret", (x, 22.54, z), "hull")
    octagon(g, "turret", "turret_ring", (x, 22.62, z), 10.40, .70, "ring", "y")
    octagon(g, "turret", "turret_shell", (x, 27.67, z), TURRET_RADIUS, 9.80, "armor", "y")
    # Inward-leaning main plates give the clipped corners the profile of a low cone.
    for side, sign in (("l", -1), ("r", 1)):
        panel_x = x + sign * 11.03
        g.box("turret", f"turret_wall_{side}", (panel_x - .39, 23.05, z - 4.51),
              (panel_x + .39, 32.41, z + 4.51), "armor", axis="z", angle=sign * 6.8)
    span(g, "turret", "turret_rear_wall", x - 4.51, x + 4.51,
         (z + 11.28, 23.05), (z + 10.23, 32.44), 1.27, "armor")
    g.box("turret", "front_plate", (x - 6.52, 23.18, -20.19), (x + 5.33, 31.63, -18.11), "armor")
    g.box("turret", "sight", (x - 6.12, 27.70, -20.34), (x - 4.08, 28.70, -20.15), "visor")
    g.box("turret", "left_viewport", (x - 11.56, 28.70, z - 3.99),
          (x - 11.12, 29.75, z - .64), "visor", axis="z", angle=-6.8)
    g.box("turret", "right_viewport", (x + 11.09, 28.72, z - 4.42),
          (x + 11.53, 29.77, z - 1.19), "visor", axis="z", angle=6.8)

    # Slightly raised two-leaf roof hatch, with hinges at the outer edges.
    g.box("turret", "roof_hatch_rim", (-6.38, 32.51, -8.13), (3.03, 33.72, -.34), "ring")
    for side, hinge, xa, xb in (("l", -6.37, -6.46, -1.78), ("r", 3.01, -1.60, 3.10)):
        bone = f"hatch_turret_{side}"
        g.bone(bone, (hinge, 33.86, -4.23), "turret")
        g.box(bone, f"turret_lid_{side}", (xa, 33.65, -8.24), (xb, 34.544, -.24), "armor")

    gun_x, gun_y = x - 2.28, 26.70
    g.bone("gun", (gun_x, gun_y, -19.55), "turret")
    g.box("gun", "duplex_mantlet", (x - 3.85, 24.18, -21.22), (x + 4.54, 29.50, -19.57), "armor")
    octagon(g, "gun", "barrel_root", (gun_x, gun_y, -22.24), 1.40, 3.52, "metal", "z")
    octagon(g, "gun", "barrel", (gun_x, gun_y, -27.28), .92, 7.64, "pipe", "z")
    octagon(g, "gun", "muzzle", (gun_x, gun_y, -31.07), 1.08, .66, "pipe", "z")
    g.box("gun", "coax_jacket", (x + 1.36, 25.54, -24.75), (x + 3.49, 27.53, -20.92), "metal")
    g.box("gun", "coax_tip", (x + 1.84, 26.04, -25.92), (x + 3.01, 27.18, -24.64), "pipe")


def build(g):
    g.bone("root")
    g.bone("hull")
    chassis(g)
    running_gear(g, "l", -1)
    running_gear(g, "r", 1)
    turret(g)


PALETTE = {
    "lower": (71, 78, 54), "ring": (69, 75, 54), "case": (96, 91, 64),
    "intake": (88, 92, 65), "outlet": (81, 86, 63), "hub": (117, 115, 85),
    "track": (66, 65, 58), "metal": (79, 80, 69), "pipe": (86, 85, 75),
    "exhaust": (94, 77, 63), "visor": (83, 89, 62), "glass": (190, 177, 131),
    "spring": (74, 75, 63),
}

TIGER = (
    "...##....", "...#####.", "..##.....", ".########", ".#.#...#.",
    ".#.####..", ".#..##...", ".#.####..", ".#..#.#..", "#..##.###",
)
NUMBER = ("###.###", "#...#..", "###.###", "#.#...#", "###.###")


def stencil(pattern, horizontal, vertical, size):
    x = int(horizontal / size + len(pattern[0]) / 2)
    y = int(vertical / size + len(pattern) / 2)
    return (abs(horizontal) < size * len(pattern[0]) / 2
            and abs(vertical) < size * len(pattern) / 2 and pattern[y][x] == "#")


def marking(cube, face, y, z):
    if cube.name == "fighting_compartment" and face in ("east", "west"):
        dx, dy = z - 3.35, y - 19.33
        radius = hypot(dx, dy)
        # Blue Sky with a White Sun, pointed rays and the separating blue ring.
        if radius < 2.40:
            sector = abs((atan2(dx, dy) + pi / 12) % (pi / 6) - pi / 12)
            ray = radius > 1.00 and radius < 1.98 - 1.12 * sector / (pi / 12)
            return (218, 214, 184) if radius < .82 or ray else (47, 69, 97)
    if cube.name == "turret_wall_l" and face == "west" and stencil(TIGER, z - TURRET_Z, 26.37 - y, .54):
        return (221, 213, 181)
    if cube.name == "turret_wall_r" and face == "east" and stencil(NUMBER, TURRET_Z + .55 - z, 26.26 - y, .64):
        return (221, 213, 181)
    return None


def camouflage(x, y, z):
    # Large, continuous fields across the glacis, fighting compartment, and deck.
    field = sin(.129 * z + .19 * y + .52 * cos(.24 * x))
    field += .73 * cos(.19 * x + .095 * z - .104 * y)
    if field > .64:
        return (129, 119, 78)
    if field < -.65:
        return (104, 90, 64)
    return (102, 116, 76)


def paint(sample, rng):
    cube, face, (x, y, z), u, v = sample.cube, sample.face, sample.point, sample.u, sample.v
    material = cube.material
    edge = min(u, v, 1 - u, 1 - v)
    shade = rng.randint(-2, 2)
    if material in ("armor", "fender"):
        color = marking(cube, face, y, z)
        if color is None:
            color = camouflage(x, y, z)
            shade += 6 if face == "up" else -6
            shade -= 5 * (material == "fender")
            if cube.name == "fighting_compartment" and face in ("east", "west"):
                if y < 17.05 or y > 21.52:
                    shade -= 12
                if abs(y - 21.27) < .29 and abs((z + .4) % 2.24 - 1.12) < .33:
                    shade += 17
            elif cube.name in ("upper_glacis", "engine_lid", "front_plate", "driver_lid"):
                shade += 8 * (edge < .055) - 11 * (.055 <= edge < .095)
            elif cube.name.startswith("turret_shell_") and face not in ("up", "down"):
                shade -= 10 * (y > 31.77 or y < 23.63)
    elif material in ("road", "drive", "idler", "return"):
        dy, dz = y - cube.pivot[1], z - cube.pivot[2]
        radius = hypot(dy, dz) / ((cube.end[1] - cube.start[1]) / 2)
        angle = atan2(dy, dz)
        color = (104, 106, 75) if radius < .80 else (55, 57, 52)
        if material in ("drive", "idler"):
            color = (112, 111, 86) if radius > .78 else (86, 91, 71)
            if .30 < radius < .78:
                shade += 24 if cos(angle * 8) > .34 else -22
            shade -= 17 * (material == "drive" and radius > .87 and cos(angle * 13) < -.08)
        else:
            shade += 10 * (.61 < radius < .80) - 9 * (.34 < radius < .47)
    else:
        color = PALETTE[material]
        if material == "track":
            length = cube.end[2] - cube.start[2]
            pitch = length / max(1, round(length / 1.46))
            offset = (v if face in ("up", "down") else u) * length
            phase = (offset / pitch + .5) % 1
            shade += -21 if phase < .20 else 15 if phase < .62 else 2
            if face in ("east", "west"):
                shade += 9 * (.30 < v < .73)
        elif material in ("intake", "outlet") and face == "up":
            shade += 8 if edge < .09 or int(v * (18 if material == "intake" else 8)) % 2 else -36
        elif material == "spring":
            shade += 10 if v < .45 else -12
        elif material == "pipe" and face in ("north", "south"):
            if hypot(x - cube.pivot[0], y - cube.pivot[1]) < .54:
                color = (32, 32, 29)
        elif material == "visor":
            if face != "up" and .09 < u < .91 and .22 < v < .78:
                color = (36, 40, 33)
        elif material == "glass" and (face != "north" or hypot(u - .5, v - .5) > .49):
            color = PALETTE["metal"]
    return tuple(max(0, min(255, channel + shade)) for channel in color)
