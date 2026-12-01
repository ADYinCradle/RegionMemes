"""Chinese Air Force Polikarpov I-16 Type 10, in a three-point parked stance."""

from math import atan2, cos, degrees, hypot, pi, radians, sin, tan


SPEC = {
    "zh_cn": "伊-16 战斗机",
    "en_us": "Polikarpov I-16",
    "preview_title": "Polikarpov I-16",
    "preview_subtitle": "TYPE 10 / CHINESE AIR FORCE / 1939",
    "texture_size": 512,
    "texels_per_unit": 1.55,
    "seed": 161939,
}

# Type 10 dimensions in AirPages' variant table: 6.074 m long, 9.004 m span,
# 3.250 m high. The parked height includes the upper propeller tip.
HUB = (0, 31.0, -26.15)
SPAN = 72.032
RUDDER_HINGE = 61.35


def polygon(g, bone, name, center, radius, depth, material, axis, sides=12):
    """Intersect diametric bars to make a clean circular rim with flat facets."""
    axial = "xyz".index(axis)
    radial, tangent = (axial + 1) % 3, (axial + 2) % 3
    half_width = radius * tan(pi / sides)
    for i in range(sides // 2):
        half = [0, 0, 0]
        # Small cap offsets keep the overlapped end faces distinct in both exports.
        half[axial] = depth / 2 - .009 * i
        half[radial], half[tangent] = radius, half_width
        g.box(bone, f"{name}_{i + 1}", tuple(c - h for c, h in zip(center, half)),
              tuple(c + h for c, h in zip(center, half)), material,
              axis=axis, angle=i * 360 / sides, pivot=center)


def profile(g, bone, name, x0, x1, start, end, depth, material):
    """A centerline in the side view, specified as two (Z, Y) points."""
    za, ya = start
    zb, yb = end
    z, y = (za + zb) / 2, (ya + yb) / 2
    half = hypot(zb - za, yb - ya) / 2
    g.box(bone, name, (x0, y - depth / 2, z - half),
          (x1, y + depth / 2, z + half), material,
          axis="x", angle=-degrees(atan2(yb - ya, zb - za)))


def edge_panel(g, bone, name, sign, start, end, inset, y0, y1, material):
    """Put a spanwise box alongside an (absolute X, Z) planform edge."""
    xa, za = start
    xb, zb = end
    angle = atan2(zb - za, xb - xa)
    half = hypot(xb - xa, zb - za) / 2
    x = (xa + xb) / 2 - sin(angle) * inset / 2
    z = (za + zb) / 2 + cos(angle) * inset / 2
    depth = abs(inset) / 2
    g.box(bone, name, (sign * x - half, y0, z - depth),
          (sign * x + half, y1, z + depth), material,
          axis="y", angle=-sign * degrees(angle))


def fuselage(g):
    hull = "hull"
    # The nearly circular cowl reads in silhouette before the smaller details.
    polygon(g, hull, "cowl", (0, 30.1, -17.4), 10.9, 14.0, "cowl", "z")
    polygon(g, hull, "cowl_lip", (0, 30.7, -24.30), 10.52, 1.28, "lip", "z")
    polygon(g, hull, "shutter_plate", (0, 30.7, -24.90), 9.64, .34, "shutters", "z")
    # Broad longitudinal skins bridge the ring, firewall and cockpit.
    for name, half_width, shift, depth in (
        ("spine", 4.35, .15, 19.9), ("shoulders", 7.40, .05, 17.1),
        ("cheeks", 9.58, -.10, 11.8),
    ):
        profile(g, hull, f"forward_{name}", -half_width, half_width,
                (-13.0, 28.4 + shift), (9.15, 24.2 + shift), depth, "skin")
    profile(g, hull, "cowl_fairing", -3.2, 3.2, (-13.0, 40.08),
            (3.20, 34.60), 1.7, "skin")

    # The cockpit has a recessed floor and seat below the coaming.
    profile(g, hull, "cockpit_belly", -6.9, 6.9, (7.7, 20.3), (25.8, 17.8), 10.9, "skin")
    g.box(hull, "cockpit_floor", (-5.2, 22.9, 8.8), (5.2, 23.9, 24.8), "cockpit")
    g.box(hull, "seat", (-3.22, 24.0, 17.1), (3.22, 25.1, 24.3), "seat")
    g.box(hull, "seat_back", (-3.3, 24.5, 22.4), (3.3, 30.3, 23.8), "seat",
          axis="x", angle=12)
    for side, sign in (("l", -1), ("r", 1)):
        x0, x1 = sorted((4.68 * sign, 8.2 * sign))
        profile(g, hull, f"cockpit_side_{side}", x0, x1,
                (7.95, 26.69), (24.85, 25.11), 10.6, "skin")
        x0, x1 = sorted((4.47 * sign, 5.22 * sign))
        profile(g, hull, f"coaming_{side}", x0, x1,
                (8.2, 32.13), (23.7, 30.79), .62, "coaming")
        # Short side panes meet the center pane at the bow of the open cockpit.
        x = sign * 3.48
        g.box(hull, f"windscreen_{side}", (x - 1.56, 33.07, 8.70),
              (x + 1.56, 36.28, 9.18), "glass", axis="y", angle=-sign * 41)
    g.box(hull, "windscreen_center", (-2.68, 33.03, 7.55), (2.68, 38.02, 8.06),
          "glass", axis="x", angle=18)
    profile(g, hull, "headrest_fairing", -3.35, 3.35, (23.2, 30.5), (30.8, 28.4),
            3.95, "skin")

    # Sloping skins on the upper deck and the narrowing sides keep the tail light.
    for name, width, a, b, depth in (
        ("tail_deck", 2.05, (23.8, 28.55), (62.5, 13.45), 5.2),
        ("tail_upper", 4.62, (23.8, 25.32), (43.1, 18.09), 6.5),
        ("tail_upper_aft", 2.66, (39.0, 19.04), (63.8, 12.3), 4.9),
        ("tail_keel", 3.44, (23.2, 15.62), (63.2, 10.47), 4.8),
    ):
        profile(g, hull, name, -width, width, a, b, depth, "skin")
    for side, sign in (("l", -1), ("r", 1)):
        for i, (start, end, inset, bottom, top) in enumerate((
            ((7.98, 22.5), (5.38, 42.7), 8.80, 15.14, 24.34),
            ((5.48, 41.95), (2.08, 63.8), 6.83, 11.60, 17.54),
            ((7.74, 24.05), (5.33, 42.25), 8.08, 12.57, 16.05),
        ), 1):
            # Follow the taper toward the centerline, rather than stepping the sides.
            # For a Z-oriented taper the inset is perpendicular to its outer edge.
            edge_panel(g, hull, f"tail_flank_{side}_{i}", sign, start, end,
                       inset, bottom, top, "skin")
    g.box(hull, "tailpost", (-1.48, 8.5, 61.3), (1.48, 14.6, 65.4), "skin")


def wings(g):
    for side, sign in (("l", -1), ("r", 1)):
        def panel(name, start, end, inset, y0, y1, bone="hull"):
            edge_panel(g, bone, f"{name}_{side}", sign, start, end, inset, y0, y1, "wing")

        # The thick center section gives way to swept outer panels and clipped tips.
        panel("wing_root", (0, -10.8), (17.9, -10.8), 35.63, 13.0, 17.50)
        panel("wing_root_trailing", (14.8, 24.92), (27.1, 24.43), -9.0, 14.02, 16.85)
        panel("wing_spar", (16.3, -1.6), (64.9, -1.6), 14.2, 14.05, 17.20)
        panel("wing_leading", (17.15, -10.79), (62.9, -2.1), 14.45, 14.38, 17.06)
        panel("wing_trailing", (16.2, 20.74), (65.8, 16.23), -12.7, 14.50, 16.96)
        panel("wing_tip_leading", (62.0, -2.25), (68.15, .56), 10.1, 14.70, 16.82)
        panel("wing_tip_curve", (67.71, .45), (71.37, 4.41), 5.17, 14.87, 16.69)
        panel("wing_tip_core", (64.7, 3.65), (71.03, 3.65), 12.40, 14.89, 16.70)
        panel("wing_tip_cap", (70.95, 4.38), (SPAN, 4.38), 9.13, 15.12, 16.54)
        panel("wing_tip_trailing", (65.37, 21.91), (71.10, 15.50), -5.90, 14.74, 16.61)

        bone = f"aileron_{side}"
        g.bone(bone, (sign * 45.8, 15.55, 18.09), "hull")
        panel("aileron", (26.90, 19.84), (65.65, 16.30), 5.53, 14.84, 16.44, bone)


def empennage(g):
    g.bone("elevator", (0, 15.84, 56.44), "hull")
    for side, sign in (("l", -1), ("r", 1)):
        for name, start, end, inset, bottom, top, bone in (
            ("tailplane", (1.4, 46.1), (18.4, 51.7), 7.3, 14.90, 16.71, "hull"),
            ("tailplane_spar", (1.8, 56.40), (18.73, 56.40), -5.48, 14.81, 16.78, "hull"),
            ("tailplane_tip", (17.2, 53.30), (19.55, 53.30), 3.10, 15.02, 16.40, "hull"),
            ("elevator", (1.55, 56.49), (18.63, 56.49), 5.25, 15.04, 16.50, "elevator"),
            ("elevator_trailing", (1.55, 63.4), (18.2, 60.91), -2.66, 15.17, 16.32, "elevator"),
        ):
            edge_panel(g, bone, f"{name}_{side}", sign, start, end, inset, bottom, top, "tailplane")

    profile(g, "hull", "fin_leading", -.67, .67, (43.0, 16.0), (56.45, 29.83), 4.15, "skin")
    g.box("hull", "fin_web", (-.76, 13.0, 51.1), (.76, 28.0, 61.17), "skin")
    g.box("hull", "fin_crown", (-.58, 27.5, 55.9), (.58, 31.2, 61.17), "skin")
    g.box("hull", "fin_root", (-.9, 12.9, 45.2), (.9, 19.2, 56.3), "skin")
    g.bone("rudder", (0, 23.0, RUDDER_HINGE), "hull")
    g.box("rudder", "rudder_web", (-.58, 13.0, 61.47), (.58, 30.98, 66.37), "rudder")
    profile(g, "rudder", "rudder_rounding", -.47, .47, (65.35, 15.08),
            (67.18, 24.95), 2.44, "rudder")
    g.box("rudder", "rudder_aft", (-.50, 19.0, 65.9), (.50, 27.12, 68.384), "rudder")
    g.box("rudder", "rudder_top", (-.43, 27.0, 65.88), (.43, 29.89, 67.51), "rudder")


def propeller(g):
    g.bone("propeller", HUB, "hull")
    polygon(g, "propeller", "spinner_base", (0, HUB[1], -26.13), 2.55, 2.50, "spinner", "z")
    polygon(g, "propeller", "spinner_nose", (0, HUB[1], -27.95), 1.62, 1.68, "spinner", "z")
    for side, sign in (("upper", 1), ("lower", -1)):
        for name, x0, x1, inner, outer, depth in (
            ("root", -.69, .69, 1.75, 8.3, .69),
            ("blade", -1.21, 1.09, 7.55, 18.5, .61),
            ("tip_base", -1.13, .73, 18.16, 20.78, .52),
            ("tip", -.82, .39, 20.45, 21.49, .48),
        ):
            xa, xb = sorted((sign * x0, sign * x1))
            ya, yb = sorted((HUB[1] + sign * inner, HUB[1] + sign * outer))
            z = HUB[2] + .22
            g.box("propeller", f"prop_{side}_{name}", (xa, ya, z - depth / 2),
                  (xb, yb, z + depth / 2), "blade", axis="z", angle=-14, pivot=HUB)


def landing_gear(g):
    for side, sign in (("l", -1), ("r", 1)):
        bone = f"gear_{side}"
        g.bone(bone, (sign * 15.25, 14.4, .45), "hull")
        wheel = (sign * 19.10, 5.55, 0)
        polygon(g, bone, f"tire_{side}", wheel, 5.55, 3.50, "wheel", "x")
        polygon(g, bone, f"hub_{side}", wheel, 2.71, 3.86, "wheel", "x", sides=8)
        x = sign * 17.03
        g.box(bone, f"oleo_{side}", (x - .69, 5.42, -.56), (x + .69, 16.04, .96),
              "steel", axis="z", angle=sign * 21)
        g.box(bone, f"brace_{side}", (sign * 13.2 - .39, 7.2, -.32),
              (sign * 13.2 + .39, 14.93, .60), "steel", axis="z", angle=sign * 50)
        x = sign * 18.23
        g.box(bone, f"gear_door_{side}", (x - .42, 7.0, -3.05), (x + .42, 15.55, 3.59),
              "underside", axis="z", angle=sign * 21)

    g.bone("gear_tail", (0, 9.34, 57.5), "hull")
    profile(g, "gear_tail", "tail_fork", -.48, .48, (58.2, 9.52), (60.6, 2.06), 1.20, "steel")
    polygon(g, "gear_tail", "tail_tire", (0, 2.06, 60.6), 2.06, 1.71, "wheel", "x", sides=8)


def build(g):
    g.bone("root")
    g.bone("hull")
    fuselage(g)
    wings(g)
    empennage(g)
    propeller(g)
    landing_gear(g)


GREEN = (89, 107, 65)
BLUE_GRAY = (150, 174, 178)
BLUE = (36, 67, 134)
WHITE = (234, 230, 211)
PALETTE = {
    "cowl": (78, 92, 62), "coaming": (53, 50, 38), "cockpit": (46, 51, 40),
    "seat": (60, 64, 47), "steel": (103, 108, 103), "underside": BLUE_GRAY,
    "spinner": (126, 137, 129), "lip": (91, 105, 72),
}


def roundel(x, z):
    """Twelve white rays, separated from the white disk by a blue ring."""
    dx, dz = abs(x) - 49.4, z - 8.75
    r = hypot(dx, dz) / 8.55
    if r > 1:
        return None
    angle = (atan2(dx, dz) + pi / 12) % (pi / 6) - pi / 12
    ray_tip = .81 / (cos(angle) + 3.10 * abs(sin(angle)))
    return WHITE if r < .36 or .435 < r < ray_tip else BLUE


def paint(sample, rng):
    cube, face, (x, y, z) = sample.cube, sample.face, sample.point
    u, v = sample.u, sample.v
    material = cube.material
    shade = 0

    if material in ("skin", "wing", "tailplane", "cowl"):
        if material in ("wing", "tailplane"):
            color = BLUE_GRAY if face == "down" else GREEN
            if face in ("east", "west", "north", "south") and v > .58:
                color = BLUE_GRAY
            if material == "wing" and face in ("up", "down"):
                badge = roundel(x, z)
                if badge:
                    return badge
                # A root joint and the edge of the metal leading sheet.
                if abs(abs(x) - 17.65) < .33 or abs(z - (-3.3 + .159 * abs(x))) < .28:
                    shade -= 13
            if cube.name.startswith(("aileron_", "elevator_")):
                shade -= 7
        else:
            boundary = max(10.85, 23.7 - .216 * (z + 12))
            color = BLUE_GRAY if y < boundary else PALETTE.get(material, GREEN)
            cowling_joint = abs(z + 11.25) < .31
            forward_panel_joint = abs(z - 5.8) < .26 and y > boundary + 1.0
            if cowling_joint or forward_panel_joint:
                shade -= 17
            if material == "cowl" and face not in ("north", "south"):
                # Break the ring with subtle fasteners and the exhaust recess.
                if abs(z + 21.8) < .27 and int((atan2(x, y - 30.1) + pi) * 5.75) % 3 == 0:
                    shade += 15
                if -13.1 < z < -9.1 and 9.0 < abs(x) and 24.1 < y < 25.68:
                    color = (58, 55, 44)
    elif material == "shutters":
        dx, dy = x, y - 30.7
        r = hypot(dx, dy)
        a = (atan2(dx, dy) + pi / 9) % (2 * pi / 9) - pi / 9
        # Nine rounded cooling openings in the radial engine's front plate.
        opening = ((r - 6.25) / 2.25) ** 2 + ((a * r) / 1.13) ** 2
        cooler_intake = (abs(dx) < 1.58 and -8.64 < dy < -7.90
                         or abs(dx) < .53 and -9.46 < dy < -8.1)
        if face == "north" and cooler_intake:
            color = (48, 55, 47)
        elif face == "north" and opening < 1:
            color = (38, 41, 37) if opening < .75 else (62, 68, 59)
        else:
            color = (101, 111, 91) if r < 8.98 else (71, 80, 62)
    elif material == "rudder":
        color = BLUE if int((y - 13.0) / 2.30) % 2 == 0 else WHITE
        if z < 61.93:
            shade -= 12
    elif material == "glass":
        framed = min(u, 1 - u) < .107 or min(v, 1 - v) < .10
        color = (56, 64, 49) if framed else (98, 132, 143)
        if not framed and abs(v - (.27 + u * .40)) < .12:
            color = (145, 174, 176)
    elif material == "wheel":
        r = hypot(y - cube.pivot[1], z - cube.pivot[2])
        radius = (cube.end[1] - cube.start[1]) / 2
        hub_radius = 2.71 if radius > 2.1 else .83
        color = (84, 93, 83) if r < hub_radius and face in ("east", "west") else (47, 48, 44)
        shade += 15 * (.74 < r / radius < .82) - 8 * (r / radius > .95)
    elif material == "blade":
        color = (139, 147, 137) if face == "north" else (56, 62, 55)
        if cube.name.endswith("_tip"):
            color = (170, 170, 143) if face == "north" else (100, 105, 90)
        shade += 12 * (u < .23)
    else:
        color = PALETTE[material]

    if material in ("skin", "cowl", "wing", "tailplane", "lip"):
        shade += 3 * (face == "up") - 4 * (face == "down")
        # Occasional tiny chips along a high-contact edge only.
        if (material == "lip" or abs(abs(x) - 17.65) < .85) and rng.randrange(43) == 0:
            shade += 17
    return tuple(max(0, min(255, item + shade)) for item in color)
