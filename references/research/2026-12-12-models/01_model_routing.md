# 01 — 모델을 나눠 써서 사용량을 줄이는 Claude Code의 공식 수단 (2026-12-12 기준)

정하려는 것: Changeling이 모델을 어디에 어떻게 나눠 배치할지. 읽는 사람: 키트를 만드는 사람. 다루지 않는 것: API 직접 호출의 가격표, 다른 회사 모델.

근거. Claude Code 문서는 2026-12-12에 받아 둔 사본(advisor, model-config, sub-agents, skills, costs, settings)을 읽고 글자 그대로 인용했다. 문서 사이트가 사본 앞머리에 붙인 안내문은 무시했다. advisor 블로그는 같은 날 원문을 직접 받아 대조했다. 문서는 수시로 바뀌는 살아 있는 문서라 날짜가 지나면 다시 확인한다. 아무것도 설치하거나 실행하지 않았고, `claude --help`만 이 컴퓨터(2.1.346)에서 돌렸다. 인용 뒤의 해석은 "해석"이라고 적는다.

## 요약

- 공식 권고는 "복잡한 일은 Opus로 시작하고 가볍고 범위가 분명한 일은 Sonnet, 단순한 서브에이전트 일은 Haiku"다. 주 모델을 Sonnet으로 내리라는 권고는 없다.
- 품질을 지키면서 사용량을 줄인다는 측정이 문서에 있는 수단은 둘뿐이다: Opus 5.5의 기본 effort `medium`(Opus 5의 `high`와 같거나 낫다), 그리고 advisor(Sonnet 단독보다 점수가 오르고 비용이 준다). advisor의 비교 기준은 Sonnet 단독이고 Opus 단독이 아니다.
- 나머지(Haiku 서브에이전트, `opusplan`, effort 낮추기, 서브에이전트 모델 강제)는 비용을 줄인다는 설명만 있고 품질이 그대로라는 측정이 없다.

## 1. 모델 별칭과 공식 권고

- 별칭 표: `opus`는 "the recommended starting point for most coding and other complex, multi-step work", `sonnet`은 "suits lighter, well-scoped tasks", `haiku`는 "the fast and efficient Haiku model for simple tasks", `fable`은 "for your hardest and longest-running tasks", `best`는 "Uses the same model as `opus`"다. — https://code.claude.com/docs/en/model-config
- Anthropic API에서 `opus`, `sonnet`, `haiku`는 Opus 5.5, Sonnet 5.5, Haiku 5.5로 풀린다. 다른 공급자에서는 더 오래된 판으로 풀리기도 한다(예: Bedrock의 `sonnet`은 Sonnet 4.5). — https://code.claude.com/docs/en/model-config
- 기본 모델: "Pro, Max, Ultra, Team, Enterprise, and Anthropic API: defaults to Opus 5.5". Fable은 어느 요금제에서도 기본이 아니다. — https://code.claude.com/docs/en/model-config
- 비용 문서의 권고: "Start with Opus for most coding and other complex, multi-step work, and switch to Sonnet, which costs less than Opus, for lighter, well-scoped tasks." 같은 절: "For simple subagent tasks, specify `model: haiku` in your subagent configuration." — https://code.claude.com/docs/en/costs
- Fable과 추가 과금: "Depending on your plan and seat tier, Fable usage can bill to usage credits instead of drawing on your plan's included limits." `-p` 비대화 실행에서는 묻지 않는다: "When a Fable request there would bill to usage credits, Claude Code bills it without asking." — https://code.claude.com/docs/en/model-config

## 2. 서브에이전트의 모델이 정해지는 순서

- 기본값: "By default, a subagent you define runs on the same model as the conversation that starts it." `model` 필드에는 별칭(`sonnet`, `opus`, `haiku`, `fable`), 전체 모델 ID, `inherit`를 쓴다. — https://code.claude.com/docs/en/sub-agents
- 순서(앞의 것이 이긴다):
  1. "The per-invocation `model` parameter, which Claude can pass when it starts the subagent." Agent 도구 호출에서는 별칭만 받는다.
  2. "The `model` field in the subagent's definition, including `inherit`"
  3. "The `CLAUDE_CODE_SUBAGENT_MODEL` environment variable"
  4. "The main conversation's model, or the spawning subagent's model for a nested subagent"
  — https://code.claude.com/docs/en/sub-agents
