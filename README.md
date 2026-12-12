# 漆黑的魅影 HUD

`pitch-black-phantom-hud` — 配合 mGBA 运行的只读信息面板，实时显示队伍与对手数据。

> **仅支持《口袋妖怪 漆黑的魅影 5.0EX+BW 修复版》。** 数据表绑定该改版重排后的物种 / 道具编号，换其他 ROM（含原版绿宝石）会显示错误数据。

不修改游戏、不写内存、不需要模拟器插件。

<img src="docs/screenshot-party.png" width="600" alt="队伍页">

## 功能

**队伍页**

- 六只宝可梦的等级、HP 进度条、属性徽章、性格、特性、携带道具
- 属性克制标记、星级推荐与「最优」特性标记
- 努力值合计与六项数值、个体值、种族值

**对手窗口**（独立置顶，可在设置页开关）

- 等级、HP、属性、特性、弱点与抵抗
- 携带道具、可掉落道具、击败可获得的努力值
- 我方队首四招对它的伤害区间与克制倍率

**速查页**

- 296 条野生宝可梦：星级、属性、努力值、出现地点、推荐培养、种族值上限
- 关键字搜索 + 属性 / 努力值 / 星级 / 地点筛选

**设置页**

- 模拟器路径、对手窗口开关、HUD 宽高

<img src="docs/screenshot-dex.png" width="600" alt="速查页">

## 使用

1. 启动 mGBA 并载入游戏存档
2. 运行 `HUD.exe`（或 `Start HUD.bat`）
3. 拖动顶部标题栏移动窗口，`✕` 关闭

窗口位置与尺寸保存在同目录 `hud.ini`。

| 配置项 | 说明 |
|---|---|
| `emulator` | mGBA 可执行文件路径，留空则按进程名查找 |
| `showEnemy` | 是否显示对手窗口 |
| `mainX` / `mainY` | 主窗口位置 |
| `mainW` / `mainH` | 主窗口宽高（默认 720×720） |
| `enemyX` / `enemyY` | 对手窗口位置 |

## 从源码构建

需要 Windows、Python 3、.NET Framework 4（自带 `csc.exe`）。

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1 -Version 1.0.0
```

```
data/*.json → prep_v2_payload.py → payload_v2.json
            → gen_v2.py → src/HUD2.cs
            → csc.exe → dist/HUD.exe + 发布 zip
```

## 免责声明

仅读取本人运行中的游戏数据用于显示，不含游戏本体与素材，不提供下载。与任天堂 / The Pokémon Company / 改版作者无关联。

## 许可

代码以 [MIT](LICENSE) 发布。`data/` 数据表来源见 [data/README.md](data/README.md)。
