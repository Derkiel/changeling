# Obsidian MCP versus plain files for the company brain (as of 2026-12-12)

Decides: whether the brain should depend on an Obsidian MCP server. For the kit author. Leaves out: choosing a search engine for the brain.

Labels. "verified" = primary source opened on 2026-12-12 through WebFetch (tool extraction: the tool returns a summary with quotes; I did not re-check quotes against raw page text). "unconfirmed" = search summary, one weak source, or not found. Stars and versions are as shown on the page that day. No page contained instructions addressed to me.

## 0. The Instagram claim (2026-12-07): "official AI connector, 25 Nov"

| Claim | Verdict | Evidence |
|---|---|---|
| Obsidian released an official AI connector on 25 Nov 2026 | matches, with a different nature | Product is "Obsidian Connectors". It is a set of agent skills, not an MCP server. Date 25 Nov is from a secondary report only. |
| You add "Obsidian" from the plugin list in Claude and ChatGPT | matches | The help page lists "Claude, ChatGPT, Antigravity, Cursor, GitHub Copilot, Grok Bot, Hermes, Kiro, Muse, OpenCode". "The plugin works in ChatGPT, Codex, and Dots." Claude Code: `claude plugin marketplace add obsidianmd/obsidian-skills` then `claude plugin install obsidian@obsidian-skills` (repo README). |
| Chat apps "only handle note format"; file search/edit works in Claude Code or Codex | partly matches | Help page: the Markdown, Bases and Canvas skills "only describe file formats", so they work in any agent that can read and write files in the vault. Only `obsidian-cli` runs commands. The page does not say chat apps are limited to format. Unconfirmed. |
| A connected AI sees the whole vault; keep private notes in a separate vault | matches on the first half, unconfirmed on the second | Notebookcheck (2026-11-28): "A connected agent can still reach every note in the vault." Obsidian's help page: "Review your agent's privacy policy before you point it at a vault with sensitive notes." The help page does not advise a separate vault. |

