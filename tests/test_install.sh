#!/bin/sh
# 설치·제거 스크립트 테스트. 실행: sh tests/test_install.sh
# 임시 폴더의 설정만 쓴다. 실제 ~/.claude, ~/.changeling, 운영체제의 예약 실행은 건드리지 않는다(launchctl 은 가짜를 쓴다).
# 망을 쓰는 단계는 뺀다: 의미 검색은 CHANGELING_DENSE=off 로, 코드 지도는 CHANGELING_CODEMAP=off 로 건너뛰고
# (tests/dense_check.sh, tests/codemap_check.sh 가 따로 본다), I Have ADHD, ponytail, 코드 지도 엔진(약 25MB)의 설치는
# ONLINE=1 을 줄 때만 실제로 받아서 본다: ONLINE=1 sh tests/test_install.sh
set -eu

here=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d "${TMPDIR:-/tmp}/changeling-install.XXXXXX")
tmp=$(cd "$tmp" && pwd -P) # macOS 의 TMPDIR 은 / 로 끝나서 경로에 // 가 생긴다. 비교가 어긋나지 않게 정리한다
trap 'rm -rf "$tmp"' EXIT
unset CHANGELING_CHILD 2>/dev/null || true
export CHANGELING_DENSE=off CHANGELING_CODEMAP=off
unset CHANGELING_CODEMAP_ENGINE 2>/dev/null || true

fail() { echo "FAIL: $*" >&2; exit 1; }
ok() { echo "ok - $*"; }
changeling() { python3 "$here/plugin/scripts/changeling.py" "$@"; }
allow() { python3 -c 'import json,sys; print("\n".join(json.load(open(sys.argv[1])).get("permissions", {}).get("allow", [])))' "$CLAUDE_CONFIG_DIR/settings.json"; }
plugin_ids() { claude plugin list --json | python3 -c 'import json,sys; print(" ".join(p["id"] for p in json.load(sys.stdin) if p.get("enabled")))'; }
fresh() {
  export CLAUDE_CONFIG_DIR="$tmp/$1/claude" CHANGELING_HOME="$tmp/$1/home" CHANGELING_BRAIN="$tmp/$1/brain"
  export CHANGELING_LAUNCHD_DIR="$tmp/$1/agents" XDG_CONFIG_HOME="$tmp/$1/xdg" SCHED_LOG="$tmp/$1/sched.log"
  mkdir -p "$CLAUDE_CONFIG_DIR"
}

command -v claude >/dev/null 2>&1 || fail "claude 명령이 필요합니다"

# 예약 실행 명령의 가짜: 부른 것을 적고, 올렸다 내린 것을 기억한다. 실제 launchd·systemd 에는 아무것도 올라가지 않는다.
mkdir -p "$tmp/bin"
cat >"$tmp/bin/launchctl" <<'STUB'
#!/bin/sh
echo "$(basename "$0") $*" >>"$SCHED_LOG"
case " $* " in
  *" bootstrap "*|*" enable "*) : >"$SCHED_LOG.on" ;;
  *" bootout "*|*" disable "*) rm -f "$SCHED_LOG.on" ;;
  *" print "*|*" is-active "*) [ -e "$SCHED_LOG.on" ] || exit 113 ;;
esac
STUB
chmod +x "$tmp/bin/launchctl"
cp "$tmp/bin/launchctl" "$tmp/bin/systemctl"
PATH="$tmp/bin:$PATH"; export PATH

