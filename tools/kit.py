"""Preview and copy selected skills to an explicit folder. No downloads."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "skills"


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def check(root):
    files = {}
    for file in sorted(root.rglob("*")):
        if file.is_symlink():
            raise ValueError("Symlink not supported: " + str(file))
        if not file.is_file() or file.name == ".DS_Store" or "__pycache__" in file.parts:
            continue
        files[file.relative_to(root).as_posix()] = digest(file)
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*", help="Public folder names")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--target", type=Path, help="Skill parent directory")
    parser.add_argument("--apply", action="store_true", help="Write new directories only")
    args = parser.parse_args()
    expected = json.loads((ROOT / "skills.lock.json").read_text(encoding="utf-8"))
    if SOURCE.is_symlink() or check(SOURCE) != expected:
        raise ValueError("Skill files changed or missing. Re-extract the original archive.")
    available = {p.split("/")[0] for p in expected if p.endswith("/SKILL.md")}
    for name in available:
        if "name: " + name not in (SOURCE / name / "SKILL.md").read_text(encoding="utf-8").splitlines():
            raise ValueError("Skill metadata mismatch: " + name)
    if args.all and args.names:
        parser.error("Choose names or --all")
    names = sorted(available if args.all else set(args.names))
    if not names and not args.apply:
        print("Verified", len(available), "skills,", len(expected), "files")
        print("\n".join(sorted(available)))
        return
    if not args.target or not names or set(names) - available:
        parser.error("Provide known skill names or --all, and --target")
    target = args.target.expanduser().resolve()
    if SOURCE == target or SOURCE in target.parents:
        raise ValueError("Use a separate destination")
    plan = []
    for name in names:
        dest = target / name
        if dest.is_symlink() or dest.exists():
            raise ValueError("Already exists, nothing installed: " + str(dest))
        plan.append((name, dest))
    for name, dest in plan:
        print("Install" if args.apply else "Preview", dest)
    if not args.apply:
        return
    target.mkdir(parents=True, exist_ok=True)
    created = []
    try:
        for name, dest in plan:
            dest.mkdir()
            created.append(dest)
            wanted = {p.split("/", 1)[1]: h for p, h in expected.items() if p.startswith(name + "/")}
            for path, sha in wanted.items():
                out = dest / path
                out.parent.mkdir(parents=True, exist_ok=True)
                with out.open("xb") as f:
                    f.write((SOURCE / name / path).read_bytes())
            if check(dest) != wanted:
                raise ValueError("Copy mismatch: " + name)
    except BaseException:
        for dest in reversed(created):
            shutil.rmtree(dest)
        raise
    print("Verified installed copies:", len(created))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as e:
        sys.exit(str(e))
