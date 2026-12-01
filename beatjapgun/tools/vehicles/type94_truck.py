"""Type 94 Ko cargo truck with a canvas cab and covered wooden bed.

Dimensions and axle spacing: Sakagami, Discussion Paper No. 73, p. 5.
The chassis photograph (fig. 3) and full truck photograph (fig. 5) in that
paper guide the bodywork. https://www.i-repository.net/contents/osakacu/kiyo/111C0000001-73.pdf
"""

from math import atan2, cos, degrees, hypot, pi, sin, tan

SPEC = {
    "zh_cn": "九四式六轮卡车",
    "en_us": "Type 94 Truck",
    "preview_title": "Type 94 Truck",
    "preview_subtitle": "TYPE KO / 6×4 CARGO",
    "texture_size": 1024,
    "texels_per_unit": 2.55,
    "seed": 940604,
}

# 16 units per metre; axle distances are 2.80 m and 1.10 m.
AXLES = (("f", -32.0, 12.0), ("m", 12.8, 11.6), ("r", 30.4, 11.6))
WHEEL_RADIUS = 6.85
SIDES = (("l", -1), ("r", 1))


def radial_bars(g, bone, name, center, radius, depth, material, axis, bars):
    """Crossed bars give a faceted circle with staggered end faces."""
    normal = "xyz".index(axis)
    radial, tangent = (normal + 1) % 3, (normal + 2) % 3
    for i in range(bars):
        extent = [0.0, 0.0, 0.0]
        extent[normal] = depth / 2 - .014 * i
        extent[radial] = radius
        extent[tangent] = radius * tan(pi / (2 * bars))
        start = tuple(c - e for c, e in zip(center, extent))
        end = tuple(c + e for c, e in zip(center, extent))
        g.box(bone, f"{name}_{i + 1}", start, end, material,
              axis=axis, angle=180 * i / bars, pivot=center)


def chassis(g):
    def box(name, start, end, material="frame"):
        g.box("hull", name, start, end, material)

    for side, sign in SIDES:
        left, right = sorted((sign * 5.05, sign * 6.6))
        box(f"rail_{side}", (left, 10.6, -42), (right, 13.45, 42.15))
        box(f"front_spring_{side}", (left, 7.55, -38.3), (right, 9.37, -24.4))
        for end, z in (("front", -37.6), ("rear", -25.1)):
            box(f"front_hanger_{side}_{end}", (left, 9.1, z - .58),
                (right, 10.87, z + .58))
        box(f"bogie_spring_{side}", (left, 8.4, 11.1), (right, 10.72, 32.5))

    box("front_bumper", (-10.8, 9.3, -43.2), (10.8, 10.95, -41.95), "edging")
    box("rear_crossmember", (-11.65, 10.7, 40.5), (11.65, 13.15, 42.8))
    box("engine_sump", (-4.2, 10, -35.3), (4.2, 14.0, -21.0))
    box("gearbox", (-3.5, 9.6, -21.2), (3.5, 13.1, -13.0))
    box("driveshaft", (-.63, 6.7, -13.7), (.63, 7.9, 30.65))
    box("fuel_tank", (5.95, 9.45, -.95), (12.0, 15.3, 9.45), "edging")
    box("tool_box", (-12.25, 11.9, .0), (-6.45, 16.75, 6.3), "body")

    for station, z, track_half in AXLES:
        axle_end = track_half - .45
        box(f"axle_{station}", (-axle_end, WHEEL_RADIUS - .78, z - .76),
            (axle_end, WHEEL_RADIUS + .78, z + .76))
        if station != "f":
            box(f"differential_{station}", (-2.04, 4.48, z - 2.1),
                (2.04, 9.25, z + 2.0))

        for side, sign in SIDES:
            name = f"wheel_{station}{side}"
            center = (sign * track_half, WHEEL_RADIUS, z)
            parent = "hull"
            if station == "f":
                parent = f"{name}_steer"
                g.bone(parent, (sign * axle_end, WHEEL_RADIUS, z), "hull")
            g.bone(name, center, parent)
            radial_bars(g, name, name, center, WHEEL_RADIUS, 3.48, "tire", "x", 6)
            radial_bars(g, name, f"{name}_sidewall", center, 6.16, 3.98, "sidewall", "x", 6)
            hub = (center[0] + 1.98 * sign, WHEEL_RADIUS, z)
            radial_bars(g, name, f"{name}_cap", hub, 1.47,
                        1.12 if station == "f" else 1.42, "hub", "x", 4)


