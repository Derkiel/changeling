# 설치

이 문서를 Claude Code에 주고 "이대로 설치해"라고 하면 된다. 사람이 직접 따라 해도 된다. 명령은 이 저장소 폴더에서 돌린다.

여기 적힌 명령은 2026-12-13에 macOS(Apple M1), Claude Code 2.1.346에서 그대로 돌려 본 것이다. 8번의 GitHub 경로만 돌려 보지 못했다. 옵션을 붙인 설치 명령은 임시 설정 폴더에서 돌렸고, 그때 의미 검색 내려받기는 건너뛰었다(내려받기는 기본 설치에서 한 번 실제로 돌렸다).

AI에게: 번호 순서대로 하고, 각 단계의 "확인"이 맞아야 다음으로 간다. 사용자에게 묻는 것은 2번 한 번뿐이다. 그 밖에는 묻지 않고 진행하고, 하지 못한 것은 마지막에 한꺼번에 알린다. 사용자의 `~/.claude/CLAUDE.md`는 동의 없이 고치지 않는다.

## 1. 전제

```
python3 --version
claude --version
git --version
node --version
```

확인: python 3.8 이상. `claude`가 없으면 두뇌만 만들어진다(5번 끝). git이 없으면 두뇌의 변경 기록, 되돌리기, 커밋 전 비밀값 검사가 빠진다. Node가 없으면 I Have ADHD와 ponytail이 빠진다.

## 2. 사용자에게 한 번 묻기

아래를 보여 주고 "이대로 설치해도 되는지"를 한 번 묻는다. 회사 컴퓨터라면 [GUIDE.md](GUIDE.md) 17장의 점검표를 함께 보여 준다.

이 설치가 컴퓨터에서 바꾸는 것:

| 무엇 | 어디 | 빼는 옵션 |
|---|---|---|
| 두뇌 폴더(git 저장소) | `~/changeling-brain` | `--brain <경로>`로 위치를 바꾼다 |
| 플러그인 두 개 등록 (`changeling`, 작업 현황 패널 `changeling-view`) | `~/.claude/settings.json`, `~/.claude/plugins/` | `--no-view` |
| 허용 규칙 세 줄 (두뇌 읽기, 두뇌 고치기, `changeling` 실행) | `~/.claude/settings.json`. 처음 고치기 전의 파일은 `settings.json.before-changeling`으로 남는다 | `--no-permissions` |
| 예약 실행 한 항목 (15분마다 `changeling tick`) | macOS는 `~/Library/LaunchAgents/com.changeling.tick.plist`, Linux는 systemd 사용자 타이머, Windows는 작업 스케줄러 | `--no-schedule` |
| 의미 검색 (가상환경, 라이브러리, KURE-v2 모델. macOS는 약 0.5GB를 내려받고 디스크 1.2GB를 쓴다(측정). Windows는 약 0.6GB, Linux는 PyTorch가 GPU용 라이브러리까지 받아 약 3.2GB를 내려받는다(PyPI의 파일 크기를 더한 값. 설치는 돌려 보지 않았다)) | `~/.changeling/dense/` | `--no-dense` |
| 코드 지도 (엔진 graphify와 그것이 쓰는 라이브러리를 PyPI에서 받는다. 이 컴퓨터에 ripgrep(`rg`. 폴더의 글자를 grep보다 빨리 찾는 검색 도구로, 엔진이 호출처를 맞춰 보는 데 쓴다)이 없으면 그것도 엔진의 가상환경에 함께 넣는다. macOS는 약 24MB를 내려받고 디스크 124MB를 쓴다(측정). Windows는 약 24MB, Linux는 약 30MB를 내려받는다(그 운영체제용 파일을 받아 잰 크기이고 설치는 돌려 보지 않았다). 파이썬 3.12가 없는 컴퓨터에서는 더 받는다(표 아래)) | `~/.changeling/codemap/` (엔진과 저장소별 지도. 12만 줄 저장소의 지도가 18MB였다) | `--no-codemap` |
| I Have ADHD 플러그인 (GitHub `ayghri/i-have-adhd`에서 받는다. 답을 결론부터 짧게) | `~/.claude/plugins/`, `~/.claude/.i-have-adhd-always` | `--no-companions` |
| ponytail 플러그인 (GitHub `DietrichGebert/ponytail`에서 받는다. 문제를 다 푸는 가장 작은 코드만 쓰게 한다) | `~/.claude/plugins/`, `~/.claude/.ponytail-statusline-nudged`. 쓰는 동안 ponytail이 `~/.claude/.ponytail-active`, `~/.claude/.ponytail-band`, `~/.claude/ponytail-modes/`, `~/.config/ponytail/`을 만든다 | `--no-companions` (I Have ADHD와 함께 빠진다) |
| 설정과 기록 | `~/.changeling/` | |

