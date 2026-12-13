"""코드 지도(codemap.py) 테스트. 실행: python3 -m unittest discover -s tests

엔진(graphify) 자리에는 가짜 실행 파일을 둔다: 받은 인자와 환경을 적고 지도 파일을 만든다. 망을 쓰지 않는다.
실제 엔진으로 도는지는 tests/codemap_check.sh 가 본다.
"""
import datetime as dt
import json
import os
import shutil
import stat
import subprocess
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_changeling import CHANGELING, FAKE_KEY, Base  # noqa: E402

SETUP = CHANGELING.parent / "codemap_setup.py"
LOCK = CHANGELING.parent.parent / "codemap" / "requirements.txt"
# 가짜 uv: 가상환경 자리를 만들고, 잠금 파일을 설치하라고 하면 엔진 자리에 가짜 엔진을 놓는다. FAKE_UV_FAIL 이면 망이 끊긴 것처럼 실패한다
FAKE_UV = """#!/bin/sh
echo "$@" >> "$FAKE_UV_LOG"
[ -n "${FAKE_UV_FAIL:-}" ] && { echo "error: network unreachable" >&2; exit 1; }
if [ "$1" = venv ]; then
  for a; do last=$a; done
  mkdir -p "$last/bin" && : > "$last/bin/python" && chmod +x "$last/bin/python"
fi
if [ "$1" = pip ]; then
  bin=$(dirname "$4")
  case "$*" in
    *rg.txt*) [ -z "${FAKE_RG_FAIL:-}" ] || exit 1; : > "$bin/rg" ;;
    *) cp "$FAKE_ENGINE" "$bin/graphify" && chmod +x "$bin/graphify" ;;
  esac
fi
exit 0
"""

FAKE = '''#!/usr/bin/env python3
import json, os, sys
out = os.environ.get("GRAPHIFY_OUT", "")
args = sys.argv[1:]
if args[:1] == ["update"]:
    box = os.path.dirname(out)
    json.dump({"args": args, "env": sorted(os.environ), "cwd": os.getcwd()}, open(os.path.join(box, "seen.json"), "w"))
    if os.path.exists(os.path.join(args[1], "BREAK")):
        sys.stderr.write("boom: cannot parse\\n")
        sys.exit(3)
    os.makedirs(out, exist_ok=True)
    n = int(open(os.path.join(box, "count")).read()) + 1 if os.path.exists(os.path.join(box, "count")) else 1
    open(os.path.join(box, "count"), "w").write(str(n))
    json.dump({"nodes": [], "build": n}, open(os.path.join(out, "graph.json"), "w"))
elif args[:1] == ["--version"]:
    print("graphify 0.0.0-fake")
else:
    print("FAKE " + " ".join(args))
    print("  try `graphify def X`")
'''


class CodemapBase(Base):
    def setUp(self):
        super().setUp()
        self.engine = self.tmp / "bin" / "graphify"
        self.engine.parent.mkdir()
        self.engine.write_text(FAKE, encoding="utf-8")
        self.engine.chmod(self.engine.stat().st_mode | stat.S_IXUSR)
        self.env["CHANGELING_CODEMAP_ENGINE"] = str(self.engine)
        self.repo = self.make_repo("app", 25)
        self.box = self.graph_box(self.repo)

    def make_repo(self, name, files):
        repo = self.tmp / name
        (repo / "src").mkdir(parents=True)
        for i in range(files):
            (repo / "src" / f"m{i}.py").write_text(f"def f{i}():\n    return {i}\n", encoding="utf-8")
        (repo / "README.md").write_text("# app\n", encoding="utf-8")
        self.git(repo, "init", "-q")
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-q", "-m", "init")
        return repo

    def git(self, repo, *args):
        r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, env=self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def graph_box(self, repo):
        import hashlib
        return self.tmp / "home" / "codemap" / "graphs" / f"{repo.name}-{hashlib.sha1(str(repo).encode()).hexdigest()[:10]}"

    def code(self, *args, cwd=None, ok=True, env=None):
        r = subprocess.run([sys.executable, str(CHANGELING), "code", *args], capture_output=True, text=True,
                           env=env or self.env, cwd=cwd or self.repo)
        if ok:
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def wait_build(self, n, box=None, seconds=10):
        """뒤에서 도는 갱신이 n 번째 지도를 다 쓸 때까지 기다린다(build.json 은 지도 다음에 쓰인다)."""
        box = box or self.box
        end = time.time() + seconds
        while time.time() < end:
            try:
                if (int((box / "count").read_text()) >= n and json.loads((box / "build.json").read_text()).get("ok")
                        and (box / "build.json").stat().st_mtime >= (box / "count").stat().st_mtime):
                    return
            except (OSError, ValueError):
                pass
            time.sleep(0.05)
        self.fail(f"지도가 {n}번째까지 만들어지지 않았다: {sorted(p.name for p in box.glob('*')) if box.exists() else '폴더 없음'}")

    def start(self, sid="s1", cwd=None, source="startup"):
        return self.context("session-start", {"source": source, "session_id": sid, "cwd": str(cwd or self.repo)})



