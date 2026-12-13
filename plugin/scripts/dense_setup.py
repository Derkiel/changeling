#!/usr/bin/env python3
"""의미 검색을 설치하고, 모델을 바꾸고, 지운다.

  python3 dense_setup.py install                 가상환경을 만들고 라이브러리와 모델을 받는다 (받는 양 약 0.5GB, 디스크 약 1.2GB, 1~몇 분. Linux 는 GPU용 라이브러리까지 약 3.2GB)
  python3 dense_setup.py use <모델>              모델을 바꾼다: 받고, 평가 세트로 지금 모델과 견주고, 더 낫거나 같으면 바꾼다
                                                 (끝나면 지금 쓰는 모델만 남기고 받아 둔 모델 파일을 지운다)
      --kind colbert|single                        colbert: 토큰마다 벡터(PyLate 모델) · single: 문서마다 벡터 하나(sentence-transformers 모델)
      --query-prefix "query: " --doc-prefix "passage: "   앞에 붙이는 말이 필요한 모델(e5 계열 등)
      --dry-run                                    견주기만 하고 바꾸지 않는다
      --force                                      평가 점수가 낮아도 바꾼다
  python3 dense_setup.py off | on                끄고 켠다 (지우지 않는다. 꺼도 글자 검색은 그대로 된다)
  python3 dense_setup.py remove                  가상환경, 모델, 색인을 지운다
  python3 dense_setup.py status

모델은 이 컴퓨터에서 돈다. 질문과 문서는 밖으로 나가지 않는다. 망을 쓰는 것은 설치와 모델 교체 때의 내려받기뿐이고,
돌 때는 망을 끄고(HF_HUB_OFFLINE) 받아 둔 파일만 쓴다. 무엇을 내려받아 실행할지 정하는 일이라 changeling 명령에 넣지
않고 따로 둔다(changeling 은 승인 없이 돌 수 있게 허용 규칙에 들어가므로).
"""
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import changeling  # noqa: E402
import dense  # noqa: E402

LOCK = Path(__file__).resolve().parent.parent / "dense" / "requirements.txt"
PYTHON = "3.12"   # 잠금 파일을 이 버전으로 풀었다
UV_PIN = "uv==0.12.10"
# 가중치는 safetensors 만 받는다. pickle 형식(.bin, .pt)은 읽는 것만으로 코드가 실행될 수 있다
SKIP = ["*.bin", "*.pt", "*.pth", "*.pkl", "*.pickle", "*.ckpt", "*.h5", "*.msgpack", "*.ot", "*.onnx", "onnx/*", "openvino/*"]
SERVER = Path(__file__).resolve().parent / "dense_server.py"


class Failed(Exception):
    pass


def say(quiet, msg):
    if not quiet:
        print(msg, flush=True)


def run(cmd, env=None, quiet=False, capture=False):
    """명령을 돌린다. 진행 상황(stderr)은 조용한 모드가 아니면 그대로 보여 주고, 실패하면 마지막 두 줄을 오류에 담는다."""
    pr = subprocess.Popen([str(c) for c in cmd], env=env, text=True, stdin=subprocess.DEVNULL, errors="replace",
                          stdout=subprocess.PIPE if (capture or quiet) else None, stderr=subprocess.PIPE)
    if capture or quiet:
        out, err = pr.communicate()
        if not quiet and err:
            sys.stderr.write(err)
        last = err.strip().splitlines()[-2:]
    else:
        out, last = "", []
        for ln in pr.stderr:
            sys.stderr.write(ln)
            if ln.strip():
                last = (last + [ln.strip()])[-2:]
        pr.wait()
    if pr.returncode:
        raise Failed(f"{Path(str(cmd[0])).name} {cmd[1] if len(cmd) > 1 else ''} 실패 (exit {pr.returncode})"
                     + (": " + " ".join(last) if last else ""))
    return out or ""


def runtime_env(offline=True):
    env = dict(os.environ, HF_HOME=str(dense.home() / "hf"), HF_HUB_DISABLE_TELEMETRY="1", DO_NOT_TRACK="1",
               TOKENIZERS_PARALLELISM="false")
    if offline:
        env.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    env.pop("PYTHONDONTWRITEBYTECODE", None)
    return env