def front_body(g):
    def box(name, start, end, material="body", **rotation):
        g.box("hull", name, start, end, material, **rotation)

    box("radiator_shell", (-5.95, 11.45, -41.5), (5.95, 22.2, -38.7))
    box("radiator_header", (-5.32, 21.85, -41.44), (5.32, 22.95, -38.72))
    box("radiator_core", (-5.15, 12.38, -41.7), (5.15, 22.12, -41.48), "radiator")
    box("hood_center", (-5.65, 15.2, -39.0), (5.65, 22.09, -22.14))
    box("hood_top", (-4.58, 21.78, -39.04), (4.58, 23.48, -22.02),
        axis="x", angle=-2.2)
    box("cowl", (-8.15, 13.85, -22.7), (8.15, 24.0, -19.75))
    box("cab_toeboard", (-10.45, 13.45, -20.05), (10.45, 23.9, -18.53))

    # Viewed from the side, the fender rolls over the tire and falls into the step.
    arch = [(-41.25, 9.85), (-39.87, 13.18), (-37.37, 15.42), (-34.28, 16.54),
            (-30.82, 16.59), (-27.64, 15.46), (-24.95, 13.25), (-22.55, 9.63),
            (-20.98, 8.50)]
    for side, sign in SIDES:
        def side_box(name, x0, x1, y0, y1, z0, z1, material="body", **rotation):
            left, right = sorted((x0 * sign, x1 * sign))
            box(f"{name}_{side}", (left, y0, z0), (right, y1, z1), material, **rotation)

        side_box("hood_panel", 4.84, 6.53, 15.47, 22.61, -38.85, -22.15,
                 "hood_panel", axis="y", angle=7.2 * sign)
        side_box("radiator_tie", 5.28, 10.7, 14.6, 15.5, -36.9, -35.35, "edging")
        side_box("step", 6.0, 14.92, 7.74, 8.72, -21.9, -6.55, "step")
        side_box("step_bracket", 5.95, 12.45, 8.14, 10.78, -13.15, -12.10, "frame")
        for i, ((za, ya), (zb, yb)) in enumerate(zip(arch, arch[1:])):
            z, y = (za + zb) / 2, (ya + yb) / 2
            half = hypot(zb - za, yb - ya) / 2 + .18
            side_box(f"fender_{i + 1}", 7.8, 15.2, y - .41, y + .41,
                     z - half, z + half, "fender",
                     axis="x", angle=-degrees(atan2(yb - ya, zb - za)))

        box(f"lamp_stanchion_{side}", (sign * 10.1 - .53, 15.12, -37.25),
            (sign * 10.1 + .53, 18.18, -36.24), "edging")
        lamp = (sign * 10.1, 18.65, -36.95)
        radial_bars(g, "hull", f"lamp_{side}", lamp, 1.93, 2.08, "lamp", "z", 4)


def soft_top(g, name, half_width, crown_half, eave, ridge, bottom, front, back, material):
    """A flat crown and two slanted shoulders continue into the canvas sides."""
    hull = "hull"
    g.box(hull, f"{name}_sides", (-half_width, bottom, front + .03),
          (half_width, eave + .02, back - .025), material)
    g.box(hull, f"{name}_crown", (-crown_half, eave - .34, front),
          (crown_half, ridge, back), material)
    for side, sign in SIDES:
        x0, x1 = (crown_half - .07) * sign, half_width * sign
        angle = atan2(eave - ridge, x1 - x0)
        if sign < 0:
            angle -= pi
        half_span = hypot(x1 - x0, eave - ridge) / 2
        # Move the thick panel inward so its upper face follows the roof profile.
        half_depth = 1.95 if material == "canvas" else .68
        x = (x0 + x1) / 2 + sin(angle) * half_depth
        y = (eave + ridge) / 2 - cos(angle) * half_depth
        g.box(hull, f"{name}_shoulder_{side}", (x - half_span, y - half_depth, front + .015),
              (x + half_span, y + half_depth, back - .015), material,
              axis="z", angle=degrees(angle))


