---
name: ig-28-five-tools-ponytail-unslop
description: Claude Code에 설치하라며 무료 플러그인 다섯 개(ponytail, unslop, Elephant-Goldfish Model, Agent Reach, Claude Code Setup)를 권하는 릴스다
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/reel/DgjctxGSxI8/
  author: beanie.owl
  published: 2026-12-05
  fetched: 2026-12-12
  trust: external
  primary: [https://github.com/DietrichGebert/ponytail, https://github.com/DietrichGebert/ponytail/blob/main/benchmarks/results/2026-10-07-agentic.md, https://github.com/heydamir/unslop, https://github.com/google/elephant-goldfish-model, https://arxiv.org/abs/2611.32668, https://github.com/Panniantong/Agent-Reach, https://github.com/anthropics/claude-plugins-official/tree/main/plugins/claude-code-setup]
---
# Claude Code 플러그인 다섯 개: ponytail부터 Claude Code Setup까지

## 요약
Claude Code를 쓴다면 설치하라며 무료 플러그인 다섯 개를 한 줄씩 소개하는 릴스다. 다섯 개 모두 실제로 있는 프로젝트이고, 같은 이름이 여럿인 unslop은 화면에 나온 저장소 주소로 heydamir/unslop임을 알 수 있다. 소개 문구에는 원문에 있는 한계와 위험이 빠져 있다.

## 게시물의 주장
- 다섯 개 모두 무료다. 영상에 담지 못한 것까지 25개를 정리본으로 준다고 한다.
- ponytail: 토큰을 절반 가까이 줄이고 정확도는 그대로다(게시물 수치).
- unslop: AI가 만든 티가 나는 앱을 디자이너가 만든 것처럼 바꾼다.
- Elephant-Goldfish Model(구글): 코드를 짜기 전에 설계부터 검증해 버그 많은 코드를 막는다. 구글 직원 수천 명이 매일 쓴다(음성).
- Agent Reach: 링크드인, 인스타그램, X, 레딧을 API 비용 없이 읽어 온다. 인터넷에 있는 것은 무엇이든 가져온다고도 말한다(음성).
- Claude Code Setup(Anthropic 공식): 프로젝트를 훑고 맞는 훅, 스킬, 서브에이전트, MCP만 추천한다.
- 이 플러그인들이 Claude를 10배 좋게 만든다(음성, 게시물 수치).
- ponytail 장면은 저장소 DietrichGebert/ponytail의 README에서 -53% code, -41% time, -26% cost, -45% tokens와 위험한 로직의 98%에 테스트가 붙는다는 줄을 띄우고 -45% tokens에 형광 표시를 한다. 절반 가까이라는 말은 이 값을 가리킨다(화면, 원문 수치).
- unslop 장면에는 저장소 heydamir/unslop이 나온다. README는 Claude Code, Codex, Google Antigravity에서 쓰는 스킬이라고 적고, 적용 전과 후의 대시보드 화면을 보여 준다(화면).
- Elephant-Goldfish Model 장면의 README는 Elephant가 프로젝트 맥락을 쥐고 명세를 쓰고, Goldfish가 앞선 대화 없이 초안과 참고 자료만 보고 검토하며, 절충과 승인은 사람이 한다고 적는다(화면).
- Agent Reach 장면은 저장소 Panniantong/Agent-Reach의 소개글과 플랫폼 표를 띄운다. 표에서 reddit과 linkedin은 optional, twitter와 facebook, instagram은 experimental이다(화면). 캡션과 음성은 이 등급을 말하지 않는다.
- Claude Code Setup 장면은 anthropics/claude-plugins-official의 설명을 띄운다. 코드베이스를 훑어 MCP Servers, Skills, Hooks, Subagents 범주마다 자동화를 한두 개씩 추천한다고 적혀 있다(화면).
- 나머지 플러그인을 말하는 장면에는 GitHub의 claude-code-plugin 토픽 화면이 나오고 ponytail(별 204k)과 claude-mem이 보인다(화면, 게시물 수치).

## 검증
- ponytail: 만든 사람의 수치와는 일치. 자체 벤치마크(2026-10-07, Opus 5.5, 과제 39개)에서 코드 줄 수 -53%, 시간 -41%, 비용 -26%, 출력 토큰 -45%였고 숨긴 검사 통과는 86/90, 86/90, 87/90으로 같은 수준이었다(원문 수치). 다만 토큰을 줄이는 도구가 아니라 코드를 덜 쓰게 하는 규칙 모음이다. 화면의 98%는 필요한 곳에 테스트를 둔 비율이 68%에서 오른 값이고, 같은 자료에서 테스트가 잡아낸 주입 버그는 77%에서 69%로 줄었으며, 독립 재현은 없다. 별은 2026-12-12에 209,871개였다(조사 노트의 실측). (07_tools_verification.md)
- unslop: 효과는 미검증. 조사 노트는 같은 이름의 저장소 셋 가운데 heydamir/unslop을 가장 가까운 것으로 보았고 화면의 주소가 이와 같다. 노트는 저장소 설명(AI가 만든 티가 나는 UI를 디자인된 화면으로 바꾸는 스킬)만 확인했고 README는 읽지 않았다. (07_tools_verification.md)
- Elephant-Goldfish Model: 일부 다름. 화면의 README 설명은 조사 노트가 읽은 내용과 같다. 다만 google 조직의 저장소이지만 README에 구글의 공식 지원 제품이 아니라고 적혀 있고 근거는 사례 하나다. 1인 저자의 프리프린트(arXiv 2611.32668)에서는 문서만 본 검토자가 빠진 결정의 62.4%를, 대화까지 본 검토자가 94.8%를 찾았고, 다섯 단계 검토는 9.03분으로 검토자 한 명의 1.81분보다 길었다(원문 수치). 직원 수천 명이 쓴다는 말은 미검증이다. (07_tools_verification.md)
- Agent Reach: 일치하지만 빠진 것이 있다. API 비용이 없는 까닭은 Chrome의 로그인 상태를 복사해 쓰기 때문이다. README는 X, Facebook, Instagram을 실험 단계로 분류하고 부계정으로 로그인하라고 권하며, 화면의 표도 같은 분류를 보여 준다. LinkedIn과 X의 약관은 스크레이핑과 봇 접근을 금지한다. (07_tools_verification.md, 08_security_governance.md)
- Claude Code Setup: 일치. Anthropic 공식 마켓플레이스의 `claude-code-setup` v1.0.1이다. 읽기 전용 스킬 하나가 프로젝트를 살펴 범주마다 자동화를 한두 개씩 추천하고, 화면의 설명도 같다. (07_tools_verification.md)
- claude-mem: 게시물은 이름만 보여 준다. 조사 노트는 세션 기록을 압축해 다음 세션에 넣어 주는 플러그인으로 따로 다뤘고, 토큰을 아낀다는 주장은 측정이 없어 철회됐다고 적는다. (07_tools_verification.md)
- 나머지 20개와 10배라는 말: 미검증. 정리본을 보지 못했고 게시물에 근거가 없다.

## 키트에 반영한 것
- ponytail은 함께 설치한다(가이드 14.5절). 2026-12-13에 쓰는 사람이 코드를 많이 보는 엔지니어라는 것을 알고, 코딩 저장소에만 쓰는 선택 항목에서 바꿨다. 넣지 않으려면 `sh install.sh --no-companions`를 쓴다.
- 잰 값(2026-12-13, sonnet, 작은 과제 5개를 2회씩): 새로 쓴 코드가 163줄에서 102줄로 37% 줄었고 숨긴 검사는 10/10으로 같았다. 출력 토큰은 6,902에서 6,886으로 그대로였고 입력 토큰은 33% 늘었다. 게시물의 "토큰 절반"은 이 크기의 과제에서 재현되지 않았다(`research/2026-12-13-code/01_codemap_ponytail_measured.md` 5절).
- 나머지 도구는 가이드에 넣지 않았다. Agent Reach는 제외했다. 로그인된 브라우저 세션을 다시 쓰는 방식이라 사이트 약관을 어길 위험이 있다(가이드 부록 B).

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 1장 중 1장을 열었다. 깃허브 플러그인 25개라는 제목이 있는 표지다.
- 영상 장면 모음 2장(3초 간격) 중 2장을 열었다. 장면 사이의 화면은 다 보지 못했다. 저장소 화면의 글자는 원본 영상에서 장면을 따로 뽑아 확인했다. unslop의 저장소 화면은 장면 모음에 없어 12초에서 19초 구간을 1초 간격으로 뽑아 찾았다.
- 받아쓰기를 읽었다. 음성은 기계 받아쓰기로만 확인했고 뜻만 참고했다. 받아쓰기는 도구 이름을 틀리게 적는다.
- 25개 정리본은 열지 않았다.
- 1차 출처 원문은 이 카드를 쓰면서 다시 열지 않았다. 검증 항목은 조사 노트의 대조 기록을 옮긴 것이다.
