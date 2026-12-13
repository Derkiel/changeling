#!/usr/bin/env python3
"""extract: 사무 문서(docx, pptx, xlsx, hwpx, html, eml, 텍스트)에서 글자만 뽑는 도구. 표준 라이브러리만 쓴다.

파일은 믿을 수 없는 입력이다. 디스크에 아무것도 쓰지 않고, 압축 안의 파일은 메모리에서만 읽는다.
"""
import argparse
import email
import os
import posixpath
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from email import policy
from html.parser import HTMLParser

MAX_MEMBER = 50 * 1024 * 1024
MAX_TOTAL = 100 * 1024 * 1024
MAX_MEMBERS = 5000
ROW_CAP = 2000

TEXT_SUFFIXES = {".txt", ".md", ".csv", ".tsv", ".json", ".yaml", ".yml", ".log"}
SUPPORTED = {".docx", ".pptx", ".xlsx", ".hwpx", ".html", ".htm", ".eml"} | TEXT_SUFFIXES
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp"}


class Unsupported(Exception):
    pass


class ExtractError(Exception):
    pass


# ---------- 공통 ----------

def ln(el):
    return el.tag.rsplit("}", 1)[-1]


def attr(el, name):
    for k, v in el.attrib.items():
        if k.rsplit("}", 1)[-1] == name:
            return v
    return ""


# 글자가 아닌 곳(문단 속성의 탭 정의, 삭제된 글, 병음 표기)은 건너뛴다.
SKIP = {"pPr", "del", "moveFrom", "delText", "rPh", "instrText"}


def walk(el):
    """문서 순서대로 글자 조각을 낸다. docx, pptx, xlsx가 같이 쓴다."""
    for c in el:
        n = ln(c)
        if n in SKIP:
            continue
        if n == "t":
            yield "".join(c.itertext())
        elif n == "tab":
            yield "\t"
        elif n in ("br", "cr"):
            yield "\n"
        else:
            yield from walk(c)


def check_xml(data, name):
    flat = data.replace(b"\x00", b"").upper()
    if b"<!DOCTYPE" in flat or b"<!ENTITY" in flat:
        raise ExtractError(f"{name}에 DOCTYPE/ENTITY 선언이 있어 읽지 않습니다. 출처가 확실한 파일인지 확인하고, 믿을 수 있으면 원본 프로그램에서 다시 저장하세요.")


def parse_xml(data, name):
    check_xml(data, name)
    try:
        return ET.fromstring(data)
    except ET.ParseError as e:
        raise ExtractError(f"{name}의 XML이 깨져 있습니다({e}). 원본 프로그램에서 다시 저장하세요.")


class Pack:
    """zip 문서. 개수와 크기 한도를 지키며 메모리로만 읽는다."""

    def __init__(self, path):
        try:
            self.zf = zipfile.ZipFile(path)
        except zipfile.BadZipFile:
            raise ExtractError("압축 구조가 깨졌거나 암호가 걸린 파일입니다. 암호를 풀거나 원본 프로그램에서 다시 저장하세요.")
        self.names = set(self.zf.namelist())
        if len(self.zf.infolist()) > MAX_MEMBERS:
            raise ExtractError(f"압축 안의 파일이 {MAX_MEMBERS}개를 넘어 읽지 않습니다. 출처를 확인하세요.")
        self.total = 0

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.zf.close()

    def has(self, name):
        return name in self.names

    def read(self, name):
        if name not in self.names:
            raise ExtractError(f"{name} 부분이 없어 읽을 수 없습니다. 이 형식의 문서가 맞는지 확인하세요.")
        size = self.zf.getinfo(name).file_size
        self.total += size
        if size > MAX_MEMBER or self.total > MAX_TOTAL:
            raise ExtractError(f"{name}의 압축을 풀면 너무 커서(한도 {MAX_TOTAL // 2**20}MB) 읽지 않습니다. 출처를 확인하세요.")
        try:
            data = self.zf.open(name).read(MAX_MEMBER + 1)
        except (zipfile.BadZipFile, RuntimeError, NotImplementedError, EOFError) as e:
            raise ExtractError(f"{name}을 풀 수 없습니다({e}). 원본 프로그램에서 다시 저장하세요.")
        if len(data) > MAX_MEMBER:
            raise ExtractError(f"{name}의 실제 크기가 한도를 넘어 읽지 않습니다. 출처를 확인하세요.")
        return data

    def xml(self, name):
        return parse_xml(self.read(name), name)

    def rels(self, part):
        """(id, 종류, 대상 경로). 외부 연결은 따라가지 않는다."""
        rel = posixpath.join(posixpath.dirname(part), "_rels", posixpath.basename(part) + ".rels")
        if not self.has(rel):
            return []
        out = []
        for r in self.xml(rel):
            if attr(r, "TargetMode") == "External" or not attr(r, "Target"):
                continue
            t = attr(r, "Target")
            t = t.lstrip("/") if t.startswith("/") else posixpath.normpath(posixpath.join(posixpath.dirname(part), t))
            out.append((attr(r, "Id"), attr(r, "Type"), t))
        return out

    def numbered(self, pattern):
        found = [(int(m.group(1)), n) for n in self.names for m in [re.match(pattern, n)] if m]
        return [n for _, n in sorted(found)]


