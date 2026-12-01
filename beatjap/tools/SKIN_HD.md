# 士兵皮肤 128×128 画法

在工作树根目录用 Python 3.10 和 Pillow 12 运行。

- `python -I beatjap/tools/skin_assets.py --pilot` 原路径生成三张 128×128 样板，并在 `_preview/` 生成近、远对照图。
- `python -I beatjap/tools/skin_assets.py --camp gong --unit balu_captain --scale 2 --preview` 将单件 128×128 图和预览写到 `_compare/skin_hd/128/`。省略 `--unit` 可生成整个阵营。
- `--scale 1` 生成原画法的 64×64 对照，写到 `_compare/skin_hd/64/`。省略 `--scale` 时写入资源目录，三套样板使用 128×128，其余使用 64×64。

## 零件

零件位于 `skin_hd.py`。通过 `parts["body"]["front"]` 取得一个面。坐标相对于当前 UV 面左上角，单位是 64 版的纹素。128 版的一个像素是 0.5 单位。颜色参数使用六位十六进制。

- 五官与头饰用 `paint_face`、`paint_head`、`paint_field_cap`、`paint_helmet`。用肤色、发色和眉形区分角色，保留原版眉眼位置。
- 衣物用 `paint_tunic`、`pocket`、`button`、`rank_style`、`rank_tabs`、`radial_mark`。布面用 `Panel.fabric` 的平涂与两档明暗，纹理集中在缝边。
- 装具用 `paint_belt`、`buckle`、`strap`、`shoulder_strap`、`ammo_pouch`、`grenade`、`paint_stock_holster`、`binoculars`、`map_case`、`paint_field_pack`。
- 四肢用 `paint_arm`、`paint_legs`、`paint_puttees`、`paint_boot`。臂章用 `paint_armband`，外侧字样以每行 8 像素、最多 14 行的 `.` / `#` 点阵绘制。

## 阵营 spec

`tools/skins/<camp>.py` 的 `SKINS` 条目沿用 `cloth`、`skin`、`cap`、`pockets`、`belt`、`puttees` 等字段。三套样板的装备组合可参考 `HD_KITS`。特殊衣物和未重绘的装备可从 64 版继承。

需要自定义的单位可加 `hd_details=add_details`。回调仅用于高分辨率，在基础部件之后绘制。普通制服的回调可接管旧 `kit` / `back_gear` / `holster` / `binoculars`，需在回调中把该单位要求的装备画齐。

```python
def add_details(parts, spec, hd):
    body = parts["body"]
    hd.ammo_pouch(body["front"], 0.5, 7.5, 2.5, 3)
    hd.paint_armband(parts["left_sleeve"], hd.BALU_GLYPH, spec.armband_ink)

# 在对应 SKINS 条目的 dict(...) 中加 hd_details=add_details
```

## 阵营切换到 128

不改 `skin_assets.py` 的 `PILOT`。在 `tools/skins/<camp>_hd*.py` 里写 `HD = {"unit_id": add_details 或 None}`：
- 列出的单位在省略 `--scale` 时写成 128×128；回调非 None 时替换该单位的 `hd_details`。
- 一个阵营可以有多个模块（如 `gong_hd_balu.py`、`gong_hd_local.py`），同一单位只能被一个模块认领。
- 阵营专用零件也放在自己的 `_hd` 模块里。用 `python -I beatjap/tools/skin_assets.py --camp <camp> --preview` 只重建本阵营。
