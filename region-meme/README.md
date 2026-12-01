# RegionMeme 地区梗框架

地区由世界数据包注册表同步给客户端。服务器从 `#minecraft:village` 识别村落，玩家进入村庄水平边界外 20 格以内后，服务器从已加载区块的结构引用找到结构起点并登记。村庄记录按维度保存，ID 由结构 ID 和起点区块组成。村民籍贯跟随实体存档，外地籍标记按首次登记时的村子地区计算。客户端配置 `regional_memes-memes-client.toml` 的 `villager_origins` 可设为 `MIGRANTS`、`ALL` 或 `OFF`。

服务端 `regional_memes-memes-server.toml` 的 `enabled = false` 关闭规则及装饰器。要关掉个别条目，在 `disabled_ids` 加入完整 ID，例如 `["regional_memes:r06", "mypack:road_posts"]`。村庄档案和籍贯仍可查询。规则、装饰器和档位表按数据包优先级重新加载。地区属于世界注册表，修改后需要重新打开世界。

## 地区

在 `data/<ns>/regional_memes/region/<id>.json` 写入地区。以下是 `regional_memes:beijing` 的简化示例。

```json
{
  "name": "region.regional_memes.beijing",
  "group": "region.regional_memes.group.north",
  "villager_prefix": "region.regional_memes.beijing.villager",
  "placement": {"biome_tags": ["regional_memes:plains"], "tiers": ["rural", "county"], "weight": 22},
  "village_names": ["region.regional_memes.beijing.village.1"],
  "neighbors": [{"region": "regional_memes:hebei", "chunks": 48}]
}
```

- `placement.biome_tags` 取任一匹配的群系标签，填写标签 ID（无 `#`）。`tiers` 取 `rural`、`county`、`city`。省略或留空表示不限。权重默认 1。
- `placement.require_biome: true` 让群系标签在回退抽签中也生效。手动改地区及已保存地区仍按存档处理。
- `data/<结构命名空间>/regional_memes/village_tier/<结构路径>.json` 写 `{"tier":"county"}`。未映射的带村庄标签的结构一律按农村处理。改档位表影响后续登记的村庄。
- 地区抽签用世界种子、维度、结构 ID 与起点区块。邻接读取种子推演出的周边有效结构起点，使用这些起点独立抽出的基础地区，按最近匹配结果优先。目标地区须满足当前村的群系与档位。基础地区配置了生效中的邻接时，村庄保留基础地区，可作为周边村庄的邻接起点。无匹配时回退到同档位地区的加权池，再回退到全地区。已登记村庄保留存档中的分配。
- 每处来源地可写 `migrants` 数组。条目例如 `{"chance":0.12,"destinations":["regional_memes:shanghai"],"tiers":["city"]}`，也可用 `professions` 限定初次登记时的职业。每个来源地取第一条匹配规则，按地区 ID 顺序占用概率区间，剩余概率为本地籍。
- `neighbors` 和 `migrants` 的条目可加 `meme` 指向梗 ID，以共享服务端开关。开关影响后续分配，已登记记录保留。
- 外地籍条目可用 `rule` 绑定梗开关，并用 `roles` 提供一组语言键。角色按村民 UUID 固定分配，显示在已有籍贯标签上。
- `name`、`group`、`villager_prefix`、`village_names` 使用语言键。在对应的 `assets/<ns>/lang/zh_cn.json` 与 `en_us.json` 添加文案。

## 梗规则

`data/<ns>/regional_memes/meme/<id>.json` 可以直接写一个步骤，也可以用 `{"steps":[…]}` 组合多个步骤。配置开关、村庄状态和有效村民对按文件 ID 共享。

```json
{
  "regions": ["regional_memes:beijing"],
  "trigger": "trade_open",
  "when": {"type": "not", "condition": {"type": "residence", "days": 3}},
  "effects": [
    {"type": "say", "lines": ["meme.regional_memes.r06.1"]},
    {"type": "price", "multiplier": 1.5}
  ]
}
```

