"""Resume el estado de los tres archivos del pipeline: medios, eventos con varios medios y análisis."""
import json
from collections import Counter

todas = {str(s["id"]): s for s in json.load(open("sources.json", encoding="utf-8"))}
fuentes = {k: s for k, s in todas.items() if s.get("activo", True)}
raw = json.load(open("raw_news.json", encoding="utf-8"))
por_medio = Counter(str(a["medio_id"]) for a in raw)
print(f"raw_news.json: {len(raw)} noticias de {len(fuentes)} medios activos")
for mid, s in fuentes.items():
    print(f"  {s['nombre']:<26} {s['sesgo']:<7} {por_medio.get(mid, 0):>3}")
sin = [s["nombre"] for mid, s in fuentes.items() if por_medio.get(mid, 0) == 0]
print("  Medios sin noticias:", sin or "ninguno")

ev = json.load(open("processed_events.json", encoding="utf-8"))
multi = [e for e in ev if len({str(n["medio_id"]) for n in e["noticias"]}) > 1]
orient = [e for e in multi if len({todas[str(n["medio_id"])]["sesgo"] for n in e["noticias"]}) > 1]
noticias = [n for e in ev for n in e["noticias"]]
reales = [n for n in noticias if n.get("analisis")
          and n["analisis"].get("resumen_puntos") != ["Noticia procesada por pipeline."]]
print(f"\nprocessed_events.json: {len(ev)} eventos, {len(multi)} con varios medios,"
      f" {len(orient)} con más de una orientación")
print(f"  Noticias con análisis real de Gemini: {len(reales)} de {len(noticias)}")
print("  Categorías:", dict(Counter(n["analisis"]["categoria"] for n in reales)))
print("\nEventos con más de una orientación (para elegir el de la demo):")
for e in sorted(orient, key=lambda e: -len(e["noticias"]))[:10]:
    medios = ", ".join(sorted({todas[str(n['medio_id'])]['nombre'] for n in e["noticias"]}))
    print(f"  {len(e['noticias'])} noticias | {e['noticias'][0]['titulo'][:60]} | {medios}")