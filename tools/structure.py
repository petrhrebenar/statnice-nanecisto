"""Surový Markdown (z pdf2md.py) -> JSON termínu.

Použití: python tools/structure.py raw.md out.json obor datum typ "název"

Obecný postup (funguje pro různé šablony kateder):
  1. sekce otázek začíná prvním odstavcem „1. …“ (číslování pak musí pokračovat 2., 3., …)
  2. sekce řešení začíná prvním odstavcem s „Řešení / Vzorové řešení / Modelové řešení“ za otázkami
  3. v řešení se úseky dělí podle „N.“, „**N.“ nebo „ad N)“ (čísla musí jít po sobě)
  4. ABCD: správná možnost = tučná možnost (v otázkách nebo zopakovaná v řešení),
     případně písmeno na začátku řešení („1. b)“, „ad 1) = a“, „ad 1) B“)
Výstup VŽDY zkontrolovat proti PDF; skript vypíše varování.
"""
import json
import re
import sys

OPT = re.compile(r"^(\*{0,3})\s*([a-dA-D])\)(\**)\s*(.*)$", re.S)
SOL_HDR = re.compile(r"(Ř\s*e\s*š\s*e\s*n\s*í|Vzorové řešení|Modelové řešení|Vzorová řešení)", re.I)


def plain(s):
    return re.sub(r"\*+", "", s).strip()


def strip_marks(s):
    s = s.strip()
    s = re.sub(r"^\*{1,3}", "", s)
    s = re.sub(r"\*{1,3}$", "", s)
    return s.strip()


def qnum(p):
    m = re.match(r"^\*{0,3}\s*(?:[Aa]d\s*)?(\d{1,2})\s*[.)]\**\s*(.*)$", p, re.S)
    if not m or re.match(r"^\d{4}\b", m.group(2)) or re.match(r"^\d{1,2}\s*\.", m.group(2)):
        return (None, None)
    rest = m.group(2)
    if p.startswith("**") and rest.startswith("**"):
        rest = rest[2:]
    return int(m.group(1)), rest


def split_inline_options(p):
    if re.search(r"\sa\.\s.+\sb\.\s.+\sc\.\s", p, re.S):
        p = re.sub(r"(\s)([a-d])\.(\s)", r"\1\2)\3", p)
    return [x for x in re.split(r"(?<!písm\.)(?<!písm)\s+(?=\*{0,3}[a-dA-D]\)\**\s)", p) if x.strip()]


def add_options(q, parts):
    for part in parts:
        mo = OPT.match(part)
        if not mo:
            q.setdefault("_tail", []).append(part)
            continue
        k = mo.group(2).lower()
        q["typ"] = "abcd"
        q.setdefault("moznosti", {})
        q["moznosti"][k] = strip_marks(mo.group(4))
        lead_only = mo.group(1).startswith("**") and mo.group(3).startswith("**")  # tučné jen písmeno
        if (mo.group(1).startswith("**") and not lead_only) or mo.group(4).startswith("**"):
            q.setdefault("_bold", set()).add(k)
            q["spravne"] = k
        if len(q.get("_bold", ())) > 1:
            q.pop("spravne", None)
        q["_last"] = k


