"""An old wooden rifle with a barrel that climbs from the receiver."""

from math import cos, radians, sin


SPEC = {"registered": False, "gui_scale": .48}


def build(g):
    wood = "worn_stock"
    wrist = [8, 9.10, 11.25]
    toe = [8, 8.20, 13.72]
    body = [
        g.tilted_strip(10.83, 15.02, 8.48, 9.65, 1.73, wood, wrist, 22.5),
        g.tilted_strip(13.02, 21.80, 8.01, 8.92, 2.03, wood, toe, 20),
        g.tilted_strip(13.16, 21.77, 7.93, 8.14, 1.74, wood, toe, 20),
        *g.rounded_strip(14.28, 16.21, 7.52, 8.89, 1.90, wood),
        *g.rounded_strip(16.07, 18.56, 6.80, 9.11, 2.09, wood),
        *g.rounded_strip(18.41, 20.69, 5.89, 9.19, 2.26, wood),
        *g.rounded_strip(20.54, 22.02, 5.26, 9.19, 2.28, wood),
        *g.rounded_strip(21.98, 22.23, 5.21, 9.23, 2.31, "blued"),
        *g.rounded_strip(1.49, 12.23, 8.11, 9.68, 1.94, wood),
        *g.rounded_strip(5.18, 7.11, 9.47, 10.81, 1.65, "worn_steel"),
        *g.rounded_strip(6.77, 10.99, 9.41, 10.54, 1.68, "blued"),
        g.strip(6.92, 10.65, 10.42, 10.65, .87, "worn_steel"),
        g.strip(10.74, 11.44, 9.81, 10.46, 1.22, "worn_steel"),
        g.strip(6.21, 10.78, 7.78, 8.16, 1.43, "worn_steel"),
        *g.guard(8.26, 6.89, 2.65),
        g.tilted_strip(9.66, 9.89, 7.31, 8.10, .25, "worn_steel", [8, 8.02, 9.8], 20),
        g.box([8.54, 9.80, 10.02], [10.00, 10.13, 10.47], "worn_steel"),
        g.strip(9.87, 10.65, 9.43, 10.13, .51, "blued", 9.94),
        g.strip(3.74, 4.49, 10.56, 10.91, .75, "worn_steel"),
        g.strip(4.17, 4.41, 10.86, 11.06, .52, "blued"),
    ]
    # The short intermediate sections ease the silhouette into its final 30° rise.
    y, z = 10.16, 6.40
    for length, angle, width in ((1.92, 0, .97), (2.09, 9, .94), (2.39, 19, .87), (13.50, 30, .72)):
        pivot = [8, y, z]
        front = round(z - length, 4)
        body.append(g.tilted_strip(front - .1, z + .09, y - width / 2, y + width / 2,
                                   width, "worn_steel", pivot, angle))
        if angle in (9, 19):
            fore_end = front if angle == 9 else front + .72
            body.append(g.tilted_strip(fore_end, z + .3, y - 1.65, y - .29,
                                       1.52, wood, pivot, angle))
        if angle == 19:
            body.append(g.tilted_strip(front + .68, front + 1.04, y - 1.67, y + .55,
                                       1.63, "blued", pivot, angle))
        if angle == 30:
            body += [
                g.tilted_strip(front - .11, front + .29, y - .38, y + .38, .77,
                               "blued", pivot, angle),
                g.tilted_strip(front + .48, front + 1.20, y + .34, y + .53, .52,
                               "worn_steel", pivot, angle),
                g.tilted_strip(front + .72, front + .94, y + .50, y + .86, .30,
                               "blued", pivot, angle),
            ]
        y = round(y + length * sin(radians(angle)), 4)
        z = round(z - length * cos(radians(angle)), 4)

    for x in (6.85, 9.15):
        for z, height, angle in ((19.30, 1.11, 17), (19.81, .89, 14), (20.27, .74, 20)):
            body.append(g.tilted_strip(z, z + .10, 7.27, 7.27 + height, .062,
                                       "stock_gouge", [8, 7.27, z], angle, x))
    return body, [], []
