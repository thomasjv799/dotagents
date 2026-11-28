#!/usr/bin/env python3
"""Package dotagents skills as Claude app plugins, one .plugin file per group.

  python3 scripts/build-plugins.py [--out DIR]

Groups come from vendor/manifest.txt ("## Design & UI" → dotagents-design-ui) plus
dotagents-mine for skills/. Each skill is copied as real files (no symlinks), and
upstream skills get their repo's LICENSE as LICENSE.upstream when they don't ship
one, so attribution travels with the copy. Re-run after updates and reinstall.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("vendor", ROOT / "scripts" / "vendor.py")
vendor = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vendor)

SKIP = {".git", ".github", "node_modules", "__pycache__", ".DS_Store", ".gitignore", ".gitmodules"}


def slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower().replace("&", " ")).strip("-")


def groups() -> list[tuple[str, str, list[Path]]]:
    out = [("mine", "My own skills (homeserver, humanizer, interview questions, update-dotagents)",
            sorted(p for p in (ROOT / "skills").iterdir() if (p / "SKILL.md").exists()))]
    for raw in vendor.MANIFEST.read_text().splitlines():
        s = raw.strip()
        if s.startswith("## "):
            out.append((slug(s[3:]), s[3:], []))
        elif s and not s.startswith("#"):
            out[-1][2].append(vendor.VENDOR / s.split("#")[0].strip())
    return [g for g in out if g[2]]


def repo_license(skill: Path) -> Path | None:
    if skill.is_relative_to(vendor.VENDOR):
        repo = vendor.VENDOR / skill.relative_to(vendor.VENDOR).parts[0]
        for n in ("LICENSE", "LICENSE.md", "LICENSE.txt"):
            if (repo / n).exists():
                return repo / n
    return None


def build(out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    version = "0.1.0"
    src = {s["dir"]: s for s in vendor.load_sources()}
    built = []
    for key, title, skills in groups():
        name = f"dotagents-{key}"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / name
            (root / ".claude-plugin").mkdir(parents=True)
            rows = []
            for sk in skills:
                fm = vendor.frontmatter(sk)
                sname = fm.get("name") or sk.name
                dest = root / "skills" / sname
                shutil.copytree(sk, dest, symlinks=False,
                                ignore=lambda d, names: [n for n in names if n in SKIP])
                lic = repo_license(sk)
                if lic and not any(dest.glob("LICENSE*")):
                    shutil.copy(lic, dest / "LICENSE.upstream")
                origin = "mine" if not sk.is_relative_to(vendor.VENDOR) else \
                    src.get(sk.relative_to(vendor.VENDOR).parts[0], {}).get("repo", "")
                rows.append(f"| `{sname}` | {origin} |")
            (root / ".claude-plugin" / "plugin.json").write_text(json.dumps({
                "name": name,
                "version": version,
                "description": f"dotagents · {title}: {len(skills)} skills from github.com/thomasjv799/dotagents",
                "author": {"name": "Thomas J Varghese"},
                "homepage": "https://github.com/thomasjv799/dotagents",
                "repository": "https://github.com/thomasjv799/dotagents",
                "license": "MIT (own skills); upstream skills keep their own licenses",
                "keywords": ["skills", "dotagents", key],
            }, indent=2) + "\n")
            (root / "README.md").write_text(
                f"# {name}\n\n{title}: {len(skills)} skills, packaged from "
                "[dotagents](https://github.com/thomasjv799/dotagents).\n"
                "Rebuild with `python3 scripts/build-plugins.py` after updating upstream skills.\n\n"
                "| Skill | Source |\n|---|---|\n" + "\n".join(rows) + "\n")
            target = out_dir / f"{name}.plugin"
            with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
                for f in sorted(root.rglob("*")):
                    if f.is_file():
                        z.write(f, f.relative_to(root))
            built.append(target)
            print(f"{target.name:34} {len(skills):3} skills  {target.stat().st_size // 1024:6} KB")
    return built


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=Path("/tmp/dotagents-plugins"))
    build(ap.parse_args().out)
