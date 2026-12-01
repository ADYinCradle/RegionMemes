"""A6M2 Model 21 in early overall gray, parked on its landing gear."""

from math import atan2, cos, degrees, hypot, sqrt


SPEC = {
    "zh_cn": "零式舰上战斗机",
    "en_us": "A6M2 Zero",
    "preview_title": "A6M2 Zero",
    "preview_subtitle": "MODEL 21 / EARLY IJN FINISH",
    "texture_size": 512,
    "texels_per_unit": 1.5,
    "seed": 210602,
}

COWL_Y = 28.75
PROP_HUB = (0, COWL_Y, -33.65)


def round_section(g, bone, name, center, radius, depth, material, axis):
    """Four overlapping bars make a faceted circular section."""
    axial = "xyz".index(axis)
    for index, angle in enumerate((0, 45, 90, 135)):
        half = [0, 0, 0]
        half[axial] = depth / 2 - index * .014
        half[(axial + 1) % 3] = radius
        half[(axial + 2) % 3] = radius * (sqrt(2) - 1)
        start = tuple(c - d for c, d in zip(center, half))
        end = tuple(c + d for c, d in zip(center, half))
        g.box(bone, f"{name}_{index}", start, end, material,
              axis=axis, angle=angle, pivot=center)


def side_box(g, bone, name, sign, start, end, material, **rotation):
    x0, x1 = sorted((sign * start[0], sign * end[0]))
    g.box(bone, name, (x0, *start[1:]), (x1, *end[1:]), material, **rotation)


def plan_strip(g, bone, name, sign, start, end, offset, width, y0, y1, material):
    """Lay a strip along an X/Z edge, shifting it along the edge normal."""
    xa, za = start
    xb, zb = end
    dx, dz = xb - xa, zb - za
    length = hypot(dx, dz)
    x, z = (xa + xb) / 2, (za + zb) / 2
    g.box(bone, name,
          (sign * x - length / 2, y0, z + offset),
          (sign * x + length / 2, y1, z + offset + width), material,
          axis="y", angle=-sign * degrees(atan2(dz, dx)),
          pivot=(sign * x, (y0 + y1) / 2, z))


def profile_strip(g, bone, name, a, b, x0, x1, offset, depth, material):
    """Lay a strip along a Z/Y profile, with its depth measured normal to the edge."""
    za, ya = a
    zb, yb = b
    z, y = (za + zb) / 2, (ya + yb) / 2
    half_length = hypot(zb - za, yb - ya) / 2
    g.box(bone, name, (x0, y + offset, z - half_length), (x1, y + offset + depth, z + half_length),
          material, axis="x", angle=-degrees(atan2(yb - ya, zb - za)), pivot=(0, y, z))


