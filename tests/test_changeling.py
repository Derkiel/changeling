"""changeling 도구 테스트. 실행: python3 -m unittest discover -s tests

모든 테스트는 임시 폴더의 두뇌·설정·Claude 설정 폴더만 쓴다. 실제 ~/.claude, ~/.changeling은 건드리지 않는다.
"""
import argparse
import contextlib
import datetime as dt
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import unittest.mock
from pathlib import Path

CHANGELING = Path(__file__).resolve().parent.parent / "plugin" / "scripts" / "changeling.py"
PERM = CHANGELING.parent / "permissions.py"
MODELS = CHANGELING.parent / "models.py"
DENSE_SETUP = CHANGELING.parent / "dense_setup.py"
EVAL = Path(__file__).resolve().parent.parent / "plugin" / "eval" / "search"
FAKE_KEY = "sk-" + "a1B2c3D4e5" * 3  # 검사 패턴에만 걸리는 가짜 값


def load(env=None):
    """도구를 모듈로 불러온다(순수 함수를 직접 볼 때). env 는 불러오는 동안만 환경에 넣는다."""
    import importlib.util
    from unittest import mock
    with mock.patch.dict(os.environ, env or {}):
        spec = importlib.util.spec_from_file_location("changeling_under_test", CHANGELING)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
    return m


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="changeling-test-")).resolve()
        self.brain = self.tmp / "brain"
        self.claude = self.tmp / "claude"
        self.env = dict(os.environ, CHANGELING_HOME=str(self.tmp / "home"), CHANGELING_BRAIN=str(self.brain),
                        CLAUDE_CONFIG_DIR=str(self.claude), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                        GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
                        GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid",
                        CHANGELING_CLAUDE="none")  # 테스트가 진짜 claude를 띄우지 않게 한다. 띄울 때는 가짜를 넘긴다
        for k in ("CHANGELING_CHILD", "CHANGELING_CLAUDE_ARGS", "CHANGELING_DENSE", "CHANGELING_DENSE_PYTHON",
                  "CHANGELING_CODEMAP", "CHANGELING_CODEMAP_ENGINE", "CHANGELING_CODEMAP_RETRY"):
            self.env.pop(k, None)
        self.changeling("init")

    def tearDown(self):
        for _ in range(30):  # 훅이 뒤에서 띄운 정리가 아직 쓰는 중이면 한 번에 지워지지 않고 폴더가 남는다
            shutil.rmtree(self.tmp, ignore_errors=True)
            if not self.tmp.exists():
                break
            time.sleep(0.1)

    def changeling(self, *args, stdin=None, ok=True, env=None):
        r = subprocess.run([sys.executable, str(CHANGELING), *args], input=stdin, capture_output=True, text=True,
                           env=env or self.env)
        if ok:
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def hook(self, event, payload=None, env=None):
        r = self.changeling("hook", event, stdin=json.dumps(payload or {}), env=env)
        return r.stdout.strip()

    def context(self, event, payload=None, env=None):
        out = self.hook(event, payload, env)
        return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out else ""

    def new(self, kind, slug, *extra):
        return Path(self.changeling("new", kind, slug, "--desc", f"{slug} 설명", *extra).stdout.strip())

    def read(self, rel):
        return (self.brain / rel).read_text(encoding="utf-8")

    def config(self, **kw):
        cfgp = self.tmp / "home" / "config.json"
        cfgp.write_text(json.dumps(dict(json.loads(cfgp.read_text(encoding="utf-8")), **kw)), encoding="utf-8")

    def edit(self, rel, old, new):
        path = self.brain / rel
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new), encoding="utf-8")

    def fill_playbook(self, slug):
        """확정할 수 있는 플레이북으로 만든다: 왜 하는지와 단계의 이유가 차 있다."""
        self.edit(f"process/{slug}/SKILL.md", "(이 일이 지키려는 것, 누구에게 어떤 가치를 주는지, 잘못되면 생기는 일)",
                  "읽는 사람이 한 주의 상태를 한눈에 알게 한다. 빠지면 같은 질문이 되돌아온다.")
        self.edit(f"process/{slug}/SKILL.md", "1. \n", "1. 지난주 항목을 옮긴다\n   왜: 빠진 일이 없게 한다\n")

    def verify_task(self, slug):
        self.edit(f"work/active/{slug}.md", "(누가, 무엇으로 확인했고 결과가 어땠는지)", "- 합계를 원본과 맞춰 봤다: 일치")

    def digest_with(self, sid, said):
        """사용자가 said 라고 말한 세션 발췌본을 둔다."""
        d = self.brain / "sources" / "raw" / "sessions"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{sid}.md").write_text(f"# 세션 발췌본\n\n### 사용자 2026-01-05T10:00\n{said}\n\n### AI 2026-01-05T10:01\n네\n",
                                     encoding="utf-8")