def parse(raw):
    paras = []
    for p in raw.split("\n\n"):
        # více otázek v jednom odstavci („1) … 2) …“, „**1.** … **2.** …“)
        for x in re.split(r"(?<=[.?!*:])\s+(?=\*{0,2}\d{1,2}\s*[.)]\*{0,2}\s+[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ*])|\s+(?=\*{0,2}Řešení:)", p.strip()):
            if x.strip():
                paras.append(x.strip())
    warn = []

    # 1) začátek otázek: první „1.“ po aspoň jednom delším odstavci zadání
    q_start = None
    for i, p in enumerate(paras):
        n, _ = qnum(p)
        if n == 1 and not p.lower().startswith("ad") and i > 0 and any(len(plain(x)) > 200 for x in paras[:i]):
            q_start = i
            break
    if q_start is None:
        raise SystemExit("nenalezena 1. otázka")

    # 2) začátek řešení
    s_start = None
    for i in range(q_start + 1, len(paras)):
        t = plain(paras[i])
        if len(t) < 80 and SOL_HDR.search(t) and not re.match(r"^\d", t) and not OPT.match(t):
            s_start = i
            break
    if s_start is None:
        warn.append("nenalezena sekce řešení")
        s_start = len(paras)

    zadani = []
    for p in paras[:q_start]:
        t = plain(p)
        if not zadani and (len(t) < 90 or p.startswith("**")):
            continue  # titulní řádky
        if re.match(r"^(Otázky|Praktická část)", t) and len(t) < 80:
            continue
        zadani.append(p)

    questions, expected, note = [], 1, []
    for p in paras[q_start:s_start]:
        n, rest = qnum(p)
        if n == expected and not re.match(r"^\*(?!\*)", p):
            parts = split_inline_options(rest.strip())
            q = {"c": n, "typ": "open", "text": parts[0]}
            if note:
                q["uvod"] = "\n\n".join(note)
            questions.append(q)
            note, expected = [], expected + 1
            add_options(q, parts[1:]) if len(parts) > 1 else None
            continue
        if not questions:
            continue
        q = questions[-1]
        if re.match(r"^\*{0,3}Řešení:", p) or q.get("_insol"):
            if re.match(r"^\*{0,3}Řešení:", p):
                p = re.sub(r"^(\*{0,3})Řešení:\s*", r"\1", p)
                q["_insol"] = True
            q.setdefault("_sol", []).append(p)
            continue
        parts = split_inline_options(p)
        if OPT.match(parts[0]):
            add_options(q, parts)
            continue
        if q.get("_last") and p.startswith("**") and len(plain(p)) < 300:
            q["moznosti"][q["_last"]] += " " + strip_marks(p)
            continue
        t = plain(p)
        if p.startswith("*") and ("Poznámka" in t or re.match(r"^\d\.", t)) or (p.startswith("**") and "část" in t and len(t) < 120):
            note.append(p)
            continue
        q["text"] += "\n\n" + p

    # 3) řešení po úsecích
    nums = [q["c"] for q in questions]
    seg, cur, exp_i = {}, None, 0
    for p in paras[s_start + 1:]:
        n, rest = qnum(p)
        if n is not None and exp_i < len(nums) and n == nums[exp_i] and not re.match(r"^\*(?!\*)", p):
            cur = n
            seg[cur] = [p]
            exp_i += 1
            continue
        if cur is not None:
            seg[cur].append(p)

    for q in questions:
        if q.get("_sol") and q["c"] not in seg:
            seg[q["c"]] = ["0. "] + q["_sol"] if q["typ"] == "abcd" else [q["_sol"][0]] + q["_sol"][1:]
        body = seg.get(q["c"], [])
        if q["typ"] == "abcd":
            if "spravne" not in q and body:
                n, first = qnum(body[0])
                if not first.strip() and len(body) > 1:
                    first = body[1]
                first = re.sub(r"^(správná\s+(odpověď|varianta)\s+(je|zní)\s*:?\s*)", "", plain(first), flags=re.I)
                m = re.match(r"^[=\s]*\(?([a-dA-D])\)?(?:\s|$|[.,;:])", first.strip())
                if m:
                    q["spravne"] = m.group(1).lower()
                else:
                    for b in body:
                        for part in split_inline_options(b):
                            mo = OPT.match(part)
                            if mo and mo.group(1).startswith("**"):
                                q["spravne"] = mo.group(2).lower()
                if "spravne" not in q:
                    txt = re.sub(r"\W+", " ", plain(" ".join(body[1:]))).lower()
                    hits = [k for k, v in q.get("moznosti", {}).items()
                            if len(v) > 4 and re.sub(r"\W+", " ", plain(v)).lower().strip() in txt]
                    if len(hits) == 1:
                        q["spravne"] = hits[0]
            # vysvětlení = text řešení bez zopakované otázky a možností
            ex = []
            for b in body[1:]:
                if any(OPT.match(x) for x in split_inline_options(b)):
                    continue
                if re.fullmatch(r"(?i)správná\s+(odpověď|varianta)\s+(je|zní)\s*:?\s*\(?[a-d]\)?\.?", plain(b)):
                    continue
                ex.append(b)
            if ex:
                q["vysvetleni"] = "\n\n".join(ex)
        else:
            if body:
                n, first = qnum(body[0])
                if first is None:
                    first = body[0]
                first = first.strip()
                # řešení začínající zopakovanou otázkou -> vyhodit
                if plain(first)[:60] == plain(q["text"])[:60]:
                    body = body[1:]
                else:
                    body = [("**" if body[0].startswith("**") else "") + first] + body[1:]
            q["reseni"] = "\n\n".join(body).strip()

    for q in questions:
        q.pop("_last", None); q.pop("_bold", None); q.pop("_insol", None); q.pop("_sol", None)
        tail = q.pop("_tail", None)
        if tail:
            q["text"] += "\n\n" + "\n\n".join(tail)
        if q.get("moznosti"):
            q["moznosti"] = dict(sorted(q["moznosti"].items()))
        if q["typ"] == "abcd" and "spravne" not in q:
            warn.append(f"otázka {q['c']}: chybí správná odpověď")
        if q["typ"] == "open" and not q.get("reseni"):
            warn.append(f"otázka {q['c']}: chybí řešení")
    return "\n\n".join(zadani), questions, warn


def main(raw, out, obor, datum, typ, nazev):
    zadani, otazky, warn = parse(open(raw, encoding="utf-8").read())
    data = {"obor": obor, "datum": datum, "typ": typ, "nazev": nazev or None,
            "limit_min": 120, "uspesnost": None, "zadani": zadani, "otazky": otazky}
    json.dump(data, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ab = [q for q in otazky if q["typ"] == "abcd"]
    print(f"{len(otazky)} otázek ({len(ab)} ABCD: {''.join(q.get('spravne', '?') for q in ab)})")
    for w in warn:
        print("  !!", w)


if __name__ == "__main__":
    main(*sys.argv[1:7])
