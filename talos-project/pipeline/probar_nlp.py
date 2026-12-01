"""Analiza UNA noticia para comprobar la clave, el modelo y la configuración antes del lote completo."""
import json
from nlp_engine import analyze_article, MODELO

articulos = json.load(open("raw_news.json", encoding="utf-8"))
a = next(x for x in articulos if len((x.get("cuerpo") or "").split()) >= 80
         and not x.get("titulo", "").startswith("Actualidad"))
print("Modelo:", MODELO)
print("Noticia:", a["titulo"])
print(json.dumps(analyze_article(a), ensure_ascii=False, indent=2))