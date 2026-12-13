import base64
import subprocess
import sys
import tempfile
import unicodedata
import unittest
import zipfile
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parent.parent / "plugin" / "scripts" / "extract.py"
sys.path.insert(0, str(SCRIPT.parent))
import extract  # noqa: E402

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
A = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
P = 'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
S = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
R = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
PKG = 'xmlns="http://schemas.openxmlformats.org/package/2006/relationships"'
HEAD = '<?xml version="1.0" encoding="UTF-8"?>'


def b64(s):
    return base64.b64encode(s.encode("utf-8")).decode("ascii")


def rels(*items):
    body = "".join(f'<Relationship Id="{i}" Type="x/{t}" Target="{g}"/>' for i, t, g in items)
    return f'{HEAD}<Relationships {PKG}>{body}</Relationships>'


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def zip(self, name, members):
        p = self.dir / name
        with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
            for k, v in members.items():
                z.writestr(k, v)
        return p

    def file(self, name, data):
        p = self.dir / name
        p.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
        return p

    def docx(self, document=None, extra=None):
        document = document or f'<w:document {W}><w:body><w:p><w:r><w:t>안녕</w:t></w:r></w:p></w:body></w:document>'
        return self.zip("a.docx", {"word/document.xml": HEAD + document, **(extra or {})})


