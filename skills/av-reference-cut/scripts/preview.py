"""Make a single cutaway, retaining the speaker's audio. Trusted local clips only."""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def binary(name):
    path = shutil.which(name, path=os.getenv("AV_FFMPEG_BIN"))
    if not path:
        raise ValueError("Missing " + name)
    return path


def probe(path, track):
    if not path.is_file():
        raise ValueError("Expected a local file")
    raw = subprocess.check_output([binary("ffprobe"), "-v", "error", "-select_streams", track,
                                   "-show_entries", "stream=duration,start_time", "-of", "json", str(path)])
    tracks = json.loads(raw)["streams"]
    if len(tracks) != 1:
        raise ValueError("Provide one unambiguous " + track + " track")
    duration = float(tracks[0].get("duration", "nan"))
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("Need finite track durations")
    return duration, float(tracks[0].get("start_time", 0))


def render(a, b, cut, out):
    if out.suffix.lower() != ".mp4" or out.is_symlink() or out.exists():
        raise ValueError("Specify a new MP4 output")
    duration, start = probe(a, "v")
    audio, offset = probe(a, "a")
    if abs(duration-audio) > .12 or abs(start-offset) > .04:
        raise ValueError("Align the speaker recording before preview")
    if not .1 <= cut <= duration-.1 or duration > 900:
        raise ValueError("Pick an interior cut in a clip up to 15 minutes")
    if probe(b, "v")[0] + .001 < duration-cut:
        raise ValueError("The second clip is too short. No looping or freeze added.")
    scale = "setpts=PTS-STARTPTS,scale=1280:720:force_original_aspect_ratio=decrease,"
    scale += "pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p"
    graph = (f"[0:v]{scale},trim=duration={cut:.6f}[a];"
             f"[1:v]{scale},trim=duration={duration-cut:.6f}[b];"
             "[a][b]concat=n=2:v=1:a=0[v];[0:a]asetpts=PTS-STARTPTS[audio]")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        target = Path(tmp) / "preview.mp4"
        subprocess.run([binary("ffmpeg"), "-nostdin", "-n", "-v", "error", "-xerror",
                        "-i", str(a), "-i", str(b), "-filter_complex", graph,
                        "-map", "[v]", "-map", "[audio]", "-map_metadata", "-1", "-map_chapters", "-1",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac",
                        "-b:a", "192k", "-movflags", "+faststart", str(target)], check=True)
        if abs(probe(target, "v")[0]-duration) > .08 or abs(probe(target, "a")[0]-audio) > .08:
            raise ValueError("Unexpected preview length")
        with target.open("rb") as src, out.open("xb") as dst:
            shutil.copyfileobj(src, dst)
    print("Preview ready. Review framing, cut timing and audio:", out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("speaker", type=Path)
    p.add_argument("cutaway", type=Path)
    p.add_argument("--at", type=float, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    try:
        render(args.speaker.resolve(), args.cutaway.resolve(), args.at, args.out.absolute())
    except (ValueError, OSError, subprocess.CalledProcessError) as e:
        p.error(str(e))
