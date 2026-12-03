"""Validación manual del motor NLP con una muestra de noticias.

Uso:
  python muestra_nlp.py crear      -> muestra_para_etiquetar.csv (sin las respuestas de Gemini)
  (cada integrante completa tono_manual y subjetividad_manual leyendo la noticia)
  python muestra_nlp.py comparar   -> validacion_nlp.csv y el resumen de coincidencia
"""
import csv
import json
import random
import sys

N = 25
fuentes = {str(s["id"]): s for s in json.load(open("sources.json", encoding="utf-8"))}


def noticias_analizadas():
    ev = json.load(open("processed_events.json", encoding="utf-8"))
    return [n for e in ev for n in e["noticias"]
            if n.get("analisis") and n["analisis"].get("resumen_puntos") != ["Noticia procesada por pipeline."]]


def crear():
    random.seed(2026)   # misma muestra si se vuelve a generar
    por_orientacion = {}
    for n in noticias_analizadas():
        por_orientacion.setdefault(fuentes[str(n["medio_id"])]["sesgo"], []).append(n)
    cuota = -(-N // len(por_orientacion))          # muestra repartida entre izquierda, centro y derecha
    muestra = [n for grupo in por_orientacion.values() for n in random.sample(grupo, min(cuota, len(grupo)))][:N]
    with open("muestra_para_etiquetar.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["n", "medio", "orientacion", "titular", "url", "tono_manual", "subjetividad_manual"])
        for i, n in enumerate(muestra, 1):
            s = fuentes[str(n["medio_id"])]
            w.writerow([i, s["nombre"], s["sesgo"], n["titulo"], n["url"], "", ""])
    print(f"[✓] muestra_para_etiquetar.csv con {len(muestra)} noticias. Completen tono_manual"
          " (Positivo, Neutral o Negativo) y subjetividad_manual (1 a 10) sin mirar la respuesta del modelo.")


def leer_etiquetas():
    texto = open("muestra_para_etiquetar.csv", encoding="utf-8-sig").read()
    separador = ";" if texto.splitlines()[0].count(";") > texto.splitlines()[0].count(",") else ","
    return list(csv.DictReader(texto.splitlines(), delimiter=separador))   # Excel o LibreOffice pueden guardar con ;


def comparar():
    modelo = {n["url"]: n["analisis"] for n in noticias_analizadas()}
    filas = leer_etiquetas()
    vacias = [r["n"] for r in filas
              if not (r.get("tono_manual") or "").strip() or not (r.get("subjetividad_manual") or "").strip()]
    if vacias:
        print(f"[!] Faltan etiquetas en las filas n = {', '.join(vacias)}. Completen tono_manual y"
              " subjetividad_manual en muestra_para_etiquetar.csv y vuelvan a ejecutar.")
        sys.exit(1)
    coincide, difs = 0, []
    with open("validacion_nlp.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["n", "medio", "orientacion", "titular", "tono_modelo", "tono_manual", "coincide_tono",
                    "subjetividad_modelo", "subjetividad_manual", "diferencia_subjetividad"])
        faltan = [r["n"] for r in filas if r["url"] not in modelo]
        if faltan:
            print(f"[!] Sin análisis actual para las filas n = {', '.join(faltan)}; se comparan las demás.")
        filas = [r for r in filas if r["url"] in modelo]
        for r in filas:
            a = modelo[r["url"]]
            ok = a["tono_titular"] == r["tono_manual"].strip().capitalize()
            dif = abs(a["subjetividad_score"] - int(float(r["subjetividad_manual"].strip().replace(",", "."))))
            coincide += ok
            difs.append(dif)
            w.writerow([r["n"], r["medio"], r["orientacion"], r["titular"], a["tono_titular"], r["tono_manual"],
                        "Sí" if ok else "No", a["subjetividad_score"], r["subjetividad_manual"], dif])
    print(f"[✓] validacion_nlp.csv: {len(filas)} noticias")
    print(f"    Coincidencia de tono: {coincide}/{len(filas)} ({100 * coincide / len(filas):.0f} %)")
    print(f"    Diferencia media de subjetividad: {sum(difs) / len(difs):.1f} puntos (escala de 1 a 10)")


if __name__ == "__main__":
    {"crear": crear, "comparar": comparar}[sys.argv[1]]()