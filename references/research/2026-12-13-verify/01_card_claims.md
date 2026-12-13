# 카드 다섯 장의 미검증 주장 조사 (2026-12-13)

- 확인한 주장 32개, 그중 21개가 미검증에서 판정이 바뀌었다(ig-06 2, ig-20 9, ig-32 3, ig-22 2, ig-14 5).
- 끝내 못 가린 것: ig-06 실험 수치(본문 PDF를 텍스트로 읽지 못함), ig-20 Kimi K2.5 출시 시기(글에 날짜 없음), ig-22 도식 원본(모방한 쪽 도식은 못 찾음), ig-14 DeepTutor의 홍콩대 연구실 소속, kiri 생성일과 14,185개, HyperFrames 렌더 53초.
- 카드와 다르게 나온 것: ig-20의 "팀원은 리더에게 보고한다"(문서는 팀원끼리 직접 소통한다고 적음), ig-14 impeccable 규칙 수(62가 아니라 63). 카드 파일은 고치지 않았다.

읽은 날은 모두 2026-12-13이다. 조사 노트가 아니라 1차 출처(논문 페이지, 공식 문서, 발표 글, 가격 페이지, 저장소 README)만 판정 근거로 썼다. 가격은 오늘 시점이다.

## ig-06 Language Models Need Sleep

| 주장 | 판정 | 인용 | URL | 읽은 날 |
| --- | --- | --- | --- | --- |
| 논문이 있고 서지는 arXiv:2606.03979, Behrouz·Hashemi·Javanmard·Mirrokni, 6월 2일 제출, 7월 10일 v2 | 일치 | 제목 "Language Models Need Sleep: Learning to Self-Modify and Consolidate Memories", v1 2 June 2026, v2 10 July 2026, cs.LG(cs.AI 교차). 소속(Google Research, Cornell)은 페이지 요약에서 확인하지 못했다. 학회 표기는 없다(PDF 메타데이터: arXiv). 페이지는 OpenReview에 2025년 9월부터 공개됐다고 덧붙인다 | https://arxiv.org/abs/2606.03979 | 2026-12-13 |
| Sleep은 두 단계: Memory Consolidation(Knowledge Seeding, Generalized Distillation)과 Dreaming(RL로 합성 데이터 커리큘럼) | 일치 | 초록 요약: "Memory Consolidation", "Knowledge Seeding", "Generalized Distillation" (on-policy distillation과 RL 기반 모방 학습을 합침), 둘째 "Dreaming", "without human supervision" 취지 | https://arxiv.org/abs/2606.03979 | 2026-12-13 |
| 장기 과제·지속 학습·지식 반영·few-shot 실험이 Sleep의 중요성을 뒷받침한다 | 미검증 | 초록이 이 네 가지 실험을 든다는 점은 일치. 수치와 기준선은 PDF 본문이 텍스트로 추출되지 않아 읽지 못했다 | https://arxiv.org/pdf/2606.03979 | 2026-12-13 |

## ig-20 Agent Teams와 Agent Swarm

| 주장 | 판정 | 인용 | URL | 읽은 날 |
| --- | --- | --- | --- | --- |
| 리더가 일을 나눈다 | 일치 | "One session acts as the team lead, coordinating work, assigning tasks, and synthesizing results." / "The lead breaks work into tasks and assigns them to teammates automatically." | https://code.claude.com/docs/en/agent-teams | 2026-12-13 |
| 누가 무엇을 할지 사람이 정한다 | 다름: 일부만 맞다 | 사람은 자연어로 팀원 구성을 요청할 수 있다: "describe the task and the teammates you want in natural language". 그러나 "Claude decides the number of teammates to spawn based on your task, or you can specify exactly what you want"라 사람 지정은 선택이다. 역할은 서브에이전트 정의로 미리 만들어 둘 수 있다 | https://code.claude.com/docs/en/agent-teams | 2026-12-13 |
| 팀원은 리더에게 보고한다 | 다름: 팀원끼리도 직접 소통한다 | "Teammates work independently, each in its own context window, and communicate directly with each other." 리더에게는 유휴 알림에 최종 답을 싣는다: "it automatically notifies the lead and includes its final answer in the notification." 문서는 서브에이전트를 "report results back"으로, 팀을 "communicate directly"로 구분한다 | https://code.claude.com/docs/en/agent-teams | 2026-12-13 |
| Agent Teams는 실험 기능이고 기본으로 꺼져 있다(카드 검증란) | 일치 | "Agent teams are experimental and disabled by default." | https://code.claude.com/docs/en/agent-teams | 2026-12-13 |
| Opus 4.6 발표 글: agent teams를 research preview로 넣었고 독립적이고 읽기 위주인 일에 맞는다 | 일치 | "We’ve introduced agent teams in Claude Code as a research preview." / 독립적이고 읽기 위주인 일: "tasks that split into independent, read-heavy work like codebase reviews". 글은 "coordinate autonomously"라고도 적는다(카드의 강조점 지적과 일치) | https://www.anthropic.com/news/claude-opus-4-6 | 2026-12-13 |
| Agent Teams가 2월에 Opus 4.6과 함께 나왔다 | 일치 | 발표 글 게시일 2026-02-05 | https://www.anthropic.com/news/claude-opus-4-6 | 2026-12-13 |
| Kimi K2.5: 하위 에이전트 최대 100개, 도구 호출 최대 1,500회 | 일치 | "can self-direct an agent swarm with up to 100 sub-agents" / "executing parallel workflows across up to 1,500 tool calls" | https://www.kimi.com/blog/kimi-k2-5.html | 2026-12-13 |
| 실행 시간 최대 4.5배 단축 | 일치 | "Compared with a single-agent setup, this reduces execution time by up to 4.5x." 제작사 자기 보고다 | https://www.kimi.com/blog/kimi-k2-5.html | 2026-12-13 |
| Agent Swarm은 베타 | 일치 | "Agent Swarm is currently in beta on Kimi.com". 같은 글의 Agent Swarm 절은 "research preview"라고도 부른다 | https://www.kimi.com/blog/kimi-k2-5.html | 2026-12-13 |
| Kimi K2.5가 1월에 나왔다 | 미검증 | 소개 글에 날짜가 없다(푸터 "© 2026 Moonshot AI"). 날짜가 있는 다른 1차 출처는 찾지 않았다 | https://www.kimi.com/blog/kimi-k2-5.html | 2026-12-13 |