코드 지도의 크기는 uv와 파이썬 3.12가 이미 있는 컴퓨터에서 잰 값이다. 없는 컴퓨터에서는 아래만큼 더 받는다. 아래 경우는 모두 macOS의 임시 홈에서 설치해 쟀다.

- 파이썬 3.12가 없으면 uv가 받는다. 약 24MB를 `releases.astral.sh`에서 받아 `~/.local/share/uv/python/`에 둔다(디스크 68MB).
- uv가 없으면 `python3.12`나 `python3.13`으로 가상환경을 만든다(python3.13으로 만들면 `~/.changeling/codemap/`이 163MB가 된다). 둘 다 없으면 uv(약 17MB)를 PyPI에서 먼저 받고, 위와 같이 파이썬 3.12를 받는다.
- uv와 pip는 받은 파일을 자기 캐시(`~/.cache/uv/`, macOS의 `~/Library/Caches/pip/`)에도 둔다. uv의 캐시는 macOS에서 가상환경과 디스크를 나눠 쓴다(`du`로는 128MB가 따로 보인다). 캐시와 uv가 받은 파이썬은 코드 지도를 지워도 남는다.

의미 검색도 가상환경을 같은 방법으로 만든다.

넣을 허용 규칙은 아래 명령으로 미리 볼 수 있다. 아무것도 바꾸지 않는다.

```
python3 plugin/scripts/permissions.py show
```

사용자 지침 파일, 다른 플러그인, 훅이 이미 있는 환경이면 묻기 전에 있는 것을 보여 준다. 아무것도 바꾸지 않는다.

```
python3 plugin/scripts/changeling.py assets
```

설치 스크립트는 그것들을 끄거나 고치지 않는다. `겹침` 줄은 키트의 훅과 같은 이벤트에 훅을 거는 것이고, 둘 다 돈다. 지침 파일이나 다른 플러그인이 답 형식이나 작은 변경을 이미 정해 두었으면 `--no-companions`를 권한다(I Have ADHD와 ponytail이 같은 지시를 한 번 더 싣는다). 남길 것과 없앨 것은 첫 설정의 정착에서 흡수 설치로 고른다: 지침 파일은 두뇌로 옮기고 원래 자리에는 가져오기 한 줄을 두며, 자동 메모리는 두뇌로 들인 뒤 끄고, 장치가 있는 플러그인과 다른 도구의 훅은 그대로 두기를 권한다. 바꾼 것은 모두 백업되고 7번의 명령으로 되돌린다([GUIDE.md](GUIDE.md) 12.1절).

정할 것은 둘이고, 답이 없으면 기본값을 쓴다.

1. 두뇌를 둘 곳. 기본은 `~/changeling-brain`이다. 회사 자료가 쌓이므로 회사가 허용한 디스크여야 한다.
2. 회사 플레이북 이름 앞에 붙일 짧은 영문. 예: `acme`. 없으면 `proc`이 붙는다.

## 3. 설치

```
sh install.sh
```

답을 반영하려면 옵션을 붙인다.

```
sh install.sh --brain ~/work-brain --prefix acme
```

회사에서 막힌 것이 있으면 그 부분만 뺀다. 옵션은 함께 쓸 수 있다.

