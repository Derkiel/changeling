#!/usr/bin/env python3
"""두뇌를 승인 창 없이 쓰게 하는 허용 규칙을 Claude Code 사용자 설정에 넣고 뺀다.

  python3 permissions.py show     넣을 규칙을 보여 준다. 아무것도 바꾸지 않는다
  python3 permissions.py add      <Claude 설정 폴더>/settings.json 의 permissions.allow 에 넣는다
  python3 permissions.py remove   이 스크립트가 넣은 규칙만 뺀다

두뇌는 프로젝트 폴더 밖에 있다. 규칙이 없으면 세션에서 두뇌 파일을 읽고 고칠 때와 changeling 를 돌릴 때마다 승인 창이 뜬다
(뒤에서 따로 뜨는 정리는 사용자 설정을 싣지 않고 자기 권한을 들고 떠서 영향이 없다). 권한을 넓히는 일이라 changeling 명령에 넣지 않고 따로 둔다
(changeling 는 허용 규칙에 들어가므로, 여기에 넣으면 AI가 승인 없이 자기 권한을 넓힐 수 있게 된다).
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import changeling  # noqa: E402


def main(argv=None):
    action = (argv or sys.argv[1:] or ["show"])[0]
    if action not in ("show", "add", "remove"):
        sys.exit(__doc__)
    b = changeling.brain()
    want = changeling.permission_rules(b)
    sp = changeling.claude_dir() / "settings.json"
    if action == "show":
        print(f"{sp} 의 permissions.allow 에 넣을 규칙:")
        for r in want:
            print(f"  {r}")
        return
    try:
        settings = json.loads(sp.read_text(encoding="utf-8")) if sp.exists() else {}
    except ValueError as e:
        sys.exit(f"{sp} 을 읽을 수 없어 바꾸지 않았습니다 ({e}).\n직접 permissions.allow 에 넣으세요: "
                 + ", ".join(want))
    saved = json.loads(changeling.CONFIG.read_text(encoding="utf-8")) if changeling.CONFIG.exists() else {}
    mine = saved.get("permissions", [])
    allow = settings.setdefault("permissions", {}).setdefault("allow", [])
    if action == "add":
        changed = [r for r in want if r not in allow]
        allow += changed
        mine = sorted(set(mine) | set(changed))
    else:
        changed = [r for r in mine if r in allow]
        allow[:] = [r for r in allow if r not in mine]
        mine = []
        if not allow:
            del settings["permissions"]["allow"]
        if not settings["permissions"]:
            del settings["permissions"]
    if changed:
        backup = sp.with_name("settings.json.before-changeling")
        if sp.exists() and not backup.exists():
            shutil.copyfile(sp, backup)  # 처음 고치기 전의 사본 한 벌
        sp.parent.mkdir(parents=True, exist_ok=True)
        changeling.write_atomic(sp, json.dumps(settings, ensure_ascii=False, indent=2) + "\n")
    if changeling.CONFIG.exists() or mine:
        saved["permissions"] = mine
        changeling.HOME.mkdir(parents=True, exist_ok=True)
        changeling.write_atomic(changeling.CONFIG, json.dumps(saved, ensure_ascii=False, indent=1))
    verb = "넣었습니다" if action == "add" else "뺐습니다"
    print(f"권한 규칙 {len(changed)}개를 {verb}: {sp}" if changed else f"바꿀 것이 없습니다: {sp}")
    for r in changed:
        print(f"  {r}")


if __name__ == "__main__":
    main()
