#!/usr/bin/env python3
"""survey: 노트북에 지식이 어디 있는지 훑어 목록으로 만든다. 표준 라이브러리만 쓴다.

이름, 개수, 크기, 날짜만 읽는다. 파일 내용은 읽지 않고 아무것도 쓰지 않는다.
"""
import argparse
import datetime as dt
import json
import os
import re
import stat
import sys
import time
import unicodedata
from pathlib import Path

DOC_EXT = {"md", "txt", "docx", "doc", "pptx", "ppt", "xlsx", "xls", "csv", "pdf", "hwp", "hwpx",
           "eml", "msg", "key", "pages", "numbers"}
SKIP_DIRS = {"Library", "Applications", "Music", "Movies", "Pictures", "Public", "node_modules", "venv",
             ".venv", "__pycache__", "dist", "build", "target", "Pods", "DerivedData", ".Trash", "AppData"}
INSTRUCTION_NAMES = {"CLAUDE.md", "AGENTS.md", "GEMINI.md", ".cursorrules"}
NOTION_RE = re.compile(r".+ [0-9a-f]{32}\.md$")
EXPORT_WORDS = ("chatgpt", "claude", "export")
MAX_DOC_FOLDERS = 200


def _n(s):
    # macOS는 한글 파일명을 분해형(NFD)으로 돌려준다
    return unicodedata.normalize("NFC", str(s))


def _d(ts):
    try:
        return dt.date.fromtimestamp(ts).isoformat() if ts else ""
    except (OverflowError, OSError, ValueError):
        return ""


def _isdir(p):
    return os.path.isdir(p) and not os.path.islink(p)


def _mtime(p):
    try:
        return os.lstat(p).st_mtime
    except OSError:
        return 0.0


def _finding(kind, path, count, size, newest, note=""):
    return {"kind": kind, "path": _n(path), "count": count, "bytes": size, "newest": _d(newest), "note": note}


def _tree_stats(top, exts, deadline, recurse=True):
    """top 아래에서 확장자가 exts인 일반 파일의 (개수, 바이트, 최신 mtime)."""
    n = size = 0
    newest = 0.0
    for dp, dn, fn in os.walk(top):
        if time.monotonic() >= deadline:
            break
        if not recurse:
            dn[:] = []
        for f in fn:
            if not f.lower().endswith(exts):
                continue
            try:
                st = os.lstat(os.path.join(dp, f))
            except OSError:
                continue
            if stat.S_ISREG(st.st_mode):
                n += 1
                size += st.st_size
                newest = max(newest, st.st_mtime)
    return n, size, newest


def _ai_tools(home, claude_dir, deadline):
    out = []
    proj = os.path.join(claude_dir, "projects")
    try:
        names = sorted(os.listdir(proj))
    except OSError:
        names = []
    for name in names:
        p = os.path.join(proj, name)
        if not _isdir(p):
            continue
        n, size, newest = _tree_stats(p, (".jsonl",), deadline, recurse=False)
        if n:
            out.append(_finding("claude-transcripts", p, n, size, newest))
        mem = os.path.join(p, "memory")
        if _isdir(mem):
            n, size, newest = _tree_stats(mem, (".md",), deadline)
            if n:
                out.append(_finding("claude-memory", mem, n, size, newest))
    md = os.path.join(claude_dir, "CLAUDE.md")
    if os.path.isfile(md):
        st = os.lstat(md)
        out.append(_finding("claude-instructions", md, 1, st.st_size, st.st_mtime))
    skills = os.path.join(claude_dir, "skills")
    n = size = 0
    newest = 0.0
    try:
        for name in sorted(os.listdir(skills)):
            f = os.path.join(skills, name, "SKILL.md")
            if os.path.isfile(f):
                st = os.lstat(f)
                n, size, newest = n + 1, size + st.st_size, max(newest, st.st_mtime)
    except OSError:
        pass
    if n:
        out.append(_finding("claude-skills", skills, n, size, newest))
    codex = os.path.join(home, ".codex")
    if _isdir(codex):
        n, size, newest = _tree_stats(codex, (".jsonl", ".md"), deadline)
        out.append(_finding("codex", codex, n, size, newest))
    return out


