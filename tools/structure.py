"""Surový Markdown (z pdf2md.py) -> JSON termínu.

Použití: .venv/bin/python tools/structure.py raw.md out.json obor datum typ "název"
Podporované formáty:
  trest  – otázky 1..N, ABCD má správnou možnost tučně, řešení „**N. …**“ za „Řešení praktické části“
  sprava – otázky pod „**Otázky**“, řešení „ad N) …“ pod „**Vzorové řešení**“ (ABCD jako „ad 1) = a“)
Výstup je nutné zkontrolovat ručně proti PDF.
"""
import json
import re
import sys

OPT = re.compile(r"^(\*{0,3})([a-d])\)\s*(.*)$", re.S)
QNUM = re.compile(r"^(\d{1,2})\.\s+(.*)$", re.S)


def strip_marks(s):
    return re.sub(r"^\*{1,3}|\*{1,3}$", "", s.strip()).strip()


def split_inline_options(p):
    # „a) … **b) …**“ na jednom odstavci -> samostatné kusy
    return [x for x in re.split(r"(?<!písm\.)\s+(?=\*{0,3}[a-d]\)\s)", p) if x.strip()]


def parse(raw, obor):
    paras = [p.strip() for p in raw.split("\n\n") if p.strip()]
    if obor == "trest":
        q_start = next(i for i, p in enumerate(paras) if "Praktická část" in p)
        s_start = next(i for i, p in enumerate(paras) if p.startswith("**Řešení"))
    else:
        q_start = next(i for i, p in enumerate(paras) if strip_marks(p) == "Otázky")
        s_start = next(i for i, p in enumerate(paras) if "Vzorové řešení" in p)

    # zadání: bez titulních řádků (první tučné/nadpisové odstavce)
    head = paras[:q_start]
    zadani = []
    for p in head:
        if not zadani and (p.startswith("**") or len(p) < 60):
            continue
        zadani.append(p)

    questions, expected, note = [], 1, []
    for p in paras[q_start + 1:s_start]:
        m = QNUM.match(p)
        if m and int(m.group(1)) == expected:
            parts = split_inline_options(m.group(2).strip())
            questions.append({"c": expected, "typ": "open", "text": parts[0],
                              "uvod": "\n\n".join(note) or None})
            note, expected = [], expected + 1
            if len(parts) == 1:
                continue
            p = " ".join(parts[1:])
        if questions and OPT.match(p) or (questions and re.search(r"\s\*{0,3}[a-d]\)\s", p) and OPT.match(split_inline_options(p)[0])):
            for part in split_inline_options(p):
                mo = OPT.match(part)
                if not mo:
                    questions[-1].setdefault("_tail", []).append(part)
                    continue
                q = questions[-1]
                q["typ"] = "abcd"
                q.setdefault("moznosti", {})
                bold = mo.group(1).startswith("**")
                q["moznosti"][mo.group(2)] = strip_marks(mo.group(3))
                if bold:
                    q["spravne"] = mo.group(2)
                q["_last"] = mo.group(2)
            continue
        if questions and questions[-1].get("_last") and p.startswith("**") and not QNUM.match(strip_marks(p)):
            # pokračování tučné (správné) možnosti přes stránku
            k = questions[-1]["_last"]
            questions[-1]["moznosti"][k] += " " + strip_marks(p)
            continue
        if p.startswith("*") and ("Poznámka" in p or re.match(r"^\*\d\.", p)) or "část" in p and p.startswith("**"):
            note.append(p)
            continue
        if questions:
            questions[-1]["text"] += "\n\n" + p

    sol = paras[s_start + 1:]
    by_num = {}
    cur = None
    for p in sol:
        if obor == "trest":
            m = re.match(r"^\*\*(\d{1,2})\.\s", p)
        else:
            m = re.match(r"^[Aa]d\s*(\d{1,2})\)\s*(.*)$", p, re.S)
        if m and int(m.group(1)) in {q["c"] for q in questions} and int(m.group(1)) not in by_num:
            cur = int(m.group(1))
            if obor == "trest":
                by_num[cur] = [p]
            else:
                rest = m.group(2).strip()
                ma = re.fullmatch(r"=\s*([a-d])", rest)
                by_num[cur] = [] if ma else [rest]
                if ma:
                    q = next(q for q in questions if q["c"] == cur)
                    q["spravne"] = ma.group(1)
            continue
        if cur is not None:
            by_num[cur].append(p)

    for q in questions:
        q.pop("_last", None)
        tail = q.pop("_tail", None)
        if tail:
            q["text"] += "\n\n" + "\n\n".join(tail)
        if not q.get("uvod"):
            q.pop("uvod", None)
        if q.get("moznosti"):
            q["moznosti"] = dict(sorted(q["moznosti"].items()))
        r = "\n\n".join(by_num.get(q["c"], [])).strip()
        r = re.sub(r"^\*\*\d{1,2}\.\s+", "**", r)
        if q["typ"] == "open":
            q["reseni"] = r
        elif r:
            q["vysvetleni"] = r
    return "\n\n".join(zadani), questions


def main(raw, out, obor, datum, typ, nazev):
    zadani, otazky = parse(open(raw, encoding="utf-8").read(), obor)
    data = {"obor": obor, "datum": datum, "typ": typ, "nazev": nazev,
            "limit_min": 120, "uspesnost": None, "zadani": zadani, "otazky": otazky}
    json.dump(data, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for q in otazky:
        flag = ""
        if q["typ"] == "abcd" and "spravne" not in q:
            flag = "  !! chybí správná odpověď"
        if q["typ"] == "open" and not q.get("reseni"):
            flag = "  !! chybí řešení"
        print(q["c"], q["typ"], len(q.get("moznosti", {})), q.get("spravne", ""), len(q.get("reseni", "")), flag)


if __name__ == "__main__":
    main(*sys.argv[1:7])
