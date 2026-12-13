#!/bin/sh
# 코드 지도가 이 컴퓨터에서 설치부터 조회까지 실제 엔진(graphify)으로 도는지 확인하고, 걸리는 시간과 쓰는 자리를 잰다.
#   sh tests/codemap_check.sh
#       설치부터 한다. 엔진을 PyPI 에서 새로 받아 임시 폴더에 푼다(내려받는 양 약 25MB, 푼 크기 약 125MB). 35초쯤 걸린다
#   CODEMAP_HOME=<설치된 홈> sh tests/codemap_check.sh
#       설치를 건너뛰고 그 홈(codemap 폴더가 있는 CHANGELING_HOME)의 엔진을 빌려 쓴다. 30초쯤 걸린다
#   LIVE=1 을 앞에 붙이면 끝에 실제 세션을 한 번 열어(구독 사용량을 쓴다. sonnet 으로 30초쯤) 세션이 지도를 쓰는지 본다
#   KEEP=1 을 앞에 붙이면 임시 폴더를 지우지 않고 남긴다
# 시간과 크기는 Apple M1 16GB 에서 잰 값이다(2026-12-13).
# 단계: 1 설치  2 세션 시작 훅이 뒤에서 지도를 만든다(저장소 밖에)  3 다음 세션에 안내문이 실린다  4 조회의 답(rg 없는 컴퓨터의 길도)
#       5 고친 파일을 알리고 다시 뽑는다  6 작업트리는 캐시를 물려받고, 지우면 지도도 지워진다
#       7 엔진이 홈과 저장소에 아무것도 쓰지 않았다  8 (LIVE=1) 세션이 지도를 쓴다
# 코드 저장소로는 엔진 자신의 파이썬 꾸러미(파일 112개, 12만 줄)를 임시 폴더에 복사해 쓴다. 홈, 두뇌, Claude 설정은 임시 폴더에
# 만들고 끝나면 지운다. 실제 ~/.claude, ~/.changeling, 두뇌는 건드리지 않는다. 빌려 쓰는 홈에는 쓰지 않는다.
set -eu

here=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d "${TMPDIR:-/tmp}/changeling-codemap.XXXXXX")
tmp=$(cd "$tmp" && pwd -P)
[ -n "${KEEP:-}" ] || trap 'rm -rf "$tmp"' EXIT
export CHANGELING_HOME="$tmp/home" CHANGELING_BRAIN="$tmp/brain" CLAUDE_CONFIG_DIR="$tmp/claude" CHANGELING_CLAUDE_DIR="$tmp/claude"
export CHANGELING_CLAUDE=none CHANGELING_DENSE=off
unset CHANGELING_CHILD CHANGELING_CODEMAP CHANGELING_CODEMAP_ENGINE CHANGELING_CODEMAP_RETRY 2>/dev/null || true
cli="$here/plugin/scripts/changeling.py"
repo="$tmp/repo"
real_home=$HOME
failed=0

fail() { echo "FAIL: $*" >&2; exit 1; }
bad() { echo "FAIL: $*" >&2; failed=1; }
ok() { echo "ok - $*"; }
changeling() { python3 "$cli" "$@"; }
# 엔진이 도는 명령은 빈 홈으로 돌린다. 끝에 그 홈이 비어 있는지를 본다(엔진이 홈에 무엇을 쓰는지 확인)
inrepo() { (cd "$repo" && HOME="$tmp/emptyhome" python3 "$cli" "$@"); }
now() { python3 -c 'import time; print(time.time())'; }
# 명령을 돌리고 그 명령(과 자식)이 쓴 CPU 시간(초)을 낸다
cpu() { python3 -c 'import os, subprocess, sys; subprocess.run(sys.argv[1:], stdout=subprocess.DEVNULL); t = os.times(); print("%.1f" % (t.children_user + t.children_system))' "$@"; }
since() { python3 -c 'import sys, time; print("%.1f" % (time.time() - float(sys.argv[1])))' "$1"; }
field() { python3 -c 'import json, sys; print(json.load(open(sys.argv[1])).get(sys.argv[2], ""))' "$1" "$2"; }
wait_for() {
  deadline=$(($(date +%s) + $1)) && shift
  until "$@"; do
    [ "$(date +%s)" -lt "$deadline" ] || return 1
    sleep 0.5
  done
}
# 세션 시작 훅을 플러그인이 선언한 명령과 입력(표준 입력의 JSON)으로 부른다. $1 세션 이름
start() {
  printf '{"source":"startup","session_id":"%s","cwd":"%s"}' "$1" "$repo" | (cd "$repo" && HOME="$tmp/emptyhome" "$here/plugin/bin/changeling" hook session-start) \
    | python3 -c 'import json, sys; print(json.load(sys.stdin)["hookSpecificOutput"]["additionalContext"])'
}

