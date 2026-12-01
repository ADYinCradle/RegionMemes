"""Nakajima Ki-27 with fixed spatted gear, in a parked attitude."""

from math import atan2, cos, degrees, hypot, sin, sqrt

SPEC = {
    "zh_cn": "九七式战斗机",
    "en_us": "Ki-27 Nate",
    "preview_title": "Nakajima Ki-27 Nate",
    "preview_subtitle": "ARMY TYPE 97 FIGHTER / FIXED SPATTED GEAR",
    "texture_size": 512,
    "texels_per_unit": 1.35,
    "seed": 9727,
}

# At 16 units per metre: span 180.96, propeller to rudder 120.48, height 52.
# The plane of the two main tyre contact patches lies at Y=0, centred at Z=0.
HUB = (0, 34.5, -36.1)
WINGTIP = 90.48
RUDDER_END = 82.18
HINGE_TAIL = 72.5
GEAR_TRACK = 23.1


def strip(g, bone, name, a, b, across, thickness, axis, material):
    """Join points in the plane perpendicular to the extrusion axis."""
    depth = "xyz".index(axis)
    u, v = (depth + 1) % 3, (depth + 2) % 3
    du, dv = b[0] - a[0], b[1] - a[1]
    length = hypot(du, dv)
    center = [0.0, 0.0, 0.0]
    center[depth] = sum(across) / 2
    center[u] = (a[0] + b[0]) / 2
    center[v] = (a[1] + b[1]) / 2
    half = [0.0, 0.0, 0.0]
    half[depth], half[u], half[v] = (across[1] - across[0]) / 2, length / 2, thickness / 2
    g.box(bone, name, tuple(c - h for c, h in zip(center, half)),
          tuple(c + h for c, h in zip(center, half)), material,
          axis=axis, angle=degrees(atan2(dv, du)))


def octagon(g, bone, name, center, radius, depth, axis, material):
    """Build a faceted round section from four bars with separated end faces."""
    along = "xyz".index(axis)
    u, v = (along + 1) % 3, (along + 2) % 3
    for i, angle in enumerate((0, 45, 90, 135)):
        half = [0.0, 0.0, 0.0]
        half[along] = depth / 2 - .013 * i
        half[u], half[v] = radius, radius * (sqrt(2) - 1)
        g.box(bone, f"{name}_{i}", tuple(c - h for c, h in zip(center, half)),
              tuple(c + h for c, h in zip(center, half)), material,
              axis=axis, angle=angle, pivot=center)


def fuselage(g):
    hull = "hull"
    # Short radial cowling and three shallow transitions into the tapered body.
    octagon(g, hull, "cowling_lip", (0, 34.5, -33.05), 9.96, 2.6, "z", "intake")
    octagon(g, hull, "cowling", (0, 34.1, -26.06), 10.48, 12.3, "z", "cowl")
    octagon(g, hull, "cowling_exit", (0, 32.9, -18.5), 9.6, 5.2, "z", "cowl")
    strip(g, hull, "cowling_dorsal_blend", (43.72, -22.0), (38.3, -9.8),
          (-4.17, 4.17), 1.3, "x", "cowl")
    # Each section overlaps the next. Narrower lower and upper bands clip the shoulders.
    for name, a, b, side, height in (
        ("forward", (32.0, -19.8), (26.8, 9.8), 8.42, 16.3),
        ("cockpit", (27.4, 5.8), (24.5, 26.0), 7.93, 15.1),
        ("aft", (24.78, 23.8), (20.55, 43.7), 6.48, 12.8),
        ("tail_cone", (20.85, 41.5), (16.05, 63.0), 4.85, 10.0),
        ("tail_root", (16.4, 60.0), (12.5, 77.8), 2.75, 6.9),
    ):
        for band, width, lift, depth_ratio, material in (
            ("skin", side, 0, .65, "body"),
            ("crown", side * .73, height * .27, .48, "body"),
            ("keel", side * .72, -height * .26, .48, "body"),
        ):
            strip(g, hull, f"{name}_{band}", (a[0] + lift, a[1]), (b[0] + lift, b[1]),
                  (-width, width), height * depth_ratio, "x", material)

    # Low windscreen, framed sliding hood, and the raised decking that follows it.
    strip(g, hull, "cockpit_sill", (36.7, -5.5), (34.6, 20.4),
          (-5.9, 5.9), 1.65, "x", "frame")
    strip(g, hull, "windscreen", (37.1, -5.5), (44.9, 1.2),
          (-4.65, 4.65), 2.4, "x", "glass")
    g.box(hull, "windscreen_base", (-4.72, 36.72, -3.5), (4.72, 42.32, 3.0), "glass")
    strip(g, hull, "sliding_hood", (41.65, .0), (40.05, 16.0),
          (-5.03, 5.03), 8.3, "x", "glass")
    strip(g, hull, "hood_crown", (45.8, 1.65), (44.1, 16.4),
          (-3.55, 3.55), 2.25, "x", "glass")
    strip(g, hull, "rear_glazing", (40.2, 14.4), (35.9, 23.4),
          (-4.72, 4.72), 7.65, "x", "glass")
    strip(g, hull, "decking", (39.25, 19.3), (28.0, 42.6),
          (-3.62, 3.62), 6.1, "x", "body")
    strip(g, hull, "decking_shoulders", (35.4, 21.0), (27.4, 42.7),
          (-5.0, 5.0), 6.2, "x", "body")

    for sign, side in ((-1, "l"), (1, "r")):
        x0, x1 = sorted((sign * 8.8, sign * 10.3))
        g.box(hull, f"{side}_exhaust_slot", (x0, 26.8, -20.1), (x1, 28.1, -14.6), "exhaust")


