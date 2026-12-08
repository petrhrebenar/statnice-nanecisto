"""Parser pro formáty, kde řešení následuje hned za otázkou (obchod, ústavko).

Použití: python tools/structure2.py raw.md out.json obor datum typ "název" [zadani]
  obchod  – „N.“ / otázka / a)–e) / „*Správná odpověď: c)*“ / kurzívou odůvodnění
  ustavko – „N) otázka (X bod)“ / odpověď v dalších odstavcích
Výstup VŽDY zkontrolovat proti PDF.
"""
import json
import re
import sys

OPT = re.compile(r"^(\*{0,3})\s*([a-hA-H])\)(\**)\s*(.*)$", re.S)
QN = re.compile(r"^\*{0,3}(\d{1,2})\s*[.)]\**\s*(.*)$", re.S)
ANS = re.compile(r"^\*{0,3}\s*(?:Řešení\s*:\**\s*(?:(?:Správn[áí]|Nejvhodnější)\s+odpověď(?:\s+je)?\s*:?)?|(?:Správn[áí]|Nejvhodnější)\s+odpověď(?:\s+je)?\s*:?|Správně(?:\s+je)?)\s*\**\s*(.*)$", re.S | re.I)
PROV = re.compile(r"(uveďte|doplňte|napište|odkaz)[^.]{0,120}?(ustanoven|paragraf|§)|Vzor vyplnění odpovědi", re.I)


def plain(s):
    return re.sub(r"\*+", "", s).strip()


def split_opts(p):
    return [x for x in re.split(r"(?<!písm\.)\s+(?=\*{0,3}[a-hA-H]\)\**\s)", p) if x.strip()]


def parse(raw, obor):
    raw = re.sub(r"(?m)(^|\s)(\**)([a-h])/\s", r"\1\2\3) ", raw)  # „a/“ -> „a)“
    raw = re.sub(r"\s+(\*{0,3}(?:Řešení:\s*)?(?:Správn[áí] odpověď|Nejvhodnější odpověď|Správně (?:je )?[a-h]\)))", r"\n\n\1", raw)  # odpověď vždy jako nový odstavec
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
            ml = re.match(r"^\(?([a-hA-H])\s*[)/]?\**\s*[.)]?\s*\**\s*\+?\s*(.*)$", plain(rest), re.S)
            if q.get("moznosti") and ml:
                q["spravne"] = ml.group(1).lower()
                if ml.group(2).strip():
                    q["_body"].append(ml.group(2).strip())
            else:
                q["_body"].append(rest)
            q["_ans"] = True
            continue
        if re.fullmatch(r"[\s.…*]*", p):  # „*……………*“ = prázdné místo na odpověď
            continue
        if not q.get("_ans") and re.match(r"^(Vzor vyplnění|[a-f]\)\s*\+\s*§|ano\s*\+|ne\s*\+)", plain(p), re.I):
            q["text"] += "\n\n" + p  # vzor vyplnění odpovědi patří k zadání otázky
            continue
        parts = split_opts(p)
        if obor != "ustavko" and not q.get("_ans") and len(parts) > 1 and not OPT.match(parts[0]) \
                and all(OPT.match(x) for x in parts[1:]) \
                and not any(plain(OPT.match(x).group(4)).startswith(("+", "=")) for x in parts[1:]) \
                and not re.search(r"Vzor vyplnění|ve formátu", p):
            q["text"] += "\n\n" + parts[0]
            parts = parts[1:]
        if obor != "ustavko" and not q.get("_ans") and OPT.match(parts[0]):
            for part in parts:
                mo = OPT.match(part)
                if mo:
                    q["typ"] = "abcd"
                    q.setdefault("moznosti", {})[mo.group(2).lower()] = plain(mo.group(4))
                    if mo.group(1).startswith("**") and not mo.group(3).startswith("**") and obor == "obcan":
                        q["spravne"] = mo.group(2).lower()
                else:
                    q["text"] += "\n\n" + part
            continue
        if not q.get("_ans") and obor in ("obchod", "obcan") and re.match(r"^\*(?!\*)", p) and q.get("moznosti"):
            q["_ans"] = True
            q["_body"].append(p)
            continue
        if not q.get("_ans") and obor in ("obchod", "obcan"):
            q["text"] += "\n\n" + p
            continue
        q["_body"].append(p)

    warn = []
    for q in qs:
        # vyrovnání kurzívy rozdělené přes odstavce („*Správná … / … text*“)
        fixed = []
        for b in q["_body"]:
            if b.endswith("*") and not b.startswith("*"):
                b = "*" + b
            if b.startswith("*") and not b.startswith("**") and not b.rstrip(".").endswith("*"):
                b = b + "*"
            fixed.append(b)
        q["_body"] = [b for b in fixed if plain(b) not in ("", "/", "+")]
        if PROV.search(plain(q["text"])):
            q["ustanoveni"] = True
        body = "\n\n".join(q.pop("_body")).strip()
        q.pop("_ans", None)
        if q["typ"] == "abcd":
            if "spravne" not in q:
                ml = re.match(r"^[\W_]*(?:je\s+)?\(?([a-e])\s*[)/]", plain(body))
                if ml:
                    q["spravne"] = ml.group(1)
            if q.get("spravne") and q["spravne"] not in q.get("moznosti", {}):
                q.pop("spravne")  # písmeno, které mezi možnostmi není -> chyba čtení
            if body:
                q["vysvetleni"] = body
            if obor in ("obchod", "obcan") and len([b for b in body.split("\n\n") if b.strip()]) > 2:
                q["trenink"] = False  # dlouhé odůvodnění -> nehodí se do rychlého tréninku ABCD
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