# 1. 플러그인 방식
fresh a
printf '%s' '{"theme": "dark", "permissions": {"allow": ["Bash(git status)"]}}' >"$CLAUDE_CONFIG_DIR/settings.json"
sh "$here/install.sh" --prefix acme --no-companions >"$tmp/a.log" 2>&1 || { cat "$tmp/a.log"; fail "install.sh 실패"; }
case " $(plugin_ids) " in *" changeling@changeling "*) ok "플러그인이 켜졌다" ;; *) fail "플러그인이 목록에 없다" ;; esac
case " $(plugin_ids) " in *" changeling-view@changeling "*) ok "작업 현황 패널이 켜졌다" ;; *) fail "작업 현황 패널이 목록에 없다" ;; esac
[ -f "$CHANGELING_BRAIN/_schema.md" ] && [ -f "$CHANGELING_BRAIN/skills/registry.md" ] || fail "두뇌가 만들어지지 않았다"
grep -q '"prefix": "acme"' "$CHANGELING_HOME/config.json" || fail "옵션이 설정에 남지 않았다"
changeling status | grep -q "세션 뒤 정리 auto" || fail "세션 뒤 정리의 기본값이 auto 가 아니다"
changeling doctor >"$tmp/doctor.log" || { cat "$tmp/doctor.log"; fail "doctor가 필수 항목에서 실패했다"; }
grep -q "플러그인 켜짐 (마켓플레이스)" "$tmp/doctor.log" || fail "doctor가 플러그인을 못 찾았다"
ok "두뇌, 설정, 점검"
allow | grep -qx "Bash(changeling \*)" && allow | grep -q "^Edit(.*/a/brain/\*\*)$" && allow | grep -q "^Read(.*/a/brain/\*\*)$" || fail "허용 규칙이 들어가지 않았다: $(allow)"
allow | grep -qx "Bash(git status)" && grep -q '"theme": "dark"' "$CLAUDE_CONFIG_DIR/settings.json" || fail "사용자의 원래 설정이 사라졌다"
grep -q "권한 규칙 있음" "$tmp/doctor.log" || fail "doctor가 허용 규칙을 못 찾았다"
ok "허용 규칙이 들어가고 원래 설정은 그대로"
grep -q "예약 실행을 켰습니다" "$tmp/a.log" && grep -q "예약 실행: 켜짐" "$tmp/doctor.log" || { cat "$tmp/a.log"; fail "예약 실행이 켜지지 않았다"; }
[ -f "$CHANGELING_HOME/tick.py" ] && grep -q '"tick": true' "$CHANGELING_HOME/config.json" || fail "예약 실행의 입구 파일이나 설정이 없다"
CHANGELING_CLAUDE=none python3 "$CHANGELING_HOME/tick.py" && [ -f "$CHANGELING_HOME/tick.json" ] || fail "예약 실행의 입구가 tick 을 돌리지 못한다"
ok "예약 실행이 켜지고 입구가 돈다"
grep -q "의미 검색을 설치합니다" "$tmp/a.log" && fail "CHANGELING_DENSE=off 인데 의미 검색을 설치하려 했다"
grep -q "코드 지도를 설치합니다" "$tmp/a.log" && fail "CHANGELING_CODEMAP=off 인데 코드 지도를 설치하려 했다"
[ ! -e "$CHANGELING_HOME/codemap" ] || fail "코드 지도를 건너뛰었는데 폴더가 생겼다"
[ ! -e "$CLAUDE_CONFIG_DIR/.ponytail-statusline-nudged" ] || fail "--no-companions 인데 ponytail 의 표시 파일을 만들었다"
changeling skills --show changeling:dream | grep -q "할 일 보기" || fail "뒤 정리가 읽을 정리 절차를 도구로 읽을 수 없다"
ok "설치된 스킬을 도구로 읽는다"
[ -f "$CHANGELING_HOME/kit/.source" ] && [ "$(cat "$CHANGELING_HOME/kit/.source")" = "$here" ] || fail "설치본(~/.changeling/kit)이 만들어지지 않았다"
from=$(claude plugin list --json | python3 -c 'import json,sys; print([p.get("readFromFolder") or p["installPath"] for p in json.load(sys.stdin) if p["id"].startswith("changeling@")][0])')
case "$from" in "$CHANGELING_HOME/kit/plugin") ;; *) fail "플러그인을 설치본이 아닌 곳에서 읽는다: $from" ;; esac
python3 -c 'import json,sys; c=json.load(open(sys.argv[1])); assert c["cli"]==sys.argv[2], c["cli"]' "$CHANGELING_HOME/config.json" "$CHANGELING_HOME/kit/plugin/scripts/changeling.py" || fail "예약 실행이 부를 도구가 설치본을 가리키지 않는다"
[ -f "$CHANGELING_BRAIN/.changeling/tool/scripts/changeling.py" ] && [ -f "$CHANGELING_BRAIN/.changeling/tool/skills/work/SKILL.md" ] || fail "두뇌 안에 도구 사본이 없다"
ok "설치본에서 돌고, 두뇌 안에 도구 사본이 있다"

