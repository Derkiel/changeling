#!/usr/bin/env python3
"""코드 지도의 엔진(graphify)을 설치하고 지운다.

  python3 codemap_setup.py install    가상환경을 만들고 엔진을 받는다 (받는 양 약 25MB, Linux 는 약 30MB. 디스크 약 125MB)
  python3 codemap_setup.py off | on   끄고 켠다 (지우지 않는다. 꺼도 코드 찾기는 grep 으로 그대로 된다)
  python3 codemap_setup.py remove     가상환경과 만들어 둔 지도를 지운다
  python3 codemap_setup.py status

엔진은 PyPI 의 graphifyy 를 잠금 파일(plugin/codemap/requirements.txt, 딸린 꾸러미 30개까지 판과 해시를 고정)로 받는다.
코드는 이 컴퓨터에서 tree-sitter 로 읽고 밖으로 나가지 않는다. 망을 쓰는 것은 이 설치뿐이다. 엔진의 설치 명령(graphify install, graphify claude install)은 부르지 않는다: 그 명령은 ~/.claude/CLAUDE.md 와
저장소의 CLAUDE.md, .claude/settings.json 을 고친다. 무엇을 내려받아 실행할지 정하는 일이라 changeling 명령에 넣지 않고 따로 둔다.
"""
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import changeling  # noqa: E402
import codemap  # noqa: E402
from dense_setup import Failed, find_uv, run, save_config, say  # noqa: E402

# 잠금 파일은 requirements.in(엔진의 판)에서 만든다. 판을 올릴 때는 .in 을 고치고 아래 명령으로 다시 만든 뒤 tests/codemap_check.sh 를 돌린다:
#   uv pip compile plugin/codemap/requirements.in --generate-hashes --universal --python-version 3.12 --no-header -o plugin/codemap/requirements.txt
LOCK = Path(__file__).resolve().parent.parent / "codemap" / "requirements.txt"
ENGINE = (LOCK.parent / "requirements.in").read_text(encoding="utf-8").split()[0]   # graphifyy==0.9.129 (2026-12-13 에 이 판으로 재고 시험했다)
# 호출처 조회가 글자 검색으로 맞춰 보는 데 rg 를 쓴다. 이 컴퓨터에 rg 가 없을 때만, 맞는 실행 파일이 있는 플랫폼(macOS arm64,
# glibc 2.39 이상의 Linux x86_64)에서만 받는다. 그 밖의 플랫폼에서는 codemap.py 가 같은 검색을 git grep 으로 한다
RG_LOCK = LOCK.parent / "rg.txt"
PYTHON = "3.12"   # 잠금 파일을 이 버전으로 풀었다. 엔진은 파이썬 3.11.5 이상 3.15 미만에서 돈다
UV_PIN = "uv==0.12.10"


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
        say(quiet, "uv 를 받는다 (파이썬 3.12 가 없어서)")
        boot = d / "boot"
        run([sys.executable, "-m", "venv", "--clear", boot], quiet=quiet)
        bpy = boot / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        run([bpy, "-m", "pip", "install", "--disable-pip-version-check", UV_PIN], quiet=quiet)
        uv = str(boot / ("Scripts/uv.exe" if os.name == "nt" else "bin/uv"))
    say(quiet, f"가상환경을 만든다 (uv, 파이썬 {PYTHON})")
    run([uv, "venv", "--python", PYTHON, "--clear", venv], quiet=quiet)
    return py, [uv, "pip", "install", "--python", py]


def record(rec):
    codemap.home().mkdir(parents=True, exist_ok=True)
    changeling.write_atomic(codemap.home() / "install.json", json.dumps(rec, ensure_ascii=False, indent=1))


def install(quiet=False):
    d = codemap.home()
    d.mkdir(parents=True, exist_ok=True)
    lock = open(d / "install.lock", "w")
    if codemap.fcntl:
        try:
            codemap.fcntl.flock(lock, codemap.fcntl.LOCK_EX | codemap.fcntl.LOCK_NB)
        except OSError:
            say(quiet, "이미 설치하고 있습니다.")
            return 0
    old = codemap.install_record()
    try:
        py, pip = make_venv(d, quiet)
        say(quiet, f"엔진을 받는다 ({ENGINE})")
        run([*pip, "--require-hashes", "-r", LOCK], quiet=quiet)
        rg = bool(shutil.which("rg"))
        if not rg:
            try:  # 이 플랫폼에 맞는 실행 파일이 없으면 넘어간다. 그때는 호출처를 git grep 으로 맞춰 본다(codemap.GIT_GREP)
                run([*pip, "--only-binary", ":all:", "--require-hashes", "-r", RG_LOCK], quiet=True)
                rg = True
            except (Failed, OSError):
                pass
        ver = run([codemap.engine(), "--version"], env=codemap.engine_env(d), quiet=True, capture=True).strip()
        shutil.rmtree(d / "boot", ignore_errors=True)
    except (Failed, OSError, ValueError) as e:
        record({"ok": False, "at": changeling.now(), "engine": ENGINE, "error": changeling._flat(str(e), 240),
                "tries": int(old.get("tries", 0) or 0) + 1})
        say(quiet, f"코드 지도 설치 실패: {e}\n코드 찾기는 grep 으로 그대로 됩니다. 뒤에서 하루에 한 번, 세 번까지 다시 시도합니다.")
        return 1
    record({"ok": True, "at": changeling.now(), "engine": ENGINE, "version": ver, "rg": rg, "tries": 0})
    save_config({"codemap": True})
    say(quiet, f"코드 지도를 설치했습니다: {ENGINE}. 코드 저장소에서 세션을 열면 그 저장소의 지도를 뒤에서 만듭니다.")
    return 0


def remove():
    d = codemap.home()
    if d.exists():
        shutil.rmtree(d)
    save_config({"codemap": False})
    print(f"코드 지도를 지웠습니다: {d}. 코드 찾기는 grep 으로 그대로 됩니다.")
    return 0


def main(argv=None):
    argv = list(argv if argv is not None else sys.argv[1:])
    action = (argv or ["status"])[0]
    if action == "install":
        return install(quiet="--quiet" in argv)
    if action in ("on", "off"):
        save_config({"codemap": action == "on"})
        print(codemap.status_line())
        return 0
    if action == "remove":
        return remove()
    if action == "status":
        print(codemap.status_line())
        rec = codemap.install_record()
        if rec:
            print(f"설치 기록: {'성공' if rec.get('ok') else '실패'} {rec.get('at')} · {rec.get('engine')}"
                  + (f" · rg {'있음' if rec.get('rg') else '없음(호출처는 git grep 으로 맞춰 본다)'}" if rec.get("ok") else "")
                  + (f" · {rec.get('error')}" if rec.get("error") else ""))
        print(f"자리: {codemap.home()}")
        return 0
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
