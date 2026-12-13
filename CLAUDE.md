# Changeling

회사에서 AI Native로 일하는 환경을 설치하는 키트다. 설계와 근거는 `GUIDE.md`, 설치는 `SETUP.md`에 있다.

- `plugin/`: Claude Code 플러그인. 훅(`hooks/hooks.json`), 스킬(`skills/`), 서브에이전트(`agents/`), 도구(`scripts/changeling.py`), 코드 지도(`scripts/codemap.py`, 엔진의 잠금 파일은 `codemap/`), 두뇌 템플릿(`templates/brain/`).
- `references/`: 이 키트를 만드는 데 쓴 자료. 사용자가 새 자료(링크, 게시물, 글)를 주면 `references/README.md`의 "새 자료가 들어오면" 순서를 따른다.
- `view/`: 작업 현황 패널(Claude Code mod, 이름 `changeling-view`). 고친 뒤에는 `claude plugin validate ./view --strict`와 `claude plugin test ./view`를 돌린다.
- `install.sh`, `uninstall.sh`, `dev.sh`: 설치, 제거, 개발 모드.
- `tests/`: 고친 뒤에는 `python3 -m unittest discover -s tests`를 돌린다. 설치 스크립트를 고쳤으면 `sh tests/test_install.sh`도 돌린다. 둘 다 임시 폴더만 쓴다.
  훅, 규약, 스킬을 고쳤으면 `sh tests/live_check.sh`(실제 세션을 띄워 구독 사용량을 쓴다. 묶음 여섯을 동시에 돌려 3~4분 걸린다. 일부만 돌리려면 `ONLY="1 6"`. 이 컴퓨터의 사용자 설정은 싣지 않고 돈다. 통과한 까닭이 키트가 아니라 개인 지침일 수 있어서다), 의미 검색을 고쳤으면 `sh tests/dense_check.sh`(약 0.5GB를 받아 임시 폴더에 1.2GB로 푼다), 코드 지도를 고쳤으면 `sh tests/codemap_check.sh`(약 25MB를 받아 임시 폴더에 약 125MB로 푼다)도 돌린다. 키트가 일을 낫게 하는지는 `python3 tests/value_check.py`(실제 세션 16번, 구독 사용량을 쓴다)로 잰다.
- `tools/cloud_plugin.py`: claude.ai에 올릴 클라우드판 플러그인(맨 위 `bin/` 없음)과 훅 시험 플러그인. 클라우드 세션에서 두뇌 원격의 클론으로 도는 길은 `RemoteTest`가 본다(GUIDE 18.8절).

설치한 채로 고치기

- 설치본은 `~/.changeling/kit`이고 이 폴더와 나뉘어 있다. 이 폴더를 고쳐도 쓰고 있는 설치에는 들어가지 않는다. 반영은 `sh install.sh`를 다시 돌린다.
- 고치는 중인 것을 실제 세션으로 볼 때는 `./dev.sh`를 쓴다(임시 두뇌와 설정 `.dev/`). 실제 두뇌에서 시험하지 않는다.
- 훅이 돌지 않는 곳(Claude 프로젝트의 폴더 접근)에서는 두뇌 안의 도구 사본(`<두뇌>/.changeling/tool`)이 쓰인다. 도구를 고칠 때 이 사본으로도 돌아야 한다(`tests/test_changeling.py`의 `ProjectTest`).

지킬 것

- `changeling.py`는 표준 라이브러리만 쓴다. 동작을 바꾸면 테스트를 함께 고친다.
- 스킬, 템플릿, 문서는 한국어 "~한다" 문체로 쓴다. 문서에 적는 명령은 실제로 돌려 본 것만 적는다.
- 사용자의 실제 `~/.claude`, `~/.changeling`, 두뇌 폴더에서 시험하지 않는다. `CLAUDE_CONFIG_DIR`, `CHANGELING_HOME`, `CHANGELING_BRAIN`을 임시 폴더로 잡는다.
- 운영체제의 예약 실행도 실제 것에 올리지 않는다. 테스트처럼 가짜 `launchctl`을 PATH 앞에 두고 `CHANGELING_LAUNCHD_DIR`을 임시 폴더로 잡는다.
- `references/raw/`는 git에 넣지 않는다.
- 두뇌 템플릿(`plugin/templates/brain/`)을 고쳤으면 커밋 전에 `python3 tools/template_history.py`를 돌린다. 이미 만든 두뇌가 손대지 않은 지난 판을 새 판으로 받게 하는 목록이다(`changeling upgrade`).
- 확정 지문(`body_sha`)의 계산을 바꾸면 이미 확정된 페이지가 모두 "확정한 뒤 내용이 바뀐 페이지"로 나온다. 바꿀 때는 옛 계산으로 맞는 페이지를 바뀐 것으로 치지 않게 함께 고친다.
