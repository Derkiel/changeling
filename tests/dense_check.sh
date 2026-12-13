#!/bin/sh
# 의미 검색이 이 컴퓨터에서 설치부터 끝내기까지 도는지 확인하고, 걸리는 시간과 쓰는 자원을 잰다.
#   sh tests/dense_check.sh
#       설치부터 한다. 가상환경과 모델을 PyPI 와 Hugging Face 에서 새로 받아 임시 폴더에 푼다: 내려받는 양 약 0.5GB,
#       푼 크기 약 1.2GB. 3~4분 걸린다(설치 시간은 망 속도에 따라 다르다)
#   DENSE_HOME=<설치된 홈> sh tests/dense_check.sh
#       설치를 건너뛰고 그 홈(dense 폴더가 있는 CHANGELING_HOME)의 가상환경과 모델을 빌려 쓴다. 2분 40초쯤 걸린다
#   KEEP=1 을 앞에 붙이면 임시 폴더를 지우지 않고 남긴다
# 시간과 크기는 Apple M1 16GB 에서 잰 값이다(2026-12-13).
# 단계: 1 설치  2 두뇌와 색인  3 바꿔 말한 질의의 검색  4 프롬프트 훅  5 죽인 서버가 스스로 돌아오는가
#       6 평가 세트 표(changeling dense eval)  7 쉬는 서버의 CPU 와 메모리  8 끝내기
# 홈, 두뇌, Claude 설정을 임시 폴더 하나에 만들고, 끝나면 서버를 끝내고 지운다. 실제 ~/.claude, ~/.changeling, 두뇌는
# 건드리지 않는다. 빌려 쓰는 홈의 설정, 색인, 서버도 건드리지 않는다. claude 를 부르지 않고 돈이 드는 서비스를 쓰지 않는다.
set -eu

here=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d "${TMPDIR:-/tmp}/changeling-dense.XXXXXX")
tmp=$(cd "$tmp" && pwd -P) # macOS 의 TMPDIR 은 / 로 끝나서 경로에 // 가 생긴다. 비교가 어긋나지 않게 정리한다
# CHANGELING_CLAUDE=none: 뒤에서 도는 정리가 claude 를 띄우지 않게 한다
export CHANGELING_HOME="$tmp/home" CHANGELING_BRAIN="$tmp/brain" CLAUDE_CONFIG_DIR="$tmp/claude" CHANGELING_CLAUDE=none
unset CHANGELING_CHILD CHANGELING_DENSE CHANGELING_DENSE_PYTHON 2>/dev/null || true
cli="$here/plugin/scripts/changeling.py"
corpus="$here/plugin/eval/search/corpus"
box="$CHANGELING_HOME/dense"
tab=$(printf '\t')
failed=0

