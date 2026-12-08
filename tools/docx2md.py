"""DOCX -> Markdown (tučné, kurzíva, číslované seznamy jako „N.“). Použití: docx2md.py in.docx out.md"""
import re, sys, docx
from docx.oxml.ns import qn

def wrap(t, b, i):
    if not re.search(r"\w", t): return t  # jen interpunkce/mezery -> bez značek
    lead, trail, core = t[:len(t)-len(t.lstrip())], t[len(t.rstrip()):], t.strip()
    if b and i: core = f"***{core}***"
    elif b: core = f"**{core}**"
    elif i: core = f"*{core}*"
    return lead + core + trail

def para_md(p):
    groups = []  # sloučí sousední runy se stejným formátem (Word je dělí uprostřed slov)
    for r in p.runs:
        if not r.text: continue
        f = (bool(r.bold), bool(r.italic))
        if not re.search(r"\w", r.text) and groups: f = groups[-1][0]
        if groups and groups[-1][0] == f: groups[-1][1] += r.text
        else: groups.append([f, r.text])
    return "".join(wrap(t, b, i) for (b, i), t in groups)

d = docx.Document(sys.argv[1])
out, counters = [], {}
for p in d.paragraphs:
    txt = para_md(p).strip()
    if not txt: continue
    numpr = p._p.find(qn("w:pPr"))
    num = numpr.find(qn("w:numPr")) if numpr is not None else None
    if num is not None:  # automatické číslování Wordu
        nid = num.find(qn("w:numId")).get(qn("w:val")); lvl = num.find(qn("w:ilvl")).get(qn("w:val"))
        k = (nid, lvl); counters[k] = counters.get(k, 0) + 1
        prefix = f"{counters[k]}." if lvl == "0" else f"{'abcdefgh'[counters[k]-1]})"
        txt = f"{prefix} {txt}"
    out.append(txt)
md = "\n\n".join(out)
for n in (3, 2, 1):
    m = r"\*" * n
    md = re.sub(r"(?<=[^\s*])" + m + r"(\s+)" + m + r"(?=[^\s*])", r"\1", md)
open(sys.argv[2], "w", encoding="utf-8").write(md + "\n")
