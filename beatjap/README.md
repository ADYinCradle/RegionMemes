# Beatjap

为 Minecraft Java 26.3 添加日军步兵及其刷怪蛋，以及 DeepSeek、Claude 和 ChatGPT 三位方块风格的 NPC。需要 NeoForge 26.3.0.118 和 JDK 25。

从整合包仓库根目录构建或启动开发客户端。

| 操作 | Windows | macOS / Linux |
| --- | --- | --- |
| 构建 | `.\gradlew.bat -p beatjap build` | `sh ./gradlew -p beatjap build` |
| 试玩 | `.\gradlew.bat -p beatjap runClient` | `sh ./gradlew -p beatjap runClient` |

构建后将 `beatjap/build/libs/` 下的 `Beatjap-<版本号>.jar` 放进 NeoForge 实例的 `mods`。版本号取自 [gradle.properties](gradle.properties) 的 `mod_version`。联机时，客户端和服务端都需要安装 Beatjap。

## 召唤三位 NPC

三位 NPC 随 Beatjap 安装，无需额外模组。用过独立预览版的玩家可以移除 `prism-npcs`，Beatjap 会识别旧存档中的三位 NPC。

在创造物品栏的「刷怪蛋」分类搜索角色名，手持对应的蛋对地面右键即可生成。三位角色都不会自然生成。

| 角色 | 刷怪蛋物品 ID | 动作 |
| --- | --- | --- |
| DeepSeek | `beatjap:deepseek_spawn_egg` | 走路时轻快摆臂，鲸尾跟着身体摆动，停下时偶尔挥手 |
| Claude | `beatjap:claude_spawn_egg` | 走路时一手抱书，另一手摆动，停下时偶尔抬书低头阅读 |
| ChatGPT | `beatjap:chatgpt_spawn_egg` | 迈步时双翼起伏、龙尾摆动，停下时偶尔展翅抬头 |

也可以用命令直接召唤。找一块平地，面向北方，逐条执行以下命令即可在前方四格召唤她们。

```mcfunction
/summon beatjap:deepseek ~-2 ~ ~-4
/summon beatjap:claude ~ ~ ~-4
/summon beatjap:chatgpt ~2 ~ ~-4
```

需要固定站姿展示模型时，改用下面这组命令。`NoAI:1b` 会同时关闭走动、转头和待机动作，让她们面向南方站立。

```mcfunction
/summon beatjap:deepseek ~-2 ~ ~-4 {NoAI:1b,Rotation:[0f,0f]}
/summon beatjap:claude ~ ~ ~-4 {NoAI:1b,Rotation:[0f,0f]}
/summon beatjap:chatgpt ~2 ~ ~-4 {NoAI:1b,Rotation:[0f,0f]}
```

## 日军步兵

0.1.1 修复了士兵显示为史蒂夫的问题，新生成的士兵和存档中已有的士兵都会使用军装贴图。

在创造物品栏的「刷怪蛋」分类获取刷怪蛋，或使用 `/summon beatjap:japanese_soldier`。从旧版「地域梗」升级时，把 Beatjap 和 RegionMeme 一起装入实例。Beatjap 为旧的士兵和刷怪蛋注册 ID 提供了别名。

步兵会像僵尸一样追击生存模式玩家、村民、铁傀儡和陆地上的幼年海龟。受攻击时会反击并惊动附近的同种步兵。空手近战造成 3 点基础伤害。旧存档里已有的士兵也会使用这套行为，和平难度下步兵会消失。