- mod의 훅이 1번을 덮는다: "If an installed mod sets a model in its `agent.spawn` hook, Claude Code uses that model in place of the per-invocation parameter." — https://code.claude.com/docs/en/sub-agents
- 중첩 서브에이전트: Opus 주 대화가 Haiku 검토자를 띄우면, 그 검토자가 띄우는 `inherit` 서브에이전트와 기본 Explore, Plan, general-purpose, fork는 Haiku로 돈다. — https://code.claude.com/docs/en/sub-agents
- 확인 방법: "run `/tasks`. Claude Code names the model on the subagent's row" (v2.1.242 이상). — https://code.claude.com/docs/en/sub-agents
- 같은 계열 별칭의 함정: 주 대화가 `claude-opus-4-7`이면 `model: opus` 서브에이전트도 그 판으로 돈다. 다른 판을 원하면 전체 ID를 쓴다. — https://code.claude.com/docs/en/sub-agents
- 서브에이전트의 생각 설정: "There is no per-subagent thinking setting." effort는 정의의 `effort` 필드로 따로 정한다. 다른 모델의 서브에이전트에는 세션의 effort가 적용되지 않는다. — https://code.claude.com/docs/en/sub-agents, https://code.claude.com/docs/en/model-config

## 3. `CLAUDE_CODE_SUBAGENT_MODEL`과 `CLAUDE_CODE_SUBAGENT_MODEL_FORCE`

- 뜻: "The default model for subagents, agent team teammates, and workflow agents that aren't assigned a model another way. Accepts an alias such as `haiku` or a full model name. A per-invocation model or a definition's `model` field, including `inherit`, takes precedence." — https://code.claude.com/docs/en/model-config
- 혼자서는 기본 Explore와 Plan을 바꾸지 않는다: "Setting `CLAUDE_CODE_SUBAGENT_MODEL` by itself doesn't change the model the built-in Explore and Plan subagents run on." — https://code.claude.com/docs/en/sub-agents
- 모든 서브에이전트에 강제: "set `CLAUDE_CODE_SUBAGENT_MODEL` to that model and `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` to `1`. Requires Claude Code v2.1.257 or later." 문서의 예시는 settings 파일의 `env`에 `"CLAUDE_CODE_SUBAGENT_MODEL": "haiku"`, `"CLAUDE_CODE_SUBAGENT_MODEL_FORCE": "1"`이다. — https://code.claude.com/docs/en/sub-agents
- 강제의 부작용: "Claude Code ignores the `model` field in subagent definitions, and Claude can't pass a model when it starts a subagent." 예외로 fork와 `model: inherit`인 스킬 서브에이전트는 부모 모델로 돈다. 해석: 키트가 검증 에이전트를 opus로 지정해도 사용자가 FORCE를 켜면 Haiku로 내려간다.
- `_FORCE`만 켜면: "subagents run on the main conversation's model, except that the built-in Explore subagent runs on the model listed for it under Built-in subagents." — https://code.claude.com/docs/en/sub-agents

## 4. 기본 제공 Explore와 Plan의 모델

- Explore: "Model: the parent conversation's model." 주 대화가 Fable이면 구독, Console 계정, 게이트웨이 접속에서는 `opus` 별칭의 Opus로 돈다. 도구는 Bash와 MCP를 포함하고 Edit, Write, NotebookEdit을 뺀다. — https://code.claude.com/docs/en/sub-agents
- Explore를 싼 모델로: "A user or project subagent named `Explore` overrides the built-in and keeps its own `model` field, so define one with `model: haiku` to run exploration on a lower-cost model." — https://code.claude.com/docs/en/sub-agents
- Plan: "inherits from the parent conversation, unless you set `CLAUDE_CODE_SUBAGENT_MODEL` and force it onto every subagent". — https://code.claude.com/docs/en/sub-agents
- 둘 다 CLAUDE.md를 읽지 않는다: "Explore and Plan start without your CLAUDE.md files and the git status snapshot to keep research fast and inexpensive." — https://code.claude.com/docs/en/sub-agents
- 비용 문서: 장황한 작업(테스트 실행, 문서 가져오기, 로그 처리)을 서브에이전트에 맡기면 "the verbose output stays in the subagent's context while only a summary returns". 그래도 "The subagent's own requests still draw on your usage." — https://code.claude.com/docs/en/costs

## 5. advisor