def chord_panel(g, bone, name, sign, a, b, y, thickness, material):
    """A wing panel with straight swept margins and a broad central plate.

    Stations are (semispan, leading edge, trailing edge). Each swept margin
    meets the core on the inside and stays within the span of the panel.
    """
    span0, front0, back0 = a
    span1, front1, back1 = b
    x0, x1 = sorted((sign * span0, sign * span1))
    front, back = max(front0, front1), min(back0, back1)
    g.box(bone, f"{name}_core", (x0, y - thickness / 2, front - .14),
          (x1, y + thickness / 2, back + .14), material)
    for label, z0, z1, inward in (("nose", front0, front1, 1), ("hem", back0, back1, -1)):
        sweep = z1 - z0
        if abs(sweep) < .15:
            continue
        angle = atan2(sweep, span1 - span0)
        cosine, sine = cos(angle), sin(angle)
        width = (abs(sweep) + 1.1) * cosine
        shift = -inward * sine * width
        outer_x0 = span0 - min(0, shift)
        outer_x1 = span1 - max(0, shift)
        rate = sweep / (span1 - span0)
        center_shift = shift / 2
        z_shift = inward * cosine * width / 2
        # Recess the margins slightly so their overlaps do not share UV planes.
        strip(g, bone, f"{name}_{label}",
              (z0 + rate * (outer_x0 - span0) + z_shift, sign * (outer_x0 + center_shift)),
              (z0 + rate * (outer_x1 - span0) + z_shift, sign * (outer_x1 + center_shift)),
              (y - thickness / 2 + .033, y + thickness / 2 - .033), width, "y", material)


def wings(g):
    hull = "hull"
    # The shallow centre section sits low in the fuselage. Outer panels rise
    # through the span; the thicker spars are tilted to carry the dihedral.
    for sign, side in ((-1, "l"), (1, "r")):
        for label, a, b, y, thickness in (
            ("root", (2.8, -11.3, 29.8), (23.65, -11.3, 27.8), 23.15, 3.8),
            ("inner", (23.05, -11.33, 27.82), (48.1, -9.05, 25.0), 23.4, 2.95),
            ("outer", (47.4, -9.12, 18.05), (74.5, -6.05, 14.86), 24.8, 2.23),
            ("tip_base", (73.15, -6.23, 14.88), (84.25, -3.0, 13.44), 26.0, 1.73),
            ("tip_curve", (83.85, -3.15, 13.34), (88.45, .45, 12.15), 26.54, 1.34),
            ("tip_cap", (87.9, -.05, 12.00), (WINGTIP, 3.8, 8.0), 26.65, 1.05),
        ):
            chord_panel(g, hull, f"{side}_{label}", sign, a, b, y, thickness, "wing")
        # Main load-bearing section, thickest at the leading third of the chord.
        strip(g, hull, f"{side}_spar", (sign * 15.3, 22.55), (sign * 80.5, 24.85),
              (-6.45, 13.05), 3.12, "z", "wing")
        # An inboard flared fillet meets the fuselage near the trailing edge.
        chord_panel(g, hull, f"{side}_fillet", sign, (4.1, -10.8, 33.8),
                    (13.0, -10.8, 30.2), 24.52, 2.0, "wing")

        bone = f"aileron_{side}"
        g.bone(bone, (sign * 64.0, 24.8, 15.9), hull)
        for label, a, b, y in (
            ("inboard", (47.65, 18.09, 25.18), (74.5, 14.78, 21.17), 24.77),
            ("outboard", (73.25, 14.86, 21.45), (85.55, 13.31, 15.18), 25.62),
        ):
            chord_panel(g, bone, f"{side}_aileron_{label}", sign, a, b, y, 1.42, "fabric")


