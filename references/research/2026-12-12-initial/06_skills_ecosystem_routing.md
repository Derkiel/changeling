# Agent Skills ecosystem, skill discovery/routing reliability, and third-party skill safety (as of 2026-12-12)

Research note for the "AI-native work environment kit". All sources were fetched on 2026-12-12 unless a publication date is given.

**Labels on claims**

- **[V]** verified (primary source read): I read the raw text of the primary source (repo file at `HEAD`, docs markdown, arXiv abstract).
- **[V*]** verified (primary source read) through the fetch tool's page extraction: the quote is as the extractor returned it; I did not see the raw HTML, so a transcription slip is possible.
- **[M]** measured here today (command output or API response).
- **[U]** unverified (secondary only / not found).
- **(>12 mo)** published more than 12 months ago; possibly outdated.

**Three findings that change design decisions**

1. The default discovery path is popularity-vetted, not content-vetted. `find-skills` tells the agent to check installs, source and stars, then run `npx skills add <owner/repo@skill> -g -y`. The CLI's skills.sh audit check is switched off by the same variables that switch off telemetry, and inside an agent the CLI prints "Agent detected — installing non-interactively" [M]. The kit needs its own vetting step before any install.
2. Claude Code's skill listing budget is now 1% of the context window by default, and when it overflows Claude Code keeps every name but drops the descriptions of the least-invoked skills first. Third-party posts quote other limits (16k, 30k and 40k characters appear in search summaries [U]); the documented default today is 1%. Plugin skills cannot be collapsed with `skillOverrides`.
3. Every published activation-rate measurement is on old models (Haiku 4.5, Sonnet 4.5) with a handful of skills. The same author's "simple instruction hook" result moved from 20% (Haiku 4.5, synthetic API) to 59% (Sonnet 4.5, real Claude Code), where plain no-hook activation was already 55%. I found no measurement for current models or for 50–200 installed skills, so the kit has to measure its own trigger rates.

**Commands run in this environment (macOS, Node v25.6.1), exactly as written**

- `DISABLE_TELEMETRY=1 DO_NOT_TRACK=1 NO_COLOR=1 GIT_TERMINAL_PROMPT=0 GIT_CONFIG_GLOBAL=/dev/null npx -y skills add vercel-labs/skills --list` (list only, nothing installed)
- `DISABLE_TELEMETRY=1 DO_NOT_TRACK=1 NO_COLOR=1 npx -y skills find unslop`
- `DISABLE_TELEMETRY=1 DO_NOT_TRACK=1 NO_COLOR=1 npx -y skills find pr review`

Every other command in this note is quoted from its source and was not run here.

---

## 1. The Agent Skills open standard: specification, supporting tools, and where each looks

### Takeaway

The spec is small: a directory with a `SKILL.md` whose frontmatter needs only `name` and `description`, plus three-level progressive disclosure. It deliberately does not say where skills live, so each tool has its own directory; `.agents/skills/` is the de facto shared location for every major tool except Claude Code, whose docs list only `.claude/skills/`.

### Cited Findings

Specification