def find_uv():
    for cand in (shutil.which("uv"), Path.home() / ".local" / "bin" / "uv", Path.home() / ".cargo" / "bin" / "uv"):
        if cand and Path(cand).exists():
            return str(cand)
    return None


def make_venv(d, quiet):
    """(가상환경 파이썬, 설치 명령 앞부분). uv 가 있으면 uv 로, 없으면 맞는 파이썬으로, 그것도 없으면 uv 를 받아서 만든다."""
    venv = d / "venv"
    py = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    uv = find_uv()
    if not uv:
        for name in ("python3.12", "python3.13"):
            exe = shutil.which(name)
            if exe:
                say(quiet, f"가상환경을 만든다 ({name})")
                run([exe, "-m", "venv", "--clear", venv], quiet=quiet)
                return py, [py, "-m", "pip", "install", "--disable-pip-version-check"]
        # 맞는 파이썬이 없다: 지금 파이썬으로 작은 가상환경을 만들어 uv 를 받고, uv 가 파이썬 3.12 를 받아 온다
        say(quiet, "uv 를 받는다 (파이썬 3.12 가 없어서)")
        boot = d / "boot"
        run([sys.executable, "-m", "venv", "--clear", boot], quiet=quiet)
        bpy = boot / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        run([bpy, "-m", "pip", "install", "--disable-pip-version-check", UV_PIN], quiet=quiet)
        uv = str(boot / ("Scripts/uv.exe" if os.name == "nt" else "bin/uv"))
    say(quiet, f"가상환경을 만든다 (uv, 파이썬 {PYTHON})")
    run([uv, "venv", "--python", PYTHON, "--clear", venv], quiet=quiet)
    return py, [uv, "pip", "install", "--python", py]


def fetch(py, model, quiet):
    """모델을 받아 둔다. 받은 판(revision)을 돌려준다."""
    code = ("import sys; from huggingface_hub import snapshot_download; "
            "print(snapshot_download(sys.argv[1], ignore_patterns=sys.argv[2:]))")
    say(quiet, f"모델을 받는다: {model}")
    out = run([py, "-I", "-c", code, model, *SKIP], env=runtime_env(offline=False), quiet=quiet, capture=True)
    return Path(out.strip().splitlines()[-1]).name if out.strip() else ""


PRUNE = ("import sys; from huggingface_hub import scan_cache_dir; info = scan_cache_dir(); "
         "revs = [r.commit_hash for repo in info.repos if repo.repo_id not in sys.argv[1:] for r in repo.revisions]; "
         "plan = info.delete_revisions(*revs); plan.execute(); print(plan.expected_freed_size_str if revs else '')")


def prune(py):
    """지금 쓰는 모델만 남기고 받아 둔 모델 파일을 지운다(모델 하나가 2GB를 넘기도 한다). 지운 크기를 돌려준다.
    못 지워도 검색에는 지장이 없으므로 실패는 넘긴다."""
    try:
        out = run([py, "-I", "-c", PRUNE, str(changeling.cfg().get("dense_model"))], env=runtime_env(), quiet=True, capture=True)
        return out.strip().splitlines()[-1] if out.strip() else ""
    except (Failed, OSError):
        return ""


def check(py, c, quiet):
    out = run([py, "-I", SERVER, "check", "--model", c["dense_model"], "--kind", c.get("dense_kind") or "colbert"],
              env=dict(runtime_env(), CHANGELING_HOME=str(changeling.HOME)), quiet=quiet, capture=True)
    return json.loads(out.strip().splitlines()[-1])


def save_config(update):
    saved = json.loads(changeling.CONFIG.read_text(encoding="utf-8")) if changeling.CONFIG.exists() else {}
    saved.update(update)
    for k in [k for k, v in saved.items() if v is None]:
        del saved[k]
    changeling.HOME.mkdir(parents=True, exist_ok=True)
    changeling.write_atomic(changeling.CONFIG, json.dumps(saved, ensure_ascii=False, indent=1))