def note_line(author, date, text):
    who = f"{author} ({date})" if author and date else (author or date or "작성자 미상")
    return f"- {who}: {text}"


# ---------- docx ----------

HEADING_RE = re.compile(r"^(?:heading|제목)([1-3])$")


def docx_lines(root, styles):
    out = []

    def para(p):
        text = "".join(walk(p)).strip()
        if not text:
            return ""
        style = next((attr(s, "val") for pr in p if ln(pr) == "pPr" for s in pr if ln(s) == "pStyle"), "")
        for cand in (style, styles.get(style, "")):
            m = HEADING_RE.match(cand.lower().replace(" ", ""))
            if m:
                return "#" * int(m.group(1)) + " " + text
        return text

    def rec(el):
        for c in el:
            n = ln(c)
            if n == "p":
                line = para(c)
                if line:
                    out.append(line)
            elif n == "tbl":
                for tr in (r for r in c if ln(r) == "tr"):
                    cells = []
                    for tc in (x for x in tr if ln(x) == "tc"):
                        parts = ["".join(walk(p)).strip() for p in tc.iter() if ln(p) == "p"]
                        cells.append(" ".join(x for x in parts if x))
                    if any(cells):
                        out.append(" | ".join(cells))
            elif n not in SKIP:
                rec(c)

    rec(root)
    return out


def read_docx(pack):
    styles = {}
    if pack.has("word/styles.xml"):
        for s in pack.xml("word/styles.xml"):
            if ln(s) == "style":
                name = next((attr(x, "val") for x in s if ln(x) == "name"), "")
                styles[attr(s, "styleId")] = name
    blocks = docx_lines(pack.xml("word/document.xml"), styles)
    extras = [("## 머리글/바닥글", r"^word/(?:header|footer)\d*\.xml$"),
              ("## 각주", r"^word/(?:footnotes|endnotes)\.xml$")]
    for title, pat in extras:
        lines = []
        for n in sorted(n for n in pack.names if re.match(pat, n)):
            lines += docx_lines(pack.xml(n), styles)
        if lines:
            blocks += [title] + lines
    if pack.has("word/comments.xml"):
        notes = []
        for c in pack.xml("word/comments.xml"):
            if ln(c) == "comment":
                text = " ".join(x for x in ("".join(walk(p)).strip() for p in c.iter() if ln(p) == "p") if x)
                notes.append(note_line(attr(c, "author"), attr(c, "date"), text))
        if notes:
            blocks += ["## 메모(검토 의견)"] + notes
    return blocks


# ---------- pptx ----------

def read_pptx(pack):
    authors = {}
    for part in ("ppt/commentAuthors.xml", "ppt/authors.xml"):
        if pack.has(part):
            for a in pack.xml(part).iter():
                if attr(a, "id") and attr(a, "name"):
                    authors[attr(a, "id")] = attr(a, "name")
    out = []
    for i, name in enumerate(pack.numbered(r"^ppt/slides/slide(\d+)\.xml$"), 1):
        root = pack.xml(name)
        out.append(f"## 슬라이드 {i}")
        out += [t for t in ("".join(walk(p)).strip() for p in root.iter() if ln(p) == "p") if t]
        notes, comments = [], []
        for _, kind, target in pack.rels(name):
            if not pack.has(target):
                continue
            if "notesSlide" in kind:
                for sp in pack.xml(target).iter():
                    if ln(sp) == "sp" and any(ln(e) == "ph" and attr(e, "type") == "body" for e in sp.iter()):
                        notes += [t for t in ("".join(walk(p)).strip() for p in sp.iter() if ln(p) == "p") if t]
            elif kind.endswith("/comments") or "/comments/" in "/" + target:
                for cm in pack.xml(target).iter():
                    if ln(cm) == "cm":
                        text = " ".join(e.text.strip() for e in cm.iter()
                                        if ln(e) in ("t", "text") and e.text and e.text.strip())
                        comments.append(note_line(authors.get(attr(cm, "authorId"), ""), attr(cm, "dt") or attr(cm, "created"), text))
        if notes:
            out += ["메모:"] + notes
        if comments:
            out += ["검토 의견:"] + comments
    return out


