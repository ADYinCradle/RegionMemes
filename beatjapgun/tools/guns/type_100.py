SPEC = {
    "registered": True,
    "gui_scale": .59,
    "blank_mark": 3,
    "blank_recipe": (
        [" CP", "IGI", " C "],
        {"I": "#c:ingots/iron", "C": "#c:ingots/copper", "G": "#c:ingots/gold", "P": "minecraft:paper"},
        "#c:ingots/gold",
    ),
}


def build(g):
    body = [
        *g.stock(11.1,19.0,5.37,8.9,"walnut"),g.strip(-.5,12.0,7.9,9.5,2.20,"honey"),
        *g.rounded_strip(-7.4,-.05,9.06,10.93,1.94,"vent"),*g.rounded_strip(-7.85,-7.31,9.24,10.72,1.68,"blued"),
        g.strip(-.30,10.79,9.18,11.39,2.1,"blued"),g.strip(2.05,8.7,9.41,11.18,2.19,"inset"),
        g.strip(8.68,10.5,9.23,11.45,2.25,"steel"),g.strip(-6.50,-6.01,10.90,11.47,.69,"blued"),
        *g.ring(7.77,11.16,1.07), *g.guard(7.55,6.77,2.78),
        g.box([5.4,9.22,-.72],[7.06,10.86,2.15],"steel"),
        g.box([2.2,9.28,-.51],[5.5,10.63,1.96],"blued"),
        g.box([-.68,9.23,-.18],[2.25,10.6,2.07],"inset"),
        g.box([-3.42,9.18,.38],[-.63,10.56,2.61],"blued"),
        g.box([-4.82,9.13,.99],[-3.34,10.54,3.00],"steel"),
    ]
    extension = [g.box([-6.98,9.04,1.61],[-4.7,10.49,3.54],"blued"),
                 g.box([-7.42,8.98,1.8],[-6.85,10.55,3.65],"brass")]
    return body, extension, g.optic()
