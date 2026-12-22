"""Compare a local media folder with the study indexes. No network or writes."""
import argparse
import csv
import hashlib
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1] / 'study'


def check(root, episode=None, study=STUDY):
    missing = []
    for kind in ('静帧', '剪辑'):
        with (study / (kind + '索引.csv')).open(encoding='utf-8-sig') as source:
            paths = [row['路径'] for row in csv.DictReader(source)
                     if episode is None or int(row['集']) == episode]
        absent = [p for p in paths if not (root/p).is_file() or not (root/p).stat().st_size]
        print(f'{kind} {len(paths)-len(absent)}/{len(paths)}')
        missing.extend(absent)
    return missing


def verify_archives(root):
    problems = []
    seen = set()
    for line in (root/'SHA256SUMS.txt').read_text(encoding='utf-8-sig').splitlines():
        if not line.strip():
            continue
        expected, name = line.split('  ', 1)
        if (len(expected) != 64 or any(c not in '0123456789abcdef' for c in expected)
                or '/' in name or '\\' in name or ':' in name
                or not name.endswith('.zip') or name in seen):
            raise ValueError('Invalid checksum entry')
        seen.add(name)
        file = root/name
        if not file.is_file() or file.is_symlink():
            problems.append(name)
            continue
        digest = hashlib.sha256()
        with file.open('rb') as stream:
            for chunk in iter(lambda: stream.read(1024*1024), b''):
                digest.update(chunk)
        if digest.hexdigest() != expected:
            problems.append(name)
    if not seen:
        raise ValueError('Empty checksum list')
    print(f'ZIP {len(seen)-len(problems)}/{len(seen)}')
    return problems


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder', type=Path)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument('--ep', type=int, choices=range(1,16))
    mode.add_argument('--archives', action='store_true', help='Verify ZIPs against SHA256SUMS.txt')
    args = cli.parse_args()
    failed = verify_archives(args.folder) if args.archives else check(args.folder, args.ep)
    for entry in failed[:12]:
        print(entry)
    if failed:
        print(f'缺失或校验失败 {len(failed)}')
        raise SystemExit(1)
