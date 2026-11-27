# BeatjapMusic

适用于 Minecraft Java 26.3、NeoForge 26.3.0.118 和 Java 25 的独立模组。收录《习近平谈治国理政》官方中文版有声书第一至第五卷，每卷选取 5 篇，共 25 张唱片，合计约 58 分钟。每张唱片对应官方播放器中的一条完整录音，保留原目录编号。不同卷使用不同颜色的盘标。

## 安装和播放

1. 把 `build/libs/BeatjapMusic-0.2.0.jar` 放进 NeoForge 实例的 `mods` 目录。联机时，服务端和客户端都安装同一版本。
2. 在创造物品栏「工具与实用物品」分类中取得唱片，右键放入原版唱片机。也可以用 `/give @s governance_records:music_disc_volume_01_track_034` 取得第一卷第 034 张唱片。
3. 音频随模组打包，播放时可离线使用。音量由游戏的「唱片机／音符盒」音量滑块控制。

## 可选抗战背景音乐

默认关闭。进入世界后，输入 `/governancebgm ` 并按 Tab 选择曲目。背景音乐在本机循环播放，音量使用游戏的「音乐」滑块。输入 `/governancebgm off` 或离开世界即停止。

| 曲目 | 历史关联 | 命令中的曲目 ID |
| --- | --- | --- |
| 十九路军 | 国民革命军第十九路军与一·二八淞沪抗战 | `nineteenth_route_army` |
| 大刀进行曲 | 献给国民革命军第二十九军大刀队，后为各地抗日军民传唱 | `broadsword_march` |
| 保卫黄河 | 延安首演的《黄河大合唱》选段 | `defend_yellow_river` |
| 新四军东进曲 | 任光为新四军创作 | `new_fourth_army_eastward` |

四首背景音乐均为根据曲谱制作的器乐版。谱源和曲目背景见模组内的 `BGM-SOURCES.md`。

## 构建

从上级项目目录运行以下命令，需要 JDK 25。Windows 用 `.\gradlew.bat -p governance-records build`。macOS 和 Linux 用 `sh ./gradlew -p governance-records build`。

音频和物品资源位于 `src/main/generated`。如需重新生成，从上级目录运行以下命令，需要 Python 3.10 及以上版本和带 libvorbis 的 FFmpeg。

```text
python governance-records/tools/build_disc_assets.py governance-records/tools/selected_tracks.json
```

`tools/catalog.json` 保存官方第一至第五卷目录。传入该目录可以生成全目录版本，包含 473 条录音，约 93 小时。生成会替换 `src/main/generated`，结束后重新构建模组。

重新渲染背景音乐可从上级目录运行 `python governance-records/tools/build_bgm_assets.py`，需要同样的 Python 和 FFmpeg 环境。

## 播音来源

全部录音来自共产党员网《习近平谈治国理政》有声书。各篇标题和来源见模组内的 `AUDIO-SOURCES.md`。共产党员网的转载说明要求准确转载、注明信息来源及非商业使用。 [转载说明](https://www.12371.cn/gjgx/)
