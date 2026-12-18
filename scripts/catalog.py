#!/usr/bin/env python3
"""生成可离线浏览的镜头表和独立静帧图鉴。"""
import argparse
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def table(name):
    with (ROOT / "references" / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def catalog(folder):
    # Never put a path to a personal directory into a portable page.
    folder = folder.resolve()
    try:
        depth = len(folder.relative_to(ROOT).parts)
    except ValueError:
        depth = 0
    assets = "../" * depth + "assets/"
    prefix = assets + "clips/"
    clips = {}
    for row in table("clips.tsv"):
        name = row["filename"]
        if not re.fullmatch(r"EP[0-9]+m?\.mp4", name):
            raise ValueError("无效的视频文件名")
        url = prefix + name
        clips[row["clip"]] = dict(url=url if (folder / url).resolve().is_file() else None, cuts=[])
    for row in table("reference-cuts.tsv"):
        clip = clips[row.pop("clip")]
        for key in ("first", "stop", "frames", "shot"):
            row[key] = int(row[key])
        clip["cuts"].append(row)
    layouts = table("layout-counts.tsv")
    stills = []
    for row in table("stills.tsv"):
        number, source = row["number"], row["source"]
        if not re.fullmatch(r"[0-9]{4}", number) or not source.startswith("https://github.com/"):
            raise ValueError("无效的静帧编号或原图地址")
        url = f"stills/{number}.png"
        if not (folder / url).resolve().is_file():
            url = assets + url
        stills.append(dict(number=number, layout=row["layout"], source=source,
                           url=url if (folder / url).resolve().is_file() else None))
    return dict(clips=clips, layouts=layouts, stills=stills)


PAGE = r"""<!doctype html>
<html lang="zh-Hans">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="x-dns-prefetch-control" content="off">
<title>化物语 · 镜头与字卡</title>
<style>
:root{--red:#ab1d2b;--ink:#221e1b;--hair:#c9c1b3;--paper:#f8f5ec;--muted:#675f56;
 --mincho:"Songti SC","Yu Mincho","Noto Serif CJK SC",serif}
*{box-sizing:border-box}
body{margin:auto;max-width:1392px;padding:28px 4vw 80px;background:var(--paper);color:var(--ink);
 font:15px/1.6 system-ui,sans-serif;font-variant-numeric:tabular-nums}
header,.line,nav,footer{display:flex;align-items:center;gap:1rem;flex-wrap:wrap}
header,footer{justify-content:space-between;border-top:3px solid;padding-top:16px}
header{margin-bottom:28px}
h1,h2{font-family:var(--mincho);line-height:1.25;margin:0;letter-spacing:.08em}
h1{font-size:clamp(30px,4vw,52px)}
h2{font-size:26px}
i{font:normal 15px Georgia,serif;letter-spacing:.1em;color:var(--red);margin-right:12px}
a{color:var(--red);text-underline-offset:.28em}
small,p,footer{font-size:13px;color:var(--muted)}
p{margin:10px 0 16px}
button,select{font:inherit;color:inherit;background:transparent;border:1px solid var(--hair);
 padding:5px 10px;border-radius:0;cursor:pointer}
button:hover,select:hover,.figure:hover{color:var(--red);border-color:var(--red)}
button:disabled{cursor:default;opacity:.45}
button:focus-visible,a:focus-visible,select:focus-visible{outline:2px solid var(--red);outline-offset:-2px}
.line{gap:8px}
.spread{display:grid;grid-template-columns:1.65fr minmax(385px,1fr);gap:24px}
video{width:100%;aspect-ratio:16/9;display:block;background:#161514}
#missing{padding:12px;border-left:3px solid var(--red)}
#readout{margin:12px 0;font:14px/1.7 ui-monospace,monospace;color:var(--red)}
#panel{min-height:310px;position:relative;border-block:1px solid}
.row{display:grid;grid-template-columns:11% 25% 30% 16% 18%;align-items:center;
 width:100%;text-align:left;padding:9px 8px;border:0;border-bottom:1px solid var(--hair);font-size:14px}
.row span:nth-last-child(-n+2){text-align:right}
#rows{position:absolute;inset:42px 0 0;overflow:auto;overscroll-behavior:contain}
.row[aria-current=true],button[aria-pressed=true]{background:var(--red);color:#fff;border-color:var(--red)}
#atlas{border-top:2px solid;margin:38px 0;padding-top:22px}
#filters{margin-bottom:20px;font-size:14px}
#grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(244px,100%),1fr));gap:18px 20px}
.figure{border-top:1px solid var(--hair);padding-top:8px;min-width:0}
.figure img{width:100%;aspect-ratio:16/9;display:block;object-fit:contain;background:var(--ink)}
.caption{display:flex;justify-content:space-between;align-items:center;gap:6px;margin-top:4px;font-size:14px}
.caption a{flex:none}
footer{border-width:1px}
@media(max-width:900px){.spread{grid-template-columns:1fr}#panel{height:36vh}header{margin-bottom:20px}}
@media(max-width:480px){.row{font-size:12px;padding-inline:3px}button,select{font-size:13px;padding:6px}nav{gap:10px}}
</style>
<header>
  <h1><span lang="ja">化物語</span> · 镜头与字卡</h1>
  <nav><a href="#cinema" id="count"></a><a href="#atlas" id="total"></a></nav>
</header>
<main>
<section id="cinema">
  <div class="line"><h2><i>壹</i>剪辑节拍</h2><select id="episode" aria-label="选择摘录"></select>
    <a id="original" target="_blank" rel="noopener">打开视频 ↗</a>
  </div>
  <p>点选一行，暂停在该区间首帧。帧号从摘录开头的 0 算起，区间含首帧、不含结束帧。字数前的 ≈ 表示估算，空缺以 — 标出。</p>
  <div class="spread">
    <div>
      <video id="film" controls playsinline preload="metadata" aria-label="摘录预览"></video>
      <p hidden id="missing">视频暂不可用。请将页面生成到项目目录内，检查 assets/clips 中的 MP4 和浏览器的 H.264 支持。</p>
      <div id="readout"></div>
      <div class="line">
        <button id="prev">上一区间</button><button id="back">前一帧</button>
        <button id="step">后一帧</button><button id="next">下一区间</button>
        <select id="speed" aria-label="播放速度">
          <option value=".25">0.25×</option><option value=".5">0.5×</option><option value="1" selected>1×</option>
        </select>
      </div>
    </div>
    <div id="panel">
      <div class="row"><span>镜号</span><span>帧区间</span><span>形态</span><span>帧数</span><span>字数</span></div>
      <div id="rows" aria-label="按镜号定位"></div>
    </div>
  </div>
  <p>EP01 和 EP15m 含连续动作，切点为粗略记录。EP03 至 EP13 共用同一时间模板。</p>
</section>
<section id="atlas">
  <h2><i>贰</i>静帧图鉴</h2>
  <p>静帧独立编号，与上方镜号无对应关系。前 11 类为字卡，末两类供对照。<span id="availability"></span>「原图」在新标签页打开 GitHub 来源。</p>
  <div class="line" id="filters" aria-label="按版式筛选"></div>
  <div id="grid"></div>
</section>
</main>
<footer>化物语 · 镜头与字卡<a href="#">回到页首 ↑</a></footer>
<script>
"use strict";
const {clips, layouts, stills} = __DATA__;
const el = id => document.getElementById(id);
const film = el("film"), rows = el("rows"), episode = el("episode");
let cuts, fps, end, frame, current, pending, callback;
const kinds = {scene:"场景", graphic:"图形", card:"正文", single:"单字连切",
               blank:"无字色面", credit:"署名", title:"标题"};
function add(parent, tag, text, style) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (style) node.className = style;
  parent.append(node);
  return node;
}
function show(n) {
  frame = Math.min(end - 1, Math.max(0, n));
  const index = cuts.findIndex(c => frame < c.stop);
  const cut = cuts[index];
  if (current !== index) {
    if (current >= 0) rows.children[current].removeAttribute("aria-current");
    current = index;
    const btn = rows.children[index];
    btn.setAttribute("aria-current", "true");
    if (btn.offsetTop < rows.scrollTop || btn.offsetTop + btn.offsetHeight > rows.scrollTop + rows.clientHeight)
      rows.scrollTop = btn.offsetTop - rows.clientHeight / 3;
  }
  el("readout").textContent = `第 ${frame} 帧 / 共 ${end} 帧　${(frame/fps).toFixed(3)} s　${kinds[cut.kind]} · ${cut.frames} 帧`;
  el("prev").disabled = current === 0;
  el("next").disabled = current === cuts.length - 1;
  el("back").disabled = frame === 0;
  el("step").disabled = frame === end - 1;
}
function seek(n) {
  film.pause();
  show(n);
  // Seek inside the target frame, avoiding timebase rounding at its left edge.
  pending = (frame + 0.5) / fps;
  if (film.readyState >= 1) applySeek();
}
function applySeek() {
  if (pending !== null) {
    film.currentTime = pending;
    pending = null;
  }
}
function watch(_, meta) {
  if (!film.paused && !film.seeking) show(Math.round(meta.mediaTime * fps));
  callback = film.requestVideoFrameCallback(watch);
}
function load() {
  film.pause();
  if (callback !== undefined) film.cancelVideoFrameCallback(callback);
  const clip = clips[episode.value];
  cuts = clip.cuts;
  const [num, den] = cuts[0].fps.split("/").map(Number);
  fps = num / den;
  end = cuts[cuts.length - 1].stop;
  current = -1;
  pending = null;
  rows.replaceChildren();
  for (const c of cuts) {
    const btn = add(rows, "button", undefined, "row");
    const chars = c.chars ? (c.count_method === "estimate" ? "≈" : "") + c.chars : "—";
    for (const value of [c.shot, `[${c.first}, ${c.stop})`, c.layout || kinds[c.kind], c.frames, chars])
      add(btn, "span", value);
    btn.onclick = () => seek(c.first);
  }
  rows.scrollTop = 0;
  show(0);
  el("original").hidden = !clip.url;
  el("missing").hidden = !!clip.url;
  if (clip.url) {
    el("original").href = clip.url;
    film.src = clip.url;
    if (film.requestVideoFrameCallback) callback = film.requestVideoFrameCallback(watch);
  } else {
    el("original").removeAttribute("href");
    film.removeAttribute("src");
    film.load();
  }
  film.playbackRate = +el("speed").value;
}
film.onloadedmetadata = applySeek;
film.onerror = () => { el("missing").hidden = false; };
film.ontimeupdate = () => {
  if ((!film.requestVideoFrameCallback || film.paused) && !film.seeking && pending === null && film.readyState)
    show(Math.floor(film.currentTime * fps + 0.0001));
};
el("speed").onchange = e => { film.playbackRate = +e.target.value; };
el("prev").onclick = () => seek(cuts[current-1].first);
el("next").onclick = () => seek(cuts[current+1].first);
el("back").onclick = () => seek(frame-1);
el("step").onclick = () => seek(frame+1);
episode.onchange = load;
let count = 0;
for (const [id, clip] of Object.entries(clips)) {
  count += clip.cuts.length;
  const name = id === "EP15m" ? "EP15m · 回忆" : id;
  episode.add(new Option(`${name}　${clip.cuts.length} 区间`, id));
}
episode.value = "EP03";
el("count").textContent = `${episode.length} 段 · ${count} 个区间`;
el("total").textContent = `${stills.length} 张静帧`;
load();

const local = stills.filter(s => s.url).length;
el("availability").textContent = `本地预览 ${local} / ${stills.length} 张。` +
  (local < stills.length ? "补齐相邻 stills 目录的图片后，请重新生成页面。" : "");
for (const s of stills.slice().sort((a,b) => Number(!!b.url) - Number(!!a.url))) {
  const item = add(el("grid"), "div", undefined, "figure");
  item.dataset.layout = s.layout;
  if (s.url) {
    const link = add(item, "a");
    link.href = s.url;
    link.target = "_blank";
    link.rel = "noopener";
    const img = add(link, "img");
    img.alt = s.number + " · " + s.layout;
    img.loading = "lazy";
    img.decoding = "async";
    img.onerror = () => link.remove();
    img.src = s.url;
  }
  const cap = add(item, "div", undefined, "caption");
  add(cap, "span", s.number + "　" + s.layout);
  const source = add(cap, "a", "原图 ↗");
  source.href = s.source;
  source.target = "_blank";
  source.rel = "noopener noreferrer";
  source.setAttribute("aria-label", s.number + " 原图");
}
for (const {layout, samples} of [{layout:"", samples:stills.length}, ...layouts]) {
  const btn = add(el("filters"), "button", (layout || "全部") + " " + samples);
  btn.setAttribute("aria-pressed", String(!layout));
  btn.onclick = () => {
    for (const b of el("filters").children) b.setAttribute("aria-pressed", String(b === btn));
    for (const item of el("grid").children) item.hidden = !!layout && item.dataset.layout !== layout;
  };
}
</script>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", "--out", type=Path, required=True, help="新 HTML 路径，例如 out/index.html")
    args = parser.parse_args()
    try:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        data = json.dumps(catalog(args.out.parent), ensure_ascii=False, separators=(",", ":"))
        with args.out.open("x", encoding="utf-8") as stream:
            stream.write(PAGE.replace("__DATA__", data.replace("<", r"\u003c")))
    except (ValueError, KeyError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
