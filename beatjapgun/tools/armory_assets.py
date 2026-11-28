"""Build the workshop's Minecraft cuboid models, pixel textures and recipes."""
import json
import random
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1] / "src/main/resources"
ASSETS = ROOT / "assets/beatjapgun"
DATA = ROOT / "data/beatjapgun"
FACES = ("north", "south", "east", "west", "up", "down")
TILES = {
    "walnut": ("764c32", "wood"), "cherry": ("97593b", "wood"),
    "honey": ("ac794e", "wood"), "umber": ("563829", "wood"),
    "steel": ("646e72", "metal"), "blued": ("444e55", "metal"),
    "edge": ("8a9798", "metal"), "black": ("343a3c", "metal"),
    "brass": ("bc965e", "metal"), "grip": ("926544", "grooves"),
    "vent": ("535f65", "vents"), "inset": ("4d575e", "panel"),
    "enamel": ("426b66", "panel"), "paper": ("e0cda8", "paper"),
    "blue": ("3a6877", "paper"), "glass": ("75b4aa", "glass"),
}
BODIES = ("c96", "bayi_carbine", "type_38", "type_100")


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        if "elements" in data:
            # Keep each generated cuboid together for easier geometry review.
            head = json.dumps({k: v for k, v in data.items() if k != "elements"}, indent=2)
            f.write(head[:-2] + ',\n  "elements": [\n    ' +
                    ',\n    '.join(json.dumps(box, separators=(',', ':')) for box in data["elements"]) + '\n  ]\n}\n')
        else:
            f.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def shade(rgb, amount):
    return tuple(max(0, min(255, v + amount)) for v in rgb)


def atlas():
    image = Image.new("RGB", (64, 64))
    rng = random.Random(71)
    for i, (base, finish) in enumerate(TILES.values()):
        x, y = i % 4 * 16, i // 4 * 16
        rgb = tuple(bytes.fromhex(base))
        for v in range(16):
            grain = rng.randrange(-16, 19) if finish in ("wood", "grooves") else 0
            for u in range(16):
                n = grain + rng.randrange(-5, 7)
                if v in (0, 1): n += 11
                if v == 15: n -= 12
                if finish == "grooves" and v % 4 == 2: n -= 27
                if finish == "vents" and 2 <= v % 7 <= 4 and 2 <= u % 8 <= 5: n -= 49
                if finish == "panel" and (u in (1, 14) or v in (1, 14)): n -= 15
                if finish == "glass" and 7 <= u + v <= 12: n += 36
                image.putpixel((x+u, y+v), shade(rgb, n))
    for section, name in (("item", "armory_materials"), ("block", "workshop_materials")):
        path = ASSETS / f"textures/{section}/{name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        image.save(path)


