"""Chinese Curtiss Model 68C in its three-point parking attitude."""

from math import atan2, cos, degrees, hypot, pi, radians, sin, sqrt, tan

SPEC = {
    "zh_cn": "霍克 III 战斗机",
    "en_us": "Curtiss Hawk III",
    "preview_title": "Curtiss Hawk III",
    "preview_subtitle": "CHINESE AIR FORCE / MODEL 68C",
    "texture_size": 512,
    "texels_per_unit": 1.65,
    "seed": 681936,
}

# Curtiss, Aircraft Year Book (1935), p. 363: 31 ft 6 in upper span,
# 23 ft 4 in overall length, 26 ft lower span and 16°35′ ground attitude.
ATTITUDE = 16 + 35 / 60
ATTITUDE_SIN = sin(radians(ATTITUDE))
ATTITUDE_COS = cos(radians(ATTITUDE))
AXLE_Y = 6.15
ATTITUDE_PIVOT = (0, AXLE_Y, 0)
PROP_HUB = (0, 33.85, -22.1)
ENGINE_CENTER = (0, 33.1, -15.4)
RUDDER_HINGE = 78.2
RUDDER_BASE = 29.2
RUDDER_TOP = 51.2


def parked(point):
    x, y, z = point
    return (x, AXLE_Y + (y - AXLE_Y) * ATTITUDE_COS - z * ATTITUDE_SIN,
            (y - AXLE_Y) * ATTITUDE_SIN + z * ATTITUDE_COS)


def airframe_box(g, bone, name, start, end, material):
    g.box(bone, name, start, end, material, axis="x", angle=ATTITUDE, pivot=ATTITUDE_PIVOT)


