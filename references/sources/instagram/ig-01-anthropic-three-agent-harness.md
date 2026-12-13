---
name: ig-01-anthropic-three-agent-harness
description: Anthropic의 장시간 앱 개발 하네스 글을 여섯 부분으로 요약한 게시물. 만든 에이전트가 자기 결과를 채점하지 않게 하면 결과물이 달라진다고 주장한다
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/p/DgM8NASDFct/
  author: 0xsojalsec
  published: 2026-11-26
  fetched: 2026-12-12
  trust: external
  primary: [https://www.anthropic.com/engineering/harness-design-long-running-apps]
---
# Anthropic 세 에이전트 하네스 요약

## 요약
Anthropic Labs가 한 문장짜리 요청으로 앱을 만들게 한 실험을 planner, generator, evaluator 세 에이전트 구조로 설명한다. 모델은 그대로 두고 만드는 쪽과 채점하는 쪽을 갈라놓은 것이 차이를 만들었다고 본다. 여섯 부분을 한 번에 세팅한다는 프롬프트를 함께 싣는다.

## 게시물의 주장
- planner는 1~4문장을 받아 기능 16개짜리 명세를 낸다. 제품 수준만 다루고 구현 세부는 쓰지 않는다 (게시물 수치).
- 코드를 쓰기 전에 generator와 evaluator가 완료 기준을 sprint contract로 합의하고, 협의는 파일로 주고받는다.
- generator는 스프린트마다 기능 하나를 만들고 스스로 점검한 뒤 QA로 넘긴다.
- evaluator는 Playwright로 실행 중인 앱을 직접 눌러 본다. 스프린트 3 하나에 기준이 27개였다 (게시물 수치).
- 깊이, 기능, 디자인, 코드 네 항목 가운데 하나라도 기준에 못 미치면 스프린트가 실패한다.
- 단독 실행은 20분, $9였고 게임이 입력에 반응하지 않았다. 하네스는 6시간, $200였고 게임을 할 수 있었다 (게시물 수치).
- 자기 작업을 채점하는 에이전트는 언제나 통과시킨다.
- 여섯 부분을 프롬프트 하나에 담았고, Claude Code에 붙여 넣으면 하네스가 만들어진다.

## 검증
- 출처의 종류: 다름. 게시물은 paper라고 부르지만 1차 출처는 Anthropic Engineering 글 Harness design for long-running application development(2026-03-24, Prithvi Rajasekaran)이다 (05_work_process_harness.md).
- planner가 1~4문장을 제품 명세로 넓힌다: 일치. 기능 16개라는 숫자는 미검증 (05_work_process_harness.md).
- sprint contract와 파일로 하는 협의: 일치 (05_work_process_harness.md).
- 스프린트마다 기능 하나: 일치. 스스로 점검한 뒤 QA로 넘긴다는 부분은 미검증 (05_work_process_harness.md).
- Playwright로 앱을 눌러 보는 evaluator, 스프린트 3의 기준 27개: 일치 (05_work_process_harness.md).
- 네 항목의 hard threshold: 일치. 원문 본문에 기준 점수의 값은 없다 (05_work_process_harness.md).
- 20분 $9 대 6시간 $200: 일치. 모델은 Opus 4.5, 과제는 2D 레트로 게임 메이커였다. 두 게임의 상태 묘사는 미검증 (05_work_process_harness.md).
- 자기 채점은 언제나 통과: 다름. 원문은 에이전트가 자기 작업을 후하게 평가하는 경향이 있다고 썼고 "always"라고 하지 않았다 (05_work_process_harness.md).
- 게시물이 빠뜨린 것: 원문의 두 번째 버전은 스프린트 구성을 없애고 evaluator를 끝에 한 번만 돌렸으며(3시간 50분, $124.70) contract 단계를 다시 언급하지 않는다. evaluator는 지금 모델이 혼자서는 안정적으로 못 하는 과제일 때만 비용 값을 한다고 적었다. 두 번째 버전의 수치는 슬라이드 그림에는 있고 캡션에는 없다 (05_work_process_harness.md).
- 여섯 부분을 세팅한다는 프롬프트: 미검증 (조사 노트에 기록 없음).

## 키트에 반영한 것
- `work` 스킬이 작업의 무게에 따라 검증 수준을 정하고, 완료 기준을 작업 전에 적는다.
- 채점은 별도의 `evaluator` 에이전트가 한다. 만든 쪽은 자기 결과를 채점하지 않는다.
- contract와 evaluator는 비용이 커서 항상 켜 두지 않는다.

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 1장 중 1장을 열었다. 논문 형식으로 꾸민 요약 그림이고, 아래쪽이 잘려 프롬프트 전체는 보이지 않는다.
- 피드 게시물이어서 영상과 받아쓰기가 없다.
- 1차 출처 원문은 이 카드를 쓰면서 다시 열지 않았다. 검증 항목은 조사 노트의 대조 기록을 옮긴 것이다.
