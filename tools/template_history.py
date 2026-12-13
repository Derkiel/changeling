"""두뇌 템플릿의 지난 판 지문을 git 기록에서 모아 plugin/templates/brain.known.json 에 쓴다.

`changeling upgrade`는 두뇌의 파일이 이 목록의 어느 지난 판과 바이트까지 같을 때만(손대지 않은 템플릿일 때만) 새 판으로 바꾼다.
템플릿을 고친 커밋 뒤에 돌린다: python3 tools/template_history.py
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TPL = "plugin/templates/brain/"
OUT = ROOT / "plugin" / "templates" / "brain.known.json"


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, check=True).stdout


def main():
    commits = git("log", "--format=%H", "--", TPL).decode().split()
    known = {}
    for c in commits:
        for line in git("ls-tree", "-r", c, "--", TPL).decode("utf-8").splitlines():
            meta, path = line.split("\t", 1)
            if meta.split()[1] != "blob":
                continue
            rel = path[len(TPL):]
            known.setdefault(rel, set()).add(hashlib.sha256(git("cat-file", "blob", meta.split()[2])).hexdigest())
    cur = {}
    for f in sorted((ROOT / TPL).rglob("*")):
        if f.is_file():
            cur[f.relative_to(ROOT / TPL).as_posix()] = hashlib.sha256(f.read_bytes()).hexdigest()
    out = {rel: sorted(s - {cur.get(rel)}) for rel, s in sorted(known.items()) if s - {cur.get(rel)}}
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"지난 판 지문 {sum(map(len, out.values()))}개, 파일 {len(out)}개 → {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    sys.exit(main())
