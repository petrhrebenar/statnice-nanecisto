# Státnice nanečisto

Statická webová aplikace (GitHub Pages) pro procvičování písemných SZZk na PF UK:
celé termíny s časovačem 120 min a trénink ABCD otázek.

## Přidání termínu
```sh
.venv/bin/python tools/pdf2md.py zadani.pdf tools/raw/<obor>_<datum>.md
.venv/bin/python tools/structure.py tools/raw/<obor>_<datum>.md data/<obor>/<datum>.json <obor> <datum> SZZk "Název"
python3 tools/build_index.py
```
Výstup `structure.py` vždy zkontrolovat proti PDF (správné ABCD odpovědi, hranice řešení).
Pole `uspesnost` v JSON termínu = úspěšnost termínu v % (zobrazí se ve výběru termínů).
