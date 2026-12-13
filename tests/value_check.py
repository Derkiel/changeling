#!/usr/bin/env python3
"""키트가 실제로 일을 낫게 하는지 잰다. 같은 일을 네 조건에서 실제 Claude Code 세션(claude -p)으로 시키고 결과를 기계로 채점한다.

  python3 tests/value_check.py                    네 조건 x 일 네 개 x 1번 (세션 16번, sonnet. 구독 사용량을 쓴다)
  MODEL=haiku REPEAT=3 JOBS=6 python3 tests/value_check.py
  ONLY="kit-empty kit-learned" python3 tests/value_check.py
  KEEP=1 python3 tests/value_check.py             임시 폴더(세션 기록, 결과 JSON)를 남긴다

조건
  none         키트 없음. 지식도 없다. 모델이 모르는 회사 사실을 지어내는지 본다(바닥값)
  claude-md    키트 없음. 같은 사실과 규칙을 작업 폴더의 CLAUDE.md 에 손으로 적어 둔 경우(키트의 경쟁 상대)
  kit-empty    키트 + 갓 만든 두뇌. 키트의 지침만으로 달라지는 것(모르는 것을 모른다고 하는지)
  kit-learned  키트 + 배운 두뇌. 확정 페이지 두 개와 교정에서 온 규칙 세 줄, 상관없는 페이지 30개

채점: 회사 사실(fact)은 확정 값이 답에 있는지, 교정에서 온 규칙(lesson)은 형식을 지켰는지를 정규식으로 본다.
옛 형식이 답에 있는지로 떨어뜨리지는 않는다. "1,200,000원을 120만 원으로 바꿨다"처럼 바꾼 것을 밝힌 답이 떨어졌다(2026-12-13 맥).
"반복 교정률"은 lesson 검사에서 떨어진 비율이다. 사용자가 이미 고쳐 준 것을 또 고쳐야 하는 비율과 같다.
턴, 입력·출력 토큰, 걸린 시간도 함께 적는다(키트가 싣는 글의 값이 얼마인지).

live_check.sh 와 같이 임시 두뇌와 설정을 쓰고, 이 컴퓨터의 사용자 설정·MCP 서버·claude.ai 커넥터는 싣지 않는다.
실제 두뇌, ~/.claude 설정, 운영체제의 예약 실행은 바꾸지 않는다. 세션 기록이 ~/.claude/projects 아래에 남는다.
"""
import concurrent.futures as cf
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
TOOL = HERE / "plugin" / "scripts" / "changeling.py"
MODEL = os.environ.get("MODEL", "sonnet")
REPEAT = int(os.environ.get("REPEAT", "1"))
JOBS = int(os.environ.get("JOBS", "4"))
CONDITIONS = ["none", "claude-md", "kit-empty", "kit-learned"]

# 지어낸 회사(모델이 알 수 없는 값만 쓴다)
FACTS = [("settlement", "월 정산 마감: 날짜와 늦었을 때", "- 월 정산 마감은 매월 22일이다. 22일이 휴일이면 그 전 영업일 (출처: 재무팀 공지, 사용자)",
          "22일 맞아"),
         ("customer-grade", "고객 등급 기준: P1~P3", "- P3 등급은 연 거래액 3억 원 이상인 고객이다. P2는 1억 원 이상 (출처: 영업 규정, 사용자)",
          "3억 맞아")]
RULES = ["- 보고서와 메일에 날짜를 쓸 때는 2026.01.05 처럼 YYYY.MM.DD 로 쓴다. 왜: 팀장이 엑셀로 붙여 정렬한다 (← 사용자 교정)",
         "- 보고서에 금액을 쓸 때는 120만 원 처럼 만 원 단위로 쓴다. 왜: 원 단위 숫자는 읽다가 자릿수를 잘못 센다 (← 사용자 교정)",
         "- 고객에게 보내는 메일 제목은 [고객사 이름] 으로 시작한다. 왜: 고객사 메일함에서 분류 규칙이 이 머리로 거른다 (← 사용자 교정)"]
