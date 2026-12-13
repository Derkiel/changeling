#!/usr/bin/env python3
"""코드 지도: 코드 저장소의 함수·클래스·호출 관계를 미리 뽑아 두고 세션이 그것으로 찾게 한다. 표준 라이브러리만 쓴다.

뽑는 일은 graphify(PyPI 이름 graphifyy)가 한다. 코드를 tree-sitter 로 읽을 뿐 모델을 부르지 않고 망도 쓰지 않는다.
여기서는 그 엔진을 키트의 방식으로 부른다.
- 지도는 저장소 밖(~/.changeling/codemap/graphs/)에 둔다. 저장소의 파일, CLAUDE.md, .claude/ 는 건드리지 않는다.
- 세션이 시작될 때 뒤에서 만들고 고친다(바뀐 파일만 다시 뽑는다). 조회할 때 그 뒤로 바뀐 파일이 있으면 알리고 다시 뽑는다.
- 작업트리(git worktree)는 저마다 지도를 갖는다. 처음 만들 때 같은 저장소의 다른 지도에서 캐시를 물려받고, 저장소가 없어진 지도는 지운다.
- 조회는 읽기만 하는 명령만 통과시킨다. changeling 은 승인 없이 돌 수 있게 허용 규칙에 들어가므로, 파일을 쓰거나
  모델·망을 쓰는 graphify 명령(install, extract, add, clone …)은 이 길로 부를 수 없다.
- 엔진은 키와 계정 정보를 뺀 환경으로 돈다.

설치·지우기는 codemap_setup.py 가 한다(무엇을 내려받아 실행할지 정하는 일이라 changeling 명령에 넣지 않는다).
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import changeling  # noqa: E402

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None

# 저장소가 코드 저장소인지 볼 때 세는 확장자. 설정·자료 형식(json, yaml, css …)은 세지 않는다
SRC = (".py", ".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs", ".go", ".rs", ".java", ".kt", ".kts", ".swift",
       ".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".cs", ".rb", ".php", ".scala", ".m", ".mm", ".lua", ".dart", ".ex", ".exs",
       ".vue", ".svelte", ".zig", ".groovy", ".sql", ".sh")
LOOKUPS = ("def", "callers", "callees", "chain", "importers", "tests", "outline", "affected", "query", "explain", "path",
           "god-nodes", "cycles")
OPTIONS = ("--depth", "--budget", "--dfs", "--top", "--relation", "--no-tests", "--exclude-hubs", "--context", "--json")
KEEP_ENV = ("PATH", "HOME", "USER", "LOGNAME", "LANG", "LC_ALL", "LC_CTYPE", "TMPDIR", "TEMP", "TMP",
            "SYSTEMROOT", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "PATHEXT", "COMSPEC")

GUIDE = """코드 지도: 이 저장소({name})의 함수·클래스·호출 관계를 미리 뽑아 두었다. 이름이나 글자를 찾는 일은 grep이 빠르다. 지도는 grep 한 번으로 안 나오는 것에 쓴다.
- 실행 흐름을 따라갈 때: 진입 함수를 grep으로 찾은 뒤 `changeling code callees 함수`로 그 함수가 부르는 것을 본다(한 줄에 `파일:줄  부르는 함수`). 두 함수 사이의 경로는 `changeling code chain A B`.
- 누가 부르는지, 고치면 어디가 영향받는지: `changeling code callers 함수 --depth 2` · `changeling code affected 함수`
- 큰 파일의 구조: `changeling code outline 파일`(통째로 읽지 않고 줄 번호로 자리를 잡는다)
조회 여러 개는 Bash 한 번에 이어 부른다(`changeling code callees A; changeling code callees B`). 답의 `파일:줄` 주변만 읽고, 지도에 없으면 평소대로 찾는다. 답에 적는 줄 번호는 세어서 적지 않는다. 조회나 `grep -n`이 낸 번호를 쓴다."""

# rg 가 없는 컴퓨터에서 callers 를 돌리는 글(엔진의 파이썬으로 돈다). 엔진은 callers 의 답을 rg 글자 검색으로 맞춰 보는데,
# PyPI 의 rg 실행 파일은 macOS arm64 와 glibc 2.39 이상의 Linux x86_64 용뿐이다. 그 밖의 컴퓨터(Windows, Intel Mac, 오래된
# Linux, ARM Linux)에 rg 가 없으면 엔진은 "맞춰 보지 못했다"는 말만 붙이고, 그 말을 본 세션은 같은 이름을 다시 grep 한다(네 질문의 합이
# 28.5턴에서 36턴으로 늘었다. 측정 1회). 엔진의 검색 함수 하나만 git grep 으로 바꿔 끼운다. 이름 풀기, 언어별 검색 범위,
# 정의 줄 빼기, 답의 모양은 엔진 것 그대로라 답이 rg 일 때와 같다(tests/codemap_check.sh 4단계가 비교한다).
# 엔진의 판이 바뀌어 그 함수가 없으면 아무것도 바꾸지 않고 엔진 그대로 돈다.
GIT_GREP = r'''
import re, subprocess, sys
from graphify import terse
from graphify.__main__ import main


def git_grep(symbol, root, glob):
    """Same contract as terse._run_rg: (file, line, text) hits relative to root, or None when the search could not run."""
    # the user's git config must not change the output shape: column numbers, forced colour, submodule recursion (refuses --untracked)
    cmd = ["git", "-c", "grep.column=false", "-c", "submodule.recurse=false", "grep", "--no-color", "-n", "-I", "-z", "--untracked", "-F"]
    cmd += ["-w"] if re.fullmatch(r"\w+", symbol) else []
    cmd += ["-e", symbol, "--", *((glob,) if isinstance(glob, str) else (glob or ()))]
    try:
        r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode not in (0, 1):
        return None
    call, hits = re.compile(r"\b" + re.escape(symbol) + r"\s*\("), []
    for row in r.stdout.split("\n"):
        path, _, rest = row.partition("\0")
        no, _, text = rest.partition("\0")
        # rg skips hidden files and folders by default
        if no.isdigit() and call.search(text) and not any(p.startswith(".") for p in path.split("/")):
            hits.append((path, int(no), text.strip()))
    return hits


if hasattr(terse, "_run_rg"):
    terse._run_rg = git_grep
sys.argv[0] = "graphify"
sys.exit(main())
'''


def home():
    return changeling.HOME / "codemap"


def engine():
    """graphify 실행 파일. CHANGELING_CODEMAP_ENGINE 은 시험용이다."""
    v = os.environ.get("CHANGELING_CODEMAP_ENGINE")
    if v:
        return Path(v)
    d = home() / "venv"
    return d / ("Scripts/graphify.exe" if os.name == "nt" else "bin/graphify")


def enabled(c=None):
    c = c or changeling.cfg()
    return bool(c.get("codemap", True)) and os.environ.get("CHANGELING_CODEMAP") != "off"


def install_record():
    """codemap_setup.py 가 남긴 설치 기록: {"ok": bool, "at": …, "engine": …, "error": …, "tries": n}"""
    try:
        return json.loads((home() / "install.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def installed():
    return engine().exists() and (bool(install_record().get("ok")) or bool(os.environ.get("CHANGELING_CODEMAP_ENGINE")))


def ready(c=None):
    return enabled(c) and installed()


def git(root, *args, timeout=30):
    try:
        r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, errors="replace",
                           stdin=subprocess.DEVNULL, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout if r.returncode == 0 else ""


def repo_root(cwd):
    """이 폴더가 든 git 저장소의 맨 위. 홈 폴더 전체가 저장소인 경우(dotfiles)와 두뇌 폴더는 지도를 만들지 않는다."""
    if not cwd or not Path(cwd).is_dir():
        return None
    top = git(cwd, "rev-parse", "--show-toplevel", timeout=5).strip()
    if not top:
        return None
    root = Path(top).resolve()
    if root in (Path.home().resolve(), changeling.brain().resolve()):
        return None
    return root


def graph_dir(root):
    name = "".join(ch if ch.isalnum() else "-" for ch in root.name)[-40:] or "repo"
    return home() / "graphs" / f"{name}-{hashlib.sha1(str(root).encode('utf-8')).hexdigest()[:10]}"


def graph_file(root):
    return graph_dir(root) / "graphify-out" / "graph.json"


def record(root):
    """마지막으로 지도를 만든 기록: {"ok", "at", "ts", "head", "dirty", "files", "seconds", "root", "common", "error", "small"}"""
    try:
        return json.loads((graph_dir(root) / "build.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def code_files(root):
    return sum(1 for f in git(root, "ls-files", "-z").split("\0") if f.lower().endswith(SRC))


def dirty(root):
    """커밋하지 않은 코드 파일(고친 것과 새로 만든 것)."""
    return sorted({f for f in git(root, "ls-files", "-m", "-o", "--exclude-standard", "-z").split("\0") if f.lower().endswith(SRC)})


def engine_env(root):
    """엔진에 넘기는 환경. 키, 토큰, 클라우드 계정 변수는 넘기지 않는다(엔진의 다른 기능이 모델을 부를 수단을 없앤다)."""
    env = {k: os.environ[k] for k in KEEP_ENV if k in os.environ}
    env["PATH"] = str(engine().parent) + os.pathsep + env.get("PATH", os.defpath)  # 가상환경에 넣어 둔 rg 를 찾게 한다
    env.update(GRAPHIFY_OUT=str(graph_dir(root) / "graphify-out"), GRAPHIFY_NO_AUTO_REFRESH="1", GRAPHIFY_NO_TIPS="1",
               GRAPHIFY_QUERY_LOG_DISABLE="1", PYTHONHASHSEED="0")
    return env


def records():
    """만들어 둔 지도들의 (폴더, 기록)."""
    out = []
    for f in sorted((home() / "graphs").glob("*/build.json")) if (home() / "graphs").is_dir() else []:
        try:
            out.append((f.parent, json.loads(f.read_text(encoding="utf-8"))))
        except (OSError, ValueError):
            pass
    return out


def common_dir(root):
    """이 저장소의 git 폴더. 작업트리들은 이 폴더를 함께 쓴다."""
    g = git(root, "rev-parse", "--git-common-dir", timeout=5).strip()
    return str((root / g).resolve()) if g else ""


def seed(d, common):
    """처음 만드는 지도에 같은 저장소의 다른 지도(다른 작업트리)가 뽑아 둔 캐시를 물려준다. 캐시의 열쇠는 파일 내용이라
    자리가 달라도 맞는다. 12만 줄 저장소의 작업트리에서 CPU 22.6초가 4.6초로 줄었다(측정, tests/codemap_check.sh 6단계)."""
    best = None
    for box, rec in records():
        ast = box / "graphify-out" / "cache" / "ast"
        if common and box != d and rec.get("ok") and rec.get("common") == common and ast.is_dir() \
                and (best is None or float(rec.get("ts") or 0) > best[0]):
            best = (float(rec.get("ts") or 0), ast)
    if best:
        try:
            shutil.copytree(best[1], d / "graphify-out" / "cache" / "ast")
        except (OSError, shutil.Error):
            shutil.rmtree(d / "graphify-out", ignore_errors=True)  # 반쯤 베낀 캐시로 시작하지 않는다


def prune():
    """저장소가 없어진 지도를 지운다. 작업트리를 만들고 지우기를 되풀이하면 지도만 남아 쌓인다(12만 줄에 18MB).
    지운 저장소의 이름들을 돌려준다. 빼 둔 디스크의 저장소도 지워지지만, 다시 열면 몇 초 만에 새로 만든다."""
    gone = []
    for box, rec in records():
        if rec.get("root") and not Path(rec["root"]).is_dir():
            shutil.rmtree(box, ignore_errors=True)
            gone.append(Path(rec["root"]).name)
    return gone


def _gentle():
    with_nice = getattr(os, "nice", None)
    if with_nice:
        with_nice(10)  # 처음 만들 때는 코어를 다 쓴다. 사용자가 하는 일보다 뒤로 미룬다


def refresh(root, c=None, quiet=True):
    """지도를 만들거나 고친다. 처음에는 전부, 그 뒤에는 바뀐 파일만 다시 뽑는다. 한 저장소에 하나만 돈다.
    돌려주는 값: built(만들었다) | small(코드 파일이 적어 만들지 않는다) | busy(다른 프로세스가 만드는 중) | wait(실패한 지 하루가 안 됐다) | failed"""
    c = c or changeling.cfg()
    d, old = graph_dir(root), record(root)
    if old.get("error") and (changeling.days_since(str(old.get("at", ""))[:10]) or 0) < 1 and not os.environ.get("CHANGELING_CODEMAP_RETRY"):
        return "wait"
    d.mkdir(parents=True, exist_ok=True)
    n = code_files(root)
    base = {"root": str(root), "common": common_dir(root), "at": changeling.now(), "files": n}
    if n < int(c.get("codemap_min_files", 20)):
        changeling.write_atomic(d / "build.json", json.dumps(dict(base, ok=False, small=True), ensure_ascii=False))
        return "small"
    lock = open(d / "build.lock", "w")
    if fcntl:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return "busy"
    t0, head, was, err = time.time(), git(root, "rev-parse", "HEAD", timeout=5).strip(), dirty(root), ""
    if not (d / "graphify-out").exists():
        seed(d, base["common"])
    try:
        r = subprocess.run([str(engine()), "update", str(root), "--no-cluster"], env=engine_env(root), cwd=d,
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace",
                           timeout=int(c.get("codemap_minutes", 30)) * 60, preexec_fn=_gentle if os.name == "posix" else None)
        if r.returncode or not graph_file(root).exists():
            err = changeling._flat(" ".join((r.stderr or r.stdout).strip().splitlines()[-2:]) or f"exit {r.returncode}", 240)
    except subprocess.TimeoutExpired:
        err = f"{c.get('codemap_minutes', 30)}분 안에 끝나지 않았다"
    except OSError as e:
        err = changeling._flat(str(e), 240)
    rec = dict(base, ok=not err, ts=t0, head=head, dirty=was[:500], seconds=round(time.time() - t0, 1),
               **({"error": err} if err else {}))
    changeling.write_atomic(d / "build.json", json.dumps(rec, ensure_ascii=False))
    if not quiet:
        print(f"코드 지도: {root} · " + (f"실패: {err}" if err else f"코드 파일 {n}개 · {rec['seconds']}초"))
    return "failed" if err else "built"


def changed_since(root, rec, limit=5):
    """지도를 만든 뒤 바뀐 코드 파일: 커밋으로 바뀐 것, 그 뒤에 고친 것, 그때 고쳐져 있었는데 지금은 되돌려진 것(checkout, stash)."""
    names = []
    head = git(root, "rev-parse", "HEAD", timeout=5).strip()
    if rec.get("head") and head and head != rec["head"]:
        names += git(root, "diff", "--name-only", "-z", rec["head"], head).split("\0")
    ts, now = float(rec.get("ts") or 0), dirty(root)
    for f in now:
        try:
            if (root / f).stat().st_mtime > ts:
                names.append(f)
        except OSError:
            pass
    names += [f for f in rec.get("dirty") or [] if f not in now]
    out = []
    for f in names:
        if f and f.lower().endswith(SRC) and f not in out:
            out.append(f)
    return out[:limit]


def spawn_refresh(root):
    changeling.spawn(["code", "refresh", str(root)])


def guide(cwd, c=None):
    """세션에 싣는 안내문. 이 폴더가 코드 저장소이고 지도가 만들어져 있을 때만 낸다."""
    if not ready(c):
        return ""
    root = repo_root(cwd)
    if not root or not graph_file(root).exists() or not record(root).get("ok"):
        return ""
    return GUIDE.format(name=root.name)


def lookup(argv, cwd):
    root = repo_root(cwd)
    if not root:
        print("changeling code: 이 폴더는 코드 지도를 만드는 저장소가 아니다. grep 으로 찾는다.", file=sys.stderr)
        return 2
    if not ready():
        print("changeling code: 코드 지도가 설치돼 있지 않거나 꺼져 있다. grep 으로 찾는다.", file=sys.stderr)
        return 2
    bad = [a for a in argv[1:] if a.startswith("--") and a.split("=", 1)[0] not in OPTIONS]
    if argv[0] not in LOOKUPS or bad:
        print(f"changeling code: 쓸 수 있는 조회는 {', '.join(LOOKUPS)} 이고 옵션은 {', '.join(OPTIONS)} 이다.", file=sys.stderr)
        return 2
    rec = record(root)
    if not graph_file(root).exists() or not rec.get("ok"):
        spawn_refresh(root)
        print("changeling code: 이 저장소의 지도가 아직 없다" + ("(코드 파일이 적어 만들지 않는다)" if rec.get("small") else "(뒤에서 만들고 있다)")
              + ". 지금은 grep 으로 찾는다.", file=sys.stderr)
        return 2
    env, cmd = engine_env(root), [str(engine())]
    py = engine().parent / ("python.exe" if os.name == "nt" else "python")
    # CHANGELING_CODEMAP_RG=off 는 시험용이다(rg 가 있는 컴퓨터에서 rg 없는 길을 돌려 본다)
    if argv[0] == "callers" and py.exists() and (os.environ.get("CHANGELING_CODEMAP_RG") == "off" or not shutil.which("rg", path=env["PATH"])):
        cmd = [str(py), "-P", "-c", GIT_GREP]  # -P: 조회하는 저장소(현재 폴더)의 파일을 모듈로 읽지 않는다
    try:
        r = subprocess.run([*cmd, *argv, "--graph", str(graph_file(root))], env=env, cwd=root,
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        print(f"changeling code: 조회하지 못했다({type(e).__name__}). grep 으로 찾는다.", file=sys.stderr)
        return 2
    sys.stdout.write(r.stdout.replace("`graphify ", "`changeling code "))  # 엔진이 권하는 명령도 이 길로 부르게 한다
    sys.stderr.write(r.stderr.replace("`graphify ", "`changeling code "))
    changed = changed_since(root, rec)
    if changed:  # 지금 답은 고치기 전 지도에서 나왔다. 알리고, 다음 조회를 위해 뒤에서 다시 뽑는다
        print("참고: 지도를 만든 뒤 바뀐 파일이 있다(" + ", ".join(changed) + "). 이 파일들의 줄 번호와 호출 관계는 다를 수 있다. "
              "뒤에서 다시 뽑고 있으니 몇 초 뒤 다시 조회하면 맞다.")
        spawn_refresh(root)
    return r.returncode


def status_line():
    if not enabled():
        return "코드 지도: 꺼짐"
    if not installed():
        why = install_record().get("error")
        return ("코드 지도: 설치 안 됨" + (f" ({why})" if why else "") + " → 코드 찾기는 grep 으로 동작 중. 설치: python3 "
                + str(Path(__file__).resolve().parent / "codemap_setup.py") + " install")
    graphs = [rec for _, rec in records()]
    made = [g for g in graphs if g.get("ok")]
    failed = [g for g in graphs if g.get("error")]
    return (f"코드 지도: {install_record().get('engine') or '엔진'} · 지도 {len(made)}개"
            + (f" · 만들지 못한 저장소 {len(failed)}개({Path(str(failed[0].get('root'))).name}: {failed[0].get('error')})" if failed else ""))


def main(argv=None):
    """changeling code <조회 …> | refresh [저장소] | status"""
    argv = list(argv if argv is not None else sys.argv[1:])
    action = (argv or ["status"])[0]
    if action == "status":
        print(status_line())
        root = repo_root(os.getcwd())
        rec = record(root) if root else {}
        if rec:
            print(f"이 저장소: {root} · " + ("코드 파일이 적어 만들지 않음" if rec.get("small") else f"실패: {rec.get('error')}" if rec.get("error")
                                          else f"만든 때 {rec.get('at')} · 코드 파일 {rec.get('files')}개 · {rec.get('seconds')}초") + f" · 자리 {graph_dir(root)}")
        return 0
    if action == "refresh":
        root = repo_root(argv[1] if len(argv) > 1 else os.getcwd())
        if not root or not ready():
            return 0
        return 0 if refresh(root, quiet="--quiet" in argv) != "failed" else 1
    return lookup(argv, os.getcwd())


if __name__ == "__main__":
    sys.exit(main())
