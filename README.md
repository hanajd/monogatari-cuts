# Monogatari Cuts

**English** · [简体中文](README.zh-CN.md)

## Original cuts from *Bakemonogatari*

**EP09 · Full opening** · 25 shots · 15.02 s · Rapid flashing

![The complete episode 9 opening, from the first line through six single-character cuts to the final title](assets/previews/ep09-full.gif)

[Open full GIF](https://raw.githubusercontent.com/hanajd/monogatari-cuts/main/assets/previews/ep09-full.gif) · [Source MP4](assets/clips/EP09.mp4)

Turn a short passage into a rapid opening sequence, a single title card, or a wordless animated interlude. This Agent Skill uses timing and typography studies from *Bakemonogatari*. By default, only the lettering you design appears on screen. Optional Chinese subtitles follow each card down to the frame.

[Agent instructions](SKILL.md) · [Editing guide](references/direction.md) · [Shot format](references/format.md) · [Timing notes](references/measurements.md) · [Clips](assets/clips) · [Still index](references/stills.tsv)

## From live action to type

[Study library](study/README.md) · [Scene analysis and credits](references/scene.md) · [24 techniques](references/techniques.md) (Chinese)

Open `study/index.html` locally after cloning. Browse 20,643 previews from 15 episodes, 1,259 indexed ranges, 46 guided comparisons and seven silent clips. Try EP04 at F10906. Extract indexed frames or ranges from a matching local episode with `scripts/restore.py`.

The scene exercises draw on 首蛞蝓, [我把物语系列带进了现实](https://www.bilibili.com/video/BV1YV1vznEtL/) (Bilibili, 1 December 2026). The notes separate the creator’s point about simplifying and rebuilding space from our shot observations and exercises. The library images and clips come from *Bakemonogatari* itself.

[![Study browser · EP01](study/preview.jpg)](study/README.md)

## Three more full sequences

Each GIF runs from the first frame to the final title. Select an animation to enlarge it or an episode number to open the source clip. These sequences contain rapid flashes.

| EP13 · Rows and columns | EP06 · Long and short lines | EP14 · Two-frame close-up |
|:---:|:---:|:---:|
| [![Full episode 13 sequence with alternating rows and columns](assets/previews/ep13-full.gif)](assets/previews/ep13-full.gif) | [![Full episode 6 sequence with dense paragraphs and short phrases](assets/previews/ep06-full.gif)](assets/previews/ep06-full.gif) | [![Full episode 14 sequence with a two-frame close-up and a title hold](assets/previews/ep14-full.gif)](assets/previews/ep14-full.gif) |
| [EP13](assets/clips/EP13.mp4) · 25 shots · 15.02 s | [EP06](assets/clips/EP06.mp4) · 25 shots · 15.02 s | [EP14](assets/clips/EP14.mp4) · 6 shots · 5.01 s |

> Use $monogatari-cuts to set my text to all 25 shots of EP09. Alternate rows and columns, accelerate into six single-character cuts, then hold the title. Leave subtitles off.

## Install the skill

Clone the complete repository into your agent’s skills directory. Keep the folder name `monogatari-cuts`. These commands use the Codex user directory on macOS or Linux and require Python 3.10 or later.

```sh
git clone https://github.com/hanajd/monogatari-cuts.git ~/.codex/skills/monogatari-cuts
cd ~/.codex/skills/monogatari-cuts
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/library.py verify
```

Install fonts that cover Japanese and Chinese. On Linux, try Noto Serif CJK and Noto Sans CJK. On macOS and Windows, the renderer also checks common system fonts. Video encoding and frame extraction require FFmpeg 6 or later with libx264 and ffprobe. Still cards can be rendered without FFmpeg. Rendering runs locally without API keys.

Start a new agent session and try one of the prompts below. For other agents that can run local commands, clone into the workspace and ask the agent to read [SKILL.md](SKILL.md) and use this repository’s virtual environment. The detailed editing notes are in Chinese.

> Use $monogatari-cuts to make a 15-second opening in Japanese. Compare EP03 and EP06. Give the longer cards details worth pausing for. Deliver the editable shot list, contact sheets and a clean MP4.

> Use $monogatari-cuts to set this passage two ways. Try multiple vertical columns, then cross two words at a shared character. Export PNGs only.

> Use $monogatari-cuts to stage a question and answer for this chorus. State a mistaken assumption on a card, then let a moving object reveal what happened. Keep the action wordless and allow time to read when the main sequence returns.

## Render from the command line

```sh
# Inspect shot lengths and character counts, then draft a 25-shot sequence.
python scripts/retime.py EP03
python scripts/retime.py EP03 --template -o plan.json
# Replace the placeholder text in plan.json with your own writing.
python scripts/cut.py plan.json -o out/proof --stills-only
python scripts/cut.py plan.json -o out/film
```

Review the line breaks and composition on the contact sheets, then play `out/film/film.mp4`. Use a new output directory for every render. The film is silent unless you supply a local track with `--audio`. See the [shot format](references/format.md) for a single-card JSON file, layout options and motion inserts.

## Optional subtitles

The default render adds no subtitles and writes no SRT. Even when an existing shot list contains translations, their length cannot move or resize the main lettering. To add Chinese subtitles, set `zh` on each relevant shot and use the same mode for proofs and the final render.

| Option | On screen | Writes zh.srt |
|---|---|---|
| Omit the flag or use `--subtitles off` | Original lettering only | No |
| `--subtitles srt` | Same clean image | Yes |
| `--subtitles burn` | Each translation appears only on its matching card | Yes |

The legacy `--no-burn` option still means `--subtitles srt`. To reproduce the previous default, add `--subtitles burn`. Wordless shots always stay clear.

## Browse the reference library

| Staggered columns | Single character | Type as a shape |
|:---:|:---:|:---:|
| [![Still 0052](assets/stills/0052.png)](assets/stills/0052.png) | [![Still 0221](assets/stills/0221.png)](assets/stills/0221.png) | [![Still 0266](assets/stills/0266.png)](assets/stills/0266.png) |

*Original reference frames from Bakemonogatari. The still index links each number to its source.*

- [16 clips](references/clips.tsv) cover 5,907 frames in 477 indexed intervals. Boundaries in EP01 and EP15m are approximate where the action continues across frames. EP03 through EP13 share a cut pattern while sentence lengths and text density vary.
- [14 original PNGs](assets/stills) cover 11 layouts. View 0001 through 0004 in order to see a phrase change character by character. The [full index](references/stills.tsv) lists 152 cards and 24 comparison images. Still numbers are independent of shot numbers.
- The local viewer supports frame stepping, jumping to a shot and filtering by layout. The renderer takes your own shot list, fonts and optional audio. It never inserts reference footage into your film.

```sh
python scripts/library.py list
python scripts/library.py frame EP06 11 -o out/key.png
python scripts/library.py cards EP03 -o out/EP03
python scripts/catalog.py -o out/index.html
```

Open `out/index.html` in a browser. To see all 176 stills, sync the remaining images from the pinned upstream revision and rebuild the catalog under a new name. The full image directory takes about 266 MiB. The sync command verifies file sizes and Git object hashes. Run it again after an interruption to skip verified files.

```sh
python scripts/library.py sync -o out/stills
python scripts/catalog.py -o out/full.html
python -m unittest discover -s tests
```

## Sources and usage

This is an unofficial study and authoring tool. Reference clips come from *Bakemonogatari*. The stills retain their original numbers from [scillidan’s screenshot collection](https://github.com/scillidan/asset_screenshot-bakemonogatari/tree/2b80b94196c7de1c228ea56cb57b6492525693e2/bakemonogatari). Rights to the reference media remain with their respective owners. This repository grants no redistribution rights to third-party media. Use your own writing and artwork in new productions.
