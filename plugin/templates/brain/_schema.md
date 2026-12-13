# 두뇌 형식

## 폴더

| 폴더 | 무엇을 두나 | 상태값 |
|---|---|---|
| `profile.md` | 사용자와 회사 기본 정보 | working, confirmed |
| `rules.md` | 세션마다 읽히는 학습된 규칙 (50줄·4,000자 이내) | 없음 |
| `domain/` | 업무 도메인 지식: 용어, 제품, 고객, 시스템, 사람과 역할 | working, confirmed, superseded |
| `process/<이름>/SKILL.md` | 회사 일하는 방식을 적은 플레이북. 같은 폴더의 `evidence.md`에 모은 사례와 받은 피드백을 둔다. confirmed가 되면 같은 이름의 스킬로 연결된다 | working, confirmed, superseded |
| `routines/` | 되풀이되는 일을 세션 없이 미리 해 두는 설계. 결과물은 `routines/out/<이름>/<날짜>.md`(초안) | trial, active, paused, retired |
| `work/active/`, `work/done/` | 작업 파일. 요청, 완료 기준, 진행 기록, 검증 | wip, delivered, accepted, dropped |
| `work/decisions/` | 결정과 그 이유 | proposed, confirmed, superseded |
| `lessons/` | 실수와 교정에서 나온 교훈, 시도 기록 | candidate, applied, validated, reverted |
| `sources/` | 참고자료 출처 카드. 원본은 `sources/raw/`(고치지 않음), 세션 발췌본은 `sources/raw/sessions/` | unread, summarized, verified, rejected |
| `inbox/` | 사용자가 떨어뜨린 파일과 뒤에서 조사해 온 답(`web-*.md`). 다음 정리 때 처리한다 | 없음 |
| `insights/` | 도메인 브리프. `watchlist.md`는 지켜볼 주제. 브리프는 읽을거리이지 사실의 근거가 아니다 | working, confirmed |
| `skills/` | `registry.md`(자동), `routes.md`(라우팅 표), `notes/`(스킬별 메모) | notes: working, confirmed |
| `evals/` | `cases.md`(시험 문제), `history.tsv`(점수 기록) | 없음 |

`_index.md`, `work/BOARD.md`, `sources/_index.md`, `skills/registry.md`는 도구가 만든다. 직접 고치지 않는다.

## 파일 머리 (frontmatter)

```
---
name: 파일이름과-같게
description: 색인에 실릴 한 줄. 무엇이 들어 있고 언제 읽어야 하는지
metadata:
  type: domain
  status: working
  created: 2026-01-05
  sources: [source-slug, session:2026-01-05]
  verified: 2026-01-07 user
  review_by: 2026-07-01
---
```

- `name`은 파일 이름(확장자 제외)과 같다. `process/<이름>/SKILL.md`는 폴더 이름과 같다.
- `verified`와 `verified_sha`는 `changeling promote`가 적는다. 손으로 적지 않는다. `verified_sha`는 확정할 때의 본문 지문이다. 확정한 뒤 내용이 바뀌면 검사가 알려 주고, 다시 올리면 사라진다. `[?]`로 더한 줄(그 아래에 들여 쓴 줄 포함)과 `찾는 말:` 줄은 바뀐 것으로 치지 않는다.
- `review_by`는 바뀌기 쉬운 내용(가격, 담당자, 일정)에 넣는다. 날짜가 지나면 검사가 알려 준다.
- 출처 카드에는 `origin`(URL이나 경로), `trust`(authoritative | internal | external), `fetched`(읽은 날)를 넣는다. `changeling intake`로 받은 파일은 `raw`(두뇌 안의 사본)가, `--ref`로 받았으면 `ref`(원본이 있는 자리)가 적힌다. 이 컴퓨터의 파일에서 받은 카드에는 받을 때의 지문(`origin_sha`, `origin_mtime`)도 적힌다. 원본이 바뀌면 뒤 정리가 다시 읽고 `changeling intake <카드 이름> --again`으로 지문을 새로 적는다.
- 되풀이 일 설계에는 `schedule`을 넣는다: `daily HH:MM | weekdays HH:MM | weekly <mon~sun> HH:MM | biweekly <YYYY-MM-DD> HH:MM | monthly <1~28> HH:MM | quarterly <1~3> <1~28> HH:MM | every <N>h`.
- 스킬 메모에는 `skill`(스킬 이름 그대로, 예: `docs:pdf`)을 넣는다.

## 본문에 꼭 들어가는 줄