def fuselage(g):
    # Z, half-width, keel and deck heights. The ground stance lowers the tail.
    stations = (
        (-14.2, 9.15, 19.2, 37.2),
        (-2.0, 9.22, 17.3, 36.3),
        (20.0, 8.9, 15.1, 33.9),
        (42.0, 7.3, 13.4, 28.8),
        (63.0, 5.45, 12.0, 23.2),
        (83.0, 3.7, 9.5, 17.9),
        (98.0, 2.05, 6.3, 14.25),
        (104.4, .92, 6.9, 11.0),
    )
    for i, ((za, wa, ka, da), (zb, wb, kb, db)) in enumerate(zip(stations, stations[1:])):
        width = (wa + wb) / 2
        height = ((da - ka) + (db - kb)) / 2
        name = f"fuselage_{i}"
        profile_strip(g, "hull", f"{name}_deck", (za - .18, da), (zb + .18, db),
                      -.54 * width, .54 * width, -.50 * height, .50 * height, "fuselage")
        profile_strip(g, "hull", f"{name}_keel", (za - .18, ka), (zb + .18, kb),
                      -.52 * width, .52 * width, 0, .53 * height, "fuselage")
        profile_strip(g, "hull", f"{name}_shoulder", (za - .15, da - .10 * height),
                      (zb + .15, db - .10 * height), -.79 * width, .79 * width,
                      -.39 * height, .39 * height, "fuselage")
        profile_strip(g, "hull", f"{name}_lower", (za - .15, ka + .14 * height),
                      (zb + .15, kb + .14 * height), -.76 * width, .76 * width,
                      0, .41 * height, "fuselage")
        for side, sign in (("l", -1), ("r", 1)):
            # These long side skins taper in plan and meet the deck and keel strips.
            plan_strip(g, "hull", f"{name}_{side}", sign, (wa, za - .07), (wb, zb + .07),
                       0, .55 * width, (ka + kb) / 2 + .19 * height,
                       (da + db) / 2 - .20 * height, "fuselage_side")

    for name, y, z0, z1, radius, material in (
        ("cowl_lip", 29.10, -32.35, -30.05, 9.05, "cowl_lip"),
        ("cowl_front", 29.02, -30.25, -27.70, 9.78, "cowl"),
        ("cowl_shell", 28.61, -28.05, -13.80, 10.15, "cowl"),
        ("cowl_flaps", 28.34, -16.95, -12.20, 10.21, "cowl_flaps"),
    ):
        round_section(g, "hull", name, (0, y, (z0 + z1) / 2), radius, z1 - z0, material, "z")

    g.box("hull", "chin_intake", (-2.72, 17.30, -27.7), (2.72, 20.15, -20.6), "intake",
          axis="x", angle=-6)
    for side, sign in (("l", -1), ("r", 1)):
        side_box(g, "hull", f"exhaust_{side}", sign, (8.39, 20.25, -14.2),
                 (9.78, 21.65, -10.95), "exhaust")


def canopy(g):
    # Three distinct sections: raked screen, sliding hood and tapered rear glazing.
    g.box("hull", "canopy_sill", (-6.0, 32.0, -2.0), (6.0, 35.55, 28.8), "sill",
          axis="x", angle=7.2)
    g.box("hull", "canopy_cockpit", (-5.18, 32.5, 3.95), (5.18, 40.07, 17.5), "glass")
    g.box("hull", "canopy_crown", (-3.70, 39.15, 3.95), (3.70, 41.13, 17.5), "glass")
    for side, sign in (("l", -1), ("r", 1)):
        side_box(g, "hull", f"canopy_bevel_{side}", sign, (3.16, 38.8, 3.95),
                 (5.05, 40.16, 17.5), "glass", axis="z", angle=-38 * sign)

    profile_strip(g, "hull", "canopy_screen", (-3.3, 35.65), (4.0, 40.80),
                  -4.58, 4.58, -3.25, 3.25, "glass")
    profile_strip(g, "hull", "canopy_rear", (17.45, 40.92), (31.55, 31.90),
                  -4.44, 4.44, -4.45, 4.45, "glass")
    profile_strip(g, "hull", "antenna", (19.72, 39.35), (20.98, 48.8),
                  -.27, .27, -.38, 0.76, "mast")


def plan_panel(g, bone, name, sign, a, b, y, thickness, material):
    """Join the swept leading and trailing edges to a common rectangular core."""
    xa, fa, ra = a
    xb, fb, rb = b
    front, rear = max(fa, fb), min(ra, rb)
    low, high = y - thickness / 2, y + thickness / 2
    side_box(g, bone, f"{name}_skin", sign, (xa - .08, low, front - .035),
             (xb, high, rear + .035), material)
    span = xb - xa
    # Move each edge inward just enough to intersect the core.
    lead = (abs(fb - fa) + .42) * hypot(span, fb - fa) / span
    trail = (abs(rb - ra) + .42) * hypot(span, rb - ra) / span
    plan_strip(g, bone, f"{name}_leading", sign, (xa, fa), (xb, fb),
               0, lead, low + .09, high - .05, material)
    plan_strip(g, bone, f"{name}_trailing", sign, (xa, ra), (xb, rb),
               -trail, trail, low + .18, high - .10, material)


