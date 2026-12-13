import json
import os
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "plugin" / "scripts" / "survey.py"
sys.path.insert(0, str(SCRIPT.parent))
import survey  # noqa: E402

NFD_NAME = unicodedata.normalize("NFD", "기획서.docx")


def touch(p, text="x"):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def listing(top):
    out = []
    for dp, dn, fn in os.walk(top):
        for n in dn + fn:
            st = os.lstat(os.path.join(dp, n))
            out.append((os.path.join(dp, n), st.st_mtime_ns, st.st_size))
    return sorted(out)


class SurveyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name).resolve() / "home"
        h = self.home
        for n in ("회의록.docx", "예산.hwp", "보고서.pdf"):
            touch(h / "Documents" / "업무자료" / n)
        touch(h / "Documents" / "업무자료" / NFD_NAME)
        touch(h / "Documents" / "볼트" / ".obsidian" / "app.json")
        touch(h / "Documents" / "볼트" / "a.md")
        touch(h / "Documents" / "볼트" / "sub" / "b.md")
        for i in range(5):
            touch(h / "Documents" / "노션" / f"페이지{i} {i:032x}.md")
        touch(h / "Documents" / "proj" / ".git" / "HEAD", "ref")
        touch(h / "Documents" / "proj" / "CLAUDE.md")
        touch(h / "Documents" / "proj" / "README.md")
        for i in range(4):
            touch(h / "Documents" / "proj" / "node_modules" / "dep" / f"d{i}.pdf")
        loop = h / "Documents" / "loop"
        loop.mkdir(parents=True)
        self.has_symlink = True
        try:
            os.symlink(str(h / "Documents"), str(loop / "up"))
        except (OSError, NotImplementedError):
            self.has_symlink = False
        touch(h / "Downloads" / "chatgpt-export.zip")
        self.claude = h / ".claude"
        touch(self.claude / "projects" / "x" / "s1.jsonl")
        touch(self.claude / "projects" / "x" / "s2.jsonl")
        touch(self.claude / "projects" / "x" / "memory" / "m.md")
        touch(self.claude / "skills" / "foo" / "SKILL.md")
        touch(h / "Dropbox" / "a.txt")

    def run_survey(self, **kw):
        return survey.survey(home=self.home, claude_dir=self.claude, **kw)

    def test_inventory(self):
        r = self.run_survey()
        json.dumps(r)
        self.assertFalse(r["truncated"])
        docs = {d["path"]: d for d in r["doc_folders"]}
        work = docs[unicodedata.normalize("NFC", str(self.home / "Documents" / "업무자료"))]
        self.assertEqual(work["total"], 4)
        self.assertEqual(work["counts"], {"docx": 2, "hwp": 1, "pdf": 1})
        self.assertIn("기획서.docx", work["samples"])
        self.assertTrue(all(unicodedata.is_normalized("NFC", s) for s in work["samples"]))
        totals = [d["total"] for d in r["doc_folders"]]
        self.assertEqual(totals, sorted(totals, reverse=True))
        self.assertFalse(any("node_modules" in p for p in docs))
        kinds = {v["kind"]: v for v in r["vaults"]}
        self.assertEqual(kinds["obsidian"]["notes"], 2)
        self.assertEqual(kinds["notion-export"]["notes"], 5)
        repo = [x for x in r["repos"] if x["path"].endswith("proj")][0]
        self.assertTrue(repo["has_claude_md"])
        self.assertTrue(repo["has_readme"])
        self.assertFalse(repo["has_agents_md"])
        ai = {}
        for f in r["ai_tools"]:
            ai.setdefault(f["kind"], []).append(f)
        tr = ai["claude-transcripts"][0]
        self.assertEqual(tr["count"], 2)
        self.assertEqual(ai["claude-memory"][0]["count"], 1)
        self.assertEqual(ai["claude-skills"][0]["count"], 1)
        self.assertTrue(any(f["path"].endswith("proj/CLAUDE.md") for f in ai["claude-instructions"]))
        self.assertTrue(any(f["path"].endswith("chatgpt-export.zip") for f in ai["chat-export"]))
        self.assertEqual([c["kind"] for c in r["cloud"]], ["dropbox"])
        self.assertIn("훑지 않았다", r["cloud"][0]["note"])
        self.assertFalse(any("Dropbox" in p for p in r["roots"]))

    def test_symlink_loop_is_not_followed(self):
        if not self.has_symlink:
            self.skipTest("symlink 미지원")
        r = self.run_survey(max_seconds=10)
        self.assertFalse(r["truncated"])
        self.assertFalse(any("/up" in d["path"] for d in r["doc_folders"]))

    def test_zero_seconds_truncates(self):
        r = self.run_survey(max_seconds=0)
        self.assertTrue(r["truncated"])
        self.assertTrue(r["truncated_reason"])

    def test_depth_limit_truncates(self):
        r = self.run_survey(roots=[self.home / "Documents"], max_depth=0)
        self.assertTrue(r["truncated"])

    def test_read_only(self):
        before = listing(self.home)
        self.run_survey()
        self.run_survey(max_seconds=0)
        self.assertEqual(before, listing(self.home))

    def test_render_and_cli(self):
        r = self.run_survey()
        text = survey.render(r)
        for name in ("업무자료", "볼트", "proj", "AI 도구 기록", "클라우드 폴더"):
            self.assertIn(name, text)
        self.assertLessEqual(len(text.splitlines()), 120)
        env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                   CLAUDE_CONFIG_DIR=str(self.claude))
        p = subprocess.run([sys.executable, str(SCRIPT), "--root", str(self.home / "Documents"), "--json"],
                           env=env, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("doc_folders", json.loads(p.stdout))


if __name__ == "__main__":
    unittest.main()
