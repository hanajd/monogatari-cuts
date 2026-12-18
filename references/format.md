# 分镜与渲染

## 一张卡就能开始

保存为 UTF-8 的 `plan.json`，把占位文字改成自己的稿子。每镜都有 `kind`、`palette` 和正整数 `frames`。文字镜须填 `text`，可选 `zh`。片名元数据 `title` 不会自动生成标题镜。

```json
{
  "fps": "24000/1001",
  "shots": [
    {"kind":"v", "palette":"paper", "frames":48, "text":"右列|左列"}
  ]
}
```

所有换行用半角 `|`，按意群手动断行。日文由上往下、从右到左分列。长音和括号随竖排旋转。如需字幕，在相应镜头中加入 `"zh":"逐卡译文"` 并选择下方的字幕模式。中文译文最多两行，超过 30 字时默认在烧录画面内尝试折行。SRT 沿用手动断行。若关心二者换行一致，请自己填入分隔符。译文过长时先精炼，避免在数字、姓名和术语中间断开。原稿为中文时通常不用再加 `zh`。

## 镜头字典

| kind | text 与可选字段 | 怎么用 |
|---|---|---|
| h | 一行或多行 | 横排，段落共用左边界 |
| v | 一列或多列 | 竖排，列顶平齐 |
| step | 多列 | 由右向左逐列降低起点 |
| word | 单行，可加 ruby、note | 中心大字，读音和编号排在下方 |
| aside | 单行 | 小字落在右下区域 |
| title | 单行，可加 note、ruby | 上方眉题，中间片名，下方副题 |
| build | 单行 | 连续几卡保持字号，左端固定，逐次增删文字 |
| file | 1 至 7 行，可加 note | 表头与逐项编号 |
| mask | 单行，半角下划线占缺字位置 | 遮一字再于下一镜揭开 |
| cross | 横词和竖词以 `&#124;` 分开 | 两词字数均为奇数，中心共享同一个字 |
| split | 两个单字以 `&#124;` 分开，可加 note | 两字错位，一道横线分隔 |
| blank | 不填文字 | 纯色间隔 |
| clock / watch | 不填文字 | 站钟从 11 点 59 分跳至 12 点，腕表停在前一分钟，表面反光移动 |
| punch / train | 不填文字 | 车票滑入、打孔、纸屑落下。列车关门驶离 |

`size` 为主字在 1920 × 1080 母版上的目标像素字号，通常为 32 至 360。排不下会缩小或报错。`h`、`v`、`step` 可设置 `index: false` 关闭汉字旁的连续小序号，或用 `tracking` 调字距，0 至 1，单位为字号，默认 0.17。编号按之前所有主文中的汉字累计。竖排中的长串英文和数字宜换成短旁注或横排。字体没有对应字形时会列出 Unicode 编号。

**配色**　可用成对的底色与反白色板 red / paper、blue / mist、gold / honey、coral / shell、leaf / sprout、rose / blush、stone / chalk、aqua / ice。另有 ink 和 ivory。色相分组取自切片，部分明度、前景色按字幕可读性调整。动作镜头先用 ivory。色板定义见 [letterpress.py](../scripts/letterpress.py)。

## 节奏与输出

以下命令均在工具根目录执行。分镜与输出可使用绝对路径。每次选择新的输出位置。

```sh
python scripts/retime.py
python scripts/retime.py EP06
python scripts/retime.py EP06 --template -o plan.json
# 编辑 plan.json，用新文案换掉所有占位，再检查排版
python scripts/cut.py plan.json -o out/proof --stills-only
python scripts/cut.py plan.json -o out/master
```

- `--template` 适用于 EP02 至 EP13，给出帧数、横竖方向、已知行列数和近似配色。原署名位置默认留成纯色。若有同镜数的成稿，用 `python scripts/retime.py EP03 draft.json -o timed.json` 只替换帧率和镜长，保留文案、版式和配色。
- 连续多个文件按顺序拼接，如 `python scripts/cut.py intro.json bridge.json -o out/full --fps 30 --width 1280`。默认采用首个文件帧率，支持 1 至 120。输入时间按各自帧率计算，累加后在输出时间轴上统一取整。宽度须为 320 至 3840 内的 32 的倍数，固定 16∶9。
- `--seconds 12.5` 等比重排整条时间轴。若压到某一镜不足一帧会拒绝导出。需要对齐音乐中的具体拍点时，手工改各镜帧数。可传入本地 `--audio track.wav`，从头开始，短则补静音，长则截到画面结束。默认无声。
- `--font 'Main.ttc#0' --zh-font 'Sub.ttc#2'` 指定字体文件与字库序号。OTF 和 TTF 也可用。字体集合从 0 计数，不同字体的顺序可能不同。

### 字幕模式

| 参数 | 卡面、校样和视频 | 另存 zh.srt |
|---|---|---|
| 省略或 `--subtitles off` | 仅卡面原文，不留字幕区 | 否 |
| `--subtitles srt` | 与默认画面完全一致 | 是 |
| `--subtitles burn` | 在有译文的卡面烧录中文 | 是 |

旧参数 `--no-burn` 等效于 `--subtitles srt`，与 `--subtitles` 互斥。旧版分镜要恢复原来的烧录效果，请显式传入 `--subtitles burn`。切换模式无需删除分镜中的 `zh`，时间表仍保留译文供编辑。开启字幕但所有卡都缺少译文时会给出提示并写入空 SRT。无字镜始终不显示字幕。播放烧录版时关闭外挂字幕，以免重复。

输出目录含 `cards/001.png` 等逐卡图、每页最多 24 镜的 `sheet-01.jpg`、`cuts.tsv`、`timeline.json` 和 `film.mp4`。动作镜头的 PNG 是中间状态，视频逐帧绘制。`--stills-only` 不输出 MP4。继续修改最初的分镜 JSON，输出时间表含计算字段，仅供查阅。

## 延伸动作

在 [props.py](../scripts/props.py) 的 `KINDS` 中登记新名字，在 `draw` 中加明确分支。每帧从同一初始状态重画，按归一化时间 `t` 计算位置。首帧为 0，末帧为 1，只有一帧时取 0。先画遮挡物后方，再画会经过它的物体，最后画前景。动作末帧必须与起点有可见差异。同步修改测试中的动作名单，补测首帧、接触帧、末帧和无字幕。制作新题材时按题意选道具。