def _cloud(home):
    found = []
    ic = os.path.join(home, "Library", "Mobile Documents", "com~apple~CloudDocs")
    if _isdir(ic):
        found.append(("icloud", ic))
    cs = os.path.join(home, "Library", "CloudStorage")
    try:
        for name in sorted(os.listdir(cs)):
            if _isdir(os.path.join(cs, name)):
                found.append(("cloudstorage", os.path.join(cs, name)))
    except OSError:
        pass
    for kind, pat in (("onedrive", "OneDrive*"), ("dropbox", "Dropbox"), ("google-drive", "Google Drive*")):
        try:
            for p in sorted(Path(home).glob(pat)):
                if _isdir(p):
                    found.append((kind, str(p)))
        except OSError:
            pass
    return found


def _default_roots(home, cloud_paths):
    roots = [os.path.join(home, n) for n in ("Documents", "Desktop", "Downloads")]
    roots = [r for r in roots if _isdir(r)]
    try:
        names = sorted(os.listdir(home))
    except OSError:
        names = []
    for name in names:
        p = os.path.join(home, name)
        if name.startswith(".") or name in SKIP_DIRS or p in roots or p in cloud_paths or not _isdir(p):
            continue
        roots.append(p)
    return roots


def survey(roots=None, home=None, max_seconds=20.0, max_depth=6, claude_dir=None):
    t0 = time.monotonic()
    deadline = t0 + max_seconds
    home = str(home) if home else str(Path.home())
    claude_dir = str(claude_dir or os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(home, ".claude"))
    cloud = _cloud(home)
    roots = [str(r) for r in roots] if roots is not None else _default_roots(home, {p for _, p in cloud})

    ai = _ai_tools(home, claude_dir, deadline)
    seen_instr = {os.path.join(claude_dir, "CLAUDE.md")}
    vaults, docs, repos, scattered = [], [], [], {}
    files_seen = dirs_seen = skipped = 0
    cut_time = cut_depth = False
    seen = set()
    stack = [(r, 0, (), r) for r in reversed(roots)]  # 끝은 흩어진 문서를 묶을 윗 폴더(루트에서 두 단계까지)

    def stat_file(e):
        nonlocal skipped
        try:
            st = e.stat(follow_symlinks=False)
            return st.st_size, st.st_mtime
        except OSError:
            skipped += 1
            return None

    while stack:
        if time.monotonic() >= deadline:
            cut_time = True
            break
        path, depth, vlist, group = stack.pop()
        key = os.path.normcase(os.path.abspath(path))
        if key in seen:
            continue
        seen.add(key)
        try:
            with os.scandir(path) as it:
                entries = list(it)
        except OSError:
            skipped += 1
            continue
        dirs_seen += 1
        names = {e.name for e in entries}
        files, subdirs = [], []
        for e in entries:
            try:
                if e.is_symlink():
                    continue
                if e.is_dir(follow_symlinks=False):
                    subdirs.append(e)
                elif e.is_file(follow_symlinks=False):
                    files.append(e)
            except OSError:
                skipped += 1
        files_seen += len(files)

        def new_vault(kind):
            v = {"kind": kind, "path": path, "notes": 0, "bytes": 0, "newest": 0.0}
            vaults.append(v)
            return v

        mine = []
        if ".obsidian" in names:
            mine.append(new_vault("obsidian"))
        if "logseq" in names and "pages" in names:
            mine.append(new_vault("logseq"))
        if (sum(1 for e in files if NOTION_RE.match(e.name)) >= 5
                and not any(v["kind"] == "notion-export" for v in vlist)):
            mine.append(new_vault("notion-export"))
        vlist = vlist + tuple(mine)

        counts, size, newest, oldest, items = {}, 0, 0.0, 0.0, []
        for e in files:
            name = e.name
            low = name.lower()
            ext = low.rpartition(".")[2] if "." in low else ""
            if name in INSTRUCTION_NAMES:
                fp = os.path.join(path, name)
                if fp not in seen_instr and (s := stat_file(e)):
                    seen_instr.add(fp)
                    ai.append(_finding("claude-instructions", fp, 1, s[0], s[1]))
            if name == "conversations.json" and (s := stat_file(e)):
                ai.append(_finding("chat-export", path, 1, s[0], s[1], "conversations.json 이름으로만 판단했다"))
            if ext == "zip" and any(w in low for w in EXPORT_WORDS) and (s := stat_file(e)):
                ai.append(_finding("chat-export", os.path.join(path, name), 1, s[0], s[1],
                                   "압축 파일 이름으로만 판단했다. 열어 보지 않았다"))
            if ext not in DOC_EXT or not (s := stat_file(e)):
                continue
            counts[ext] = counts.get(ext, 0) + 1
            size += s[0]
            newest = max(newest, s[1])
            oldest = s[1] if not oldest else min(oldest, s[1])
            items.append((s[1], name))
            if ext == "md":
                for v in vlist:
                    v["notes"] += 1
                    v["bytes"] += s[0]
                    v["newest"] = max(v["newest"], s[1])
        total = sum(counts.values())
        if 0 < total < 3:  # 한두 개씩 흩어진 문서는 윗 폴더로 묶어 센다. 목록에서 빠지면 없는 것처럼 보인다
            g = scattered.setdefault(group, {"docs": 0, "folders": 0, "newest": 0.0})
            g["docs"] += total
            g["folders"] += 1
            g["newest"] = max(g["newest"], newest)
        if total >= 3:
            items.sort(reverse=True)
            docs.append({"path": _n(path), "counts": counts, "total": total, "bytes": size,
                         "newest": _d(newest), "oldest": _d(oldest), "samples": [_n(n) for _, n in items[:5]]})

        if ".git" in names:
            g = os.path.join(path, ".git")
            ts = max(_mtime(os.path.join(g, "HEAD")), _mtime(os.path.join(g, "index")), _mtime(g))
            repos.append({"path": _n(path), "newest": _d(ts),
                          "has_readme": any(n.lower().startswith("readme") for n in names),
                          "has_claude_md": "CLAUDE.md" in names, "has_agents_md": "AGENTS.md" in names})
        if ".github" in names and os.path.isfile(os.path.join(path, ".github", "copilot-instructions.md")):
            fp = os.path.join(path, ".github", "copilot-instructions.md")
            ts = _mtime(fp)
            ai.append(_finding("claude-instructions", fp, 1, os.lstat(fp).st_size, ts))

        for e in subdirs:
            if e.name.startswith(".") or e.name in SKIP_DIRS:
                continue
            if depth >= max_depth:
                cut_depth = True
            else:
                child = os.path.join(path, e.name)
                stack.append((child, depth + 1, vlist, child if depth + 1 <= 2 else group))

    docs.sort(key=lambda d: (-d["total"], d["path"]))
    repos.sort(key=lambda r: (r["newest"], r["path"]), reverse=True)
    vaults.sort(key=lambda v: (-v["notes"], v["path"]))
    reasons = []
    if cut_time:
        reasons.append(f"제한 시간 {max_seconds:g}초에 닿아 중간에 멈췄다.")
    if cut_depth:
        reasons.append(f"깊이 {max_depth}단계를 넘는 폴더는 훑지 않았다.")
    walked = [Path(r) for r in roots]
    cloud_out = []
    for kind, p in cloud:
        hit = any(r == Path(p) or r in Path(p).parents for r in walked)
        cloud_out.append({"kind": kind, "path": _n(p),
                          "note": "루트로 지정되어 훑었다" if hit else "훑지 않았다. --root로 지정하면 훑는다"})
    return {
        "roots": [_n(r) for r in roots],
        "truncated": bool(reasons), "truncated_reason": " ".join(reasons),
        "ai_tools": ai,
        "vaults": [{"kind": v["kind"], "path": _n(v["path"]), "notes": v["notes"], "bytes": v["bytes"],
                    "newest": _d(v["newest"])} for v in vaults],
        "doc_folders": docs[:MAX_DOC_FOLDERS],
        "scattered": {"docs": sum(g["docs"] for g in scattered.values()), "folders": sum(g["folders"] for g in scattered.values()),
                      "groups": [{"path": _n(k), "docs": g["docs"], "folders": g["folders"], "newest": _d(g["newest"])}
                                 for k, g in sorted(scattered.items(), key=lambda kv: (-kv[1]["docs"], kv[0]))[:30]]},
        "repos": repos,
        "cloud": cloud_out,
        "totals": {"files_seen": files_seen, "dirs_seen": dirs_seen,
                   "seconds": round(time.monotonic() - t0, 2), "skipped_unreadable": skipped},
    }


