# BeatjapGun

适用于 Minecraft Java 26.3、NeoForge 26.3.0.118 和 Java 25。

## [需求 REQ-001] 将枪械与加工工坊迁移到独立模组 BeatjapGun

BeatjapGun 0.3.0 可以单独安装，也可以与提供步兵的 Beatjap 同时使用。本版提供四款独立建模的枪身。工坊以中国、日本分栏，年代可以选「全部」「1940前」和「1940起」。新世界从第一天起就能制作全部型号，同一位玩家可以制作两栏里的所有枪身。

| 阵营 | 枪身 | 目录年代和来历 | 游戏内特点 | 配件槽 |
| --- | --- | --- | --- | --- |
| 中国 | 毛瑟 C96 | 1928 年有在华采购记录。[澳大利亚战争纪念馆馆藏](https://www.awm.gov.au/collection/C282104) | 基础容量 8 发，装填最快 | 弹匣、弹效 |
| 中国 | 八一式马步枪 | 1940 年定名。[中国数字科技馆](https://www.cdstm.cn/museum/zphc/kcbnjd100znkjcjkpz/art/2021/art_c8ae05186fd84526a1de995cc75d4c85.html) | 基础容量 6 发，可同时使用瞄具、弹效和发光标记 | 瞄具、弹效、印记 |
| 日本 | 三八式步枪 | 1905 年采用。[英国国家陆军博物馆馆藏](https://collection.nam.ac.uk/detail.php?acc=1993-04-55-1) | 基础容量 5 发，四款中射程最远，射击间隔最长 | 瞄具 |
| 日本 | 百式冲锋枪 | 1942 年首批交付。[澳大利亚战争纪念馆馆藏](https://www.awm.gov.au/collection/C236738) | 基础容量 16 发，射击间隔最短，扩容后 24 发 | 弹匣、弹效、瞄具、印记 |

### 从毛坯到成品

1. 在工作台合成「加工工坊」，配方从上往下为「铁锭、铜锭、铁锭」「木板、工作台、木板」「木板、空、木板」。放置后右键打开。
2. 用工作台合成所选型号的「枪身毛坯」。游戏配方书可查到四款图样。毛坯放在背包，点击工坊左侧的型号即可制成空仓枪身，首次制作会直接放入右侧装配位。当前四种毛坯各有独立的占位配方，可通过数据包覆盖。[枪身配方目录](src/main/resources/data/beatjapgun/recipe/)
3. 在背包中带好配件，再点工坊右侧对应的配件图标。也可以拿起配件点击对应的空槽。点已装的配件即可拆回背包。已有枪身可用 Shift 加单击放入装配位，关闭工坊会归还枪身。
4. 铁粒和红石粉横放在相邻两格，可合成 12 发工坊弹药。手持枪并按 **R** 装弹，按住**使用键（默认鼠标右键）**可持续射击，打空后再次按 R。装填途中换走手里的枪会中断装填。

扩容弹匣改变容量，拆掉后会退回溢出的弹药。火焰弹符点燃游戏目标，毒性弹符施加中毒，两者共用弹效槽。装有瞄准镜时，主手持枪并潜行会放大视野。回声印记会使命中的生物发光四秒。

### 创造模式试玩

执行 `/give @s beatjapgun:workshop` 即可放置工坊。创造模式可以直接点目录制作四款，也可以在「战斗用品」找到成品。

## 构建与安装

从整合包仓库根目录构建或启动开发客户端。

| 操作 | Windows | macOS / Linux |
| --- | --- | --- |
| 构建 | `.\gradlew.bat -p beatjapgun build` | `sh ./gradlew -p beatjapgun build` |
| 试玩 | `.\gradlew.bat -p beatjapgun runClient` | `sh ./gradlew -p beatjapgun runClient` |

将 `beatjapgun/build/libs/BeatjapGun-0.3.0.jar` 放入实例的 `mods`。联机时，客户端和服务端都安装相同版本。

从本地 Beatjap 0.2.0 或 0.3.0 测试包升级时，在打开旧世界之前，用新版 Beatjap 和 BeatjapGun 两个文件替换旧测试包，即可同时保留步兵和枪械。已有工坊、毛坯、配件与弹药使用兼容 ID 读入。已装配枪身保留磨损、余弹和配件，保存后使用 `beatjapgun:` 名称。客户端沿用此前设置的装弹键。0.2.0 原型手枪和步枪沿用之前的 C96、三八式转换，旧零件按原堆叠数转回矿锭。

### 验证发布包

从仓库根目录运行以下命令，构建 BeatjapGun 并用生成的 JAR 验证服务端玩法和客户端操作。

```powershell
.\dev.ps1 -p beatjapgun build
.\dev.ps1 -p beatjapgun/verification runGameTestServer
.\dev.ps1 -p beatjapgun/verification runClientCheck
```

单独安装的测试报告和截图在 `beatjapgun/verification/build/`。要验证与步兵模组一起安装，先运行 `.\dev.ps1 -p beatjap build`，再给上面两条测试命令加上 `-PwithBeatjap`。这组测试使用独立世界，结果在 `beatjapgun/verification/build/with-beatjap/`。