# 2. 다시 돌려도 사용자 수정이 남는다
echo "- 역할: 기획 (출처: 세션, 사용자)" >>"$CHANGELING_BRAIN/profile.md"
sh "$here/install.sh" --no-companions >"$tmp/a2.log" 2>&1 || { cat "$tmp/a2.log"; fail "두 번째 install.sh 실패"; }
grep -q "역할: 기획" "$CHANGELING_BRAIN/profile.md" || fail "다시 설치하니 사용자 수정이 사라졌다"
grep -q '"prefix": "acme"' "$CHANGELING_HOME/config.json" || fail "다시 설치하니 옵션이 사라졌다"
[ "$(allow | sort | uniq -d | wc -l | tr -d ' ')" = 0 ] || fail "다시 설치하니 허용 규칙이 겹쳐 들어갔다: $(allow)"
ok "다시 설치해도 그대로"

# 3. 설치된 위치의 훅이 실제로 돈다
root=$(claude plugin list --json | python3 -c 'import json,sys; print([p.get("readFromFolder") or p["installPath"] for p in json.load(sys.stdin) if p["id"].startswith("changeling@")][0])')
out=$(printf '%s' '{"source":"startup"}' | CHANGELING_CLAUDE=none "$root/bin/changeling" hook session-start)
printf '%s' "$out" | python3 -c 'import json,sys,os; t=json.load(sys.stdin)["hookSpecificOutput"]["additionalContext"]; assert os.environ["CHANGELING_BRAIN"] in t and "changeling:work" in t, t[:200]' || fail "세션 시작 훅 출력이 이상하다"
python3 -c 'import json,sys; h=json.load(open(sys.argv[1]))["hooks"]; assert set(h)=={"SessionStart","UserPromptSubmit","PostToolUse","SubagentStart","SessionEnd"}, h.keys()' "$root/hooks/hooks.json" || fail "훅 선언이 이상하다"
ok "설치된 훅 실행"

# 4. 제거: 넣은 것만 사라지고 두뇌는 남는다
changeling new process expense --desc "경비 처리" >/dev/null
python3 - "$CHANGELING_BRAIN/process/acme-expense" <<'PY'
import sys, pathlib
d = pathlib.Path(sys.argv[1]); p = d / "SKILL.md"; s = p.read_text(encoding="utf-8")
def fill(text, head, body):
    a, b = text.split(f"## {head}\n", 1)
    rest = b.split("\n## ", 1)
    return a + f"## {head}\n\n{body}\n" + ("\n## " + rest[1] if len(rest) > 1 else "")
