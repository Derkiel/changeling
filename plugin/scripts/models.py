#!/usr/bin/env python3
"""주 모델과 조언 모델(advisor) 설정을 보여 주고, 사용량을 아끼는 구성으로 바꾸거나 되돌린다.

  python3 models.py show      지금 설정과, 절약 구성으로 바꾸면 달라지는 것을 보여 준다. 아무것도 바꾸지 않는다
  python3 models.py saver     주 모델을 sonnet, 조언 모델을 opus 로 바꾼다 (바꾸기 전 값을 적어 둔다)
  python3 models.py restore   이 스크립트가 바꾼 값만 바꾸기 전으로 되돌린다

키트는 주 모델을 스스로 낮추지 않고 조언 모델도 스스로 켜지 않는다. 모듈 하나를 고치는 과제에서는 통과가 같았지만
여러 파일에 걸친 긴 작업에서도 같다는 근거가 없기 때문이다(GUIDE.md 14.2절).
사용자의 모델 설정을 바꾸는 일이라 changeling 명령에 넣지 않고 따로 둔다
(changeling 은 허용 규칙에 들어가므로, 여기에 넣으면 AI가 승인 없이 사용자의 모델을 바꿀 수 있게 된다).
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import changeling  # noqa: E402

SAVER = {"model": "sonnet", "advisorModel": "opus"}
FACTS = """알아 둘 것 (Claude Code 공식 문서 advisor, costs, sub-agents 기준):
- 조언 모델은 부를 때마다 대화 전체를 캐시 없이 다시 읽는다. 부르는 횟수를 정하는 설정은 없다.
- Anthropic이 공개한 비교는 Sonnet 단독과의 비교다. Opus나 Fable 단독과 품질이 같다는 수치는 없다.
  그래서 이 구성은 사용자가 고를 때만 적용한다. 써 보고 결과가 못하면 restore 로 되돌린다.
- 이 키트를 만들며 잰 값(2026-12-13, 모듈 하나를 고치는 과제 여덟 가지, 세션 106개. GUIDE.md 14.2절):
  주 모델 sonnet 은 조언을 한 번도 부르지 않았다(30회 가운데 0회. 켜 두기만 해도 비용은 1.06배).
  sonnet 의 통과는 opus 와 같았고(30회 가운데 29회씩) 비용은 0.37배였다. 과제가 작아 조건을 가르지 못했고,
  여러 파일에 걸친 긴 작업에서도 같은지는 재지 않았다.
  주 모델 opus 에 조언을 켜면 어려운 과제에서 불렀고(16회 가운데 10회) 비용 1.73배, 시간 2.0배였다.
  통과는 가를 수 없었다(두 쪽 다 한 번씩 떨어졌다).
- 조언 모델을 fable 로 두면 요금제에 따라 사용 크레딧으로 따로 과금된다. 이 스크립트는 opus 만 쓴다.
- effortLevel 이 높으면 생각에 쓰는 토큰(출력 요금)이 늘어난다. 이 스크립트는 effortLevel 을 바꾸지 않는다.
- 설정은 새로 여는 세션부터 적용된다. 한 세션만 시험하려면: claude --model sonnet --advisor opus"""


def load(sp):
    try:
        return json.loads(sp.read_text(encoding="utf-8")) if sp.exists() else {}
    except ValueError as e:
        sys.exit(f"{sp} 을 읽을 수 없어 바꾸지 않았습니다 ({e}).")


def main(argv=None):
    action = (argv or sys.argv[1:] or ["show"])[0]
    if action not in ("show", "saver", "restore"):
        sys.exit(__doc__)
    sp = changeling.claude_dir() / "settings.json"
    settings = load(sp)
    saved = json.loads(changeling.CONFIG.read_text(encoding="utf-8")) if changeling.CONFIG.exists() else {}
    before = saved.get("models_before")
    if action == "show":
        print(f"설정 파일: {sp}")
        for k in ("model", "advisorModel", "effortLevel"):
            print(f"  {k}: {settings.get(k, '(없음: Claude Code 기본값)')}")
        sub = (settings.get("env") or {}).get("CLAUDE_CODE_SUBAGENT_MODEL")
        print(f"  서브에이전트 모델 고정(CLAUDE_CODE_SUBAGENT_MODEL): {sub or '(없음: 에이전트마다 정한 모델을 쓴다)'}")
        diff = [f"{k}: {settings.get(k, '(없음)')} → {v}" for k, v in SAVER.items() if settings.get(k) != v]
        print("절약 구성(saver)으로 바꾸면: " + ("; ".join(diff) if diff else "이미 절약 구성이다"))
        if before is not None:
            print("이 스크립트가 바꾸기 전 값: " + "; ".join(f"{k}: {before.get(k) or '(없음)'}" for k in SAVER))
        print(FACTS)
        return
    if action == "saver":
        changed = {k: v for k, v in SAVER.items() if settings.get(k) != v}
        if not changed:
            print(f"바꿀 것이 없습니다: {sp}")
            return
        if before is None:  # 처음 바꿀 때의 값만 기억한다. 두 번 돌려도 원래 값을 잃지 않는다
            saved["models_before"] = dict({k: settings.get(k) for k in SAVER}, created=not sp.exists())
        backup = sp.with_name("settings.json.before-changeling")
        if sp.exists() and not backup.exists():
            shutil.copyfile(sp, backup)
        settings.update(SAVER)
    else:
        if before is None:
            print(f"되돌릴 것이 없습니다(이 스크립트가 바꾼 적이 없습니다): {sp}")
            return
        changed = {}
        for k, v in SAVER.items():
            if settings.get(k) != v:  # 그 뒤에 사용자가 직접 바꾼 값은 건드리지 않는다
                print(f"  {k}: 지금 값 {settings.get(k, '(없음)')} 은 이 스크립트가 넣은 값이 아니라 그대로 둡니다")
                continue
            changed[k] = before.get(k)
            if before.get(k) is None:
                settings.pop(k, None)
            else:
                settings[k] = before[k]
        saved.pop("models_before", None)
    if before is not None and before.get("created") and action == "restore" and not settings:
        sp.unlink(missing_ok=True)
    else:
        sp.parent.mkdir(parents=True, exist_ok=True)
        changeling.write_atomic(sp, json.dumps(settings, ensure_ascii=False, indent=2) + "\n")
    changeling.HOME.mkdir(parents=True, exist_ok=True)
    changeling.write_atomic(changeling.CONFIG, json.dumps(saved, ensure_ascii=False, indent=1))
    print(("절약 구성으로 바꿨습니다" if action == "saver" else "되돌렸습니다") + f": {sp}")
    for k, v in changed.items():
        print(f"  {k}: {v if v is not None else '(없음)'}")
    if action == "saver":
        print("새로 여는 세션부터 적용됩니다. 되돌리기: python3 " + str(Path(__file__).resolve()) + " restore")


if __name__ == "__main__":
    main()