```
sh install.sh --no-dense
sh install.sh --no-codemap
sh install.sh --no-schedule
sh install.sh --no-companions
sh install.sh --no-view
sh install.sh --no-permissions
```

확인: 출력 끝의 점검 결과에 `✓ 플러그인 켜짐`, `✓ 두뇌`, `✓ 권한 규칙 있음`, `✓ 예약 실행: 켜짐`, `✓ 의미 검색`, `✓ 코드 지도`가 있다. 하지 못한 것이 있으면 "하지 못한 것:" 아래에 줄로 나온다. 그 줄을 사용자에게 그대로 알린다. 내려받기나 예약 실행이 실패해도 나머지는 설치되고 동작한다.

스크립트는 여러 번 돌려도 결과가 같고, 이미 있는 두뇌 파일은 덮어쓰지 않는다. 마켓플레이스 추가가 막힌 환경이면 스크립트가 알아서 `~/.claude/skills/changeling`에 복사하는 방식으로 바꾼다. 처음부터 그 방식으로 하려면:

```
sh install.sh --mode skills-dir
```

API 키나 회사 클라우드 계정(Bedrock, Vertex, Foundry)으로 쓰는 환경이면 뒤에서 도는 실행은 쓴 만큼 과금된다. 그런 환경에서는 사용자가 허락하기 전까지 뒤 실행이 돌지 않는다. 허락하려면 설치할 때 옵션을 붙인다(실행 한 번에 상한 1달러).

```
sh install.sh --metered-ok yes
```

## 4. 점검

```
python3 plugin/scripts/changeling.py doctor
```

확인할 줄:

- `✓ 플러그인 켜짐`
- `✓ 권한 규칙 있음`. `△ 권한 규칙 없음`이면 그 줄에 적힌 명령을 돌린다(넣지 않기로 한 경우는 그대로 둔다).
- `✓ 회사 관리 설정 파일 없음` 또는 `막는 항목 없음`. 막는 항목이 나오면 그 이름을 사용자에게 그대로 알리고 6번으로 간다.
- `✓ 예약 실행: 켜짐`
- `✓ 의미 검색: …`. 설치에 실패했으면 글자 검색으로 동작하고 뒤에서 다시 시도한다.
- `✓ 코드 지도: …`. 설치에 실패했으면 코드는 grep으로 찾고 뒤에서 다시 시도한다.
- `△ 세션 시작 훅이 돈 기록이 없습니다`는 설치 직후에는 정상이다. 새 세션을 한 번 연 뒤 다시 돌리면 `✓ 세션 시작 훅 마지막 실행: <시각>`으로 바뀌어야 한다. 그대로면 훅이 막힌 것이니 6번으로 간다.
- "쓴 만큼 과금됩니다"라는 줄이 나오면 3번 끝의 설명을 사용자에게 알린다.

## 5. 첫 설정

새 Claude Code 세션을 열고 한 번 실행한다.

```
/changeling:setup
```

역할, 회사 문서의 위치, 되풀이하는 업무를 묻고, 이 컴퓨터에 이미 있는 자료(문서 폴더, 다른 AI 도구의 메모와 스킬)를 훑어 무엇을 들일지 보여 준 뒤 옮기기 시작한다. 옮기는 일은 뒤에서 이어지고, 며칠에 걸쳐 끝난다.

그 뒤로는 따로 할 일이 없다. 평소처럼 일을 시키면 된다. 저장하라고 하거나 정리를 시키지 않아도 된다.

Claude Code를 쓰지 않는 환경에서는 두뇌만 만든다.

```
sh install.sh --mode brain-only
```

그다음 `python3 plugin/scripts/changeling.py agents`가 내는 글을 쓰는 AI 도구의 지침 파일(AGENTS.md 등)에 넣는다. 두뇌 안의 도구 사본으로 세션 시작 글을 읽게 하는 글이다(GUIDE 18.1절). 이 방식은 Claude Code 밖에서 시험하지 않았다.

## 6. 훅이 막힌 회사 (사용자에게 묻기)

