#!/usr/bin/env python3
"""Inspect a cut, draft a shot list, or transfer timing without touching copy."""
import argparse
import csv
import json
import re
from fractions import Fraction
from pathlib import Path

REF = Path(__file__).resolve().parents[1] / "references"


def profiles():
    data = {}
    with (REF / "reference-cuts.tsv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            data.setdefault(row["clip"], []).append(row)
    return data


def apply(score, rows):
    if len(score["shots"]) != len(rows):
        raise ValueError(f"镜头数不符，分镜 {len(score['shots'])} 镜，目标 {len(rows)} 镜。请先人工增减镜头。")
    result = dict(score, fps=rows[0]["fps"], shots=[])
    for shot, row in zip(score["shots"], rows):
        result["shots"].append(dict(shot, frames=int(row["frames"])))
    return result


def sequence(ep):
    # Eight pairs of horizontal/vertical cards, a burst, a reprise and a title.
    if ep == 2:
        return ["red"]*4 + ["blue"]*4, "gold", "mist", "paper"
    if ep <= 5:
        return ["red"]*2 + ["coral"]*3 + ["gold"]*3, "gold", "coral", "shell"
    if ep <= 8:
        return ["leaf"]*3 + ["gold"]*3 + ["red"]*2, "red" if ep == 6 else "leaf", "leaf", "sprout"
    if ep <= 10:
        return ["stone"]*3 + ["rose"]*3 + ["aqua"]*2, "rose", "rose", "gold"
    return ["red"]*2 + ["gold"]*3 + ["blue"]*3, "rose", "red", "paper"


def template(rows):
    key = rows[0]["clip"]
    if key not in {f"EP{i:02d}" for i in range(2, 14)}:
        raise ValueError("分镜骨架适用于 EP02 至 EP13。混剪、图形和短起笔请按镜头自行编排。")
    pairs, burst, reprise, title = sequence(int(key[2:]))
    reverse = dict(red="paper", blue="mist", gold="honey", coral="shell",
                   leaf="sprout", rose="blush", stone="chalk", aqua="ice")
    shots = []
    for row in rows:
        j = int(row["shot"]) - 1
        if j < 16:
            ink = pairs[j//2]
            vertical = j % 2
            count = re.search(r"(\d+)[行列]", row["layout"])
            label = f"待填{j+1:02d}"
            c = dict(kind="v" if vertical else "h",
                     palette=reverse[ink] if vertical else ink,
                     text="|".join([label] * (int(count[1]) if count else 1)))
        elif row["kind"] == "single":
            c = dict(kind="word", palette=burst, text="字")
        elif row["kind"] == "title":
            c = dict(kind="title", palette=title, text="待填片名")
        elif row["kind"] == "credit":
            # Keep the cut without fabricating a credit.
            c = dict(kind="blank", palette="red")
        else:
            c = dict(kind="h", palette=reprise, text="待填回扣")
        shots.append(c)
    return apply({"shots": shots}, rows)


def main():
    db = profiles()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("profile", nargs="?", choices=list(db))
    ap.add_argument("score", nargs="?", type=Path)
    ap.add_argument("--template", action="store_true", help="按镜长、方向和分组色板生成待填骨架")
    ap.add_argument("-o", "--out", type=Path)
    a = ap.parse_args()
    if not a.profile:
        if a.out or a.template:
            ap.error("先给出片段编号")
        for key, rows in db.items():
            total = sum(int(r["frames"]) for r in rows)
            print(f"{key:6} {len(rows):3} shots   {total:4}f   {float(total/Fraction(rows[0]['fps'])):7.3f}s")
        return
    rows = db[a.profile]
    if not a.score and not a.template:
        print("shot\tframes\tkind\tlayout\tchars\tcount_method")
        for r in rows:
            print("\t".join(r[k] for k in ["shot", "frames", "kind", "layout", "chars", "count_method"]))
        return
    if not a.out or (a.score and a.template):
        ap.error("请给出分镜或 --template 二选一，并用 -o 指定新的 JSON 路径")
    try:
        data = template(rows) if a.template else apply(json.loads(a.score.read_text(encoding="utf-8-sig")), rows)
        with a.out.open("x", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
    except (ValueError, KeyError, TypeError, OSError) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    main()