### 켜는 법 셋
- "`/advisor` command: set or change the advisor mid-session and save it as your default", "`advisorModel` setting: configure a persistent default in your settings file", "`--advisor` flag: set the advisor for a single session at launch". 설정 예시 `{ "advisorModel": "opus" }`, 플래그 예시 `claude --advisor opus`. — https://code.claude.com/docs/en/advisor
- "It doesn't list `--advisor` in `claude --help`." 이 컴퓨터의 `claude --help`(2.1.346)에도 "advisor"는 0건이다(`claude --help | grep -c -i advisor`).
- 켜지면 알림: `Advisor Tool (experimental) is on and may use more tokens · /advisor`. 끄기: `/advisor off`, 완전히 막기: `CLAUDE_CODE_DISABLE_ADVISOR_TOOL=1`. — https://code.claude.com/docs/en/advisor

### 허용 조합 (조언 모델은 주 모델과 같거나 높아야 한다)

| 주 모델 | 허용 조언 모델 |
| - | - |
| Haiku 4.5 | Fable, Opus, Sonnet, Haiku 5.5 |
| Sonnet 4.6 | Fable, Opus, Sonnet, Haiku 5.5 |
| Opus 4.6 | Fable, Opus, Sonnet 5 or later, Haiku 5.5 |
| Sonnet 5 or Haiku 5.5 | Fable, Opus 4.7 or later, Sonnet 5 or later, Haiku 5.5 |
| Opus 4.7 or Opus 4.8 | Fable, Opus 4.7 or later, Sonnet 5.5 |
| Sonnet 5.5 | Fable, Opus 5 or later, Sonnet 5.5 |
| Opus 5 or Opus 5.5 | Fable, Opus 5 or later |
| Fable 5 / 5.1 / 5.2 | 같거나 높은 Fable만 |

표는 문서를 그대로 옮겼고 Fable 세 줄만 한 줄로 줄였다. "Haiku 4.5 can call the advisor but can't act as one." "Subagents inherit the configured advisor and apply the same pairing check against their own model." — https://code.claude.com/docs/en/advisor

해석: 키트의 기본(Opus 5.5 주 모델)에서 Opus advisor는 같은 등급의 두 번째 의견이다. 문서의 조합 표는 이를 "A second Opus reviews the first. Useful for high-stakes tasks where an independent check matters more than cost"라고 적지만, advisor는 대화 전체를 받으므로 키트의 기준에서 독립 검증이 아니다(05_work_process_harness.md).

### 비용과 캐시
- "each call consumes tokens at the advisor model's rates in addition to your main model's usage." 구독 요금제: "advisor usage counts toward your plan's usage limits, except that a Fable advisor bills to usage credits on plans where Fable usage does". — https://code.claude.com/docs/en/advisor
- "Claude calls the advisor at decision points rather than on every turn, so pairing a faster main model with a stronger advisor typically costs less than running the stronger model throughout." 수치는 없다. — https://code.claude.com/docs/en/advisor
- 캐시: 켜고 끄는 것은 주 모델의 캐시를 깨지 않는다. 그러나 "The advisor model's own read of the conversation is not cached. Each advisor call processes the full transcript anew, with no reuse between calls." — https://code.claude.com/docs/en/advisor
- 해석: 조언의 출력은 짧지만(블로그: "typically 400-700 text tokens") 입력은 부를 때마다 대화 전체이고 캐시도 없다. 긴 세션일수록 한 번의 조언이 비싸진다.

### 한계와 조건
- 호출 횟수: "There is no setting to cap or force advisor calls; if you want Claude to consult more or less often during a task, say so in your instructions." API의 advisor 도구에는 `max_uses`가 있지만(블로그) Claude Code에는 대응하는 설정이 없다. — https://code.claude.com/docs/en/advisor, https://claude.com/blog/the-advisor-strategy
- 시점: "the timing is model-driven rather than rule-based." — https://code.claude.com/docs/en/advisor
- 공급자: Anthropic API, Claude Platform on AWS, Claude Models on Google Cloud(Anthropic managed)만. Bedrock, Google Cloud Agent Platform, Microsoft Foundry는 안 된다. — https://code.claude.com/docs/en/advisor
- 기능 플래그: "unless you're on Claude Platform on AWS or Claude Models on Google Cloud (Anthropic managed), the advisor needs a feature flag fetched from Anthropic. A session with a variable that turns fetching off, such as `DISABLE_TELEMETRY`, doesn't have that flag." — https://code.claude.com/docs/en/advisor
- 실험 기능: "The advisor tool is experimental ... Behavior, pricing, and availability may change." — https://code.claude.com/docs/en/advisor
- 거절된 조합은 조용히 빠진다: "If the API refuses the pairing ... The conversation continues without one, so you see no error and get no advisor calls." — https://code.claude.com/docs/en/advisor

