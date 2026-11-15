import os
import uuid
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.cluster import AgglomerativeClustering
from preprocessor import prepare_for_clustering, limpiar_titulo

# Similitud mínima promedio para agrupar. Con 0,05 se agrupan noticias del mismo tema
# aunque no cubran exactamente el mismo hecho. Subirlo hace los grupos más estrictos.
UMBRAL = float(os.getenv("UMBRAL_CLUSTERING", "0.05"))
PAGINAS_SECCION = {"actualidad", "portada", "nacional", "política", "politica"}


def cluster_articles(articles: list, similarity_threshold: float = UMBRAL) -> list:
    articles = [a for a in articles
                if limpiar_titulo(a.get("titulo", "")).lower() not in PAGINAS_SECCION]
    if not articles:
        return []
    if len(articles) == 1:
        return [{"evento_id": str(uuid.uuid4()), "noticias": articles}]

    texts = [prepare_for_clustering(a) for a in articles]
    tfidf = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True).fit_transform(texts)
    distancia = 1 - cosine_similarity(tfidf)

    # Enlace promedio: una noticia entra a un grupo si se parece al grupo completo,
    # no solo a una de sus noticias. Evita que se encadenen temas sin relación.
    etiquetas = AgglomerativeClustering(
        n_clusters=None, metric="precomputed", linkage="average",
        distance_threshold=1 - similarity_threshold,
    ).fit_predict(distancia)

    grupos = {}
    for etiqueta, art in zip(etiquetas, articles):
        grupos.setdefault(etiqueta, []).append(art)
    return [{"evento_id": str(uuid.uuid4()), "noticias": n} for n in grupos.values()]
