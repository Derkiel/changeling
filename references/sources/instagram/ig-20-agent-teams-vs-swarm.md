---
name: ig-20-agent-teams-vs-swarm
description: Claude Code의 Agent Teams와 Kimi K2.5의 Agent Swarm이 어떻게 다른지 설명하는 릴스다
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/reel/Dg_iVvxhd7p/
  author: sean_ai_stories
  published: 2026-12-09
  fetched: 2026-12-12
  trust: external
  primary: [https://code.claude.com/docs/en/agent-teams, https://www.anthropic.com/news/claude-opus-4-6, https://www.kimi.com/blog/kimi-k2-5.html]
---
# Agent Teams와 Agent Swarm의 차이

## 요약
여러 에이전트를 함께 돌리는 두 방식을 견주는 릴스다. Claude Code의 Agent Teams는 역할을 사람이 정하고 리더가 결과를 받는 구조이고, Kimi K2.5의 Agent Swarm은 목표 에이전트가 하위 에이전트를 스스로 만든다고 설명한다. 조사 노트가 확인한 것은 Agent Teams 공식 문서의 주의 사항뿐이다.

## 게시물의 주장
- Agent Teams(Claude Code)는 리더 에이전트가 일을 나누고, 누가 무엇을 할지는 사람이 정하며, 팀원은 리더에게 보고한다.
- Agent Swarm(Kimi K2.5)은 목표 에이전트가 명세를 쓰고 템플릿으로 하위 에이전트를 스스로 만든다. 역할을 사람이 정하지 않는다.
- Swarm에서는 종합 에이전트가 하위 에이전트들이 찾은 것을 하나로 합친다.
- 정해진 작업 흐름을 통제해야 하면 Teams가 맞고, 목표가 막연하고 병렬로 할 일이 많으면 Swarm이 맞다.
- Kimi K2.5는 1월에 나왔고 일을 하위 에이전트 100개로 나눌 수 있으며, Agent Teams는 2월에 Claude Opus 4.6과 함께 나왔다(음성, 게시물 수치).
- Kimi의 K2.5 소개 글(kimi.com/blog/kimi-k2-5.html)을 띄운다. 하위 에이전트 최대 100개, 도구 호출 최대 1,500회, 실행 시간 최대 4.5배 단축이라고 적혀 있고 Agent Swarm은 베타라고 나온다(화면, Kimi 글의 수치).
- Anthropic의 Opus 4.6 발표 글(anthropic.com/news/claude-opus-4-6)을 띄운다. agent teams를 Claude Code에 research preview로 넣었고, 서로 독립적이고 읽기 위주인 일에 가장 맞는다고 적혀 있다(화면).
- 도식은 Single Agent, Sequential Agents, Agent Teams, Agent Swarm 네 가지를 나란히 그린다. Swarm의 종합 에이전트는 중복을 걷어 내고 묶어서 산출물로 합친다고 적는다(화면).
- 20분짜리 영상의 앞 3분이고 나머지는 YouTube에 있다고 안내한다(화면).
- 화면에 띄운 발표 글은 팀이 스스로 조율한다(coordinate autonomously)고 적어, 사람이 역할을 정한다는 캡션의 설명과 강조점이 다르다.
- 화면의 메뉴 막대에 2월 12일이 보여 2월에 녹화한 영상으로 보인다. 게시일은 12월이다.

## 검증
- Agent Teams가 Claude Code의 기능이라는 점: 일치. 다만 공식 문서는 실험 기능이고 기본으로 꺼져 있다고 적는데 캡션은 이를 말하지 않는다. 화면의 발표 글에는 research preview라고 나온다. (05_work_process_harness.md)
- 게시물에 없는 문서의 주의 사항: 팀은 한 세션보다 토큰을 훨씬 많이 쓰고 조율 비용이 든다. 팀원은 3~5명으로 시작하라고 한다. 두 팀원이 같은 파일을 고치면 덮어쓴다. 일상 작업은 한 세션이 비용 면에서 낫다. (05_work_process_harness.md)
- 리더가 일을 나눈다: 일치. 문서는 "One session acts as the team lead, coordinating work, assigning tasks, and synthesizing results."라고 적는다. (2026-12-13-verify/01_card_claims.md)
- 누가 무엇을 할지 사람이 정한다: 일부만 맞다. 사람이 팀원 구성을 말로 정할 수 있지만 문서는 "Claude decides the number of teammates to spawn based on your task, or you can specify exactly what you want"라고 적는다. 사람이 정하는 것은 선택이다. (2026-12-13-verify/01_card_claims.md)
- 팀원은 리더에게 보고한다: 다름. 문서는 팀원이 "communicate directly with each other"라고 적는다. 끝나면 리더에게 알림과 마지막 답이 간다. 리더에게만 보고하는 것은 문서가 서브에이전트를 설명하는 말이다. (2026-12-13-verify/01_card_claims.md)
- 화면에 띄운 Opus 4.6 발표 글의 문장: 일치. 2026-02-05 글이 "We've introduced agent teams in Claude Code as a research preview."라고 적고, 맞는 일로 "tasks that split into independent, read-heavy work like codebase reviews"를 든다. 두 팀원이 같은 파일을 고치면 덮어쓴다는 문서의 주의와 어긋나지 않는다. (2026-12-13-verify/01_card_claims.md, 05_work_process_harness.md)
- Kimi K2.5의 수치: 일치. 제작사가 스스로 밝힌 값이다. Kimi의 소개 글이 "up to 100 sub-agents", "up to 1,500 tool calls", "reduces execution time by up to 4.5x"라고 적고 Agent Swarm은 베타라고 적는다. 목표 에이전트가 명세를 쓰고 종합 에이전트가 합친다는 구조 설명은 대조하지 않았다(미검증). (2026-12-13-verify/01_card_claims.md)
- 출시 시기: Agent Teams는 일치(발표 글 2026-02-05). Kimi K2.5가 1월에 나왔다는 것은 미검증이다. 소개 글에 날짜가 없다. (2026-12-13-verify/01_card_claims.md)
- 참고: Anthropic의 글은 멀티 에이전트 시스템이 채팅보다 토큰을 약 15배 쓴다고 적는다(원문 수치). (05_work_process_harness.md)

## 키트에 반영한 것
- 서브에이전트는 서로 기다릴 필요가 없는 부분으로 나뉠 때만 쓴다(`work` 스킬, `reader` 에이전트의 설명).
- 팀이나 스웜을 돌리는 장치는 키트에 넣지 않았다.

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 1장 중 1장을 열었다. 제목과 함께 Single Agent, Sequential Agents, Agent Teams, Swarm을 나란히 그린 도식이 보인다.
- 영상 장면 모음 7장(3초 간격) 중 7장을 열었다. 장면 사이의 화면은 보지 못했다. 두 글의 작은 글자는 원본 영상의 같은 장면 두 개를 따로 뽑아 확인했다.
- 받아쓰기를 읽었다. 음성은 기계 받아쓰기로만 확인했고 뜻만 참고했다.
- 영상이 가리키는 20분짜리 YouTube 영상은 보지 않았다.
- Agent Teams 문서, Opus 4.6 발표 글, Kimi 소개 글은 2026-12-13에 조사 에이전트가 열어 대조했고 인용은 그 기록에서 옮겼다. 나머지 검증 항목은 12월 12일 조사 노트의 기록이다.
