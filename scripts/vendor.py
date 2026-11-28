#!/usr/bin/env python3
"""Manage upstream skill sources (git submodules under vendor/).

  python scripts/vendor.py status            # sources, pinned commit, enabled skills
  python scripts/vendor.py update [REPO..]   # pull upstream locally, report changed/new/removed skills
  python scripts/vendor.py report --base REF # markdown report of submodule moves since REF (used on PRs)
  python scripts/vendor.py add owner/repo [--path SUBDIR] [--group NAME]
  python scripts/vendor.py sync              # rewrite vendor/sources.json from submodules
  python scripts/vendor.py catalog           # regenerate the skill catalog in README.md

vendor/sources.json is the human- and agent-readable list of original sources:
URL, license, what we take from each, and the commit/date we are pinned to.
vendor/manifest.txt decides which upstream skills install.sh links.
Day to day, Renovate moves the pins via weekly PRs (.github/renovate.json) and the
skills-report workflow runs `report` + `sync` on them.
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

# Added lines in third-party skill files that deserve a human look before merging.
RISK = {
    "pipes a download into a shell": re.compile(r"(curl|wget)[^\n|]*\|\s*(sudo\s+)?(ba|z)?sh\b"),
    "decodes base64": re.compile(r"base64\s+(-d|--decode)|atob\("),
    "tells the agent to override instructions": re.compile(
        r"(?i)ignore\s+(all\s+)?(previous|prior|above|system)\s+(instructions|prompts?)|disregard\s+(the\s+)?(user|system)"),
    "touches credentials": re.compile(r"\.ssh/|id_rsa|id_ed25519|\.aws/credentials|\.netrc|keychain|\.env\b"),
    "dynamic code execution": re.compile(r"\beval\s*\(|\bexec\s*\(|subprocess\.[a-z_]+\([^)]*shell\s*=\s*True"),
    "auto-approves / skips permissions": re.compile(r"(?i)--dangerously-skip-permissions|bypassPermissions|--yolo\b"),
}
URL_RE = re.compile(r"https?://([A-Za-z0-9.-]+\.[A-Za-z]{2,})")
COMMON_HOSTS = {"github.com", "raw.githubusercontent.com", "docs.anthropic.com", "code.claude.com",
                "developer.mozilla.org", "www.w3.org", "example.com", "localhost", "npmjs.com", "www.npmjs.com"}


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
    out = []
    for f in glob.glob(str(VENDOR / dir_ / "**" / "SKILL.md"), recursive=True):
        if "/.git/" not in f and "/node_modules/" not in f:
            out.append(os.path.normpath(os.path.relpath(os.path.dirname(f), VENDOR)))
    return sorted(out)


def license_of(dir_: str) -> str:
    for name in ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING"):
        f = VENDOR / dir_ / name
        if f.exists():
            head = f.read_text(errors="ignore")[:400]
            if "two licenses" in head:
                return "multiple (see LICENSE)"
            for lic in ("MIT", "Apache", "BSD", "CC BY", "GPL", "MPL"):
                if lic.lower() in head.lower():
                    return lic
            return "see LICENSE"
    return "NONE (check before relying on it)"


def submodules(ref: str | None = None) -> dict[str, str]:
    """vendor dir -> commit sha, from the index (ref=None) or from a tree-ish."""
    if ref is None:
        rows = [l.strip().lstrip("+-U").split()[:2] for l in git("submodule", "status").splitlines()]
        return {p.removeprefix("vendor/"): sha for sha, p in rows}
    out = {}
    for line in git("ls-tree", ref, "vendor/", check=False).splitlines():
        meta, path = line.split("\t", 1)
        mode, typ, sha = meta.split()
        if typ == "commit":
            out[path.removeprefix("vendor/")] = sha
    return out


def sync(quiet: bool = False) -> list[dict]:
    old = {s["dir"]: s for s in load_sources()}
    on, _ = manifest_lines()
    out = []
    for d, sha in submodules().items():
        path = f"vendor/{d}"
        url = git("config", "-f", ".gitmodules", f"submodule.{path}.url")
        prev = old.get(d, {})
        date = git("log", "-1", "--format=%cs", sha, cwd=ROOT / path, check=False) or prev.get("pinned_date", "")
        enabled = sorted(p for p in on if p == d or p.startswith(d + "/"))
        out.append({
            "dir": d,
            "repo": url.removeprefix("https://github.com/").removesuffix(".git"),
            "url": url,
            "license": license_of(d),
            "group": prev.get("group", ""),
            "notes": prev.get("notes", ""),
            "pinned_commit": sha[:12],
            "pinned_date": date,
            "skills_enabled": [p.removeprefix(d + "/") if p != d else "." for p in enabled],
        })
    save_sources(out)
    if not quiet:
        print(f"wrote {SOURCES.relative_to(ROOT)} ({len(out)} sources)")
    return out


def status() -> None:
    for s in sync(quiet=True):
        print(f"{s['repo']:42} {s['pinned_commit']}  {s['pinned_date']:10}  "
              f"{len(s['skills_enabled']):3} skills  {s['license']}")


# --- diffing a submodule move ---------------------------------------------------

def ensure_commit(d: str, sha: str) -> bool:
    cwd = ROOT / "vendor" / d
    if git("cat-file", "-t", sha, cwd=cwd, check=False) == "commit":
        return True
    git("fetch", "-q", "--depth", "1", "origin", sha, cwd=cwd, check=False)
    return git("cat-file", "-t", sha, cwd=cwd, check=False) == "commit"


def skill_of(path: str, skills: list[str], d: str) -> str | None:
    """Map a changed file (relative to the repo) to the skill folder containing it."""
    best = None
    for s in skills:
        rel = s.removeprefix(d).lstrip("/") or "."
        if rel == "." or path == rel or path.startswith(rel + "/"):
            if best is None or len(s) > len(best):
                best = s
    return best


def diff_move(d: str, old: str, new: str) -> dict:
    """Changed/new/removed skills and risky added lines between two commits of vendor/<d>."""
    cwd = ROOT / "vendor" / d
    have_old = ensure_commit(d, old) and ensure_commit(d, new)
    now = skills_in(d)
    res = {"changed": [], "new": [], "removed": [], "risks": [], "hosts": set(), "full": have_old}
    if not have_old:
        return res
    old_skills = sorted(os.path.normpath(f"{d}/{os.path.dirname(p)}" if os.path.dirname(p) else d)
                        for p in git("ls-tree", "-r", "--name-only", old, cwd=cwd).splitlines()
                        if os.path.basename(p) == "SKILL.md")
    res["new"] = sorted(set(now) - set(old_skills))
    res["removed"] = sorted(set(old_skills) - set(now))
    changed_files = git("diff", "--name-only", old, new, cwd=cwd).splitlines()
    res["changed"] = sorted({s for f in changed_files if (s := skill_of(f, now, d))} - set(res["new"]))
    # scan only lines added inside skill folders
    patch = git("diff", "-U0", old, new, "--", *[s.removeprefix(d).lstrip("/") or "." for s in now], cwd=cwd, check=False)
    file = ""
    for line in patch.splitlines():
        if line.startswith("+++ b/"):
            file = line[6:]
        elif line.startswith("+") and not line.startswith("+++"):
            for label, pat in RISK.items():
                if pat.search(line):
                    res["risks"].append((file, label, line[1:].strip()[:160]))
            res["hosts"].update(h for h in URL_RE.findall(line) if h.lower() not in COMMON_HOSTS)
    return res


def update(only: list[str]) -> None:
    on, _ = manifest_lines()
    src = {s["dir"]: s for s in sync(quiet=True)}
    for d in [d for d in src if not only or src[d]["repo"] in only or d in only]:
        old = git("rev-parse", "HEAD", cwd=ROOT / "vendor" / d)
        git("submodule", "update", "--remote", "--depth", "1", f"vendor/{d}")
        new = git("rev-parse", "HEAD", cwd=ROOT / "vendor" / d)
        if old == new:
            print(f"= {src[d]['repo']}: up to date ({new[:8]})")
            continue
        print(f"↑ {src[d]['repo']}: {old[:8]} → {new[:8]}")
        print_move(diff_move(d, old, new), on)
    sync(quiet=True)
    print("\nnext: python scripts/validate.py && git add -A && git commit -m 'Update upstream skills'")


def print_move(r: dict, on: set[str]) -> None:
    if not r["full"]:
        print("  (couldn't fetch old commit; review skills manually)")
    for p in r["changed"]:
        print(f"  ~ changed  {p}" + ("" if p in on else "  (not enabled)"))
    for p in r["new"]:
        print(f"  + NEW      {p}" + ("  (already in manifest)" if p in on else "  → add to vendor/manifest.txt to enable"))
    for p in r["removed"]:
        print(f"  - REMOVED  {p}" + ("  ← enabled in manifest: remove that line" if p in on else ""))
    for f, label, text in r["risks"]:
        print(f"  ! {label}: {f}: {text}")


def report(base: str) -> int:
    """Markdown report for a PR that moves submodule pins. Exit 1 if risky lines were added."""
    on, _ = manifest_lines()
    before, after = submodules(base), submodules()
    src = {s["dir"]: s for s in load_sources()}
    moved = [(d, before.get(d), sha) for d, sha in after.items() if before.get(d) != sha]
    lines = ["## Upstream skill changes", ""]
    if not moved:
        print("\n".join(lines + ["No submodule pins moved."]))
        return 0
    flagged = 0
    for d, old, new in moved:
        repo = src.get(d, {}).get("repo", d)
        if old is None:
            lines += [f"### ➕ `{repo}` (new source)", ""]
            lines += [f"- {p}{'' if p in on else ' _(not enabled)_'}" for p in skills_in(d)] + [""]
            continue
        r = diff_move(d, old, new)
        lines += [f"### `{repo}` [{old[:8]}…{new[:8]}](https://github.com/{repo}/compare/{old}...{new})", ""]
        if not r["full"]:
            lines += ["_Couldn't fetch the old commit; review on GitHub via the compare link._", ""]
        enabled_changed = [p for p in r["changed"] if p in on]
        rows = ([f"| ~ changed | `{p}` | {'linked' if p in on else 'not enabled'} |" for p in r["changed"]] +
                [f"| + new | `{p}` | {'linked (already in manifest)' if p in on else 'add to `vendor/manifest.txt` to enable'} |" for p in r["new"]] +
                [f"| − removed | `{p}` | {'**remove from manifest**' if p in on else ''} |" for p in r["removed"]])
        if rows:
            lines += ["| | Skill | |", "|---|---|---|", *rows, ""]
        else:
            lines += ["No skill files changed (repo housekeeping only).", ""]
        if r["risks"]:
            flagged += len(r["risks"])
            lines += ["**⚠️ Review these added lines before merging:**", ""]
            lines += [f"- {label} in `{f}`: `{t}`" for f, label, t in r["risks"]] + [""]
        if r["hosts"]:
            lines += ["New external hosts referenced: " + ", ".join(f"`{h}`" for h in sorted(r["hosts"])), ""]
        if not enabled_changed and not r["new"] and not r["removed"] and not r["risks"]:
            lines += ["_Nothing linked is affected; safe to merge._", ""]
    lines += ["---", f"{len(moved)} source(s) moved, {flagged} line(s) flagged. "
              "`sources.json` refreshed by the workflow."]
    print("\n".join(lines))
    return 1 if flagged else 0


# --- README catalog ------------------------------------------------------------

def frontmatter(skill_dir: Path) -> dict[str, str]:
    """name/description from SKILL.md, handling quoted and |/> block scalars."""
    text = (skill_dir / "SKILL.md").read_text(encoding="utf-8", errors="ignore")
    if not text.startswith("---"):
        return {}
    head = text[3:].split("\n---", 1)[0].splitlines()
    out, i = {}, 0
    while i < len(head):
        line = head[i]
        m = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if m:
            key, val = m.groups()
            if val in ("|", ">", "|-", ">-", ">+", "|+"):
                block = []
                while i + 1 < len(head) and (head[i + 1].startswith((" ", "\t")) or not head[i + 1].strip()):
                    i += 1
                    block.append(head[i].strip())
                val = " ".join(b for b in block if b)
            out[key] = val.strip().strip("\"'")
        i += 1
    return out


def short(desc: str, n: int = 120) -> str:
    desc = re.sub(r"\s+", " ", desc).replace("|", "\\|")
    first = re.split(r"(?<=[.!?])\s", desc, maxsplit=1)[0]
    s = first if len(first) <= n else desc[:n].rsplit(" ", 1)[0] + "…"
    return s


def catalog() -> str:
    """Markdown catalog of every linked skill, grouped like vendor/manifest.txt."""
    groups: list[tuple[str, list[str]]] = [("My skills", [])]
    for d in sorted((ROOT / "skills").iterdir()):
        if (d / "SKILL.md").exists():
            groups[0][1].append(f"skills/{d.name}")
    for raw in MANIFEST.read_text().splitlines():
        s = raw.strip()
        if s.startswith("## "):
            title = s[3:]
            if not groups or groups[-1][0] != title:
                groups.append((title, []))
        elif s and not s.startswith("#"):
            groups[-1][1].append(f"vendor/{s.split('#')[0].strip()}")
    src = {s["dir"]: s for s in load_sources()}
    total = sum(len(g[1]) for g in groups)
    lines = [f"**{total} skills** across {len(src)} upstream sources plus my own. "
             "Click a group to expand.", ""]
    for title, paths in groups:
        if not paths:
            continue
        lines += [f"<details{' open' if title == 'My skills' else ''}>",
                  f"<summary><b>{title}</b> · {len(paths)} skills</summary>", "",
                  "| Skill | What it does | Source |", "|---|---|---|"]
        for p in paths:
            fm = frontmatter(ROOT / p)
            name = fm.get("name") or Path(p).name
            if p.startswith("skills/"):
                where = f"[mine](skills/{Path(p).name})"
            else:
                d, _, sub = p.removeprefix("vendor/").partition("/")
                repo = src.get(d, {}).get("repo", d.replace("__", "/"))
                url = f"https://github.com/{repo}" + (f"/tree/HEAD/{sub}" if sub and sub != "." else "")
                where = f"[{repo}]({url})"
            lines.append(f"| `{name}` | {short(fm.get('description', ''))} | {where} |")
        lines += ["", "</details>", ""]
    return "\n".join(lines).rstrip() + "\n"


def write_catalog() -> bool:
    readme = ROOT / "README.md"
    text = readme.read_text()
    start, end = "<!-- catalog:start -->", "<!-- catalog:end -->"
    if start not in text:
        raise SystemExit("README.md has no <!-- catalog:start --> marker")
    pre, rest = text.split(start, 1)
    post = rest.split(end, 1)[1]
    new = f"{pre}{start}\n{catalog()}{end}{post}"
    total = len(re.findall(r"^\| `", catalog(), re.M))
    new = re.sub(r"badge/skills-\d+-", f"badge/skills-{total}-", new)
    changed = new != text
    readme.write_text(new)
    print("README catalog " + ("updated" if changed else "already up to date"))
    return changed


def add(repo: str, path: str | None, group: str) -> None:
    repo = repo.removeprefix("https://github.com/").removeprefix("http://github.com/").removesuffix(".git").strip("/")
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
        want = os.path.normpath(f"{d}/{path}")
        found = [p for p in found if p == want or p.startswith(want + "/")]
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


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("sync")
    sub.add_parser("catalog")
    u = sub.add_parser("update"); u.add_argument("repos", nargs="*")
    r = sub.add_parser("report"); r.add_argument("--base", default="origin/main")
    a = sub.add_parser("add"); a.add_argument("repo"); a.add_argument("--path"); a.add_argument("--group", default="Other")
    args = ap.parse_args()
    os.chdir(ROOT)
    if args.cmd == "status":
        status()
    elif args.cmd == "sync":
        sync()
    elif args.cmd == "catalog":
        write_catalog()
    elif args.cmd == "update":
        update(args.repos)
    elif args.cmd == "report":
        return report(args.base)
    elif args.cmd == "add":
        add(args.repo, args.path, args.group)
    return 0


if __name__ == "__main__":
    sys.exit(main())