def _mb(b):
    return f"{b / 1048576:.1f}MB"


def render(result):
    t = result["totals"]
    L = [f"# 지식 위치 조사",
         f"폴더 {t['dirs_seen']}개, 파일 {t['files_seen']}개를 {t['seconds']}초 동안 훑었다. "
         f"AI 도구 기록 {len(result['ai_tools'])}건, 노트 모음 {len(result['vaults'])}곳, "
         f"문서가 많은 폴더 {len(result['doc_folders'])}곳, 흩어진 문서 {result['scattered']['docs']}개, 코드 저장소 {len(result['repos'])}곳, "
         f"클라우드 폴더 {len(result['cloud'])}곳을 찾았다. 내용은 읽지 않았다."]
    L.append("## AI 도구 기록")
    by_kind = {}
    for f in result["ai_tools"]:
        by_kind.setdefault(f["kind"], []).append(f)
    for kind, fs in by_kind.items():
        fs.sort(key=lambda f: (f["count"], f["bytes"]), reverse=True)
        for f in fs[:4]:
            L.append(f"- {kind}: {f['path']} — {f['count']}개 · {_mb(f['bytes'])} · 최근 {f['newest'] or '-'}")
        if len(fs) > 4:
            L.append(f"- {kind}: 외 {len(fs) - 4}건")
    L.append("## 노트 모음")
    for v in result["vaults"][:8]:
        L.append(f"- {v['kind']}: {v['path']} — 노트 {v['notes']}개 · {_mb(v['bytes'])} · 최근 {v['newest'] or '-'}")
    L.append("## 문서가 많은 폴더")
    for d in result["doc_folders"][:30]:
        ext = ", ".join(f"{k} {n}" for k, n in sorted(d["counts"].items(), key=lambda kv: -kv[1]))
        L.append(f"- {d['path']} — {ext} · {_mb(d['bytes'])} · 최근 {d['newest'] or '-'}")
    sc = result["scattered"]
    L.append("## 흩어진 문서")
    if sc["docs"]:
        L.append(f"문서가 한두 개뿐인 폴더 {sc['folders']}곳에 {sc['docs']}개가 더 있다(위 목록에는 없다). 윗 폴더로 묶으면:")
        for g in sc["groups"][:15]:
            L.append(f"- {g['path']} 아래 — 문서 {g['docs']}개 · 폴더 {g['folders']}곳 · 최근 {g['newest'] or '-'}")
        if len(sc["groups"]) > 15:
            L.append(f"- 외 {len(sc['groups']) - 15}곳")
    L.append("## 코드 저장소")
    for r in result["repos"][:30]:
        flags = "".join(f" {n}" for n, k in (("README", "has_readme"), ("CLAUDE.md", "has_claude_md"),
                                             ("AGENTS.md", "has_agents_md")) if r[k])
        L.append(f"- {r['path']} — 최근 {r['newest'] or '-'} ·{flags or ' 안내 파일 없음'}")
    L.append("## 클라우드 폴더")
    for c in result["cloud"][:6]:
        L.append(f"- {c['kind']}: {c['path']} — {c['note']}")
    if result["truncated"]:
        L.append(f"※ 일부만 훑었다. {result['truncated_reason']}")
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description="노트북의 지식 위치를 이름·개수·크기·날짜로만 조사한다.")
    ap.add_argument("--root", action="append", help="훑을 폴더. 여러 번 줄 수 있다")
    ap.add_argument("--json", action="store_true", help="요약 대신 JSON으로 출력한다")
    ap.add_argument("--max-seconds", type=float, default=20.0)
    ap.add_argument("--depth", type=int, default=6)
    a = ap.parse_args(argv)
    r = survey(roots=a.root, max_seconds=a.max_seconds, max_depth=a.depth)
    print(json.dumps(r, ensure_ascii=False, indent=2) if a.json else render(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
