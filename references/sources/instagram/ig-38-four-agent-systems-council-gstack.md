---
name: ig-38-four-agent-systems-council-gstack
description: Helena Liu의 영상을 요약해 AI 이사회(LLM Council), Last 30 Days, 유튜브 아이디어 발굴법, GStack을 AI를 에이전트로 쓰는 네 가지 시스템으로 소개하는 릴스다
metadata:
  type: source
  status: verified
  origin: https://www.instagram.com/reel/Da-nB6kT-a-/
  author: naminsoo__ai
  published: 2026-07-19
  fetched: 2026-12-12
  trust: external
  primary: [https://www.youtube.com/watch?v=cBgT0PG4JkM, https://github.com/aiwithremy/claude-skills-llm-council, https://github.com/tenfoldmarc/llm-council-skill, https://github.com/karpathy/llm-council, https://github.com/mvanhorn/last30days-skill, https://github.com/garrytan/gstack]
---
# AI를 에이전트로 쓰는 네 가지: LLM Council, Last 30 Days, 유튜브 발굴법, GStack

## 요약
Helena Liu의 유튜브 영상 "160,000+ Cloned These 3 FREE AI Employees"(2026-07-02)를 한국어로 요약한 릴스다. 원본이 다루는 것은 Claude 스킬 셋(LLM Council, Last30Days, G-Stack)이고, 릴스는 여기에 유튜브 아이디어 발굴법을 더해 넷으로 만들었다. 세 스킬은 모두 실제 저장소이고, 이 가운데 유료 API가 꼭 필요한 것은 없지만 karpathy/llm-council 웹앱은 종량제 OpenRouter 크레딧이 필요하다.

## 게시물의 주장
- 출처는 Helena Liu다. 표지는 "AI 초상위 1%들만 몰래쓰는 클로드 활용법"이다(화면).
- 1단계 AI 이사회(캡션 표기 LLM Console): 가격 인상이나 신제품 출시 같은 결정을 다섯 AI가 병렬로 토론한다. Contrarian(회의론자), First Principal Thinker(제1원칙), Expansionist(확장주의자), Outsider(객관적 외부인), Executor(실행가)다.
- 2단계 Last 30 Days: Reddit, X, 유튜브, 해커뉴스를 지난 30일 기준으로 훑어 "자동화 도구에 사람들이 뭘 불만이야?" 같은 질문에 실제 URL과 함께 불만을 뽑는다. 화면에는 Claude 데스크톱 앱의 Code 탭에서 "Last30days skill setup" 세션이 `git clone https://github.com/mvanhorn/last30days-skill.git`과 `ln -s`를 돌리고, "last30days v3.8.0" 결과 화면이 나온다(화면).
- 3단계 유튜브 콘텐츠 ICON 시스템: 구독자 3만 이하 채널의 조회수 10만 이상 영상을 찾는다. 품질이 낮은데 조회수가 높으면 아이디어 수요가 검증된 것이다. 콘텐츠에 창작자만의 '알파'를 넣는다.
- 4단계 GStack: Y Combinator CEO Gary Tan이 공개한 오픈소스다. CEO, 엔지니어, 디자이너, 테스터로 이뤄진 가상 팀이 프롬프트 한 줄로 3D 그래픽이 들어간 랜딩 페이지를 만든다. 예전에 수천 달러와 수개월 걸리던 일이 몇 분이 된다.
- 음성은 "16만 명이 넘는 개발자가 검증한 오픈소스 기술을 클로드에 이식"했다고 말하고, "6가지 기술"이라고 소개한 뒤 다섯 가지(데스크톱 로컬 환경, LLM 콘솔 병렬 추론, 실시간 소셜 리서치, G-STAC 가상 개발 조직, 전용 슬래시 명령)를 든다(음성).
- 결정, 리서치, 창작, 개발을 모두 에이전트로 나누라고 권한다.

## 검증
- 원본 영상: 찾았다. https://www.youtube.com/watch?v=cBgT0PG4JkM, 제목 "160,000+ Cloned These 3 FREE AI Employees: Here's How (GitHub Claude Skills)", 채널 Helena Liu(@HELENA-LIU), 게시 2026-07-02T22:44:06-07:00, 길이 1,068초(YouTube oEmbed와 영상 페이지, 2026-12-12). 설명란이 드는 것은 셋이다: "LLM Council: 5 AI advisors that debate your business decisions using Karpathy's method", "Last30Days: scan Reddit, X, YouTube & TikTok for real customer sentiment in minutes", "G-Stack: the AI development team released by Y Combinator's Garry Tan (115,000+ stars)". 릴스는 영상 게시 16일 뒤에 올라왔다.
- 개수: 다름. 원본은 셋, 캡션은 넷, 음성은 "6가지"라 하고 다섯을 든다.
- 이름 "LLM Console": 다름. 원본의 이름은 LLM Council이다. 화면 사이드바의 최근 세션 목록은 흐리게 가려져 있어 "LLM Council skill setup"처럼 보이지만 글자를 확실히 읽지 못했다.
- 다섯 인물: 일치. 출처는 Ole Lehmann이 만든 Claude 스킬이다. aiwithremy/claude-skills-llm-council의 SKILL.md가 "The Contrarian", "The First Principles Thinker", "The Expansionist", "The Outsider", "The Executor" 다섯 절을 두고, README는 "Built by Ole Lehmann. Based on Andrej Karpathy's LLM Council methodology."와 "Works in Claude Code and Claude Cowork"라고 적는다. tenfoldmarc/llm-council-skill의 README도 같은 다섯 이름을 들고 "adapted to run entirely inside Claude Code using sub-agents with different thinking styles"라고 적는다. 캡션의 "First Principal"은 "First Principles"의 오기다.
  - 두 저장소(GitHub API, 2026-12-12): aiwithremy는 별 3,572개, 라이선스 파일 없음, 2026-04-25 생성. tenfoldmarc는 별 1,124개, README에 "MIT — do whatever you want with it."라고 적었지만 API가 라이선스 파일을 찾지 못한다, 2026-04-18 생성. 둘 다 Claude의 서브에이전트로만 돌아 별도 유료 API 키가 필요 없다(Claude 요금제는 필요).
  - Helena가 쓴 것이 어느 저장소인지: 확인 못 함. 설명란은 "the complete LLM Council MD file"을 productcamps.com/resources에서 받으라고 하고 저장소를 밝히지 않는다. 찾아본 곳: 영상 설명란, 영상 자막(조사 보조 에이전트가 읽음, 저장소 이름 없음), productcamps.com/resources, GitHub 저장소 검색("llm-council skill", "llm council contrarian", "council expansionist"). 다섯 인물을 처음 공개한 글은 Ole Lehmann의 X 글(https://x.com/itsolelehmann/status/2038661433626333649)이라고 조사 보조 에이전트가 사본 페이지로 확인했고, X 원문은 열지 못했다.
- karpathy/llm-council: 이 릴스의 스킬과 다른 것이다. README: "a simple, local web app"이 "uses OpenRouter to send your query to multiple LLMs, it then asks them to review and rank each other's work, and finally a Chairman LLM produces the final response." `OPENROUTER_API_KEY`가 필요하고 "Make sure to purchase the credits you need, or sign up for automatic top up."라고 적으므로 종량제다. 라이선스 파일이 없고, 별 27,555개, 마지막 push 2025-11-22이며, 저자가 "I'm not going to support it in any way"라고 밝힌다(GitHub API와 README, 2026-12-12).
- Last 30 Days(mvanhorn/last30days-skill): 일치하지만 빠진 것이 있다. 지난 30일의 Reddit, X, YouTube, TikTok, HN, Polymarket 등을 찾아 점수를 매기고 한 편의 요약으로 낸다. MIT, 별 83,700개, 최신 릴리스 v4.10.0(2026-12-10). 화면의 v3.8.0은 7월 당시 판이다(GitHub API, 2026-12-12).
  - 키: 유료 API가 필수는 아니다. README 표에서 "Reddit (with comments) + HN + Polymarket + GitHub + StockTwits"는 "Nothing / Free", YouTube는 yt-dlp로 무료다. X는 공식 X API 크레딧이나 xAI 같은 키, 또는 "log into x.com in any browser"(브라우저 쿠키)로 쓴다. TikTok, Instagram, LinkedIn 등은 ScrapeCreators 키로 "10,000 free calls, then PAYG"이고 Perplexity는 "Pay as you go"다.
  - 게시물이 말하지 않는 점: 재순위(reranking)가 기본 `auto`이면 셸에 이미 있는 `OPENAI_API_KEY`, `XAI_API_KEY`, `OPENROUTER_API_KEY`, `GOOGLE_API_KEY` 등을 골라 "sends your research topic and shortlisted snippets to it"한다. 다른 도구용으로 둔 유료 키가 사용자가 모르게 쓰일 수 있다. X를 브라우저 로그인으로 읽는 방식은 ig-28 카드의 Agent Reach처럼 로그인 세션을 다시 쓰는 방식이다.
- GStack(garrytan/gstack): 대체로 일치. README는 "Free and MIT-licensed, built by Garry Tan, President & CEO of Y Combinator"라고 적는다. 이름은 Gary가 아니라 Garry다. 역할은 슬래시 명령으로 들어 있다: `/office-hours`(아이디어에 반론), `/review`, `/qa`(실제 브라우저로 시험), `/gstack-ship`, `/plan-ceo-review`, `/plan-eng-review`, `/plan-design-review`, `/careful` 등. CEO·엔지니어·디자이너·테스터라는 말은 이 명령들과 맞는다. 별 143,709개, 최신 릴리스 v1.110.3.0(2026-12-10)(GitHub API, 2026-12-12).
  - 게시물이 말하지 않는 점: README의 Privacy 절은 "second-model reviews (which send code to Codex or Claude Code under your own login) are on by default"라고 적는다. 회사 코드가 다른 모델로 넘어가는 기본값이다. README의 측정(검토 패널이 심어 둔 버그의 78.9%를 잡고 한 번 읽기는 42.2%, 비용 약 2.4배)은 만든 사람의 수치다.
  - 프롬프트 한 줄로 3D 랜딩 페이지, 수천 달러와 수개월이 몇 분: 미검증. README에 없다.
- "16만 명이 넘는 개발자가 검증한": 다름. 원본 영상의 제목 "160,000+ Cloned"를 옮긴 말이다. 설명란은 G-Stack을 "115,000+ stars"라 하고, 조사 보조 에이전트가 읽은 자막에서 Helena는 last30days를 "over 46,000 stars"라고 말한다. 둘을 더하면 약 16만이므로 제목의 숫자는 두 저장소의 별을 합친 값으로 보인다(해석). 개발자 수나 검증 인원이 아니다. 오늘 별 수로는 gstack 143,709, last30days 83,700, anthropics/claude-code 159,046이고 어느 하나도 이 말과 이어지는 근거가 없다.
- 유튜브 ICON 시스템: 확인 못 함. 원본 영상의 설명란에 없고, 조사 보조 에이전트가 자막 전체에서 "outlier"와 "ICON"을 찾지 못했다. 찾아본 곳: 영상 설명란, 자막 전체, 채널 안 검색("outlier", "ICON", "youtube views"), 웹 검색("Helena Liu outlier"). 다른 출처에서 가져온 것으로 보인다(해석).

## 키트에 반영한 것
- 키트에 새 기능으로 넣지 않는다. 새로 설치된 스킬은 뒤 정리가 읽고 `skills/notes/`에 언제 쓰는지와 `찾는 말:`을 적어 두므로, 이런 스킬을 깔면 맞는 요청이 올 때 훅이 그 스킬을 알려 준다(실제 세션 점검 10단계에서 확인).
- 유료 API가 필요한 것은 기본 설치에서 뺀다. 확인 결과 karpathy/llm-council은 종량제 OpenRouter 크레딧이 필요하다. LLM Council 스킬, last30days, gstack은 유료 API가 필수가 아니지만, last30days는 셸에 있는 유료 키를 재순위에 자동으로 쓰고 gstack은 코드를 두 번째 모델에 보내는 것이 기본값이다.

## 확인한 범위
- 캡션 전문을 읽었다.
- 이미지 5장 중 5장을 열었다. 릴스 정지 화면 1장과 장면 모음 4장(3초 간격, 31장면)이다. 장면 사이의 화면은 보지 못했다. 사이드바와 명령 줄은 원본 영상의 14, 15, 16, 57초 장면을 따로 뽑아 확대해 읽었다.
- 받아쓰기를 읽었다. 음성은 기계 받아쓰기로만 확인했고 뜻만 참고했다. 받아쓰기는 이름을 틀리게 적는다(LLM 콘솔, G-STAC).
- 1차 출처: 영상 제목, 게시일, 설명란(YouTube oEmbed와 영상 페이지), 저장소 여섯 개의 GitHub API 값, karpathy/llm-council·last30days·gstack·두 LLM Council 저장소의 README와 SKILL.md를 2026-12-12에 직접 받아 읽었다. 영상 자막, Ole Lehmann의 글, productcamps.com, 채널 안 검색은 조사 보조 에이전트가 읽었고 이 카드의 작성자는 다시 열지 않았다. 원본 영상 자체는 보지 않았다.
