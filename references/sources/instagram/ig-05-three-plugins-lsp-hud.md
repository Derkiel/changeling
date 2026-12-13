---
name: ig-05-three-plugins-lsp-hud
description: Claude Code로 코딩하는 개발자에게 플러그인 세 개를 권하는 릴스. LSP 플러그인과 claude-hud는 이름을 밝히고, 답변 토큰을 절반 넘게 줄인다는 셋째는 이름을 밝히지 않는다
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/reel/DgzS5AzB8gt/
  author: creative_of_coding
  published: 2026-12-11
  fetched: 2026-12-12
  trust: external
  primary: [https://code.claude.com/docs/en/plugins/code-intelligence.md, https://github.com/jarrodwatts/claude-hud]
---
# Claude Code 플러그인 세 개: LSP, claude-hud, 이름을 밝히지 않은 하나

## 요약
Claude Code에 코딩을 시키면 에러가 나서 여러 번 다시 시키게 되는 까닭을 Claude가 에디터의 빨간 줄을 보지 못해서라고 설명하고, 플러그인 세 개를 권한다. 둘은 이름을 밝히고, 셋째는 답변 토큰을 절반 넘게 줄인다고만 한 뒤 이름과 설치법은 댓글을 단 사람에게 DM으로 보낸다고 한다. 조사 결과 앞의 둘은 공식 문서와 README의 설명과 맞고, 셋째는 화면에서도 이름이 가려져 있어 확인할 수 없다.

## 게시물의 주장
- Claude Code에 코딩을 시키면 에러가 나서 몇 번씩 다시 시키게 된다. Claude Code가 에디터의 빨간 줄을 보지 못하기 때문이다.
- LSP 플러그인을 깔면 Claude도 빨간 줄을 보게 되어, 실행하기 전에 에러를 먼저 잡는다.
- claude-hud는 한도가 얼마나 남았는지를 입력창 아래에 항상 띄운다.
- 셋째 플러그인은 Claude의 답변 토큰을 절반 넘게 줄인다 (게시물 수치). 이름, 설치법, 사용법은 캡션에도 화면에도 없고, 화면의 목록에는 ???로 적혀 있다.
- 예시 코드 `const name = user.nmae`의 오타에 에디터는 빨간 줄을 긋지만, Claude는 그 줄을 보지 못한 채 편집을 마쳤다고 답한다 (화면).
- LSP 플러그인은 언어마다 공식 플러그인이 있다며 TypeScript/JS는 typescript-lsp, Python은 pyright-lsp, Go는 gopls-lsp, Java는 jdtls-lsp라고 적는다. 명령은 `/plugin install typescript-lsp@claude-plugins-offi`까지 입력하다가 화면이 넘어가 뒷부분이 나오지 않는다. 각주로 자기 언어의 language server도 함께 설치하라고 적는다 (화면).
- LSP를 켜면 편집 직후 `Found 1 new diagnostic issue in 1 file`이 뜨고, Claude가 타입 에러를 발견해 `user.name`으로 바로 고친다 (화면).
- claude-hud는 주소 github.com/jarrodwatts/claude-hud와 함께 `/plugin marketplace add jarrodwatts/claude-hud`를 입력하고, 이어 `/plugin install claude-h`까지 입력하다가 화면이 넘어간다. 상태줄 예시는 `[Opus] | my-app git:(main*)`과 `Context 45% | Usage 25% (resets in 1h 30m)` 두 줄이다 (화면).
- 셋째 플러그인의 막대그래프는 기본 답변 100%, 플러그인을 켠 뒤 45%다. 길게 푸는 답과 오타만 짚고 끝내는 답을 나란히 보인다 (화면, 게시물 수치).
- DM으로 보낸다는 가이드의 목차는 LSP 플러그인의 언어별 설치 명령과 language server, claude-hud의 설치와 `/hud` 설정과 한도 보는 법, 셋째 플러그인의 이름·설치·사용법이다 (화면).

## 검증
- LSP 플러그인: 일치. 공식 문서는 언어마다 하나씩 있는 플러그인이 Claude Code를 language server에 연결해, Claude가 자기 편집으로 생긴 타입 오류와 빠진 import를 빌드 전에 잡는다고 설명한다 (07_tools_verification.md).
- language server를 함께 설치하라는 각주(화면): 일치. 공식 문서는 language server 실행 파일을 따로 설치해야 한다고 적는다 (07_tools_verification.md).
- 플러그인 이름 typescript-lsp, pyright-lsp, gopls-lsp, jdtls-lsp(화면): 일치. 공식 마켓플레이스 `claude-plugins-official`의 `marketplace.json`에 네 이름이 모두 있다. 이름이 `-lsp`로 끝나는 13개 가운데 넷이고, 연결하는 서버 명령은 차례로 `typescript-language-server`, `pyright-langserver`, `gopls`, `jdtls`다 (2026-12-13에 임시 홈에 받아 직접 확인, 01_codemap_ponytail_measured.md 7절).
- 설치 명령 `/plugin install typescript-lsp@claude-plugins-offi`(화면. 뒷부분이 잘렸다): 마켓플레이스 이름까지 일치. 같은 꼴의 `claude plugin install pyright-lsp@claude-plugins-official`이 임시 홈에서 돌았다. typescript-lsp, gopls-lsp, jdtls-lsp의 설치와 세션 안에서 치는 `/plugin install` 꼴은 돌려 본 기록이 없다 (01_codemap_ponytail_measured.md 7절).
- 게시물이 빠뜨린 것: 문서에 오른 언어는 13개이고 liquid-lsp를 뺀 나머지를 Anthropic이 관리한다. 문서가 밝힌 문제는 인덱싱 중 메모리 사용 증가, 모노레포에서의 잘못된 진단, 클라우드 세션 미지원이다 (07_tools_verification.md).
- claude-hud: 일치. README는 컨텍스트 사용량, rate limit, 실행 중인 도구와 에이전트, 할 일 진행을 입력창 아래에 늘 보여 준다고 설명하고, 사용 한도는 쓴 비율과 초기화까지 남은 시간으로 표시된다. 화면의 `Usage 25% (resets in 1h 30m)`은 README의 예시와 같다. MIT 라이선스이고 별은 29,372개다 (조사 노트의 실측, 07_tools_verification.md).
- claude-hud의 설치 명령과 `/hud` 설정(화면): 미검증 (조사 노트에 기록 없음). 화면의 저장소 주소는 노트가 읽은 jarrodwatts/claude-hud와 같다 (07_tools_verification.md).
- 셋째 플러그인: 미검증. 이름이 없어 무엇인지 알 수 없고, 화면의 45%도 어느 도구를 어떻게 잰 값인지 적혀 있지 않다. 같은 부류의 도구에 대한 기록은 있다. caveman 스킬은 광고한 절감률 65%에 대해 JetBrains의 독립 시험에서 출력 토큰 8.5% 감소로 측정됐고, ponytail은 제작자 자체 벤치에서 출력 토큰 45% 감소다. 조사 노트는 정확도를 유지한 채 토큰을 절반쯤 줄인다는 주장이 출처로 뒷받침되지 않는다고 정리했다 (07_tools_verification.md).
- 다시 시키게 되는 원인이 빨간 줄을 못 보는 데 있다는 설명, 예시 화면의 진단 메시지: 미검증 (조사 노트에 기록 없음).

## 키트에 반영한 것
- LSP 플러그인은 기본으로 넣지 않고, 첫 설정(`/changeling:setup`)이 그 언어의 서버가 이미 설치돼 있을 때 권한다(가이드 부록 B). 공식 마켓플레이스에 Anthropic이 만든 것이 12개 있고, pyright-lsp로 확인한 항상 드는 양은 약 0토큰이다(2026-12-13 직접 확인, `research/2026-12-13-code/01_codemap_ponytail_measured.md` 7절). 기본으로 넣지 않는 까닭은 언어마다 서버를 따로 설치해야 하고 효과를 재지 않았기 때문이다.
- claude-hud는 필요한 사람이 골라서 추가하는 선택 항목으로 둔다(가이드 부록 B). 키트에 묶어 넣지 않았다. 현황 표시는 `changeling-view` 패널이 한다.

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 1장 중 1장을 열었다. 영상 첫 장면과 같은 화면으로, 플러그인 목록이 뜬 모니터 위에 제목 자막이 얹혀 있다.
- 영상 장면 모음 2장(3초 간격, 모두 9장면) 중 2장을 열었다. 그 사이는 video.mp4에서 1.5초 어긋난 9장면을 더 뽑아 보았고, 나머지 화면은 다 보지 못했다. 작은 글씨는 원본 크기로 뽑아 읽었고, 입력 중인 명령은 화면이 넘어가기 직전의 프레임까지 확인했다.
- 음성은 받아쓰기(transcript.txt)로만 확인했다. 기계 인식 결과라 요지만 썼다. 내용은 캡션과 같고, 캡션과 화면이 어긋나는 곳은 찾지 못했다.
- DM으로 보낸다는 가이드는 수집되지 않아 보지 못했다. 화면에는 목차만 나온다.
- 1차 출처 원문은 이 카드를 쓰면서 다시 열지 않았다. 검증 항목은 조사 노트의 대조 기록을 옮긴 것이다.