Details asked for:
- Name: "Obsidian Connectors" (https://obsidian.md/help/connectors, read 2026-12-12). Title "Connectors - Obsidian Help".
- Release date: 25 Nov 2026 appears only in Notebookcheck ("Obsidian announced the connectors on November 25", article 2026-11-28, https://www.notebookcheck.net/Obsidian-now-works-with-AI-agents-What-they-can-do-in-your-notes.1462162.0.html) and in search summaries (BetaNews, which returned 403 to me). The obsidian.md changelog for Oct to Dec 2026 (entries 2026-10-01 to 2026-12-09) and the blog (2026 posts: 2026-05-12, 2026-05-13, 2026-10-01) show no connector entry. Official date: unconfirmed.
- MCP: "Not mentioned" on the help page. Connectors are not an MCP server, local or remote.
- App running: "The `obsidian-cli` skill needs the Obsidian desktop app running." The other skills do not.
- Tools: seven skills: obsidian-markdown, obsidian-bases, json-canvas, obsidian-cli, obsidian-headless, defuddle, knap (README of https://github.com/obsidianmd/obsidian-skills: MIT, 58.3k stars, 111 commits, no releases listed).
- Scope control: none documented. Whole vault only.
- Managed company machine: not addressed in the help page. Installing needs the Claude plugin marketplace, which an admin may block (unconfirmed for this plugin).
- Claude connector directory and OpenAI app directory pages: not opened. Unconfirmed.
- Noted: the repo exists under two owners, kepano/obsidian-skills and obsidianmd/obsidian-skills. I read only the obsidianmd one. Whether they are the same project: unconfirmed.

## 1. Options that exist

### Official
- Obsidian CLI, shipped in desktop v1.12.4, 2026-02-27 (https://obsidian.md/changelog/2026-02-27-desktop-v1.12.4/). Help page (https://obsidian.md/help/cli): "Obsidian CLI requires the Obsidian app to be running." and "Using the CLI requires the Obsidian 1.12 installer." plus "Upgrade to the latest Obsidian installer version (1.12.7+)." Enable under Settings, General, "Enable Command line interface". Commands quoted: search ("Search vault for text. Returns matching file paths."), backlinks ("List backlinks to a file (default: active file)."), tags ("List tags in the vault."), properties ("List properties in the vault."), eval ("Execute JavaScript and return result."). The page does not mention MCP. One search summary says the first command launches the app if it is closed: unconfirmed in the page text I read.
- Obsidian Headless: "Looking to sync without the desktop app? See Obsidian Headless." It syncs and publishes. It does not query the vault.
- Obsidian Connectors / obsidian-skills: see section 0.
- No official MCP server found on obsidian.md or in the obsidianmd repo.

### Community MCP servers

| Server | Connects by | App running? | Tools | License | Stars | Latest |
|---|---|---|---|---|---|---|
| cyanheads/obsidian-mcp-server | Obsidian "Local REST API" plugin, default `http://127.0.0.1:27123`. "When nothing answers, calls fail with `obsidian_unreachable`." | yes | 14: get_note, list_notes, list_tags, search_notes, write_note, append_to_note, patch_note, replace_in_note, manage_frontmatter, manage_tags, delete_note, open_in_ui, list_commands, execute_command; plus 3 resources | Apache-2.0 | 730 | version badge 3.9.0, no release date shown. Needs Bun or Node.js v24+. OS not listed. |
| MarkusPfundstein/mcp-obsidian | Local REST API plugin, `OBSIDIAN_API_KEY`, default port 27124, stdio via uvx/uv/Docker | yes | 7: list_files_in_vault, list_files_in_dir, get_file_contents, search, patch_content, append_content, delete_file | MIT | 4.6k | no date shown. Python 3.11+, `mcp` pinned `>=1.1.0,<2.0.0` |
| StevenStavrakis/obsidian-mcp | direct filesystem. Quote: "It works directly with Markdown files, so Obsidian does not need to be open." | no | 12: list_vaults, read_note, create_note, edit_note, delete_note, move_note, create_directory, search_vault, add_tags, remove_tags, rename_tag, manage_tags | MIT | 756 | no date shown. Node.js 22+ |

Sources: https://github.com/cyanheads/obsidian-mcp-server, https://github.com/MarkusPfundstein/mcp-obsidian, https://github.com/StevenStavrakis/obsidian-mcp (all read 2026-12-12). Release dates: unconfirmed for all three (Releases sections empty). None of the three exposes backlinks, Dataview or Bases in the tool lists I read. Both REST-API servers need a community plugin (Local REST API) installed in the vault.

## 2. What an MCP adds and costs, given Read/Grep/Edit already work

What it adds (read from the tool lists above, not measured):
- Tag and frontmatter edits without hand-editing YAML (cyanheads manage_frontmatter, manage_tags).
- Patch operations (patch_note, patch_content). The README text on heading or block targeting was not quoted: unconfirmed.
- Backlinks, properties, tag counts: only through the official CLI (`backlinks`, `properties`, `tags`), not through the three MCP servers.
- Obsidian search operators: only through the CLI `search`/`eval`. Unconfirmed for the REST servers.
- Templates, graph: not found in any tool list.

What it costs:
- Tool definitions: "Most MCP clients load all tool definitions upfront directly into context" and "Tool descriptions occupy more context window space, increasing response time and costs." (Anthropic, "Code execution with MCP", 2025-11-04, https://www.anthropic.com/engineering/code-execution-with-mcp). Same post: code execution "reduces the token usage from 150,000 tokens to 2,000 tokens" (their example, not an Obsidian server).
- Claude Code defers tool definitions by default now: "With tool search, the default: the wait happens inside the `ToolSearch` call." Tool search is off with `ENABLE_TOOL_SEARCH=false` and on older models (https://code.claude.com/docs/en/mcp, read 2026-12-12; the page was cut off before the threshold and output-limit sections, so the 10 percent threshold is unconfirmed here). A secondary report measured "27,184 tokens to 9,722" with five servers: unconfirmed, search summary only. A 14-tool server is small either way.
- App must run for 2 of 3 servers and for the CLI. Failure when closed: `obsidian_unreachable` (cyanheads).
- API key: Local REST API key sits in MCP config (`OBSIDIAN_API_KEY`).
- Enterprise policy: Claude Code docs: "`✘ Blocked by enterprise managed policy`: a server that one of your organization's policies refuses." A server blocked by allowlist or denylist is "hidden from both commands". So a blocked Obsidian MCP fails with little visible signal. Community Obsidian plugins (needed for the REST servers) can be blocked separately. Obsidian itself posted "The future of Obsidian plugins" (2026-05-12): content not read.
- Permission prompts: not measured.

## 3. Measurements and practitioner reports

- Checkly, Stefan Judis, 2026-07-30 (https://www.checklyhq.com/blog/mcp-vs-cli-token-efficiency/). Task run 3 times in 2 fresh Claude Code sessions with Playwright. "The MCP session ended at 48k to 50k tokens of context. The CLI session ended at 45k to 48k tokens." Quote: "There's no big difference in using CLIs or MCPs these days." This is a browser tool, not notes. Hint only. Model not stated.
- Same article on 2025 numbers: Playwright MCP "48 tool schemas at 5.9k tokens", GitHub MCP "17.8k tokens".
- Obsidian-specific: no benchmark found. A search summary mentions a "70x" chart (7 million tokens per lookup) with no method: do not use. A user report of moving from MCP to CLI says the MCP "was not broken": anecdote, unconfirmed.
- No measurement found of MCP versus Grep/Read on a markdown folder for accuracy.

## 4. Korean text

- Omnisearch: issue #257 (https://github.com/scambier/obsidian-omnisearch/issues/257, 2023-07-10, Chinese, not Korean): "the fuzzy search support for CJK characters are not so well", and it "finds far less matched results than the builtin global search feature, for the same query." Maintainer: "I _need_ tokens for the smart weighting." So Omnisearch is token-based and weaker on CJK. [>12 months]. Korean-specific behavior: unconfirmed.
- Obsidian built-in search tokenization for Korean: not found in primary sources. A search summary says built-in search is substring match: unconfirmed.
- NFD: Obsidian forum bug report, 2026-08-11, https://forum.obsidian.md/t/macos-notes-with-nfd-normalized-filenames-disappear-from-file-explorer-and-search-when-edited-regression-in-1-13-5-1-13-6-watcher-existence-check-compares-raw-nfd-event-name-against-nfc-normalized-listing/117189. Quote: editing a note with an NFD name "removes that note from the file explorer, search, and the vault index." "1.13.4 is not affected; 1.13.6 is affected." Staff reply: "will be fixed 1.13.7." Whether 1.13.7 shipped: unconfirmed (changelog shows 1.15 and 1.16 later, I did not read the fix notes). Another thread, "Incorrect handling not NFC-normalized file names", returned 404.
- Consequence for the kit (inference): a file created by Terminal or a Python script on macOS can carry NFD names. Obsidian assumes NFC.

## 5. Obsidian as human viewer on the same folder

- Properties rules (https://obsidian.md/help/properties): "Each value in a list appears on its own line, preceded by a hyphen (-) and a space." "Internal links in text properties must be surrounded with quotes." "When using Internal links in list properties, surround them with quotes." "Once a property type is assigned to a property name, all properties with that name across your vault will use the same type." Invalid-YAML behavior: not stated on the page.
- Links (https://obsidian.md/help/links): default is wikilinks. The page does not state how `[[name]]` resolves (file name, not frontmatter name) or what happens on renames outside Obsidian. Frontmatter `name:` is not a link target: unconfirmed in the docs I read, widely known behavior (links match file name or alias).
- External edits: forum threads (search summaries only, not opened): open note not refreshed when changed outside; "has been modified externally, merging changes automatically"; auto-merge complaints on non-Obsidian sync. Unconfirmed in detail.
- `.obsidian/` and git: nothing found.
- Recent Edits plugin text (summary only): some plugins rewrite notes, reorder frontmatter keys, normalize YAML. Unconfirmed.

## What this means for the kit

1. Keep plain files as the base. Every MCP server needs a plugin, a running app, or Node 22 or newer, and the kit must run where MCP and plugins are blocked. The folder works with no dependency.
2. The official Obsidian offering is skills plus a CLI, not MCP. The format skills help only if the agent writes Obsidian-specific syntax (Bases, canvas). The brain uses plain markdown, so they add little.
3. The one thing the folder lacks is a backlink/property/tag index. The kit's stdlib `changeling.py` can build it by scanning files, and it works with Obsidian closed. The Obsidian CLI gives it only with the app running.
4. Optional, off by default: document that a user may install `obsidian@obsidian-skills` or the CLI when their machine allows it. Do not make hooks depend on it.
5. Korean: do not rely on Obsidian or Omnisearch search for agent retrieval. Grep is exact substring. Normalize file names to NFC in `changeling.py` (create and lint) because of the NFD bug above.
6. Frontmatter: write lists as `- item` lines, quote any `[[link]]` inside properties, keep `name` equal to the file name stem so Obsidian resolves links.
7. Privacy: the brain should not sit in a vault with private notes. Obsidian says a connected agent reaches every note.

## Unverified

- Official release date of Obsidian Connectors (only a secondary report: 25 Nov 2026).
- Claude connector directory and OpenAI app directory entries: not opened.
- Whether the connectors work on managed machines.
- Release dates of the three MCP servers; OS support.
- MCP patch-by-heading/block details; search operators over REST servers.
- Korean tokenization of built-in search.
- Whether the NFD bug was fixed in 1.13.7.
- Claude Code tool search threshold and output-limit text (page truncated).
- External-edit and `.obsidian` git behavior.
- Any Obsidian-specific MCP versus file-tool benchmark: none found.

## Searched

Obsidian CLI release notes; obsidian-skills; cyanheads, MarkusPfundstein, StevenStavrakis servers; obsidian.md changelog and blog (Oct to Dec 2026); Connectors help page; Anthropic code-execution-with-MCP post; Claude Code MCP docs; Checkly MCP vs CLI; Omnisearch CJK issue; Obsidian forum NFD threads; Properties and Links help pages; forum external-edit threads. Not searched: Korean-language blogs on Obsidian search (one Korean query returned only English pages), Claude/OpenAI directories, kepano's personal repos other than the skills repo.