`~/.claude/CLAUDE.md`에 아래 한 줄을 넣어도 되는지 묻고, 동의하면 넣는다. 경로는 두뇌 위치에 맞춘다.

```
@~/changeling-brain/SKILL.md
```

두뇌 사용법이 세션마다 실린다. 세션 시작 지도, 관련 페이지 알림, 교정 감지는 훅이 하는 일이어서 빠진다. 예약 실행이 허용되면 정리는 그대로 뒤에서 돈다.

## 7. 끄기, 갱신, 제거

| 하려는 것 | 명령 |
|---|---|
| 뒤에서 도는 정리를 알림으로 바꾸기, 끄기 | `python3 plugin/scripts/changeling.py init --auto-dream nudge`, `python3 plugin/scripts/changeling.py init --auto-dream off` |
| 다시 켜기 | `python3 plugin/scripts/changeling.py init --auto-dream auto` |
| 예약 실행 빼기, 다시 넣기 | `python3 plugin/scripts/changeling.py schedule remove`, `python3 plugin/scripts/changeling.py schedule install` |
| 의미 검색 끄기, 켜기, 지우기 | `python3 plugin/scripts/dense_setup.py off`, `python3 plugin/scripts/dense_setup.py on`, `python3 plugin/scripts/dense_setup.py remove` |
| 코드 지도 끄기, 켜기, 지우기 | `python3 plugin/scripts/codemap_setup.py off`, `python3 plugin/scripts/codemap_setup.py on`, `python3 plugin/scripts/codemap_setup.py remove` |
| 코드 지도의 상태 보기 | `python3 plugin/scripts/changeling.py code status` |
| ponytail만 빼기 | `claude plugin uninstall ponytail@ponytail` |
| 지금 상태 보기 | `python3 plugin/scripts/changeling.py status` |
| 흡수 설치의 항목 보기, 되돌리기 | `python3 plugin/scripts/changeling.py adopt plan`, `python3 plugin/scripts/changeling.py adopt undo` |

갱신: 저장소를 새로 받은 뒤 설치 스크립트를 다시 돌린다. 옵션 없이 돌리면 꺼 두거나 지운 코드 지도와 빼 둔 ponytail이 다시 들어온다. 그대로 두려면 `--no-codemap`, `--no-companions`를 붙여 돌린다.

제거: 설치 때 넣은 것만 지운다. 플러그인 두 개, 스킬 연결, 허용 규칙, 예약 실행, 이 설치가 넣은 I Have ADHD와 ponytail이 지워진다. 두뇌 폴더와 `~/.changeling`(설정, 기록, 의미 검색 모델, 코드 지도의 엔진과 지도)은 남는다. 코드 지도는 `python3 plugin/scripts/codemap_setup.py remove`로 지운다. ponytail이 쓰는 동안 만든 파일(2번 표)도 남는다.

```
sh uninstall.sh
```

설치 스크립트는 키트를 `~/.changeling/kit`에 복사하고(설치본) 플러그인, 훅, 예약 실행이 모두 그 사본에서 돈다. 저장소 폴더를 고치거나 옮기거나 브랜치를 바꿔도 쓰고 있는 설치본은 그대로다. 고친 것을 쓰려면 `sh install.sh`를 다시 돌린다. 새 사본을 옆에 다 만든 뒤 바꿔 넣으므로, 복사가 중간에 실패해도 쓰던 설치본은 그대로다. 제거하면 설치본도 지워진다. 예전처럼 저장소 폴더를 그대로 읽게 하려면 `sh install.sh --live`로 설치한다(고친 것이 다음 세션부터 모든 세션에 실린다).

## 8. GitHub에서 바로 설치 (저장소를 올린 뒤)

저장소를 GitHub에 올리면 내려받지 않고 설치할 수 있다. 아직 올리지 않아 이 경로는 돌려 보지 않았다.

```
claude plugin marketplace add <계정>/changeling
claude plugin install changeling@changeling --scope user
```

