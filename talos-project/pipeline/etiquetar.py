"""Etiqueta a mano la muestra en la terminal, sin mostrar la respuesta de Gemini.
Muestra el titular y el inicio de cada noticia, pide tono y subjetividad y guarda tras cada respuesta.
Si se interrumpe, al volver a ejecutarlo sigue desde la primera fila vacía."""
import csv
import json
import textwrap

ARCHIVO = "muestra_para_etiquetar.csv"
TONOS = {"p": "Positivo", "n": "Neutral", "g": "Negativo"}

cuerpos = {n["url"]: n.get("cuerpo", "") for e in json.load(open("processed_events.json", encoding="utf-8"))
           for n in e["noticias"]}
filas = list(csv.DictReader(open(ARCHIVO, encoding="utf-8-sig")))
campos = list(filas[0].keys())


def guardar():
    with open(ARCHIVO, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(filas)


for r in filas:
    if r["tono_manual"].strip() and r["subjetividad_manual"].strip():
        continue
    print("\n" + "=" * 80)
    print(f"[{r['n']}/{len(filas)}] {r['medio']}")
    print(f"TITULAR: {r['titular']}\n")
    print(textwrap.fill(cuerpos.get(r["url"], "")[:700], 80) + " ...")
    print(f"\n(enlace: {r['url']})")
    tono = ""
    while tono not in TONOS:
        tono = input("Tono del titular [p = Positivo, n = Neutral, g = Negativo]: ").strip().lower()
    subj = ""
    while not (subj.isdigit() and 1 <= int(subj) <= 10):
        subj = input("Subjetividad [1 = datos duros ... 10 = pura opinión]: ").strip()
    r["tono_manual"], r["subjetividad_manual"] = TONOS[tono], subj
    guardar()

print("\n[✓] Muestra completa. Ahora ejecuten: python muestra_nlp.py comparar")
