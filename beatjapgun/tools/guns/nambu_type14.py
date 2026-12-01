"""Late Type 14 Nambu (8×22 mm Nambu) with the enlarged trigger guard."""

SPEC = {"registered": False, "gui_scale": .83, "blank_mark": 1}

MUZZLE = 4.75
CAP_END = 11.054
GRIP_PIVOT = [8, 8.9, 9.45]
# The C96 spans 18.6152 model units from the muzzle to the rotated grip heel.
UNITS_PER_MM = 18.6152 / 312
COORDINATE_SCALE = 227 * UNITS_PER_MM / (CAP_END - MUZZLE)
# Align the upper grip with the C96 for the shared hand display transforms.
DISPLAY_GRIP_PIVOT = [8, 7.9, 11.18]


def to_model_space(point):
    return [round(target + (value - source) * COORDINATE_SCALE, 4)
            for value, source, target in zip(point, GRIP_PIVOT, DISPLAY_GRIP_PIVOT)]


def build(g):
    body = [
        # Slender exposed barrel with a slightly thicker shoulder at the receiver.
        *g.rounded_strip(MUZZLE, 6.87, 9.32, 9.68, .36, "blued"),
        *g.rounded_strip(6.87, 7.45, 9.28, 9.72, .45, "blued"),
        *g.rounded_strip(7.45, 7.83, 9.21, 9.79, .58, "steel"),
        g.strip(MUZZLE, MUZZLE + .008, 9.40, 9.60, .19, "black"),
        g.strip(5.01, 5.39, 9.63, 9.74, .25, "blued"),
        g.strip(5.11, 5.28, 9.72, 9.89, .12, "steel"),
        # Tubular upper receiver, flat frame and exposed circular rear cap.
        *g.rounded_strip(7.73, 10.58, 9.13, 9.89, .69, "blued"),
        g.strip(7.48, 10.49, 8.80, 9.28, .72, "blued"),
        g.strip(8.30, 9.27, 9.76, 9.90, .42, "inset"),
        g.strip(10.12, 10.44, 9.84, 10.00, .36, "steel"),
        *g.rounded_strip(10.52, 10.73, 9.22, 9.79, .56, "black"),
        *g.rounded_strip(10.71, CAP_END - .08, 9.09, 9.90, .81, "steel"),
        *g.rounded_strip(CAP_END - .08, CAP_END, 9.13, 9.86, .73, "blued"),
        # The large bow is open on both sides. Chamfered corners round its silhouette.
        g.strip(7.28, 7.53, 8.17, 8.63, .43, "blued"),
        g.tilted_strip(7.13, 7.72, 8.55, 8.77, .43, "blued", [8, 8.66, 7.43], -45),
        g.tilted_strip(7.25, 7.86, 7.90, 8.12, .43, "blued", [8, 8.01, 7.55], 45),
        g.strip(7.67, 8.58, 7.69, 7.92, .45, "blued"),
        g.tilted_strip(8.46, 9.12, 7.88, 8.10, .43, "blued", [8, 7.99, 8.79], -45),
        g.strip(8.91, 9.17, 8.07, 8.86, .44, "blued"),
        g.tilted_strip(8.46, 8.58, 8.16, 8.84, .22, "steel", [8, 8.80, 8.52], -22.5),
        g.strip(8.00, 8.40, 8.99, 9.17, .10, "steel", 7.62),
    ]

    def grip_part(front, back, bottom, top, width, tile, x=8):
        return g.tilted_strip(front, back, bottom, top, width, tile, GRIP_PIVOT, -22.5, x)

    body.extend([
        grip_part(8.72, 10.01, 6.37, 8.94, .64, "blued"),
        grip_part(8.76, 10.03, 6.27, 6.47, .78, "steel"),
    ])
    for x in (7.64, 8.36):
        body.extend([
            grip_part(8.79, 9.98, 6.47, 8.69, .17, "walnut", x),
            grip_part(8.87, 9.91, 6.57, 8.58, .19, "grip", x),
        ])
    for x in (7.54, 8.46):
        body.append(grip_part(9.32, 9.49, 6.65, 6.82, .04, "steel", x))

    extension = [
        grip_part(8.81, 9.99, 5.81, 6.34, .66, "inset"),
        grip_part(8.74, 10.07, 5.65, 5.83, .77, "steel"),
    ]
    optic = [
        g.strip(8.01, 8.32, 9.82, 10.17, .34, "steel"),
        g.strip(9.69, 10.01, 9.82, 10.17, .34, "steel"),
        *g.rounded_strip(7.80, 10.14, 10.15, 10.64, .48, "blued"),
        *g.rounded_strip(7.64, 8.10, 10.08, 10.71, .62, "black"),
        *g.rounded_strip(7.625, 7.64, 10.17, 10.62, .43, "glass"),
    ]
    for element in (*body, *extension, *optic):
        element["from"] = to_model_space(element["from"])
        element["to"] = to_model_space(element["to"])
        if "rotation" in element:
            rotation = element["rotation"]
            rotation["origin"] = to_model_space(rotation["origin"])
    return body, extension, optic
