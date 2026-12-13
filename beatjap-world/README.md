# Beatjap World

Minecraft 26.3、NeoForge 26.3.0.118、Java 25。农村、县城和都市使用原版 jigsaw 与模板池。

- `src/main/resources/data/beatjap_world/` 包含三档结构、模板池、群系标签和生成的 `structure/` 模板。
- `src/main/resources/data/minecraft/` 覆盖 `minecraft:villages` 结构集和 `#minecraft:village` 结构标签。
- `tools/generate_templates.py` 是模板生成入口，种子为 `5023`。在这里改布局并重生成 NBT。
- `tools/structure_nbt.py` 提供 `Template(size)`、`block(pos, id, properties=..., nbt=...)`、`jigsaw(pos, orientation, name=..., target=..., pool=..., final_state=...)` 和 `write(path)`。坐标从零开始，未写入的格子保留地形，显式空气可清除方块。写出格式为 gzip NBT，`DataVersion=5023`。
- `verification/` 用发布 jar 运行独立 GameTest。`verification/dimension-probes/` 的两个测试数据包随专用服试验加载。

## 构建与验证

在仓库根目录执行。Windows 将 `./gradlew` 换成 `.\gradlew.bat`，使用本地约定的 Gradle 缓存、Java 25 和代理参数。

```sh
python -I beatjap-world/tools/generate_templates.py
./gradlew -p beatjap-world build --no-daemon
./gradlew -p beatjap-world/verification runGameTestServer --no-daemon
./gradlew -p beatjap-world/verification runServer -PdimensionProbe=dimension --no-daemon
./gradlew -p beatjap-world/verification runServer -PdimensionProbe=world_preset --no-daemon
```

GameTest 报告位于 `verification/build/gametest.xml`。专用服每次在 `verification/build/run-server/` 创建独立新档，绑定本地临时端口，探测完成后自行停服，任务上限为 5 分钟。每次运行的日志位于新档所在运行目录的 `logs/latest.log`。

## 试验结果

- **A · 维度覆盖**。GameTest 使用 `FLAT_ALL_DIMENSIONS` 世界预设。两个 `minecraft:normal` 专用服新档分别启用 `data/minecraft/dimension/the_nether.json` 和 `data/minecraft/worldgen/world_preset/normal.json`，两种路径都能单独覆盖下界。两份日志均记录 `source=FixedBiomeSource, biomes=[minecraft:basalt_deltas], replaced=true`。试验数据包位于验证工程，发布 jar 仅含主模组资源。
- **B · 单块城郭**。`beatjap_world_checks:settlement_generation` 验证 96×8×96 模板可加载并直接放置四角，按 `/place structure` 的生成与放置路径得到农村 7 件、县城 17 件拼图和 4 件门外范围、都市 49 件。县城增加了八区块引用范围检查。自然生成探针检查四个实体墙角和城心下方的 `beard_box` 地基密度。
- **自然分布抽样**。种子 `5023`，从主世界 `(0, 64, 0)` 执行 `/locate structure`，农村 407 格（368, -176），县城 352 格（16, -352）。都市改用路心定位后，同种子新档最近的都市在（272, -1760），原记录（-352, -1264）的新取样点属于河流群系。

## 当前占位配置

| 档位 | 间距 / 分离（区块） | 盐值 | 模板 |
| --- | --- | --- | --- |
| 农村 | 16 / 7 | 10387312（原版） | 9×9 打谷场，三条贴地土路通往两座农院和一座织院。大村用 13×13 打谷场，北口接修械所 |
| 县城 | 40 / 13 | 52273101 | 96×96 单块城郭，四门由四格宽十字街连通，沿街 16 处宅地 |
| 都市 | 80 / 16 | 52273102 | 32×32 十字街区，四向拼接，街宽四格吸收相邻街区的一格偏移 |

`minecraft:villages` 使用 `beatjap_world:dual_exclusion`，沿用原版随机分布与定位。农村避开县城 10 区块、都市 11 区块，县城仍避开都市 14 区块。原版按两轴区块坐标差的最大值判断，包含端点，负坐标分区向下取整。农村与都市按拼图半径取 ⌈(56 + 116) / 16⌉ = 11，故放行时至少一轴相隔 12 区块（192 格）。检查只看通过放置规则的候选点，群系等条件仍可能阻止实际生成。只影响新生成的结构，旧档已有重叠不会修补。

县城和都市采用 `#c:is_plains`。农村采用 `#c:is_plains`、`#c:is_taiga`，以及森林、繁花森林、桦木森林、原始桦木森林、热带草原、雪原、沙漠、稀疏丛林。群系筛选只约束结构起点的群系，实际坡度以及局部积水仍取决于地形。

新生成的农村在打谷场设村钟，每院生成两名无业成年村民。两座农院各有两张床和一个堆肥桶，织院有三张床和一台织布机。职业和床由村民自行认领。安装 `beatjapgun` 后，普通村和大村的入口权重为 3∶1，大村另有一名兵工匠。模板只在生成时放置居民。

农村布局在 `tools/rural.py`。改动后先运行 `python -I beatjap-world/tools/generate_templates.py`，再运行 `python -I beatjap-world/tools/arsenal_structures.py --no-preview` 同步大村打谷场。