class Formats(Base):
    def test_docx(self):
        doc = f'''<w:document {W}><w:body>
<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>제목입니다</w:t></w:r></w:p>
<w:p><w:r><w:t>본문 </w:t></w:r><w:del><w:r><w:delText>지운말</w:delText></w:r></w:del>
<w:ins><w:r><w:t>새말</w:t></w:r></w:ins></w:p>
<w:tbl><w:tr><w:tc><w:p><w:r><w:t>이름</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>값</w:t></w:r></w:p></w:tc></w:tr></w:tbl>
<w:p><w:pPr><w:pStyle w:val="x1"/></w:pPr><w:r><w:t>스타일 이름으로 제목</w:t></w:r></w:p>
</w:body></w:document>'''
        styles = f'<w:styles {W}><w:style w:styleId="x1"><w:name w:val="제목 2"/></w:style></w:styles>'
        comments = (f'<w:comments {W}><w:comment w:id="0" w:author="김검토" w:date="2026-01-02T00:00:00Z">'
                    '<w:p><w:r><w:t>숫자를 확인하세요</w:t></w:r></w:p></w:comment></w:comments>')
        footer = f'<w:ftr {W}><w:p><w:r><w:t>바닥글</w:t></w:r></w:p></w:ftr>'
        p = self.docx(doc, {"word/styles.xml": HEAD + styles, "word/comments.xml": HEAD + comments,
                            "word/footer1.xml": HEAD + footer})
        t = extract.extract_text(p)
        self.assertEqual(t.split("\n"), [
            "# 제목입니다", "본문 새말", "이름 | 값", "## 스타일 이름으로 제목", "## 머리글/바닥글", "바닥글",
            "## 메모(검토 의견)", "- 김검토 (2026-01-02T00:00:00Z): 숫자를 확인하세요"])

    def test_pptx(self):
        def slide(text):
            return f'<p:sld {P} {A}><p:cSld><p:spTree><p:sp><p:txBody><a:p><a:r><a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>'
        notes = (f'<p:notes {P} {A}><p:sp><p:nvSpPr><p:nvPr><p:ph type="body"/></p:nvPr></p:nvSpPr><p:txBody>'
                 '<a:p><a:r><a:t>발표 메모</a:t></a:r></a:p></p:txBody></p:sp>'
                 '<p:sp><p:nvSpPr><p:nvPr><p:ph type="sldNum"/></p:nvPr></p:nvSpPr><p:txBody>'
                 '<a:p><a:r><a:t>7</a:t></a:r></a:p></p:txBody></p:sp></p:notes>')
        cm = (f'<p:cmLst {P}><p:cm authorId="0" dt="2026-02-03"><p:text>고쳐 주세요</p:text></p:cm></p:cmLst>')
        authors = f'<p:cmAuthorLst {P}><p:cmAuthor id="0" name="박팀장"/></p:cmAuthorLst>'
        p = self.zip("a.pptx", {
            "ppt/slides/slide2.xml": slide("둘째"), "ppt/slides/slide10.xml": slide("열째"),
            "ppt/slides/slide1.xml": slide("첫째"),
            "ppt/slides/_rels/slide1.xml.rels": rels(("r1", "notesSlide", "../notesSlides/notesSlide1.xml"),
                                                     ("r2", "comments", "../comments/comment1.xml")),
            "ppt/notesSlides/notesSlide1.xml": notes, "ppt/comments/comment1.xml": cm,
            "ppt/commentAuthors.xml": authors})
        self.assertEqual(extract.extract_text(p).split("\n"), [
            "## 슬라이드 1", "첫째", "메모:", "발표 메모", "검토 의견:", "- 박팀장 (2026-02-03): 고쳐 주세요",
            "## 슬라이드 2", "둘째", "## 슬라이드 3", "열째"])

    def test_xlsx(self):
        wb = (f'<workbook {S} {R}><sheets><sheet name="매출" sheetId="1" r:id="rId1"/>'
              '<sheet name="Memo" sheetId="2" r:id="rId2"/></sheets></workbook>')
        shared = f'<sst {S}><si><t>품목</t></si><si><r><t>사과</t></r><rPh><t>ignored</t></rPh></si></sst>'
        s1 = (f'<worksheet {S}><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="C1"><v>12.5</v></c></row>'
              '<row r="2"><c r="A2"/></row><row r="3"><c r="A3" t="s"><v>1</v></c><c r="B3"><v>3</v></c></row>'
              '</sheetData></worksheet>')
        s2 = (f'<worksheet {S}><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>직접입력</t></is></c></row>'
              '</sheetData></worksheet>')
        cm = f'<comments {S}><authors><author>이검수</author></authors><commentList><comment ref="A3" authorId="0"><text><r><t>재고 확인</t></r></text></comment></commentList></comments>'
        p = self.zip("a.xlsx", {
            "xl/workbook.xml": wb, "xl/sharedStrings.xml": shared,
            "xl/_rels/workbook.xml.rels": rels(("rId1", "worksheet", "worksheets/sheet1.xml"),
                                               ("rId2", "worksheet", "worksheets/sheet2.xml")),
            "xl/worksheets/sheet1.xml": s1, "xl/worksheets/sheet2.xml": s2,
            "xl/worksheets/_rels/sheet1.xml.rels": rels(("r1", "comments", "../comments1.xml")),
            "xl/comments1.xml": cm})
        self.assertEqual(extract.extract_text(p).split("\n"), [
            "## 시트: 매출", "품목\t\t12.5", "사과\t3", "## 메모", "- A3 (이검수): 재고 확인",
            "## 시트: Memo", "직접입력"])

    def test_xlsx_row_cap(self):
        rows = "".join(f'<row r="{i}"><c r="A{i}"><v>{i}</v></c></row>' for i in range(1, 6))
        wb = f'<workbook {S} {R}><sheets><sheet name="s" r:id="rId1"/></sheets></workbook>'
        p = self.zip("a.xlsx", {"xl/workbook.xml": wb, "xl/worksheets/s.xml": f'<worksheet {S}><sheetData>{rows}</sheetData></worksheet>',
                                "xl/_rels/workbook.xml.rels": rels(("rId1", "worksheet", "worksheets/s.xml"))})
        with mock.patch.object(extract, "ROW_CAP", 2):
            lines = extract.extract_text(p).split("\n")
        self.assertEqual(lines[1:3], ["1", "2"])
        self.assertIn("3행 생략", lines[3])

    def test_hwpx(self):
        sec = ('<hs:sec xmlns:hs="urn:s" xmlns:hp="urn:p"><hp:p><hp:run><hp:t>첫 문단</hp:t></hp:run></hp:p>'
               '<hp:p><hp:run><hp:t>둘째 </hp:t><hp:t>문단</hp:t></hp:run></hp:p></hs:sec>')
        p = self.zip("a.hwpx", {"Contents/section0.xml": sec})
        self.assertEqual(extract.extract_text(p), "첫 문단\n둘째 문단")

    def test_html(self):
        h = ('<html><head><title>숨김</title><style>p{}</style></head><body><h1>제목</h1>'
             '<script>var x=1;</script><p>한글   문단</p><div>둘째<br>줄</div></body></html>')
        self.assertEqual(extract.extract_text(self.file("a.html", h)), "제목\n한글 문단\n둘째\n줄")

    def test_eml(self):
        raw = ("From: =?utf-8?b?" + b64("김철수") + "?= <kim@example.com>\nTo: lee@example.com\n"
               "Subject: =?utf-8?b?" + b64("안녕하세요") + "?=\nDate: Mon, 02 Feb 2026 10:00:00 +0900\n"
               "MIME-Version: 1.0\nContent-Type: multipart/mixed; boundary=B\n\n"
               "--B\nContent-Type: text/plain; charset=utf-8\nContent-Transfer-Encoding: base64\n\n"
               + b64("회의 자료를 보내드립니다.") + "\n"
               "--B\nContent-Type: application/pdf\nContent-Disposition: attachment; filename=a.pdf\n\nXX\n--B--\n")
        t = extract.extract_text(self.file("a.eml", raw))
        self.assertIn("Subject: 안녕하세요", t)
        self.assertIn("From: 김철수 <kim@example.com>", t)
        self.assertIn("회의 자료를 보내드립니다.", t)
        self.assertTrue(t.endswith("첨부파일: a.pdf"))

    def test_cp949_txt(self):
        p = self.file("a.txt", "한글 메모\r\n둘째 줄".encode("cp949"))
        self.assertEqual(extract.extract_text(p), "한글 메모\n둘째 줄")

    def test_bad_encoding(self):
        with self.assertRaises(extract.ExtractError):
            extract.extract_text(self.file("a.txt", b"\xff\xfe\x00"[:3] + b"\x00\xd8"))

    def test_nfc(self):
        nfd = unicodedata.normalize("NFD", "한글")
        self.assertNotEqual(nfd, "한글")
        self.assertEqual(extract.extract_text(self.file("a.md", nfd)), "한글")

    def test_max_chars(self):
        t = extract.extract_text(self.file("a.txt", "가나다라마바사"), max_chars=3)
        self.assertEqual(t, "가나다\n…(잘림: 전체 7자 중 3자)")
        self.assertEqual(extract.extract_text(self.file("b.txt", "가나"), max_chars=3), "가나")