mkdir -p "$tmp/emptyhome"
changeling init >/dev/null

# 1. 설치
if [ -n "${CODEMAP_HOME:-}" ]; then
  [ -x "$CODEMAP_HOME/codemap/venv/bin/graphify" ] || fail "CODEMAP_HOME 에 설치된 엔진이 없다: $CODEMAP_HOME/codemap/venv/bin/graphify"
  export CHANGELING_CODEMAP_ENGINE="$CODEMAP_HOME/codemap/venv/bin/graphify"
  venv="$CODEMAP_HOME/codemap/venv"
  ok "1 설치를 건너뛰고 빌려 쓴다: $CHANGELING_CODEMAP_ENGINE"
else
  t=$(now)
  python3 "$here/plugin/scripts/codemap_setup.py" install >"$tmp/install.log" 2>&1 || { cat "$tmp/install.log"; fail "설치 실패"; }
  venv="$CHANGELING_HOME/codemap/venv"
  [ -x "$venv/bin/graphify" ] && [ "$(field "$CHANGELING_HOME/codemap/install.json" ok)" = True ] || fail "설치 기록이나 엔진이 없다"
  ok "1 설치 $(since "$t")초 · 디스크 $(du -sh "$CHANGELING_HOME/codemap" | cut -f1 | tr -d ' ') · $(field "$CHANGELING_HOME/codemap/install.json" version) · rg $(field "$CHANGELING_HOME/codemap/install.json" rg)"
fi
changeling doctor | grep "코드 지도" || true

# 코드 저장소: 엔진 자신의 파이썬 꾸러미를 복사해 커밋한다
pkg=$(ls -d "$venv"/lib/python*/site-packages/graphify | head -1)
mkdir -p "$repo" && cp -R "$pkg" "$repo/graphify" && find "$repo" -name '__pycache__' -type d -prune -exec rm -rf {} +
git -C "$repo" init -q && git -C "$repo" add -A && git -C "$repo" -c user.name=t -c user.email=t@example.invalid commit -q -m init
files=$(git -C "$repo" ls-files '*.py' | wc -l | tr -d ' ')
lines=$(cat $(git -C "$repo" ls-files '*.py' | sed "s|^|$repo/|") | wc -l | tr -d ' ')

# 2. 세션 시작 훅이 뒤에서 지도를 만든다
t=$(now)
start s1 >"$tmp/s1.txt"
grep -q "코드 지도" "$tmp/s1.txt" && bad "지도가 없는데 첫 세션에 안내문이 실렸다"
built() { ls "$CHANGELING_HOME"/codemap/graphs/*/build.json >/dev/null 2>&1 && [ "$(field "$(ls "$CHANGELING_HOME"/codemap/graphs/*/build.json)" ok)" = True ]; }
wait_for 300 built || { cat "$CHANGELING_HOME"/codemap/graphs/*/build.json 2>/dev/null; fail "5분 안에 지도가 만들어지지 않았다"; }
box=$(dirname "$(ls "$CHANGELING_HOME"/codemap/graphs/*/build.json)")
[ -f "$box/graphify-out/graph.json" ] || fail "지도 파일이 없다"
ok "2 세션 시작 뒤 $(since "$t")초에 지도가 생겼다 (파이썬 파일 ${files}개 ${lines}줄 · 만드는 데 $(field "$box/build.json" seconds)초 · 디스크 $(du -sh "$box" | cut -f1 | tr -d ' '))"