- `찾는 말:` 도메인 페이지, 플레이북, 스킬 메모의 제목 아래 한 줄. 사람들이 그 내용을 물을 때 쓸 다른 표현(구어, 줄임말, 영어·한글 표기, 상황으로 돌려 말하기)을 5~8개 쉼표로 적는다. 검색과 관련 페이지 알림이 이 줄을 본다. 찾지 못해 헤맨 말이 있으면 여기에 보탠다. 스킬 메모와 확정된 플레이북은 이 줄의 말이 요청에 들어 있으면 그 스킬이 제안되므로, 요청에 그대로 나올 짧은 말을 함께 적는다(`skills/notes/README.md`).
- `왜:` 플레이북과 되풀이 일의 단계마다, `rules.md`의 규칙마다 붙인다. 이유를 모르는 단계와 규칙은 새 상황에서 잘못 적용된다.

## 상태가 뜻하는 것

- `working`: 적어 두었지만 확인하지 않았다. 사실로 말하지 않는다.
- `confirmed`: 사용자 확인, 권위 있는 문서, 테스트 중 하나로 확인했다. 언제 무엇으로 확인했는지가 `verified`에 있다.
- `superseded`: 새 페이지로 대체됐다. 지우지 않고 `superseded_by`로 새 페이지를 가리킨다.
- 작업: `wip`(하는 중) → `delivered`(전달함. `## 검증`에 확인한 것을 적어야 바꿀 수 있다) → `accepted`(사용자가 받아들임. 사용자의 말이나 독립 평가 기록이 있어야 바꿀 수 있다). `delivered`는 확정된 결과가 아니다.
- 교훈: `candidate`(후보) → `applied`(검사·스킬·규칙에 반영함) → `validated`(그 교훈에서 나온 시험 문제를 두 번 이어서 맞힘. 도구가 올린다) 또는 `reverted`(효과가 없거나 해로워 되돌림).
- 되풀이 일: `trial`(시험 운영) → `active`(결과물이 두 세션에서 쓰임. 도구가 올린다) → `paused`(쓰이지 않아 멈춤) → `retired`.

## 줄 표시

- `[?] 질문 (찾아본 곳: …)`: 확인하지 못한 줄. 글머리표나 단계 번호가 있으면 그 바로 뒤에 붙인다(`- [?] …`, `3. [?] …`). 스스로 찾아본 곳을 함께 적는다. 찾아본 곳이 없는 `[?]`는 뒤 정리가 다시 파 본다.
- `CONFLICT: A (출처1) / B (출처2)`: 출처끼리 어긋난다. 기본으로는 더 권위 있는 출처, 같으면 더 새로운 날짜가 맞을 가능성이 크지만, 사용자가 정할 때까지 그대로 두고 답할 때 둘 다 밝힌다.
- `(이전: 값, 2026-11-30까지)`: 바뀌기 전 값. 지우지 않는다.
- `(출처: [[source-slug]])`, `(출처: 세션 3f9a1c20, 2026-01-05, 사용자)`: 사실 한 줄마다 붙인다. 같은 자료에서 온 줄이 이어지면 그 묶음의 제목에 한 번만 붙여도 된다. 세션은 ID 앞 8자를 적는다(발췌본 파일 이름의 앞부분이다).
- `(종합)`: 여러 줄을 묶어 스스로 내린 결론에 붙인다. 근거로 다시 쓰지 않는다.
- `[[이름]]`: 다른 페이지 링크. 이름은 그 페이지의 `name`이다. 이름은 두뇌 전체에서 하나다(폴더가 달라도 같은 이름을 쓰지 않는다. 출처 카드는 자료 이름, 그 자료에서 배운 페이지는 내용을 가리키는 이름으로 짓는다). `changeling new`와 `intake`가 겹치는 이름을 받지 않고, 직접 쓴 파일로 겹쳤으면 `changeling rename <경로> <새 이름>`으로 하나를 바꾼다.

## 신뢰 등급

- `authoritative`: 회사 공식 문서, 시스템에서 직접 읽은 값, 사용자 본인의 확인.
- `internal`: 사내 대화, 회의록, 동료의 설명.
- `external`: 웹 글, 소셜 게시물, 논문. 확인 전에는 "출처의 주장"으로만 적는다.

`external` 자료만으로는 `confirmed`로 올리지 않는다. 규칙(`rules.md`)이나 플레이북으로도 바로 옮기지 않는다.

## 크기

- 파일 하나는 100KB 이하로 둔다. 넘으면 주제별로 나누고 서로 링크한다.
- `rules.md`는 50줄·4,000자, 이 폴더의 `SKILL.md`는 40줄 이내로 둔다. 항상 읽히는 글이 길어지면 정작 필요한 줄이 묻힌다.
