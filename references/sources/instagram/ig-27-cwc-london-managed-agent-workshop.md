---
name: ig-27-cwc-london-managed-agent-workshop
description: Anthropic의 Code w/ Claude 런던 워크숍 Ship your first Managed Agent를 다섯 가지로 요약한 게시물이다
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/p/DgMF-s9kk-M/
  author: engineer.max.ai
  published: 2026-11-26
  fetched: 2026-12-12
  trust: external
  primary: ["https://www.youtube.com/watch?v=19HDQ9HppOA", https://claude.com/code-with-claude/session/ldn-ext-ship-your-first-managed-agent, https://github.com/anthropics/cwc-workshops, https://www.anthropic.com/engineering/managed-agents]
---
# Code w/ Claude 런던 워크숍: Ship your first Managed Agent

## 요약
Anthropic 유튜브에 올라온 37분짜리 워크숍 Ship your first Managed Agent를 다섯 가지로 요약한 게시물이다. 에이전트를 두뇌, 일하는 공간, 세션의 세 조각으로 설명하고 장애 조사 시연과 함께 자료를 최대한 많이 주라는 조언을 전한다. 세 조각의 구분과 자료에 관한 조언은 강연 자막과 맞는다.

## 게시물의 주장
- Anthropic 엔지니어 Isabella He가 에이전트를 만들어 띄우는 과정을 37분 워크숍으로 보여 준다. Code w/ Claude 런던 강연이고 Anthropic 공식 유튜브에 무료로 있다.
- 에이전트는 세 조각이다. 무엇을 할지 정하는 두뇌, 실제로 일하는 공간, 둘을 묶어 일을 시작하는 세션이다.
- 시연에서 장애를 맡은 에이전트가 기록을 뒤져 원인과 해결 방법을 정리했다. 이미지에는 서버가 평소보다 10배 느려진 상황이고 원인이 N+1 쿼리를 만든 커밋이라고 나온다(게시물 수치).
- 지시문은 아주 짧아도 잘 돌아갔다.
- 자료를 최대한 많이 주는 것이 핵심이다. 사람이 문제를 풀며 남긴 기록도 넘겨 주라고 한다.
- Anthropic 서버에서 돌기 때문에 창을 닫아도 하던 일이 남는다. 이미지는 이렇게 만들면 실제 서비스로 내놓기까지 10~15배 빨라진 사례가 있다고 적는다(게시물 수치).
- 이미지는 조회수가 24만 회를 넘었다고 적는다(게시물 수치).

## 검증
- 강연: 일치. 유튜브 Claude 채널에 2026-05-26 공개됐고 길이는 37분 9초다. 2026-05-20 Code w/ Claude London: Extended의 세션이고 발표자는 Isabella He다. (05_work_process_harness.md)
- 세 조각: 대체로 일치. 강연의 말은 agent(두뇌), environment(손), session이다. 캡션은 environment를 실제로 일하는 공간으로 풀어 썼고 3번 이미지는 손이라고 적었다. workspace라는 단어는 강연 자막에 없다. (05_work_process_harness.md)
- 자료를 많이 주라는 조언: 일치. 강연은 줄 수 있는 데이터를 최대한 주는 것이 에이전트를 강하게 만든다고 말한다. (05_work_process_harness.md)
- 사람이 남긴 기록: 일치. 강연은 팀이 장애를 디버깅하며 적어 둔 런북과 다른 장애의 포스트모템을 에이전트가 볼 수 있게 하라고 말한다. (05_work_process_harness.md)
- 저장소: anthropics/cwc-workshops는 실제로 있다. 유지 보수하지 않고 기여도 받지 않는다고 적혀 있다. (05_work_process_harness.md)
- 시연의 세부(10배, N+1 쿼리), 짧은 지시문, 창을 닫아도 남는다는 설명, 10~15배, 조회수: 미검증. 조사 노트에 없다. 창을 닫아도 남는다는 점은 7번 이미지의 화면에 클라우드에 보존된다(persisted in the cloud)는 표기로 보인다.

## 키트에 반영한 것
- 사람이 문제를 실제로 어떻게 풀었는지 남긴 기록을 재료로 쓴다(`learn-process` 1단계).
- Managed Agents는 채택하지 않았다. Anthropic의 서버에서 도는 API 상품이고, 이 키트는 이 컴퓨터의 Claude Code와 구독으로 돈다.

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 10장 중 10장을 열었다. 1번부터 8번은 영상 슬라이드의 정지 화면이고 9번과 10번은 사진이다.
- 받아쓰기는 없다. 슬라이드 영상의 움직이는 부분과 음성은 확인하지 못했다.
- 캡션은 정리본이 프로필 링크에 있다고 하고 9번 이미지는 댓글을 남기면 보내 준다고 해 안내가 다르다. 정리본은 열지 않았다.
- 1차 출처 원문은 이 카드를 쓰면서 다시 열지 않았다. 검증 항목은 조사 노트의 대조 기록을 옮긴 것이다.
