# agent-toolkit

My skills and plugins for agentic frameworks. One source of truth, many runtimes:

- **Claude Code / Claude apps**: installable as a plugin marketplace
- **LangGraph / LangChain**: through a small loader in `adapters/langgraph`
- **Anything else**: skills are plain `SKILL.md` folders (YAML frontmatter + markdown), the common Agent Skills format

## Layout

```
skills/                  framework-agnostic skills (the core asset)
  homeserver/            run my Tailscale home server (host details via local env file)
  humanizer/             strip AI-writing tells from prose
  interview-question-generator/   scenario-based AI/ML/Cloud interview banks
adapters/langgraph/      SKILL.md → LangChain tools + system-prompt index
mcp-servers/             my own MCP servers (coming)
.claude-plugin/marketplace.json   plugin bundles over skills/
scripts/validate.py      frontmatter lint + secret scan (runs in CI and as a pre-commit hook)
```

## Use with Claude Code

```text
/plugin marketplace add thomasjv799/agent-toolkit
/plugin install writing@thomasjv799-agent-toolkit
```

Plugins: `homelab`, `writing`, `ml-hiring`. Each one points at folders in `skills/`,
so nothing is duplicated.

## Use with LangGraph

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

Only names and descriptions go into the prompt. The agent calls `load_skill` to pull
in a full skill when it needs one, and `read_skill_file` for bundled references.
See `adapters/langgraph/example_agent.py` for a Bedrock example.

## Adding a skill

1. `skills/<kebab-name>/SKILL.md` with `name` (same as the folder) and `description`.
   The description decides when the skill fires, so say *when to use it*, concretely.
2. Put long docs in `references/` and helpers in `scripts/` inside the skill folder.
3. Add it to a plugin in `.claude-plugin/marketplace.json`.
4. `python scripts/validate.py`

## No secrets in this repo

This repo is public. Machine-specific values (IPs, users, paths) live in local
gitignored files such as `~/.config/agent-toolkit/homeserver.env`; each skill ships an
`.env.example`. Passwords stay in a password manager. `validate.py` blocks private
and Tailscale IPs, API keys and tokens, password assignments and similar on every
commit and in CI. Install the hook once per clone:

```bash
./scripts/install-hooks.sh
```

If a line really needs to pass the scan (for example a test fixture), add `validate:allow` to it.

## Credits

`humanizer` builds on Wikipedia's
[Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) guide.

## License

MIT