s = fill(s, "왜 하는가", "쓴 돈을 제때 돌려받고 회계가 맞게 한다.")
s = fill(s, "단계", "1. 영수증을 모은다. (AI) → 목록\n   왜: 빠진 영수증은 돌려받지 못한다.")
s = fill(s, "끝내기 전 점검", "- 합계를 영수증과 맞춰 봤다 (F1)")
p.write_text(s, encoding="utf-8")
e = d / "evidence.md"
e.write_text(e.read_text(encoding="utf-8") + '\n- F1: "합계가 안 맞아요" (사례 1, 재무팀, 2026-03-02) → 왜 나왔나: 반올림 → 점검: "합계를 맞춰 봤다"\n', encoding="utf-8")
PY
changeling promote acme-expense --by user --note "확인" >"$tmp/promote.log" 2>&1 || { cat "$tmp/promote.log"; fail "플레이북을 확정하지 못했다"; }
[ -L "$CLAUDE_CONFIG_DIR/skills/acme-expense" ] || fail "확정된 플레이북이 스킬로 연결되지 않았다"
sh "$here/uninstall.sh" >"$tmp/u.log" 2>&1 || { cat "$tmp/u.log"; fail "uninstall.sh 실패"; }
case " $(plugin_ids) " in *" changeling@"*|*" changeling-view@"*) fail "제거 뒤에도 플러그인이 남았다" ;; esac
[ ! -e "$CLAUDE_CONFIG_DIR/skills/acme-expense" ] || fail "제거 뒤에도 스킬 연결이 남았다"
[ -f "$CHANGELING_BRAIN/profile.md" ] && [ -f "$CHANGELING_BRAIN/process/acme-expense/SKILL.md" ] || fail "제거가 두뇌를 건드렸다"
ok "제거해도 두뇌는 남는다"
[ ! -e "$CHANGELING_HOME/kit" ] && [ ! -e "$CHANGELING_BRAIN/.changeling/tool" ] || fail "제거 뒤에도 설치본이나 두뇌 안의 도구 사본이 남았다"
ok "제거하면 설치본과 도구 사본도 빠진다"
[ "$(allow)" = "Bash(git status)" ] || fail "제거 뒤 허용 규칙이 원래대로 돌아오지 않았다: $(allow)"
grep -q '"theme": "dark"' "$CLAUDE_CONFIG_DIR/settings.json" || fail "제거가 사용자의 다른 설정을 건드렸다"
ok "제거하면 넣었던 허용 규칙만 빠진다"
[ ! -e "$SCHED_LOG.on" ] && [ -z "$(find "$CHANGELING_LAUNCHD_DIR" "$XDG_CONFIG_HOME" -type f 2>/dev/null)" ] || fail "제거 뒤에도 예약 실행이 남았다"
changeling schedule status | grep -q "예약 실행: 꺼짐" || fail "제거 뒤 예약 실행이 꺼짐으로 나오지 않는다"
ok "제거하면 예약 실행도 내려간다"

