"""Parser pro formáty, kde řešení následuje hned za otázkou (obchod, ústavko).

Použití: python tools/structure2.py raw.md out.json obor datum typ "název" [zadani]
  obchod  – „N.“ / otázka / a)–e) / „*Správná odpověď: c)*“ / kurzívou odůvodnění
  ustavko – „N) otázka (X bod)“ / odpověď v dalších odstavcích
Výstup VŽDY zkontrolovat proti PDF.
"""
import json
import re
import sys

OPT = re.compile(r"^(\*{0,3})\s*([a-eA-E])\)(\**)\s*(.*)$", re.S)
QN = re.compile(r"^\*{0,3}(\d{1,2})\s*[.)]\**\s*(.*)$", re.S)
ANS = re.compile(r"^\*{0,3}\s*Správná\s+odpověď\s*:?\s*\**\s*(.*)$", re.S | re.I)


def plain(s):
    return re.sub(r"\*+", "", s).strip()


def split_opts(p):
    return [x for x in re.split(r"(?<!písm\.)\s+(?=\*{0,3}[a-eA-E]\)\**\s)", p) if x.strip()]


def parse(raw, obor):
    raw = re.sub(r"(?m)(^|\s)(\**)([a-e])/\s", r"\1\2\3) ", raw)  # „a/“ -> „a)“
    if obor == "ustavko":  # „… podána? 2 body Podle čl. …“ -> odpověď do nového odstavce
        raw = re.sub(r"(\(?\b\d+\s+bod(?:y|ů)?\)?)\s+(?=[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ*])", r"\1\n\n", raw)
    paras = []
    for p in raw.split("\n\n"):
        p = p.strip()
        if not p:
            continue
        if obor == "ustavko":  # odpověď navazující na „(2 body)“ v témže odstavci
            parts = re.split(r"(?<=\(\d bod\))\s+|(?<=\(\d body\))\s+|(?<=\(\d bodů\))\s+", p)
            paras += [x for x in parts if x.strip()]
        else:
            paras.append(p)

    qs, expected, head = [], 1, []
    for p in paras:
        m = QN.match(p)
        if m and int(m.group(1)) == expected and not re.match(r"^\*(?!\*)", p) \
                and not (obor == "obchod" and not qs and "Test obsahuje" in p):
            qs.append({"c": expected, "typ": "open", "text": m.group(2).strip(), "_body": []})
            expected += 1
            continue
        if not qs:
            head.append(p)
            continue
        q = qs[-1]
        if not q["text"]:
            q["text"] = p
            continue
        a = ANS.match(p)
        if a:
            rest = a.group(1).strip()
            ml = re.match(r"^\(?([a-eA-E])\)?\**\s*[.)]?\s*\**\s*(.*)$", plain(rest), re.S)
            if q.get("moznosti") and ml:
                q["spravne"] = ml.group(1).lower()
                if ml.group(2).strip():
                    q["_body"].append(ml.group(2).strip())
            else:
                q["_body"].append(rest)
            q["_ans"] = True
            continue
        parts = split_opts(p)
        if obor != "ustavko" and not q.get("_ans") and OPT.match(parts[0]):
            for part in parts:
                mo = OPT.match(part)
                if mo:
                    q["typ"] = "abcd"
                    q.setdefault("moznosti", {})[mo.group(2).lower()] = plain(mo.group(4))
                else:
                    q["text"] += "\n\n" + part
            continue
        if not q.get("_ans") and obor == "obchod" and re.match(r"^\*(?!\*)", p) and q.get("moznosti"):
            q["_ans"] = True
            q["_body"].append(p)
            continue
        if not q.get("_ans") and obor == "obchod":
            q["text"] += "\n\n" + p
            continue
        q["_body"].append(p)

    warn = []
    for q in qs:
        body = "\n\n".join(q.pop("_body")).strip()
        q.pop("_ans", None)
        if q["typ"] == "abcd":
            if "spravne" not in q:
                ml = re.match(r"^[\W_]*(?:je\s+)?\(?([a-e])\s*[)/]", plain(body))
                if ml:
                    q["spravne"] = ml.group(1)
            if body:
                q["vysvetleni"] = body
            if "spravne" not in q:
                warn.append(f"otázka {q['c']}: chybí správná odpověď")
        else:
            if not body:  # odpověď kurzívou na konci textu otázky
                tp = q["text"].split("\n\n")
                tail = []
                while len(tp) > 1 and re.match(r"^\*(?!\*)", tp[-1]):
                    tail.insert(0, tp.pop())
                q["text"] = "\n\n".join(tp)
                body = "\n\n".join(tail)
            q["reseni"] = body
            if not body:
                warn.append(f"otázka {q['c']}: chybí řešení")
    return head, qs, warn


def main(raw, out, obor, datum, typ, nazev, zadani=""):
    head, qs, warn = parse(open(raw, encoding="utf-8").read(), obor)
    if not zadani:
        zadani = "\n\n".join(h for h in head if len(plain(h)) > 30)
    data = {"obor": obor, "datum": datum, "typ": typ, "nazev": nazev or None,
            "limit_min": 120, "uspesnost": None, "zadani": zadani, "otazky": qs}
    json.dump(data, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ab = [q for q in qs if q["typ"] == "abcd"]
    print(f"{len(qs)} otázek ({len(ab)} ABCD: {''.join(q.get('spravne', '?') for q in ab)})")
    for w in warn:
        print("  !!", w)


if __name__ == "__main__":
    main(*sys.argv[1:8])
