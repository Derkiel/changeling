---
name: ig-29-twenty-agent-design-patterns
description: AI 에이전트 설계 패턴 20가지를 워크플로, 추론, 기능, 멀티 에이전트의 네 묶음으로 나열한 릴스다
metadata:
  type: source
  status: summarized
  origin: https://www.instagram.com/reel/Dgo-T0PJo54/
  author: codebyraydoan
  published: 2026-12-07
  fetched: 2026-12-12
  trust: external
  primary: [https://www.anthropic.com/engineering/building-effective-agents]
---
# AI 에이전트 설계 패턴 20가지

## 요약
AI 에이전트 설계 패턴 20가지를 네 묶음으로 나눠 한 줄씩 설명하는 릴스다. 캡션에는 제목만 있고 목록은 화면과 음성에 있다. 이 목록의 원 출처는 조사 노트가 찾지 못했다.

## 게시물의 주장
- 개발자가 알아야 할 AI 에이전트 설계 패턴이 20가지다. 캡션에는 이 제목만 있고 아래 목록은 화면과 음성에 있다.
- 워크플로 다섯: Prompt chaining, Routing, Parallelization, Orchestrator-workers, Evaluator-optimizer(화면, 음성).
- 추론 다섯: ReAct, Plan-and-execute, Reflection, Tree of thoughts, Self-consistency(화면, 음성).
- 기능 다섯: Tool use, Agentic RAG, Memory, Human-in-the-loop, Guardrails(화면, 음성).
- 멀티 에이전트 다섯: Supervisor, Hierarchical teams, Hand-off, Agent-as-tool, Debate(화면, 음성).
- 패턴마다 작은 도식과 한 줄 설명을 붙인다(화면). 음성의 설명은 화면보다 짧다.
- Routing은 입력을 분류해 맞는 전문 프롬프트나 모델로 보낸다. Evaluator-optimizer는 만들고, 분명한 기준으로 채점하고, 통과할 때까지 되풀이한다(화면).
- Reflection은 모델이 답하기 전에 자기 출력을 검토해 고친다. Memory는 지금 쓸 것을 context window에, 나중에 쓸 것을 vector store나 database에 둔다(화면).
- Human-in-the-loop은 되돌릴 수 없는 행동 앞에서 사람이 승인하거나 고친다. Guardrails는 입력과 출력을 주입, 데이터 유출, 정책에서 벗어난 답에 대해 검사한다(화면).
- Orchestrator-workers는 하위 작업을 미리 알 수 없을 때 쓰고, Parallelization은 서로 독립인 하위 작업을 한꺼번에 돌린 뒤 합친다(화면).
- 화면 머리에는 AI ENGINEERING JOURNEY와 Top 20 AI Agent Design Patterns라는 제목이 있고 다른 출처 표시는 없다(화면).
- 더 알고 싶으면 글쓴이의 전자책 30 Days of AI Engineering을 받으라고 안내한다. 댓글에 30DAYS라고 남기면 링크를 준다(화면, 음성).

## 검증
- 목록의 출처: 찾지 못했다. 12월 12일에 두 번, 12월 13일에 화면의 항목 이름 그대로 다섯 번 더 검색했지만 같은 20개를 같은 네 묶음으로 실은 글, 저장소, 책은 없었다. 글쓴이가 여러 출처에서 골라 엮은 목록으로 본다(추정). (07_tools_verification.md, 2026-12-13-verify/02_unsourced_cards.md)
- 워크플로 다섯: 이름은 일치. Anthropic의 글 Building effective agents(2024-12-19)가 드는 다섯 워크플로(prompt chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer)와 화면의 표기가 같다. 조사 노트에 적힌 목록과 화면을 견준 결과이고, 노트는 그 글을 페이지 요약으로 읽었다. (07_tools_verification.md)
- Antonio Gulli의 책 Agentic Design Patterns(Springer, 2025-10-30)가 출처라는 추정: 다름. 저자의 초안 목차 21장과 하나씩 견주면 이름이 같은 것이 6개, 이름만 다른 것이 4개, 장 제목에 없는 것이 10개이고, 책의 네 부와 화면의 네 묶음도 다르다. 책은 이 목록의 출처가 아니다. (2026-12-13-verify/02_unsourced_cards.md)
- 12월 12일의 기록: 조사 노트는 이 릴스가 Antonio Gulli의 책 Agentic Design Patterns(21장)의 목록을 하나 줄인 것이거나 LinkedIn에 도는 단계별 목록일 것으로 추정했다. 화면의 스무 개를 노트에 적힌 장 제목과 견주면 이름이 같거나 가까운 것은 열 개다(Prompt Chaining, Routing, Parallelization, Reflection, Tool Use, Planning, Memory Management, Human-in-the-Loop, Knowledge Retrieval, Guardrails). ReAct, Tree of thoughts, Self-consistency, Orchestrator-workers, Evaluator-optimizer와 멀티 에이전트 다섯 개는 장 제목에 없다. 책의 Multi-Agent, Reasoning Techniques 장이 이들을 묶어 다룰 수는 있지만 목록을 하나 줄였다는 추정과는 맞지 않고, 네 묶음으로 나눈 모양은 둘째 추정 쪽에 가깝다. 장 제목은 노트가 저자의 초안 목차를 페이지 요약으로 읽은 것이다. (07_tools_verification.md)
- 패턴의 효과: 미검증. 게시물은 이름과 한 줄 설명만 든다.

## 키트에 반영한 것
- 키트가 쓰는 패턴은 routing, evaluator-optimizer, reflection, memory, human-in-the-loop, guardrails다.
- 나머지 패턴은 키트에 넣지 않았다.

## 확인한 범위
- 캡션 전문을 읽었다. 제목 한 줄과 해시태그뿐이다.
- 이미지 1장 중 1장을 열었다. 제목만 있는 표지다.
- 영상 장면 모음 3장(3초 간격) 중 3장을 열었다. 장면 모음에는 패턴 카드 13개의 설명만 온전히 나온다. 나머지 7개(01, 02, 08, 09, 14, 16, 17)는 원본 영상에서 장면을 따로 뽑아 읽었다. 그 밖의 장면 사이 화면은 보지 못했다.
- 받아쓰기를 읽었다. 음성은 기계 받아쓰기로만 확인했고 뜻만 참고했다.
- 전자책과 댓글로 준다는 링크는 열지 않았다.
- 책의 출판사 페이지와 저자의 초안 목차는 2026-12-13에 조사 에이전트가 열어 견줬다. 그 밖의 검증 항목은 조사 노트의 기록과 화면의 목록을 견준 것이다.