class CodemapTest(CodemapBase):
    def test_session_start_builds_outside_repo_then_guides(self):
        first = self.start()
        self.assertNotIn("코드 지도", first)  # 아직 없는 지도를 있다고 말하지 않는다
        self.wait_build(1)
        self.assertTrue((self.box / "graphify-out" / "graph.json").exists())
        self.assertEqual(self.git(self.repo, "status", "--porcelain"), "")  # 저장소에는 아무것도 쓰지 않는다
        seen = json.loads((self.box / "seen.json").read_text())
        self.assertEqual(seen["args"], ["update", str(self.repo), "--no-cluster"])
        self.assertEqual(Path(seen["cwd"]).resolve(), self.box.resolve())
        second = self.start("s2")
        self.assertIn("코드 지도: 이 저장소(app)", second)
        self.assertIn("`changeling code chain A B`", second)

    def test_engine_gets_no_keys_or_cloud_credentials(self):
        env = dict(self.env, ANTHROPIC_API_KEY=FAKE_KEY, OPENAI_API_KEY=FAKE_KEY, AWS_SECRET_ACCESS_KEY="x", GEMINI_API_KEY="x",
                   GRAPHIFY_BACKEND="openai", CLAUDE_CODE_USE_BEDROCK="1")
        self.code("refresh", env=env)
        seen = set(json.loads((self.box / "seen.json").read_text())["env"])
        self.assertFalse({k for k in seen if "KEY" in k or "TOKEN" in k or k.startswith(("AWS", "ANTHROPIC", "OPENAI", "CLAUDE"))}, seen)
        self.assertNotIn("GRAPHIFY_BACKEND", seen)
        self.assertLessEqual({"GRAPHIFY_OUT", "GRAPHIFY_NO_AUTO_REFRESH", "PATH"}, seen)

    def test_late_map_is_told_once_at_the_next_prompt(self):
        self.start("s1")  # 이 세션은 지도 없이 시작했다
        self.wait_build(1)
        ask = {"session_id": "s1", "cwd": str(self.repo), "prompt": "결제 흐름이 어디서 시작하는지 알려 줘"}
        self.assertIn("코드 지도: 이 저장소(app)", self.context("prompt-submit", ask))
        self.assertNotIn("코드 지도", self.context("prompt-submit", ask))  # 한 세션에 한 번
        self.assertIn("코드 지도", self.start("s1", source="compact"))  # 압축 뒤에는 다시 싣는다

    def test_sessions_starting_together_keep_each_others_record(self):
        self.start("s0")
        self.wait_build(1)
        ps = [subprocess.Popen([sys.executable, str(CHANGELING), "hook", "session-start"], stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, text=True, env=self.env) for _ in range(8)]
        for i, p in enumerate(ps):
            p.stdin.write(json.dumps({"source": "startup", "session_id": f"p{i}", "cwd": str(self.repo)}))
            p.stdin.close()
        for p in ps:
            self.assertIn("코드 지도", p.stdout.read())
            p.stdout.close()
            self.assertEqual(p.wait(), 0)
        seen = json.loads((self.brain / ".changeling" / "codemap.json").read_text(encoding="utf-8"))
        # 하나라도 빠지면 그 세션은 첫 요청에서 안내문을 한 번 더 받는다
        self.assertLessEqual({f"p{i}" for i in range(8)}, set(seen))

    def test_worktree_inherits_the_cache_and_maps_of_gone_repos_are_removed(self):
        self.code("refresh")
        ast = self.box / "graphify-out" / "cache" / "ast" / "v1"
        ast.mkdir(parents=True)
        (ast / "k.json").write_text("{}", encoding="utf-8")
        (self.box / "graphify-out" / "cache" / "stat-index.json").write_text("{}", encoding="utf-8")
        wt, other = self.tmp / "wt", self.make_repo("other", 25)
        self.git(self.repo, "worktree", "add", "-q", str(wt))
        self.code("refresh", cwd=wt)
        self.code("refresh", cwd=other)
        got = self.graph_box(wt) / "graphify-out"
        self.assertTrue((got / "cache" / "ast" / "v1" / "k.json").exists())  # 같은 저장소의 작업트리는 뽑아 둔 것을 물려받는다
        self.assertFalse((got / "cache" / "stat-index.json").exists())  # 파일 내용이 열쇠인 것만 베낀다
        self.assertTrue((got / "graph.json").exists())
        self.assertFalse((self.graph_box(other) / "graphify-out" / "cache").exists())  # 다른 저장소의 것은 받지 않는다
        shutil.rmtree(wt)
        self.changeling("maintain")
        self.assertFalse(self.graph_box(wt).exists())  # 작업트리를 지우면 그 지도도 지워진다
        self.assertTrue((self.box / "graphify-out" / "graph.json").exists())
        self.assertTrue((self.graph_box(other) / "graphify-out" / "graph.json").exists())
        self.assertIn("저장소가 없어진 코드 지도 1개를 지웠다: wt", self.read("log.md"))

    def test_small_repo_other_folders_and_brain_get_no_map(self):
        small = self.make_repo("tiny", 3)
        self.start("s1", cwd=small)
        self.code("refresh", cwd=small)
        box = self.graph_box(small)
        self.assertTrue(json.loads((box / "build.json").read_text())["small"])
        self.assertFalse((box / "graphify-out").exists())
        self.assertNotIn("코드 지도", self.start("s2", cwd=small))
        plain = self.tmp / "notes"
        plain.mkdir()
        self.assertNotIn("코드 지도", self.start("s3", cwd=plain))
        self.assertNotIn("코드 지도", self.start("s4", cwd=self.brain))  # 두뇌 폴더는 git 저장소지만 코드가 아니다
        r = self.code("def", "x", cwd=plain, ok=False)
        self.assertEqual(r.returncode, 2)
        self.assertIn("grep", r.stderr)

    def test_lookup_passes_only_read_only_commands(self):
        self.code("refresh")
        r = self.code("callers", "f1", "--depth", "2")
        self.assertIn(f"FAKE callers f1 --depth 2 --graph {self.box / 'graphify-out' / 'graph.json'}", r.stdout)
        self.assertIn("try `changeling code def X`", r.stdout)  # 엔진이 권하는 명령도 이 길로 부르게 바꾼다
        for bad in (["install"], ["claude", "install"], ["extract", "."], ["update", "."], ["add", "https://example.invalid"],
                    ["query", "x", "--graph", "/etc/passwd"], ["affected", "f1", "--out", "x.json"]):
            r = self.code(*bad, ok=False)
            self.assertEqual(r.returncode, 2, bad)
            self.assertNotIn("FAKE", r.stdout, bad)

    def test_callers_without_rg_runs_through_the_engine_python(self):
        """rg 가 없으면 callers 만 엔진의 파이썬으로 돌려 글자 검색을 git grep 으로 바꾼다. 다른 조회와 rg 가 있을 때는 엔진 그대로다."""
        self.code("refresh")
        graph = self.box / "graphify-out" / "graph.json"
        py = self.engine.parent / "python"
        py.write_text('#!/bin/sh\necho "PY $1 $2"; printf "%s" "$3" | grep -c "terse._run_rg = git_grep"; shift 3; echo "ARGS $*"\n', encoding="utf-8")
        py.chmod(0o755)
        off = dict(self.env, CHANGELING_CODEMAP_RG="off")
        out = self.code("callers", "f1", "--depth", "2", env=off).stdout
        self.assertIn("PY -P -c\n1\n", out)
        self.assertIn(f"ARGS callers f1 --depth 2 --graph {graph}", out)
        self.assertIn("FAKE callees f1", self.code("callees", "f1", env=off).stdout)
        rg = self.engine.parent / "rg"
        rg.write_text("#!/bin/sh\n", encoding="utf-8")
        rg.chmod(0o755)
        self.assertIn("FAKE callers f1", self.code("callers", "f1").stdout)

    def test_lookup_without_map_starts_build_and_says_so(self):
        r = self.code("def", "f1", ok=False)
        self.assertEqual(r.returncode, 2)
        self.assertIn("뒤에서 만들고 있다", r.stderr)
        self.wait_build(1)
        self.assertIn("FAKE def f1", self.code("def", "f1").stdout)

    def test_changed_and_reverted_files_are_told_and_rebuilt(self):
        self.code("refresh")
        self.assertNotIn("바뀐 파일", self.code("def", "f1").stdout)
        time.sleep(0.02)
        f = self.repo / "src" / "m1.py"
        f.write_text("def f1():\n    return 100\n", encoding="utf-8")
        (self.repo / "README.md").write_text("# app 2\n", encoding="utf-8")  # 코드가 아닌 파일은 세지 않는다
        out = self.code("def", "f1").stdout
        self.assertIn("지도를 만든 뒤 바뀐 파일이 있다(src/m1.py)", out)
        self.wait_build(2)
        self.assertNotIn("바뀐 파일", self.code("def", "f1").stdout)
        self.git(self.repo, "checkout", "--", "src/m1.py")  # 되돌리면 고친 파일 목록에서 사라진다. 그래도 지도와는 달라졌다
        self.assertIn("src/m1.py", self.code("def", "f1").stdout)
        self.wait_build(3)
        (self.repo / "src" / "new.py").write_text("def g():\n    return 1\n", encoding="utf-8")
        self.git(self.repo, "add", "-A")
        self.git(self.repo, "commit", "-q", "-m", "new")
        self.assertIn("src/new.py", self.code("def", "g").stdout)  # 커밋으로 바뀐 것

    def test_failed_build_is_recorded_and_not_retried_the_same_day(self):
        (self.repo / "BREAK").write_text("x")
        r = self.code("refresh", ok=False)
        self.assertEqual(r.returncode, 1)
        rec = json.loads((self.box / "build.json").read_text())
        self.assertFalse(rec["ok"])
        self.assertIn("boom", rec["error"])
        self.assertNotIn("코드 지도", self.start("s9"))
        self.assertIn("만들지 못한 저장소 1개(app: boom", self.changeling("doctor", ok=False).stdout)
        (self.box / "seen.json").unlink()
        self.code("refresh")
        self.assertFalse((self.box / "seen.json").exists())  # 같은 날에는 다시 돌리지 않는다
        self.code("refresh", env=dict(self.env, CHANGELING_CODEMAP_RETRY="1"), ok=False)
        self.assertTrue((self.box / "seen.json").exists())

    def test_off_and_not_installed_do_nothing(self):
        for env in (dict(self.env, CHANGELING_CODEMAP="off"), {k: v for k, v in self.env.items() if k != "CHANGELING_CODEMAP_ENGINE"}):
            out = subprocess.run([sys.executable, str(CHANGELING), "hook", "session-start"], capture_output=True, text=True, env=env,
                                 input=json.dumps({"source": "startup", "session_id": "s1", "cwd": str(self.repo)})).stdout
            self.assertNotIn("코드 지도", json.loads(out)["hookSpecificOutput"]["additionalContext"])
            self.assertEqual(self.code("def", "f1", ok=False, env=env).returncode, 2)
        time.sleep(0.3)
        self.assertFalse(self.box.exists())
        self.config(codemap=False)
        self.assertIn("코드 지도: 꺼짐", self.changeling("status").stdout)
        self.config(codemap=True)
        bare = {k: v for k, v in self.env.items() if k != "CHANGELING_CODEMAP_ENGINE"}
        self.assertIn("코드 지도: 설치 안 됨", self.changeling("status", env=bare).stdout)

    def test_home_folder_repo_is_never_mapped(self):
        home = self.tmp / "me"
        (home / "proj").mkdir(parents=True)
        for i in range(25):
            (home / f"d{i}.py").write_text("x = 1\n")
        self.git(home, "init", "-q")
        self.git(home, "add", "-A")
        self.git(home, "commit", "-q", "-m", "dotfiles")
        env = dict(self.env, HOME=str(home))
        r = self.code("refresh", str(home / "proj"), env=env)
        self.assertEqual(r.stdout, "")
        self.assertFalse((self.tmp / "home" / "codemap" / "graphs").exists())


