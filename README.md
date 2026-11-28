<div align="center">

# dotagents

**Dotfiles for AI agents.** My skills, my own and the best of the community, in one
repo that follows me across every coding agent.

[![validate](https://github.com/thomasjv799/dotagents/actions/workflows/validate.yml/badge.svg)](https://github.com/thomasjv799/dotagents/actions/workflows/validate.yml)
![skills](https://img.shields.io/badge/skills-133-7c3aed)
![tools](https://img.shields.io/badge/works%20with-Claude%20Code%20·%20Codex%20·%20Cursor%20·%20LangGraph-0ea5e9)
[![Renovate](https://img.shields.io/badge/updates-Renovate%20weekly-1a1f6c?logo=renovatebot)](.github/renovate.json)
[![license](https://img.shields.io/badge/license-MIT-22c55e)](LICENSE)

[Quick start](#-quick-start) · [Supported tools](#-supported-tools) · [Skill catalog](#-skill-catalog) · [Updates](#-how-updates-work) · [Commands](#-command-cheat-sheet)

</div>

---

## ✨ Why

Every agent reads the same open `SKILL.md` format (a folder with YAML frontmatter,
markdown instructions, and optional scripts or references), but each one looks in a
different folder. dotagents keeps **one source of truth** and links it into every tool,
so switching from Codex to Claude Code to Cursor costs nothing, and a `git pull`
updates all of them at once.

```mermaid
flowchart LR
    subgraph repo["dotagents"]
        mine["skills/<br/>mine"]
        vendor["vendor/<br/>13 upstream repos<br/>git submodules"]
        manifest[["manifest.txt<br/>what to link"]]
    end
    vendor --> manifest
    mine --> install(("install.sh"))
    manifest --> install
    install --> claude["Claude Code<br/>~/.claude/skills"]
    install --> codex["Codex<br/>~/.agents/skills"]
    install --> cursor["Cursor CLI<br/>~/.cursor/skills"]
    repo -.->|"skill_loader.py"| lg["LangGraph agents"]
```

## 🚀 Quick start

```bash
git clone --recurse-submodules --shallow-submodules \
  https://github.com/thomasjv799/dotagents ~/Repos/dotagents
~/Repos/dotagents/scripts/install.sh
```

`install.sh` detects which agents are installed and links every skill into each one,
as one symlink per skill named after the skill. Restart your agents afterwards.

> [!TIP]
> Re-run `install.sh` any time. It's idempotent, prunes links to skills you've removed,
> and never touches skills you keep outside this repo.

## 🧰 Supported tools

| Tool | Personal skills folder | Install | Notes |
|---|---|---|---|
| **Claude Code** | `~/.claude/skills/` | `install.sh claude` | My own skills are also a [plugin marketplace](#claude-code-plugin-marketplace) |
| **OpenAI Codex** (CLI, IDE, app) | `~/.agents/skills/` | `install.sh codex` | Codex shortens descriptions when the skill list is long; see [context cost](#context-cost) |
| **Cursor CLI** (`cursor-agent`) and editor | `~/.cursor/skills/` | `install.sh cursor` | Cursor also reads `~/.claude/skills`. If skills show up twice, run `install.sh --uninstall cursor` |
| **Claude app** (chat, desktop) | n/a | `build-plugins.py` → install the `.plugin` files | One plugin per group: `dotagents-mine`, `-design-ui`, `-engineering-workflow`, `-databases`, `-tooling-research` |
| **LangGraph / LangChain** | n/a | [`skill_loader.py`](adapters/langgraph/skill_loader.py) | Progressive disclosure via `load_skill` / `read_skill_file` tools |
| **Anything else** | n/a | Point it at `skills/` + `vendor/` | Or add a target in `install.sh` (one line in `target_dir`) |

Override any folder with `CLAUDE_SKILLS_DIR`, `CODEX_SKILLS_DIR` or `CURSOR_SKILLS_DIR`.
Run `install.sh --list` to see what's detected.

<details>
<summary><b>LangGraph example</b></summary>

```python
from skill_loader import discover_skills, make_skill_tools, skills_index_prompt
from langgraph.prebuilt import create_react_agent

skills = discover_skills("skills")
agent = create_react_agent(
    model,
    tools=[*make_skill_tools(skills), *my_tools],
    prompt=skills_index_prompt(skills),   # names + descriptions only
)
```

The agent calls `load_skill` when a task matches and `read_skill_file` for bundled
references. See [`example_agent.py`](adapters/langgraph/example_agent.py) for a
Bedrock version.

</details>

<details>
<summary><b id="claude-code-plugin-marketplace">Claude Code plugin marketplace</b></summary>

```text
/plugin marketplace add thomasjv799/dotagents
/plugin install writing@dotagents
```

Plugins: `homelab`, `writing`, `ml-hiring`, `dotagents-meta`. They cover my own skills;
upstream skills come in through `install.sh` or each upstream's own marketplace.

</details>

## 📚 Skill catalog

<!-- catalog:start -->
**133 skills** across 13 upstream sources plus my own. Click a group to expand.

<details open>
<summary><b>My skills</b> · 4 skills</summary>

| Skill | What it does | Source |
|---|---|---|
| `homeserver` | Use when transferring files to the home server, setting up a new Jellyfin client, SSHing into the box (remotely via… | [mine](skills/homeserver) |
| `humanizer` | Rewrite AI-sounding text so it reads like the writer without changing what it says. | [mine](skills/humanizer) |
| `interview-question-generator` | Generates tailored, scenario-based technical interview question banks for AI/ML/Cloud roles. | [mine](skills/interview-question-generator) |
| `update-dotagents` | Use when Thomas asks to update, refresh, sync or upgrade his skills, check upstream skill repos for changes, or add a… | [mine](skills/update-dotagents) |

</details>

<details>
<summary><b>Design & UI</b> · 32 skills</summary>

| Skill | What it does | Source |
|---|---|---|
| `banner-design` | Design banners for social media, ads, website heroes, creative assets, and print. | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/tree/HEAD/.claude/skills/banner-design) |
| `brand` | Brand voice, visual identity, messaging frameworks, asset management, brand consistency. | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/tree/HEAD/.claude/skills/brand) |
| `design` | Comprehensive design skill: brand identity, design tokens, UI styling, logo generation (55 styles, Gemini, Atlas Cloud,… | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/tree/HEAD/.claude/skills/design) |
| `design-system` | Token architecture, component specifications, and slide generation. | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/tree/HEAD/.claude/skills/design-system) |
| `slides` | Create strategic HTML presentations with Chart.js, design tokens, responsive layouts, copywriting formulas, and… | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/tree/HEAD/.claude/skills/slides) |
| `ui-styling` | Create beautiful, accessible user interfaces with shadcn/ui components (built on Radix UI + Tailwind), Tailwind CSS… | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/tree/HEAD/.claude/skills/ui-styling) |
| `ui-ux-pro-max` | UI/UX design intelligence for web, mobile, and desktop. | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/tree/HEAD/.claude/skills/ui-ux-pro-max) |
| `animate` | Build an animation from scratch, making the decisions in the order that determines whether it feels right — should it… | [emilkowalski/skills](https://github.com/emilkowalski/skills/tree/HEAD/skills/animate) |
| `animate-expo` | Build animations in React Native and Expo, making the decisions in the order that determines whether they feel right —… | [emilkowalski/skills](https://github.com/emilkowalski/skills/tree/HEAD/skills/animate-expo) |
| `animation-performance` | Keep web animations inside the frame budget — animate composite-only properties, keep motion off the main thread when… | [emilkowalski/skills](https://github.com/emilkowalski/skills/tree/HEAD/skills/animation-performance) |
| `animation-vocabulary` | Reverse-lookup glossary that turns a vague description of a web animation or motion effect into its exact term ("the… | [emilkowalski/skills](https://github.com/emilkowalski/skills/tree/HEAD/skills/animation-vocabulary) |
| `apple-design` | Apple's approach to interface design and fluid, physical motion, translated for the web. | [emilkowalski/skills](https://github.com/emilkowalski/skills/tree/HEAD/skills/apple-design) |
| `ask-emil` | Ask which skill or flow fits your situation. | [emilkowalski/skills](https://github.com/emilkowalski/skills/tree/HEAD/skills/ask-emil) |
| `ask-sonner` | Guide to Sonner, the React toast library — install and wire up the Toaster, pick the right toast() call, promise and… | [emilkowalski/skills](https://github.com/emilkowalski/skills/tree/HEAD/skills/ask-sonner) |
| `break-ui` | Try to break a piece of UI by feeding it worst-case data — long names, unbreakable emails, one-letter names, missing… | [emilkowalski/skills](https://github.com/emilkowalski/skills/tree/HEAD/skills/break-ui) |
| `choreograph` | Coordinate several elements that animate together — decide what moves, in what order, how much they overlap, and what… | [emilkowalski/skills](https://github.com/emilkowalski/skills/tree/HEAD/skills/choreograph) |
| `emil-design-eng` | Emil Kowalski's design-engineering philosophy for UI polish, component design, animation decisions, and the invisible… | [emilkowalski/skills](https://github.com/emilkowalski/skills/tree/HEAD/skills/emil-design-eng) |
| `find-animation-opportunities` | Search a codebase or UI for places that don't animate but should, and reject everything that shouldn't. | [emilkowalski/skills](https://github.com/emilkowalski/skills/tree/HEAD/skills/find-animation-opportunities) |
| `gestures` | Build drag, swipe, and sheet interactions that track the finger 1:1 and stay interruptible. | [emilkowalski/skills](https://github.com/emilkowalski/skills/tree/HEAD/skills/gestures) |
| `improve-animations` | Survey a codebase's animation and motion code as a senior motion advisor, then produce a prioritized audit and… | [emilkowalski/skills](https://github.com/emilkowalski/skills/tree/HEAD/skills/improve-animations) |
| `learn-taste` | Turn a session's design corrections into rules, with their why, in DESIGN.md, a project skill, or a lint check. | [emilkowalski/skills](https://github.com/emilkowalski/skills/tree/HEAD/skills/learn-taste) |
| `mobile-native` | Make a web app feel native on a phone — the small CSS and meta-tag fixes that separate "a website in a browser" from… | [emilkowalski/skills](https://github.com/emilkowalski/skills/tree/HEAD/skills/mobile-native) |
| `pick-ui-library` | Pick the library for a frontend task from a curated list — primitives, toasts, drawers, command menus, OTP, numbers,… | [emilkowalski/skills](https://github.com/emilkowalski/skills/tree/HEAD/skills/pick-ui-library) |
| `remove-animations` | Find the animations an interface doesn't need and remove them — motion on keyboard actions, high-frequency surfaces,… | [emilkowalski/skills](https://github.com/emilkowalski/skills/tree/HEAD/skills/remove-animations) |
| `review-animations` | Reviews animation and motion code against a high craft bar derived from Emil Kowalski's design engineering philosophy. | [emilkowalski/skills](https://github.com/emilkowalski/skills/tree/HEAD/skills/review-animations) |
| `write-swift` | How to write modern Swift well — modeling with value types, Swift 6 data-race safety and approachable concurrency… | [emilkowalski/skills](https://github.com/emilkowalski/skills/tree/HEAD/skills/write-swift) |
| `tastemaker` | Evaluates whether a design is well made, has taste, and should exist. | [Thecsiz/tastemaker](https://github.com/Thecsiz/tastemaker/tree/HEAD/skills/tastemaker) |
| `best-practices` | Tells your agent what Mobbin can and can't do and how the Mobbin skills work together, so it picks the right one or… | [mobbin/skills](https://github.com/mobbin/skills/tree/HEAD/skills/best-practices) |
| `plain-writing` | Makes every report a Mobbin skill writes read like a person wrote it, in plain interface terms. | [mobbin/skills](https://github.com/mobbin/skills/tree/HEAD/skills/plain-writing) |
| `redesign-screen` | Redesign any screen from patterns real apps ship. | [mobbin/skills](https://github.com/mobbin/skills/tree/HEAD/skills/redesign-screen) |
| `search` | Gets better results from every Mobbin search, so the references match what you're working on. | [mobbin/skills](https://github.com/mobbin/skills/tree/HEAD/skills/search) |
| `fontpool-typography` | Choose and self-host real typefaces with the fontpool MCP server. | [travisvaleri/fontpool](https://github.com/travisvaleri/fontpool) |

</details>

<details>
<summary><b>Engineering workflow</b> · 71 skills</summary>

| Skill | What it does | Source |
|---|---|---|
| `brainstorming` | You MUST use this before any creative work - creating features, building components, adding functionality, modifying… | [obra/superpowers](https://github.com/obra/superpowers/tree/HEAD/skills/brainstorming) |
| `diagnosing-superpowers` | Use when a superpowers session went wrong and your human partner wants to know why — repeated work, ignored plans,… | [obra/superpowers](https://github.com/obra/superpowers/tree/HEAD/skills/diagnosing-superpowers) |
| `dispatching-parallel-agents` | Use when facing 2+ independent tasks that can be worked on without shared state or sequential dependencies | [obra/superpowers](https://github.com/obra/superpowers/tree/HEAD/skills/dispatching-parallel-agents) |
| `executing-plans` | Use when executing an implementation plan in the current session as the implementer yourself — your human partner chose… | [obra/superpowers](https://github.com/obra/superpowers/tree/HEAD/skills/executing-plans) |
| `finishing-a-development-branch` | Use when implementation is complete, all tests pass, and you need to decide how to integrate the work | [obra/superpowers](https://github.com/obra/superpowers/tree/HEAD/skills/finishing-a-development-branch) |
| `receiving-code-review` | Use when receiving code review feedback, before implementing suggestions, especially if feedback seems unclear or… | [obra/superpowers](https://github.com/obra/superpowers/tree/HEAD/skills/receiving-code-review) |
| `requesting-code-review` | Use when completing tasks, implementing major features, or before merging to verify work meets requirements | [obra/superpowers](https://github.com/obra/superpowers/tree/HEAD/skills/requesting-code-review) |
| `subagent-driven-development` | Use when executing implementation plans with independent tasks in the current session | [obra/superpowers](https://github.com/obra/superpowers/tree/HEAD/skills/subagent-driven-development) |
| `systematic-debugging` | Use when encountering any bug, test failure, or unexpected behavior, before proposing fixes | [obra/superpowers](https://github.com/obra/superpowers/tree/HEAD/skills/systematic-debugging) |
| `test-driven-development` | Use when implementing any feature or bugfix, before writing implementation code | [obra/superpowers](https://github.com/obra/superpowers/tree/HEAD/skills/test-driven-development) |
| `using-git-worktrees` | Use when starting feature work that needs isolation from current workspace or before executing implementation plans -… | [obra/superpowers](https://github.com/obra/superpowers/tree/HEAD/skills/using-git-worktrees) |
| `using-superpowers` | Use when starting any conversation - establishes how to find and use skills, requiring skill invocation before ANY… | [obra/superpowers](https://github.com/obra/superpowers/tree/HEAD/skills/using-superpowers) |
| `verification-before-completion` | Use when about to claim work is complete, fixed, or passing, before committing or creating PRs - requires running… | [obra/superpowers](https://github.com/obra/superpowers/tree/HEAD/skills/verification-before-completion) |
| `writing-plans` | Use when you have a spec or requirements for a multi-step task, before touching code | [obra/superpowers](https://github.com/obra/superpowers/tree/HEAD/skills/writing-plans) |
| `writing-skills` | Use when creating new skills, editing existing skills, or verifying skills work before deployment | [obra/superpowers](https://github.com/obra/superpowers/tree/HEAD/skills/writing-skills) |
| `ask-matt` | Ask which skill or flow fits your situation. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/engineering/ask-matt) |
| `code-review` | Review the changes since a fixed point (commit, branch, tag, or merge-base) along two axes: Standards (does the code… | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/engineering/code-review) |
| `codebase-design` | Shared vocabulary for designing deep modules. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/engineering/codebase-design) |
| `diagnosing-bugs` | Diagnosis loop for hard bugs and performance regressions. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/engineering/diagnosing-bugs) |
| `domain-modeling` | Build and sharpen a project's domain model. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/engineering/domain-modeling) |
| `grill-with-docs` | A relentless interview to sharpen a plan or design, which also creates docs (ADR's and glossary) as we go. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/engineering/grill-with-docs) |
| `implement` | Implement a piece of work based on a spec or set of tickets. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/engineering/implement) |
| `implement-spec` | Implement the result of /to-spec and /to-tickets in code. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/engineering/implement-spec) |
| `improve-codebase-architecture` | Scan a codebase for deepening opportunities, present them as a visual HTML report, then grill through whichever one you… | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/engineering/improve-codebase-architecture) |
| `pr` | Use when writing a PR body. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/engineering/pr) |
| `prototype` | Build a throwaway prototype to answer a design question. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/engineering/prototype) |
| `research` | Investigate a question against high-trust primary sources and capture the findings as a Markdown file in the repo. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/engineering/research) |
| `retro` | Conduct a retrospective on a coding session. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/engineering/retro) |
| `setup-matt-pocock-skills` | Configure this repo for the engineering skills: set up its issue tracker, triage label vocabulary, and domain doc… | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/engineering/setup-matt-pocock-skills) |
| `tdd` | Test-driven development. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/engineering/tdd) |
| `to-spec` | Turn the current conversation into a spec and publish it to the project issue tracker: no interview, just synthesis of… | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/engineering/to-spec) |
| `to-tickets` | Break a plan, spec, or the current conversation into a set of tracer-bullet tickets, each declaring its blocking edges,… | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/engineering/to-tickets) |
| `triage` | Move issues and external PRs through a state machine of triage roles, categorise, verify, grill if needed, and write… | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/engineering/triage) |
| `wayfinder` | Plan a huge chunk of work (more than one agent session can hold) as a shared map of decision tickets on your issue… | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/engineering/wayfinder) |
| `wizard` | Generate an interactive bash wizard that walks a human through steps only they can perform. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/engineering/wizard) |
| `git-guardrails-claude-code` | Set up Claude Code hooks to block dangerous git commands (push, reset --hard, clean, branch -D, etc.) before they… | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/misc/git-guardrails-claude-code) |
| `migrate-to-shoehorn` | Migrate test files from `as` type assertions to @total-typescript/shoehorn. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/misc/migrate-to-shoehorn) |
| `scaffold-exercises` | Create exercise directory structures with sections, problems, solutions, and explainers that pass linting. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/misc/scaffold-exercises) |
| `setup-pre-commit` | Set up Husky pre-commit hooks with lint-staged (Prettier), type checking, and tests in the current repo. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/misc/setup-pre-commit) |
| `grill-me` | A relentless interview to sharpen a plan or design. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/productivity/grill-me) |
| `grilling` | Grill the user relentlessly about a plan, decision, or idea. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/productivity/grilling) |
| `handoff` | Compact the current conversation into a handoff document for another agent to pick up. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/productivity/handoff) |
| `teach` | Teach the user a new skill or concept, within this workspace. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/productivity/teach) |
| `to-questionnaire` | Turn a decision you can't fully answer into a questionnaire for someone else to fill in. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/productivity/to-questionnaire) |
| `wait-what` | Stop. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/productivity/wait-what) |
| `writing-for-agents` | Writing documents for agents. | [mattpocock/skills](https://github.com/mattpocock/skills/tree/HEAD/skills/productivity/writing-for-agents) |
| `accessibility-engineering` | Audits existing interfaces for WCAG 2.2 AA conformance and remediates the violations found. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/accessibility-engineering) |
| `api-and-interface-design` | Guides stable API and interface design. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/api-and-interface-design) |
| `browser-testing-with-devtools` | Tests in real browsers via Chrome DevTools MCP. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/browser-testing-with-devtools) |
| `ci-cd-and-automation` | Automates CI/CD pipeline setup. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/ci-cd-and-automation) |
| `code-review-and-quality` | Conducts multi-axis code review. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/code-review-and-quality) |
| `code-simplification` | Simplifies code for clarity. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/code-simplification) |
| `constraint-driven-development` | Establishes a project's quality bar as a written contract and stops agents quietly lowering it. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/constraint-driven-development) |
| `context-engineering` | Optimizes agent context setup. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/context-engineering) |
| `debugging-and-error-recovery` | Guides systematic root-cause debugging. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/debugging-and-error-recovery) |
| `deprecation-and-migration` | Manages deprecation and migration. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/deprecation-and-migration) |
| `documentation-and-adrs` | Records decisions and documentation, and detects when documentation has drifted from the code it describes. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/documentation-and-adrs) |
| `doubt-driven-development` | Subjects every non-trivial decision to a fresh-context adversarial review before it stands. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/doubt-driven-development) |
| `frontend-ui-engineering` | Builds production-quality, accessible, responsive user-facing UIs. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/frontend-ui-engineering) |
| `git-workflow-and-versioning` | Structures git workflow practices. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/git-workflow-and-versioning) |
| `idea-refine` | Refines raw ideas into sharp, actionable concepts through structured divergent and convergent thinking. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/idea-refine) |
| `incremental-implementation` | Delivers changes incrementally in thin, verifiable slices. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/incremental-implementation) |
| `interview-me` | Extracts what the user actually wants instead of what they think they should want. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/interview-me) |
| `observability-and-instrumentation` | Instruments code so production behavior is visible and diagnosable. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/observability-and-instrumentation) |
| `performance-optimization` | Optimizes application performance across frontend, backend, queries, and databases. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/performance-optimization) |
| `planning-and-task-breakdown` | Breaks work into ordered tasks. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/planning-and-task-breakdown) |
| `security-and-hardening` | Hardens code against vulnerabilities. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/security-and-hardening) |
| `shipping-and-launch` | Prepares production launches. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/shipping-and-launch) |
| `source-driven-development` | Grounds every implementation decision in official documentation. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/source-driven-development) |
| `spec-driven-development` | Creates specs before coding. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/spec-driven-development) |
| `using-agent-skills` | Discovers and invokes agent skills. | [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/HEAD/skills/using-agent-skills) |