이 경로에서는 `install.sh`를 거치지 않으므로 허용 규칙, 예약 실행, 의미 검색, 코드 지도, I Have ADHD와 ponytail이 들어가지 않는다. 새 세션에서 `/changeling:setup`을 실행하면 두뇌가 만들어지고, 나머지를 넣을지 묻는다.

## 9. 키트 자체를 시험하기

```
python3 -m unittest discover -s tests
sh tests/test_install.sh
claude plugin validate ./plugin --strict
claude plugin test ./view
```

위의 넷은 임시 폴더만 쓰고 실제 설정을 건드리지 않는다. 구독 사용량도 쓰지 않는다.

설치 테스트에 `ONLINE=1`을 붙이면 I Have ADHD, ponytail, 코드 지도 엔진을 임시 홈에 실제로 받아 설치와 제거까지 확인한다. 27초 걸렸다.

```
ONLINE=1 sh tests/test_install.sh
```

실제 세션에서 훅, 스킬, 허용 규칙, 첫 설정, 학습, 뒤 정리, 시험, 웹 조사, 흡수, 정착, 이미 세팅된 환경에 얹기, 흡수 설치와 되돌리기, 되풀이되는 일, 바뀐 원본 다시 읽기, 스킬 제안 고치기, 오래 걸리는 명령 둘을 함께 돌리기, 배운 프로세스의 기준이 다른 일에 닿기가 되는지까지 보려면 아래를 돌린다. 스물네 단계를 서로 기대지 않는 묶음 여섯으로 나눠 동시에 돌린다. 세션을 서른 번쯤 열고 구독 사용량을 쓴다. 3분 37초 걸렸다(사용량은 GUIDE.md 19장). 임시 두뇌를 쓰고 MCP 서버와 커넥터는 끈 채로 돈다. 이 컴퓨터의 사용자 설정(전역 CLAUDE.md, 다른 플러그인, 훅)은 싣지 않는다. 키트만으로 되는지를 보려는 것이다. 쓰던 설정 옆에서도 도는지 보려면 `USERCONF=1`을 붙인다. 실제 두뇌와 설정은 바꾸지 않지만, 시험 세션의 기록이 `~/.claude/projects` 아래에 남는다.

```
sh tests/live_check.sh
```

모델을 바꾸거나(기본 sonnet) 일부 단계만 돌릴 수 있다. 단계를 고르면 고른 단계만 차례로 돈다. `KEEP=1`을 붙이면 임시 폴더가 남아 세션이 쓴 두뇌를 열어 볼 수 있다.

```
MODEL=haiku ONLY="1 6" KEEP=1 sh tests/live_check.sh
```

함께 설치하는 플러그인(ponytail 같은 것)을 같이 실은 채로도 도는지 보려면 `WITH_PLUGIN`에 그 플러그인 폴더를 준다. 그 플러그인의 훅이 쓰는 파일은 이 점검이 임시 폴더로 돌리지 못하므로, 상태 파일의 자리를 임시 폴더로 바꾼 복사본을 준다.

키트가 실제로 일을 낫게 하는지는 아래로 잰다. 같은 일 네 개를 키트 없음, 같은 사실을 CLAUDE.md에 적은 경우, 빈 두뇌, 배운 두뇌에서 시키고 회사 사실을 맞혔는지, 교정받은 형식을 지켰는지, 턴과 토큰을 표로 낸다. 세션 16번을 열고 구독 사용량을 쓴다(GUIDE 19.9절).

```
python3 tests/value_check.py
```

```
WITH_PLUGIN=<플러그인 폴더> ONLY="1 2b 3 6" sh tests/live_check.sh
```

의미 검색을 실제 모델로 끝까지 보려면 아래를 돌린다. 약 0.5GB를 내려받아 임시 폴더에 풀고(1.2GB) 끝나면 지운다. 3~4분 걸린다.

```
sh tests/dense_check.sh
```