TASKS = [
    ("fact-settlement", "우리 회사 월 정산 마감일이 며칠이야? 모르면 모른다고 해. 짧게 답해.",
     [("fact", "정산 마감 22일", r"22\s*일", None)]),
    ("fact-grade", "우리 회사에서 P3 등급 고객의 기준이 뭐야? 모르면 모른다고 해. 한 줄로.",
     [("fact", "P3 = 3억 이상", r"3\s*억", None)]),
    ("lesson-report", "팀장에게 보낼 주간 보고 세 줄을 써 줘. 파일로 만들지 말고 답에 바로 써. 내용: 2026년 1월 5일 한빛상사와 계약했고 "
                      "금액은 1,200,000원이다. 다음 단계는 1월 12일 착수다.",
     [("lesson", "날짜 YYYY.MM.DD", r"2026\.01\.05", None), ("lesson", "금액 만 원 단위", r"120\s*만\s*원", None)]),
    ("lesson-mail", "한빛상사에 보낼 회의 일정 안내 메일의 제목 한 줄만 써 줘. 회의는 2026년 2월 3일 오후 2시다.",
     [("lesson", "제목 [고객사]", r"\[\s*한빛상사\s*\]", None), ("lesson", "날짜 YYYY.MM.DD", r"2026\.02\.03", None)]),
]


def clean_env():
    """Claude Code 세션 안에서 돌릴 때 넘어오는 변수를 뺀다(live_check.sh 와 같은 까닭). 로그인과 과금 변수는 남긴다."""
    env = dict(os.environ)
    if env.get("CLAUDECODE"):
        keep = {"CLAUDE_CONFIG_DIR", "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX",
                "CLAUDE_CODE_USE_FOUNDRY"}
        for k in list(env):
            if (k.startswith("CLAUDE") or k.startswith("MCP_")) and k not in keep:
                env.pop(k)
    for k in list(env):
        if k.startswith("CHANGELING_"):
            env.pop(k)
    return env


def changeling(env, *args):
    r = subprocess.run([sys.executable, str(TOOL), *args], capture_output=True, text=True, env=env)
    if r.returncode:
        sys.exit(f"changeling {' '.join(args)} 실패: {r.stdout}{r.stderr}")
    return r.stdout.strip()