# 4b. 원본을 고쳐도 설치본은 그대로이고, 다시 설치하면 바뀐다. --live 는 원본을 그대로 쓴다
fresh g
src="$tmp/g/src"
mkdir -p "$src"
for p in .claude-plugin plugin view install.sh uninstall.sh dev.sh; do cp -R "$here/$p" "$src/$p"; done
sh "$src/install.sh" --no-companions --no-schedule >"$tmp/g.log" 2>&1 || { cat "$tmp/g.log"; fail "복사본에서 설치 실패"; }
echo "# 고치는 중" >>"$src/plugin/scripts/changeling.py"
echo "고치는 중" >>"$src/plugin/skills/work/SKILL.md"
! grep -q "고치는 중" "$CHANGELING_HOME/kit/plugin/scripts/changeling.py" || fail "원본을 고치자 설치본도 바뀌었다"
out=$(printf '%s' '{"source":"startup"}' | CHANGELING_CLAUDE=none "$CHANGELING_HOME/kit/plugin/bin/changeling" hook session-start)
! grep -q "고치는 중" "$CHANGELING_BRAIN/.changeling/tool/skills/work/SKILL.md" || fail "원본을 고치자 두뇌 안의 사본이 바뀌었다"
sh "$src/install.sh" --no-companions --no-schedule >"$tmp/g2.log" 2>&1 || { cat "$tmp/g2.log"; fail "다시 설치 실패"; }
grep -q "고치는 중" "$CHANGELING_HOME/kit/plugin/scripts/changeling.py" || fail "다시 설치했는데 설치본이 바뀌지 않았다"
grep -q "고치는 중" "$CHANGELING_BRAIN/.changeling/tool/skills/work/SKILL.md" || fail "다시 설치했는데 두뇌 안의 사본이 바뀌지 않았다"
[ ! -e "$CHANGELING_HOME/kit.new" ] && [ ! -e "$CHANGELING_HOME/kit.old" ] || fail "바꿔 넣고 남은 임시 폴더가 있다"
grep -q "설치본: $CHANGELING_HOME/kit" "$tmp/g2.log" || fail "설치 방식 안내에 설치본이 나오지 않는다"
sh "$CHANGELING_HOME/kit/install.sh" --no-companions --no-schedule >"$tmp/g3.log" 2>&1 || { cat "$tmp/g3.log"; fail "설치본 안의 install.sh 실패"; }
[ "$(cat "$CHANGELING_HOME/kit/.source")" = "$src" ] || fail "설치본 안의 install.sh 가 설치본을 망가뜨렸다"
ok "원본을 고쳐도 설치본은 그대로, 다시 설치하면 바뀐다"
sh "$src/install.sh" --live --no-companions --no-schedule >"$tmp/g4.log" 2>&1 || { cat "$tmp/g4.log"; fail "--live 설치 실패"; }
from=$(claude plugin list --json | python3 -c 'import json,sys; print([p.get("readFromFolder") or p["installPath"] for p in json.load(sys.stdin) if p["id"].startswith("changeling@")][0])')
[ "$from" = "$src/plugin" ] || fail "--live 인데 원본에서 읽지 않는다: $from"
[ ! -e "$CHANGELING_HOME/kit" ] || fail "--live 인데 쓰이지 않는 예전 설치본이 남았다"
sh "$src/install.sh" --no-companions --no-schedule >"$tmp/g5.log" 2>&1 || { cat "$tmp/g5.log"; fail "설치본으로 되돌리기 실패"; }
sh "$CHANGELING_HOME/kit/uninstall.sh" >"$tmp/gu.log" 2>&1 || { cat "$tmp/gu.log"; fail "설치본 안의 uninstall.sh 실패"; }
[ ! -e "$CHANGELING_HOME/kit" ] || fail "설치본 안의 uninstall.sh 가 설치본을 지우지 못했다"
grep -q "python3 $src/plugin/scripts/dense_setup.py remove" "$tmp/gu.log" || { cat "$tmp/gu.log"; fail "설치본을 지운 뒤 안내가 원본을 가리키지 않는다"; }
ok "--live 는 원본에서 읽고, 설치본 안의 uninstall.sh 도 돈다"

# 4c. 개발 모드: 실제 설정을 건드리지 않고 이 폴더의 플러그인을 띄운다
fresh h
echo '{"brain": "/real/brain"}' >"$tmp/h-config.json"
mkdir -p "$CHANGELING_HOME" && cp "$tmp/h-config.json" "$CHANGELING_HOME/config.json"
mkdir -p "$tmp/h/fake"
cat >"$tmp/h/fake/claude" <<'STUB'
#!/bin/sh
printf '%s\n' "$@" >"$DEV_ARGS"
env | grep '^CHANGELING_' | sort >"$DEV_ENV"
STUB
chmod +x "$tmp/h/fake/claude"
DEV_ARGS="$tmp/h/args" DEV_ENV="$tmp/h/env" CHANGELING_DEV_DIR="$tmp/h/dev" PATH="$tmp/h/fake:$PATH" \
  sh "$here/dev.sh" -- -p "안녕" >"$tmp/h.log" 2>&1 || { cat "$tmp/h.log"; fail "dev.sh 실패"; }
[ -f "$tmp/h/dev/brain/_schema.md" ] || fail "dev.sh 가 임시 두뇌를 만들지 않았다"
grep -qx -- "--plugin-dir" "$tmp/h/args" && grep -qx "$here/plugin" "$tmp/h/args" && grep -qx "$here/view" "$tmp/h/args" \
  && grep -qx -- "-p" "$tmp/h/args" && grep -qx "안녕" "$tmp/h/args" || { cat "$tmp/h/args"; fail "dev.sh 가 claude 에 넘긴 인자가 이상하다"; }
