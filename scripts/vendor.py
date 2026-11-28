#!/usr/bin/env python3
"""Manage upstream skill sources (git submodules under vendor/).

  python scripts/vendor.py status            # sources, pinned commit, enabled skills
  python scripts/vendor.py update [REPO..]   # pull upstream, report changed/new/removed skills
  python scripts/vendor.py add owner/repo [--path SUBDIR] [--group NAME]
  python scripts/vendor.py sync              # rewrite vendor/sources.json from submodules

vendor/sources.json is the human- and agent-readable list of original sources:
URL, license, what we take from each, and the commit we are pinned to.
vendor/manifest.txt decides which upstream skills are linked by install.sh.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VENDOR = ROOT / "vendor"
SOURCES = VENDOR / "sources.json"
MANIFEST = VENDOR / "manifest.txt"


def git(*args: str, cwd: Path = ROOT, check: bool = True) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check and r.returncode:
        raise SystemExit(f"git {' '.join(args)} failed:\n{r.stderr}")
    return r.stdout.strip()


def load_sources() -> list[dict]:
    return json.loads(SOURCES.read_text()) if SOURCES.exists() else []


def save_sources(src: list[dict]) -> None:
    SOURCES.write_text(json.dumps(sorted(src, key=lambda s: s["dir"].lower()), indent=2) + "\n")


def manifest_lines() -> tuple[set[str], set[str]]:
    """(enabled paths, disabled paths) relative to vendor/."""
    on, off = set(), set()
    for raw in MANIFEST.read_text().splitlines():
        s = raw.strip()
        if not s or s.startswith("##"):
            continue
        if s.startswith("#"):
            p = s.lstrip("#").split("#")[0].strip()
            if "/" in p or "__" in p:
                off.add(os.path.normpath(p))
        else:
            on.add(os.path.normpath(s.split("#")[0].strip()))
    return on, off


def skills_in(dir_: str) -> list[str]:
    """All SKILL.md folders in a vendored repo, relative to vendor/."""
    base = VENDOR / dir_
    out = []
    for f in glob.glob(str(base / "**" / "SKILL.md"), recursive=True):
        rel = os.path.relpath(os.path.dirname(f), VENDOR)
        if "/.git/" not in f and "/node_modules/" not in f:
            out.append(os.path.normpath(rel))
    return sorted(out)


def license_of(dir_: str) -> str:
    for name in ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING"):
        f = VENDOR / dir_ / name
        if f.exists():
            head = f.read_text(errors="ignore")[:400]
            for lic in ("MIT", "Apache", "BSD", "CC BY", "GPL", "MPL"):
                if lic.lower() in head.lower():
                    return "multiple (see LICENSE)" if "two licenses" in head else lic
            return "see LICENSE"
    return "NONE (check before relying on it)"


def sync(quiet: bool = False) -> list[dict]:
    old = {s["dir"]: s for s in load_sources()}
    on, _ = manifest_lines()
    out = []
    for line in git("submodule", "status").splitlines():
        sha, path = line.strip().lstrip("+-U").split()[:2]
        d = path.removeprefix("vendor/")
        url = git("config", "-f", ".gitmodules", f"submodule.{path}.url")
        prev = old.get(d, {})
        enabled = sorted(p for p in on if p == d or p.startswith(d + "/"))
        out.append({
            "dir": d,
            "repo": url.removeprefix("https://github.com/").removesuffix(".git"),
            "url": url,
            "license": license_of(d),
            "group": prev.get("group", ""),
            "notes": prev.get("notes", ""),
            "pinned_commit": sha[:12],
            "skills_enabled": [p.removeprefix(d + "/") if p != d else "." for p in enabled],
        })
    save_sources(out)
    if not quiet:
        print(f"wrote {SOURCES.relative_to(ROOT)} ({len(out)} sources)")
    return out


def status() -> None:
    for s in sync(quiet=True):
        print(f"{s['repo']:42} {s['pinned_commit']}  {len(s['skills_enabled']):3} skills  {s['license']}")


def update(only: list[str]) -> None:
    on, off = manifest_lines()
    before = {s["dir"]: s for s in sync(quiet=True)}
    dirs = [d for d in before if not only or before[d]["repo"] in only or d in only]
    for d in dirs:
        path = f"vendor/{d}"
        old_skills = set(skills_in(d))
        old_sha = git("rev-parse", "HEAD", cwd=ROOT / path)
        git("submodule", "update", "--remote", "--depth", "1", path)
        new_sha = git("rev-parse", "HEAD", cwd=ROOT / path)
        new_skills = set(skills_in(d))
        repo = before[d]["repo"]
        if old_sha == new_sha:
            print(f"= {repo}: up to date ({new_sha[:8]})")
            continue
        print(f"↑ {repo}: {old_sha[:8]} → {new_sha[:8]}")
        changed = git("diff", "--name-only", old_sha, new_sha, cwd=ROOT / path, check=False).splitlines()
        if not changed:  # shallow clone may lack old commit: fall back to listing skills
            print("  (old commit not in shallow history; review skills manually)")
        touched = sorted({p for p in new_skills & old_skills
                          if any(c.startswith(p.removeprefix(d + "/").lstrip("./") + "/") or
                                 (p == d and c == "SKILL.md") for c in changed)})
        for p in touched:
            print(f"  ~ changed  {p}" + ("" if p in on else "  (not enabled)"))
        for p in sorted(new_skills - old_skills):
            print(f"  + NEW      {p}  → add to vendor/manifest.txt to enable")
        for p in sorted(old_skills - new_skills):
            print(f"  - REMOVED  {p}" + ("  ← enabled in manifest: remove that line" if p in on else ""))
    sync(quiet=True)
    missing = sorted(p for p in on if not (VENDOR / p / "SKILL.md").exists())
    if missing:
        print("\nmanifest entries with no SKILL.md (upstream moved/removed):")
        for p in missing:
            print("  ", p)
    print("\nnext: python scripts/validate.py && git add -A && git commit -m 'Update upstream skills'")


def add(repo: str, path: str | None, group: str) -> None:
    repo = repo.removeprefix("https://github.com/").removesuffix(".git").strip("/")
    m = re.match(r"^([\w.-]+)/([\w.-]+)(?:/(?:tree|blob)/[^/]+/(.+?))?(?:/SKILL\.md)?$", repo)
    if not m:
        raise SystemExit(f"can't parse {repo!r}; use owner/repo")
    owner, name, sub = m.groups()
    path = path or sub
    d = f"{owner}__{name}"
    if not (VENDOR / d).exists():
        git("submodule", "add", "--depth", "1", f"https://github.com/{owner}/{name}", f"vendor/{d}")
        git("config", "-f", ".gitmodules", f"submodule.vendor/{d}.shallow", "true")
    found = skills_in(d)
    if path:
        found = [p for p in found if p == os.path.normpath(f"{d}/{path}") or p.startswith(os.path.normpath(f"{d}/{path}") + "/")]
    on, off = manifest_lines()
    new = [p for p in found if p not in on and p not in off]
    with MANIFEST.open("a") as f:
        f.write(f"\n## {group}\n" + "".join(p + "\n" for p in new))
    src = sync(quiet=True)
    for s in src:
        if s["dir"] == d and group:
            s["group"] = group
    save_sources(src)
    print(f"added {owner}/{name}: {len(new)} skill(s) enabled in manifest")
    for p in new:
        print("  +", p)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("sync")
    u = sub.add_parser("update"); u.add_argument("repos", nargs="*")
    a = sub.add_parser("add"); a.add_argument("repo"); a.add_argument("--path"); a.add_argument("--group", default="Other")
    args = ap.parse_args()
    os.chdir(ROOT)
    {"status": status, "sync": lambda: sync()}.get(args.cmd, lambda: None)()
    if args.cmd == "update":
        update(args.repos)
    elif args.cmd == "add":
        add(args.repo, args.path, args.group)


if __name__ == "__main__":
    sys.exit(main())
