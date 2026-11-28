"""Load SKILL.md skills into LangChain / LangGraph agents.

Same progressive-disclosure pattern Claude uses:
  1. Only each skill's `name` + `description` go into the system prompt.
  2. The model calls `load_skill(name)` when a task matches; the full body comes back
     as a tool result.
  3. Extra files bundled with a skill (references/, scripts/) are read on demand
     with `read_skill_file(name, path)`.

The core (discovery, parsing, prompt index) has no dependencies.
`langchain-core` is needed only for `make_skill_tools()`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

__all__ = ["Skill", "discover_skills", "skills_index_prompt", "make_skill_tools"]


def _parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---"):
        raise ValueError("SKILL.md must start with YAML frontmatter")
    head, sep, body = text[3:].partition("\n---")
    if not sep:
        raise ValueError("unterminated frontmatter")
    meta: dict[str, str] = {}
    for line in head.strip().splitlines():
        if ":" not in line or line.startswith((" ", "\t", "#")):
            continue
        k, v = line.split(":", 1)
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1].replace('\\"', '"')
        meta[k.strip()] = v
    return meta, body.lstrip("-").lstrip("\n")


@dataclass
class Skill:
    name: str
    description: str
    path: Path  # skill folder
    _body: str | None = field(default=None, repr=False)

    @property
    def body(self) -> str:
        if self._body is None:
            _, self._body = _parse_frontmatter((self.path / "SKILL.md").read_text(encoding="utf-8"))
        return self._body

    def resources(self) -> list[str]:
        """Relative paths of bundled files other than SKILL.md."""
        return sorted(
            str(p.relative_to(self.path))
            for p in self.path.rglob("*")
            if p.is_file() and p.name != "SKILL.md" and not p.name.startswith(".")
        )

    def read_resource(self, rel: str) -> str:
        target = (self.path / rel).resolve()
        if not target.is_relative_to(self.path.resolve()) or not target.is_file():
            raise FileNotFoundError(f"{rel!r} is not a file inside skill {self.name!r}")
        return target.read_text(encoding="utf-8")


def discover_skills(root: str | Path, only: list[str] | None = None) -> dict[str, Skill]:
    """Find every <root>/<name>/SKILL.md. `only` limits to the given names."""
    root = Path(root)
    skills: dict[str, Skill] = {}
    for f in sorted(root.glob("*/SKILL.md")):
        meta, _ = _parse_frontmatter(f.read_text(encoding="utf-8"))
        name = meta.get("name") or f.parent.name
        if only and name not in only:
            continue
        if not meta.get("description"):
            raise ValueError(f"{f}: missing description")
        skills[name] = Skill(name=name, description=meta["description"], path=f.parent)
    return skills


def skills_index_prompt(skills: dict[str, Skill]) -> str:
    """System-prompt block listing available skills (names + descriptions only)."""
    lines = [
        "You have skills: packaged instructions for specific kinds of task.",
        "When a task matches a skill's description, call `load_skill` with its name",
        "BEFORE doing the task, then follow the instructions it returns.",
        "",
        "<available_skills>",
    ]
    lines += [f"- {s.name}: {s.description}" for s in skills.values()]
    lines.append("</available_skills>")
    return "\n".join(lines)


def make_skill_tools(skills: dict[str, Skill]):
    """Return [load_skill, read_skill_file] as LangChain tools."""
    from langchain_core.tools import tool  # lazy import

    names = ", ".join(skills) or "(none)"

    @tool
    def load_skill(name: str) -> str:
        """Load the full instructions for a skill by name."""
        s = skills.get(name)
        if s is None:
            return f"Unknown skill {name!r}. Available: {names}"
        res = s.resources()
        extra = ("\n\nBundled files (read with read_skill_file): " + ", ".join(res)) if res else ""
        return s.body + extra

    @tool
    def read_skill_file(name: str, path: str) -> str:
        """Read a file bundled with a skill, e.g. references/guide.md."""
        s = skills.get(name)
        if s is None:
            return f"Unknown skill {name!r}. Available: {names}"
        try:
            return s.read_resource(path)
        except FileNotFoundError as e:
            return str(e)

    load_skill.description += f" Available: {names}."
    return [load_skill, read_skill_file]
