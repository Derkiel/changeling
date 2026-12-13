---
name: ig-33-agent-team-folder-layout
description: 폴더 하나에 planner, researcher, builder, reviewer, router와 훅, 스킬, 메모리를 두어 첫 에이전트 팀을 만든다는 릴스다
metadata:
  type: source
  status: summarized
  origin: https://www.instagram.com/reel/DgrtJ1OJ34-/
  author: codebyraydoan
  published: 2026-12-08
  fetched: 2026-12-12
  trust: external
  primary: [https://code.claude.com/docs/en/claude-directory.md, https://github.com/anthropics/single-agent-loop-kit/tree/release]
---
# 폴더 하나로 시작하는 에이전트 팀

## 요약
첫 에이전트 팀은 폴더 하나에서 시작한다며 그 안에 둘 것을 나열하는 릴스다. 역할 에이전트 다섯(planner, researcher, builder, reviewer, router)과 훅, 스킬, 메모리가 들어간다. 이 구성의 원 출처는 조사 노트가 찾지 못했고, 나열한 요소는 대부분 Claude Code 문서의 `.claude/` 폴더에 자리가 있다.

## 게시물의 주장
- 첫 에이전트 팀은 폴더 하나에서 시작한다.
- 팀은 planner(계획), researcher(사실 조사), builder(초안 작성), reviewer(약점 찾기), router(다음 할 일 고르기)다.
- 여기에 훅, 스킬, 메모리를 더한다.
- CLAUDE.md는 세션마다 따르는 규칙을 담고 settings는 Claude에게 허용할 일을 정한다(화면, 음성).
- 훅은 가드레일이다. 목표를 싣고, 행동마다 검사하고, 결과를 검토하고, 마무리한다(화면, 음성).
- 스킬은 다시 쓰는 능력, 플레이북은 되풀이하는 일의 단계, 메모리는 다음을 위해 배운 것을 남기는 곳이고, run.sh가 팀 전체를 시작한다(화면, 음성).
- 화면은 agent-team이라는 폴더의 구조를 그리고 줄마다 역할을 적는다. `.claude/` 안에 `CLAUDE.md`, `settings.json`, `hooks/`, `agents/`, `skills/`가 있고, 폴더 뿌리에 `README.md`, `playbooks/`, `memory/MEMORY.md`, `run.sh`가 있다(화면).
- `hooks/`에는 session-start.sh, pre-tool-use.sh, post-tool-use.sh, stop.sh가 있고 `agents/`에는 planner.md, researcher.md, builder.md, reviewer.md, router.md가 있다(화면).
- `skills/` 아래에는 research, writing, design이, `playbooks/` 아래에는 content, product, growth가 적혀 있다(화면).
- 캡션과 화면, 음성 사이에 어긋나는 내용은 없다. CLAUDE.md, settings.json, 플레이북, run.sh는 캡션에 없고 화면과 음성에만 나온다.

## 검증
- 구성의 출처: 찾지 못했다. 12월 13일에 화면의 파일 이름들로 GitHub 코드 검색을 세 번, 웹 검색을 세 번 더 했지만 같은 구성의 저장소나 글은 없었다. 글쓴이가 직접 그린 구성으로 본다(추정). (07_tools_verification.md, 2026-12-13-verify/02_unsourced_cards.md)
- 요소의 자리: 일치. 역할 에이전트, 훅, 스킬은 Claude Code 문서에 자리가 있다. `.claude/agents/`, `.claude/skills/`, `.claude/settings.json`(훅과 권한), `CLAUDE.md`와 `.claude/rules/`다. 프로젝트의 CLAUDE.md는 `./CLAUDE.md`나 `./.claude/CLAUDE.md`에 둘 수 있어 화면의 자리와 맞는다. (07_tools_verification.md, 01_claude_code_surface.md)
- 훅 스크립트 네 개: 이름은 일치. 훅 이벤트 SessionStart, PreToolUse, PostToolUse, Stop과 이름이 맞는다. `.claude/hooks/`가 따로 정해진 폴더인지는 조사 노트에 없다. (01_claude_code_surface.md)
- 메모리의 자리: 다름. 화면은 `memory/MEMORY.md`를 폴더 뿌리에 둔다. 조사 노트가 적은 자리는 서브에이전트 메모리의 `.claude/agent-memory/<agent-name>/MEMORY.md`와 자동 메모리의 `~/.claude/projects/<project>/memory/`다. 화면의 자리에 둔 파일을 Claude Code가 저절로 읽는지는 노트에 없다. (07_tools_verification.md, 01_claude_code_surface.md)
- CLAUDE.md가 규칙을 담는다는 설명: 일부 다름. 문서는 CLAUDE.md와 rules가 Claude Code가 강제하지 않는 안내이고, 강제하려면 훅이나 권한을 쓰라고 적는다. (07_tools_verification.md)
- 플레이북과 run.sh: 미검증. 조사 노트에 없다.
- 역할 에이전트 다섯으로 시작하라는 조언: 반대 방향의 1차 출처가 있다. anthropics/single-agent-loop-kit은 라우터와 전문 서브에이전트로 된 구성을 스킬과 도구를 필요할 때 싣는 에이전트 루프 하나로 옮기고, 따로 컨텍스트를 가질 값을 하는 서브에이전트만 남기라고 권한다. (07_tools_verification.md)

## 키트에 반영한 것
- 플러그인의 구성이 같은 요소로 되어 있다. 훅, 에이전트, 스킬이 있고, 플레이북은 `process/`, 메모리는 두뇌다.

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 1장 중 1장을 열었다. 제목과 역할 이름 셋(planner, builder, reviewer)만 있는 표지이고 폴더 구조는 보이지 않는다.
- 영상 장면 모음 2장(3초 간격) 중 2장을 열었다. 장면 사이의 화면은 보지 못했다. 폴더 구조의 들여쓰기는 원본 영상에서 장면을 따로 뽑아 확인했다.
- 받아쓰기를 읽었다. 음성은 기계 받아쓰기로만 확인했고 뜻만 참고했다.
- 안내한 전자책은 열지 않았다.
- 1차 출처 원문은 열지 않았다. 검증 항목은 조사 노트의 기록과 화면의 폴더 구조를 견준 것이다.