</details>

<details>
<summary><b>Databases</b> · 15 skills</summary>

| Skill | What it does | Source |
|---|---|---|
| `planetscale-autonomous-execution-mode` | Execute approved PlanetScale changes end-to-end without per-step approval when the operator has explicitly acknowledged… | [planetscale/skills](https://github.com/planetscale/skills/tree/HEAD/planetscale-autonomous-execution-mode) |
| `planetscale-best-practices-matrix` | A concise feature matrix for deciding which PlanetScale safety, observability, and automation recommendations apply by… | [planetscale/skills](https://github.com/planetscale/skills/tree/HEAD/planetscale-best-practices-matrix) |
| `planetscale-change-gates-and-approval-contract` | Enforce explicit approval gates for any PlanetScale, database, repository, credential, network, or automation mutation. | [planetscale/skills](https://github.com/planetscale/skills/tree/HEAD/planetscale-change-gates-and-approval-contract) |
| `planetscale-codebase-sqlcommenter-instrumentation` | Inspect an application repository connected to PlanetScale and recommend SQLCommenter-compatible query tagging packages… | [planetscale/skills](https://github.com/planetscale/skills/tree/HEAD/planetscale-codebase-sqlcommenter-instrumentation) |
| `planetscale-customer-report-template` | Produce the final PlanetScale best-practices report after running the inventory and relevant review skills. | [planetscale/skills](https://github.com/planetscale/skills/tree/HEAD/planetscale-customer-report-template) |
| `planetscale-mcp-agent-operating-model` | Configure safe agent behavior around PlanetScale MCP, Insights, schema recommendations, and repository work without… | [planetscale/skills](https://github.com/planetscale/skills/tree/HEAD/planetscale-mcp-agent-operating-model) |
| `planetscale-postgres-safety-review` | Review PlanetScale Postgres for Traffic Control, query tags, roles, pg_strict, backups/PITR, private connectivity,… | [planetscale/skills](https://github.com/planetscale/skills/tree/HEAD/planetscale-postgres-safety-review) |
| `planetscale-pscale-cli-automation` | Use the PlanetScale CLI (pscale) from automated agents with --format json, auth check, pscale sql, and per-command… | [planetscale/skills](https://github.com/planetscale/skills/tree/HEAD/planetscale-pscale-cli-automation) |
| `planetscale-query-insights-and-tags` | Use PlanetScale Insights and SQLCommenter-style query tags to attribute database load, identify risky queries, and… | [planetscale/skills](https://github.com/planetscale/skills/tree/HEAD/planetscale-query-insights-and-tags) |
| `planetscale-readonly-inventory` | Collect read-only evidence about PlanetScale org, database, branches, webhooks, backups, roles, Insights,… | [planetscale/skills](https://github.com/planetscale/skills/tree/HEAD/planetscale-readonly-inventory) |
| `planetscale-safe-orchestrator` | Master skill that runs the full PlanetScale safe best-practices assessment — inventory, engine review, Insights,… | [planetscale/skills](https://github.com/planetscale/skills/tree/HEAD/planetscale-safe-orchestrator) |
| `planetscale-schema-recommendations-agent-loop` | Safely triage PlanetScale schema recommendations and turn them into reviewed branches, migrations, issues, or pull… | [planetscale/skills](https://github.com/planetscale/skills/tree/HEAD/planetscale-schema-recommendations-agent-loop) |
| `planetscale-traffic-control-recommendations` | Build a safe recommendation plan for PlanetScale Postgres Database Traffic Control budgets and rules without applying… | [planetscale/skills](https://github.com/planetscale/skills/tree/HEAD/planetscale-traffic-control-recommendations) |
| `planetscale-vitess-safety-review` | Review a PlanetScale Vitess database for safe migrations, deploy requests, schema recommendations, Insights, webhooks,… | [planetscale/skills](https://github.com/planetscale/skills/tree/HEAD/planetscale-vitess-safety-review) |
| `planetscale-webhook-automation-recommendations` | Recommend webhook subscriptions and safe automation patterns for PlanetScale alerts, anomalies, schema recommendations,… | [planetscale/skills](https://github.com/planetscale/skills/tree/HEAD/planetscale-webhook-automation-recommendations) |

</details>

<details>
<summary><b>Tooling & research</b> · 11 skills</summary>

| Skill | What it does | Source |
|---|---|---|
| `cli-audit` | Audit an existing CLI against cli-build: how well an agent can operate it and how well a human can read it. | [crafter-station/skills](https://github.com/crafter-station/skills/tree/HEAD/skills/cli-audit) |
| `cli-build` | Design and build a CLI that an AI agent can operate safely and a human can supervise. | [crafter-station/skills](https://github.com/crafter-station/skills/tree/HEAD/skills/cli-build) |
| `generate-brand-assets` | Generate OG images and favicon based on project branding. | [crafter-station/skills](https://github.com/crafter-station/skills/tree/HEAD/skills/generate-brand-assets) |
| `intent-layer` | Set up hierarchical Intent Layer (AGENTS.md files) for codebases. | [crafter-station/skills](https://github.com/crafter-station/skills/tree/HEAD/skills/intent-layer) |
| `obsidian-plugin-release` | Release a new version of an Obsidian community plugin without forgetting steps. | [crafter-station/skills](https://github.com/crafter-station/skills/tree/HEAD/skills/obsidian-plugin-release) |
| `skill-gen` | Deprecated. | [crafter-station/skills](https://github.com/crafter-station/skills/tree/HEAD/skills/skill-gen) |
| `supply-chain-audit` | Read-only audit of a developer machine for npm/PyPI supply-chain compromise. | [crafter-station/skills](https://github.com/crafter-station/skills/tree/HEAD/skills/supply-chain-audit) |
| `surface-recon` | Map an authorized target into evidence-backed contracts and produce a recon report an implementer can build from. | [crafter-station/skills](https://github.com/crafter-station/skills/tree/HEAD/skills/surface-recon) |
| `surfacer` | Compile a mapped surface into working interfaces and keep them alive as the target changes. | [crafter-station/skills](https://github.com/crafter-station/skills/tree/HEAD/skills/surfacer) |
| `reverse-engineer-anything` | Reverse engineer native, managed, Electron/JavaScript, packaged, firmware, and browser targets with REA, and build… | [morluto/rea](https://github.com/morluto/rea/tree/HEAD/.agents/skills/reverse-engineer-anything) |
| `youtube-transcript` | Download YouTube video transcripts when user provides a YouTube URL or asks to download/get/fetch a transcript from… | [michalparkola/tapestry-skills](https://github.com/michalparkola/tapestry-skills/tree/HEAD/youtube-transcript) |

</details>
<!-- catalog:end -->

<details>
<summary><b>Name clashes and exclusions</b></summary>

- `test-driven-development` exists in superpowers and addyosmani. **superpowers** is linked.
- `prototype` exists in mattpocock and emilkowalski. **mattpocock** is linked.
- `humanizer`: my edited version is linked. [blader/humanizer](https://github.com/blader/humanizer) is tracked for updates.
- Matt Pocock's `in-progress/` skills are off.

Flip any of these by swapping the `#` in [`vendor/manifest.txt`](vendor/manifest.txt).
`validate.py` fails if two linked skills share a name.

</details>

### Context cost

Every agent puts each linked skill's name and description into context. If you don't
use a group (say, PlanetScale), comment it out in `vendor/manifest.txt` and re-run
`install.sh`.

## 🔄 How updates work

Modeled on [awesome-claude-plugins](https://github.com/quemsah/awesome-claude-plugins):
a bot opens scheduled, grouped PRs and CI gates them.

```mermaid
flowchart LR
    R["🤖 Renovate<br/>Mondays, before 9am IST"] -->|one grouped PR<br/>moves submodule pins| PR["Update upstream skills"]
    PR --> S["skills-report<br/>changed · new · removed<br/>+ risk scan"]
    PR --> V["validate<br/>name clashes · moved skills"]
    S & V -->|green| M["merge"]
    M --> Y["sync-sources<br/>refresh sources.json + catalog"]
    Y --> P["git pull && install.sh"]
```

- **[`vendor/sources.json`](vendor/sources.json)** is the list of original sources:
  repo, license, group, notes, pinned commit and date, and enabled skills.
- **`skills-report`** comments on each update PR with a per-source table and a compare
  link. It fails the check if added lines look risky (pipe-to-shell, credential paths,
  "ignore previous instructions", skip-permissions flags…), so those PRs wait for a human.
- Ask any agent to **"update my skills"**. The [`update-dotagents`](skills/update-dotagents/SKILL.md)
  skill reviews and merges the open PR, or runs a manual update.

## ⌨️ Command cheat sheet

| Command | What it does |
|---|---|
| `scripts/install.sh` | Link skills into every detected agent |
| `scripts/install.sh cursor codex` | Link into specific agents |
| `scripts/install.sh --list` | Show agents, folders, detection |
| `scripts/install.sh --uninstall [tool]` | Remove links that point into this repo |
| `python3 scripts/vendor.py status` | Sources, pinned commit and date, skill counts |
| `python3 scripts/vendor.py update [owner/repo]` | Pull upstream now and report changes |
| `python3 scripts/vendor.py add owner/repo --group "…"` | Track a new source (subfolder URLs work) |
| `python3 scripts/vendor.py catalog` | Regenerate the catalog above |
| `python3 scripts/build-plugins.py` | Package every skill as Claude app plugins (one `.plugin` per group) |
| `python3 scripts/validate.py` | Lint skills, check clashes, scan for secrets |
| `scripts/install-hooks.sh` | Run `validate.py` before every commit |

## 🗂️ Repository layout

```
dotagents/
├── skills/                 my skills
├── vendor/                 upstream repos (submodules)
│   ├── sources.json        original sources: license, pin, notes
│   └── manifest.txt        which upstream skills get linked
├── adapters/langgraph/     SKILL.md → LangChain tools
├── mcp-servers/            my MCP servers (coming)
├── scripts/                install · vendor · validate · hooks
├── .claude-plugin/         Claude Code marketplace
└── .github/                CI, Renovate, skills-report, sync-sources
```

## ➕ Adding skills

**My own:** create `skills/<kebab-name>/SKILL.md` with `name` (same as the folder) and a
`description` that says concretely *when to use it*, key trigger words first. Put long
docs in `references/` and helpers in `scripts/`. Then run `validate.py`, commit, and
run `install.sh`.

**From GitHub:** `python3 scripts/vendor.py add owner/repo --group "Design & UI"`. To
customize an upstream skill, copy it into `skills/` under a new name and comment out
the vendored one. Never edit inside `vendor/`.

## 🔒 Secrets

This repo is public. Machine-specific values (IPs, users, paths) live in local
gitignored files such as `~/.config/dotagents/homeserver.env`, and each skill ships an
`.env.example`. Passwords stay in a password manager. `validate.py` blocks private
and Tailscale IPs, API keys, tokens, password assignments and similar in CI and in the
pre-commit hook. Add `validate:allow` to a line that really needs to pass.

## 📜 Credits & licenses

My code and skills are MIT. Every upstream skill keeps its own license, listed in
[`sources.json`](vendor/sources.json); most are MIT. Tastemaker's knowledge base is
CC BY 4.0 (*Tastemaker by Jason Csizmadi*), and [`skills/humanizer`](skills/humanizer/NOTICE.md)
carries blader's MIT notice. Thanks to everyone whose skills live here.