def record(rec):
    dense.home().mkdir(parents=True, exist_ok=True)
    changeling.write_atomic(dense.home() / "install.json", json.dumps(rec, ensure_ascii=False, indent=1))


def install(argv, quiet=False):
    c = changeling.cfg()
    if "--model" in argv:
        c["dense_model"] = argv[argv.index("--model") + 1]
    if "--kind" in argv:
        c["dense_kind"] = argv[argv.index("--kind") + 1]
    d = dense.home()
    d.mkdir(parents=True, exist_ok=True)
    lock = open(d / "install.lock", "w")
    if dense.fcntl:
        try:
            dense.fcntl.flock(lock, dense.fcntl.LOCK_EX | dense.fcntl.LOCK_NB)
        except OSError:
            say(quiet, "이미 설치하고 있습니다.")
            return 0
    old = dense.install_record()
    try:
        dense.stop()
        py, pip = make_venv(d, quiet)
        say(quiet, "라이브러리를 받는다 (torch 등. 풀면 약 900MB)")
        run([*pip, "--require-hashes", "-r", LOCK], quiet=quiet)
        rev = fetch(py, c["dense_model"], quiet)
        got = check(py, c, quiet)
        shutil.rmtree(d / "boot", ignore_errors=True)
    except (Failed, OSError, ValueError) as e:
        record({"ok": False, "at": changeling.now(), "model": c["dense_model"], "error": changeling._flat(str(e), 240),
                "tries": int(old.get("tries", 0) or 0) + 1})
        say(quiet, f"의미 검색 설치 실패: {e}\n글자 검색은 그대로 됩니다. 뒤에서 하루에 한 번, 세 번까지 다시 시도합니다.")
        return 1
    record({"ok": True, "at": changeling.now(), "model": c["dense_model"], "kind": c.get("dense_kind") or "colbert",
            "revision": rev, "tries": 0, "check": got})
    save_config({"dense": True, "dense_model": c["dense_model"], "dense_kind": c.get("dense_kind") or "colbert"})
    dense.start()
    say(quiet, f"의미 검색을 설치했습니다: {c['dense_model']} (확인 {got.get('seconds')}초). 두뇌 색인은 뒤에서 만듭니다.")
    return 0


def evaluate(py, extra):
    out = run([py, "-I", SERVER, "eval", "--json", *extra], env=dict(runtime_env(), CHANGELING_HOME=str(changeling.HOME)),
              capture=True)
    return json.loads(out[out.index("{"):])


def total(res):
    """견줄 값: 의미 검색을 쓴 네 조건(본·검증 × 찾는 말 없음·있음)의 상위 3위 안 정답 수."""
    return sum(r["r3"] for name, r in res["sets"].items() if name.endswith("의미+글자"))


def table(res):
    return "\n".join(f"  {name}: 1위 {r['r1']}/{r['of']} · 3위 안 {r['r3']}/{r['of']} · 알린 정답 {r['told']}/{r['of']} (+{r['told_extra']})"
                     f" · 무관한 요청에 알림 {r['noise']}/{r['noise_of']}" for name, r in res["sets"].items() if name.endswith("의미+글자"))


