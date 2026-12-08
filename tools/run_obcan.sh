#!/bin/zsh
# občan: všechny termíny v jednom PDF -> rozdělit podle „Termín: D. M. RRRR“
cd "${0:A:h}/.."
mkdir -p data/obcan
.venv/bin/python tools/pdf2md.py "../SZZk/občan/SZZ OP zadání s řešením.pdf" tools/raw/obcan_all.md
.venv/bin/python - <<'P'
import re
t = open("tools/raw/obcan_all.md", encoding="utf-8").read()
parts = re.split(r"(?=\*{0,2}Písemná část státní závěrečné zkoušky z občanského práva)", t)
seen = {}
for p in parts:
    m = re.search(r"Termín:\s*(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{4})", p[:300])
    if not m: continue
    d = f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    seen[d] = seen.get(d, 0) + 1
    if seen[d] > 1: d += "-" + "abcdef"[seen[d] - 1]
    open(f"tools/raw/obcan_{d}.md", "w", encoding="utf-8").write(p)
    print(d)
P
for r in tools/raw/obcan_20*.md; do d=${${r:t:r}#obcan_}
  print -n "obcan $d: "; .venv/bin/python tools/structure2.py $r data/obcan/$d.json obcan $d SZZk "" | tail -6; done
# 22. 11. 2024 je v PDF dvakrát (podruhé s podrobnějším řešením) -> ponechat delší
if [ -f data/obcan/2024-11-22-b.json ]; then mv data/obcan/2024-11-22-b.json data/obcan/2024-11-22.json; fi
.venv/bin/python tools/apply_overrides.py >/dev/null
python3 tools/clean.py
