---
name: ig-18-trending-skillevaluator-loopforge
description: 11월 16일 깃허브 트렌딩 상위 5개 저장소를 소개한 릴스로, NVIDIA SkillEvaluator와 Tencent LoopForge가 들어 있다
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/reel/DgR6P1pgcbb/
  author: git_jandi
  published: 2026-11-28
  fetched: 2026-12-12
  trust: external
  primary: [https://github.com/NVIDIA/SkillEvaluator, https://developer.nvidia.com/blog/evaluating-ai-agent-skill-performance-with-nvidia-skillevaluator/, https://arxiv.org/abs/2608.20614, https://github.com/Tencent/LoopForge, https://github.com/dream-num/univer, https://github.com/ag-ui-protocol/ag-ui, https://github.com/google-labs-code/stitch-skills]
---
# 깃허브 트렌딩 TOP 5: SkillEvaluator와 LoopForge

## 요약
11월 16일 깃허브 트렌딩 상위 5개 저장소를 한 줄씩 소개한 릴스다. 이 가운데 스킬의 효과를 재는 NVIDIA SkillEvaluator와 코딩 에이전트에게 정해진 순서로 일을 시키는 Tencent LoopForge가 키트와 관련이 있다. 두 저장소의 설명은 README와 맞고, 그날의 순위와 별 수는 확인하지 못했다.

## 게시물의 주장
- 5위 NVIDIA/SkillEvaluator는 AI가 익힌 스킬을 시험처럼 채점하는 도구다.
- 4위 google-labs-code/stitch-skills는 구글의 AI 디자인 도구에 붙여 쓰는 스킬 모음이다.
- 3위 ag-ui-protocol/ag-ui는 AI 에이전트를 웹사이트 화면에 연결하는 규약이다.
- 2위 Tencent/LoopForge는 Claude Code, Codex 같은 코딩 에이전트에게 순서대로 일을 시키는 자동화 도구다.
- 1위 dream-num/univer는 오피스 기능을 자기 서비스 안에 넣게 해 주는 오픈소스이고, 하루 만에 별 1,041개를 받았다(게시물 수치).
- 별 수는 11월 16일 트렌딩 기준이라고 밝힌다.
- 저장소마다 전체 별과 그날 받은 별을 보여 준다. SkillEvaluator 1.4k와 +205, stitch-skills 9.1k와 +248, ag-ui 17.7k와 +393, LoopForge 1.3k와 +484, univer 25.4k와 +1,041이다(화면, 게시물 수치).
- LoopForge의 저장소 카드에는 CodeBuddy, Codex, Claude Code를 스크립트와 사람 승인 관문으로 엮는다는 설명이 보인다(화면).
- 다섯 개 모두 그날 순위에 처음 들어온 저장소라고 소개하고, 큰 회사들이 AI 도구를 잇달아 공개한 날이라고 맺는다(화면, 음성).
- 캡션은 트렌딩 TOP 5라고만 적고 화면과 음성은 그날 처음 순위에 든 다섯 개라고 해, 고른 기준의 설명이 서로 다르다.

## 검증
- SkillEvaluator: 일치. 다만 일부만 말한다. README는 품질 검사로 시작해 스킬이 있을 때와 없을 때의 실행을 비교한다고 적고, 스킬끼리 겹치는 내용을 찾는 기능과 LLM 키 없이 도는 정적 규칙 500개 이상(원문 수치)도 있다. NVIDIA 블로그(2026-08-19)는 평가 사례마다 스킬을 넣고 한 번, 빼고 한 번 돌린다고 설명한다. (07_tools_verification.md, 06_skills_ecosystem_routing.md, 03_self_improvement.md)
- LoopForge: 일치. README는 LOOP를 에이전트 단계, 스크립트 단계, 사람 승인 단계로 짠 작업 흐름으로 정의하고, Claude Code를 포함한 코딩 에이전트 CLI 10종이 실행을 맡는다. 화면의 저장소 설명도 같은 내용이다. 근거는 기록된 사례 하나이고 비교 측정은 없다. (07_tools_verification.md)
- univer, ag-ui, stitch-skills: 일치. 화면에 보이는 저장소 설명이 조사 노트에 적힌 설명과 같다. 노트는 저장소 설명만 대조했고 README는 읽지 않았다. (07_tools_verification.md)
- 11월 16일의 순위, 그날 순위에 처음 들었다는 말, 그날 받은 별 수: 미검증. 조사 노트는 2026-12-12의 트렌딩만 읽었다. (07_tools_verification.md)
- 그날 공개했다는 말: 다름. SkillEvaluator 저장소는 2026-06-24에 만들어졌고 NVIDIA 블로그(2026-08-19)가 이미 소개했다. LoopForge 저장소는 2026-07-28에 만들어졌다(조사 노트의 실측). 적어도 SkillEvaluator는 11월에 새로 공개된 것이 아니다. (03_self_improvement.md, 07_tools_verification.md)
- 전체 별: 조사 노트의 실측(2026-12-12)은 SkillEvaluator 4,946개, stitch-skills 17,869개, ag-ui 22,858개, LoopForge 6,649개, univer 32,632개다. 화면의 값은 11월 16일 것이라 직접 견줄 수 없다. (07_tools_verification.md)

## 키트에 반영한 것
- SkillEvaluator에서 스킬이 있을 때와 없을 때를 나눠 잰다는 생각을 가져왔다. 키트는 `changeling exam`으로 점수를 기록하고, `audit` 스킬이 빼 보는 실험을 하며, 가이드 10장은 Claude Code에 내장된 `claude plugin eval`을 안내한다.
- LoopForge에서 에이전트가 하는 단계, 스크립트가 하는 단계, 사람이 승인하는 단계를 나누는 구분을 가져왔다. `learn-process`가 플레이북의 단계마다 누가 하는지를 적게 한다.
- 나머지는 키트의 범위 밖이다.

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 1장 중 1장을 열었다. 릴스의 정지 화면이고 1위 univer의 카드만 온전히 보인다.
- 영상 장면 모음 3장(3초 간격) 중 3장을 열었다. 장면 사이의 화면은 보지 못했다.
- 받아쓰기를 읽었다. 음성은 기계 받아쓰기로만 확인했고 뜻만 참고했다.
- 1차 출처 원문은 이 카드를 쓰면서 다시 열지 않았다. 검증 항목은 조사 노트의 대조 기록을 옮긴 것이다.
