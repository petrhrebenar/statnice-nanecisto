#!/bin/zsh
# převede všechna PDF z ../SZZk/{trest,sprava} (názvy RRRR-MM-DD_TYP_název.pdf)
cd "${0:A:h}/.."
for f in ../SZZk/trest/*.pdf ../SZZk/sprava/*.pdf; do
  o=$(basename "$(dirname "$f")"); b=$(basename "$f" .pdf); d=${b%%_*}; rest=${b#*_}
  typ=${rest%%_*}; name=${rest#*_}; [ "$name" = "$rest" ] && name=""
  [[ "$typ" == KLP-cvicna ]] && { d="$d-cvicna"; typ="KLP (cvičná)"; }
  .venv/bin/python tools/pdf2md.py "$f" "tools/raw/${o}_$d.md"
  print -n "$o $d: "; .venv/bin/python tools/structure.py "tools/raw/${o}_$d.md" "data/$o/$d.json" $o $d "$typ" "$name" 2>&1 | tail -6
done
.venv/bin/python tools/apply_overrides.py
# termíny, které parser zatím nezvládá -> mimo web (ruční doplnění později)
for k in trest/2024-03-cvicna trest/2024-05-10 trest/2025-05-02 trest/2025-05-30 trest/2025-09-12 trest/2026-03-cvicna; do
  [ -f data/$k.json ] && mv data/$k.json tools/pending/${k/\//_}.json
done
python3 tools/clean.py
