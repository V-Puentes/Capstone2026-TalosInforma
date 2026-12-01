"""Prueba qué opciones acepta cada modelo con una solicitud de 2 noticias."""
import json, os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from nlp_engine import AnalisisLote
from prompts import build_batch_prompt

load_dotenv()
cliente = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
arts = [a for a in json.load(open("raw_news.json", encoding="utf-8"))
        if len((a.get("cuerpo") or "").split()) >= 80][:2]
prompt = build_batch_prompt(arts)
opciones = [
    ("esquema + sin razonamiento", dict(response_schema=list[AnalisisLote],
                                        thinking_config=types.ThinkingConfig(thinking_budget=0))),
    ("esquema, con razonamiento", dict(response_schema=list[AnalisisLote])),
    ("solo JSON, sin esquema", {}),
]
for modelo in [os.getenv("GEMINI_MODEL"), os.getenv("GEMINI_MODEL_RESPALDO")]:
    for nombre, extra in opciones:
        try:
            r = cliente.models.generate_content(
                model=modelo, contents=prompt,
                config=types.GenerateContentConfig(temperature=0, response_mime_type="application/json",
                                                   max_output_tokens=8192, **extra))
            print(f"OK    {modelo:<24} {nombre}: {r.text[:70]!r}")
            break
        except Exception as e:
            print(f"FALLA {modelo:<24} {nombre}: {str(e)[:110]}")
