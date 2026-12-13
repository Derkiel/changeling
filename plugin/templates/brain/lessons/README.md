# lessons

사용자가 고쳐 준 것, 검증에서 떨어진 것을 교훈으로 남긴다. 한 건이 파일 하나다.

- 만들기: `changeling new lesson <이름> --desc "<무엇을 배웠나>"`
- 사용자 말은 그대로 옮겨 적는다. 요약하지 않는다.
- 효과가 없었던 시도도 지우지 않는다. 같은 시도를 되풀이하지 않기 위한 기록이다.
- 교훈마다 시험 문제를 하나 보탠다: `changeling exam add --q "<그때의 요청>" --a "<맞는 답에 들어갈 것>" --source "[[교훈 이름]]"`. 그 문제를 시험에서 두 번 이어서 맞히면 도구가 교훈을 `validated`로 올린다.
- 상태와 효과 기록: `changeling lesson <이름> applied|reverted|helped|hurt --note "<근거>"`
- 한 저장소에만 맞는 교훈은 머리에 `repo:`를 적고, 고친 곳은 그 저장소 안(`.claude/rules/`, `CLAUDE.md`, 검사)에 제안한다. 두뇌의 `rules.md`는 모든 저장소의 세션에 실린다.
- 절차는 `changeling:retro` 스킬에 있다.
