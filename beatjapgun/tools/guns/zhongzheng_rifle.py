"""Zhongzheng Type 24, with a straight bolt handle and walnut stock."""

SPEC = {
    "registered": True,
    "gui_scale": .48,
    "tiles": {"zhongzheng_oiled_walnut": ("805337", "wood")},
}

# Match the Type 38 model's 35.41-unit span to the 1275 mm museum example.
UNITS_PER_MM = 35.41 / 1275
MUZZLE = -9.8
BUTT = round(MUZZLE + 1110 * UNITS_PER_MM, 3)
BARREL_END = round(MUZZLE + 600 * UNITS_PER_MM, 3)


def build(g):
    wood = "zhongzheng_oiled_walnut"
    body = [
        # One-piece stock with a lower comb, metal buttplate and upper handguard.
        *g.stock(10.65, BUTT - .11, 5.48, 9.24, wood),
        *g.rounded_strip(-7.12, 12.1, 8.08, 9.68, 1.96, wood),
        g.strip(-6.55, 2.71, 9.64, 10.44, 1.42, wood),
        # Barrel, front sight, nose cap, cleaning rod and bayonet lug.
        *g.rounded_strip(MUZZLE, BARREL_END, 9.69, 10.43, .82, "blued"),
        g.strip(-9.17, -8.51, 10.35, 10.59, .70, "steel"),
        g.strip(-9.03, -8.68, 10.58, 11.05, .33, "blued"),
        g.strip(-7.58, -6.77, 8.12, 10.63, 2.04, "blued"),
        g.strip(-3.41, -2.87, 8.10, 10.57, 2.06, "blued"),
        g.strip(-7.96, -6.92, 7.89, 8.28, .88, "steel"),
        g.strip(-7.60, -6.88, 7.61, 7.91, .56, "blued"),
        g.strip(-8.84, -7.45, 8.53, 8.76, .25, "steel"),
        g.strip(-3.10, -2.66, 7.74, 8.12, .91, "black", 7.47),
        # Tangent rear sight and stepped Mauser receiver.
        g.strip(2.21, 4.30, 10.10, 10.58, 1.29, "blued"),
        g.strip(2.54, 4.20, 10.55, 10.84, .60, "steel"),
        g.strip(3.81, 4.29, 10.77, 11.02, .79, "blued"),
        g.strip(4.10, 10.59, 9.45, 10.19, 1.50, "blued"),
        g.strip(4.37, BARREL_END, 10.16, 10.92, 1.68, "blued"),
        g.strip(6.78, 9.05, 10.13, 10.48, 1.18, "inset"),
        g.strip(6.83, 9.12, 10.39, 10.62, .57, "steel"),
        g.strip(8.93, 10.18, 10.16, 10.83, 1.56, "blued"),
        g.strip(10.04, 10.81, 9.92, 10.58, 1.29, "steel"),
        g.strip(10.39, 10.79, 10.42, 10.89, .46, "blued"),
        g.strip(10.45, 11.60, 9.44, 9.77, .74, "blued"),
        # Straight bolt stem projects from the right side of the receiver.
        g.box([8.57, 9.98, 9.71], [10.20, 10.35, 10.13], "steel",
              {"origin": [8.65, 10.17, 9.92], "axis": "z", "angle": -22.5}),
        g.strip(9.52, 10.31, 9.32, 9.77, .84, "blued", 10.14),
        g.strip(9.58, 10.25, 9.14, 9.95, .61, "blued", 10.14),
        g.strip(9.67, 10.15, 9.30, 9.80, .18, "steel", 10.58),
        # Trigger bow, floorplate and rear sling loop.
        g.strip(6.00, 10.33, 7.96, 8.18, 1.35, "blued"),
        g.strip(7.84, 8.18, 6.98, 8.04, .56, "blued"),
        g.strip(7.91, 10.20, 6.78, 7.05, .60, "blued"),
        g.strip(10.03, 10.40, 6.95, 8.04, .60, "blued"),
        g.tilted_strip(9.10, 9.36, 7.17, 8.12, .26, "steel", [8, 8.1, 9.24], 22.5),
        g.strip(17.87, 18.56, 5.76, 6.08, .93, "steel"),
    ]
    extension = [
        g.strip(6.12, 7.72, 6.57, 8.05, 1.29, "inset"),
        g.strip(6.04, 7.75, 6.40, 6.69, 1.47, "brass"),
    ]
    return body, extension, g.optic()
