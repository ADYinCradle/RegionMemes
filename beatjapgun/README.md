# BeatjapGun

适用于 Minecraft Java 26.3、NeoForge 26.3.0.118 和 Java 25。

## [需求 REQ-001] 重绘工坊矢量线稿并移除四格枪身目录

BeatjapGun 0.4.1 可独立安装，也可和提供步兵的 Beatjap 一起使用。工坊使用原版容器外框和物品栏。放入毛坯后，上方深蓝网格会显示该枪型的侧视图。青蓝和白色勾出外轮廓，枪托、机匣和护木上以红、黄、绿标出局部细节。SVG 线稿、网格和通往配件槽的虚线都以一个 Minecraft GUI 像素为单位，随界面一起整格缩放。各型号从开局即可制作。物品提示保留阵营、余弹和游戏属性。

| 阵营 | 枪身 | 游戏内特点 | 配件槽 | 造型参考 |
| --- | --- | --- | --- | --- |
| 中国 | 毛瑟 C96 | 基础容量 8 发，装填最快 | 弹匣、弹效 | [澳大利亚战争纪念馆](https://www.awm.gov.au/collection/C282104) |
| 中国 | 八一式马步枪 | 基础容量 6 发，可组合瞄具、弹符和发光标记 | 瞄具、弹效、印记 | [中国数字科技馆](https://www.cdstm.cn/museum/zphc/kcbnjd100znkjcjkpz/art/2021/art_c8ae05186fd84526a1de995cc75d4c85.html) |
| 日本 | 三八式步枪 | 基础容量 5 发，射程最远，射击间隔最长 | 瞄具 | [英国国家陆军博物馆](https://collection.nam.ac.uk/detail.php?acc=1993-04-55-1) |
| 日本 | 百式冲锋枪 | 基础容量 16 发，扩容后 24 发，射击间隔最短 | 弹匣、弹效、瞄具、印记 | [澳大利亚战争纪念馆](https://www.awm.gov.au/collection/C236738) |

### 从毛坯到成品

1. 在工作台合成「加工工坊」，配方从上往下为「铁锭、铜锭、铁锭」「木板、工作台、木板」「木板、空、木板」。放置后右键打开。
2. 在工作台合成该型号的「枪身毛坯」，放入工坊最左侧的工件格。中央随即出现对应线稿和可用槽位。四款毛坯各有独立的占位配方，可在游戏配方书查看，也可通过数据包覆盖。[毛坯配方](src/main/resources/data/beatjapgun/recipe/)
3. 把配件拖到虚线连接的对应槽内，或按住 Shift 单击背包中的配件。留空的槽位可以日后补装。空手点击「完成装配」，将鼠标上的成品放回物品栏。提前取回或更换毛坯、关闭界面，工坊会退回暂放的配件。
4. 铁粒和红石粉横放在相邻两格，可合成 12 发工坊弹药。手持枪并按 **R** 装弹，按住**使用键（默认鼠标右键）**可持续射击，打空后再次按 R。装填途中换走手里的枪会中断装填。

已有枪械也可以放入左格。它会显示已装配件，直接取下或交换即可调整。瞄准镜和扩容弹匣会同步改变中央线稿。点「取回枪械」或直接取走工件，可带走保留磨损和余弹的原枪。[四款枪型的 SVG 原稿](src/main/resources/assets/beatjapgun/workshop/)

扩容弹匣改变容量，拆掉后会退回溢出的弹药。火焰弹符点燃游戏目标，毒性弹符施加中毒，两者共用弹效槽。装有瞄准镜时，主手持枪并潜行会放大视野。回声印记会使命中的生物发光四秒。

### 创造模式试玩

执行 `/give @s beatjapgun:workshop` 即可放置工坊。在创造物品栏的「原材料」中拿取毛坯和配件即可试装，也可以在「战斗用品」中找到四款成品。

## 构建与安装

从整合包仓库根目录构建或启动开发客户端。

| 操作 | Windows | macOS / Linux |
| --- | --- | --- |
| 构建 | `.\gradlew.bat -p beatjapgun build` | `sh ./gradlew -p beatjapgun build` |
| 试玩 | `.\gradlew.bat -p beatjapgun runClient` | `sh ./gradlew -p beatjapgun runClient` |

将 `beatjapgun/build/libs/BeatjapGun-0.4.1.jar` 放入实例的 `mods`。联机时，客户端和服务端都安装相同版本。

从本地 Beatjap 0.2.0 或 0.3.0 测试包升级时，在打开旧世界之前，用新版 Beatjap 和 BeatjapGun 两个文件替换旧测试包，即可同时保留步兵和枪械。已有工坊、毛坯、配件与弹药使用兼容 ID 读入。已装配枪身保留磨损、余弹和配件，保存后使用 `beatjapgun:` 名称。客户端沿用此前设置的装弹键。0.2.0 原型手枪和步枪沿用之前的 C96、三八式转换，旧零件按原堆叠数转回矿锭。

### 验证发布包

从仓库根目录运行以下命令，构建 BeatjapGun 并用生成的 JAR 验证服务端玩法和客户端操作。

```powershell
.\dev.ps1 -p beatjapgun build
.\dev.ps1 -p beatjapgun/verification runGameTestServer
.\dev.ps1 -p beatjapgun/verification runClientCheck
```

单独安装的测试报告和截图在 `beatjapgun/verification/build/`。要验证与步兵模组一起安装，先运行 `.\dev.ps1 -p beatjap build`，再给上面两条测试命令加上 `-PwithBeatjap`。这组测试使用独立世界，结果在 `beatjapgun/verification/build/with-beatjap/`。
