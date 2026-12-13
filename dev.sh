#!/bin/sh
# 고치는 중인 키트를 실제 설치와 섞지 않고 띄운다. 실제 ~/.changeling, 두뇌 폴더, 예약 실행은 건드리지 않는다.
#
#   ./dev.sh                    이 폴더의 플러그인(plugin/, view/)을 실은 Claude Code 세션을 연다.
#                               두뇌와 설정은 임시 자리(.dev/)를 쓴다. 설치된 changeling 은 이 세션에서만 이 폴더의 것으로 바뀐다.
#   ./dev.sh -- -p "할 일"      -- 뒤의 인자는 claude 에 그대로 넘긴다
#   ./dev.sh --fresh            임시 자리를 비우고 새로 만든 뒤 연다
#   ./dev.sh env                임시 자리를 가리키는 환경 변수를 출력한다. 도구만 돌릴 때:
#                                 eval "$(./dev.sh env)"; python3 plugin/scripts/changeling.py status
#   ./dev.sh where              임시 자리의 경로를 출력한다
#
# 고친 것을 실제로 쓰려면 ./install.sh 를 다시 돌린다(설치본 ~/.changeling/kit 을 바꿔 넣는다).
# 의미 검색과 코드 지도는 임시 자리에 설치돼 있지 않아 글자 검색과 grep 으로 돈다(따로 볼 때는 tests/dense_check.sh, tests/codemap_check.sh).
set -eu

here=$(cd "$(dirname "$0")" && pwd)
dev=${CHANGELING_DEV_DIR:-$here/.dev}

fresh=
cmd=open
while [ $# -gt 0 ]; do
  case "$1" in
    --fresh) fresh=1; shift ;;
    env|where) cmd=$1; shift ;;
    --) shift; break ;;
    -h|--help) sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "모르는 인자: $1 (도움말: ./dev.sh --help)" >&2; exit 2 ;;
  esac
done

# 실제 자리를 가리키는 값이 들어와도 임시 자리로 덮는다. 예약 실행의 자리도 임시로 돌려 실수로 켜도 운영체제에 올라가지 않게 한다.
CHANGELING_HOME=$dev/home
CHANGELING_BRAIN=$dev/brain
CHANGELING_LAUNCHD_DIR=$dev/launchd
CHANGELING_DENSE=${CHANGELING_DENSE:-off}
CHANGELING_CODEMAP=${CHANGELING_CODEMAP:-off}
export CHANGELING_HOME CHANGELING_BRAIN CHANGELING_LAUNCHD_DIR CHANGELING_DENSE CHANGELING_CODEMAP

case "$cmd" in
  where) echo "$dev"; exit 0 ;;
  env)
    for k in CHANGELING_HOME CHANGELING_BRAIN CHANGELING_LAUNCHD_DIR CHANGELING_DENSE CHANGELING_CODEMAP; do
      eval "v=\$$k"
      printf "export %s='%s'\n" "$k" "$v"
    done
    exit 0 ;;
esac

[ -z "$fresh" ] || rm -rf "$dev"
if [ ! -f "$CHANGELING_BRAIN/_schema.md" ]; then
  # 뒤 정리는 알리기만 한다(임시 두뇌를 정리하려고 구독 사용량을 쓰지 않게). 바꾸려면: eval "$(./dev.sh env)"; python3 plugin/scripts/changeling.py init --auto-dream auto
  python3 "$here/plugin/scripts/changeling.py" init --auto-dream nudge >/dev/null
  echo "임시 두뇌를 만들었습니다: $CHANGELING_BRAIN"
fi

command -v claude >/dev/null 2>&1 || { echo "claude 명령이 없습니다. 도구만 돌리려면: eval \"\$(./dev.sh env)\"" >&2; exit 1; }
set -- --plugin-dir "$here/plugin" --plugin-dir "$here/view" --add-dir "$CHANGELING_BRAIN" "$@"
exec claude "$@"
