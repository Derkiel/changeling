---
name: ig-15-five-plugins-setup
description: Claude Code를 처음 쓰는 사람에게 무료 플러그인 다섯 개(Claude Mem, Find Skills, AnyDoc, Claude Code Setup, Agent Skills)를 권하고 설치 명령을 적어 준 릴스
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/reel/DgcZZ0Lxns-/
  author: kimmarmot_official
  published: 2026-12-02
  fetched: 2026-12-12
  trust: external
  primary: [https://github.com/thedotmack/claude-mem, https://github.com/vercel-labs/skills, https://github.com/firecrawl/anydoc, https://github.com/anthropics/claude-plugins-official, https://github.com/addyosmani/agent-skills]
---
# 무료 플러그인 다섯 개와 설치 명령

## 요약
Claude Code를 처음 쓰는 사람에게 다섯 가지를 권하고, 그중 네 개에는 설치 명령을 적어 준 릴스다. Find Skills는 플러그인이 아니라 스킬이니 설치하기 전에 확인하라는 주의를 캡션에 달았다. 조사 결과 명령이 적힌 네 개 가운데 세 개는 1차 출처와 맞고(Find Skills는 화면처럼 하이픈 두 개로 쓴 형태), Agent Skills의 명령은 대조 기록이 없다.

## 게시물의 주장
- 다섯 개 모두 무료다.
- Claude Mem: 세션이 바뀌어도 프로젝트와 파일을 기억해 다시 설명할 필요가 없다. 명령은 `/plugin marketplace add thedotmack/claude-mem`과 `/plugin install claude-mem`이다.
- `/plugin install claude-mem`을 입력하는 모습과, 새 세션에서 이어서 하자고 하면 지난번에 메뉴 페이지까지 끝냈고 다음은 결제 페이지라고 답하는 예시를 보인다 (화면).
- Find Skills: 무엇을 만드는지 말하면 맞는 스킬을 찾아 설치까지 한다. 명령은 `! npx skills add vercel-labs/skills —skill find-skills`로 적혀 있고, skill 앞의 기호는 하이픈 두 개가 아니라 긴 줄표 한 글자다.
- 입력하는 명령은 하이픈 두 개를 쓴 `! npx skills add vercel-labs/skills --skill find-skills`다. React 앱에 도움이 될 스킬을 찾아 달라고 하면 `Skill(find-skills)`와 `Bash(npx skills find react)`가 돌고, vercel-labs/agent-skills@vercel-react-best-practices, vercel-labs/agent-skills@vercel-composition-patterns와 12개가 더 있다는 줄이 나온다 (화면).
- AnyDoc: PowerPoint, Excel, Word 파일을 Claude가 바로 읽는 파일로 바꾸고 토큰을 훨씬 적게 쓴다. 명령은 적혀 있지 않다.
- Q4_Plan.pptx, Budget.xlsx, Proposal.docx가 같은 이름의 .md 파일로 바뀌고 `context used: 3%`가 뜨는 그림을 보인다. 명령은 여기에도 없다 (화면, 게시물 수치).
- Claude Code Setup: Anthropic 공식 플러그인으로, 프로젝트를 훑어보고 맞는 스킬, 훅, 에이전트를 골라 추천한다. 명령은 `/plugin install claude-code-setup@claude-plugins-official`이다.
- 입력하는 명령은 `/plugin install claude-code-setup`이고, Anthropic의 claude-plugins-official에서 설치됐다는 응답이 뜬다. 이어 `/claude-code-setup:claude-automation-recommender`를 돌리면 package.json을 읽고 src의 .tsx 파일을 검색한 뒤 분야별로 자동화 1~2개를 추천하며, 첫 두 줄은 MCP Servers의 context7과 Skills의 frontend-design이다. 그 아래는 잘려서 보이지 않는다 (화면).
- Agent Skills: 기획부터 배포까지 단계별로 일하게 한다. 명령은 `/plugin marketplace add addyosmani/agent-skills`와 `/plugin install agent-skills@addy-agent-skills`다.
- `/plugin install agent-skills@addy-agent-skills`를 입력하고, 슬래시 명령 /spec, /plan, /build, /test, /review, /ship을 보인다. `/build 예약 앱 만들어줘`를 입력하면 여섯 단계가 할 일 목록으로 잡힌다 (화면).
- 캡션과 화면·음성의 차이: Find Skills 명령의 skill 앞 기호가 캡션은 긴 줄표, 화면은 하이픈 두 개다. Claude Code Setup 명령에 캡션은 `@claude-plugins-official`을 붙이고 화면은 붙이지 않는다. 캡션에 있는 `/plugin marketplace add` 두 줄을 화면에서는 입력하지 않고 `/plugin install`만 입력한다. 표지와 음성은 다섯 개를 모두 플러그인이라고 부르고, 캡션은 find-skills가 스킬이라고 적는다.

## 검증
- claude-mem 설치 명령: 일치. README가 먼저 권하는 방법은 `npx claude-mem install`이다. 화면의 새 세션 예시 문구는 미검증이다 (07_tools_verification.md).
- find-skills 설치 명령: 일치. 하이픈 두 개로 쓴 `npx skills add vercel-labs/skills --skill find-skills`가 유효하고, 화면에서 입력하는 명령이 이 형태다. 조사에서는 `--skill find-skills` 자리에 `--list`를 넣어 설치 없이 목록만 확인했다. 이 명령은 현재 프로젝트에 설치한다. 캡션에 적힌 긴 줄표 형태는 대조 기록이 없다 (06_skills_ecosystem_routing.md).
- Find Skills가 설치까지 한다: 일치. 다만 이 스킬은 설치 수, 출처, 별만 확인하고 후보의 내용은 읽지 않으며, `-g -y`를 붙여 확인 없이 전역 설치하라고 지시한다 (06_skills_ecosystem_routing.md).
- `npx skills find react`의 예시(화면): 일치(명령과 결과 표기). find-skills는 `npx skills find [query]`를 돌리라고 지시하고, 조사에서 돌린 같은 명령도 결과를 `owner/repo@skill` 꼴로 보였다. 나온 스킬 이름 둘과 12개가 더 있다는 결과는 미검증이다 (조사 노트의 실측, 06_skills_ecosystem_routing.md).
- Claude Code Setup 설치 명령: 일치. 문서에 나온 문법이고 공식 마켓플레이스에 그 항목이 있다. 조사에서 설치를 실행하지는 않았다. 플러그인은 읽기 전용 추천 도구로, 분야마다 자동화 한두 개를 권한다. 화면처럼 `@claude-plugins-official`을 뺀 명령은 대조 기록이 없다 (06_skills_ecosystem_routing.md, 07_tools_verification.md).
- `/claude-code-setup:claude-automation-recommender`(화면): 일치. 스킬 이름이 맞고, 문서는 플러그인 스킬을 `/plugin-name:skill-name`으로 부른다고 적는다. 분야별 1~2개라는 문구는 SKILL.md의 규칙과 같다. 추천 예시의 frontend-design은 이 플러그인의 추천 표에 있는 이름이고, context7은 기록이 없다 (06_skills_ecosystem_routing.md, 07_tools_verification.md).
- AnyDoc: 일치(저장소 설명 수준). Firecrawl이 관리하고 Word, PowerPoint, Excel, PDF 등을 Markdown으로 바꾼다. MIT이고 별은 23,952개다. 변환 품질은 조사에서 시험되지 않았고, 토큰을 훨씬 적게 쓴다는 말과 화면의 3%는 기록이 없어 미검증이다 (조사 노트의 실측, 07_tools_verification.md).
- Agent Skills: 저장소는 실재한다. addyosmani/agent-skills, MIT, 별 124,280개이고 스킬 26개와 슬래시 명령 10개를 담고 있다. 화면의 여섯 명령 /spec, /plan, /build, /test, /review, /ship은 README에 있는 이름이다. 게시물의 설치 명령 두 줄은 미검증이다 (조사 노트의 실측, 06_skills_ecosystem_routing.md, 05_work_process_harness.md).
- 다섯 개 모두 무료: 일부 일치. claude-mem은 Apache-2.0이지만 설치 중에 로그인을 요청하고, 호스팅 관찰 에이전트를 고르면 결제 수단을 묻는 30일 체험이 시작된다. 나머지 넷의 비용 조건은 조사 노트에 기록이 없다 (07_tools_verification.md).

## 키트에 반영한 것
- 설치 명령을 확인했다. 명령별 결과는 검증 항목에 있다.
- 서드파티 스킬은 내용을 검증한 뒤 사용자가 승인할 때만 설치한다.
- claude-mem은 묶어 넣지 않았다.

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 1장 중 1장을 열었다. 영상 첫 장면과 같은 화면으로, 터미널에 claude-mem, find-skills, anydoc, claude-code-setup, agent-skills가 설치된 목록이 보인다.
- 영상 장면 모음 2장(3초 간격, 모두 13장면) 중 2장을 열었다. 그 사이는 video.mp4에서 1.5초 어긋난 13장면을 더 뽑아 보았고, 나머지 화면은 다 보지 못했다. 입력이 끝난 명령은 이 장면들에 잡히지 않아, 명령을 입력하는 구간을 0.25~0.3초 간격으로 더 뽑아 읽었다. 영상이 360×640이어서 흐리거나 잘린 줄은 읽지 못했다.
- 음성은 받아쓰기(transcript.txt)로만 확인했다. 기계 인식 결과라 요지만 썼다. 내용은 캡션의 설명과 같고 명령은 말하지 않는다.
- 1차 출처 원문은 이 카드를 쓰면서 다시 열지 않았다. 검증 항목은 조사 노트의 대조 기록을 옮긴 것이다.