def box(start, end, tile, rotation=None):
    i = list(TILES).index(tile)
    u, v = 4*(i % 4), 4*(i // 4)
    face = {"uv": [u, v, u+4, v+4], "texture": "#atlas"}
    out = {"from": start, "to": end, "faces": {side: face for side in FACES}}
    if rotation: out["rotation"] = rotation
    return out


def strip(front, back, bottom, top, width, tile, x=8):
    return box([x-width/2, bottom, front], [x+width/2, top, back], tile)


def tilted_strip(front, back, bottom, top, width, tile, pivot, angle, x=8):
    part = strip(front, back, bottom, top, width, tile, x)
    part["rotation"] = {"origin": pivot, "axis": "x", "angle": angle}
    return part


def rounded_strip(front, back, bottom, top, width, tile):
    bevel = (top-bottom) * .21
    return [strip(front, back, bottom+bevel, top-bevel, width, tile),
            strip(front, back, bottom, bottom+bevel, width*.73, tile),
            strip(front, back, top-bevel, top, width*.73, tile)]


def ring(z, y, width=1.6):
    return [strip(z,z+.82,y,y+.22,width,"edge"), strip(z,z+.82,y+.93,y+1.15,width,"blued"),
            strip(z,z+.82,y+.20,y+.96,.26,"blued",8-width/2+.13),
            strip(z,z+.82,y+.20,y+.96,.26,"blued",8+width/2-.13)]


def stock(start, end, bottom, top, wood):
    length = end-start
    # A tilted wrist blends into the raised comb. Narrow top and bottom faces soften the voxel edges.
    pivot = [8,top-.05,start]
    out = [tilted_strip(start-.7, start+length*.46, top-1.18, top+.51, 1.62, wood, pivot, 22.5)]
    for front, back, width, low, high in [
            (.24,.43,1.79,.43,.71),(.41,.58,2.06,.32,.87),(.56,.73,2.19,.2,.98),
            (.71,.87,2.28,.09,1),(.85,1,2.34,0,1)]:
        z0,z1 = start+front*length, start+back*length+.022
        y0,y1 = bottom+low*(top-bottom), bottom+high*(top-bottom)+.42
        out.extend([strip(z0,z1,y0+.18,y1-.18,width,wood),
                    strip(z0,z1,y0,y0+.18,width-.34,wood),
                    strip(z0,z1,y1-.18,y1,width-.32,wood)])
    out.extend(rounded_strip(end-.12,end+.11,bottom-.03,top+.43,2.33,"blued"))
    return out


def guard(z, y, length):
    return [strip(z,z+.35,y,y+1.45,.55,"blued"),strip(z,z+length,y-.15,y+.18,.6,"blued"),
            strip(z+length-.3,z+length,y,y+1.45,.55,"blued")]


def build_models():
    c96 = [
        *rounded_strip(-4.6,3.6,10.1,11.02,1.12,"blued"),
        *rounded_strip(-4.7,-4.29,10.02,11.13,1.29,"steel"),
        strip(-4.35,-3.78,11.0,11.56,.4,"black"), strip(2.5,4.75,9.91,11.12,1.62,"steel"),
        strip(3.7,12.1,8.6,10.97,2.05,"blued"), strip(4.1,11.4,8.95,10.5,.12,"inset",6.94),
        strip(4.1,11.4,8.95,10.5,.12,"inset",9.06), strip(3.9,7.65,6.5,8.7,1.83,"blued"),
        strip(3.75,7.8,6.25,6.65,2.05,"steel"), strip(8.1,10.5,11.0,11.47,.58,"edge"),
        *ring(11.22,10.65,1.15), *guard(7.78,7.0,2.45),
        strip(10.0,12.25,7.65,8.75,1.7,"black"),
    ]
    pivot = [8,7.9,11.18]
    c96.extend([
        tilted_strip(10.08,12.05,3.05,8.12,1.70,"umber",pivot,-22.5),
        tilted_strip(9.96,12.16,3.28,7.81,2.04,"grip",pivot,-22.5),
        tilted_strip(9.83,12.26,3.36,4.52,2.12,"grip",pivot,-22.5),
        tilted_strip(10.02,12.05,3.04,3.39,1.96,"umber",pivot,-22.5),
        tilted_strip(10.99,11.31,5.55,5.88,.12,"steel",pivot,-22.5,6.97),
        tilted_strip(10.99,11.31,5.55,5.88,.12,"steel",pivot,-22.5,9.03),
        *ring(12.82,2.54,.82)])
    bayi = [
        *stock(10.2,19.1,5.65,9.05,"honey"),strip(-5.1,11.3,8.13,9.67,2.08,"walnut"),
        strip(-5.4,2.4,9.48,10.50,1.60,"honey"),*rounded_strip(-8.0,-4.85,9.55,10.39,.96,"blued"),
        strip(2.12,9.88,9.5,10.83,1.48,"steel"),strip(4.5,9.45,10.62,11.10,.88,"blued"),
        strip(-5.42,-4.9,8.19,10.68,2.08,"blued"),strip(-.65,.03,8.03,10.63,2.16,"blued"),
        strip(-7.3,-6.8,10.35,11.22,.53,"steel"),strip(.6,2.32,10.46,11,.70,"blued"),
        strip(-5.12,1.85,7.68,8.02,.60,"edge",7.30),strip(-5.55,-4.6,7.66,8.15,.84,"steel",7.34),
        strip(7.65,8.32,9.63,10.13,1.08,"steel",9.13),strip(7.72,8.47,9.05,9.72,.78,"blued",9.67),
        *guard(7.8,6.98,2.39),strip(16.4,17.2,6.12,6.5,1.1,"brass"),
    ]
    type38 = [
        *stock(11.75,22.7,5.25,9.24,"cherry"),strip(-9.3,13.0,8.23,9.79,1.92,"cherry"),
        strip(-7.9,.48,9.72,10.53,1.54,"walnut"),*rounded_strip(-12.6,-7.8,9.68,10.4,.82,"blued"),
        strip(-9.45,-8.75,8.2,10.65,2.07,"blued"),strip(-3.78,-3.1,8.13,10.65,2.02,"blued"),
        strip(.28,8.93,9.66,10.7,1.42,"blued"),strip(5.04,10.06,10.15,11.09,1.5,"steel"),
        strip(1.0,3.13,10.6,11.08,.64,"black"),strip(-11.72,-11.28,10.35,11.07,.48,"steel"),
        strip(8.48,9.1,10.08,10.6,1.05,"edge",9.07),strip(8.61,9.29,9.61,10.31,.81,"blued",9.6),
        strip(4.82,7.55,7.6,8.25,1.44,"inset"), *guard(8.13,6.98,2.78),
        strip(18.15,18.78,5.83,6.19,1.10,"steel"),
    ]
    type100 = [
        *stock(11.1,19.0,5.37,8.9,"walnut"),strip(-.5,12.0,7.9,9.5,2.20,"honey"),
        *rounded_strip(-7.4,-.05,9.06,10.93,1.94,"vent"),*rounded_strip(-7.85,-7.31,9.24,10.72,1.68,"blued"),
        strip(-.30,10.79,9.18,11.39,2.1,"blued"),strip(2.05,8.7,9.41,11.18,2.19,"inset"),
        strip(8.68,10.5,9.23,11.45,2.25,"steel"),strip(-6.50,-6.01,10.90,11.47,.69,"blued"),
        *ring(7.77,11.16,1.07), *guard(7.55,6.77,2.78),
        box([5.4,9.22,-.72],[7.06,10.86,2.15],"steel"),
        box([2.2,9.28,-.51],[5.5,10.63,1.96],"blued"),
        box([-.68,9.23,-.18],[2.25,10.6,2.07],"inset"),
        box([-3.42,9.18,.38],[-.63,10.56,2.61],"blued"),
        box([-4.82,9.13,.99],[-3.34,10.54,3.00],"steel"),
    ]
    return dict(zip(BODIES, (c96, bayi, type38, type100)))


def transform(rotation, translation, scale):
    return {"rotation":rotation, "translation":translation, "scale":[scale]*3}


def write_body(name, elements):
    gui_scale = {"c96":.83, "bayi_carbine":.59, "type_38":.48, "type_100":.59}[name]
    display = {
        "gui":transform([18,67,-6],[0,0,0],gui_scale),
        "fixed":transform([0,90,0],[0,0,0],gui_scale),
        "ground":transform([0,68,0],[0,2,0],.46),
        "firstperson_righthand":transform([1,8,0],[-1,1.1,0],.73),
        "firstperson_lefthand":transform([1,-8,0],[-1,1.1,0],.73),
        "thirdperson_righthand":transform([78,0,0],[0,1,1],.72),
        "thirdperson_lefthand":transform([78,0,0],[0,1,1],.72),
    }
    textures = {"particle":"#atlas", "atlas":"beatjapgun:item/armory_materials"}
    def layer(suffix, geometry):
        path = name+suffix
        put(ASSETS/f"models/item/{path}.json", {"textures":textures,"display":display,"elements":geometry})
        return {"type":"minecraft:model","model":"beatjapgun:item/"+path}
    models = [layer("", elements)]
    def accessory(index, suffix, geometry):
        models.append({"type":"minecraft:condition","property":"minecraft:custom_model_data","index":index,
                       "on_true":layer(suffix,geometry),"on_false":{"type":"minecraft:empty"}})
    accessory(0,"_optic",[strip(4.3,4.95,10.88,12.08,.61,"steel"),strip(7,7.6,10.88,12.08,.61,"steel"),
                              strip(2.8,8.65,11.7,12.85,1.18,"black"),strip(2.62,3.45,11.51,13.07,1.52,"blued"),
                              strip(2.56,2.65,11.69,12.91,1.22,"glass")])
    if name == "c96":
        accessory(1,"_extension",[strip(4.0,7.55,4.97,6.45,1.86,"inset"),strip(3.9,7.68,4.73,5.1,2.0,"brass")])
    if name == "type_100":
        accessory(1,"_extension",[box([-6.98,9.04,1.61],[-4.7,10.49,3.54],"blued"),
                                  box([-7.42,8.98,1.8],[-6.85,10.55,3.65],"brass")])
    if name in ("type_38", "bayi_carbine"):
        accessory(1,"_extension",[strip(4.9,7.5,6.0,8.1,1.50,"inset"),strip(4.8,7.6,5.83,6.18,1.64,"brass")])
    put(ASSETS/f"items/{name}.json", {"model":{"type":"minecraft:composite","models":models}})


def bench():
    pieces = [box([0,11.7,0],[16,13.7,16],"walnut"),box([.35,13.7,.35],[15.65,14,15.65],"honey"),
              box([1.6,3.1,1.5],[14.4,4.2,14.5],"umber"),box([8.7,4.3,2],[14.4,11.8,13.7],"enamel")]
    for x in (1,13):
        for z in (1,13):
            pieces += [box([x,0,z],[x+2,11.8,z+2],"walnut"),box([x-.15,0,z-.15],[x+2.15,1.4,z+2.15],"blued")]
    for y in (5,8.4):
        pieces += [box([9,y,1.7],[13.9,y+2.6,2.1],"enamel"),box([10.5,y+1.1,1.49],[12.4,y+1.46,1.71],"brass")]
    pieces += [box([2,14,2],[7.4,14.16,7.1],"blue"),box([3,14.16,3.1],[6.6,14.3,3.43],"paper"),
               box([3,14.16,4.5],[5.3,14.3,4.8],"paper"),box([9.0,14,10.3],[14.3,14.7,13.3],"blued"),
               box([9.5,14.6,10.5],[10.55,16,13.2],"enamel"),box([12.1,14.6,10.5],[13.4,16,13.2],"enamel")]
    put(ASSETS/"models/block/workshop.json",{"parent":"minecraft:block/block",
        "textures":{"particle":"#atlas","atlas":"beatjapgun:block/workshop_materials"},"elements":pieces})
    put(ASSETS/"items/workshop.json",{"model":{"type":"minecraft:model","model":"beatjapgun:block/workshop"}})
    put(ASSETS/"blockstates/workshop.json",{"variants":{"":{"model":"beatjapgun:block/workshop"}}})
    put(DATA/"loot_table/blocks/workshop.json",{"type":"minecraft:block","pools":[{"rolls":1,"entries":[
        {"type":"minecraft:item","name":"beatjapgun:workshop"}],"conditions":[{"condition":"minecraft:survives_explosion"}]}]})
    put(ROOT/"data/minecraft/tags/block/mineable/axe.json",{"replace":False,"values":["beatjapgun:workshop"]})


def portrait_print():
    # A faded paper print on the face of the little wood-backed frame.
    rows = (
        "pppppppppppppppt",
        "pttttppppppttttp",
        "pttttggggggttttp",
        "pttgggghgggggttp",
        "ptgghggkggghggtp",
        "pttkkkkkkkkkkttp",
        "pttthssssshttttp",
        "ptthskssskshtttp",
        "ptthssstssshtttp",
        "pttthssksshttttp",
        "ptttthssshtttttp",
        "pttggghshgggtttp",
        "ptgggkhthkgggttp",
        "ptgggghkhgggggtp",
        "pttttttttttttttp",
        "tppppppppppppppt",
    )
    colors = {"p": "#e5d7bb", "t": "#cbb99b", "g": "#777566", "h": "#695545",
              "k": "#453c35", "s": "#d7b996"}
    image = Image.new("RGB", (16, 16))
    image.putdata([tuple(bytes.fromhex(colors[c][1:])) for row in rows for c in row])
    image.save(ASSETS / "textures/item/buddy_portrait.png")


def fitting_models():
    photo = box([3, 2, 7], [13, 13, 8.6], "umber")
    photo["faces"]["south"] = {"uv": [0, 0, 16, 16], "texture": "#print"}
    portrait = [photo, box([2.7, 1.6, 6.9], [13.3, 2.25, 8.9], "walnut"),
                box([2.65, 2, 6.9], [3.15, 13, 8.9], "walnut"),
                box([12.85, 2, 6.9], [13.35, 13, 8.9], "walnut"),
                box([2.7, 12.8, 6.9], [13.3, 13.3, 8.9], "brass"),
                box([6.6, 13.2, 7.35], [7.25, 15.0, 8.1], "brass"),
                box([8.75, 13.2, 7.35], [9.4, 15.0, 8.1], "brass"),
                box([6.65, 14.7, 7.35], [9.35, 15.3, 8.1], "brass")]

    magazine = [box([6.4, 9.5, 6.3], [12.5, 14, 9.8], "blued"),
                box([5.5, 6.5, 6.35], [12, 9.6, 9.75], "blued"),
                box([4.3, 4.4, 6.4], [10.9, 6.6, 9.7], "blued"),
                box([3.4, 2.3, 6.45], [9.7, 4.5, 9.65], "blued"),
                box([6.25, 13.1, 6.1], [12.7, 14.25, 10], "steel"),
                box([3.0, 1.8, 6.2], [9.9, 2.7, 9.95], "edge")]
    for x in (7.3, 9.9):
        magazine.extend([box([x, 9.3, 6.15], [x+.65, 12.6, 9.92], "inset"),
                         box([x-.9, 6.8, 6.17], [x-.25, 9.3, 9.9], "inset"),
                         box([x-1.9, 4.8, 6.23], [x-1.25, 6.8, 9.84], "inset")])

    scope = [*rounded_strip(2.6, 13.4, 7.1, 9.6, 2.9, "blued"),
             *rounded_strip(.6, 3.9, 6.25, 10.55, 4.65, "steel"),
             *rounded_strip(12.25, 15.4, 6.6, 10.2, 4.15, "blued"),
             strip(.45, .67, 6.95, 9.85, 3.35, "glass"),
             strip(15.35, 15.6, 7.15, 9.65, 2.9, "glass"),
             strip(6.1, 6.9, 5.7, 9.8, 3.0, "steel"), strip(10.0, 10.8, 5.7, 9.8, 3.0, "steel"),
             strip(5.5, 11.3, 5.2, 5.9, 3.15, "black")]

    screw = [*rounded_strip(1.35, 11.5, 6.5, 9.3, 3.0, "steel"),
             *rounded_strip(11.1, 14.2, 4.7, 11.15, 6.3, "brass"),
             strip(14.15, 14.32, 7.45, 8.25, 4.55, "umber")]
    for z in (2.1, 4.35, 6.6, 8.85):
        screw.extend(rounded_strip(z, z+.9, 5.95, 9.8, 3.95, "edge"))

    buckle = [box([4.6, 1.7, 7.1], [10.7, 6.5, 8.6], "grip"),
              box([3.2, 5.3, 6.5], [11.9, 6.75, 9.0], "blued"),
              box([3.1, 6.6, 6.55], [4.5, 12.6, 8.95], "steel"),
              box([10.5, 6.6, 6.55], [11.9, 12.6, 8.95], "steel"),
              box([3.1, 12, 6.55], [11.9, 13.35, 8.95], "edge"),
              box([4.6, 7.6, 8.9], [12.4, 9.1, 10.15], "brass",
                  {"origin": [5.5, 8.35, 9], "axis": "z", "angle": 22.5}),
              box([4.55, 7.5, 9.8], [6.45, 9.2, 10.6], "steel")]

    # The same atlas and side lighting as the guns. Frame the small objects for a 16 px inventory cell.
    return {
        "buddy_portrait": (portrait, [-18, 15, -7], 1.02),
        "extended_magazine": (magazine, [-16, 23, -8], 1.02),
        "scope": (scope, [15, 59, -18], 1.0),
        "calibration_screw": (screw, [19, 49, -27], 1.1),
        "quick_release": (buckle, [-12, -22, -13], 1.06),
    }


def write_fitting(name, elements, angle, size):
    textures = {"particle": "#atlas", "atlas": "beatjapgun:item/armory_materials"}
    if name == "buddy_portrait":
        textures["print"] = "beatjapgun:item/buddy_portrait"
    display = {
        "gui": transform(angle, [0, 0, 0], size),
        "fixed": transform([0, 0, 0], [0, 0, 0], .82),
        "ground": transform(angle, [0, 2, 0], .5),
        "firstperson_righthand": transform([0, 18, -8], [1.3, .8, 0], .64),
        "firstperson_lefthand": transform([0, -18, 8], [1.3, .8, 0], .64),
        "thirdperson_righthand": transform([60, 0, 0], [0, 1, 1], .46),
        "thirdperson_lefthand": transform([60, 0, 0], [0, 1, 1], .46),
    }
    put(ASSETS/f"models/item/{name}.json", {"textures": textures, "display": display, "elements": elements})
    put(ASSETS/f"items/{name}.json", {"model": {"type": "minecraft:model", "model": "beatjapgun:item/"+name}})


def sprite(name):
    image = Image.new("RGBA", (16,16))
    d = ImageDraw.Draw(image)
    if name.endswith("_blank"):
        d.polygon([(1,4),(3,2),(14,2),(14,12),(12,14),(1,14)],"#384849")
        d.rectangle((2,4,12,12),fill="#69949a",outline="#a8c3bb")
        i = BODIES.index(name[:-6])
        d.line([(4,8),(11,6)], fill="#f4e5bd",width=2)
        d.line([(9,7),(10 if i==0 else 12,10 if i==0 else 8)],fill="#f4e5bd",width=2)
        d.line((3,11,5+i,11),fill="#e8ba6c")
        d.point((11,4),fill="#eee2c3")
    else:
        for x,y in ((2,6),(6,2),(8,7)):
            d.polygon([(x,y+2),(x+2,y),(x+4,y+1),(x+4,y+6),(x+2,y+8),(x,y+7)],fill="#564635")
            d.rectangle((x+1,y+2,x+3,y+5),fill="#c1945a")
            d.line((x+1,y+2,x+1,y+5),fill="#f5d68f")
    image.save(ASSETS/f"textures/item/{name}.png")
    put(ASSETS/f"models/item/{name}.json",{"parent":"minecraft:item/generated","textures":{"layer0":"beatjapgun:item/"+name}})
    put(ASSETS/f"items/{name}.json",{"model":{"type":"minecraft:model","model":"beatjapgun:item/"+name}})


def recipe(name, pattern, keys, trigger, count=1):
    put(DATA/f"recipe/{name}.json",{"type":"minecraft:crafting_shaped","category":"equipment","pattern":pattern,
        "key":keys,"result":{"id":"beatjapgun:"+name,"count":count}})
    put(DATA/f"advancement/recipes/{name}.json",{"parent":"minecraft:recipes/root",
        "criteria":{"has_material":{"trigger":"minecraft:inventory_changed","conditions":{"items":[{"items":trigger}]}}},
        "rewards":{"recipes":["beatjapgun:"+name]}})


def recipes():
    iron, copper, gold = ("#c:ingots/"+m for m in ("iron","copper","gold"))
    paper, planks = "minecraft:paper", "#minecraft:planks"
    # Four independent placeholder patterns, replaceable by data packs.
    recipe("c96_blank",["CP","IC"],{"C":copper,"P":paper,"I":iron},copper)
    recipe("bayi_carbine_blank",["WIW"," PC"],{"W":planks,"I":iron,"P":paper,"C":copper},iron)
    recipe("type_38_blank",["IWI"," P "," W "],{"I":iron,"W":planks,"P":paper},iron)
    recipe("type_100_blank",[" CP","IGI"," C "],{"I":iron,"C":copper,"G":gold,"P":paper},gold)
    recipe("workshop",["ICI","WTW","W W"],{"C":copper,"I":iron,"W":planks,"T":"minecraft:crafting_table"},iron)
    recipe("arcade_round",["NR"],{"N":"minecraft:iron_nugget","R":"minecraft:redstone"},"minecraft:iron_nugget",12)
    recipe("extended_magazine",["CI"," L"],{"C":copper,"I":iron,"L":"minecraft:leather"},copper)
    recipe("scope",["GC"," A"],{"G":"minecraft:glass_pane","C":copper,"A":"minecraft:amethyst_shard"},"minecraft:glass_pane")
    recipe("buddy_portrait",["PY","GL"],{"P":paper,"Y":"minecraft:yellow_dye","G":"minecraft:green_dye","L":"minecraft:leather"},paper)
    recipe("calibration_screw",[" N","C "],{"N":"minecraft:iron_nugget","C":copper},copper)
    recipe("quick_release",["SN"," C"],{"S":"minecraft:string","N":"minecraft:iron_nugget","C":copper},"minecraft:string")


if __name__ == "__main__":
    atlas()
    for body, geometry in build_models().items():
        write_body(body, geometry)
        sprite(body+"_blank")
    portrait_print()
    for name, (elements, angle, size) in fitting_models().items():
        write_fitting(name, elements, angle, size)
    sprite("arcade_round")
    bench()
    recipes()