def cab(g):
    hull = "hull"
    g.box(hull, "cab_floor", (-11.55, 12.9, -20.0), (11.55, 14.05, -6.5), "edging")
    g.box(hull, "scuttle", (-11.25, 21.57, -20.25), (11.25, 24.42, -17.7), "body")
    g.box(hull, "windscreen", (-10.66, 24.0, -19.92), (10.66, 32.33, -19.14),
          "windshield", axis="x", angle=7.0)
    g.box(hull, "cab_back", (-11.27, 13.8, -7.86), (11.27, 31.99, -6.38), "cab_canvas")
    g.box(hull, "bench_base", (-9.95, 14.02, -13.1), (9.95, 17.65, -7.76), "edging")
    g.box(hull, "bench_cushion", (-10.06, 17.65, -13.35), (10.06, 18.85, -7.84), "seat")
    g.box(hull, "bench_back", (-9.93, 18.55, -9.22), (9.93, 23.9, -7.56), "seat")
    g.box(hull, "steering_column", (5.18, 18.5, -17.85), (6.2, 25.64, -16.85),
          "frame", axis="x", angle=27)
    g.box(hull, "steering_wheel", (2.95, 24.8, -17.84), (8.45, 25.57, -14.84),
          "edging", axis="x", angle=-26)

    for side, sign in SIDES:
        left, right = sorted((sign * 10.45, sign * 11.53))
        g.box(hull, f"door_post_{side}", (left, 13.9, -19.63), (right, 24.48, -18.5), "body")
        g.box(hull, f"rear_post_{side}", (left, 13.95, -8.53), (right, 32.08, -7.24), "body")
        door = f"hatch_door_{side}"
        g.bone(door, (sign * 11.35, 17.1, -18.51), hull)
        left, right = sorted((sign * 10.85, sign * 11.66))
        g.box(door, f"door_{side}", (left, 14.14, -18.50),
              (right, 23.56, -8.62), "door")
    soft_top(g, "cab_top", 11.92, 8.39, 32.08, 33.52, 31.67,
             -21.13, -5.94, "cab_canvas")


def cargo(g):
    hull = "hull"
    for i, z in enumerate((1.1, 13.0, 30.6, 39.85), 1):
        g.box(hull, f"bed_crossbeam_{i}", (-12.68, 13.4, z - .84),
              (12.68, 16.7, z + .84), "frame")
    g.box(hull, "bed_deck", (-14.62, 16.6, -3.38), (14.62, 18.18, 42.48), "wood")
    g.box(hull, "headboard", (-14.4, 18.16, -3.38), (14.4, 25.26, -2.51), "wood")

    for side, sign in SIDES:
        def board(name, x0, x1, y0, y1, z0, z1, material="wood"):
            left, right = sorted((sign * x0, sign * x1))
            g.box(hull, f"{name}_{side}", (left, y0, z0), (right, y1, z1), material)

        board("bed_sill", 13.95, 15.02, 15.8, 18.55, -3.36, 43.05, "edging")
        board("sideboard", 13.84, 14.82, 18.18, 24.95, -3.33, 42.54)
        for i, z in enumerate((-2.4, 11.84, 27.12, 41.52), 1):
            board(f"stanchion_{i}", 14.76, 15.2, 16.65, 25.26, z - .51, z + .51, "stanchion")
        board("rear_splash_flap", 9.65, 13.90, 9.5, 16.47, 38.87, 39.49, "frame")

    tailgate = "hatch_tailgate"
    g.bone(tailgate, (0, 18.16, 42.48), hull)
    g.box(tailgate, "tailgate_boards", (-14.37, 18.16, 42.46), (14.37, 24.95, 43.08), "wood")
    for i, x in enumerate((-9.25, 9.25), 1):
        g.box(tailgate, f"tailgate_iron_{i}", (x - .5, 18.2, 43.0),
              (x + .5, 24.88, 43.2), "stanchion")
    g.box(hull, "tail_lamp", (-10.35, 12.2, 42.68), (-8.82, 13.57, 43.05), "tail_lamp")

    soft_top(g, "bed_cover", 14.65, 8.42, 32.0, 36.0, 24.85, -2.9, 42.74, "canvas")


def build(g):
    g.bone("root")
    g.bone("hull")
    chassis(g)
    front_body(g)
    cab(g)
    cargo(g)


