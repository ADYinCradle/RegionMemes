import { readFileSync, readdirSync, writeFileSync } from "node:fs";

const root = new URL("../", import.meta.url);
const read = (path) => readFileSync(new URL(path, root), "utf8");
const json = (path) => JSON.parse(read(path));
const resources = "region-meme/common/src/main/resources";
const assets = resources + "/assets/regional_memes";
const data = resources + "/data/regional_memes";
const lang = json(assets + "/lang/zh_cn.json");
const label = (id) => lang["item.regional_memes." + id] ?? lang["block.regional_memes." + id];
const itemIds = readdirSync(new URL(assets + "/items/", root)).filter(f => f.endsWith(".json"))
    .map(f => f.slice(0, -5)).sort();
const regionDir = data + "/tags/item/regions/";
const kitchenDir = data + "/tags/item/kitchen/";
const additions = new Map(readdirSync(new URL(kitchenDir, root)).map(file =>
    [file, json(kitchenDir + file).values]));
const regionFiles = new Set(readdirSync(new URL(regionDir, root)));
const regionNames = new Set([...regionFiles, ...additions.keys()]);
const categories = new Map([...regionNames].sort().map(file => {
    const region = file.slice(0, -5);
    const name = lang["itemGroup.regional_memes." + region] ?? lang["itemGroup.regional_memes.cuisine." + region];
    if (!name) throw new Error("分类缺少中文名称 " + file);
    const original = regionFiles.has(file) ? json(regionDir + file).values : [];
    return [name, [...new Set([...original, ...(additions.get(file) ?? [])])]];
}));
const regions = new Map(categories);
const generalTabs = data + "/tags/item/creative_tabs/";
categories.set(lang["itemGroup.regional_memes.kitchenware"], json(generalTabs + "kitchenware.json").values);
categories.set("原材料", json(generalTabs + "ingredients.json").values);
const functional = json(generalTabs + "functional_blocks.json").values.flatMap(id =>
    id.startsWith("#regional_memes:") ? json(data + "/tags/item/" + id.slice("#regional_memes:".length) + ".json").values : [id]);
categories.set("功能方块", functional);
const dishes = json(generalTabs + "regional_dishes.json").values;
for (const dish of dishes) {
    if ([...regions.values()].filter(ids => ids.includes(dish)).length !== 1) {
        throw new Error("地方菜应当有一个地区分类 " + dish);
    }
}
categories.set("食物与饮品", dishes);
const regionRows = ["| 物品 | 关联地区 | 获取命令 |", "| --- | --- | --- |"];
const kitchenItems = new Set([...additions.values()].flat().concat("regional_memes:soybean_paste"));
const row = (id, tabs) =>
    `| [${label(id)}](${assets}/items/${id}.json) | ${tabs.join("、")} | \`/give @s regional_memes:${id}\` |`;

const lines = ["# RegionMeme 内容清单", "", "| 物品 | 创造物品栏分类 | 获取命令 |", "| --- | --- | --- |"];
for (const id of itemIds) {
    if (!label(id)) throw new Error("物品缺少中文名称 " + id);
    const tabs = [...categories].filter(([, ids]) => ids.includes("regional_memes:" + id)).map(([name]) => name);
    if (!tabs.length) throw new Error("未归类的物品 " + id);
    const local = tabs.filter(tab => regions.has(tab));
    // The shared rack is used by both the Hunan and Northeast recipes.
    if (id === "drying_rack") local.push("湖南", "东北");
    if (kitchenItems.has("regional_memes:" + id) || tabs.some(tab => !regions.has(tab))) {
        lines.push(row(id, tabs));
    }
    if (local.length && !kitchenItems.has("regional_memes:" + id)) regionRows.push(row(id, local));
}
lines.splice(2, 0, ...regionRows, "", "## 厨房与地方风味", "");
const rackRecipe = data + "/recipe/drying_rack.json";
const { pattern, key } = json(rackRecipe);
const materials = { "minecraft:stick": "木棍", "minecraft:string": "线", "#minecraft:planks": "任意木板" };
const grid = pattern.map(row => "| " + [...row].map(c => c === " " ? "空" : materials[key[c]]).join(" | ") + " |");
lines.push("", "## 熏干架", "", "在工作台按下图摆放，可合成 1 个熏干架。", "",
    "| 左 | 中 | 右 |", "| --- | --- | --- |", ...grid, "",
    `[工作台配方](${rackRecipe})`, "",
    "生鳕鱼上架风干。盐腌猪肉需要下方的营火烟，豆麦坯和酱块可在架上熟成。加工途中拆架会掉回投入的食材。", "");