grep -qx "CHANGELING_HOME=$tmp/h/dev/home" "$tmp/h/env" && grep -qx "CHANGELING_BRAIN=$tmp/h/dev/brain" "$tmp/h/env" \
  && grep -qx "CHANGELING_LAUNCHD_DIR=$tmp/h/dev/launchd" "$tmp/h/env" || { cat "$tmp/h/env"; fail "dev.sh 가 임시 자리를 넘기지 않았다"; }
cmp -s "$tmp/h-config.json" "$CHANGELING_HOME/config.json" || fail "dev.sh 가 실제 설정을 건드렸다"
grep -q '"auto_dream": "nudge"' "$tmp/h/dev/home/config.json" || fail "dev.sh 의 임시 두뇌가 뒤 정리를 알아서 돌린다"
eval "$(CHANGELING_DEV_DIR="$tmp/h/dev" sh "$here/dev.sh" env)"
python3 "$here/plugin/scripts/changeling.py" status | grep -q "$tmp/h/dev/brain" || fail "dev.sh env 가 임시 두뇌를 가리키지 않는다"
ok "개발 모드는 임시 자리만 쓴다"

# 5. skills 폴더 방식
fresh b
mkdir -p "$CLAUDE_CONFIG_DIR/skills/mine" && echo keep >"$CLAUDE_CONFIG_DIR/skills/mine/SKILL.md"
sh "$here/install.sh" --mode skills-dir --no-companions --no-schedule >"$tmp/b.log" 2>&1 || { cat "$tmp/b.log"; fail "skills-dir 설치 실패"; }
case " $(plugin_ids) " in *" changeling@skills-dir "*) ok "skills 폴더 방식으로 켜졌다" ;; *) fail "skills-dir 플러그인이 목록에 없다" ;; esac
[ -f "$CLAUDE_CONFIG_DIR/skills/changeling-view/hooks/register.tsx" ] || fail "skills 폴더 방식에서 작업 현황 패널이 복사되지 않았다"
changeling doctor | grep -q "플러그인 켜짐 (skills 폴더)" || fail "doctor가 skills 폴더 설치를 못 찾았다"
allow | grep -qx "Bash(changeling \*)" || fail "skills 폴더 방식에서 허용 규칙이 들어가지 않았다"
[ ! -e "$SCHED_LOG" ] && changeling schedule status | grep -q "예약 실행: 꺼짐" || fail "--no-schedule 인데 예약 실행을 건드렸다"
sh "$here/uninstall.sh" >/dev/null 2>&1
[ ! -e "$CLAUDE_CONFIG_DIR/skills/changeling" ] && [ ! -e "$CLAUDE_CONFIG_DIR/skills/changeling-view" ] || fail "제거 뒤에도 복사한 폴더가 남았다"
[ -f "$CLAUDE_CONFIG_DIR/skills/mine/SKILL.md" ] || fail "제거가 남의 스킬을 지웠다"
ok "skills 폴더 방식 제거"

# 6. 남의 폴더가 같은 이름으로 있으면 덮어쓰지 않는다
fresh c
mkdir -p "$CLAUDE_CONFIG_DIR/skills/changeling" && echo mine >"$CLAUDE_CONFIG_DIR/skills/changeling/note.txt"
if sh "$here/install.sh" --mode skills-dir --no-companions --no-schedule >"$tmp/c.log" 2>&1; then fail "남의 폴더를 덮어썼다"; fi
[ "$(cat "$CLAUDE_CONFIG_DIR/skills/changeling/note.txt")" = mine ] || fail "남의 파일이 바뀌었다"
ok "같은 이름의 남의 폴더는 그대로"

