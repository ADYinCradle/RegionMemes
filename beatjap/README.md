# Beatjap

为 Minecraft Java 26.3 添加日军步兵和对应的刷怪蛋。需要 NeoForge 26.3.0.118 和 JDK 25。

自 0.2.0 起，模组包含 [DeepSeek、Claude 和 ChatGPT](NPCS.md)。当前版本请安装 `build/libs/` 内的 `Beatjap-0.2.0.jar`，旧版文件名仅供对照。

从整合包仓库根目录构建或启动开发客户端。

| 操作 | Windows | macOS / Linux |
| --- | --- | --- |
| 构建 | `.\gradlew.bat -p beatjap build` | `sh ./gradlew -p beatjap build` |
| 试玩 | `.\gradlew.bat -p beatjap runClient` | `sh ./gradlew -p beatjap runClient` |

构建后将 `beatjap/build/libs/Beatjap-0.1.1.jar` 放进 NeoForge 实例的 `mods`。联机时，客户端和服务端都需要安装 Beatjap。0.1.1 修复了士兵显示为史蒂夫的问题，新生成的士兵和存档中已有的士兵都会使用军装贴图。

在创造物品栏的「刷怪蛋」分类获取刷怪蛋，或使用 `/summon beatjap:japanese_soldier`。从旧版「地域梗」升级时，把 Beatjap 和 RegionMeme 一起装入实例。Beatjap 为旧的士兵和刷怪蛋注册 ID 提供了别名。

步兵会像僵尸一样追击生存模式玩家、村民、铁傀儡和陆地上的幼年海龟。受攻击时会反击并惊动附近的同种步兵。空手近战造成 3 点基础伤害。旧存档里已有的士兵也会使用这套行为，和平难度下步兵会消失。
