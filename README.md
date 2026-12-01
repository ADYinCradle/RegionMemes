# RegionMemes 整合包

适用于 Minecraft Java 26.3、NeoForge 26.3.0.118 和 Java 25。四个模组可独立构建和安装。

| 模组 | 内容 | 工程目录 |
| --- | --- | --- |
| [RegionMeme](region-meme/) | 知了猴、桌饺、熏干架、东北臭鱼、腊肉和广东料理 | `region-meme/` |
| [Beatjap](beatjap/README.md) | 日军士兵和刷怪蛋 | `beatjap/` |
| [BeatjapMusic](beatjap-music/README.md) | 播音唱片和可选的抗战背景音乐 | `beatjap-music/` |
| [BeatjapGun](beatjapgun/README.md) | 中日两方的枪身毛坯、五种配件和加工工坊 | `beatjapgun/` |

## 知了猴

- 生存或冒险模式的玩家每成功破坏一片橡树树叶，有 5% 的概率额外掉落 1 个知了猴。手打、剪刀、精准采集都适用，时运等级对这个概率没有影响。
- 天然和手动放置的橡树树叶都适用。树叶自然腐烂、爆炸、创造模式拆除和关闭方块掉落规则时均不会掉落知了猴。原版树叶掉落照常结算。
- 知了猴每组最多 64 个，可以用作桌饺馅料。它可以在创造物品栏的「原材料」分类中找到，物品 ID 为 `regional_memes:cicada_nymph`。

## 桌饺

- 在合成格里各放一份小麦到三个格子，再放一份食材到第四格，顺序任意。原版和其他模组带有食物属性的物品均可作为食材。请手动摆放这个动态配方。
- 把饺子直接放在有支撑的方块顶面，右键一次吃完。桌饺会沿用馅料的饱食、饱和与原有效果。例如金苹果馅会提供金苹果的效果，河豚馅也会保留河豚的负面效果。
- 鼠标悬停会显示馅料。合成出来的桌饺在放置、保存和打掉回收后都会保留馅料。物品 ID 为 `regional_memes:table_dumpling`，创造物品栏中的桌饺默认使用面包馅。

## 熏干架

创造模式物品栏按地区分类。山东收录知了猴，东北收录桌饺和臭鱼，湖南收录腊肉，广东收录三吱、配料和厨具。熏干架在东北和湖南两栏都能找到。

用 4 根木棍、1 根线和 2 块任意木板合成熏干架。手持鱼或肉右键挂上一份，等 10 秒，食材变色后再右键取下。每次处理一份，无需燃料。加工途中拆掉熏干架会掉回原食材，加工完成后拆掉会掉落成品。

鱼会制成东北臭鱼，肉会制成湖南腊肉。生熟鱼、生熟肉和原版肉类标签里的腐肉都能使用。模组食材可以通过通用鱼肉标签或熏干架的食材标签加入。合成摆法、标签和物品命令见[中文内容清单](内容清单.md)。

## 广东料理

在工作台用三块红砖摆成碗形，合成调味钵。把一块木台阶和一根木棍横放，合成案板。厨房台面的摆法是上排三个木台阶，下排两端各一块木板。厨具可以独立摆放，也可以放在一排台面上。直接贴面或通过台面连通的厨具会显示在同一排标签里，悬停可查看坐标，手上拿着食材也能切换。

1. 右键调味钵，放入一瓶蜂蜜，按「调汁」。三秒后可取出蘸汁和空玻璃瓶。加料格可以留空，也可以放一颗发光浆果。
2. 取起蘸汁，点击案板图标，把蘸汁和一只老鼠放入对应槽位，按「装盘」。两秒后可取出三吱。驯服的猫送晨礼时有 25% 的概率额外带回老鼠。
3. 首次吃完三吱，生命上限永久增加一颗心。原味和加料共用这次加成。发光浆果版每次食用还会获得 30 秒夜视。关界面后厨具会继续工作，拆除时掉回当时存放的物品。