# ---------- xlsx ----------

def col_index(ref):
    n = 0
    for ch in ref:
        if not ch.isalpha():
            break
        n = n * 26 + ord(ch.upper()) - 64
    return n - 1


def cell_value(c, shared):
    t = attr(c, "t")
    if t == "inlineStr":
        v = "".join(walk(next((x for x in c if ln(x) == "is"), c)))
    else:
        raw = next((x.text for x in c if ln(x) == "v"), None) or ""
        if t == "s":
            try:
                v = shared[int(raw)]
            except (ValueError, IndexError):
                v = ""
        elif t == "b":
            v = "TRUE" if raw == "1" else "FALSE"
        else:
            v = raw
    return v.replace("\t", " ").replace("\n", " ")


def sheet_rows(root, shared):
    rows, skipped = [], 0
    for row in (r for r in root.iter() if ln(r) == "row"):
        vals = []
        for c in (x for x in row if ln(x) == "c"):
            i = col_index(attr(c, "r")) if attr(c, "r") else len(vals)
            i = i if 0 <= i < 16384 else len(vals)
            vals += [""] * (i + 1 - len(vals))
            vals[i] = cell_value(c, shared)
        if not any(vals):
            continue
        if len(rows) >= ROW_CAP:
            skipped += 1
        else:
            rows.append("\t".join(vals).rstrip("\t"))
    if skipped:
        rows.append(f"…(이후 {skipped}행 생략: 시트당 {ROW_CAP}행까지만 읽습니다)")
    return rows


def read_xlsx(pack):
    shared = []
    if pack.has("xl/sharedStrings.xml"):
        shared = ["".join(walk(si)) for si in pack.xml("xl/sharedStrings.xml") if ln(si) == "si"]
    targets = {i: t for i, _, t in pack.rels("xl/workbook.xml")}
    out = []
    for sh in (s for s in pack.xml("xl/workbook.xml").iter() if ln(s) == "sheet"):
        part = targets.get(attr(sh, "id"))
        if not part or not pack.has(part):
            continue
        out.append("## 시트: " + attr(sh, "name"))
        out += sheet_rows(pack.xml(part), shared)
        notes = []
        for _, kind, target in pack.rels(part):
            if kind.endswith("/comments") and pack.has(target):
                root = pack.xml(target)
                names = ["".join(a.itertext()).strip() for a in root.iter() if ln(a) == "author"]
                for c in (x for x in root.iter() if ln(x) == "comment"):
                    k = attr(c, "authorId")
                    who = names[int(k)] if k.isdigit() and int(k) < len(names) else ""
                    notes.append(f"- {attr(c, 'ref')} ({who or '작성자 미상'}): " + " ".join("".join(walk(c)).split()))
        if notes:
            out += ["## 메모"] + notes
    return out


# ---------- hwpx ----------

def read_hwpx(pack):
    out = []

    def para(p):
        i = len(out)
        out.append("")
        buf = []
        collect(p, buf)
        out[i] = "".join(buf).strip()

    def collect(el, buf):
        for c in el:
            n = ln(c)
            if n == "t":
                buf.append("".join(c.itertext()))
            elif n == "p":
                para(c)  # 표 칸 안의 문단은 따로 한 줄이 된다
            else:
                collect(c, buf)

    for name in pack.numbered(r"^Contents/section(\d+)\.xml$"):
        collect(pack.xml(name), [])
    return [t for t in out if t]


# ---------- html, eml, 텍스트 ----------

BLOCK_TAGS = {"p", "div", "br", "li", "ul", "ol", "tr", "table", "section", "article", "header",
              "footer", "nav", "main", "aside", "blockquote", "pre", "hr", "h1", "h2", "h3", "h4",
              "h5", "h6", "dt", "dd", "form", "fieldset"}
HIDDEN_TAGS = {"script", "style", "noscript", "template", "head"}


class TextHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.hidden = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in HIDDEN_TAGS:
            self.hidden += 1
        if tag in BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in HIDDEN_TAGS:
            self.hidden = max(0, self.hidden - 1)
        if tag in BLOCK_TAGS:
            self.parts.append("\n")
        elif tag in ("td", "th"):
            self.parts.append(" ")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def html_text(s):
    p = TextHTML()
    p.feed(s)
    p.close()
    lines = (" ".join(x.split()) for x in "".join(p.parts).split("\n"))
    return [x for x in lines if x]