`regions` 和 `tiers` 筛选村落，`origins` 和 `other_origins` 筛选主说话者和另一位村民的籍贯，`professions` 筛选主说话者的职业 ID。空或省略表示不限。`range` 默认 8 格，一般允许 1–48 格，近村采样和自然生成检查允许 0–50 格。`near` 可设 `speaker_required: false`，在步骤没有村民筛选条件时直接处理玩家。`near` 和 `villager_pair` 可用 `margin` 把村民检测扩大到村界外 0 到 32 格。

`adult: true` 将主说话者限定为成年村民。`enter_village` 步骤可加 `inside: true`，让事件在穿过实际村庄边界时触发。

`cooldown` 以 tick 计，`scope` 可设为 `village`、`player`（默认）、`villager` 或无顺序的 `pair`。`global_player` 和 `global_villager` 把冷却和记忆保存到对应实体的数据，跨村、跨维度保留，玩家数据可跨重生。`once` 取同样的作用域，首次符合条件后保存标记。调整有状态步骤时保留其数组位置，以继续使用之前的首次标记和每日记录。

| 触发 `trigger` | 发生时机 |
| --- | --- |
| `enter_village` / `near` | 首次进入村庄检测范围 / 留在附近时每秒检查，可设冷却 |
| `inside_village` | 每秒检查村界内的玩家，上下文没有村民 |
| `look` | 准星连续停在同一名可见村民身上，到达 `look_ticks`（默认 40）时触发 |
| `interact` | 玩家主手右键村民，未交易的村民也可响应 |
| `trade_open` / `trade_complete` | 准备打开交易 / 原版扣除付款并确认一次成交 |
| `trade_result` / `restock` | 交易结果槽组装 / 村民补货检查。适用于可重复求值的结果、补货规则 |
| `trade_offers` / `trade_select` | 组装额外报价 / 玩家选中交易行。前者可重复求值，只接受 `add_trade` |
| `sprint_past` | 疾跑的生物或骑马的玩家经过村民，同一对实体持续接近期间只检查一次 |
| `entity_near_village` | 指定 `entities` 实体类型 ID，每秒采样一次，`range` 是离村庄水平边界的距离，允许 0–50 格 |
| `natural_spawn` | 指定 `entities` 实体类型 ID，在同样的水平距离内检查自然生成。区块初次生成的生物在服务器开始处理实体后检查 |
| `daily` / `snow` | 玩家在村附近时每个世界日检查一次 / 村中心降雪时每场检查一次 |
| `village_tick` | 有玩家在村附近时，每村每秒在装饰器执行后检查一次。指定 `speaker_required: true`、籍贯、成年或职业筛选时从村中心附近选一名村民 |
| `break_block` | 村内玩家确实挖走方块后检查 |
| `place_block` / `interact_block` | 玩家在村内成功放置 / 主手右键方块。多格放置逐格检查；右键命中规则会接管交互 |
| `villager_pair` | 村内两名村民进入彼此的 `range`。规则可保存配对供后续右键访问 |
| `villager_tick` | 每 40 tick 检查正在 tick 且位于已登记村庄内的村民，各村民错开执行。上下文没有玩家 |
| `job_site` | 候选工作站及已有工作站检查。上下文含工作站的位置和方块，需要可重复求值 |

| 条件 `when.type` | 参数 |
| --- | --- |
| `all` / `any` / `not` | `conditions` 数组 / `condition` 子条件 |
| `chance` | `chance` 为 0 到 1 |
| `armor` | `items` 可混用物品 ID 和 `#标签`，`pieces` 缺省为 4 |
| `held_item` | `items`，`hand` 可设 `main`、`off`、`either` |
| `survival_player` | 触发者是存活的玩家，且处于生存或冒险模式 |
| `holding_item` | 触发玩家主手有物品 |
| `profession` | `ids`，匹配主说话者当前的职业 ID，也支持世界类规则中的字段 `professions` |
| `day_cycle` | 以世界首日为第 0 日。日数除以 `period` 的余数为 `offset` 时匹配 |
| `residence` | `days`。重生点须在本村，且玩家累计在本村待够每日 24000 tick |
| `respawn_region` | `regions`。匹配玩家重生点所在村的地区 |
| `available_villager` | 玩家在村内且未打开菜单，村民成年、可见、未睡觉或交易。`fraction` 按 UUID 稳定筛选一部分村民，默认 1 |
| `broken_block` / `trade_result` | `blocks` 或 `items`，分别匹配挖掉的方块或原报价的产物；原报价还可用 `name` 匹配物品名称的语言键 |
| `block` | `blocks` 匹配上下文方块，例如 `job_site` 提供的工作站 |
| `placed_block` / `clicked_block` | `blocks` 匹配放置或右键的方块 |
| `trade_cost` / `completed_result` | `items` 分别匹配报价任一付款格或已成交的实际产物 |
| `health_below` / `time` | 生存玩家的生命值严格低于最大值的 `fraction` / 世界日内的 tick 处于闭区间 `start` 至 `end`，支持跨午夜 |
| `remembered` / `active_pair` | 读取指定 `key` 和 `scope` 的记忆 / 正在与另一人配对 |
| 首次 | 在步骤上用 `once` 指定首次的作用域 |

