#!/bin/sh
# Changeling 설치. 여러 번 돌려도 결과가 같고, 이미 있는 두뇌 파일은 덮어쓰지 않는다.
#
#   ./install.sh                        모두 설치한다: 플러그인, 두뇌, 허용 규칙, 작업 현황 패널, I Have ADHD, ponytail,
#                                       예약 실행(15분마다), 의미 검색(모델과 라이브러리 약 0.5GB를 내려받고 디스크 1.2GB를 쓴다. Linux 는 약 3.2GB),
#                                       코드 지도(엔진 약 25MB를 내려받고 디스크 약 125MB를 쓴다. Linux 는 약 30MB)
#   ./install.sh --brain ~/work-brain   두뇌 위치를 정한다 (기본 ~/changeling-brain)
#   ./install.sh --prefix acme          회사 플레이북 이름 앞에 붙일 말 (기본 proc)
#   ./install.sh --no-dense             의미 검색을 넣지 않는다 (글자 검색만 쓴다)
#   ./install.sh --no-codemap           코드 지도를 넣지 않는다 (코드는 grep 으로만 찾는다)
#   ./install.sh --no-schedule          예약 실행을 넣지 않는다 (세션을 열 때만 정리가 돌고, 되풀이되는 일은 돌지 않는다)
#   ./install.sh --no-companions        I Have ADHD(답을 짧게)와 ponytail(코드를 작게) 플러그인을 넣지 않는다
#   ./install.sh --no-view              작업 현황 패널을 넣지 않는다
#   ./install.sh --no-permissions       Claude Code 설정에 허용 규칙을 넣지 않는다 (두뇌를 쓸 때마다 승인 창이 뜬다)
#   ./install.sh --metered-ok yes       API 키나 회사 클라우드 계정처럼 쓴 만큼 과금되는 환경에서도 뒤 실행을 허락한다
#   ./install.sh --auto-dream nudge     세션 뒤 정리 방식: auto(기본, 뒤에서 알아서) | nudge(알리기만) | off
#   ./install.sh --mode skills-dir      마켓플레이스가 막힌 환경: Claude 설정 폴더의 skills/changeling 에 복사한다
#   ./install.sh --mode brain-only      Claude Code 없이 두뇌만 만든다 (다른 AI 도구에서 쓸 때)
#   ./install.sh --live                 키트를 복사하지 않고 이 폴더를 그대로 쓴다 (고친 것이 다음 세션부터 모든 세션에 실린다)
#
# 키트는 ~/.changeling/kit 에 복사해 두고 거기서 돈다. 이 폴더를 고치거나 브랜치를 바꿔도 쓰고 있는 설치본은 그대로다.
# 고친 것을 쓰려면 이 스크립트를 다시 돌린다. 고치는 중인 것을 시험하려면 ./dev.sh 를 쓴다.
set -eu

here=$(cd "$(dirname "$0")" && pwd)
mode=auto
brain=
prefix=
dream=
metered=
noperm=
nodense=
nocode=
nosched=
nocomp=
noview=
live=
while [ $# -gt 0 ]; do
  case "$1" in
    --brain) brain=$2; shift 2 ;;
    --prefix) prefix=$2; shift 2 ;;
    --auto-dream) dream=$2; shift 2 ;;
    --metered-ok) metered=$2; shift 2 ;;
    --mode) mode=$2; shift 2 ;;
    --no-permissions) noperm=1; shift ;;
    --no-dense) nodense=1; shift ;;
    --no-codemap) nocode=1; shift ;;
    --no-schedule) nosched=1; shift ;;
    --no-companions) nocomp=1; shift ;;
    --no-view) noview=1; shift ;;
    --live) live=1; shift ;;
    -h|--help) sed -n '2,22p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "모르는 옵션: $1 (도움말: ./install.sh --help)" >&2; exit 2 ;;
  esac
done

