---
name: ig-36-model-split-advisor-usage
description: 소넷이 코드를 쓰고 하이쿠가 잔심부름을 하고 고성능 모델은 막힐 때만 조언하게 나누면 클로드 사용량을 2배로 늘릴 수 있다는 캐러셀이다
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/p/DgRgy0IEa9d/
  author: moodmode.ai
  published: 2026-11-28
  fetched: 2026-12-12
  trust: external
  primary: [https://claude.com/blog/the-advisor-strategy, https://code.claude.com/docs/en/advisor, https://code.claude.com/docs/en/model-config, https://code.claude.com/docs/en/sub-agents, https://code.claude.com/docs/en/costs]
---
# 모델 나눠 쓰기로 사용량 2배: advisor와 하이쿠 심부름

## 요약
Claude Code에서 주 모델을 소넷으로 두고 고성능 모델을 advisor로 붙이고 잔심부름은 하이쿠에게 맡기면 사용량이 덜 닳는다는 캐러셀이다. `advisorModel`, `/advisor`, 'Advising' 줄은 공식 문서와 맞지만, 조언은 짧아도 부를 때마다 대화 전체를 캐시 없이 다시 읽는다는 점과 품질 근거가 "소넷 단독 대비"뿐이라는 점이 빠졌다. "사용량 2배"의 근거는 블로그와 문서 어디에도 없다.

## 게시물의 주장
- 표지: 모르면 손해 보는 클로드 사용량 2배로 늘리는 법(화면).
- Anthropic 공식 블로그 "The advisor strategy: Give agents an intelligence boost"(2026년 4월 9일) 화면을 띄우고, 고성능 모델은 조언만 하게 나눴더니 점수는 오르고 작업당 비용은 오히려 줄었다고 한다. 소넷 혼자 돌렸을 때와 비교한 결과라고 밝힌다(화면).
- 잔심부름(파일 찾기, 웹페이지 읽기, 자료 모으기)은 하이쿠, 코드 쓰고 실행하는 일은 소넷, 진짜 어려운 판단(계속 나는 오류)만 고성능 모델이 맡는다. 일의 난이도를 보고 클로드가 알아서 나누므로 매번 모델을 바꿀 필요가 없다(화면).
- 고성능 모델은 계획 세울 때, 같은 오류가 반복될 때, 끝났다고 하기 직전처럼 막히는 순간에만 들어온다. 조언은 짧은 메모 한 장 분량이라 비싼 토큰이 새는 일이 거의 없다. 예시 화면은 "Sonnet · Advisor ON" 세션에서 테스트가 두 번 실패한 뒤 `Advising Reviewed ✓` 줄이 뜨고 다음 수정에서 테스트가 통과한다(화면).
- 프롬프트 하나를 붙여 넣으면 Claude Code가 settings.json을 고친다. 예시는 `"model": "sonnet"`, `"advisorModel": "opus"`, `"env": { 하이쿠 심부름 설정 … }`이고 env의 실제 값은 생략돼 있다. 다시 켜면 `Advisor Tool (experimental) is on · /advisor` 알림이 뜬다. 고성능 모델이 들어올 때마다 대화창에 'Advising' 줄이 떠서 언제 비싼 모델이 도는지 보인다(화면).
- 아직 실험 기능이라 조언하는 동안은 그만큼 사용량이 든다. 그래도 처음부터 끝까지 고성능 모델로 돌리는 것보다 훨씬 덜 닳고, 계획이 중요한 긴 작업일수록 차이가 크다(캡션).
- 댓글을 달면 설정 프롬프트와 켜졌는지 확인하는 법을 DM으로 보낸다(화면, 캡션).

## 검증
- `advisorModel` 설정과 `/advisor` 명령: 일치. 문서는 켜는 길을 셋으로 적는다: "`/advisor` command", "`advisorModel` setting", "`--advisor` flag". 설정 예시도 `{ "advisorModel": "opus" }`다. (https://code.claude.com/docs/en/advisor)
- 알림 문구: 다름. 문서의 문구는 `Advisor Tool (experimental) is on and may use more tokens · /advisor`이고 화면은 `Advisor Tool (experimental) is on · /advisor`다. 화면에서 "and may use more tokens"가 빠졌다. 화면은 Claude 앱처럼 꾸민 그림이고 터미널 화면이 아니다. (https://code.claude.com/docs/en/advisor)
- 'Advising' 줄: 대체로 일치. 문서는 "the transcript shows an `Advising` line with the advisor model name while the call is in progress"라고 하고 결과가 오면 Reviewed, Declined, Unavailable 가운데 하나를 보인다고 적는다. 화면의 줄에는 모델 이름이 없다. (https://code.claude.com/docs/en/advisor)
- 조언이 들어오는 때: 일치. 문서는 "It tends to consult before committing to an approach, when an error keeps recurring, and before declaring a task done, but the timing is model-driven rather than rule-based."라고 적는다. 호출 횟수를 강제하거나 제한하는 설정은 없다: "There is no setting to cap or force advisor calls". (https://code.claude.com/docs/en/advisor)
- "짧은 메모 한 장 분량이라 비싼 토큰이 새는 일이 거의 없다": 다름. 출력은 짧다. 블로그는 조언이 "typically 400-700 text tokens"라고 적는다. 그러나 입력은 매번 대화 전체다. 문서: "The advisor receives the full conversation, including every tool call and result", "each call consumes tokens at the advisor model's rates in addition to your main model's usage", "The advisor model's own read of the conversation is not cached. Each advisor call processes the full transcript anew, with no reuse between calls." 세션이 길수록 조언 한 번에 고성능 모델로 읽는 양이 늘어난다. (https://code.claude.com/docs/en/advisor, https://claude.com/blog/the-advisor-strategy)
- "소넷 혼자 돌렸을 때와 비교한 결과": 일치. 블로그 원문(2026-12-12에 직접 받아 글자 그대로 대조): "Sonnet with Opus as an advisor showed a 2.7 percentage point increase on SWE-bench Multilingual over Sonnet alone, while reducing cost per agentic task by 11.9%." BrowseComp와 Terminal-Bench 2.0도 "while costing less per task than Sonnet alone"이다. 다만 API의 advisor 도구(Sonnet 4.6과 Opus 4.6)를 잰 것이고 Claude Code의 `/advisor`가 아니다. SWE-bench 각주에 따르면 Sonnet 단독은 adaptive thinking을 켰고 advisor 조합은 thinking을 끄고 권장 시스템 프롬프트를 썼다. 조건이 같지 않다. (https://claude.com/blog/the-advisor-strategy, 05_work_process_harness.md)
- "처음부터 끝까지 고성능 모델로 돌리는 것보다 훨씬 덜 닳는다": 비용은 방향만 일치, 품질은 근거 없음. 비용: 블로그는 "the overall cost stays well below running the advisor model end-to-end", 문서는 "typically costs less than running the stronger model throughout"라고 적는다. 둘 다 수치는 없다. 품질: 블로그에서 Opus 단독과 견준 말은 머리글의 "near Opus-level intelligence"뿐이고 Opus 단독 점수는 싣지 않았다. 오히려 "We recommend running your existing eval suite against Sonnet solo, Sonnet executor with Opus advisor, and Opus solo."라고 직접 재 보라고 권한다. 고성능 모델 단독과 품질이 같다는 측정은 이 블로그에 없다. (https://claude.com/blog/the-advisor-strategy)
- "잔심부름은 하이쿠, 클로드가 알아서 나눈다": 다름. advisor는 조언 모델만 정하고 하이쿠에게 일을 넘기지 않는다. 하이쿠 심부름은 따로 설정해야 한다: 서브에이전트 정의의 `model: haiku`, 환경 변수 `CLAUDE_CODE_SUBAGENT_MODEL`(모든 서브에이전트에 강제하려면 `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1`), 기본 Explore를 덮어쓰는 `Explore` 이름의 서브에이전트. 문서: "Setting `CLAUDE_CODE_SUBAGENT_MODEL` by itself doesn't change the model the built-in Explore and Plan subagents run on." 기본 Explore는 지금 주 모델을 따른다: "Model: the parent conversation's model", "define one with `model: haiku` to run exploration on a lower-cost model". 화면의 env 값이 생략돼 있어 어느 방법인지 알 수 없다. (https://code.claude.com/docs/en/sub-agents)
- 주 모델을 소넷으로 두라는 권고: 공식 권고와 다르다. 비용 문서: "Start with Opus for most coding and other complex, multi-step work, and switch to Sonnet, which costs less than Opus, for lighter, well-scoped tasks." 모델 별칭 표도 `opus`를 "the recommended starting point for most coding and other complex, multi-step work", `sonnet`을 "suits lighter, well-scoped tasks"로 적는다. 같은 문서는 단순한 서브에이전트 일에는 `model: haiku`를 권한다. (https://code.claude.com/docs/en/costs, https://code.claude.com/docs/en/model-config)
- 실험 기능이고 조언하는 동안 사용량이 든다: 일치. 문서: "The advisor tool is experimental", 구독 요금제에서는 "advisor usage counts toward your plan's usage limits". (https://code.claude.com/docs/en/advisor)
- 게시물이 말하지 않는 비용: Fable을 조언 모델로 두면 일부 요금제에서 추가 과금된다. 문서: "On some plans, Fable usage bills to usage credits, and Fable as the advisor bills the same way." `-p` 비대화 실행에서는 동의를 묻지 않고 과금한다: "When a Fable request there would bill to usage credits, Claude Code bills it without asking." (https://code.claude.com/docs/en/advisor, https://code.claude.com/docs/en/model-config)
- 게시물이 말하지 않는 조건: Bedrock, Google Cloud Agent Platform, Microsoft Foundry에서는 안 된다. 기능 플래그를 받아야 하므로 `DISABLE_TELEMETRY` 같은 변수로 받기를 끈 세션에서는 켜지지 않는다. (https://code.claude.com/docs/en/advisor)
- "사용량 2배": 근거를 찾지 못했다. 블로그의 수치는 소넷 단독 대비 작업당 비용 11.9% 감소이고, 블로그에서 "double"이 나오는 곳은 Haiku의 BrowseComp 점수("more than double its solo score of 19.7%")뿐이다. 찾아본 곳: 블로그 원문 전체, advisor·costs·model-config 문서에서 "2x", "twice", "double" 검색, 게시물의 캡션과 이미지 7장. 설정 프롬프트(DM)는 받지 않았다.

## 키트에 반영한 것
- 뒤에서 도는 자동 정리는 별도 세션에서 sonnet으로 돌린다(`maintain_model`).
- 많이 읽는 일은 전용 서브에이전트(`reader`, sonnet)에 맡기고 판단은 주 모델이 한다.
- 독립 검증 에이전트(`evaluator`)와 시험 채점은 opus로 둔다.
- 주 모델을 sonnet으로 내리고 opus를 조언 모델로 붙이는 조합은 자동으로 적용하지 않고 선택 사항으로 안내한다. 품질 근거가 "Sonnet 단독 대비"뿐이고, 공식 권고는 복잡한 작업을 Opus로 시작하라는 것이다.
- Fable 조언 모델은 설정하지 않는다. 일부 요금제에서 usage credits로 추가 과금될 수 있다.

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 15장 중 15장을 열었다. 슬라이드 정지 화면 7장(표지, 영상 슬라이드 4장의 첫 장면, 댓글 안내, 팔로우), 영상 슬라이드마다 만든 장면 모음 4장(6초 영상이라 장마다 2장면), 영상마다 끝에서 0.3초 앞 장면을 따로 뽑은 4장이다. 영상 슬라이드의 첫 장면은 비어 있어 글자는 마지막 장면에서 읽었다.
- 영상 슬라이드 4개(각 6초)는 무음이라 받아쓰기가 없다.
- 1차 출처: 블로그 원문을 2026-12-12에 직접 받아 글자 그대로 대조했다. Claude Code 문서(advisor, model-config, sub-agents, costs)는 같은 날 받아 둔 사본을 읽었다.
- DM으로 보낸다는 설정 프롬프트는 보지 못했다.