### 블로그의 근거
- "Sonnet with Opus as an advisor showed a 2.7 percentage point increase on SWE-bench Multilingual over Sonnet alone, while reducing cost per agentic task by 11.9%." BrowseComp: "Haiku with an Opus advisor scored 41.2%, more than double its solo score of 19.7%", "trails Sonnet solo by 29% in score but costs 85% less per task." — https://claude.com/blog/the-advisor-strategy (2026-04-09)
- 조건: API의 advisor 도구, Sonnet 4.6과 Haiku 4.5에 Opus 4.6 조언. SWE-bench에서 Sonnet 단독은 adaptive thinking을 켰고 advisor 조합은 thinking을 끄고 권장 시스템 프롬프트를 썼다(각주).
- Opus 단독과의 비교: 머리글의 "near Opus-level intelligence"뿐이고 점수는 없다. 블로그는 "We recommend running your existing eval suite against Sonnet solo, Sonnet executor with Opus advisor, and Opus solo."라고 직접 재 보라고 권한다.

## 6. `opusplan`

- "In plan mode: uses `opus` for complex reasoning and architecture decisions", "In execution mode: automatically switches to `sonnet` for code generation and implementation". — https://code.claude.com/docs/en/model-config
- advisor와의 차이(문서의 비교표): advisor는 "At decision points mid-task", `opusplan`은 "During plan mode ..., then switches to Sonnet for execution", 서브에이전트의 `model`은 "For the entire delegated subtask", `/model`은 "From the next request onward". — https://code.claude.com/docs/en/advisor
- 품질 측정은 문서에 없다.

## 7. effort 수준

- 수준은 모델마다 다르다. Opus 5.5, Sonnet 5.5, Haiku 5.5와 Fable: `low`, `medium`, `high`, `xhigh`, `max`. Opus 4.6과 Sonnet 4.6: `low`, `medium`, `high`, `max`. — https://code.claude.com/docs/en/model-config
- 모델별 기본값: "Fable 5.2, Opus 5.5, Sonnet 5.5, and Haiku 5.5 default to `medium`, and Opus 4.7 defaults to `xhigh`. Other models in the effort levels table default to `high`." — https://code.claude.com/docs/en/model-config
- 정해지는 순서: `CLAUDE_CODE_EFFORT_LEVEL` 환경 변수, 세션에서 고른 값(`/effort`, `/model`), `--effort`, 설정(`effortLevel`, `modelSettings`), 모델의 기본값. 사용자 설정 파일의 최상위 `effortLevel`은 "Opus 5.5, Sonnet 5.5, Haiku 5.5, Fable 5.2, and newer models"에서 무시된다. — https://code.claude.com/docs/en/model-config
- 품질 근거: "In Anthropic's testing, Opus 5.5 at `medium` matches or exceeds Opus 5 at `high` on coding and knowledge-work evaluations." — https://code.claude.com/docs/en/model-config
- 낮출 때의 대가: `medium`은 "On models with a higher default, reduces token usage for cost-sensitive work that can trade off some intelligence". `max`는 "may show diminishing returns and is prone to overthinking". — https://code.claude.com/docs/en/model-config
- `max`는 환경 변수로 정하지 않는 한 그 세션에만 적용된다. — https://code.claude.com/docs/en/model-config

## 8. 스킬 앞머리의 `model`, `effort`, `context: fork`

- `model`: "Model for the turn when you run this skill with `/name`. ... When Claude runs the skill, the session keeps its model." `context: fork`와 함께면 "the value is the forked subagent's per-invocation model". 해석: 스킬에 `model`을 적어도 Claude가 스스로 스킬을 고를 때는 모델이 바뀌지 않는다. 확실히 바꾸려면 `context: fork`로 서브에이전트에서 돌린다. — https://code.claude.com/docs/en/skills
- `effort`: "Effort level for the rest of the current turn. Overrides the session effort level, but not the `CLAUDE_CODE_EFFORT_LEVEL` environment variable. With `context: fork`, the value sets the forked subagent's effort level instead." — https://code.claude.com/docs/en/skills
- `context: fork`: "Claude Code starts a new subagent of the type set in the `agent` field and gives it the skill content as its prompt. The subagent doesn't see your conversation history". 이름과 달리 대화를 복제하는 fork가 아니다: "a skill with `context: fork` doesn't run in a fork of the current conversation". 기본으로 뒤에서 돌고 `background: false`면 결과를 기다린다. — https://code.claude.com/docs/en/skills
- 대화 fork와의 비용 차이: 대화를 복제하는 fork는 "Because a fork's system prompt and tool definitions are identical to the parent, its first request reuses the parent's prompt cache. Because of that reuse, a fork costs less than a fresh subagent for tasks that need the same context." 모델은 부모와 같다. — https://code.claude.com/docs/en/sub-agents