class Refusals(Base):
    def test_unsupported(self):
        for name in ("a.pdf", "a.png", "a.hwp", "a.doc", "a.ppt", "a.xls", "a.zip", "noext"):
            with self.subTest(name=name), self.assertRaises(extract.Unsupported):
                extract.extract_text(self.file(name, "x"))
        with self.assertRaises(extract.Unsupported) as cm:
            extract.extract_text(self.file("b.hwp", "x"))
        self.assertIn("hwpx나 PDF로 다시 저장", str(cm.exception))

    def test_cli_unsupported(self):
        r = subprocess.run([sys.executable, str(SCRIPT), str(self.file("a.pdf", "x"))],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 2)
        self.assertIn("Read 도구로 직접 읽을 수 있습니다", r.stderr)
        self.assertEqual(r.stdout, "")

    def test_cli_broken(self):
        r = subprocess.run([sys.executable, str(SCRIPT), str(self.file("a.docx", "not a zip"))],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 1)
        self.assertIn("다시 저장하세요", r.stderr)

    def test_size_limits(self):
        p = self.docx(extra={"word/big.xml": b"0" * 10000})
        with mock.patch.object(extract, "MAX_MEMBER", 100), self.assertRaises(extract.ExtractError):
            extract.extract_text(p)
        p = self.docx(extra={"word/footer1.xml": HEAD + f'<w:ftr {W}/>' + " " * 5000})
        with mock.patch.object(extract, "MAX_TOTAL", 5000), self.assertRaises(extract.ExtractError):
            extract.extract_text(p)
        with mock.patch.object(extract, "MAX_MEMBERS", 1), self.assertRaises(extract.ExtractError):
            extract.extract_text(p)

    def test_real_huge_member(self):
        p = self.docx(extra={"word/footer1.xml": b"\0" * (extract.MAX_MEMBER + 1)})
        with self.assertRaises(extract.ExtractError):
            extract.extract_text(p)

    def test_doctype(self):
        for bomb in ("<!DOCTYPE d [<!ENTITY a 'x'>]>", "<!ENTITY a 'x'>"):
            doc = f'{bomb}<w:document {W}><w:body><w:p><w:r><w:t>&a;</w:t></w:r></w:p></w:body></w:document>'
            with self.subTest(bomb=bomb), self.assertRaises(extract.ExtractError):
                extract.extract_text(self.docx(doc))


class Cli(Base):
    def test_docx(self):
        r = subprocess.run([sys.executable, str(SCRIPT), str(self.docx()), "--max-chars", "10"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "안녕\n", ""))


if __name__ == "__main__":
    unittest.main()
