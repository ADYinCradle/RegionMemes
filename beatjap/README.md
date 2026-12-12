# Beatjap

为 Minecraft Java 26.3 添加四方士兵、招募、会战、工事和个人加点。需要 NeoForge 26.3.0.118 和 JDK 25。

## 个人加点

手持纸，潜行并右键工作台即可打开书页，纸会保留。左页显示累计经验，右页显示可用点数和离下一点还差多少经验。点击一项花费 1 点。八项各限 4 点，每人共 20 点。只装 Beatjap 时，带星号的项目可以分配，装上 BeatjapGun 后才生效。

普通兵、班长、连长和师长的基础经验依次为 1、3、10 和 100。几名玩家共同对付一名敌兵时，亲自造成的伤害合计达到敌兵最大生命值的一半即可满足贡献要求。只有完成最后一击的玩家获得经验。手下的战绩不计入个人经验。

第 n 点默认需要额外 `5 × n²` 经验。前 4 点累计需要 150 经验，已有 200 经验时，第 5 点还差 75。攒满 20 点共需 14350 经验。服主可在 `beatjap-skills-server.toml` 中调整 `coefficient`，重启世界后生效。

死亡、重新登录和跨维度都会保留进度。点击「洗点」再确认，每次消耗 1 颗下界之星和 8 个下界合金锭，退回全部已用点数，累计经验保留。提高生命上限不会自动回血。

## 构建与安装

从整合包仓库根目录构建或启动开发客户端。

| 操作 | Windows | macOS / Linux |
| --- | --- | --- |
| 构建 | `.\gradlew.bat -p beatjap build` | `sh ./gradlew -p beatjap build` |
| 试玩 | `.\gradlew.bat -p beatjap runClient` | `sh ./gradlew -p beatjap runClient` |

将 `beatjap/build/libs/` 中本次构建的 `Beatjap-<版本>.jar` 放进 NeoForge 实例的 `mods/`。联机时，客户端和服务端都需要安装相同版本。使用行军背包外观还需安装[精妙背包和前置模组](../README.md#精妙背包和启动器导入)。

在创造物品栏的「刷怪蛋」分类获取刷怪蛋，或使用 `/summon beatjap:japanese_soldier`。从旧版「地域梗」升级时，把 Beatjap 和 RegionMeme 一起装入实例。Beatjap 为旧的士兵和刷怪蛋注册 ID 提供了别名。

四方士兵会根据阵营、招募关系和当前命令选择目标。日军和伪军默认与玩家敌对。