def use(argv):
    if not argv or argv[0].startswith("-"):
        sys.exit("모델 이름을 적으세요. 예: python3 dense_setup.py use nlpai-lab/KURE-v1 --kind single")
    if not dense.installed():
        sys.exit("의미 검색이 설치돼 있지 않습니다. 먼저: python3 dense_setup.py install")
    c = changeling.cfg()
    new = {"dense_model": argv[0], "dense_kind": "colbert", "dense_query_prefix": None, "dense_doc_prefix": None}
    for flag, key in (("--kind", "dense_kind"), ("--query-prefix", "dense_query_prefix"), ("--doc-prefix", "dense_doc_prefix")):
        if flag in argv:
            new[key] = argv[argv.index(flag) + 1]
    py = dense.python()
    try:
        rev = fetch(py, new["dense_model"], False)
        flags = ["--model", new["dense_model"], "--kind", new["dense_kind"]]
        for flag, key in (("--query-prefix", "dense_query_prefix"), ("--doc-prefix", "dense_doc_prefix")):
            flags += [flag, new[key] or ""]  # 없으면 빈 값을 준다. 빼면 평가가 지금 모델의 앞말을 물려받아, 저장할 설정과 다른 것을 재게 된다
        print("평가 세트로 견준다 (모델마다 1분쯤)")
        cur, cand = evaluate(py, []), evaluate(py, flags)
    except (Failed, OSError, ValueError) as e:
        prune(py)
        sys.exit(f"바꾸지 않았습니다: {e}")
    for label, res in (("지금", cur), ("새", cand)):
        print(f"{label} 모델 {res['model']} ({res['kind']}): 올리는 데 {res['load_seconds']}초, 60쪽 색인 {res['index_seconds_plain']}초, "
              f"질의 {res['query_ms']} ms\n{table(res)}")
    a, b = total(cur), total(cand)
    if "--dry-run" in argv:
        print(f"상위 3위 안 정답 합계: 지금 {a}, 새 {b}. --dry-run 이라 바꾸지 않았습니다." + gone(prune(py)))
        return 0
    if b < a and "--force" not in argv:
        print(f"상위 3위 안 정답 합계가 지금 모델보다 낮습니다(지금 {a}, 새 {b}). 바꾸지 않았습니다. 그래도 바꾸려면 --force 를 붙입니다."
              + gone(prune(py)))
        return 3
    dense.stop()
    prev = dense.index_dir(c).name
    save_config(new)
    rec = dense.install_record()
    rec.update(model=new["dense_model"], kind=new["dense_kind"], revision=rev, previous=c.get("dense_model"), at=changeling.now())
    record(rec)
    keep = {prev, dense.index_dir(changeling.cfg()).name}
    for old in (dense.home() / "index").glob("*"):  # 지금 것과 바로 전 것만 둔다. 색인은 언제든 다시 만들 수 있다
        if old.is_dir() and old.name not in keep and old.name.endswith(prev[-9:]):
            shutil.rmtree(old, ignore_errors=True)
    freed = prune(py)  # 서버를 다시 띄우기 전에 지운다. 디스크에는 지금 모델 하나만 남는다
    dense.start()
    back = "".join(f" {flag} {shlex.quote(str(c[key]))}" for flag, key in  # 되돌리는 명령은 전 모델의 방식과 앞말까지 그대로 적는다
                   (("--kind", "dense_kind"), ("--query-prefix", "dense_query_prefix"), ("--doc-prefix", "dense_doc_prefix")) if c.get(key))
    print(f"모델을 바꿨습니다: {c.get('dense_model')} → {new['dense_model']} (합계 {a} → {b}). 두뇌 색인은 뒤에서 새로 만들고, "
          f"그동안은 글자 검색으로 답합니다.{gone(freed)} 되돌리기(다시 내려받는다): python3 {Path(__file__).resolve()} use {c.get('dense_model')}{back}")
    return 0


def gone(freed):
    return f" 쓰지 않는 모델 파일을 지웠습니다({freed})." if freed else ""


def remove():
    dense.stop()
    d = dense.home()
    if d.exists():
        shutil.rmtree(d)
    save_config({"dense": False})
    print(f"의미 검색을 지웠습니다: {d}. 글자 검색은 그대로 됩니다.")
    return 0


def main(argv=None):
    argv = list(argv if argv is not None else sys.argv[1:])
    action = (argv or ["status"])[0]
    if action == "install":
        return install(argv[1:], quiet="--quiet" in argv)
    if action == "use":
        return use(argv[1:])
    if action in ("on", "off"):
        if action == "off":
            dense.stop()
        save_config({"dense": action == "on"})
        print(dense.status_line())
        return 0
    if action == "remove":
        return remove()
    if action == "status":
        print(dense.status_line())
        rec = dense.install_record()
        if rec:
            print(f"설치 기록: {'성공' if rec.get('ok') else '실패'} {rec.get('at')} · 모델 {rec.get('model')}"
                  + (f" · 판 {str(rec.get('revision'))[:12]}" if rec.get("revision") else "")
                  + (f" · {rec.get('error')}" if rec.get("error") else ""))
        print(f"자리: {dense.home()}")
        return 0
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