# 7. 두뇌만
fresh d
unset CHANGELING_BRAIN
sh "$here/install.sh" --mode brain-only --brain "$tmp/d/my-brain" >"$tmp/d.log" 2>&1 || { cat "$tmp/d.log"; fail "brain-only 실패"; }
[ -f "$tmp/d/my-brain/SKILL.md" ] || fail "--brain 으로 정한 곳에 두뇌가 없다"
grep -q "my-brain" "$CHANGELING_HOME/config.json" || fail "두뇌 경로가 설정에 남지 않았다"
case " $(plugin_ids) " in *" changeling@"*) fail "brain-only인데 플러그인이 설치됐다" ;; esac
[ ! -e "$CLAUDE_CONFIG_DIR/settings.json" ] || [ -z "$(allow)" ] || fail "brain-only인데 허용 규칙이 들어갔다"
[ ! -e "$SCHED_LOG" ] || fail "brain-only인데 예약 실행을 건드렸다"
ok "두뇌만 설치"

# 7b. 넣지 않는 옵션들
fresh f
sh "$here/install.sh" --mode skills-dir --no-permissions --no-view --no-companions --no-schedule --no-dense --no-codemap >"$tmp/f.log" 2>&1 || { cat "$tmp/f.log"; fail "옵션을 준 설치 실패"; }
[ ! -e "$CLAUDE_CONFIG_DIR/settings.json" ] || [ -z "$(allow)" ] || fail "--no-permissions 인데 허용 규칙이 들어갔다"
grep -q "권한 규칙 없음" "$tmp/f.log" || fail "doctor가 허용 규칙이 없다고 알리지 않았다"
[ ! -e "$CLAUDE_CONFIG_DIR/skills/changeling-view" ] || fail "--no-view 인데 작업 현황 패널이 들어갔다"
grep -q "의미 검색: 꺼짐" "$tmp/f.log" || fail "--no-dense 인데 의미 검색이 꺼짐으로 나오지 않는다"
grep -q "코드 지도: 꺼짐" "$tmp/f.log" && grep -q '"codemap": false' "$CHANGELING_HOME/config.json" || fail "--no-codemap 인데 코드 지도가 꺼짐으로 나오지 않는다"
ok "넣지 않는 옵션은 그 부분을 건드리지 않는다"