| 效果 `effects[].type` | 参数 |
| --- | --- |
| `say` / `private_message` | `lines` 随机选一句语言键，冒字 `ticks` 默认 60。署名聊天发给 32 格内玩家，私聊只发给触发者 |
| `say_sequence` | 按顺序冒字，`ticks` 为每句间隔。同村民的同一规则再次触发时替换余下台词 |
| `trade_dialogue` | `trade_open` 时按顺序播完 `lines` 后开界面，`ticks` 为每句间隔，默认 40。走开会中断 |
| `trade_event_line` | 在 `trade_open` 的对话队列里追加一句。把近期事件 `event` 的名字传给语言键 `line`，没有记录时使用 `fallback`。默认显示 40 tick |
| `player_chat` | 将语言键 `line` 作为系统消息，以触发玩家署名发给 32 格内的玩家 |
| `price` | `trade_open` 时用 `multiplier` 乘第一格付款的原版实际价格，向上取整并受堆叠上限约束 |
| `add_offer` | `trade_open` 给当前会话追加固定价报价。设 `cost` 付款物品、`price` 数量、`item` 产物、`uses` 会话库存，可用 `name` 设置产物名称语言键 |
| `deny_trade` / `no_restock` | 拒绝交易可在 `trade_open` 加 `results` 筛选禁售产物，或用 `ticks` 对触发玩家限时拒绝。停补货使用 `restock` |
| `replace_result` | `trade_result` 时设 `item`、`count`、`chance`。替换显示在结果槽，当前报价与使用次数的抽签结果保持稳定 |
| `add_trade` | `trade_offers` 时设商品 `item`。可设 `fallback_item`、`count`（默认 1）、`payment`（默认绿宝石）、`price`（默认 1）和 `daily_uses`（默认 8）。若两个商品 ID 都找不到则跳过；额外报价按村民和世界日记录用量 |
| `only_accept_payment` | `trade_open` 时以 `items` 限定每个付款槽允许的物品，可用 `line` 在有报价被过滤时播一句台词 |
| `village_fog` | `inside_village` 时同步客户端雾效。雾效按当前相机所在维度和村庄边界判断 |
| `deny_spawn` | 用在 `natural_spawn` 步骤，阻止本次自然生成 |
| `give_item` / `take_item` / `take_emeralds` | 数量 `count`，给出用 `item`，收取物品用 `items` |
| `lock_door` | 在 `radius` 内找最近的门，关闭并阻止玩家、AI 和红石在 `ticks` 内开门 |
| `set_block` / `remove_block` | 在触发位置加 `x`、`y`、`z` 偏移，放置用 `block` |
| `spawn_villager` / `remove_villager` | 刷出位置可偏移，移走使用目标选择 |
| `fight_player` | 村民用游戏伤害追打触发者，至半血或到达 `ticks` 即停。可设 `damage_type` 指定伤害类型，或用 `finish_line` 设置半血时的收手台词 |
| `follow_player` | 村民跟着触发玩家依次说出 `lines`，每句显示 `ticks`（默认 40） |
| `deny_job_site` | 在 `job_site` 禁用符合条件的工作站，已领用的站点会释放 |
| `activate_pair` / `angry` / `jostle` / `face_player` | 保存配对 `ticks` / 愤怒粒子 / 互顶 / 转向玩家 |
| `walk_away` | 向配对村民或玩家的反方向选一个近处落点，走开，可设寻路记忆的 `ticks` |
| `remember` | 保存 `key` 和 `scope`，设 `clear: true` 可清除 |