fail() { echo "FAIL: $*" >&2; exit 1; }   # 뒤 단계를 돌 수 없을 때
bad() { echo "FAIL: $*" >&2; failed=1; }  # 뒤 단계는 돌 수 있을 때. 끝까지 돌고 0 이 아닌 코드로 끝낸다
ok() { echo "ok - $*"; }
changeling() { python3 "$cli" "$@"; }
now() { python3 -c 'import time; print(time.time())'; }
since() { python3 -c 'import sys, time; print("%.1f" % (time.time() - float(sys.argv[1])))' "$1"; }
# 조건이 될 때까지 0.5초마다 다시 본다. $1 초가 지나면 그만둔다
wait_for() {
  deadline=$(($(date +%s) + $1)) && shift
  until "$@"; do
    [ "$(date +%s)" -lt "$deadline" ] || return 1
    sleep 0.5
  done
}
# 이 임시 홈의 가상환경으로 뜬 서버 프로세스 ("pid 명령줄" 줄)
servers() { ps -Aww -o pid= -o args= | grep -F "dense_server.py" | grep -F "$box/" || true; }
quiet() { [ -z "$(servers)" ]; }
gone() { ! kill -0 "$1" 2>/dev/null; }
# 서버의 pid. 묻는 쪽(dense.py)이 서버를 찾을 때 읽는 기록 파일(server.json)에 있다
server_pid() { python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["pid"])' "$box/server.json"; }
served() { # 서버가 지금까지 답한 질의 수
  n=$(changeling dense status | sed -n 's/.*답한 질의 \([0-9]*\)건.*/\1/p')
  echo "${n:-0}"
}
indexed() { # 두뇌의 모든 쪽이 색인됐고 밀린 것이 없다
  case "$(changeling dense status)" in *"색인 대기"*) return 1 ;; *"색인 ${pages}쪽"*) return 0 ;; esac
  return 1
}
calibrated() { [ -n "$(ls "$box"/calib/*.json 2>/dev/null)" ]; } # 서버가 알림 문턱을 잡으면 여기에 적어 둔다
queries() { # 평가 세트에서 $1 유형의 질의를 "정답 쪽<탭>질의" 줄로
  python3 -c '
import json, sys
for ln in open(sys.argv[1], encoding="utf-8"):
    q = json.loads(ln) if ln.strip() else {}
    if q.get("type") == sys.argv[2]:
        print(q["gold"][0] + "\t" + q["q"])' "$here/plugin/eval/search/queries.jsonl" "$1"
}
first() { python3 -c 'import json, sys; r = json.load(sys.stdin); print(r[0]["path"] if r else "-")'; } # search --json 의 1위
# 프롬프트 훅을 플러그인이 선언한 명령(bin/changeling hook prompt-submit)과 입력(표준 입력의 JSON)으로 부른다.
# $1 세션 이름, $2 요청. 출력은 hook.out 에, 걸린 초는 hook.sec 에 남기고 훅의 종료 코드를 돌려준다(30초가 지나도 안 끝나면 124)
hook() {
  python3 -c '
import json, subprocess, sys, time
cmd, out, sec, sid, prompt = sys.argv[1:6]
payload = json.dumps({"session_id": sid, "prompt": prompt, "cwd": "/w"}, ensure_ascii=False).encode("utf-8")
with open(out, "wb") as fh:
    t = time.time()
    try:
        code = subprocess.run([cmd, "hook", "prompt-submit"], input=payload, stdout=fh, timeout=30).returncode
    except subprocess.TimeoutExpired:
        code = 124
    took = time.time() - t
with open(sec, "w") as fh:
    fh.write("%.2f\n" % took)
sys.exit(code)' "$here/plugin/bin/changeling" "$tmp/hook.out" "$tmp/hook.sec" "$1" "$2"
}
told() { # 방금 부른 훅이 평가 세트의 $1 쪽을 알렸는가. 출력이 JSON 이 아니어도 실패다
  python3 -c '
import json, sys
text = open(sys.argv[1], encoding="utf-8").read().strip()
ctx = json.loads(text)["hookSpecificOutput"]["additionalContext"] if text else ""
sys.exit(0 if sys.argv[2] in ctx else 1)' "$tmp/hook.out" "$CHANGELING_BRAIN/domain/$1.md"
}
cleanup() {
  code=$?
  set +e
  # 경로가 길면 소켓이 임시 폴더 밖(시스템 임시 폴더)에 생긴다. 죽은 서버가 남긴 것까지 지우려고 자리를 적어 둔다
  sock=$(python3 -c 'import json, sys; a = json.load(open(sys.argv[1])).get("addr", ""); print(a[5:] if a.startswith("unix:") else "")' "$box/server.json" 2>/dev/null)
  changeling dense stop >/dev/null 2>&1
  left=10
  while ! quiet && [ "$left" -gt 0 ]; do # 모델을 올리는 중인 서버는 stop 을 받지 못한다
    servers | awk '{ print $1 }' | xargs kill 2>/dev/null
    sleep 1
    left=$((left - 1))
  done
  [ -S "$sock" ] && rm -f "$sock"
  if [ -n "${KEEP:-}" ]; then
    echo "임시 폴더를 남겼다: $tmp"
  else
    rm -rf "$tmp" # 빌려 쓴 홈으로 가는 링크는 링크만 지워진다
  fi
  exit "$code"
}
trap cleanup EXIT
trap 'exit 130' INT TERM HUP

start=$(now)
mkdir -p "$box" "$CLAUDE_CONFIG_DIR"

# 1. 설치
if [ -n "${DENSE_HOME:-}" ]; then
  [ -x "$DENSE_HOME/dense/venv/bin/python" ] && [ -f "$DENSE_HOME/dense/install.json" ] \
    || fail "DENSE_HOME 에 설치된 의미 검색이 없다: $DENSE_HOME"
  src=$(cd "$DENSE_HOME" && pwd -P)
  # 가상환경과 모델은 링크로 빌리고, 설치 기록과 의미 검색 설정(dense*)은 복사한다. 서버, 색인, 문턱은 임시 홈에 따로 생긴다
  ln -s "$src/dense/venv" "$src/dense/hf" "$box/"
  cp "$src/dense/install.json" "$box/"
  if [ -f "$src/config.json" ]; then
    python3 -c '
