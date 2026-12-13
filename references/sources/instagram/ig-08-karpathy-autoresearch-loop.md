---
name: ig-08-karpathy-autoresearch-loop
description: Karpathy의 autoresearch 저장소를 소개하는 게시물. 파일 세 개와 숫자 하나로 에이전트가 밤새 실험을 되풀이하는 루프이고, 모델 학습 밖에서도 통한다고 주장한다
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/p/DfYeovSj46H/
  author: 0xsojalsec
  published: 2026-11-06
  fetched: 2026-12-12
  trust: external
  primary: [https://github.com/karpathy/autoresearch]
---
# Karpathy의 autoresearch 루프

## 요약
에이전트가 학습 코드 한 파일을 고치고, 5분 동안 학습시키고, 점수가 나아졌으면 남기고 아니면 되돌리는 일을 사람 없이 밤새 되풀이하는 저장소를 소개한다. 게시물은 이길 숫자 하나, 고칠 파일 하나, 고정된 실행 시간이라는 구조가 모델 학습 밖에서도 통한다고 주장한다. 조사 결과 저장소 설명은 맞지만, 사무 작업에는 이 루프가 기대는 채점기가 기본으로 없다.

## 게시물의 주장
- GitHub 별 98,844개, MIT 라이선스, NVIDIA GPU 한 대로 돈다 (게시물 수치).
- 실험 하나에 5분, 한 시간에 약 12번, 아침까지 약 100번이다 (게시물 수치).
- 에이전트에게는 멈춰서 계속할지 묻지 말라고 지시한다. 사람이 자고 있을 수 있어서다.
- 사람은 Python을 건드리지 않고 program.md만 고친다. Karpathy는 이 파일을 연구 조직의 코드라고 부른다.
- 지저분한 코드 20줄을 더해 얻은 작은 향상은 버리고, 같은 점수를 더 적은 코드로 내면 남긴다 (게시물 수치).
- 같은 루프를 Obsidian의 Zettelkasten에 걸면 Claude가 노트 연결을 유지해 준다.
- 슬라이드 그림: 2026년 3월에 공개됐고, 사람이 쓰는 program.md, 에이전트가 고치는 train.py, 잠긴 prepare.py로 이루어진다. 점수는 val_bpb이고, 낮아지지 않으면 git reset으로 되돌리며 결과를 results.tsv에 적는다. 10분을 넘긴 실행은 종료한다 (게시물 수치).

## 검증
- 저장소와 별 수: 저장소는 2026-03-06에 만들어졌고 2026-12-12 실측 별은 102,062개다. 게시물의 98,844개는 게시일(2026-11-06) 무렵의 값이라 대조할 수 없어 미검증이다 (조사 노트의 실측, 03_self_improvement.md).
- 파일 세 개: 일치. prepare.py는 고치지 않고, train.py는 에이전트가, program.md는 사람이 고친다 (03_self_improvement.md).
- 5분, 시간당 약 12번, 자는 동안 약 100번: 일치. 지표는 val_bpb이고 낮을수록 좋다 (03_self_improvement.md).
- 멈춰서 묻지 말라는 지시: 일치. program.md에 NEVER STOP 항목이 있다 (03_self_improvement.md).
- 단순함 기준: 일치. 지저분한 복잡성을 더하는 작은 향상은 가치가 없고, 무언가를 빼고도 결과가 같거나 나으면 좋은 결과라고 적혀 있다. 20줄이라는 숫자는 미검증이다 (03_self_improvement.md).
- program.md를 연구 조직의 코드라고 부른다는 말: 미검증. 조사 노트에 기록된 Karpathy의 표현은 아주 가벼운 skill이라는 것이다 (03_self_improvement.md).
- 캡션이 빠뜨린 것: program.md는 에이전트가 평가 코드(prepare.py의 evaluate_bpb)를 고치는 것을 금한다. 실행마다 results.tsv에 keep, discard, crash 가운데 하나로 기록하고, val_bpb가 같거나 나쁘면 git reset으로 되돌린다. README는 권한 확인을 모두 끄고 돌리라고 한다. 앞의 두 가지는 슬라이드 그림에는 나온다 (03_self_improvement.md).
- 모델 학습 밖에서도 통한다: 일부 일치. 이름이 같은 파생 저장소와 Obsidian 위키용 스킬이 있다. 그러나 노트 연결에는 val_bpb 같은 지표가 없고, 싸고 객관적이고 빠르며 에이전트가 손댈 수 없는 채점기는 사무 작업에 기본으로 없다는 것이 조사 노트의 판단이다 (03_self_improvement.md, 04_domain_knowledge_base.md).
- MIT 라이선스, NVIDIA GPU 한 대, 10분 초과 실행 종료: 미검증 (조사 노트에 기록 없음).

## 키트에 반영한 것
- 문제지를 봉인하고(`changeling exam seal`), 봉인 뒤에 도구를 거치지 않고 바뀌면 경고한다. 뒤에서 도는 세션은 문제지를 직접 고치지도 봉인하지도 못한다(`evals/`가 쓰기 금지다). 한 번에 하나만 바꾸고, 남기거나 되돌린다(`changeling lesson ... reverted`). 점수 이력은 `evals/history.tsv`에 남긴다.
- 시험은 뒤에서 저절로 본다(이레마다, 풀이와 채점을 다른 세션이 한다). 다만 고친 것의 효과는 고친 쪽이 아니라 시험 점수가 가리고, 확정은 사용자의 말이 있어야 한다. 채점기가 싸고 객관적이지 않은 사무 작업에서 루프가 스스로 "됐다"고 판정하지 않게 한 것이다.

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 1장 중 1장을 열었다. 논문 형식으로 꾸민 요약 그림이고, 아래쪽 끝이 잘려 마지막 문단은 다 보이지 않는다.
- 피드 게시물이어서 영상과 받아쓰기가 없다.
- 1차 출처 원문은 이 카드를 쓰면서 다시 열지 않았다. 검증 항목은 조사 노트의 대조 기록을 옮긴 것이다.
