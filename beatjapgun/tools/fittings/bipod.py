"""Two hinged steel legs shown in their deployed and stowed positions."""

LABELS = ("两脚架", "Bipod")
MELEE = False
VIEW_BOX = (19, 15)
STROKES = (
    ("outline", "M4 1 H15 V4 H13 L17 12 H18 V14 H14 L10 6 H9 L5 14 H1 V12 H2 L6 4 H4 Z"),
    ("detail", "M5 1 H14 M7 4 H12 M6 6 L4 10 M13 6 L15 10"),
    ("brass", "M2 13 H4 M15 13 H17"),
    ("red", "M8 3 H11"),
)

PIVOT_Y = 12.0
PIVOT_Z = 7.0


def assembly(g, folded):
    parts = [
        g.box([4.91, 12.64, 5.57], [11.09, 13.32, 8.43], "steel"),
        g.box([5.10, 11.62, 5.64], [6.08, 12.76, 8.36], "blued"),
        g.box([9.92, 11.62, 5.64], [10.90, 12.76, 8.36], "blued"),
        g.box([6.09, 13.26, 6.60], [9.91, 13.61, 7.40], "blued"),
        g.box([6.82, 12.0, 8.37], [9.18, 12.46, 8.66], "steel"),
        g.box([7.69, 12.08, 8.59], [8.31, 12.64, 8.95], "brass"),
    ]
    for x, angle in ((5.77, -22.5), (10.23, 22.5)):
        parts.extend([
            g.box([x - .68, 11.41, 6.02], [x + .68, 12.68, 8.08], "blued"),
            g.box([x - .39, 11.73, 8.03], [x + .39, 12.37, 8.29], "edge"),
        ])
        for y0, y1, half_width, z0, z1, material in (
            (6.92, 11.91, .43, 6.57, 7.43, "blued"),
            (7.52, 11.08, .24, 7.38, 7.50, "steel"),
            (6.18, 7.22, .54, 6.44, 7.60, "steel"),
            (3.76, 6.52, .32, 6.71, 7.29, "edge"),
            (3.37, 4.29, .53, 6.36, 7.64, "blued"),
            (3.09, 3.52, .83, 6.13, 7.87, "black"),
            (3.52, 3.71, .68, 6.22, 7.79, "steel"),
        ):
            if folded:
                # Bake a quarter-turn about the same hinge into the box coordinates.
                part = g.box([x - half_width, PIVOT_Y + z0 - PIVOT_Z, PIVOT_Z + PIVOT_Y - y1],
                             [x + half_width, PIVOT_Y + z1 - PIVOT_Z, PIVOT_Z + PIVOT_Y - y0],
                             material, trim_v=True)
            else:
                part = g.box([x - half_width, y0, z0], [x + half_width, y1, z1], material,
                             angle=angle, pivot=[x, PIVOT_Y, PIVOT_Z], trim_v=True)
            parts.append(part)
    return parts


def build(g):
    return assembly(g, folded=False)


def folded(g):
    return assembly(g, folded=True)


VARIANTS = {"folded": folded}