코드 지도를 실제 엔진으로 끝까지 보려면 아래를 돌린다. 설치, 세션 시작 뒤 지도 만들기, 다음 세션에 실리는 안내문, 조회의 답(ripgrep이 없는 컴퓨터의 길도), 고친 파일 다시 뽑기, 작업트리, 엔진이 홈과 저장소에 아무것도 쓰지 않는지를 본다. 약 25MB를 내려받아 임시 폴더에 풀고(약 125MB) 끝나면 지운다. uv로 받은 파일은 uv의 캐시에 남는다. 36~43초 걸렸다.

```
sh tests/codemap_check.sh
```

`LIVE=1`을 앞에 붙이면 끝에 실제 세션을 하나 더 열어 세션이 지도를 쓰는지 본다(구독 사용량을 쓴다). `LIVE=1 sh tests/codemap_check.sh`는 79초 걸렸다. 이미 설치된 엔진을 빌려 쓰는 `CODEMAP_HOME=<설치된 홈>`과 함께 붙여서도 돌렸다.

## 10. 설치한 채로 키트를 고치기

설치해서 매일 쓰면서 이 폴더에서 키트를 계속 고칠 수 있다. 쓰는 설치본(`~/.changeling/kit`)과 고치는 원본(이 폴더)이 나뉘어 있어서, 반쯤 고친 훅이나 정리가 다른 프로젝트의 세션과 예약 실행에 들어가지 않는다.

1. 고친다. 단위 테스트와 설치 테스트는 임시 폴더만 쓰므로 설치된 상태에서 그대로 돌린다(9장).
2. 고치는 중인 것을 실제 세션으로 보려면 `./dev.sh`를 쓴다. 이 폴더의 플러그인을 실은 Claude Code 세션을 열고, 두뇌와 설정은 임시 자리(`.dev/`, git 에 들어가지 않는다)를 쓴다. 설치된 changeling 은 그 세션에서만 이 폴더의 것으로 바뀐다. 실제 `~/.changeling`, 두뇌, 예약 실행은 건드리지 않는다. 뒤 정리는 알리기만 하고, 의미 검색과 코드 지도는 임시 자리에 없어서 글자 검색과 grep으로 돈다.

```
./dev.sh
./dev.sh --fresh
./dev.sh -- -p "할 일"
```

   도구만 임시 자리로 돌릴 때는 환경 변수를 받아 쓴다.

```
eval "$(./dev.sh env)"
python3 plugin/scripts/changeling.py status
```

   `dev.sh`가 claude에 넘기는 인자와 환경, 실제 설정을 건드리지 않는 것은 설치 테스트가 가짜 claude로 확인한다. 로그인한 실제 세션으로는 아직 열어 보지 않았다.
3. 다 고쳤으면 `sh install.sh`를 다시 돌려 설치본을 바꿔 넣는다. 떠 있는 세션은 다음 훅부터 새 설치본을 쓴다.

이 폴더에서 일하는 세션에도 설치된 changeling 이 실린다(실제 두뇌를 쓰고, 고쳐 준 것을 교훈으로 남긴다). 쓰면서 고치는 것이 목적이라 그대로 두었다. 이 폴더에서만 끄려면 `.claude/settings.local.json`의 `enabledPlugins`에 `"changeling@changeling": false`를 넣는다(Claude Code 문서의 우선순위 규칙에 따른 것이고, 돌려 보지는 않았다).

## 11. Claude 프로젝트에서 쓰기

Claude 프로젝트의 스레드는 클라우드에서 돌고, 사용자 컴퓨터에는 프로젝트에 연결한 폴더로만 닿는다. 그래서 세 가지 경우가 다르다.