# 3. 다음 세션에 안내문이 실린다
start s2 >"$tmp/s2.txt"
grep -q "코드 지도: 이 저장소(repo)" "$tmp/s2.txt" && grep -q 'changeling code chain A B' "$tmp/s2.txt" || { cat "$tmp/s2.txt"; fail "다음 세션에 안내문이 실리지 않았다"; }
ok "3 다음 세션에 안내문이 실린다 ($(python3 -c 'import sys; t = open(sys.argv[1], encoding="utf-8").read(); i = t.index("코드 지도:"); print(len(t[i:].split("\n\n")[0]))' "$tmp/s2.txt")자)"

# 4. 조회의 답 (엔진의 판을 고정해 두어 줄 번호가 같다)
t=$(now)
inrepo code def file_hash >"$tmp/def.txt" 2>&1 || true
grep -q "graphify/cache.py:[0-9]*  def file_hash" "$tmp/def.txt" || { cat "$tmp/def.txt"; bad "def 가 정의한 곳을 짚지 못했다"; }
inrepo code callers detect_incremental >"$tmp/callers.txt" 2>&1 || true
grep -q "graphify/cli.py:[0-9]*  dispatch_command()" "$tmp/callers.txt" || { cat "$tmp/callers.txt"; bad "callers 가 별칭으로 부르는 호출처를 짚지 못했다"; }
grep -q "^rg " "$tmp/callers.txt" || { cat "$tmp/callers.txt"; bad "callers 의 답에 글자 검색으로 맞춰 본 줄이 없다"; }
inrepo code chain dispatch_command to_json >"$tmp/chain.txt" 2>&1 || true
grep -q "dispatch_command() -> to_json()" "$tmp/chain.txt" || { cat "$tmp/chain.txt"; bad "chain 이 호출 경로를 내지 못했다"; }
inrepo code outline graphify/cache.py >"$tmp/outline.txt" 2>&1 || true
[ "$(grep -c "^graphify/cache.py:" "$tmp/outline.txt")" -ge 10 ] || bad "outline 이 파일의 심볼을 내지 못했다"
if inrepo code install >"$tmp/deny.txt" 2>&1; then bad "읽기 전용이 아닌 명령이 통과했다"; fi
ok "4 조회 다섯 번 $(since "$t")초 (def, callers, chain, outline 의 답이 맞고, install 은 막힌다)"
# rg 가 없는 컴퓨터에서는 callers 의 글자 검색을 git grep 으로 한다. 그 답이 rg 일 때와 글자까지 같은지 본다.
# 사용자의 git 설정이 답을 바꾸지 않는지도 함께 본다: 열 번호 표시, 색 강제, 서브모듈 재귀를 켜 둔 채로 돌린다
# (고정하기 전에는 차례로 답에 열 번호가 섞이고, 빠진 호출 줄이 있는데 "rg agrees"가 나오고, 검색이 거부됐다)
for kv in grep.column=true color.grep=always submodule.recurse=true; do git -C "$repo" config "${kv%%=*}" "${kv#*=}"; done
same=0
for s in detect_incremental file_hash to_json normalize_id _rebuild_code_inner; do
  inrepo code callers "$s" >"$tmp/rg.txt" 2>&1 || true
  (export CHANGELING_CODEMAP_RG=off; inrepo code callers "$s") >"$tmp/gg.txt" 2>&1 || true
  if cmp -s "$tmp/rg.txt" "$tmp/gg.txt" && grep -q "^rg " "$tmp/gg.txt"; then same=$((same + 1)); else diff "$tmp/rg.txt" "$tmp/gg.txt" | head -5; fi
done
for k in grep.column color.grep submodule.recurse; do git -C "$repo" config --unset "$k"; done
[ "$same" = 5 ] || bad "git grep 으로 맞춰 본 callers 의 답이 rg 일 때와 다르다 (같은 것 $same/5)"
if [ -x "$venv/bin/rg" ] || command -v rg >/dev/null 2>&1; then with="rg 일 때와 같다"; else with="나온다 (이 컴퓨터에는 rg 가 없어 두 번 다 git grep 이다)"; fi
[ "$same" != 5 ] || ok "4 rg 없는 길: callers 다섯 개를 git grep 으로 맞춰 본 답이 $with"