const actions = {
    mix: "调味钵 · 调汁", grind: "调味钵 · 研磨", dip: "案板 · 装盘", wrap: "案板 · 包馅",
    knead: "案板 · 和面", roll: "案板 · 擀皮", shape: "案板 · 捣制", dry: "熏干架 · 晾制",
    smoke: "熏干架 · 烟熏", fry: "炒锅 · 油炸", boil: "汤锅 · 水煮", braise: "汤锅 · 酱焖",
    press: "手动压榨机", wash: "沥水篮 · 清洗", soak: "沥水篮 · 浸泡", cure: "酿造桶 · 盐腌",
    ferment: "酿造桶 · 发酵", acetify: "酿造桶 · 透气醋化",
};
const vanilla = {
    wheat: "小麦", cod: "生鳕鱼", porkchop: "生猪排", water_bucket: "水桶", glass_bottle: "玻璃瓶",
    pumpkin_seeds: "南瓜种子", glow_berries: "发光浆果", honey_bottle: "蜂蜜瓶",
    beetroot: "甜菜根", beef: "生牛肉", ice: "冰", bamboo: "竹子", egg: "鸡蛋", hanging_roots: "垂根",
};
function ingredient(id) {
    if (Array.isArray(id)) return id.map(ingredient).join("、") + "任选";
    const [ns, key] = id.split(":");
    if (ns === "#regional_memes") {
        const members = json(data + "/tags/item/" + key + ".json").values;
        return ingredient(members.map(v => typeof v === "string" ? v : v.id));
    }
    if (ns === "regional_memes") return label(key) ?? id;
    return ns === "minecraft" ? vanilla[key] ?? id : id;
}
lines.push("## 厨房工艺", "", "| 厨具与工艺 | 主料 | 辅料 | 成品 | 游戏用时 |", "| --- | --- | --- | --- | --- |");
for (const dir of ["kitchen", "guangdong", "barrel_brewing"]) {
    const folder = data + "/recipe/" + dir + "/";
    for (const file of readdirSync(new URL(folder, root)).sort()) {
        const recipe = json(folder + file);
        if (recipe.type !== "regional_memes:cooking") continue;
        const extra = recipe.seasoning ? ingredient(recipe.seasoning) : recipe.technique === "wrap" ? "任意可食用馅料" : "—";
        lines.push(`| ${actions[recipe.technique]} | ${ingredient(recipe.ingredient)} × ${recipe.ingredient_count ?? 1} | ${extra} | [${ingredient(recipe.result.id)}](${folder + file}) × ${recipe.result.count ?? 1} | ${recipe.duration / 20} 秒 |`);
    }
}
lines.push("", "沥水篮每批可放 1 至 4 份同种食材，消耗相邻盛水炼药锅的一格水。烟熏、油炸、煮制和醋化只累计满足条件的游戏刻。", "");
const catalog = new URL("内容清单.md", root);
const expected = lines.join("\n");
if (process.argv[2] === "--write") {
    writeFileSync(catalog, expected);
} else if (process.argv[2] === "--check") {
    if (readFileSync(catalog, "utf8").replaceAll("\r\n", "\n") !== expected) throw new Error("请更新内容清单");
    console.log("中文清单与游戏资源一致。");
} else {
    process.stdout.write(expected);
}