say() { printf '%s\n' "$*"; }
command -v python3 >/dev/null 2>&1 || { say "python3이 필요합니다 (3.8 이상)."; exit 1; }
python3 -c 'import sys; sys.exit(sys.version_info < (3, 8))' || { say "python 3.8 이상이 필요합니다."; exit 1; }

config_dir=${CLAUDE_CONFIG_DIR:-$HOME/.claude}
home=${CHANGELING_HOME:-$HOME/.changeling}

# 설치본(키트 사본)을 만든다. 새 사본을 옆에 다 만든 뒤 바꿔 넣으므로, 복사가 중간에 실패해도 쓰던 설치본은 그대로다.
# 떠 있는 세션의 훅은 같은 자리를 부르므로 바꿔 넣은 뒤의 사본을 쓴다.
kit="$home/kit"
stage_kit() {
  mkdir -p "$home"
  rm -rf "$kit.new" "$kit.old"
  mkdir "$kit.new"
  for p in .claude-plugin plugin view install.sh uninstall.sh dev.sh; do
    [ ! -e "$here/$p" ] || cp -R "$here/$p" "$kit.new/$p"
  done
  find "$kit.new" -name __pycache__ -type d -prune -exec rm -rf {} +
  printf '%s\n' "$here" >"$kit.new/.source"
  [ ! -e "$kit" ] || mv "$kit" "$kit.old"
  mv "$kit.new" "$kit"
  rm -rf "$kit.old"
}
src=$here
if [ -z "$live" ]; then
  # 설치본 안의 install.sh 를 돌렸으면 복사할 것이 없다
  [ "$(cd "$here" && pwd -P)" = "$(cd "$kit" 2>/dev/null && pwd -P)" ] || stage_kit
  src=$kit
elif [ -f "$kit/.source" ] && [ "$(cd "$here" && pwd -P)" != "$(cd "$kit" && pwd -P)" ]; then
  rm -rf "$kit"  # 원본을 그대로 쓰므로 예전 설치본은 쓰이지 않는다
fi
changeling() { python3 "$src/plugin/scripts/changeling.py" "$@"; }
# 이 스크립트가 넣은 것만 적어 둔다. uninstall.sh 는 여기 적힌 것만 지운다(전부터 있던 것은 건드리지 않는다).
added() { mkdir -p "$home"; grep -qxF "$1" "$home/added" 2>/dev/null || printf '%s\n' "$1" >>"$home/added"; }
has_plugin() { claude plugin list --json 2>/dev/null | python3 -c 'import json,sys; sys.exit(0 if any(p["id"].startswith(sys.argv[1] + "@") for p in json.load(sys.stdin)) else 1)' "$1"; }

install_plugin() {
  out=$(claude plugin marketplace add "$src" 2>&1) || { say "$out" | tail -2; return 1; }
  out=$(claude plugin install changeling@changeling --scope user --yes 2>&1) || { say "$out" | tail -2; return 1; }
}

# 이 키트가 만든 폴더만 바꿔 넣는다. 같은 이름의 남의 폴더는 그대로 둔다.
copy_plugin() {
  dst="$config_dir/skills/$2"
  if [ -e "$dst" ] && ! grep -q "\"name\": \"$2\"" "$dst/.claude-plugin/plugin.json" 2>/dev/null; then
    say "$dst 가 이미 있는데 이 키트가 만든 것이 아닙니다. 그대로 둡니다."
    return 1
  fi
  mkdir -p "$config_dir/skills"
  rm -rf "$dst.new"
  cp -R "$src/$1" "$dst.new"
  rm -rf "$dst"
  mv "$dst.new" "$dst"
}

installed=
case "$mode" in
  auto)
    if ! command -v claude >/dev/null 2>&1; then
      say "claude 명령이 없습니다. 두뇌만 만듭니다."
      installed=brain-only
    elif install_plugin; then
      installed=plugin
    else
      say "마켓플레이스 설치가 되지 않아 skills 폴더에 복사합니다."
      copy_plugin plugin changeling
      installed=skills-dir
    fi ;;
  plugin) install_plugin; installed=plugin ;;
  skills-dir) copy_plugin plugin changeling; installed=skills-dir ;;
  brain-only) installed=brain-only ;;
  *) echo "모르는 --mode 값: $mode (auto | plugin | skills-dir | brain-only)" >&2; exit 2 ;;