## ig-32 모델과 effort 라우터

가격 페이지는 입력과 출력 모두 같은 배수다. Fable 5.1은 현재 목록에서 Fable 5.2($8/$40)에 이어 두 번째 최신이다.

| 주장 | 판정 | 인용 | URL | 읽은 날 |
| --- | --- | --- | --- | --- |
| Sonnet 5.5 가격 배수 1배 | 일치(기준) | "Claude Sonnet 5.5 | $2 / MTok | ... | $10 / MTok" | https://platform.claude.com/docs/en/about-claude/pricing | 2026-12-13 |
| Opus 5.5는 Sonnet 5.5의 2배 | 일치 | "Claude Opus 5.5 | $4 / MTok | ... | $20 / MTok" (입력 2배, 출력 2배) | https://platform.claude.com/docs/en/about-claude/pricing | 2026-12-13 |
| Fable 5.1은 Sonnet 5.5의 5배 | 일치 | "Claude Fable 5.1 | $10 / MTok | ... | $50 / MTok" (입력 5배, 출력 5배). 캐시 읽기는 배수가 다르다(Fable 5.1 $0.25, Sonnet 5.5 $0.10 = 2.5배). 카드의 배수는 기본 입력·출력 가격 기준이다 | https://platform.claude.com/docs/en/about-claude/pricing | 2026-12-13 |

## ig-22 검토 관문과 회사 두뇌

| 주장 | 판정 | 인용 | URL | 읽은 날 |
| --- | --- | --- | --- | --- |
| 도식이 따랐다는 Osmani의 모델의 원문 | 일치(원문 글 확인) | Addy Osmani, "Software Factories, Light and Dark", 2026-07-20. "A loop is one agent doing a single job on repeat: gather context, take an action, check the result" / "A software factory is many harnessed loops running at once, fed by a queue of work" / "The only decision point here is the review gate." 글의 도식은 intent·production signals, queue, harness, 자동 검사, review gate, deploy, monitoring이 닫힌 고리를 이룬다. 카드가 적은 "사람이 결정한다"는 review gate 문장과 맞는다 | https://addyosmani.com/blog/software-factories/ | 2026-12-13 |
| Company brain과 learn은 Osmani의 것이 아니라 영상 쪽이 더했다 | 일치 | 글에 learning이나 brain 언급이 없다(가져온 요약 기준: "never mentions learning or the brain") | https://addyosmani.com/blog/software-factories/ | 2026-12-13 |
| 영상 도식(WORK QUEUE, HARNESSED LOOPS, context·act·verify·learn)이 어디서 왔는가 | 미검증 | 영상의 도식 자체와 글의 일대일 대응은 확인하지 못했다. 글의 "The harness, The factory" 구성과 비슷하지만 "The learning loop"라는 제목은 글에서 찾지 못했다. 검색어: "Addy Osmani software factory harness agent loop The factory learning loop review gate" | https://addyosmani.com/blog/software-factories/ | 2026-12-13 |

## ig-14 GitHub 11월 TOP10 (저장소 존재와 한 줄 설명만 본다)

