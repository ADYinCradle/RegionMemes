# RegionMemes 整合包

适用于 Minecraft Java 26.3、NeoForge 26.3.0.118 和 Java 25。四个模组可独立构建和安装。

| 模组 | 内容 | 工程目录 |
| --- | --- | --- |
| [RegionMeme](region-meme/) | 知了猴、桌饺、熏干架、东北臭鱼和腊肉 | `region-meme/` |
| [Beatjap](beatjap/README.md) | 四方士兵、招募、会战、[个人加点](beatjap/README.md#个人加点)和行军背包外观 | `beatjap/` |
| [BeatjapMusic](beatjap-music/README.md) | 播音唱片和可选的抗战背景音乐 | `beatjap-music/` |
| [BeatjapGun](beatjapgun/README.md) | 枪械与八种配件、护甲插板、加工工坊和电网 | `beatjapgun/` |

## 知了猴

- 生存或冒险模式的玩家每成功破坏一片橡树树叶，有 5% 的概率额外掉落 1 个知了猴。手打、剪刀、精准采集都适用，时运等级对这个概率没有影响。
- 天然和手动放置的橡树树叶都适用。树叶自然腐烂、爆炸、创造模式拆除和关闭方块掉落规则时均不会掉落知了猴。原版树叶掉落照常结算。
- 知了猴每组最多 64 个，可以用作桌饺馅料。它可以在创造物品栏的「原材料」分类中找到，物品 ID 为 `regional_memes:cicada_nymph`。

## 桌饺

- 在合成格里各放一份小麦到三个格子，再放一份食材到第四格，顺序任意。原版和其他模组带有食物属性的物品均可作为食材。请手动摆放这个动态配方。
- 把饺子直接放在有支撑的方块顶面，右键一次吃完。桌饺会沿用馅料的饱食、饱和与原有效果。例如金苹果馅会提供金苹果的效果，河豚馅也会保留河豚的负面效果。
- 鼠标悬停会显示馅料。合成出来的桌饺在放置、保存和打掉回收后都会保留馅料。物品 ID 为 `regional_memes:table_dumpling`，创造物品栏中的桌饺默认使用面包馅。

## 熏干架

创造模式物品栏按地区分类。山东收录知了猴，东北收录桌饺和臭鱼，湖南收录腊肉，广东收录占位物品“老鼠”。熏干架在东北和湖南两栏都能找到。

用 4 根木棍、1 根线和 2 块任意木板合成熏干架。手持鱼或肉右键挂上一份，等 10 秒，食材变色后再右键取下。每次处理一份，无需燃料。加工途中拆掉熏干架会掉回原食材，加工完成后拆掉会掉落成品。

鱼会制成东北臭鱼，肉会制成湖南腊肉。生熟鱼、生熟肉和原版肉类标签里的腐肉都能使用。模组食材可以通过通用鱼肉标签或熏干架的食材标签加入。合成摆法、标签和物品命令见[中文内容清单](内容清单.md)。

## 构建和试玩

安装 JDK 25 后，在仓库根目录运行以下命令。首次构建需要联网下载依赖。macOS 和 Linux 将 `./gradlew.bat` 换成 `sh ./gradlew`。

在 Windows 上，`.\dev.ps1 build` 会构建 RegionMeme 和 Beatjap，并用两个发布包运行 NeoForge 服务端玩法测试。`.\dev.ps1 clientTest` 会在独立的测试世界生成士兵、检查实际使用的渲染器，并验证熏干架各阶段的模型和食物图标。`node tools/content.mjs --write` 用游戏资源更新中文清单。

```powershell
./gradlew.bat -p region-meme build
./gradlew.bat -p beatjap build
./gradlew.bat -p beatjap-music build
./gradlew.bat -p beatjapgun build
```

手动安装整合包时，从上面四个工程各自的 `build/libs/` 取本次构建的 JAR，连同下表的两个第三方模组放进同一实例的 `mods/`。联机时，客户端和服务端安装相同版本。升级时替换旧版，每个模组只保留一个版本。

### 精妙背包和启动器导入

整合包使用精妙背包管理玩家物品。Beatjap 自带「行军背包」资源包，客户端自动加载六档背包的模型、贴图和名称。联机时，客户端和服务端还要各装以下两个 NeoForge 版模组，保留下载的原始 JAR。

| 模组 | Minecraft 26.3 对应版本 |
| --- | --- |
| 精妙背包 Sophisticated Backpacks | [26.3-3.26.29.2294](https://www.curseforge.com/minecraft/mc-mods/sophisticated-backpacks/files/10220481) |
| 前置模组 Sophisticated Core | [26.3-1.5.48.2535](https://www.curseforge.com/minecraft/mc-mods/sophisticated-core/files/10196765) |

使用支持 CurseForge 整合包导入的启动器时，选择整合包 ZIP。启动器根据[清单](modpack/manifest.json)下载这两个模组。若已通过清单安装，无需再手动添加。

构建上面四个工程后，在仓库根目录运行 `python -I tools/export_modpack.py --version 26.3-r16`，即可导出 `build/modpack/RegionMemes-26.3-r16.zip`。将示例版本号换成目标版本即可。同一版本再次导出会替换原 ZIP，仓库里的清单保持不变。

自行打包时，把 `manifest.json` 放在 ZIP 根目录，四个自研 JAR 放在 `overrides/mods/`。请勿把第三方 JAR 放进 ZIP。仅导入清单时，需要自行补齐四个自研 JAR。

### 单模组调试

将对应命令里的 `build` 换成 `runClient` 可以启动该模组的开发客户端。

用 `/give @s regional_memes:cicada_nymph` 检查物品渲染；用 `/give @s minecraft:oak_leaves 64` 拿到树叶并在生存模式下逐片打掉，观察随机掉落。也可在森林里直接试。

## 许可

项目原创代码采用 [MIT 许可证](LICENSE)。BeatjapMusic 的第三方录音和曲谱另有来源和使用条款，详见[播音来源](beatjap-music/src/main/generated/AUDIO-SOURCES.md)和[背景音乐来源](beatjap-music/src/main/resources/BGM-SOURCES.md)。

## 后续开发

1. 首批内容围绕山东、广东、河南、东北和日本。把阵营 ID、显示名和内容配置分开，后续可以补齐中国各省级行政区。东北可以作为一个入口，之后按需要展开为辽宁、吉林、黑龙江。
2. 为各阵营逐步添加特色物品、配方和玩法。公用掉落与阵营专属效果使用独立的触发条件，便于单独调整和平衡。
