---
name: ig-17-claude-code-batch
description: Claude Code의 /batch 명령과 worktree로 큰 변경을 병렬 작업자에게 나눠 맡기는 흐름을 여섯 단계로 정리한 게시물. 이를 Anthropic의 논문이라고 소개한다
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/p/DgT0MWNjO96/
  author: 0xsojalsec
  published: 2026-11-29
  fetched: 2026-12-12
  trust: external
  primary: [https://code.claude.com/docs/en/commands]
---
# Claude Code /batch와 worktree로 하는 병렬 작업

## 요약
저장소 전체에 걸친 마이그레이션 같은 큰 변경을 `/batch` 명령 하나로 시작해, 계획을 승인하면 작업자들이 각자의 worktree에서 병렬로 일하는 흐름을 여섯 단계로 정리한다. 게시물은 이것을 Anthropic의 논문이라고 소개한다. 조사 결과 명령의 동작은 Claude Code 공식 문서와 맞고, 출처는 논문이 아니라 문서다.

## 게시물의 주장
- 이것은 Anthropic의 논문이고, Anthropic 엔지니어들이 병렬 코딩 작업자들을 명령 하나 뒤에 두었다.
- `/batch`를 쓰면 Claude가 코드베이스를 조사하고 계획을 제안하며, 승인한 뒤에 병렬 작업자를 띄운다. 작업자마다 자기 worktree, 자기 파일, 자기 브랜치를 가진다.
- `/batch`는 5~30개 단위를 제안한다 (게시물 수치).
- 여섯 단계는 변경 범위 파악, 독립 작업 분리, 계획 승인, 편집 격리, 구현과 점검, 결과 검토다.
- 격리 단계에서는 환경마다 의존성, 로컬 설정, 서비스 포트를 따로 잡는다.
- 작업자는 테스트를 돌리고 PR을 열거나 일어난 일을 보고한다. worktree를 나눠도 합칠 때 충돌이 날 수 있으니 합친 결과를 검증한 뒤 머지한다.
- 시작 예는 `/batch migrate src/ from JavaScript to TypeScript`이고, 격리된 세션을 직접 띄우려면 `claude --worktree feature-auth`처럼 쓴다.

## 검증
- 출처의 종류: 다름. 논문이 아니다. 조사 노트가 대조한 1차 출처는 Claude Code 공식 문서의 명령 목록이다. 슬라이드 그림 아래에도 출처가 Claude Code 문서(commands, worktrees)이고 독립적으로 만든 시각 자료라고 적혀 있다 (05_work_process_harness.md).
- `/batch`의 동작: 일치. 코드베이스를 조사하고 작업을 5~30개의 독립 단위로 나눠 계획을 보여 준다. 승인하면 단위마다 백그라운드 서브에이전트 하나를 격리된 worktree에서 띄우고, 각 서브에이전트는 구현하고 테스트를 돌린 뒤 PR을 열거나 일어난 일을 보고한다. 2026-12-12에 읽은 문서 기준이다 (05_work_process_harness.md).
- `--worktree` 플래그: 일치. CLI 플래그 목록에 `--worktree` / `-w`가 있다 (01_claude_code_surface.md).
- 환경마다 의존성·설정·포트를 따로 잡는다는 단계, 합칠 때의 충돌 경고, 계획을 승인할 때 볼 항목: 미검증 (조사 노트에 기록 없음).
- 슬라이드 그림에 실린 구현 프롬프트: 미검증 (조사 노트에 기록 없음).

## 키트에 반영한 것
- 묶어 넣은 것은 없다. Claude Code에 들어 있는 기능을 그대로 쓴다.
- `work` 스킬에 큰 일은 따로 확인할 수 있는 단위로 나눠 하나씩 끝낸다고 적었다(가이드 부록 A).

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 1장 중 1장을 열었다. Claude와 Anthropic 로고가 붙은 안내서 형식의 그림으로, 흐름도와 구현 프롬프트가 실려 있다. 그림은 흐름을 보여 줄 뿐 실제로 코딩 에이전트를 띄운 것은 아니라는 고지가 아래에 있다.
- 피드 게시물이어서 영상과 받아쓰기가 없다.
- 1차 출처 원문은 이 카드를 쓰면서 다시 열지 않았다. 검증 항목은 조사 노트의 대조 기록을 옮긴 것이다.
