"""PDF -> Markdown se zachováním tučného písma a kurzívy.

Použití: .venv/bin/python tools/pdf2md.py vstup.pdf vystup.md
Výstup je surový podklad pro ruční rozdělení na zadání / otázky / řešení.
Odstavce se skládají z řádků podle svislé mezery a odrážek/číslování.
"""
import sys
import re
import pymupdf

BOLD, ITALIC = 16, 2
ITEM = re.compile(r"^(\*{0,3})(\d{1,2}\.(?!\s*\d{1,2}\.)|[a-d]\)|[-–•])\s")


def span_md(span):
    t = span["text"]
    if not t.strip():
        return t
    lead = t[: len(t) - len(t.lstrip())]
    trail = t[len(t.rstrip()):]
    core = t.strip()
    f = span["flags"]
    font = span["font"].lower()
    c = span.get("color", 0)
    r, g, bl = c >> 16 & 255, c >> 8 & 255, c & 255
    colored = r > 150 and g < 100 and bl < 100  # červené zvýraznění (správné odpovědi)
    b = bool(f & BOLD) or "bold" in font or colored
    i = bool(f & ITALIC) or "italic" in font or "oblique" in font
    if b and i:
        core = f"***{core}***"
    elif b:
        core = f"**{core}**"
    elif i:
        core = f"*{core}*"
    return lead + core + trail


def lines_of(page):
    rows = []
    for block in page.get_text("dict")["blocks"]:
        if block.get("type") != 0:
            continue
        for line in block["lines"]:
            txt = "".join(span_md(s) for s in line["spans"]).strip()
            if txt:
                x0, y0, _, y1 = line["bbox"]
                rows.append([y0, y1, x0, txt])
    rows.sort(key=lambda r: (round(r[0]), r[2]))
    # spoj části jednoho řádku (stejné y)
    merged = []
    for r in rows:
        if merged and abs(merged[-1][0] - r[0]) < 2:
            merged[-1][3] += " " + r[3]
        else:
            merged.append(r)
    return merged


def merge_marks(md):
    for n in (3, 2, 1):
        m = r"\*" * n
        md = re.sub(r"(?<=[^\s*])" + m + r"(\s+)" + m + r"(?=[^\s*])", r"\1", md)
    return md


def main(src, dst):
    doc = pymupdf.open(src)
    paras, cur, prev = [], [], None
    for page in doc:
        prev = None
        for y0, y1, x0, txt in lines_of(page):
            if re.fullmatch(r"\d{1,2}", txt):  # číslo stránky
                continue
            h = y1 - y0
            new = (
                prev is None
                or y0 - prev > 0.6 * h  # větší mezera = nový odstavec
                or ITEM.match(txt)
            )
            if new and cur:
                paras.append(cur)
                cur = []
            if cur and cur[-1].endswith("-") and not cur[-1].endswith(" -"):
                cur[-1] = cur[-1][:-1] + txt
            else:
                cur.append(txt)
            prev = y1
    if cur:
        paras.append(cur)
    md = "\n\n".join(merge_marks(" ".join(p)) for p in paras)
    # datum na začátku odstavce („3. 2. 2026 …“) by Markdown vzal jako číslovaný seznam
    md = re.sub(r"(?m)^(\d{1,2})\.(\s+\d{1,2}\.\s*\d{4})", r"\1\\.\2", md)
    open(dst, "w", encoding="utf-8").write(md + "\n")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