def wing(g, side, sign):
    # The wing closes around the shallower aileron section and the folding tip.
    stations = (
        (4.0, -12.4, 38.0),
        (17.0, -10.8, 34.1),
        (47.0, -6.6, 29.0),
        (62.0, -4.2, 20.78),
        (76.0, -1.25, 17.55),
        (85.5, 1.95, 15.36),
    )
    for i, (a, b, y, thickness) in enumerate(zip(
        stations, stations[1:], (20.25, 20.92, 21.76, 22.38, 22.92), (4.1, 3.25, 2.55, 2.12, 1.78),
    )):
        # At the inboard end of the aileron the fixed skin makes a step in plan.
        if i == 2:
            a = (a[0], a[1], 24.24)
        plan_panel(g, "hull", f"wing_{side}_{i}", sign, a, b, y, thickness, "wing")

    tip = ((85.38, 1.9, 19.95), (90.5, 4.0, 17.9), (94.15, 6.40, 15.5),
           (95.55, 8.55, 13.95), (96.0, 10.20, 12.25))
    for i, (a, b) in enumerate(zip(tip, tip[1:])):
        plan_panel(g, "hull", f"wing_{side}_tip_{i}", sign, a, b,
                   23.2 + .08 * i, 1.53 - .24 * i, "wing")

    bone = f"aileron_{side}"
    g.bone(bone, (65.5 * sign, 22.25, 20.23), "hull")
    aileron = ((47.15, 24.50, 28.94), (62.0, 21.04, 25.89),
               (76.0, 17.81, 22.47), (85.32, 15.66, 19.96))
    for i, (a, b) in enumerate(zip(aileron, aileron[1:])):
        plan_panel(g, bone, f"{bone}_{i}", sign, a, b,
                   21.66 + .54 * i, 1.47 - .17 * i, "fabric")


def tail(g):
    profile_strip(g, "hull", "fin_leading_edge", (73.2, 16.7), (92.4, 33.25),
                  -.68, .68, -6.2, 6.2, "fin")
    profile_strip(g, "hull", "fin_cap", (92.1, 33.15), (97.65, 33.82),
                  -.60, .60, -3.0, 3.0, "fin")
    g.box("hull", "fin_root", (-.95, 12.1, 82.1), (.95, 22.7, 98.05), "fin")
    g.box("hull", "fin_web", (-.76, 19.72, 90.1), (.76, 29.15, 97.91), "fin")
    g.box("hull", "fin_tip_web", (-.66, 26.1, 94.85), (.66, 32.52, 97.70), "fin")

    g.bone("rudder", (0, 21.4, 98.03), "hull")
    g.box("rudder", "rudder_web", (-.62, 10.75, 98.30), (.62, 30.95, 103.26), "fabric")
    profile_strip(g, "rudder", "rudder_cap", (98.02, 33.80), (101.45, 32.96),
                  -.54, .54, -3.50, 3.50, "fabric")
    profile_strip(g, "rudder", "rudder_edge", (102.98, 30.9), (106.16, 23.1),
                  -.53, .53, -2.95, 2.95, "fabric")
    profile_strip(g, "rudder", "rudder_lower_edge", (104.15, 12.1), (106.16, 23.1),
                  -.55, .55, 0, 2.53, "fabric")
    g.box("rudder", "rudder_corner", (-.57, 13.38, 102.92), (.57, 25.3, 105.08), "fabric")
    profile_strip(g, "rudder", "rudder_heel", (100.2, 9.4), (104.17, 12.22),
                  -.52, .52, 0, 2.78, "fabric")

    g.bone("elevator", (0, 13.04, 92.02), "hull")
    stabilizer = ((1.8, 77.10, 92.02), (18.2, 81.52, 91.93), (24.2, 84.91, 91.74),
                  (26.6, 87.70, 91.60))
    elevator = ((1.8, 92.27, 100.18), (18.2, 92.18, 98.43), (24.2, 91.99, 95.73),
                (26.6, 91.86, 93.58))
    for side, sign in (("l", -1), ("r", 1)):
        for i, (a, b) in enumerate(zip(stabilizer, stabilizer[1:])):
            plan_panel(g, "hull", f"stabilizer_{side}_{i}", sign, a, b,
                       13.2 + .10 * i, 1.66 - .25 * i, "tailplane")
        for i, (a, b) in enumerate(zip(elevator, elevator[1:])):
            plan_panel(g, "elevator", f"elevator_{side}_{i}", sign, a, b,
                       12.98 + .10 * i, 1.10 - .24 * i, "fabric")