def empennage(g):
    hull = "hull"
    g.bone("rudder", (0, 23.0, HINGE_TAIL), hull)
    g.bone("elevator", (0, 14.1, 66.5), hull)
    for sign, side in ((-1, "l"), (1, "r")):
        for label, a, b, y in (
            ("inner", (1.6, 55.0, 66.45), (17.5, 59.7, 66.45), 14.14),
            ("outer", (16.0, 59.2, 66.48), (23.35, 63.95, 66.46), 14.08),
        ):
            chord_panel(g, hull, f"{side}_stabilizer_{label}", sign, a, b, y, 1.55, "tail")
        for label, a, b, y in (
            ("inner", (1.8, 66.55, 75.7), (17.9, 66.55, 72.5), 14.11),
            ("tip", (15.9, 66.57, 72.94), (23.55, 66.58, 68.3), 14.05),
        ):
            chord_panel(g, "elevator", f"{side}_elevator_{label}", sign, a, b, y, 1.12, "fabric")

    g.box(hull, "fin_web", (-1.16, 13.0, 65.2), (1.16, 29.45, 72.62), "tail")
    strip(g, hull, "fin_leading_edge", (16.0, 52.2), (31.05, 67.08),
          (-1.39, 1.39), 4.0, "x", "tail")
    strip(g, hull, "fin_middle", (16.0, 59.05), (27.15, 69.7),
          (-1.01, 1.01), 8.0, "x", "tail")
    strip(g, hull, "fin_tip", (29.6, 65.25), (32.1, 72.35),
          (-.84, .84), 3.6, "x", "tail")
    g.box(hull, "fin_root", (-1.65, 12.8, 55.2), (1.65, 18.7, 72.43), "tail")

    g.box("rudder", "rudder_web", (-.93, 11.0, 72.68), (.93, 31.85, 79.15), "fabric")
    g.box("rudder", "rudder_mid", (-.68, 14.0, 78.9), (.68, 27.5, RUDDER_END), "fabric")
    strip(g, "rudder", "rudder_top", (31.95, 72.85), (29.1, 80.15),
          (-.73, .73), 2.45, "x", "fabric")
    strip(g, "rudder", "rudder_heel", (11.2, 73.0), (14.8, 81.72),
          (-.75, .75), 1.9, "x", "fabric")


def undercarriage(g):
    for sign, side in ((-1, "l"), (1, "r")):
        x = sign * GEAR_TRACK
        bone = f"gear_{side}"
        g.bone(bone, (x, 22.7, -.5), "hull")
        octagon(g, bone, f"{side}_tyre", (x, 5.75, 0), 5.75, 4.9, "x", "rubber")
        strip(g, bone, f"{side}_leg", (x, 22.4), (x + sign * .76, 12.9),
              (-3.6, 3.6), 4.46, "z", "spat")
        strip(g, bone, f"{side}_leg_fairing", (21.9, -.54), (12.7, -1.53),
              (x - 2.8, x + 2.8), 5.65, "x", "spat")
        # Deep teardrop casings cover the wheel shoulders and narrow aft.
        strip(g, bone, f"{side}_spat_flank", (5.75, -3.65), (7.95, 7.5),
              (x - 3.75, x + 3.75), 7.5, "x", "spat")
        strip(g, bone, f"{side}_spat_nose", (5.2, -5.9), (12.55, -3.45),
              (x - 3.2, x + 3.2), 2.8, "x", "spat")
        strip(g, bone, f"{side}_spat_bottom_lip", (2.15, -3.82), (3.0, 5.45),
              (x - 3.35, x + 3.35), 1.35, "x", "spat")
        strip(g, bone, f"{side}_spat_crown", (10.55, -4.0), (15.8, 1.7),
              (x - 3.57, x + 3.57), 5.5, "x", "spat")
        strip(g, bone, f"{side}_spat_tail", (12.1, -.8), (8.75, 8.0),
              (x - 2.83, x + 2.83), 5.95, "x", "spat")

    g.bone("gear_tail", (0, 10.8, 67.3), "hull")
    strip(g, "gear_tail", "skid_strut", (10.9, 67.15), (1.25, 70.65),
          (-.86, .86), 1.1, "x", "exhaust")
    g.box("gear_tail", "skid_shoe", (-.83, 0, 68.85), (.83, 1.13, 72.37), "exhaust")


