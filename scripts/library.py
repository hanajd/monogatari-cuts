#!/usr/bin/env python3
"""校验本地片段、提取镜头中帧，或按单张、整套获取参考原图。"""

import argparse
import csv
import hashlib
from http.client import HTTPException
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import subprocess
from urllib.request import HTTPRedirectHandler, build_opener


ROOT = Path(__file__).resolve().parents[1]
CLIPS = ROOT / "assets" / "clips"
REPO = "scillidan/asset_screenshot-bakemonogatari"
SAMPLES = ["0001","0002","0003","0004","0031","0052","0087","0140","0221","0266","0399","0423","0571","0751"]
REV = "2b80b94196c7de1c228ea56cb57b6492525693e2"
PNG = b"\x89PNG\r\n\x1a\n"
# 发行包中各片段的实际帧数，供离线检查末镜是否完整。
FRAME_COUNTS = {
    "EP01": 1104, "EP02": 312,
    **{f"EP{i:02}": 360 for i in range(3, 14)},
    "EP14": 120, "EP15": 48, "EP15m": 363,
}


def rows(name):
    with (ROOT / "references" / name).open(encoding="utf-8", newline="") as src:
        for row in csv.DictReader(src, delimiter="\t", strict=True):
            if None in row or None in row.values():
                raise ValueError(f"{name} 有缺列或多余列")
            yield row


def videos():
    clips = list(rows("clips.tsv"))
    if [r["clip"] for r in clips] != list(FRAME_COUNTS):
        raise ValueError("clips.tsv 的片段编号不完整或顺序不符")
    for row in clips:
        if row["filename"] != row["clip"] + ".mp4":
            raise ValueError(f"{row['clip']} 文件名与片段编号不符")

    shots = {key: [] for key in FRAME_COUNTS}
    for row in rows("reference-cuts.tsv"):
        key = row["clip"]
        seq = shots[key]
        first, stop = int(row["first"]), int(row["stop"])
        if (row["fps"] != "24000/1001" or int(row["shot"]) != len(seq) + 1
                or first != (seq[-1][1] if seq else 0)
                or stop <= first or stop - first != int(row["frames"])):
            raise ValueError(f"{key} 第 {len(seq) + 1} 镜的编号、帧率或帧区间有误")
        seq.append((first, stop))
    for key, seq in shots.items():
        if not seq or seq[-1][1] != FRAME_COUNTS[key]:
            raise ValueError(f"{key} 的镜头未准确覆盖整段")
    return {r["clip"]: r for r in clips}, shots


def checked_clip(row):
    path = CLIPS / row["filename"]
    if path.stat().st_size != int(row["bytes"]):
        raise ValueError(f"{path.name} 大小不符，请检查是否已取得完整文件")
    digest = hashlib.sha256()
    with path.open("rb") as src:
        for block in iter(lambda: src.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != row["sha256"]:
        raise ValueError(f"{path.name} 的 SHA-256 不符")
    return path


def stills():
    index = {}
    for row in rows("stills.tsv"):
        num = row["number"]
        file = f"bakemonogatari/bakemonogatari{num}.png"
        if (not re.fullmatch("[0-9]{4}", num) or num in index
                or not row["layout"].strip() or row["is_card"] not in ("0", "1")
                or not re.fullmatch("[0-9a-f]{40}", row["blob_sha1"])
                or not 0 < int(row["bytes"]) <= 16 * 1024 * 1024
                or row["source"] != f"https://github.com/{REPO}/blob/{REV}/{file}"):
            raise ValueError(f"stills.tsv 编号 {num} 的索引有误")
        index[num] = row
    if len(index) != 176 or list(index) != sorted(index):
        raise ValueError("stills.tsv 应有 176 个按原编号升序排列的条目")
    return index


def verify():
    clips, shots = videos()
    for row in clips.values():
        checked_clip(row)
    index = stills()
    for num in SAMPLES:
        check_still(index[num], (ROOT / "assets" / "stills" / f"{num}.png").read_bytes())
    print(f"校验通过，共 {len(clips)} 段视频、{sum(map(len, shots.values()))} 个区间、"
          f"{len(SAMPLES)} 张原图、{len(index)} 条静帧索引（未联网下载）。")


def list_layouts():
    groups = {}
    for num, row in stills().items():
        groups.setdefault(row["layout"], []).append(num)
    print("版式\t数量\t示例编号")
    for layout, nums in groups.items():
        print(layout, len(nums), " ".join(nums[:5]), sep="\t")


def cards(clip, folder):
    """从原片一次解码得到各个文字区间的中帧，不叠字或调色。"""
    clips, shots = videos()
    if clip not in clips:
        raise ValueError(f"找不到 {clip}")
    path = checked_clip(clips[clip])
    ids = [int(r["shot"]) for r in rows("reference-cuts.tsv")
           if r["clip"] == clip and r["kind"] in ("card", "single", "credit", "title")]
    if not ids:
        raise ValueError("该段没有标为文字的区间")
    if folder.exists() or folder.is_symlink():
        raise ValueError("请指定新目录")
    folder.parent.mkdir(parents=True, exist_ok=True)
    mids = [sum(shots[clip][i-1]) // 2 for i in ids]
    select = "+".join(f"eq(n\\,{n})" for n in mids)
    with TemporaryDirectory(dir=folder.parent) as temp:
        tmp = Path(temp)
        dst = tmp / "frames"
        dst.mkdir()
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path),
                        "-map", "0:v:0", "-vf", "select=" + select, "-fps_mode", "passthrough",
                        "-c:v", "png", "-f", "image2", str(tmp / "%03d.png")], check=True)
        for j, shot in enumerate(ids, 1):
            (tmp / f"{j:03}.png").rename(dst / f"{clip}-{shot:03}.png")
        dst.rename(folder)
    print(f"{clip} 共提取 {len(ids)} 张文字区间中帧，保留原镜号，保存至 {folder}")