import json, sys
saved = json.load(open(sys.argv[1], encoding="utf-8"))
json.dump({k: v for k, v in saved.items() if k.startswith("dense")}, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False)' \
      "$src/config.json" "$CHANGELING_HOME/config.json"
  fi
  ok "1. 설치는 건너뛰고 설치된 홈을 빌려 쓴다: $src (dense 폴더 $(du -sh "$src/dense" | cut -f1))"
else
  # uv 가 받은 것도 임시 폴더에 둔다: 처음 설치하는 조건으로 재고, 끝나면 함께 지운다
  export UV_CACHE_DIR="$tmp/uv-cache"
  echo "1. 설치한다. 가상환경과 모델을 새로 받는다(내려받는 양 약 0.5GB, 푼 크기 약 1.2GB)"
  t=$(now)
  python3 "$here/plugin/scripts/dense_setup.py" install >"$tmp/install.log" 2>&1 \
    || { cat "$tmp/install.log"; fail "의미 검색 설치가 실패했다"; }
  ok "1. 설치 $(since "$t")초, dense 폴더 $(du -sh "$box" | cut -f1)"
fi
case "$(changeling dense status)" in
  *"설치 안 됨"* | *"꺼짐"*) fail "의미 검색을 쓸 수 없다: $(changeling dense status)" ;;
esac

