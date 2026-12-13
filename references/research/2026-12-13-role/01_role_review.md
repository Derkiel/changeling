# changeling의 역할을 처음부터 다시 보기 (2026-12-13)

- 사용자가 물었다: Claude Code 프로젝트와 Claude의 최신 기능을 감안하면 이 저장소가 어떤 역할을 어떻게 하면 좋은가, 조사한 자료가 잘 적용되었는가, 더 잘 적용할 길이 있는가. 앞의 목록(`research/2026-12-13-projects/`)을 다시 확인하지 말고 따져 보라는 주문이었다. 검토 문서는 Claude Docs "changeling 역할 재검토"에 있다. 사용자는 그 목록의 P0와 P1을 모두 하자고 했다.
- 결론: 두뇌의 값(지식의 상태와 근거, 교정이 시험이 되는 고리, 프로젝트를 넘는 기억)은 Claude에 아직 없다. 그런데 그 값이 맥의 터미널과 Remote Control에서만 돌았고, 사용자가 실제로 일하는 Claude 프로젝트의 클라우드 스레드에는 하나도 닿지 않았다. 그래서 두뇌를 비공개 git 원격으로 나누고(`changeling remote`), claude.ai에 올릴 수 있는 클라우드판 플러그인을 만들고(`tools/cloud_plugin.py`), 키트의 값을 재는 도구(`tests/value_check.py`)를 넣었다(GUIDE 18.8절).

## 1. 근거 (열어 본 것)

- Claude Code 문서 "Plugin loading reference"(https://code.claude.com/docs/en/plugins/loading.md): claude.ai 계정이나 조직에 켠 플러그인은 터미널, Cowork, 클라우드 세션, 프로젝트 스레드에 `<이름>@synced`로 내려온다. 터미널에서는 훅까지 싣는다고 적혀 있고 클라우드 세션의 훅은 적혀 있지 않다. 같은 이름이면 그 컴퓨터에서 켠 다른 출처의 플러그인이 이기고 내려온 쪽은 실리지 않는다("Name conflicts" 5번). `--setting-sources`에서 `user`를 빼면 내려온 플러그인을 싣지 않는다.
- claude.com 문서 "Plugin feature support across platforms": 맨 위 `bin/`이 있는 플러그인은 claude.ai 채팅과 Cowork가 받지 않는다(오류 "Plugin contains a top-level bin/ directory"). changeling 플러그인에는 `bin/changeling`이 있었다.
- claude.com 문서 "Plugins for your organization": 조직 소유자가 비공개 GitHub 마켓플레이스 저장소를 동기화하고 플러그인마다 공개 범위(Not available, Available, Installed by default, Required)를 고른다. 플러그인 자리는 `./` 상대 경로여야 한다.
- Claude Code 문서 "Claude Projects", "Claude Code on the web": 클라우드 스레드는 저장소의 `CLAUDE.md`, `.claude/rules/`(경로 규칙은 그 파일을 만질 때), 스킬·에이전트·명령을 싣고, 저장소의 `.claude/settings.json` 훅·권한·환경과 `.mcp.json`은 싣지 않는다. 클라우드 세션에는 `CLAUDE_CODE_REMOTE=true`가 있고 저장소는 `/home/user/<저장소>`에 복제된다. SessionStart 훅에는 `CLAUDE_ENV_FILE`이 주어진다.

## 2. 직접 확인한 것

- 2026-12-13 훅만 있는 시험 플러그인(`python3 tools/cloud_plugin.py probe`)을 사용자가 claude.ai 계정에 올렸다. 이미 돌고 있던 프로젝트의 클라우드 세션(코디네이터)에 내려와 SessionStart와 UserPromptSubmit 훅이 돌았다. `entrypoint`는 `remote_projects`, 작업 폴더는 `/home/user`, SessionStart에만 `CLAUDE_ENV_FILE`이 있었고, 플러그인 자리는 `~/.claude/plugins/synced/<조직>_<계정>/changeling-probe`였다. 스킬도 `changeling-probe:probe-report`로 보였다.
- 두뇌 원격의 보내기와 받기는 임시 맨 저장소로 단위 테스트(`RemoteTest` 8개)와 손으로 한 번 봤다. 처음 손으로 돌렸을 때 클라우드에서 남긴 교정이 `log.md`에 한 줄을 써서 모든 브랜치가 들어가지 않았다. 클라우드 세션에서는 `log.md`에 쓰지 않게 고쳤다. 비밀값이 든 브랜치를 되돌릴 때 색인에 파일이 남던 것도 테스트가 찾아 고쳤다.
- 두 zip(`changeling-cloud.zip`, `changeling-probe.zip`)은 `claude plugin validate`를 통과했다.
- 이 클라우드 컨테이너에서는 `tests/value_check.py`의 세션이 "Not logged in"으로 돌지 않았다(세션 변수를 빼면 로그인이 함께 빠진다). 맥에서 돌린다.

## 3. 자료가 잘 적용되었는가

- 검토 문서의 표에 카드별로 적었다. 요약: 교정이 시험이 되는 고리, 상태와 근거, 서브에이전트 평가자는 자료대로 들어가 있다. 덜 된 것은 "같은 실수를 다시 하는가"를 잰 적이 없다는 것(그래서 `value_check.py`), 그리고 자료 대부분이 가정한 로컬 터미널이 사용자의 실제 작업 자리가 아니게 됐다는 것이다.

## 4. 확인하지 못한 것

- 실제 GitHub 비공개 저장소와 실제 프로젝트 스레드로 두뇌 원격을 돌린 것. 클라우드판 zip을 올려 세션 시작 글이 실리는 것.
- `value_check.py`의 결과(맥에서 돌릴 차례다).