def propeller(g):
    bone = "propeller"
    g.bone(bone, HUB, "hull")
    _, y, _ = HUB
    octagon(g, bone, "hub_back", (0, y, -35.37), 2.4, 1.75, "z", "hub")
    octagon(g, bone, "hub_cap", (0, y, -37.22), 1.73, 2.16, "z", "hub")
    # Opposed metal blades, parked diagonally so both are visible from the front.
    for sign, label in ((1, "a"), (-1, "b")):
        for section, a, b, width in (
            ("shank", (0.65, 1.1), (5.1, 6.2), 1.94),
            ("blade", (4.8, 5.85), (12.28, 14.83), 3.12),
            ("tip", (11.63, 14.04), (13.36, 16.90), 2.31),
        ):
            start = (sign * a[0], y + sign * a[1])
            end = (sign * b[0], y + sign * b[1])
            strip(g, bone, f"{label}_{section}", start, end,
                  (-36.92, -36.14) if section == "blade" else (-36.82, -36.23),
                  width, "z", "blade")


def build(g):
    g.bone("root")
    g.bone("hull", parent="root")
    fuselage(g)
    propeller(g)
    wings(g)
    empennage(g)
    undercarriage(g)


PALETTE = {
    "body": (153, 161, 137), "cowl": (147, 155, 133), "intake": (147, 155, 133),
    "wing": (157, 164, 142), "tail": (151, 160, 137), "fabric": (151, 159, 137),
    "spat": (145, 153, 128), "frame": (137, 149, 127), "glass": (54, 76, 78),
    "rubber": (49, 51, 45), "exhaust": (71, 66, 56), "hub": (126, 131, 117),
    "blade": (93, 99, 91),
}
HINOMARU = (157, 39, 32)


def paint(sample, rng):
    material = sample.cube.material
    face = sample.face
    x, y, z = sample.point
    color = PALETTE[material]
    shade = rng.choice((0, 0, 0, 0, 1, -1))

    if material in ("wing", "tail", "fabric", "body", "cowl", "intake", "spat"):
        shade -= 10 * (face == "down") + 3 * (face in ("east", "west"))
        if material == "wing" and face in ("up", "down"):
            if hypot(abs(x) - 66.1, z - 4.7) < 8.9:
                color = HINOMARU
            elif min(abs(z - 8.4), abs(abs(x) - 29.4), abs(abs(x) - 45.9)) < .29:
                shade -= 11
        elif material == "body" and face in ("east", "west"):
            if hypot(z - 37.5, y - 22.7) < 5.42:
                color = HINOMARU
            elif min(abs(z + 12.3), abs(z - 20.65), abs(z - 49.1)) < .29:
                shade -= 13
        elif material == "cowl":
            shade -= 15 * (abs(z + 22.8) < .26)
        elif material == "spat" and face in ("east", "west"):
            shade -= 11 * (abs(y - 10.6 - .12 * z) < .3)

    if material == "intake" and face == "north":
        radius = hypot(x, y - HUB[1])
        if radius < 8.44:
            angle = atan2(y - HUB[1], x)
            fin = cos(9 * angle) > .41 and 3.1 < radius < 8.15
            color = (80, 81, 68) if fin else (45, 48, 41)
            shade -= 9 * (fin and int(radius * 2) % 2 == 0)
        elif radius > 9.25:
            shade += 8
    elif material == "glass":
        frame = (abs(z - .95) < .55 or abs(z - 8.25) < .47 or abs(z - 15.6) < .55
                 or abs(y - (37.6 - .085 * z)) < .55 or abs(z - (.56 * y - 24.7)) < .58
                 or (face == "up" and abs(x) > 3.08))
        if frame:
            color = PALETTE["frame"]
        elif face == "up":
            color = (80, 105, 104)
        elif 40.5 < y + .12 * z < 41.7:
            shade += 10
    elif material == "blade" and face == "north":
        color = (130, 136, 127)
    return tuple(max(0, min(255, channel + shade)) for channel in color)
