SPEC = {
    "registered": True,
    "gui_scale": .48,
    "blank_mark": 2,
    "blank_recipe": (
        ["IWI", " P ", " W "],
        {"I": "#c:ingots/iron", "W": "#minecraft:planks", "P": "minecraft:paper"},
        "#c:ingots/iron",
    ),
}


def build(g):
    body = [
        *g.stock(11.75,22.7,5.25,9.24,"cherry"),g.strip(-9.3,13.0,8.23,9.79,1.92,"cherry"),
        g.strip(-7.9,.48,9.72,10.53,1.54,"walnut"),*g.rounded_strip(-12.6,-7.8,9.68,10.4,.82,"blued"),
        g.strip(-9.45,-8.75,8.2,10.65,2.07,"blued"),g.strip(-3.78,-3.1,8.13,10.65,2.02,"blued"),
        g.strip(.28,8.93,9.66,10.7,1.42,"blued"),g.strip(5.04,10.06,10.15,11.09,1.5,"steel"),
        g.strip(1.0,3.13,10.6,11.08,.64,"black"),g.strip(-11.72,-11.28,10.35,11.07,.48,"steel"),
        g.strip(8.48,9.1,10.08,10.6,1.05,"edge",9.07),g.strip(8.61,9.29,9.61,10.31,.81,"blued",9.6),
        g.strip(4.82,7.55,7.6,8.25,1.44,"inset"), *g.guard(8.13,6.98,2.78),
        g.strip(18.15,18.78,5.83,6.19,1.10,"steel"),
    ]
    extension = [g.strip(4.9,7.5,6.0,8.1,1.50,"inset"),g.strip(4.8,7.6,5.83,6.18,1.64,"brass")]
    return body, extension, g.optic()
