# Beatjap

为 Minecraft Java 26.3 添加日军步兵、日本毒气兵和对应的刷怪蛋。需要 NeoForge 26.3.0.118 和 JDK 25。

从整合包仓库根目录构建或启动开发客户端。

| 操作 | Windows | macOS / Linux |
| --- | --- | --- |
| 构建 | `.\gradlew.bat -p beatjap build` | `sh ./gradlew -p beatjap build` |
| 试玩 | `.\gradlew.bat -p beatjap runClient` | `sh ./gradlew -p beatjap runClient` |

构建后将 `beatjap/build/libs/Beatjap-0.1.1.jar` 放进 NeoForge 实例的 `mods`。联机时，客户端和服务端都需要安装 Beatjap。0.1.1 修复了士兵显示为史蒂夫的问题，新生成的士兵和存档中已有的士兵都会使用军装贴图。

在创造物品栏的「刷怪蛋」分类获取刷怪蛋，或使用 `/summon beatjap:japanese_soldier`。从旧版「地域梗」升级时，把 Beatjap 和 RegionMeme 一起装入实例。Beatjap 为旧的士兵和刷怪蛋注册 ID 提供了别名。

步兵会像僵尸一样追击生存模式玩家、村民、铁傀儡和陆地上的幼年海龟。空手近战造成 3 点基础伤害。旧存档里已有的士兵也会使用这套行为。

日本毒气兵（`beatjap:japanese_gas_soldier`）采用与步兵相同的索敌目标，主动索敌距离为 24.5 格。它像女巫一样投掷滞留型剧毒药水，拥有 20 点生命和 3 点护甲，对中毒免疫。死亡时有 20% 概率掉落一瓶可饮用的剧毒药水。在「刷怪蛋」分类可获取日本毒气兵刷怪蛋。

步兵和毒气兵受击时会反击，并惊动附近尚未锁定目标的同阵营士兵，使它们锁定攻击者。新兵种可加入 `beatjap:japanese_faction` 实体类型标签，并复用士兵的警报逻辑。和平难度会移除这两种敌人。
