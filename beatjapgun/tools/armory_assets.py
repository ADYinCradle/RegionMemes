"""Build BeatJapGun workshop assets. To add a gun:
1. Add tools/guns/<item_id>.py with a SPEC dict and build(g).
2. Set SPEC["gui_scale"] and return (body, extension, optic) from build(g).
   Use g.box(), g.strip(), and the other Geometry helpers to build the lists.
3. Optionally declare SPEC["tiles"] as {name: ("rrggbb", finish)}.
   The base atlas stays fixed. Extra tiles fill new 64x64 pages by name.
4. Keep registered=False (the default) until Java registers the gun.
   Set blank_recipe to (pattern, keys, trigger) if a registered gun needs one.
5. Run python -I beatjapgun/tools/armory_assets.py to regenerate all specs.
"""
import json
import random
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from runpy import run_path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1] / "src/main/resources"
ASSETS = ROOT / "assets/beatjapgun"
DATA = ROOT / "data/beatjapgun"
GUNS = Path(__file__).resolve().parent / "guns"
FACES = ("north", "south", "east", "west", "up", "down")
BASE_TILES = {
    "walnut": ("764c32", "wood"), "cherry": ("97593b", "wood"),
    "honey": ("ac794e", "wood"), "umber": ("563829", "wood"),
    "steel": ("646e72", "metal"), "blued": ("444e55", "metal"),
    "edge": ("8a9798", "metal"), "black": ("343a3c", "metal"),
    "brass": ("bc965e", "metal"), "grip": ("926544", "grooves"),
    "vent": ("535f65", "vents"), "inset": ("4d575e", "panel"),
    "enamel": ("426b66", "panel"), "paper": ("e0cda8", "paper"),
    "blue": ("3a6877", "paper"), "glass": ("75b4aa", "glass"),
}


def load_specs():
    specs = []
    for path in sorted(GUNS.glob("*.py")):
        if path.name.startswith("_"):
            continue
        module = run_path(str(path))
        specs.append(GunSpec(path.stem, build=module["build"], **module["SPEC"]))
    return specs


def material_tiles(specs):
    additions = {}
    for spec in specs:
        for name, tile in spec.tiles.items():
            if name in BASE_TILES:
                raise ValueError(f"{spec.name}: {name!r} is already a base material")
            if additions.setdefault(name, tile) != tile:
                raise ValueError(f"{spec.name}: conflicting definitions for material {name!r}")
    return {**BASE_TILES, **dict(sorted(additions.items()))}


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


def atlas_key(page):
    return "atlas" if page == 0 else f"atlas_{page+1}"


def atlas_name(key):
    return "armory_materials" + key.removeprefix("atlas")


def atlas(tiles):
    images = []
    base_rng = random.Random(71)
    for index, (name, (base, finish)) in enumerate(tiles.items()):
        page, i = divmod(index, 16)
        if i == 0:
            images.append(Image.new("RGB", (64, 64)))
        image = images[page]
        rng = base_rng if page == 0 else random.Random(name)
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
    outputs = [(f"item/{atlas_name(atlas_key(page))}", image)
               for page, image in enumerate(images)]
    outputs.append(("block/workshop_materials", images[0]))
    for name, image in outputs:
        path = ASSETS / f"textures/{name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        image.save(path)


