---
name: ig-13-ten-skills-find-skills
description: Claude를 쓴다면 깔아 두라는 스킬 열 개를 소개하는 릴스. find-skills 하나를 먼저 깔면 나머지는 검색해서 바로 설치할 수 있다고 주장한다
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/reel/DfrUP9ID4hx/
  author: _choosit
  published: 2026-11-13
  fetched: 2026-12-12
  trust: external
  primary: [https://github.com/vercel-labs/skills, https://github.com/mattpocock/skills, https://github.com/blader/humanizer, https://github.com/JuliusBrussee/caveman]
---
# 스킬 열 개와 find-skills

## 요약
스킬 열 개를 번호를 붙여 소개하고, 첫째인 find-skills가 나머지를 찾아 설치해 준다고 설명하는 릴스다. 직접 해 보니 아홉 개는 명령 한 줄로 설치됐고 real-sfx만 검색에 나오지 않았다고 한다. 조사 결과 find-skills의 동작은 설명과 맞지만 이 스킬은 인기 지표만 보고 후보의 내용은 읽지 않으며, 열 개 가운데 네 개는 대조 기록이 없다.

## 게시물의 주장
- find-skills만 깔아 두면 나머지는 검색해서 바로 설치할 수 있다.
- 아홉 개는 명령 한 줄로 들어갔고, real-sfx만 검색에 나오지 않아 폴더째 넣어야 했다 (게시물 수치).
- 01 find-skills: 할 일에 맞는 스킬을 찾는다. 소개 장면에 띄운 skills.sh 순위표에서 find-skills가 1위이고 설치 수는 4.3M이다 (화면).
- 02 grill-me: 계획을 캐물어 또렷하게 만든다.
- 03 humanizer: AI 티 나는 표현 26가지를 점검한다 (게시물 수치). 화면에는 AI 탐지기를 통과하려는 도구가 아니라는 README 문장이 비친다. 블라인드 테스트에서 심사자들이 원래의 AI 글보다 고친 글을 골랐다는 문장도 비치는데, 수치는 화면 끝에서 잘려 16이라는 수만 읽었다 (화면).
- 04 caveman: 답을 짧게 해서 토큰을 아낀다. 같은 답이 63토큰에서 20토큰으로 준다 (음성, 게시물 수치). 화면은 이 수치를 개발자 예시라고 적는다 (화면).
- 05 handoff: 긴 대화를 문서 한 장으로 줄인다. 그 문서를 새 대화에 넘긴다 (음성).
- 06 agent-browser: 브라우저를 대신 조작한다. 사이트를 열고 칸을 채우고 자료까지 뽑아 온다 (음성).
- 07 n8n-skills: 자동화 흐름을 짠다. 말 한 줄이면 대신 짜 준다 (음성). 화면은 n8n-mcp 서버가 필요하다고 적는다 (화면).
- 08 frontend-design: 뻔한 디자인에서 벗어나게 한다. 화면은 Anthropic 공식 예제라고 적는다 (화면).
- 09 remotion: 영상을 코드로 만든다.
- 10 real-sfx: 실제로 녹음한 소리를 얹는다. 프레임에 맞춰 얹는다 (음성). 화면은 소리 폴더를 자기 것으로 지정한다고 적고, README의 설치법(폴더를 `~/.claude/skills/real-sfx`에 복사)과 요구 사항(Python 3.9+, FFmpeg)을 비춘다 (화면).
- 스킬마다 저장소와 별 수를 적는다. 01 vercel-labs/skills 39,160, 02와 05 mattpocock/skills 323,109, 03 blader/humanizer 68,469, 04 JuliusBrussee/caveman 119,468, 06 vercel-labs/agent-browser 50,381, 07 czlonkowski/n8n-skills 6,637, 08 anthropics/skills 193,757, 09 remotion-dev/skills 6,913, 10 Clipwing/skills 116이다 (화면, 게시물 수치).
- `npx skills find remotion`을 돌린 터미널에는 remotion-dev/skills의 스킬 네 개가 설치 수와 함께 나온다. remotion-best-practices 808.6K, remotion-render 329.7K, remotion-create 327.6K, remotion-captions 325.9K다. `npx skills find real-sfx`에는 `No skills found for "real-sfx"`가 나온다 (화면).
- 캡션과 화면·음성의 차이: 표지와 음성의 첫머리는 첫 번째 스킬이 나머지를 찾아서 깔아 준다고 하지만, 화면 머리말과 음성의 끝, 캡션은 real-sfx 하나가 검색에 나오지 않는다고 한다. humanizer를 캡션은 점검한다고 하고 음성과 화면은 잡아 고친다고 한다.

## 검증
- find-skills: 일치. vercel-labs/skills 저장소에 있는 SKILL.md 하나로, 에이전트에게 `npx skills find`로 skills.sh를 검색하고 `npx skills add <owner/repo@skill> -g -y`로 설치하라고 지시한다. 2026-12-12 조사에서 읽은 skills.sh의 find-skills 설치 수는 4.8M으로 화면의 4.3M보다 많다 (06_skills_ecosystem_routing.md).
- 게시물이 빠뜨린 것: find-skills가 하는 품질 확인은 설치 수, 출처의 평판, GitHub 별이 전부다. 후보 스킬의 SKILL.md나 스크립트를 읽으라는 지시가 없고, `-y`는 확인 절차를 건너뛴다. skills.sh의 보안 감사에서 find-skills 자체가 Snyk 항목에서 Warn을 받았다 (06_skills_ecosystem_routing.md).
- `npx skills find`의 출력(화면): 일치(출력 형식). 조사에서 돌린 같은 명령도 `owner/repo@skill`과 설치 수, 그 아래 skills.sh 주소를 한 쌍씩 보였다. remotion 검색 결과의 설치 수와 real-sfx가 0건이라는 결과는 미검증이다 (조사 노트의 실측, 06_skills_ecosystem_routing.md).
- 별 수(화면): 미검증. 게시일(2026-11-13) 무렵의 값은 대조할 수 없다. 2026-12-12 실측은 vercel-labs/skills 43,306개, mattpocock/skills 345,307개, blader/humanizer 79,746개, JuliusBrussee/caveman 126,290개, anthropics/skills 207,238개로 모두 화면의 값보다 많고, 나머지 네 저장소는 기록이 없다 (조사 노트의 실측, 06_skills_ecosystem_routing.md).
- grill-me: 일치. mattpocock/skills에 있고, 계획이나 설계의 갈림길이 다 정리될 때까지 캐묻는 인터뷰 스킬이다 (06_skills_ecosystem_routing.md).
- handoff: 일치. 화면이 저장소를 mattpocock/skills라고 적는다. 조사 노트는 같은 이름의 스킬이 여럿이어서 게시물이 어느 것을 가리키는지 미검증으로 남겼는데, 노트가 읽은 것이 이 저장소의 스킬이다. 대화를 인계 문서로 줄여 OS 임시 폴더에 저장하고, 다음 에이전트가 부를 스킬을 적는다 (06_skills_ecosystem_routing.md).
- humanizer: 일치. blader/humanizer가 있고 Wikipedia의 Signs of AI writing을 바탕으로 한다. AI 탐지기를 통과하려는 도구가 아니라는 문장도 README에 있다. 26가지라는 숫자와 블라인드 테스트 문장은 미검증이다 (06_skills_ecosystem_routing.md).
- caveman: 다름. 효과의 크기가 다르다. 저장소 자체 수치로 `/caveman`은 간결하게 답하라는 한 줄 지시보다 중앙값 기준 3% 더 줄일 뿐이고, JetBrains의 독립 시험은 광고한 65%에 대해 출력 토큰 8.5% 감소를 쟀다. 63토큰에서 20토큰이라는 예는 미검증이다 (제작자 수치와 독립 측정, 07_tools_verification.md).
- frontend-design: 같은 이름의 플러그인이 Anthropic 공식 마켓플레이스에 있다는 것까지만 확인됐다. 화면이 적은 anthropics/skills의 README는 그 저장소의 스킬이 시연과 교육 목적이라고 밝힌다. 이 스킬이 그 저장소에 있는지와 설명은 미검증이다 (07_tools_verification.md, 06_skills_ecosystem_routing.md).
- agent-browser, n8n-skills와 n8n-mcp 서버, remotion, real-sfx의 설치법과 요구 사항, 그리고 아홉 개가 명령 한 줄로 설치됐다는 경험담: 미검증 (조사 노트에 기록 없음).

## 키트에 반영한 것
- `skills` 스킬이 되었다. find-skills처럼 검색하되 설치하기 전에 내용을 검증한다. 인기는 검증이 아니다.
- 인계 문서라는 생각은 작업 파일이 되었다.

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 1장 중 1장을 열었다. 릴스 표지로, 스킬 소개 화면 여러 장을 이어 붙인 그림에 제목과 자막이 얹혀 있다.
- 영상 장면 모음 2장(3초 간격, 모두 15장면) 중 2장을 열었다. 그 사이는 video.mp4에서 1.5초 어긋난 15장면을 더 뽑아 보았고, 나머지 화면은 보지 못했다. 별 수, 터미널 글씨, 순위표와 README의 작은 글씨는 장면을 원본 크기로 뽑아 읽었다. 스킬마다 띄운 소개 화면의 본문은 화면 밖으로 잘린 곳이 있어 일부만 읽었다.
- 음성은 받아쓰기(transcript.txt)로만 확인했다. 기계 인식 결과라 요지만 썼다.
- 프로필 링크에 있다는 설치 명령 10개는 보지 못했다.
- 1차 출처 원문은 이 카드를 쓰면서 다시 열지 않았다. 검증 항목은 조사 노트의 대조 기록을 옮긴 것이다.