def propeller(g):
    g.bone("propeller", PROP_HUB, "hull")
    for name, z0, z1, radius in (
        ("spinner_base", -34.6, -32.08, 4.2),
        ("spinner_mid", -36.8, -34.4, 3.46),
        ("spinner_tip", -38.8, -36.64, 2.10),
    ):
        round_section(g, "propeller", name, (0, COWL_Y, (z0 + z1) / 2),
                      radius, z1 - z0, "spinner", "z")
    for i, angle in enumerate((31, 151, 271)):
        for name, x0, x1, y0, y1, z0, z1 in (
            ("root", -.88, .86, 3.06, 9.1, -34.02, -33.27),
            ("blade", -1.68, 1.17, 7.9, 19.88, -34.17, -33.15),
            ("tip", -1.63, .94, 19.65, 22.09, -34.11, -33.21),
            ("cap", -1.43, .62, 21.85, 22.67, -34.06, -33.26),
        ):
            g.box("propeller", f"prop_{i}_{name}", (x0, COWL_Y + y0, z0),
                  (x1, COWL_Y + y1, z1), "blade", axis="z", angle=angle, pivot=PROP_HUB)


def main_gear(g, side, sign):
    bone = f"gear_{side}"
    axle_x, axle_y = 25.35 * sign, 4.5
    g.bone(bone, (26.0 * sign, 19.34, 3.6), "hull")
    profile_strip(g, bone, f"{bone}_leg", (-.25, 4.85), (3.5, 19.7),
                  axle_x - .84, axle_x + .84, -.66, 1.32, "strut")
    profile_strip(g, bone, f"{bone}_oleo", (-.30, 5.33), (1.40, 11.4),
                  axle_x - .64, axle_x + .64, -.47, .94, "chrome")

    round_section(g, bone, f"{bone}_tire", (axle_x, axle_y, 0), 4.5, 3.14, "tire", "x")
    round_section(g, bone, f"{bone}_hub", (axle_x - .25 * sign, axle_y, 0),
                  2.13, 3.45, "hub", "x")
    x0, x1 = sorted((26.78 * sign, 27.64 * sign))
    profile_strip(g, bone, f"{bone}_door", (-.27, 7.30), (3.35, 19.86),
                  x0, x1, -2.80, 5.6, "door")
    profile_strip(g, bone, f"{bone}_door_toe", (-.35, 5.13), (-.27, 7.38),
                  x0 + .07, x1 - .07, -2.20, 4.4, "door")


def tail_gear(g):
    bone = "gear_tail"
    g.bone(bone, (0, 9.01, 93.5), "hull")
    profile_strip(g, bone, "tailwheel_fork", (94.7, 2.1), (93.55, 9.75),
                  -.56, .56, -.59, 1.18, "strut")
    round_section(g, bone, "tailwheel_tire", (0, 1.78, 94.8), 1.78, 1.42, "tire", "x")
    round_section(g, bone, "tailwheel_hub", (0, 1.78, 94.8), .87, 1.51, "hub", "x")


def build(g):
    g.bone("root")
    g.bone("hull")
    fuselage(g)
    canopy(g)
    propeller(g)
    tail(g)
    for side, sign in (("l", -1), ("r", 1)):
        wing(g, side, sign)
        main_gear(g, side, sign)
    tail_gear(g)


GRAY = (206, 202, 180)
SHADE = (187, 186, 166)
RED = (171, 44, 39)
PALETTE = {
    "sill": (181, 181, 161),
    "mast": (82, 82, 72),
    "cowl": (49, 53, 54),
    "cowl_lip": (52, 57, 58),
    "cowl_flaps": (43, 47, 47),
    "intake": (47, 52, 52),
    "exhaust": (69, 63, 55),
    "spinner": (178, 179, 169),
    "strut": (70, 74, 71),
    "chrome": (144, 150, 144),
    "tire": (51, 52, 49),
    "hub": (139, 141, 128),
}


