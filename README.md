# Changeling

회사에서 AI Native로 일하기 위한 환경을 한 번에 설치하는 키트다. Claude Code에 설치하고 첫 설정을 한 번 하면, 그 뒤로는 따로 챙기지 않아도 다음이 저절로 돈다.

- 프로젝트와 세션이 바뀌어도 유지되는 두뇌 폴더에 업무 도메인 지식, 회사 플레이북, 작업 기억, 교훈, 참고자료가 쌓인다. 저장하라고 말하지 않아도 일하면서 적는다.
- 진행 중인 것과 확정된 것을 상태로 구분한다. 확정은 사용자가 한 말이 근거로 있어야 된다.
- 배운 프로세스의 기준은 그 앞의 일에도 닿는다. 런치 리뷰를 배워 두면 구현, 설계 리뷰, 코드 리뷰를 시킬 때 그 기준이 함께 실린다.
- 사용자가 고쳐 주면 그 자리에서 고치고, 교훈과 규칙으로 남기고, 시험 문제로 만들어 같은 지적이 다시 나오는지 이레마다 스스로 시험한다.
- 세션이 끝난 뒤의 정리, 모르는 것의 조사, 되풀이되는 일의 초안은 세션을 열어 두지 않아도 뒤에서 돈다.
- 받아 둔 회사 문서가 바뀌면 시키지 않아도 다시 읽어, 그 문서에서 온 값을 고치고 옛 값을 남긴다. 확정된 값은 바꾸지 않고 확인을 받는다.
- 한국어로 돌려 말해도 찾는다. 글자 검색에 한국어 의미 검색 모델(KURE-v2, 이 컴퓨터에서만 돈다)을 더했고, 모델은 명령 하나로 바꾼다.
- 코드 파일이 20개 이상인 git 저장소에서 세션을 열면 함수와 호출 관계를 뽑은 코드 지도를 뒤에서 만들어 두고, 고친 파일만 다시 뽑는다. 실행 흐름이나 고치면 영향받는 곳은 이 지도로 찾는다. 코드는 이 컴퓨터에서만 읽고, 지도를 만드는 데 모델도 망도 쓰지 않는다.
- 코드를 쓸 때는 문제를 다 푸는 가장 작은 코드만 쓴다(함께 설치하는 ponytail 플러그인). 있는 코드와 표준 라이브러리를 먼저 쓰고, 시키지 않은 추상화와 옵션을 만들지 않는다.
- 남의 스킬이나 일하는 방법을 주면 덧붙이지 않고 이미 있는 구조에 녹인다.
- Claude 프로젝트의 클라우드 스레드에서도 쓴다. 두뇌를 비공개 git 저장소로 나누면 스레드가 그 클론을 읽고, 남긴 지식과 교정은 이 컴퓨터가 받아 정리한다(GUIDE 18.8절).

## 설치

```
sh install.sh
```

그다음 새 Claude Code 세션에서 `/changeling:setup`을 한 번 실행한다. 설치가 컴퓨터에서 바꾸는 것, 회사에서 막힌 부분을 빼는 옵션, 끄는 방법은 [SETUP.md](SETUP.md)에 있다. 이 문서를 Claude Code에 주고 "이대로 설치해"라고 해도 된다.

필요한 것: Python 3.8 이상, Claude Code. git이 있으면 두뇌의 변경 기록이 남고 되돌릴 수 있다. 의미 검색은 약 0.5GB를 내려받아 디스크 1.2GB를 쓰고(Linux는 약 3.2GB를 내려받는다), 코드 지도는 약 25MB를 내려받아 디스크 약 125MB를 쓴다(파이썬 3.12가 없는 컴퓨터에서는 그것도 받는다. [SETUP.md](SETUP.md) 2번). I Have ADHD(답을 결론부터 짧게)와 ponytail(코드를 작게) 플러그인은 Node가 있어야 한다. 모두 빼고 설치할 수 있다.

## 문서