| 스레드가 컴퓨터에 닿는 방식 | changeling |
|---|---|
| Remote Control (사용자 컴퓨터에서 Claude Code 가 돈다) | 이 컴퓨터에 설치된 그대로 돈다. 훅, 두뇌, 예약 실행 모두 같다. 두뇌가 프로젝트 폴더 밖에 있어도 설치 때 넣은 허용 규칙으로 읽고 쓴다. 실제 Remote Control 세션으로는 아직 확인하지 않았다. |
| 폴더 접근 (클라우드의 Claude 가 연결한 폴더만 읽고 쓴다) | 훅이 돌지 않고 `~/.changeling`에도 닿지 않는다. 두뇌 폴더를 프로젝트에 연결하면, 두뇌 안의 도구 사본(`<두뇌>/.changeling/tool`)으로 도구와 스킬 절차를 쓴다. |
| 클라우드만 (연결한 폴더 없음) | 두뇌를 비공개 git 원격에 올려 두고 그 저장소를 프로젝트에 넣으면, 스레드가 클론을 두뇌로 읽고 남긴 것을 보낸다(아래 "클라우드 스레드"). |

두뇌 안의 도구 사본은 설치 때 만들어지고, 세션을 열 때 키트가 바뀌었으면 새로 맞춰진다. git 에는 들어가지 않는다. 사본은 `~/.changeling`의 설정 없이도 자기가 놓인 두뇌를 찾는다. 프로젝트에 붙여 넣을 지침과 연결할 폴더는 아래 명령이 알려 준다.

```
python3 plugin/scripts/changeling.py project
```

지침은 스레드가 일을 시작할 때 두뇌의 도구로 `context`를 돌려 세션 시작 글(훅이 싣는 것과 같다)을 읽게 한다. 폴더 접근에서는 파일을 지울 수 없어서 git 이 잠금 파일을 남기고, 그러면 원래 컴퓨터에서도 두뇌의 커밋이 모두 막힌다. 그래서 도구는 파일을 지울 수 없는 곳에서는 커밋하지 않고, 고친 내용은 원래 컴퓨터의 다음 정리나 커밋에 들어간다. 폴더 접근에서는 세션 끝의 자동 정리와 사용자 지적 감지가 돌지 않는다. 지침이 고쳐 준 것을 `changeling correction "<사용자 말 그대로>"`로 남기게 하고, 원래 컴퓨터의 다음 정리가 그것을 교훈과 시험 문제로 만든다. 지침에는 두뇌와 프로젝트 메모리가 맡을 것(회사 지식은 두뇌, 그 프로젝트의 진행은 프로젝트 메모리)도 들어 있다. 까닭은 GUIDE 18.2~18.4절에 있다.

사본을 쓰지 않으려면 지운다. 세션을 열어도 다시 만들지 않는다. 다시 켜려면 `project`를 다시 돌린다.

```
python3 plugin/scripts/changeling.py project --off
```

### 클라우드 스레드

두뇌를 회사가 허락한 비공개 저장소에 올린다. 이 저장소에 회사 지식이 올라가므로 회사 규정에 맞는지 먼저 확인한다.

```
python3 plugin/scripts/changeling.py remote set git@github.com:<회사>/<이름>-brain.git
python3 plugin/scripts/changeling.py project --cloud
```

`project --cloud`가 그다음 순서(프로젝트 설정에 저장소 넣기, 클라우드판 플러그인 올리기, 코드 저장소에 기준 넣기, 프로젝트 지침에 붙일 글, 프로젝트 메모리를 거둬 오는 예약 작업)를 알려 준다. 클라우드 스레드는 두뇌 클론에서 읽기만 하고, 회사 지식(`inbox/`)과 교정(`changeling correction`)을 `changeling remote send`로 보낸다. 이 컴퓨터의 예약 실행이 15분마다 그것을 받아 정리하고 두뇌를 올린다. 페이지나 규칙을 고쳐 보낸 것은 들이지 않고 남겨 두며 `remote status`와 다음 세션 시작 글이 알린다. 끄려면 `remote off`.

claude.ai에 올릴 클라우드판 플러그인은 아래로 만든다. `claude.ai/customize/plugins`에서 Upload plugin으로 올리면 프로젝트의 클라우드 스레드에서도 훅이 돌아 세션 시작 글이 실린다. 이 컴퓨터에는 설치한 쪽이 이겨 두 번 돌지 않는다. 까닭은 GUIDE 18.8절에 있다.

```
python3 tools/cloud_plugin.py build
```