# 2. 두뇌를 만들고 평가 세트 60쪽을 넣은 뒤, 서버를 새로 띄워 색인이 끝날 때까지 잰다
[ "$(ls "$corpus"/*.md | wc -l | tr -d ' ')" = 60 ] || fail "평가 세트가 60쪽이 아니다: $corpus"
changeling init >/dev/null
cp "$corpus"/*.md "$CHANGELING_BRAIN/domain/"
# 색인 대상은 검색 대상과 같다: 평가 세트 60쪽에 두뇌 뼈대의 쪽(profile.md)이 더해진다
pages=$(python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import changeling; print(len(changeling.searchable(changeling.brain())))' "$here/plugin/scripts") \
  || fail "두뇌의 쪽 수를 세지 못했다"
# 설치는 끝나면서 서버를 띄운다. 그 서버를 끝내고 문턱 기록을 지워, 어느 방식으로 돌려도 "띄우기 → 색인 → 문턱"을 처음부터 잰다
left=90
while ! quiet; do
  left=$((left - 1))
  [ "$left" -gt 0 ] || fail "설치가 띄운 서버를 끝내지 못했다: $(servers)"
  changeling dense stop >/dev/null 2>&1 || true # 모델을 올리는 중이면 다 뜬 뒤에야 받는다
  sleep 1
done
rm -rf "$box/calib"
t=$(now)
case "$(changeling dense start)" in
  *"뒤에서 띄웠습니다"*) ;;
  *) fail "서버를 띄우지 못했다: $(changeling dense status)" ;;
esac
wait_for 180 indexed || { cat "$box/server.log"; fail "3분 안에 ${pages}쪽을 색인하지 못했다: $(changeling dense status)"; }
took=$(since "$t")
wait_for 120 calibrated || { cat "$box/server.log"; fail "2분 안에 알림 문턱을 잡지 못했다"; }
ok "2. 서버를 띄워 ${pages}쪽(평가 세트 60쪽 + 두뇌 뼈대 $((pages - 60))쪽)을 색인하기까지 ${took}초, 알림 문턱을 잡기까지 $(since "$t")초"

# 3. 바꿔 말한 질의(정답 쪽과 낱말이 겹치지 않는다): 1위가 정답인 것을 의미 검색을 켰을 때와 껐을 때로 센다
queries paraphrase >"$tmp/para.tsv"
: >"$tmp/rank.tsv"
count=0 on=0 off=0 example=""
before=$(served)
while IFS="$tab" read -r gold q <&3; do
  count=$((count + 1))
  a=$(changeling search "$q" --json | first) || fail "검색이 실패했다: $q"
  b=$(CHANGELING_DENSE=off python3 "$cli" search "$q" --json | first) || fail "글자 검색이 실패했다: $q"
  printf '%s\t%s\t%s\t%s\n' "$gold" "$a" "$b" "$q" >>"$tmp/rank.tsv"
  if [ "$a" = "domain/$gold.md" ]; then on=$((on + 1)); fi
  if [ "$b" = "domain/$gold.md" ]; then off=$((off + 1)); fi
  if [ -z "$example" ] && [ "$a" = "domain/$gold.md" ] && [ "$b" != "domain/$gold.md" ]; then
    example="\"$q\" → 정답 $gold: 글자 검색 1위 $b, 의미 검색 1위 $a"
  fi
done 3<"$tmp/para.tsv"
answered=$(($(served) - before))
[ "$count" = 15 ] || bad "바꿔 말한 질의가 15개가 아니다: ${count}개"
# 서버가 늦으면 그 검색은 말없이 글자 검색으로 답한다. 서버가 실제로 답한 수를 확인한다
[ "$answered" = "$count" ] || bad "의미 검색 서버가 ${count}번 가운데 ${answered}번만 답했다"
[ -n "$example" ] || fail "글자 검색은 1위로 못 올리고 의미 검색은 올린 질의가 하나도 없다"
ok "3. 바꿔 말한 질의 ${count}개 가운데 1위가 정답: 의미 검색 ${on}개, 글자 검색만 ${off}개 (서버가 답한 질의 ${answered}건)"
echo "     예: $example"

# 4. 프롬프트 훅: 그런 질의에 정답 쪽을 알리는가, 얼마나 걸리는가 (Claude Code 가 훅에 주는 시간은 5초다)
heard=0 gold="" q=""
while IFS="$tab" read -r g a b text <&3; do
  hook "p-$g" "$text" || bad "훅이 실패했다: $text"
  if told "$g"; then
    heard=$((heard + 1))
    if [ -z "$q" ] && [ "$a" = "domain/$g.md" ] && [ "$b" != "domain/$g.md" ]; then gold=$g q=$text; fi
  fi
done 3<"$tmp/rank.tsv"
[ -n "$q" ] || fail "의미 검색만 1위로 올린 질의 가운데 훅이 정답 쪽을 알린 것이 없다"
: >"$tmp/hook.times"
for i in 1 2 3 4 5; do
  hook "t-$i" "$q" || bad "훅이 실패했다: $q"
  told "$gold" || bad "훅이 정답 쪽($gold)을 알리지 않았다: $(cat "$tmp/hook.out")"
  cat "$tmp/hook.sec" >>"$tmp/hook.times"
done
slow=$(awk '$1 >= 5 { n++ } END { print n + 0 }' "$tmp/hook.times")
[ "$slow" = 0 ] || bad "훅이 5초를 넘겼다: $(tr '\n' ' ' <"$tmp/hook.times")"
range=$(awk 'NR == 1 || $1 < lo { lo = $1 } NR == 1 || $1 > hi { hi = $1 } END { print "최소 " lo "초, 최대 " hi "초" }' "$tmp/hook.times")
export CHANGELING_DENSE=off
hook "off" "$q" || bad "의미 검색을 끈 훅이 실패했다"
unset CHANGELING_DENSE
if told "$gold"; then bad "의미 검색을 꺼도 같은 쪽을 알린다. 이 질의로는 의미 검색이 알렸다고 말할 수 없다: $q"; fi
ok "4. 훅이 \"$q\" 에 정답 쪽($gold)을 알렸다: $(head -1 "$tmp/hook.times" | tr -d '\n')초. 다섯 번 재면 $range (의미 검색을 끄면 알리지 않는다)"
echo "     바꿔 말한 질의 ${count}개 가운데 훅이 정답 쪽을 알린 것은 ${heard}개다"

# 5. 서버를 SIGKILL 로 죽인다. 다음 훅은 글자 검색으로 답하고, 서버는 스스로 돌아와야 한다
queries exact >"$tmp/exact.tsv"
IFS="$tab" read -r exact_gold exact_q <"$tmp/exact.tsv" || fail "평가 세트에 exact 질의가 없다"
old=$(server_pid) || fail "서버 기록(server.json)을 읽지 못했다"
# 색인과 질의를 막 끝낸 서버의 메모리를 적어 둔다. 한동안 쉰 서버(7단계)의 값은 운영체제가 메모리를 압축해 이보다 작게 나온다
worked=$(LC_ALL=C ps -o rss= -p "$old" | awk '{ printf "%.0f", $1 / 1024 }')
kill -9 "$old" || fail "서버 프로세스가 없다 (pid $old)"
wait_for 10 gone "$old" || fail "SIGKILL 뒤에도 서버가 살아 있다 (pid $old)"
case "$(changeling dense status)" in *"쉬는 중"*) ;; *) bad "죽인 서버가 아직 답한다: $(changeling dense status)" ;; esac
t=$(now)
hook "k" "$exact_q" || bad "서버가 죽은 뒤 훅이 0 이 아닌 코드로 끝났다"
told "$exact_gold" || bad "서버가 죽은 뒤 훅이 글자 검색으로 알리지 못했다($exact_q → $exact_gold): $(cat "$tmp/hook.out")"
fallback=$(tr -d '\n' <"$tmp/hook.sec")
wait_for 120 indexed || { cat "$box/server.log"; fail "죽은 서버가 2분 안에 돌아오지 않았다: $(changeling dense status)"; }
took=$(since "$t")
new=$(server_pid) || fail "돌아온 서버의 기록을 읽지 못했다"
[ "$new" != "$old" ] || bad "서버 기록의 pid 가 그대로다: $old"
again=0
hears_again() { again=$((again + 1)) && hook "b-$again" "$q" && told "$gold"; } # 뜬 직후에는 문턱을 아직 못 읽었을 수 있다
wait_for 10 hears_again || bad "돌아온 서버로 훅이 정답 쪽($gold)을 알리지 못했다"
ok "5. 서버(pid $old)를 죽인 뒤 훅은 글자 검색으로 ${fallback}초 만에 답했고, 서버는 ${took}초 만에 스스로 돌아와(pid $new) 다시 의미 검색으로 알렸다"

# 6. 평가 세트 표. 출력을 그대로 보여 준다
echo "6. changeling dense eval 을 돌린다 (1분쯤)"
t=$(now)
if changeling dense eval >"$tmp/eval.out" 2>"$tmp/eval.err"; then
  cat "$tmp/eval.out"
  rows=$(grep -c -e "의미+글자" -e "글자만" "$tmp/eval.out" || true)
  [ "$rows" = 8 ] || bad "평가 표가 여덟 줄이 아니다: ${rows}줄"
  ok "6. changeling dense eval $(since "$t")초"
else
  cat "$tmp/eval.out" "$tmp/eval.err"
  bad "changeling dense eval 이 실패했다"
fi

# 7. 쉬는 서버가 쓰는 자원: 요청 없이 60초 동안 5초마다 본다
pid=$(server_pid) || fail "서버 기록(server.json)을 읽지 못했다"
: >"$tmp/idle.txt"
for i in 1 2 3 4 5 6 7 8 9 10 11 12; do
  sleep 5
  LC_ALL=C ps -o %cpu=,rss= -p "$pid" >>"$tmp/idle.txt" || fail "쉬는 동안 서버가 사라졌다 (pid $pid)"
done
idle=$(awk '{ c += $1; r += $2; if ($1 > cm) cm = $1; if ($2 > rm) rm = $2 }
  END { printf "CPU 평균 %.1f%% 최대 %.1f%%, 메모리(RSS) 평균 %.0fMB 최대 %.0fMB", c / NR, cm, r / NR / 1024, rm / 1024 }' "$tmp/idle.txt")
# macOS 는 쉬는 프로세스의 메모리를 압축하고, 그만큼 RSS 가 작게 나온다. 압축된 것까지 친 값(physical footprint)을 함께 적는다
foot=""
if command -v vmmap >/dev/null 2>&1; then
  foot=$(vmmap --summary "$pid" 2>/dev/null | sed -n 's/^Physical footprint: *//p')
fi
ok "7. 쉬는 서버(pid $pid, 60초 동안 12번): $idle${foot:+, 압축된 메모리까지 치면 $foot}. 색인과 질의를 막 끝낸 첫 서버는 죽이기 직전 ${worked}MB 였다"

# 8. 끝낸다
case "$(changeling dense stop)" in *"끝냈습니다"*) ;; *) bad "dense stop 이 서버를 찾지 못했다" ;; esac
if wait_for 15 quiet; then
  ok "8. 서버를 끝냈고 이 홈의 서버 프로세스가 남지 않았다"
else
  bad "dense stop 뒤에도 서버 프로세스가 남았다: $(servers)"
fi

[ "$failed" = 0 ] || fail "위의 FAIL 줄을 본다 (전체 $(since "$start")초)"
echo "모두 통과 (전체 $(since "$start")초)"