## 9. 생각 토큰은 출력으로 과금된다

- "Thinking tokens are billed as output tokens, and the default budget can be tens of thousands of tokens per request depending on the model." — https://code.claude.com/docs/en/costs
- "You can't turn off thinking on Opus 5.5, Sonnet 5.5, Haiku 5.5, or the Fable models, which always use extended thinking." 줄이는 수단은 effort다. — https://code.claude.com/docs/en/costs
- "You are charged for all thinking tokens generated, even when collapsed or redacted." — https://code.claude.com/docs/en/model-config

## 품질을 낮추지 않는다는 근거

| 수단 | 사용량 효과(문서) | 품질 근거 | 판정 |
| - | - | - | - |
| Opus 5.5를 기본 effort `medium`으로 | 기본값 | "Opus 5.5 at `medium` matches or exceeds Opus 5 at `high`" | 근거 있음(Anthropic 내부 시험, 비교 대상은 이전 모델) |
| 주 Sonnet + Opus advisor | Sonnet 단독 대비 작업당 -11.9% | Sonnet 단독 대비 +2.7%p(API 도구, 4.6 세대) | Sonnet 단독 대비만 근거 있음 |
| 주 Opus를 Sonnet + Opus advisor로 바꾸기 | "typically costs less than running the stronger model throughout"(수치 없음) | "near Opus-level"뿐, 점수 없음 | 근거 없음 |
| 주 Haiku + Opus advisor | Sonnet 단독 대비 -85% | Sonnet 단독보다 29% 낮다(BrowseComp) | 품질이 낮아진다는 근거가 있다 |
| 대화 fork(캐시 공유) | 새 서브에이전트보다 싸다 | 같은 모델, 같은 맥락 | 품질 변화 없음(같은 모델이라는 구조상 해석) |
| 장황한 작업을 서브에이전트로 | 주 대화 맥락을 아낀다. 서브에이전트 사용량은 별도로 든다 | 측정 없음 | 근거 없음 |
| 서브에이전트 `model: haiku`, Explore를 Haiku로 덮기 | 싼 모델 | 측정 없음 | 근거 없음 |
| `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` | 모든 서브에이전트를 한 모델로 | 측정 없음. 정의의 `model`을 무시한다 | 근거 없음 |
| `opusplan` | 실행을 Sonnet으로 | 측정 없음 | 근거 없음 |
| effort를 기본보다 낮추기 | 토큰이 준다 | 문서가 "trade off some intelligence"라고 적는다 | 품질이 낮아질 수 있다고 문서가 적는다 |

## 확인하지 못한 것

- 구독 요금제에서 Opus, Sonnet, Haiku가 사용 한도를 얼마씩 쓰는지의 비율. costs 문서는 Team과 Enterprise의 좌석 한도가 "a rolling five-hour window and a weekly window"로 다시 채워진다고만 적고 모델별 환산 비율은 싣지 않는다. 찾아본 곳: costs, model-config, advisor 문서 사본에서 "usage limit", "rate limit", "weekly" 검색, advisor 블로그. settings-reference와 env-vars 문서는 받지 않아 `advisorModel`의 세부 항목과 `CLAUDE_CODE_SUBAGENT_EFFORT`의 정의는 원문을 읽지 않았다.
- Claude Code의 `/advisor`를 쓴 품질 측정. 블로그의 수치는 API 도구의 것이다. 찾아본 곳: advisor 문서 전체, model-config의 effort 절, advisor 블로그 원문과 각주. (2026-12-13 덧붙임: 이 컴퓨터에서 직접 쟀다. `../2026-12-13-advisor/01_advisor_measured.md`)
- mod `agent.spawn` 훅의 인자 형식. 찾아본 곳: 받아 둔 사본 8개(advisor, costs, hooks, model-config, plugins-reference, settings, skills, sub-agents)에서 "agent.spawn" 검색, sub-agents 한 곳에만 있다. mod 참조 문서(https://code.claude.com/docs/en/plugins/mods/reference#subagents)는 받지 않았다.
