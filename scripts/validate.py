#!/usr/bin/env python3
"""Validate skills and scan the repo for things that must never be public.

Checks
  * every skills/<dir>/SKILL.md has YAML frontmatter with `name` and `description`
  * `name` is kebab-case and matches its folder
  * description is non-empty and <= 1024 chars
  * exactly one frontmatter block (catches pasted duplicates)
  * marketplace.json only references skill folders that exist
  * secret scan over every tracked text file: private / Tailscale IPs,
    cloud keys, tokens, password assignments, base64-decoded secrets

Usage: python scripts/validate.py [--root PATH]
Exit code 1 if anything fails. No third-party dependencies.
"""
from __future__ import annotations

import argparse
import ipaddress
import json
import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MAX_DESC = 1024

# --- secret patterns ---------------------------------------------------------
IPV4_RE = re.compile(r"(?<![\d.])(\d{1,3}(?:\.\d{1,3}){3})(?![\d.])")
TAILSCALE_NET = ipaddress.ip_network("100.64.0.0/10")  # validate:allow
ALLOWED_IPS = {"127.0.0.1", "0.0.0.0"}

SECRET_PATTERNS = {
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    "OpenAI/Anthropic-style key": re.compile(r"\bsk-(?:ant-)?[A-Za-z0-9_-]{20,}\b"),
    "Slack token": re.compile(r"\bxox[abpors]-[A-Za-z0-9-]{10,}\b"),
    "Telegram bot token": re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b"),
    "Private key block": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "Password assignment": re.compile(
        r"(?i)\b(?:password|passwd|pwd)\b\s*[:=]\s*[`'\"]?(?!<|\$|\{|your|changeme\b)[^\s`'\"]{6,}"
    ),
    "base64 | base64 -d": re.compile(r"echo\s+['\"][A-Za-z0-9+/=]{8,}['\"]\s*\|\s*base64\s+-d"),
    "Indian vehicle plate": re.compile(r"\b[A-Z]{2}\d{2}[A-Z]{1,2}\d{4}\b"),
}

TEXT_SUFFIXES = {".md", ".py", ".json", ".yml", ".yaml", ".toml", ".txt", ".sh", ".example", ".env", ""}
SKIP_DIRS = {".git", "node_modules", ".venv", "__pycache__", ".pytest_cache"}
# lines may opt out explicitly, e.g. inside test fixtures
ALLOW_MARKER = "validate:allow"


def parse_frontmatter(text: str) -> tuple[dict[str, str] | None, str]:
    """Minimal YAML frontmatter parser (flat key: value, optional quotes)."""
    if not text.startswith("---"):
        return None, text
    parts = text.split("\n---", 1)
    if len(parts) != 2:
        return None, text
    head = parts[0][3:]
    body = parts[1].lstrip("-").lstrip("\n")
    meta: dict[str, str] = {}
    for line in head.strip().splitlines():
        if ":" not in line or line.startswith((" ", "\t", "#")):
            continue
        key, val = line.split(":", 1)
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
            val = val[1:-1].replace('\\"', '"')
        meta[key.strip()] = val
    return meta, body


def check_skills(root: Path) -> list[str]:
    errors: list[str] = []
    skills_dir = root / "skills"
    if not skills_dir.is_dir():
        return ["skills/ directory missing"]
    for d in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
        f = d / "SKILL.md"
        rel = f.relative_to(root)
        if not f.exists():
            errors.append(f"{rel}: missing")
            continue
        text = f.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(text)
        if meta is None:
            errors.append(f"{rel}: no YAML frontmatter")
            continue
        name, desc = meta.get("name", ""), meta.get("description", "")
        if not name:
            errors.append(f"{rel}: frontmatter missing `name`")
        elif not NAME_RE.match(name):
            errors.append(f"{rel}: name '{name}' is not kebab-case")
        elif name != d.name:
            errors.append(f"{rel}: name '{name}' does not match folder '{d.name}'")
        if not desc:
            errors.append(f"{rel}: frontmatter missing `description`")
        elif len(desc) > MAX_DESC:
            errors.append(f"{rel}: description is {len(desc)} chars (max {MAX_DESC})")
        if re.match(r"\s*---\s*\n\s*name:", body):
            errors.append(f"{rel}: second frontmatter block found in body (duplicate paste?)")
    return errors


def check_marketplace(root: Path) -> list[str]:
    f = root / ".claude-plugin" / "marketplace.json"
    if not f.exists():
        return []
    try:
        data = json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return [f"marketplace.json: invalid JSON ({e})"]
    errors, seen = [], {}
    for plugin in data.get("plugins", []):
        for s in plugin.get("skills", []):
            p = (root / s).resolve()
            if not (p / "SKILL.md").exists():
                errors.append(f"marketplace.json: plugin '{plugin.get('name')}' references missing skill {s}")
            if s in seen:
                errors.append(f"marketplace.json: skill {s} is in both '{seen[s]}' and '{plugin.get('name')}'")
            seen[s] = plugin.get("name")
    return errors


def scan_secrets(root: Path) -> list[str]:
    findings: list[str] = []
    for f in root.rglob("*"):
        if not f.is_file() or any(part in SKIP_DIRS for part in f.parts):
            continue
        if f.suffix not in TEXT_SUFFIXES:
            continue
        try:
            lines = f.read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, OSError):
            continue
        rel = f.relative_to(root)
        for n, line in enumerate(lines, 1):
            if ALLOW_MARKER in line:
                continue
            for m in IPV4_RE.finditer(line):
                ip = m.group(1)
                try:
                    addr = ipaddress.ip_address(ip)
                except ValueError:
                    continue
                if ip in ALLOWED_IPS:
                    continue
                if addr.is_private or addr in TAILSCALE_NET:
                    findings.append(f"{rel}:{n}: private/Tailscale IP {ip}")
            for label, pat in SECRET_PATTERNS.items():
                if pat.search(line):
                    findings.append(f"{rel}:{n}: possible {label}")
    return findings


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=Path(__file__).resolve().parent.parent, type=Path)
    args = ap.parse_args()
    root = args.root.resolve()

    sections = {
        "Skills": check_skills(root),
        "Marketplace": check_marketplace(root),
        "Secret scan": scan_secrets(root),
    }
    failed = False
    for title, errs in sections.items():
        status = "OK" if not errs else f"{len(errs)} problem(s)"
        print(f"[{title}] {status}")
        for e in errs:
            print(f"  - {e}")
        failed |= bool(errs)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
