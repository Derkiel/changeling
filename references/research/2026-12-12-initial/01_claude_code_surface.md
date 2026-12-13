# Claude Code surface for the AI-native work environment kit

Researched: 2026-12-12. Sources: official Claude Code docs at https://code.claude.com/docs (fetched through WebFetch, quotes taken from the fetched pages). Local CLI checked with `claude --version` and `claude plugin ... --help` only. Nothing was installed or changed on this machine.

Legend: [DOC] = stated in the official page named next to it. [NOT RUN] = a command written from the docs and not executed here. [NOT FOUND] = not in any page fetched. [UNSURE] = partly stated or inferred.

Pages fetched (base URL https://code.claude.com/docs/en/):
- claude_code_docs_map.md (index; the full index is at https://code.claude.com/docs/llms.txt)
- plugins/create.md, plugins/components.md, plugins/install.md, plugins/dependencies.md, plugins/manifest-reference.md, plugins/marketplace-reference.md, plugins/loading.md, plugins/cli-reference.md
- hooks.md (3 chunks), skills.md (2 chunks), memory.md, sub-agents.md, scheduled-tasks.md, headless.md, cli-reference.md, settings-reference.md, managed-settings.md, env-vars.md (2 chunks), routines.md (the page title is "Automate work with scheduled tasks")
- Not fetched but linked from fetched pages: plugins/troubleshooting.md, plugins/org.md, plugins/publish.md, plugins/host-marketplace.md, settings.md, debug-your-config.md

---------------------------------------------------------------------
## 0. Local CLI check (run on this machine, no changes)

$ claude --version
2.1.346 (Claude Code)

$ claude plugin --help
Usage: claude plugin|plugins [options] [command]

Manage Claude Code plugins

Options:
  -h, --help                            Display help for command

Commands:
  configure [options] <plugin>          Show a plugin's options and which are
                                        unset, or save values from stdin with
                                        --values-stdin
  details [options] <name>              Show a plugin's component inventory and
                                        projected token cost
  disable [options] [plugin]            Disable an enabled plugin
  enable [options] <plugin>             Enable a disabled plugin
  eval [options] [target]               Run eval cases (<eval dir>/**/case.yaml
                                        or prompt.md + graders/*.md; the eval
                                        dir is evals/ unless --eval-dir or the
                                        manifest says otherwise) against a
                                        plugin and report scored results. Target
                                        is a path, a plugin name, or a
                                        `plugin@marketplace` id — installed and
                                        skills-dir plugins both resolve (and add
                                        a no-plugin baseline arm). It loads the
                                        plugin and runs its eval suite (prompts,
                                        graders; scaffold scripts and real MCP
                                        servers only when you opt in) on your
                                        machine, as you: only evaluate plugins
                                        you trust — the run's sandboxing limits
                                        what a malicious plugin can reach but is
                                        not a guarantee, and a bundled suite
                                        passing is not a security vetting. The
                                        first run in an untrusted plugin
                                        directory asks you to confirm
                                        (--trust-plugin answers for CI)
  help [command]                        display help for command
  init|new [options] <name>             Scaffold a new plugin at
                                        ~/.claude/skills/<name>/ (auto-loads
                                        next session as <name>@skills-dir)
  install|i [options] <plugin>          Install a plugin from available
                                        marketplaces (use plugin@marketplace for
                                        specific marketplace)
  list [options]                        List installed plugins
  marketplace                           Manage Claude Code marketplaces
  prune|autoremove [options]            Remove auto-installed dependencies that
                                        are no longer needed
  restore-set-aside [options] <plugin>  Give a plugin id back the options and
                                        secrets set aside when a marketplace
                                        your organization declares replaced
                                        another source
  tag [options] [path]                  Create a {name}--v{version} git tag for
                                        a plugin release, validating that
                                        plugin.json and any enclosing
                                        marketplace entry agree
  test [dir]                            Run a mod's tests
  uninstall|remove [options] <plugin>   Uninstall an installed plugin
  update [options] <plugin>             Update a plugin to the latest version
                                        (restart required to apply)
  validate [options] <path>             Validate a plugin or marketplace
                                        manifest, or the skills, agents, and
                                        commands in a directory

$ claude plugin marketplace --help
Usage: claude plugin marketplace [options] [command]

Manage Claude Code marketplaces

Options:
  -h, --help                  Display help for command

Commands:
  add [options] <source>      Add a marketplace from a URL, path, or GitHub repo
  help [command]              display help for command
  list [options]              List all configured marketplaces
  remove|rm [options] <name>  Remove a configured marketplace
  update [options] [name]     Update marketplace(s) from their source - updates
                              all if no name specified

$ claude plugin install --help
Usage: claude plugin install|i [options] <plugin>

Install a plugin from available marketplaces (use plugin@marketplace for
specific marketplace)

Options:
  --accept-command <sha256>  Accept the marketplace-declared command (a
                             command-source install, or the headersHelper that
                             fetches the archive) whose sha256 a previous --json
                             run reported as shownCommand.sha256; counts as -y
                             for exactly that command, for that plugin and
                             marketplace catalog, and nothing else. If either
                             changed (a refresh that moved the catalog counts),
                             the run refuses and reports the command again, to
                             be shown to a person again
  --config <key=value>       Set a userConfig option declared in the plugin's
                             manifest, or a bundled .mcpb server's own
                             user_config field as <server>.<key>=<value> (a bare
                             key works when only one bundled server declares
                             it). Repeatable. Values are validated against the
                             schema and stored via the same path as the
                             interactive /plugin configure flow.
  -h, --help                 Display help for command
  --json                     Print one machine-readable result line on stdout
                             instead of the human message (same exit codes; a
                             marketplace-declared command is still shown and
                             must be confirmed — pass -y when not interactive)
  --marketplace <source>     Install <plugin> (its bare name) from the
                             marketplace at this source: owner/repo, a git or
                             https URL, or a path. A marketplace not added yet
                             is added first, in user settings, under the same
                             checks as 'plugin marketplace add'
  -s, --scope <scope>        Installation scope: user, project, or local
                             (default: "user")
  -y, --yes                  Accept the displayed marketplace-declared command
                             without the confirmation prompt — a plugin
                             installed by running a command, or one whose
                             archive is fetched through a headersHelper command
                             (required when stdin or stdout is not a TTY)

Version notes: the docs mark many items with "Requires Claude Code vX". Check those against the installed build (2.1.346 on this machine) before relying on them.

---------------------------------------------------------------------
## 1. PLUGINS

### 1.1 Layout [DOC plugins/create.md, plugins/manifest-reference.md "Standard layout"]

```text
my-plugin/                      <- plugin root (the dir you pass to --plugin-dir)
├── .claude-plugin/
│   └── plugin.json             <- ONLY plugin.json goes in .claude-plugin/
├── skills/<name>/SKILL.md      <- skills (default scan)
├── commands/*.md               <- older form; prefer skills/
├── agents/*.md                 <- subagents (subfolders allowed)
├── hooks/hooks.json            <- hooks; top-level "hooks" key
├── .mcp.json                   <- MCP servers
├── .lsp.json                   <- LSP servers
├── output-styles/*.md
├── themes/*.json
├── workflows/*.js
├── monitors/monitors.json
├── bin/                        <- executables added to PATH of the Bash tool while enabled
├── scripts/                    <- NOT special: a convention; hooks point at it by path
└── (CLAUDE.md at root is NOT loaded; put instructions in a skill)
```

Quote [DOC plugins/components.md]: "Claude Code doesn't load a `CLAUDE.md` at the plugin root, and `claude plugin validate` warns `CLAUDE.md at the plugin root is not loaded as project context`."
Quote [DOC plugins/create.md]: "The plugin root is the plugin's own directory, not `~/.claude/` itself."

### 1.2 plugin.json [DOC plugins/manifest-reference.md "Fields"]

- Only required key: `name` (kebab-case; no spaces, `@`, `:`, path separators). Every component is namespaced under it.
- Names starting with `claude-`, `anthropic-`, `anthropics-`, `cc-plugin-` are an ERROR; names `claude`, `anthropic`, `anthropics`, `claude-code`, `claude-mods` are an ERROR; `claude` or `anthropic` as a whole word elsewhere is a WARNING. Choose a neutral name.
- Other top-level fields: `$schema`, `displayName`, `version` (string, not semver-checked; pins the plugin until changed), `description`, `author` (object: `name` required; `email`, `url` optional), `homepage`, `repository`, `license` (SPDX), `keywords` (array), `metadata` (free-form, ignored), `defaultEnabled` (bool, default true), `engines` (`{"claude-code": ">=2.1.400"}`, needs v2.1.323+), `dependencies` (array of `"name"`, `"name@marketplace"`, or `{name, marketplace, version}`), `network`, `userConfig` (object), `types`, `channels`, `skills` (path or array; ADDS to default scan), `commands` (REPLACES default scan), `agents` (REPLACES default scan), `hooks` (path, inline object, or array; MERGES with hooks/hooks.json), `mcpServers` (MERGES with .mcp.json), `lspServers` (MERGES), `outputStyles` (REPLACES), `workflows` (REPLACES), `experimental` (`themes`, `monitors`, `evals`).
- Unknown top-level keys are stripped with a warning; unknown keys inside `userConfig`, `channels`, `lspServers`, `monitors` entries are errors.
- Paths must start with `./` and stay inside the plugin root.

Minimal valid manifest [DOC plugins/create.md]:
```json
{
  "name": "example-kit",
  "description": "A greeting plugin to learn the basics",
  "version": "1.0.0",
  "author": { "name": "Your Name" }
}
```

### 1.3 Hooks file [DOC plugins/components.md "Hooks"]

`hooks/hooks.json` uses a TOP-LEVEL `"hooks"` key; the value has the same shape as `hooks` in settings.json:
```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Write|Edit",
        "hooks": [
          { "type": "command", "command": "\"${CLAUDE_PLUGIN_ROOT}/scripts/format.sh\"" }
        ]
      }
    ]
  }
}
```
Quote [DOC plugins/manifest-reference.md]: "A file that contains only the event map, without that wrapper, fails to load."

### 1.4 Path variables [DOC plugins/manifest-reference.md "Environment variables"; plugins/loading.md "Find plugins on disk"]

- `${CLAUDE_PLUGIN_ROOT}` = absolute path of the installed version directory, i.e. `~/.claude/plugins/cache/<marketplace>/<plugin>/<version>/`. Changes on update. Do not write state there.
- `${CLAUDE_PLUGIN_DATA}` = `~/.claude/plugins/data/<id>/`, created on first reference, kept across updates. `<id>` = plugin id with each char outside `[A-Za-z0-9_-]` replaced by `-` (`my-plugin@my-marketplace` becomes `my-plugin-my-marketplace`). Deleted on uninstall from the last scope unless `--keep-data`.
- `${CLAUDE_PROJECT_DIR}` = project root.
- Substituted in: hook `command`/`args`; MCP `command`/`args`/`env` (stdio); LSP; skill/command/agent Markdown bodies; monitor `command`. Exported to hook, MCP, LSP processes as env vars (`CLAUDE_PLUGIN_ROOT`, `CLAUDE_PLUGIN_DATA`, `CLAUDE_PROJECT_DIR`, `CLAUDE_PLUGIN_OPTION_<KEY>`). NOT present in the environment of commands run by the Bash tool [DOC].
- Exec-form hook: `{"type":"command","command":"...","args":[...]}` passes each arg without a shell.

### 1.5 Marketplace format [DOC plugins/marketplace-reference.md]

File: `<root>/.claude-plugin/marketplace.json`. Relative plugin sources resolve from the MARKETPLACE ROOT (the dir containing `.claude-plugin/`).

Top level:
- `name` (required): letters, digits, `.`, `_`, `-`; starts with letter or digit.
- `owner` (required): object; `name` required; `email`, `url` optional.
- `plugins` (required): array of plugin entries.
- `description`, `version` (or `metadata.description`, `metadata.version`), `metadata.pluginRoot` (base for bare names), `forceRemoveDeletedPlugins` (bool), `allowCrossMarketplaceDependenciesOn` (array of marketplace names), `renames` (object old name to new name or null), `$schema`.
- Reserved marketplace names include `claude-plugins-official`, `anthropic-marketplace`, `claude-community`, etc. Names starting `claudeai-` are reserved. Names that impersonate official ones (e.g. `claude-plugins-v2`, `official-claude-plugins`) are refused.

Plugin entry:
- `name` (required), `source` (required)
- `description`, `version`, `category`, `tags`, `strict` (default true), `relevance`, `dependencies`, `engines`, `defaultEnabled` (default true), `displayName`, `metadata`, `headers`, `headersHelper` (needs `"strict": false`)
- Component fields allowed in an entry: `commands`, `agents`, `skills`, `hooks` (inline object only; file path in an entry gives a load error), `outputStyles`, `themes`, `mcpServers`, `lspServers`, `userConfig`, `channels`. With `plugin.json` present and `strict: true`, the entry's component fields are APPENDED; with `strict: false` declaring them is a conflict and the plugin fails to load.

Plugin `source` types:
- relative path string: `"./plugins/formatter"` (or `"./"` for a plugin at the marketplace root).
- `{"source":"github","repo":"owner/repo","ref":"v2.0.0","sha":"<40 hex>"}`
- `{"source":"url","url":"https://gitlab.example.com/group/x.git","ref":"main"}`
- `{"source":"git-subdir","url":"...","path":"tools/formatter"}`
- `{"source":"npm","package":"@scope/name","version":"^2.0.0","registry":"..."}`
- `{"source":"archive","url":"https://...zip","sha256":"<64 hex>"}`
- `{"source":"command","command":"my-tool claude-plugin-path","timeout":120,"mode":"copy"|"link"}`

Example marketplace.json [DOC plugins/marketplace-reference.md, adapted]:
```json
{
  "name": "example-marketplace",
  "owner": { "name": "Example Team" },
  "plugins": [
    { "name": "example-kit", "source": "./plugins/example-kit" }
  ]
}
```
A repository can be marketplace and plugin at once with `"source": "./"` [DOC plugins/marketplace-reference.md "Git submodules"].

### 1.6 Adding a marketplace [DOC plugins/install.md "Add a marketplace"; plugins/cli-reference.md "plugin marketplace add"]

Sources accepted by both `/plugin marketplace add` (session) and `claude plugin marketplace add` (shell):
- GitHub: `owner/repo`, `owner/repo#ref` (pin branch or tag)
- Git URL on any host: `https://host/org/repo.git` or `git@host:org/repo.git`
- Local directory: `./my-marketplace` or `../x` (must start `./` or `../`; a bare `name/name` is read as GitHub). Also accepts the path to the `marketplace.json` file itself.
- Hosted marketplace.json: `https://example.com/marketplace.json`
- claude.ai-hosted marketplace: `claude plugin marketplace add --claudeai <name>` (v2.1.273+)

CLI flags [DOC plugins/cli-reference.md]:
```text
claude plugin marketplace add <source> [--scope user|project|local] [--sparse <paths...>] [--claudeai] [--json]
claude plugin marketplace list | update [name] | remove|rm <name>
```
`--scope` defaults to `user` and names the settings file the marketplace is declared in. `--sparse` is for github and git sources only.

Install from a marketplace not yet added, in one command [DOC install.md]: `claude plugin install <plugin> --marketplace <source>` (v2.1.292+). The marketplace is declared in user settings even with `--scope project`.

### 1.7 Installing and enabling from the shell [DOC plugins/cli-reference.md, plugins/install.md]

```text
claude plugin install <plugin>@<marketplace> [--scope user|project|local] [--yes] [--json]
claude plugin enable <plugin> [--scope ...]         # auto-detects scope when omitted
claude plugin disable [plugin] [--scope ...] | --all
claude plugin update <plugin>@<marketplace> [--scope user|project|local|managed] [--yes]
claude plugin uninstall <plugin> [--scope ...] [--keep-data] [--yes]
claude plugin list [--json] [--available]
claude plugin details <name>                         # token cost of components
claude plugin prune [--dry-run] [-y]
claude plugin validate <path> [--strict] [--json]
claude plugin tag [path] [--push] [--dry-run]        # makes {name}--v{version} tag
```
- `install` defaults to `--scope user`. Non-TTY stdin/stdout without `-y` or `--accept-command`: refused, exit 1.
- Exit codes [DOC cli-reference]: 0 success, 1 failure; `validate` adds 2 for unexpected error.
- Example from docs [DOC install.md]: `claude plugin install formatter@your-org --scope project`.
- `claude plugin install --help` above lists the exact flags of THIS build (2.1.346).

Scope values [DOC install.md "Choose an install scope"]:
- user: enabled in every project on the machine; entry in `~/.claude/settings.json` (`enabledPlugins`).
- project: enabled for everyone in the repo; entry in `.claude/settings.json` (commit it). Each collaborator still runs `claude plugin install <name>@<marketplace> --scope project` once per clone [DOC loading.md].
- local: this repo only; entry in `.claude/settings.local.json`.
- managed: set by the organization through managed settings; cannot be changed from `/plugin`.
- Precedence when the same plugin is set at several scopes: local overrides project, project overrides user, managed overrides all [DOC loading.md "Find where a plugin is enabled"].

### 1.8 enabledPlugins and extraKnownMarketplaces [DOC plugins/loading.md, plugins/marketplace-reference.md "Source objects in settings"; settings-reference.md names]

```json
{
  "enabledPlugins": {
    "example-kit@example-marketplace": true
  },
  "extraKnownMarketplaces": {
    "example-marketplace": {
      "source": { "source": "directory", "path": "/absolute/path/to/repo" }
    }
  }
}
```
Other source shapes accepted in `extraKnownMarketplaces`:
```json
{ "source": { "source": "git", "url": "https://git.example.com/org/repo.git", "ref": "main" } }
{ "source": { "source": "github", "repo": "org/repo", "ref": "v1.2.0" } }
{ "source": { "source": "file", "path": "/abs/path/marketplace.json" } }
```
The `directory` source takes a path to the marketplace root. `file` takes the json file path, and the marketplace root is two levels up. [DOC marketplace-reference.md "Fields by type"]

Note [DOC loading.md]: an enabled plugin declared only in project settings but not installed on this machine does not load until installed. `extraKnownMarketplaces` entries from an `--add-dir` directory are skipped until trust is saved [DOC loading.md].

### 1.9 Updates and versions [DOC plugins/loading.md "Versions and updates"; plugins/install.md "Keep plugins updated"]

Version resolution order [DOC loading.md "How Claude Code computes the version"]:
1. `version` in plugin.json
2. `version` in the marketplace entry
3. Otherwise from the source type: github/url/git-subdir = commit SHA, first 12 chars; archive = sha256 (12 chars); relative path in a git marketplace = commit SHA of the installed dir; local non-git directory = `unknown`; npm = `unknown`.
Quote: "a manifest that pins `"version": "1.0.0"` keeps every user on the cached copy until its author changes the string, however many commits they push." Leave `version` out to track commits.

Auto-update [DOC install.md, loading.md "When auto-update runs"]:
- Default ON for Anthropic's official marketplaces (e.g. `claude-plugins-official`) and marketplaces added from claude.ai. Default OFF for all others, including third-party and local development marketplaces.
- Override per marketplace: `autoUpdate` on its `extraKnownMarketplaces` entry, or the toggle in `/plugin` > Marketplaces.
- Timing: in an interactive session, after the first message, a random delay up to 10 minutes, then refresh and update.
- Env vars: `DISABLE_AUTOUPDATER=1` (plugin pass off unless forced), `DISABLE_UPDATES=1` (blocks both), `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1` (pass off); `FORCE_AUTOUPDATE_PLUGINS=1` forces plugin auto-updates even when `DISABLE_AUTOUPDATER` is set [DOC env-vars.md].
- Applying: "Plugin updated: <name> · Run /reload-plugins to apply". The new version loads on next launch anyway. Mid-session, hooks, MCP and LSP keep the old path until `/reload-plugins`; monitors need a restart [DOC loading.md].
- Manual: `claude plugin update <plugin>@<marketplace>`; `claude plugin marketplace update [name]` refreshes listings and does not update installed plugins [DOC install.md].

Old versions: an orphaned version directory is removed about 14 days after update or uninstall, background cleanup, only while `installed_plugins.json` lists at least one install [DOC loading.md "Cleanup of previous versions"].

### 1.10 Namespacing [DOC plugins/create.md, plugins/components.md, sub-agents.md]

- Skill: `/<plugin>:<dir>` (e.g. `skills/review/SKILL.md` in `my-plugin` is `/my-plugin:review`). A `name` in the frontmatter replaces the last segment.
- Root `SKILL.md` alone (no `skills/` dir) loads as one skill; set `name` in its frontmatter.
- Command: `commands/<file>.md` is `/<plugin>:<file>`; subdirectory adds a segment (`commands/db/migrate.md` is `/my-plugin:db:migrate`).
- Agent: `<plugin>:<name>` where name is the frontmatter `name` (or file name). Subfolders join with colons (`agents/review/security.md` is `my-plugin:review:security`). Invoke with `@agent-my-plugin:security-reviewer` or `claude --agent my-plugin:security-reviewer`.
- Hooks: no prefix.
- MCP server: shown as `plugin:<plugin>:<server>` in `/mcp`; tools named `mcp__plugin_<plugin>_<server>__<tool>` (use this full name in hook matchers and permission rules).

### 1.11 Testing a plugin [DOC plugins/create.md "Test and debug"]

- `claude --plugin-dir ./my-plugin` loads a directory or `.zip` for one session. Repeat flag for several. `--plugin-url <zip-url>` also exists.
- `/reload-plugins` picks up edits made during a session.
- `claude plugin validate ./my-plugin` (add `--strict` to fail on warnings).
- `/plugin` (Installed and Errors tabs), `claude plugin list`.

### 1.12 Name conflicts, two-copy hook risk [DOC plugins/loading.md "Name conflicts"; plugins/create.md "Convert an existing .claude/ setup"]

- Precedence on a same-named plugin: managed-locked > enabled `--plugin-dir`/`--plugin-url` > installed marketplace plugin > `~/.claude/skills/` (skills-dir) plugin > claude.ai synced.
- "Hooks when two enabled plugins share a name": only one copy's hooks run.
- Quote [DOC create.md]: "hooks have no prefix, so a hook that is in both your settings file and `hooks/hooks.json` runs twice each time its event fires."
- Plugin hooks register when the plugin is loaded for the session; they do not wait for a plugin skill to run [DOC components.md "When plugin hooks fire"].

### 1.13 Dependencies [DOC plugins/dependencies.md]

```json
{
  "name": "deploy-kit",
  "version": "3.1.0",
  "dependencies": [
    "audit-logger",
    { "name": "secrets-vault", "version": "~2.1.0" }
  ]
}
```
- Object form fields: `name` (required), `version` (semver range), `marketplace`.
- Cross-marketplace dependency needs the target in the root marketplace's `allowCrossMarketplaceDependenciesOn`.
- Dependencies auto-install with the dependent plugin at the same scope; disabling one that another enabled plugin needs is refused.

### 1.14 Plugin-provided instructions and skills-dir plugins [DOC plugins/create.md "Make a plugin load in every session"; skills.md]

- `claude plugin init <name>` scaffolds `~/.claude/skills/<name>/` with `.claude-plugin/plugin.json` and a root `SKILL.md`. It auto-loads next session as `<name>@skills-dir` with no install step, unless managed settings block skills-dir plugins.
- A project can ship the same layout at `<project>/.claude/skills/<name>/` [DOC create.md].

### 1.15 Plugin config values [DOC plugins/manifest-reference.md "User configuration"]

- `userConfig` keys: `type` (string|number|boolean|directory|file), `title`, `description` (both required), `required`, `default`, `options`, `multiple`, `sensitive` (true stores in the credential store), `min`, `max`.
- Reference: `${user_config.KEY}` in MCP/LSP config, exec-form hook args, and skill content (sensitive values become placeholders in skill content); `CLAUDE_PLUGIN_OPTION_<KEY>` env var in hook processes.
- Non-sensitive values land in `pluginConfigs` in settings.json [DOC manifest-reference.md "Where values are stored"].

---------------------------------------------------------------------
## 2. HOOKS

### 2.1 Event list [DOC hooks.md, the event table at the top of "Hook events"]

The reference lists 35 events:
SessionStart, Setup, UserPromptSubmit, UserPromptExpansion, PreSkillShellCommand, PreToolUse, PermissionRequest, PermissionDenied, PostToolUse, PostToolUseFailure, PostToolBatch, Notification, MessageDisplay, SubagentStart, SubagentStop, TaskCreated, TaskCompleted, Stop, StopFailure, Interrupt, TeammateIdle, InstructionsLoaded, ConfigChange, CwdChanged, DirectoryAdded, FileChanged, WorktreeCreate, WorktreeRemove, PreCompact, PostCompact, PreModelSwitch, PostModelSwitch, Elicitation, ElicitationResult, SessionEnd.

Note: the fetched page did not include a full stdin schema for Notification, StopFailure, Interrupt, DirectoryAdded, WorktreeCreate, WorktreeRemove, Elicitation, ElicitationResult, UserPromptExpansion details beyond the rows noted below. Marked where relevant.

### 2.2 Matchers [DOC hooks.md]

- `"*"`, `""`, or omitted = match all.
- Letters, digits, `_`, `-`, spaces, `,`, `|` = exact-string list (e.g. `Edit|Write`).
- Any other character = JavaScript regex, unanchored (e.g. `mcp__.*`).
- `FileChanged` and `StopFailure` accept only `|` as separator.
- Matcher values by event:
  - PreToolUse, PostToolUse, PostToolUseFailure, PermissionRequest, PermissionDenied: tool name (`Bash`, `Edit|Write`, `mcp__.*`)
  - SessionStart: `startup`, `resume`, `clear`, `compact`, `fork`
  - Setup: `init` (for `claude --init-only` or `claude -p --init`), `maintenance` (for `claude -p --maintenance`)
  - SessionEnd: `clear`, `resume`, `logout`, `prompt_input_exit`, `other`
  - PreCompact, PostCompact: `manual`, `auto`
  - SubagentStart, SubagentStop: agent type (`general-purpose`, `Explore`, `Plan`, ...)
  - ConfigChange: `user_settings`, `project_settings`, `local_settings`, `policy_settings`, `skills`
  - Interrupt: `user`, `session`, `system`
  - InstructionsLoaded: `session_start`, `nested_traversal`, `path_glob_match`, `include`, `compact`
  - FileChanged: literal filenames (`.envrc|.env`)
  - Elicitation, ElicitationResult: MCP server name
  - UserPromptSubmit, PostToolBatch, Stop, TeammateIdle, TaskCreated, TaskCompleted, WorktreeCreate, WorktreeRemove, MessageDisplay: no matcher (always fire)

### 2.3 Common stdin fields (every event) [DOC hooks.md]

`session_id`, `prompt_id`, `transcript_path`, `cwd`, `scratchpad_dir`, `permission_mode` (`default`, `plan`, `acceptEdits`, `auto`, `dontAsk`, `bypassPermissions`), `effort` (object with `level`), `hook_event_name`. Subagent contexts add `agent_id` and `agent_type`.

### 2.4 Event-specific stdin and output [DOC hooks.md per-event sections]

- SessionStart
  - stdin: `source` (`startup`|`resume`|`clear`|`compact`|`fork`), `model` (may be absent), `agent_type` (with `claude --agent <name>`), `session_title` (when set). For `resume`/`fork` with a prior response also `seconds_since_last_response`, `context_tokens`, `prompt_cache_likely_expired`, `estimated_cache_write_usd` (v2.1.251+).
  - output: `hookSpecificOutput.additionalContext`; also `hookSpecificOutput.sessionTitle`, `initialUserMessage`, `watchPaths`, `reloadSkills`. Plain stdout with exit 0 is also added to context.
  - Example: `{"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "Current branch: feat/auth-refactor"}}`
  - Env file: `CLAUDE_ENV_FILE` is available to SessionStart, Setup, CwdChanged, FileChanged. Append `export` lines with `>>`. Bash commands source the file before each command.
- UserPromptSubmit
  - stdin: `prompt`, `session_title`.
  - output: top-level `"decision": "block"` with `reason`; `hookSpecificOutput.additionalContext`, `sessionTitle`, `suppressOriginalPrompt`. Exit 2 blocks the prompt; plain stdout with exit 0 becomes context.
- PreToolUse
  - stdin: `tool_name`, `tool_input`, `tool_use_id`; for MCP tools `mcp_server` (`name`, `source`).
  - output: `hookSpecificOutput.permissionDecision` (`allow`|`deny`|`ask`|`defer`), `permissionDecisionReason`, `updatedInput`, `additionalContext`. Exit 2 blocks the call.
- PostToolUse
  - stdin: `tool_name`, `tool_input`, `tool_response`, `tool_use_id`, `duration_ms` (optional).
  - output: `decision` (`"block"`), `reason`, `additionalContext`, `updatedToolOutput`, `updatedMCPToolOutput`.
- PostToolUseFailure: `tool_name`, `tool_input`, `tool_use_id`, `error` (string), `is_interrupt` (optional bool), `duration_ms` (optional).
- PostToolBatch (no matcher): `tool_calls` (array of `tool_name`, `tool_input`, `tool_use_id`, `tool_response`).
- PermissionRequest: `tool_name`, `tool_input`, `permission_suggestions` (optional). No `tool_use_id`. Output: `hookSpecificOutput.decision` with `behavior` (`allow`|`deny`), `updatedInput`, `updatedPermissions`, `message`, `interrupt`.
- PermissionDenied: `tool_name`, `tool_input`, `tool_use_id`, `reason`. Output `retry: true` asks Claude to retry.
- Stop (no matcher)
  - stdin: `stop_hook_active` (true when Claude is already continuing due to a stop hook), `last_assistant_message`, `background_tasks`, `session_crons`.
  - output: top-level `"decision": "block"` and `"reason"` (reason required with block). Exit 2 routes stderr as the reason.
  - Example from docs: `{"decision": "block", "reason": "Must be provided when Claude is blocked from stopping"}`
- SubagentStop
  - stdin: `stop_hook_active`, `agent_id`, `agent_type`, `agent_transcript_path` (the subagent's own transcript under `subagents/`), `last_assistant_message`. `transcript_path` is the main session transcript.
  - output: `decision: "block"` + `reason`, or `hookSpecificOutput.additionalContext`; set `hookEventName` to `"SubagentStop"` in hookSpecificOutput.
- PreCompact
  - stdin: `trigger` (`manual`|`auto`), `custom_instructions` (text passed to `/compact`, or null).
  - output: exit 2 or `"decision": "block"` blocks compaction.
- PostCompact: `trigger`, `compact_summary` (the summary text).
- SessionEnd
  - stdin: `reason` (`clear`|`resume`|`logout`|`prompt_input_exit`|`other`).
  - timeout: default 1.5 s. Raise with `CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS` (also the default per-hook timeout for hooks without their own `timeout`). Hooks that outlive the budget are cut off.
  - exit 2: stderr shown to the user, action not blocked.
- TaskCompleted: `task_id`, `task_subject`, `task_description` (optional), `teammate_name`, `team_name` (optional). Exit 2 keeps the task open and feeds stderr back. JSON `{"decision":"block","reason":"..."}` keeps it open.
- InstructionsLoaded (no decision control): `file_path`, `memory_type` (`User`|`Project`|`Local`|`Managed`), `load_reason` (`session_start`|`nested_traversal`|`path_glob_match`|`include`|`compact`), optional `globs`, `trigger_file_path`, `parent_file_path`.
- CwdChanged: `old_cwd`, `new_cwd`. CLAUDE_ENV_FILE available.
- FileChanged: `file_path`, `event` (`change`|`add`|`unlink`). Uses a filesystem watcher, so it fires for any change.
- Setup: `trigger` (`init`|`maintenance`). Cannot block; JSON output discarded.
- UserPromptExpansion: matches `command_name`; `expansion_type` (`slash_command`|`mcp_prompt`), `command_name`, `command_args`, `command_source`, `prompt`. Output: `decision: "block"`, `reason`, `additionalContext`.
- PreModelSwitch / PostModelSwitch: `from_model`, `to_model`. PostModelSwitch exit 0 plain text becomes context.
- Event-specific stdin for Notification, StopFailure, Interrupt, DirectoryAdded, WorktreeCreate, WorktreeRemove, Elicitation, ElicitationResult, TeammateIdle, ConfigChange, MessageDisplay, PreSkillShellCommand: NOT FOUND in the fetched text beyond the notes above. Partial: PreSkillShellCommand matcher `Bash|PowerShell`, can only block; MessageDisplay output `displayContent`, display only.

### 2.5 Exit codes [DOC hooks.md "Exit codes"]

- 0: success. Stdout parsed as JSON if it is one JSON object; otherwise plain text. For UserPromptSubmit, UserPromptExpansion, SessionStart, PostModelSwitch, plain text becomes context for Claude. Stderr not shown to Claude.
- 2: blocking error; stderr is the reason. Effect is per event:
  - Blocks: PreToolUse, UserPromptSubmit, UserPromptExpansion, PreSkillShellCommand, PreCompact, ConfigChange, TaskCreated (rolls back), TaskCompleted, Elicitation (declines), ElicitationResult.
  - Continues the conversation: Stop, SubagentStop, TeammateIdle.
  - Shows stderr only, no block: PostToolUse, PostToolUseFailure, SessionStart, SessionEnd, SubagentStart, CwdChanged, FileChanged, PostCompact, PostModelSwitch.
  - Ignored: Notification, Setup, StopFailure, Interrupt, InstructionsLoaded, MessageDisplay.
- Other codes: non-blocking error, action proceeds, unless `onFailure: "block"` is set on the handler.

### 2.6 Universal JSON output [DOC hooks.md]

- `continue` (default true; false ends Claude's turn; does not by itself block a PreToolUse call)
- `stopReason` (shown to user when continue is false)
- `suppressOutput` (default false)
- `systemMessage` (warning shown to user)
- `terminalSequence`
- `decision` + `reason` at top level for: UserPromptSubmit, UserPromptExpansion, PostToolUse, PostToolUseFailure, PostToolBatch, Stop, SubagentStop, ConfigChange, PreCompact.
- `hookSpecificOutput` must include `hookEventName`.

### 2.7 Hook handler types and fields [DOC hooks.md "Hook types" and "command hook fields"]

All types: `type`, `if`, `timeout`, `statusMessage`; `once` is honored only in skill frontmatter.

- `command`: `command` (shell form) or `args` (exec form), `async` (run in background), `asyncRewake` (wake Claude on exit 2), `shell` (`"bash"` or `"powershell"`), `onFailure` (`"continue"` or `"block"`), `timeout`. Default timeout 600 s.
- `http`: `url`, `headers`, `allowedEnvVars`, `onFailure`. Body POSTed as JSON. Default timeout 600 s.
- `mcp_tool`: `server`, `tool`, `input` (supports `${path}`), `onFailure`. Default 600 s.
- `prompt`: `prompt` (use `$ARGUMENTS` for the input JSON), `model`. Default 30 s.
- `agent`: same fields as prompt, experimental. Default 60 s.
- `if`: permission-rule syntax, one rule only (e.g. `"Bash(git *)"`, `"Edit(*.ts)"`).
- `async` is a command-hook field; in `-p` mode, async hooks still running at teardown are killed and recorded as `cancelled` [DOC hooks.md, headless.md].

### 2.8 Configuration shape [DOC hooks.md; plugins/components.md "Hooks"]

settings.json (user `~/.claude/settings.json`, project `.claude/settings.json`, local `.claude/settings.local.json`, managed):
```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|resume|clear|compact",
        "hooks": [
          { "type": "command", "command": "${CLAUDE_PROJECT_DIR}/.claude/hooks/brain-index.sh", "timeout": 10 }
        ]
      }
    ],
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          { "type": "command", "if": "Bash(rm *)", "command": "${CLAUDE_PROJECT_DIR}/.claude/hooks/block-rm.sh" }
        ]
      }
    ]
  }
}
```
Plugin hooks: `hooks/hooks.json` with the top-level `"hooks"` key wrapping the same event map. Hook locations per [DOC hooks.md "Hook locations"]: `~/.claude/settings.json`, `.claude/settings.json`, `.claude/settings.local.json`, managed policy, plugin `hooks/hooks.json` (and manifest `hooks` key), skill frontmatter, subagent frontmatter.

### 2.9 Composition, dedupe, limits [DOC hooks.md "Configuration" and "Hook limits"]

- Matching hooks for an event run IN PARALLEL [DOC hooks.md].
- More than 12 prompt/agent hooks: 12 run at once, rest queue.
- Entries MERGE across settings levels rather than replacing each other.
- An identical handler defined in more than one settings file runs ONCE. Plugin and skill copies stay separate, so they can run twice [DOC hooks.md; plugins/create.md].
- Execution order among matching hooks: NOT FOUND.
- Size: `additionalContext`, `systemMessage`, `initialUserMessage`, and plain stdout are each capped at 10,000 characters per field. Over the cap, the output is saved to a file; Claude gets the path and a 2,000-character preview. PreCompact stdout is the exception [DOC hooks.md].
- Skill hooks: up to 1,024 hooks per skill source; matchers total at most 16,384 characters (v2.1.304+).

### 2.10 Environment variables for command hooks [DOC hooks.md]

- `CLAUDE_PROJECT_DIR` (the session's starting directory; the worktree if started with `--worktree`)
- `CLAUDE_PLUGIN_ROOT`, `CLAUDE_PLUGIN_DATA`, `CLAUDE_PLUGIN_OPTION_<KEY>` (plugin hooks)
- `CLAUDE_ENV_FILE` (SessionStart, Setup, CwdChanged, FileChanged only)
- `CLAUDE_CODE_REMOTE` (`"true"` in remote web sessions), `CLAUDE_CODE_BRIDGE_SESSION_ID`, `CLAUDE_EFFORT`, `CLAUDE_CODE_GIT_BASH_PATH` (Windows)
- `CLAUDE_CODE_SESSIONEND_HOOKS_TIMEOUT_MS` (see SessionEnd above)

### 2.11 Debugging and disabling [DOC hooks.md "Debug hooks"; settings-reference.md]

- `/hooks`: read-only menu of configured hooks with source; `All events` shows every event.
- `claude --debug` (optionally `--debug='hooks'`-style filter per CLI reference); logs under `~/.claude/debug/`. Search for `hook failed`.
- Transcript shows `<hook name> hook failed` when a hook fails.
- `"disableAllHooks": true` in settings turns hooks off. Managed hooks are not affected by lower-level settings.

### 2.12 Running `claude -p` from inside a hook [NOT FOUND as guidance]

- Docs do not say whether this is supported or discouraged. Known facts: in `-p` mode async hooks still running at teardown are killed; "If your hook's work must outlive a `claude -p` session, start a fully detached process from it" [DOC hooks.md].
- `-p` runs hooks from `.claude/settings.json` and plugins unless `--bare` is used [DOC headless.md "Start faster with bare mode"]. A hook that calls `claude -p` would therefore run hooks again inside the child. No recursion guard is documented [NOT FOUND].

---------------------------------------------------------------------
## 3. SKILLS

### 3.1 SKILL.md frontmatter [DOC skills.md "Frontmatter reference"]

Only `name` and `description` are required by the Agent Skills spec; Claude Code recommends `description`. Fields are ignored if unknown. Booleans accept true/false, yes/no, on/off, 1/0 in any case. Skill fields use hyphens (`disable-model-invocation`, `argument-hint`). Subagent fields use camelCase (`permissionMode`, `maxTurns`). Use the exact names below.

| Field | Notes |
| :- | :- |
| `name` | Defaults to the directory name. Lowercase letters, digits, hyphens by convention. Hard length limit NOT FOUND for skills (agents: max 256 chars). |
| `description` | Recommended. Used to decide when Claude loads the skill. Combined with `when_to_use` it is cut at 1,536 characters in the listing. Falls back to first non-empty content line if omitted. |
| `when_to_use` | Extra trigger text, appended to description, counted toward the 1,536-char cap. |
| `argument-hint` | Autocomplete hint, e.g. `[issue-number]`. |
| `arguments` | Named args (space-separated string or YAML list) for `$name` substitution. |
| `disable-model-invocation` | Default `false`. `true` stops Claude auto-loading it and removes its description from context. |
| `user-invocable` | Default `true`. `false` hides it from the `/` menu; Claude can still invoke it. |
| `allowed-tools` | Tools usable without prompt while the skill is active. |
| `disallowed-tools` | Tools removed from the pool while the skill is active. |
| `model` | Model for the turn, or `inherit`. |
| `effort` | `low`, `medium`, `high`, `xhigh`, `max`. |
| `context` | `fork` runs the skill in a subagent. |
| `agent` | Subagent type when `context: fork` (`Explore`, `Plan`, `general-purpose`, or custom). Default `general-purpose`. |
| `background` | Only with `context: fork`. Default `true`. `false` waits for result. |
| `hooks` | Hook definitions as a map keyed by event name. `once` honored here only. |
| `paths` | Glob patterns; skill activates for matching files. |
| `shell` | `bash` (default) or `powershell` for injected commands. |
| `metadata` | Free-form map; Claude Code ignores it. |
| `license`, `compatibility` | Agent Skills spec fields; `compatibility` max 500 chars; not acted on. |

Outside Claude Code (claude.ai uploads, Skills API) only `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools` are accepted [DOC skills.md].

Example [DOC skills.md "context: fork"]:
```yaml
---
name: deep-research
description: Research a topic thoroughly
context: fork
agent: Explore
---
Research $ARGUMENTS thoroughly: ...
```

### 3.2 Locations and precedence [DOC skills.md "Where skills live"]

| Scope | Path |
| :- | :- |
| Enterprise (managed) | `.claude/skills/` inside the managed settings directory |
| Personal | `~/.claude/skills/<name>/SKILL.md` |
| Project | `.claude/skills/<name>/SKILL.md` |
| Nested | `<subdir>/.claude/skills/<name>/SKILL.md` (sessions in or below `<subdir>`) |
| Additional directory | `.claude/skills/` in a `--add-dir` directory |
| Plugin | `<plugin>/skills/<name>/SKILL.md`, invoked `/<plugin>:<name>` |
| claude.ai | Skills enabled on the account (cloud, Cowork, synced) |

Precedence for the same name: enterprise over personal, personal over project. Plugin skills are namespaced and do not collide.
Discovery: `.claude/skills/` is searched from the start directory up to the repo root; nested skills load the first time Claude reads or edits a file in that subdirectory. Plugins are read only from the primary working directory, not from parent directories [DOC loading.md "Check why a repository plugin didn't load"].

### 3.3 Loading behavior [DOC skills.md "Skill content lifecycle" and listing sections]

- At start, only a LISTING of skill names and descriptions is in context so Claude knows what exists. The full SKILL.md loads when invoked (`/name` by you, or Claude when the description matches).
- Once loaded, content stays in the conversation. After compaction Claude Code can keep only the start of an invoked skill, so put key instructions near the top [DOC skills.md "Troubleshooting"].
- Subagents with preloaded `skills` get full content at startup.
- Claude follows descriptions, not guaranteed rules. "A rule that must hold every time" belongs in a hook [DOC skills.md "Claude stops following a skill"].

### 3.4 Listing character budget [DOC skills.md "Skill descriptions are cut short"; env-vars.md]

- Budget = 1% of the model's context window (fallback 8,000 characters).
- Override with `skillListingBudgetFraction` setting (e.g. `0.02`) or env var `SLASH_COMMAND_TOOL_CHAR_BUDGET` (fixed character count; legacy name). Env var text: "The budget scales dynamically at 1% of the context window, with a fallback of 8,000 characters."
- Per-entry cap: 1,536 chars for description + when_to_use; configurable with `skillListingMaxDescChars`.
- On overflow: every skill NAME stays listed; descriptions are dropped starting from the least-invoked skills [DOC skills.md].
- `skillOverrides` setting can set a skill to `"name-only"` so it lists without a description.
- `/doctor` estimates listing cost; `/context` Skills row shows the post-budget size; `--debug` logs a warning on overflow.

### 3.5 Dynamic context injection [DOC skills.md "Dynamic context injection"]

- Inline: `` !`git diff HEAD` `` (recognized at start of line or after whitespace). Output replaces the placeholder before Claude sees the skill. Output is not re-scanned.
- Multi-line: fenced block opened with ` ```! `.
- Non-zero exit aborts the invocation (except exit 1 from search/diff tools). Append `|| true` for commands that may fail.
- Disable for all user/project/plugin skills with `"disableSkillShellExecution": true` in settings (managed settings recommended). Each command is replaced with `[shell command execution disabled by policy]`.

### 3.6 String substitutions [DOC skills.md "String substitutions"]

- `$ARGUMENTS` (all args), `$ARGUMENTS[N]` (0-based), `$N` (shorthand), `$name` (from `arguments` frontmatter)
- `${CLAUDE_SESSION_ID}`, `${CLAUDE_EFFORT}`, `${CLAUDE_SKILL_DIR}` (directory containing SKILL.md), `${CLAUDE_PROJECT_DIR}`
- `${CLAUDE_PLUGIN_ROOT}`, `${CLAUDE_PLUGIN_DATA}`: plugin skills only
- `\$` escapes a literal dollar sign before a digit or name.
- If no placeholder receives args, `ARGUMENTS: <value>` is appended.
- Example from docs: `allowed-tools: Bash("${CLAUDE_SKILL_DIR}/scripts/render.sh" *)`

### 3.7 Supporting files and size [DOC skills.md "Add supporting files"]

Folder layout: `SKILL.md` (overview, under 500 lines recommended), `reference.md`, `examples.md`, `scripts/helper.py` (executed, not loaded). Reference the files from SKILL.md so Claude knows when to read them.

### 3.8 Live changes, reload [DOC skills.md "Live changes"; plugins/create.md]

- Claude Code watches personal, project and `--add-dir` `.claude/skills/` directories; add/edit/remove takes effect in the current session (not in bare mode). If not picked up: `/reload-skills`.
- Plugin changes to `.mcp.json`, `agents/`, `output-styles/`, `hooks/` need `/reload-plugins`.

### 3.9 Commands vs skills [DOC skills.md "Commands vs. skills"]

- `.claude/commands/<name>.md` still works; same frontmatter except `name` and `paths`.
- A skill and a command with the same name resolve to the skill.
- Subdirectories in `commands/` become colon-namespaced (`frontend/component.md` is `/frontend:component`).

### 3.10 Troubleshooting [DOC skills.md "Troubleshooting"]

- Malformed frontmatter: skill body loads with empty metadata; run `claude --debug`. Check with `claude plugin validate ~/.claude/skills` (v2.1.233+).
- `claude plugin validate` checks plugin manifest and frontmatter of skills, agents, commands.
- `What skills are available?` asks Claude to list them.

---------------------------------------------------------------------
## 4. MEMORY

### 4.1 CLAUDE.md locations and load order [DOC memory.md "Choose where to put CLAUDE.md files"]

Order from broadest to most specific (loaded concatenated; later content read last):
1. Managed policy: macOS `/Library/Application Support/ClaudeCode/CLAUDE.md`; Linux and WSL `/etc/claude-code/CLAUDE.md`; Windows `C:\Program Files\ClaudeCode\CLAUDE.md`
2. User: `~/.claude/CLAUDE.md`
3. Project: `./CLAUDE.md` or `./.claude/CLAUDE.md`
4. Local: `./CLAUDE.local.md` (add to .gitignore)

- CLAUDE.md and CLAUDE.local.md in the directory hierarchy ABOVE the working directory load at launch. Files in subdirectories load on demand, when Claude reads/writes/edits a file there [DOC memory.md].
- Within a directory, CLAUDE.local.md is appended after CLAUDE.md.
- Managed `claudeMd` key inside managed-settings.json is an alternative to the managed file.
- `claudeMdExcludes` (array of glob patterns) skips specific ancestor files; arrays merge across layers.
- Comments: block-level HTML comments are stripped before injection.
- Advice: target under 200 lines per CLAUDE.md [DOC memory.md "Write effective instructions"]. In a 200K context window the warning starts at 40,000 characters per file.
- Plugin CLAUDE.md at root: not loaded (see plugins section).

### 4.2 @import syntax [DOC memory.md "Import additional files"]

- `@path/to/file` anywhere in CLAUDE.md. Relative paths resolve relative to the file containing the import. Absolute paths and `~` paths allowed.
- Max depth: "a maximum depth of four hops".
- Paths with spaces: escape each space with `\`. Quoted paths are not imported.
- Imports inside code spans or fenced code blocks are not parsed.
- Example from docs (works from user CLAUDE.md): `- @~/.claude/my-project-instructions.md`
- External imports: an import whose path resolves outside the working directory in a PROJECT-level memory file triggers an approval dialog on first interactive start. User-scope files (`~/.claude/CLAUDE.md`, `~/.claude/rules/`) load without the dialog, except in Cowork sessions [DOC memory.md].
- Imports do not reduce context cost; they load with the importing CLAUDE.md.

### 4.3 Rules: `.claude/rules/` and `~/.claude/rules/` [DOC memory.md "Organize rules with .claude/rules/"]

- Project: `.claude/rules/**/*.md` (recursive). User: `~/.claude/rules/**/*.md`, loaded for every project, before project rules.
- Rules without `paths` load at launch with the same priority as `.claude/CLAUDE.md`.
- Path-scoped: frontmatter
  ```markdown
  ---
  paths:
    - "src/api/**/*.ts"
  ---
  ```
  Loads when Claude reads/writes/edits a matching file (or cats a single matching file). Patterns are relative to the rule's base directory (project root for project rules; primary working directory for user rules). Brace expansion allowed (`src/**/*.{ts,tsx}`).
- Only `paths` is read from rule frontmatter; invalid YAML means the frontmatter is ignored.
- Symlinks: a symlink to outside the working directory counts as an external import; keep shared rules in `~/.claude/rules/` to load them without approval.
- `--setting-sources` without `project` skips project rules [DOC memory.md].

### 4.4 AGENTS.md [DOC memory.md "AGENTS.md"] (see also section 10)

Claude Code reads AGENTS.md natively (v2.1.277+) but only when there is no CLAUDE.md or CLAUDE.local.md in the working directory or above it (`~/.claude/CLAUDE.md` and managed CLAUDE.md and rules do not count). Otherwise use `@AGENTS.md` in a CLAUDE.md.

### 4.5 Auto memory [DOC memory.md "Auto memory"]

- Scope: per repository (git root) and shared across worktrees and subdirectories of that repo. Outside git, project root. NOT global across projects.
- Storage: `~/.claude/projects/<project>/memory/`. `<project>` derived from the git repo. `CLAUDE_CODE_PROJECT_DIR_NAME` (with `CLAUDE_CONFIG_DIR`) names the `<project>` folder (v2.1.234+).
- Contents: `MEMORY.md` (index, one line per memory, loaded at session start) + topic files (`user_role.md`, `feedback_testing.md`, ...). Topic files are NOT loaded at startup; Claude reads them on demand.
- Load limit: "the first 200 lines or 25KB of MEMORY.md, whichever comes first, load at session start." Over the limit, a write succeeds but Claude gets an error telling it to rewrite the index.
- Memory types recorded in frontmatter `type`: `user`, `feedback`, `project`, `reference`. A `modified` ISO 8601 timestamp is added to frontmatter.
- Machine-local; not shared across machines or cloud environments.
- Enable/disable: `/memory` toggle (saves `autoMemoryEnabled` to `~/.claude/settings.json`); in a project file set `"autoMemoryEnabled": false`; env `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` (or `0` to force on).
- Relocate: `"autoMemoryDirectory": "~/my-custom-memory-dir"` in any settings scope. Must be an absolute path or start with `~/`. In a project settings file it is honored only under the workspace-trust rule for hooks [DOC memory.md]. The docs do not say how the per-project subfolder is laid out under a custom directory [UNSURE].
- Cleanup: old transcripts deleted after `cleanupPeriodDays`, memory files excluded from that sweep [DOC memory.md].
- Edit/inspect: `/memory`.

### 4.6 Consolidation / "auto dream" [NOT FOUND]

No page in the fetched docs or the docs map mentions a dreaming, `/dream`, or "auto dream" feature. The memory page documents only the automatic write-to-MEMORY.md behavior and the 200-line/25KB read limit.

### 4.7 Subagent persistent memory [DOC sub-agents.md "Memory directories"]

Frontmatter `memory: user | project | local`:
- `user`: `~/.claude/agent-memory/<agent-name>/`
- `project`: `.claude/agent-memory/<agent-name>/`
- `local`: `.claude/agent-memory-local/<agent-name>/`
When memory is on, Read, Write, and Edit are added to the subagent's tools unless listed in `disallowedTools`.

---------------------------------------------------------------------
## 5. SUBAGENTS [DOC sub-agents.md "Supported frontmatter fields"]

### 5.1 Frontmatter (exact names)

- `name` (required, max 256 chars, no `:`, must not start with `-`)
- `description` (required; used for delegation; keep short, combined descriptions over ~15,000 tokens trigger a startup warning)
- `tools` (comma string or YAML list; inherits all if omitted)
- `disallowedTools`
- `model`: `sonnet`, `opus`, `haiku`, `fable`, full model ID, or `inherit`
- `permissionMode`: `default`, `acceptEdits`, `auto`, `dontAsk`, `bypassPermissions`, `plan`, `manual`. IGNORED for plugin subagents.
- `maxTurns`
- `autoCompactWindow` (>= 100000; v2.1.296+)
- `skills` (preloaded, full content injected at startup)
- `mcpServers` (names or inline; IGNORED for plugin subagents)
- `hooks` (IGNORED for plugin subagents)
- `memory` (`user`|`project`|`local`)
- `background` (`true` keeps it in the background)
- `omitClaudeMd` (`true` skips user, project, local CLAUDE.md; managed still loads)
- `effort` (`low`, `medium`, `high`, `xhigh`, `max`)
- `isolation` (`worktree` only)
- `color` (`red`, `blue`, `green`, `yellow`, `purple`, `orange`, `pink`, `cyan`)
- `initialPrompt` (auto-submitted first turn when run as the main session agent; ignored for plugin subagents)
- `experimental` (map; `cacheTtl`: `5m` or `1h`)
Unknown fields are silently ignored.

Plugin agents additionally ignore `permissionMode`, `hooks`, `mcpServers`, `initialPrompt` [DOC components.md "Frontmatter fields in plugin agents"].

### 5.2 Locations and precedence [DOC sub-agents.md]

1. Managed settings (highest)
2. `--agents` CLI flag (JSON; current session)
3. `.claude/agents/` (project)
4. `~/.claude/agents/` (user)
5. Plugin `agents/` (lowest)
Scans `.claude/agents/` and `~/.claude/agents/` recursively; identity comes from `name`.

### 5.3 Plugin agent reference

`plugin-name:agent-name`, e.g. `claude --agent my-plugin:security-reviewer`. Subfolders add colon segments.

### 5.4 Nesting [DOC sub-agents.md "Can subagents spawn subagents?"]

Subagents CAN spawn subagents by default, up to 3 layers below the main conversation. `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` changes the limit (`"1"` turns nesting off). Omit `Agent` from `tools` to stop one subagent from spawning.

---------------------------------------------------------------------
## 6. SCHEDULING AND UNATTENDED RUNS

### 6.1 Options compared [DOC scheduled-tasks.md "Compare scheduling options"; routines.md]

| Option | Where it runs | Needs machine on | Needs open session | Survives restart | Local files | Minimum interval |
| :- | :- | :- | :- | :- | :- | :- |
| `/loop` and CronCreate (session-scoped) | your machine, inside a session | yes | yes | Restored on `--resume`, with exceptions | yes | 1 minute |
| Cloud scheduled task (`/schedule`, "routines"; research preview) | Anthropic cloud (fresh clone) or self-hosted environment | no | no | yes | no (fresh clone) | 1 hour |
| Desktop scheduled task | your machine (desktop app) | yes | no | yes | yes | 1 minute when Claude sets it; 1 hour in the forms |
| GitHub Actions `schedule` trigger | GitHub | no | no | yes | repo only | per Actions |

Quotes:
- scheduled-tasks.md: "Tasks are session-scoped. When you resume with `--resume` or `--continue`, Claude Code restores tasks that haven't expired..."
- routines.md: "Scheduled tasks execute on Anthropic-managed cloud infrastructure, or on your organization's self-hosted environment when routed there, so they keep working when your laptop is closed." Cloud task = "a saved Claude Code configuration: a prompt, one or more repositories, and a set of connectors."
- routines.md notes the cloud feature is in research preview and that on Team/Enterprise plans an Owner must enable "Remote sessions" scheduled tasks toggle.

### 6.2 Session-scoped tools [DOC scheduled-tasks.md]

- Tools: `CronCreate` (5-field cron, prompt, recurring or one-shot), `CronList`, `CronDelete` (8-char ID). Max 50 tasks per session.
- `/loop [interval] [prompt]`. Interval units `s`, `m`, `h`, `d`; examples: `/loop 5m check the deploy`, `/loop` (built-in maintenance prompt; or `.claude/loop.md` / `~/.claude/loop.md`, max 25,000 bytes).
- Recurring tasks expire 30 days after creation (7 days before v2.1.330).
- Tasks fire only while Claude Code runs and is idle; no catch-up for missed fires.
- `CLAUDE_CODE_DISABLE_CRON=1` disables the scheduler.
- Resume: `--resume`/`--continue` restore CronCreate tasks, except expired recurring tasks and one-shot tasks whose time passed.
- Jitter: recurring tasks start up to half the gap late (max 30 minutes), except `*/5 * * * *`.

### 6.3 Headless `claude -p` [DOC headless.md; cli-reference.md]

Flags (exact names from cli-reference.md "CLI flags" and headless.md):
- `-p`, `--print`: non-interactive, prints and exits.
- `--output-format text|json|stream-json` (print mode). `json` includes `result`, `session_id`, `total_cost_usd`, and `structured_output` when `--json-schema` is used.
- `--json-schema '<schema>'`: validated structured output (print mode).
- `--max-turns <n>`: no limit by default (print mode). Env `CLAUDE_CODE_MAX_TURNS` equivalent.
- `--max-budget-usd <amount>`: stops when client-side estimated spend reaches the cap (print mode).
- `--model <alias or full name>`
- `--append-system-prompt`, `--append-system-prompt-file`, `--system-prompt`, `--system-prompt-file`
- `--settings <file-or-json>`, `--setting-sources user,project,local` (comma list; all on by default in CLI)
- `--bare`: skip auto-discovery of hooks, skills, custom commands, subagents, MCP servers, auto memory, and CLAUDE.md. Env `CLAUDE_CODE_SIMPLE=1` is equivalent. Hooks still do NOT run when passed via `--settings` or via a plugin's hooks file loaded with a flag. Recommended for scripted and SDK calls [DOC headless.md, cli-reference.md]. Requires an API key (`ANTHROPIC_API_KEY`) because OAuth/subscription login is not used in bare mode [DOC headless.md].
- `--allowedTools` / `--allowed-tools` (permission rule syntax, e.g. `"Bash(git commit *)"`); `--disallowedTools` / `--disallowed-tools`
- `--permission-mode default|acceptEdits|plan|auto|dontAsk|bypassPermissions|manual` (`manual` = alias for `default`)
- `--permission-prompts none`: deny anything that would prompt instead of waiting (v2.1.259+)
- `--permission-prompt-tool mcp__<server>__<tool>`
- `--add-dir`, `--plugin-dir`, `--plugin-url`, `--mcp-config`, `--agents`
- `--continue` / `-c`, `--resume` / `-r` (session ID, name, or transcript path)
- `--no-session-persistence` (print mode only)
- `--debug`, `--debug-file <path>`
- `--worktree` / `-w`

Example [DOC headless.md]:
```bash
claude --bare -p "Summarize README.md" --allowedTools "Read"
```
Unattended example [DOC headless.md]:
```bash
claude -p "Update the dependency pins and run the tests" --permission-mode auto --permission-prompts none
```
Exit codes: 0 on success, non-zero on failure. SIGTERM exits with 143; SIGINT ends the turn cleanly [DOC headless.md].

Background work: `-p` waits for background commands, subagents, Monitor watches, and self-paced `/loop` wakeups, capped at 10 minutes idle by default (`CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS`) [DOC headless.md].

Plugin-visible checks in CI [DOC headless.md "Fail CI when a plugin or MCP server doesn't load"]: `system/init` lists `plugins` and `plugin_errors`.

Note [DOC headless.md]: `--continue` and `--resume` with the `-p` flag work with saved sessions. Plugin monitors do not start in `-p` mode [DOC plugins/components.md "Monitors"].

### 6.4 Surviving restarts and reboots (summary)

- Session-scoped `/loop`/CronCreate: no across app exit; restored only through `--resume`/`--continue`.
- Cloud scheduled task: independent of your machine (preview). Cannot read your local `~/.claude` or local memory; works from a fresh clone of listed repos.
- Desktop scheduled task: persists per the table, but needs the machine on [DOC scheduled-tasks.md]. Whether the desktop app must be running is NOT stated [UNSURE].
- OS scheduler (launchd, cron) calling `claude -p`: NOT described in Anthropic docs. Feasible in principle with `claude -p --bare ...` plus `--permission-prompts none`, but not documented [NOT FOUND].

### 6.5 Running `claude -p` from a hook

See 2.12. Not documented.

---------------------------------------------------------------------
## 7. TEST ISOLATION, VALIDATION, DEBUGGING

- `CLAUDE_CONFIG_DIR`: "Override the configuration directory (default: `~/.claude`). All settings, session history, and plugins are stored under this path." Set in shell, user settings, or managed settings; IGNORED in project and local settings [DOC env-vars.md; settings-reference.md]. Example from docs: `alias claude-work='CLAUDE_CONFIG_DIR=~/.claude-work claude'`.
  - Caveat: credentials location may follow authentication docs [DOC env-vars.md cites authentication.md]. Not verified here.
- `CLAUDE_CODE_PLUGIN_CACHE_DIR`: overrides the plugins ROOT (default `~/.claude/plugins`); marketplaces and cache live beneath it [DOC env-vars.md].
- `CLAUDE_CODE_PLUGIN_DIRS`: colon-separated (`;` on Windows) absolute plugin paths loaded like `--plugin-dir` [DOC env-vars.md].
- `CLAUDE_CODE_PLUGIN_PREFER_HTTPS=1`: clone GitHub shorthand over HTTPS [DOC env-vars.md].
- `CLAUDE_CODE_DISABLE_CRON=1`, `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`.
- Validation: `claude plugin validate <path> [--strict] [--json]`; with a `marketplace.json` path it validates the marketplace. Exit 0 = passed; 1 = failed (or warnings under --strict); 2 = unexpected error [DOC plugins/cli-reference.md].
- Validate skills dirs: `claude plugin validate ~/.claude/skills` (v2.1.233+) [DOC skills.md].
- Load test: `claude --plugin-dir ./kit`, then `/reload-plugins`.
- Debug hooks: `claude --debug`; `/hooks`; `hook failed` in the log.
- Plugin load state: `/plugin` (Installed, Errors tabs), `claude plugin list` (`Status:` lines), `claude plugin details <name>` (token cost).
- Settings sources in effect: `/status` ("Setting sources" line) [DOC plugins/loading.md].
- What CLAUDE.md files loaded: `/context all` (Memory files section) and `/memory` [DOC memory.md].
- Instruction-file audit: `/doctor prompt-audit` [DOC memory.md].
- Debug logs: `~/.claude/debug/` when `--debug` is set [DOC loading.md "Name conflicts"].

Commands NOT RUN here: `claude plugin validate`, `claude plugin marketplace add`, `claude plugin install`, `claude --plugin-dir`. Listed from docs only.

---------------------------------------------------------------------
## 8. ENTERPRISE / MANAGED SETTINGS

### 8.1 File locations [DOC managed-settings.md]

- macOS: `/Library/Application Support/ClaudeCode/managed-settings.json` (drop-ins: `managed-settings.d/*.json` in the same directory)
- Linux and WSL: `/etc/claude-code/managed-settings.json` (drop-ins: `/etc/claude-code/managed-settings.d/`)
- Windows: `C:\Program Files\ClaudeCode\managed-settings.json` (legacy `C:\ProgramData\ClaudeCode\...` is NOT read)
- MDM: macOS configuration profile domain `com.anthropic.claudecode`; Windows HKLM `SOFTWARE\Policies\ClaudeCode`, value `Settings` (REG_SZ/REG_EXPAND_SZ JSON); HKCU is user-writable and is a fallback only.
- Managed CLAUDE.md: `/Library/Application Support/ClaudeCode/CLAUDE.md`, `/etc/claude-code/CLAUDE.md`, `C:\Program Files\ClaudeCode\CLAUDE.md`, or `claudeMd` key in managed settings.
- Precedence among admin sources: server-managed > MDM/OS policy > managed files; the first source with a policy key supplies the policy unless `managedSourcesBehavior` is `merge`.

### 8.2 Settings that can block or shape this kit [DOC settings-reference.md index table; hooks.md; plugins/marketplace-reference.md]

- `allowManagedHooksOnly`: "Run only the hooks your organization deploys" (managed).
- `disableAllHooks`: turns off hooks, custom status line, and custom `@` suggestion command. Managed hooks unaffected by lower-level settings [DOC hooks.md].
- `allowManagedPermissionRulesOnly`: "Make managed settings the only settings source of permission rules" (managed).
- `allowManagedMcpServersOnly`: managed MCP allowlist only (managed).
- `strictKnownMarketplaces`: allowlist of marketplace sources (array of source objects, e.g. `{ "source": "github", "repo": "your-org/*" }`, `{ "source": "hostPattern", "hostPattern": "^git\\.example\\.com$" }`). Without a `{"source":"skills-dir"}` entry, skills-directory plugins stop loading [DOC marketplace-reference.md; loading.md].
- `blockedMarketplaces`: blocklist (managed).
- `strictPluginOnlyCustomization`: `true` or array of `hooks`, `skills`, `agents`, `mcp` blocks those from user and project sources (managed). Skills-dir plugins are skipped when any listed kind is locked [DOC loading.md].
- `disableCommandPluginSources`: blocks plugins that install by running a marketplace command (managed).
- `syncClaudeAiPlugins`: stop loading claude.ai-synced plugins in terminal sessions (user, local, or managed).
- `disableSkillShellExecution`: turns off skill `` !`cmd` `` injection.
- `permissions.denyInsteadOfPrompting`: deny instead of prompting, for unattended runs.
- `claudeMdExcludes`: skips listed CLAUDE.md paths (not managed CLAUDE.md).
- `forceRemoteSettingsRefresh`, `sandbox` locks: read from every admin source [DOC managed-settings.md].

Schema-invalid entries: repaired per entry where possible, warnings otherwise. A malformed managed file or plist makes Claude Code refuse to start [DOC managed-settings.md].

### 8.3 Keys in managed-only scope vs settings files

Managed-only keys [DOC settings-reference.md index]: `strictKnownMarketplaces`, `blockedMarketplaces`, `allowManagedHooksOnly`, `allowManagedPermissionRulesOnly`, `allowManagedMcpServersOnly`, `strictPluginOnlyCustomization`, `disableCommandPluginSources`. Also `modelPricing`, `availableModelsMatch`, `deniedModels` are managed-only [DOC settings-reference.md].

---------------------------------------------------------------------
## 9. SETTINGS KEYS USED BY THIS KIT (exact names)

- `autoMemoryEnabled` (bool), `autoMemoryDirectory` (absolute or `~/` path)
- `enabledPlugins` (object: `"name@marketplace": true|false`)
- `extraKnownMarketplaces` (object: name -> `{ "source": {...} }`; source types listed in 1.8)
- `hooks` (object: event -> matcher array)
- `disableAllHooks` (bool)
- `claudeMdExcludes` (array)
- `skillListingBudgetFraction` (number, e.g. 0.02), `skillListingMaxDescChars` (number), `skillOverrides` (object)
- `disableSkillShellExecution` (bool)
- `pluginConfigs` (object; holds `userConfig` values; agents-md setting `"cc-plugin-agents-md@builtin": {"options": {"instructionFiles": "..."}}`)
- `permissions` (allow/deny rules; `denyInsteadOfPrompting`)
- `env` (object of env vars for the session)

---------------------------------------------------------------------
## 10. AGENTS.md [DOC memory.md "AGENTS.md"]

- YES, Claude Code reads AGENTS.md NATIVELY as of v2.1.277 (earlier builds: import needed). Quote: "Claude Code can read AGENTS.md as your project instructions, so a repository already set up for other coding agents works without adding a CLAUDE.md, an import, or a setting."
- Default rule ("claude-md-or-agents-md"): reads AGENTS.md only when no CLAUDE.md, .claude/CLAUDE.md, or CLAUDE.local.md exists in the working directory or above. `~/.claude/CLAUDE.md`, managed CLAUDE.md and `.claude/rules/` do NOT count and keep loading.
- Settings value `claude-md-and-agents-md` reads both (CLAUDE.md first per directory, then AGENTS.md). Set through `/config` ("Project instructions") or via `pluginConfigs["cc-plugin-agents-md@builtin"].options.instructionFiles`.
- Not read: `AGENTS.local.md`, `AGENTS.override.md`, anything under `.agents/`.
- Interop: put `@AGENTS.md` at the top of a CLAUDE.md (works everywhere). A symlink CLAUDE.md -> AGENTS.md works on macOS/Linux but breaks Windows checkouts.

---------------------------------------------------------------------
## 11. ITEMS NOT CONFIRMED (NOT FOUND or UNSURE)

NOT FOUND:
- Hard length limit on skill `name` and on `description` (only the 1,536-char listing cap and the 500-char `compatibility` cap were found).
- Execution order among matching hooks (only "run in parallel" is stated).
- Event-specific stdin schemas for: Notification, StopFailure, Interrupt, DirectoryAdded, WorktreeCreate, WorktreeRemove, Elicitation, ElicitationResult, TeammateIdle, ConfigChange, MessageDisplay, PreSkillShellCommand (partial notes only in 2.4).
- Any "auto dream", "dreaming", or `/dream` consolidation feature. Not in the docs map or the memory page.
- Guidance on running `claude -p` from inside a hook, and any recursion guard.
- An OS-scheduler (launchd/cron) recipe in Anthropic docs.
- A documented layout for the per-project memory folder inside a custom `autoMemoryDirectory`.

UNSURE:
- Whether marketplace-installed plugins load under `--bare` (docs say bare skips auto-discovery of hooks, skills, plugin-related config; they say hooks from flagged plugins don't run; installed-plugin behavior not stated).
- Whether a Desktop scheduled task needs the desktop app to be running (docs say "requires machine on" only).
- Whether `CLAUDE_CONFIG_DIR` changes the location of OAuth credentials (docs point to a separate authentication page not fetched).
- Whether a plugin skill's `paths` field is honored from plugin skills (not checked).
- Exact unit of the hook `timeout` field (docs give default 600 for command; unit not restated in the parts read; assumed seconds).

NOT FETCHED (linked from pages read): plugins/troubleshooting.md, plugins/org.md, plugins/host-marketplace.md, plugins/publish.md, settings.md (full), debug-your-config.md, authentication.md.

---------------------------------------------------------------------
## 12. DESIGN NOTES FOR THE KIT (derived from the facts above)

1. Plugin-level instructions are skills only. A plugin's root CLAUDE.md is not loaded. The brain index has to arrive through a SessionStart hook (`hookSpecificOutput.additionalContext`, cap 10,000 chars per field) or through `~/.claude/CLAUDE.md` with an `@import`. SessionStart also fires on `resume`, `clear`, `compact`, and `fork`, so the index injection should accept those sources.
2. Auto memory is per git repo, not global. A cross-project brain must live in kit-owned files. `autoMemoryDirectory` takes one absolute path per settings scope; how it is laid out per project is not documented.
3. Do not ship the same hooks both in plugin `hooks/hooks.json` and in `~/.claude/settings.json`: both copies run. Identical handlers repeated across settings files run once, but a plugin copy is never deduplicated.
4. Scheduled consolidation: `/loop` and CronCreate end with the session. Cloud routines run on a fresh clone and cannot see the user's local `~/.claude`. For a local brain job, Desktop scheduled tasks are the documented option that survives restarts (machine must be on).
5. For unattended `claude -p` jobs use `--bare` (skips hooks, CLAUDE.md, auto memory) only when the job reads its own files; add `--permission-prompts none` and an explicit `--allowedTools` list.
6. Enterprise: `strictKnownMarketplaces`, `allowManagedHooksOnly`, `strictPluginOnlyCustomization` (hooks, skills), and `disableCommandPluginSources` can each block parts of the kit. Keep the kit installable as a plugin from a marketplace, and keep `~/.claude/skills` as an alternative only where managed settings permit it.
7. Name the plugin without the tokens `claude`, `anthropic`, or `official-claude`. Use a kebab-case name and a marketplace name that does not impersonate an official marketplace.
8. To pin a release, set `version` in plugin.json. Without it, every commit to the repo becomes a new version for github/url sources.
9. Use `${CLAUDE_PLUGIN_DATA}` for state that must survive updates (for example an index or a cache). Do not write into `${CLAUDE_PLUGIN_ROOT}`.
10. `CLAUDE_CODE_DISABLE_AUTO_MEMORY` and `autoMemoryEnabled` are the documented switches. Keep them out of the kit's own design if the kit owns memory.
