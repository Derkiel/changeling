---
name: ig-22-review-gate-company-brain
description: 에이전트의 결과물을 검토 관문에 통과시키고 배운 것을 마크다운 파일 모음인 회사 두뇌에 쌓는다는 운영 방식을 소개한 릴스다
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/reel/DgqfA4iBJbF/
  author: ai.native.founder
  published: 2026-12-07
  fetched: 2026-12-12
  trust: external
  primary: [https://addyosmani.com/blog/software-factories/]
---
# 검토 관문과 회사 두뇌

## 요약
에이전트가 만든 것은 운영에 내보내기 전에 검토 관문(review gate)을 거치게 한다는 글쓴이의 운영 방식이다. 통과하지 못한 일은 에이전트에게 돌아가고, 그 과정에서 배운 것은 마크다운 파일 모음인 회사 두뇌(company brain)에 쌓인다고 한다. 글쓴이의 경험담이고 캡션에는 수치도 출처도 없으며, 영상에 비친 도식은 스스로 예시용 모의라고 밝힌다.

## 게시물의 주장
- 에이전트의 결과물은 운영에 나가기 전에 검토 관문을 통과해야 한다.
- 관문에서는 테스트와 검사를 여러 개 돌린다. 실패하면 일이 에이전트에게 돌아가고 그 피드백으로 다음 작업이 나아진다.
- 이 과정이 회사 두뇌로 모인다. 회사 두뇌는 에이전트가 배운 것을 담은 마크다운 파일 모음이다.
- 기능을 하나 만들 때마다 두뇌가 늘어 다음 작업이 더 정확하고 빨라진다.
- 이 방식으로 비기술 업무와 기술 업무를 함께 자동화하고 있다고 한다.
- 영상은 노트북에 띄운 움직이는 도식을 찍은 것이다. 도식은 작업 대기열(WORK QUEUE), 하네스를 씌운 루프(HARNESSED LOOPS), review gate, Production, Company brain으로 이어지고 단계 이름은 context, act, verify, learn이다(화면).
- 도식은 관문에서 사람이 결정한다(a person decides)고 적고, 아래 상태 줄에도 사람이 승인했다는 문구가 지나간다(화면). 캡션과 음성은 테스트와 검사만 말해 강조점이 다르다.
- 도식의 숫자는 움직이는 값이다. 정지 화면에서는 31 shipped, 29 lessons이고 장면 모음의 마지막에서는 54 shipped, 57 lessons다. 도식 아래에는 실제 자료가 아닌 예시용 모의(ILLUSTRATIVE SIMULATION, NOT REAL DATA)라고 적혀 있다(화면, 게시물 수치).
- 도식에는 Osmani의 모델을 따랐다(AFTER OSMANI'S MODEL)는 표기와, Company brain과 learn 부분은 Osmani의 것이 아니라 그 글을 쓴 사람이 더했다는 표기가 있다(화면). 캡션은 이 출처를 말하지 않는다.
- 도식 위의 글에는 에이전트 하나가 루프로 일하는 것이 단위이고 그런 루프 여럿을 한꺼번에 돌리는 것이 소프트웨어 공장이라는 설명과, The harness, The factory, The learning loop라는 단계 제목이 보인다(화면).

## 검증
- 검토 관문과 회사 두뇌를 쓰는 운영 방식: 미검증. 글쓴이의 경험담이고 조사 노트는 이 게시물을 다루지 않았다.
- 작업이 점점 정확하고 빨라진다는 효과: 미검증. 게시물에 측정이 없고, 화면의 숫자는 도식이 스스로 모의 값이라고 밝힌다.
- 도식이 따랐다는 Osmani의 모델: 일치. Addy Osmani의 글 Software Factories, Light and Dark(2026-07-20)를 2026-12-13에 직접 열었다. 글은 "A loop is one agent doing a single job on repeat: gather context, take an action, check the result, and go again until some condition is met."라고 적고, "The only decision point here is the review gate."라고 적는다. 화면의 context, act, verify와 관문에서 사람이 결정한다는 표기가 여기서 왔다. (addyosmani.com/blog/software-factories, 2026-12-13-verify/01_card_claims.md)
- Company brain과 learn은 Osmani의 것이 아니라는 화면의 표기: 일치. 글 본문에 brain, learn, learning loop라는 말이 없다(직접 찾아봄).
- 도식을 그린 글: 미검증. Osmani의 모델에 Company brain과 learn을 더했다는 글은 찾지 못했다.
- 관련 사실: 별도의 검토 단계, 통과해야 넘어가는 관문, 교훈을 규칙으로 남기는 단계는 여러 하네스 프레임워크에 공통으로 나온다. 근거는 대부분 만든 쪽의 자기 보고다. (05_work_process_harness.md)
- 관련 사실: 회사 지식을 텍스트 문서 폴더로 두는 방식은 Allen Pike의 글에 나오고, 회사 두뇌라는 말은 Garry Tan의 강연 Every company should have a Brain에 나온다. 강연은 행사 페이지의 요약으로만 확인했다. (04_domain_knowledge_base.md)

## 키트에 반영한 것
- 두뇌는 마크다운 파일이 든 폴더다.
- 일은 전달하기 전에 검증한다.
- 실패는 교훈으로 되돌아온다(`retro`).

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 1장 중 1장을 열었다. 노트북 화면에 띄운 도식을 찍은 장면이고 일부가 제목에 가려 있다.
- 영상 장면 모음 3장(3초 간격) 중 3장을 열었다. 장면 사이의 화면은 보지 못했다. 화면을 비스듬히 찍어 도식의 작은 글자 일부는 읽지 못했다. 글자가 잘 보이는 장면 두 개는 원본 영상에서 따로 뽑아 확인했다.
- 받아쓰기를 읽었다. 음성은 기계 받아쓰기로만 확인했고 뜻만 참고했다.
- Osmani의 글은 2026-12-13에 직접 열어 인용한 문장이 있는지 확인했다. 그 밖의 관련 사실은 조사 노트의 기록을 옮긴 것이다.
