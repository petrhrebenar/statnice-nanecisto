"""Ruční opravy (tools/overrides.json) nad vygenerovanými JSON termínů."""
import json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
for key, qs in json.loads((root / "tools/overrides.json").read_text()).items():
    f = root / "data" / f"{key}.json"
    if not f.exists():
        continue
    d = json.loads(f.read_text())
    for c, fields in qs.items():
        q = next(q for q in d["otazky"] if str(q["c"]) == c)
        for k, v in fields.items():
            if "." in k:
                a, b = k.split(".", 1); q[a][b] = v
            else:
                q[k] = v
    f.write_text(json.dumps(d, ensure_ascii=False, indent=1))
    print("opraveno", key)
