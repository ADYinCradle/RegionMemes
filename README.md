# RegionMemes 整合包

适用于 Minecraft Java 26.3、NeoForge 26.3.0.118 和 Java 25。四个模组可独立构建和安装。

| 模组 | 内容 | 工程目录 |
| --- | --- | --- |
| [RegionMeme](region-meme/) | 可连通的厨具、东北桌饺和大酱、湖南腊肉、山东炸知了猴及广东三吱 | `region-meme/` |
| [Beatjap](beatjap/README.md) | 日军士兵和刷怪蛋 | `beatjap/` |
| [BeatjapMusic](beatjap-music/README.md) | 播音唱片和可选的抗战背景音乐 | `beatjap-music/` |
| [BeatjapGun](beatjapgun/README.md) | 中日两方的枪身毛坯、五种配件和加工工坊 | `beatjapgun/` |

## 知了猴

- 生存或冒险模式的玩家每成功破坏一片橡树树叶，有 5% 的概率额外掉落 1 个知了猴。手打、剪刀、精准采集都适用，时运等级对这个概率没有影响。
- 天然和手动放置的橡树树叶都适用。树叶自然腐烂、爆炸、创造模式拆除和关闭方块掉落规则时均不会掉落知了猴。原版树叶掉落照常结算。
- 知了猴每组最多 64 个，可以用作桌饺馅料。它可以在创造物品栏的「原材料」分类中找到，物品 ID 为 `regional_memes:cicada_nymph`。

## 连通厨房

在创造物品栏的「厨具」页可以找到调味钵、案板、熏干架、酿造桶、炒锅和厨房台面。厨具可以独立使用，也可以彼此贴面摆放，或者用台面接在一起。打开任意一件厨具，点击界面上方的图标，就能带着鼠标上的食材切换到另一件。图标悬停会显示厨具名称和坐标。

| 厨具 | 放入的材料 | 成品 | 用时 |
| --- | --- | --- | --- |
| 熏干架 | 1 份鱼，或 1 份肉 | 鱼制成东北臭鱼，肉制成湖南腊肉。肉可另加 1 份大酱，食用后获得 30 秒急迫 I | 10 秒 |
| 案板 | 3 份小麦 + 1 份可食用的馅料 | 1 个桌饺，保留实际包入的馅料 | 3 秒 |
| 调味钵 | 4 份南瓜种子 + 1 个玻璃瓶 | 1 瓶南瓜籽油 | 3 秒 |
| 炒锅 | 1 只知了猴 + 1 瓶南瓜籽油 | 1 份炸知了猴，返还玻璃瓶 | 加热 4 秒 |
| 酿造桶 | 4 份大豆 + 1 桶水 | 2 份大酱，返还空桶 | 30 秒 |
| 酿造桶 | 1 份大豆，或 1 份小麦 | 大豆酿酱油，小麦酿醋 | 10 秒 |
| 调味钵 | 蜂蜜瓶、酱油、醋或大酱任选 1 份，可另加 1 颗发光浆果 | 1 份蘸汁，使用蜂蜜时返还玻璃瓶 | 3 秒 |
| 案板 | 1 只老鼠 + 1 份蘸汁 | 1 份三吱，继承蘸汁的加料效果 | 2 秒 |

炒锅正下方需要热源，例如点燃的营火或正在烧炼的熔炉。熄火会暂停进度，重新点火后接着炸。其他厨具在关闭界面后也会继续加工。拆除厨具时，正在加工的原料或已经做好的成品会掉出。

**食材和上桌**

- 徒手打掉矮草有 1/8 的概率得到大豆。橡树叶可掉落知了猴，驯服的猫送晨礼时有 25% 的概率额外带回一只老鼠。
- 熏干架和酿造桶保留单料的快捷操作。手持鱼、肉、大豆或小麦右键相应厨具即可投入一份，加工完成后右键收取。熏干架接受标签中的生熟鱼肉及腐肉。
- 原来的工作台桌饺配方也可使用。三个格子各放一份小麦，第四格放馅料，顺序任意。将桌饺放到有支撑的方块顶面，右键食用。原版和模组馅料的饱食、饱和及食用效果都会保留，悬停物品可以查看馅料。
- 首次吃完三吱，生命上限永久增加一颗心。原味和加料共用这次加成。发光浆果版每次食用还会给予 30 秒夜视。

**搭建厨房**

调味钵用三块红砖摆成碗形。案板用一块木台阶和一根木棍横放。熏干架需要四根木棍、一根线和两块木板。酿造桶用一个木桶和一个木台阶合成。炒锅用三块铁锭摆成碗形，在右上角放一根木棍作柄。厨房台面用上排三块木台阶、下排两端各一块木板合成。[合成与物品清单](内容清单.md)

**数据包配方**

各地菜品共用 `regional_memes:cooking` 配方。用 `technique` 选择调汁、研磨、装盘、包制、熏干、油炸或发酵。`ingredient` 和 `seasoning` 接受物品或标签，`ingredient_count` 指定主料用量，`duration` 以游戏刻计。包制工艺接受带食物组件的馅料，并将完整馅料存入成品。给方块添加 `regional_memes:kitchen_connectors` 标签即可用作连接台面。[厨房配方](region-meme/common/src/main/resources/data/regional_memes/recipe/kitchen) · [三吱配方](region-meme/common/src/main/resources/data/regional_memes/recipe/guangdong/san_zhi.json)

其他菜品可通过 `minecraft:consumable` 的 `on_consume_effects` 指定首次食用属性。例如 `{"type":"regional_memes:dish_bonus","attribute":"minecraft:max_health","amount":2}` 会增加一颗心的生命上限。相同菜品的同一属性只结算一次。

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