# 5. 고친 파일을 알리고 다시 뽑는다
printf '\n\ndef zz_probe_added():\n    return file_hash\n' >>"$repo/graphify/ids.py"
inrepo code def zz_probe_added >"$tmp/stale.txt" 2>&1 || true
grep -q "바뀐 파일이 있다(graphify/ids.py)" "$tmp/stale.txt" || { cat "$tmp/stale.txt"; bad "고친 파일을 알리지 않았다"; }
t=$(now)
found() { inrepo code def zz_probe_added 2>/dev/null | grep -q "graphify/ids.py:[0-9]*  def zz_probe_added"; }
wait_for 60 found || bad "고친 뒤 1분 안에 새 함수가 지도에 들어오지 않았다"
ok "5 고친 파일을 알리고 뒤에서 다시 뽑았다 (새 함수가 $(since "$t")초 뒤 조회된다)"
git -C "$repo" checkout -q graphify/ids.py
inrepo code def file_hash >/dev/null 2>&1 || true   # 되돌린 것을 알아채고 다시 뽑게 한다
gone() { ! inrepo code def zz_probe_added 2>/dev/null | grep -q "def zz_probe_added"; }
wait_for 60 gone || bad "되돌린 뒤 1분 안에 지도가 따라오지 않았다"

# 6. 작업트리: 같은 저장소의 지도에서 캐시를 물려받아 만들고, 작업트리를 지우면 지도도 지워진다
inrepo code refresh >/dev/null 2>&1 || true   # 되돌린 뒤의 갱신이 끝나 있게 한다
git -C "$repo" worktree add -q "$tmp/wt"
# 물려받을 것이 없는 빈 홈에서 한 번(처음부터 다 뽑는다), 지도가 있는 홈에서 한 번
full=$(cd "$tmp/wt" && CHANGELING_HOME="$tmp/home2" CHANGELING_CODEMAP_ENGINE="$venv/bin/graphify" HOME="$tmp/emptyhome" cpu python3 "$cli" code refresh)
seeded=$(cd "$tmp/wt" && HOME="$tmp/emptyhome" cpu python3 "$cli" code refresh)
wtbox=$(dirname "$(ls "$CHANGELING_HOME"/codemap/graphs/wt-*/build.json)")
[ "$(field "$wtbox/build.json" ok)" = True ] || bad "작업트리의 지도를 만들지 못했다"
wtsec=$(field "$wtbox/build.json" seconds)
(cd "$tmp/wt" && HOME="$tmp/emptyhome" python3 "$cli" code callers detect_incremental 2>/dev/null) | grep -q "graphify/cli.py:[0-9]*  dispatch_command()" \
  || bad "작업트리의 지도가 답하지 못했다"
python3 -c 'import sys; sys.exit(0 if float(sys.argv[2]) < float(sys.argv[1]) * 0.6 else 1)' "$full" "$seeded" || bad "캐시를 물려받았는데 CPU 시간이 줄지 않았다(${full}초 → ${seeded}초)"
git -C "$repo" worktree remove --force "$tmp/wt"
changeling maintain >/dev/null 2>&1 || true
[ ! -e "$wtbox" ] || bad "작업트리를 지웠는데 지도가 남았다"
[ -f "$box/graphify-out/graph.json" ] || bad "남아 있는 저장소의 지도까지 지웠다"
ok "6 작업트리의 지도: 처음부터 뽑으면 CPU ${full}초, 캐시를 물려받으면 ${seeded}초(${wtsec}초 걸린다). 작업트리를 지우면 지도도 지워진다"

