---
name: ig-04-code-execution-with-mcp
description: Anthropic의 Code execution with MCP 글을 여섯 부분으로 요약한 게시물. 도구를 직접 호출하지 않고 코드를 쓰게 하면 도구 컨텍스트가 150,000토큰에서 2,000토큰으로 준다고 주장한다
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/p/DgCsq5BjDFJ/
  author: 0xsojalsec
  published: 2026-11-22
  fetched: 2026-12-12
  trust: external
  primary: [https://www.anthropic.com/engineering/code-execution-with-mcp]
---
# Code execution with MCP 요약

## 요약
에이전트가 MCP 도구 정의를 전부 컨텍스트에 올리지 않고, 도구를 파일로 두어 필요한 것만 열고 코드로 호출하게 하는 방식을 설명한다. Anthropic 글의 예시 수치를 앞세워 여섯 부분으로 나누고, 이를 세팅한다는 프롬프트를 함께 싣는다. 조사 결과 앞의 수치와 두 부분은 원문과 맞고, 나머지 세 부분은 대조 기록이 없다.

## 게시물의 주장
- 도구 컨텍스트가 150,000토큰에서 2,000토큰으로 줄었고 시간과 비용이 98.7% 절감됐다. 도구와 과제는 같았고 모델도 바꾸지 않았다 (게시물 수치).
- MCP 도구마다 `./servers` 아래의 .ts 파일이 되고, 에이전트는 폴더 목록을 본 뒤 필요한 파일만 연다.
- 10,000행 시트를 샌드박스에서 걸러 모델에는 5행만 보인다 (게시물 수치).
- Slack에서 배포 완료를 기다리는 폴링은 while 루프로 돌아, 확인할 때마다 모델을 거치지 않는다.
- 이메일과 전화번호는 모델이 보기 전에 `[EMAIL_1]`, `[PHONE_1]` 같은 토큰으로 바뀌고, 실제 값은 Salesforce에 그대로 들어간다.
- 동작한 코드는 `./skills`에 SKILL.md와 함께 저장되어 에이전트의 도구 모음이 된다.
- 여섯 부분을 프롬프트 하나에 담았고, Claude Code에 넣으면 이 방식이 세팅된다.

## 검증
- 출처: Anthropic Engineering 글 Code execution with MCP: Building more efficient agents(2025-11-04)다. 조사 시점에 12개월이 넘은 글이다 (05_work_process_harness.md).
- 150,000토큰에서 2,000토큰, 98.7%: 일치. 다만 원문의 예시 하나(필요한 도구 파일만 읽는 경우)에 붙은 수치이고 측정 방법은 나와 있지 않다 (05_work_process_harness.md).
- 도구를 파일로 둔다: 일치. 연결된 MCP 서버의 도구를 파일 트리로 만든다고 쓰며 `servers/google-drive/getDocument.ts`를 예로 든다 (05_work_process_harness.md).
- 동작한 코드를 SKILL.md와 함께 저장한다: 일치 (05_work_process_harness.md).
- 10,000행을 5행으로 거르기, Slack 폴링 루프, 개인정보 토큰화: 미검증 (조사 노트에 기록 없음).
- 모델을 바꾸지 않았다는 말, 세팅 프롬프트: 미검증 (조사 노트에 기록 없음).

## 키트에 반영한 것
- 결과가 정해져 있는 결정적 작업은 산문 지시가 아니라 CLI 하나(`changeling`)로 처리한다.
- 세부 내용은 필요할 때 불러온다.
- 스킬 목록이 차지하는 예산을 잰다(`changeling skills`).

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 1장 중 1장을 열었다. 논문 형식으로 꾸민 요약 그림이고, 아래쪽이 잘려 프롬프트 전체는 보이지 않는다.
- 피드 게시물이어서 영상과 받아쓰기가 없다.
- 1차 출처 원문은 이 카드를 쓰면서 다시 열지 않았다. 검증 항목은 조사 노트의 대조 기록을 옮긴 것이다.
