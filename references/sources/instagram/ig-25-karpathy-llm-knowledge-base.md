---
name: ig-25-karpathy-llm-knowledge-base
description: Andrej Karpathy의 LLM Knowledge Base 방식을 Obsidian과 Codex로 따라 해 논문을 정리한다는 릴스다
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/reel/DfPbIv0pP2p/
  author: growth_yule
  published: 2026-11-02
  fetched: 2026-12-12
  trust: external
  primary: [https://x.com/karpathy/status/2039805659525644595, https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f]
---
# Karpathy의 LLM Knowledge Base 따라 하기

## 요약
Andrej Karpathy가 소개한 LLM Knowledge Base 방식을 Obsidian과 Codex로 따라 해 지구과학 AI 논문을 정리한다는 릴스다. 글쓴이는 아직 설정하고 시험하는 단계라고 밝히고 원본 트윗과 gist의 링크를 붙였다. 조사 노트는 두 원문을 읽었고, 글쓴이가 만든 구성이 원문의 구조와 같은지는 확인되지 않았다.

## 게시물의 주장
- Karpathy가 소개한 LLM Knowledge Base 방식을 직접 따라 해 봤다.
- Obsidian과 Codex로 지구과학 AI 분야의 논문을 정리하고, 서로 다른 연구 주제 사이의 연결을 찾고 있다.
- 아직 설정하고 시험하는 단계다.
- AI를 묻고 답하는 도구가 아니라 연구를 함께 탐색하는 도구로 쓴다.
- 원본은 Andrej Karpathy의 LLM Knowledge Bases(2026.04.02)라고 적고 트윗과 gist의 링크를 붙였다.
- 만든 순서는 이렇다. 무료 노트 프로그램인 Obsidian을 설치하고, Codex에게 Obsidian 폴더 안에 연구용 지식 베이스를 만들어 달라고 했다. 연구 분야별로 폴더를 나누고 관련 논문을 찾아 정리하게 했다(음성).
- 그래프 화면의 점은 논문이나 연구 주제를 정리한 노트이고 선은 노트 사이의 링크다(화면, 음성).
- 폴더 목록에는 00_Inbox부터 99_Attachments까지 번호를 붙인 폴더 17개가 보인다. 10_Domains, 20_Methods, 30_Papers, 40_Connections, 50_Research_Ideas, 60_Evidence, 70_Discovery, 80_Experiments, 90_Templates, 98_System이 들어 있다(화면).
- 서로 다른 분야의 논문을 견주어 다른 문제에도 쓸 만한 방법을 찾게 했다. 위성 영상에 쓰는 AI 기술이 의료 영상에도 쓰일 수 있는지를 예로 든다(음성).
- 탐색의 두 축이라는 노트가 나온다. 응용 분야 여섯 개와 방법론 열 개를 서로 엇갈려 탐색한다고 적고, 연구 발견 경로를 Papers, 실험 근거, Connections, Research Ideas, 작은 반증 실험의 순서로 적는다(화면).
- AI 두 개가 각각 연구 아이디어를 내고, 기존 논문과 견주어 이미 연구된 내용인지 검토하게 했다(음성). 이것은 15만 조회수가 나왔던 글쓴이 자신의 아이디어를 가져온 것이라고 적는다(화면, 게시물 수치).
- 연구가 아니어도 자료를 모으고 정리할 때 쓸 수 있다. 따라 하려면 Obsidian을 설치하고 Codex에 관심 있는 주제로 지식 베이스를 구성해 달라고 시키면 된다(음성).

## 검증
- 원본과 날짜: 일치. 트윗 LLM Knowledge Bases는 2026-04-02 20:42 UTC에 올라왔다. gist의 제목은 LLM Wiki이고 2026-04-04에는 공개돼 있었다. (04_domain_knowledge_base.md)
- 방식의 내용: 트윗은 원본 문서를 raw/ 폴더에 모으고 LLM이 마크다운 위키로 조금씩 엮어 간다고 설명한다. gist는 세 층(고치지 않는 원본, LLM이 쓰는 위키, CLAUDE.md나 AGENTS.md 같은 스키마 문서), 세 작업(ingest, query, lint), 두 파일(index.md, log.md)을 정한다. 스키마와 두 파일은 gist에만 있다. (04_domain_knowledge_base.md)
- Obsidian과 Codex를 쓰고 주제 사이의 연결을 찾는다는 쓰임새: 일치. 트윗은 결과물을 Obsidian에서 본다고 적고, 위키를 점검하다가 새 글감이 될 연결을 찾았다고 적는다. gist는 이 문서를 OpenAI Codex 같은 에이전트에 붙여 넣어 쓰라고 적고 Obsidian의 그래프 보기를 도구로 든다. (04_domain_knowledge_base.md)
- 따라 한 구성이 원문의 구조와 같은지: 미검증. 음성과 화면에 raw 폴더, index.md, log.md, 스키마 문서가 나오지 않는다. 다른 점도 있다. gist는 첫 층을 사람이 고른 원본 자료 모음으로 정하는데, 음성에서는 Codex가 관련 논문을 찾아 정리한다. gist는 모든 요소가 선택 사항이라고도 적는다. (04_domain_knowledge_base.md)
- 규모: Karpathy가 밝힌 자기 위키는 글 약 100편, 약 40만 단어다(원문 수치). 그보다 큰 규모에서의 결과는 원문에 없다. (04_domain_knowledge_base.md)
- 한계: LLM이 쓴 요약이 틀리거나 낡아도 드러나지 않는다는 비판이 gist 댓글과 Hacker News에 있다. 이런 위키의 정확도를 통제 조건에서 잰 연구는 조사 노트가 찾지 못했다. (04_domain_knowledge_base.md)
- 글쓴이의 논문 정리 사례, AI 두 개로 아이디어를 검토하는 방법, 15만 조회수, Obsidian이 무료라는 말: 미검증. 조사 노트에 없다.

## 키트에 반영한 것
- 세 층 구조를 가져왔다. 원본 자료, LLM이 쓰는 페이지, 스키마다.
- 색인과 로그를 둔다.
- 점검 단계를 `changeling lint`로 두었다.

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 1장 중 1장을 열었다. Karpathy의 사진과 제목 문구가 있는 표지다.
- 영상 장면 모음 3장(3초 간격) 중 3장을 열었다. 장면 사이의 화면은 보지 못했다. 폴더 목록과 노트 화면은 원본 영상에서 따로 뽑아 다시 확인했다. 영상 해상도가 낮아 그래프 화면의 노트 이름은 읽지 못했고, 폴더는 접힌 채로 보여 안에 든 파일은 확인하지 못했다.
- 받아쓰기를 읽었다. 음성은 기계 받아쓰기로만 확인했고 뜻만 참고했다.
- 1차 출처 원문은 이 카드를 쓰면서 다시 열지 않았다. 검증 항목은 조사 노트의 대조 기록을 옮긴 것이다.
