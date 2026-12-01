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
const categories = new Map(readdirSync(new URL(regionDir, root)).sort().map(file => {
    const name = lang["itemGroup.regional_memes." + file.slice(0, -5)];
    if (!name) throw new Error("分类缺少中文名称 " + file);
    return [name, json(regionDir + file).values];
}));
const generalTabs = data + "/tags/item/creative_tabs/";
categories.set(lang["itemGroup.regional_memes.kitchenware"], json(generalTabs + "kitchenware.json").values);
categories.set("原材料", json(generalTabs + "ingredients.json").values);
const functional = json(generalTabs + "functional_blocks.json").values.flatMap(id =>
    id.startsWith("#regional_memes:") ? json(data + "/tags/item/" + id.slice("#regional_memes:".length) + ".json").values : [id]);
categories.set("功能方块", functional);
const lines = ["# RegionMeme 内容清单", "", "| 物品 | 创造物品栏分类 | 获取命令 |", "| --- | --- | --- |"];
for (const id of itemIds) {
    if (!label(id)) throw new Error("物品缺少中文名称 " + id);
    const tabs = [...categories].filter(([, ids]) => ids.includes("regional_memes:" + id)).map(([name]) => name);
    if (!tabs.length) throw new Error("未归类的物品 " + id);
    lines.push(`| [${label(id)}](${assets}/items/${id}.json) | ${tabs.join("、")} | \`/give @s regional_memes:${id}\` |`);
}
const rackRecipe = data + "/recipe/drying_rack.json";
const { pattern, key } = json(rackRecipe);
const materials = { "minecraft:stick": "木棍", "minecraft:string": "线", "#minecraft:planks": "任意木板" };
const grid = pattern.map(row => "| " + [...row].map(c => c === " " ? "空" : materials[key[c]]).join(" | ") + " |");
lines.push("", "## 熏干架", "", "在工作台按下图摆放，可合成 1 个熏干架。", "",
    "| 左 | 中 | 右 |", "| --- | --- | --- |", ...grid, "",
    `[工作台配方](${rackRecipe})`, "",
    "| 放上架的食材 | 产物 | 游戏读取的食材标签 |", "| --- | --- | --- |");
for (const [kind, output] of [["fish", "stinky_fish"], ["meat", "cured_meat"]]) {
    const path = data + "/tags/item/drying_" + kind + ".json";
    const tags = json(path).values.map(t => "`" + t + "`").join("、");
    lines.push(`| ${kind === "fish" ? "鱼" : "肉"} × 1 | ${label(output)} × 1 | ${tags} · [标签文件](${path}) |`);
}
lines.push("", "右键挂上一份食材，约 10 秒后再次右键收取。中途拆架会掉回原食材，熏好后拆架会掉落成品。", "");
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
