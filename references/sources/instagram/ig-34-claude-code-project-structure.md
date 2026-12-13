---
name: ig-34-claude-code-project-structure
description: Claude Code 프로젝트의 파일과 폴더 10가지가 각각 무엇을 하고 언제 읽히는지 정리한 릴스다
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/reel/DgpclaBNd8U/
  author: duckstreak
  published: 2026-12-07
  fetched: 2026-12-12
  trust: external
  primary: [https://code.claude.com/docs/en/claude-directory.md, https://code.claude.com/docs/en/memory, https://code.claude.com/docs/en/skills, https://code.claude.com/docs/en/hooks, https://code.claude.com/docs/en/sub-agents]
---
# Claude Code 프로젝트 구조: 파일과 폴더 10가지

## 요약
Claude Code 프로젝트에 두는 파일과 폴더 10가지를 한 줄씩 설명하는 릴스다. 세션마다 읽히는 것과 쓸 때만 읽히는 것이 있어 규칙을 어디에 두느냐가 중요하다는 것이 요점이다. 조사 노트에 정리된 공식 문서의 내용과 대부분 맞고, 스킬이 쓸 때만 읽힌다는 캡션의 설명에는 보충이 필요하다.

## 게시물의 주장
- CLAUDE 파일은 세션마다 읽히고 안내로 읽힌다. CLAUDE local 파일은 자기만의 메모이고 git에 넣지 않는다.
- MCP 파일은 팀이 쓰는 MCP 서버를 적는다.
- settings 파일은 Claude가 실행해도 되는 것을 정하고 훅을 여기에 연결한다. settings local 파일은 자기만의 덮어쓰기이고 git에 넣지 않는다.
- rules 폴더는 주제 하나에 파일 하나를 두고 경로별로 적용할 수도 있다.
- commands 폴더는 스킬의 옛 형태이고 지금도 /name으로 실행된다.
- skills 폴더는 /name으로 부르거나 Claude가 골라 쓰고, 쓸 때만 읽힌다.
- agents 폴더는 자기 컨텍스트, 도구, 모델을 가진 서브에이전트를 둔다.
- hooks 폴더는 훅이 실행하는 스크립트를 두고, 훅은 명령을 막을 수 있다.
- 영상은 my-project 폴더의 구조를 그리고 항목마다 세 줄씩 설명을 붙인 그림 한 장을 8초 동안 보여 준다(화면).
- 화면에만 있는 설명이 있다. `.mcp.json`은 git으로 팀과 함께 쓰고 GitHub, Slack, DB를 예로 든다. rules는 CLAUDE.md처럼 안내로 읽힌다. commands의 review.md는 /review가 되고 이제는 스킬을 쓰는 편이 낫다. 스킬은 `SKILL.md`가 든 폴더다. 서브에이전트는 자기 프롬프트를 갖고 permission mode를 정할 수 있다. 훅은 도구 실행 앞이나 뒤에 돌고 settings.json에 연결한다(화면).
- 예시 파일로 rules에 code-style.md, testing.md, api-design.md, commands에 review.md, fix-issue.md, skills에 deploy/SKILL.md, agents에 reviewer.md, debugger.md, hooks에 block-rm.sh를 둔다(화면).
- 캡션은 스킬이 쓸 때만 읽힌다고 적고 화면은 지침이 쓸 때 읽힌다(Instructions load on use)고 적는다. 캡션은 서브에이전트가 자기 모델을 갖는다고 적는데 화면에는 모델 대신 permission mode가 나온다.

## 검증
- CLAUDE.md: 일치. 실행할 때 읽히고, 문서는 강제되는 설정이 아니라 컨텍스트라고 적는다. (01_claude_code_surface.md, 04_domain_knowledge_base.md)
- CLAUDE.local.md: 일치. 문서는 `.gitignore`에 넣으라고 적는다. (01_claude_code_surface.md)
- `.mcp.json`: MCP 서버를 적는 파일이라는 점은 일치. 문서는 프로젝트의 `.mcp.json`에 적힌 MCP 서버에 연결한다고 적는다. git으로 팀과 함께 쓴다는 설명은 미검증이다. (07_tools_verification.md, 08_security_governance.md)
- `.claude/settings.json`: 일치. 훅과 권한을 여기에 둔다. `.claude/settings.local.json`은 설정 파일의 local 자리이고, 플러그인 설치 범위의 설명에서는 이 저장소에만 적용되는 범위로 나온다. git에 넣지 않는다는 설명은 미검증이다. (07_tools_verification.md, 01_claude_code_surface.md)
- `.claude/rules/`: 일치. `paths`가 없는 규칙은 실행할 때 CLAUDE.md와 같은 우선순위로 읽히고, `paths`로 경로를 정하면 맞는 파일을 다룰 때만 읽힌다. 문서는 rules와 CLAUDE.md를 강제되지 않는 안내라고 적어 화면의 설명과 맞는다. 주제 하나에 파일 하나라는 권고는 미검증이다. (01_claude_code_surface.md, 07_tools_verification.md)
- `.claude/commands/`: 일치. 지금도 동작하고, 같은 이름의 스킬이 있으면 스킬이 우선한다. (01_claude_code_surface.md)
- 스킬은 쓸 때만 읽힌다는 캡션의 설명: 일부 다름. 본문은 부를 때 읽히지만 이름과 설명의 목록은 세션 시작부터 컨텍스트에 실린다. 목록의 예산은 컨텍스트 창의 1%다(원문 수치). 화면의 표현은 이 내용과 어긋나지 않는다. (01_claude_code_surface.md)
- `.claude/agents/`: 일치. frontmatter에 `tools`, `model`, `permissionMode` 항목이 있다. (01_claude_code_surface.md)
- hooks 폴더: 대체로 일치. 조사 노트가 문서를 따라 적은 설정 예시는 `.claude/hooks/block-rm.sh` 같은 스크립트를 settings에서 경로로 부르고, 화면의 예시 파일 이름도 같다. PreToolUse 훅이 종료 코드 2로 끝나면 그 호출이 막힌다. `.claude/hooks/`가 따로 정해진 폴더인지는 조사 노트에 없다. (01_claude_code_surface.md)

## 키트에 반영한 것
- 가이드 17장의 표에 반영했다. Claude Code 설정에서 무엇이 어디에 있고 키트가 어디를 쓰는지 정리한 표다.

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 1장 중 1장을 열었다. 10가지 가운데 CLAUDE.md, settings.json, skills/ 세 가지의 설명만 보인다.
- 영상 장면 모음 1장(3초 간격) 중 1장을 열었다. 8초 영상이라 장면은 세 개이고 모두 같은 그림이다. 장면 사이의 화면은 보지 못했다. 글자는 원본 영상에서 장면을 따로 뽑아 확인했다.
- 받아쓰기를 읽었다. 뜻이 이어지지 않는 영어 몇 단어뿐이라 쓸 내용이 없다. 음성은 기계 받아쓰기로만 확인했다.
- 1차 출처 원문은 이 카드를 쓰면서 다시 열지 않았다. 검증 항목은 조사 노트에 정리된 공식 문서 내용을 캡션, 화면과 견준 것이고, 조사 노트는 이 게시물을 따로 다루지 않았다.
