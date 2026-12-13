#!/usr/bin/env python3
"""의미 검색 서버(dense_server.py)에 묻고, 필요하면 뒤에서 띄운다. 표준 라이브러리만 쓴다.

changeling 의 검색은 요청마다 새 프로세스로 돈다. 모델을 그때마다 올리면 요청마다 3~13초가 붙으므로, 모델은
서버 하나가 올려 두고 여기서는 소켓으로 묻기만 한다(질의 하나에 0.05~0.1초). 서버가 없으면 이번 요청은 글자 검색만으로
답하고 서버를 뒤에서 띄운다. 설치가 안 돼 있거나 꺼져 있으면 아무 일도 하지 않는다. 그래서 검색은 언제나 동작한다.

설치·모델 바꾸기·지우기는 dense_setup.py 가 한다(무엇을 내려받아 실행할지 정하는 일이라 changeling 명령에 넣지 않는다).
"""
import hashlib
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import changeling  # noqa: E402

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None


def home():
    return changeling.HOME / "dense"


def python():
    """서버를 돌릴 파이썬. CHANGELING_DENSE_PYTHON 은 시험용이다."""
    v = os.environ.get("CHANGELING_DENSE_PYTHON")
    if v:
        return Path(v)
    d = home() / "venv"
    return d / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def enabled(c=None):
    c = c or changeling.cfg()
    return bool(c.get("dense", True)) and os.environ.get("CHANGELING_DENSE") != "off"


