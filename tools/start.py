"""First cut. Only trusted local files, no downloads or package installation."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

PREVIEW = Path(__file__).resolve().parents[1] / "skills/av-reference-cut/scripts/preview.py"


def check():
    paths = {}
    for name in ("ffmpeg", "ffprobe"):
        path = shutil.which(name, path=os.environ.get("AV_FFMPEG_BIN"))
        if not path:
            raise ValueError(f"找不到 {name}。请安装 FFmpeg 和 ffprobe 并加入 PATH，见 docs/run.md")
        subprocess.run([path, "-version"], stdout=subprocess.DEVNULL, check=True)
        paths[name] = path
    encoders = subprocess.check_output([paths["ffmpeg"], "-hide_banner", "-encoders"])
    for codec in (b"libx264", b"aac"):
        if codec not in encoders.split():
            raise ValueError("FFmpeg 缺少编码器 " + codec.decode())
    if not PREVIEW.is_file():
        raise ValueError("缺少剪辑脚本，请解压完整仓库")
    print("已找到 FFmpeg、ffprobe、libx264 和 AAC。", flush=True)
    return paths["ffmpeg"]


def sample(ff, folder):
    a, b = folder / "a.mp4", folder / "b.mp4"
    base = [ff, "-nostdin", "-v", "error", "-n", "-f", "lavfi", "-i"]
    subprocess.run([*base, "testsrc2=s=640x360:r=30", "-f", "lavfi", "-i",
                    "anullsrc=r=48000:cl=mono", "-t", "4", "-c:v", "libx264",
                    "-c:a", "aac", str(a)], check=True)
    subprocess.run([*base, "smptebars=s=640x360:r=30", "-t", "3",
                    "-c:v", "libx264", str(b)], check=True)
    return a, b


def main():
    p = argparse.ArgumentParser(description="两镜头剪辑，保留第一段声音。只处理本机文件。")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="只检查环境")
    group.add_argument("--demo", action="store_true", help="生成四秒静音测试片")
    p.add_argument("clips", nargs="*", type=Path, help="讲话视频和补充画面，依次填写")
    p.add_argument("--at", type=float, help="从讲话开头算起的切换秒数")
    p.add_argument("--out", type=Path, help="新 MP4 的路径，默认保存在 work 目录")
    args = p.parse_args()
    if args.demo or args.check:
        if args.clips or args.at is not None or (args.check and args.out):
            p.error("自检和示例无需传入素材或切点")
    elif len(args.clips) != 2 or args.at is None:
        p.error('先用 --demo，或指定 "讲话.mp4" "空镜.mp4" --at 4.8')
    try:
        ff = check()
        if args.check:
            return
        out = args.out or Path("work", "demo.mp4" if args.demo else "preview.mp4")
        if out.suffix.lower() != ".mp4" or out.is_symlink() or out.exists():
            raise ValueError('请用 --out "work/第二版.mp4" 指定尚不存在的 MP4 文件')
        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            a, b = sample(ff, Path(tmp)) if args.demo else args.clips
            cut = 2 if args.demo else args.at
            status = subprocess.run([sys.executable, "-B", "-X", "utf8", str(PREVIEW),
                                     str(a), str(b), "--at", str(cut), "--out", str(out)])
            if status.returncode:
                p.error("预览未完成。检查上方提示，常见原因见 docs/run.md")
        print("请打开", out.absolute())
        print("示例全程静音，第 2 秒换成彩条。" if args.demo else "请复听切点附近的讲话，并检查构图。")
    except (ValueError, OSError, subprocess.CalledProcessError) as err:
        p.error(str(err))


if __name__ == "__main__":
    main()
