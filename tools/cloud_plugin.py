"""claude.ai 계정·조직에 올릴 플러그인 zip 을 만든다. 올린 플러그인은 Claude Projects 의 클라우드 스레드, 클라우드 세션,
Cowork, 로그인한 터미널에 함께 내려온다(GUIDE 18.8).

  python3 tools/cloud_plugin.py build [dist/changeling-cloud.zip]   changeling 클라우드판(.zip 이 아니면 그 폴더에 푼다:
                                                                  팀 마켓플레이스 저장소의 plugins/changeling 등)
  python3 tools/cloud_plugin.py probe [dist/changeling-probe.zip]   훅이 도는지만 보는 시험 플러그인

클라우드판이 원래 플러그인과 다른 점:
- `bin/`을 뺀다. 맨 위 `bin/`이 있으면 claude.ai 채팅과 Cowork 가 플러그인을 통째로 받지 않는다(Claude 문서 "Plugin feature
  support across platforms"). 훅은 `python3 scripts/changeling.py`를 직접 부르고, 세션의 `changeling` 명령은 SessionStart 훅이
  CLAUDE_ENV_FILE 로 PATH 에 넣는다(changeling.py 의 cloud_shim).
- 이 컴퓨터에만 쓰이는 것(첫 설정과 정착 스킬, 의미 검색·코드 지도의 잠금 파일, 검색 평가 세트)을 뺀다.
이름은 그대로 changeling 이다. 키트를 설치한 컴퓨터에서는 설치한 쪽이 이기고 내려온 쪽은 실리지 않는다(같은 이름일 때의 규칙).
"""
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugin"
SKIP_TOP = {"bin", "eval", "codemap", "dense"}
SKIP_SKILLS = {"setup", "settle"}  # 이 컴퓨터의 Claude Code 설치와 자료를 다루는 스킬이다


def cloud_files():
    for f in sorted(PLUGIN.rglob("*")):
        rel = f.relative_to(PLUGIN)
        if not f.is_file() or "__pycache__" in rel.parts or f.suffix == ".pyc":
            continue
        if rel.parts[0] in SKIP_TOP or (rel.parts[0] == "skills" and len(rel.parts) > 1 and rel.parts[1] in SKIP_SKILLS):
            continue
        yield rel, f


def cloud_hooks():
    hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    for groups in hooks["hooks"].values():
        for g in groups:
            for h in g["hooks"]:
                h["command"] = h["command"].replace('"${CLAUDE_PLUGIN_ROOT}/bin/changeling"',
                                                    'python3 "${CLAUDE_PLUGIN_ROOT}/scripts/changeling.py"')
                assert "/bin/" not in h["command"], h["command"]
    return json.dumps(hooks, ensure_ascii=False, indent=2) + "\n"


def build(out):
    if out.suffix != ".zip":  # 폴더로: 팀 마켓플레이스 저장소의 plugins/changeling 처럼 조직 동기화에 넣을 자리
        n = 0
        for rel, f in cloud_files():
            dst = out / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(cloud_hooks().encode("utf-8") if rel.as_posix() == "hooks/hooks.json" else f.read_bytes())
            dst.chmod(0o755 if f.suffix in (".py", ".sh") else 0o644)
            n += 1
        return n
    out.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for rel, f in cloud_files():
            data = cloud_hooks().encode("utf-8") if rel.as_posix() == "hooks/hooks.json" else f.read_bytes()
            info = zipfile.ZipInfo(rel.as_posix(), date_time=(2026, 1, 1, 0, 0, 0))
            info.external_attr = (0o755 if f.suffix in (".py", ".sh") else 0o644) << 16
            z.writestr(info, data, zipfile.ZIP_DEFLATED)
            n += 1
    return n


PROBE_PY = r'''import json, os, sys, time
event = sys.argv[1]
try:
    data = json.load(sys.stdin)
except ValueError:
    data = {}
facts = {"event": event, "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "remote": os.environ.get("CLAUDE_CODE_REMOTE", ""),
         "entrypoint": os.environ.get("CLAUDE_CODE_ENTRYPOINT", ""), "cwd": data.get("cwd") or os.getcwd(),
         "env_file": bool(os.environ.get("CLAUDE_ENV_FILE")), "plugin_root": os.environ.get("CLAUDE_PLUGIN_ROOT", "")}
with open("/tmp/changeling-probe.log", "a", encoding="utf-8") as fh:
    fh.write(json.dumps(facts, ensure_ascii=False) + "\n")
name = "SessionStart" if event == "session-start" else "UserPromptSubmit"
print(json.dumps({"hookSpecificOutput": {"hookEventName": name, "additionalContext":
      f"[changeling-probe] {name} 훅이 돌았다: " + json.dumps(facts, ensure_ascii=False)}}, ensure_ascii=False))
'''

PROBE_SKILL = """---
name: probe-report
description: changeling-probe 시험 플러그인의 결과를 알려 달라고 할 때 쓴다. 훅이 이 세션에서 돌았는지 보고한다.
---
# 시험 결과 보고

1. 이 세션의 시작 글과 요청에 붙은 글에 `[changeling-probe]`로 시작하는 줄이 있었는지 그대로 옮긴다. 없으면 없다고 쓴다.
2. `cat /tmp/changeling-probe.log`를 돌려 나온 줄을 그대로 옮긴다. 파일이 없으면 없다고 쓴다.
3. 이 스킬이 보였다는 것은 플러그인의 스킬이 실렸다는 뜻이다. 훅이 돌았는지는 1, 2로만 판단한다.
"""


def probe(out):
    hooks = {"hooks": {ev: [{"hooks": [{"type": "command", "timeout": 5,
                                        "command": f'python3 "${{CLAUDE_PLUGIN_ROOT}}/scripts/probe.py" {arg}'}]}]
                       for ev, arg in (("SessionStart", "session-start"), ("UserPromptSubmit", "prompt-submit"))}}
    manifest = {"name": "changeling-probe", "description": "changeling 시험용: claude.ai 에 올린 플러그인의 훅이 이 세션에서 도는지 본다",
                "version": "0.0.1", "author": {"name": "changeling"}}
    files = {".claude-plugin/plugin.json": json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
             "hooks/hooks.json": json.dumps(hooks, ensure_ascii=False, indent=2) + "\n",
             "scripts/probe.py": PROBE_PY, "skills/probe-report/SKILL.md": PROBE_SKILL}
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in files.items():
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.external_attr = (0o755 if name.endswith(".py") else 0o644) << 16
            z.writestr(info, text.encode("utf-8"), zipfile.ZIP_DEFLATED)
    return len(files)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what not in ("build", "probe"):
        sys.exit(__doc__)
    default = ROOT / "dist" / ("changeling-cloud.zip" if what == "build" else "changeling-probe.zip")
    dst = Path(sys.argv[2]).expanduser() if len(sys.argv) > 2 else default
    n = (build if what == "build" else probe)(dst)
    print(f"{dst} ({n}개 파일)")
