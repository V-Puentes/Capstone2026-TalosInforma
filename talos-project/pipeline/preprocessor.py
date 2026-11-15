import re
import string
import nltk
from nltk.corpus import stopwords

try:
    stop_words = set(stopwords.words('spanish'))
except LookupError:
    nltk.download('stopwords')
    stop_words = set(stopwords.words('spanish'))

def clean_text(text: str) -> str:
    if not text:
        return ""
    text = text.lower()
    text = text.translate(str.maketrans('', '', string.punctuation + '¿¡“”‘’'))
    text = re.sub(r'\d+', '', text)
    words = text.split()
    cleaned_words = [word for word in words if word not in stop_words]
    return " ".join(cleaned_words)

def limpiar_titulo(titulo: str) -> str:
    """Quita prefijos como [Fotos] o [Audio] y el sufijo ' - Nombre del medio'."""
    titulo = re.sub(r'^\s*(\[[^\]]*\]\s*)+', '', titulo or '')
    titulo = re.sub(r'\s+[-|–]\s+[^-|–]{2,30}$', '', titulo)
    return titulo.strip()


def limpiar_cuerpo(cuerpo: str) -> str:
    """Conserva solo los párrafos reales (20 palabras o más); descarta titulares de
    otras noticias, menús y rótulos como 'Fotos Destacadas'."""
    return " ".join(l for l in (cuerpo or "").split("\n") if len(l.split()) >= 20)


def prepare_for_clustering(article: dict) -> str:
    titulo = limpiar_titulo(article.get("titulo", ""))
    lead = limpiar_cuerpo(article.get("cuerpo", ""))[:400]
    # El titular va dos veces para darle más peso que al lead
    return clean_text(f"{titulo} {titulo} {lead}")
