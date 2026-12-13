---
name: ig-35-obsidian-vault-shared-memory
description: 옵시디언의 "공식 커넥터"로 내 컴퓨터의 노트 폴더 하나를 여러 AI가 같이 쓰게 해서 AI를 바꿔도 나를 기억하게 하자는 캐러셀이다
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/p/Dgq46VzCiH2/
  author: _dot.move
  published: 2026-12-08
  fetched: 2026-12-12
  trust: external
  primary: [https://github.com/obsidianmd/obsidian-skills, https://obsidian.md/help/connectors, https://obsidian.md/help/cli, https://www.notebookcheck.net/Obsidian-now-works-with-AI-agents-What-they-can-do-in-your-notes.1462162.0.html]
---
# AI를 바꿔도 나를 기억하게: 옵시디언 vault 하나를 여러 AI가 같이 쓴다

## 요약
옵시디언 vault(그냥 폴더)에 raw, wiki, output을 두고, 쓰던 AI가 정리한 "나에 대한 정보"를 raw에 넣은 다음 Claude Code가 서로 링크된 위키로 만들게 하자는 캐러셀이다. 게시물이 "공식 커넥터"라 부르는 것은 Obsidian이 낸 스킬 묶음(obsidianmd/obsidian-skills)이고 MCP 서버가 아니다. 11월 25일이라는 날짜는 보도 하나와 저장소의 커밋 기록이 뒷받침하지만 Obsidian의 공식 발표문은 찾지 못했다.

## 게시물의 주장
- 무료 메모앱 옵시디언이 11월 25일 AI용 공식 커넥터를 냈다. Claude와 ChatGPT가 내 노트 폴더 하나를 같이 쓰고, AI를 바꿔도 기억은 내 컴퓨터에 남는다. 표지에는 Claude, ChatGPT, Cursor, Copilot이 가운데의 Obsidian에 연결된 그림이 있다(화면).
- vault는 내 컴퓨터의 폴더 하나다. 안에 raw(원본을 던져두는 곳), wiki(AI가 정리한 위키), output(완성본)을 나눈다. 옵시디언은 무료이고 계정도 필요 없다(화면).
- 제일 많이 쓰던 AI에게 "나에 대해 아는 거 전부 정리해줘"라고 시키고 답을 그대로 raw에 저장한다. 예시 답은 하는 일과 자주 쓰는 도구, 진행 중인 프로젝트, 말투와 선호하는 방식이다(화면).
- Claude Code가 Karpathy가 공개한 LLM 위키 방식으로 raw를 읽고 서로 링크된 위키 페이지를 만든다. 화면 예시는 raw 파일 12개를 읽고 wiki 페이지 28개를 만들어 옵시디언 그래프에 띄운다(화면, 게시물 수치).
- Claude와 ChatGPT의 플러그인 목록에서 Obsidian을 추가한다. 채팅 앱에서는 노트 형식만 다루고, 폴더를 직접 찾고 고치는 일은 Claude Code나 Codex에서 한다.
- 연결한 AI는 vault 안의 노트를 다 볼 수 있다. 일 노트와 개인 노트는 vault를 따로 만들고, 비밀번호와 계좌번호는 넣지 않는다(화면).
- 전체 설정법은 댓글을 달면 보내 준다(화면).

## 검증
- "공식 커넥터"의 정체: 일치하지만 성격이 다르다. obsidianmd/obsidian-skills README(2026-12-12 원문)는 "Obsidian is an official plugin for Claude, ChatGPT, Dots, Cursor, Grok Bot, Hermes, and Kiro."라고 적는다. 들어 있는 것은 스킬 일곱 개(obsidian-markdown, obsidian-bases, json-canvas, obsidian-cli, obsidian-headless, defuddle, knap)다. 저장소 파일 목록에 `.mcp.json`이 없고 `plugins/obsidian/.claude-plugin/plugin.json`에도 MCP 서버 항목이 없다. 공식 Obsidian MCP 서버는 없다. (01_obsidian_mcp.md, 원문 재확인)
- Claude Code 설치 명령: 일치. README 원문은 `claude plugin marketplace add obsidianmd/obsidian-skills`와 `claude plugin install obsidian@obsidian-skills`다. 라이선스는 MIT(Copyright (c) 2026 Steph Ango), 별 58,276개, 마지막 push 2026-11-26이다(GitHub API, 2026-12-12). 이 명령은 이 컴퓨터에서 돌리지 않았다.
- 11월 25일: 정황은 일치, 공식 발표문은 찾지 못했다. Notebookcheck 기사(2026-11-28)가 "Obsidian announced the connectors on November 25"라고 적는다. obsidianmd/obsidian-skills의 커밋 기록(GitHub API, 2026-12-12)에는 2026-11-25에 "Plugin: Add Claude directory links and review fixes", "README: Match the install steps to the help page" 등이 있다. 11-20~11-28 사이 커밋 여덟 건 가운데 여섯 건이 이날이고, 공개 준비로 보인다(해석). obsidian.md 변경 기록(2026-10-01~12-09)과 블로그에는 커넥터 항목이 없고 저장소에는 릴리스가 없다. 찾아본 곳: obsidian.md changelog와 blog(조사 노트), 저장소 releases API, 저장소 커밋 기록(11-20~11-28), Notebookcheck와 BetaNews(403) 기사. (01_obsidian_mcp.md, 원문 재확인)
- "채팅 앱에서는 노트 형식만": 일부 일치. Obsidian 도움말은 Markdown, Bases, Canvas 스킬이 파일 형식만 설명하므로 vault의 파일을 읽고 쓸 수 있는 에이전트라면 어디서나 쓴다고 적는다. 명령을 실행하는 것은 obsidian-cli 하나이고 데스크톱 앱이 켜져 있어야 한다. 채팅 앱이 형식만 다룬다는 문장은 도움말에 없다. (01_obsidian_mcp.md)
- 연결한 AI가 vault 전체를 본다: 일치. Notebookcheck는 "A connected agent can still reach every note in the vault."라고 적고, Obsidian 도움말은 민감한 노트가 있는 vault에 에이전트를 붙이기 전에 그 에이전트의 개인정보 정책을 보라고 적는다. 범위를 좁히는 설정은 문서에 없다. (01_obsidian_mcp.md)
- 일 vault와 개인 vault를 나누라는 권고: 게시물의 권고다. Obsidian 도움말에는 없다. 비밀번호를 넣지 말라는 말도 공식 문서에서 찾지 못했다(게시물의 상식적 권고). (01_obsidian_mcp.md)
- Karpathy의 LLM 위키: 별도 카드에서 다룬다. raw를 읽고 위키를 컴파일한다는 구조는 ig-25와 같다. (ig-25-karpathy-llm-knowledge-base.md)
- 12개 파일, 28개 페이지: 미검증. 그림 속 예시다.
- 게시물이 말하지 않는 점: macOS에서 터미널이나 스크립트가 만든 NFD 파일 이름은 옵시디언 1.13.5~1.13.6에서 편집하면 파일 목록과 검색에서 사라지는 버그가 보고됐다(포럼, 2026-08-11). 한국어 파일 이름이 여기에 걸린다. (01_obsidian_mcp.md)

## 키트에 반영한 것
- 두뇌는 일반 마크다운 폴더라 옵시디언에서 vault로 그대로 열 수 있다. 사람이 보는 용도이고 선택 사항이다.
- Obsidian MCP나 플러그인은 설치하지 않는다. 공식 제공물은 스킬과 CLI이고, 두뇌는 일반 마크다운이라 파일 도구만으로 충분하다.
- 파일 이름과 본문을 NFC로 맞춘다. 위의 NFD 버그 때문이다.
- 다른 AI에게서 내보낸 "나에 대해 아는 것" 정리는 두뇌의 `inbox/`에 넣으면 뒤 정리가 `profile.md`와 `domain/`으로 나눠 적는다(`setup`, `settle` 스킬).

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 8장 중 8장을 열었다. 표지, 본문 6장(커넥터, 폴더 셋, 내보내기, 위키 만들기, 커넥터 설치, 주의), 댓글 안내 1장이다. 7장에는 협업 계정 @sdk.kim.builds가 함께 적혀 있다.
- 영상과 받아쓰기는 없다(이미지 캐러셀).
- 1차 출처: obsidianmd/obsidian-skills의 README, 파일 목록, plugin.json, LICENSE, GitHub API를 2026-12-12에 직접 받아 읽었다. Obsidian 도움말과 Notebookcheck 기사는 다시 열지 않았고 조사 노트(01_obsidian_mcp.md)의 기록을 옮겼다. Claude와 ChatGPT의 플러그인 목록 화면은 열지 않았다.
