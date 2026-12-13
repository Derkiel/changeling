---
name: ig-30-advisor-strategy
description: Claude Code에서 Sonnet이 일하고 Opus가 막힐 때만 조언하는 advisor를 켜 본 후기로, Anthropic 블로그의 점수와 비용 수치를 인용한다
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/p/DgOkHqQD0Uz/
  author: joshproductletter
  published: 2026-11-27
  fetched: 2026-12-12
  trust: external
  primary: [https://claude.com/blog/the-advisor-strategy, https://code.claude.com/docs/en/advisor]
---
# advisor 전략: 실행은 작은 모델이, 조언은 Opus가

## 요약
Sonnet이나 Haiku가 일을 끝까지 하고 판단이 막힐 때만 Opus에게 묻는 advisor 전략을 Claude Code에서 직접 켜 본 후기다. 점수와 비용 수치는 Anthropic 블로그(2026-04-09)에서 가져왔고 조사 노트가 읽은 원문과 맞는다. 다만 그 수치는 API의 advisor 도구를 잰 것이고 Claude Code의 `/advisor`는 별도의 실험 기능이다.

## 게시물의 주장
- 실행 모델(Sonnet이나 Haiku)이 처음부터 끝까지 일하고 판단이 막히는 순간에만 Opus에게 묻는다. Opus는 계획, 수정, 멈춤 신호만 돌려준다.
- Sonnet 4.6에 Opus 4.6의 조언을 붙이면 코딩 시험 점수가 2.7%p 오르고 작업당 비용은 11.9% 준다(게시물 수치, 블로그 인용). 이미지의 그래프에는 74.8%에 $0.96, Sonnet 혼자일 때 72.1%에 $1.09로 나온다.
- Haiku 4.5에 Opus 4.6의 조언을 붙이면 웹 검색 시험이 19.7%에서 41.2%로 오른다. 비용은 $0.20에서 $1.07로 늘지만 Sonnet 혼자보다 작업당 85% 싸고, 점수는 Sonnet 혼자(58.1%)의 약 7할이다(게시물 수치, 블로그 인용).
- Claude Code에서 `/advisor`를 치고 조언 모델을 고른다. 추천 조합은 Sonnet이 메인, Opus가 조언이고 아직 실험 기능이다. 끌 때는 `/advisor off`다.
- 직접 돌려 보니 가상 고객 문의 40건을 정리하는 일에서 Opus의 조언을 두 번 받고 44줄짜리 보고서를 냈다. 화면에 찍힌 작업 시간은 1분 32초였다(게시물 수치).
- 조언 한 번은 보통 400~700토큰이고 조언 토큰만 Opus 요금으로 계산된다(게시물 수치, 블로그 인용).
- 여러 단계를 거치는 작업에 잘 맞고 한 번 묻고 끝나는 질문에는 덜 맞는다. 조언 모델은 실행 모델과 같거나 더 높아야 한다.

## 검증
- 2.7%p와 11.9%: 일치. 블로그는 Opus의 조언을 붙인 Sonnet이 SWE-bench Multilingual에서 2.7%p 오르고 작업당 비용이 11.9% 줄었다고 적는다. (05_work_process_harness.md)
- 19.7%에서 41.2%, 85%: 일치. BrowseComp의 수치다. 블로그는 이 조합이 Sonnet 혼자보다 점수는 29% 낮고 작업당 비용은 85% 적다고 적고, 4번 이미지도 29% 낮다고 옮겼다. (05_work_process_harness.md)
- 조언 모델의 역할: 일치. 블로그는 advisor가 도구를 부르지 않고 실행 모델에게 조언만 한다고 적는다. (05_work_process_harness.md)
- 수치와 기능의 관계: 다름. 블로그는 API의 advisor 도구를 다룬 글이고 Claude Code나 `/advisor`를 말하지 않는다. Claude Code의 `/advisor`는 별도의 실험 기능이다. (05_work_process_harness.md)
- 실험 기능이라는 점, 조언 모델의 순위 조건, 짧은 작업에는 효과가 적다는 점: 일치. Claude Code 문서에 있다. (05_work_process_harness.md)
- 게시물이 말하지 않는 점: 문서에 따르면 advisor는 도구 호출과 결과를 포함한 대화 전체를 받는다. 실행 모델이 문제를 본 틀을 그대로 물려받으므로 독립된 검증이 아니다(조사 노트의 해석). (05_work_process_harness.md)
- $0.20, $1.07, 58.1%, 74.8%, 72.1%, 400~700토큰: 미검증. 이미지에 실린 블로그 화면에는 보이지만 조사 노트는 이 수치를 인용하지 않았다. 노트는 블로그를 추출 도구로 읽어 글자 단위로 맞춰 보지는 않았다고 밝힌다. (05_work_process_harness.md)
- 직접 돌린 결과(40건, 44줄, 1분 32초): 미검증. 글쓴이의 화면 기록이고 문의 자료는 가상이라고 밝혔다.

## 키트에 반영한 것
- 선택 사항으로만 다룬다(가이드 14.2절, `plugin/scripts/models.py saver`).
- 키트는 advisor를 독립 검증으로 치지 않는다(`work` 스킬). advisor가 실행 모델의 대화 전체를 받기 때문이다.

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 10장 중 10장을 열었다. 모두 영상 슬라이드의 정지 화면이다. 블로그의 그래프와 표, Claude Code의 advisor 선택 화면과 실행 화면이 보인다.
- 받아쓰기는 없다. 슬라이드 영상의 움직이는 부분과 음성은 확인하지 못했다.
- 마지막 장에 적힌 계정 이름(@builderjoshkim)은 게시한 계정(joshproductletter)과 다르다.
- 1차 출처 원문은 이 카드를 쓰면서 다시 열지 않았다. 검증 항목은 조사 노트의 대조 기록을 옮긴 것이다.
