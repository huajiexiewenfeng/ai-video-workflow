"""Wrap one local render. Exit status belongs exclusively to the renderer."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile

CORE = Path(__file__).resolve().with_name("assist.py")
KEYS = {"sync": "EDIT_SYNC_WAV", "mix": "EDIT_MIX_WAV"}


def regular(p):
    return not p.is_symlink() and p.is_file() and p.stat().st_size > 0


def fingerprint(p):
    try:
        if not p.exists() and not p.is_symlink():
            return "absent"
        if not regular(p):
            return None
        h = hashlib.sha256()
        with p.open("rb") as f:
            for block in iter(lambda: f.read(1048576), b""):
                h.update(block)
        return h.hexdigest()
    except OSError:
        return None


def assist(root, mode, args, records):
    work = root / mode
    entry = records[mode] = {"status": "unavailable"}
    cmd = [sys.executable, "-IBS", str(CORE), mode, "--work", str(work)]
    for name, value in args.items():
        if value is not None:
            cmd.extend(["--" + name, str(value)])
    try:
        with (root / (mode + ".log")).open("xb") as log:
            p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=log,
                                 stderr=subprocess.STDOUT, start_new_session=True)
            try:
                rc = p.wait(timeout=300)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                p.wait()
                raise
        entry["returncode"] = rc
        report = work / "report.json"
        if work.is_symlink() or not regular(report):
            raise ValueError("缺少有效报告")
        data = json.loads(report.read_text(encoding="utf8"))
        if not isinstance(data, dict):
            raise ValueError("报告格式错误")
        status = data.get("status")
        if rc or status != "ok":
            if rc > 0 and status in ("review", "unavailable"):
                entry["status"] = status
            else:
                entry["reason"] = "状态与退出码无效"
            return
        if mode != "qc":
            wav = work / "candidate.wav"
            if data.get("candidate") != str(wav) or not regular(wav) or wav.stat().st_nlink != 1:
                raise ValueError("候选路径或文件无效")
            entry["candidate"] = str(wav)
        entry["status"] = "ok"
        return entry.get("candidate")
    except Exception as e:
        entry["reason"] = str(e)


def check_base(video, requested):
    # Check both the named package and the resolved destination before mkdir.
    parents = (video.parent, video.parent.resolve())
    packages = [p for parent in parents for p in (parent, *parent.parents)
                if p.name.casefold() == "delivery"]
    default = packages[0].parent if packages else parents[1]
    while any(part.casefold() == "delivery" for part in default.parts):
        default = default.parent
    base = (requested or default / "checks").absolute()
    resolved = base.resolve()
    if (any(part.casefold() == "delivery" for part in base.parts + resolved.parts)
            or any(resolved.is_relative_to(p.resolve()) for p in packages)):
        raise ValueError("检查区不能位于 delivery 内")
    return resolved


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--video", required=True, type=Path)
    parser.add_argument("--checks", type=Path)
    parser.add_argument("--aspect")
    for name in ("voice", "music", "reference", "source"):
        parser.add_argument("--" + name, type=Path)
    for flag in ("off", "no-sync", "no-mix", "no-qc", "offer-candidate"):
        parser.add_argument("--" + flag, action="store_true")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    a = parser.parse_args()
    if len(a.command) < 2 or a.command[0] != "--":
        parser.error("用 -- 分隔原合片命令")
    env = os.environ.copy()
    for key in KEYS.values():
        env.pop(key, None)
    root = None
    video = a.video.absolute()
    records = {"video": str(video), "production_approval": False}
    sync = not a.no_sync and (a.reference or a.source)
    mix = not a.no_mix and (a.voice or a.music)
    if not a.off and (sync or mix or not a.no_qc):
        try:
            base = check_base(video, a.checks)
            base.mkdir(parents=True, exist_ok=True)
            root = Path(tempfile.mkdtemp(prefix="edit-", dir=base.resolve()))
        except Exception as e:
            print("检查区不可用，保留原流程，需补检", e, file=sys.stderr)
    if root:
        if sync and mix:
            records["mix"] = {"status": "review", "reason": "请先试听同步，再分步混音"}
        if sync or mix:
            mode = "sync" if sync else "mix"
            pair = dict(reference=a.reference, source=a.source) if sync else dict(voice=a.voice, music=a.music)
            if all(pair.values()):
                candidate = assist(root, mode, {k: v.absolute() for k, v in pair.items()}, records)
                if candidate and a.offer_candidate and not (sync and mix):
                    env[KEYS[mode]] = candidate
                    records["offered"] = mode
            else:
                records[mode] = {"status": "review", "reason": "输入不完整，沿用原轨"}
    qc = root and not a.no_qc
    before = fingerprint(video) if qc else None
    try:
        rc = subprocess.run(a.command[1:], env=env).returncode
    except OSError as e:
        print(e, file=sys.stderr)
        rc = 127 if isinstance(e, FileNotFoundError) else 126
    if root:
        records["render"] = rc
        if qc:
            after = fingerprint(video) if not rc else None
            if rc or video.suffix.lower() != ".mp4" or not before or after in (None, "absent", before):
                records["qc"] = {"status": "review", "reason": "渲染失败或未确认新增 MP4，需补检"}
            else:
                records["sha256"] = after
                assist(root, "qc", dict(video=video, aspect=a.aspect), records)
                if fingerprint(video) != after:
                    records["qc"] = {"status": "review", "reason": "检查期间输出改变，需补检"}
        pending = [k for k in ("sync", "mix", "qc") if records.get(k, {}).get("status", "ok") != "ok"]
        note = ("待核或补检 " + ", ".join(pending) if pending else "按原规范复核") + "，不代表生产验收"
        records["note"] = note
        print(root, note, file=sys.stderr)
        try:
            with (root / "run.json").open("x", encoding="utf8") as f:
                json.dump(records, f, ensure_ascii=False, indent=2)
        except OSError as e:
            print("记录失败，需补检", e, file=sys.stderr)
    return rc if rc >= 0 else 128 - rc


if __name__ == "__main__":
    sys.exit(main())
