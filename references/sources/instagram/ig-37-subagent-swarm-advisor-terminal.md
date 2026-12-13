---
name: ig-37-subagent-swarm-advisor-terminal
description: Sonnet 5.5가 주 세션을 맡고 Haiku 5.5 서브에이전트가 병렬로 찾고 Opus 5.5가 advisor로 조언하며 "JEV fork layer"가 갈림길을 정한다는 터미널 그림 릴스다
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/reel/DfPfyqZEx-L/
  author: husainrazaweb
  published: 2026-11-02
  fetched: 2026-12-12
  trust: external
  primary: [https://code.claude.com/docs/en/advisor, https://code.claude.com/docs/en/sub-agents, https://code.claude.com/docs/en/model-config, https://github.com/yarg119/trellis, https://typesafe.ai]
---
# Sonnet이 짓고 Haiku가 흩어지고 Opus가 조언한다: 서브에이전트 터미널 그림

## 요약
Claude Code 세션을 터미널 대시보드처럼 그린 36.7초짜리 애니메이션이다. Sonnet 5.5 주 세션, Opus 5.5 advisor, Haiku 5.5 서브에이전트, worktree에서 도는 audit은 모두 공식 문서에 있는 조합이다. "JEV fork layer"는 Claude Code 기능이 아니라 TypeSafe AI의 종량제 판단 모델 Jev를 부르는 개인 하네스 저장소(yarg119/trellis)의 패널과 거의 같은 그림이다.

## 게시물의 주장
- 제목은 CLAUDE CODE SUBAGENT TIP · SONNET 5.5 BUILDS · HAIKU 5.5 SWARMS이고 범례는 sonnet 5.5 · lead, haiku 5.5 · swarm, jev · forks, opus 5.5 · advisor다(화면).
- OPUS 5.5 advisor · on call: before a plan, same error x2, before done에 들어온다. 세션 전체와 모든 도구 호출과 결과를 읽고, 평소 턴에는 조용하며, 코드를 직접 쓰지 않고 Sonnet이 조언을 적용한다. 마지막 조언(last advice)이 "plan skips auth", "wrong fixture, not the code", "run migration, add 1 test" 등으로 바뀐다(화면).
- Sonnet 5.5 · main session: 고치고 테스트를 돌린다. effort high, `--model sonnet`(화면).
- JEV · fork layer: which file, which tool, retry or stop마다 확률(0.94 sharp, 0.50 split 등)을 띄운다. sharp면 코드로 실행하고 split이면 Sonnet에게 넘긴다(화면).
- delegate to subagents · haiku 5.5: search(maps the repo), grep(finds call sites), audit(runs in a worktree)이 병렬로 돌고, 끝나면 back to Sonnet 5.5 · lead(review + verify)로 돌아온다(화면).
- 아래 session log에 시각별로 sonnet, jev, opus, haiku의 행동이 찍히고, 맨 아래 명령은 `claude --model sonnet --advisor opus`다(화면).
- 화면의 숫자가 올라간다. advisor calls 1→9, tokens read 122k→1020k, forks 1,303→1,895(화면, 그림 속 수치).
- 캡션: Opus 5.5는 중요한 결정 전에 세션 전체를 검토하는 advisor, Sonnet 5.5는 주 코딩 세션, Haiku 5.5는 검색·참조 찾기·감사 같은 병렬 작업, JEV Fork Layer는 어떤 파일과 도구를 쓸지와 재시도·중단을 정하고, 마지막 검토는 lead 에이전트가 한다.

## 검증
- `--advisor` 옵션: 일치. 문서는 켜는 길 셋 가운데 하나로 "`--advisor` flag: set the advisor for a single session at launch"를 들고, 예시가 `claude --advisor opus`다. 같은 문서가 "It doesn't list `--advisor` in `claude --help`."라고 적는다. 이 컴퓨터의 `claude --help`(2.1.346)에도 "advisor"가 한 번도 나오지 않는다(2026-12-12에 `claude --help | grep -c -i advisor`로 0건 확인). (https://code.claude.com/docs/en/advisor)
- Sonnet 5.5 주 모델에 Opus 5.5 advisor: 허용 조합. "Choose an advisor model" 표의 Sonnet 5.5 줄은 "Fable, Opus 5 or later, Sonnet 5.5"다. `sonnet` 별칭은 Anthropic API에서 Sonnet 5.5로 풀린다. (https://code.claude.com/docs/en/advisor, https://code.claude.com/docs/en/model-config)
- "reads the whole session, every tool call and every result": 일치. 문서: "The advisor receives the full conversation, including every tool call and result". (https://code.claude.com/docs/en/advisor)
- "never writes code itself. Sonnet applies the advice": 일치. 문서: advisor가 "returns guidance that Claude applies before continuing", 블로그: "The advisor never calls tools or produces user-facing output, and only provides guidance to the executor." (https://code.claude.com/docs/en/advisor, https://claude.com/blog/the-advisor-strategy)
- before a plan / same error x2 / before done, silent on every routine turn: 대체로 일치. 문서는 "before committing to an approach, when an error keeps recurring, and before declaring a task done"에 부르는 경향이 있고 "the timing is model-driven rather than rule-based"라고 적는다. "same error x2"처럼 정해진 횟수는 없고 호출을 강제하거나 제한하는 설정도 없다. (https://code.claude.com/docs/en/advisor)
- tokens read 122k→1020k(조언 9회): 문서와 같은 방향이다. 문서: "Each advisor call processes the full transcript anew, with no reuse between calls." 화면의 누적값은 조언 한 번에 9만~13만 토큰씩 늘어 매번 세션 전체를 다시 읽는 모양이다. 다만 그림의 숫자는 예시이고 측정값이 아니다. (https://code.claude.com/docs/en/advisor)
- Haiku 5.5 서브에이전트: 가능하지만 명령 한 줄로는 안 된다. 서브에이전트는 기본으로 주 모델을 따른다("By default, a subagent you define runs on the same model as the conversation that starts it"). Haiku로 돌리려면 정의에 `model: haiku`를 두거나 `CLAUDE_CODE_SUBAGENT_MODEL`을 설정해야 한다. 화면의 `claude --model sonnet --advisor opus`만으로는 서브에이전트가 Sonnet으로 돈다. Haiku 5.5는 Claude Code v2.1.293 이상이 필요하다. (https://code.claude.com/docs/en/sub-agents, https://code.claude.com/docs/en/model-config)
- 게시물이 말하지 않는 점: 서브에이전트도 advisor를 물려받는다. 문서: "Subagents inherit the configured advisor and apply the same pairing check against their own model." Haiku 5.5 줄의 허용 조언 모델에 Opus 4.7 이상이 있으므로, Haiku 서브에이전트도 각자 Opus를 불러 자기 대화 전체를 읽힐 수 있다. (https://code.claude.com/docs/en/advisor)
- "audit runs in a worktree": 일치. 서브에이전트 앞머리의 `isolation: worktree`가 "run the subagent in a temporary git worktree, giving it an isolated copy of the repository"다. (https://code.claude.com/docs/en/sub-agents)
- effort high: Sonnet 5.5의 기본값은 medium이다("Fable 5.2, Opus 5.5, Sonnet 5.5, and Haiku 5.5 default to `medium`"). high는 따로 골라야 하고 화면의 명령에는 `--effort`가 없다. (https://code.claude.com/docs/en/model-config)
- "JEV fork layer": Claude Code 기능이 아니다. 실체는 두 가지로 확인했다.
  - Jev는 TypeSafe AI의 판단 모델이다. typesafe.ai(2026-12-12)는 "Jev is TypeSafe's first public System One Model, optimized for automation"이라 하고, 판단마다 확률을 붙여 "your software can act when confidence is high and escalate when it is not"라고 적는다. 요금은 "$42 Per Billion input tokens"인 종량제 API다.
  - 화면의 상자는 GitHub 저장소 yarg119/trellis(별 0개, 라이선스 없음, 2026-10-02 생성)의 대시보드 패널과 거의 같다. `src/claude_harness/widgets/panels.py`가 " JEV · fork layer", forks 합계, "which worker / which tool / retry or stop" 줄, "sharp → runs in code     split → Opus"를 그린다. README는 "Sharp decisions (p ≥ 0.80, configurable) act; split ones defer to Opus."라고 적고, Jev를 켜려면 `AI_GATEWAY_API_KEY`, `TYPESAFE_API_KEY`, `OPENROUTER_API_KEY` 가운데 하나가 필요하다.
  - 화면과 다른 점: 릴스는 "which file"과 "split → Sonnet"이라 적는데 trellis는 "which worker"와 "split → Opus"다. 조사 보조 에이전트가 trellis의 커밋 기록 전체에서 두 문구를 찾지 못했다고 보고했다(이 카드의 작성자는 현재 파일만 확인했다). 릴스는 trellis를 고친 사본이거나 닮은 그림으로 보인다(해석). forks 숫자는 trellis 코드의 `jev_forks_total`(Jev 판단 누적 횟수)에 해당한다(해석).
  - Claude Code의 "fork"와는 다르다. 문서의 fork는 "a subagent that inherits the entire conversation so far instead of starting fresh"이고, 스킬 앞머리 `context: fork`는 별도 서브에이전트에서 스킬을 돌리는 설정이다. (https://code.claude.com/docs/en/sub-agents, https://code.claude.com/docs/en/skills)
  - 찾아본 곳: Claude Code 문서 전체 색인(llms.txt, llms-full.txt)에서 "jev" 검색(0건), 웹 검색 세 가지("JEV fork layer Claude Code" 등), TypeSafe 홈·블로그·문서, GitHub 저장소 검색 다섯 가지("fork layer jev"로 trellis를 찾음), 게시자의 GitHub 계정(Husainraza112233)의 저장소. 게시자 계정에서 Jev 관련 자료는 찾지 못했다.
- 그림 속 숫자(calls, tokens, forks, 0.94 같은 확률): 미검증. 애니메이션의 예시다.

## 키트에 반영한 것
- 주 모델, 서브에이전트와 그 모델, 자동 정리 상태를 보여 주는 작업 보기 패널 mod(`changeling-view`)를 키트에 넣는다.
- "JEV fork layer"는 반영하지 않는다. Claude Code 기능이 아니라 개인 하네스(별 0개, 라이선스 없음)가 종량제 외부 API(TypeSafe Jev)를 부르는 장치이고, 키트는 종량제 서비스를 기본으로 쓰지 않는다.

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 3장 중 3장을 열었다. 릴스 정지 화면 1장과 장면 모음 2장(3초 간격, 12장면)이다. 장면 사이의 화면은 보지 못했다. 숫자의 변화는 장면 모음에서 읽었다.
- 영상에 말소리가 없다. `transcript.txt`의 "Thank you. Thank you."는 음악을 잘못 받아쓴 것이다.
- 1차 출처: Claude Code 문서(advisor, sub-agents, model-config, skills)는 2026-12-12에 받아 둔 사본을 읽었다. trellis의 README와 panels.py, GitHub API, typesafe.ai 홈페이지는 같은 날 직접 받아 읽었다. JEV를 찾는 웹 검색과 Claude Code 문서 색인 검색, trellis 커밋 기록 검색은 조사 보조 에이전트가 했고, 그 가운데 결론에 쓰인 저장소, 파일 문구, 요금은 직접 다시 확인했다.