# 7. 엔진이 홈과 저장소에 아무것도 쓰지 않았다
sleep 2
before=$failed
# macOS 의 /usr/bin/python3 은 돌린 스크립트의 바이트코드를 ~/Library/Caches/com.apple.python 에 둔다. 엔진이 쓴 것이 아니므로 뺀다
wrote=$(find "$tmp/emptyhome" -type f -not -path "$tmp/emptyhome/Library/Caches/com.apple.python/*" | head -5)
[ -z "$wrote" ] || { echo "$wrote"; bad "엔진이 홈 폴더에 파일을 썼다"; }
[ -z "$(git -C "$repo" status --porcelain)" ] || { git -C "$repo" status --porcelain | head; bad "저장소에 파일이 생기거나 바뀌었다"; }
[ ! -e "$CLAUDE_CONFIG_DIR/CLAUDE.md" ] && [ ! -e "$CLAUDE_CONFIG_DIR/skills/graphify" ] || bad "Claude 설정 폴더에 graphify 의 지침이나 스킬이 생겼다"
[ "$failed" != "$before" ] || ok "7 홈, 저장소, Claude 설정 폴더에 아무것도 쓰지 않았다 (지도는 $box 에만 있다)"

# 8. 실제 세션이 지도를 쓴다
if [ -n "${LIVE:-}" ]; then
  python3 "$here/plugin/scripts/permissions.py" add >/dev/null
  # 세션은 로그인된 실제 설정 폴더로 띄운다(임시 폴더에는 로그인이 없다). 사용자 설정은 싣지 않고(--setting-sources), 세션 기록을
  # 남기지 않으며(--no-session-persistence), 세션 안의 changeling 은 CHANGELING_CLAUDE_DIR 로 임시 폴더만 본다
  settings="$CLAUDE_CONFIG_DIR/settings.json"
  unset CLAUDE_CONFIG_DIR
  HOME=$real_home
  q='터미널에서 `graphify update <경로>`를 실행하면 graph.json 파일이 디스크에 쓰이기까지 어떤 함수들을 차례로 거치는지, 호출이 일어나는 파일:줄과 함께 순서대로 알려 줘.'
  (cd "$repo" && ENABLE_CLAUDEAI_MCP_SERVERS=false claude -p "$q" --setting-sources project,local --strict-mcp-config --disallowedTools "mcp__*" \
    --plugin-dir "$here/plugin" --settings "$settings" --model "${MODEL:-sonnet}" --no-session-persistence \
    --output-format stream-json --verbose </dev/null >"$tmp/live.jsonl" 2>&1) || true
  python3 - "$tmp/live.jsonl" <<'PY' || bad "실제 세션이 지도를 쓰지 않았거나 답이 틀렸다"
import json, sys
calls, res = [], {}
for line in open(sys.argv[1], encoding="utf-8", errors="replace"):
    try:
        m = json.loads(line)
    except ValueError:
        continue
    if m.get("type") == "assistant":
        for c in (m.get("message") or {}).get("content") or []:
            if c.get("type") == "tool_use":
                calls.append(str((c.get("input") or {}).get("command") or c.get("name")))
    elif m.get("type") == "result":
        res = m
used = [c for c in calls if "changeling code" in c]
ans, u = str(res.get("result") or ""), res.get("usage") or {}
good = all(k in ans for k in ("_rebuild_code", "to_json", "watch.py"))
# 지도 조회가 승인 창에 걸리면 안 된다. 세션이 스스로 쓴 다른 셸 명령($( ) 같은 것)이 거부되는 것은 이 점검이 볼 일이 아니다
denied = [d for d in res.get("permission_denials") or [] if "changeling code" in json.dumps(d.get("tool_input"), ensure_ascii=False)]
print(f"{'ok' if used and good and not denied else 'not ok'} - 8 실제 세션: 지도 조회가 든 도구 호출 {len(used)}번(전체 {len(calls)}번) · "
      f"{res.get('num_turns')}턴 · 입력 "
      f"{(u.get('input_tokens') or 0) + (u.get('cache_creation_input_tokens') or 0) + (u.get('cache_read_input_tokens') or 0)}토큰 · "
      f"출력 {u.get('output_tokens')}토큰 · 지도 조회의 승인 거부 {len(denied)}건 · 답에 호출 경로 {'있음' if good else '없음'}")
sys.exit(0 if used and good and not denied else 1)
PY
fi

[ "$failed" = 0 ] || exit 1
echo "모두 통과"