新县城的城墙高出路面 4 格，父件留足 8 层容纳屋顶。两种入口均保留 `county_bank`，按接收端名称固定茶馆、当铺、四间单床民居、五间双床民居、北门内街的鼓楼、东门内街的县署和三座空院。安装 `beatjapgun` 后，路口的一座空院换成修械所，另有两名兵工匠。

`beatjap_world:county` 沿用原版拼图生成城内部分，再按旋转后的城郭边界给四门各留一件不参与地形整平的出口。仅在新区块自然生成时铺设。近岸铺门槛或台阶，临空时用石梁、边墩和护栏围出短平台。前方或侧面能落脚时留出通道，没有安全落点时封住外沿。水下用含水墙作墩，山体、水源和洞穴保留，附近流水仍可能漫过门槛。旧城不回填。

近岸和平台出口检查连续两排落脚点，相邻高度差不超过一格。每城根据基础地形高度预选一门。等地形生成后，`county/approach` 的 14×13 格须全部同高、下层有干燥实体承托、上方六格可清空，且街尾外四格同高可走。通过才放置四格宽关厢街、摊棚和长凳，否则按普通出口处理。每门最多跨 2×2 个区块，首个生成的区块在已有地形窗口内检查整片，结果随区块保存。其余区块沿用同一决定，模板及支撑只写当前区块。用 `python -I beatjap-world/tools/county_approach.py --no-preview` 可单独重生关厢。

两店和九户各生成一名无业成年村民，共 11 人、16 张床。茶馆木桶、后院炼药锅和当铺讲台可分别吸引渔夫、皮匠和图书管理员。联动修械所另有三个兵工匠工位和一个国军军需商工位。村民自行认领职业和床位，兵工匠实际人数可能超过初始的两名。

街道和住宅见 `tools/county.py`。在仓库根目录依次运行 `python -I beatjap-world/tools/generate_templates.py`、`python -I beatjap-world/tools/county_shops.py --no-preview`、`python -I beatjap-world/tools/county_drum.py --no-preview`、`python -I beatjap-world/tools/county_yamen.py --no-preview`、`python -I beatjap-world/tools/arsenal_structures.py --no-preview`，分别重生普通城郭和宅院、两店、鼓楼、县署、联动城郭。

## 都市

新都市由 `city/start` 放置一座海关钟楼。起始区块对准路心 `city/centre`，使旋转后的城边仍在原版八区块引用范围内。钟楼局部西侧接街角书店，其余三侧接有人里弄。邻块继续从 `city/blocks` 抽取无人里弄、有人里弄、书店，权重为 9∶2∶1。旧 `city/block` 保留供已有结构引用。

从旋转后包围盒西北角计，向东一块偏移 (32,−1)，向南偏移 (1,32)。四格宽主街在接缝处重合三格，拼图块替换为空气。城外不续路，陡坡上方仍可能有山体覆盖。

钟楼、书店和有人里弄各在首层生成一名无业成年人和一张床。柜台制图台、讲台、织布机和天井水锅都可由村民自行认领。无人里弄保留天井，不生成床或村民。首五块固定五户，外围每块有 1/4 概率带住户，49 块时平均 16 人，最多 49 人。人数只计生成时放入的居民。

种子 `5023` 的普通新档实测，两座都市各 49 块，钟楼、书店、里弄和包围盒均与旧规则一致。按平滑石头街面、上方三格无碰撞和流体，从钟楼沿四邻格检查路口。

| 都市起始区块 | 被排除的农村起点 | 人口 | 完整床（旧 → 新） | 可达路口（旧 → 新） | 非平滑石头路面（旧 → 新） |
| --- | --- | ---: | ---: | ---: | ---: |
| (17, −110) | (18, −106) | 20 | 19 → 20 | 47 → 49 | 184 → 0 |
| (167, 106) | (165, 98) | 22 | 22 → 22 | 49 → 49 | 15 → 11 |

第一座城南侧两处断路恢复通行，原床位 (298…299, 69, −1692) 有牧羊人睡下。第二座城北端四格缺口恢复，另有 5 格熔岩和 6 格石头。入夜后两城分别有 20、22 人睡下，复入后仍为原班居民，所有路口仍可达。部分街面上方有树叶，第一座城复入时北侧另有 9 格积水。远处农村 (23, −11) 仍可自然定位，有 7 件、6 人。

在仓库根目录运行 `python -I beatjap-world/tools/city_street.py --no-preview` 和 `python -I beatjap-world/tools/city_clock.py --no-preview` 可只重生都市模板。去掉 `--no-preview` 并传入 `--client-jar <26.3 客户端 jar 路径>` 可同时生成离线图。

## 数据规则

- **群系标签**。覆盖下界、末地时，新下界群系保留 `#minecraft:is_nether` 和 `#c:is_nether`，新末地群系保留 `#minecraft:is_end` 和 `#c:is_end`，供矿物生成规则匹配。
- **矿物**。所有矿物数据只引用 NeoForge `c:` 通用标签。禁止引入具体矿物模组依赖和自制矿石。