def skin(sample):
    material, face = sample.cube.material, sample.face
    x, y, z = sample.point
    span = abs(x)
    base = SHADE if face == "down" else GRAY
    if material == "wing" and face in ("up", "down"):
        if hypot(span - 63.4, z - 9.05) < 9.22:
            return RED
        fold = span - 85.62 - .022 * (z - 9)
        spar = z - (.066 * span + 2.15)
        if abs(fold) < .31 or (abs(spar) < .24 and 12 < span < 84):
            return (165, 166, 149)
        if face == "up" and hypot((span - 22.8) * .8, z - 11.1) < 2.73:
            return (190, 190, 170)
    if material in ("fuselage", "fuselage_side"):
        # The swept strips' long exterior wall is local north after rotation.
        side_face = face == "north" if material == "fuselage_side" else face in ("east", "west")
        if side_face:
            if hypot(z - 46.7, y - 20.85) < 6.45:
                return RED
            if hypot(z - 64.4, y - 18.3) < 1.23:
                return (167, 169, 151)
            if y < 16.3 + .047 * (37 - z):
                base = SHADE
        if any(abs(z - seam) < .29 for seam in (-11.5, 37.0, 59.8, 79.7)):
            return (163, 165, 148)
    if material == "fabric":
        return (186, 186, 168) if face == "down" else (199, 198, 178)
    if material == "door" and face in ("north", "south"):
        return SHADE
    return base


def glazing(sample):
    x, y, z = sample.point
    name, face = sample.cube.name, sample.face
    u, v = sample.u, sample.v
    frame = (186, 184, 163)
    if name == "canopy_screen":
        if abs(x) < .32 or abs(x) > 4.12 or v < .14 or v > .89:
            return frame
    elif name == "canopy_rear":
        if abs(x) > 4.07 and face == "up":
            return frame
        if abs(z - (24.7 - .6 * v)) < .41 or (face in ("east", "west") and v > .85):
            return frame
    elif min(abs(z - edge) for edge in (4.23, 10.08, 17.22)) < .42:
        return frame
    if face in ("east", "west") and y < 34.9:
        return frame
    if face == "up":
        return (93, 117, 122) if (.20 < u < .36) else (65, 89, 98)
    if .11 < v < .29:
        return (98, 125, 130)
    return (61, 83, 91)


def paint(sample, rng):
    cube, face = sample.cube, sample.face
    x, y, z = sample.point
    material = cube.material
    if material in ("wing", "fuselage", "fuselage_side", "fabric", "tailplane", "fin", "door"):
        color = skin(sample)
    elif material == "glass":
        color = glazing(sample)
    elif material == "blade":
        radius = hypot(x, y - COWL_Y)
        if 19.35 < radius < 20.16 or 21.02 < radius < 21.81:
            color = (143, 47, 39)
        elif face == "south":
            color = (83, 87, 82)
        else:
            color = (190, 192, 181)
    else:
        color = PALETTE[material]
        if material == "cowl_lip" and face == "north":
            radius = hypot(x, y - 29.10)
            if radius < 7.56:
                rib = cos(14 * atan2(y - 29.10, x))
                color = (49, 50, 47) if 4.20 < radius and rib > .38 else (31, 34, 34)
        elif material == "cowl_flaps" and face not in ("north", "south"):
            theta = degrees(atan2(y - 28.34, x))
            if abs(theta % 23 - 11.5) < 1.4:
                color = (32, 35, 36)
        elif material in ("intake", "exhaust") and face == ("north" if material == "intake" else "south"):
            if .15 < sample.u < .85 and .17 < sample.v < .83:
                color = (31, 34, 33)
        elif material == "hub" and face in ("east", "west"):
            radius = hypot(y - cube.pivot[1], z - cube.pivot[2])
            if radius < .86:
                color = (106, 110, 104)
    # Sparse, low-contrast variation keeps the paint mostly flat.
    delta = rng.choice((-2, -1, 0, 0, 0, 0, 0, 1, 2))
    return tuple(channel + delta for channel in color)