def frame(clip, shot):
    clips, shots = videos()
    if clip not in shots or not 1 <= shot <= len(shots[clip]):
        raise ValueError(f"找不到 {clip} 第 {shot} 镜")
    first, stop = shots[clip][shot - 1]
    mid = (first + stop) // 2  # [first, stop)，偶数帧取中间偏后的一帧。
    path = checked_clip(clips[clip])
    return subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-map", "0:v:0",
        "-vf", f"select=eq(n\\,{mid})", "-frames:v", "1",
        "-c:v", "png", "-f", "image2pipe", "pipe:1",
    ])


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def check_still(row, data):
    num = row["number"]
    size = int(row["bytes"])
    if len(data) != size or not data.startswith(PNG):
        raise ValueError(f"原图 {num} 大小或 PNG 格式不符")
    digest = hashlib.sha1(f"blob {size}\0".encode("ascii") + data)
    if digest.hexdigest() != row["blob_sha1"]:
        raise ValueError(f"原图 {num} 的 Git blob SHA-1 不符")


def still(row):
    if row["number"] in SAMPLES:
        path = ROOT / "assets" / "stills" / (row["number"] + ".png")
        if path.is_file():
            data = path.read_bytes()
            check_still(row, data)
            return data
    url = row["source"].replace("github.com/", "raw.githubusercontent.com/", 1)
    with build_opener(NoRedirect).open(url.replace("/blob/", "/", 1), timeout=30) as src:
        data = src.read(int(row["bytes"]) + 1)
    check_still(row, data)
    return data


def save(path, data):
    if not data.startswith(PNG):
        raise ValueError("未取得有效的 PNG 图像")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as dst:
        dst.write(data)
    print(path, flush=True)


def sync(folder):
    index = stills()
    skipped = 0
    for num, row in index.items():
        path = folder / f"{num}.png"
        if path.is_symlink():
            raise ValueError(f"拒绝读取符号链接 {path}")
        if path.exists():
            if not path.is_file():
                raise ValueError(f"{path} 不是普通文件")
            with path.open("rb") as src:
                check_still(row, src.read(int(row["bytes"]) + 1))
            skipped += 1
        else:
            save(path, still(row))
    print(f"同步完成，新增 {len(index) - skipped} 张，已校验并跳过 {skipped} 张。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True, title="操作")
    sub.add_parser("verify", help="离线校验片段大小、SHA-256、镜头连续性和原图索引")
    sub.add_parser("list", help="列出版式及每类前五个原图编号")
    deck = sub.add_parser("cards", help="提取一段中的全部文字区间中帧，保留原片镜号")
    deck.add_argument("clip", help="片段编号，如 EP03")
    deck.add_argument("-o", "--out", type=Path, required=True, help="新建 PNG 目录")
    extract = sub.add_parser("frame", help="用 ffmpeg 提取本地片段中指定镜头的中帧")
    extract.add_argument("clip", help="片段编号，如 EP03")
    extract.add_argument("shot", type=int, help="镜头序号，从 1 开始")
    fetch = sub.add_parser("still", help="从 GitHub 下载并校验一张原图")
    fetch.add_argument("number", help="四位原图编号，如 0001")
    batch = sub.add_parser("sync", help="下载全部原图，跳过校验通过的已有文件，冲突即停止")
    batch.add_argument("-o", "--out", type=Path, required=True, help="原图目录，按编号保存为 0001.png 等")
    for cmd in (extract, fetch):
        cmd.add_argument("-o", "--out", type=Path, required=True, help="新建 PNG 路径，不覆盖已有文件")
    args = parser.parse_args()
    try:
        if args.command == "verify":
            return verify()
        if args.command == "list":
            return list_layouts()
        if args.command == "cards":
            return cards(args.clip, args.out)
        if args.command == "sync":
            return sync(args.out)
        if args.out.suffix.lower() != ".png" or args.out.exists() or args.out.is_symlink():
            raise ValueError("请指定一个尚不存在的 .png 文件")
        if args.command == "frame":
            return save(args.out, frame(args.clip, args.shot))
        row = stills().get(args.number)
        if row is None:
            raise ValueError(f"未收录原图 {args.number}，请用 list 查看示例编号")
        save(args.out, still(row))
    except (OSError, ValueError, KeyError, HTTPException, csv.Error, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"错误：{exc}\n")


if __name__ == "__main__":
    main()
