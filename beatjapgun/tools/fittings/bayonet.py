"""Long knife bayonet with a matching blued scabbard."""

LABELS = ("刺刀", "Bayonet")
MELEE = True
VIEW_BOX = (31, 8)
STROKES = (
    ("outline", "M1 4 L5 2 H20 V1 H23 V3 H28 L30 4 V6 H23 V7 H21 V5 H5 Z"),
    ("detail", "M5 3 H18 M5 5 H19 M24 4 H28 M24 5 H26"),
    ("brass", "M20 1 H23"),
    ("red", "M28 5 H29"),
)


def hilt(g):
    parts = [
        g.upright(7.8, -3.10, 3.15, 1.48, 1.14, "blued"),
        g.upright(7.8, -2.40, 3.15, 1.77, 1.45, "walnut", uv_rotation=90),
        g.upright(7.8, -3.62, -2.36, 1.90, 1.62, "blued"),
        g.box([8.32, -3.42, 8.58], [8.87, -2.85, 8.87], "edge"),
        g.box([6.61, 3.02, 7.17], [9.70, 3.74, 8.83], "blued"),
        g.box([6.44, 2.75, 7.37], [6.89, 3.69, 8.63], "steel"),
    ]
    # A hollow mounting ring sits off the blade axis.
    for x, z, width, depth, angle in (
        (10.36, 7.10, .97, .27, 0), (10.36, 8.90, .97, .27, 0),
        (9.46, 8, .27, .97, 0), (11.26, 8, .27, .97, 0),
        (9.70, 7.34, .74, .27, 45), (11.02, 8.66, .74, .27, 45),
        (9.70, 8.66, .74, .27, -45), (11.02, 7.34, .74, .27, -45),
    ):
        ring = g.box([x - width / 2, 3.02, z - depth / 2],
                     [x + width / 2, 3.74, z + depth / 2], "steel")
        if angle:
            ring["rotation"] = {"origin": [x, 3.38, z], "axis": "y", "angle": angle}
        parts.append(ring)
    for y in (-1.24, 1.51):
        parts.append(g.upright(7.8, y, y + .38, .42, 1.57, "steel"))
    return parts


def build(g):
    blade = [
        g.box([7.04, 3.61, 7.62], [8.33, 16.86, 8.38], "steel", trim_v=True),
        g.box([8.30, 3.78, 7.82], [8.72, 16.88, 8.18], "edge", trim_v=True),
        g.box([7.27, 4.56, 7.59], [7.70, 15.56, 8.41], "inset", trim_v=True),
    ]
    # The inset steps support one continuous, angled cutting edge at the point.
    for y0, y1, x0, x1, depth in (
        (16.86, 17.39, 7.04, 8.43, .64),
        (17.39, 17.96, 7.04, 8.19, .61),
        (17.96, 18.53, 7.04, 7.95, .56),
        (18.53, 19.10, 7.05, 7.72, .49),
        (19.10, 19.67, 7.07, 7.47, .43),
        (19.67, 20.14, 7.10, 7.27, .31),
    ):
        blade.append(g.box([x0, y0, 8 - depth / 2], [x1, y1, 8 + depth / 2],
                           "steel", trim_v=True))
    blade.append(g.box([8.40, 16.72, 7.88], [8.73, 20.42, 8.12], "edge",
                       angle=22.5, pivot=[8.58, 16.75, 8], trim_v=True))
    return hilt(g) + blade


def sheathed(g):
    return hilt(g) + [
        g.upright(7.88, 3.74, 19.48, 2.16, 1.24, "blued", trim_v=True),
        g.upright(7.88, 4.76, 19.26, 1.57, 1.40, "olive_steel", trim_v=True),
        g.upright(7.88, 3.69, 4.88, 2.39, 1.56, "steel"),
        g.upright(7.88, 19.24, 20.04, 2.04, 1.25, "blued"),
        g.upright(7.88, 20.04, 20.57, 1.69, 1.13, "blued"),
        g.upright(7.88, 20.57, 20.84, 1.22, .82, "steel"),
        g.upright(7.88, 5.84, 7.09, 2.22, 1.50, "black"),
        # Belt hanger raised off the scabbard, with an open back.
        g.box([6.82, 5.81, 8.56], [7.35, 6.28, 9.39], "grip"),
        g.box([6.82, 7.38, 8.56], [7.35, 7.83, 9.39], "grip"),
        g.box([6.82, 6.23, 9.12], [7.35, 7.44, 9.47], "grip"),
        g.box([6.95, 7.25, 9.43], [7.23, 7.57, 9.55], "brass"),
    ]


VARIANTS = {"sheathed": sheathed}
