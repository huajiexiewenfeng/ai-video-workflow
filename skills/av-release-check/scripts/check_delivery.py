"""Compare seven named deliverables to a flat SHA256.json. No platform access."""
import argparse
import hashlib
import json
from pathlib import Path

NAMES = ("视频.mp4", "封面-竖版3比4.png", "封面-横版4比3.png", "字幕.srt",
         "发布文案.md", "交付说明.md", "制作检查.md")


def load_pairs(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("duplicate filename in manifest")
    return dict(pairs)


def check(folder):
    files = [folder / n for n in (*NAMES, "SHA256.json")]
    for p in files:
        if p.is_symlink() or not p.is_file() or not p.stat().st_size:
            raise ValueError("missing, empty or linked: " + p.name)
    data = json.loads(files[-1].read_text(encoding="utf-8-sig"), object_pairs_hook=load_pairs)
    if not isinstance(data, dict) or set(data) != set(NAMES):
        raise ValueError("expected seven filenames as keys")
    for p in files[:-1]:
        h = hashlib.sha256()
        with p.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1048576), b""):
                h.update(chunk)
        if h.hexdigest() != data[p.name]:
            raise ValueError("mismatch: " + p.name)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", type=Path)
    try:
        check(ap.parse_args().folder)
    except (OSError, ValueError) as exc:
        ap.error(str(exc))
    print("7/7 file hashes match. Content, approval and publication are not checked.")
