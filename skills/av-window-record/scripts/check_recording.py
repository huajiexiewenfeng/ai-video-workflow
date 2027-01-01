#!/usr/bin/env python3
"""Inspect a completed local recording, or copy video streams without audio."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def execute(command):
    return subprocess.run([str(x) for x in command], capture_output=True,
                          encoding="utf-8", errors="replace", check=False)


def checked(command):
    result = execute(command)
    if result.returncode or result.stderr.strip():
        raise RuntimeError(f"{Path(command[0]).name} failed ({result.returncode}): {result.stderr[-4000:]}")
    return result.stdout


def tool(value):
    search = os.environ.get("AV_FFMPEG_BIN") if value in ("ffmpeg", "ffprobe") else None
    found = shutil.which(value, path=search)
    if not found:
        raise ValueError(f"Executable not found: {value}")
    return str(Path(found).resolve())


def digest(path):
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def probe(args, source, count=False):
    command = [args.ffprobe, "-v", "error"]
    if count:
        command += ["-count_frames"]
    command += ["-show_format", "-show_streams", "-of", "json", source]
    return json.loads(checked(command))


def inspect(args, source):
    out = Path(args.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=False)
    report = {"input": str(source), "technical_ok": False,
              "visual_review": "pending", "audio_review": "pending_or_not_applicable",
              "tools": {"ffmpeg": args.ffmpeg, "ffprobe": args.ffprobe}}
    try:
        report["sha256"] = digest(source)
        data = probe(args, source, count=True)
        write_json(out / "probe.json", data)
        videos = [s for s in data["streams"] if s["codec_type"] == "video"]
        if not videos:
            raise ValueError("No video stream")
        fields = ("index", "codec_type", "codec_name", "width", "height", "duration",
                  "avg_frame_rate", "r_frame_rate", "nb_read_frames", "sample_rate", "channels")
        report["streams"] = [{k: s[k] for k in fields if k in s} for s in data["streams"]]
        report["duration_seconds"] = data.get("format", {}).get("duration")
        result = execute([args.ffmpeg, "-hide_banner", "-nostdin", "-v", "error", "-xerror",
                          "-i", source, "-map", "0:v", "-map", "0:a?", "-f", "null", "-"])
        (out / "decode.log").write_text(result.stderr, encoding="utf-8")
        report["decode_exit_code"] = result.returncode
        if result.returncode or result.stderr.strip():
            raise RuntimeError("Full decode failed; see decode.log")
        count = int(videos[0].get("nb_read_frames", "0"))
        if count < 1:
            raise ValueError("No decodable frames")
        indices = sorted({0, count // 2, count - 1})
        select = "+".join(f"eq(n\\,{n})" for n in indices)
        checked([args.ffmpeg, "-hide_banner", "-nostdin", "-v", "error", "-xerror", "-n",
                 "-i", source, "-map", "0:v:0", "-vf", "select=" + select,
                 "-fps_mode", "vfr", "-frames:v", str(len(indices)), out / "frame-%02d.png"])
        frames = sorted(out.glob("frame-*.png"))
        if len(frames) != len(indices) or any(p.stat().st_size == 0 for p in frames):
            raise RuntimeError("Representative frame extraction incomplete")
        report["frames"] = [{"frame_index": n, "path": str(p)} for n, p in zip(indices, frames)]
        report["technical_ok"] = True
    except Exception as exc:
        report["error"] = str(exc)
    write_json(out / "report.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["technical_ok"] else 1


def strip_audio(args, source):
    output = Path(args.output).resolve()
    if output == source or output.exists():
        raise ValueError("Output must be a new file, different from input")
    if not output.parent.is_dir():
        raise ValueError("Output parent directory must already exist")
    data = probe(args, source)
    video_count = sum(s["codec_type"] == "video" for s in data["streams"])
    if not video_count:
        raise ValueError("No video stream")
    checked([args.ffmpeg, "-hide_banner", "-nostdin", "-v", "error", "-n", "-i", source,
             "-map", "0:v", "-c:v", "copy", "-an", output])
    copied = probe(args, output)
    if len(copied["streams"]) != video_count or any(s["codec_type"] != "video" for s in copied["streams"]):
        raise RuntimeError("Unexpected output streams; output is not accepted")
    print(json.dumps({"input": str(source), "output": str(output), "video_streams": video_count,
                      "audio_streams": 0, "next": "Run inspect on output; visual review still required"},
                     ensure_ascii=False, indent=2))
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("inspect", "strip-audio"):
        sub = commands.add_parser(name)
        sub.add_argument("input")
        sub.add_argument("--ffmpeg", default="ffmpeg")
        sub.add_argument("--ffprobe", default="ffprobe")
        if name == "inspect":
            sub.add_argument("--out-dir", required=True)
        else:
            sub.add_argument("--output", required=True)
    args = parser.parse_args()
    try:
        source = Path(args.input).resolve(strict=True)
        if not source.is_file():
            raise ValueError("Input must be a file")
        args.ffmpeg, args.ffprobe = tool(args.ffmpeg), tool(args.ffprobe)
        return inspect(args, source) if args.command == "inspect" else strip_audio(args, source)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
