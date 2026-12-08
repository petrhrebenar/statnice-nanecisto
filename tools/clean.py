"""Úklid textů ve všech data/*/*.json: vícenásobné mezery, nespárované ** v odstavci."""
import json, pathlib, re

def fix(s):
    out = []
    for p in s.split("\n\n"):
        p = re.sub(r"[ \t]{2,}", " ", p).strip()
        if p.count("**") % 2:
            i = p.rfind("**"); p = (p[:i] + p[i + 2:]).strip()
        if (p.count("*") - 2 * p.count("**")) % 2 and p.startswith("*") and not p.startswith("**"):
            p = p + "*" if not p.endswith("*") else p[1:]
        out.append(p)
    return "\n\n".join(x for x in out if x)

root = pathlib.Path(__file__).resolve().parent.parent / "data"
for f in root.glob("*/*.json"):
    d = json.loads(f.read_text()); changed = 0
    def walk(o):
        global changed
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, str) and k not in ("datum", "obor", "typ", "spravne"):
                    nv = fix(v)
                    if nv != v: o[k] = nv
                else: walk(v)
        elif isinstance(o, list):
            for x in o: walk(x)
    walk(d)
    f.write_text(json.dumps(d, ensure_ascii=False, indent=1))
print("ok")
