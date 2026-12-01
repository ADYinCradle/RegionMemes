"""A folded canvas rifle sling with an open steel slider and end loop."""

LABELS = ("枪背带", "Rifle Sling")
MELEE = False
VIEW_BOX = (22, 12)
STROKES = (
    ("outline", "M2 3 L5 1 H16 L20 3 L21 6 L19 9 L15 11 H10 L3 9 L1 7 Z"),
    ("detail", "M4 4 L6 3 H15 L18 4 L19 6 L17 8 L14 9 H10 L4 7 Z"),
    ("brass", "M7 1 V4 M10 1 V4 M18 4 L20 3"),
    ("green", "M7 9 L10 10 H14"),
)


def build(g):
    parts = []
    for x, y, z, length, angle in (
        (7.70, 10.65, 8.00, 6.75, 0),
        (3.83, 10.00, 7.95, 1.86, 45),
        (3.16, 8.21, 7.90, 2.45, 90),
        (3.83, 6.48, 7.95, 1.91, -45),
        (6.35, 5.09, 8.00, 4.32, -22.5),
        (9.80, 4.28, 8.04, 3.40, 0),
        (12.27, 5.05, 8.08, 2.45, 45),
        (13.13, 7.32, 8.02, 3.08, 90),
        (12.11, 9.68, 8.06, 2.82, -45),
    ):
        # Author vertical sections directly to stay within the model's tilt angles.
        vertical = angle == 90
        half_x, half_y = (.61, length / 2) if vertical else (length / 2, .61)
        tilt = 0 if vertical else angle
        parts.append(g.box([x - half_x, y - half_y, z - .24],
                           [x + half_x, y + half_y, z + .24],
                           "canvas", angle=tilt, pivot=[x, y, z], uv_rotation=90 if vertical else 0))
    parts += [
        # The return tail is doubled through the slider on the upper run.
        g.box([6.78, 10.09, 8.21], [10.66, 11.18, 8.60], "canvas"),
        g.box([10.35, 10.06, 8.27], [10.67, 11.21, 8.64], "canvas_seam"),
        g.box([6.12, 9.75, 7.63], [6.49, 11.53, 8.83], "steel"),
        g.box([8.16, 9.75, 7.63], [8.53, 11.53, 8.83], "steel"),
        g.box([6.48, 11.20, 7.75], [8.19, 11.53, 8.73], "edge"),
        g.box([6.48, 9.75, 7.75], [8.19, 10.07, 8.73], "blued"),
        g.box([7.15, 10.02, 8.55], [7.46, 11.25, 8.88], "steel"),
        # A through-loop and folded canvas keeper finish the second end.
        g.box([12.52, 7.05, 8.20], [13.74, 8.16, 8.63], "canvas_seam"),
        g.box([13.52, 7.01, 7.80], [14.67, 7.31, 8.43], "steel"),
        g.box([13.52, 8.00, 7.80], [14.67, 8.30, 8.43], "edge"),
        g.box([14.41, 7.26, 7.80], [14.72, 8.05, 8.43], "steel"),
    ]
    return parts
