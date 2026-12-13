---
name: ig-06-language-models-need-sleep
description: 논문 Language Models Need Sleep의 arXiv 화면과 첫 쪽을 올린 게시물. 캡션에는 주장이 없고, 논문은 쌓인 단기 기억을 Sleep 단계에서 모델의 장기 지식으로 옮기자고 제안한다
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/p/Df0iLwpjY5I/
  author: scientists.ideas.sciences
  published: 2026-11-16
  fetched: 2026-12-12
  trust: external
  primary: [arXiv:2606.03979]
---
# Language Models Need Sleep 논문을 올린 게시물

## 요약
캡션은 프로필 링크를 보라는 한 줄뿐이고, 내용은 논문의 arXiv 화면과 첫 쪽을 찍은 이미지 두 장에 있다. 논문은 언어 모델이 새 정보를 받지 않는 Sleep 단계에 단기 기억을 정리해 장기 지식으로 옮기고, 스스로 만든 자료로 연습하게 하자고 제안한다. 조사 노트에 이 논문을 다룬 기록이 없어, 이미지에서 읽히는 내용만 옮겼다.

## 게시물의 주장
- 게시물 자체의 주장은 없다. 아래는 이미지에 보이는 논문 초록의 내용이다.
- 논문은 Language Models Need Sleep: Learning to Self-Modify and Consolidate Memories이고 arXiv:2606.03979다. 저자는 Ali Behrouz, Farnoosh Hashemi, Adel Javanmard, Vahab Mirrokni이고 소속은 Google Research와 Cornell University로 적혀 있다. 2026년 6월 2일에 제출됐고 7월 10일에 v2로 고쳐졌다.
- 기존 모델은 계속 학습하지 못하고, 컨텍스트 안에서 얻은 지식을 장기 파라미터로 옮기지 못한다고 본다.
- Sleep은 두 단계다. 첫째인 Memory Consolidation은 작은 자기 모델의 기억을 더 큰 네트워크로 증류하는 Knowledge Seeding으로 하고, 그 방법으로 on-policy distillation과 강화학습 기반 모방 학습을 합친 Generalized Distillation을 내놓는다.
- 둘째인 Dreaming은 모델이 강화학습으로 합성 데이터 커리큘럼을 만들어, 사람의 감독 없이 새 지식을 되풀이해 익히고 기존 능력을 다듬는 단계다.
- 장기 과제, 지속 학습, 지식 반영, few-shot 일반화 실험이 Sleep 단계의 중요성을 뒷받침한다고 적는다. 이미지에 보이는 범위에 수치는 없다.

## 검증
- 논문의 존재와 서지: 일치. 2026-12-13에 arXiv 초록 페이지(arxiv.org/abs/2606.03979)를 직접 열었다. 제목, 저자 네 명, 제출일 2026-06-02, v2 2026-07-10이 게시물 화면과 같다. 페이지는 이 연구의 한 판이 2025년 9월부터 OpenReview에 공개돼 있었다고 적는다. 소속(Google Research, Cornell University)은 초록 페이지에 없어 대조하지 못했다. (2026-12-13-verify/01_card_claims.md)
- Sleep의 두 단계: 일치. 초록이 "sleep consists of two stages: (1) Memory Consolidation: an upward distillation process, called Knowledge Seeding", "(2) Dreaming: a self-improvement phase, where the model uses RL to generate a curriculum of synthetic data", "without human supervision"라고 적는다.
- 실험 결과: 초록은 네 가지 실험이 "support the importance of the sleep stage"라고만 적고 수치를 싣지 않는다. 본문의 수치와 비교 대상은 읽지 않았다(미검증).
- 이 논문의 검증은 아니지만 관련된 기록: 조사 노트는 에이전트의 파일 기억을 정리하는 일(consolidation)에 대해, 조금씩 고치고 원본을 남기고 검토할 수 있을 때는 도움이 되고 LLM이 쌓인 기억을 통째로 다시 쓰면 해롭다고 정리했다. 근거로 든 ACE 논문에서는 18,282토큰이던 컨텍스트가 122토큰으로 다시 쓰인 뒤 정확도가 66.7에서 57.1로 내려갔다 (논문 수치, 02_agent_memory.md).

## 키트에 반영한 것
- 세션이 끝난 뒤 기억을 정리하는 `dream` 단계가 되었다. 조금씩 고치는 방식으로만 하고, 통째로 다시 쓰지 않는다.
- 가져온 것은 "쉬는 동안 단기 기억을 오래 가는 지식으로 옮긴다"는 구도뿐이다. 논문의 Sleep은 모델의 파라미터를 고치는 학습이고, 키트의 `dream`은 파일을 고치는 정리다.

## 확인한 범위
- 캡션 전문을 읽었다. 프로필 링크를 보라는 한 줄이다.
- 이미지 2장 중 2장을 열었다. 첫 장은 arXiv 초록 페이지의 윗부분과 그림, 둘째 장은 논문 첫 쪽(제목, 저자, 초록, 서론 앞부분)이다.
- 캐러셀 게시물이어서 영상과 받아쓰기가 없다.
- 프로필 링크의 내용과 논문 본문(PDF)은 보지 못했다. arXiv 초록 페이지는 2026-12-13에 직접 열어 제목, 저자, 날짜, 초록 원문을 읽었다.