有村民目标的效果可以填 `target` 为 `speaker`（默认）、`other` 或 `both`。特殊效果写 `{"special":"regional_memes:example"}`，再从 Java 调用 `Meme.registerSpecial(Identifier, Consumer<Meme.Context>)` 注册。上下文包含服务器世界、村庄、玩家、两名村民、位置、方块和原报价。方块可以来自挖掘、放置、右键或工作站检查。根据触发类型，实体、方块或报价可能为空。村庄自定义状态可通过 `Village.state(Identifier)` 读取副本并调用 `Village.setState(Identifier, CompoundTag)` 保存。建议特殊效果用独立键，规则引擎用文件 ID 存放自己的状态。

同包的 `Meme.registerConfigured` 在重载时把特殊效果的 JSON 参数解码成处理器，`Meme.registerCondition` 提供 `when.special` 谓词。成交上下文可用 `completedResult()` 读取本次实际领取的产物。

处理 `interact` 的特殊效果可以调用 `Context.consumeInteraction()`，使这次右键在效果处理结束后停止。

`Context.actor()` 也提供疾跑、近村采样和生成检查中的非玩家实体。这些触发可用 `entities` 按实体类型筛选，`scope: "player"` 按触发者 UUID 记录状态。近村采样和生成检查没有关联村民，发现村庄时只读取已加载区块。

`regional_memes:offer_interaction` 可向触发者限时提出一次互动，参数包括 `item`、`ticks`、`speech_ticks` 和语言键 `line`、`prompt`、`accepted`、`declined`、`result`。右键接受并领取物品，潜行右键谢绝。可用 `once: global_villager` 和 `scope: global_player` 分别控制村民次数和玩家冷却。

### 交易挂钩

26.3 的 `Villager.updateTrades` 根据职业和等级读取 `villager_trade`，为村民生成原版报价。`Villager.startTrading` 先定价再开界面，框架在入口判定拒绝或排队播对话，在开界面时将原版报价包装成当前玩家的 `MerchantMenu` 报价。原版折扣、付款验证、库存使用次数、经验和交易统计沿用原版处理。补货或职业升级刷新时，`Villager.updateSpecialPrices` 的报价数据包使用同一份会话报价。停补货拦在 `shouldRestock`、`restock` 和离线需求补算 `catchUpDemand`。

`MerchantContainer.updateSellItem` 在组装结果槽时应用概率替换，因此普通点击和 Shift 点击领取同一份结果。`MerchantResultSlot.onTake` 成功付款后调用 `Merchant.notifyTrade`，以此触发成交效果。上海禁售只过滤当前玩家会话中的报价，村民存档仍保留原报价。广东老火汤的追加报价在换日时失效，已售数量按村民和世界日保存。

## 村庄装饰器

在 `data/<ns>/regional_memes/decoration/<id>.json` 配置装饰器。下面示例会在对应村庄的土路上以 12 格间隔尝试放一个原版方块。

```json
{
  "regions": ["regional_memes:henan"],
  "tiers": ["county"],
  "type": "road_block",
  "roads": ["minecraft:dirt_path"],
  "block": "minecraft:cobblestone_wall",
  "interval": 12
}
```

