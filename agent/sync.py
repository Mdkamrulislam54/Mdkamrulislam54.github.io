"""
One command to sync everything from a resume.

    python agent/sync.py --resume "C:\\path\\to\\Resume.pdf"
        parse the resume, update agent/profile.json, rebuild the site + README

    python agent/sync.py --resume "..." --push
        ... then copy the result into the deploy repos and push

    python agent/sync.py --push
        rebuild from the current profile.json and push

    python agent/sync.py --check
        fail (exit 1) if the built output differs from what is committed
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "agent" / "config.json").read_text(encoding="utf-8"))


def run(cmd: list[str], cwd: Path | None = None) -> int:
    print("$ " + " ".join(cmd))
    return subprocess.call(cmd, cwd=str(cwd or ROOT))


def parse(resume: Path, apply: bool) -> int:
    cmd = [sys.executable, str(ROOT / "agent" / "parse_resume.py"), str(resume)]
    if apply:
        cmd.append("--apply")
    return run(cmd)


def build(strict: bool = True, site_only: bool = False) -> int:
    cmd = [sys.executable, str(ROOT / "agent" / "build.py"), "--strict"]
    if site_only:
        cmd.append("--site-only")
    return run(cmd)


def copy_resume(resume: Path) -> None:
    target = ROOT / CONFIG["site"]["cv"]
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(resume, target)
    print(f"copied resume -> {target.relative_to(ROOT)}")


def git(repo: Path, *args: str) -> int:
    return run(["git", "-C", str(repo), *args])


def push_site(message: str) -> int:
    repo = Path(CONFIG["deploy"]["site_repo"])
    if not repo.exists():
        print(f"! site repo not found: {repo}")
        return 1
    for entry in ROOT.iterdir():
        if entry.name in {".git"}:
            continue
        target = repo / entry.name
        if entry.is_dir():
            shutil.copytree(entry, target, dirs_exist_ok=True)
        else:
            shutil.copyfile(entry, target)
    code = git(repo, "add", "-A")
    if code:
        return code
    changed = subprocess.run(
        ["git", "-C", str(repo), "diff", "--cached", "--quiet"], cwd=str(repo)
    ).returncode
    if changed == 0:
        print("site: nothing to commit")
        return 0
    code = git(repo, "commit", "-m", message)
    if code:
        return code
    return git(repo, "push", "origin", "main")


def push_readme(message: str) -> int:
    repo = Path(CONFIG["deploy"]["readme_repo"])
    if not repo.exists():
        print(f"! README repo not found: {repo}")
        return 1
    generated = Path(CONFIG["readme"]["path"])
    target = repo / "README.md"
    if generated.resolve() != target.resolve():
        shutil.copyfile(generated, target)
    code = git(repo, "add", "-A")
    if code:
        return code
    changed = subprocess.run(
        ["git", "-C", str(repo), "diff", "--cached", "--quiet"], cwd=str(repo)
    ).returncode
    if changed == 0:
        print("readme: nothing to commit")
        return 0
    code = git(repo, "commit", "-m", message)
    if code:
        return code
    return git(repo, "push", "origin", "main")


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync the portfolio from a resume")
    parser.add_argument("--resume", type=Path, help="path to the new resume (.pdf or .docx)")
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--push", action="store_true", help="commit and push both repos")
    parser.add_argument("--message", default="Sync portfolio from resume")
    parser.add_argument("--dry-run", action="store_true", help="parse and show the diff only")
    parser.add_argument("--check", action="store_true", help="fail if the site is out of date")
    args = parser.parse_args()

    if args.check:
        before = (ROOT / "index.html").read_text(encoding="utf-8")
        build()
        after = (ROOT / "index.html").read_text(encoding="utf-8")
        if before != after:
            print("index.html was out of date (rebuilt now)")
            return 1
        print("up to date")
        return 0

    if args.resume:
        if not args.resume.exists():
            raise SystemExit(f"resume not found: {args.resume}")
        code = parse(args.resume, apply=not args.dry_run)
        if code:
            print("! could not read the resume — nothing was changed")
            return code
        if args.dry_run:
            print("dry run: profile.json not modified")
            return 0
        copy_resume(args.resume)

    if not args.no_build:
        code = build(strict=True)
        if code:
            return code

    if args.push:
        code = push_site(args.message)
        if code:
            return code
        code = push_readme(args.message)
        if code:
            return code

    return 0


if __name__ == "__main__":
    sys.exit(main())
