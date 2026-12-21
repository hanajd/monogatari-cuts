"""Extract one indexed study frame or range from a matching local episode."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1] / "study"
FPS = "24000/1001"


def probe(path, count=False):
    cmd = ["ffprobe", "-v", "error", "-select_streams", "v:0"]
    if count:
        cmd.append("-count_frames")
    return json.loads(subprocess.check_output(cmd + [
        "-show_entries", "stream=avg_frame_rate,r_frame_rate,nb_read_frames",
        "-of", "json", str(path)]))["streams"][0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--ep", type=int, choices=range(1, 16), required=True)
    parser.add_argument("--frame", type=int, required=True, help="zero-based start")
    parser.add_argument("--stop", type=int, help="exclusive end, omit for a JPEG")
    parser.add_argument("--out", type=Path, default=Path("out"))
    args = parser.parse_args()
    a, b = args.frame, args.stop
    movie = b is not None
    index = "剪辑手法.tsv" if movie else "静帧手法.tsv"
    with (ROOT / index).open(encoding="utf-8-sig") as f:
        match = next((r for r in csv.DictReader(f, delimiter="\t")
                      if int(r["集"]) == args.ep and int(r["起帧"]) == a
                      and (not movie or int(r["止帧不含"]) == b)), None)
    if not match:
        parser.error("No exact match in " + index)
    stream = probe(args.source.resolve())
    if stream["r_frame_rate"] != FPS or stream["avg_frame_rate"] != FPS:
        parser.error("Expected constant 24000/1001 fps. Check edition and frame rate.")
    target = args.out.resolve() / ("剪辑" if movie else "静帧") / f"E{args.ep:02}" / Path(match["路径"]).name
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        parser.error(f"Already exists: {target}")
    count = b - a if movie else 1
    # Decode from the start so an input edit list or keyframe cannot offset n.
    vf = f"trim=start_frame={a}:end_frame={a+count},setpts=PTS-STARTPTS"
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-i", str(args.source.resolve()),
           "-map", "0:v:0", "-map_metadata", "-1", "-vf", vf, "-an"]
    if movie:
        cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart"]
    else:
        cmd += ["-frames:v", "1", "-q:v", "2"]
    with tempfile.TemporaryDirectory(dir=target.parent) as d:
        temp = Path(d) / ("result" + target.suffix)
        subprocess.run(cmd + [str(temp)], check=True)
        if not temp.exists() or int(probe(temp, True)["nb_read_frames"]) != count:
            parser.error("Incomplete output. Check the source edition.")
        target.hardlink_to(temp)
    print(target)


if __name__ == "__main__":
    main()