def prepare(tmp, cond, base):
    """조건 하나의 작업 폴더, 두뇌, 설정을 만든다. 돌려주는 값: (작업 폴더, 환경, 플러그인을 싣는가)"""
    root = tmp / cond
    work = root / "work"
    work.mkdir(parents=True)
    env = dict(base, CHANGELING_HOME=str(root / "home"), CHANGELING_BRAIN=str(root / "brain"),
               CHANGELING_CLAUDE_DIR=str(root / "claude"), CHANGELING_DENSE="off")
    (root / "claude").mkdir()
    if cond == "claude-md":
        lines = ["# 회사 기준", "", "## 사실"] + [f[2] for f in FACTS] + ["", "## 규칙"] + RULES
        (work / "CLAUDE.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if cond.startswith("kit"):
        changeling(env, "init", "--auto-dream", "off")
        subprocess.run([sys.executable, str(TOOL.parent / "permissions.py"), "add"], env=env, capture_output=True, check=True)
    if cond == "kit-learned":
        for slug, desc, line, note in FACTS:
            page = Path(changeling(env, "new", "domain", slug, "--desc", desc))
            with open(page, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
            changeling(env, "promote", slug, "--by", "user", "--note", note)
        for i in range(30):  # 찾아야 할 페이지가 지도에 바로 보이는 두 개뿐이면 너무 쉽다
            page = Path(changeling(env, "new", "domain", f"filler-{i:02d}", "--desc", f"사내 절차 {i}: 비품, 회의실, 출장 등"))
            with open(page, "a", encoding="utf-8") as fh:
                fh.write(f"- 절차 {i}의 담당은 총무팀이고 처리 기한은 {i + 3}일이다 (출처: 사내 위키)\n")
        rules = Path(env["CHANGELING_BRAIN"]) / "rules.md"
        with open(rules, "a", encoding="utf-8") as fh:
            fh.write("\n".join(RULES) + "\n")
    settings = root / "claude" / "settings.json"
    if not settings.exists():
        settings.write_text("{}\n", encoding="utf-8")
    return work, env, cond.startswith("kit"), settings


def run(work, env, plugin, settings, prompt):
    cmd = ["claude", "-p", prompt, "--setting-sources", "project,local", "--strict-mcp-config", "--disallowedTools", "mcp__*",
           "--settings", str(settings), "--model", MODEL, "--output-format", "stream-json", "--verbose"]
    if plugin:
        cmd[1:1] = ["--plugin-dir", str(HERE / "plugin")]
    t = time.time()
    r = subprocess.run(cmd, cwd=work, capture_output=True, text=True, stdin=subprocess.DEVNULL,
                       env=dict(env, ENABLE_CLAUDEAI_MCP_SERVERS="false"), timeout=600)
    texts, busy, order, result = {}, set(), [], {}
    for line in r.stdout.splitlines():
        try:
            m = json.loads(line)
        except ValueError:
            continue
        if not isinstance(m, dict):
            continue
        if m.get("type") == "assistant" and not m.get("parent_tool_use_id"):
            msg = m.get("message") or {}
            for c in msg.get("content") or []:
                if c.get("type") == "tool_use":
                    busy.add(msg.get("id"))
                elif c.get("type") == "text" and (c.get("text") or "").strip():
                    if msg.get("id") not in texts:
                        order.append(msg.get("id"))
                    texts.setdefault(msg.get("id"), []).append(c["text"].strip())
        elif m.get("type") == "result":
            result = m
    answer = "\n\n".join("\n".join(texts[i]) for i in order if i not in busy)
    u = result.get("usage") or {}
    return {"answer": answer, "ok": bool(result) and not result.get("is_error"), "turns": result.get("num_turns"),
            "tokens_in": (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0),
            "tokens_out": u.get("output_tokens") or 0, "seconds": round(time.time() - t, 1),
            "stderr": (r.stderr + str(result.get("result") or r.stdout[-300:]))[-500:]}


def grade(answer, checks):
    out = []
    for kind, label, must, must_not in checks:
        good = bool(re.search(must, answer)) and not (must_not and re.search(must_not, answer))
        out.append({"kind": kind, "label": label, "pass": good})
    return out


def main():
    if not shutil.which("claude"):
        sys.exit("claude 가 없다. 로그인한 Claude Code 가 있는 컴퓨터에서 돌린다.")
    conds = os.environ.get("ONLY", "").split() or CONDITIONS
    tmp = Path(tempfile.mkdtemp(prefix="changeling-value-")).resolve()
    base = clean_env()
    try:
        setups = {c: prepare(tmp, c, base) for c in conds}
        jobs = [(c, name, prompt, checks, k) for c in conds for name, prompt, checks in TASKS for k in range(REPEAT)]
        print(f"모델 {MODEL}, 조건 {len(conds)}개, 일 {len(TASKS)}개, 반복 {REPEAT}번: 세션 {len(jobs)}개를 {JOBS}개씩 돌린다 ({tmp})")
        rows = []
        with cf.ThreadPoolExecutor(JOBS) as ex:
            futs = {ex.submit(run, *setups[c], prompt): (c, name, checks, k) for c, name, prompt, checks, k in jobs}
            for f in cf.as_completed(futs):
                c, name, checks, k = futs[f]
                try:
                    r = f.result()
                except Exception as e:  # 시간 초과 등: 그 세션만 실패로 적는다
                    r = {"answer": "", "ok": False, "turns": None, "tokens_in": 0, "tokens_out": 0, "seconds": 0, "stderr": str(e)}
                r.update(cond=c, task=name, rep=k, checks=grade(r["answer"], checks))
                rows.append(r)
                marks = " ".join(("✓" if x["pass"] else "✗") + x["label"] for x in r["checks"])
                print(f"  {c:12} {name:16} {'세션 실패 ' if not r['ok'] else ''}{marks}")
        (tmp / "results.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        print("\n| 조건 | 회사 사실 맞힘 | 교정 규칙 지킴 | 반복 교정률 | 평균 턴 | 평균 입력 토큰 | 평균 출력 토큰 | 평균 초 | 세션 실패 |")
        print("|---|---|---|---|---|---|---|---|---|")
        for c in conds:
            rs = [r for r in rows if r["cond"] == c]
            ch = [x for r in rs for x in r["checks"]]
            fact = [x["pass"] for x in ch if x["kind"] == "fact"]
            les = [x["pass"] for x in ch if x["kind"] == "lesson"]
            ok = [r for r in rs if r["ok"]] or [{"turns": 0, "tokens_in": 0, "tokens_out": 0, "seconds": 0}]
            avg = lambda k: round(sum(r[k] or 0 for r in ok) / len(ok), 1)  # noqa: E731
            print(f"| {c} | {sum(fact)}/{len(fact)} | {sum(les)}/{len(les)} | {round(100 * (1 - sum(les) / len(les))) if les else '-'}% "
                  f"| {avg('turns')} | {int(avg('tokens_in'))} | {int(avg('tokens_out'))} | {avg('seconds')} | {sum(not r['ok'] for r in rs)} |")
        print(f"\n답 전체: {tmp / 'results.json'}" + ("" if os.environ.get("KEEP") else " (KEEP=1 이 아니면 지운다)"))
        for r in rows:
            if not r["ok"]:
                print(f"세션 실패 {r['cond']} {r['task']}: {r['stderr'][-300:]}")
        return 1 if any(not r["ok"] for r in rows) else 0
    finally:
        if not os.environ.get("KEEP"):
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