- `replace` 匹配 `from` 列表，自地表至 `depth` 格深处替换为 `block`。选择器支持 `#方块标签`，`chance` 可用于稀疏替换。
- `road_block`、`road_template`、`road_pit` 在显露的路面按 `interval` 取点，`jitter` 可为每段加随机偏移。默认路面是土径。模板用 `template` 填结构资源 ID；挖坑用 `depth` 控制深度，可用 `rim` 指定路面坑口的八格围边。在宽阔连片的铺面上，`plaza_cross: true` 沿村中心的两条轴线布设带围边的坑。
- `wall_replace` 在有外露侧面的墙上把 `from` 换成 `block`。 `wall_attachment` 寻找临地的外墙面，每区块选一处贴上 `block`，有水平朝向的方块会面向墙外，可用 `width` 要求连续的支撑面。两者用 `depth` 限定从表面往下找墙的范围。
- 装饰器支持 `{"steps":[…]}`，子步骤共用数据 ID 的开关，各自保存进度。 `protect_placed: true` 会避开该村使用 `regional_memes:protect_placement` 特殊效果记下的玩家放置位置。
- `template` 可在村中心加偏移放模板，设 `edge: true` 则在边界外寻找平缓的裸露地面，只放一次并记录模板原点和尺寸。模板缺失时可用 `fallback_template` 指定备用资源。`random_block` 可用 `chance` 散放 `block`。上述放置支持 `x/y/z`。
- `road_block` 和 `random_block` 可加 `ground`，要求目标格下方匹配至少一个方块 ID 或 `#标签`。
- 默认每村每区块执行一次，`daily: true` 按世界日清除该日进度。服务器只处理已加载区块，模板所覆盖的区块及边缘须先加载。装饰动作按村庄、数据 ID、子步骤和区块保存进度。
- `type: special` 用 `special` 选择由 `Decoration.registerSpecial` 注册的村级装饰器。装饰器确认成功后按村保存进度。上海苏北棚区、北京检查站和海南芒果院用这一入口。两座地面结构和陕西汉墓优先使用可用的 `beatjap_world:humor/…` 模板。有安全落点时可用原版方块拼出占位结构。

## 交易梗

- `r01` 的货箱只替换用绿宝石支付的成交结果。村民在下一个世界日、其本人和工作点加载后换人。
- `r05` 的规则与装饰器共用一个开关。厂房已有正式模板时优先使用，备用模板只用原版方块。每厂可投资一次。
- `r10` 的账单总额包含标价。先扣余下的绿宝石，每缺一整只的价格再扣一件随身物品，保留盔甲、副手、当前手持与大虾。购买后两分钟内可找渔夫 32 格内能到场的铁傀儡。
- `r16` 的牧师就诊按玩家和村庄冷却一天。独立开关 `r16_fujian_travel` 每村每晚有一次抽签机会，目的地使用本维度已登记的沿海村庄，待到达日且有人接近时恢复村民。

## 调试与 Java 接口

OP 可用 `/regional_memes village` 查看脚下村庄，`/regional_memes village list` 列出本维度记录，`/regional_memes village set regional_memes:beijing` 修改地区及村名。已登记的村民保留籍贯。`/regional_memes meme trigger regional_memes:r06` 调试一个规则，检查条件并执行第一个可用步骤。交易类步骤用最近村民的首个报价作预览。挖掘类条件仍需挖掘事件提供方块。

对外调用入口为 `dev.regionalmemes.RegionalMemes`。

```java
static Optional<Village> villageAt(ServerLevel level, BlockPos pos)
static Optional<Identifier> regionOf(Villager villager)
static Optional<Region> region(HolderLookup.Provider registries, Identifier id)
static void recordRecentEvent(ServerLevel level, Identifier event, String name)
```

`villageAt` 使用村庄的水平投影，也可查询村庄下方的方块。`Village.name()` 返回可本地化的村名，另有 `id()`、`region()`、`tier()`、`center()`、`bounds()` 和 `registeredAt()`。`regionOf` 在服务器查询时可为位于已登记村庄中的村民补写籍贯，客户端查询返回同步数据。

服务器线程调用 `recordRecentEvent` 后，事件名字随主世界存档，传空字符串可以清除记录。北京形势分析读取 `regional_memes:japanese_attack`，值为最近一次进攻的地名。

三条内置样板的中文台词来自批准稿。北京住满三个游戏日后，现有折扣继续生效。上海都市的顾客若穿全套铁甲、钻石甲、下界合金甲或这三档的混搭，并且手里没有泥土、小麦或锄头，可按原价交易。手持金或钻石物品会在换装后收到「先生」台词。武汉配对持续 160 tick，拉架后由两名村民分别对该玩家拒绝交易 24000 tick，期间拒绝记录跟随村民存档。