def profile_plate(g, bone, name, width, a, b, thickness, material):
    """Follow two level-airframe (Y, Z) stations, including the parking pitch."""
    center = parked((0, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
    _, y, z = center
    dy, dz = b[0] - a[0], b[1] - a[1]
    half = hypot(dy, dz) / 2 + .16
    g.box(bone, name, (-width, y - thickness / 2, z - half),
          (width, y + thickness / 2, z + half),
          material, axis="x", angle=ATTITUDE - degrees(atan2(dy, dz)), pivot=center)


def mirrored(sign, inner, outer):
    return sorted((sign * inner, sign * outer))


def strut(g, bone, name, start, end, width, depth, axis, material="strut"):
    """Place a bar between two points in a constant-X or constant-Z plane."""
    x, y, z = ((a + b) / 2 for a, b in zip(start, end))
    dx, dy, dz = (b - a for a, b in zip(start, end))
    across = dz if axis == "x" else -dx
    half = hypot(dy, across) / 2 + .16
    g.box(bone, name, (x - width / 2, y - half, z - depth / 2),
          (x + width / 2, y + half, z + depth / 2), material,
          axis=axis, angle=degrees(atan2(across, dy)))


def octagon(g, bone, name, center, radius, depth, axis, material, stagger=0):
    """Four crossed bars give the wheel or hub eight flat facets."""
    axial = "xyz".index(axis)
    for i, angle in enumerate((0, 45, 90, 135)):
        extents = [0.0, 0.0, 0.0]
        extents[axial] = depth / 2 - stagger * i
        extents[(axial + 1) % 3] = radius
        extents[(axial + 2) % 3] = radius * (sqrt(2) - 1)
        g.box(bone, f"{name}_{i + 1}", tuple(c - e for c, e in zip(center, extents)),
              tuple(c + e for c, e in zip(center, extents)), material,
              axis=axis, angle=angle, pivot=center)


def cowl_ring(g, name, y, front, rear, radius, thickness, material):
    """Twelve flat panels preserve the open front of the Cyclone cowling."""
    pivot = (0, y, (front + rear) / 2)
    half = radius * tan(pi / 12)
    for i in range(12):
        g.box("hull", f"{name}_{i + 1:02}",
              (-half + .018, y + radius - thickness, front + .002 * (i % 2)),
              (half - .018, y + radius, rear), material,
              axis="z", angle=30 * i, pivot=pivot)


def nose(g):
    _, y, z = ENGINE_CENTER
    cowl_ring(g, "cowling", y, -19.9, -12.4, 11.22, 1.65, "metal")
    cowl_ring(g, "cowl_lip", y + .17, -21.45, -19.72, 10.82, 1.72, "metal")
    cowl_ring(g, "cowl_shoulder", y - .51, -12.54, -11.03, 10.62, 1.74, "metal")
    octagon(g, "hull", "radial_backplate", (0, y, z - 1.25), 10.03, 6.28,
            "z", "engine", .016)
    octagon(g, "hull", "crankcase", (0, y + .18, -20.04), 3.05, 1.93,
            "z", "steel", .013)
    g.box("hull", "chin_intake", (-2, 20.57, -19.07), (2, 22.52, -13.6), "intake")
    for side, sign in (("l", -1), ("r", 1)):
        x0, x1 = mirrored(sign, 7.95, 10.0)
        g.box("hull", f"exhaust_{side}", (x0, 27.3, -12.85), (x1, 28.47, -8.8),
              "exhaust", axis="x", angle=12)

    g.bone("propeller", PROP_HUB, "hull")
    octagon(g, "propeller", "prop_hub", PROP_HUB, 2.03, 2.68, "z", "alloy", .014)
    # The resting index leaves the longest blade pointing down.
    for blade, angle in enumerate((66, 186, 306), 1):
        for profile, x0, x1, r0, r1, thickness in (
            ("root", -.74, .72, 1.25, 7.0, .86),
            ("blade", -1.48, 1.14, 6.8, 19.8, .58),
            ("shoulder", -1.21, .98, 19.73, 22.15, .49),
            ("tip", -.89, .71, 22.08, 23.05, .41),
        ):
            _, py, pz = PROP_HUB
            g.box("propeller", f"prop_{blade}_{profile}",
                  (x0, py + r0, pz - thickness / 2), (x1, py + r1, pz + thickness / 2),
                  "alloy" if profile == "root" else "blade",
                  axis="z", angle=angle, pivot=PROP_HUB)


def fuselage(g):
    # Interior volumes under continuous deck and belly profiles.
    for name, width, low, high, front, rear, material in (
        ("firewall", 8.18, 19.1, 36.35, -23, -11, "metal"),
        ("forward_sides", 8.55, 15.6, 35.45, -12, 19.8, "metal"),
        ("cockpit_floor", 6.8, 18.1, 32.7, 19.6, 38.0, "metal"),
        ("aft_cockpit", 6.22, 20.64, 37.98, 36.8, 45.25, "fabric"),
        ("aft_body", 4.94, 23.75, 37.15, 45.15, 55.22, "fabric"),
        ("tail_body", 3.51, 26.65, 35.27, 55.1, 68.9, "fabric"),
        ("tail_cone", 2.06, 29.13, 33.68, 68.77, 80.0, "fabric"),
    ):
        airframe_box(g, "hull", name, (-width, low, front), (width, high, rear), material)

    for name, width, a, b, thickness, material in (
        ("nose_deck", 6, (35.8, -23), (37.78, -10.7), 3.1, "metal"),
        ("front_deck", 5.99, (37.68, -11), (38.12, 22.6), 2.84, "metal"),
        ("chin", 5.8, (19.92, -22.8), (14.6, -10.4), 3.35, "metal"),
        ("front_belly", 6.6, (14.74, -10.55), (16.53, 16.7), 3.04, "metal"),
        ("center_belly", 5.19, (16.62, 16.4), (21.3, 40.7), 3.39, "metal"),
        ("aft_deck", 5.44, (39.48, 37.04), (36.79, 55.28), 2.97, "fabric"),
        ("aft_belly", 3.95, (21.22, 40.58), (25.16, 55.35), 3.86, "fabric"),
        ("tail_deck", 3.1, (36.96, 55.1), (33.98, 79.8), 2.95, "fabric"),
        ("tail_belly", 2.81, (25.25, 55.12), (28.38, 78.1), 3.52, "fabric"),
    ):
        profile_plate(g, "hull", name, width, a, b, thickness, material)

    for side, sign in (("l", -1), ("r", 1)):
        x0, x1 = mirrored(sign, 4.14, 7.26)
        airframe_box(g, "hull", f"cockpit_side_{side}", (x0, 31.4, 19.2),
                     (x1, 37.92, 37.2), "metal")
        x0, x1 = mirrored(sign, 4.03, 5.55)
        airframe_box(g, "hull", f"cockpit_rim_{side}", (x0, 37.78, 22.42),
                     (x1, 38.34, 37.1), "leather")

    airframe_box(g, "hull", "cockpit_interior", (-4.2, 32.66, 22.75),
                 (4.2, 33.12, 37.02), "cockpit")
    airframe_box(g, "hull", "seat_back", (-2.5, 33.0, 34.35), (2.5, 37.26, 36.46), "leather")
    airframe_box(g, "hull", "windscreen_rail", (-4.64, 38.73, 21.11), (4.64, 39.22, 22.36), "steel")
    # Opaque shaded glass gives the open cockpit a small, low windscreen.
    mid = parked((0, 40.17, 21.45))
    x, y, z = mid
    g.box("hull", "windscreen", (x - 3.93, y - 1.48, z - .34),
          (x + 3.93, y + 1.48, z + .34), "glass", axis="x", angle=41, pivot=mid)


def wings(g):
    for side, sign in (("l", -1), ("r", 1)):
        hinge = f"aileron_{side}"
        g.bone(hinge, parked((sign * 50.0, 46.22, 13.75)), "hull")
        # Long, gently tapered center panels and short clipped wing tips.
        for name, inner, outer, front, rear, thickness in (
            ("root", 0, 31.6, -10, 19.9, 1.68),
            ("outer", 31.6, 65.2, -9.21, 13.64, 1.64),
            ("tip_base", 65.2, 71.1, -8.46, 13.61, 1.54),
            ("tip_shoulder", 71.1, 74.4, -7.58, 15.11, 1.36),
            ("tip_end", 74.4, 76.0, -5.5, 12.14, 1.14),
            ("tip_edge", 76.0, 76.8, -2.83, 9.22, .89),
        ):
            x0, x1 = mirrored(sign, inner, outer)
            airframe_box(g, "hull", f"upper_{side}_{name}",
                         (x0, 46.22 - thickness / 2, front),
                         (x1, 46.22 + thickness / 2, rear), "upper_wing")
        x0, x1 = mirrored(sign, 31.72, 70.99)
        airframe_box(g, hinge, f"aileron_{side}_leaf", (x0, 45.67, 13.86),
                     (x1, 46.85, 19.9), "upper_wing")

        for name, inner, outer, front, rear, thickness in (
            ("root", 6.9, 45.8, 6.75, 33.15, 1.60),
            ("outer", 45.8, 55.8, 7.42, 31.5, 1.48),
            ("tip_base", 55.8, 60.1, 8.39, 28.9, 1.31),
            ("tip_shoulder", 60.1, 62.4, 10.35, 25.75, 1.14),
            ("tip_edge", 62.4, 63.4, 12.68, 22.7, .89),
        ):
            x0, x1 = mirrored(sign, inner, outer)
            airframe_box(g, "hull", f"lower_{side}_{name}",
                         (x0, 24.04 - thickness / 2, front),
                         (x1, 24.04 + thickness / 2, rear), "lower_wing")

        # N struts lean outboard to the longer upper wing.
        post_x = sign * 46.4
        main_bottom = parked((post_x, 24.34, 11.85))
        main_top = parked((sign * 52.45, 45.8, 4.3))
        # Both endpoints of the front leg lie at almost the same parked Z.
        join_z = (main_top[2] + main_bottom[2]) / 2
        strut(g, "hull", f"interplane_front_{side}", (*main_bottom[:2], join_z),
              (*main_top[:2], join_z), .96, 1.32, "z")
        # Side-on N is formed by the rear post plus the diagonal.
        front_foot = (post_x, main_bottom[1], join_z)
        rear_foot = parked((post_x, 24.28, 26.7))
        rear_head = parked((post_x, 45.84, 16.45))
        strut(g, "hull", f"interplane_rear_{side}", rear_foot, rear_head, .86, 1.05, "x")
        strut(g, "hull", f"interplane_diagonal_{side}", front_foot, rear_head, .68, .78, "x")
        for label, z0, z1 in (("front", -8, -3.1), ("rear", 15.6, 12.1)):
            start = parked((sign * 5.6, 37.1, z0))
            end = parked((sign * 5.6, 45.87, z1))
            strut(g, "hull", f"cabane_{side}_{label}", start, end, .78, 1.09, "x")


def tail(g):
    # The line through both elevator hinges runs along model X.
    g.bone("elevator", parked((0, 36.38, 73.25)), "hull")
    g.bone("rudder", parked((0, 39.46, RUDDER_HINGE)), "hull")
    for side, sign in (("l", -1), ("r", 1)):
        for name, inner, outer, front, rear in (
            ("root", 1.3, 10.6, 59.1, 73.15),
            ("mid", 10.6, 19.3, 63.75, 73.15),
            ("outer", 19.3, 25.4, 67.6, 73.15),
            ("tip", 25.4, 28.04, 70.1, 73.15),
        ):
            x0, x1 = mirrored(sign, inner, outer)
            airframe_box(g, "hull", f"tailplane_{side}_{name}", (x0, 35.72, front),
                         (x1, 37.06, rear), "fabric")
        for i, (inner, outer, rear) in enumerate(((1.7, 5.2, 78.7), (5.2, 12.45, 81.1),
                                                 (12.45, 21.0, 79.45), (21, 27.45, 76.65)), 1):
            x0, x1 = mirrored(sign, inner, outer)
            airframe_box(g, "elevator", f"elevator_{side}_{i}", (x0, 35.9, 73.37),
                         (x1, 36.94, rear), "fabric")

    for i, (low, high, front) in enumerate(((34.0, 38.9, 65.4), (38.7, 43.81, 69.1),
                                           (43.65, 47.9, 73.03), (47.74, 50.9, 76.02)), 1):
        airframe_box(g, "hull", f"fin_{i}", (-.72, low, front),
                     (.72, high, RUDDER_HINGE - .12), "fabric")
    profile_plate(g, "hull", "fin_leading_edge", .69, (34.6, 62.8), (49.38, 75.17), 2.41, "fabric")
    airframe_box(g, "rudder", "rudder_spine", (-.55, RUDDER_BASE, RUDDER_HINGE + .12),
                 (.55, RUDDER_TOP, 79.84), "rudder")
    airframe_box(g, "rudder", "rudder_leaf", (-.533, 32.85, 79.68),
                 (.533, 47.82, 82.31), "rudder")
    profile_plate(g, "rudder", "rudder_upper_curve", .535, (49.89, 79.71),
                  (47.59, 81.45), 1.83, "rudder")
    profile_plate(g, "rudder", "rudder_lower_curve", .529, (29.97, 79.5),
                  (33.28, 81.58), 1.34, "rudder")


def landing_gear(g):
    for side, sign in (("l", -1), ("r", 1)):
        bone = f"gear_{side}"
        # Side well stays on the fuselage as the wheel and oleo rotate at the trunnion.
        well = (sign * 9.45, 19.25, 2.55)
        octagon(g, "hull", f"well_{side}_rim", well, 6.34, 2.47, "x", "metal", .012)
        x, y, z = well
        octagon(g, "hull", f"well_{side}_face", (x + sign * 1.13, y, z), 5.44, .26,
                "x", "well", .012)
        pivot = (sign * 8.37, 17.32, .05)
        g.bone(bone, pivot, "hull")
        axle = (sign * 18.43, AXLE_Y, 0)
        leg_top = (*pivot[:2], 0)
        leg_bottom = (sign * 17.98, AXLE_Y + .1, 0)
        strut(g, bone, f"oleo_{side}", leg_bottom, leg_top, 2.01, 1.98, "z", "steel")
        strut(g, bone, f"drag_link_{side}", (sign * 13.56, 10.42, .72),
              (sign * 13.56, 16.57, 9.62), 1.06, 1.06, "x")
        octagon(g, bone, f"main_wheel_{side}", axle, AXLE_Y, 2.84, "x", "rubber", .014)
        octagon(g, bone, f"wheel_hub_{side}", (axle[0] + sign * 1.38, AXLE_Y, 0),
                2.6, .31, "x", "wheel_hub", .01)

    g.bone("gear_tail", (0, 8.65, 80.62), "hull")
    strut(g, "gear_tail", "tail_wheel_fork", (0, 1.76, 84.92), (0, 9.1, 80.38),
          1.17, 1.03, "x", "steel")
    octagon(g, "gear_tail", "tail_wheel", (0, 1.76, 84.92), 1.76, 1.16,
            "x", "rubber", .011)


def build(g):
    g.bone("root")
    g.bone("hull")
    fuselage(g)
    nose(g)
    wings(g)
    tail(g)
    landing_gear(g)


OLIVE = (105, 113, 77)
BLUE = (41, 73, 132)
WHITE = (231, 229, 211)
PALETTE = {
    "metal": OLIVE, "fabric": (101, 110, 74),
    "upper_wing": (109, 117, 80), "lower_wing": (106, 115, 78),
    "strut": (83, 94, 63), "steel": (103, 108, 99), "alloy": (177, 181, 171),
    "engine": (44, 48, 43), "intake": (65, 73, 52), "exhaust": (83, 73, 62),
    "leather": (64, 54, 40), "cockpit": (47, 52, 39), "glass": (102, 133, 137),
    "well": (48, 55, 41), "rubber": (51, 53, 47), "wheel_hub": (100, 106, 83),
    "blade": (167, 175, 169), "rudder": BLUE,
}


def roundel(x, z, center_x, center_z, radius):
    dx, dz = abs(x) - center_x, center_z - z
    r = hypot(dx, dz) / radius
    if r > 1:
        return None
    ray_half_angle = pi / 12
    theta = abs((atan2(dx, dz) + ray_half_angle) % (2 * ray_half_angle) - ray_half_angle)
    inner, outer = .48, .87
    ray = inner * outer * sin(ray_half_angle)
    ray /= outer * sin(theta) + inner * sin(ray_half_angle - theta)
    return WHITE if r < .41 or .46 < r < ray else BLUE


def paint(sample, rng):
    cube, face = sample.cube, sample.face
    x, y, z = sample.point
    air_y = AXLE_Y + (y - AXLE_Y) * ATTITUDE_COS + z * ATTITUDE_SIN
    air_z = z * ATTITUDE_COS - (y - AXLE_Y) * ATTITUDE_SIN
    material = cube.material
    color = PALETTE[material]
    shade = rng.randint(-1, 1)

    if material in ("upper_wing", "lower_wing"):
        if face in ("up", "down"):
            is_upper = material == "upper_wing"
            center_x, center_z, radius = (55.0, 2.15, 9.4) if is_upper else (48.2, 17.15, 8.1)
            mark = roundel(x, air_z, center_x, center_z, radius)
            if mark is not None:
                color = mark
            else:
                shade -= 5 * (abs(x) % 4.03 < .34 and abs(x) > 8.4)
                shade -= 5 * (abs(air_z - (11.8 if is_upper else 24.8)) < .24)
            shade -= 11 * (face == "down")
        else:
            shade -= 12
    elif material in ("fabric", "metal"):
        shade += {"up": 5, "down": -14}.get(face, -3)
        if material == "metal" and face in ("east", "west", "up"):
            seam = any(abs(air_z - station) < .23 for station in (-12.1, 3.2, 15.78, 36.2))
            shade -= 13 * seam
            shade += 6 * (seam and air_y % 3.4 < .55)
        if cube.name.startswith("cowl") and face == "north":
            shade += 7
    elif material == "rudder":
        # Six blue and five white bands, blue at the top and bottom.
        band = int((air_y - RUDDER_BASE) * 11 / (RUDDER_TOP - RUDDER_BASE))
        color = BLUE if band % 2 == 0 else WHITE
        shade -= 9 * (face not in ("east", "west"))
    elif material == "engine" and face == "north":
        ey, ez = y - ENGINE_CENTER[1], x
        radius = hypot(ey, ez)
        cylinder = abs((atan2(ez, ey) + pi / 9) % (2 * pi / 9) - pi / 9)
        if 3.05 < radius < 9.35 and cylinder < .167:
            color = (108, 112, 100)
            shade -= 19 * (radius % 1.12 < .3)
            shade -= 22 * (cylinder > .105)
        elif 2.9 < radius < 8.3 and abs(cylinder - .19) < .04:
            color = (131, 136, 124)
    elif material == "rubber" and face in ("east", "west"):
        _, py, pz = cube.pivot
        radius = hypot(y - py, z - pz) / ((cube.end[1] - cube.start[1]) / 2)
        shade += 9 * (.72 < radius < .86) - 8 * (radius > .94)
    elif material in ("well", "wheel_hub") and face in ("east", "west"):
        _, py, pz = cube.pivot
        radius = hypot(y - py, z - pz) / ((cube.end[1] - cube.start[1]) / 2)
        shade += 15 * (.73 < radius < .92) - 17 * (radius < .36)
    elif material == "blade":
        color = (146, 154, 149) if face == "south" else color
        shade += 14 * (sample.u < .26)
    elif material == "glass":
        shade += 30 * (sample.v < .22) - 14 * (sample.v > .8)

    return tuple(max(0, min(255, channel + shade)) for channel in color)
