import os
from typing import List
from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import ClientError, ServerError
from pydantic import TypeAdapter, ValidationError
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential
from prompts import build_batch_prompt
from schemas import AnalisisNoticia

load_dotenv()

MODELO = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
RESPALDO = os.getenv("GEMINI_MODEL_RESPALDO", "")   # otro modelo: tiene su propia cuota diaria
SIN_RAZONAMIENTO = os.getenv("GEMINI_SIN_RAZONAMIENTO", "1") == "1"
_client = None
_sin_cuota = set()   # modelos cuya cuota diaria ya se agotó en esta ejecución


class AnalisisLote(AnalisisNoticia):
    n: int   # número de la noticia dentro de la solicitud


class CuotaAgotada(Exception):
    """Se acabó la cuota diaria o los créditos de Gemini."""


class LoteIncompleto(ValueError):
    """Gemini no devolvió exactamente un análisis por noticia."""


def get_client():
    global _client
    if _client is None:
        key = os.environ.get("GEMINI_API_KEY")
        if not key:
            raise ValueError("Falta GEMINI_API_KEY en pipeline/.env")
        _client = genai.Client(
            api_key=key,
            http_options=types.HttpOptions(
                timeout=90_000,                                    # 90 s por solicitud
                retry_options=types.HttpRetryOptions(attempts=1),  # los reintentos los hace Tenacity
            ),
        )
    return _client


def _reintentable(e):
    # Se reintenta si falla el servidor, si se supera el límite por minuto
    # o si la respuesta no cumple el esquema o le faltan noticias.
    if isinstance(e, (ServerError, ValidationError, LoteIncompleto)):
        return True
    return isinstance(e, ClientError) and e.code == 429 and "day" not in str(e).lower()


def _config():
    opciones = dict(
        temperature=0,
        response_mime_type="application/json",
        response_schema=list[AnalisisLote],   # una lista con un análisis por noticia
        max_output_tokens=8192,
    )
    if SIN_RAZONAMIENTO:
        # Sin razonamiento interno, el modelo no gasta tokens de salida antes del JSON.
        opciones["thinking_config"] = types.ThinkingConfig(thinking_budget=0)
    return types.GenerateContentConfig(**opciones)


@retry(stop=stop_after_attempt(2),
       wait=wait_exponential(multiplier=2, min=5, max=30),
       retry=retry_if_exception(_reintentable),
       reraise=True)
def _llamar(articles, modelo):
    try:
        resp = get_client().models.generate_content(
            model=modelo, contents=build_batch_prompt(articles), config=_config())
    except ClientError as e:
        if e.code == 402 or (e.code == 429 and "day" in str(e).lower()):
            raise CuotaAgotada(f"{modelo}: {e}") from e
        raise
    texto = (resp.text or "").strip()
    texto = texto.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    lote = TypeAdapter(List[AnalisisLote]).validate_json(texto)
    por_n = {a.n: a for a in lote}
    if sorted(por_n) != list(range(1, len(articles) + 1)):
        raise LoteIncompleto(f"se esperaban {len(articles)} análisis y llegaron {len(lote)}")
    return [por_n[i].model_dump(mode="json", exclude={"n"}) for i in range(1, len(articles) + 1)]


def analyze_batch(articles: list) -> list:
    """Analiza varias noticias en una sola solicitud y devuelve un análisis por noticia, en orden.
    Si el modelo principal está saturado o sin cuota, usa el de respaldo."""
    if MODELO not in _sin_cuota:
        try:
            return _llamar(articles, MODELO)
        except (ServerError, CuotaAgotada) as e:
            if isinstance(e, CuotaAgotada):
                _sin_cuota.add(MODELO)
            if not RESPALDO:
                raise
            print(f"    [!] {MODELO} no disponible ({type(e).__name__}); se usa {RESPALDO}")
    elif not RESPALDO:
        raise CuotaAgotada(MODELO)
    return _llamar(articles, RESPALDO)


def analyze_article(article: dict) -> dict:
    return analyze_batch([article])[0]