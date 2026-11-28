# dotagents

Dotfiles for AI agents: my skills, my own and the best third-party ones, kept in one
place so they move with me across tools. Switching from Codex to Claude Code (or
back, or to a new machine) is a clone and one command.

```bash
git clone --recurse-submodules --shallow-submodules https://github.com/thomasjv799/dotagents ~/dotagents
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
| Anything else | point it at `skills/` + `vendor/`, or add a target to `install.sh` | — |

`install.sh` symlinks each skill folder, named after the skill, so `git pull` updates
every tool at once. It prunes links to skills you've removed and leaves skills kept
outside the repo alone. Flags: `--list`, `--uninstall`, or name tools
(`install.sh codex`). Override locations with `CLAUDE_SKILLS_DIR` / `CODEX_SKILLS_DIR`.

## What's in it

### My skills (`skills/`)

| Skill | What it's for |
|---|---|
| `homeserver` | Run my Tailscale home server: transfers, Jellyfin, Postgres stack, runners |
| `humanizer` | Strip AI-writing tells from prose (my edit of [blader/humanizer](https://github.com/blader/humanizer)) |
| `interview-question-generator` | Scenario-based interview question banks for AI/ML/Cloud roles |
| `update-dotagents` | "Update my skills": pull every upstream, review, commit, re-link |

### Upstream skills (`vendor/`)

Pulled in as git submodules, which are pinned pointers to the original repos, not
copies. **[`vendor/sources.json`](vendor/sources.json)** lists every original source
with its license, notes and pinned commit, and
**[`vendor/manifest.txt`](vendor/manifest.txt)** picks which skills get linked.

| Group | Sources |
|---|---|
| Design & UI | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill), [emilkowalski/skills](https://github.com/emilkowalski/skills), [Thecsiz/tastemaker](https://github.com/Thecsiz/tastemaker), [mobbin/skills](https://github.com/mobbin/skills), [travisvaleri/fontpool](https://github.com/travisvaleri/fontpool) |
| Engineering workflow | [obra/superpowers](https://github.com/obra/superpowers), [mattpocock/skills](https://github.com/mattpocock/skills), [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) |
| Databases | [planetscale/skills](https://github.com/planetscale/skills) |
| Tooling & research | [crafter-station/skills](https://github.com/crafter-station/skills), [morluto/rea](https://github.com/morluto/rea) (reverse-engineer-anything), [michalparkola/tapestry-skills](https://github.com/michalparkola/tapestry-skills) (youtube-transcript) |
| Writing | [blader/humanizer](https://github.com/blader/humanizer) (tracked, but my `skills/humanizer` is the one linked) |

Two names appear in more than one source, so only one of each is linked:
`test-driven-development` (superpowers, not addyosmani) and `prototype`
(mattpocock, not emilkowalski). Swap the `#` in the manifest to flip either.
Matt Pocock's `in-progress/` skills are off.

**Context cost:** about 130 skills are linked by default. Every tool puts each
skill's name and description in context, and Codex trims descriptions once the
list passes its budget. Comment out whole groups you don't use in `manifest.txt`,
then re-run `install.sh`.

## Keeping it up to date

The same approach as [awesome-claude-plugins](https://github.com/quemsah/awesome-claude-plugins):
a bot opens scheduled, grouped PRs and CI gates them.

1. **Renovate** checks every upstream repo each Monday morning (IST) and opens one PR,
   *Update upstream skills*, that moves the submodule pins.
2. **`skills-report`** comments on that PR with what changed in each source (changed,
   new and removed skills, plus a compare link) and scans every added line for risky
   instructions (pipe-to-shell, credential paths, "ignore previous instructions",
   skip-permissions flags…). If anything is flagged, the check fails so the PR waits
   for a human.
3. **`validate`** fails on skill-name clashes or manifest entries that moved upstream.
4. Merge, and **`sync-sources`** refreshes `vendor/sources.json` (pinned commit and date).
5. Run `git pull && ./scripts/install.sh` on each machine.

GitHub Actions in the workflows are pinned to digests and bumped monthly in their own
PR. Asking an agent to "update my skills" (the `update-dotagents` skill) reviews and
merges the open PR, or runs the manual flow:

```bash
python3 scripts/vendor.py update      # pull every upstream; lists changed / new / removed skills
python3 scripts/validate.py           # catches name clashes and moved skills
git commit -am "Update upstream skills" && git push
./scripts/install.sh                  # re-link on each machine
```

Add a new source with `python3 scripts/vendor.py add owner/repo --group "Design & UI"`
(subfolder URLs like `…/tree/main/path/to/skill` work too).

## Claude Code plugin marketplace

```text
/plugin marketplace add thomasjv799/dotagents
/plugin install writing@dotagents
```

Plugins `homelab`, `writing`, `ml-hiring` and `dotagents-meta` cover my own skills.
For upstream skills, use `install.sh` or each upstream's own marketplace.

## LangGraph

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

## Layout

```
skills/                  my skills (the source of truth for mine)
vendor/                  upstream skill repos (submodules) + sources.json + manifest.txt
adapters/langgraph/      SKILL.md → LangChain tools + prompt index
mcp-servers/             my own MCP servers (coming)
.claude-plugin/          Claude Code marketplace manifest
scripts/install.sh       link skills into each tool
scripts/vendor.py        status / update / add upstream sources
scripts/validate.py      frontmatter lint, name clashes, secret scan
```

## Adding my own skill

1. Create `skills/<kebab-name>/SKILL.md` with `name` (same as the folder) and
   `description`. The description decides when the skill fires, so state concretely
   *when to use it*, with the key trigger words first.
2. Put long docs in `references/` and helpers in `scripts/` inside the skill folder.
3. Run `python scripts/validate.py`, commit, then `install.sh` on each machine.

To customize an upstream skill, copy it into `skills/` under a new name and comment
out the vendored one. Never edit inside `vendor/`.

## No secrets in this repo

This repo is public. Machine-specific values (IPs, users, paths) live in local
gitignored files such as `~/.config/dotagents/homeserver.env`, and each skill ships an
`.env.example`. Passwords stay in a password manager. `validate.py` blocks private
and Tailscale IPs, API keys, tokens, password assignments and similar on every
commit (`./scripts/install-hooks.sh`, once per clone) and in CI. If a line really
needs to pass the scan, such as a test fixture, add `validate:allow` to it.

## Credits & licenses

My own code and skills are MIT. Each upstream skill keeps its own license; see
`vendor/sources.json`. Most are MIT. Tastemaker's knowledge base is CC BY 4.0
(*Tastemaker by Jason Csizmadi*), and `skills/humanizer` carries blader's MIT notice
in `NOTICE.md`.