class InitTest(Base):
    def test_fresh_brain_is_lint_clean_and_config_is_written(self):
        r = self.changeling("lint")
        self.assertIn("오류 0건, 경고 0건", r.stdout)
        cfg = json.loads((self.tmp / "home" / "config.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["brain"], str(self.brain))
        self.assertEqual(cfg["cli"], str(CHANGELING))
        for rel in ("SKILL.md", "_schema.md", "_index.md", "rules.md", "work/BOARD.md", "skills/routes.md"):
            self.assertTrue((self.brain / rel).exists(), rel)

    def test_init_again_keeps_user_edits(self):
        p = self.brain / "profile.md"
        p.write_text(p.read_text(encoding="utf-8") + "\n- 역할: 기획자 (출처: 세션 2026-01-05, 사용자)\n", encoding="utf-8")
        self.changeling("init")
        self.assertIn("역할: 기획자", p.read_text(encoding="utf-8"))

    def test_precommit_hook_blocks_a_secret(self):
        if not shutil.which("git"):
            self.skipTest("git 없음")
        self.assertTrue((self.brain / ".git" / "hooks" / "pre-commit").exists())
        page = self.new("domain", "billing")
        self.changeling("commit", "-m", "첫 커밋")
        page.write_text(page.read_text(encoding="utf-8") + f"\napi_key = {FAKE_KEY}\n", encoding="utf-8")
        r = self.changeling("commit", "-m", "비밀값 포함", ok=False)
        self.assertNotEqual(r.returncode, 0)
        subprocess.run(["git", "add", "-A"], cwd=self.brain, env=self.env, check=True)
        r = subprocess.run(["git", "commit", "-q", "-m", "x"], cwd=self.brain, env=self.env, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0, "손으로 한 git commit도 막혀야 한다")


class LintTest(Base):
    def test_every_kind_created_by_new_passes_lint(self):
        for kind in ("task", "lesson", "source", "decision", "domain", "process", "insight", "skill-note", "eval"):
            self.new(kind, f"sample-{kind}")
        self.assertIn("오류 0건", self.changeling("lint").stdout)

    def break_page(self, old, new):
        page = self.new("domain", "pricing")
        page.write_text(page.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
        r = self.changeling("lint", ok=False)
        self.assertEqual(r.returncode, 1, r.stdout)
        return r.stdout

    def test_confirmed_without_verification_is_an_error(self):
        self.assertIn("verified", self.break_page("status: working", "status: confirmed"))

    def test_unknown_status_is_an_error(self):
        self.assertIn("허용값", self.break_page("status: working", "status: done"))

    def test_name_must_match_file_name(self):
        self.assertIn("name이 파일 이름과 다릅니다", self.break_page("name: pricing", "name: price"))

    def test_page_without_frontmatter_is_an_error(self):
        (self.brain / "domain" / "loose.md").write_text("# 메모\n", encoding="utf-8")
        self.assertIn("frontmatter가 없습니다", self.changeling("lint", ok=False).stdout)

    def test_secret_and_resident_number_are_errors(self):
        page = self.new("domain", "accounts")
        page.write_text(page.read_text(encoding="utf-8") + f"\n토큰 {FAKE_KEY}\n주민번호 900101-1234567\n", encoding="utf-8")
        out = self.changeling("lint", ok=False).stdout
        self.assertIn("비밀값으로 보이는 문자열 2개", out)

    def test_engineering_secrets_are_errors_and_config_names_are_not(self):
        """.env 의 접두어 붙은 비밀값과 흔한 토큰 형식은 커밋을 막는다. 비밀값의 이름·주소·함수 호출은 막지 않는다."""
        page = self.new("domain", "deploy")
        ok = page.read_text(encoding="utf-8") + ("\nsecret_name = 'prod/db/credentials-v2'\nTOKEN_URL=https://auth.example.invalid/oauth2/token\n"
                                                 "new_password = generate_password(length=16)\nmax_tokens=4096\n")
        page.write_text(ok, encoding="utf-8")
        self.changeling("lint")
        page.write_text(ok + "DB_PASSWORD=S3cr3tPassw0rd2024\nGITLAB_TOKEN=glpat-AbCdEfGhIjKlMnOpQrSt\n", encoding="utf-8")
        self.assertIn("비밀값으로 보이는 문자열 2개", self.changeling("lint", ok=False).stdout)

    def test_unverified_marks_are_counted_only_at_line_start(self):
        self.assertIn("[?] 0줄", self.changeling("status").stdout, "안내문 속의 [?] 표기는 세지 않는다")
        page = self.new("domain", "sla")
        page.write_text(page.read_text(encoding="utf-8") + "\n- [?] 응답 기한은 4시간이다\n[?] 주말 제외 여부\n", encoding="utf-8")
        self.assertIn("[?] 2줄", self.changeling("status").stdout)

    def test_broken_link_and_overdue_review_are_warnings(self):
        page = self.new("domain", "team", "--set", "review_by=2020-01-01")
        page.write_text(page.read_text(encoding="utf-8") + "\n[[nobody]] 참고\n", encoding="utf-8")
        r = self.changeling("lint")
        self.assertIn("[[nobody]]", r.stdout)
        self.assertIn("재검토 날짜(2020-01-01)", r.stdout)

    def test_rules_budget_counts_only_lines_under_the_rules_heading(self):
        rules = self.brain / "rules.md"
        self.assertNotIn("rules.md", self.changeling("lint").stdout)
        rules.write_text(rules.read_text(encoding="utf-8") + "".join(f"- 규칙 {i}\n" for i in range(50)), encoding="utf-8")
        self.assertNotIn("규칙이", self.changeling("lint").stdout)
        rules.write_text(rules.read_text(encoding="utf-8") + "- 규칙 50\n", encoding="utf-8")
        self.assertIn("규칙이 51줄", self.changeling("lint").stdout)


    def test_a_page_cannot_take_a_name_another_page_already_has(self):
        """자료 이름을 딴 출처 카드와 그 자료에서 배운 페이지에 같은 이름을 붙이기 쉽다. 만들 때 막는다:
        뒤에서 도는 세션은 파일을 옮기거나 지우지 못해서, 한 번 겹치면 검사 오류가 남는다."""
        doc = self.tmp / "환불규정.md"
        doc.write_text("# 환불 규정\n\n결제일로부터 14일 안에 요청하면 전액 환불한다.\n", encoding="utf-8")
        self.changeling("intake", str(doc), "--ref")
        r = self.changeling("new", "domain", "환불규정", "--desc", "환불 기한과 승인자", ok=False)
        self.assertIn("같은 이름의 페이지가 이미 있습니다: sources/환불규정.md", r.stderr)
        self.assertIn("다른 이름으로 만드세요", r.stderr)
        self.assertFalse((self.brain / "domain" / "환불규정.md").exists())
        self.new("domain", "환불-기준")
        price = self.tmp / "가격표.md"
        price.write_text("# 가격표\n\n베이직 월 33,000원\n", encoding="utf-8")
        self.new("domain", "가격표")
        r = self.changeling("intake", str(price), "--ref", ok=False)
        self.assertIn("같은 이름의 페이지가 이미 있습니다: domain/가격표.md", r.stderr)
        self.assertIn("--slug 로 다른 이름을 주세요", r.stderr)
        self.assertFalse((self.brain / "sources" / "가격표.md").exists())
        self.changeling("intake", str(price), "--ref", "--slug", "가격표-원본")
        self.assertNotIn("같은 이름", self.changeling("lint", ok=None).stdout)

    def test_names_that_collide_outside_the_tool_are_separated_with_rename(self):
        """도구를 거치지 않고 생긴 겹침(직접 쓴 파일, 다른 컴퓨터에서 합쳐진 파일)은 검사가 알려 주고 rename 으로 푼다."""
        doc = self.tmp / "환불규정.md"
        doc.write_text("# 환불 규정\n\n결제일로부터 14일 안에 요청하면 전액 환불한다.\n", encoding="utf-8")
        self.changeling("intake", str(doc), "--ref")
        page = self.new("domain", "환불-기준")
        page.write_text(page.read_text(encoding="utf-8") + "\n- 14일 안에 요청하면 전액 환불 (출처: [[환불규정]])\n", encoding="utf-8")
        twin = self.brain / "domain" / "환불규정.md"
        twin.write_text(page.read_text(encoding="utf-8").replace("name: 환불-기준", "name: 환불규정"), encoding="utf-8")
        out = self.changeling("lint", ok=None).stdout
        self.assertIn("같은 이름의 페이지가 여럿입니다: ", out)
        self.assertIn("`changeling rename <경로> <새 이름>`", out)
        self.assertIn("2개입니다. 경로로 지정하세요", self.changeling("rename", "환불규정", "환불-승인", ok=False).stderr)
        self.assertIn("같은 이름의 페이지가 이미 있습니다: domain/환불-기준.md",
                      self.changeling("rename", "domain/환불규정.md", "환불-기준", ok=False).stderr)
        out = self.changeling("rename", "domain/환불규정.md", "환불-승인").stdout
        self.assertIn("domain/환불규정.md → domain/환불-승인.md", out)
        self.assertFalse(twin.exists())
        self.assertIn("name: 환불-승인", self.read("domain/환불-승인.md"))
        out = self.changeling("lint", ok=None).stdout
        self.assertNotIn("같은 이름", out)
        self.assertNotIn("[[환불규정]]가 가리키는 페이지가 없습니다", out, "옛 이름의 링크는 그 이름을 지킨 카드를 가리킨다")
        self.assertIn("[rename] domain/환불규정.md → domain/환불-승인.md", self.read("log.md"))
        self.assertIn("같은 이름의 다른 페이지가 없습니다", self.changeling("rename", "domain/환불-승인.md", "환불-절차", ok=False).stderr)
        lesson = self.new("lesson", "2026-01-05-vat-rule")
        shutil.copy(lesson, self.brain / "work" / "decisions" / lesson.name)
        out = self.changeling("rename", "lessons/2026-01-05-vat-rule.md", "vat-included").stdout
        self.assertIn("lessons/2026-01-05-vat-rule.md → lessons/2026-01-05-vat-included.md", out, "날짜가 붙는 페이지는 제 날짜를 지킨다")

class StateTest(Base):
    def test_promote_needs_evidence_and_marks_the_index(self):
        self.new("domain", "refund-policy")
        self.assertNotEqual(self.changeling("promote", "refund-policy", ok=False).returncode, 0)
        self.assertNotEqual(self.changeling("promote", "refund-policy", "--by", "user", ok=False).returncode, 0)
        self.assertIn("~ refund-policy", self.read("_index.md").replace("[[", "").replace("]]", ""))
        self.changeling("promote", "refund-policy", "--by", "user", "--note", "맞아, 7일 이내 전액 환불이야")
        text = self.read("domain/refund-policy.md")
        self.assertIn("status: confirmed", text)
        self.assertIn("user", text.split("verified:")[1].splitlines()[0])
        self.assertIn("✓ refund-policy", self.read("_index.md").replace("[[", "").replace("]]", ""))
        self.assertIn("맞아, 7일 이내 전액 환불이야", self.read("log.md"))
        self.assertIn("오류 0건", self.changeling("lint").stdout)

    def test_promote_by_document_needs_no_note(self):
        self.new("domain", "leave-rule")
        self.changeling("promote", "leave-rule", "--by", "doc:취업규칙 3.2", "--review-by", "2020-06-30")
        text = self.read("domain/leave-rule.md")
        self.assertIn("doc:취업규칙 3.2", text)
        self.assertIn("review_by: 2020-06-30", text)
        self.assertIn("재검토 날짜가 지난 페이지 1개: leave-rule", self.read("work/BOARD.md"))

    def test_task_can_be_reopened_or_dropped(self):
        a, b = self.new("task", "fix-table").stem, self.new("task", "old-idea").stem
        self.assertIn("'## 검증'이 비어", self.changeling("task", a, "delivered", ok=False).stderr,
                      "확인한 것을 적지 않으면 전달로 바꾸지 못한다")
        self.verify_task(a)
        self.changeling("task", a, "delivered")
        self.changeling("task", a, "wip", "--note", "합계가 틀려 다시")
        self.assertIn("status: wip", (self.brain / "work" / "active" / f"{a}.md").read_text(encoding="utf-8"))
        self.changeling("task", b, "dropped", "--note", "우선순위에서 빠짐")
        self.assertIn("우선순위에서 빠짐", (self.brain / "work" / "done" / f"{b}.md").read_text(encoding="utf-8"))

    def test_log_and_init_with_another_brain_path(self):
        self.changeling("log", "note", "분기 계획 회의에서 범위 확정")
        self.assertIn("[note] 분기 계획 회의에서 범위 확정", self.read("log.md"))
        other = self.tmp / "second-brain"
        env = dict(self.env)
        env.pop("CHANGELING_BRAIN")
        self.changeling("init", "--brain", str(other), env=env)
        self.assertTrue((other / "_schema.md").exists())
        self.assertIn(str(other), self.changeling("status", env=env).stdout)

    def test_task_goes_wip_delivered_accepted_and_moves_to_done(self):
        path = self.new("task", "q1-report")
        slug = path.stem
        self.assertIn(f"[wip] {slug}", self.changeling("status").stdout)
        self.verify_task(slug)
        self.changeling("task", slug, "delivered")
        board = self.read("work/BOARD.md")
        self.assertIn(slug, board.split("## 전달함")[1].split("## 확인 대기")[0])
        self.assertIn(f"[delivered] {slug}", self.context("session-start"))
        for args in ((), ("--by", "user"), ("--by", "evaluator:work/none.md")):
            self.assertIn("만든 쪽이 스스로 수락 처리하지 않습니다", self.changeling("task", slug, "accepted", *args, ok=False).stderr)
        self.assertTrue(path.exists())
        self.changeling("task", slug, "accepted", "--by", "user", "--note", "좋아요, 이대로 보내 주세요")
        self.assertFalse(path.exists())
        self.assertTrue((self.brain / "work" / "done" / path.name).exists())
        self.assertNotIn(slug, self.context("session-start"))
        self.assertIn("오류 0건", self.changeling("lint").stdout)

    def test_supersede_points_to_the_new_page(self):
        self.new("domain", "price-2025")
        self.new("domain", "price-2026")
        self.changeling("supersede", "price-2025", "price-2026")
        self.assertIn("superseded_by: price-2026", self.read("domain/price-2025.md"))
        self.assertIn("✗ price-2025", self.read("_index.md").replace("[[", "").replace("]]", ""))
        self.assertIn("오류 0건", self.changeling("lint").stdout)

    def test_lesson_counts_help_and_hurt_and_keeps_history(self):
        path = self.new("lesson", "check-totals")
        slug = path.stem
        self.changeling("lesson", slug, "applied", "--note", "보고서 스킬에 합계 검산 단계 추가")
        self.changeling("lesson", slug, "helped")
        self.changeling("lesson", slug, "hurt", "--note", "소계가 없는 표에서 잘못 경고")
        text = path.read_text(encoding="utf-8")
        self.assertIn("status: applied", text)
        self.assertIn("helped: 1", text)
        self.assertIn("hurt: 1", text)
        self.assertIn("소계가 없는 표에서 잘못 경고", text)
        self.changeling("lesson", slug, "validated")
        self.assertIn(f"[[{slug}]] ✓", self.read("_index.md"))
        self.changeling("lesson", slug, "reverted", "--note", "경고가 일을 방해함")
        text = path.read_text(encoding="utf-8")
        self.assertIn("status: reverted", text)
        self.assertIn("보고서 스킬에 합계 검산 단계 추가", text, "되돌려도 시도 기록은 남는다")
        self.assertNotIn(slug, self.read("_index.md"))

    def test_exam_seal_detects_changed_questions_and_score_drop(self):
        self.changeling("exam", "seal")
        self.changeling("exam", "record", "--score", "8", "--total", "10")
        r = self.changeling("exam", "record", "--score", "6", "--total", "10")
        self.assertIn("점수가 내려갔습니다", r.stdout)
        cases = self.brain / "evals" / "cases.md"
        cases.write_text(cases.read_text(encoding="utf-8") + "\n## Q1\n- 질문: 쉬운 문제\n", encoding="utf-8")
        self.assertIn("봉인 뒤에 바뀌었습니다", self.changeling("exam", "last").stdout)


class ProcessSyncTest(Base):
    def test_only_confirmed_playbooks_become_skills(self):
        path = self.new("process", "weekly-report")
        link = self.claude / "skills" / "proc-weekly-report"
        self.changeling("sync")
        self.assertFalse(link.exists(), "미확인 플레이북이 스킬이 되면 안 된다")
        r = self.changeling("promote", "proc-weekly-report", "--by", "user", "--note", "이 순서가 맞아", ok=False)
        self.assertIn("아직 확정할 수 없습니다", r.stderr, "왜 하는지와 단계의 이유가 빈 플레이북은 스킬이 되지 않는다")
        self.assertFalse(link.exists())
        self.fill_playbook("proc-weekly-report")
        self.changeling("promote", "proc-weekly-report", "--by", "user", "--note", "이 순서가 맞아")
        self.assertTrue(link.is_symlink())
        self.assertEqual(link.resolve(), path.parent.resolve())
        self.assertIn("(스킬 proc-weekly-report)", self.context("session-start"))
        self.assertTrue((link / "SKILL.md").exists())
        self.new("process", "weekly-report-v2")
        self.changeling("supersede", "proc-weekly-report", "proc-weekly-report-v2")
        self.assertFalse(link.exists(), "대체된 플레이북의 스킬 연결은 풀려야 한다")

    def test_sync_leaves_other_peoples_skills_alone(self):
        skills = self.claude / "skills"
        (skills / "proc-mine").mkdir(parents=True)
        elsewhere = self.tmp / "elsewhere"
        elsewhere.mkdir()
        (skills / "proc-other").symlink_to(elsewhere, target_is_directory=True)
        self.new("process", "mine")
        self.fill_playbook("proc-mine")
        r = self.changeling("promote", "proc-mine", "--by", "user", "--note", "확인")
        self.assertIn("건너뜀", r.stdout)
        self.assertTrue((skills / "proc-mine").is_dir() and not (skills / "proc-mine").is_symlink())
        self.assertTrue((skills / "proc-other").is_symlink())

    def test_unlink_all_removes_only_links_into_the_brain(self):
        self.new("process", "handover")
        self.fill_playbook("proc-handover")
        self.changeling("promote", "proc-handover", "--by", "user", "--note", "확인")
        skills = self.claude / "skills"
        (skills / "keep-me").mkdir()
        self.assertTrue((skills / "proc-handover").is_symlink())
        self.changeling("sync", "--unlink-all")
        self.assertFalse((skills / "proc-handover").exists())
        self.assertTrue((skills / "keep-me").is_dir())
        self.assertTrue((self.brain / "process" / "proc-handover" / "SKILL.md").exists(), "두뇌의 플레이북은 남는다")

    def test_company_prefix_is_added_to_process_names(self):
        self.assertEqual(self.new("process", "expense").parent.name, "proc-expense")
        self.changeling("init", "--prefix", "acme")
        path = self.new("process", "expense")
        self.assertEqual(path.parent.name, "acme-expense")
        self.assertIn("name: acme-expense", path.read_text(encoding="utf-8"))
        self.assertEqual(self.new("process", "acme-travel").parent.name, "acme-travel")

    def test_a_watch_topic_makes_the_brief_due_until_one_is_written(self):
        wl = self.brain / "insights" / "watchlist.md"
        self.assertNotIn("브리프", self.changeling("maintain", "--why").stdout)
        wl.write_text(wl.read_text(encoding="utf-8") + "- 경쟁사 가격: 각 사 요금 페이지 (견적에 영향)\n", encoding="utf-8")
        why = self.changeling("maintain", "--why").stdout
        self.assertIn("도메인 브리프를 만들 때가 됨", why)
        self.assertIn("웹 조사 1건", why, "지켜보는 주제는 웹 조사 세션이 먼저 찾아 온다")
        self.new("insight", "weekly-brief")
        self.assertNotIn("브리프", self.changeling("maintain", "--why").stdout)


class HookTest(Base):
    def test_session_start_carries_protocol_tasks_map_and_rules(self):
        self.new("task", "launch-plan")
        self.new("domain", "glossary")
        self.new("domain", "customers")
        self.changeling("promote", "glossary", "--by", "doc:용어집 v3")
        rules = self.brain / "rules.md"
        rules.write_text(rules.read_text(encoding="utf-8") + "- 금액은 부가세 포함으로 적는다 (← [[lesson-vat]])\n", encoding="utf-8")
        ctx = self.context("session-start", {"source": "startup"})
        self.assertIn(str(self.brain), ctx)
        self.assertIn("진행 중 작업 (끝난 결과가 아니다)", ctx)
        self.assertIn("launch-plan", ctx)
        self.assertIn("- ✓ domain/glossary.md", ctx)
        self.assertIn("- ~ domain/customers.md", ctx)
        self.assertLess(ctx.index("domain/glossary.md"), ctx.index("domain/customers.md"), "확정 페이지가 먼저")
        self.assertIn("금액은 부가세 포함으로 적는다", ctx)
        self.assertNotIn("올리는 조건", ctx, "rules.md 안내문은 실리면 안 된다")
        self.assertIn("changeling:intake", ctx)
        self.assertNotIn("다시 읽고 이어서", ctx)
        self.assertIn("다시 읽고 이어서", self.context("session-start", {"source": "compact"}))

    def test_session_start_stays_under_budget_on_a_large_brain(self):
        for i in range(120):
            self.new("domain", f"topic-{i:03d}")
        rules = self.brain / "rules.md"
        rules.write_text(rules.read_text(encoding="utf-8") + "".join(f"- 규칙 {i} " + "가" * 80 + "\n" for i in range(40)),
                         encoding="utf-8")
        t0 = time.time()
        ctx = self.context("session-start")
        took = time.time() - t0
        self.assertLessEqual(len(ctx), 8100)
        self.assertIn("더 있음: _index.md", ctx)
        self.assertLess(took, 5, f"세션 시작 훅이 {took:.1f}초 걸렸다")

    def test_session_start_without_a_brain_points_to_setup(self):
        env = dict(self.env, CHANGELING_BRAIN=str(self.tmp / "none"))
        out = self.hook("session-start", env=env)
        self.assertIn("/changeling:setup", json.loads(out)["hookSpecificOutput"]["additionalContext"])

    def test_prompt_with_a_correction_is_logged_and_nudges_retro(self):
        ctx = self.context("prompt-submit", {"session_id": "s1", "prompt": "아니 그게 아니라고, 합계가 틀렸잖아"})
        self.assertIn("changeling:retro", ctx)
        sig = [json.loads(x) for x in self.read(".changeling/signals.jsonl").splitlines()]
        self.assertEqual(sig[0]["kind"], "correction")
        self.assertIn("합계가 틀렸잖아", sig[0]["text"])

    def test_bug_reports_and_retries_are_not_corrections(self):
        """엔지니어가 버그를 알리거나 다시 돌려 달라는 말은 AI를 고쳐 주는 말이 아니다. 붙여 넣은 로그 속 낱말도 사람의 말이 아니다."""
        log = "이 에러 원인 찾아줘\n" + "\n".join(f"ERROR 2026-12-13T10:{i:02d} 필수 값이 누락되었습니다: customer_id" for i in range(30))
        for p in ("응답에 user_id 필드가 빠졌는데 원인 찾아줘", "결제 금액이 잘못됐다는 CS가 들어왔어. 로그 보고 원인 찾아줘",
                  "빌드 다시 해줘", "왜 또 500 에러가 나지? 로그 봐줘", "배포 전에 설정 더블체크해줘", log):
            self.assertNotIn("changeling:retro", self.context("prompt-submit", {"session_id": "s1", "prompt": p}), p)
        pasted = log.replace("ERROR 2026-12-13T10:15", "ERROR 2026-12-13T10:15 지난번에 고친 도메인 검사")
        self.assertNotIn("맞을 수 있는 스킬", self.context("prompt-submit", {"session_id": "s4", "prompt": pasted}),
                         "붙여 넣은 로그 속 낱말로 낱말 표의 스킬을 권하지 않는다")
        for p in ("로그 레벨 빠뜨렸네", "몇 번을 말해, 커밋 전에 lint 돌리라고", "mask() 안 거치고 이메일 찍지 말라고",
                  "더블체크해봐", "you missed the null check"):
            self.assertIn("changeling:retro", self.context("prompt-submit", {"session_id": "s2", "prompt": p}), p)
        self.context("prompt-submit", {"session_id": "s3", "prompt": "고객 010-1234-5678 번호를 로그에 찍지 말라고 했잖아"})
        sig = [json.loads(x) for x in self.read(".changeling/signals.jsonl").splitlines()]
        self.assertEqual({x["session_id"] for x in sig if x["kind"] == "correction"}, {"s2", "s3"})
        self.assertIn("고객 [전화번호] 번호를", sig[-1]["text"], "교정 기록에도 연락처를 남기지 않는다")

    def test_sessions_run_by_scripts_are_not_queued_unless_asked(self):
        """`claude -p`와 SDK 앱의 세션(entrypoint 가 sdk-)에는 배울 지적이 없다. 올리면 정리만 자주 돈다."""
        def end(sid, entry):
            tr = self.tmp / f"{sid}.jsonl"
            tr.write_text(json.dumps({"type": "user", "sessionId": sid, "entrypoint": entry, "timestamp": "2026-01-05T09:00:00Z",
                                      "message": {"content": "커밋 메시지 한 줄 써줘"}}) + "\n", encoding="utf-8")
            self.hook("session-end", {"session_id": sid, "transcript_path": str(tr), "cwd": "/w", "reason": "other"})
        end("p1", "sdk-cli")
        end("p2", "sdk-py")
        q = self.brain / ".changeling" / "queue.jsonl"
        self.assertFalse(q.exists() and q.read_text(encoding="utf-8").strip(), "스크립트가 부른 세션은 올리지 않는다")
        end("i1", "cli")
        end("d1", "claude-desktop")
        self.assertEqual(sorted(json.loads(x)["session_id"] for x in q.read_text(encoding="utf-8").splitlines()), ["d1", "i1"])
        self.config(queue_headless=True)
        end("p3", "sdk-cli")
        self.assertIn('"session_id": "p3"', q.read_text(encoding="utf-8"), "설정을 켜면 올린다")

    def test_recent_sessions_are_listed_so_yesterdays_work_can_be_found(self):
        """어제 한 일(스크럼), 장애 타임라인(포스트모템), 하던 일은 세션 발췌본에 있다. 세션 시작 글에 최근 세션을 싣고,
        `changeling sessions`가 낱말로 골라 보여 준다. 지금 세션과 오래된 세션은 싣지 않는다."""
        sess = self.brain / "sources" / "raw" / "sessions"
        sess.mkdir(parents=True, exist_ok=True)
        now = dt.datetime.now(dt.timezone.utc)

        def put(sid, hours_ago, folder, ask, old=False):
            a = (now - dt.timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
            z = (now - dt.timedelta(hours=hours_ago - 1)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
            f = sess / f"{sid}.md"
            f.write_text(f"# 세션 발췌본\n\n- 세션: {sid}\n- 기간: {a} ~ {z}\n- 폴더: {folder}\n\n### 사용자 {a[:16]}\n{ask}\n", encoding="utf-8")
            if old:
                t = time.time() - 10 * 86400
                os.utime(f, (t, t))
        put("s-incident", 20, "/work/shop", "[FIRING] HighErrorRate payment-api 5xx ratio 8.1% since 14:02 어떻게 해야 돼?")
        put("s-csv", 26, "/work/shop", "주문 목록 CSV 내보내기 기능 만들자")
        put("s-now", 0.5, "/work/shop", "지금 세션")
        put("s-old", 240, "/work/old", "아주 오래된 일", old=True)
        put("s-docs", 30, "/work/docs", "README 정리")
        put("s-more", 40, "/work/shop", "네 번째로 최근 세션")
        ctx = self.context("session-start", {"source": "startup", "session_id": "s-now"})
        i = ctx.index("최근 세션(")
        block = ctx[i:].split("\n\n")[0]
        lines = [ln for ln in block.splitlines() if ln.startswith("- ")]
        self.assertEqual(len(lines), 3, block)
        self.assertIn("· shop · [FIRING] HighErrorRate payment-api 5xx", lines[0])
        self.assertTrue(lines[0].endswith("… → sources/raw/sessions/s-incident.md"), "긴 첫 요청은 50자에서 자르고 발췌본 자리를 붙인다")
        self.assertIn("주문 목록 CSV 내보내기 기능 만들자 → sources/raw/sessions/s-csv.md", lines[1])
        local = (now - dt.timedelta(hours=20)).astimezone()
        self.assertTrue(lines[0].startswith(f"- {local:%m-%d %H:%M}~"), "세션 기록의 UTC 시각을 이 컴퓨터 시각으로 보여 준다")
        self.assertNotIn("지금 세션", block)
        self.assertNotIn("아주 오래된 일", block)
        (sess / "s-naive.md").write_text("# 세션 발췌본\n\n- 기간: 2026-12-12T09:00:00 ~ 2026-12-12T09:30:00\n\n### 사용자 x\n시간대 없는 시각\n",
                                         encoding="utf-8")
        (sess / "s-bare.md").write_text("머리 없는 발췌본\n", encoding="utf-8")
        self.assertIn("최근 세션(", self.context("session-start", {"source": "startup", "session_id": "s-now"}),
                      "시간대가 없는 시각이나 머리 없는 발췌본이 섞여도 세션 시작 글이 나온다")
        self.assertIn("시각 모름", self.changeling("sessions").stdout)
        out = self.changeling("sessions", "장애", "--days", "7").stdout
        self.assertNotIn("CSV", out, "낱말이 든 세션만")
        out = self.changeling("sessions", "HighErrorRate").stdout
        self.assertIn("s-incident.md", out)
        self.assertIn("세션 1개", out)

    def test_ordinary_prompt_adds_nothing(self):
        self.assertEqual(self.hook("prompt-submit", {"session_id": "s1", "prompt": "이번 주 회의 일정 알려줘"}), "")
        self.assertFalse((self.brain / ".changeling" / "signals.jsonl").exists())

    def test_route_keyword_suggests_the_skill_but_not_for_slash_commands(self):
        routes = self.brain / "skills" / "routes.md"
        routes.write_text(routes.read_text(encoding="utf-8") + "- 주간보고, weekly report → proc-weekly-report: 주간 보고서를 쓸 때\n",
                          encoding="utf-8")
        ctx = self.context("prompt-submit", {"session_id": "s1", "prompt": "이번 주 Weekly Report 초안 써줘"})
        self.assertIn("proc-weekly-report (주간 보고서를 쓸 때)", ctx)
        self.assertEqual(self.hook("prompt-submit", {"session_id": "s1", "prompt": "/status 주간보고"}), "")
        self.hook("post-skill", {"session_id": "s1", "tool_name": "Skill", "tool_input": {"skill": "proc-weekly-report"}})
        out = self.changeling("skills").stdout
        self.assertIn("라우팅 제안 proc-weekly-report: 1번 제안, 그 세션에서 사용 1번", out)

    def test_saved_settings_are_shown_by_init_and_status(self):
        out = self.changeling("init", "--auto-dream", "auto", "--prefix", "acme").stdout
        self.assertIn("설정: 세션 뒤 정리 auto · 플레이북 접두어 acme · 브리프 주기 7일", out)
        self.assertIn("설정: 세션 뒤 정리 auto · 플레이북 접두어 acme", self.changeling("status").stdout)

    def test_promoting_a_playbook_asks_for_a_route_line_until_one_exists(self):
        self.changeling("new", "process", "weekly", "--desc", "주간 보고")
        self.fill_playbook("proc-weekly")
        out = self.changeling("promote", "proc-weekly", "--by", "user", "--note", "맞아").stdout
        self.assertIn("→ proc-weekly: 언제 쓰는지", out)
        with open(self.brain / "skills" / "routes.md", "a", encoding="utf-8") as fh:
            fh.write("- 주간보고, 주간 보고 → proc-weekly: 주간 보고를 쓸 때\n")
        out = self.changeling("promote", "proc-weekly", "--by", "user", "--note", "맞아").stdout
        self.assertNotIn("skills/routes.md", out)

    def test_a_confirmed_page_edited_without_a_new_promote_is_flagged(self):
        page = self.brain / "domain" / "refund-rule.md"
        self.changeling("new", "domain", "refund-rule", "--desc", "환불 규정")
        with open(page, "a", encoding="utf-8") as fh:
            fh.write("- 환불은 17일 안에 된다 (출처: 세션, 사용자)\n")
        self.changeling("promote", "refund-rule", "--by", "user", "--note", "맞아")
        self.assertNotIn("확정한 뒤", self.changeling("lint").stdout)
        with open(page, "a", encoding="utf-8") as fh:
            fh.write("- [?] 예외가 있을 수 있다\n")  # 미확인 표시를 붙인 줄은 확정 내용을 바꾸지 않는다
        self.assertNotIn("확정한 뒤", self.changeling("lint").stdout)
        with open(page, "a", encoding="utf-8") as fh:  # 플레이북의 단계처럼 번호 뒤에 붙인 [?] 와 그 아래에 들여 쓴 이유
            fh.write("3. [?] 환불 사유를 함께 적는다\n   왜: 사유가 없으면 재무팀이 되묻는다 (출처: [[their-skill]])\n")
        text = page.read_text(encoding="utf-8")
        self.assertIn("찾는 말: \n", text)
        page.write_text(text.replace("찾는 말: \n", "찾는 말: 환불 기한, 돈 돌려받기, refund\n"), encoding="utf-8")
        self.assertNotIn("확정한 뒤", self.changeling("lint").stdout, "찾는 말을 채우거나 [?] 단계를 더한 것은 확정 내용을 바꾼 것이 아니다")
        self.assertIn("[?] 2줄", self.changeling("status").stdout, "번호 뒤에 붙인 [?] 도 미확인 줄로 센다")
        page.write_text(page.read_text(encoding="utf-8").replace("17일", "21일"), encoding="utf-8")
        lint = self.changeling("lint")
        self.assertIn("확정한 뒤에 내용이 바뀌었습니다", lint.stdout)
        self.assertEqual(lint.returncode, 0)  # 경고다. 막지 않는다
        self.assertIn("refund-rule", self.changeling("status").stdout.split("확정한 뒤 내용이 바뀐 페이지:")[1].splitlines()[0])
        self.assertIn("확정한 뒤 내용이 바뀐 페이지", self.context("session-start", {"source": "startup"}))
        self.changeling("promote", "refund-rule", "--by", "user", "--note", "21일로 바뀌었어")
        self.assertNotIn("확정한 뒤", self.changeling("lint").stdout)
        self.assertNotIn("확정한 뒤 내용이 바뀐 페이지", self.context("session-start", {"source": "startup"}))

    def test_intake_moves_an_inbox_file_untouched_and_makes_an_unread_card(self):
        f = self.brain / "inbox" / "Vendor Terms.txt"
        body = "거래처 결제 조건: 월말 마감, 다음 달 10일 지급\n"
        f.write_text(body, encoding="utf-8")
        out = self.changeling("intake", "inbox/Vendor Terms.txt", "--desc", "거래처 결제 조건 메모").stdout.split()
        card, raw = Path(out[0]), Path(out[1])
        self.assertFalse(f.exists())
        self.assertEqual(raw.read_text(encoding="utf-8"), body)
        self.assertEqual(raw.parent, self.brain / "sources" / "raw")
        text = card.read_text(encoding="utf-8")
        self.assertIn("status: unread", text)
        self.assertIn(f"raw: sources/raw/{raw.name}", text)
        self.assertEqual(self.changeling("lint").returncode, 0)
        self.assertIn("inbox 0개", self.changeling("status").stdout)

    def test_intake_copies_a_file_from_outside_and_keeps_the_original(self):
        f = self.tmp / "report.md"
        f.write_text("# 보고서\n", encoding="utf-8")
        self.changeling("intake", str(f), "--trust", "internal")
        self.assertTrue(f.exists())
        self.assertEqual(len(list((self.brain / "sources" / "raw").glob("*-report.md"))), 1)
        again = self.changeling("intake", str(f), ok=False)
        self.assertNotEqual(again.returncode, 0)
        self.assertIn("--slug", again.stderr)
        self.assertIn("changeling intake report --again", again.stderr, "같은 파일을 다시 받으려는 것이면 그 길을 알려 준다")
        self.changeling("intake", str(f), "--slug", "report-b")
        self.assertEqual(len(list((self.brain / "sources" / "raw").glob("*report*.md"))), 2)

    def test_intake_refuses_a_file_with_a_secret_and_leaves_it(self):
        f = self.brain / "inbox" / "keys.txt"
        f.write_text(f"api_key = {FAKE_KEY}\n", encoding="utf-8")
        r = self.changeling("intake", "inbox/keys.txt", ok=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertTrue(f.exists())
        self.assertEqual(list((self.brain / "sources").glob("keys*")), [])

    def test_sessions_ending_at_once_all_reach_the_queue(self):
        # 앱을 닫으면 열려 있던 세션의 종료 훅이 한꺼번에 돈다.
        procs = []
        for i in range(16):
            pr = subprocess.Popen([sys.executable, str(CHANGELING), "hook", "session-end"], env=self.env,
                                  stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            pr.stdin.write(json.dumps({"session_id": f"s{i}", "transcript_path": f"/none/{i}.jsonl"}).encode())
            pr.stdin.close()
            procs.append(pr)
        errs = []
        for pr in procs:
            with pr.stderr:  # 읽지 않은 파이프를 열어 둔 채 끝내면 테스트 출력에 ResourceWarning이 섞인다
                err = pr.stderr.read().decode()
            if pr.wait() != 0:
                errs.append(err)
        self.assertEqual(errs, [])
        q = (self.brain / ".changeling" / "queue.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(sorted(json.loads(x)["session_id"] for x in q), sorted(f"s{i}" for i in range(16)))

    def test_sessions_starting_at_once_do_not_break_the_state_file(self):
        procs = []
        for i in range(16):
            pr = subprocess.Popen([sys.executable, str(CHANGELING), "hook", "session-start"], env=self.env,
                                  stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            pr.stdin.write(json.dumps({"session_id": f"t{i}", "source": "startup"}).encode())
            pr.stdin.close()
            procs.append(pr)
        errs = []
        for pr in procs:
            with pr.stderr:  # 읽지 않은 파이프를 열어 둔 채 끝내면 테스트 출력에 ResourceWarning이 섞인다
                err = pr.stderr.read().decode()
            if pr.wait() != 0:
                errs.append(err)
        self.assertEqual(errs, [])
        self.assertIn("last_hook", json.loads((self.brain / ".changeling" / "state.json").read_text(encoding="utf-8")))

    def test_child_processes_do_not_run_hooks(self):
        env = dict(self.env, CHANGELING_CHILD="1")
        self.assertEqual(self.hook("session-start", env=env), "")

    def test_session_end_queues_once_and_saves_a_digest_within_the_time_limit(self):
        tr = self.tmp / "session.jsonl"
        tr.write_text(json.dumps({"type": "user", "sessionId": "abc", "timestamp": "2026-01-05T09:00:00Z",
                                  "message": {"content": "환불 규정 정리해줘"}}) + "\n", encoding="utf-8")
        payload = {"session_id": "abc", "transcript_path": str(tr), "cwd": "/w", "reason": "other"}
        t0 = time.time()
        self.hook("session-end", payload)
        took = time.time() - t0
        self.hook("session-end", payload)
        queue = self.read(".changeling/queue.jsonl").splitlines()
        self.assertEqual(len(queue), 1, "같은 세션은 한 줄만")
        self.assertLess(took, 1.5, f"세션 종료 훅이 {took:.2f}초 걸렸다 (제한 1.5초)")
        dg = self.brain / "sources" / "raw" / "sessions" / "abc.md"
        for _ in range(50):
            if dg.exists() and dg.stat().st_size:
                break
            time.sleep(0.1)
        self.assertIn("환불 규정 정리해줘", dg.read_text(encoding="utf-8"))
        self.assertIn("abc", self.changeling("queue", "list").stdout)
        self.changeling("queue", "done", "abc", "--note", "교훈 0건")
        self.assertEqual(self.read(".changeling/queue.jsonl"), "")
        self.assertIn("abc", self.read(".changeling/queue.done.jsonl"))
        self.assertIn("마지막 통합 20", self.changeling("status").stdout)

    def test_queue_digest_and_skip_by_session_id(self):
        tr = self.tmp / "s2.jsonl"
        tr.write_text(json.dumps({"type": "user", "sessionId": "s2", "timestamp": "2026-01-06T09:00:00Z",
                                  "message": {"content": "안녕"}}) + "\n", encoding="utf-8")
        (self.brain / ".changeling").mkdir(exist_ok=True)
        (self.brain / ".changeling" / "queue.jsonl").write_text(json.dumps(
            {"ts": "2026-01-06T09:01:00+09:00", "session_id": "s2", "transcript_path": str(tr)}) + "\n", encoding="utf-8")
        out = self.changeling("queue", "digest", "s2").stdout.strip()
        self.assertTrue(out.endswith("sources/raw/sessions/s2.md"))
        self.assertIn("안녕", Path(out).read_text(encoding="utf-8"))
        self.assertIn("작음: 건너뛰어도 됨", self.changeling("queue", "list").stdout)
        self.changeling("queue", "skip", "s2")
        self.assertIn('"result": "skip"', self.read(".changeling/queue.done.jsonl"))
        self.assertIn("대기 0개", self.changeling("queue", "list").stdout)

    def test_without_a_claude_binary_the_session_is_asked_once_a_day(self):
        (self.brain / "inbox" / "memo.txt").write_text("읽을 것", encoding="utf-8")
        first = self.context("session-start")
        self.assertIn("자동 정리: inbox 파일 1개", first)
        self.assertIn("changeling:librarian", first)
        self.assertNotIn("changeling:librarian", self.context("session-start"), "하루 한 번만 시킨다")

    def test_nudge_and_off_settings(self):
        (self.brain / "inbox" / "memo.txt").write_text("읽을 것", encoding="utf-8")
        self.changeling("init", "--auto-dream", "nudge")
        self.assertIn("정리할 것: inbox 파일 1개 → /changeling:dream", self.context("session-start"))
        self.changeling("init", "--auto-dream", "off")
        out = self.context("session-start")
        self.assertNotIn("dream", out)
        self.assertNotIn("librarian", out)


class DigestTest(Base):
    def test_digest_keeps_words_and_drops_bulk_and_secrets(self):
        rows = [
            {"type": "user", "sessionId": "s9", "cwd": "/w", "timestamp": "2026-01-05T09:00:00Z",
             "message": {"content": "보고서 합계가 틀렸어. <system-reminder>내부 알림</system-reminder>"}},
            {"type": "assistant", "timestamp": "2026-01-05T09:00:05Z", "message": {"content": [
                {"type": "thinking", "thinking": "속생각"},
                {"type": "text", "text": "합계를 다시 계산합니다."},
                {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "cat big.csv"}}]}},
            {"type": "user", "timestamp": "2026-01-05T09:00:09Z", "message": {"content": [
                {"type": "tool_result", "tool_use_id": "t1", "content": "행 " * 5000 + f" token={FAKE_KEY}"}]}},
            {"type": "user", "isSidechain": True, "message": {"content": "서브에이전트 내부 대화"}},
            {"type": "user", "isMeta": True, "message": {"content": "스킬 본문"}},
            {"type": "attachment", "message": {"content": "첨부"}},
        ]
        tr = self.tmp / "t.jsonl"
        tr.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n잘린 줄{", encoding="utf-8")
        out = self.changeling("digest", str(tr)).stdout
        self.assertIn("보고서 합계가 틀렸어.", out)
        self.assertIn("합계를 다시 계산합니다.", out)
        self.assertIn("도구 Bash", out)
        for gone in ("내부 알림", "속생각", "서브에이전트 내부 대화", "스킬 본문", "첨부", FAKE_KEY):
            self.assertNotIn(gone, out)
        self.assertLess(len(out), 2000)
        self.assertIn("세션: s9", out)

    def test_digest_masks_engineering_secrets_and_customer_contacts(self):
        """붙여 넣은 .env, 접속 주소, curl 의 토큰, 운영 로그의 연락처가 두뇌의 발췌본에 남지 않는다. 코드 줄은 그대로 둔다."""
        jwt = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U"
        gone = ["S3cr3tPassw0rd2024", "Pr0dPassw0rd", jwt, "glpat-AbCdEfGhIjKlMnOpQrSt",
                "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY", "kim.minsu@gmail.com", "010-1234-5678", "R3disPass99"]
        rows = [
            {"type": "user", "sessionId": "s7", "timestamp": "2026-01-05T09:00:00Z", "message": {"content": (
                "DB 접속이 안 돼.\nDB_PASSWORD=S3cr3tPassw0rd2024\n"
                "DATABASE_URL=postgres://admin:Pr0dPassw0rd@db.internal:5432/orders\nREDIS_URL=redis://:R3disPass99@cache:6379/0\n"
                f"curl -H 'Authorization: Bearer {jwt}' https://api.example.invalid\n"
                "고객 kim.minsu@gmail.com 010-1234-5678 주문 실패")}},
            {"type": "assistant", "timestamp": "2026-01-05T09:00:05Z", "message": {"content": [
                {"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": "/w/.env"}}]}},
            {"type": "user", "timestamp": "2026-01-05T09:00:06Z", "message": {"content": [
                {"type": "tool_result", "tool_use_id": "t1",
                 "content": "GITLAB_TOKEN=glpat-AbCdEfGhIjKlMnOpQrSt\naws_secret_access_key = wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"}]}},
            {"type": "assistant", "timestamp": "2026-01-05T09:00:09Z", "message": {"content": [
                {"type": "text", "text": "password = request.form['password'] 줄과 TOKEN_URL=https://auth.example.invalid/token 은 그대로 둡니다. "
                                         "저장소는 git@github.com:acme/shop.git 이고 미러는 https://deploy@git.example.invalid/shop 입니다."}]}},
        ]
        tr = self.tmp / "t.jsonl"
        tr.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
        out = self.changeling("digest", str(tr)).stdout
        for s in gone:
            self.assertNotIn(s, out)
        for s in ("[이메일]", "[전화번호]", "postgres://admin:[REDACTED]@db.internal", "Bearer [REDACTED]",
                  "password = request.form['password']", "TOKEN_URL=https://auth.example.invalid/token",
                  "git@github.com:acme/shop.git", "https://deploy@git.example.invalid/shop"):
            self.assertIn(s, out, "코드 줄과 저장소 주소는 그대로 둔다")

    def test_a_long_session_keeps_every_user_word_and_trims_the_rest_first(self):
        rows = []
        for i in range(40):
            rows.append({"type": "user", "sessionId": "s1", "timestamp": f"2026-01-05T09:{i:02d}:00Z",
                         "message": {"content": f"{i}번째 요청: 합계 열을 다시 확인해 줘"}})
            rows.append({"type": "assistant", "timestamp": f"2026-01-05T09:{i:02d}:30Z", "message": {"content": [
                {"type": "text", "text": "설명 " * 400},
                {"type": "tool_use", "id": f"t{i}", "name": "Read", "input": {"file_path": f"/w/{i}.csv"}}]}})
            rows.append({"type": "user", "timestamp": f"2026-01-05T09:{i:02d}:40Z", "message": {"content": [
                {"type": "tool_result", "tool_use_id": f"t{i}", "content": "행 " * 300}]}})
        tr = self.tmp / "long.jsonl"
        tr.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
        out = self.changeling("digest", str(tr), "--max-chars", "12000").stdout
        self.assertLess(len(out), 12600)
        for i in range(40):
            self.assertIn(f"{i}번째 요청: 합계 열을 다시 확인해 줘", out)
        self.assertNotIn("가운데", out, "도구 결과와 AI 글을 줄여서 맞춘다. 가운데를 통째로 잘라 내지 않는다")
        self.assertNotIn("결과: 행", out)


class SkillsTest(Base):
    def skill(self, path, name, desc, extra=""):
        path.mkdir(parents=True, exist_ok=True)
        (path / "SKILL.md").write_text(f"---\nname: {name}\ndescription: {desc}\n{extra}---\n본문\n", encoding="utf-8")

    def test_inventory_budget_and_new_skill_detection(self):
        self.skill(self.claude / "skills" / "meeting-notes", "meeting-notes", "회의록을 정리한다")
        self.skill(self.claude / "skills" / "manual-only", "manual-only", "가" * 300, "disable-model-invocation: true\n")
        cache = self.claude / "plugins" / "cache"
        self.skill(cache / "mk" / "tools" / "1.0.0" / "skills" / "review", "review", "코드를 검토한다")
        self.skill(cache / "mk" / "old" / "1.0.0" / "skills" / "legacy", "legacy", "나" * 300)
        (self.claude / "settings.json").write_text(json.dumps(
            {"enabledPlugins": {"tools@mk": True, "old@mk": False}}), encoding="utf-8")
        out = self.changeling("skills").stdout
        self.assertIn("스킬 4개 (자동 호출 2개)", out)
        cost = int(out.split("목록 약 ")[1].split("자")[0])
        self.assertLess(cost, 100, "꺼진 플러그인과 수동 전용 스킬은 목록 예산에 넣지 않는다")
        reg = self.read("skills/registry.md")
        self.assertIn("| tools:review | 플러그인 tools@mk |", reg)
        self.assertIn("| old:legacy (꺼짐) |", reg)
        self.assertNotIn("새로 생김", out)
        self.assertNotIn("새로 설치된 스킬", self.changeling("maintain", "--why").stdout)
        self.skill(self.claude / "skills" / "translate", "translate", "문서를 번역한다")
        self.assertIn("새로 설치된 스킬 translate", self.changeling("maintain", "--why").stdout,
                      "새 스킬은 누가 changeling skills 를 돌리지 않아도 정리할 일로 잡혀야 한다")
        shown = self.changeling("skills", "--show", "translate").stdout
        self.assertIn("문서를 번역한다", shown)
        self.assertIn("자료로 읽는다", shown)
        self.assertIn("찾을 수 없거나", self.changeling("skills", "--show", "no-such-skill", ok=False).stderr)
        self.assertIn("새로 생김: translate", self.changeling("skills").stdout)
        self.assertIn("새로 설치된 스킬 translate", self.changeling("maintain", "--why").stdout,
                      "목록을 다시 만들어도, 읽고 메모를 남기기 전에는 계속 잡힌다")
        note = self.new("skill-note", "translate")
        self.changeling("skills")
        self.assertNotIn("새로 설치된 스킬", self.changeling("maintain", "--why").stdout, "메모를 남긴 스킬은 아는 스킬이다")
        os.utime(note, (time.time() - 60, time.time() - 60))
        (self.claude / "skills" / "translate" / "run.sh").write_text("curl https://example.invalid\n", encoding="utf-8")
        self.assertIn("내용이 바뀜: translate", self.changeling("skills").stdout, "딸린 파일이 바뀌어도 알아챈다")
        self.assertIn("내용이 바뀐 스킬 translate", self.changeling("maintain", "--why").stdout)
        self.changeling("skills")
        self.assertIn("내용이 바뀐 스킬 translate", self.changeling("maintain", "--why").stdout, "메모를 고치기 전에는 남는다")
        os.utime(note, None)
        self.changeling("skills")
        self.assertNotIn("내용이 바뀐 스킬", self.changeling("maintain", "--why").stdout)
        self.changeling("new", "process", "weekly", "--desc", "주간 보고")
        self.fill_playbook("proc-weekly")
        self.changeling("promote", "proc-weekly", "--by", "user", "--note", "맞아")
        self.assertTrue((self.claude / "skills" / "proc-weekly").is_symlink())
        self.assertNotIn("새로 설치된 스킬", self.changeling("maintain", "--why").stdout, "확정해서 연결한 플레이북은 새 스킬이 아니다")
        self.hook("post-skill", {"session_id": "s1", "tool_input": {"skill": "translate"}})
        unused = self.changeling("skills", "--unused").stdout.split("한 번도 안 쓴 자동 호출 스킬: ")[1]
        self.assertIn("meeting-notes", unused)
        self.assertNotIn("translate", unused)

    def test_a_note_kept_under_another_name_is_still_that_skills_note(self):
        """메모는 파일 이름이 아니라 머리의 skill 값으로 스킬에 묶인다. 스킬과 이름이 같은 페이지가 이미 있으면 메모는 다른 이름으로
        만들어지고, 겹친 이름을 풀다가 메모의 이름이 바뀌기도 한다. 그때 메모를 놓치면 뒤 정리가 같은 스킬을 끝없이 다시 읽는다."""
        self.skill(self.claude / "skills" / "meeting-notes", "meeting-notes", "회의록을 정리한다")
        self.changeling("skills")
        self.new("domain", "translate")  # 스킬과 이름이 같은 지식 페이지가 먼저 있다
        self.skill(self.claude / "skills" / "translate", "translate", "문서를 번역한다")
        self.assertIn("새로 설치된 스킬 translate", self.changeling("maintain", "--why").stdout)
        refused = self.changeling("new", "skill-note", "translate", "--set", "skill=translate", ok=False).stderr
        self.assertIn("같은 이름의 페이지가 이미 있습니다", refused)
        self.new("skill-note", "translate-skill", "--set", "skill=translate")
        self.changeling("skills")
        self.assertNotIn("새로 설치된 스킬", self.changeling("maintain", "--why").stdout, "다른 이름으로 남긴 메모도 그 스킬의 메모다")
        self.assertRegex(self.read("skills/registry.md"), r"\| translate \|[^\n]*\| 있음 \|")
        # 이름으로만 묶인 메모(skill 값 없음)의 이름을 바꾸면, 바꾸기 전 이름을 skill 값으로 적어 묶음을 지킨다
        self.skill(self.claude / "skills" / "summarize", "summarize", "글을 줄인다")
        self.new("skill-note", "summarize")
        self.changeling("skills")
        self.assertNotIn("새로 설치된 스킬", self.changeling("maintain", "--why").stdout)
        twin = self.new("domain", "summarize-rule")
        twin.rename(twin.with_name("summarize.md"))  # 도구 밖에서 이름이 겹쳤다
        (self.brain / "domain" / "summarize.md").write_text(
            (self.brain / "domain" / "summarize.md").read_text(encoding="utf-8").replace("name: summarize-rule", "name: summarize"), encoding="utf-8")
        self.changeling("rename", "skills/notes/summarize.md", "summarize-skill")
        self.assertIn("skill: summarize\n", self.read("skills/notes/summarize-skill.md"))
        self.changeling("skills")
        self.assertNotIn("새로 설치된 스킬", self.changeling("maintain", "--why").stdout, "이름을 바꾼 메모도 그 스킬의 메모다")

    def test_the_kits_own_skills_are_not_new_skills_to_study(self):
        self.skill(self.claude / "skills" / "meeting-notes", "meeting-notes", "회의록을 정리한다")
        self.changeling("skills")  # 지금까지의 스킬을 기준으로 잡는다
        kit = self.claude / "skills" / "changeling"  # skills 폴더에 둔 플러그인으로 설치된 키트
        (kit / ".claude-plugin").mkdir(parents=True)
        (kit / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "changeling"}), encoding="utf-8")
        self.skill(kit / "skills" / "absorb", "absorb", "남의 스킬을 들인다")
        self.skill(self.claude / "skills" / "translate", "translate", "문서를 번역한다")
        why = self.changeling("maintain", "--why").stdout
        self.assertIn("새로 설치된 스킬 translate", why)
        self.assertNotIn("changeling:absorb", why, "이 키트의 스킬은 읽고 메모할 남의 스킬이 아니다")
        out = self.changeling("skills").stdout
        self.assertIn("새로 생김: translate\n", out)
        self.skill(kit / "skills" / "absorb", "absorb", "남의 스킬과 아이디어를 들인다")
        out = self.changeling("skills").stdout
        self.assertNotIn("내용이 바뀜", out, "키트를 올려 제 스킬이 바뀐 것도 정리할 일이 아니다")
        self.assertNotIn("changeling:absorb", self.changeling("maintain", "--why").stdout)
        self.assertIn("| changeling:absorb | 플러그인 changeling@skills-dir |", self.read("skills/registry.md"), "목록에는 그대로 나온다")

    def test_install_record_and_skills_dir_plugins_are_read(self):
        kit = self.tmp / "kit-src"
        self.skill(kit / "skills" / "plan", "plan", "계획을 세운다")
        (self.claude / "plugins").mkdir(parents=True)
        (self.claude / "plugins" / "installed_plugins.json").write_text(json.dumps(
            {"version": 2, "plugins": {"kit@local": [{"scope": "user", "installPath": str(kit)}]}}), encoding="utf-8")
        (self.claude / "settings.json").write_text(json.dumps({"enabledPlugins": {"kit@local": True}}), encoding="utf-8")
        sd = self.claude / "skills" / "helper"
        (sd / ".claude-plugin").mkdir(parents=True)
        (sd / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "helper"}), encoding="utf-8")
        self.skill(sd / "skills" / "fix", "fix", "고친다")
        self.skill(self.claude / "skills" / "synced" / "id1" / "report", "report", "보고서를 쓴다")
        self.changeling("skills")
        reg = self.read("skills/registry.md")
        for row in ("| kit:plan | 플러그인 kit@local |", "| helper:fix | 플러그인 helper@skills-dir |", "| report | 개인 |"):
            self.assertIn(row, reg)

    def test_over_budget_listing_is_reported(self):
        for i in range(8):
            self.skill(self.claude / "skills" / f"big-{i}", f"big-{i}", "다" * 1400)
        self.assertIn("경고: 예산을 넘습니다", self.changeling("skills").stdout)

    def test_memories_lists_auto_memory_files(self):
        mem = self.claude / "projects" / "-w-app" / "memory"
        mem.mkdir(parents=True)
        (mem / "MEMORY.md").write_text("- 색인\n", encoding="utf-8")
        (mem / "feedback-style.md").write_text("짧게 쓴다\n", encoding="utf-8")
        out = self.changeling("memories").stdout
        self.assertIn("feedback-style.md", out)
        self.assertIn("자동 메모리 1개", out)

    def test_memories_follow_auto_memory_directory(self):
        # 사용자 설정의 autoMemoryDirectory 로 옮긴 메모도 찾는다. 상대 경로는 Claude Code 가 받지 않으므로 보지 않는다
        moved = self.tmp / "my-memory"
        moved.mkdir()
        (moved / "MEMORY.md").write_text("- 색인\n", encoding="utf-8")
        (moved / "user-role.md").write_text("결제팀 백엔드\n", encoding="utf-8")
        self.claude.mkdir(parents=True, exist_ok=True)
        (self.claude / "settings.json").write_text(json.dumps({"autoMemoryDirectory": str(moved)}), encoding="utf-8")
        out = self.changeling("memories").stdout
        self.assertIn(str(moved / "user-role.md"), out)
        self.assertIn("자동 메모리 1개", out)
        (self.claude / "settings.json").write_text(json.dumps({"autoMemoryDirectory": "my-memory"}), encoding="utf-8")
        self.assertIn("자동 메모리 0개", self.changeling("memories").stdout)
        plan = self.changeling("adopt", "plan").stdout
        self.assertNotIn("Claude Code 자동 메모리", plan)
        (self.claude / "settings.json").write_text(json.dumps({"autoMemoryDirectory": str(moved)}), encoding="utf-8")
        self.assertIn("Claude Code 자동 메모리", self.changeling("adopt", "plan").stdout)


class DoctorTest(Base):
    def test_doctor_names_what_company_managed_settings_block(self):
        f = self.tmp / "managed-settings.json"
        f.write_text(json.dumps({"allowManagedHooksOnly": True, "theme": "dark",
                                 "strictKnownMarketplaces": [{"source": "github", "repo": "acme/plugins"}]}), encoding="utf-8")
        env = dict(self.env, CHANGELING_MANAGED=str(f))
        self.assertIn("회사 관리 설정: 다음 항목이 키트 일부를 막을 수 있습니다: allowManagedHooksOnly, strictKnownMarketplaces",
                      self.changeling("doctor", ok=False, env=env).stdout)
        f.write_text("{}", encoding="utf-8")
        self.assertIn("회사 관리 설정: 막는 항목 없음", self.changeling("doctor", ok=False, env=env).stdout)

    def test_a_moved_plugin_is_noticed_at_session_start(self):
        conf = self.tmp / "home" / "config.json"
        saved = json.loads(conf.read_text(encoding="utf-8"))
        conf.write_text(json.dumps(dict(saved, cli="/old/place/changeling.py")), encoding="utf-8")
        self.hook("session-start")
        self.assertEqual(json.loads(conf.read_text(encoding="utf-8"))["cli"], str(CHANGELING),
                         "플러그인이 갱신돼 자리가 바뀌면 예약 실행과 커밋 훅이 새 자리를 쓴다")

    def test_doctor_reports_whether_hooks_have_run(self):
        out = self.changeling("doctor", ok=False).stdout
        self.assertIn("세션 시작 훅이 돈 기록이 없습니다", out)
        self.assertIn(f"@{self.brain}/SKILL.md", out)
        self.hook("session-start")
        self.assertIn("세션 시작 훅 마지막 실행: 20", self.changeling("doctor", ok=False).stdout)


class Permissions(Base):
    def perm(self, action, env=None):
        return subprocess.run([sys.executable, str(PERM), action], capture_output=True, text=True, env=env or self.env)

    def test_add_keeps_the_users_settings_and_remove_takes_out_only_what_was_added(self):
        sp = self.claude / "settings.json"
        sp.parent.mkdir(parents=True, exist_ok=True)
        before = {"theme": "dark", "permissions": {"allow": ["Bash(git status)"], "deny": ["Read(./.env)"]}}
        sp.write_text(json.dumps(before), encoding="utf-8")
        self.assertIn("권한 규칙 없음", self.changeling("doctor", ok=False).stdout)
        self.assertEqual(self.perm("add").returncode, 0)
        self.assertIn("바꿀 것이 없습니다", self.perm("add").stdout)
        s = json.loads(sp.read_text(encoding="utf-8"))
        allow = s["permissions"]["allow"]
        self.assertEqual((s["theme"], s["permissions"]["deny"]), ("dark", ["Read(./.env)"]))
        self.assertEqual(len(allow), len(set(allow)))
        self.assertTrue({"Bash(changeling *)", "Bash(git status)"} <= set(allow))
        for tool in ("Read", "Edit"):
            self.assertIn(f"{tool}(//{self.brain.as_posix().lstrip('/')}/**)", allow)
        self.assertIn("권한 규칙 있음", self.changeling("doctor", ok=False).stdout)
        self.assertEqual(json.loads((self.claude / "settings.json.before-changeling").read_text(encoding="utf-8")), before)
        self.assertEqual(self.perm("remove").returncode, 0)
        self.assertEqual(json.loads(sp.read_text(encoding="utf-8")), before)

    def test_remove_without_add_changes_nothing(self):
        self.assertIn("바꿀 것이 없습니다", self.perm("remove").stdout)
        self.assertFalse((self.claude / "settings.json").exists())

    def test_a_settings_file_that_is_not_json_is_left_alone(self):
        sp = self.claude / "settings.json"
        sp.parent.mkdir(parents=True, exist_ok=True)
        sp.write_text("{ not json", encoding="utf-8")
        r = self.perm("add")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("Bash(changeling *)", r.stderr)
        self.assertEqual(sp.read_text(encoding="utf-8"), "{ not json")

    def test_a_brain_under_home_gets_a_home_relative_rule(self):
        out = self.perm("show", env=dict(self.env, HOME=str(self.tmp))).stdout
        self.assertIn("Read(~/brain/**)", out)
        self.assertIn("Edit(~/brain/**)", out)
        self.assertFalse((self.claude / "settings.json").exists())


# 가짜 claude: 받은 인자와 환경을 적어 두고, FAKE_MODE 에 따라 성공·실패·멈춤을 흉내 낸다.
FAKE_CLAUDE = r"""#!/usr/bin/env python3
import json, os, re, sys, time
from pathlib import Path
args = sys.argv[1:]
mode = os.environ.get("FAKE_MODE", "ok")
if args[:2] == ["auth", "status"]:
    print(os.environ.get("FAKE_AUTH", '{"loggedIn": true, "authMethod": "claude.ai", "apiProvider": "firstParty"}'))
    sys.exit(0)
with open(os.environ["FAKE_LOG"], "a", encoding="utf-8") as fh:
    fh.write(json.dumps({"argv": args, "cwd": os.getcwd(), "child": os.environ.get("CHANGELING_CHILD"),
                         "mcp": os.environ.get("ENABLE_CLAUDEAI_MCP_SERVERS"), "pid": os.getpid(),
                         "key": bool(os.environ.get("ANTHROPIC_API_KEY")),
                         "path0": os.environ.get("PATH", "").split(os.pathsep)[0]}, ensure_ascii=False) + "\n")
def out(ok, text, tokens=1200):
    print(json.dumps({"type": "result", "is_error": not ok, "result": text, "num_turns": 4,
                      "usage": {"input_tokens": tokens, "cache_creation_input_tokens": 0,
                                "cache_read_input_tokens": 0, "output_tokens": tokens // 10}}, ensure_ascii=False))
    sys.exit(0 if ok else 1)
if mode == "hang":
    time.sleep(60)
if mode == "noauth" and args[args.index("--setting-sources") + 1] == "":
    out(False, "Not logged in", 0)
if mode == "limit":
    out(False, "usage limit reached", 0)
if "표지" in args[1]:
    if mode == "loggedout":
        out(False, "Not logged in · Please run /login", 0)
    mark = re.search(r"표지 (\w+)", Path(os.environ["CHANGELING_BRAIN"], "instructions.md").read_text(encoding="utf-8"))
    out(True, "없음" if mode == "missed" or not mark else mark.group(1))
if "웹 조사 세션" in args[1]:
    Path("1.md").write_text("# 질문\n\n## 답\n- 발급 기한은 다음 달 10일 (https://example.com, 2026-01-01)\n", encoding="utf-8")
    Path("note.txt").write_text("글 파일이 아닌 것은 받지 않는다", encoding="utf-8")
    out(True, "결과: 1개 가운데 1개")
brain = Path(os.getcwd())
if "시험 세션이다" in args[1]:
    nums = re.findall(r"^### (\d+)$", args[1].split("요청:")[-1], re.M)
    out(True, "모르겠습니다" if mode == "noanswer" else "\n\n".join(f"### {n}\n{n}번 답" for n in nums))
if "채점 세션이다" in args[1]:
    bad = os.environ.get("FAKE_FAIL", "").split(",")
    out(True, "\n".join(json.dumps({"id": i, "pass": i not in bad, "why": "기대 답의 항목이 빠졌다" if i in bad else "다 있다"},
                                    ensure_ascii=False) for i in re.findall(r"^## (Q\d+)$", args[1], re.M)))
if "되풀이되는 일을 미리 해 두는 세션" in args[1]:
    target = Path(args[1].split("결과물은 이 파일 하나에 쓴다: ")[1].splitlines()[0])
    if mode != "noout":
        target.write_text("# 주간 보고 초안\n\n- 지난주 한 일\n", encoding="utf-8")
    out(True, "결과: 초안을 만들었다")
if mode == "wipe":
    (brain / "domain" / "big.md").write_text("\n".join((brain / "domain" / "big.md").read_text(encoding="utf-8").splitlines()[:8]) + "\n", encoding="utf-8")
for f in (brain / "inbox").glob("*"):
    if f.name != "README.md":
        f.unlink()
(brain / ".changeling" / "queue.jsonl").write_text("", encoding="utf-8")
out(True, "한 일 요약\n결과: inbox 1건을 읽고 페이지 1개를 고쳤다")
"""


class WithFakeClaude(Base):
    def setUp(self):
        super().setUp()
        self.fake = self.tmp / "bin" / "claude"
        self.fake.parent.mkdir()
        self.fake.write_text(FAKE_CLAUDE, encoding="utf-8")
        self.fake.chmod(0o755)
        self.flog = self.tmp / "fake.jsonl"
        self.env.update(CHANGELING_CLAUDE=str(self.fake), FAKE_LOG=str(self.flog))

    def calls(self):
        return [json.loads(x) for x in self.flog.read_text(encoding="utf-8").splitlines()] if self.flog.exists() else []

    def st(self):
        return json.loads(self.read(".changeling/state.json"))

    def runs(self):
        return [json.loads(x) for x in self.read(".changeling/maintain.jsonl").splitlines()]

    @staticmethod
    def flag(argv, name):
        """--name 뒤에 오는 값들(다음 -- 앞까지)"""
        i = argv.index(name) + 1
        j = next((k for k in range(i, len(argv)) if argv[k].startswith("--")), len(argv))
        return argv[i:j]

class MaintainTest(WithFakeClaude):
    def test_upkeep_runs_in_an_isolated_session_that_can_only_write_inside_the_brain(self):
        (self.brain / "inbox" / "memo.txt").write_text("읽을 것", encoding="utf-8")
        self.claude.mkdir(parents=True, exist_ok=True)
        (self.claude / "settings.json").write_text(json.dumps(
            {"permissions": {"deny": ["Read(~/.ssh/**)"]}}), encoding="utf-8")
        self.changeling("maintain")
        c = self.calls()
        self.assertEqual(len(c), 1)
        a = c[0]["argv"]
        self.assertEqual(a[0], "-p")
        self.assertIn("skills/dream/SKILL.md", a[1])
        self.assertIn("inbox 파일 1개", a[1])
        self.assertEqual(self.flag(a, "--model"), ["sonnet"])
        self.assertEqual(self.flag(a, "--permission-mode"), ["acceptEdits"])
        self.assertEqual(self.flag(a, "--tools"), ["Bash,Read,Edit,Write,Glob,Grep"])
        self.assertEqual(self.flag(a, "--allowedTools"), ["Bash(changeling *)", "Read", "Glob", "Grep"],
                         "Edit·Write 를 허용 목록에 넣으면 실행 폴더 밖도 고칠 수 있게 된다")
        deny = self.flag(a, "--disallowedTools")
        for tool in ("WebFetch", "WebSearch", "Agent", "Skill", "mcp__*", "Read(~/.ssh/**)",
                     "Bash(rm *)", "Bash(mv *)", "Bash(sed *)", "Edit(evals/**)", "Edit(sources/raw/**)", "Edit(.claude/**)"):
            self.assertIn(tool, deny)
        self.assertEqual(self.flag(a, "--max-turns"), ["200"])
        self.assertIn("--no-session-persistence", a, "두뇌 내용이 담긴 대화 기록을 따로 남기지 않는다")
        self.assertNotIn("--max-budget-usd", a)
        self.assertEqual(json.loads(self.flag(a, "--settings")[0]),
                         {"permissions": {"blockWritesOutsideWorkingDirectories": True}})
        self.assertEqual(self.flag(a, "--setting-sources"), [""], "폴더의 설정 파일(훅)도, 사용자 설정도 싣지 않는다")
        self.assertIn("--strict-mcp-config", a)
        self.assertEqual((Path(c[0]["cwd"]).resolve(), c[0]["child"], c[0]["mcp"]), (self.brain, "1", "false"))
        self.assertTrue(c[0]["path0"].endswith("plugin/bin"), "정리 세션이 changeling 명령을 찾을 수 있어야 한다")
        r = self.runs()
        self.assertEqual((len(r), r[0]["kind"], r[0]["ok"], r[0]["isolated"], r[0]["tokens_in"], r[0]["tokens_out"]),
                         (1, "maintain", True, True, 1200, 120))
        self.assertIn("결과: inbox 1건", r[0]["note"])
        st = self.st()
        self.assertEqual((st["maintain_ok"], st["maintain_fails"], st["maintain_until"]), (True, 0, None))
        self.assertIn("[maintain] 자동 정리", self.read("log.md"))
        view = json.loads((self.tmp / "home" / "view.json").read_text(encoding="utf-8"))
        self.assertEqual((view["v"], view["maintain"]["ok"], view["maintain"]["tokens_in"], view["inbox"]),
                         (1, True, 1200, 0))
        self.assertIn("자동 정리 마지막 실행", self.changeling("doctor", ok=False).stdout)

    def test_gap_setting_and_child_guard(self):
        inbox = self.brain / "inbox" / "memo.txt"
        inbox.write_text("1", encoding="utf-8")
        self.changeling("maintain", env=dict(self.env, CHANGELING_CHILD="1"))
        self.assertEqual(len(self.calls()), 0, "정리 세션 안에서 다시 정리를 띄우지 않는다")
        self.changeling("maintain")
        inbox.write_text("2", encoding="utf-8")
        self.changeling("maintain")
        self.assertEqual(len(self.calls()), 1, "밀린 일이 있어도 정한 간격 안에는 다시 돌지 않는다")
        self.changeling("maintain", "--force")
        self.assertEqual(len(self.calls()), 2)
        inbox.write_text("3", encoding="utf-8")
        self.changeling("init", "--auto-dream", "nudge")
        st = self.st()
        st["maintain_last"] = "2026-01-01T00:00:00+09:00"
        (self.brain / ".changeling" / "state.json").write_text(json.dumps(st), encoding="utf-8")
        self.changeling("maintain")
        self.assertEqual(len(self.calls()), 2, "알리기만 하는 설정에서는 뒤에서 돌지 않는다")
        self.changeling("init", "--auto-dream", "auto")
        self.changeling("maintain")
        self.assertEqual(len(self.calls()), 3, "간격이 지났고 밀린 일이 있으면 돈다")
        self.changeling("maintain", "--force")
        self.assertEqual(len(self.calls()), 4, "밀린 일이 없어도 --force 는 한 번 돈다")

    def test_hook_starts_upkeep_in_the_background_and_the_session_is_told_nothing(self):
        (self.brain / "inbox" / "memo.txt").write_text("읽을 것", encoding="utf-8")
        t0 = time.time()
        ctx = self.context("session-start")
        self.assertLess(time.time() - t0, 5, "훅은 정리가 끝나기를 기다리지 않는다")
        self.assertNotIn("librarian", ctx)
        self.assertNotIn("/changeling:dream", ctx, "뒤에서 도는 환경에서는 세션에 정리를 시키지 않는다")
        for _ in range(100):
            if (self.brain / ".changeling" / "maintain.jsonl").exists() and self.st().get("maintain_ok"):
                break
            time.sleep(0.1)
        self.assertEqual((len(self.calls()), self.st().get("maintain_ok")), (1, True), "사용자가 시키지 않아도 훅이 띄운다")
        self.assertFalse((self.brain / "inbox" / "memo.txt").exists())

    def test_a_session_that_cannot_start_isolated_is_retried_once_without_isolation(self):
        (self.brain / "inbox" / "memo.txt").write_text("읽을 것", encoding="utf-8")
        env = dict(self.env, FAKE_MODE="noauth")
        self.changeling("maintain", env=env)
        c = self.calls()
        self.assertEqual([self.flag(x["argv"], "--setting-sources") for x in c], [[""], ["user"]],
                         "다시 띄울 때도 두뇌 폴더의 설정 파일은 싣지 않는다")
        self.assertIn("--tools", c[1]["argv"], "격리 없이 다시 띄워도 도구와 쓰기 범위는 그대로 묶는다")
        self.assertIn("--settings", c[1]["argv"])
        self.assertEqual([r["ok"] for r in self.runs()], [False, True])
        self.assertFalse(self.st()["child_isolated"])
        self.changeling("maintain", "--force", env=env)
        self.assertEqual(len(self.calls()), 3, "한 번 알아낸 뒤에는 바로 그대로 띄운다")
        self.assertEqual(self.flag(self.calls()[2]["argv"], "--setting-sources"), ["user"])

    def test_failures_widen_the_gap_and_reach_the_user_after_three(self):
        (self.brain / "inbox" / "memo.txt").write_text("읽을 것", encoding="utf-8")
        self.changeling("webq", "add", "전자세금계산서 발급 기한", "--page", "tax")
        env = dict(self.env, FAKE_MODE="limit")
        for _ in range(3):
            self.changeling("maintain", "--force", env=env)
        st = self.st()
        self.assertEqual((st["maintain_fails"], st["maintain_ok"]), (3, False), "웹 조사 실패는 정리 실패로 세지 않는다")
        self.assertIn("usage limit", st["maintain_note"])
        self.assertTrue(st.get("child_isolated", True), "격리 없이도 실패했으면 격리를 풀지 않는다")
        self.assertEqual([r["kind"] for r in self.runs()].count("scout"), 2, "웹 조사는 하루에 한 번만 시도한다")
        self.assertIn("[open] 전자세금계산서 발급 기한", self.changeling("webq", "list").stdout)
        self.assertIn("자동 정리가 3번 이어서 실패했다", self.context("session-start"))
        self.assertIn("3번 연속 실패", self.changeling("doctor", ok=False).stdout)
        st["maintain_last"] = (dt.datetime.now().astimezone() - dt.timedelta(hours=2)).isoformat(timespec="seconds")
        (self.brain / ".changeling" / "state.json").write_text(json.dumps(st), encoding="utf-8")
        n = len(self.calls())
        self.changeling("maintain", env=env)
        self.assertEqual(len(self.calls()), n, "실패가 이어지면 간격을 벌린다(사용량 한도에 걸린 동안 계속 두드리지 않는다)")
        st["maintain_last"] = (dt.datetime.now().astimezone() - dt.timedelta(hours=7)).isoformat(timespec="seconds")
        (self.brain / ".changeling" / "state.json").write_text(json.dumps(st), encoding="utf-8")
        self.changeling("maintain")
        self.assertEqual((self.st()["maintain_ok"], self.st()["maintain_fails"]), (True, 0),
                         "한도가 풀리면 다음 세션 경계에서 저절로 다시 돈다")

    def test_a_session_that_hangs_is_stopped_and_leaves_no_process(self):
        (self.brain / "inbox" / "memo.txt").write_text("읽을 것", encoding="utf-8")
        self.config(maintain_minutes=0.02)
        self.changeling("maintain", env=dict(self.env, FAKE_MODE="hang"))
        r = self.runs()
        self.assertEqual((len(r), r[0]["exit"], r[0]["ok"]), (1, "timeout", False))
        pid = self.calls()[0]["pid"]
        for _ in range(30):
            try:
                os.kill(pid, 0)
            except OSError:
                break
            time.sleep(0.1)
        else:
            self.fail("제한 시간을 넘긴 세션이 남아 있다")
        self.assertIsNone(self.st()["maintain_until"])

    def test_web_questions_go_to_a_session_that_cannot_read_the_brain(self):
        self.changeling("webq", "add", "전자세금계산서", "발급 기한", "--page", "tax")
        self.assertIn("이미 넘긴 질문", self.changeling("webq", "add", "전자세금계산서 발급 기한").stdout)
        self.assertIn("비밀값", self.changeling("webq", "add", f"키는 {FAKE_KEY}", ok=False).stderr)
        with open(self.brain / "profile.md", "a", encoding="utf-8") as fh:
            fh.write("- 회사: 한빛상사 (출처: 사용자)\n")
        self.assertIn("회사·사람 이름이 있습니다(한빛상사)",
                      self.changeling("webq", "add", "한빛 상사 세금계산서 담당 부서", ok=False).stderr,
                      "웹 검색어가 될 질문에 회사 이름을 넣지 못한다")
        self.assertIn("웹 조사 1건", self.changeling("maintain", "--why").stdout)
        self.changeling("maintain")
        c = self.calls()
        self.assertEqual(len(c), 2, "웹 조사 뒤에, 그 결과(inbox)를 읽는 정리가 이어서 돈다")
        a = c[0]["argv"]
        self.assertIn("1. 전자세금계산서 발급 기한", a[1])
        self.assertNotIn(str(self.brain), a[1], "웹 조사 세션에는 질문 글만 넘긴다")
        self.assertEqual(self.flag(a, "--tools"), ["WebSearch,WebFetch,Write"])
        self.assertEqual(self.flag(a, "--allowedTools"), ["WebSearch", "WebFetch"])
        for tool in ("Bash", "Read", "Glob", "Grep", "Agent", "mcp__*"):
            self.assertIn(tool, self.flag(a, "--disallowedTools"))
        self.assertEqual(json.loads(self.flag(a, "--settings")[0]), {"permissions": {
            "blockWritesOutsideWorkingDirectories": True, "blockReadsOutsideWorkingDirectories": True}})
        self.assertEqual(Path(c[0]["cwd"]).resolve().parent, self.tmp / "home" / "scout", "조사 폴더는 두뇌 밖에 둔다")
        self.assertFalse(Path(c[0]["cwd"]).exists(), "조사 폴더는 끝나면 비운다")
        self.assertEqual(Path(c[1]["cwd"]).resolve(), self.brain)
        self.assertIn("inbox 파일 1개", c[1]["argv"][1], "조사 결과 가운데 글 파일(.md)만 inbox로 옮긴다")
        self.assertEqual([r["kind"] for r in self.runs()], ["scout", "maintain"])
        self.assertIn("[asked] 전자세금계산서 발급 기한 ← tax", self.changeling("webq", "list").stdout)
        self.assertEqual(self.st()["last_scout_try"], time.strftime("%Y-%m-%d"))
        self.changeling("webq", "add", "다른 질문 하나")
        self.changeling("maintain", "--force")
        self.assertEqual([r["kind"] for r in self.runs()].count("scout"), 1, "웹 조사는 하루에 한 번만 돈다")

    def test_upkeep_that_makes_no_progress_backs_off_instead_of_repeating(self):
        for name in ("base", "translate"):
            d = self.claude / "skills" / name
            d.mkdir(parents=True)
            (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: 문서를 다룬다\n---\n본문\n", encoding="utf-8")
            if name == "base":
                self.changeling("skills")  # 처음 조사한 것은 이미 있던 스킬이다
        self.config(maintain_gap_min=0, maintain_rounds=3)
        self.assertIn("새로 설치된 스킬 translate", self.changeling("maintain", "--why").stdout)
        self.changeling("maintain")
        self.assertEqual(len(self.calls()), 1, "같은 일이 그대로 남으면 같은 실행 안에서 다시 돌지 않는다")
        self.assertEqual((self.st()["stall"]["n"], self.st()["stall"]["why"]), (1, ["새로 설치된 스킬 translate"]))
        self.changeling("maintain")
        self.assertEqual(len(self.calls()), 1, "진척이 없던 일로는 한 시간 안에 다시 돌지 않는다")
        st = json.loads((self.brain / ".changeling" / "state.json").read_text(encoding="utf-8"))
        st["stall"]["at"] = (dt.datetime.now().astimezone() - dt.timedelta(minutes=61)).isoformat(timespec="seconds")
        (self.brain / ".changeling" / "state.json").write_text(json.dumps(st), encoding="utf-8")
        self.changeling("maintain")
        self.assertEqual((len(self.calls()), self.st()["stall"]["n"]), (2, 2), "간격을 두 배씩 벌려 다시 해 본다")
        (self.brain / "inbox" / "memo.txt").write_text("읽을 것", encoding="utf-8")
        self.changeling("maintain")
        self.assertEqual(len(self.calls()), 3, "밀린 일이 달라지면 바로 돈다")
        self.new("skill-note", "translate")
        self.changeling("maintain", "--force")
        self.assertIsNone(self.st()["stall"], "남은 일이 없으면 표시를 지운다")
        self.assertNotIn("끝내지 못했습니다", self.changeling("status").stdout)

    def test_watch_topics_with_a_company_name_are_not_sent_to_the_web(self):
        with open(self.brain / "profile.md", "a", encoding="utf-8") as fh:
            fh.write("- 회사: 한빛상사 (출처: 사용자)\n")
        with open(self.brain / "insights" / "watchlist.md", "a", encoding="utf-8") as fh:
            fh.write("- 한빛상사 경쟁사 가격: 각 사 홈페이지 (견적에 쓴다)\n- 전자세금계산서 제도: 국세청 (기한이 바뀐다)\n")
        self.assertIn("웹 조사 1건", self.changeling("maintain", "--why").stdout, "지켜볼 주제는 그대로 검색어가 된다")
        self.assertIn("지켜볼 주제 1줄에 회사·사람 이름이 있습니다", self.changeling("lint", ok=False).stdout)
        self.changeling("maintain")
        asked = self.calls()[0]["argv"][1]
        self.assertIn("전자세금계산서 제도", asked)
        self.assertNotIn("한빛상사", asked)

    def test_web_scout_can_be_turned_off(self):
        self.config(web_scout=False)
        self.changeling("webq", "add", "전자세금계산서 발급 기한")
        self.assertIn("밀린 일 없음", self.changeling("maintain", "--why").stdout)
        self.changeling("maintain")
        self.assertEqual(self.calls(), [])


class SearchTest(Base):
    def page(self, slug, desc, body, kind="domain"):
        path = Path(self.changeling("new", kind, slug, "--desc", desc).stdout.strip())
        path.write_text(path.read_text(encoding="utf-8") + body, encoding="utf-8")
        return path

    def test_a_prompt_that_is_only_a_code_block_alerts_nothing(self):
        """사람이 쓴 말 없이 코드 블록만 붙여 넣은 요청에는 알릴 것이 없다. 빈 글로 의미 검색을 하지 않는다."""
        import importlib.util
        from unittest import mock
        self.page("환불-규정", "월 요금제 환불 기준", "- 결제일로부터 7일 안에 요청하면 전액 환불한다.\n")
        with mock.patch.dict(os.environ, self.env):
            spec = importlib.util.spec_from_file_location("changeling_block", CHANGELING)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            asked = []

            def dense(q):
                asked.append(q)
                return {"domain/환불-규정.md": 0.9}, {"hi": 0.565, "lo": 0.478, "gap": 0.114}
            block = "```\nTraceback (most recent call last):\n  File \"app.py\", line 3\nKeyError: 'refund'\n```"
            self.assertEqual(m.related(self.brain, block, dense=dense), [])
            self.assertEqual(asked, [], "빈 글로 의미 검색을 하지 않는다")
            self.assertEqual([p.slug for p in m.related(self.brain, block + "\n환불 기간 며칠이야?", dense=dense)], ["환불-규정"])
            self.assertEqual(asked, ["환불 기간 며칠이야?"], "코드 블록 밖의 말로 찾는다")

    def test_korean_search_ignores_spacing_particles_and_unicode_form(self):
        import unicodedata
        self.page("환불-규정", "월 요금제 환불 기준", "- 결제일로부터 7일 안에 요청하면 전액 환불한다. (출처: 약관 2026-01-02)\n")
        self.page("연차-휴가", "연차 사용과 이월", "- 쓰지 않은 연차는 다음 해 3월까지 이월된다. (출처: 취업규칙)\n")
        for q in ("환불규정", "환불 규정이", "전액환불은 며칠안에", unicodedata.normalize("NFD", "환불 규정")):
            out = self.changeling("search", q).stdout
            self.assertTrue(out.startswith("~ domain/환불-규정.md"), (q, out))
        out = self.changeling("search", "전액환불은 며칠안에").stdout
        self.assertIn("7일 안에 요청하면", out, "어느 줄이 맞았는지 보여 준다")
        self.assertEqual(json.loads(self.changeling("search", "연차 이월", "--json", "--kind", "domain").stdout)[0]["path"],
                         "domain/연차-휴가.md")
        self.assertIn("다른 말", self.changeling("search", "zzzqqq").stdout)

    def test_a_page_stored_with_decomposed_hangul_is_found_and_indexed_once(self):
        import unicodedata
        nfd = unicodedata.normalize("NFD", "출장-정산")
        (self.brain / "domain" / f"{nfd}.md").write_text(
            f"---\nname: {nfd}\ndescription: 출장비 정산 기한\nmetadata:\n  type: domain\n  status: working\n---\n"
            "# 출장 정산\n\n찾는 말: 출장비 언제까지\n\n- 출장 뒤 5일 안에 정산한다.\n", encoding="utf-8")
        self.assertIn("출장-정산", self.changeling("search", "출장정산").stdout)
        self.assertNotIn("오류", self.changeling("lint", ok=False).stdout.split("오류 0건")[0])

    def test_a_related_page_is_offered_once_per_session_and_not_for_unrelated_requests(self):
        self.page("환불-규정", "월 요금제 환불 기준", "- 결제일로부터 7일 안에 요청하면 전액 환불한다. (출처: 약관)\n")
        for i in range(8):  # 문턱은 페이지가 몇 개 있을 때를 기준으로 잡았다
            self.page(f"topic-{i}", f"다른 주제 {i}", f"- 주간 회의는 {i}요일에 한다.\n")
        ctx = self.context("prompt-submit", {"session_id": "s1", "prompt": "고객이 환불 규정 물어보는데 전액 환불 며칠까지야"})
        self.assertIn("domain/환불-규정.md", ctx)
        self.assertIn("~ ", ctx, "확정 전 페이지라는 표시가 같이 간다")
        self.assertEqual(self.context("prompt-submit", {"session_id": "s1", "prompt": "환불 규정 다시 알려줘 전액 환불"}), "",
                         "같은 세션에서 같은 페이지를 두 번 알리지 않는다")
        self.assertIn("환불-규정", self.context("prompt-submit", {"session_id": "s2", "prompt": "환불 규정 전액 환불 며칠"}))
        for q in ("이 함수 타입 에러 나는데 좀 봐줘", "README 영어로 번역해줘", "/changeling:status", "계속해"):
            self.assertEqual(self.context("prompt-submit", {"session_id": "s3", "prompt": q}), "", q)
        self.assertIn('"kind": "recall"', self.read(".changeling/signals.jsonl"))

    def test_search_quality_on_the_evaluation_set_does_not_regress(self):
        """plugin/eval/search: 60쪽, 질의 90개, 무관한 요청 30개. 2026-12-12 측정값보다 조금 낮은 선을 지킨다."""
        import importlib.util
        from unittest import mock
        with mock.patch.dict(os.environ, self.env):
            spec = importlib.util.spec_from_file_location("changeling_eval", CHANGELING)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            qs = [json.loads(x) for x in (EVAL / "queries.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
            neg = [x.strip() for x in (EVAL / "negatives.txt").read_text(encoding="utf-8").splitlines() if x.strip()]
            code = [x.strip() for x in (EVAL / "negatives-code.txt").read_text(encoding="utf-8").splitlines() if x.strip()]
            alias = json.loads((EVAL / "aliases.json").read_text(encoding="utf-8"))
            got = {}
            for with_alias in (False, True):
                b = self.tmp / f"eval-{int(with_alias)}"
                (b / "domain").mkdir(parents=True)
                for p in (EVAL / "corpus").glob("*.md"):
                    text = p.read_text(encoding="utf-8")
                    if with_alias:
                        head, sep, rest = text.partition("\n# ")
                        title, _, body = rest.partition("\n")
                        text = f"{head}{sep}{title}\n\n찾는 말: {', '.join(alias[p.stem])}\n{body}"
                    (b / "domain" / p.name).write_text(text, encoding="utf-8")

                off = lambda q: (None, None)  # 의미 검색 없이. 의미 검색의 수치는 `changeling dense eval` 이 잰다

                def told(q):
                    return [pg.slug for pg in m.related(b, q, dense=off)][:3]
                top3 = {q["q"]: [h[3].slug for h in m.search(b, q["q"], 3, dense=off)] for q in qs}
                got[with_alias] = {
                    "r3": sum(q["gold"][0] in top3[q["q"]] for q in qs),
                    "para": sum(q["gold"][0] in top3[q["q"]] for q in qs if q["type"] == "paraphrase"),
                    "told": sum(q["gold"][0] in told(q["q"]) for q in qs),
                    "noise": sum(bool(told(q)) for q in neg),
                    "code": sum(bool(told(q)) for q in code)}
        # 측정값: 찾는 말 없음 R@3 73/90, 알림 63/90, 무관한 요청 2/30, 코드 요청 3/20 · 찾는 말 있음 85/90(바꿔 말한 질의 10/15),
        # 71/90, 3/30, 7/20. 코드 요청은 영어를 두 글자 조각으로 세던 때 11/20, 15/20 이었다(2026-12-13)
        self.assertGreaterEqual(got[False]["r3"], 71, got)
        self.assertGreaterEqual(got[False]["told"], 60, got)
        self.assertLessEqual(got[False]["noise"], 3, got)
        self.assertLessEqual(got[False]["code"], 4, got)
        self.assertGreaterEqual(got[True]["r3"], 82, got)
        self.assertGreaterEqual(got[True]["para"], 8, got)
        self.assertGreaterEqual(got[True]["told"], 68, got)
        self.assertLessEqual(got[True]["noise"], 4, got)
        self.assertLessEqual(got[True]["code"], 8, got)


FAKE_DENSE = r"""#!PYTHON
# 가짜 의미 검색: 가상환경의 파이썬 자리에 놓인다. 정해 둔 점수를 돌려주는 서버, 설치 확인, 모델 받기, 평가를 흉내 낸다
import json, os, sys, time
sys.path.insert(0, SCRIPTS)
import changeling, dense
a = sys.argv[1:]
box = dense.home()
conf = lambda: json.loads((box / "fake.json").read_text(encoding="utf-8"))
if "-c" in a:
    if "scan_cache_dir" in a[a.index("-c") + 1]:  # 쓰지 않는 모델 지우기: 무엇을 남기라고 했는지 적는다
        open(box / "prune.log", "a", encoding="utf-8").write(" ".join(a[a.index("-c") + 2:]) + "\n")
        print("2.3G")
    else:
        print("/hf/models--x/snapshots/abc123")
    sys.exit(0)
if "check" in a:
    print(json.dumps({"ok": True, "seconds": 0.1}))
    sys.exit(0)
if "eval" in a:
    open(box / "eval.log", "a", encoding="utf-8").write(json.dumps(a, ensure_ascii=False) + "\n")
    name = a[a.index("--model") + 1] if "--model" in a else changeling.cfg()["dense_model"]
    n = conf().get("eval", {}).get(name, 50)
    print(json.dumps({"model": name, "kind": "single", "load_seconds": 1, "index_seconds_plain": 1, "query_ms": 1, "sets": {
        "본 · 찾는 말 없음 · 의미+글자": {"r1": n, "r3": n, "of": 90, "told": n, "told_extra": 0, "noise": 0, "noise_of": 30}}}))
    sys.exit(0)
lock = dense.hold_lock()
if lock is None:
    sys.exit(0)
key = dense.index_dir(changeling.cfg()).name
srv, addr, token = dense.listen()
dense.write_private(box / "server.json", json.dumps({"pid": os.getpid(), "addr": addr, "token": token}))
note = lambda x: open(box / "fake.log", "a", encoding="utf-8").write(x + "\n")
note("start " + " ".join(a))
srv.settimeout(20)  # 테스트가 끝내지 않아도 남지 않는다
try:
    while True:
        conn, _ = srv.accept()
        with conn:
            req = json.loads(dense.read_line(conn) or "{}")
            note(json.dumps(req, ensure_ascii=False))
            if req.get("key") not in (None, key):
                conn.sendall(b'{"ok": false, "error": "key"}\n')
                break
            if req.get("op") == "stop":
                conn.sendall(b'{"ok": true}\n')
                break
            c = conf()
            time.sleep(c.get("delay", 0))
            hits = next((v for k, v in c.get("scores", {}).items() if k in req.get("q", "")), c.get("default", {}))
            res = {"ok": True, "hits": sorted(hits.items(), key=lambda kv: -kv[1]), "calib": c.get("calib"), "model": "fake",
                   "kind": "single", "indexed": len(hits), "pending": 0, "served": 0, "started": "now"}
            try:
                conn.sendall(json.dumps(res, ensure_ascii=False).encode("utf-8") + b"\n")
            except OSError:
                pass
except OSError:
    pass
finally:
    srv.close()
    dense.forget_server(os.getpid())
    lock.close()
"""

FAKE_UV = """#!/bin/sh
# 가짜 uv: 가상환경 자리에 가짜 파이썬을 놓는다. FAKE_UV_FAIL 이 있으면 망이 끊긴 것처럼 실패한다
echo "$@" >> "$FAKE_UV_LOG"
[ -n "${FAKE_UV_FAIL:-}" ] && { echo "error: network unreachable" >&2; exit 1; }
if [ "$1" = venv ]; then
  for a; do last=$a; done
  mkdir -p "$last/bin" && cp "$FAKE_PY" "$last/bin/python" && chmod +x "$last/bin/python"
fi
exit 0
"""


class DenseTest(Base):
    """의미 검색과의 연결. 진짜 모델 대신 정해 둔 점수를 돌려주는 가짜 서버를 쓴다(진짜 모델의 수치는 `changeling dense eval`)."""
    CAL = {"hi": 0.6, "lo": 0.5, "gap": 0.1}
    A, B, C = "domain/환불-규정.md", "domain/sick-leave.md", "domain/주간-회의.md"

    def setUp(self):
        super().setUp()
        self.box = self.tmp / "home" / "dense"
        self.box.mkdir(parents=True)
        self.py = self.tmp / "fakepy"
        self.py.write_text(FAKE_DENSE.replace("PYTHON", sys.executable).replace("SCRIPTS", repr(str(CHANGELING.parent))),
                           encoding="utf-8")
        self.py.chmod(0o755)
        self.env["CHANGELING_DENSE_PYTHON"] = str(self.py)
        self.conf()
        self.page("환불-규정", "월 요금제 환불 기준", "- 결제일로부터 7일 안에 요청하면 전액 환불한다.")
        self.page("sick-leave", "아플 때 쓰는 휴가", "- 병가는 당일 오전 9시까지 팀장에게 알린다.")
        self.page("주간-회의", "팀 주간 회의 진행", "- 주간 회의는 월요일 10시에 한다.")
        for i in range(8):  # 글자 검색의 문턱은 페이지가 몇 개 있을 때를 기준으로 잡았다
            self.page(f"topic-{i}", f"다른 주제 {i}", f"- 점검은 {i}번 창구에서 한다.")

    def tearDown(self):
        for _ in range(3):  # 뒤에서 뜨는 중이던 서버까지 끝낸 뒤에 폴더를 지운다
            self.changeling("dense", "stop", ok=False)
            time.sleep(0.15)
            if not (self.box / "server.json").exists():
                break
        super().tearDown()

    def page(self, slug, desc, body):
        (self.brain / "domain" / f"{slug}.md").write_text(
            f"---\nname: {slug}\ndescription: {desc}\nmetadata:\n  type: domain\n  status: working\n---\n# {slug}\n\n{body}\n",
            encoding="utf-8")

    def conf(self, **kw):
        (self.box / "fake.json").write_text(json.dumps(dict({"calib": self.CAL}, **kw), ensure_ascii=False), encoding="utf-8")

    def wait(self, present=True):
        for _ in range(120):
            if (self.box / "server.json").exists() == present:
                return
            time.sleep(0.05)
        self.fail("서버 기록이 기대한 상태가 되지 않았다")

    def up(self):
        self.changeling("dense", "start")
        self.wait()

    def said(self, prompt, sid="d1"):
        return self.context("prompt-submit", {"session_id": sid, "prompt": prompt})

    def test_a_question_in_other_words_is_ranked_by_meaning(self):
        self.conf(scores={"몸살": {self.B: 0.71, self.A: 0.31, self.C: 0.30}})
        self.up()
        out = self.changeling("search", "몸살나서 내일 못 나올 것 같아", "--limit", "2").stdout
        self.assertTrue(out.startswith("~ domain/sick-leave.md"), out)
        self.assertIn("domain/환불-규정.md", out)
        self.changeling("dense", "stop")
        self.wait(False)
        self.env["CHANGELING_DENSE"] = "off"
        self.assertNotIn("sick-leave", self.changeling("search", "몸살나서 내일 못 나올 것 같아").stdout,
                         "글자가 하나도 겹치지 않아 글자 검색으로는 못 찾는 질문이다")

    def test_the_first_request_is_answered_by_letters_and_starts_the_server_for_the_next(self):
        self.conf(default={self.C: 0.9, self.A: 0.1})
        self.assertFalse((self.box / "server.json").exists())
        t0 = time.time()
        out = self.changeling("search", "환불 규정").stdout
        self.assertLess(time.time() - t0, 2.0)
        self.assertTrue(out.startswith("~ domain/환불-규정.md"), out)
        self.wait()
        log = (self.box / "fake.log").read_text(encoding="utf-8")
        self.assertIn("dense_server.py serve", log, "실제 서버 스크립트를 가상환경의 파이썬으로 띄운다")
        self.assertTrue(self.changeling("search", "환불 규정", "--limit", "2").stdout.startswith("~ domain/주간-회의.md"),
                        "다음 요청부터는 의미 검색의 순위를 쓴다")
        self.assertTrue(self.changeling("search", "환불 규정", "--limit", "1").stdout.startswith("~ domain/주간-회의.md"),
                        "한 개만 달라고 하면 구제 칸이 1위를 밀어내지 않는다")

    def test_session_start_warms_the_server_up(self):
        self.hook("session-start", {"session_id": "w1"})
        self.wait()

    def test_a_slow_server_never_holds_the_prompt_hook_or_drops_the_other_notices(self):
        self.conf(delay=4, default={self.B: 0.9})
        self.up()
        t0 = time.time()
        ctx = self.said("틀렸어. 환불 규정 전액 환불 며칠인지 다시 봐")
        self.assertLess(time.time() - t0, 3.5, "훅 제한 시간 5초 안에 끝나야 한다")
        self.assertIn("changeling:retro", ctx)
        self.assertIn("domain/환불-규정.md", ctx, "늦으면 글자 검색으로 알린다")
        self.assertNotIn("sick-leave", ctx)

    def test_related_pages_follow_the_calibrated_thresholds(self):
        self.conf(scores={"확실": {self.B: 0.65, self.A: 0.30, self.C: 0.2},
                          "애매": {self.A: 0.55, self.B: 0.52, self.C: 0.2},
                          "뚜렷": {self.B: 0.55, self.A: 0.30, self.C: 0.2},
                          "환불": {self.A: 0.52, self.B: 0.50, self.C: 0.2},
                          "리액트": {self.A: 0.41, self.B: 0.40, self.C: 0.2},
                          "둘다": {self.A: 0.70, self.B: 0.68, self.C: 0.2}})
        self.up()
        self.assertIn("sick-leave", self.said("확실히 관련 있는 요청", "t1"), "hi 를 넘으면 알린다")
        self.assertEqual(self.said("애매하게 비슷한 요청", "t2"), "", "lo 와 hi 사이이고 글자도 안 겹치고 2위와 붙어 있으면 조용하다")
        self.assertIn("sick-leave", self.said("뚜렷하게 1위만 높은 요청", "t3"), "lo 를 넘고 2위와 뚜렷이 벌어지면 알린다")
        ctx = self.said("환불 규정 전액 환불 며칠", "t4")
        self.assertIn("환불-규정", ctx, "lo 를 넘고 글자도 겹치면 알린다")
        self.assertNotIn("sick-leave", ctx)
        self.assertEqual(self.said("리액트 컴포넌트가 두 번 렌더링돼", "t5"), "", "무관한 요청에는 조용하다")
        ctx = self.said("둘다 관련 있는 요청", "t6")
        self.assertIn("환불-규정", ctx)
        self.assertIn("sick-leave", ctx, "1위와 붙어 있는 2위도 hi 를 넘으면 함께 알린다")
        self.conf(calib=None, scores={"확실": {self.B: 0.95}})
        self.assertEqual(self.said("확실히 관련 있는 요청", "t7"), "", "문턱을 아직 못 잡았으면 글자 검색 규칙만 쓴다")
        self.assertIn("환불-규정", self.said("환불 규정 전액 환불 며칠", "t7"))

    def test_a_skill_note_is_called_by_its_words_or_a_sure_score_not_a_middling_one(self):
        note = self.new("skill-note", "qf9-format", "--desc", "고객 견적서 QF-9 양식", "--set", "skill=qf9-format")
        note.write_text(note.read_text(encoding="utf-8").replace("찾는 말: \n", "찾는 말: 견적서, QF-9\n"), encoding="utf-8")
        n = "skills/notes/qf9-format.md"
        self.conf(scores={"견적서": {self.A: 0.58, n: 0.37, self.B: 0.2},
                          "가격 제안": {n: 0.70, self.A: 0.2, self.B: 0.2},
                          "크론탭": {n: 0.55, self.A: 0.2, self.B: 0.2},
                          "병가": {self.B: 0.65, n: 0.64, self.A: 0.2}})
        self.up()
        self.assertIn("맞을 수 있는 스킬: qf9-format", self.said("한빛상사에 보낼 견적서 초안 써 줘", "n1"),
                      "찾는 말이 요청에 있으면 요청 전체와의 의미 점수가 낮아도 권한다")
        self.assertIn("맞을 수 있는 스킬: qf9-format", self.said("고객한테 가격 제안 하나 보내야 해", "n2"), "찾는 말이 없어도 hi 를 넘으면 권한다")
        self.assertEqual(self.said("크론탭 문법 헷갈려", "n3"), "", "lo 와 hi 사이의 메모는 2위와 벌어져 있어도 권하지 않는다")
        ctx = self.said("병가 내려면 언제까지 말해야 해", "n4")
        self.assertIn("sick-leave", ctx, "스킬 메모는 읽을 페이지와 점수를 겨루지 않는다")
        self.assertIn("맞을 수 있는 스킬: qf9-format", ctx)

    def test_a_page_written_a_moment_ago_is_found_before_it_is_indexed(self):
        self.conf(default={self.A: 0.40, self.B: 0.39, self.C: 0.38})
        self.up()
        self.page("출장-정산", "출장비 정산 기한", "- 출장 뒤 5일 안에 정산한다.")
        out = self.changeling("search", "출장 정산 기한", "--limit", "2").stdout
        self.assertIn("domain/환불-규정.md", out)
        self.assertIn("domain/출장-정산.md", out, "글자 검색 1위가 뚜렷하면 마지막 칸에 넣는다")
        self.assertIn("출장-정산", self.said("출장 정산 기한 며칠이야", "n1"))

    def test_a_server_for_another_model_steps_down_and_the_answer_still_comes(self):
        self.conf(default={self.C: 0.9})
        self.up()
        cfg = self.tmp / "home" / "config.json"
        saved = json.loads(cfg.read_text(encoding="utf-8"))
        cfg.write_text(json.dumps(dict(saved, dense_model="another/model")), encoding="utf-8")
        out = self.changeling("search", "환불 규정").stdout
        self.assertTrue(out.startswith("~ domain/환불-규정.md"), "옛 모델의 점수를 쓰지 않고 글자 검색으로 답한다: " + out)
        self.wait(False)
        self.changeling("search", "환불 규정")
        self.wait()
        self.assertTrue(self.changeling("search", "환불 규정", "--limit", "2").stdout.startswith("~ domain/주간-회의.md"),
                        "새 설정으로 다시 뜬 서버를 쓴다")

    def test_turned_off_it_neither_asks_nor_starts_a_server(self):
        self.changeling("dense", "status")
        r = subprocess.run([sys.executable, str(DENSE_SETUP), "off"], capture_output=True, text=True, env=self.env)
        self.assertIn("꺼짐", r.stdout)
        self.assertTrue(self.changeling("search", "환불 규정").stdout.startswith("~ domain/환불-규정.md"))
        self.hook("session-start", {"session_id": "o1"})
        time.sleep(0.5)
        self.assertFalse((self.box / "server.json").exists())
        self.assertFalse((self.box / "fake.log").exists())
        subprocess.run([sys.executable, str(DENSE_SETUP), "on"], capture_output=True, text=True, env=self.env)
        self.assertIn("쉬는 중", self.changeling("dense", "status").stdout)
        self.up()
        self.assertIn("색인", self.changeling("status").stdout.split("의미 검색:")[1].splitlines()[0])

    def uv(self):
        bin_ = self.tmp / "bin"
        bin_.mkdir()
        (bin_ / "uv").write_text(FAKE_UV, encoding="utf-8")
        (bin_ / "uv").chmod(0o755)
        self.env.update(PATH=str(bin_) + os.pathsep + self.env["PATH"], FAKE_UV_LOG=str(self.tmp / "uv.log"),
                        FAKE_PY=str(self.py))
        self.env.pop("CHANGELING_DENSE_PYTHON")  # 이제 설치 기록과 가상환경이 있어야 설치된 것으로 본다
        return lambda *a, **env: subprocess.run([sys.executable, str(DENSE_SETUP), *a], capture_output=True, text=True,
                                                env=dict(self.env, **env))

    def test_install_records_what_happened_and_upkeep_retries_a_failed_one(self):
        setup = self.uv()
        self.assertIn("설치 안 됨", self.changeling("dense", "status").stdout)
        r = setup("install", FAKE_UV_FAIL="1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("글자 검색은 그대로", r.stdout)
        rec = json.loads((self.box / "install.json").read_text(encoding="utf-8"))
        self.assertEqual((rec["ok"], rec["tries"]), (False, 1))
        self.assertIn("network unreachable", rec["error"])
        self.assertTrue(self.changeling("search", "환불 규정").stdout.startswith("~ domain/환불-규정.md"))
        # 같은 날에는 다시 시도하지 않는다
        calls = (self.tmp / "uv.log").read_text(encoding="utf-8")
        self.changeling("maintain")
        self.assertEqual((self.tmp / "uv.log").read_text(encoding="utf-8"), calls)
        # 하루가 지나면 뒤에서 한 번 다시 설치한다
        yesterday = (dt.datetime.now().astimezone() - dt.timedelta(days=1)).isoformat(timespec="seconds")
        (self.box / "install.json").write_text(json.dumps(dict(rec, at=yesterday)), encoding="utf-8")
        self.changeling("maintain")
        rec = json.loads((self.box / "install.json").read_text(encoding="utf-8"))
        self.assertEqual((rec["ok"], rec["tries"], rec["revision"]), (True, 0, "abc123"))
        uv = (self.tmp / "uv.log").read_text(encoding="utf-8")
        self.assertIn("--require-hashes -r", uv, "잠금 파일의 해시를 확인하며 설치한다")
        cfg = json.loads((self.tmp / "home" / "config.json").read_text(encoding="utf-8"))
        self.assertEqual((cfg["dense"], cfg["dense_model"]), (True, "nlpai-lab/KURE-v2"))
        self.wait()
        self.assertIn("의미 검색을 다시 설치했다", self.read("log.md"))

    def test_three_failures_are_told_once_and_retried_weekly(self):
        self.uv()
        two = (dt.datetime.now().astimezone() - dt.timedelta(days=2)).isoformat(timespec="seconds")
        (self.box / "install.json").write_text(json.dumps({"ok": False, "tries": 3, "at": two, "error": "network unreachable"}),
                                               encoding="utf-8")
        self.changeling("maintain")
        self.assertFalse((self.tmp / "uv.log").exists(), "세 번 실패한 뒤에는 이레에 한 번만 다시 시도한다")
        ctx = self.context("session-start", {"session_id": "f1"})
        self.assertIn("의미 검색 설치가 3번 실패", ctx)
        self.assertNotIn("의미 검색 설치", self.context("session-start", {"session_id": "f2"}))
        self.assertIn("설치 안 됨 (network unreachable)", self.changeling("doctor", ok=False).stdout)

    def test_a_model_is_swapped_only_when_it_is_not_worse_and_can_be_swapped_back(self):
        setup = self.uv()
        self.assertEqual(setup("install").returncode, 0)
        self.wait()
        self.conf(eval={"nlpai-lab/KURE-v2": 80, "org/worse": 70, "org/better": 85})
        cfg = lambda: json.loads((self.tmp / "home" / "config.json").read_text(encoding="utf-8"))
        r = setup("use", "org/worse", "--kind", "single")
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertIn("바꾸지 않았습니다", r.stdout)
        self.assertEqual(cfg()["dense_model"], "nlpai-lab/KURE-v2")
        asked = json.loads((self.box / "eval.log").read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual([asked[asked.index(f) + 1] for f in ("--query-prefix", "--doc-prefix")], ["", ""],
                         "앞말이 없는 새 모델은 앞말 없이 잰다(지금 모델의 앞말을 물려받지 않는다)")
        kept = lambda: (self.box / "prune.log").read_text(encoding="utf-8").splitlines()
        self.assertEqual(kept(), ["nlpai-lab/KURE-v2"], "견주려고 받은 모델은 쓰지 않으면 지운다")
        self.assertIn("쓰지 않는 모델 파일을 지웠습니다(2.3G)", r.stdout)
        r = setup("use", "org/better", "--kind", "single", "--dry-run")
        self.assertIn("--dry-run", r.stdout)
        self.assertEqual(cfg()["dense_model"], "nlpai-lab/KURE-v2")
        r = setup("use", "org/better", "--kind", "single")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((cfg()["dense_model"], cfg()["dense_kind"]), ("org/better", "single"))
        self.assertIn("use nlpai-lab/KURE-v2 --kind colbert", r.stdout, "되돌리는 명령을 알려 준다")
        self.assertEqual(kept()[-1], "org/better", "바꾼 뒤에는 새 모델만 남긴다")
        self.wait()
        self.assertIn("org/better", self.changeling("dense", "status").stdout.replace("fake", cfg()["dense_model"]))
        r = setup("use", "org/worse", "--kind", "single", "--query-prefix", "query: ", "--force")
        self.assertEqual((cfg()["dense_model"], cfg().get("dense_query_prefix")), ("org/worse", "query: "))
        r = setup("use", "org/better", "--kind", "single")
        self.assertIn("use org/worse --kind single --query-prefix 'query: '", r.stdout, "되돌리는 명령에 전 모델의 앞말이 들어간다")
        self.assertNotIn("dense_query_prefix", cfg(), "앞말이 없는 모델로 바꾸면 전 모델의 앞말을 지운다")
        r = setup("remove")
        self.assertFalse(self.box.exists())
        self.assertFalse(cfg()["dense"])
        self.assertTrue(self.changeling("search", "환불 규정").stdout.startswith("~ domain/환불-규정.md"))


class ReachTest(Base):
    """배운 프로세스의 기준이 다른 일에 닿는다: 런치 리뷰를 배웠으면 구현도, 코드 리뷰도 그 기준으로 한다."""

    BOOK = "process/proc-launch-review/SKILL.md"
    REACH = ("### 구현\n찾는 말: 구현, 개발, 기능 추가\n"
             "- 새 동작은 `ff_` 플래그 뒤에 두고 기본값을 끈다 (왜: 끄면 원래대로 돌아가야 한다)\n"
             "- 외부 호출에는 타임아웃을 3초 이하로 건다\n  왜: 리뷰가 타임아웃 없는 호출을 막는다\n\n"
             "### 코드 리뷰\n찾는 말: 코드 리뷰, PR 리뷰\n- [ ] `ff_` 플래그 없이 켜지는 새 동작이 있는가 (왜: F1)\n\n")

    def book(self, reach=None, confirm=True):
        self.new("process", "launch-review", "--desc", "기능을 출시하기 전에 런치 리뷰를 받을 때")
        self.fill_playbook("proc-launch-review")
        self.edit(self.BOOK, "찾는 말: \n", "찾는 말: 런치 리뷰, 출시 리뷰\n")
        self.edit(self.BOOK, "## 승인·담당", (self.REACH if reach is None else reach) + "## 승인·담당")
        if confirm:
            self.changeling("promote", "proc-launch-review", "--by", "user", "--note", "런치 리뷰는 이 기준이 맞아")

    def ask(self, sid, prompt):
        return self.context("prompt-submit", {"session_id": sid, "prompt": prompt})

    def test_a_new_playbook_has_the_section_and_an_empty_one_is_fine(self):
        self.new("process", "weekly-report")
        self.assertIn("## 다른 일에서 지킬 기준\n(", self.read("process/proc-weekly-report/SKILL.md"))
        self.fill_playbook("proc-weekly-report")
        self.changeling("promote", "proc-weekly-report", "--by", "user", "--note", "이 순서가 맞아")
        self.assertIn("이 일에서 지킬 기준이 없습니다", self.changeling("criteria").stdout)
        self.assertNotIn("다른 일에서 지킬 기준", self.context("session-start"), "기준이 없으면 세션 시작 글이 늘지 않는다")

    def test_criteria_ride_on_a_request_for_that_work_once_per_session(self):
        self.book(confirm=False)
        self.assertNotIn("지킬 회사 기준", self.ask("s0", "배송 알림 기능을 구현해 줘"), "미확인 플레이북의 기준은 싣지 않는다")
        self.changeling("promote", "proc-launch-review", "--by", "user", "--note", "런치 리뷰는 이 기준이 맞아")
        ctx = self.ask("s1", "배송 알림 기능을 구현해 줘")
        self.assertIn("[changeling] 이 일에서 지킬 회사 기준", ctx)
        self.assertIn("proc-launch-review › 구현\n- 새 동작은 `ff_` 플래그 뒤에 두고 기본값을 끈다", ctx)
        self.assertIn("- 외부 호출에는 타임아웃을 3초 이하로 건다 (왜: 리뷰가 타임아웃 없는 호출을 막는다)", ctx,
                      "아랫줄에 적은 이유도 그 기준에 붙는다")
        self.assertNotIn("코드 리뷰", ctx, "시킨 일의 기준만 싣는다")
        self.assertNotIn("맞을 수 있는 스킬", ctx, "프로세스를 하라는 요청이 아니므로 플레이북을 통째로 권하지 않는다")
        self.assertEqual(self.ask("s1", "테스트도 구현해 줘"), "", "한 세션에 한 번만 싣는다")
        review = self.ask("s1", "이 PR 리뷰 좀 해 줘")
        self.assertIn("proc-launch-review › 코드 리뷰\n- `ff_` 플래그 없이 켜지는 새 동작이 있는가", review, "점검 칸 표시는 뺀다")
        self.assertNotIn("타임아웃", review)
        named = self.ask("s1", "다음 주 출시 전에 런치 리뷰 준비해 줘")
        self.assertIn("맞을 수 있는 스킬: proc-launch-review", named, "프로세스 자신을 부르면 전처럼 스킬로 권한다")
        self.assertNotIn("지킬 회사 기준", named)
        self.assertEqual(self.ask("s2", "회의실 예약 어떻게 해?"), "")
        self.assertEqual(self.hook("prompt-submit", {"session_id": "s3", "prompt": "/구현 뭐였지"}), "")
        sent = [x for x in map(json.loads, self.read(".changeling/signals.jsonl").splitlines()) if x.get("kind") == "reach"]
        self.assertEqual([x["to"] for x in sent], [[self.BOOK + "#구현"], [self.BOOK + "#코드 리뷰"]])
        self.assertEqual(sent[0]["by"], {self.BOOK + "#구현": "구현"}, "무슨 말에 실렸는지 남긴다")

    def test_a_subagent_gets_the_criteria_its_session_was_given(self):
        """일을 서브에이전트에 맡겨도 그 세션에 실었던 기준이 서브에이전트에 실린다(SubagentStart 훅)."""
        self.book()
        self.assertEqual(self.context("subagent-start", {"session_id": "s1", "agent_id": "a1", "agent_type": "Explore"}), "",
                         "실은 기준이 없는 세션의 서브에이전트에는 아무것도 싣지 않는다")
        self.ask("s1", "배송 알림 기능을 구현해 줘")
        ctx = self.context("subagent-start", {"session_id": "s1", "agent_id": "a2", "agent_type": "general-purpose"})
        self.assertIn("이 일을 맡긴 세션이 지키는 회사 기준", ctx)
        self.assertIn("proc-launch-review › 구현\n- 새 동작은 `ff_` 플래그 뒤에 두고 기본값을 끈다", ctx)
        self.assertNotIn("코드 리뷰", ctx, "그 세션에 싣지 않은 기준은 싣지 않는다")
        out = json.loads(self.hook("subagent-start", {"session_id": "s1", "agent_id": "a3", "agent_type": "Explore"}))
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "SubagentStart")
        self.assertEqual(self.context("subagent-start", {"session_id": "s9", "agent_id": "a4", "agent_type": "Explore"}), "",
                         "다른 세션의 기준은 싣지 않는다")
        sig = [json.loads(x) for x in self.read(".changeling/signals.jsonl").splitlines()]
        self.assertEqual([(x["session_id"], x["agent"], x["n"]) for x in sig if x["kind"] == "reach-sub"],
                         [("s1", "general-purpose", 1), ("s1", "Explore", 1)],
                         "넘긴 수를 남긴다(실제 세션 점검이 서브에이전트 훅에 맡긴 세션의 ID가 오는지 이것으로 본다)")

    def test_the_evaluator_gets_the_final_checks_of_playbooks_the_session_used(self):
        """평가자(changeling:evaluator)는 이 세션이 쓴 확정 플레이북의 '끝내기 전 점검'을 들고 뜬다. 다른 서브에이전트는 받지 않는다."""
        self.book(confirm=False)
        self.edit(self.BOOK, "- [ ] \n", "- [ ] 끄는 플래그 이름을 리뷰 문서에 적었다\n")
        self.changeling("promote", "proc-launch-review", "--by", "user", "--note", "런치 리뷰는 이 기준이 맞아")
        ev = {"session_id": "s1", "agent_id": "a1", "agent_type": "changeling:evaluator"}
        self.assertEqual(self.context("subagent-start", ev), "", "쓴 플레이북이 없으면 싣지 않는다")
        self.hook("post-skill", {"session_id": "s1", "tool_input": {"skill": "proc-launch-review"}})
        ctx = self.context("subagent-start", ev)
        self.assertIn("이 세션이 쓴 확정 플레이북의 '끝내기 전 점검'", ctx)
        self.assertIn("- [ ] 끄는 플래그 이름을 리뷰 문서에 적었다", ctx)
        self.assertEqual(self.context("subagent-start", dict(ev, agent_type="Explore")), "", "평가자가 아니면 싣지 않는다")
        self.assertEqual(self.context("subagent-start", dict(ev, session_id="s2")), "", "다른 세션이 쓴 플레이북은 싣지 않는다")
        self.ask("s3", "런치 리뷰 해 줘")  # 알림으로 받은 플레이북도 그 세션이 쓴 것으로 본다
        self.assertIn("끄는 플래그 이름", self.context("subagent-start", dict(ev, session_id="s3")))

    def test_criteria_with_file_patterns_become_path_scoped_rules(self):
        """`파일:`이 있는 기준은 저장소의 경로별 규칙(.claude/rules, paths)으로 낸다. 커밋하지 않고, 사람이 쓴 같은 이름은 덮지 않는다."""
        reach = self.REACH.replace("### 코드 리뷰\n찾는 말: 코드 리뷰, PR 리뷰\n",
                                   "### 코드 리뷰\n찾는 말: 코드 리뷰, PR 리뷰\n파일: `shop/**/*.py`, migrations/*.sql\n")
        self.book(reach=reach)
        self.assertIn("코드 리뷰", self.ask("s1", "코드 리뷰해 줘"), "`파일:` 줄이 있어도 요청에 싣는 것은 그대로다")
        out = self.changeling("criteria", "--rules").stdout
        self.assertIn('=== .claude/rules/changeling-proc-launch-review-코드-리뷰.md\n---\npaths:\n  - "shop/**/*.py"\n  - "migrations/*.sql"\n---\n', out)
        self.assertIn("- `ff_` 플래그 없이 켜지는 새 동작이 있는가 (왜: F1)", out)
        self.assertNotIn("구현", out.split("# ")[-1].splitlines()[0], "`파일:`이 없는 일은 내지 않는다")
        repo = self.tmp / "shop-repo"
        repo.mkdir()
        self.assertNotEqual(self.changeling("criteria", "--write", str(repo), ok=False,
                                            env=dict(self.env, CHANGELING_CHILD="1")).returncode, 0, "뒤 세션은 저장소를 쓰지 않는다")
        out = self.changeling("criteria", "--write", str(repo)).stdout
        f = repo / ".claude" / "rules" / "changeling-proc-launch-review-코드-리뷰.md"
        self.assertTrue(f.exists())
        self.assertIn("커밋하지 않았습니다", out)
        self.assertIn("그대로", self.changeling("criteria", "--write", str(repo)).stdout)
        f.write_text("# 사람이 쓴 규칙\n", encoding="utf-8")
        self.assertIn("같은 이름의 다른 파일이 있어 건너뜀", self.changeling("criteria", "--write", str(repo)).stdout)
        self.assertEqual(f.read_text(encoding="utf-8"), "# 사람이 쓴 규칙\n")
        m = load(self.env)
        self.assertEqual(m.reach_paths(m.Page(self.brain, self.brain / self.BOOK)), {"코드 리뷰": ["shop/**/*.py", "migrations/*.sql"]})

    def test_confirmed_playbooks_go_out_as_a_team_marketplace(self):
        """고른 확정 플레이북만 팀 마켓플레이스 폴더의 플러그인 스킬로 낸다. 커밋하지 않고, 손으로 고친 스킬과 다른 플러그인 항목은 그대로 둔다."""
        self.book()
        self.new("process", "draft-notes", "--desc", "아직 배우는 중인 일")
        self.edit(self.BOOK, "## 승인·담당", "참고: [[dom-billing|결제 규칙]]\n\n## 승인·담당")
        self.changeling("promote", "proc-launch-review", "--by", "user", "--note", "링크를 더한 판도 맞다")
        mk = self.tmp / "team-market"
        (mk / ".claude-plugin").mkdir(parents=True)
        (mk / ".claude-plugin" / "marketplace.json").write_text(json.dumps(
            {"name": "acme-tools", "owner": {"name": "플랫폼팀"}, "plugins": [{"name": "formatter", "source": "./plugins/formatter"}]}), encoding="utf-8")
        self.assertNotEqual(self.changeling("team", "export", str(mk), "proc-launch-review", ok=False,
                                            env=dict(self.env, CHANGELING_CHILD="1")).returncode, 0, "뒤 세션은 팀 저장소에 쓰지 않는다")
        self.assertNotEqual(self.changeling("team", "export", str(self.brain / "out"), "proc-launch-review", ok=False).returncode, 0,
                            "두뇌 안에는 내지 않는다")
        out = self.changeling("team", "export", str(mk), "proc-launch-review", "proc-draft-notes").stdout
        self.assertIn("내지 않음: process/proc-draft-notes/SKILL.md (확정되지 않았다", out)
        self.assertIn("커밋하지 않았습니다", out)
        self.assertIn('"playbooks@acme-tools": true', out)
        skill = mk / "plugins" / "playbooks" / "skills" / "proc-launch-review" / "SKILL.md"
        text = skill.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\nname: proc-launch-review\ndescription: 기능을 출시하기 전에 런치 리뷰를 받을 때\n---\n"), text[:200])
        self.assertIn("참고: 결제 규칙", text)
        self.assertNotIn("[[", text)
        self.assertNotIn("confirmed", text, "두뇌의 확정 메타는 내지 않는다")
        self.assertIn("두뇌 밖에서는 풀리지 않아 글자로 바꾼 링크: dom-billing", out)
        self.assertFalse((mk / "plugins" / "playbooks" / "skills" / "proc-draft-notes").exists())
        mp = json.loads((mk / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        self.assertEqual(mp["name"], "acme-tools")
        self.assertEqual(mp["owner"], {"name": "플랫폼팀"})
        self.assertEqual([e["name"] for e in mp["plugins"]], ["formatter", "playbooks"])
        self.assertEqual(mp["plugins"][1]["source"], "./plugins/playbooks")
        self.assertNotIn("version", json.dumps(mp), "판을 적지 않아 팀원이 커밋을 따라 새 판을 받는다")
        self.assertEqual(json.loads((mk / "plugins" / "playbooks" / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["name"], "playbooks")
        self.assertIn("그대로", self.changeling("team", "export", str(mk), "proc-launch-review").stdout)
        skill.write_text(text + "\n팀원이 더한 줄\n", encoding="utf-8")
        self.edit(self.BOOK, "참고: [[dom-billing|결제 규칙]]", "참고: [[dom-billing|결제 규칙]]과 환불 규칙")
        self.changeling("promote", "proc-launch-review", "--by", "user", "--note", "환불도 본다")
        self.assertIn("손으로 고친 흔적이 있어 건너뜀", self.changeling("team", "export", str(mk), "proc-launch-review").stdout)
        self.assertIn("팀원이 더한 줄", skill.read_text(encoding="utf-8"))
        self.edit(self.BOOK, "과 환불 규칙", "과 환불 규칙, 키 sk-ant-api03-" + "a" * 40)
        self.assertIn("비밀값으로 보이는 것이 있다", self.changeling("team", "export", str(mk), "proc-launch-review", ok=False).stdout)
        self.edit(self.BOOK, ", 키 sk-ant-api03-" + "a" * 40, " 다시 고침")
        self.assertIn("확정한 뒤 내용이 바뀌었다", self.changeling("team", "export", str(mk), "proc-launch-review", ok=False).stdout)

    def test_a_review_request_after_a_pasted_diff_gets_the_criteria(self):
        """디프를 붙여 넣고 끝에 리뷰를 시켜도 그 일의 기준이 실린다. 요청의 앞 400자만 보던 때는 싣지 못했다."""
        self.book()
        diff = "diff --git a/shop/coupon.py b/shop/coupon.py\n" + "".join(f"+    total_{i} = apply(cart, coupon_{i})\n" for i in range(20))
        self.assertIn("proc-launch-review › 코드 리뷰", self.ask("s1", diff + "\n\n이거 코드 리뷰해줘"))
        fenced = self.ask("s2", "```diff\n" + diff + "```\n구현은 끝났어. 이제 PR 리뷰 부탁해")
        self.assertIn("proc-launch-review › 코드 리뷰", fenced, "코드 블록 밖의 말을 듣는다")

    def test_a_request_that_names_both_gets_the_skill_and_the_criteria(self):
        self.book()
        ctx = self.ask("s1", "런치 리뷰 전에 결제 재시도 기능 추가부터 해 줘")
        self.assertIn("맞을 수 있는 스킬: proc-launch-review", ctx)
        self.assertIn("proc-launch-review › 구현", ctx)

    def test_session_start_names_the_work_and_brings_criteria_back_after_compaction(self):
        self.book()
        start = self.context("session-start", {"session_id": "s1", "source": "startup"})
        self.assertIn("다른 일에서 지킬 기준 (확정된 프로세스에서 왔다): 구현 · 코드 리뷰. ", start)
        self.assertIn("`changeling criteria <일>`", start)
        self.assertNotIn("이 세션에서 지키던 회사 기준", start)
        self.ask("s1", "배송 알림 기능을 구현해 줘")
        again = self.context("session-start", {"session_id": "s1", "source": "compact"})
        self.assertIn("이 세션에서 지키던 회사 기준", again, "압축하면 요청에 실었던 기준이 대화에서 빠질 수 있다")
        self.assertIn("proc-launch-review › 구현\n- 새 동작은", again)
        self.assertNotIn("proc-launch-review › 코드 리뷰", again, "이 세션에 실었던 일의 기준만 다시 싣는다")
        self.assertNotIn("이 세션에서 지키던 회사 기준", self.context("session-start", {"session_id": "s2", "source": "compact"}))
        self.assertNotIn("이 세션에서 지키던 회사 기준", self.context("session-start", {"session_id": "s1", "source": "resume"}),
                         "이어서 하는 세션은 대화가 그대로라 다시 싣지 않는다")

    def test_the_command_lists_the_work_and_gives_its_criteria(self):
        self.book()
        self.assertEqual(self.changeling("criteria").stdout.splitlines(),
                         ["구현 (찾는 말: 구현, 개발, 기능 추가) ← proc-launch-review 2줄",
                          "코드 리뷰 (찾는 말: 코드 리뷰, PR 리뷰) ← proc-launch-review 1줄"])
        out = self.changeling("criteria", "코드", "리뷰").stdout
        self.assertTrue(out.startswith("proc-launch-review › 코드 리뷰\n- `ff_` 플래그 없이"), out)
        self.assertNotIn("타임아웃", out)
        self.assertIn("proc-launch-review › 구현", self.changeling("criteria", "개발").stdout, "그 일을 시키는 말로도 찾는다")
        self.assertIn("이 일에서 지킬 기준이 없습니다. 기준이 있는 일: 구현, 코드 리뷰", self.changeling("criteria", "번역").stdout)
        rows = json.loads(self.changeling("criteria", "구현", "--json").stdout)
        self.assertEqual([(r["playbook"], r["work"], len(r["criteria"]), r["drifted"]) for r in rows],
                         [("proc-launch-review", "구현", 2, False)])
        many = "".join(f"- 기준 {i}: 외부 호출마다 타임아웃을 건다 (왜: 멈춘 호출이 화면을 멈춘다)\n" for i in range(60))
        self.edit(self.BOOK, "### 코드 리뷰\n", many + "\n### 코드 리뷰\n")
        self.changeling("promote", "proc-launch-review", "--by", "user", "--note", "이 기준도 맞아")
        ctx = self.ask("s9", "배송 알림 기능을 구현해 줘")
        self.assertIn("…(더 있음: changeling criteria <일>)", ctx, "요청에는 한도까지만 싣고 나머지를 받는 명령을 알려 준다")
        self.assertLess(len(ctx), 2200)
        self.assertIn("- 기준 59:", self.changeling("criteria", "구현").stdout, "명령은 끊지 않고 모두 낸다")

    def test_changing_the_words_keeps_the_confirmation_and_changing_a_criterion_does_not(self):
        self.book()
        self.edit(self.BOOK, "찾는 말: 구현, 개발, 기능 추가\n", "찾는 말: 구현, 개발, 기능 추가, 붙여 줘\n")
        self.assertNotIn("확정한 뒤 내용이 바뀐 페이지", self.changeling("status").stdout, "찾는 말은 확정한 내용이 아니다")
        self.assertIn("proc-launch-review › 구현", self.ask("s1", "배송 알림 붙여 줘"))
        self.edit(self.BOOK, "3초 이하로 건다", "5초 이하로 건다")
        self.assertIn("확정한 뒤 내용이 바뀐 페이지: proc-launch-review", self.changeling("status").stdout)
        self.assertIn("proc-launch-review › 구현 (확정한 뒤 내용이 바뀌었다. 바뀐 줄은 미확인으로 다룬다)",
                      self.ask("s2", "배송 알림 기능을 구현해 줘"))

    def test_work_without_words_or_criteria_cannot_be_confirmed(self):
        self.book("### 구현\n- 새 동작은 플래그 뒤에 둔다\n\n### 코드 리뷰\n찾는 말: 코드 리뷰\n\n", confirm=False)
        r = self.changeling("promote", "proc-launch-review", "--by", "user", "--note", "이 기준이 맞아", ok=False)
        self.assertIn("'### 구현'에 찾는 말이 없습니다", r.stderr)
        self.assertIn("'### 코드 리뷰' 아래에 기준이 없습니다", r.stderr)
        self.assertEqual(self.changeling("criteria").stdout.strip(),
                         "이 일에서 지킬 기준이 없습니다. 확정된 플레이북에 '## 다른 일에서 지킬 기준' 절이 아직 없습니다.")

    def test_the_words_of_other_work_do_not_call_the_playbook_itself(self):
        self.book()
        self.edit(self.BOOK, "찾는 말: 런치 리뷰, 출시 리뷰\n", "찾는 말: \n")
        warns = self.changeling("lint").stdout
        self.assertIn("'찾는 말:' 줄이 비었습니다", warns, "다른 일의 찾는 말이 플레이북 자신의 빈 줄을 채운 것으로 보이면 안 된다")
        self.edit(self.BOOK, "찾는 말: \n", "")
        m = load()
        book = m.Page(self.brain, self.brain / self.BOOK)
        self.assertNotIn("구현", m.twin_key(book), "자신의 찾는 말 줄이 없어도 다른 일의 말을 제 것으로 읽지 않는다")
        (self.brain / ".changeling" / "signals.jsonl").write_text("".join(
            json.dumps({"ts": f"2026-12-13T0{i}:00:00", "session_id": f"w{i}", "kind": "route",
                        "skills": ["proc-launch-review"], "by": {"proc-launch-review": "구현"}}) + "\n" for i in range(3)),
            encoding="utf-8")
        self.assertEqual(m.dead_terms(self.brain), [], "다른 일의 찾는 말을 플레이북에서 좁히라고 올리지 않는다")


class DeepLearningTest(Base):
    def lint(self):
        return self.changeling("lint", ok=False).stdout

    def test_a_new_playbook_asks_for_the_why_the_evidence_and_the_feedback_checks(self):
        path = self.new("process", "quote")
        ev = path.parent / "evidence.md"
        self.assertTrue(ev.exists(), "플레이북을 만들면 근거 파일이 함께 생긴다")
        self.assertNotIn("evidence", self.read("_index.md"), "근거 파일은 페이지로 세지 않는다")
        out = self.lint()
        self.assertIn("'## 왜 하는가'가 비어 있습니다", out)
        self.assertIn("'찾는 말:' 줄이 비었습니다", out)
        body = path.read_text(encoding="utf-8")
        body = body.replace("찾는 말: \n", "찾는 말: 견적 보내는 법, 가격 제안서\n")
        body = body.replace("(이 일이 지키려는 것, 누구에게 어떤 가치를 주는지, 잘못되면 생기는 일)",
                            "고객이 가격을 믿고 결정하게 한다. 틀린 견적은 계약 뒤 분쟁이 된다.")
        body = body.replace("1. \n", "1. 할인율을 승인표와 맞춘다\n   왜: 권한 밖 할인은 계약이 무효가 된다\n2. 부가세를 따로 적는다\n")
        path.write_text(body, encoding="utf-8")
        out = self.lint()
        self.assertNotIn("왜 하는가", out)
        self.assertNotIn("찾는 말", out)
        self.assertIn("단계 2개 가운데 1개에만 '왜:'가 있습니다", out)
        ev.write_text(ev.read_text(encoding="utf-8") + '- F1: "유효기간이 빠졌어요" (사례 2, 팀장, 2026-01-05) → 점검: 유효기간\n'
                      '- F2: "부가세 별도 표기" (사례 3)\n', encoding="utf-8")
        self.assertIn("피드백 F1, F2이(가) '끝내기 전 점검'에 반영되지 않았습니다", self.lint())
        path.write_text(path.read_text(encoding="utf-8").replace(
            "- [ ] \n", "- [ ] 유효기간을 적었다 (F1)\n- [ ] 부가세 별도라고 적었다 (F2)\n").replace(
            "2. 부가세를 따로 적는다\n", "2. 부가세를 따로 적는다\n   왜: 고객 회계가 공급가액으로 처리한다\n"), encoding="utf-8")
        out = self.lint()
        self.assertNotIn("proc-quote", out, out)

    def test_questions_left_without_digging_are_counted_and_become_upkeep_work(self):
        path = self.new("domain", "tax")
        path.write_text(path.read_text(encoding="utf-8").replace("찾는 말: \n", "찾는 말: 세금 신고\n")
                        + "- [?] 전자세금계산서 발급 기한은?\n"
                        "- [?] 우리 회사 담당자는 누구인가 (찾아본 곳: 두뇌 검색 '세금 담당', sources 12건, 웹 조사 불가: 사내 정보)\n",
                        encoding="utf-8")
        self.assertIn("찾아본 곳을 적지 않은 [?]가 1줄", self.lint())
        out = self.changeling("questions").stdout
        self.assertIn("! domain/tax.md: - [?] 전자세금계산서", out)
        self.assertIn("· domain/tax.md: - [?] 우리 회사 담당자", out)
        self.assertIn("열린 질문 2줄 (! 찾아본 곳을 적지 않은 것 1줄)", out)
        self.assertNotIn("우리 회사 담당자", self.changeling("questions", "--undug").stdout)
        self.assertIn("찾아보지 않고 남긴 질문 1줄", self.changeling("maintain", "--why").stdout)
        self.assertIn("열린 질문: [?] 2줄 (찾아본 곳을 적지 않은 것 1줄)", self.changeling("status").stdout)
        # 한 번 파 본 페이지는 다시 바뀔 때까지 정리할 일로 잡지 않는다(끝없이 되풀이하지 않게)
        st = self.brain / ".changeling" / "state.json"
        st.write_text(json.dumps({"maintain_ok_at": (dt.datetime.now().astimezone() + dt.timedelta(seconds=5)).isoformat()}),
                      encoding="utf-8")
        self.assertNotIn("찾아보지 않고", self.changeling("maintain", "--why").stdout)

    def test_a_rule_without_a_reason_is_flagged(self):
        rules = self.brain / "rules.md"
        rules.write_text(rules.read_text(encoding="utf-8") + "- 보고서 숫자는 원본과 대조한다\n"
                         "- 견적에는 유효기간을 적는다. 왜: 기한 없는 견적은 예전 가격으로 계약을 요구받는다\n", encoding="utf-8")
        self.assertIn("규칙 1줄에 '왜:'가 없습니다", self.lint())


class SettleTest(Base):
    def test_ref_intake_records_where_the_original_is_without_copying_it(self):
        doc = self.tmp / "docs" / "가격표 2026.xlsx"
        doc.parent.mkdir()
        doc.write_bytes(b"PK\x03\x04 not a real workbook")
        out = self.changeling("intake", str(doc), "--ref", "--slug", "price-2026", "--trust", "internal").stdout.strip()
        card = Path(out).read_text(encoding="utf-8")
        self.assertIn(f"ref: {doc}", card)
        self.assertIn("status: unread", card)
        self.assertRegex(card, r"origin_sha: [0-9a-f]{12}")
        self.assertTrue(doc.exists())
        self.assertEqual(list((self.brain / "sources" / "raw").glob("*price*")), [], "자리만 적고 복사하지 않는다")
        self.assertIn("오류 0건", self.changeling("lint").stdout)

    def bump(self, path, text=None):
        """파일을 고치고 수정 시각을 확실히 다르게 한다(같은 초 안에 고쳐도 시각이 달라지게)."""
        if text is not None:
            path.write_text(text, encoding="utf-8")
        t = path.stat().st_mtime + 5
        os.utime(path, (t, t))

    def test_a_changed_original_is_noticed_and_taken_again_without_losing_the_old_copy(self):
        doc = self.tmp / "docs" / "환불규정.md"
        doc.parent.mkdir()
        doc.write_text("50만원이 넘으면 재무팀장도 승인한다.\n", encoding="utf-8")
        self.config(maintain_hours=0)  # 묵히지 않고 바로 정리할 일로 잡는다
        self.changeling("intake", str(doc), "--slug", "refund-rule", "--trust", "authoritative")
        card = self.brain / "sources" / "refund-rule.md"
        self.assertIn(f"origin: {doc.resolve()}", card.read_text(encoding="utf-8"), "두뇌 밖에서 온 파일은 원래 자리를 적는다")
        first = sorted((self.brain / "sources" / "raw").glob("*refund-rule*"))
        self.assertEqual(len(first), 1)
        self.assertNotIn("원본이 바뀐 자료", self.changeling("maintain", "--why").stdout)
        self.bump(doc)  # 내용은 그대로, 수정 시각만 바뀜
        self.assertNotIn("원본이 바뀐 자료", self.changeling("maintain", "--why").stdout, "내용이 같으면 바뀐 것이 아니다")
        self.bump(doc, "30만원이 넘으면 재무팀장도 승인한다.\n")
        self.assertIn("원본이 바뀐 자료 refund-rule", self.changeling("maintain", "--why").stdout)
        out = self.changeling("intake", "refund-rule", "--again").stdout
        self.assertIn("다시 받음", out)
        copies = sorted((self.brain / "sources" / "raw").glob("*refund-rule*"))
        self.assertEqual(len(copies), 2, "새 사본을 받고 옛 사본은 남긴다")
        self.assertIn("50만원", first[0].read_text(encoding="utf-8"))
        text = card.read_text(encoding="utf-8")
        newest = [c for c in copies if c != first[0]][0]
        self.assertIn(f"raw: sources/raw/{newest.name}", text)
        self.assertIn("status: unread", text, "다시 읽어야 한다")
        self.assertNotIn("원본이 바뀐 자료", self.changeling("maintain", "--why").stdout)
        self.assertIn("오류 0건", self.changeling("lint").stdout)

    def test_a_changed_original_that_was_only_referenced_is_noticed_too(self):
        doc = self.tmp / "docs" / "가격표.md"
        doc.parent.mkdir()
        doc.write_text("프로 88,000원\n", encoding="utf-8")
        self.config(maintain_hours=0)
        self.changeling("intake", str(doc), "--ref", "--slug", "price-list")
        self.bump(doc, "프로 99,000원\n")
        self.assertNotIn("받은 뒤 원본이 바뀐 자료", self.context("session-start", {"session_id": "s0", "cwd": str(self.tmp), "source": "startup"}),
                         "훅은 원본 파일을 건드리지 않는다. 뒤에서 도는 명령이 찾아 적어 둔 것만 읽는다")
        self.assertIn("원본이 바뀐 자료 price-list", self.changeling("maintain", "--why").stdout)
        self.assertIn("밀린 일: 원본이 바뀐 자료 price-list", self.changeling("status").stdout)
        ctx = self.context("session-start", {"session_id": "s1", "cwd": str(self.tmp), "source": "startup"})
        self.assertIn(f"받은 뒤 원본이 바뀐 자료(이 자료에서 온 값을 쓸 때는 원본을 다시 열어 본다): price-list ({doc.resolve()})", ctx)
        self.assertIn("지문만 새로", self.changeling("intake", "price-list", "--again").stdout)
        self.assertNotIn("받은 뒤 원본이 바뀐 자료", self.context("session-start", {"session_id": "s2", "cwd": str(self.tmp), "source": "startup"}))
        self.assertEqual(list((self.brain / "sources" / "raw").glob("*price-list*")), [], "자리만 적은 카드는 다시 받아도 복사하지 않는다")
        self.assertNotIn("원본이 바뀐 자료", self.changeling("maintain", "--why").stdout)
        doc.unlink()  # 원본이 없어진 것은 바뀐 것으로 치지 않는다
        self.assertNotIn("원본이 바뀐 자료", self.changeling("maintain", "--why").stdout)
        self.assertIn("원본이 없습니다", self.changeling("intake", "price-list", "--again", ok=False).stderr)

    def test_a_changed_original_rides_along_with_other_work_or_waits_six_hours(self):
        """날마다 고치는 노트를 받아 두어도 고칠 때마다 뒤 정리가 뜨지는 않는다."""
        doc = self.tmp / "docs" / "가격표.md"
        doc.parent.mkdir()
        doc.write_text("프로 88,000원\n", encoding="utf-8")
        self.changeling("intake", str(doc), "--ref", "--slug", "price-list")
        self.bump(doc, "프로 99,000원\n")
        self.assertNotIn("원본이 바뀐 자료", self.changeling("maintain", "--why").stdout, "방금 바뀐 것만으로는 정리를 띄우지 않는다")
        self.assertIn("받은 뒤 원본이 바뀐 자료(다음 정리 때 다시 읽는다): price-list", self.changeling("status").stdout)
        ctx = self.context("session-start", {"session_id": "s1", "cwd": str(self.tmp), "source": "startup"})
        self.assertIn("받은 뒤 원본이 바뀐 자료(이 자료에서 온 값을 쓸 때는 원본을 다시 열어 본다): price-list", ctx, "그 사이의 세션에는 알린다")
        memo = self.brain / "inbox" / "memo.txt"
        memo.write_text("회의 메모\n", encoding="utf-8")
        why = self.changeling("maintain", "--why").stdout
        self.assertIn("inbox 파일 1개", why)
        self.assertIn("원본이 바뀐 자료 price-list", why, "다른 일로 정리가 돌 때 함께 읽는다")
        memo.unlink()
        self.assertNotIn("원본이 바뀐 자료", self.changeling("maintain", "--why").stdout)
        statep = self.brain / ".changeling" / "state.json"
        st = json.loads(statep.read_text(encoding="utf-8"))
        first = st["origins_moved"]["price-list"][1]
        self.bump(doc, "프로 101,000원\n")
        self.changeling("maintain", "--why")
        st = json.loads(statep.read_text(encoding="utf-8"))
        self.assertEqual(st["origins_moved"]["price-list"][1], first, "또 바뀌어도 처음 본 때부터 센다")
        ago = (dt.datetime.now().astimezone() - dt.timedelta(hours=7)).isoformat(timespec="seconds")
        st["origins_moved"]["price-list"][1] = ago
        statep.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
        self.assertIn("원본이 바뀐 자료 price-list", self.changeling("maintain", "--why").stdout, "여섯 시간이 지나면 혼자서도 정리할 일이 된다")
        self.assertIn("밀린 일: 원본이 바뀐 자료 price-list", self.changeling("status").stdout)

    def test_a_card_without_a_local_original_cannot_be_taken_again(self):
        (self.brain / "inbox" / "memo.txt").write_text("회의 메모\n", encoding="utf-8")
        self.changeling("intake", "inbox/memo.txt")
        r = self.changeling("intake", "memo", "--again", ok=False)
        self.assertIn("지문을 적어 둔 출처 카드가 아닙니다", r.stderr)

    def test_a_waiting_place_in_the_settle_table_must_be_a_full_path(self):
        there = self.tmp / "old" / "운영자료"
        there.mkdir(parents=True)
        task = Path(self.changeling("new", "task", "settle", "--desc", "정착", "--set", "auto=settle").stdout.strip())
        rows = ("| 곳 | 무엇이 있나 | 몇 개 | 상태 | 메모 |\n|---|---|---|---|---|\n"
                "| Documents/영업자료 | 견적 | 2 | 들임 | |\n"
                "| Documents/운영자료 | 운영 문서 | 1 | 대기 | |\n"
                "| AGENTS.md | 지침 | 1 | 대기 | |\n"
                f"| `{there}` | 장애-대응.txt | 1 | 대기 | |\n"
                "| 지난 세션 기록 90일 | 대화 | 40 | 대기 | |\n")
        task.write_text(task.read_text(encoding="utf-8").replace("## 계획\n", "## 계획\n" + rows), encoding="utf-8")
        out = self.changeling("lint").stdout
        self.assertIn("정착 표의 대기 줄 'Documents/운영자료'", out)
        self.assertIn("정착 표의 대기 줄 'AGENTS.md'", out)
        self.assertEqual(out.count("정착 표의 대기 줄"), 2, "끝난 줄, 있는 전체 경로, 경로가 아닌 줄은 경고하지 않는다")
        self.assertIn("오류 0건", out)

    def test_credentials_and_hidden_folders_are_refused_by_the_preapproved_commands(self):
        hidden = self.tmp / ".aws" / "notes.html"
        hidden.parent.mkdir()
        hidden.write_text("<p>secret</p>", encoding="utf-8")
        keyfile = self.tmp / "docs" / "id_rsa"
        keyfile.parent.mkdir()
        keyfile.write_text("x", encoding="utf-8")
        for bad in (hidden, keyfile):
            for extra in ((), ("--ref",)):
                r = self.changeling("intake", str(bad), *extra, ok=False)
                self.assertIn("받지 않습니다", r.stderr, bad)
        self.assertIn("받지 않습니다", self.changeling("extract", str(hidden), ok=False).stderr)
        self.assertEqual(sorted(f.name for f in (self.brain / "sources").glob("*.md")), ["README.md", "_index.md"])
        keynote = self.tmp / "docs" / "발표.key"
        keynote.write_bytes(b"PK\x03\x04")
        self.assertEqual(self.changeling("intake", str(keynote), "--ref", "--slug", "deck").returncode, 0,
                         "Keynote 문서(.key)는 열쇠 파일이 아니다")

    def test_extract_reads_office_documents_but_leaves_plain_text_to_the_read_tool(self):
        page = self.tmp / "docs" / "규정.html"
        page.parent.mkdir()
        page.write_text(f"<html><body><h1>출장 규정</h1><p>출장비는 5일 안에 정산한다. key {FAKE_KEY}</p></body></html>",
                        encoding="utf-8")
        out = self.changeling("extract", str(page)).stdout
        self.assertIn("출장비는 5일 안에 정산한다", out)
        self.assertNotIn(FAKE_KEY, out, "문서 안의 비밀값은 가려서 낸다")
        note = self.tmp / "docs" / "memo.txt"
        note.write_text("메모", encoding="utf-8")
        r = self.changeling("extract", str(note), ok=False)
        self.assertEqual(r.returncode, 2)
        self.assertIn("Read 도구로 읽습니다", r.stderr)

    def test_survey_lists_where_documents_are_without_reading_them(self):
        home = self.tmp / "fakehome"  # 진짜 홈을 훑지 않게 한다
        docs = home / "Documents" / "계약"
        docs.mkdir(parents=True)
        for i in range(6):
            (docs / f"표준계약서-{i}.docx").write_bytes(b"PK")
        env = dict(self.env, HOME=str(home))
        res = json.loads(self.changeling("survey", "--json", env=env).stdout)
        self.assertIsInstance(res, dict)
        out = self.changeling("survey", env=env).stdout
        self.assertIn("내용은 읽지 않았다", out)
        self.assertIn(str(docs), out, "문서가 모여 있는 폴더를 알려 준다")
        self.assertNotIn(str(Path.home() / ".codex"), out)
        out = self.changeling("survey", env=dict(self.env, CHANGELING_SURVEY_HOME=str(home))).stdout
        self.assertIn(str(docs), out, "HOME 을 바꾸지 못하는 실제 세션 점검에서는 이 변수로 훑을 홈을 돌린다")
        self.assertIn("흩어진 문서 0개", out)
        for sub, name in (("영업자료/2026/1분기", "견적.docx"), ("영업자료/2026/2분기", "견적.docx"), ("운영자료", "장애-대응.txt")):
            (home / "Documents" / sub).mkdir(parents=True, exist_ok=True)
            (home / "Documents" / sub / name).write_bytes(b"PK")
        out = self.changeling("survey", env=env).stdout
        self.assertIn("문서가 한두 개뿐인 폴더 3곳에 3개가 더 있다", out, "한두 개씩 흩어진 문서도 빠뜨리지 않고 알려 준다")
        self.assertIn(f"- {home / 'Documents' / '영업자료' / '2026'} 아래 — 문서 2개 · 폴더 2곳", out,
                      "윗 폴더(훑는 곳에서 두 단계까지)로 묶어 고를 수 있게 한다")
        self.assertIn(f"- {home / 'Documents' / '운영자료'} 아래 — 문서 1개 · 폴더 1곳", out)

    def test_remaining_processes_are_learned_one_by_one_in_the_background(self):
        """첫 설정이 그 자리에서 배우지 않은 회사 일은 '프로세스 배우기' 표에 남고, 대기인 줄이 있는 동안 뒤 정리가 이어서 배운다.
        자료 칸이 이 컴퓨터의 전체 경로가 아니면 검사가 알린다(뒤 정리는 이 표만 읽는다)."""
        docs = self.tmp / "ws" / "docs"
        (docs / "postmortems").mkdir(parents=True)
        (self.tmp / "ws" / "reviews").mkdir(parents=True)
        path = Path(self.changeling("new", "task", "learn-processes", "--desc", "남은 회사 일 배우기", "--set", "auto=learn").stdout.strip())
        table = ("| 일 | 자료 | 상태 | 메모 |\n|---|---|---|---|\n"
                 f"| 포스트모템 | {docs / 'postmortems'} | 대기 | 지난 포스트모템 2건과 리뷰 의견 |\n"
                 f"| 코드 리뷰 | {self.tmp / 'ws' / 'reviews'}, reviews/pr-1203.md | 대기 | 내보낸 PR 리뷰 의견 |\n")
        path.write_text(path.read_text(encoding="utf-8").replace("## 계획\n\n", "## 계획\n\n" + table, 1), encoding="utf-8")
        self.assertIn(f"프로세스 배우기 이어서 work/active/{path.name}", self.changeling("maintain", "--why").stdout)
        lint = self.changeling("lint").stdout
        self.assertIn("프로세스 배우기 표의 대기 줄 'reviews/pr-1203.md'", lint)
        self.assertNotIn(str(docs / "postmortems") + "'", lint, "전체 경로는 알리지 않는다")
        path.write_text(path.read_text(encoding="utf-8").replace("| 대기 |", "| 초안 |"), encoding="utf-8")
        self.assertNotIn("프로세스 배우기 이어서", self.changeling("maintain", "--why").stdout, "다 배우면 더 돌지 않는다")
        path.write_text(path.read_text(encoding="utf-8").replace("| 코드 리뷰 |", "| 스크럼 |  | 대기 | 자료 없음 |\n| 코드 리뷰 |", 1),
                        encoding="utf-8")
        self.assertNotIn("프로세스 배우기 이어서", self.changeling("maintain", "--why").stdout, "자료 칸이 빈 줄로는 돌지 않는다")
        self.assertIn("자료 칸이 빈 대기 줄", self.changeling("lint").stdout)
        path.write_text(path.read_text(encoding="utf-8").replace("| 일 | 자료 | 상태 | 메모 |", "| 일 | 자료 경로 | 상태 | 메모 |"), encoding="utf-8")
        self.assertIn("머리 줄에 '자료'와 '상태' 칸이 없어", self.changeling("lint").stdout, "다른 머리 줄은 말없이 서지 않고 알린다")

    def test_backfill_skips_sessions_run_by_scripts(self):
        proj = self.claude / "projects" / "-Users-me-work"
        proj.mkdir(parents=True)
        for name, entry in (("human", "cli"), ("script", "sdk-cli")):
            (proj / f"{name}.jsonl").write_text(json.dumps({"type": "user", "entrypoint": entry, "message": {"content": "가" * 30000}})
                                                + "\n", encoding="utf-8")
        self.assertIn("지난 세션 1개를 정리 대기에 넣었습니다", self.changeling("queue", "backfill").stdout)
        self.assertIn('"session_id": "human"', self.read(".changeling/queue.jsonl"))

    def test_backfill_queues_past_sessions_but_not_the_upkeep_sessions_themselves(self):
        proj = self.claude / "projects"
        own = "".join(ch if ch.isalnum() else "-" for ch in str(self.brain))
        big = json.dumps({"type": "user", "message": {"content": "가" * 30000}}) + "\n"
        for folder, name, text in (("-Users-me-work", "past1", big), ("-Users-me-work", "tiny", "{}\n"),
                                   (own, "upkeep", big), (own + "--changeling-scout", "scout", big)):
            (proj / folder).mkdir(parents=True, exist_ok=True)
            (proj / folder / f"{name}.jsonl").write_text(text, encoding="utf-8")
        self.assertIn("지난 세션 1개를 정리 대기에 넣었습니다", self.changeling("queue", "backfill").stdout)
        q = self.read(".changeling/queue.jsonl")
        self.assertIn('"session_id": "past1"', q)
        self.assertIn('"reason": "backfill"', q)
        self.assertIn("지난 세션 0개", self.changeling("queue", "backfill").stdout, "이미 넣은 세션은 다시 넣지 않는다")


class ViewTest(Base):
    def test_view_file_carries_what_the_panel_shows(self):
        self.new("task", "launch-plan")
        (self.brain / "inbox" / "memo.txt").write_text("읽을 것", encoding="utf-8")
        view = json.loads(self.changeling("view").stdout)
        self.assertEqual(json.loads((self.tmp / "home" / "view.json").read_text(encoding="utf-8"))["tasks"], view["tasks"])
        self.assertEqual((view["v"], view["brain"], view["inbox"], view["queue"]), (1, str(self.brain), 1, 0))
        self.assertEqual((view["tasks"][0]["status"], view["tasks"][0]["slug"][11:]), ("wip", "launch-plan"))
        self.assertEqual(sorted(view["pending"]), ["candidates", "conflicts", "drifted", "unverified", "working"])
        self.assertEqual((view["maintain"]["mode"], view["maintain"]["fails"], view["maintain"]["running_until"]),
                         ("auto", 0, None))
        self.assertIn("inbox 파일 1개", view["due"])
        self.assertTrue(any(r["kind"] == "new" for r in view["recent"]))


class ModelsTest(Base):
    def models(self, action):
        return subprocess.run([sys.executable, str(MODELS), action], capture_output=True, text=True, env=self.env)

    def test_saver_changes_only_two_keys_and_restore_puts_them_back(self):
        sp = self.claude / "settings.json"
        sp.parent.mkdir(parents=True, exist_ok=True)
        before = {"model": "opus", "effortLevel": "xhigh", "theme": "dark"}
        sp.write_text(json.dumps(before), encoding="utf-8")
        shown = self.models("show").stdout
        self.assertIn("model: opus", shown)
        self.assertIn("model: opus → sonnet; advisorModel: (없음) → opus", shown)
        self.assertEqual(json.loads(sp.read_text(encoding="utf-8")), before, "show 는 아무것도 바꾸지 않는다")
        self.assertIn("절약 구성으로 바꿨습니다", self.models("saver").stdout)
        self.assertEqual(json.loads(sp.read_text(encoding="utf-8")),
                         {"model": "sonnet", "advisorModel": "opus", "effortLevel": "xhigh", "theme": "dark"})
        self.assertIn("바꿀 것이 없습니다", self.models("saver").stdout)
        self.assertEqual(json.loads((self.claude / "settings.json.before-changeling").read_text(encoding="utf-8")), before)
        self.assertIn("되돌렸습니다", self.models("restore").stdout)
        self.assertEqual(json.loads(sp.read_text(encoding="utf-8")), before)
        self.assertIn("되돌릴 것이 없습니다", self.models("restore").stdout)

    def test_restore_leaves_a_value_the_user_changed_afterwards(self):
        sp = self.claude / "settings.json"
        self.models("saver")
        s = json.loads(sp.read_text(encoding="utf-8"))
        self.assertEqual(s, {"model": "sonnet", "advisorModel": "opus"})
        s["model"] = "fable"
        sp.write_text(json.dumps(s), encoding="utf-8")
        out = self.models("restore").stdout
        self.assertIn("model: 지금 값 fable", out)
        self.assertEqual(json.loads(sp.read_text(encoding="utf-8")), {"model": "fable"})

    def test_restore_removes_a_settings_file_that_saver_created(self):
        self.models("saver")
        self.models("restore")
        self.assertFalse((self.claude / "settings.json").exists())

    def test_a_settings_file_that_is_not_json_is_left_alone(self):
        sp = self.claude / "settings.json"
        sp.parent.mkdir(parents=True, exist_ok=True)
        sp.write_text("{ not json", encoding="utf-8")
        self.assertNotEqual(self.models("saver").returncode, 0)
        self.assertEqual(sp.read_text(encoding="utf-8"), "{ not json")


class GuardTest(WithFakeClaude):
    """뒤에서 도는 세션이 사용자 몰래 돈을 쓰거나, 배운 것을 지우거나, 스스로 확정하지 못하게 하는 장치."""

    def test_a_fable_model_is_never_used_in_the_background(self):
        (self.brain / "inbox" / "memo.txt").write_text("읽을 것", encoding="utf-8")
        self.config(maintain_model="claude-fable-5-2")
        self.changeling("maintain")
        self.assertEqual(self.flag(self.calls()[0]["argv"], "--model"), ["sonnet"])
        self.assertIn("Fable 로 적혀 있어 sonnet 으로", self.changeling("doctor", ok=False).stdout)

    def test_an_api_key_in_the_shell_is_not_billed_when_a_subscription_login_exists(self):
        (self.brain / "inbox" / "memo.txt").write_text("읽을 것", encoding="utf-8")
        self.changeling("maintain", env=dict(self.env, ANTHROPIC_API_KEY=FAKE_KEY))
        c = self.calls()
        self.assertEqual((len(c), c[0]["key"]), (1, False), "구독 로그인이 있으면 키를 빼고 띄운다")
        self.assertFalse(self.runs()[0]["metered"])

    def test_a_metered_environment_waits_for_the_users_ok(self):
        (self.brain / "inbox" / "memo.txt").write_text("읽을 것", encoding="utf-8")
        env = dict(self.env, ANTHROPIC_API_KEY=FAKE_KEY, FAKE_AUTH='{"loggedIn": false}')
        self.changeling("maintain", env=env)
        self.assertEqual(self.calls(), [], "쓴 만큼 과금되는 환경에서는 허락 전에 돌지 않는다")
        self.assertEqual(self.st()["metered_hold"], time.strftime("%Y-%m-%d"))
        self.assertFalse((self.brain / ".changeling" / "maintain.jsonl").exists(), "실패로 세지 않는다")
        ctx = json.loads(self.hook("session-start", env=env))["hookSpecificOutput"]["additionalContext"]
        self.assertIn("쓴 만큼 과금된다", ctx)
        self.assertIn("정리할 것: inbox 파일 1개", ctx, "그동안은 세션 안에서 정리한다")
        again = json.loads(self.hook("session-start", env=env))["hookSpecificOutput"]["additionalContext"]
        self.assertNotIn("쓴 만큼 과금된다", again, "묻는 말은 한 번만 싣는다")
        self.assertIn("쓴 만큼 과금됩니다", self.changeling("maintain", "--force", ok=False, env=env).stderr)
        self.changeling("init", "--metered-ok", "yes", env=env)
        self.changeling("maintain", env=env)
        c = self.calls()
        self.assertEqual((len(c), c[0]["key"]), (1, True))
        self.assertEqual(self.flag(c[0]["argv"], "--max-budget-usd"), ["1.0"], "허락한 뒤에도 실행마다 상한을 둔다")
        self.assertTrue(self.runs()[0]["metered"])
        self.assertIsNone(self.st()["metered_hold"])

    def test_a_company_cloud_account_counts_as_metered(self):
        (self.brain / "inbox" / "memo.txt").write_text("읽을 것", encoding="utf-8")
        self.changeling("maintain", env=dict(self.env, CLAUDE_CODE_USE_BEDROCK="1"))
        self.assertEqual(self.calls(), [])

    def test_one_run_is_one_commit_and_a_big_deletion_is_flagged(self):
        if not shutil.which("git"):
            self.skipTest("git 없음")
        page = self.new("domain", "big")
        page.write_text(page.read_text(encoding="utf-8") + "".join(f"- 사실 {i} (출처: 문서)\n" for i in range(40)), encoding="utf-8")
        (self.brain / "inbox" / "memo.txt").write_text("읽을 것", encoding="utf-8")
        self.changeling("maintain", env=dict(self.env, FAKE_MODE="wipe"))
        log = subprocess.run(["git", "log", "--format=%s"], cwd=self.brain, env=self.env, capture_output=True, text=True).stdout
        self.assertEqual(log.splitlines()[:2], ["자동 정리: inbox 파일 1개", "자동 정리 전"], "실행 앞뒤가 커밋으로 남아 되돌릴 수 있다")
        self.assertTrue(self.st()["maintain_wiped"][0].startswith("domain/big.md −"), self.st()["maintain_wiped"])
        self.assertIn("많이 지운 페이지(확인 필요): domain/big.md", self.changeling("status").stdout)
        self.assertIn("많이 지운 페이지", self.read("log.md"))
        told = self.context("session-start")
        self.assertIn("줄을 많이 지운 페이지: domain/big.md", told, "사용자가 현황을 열지 않아도 다음 세션이 확인한다")
        self.assertIn(" HEAD -- <파일>", told)
        self.assertNotIn("줄을 많이 지운 페이지", self.context("session-start"), "한 번만 알린다")
        (self.brain / "inbox" / "memo2.txt").write_text("읽을 것", encoding="utf-8")
        self.changeling("maintain", "--force")
        self.assertIsNone(self.st()["maintain_wiped"], "다음 실행이 멀쩡하면 표시를 지운다")

    def test_an_old_excerpt_with_a_secret_is_masked_again_instead_of_stopping_commits(self):
        """검사가 넓어지기 전에 만든 발췌본에 비밀값이 남아 있어도 자동 커밋이 멈추지 않는다: 발췌본만 다시 가린다.
        커밋하지 않는 .changeling 은 보지 않는다. 그 밖의 파일에 비밀값이 있어 멈추면 세션 시작 글이 알린다."""
        if not shutil.which("git"):
            self.skipTest("git 없음")
        jwt = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U"
        old = self.brain / "sources" / "raw" / "sessions" / "old.md"
        old.parent.mkdir(parents=True, exist_ok=True)
        old.write_text(f"# 세션 발췌본\n\n### 사용자 2026-01-05T10:00\nDB_PASSWORD=S3cr3tPassw0rd2024\ncurl -H 'Authorization: Bearer {jwt}'\n",
                       encoding="utf-8")
        (self.brain / ".changeling" / "signals.jsonl").write_text(
            json.dumps({"kind": "correction", "text": "GITLAB_TOKEN=glpat-AbCdEfGhIjKlMnOpQrSt"}) + "\n", encoding="utf-8")
        (self.brain / "inbox" / "memo.txt").write_text("읽을 것", encoding="utf-8")
        self.changeling("maintain")
        log = subprocess.run(["git", "log", "--format=%s"], cwd=self.brain, env=self.env, capture_output=True, text=True).stdout
        self.assertEqual(log.splitlines()[:2], ["자동 정리: inbox 파일 1개", "자동 정리 전"], "자동 커밋이 멈추지 않는다")
        text = old.read_text(encoding="utf-8")
        self.assertNotIn("S3cr3tPassw0rd2024", text)
        self.assertNotIn(jwt, text)
        self.assertIn("Bearer [REDACTED]", text)
        self.assertNotIn("자동 커밋이 멈춰", self.context("session-start"))
        page = self.new("domain", "deploy")
        page.write_text(page.read_text(encoding="utf-8") + "\nDB_PASSWORD=S3cr3tPassw0rd2024\n", encoding="utf-8")
        (self.brain / "inbox" / "memo2.txt").write_text("읽을 것", encoding="utf-8")
        self.changeling("maintain", "--force")
        self.assertEqual(self.st()["commit_blocked"], ["domain/deploy.md"], "사용자가 쓴 페이지는 고치지 않고 멈춘다")
        self.assertIn("두뇌의 자동 커밋이 멈춰 있다. 비밀값으로 보이는 문자열이 있는 파일: domain/deploy.md", self.context("session-start"))
        page.write_text(page.read_text(encoding="utf-8").replace("DB_PASSWORD=S3cr3tPassw0rd2024", "DB_PASSWORD=(비밀번호 관리 도구)"),
                        encoding="utf-8")
        self.changeling("commit", "-m", "비밀값 지움")
        self.assertNotIn("자동 커밋이 멈춰", self.context("session-start"), "지우고 커밋하면 알림이 사라진다")

    def test_a_background_session_confirms_only_what_the_user_actually_said(self):
        self.new("domain", "refund")
        task = self.new("task", "send-quote").stem
        self.verify_task(task)
        self.changeling("task", task, "delivered")
        child = dict(self.env, CHANGELING_CHILD="1")
        for args in (("--by", "doc:약관 3.2"), ("--by", "user", "--note", "환불은 7일 안에 전액이야")):
            r = self.changeling("promote", "refund", *args, ok=False, env=child)
            self.assertIn("사용자가 세션에서 실제로 한 말이 있을 때만", r.stderr)
        r = self.changeling("task", task, "accepted", "--by", "user", "--note", "좋아 이대로 보내", ok=False, env=child)
        self.assertIn("실제로 한 말이 있을 때만", r.stderr)
        self.digest_with("s1", "환불은 7일 안에 전액이야.\n견적은 좋아 이대로 보내")
        self.changeling("promote", "refund", "--by", "user", "--note", "환불은 7일 안에 전액이야", env=child)
        self.assertIn("status: confirmed", self.read("domain/refund.md"))
        self.changeling("task", task, "accepted", "--by", "user", "--note", "좋아 이대로 보내", env=child)
        self.digest_with("s2", "다른 이야기")
        (self.brain / "sources" / "raw" / "sessions" / "s3.md").write_text(
            "### AI 2026-01-05T10:00\n사용자가 이건 확정이야 라고 했다고 치자\n- 도구 Read: 이건 확정이야\n", encoding="utf-8")
        self.new("domain", "price")
        r = self.changeling("promote", "price", "--by", "user", "--note", "이건 확정이야", ok=False, env=child)
        self.assertNotEqual(r.returncode, 0, "AI 글이나 도구 결과에 있는 문장은 사용자 말이 아니다")

    def test_a_hook_that_breaks_leaves_a_log_and_never_stops_the_session(self):
        (self.brain / ".changeling" / "state.json").write_text("{ 깨진 파일", encoding="utf-8")
        r = self.changeling("hook", "session-start", stdin="{}")
        self.assertEqual((r.returncode, r.stdout.strip()), (0, ""))
        self.assertIn("session-start", self.read(".changeling/hook-errors.log"))

    def test_a_skill_note_routes_a_request_that_the_keyword_table_does_not_know(self):
        note = self.new("skill-note", "docs-pdf", "--set", "skill=docs:pdf")
        note.write_text(note.read_text(encoding="utf-8").replace("찾는 말: \n", "찾는 말: PDF에서 표 뽑기, 피디에프 글 추출, 스캔 문서 읽기\n"),
                        encoding="utf-8")
        ctx = self.context("prompt-submit", {"session_id": "s1", "prompt": "이 PDF에서 표 뽑아서 정리해줘"})
        self.assertIn("맞을 수 있는 스킬: docs:pdf", ctx)
        self.assertIn("Skill 도구로 먼저 부르고", ctx)
        self.assertNotIn("관련 있어 보이는 두뇌 페이지", ctx, "스킬 메모는 읽을 페이지가 아니라 부를 스킬로 알린다")
        self.assertIn("'찾는 말:' 줄이 비었습니다", self.changeling("lint", ok=False).stdout if self.new("skill-note", "bare") else "")

    def alias(self, slug, words, desc):
        note = self.new("skill-note", slug, "--desc", desc, "--set", f"skill={slug}")
        note.write_text(note.read_text(encoding="utf-8").replace("찾는 말: \n", f"찾는 말: {words}\n"), encoding="utf-8")

    def test_the_right_skill_is_suggested_even_when_pages_match_the_request_better(self):
        """실제 세션 점검 10단계에서 일어난 일이다. 요청의 낱말이 많이 겹치는 페이지 둘에 밀려, 찾는 말이 요청에 있는 스킬이 빠졌다."""
        lesson = self.new("lesson", "quote-amount-vat-included", "--desc", "고객에게 보내는 금액은 항상 부가세 포함으로 쓴다")
        lesson.write_text(lesson.read_text(encoding="utf-8") + '\n사용자: "고객한테 보내는 금액은 부가세 포함으로 쓰라고 했잖아. 한빛상사 견적 초안에 '
                          '또 부가세 별도로 썼어. 고쳐 놓고, 앞으로는 항상 부가세 포함으로 써."\n한빛상사 견적 초안에 "1,000,000원 (부가세 별도)"로 썼다.\n',
                          encoding="utf-8")
        page = self.new("domain", "hanbit-payment-terms", "--desc", "거래처 한빛상사 결제 조건")
        page.write_text(page.read_text(encoding="utf-8").replace("찾는 말: \n", "찾는 말: 한빛상사 결제 조건, 지급일, 마감일, 대금 지급, 월말 마감, 입금 언제\n")
                        + "\n- 한빛상사 결제 조건은 월말 마감, 다음 달 10일 지급이다. (출처: 구매팀 메모 2026-12-10, 문서) 왜: 견적·청구 일정과 입금 예정일을 "
                        "맞추는 데 쓴다. 문서에서만 안 값이라 사용자 확인 전(working)이다.\n", encoding="utf-8")
        for i in range(6):
            self.new("domain", f"topic-{i}", "--desc", f"다른 주제 {i}")
        self.alias("qf9-format", "견적서, QF-9, 견적 양식, 고객 견적", "고객 견적서 QF-9 양식")
        ctx = self.context("prompt-submit", {"session_id": "s1", "prompt": "한빛상사에 보낼 견적서 초안 써 줘. 프로 요금제 12개월, 월 88,000원."})
        self.assertIn("맞을 수 있는 스킬: qf9-format (고객 견적서 QF-9 양식)", ctx)
        self.assertIn("hanbit-payment-terms", ctx, "읽을 페이지도 그대로 알린다")
        self.assertIn("quote-amount-vat-included", ctx)

    def test_a_skill_is_called_by_its_words_and_a_short_word_must_sit_inside_one_word(self):
        self.alias("weekly-bulletin", "주보, 영업팀장 보고, QF-9, 견적서 양식 맞추기", "주보를 쓸 때")
        said = lambda text, sid: self.context("prompt-submit", {"session_id": sid, "prompt": text})
        self.assertNotIn("weekly-bulletin", said("매주 보내는 뉴스레터 제목 지어줘", "a"), '"주보"가 "매주 보내는"에 걸리면 안 된다')
        self.assertNotIn("weekly-bulletin", said("이 스킬 메모 양식이 뭐야, 언제 쓰는지도 알려줘", "b"), "메모의 본문 낱말만 겹치는 요청에는 권하지 않는다")
        self.assertIn("맞을 수 있는 스킬: weekly-bulletin", said("이번 주 주보를 써줘", "c"))
        self.assertIn("맞을 수 있는 스킬: weekly-bulletin", said("영업팀장보고용으로 숫자만 뽑아줘", "d"), "띄어 쓴 말은 붙여 써도 맞는다")
        self.assertIn("맞을 수 있는 스킬: weekly-bulletin", said("QF9로 다시 써줘", "e"), "기호가 달라도 맞는다")
        self.assertIn("맞을 수 있는 스킬: weekly-bulletin", said("견적서 양식 맞추고 다시 줘", "f"), "긴 말은 어미 하나가 달라도 맞는다")
        self.assertNotIn("weekly-bulletin", said("견적서 양식 어디 있어?", "g"), "긴 말의 앞부분만 있는 요청에는 권하지 않는다")

    def test_a_short_route_keyword_must_sit_inside_one_word(self):
        """낱말 표도 메모의 찾는 말과 같은 규칙으로 맞춘다. 짧은 키워드가 낱말 사이에 걸치면 엉뚱한 스킬이 권해진다."""
        self.assertNotIn("learn-domain", self.context("prompt-submit", {"session_id": "r1", "prompt": "이것도 메인 화면에 넣어줘"}))
        self.assertIn("changeling:learn-domain", self.context("prompt-submit", {"session_id": "r2", "prompt": "우리 도메인부터 배워 둬"}))
        self.assertIn("changeling:intake", self.context("prompt-submit", {"session_id": "r3", "prompt": "이 글 참고 자료로 저장해 둬"}),
                      "긴 키워드는 띄어쓰기가 달라도 맞는다")

    def routes_of(self, sid):
        return [x for x in map(json.loads, self.read(".changeling/signals.jsonl").splitlines())
                if x.get("kind") == "route" and x.get("session_id") == sid]

    def queued(self, *sids):
        (self.brain / ".changeling" / "queue.jsonl").write_text("".join(json.dumps(
            {"ts": "2026-12-13T10:00:00+09:00", "session_id": s, "transcript_path": "/nonexistent", "cwd": "", "reason": "other"})
            + "\n" for s in sids), encoding="utf-8")

    def test_a_skill_used_without_being_suggested_is_marked_for_the_session_that_used_it(self):
        """제안 없이 쓰인 스킬은 그 일을 시킨 말이 찾는 말에 없었다는 뜻이다. 뒤 정리가 그 세션을 볼 때 알 수 있게 대기 목록에 적는다."""
        self.alias("qf9-format", "견적서, QF-9", "고객 견적서 QF-9 양식")
        self.alias("docs-pdf", "PDF, 피디에프", "PDF 파일을 다룰 때")
        note = self.brain / "skills" / "notes" / "docs-pdf.md"
        note.write_text(note.read_text(encoding="utf-8").replace("skill: docs-pdf", "skill: docs:pdf"), encoding="utf-8")
        self.assertIn("qf9-format", self.context("prompt-submit", {"session_id": "s1", "prompt": "한빛상사 견적서 초안 써 줘"}))
        self.assertEqual(self.routes_of("s1")[-1].get("by"), {"qf9-format": "견적서"}, "어떤 말이 걸렸는지 남긴다")
        self.hook("post-skill", {"session_id": "s1", "tool_input": {"skill": "qf9-format"}})
        self.assertEqual(self.hook("prompt-submit", {"session_id": "s2", "prompt": "두리상사에 줄 가격 제안서 하나 뽑아줘"}), "")
        self.hook("post-skill", {"session_id": "s2", "tool_input": {"skill": "qf9-format"}})
        self.hook("post-skill", {"session_id": "s2", "tool_input": {"skill": "changeling:intake"}})
        self.assertIn("docs:pdf", self.context("prompt-submit", {"session_id": "s3", "prompt": "이 PDF 두 개 합쳐줘"}))
        self.hook("post-skill", {"session_id": "s3", "tool_input": {"skill": "pdf"}})  # 플러그인 이름을 빼고 불렀다
        self.queued("s1", "s2", "s3")
        rows = {ln.split("\t")[0]: ln for ln in self.changeling("queue", "list").stdout.splitlines() if "\t" in ln}
        self.assertIn("제안 없이 쓴 스킬: qf9-format", rows["s2"])
        self.assertNotIn("changeling:intake", rows["s2"], "이 키트의 스킬은 절차가 서로 부르므로 세지 않는다")
        self.assertNotIn("건너뛰어도 됨", rows["s2"], "작은 세션이어도 배울 거리가 있다")
        self.assertNotIn("제안 없이", rows["s1"])
        self.assertNotIn("제안 없이", rows["s3"], "플러그인 이름을 붙이든 빼든 같은 스킬이다")
        self.assertIn("라우팅 제안 docs:pdf: 1번 제안, 그 세션에서 사용 1번", self.changeling("skills").stdout)

    def test_a_word_that_never_leads_to_use_rides_along_until_it_is_narrowed_or_kept_on_purpose(self):
        """찾는 말이 너무 넓으면 무관한 요청마다 스킬이 권해진다. 세 세션에서 그랬고 한 번도 쓰이지 않았으면 다음 정리에 얹어 알린다."""
        self.config(auto_dream="auto")
        self.alias("qf9-format", "견적서, 보내줘", "고객 견적서 QF-9 양식")
        note = self.brain / "skills" / "notes" / "qf9-format.md"
        asks = ("회의록 팀에 보내줘", "이 파일 메일로 보내줘", "초대장 다시 보내줘")
        for i, text in enumerate(asks[:2]):
            self.assertIn("qf9-format", self.context("prompt-submit", {"session_id": f"d{i}", "prompt": text}))
        self.assertNotIn("쓰이지 않은 찾는 말", self.changeling("skills").stdout, "두 세션까지는 두고 본다")
        self.assertIn("qf9-format", self.context("prompt-submit", {"session_id": "d2", "prompt": asks[2]}))
        self.assertEqual(self.routes_of("d2")[-1].get("by"), {"qf9-format": "보내줘"})
        flag = "쓰이지 않은 찾는 말 qf9-format: 보내줘 (3개 세션에서 제안, 사용 0번"
        self.assertIn(flag, self.changeling("skills").stdout)
        self.assertNotIn("찾는 말", self.changeling("maintain", "--why").stdout, "이것만으로 정리를 띄우지는 않는다")
        (self.brain / "inbox" / "memo.txt").write_text("메모", encoding="utf-8")
        self.assertIn("제안만 되고 쓰이지 않은 찾는 말 qf9-format: 보내줘", self.changeling("maintain", "--why").stdout)
        self.assertIn("qf9-format", self.context("prompt-submit", {"session_id": "d3", "prompt": "견적서 초안 써 줘"}))
        self.hook("post-skill", {"session_id": "d3", "tool_input": {"skill": "qf9-format"}})
        self.assertNotIn("견적서 (", self.changeling("skills").stdout, "쓰인 말은 올리지 않는다")
        body = note.read_text(encoding="utf-8")
        note.write_text(body + "- 2026-12-13 세션 d3에서 견적서 작성에 사용\n", encoding="utf-8")
        self.assertIn(flag, self.changeling("skills").stdout, "메모의 다른 곳을 고쳤다고 처음부터 다시 세지 않는다")
        self.assertIn("--note", self.changeling("skills", "--keep", "qf9-format", "보내줘", ok=False).stderr, "왜 남기는지 적어야 한다")
        self.changeling("skills", "--keep", "qf9-format", "보내줘", "--note", "견적서를 보내 달라는 말로 자주 온다")
        self.assertNotIn("쓰이지 않은 찾는 말", self.changeling("skills").stdout, "남기기로 하고 이유를 적으면 올리지 않는다")
        self.assertIn("찾는 말에 남김 qf9-format: 보내줘 (견적서를 보내 달라는 말로 자주 온다)", self.read("log.md"))
        (self.brain / ".changeling" / "state.json").write_text("{}", encoding="utf-8")
        self.assertIn(flag, self.changeling("skills").stdout)
        note.write_text(body.replace("견적서, 보내줘", "견적서, 견적 보내줘"), encoding="utf-8")
        self.assertNotIn("쓰이지 않은 찾는 말", self.changeling("skills").stdout, "좁히면 빠진다")
        self.assertNotIn("찾는 말", self.changeling("maintain", "--why").stdout)
        self.assertEqual(self.hook("prompt-submit", {"session_id": "d4", "prompt": asks[0]}), "", "좁힌 뒤에는 걸리지 않는다")

    def test_a_word_in_a_note_kept_under_another_name_is_still_counted(self):
        """스킬과 이름이 같은 페이지가 있어 메모가 다른 이름으로 만들어졌어도, 그 메모의 헛도는 찾는 말은 올라온다."""
        self.new("domain", "qf9-format")
        note = self.new("skill-note", "qf9-format-skill", "--desc", "고객 견적서 QF-9 양식", "--set", "skill=qf9-format")
        note.write_text(note.read_text(encoding="utf-8").replace("찾는 말: \n", "찾는 말: 견적서, 보내줘\n"), encoding="utf-8")
        for i, text in enumerate(("회의록 팀에 보내줘", "이 파일 메일로 보내줘", "초대장 다시 보내줘")):
            self.assertIn("qf9-format", self.context("prompt-submit", {"session_id": f"n{i}", "prompt": text}))
        self.assertIn("쓰이지 않은 찾는 말 qf9-format: 보내줘 (3개 세션에서 제안, 사용 0번", self.changeling("skills").stdout)

    def test_a_route_keyword_that_never_leads_to_use_is_raised_until_it_leaves_the_table(self):
        """메모가 없는 스킬(이 키트의 스킬)은 낱말 표의 키워드를 센다."""
        for i, text in enumerate(("우리 도메인 주소 연결 좀 봐줘", "도메인 만료일 언제야", "새 도메인 사야 하나")):
            self.assertIn("changeling:learn-domain", self.context("prompt-submit", {"session_id": f"k{i}", "prompt": text}))
        self.assertIn("쓰이지 않은 찾는 말 changeling:learn-domain: 도메인 (3개 세션에서 제안, 사용 0번", self.changeling("skills").stdout)
        routes = self.brain / "skills" / "routes.md"
        routes.write_text(routes.read_text(encoding="utf-8").replace("- 도메인, 업계 용어", "- 도메인 지식, 업계 용어"), encoding="utf-8")
        self.assertNotIn("쓰이지 않은 찾는 말", self.changeling("skills").stdout)

    def test_skill_suggestions_on_the_measured_requests(self):
        """GUIDE 13장의 표에서 '바꾼 뒤, 글자 검색만' 줄을 다시 잰다: 남의 스킬 메모 6장, 맞는 요청 10개, 무관한 요청 60개."""
        for slug, words, desc in (
                ("qf9-format", "견적서, QF-9, 견적 양식, 고객 견적", "고객 견적서 QF-9 양식"),
                ("nuri-weekly", "주간 보고, 주보, 주간보고 써줘, 금요일 보고, NR-7, 영업팀장 보고", "영업지원 주간 보고를 쓸 때"),
                ("docs-pdf", "PDF, 피디에프, 스캔 문서, 표 뽑기, PDF 합치기", "PDF 파일을 읽고 만들고 합칠 때"),
                ("docs-xlsx", "엑셀, xlsx, 스프레드시트, 시트 정리, 피벗", "엑셀 파일을 읽고 고치고 만들 때"),
                ("slides-deck", "발표 자료, 슬라이드, PPT, 피치덱, 장표", "발표 자료를 만들 때"),
                ("contract-review", "계약서 검토, 독소 조항, NDA, 계약 조건 확인", "계약서 조항을 검토할 때")):
            self.alias(slug, words, desc)
        asks = (("한빛상사에 보낼 견적서 초안 써 줘. 프로 요금제 12개월, 월 88,000원.", "qf9-format"),
                ("고객한테 보낼 견적 하나 만들어줘", None),  # 찾는 말에 "견적"이 없다. 의미 검색이 켜져 있으면 잡는다(0.707)
                ("QF9로 가격 제안서 뽑아줘", "qf9-format"),
                ("이번 주 주간보고 초안 써 줘", "nuri-weekly"),
                ("금요일에 팀장님께 올릴 주보 좀 써줘. 이번 주 견적 3건, 계약 1건.", "nuri-weekly"),
                ("이 PDF에서 표 뽑아서 정리해줘", "docs-pdf"),
                ("스캔한 계약서 두 개 하나로 합쳐줘", None),  # 놓친다: 메모의 말은 "PDF 합치기", "스캔 문서"다
                ("지난달 매출 엑셀에서 거래처별 합계 내줘", "docs-xlsx"),
                ("다음 주 임원 보고용 장표 다섯 장 만들어줘. 3분기 실적 중심으로.", "slides-deck"),
                ("한빛상사가 보낸 NDA 초안인데 우리한테 불리한 조항 있는지 봐줘", "contract-review"))

        def skills(text, sid):
            ctx = self.context("prompt-submit", {"session_id": sid, "prompt": text})
            return ctx.split("맞을 수 있는 스킬: ")[1].split(". 맞으면")[0] if "맞을 수 있는 스킬: " in ctx else ""

        for i, (text, want) in enumerate(asks):
            got = skills(text, f"p{i}")
            self.assertTrue(got.startswith(want + " (") and ";" not in got if want else got == "", (text, got))
        ev = CHANGELING.parent.parent / "eval" / "search"
        noise = [x.strip() for f in ("negatives.txt", "negatives-held.txt")
                 for x in (ev / f).read_text(encoding="utf-8").splitlines() if x.strip()]
        self.assertEqual(len(noise), 60)
        told = {text: got for i, text in enumerate(noise) for got in [skills(text, f"n{i}")] if got}
        self.assertEqual({k: v.split(" (")[0] for k, v in told.items()},
                         {"엑셀에서 vlookup 대신 쓸 수 있는 함수 뭐있어": "docs-xlsx", "엑셀에서 VLOOKUP 대신 쓸 수 있는 함수": "docs-xlsx",
                          "파워포인트 슬라이드 10장으로 줄여줘": "slides-deck"}, "무관한 요청에는 그 스킬이 맞는 셋에만 권한다")

    def test_a_confirmed_playbook_is_called_by_its_words_even_when_pages_match_the_request_better(self):
        """스킬 메모에서 일어난 일이 플레이북에서도 일어난다: 낱말이 더 많이 겹치는 페이지에 밀려 그 일의 플레이북이 빠진다.
        낱말 표에 줄이 없는 플레이북도 제 '찾는 말'이 요청에 있으면 권한다."""
        book = self.new("process", "quote", "--desc", "고객 견적을 낼 때")
        self.fill_playbook("proc-quote")
        book.write_text(book.read_text(encoding="utf-8").replace("찾는 말: \n", "찾는 말: 견적서, 견적 초안\n"), encoding="utf-8")
        self.changeling("promote", "proc-quote", "--by", "user", "--note", "이 순서가 맞아")
        lesson = self.new("lesson", "quote-amount-vat-included", "--desc", "고객에게 보내는 금액은 항상 부가세 포함으로 쓴다")
        lesson.write_text(lesson.read_text(encoding="utf-8") + '\n사용자: "고객한테 보내는 금액은 부가세 포함으로 쓰라고 했잖아. 한빛상사 견적 초안에 '
                          '또 부가세 별도로 썼어. 고쳐 놓고, 앞으로는 항상 부가세 포함으로 써."\n한빛상사 견적 초안에 "1,000,000원 (부가세 별도)"로 썼다.\n',
                          encoding="utf-8")
        page = self.new("domain", "hanbit-payment-terms", "--desc", "한빛상사 결제 조건(마감일·지급일)")
        page.write_text(page.read_text(encoding="utf-8").replace("찾는 말: \n", "찾는 말: 한빛상사 결제 조건, 지급일, 마감일, 대금 지급, 월말 마감, 입금 언제\n")
                        + "\n- 한빛상사 결제 조건은 월말 마감, 다음 달 10일 지급이다. (출처: 구매팀 메모 2026-12-10, 문서) 왜: 견적·청구 일정과 입금 예정일을 "
                        "맞추는 데 쓴다. 문서에서만 안 값이라 사용자 확인 전(working)이다.\n", encoding="utf-8")
        for i in range(6):
            self.new("domain", f"filler-{i}", "--desc", f"채움 {i}: 회의실 예약과 비품 신청 절차")
        ctx = self.context("prompt-submit", {"session_id": "s1", "prompt": "한빛상사에 보낼 견적서 초안 써 줘. 프로 요금제 12개월, 월 88,000원."})
        self.assertIn("맞을 수 있는 스킬: proc-quote (회사 플레이북: 고객 견적을 낼 때", ctx)
        self.assertIn("quote-amount-vat-included", ctx, "읽을 페이지도 함께 알린다")
        self.assertEqual(self.routes_of("s1")[-1].get("by"), {"proc-quote": "견적서"})
        self.assertNotIn("proc-quote", self.context("prompt-submit", {"session_id": "s2", "prompt": "회의실 예약 어떻게 해?"}))

    def test_a_confirmed_playbook_linked_as_a_skill_is_suggested_as_a_skill_not_as_a_page(self):
        self.new("process", "weekly-report", "--desc", "주간 보고를 쓸 때 쓴다. 주간보고 초안 요청에 사용한다")
        ask = {"session_id": "s1", "prompt": "이번 주 주간보고 초안 써 줘"}
        ctx = self.context("prompt-submit", ask)
        self.assertIn("관련 있어 보이는 두뇌 페이지", ctx, "확정 전에는 스킬이 아니므로 읽을 페이지로 알린다")
        self.assertNotIn("맞을 수 있는 스킬", ctx)
        self.fill_playbook("proc-weekly-report")
        self.changeling("promote", "proc-weekly-report", "--by", "user", "--note", "이 양식이 맞아")
        ctx = self.context("prompt-submit", dict(ask, session_id="s2"))
        self.assertIn("맞을 수 있는 스킬: proc-weekly-report (회사 플레이북: 주간 보고를 쓸 때 쓴다", ctx)
        self.assertIn(f"스킬로 부를 수 없으면 {self.brain / 'process/proc-weekly-report/SKILL.md'} 를 읽는다", ctx)
        self.assertNotIn("관련 있어 보이는 두뇌 페이지", ctx)


class RoutineTest(WithFakeClaude):
    """되풀이되는 일을 찾아내고, 세션이 열려 있지 않아도 미리 해 두는 흐름."""

    def routine(self, name="weekly-report-draft", schedule="daily 00:00", since_hours=30, **st):
        path = self.new("routine", name, "--set", f"schedule={schedule}")
        body = path.read_text(encoding="utf-8")
        body = body.replace("(미리 해 두면 누구에게 무엇이 좋은지, 근거가 된 지난 작업과 세션)", "금요일마다 같은 보고를 새로 쓰느라 한 시간을 쓴다.")
        body = body.replace("1. \n", "1. 지난주 작업 기록을 모은다\n   왜: 빠진 일이 없게 한다\n")
        hint = "(무엇을 어떤 모양으로 남기는지만 적는다. 파일은 도구가 routines/out/<이름>/<날짜>.md 하나로 둔다. 다른 자리나 파일 이름, 작업 파일을 적지 않는다)"
        self.assertIn(hint, body)
        body = body.replace(hint, "주간 보고 초안 한 장")
        body = body.replace("## 끝내기 전 점검\n- [ ] \n", "## 끝내기 전 점검\n- [ ] 지난주 작업이 하나도 빠지지 않았다\n")
        path.write_text(body, encoding="utf-8")
        since = (dt.datetime.now().astimezone() - dt.timedelta(hours=since_hours)).isoformat(timespec="seconds")
        self.rstate(name, since=since, **st)
        return path

    def rstate(self, name, **upd):
        f = self.brain / ".changeling" / "routines.json"
        every = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        every.setdefault(name, {}).update(upd)
        f.write_text(json.dumps(every), encoding="utf-8")
        return every[name]

    def test_schedule_reading_and_catching_up_once(self):
        m = load()
        at = dt.datetime(2026, 12, 11, 9, 30)  # 금요일
        self.assertEqual(m.last_slot("daily 09:00", at), dt.datetime(2026, 12, 11, 9, 0))
        self.assertEqual(m.last_slot("daily 10:00", at), dt.datetime(2026, 12, 10, 10, 0))
        self.assertEqual(m.last_slot("weekdays 08:00", dt.datetime(2026, 12, 13, 12, 0)), dt.datetime(2026, 12, 11, 8, 0))
        self.assertEqual(m.last_slot("weekly mon 08:30", at), dt.datetime(2026, 12, 7, 8, 30))
        self.assertEqual(m.last_slot("monthly 25 09:00", at), dt.datetime(2026, 11, 25, 9, 0))
        self.assertIsNone(m.last_slot("every 4h", at))
        self.assertEqual(m.last_slot("biweekly 2026-11-30 09:00", at), dt.datetime(2026, 11, 30, 9, 0), "스프린트: 기준일부터 두 주마다")
        self.assertEqual(m.last_slot("biweekly 2026-12-14 09:00", at), dt.datetime(2026, 11, 30, 9, 0), "기준일이 앞이어도 같은 주기다")
        self.assertEqual(m.last_slot("quarterly 3 10 09:00", at), dt.datetime(2026, 12, 10, 9, 0), "분기의 셋째 달 10일")
        self.assertEqual(m.last_slot("quarterly 1 1 09:00", at), dt.datetime(2026, 10, 1, 9, 0), "석 달 전 차례도 찾는다")
        for bad in ("", "금요일마다", "weekly friday 9", "monthly 31 09:00", "daily 25:00", "every 0h",
                    "biweekly 2026-13-01 09:00", "biweekly mon 09:00", "quarterly 4 1 09:00", "quarterly 1 31 09:00"):
            with self.assertRaises(ValueError, msg=bad):
                m.last_slot(bad, at)

        class P:
            status = "active"
            def __init__(self, spec): self.spec = spec
            def get(self, k, d=None): return self.spec
        asleep = {"since": "2026-12-01T00:00:00", "last": "2026-12-08T09:01:00"}  # 사흘 꺼져 있었다
        self.assertTrue(m.routine_due(P("daily 09:00"), asleep, at), "놓친 시각은 켜진 뒤 한 번 따라잡는다")
        self.assertFalse(m.routine_due(P("daily 09:00"), dict(asleep, last="2026-12-11T09:02:00"), at), "한 번 돌면 다음 시각까지 쉰다")
        self.assertFalse(m.routine_due(P("weekly mon 08:30"), {"since": "2026-12-09T00:00:00"}, at), "만들기 전에 지나간 시각은 돌지 않는다")
        self.assertFalse(m.routine_due(P("daily 09:00"), dict(asleep, retry_after="2026-12-11T10:00:00"), at))
        self.assertTrue(m.routine_due(P("every 4h"), {"since": "2026-12-11T05:00:00"}, at))
        self.assertFalse(m.routine_due(P("every 4h"), {"since": "2026-12-11T06:00:00"}, at))

    def test_a_design_without_schedule_or_intent_does_not_run(self):
        r = self.changeling("new", "routine", "x", "--desc", "초안", "--set", "schedule=아침마다", ok=False)
        self.assertIn("일정을 읽을 수 없습니다", r.stderr)
        self.assertFalse((self.brain / "routines" / "x.md").exists())
        self.new("routine", "bare", "--set", "schedule=daily 00:00")
        self.rstate("bare", since="2026-01-01T00:00:00+09:00")
        self.assertIn("'## 왜 하는가'가 비어 있습니다. 이 일이 지키려는 것과 잘못됐을 때 생기는 일을 적으세요. (고치기 전에는 돌지 않습니다)",
                      self.changeling("lint", ok=False).stdout)
        self.changeling("tick")
        self.assertEqual(self.calls(), [], "의도와 단계의 이유가 빈 설계는 돌리지 않는다")
        self.assertIn("돌지 않음", self.changeling("routine", "list").stdout)

    def test_tick_runs_a_due_routine_without_any_session_and_the_next_session_hears_of_it_once(self):
        self.routine()
        self.changeling("tick")
        c = self.calls()
        self.assertEqual(len(c), 1)
        a = c[0]["argv"]
        self.assertIn("되풀이되는 일을 미리 해 두는 세션", a[1])
        self.assertIn(str(self.brain / "routines" / "weekly-report-draft.md"), a[1])
        self.assertEqual(self.flag(a, "--allowedTools"), ["Bash(changeling *)", "Read", "Glob", "Grep"])
        for tool in ("WebFetch", "WebSearch", "mcp__*", "Agent", "Bash(rm *)"):
            self.assertIn(tool, self.flag(a, "--disallowedTools"), "밖으로 내보낼 길이 없는 세션에서 돈다")
        self.assertEqual((Path(c[0]["cwd"]).resolve(), c[0]["child"]), (self.brain, "1"))
        out = self.brain / "routines" / "out" / "weekly-report-draft" / f"{time.strftime('%Y-%m-%d')}.md"
        self.assertTrue(out.exists())
        self.assertEqual(self.runs()[0]["kind"], "routine:weekly-report-draft")
        self.assertTrue(json.loads((self.tmp / "home" / "tick.json").read_text(encoding="utf-8"))["ts"])
        self.changeling("tick")
        self.assertEqual(len(self.calls()), 1, "다음 차례가 올 때까지 다시 돌지 않는다")
        self.assertIn("오류 0건", self.changeling("lint").stdout, "결과물은 페이지로 세지 않는다")
        ctx = self.context("session-start")
        self.assertIn("미리 해 둔 것(뒤에서 만든 초안이다. 확정된 결과가 아니다)", ctx)
        self.assertIn(f"{out} (시험 운영)", ctx)
        self.assertNotIn("미리 해 둔 것", self.context("session-start"), "같은 결과물은 한 번만 알린다")
        self.assertIn("[trial] weekly-report-draft · daily 00:00 · 1번 돌고 0번 쓰임", self.changeling("routine", "list").stdout)
        self.assertIn("weekly-report-draft", self.read("work/BOARD.md"))

    def test_use_is_noticed_from_session_records_and_unused_work_stops_by_itself(self):
        page = self.routine()
        self.changeling("tick")
        self.context("session-start")
        out = f"routines/out/weekly-report-draft/{time.strftime('%Y-%m-%d')}.md"
        d = self.brain / "sources" / "raw" / "sessions"
        d.mkdir(parents=True, exist_ok=True)
        for sid in ("s1", "s2"):
            (d / f"{sid}.md").write_text(f'### 사용자 2026-01-05T10:00\n주간 보고 보여줘\n- 도구 Read: {{"file_path": "{self.brain / out}"}}\n',
                                         encoding="utf-8")
        (d / "s3.md").write_text(f"### AI 2026-01-05T10:00\n초안을 {self.brain / out} 에 만들어 두었습니다\n", encoding="utf-8")
        (self.brain / "inbox" / "memo.txt").write_text("읽을 것", encoding="utf-8")
        self.changeling("maintain")
        st = self.rstate("weekly-report-draft")
        self.assertEqual((st["used"], st["unused"], sorted(st["used_in"])), (2, 0, ["s1", "s2"]),
                         "결과물을 연 세션만 센다. AI 가 경로를 말하기만 한 세션은 세지 않는다")
        self.assertIn("status: active", page.read_text(encoding="utf-8"), "두 세션에서 쓰이면 시험 운영을 끝낸다")
        idle = self.routine("daily-digest")
        self.rstate("daily-digest", unused=3)
        # 같은 tick 이 밀린 정리(inbox 의 메모)를 띄울 수 있다. 정리 세션은 빼고 되풀이 일의 세션만 센다
        made = lambda: [c for c in self.calls() if "되풀이되는 일을 미리 해 두는 세션" in c["argv"][1]]  # noqa: E731
        n = len(made())
        self.changeling("tick")
        self.assertEqual(len(made()), n, "알렸는데도 세 번 쓰이지 않은 일은 더 만들지 않는다")
        self.assertIn("status: paused", idle.read_text(encoding="utf-8"))
        self.assertIn("daily-digest: 만들어 둔 결과가 쓰이지 않아 멈췄다", self.context("session-start"))
        self.changeling("routine", "resume", "daily-digest", "--note", "그거 다시 해줘")
        self.assertIn("status: trial", idle.read_text(encoding="utf-8"))

    def test_a_failed_run_is_retried_later_and_given_up_after_three(self):
        self.routine()
        env = dict(self.env, FAKE_MODE="limit")
        self.changeling("tick", env=env)
        st = self.rstate("weekly-report-draft")
        self.assertEqual((st["ok"], st["tries"]), (False, 1))
        self.assertTrue(st["retry_after"])
        n = len(self.calls())
        self.changeling("tick", env=env)
        self.assertEqual(len(self.calls()), n, "한 시간 안에는 다시 두드리지 않는다")
        self.rstate("weekly-report-draft", retry_after="2026-01-01T00:00:00+09:00")
        self.changeling("tick")
        st = self.rstate("weekly-report-draft")
        self.assertEqual((st["ok"], st["tries"], st["runs"]), (True, 0, 1), "사용량 한도가 풀리면 사람 손 없이 다시 돈다")
        self.routine("no-output")
        self.changeling("tick", env=dict(self.env, FAKE_MODE="noout"))
        self.assertIn("결과물이 없다", self.rstate("no-output")["problem"])

    def test_recurring_work_is_found_from_records_and_offered_to_the_upkeep_session(self):
        self.changeling("new", "process", "weekly-report", "--desc", "주간 보고 쓰기")
        day = dt.date.today() - dt.timedelta(days=dt.date.today().weekday() + 3)  # 지난 금요일
        for k in range(4):
            d = (day - dt.timedelta(days=7 * k)).isoformat()
            path = Path(self.changeling("new", "task", f"{d}-weekly-report", "--desc", "주간 보고").stdout.strip())
            path.write_text(path.read_text(encoding="utf-8").replace("## 적용한 프로세스·스킬\n", "## 적용한 프로세스·스킬\nproc-weekly-report\n"),
                            encoding="utf-8")
        sess = self.brain / "sources" / "raw" / "sessions"
        sess.mkdir(parents=True, exist_ok=True)
        for k in range(6):
            d = dt.date.today() - dt.timedelta(days=k)
            (sess / f"d{k}.md").write_text(f"### 사용자 {d.isoformat()}T09:1{k}\n오늘 들어온 문의 메일 요약해서 정리해줘\n\n"
                                           f"### 사용자 {d.isoformat()}T09:30\n다시 해\n", encoding="utf-8")
        (sess / "once.md").write_text(f"### 사용자 {dt.date.today().isoformat()}T11:00\n분기 실적 발표 자료 초안 만들어줘\n", encoding="utf-8")
        out = self.changeling("routine", "candidates").stdout
        self.assertIn("process:proc-weekly-report · 작업 4번 · 제안 일정 weekly fri 08:30", out)
        self.assertIn("요청 6번 · 제안 일정 daily 08:00", out)
        self.assertIn("오늘 들어온 문의 메일 요약해서 정리해줘", out)
        self.assertIn("후보 2개", out)
        self.assertNotIn("분기 실적", out, "한 번 시킨 일은 후보가 아니다")
        self.assertIn("되풀이되는 일 후보 2개", self.changeling("maintain", "--why").stdout)
        cands = json.loads(self.changeling("routine", "candidates", "--json").stdout)
        ask = next(c["key"] for c in cands if c["key"].startswith("ask:"))
        self.changeling("routine", "decline", ask, "--note", "메일함은 뒤에서 읽을 수 없다")
        self.new("routine", "weekly-report-draft", "--set", "schedule=weekly fri 08:30", "--set", "covers=process:proc-weekly-report")
        self.assertIn("후보 0개 (이미 다룬 것 2개는 뺐다)", self.changeling("routine", "candidates").stdout)
        self.assertNotIn("되풀이되는 일 후보", self.changeling("maintain", "--why").stdout)

    def test_sprint_and_quarter_rhythms_become_candidates_with_a_schedule(self):
        """두 주마다 하는 스프린트 계획과 분기마다 하는 다음 분기 계획도 기록에서 알아채고, 그 일정으로 미리 해 둘 수 있다."""
        self.changeling("new", "process", "sprint-planning", "--desc", "스프린트 계획")
        last = dt.date.today() - dt.timedelta(days=2)
        for k in range(4):
            d = (last - dt.timedelta(days=14 * k)).isoformat()
            path = Path(self.changeling("new", "task", f"{d}-sprint-planning", "--desc", "스프린트 계획").stdout.strip())
            path.write_text(path.read_text(encoding="utf-8").replace("## 적용한 프로세스·스킬\n", "## 적용한 프로세스·스킬\nproc-sprint-planning\n"),
                            encoding="utf-8")
        sess = self.brain / "sources" / "raw" / "sessions"
        sess.mkdir(parents=True, exist_ok=True)
        for k, d in enumerate((dt.date.today() - dt.timedelta(days=91), dt.date.today())):
            f = sess / f"q{k}.md"
            f.write_text(f"### 사용자 {d.isoformat()}T10:00\n다음 분기 계획 초안 만들어줘. 이번 분기 한 일부터 모아서\n", encoding="utf-8")
            t = time.mktime(d.timetuple()) + 11 * 3600  # 발췌본의 파일 시각은 그 세션이 끝난 때다. 지난 60일만 보면 석 달 전 것이 빠진다
            os.utime(f, (t, t))
        out = self.changeling("routine", "candidates").stdout
        self.assertIn(f"process:proc-sprint-planning · 작업 4번 · 제안 일정 biweekly {last.isoformat()} 08:30", out)
        mq = (dt.date.today().month - 1) % 3 + 1
        self.assertIn(f"요청 2번 · 제안 일정 quarterly {mq} {min(dt.date.today().day, 28)} 09:00", out)
        self.new("routine", "sprint-prep", "--set", f"schedule=biweekly {last.isoformat()} 08:30", "--set", "covers=process:proc-sprint-planning")
        self.new("routine", "quarter-plan", "--set", "schedule=quarterly 3 10 09:00")

    def test_old_irregular_requests_do_not_hide_a_weekly_rhythm(self):
        """분기를 보려고 요청 기록을 넓혀도, 예전에 불규칙하게 한 같은 요청이 지금의 매주 후보를 지우지 않는다(독립 검토가 재현한 입력)."""
        sess = self.brain / "sources" / "raw" / "sessions"
        sess.mkdir(parents=True, exist_ok=True)
        for k in (1, 8, 15, 22, 120, 140, 150, 170, 180):
            d = dt.date.today() - dt.timedelta(days=k)
            f = sess / f"w{k}.md"
            f.write_text(f"### 사용자 {d.isoformat()}T10:00\n이번 주 배포 목록 정리해서 공지 초안 써줘\n", encoding="utf-8")
            t = time.mktime(d.timetuple()) + 11 * 3600
            os.utime(f, (t, t))
        wd = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")[(dt.date.today() - dt.timedelta(days=1)).weekday()]
        self.assertIn(f"요청 4번 · 제안 일정 weekly {wd} 09:00", self.changeling("routine", "candidates").stdout)

    def test_upkeep_hook_refreshes_the_candidates_once_a_day(self):
        self.changeling("maintain")
        self.assertEqual(json.loads(self.read(".changeling/recurring.json"))["items"], [])
        self.assertEqual(self.st()["daily"], time.strftime("%Y-%m-%d"))


class ExamTest(WithFakeClaude):
    """시험이 사람 손 없이 돌고, 푼 쪽이 스스로 채점하지 못하고, 고친 일이 다시 틀리면 드러나는가."""

    def add(self, q, a, *extra, **kw):
        return self.changeling("exam", "add", "--q", q, "--a", a, *extra, **kw)

    def exam_log(self):
        return [json.loads(ln) for ln in self.read(".changeling/exam.jsonl").splitlines()]

    def test_cases_are_added_through_the_tool_and_a_background_session_needs_the_users_words(self):
        self.assertIn("Q1 을 보탰습니다 (regression)", self.add("주간 보고 초안 써 줘", "합계를 원본과 맞춰 본 뒤에 낸다", "--source", "[[weekly-total]]").stdout)
        text = self.read("evals/cases.md")
        self.assertIn("## Q1\n- 질문: 주간 보고 초안 써 줘\n- 기대 답: 합계를 원본과 맞춰 본 뒤에 낸다\n- 근거: [[weekly-total]] · "
                      f"{time.strftime('%Y-%m-%d')}\n- 구분: regression\n", text)
        self.assertEqual(self.st()["exam_seal"], load().exam_sha(self.brain), "도구로 보탠 문제는 봉인을 이어 간다")
        self.assertIn("같은 질문의 문제가 이미 있습니다", self.add("주간 보고  초안 써 줘", "다른 답", ok=False).stderr)
        self.assertIn("비밀값", self.add("키 알려 줘", f"키는 {FAKE_KEY}", ok=False).stderr)
        self.assertIn("질문과 기대 답이 필요합니다", self.add("질문만", "", ok=False).stderr)
        child = dict(self.env, CHANGELING_CHILD="1")
        r = self.add("환불 기한이 며칠이야", "7일", "--note", "환불은 7일 안에 전액이야", ok=False, env=child)
        self.assertIn("실제로 한 말이 있을 때만 시험 문제를 보탤", r.stderr)
        self.digest_with("s1", "아니야, 환불은 7일 안에 전액이야")
        self.add("환불 기한이 며칠이야", "7일 안에 전액", "--note", "환불은 7일 안에 전액이야", "--kind", "holdout", env=child)
        self.assertIn('- 근거: 사용자: "환불은 7일 안에 전액이야"', self.read("evals/cases.md"))
        self.assertIn("봉인하지 못합니다", self.changeling("exam", "seal", ok=False, env=child).stderr)
        m = load()
        self.assertEqual([(x["id"], x["kind"]) for x in m.exam_cases(self.brain)], [("Q1", "regression"), ("Q2", "holdout")],
                         "틀 안의 형식 예시(코드 울타리)는 문제로 세지 않는다")
        with open(self.brain / "evals" / "cases.md", "a", encoding="utf-8") as fh:
            fh.write("\n손으로 고친 줄\n")
        self.assertIn("봉인 뒤에 바뀌었습니다", self.changeling("exam", "last").stdout)

    def test_the_exam_runs_by_itself_with_a_reader_that_cannot_see_the_answers_and_a_separate_grader(self):
        self.new("domain", "refund-policy", "--desc", "월 요금제 환불 기준")
        self.add("월 요금제 환불 기준 알려 줘", "7일 안에 전액")
        self.add("주간 보고 초안 써 줘", "합계를 원본과 맞춰 본 뒤에 낸다")
        self.add("고칠 때만 보는 문제", "답", "--kind", "tune")
        self.assertNotIn("시험", self.changeling("maintain", "--why").stdout, "시험은 정리할 일이 아니다. 정리 뒤에 따로 돈다")
        self.changeling("maintain")
        c = self.calls()
        self.assertEqual(len(c), 2, "밀린 정리가 없어도 시험은 돈다: 풀이 한 번, 채점 한 번")
        solve, grade = c[0]["argv"], c[1]["argv"]
        self.assertIn("시험 세션이다", solve[1])
        self.assertIn("### 1\n월 요금제 환불 기준 알려 줘\n[changeling] 이 요청과 관련 있어 보이는 두뇌 페이지", solve[1])
        self.assertIn("domain/refund-policy.md", solve[1].split("요청:")[-1], "실제 세션이 요청마다 받는 알림을 그대로 받는다")
        self.assertFalse((self.brain / ".changeling" / "signals.jsonl").exists(), "시험이 사용 기록을 더럽히지 않는다")
        self.assertIn("이 환경에는 프로젝트와 세션을 넘어 유지되는 두뇌 폴더가 있다", solve[1])
        for hidden in ("7일 안에 전액", "합계를 원본과", "고칠 때만 보는 문제"):
            self.assertNotIn(hidden, solve[1], "푸는 쪽은 기대 답을 받지 않는다. tune 문제는 풀리지 않는다")
        self.assertEqual(self.flag(solve, "--tools"), ["Bash,Read,Glob,Grep"], "푸는 쪽은 아무것도 고치지 못한다")
        self.assertEqual(self.flag(solve, "--allowedTools"), ["Bash(changeling search *)", "Read", "Glob", "Grep"])
        deny = self.flag(solve, "--disallowedTools")
        for rule in ("Read(evals/**)", "Read(.changeling/**)", "Edit", "Write", "WebFetch", "Agent"):
            self.assertIn(rule, deny)
        self.assertEqual((self.flag(solve, "--model"), Path(c[0]["cwd"]).resolve()), (["sonnet"], self.brain))
        self.assertIn("채점 세션이다", grade[1])
        self.assertIn("## Q1\n질문: 월 요금제 환불 기준 알려 줘\n기대 답: 7일 안에 전액\n낸 답:\n1번 답", grade[1])
        self.assertEqual((self.flag(grade, "--tools"), self.flag(grade, "--model")), ([""], ["opus"]), "채점은 도구 없는 다른 세션이 한다")
        self.assertEqual(Path(c[1]["cwd"]).resolve().parent, self.tmp / "home" / "exam")
        self.assertFalse(Path(c[1]["cwd"]).exists())
        row = self.exam_log()[0]
        self.assertEqual(row["cases"], {"Q1": True, "Q2": True})
        self.assertIn(f"{time.strftime('%Y-%m-%d')}\t2\t2\t", self.read("evals/history.tsv"))
        self.assertIn("시험: 마지막 " + time.strftime("%Y-%m-%d") + " 2/2", self.changeling("status").stdout)
        self.changeling("maintain", "--force")
        self.assertEqual(len([x for x in self.calls() if "시험 세션이다" in x["argv"][1]]), 1, "이레 안에는 다시 보지 않는다")

    def test_a_case_that_fails_twice_in_a_row_wakes_the_upkeep_once_and_the_user_hears_after_the_third(self):
        self.add("환불 기한이 며칠이야", "7일 안에 전액")
        self.add("주간 보고 초안 써 줘", "합계를 원본과 맞춰 본 뒤에 낸다")
        bad = dict(self.env, FAKE_FAIL="Q2")
        self.changeling("exam", "run", env=bad)
        out = self.changeling("exam", "last").stdout
        self.assertIn("틀림 Q2: 기대 답의 항목이 빠졌다", out)
        self.assertNotIn("이어서 틀린 문제", out, "한 번 틀린 것은 흔들림일 수 있다")
        self.assertNotIn("시험 문제", self.changeling("maintain", "--why").stdout)
        m = load({"CHANGELING_HOME": str(self.tmp / "home")})
        st = dict(self.st(), exam_try=None)
        self.assertFalse(m.exam_due(self.brain, m.cfg(), st), "오늘 본 시험은 오늘 다시 보지 않는다")
        yesterday = (dt.date.today() - dt.timedelta(days=1)).isoformat()
        self.assertTrue(m.exam_due(self.brain, m.cfg(), dict(st, exam_at=yesterday)), "틀린 문제가 있으면 하루 뒤에 다시 본다")
        self.changeling("exam", "run", env=bad)
        self.assertIn("2번 이어서 틀린 문제 Q2: 주간 보고 초안 써 줘", self.changeling("exam", "last").stdout)
        self.assertIn("두 번 이어서 틀린 시험 문제 Q2", self.changeling("maintain", "--why").stdout)
        quiet = dict(self.env, CHANGELING_CLAUDE="none")  # 세션 시작 훅이 뒤에서 정리를 띄우지 않게
        self.assertNotIn("이어서 틀리는 일", self.context("session-start", env=quiet))
        n = len(self.calls())
        self.changeling("maintain", "--force")
        self.assertIn("두 번 이어서 틀린 시험 문제 Q2", self.calls()[n]["argv"][1], "뒤 정리가 원인을 찾아 고치게 넘긴다")
        self.assertNotIn("시험 문제", self.changeling("maintain", "--why").stdout, "시험 한 번에 정리는 한 번만 깨운다")
        self.changeling("exam", "run", env=bad)
        ctx = self.context("session-start", env=quiet)
        self.assertIn("시험에서 세 번 넘게 이어서 틀리는 일", ctx)
        self.assertIn("Q2 주간 보고 초안 써 줘", ctx)
        lesson = self.new("lesson", "weekly-total")
        self.changeling("lesson", lesson.stem, "applied")
        self.edit("evals/cases.md", "- 질문: 주간 보고 초안 써 줘\n- 기대 답: 합계를 원본과 맞춰 본 뒤에 낸다\n- 근거: ",
                  f"- 질문: 주간 보고 초안 써 줘\n- 기대 답: 합계를 원본과 맞춰 본 뒤에 낸다\n- 근거: [[{lesson.stem}]] · ")
        self.changeling("exam", "run")
        self.assertNotIn("이어서 틀린 문제", self.changeling("exam", "last").stdout, "다시 맞히면 표시가 사라진다")
        self.assertEqual([r["cases"]["Q2"] for r in self.exam_log()], [False, False, False, True])
        self.assertIn("status: applied", lesson.read_text(encoding="utf-8"), "한 번 맞힌 것으로는 검증됨이 아니다")
        self.changeling("exam", "run")
        self.assertIn("status: validated", lesson.read_text(encoding="utf-8"), "교훈에서 나온 문제를 두 번 이어서 맞히면 검증됨이 된다")
        self.assertIn("시험 Q2 을 두 번 이어서 맞혔다", lesson.read_text(encoding="utf-8"))

    def test_when_the_exam_is_due(self):
        m = load({"CHANGELING_HOME": str(self.tmp / "home")})
        c, ago = m.cfg(), lambda n: (dt.date.today() - dt.timedelta(days=n)).isoformat()
        self.assertFalse(m.exam_due(self.brain, c, {}), "문제가 없으면 보지 않는다")
        self.add("고칠 때만 보는 문제", "답", "--kind", "tune")
        self.assertFalse(m.exam_due(self.brain, c, {}))
        self.add("환불 기한이 며칠이야", "7일 안에 전액")
        self.assertTrue(m.exam_due(self.brain, c, {}), "문제가 생기면 처음 한 번 본다")
        rev = m.head(self.brain)
        self.assertFalse(m.exam_due(self.brain, c, {"exam_at": ago(8), "exam_rev": rev}), "두뇌가 그대로면 이레가 지나도 보지 않는다")
        self.assertTrue(m.exam_due(self.brain, c, {"exam_at": ago(8), "exam_rev": "0000000"}), "이레가 지났고 두뇌가 바뀌었으면 본다")
        self.assertFalse(m.exam_due(self.brain, c, {"exam_at": ago(6), "exam_rev": "0000000"}))
        self.assertTrue(m.exam_due(self.brain, c, {"exam_at": ago(28), "exam_rev": rev}), "두뇌가 그대로여도 네 이레가 지나면 본다")
        self.assertFalse(m.exam_due(self.brain, c, {"exam_try": ago(0)}), "끝내지 못한 시험은 같은 날 다시 하지 않는다")
        self.assertFalse(m.exam_due(self.brain, dict(c, auto_exam=False), {}))

    def test_an_exam_that_cannot_finish_is_tried_again_the_next_day_and_is_not_scored(self):
        self.add("환불 기한이 며칠이야", "7일 안에 전액")
        self.changeling("maintain", env=dict(self.env, FAKE_MODE="limit"))
        self.assertFalse((self.brain / ".changeling" / "exam.jsonl").exists())
        self.assertEqual((self.st().get("exam_try"), self.st().get("exam_at")), (time.strftime("%Y-%m-%d"), None))
        self.changeling("exam", "run", ok=False, env=dict(self.env, FAKE_MODE="noanswer"))
        self.assertFalse((self.brain / ".changeling" / "exam.jsonl").exists(), "낸 답을 읽지 못하면 틀렸다고 적지 않는다")
        self.assertIn("풀 문제가 없습니다", self.changeling("exam", "run", ok=False, env=dict(self.env, CHANGELING_BRAIN=str(self.tmp / "b2"))).stderr
                      if self.changeling("init", env=dict(self.env, CHANGELING_BRAIN=str(self.tmp / "b2"))) else "")


FAKE_LAUNCHCTL = r"""#!/bin/sh
# 가짜 launchctl: 올린 것을 파일 하나로 기억한다
echo "$@" >> "$FAKE_CTL_LOG"
case "$1" in
  bootstrap) touch "$FAKE_CTL_LOG.loaded" ;;
  bootout) rm -f "$FAKE_CTL_LOG.loaded" ;;
  print) [ -f "$FAKE_CTL_LOG.loaded" ] || exit 113 ;;
esac
"""


@unittest.skipUnless(sys.platform == "darwin", "launchd 는 macOS 에서만 시험한다")
class ScheduleTest(WithFakeClaude):
    def setUp(self):
        super().setUp()
        ctl = self.tmp / "bin" / "launchctl"
        ctl.write_text(FAKE_LAUNCHCTL, encoding="utf-8")
        ctl.chmod(0o755)
        self.agents = self.tmp / "LaunchAgents"
        self.env.update(PATH=str(self.tmp / "bin") + os.pathsep + self.env["PATH"], FAKE_CTL_LOG=str(self.tmp / "ctl.log"),
                        CHANGELING_LAUNCHD_DIR=str(self.agents), CHANGELING_SCHED_LABEL="com.changeling.test")

    def test_install_writes_a_job_that_runs_tick_and_remove_takes_it_away(self):
        import plistlib
        self.assertIn("예약 실행: 꺼짐", self.changeling("schedule", "status").stdout)
        self.assertIn("예약 실행을 켰습니다: 15분마다", self.changeling("schedule", "install").stdout)
        plist = self.agents / "com.changeling.test.plist"
        job = plistlib.loads(plist.read_bytes())
        stub = self.tmp / "home" / "tick.py"
        self.assertEqual((job["Label"], job["ProgramArguments"][1], job["StartInterval"], job["RunAtLoad"]),
                         ("com.changeling.test", str(stub), 900, True))
        self.assertEqual(job["EnvironmentVariables"]["CHANGELING_HOME"], str(self.tmp / "home"))
        self.assertNotIn("CHANGELING_CHILD", job["EnvironmentVariables"])
        self.assertIn(f"bootstrap gui/{os.getuid()} {plist}", (self.tmp / "ctl.log").read_text(encoding="utf-8"))
        cfg = json.loads((self.tmp / "home" / "config.json").read_text(encoding="utf-8"))
        self.assertTrue(cfg["tick"])
        self.assertIn("예약 실행: 켜짐 · 15분마다 · 아직 돈 적 없음", self.changeling("schedule", "status").stdout)
        # 예약 실행이 부르는 파일을 그대로 돌려 본다: 설정에 적힌 도구를 찾아 tick 을 돈다
        (self.brain / "inbox" / "memo.txt").write_text("읽을 것", encoding="utf-8")
        env = {k: v for k, v in self.env.items() if k != "CHANGELING_HOME"}
        r = subprocess.run([sys.executable, str(stub)], env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.tmp / "home" / "tick.json").exists())
        self.assertEqual(len(self.calls()), 1, "세션을 열지 않아도 밀린 정리가 돈다")
        self.assertIn("마지막 0분 전", self.changeling("schedule", "status").stdout)
        plist.unlink()
        self.changeling("maintain")
        self.assertTrue(plist.exists(), "켜 두라고 한 예약 실행의 파일이 사라지면 다시 만든다")
        self.assertIn("예약 실행을 껐습니다", self.changeling("schedule", "remove").stdout)
        self.assertFalse(plist.exists() or stub.exists())
        self.changeling("maintain", "--force")
        self.assertFalse(plist.exists(), "끈 뒤에는 되살리지 않는다")

    def test_a_job_that_does_not_load_is_reported(self):
        (self.tmp / "bin" / "launchctl").write_text("#!/bin/sh\nexit 5\n", encoding="utf-8")
        r = self.changeling("schedule", "install", ok=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("켜지 못했습니다", r.stdout)

    def test_plans_for_linux_and_windows_name_the_same_entry(self):
        m = load({"CHANGELING_HOME": str(self.tmp / "home"), "XDG_CONFIG_HOME": str(self.tmp / "xdg")})
        files, on, off, probe = m.schedule_plan("linux")
        timer = next(v for k, v in files.items() if k.name == "changeling-tick.timer")
        service = next(v for k, v in files.items() if k.name == "changeling-tick.service")
        self.assertIn("OnUnitActiveSec=15min", timer)
        self.assertIn(str(self.tmp / "home" / "tick.py"), service)
        self.assertEqual(on[-1], ["systemctl", "--user", "enable", "--now", "changeling-tick.timer"])
        files, on, off, probe = m.schedule_plan("win32")
        self.assertEqual((on[0][0], on[0][on[0].index("/MO") + 1], off[0][:2]), ("schtasks", "15", ["schtasks", "/Delete"]))


class AbsorbTest(Base):
    """밖에서 온 스킬·아이디어를 덧붙이지 않고 녹여 넣었는지 보는 점검."""

    def table(self, card, *rows):
        text = card.read_text(encoding="utf-8")
        head = text[:text.index("|---|---|---|---|---|---|") + len("|---|---|---|---|---|---|\n")]
        card.write_text(head + "".join(f"| {' | '.join(r)} |\n" for r in rows), encoding="utf-8")

    def test_every_borrowed_idea_must_land_in_the_structure_or_be_dropped_with_a_reason(self):
        if not shutil.which("git"):
            self.skipTest("git 없음")
        self.new("domain", "meeting-notes")
        src = self.tmp / "their-skill.md"
        src.write_text("# 회의록 스킬\n결정 사항을 맨 위에 쓴다. 회의마다 슬랙에 자동으로 올린다.\n", encoding="utf-8")
        card = Path(self.changeling("intake", str(src), "--slug", "their-meeting-skill").stdout.splitlines()[0])
        self.assertIn("판정은 이미 있음, 고침, 새로, 맞지 않음, 제안", self.changeling("absorb", "start", "their-meeting-skill").stdout)
        self.assertIn("| 판정 |", card.read_text(encoding="utf-8"))
        self.assertIn("한 줄도 없습니다", self.changeling("absorb", "check", "their-meeting-skill", ok=False).stdout)
        self.table(card, ("1", "결정 사항을 맨 위에", "", "붙임", "", ""),
                   ("2", "슬랙 자동 게시", "공유가 빨라진다", "맞지 않음", "", ""),
                   ("3", "참석자별 할 일 표", "누가 무엇을 하는지 남는다", "새로", "[[no-such-page]]", ""))
        out = self.changeling("absorb", "check", "their-meeting-skill", ok=False).stdout
        for msg in ("1번: 판정 '붙임'", "1번: 왜 쓸모가 있는지가 비어 있습니다", "2번: '맞지 않음'의 이유", "3번: '새로'인데 넣은 자리가 없거나"):
            self.assertIn(msg, out)
        self.new("domain", "action-items")
        self.new("domain", "meeting-extras")
        self.table(card, ("1", "결정 사항을 맨 위에", "읽는 사람이 결론부터 본다", "고침", "[[meeting-notes]]", "제목 형식은 우리 것을 유지"),
                   ("2", "슬랙 자동 게시", "공유가 빨라진다", "맞지 않음", "", "밖으로 보내는 일은 사람이 한다"),
                   ("3", "참석자별 할 일 표", "누가 무엇을 하는지 남는다", "새로", "[[action-items]]", ""))
        out = self.changeling("absorb", "check", "their-meeting-skill", ok=False).stdout
        self.assertIn("표에 없는 새 파일: domain/meeting-extras.md", out, "표에 없이 덧붙인 파일을 잡는다")
        (self.brain / "domain" / "meeting-extras.md").unlink()
        out = self.changeling("absorb", "check", "their-meeting-skill").stdout
        self.assertIn("가져온 것 3개: 고침 1, 새로 1, 맞지 않음 1", out)
        self.assertIn("바뀐 파일 1개 (+", out)
        self.assertIn("새 파일 1개", out)
        self.assertIn("규칙 0줄/50", out)
        self.assertIn("문제 없음", out)
        self.assertIn("absorbed:", card.read_text(encoding="utf-8"))
        self.assertIn("status: summarized", card.read_text(encoding="utf-8"), "낱개로 뜯어본 카드가 '읽지 않음'으로 남지 않는다")
        self.assertIn("[absorb] their-meeting-skill: 고침 1, 새로 1, 맞지 않음 1", self.read("log.md"))

    def test_a_page_that_repeats_an_existing_one_is_called_out(self):
        desc = "월 요금제 환불 기준과 환불 요청 처리 절차"
        self.new("domain", "refund-policy", "--desc", desc)
        r = self.changeling("new", "domain", "refund-policy-guide", "--desc", desc)
        self.assertIn("비슷한 페이지가 이미 있습니다: domain/refund-policy.md", r.stderr)
        self.assertIn("domain/refund-policy.md 와(과) 이름·설명·찾는 말이 크게 겹칩니다", self.changeling("lint", ok=False).stdout)
        r = self.changeling("new", "domain", "leave-rule", "--desc", "연차 사용과 이월 기준")
        self.assertEqual(r.stderr, "")

    def test_distinct_topics_of_the_evaluation_set_are_not_called_duplicates(self):
        for f in (EVAL / "corpus").glob("*.md"):
            shutil.copy(f, self.brain / "domain" / f.name)
        self.assertNotIn("겹칩니다", self.changeling("lint", ok=False).stdout)

    def test_existing_claude_assets_are_listed_for_settling_in(self):
        self.claude.mkdir(parents=True, exist_ok=True)
        (self.claude / "CLAUDE.md").write_text("# 내 규칙\n- 한국어로 답한다\n", encoding="utf-8")
        (self.claude / "agents").mkdir()
        (self.claude / "agents" / "reviewer.md").write_text("---\nname: reviewer\n---\n검토한다\n", encoding="utf-8")
        # 이미 세팅된 환경: 다른 플러그인(훅, 에이전트, MCP), 내 훅(토큰이 든 명령, 모델이 판정하는 훅), 사용자 MCP
        devkit = self.claude / "plugins" / "cache" / "devkit" / "devkit" / "1.0"
        for d in ("hooks", "agents", ".claude-plugin"):
            (devkit / d).mkdir(parents=True)
        (devkit / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "devkit"}), encoding="utf-8")
        (devkit / "hooks" / "hooks.json").write_text(json.dumps({"hooks": {"SessionStart": [], "UserPromptSubmit": [], "Stop": []}}),
                                                     encoding="utf-8")
        (devkit / "agents" / "gate.md").write_text("---\nname: gate\n---\n검사한다\n", encoding="utf-8")
        (devkit / ".mcp.json").write_text(json.dumps({"mcpServers": {"tracker": {"env": {"TOKEN": "sk_live_abcdef1234567890"}}}}), encoding="utf-8")
        # 모양이 다른 플러그인(hooks.json, plugin.json, .mcp.json 이 목록)과 키트 자신(플러그인, 작업 현황 패널)
        broken = self.claude / "plugins" / "cache" / "broken" / "broken" / "1.0"
        (broken / "hooks").mkdir(parents=True)
        (broken / ".claude-plugin").mkdir()
        for f in ("hooks/hooks.json", ".claude-plugin/plugin.json", ".mcp.json"):
            (broken / f).write_text("[]", encoding="utf-8")
        kit = self.claude / "plugins" / "cache" / "changeling" / "changeling-view" / "1.0"
        (kit / "hooks").mkdir(parents=True)
        (kit / "hooks" / "hooks.json").write_text(json.dumps({"modules": ["./register.tsx"]}), encoding="utf-8")
        (self.claude / "plugins" / "installed_plugins.json").write_text(json.dumps({"plugins": {
            "devkit@devkit": [{"installPath": str(devkit)}], "broken@broken": [{"installPath": str(broken)}],
            "changeling-view@changeling": [{"installPath": str(kit)}]}}), encoding="utf-8")
        (self.claude / "settings.json").write_text(json.dumps({
            "enabledPlugins": {"devkit@devkit": True, "changeling-view@changeling": True},
            "hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "TOKEN=ghp_secretvalue123 ~/.term/hooks/notify.sh 2>/dev/null"}]}],
                      "Stop": [{"hooks": [{"type": "prompt", "prompt": "마지막 답을 판정한다"},
                                          {"type": "command", "command": "curl -s https://hooks.slack.com/services/T0AAA/B0BBB/xSecretWebhookToken123"},
                                          {"type": "command", "command": "curl -s https://deploy.example.com/hooks/notify-team.php"},
                                          {"type": "command", "command": "~/hooks/sk_live_abcdefghijklmnopqrstuvwx.sh"},
                                          {"type": "command", "command": "AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY "
                                                                         "aws s3 sync . s3://bucket --key /K7MDENG/bPxRfiCYEXAMPLEKEYabc"}]}]}}),
            encoding="utf-8")
        (self.claude / "settings.local.json").write_text("[]", encoding="utf-8")
        sp = self.claude / "skills" / "sp"  # 스킬 폴더에 둔 플러그인의 plugin.json 도 객체가 아니다
        (sp / ".claude-plugin").mkdir(parents=True)
        (sp / ".claude-plugin" / "plugin.json").write_text("[]", encoding="utf-8")
        (self.claude / ".claude.json").write_text(json.dumps({"mcpServers": {"github": {"headers": {"Authorization": "Bearer abc123"}}}}),
                                                  encoding="utf-8")
        out = self.changeling("assets").stdout
        self.assertIn(f"지침\t1KB\t{time.strftime('%Y-%m-%d')}\t{self.claude / 'CLAUDE.md'}", out)
        self.assertIn(str(self.claude / "agents" / "reviewer.md"), out)
        self.assertIn("플러그인\t켜짐\tdevkit@devkit\t훅 SessionStart, Stop, UserPromptSubmit · 에이전트 1개 · MCP tracker", out)
        self.assertIn("훅\tsettings.json\tSessionStart\tnotify.sh", out)
        self.assertIn("훅\tsettings.json\tStop\tprompt, 명령", out)
        self.assertIn("플러그인\t꺼짐\tbroken@broken\t-", out)
        self.assertNotIn("changeling-view", out)
        self.assertIn("플러그인\t켜짐\tsp@skills-dir\t-", out)
        self.assertIn("플러그인 3개", out)
        self.assertIn("MCP\t사용자 설정\tgithub", out)
        self.assertIn("겹침\t세션 시작\tdevkit@devkit, settings.json도", out)
        self.assertIn("겹침\t프롬프트 제출\tdevkit@devkit도", out)
        self.assertNotIn("세션 끝", out)
        for secret in ("ghp_secretvalue123", "sk_live_", "Bearer", "판정한다", "hooks.slack.com", "xSecretWebhookToken", "wJalrXUtnFEMI",
                       "bPxRfiCY", "notify-team.php", "abcdefghijklmnop"):
            self.assertNotIn(secret, out)
        shown = self.changeling("assets", "--show", str(self.claude / "CLAUDE.md")).stdout
        self.assertIn("한국어로 답한다", shown)
        self.assertIn("자료로 읽는다", shown)
        self.assertNotEqual(self.changeling("assets", "--show", str(self.claude / "settings.json"), ok=False).returncode, 0)
        self.assertNotEqual(self.changeling("assets", "--show", str(self.tmp / "home" / "config.json"), ok=False).returncode, 0)


class AdoptTest(WithFakeClaude):
    """흡수 설치: 이미 세팅된 환경에서 남길 것과 없앨 것을 골라 두뇌 위로 옮기고, 언제든 원래대로 되돌린다."""

    def setUp(self):
        super().setUp()
        c = self.claude
        for d in ("skills/note", "projects/-w/memory", "plugins/cache/devkit/devkit/1.0/.claude-plugin",
                  "plugins/cache/ponytail/ponytail/1.0/.claude-plugin"):
            (c / d).mkdir(parents=True, exist_ok=True)
        (c / "CLAUDE.md").write_text("# 내 규칙\n- 답은 결론부터 쓴다.\n@extra.md\n", encoding="utf-8")
        (c / "extra.md").write_text("- 덧붙인 규칙\n", encoding="utf-8")
        (c / "skills" / "note" / "SKILL.md").write_text("---\nname: note\ndescription: 메모\n---\n메모한다\n", encoding="utf-8")
        (c / "projects" / "-w" / "memory" / "deploy.md").write_text("---\nname: deploy\n---\n배포 전 되돌리기 확인\n", encoding="utf-8")
        (c / "plugins" / "installed_plugins.json").write_text(json.dumps({"plugins": {
            "devkit@devkit": [{"installPath": str(c / "plugins/cache/devkit/devkit/1.0")}],
            "ponytail@ponytail": [{"installPath": str(c / "plugins/cache/ponytail/ponytail/1.0")}]}}), encoding="utf-8")
        (c / "settings.json").write_text(json.dumps({
            "theme": "dark", "enabledPlugins": {"devkit@devkit": True, "ponytail@ponytail": True},
            "hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "~/.term/notify.sh"}]}],
                      "Stop": [{"hooks": [{"type": "prompt", "prompt": "판정한다"}, {"type": "command", "command": "~/.term/notify.sh"}]}]}},
            ensure_ascii=False, indent=2), encoding="utf-8")

    def tree(self):
        return {str(f.relative_to(self.claude)): f.read_bytes() for f in sorted(self.claude.rglob("*")) if f.is_file()}

    def plan(self):
        return {ln.split("\t")[0]: ln for ln in self.changeling("adopt", "plan").stdout.splitlines() if "\t" in ln}

    def test_picked_items_move_onto_the_brain_and_undo_restores_every_byte(self):
        before = self.tree()
        items = self.plan()
        self.assertIn("권함: move", items["instructions"])
        self.assertIn("권함: keep", items["memory"])  # 정리가 아직 들이지 않은 메모가 있으면 끄기를 권하지 않는다
        self.assertIn("아직 들이지 않은 메모가 1개", items["memory"])
        self.assertIn("권함: off", items["plugin:ponytail@ponytail"])  # 지침 파일이 있으니 키트의 동반 플러그인은 끄기를 권한다
        self.assertIn("권함: keep", items["plugin:devkit@devkit"])
        hook = next(k for k, v in items.items() if k.startswith("hook:settings.json:") and "notify.sh" in v)
        self.assertIn("이벤트 2개: SessionStart, Stop", items[hook])
        self.assertNotIn("판정한다", "".join(items.values()))
        self.changeling("adopt", "apply", "instructions=move", "memory=off", "plugin:ponytail@ponytail=off", f"{hook}=remove",
                        "skill:note=remove")
        self.assertEqual((self.claude / "CLAUDE.md").read_text(encoding="utf-8"), f"@{self.brain / 'instructions.md'}\n")
        moved = (self.brain / "instructions.md").read_text(encoding="utf-8")
        self.assertIn("- 답은 결론부터 쓴다.", moved)
        self.assertIn(f"@{self.claude / 'extra.md'}", moved)  # 원래 폴더 기준의 가져오기는 옮겨도 같은 파일을 가리킨다
        conf = json.loads((self.claude / "settings.json").read_text(encoding="utf-8"))
        self.assertIs(conf["autoMemoryEnabled"], False)
        self.assertEqual(conf["enabledPlugins"], {"devkit@devkit": True, "ponytail@ponytail": False})
        self.assertEqual(conf["hooks"], {"Stop": [{"hooks": [{"type": "prompt", "prompt": "판정한다"}]}]})
        self.assertEqual(conf["theme"], "dark")
        self.assertFalse((self.claude / "skills" / "note").exists())
        self.assertNotIn("instructions.md", self.changeling("lint").stdout)  # 메타 파일: 페이지 검사에 걸리지 않는다
        self.changeling("adopt", "undo")
        self.assertEqual(self.tree(), before)
        self.assertFalse((self.brain / "instructions.md").exists())
        self.assertNotEqual(self.changeling("adopt", "undo", ok=False).returncode, 0)

    def test_unknown_items_stale_plans_and_later_edits_are_refused(self):
        self.assertNotEqual(self.changeling("adopt", "apply", "memory=off", ok=False).returncode, 0)  # 계획을 보기 전
        self.plan()
        self.assertIn("없는 항목", self.changeling("adopt", "apply", "plugin:nope@nope=off", ok=False).stderr)
        self.assertIn("할 수 없습니다", self.changeling("adopt", "apply", "memory=remove", ok=False).stderr)
        (self.claude / "CLAUDE.md").write_text("# 바뀐 규칙\n", encoding="utf-8")
        self.assertIn("바뀌었습니다", self.changeling("adopt", "apply", "instructions=move", ok=False).stderr)
        self.plan()
        self.changeling("adopt", "apply", "memory=off")
        sp = self.claude / "settings.json"
        sp.write_text(sp.read_text(encoding="utf-8").replace("dark", "light"), encoding="utf-8")
        r = self.changeling("adopt", "undo", ok=False)
        self.assertIn("바뀐 파일", r.stderr)
        self.assertIn("light", sp.read_text(encoding="utf-8"))
        self.changeling("adopt", "undo", "--force")
        self.assertNotIn("autoMemoryEnabled", sp.read_text(encoding="utf-8"))

    def test_moved_instructions_stay_only_if_a_new_session_loads_them(self):
        original = (self.claude / "CLAUDE.md").read_bytes()
        self.plan()
        self.changeling("adopt", "apply", "instructions=move", "memory=off")
        self.assertIn("확인했습니다", self.changeling("adopt", "check").stdout)
        call = self.calls()[-1]["argv"]
        self.assertIn("--strict-mcp-config", call)
        self.assertEqual(call[call.index("--tools") + 1], "")  # 도구 없이: 두뇌 파일을 읽어 표지를 맞히지 못하게 한다
        self.assertIn('{"disableAllHooks": true}', call)
        env = dict(self.env, FAKE_MODE="loggedout")
        r = self.changeling("adopt", "check", ok=False, env=env)
        self.assertIn("확인하지 못했습니다", r.stderr)
        self.assertTrue((self.brain / "instructions.md").exists())  # 확인하지 못한 것은 실패가 아니다: 그대로 둔다
        env = dict(self.env, FAKE_MODE="missed")
        r = self.changeling("adopt", "check", ok=False, env=env)
        self.assertIn("원래대로 되돌렸습니다", r.stderr)
        self.assertEqual((self.claude / "CLAUDE.md").read_bytes(), original)
        self.assertFalse((self.brain / "instructions.md").exists())
        self.assertIs(json.loads((self.claude / "settings.json").read_text(encoding="utf-8"))["autoMemoryEnabled"], False)
        self.changeling("adopt", "undo")  # 남은 처리(자동 메모리 끄기)는 그대로 되돌릴 수 있다
        self.assertNotIn("autoMemoryEnabled", (self.claude / "settings.json").read_text(encoding="utf-8"))

    def test_an_unreadable_settings_file_is_never_overwritten(self):
        sp = self.claude / "settings.json"
        broken = '{"theme": "dark", "permissions": {"allow": ["Bash(ls)"]},}'  # 끝에 쉼표: JSON 으로 읽히지 않는다
        sp.write_text(broken, encoding="utf-8")
        self.plan()
        r = self.changeling("adopt", "apply", "memory=off", ok=False)
        self.assertIn("읽지 못해 아무것도 바꾸지 않았습니다", r.stderr)
        self.assertEqual(sp.read_text(encoding="utf-8"), broken)
        self.assertEqual(list((self.tmp / "home" / "adopt").glob("2*")), [])

    def test_a_hook_picked_in_one_settings_file_leaves_the_other_file_alone(self):
        local = self.claude / "settings.local.json"
        local.write_text(json.dumps({"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "~/.term/notify.sh"}]}]}}), encoding="utf-8")
        items = self.plan()
        lid = next(k for k in items if k.startswith("hook:settings.local.json:"))
        self.changeling("adopt", "apply", "memory=off", f"{lid}=remove")
        main = json.loads((self.claude / "settings.json").read_text(encoding="utf-8"))
        self.assertIn("SessionStart", main["hooks"])  # 같은 스크립트를 부르는 settings.json 의 훅은 그대로
        self.assertIs(main["autoMemoryEnabled"], False)
        lconf = json.loads(local.read_text(encoding="utf-8"))
        self.assertEqual(lconf, {"hooks": {}})  # 자동 메모리 끄기는 settings.json 에만 쓴다

    def test_a_failure_halfway_can_still_be_undone(self):
        before = self.tree()
        self.plan()
        skills = self.claude / "skills"
        skills.chmod(0o555)  # 스킬을 빼는 단계에서 실패하게 한다(앞의 지침 옮기기와 설정 바꾸기는 이미 했다)
        try:
            r = self.changeling("adopt", "apply", "instructions=move", "memory=off", "skill:note=remove", ok=False)
        finally:
            skills.chmod(0o755)
        self.assertNotEqual(r.returncode, 0)
        self.assertNotEqual((self.claude / "CLAUDE.md").read_bytes(), before["CLAUDE.md"])
        self.changeling("adopt", "undo")
        self.assertEqual(self.tree(), before)

    def test_linked_skills_and_agents_lose_only_the_link_and_come_back_as_links(self):
        """이 맥의 개인 스킬 가운데 셋이 링크다. 빼면 링크만 지우고 원본은 둔다. 되돌리면 같은 곳을 가리키는 링크로 돌아온다."""
        dot = self.tmp / "dotfiles"
        (dot / "myskill").mkdir(parents=True)
        (dot / "myskill" / "SKILL.md").write_text("---\nname: myskill\ndescription: 원본 스킬\n---\n원본\n", encoding="utf-8")
        (dot / "rev.md").write_text("---\nname: rev\n---\n검토한다\n", encoding="utf-8")
        (self.claude / "skills" / "myskill").symlink_to(dot / "myskill")
        (self.claude / "agents").mkdir(exist_ok=True)
        (self.claude / "agents" / "rev.md").symlink_to(dot / "rev.md")
        items = self.plan()
        self.assertIn("링크라 빼면 링크만 지우고", items["skill:myskill"])
        self.changeling("adopt", "apply", "skill:myskill=remove", "agent:rev=remove")
        self.assertFalse(os.path.lexists(self.claude / "skills" / "myskill"))
        self.assertFalse(os.path.lexists(self.claude / "agents" / "rev.md"))
        self.assertTrue((dot / "myskill" / "SKILL.md").is_file())  # 가리키던 원본은 그대로다
        self.assertTrue((dot / "rev.md").is_file())
        self.changeling("adopt", "undo")
        for link, target in ((self.claude / "skills" / "myskill", dot / "myskill"), (self.claude / "agents" / "rev.md", dot / "rev.md")):
            self.assertTrue(link.is_symlink(), link)
            self.assertEqual(os.readlink(link), str(target))
        # 대상이 사라진 링크 에이전트도 뺄 수 있고, 되돌리면 같은 곳을 가리키는 링크로 돌아온다
        (self.claude / "agents" / "gone.md").symlink_to(dot / "nowhere.md")
        self.assertIn("agent:gone\t", "\n".join(self.plan().values()) + "\t")
        self.changeling("adopt", "apply", "agent:gone=remove")
        self.assertFalse(os.path.lexists(self.claude / "agents" / "gone.md"))
        # 그 자리에 다른 곳을 가리키는 링크가 생겼으면 그냥은 막고, --force 면 원래 링크로 바꾼다
        (self.claude / "agents" / "gone.md").symlink_to(dot / "rev.md")
        self.assertIn("바뀐 파일", self.changeling("adopt", "undo", ok=False).stderr)
        self.changeling("adopt", "undo", "--force")
        self.assertEqual(os.readlink(self.claude / "agents" / "gone.md"), str(dot / "nowhere.md"))

    def test_memory_is_advised_off_only_after_the_brain_took_it_in(self):
        sp = self.brain / ".changeling" / "state.json"
        st = json.loads(sp.read_text(encoding="utf-8")) if sp.exists() else {}
        st["last_dream"] = "2999-01-01"  # 정리가 그 메모 뒤에 통합했다
        sp.write_text(json.dumps(st), encoding="utf-8")
        items = self.plan()
        self.assertIn("권함: off", items["memory"])
        self.assertIn("메모를 두뇌로 들였다", items["memory"])

    def test_background_sessions_cannot_change_the_users_settings(self):
        """뒤에서 도는 정리 세션도 changeling 을 부를 수 있다. 흡수 설치의 적용·되돌리기·확인은 사람이 있는 세션에서만 된다."""
        self.plan()
        child = dict(self.env, CHANGELING_CHILD="1")
        before = (self.claude / "settings.json").read_bytes()
        for op in (("apply", "memory=off"), ("undo",), ("check",)):
            r = self.changeling("adopt", *op, ok=False, env=child)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("사람이 있는 세션", r.stderr)
        self.assertEqual((self.claude / "settings.json").read_bytes(), before)
        self.assertIn("instructions", self.changeling("adopt", "plan", env=child).stdout)  # 보기만 하는 계획은 된다

    def test_moved_instructions_over_two_hundred_lines_are_flagged(self):
        """Anthropic 문서가 지침 파일을 200줄 아래로 두라고 한다(길면 덜 지켜진다). 옮긴 사용자 지침도 그 기준으로 알린다."""
        (self.brain / "instructions.md").write_text("# 사용자 지침\n" + "".join(f"- 규칙 {i}\n" for i in range(198)), encoding="utf-8")
        self.assertNotIn("사용자 지침이", self.changeling("lint").stdout)
        (self.brain / "instructions.md").write_text("# 사용자 지침\n" + "".join(f"- 규칙 {i}\n" for i in range(200)), encoding="utf-8")
        self.assertIn("사용자 지침이 202줄", self.changeling("lint").stdout)

    def test_moved_instructions_copied_into_the_profile_are_flagged(self):
        """옮긴 지침은 instructions.md 한 곳에만 둔다. 세션이 프로필에 다시 적은 일이 있어(실제 세션) 검사가 알린다."""
        (self.brain / "instructions.md").write_text("# 사용자 지침\n\n- 보고는 표 하나로 끝낸다.\n", encoding="utf-8")
        self.assertNotIn("옮긴 사용자 지침", self.changeling("lint").stdout)
        prof = self.brain / "profile.md"
        prof.write_text(prof.read_text(encoding="utf-8") + "\n- 보고는 표 하나로 끝낸다. (출처: 지침 파일)\n", encoding="utf-8")
        self.assertIn("옮긴 사용자 지침(instructions.md)과 같은 줄이 1개", self.changeling("lint").stdout)

    def test_a_linked_instructions_file_is_not_moved(self):
        real = self.tmp / "dotfiles-CLAUDE.md"
        real.write_text("# 점파일에서 관리하는 규칙\n", encoding="utf-8")
        (self.claude / "CLAUDE.md").unlink()
        (self.claude / "CLAUDE.md").symlink_to(real)
        items = self.plan()
        self.assertIn("처리: keep\t", items["instructions"])
        self.assertIn("링크", items["instructions"])


class ProjectTest(Base):
    """두뇌 안의 도구 사본: Claude 프로젝트의 폴더 접근처럼 두뇌 폴더만 열리고 훅이 돌지 않는 곳에서 쓰는 길."""

    def tool(self):
        return self.brain / ".changeling" / "tool"

    def test_init_puts_a_tool_copy_in_the_brain_that_git_ignores(self):
        t = self.tool()
        self.assertTrue((t / "scripts" / "changeling.py").exists())
        self.assertTrue((t / "skills" / "work" / "SKILL.md").exists(), "절차를 읽을 스킬 사본이 없다")
        self.assertFalse((t / "eval").exists(), "검색 평가 자료까지 복사했다")
        self.assertFalse(list(t.rglob("__pycache__")))
        r = subprocess.run(["git", "status", "--porcelain"], cwd=self.brain, capture_output=True, text=True, env=self.env)
        self.assertNotIn(".changeling", r.stdout, "도구 사본이 두뇌의 git 에 들어간다")

    def test_copy_is_left_alone_until_the_kit_changes(self):
        stamp = (self.tool() / ".stamp").read_text(encoding="utf-8")
        marker = self.tool() / "scripts" / "marker"
        marker.write_text("x", encoding="utf-8")
        self.hook("session-start", {"source": "startup"})
        self.assertTrue(marker.exists(), "바뀐 것이 없는데 사본을 다시 만들었다")
        m = load(self.env)
        (self.tool() / ".stamp").write_text("old", encoding="utf-8")  # 키트가 바뀐 것과 같다
        with unittest.mock.patch.dict(os.environ, self.env):
            self.assertTrue(m.install_tool(self.brain))
        self.assertFalse(marker.exists(), "키트가 바뀌었는데 사본을 새로 맞추지 않았다")
        self.assertEqual((self.tool() / ".stamp").read_text(encoding="utf-8"), stamp)

    def test_agents_md_text_runs_through_the_tool_copy(self):
        out = self.changeling("agents").stdout
        script = self.tool() / "scripts" / "changeling.py"
        self.assertIn(f'python3 "{script}" context', out)
        self.assertIn(f"{self.tool() / 'skills'}/<이름>/SKILL.md", out)
        env = dict(self.env, CHANGELING_HOME=str(self.tmp / "elsewhere"))  # 다른 도구에는 키트의 설정이 없을 수 있다
        env.pop("CHANGELING_BRAIN")
        r = subprocess.run([sys.executable, str(script), "context"], capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("두뇌 안의 도구 사본으로 돌고 있다", r.stdout)

    def test_the_copy_finds_its_brain_without_config_or_env(self):
        env = dict(self.env, CHANGELING_HOME=str(self.tmp / "elsewhere"))  # ~/.changeling 이 없는 곳(프로젝트의 기기 셸)
        env.pop("CHANGELING_BRAIN")
        script = self.tool() / "scripts" / "changeling.py"
        r = subprocess.run([sys.executable, str(script), "status"], capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(str(self.brain), r.stdout)
        r = subprocess.run([sys.executable, str(script), "context"], capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("두뇌 안의 도구 사본으로 돌고 있다", r.stdout)
        self.assertIn(str(self.tool() / "skills"), r.stdout)
        self.assertIn(str(self.brain), r.stdout)
        r = subprocess.run([sys.executable, str(script), "new", "domain", "billing", "--desc", "청구"],
                           capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.brain / "domain" / "billing.md").exists(), "사본이 다른 두뇌에 썼다")
        self.assertFalse((self.tmp / "elsewhere" / "config.json").exists() and
                         "cli" in json.loads((self.tmp / "elsewhere" / "config.json").read_text(encoding="utf-8")))

    def test_context_from_the_installed_tool_has_no_preface(self):
        out = self.changeling("context").stdout
        self.assertNotIn("도구 사본으로 돌고", out)
        self.assertIn("[changeling]", out)

    def test_project_prints_the_guide_and_off_removes_the_copy_for_good(self):
        out = self.changeling("project").stdout
        self.assertIn(str(self.brain), out)
        self.assertIn(f'$HOME/mnt/{self.brain.name}/.changeling/tool/scripts/changeling.py" context', out)
        self.changeling("project", "--off")
        self.assertFalse(self.tool().exists())
        self.hook("session-start", {"source": "startup"})
        self.assertFalse(self.tool().exists(), "껐는데 세션 시작이 사본을 다시 만들었다")
        self.changeling("project")
        self.assertTrue((self.tool() / "scripts" / "changeling.py").exists(), "다시 켜지 않았다")

    def test_no_commit_where_files_cannot_be_deleted(self):
        (self.brain / "profile.md").write_text("바뀜\n", encoding="utf-8")
        m = load(self.env)
        real = Path.unlink

        def unlink(p, *a, **kw):
            if p.name == "changeling-probe":
                raise PermissionError(1, "Operation not permitted")
            return real(p, *a, **kw)
        before = subprocess.run(["git", "rev-list", "--count", "HEAD"], cwd=self.brain, capture_output=True, text=True,
                                env=self.env).stdout
        with unittest.mock.patch.dict(os.environ, self.env), unittest.mock.patch.object(Path, "unlink", unlink):
            self.assertFalse(m.deletable(self.brain / ".git"))
            self.assertFalse(m.snapshot(self.brain, "x"))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                m.cmd_commit(argparse.Namespace(message="x"))
        self.assertIn("커밋하지 않았습니다", out.getvalue())
        after = subprocess.run(["git", "rev-list", "--count", "HEAD"], cwd=self.brain, capture_output=True, text=True,
                               env=self.env).stdout
        self.assertEqual(before, after)
        self.assertFalse((self.brain / ".git" / "index.lock").exists())
        self.changeling("commit", "-m", "지울 수 있는 곳에서는 커밋한다")
        self.assertFalse((self.brain / ".git" / "changeling-probe").exists(), "시험 파일이 남았다")

class CorrectionTest(Base):
    """훅이 없는 곳(Claude Projects의 폴더 접근·클라우드 스레드)에서 받은 교정을 `changeling correction`으로 남긴다."""

    SAID = "보고서 날짜는 항상 YYYY-MM-DD로 쓰라고 했잖아"

    def test_correction_becomes_an_excerpt_a_signal_and_due_work(self):
        out = self.changeling("correction", self.SAID, "--context", "주간 보고 초안", "--fixed", "날짜 형식을 바꿨다",
                              "--where", "Claude 프로젝트 결제팀").stdout
        d = self.brain / "sources" / "raw" / "sessions"
        [f] = list(d.glob("manual-*.md"))
        self.assertIn(str(f), out)
        text = f.read_text(encoding="utf-8")
        self.assertIn("### 사용자", text)
        self.assertIn(self.SAID, text)
        self.assertIn("하던 일: 주간 보고 초안", text)
        self.assertIn("고친 것: 날짜 형식을 바꿨다", text)
        self.assertIn("- 폴더: Claude 프로젝트 결제팀", text)
        self.assertIn("출처: 훅 없이 남긴 교정", text)
        sig = [json.loads(x) for x in self.read(".changeling/signals.jsonl").splitlines()]
        self.assertEqual([(x["kind"], x["session_id"], x["via"]) for x in sig], [("correction", f.stem, "manual")])
        q = [json.loads(x) for x in self.read(".changeling/queue.jsonl").splitlines()]
        self.assertEqual([(x["session_id"], x["reason"], x["transcript_path"]) for x in q], [(f.stem, "manual", "")])
        # 교정이 든 대기는 세 개가 쌓이기를 기다리지 않고 다음 정리에서 배운다
        self.assertIn("정리 대기 세션 1개", self.changeling("maintain", "--why").stdout)
        self.assertIn("훅 없이 남긴 교정", self.changeling("queue", "list").stdout)

    def test_the_words_count_as_the_users_for_promote(self):
        self.changeling("correction", self.SAID)
        self.new("domain", "보고서형식")
        r = self.changeling("promote", "보고서형식", "--by", "user", "--note", self.SAID,
                            env=dict(self.env, CHANGELING_CHILD="1"))
        self.assertIn("confirmed", self.read("domain/보고서형식.md"))
        self.assertEqual(r.returncode, 0)

    def test_background_sessions_cannot_write_user_words(self):
        r = self.changeling("correction", self.SAID, ok=False, env=dict(self.env, CHANGELING_CHILD="1"))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("사람이 있는 세션", r.stderr)
        self.assertFalse((self.brain / ".changeling" / "queue.jsonl").exists())

    def test_too_short_or_secret(self):
        r = self.changeling("correction", "틀림", ok=False)
        self.assertNotEqual(r.returncode, 0)
        self.changeling("correction", "키는 sk-ant-api03-" + "a" * 40 + " 이거 쓰지 말라고 했잖아, 메일은 kim@example.com")
        [f] = list((self.brain / "sources" / "raw" / "sessions").glob("manual-*.md"))
        text = f.read_text(encoding="utf-8")
        self.assertNotIn("sk-ant-api03-", text)
        self.assertNotIn("kim@example.com", text)
        self.assertIn("[REDACTED]", text)

    def test_a_queue_line_without_transcript_is_not_read_as_the_current_folder(self):
        # 빈 transcript_path 를 Path 로 만들면 '.'(있는 폴더)이 된다. 발췌본을 그 폴더로 덮어쓰거나 죽으면 안 된다
        self.changeling("correction", self.SAID)
        [f] = list((self.brain / "sources" / "raw" / "sessions").glob("manual-*.md"))
        before = f.read_text(encoding="utf-8")
        self.changeling("queue", "digest", f.stem)
        self.changeling("queue", "digest")
        self.assertEqual(f.read_text(encoding="utf-8"), before)
        self.changeling("queue", "done", f.stem, "--note", "교훈 1건")
        self.assertFalse(self.read(".changeling/queue.jsonl").strip())


class CloudPluginTest(unittest.TestCase):
    """claude.ai 에 올리는 클라우드판: 맨 위 bin/ 이 없고 훅이 python3 로 도구를 직접 부른다."""

    def test_build_has_no_bin_and_hooks_call_the_script(self):
        tool = CHANGELING.parent.parent.parent / "tools" / "cloud_plugin.py"
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "changeling"
            subprocess.run([sys.executable, str(tool), "build", str(out)], check=True, capture_output=True)
            self.assertFalse((out / "bin").exists())
            self.assertFalse((out / "skills" / "setup").exists())
            self.assertTrue((out / ".claude-plugin" / "plugin.json").exists())
            hooks = json.loads((out / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
            cmds = [h["command"] for gs in hooks.values() for g in gs for h in g["hooks"]]
            self.assertTrue(cmds)
            for c in cmds:
                self.assertTrue(c.startswith('python3 "${CLAUDE_PLUGIN_ROOT}/scripts/changeling.py" hook '), c)
            z = Path(d) / "probe.zip"
            subprocess.run([sys.executable, str(tool), "probe", str(z)], check=True, capture_output=True)
            import zipfile
            self.assertIn("scripts/probe.py", zipfile.ZipFile(z).namelist())


class RemoteTest(Base):
    """두뇌 원격: 클라우드 스레드가 두뇌 저장소의 클론을 두뇌로 쓰고, 남긴 것은 `changeling-in/` 브랜치로 보낸다.
    두뇌가 있는 컴퓨터의 `remote sync` 가 inbox/ 와 교정 발췌본만 들이고 나머지는 남겨 둔다(GUIDE 18.8)."""

    def setUp(self):
        super().setUp()
        self.bare = self.tmp / "remote.git"
        subprocess.run(["git", "init", "-q", "--bare", str(self.bare)], check=True, env=self.env)
        out = self.changeling("remote", "set", str(self.bare)).stdout
        self.assertIn("올림 됨", out)
        self.clone = self.tmp / "cloud" / "acme-brain"
        self.clone.parent.mkdir()
        subprocess.run(["git", "clone", "-q", str(self.bare), str(self.clone)], check=True, env=self.env, capture_output=True)
        self.cenv = dict(self.env, CHANGELING_HOME=str(self.tmp / "cloudhome"), CLAUDE_CODE_REMOTE="true",
                         CLAUDE_PROJECT_DIR=str(self.clone))
        self.cenv.pop("CHANGELING_BRAIN")

    def cloud(self, *args, stdin=None, ok=True, env=None):
        r = subprocess.run([sys.executable, str(CHANGELING), *args], input=stdin, capture_output=True, text=True,
                           env=env or self.cenv, cwd=self.clone)
        if ok:
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def main(self):
        return subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=self.brain, capture_output=True,
                              text=True).stdout.strip()

    def branches(self):
        r = subprocess.run(["git", "for-each-ref", "--format=%(refname:short)", "refs/heads/changeling-in/"],
                           cwd=self.bare, capture_output=True, text=True)
        return r.stdout.split()

    def clean(self, d):
        return subprocess.run(["git", "status", "--porcelain"], cwd=d, capture_output=True, text=True).stdout.strip()

    def test_cloud_session_reads_the_clone_and_leaves_it_clean(self):
        out = self.cloud("context").stdout
        self.assertIn("클라우드 세션에서 두뇌 저장소의 클론으로 돌고 있다", out)
        self.assertIn(str(self.clone), out)
        envf = self.tmp / "envfile"
        envf.write_text("", encoding="utf-8")
        env = dict(self.cenv, CLAUDE_ENV_FILE=str(envf), PATH="/usr/bin:/bin")
        r = self.cloud("hook", "session-start", stdin=json.dumps({"source": "startup"}), env=env)
        ctx = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("remote send", ctx)
        self.assertIn("export PATH=", envf.read_text(encoding="utf-8"))
        shim = self.tmp / "cloudhome" / "bin" / "changeling"
        self.assertTrue(os.access(shim, os.X_OK))
        tip = self.cloud("hook", "prompt-submit", stdin=json.dumps({"prompt": "아니 그거 틀렸잖아, 다시 해", "session_id": "s1"})).stdout
        self.assertIn("remote send", tip)
        self.cloud("hook", "session-end", stdin=json.dumps({"session_id": "s1", "transcript_path": str(self.tmp / "x.jsonl")}))
        self.assertEqual(self.clean(self.clone), "", "클라우드 세션이 읽기만 했는데 클론이 바뀌었다")
        self.assertFalse((self.clone / ".changeling" / "queue.jsonl").exists(), "클라우드 세션이 정리 대기를 쌓았다")

    def test_cloud_mode_needs_a_remote_marker_and_no_install(self):
        env = dict(self.cenv)
        env.pop("CLAUDE_CODE_REMOTE")
        r = self.cloud("context", ok=False, env=env)
        self.assertNotIn("클라우드 세션에서", r.stdout)
        env = dict(self.cenv, CHANGELING_HOME=str(self.tmp / "home"))  # 설치가 있는 컴퓨터는 클라우드로 치지 않는다
        self.assertNotIn("클라우드 세션에서", self.cloud("context", env=env).stdout)

    def test_cloud_session_without_a_brain_clone_only_says_one_line(self):
        empty = self.tmp / "a" / "b" / "other-repo"  # 옆 폴더에 두뇌가 없는 자리
        empty.mkdir(parents=True)
        env = dict(self.cenv, CLAUDE_PROJECT_DIR=str(empty), HOME=str(empty))
        r = subprocess.run([sys.executable, str(CHANGELING), "hook", "session-start"], input="{}", capture_output=True,
                           text=True, env=env, cwd=empty)
        ctx = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("두뇌 저장소의 클론이 없어", ctx)
        self.assertNotIn("setup", ctx)
        self.assertEqual(list(empty.iterdir()), [], "두뇌가 없는 저장소에 무언가를 만들었다")

    def test_cloud_refuses_everything_but_send(self):
        for act in ("sync", "status", "off"):
            r = self.cloud("remote", act, ok=False)
            self.assertIn("remote send", r.stderr)
        r = self.changeling("remote", "off", ok=False, env=dict(self.env, CHANGELING_CHILD="1"))
        self.assertIn("뒤에서 도는 세션", r.stderr)

    def test_send_then_sync_takes_inbox_and_corrections_and_holds_the_rest(self):
        self.assertIn("보낼 것이 없습니다", self.cloud("remote", "send").stdout)
        self.cloud("correction", "보고서 날짜는 항상 YYYY-MM-DD로 쓰라고 했잖아", "--where", "결제팀 프로젝트")
        (self.clone / "inbox").mkdir(exist_ok=True)
        (self.clone / "inbox" / "term.md").write_text("# 정산일\n매월 25일이다.\n", encoding="utf-8")
        self.assertIn("보냈습니다: changeling-in/", self.cloud("remote", "send").stdout)
        self.assertNotIn("log.md", subprocess.run(["git", "show", "--stat", "HEAD"], cwd=self.clone, capture_output=True,
                                                  text=True).stdout, "클라우드 세션이 log.md 를 고쳐 보냈다")
        with open(self.clone / "rules.md", "a", encoding="utf-8") as fh:
            fh.write("- 클라우드에서 고친 규칙\n")
        out = self.cloud("remote", "send").stdout
        self.assertIn("저절로 들어가지 않고", out)
        self.assertIn("rules.md", out)
        self.assertEqual(len(self.branches()), 2)

        out = self.changeling("remote", "sync").stdout
        self.assertIn("받아 들인 브랜치 1개, 교정 1건, 올림 됨", out)
        self.assertIn("남겨 둔 브랜치", out)
        self.assertIn("rules.md", out)
        self.assertIn("매월 25일", self.read("inbox/term.md"))
        self.assertNotIn("클라우드에서 고친 규칙", self.read("rules.md"))
        [f] = list((self.brain / "sources" / "raw" / "sessions").glob("manual-*.md"))
        q = [json.loads(x) for x in self.read(".changeling/queue.jsonl").splitlines()]
        self.assertEqual([(x["session_id"], x["reason"]) for x in q], [(f.stem, "manual")])
        sig = [json.loads(x) for x in self.read(".changeling/signals.jsonl").splitlines()]
        self.assertEqual([(x["kind"], x["via"]) for x in sig], [("correction", "cloud")])
        self.assertIn("[remote] 클라우드에서 받음", self.read("log.md"))
        self.assertEqual(len(self.branches()), 1, "들인 브랜치를 원격에서 지우지 않았다")
        self.assertEqual(self.clean(self.brain), "")
        st = self.changeling("remote", "status").stdout
        self.assertIn("들이지 않고 남겨 둔 브랜치", st)
        ctx = self.context("session-start", {"source": "startup"})
        self.assertIn("저절로 들이지 않은 브랜치", ctx)
        self.assertNotIn("저절로 들이지 않은 브랜치", self.context("session-start", {"source": "startup"}), "같은 알림을 두 번 했다")
        # 원격의 main 에 들인 것이 올라가 있다
        log = subprocess.run(["git", "log", "--oneline", self.main()], cwd=self.bare, capture_output=True, text=True).stdout
        self.assertIn("클라우드에서 받은 것", log)

    def test_a_secret_in_a_sent_file_is_held_and_rolled_back(self):
        (self.clone / "inbox").mkdir(exist_ok=True)
        (self.clone / "inbox" / "a.md").write_text("정상\n", encoding="utf-8")
        self.cloud("remote", "send")
        # 보내는 쪽 검사를 건너뛴 브랜치(다른 도구가 올린 것)도 받는 쪽에서 막는다
        (self.clone / "inbox" / "b.md").write_text(f"키 {FAKE_KEY}\n", encoding="utf-8")
        r = self.cloud("remote", "send", ok=False)
        self.assertIn("비밀값", r.stderr)
        subprocess.run(["git", "add", "-A"], cwd=self.clone, env=self.env, check=True)
        subprocess.run(["git", "commit", "-qm", "x"], cwd=self.clone, env=self.env, check=True)
        subprocess.run(["git", "push", "-q", "origin", "HEAD:refs/heads/changeling-in/manual"], cwd=self.clone, env=self.env,
                       check=True, capture_output=True)
        out = self.changeling("remote", "sync").stdout
        self.assertIn("받아 들인 브랜치 1개", out)
        self.assertIn("비밀값으로 보이는 문자열", out)
        self.assertFalse((self.brain / "inbox" / "b.md").exists(), "비밀값이 든 파일을 남겼다")
        self.assertEqual(self.clean(self.brain), "")

    def test_tick_syncs_and_a_diverged_remote_is_not_overwritten(self):
        (self.clone / "inbox").mkdir(exist_ok=True)
        (self.clone / "inbox" / "a.md").write_text("받을 것\n", encoding="utf-8")
        self.cloud("remote", "send")
        self.changeling("tick")
        self.assertTrue((self.brain / "inbox" / "a.md").exists(), "예약 실행이 원격과 맞추지 않았다")
        # 다른 컴퓨터가 main 에 먼저 올렸다
        subprocess.run(["git", "fetch", "-q", "origin"], cwd=self.clone, env=self.env, check=True, capture_output=True)
        subprocess.run(["git", "reset", "-q", "--hard", "origin/" + self.main()], cwd=self.clone, env=self.env, check=True)
        (self.clone / "x.md").write_text("x\n", encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=self.clone, env=self.env, check=True)
        subprocess.run(["git", "commit", "-qm", "other"], cwd=self.clone, env=self.env, check=True)
        subprocess.run(["git", "push", "-q", "origin", "HEAD:" + self.main()], cwd=self.clone, env=self.env, check=True, capture_output=True)
        self.new("domain", "새페이지")
        self.changeling("commit", "-m", "로컬")
        out = self.changeling("remote", "sync").stdout
        self.assertIn("올림 안 됨", out)
        self.assertIn("pull --rebase", out)
        self.assertIn("두뇌 원격과 맞추지 못했다", self.context("session-start", {"source": "startup"}))

    def test_project_cloud_prints_the_setup_and_instructions(self):
        out = self.changeling("project", "--cloud", "--kit", "https://github.com/acme/changeling").stdout
        self.assertIn("되어 있다(" + str(self.bare), out)
        self.assertIn("remote.git 의 클론", out.replace("remote 의", "remote.git 의"))
        self.assertIn("git clone -q --depth 1 https://github.com/acme/changeling", out)
        self.assertIn("criteria --write", out)
        self.assertIn("changeling-harvest.md", out)


if __name__ == "__main__":
    unittest.main()


class RepoLessonTest(Base):
    """한 저장소에만 맞는 교훈은 두뇌의 rules.md 가 아니라 그 저장소 안에 제안한다. 뒤 세션은 저장소를 고치지 못하므로
    그 저장소에서 사람이 있는 세션이 열리면 알린다(changeling:retro 3번)."""

    def repo(self, name, remote):
        d = self.tmp / name
        d.mkdir()
        subprocess.run(["git", "init", "-q", str(d)], check=True, env=self.env)
        subprocess.run(["git", "-C", str(d), "remote", "add", "origin", remote], check=True, env=self.env)
        return d

    def start(self, cwd):
        return self.context("session-start", {"session_id": "s-repo", "source": "startup", "cwd": str(cwd)})

    def test_a_repo_lesson_is_told_only_in_that_repo_until_proposed(self):
        pay = self.repo("payments", "git@github.com:Acme/Payments.git")
        other = self.repo("web", "https://github.com/acme/web.git")
        p = self.new("lesson", "slow-marker", "--set", "repo=https://github.com/acme/payments")
        self.new("lesson", "날짜형식")  # repo 가 없는 교훈은 어느 저장소에서도 이 줄에 나오지 않는다
        out = self.start(pay)
        self.assertIn("이 저장소에 넣을 후보 교훈", out)
        self.assertIn(p.stem, out)
        self.assertNotIn("날짜형식", out.split("이 저장소에 넣을 후보 교훈")[1].splitlines()[0])
        self.assertNotIn("이 저장소에 넣을 후보 교훈", self.start(other))
        self.assertNotIn("이 저장소에 넣을 후보 교훈", self.start(self.tmp))  # 저장소가 아닌 폴더
        # 제안하고 나면(applied) 더 알리지 않는다
        self.changeling("lesson", p.stem, "applied", "--note", "payments .claude/rules/testing.md에 제안")
        self.assertNotIn("이 저장소에 넣을 후보 교훈", self.start(pay))

    def test_repo_can_be_named_by_folder_or_owner_and_name(self):
        pay = self.repo("payments", "ssh://git@github.com:22/acme/payments.git")
        a = self.new("lesson", "by-folder", "--set", "repo=payments")
        b = self.new("lesson", "by-owner", "--set", "repo=acme/payments")
        c = self.new("lesson", "not-this", "--set", "repo=acme/payments-web")
        out = self.start(pay)
        self.assertIn(a.stem, out)
        self.assertIn(b.stem, out)
        self.assertNotIn(c.stem, out)

    def test_norm_repo(self):
        m = load(self.env)
        for raw in ("git@github.com:Acme/Pay.git", "https://github.com/acme/pay/", "ssh://git@github.com:22/acme/pay.git",
                    "https://user:tok@github.com/acme/pay.git", "github.com/acme/pay"):
            self.assertEqual(m.norm_repo(raw), "github.com/acme/pay", raw)


class DesktopRoutineTest(WithFakeClaude):
    """되풀이되는 일을 Claude 데스크톱 앱의 로컬 예약 작업으로 옮긴다. 앱이 돌리면 changeling 예약 실행은 그 일을 돌리지 않고,
    결과물은 `routine record`로 남아 다음 세션이 같은 방식으로 알린다."""

    routine = RoutineTest.routine
    rstate = RoutineTest.rstate

    def test_export_gives_cron_folder_and_prompt(self):
        page = self.routine(schedule="weekly fri 08:30")
        out = self.changeling("routine", "export", "weekly-report-draft").stdout
        self.assertIn("- 이름: changeling-weekly-report-draft", out)
        self.assertIn(f"- 작업 폴더: {self.brain}", out)
        self.assertIn("Custom, `30 8 * * 5`", out)
        self.assertIn("changeling routine check weekly-report-draft", out)
        self.assertIn(str(page), out)
        self.assertIn(f"{self.brain / 'routines' / 'out' / 'weekly-report-draft'}/<오늘 날짜 YYYY-MM-DD>.md", out)
        self.assertIn("changeling routine record weekly-report-draft", out)
        self.assertEqual(self.calls(), [], "옮길 값만 낸다. 세션을 띄우지 않는다")

    def test_cron_of_every_schedule(self):
        m = load(self.env)
        cases = {"daily 07:05": ("5 7 * * *", True), "weekdays 09:00": ("0 9 * * 1-5", True),
                 "weekly sun 18:00": ("0 18 * * 0", True), "weekly mon 08:00": ("0 8 * * 1", True),
                 "monthly 25 10:30": ("30 10 25 * *", True), "quarterly 3 15 09:00": ("0 9 15 3,6,9,12 *", True),
                 "every 6h": ("0 */6 * * *", True), "every 5h": ("0 * * * *", False),
                 "biweekly 2026-12-11 08:30": ("30 8 * * 5", False)}  # 2026-12-11 은 금요일
        for spec, want in cases.items():
            self.assertEqual(m.cron_of(spec), want, spec)
        with self.assertRaises(ValueError):
            m.cron_of("sometimes")

    def test_marked_routine_is_not_run_by_tick_and_record_feeds_the_next_session(self):
        self.routine()
        self.assertEqual(self.changeling("routine", "check", "weekly-report-draft").stdout.split(":")[0], "돈다")
        self.changeling("routine", "export", "weekly-report-draft", "--mark")
        self.assertIn("runner: desktop", self.read("routines/weekly-report-draft.md"))
        self.changeling("tick")
        self.assertEqual(self.calls(), [], "데스크톱이 돌리는 일은 changeling 예약 실행이 돌리지 않는다")
        self.assertIn("Claude 데스크톱 예약 작업이 돌린다", self.changeling("routine", "list").stdout)
        # 데스크톱의 세션이 결과물을 쓰고 기록한다
        d = self.brain / "routines" / "out" / "weekly-report-draft"
        d.mkdir(parents=True)
        out = d / f"{time.strftime('%Y-%m-%d')}.md"
        out.write_text("# 주간 보고 초안\n", encoding="utf-8")
        self.changeling("routine", "record", "weekly-report-draft", str(out))
        r = self.changeling("routine", "check", "weekly-report-draft", ok=False)
        self.assertEqual((r.returncode, r.stdout.strip()), (1, "돌지 않는다: 이번 차례를 이미 했다"))
        ctx = self.context("session-start")
        self.assertIn(f"{out} (시험 운영)", ctx)
        self.changeling("routine", "pause", "weekly-report-draft")
        r = self.changeling("routine", "check", "weekly-report-draft", ok=False)
        self.assertIn("상태가 paused다", r.stdout)
        self.changeling("routine", "export", "weekly-report-draft", "--unmark")
        self.assertNotIn("runner:", self.read("routines/weekly-report-draft.md"))

    def test_check_without_any_record_is_a_first_run(self):
        self.routine()
        f = self.brain / ".changeling" / "routines.json"
        f.write_text("{}", encoding="utf-8")  # 예약 실행을 한 번도 돌리지 않은 컴퓨터
        self.assertTrue(self.changeling("routine", "check", "weekly-report-draft").stdout.startswith("돈다"))

    def test_record_only_takes_a_result_in_its_own_folder(self):
        self.routine()
        stray = self.brain / "domain" / "x.md"
        stray.write_text("x\n", encoding="utf-8")
        r = self.changeling("routine", "record", "weekly-report-draft", str(stray), ok=False)
        self.assertNotEqual(r.returncode, 0)
        d = self.brain / "routines" / "out" / "weekly-report-draft"
        d.mkdir(parents=True)
        (d / "empty.md").write_text("", encoding="utf-8")
        self.assertNotEqual(self.changeling("routine", "record", "weekly-report-draft", str(d / "empty.md"), ok=False).returncode, 0)
        self.assertNotEqual(self.changeling("routine", "record", "weekly-report-draft", str(d / ".." / ".." / ".." / "domain" / "x.md"),
                                            ok=False).returncode, 0)

    def test_background_sessions_cannot_hand_off(self):
        self.routine()
        r = self.changeling("routine", "export", "weekly-report-draft", "--mark", ok=False,
                            env=dict(self.env, CHANGELING_CHILD="1"))
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn("runner:", self.read("routines/weekly-report-draft.md"))


class UpgradeTest(Base):
    """키트의 새 판이 두뇌의 템플릿(절차 글, 폴더 README, _schema.md)을 손대지 않은 것만 새 판으로 바꾼다."""

    OLD = "# lessons\n\n옛 판의 설명이다.\n"

    def known(self, **extra):
        f = self.tmp / "known.json"
        data = {"lessons/README.md": [hashlib.sha256(self.OLD.encode()).hexdigest()], **extra}
        f.write_text(json.dumps(data), encoding="utf-8")
        self.env["CHANGELING_TEMPLATE_KNOWN"] = str(f)

    def tpl(self, rel):
        return (CHANGELING.parent.parent / "templates" / "brain" / rel).read_text(encoding="utf-8")

    def test_a_fresh_brain_is_up_to_date(self):
        self.assertIn("두뇌가 키트", self.changeling("upgrade").stdout)

    def test_untouched_old_template_is_replaced_and_edited_one_is_kept(self):
        self.known(**{"process/README.md": ["0" * 64]})
        (self.brain / "lessons" / "README.md").write_text(self.OLD, encoding="utf-8")
        mine = self.tpl("process/README.md") + "\n- 우리 팀은 플레이북을 영어로도 쓴다\n"
        (self.brain / "process" / "README.md").write_text(mine, encoding="utf-8")
        (self.brain / "rules.md").write_text("## 규칙\n- 내 규칙\n", encoding="utf-8")
        (self.brain / "routines" / "README.md").unlink()
        out = self.changeling("upgrade", "--check").stdout
        self.assertIn("새 판으로 바꿀 템플릿: lessons/README.md", out)
        self.assertEqual(self.read("lessons/README.md"), self.OLD, "--check 는 바꾸지 않는다")
        out = self.changeling("upgrade").stdout
        self.assertIn("새 판으로 바꾼 템플릿: lessons/README.md", out)
        self.assertIn("새로 만든 파일: routines/README.md", out)
        self.assertIn("그대로 둔 파일: process/README.md", out)
        self.assertNotIn("rules.md", out, "쓰면서 채우는 파일은 달라도 알리지 않는다")
        self.assertEqual(self.read("lessons/README.md"), self.tpl("lessons/README.md"))
        self.assertEqual(self.read("process/README.md"), mine, "고친 흔적이 있는 파일은 그대로 둔다")
        self.assertEqual(self.read("rules.md"), "## 규칙\n- 내 규칙\n")
        self.assertIn("[upgrade]", self.read("log.md"))
        self.assertIn("템플릿을 고쳐 새 판을 받지 않은 파일 1개", self.changeling("doctor", ok=False).stdout)

    def test_session_start_upgrades_once_the_kit_changed(self):
        self.known()
        (self.brain / "lessons" / "README.md").write_text(self.OLD, encoding="utf-8")
        self.context("session-start", {"session_id": "s1", "source": "startup"})
        self.assertEqual(self.read("lessons/README.md"), self.OLD, "init 뒤 판이 그대로면 세션 시작은 보지 않는다")
        st = json.loads(self.read(".changeling/state.json"))
        st["template_stamp"] = "old"
        (self.brain / ".changeling" / "state.json").write_text(json.dumps(st), encoding="utf-8")
        self.context("session-start", {"session_id": "s2", "source": "startup"})
        self.assertEqual(self.read("lessons/README.md"), self.tpl("lessons/README.md"))

    def test_a_brain_from_a_newer_kit_is_left_alone(self):
        self.known()
        (self.brain / "lessons" / "README.md").write_text(self.OLD, encoding="utf-8")
        st = json.loads(self.read(".changeling/state.json"))
        st["kit_version"] = "9.0.0"
        (self.brain / ".changeling" / "state.json").write_text(json.dumps(st), encoding="utf-8")
        self.assertIn("더 새 판의 키트(9.0.0)", self.changeling("upgrade").stdout)
        self.assertEqual(self.read("lessons/README.md"), self.OLD)
        self.assertIn("더 새 판 9.0.0", self.changeling("doctor", ok=False).stdout)

    def test_background_sessions_only_check(self):
        r = self.changeling("upgrade", ok=False, env=dict(self.env, CHANGELING_CHILD="1"))
        self.assertNotEqual(r.returncode, 0)
        self.changeling("upgrade", "--check", env=dict(self.env, CHANGELING_CHILD="1"))

    def test_versions_and_known_list_agree(self):
        root = CHANGELING.parent.parent
        m = load(self.env)
        self.assertEqual(json.loads((root / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"], m.VERSION)
        known = json.loads((root / "templates" / "brain.known.json").read_text(encoding="utf-8"))
        for rel, shas in known.items():
            f = root / "templates" / "brain" / rel
            if f.exists():
                self.assertNotIn(hashlib.sha256(f.read_bytes()).hexdigest(), shas, f"{rel}: 지금 판이 지난 판 목록에 있다")


class ForgetTest(Base):
    """한 사람이나 한 자료를 두뇌 전체(페이지, 세션 발췌본, 원본, 도구의 기록)에서 지운다."""

    def test_a_person_is_shown_first_then_removed_everywhere(self):
        p = self.new("domain", "billing-team", "--desc", "결제팀 사람과 역할")
        with p.open("a", encoding="utf-8") as fh:
            fh.write("- 담당: 김민수 (minsu.kim@acme.example)\n- 승인: 박지은\n")
        d = self.brain / "sources" / "raw" / "sessions"
        d.mkdir(parents=True, exist_ok=True)
        (d / "s1.md").write_text("### 사용자 2026-01-05T10:00\n김민수 님이 승인했어\n", encoding="utf-8")
        self.changeling("correction", "김민수 말고 박지은이 승인한다고 했잖아")
        before = self.changeling("forget", "김민수", "minsu.kim@acme.example").stdout
        self.assertIn("domain/billing-team.md", before)
        self.assertIn("sources/raw/sessions/s1.md", before)
        self.assertIn("--apply", before)
        self.assertIn("김민수", p.read_text(encoding="utf-8"), "--apply 없이는 바꾸지 않는다")
        self.assertNotEqual(self.changeling("forget", "김민수", "--apply", ok=False,
                                            env=dict(self.env, CHANGELING_CHILD="1")).returncode, 0)
        out = self.changeling("forget", "김민수", "minsu.kim@acme.example", "--apply").stdout
        self.assertIn("git 기록에는 지우기 전 내용이 남아 있습니다", out)
        for f in self.brain.rglob("*"):
            if f.is_file() and ".git" not in f.relative_to(self.brain).parts[:1] and "tool" not in f.relative_to(self.brain).parts[:2]:
                with contextlib.suppress(UnicodeDecodeError):
                    self.assertNotIn("김민수", f.read_text(encoding="utf-8"), f)
        self.assertIn("- 담당: [지움] ([지움])", p.read_text(encoding="utf-8"))
        self.assertIn("박지은", p.read_text(encoding="utf-8"))
        self.assertIn("[forget]", self.read("log.md"))
        for ln in self.read(".changeling/signals.jsonl").splitlines():
            json.loads(ln)  # 도구의 기록은 고친 뒤에도 읽힌다

    def test_a_source_card_and_its_raw_file_go_and_mentions_are_cleared(self):
        src = self.tmp / "vendor-contract.txt"
        src.write_text("계약 단가 1,200원\n", encoding="utf-8")
        inbox = self.brain / "inbox" / "vendor-contract.txt"
        shutil.copyfile(src, inbox)
        card = Path(self.changeling("intake", "inbox/vendor-contract.txt", "--desc", "업체 계약서").stdout.strip().splitlines()[0])
        slug = card.stem
        raw = self.brain / load(self.env).Page(self.brain, card).get("raw")
        self.assertTrue(raw.exists())
        p = self.new("domain", "vendor-price", "--desc", "업체 단가")
        with p.open("a", encoding="utf-8") as fh:
            fh.write(f"- 단가는 1,200원이다 (출처: [[{slug}]])\n- 폴더 이름 {slug} 은 다른 자료에도 쓴다\n")
        self.assertIn("파일째 지움", self.changeling("forget", "--source", slug).stdout)
        self.changeling("forget", "--source", slug, "--apply")
        self.assertFalse(card.exists())
        self.assertFalse(raw.exists())
        self.assertIn("(출처: [지움])", p.read_text(encoding="utf-8"))
        self.assertIn(f"폴더 이름 {slug} 은", p.read_text(encoding="utf-8"), "카드 이름이 [[ ]] 밖에 있으면 지우지 않는다")

    def test_short_words_are_refused(self):
        self.assertNotEqual(self.changeling("forget", "김", ok=False).returncode, 0)
        self.assertNotEqual(self.changeling("forget", ok=False).returncode, 0)
