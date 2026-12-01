SPEC = {
    "registered": True,
    "gui_scale": .83,
    "blank_mark": 0,
    "blank_recipe": (
        ["CP", "IC"],
        {"C": "#c:ingots/copper", "P": "minecraft:paper", "I": "#c:ingots/iron"},
        "#c:ingots/copper",
    ),
}


def build(g):
    body = [
        *g.rounded_strip(-4.6,3.6,10.1,11.02,1.12,"blued"),
        *g.rounded_strip(-4.7,-4.29,10.02,11.13,1.29,"steel"),
        g.strip(-4.35,-3.78,11.0,11.56,.4,"black"), g.strip(2.5,4.75,9.91,11.12,1.62,"steel"),
        g.strip(3.7,12.1,8.6,10.97,2.05,"blued"), g.strip(4.1,11.4,8.95,10.5,.12,"inset",6.94),
        g.strip(4.1,11.4,8.95,10.5,.12,"inset",9.06), g.strip(3.9,7.65,6.5,8.7,1.83,"blued"),
        g.strip(3.75,7.8,6.25,6.65,2.05,"steel"), g.strip(8.1,10.5,11.0,11.47,.58,"edge"),
        *g.ring(11.22,10.65,1.15), *g.guard(7.78,7.0,2.45),
        g.strip(10.0,12.25,7.65,8.75,1.7,"black"),
    ]
    pivot = [8,7.9,11.18]
    body.extend([
        g.tilted_strip(10.08,12.05,3.05,8.12,1.70,"umber",pivot,-22.5),
        g.tilted_strip(9.96,12.16,3.28,7.81,2.04,"grip",pivot,-22.5),
        g.tilted_strip(9.83,12.26,3.36,4.52,2.12,"grip",pivot,-22.5),
        g.tilted_strip(10.02,12.05,3.04,3.39,1.96,"umber",pivot,-22.5),
        g.tilted_strip(10.99,11.31,5.55,5.88,.12,"steel",pivot,-22.5,6.97),
        g.tilted_strip(10.99,11.31,5.55,5.88,.12,"steel",pivot,-22.5,9.03),
        *g.ring(12.82,2.54,.82)])
    extension = [g.strip(4.0,7.55,4.97,6.45,1.86,"inset"),g.strip(3.9,7.68,4.73,5.1,2.0,"brass")]
    return body, extension, g.optic()
