---
name: ig-23-anthropic-knowledge-wiki
description: Anthropic이 공개한 Knowledge Wiki 예제를 소개한 릴스로, 위키를 쓴 작은 모델이 원본을 검색하는 큰 모델에 가까운 점수를 냈다고 전한다
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/reel/DgzsFBqOtEP/
  author: youtubejocoding
  published: 2026-12-11
  fetched: 2026-12-12
  trust: external
  primary: [https://github.com/anthropics/claude-quickstarts/tree/main/managed-agents/knowledge-wiki, https://github.com/anthropics/claude-quickstarts/commit/40a7a1446523254f5ec0f3fa6aa873162a1dbbb2]
---
# Anthropic의 Knowledge Wiki 예제

## 요약
Anthropic이 공개한 Knowledge Wiki를 소개한 릴스다. 문서 묶음을 미리 위키로 정리해 두면 작은 모델도 원본을 검색하는 큰 모델에 가까운 점수로 답한다는 내용이다. 조사 노트는 이것이 anthropics/claude-quickstarts의 managed-agents/knowledge-wiki 예제임을 확인했고, 12월에 새로 나온 것은 아니다.

## 게시물의 주장
- Anthropic이 지식 위키를 공식 오픈소스로 공개했다. 캡션은 LLM 성능을 높여 주는 오픈소스라고만 적는다.
- 저장소 링크를 AI에게 주면 AI가 이해해서 지식 베이스를 만들어 줄 수 있다(음성). 이 말을 할 때 화면에는 저장소 주소 github.com/anthropics/claude-quickstarts/tree/main/managed-agents/knowledge-wiki가 떠 있다(화면).
- 위키를 쓴 Haiku가 원본 문서를 검색하는 Sonnet과 1점 이내의 점수를 냈다. 화면에 띄운 번역문과 음성이 같은 값을 말한다(화면, 음성, 게시물 수치).
- 도표에는 위키로 답한 Claude Haiku 5.5가 91.9 ± 0.7, 원본 문서를 검색한 Claude Sonnet 5.5가 92.8 ± 0.5로 적혀 있고 출처는 github.com이라고 표시한다(화면, 게시물이 띄운 도표의 수치).
- 고정된 매뉴얼을 이렇게 정리해 두면 토큰을 아끼고 성능도 높일 수 있다. 화면의 번역문은 거의 변하지 않는 문서에 반복해서 묻는 경우에 더 싼 모델이 답하게 하라고 적는다(화면).
- 화면에는 AI Builder Club 계정의 X 게시물을 번역한 글이 나온다. 문서를 한 번 읽어 연결된 마크다운 페이지로 만들고, 문서끼리 어긋나면 그 충돌을 기록하며, 답할 때는 원본 파일을 건너뛴다고 적혀 있다(화면). 답 하나의 비용을 적은 줄은 화면 끝에서 잘려 값을 읽지 못했다.
- 저장소 화면에는 knowledge-wiki 폴더의 마지막 변경이 지난달(last month), example_data 폴더가 4개월 전(4 months ago)이라고 나온다(화면).
- 위키를 만드는 단계의 도식(1. Build the wiki)이 나온다. extractors, resolver, analyzers, organizer 네 에이전트가 차례로 일하고, lead agent는 작업 흐름을 쓰고 시작시킬 뿐 문서를 읽지 않으며, 위키는 memory store에 연결된 파일로 쌓이고 `_index.md`를 먼저 읽는다고 적혀 있다(화면).

## 검증
- 프로젝트의 정체: 일치. anthropics/claude-quickstarts의 managed-agents/knowledge-wiki다. 조사 노트는 같은 영상의 유튜브판 자막으로 확인했고, 화면에 나오는 저장소 경로와 주소도 같다. (07_tools_verification.md)
- 공개 시점: 다름. 2026-08-03에 처음 올라왔고 2026-11-06에 다시 만들어졌다. 게시물이 올라온 12월의 새 공개가 아니다. 화면의 저장소 목록에 보이는 지난달, 4개월 전이라는 표시도 이 날짜와 맞는다. (07_tools_verification.md)
- 점수: 일치. README는 위키로 답하는 작은 모델이 원본을 검색하는 큰 모델과 1점 이내(within a point)이고 답 하나의 값은 약 15분의 1이라고 적는다(원문 수치). 조사 노트는 유튜브 자동 자막에서 약 1.2로 읽고 README와 맞지 않는다고 적었는데, 화면의 번역문에는 1점 이내라고 적혀 있다. (07_tools_verification.md)
- 도표의 91.9와 92.8: 미검증. 조사 노트에 이 값이 없다. 두 값의 차이는 0.9점이라 README의 1점 이내와 어긋나지 않는다. 노트는 첫 커밋이 공개되지 않은 내부 실행의 정밀한 점수를 비율과 방향성 표현으로 바꿨다고 적는다. (07_tools_verification.md)
- 수치의 성격: README의 품질 수치는 공개되지 않은 내부 벤치마크에서 나온 방향성 수치다. 기록된 실행은 읽는 에이전트에 Haiku 5.5, lead agent와 기준선에 Sonnet 5.5를 썼다. (07_tools_verification.md)
- 도식의 네 에이전트: 일치. README는 extractor가 문서 묶음을 읽고, resolver가 빈 곳을 메우고, analyzers가 적힌 내용을 문서와 대조하고, organizer가 위키 전체를 정리한다고 적는다. lead agent가 문서를 읽지 않는다는 점과 `_index.md`를 먼저 읽는다는 점은 조사 노트에 없다. (07_tools_verification.md)
- 거의 변하지 않는 문서에 쓰라는 권고: 일치. README는 에이전트가 반복해서 묻는, 천천히 바뀌는 문서 묶음에 맞는다고 적는다. (07_tools_verification.md)
- LLM 성능을 높인다는 표현: 다름. 모델이 좋아진다는 뜻이 아니라 고정된 문서 묶음에서 비용 대비 검색 품질이 좋아진다는 뜻이다(조사 노트의 해석). (07_tools_verification.md)
- 게시물이 말하지 않는 조건: Managed Agents(베타)와 Claude API 자격 증명이 필요한 종량제다. 기본 구성의 실행은 23분, 약 $16였고, 가장 붐비는 페이지에서는 줄의 약 5%가 덮어쓰기로 내용을 잃는다(원문 수치). (07_tools_verification.md)
- 저장소 링크를 AI에게 주면 만들어 준다는 설명: 미검증. 조사 노트에 없다.

## 키트에 반영한 것
- `learn-domain`의 절차(뽑기, 맞추기, 정리하기)를 이 예제에서 가져왔다.
- 색인 파일을 먼저 읽기, 줄마다 출처 붙이기, `CONFLICT:` 표시, 두뇌 루트의 `SKILL.md`를 가져왔다.
- 원래 예제는 종량제 API가 필요해서 로컬 파일로 다시 만들었다.

## 확인한 범위
- 캡션 전문을 읽었다. 한 줄뿐이다.
- 이미지 1장 중 1장을 열었다. 1차 출처가 아니라 X 게시물을 번역한 화면이다.
- 영상 장면 모음 2장(3초 간격) 중 2장을 열었다. 장면 사이의 화면은 보지 못했다. 도식과 번역문의 글자는 원본 영상의 같은 장면 두 개를 따로 뽑아 확인했다. 번역문은 화면 양옆이 잘려 일부 줄만 읽었다.
- 받아쓰기를 읽었다. 음성은 기계 받아쓰기로만 확인했고 뜻만 참고했다. 받아쓰기는 고유명사를 틀리게 적는다.
- 1차 출처 원문은 이 카드를 쓰면서 다시 열지 않았다. 검증 항목은 조사 노트의 대조 기록을 옮긴 것이다.
