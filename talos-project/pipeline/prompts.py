SYSTEM_PROMPT = """Eres un analista de medios experto e imparcial. 
Tu objetivo es analizar un grupo de noticias chilenas que hablan sobre el mismo evento y extraer información estructurada y objetiva.
NO debes generar opiniones, redactar artículos nuevos ni alucinar información. 
Debes limitarte estrictamente a extraer y clasificar según el esquema JSON solicitado."""

def build_user_prompt(articles: list) -> str:
    prompt = "Analiza el siguiente conjunto de artículos sobre un mismo evento noticioso:\n\n"
    for idx, art in enumerate(articles, 1):
        prompt += f"--- Artículo {idx} ---\n"
        prompt += f"Titular: {art.get('titulo', 'N/A')}\n"
        prompt += f"Cuerpo (extracto): {art.get('cuerpo', '')[:1000]}...\n\n"
    
    return prompt

def build_article_prompt(article):
    cuerpo = (article.get("cuerpo") or "")[:1500]
    return f"""Eres un analista de medios. Analiza la siguiente noticia de un medio chileno.

Debes responder ÚNICAMENTE con un objeto JSON válido con este formato:
{{
  "categoria": "<Política|Economía|Seguridad|Internacional|Sociedad|Otro>",
  "tono_titular": "<Positivo|Neutral|Negativo>",
  "subjetividad_score": <entero del 1 al 10>,
  "resumen_puntos": ["punto 1", "punto 2", "punto 3"]
}}

Reglas:
- categoria: elige exactamente una de las 6 permitidas.
- tono_titular: clasifica la carga del titular.
- subjetividad_score: 1 (objetivo/datos duros) a 10 (altamente subjetivo/opinión).
- resumen_puntos: entre 1 y 3 frases breves con datos verificables.

Titular: {article.get("titulo", "")}
Texto: {cuerpo}
"""
def build_batch_prompt(articles):
    """Versión 4: define el tono como la carga del titular (no la gravedad del hecho) y da
    anclas para cada tramo de la escala de subjetividad. Se ajustó tras la validación manual,
    donde la mayoría de los desacuerdos venían de confundir un hecho trágico con un titular negativo."""
    partes = []
    for i, a in enumerate(articles, 1):
        cuerpo = (a.get("cuerpo") or "")[:1500]
        partes.append(f"### Noticia {i}\nTitular: {a.get('titulo', '')}\nTexto: {cuerpo}")
    return (
        f"Eres un analista de medios. Analiza POR SEPARADO cada una de las {len(articles)} noticias "
        "de medios chilenos que siguen. No compares ni mezcles información entre noticias.\n\n"
        "Para cada noticia entrega un objeto con:\n"
        "- n: el número de la noticia.\n"
        "- categoria: exactamente una de Política, Economía, Seguridad, Internacional, Sociedad u Otro.\n"
        "- tono_titular: Positivo, Neutral o Negativo. Evalúa CÓMO está escrito el titular, no si el hecho es "
        "bueno o malo.\n"
        "  * Neutral: el titular informa un hecho de forma descriptiva, aunque el hecho sea grave o trágico "
        "(por ejemplo, un accidente, un delito o una cifra contados sin juicios).\n"
        "  * Negativo: el titular critica, acusa, cuestiona o ridiculiza a una persona o institución, la presenta "
        "en conflicto o fracaso, o usa palabras con carga negativa (polémico, revés, escándalo, fracaso, crisis).\n"
        "  * Positivo: el titular destaca un logro, un avance, un elogio o una buena noticia con palabras "
        "valorativas positivas.\n"
        "- subjetividad_score: entero de 1 a 10 según cuánto opina el medio en el texto:\n"
        "  * 1-2: solo datos, cifras y hechos verificables, sin adjetivos valorativos.\n"
        "  * 3-4: nota informativa con citas de fuentes; las opiniones son de los entrevistados, no del medio.\n"
        "  * 5-6: el medio usa algunos adjetivos valorativos o elige un encuadre que favorece una postura.\n"
        "  * 7-8: el medio interpreta, califica o toma partido en buena parte del texto.\n"
        "  * 9-10: columna, editorial u opinión explícita.\n"
        "  Las citas textuales de entrevistados NO cuentan como opinión del medio.\n"
        "- resumen_puntos: entre 1 y 3 frases breves con datos verificables de esa noticia.\n\n"
        "Responde con una lista JSON con exactamente un objeto por noticia, en el mismo orden.\n\n"
        + "\n\n".join(partes)
    )
