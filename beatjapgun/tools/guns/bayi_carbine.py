SPEC = {
    "registered": True,
    "gui_scale": .59,
    "blank_mark": 1,
    "blank_recipe": (
        ["WIW", " PC"],
        {"W": "#minecraft:planks", "I": "#c:ingots/iron", "P": "minecraft:paper", "C": "#c:ingots/copper"},
        "#c:ingots/iron",
    ),
}


def build(g):
    body = [
        *g.stock(10.2,19.1,5.65,9.05,"honey"),g.strip(-5.1,11.3,8.13,9.67,2.08,"walnut"),
        g.strip(-5.4,2.4,9.48,10.50,1.60,"honey"),*g.rounded_strip(-8.0,-4.85,9.55,10.39,.96,"blued"),
        g.strip(2.12,9.88,9.5,10.83,1.48,"steel"),g.strip(4.5,9.45,10.62,11.10,.88,"blued"),
        g.strip(-5.42,-4.9,8.19,10.68,2.08,"blued"),g.strip(-.65,.03,8.03,10.63,2.16,"blued"),
        g.strip(-7.3,-6.8,10.35,11.22,.53,"steel"),g.strip(.6,2.32,10.46,11,.70,"blued"),
        g.strip(-5.12,1.85,7.68,8.02,.60,"edge",7.30),g.strip(-5.55,-4.6,7.66,8.15,.84,"steel",7.34),
        g.strip(7.65,8.32,9.63,10.13,1.08,"steel",9.13),g.strip(7.72,8.47,9.05,9.72,.78,"blued",9.67),
        *g.guard(7.8,6.98,2.39),g.strip(16.4,17.2,6.12,6.5,1.1,"brass"),
    ]
    extension = [g.strip(4.9,7.5,6.0,8.1,1.50,"inset"),g.strip(4.8,7.6,5.83,6.18,1.64,"brass")]
    return body, extension, g.optic()
