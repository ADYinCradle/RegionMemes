# 兵器实体模型

每台车、飞机或火炮在 `tools/vehicles/<id>.py` 放一份 spec。以 `type97_chiha.py` 为例。

## 编写 spec

- 按实物比例换算，1 米 = 1 格 = 16 单位。原点在地面或轮胎接地点的中心，+Y 朝上，−Z 朝前，+X 为乘员右侧。
- `SPEC` 必填 `zh_cn`、`en_us`、`texture_size`（2 的幂）和整数 `seed`。可选 `texels_per_unit`（默认 1）、`preview_title`、`preview_subtitle`。
- `build(g)` 先调用 `g.bone("root")`，再用 `g.bone(name, pivot, parent=...)` 定义子骨骼。枢轴和长方体坐标都以整个模型为基准。
- `g.box(bone, name, (x0,y0,z0), (x1,y1,z1), material)` 添加长方体。每台少于 300 个。可传 `axis="x"`、`angle=角度`、`pivot=(x,y,z)`，省略枢轴时绕长方体中心转动。
- `paint(sample, rng)` 返回 RGB 整数三元组。可读取 `sample.cube.material`、`sample.face`、`sample.point` 和面内坐标 `sample.u`、`sample.v`，通过传入的 `rng` 生成可复现的细节。逐面 UV 各留 1 像素外扩边。
- 先在四视图核对轮廓和活动部件的位置，再加分色、接缝和磨损。贴图放不下时，可减少细部的贴图密度或增大画布。

## 骨骼约定

| 骨骼 | 部件与枢轴 |
| --- | --- |
| `root`、`hull` | 实体原点、主体。车体、机身或炮架主体挂在 `hull`。 |
| `turret`、`gun` | `turret` 枢轴在座圈中心，绕 Y 水平转。其子骨骼 `gun` 枢轴在炮耳，绕 X 俯仰。 |
| `track_l`、`track_r`、`wheel_*` | 左右履带和轮组。轮组单独建骨骼，枢轴在轮轴，例 `wheel_l_road_01`。 |
| `propeller`、`rudder`、`elevator` | 螺旋桨枢轴在桨毂，方向舵和升降舵枢轴在铰链。 |
| `aileron_l`、`aileron_r`、`gear_*` | 左右副翼及各起落架，枢轴在铰链或收放支点。 |
| `barrel`、`trail_*`、`shield` | 火炮炮身、炮架大架和防盾，枢轴对应各自支点。 |
| `hatch_*` | 舱盖骨骼，以铰链为枢轴，挂在所属车体或炮塔。 |

左右均按乘员面朝前方来定。按车型选用骨骼，编号和部件后缀使用小写字母、数字或下划线。

## 导出与预览

在仓库根目录使用 Python 3.10 和 Pillow 12，可省略 ID 批量导出所有 spec。

```powershell
python -I beatjapgun/tools/vehicle_assets.py type97_chiha --preview
```

- `src/main/resources/assets/beatjapgun/geo/vehicle/<id>.geo.json` 使用 Bedrock 1.12.0。导出按 Blockbench 的规则转换 X、旋转与顶底面 UV。 [Bedrock 格式](https://learn.microsoft.com/en-us/minecraft/creator/reference/content/visualreference/geometry.v1.12.0) · [Blockbench 编解码器](https://github.com/JannisX11/blockbench/blob/v5.2.4/js/formats/bedrock/bedrock.js)
- `tools/vehicles/out/<id>.bbmodel` 是带嵌入贴图的 Bedrock Entity 工程。请将持续维护的改动同步回 spec。
- `src/main/resources/assets/beatjapgun/textures/entity/vehicle/<id>.png` 与工程使用同一张贴图。生成时检查两份 JSON、骨骼、长方体数量和 UV。
- `--preview` 加出 `_preview/<id>.png`，含侧、前、顶和前方 45° 视图，侧视旁为两格高的士兵剪影。
- 生成的双语键 `entity.beatjapgun.<id>` 写入仓库根目录 `_lang_fragment.json`，由 PM 合并。
- 若运行时采用 GeckoLib 5，集成时需按该版本资源查找规则映射模型路径。 [GeckoLib 资源路径](https://wiki.geckolib.com/docs/geckolib5/making-models/placing-the-files/)

## 九七式早期型参考

- 封闭状态外形按 5.52 × 2.33 × 2.23 m 建模，早期识别特征参照同期记录和照片。 [尺寸表](https://www.wardrawings.be/WW2/Files/1-Vehicles/Axis/3-Japan/02-MediumTanks/Type97/Data/Chi-Ha.htm) · [同期识别手册](https://cgsc.contentdm.oclc.org/digital/api/collection/p4013coll8/id/4431/download#page=29) · [澳大利亚战争纪念馆 097335](https://www.awm.gov.au/collection/C75342)
- 涂装采用卡其、暗绿和棕色三色块，叠加弯曲的土黄色分割线，图案按早期样式重绘。 [美军 1942 年情报通报](https://www.m.lonesentry.com/manuals/japanese-warfare/camouflage.html) · [Tamiya 涂装图](https://cdn.simba-dickie-group.de/downloads/300035075/300035075_Japanese_Type97.pdf#page=6)
