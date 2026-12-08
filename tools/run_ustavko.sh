#!/bin/zsh
# ústavko: KLP-N (vzorová řešení rozboru nálezu ÚS) + KLP-vzory (více vzorů v jednom PDF)
cd "${0:A:h}/.."
mkdir -p data/ustavko
mon=(ledna února března dubna května června července srpna září října listopadu prosince)
zad() { echo "Rozbor rozhodnutí Ústavního soudu **$1**. Text rozhodnutí není součástí zadání, najdete jej v databázi [NALUS](https://nalus.usoud.cz)." }
for f in ../SZZk/ustavko/KLP-[0-9]*.pdf; do
  .venv/bin/python tools/pdf2md.py "$f" /tmp/u.md
  hdr=$(pdftotext "$f" - | grep -m2 -E 'Vzorové řešení KLP|KLP z ústavního|^[Nn]ález' | tr '\n' ' ')
  ref=$(echo "$hdr" | grep -oE '([Uu]snesení |[Nn]ález )?(Pl\.|I{1,3}\.|IV\.) ÚS [0-9]+/[0-9]+' | head -1)
  if [[ "$hdr" =~ '([0-9]{1,2})\. ([[:alpha:]]+) (20[0-9]{2})' ]]; then
    m=${mon[(ie)$match[2]]}; d=$(printf "%s-%02d-%02d" $match[3] $m $match[1])
  else d=$(echo "$hdr" | grep -m1 -oE '[0-9]{1,2}\. *[0-9]{1,2}\. *20[0-9]{2}' | head -1 | tr -d " " | awk -F. "{printf \"%s-%02d-%02d\",\$3,\$2,\$1}"); fi
  cp /tmp/u.md tools/raw/ustavko_$d.md
  print -n "ustavko $d ($ref): "
  .venv/bin/python tools/structure2.py tools/raw/ustavko_$d.md data/ustavko/$d.json ustavko $d KLP "$ref" "$(zad "$ref")" | tail -4
done
# vzory
.venv/bin/python tools/pdf2md.py ../SZZk/ustavko/KLP-vzory.pdf /tmp/v.md
.venv/bin/python - <<'P'
import re
t=open('/tmp/v.md',encoding='utf-8').read()
parts=re.split(r'(?=\**Vzor č\. \d+)',t)
for p in parts:
    m=re.match(r'\**Vzor č\. (\d+)\s*[–-]\s*([^*\n]+)',p)
    if m: open(f'tools/raw/ustavko_vzor-{m.group(1)}.md','w',encoding='utf-8').write(p); print(m.group(1),m.group(2).strip())
P
for r in tools/raw/ustavko_vzor-*.md; do n=${${r:t:r}#ustavko_}; ref=$(head -3 $r | grep -oE '(Pl\.|I{1,3}\.|IV\.) ÚS [0-9]+/[0-9]+' | head -1)
  print -n "ustavko $n ($ref): "; .venv/bin/python tools/structure2.py $r data/ustavko/$n.json ustavko $n "KLP (vzor)" "$ref" "$(zad "$ref")" | tail -4; done
rm -f data/ustavko/2023-09-11*.json  # zatím ruční doplnění (tools/pending)
python3 tools/clean.py