def install_record():
    """dense_setup.py 가 남긴 설치 기록: {"ok": bool, "at": …, "model": …, "error": …, "tries": n}"""
    try:
        return json.loads((home() / "install.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def installed():
    return python().exists() and (bool(install_record().get("ok")) or bool(os.environ.get("CHANGELING_DENSE_PYTHON")))


def model_key(c):
    """색인 폴더 이름. 모델이나 넣는 방식이 바뀌면 다른 폴더를 쓴다(옛 색인과 섞이지 않게)."""
    raw = "|".join(str(c.get(k) or "") for k in ("dense_model", "dense_kind", "dense_doc_prefix"))
    name = "".join(ch if ch.isalnum() else "-" for ch in str(c.get("dense_model") or "model"))[-40:]
    return f"{name}-{hashlib.sha1(raw.encode('utf-8')).hexdigest()[:8]}"


def index_dir(c):
    # 두뇌마다 색인이 따로다. 두뇌 폴더 안에 두지 않는다: 두뇌는 git으로 관리하는 글이고 색인은 다시 만들 수 있는 것이다
    b = hashlib.sha1(str(changeling.brain().resolve()).encode("utf-8")).hexdigest()[:8]
    return home() / "index" / f"{model_key(c)}-{b}"


def write_private(path, text):
    changeling.write_atomic(path, text)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def read_line(conn, limit=262144):
    buf = b""
    while b"\n" not in buf and len(buf) < limit:
        part = conn.recv(65536)
        if not part:
            break
        buf += part
    return buf.split(b"\n", 1)[0].decode("utf-8", errors="replace")


# ---------- 서버 쪽에서 쓰는 것 ----------

def hold_lock():
    """서버가 사는 동안 쥐고 있는 잠금. 이미 다른 서버가 쥐고 있으면 None."""
    home().mkdir(parents=True, exist_ok=True)
    fh = open(home() / "server.lock", "w")
    if fcntl:
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            fh.close()
            return None
    return fh


def lock_is_free():
    if not fcntl:
        return not (home() / "server.json").exists()
    fh = hold_lock()
    if fh is None:
        return False
    fh.close()
    return True


def listen():
    """(소켓, 주소, 토큰). 유닉스 소켓을 쓰고, 없는 환경(Windows)에서는 이 컴퓨터 안에서만 닿는 TCP에 토큰을 건다."""
    if hasattr(socket, "AF_UNIX"):
        path = home() / "sock"
        if len(str(path).encode("utf-8")) > 100:  # 유닉스 소켓 경로는 길이 제한(macOS 104바이트)이 있다
            path = Path(tempfile.gettempdir()) / f"changeling-{hashlib.sha1(str(home()).encode('utf-8')).hexdigest()[:12]}.sock"
        try:
            path.unlink()
        except OSError:
            pass
        srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        old = os.umask(0o177)  # 소켓 파일은 나만 쓴다
        try:
            srv.bind(str(path))
        finally:
            os.umask(old)
        srv.listen(16)
        return srv, f"unix:{path}", ""
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    srv.listen(16)
    return srv, f"tcp:127.0.0.1:{srv.getsockname()[1]}", secrets.token_hex(16)


def forget_server(pid):
    try:
        info = json.loads((home() / "server.json").read_text(encoding="utf-8"))
        if info.get("pid") == pid:
            (home() / "server.json").unlink()
            if str(info.get("addr", "")).startswith("unix:"):
                Path(info["addr"][5:]).unlink()
    except (OSError, ValueError):
        pass


# ---------- 묻는 쪽 ----------

def call(req, timeout=1.5):
    """서버에 한 번 묻는다. 서버가 없거나 늦으면 None."""
    try:
        info = json.loads((home() / "server.json").read_text(encoding="utf-8"))
        addr = str(info.get("addr", ""))
        if addr.startswith("unix:"):
            s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            target = addr[5:]
        else:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            host, port = addr[4:].rsplit(":", 1)
            target = (host, int(port))
        with s:
            s.settimeout(0.3)
            s.connect(target)
            s.settimeout(timeout)
            s.sendall(json.dumps(dict(req, token=info.get("token", "")), ensure_ascii=False).encode("utf-8") + b"\n")
            res = json.loads(read_line(s) or "null")
        return res if isinstance(res, dict) and res.get("ok") else None
    except (OSError, ValueError):
        return None


def start():
    """서버를 뒤에서 띄운다. 이미 뜨는 중이거나 설치가 안 돼 있으면 아무것도 하지 않는다. 띄웠으면 True."""
    if not enabled() or not installed() or not lock_is_free():
        return False
    d = home()
    env = dict(os.environ, HF_HOME=str(d / "hf"), HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",  # 돌 때는 망을 쓰지 않는다
               HF_HUB_DISABLE_TELEMETRY="1", DO_NOT_TRACK="1", TOKENIZERS_PARALLELISM="false")
    env.pop("PYTHONDONTWRITEBYTECODE", None)  # 바이트코드 캐시가 있어야 3초 안에 뜬다(없으면 10초 안팎. 측정)
    try:
        logf = open(d / "server.log", "ab")
        if logf.tell() > 200_000:
            logf.truncate(0)
        subprocess.Popen([str(python()), "-I", str(Path(__file__).resolve().parent / "dense_server.py"), "serve"],
                         stdin=subprocess.DEVNULL, stdout=logf, stderr=logf, env=env,
                         start_new_session=(os.name == "posix"))
        return True
    except OSError:
        return False


def query(text, timeout=1.5):
    """({페이지 경로: 점수 0~1}, 알림 문턱) 을 돌려준다. 서버가 없거나 늦으면 (None, None) 을 돌려주고 뒤에서 띄운다:
    이번 요청은 글자 검색으로 답하고 다음 요청부터 의미 검색을 쓴다. 문턱은 서버가 아직 잡는 중이면 None 이다."""
    if not enabled():
        return None, None
    res = call({"op": "search", "q": text, "key": index_dir(changeling.cfg()).name}, timeout)
    if res is None:
        start()
        return None, None
    return {str(r): float(s) for r, s in res.get("hits", [])}, res.get("calib")


def status():
    c = changeling.cfg()
    out = {"enabled": enabled(c), "installed": installed(), "model": c.get("dense_model"), "kind": c.get("dense_kind"),
           "running": False, "install": install_record()}
    res = call({"op": "status"}, 1.0) if out["enabled"] else None
    if res:
        out.update(running=True, indexed=res.get("indexed"), pending=res.get("pending"), served=res.get("served"),
                   started=res.get("started"), serving_model=res.get("model"))
    return out


def status_line():
    s = status()
    if not s["enabled"]:
        return "의미 검색: 꺼짐 (글자 검색만 쓴다)"
    if not s["installed"]:
        why = (s.get("install") or {}).get("error")
        return ("의미 검색: 설치 안 됨" + (f" ({why})" if why else "") + " → 글자 검색으로 동작 중. 설치: python3 "
                + str(Path(__file__).resolve().parent / "dense_setup.py") + " install")
    if not s["running"]:
        return f"의미 검색: {s['model']} · 쉬는 중 (검색하면 뒤에서 뜬다)"
    return (f"의미 검색: {s['serving_model']} · 색인 {s['indexed']}쪽" + (f" · 색인 대기 {s['pending']}쪽" if s["pending"] else "")
            + f" · 답한 질의 {s['served']}건")


def stop():
    res = call({"op": "stop"}, 2.0)
    for _ in range(40):
        if not (home() / "server.json").exists():
            break
        time.sleep(0.1)
    return res is not None


def main(argv=None):
    """changeling dense <status|start|stop|reindex|eval>"""
    argv = argv if argv is not None else sys.argv[1:]
    action = (argv or ["status"])[0]
    if action == "status":
        print(status_line())
    elif action == "start":
        if call({"op": "status"}, 1.0):
            print("이미 떠 있습니다.")
        else:
            print("뒤에서 띄웠습니다. 모델을 올리는 데 3~13초가 걸립니다." if start() else status_line())
    elif action == "stop":
        print("끝냈습니다." if stop() else "떠 있는 서버가 없습니다.")
    elif action == "reindex":
        print("색인을 다시 맞추라고 알렸습니다." if call({"op": "reindex"}, 1.0) else "떠 있는 서버가 없습니다. 다음에 뜰 때 맞춥니다.")
    elif action == "eval":
        if not installed():
            sys.exit("changeling: 의미 검색이 설치돼 있지 않습니다.")
        env = dict(os.environ, HF_HOME=str(home() / "hf"), HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                   HF_HUB_DISABLE_TELEMETRY="1", DO_NOT_TRACK="1", TOKENIZERS_PARALLELISM="false")
        sys.exit(subprocess.run([str(python()), "-I", str(Path(__file__).resolve().parent / "dense_server.py"), "eval",
                                 *argv[1:]], env=env).returncode)
    else:
        sys.exit(main.__doc__)


if __name__ == "__main__":
    main()