def decode_text(data, name):
    # utf-16은 BOM이 있을 때만 믿는다. BOM이 없으면 cp949가 아무 바이트나 받아 버린다.
    encodings = ["utf-16"] if data[:2] in (b"\xff\xfe", b"\xfe\xff") else ["utf-8-sig", "cp949"]
    for enc in encodings:
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            pass
    raise ExtractError(f"{name}의 글자 인코딩(utf-8, cp949, utf-16)을 알 수 없습니다. 텍스트 편집기에서 UTF-8로 다시 저장하세요.")


def read_eml(path):
    with open(path, "rb") as f:
        msg = email.message_from_binary_file(f, policy=policy.default)
    out = [f"{h}: {msg[h]}" for h in ("From", "To", "Cc", "Date", "Subject") if msg[h]]

    def body(kind):
        part = msg.get_body(preferencelist=(kind,))
        if part is None:
            return None
        try:
            return part.get_content()
        except (LookupError, ValueError):  # 알 수 없는 문자셋
            return (part.get_payload(decode=True) or b"").decode("utf-8", "replace")

    text = body("plain")
    lines = text.splitlines() if text is not None else html_text(body("html") or "")
    out += [""] + lines
    names = [a.get_filename() or "(이름 없음)" for a in msg.iter_attachments()]
    if names:
        out += ["", "첨부파일: " + ", ".join(names)]
    return out


# ---------- 진입점 ----------

READERS = {".docx": read_docx, ".pptx": read_pptx, ".xlsx": read_xlsx, ".hwpx": read_hwpx}


def unsupported_message(suffix):
    if suffix == ".pdf" or suffix in IMAGE_SUFFIXES:
        return f"{suffix} 파일은 이 도구가 읽지 않습니다. Claude의 Read 도구로 직접 읽을 수 있습니다."
    if suffix == ".hwp":
        return "구형 한글(.hwp) 파일은 읽을 수 없습니다. 한글에서 hwpx나 PDF로 다시 저장하면 읽을 수 있습니다."
    if suffix in (".doc", ".ppt", ".xls"):
        return f"구형 파일({suffix})은 읽을 수 없습니다. docx/pptx/xlsx로 다시 저장하면 읽을 수 있습니다."
    return (f"지원하지 않는 형식입니다({suffix or '확장자 없음'}). "
            f"{', '.join(sorted(SUPPORTED))} 중 하나로 저장해 다시 시도하세요.")


def extract_text(path, max_chars=None):
    path = os.fspath(path)
    suffix = os.path.splitext(path)[1].lower()
    if suffix not in SUPPORTED:
        raise Unsupported(unsupported_message(suffix))
    try:
        if suffix in READERS:
            with Pack(path) as pack:
                lines = READERS[suffix](pack)
        elif suffix == ".eml":
            lines = read_eml(path)
        else:
            if os.path.getsize(path) > MAX_MEMBER:
                raise ExtractError(f"파일이 {MAX_MEMBER // 2**20}MB를 넘어 읽지 않습니다. 필요한 부분만 잘라 다시 시도하세요.")
            with open(path, "rb") as f:
                s = decode_text(f.read(), os.path.basename(path))
            lines = html_text(s) if suffix in (".html", ".htm") else s.split("\n")
    except OSError as e:
        raise ExtractError(f"파일을 열 수 없습니다({e.strerror or e}). 경로와 권한을 확인하세요.")
    text = unicodedata.normalize("NFC", "\n".join(lines).replace("\r\n", "\n").replace("\r", "\n"))
    if max_chars is not None and 0 <= max_chars < len(text):
        text = text[:max_chars] + f"\n…(잘림: 전체 {len(text)}자 중 {max_chars}자)"
    return text


def main(argv=None):
    ap = argparse.ArgumentParser(description="사무 문서에서 글자를 뽑아 출력한다.")
    ap.add_argument("file")
    ap.add_argument("--max-chars", type=int, default=None)
    a = ap.parse_args(argv)
    try:
        text = extract_text(a.file, a.max_chars)
    except Unsupported as e:
        print(f"extract: {e}", file=sys.stderr)
        return 2
    except ExtractError as e:
        print(f"extract: {e}", file=sys.stderr)
        return 1
    sys.stdout.buffer.write(text.encode("utf-8") + b"\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