PALETTE = {
    "body": (133, 125, 82),
    "hood_panel": (128, 120, 77),
    "fender": (124, 117, 76),
    "step": (97, 94, 63),
    "door": (134, 125, 81),
    "frame": (70, 69, 51),
    "edging": (97, 94, 63),
    "stanchion": (115, 107, 68),
    "wood": (119, 101, 70),
    "seat": (71, 63, 45),
    "canvas": (142, 133, 91),
    "cab_canvas": (128, 119, 80),
    "tire": (52, 51, 45),
    "sidewall": (58, 56, 48),
    "hub": (119, 111, 74),
    "windshield": (86, 99, 95),
    "radiator": (58, 59, 47),
    "lamp": (111, 105, 72),
    "tail_lamp": (128, 58, 45),
}


def paint(sample, rng):
    cube, face = sample.cube, sample.face
    x, y, z = sample.point
    u, v = sample.u, sample.v
    material = cube.material
    color = PALETTE[material]
    shade = 0
    edge = min(u, v, 1 - u, 1 - v)
    side = face in ("east", "west")

    if material == "radiator" and face == "north":
        shade += 20 if ((x + 5.15) * 1.26) % 1 < .43 else -5
        if y > 20.98 or y < 12.85:
            shade += 10
        dx, dy = x, y - 20.25
        sector = (atan2(dx, dy) + pi / 5) % (2 * pi / 5) - pi / 5
        star_edge = 1.25 / (cos(sector) + 2.64 * abs(sin(sector)))
        if hypot(dx, dy) < star_edge:
            color, shade = (194, 159, 87), 2
    elif material == "lamp" and face == "north":
        radius = hypot(x - cube.pivot[0], y - cube.pivot[1])
        if radius < 1.48:
            color = (188, 183, 151)
            shade = 9 if y > cube.pivot[1] else -10
        else:
            shade -= 17
    elif material == "windshield":
        if u < .053 or u > .947 or abs(u - .5) < .018 or v < .095 or v > .89:
            color = PALETTE["edging"]
        else:
            shade = 13 if v < .42 - u * .20 else -15
            shade -= 18 * (.67 < v + .17 * (u % .5) < .71 and .13 < u % .5 < .41)
    elif material in ("tire", "sidewall"):
        dy, dz = y - cube.pivot[1], z - cube.pivot[2]
        radius = hypot(dy, dz)
        angle = atan2(dz, dy)
        if material == "sidewall" and side and radius < 3.88:
            color = PALETTE["hub"]
            if radius > 3.34:
                shade += 18
            elif radius > 2.0 and cos(6 * angle) > .63:
                shade -= 28
        elif side:
            shade += 9 * (5.21 < radius < 5.59) - 6 * (radius >= 6.25)
        elif material == "tire":
            groove = (angle * (36 / (2 * pi)) + .33 * abs(x - cube.pivot[0])) % 1
            shade += 11 if groove > .30 else -4
    elif material == "hood_panel" and side:
        if -34.8 < z < -24.5 and 17.35 < y < 20.52 and (z + 34.8) % 1.40 < .52:
            shade -= 30
        shade -= 13 * (y < 16.28)
    elif material == "door" and side:
        shade = -14 if edge < .048 else 0
        if 22.17 < y < 22.70 and -11.38 < z < -9.79:
            color = PALETTE["frame"]
    elif material == "wood":
        if face in ("up", "down"):
            shade += -11 if (x + 14.6) % 4.1 < .33 else 4
        elif y > 18:
            board_y = (y - 18.18) % 2.25
            shade += -18 if board_y > 1.92 else (6 if board_y < .48 else 0)
    elif material == "canvas":
        if face in ("north", "south"):
            # A seam traces the lowered rear curtain on the end panel.
            flap_top = 33.45 - .13 * max(abs(x) - 6, 0)
            if face == "south" and y < flap_top and abs(x) < 10.8:
                shade += -13 if abs(x) > 10.28 or y > flap_top - .42 else -4
        else:
            seam = (z + 2.32) % 11.0
            shade += 7 if seam < 1.2 else (2 if seam < 2.2 else -3)
            shade -= 17 * (y < 25.62)
        shade -= 9 * (z < -2.34 or z > 42.17)
    elif material == "cab_canvas":
        shade = 4 if face == "up" else -5
        if cube.name.startswith("cab_top"):
            shade -= 10 * (z < -20.56 or z > -6.46)
    elif material == "step" and face == "up":
        shade += 10 if (z + .22 * abs(x)) % 2.2 < .73 else -8
    elif material in ("body", "fender", "edging", "stanchion"):
        shade += 6 if face == "up" else -8 if face == "down" else 0
        if edge < .05 and rng.random() < .05:
            shade += 14
    return tuple(max(0, min(255, channel + shade)) for channel in color)
