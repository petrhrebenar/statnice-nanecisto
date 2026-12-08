#!/bin/zsh
cd "${0:A:h}/.."
for f in ../SZZk/obchod/*.pdf; do
  d=$(pdftotext "$f" - | grep -m1 -oE 'zkouška\s*[–-]\s*[0-9]{1,2}\.\s*[0-9]{1,2}\.\s*20[0-9]{2}' | grep -oE '[0-9]{1,2}\.\s*[0-9]{1,2}\.\s*20[0-9]{2}' | tr -d ' ' | awk -F. '{printf "%s-%02d-%02d",$3,$2,$1}')
  .venv/bin/python tools/pdf2md.py "$f" tools/raw/obchod_$d.md
  print -n "obchod $d: "; .venv/bin/python tools/structure2.py tools/raw/obchod_$d.md data/obchod/$d.json obchod $d SZZk "" 2>&1 | tail -8
done
.venv/bin/python tools/apply_overrides.py
# docx termíny (datum z hlavičky dokumentu)
typeset -A DX
DX=("Obchod pSZK 2024-04_modelove reseni.docx" 2024-04-12 "pSZK 2024_11_modelove reseni (1).docx" 2024-11-01 "pSZK 2024_5_modelove reseni.docx" 2024-05-31)
for f d in ${(kv)DX}; do
  .venv/bin/python tools/docx2md.py "../SZZk/obchod/$f" tools/raw/obchod_$d.md
  print -n "obchod $d: "; .venv/bin/python tools/structure2.py tools/raw/obchod_$d.md data/obchod/$d.json obchod $d SZZk "" 2>&1 | tail -8
done
.venv/bin/python tools/apply_overrides.py
python3 tools/clean.py