数据包使用 `regional_memes:cooking` 配方。`mix` 由调味钵处理，`dip` 由案板装盘。`ingredient` 和 `seasoning` 接受物品或标签，省略 `seasoning` 表示该格必须为空。`duration` 以游戏刻为单位。案板会把蘸汁的 `minecraft:potion_contents` 带入成品。底料标签兼容已安装的广东酱油和醋。其他厨房方块可通过方块标签 `regional_memes:kitchen_connectors` 接入厨房。[发光浆果蘸汁配方](region-meme/common/src/main/resources/data/regional_memes/recipe/guangdong/glow_berry_dipping_sauce.json) · [三吱配方](region-meme/common/src/main/resources/data/regional_memes/recipe/guangdong/san_zhi.json)

要给其他食物添加首次食用加成，可在其 `minecraft:consumable` 组件的 `on_consume_effects` 中添加 `{"type":"regional_memes:dish_bonus","attribute":"minecraft:max_health","amount":2}`。相同菜品的同一属性只加成一次。

## 酿造桶

将 1 个木桶和 1 个任意木质台阶合成酿造桶。徒手打掉矮草有 1/8 的概率获得大豆，小麦可照常种植收获。

手持 1 份大豆或小麦右键空桶。约 10 秒后桶盖打开，液面可见，再右键收取 1 份成品。大豆酿成酱油，小麦酿成醋。提前拆桶可以取回原料，酿好后拆桶会掉落成品。创造物品栏中的大豆、酱油和醋归在原版「原材料」，酿造桶归在「功能方块」。

## 构建和试玩

安装 JDK 25 后，在仓库根目录运行以下命令。首次构建需要联网下载依赖。macOS 和 Linux 将 `./gradlew.bat` 换成 `sh ./gradlew`。

在 Windows 上，`.\dev.ps1 build` 会构建 RegionMeme 和 Beatjap，并用两个发布包运行 NeoForge 服务端玩法测试。`.\dev.ps1 clientTest` 会在独立的测试世界生成士兵、检查实际使用的渲染器，并验证熏干架各阶段的模型和食物图标。`node tools/content.mjs --write` 用游戏资源更新中文清单。

```powershell
./gradlew.bat -p region-meme build
./gradlew.bat -p beatjap build
./gradlew.bat -p beatjap-music build
./gradlew.bat -p beatjapgun build
```

把四个工程各自在 `build/libs/` 生成的 JAR 放入同一个 NeoForge 实例的 `mods` 目录。联机时，客户端和服务端安装相同版本。升级此前的组合版本时，用新 JAR 替换旧的 `regional_memes` 和 `governance_records` JAR。

将对应命令里的 `build` 换成 `runClient` 可以启动该模组的开发客户端。

用 `/give @s regional_memes:cicada_nymph` 检查物品渲染；用 `/give @s minecraft:oak_leaves 64` 拿到树叶并在生存模式下逐片打掉，观察随机掉落。也可在森林里直接试。

## 许可

项目原创代码采用 [MIT 许可证](LICENSE)。BeatjapMusic 的第三方录音和曲谱另有来源和使用条款，详见[播音来源](beatjap-music/src/main/generated/AUDIO-SOURCES.md)和[背景音乐来源](beatjap-music/src/main/resources/BGM-SOURCES.md)。

## 后续开发

1. 加入首次进世界的阵营选择界面。由服务端校验和保存选择，按玩家存档，在重进世界和死亡重生时恢复。
2. 首批内容围绕山东、广东、河南、东北和日本。把阵营 ID、显示名和内容配置分开，后续可以补齐中国各省级行政区。东北可以作为一个入口，之后按需要展开为辽宁、吉林、黑龙江。
3. 为各阵营逐步添加特色物品、配方和玩法。公用掉落与阵营专属效果使用独立的触发条件，便于单独调整和平衡。
