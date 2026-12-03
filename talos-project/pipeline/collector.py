import json
import requests
from bs4 import BeautifulSoup
import re
from urllib.parse import urljoin, urlparse

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "es-CL,es;q=0.9,en;q=0.8",
    "Referer": "https://www.google.com/"
}

def load_sources(file_path: str = "sources.json", incluir_inactivos: bool = False) -> list:
    """Lee los medios. Un medio con "activo": false en sources.json queda fuera de la recolección,
    del agrupamiento y de la base, sin borrar su configuración."""
    with open(file_path, "r", encoding="utf-8") as f:
        fuentes = json.load(f)
    return fuentes if incluir_inactivos else [s for s in fuentes if s.get("activo", True)]

NO_NOTICIA = re.compile(r"/(tag|tags|autor|autores|author|categoria|category|seccion|lista|page|pagina|buscar|search|video|videos|podcast|envivo|en-vivo)(/|$)", re.I)


MINIMO_URLS = 10


def es_noticia(url: str, dominio: str) -> bool:
    """Acepta solo enlaces del mismo medio que parecen una noticia: un slug largo o un número en la ruta."""
    u = urlparse(url)
    if not u.netloc.endswith(dominio) or NO_NOTICIA.search(u.path):
        return False
    partes = [p for p in u.path.split("/") if p]
    if not partes:
        return False
    slug = any(len(p) >= 25 or p.count("-") >= 3 for p in partes)
    fecha = re.search(r"/20\d\d/\d{1,2}/", u.path)
    return slug or bool(fecha) or bool(re.search(r"\d{5,}", u.path))


def get_article_urls(source: dict) -> list:
    urls = set()
    url = source.get("url_seccion") or source.get("url")
    selector = source.get("selector_articulo") or source.get("selector")

    if not url or not selector:
        print(f"[-] Configuración incompleta para {source.get('nombre', 'fuente desconocida')}")
        return []

    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code != 200:
            print(f"[-] Error {response.status_code} al acceder a {source['nombre']}")
            return []

        # Se aceptan enlaces del dominio pedido y del dominio final, por si el sitio redirige
        # (por ejemplo, chvnoticias.cl a chilevision.cl)
        final = response.url or url
        dominios = {urlparse(u).netloc.removeprefix("www.") for u in (url, final)}
        soup = BeautifulSoup(response.text, "html.parser")

        def recoger(enlaces):
            for link in enlaces:
                href = link.get("href")
                if not href:
                    continue
                full_url = urljoin(final, href).split("#")[0]
                if full_url.startswith("http") and any(es_noticia(full_url, d) for d in dominios):
                    urls.add(full_url)

        recoger(soup.select(selector))
        # Si el selector del medio encuentra pocas noticias, se revisan todos los enlaces de la página;
        # es_noticia descarta menús, etiquetas, autores y sitios externos
        if len(urls) < MINIMO_URLS:
            recoger(soup.find_all("a", href=True))
        # Tercer nivel: el feed RSS del medio (declarado en sources.json o anunciado en la página)
        if len(urls) < MINIMO_URLS:
            feeds = list(source.get("url_rss", []))
            for tag in soup.find_all("link", attrs={"type": re.compile("rss|atom", re.I)}):
                if tag.get("href"):
                    feeds.append(urljoin(final, tag["href"]))
            urls.update(urls_desde_rss(feeds, dominios))

    except Exception as e:
        print(f"[-] Excepción recolectando URLs de {source.get('nombre', '')}: {e}")
        if source.get("url_rss"):
            urls.update(urls_desde_rss(source["url_rss"], {urlparse(source["url_rss"][0]).netloc.removeprefix("www.")}))

    return list(urls)


def urls_desde_rss(feeds, dominios) -> set:
    """Lee feeds RSS o Atom y devuelve los enlaces de sus noticias que son del mismo medio."""
    import xml.etree.ElementTree as ET
    encontrados = set()
    for feed in dict.fromkeys(feeds):          # sin repetir y en orden
        try:
            r = requests.get(feed, headers=HEADERS, timeout=10)
            if r.status_code != 200:
                continue
            raiz = ET.fromstring(r.content)
        except Exception:
            continue
        for item in raiz.iter():
            etiqueta = item.tag.split("}")[-1]
            if etiqueta == "item":
                enlace = next((h.text for h in item if h.tag.split("}")[-1] == "link" and h.text), None)
            elif etiqueta == "entry":
                enlace = next((h.get("href") for h in item if h.tag.split("}")[-1] == "link" and h.get("href")), None)
            else:
                continue
            if enlace and any(urlparse(enlace.strip()).netloc.endswith(d) for d in dominios):
                encontrados.add(enlace.strip().split("#")[0])
        if len(encontrados) >= MINIMO_URLS:
            break
    return encontrados

from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

_robots = {}


def permitido(url):
    base = "{0.scheme}://{0.netloc}".format(urlparse(url))
    if base not in _robots:
        rp = RobotFileParser(base + "/robots.txt")
        try:
            rp.read()
        except Exception:
            rp = None
        _robots[base] = rp
    return _robots[base] is None or _robots[base].can_fetch("*", url)
