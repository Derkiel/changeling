# Claude Projects와 changeling이 겹치는 곳 (2026-12-13)

- 사용자가 물었다: Claude Projects가 나온 지금 changeling의 목적이나 동작에서 달라져야 할 것이 있는가. 그 밖에 더 개선할 아이디어를 찾아 목록을 만들라고 했고, 그 가운데 1순위(역할 나누기, 스레드에서 두뇌에 닿는 길, 훅 없는 곳의 교정)부터 하자고 했다.
- 결론: 목적은 그대로다. Projects의 메모리는 프로젝트 하나에 묶이고 상태(미확인·확정), 근거, 옛 값, 시험이 없다. 다만 Projects의 클라우드·폴더 접근 스레드에서는 키트의 훅이 돌지 않아 두뇌도 교정의 학습도 닿지 않았다. 그래서 두뇌와 프로젝트 메모리·지침의 역할을 나누고(GUIDE 18.2절), 훅 없이 교정을 남기는 명령(`changeling correction`, 18.4절)을 넣었다.

## 1. 근거 (열어 본 것)

- Claude Code 문서 memory(https://code.claude.com/docs/en/memory.md): 자동 메모리는 로컬 세션에서 기본으로 켜져 있고 `user`·`feedback`·`project`·`reference` 네 종류를 적는다. `MEMORY.md`의 처음 200줄 또는 25KB가 세션마다 실린다. `autoMemoryDirectory`로 자리를 바꿀 수 있다. 자동 메모리는 컴퓨터마다 따로이고 클라우드 환경과 나누지 않는다. `/doctor prompt-audit`(v2.1.283)가 지침·규칙·스킬의 낡은 내용과 모순을 찾는다. AGENTS.md를 직접 읽는다(v2.1.277).
- Claude Code 문서 routines(https://code.claude.com/docs/en/routines.md): 클라우드 예약 작업(예전 이름 routines)은 프롬프트, 저장소, 커넥터를 묶어 일정·API·GitHub 이벤트로 돈다. 최소 간격 1시간, 예약 실행은 계정당 시간에 100회, 실행은 구독 사용량을 쓴다. 팀원과 나누지 않는다.
- Claude Code 문서 desktop-scheduled-tasks(https://code.claude.com/docs/en/desktop-scheduled-tasks.md): 데스크톱 예약 작업은 이 컴퓨터의 파일에 닿지만 앱이 켜져 있고 컴퓨터가 깨어 있을 때만 돈다. 놓친 실행은 지난 7일 가운데 가장 최근 한 번만 따라잡는다.
- Claude Code 문서 hooks(https://code.claude.com/docs/en/hooks.md): SubagentStart 훅이 있고 SessionStart처럼 `additionalContext`를 실을 수 있다. 명령 훅에 `async`가 있다. `CLAUDE_PLUGIN_DATA`는 플러그인이 갱신돼도 남는 자리다.
- Claude Code 문서 sub-agents(https://code.claude.com/docs/en/sub-agents): 서브에이전트의 `memory`(user·project·local)와 `skills` 미리 싣기.
- VentureBeat 출시 기사(https://venturebeat.com/orchestration/anthropic-launches-claude-code-projects-an-always-on-conversation-that-remembers-and-delegates-your-long-running-dev-work): 코디네이터가 요청을 스레드로 나누고, 스레드는 각자 클라우드 세션이며, 모든 스레드가 프로젝트 메모리를 읽고 쓴다.
- 한 달 사용기(https://www.viableedge.com/blog/claude-code-projects): 프로젝트 지침은 16,000자까지 모든 새 스레드와 코디네이터에 실린다. "규칙은 지침에, 배운 사실은 메모리에". Remote Control 스레드는 지침만 받고 메모리 파일 없이 시작한다. 새 스레드는 하루 200개까지. 프로젝트는 한 사람의 것이고 나누지 못한다. 공식 문서와 대조하지 못한 2차 글이다.
- Every Compound Engineering 플러그인 README(https://raw.githubusercontent.com/EveryInc/compound-engineering-plugin/HEAD/README.md)와 Will Larson의 글(https://lethain.com/everyinc-compound-engineering/): 일이 끝날 때 배운 것을 저장소의 `docs/solutions/`에 적고 다음 계획이 읽는다. 저장소의 교훈을 팀이 함께 받는 방식이다.
- Claude 고객센터(https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan): `claude -p`와 Agent SDK는 요금제로 로그인했으면 구독 한도에서 빠진다. 바꾸려던 변경은 2026-06-15에 보류됐다.

## 2. 직접 확인한 것

- 이 조사를 한 Projects 스레드는 클라우드 컨테이너에서 돌며 맥의 키트 폴더를 기기 도구로 읽었다. 세션 시작 글에 키트의 글이 한 줄도 없었다. 폴더 접근 스레드에서는 사용자 컴퓨터의 플러그인 훅이 돌지 않는다.
- `changeling correction`의 동작은 단위 테스트 5개(`CorrectionTest`)로 확인했다: 발췌본·신호·정리 대기가 생기고, 다음 정리의 할 일로 잡히고, 그 사용자 말이 뒤 세션의 확정 근거로 받아들여지고, 뒤 세션은 이 명령을 쓰지 못하고, 비밀값과 이메일이 가려진다. 빈 `transcript_path`가 지금 폴더로 읽혀 `queue digest <ID>`가 발췌본을 덮어쓰려던 길도 막았다(`transcript_of`).

## 3. 확인하지 못한 것

- 실제 Projects 스레드가 프로젝트 지침대로 `changeling correction`을 쓰는지, 폴더 접근의 VM에서 이 명령이 쓰는 파일(덧붙이기만 한다)이 문제없이 남는지.
- Remote Control 스레드에서 키트의 훅이 도는지.
- 우선순위 목록의 나머지(P1, P2)는 아직 손대지 않았다. 목록은 Claude Docs 문서 "changeling 재점검: Claude Projects 시대에 바꿀 것과 개선 아이디어"에 있다.

## 덧붙임: 저장소별 교훈을 넣을 곳 (2026-12-13)

- Claude Code memory 문서(https://code.claude.com/docs/en/memory, 직접 확인): `.claude/rules/`의 파일은 머리의 `paths:`로 그 경로의 파일을 다룰 때만 실린다. 저장소에 `CLAUDE.md`가 없으면 `AGENTS.md`를 대신 읽고(v2.1.277 이상), `CLAUDE.md`가 있으면 `CLAUDE.md`만 읽는다. `.claude/rules/`는 어느 쪽이든 함께 실린다. 그래서 키트는 저장소별 교훈을 `.claude/rules/<주제>.md` → `CLAUDE.md`(또는 `AGENTS.md`) 순으로 제안한다(GUIDE 10장).

## 덧붙임: 데스크톱 예약 작업 (2026-12-13)

- Claude Code desktop-scheduled-tasks 문서(https://code.claude.com/docs/en/desktop-scheduled-tasks, 직접 확인): 로컬 작업은 앱이 열려 있고 컴퓨터가 깨어 있을 때만 돈다. 놓친 차례는 지난 7일 가운데 가장 최근 것 한 번만 따라잡는다. Custom 일정은 이 컴퓨터 시각의 cron이고 요일은 숫자(일요일 0)이며, 양식은 한 시간보다 잦은 일정을 받지 않는다. 작업 파일 `~/.claude/scheduled-tasks/<이름>/SKILL.md`(또는 `CLAUDE_CONFIG_DIR` 아래)에는 `name`, `description`과 지시문만 있고 일정·폴더·켜짐은 파일에 없다. 그래서 키트는 파일을 만들지 않고 앱에 넣을 값을 낸다(GUIDE 11.1절).
