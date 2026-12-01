"""Early Type 99 short rifle with its sight wings and wire monopod open."""

SPEC = {
    "registered": False,
    "gui_scale": .48,
    "blank_mark": 5,
}

# Use the Zhongzheng spec's Type 38 scale and the AWM RELAWM24865 length.
UNITS_PER_MM = 35.41 / 1275
MUZZLE = -10.5
BUTT = round(MUZZLE + 1115 * UNITS_PER_MM, 3)


def build(g):
    body = [
        # Walnut stock, lower butt splice and full-length upper handguard.
        *g.stock(10.45, BUTT - .11, 5.24, 9.18, "walnut"),
        *g.rounded_strip(-7.40, 12.25, 8.02, 9.69, 1.98, "walnut"),
        *g.rounded_strip(-6.96, 2.36, 9.65, 10.47, 1.63, "walnut"),
        g.tilted_strip(16.05, BUTT - .17, 6.31, 6.40, 2.35, "umber",
                       [8, 6.35, BUTT - .17], 11.25),
        # Exposed barrel, protected front blade, bands and under-barrel hardware.
        *g.rounded_strip(MUZZLE, -6.94, 9.63, 10.46, .95, "blued"),
        g.strip(-10.38, -10.16, 9.66, 10.43, .90, "steel"),
        g.strip(-9.65, -8.93, 10.35, 10.61, 1.15, "blued"),
        g.strip(-9.51, -9.10, 10.59, 11.05, .28, "edge"),
        g.strip(-9.58, -9.00, 10.59, 11.24, .20, "blued", 7.52),
        g.strip(-9.58, -9.00, 10.59, 11.24, .20, "blued", 8.48),
        g.strip(-7.73, -7.01, 8.12, 10.62, 2.08, "blued"),
        g.strip(-4.54, -3.79, 8.06, 10.55, 2.14, "blued"),
        g.strip(-7.89, -6.97, 7.83, 8.18, .83, "blued"),
        g.strip(-7.48, -7.03, 7.59, 7.87, .63, "steel"),
        g.strip(-9.44, -7.60, 8.77, 8.99, .25, "steel"),
        # Ladder aperture and the two transverse anti-aircraft sight wings.
        g.strip(2.27, 4.39, 9.65, 10.64, 1.40, "blued"),
        g.strip(2.59, 3.35, 10.60, 11.36, .85, "steel"),
        *g.ring(3.09, 10.90, 1.08),
        g.box([6.26, 11.29, 3.24], [7.68, 11.51, 3.61], "steel"),
        g.box([8.32, 11.29, 3.24], [9.74, 11.51, 3.61], "steel"),
        g.strip(3.19, 3.65, 11.44, 11.80, .24, "edge", 6.40),
        g.strip(3.19, 3.65, 11.44, 11.80, .24, "edge", 9.60),
        # Stepped dust cover, bolt knob and rear safety.
        g.strip(4.16, 10.66, 9.56, 10.43, 1.62, "blued"),
        *g.rounded_strip(4.40, 9.85, 9.76, 11.13, 1.86, "blued"),
        g.strip(4.46, 9.80, 9.88, 10.03, .10, "steel", 7.04),
        g.strip(4.46, 9.80, 9.88, 10.03, .10, "steel", 8.96),
        *g.rounded_strip(9.83, 10.70, 9.74, 10.95, 1.34, "black"),
        g.strip(10.55, 10.84, 9.99, 10.71, 1.15, "steel"),
        g.box([8.68, 10.15, 9.17], [10.04, 10.47, 9.60], "steel",
              {"origin": [8.68, 10.31, 9.38], "axis": "z", "angle": -22.5}),
        g.strip(9.02, 9.80, 9.55, 10.18, .73, "blued", 10.06),
        # Trigger bow, magazine floorplate and left sling mounts.
        *g.guard(7.93, 6.92, 2.51),
        g.strip(5.32, 7.89, 7.82, 8.11, 1.38, "inset"),
        g.tilted_strip(9.16, 9.41, 7.27, 8.06, .24, "steel", [8, 8.02, 9.29], 22.5),
        g.strip(16.78, 17.70, 6.95, 7.30, .17, "steel", 6.83),
        g.strip(-4.57, -3.79, 8.41, 8.73, .20, "steel", 6.86),
    ]

    # Single wire loop spans the two band pivots and meets at one foot.
    pivot = [8, 7.88, -4.23]
    body.extend([
        g.strip(-4.49, -3.97, 7.55, 8.24, 1.80, "black"),
        g.tilted_strip(-4.35, -4.11, 3.84, 7.93, .20, "blued", pivot, 22.5, 7.26),
        g.tilted_strip(-4.35, -4.11, 3.84, 7.93, .20, "blued", pivot, 22.5, 8.74),
        g.tilted_strip(-4.36, -4.10, 3.65, 3.89, 1.60, "steel", pivot, 22.5),
    ])

    extension = [
        g.strip(5.35, 7.85, 6.84, 8.00, 1.40, "inset"),
        g.strip(5.27, 7.88, 6.65, 6.94, 1.54, "brass"),
    ]
    # Raised receiver mounts keep the optional optic above the sight wings.
    optic = [
        g.strip(4.93, 5.55, 11.02, 12.55, .67, "steel"),
        g.strip(8.37, 9.00, 11.02, 12.55, .67, "steel"),
        g.strip(3.53, 10.05, 12.27, 13.31, 1.11, "black"),
        g.strip(3.04, 4.22, 12.09, 13.47, 1.40, "blued"),
        g.strip(2.98, 3.05, 12.25, 13.31, 1.13, "glass"),
        g.strip(9.68, 10.25, 12.20, 13.38, 1.26, "blued"),
    ]
    return body, extension, optic
