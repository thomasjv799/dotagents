# dotagents

Dotfiles for AI agents: my personal skills and plugins, kept in one place so they
move with me across tools. Switching from Codex to Claude Code (or back, or to a
new machine) is a clone and one command.

```bash
git clone https://github.com/thomasjv799/dotagents ~/dotagents
~/dotagents/scripts/install.sh          # links every skill into every supported tool
```

Skills use the open `SKILL.md` format (a folder with YAML frontmatter, markdown
instructions and optional scripts or references), which Claude Code, Codex and
others all read. Nothing is written per tool, so nothing has to be ported.

## Where it plugs in

| Tool | How | Skills location |
|---|---|---|
| Claude Code | `install.sh claude`, or the plugin marketplace below | `~/.claude/skills/` |
| OpenAI Codex (CLI, IDE, app) | `install.sh codex` | `~/.agents/skills/` |
| LangGraph / LangChain | `adapters/langgraph/skill_loader.py` | loaded from `skills/` |
| Anything else | point it at `skills/`, or add a target to `install.sh` | — |

`install.sh` symlinks each skill folder, so a `git pull` updates every tool at once.
Skills you keep outside the repo are left alone. Useful flags: `--list`,
`--uninstall`, or name tools (`install.sh codex`). Override a location with
`CLAUDE_SKILLS_DIR` / `CODEX_SKILLS_DIR`.

### Claude Code plugin marketplace

```text
/plugin marketplace add thomasjv799/dotagents
/plugin install writing@dotagents
```

Plugins `homelab`, `writing` and `ml-hiring` just point at folders in `skills/`.

### LangGraph

```python
from skill_loader import discover_skills, make_skill_tools, skills_index_prompt
from langgraph.prebuilt import create_react_agent

skills = discover_skills("skills")
agent = create_react_agent(
    model,
    tools=[*make_skill_tools(skills), *my_tools],
    prompt=skills_index_prompt(skills),
)
```

Only names and descriptions go into the prompt. The agent calls `load_skill` when a
task matches, and `read_skill_file` for bundled references. See
`adapters/langgraph/example_agent.py` for a Bedrock example.

## Skills

| Skill | What it's for |
|---|---|
| `homeserver` | Run my Tailscale home server: transfers, Jellyfin, Postgres stack, runners |
| `humanizer` | Strip AI-writing tells from prose without changing what it says |
| `interview-question-generator` | Scenario-based interview question banks for AI/ML/Cloud roles |

## Layout

```
skills/                  one folder per skill (the source of truth)
adapters/langgraph/      SKILL.md → LangChain tools + prompt index
mcp-servers/             my own MCP servers (coming)
.claude-plugin/          Claude Code marketplace manifest
scripts/install.sh       link skills into each tool
scripts/validate.py      frontmatter lint + secret scan
```

## Adding a skill

1. Create `skills/<kebab-name>/SKILL.md` with `name` (same as the folder) and
   `description`. The description decides when the skill fires, so state concretely
   *when to use it*, with the key trigger words first.
2. Put long docs in `references/` and helpers in `scripts/` inside the skill folder.
3. Optionally add it to a plugin in `.claude-plugin/marketplace.json`.
4. Run `python scripts/validate.py`, commit, then `install.sh` on each machine.

## No secrets in this repo

This repo is public. Machine-specific values (IPs, users, paths) live in local
gitignored files such as `~/.config/dotagents/homeserver.env`, and each skill ships an
`.env.example`. Passwords stay in a password manager. `validate.py` blocks private
and Tailscale IPs, API keys, tokens, password assignments and similar on every
commit (`./scripts/install-hooks.sh`, once per clone) and in CI. If a line really
needs to pass the scan, such as a test fixture, add `validate:allow` to it.

## Credits

`humanizer` builds on Wikipedia's
[Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) guide.

## License

MIT
