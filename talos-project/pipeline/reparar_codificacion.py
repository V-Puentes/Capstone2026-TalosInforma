"""Repara textos de raw_news.json que quedaron con UTF-8 leído como Latin-1 ("AsÃ­" -> "Así")."""
import json


def arreglar(t):
    if not isinstance(t, str) or not any(m in t for m in ("Ã", "â€", "Â")):
        return t
    for codec in ("cp1252", "latin-1"):
        try:
            return t.encode(codec).decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue
    return t


noticias = json.load(open("raw_news.json", encoding="utf-8"))
reparados = 0
for a in noticias:
    for campo in ("titulo", "cuerpo", "autor"):
        nuevo = arreglar(a.get(campo))
        if nuevo != a.get(campo):
            a[campo] = nuevo
            reparados += 1
json.dump(noticias, open("raw_news.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(f"[✓] {reparados} campos reparados")