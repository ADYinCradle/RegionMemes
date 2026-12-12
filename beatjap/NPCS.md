# 召唤 DeepSeek、Claude 和 ChatGPT

三位 NPC 随 Beatjap 安装，无需额外模组。用过独立预览版的玩家可以移除 `prism-npcs` 或 `portrait-npcs`，Beatjap 会识别旧存档中的三位 NPC。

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
