# BeatjapGun

适用于 Minecraft Java 26.3、NeoForge 26.3.0.118 和 Java 25。

## 工坊与电网

BeatjapGun 可单独安装。与 Beatjap 一起安装后，还可以使用[个人加点](../beatjap/README.md#个人加点)中的四项联动效果。

### 接通第一台机器

1. 在木炭煤气发电机中放入木炭，用电缆连到铅酸蓄电池组。右键打开蓄电池组，查看储能是否上升。每组最多存 200000 FE。
2. 把机床接到同一条线路。供电充足时机床优先用电，断电时仍可使用燃料。电弧炉、插板压机、重型零件机和榨油精炼机需要供电。各机器的空槽提示会列出可放入的材料。
3. 远距离输电时，手持铜线圈依次右键两根接线柱。每段最多跨 16 格，每段连线或每格电缆每刻最多传输 512 FE。线路经过的区块卸载时传输会中断，重新加载后会自动恢复。

蓄电池组收到红石信号时只能充电。若界面显示「已损毁」，手持扳手对准机器长按使用键 2 秒即可修复。机器会保留库存和电量。

[工业配方](src/main/resources/data/beatjapgun/recipe/) · [机床加工](src/main/resources/data/beatjapgun/recipe/lathe/) · [电网实现](src/main/java/dev/beatjapgun/power/)

### 相邻机器和箱桶

**旧存档升级后，紧贴机器的箱子也会收到成品，合用的原料可能被机器取走。** 要隔开某个箱子，手持扳手右键机器贴着箱子的那一面，切到「关」。潜行右键可反向切换，从「进出」一次就能切到「关」。只想供料可改为「进料」，只想收成品可改为「出料」。兵工匠仍按原规则搬运，不受面设置限制。炼钢炉会从侧箱取煤作燃料。如果箱里的煤要留给兵工匠配料，请关闭该面，或把原料箱放到炉顶。

有物品槽的机器默认六面「进出」，炼钢炉默认上面进原料、侧面进燃料、下面出成品。两台机器贴在一起，上游优先把成品推给能用它的下游，不会主动从另一台机器抽料。机器也会从相邻箱子、木桶等储物方块补料。喂料漏斗按原版速度送入，机器不会向朝着自己的漏斗回填成品。红石暂停加工时仍能传物，损毁时双向停止。

服务端配置 `beatjapgun-io-server.toml` 默认每 `interval_ticks = 10` 刻，每台机器最多推出、补入各一组同种物品，每组不超过 `batch_limit = 64`、物品堆叠上限和接收余量。连续两次推出失败后，每 `blocked_ticks = 40` 刻重试一次（最短为正常间隔），成功后恢复正常速度。补料不受出料堵塞影响。

### [需求 REQ-001] 物品栏与工坊预览

工坊支持八种配件。物品栏和快捷栏使用立体模型，工坊使用 [SVG 线稿](src/main/resources/assets/beatjapgun/workshop/)。放入、取出或交换配件时，中央预览会立即更新。工坊还提供「镀层」和「洗回原厂」操作。洗回原厂不会返还材料。

## 压制与耳鸣

只有受到炮弹爆炸压制的玩家会听到耳鸣。机枪压制和普通原版爆炸不会触发。耳鸣使用「玩家」分类，主音量或该分类静音时，耳鸣和环境声衰减一并停用。界面和语音不衰减。

在 `beatjapgun-suppression-server.toml` 的 `[tinnitus]` 节设置 `enabled = false` 可关闭整套声音效果。下表列出未加点时的默认值，时间按每秒 20 刻计算。

| 爆炸压制 | 时长（4–200 刻） | 鸣响音量系数（0–0.25） | 环境声最大衰减比例（0–0.98） |
| --- | --- | --- | --- |
| 轻 | `light_ticks = 40`（2 秒） | `light_volume = 0.08` | `light_reduction = 0.55` |
| 重 | `heavy_ticks = 80`（4 秒） | `heavy_volume = 0.14` | `heavy_reduction = 0.94` |

某档的音量系数设为 0 可单独关闭该档。前 2 刻渐入，最后 65% 的时间内鸣响渐弱、环境声渐复。连续触发共用一个声道，较短的效果不会截断剩余时间更长的效果。

与 Beatjap 联用时，抗压制 1 至 4 点分别保留原时长、鸣响音量和衰减幅度的 75%、50%、25%、5%，耳鸣最短 4 刻。满级时免疫经头盔、遮挡降档后仍属轻档的所有压制，包括机枪。重档仍按原规则缩短反胃和失明。同刻混合来源按最重的有效爆炸决定声音，机枪只参与状态结算。

原始音由 `python -I beatjapgun/tools/tinnitus.py` 合成，生成脚本使用 NumPy 和 SoundFile，游戏只需随包的 Ogg 文件。

## 构建与安装

从整合包仓库根目录构建或启动开发客户端。

| 操作 | Windows | macOS / Linux |
| --- | --- | --- |
| 构建 | `.\gradlew.bat -p beatjapgun build` | `sh ./gradlew -p beatjapgun build` |
| 试玩 | `.\gradlew.bat -p beatjapgun runClient` | `sh ./gradlew -p beatjapgun runClient` |

把 `beatjapgun/build/libs/` 中本次构建的 `BeatjapGun-<版本>.jar` 放入实例的 `mods/`。联机时，客户端和服务端都安装相同版本。

旧版已装的瞄准镜、扩容弹匣、枪身磨损和余弹会随存档迁移。旧火焰弹符、毒性弹符和回声印记会从枪上移除。背包和箱子里散放的这三种旧配件分别转换为原数量的烈焰粉、蜘蛛眼和荧光墨囊。早期 `beatjap:` 保存的工坊、枪械和弹药继续兼容。0.2.0 原型手枪和步枪沿用原有的 C96、三八式转换，旧零件转回矿锭。

### 验证发布包

从仓库根目录运行以下命令，构建 BeatjapGun 并用生成的 JAR 验证服务端玩法和客户端操作。

```powershell
.\gradlew.bat -p beatjapgun build
.\gradlew.bat -p beatjapgun/verification runGameTestServer
.\gradlew.bat -p beatjapgun/verification runClientCheck
```

单独安装的测试报告和截图在 `beatjapgun/verification/build/`。要验证与步兵模组一起安装，先运行 `.\gradlew.bat -p beatjap build`，再给上面两条测试命令加上 `-PwithBeatjap`。这组测试使用独立世界，结果在 `beatjapgun/verification/build/with-beatjap/`。