class Geometry:
    def __init__(self, tiles):
        self.slots = {name: index for index, name in enumerate(tiles)}

    def box(self, start, end, tile, rotation=None):
        page, i = divmod(self.slots[tile], 16)
        u, v = 4*(i % 4), 4*(i // 4)
        face = {"uv": [u, v, u+4, v+4], "texture": "#" + atlas_key(page)}
        out = {"from": start, "to": end, "faces": {side: face for side in FACES}}
        if rotation: out["rotation"] = rotation
        return out

    def strip(self, front, back, bottom, top, width, tile, x=8):
        return self.box([x-width/2, bottom, front], [x+width/2, top, back], tile)

    def tilted_strip(self, front, back, bottom, top, width, tile, pivot, angle, x=8):
        part = self.strip(front, back, bottom, top, width, tile, x)
        part["rotation"] = {"origin": pivot, "axis": "x", "angle": angle}
        return part

    def rounded_strip(self, front, back, bottom, top, width, tile):
        bevel = (top-bottom) * .21
        return [self.strip(front, back, bottom+bevel, top-bevel, width, tile),
                self.strip(front, back, bottom, bottom+bevel, width*.73, tile),
                self.strip(front, back, top-bevel, top, width*.73, tile)]

    def ring(self, z, y, width=1.6):
        return [self.strip(z,z+.82,y,y+.22,width,"edge"), self.strip(z,z+.82,y+.93,y+1.15,width,"blued"),
                self.strip(z,z+.82,y+.20,y+.96,.26,"blued",8-width/2+.13),
                self.strip(z,z+.82,y+.20,y+.96,.26,"blued",8+width/2-.13)]

    def stock(self, start, end, bottom, top, wood):
        length = end-start
        # A tilted wrist blends into the raised comb. Narrow top and bottom faces soften the voxel edges.
        pivot = [8,top-.05,start]
        out = [self.tilted_strip(start-.7, start+length*.46, top-1.18, top+.51, 1.62, wood, pivot, 22.5)]
        for front, back, width, low, high in [
                (.24,.43,1.79,.43,.71),(.41,.58,2.06,.32,.87),(.56,.73,2.19,.2,.98),
                (.71,.87,2.28,.09,1),(.85,1,2.34,0,1)]:
            z0,z1 = start+front*length, start+back*length+.022
            y0,y1 = bottom+low*(top-bottom), bottom+high*(top-bottom)+.42
            out.extend([self.strip(z0,z1,y0+.18,y1-.18,width,wood),
                        self.strip(z0,z1,y0,y0+.18,width-.34,wood),
                        self.strip(z0,z1,y1-.18,y1,width-.32,wood)])
        out.extend(self.rounded_strip(end-.12,end+.11,bottom-.03,top+.43,2.33,"blued"))
        return out

    def guard(self, z, y, length):
        return [self.strip(z,z+.35,y,y+1.45,.55,"blued"),self.strip(z,z+length,y-.15,y+.18,.6,"blued"),
                self.strip(z+length-.3,z+length,y,y+1.45,.55,"blued")]

    def optic(self):
        return [self.strip(4.3,4.95,10.88,12.08,.61,"steel"), self.strip(7,7.6,10.88,12.08,.61,"steel"),
                self.strip(2.8,8.65,11.7,12.85,1.18,"black"), self.strip(2.62,3.45,11.51,13.07,1.52,"blued"),
                self.strip(2.56,2.65,11.69,12.91,1.22,"glass")]


@dataclass
class GunSpec:
    name: str
    gui_scale: float
    build: Callable[[Geometry], tuple[list, list, list]]
    registered: bool = False
    blank_mark: int = 4
    blank_recipe: tuple | None = None
    tiles: dict[str, tuple[str, str]] = field(default_factory=dict)


def transform(rotation, translation, scale):
    return {"rotation":rotation, "translation":translation, "scale":[scale]*3}


def write_body(spec, g):
    name = spec.name
    gui_scale = spec.gui_scale
    elements, extension, optic = spec.build(g)
    display = {
        "gui":transform([18,67,-6],[0,0,0],gui_scale),
        "fixed":transform([0,90,0],[0,0,0],gui_scale),
        "ground":transform([0,68,0],[0,2,0],.46),
        "firstperson_righthand":transform([1,8,0],[-1,1.1,0],.73),
        "firstperson_lefthand":transform([1,-8,0],[-1,1.1,0],.73),
        "thirdperson_righthand":transform([78,0,0],[0,1,1],.72),
        "thirdperson_lefthand":transform([78,0,0],[0,1,1],.72),
    }
    def layer(suffix, geometry):
        path = name+suffix
        textures = {"particle":"#atlas", "atlas":"beatjapgun:item/armory_materials"}
        extra_keys = {face["texture"][1:] for box in geometry for face in box["faces"].values()
                      if face["texture"].startswith("#atlas_")}
        for key in sorted(extra_keys):
            textures[key] = "beatjapgun:item/" + atlas_name(key)
        put(ASSETS/f"models/item/{path}.json", {"textures":textures,"display":display,"elements":geometry})
        return {"type":"minecraft:model","model":"beatjapgun:item/"+path}
    models = [layer("", elements)]
    def accessory(index, suffix, geometry):
        models.append({"type":"minecraft:condition","property":"minecraft:custom_model_data","index":index,
                       "on_true":layer(suffix,geometry),"on_false":{"type":"minecraft:empty"}})
    accessory(0,"_optic",optic)
    accessory(1,"_extension",extension)
    put(ASSETS/f"items/{name}.json", {"model":{"type":"minecraft:composite","models":models}})


def bench(g):
    pieces = [g.box([0,11.7,0],[16,13.7,16],"walnut"),g.box([.35,13.7,.35],[15.65,14,15.65],"honey"),
              g.box([1.6,3.1,1.5],[14.4,4.2,14.5],"umber"),g.box([8.7,4.3,2],[14.4,11.8,13.7],"enamel")]
    for x in (1,13):
        for z in (1,13):
            pieces += [g.box([x,0,z],[x+2,11.8,z+2],"walnut"),g.box([x-.15,0,z-.15],[x+2.15,1.4,z+2.15],"blued")]
    for y in (5,8.4):
        pieces += [g.box([9,y,1.7],[13.9,y+2.6,2.1],"enamel"),g.box([10.5,y+1.1,1.49],[12.4,y+1.46,1.71],"brass")]
    pieces += [g.box([2,14,2],[7.4,14.16,7.1],"blue"),g.box([3,14.16,3.1],[6.6,14.3,3.43],"paper"),
               g.box([3,14.16,4.5],[5.3,14.3,4.8],"paper"),g.box([9.0,14,10.3],[14.3,14.7,13.3],"blued"),
               g.box([9.5,14.6,10.5],[10.55,16,13.2],"enamel"),g.box([12.1,14.6,10.5],[13.4,16,13.2],"enamel")]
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


def fitting_models(g):
    photo = g.box([3, 2, 7], [13, 13, 8.6], "umber")
    photo["faces"]["south"] = {"uv": [0, 0, 16, 16], "texture": "#print"}
    portrait = [photo, g.box([2.7, 1.6, 6.9], [13.3, 2.25, 8.9], "walnut"),
                g.box([2.65, 2, 6.9], [3.15, 13, 8.9], "walnut"),
                g.box([12.85, 2, 6.9], [13.35, 13, 8.9], "walnut"),
                g.box([2.7, 12.8, 6.9], [13.3, 13.3, 8.9], "brass"),
                g.box([6.6, 13.2, 7.35], [7.25, 15.0, 8.1], "brass"),
                g.box([8.75, 13.2, 7.35], [9.4, 15.0, 8.1], "brass"),
                g.box([6.65, 14.7, 7.35], [9.35, 15.3, 8.1], "brass")]

    magazine = [g.box([6.4, 9.5, 6.3], [12.5, 14, 9.8], "blued"),
                g.box([5.5, 6.5, 6.35], [12, 9.6, 9.75], "blued"),
                g.box([4.3, 4.4, 6.4], [10.9, 6.6, 9.7], "blued"),
                g.box([3.4, 2.3, 6.45], [9.7, 4.5, 9.65], "blued"),
                g.box([6.25, 13.1, 6.1], [12.7, 14.25, 10], "steel"),
                g.box([3.0, 1.8, 6.2], [9.9, 2.7, 9.95], "edge")]
    for x in (7.3, 9.9):
        magazine.extend([g.box([x, 9.3, 6.15], [x+.65, 12.6, 9.92], "inset"),
                         g.box([x-.9, 6.8, 6.17], [x-.25, 9.3, 9.9], "inset"),
                         g.box([x-1.9, 4.8, 6.23], [x-1.25, 6.8, 9.84], "inset")])

    scope = [*g.rounded_strip(2.6, 13.4, 7.1, 9.6, 2.9, "blued"),
             *g.rounded_strip(.6, 3.9, 6.25, 10.55, 4.65, "steel"),
             *g.rounded_strip(12.25, 15.4, 6.6, 10.2, 4.15, "blued"),
             g.strip(.45, .67, 6.95, 9.85, 3.35, "glass"),
             g.strip(15.35, 15.6, 7.15, 9.65, 2.9, "glass"),
             g.strip(6.1, 6.9, 5.7, 9.8, 3.0, "steel"), g.strip(10.0, 10.8, 5.7, 9.8, 3.0, "steel"),
             g.strip(5.5, 11.3, 5.2, 5.9, 3.15, "black")]

    screw = [*g.rounded_strip(1.35, 11.5, 6.5, 9.3, 3.0, "steel"),
             *g.rounded_strip(11.1, 14.2, 4.7, 11.15, 6.3, "brass"),
             g.strip(14.15, 14.32, 7.45, 8.25, 4.55, "umber")]
    for z in (2.1, 4.35, 6.6, 8.85):
        screw.extend(g.rounded_strip(z, z+.9, 5.95, 9.8, 3.95, "edge"))

    buckle = [g.box([4.6, 1.7, 7.1], [10.7, 6.5, 8.6], "grip"),
              g.box([3.2, 5.3, 6.5], [11.9, 6.75, 9.0], "blued"),
              g.box([3.1, 6.6, 6.55], [4.5, 12.6, 8.95], "steel"),
              g.box([10.5, 6.6, 6.55], [11.9, 12.6, 8.95], "steel"),
              g.box([3.1, 12, 6.55], [11.9, 13.35, 8.95], "edge"),
              g.box([4.6, 7.6, 8.9], [12.4, 9.1, 10.15], "brass",
                  {"origin": [5.5, 8.35, 9], "axis": "z", "angle": 22.5}),
              g.box([4.55, 7.5, 9.8], [6.45, 9.2, 10.6], "steel")]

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


def sprite(name, blank_mark=None):
    image = Image.new("RGBA", (16,16))
    d = ImageDraw.Draw(image)
    if blank_mark is not None:
        d.polygon([(1,4),(3,2),(14,2),(14,12),(12,14),(1,14)],"#384849")
        d.rectangle((2,4,12,12),fill="#69949a",outline="#a8c3bb")
        d.line([(4,8),(11,6)], fill="#f4e5bd",width=2)
        d.line([(9,7),(10,10) if blank_mark == 0 else (12,8)],fill="#f4e5bd",width=2)
        d.line((3,11,5+blank_mark,11),fill="#e8ba6c")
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
    iron, copper = ("#c:ingots/"+m for m in ("iron","copper"))
    paper, planks = "minecraft:paper", "#minecraft:planks"
    recipe("workshop",["ICI","WTW","W W"],{"C":copper,"I":iron,"W":planks,"T":"minecraft:crafting_table"},iron)
    recipe("arcade_round",["NR"],{"N":"minecraft:iron_nugget","R":"minecraft:redstone"},"minecraft:iron_nugget",12)
    recipe("extended_magazine",["CI"," L"],{"C":copper,"I":iron,"L":"minecraft:leather"},copper)
    recipe("scope",["GC"," A"],{"G":"minecraft:glass_pane","C":copper,"A":"minecraft:amethyst_shard"},"minecraft:glass_pane")
    recipe("buddy_portrait",["PY","GL"],{"P":paper,"Y":"minecraft:yellow_dye","G":"minecraft:green_dye","L":"minecraft:leather"},paper)
    recipe("calibration_screw",[" N","C "],{"N":"minecraft:iron_nugget","C":copper},copper)
    recipe("quick_release",["SN"," C"],{"S":"minecraft:string","N":"minecraft:iron_nugget","C":copper},"minecraft:string")


def main():
    specs = load_specs()
    tiles = material_tiles(specs)
    g = Geometry(tiles)
    atlas(tiles)
    for spec in specs:
        write_body(spec, g)
        blank = spec.name + "_blank"
        sprite(blank, spec.blank_mark)
        if spec.registered and spec.blank_recipe is not None:
            recipe(blank, *spec.blank_recipe)
    portrait_print()
    for name, (elements, angle, size) in fitting_models(g).items():
        write_fitting(name, elements, angle, size)
    sprite("arcade_round")
    bench(g)
    recipes()


if __name__ == "__main__":
    main()
