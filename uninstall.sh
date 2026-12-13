#!/bin/sh
# Changeling 제거. 설치 때 넣은 것만 지운다: 플러그인, 작업 현황 패널, 스킬 연결, 허용 규칙, 예약 실행, 함께 넣은 플러그인,
# 설치본(~/.changeling/kit), 두뇌 안의 도구 사본(<두뇌>/.changeling/tool, Claude 프로젝트에서 쓰는 것).
# 두뇌 폴더, ~/.changeling 의 설정과 기록, 의미 검색(가상환경과 모델, 디스크 약 1.2GB), 코드 지도(엔진과 지도, 약 125MB부터)는 그대로 둔다.
# 함께 넣은 플러그인이 쓰면서 만든 파일(ponytail 의 ~/.claude/.ponytail-active, ponytail-modes/, ~/.config/ponytail/)도 건드리지 않는다.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
config_dir=${CLAUDE_CONFIG_DIR:-$HOME/.claude}
home=${CHANGELING_HOME:-$HOME/.changeling}
say() { printf '%s\n' "$*"; }
changeling() { python3 "$here/plugin/scripts/changeling.py" "$@"; }

changeling schedule remove >/dev/null 2>&1 || true
changeling dense stop >/dev/null 2>&1 || true
# 확정된 플레이북을 가리키던 스킬 연결을 푼다. 플레이북 자체는 두뇌에 남는다.
changeling sync --unlink-all 2>/dev/null || true
python3 "$here/plugin/scripts/permissions.py" remove || true
changeling project --off >/dev/null 2>&1 || true

if command -v claude >/dev/null 2>&1; then
  claude plugin uninstall changeling-view@changeling --scope user --yes >/dev/null 2>&1 || true
  claude plugin uninstall changeling@changeling --scope user --yes >/dev/null 2>&1 || true
  claude plugin marketplace remove changeling >/dev/null 2>&1 || true
fi

for name in changeling changeling-view; do
  dst="$config_dir/skills/$name"
  if grep -q "\"name\": \"$name\"" "$dst/.claude-plugin/plugin.json" 2>/dev/null; then
    rm -rf "$dst"
  fi
done

# 설치 스크립트가 넣었다고 적어 둔 것만 지운다. 전부터 있던 것은 적혀 있지 않다.
if [ -f "$home/added" ]; then
  while IFS= read -r line; do
    case "$line" in
      plugin:*) command -v claude >/dev/null 2>&1 && claude plugin uninstall "${line#plugin:}" --scope user --yes >/dev/null 2>&1 || true ;;
      marketplace:*) command -v claude >/dev/null 2>&1 && claude plugin marketplace remove "${line#marketplace:}" >/dev/null 2>&1 || true ;;
      file:*) [ -s "${line#file:}" ] || rm -f "${line#file:}" ;;
    esac
  done <"$home/added"
  rm -f "$home/added"
fi

# 설치본을 맨 끝에 지운다. install.sh 가 만든 것만 지운다. 이 스크립트가 설치본 안에 있어도 열린 파일이라 끝까지 돈다.
# 설치본 안에서 돌았으면 아래 안내의 명령은 원본 폴더를 가리킨다.
tools=$here
if [ -f "$home/kit/.source" ]; then
  [ "$(cd "$here" && pwd -P)" != "$(cd "$home/kit" && pwd -P)" ] || tools=$(cat "$home/kit/.source")
  rm -rf "$home/kit"
fi

say "플러그인, 작업 현황 패널, 스킬 연결, 허용 규칙, 예약 실행, 설치본을 지웠습니다."
say "남긴 것: 두뇌 폴더와 $home (설정, 기록, 의미 검색 모델, 코드 지도). 의미 검색만 지우려면: python3 $tools/plugin/scripts/dense_setup.py remove"
say "코드 지도만 지우려면: python3 $tools/plugin/scripts/codemap_setup.py remove"