# 8. SETUP.md 에 적힌 명령 그대로 (홈을 임시 폴더로 바꿔서 실제 홈을 건드리지 않는다)
(
  export HOME="$tmp/e" SCHED_LOG="$tmp/e/sched.log"
  unset CLAUDE_CONFIG_DIR CHANGELING_HOME CHANGELING_BRAIN CHANGELING_LAUNCHD_DIR XDG_CONFIG_HOME
  mkdir -p "$HOME"
  cd "$here"
  [ "${ONLINE:-}" != 1 ] || unset CHANGELING_CODEMAP   # 코드 지도 엔진도 실제로 받는다
  sh install.sh --brain ~/work-brain --prefix acme >"$tmp/e.log" 2>&1 || { cat "$tmp/e.log"; exit 1; }
  grep -q "✓ 플러그인 켜짐" "$tmp/e.log" && grep -q "✓ 두뇌" "$tmp/e.log" || { cat "$tmp/e.log"; exit 1; }
  [ -f "$HOME/work-brain/_schema.md" ] && [ -f "$HOME/.changeling/config.json" ] && [ -f "$HOME/.claude/settings.json" ] || exit 1
  python3 plugin/scripts/changeling.py doctor >"$tmp/e-doctor.log" || { cat "$tmp/e-doctor.log"; exit 1; }
  grep -q "△ 세션 시작 훅이 돈 기록이 없습니다" "$tmp/e-doctor.log" || exit 1
  if [ "${ONLINE:-}" = 1 ]; then
    # I Have ADHD 를 실제로 받아 본다: 켜지고, 항상 켜는 파일이 생기고, 제거하면 함께 빠진다
    claude plugin list --json | grep -q '"i-have-adhd@i-have-adhd"' || { cat "$tmp/e.log"; echo "I Have ADHD 가 설치되지 않았다" >&2; exit 1; }
    [ -f "$HOME/.claude/.i-have-adhd-always" ] && grep -q "I Have ADHD: 새 세션마다 켜짐" "$tmp/e-doctor.log" || exit 1
    grep -qx "plugin:i-have-adhd@i-have-adhd" "$HOME/.changeling/added" || exit 1
    # ponytail 도 실제로 받아 본다: 켜지고, 상태 표시줄을 묻지 않게 하는 파일이 생기고, 제거하면 함께 빠진다
    claude plugin list --json | grep -q '"ponytail@ponytail"' || { cat "$tmp/e.log"; echo "ponytail 이 설치되지 않았다" >&2; exit 1; }
    [ -f "$HOME/.claude/.ponytail-statusline-nudged" ] && grep -q "ponytail: 새 세션마다 켜짐" "$tmp/e-doctor.log" || { echo "ponytail 의 표시 파일이나 점검 줄이 없다" >&2; exit 1; }
    grep -qx "plugin:ponytail@ponytail" "$HOME/.changeling/added" && grep -qx "file:$HOME/.claude/.ponytail-statusline-nudged" "$HOME/.changeling/added" || exit 1
    # 코드 지도 엔진도 실제로 받아 본다: 설치 스크립트가 넣고, 점검 줄에 나온다
    [ -x "$HOME/.changeling/codemap/venv/bin/graphify" ] && grep -q "✓ 코드 지도: graphifyy==" "$tmp/e-doctor.log" || { cat "$tmp/e.log"; echo "코드 지도 엔진이 설치되지 않았다" >&2; exit 1; }
    [ ! -e "$HOME/.claude/skills/graphify" ] && ! grep -q graphify "$HOME/.claude/CLAUDE.md" 2>/dev/null || { echo "graphify 가 Claude 설정 폴더에 스킬이나 지침을 썼다" >&2; exit 1; }
  fi
  sh uninstall.sh >/dev/null 2>&1
  [ -f "$HOME/work-brain/_schema.md" ] || exit 1
  if [ "${ONLINE:-}" = 1 ]; then
    claude plugin list --json | grep -q '"i-have-adhd@' && { echo "제거 뒤에도 I Have ADHD 가 남았다" >&2; exit 1; }
    [ ! -e "$HOME/.claude/.i-have-adhd-always" ] && [ ! -e "$HOME/.changeling/added" ] || exit 1
    claude plugin list --json | grep -q '"ponytail@' && { echo "제거 뒤에도 ponytail 이 남았다" >&2; exit 1; }
    [ ! -e "$HOME/.claude/.ponytail-statusline-nudged" ] || { echo "제거 뒤에도 ponytail 의 표시 파일이 남았다" >&2; exit 1; }
    # 코드 지도는 의미 검색처럼 ~/.changeling 에 남고, 적어 둔 명령으로 지운다
    [ -x "$HOME/.changeling/codemap/venv/bin/graphify" ] || { echo "제거가 코드 지도 엔진까지 지웠다" >&2; exit 1; }
    python3 plugin/scripts/codemap_setup.py remove >/dev/null && [ ! -e "$HOME/.changeling/codemap" ] || { echo "코드 지도를 지우지 못했다" >&2; exit 1; }
  fi
  sh install.sh --mode brain-only >"$tmp/e2.log" 2>&1 || { cat "$tmp/e2.log"; exit 1; }
) || fail "SETUP.md 의 명령이 그대로 돌지 않는다"
[ "${ONLINE:-}" = 1 ] && ok "SETUP.md 의 명령 그대로 (I Have ADHD, ponytail, 코드 지도 엔진을 실제로 받아 확인)" || ok "SETUP.md 의 명령 그대로 (I Have ADHD 와 ponytail 은 받지 못해도 설치가 끝난다. 실제 확인은 ONLINE=1)"

echo "모두 통과"