esac

set -- init
[ -n "$brain" ] && set -- "$@" --brain "$brain"
[ -n "$prefix" ] && set -- "$@" --prefix "$prefix"
[ -n "$dream" ] && set -- "$@" --auto-dream "$dream"
[ -n "$metered" ] && set -- "$@" --metered-ok "$metered"
changeling "$@"
changeling skills >/dev/null
changeling sync

notes=
note() { notes="$notes
- $*"; }

if [ "$installed" != brain-only ]; then
  if [ -z "$noperm" ]; then
    # 두뇌는 프로젝트 폴더 밖에 있다. 규칙이 없으면 세션에서 두뇌를 읽고 고칠 때마다 승인 창이 뜬다(뒤 정리는 자기 권한으로 돈다).
    python3 "$src/plugin/scripts/permissions.py" add
  fi

  if [ -z "$noview" ]; then
    if [ "$installed" = plugin ]; then
      claude plugin install changeling-view@changeling --scope user --yes >/dev/null 2>&1 \
        && say "작업 현황 패널을 설치했습니다 (changeling-view)." || note "작업 현황 패널을 설치하지 못했습니다. 나머지는 그대로 동작합니다."
    else
      copy_plugin view changeling-view && say "작업 현황 패널을 복사했습니다 (changeling-view)." || true
    fi
  fi

  if [ -z "$nocomp" ]; then
    # I Have ADHD: 답을 결론부터 짧게 쓰게 하는 남의 플러그인이다(GitHub ayghri/i-have-adhd, 통신 없음, Node 필요).
    if has_plugin i-have-adhd; then
      say "I Have ADHD 는 이미 설치돼 있습니다."
    elif ! command -v node >/dev/null 2>&1; then
      note "I Have ADHD 를 넣지 않았습니다: Node 가 없습니다."
    elif claude plugin marketplace add ayghri/i-have-adhd >/dev/null 2>&1 \
        && claude plugin install i-have-adhd@i-have-adhd --scope user --yes >/dev/null 2>&1; then
      added "plugin:i-have-adhd@i-have-adhd"
      added "marketplace:i-have-adhd"
      say "I Have ADHD 를 설치했습니다."
    else
      note "I Have ADHD 를 설치하지 못했습니다(망이나 회사 정책). 나머지는 그대로 동작합니다."
    fi
    if has_plugin i-have-adhd && [ ! -e "$config_dir/.i-have-adhd-always" ]; then
      : >"$config_dir/.i-have-adhd-always"   # 이 파일이 있으면 새 세션마다 켜진다
      added "file:$config_dir/.i-have-adhd-always"
    fi
    # ponytail: 문제를 다 푸는 가장 작은 코드만 쓰게 하는 남의 플러그인이다(GitHub DietrichGebert/ponytail, 훅은 통신 없음, Node 필요).
    nudged=
    if has_plugin ponytail; then
      say "ponytail 은 이미 설치돼 있습니다."
    elif ! command -v node >/dev/null 2>&1; then
      note "ponytail 을 넣지 않았습니다: Node 가 없습니다."
    else
      # ponytail 은 처음 켜질 때 상태 표시줄을 설정하자고 먼저 말을 꺼낸다. 설치한 뒤 챙길 일이 생기지 않게, 이미 물은 것으로 표시해 둔다.
      if [ ! -e "$config_dir/.ponytail-statusline-nudged" ]; then
        mkdir -p "$config_dir" && : >"$config_dir/.ponytail-statusline-nudged" && nudged=1
      fi
      if claude plugin marketplace add DietrichGebert/ponytail >/dev/null 2>&1 \
          && claude plugin install ponytail@ponytail --scope user --yes >/dev/null 2>&1; then
        added "plugin:ponytail@ponytail"
        added "marketplace:ponytail"
        [ -z "$nudged" ] || added "file:$config_dir/.ponytail-statusline-nudged"
        say "ponytail 을 설치했습니다."
      else
        [ -z "$nudged" ] || rm -f "$config_dir/.ponytail-statusline-nudged"
        note "ponytail 을 설치하지 못했습니다(망이나 회사 정책). 나머지는 그대로 동작합니다."
      fi
    fi
  fi

  if [ -z "$nosched" ]; then
    # 세션을 열어 두지 않아도 정리와 되풀이되는 일이 돌게, 운영체제의 예약 실행에 항목 하나를 넣는다.
    changeling schedule install || note "예약 실행을 켜지 못했습니다. 세션을 열 때만 정리가 돕니다 (다시 시도: changeling schedule install)."
  fi
fi

if [ -z "$nodense" ] && [ "${CHANGELING_DENSE:-}" != off ]; then
  say ""
  size="모델과 라이브러리 약 0.5GB를 내려받고 디스크 1.2GB를 씁니다(1~몇 분)."
  # Linux 에서는 PyPI 의 PyTorch 가 GPU용 라이브러리를 함께 받는다(잠금 파일의 파일 크기 합계 2.9GB + 모델 0.3GB)
  [ "$(uname -s 2>/dev/null)" != Linux ] || size="Linux에서는 PyTorch가 GPU용 라이브러리까지 받아 약 3.2GB를 내려받습니다. 빼려면 --no-dense 로 다시 설치합니다."
  say "의미 검색을 설치합니다. $size 모델은 이 컴퓨터에서만 돕니다."
  python3 "$src/plugin/scripts/dense_setup.py" install || note "의미 검색을 설치하지 못했습니다. 글자 검색으로 동작하고, 뒤에서 다시 시도합니다."
elif [ -n "$nodense" ]; then
  python3 "$src/plugin/scripts/dense_setup.py" off >/dev/null
fi

if [ "$installed" != brain-only ] && [ -z "$nocode" ] && [ "${CHANGELING_CODEMAP:-}" != off ]; then
  say ""
  say "코드 지도를 설치합니다. 엔진(graphify) 약 25MB를 내려받고 디스크 약 125MB를 씁니다(파이썬 3.12가 없으면 그것도 받습니다). 코드는 이 컴퓨터에서만 읽습니다."
  python3 "$src/plugin/scripts/codemap_setup.py" install || note "코드 지도를 설치하지 못했습니다. 코드는 grep 으로 찾고, 뒤에서 다시 시도합니다."
elif [ -n "$nocode" ]; then
  python3 "$src/plugin/scripts/codemap_setup.py" off >/dev/null
fi

say ""
case "$installed" in
  plugin)
    if [ -n "$live" ]; then
      say "설치 방식: 플러그인 (changeling@changeling). 이 폴더에서 바로 읽으므로 고친 것이 다음 세션부터 실리고, 폴더를 옮기면 install.sh를 다시 돌려야 합니다: $here"
    else
      say "설치 방식: 플러그인 (changeling@changeling). 설치본: $kit (원본 $here 를 고쳐도 그대로이고, 고친 것을 쓰려면 install.sh를 다시 돌립니다)"
    fi ;;
  skills-dir)
    say "설치 방식: $config_dir/skills/changeling 에 복사. 키트를 갱신하면 install.sh --mode skills-dir 를 다시 돌립니다." ;;
  brain-only)
    say "설치 방식: 두뇌만. 쓰는 AI 도구의 지침 파일(AGENTS.md, CLAUDE.md 등)에 '먼저 <두뇌 경로>/SKILL.md 를 읽는다' 한 줄을 넣으세요." ;;
esac
say ""
changeling doctor || true
[ -z "$notes" ] || say "
하지 못한 것:$notes"
say ""
[ "$installed" = brain-only ] || say "다음: 새 Claude Code 세션을 열고 /changeling:setup 을 한 번 실행하세요. 그 뒤로는 따로 챙길 것이 없습니다."