class CodemapSetupTest(CodemapBase):
    """엔진 설치. 가짜 uv 를 써서 망 없이 본다."""

    def setUp(self):
        super().setUp()
        (self.tmp / "bin" / "uv").write_text(FAKE_UV, encoding="utf-8")
        (self.tmp / "bin" / "uv").chmod(0o755)
        self.env.update(PATH=str(self.tmp / "bin") + os.pathsep + self.env["PATH"], FAKE_UV_LOG=str(self.tmp / "uv.log"),
                        FAKE_ENGINE=str(self.engine))
        self.env.pop("CHANGELING_CODEMAP_ENGINE")  # 이제 설치 기록과 가상환경이 있어야 설치된 것으로 본다
        self.home = self.tmp / "home" / "codemap"

    def setup(self, *args, **env):
        return subprocess.run([sys.executable, str(SETUP), *args], capture_output=True, text=True, env=dict(self.env, **env))

    def rec(self):
        return json.loads((self.home / "install.json").read_text(encoding="utf-8"))

    def test_install_pins_hashes_and_then_maps_a_repo(self):
        self.assertIn("코드 지도: 설치 안 됨", self.changeling("status").stdout)
        r = self.setup("install", FAKE_RG_FAIL="1")  # rg 를 받지 못해도 설치는 끝난다
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        uv = (self.tmp / "uv.log").read_text(encoding="utf-8")
        self.assertIn(f"--require-hashes -r {LOCK}", uv, "잠금 파일의 해시를 확인하며 설치한다")
        rec = self.rec()
        self.assertEqual((rec["ok"], rec["engine"], rec["tries"]), (True, "graphifyy==0.9.129", 0))
        self.assertEqual(rec["rg"], bool(shutil.which("rg", path=self.env["PATH"])))
        self.assertTrue(json.loads((self.tmp / "home" / "config.json").read_text(encoding="utf-8"))["codemap"])
        self.assertIn("코드 지도: graphifyy==0.9.129 · 지도 0개", self.changeling("status").stdout)
        self.code("refresh")
        self.assertIn("코드 지도: 이 저장소(app)", self.start("s1"))
        self.assertIn("지도 1개", self.changeling("doctor", ok=False).stdout)

    def test_failed_install_is_recorded_and_healed_a_day_later(self):
        r = self.setup("install", FAKE_UV_FAIL="1")
        self.assertEqual(r.returncode, 1)
        self.assertIn("grep 으로 그대로", r.stdout)
        rec = self.rec()
        self.assertEqual((rec["ok"], rec["tries"]), (False, 1))
        self.assertIn("network unreachable", rec["error"])
        self.assertIn("코드 지도: 설치 안 됨 (", self.changeling("doctor", ok=False).stdout)
        self.assertNotIn("코드 지도", self.start("s1"))
        calls = (self.tmp / "uv.log").read_text(encoding="utf-8")
        self.changeling("maintain")
        self.assertEqual((self.tmp / "uv.log").read_text(encoding="utf-8"), calls, "같은 날에는 다시 시도하지 않는다")
        yesterday = (dt.datetime.now().astimezone() - dt.timedelta(days=1)).isoformat(timespec="seconds")
        (self.home / "install.json").write_text(json.dumps(dict(rec, at=yesterday)), encoding="utf-8")
        self.changeling("maintain")
        self.assertEqual((self.rec()["ok"], self.rec()["tries"]), (True, 0))
        self.assertIn("코드 지도 엔진을 다시 설치했다", self.read("log.md"))

    def test_off_on_and_remove(self):
        self.assertEqual(self.setup("install").returncode, 0)
        self.code("refresh")
        self.assertIn("코드 지도: 꺼짐", self.setup("off").stdout)
        self.assertNotIn("코드 지도", self.start("s1"))
        self.assertIn("지도 1개", self.setup("on").stdout)
        self.assertIn("코드 지도", self.start("s2"))
        self.assertEqual(self.setup("remove").returncode, 0)
        self.assertFalse(self.home.exists())
        self.assertIn("코드 지도: 꺼짐", self.changeling("status").stdout)
        self.assertEqual(self.git(self.repo, "status", "--porcelain"), "")


if __name__ == "__main__":
    unittest.main()
