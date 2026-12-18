# 物语快剪　Monogatari Cuts

[English](README.md) · **简体中文**

## 《化物语》原版快剪预览

**第 9 话** · 5.17 秒，17 张文字卡 · 含快速闪烁

![横竖换排逐渐加快，两个大字在中央交替闪过，一秒六张](assets/previews/quick-cut.gif)

[直接看 GIF](https://raw.githubusercontent.com/hanajd/monogatari-cuts/main/assets/previews/quick-cut.gif) · [完整 25 镜开场 · 15 秒](https://raw.githubusercontent.com/hanajd/monogatari-cuts/main/assets/previews/ep09-full.gif) · [单字连切](https://raw.githubusercontent.com/hanajd/monogatari-cuts/main/assets/previews/burst.gif) · [原片 MP4](assets/clips/EP09.mp4)

给能读 `SKILL.md`、执行本地命令的 Agent。输入一个主题或一段文字，制作高密度快剪片头、独立文字卡和无字动作间奏。默认只显示卡面原文，保留原有留白。需要中文字幕时，可选择外挂或烧录，字幕与字卡共用一条逐帧时间轴。

[Agent 入口](SKILL.md)　[剪辑手册](references/direction.md)　[分镜格式](references/format.md)　[镜长与字数](references/measurements.md)　[切片目录](assets/clips)　[静帧索引](references/stills.tsv)

## 更多原版切片

以下动图保留了原片的剪辑节奏。用这个 Skill，可以把自己的文字排进同一组切点。点击动图放大，点击话数查看原始切片。

| 横竖换排 | 长段与短句 | 两帧字形特写 |
|:---:|:---:|:---:|
| [![红白字卡在横排与竖排间交替](assets/previews/columns.gif)](assets/previews/columns.gif) | [![六行长文切入短句，最后铺开八行文字](assets/previews/density.gif)](assets/previews/density.gif) | [![两帧汉字特写把「次回」变成「最終回」](assets/previews/close-up.gif)](assets/previews/close-up.gif) |
| [第 13 话](assets/clips/EP13.mp4) · 5.84 秒 | [第 6 话](assets/clips/EP06.mp4) · 3.21 秒 | [第 14 话](assets/clips/EP14.mp4) · 1.50 秒 |

> 用 $monogatari-cuts 按第 13 话开头七镜的节奏排我的文案。横竖交替，第一张停 42 帧，逐步加快到第七张的 12 帧。保持无字幕。

## 接入 Agent

将整个仓库克隆到 Agent 的技能目录，保留目录名 `monogatari-cuts`。以 macOS 或 Linux 下的 Codex 用户目录为例，使用 Python 3.10 或更新版本。

```sh
git clone https://github.com/hanajd/monogatari-cuts.git ~/.codex/skills/monogatari-cuts
cd ~/.codex/skills/monogatari-cuts
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/library.py verify
```

机器需有中日文字体。Linux 可装 Noto Serif CJK 和 Noto Sans CJK，macOS 和 Windows 会尝试匹配系统字体。视频和抽帧需要带 libx264 的 FFmpeg 6 或更新版本，以及 ffprobe。只排版出图可以省略 FFmpeg。渲染不需要 API 密钥或在线服务。

新开一个 Agent 会话，直接使用下面任一条。其他支持本地命令的 Agent 可以把仓库放到工作区，先要求它读根目录的 [SKILL.md](SKILL.md)，用仓库的 `.venv` 解释器执行脚本。

> 用 $monogatari-cuts 把我的主题做成约 15 秒的日文快剪开场。对照 EP03 和 EP06，长段要有可回看的细节。请交付可改分镜、校样和无字幕 MP4。

> 用 $monogatari-cuts 给这段文字排两版卡面。先试竖排多列，再让两个词共用一个字。只出 PNG。

> 用 $monogatari-cuts 给这段副歌设计一次问答。先用文字提出误判，再让道具动作揭晓原因。无字镜清空字幕，回到正片后留足阅读时间。

## 在终端直接使用

```sh
# 先看镜长和字数，再生成带占位字的 25 镜分镜
python scripts/retime.py EP03
python scripts/retime.py EP03 --template -o plan.json
# 把 plan.json 里的占位字改成自己的稿子
python scripts/cut.py plan.json -o out/proof --stills-only
python scripts/cut.py plan.json -o out/film
```

打开校样检查断句和构图，再看 `out/film/film.mp4`。每次渲染使用新目录，避免覆盖旧版。默认无声，`--audio` 可接本地音轨。制作一张卡的最小 JSON、所有版式和动作接口见[分镜格式](references/format.md)。

## 字幕（可选）

默认不输出字幕或 SRT。即使旧分镜含有 `zh` 译文，也不会改变原文的位置或字号。需要中文翻译时，在对应镜头填写 `zh`，为校样和成片选择相同的模式。

| 参数 | 画面 | 另存 zh.srt |
|---|---|---|
| 省略或 `--subtitles off` | 保留卡面原文 | 否 |
| `--subtitles srt` | 与无字幕版相同 | 是 |
| `--subtitles burn` | 译文随对应卡面出现和消失 | 是 |

旧命令中的 `--no-burn` 仍等同于 `--subtitles srt`。要恢复旧版默认的烧录效果，请加 `--subtitles burn`。无字镜始终不显示字幕。

## 查看原始素材

| 多列与阶梯 | 单字与词条 | 文字构成图形 |
|:---:|:---:|:---:|
| [![原图 0052](assets/stills/0052.png)](assets/stills/0052.png) | [![原图 0221](assets/stills/0221.png)](assets/stills/0221.png) | [![原图 0266](assets/stills/0266.png)](assets/stills/0266.png) |

*上图均为《化物语》原始参考静帧。对应编号可在索引中查到原图来源。*

- [16 段切片](references/clips.tsv)共 5,907 帧。逐镜表有 477 个参考区间。EP01 和 EP15m 含动作，自动检测的边界可能有偏差。EP03 至 EP13 共享切点，句长和画面密度随内容变化。
- [14 张原始 PNG](assets/stills)覆盖 11 种字卡构图，其中 0001 至 0004 可连看逐字改写。[完整索引](references/stills.tsv)共 176 张，含 152 张字卡和 24 张对照图。静帧编号独立于切片镜号。
- 图鉴可逐帧查看、按镜号定位并筛选版式。原片仅供观察，渲染器只读取新分镜、字体和可选音频。

```sh
python scripts/library.py list
python scripts/library.py frame EP06 11 -o out/key.png
python scripts/library.py cards EP03 -o out/EP03
python scripts/catalog.py -o out/index.html
```

浏览器打开 `out/index.html`。要取全套 PNG，以下命令会从固定版本的上游仓库补齐其余原图，校验大小和 Git 对象哈希。完整图片目录约 266 MiB。网络中断后可再次执行，已有相同文件会跳过。补齐后用新文件名生成图鉴。

```sh
python scripts/library.py sync -o out/stills
python scripts/catalog.py -o out/full.html
python -m unittest discover -s tests
```

## 来源与使用

非官方研究与创作工具。参考切片取自《化物语》。独立静帧来自 [scillidan 的截图集](https://github.com/scillidan/asset_screenshot-bakemonogatari/tree/2b80b94196c7de1c228ea56cb57b6492525693e2/bakemonogatari)，沿用原编号。素材权利归各自权利人。仓库未授予第三方素材的再发布许可。制作新片请使用自己的文字和画面。
