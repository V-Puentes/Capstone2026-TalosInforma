import json
import os
import sys
import time
from nlp_engine import analyze_batch, CuotaAgotada
from schemas import AnalisisNoticia

PAUSA = float(os.getenv("PAUSA_GEMINI", "12"))             # segundos entre solicitudes
POR_SOLICITUD = int(os.getenv("NOTICIAS_POR_SOLICITUD", "8"))
REANALIZAR = os.getenv("REANALIZAR", "0") == "1"   # 1 = ignora los análisis previos (por ejemplo, tras cambiar el prompt)


def es_url_valida(url, cuerpo):
    # Descartar portadas de sección y textos con menos de 80 palabras
    if not url or any(s in url.rstrip("/") for s in ["/actualidad", "/opinion", "/categoria", "/seccion"]):
        return False
    return len(cuerpo.split()) >= 80


def analisis_valido(a):
    """Solo se reutiliza un análisis previo si cumple el esquema y no es un valor de relleno."""
    try:
        AnalisisNoticia.model_validate(a)
    except Exception:
        return False
    return a.get("resumen_puntos") != ["Noticia procesada por pipeline."]


def guardar(eventos):
    tmp = "processed_events.tmp.json"
    json.dump(eventos, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    os.replace(tmp, "processed_events.json")


def run_nlp():
    previos = {}
    if os.path.exists("processed_events.json") and not REANALIZAR:
        for e in json.load(open("processed_events.json", encoding="utf-8")):
            for n in e.get("noticias", []):
                if n.get("analisis") and analisis_valido(n["analisis"]):
                    previos[n["url"]] = n["analisis"]

    eventos = json.load(open("clustered_news.json", encoding="utf-8"))
    pendientes, reutilizadas, ignoradas = [], 0, 0
    for e in eventos:
        for n in e["noticias"]:
            if n.get("url") in previos:
                n["analisis"] = previos[n["url"]]
                reutilizadas += 1
            elif es_url_valida(n.get("url", ""), n.get("cuerpo", "")):
                pendientes.append(n)
            else:
                ignoradas += 1
    lotes = [pendientes[i:i + POR_SOLICITUD] for i in range(0, len(pendientes), POR_SOLICITUD)]
    print(f"[+] {reutilizadas} ya analizadas, {ignoradas} omitidas (portadas o textos cortos),"
          f" {len(pendientes)} pendientes en {len(lotes)} solicitudes de hasta {POR_SOLICITUD} noticias")

    nuevas = fallidas = 0
    inicio = time.time()
    try:
        for i, lote in enumerate(lotes, 1):
            print(f"[{i}/{len(lotes)}] {len(lote)} noticias")
            try:
                for n, analisis in zip(lote, analyze_batch(lote)):
                    n["analisis"] = analisis
                nuevas += len(lote)
                guardar(eventos)          # se guarda tras cada solicitud: nada se pierde si se corta
            except CuotaAgotada:
                raise
            except Exception as err:
                fallidas += len(lote)
                print(f"    [-] {err}")
            time.sleep(PAUSA)
    except CuotaAgotada as e:
        guardar(eventos)
        print(f"\n[!] Sin cuota: {e}\n    Lo analizado quedó guardado. Vuelvan a ejecutar main_nlp.py"
              " cuando se renueve la cuota (05:00 en Chile) y seguirá desde aquí.")
        sys.exit(2)

    guardar(eventos)
    print(f"\n[✓] {nuevas} nuevas, {reutilizadas} reutilizadas, {ignoradas} omitidas, {fallidas} fallidas.")
    if fallidas:
        print("    Las fallidas se reintentan al volver a ejecutar main_nlp.py.")
    if nuevas:
        print(f"    Tiempo total: {(time.time() - inicio) / 60:.1f} min")


if __name__ == "__main__":
    run_nlp()