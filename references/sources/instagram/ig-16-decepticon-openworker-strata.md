---
name: ig-16-decepticon-openworker-strata
description: 12월 둘째 주의 AI 오픈소스로 Decepticon(보안 점검 에이전트), OpenWorker(데스크톱 AI 비서), Strata(로컬 모델 실행)를 소개하는 캐러셀
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/p/Dgw1PUJEhb2/
  author: nu.ounce
  published: 2026-12-10
  fetched: 2026-12-12
  trust: external
  primary: [https://github.com/andrewyng/openworker, https://github.com/BitterSecurity/Decepticon, https://github.com/Niko1221/Strata]
---
# 주간 AI 오픈소스 세 개: Decepticon, OpenWorker, Strata

## 요약
한 주의 AI 오픈소스 세 개를 골라 저장소마다 한 장씩 소개하는 캐러셀이다. Decepticon은 공격 시나리오를 수행해 취약점을 찾는 에이전트, OpenWorker는 Slack에서 불러 일을 맡기는 데스크톱 비서, Strata는 낮은 사양의 컴퓨터에서 모델을 돌리게 하는 도구라고 한다. 조사 결과 OpenWorker는 README와 맞고, 나머지 둘은 저장소 설명만 확인되어 있다.

## 게시물의 주장
- Decepticon: 한국인 보안 연구자가 주도해 만들었고, 브라우저와 터미널을 직접 써서 공격 시나리오를 수행하고 취약점을 찾는다. 프로젝트가 공개한 XBOW 벤치마크에서 104개 과제 중 102개를 풀어 성공률 98.08%다 (게시물 수치).
- OpenWorker: Andrew Ng이 공개했고, Slack에서 불러 자료 조사, 회의록 정리, 반복 업무를 맡기는 데스크톱 AI 비서다.
- Strata: 6GB 그래픽카드나 메모리 16GB인 Mac에서도 일부 AI 모델을 직접 돌리게 해 준다 (게시물 수치).
- 슬라이드의 별 수: Decepticon 9.9천, OpenWorker 2.3만, Strata 5.9만이다 (게시물 수치).
- 슬라이드의 추가 설명: OpenWorker는 Mac과 Windows에서 돌고, 매주 반복되는 업무를 예약할 수 있으며, 클라우드 AI와 로컬 모델 가운데 고를 수 있다. Strata는 Windows, Linux, Mac에서 돌고 Claude Code나 Codex에 연결해 쓸 수 있다.

## 검증
- OpenWorker: 일치. Andrew Ng의 GitHub 계정에 있는 로컬 우선 데스크톱 앱이다. Slack에서 @OpenWorker를 부르면 작업이 데스크톱에서 돌고 답이 스레드로 돌아온다. 반복 작업 예약과 클라우드·로컬 모델 선택도 README에 있다. MIT, 오픈 베타이고 별은 23,258개다 (조사 노트의 실측, 07_tools_verification.md).
- 게시물이 빠뜨린 것(OpenWorker): 위험하고 되돌릴 수 없는 작업은 언제나 사람만 할 수 있게 막는다. 한 번의 승인이 상시 규칙으로, 다시 설정의 허용 목록으로 올라가는 단계 구조를 둔다. 사람 없이 도는 실행은 스스로 승인하지 못하고 요청이 수신함에 쌓인다 (07_tools_verification.md).
- Decepticon: 일치(저장소 설명 수준). 레드팀용 자율 해킹 에이전트이고 PurpleAILAB에서 BitterSecurity로 옮겨졌다. Apache-2.0이고 별은 11,145개다. XBOW 104개 중 102개(98.08%)와 한국인 연구자가 주도했다는 말은 미검증이다 (조사 노트의 실측, 07_tools_verification.md).
- Strata: 일치(저장소 설명 수준). 소비자용 하드웨어에서 큰 모델을 돌리는 추론 엔진이고 Intel, AMD, Nvidia, Apple 하드웨어를 지원한다고 적혀 있다. MIT이고 별은 61,043개다. 6GB와 16GB라는 조건은 미검증이다 (조사 노트의 실측, 07_tools_verification.md).
- 고른 기준: 세 저장소 모두 2026-12-12에 읽은 GitHub 주간 트렌딩 목록에 있다 (07_tools_verification.md). 슬라이드 하단에도 trending이라고 적혀 있다.
- Mac과 Windows 지원, Claude Code·Codex 연결 등 슬라이드의 나머지 세부: 미검증 (조사 노트에 기록 없음).

## 키트에 반영한 것
- OpenWorker의 자율성 단계 구조가 `auto_dream` 설정(auto / nudge / off)이 되었다.
- 나머지 둘은 키트의 범위 밖이다.

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 5장 중 5장을 열었다. 표지, 저장소 소개 세 장, 로고만 있는 마지막 장이다.
- 캐러셀 게시물이어서 영상과 받아쓰기가 없다.
- 1차 출처 원문은 이 카드를 쓰면서 다시 열지 않았다. 검증 항목은 조사 노트의 대조 기록을 옮긴 것이다.
