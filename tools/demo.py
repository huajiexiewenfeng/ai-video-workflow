"""Exercise installed copies in a clean directory without network or login."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"


def run(*args, fail=False):
    p = subprocess.run(list(map(str, args)), check=False, capture_output=True, encoding="utf-8")
    if (p.returncode != 0) != fail:
        raise SystemExit(p.stderr or p.stdout or "Unexpected exit status")
    return p.stdout


def expect(ok, msg):
    if not ok:
        raise SystemExit("Failed: " + msg)
    print("OK", msg)


def load(file):
    return json.loads(file.read_text(encoding="utf-8"))


def demo(folder, media=False):
    dest = folder / "installed"
    py = [sys.executable, "-B", "-X", "utf8"]
    cmd = [*py, ROOT / "tools/kit.py", "--target", dest, "--all"]
    run(*cmd)
    expect(not dest.exists(), "preview wrote nothing")
    run(*cmd, "--apply")
    expect(len(list(dest.glob("*/SKILL.md"))) == 27, "27 installed skills")
    run(*cmd, "--apply", fail=True)
    expect(len(list(dest.glob("*/SKILL.md"))) == 27, "existing install protected")
    for skill in ["av-book-board", "av-second-review", "av-book-script"]:
        check = dest / skill / "scripts/project_context.py"
        expect(json.loads(run(*py, check, "--project-root", folder))["status"] == "ready", skill)
    analyze = dest / "av-reference-cut/scripts"
    ranking = folder / "ranking.json"
    args = [*py, analyze / "video_analysis.py", "rank", "--inventory", EX / "inventory.csv",
            "--top", 1, "--expected-count", 5, "--out", ranking]
    run(*args, fail=True)  # Missing metric D makes the source inventory incomplete.
    data = load(ranking)
    expect(data["count_matches_expected"] and data["duplicates_removed"] == ["A"] and
           {r["id"] for r in data["selected"]} == {"B", "C"} and
           data["unknown_metrics"][0]["id"] == "D", "rank: B/C tied at boundary, D unknown")
    old = ranking.read_bytes()
    run(*args, fail=True)
    expect(ranking.read_bytes() == old, "existing ranking preserved")
    run(*py, analyze / "subtitles.py", EX / "scene.srt", "--out", folder / "text")
    expect(load(folder / "text/cues.json")[1]["start"] == 2.2, "subtitle timings")
    run(*py, dest / "av-voice-sheet/scripts/voice_plan.py", EX / "lines.txt", "--limit", 10,
        "--out", folder / "voice.json")
    chunks = load(folder / "voice.json")
    expect("".join(c["text"] for c in chunks) == "这碗面是给谁的？店里只剩一个人了。今天我也坐下好好吃一顿。"
           and all(len(c["text"]) <= 10 for c in chunks), "speaker turns without text loss")
    summary = run(*py, dest / "av-rsi-review/scripts/compare.py", EX / "noon.csv", "--target", "C")
    expect("8.00（第 1）→ 4.00（第 3）" in summary, "RSI")
    (folder / "review.txt").write_text(summary, encoding="utf-8")
    print(summary)
    delivery = folder / "manifest-test"
    delivery.mkdir()
    entries = {}
    for name in ("视频.mp4", "封面-竖版3比4.png", "封面-横版4比3.png", "字幕.srt",
                 "发布文案.md", "交付说明.md", "制作检查.md"):
        blob = ("checksum fixture only: " + name).encode()
        (delivery / name).write_bytes(blob)
        entries[name] = hashlib.sha256(blob).hexdigest()
    (delivery / "SHA256.json").write_text(json.dumps(entries), encoding="utf-8")
    verify = [*py, dest / "av-release-check/scripts/check_delivery.py", delivery]
    run(*verify)
    (delivery / "视频.mp4").write_bytes(b"different version")
    run(*verify, fail=True)
    shutil.rmtree(delivery)
    print("OK file manifest and wrong version")
    if not media:
        return
    ff, probe = [shutil.which(n, path=os.getenv("AV_FFMPEG_BIN")) for n in ("ffmpeg", "ffprobe")]
    if not ff or not probe:
        raise SystemExit("--media needs ffmpeg and ffprobe")
    src = folder / "fixture.mp4"
    run(ff, "-nostdin", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=24",
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "2", "-c:v", "mpeg4", "-c:a", "aac", src)
    run(*py, analyze / "video_analysis.py", "inspect", "--input", src, "--out", folder / "frames")
    item = next(iter(load(folder / "frames/analysis.json")["items"].values()))
    expect(len(item["frames"]) == 3 and Path(item["contact_sheet"]).exists(), "three frames + contact sheet")
    insert = folder / "insert.mp4"
    run(ff, "-nostdin", "-v", "error", "-f", "lavfi", "-i", "color=blue:s=320x180:r=24",
        "-t", "1.5", "-c:v", "mpeg4", insert)
    preview = folder / "preview.mp4"
    cut = [*py, analyze / "preview.py", src, insert]
    run(*cut, "--at", .2, "--out", preview, fail=True)
    expect(not preview.exists(), "short cutaway rejected")
    run(*cut, "--at", .75, "--out", preview)
    run(*cut, "--at", .75, "--out", preview, fail=True)
    def pixel(t):
        return subprocess.check_output([ff, "-v", "error", "-ss", t, "-i", str(preview),
                                        "-frames:v", "1", "-vf", "scale=1:1", "-pix_fmt", "rgb24",
                                        "-f", "rawvideo", "-"])
    expect(pixel("0.3")[0] > 40 and pixel("1.1")[0] < 15 and pixel("1.1")[2] > 220,
           "actual cut and retained A audio track")
    check = dest / "av-window-record/scripts/check_recording.py"
    tools = ["--ffmpeg", ff, "--ffprobe", probe]
    run(*py, check, "inspect", src, *tools, "--out-dir", folder / "qa")
    expect(load(folder / "qa/report.json")["technical_ok"], "full decode")
    run(*py, check, "strip-audio", src, *tools, "--output", folder / "silent.mp4")
    expect((folder / "silent.mp4").stat().st_size > 0, "video-only copy")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, help="Keep outputs in a new folder")
    p.add_argument("--media", action="store_true", help="Requires Pillow and FFmpeg with ffprobe")
    a = p.parse_args()
    if a.out:
        a.out.mkdir(parents=True, exist_ok=False)
        demo(a.out.resolve(), a.media)
    else:
        with tempfile.TemporaryDirectory() as root:
            demo(Path(root), a.media)
