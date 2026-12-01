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

// 待注册清单：只放已经有美术资源（items/<id>.json）、但还没有 Java 注册的物品 id。
// 清单里的物品不要求地区分类，也不写进内容清单。
// Java 注册后必须从这里移出；已注册的 id 仍留在清单里会直接报错。
// 正式发布前本清单必须为空。
const pendingRegistration = ["chengdu_double_bedroll", "cracked_plank_wall_block", "cracked_stone_brick_wall_block", "fake_id_graffiti", "goods_crate", "jianshouqing_stir_fry", "laohuo_soup", "mango", "mango_fruit_leaves", "mango_leaves", "manhole_shield", "pottery_jar", "qin_brick", "scam_note", "scrap_iron", "shandong_head_table", "shrimp_platter"];
const javaDirs = ["region-meme/src/main/java/", "region-meme/common/src/main/java/"];
const javaSource = javaDirs.flatMap(dir => readdirSync(new URL(dir, root), { recursive: true })
    .filter(f => f.endsWith(".java")).map(f => read(dir + f.replaceAll("\\", "/")))).join("\n");
for (const id of pendingRegistration) {
    if (!itemIds.includes(id)) throw new Error("待注册清单中的物品没有资源文件 " + id);
    if (javaSource.includes(`"${id}"`)) throw new Error("物品已在 Java 中注册，请移出待注册清单 " + id);
}
const regionDir = data + "/tags/item/regions/";
const regions = new Map(readdirSync(new URL(regionDir, root)).sort().map(file => {
    const name = lang["itemGroup.regional_memes." + file.slice(0, -5)];
    if (!name) throw new Error("分类缺少中文名称 " + file);
    return [name, json(regionDir + file).values];
}));
const lines = ["# RegionMeme 内容清单", "", "| 物品 | 创造物品栏分类 | 获取命令 |", "| --- | --- | --- |"];
for (const id of itemIds.filter(id => !pendingRegistration.includes(id))) {
    if (!label(id)) throw new Error("物品缺少中文名称 " + id);
    const tabs = [...regions].filter(([, ids]) => ids.includes("regional_memes:" + id)).map(([name]) => name);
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
