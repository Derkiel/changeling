#!/usr/bin/env python3
"""references/sources 의 출처 카드에서 references/INDEX.md 를 만들고 카드 형식을 검사한다.

실행: python3 tools/refs_index.py
형식이 틀린 카드가 있으면 목록을 내고 1로 끝난다.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "references"
STATUS = {"verified": "검증함", "summarized": "게시물만 읽음", "rejected": "기각"}
SECTIONS = ["## 요약", "## 게시물의 주장", "## 검증", "## 키트에 반영한 것", "## 확인한 범위"]


def read_card(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"\A---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None, ["파일 머리(frontmatter)가 없다"]
    meta = {}
    for line in m.group(1).splitlines():
        k, sep, v = line.strip().partition(":")
        if sep and v.strip():
            meta[k.strip()] = v.strip()
    errs = []
    if meta.get("name") != path.stem:
        errs.append(f"name({meta.get('name')})이 파일 이름과 다르다")
    for key in ("description", "status", "origin", "author", "published", "fetched", "trust"):
        if key not in meta:
            errs.append(f"{key}가 없다")
    if meta.get("status") not in STATUS:
        errs.append(f"status 값이 틀렸다: {meta.get('status')}")
    pos = [text.find(s) for s in SECTIONS]
    if -1 in pos or pos != sorted(pos):
        errs.append("본문 제목 다섯 개가 없거나 순서가 다르다")
    title = re.search(r"^# (.+)$", text[m.end():], re.M)
    meta["title"] = title.group(1).strip() if title else path.stem
    return meta, errs


def main():
    cards, bad = [], []
    for path in sorted((ROOT / "sources").rglob("*.md")):
        if path.name in ("CARD_FORMAT.md", "README.md"):
            continue
        meta, errs = read_card(path)
        if errs:
            bad.append((path.relative_to(ROOT), errs))
        if meta:
            cards.append((path.relative_to(ROOT).as_posix(), meta))
    lines = ["# 참고자료 색인", "",
             "자동 생성 파일이다(`python3 tools/refs_index.py`). 직접 고치지 않는다.", "",
             f"출처 카드 {len(cards)}개: " + ", ".join(
                 f"{label} {sum(1 for _, m in cards if m.get('status') == key)}개" for key, label in STATUS.items()),
             "", "## 출처 카드", "", "| 카드 | 글쓴이 | 게시일 | 상태 | 무슨 자료인가 |", "|---|---|---|---|---|"]
    for rel, m in cards:
        desc = m.get("description", "").replace("|", "/")
        lines.append(f"| [{m.get('name', '')}]({rel}) | {m.get('author', '')} | {m.get('published', '')} | "
                     f"{STATUS.get(m.get('status'), '?')} | {desc} |")
    notes = sorted((ROOT / "research").rglob("*.md"))
    lines += ["", "## 조사 노트", "", "주제별로 1차 출처를 찾아 대조하거나 직접 잰 기록이다. 영어로 쓴 노트와 한국어로 쓴 노트가 섞여 있고, 인용문은 원문 그대로다.", ""]
    for n in notes:
        first = next((ln[2:].strip() for ln in n.read_text(encoding="utf-8").splitlines() if ln.startswith("# ")), n.stem)
        lines.append(f"- [{n.relative_to(ROOT).as_posix()}]({n.relative_to(ROOT).as_posix()}): {first}")
    (ROOT / "INDEX.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    for rel, errs in bad:
        print(f"형식 오류  {rel}: " + "; ".join(errs))
    print(f"카드 {len(cards)}개, 조사 노트 {len(notes)}개, 형식 오류 {len(bad)}건 → references/INDEX.md")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