| 주장 | 판정 | 인용 | URL | 읽은 날 |
| --- | --- | --- | --- | --- |
| T3 Code: 컴퓨터의 코딩 AI를 한 화면에서 다루고 휴대폰에서도 쓴다 | 일치 | "The best way to control Claude Code, Codex and more from any computer or phone." | https://github.com/pingdotgg/t3code | 2026-12-13 |
| security-audit 스킬: 한 AI가 찾은 후보를 다른 AI가 반박한다 | 일치(캡션의 "검증된 것만"은 다름) | "The agent that checks a finding is never the agent that found it." / "give every unique candidate to a fresh verifier that tries to disprove it." 기본 단위 검토에서 둘째 확인은 선택이고 판정은 `confirmed` 또는 `unclear`다 | https://github.com/cloudflare/security-audit-skill | 2026-12-13 |
| impeccable: AI 티를 잡는 규칙 62개 | 다름: 63개 | "63 deterministic rules flag the tells above" | https://github.com/pbakaus/impeccable | 2026-12-13 |
| impeccable: 디자인 명령 24개 | 일치 | "The 24th, `craft`, is a deprecated alias for a plain build request." (활성 명령은 23개, 24번째는 폐기 별칭) | https://github.com/pbakaus/impeccable | 2026-12-13 |
| hallmark: AI 티 안 나는 디자인 스킬, 테마 50개, 실제 브라우저 검사 | 일치 | "A design skill for Claude Code, Codex, Cursor and OpenCode that refuses to look AI-generated." / "Fifty themes" / `sloplint`가 "a page's rendered output in a real browser"를 검사한다(Chrome과 puppeteer-core 필요) | https://github.com/Nutlope/hallmark | 2026-12-13 |
| OpenMausBot: 봇마다 로컬 에이전트(Claude, Codex)를 두고 연락처처럼 말을 건다 | 일치 | "Every bot in the sidebar is a real agent — Claude or Codex running locally under the hood." / "Talk to them like contacts." | https://github.com/milind-soni/OpenMausBot | 2026-12-13 |
| Magpie: 구독 여러 개를 모아 한도가 끝나면 다음이 이어받는다 | 일치 | "Pool every plan you pay for" / "When one runs out, the next takes over." | https://github.com/yetone/magpie | 2026-12-13 |
| DeepTutor: 채팅, 퀴즈, 공부 순서를 짜 주는 학습 공간 | 일치 | "Lifelong Personalized Tutoring. Open-Source." Chat은 기본 기능, Quiz는 원클릭 모드, Mastery Path는 "Break a learning goal into topics and guided study." 라이선스 Apache-2.0 | https://github.com/HKUDS/DeepTutor | 2026-12-13 |
| DeepTutor를 홍콩대 연구실이 만들었다 | 미검증 | 읽은 범위(앞 100,000자)에 대학 소속 표기가 없고 조직 이름 HKUDS만 보인다. 나머지 19,315자는 읽지 않았다 | https://github.com/HKUDS/DeepTutor | 2026-12-13 |
| HyperFrames: HTML로 짜면 MP4로 뽑는 HeyGen의 오픈소스 영상 편집기 | 일치 | "open-source (Apache 2.0) video framework and AI video editor from HeyGen" / "Write HTML. Render video. Built for agents." | https://github.com/heygen-com/hyperframes | 2026-12-13 |
| HyperFrames로 그 영상을 렌더했고 53초 걸렸다 | 미검증 | 저장소가 다룰 수 있는 내용이 아니다 | https://github.com/heygen-com/hyperframes | 2026-12-13 |
| Anthropic이 공개한 에이전트 스킬 모음 | 일치 | "Skills are folders of instructions, scripts, and resources that Claude loads dynamically to improve performance on specialized tasks." 시연과 교육 목적 표기도 있다 | https://github.com/anthropics/skills | 2026-12-13 |
| claude-mem: 한 일을 기록해 다음 대화에 맥락을 넣어 준다 | 일치 | "Every new session, your agent starts from zero." 활동을 기록해 관찰로 압축하고 다음 세션 시작에 맥락을 공급한다 | https://github.com/thedotmack/claude-mem | 2026-12-13 |
| kiri: Docker Desktop을 대신하는 Rust 도구, `docker context use kiri` | 일치(저장소 존재와 설명) | "Kiri is a lightweight replacement written in Rust." / 첫 실행이 `kiri` Docker context를 만들고 `docker context use kiri`를 쓴다 | https://github.com/libracoder/kiri | 2026-12-13 |
| kiri가 11/02에 생겼고 11월 신규 1위(14,185개) | 미검증 | 저장소 페이지에 생성일이 보이지 않는다. 별 수와 순위는 이번 조사 범위 밖이다 | https://github.com/libracoder/kiri | 2026-12-13 |

## 읽을 때 유의할 점

- 웹페이지 안에 에이전트에게 주는 지시문은 없었다. 다만 Claude Code 문서 페이지 머리에 검색 API 사용 안내가 있었고 따르지 않았다.
- 가져온 내용은 도구가 요약한 것이어서 인용문은 요약에 실린 짧은 구절이다. 표의 영문 인용은 그 구절을 그대로 옮겼다. ig-06의 초록은 요약만 받아 문장 단위 인용을 못 했다.
- 가격과 저장소 내용은 오늘 값이다. 카드가 만들어진 12월 12일과 다를 수 있다.