| 파일 | 내용 |
|---|---|
| [GUIDE.md](GUIDE.md) | 무엇을 왜 이렇게 만들었는지, 저절로 도는 것, 기능별 설명, 회사에 들이기 전 점검, 확인한 것과 확인하지 못한 것 |
| [SETUP.md](SETUP.md) | 설치 순서. Claude Code에 주고 그대로 설치하게 할 수 있다 |
| [references/INDEX.md](references/INDEX.md) | 이 키트의 근거가 된 자료의 색인 |
| [references/README.md](references/README.md) | 새 자료를 더하는 방법 |
| [plugin/eval/search/README.md](plugin/eval/search/README.md) | 한국어 검색 평가 세트와 측정 결과, 모델을 바꾸는 순서 |

## 구성

```
plugin/                      Claude Code 플러그인 (이름: changeling)
├── hooks/hooks.json         훅 5개
├── skills/                  스킬 14개
├── agents/                  서브에이전트 3개 (evaluator, reader, librarian)
├── scripts/changeling.py    두뇌 도구. 표준 라이브러리만 쓴다
├── scripts/permissions.py   허용 규칙 넣고 빼기
├── scripts/models.py        모델 절약 구성 넣고 되돌리기 (선택)
├── scripts/extract.py       문서 파일(docx, pptx, xlsx, hwpx 등)에서 글 뽑기
├── scripts/survey.py        이 컴퓨터에 있는 자료 훑기 (정착할 때)
├── scripts/dense*.py        의미 검색: 설치와 모델 바꾸기, 서버, 연결
├── dense/                   의미 검색 라이브러리의 잠금 파일
├── scripts/codemap*.py      코드 지도: 지도 만들기와 조회, 엔진 설치
├── codemap/                 코드 지도 엔진의 잠금 파일
├── eval/search/             한국어 검색 평가 세트
├── bin/changeling           실행기
└── templates/brain/         두뇌 폴더의 뼈대
view/                        작업 현황 패널 (이름: changeling-view)
install.sh, uninstall.sh       설치(키트를 ~/.changeling/kit 에 복사해 거기서 돈다), 제거
dev.sh                       개발 모드: 고치는 중인 플러그인을 임시 두뇌로 띄운다
tests/                       단위 테스트, 설치 테스트, 실제 세션 점검, 의미 검색 점검, 코드 지도 점검
references/                  참고자료 카드와 조사 노트
tools/refs_index.py          참고자료 색인 생성
tools/transcribe.py          참고 영상 받아쓰기 (이 컴퓨터에서 돌린다. mlx-whisper 필요)
```

## 시험

```
python3 -m unittest discover -s tests
sh tests/test_install.sh
```

둘 다 임시 폴더만 쓰고 실제 설정을 건드리지 않는다. 실제 Claude Code 세션으로 훅, 스킬, 학습, 뒤 정리까지 확인하는 점검(`tests/live_check.sh`), 실제 모델로 의미 검색을 확인하는 점검(`tests/dense_check.sh`), 실제 엔진으로 코드 지도를 확인하는 점검(`tests/codemap_check.sh`)은 [SETUP.md](SETUP.md) 9번에, 그 결과는 [GUIDE.md](GUIDE.md) 19장에 있다.

## 제거

```
sh uninstall.sh
```

설치 때 넣은 것만 지운다: 플러그인 두 개, 스킬 연결, 허용 규칙, 예약 실행, 이 설치가 넣은 I Have ADHD와 ponytail. 두뇌 폴더와 `~/.changeling`(설정, 기록, 의미 검색 모델, 코드 지도의 엔진과 지도)은 남는다. 코드 지도는 `python3 plugin/scripts/codemap_setup.py remove`로 지운다. ponytail이 쓰는 동안 만든 파일(`~/.claude/.ponytail-active`, `~/.claude/.ponytail-band`, `~/.claude/ponytail-modes/`, `~/.config/ponytail/`)도 남는다.