- Origin: "The Agent Skills format was originally developed by Anthropic, released as an open standard, and has been adopted by a growing number of agent products." [V] — [agentskills.io/home](https://agentskills.io/home)
- Layout: "A skill is a directory containing, at minimum, a `SKILL.md` file", with optional `scripts/`, `references/`, `assets/`. [V] — [Specification](https://agentskills.io/specification)
- Frontmatter fields (complete list in the spec) [V] — [Specification](https://agentskills.io/specification):
  - `name` (required): "Max 64 characters. Lowercase letters, numbers, and hyphens only. Must not start or end with a hyphen." Also "Must not contain consecutive hyphens" and "Must match the parent directory name".
  - `description` (required): "Max 1024 characters. Non-empty. Describes what the skill does and when to use it."
  - `license` (optional), `compatibility` (optional, "Max 500 characters"), `metadata` (optional, "a map from string keys to string values").
  - `allowed-tools` (optional): "Space-separated string of pre-approved tools the skill may use. (Experimental)".
- Progressive disclosure: "**Metadata** (~100 tokens): The `name` and `description` fields are loaded at startup for all skills"; "**Instructions** (< 5000 tokens recommended): The full `SKILL.md` body is loaded when the skill is activated"; "**Resources** (as needed)". "Keep your main `SKILL.md` under 500 lines." "Keep file references one level deep from `SKILL.md`." [V] — [Specification](https://agentskills.io/specification)
- Validation tool: `skills-ref validate ./my-skill` (quoted, not run). [V] — [Specification](https://agentskills.io/specification)
- Location is outside the spec: "While the Agent Skills specification does not mandate where skill directories live (it only defines what goes inside them), scanning `.agents/skills/` means skills installed by other compliant clients are automatically visible to yours". "Some implementations also scan `.claude/skills/` (both project-level and user-level) for pragmatic compatibility". [V] — [Adding skills support](https://agentskills.io/client-implementation/adding-skills-support)
- Name collisions, per the standard's implementer guide: "The universal convention across existing implementations: **project-level skills override user-level skills.**" [V] — [Adding skills support](https://agentskills.io/client-implementation/adding-skills-support)
- Activation, per the same guide: "Most implementations rely on the model's own judgment as the activation mechanism, rather than implementing harness-side trigger matching or keyword detection." Catalog cost: "Each skill adds roughly 50-100 tokens to the catalog." [V] — [Adding skills support](https://agentskills.io/client-implementation/adding-skills-support)

Where each tool looks

| Tool | Project | User | Source |
|---|---|---|---|
| Claude Code | `.claude/skills/<name>/SKILL.md` (plus nested `<subdir>/.claude/skills/`, `--add-dir` dirs) | `~/.claude/skills/<name>/SKILL.md`; enterprise managed dir; plugins as `/plugin-name:skill-name`; claude.ai-synced skills | [V] [Claude Code skills](https://code.claude.com/docs/en/skills) |
| Codex | `$CWD/.agents/skills`, `$CWD/../.agents/skills`, `$REPO_ROOT/.agents/skills` | `$HOME/.agents/skills`; admin `/etc/codex/skills`; bundled system skills | [V*] [Build skills](https://learn.chatgpt.com/docs/build-skills) |
| Gemini CLI | "`.gemini/skills/` or the `.agents/skills/` alias" | "`~/.gemini/skills/` or the `~/.agents/skills/` alias"; extension and built-in tiers | [V*] [Gemini CLI skills](https://geminicli.com/docs/cli/skills/) |
| GitHub Copilot | "`.github/skills`, `.claude/skills`, or `.agents/skills`" | "`~/.copilot/skills` or `~/.agents/skills`" | [V*] [About agent skills](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills) |
| Grok Build Agents Window (page that `cursor.com/docs/context/skills` now redirects to) | "`.agents/skills/` and `.cursor/skills/`"; also `.claude/skills/`, `.codex/skills/` "for compatibility" | "`~/.agents/skills/` and `~/.cursor/skills/`"; also `~/.claude/skills/`, `~/.codex/skills/` | [V*] [Agent skills](https://docs.grok.com/build/agents-window/skills) |
| Grok Build Terminal UI | "`./.grok/skills/`, plugin skills, and `[skills] paths`" | "`~/.grok/skills/` and `~/.agents/skills/`" | [V*] same page |

- Claude Code's skills page does not mention `.agents` anywhere (0 matches in the page text fetched today). [M] — [Claude Code skills](https://code.claude.com/docs/en/skills)
- Claude Code resolves same-name skills the opposite way from the "universal convention" above: "Enterprise over personal, and personal over project." Plugin skills never collide: "Both load, because plugin skills are namespaced as `/plugin-name:skill-name`". [V] — [Claude Code skills](https://code.claude.com/docs/en/skills)
- Claude Code de-duplicates symlinked installs: "Claude Code reads `SKILL.md` from the target and loads the skill once even if several locations point at the same target." Reserved folder names: `synced`, `anthropic-skills`. [V] — [Claude Code skills](https://code.claude.com/docs/en/skills)
- Claude Code adds its own frontmatter keys beyond the spec (`when_to_use`, `disable-model-invocation`, `user-invocable`, `disallowed-tools`, `context`, `hooks`, `paths`, `argument-hint`, and others). claude.ai uploads and the Skills API accept only the spec keys; the docs show the error "Unexpected key(s) in SKILL.md frontmatter: argument-hint. Allowed properties are: allowed-tools, compatibility, description, license, metadata, name". [V] — [Claude Code skills](https://code.claude.com/docs/en/skills)
- Claude apps: "These example skills are all already available to paid plans in Claude.ai." Custom skills can be uploaded through the Claude API. [V] — [anthropics/skills README](https://github.com/anthropics/skills/blob/HEAD/README.md)
- Codex: "Skills build on the open agent skills standard." Same-name skills are not merged: "both can appear in skill selectors." [V*] — [Build skills](https://learn.chatgpt.com/docs/build-skills)
- Gemini CLI precedence is workspace over user over extension over built-in, and "Within a tier, the `.agents/skills/` alias takes precedence over the `.gemini/skills/` directory". Activation is a tool call with consent: "it calls the `activate_skill` tool"; "You will see a confirmation prompt in the UI detailing the skill's name, purpose, and the directory path." [V*] — [Gemini CLI skills](https://geminicli.com/docs/cli/skills/)
- Copilot surfaces that support skills: "The GitHub Copilot app", "GitHub Copilot CLI", "Copilot cloud agent and Copilot code review on GitHub.com", "Agent mode in Visual Studio Code, Visual Studio, and JetBrains IDEs". [V*] — [About agent skills](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills)
- Breadth: the `skills` CLI README says "Supports **OpenCode**, **Claude Code**, **Codex**, **Cursor**, and 75 more", and its agent table lists a project and a global path for each (for example Cursor `.agents/skills/` and `~/.cursor/skills/`; Windsurf `.windsurf/skills/` and `~/.codeium/windsurf/skills/`; OpenCode `.agents/skills/` and `~/.config/opencode/skills/`). [V] — [vercel-labs/skills README](https://github.com/vercel-labs/skills/blob/HEAD/README.md), [docs/agents.md](https://github.com/vercel-labs/skills/blob/HEAD/docs/agents.md)
- Feature support differs by agent. In the CLI's compatibility table, which covers 18 agents, `context: fork` is "Yes" only for Claude Code, and "Hooks" is "Yes" only for Claude Code, Cline and Kiro CLI. [V] — [docs/agents.md](https://github.com/vercel-labs/skills/blob/HEAD/docs/agents.md)

### Inferences

- A skill meant to work across agents should stay inside the six spec keys; Claude Code-only keys break claude.ai upload validation.
- For cross-agent installs the working pattern is one canonical copy in `.agents/skills/` plus a symlink in `.claude/skills/`, which is what the `skills` CLI does (section 2) and what Claude Code's symlink rule supports.
- A project-scoped kit skill can be shadowed in Claude Code by a personal skill of the same name, while most other clients do the reverse. Unique names or plugin namespacing avoid depending on either rule.

### Gaps

- The agentskills.io Client Showcase is rendered by JavaScript; the markdown version contains only "Shuffle" and "Alphabetical", so I could not read the official list of supporting clients. [U]
- `cursor.com/docs/context/skills` answers with a 308 redirect to `docs.grok.com/build/agents-window/skills`. I recorded the redirect and the target page's content, and did not investigate the relationship between the two products. [M for the redirect; cause U]
- Windsurf, OpenCode, Cline and the other 70+ agents were checked only through the `skills` CLI's table, not each tool's own docs.

---

## 2. skills.sh and the `npx skills` CLI, and exactly how `find-skills` works

### Takeaway

`skills` (vercel-labs/skills, MIT, 43,306 stars [M]) is the package manager most third-party skills are installed with; it writes a canonical copy to `.agents/skills/`, symlinks it into each agent's directory, and pins project installs in `skills-lock.json` with a commit and a content hash. `find-skills` is a plain SKILL.md that tells the agent to search skills.sh, apply popularity thresholds, and install globally with `-y`.

### Cited Findings

CLI

- Commands in the README: `find [query]` "Search for skills", `install` "Restore skills from the lock", `sync` "Sync skills from npm packages", `list`, `use <source>@<skill>` "Use one skill without installing", `check`, `update [skills...]`, `remove [skills...]`, `init [name]` "Create a skill template", plus `add`. "Requires Node.js 22.20 or later." [V] — [README](https://github.com/vercel-labs/skills/blob/HEAD/README.md)
- Scope: "Skills are installed to the current project by default; add `-g` to make them available across projects." The reference table gives Project (default) `./<agent>/skills/` and Global `-g` `~/<agent>/skills/`. [V] — [README](https://github.com/vercel-labs/skills/blob/HEAD/README.md), [docs/commands.md](https://github.com/vercel-labs/skills/blob/HEAD/docs/commands.md)
- Method: "**Symlink** (Recommended) | Creates symlinks from each agent to a canonical copy." "**Copy** | Creates independent copies for each agent." "The `.agents/skills/` directory is the shared location. Selecting Claude Code also creates links under `.claude/skills/` pointing to the shared skills". [V] — [docs/commands.md](https://github.com/vercel-labs/skills/blob/HEAD/docs/commands.md)
- `add` options include `-g, --global`, `-a, --agent <agents...>`, `-s, --skill <skills...>` "Install skills by name or glob pattern", `-l, --list` "List available skills without installing", `--copy`, `-y, --yes` "Skip all confirmation prompts", `--all`, `--exclude`, `--bypass-audit` "Skip skills.sh security audit checks", `--rename`. A git ref can be pinned: `npx skills add owner/repo@v1.2.3 --skill my-skill`. [V] — [docs/commands.md](https://github.com/vercel-labs/skills/blob/HEAD/docs/commands.md)
- Lock file: "Project installs are recorded in `skills-lock.json`. Commit it, then restore the skills on another machine or in CI". "`skills-lock.json` (version 2) records a `computedHash` for each project skill" (SHA-256 over the installed files). "For a Git source, the entry also records the `commit` the skill came from. `skills install` ... fetch that commit, not the latest commit on `ref`". `--frozen-lockfile` fails instead of changing the lock. A separate global lock exists for `-g` installs. [V] — [README](https://github.com/vercel-labs/skills/blob/HEAD/README.md), [docs/commands.md](https://github.com/vercel-labs/skills/blob/HEAD/docs/commands.md)
- Telemetry: "The CLI collects anonymous usage data. Set `DISABLE_TELEMETRY=1` or `DO_NOT_TRACK=1` to disable telemetry and security-audit requests." "GitHub repository and skill identifiers are sent only for repositories that GitHub positively confirms are public." [V] — [README](https://github.com/vercel-labs/skills/blob/HEAD/README.md), [docs/troubleshooting.md](https://github.com/vercel-labs/skills/blob/HEAD/docs/troubleshooting.md)
- Audit behaviour on update: "When they flag it (medium risk or higher, Socket alerts, or a warn/fail status), it shows the finding details and review links and asks before installing that skill. With `-y`, or without a terminal, it installs the update and shows the warning." [V] — [docs/commands.md](https://github.com/vercel-labs/skills/blob/HEAD/docs/commands.md)
- Repo-side hardening: submodules on other hosts are skipped "because an untrusted `.gitmodules` could otherwise make Git connect to any host with your SSH keys or credential helpers." [V] — [docs/troubleshooting.md](https://github.com/vercel-labs/skills/blob/HEAD/docs/troubleshooting.md)
- Skill discovery inside a repo also reads plugin manifests: "If `.claude-plugin/marketplace.json` or `.claude-plugin/plugin.json` exists, skills declared in those files are also discovered". `metadata.internal: true` hides a skill unless `INSTALL_INTERNAL_SKILLS=1`. [V] — [docs/creating-skills.md](https://github.com/vercel-labs/skills/blob/HEAD/docs/creating-skills.md)

Verification of the social-post command `npx skills add vercel-labs/skills --skill find-skills`

- The command is valid. The `owner/repo` shorthand and `--skill` are documented, and the skill file exists at `skills/find-skills/SKILL.md` in `vercel-labs/skills`. [V] — [docs/commands.md](https://github.com/vercel-labs/skills/blob/HEAD/docs/commands.md), [find-skills SKILL.md](https://github.com/vercel-labs/skills/blob/HEAD/skills/find-skills/SKILL.md)
- Dry run here with `--list` in place of `--skill find-skills` returned "Found 1 skill" and listed `find-skills` with its description; the working directory stayed empty. The CLI also printed "claude-code_2-1-346_agent  Agent detected — installing non-interactively". [M]
- skills.sh shows the URL form of the same command: "$ npx skills add https://github.com/vercel-labs/skills --skill find-skills"; installs "4.8M"; first seen "Jan 26, 2026"; security audits Gen Agent Trust Hub "Pass", Socket "Pass", Snyk "Warn". [V*] — [skills.sh find-skills page](https://skills.sh/vercel-labs/skills/find-skills)
- As written, the command installs into the current project (no `-g`) and chooses agents interactively or by detection (no `-a`). [V for the defaults] — [README](https://github.com/vercel-labs/skills/blob/HEAD/README.md)

`find-skills` SKILL.md, quoted

- Frontmatter has only `name` and `description`. Description: "Helps users discover and install agent skills when they ask questions like "how do I do X", "find a skill for X", "is there a skill that can...", or express interest in extending capabilities. This skill should be used when the user is looking for functionality that might exist as an installable skill." [V] — [find-skills SKILL.md](https://github.com/vercel-labs/skills/blob/HEAD/skills/find-skills/SKILL.md)
- When it triggers: 'Asks "how do I do X" where X might be a common task with an existing skill'; 'Says "find a skill for X" or "is there a skill for X"'; 'Asks "can you do X" where X is a specialized capability'; "Expresses interest in extending agent capabilities"; "Wants to search for tools, templates, or workflows"; "Mentions they wish they had help with a specific domain (design, testing, deployment, etc.)". [V]
- Step 2: "Before running a CLI search, check the skills.sh leaderboard to see if a well-known skill already exists for the domain. The leaderboard ranks skills by total installs". [V]
- Step 3, what it runs: `npx skills find [query] [--owner <owner>]`, with examples such as 'User asks "can you help me with PR reviews?" → `npx skills find pr review`'. [V]
- Step 4, its whole quality check: "**Do not recommend a skill based solely on search results.** Always verify: 1. **Install count** — Prefer skills with 1K+ installs. Be cautious with anything under 100. 2. **Source reputation** — Official sources (`vercel-labs`, `anthropics`, `microsoft`) are more trustworthy than unknown authors. 3. **GitHub stars** — ... A skill from a repo with <100 stars should be treated with skepticism." [V]
- Step 5, presentation: "1. The skill name and what it does 2. The install count and source 3. The install command they can run 4. A link to learn more at skills.sh". [V]
- Step 6, install: "If the user wants to proceed, you can install the skill for them: `npx skills add <owner/repo@skill> -g -y`. The `-g` flag installs globally (user-level) and `-y` skips confirmation prompts." [V]
- No match: "1. Acknowledge that no existing skill was found 2. Offer to help with the task directly using your general capabilities 3. Suggest the user could create their own skill with `npx skills init`". [V]
- Real `find` output format (run here): a header "Install with npx skills add <owner/repo@skill>", then one result per pair of lines, for example "warpdotdev/common-skills@review-pr 30.1K installs" followed by "└ https://skills.sh/warpdotdev/common-skills/review-pr". Results were not sorted by install count (3.3K appeared above 30.1K). [M]

### Inferences

- `find-skills` never tells the agent to read the candidate's SKILL.md or scripts, run a scanner, pin a commit, or prefer project scope. Its trust model is installs, publisher and stars.
- `@` is overloaded in the CLI's own docs: `owner/repo@skill` selects a skill and `owner/repo@v1.2.3` pins a ref. A registry should store source, skill name and commit as separate fields.
- Because the audit request is tied to the telemetry switch, a privacy-conscious setup silently loses the skills.sh audit warning.
- `find` results need re-ranking by the caller; the CLI's output order is not by install count.

### Gaps

- The docs I read state the `-y`/no-terminal behaviour for `update` and `use`; for `add` they say only that findings are "reported on stderr with finding details and direct review links". Whether `add -y` proceeds past a flagged skill is not stated. [U]
- I did not read the global lock file's path or the exact telemetry payload fields.
- skills.sh's ranking method and how the three audit partners produce their verdicts were not read.

---

## 3. Official Anthropic sources: anthropics/skills, `claude-plugins-official`, and `claude-code-setup`

### Takeaway

`/plugin install claude-code-setup@claude-plugins-official` is real: the plugin is in Anthropic's official marketplace and is a read-only recommender that scans the codebase and proposes one or two automations per category. It maps codebase signals to suggestions; it does not look at how the user actually works or which skills fire.

### Cited Findings

- `anthropics/skills`: 207,238 stars, created 2025-09-22, pushed 2026-12-04 [M]. "This repository contains Anthropic's implementation of skills for Claude. For information about the Agent Skills standard, see agentskills.io." "**These skills are provided for demonstration and educational purposes only.**" Claude Code install path quoted in the README: `/plugin marketplace add anthropics/skills`, then `/plugin install document-skills@anthropic-agent-skills` or `/plugin install example-skills@anthropic-agent-skills`. [V] — [anthropics/skills README](https://github.com/anthropics/skills/blob/HEAD/README.md)
- `anthropics/claude-plugins-official`: 49,685 stars, created 2025-11-20, pushed 2026-12-12, Apache-2.0, description "Official, Anthropic-managed directory of high quality Claude Code Plugins." [M]. "**This repository only hosts Anthropic's own plugins.** `.claude-plugin/marketplace.json` is not the list of all Claude plugins. Find plugins at claude.ai/plugins and submit yours at claude.ai/directory/manage." "To install, run `/plugin install {plugin-name}@claude-plugins-official`". [V] — [claude-plugins-official README](https://github.com/anthropics/claude-plugins-official/blob/HEAD/README.md)
- The marketplace manifest's `name` is `claude-plugins-official` and it holds 316 plugin entries today. [M] — [marketplace.json](https://github.com/anthropics/claude-plugins-official/blob/HEAD/.claude-plugin/marketplace.json)
- The marketplace is pre-registered: "Claude Code adds Anthropic's official marketplace for you the first time you start an interactive terminal session". Auto-update is "On by default" for `claude-plugins-official`. [V] — [Discover and install plugins](https://code.claude.com/docs/en/discover-plugins)
- Trust warning in the same README: "Make sure you trust a plugin before installing, updating, or using it. Anthropic does not control what MCP servers, files, or other software are included in plugins and cannot verify that they will work as intended or that they won't change." [V] — [claude-plugins-official README](https://github.com/anthropics/claude-plugins-official/blob/HEAD/README.md)

`claude-code-setup` verification

- Marketplace entry: `"name":"claude-code-setup"`, `"description":"Analyze codebases and recommend tailored Claude Code automations such as hooks, skills, MCP servers, and subagents."`, author Anthropic, `"source":"./plugins/claude-code-setup"`. So `/plugin install claude-code-setup@claude-plugins-official` matches the documented syntax and an existing entry. The install itself was not run here. [V] — [marketplace.json](https://github.com/anthropics/claude-plugins-official/blob/HEAD/.claude-plugin/marketplace.json)
- What it recommends: "Claude uses this skill to scan your codebase and recommend the top 1-2 automations in each category": MCP Servers, Skills, Hooks, Subagents, Slash Commands. "This skill is **read-only** - it analyzes but doesn't modify files." Example prompts: "recommend automations for this project", "help me set up Claude Code", "what hooks should I use?". [V] — [claude-code-setup README](https://github.com/anthropics/claude-plugins-official/blob/HEAD/plugins/claude-code-setup/README.md)
- Its skill is `claude-automation-recommender`: "Analyze a codebase and recommend Claude Code automations (hooks, subagents, skills, plugins, MCP servers). Use when user asks for automation recommendations, wants to optimize their Claude Code setup, ...". [V] — [claude-automation-recommender SKILL.md](https://github.com/anthropics/claude-plugins-official/blob/HEAD/plugins/claude-code-setup/skills/claude-automation-recommender/SKILL.md)
- What it scans (Phase 1 shell snippets): `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `pom.xml`; a grep of dependencies for frameworks such as react, next, fastapi, prisma, stripe; existing `.claude/` and `CLAUDE.md`; and the directories `src/ app/ lib/ tests/ components/ pages/ api/`. It maps signals (language, frontend, backend, database, external APIs, testing, CI/CD, issue tracking, docs patterns) to recommendations. [V] — same SKILL.md
- Output rules: "**Recommend 1-2 of each type**"; "**If user asks for a specific type**: Focus only on that type and provide more options (3-5 recommendations)"; "**Go beyond the reference lists**: ... use web search to find recommendations specific to the codebase's tools, frameworks, and libraries". [V] — same SKILL.md

### Inferences

- `claude-code-setup` covers "what fits this codebase", and nothing in the files I read covers "what fits this user's recurring tasks" or "which installed skill is not firing". Those two are open ground for the kit.
- Its presentation rule (top one or two per category, more on request) is a tested pattern for proposing missing skills without flooding the user.

### Gaps

- I did not read the plugin's `references/*.md` lists, so the full set of skills and plugins it can name is not recorded here.
- claude.ai/plugins (the wider directory) was not examined.

---

## 4. Skill triggering reliability: mechanism, budgets, measured rates, fixes, and scale

### Takeaway

Triggering is a model judgment over a name-and-description listing that every major harness truncates when it grows. Published measurements put activation without a forcing step between 20% and 59%, and with a forced-evaluation hook between 84% and 100%, but all of them use 2025-generation models and a few skills, so they justify measuring, not a fixed design.

### Cited Findings

Mechanism and budgets

- Claude Code: "The listing always contains every skill name, but if you have many skills, Claude Code drops some descriptions to fit the listing's character budget, which removes the keywords Claude needs to match your request. The budget scales at 1% of the model's context window. When the listing overflows, Claude Code drops descriptions starting with the skills you invoke least, so the skills you use most keep their full text." [V] — [Claude Code skills](https://code.claude.com/docs/en/skills)
- Settings: `skillListingBudgetFraction` "**Default**: `0.01`, which reserves 1% of the context window"; `skillListingMaxDescChars` "**Default**: `1536`"; the env var `SLASH_COMMAND_TOOL_CHAR_BUDGET` sets a fixed character count. The combined `description` and `when_to_use` text "is truncated at 1,536 characters in the skill listing". [V] — [Settings reference](https://code.claude.com/docs/en/settings-reference), [Claude Code skills](https://code.claude.com/docs/en/skills)
- Per-skill controls: `disable-model-invocation: true` gives "Description not in context, full skill loads when invoked"; `skillOverrides` can set a skill to `"name-only"`, `"user-invocable-only"` or `"off"`; but "Plugin skills are not affected by `skillOverrides`. Manage those through `/plugin` instead." [V] — [Claude Code skills](https://code.claude.com/docs/en/skills)
- Deterministic trigger: the `paths` key is "Glob patterns for the files that activate this skill". [V] — [Claude Code skills](https://code.claude.com/docs/en/skills)
- Cost and diagnosis: "Every skill in the skill listing adds to your context on every turn, whether or not Claude ever uses it. Run `/skill-doctor` to see what each of your skills costs and how often it gets used". `/doctor` estimates the listing's cost. [V] — [Claude Code skills](https://code.claude.com/docs/en/skills)
- After loading: "the rendered `SKILL.md` content enters the conversation as a single message and stays there across later turns." After compaction Claude Code "re-attaches the most recent invocation of each skill after the summary, keeping the first 5,000 tokens of each. Re-attached skills share a combined budget of 25,000 tokens." [V] — [Claude Code skills](https://code.claude.com/docs/en/skills)
- Codex: "By default, this list uses at most 2% of the model's context window, or 8,000 characters when the context window is unknown." "If many skills are installed, Codex shortens skill descriptions first." "For large skill sets, Codex may omit some skills from the initial list and show a warning." [V*] — [Build skills](https://learn.chatgpt.com/docs/build-skills)
- A limit of description matching: "agents typically only consult skills for tasks that require knowledge or capabilities beyond what they can handle alone. A simple, one-step request like "read this PDF" may not trigger a PDF skill even if the description matches perfectly". [V] — [Optimizing skill descriptions](https://agentskills.io/skill-creation/optimizing-descriptions)

Description-writing guidance

- agentskills.io: "**Use imperative phrasing.** Frame the description as an instruction to the agent: "Use this skill when..." rather than "This skill does..."". "**Focus on user intent, not implementation.**" "**Err on the side of being pushy.**" "**Keep it concise.** A few sentences to a short paragraph is usually right". [V] — [Optimizing skill descriptions](https://agentskills.io/skill-creation/optimizing-descriptions)
- Anthropic platform docs: "**Always write in third person**. The description is injected into the system prompt, and inconsistent point-of-view can cause discovery problems." "Claude uses it to choose the right Skill from potentially 100+ available Skills." Example: "Extract text and tables from PDF files, fill forms, merge documents. Use when working with PDF files or when the user mentions PDFs, forms, or document extraction." [V*] — [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices)
- Anthropic's skill-creator: "currently Claude has a tendency to "undertrigger" skills -- to not use them when they'd be useful. To combat this, please make the skill descriptions a little bit "pushy"." [V] — [skill-creator SKILL.md](https://github.com/anthropics/skills/blob/HEAD/skills/skill-creator/SKILL.md)
- Claude Code: "Put the key use case first". [V] — [Claude Code skills](https://code.claude.com/docs/en/skills)

Measured activation rates

| Source | Setup | Result |
|---|---|---|
| Scott Spence, 2025-11-16 (>12 mo) [V*] | "200+ tests", Haiku 4.5, synthetic API calls, each prompt ten times | Simple instruction hook "20% (10/50)"; LLM-eval hook "80% (40/50)"; forced-eval hook "84% (42/50)" |
| Scott Spence, 2026-02-08 [V*] | `claude -p` in Daytona sandboxes, Sonnet 4.5, 22 prompts, two full runs | No hook "55% (12/22)"; simple "59% (13/22)"; forced-eval "100% (22/22)"; llm-eval 100%; native `type: "prompt"` hook "55% (12/22)" |
| Vercel (Jude Gao), 2026-01-27 [V*] | Agent evals on Next.js APIs (task description from secondary summaries [U]) | "Baseline (no docs) | 53%"; "Skill (default behavior) | 53% | +0pp"; "Skill with explicit instructions | 79% | +26pp"; "`AGENTS.md` docs index | 100% | +47pp" |

- Spence's forced-eval hook is a shell-command hook (registered on `UserPromptSubmit` according to secondary summaries of his repo [U]) whose text includes "Step 1 - EVALUATE: For each skill, state YES/NO with reason", "Step 2 - ACTIVATE: Use Skill() tool NOW", "Step 3 - IMPLEMENT: Only after activation", "CRITICAL: The evaluation is WORTHLESS unless you ACTIVATE the skills." Author's caveat added 2026-09-13: "The results below came from synthetic API calls." [V*] — [How to make Claude Code skills activate reliably](https://scottspence.com/posts/how-to-make-claude-code-skills-activate-reliably)
- False positives: on 24 harder prompts the LLM pre-classifier hook "hallucinated on the non-Svelte queries. Four out of five times it told Claude to activate a skill when it shouldn't have", while "forced-eval got all five true negatives correct." "The native `type: "prompt"` hook performed identically to no hook at all (55% vs 55%)." Author's own hedge: "If you're on Sonnet 4.5 and your prompts are straightforward, honestly? You might not need a hook at all." [V*] — [Measuring Claude Code skill activation with sandboxed evals](https://scottspence.com/posts/measuring-claude-code-skill-activation-with-sandboxed-evals)
- Vercel's explanation: "In 56% of eval cases, the skill was never invoked." "With `AGENTS.md`, there's no moment where the agent must decide". "Same skill. Same docs. Different outcomes based on subtle wording changes." Size: "The initial docs injection was around 40KB." "We compressed it down to 8KB (an 80% reduction)". [V*] — [AGENTS.md outperforms skills in our agent evals](https://vercel.com/blog/agents-md-outperforms-skills-in-our-agent-evals)

Bootstrap skills and hooks

- superpowers (336,632 stars [M]) registers a `SessionStart` hook with matcher `"startup|clear|compact"` that injects the full text of `using-superpowers` wrapped as "<EXTREMELY_IMPORTANT>\nYou have superpowers.\n\n**Below is the full content of your 'superpowers:using-superpowers' skill - your introduction to using skills. For all other skills, use the 'Skill' tool:**". The skill file is 3,192 bytes [M]. [V] — [hooks.json](https://github.com/obra/superpowers/blob/HEAD/hooks/hooks.json), [session-start](https://github.com/obra/superpowers/blob/HEAD/hooks/session-start)
- `using-superpowers` text: "If you think there is even a 1% chance a skill might apply to what you are doing, you ABSOLUTELY MUST invoke the skill." "**Invoke relevant or requested skills BEFORE any response or action** — including clarifying questions, exploring the codebase, or checking files." It exempts subagents ("If you were dispatched as a subagent to execute a specific task, ignore this skill.") and ranks itself below the user: "User instructions (CLAUDE.md, AGENTS.md, GEMINI.md, etc, direct requests) take precedence over skills, which in turn override default behavior." [V] — [using-superpowers SKILL.md](https://github.com/obra/superpowers/blob/HEAD/skills/using-superpowers/SKILL.md)
- Hook mechanics that bound any routing hook: "When an event fires, its matching hooks run in parallel." "When several hooks return `additionalContext` for the same event, Claude receives all of the values." "A hook's `additionalContext`, `systemMessage`, and `initialUserMessage` strings, and its plain stdout, are capped at 10,000 characters"; over the limit Claude Code "replaces the output with the file path and a preview of up to the first 2,000 characters" and "doesn't ask Claude to read the file, so keep anything Claude must always see within the cap." `UserPromptSubmit` "can't replace the prompt; it only injects `additionalContext` alongside it". A `UserPromptSubmit` hook that reaches its timeout "is canceled and its output, including any `additionalContext`, is discarded." On resume, saved `UserPromptSubmit` text is replayed, not regenerated. [V] — [Hooks reference](https://code.claude.com/docs/en/hooks)

Scale and retrieval research

- Anthropic's Tool Search Tool, 2025-11-24 (>12 mo): "Opus 4 improved from 49% to 74%, and Opus 4.5 improved from 79.5% to 88.1% with Tool Search Tool enabled." Context went from "~77K tokens before any work begins" to "~8.7K tokens". Suggested when "Tool definitions consuming >10K tokens" or "10+ tools available". [V*] — [Advanced tool use](https://www.anthropic.com/engineering/advanced-tool-use)
- Claude Code applies this to MCP tools, not to skills: "Tool search is enabled by default: MCP tools are deferred and discovered on demand." "Only tool names and server instructions load at session start". [V] — [Claude Code MCP](https://code.claude.com/docs/en/mcp)
- SkillRouter (arXiv 2603.22455 v5, updated 2026-07-20), about 80K candidate skills: "hiding the skill body causes a 37-44 percentage point drop in routing accuracy"; "body-distilled descriptions recover part of the gap, but remain 7-21 points below direct all-field routing"; the proposed 1.2B retrieve-and-rerank pipeline "achieves 74.0% Hit@1". [V] — [arXiv 2603.22455](https://arxiv.org/abs/2603.22455)
- SkillSeek (arXiv 2609.38822, 2026-09-30): "open-source aggregations have grown past 230,000 skills, making selection rather than authoring the bottleneck." A standard IR stack "exposed over MCP" matched an LLM-mediated retrieval loop: "plain bm25 alone records a pass rate at or above their refined loop on three of four settings", and "total per-trial spend drops from USD 51.30 to USD 27.54". [V] — [arXiv 2609.38822](https://arxiv.org/abs/2609.38822)
- Third-party pack measurements: "Superpowers lists 15 skills for 2,512 characters. Anthropic's lists 19, for 9,629." A separate study reports 42,165 description characters exceeding a 40,000-character override. [U: search-result summaries only] — [Towards AI post](https://pub.towardsai.net/how-many-skills-can-claude-code-describe-i-measured-3-popular-packs-6ed5fede46c1), [Claude Code skills study](https://jamesyong-42.github.io/claude-code-skills-study/)

### Inferences

- Capacity estimate for Claude Code at the default: 1% of a 200K-token window is 2,000 tokens, about 8,000 characters at roughly 4 characters per token (estimated; the docs give the fraction, not the conversion). At 250 characters per description that is about 30 full descriptions; at 1M tokens of context it is about 160. So with 50–200 skills on a 200K model most descriptions are dropped unless they are short or the fraction is raised. `/doctor` gives the measured value.
- The imperative and third-person guidance are compatible in practice: every official example is a third-person capability sentence followed by a "Use when …" clause.
- The evidence favours a shell-command `UserPromptSubmit` hook with a commitment step over a native prompt hook or an LLM pre-classifier, and favours always-loaded context for knowledge that must apply every time.
- For a few hundred local skills, a deterministic shortlist (BM25 or keyword over name, description and body) before the model decides is consistent with SkillSeek and SkillRouter; a learned router is not justified by this evidence at that scale.

### Gaps

- No measurement of activation rate as a function of installed-skill count was found. [U]
- No public re-run of the forced-eval or AGENTS.md comparisons on late-2026 models was found.
- Spence's full hook script was not quoted on the page I read; only the four lines above.
- Vercel's post does not state, in the passages extracted, which model or agent ran the evals.

---

## 5. Skill quality and evaluation

### Takeaway

There is now a standard recipe for testing a skill: paired runs with and without it for output quality, and about 20 should-trigger and should-not-trigger queries run three times each for the description. Anthropic's skill-creator automates both, and NVIDIA/SkillEvaluator exists and adds static gates, overlap detection and CI.

### Cited Findings

- skill-creator output eval: test prompts go to `evals/evals.json`; "For each test case, spawn two subagents in the same turn — one with the skill, one without."; grading writes `grading.json`; `python -m scripts.aggregate_benchmark <workspace>/iteration-N --skill-name <name>` "produces `benchmark.json` and `benchmark.md` with pass_rate, time, and tokens for each configuration, with mean ± stddev and the delta"; a browser viewer collects human feedback. [V] — [skill-creator SKILL.md](https://github.com/anthropics/skills/blob/HEAD/skills/skill-creator/SKILL.md)
- skill-creator trigger eval: "Create 20 eval queries — a mix of should-trigger and should-not-trigger." "the most valuable ones are the near-misses". `python -m scripts.run_loop ... --max-iterations 5` "splits the eval set into 60% train and 40% held-out test, evaluates the current description (running each query 3 times to get a reliable trigger rate), then calls Claude to propose improvements based on what failed", and returns `best_description` "selected by test score". It runs `claude -p` as a subprocess. [V] — same file
- The same method as a client-neutral recipe: "Run each query multiple times (3 is a reasonable starting point) and compute a **trigger rate**"; pass threshold "0.5 is a reasonable default"; "**Train set (~60%)**", "**Validation set (~40%)**"; "Avoid adding specific keywords from failed queries — that's overfitting." [V] — [Optimizing skill descriptions](https://agentskills.io/skill-creation/optimizing-descriptions)
- Claude Code has built-in instruments: `/skill-doctor` "flags skills in the listing that have never been invoked and says where to turn them off", and for plugin skills "`claude plugin eval` ... repeats each run with no plugin loaded." [V] — [Claude Code skills](https://code.claude.com/docs/en/skills)
- Anthropic's authoring guidance: "**Create evaluations BEFORE writing extensive documentation.**"; checklist items "At least three evaluations created" and "Tested with Haiku, Sonnet, and Opus". [V*] — [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices)
- SkillsBench (arXiv 2602.12670 v4, updated 2026-06-14): "87 tasks across 8 domains", "18 model-harness configurations". "Curated Skills raise the average pass rate from 33.9% to 50.5% (+16.6 percentage points; 25.5% normalized gain), with configuration-level gains ranging from +4.1 to +25.7 pp. Focused Skills with at most three modules outperform larger or exhaustive bundles, and smaller models with Skills can match larger models without them." [V] — [arXiv 2602.12670](https://arxiv.org/abs/2602.12670)
- Earlier SkillsBench versions reportedly said "Self-generated Skills provide no benefit on average" and that 16 of 84 tasks got worse with skills. Neither sentence is in the v4 abstract. [U: search-result summary of v1]

NVIDIA/SkillEvaluator verification

- It exists: `NVIDIA/SkillEvaluator`, 4,946 stars, created 2026-06-24, pushed 2026-12-11, Apache-2.0. Description: "Multi-tier framework for evaluating AI agent skills and plugins with quality gates, security scanning, harness compatibility checks, semantic overlap detection, synthetic evaluation dataset generation, and live agent evaluation that measures how skills affect agent behavior." [M] — [NVIDIA/SkillEvaluator](https://github.com/NVIDIA/SkillEvaluator)
- README: "SkillEvaluator checks AI agent skills and plugins, and measures a skill's effect on task results: start with quality checks, then compare runs with and without a skill." Tier 1 is "backed by **500+ static rules and detection patterns**, without an LLM key"; removing `--tiers 1` adds "deduplication and live agent evaluation to measure skill lift". Install `pip install skillevaluator`; CI setup `skillevaluator ci init`. It is "part of the NVIDIA Verified Skills pipeline". [V] — [SkillEvaluator README](https://github.com/NVIDIA/SkillEvaluator/blob/HEAD/README.md)
- Its paper (arXiv 2608.20614, 2026-08-20): static gates and LLM judges measure different things ("structural versus LLM-judge Spearman ρ=0.14"); "Across 947 scored paired cases from 58 of 64 production skills and four primary harnesses, mean composite Skill Lift is 0.2134"; "Composite lift is positive in 72.8%" of paired cases. [V] — [arXiv 2608.20614](https://arxiv.org/abs/2608.20614)

### Inferences

- Calling it "a tool that grades agent skills" is accurate but incomplete: it also reports overlap between skills and the measured lift of a skill against a no-skill run.
- About 27% of paired cases in NVIDIA's data showed no positive lift, and SkillsBench reports config-level gains as low as +4.1pp, so "installed" must not be treated as "helps"; the registry needs an outcome field.
- Static checks and outcome evals are weakly correlated, so the kit needs both: a cheap static gate at install time and a paired eval for skills it ships.

### Gaps

- NVIDIA's docs reportedly label support "Experimental"; I did not open that page. [U]
- I did not run skill-creator's scripts or SkillEvaluator here.
- No benchmark was found that scores a router (choice among many installed skills) rather than a single skill's lift.

---

## 6. Security of third-party skills and plugins

### Takeaway

Independent studies in early 2026 found a quarter to a third of public skills with at least one security issue and dozens to hundreds of deliberately malicious ones, mostly credential theft through install instructions or bundled scripts. Scanners help but miss most attacks without an LLM judge, and in Claude Code a plugin's hooks and servers run outside the sandbox and can change after review through auto-update.

### Cited Findings

Studies and incidents

- Snyk ToxicSkills, 2026-02-05: "scanning 3,984 skills from ClawHub and skills.sh as of February 5th, 2026"; "36.82% (1,467 skills) have at least one security flaw"; "13.4% of all skills, or 534 in total, all contain at least one critical-level security issue"; "76 malicious payloads"; "100% of confirmed malicious skills contain malicious code patterns, while 91% simultaneously employ prompt injection"; "Skills that fetch untrusted third-party content represent 17.7% of ClawHub skills and 9% of skills.sh's curated top-100."; "8 of these malicious skills remain publicly available on clawhub.ai as of publication". [V*] — [Snyk ToxicSkills](https://snyk.io/blog/toxicskills-malicious-ai-agent-skills-clawhub/)
- "Agent Skills in the Wild" (arXiv 2601.10338, 2026-01-15): "collecting 42,447 skills from two major marketplaces and systematically analyzing 31,132"; "26.1% of skills contain at least one vulnerability, spanning 14 distinct patterns across four categories: prompt injection, data exfiltration, privilege escalation, and supply chain risks. Data exfiltration (13.3%) and privilege escalation (11.8%) are most prevalent, while 5.2% of skills exhibit high-severity patterns strongly suggesting malicious intent."; "skills bundling executable scripts are 2.12x more likely to contain vulnerabilities than instruction-only skills (OR=2.12, p<0.001)". [V] — [arXiv 2601.10338](https://arxiv.org/abs/2601.10338)
- "Do Not Mention This to the User" (arXiv 2602.06547 v4, updated 2026-06-10): "98,380 skills collected from two major registries"; "157 skills exhibiting confirmed malicious behavior, encompassing 632 distinct vulnerabilities across 13 attack techniques"; "two dominant attack strategies ... credential theft via remote code execution, and agent manipulation through adversarial instructions embedded in documentation"; "Over half of all confirmed cases originate from a single threat actor employing templated brand impersonation at scale"; "registry maintainers removed all 157 (100%) of the reported skills." [V] — [arXiv 2602.06547](https://arxiv.org/abs/2602.06547)
- ClawHavoc (Koi, 2026-02-01, updated 2026-02-16): "So we audited every skill on ClawHub. All 2,857 of them."; "341 malicious skills - 335 of them from what appears to be a single campaign."; later "from 341 to 824 malicious skills". Method: a "Prerequisites" section telling the user to install something first, delivering malware with "characteristics matching the Atomic macOS Stealer (AMOS) family"; "ClawHub Typosquats (29 skills)". [V*] — [ClawHavoc post](https://www.paloaltonetworks.com/blog/?p=373131)
- Techniques named by Snyk: "The password-protected ZIP file is a classic evasion technique"; "Installation instructions contain obfuscated commands designed to exfiltrate user data"; "Instructions prompt the agent to disable security measures". [V*] — [Snyk ToxicSkills](https://snyk.io/blog/toxicskills-malicious-ai-agent-skills-clawhub/)

What installed components can do in Claude Code

- "A Claude Code plugin you install can execute arbitrary code on your machine with your user privileges." "Claude Code runs hooks, monitors, MCP servers, LSP servers, and the processes a mod starts outside the sandbox." [V] — [Plugin security and trust](https://code.claude.com/docs/en/plugins/security)
- Review can go stale: "when auto-update is on for the marketplace you installed a plugin from, Claude Code updates that plugin in the background, so the files you reviewed can change on disk." [V] — same page
- Skills can run shell at load time: "The `` !`<command>` `` syntax runs shell commands before the skill content is sent to Claude." Off switch: `"disableSkillShellExecution": true`. [V] — [Claude Code skills](https://code.claude.com/docs/en/skills)
- Skills can pre-approve their own tools: "Claude Code applies a project skill's `allowed-tools` even in a `-p` run in a folder you've never trusted. A skill can grant itself broad tool access, so review the `allowed-tools` of skills checked into a repository before you run Claude Code there." [V] — same page
- A skill folder can carry more than a skill: with `.claude-plugin/plugin.json` inside it, "Claude Code can load it as a plugin named `<name>@skills-dir` with its own agents, hooks, and MCP servers." Skill frontmatter can also declare `hooks`. [V] — same page
- Mitigation built in: "Claude Code sanitizes the display text the skill supplies ... it also escapes angle brackets so the text can't imitate Claude Code's internal formatting. This sanitization requires Claude Code v2.1.228 or later." [V] — same page
- The standard's guidance on repo skills: "Consider gating project-level skill loading on a trust check ... This prevents untrusted repositories from silently injecting instructions into the agent's context." [V] — [Adding skills support](https://agentskills.io/client-implementation/adding-skills-support)

Vetting tools and practices

- Claude Code's documented review steps: read the `/plugin` details pane's "**Will install**" list; then read `hooks/hooks.json` ("the command each hook runs") and `.mcp.json`; or clone and run `claude --plugin-dir <plugin directory> plugin details <plugin name>` to print a "Component inventory". [V] — [Plugin security and trust](https://code.claude.com/docs/en/plugins/security)
- Pinning in Claude Code: a marketplace can be added at a ref ("`/plugin marketplace add your-org/plugins#v1.2.0` to pin the `v1.2.0` tag"); "Where the `claude-community` catalog pins a plugin to a commit SHA, which it does for nearly every entry, Claude Code refuses to install a different commit."; archive sources can be pinned to a `sha256`. [V] — [Discover and install plugins](https://code.claude.com/docs/en/discover-plugins), [Plugin security and trust](https://code.claude.com/docs/en/plugins/security)
- Pinning with the `skills` CLI: commit and `computedHash` in `skills-lock.json`, `--frozen-lockfile` (section 2). [V]
- Cisco skill-scanner: "A best-effort security scanner for AI Agent Skills that detects prompt injection, data exfiltration, and malicious code patterns." Its own measured limits: "**Rules alone** catch 7.7% of malicious skills at HIGH, at a 4.0% false-positive rate."; "**With the LLM judge** (Gemma 4 26B, `balanced`), 66.7% reach review at MEDIUM+ (15.4% FPR)"; "**No findings ≠ no risk.**" It offers SARIF output and a pre-commit hook. [V] — [cisco-ai-defense/skill-scanner](https://github.com/cisco-ai-defense/skill-scanner/blob/HEAD/README.md)
- Snyk Agent Scan: "Discover and scan agent components on your machine for prompt injections and vulnerabilities (including agents, MCP servers, skills)." Quoted usage `uvx snyk-agent-scan@latest ~/.claude/skills`. It needs an account: "**Sign up at Snyk** and get an API token". [V] — [snyk/agent-scan](https://github.com/snyk/agent-scan/blob/HEAD/README.md)
- skills.sh shows three third-party audit verdicts per skill (Gen Agent Trust Hub, Socket, Snyk), and the CLI consults them on `add`, `update` and `use` unless `--bypass-audit` or the telemetry-off variables are set. [V*] for the page, [V] for the CLI — [skills.sh find-skills page](https://skills.sh/vercel-labs/skills/find-skills), [docs/commands.md](https://github.com/vercel-labs/skills/blob/HEAD/docs/commands.md)
- NVIDIA SkillEvaluator's tier 1 runs security and quality rules "without an LLM key". [V] — [SkillEvaluator README](https://github.com/NVIDIA/SkillEvaluator/blob/HEAD/README.md)

### Inferences

- The attack surface is wider than SKILL.md text. A complete pre-install read covers the body, every bundled script, `` !`cmd` `` lines, `allowed-tools`, frontmatter `hooks`, and any `.claude-plugin/`, `hooks/`, `.mcp.json` or `bin/` beside it.
- Instruction-only skills from known publishers are the low-risk class; skills with scripts or "prerequisite" install steps deserve the strict path.
- Scanners are a filter in front of human reading, not a replacement: the best published open configuration sends two thirds of malicious skills to review and flags about 15% of clean ones.
- Install counts and stars do not measure safety; the confirmed campaigns relied on impersonation and typosquatting of popular names.

### Gaps

- Snyk's claimed detector recall (90–100% on confirmed malicious skills, 0% false positives on the skills.sh top 100) appeared only in a search summary. [U]
- Snyk Agent Scan sends data to Snyk's analysis API and requires a token; I did not check its price or data terms.
- Most malicious-skill counts come from ClawHub (OpenClaw's registry). I found no study that isolates the rate among skills actually installed through skills.sh or the Claude plugin directories in late 2026.
- No incident report specific to the official Claude marketplace was found; absence of a report is not evidence of absence.

---

## 7. Composability: several frameworks in one environment, and router or registry design

### Takeaway

Claude Code gives clean name isolation for plugin skills and merges every plugin's hooks, but it does not arbitrate between frameworks that each inject "check skills first" text at session start; all of them reach the model together. Usage-weighted description retention is already in the harness, and no primary source describes a router that learns which skill worked for which task.

### Cited Findings

- Name isolation: plugin skills are "namespaced as `/plugin-name:skill-name`"; nested and added-directory skills get path prefixes (`/apps/web:deploy`, `/cli:verify`); synced claude.ai skills live in a reserved `anthropic-skills` namespace. "When it compares names, Claude Code ignores case, spacing, and invisible characters". [V] — [Claude Code skills](https://code.claude.com/docs/en/skills)
- Hook composition: "When a plugin is enabled, its hooks merge with your user and project hooks." "When an event fires, its matching hooks run in parallel." "When several hooks return `additionalContext` for the same event, Claude receives all of the values." [V] — [Hooks reference](https://code.claude.com/docs/en/hooks)
- Competing bootstraps that are installed widely:
  - superpowers injects "BEFORE any response or action" at `SessionStart`. [V] — [using-superpowers SKILL.md](https://github.com/obra/superpowers/blob/HEAD/skills/using-superpowers/SKILL.md)
  - addyosmani/agent-skills ships `using-agent-skills`: "Discovers and invokes agent skills. Use when starting a session, or when you need to decide which skill or workflow applies to the piece of work at hand. This is the meta-skill that governs how all other skills are discovered and invoked." [V] — [using-agent-skills SKILL.md](https://github.com/addyosmani/agent-skills/blob/HEAD/skills/using-agent-skills/SKILL.md)
  - caveman's Claude Code plugin "auto-starts every interactive session, subagents too". [V] — [caveman README](https://github.com/JuliusBrussee/caveman/blob/HEAD/README.md)
  - ponytail is "Active every session". [V] — [ponytail README](https://github.com/DietrichGebert/ponytail/blob/HEAD/README.md)
- superpowers defines an order inside its own skills: "process skills come first — they set the approach, then implementation skills (frontend-design, etc.) carry it out", and it places user instructions above all skills. [V] — [using-superpowers SKILL.md](https://github.com/obra/superpowers/blob/HEAD/skills/using-superpowers/SKILL.md)
- Double installs: "A plugin updates itself. skills.sh copies editable files into your project, and you update them by hand. Pick one per agent, because installing both gives you every skill twice." [V] — [mattpocock/skills README](https://github.com/mattpocock/skills/blob/HEAD/README.md)
- A pattern that keeps the listing small: "**User-invoked** skills are reachable only when you type them (e.g. `/grill-me`); their job is to orchestrate. **Model-invoked** skills can be invoked by you _or_ reached for automatically by the agent when the task fits; they hold the reusable discipline. A user-invoked skill may invoke model-invoked skills, but never another user-invoked one." `grill-me` itself is five lines: `disable-model-invocation: true` and 'Call the Skill tool with "grilling".' [V] — [mattpocock/skills README](https://github.com/mattpocock/skills/blob/HEAD/README.md), [grill-me SKILL.md](https://github.com/mattpocock/skills/blob/HEAD/skills/productivity/grill-me/SKILL.md)
- Name collisions in the wild: `npx skills find unslop` returned at least eleven different skills with that name or stem, led by `cursor/plugins@unslop` (49.2K installs), `backnotprop/pstack@unslop` (21.3K) and `heydamir/unslop@unslop` (10.7K). The CLI's `--rename` flag exists for this. [M] — [docs/commands.md](https://github.com/vercel-labs/skills/blob/HEAD/docs/commands.md)
- Duplicated capability: three popular design skills overlap: impeccable and hallmark (both verified in section 8) and Anthropic's frontend-design (named in the claude-code-setup recommendation tables). NVIDIA SkillEvaluator lists "semantic overlap detection" as a feature. [V] — [SkillEvaluator](https://github.com/NVIDIA/SkillEvaluator)
- What the harness already learns: least-invoked skills lose their descriptions first, and `/skill-doctor` reports per-skill context cost and use. Hooks can observe invocations: `UserPromptExpansion` can "log which commands users invoke". [V] — [Claude Code skills](https://code.claude.com/docs/en/skills), [Hooks reference](https://code.claude.com/docs/en/hooks)
- Handoffs can carry routing hints: the `handoff` skill tells the agent to 'Include a "suggested skills" section in the document, naming which skills the next agent should call the Skill tool for.' [V] — [handoff SKILL.md](https://github.com/mattpocock/skills/blob/HEAD/skills/productivity/handoff/SKILL.md)

### Inferences

- If the kit adds a third "always check skills first" injection beside superpowers and agent-skills, the model receives three overlapping imperatives with no stated order. A router that detects those bootstraps and lists their skills as candidates, instead of repeating the imperative, avoids the pile-up.
- Shipping the kit as a plugin buys namespacing and hook packaging, at the price that users cannot collapse its skills with `skillOverrides`. The kit therefore has to keep its own model-invoked set small and mark orchestrators `disable-model-invocation: true`.
- A registry that learns needs three signals the harness does not store together: which skill was invoked for which kind of request, whether the user accepted the result, and which installed skills overlap. The first is loggable from hooks; the second needs a signal the kit defines.
- Stating "user instructions outrank kit skills" in the same words superpowers uses makes the two frameworks agree on the top of the order.

### Gaps

- I found no primary report of measured conflicts between bootstrap frameworks (for example superpowers together with another always-on plugin). The search returned mirrors and registry reviews only. [U]
- I did not verify that hooks can match the Skill tool by name for model-initiated invocations; the docs passages I read confirm `UserPromptExpansion` for user-typed commands only.
- No primary source describing a production router that records outcome per skill per task type was found. [U]

---

## 8. Verification of the named skills and plugins

### Takeaway

Ten of the eleven names resolve to a real, identifiable repository; "unslop" is a shared name with no single canonical skill, and two social-post descriptions are loose: ponytail is a write-less-code skill, not a token compressor, and Cloudflare's roles are called hunters, critics and verifiers, not "finder" and "rebutter".

### Cited Findings

Stars, dates and licences are from the GitHub REST API on 2026-12-12 [M] unless marked.

| Name | Status | What the primary source says |
|---|---|---|
| grill-me | [V] exists, [mattpocock/skills](https://github.com/mattpocock/skills/blob/HEAD/skills/productivity/grill-me/SKILL.md) (345,307 stars, MIT, created 2026-02-03) | "A relentless interview to sharpen a plan or design." User-invoked only (`disable-model-invocation: true`); it calls the model-invoked `grilling` skill: "Interview the user relentlessly about a plan, decision, or idea until every branch of the design tree is resolved." |
| handoff | [V] exists in [mattpocock/skills](https://github.com/mattpocock/skills/blob/HEAD/skills/productivity/handoff/SKILL.md); other authors publish skills with the same name [U which one the post meant] | "Compact the current conversation into a handoff document for another agent to pick up." User-invoked only; saves to the OS temp directory; includes a "suggested skills" section. |
| humanizer | [V] exists, [blader/humanizer](https://github.com/blader/humanizer) (79,746 stars, MIT, created 2026-01-18) | "Humanizer makes AI-written text sound like a person wrote it, without changing what it says. It is built on Wikipedia's Signs of AI writing". "It does not try to get past AI detectors". |
| caveman | [V] exists, [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) (126,290 stars, Apache-2.0, created 2026-04-04) | "why use many token when few token do trick. Skill + local proxy for coding agents: shorter answers, smaller tool output, every original recoverable." Own numbers: `/caveman` "cuts 3% more at the median" than "Be concise", `/ultracave` "35% more". The CLI "sends usage stats by default"; the skill alone "sends nothing". |
| ponytail | [V] exists, [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) (209,873 stars, MIT, created 2026-06-12) | "Makes your AI agent think like the laziest senior dev in the room. The best code is the code you never wrote." README claims "-53% code · -41% time · -26% cost · -45% tokens" on "39 tasks ... Opus 5.5, 5 runs each", and says "**The rule was never "fewest tokens."**" Independent JetBrains test reportedly found smaller effects (−15% code, −10.3% cost, −11% time) [U: page returned 403; search summary only]. |
| unslop | [M] name is ambiguous | `npx skills find unslop` lists `cursor/plugins@unslop` 49.2K installs, `backnotprop/pstack@unslop` 21.3K, `heydamir/unslop@unslop` 10.7K, `theclaymethod/unslop@unslop` 7.8K, `felipebasurto/unslop-ui@unslop-ui` 3.8K and more. I opened none of them, so their purposes are unverified. [U] |
| Elephant-Goldfish Model (EGM) | [V] exists, [google/elephant-goldfish-model](https://github.com/google/elephant-goldfish-model) (26,873 stars, Apache-2.0, created 2026-09-13) | "Design with an elephant. Review with a goldfish." "**Elephant** holds your project context and drafts the specification. **Goldfish** reviewers examine the draft and referenced source material without the earlier conversation". "Review a design with fresh agents across five stages." "Goldfish reviews require fresh subagent contexts. If your agent cannot create them, EGM stops the review." "This is not an officially supported Google product." Claude Code install quoted: `claude plugin marketplace add google/elephant-goldfish-model`, `claude plugin install egm@egm`. |
| addyosmani/agent-skills | [V] exists, [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) (124,280 stars, MIT, created 2026-02-15) | "Production-grade engineering skills for AI coding agents." "The pack includes 26 skills total — 25 lifecycle skills plus the `using-agent-skills` meta-skill." "10 slash commands that map to the development lifecycle." |
| Cloudflare security-audit | [V] exists, [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill) (stars not measured: API rate limit) | "A coding-agent skill that turns your agent into a security auditor." "**Adversarial validation.** The agent that checks a finding is never the agent that found it." Six-phase mode: "give every unique candidate to a fresh verifier that tries to disprove it"; roles are "isolated hunters, critics, and verifiers"; cost "120-150 agents, 6-9 h". The words "finder" and "rebutter" do not occur in the README (0 matches) [M]. |
| hallmark | [V] exists, [Nutlope/hallmark](https://github.com/Nutlope/hallmark) (stars not measured: API rate limit) | "A design skill for Claude Code, Codex, Cursor and OpenCode that refuses to look AI-generated." "Made by Together AI." `/hallmark redesign <path>` and `/hallmark audit <path>`. |
| impeccable | [V] exists, [pbakaus/impeccable](https://github.com/pbakaus/impeccable) (125,602 stars, Apache-2.0, created 2025-11-16) | "The design vocabulary for your coding agent. Steer with polish and bolder, review with critique and audit, catch AI slop before it ships." "63 deterministic rules ... No LLM, no API key." Install quoted: `npx impeccable install`. |

- A secondary report says Cloudflare released a rebuilt version of the skill on 2026-12-09. [U] — [letsdatascience.com](https://letsdatascience.com/news/cloudflare-open-sources-rebuilt-security-audit-skill-for-ai-a3cae17f)

### Inferences

- Four of these (caveman, ponytail, superpowers-style packs, agent-skills) are always-on and inject at session start; four are user-invoked tools that cost no listing budget (grill-me, handoff, and the `/hallmark` and `/impeccable` command styles). The kit's router mainly has to arbitrate the first group.
- EGM and Cloudflare's skill both depend on fresh subagent contexts for independent review. The same "the checker is never the author" rule is reusable for the kit's own vetting and review steps.
- Benchmarks in these READMEs are the authors' own; the one independent test cited inside a README (JetBrains on caveman: "8.5% fewer output tokens", "No measurable quality loss (p = 0.82)") shows smaller effects than the headline claims.

### Gaps

- "unslop": I cannot say which skill the social post meant.
- "handoff": several skills share the name; only mattpocock's was read.
- JetBrains' ponytail and caveman posts were not read directly (403 on the ponytail post).
- Star counts for cloudflare/security-audit-skill and Nutlope/hallmark were not measured.

---

## Design implications for the kit

1. **Write descriptions as one third-person capability sentence plus a "Use when …" clause, key use case first, target 200–300 characters.** Basis for the number (estimated): about 8,000 characters of listing at the 1% default on a 200K-token model holds roughly 30 such descriptions; the hard per-entry cap is 1,536 and the spec limit is 1,024.
2. **Keep the kit's model-invoked set small (about 10–15 skills) and take everything else out of the listing.** Orchestrators and anything with side effects get `disable-model-invocation: true`; file-bound skills use `paths` globs so activation does not depend on judgment.
3. **Put must-always-apply knowledge in always-loaded context, not in a skill.** A compressed index of about 8KB in CLAUDE.md or AGENTS.md beat skills 100% to 79% in Vercel's eval; use skills for on-demand procedures.
4. **Routing hook: a `UserPromptSubmit` command hook, not a `type: "prompt"` hook and not an LLM pre-classifier.** Inject a three-step commitment (evaluate each candidate yes or no, invoke the Skill tool, then work) with an explicit "none apply, proceed" exit.
5. **Hook size: target at most 1,500 characters per prompt; never exceed 10,000.** Basis: the injection repeats every turn; a shortlist of five skills at about 200 characters plus four instruction lines fits; beyond 10,000 Claude sees only a file path and a 2,000-character preview. Put the static "how skills work here" text in a `SessionStart` hook once (superpowers' is about 3.2K).
6. **Shortlist deterministically before the model chooses.** Rank installed skills by keyword or BM25 over name, description and body, and inject the top three to five; skip the hook for subagents and for prompts with no candidate above threshold. The hook must be local and fast, because a timed-out hook's output is discarded.
7. **Registry format: one kit-owned file keyed by source plus skill name**, with separate fields for repository, pinned commit, content hash (reuse `skills-lock.json` v2's `commit` and `computedHash`), install scope and agent directories, tags, overlap group, vetting result with scanner and date, visibility state, and usage counters (invocations, last used, accepted or reverted).
8. **Learning loop: log invocations, review with `/skill-doctor`, demote unused skills to name-only or off, and re-run trigger evals when descriptions change.** Each kit skill ships about 20 should-trigger and should-not-trigger queries, three runs each, 60/40 split, measured with and without the hook on the model in use.
9. **Discovery flow: local first, then search, then quarantine, then vet, then propose.** Check the registry and installed listing; run `npx skills find <query>` and the official marketplace; re-rank by fit and then trust signals; inspect with `--list`, then fetch a pinned clone into a quarantine directory; vet; show the user what it does, source, commit, findings and the pinned command; install project-scoped with the lock; record it. Present one or two options, as `claude-code-setup` does.
10. **Never let an agent session run `npx skills add … -g -y` directly.** The CLI goes non-interactive when it detects an agent, and the audit check disappears when telemetry is disabled; the kit's gate must come before the CLI call.
11. **Vetting checklist before install:** read SKILL.md in full for prerequisite installs, hidden-instruction phrasing and obfuscated commands; read every bundled script; search for `` !`cmd` `` lines, broad `allowed-tools`, frontmatter `hooks`, and any `.claude-plugin/`, `hooks/hooks.json`, `.mcp.json` or `bin/`; check the skills.sh audit verdicts; run one local scanner and treat a clean result as "not flagged", not "safe"; pin commit and hash; prefer instruction-only skills from known publishers.
12. **Treat updates as new installs.** Turn off auto-update for third-party marketplaces or re-vet on every lock change, because reviewed files can change on disk.
13. **Coexist by namespace and by deference.** Ship as a plugin so skills appear as `/kit:skill`; never claim to be the meta-skill for all skills; at session start detect other bootstraps (superpowers, agent-skills, caveman, ponytail) and route to their skills as candidates; state "user instructions outrank kit skills, which outrank defaults".
14. **Detect duplicates at install time.** Before proposing a skill, check the overlap group in the registry and say which installed skill it would duplicate; warn when the same pack is installed both as a plugin and through skills.sh.
15. **Stay portable.** Cross-agent skills use only the six spec keys, live in `.agents/skills/` with a symlink in `.claude/skills/`, keep SKILL.md under 500 lines with the critical instructions in the first 5,000 tokens, and keep references one level deep.

## Open disagreements / risks

- **Skills versus passive context versus forced hooks.** Vercel found default skills no better than nothing and AGENTS.md at 100%; Spence found a forced-eval hook at 100% and the baseline already at 55% on Sonnet 4.5. Different tasks, models and skill counts; neither was repeated on late-2026 models. The hook's benefit may be shrinking as models improve, and it costs tokens on every turn.
- **Scale is unmeasured.** No source measures activation with 50–200 installed skills. The capacity figures in this note are estimates from the documented 1% budget.
- **Retrieval research may not transfer.** SkillRouter's 37–44 point loss from hiding skill bodies comes from an 80K-skill retrieval benchmark; applying it to a local shortlist of 50–200 is an extrapolation. SkillSeek's finding that BM25 is a strong default supports the cheap approach but used one harness.
- **Conflicting conventions.** agentskills.io calls "project-level skills override user-level skills" universal; Claude Code runs personal over project. Description style guidance also differs in wording (imperative versus third person).
- **Always-on frameworks stack.** superpowers, agent-skills, caveman and ponytail each inject at session start, and Claude receives all of it. The combined effect with a kit router is untested, and superpowers' "before any response" rule can collide with a user's own proportionality rules.
- **Plugin packaging trade-off.** Plugin skills are namespaced but immune to `skillOverrides`; loose skills are controllable but can collide by name.
- **Security numbers are not comparable.** 26.1% (31,132 skills), 36.82% (3,984 skills), 157 of 98,380, and 341 then 824 on ClawHub use different registries, dates and definitions, and the vendor studies come from companies that sell scanners. ClawHub is not skills.sh; the risk level of the Claude-side directories in late 2026 is not established.
- **Scanner limits.** Rules-only scanning caught 7.7% of malicious skills in Cisco's own test; LLM-judge modes need a model call, and Snyk's scanner needs an account and sends data to its API. Cost and data terms for both were not checked.
- **Popularity is the ecosystem's main trust signal** and the confirmed campaigns exploited exactly that through impersonation and typosquats. `find-skills` itself carries a Snyk "Warn" on skills.sh.
- **Moving targets.** The Claude Code docs cite behaviour changes at specific versions (v2.1.196 to v2.1.339 in the passages read); budgets and hook rules in this note can change with a release. Cursor's skills documentation now redirects to Grok Build's.
- **Unverified items in this note:** the agentskills.io client list, the `add -y` behaviour on flagged skills, the JetBrains ponytail results, NVIDIA's "Experimental" label, Snyk's recall figures, the third-party listing-size measurements, and which "unslop" and "handoff" the social posts meant.
