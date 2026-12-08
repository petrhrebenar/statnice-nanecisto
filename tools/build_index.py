"""Vytvoří data/index.json ze všech data/<obor>/<datum>.json."""
import json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent / "data"
idx = {"terminy": {}}
for f in sorted(root.glob("*/*.json")):
    d = json.loads(f.read_text(encoding="utf-8"))
    idx["terminy"].setdefault(d["obor"], []).append(
        {k: d.get(k) for k in ("datum", "nazev", "typ", "uspesnost")})
for v in idx["terminy"].values():
    v.sort(key=lambda t: t["datum"], reverse=True)
(root / "index.json").write_text(json.dumps(idx, ensure_ascii=False, indent=1), encoding="utf-8")
print({k: len(v) for k, v in idx["terminy"].items()})
