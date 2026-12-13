---
name: ig-09-harness-learning-exam-first
description: The End of Harness Engineering이라는 논문을 소개한다며, 작은 모델이 하네스를 고쳐 쓰고 사람의 일은 채점 문항을 쓰는 것으로 줄어든다고 주장하는 게시물
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/p/Dfvyri2DKFq/
  author: 0xsojalsec
  published: 2026-11-15
  fetched: 2026-12-12
  trust: external
  primary: [arXiv:2609.35738]
---
# The End of Harness Engineering 게시물과 Harness Learning 논문

## 요약
사람이 손으로 쓴 하네스는 한 번의 추측일 뿐이고, 작은 모델이 실패를 읽고 하네스를 고치는 루프가 그 일을 대신한다고 주장한다. 그래서 사람에게 남는 일은 하네스를 채점할 문항을 쓰는 것이라고 본다. 조사 결과 그 제목의 논문은 없고, 내용이 맞는 논문은 Harness Learning Enables Generalizable Test-Time Adaptation이며 게시물의 세부 여러 곳이 논문과 다르다.

## 게시물의 주장
- 중국 연구자들이 The End of Harness Engineering이라는 제목의 논문을 냈다.
- 사람이 쓴 하네스는 어느 오후에 한 과제를 두고 한 한 번의 추측이고, 배포된 뒤에는 몇 달씩 읽히지도 채점되지도 않은 채 돈다.
- 루프가 쓰는 하네스는 스스로 채점하는 파일이다. 작은 4B 모델이 실패한 것을 읽고 수정안 8개를 내며, held-out 문항에서 점수가 가장 높은 수정안만 남는다 (게시물 수치).
- 큰 모델은 내내 고정되어 있고, 라운드마다 그 둘레의 하네스만 다시 쓰인다.
- 사람의 일은 채점 세트 하나로 줄어든다. 프레임워크는 쓰고 버리는 것이 되고 "the exam becomes the job"이라고 맺는다.
- 슬라이드 그림: 2026년에 중국 연구팀이 낸 논문의 독서 메모라고 밝히고, 코드보다 시험을 먼저 쓰라는 문장으로 끝난다. held-out 문항은 수정 단계에 쓰지 않고 채점에만 쓴다는 각주가 있다.

## 검증
- 논문 제목: 다름. 그 제목의 arXiv 논문은 찾지 못했다. The End of Harness Engineering?은 Level Up Coding에 실린 에세이의 제목이고(회원 전용이라 조사에서도 읽지 못했다), 내용이 맞는 논문은 Harness Learning Enables Generalizable Test-Time Adaptation(arXiv 2609.35738, 2026-09-28 제출)이다 (03_self_improvement.md).
- 중국 연구자: 미검증. 논문 HTML에 소속 표기가 없고, 조사 노트는 이 표현이 뒷받침되지 않는다고 적었다 (03_self_improvement.md).
- 4B 모델이 수정안 8개를 낸다: 일치하지만 질의응답 설정에 한한다. Qwen3-4B가 제안하고 Qwen3-8B가 푼다. 후보 8개 가운데 최고점을 고르되, 그 점수가 부모보다 낮아도 넘어간다. Reasoning Gym 설정에서는 라운드마다 후보가 하나이고 현재 하네스보다 점수가 높을 때만 남긴다 (03_self_improvement.md).
- held-out 문항 점수로 고른다: 다름. 고르는 데는 채점용 세트(Q^score)를 쓰고, held-out 세트(Q^eval)는 성능을 재는 데만 쓴다. held-out 점수로 고르는 방식은 논문이 실제로는 쓸 수 없는 선택 규칙(oracle)이라고 부른 것이다 (03_self_improvement.md).
- 큰 모델이 고정되어 있다: 다름. 크기가 다르다. 문제를 푸는 모델은 4B나 8B이고, 35B 모델은 지도 학습 초기화에 쓴 teacher일 뿐이다. 테스트 때는 제안 모델과 푸는 모델이 모두 고정이다 (03_self_improvement.md).
- 사람의 일이 채점 세트로 줄어든다: 미검증. 논문의 진술이 아니라 게시물 쪽의 해석이다. 논문 HTML 본문에는 human이라는 단어가 나오지 않는다 (03_self_improvement.md).
- 게시물이 빠뜨린 것: HotpotQA 단일 단계 결과는 처음 하네스 0.3900, 제안 평균 0.4105, 8개 중 oracle 최고 0.5399다. 수정 하나의 평균 이득은 작고, 이득의 대부분은 여러 후보 가운데 고르는 데서 나온다 (논문 수치, 03_self_improvement.md).

## 키트에 반영한 것
- 시험을 먼저 쓴다는 원칙이 되었다. `evals/cases.md`의 문항은 사용자의 교정과 확정에서 나오고(`changeling exam add`. 뒤에서 도는 세션이 보탤 때는 사용자의 말이 근거로 있어야 한다), 문제지가 봉인(`changeling exam seal`) 뒤에 도구를 거치지 않고 바뀌면 경고한다. 풀이 세션은 문제지를 읽지 못한다.

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 1장 중 1장을 열었다. 논문 형식으로 꾸민 독서 메모 그림이다.
- 피드 게시물이어서 영상과 받아쓰기가 없다.
- 1차 출처 원문은 이 카드를 쓰면서 다시 열지 않았다. 검증 항목은 조사 노트의 대조 기록을 옮긴 것이다.
