"""Revisa cada medio: cuántos enlaces encuentra y si logra extraer el texto de la primera noticia.
Uso: python diagnostico_medios.py            (todos los medios)
     python diagnostico_medios.py 3 4 19 22  (solo esos ids)"""
import sys
from collector import load_sources, get_article_urls
from extractor import extract_article_content

ids = set(sys.argv[1:])
for s in load_sources("sources.json", incluir_inactivos=True):
    if ids and str(s["id"]) not in ids:
        continue
    try:
        urls = get_article_urls(s)
        estado = "sin enlaces"
        for u in urls[:3]:
            art = extract_article_content(u, s["id"], s["sesgo"])
            if art:
                estado = f"extrae OK ({len(art['cuerpo'].split())} palabras)"
                break
            estado = "enlaces sí, pero no se pudo extraer el texto (muro de pago, bloqueo o página con JavaScript)"
        marca = "" if s.get("activo", True) else "  [inactivo]"
        print(f"{s['id']:>3} {s['nombre']:<26} {s['sesgo']:<7} {len(urls):>3} URL  {estado}{marca}")
    except Exception as e:
        print(f"{s['id']:>3} {s['nombre']:<26} ERROR: {e}")
