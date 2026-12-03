"""Crea el tablero Kanban de Talos en GitHub Projects con el backlog del proyecto.

Solo usa la biblioteca estándar de Python. Necesita un token clásico de GitHub con los
permisos "project" y "repo" en la variable GITHUB_TOKEN.

  docker run --rm -v "${PWD}:/w" -w /w -e GITHUB_TOKEN=ghp_xxx python:3.12-slim python crear_tablero.py

Revisen y ajusten la lista BACKLOG antes de ejecutarlo: es el backlog del proyecto
consolidado por etapa, y cada fila puede editarse después en el tablero.
"""
import json
import os
import sys
import time
import urllib.request
from datetime import date, timedelta

REPO_OWNER, REPO_NAME = "V-Puentes", "Capstone2026-TalosInforma"
TITULO = "Talos: Kanban del proyecto APT"
S1 = date(2026, 8, 13)          # jueves de la semana 1

ESTADOS = [  # columnas del tablero, en orden
    ("Backlog", "GRAY", "Tareas identificadas que aún no comienzan"),
    ("Análisis / Diseño", "BLUE", "Especificación y diseño de la tarea"),
    ("En Progreso", "YELLOW", "Implementación (máximo 2 tareas por estado activo)"),
    ("Pruebas / Validación", "ORANGE", "Pruebas ejecutadas y revisión cruzada"),
    ("Terminado", "GREEN", "Cumple la Definition of Done"),
]
ETAPAS = [
    ("1. Levantamiento y arquitectura", "S1 a S4, hito H1"),
    ("2. Modelo de datos y backend base", "S5 a S7, hito H2"),
    ("3. Pipeline de ingesta y agrupamiento", "S7 a S9, hito H3"),
    ("4. Frontend y vistas", "S10 a S12, hito H4"),
    ("5. Motor NLP", "S12 a S14, hito H5"),
    ("6. Pruebas, contenedores y despliegue", "S14 a S16, hito H6"),
    ("7. Cierre y defensa", "S16 a S17, hito H7"),
    ("Proyección", "Mejoras posteriores a la defensa"),
]
PERSONAS = ["Valentina", "Lina", "Ambas"]
T, P, V, A, B = "Terminado", "Pruebas / Validación", "En Progreso", "Análisis / Diseño", "Backlog"

# (etapa, título, responsable, semana inicio, semana término, estado)
BACKLOG = [
    (1, "Definir problemática, relevancia y usuarios", "Ambas", 1, 1, T),
    (1, "Revisar literatura sobre sesgo y confianza en medios", "Ambas", 1, 2, T),
    (1, "Elegir medios y respaldo de su orientación", "Lina", 2, 3, T),
    (1, "Redactar objetivos general y específicos", "Ambas", 2, 2, T),
    (1, "Levantar requerimientos funcionales y no funcionales", "Ambas", 2, 3, T),
    (1, "Diagramas UML de casos de uso y componentes", "Ambas", 3, 4, T),
    (1, "Definir arquitectura desacoplada y stack", "Ambas", 3, 4, T),
    (1, "Plan de trabajo, Carta Gantt e hitos H1 a H7", "Ambas", 3, 4, T),
    (1, "Configurar repositorio público y estructura de carpetas", "Valentina", 4, 4, T),
    (1, "Informe y presentación de la Fase 1", "Ambas", 4, 4, T),
    (2, "Diseñar modelo entidad-relación de seis tablas", "Valentina", 5, 5, T),
    (2, "Modelos ORM con SQLAlchemy", "Valentina", 5, 6, T),
    (2, "Configurar PostgreSQL y conexión por variables de entorno", "Valentina", 5, 5, T),
    (2, "API FastAPI base con endpoint del feed", "Valentina", 6, 7, T),
    (2, "Esquemas Pydantic del contrato de la API", "Valentina", 6, 7, T),
    (2, "Script de carga loader.py con URL única", "Valentina", 7, 7, T),
    (2, "Mover credenciales a .env y plantillas", "Valentina", 7, 7, T),
    (3, "Configurar sources.json con selectores por medio", "Lina", 7, 7, T),
    (3, "Colector de enlaces con requests y BeautifulSoup", "Lina", 7, 8, T),
    (3, "Extractor de texto con respaldo de trafilatura", "Lina", 8, 8, T),
    (3, "Respetar robots.txt y pausas entre descargas", "Lina", 8, 8, T),
    (3, "Preprocesamiento con NLTK", "Lina", 8, 9, T),
    (3, "Agrupamiento TF-IDF y similitud de coseno", "Lina", 8, 9, T),
    (3, "Pruebas del scraper (test_scrapers.py)", "Lina", 9, 9, T),
    (3, "Diagnóstico de medios y corrección de selectores", "Ambas", 9, 13, T),
    (3, "Recalibrar el umbral del agrupamiento con pares revisados", "Lina", 13, 17, T),
    (4, "Prototipo interactivo de las vistas", "Lina", 10, 10, T),
    (4, "Feed con tarjetas y filtro por categoría", "Lina", 10, 11, T),
    (4, "Componente BiasBar", "Lina", 10, 11, T),
    (4, "Vista comparativa en tres columnas", "Ambas", 11, 12, T),
    (4, "Estadísticas por medio con Recharts", "Lina", 11, 12, T),
    (4, "Integrar el frontend con la API", "Ambas", 12, 12, T),
    (4, "Estados de carga, error y servidor lento", "Lina", 12, 16, T),
    (4, "Página Cómo leer Talos y accesibilidad", "Lina", 16, 16, T),
    (5, "Esquema Pydantic del análisis por noticia", "Valentina", 12, 12, T),
    (5, "Cliente de Gemini con temperatura 0 y Tenacity", "Valentina", 12, 13, T),
    (5, "Prompt v1: análisis por evento (prueba de concepto)", "Valentina", 10, 10, T),
    (5, "Prompt v2: análisis por noticia", "Valentina", 14, 14, T),
    (5, "Prompt v3: lotes de cinco noticias y modelo de respaldo", "Valentina", 17, 17, T),
    (5, "Endpoints de detalle, estadísticas y reportes", "Valentina", 13, 14, T),
    (5, "Validación manual de 25 noticias (etiquetar y comparar)", "Ambas", 17, 17, T),
    (5, "Ajuste final del prompt: definición de tono y anclas de subjetividad", "Valentina", 17, 17, P),
    (6, "Pruebas de la API con Pytest (11 casos)", "Valentina", 14, 15, T),
    (6, "Corregir los 6 defectos de la primera ejecución", "Ambas", 15, 15, T),
    (6, "Autenticación del administrador con JWT y bcrypt", "Valentina", 14, 15, T),
    (6, "Dockerfiles y docker-compose de cuatro servicios", "Valentina", 15, 16, T),
    (6, "Desplegar la API y la base en Render", "Valentina", 15, 16, T),
    (6, "Desplegar el frontend en Vercel", "Lina", 15, 16, T),
    (6, "Prueba de carga con Locust contra Render", "Valentina", 17, 17, T),
    (7, "Informe final de la Fase 2", "Ambas", 13, 14, T),
    (7, "Presentación sumativa de la Fase 2", "Ambas", 14, 14, T),
    (7, "Diarios de reflexión de la Fase 3", "Ambas", 15, 16, T),
    (7, "Presentación final y guion", "Ambas", 15, 17, T),
    (7, "Video de la presentación y autoevaluaciones 3.2", "Ambas", 16, 17, T),
    (7, "Recolección del día y recarga de datos", "Ambas", 17, 17, V),
    (7, "Defensa ante la comisión", "Ambas", 17, 17, V),
    (8, "Caché del feed para cumplir RNF-03", "Valentina", 18, 18, A),
    (8, "Agrupamiento con embeddings semánticos", "Lina", 18, 19, B),
    (8, "Recolección diaria automática", "Lina", 18, 19, B),
    (8, "Validación del NLP con anotadores expertos", "Ambas", 18, 20, B),
    (8, "Fecha real de publicación de cada noticia", "Lina", 18, 18, B),
]

TOKEN = os.environ.get("GITHUB_TOKEN") or sys.exit("Falta GITHUB_TOKEN")


def gql(query, **variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        res = json.load(r)
    if res.get("errors"):
        raise RuntimeError(res["errors"][0]["message"])
    return res["data"]


def semana(n):
    return (S1 + timedelta(weeks=n - 1)).isoformat()


def campo_select(proyecto, nombre, opciones):
    d = gql("""mutation($p:ID!,$n:String!,$o:[ProjectV2SingleSelectFieldOptionInput!]!){
      createProjectV2Field(input:{projectId:$p,dataType:SINGLE_SELECT,name:$n,singleSelectOptions:$o}){
        projectV2Field{... on ProjectV2SingleSelectField{id options{id name}}}}}""",
            p=proyecto, n=nombre, o=opciones)["createProjectV2Field"]["projectV2Field"]
    return d["id"], {o["name"]: o["id"] for o in d["options"]}


def campo_fecha(proyecto, nombre):
    return gql("""mutation($p:ID!,$n:String!){createProjectV2Field(input:{projectId:$p,dataType:DATE,name:$n}){
      projectV2Field{... on ProjectV2Field{id}}}}""", p=proyecto, n=nombre)["createProjectV2Field"]["projectV2Field"]["id"]


def poner(proyecto, item, campo, valor):
    gql("""mutation($p:ID!,$i:ID!,$f:ID!,$v:ProjectV2FieldValue!){
      updateProjectV2ItemFieldValue(input:{projectId:$p,itemId:$i,fieldId:$f,value:$v}){projectV2Item{id}}}""",
        p=proyecto, i=item, f=campo, v=valor)


yo = gql("query{viewer{id login}}")["viewer"]
print(f"[+] Conectado como {yo['login']}")
try:
    repo = gql("query($o:String!,$n:String!){repository(owner:$o,name:$n){id}}", o=REPO_OWNER, n=REPO_NAME)["repository"]["id"]
except Exception:
    repo = None
entrada = {"ownerId": yo["id"], "title": TITULO}
if repo:
    entrada["repositoryId"] = repo
pr = gql("mutation($i:CreateProjectV2Input!){createProjectV2(input:$i){projectV2{id number url}}}",
         i=entrada)["createProjectV2"]["projectV2"]
P_ID = pr["id"]
print(f"[+] Proyecto creado: {pr['url']}")
gql("mutation($p:ID!){updateProjectV2(input:{projectId:$p,public:true,shortDescription:\"Backlog de Talos por etapa, responsable y semana (Kanban con límite WIP 2)\"}){projectV2{id}}}", p=P_ID)

# Columnas del tablero: se reemplazan las opciones del campo Status; si GitHub no lo permite,
# se crea un campo "Estado Kanban" y hay que agrupar el tablero por él.
status = gql("""query($p:ID!){node(id:$p){... on ProjectV2{field(name:"Status"){... on ProjectV2SingleSelectField{id}}}}}""",
             p=P_ID)["node"]["field"]["id"]
opciones = [{"name": n, "color": c, "description": d} for n, c, d in ESTADOS]
try:
    d = gql("""mutation($f:ID!,$o:[ProjectV2SingleSelectFieldOptionInput!]!){
      updateProjectV2Field(input:{fieldId:$f,singleSelectOptions:$o}){
        projectV2Field{... on ProjectV2SingleSelectField{id options{id name}}}}}""", f=status, o=opciones)
    F_EST = status
    OP_EST = {o["name"]: o["id"] for o in d["updateProjectV2Field"]["projectV2Field"]["options"]}
    print("[+] Columnas del tablero: " + ", ".join(OP_EST))
except Exception as e:
    print(f"[!] No se pudo cambiar Status ({e}); se crea el campo Estado Kanban")
    F_EST, OP_EST = campo_select(P_ID, "Estado Kanban", opciones)

colores = ["BLUE", "GREEN", "YELLOW", "ORANGE", "RED", "PINK", "PURPLE", "GRAY"]
F_ETA, OP_ETA = campo_select(P_ID, "Etapa", [{"name": n, "color": colores[i], "description": d}
                                             for i, (n, d) in enumerate(ETAPAS)])
F_RES, OP_RES = campo_select(P_ID, "Responsable", [{"name": n, "color": c, "description": ""}
                                                   for n, c in zip(PERSONAS, ["PURPLE", "BLUE", "GRAY"])])
F_INI, F_FIN = campo_fecha(P_ID, "Inicio"), campo_fecha(P_ID, "Término")

for k, (etapa, titulo, resp, s_ini, s_fin, estado) in enumerate(BACKLOG, 1):
    nombre_etapa = ETAPAS[etapa - 1][0]
    cuerpo = (f"Etapa: {nombre_etapa}\nResponsable: {resp}\nSemanas: S{s_ini} a S{s_fin}\n\n"
              "Definition of Done: pruebas ejecutadas, código revisado por la otra integrante y documentación al día.")
    item = gql("""mutation($p:ID!,$t:String!,$b:String!){addProjectV2DraftIssue(input:{projectId:$p,title:$t,body:$b}){
      projectItem{id}}}""", p=P_ID, t=titulo, b=cuerpo)["addProjectV2DraftIssue"]["projectItem"]["id"]
    poner(P_ID, item, F_EST, {"singleSelectOptionId": OP_EST[estado]})
    poner(P_ID, item, F_ETA, {"singleSelectOptionId": OP_ETA[nombre_etapa]})
    poner(P_ID, item, F_RES, {"singleSelectOptionId": OP_RES[resp]})
    poner(P_ID, item, F_INI, {"date": semana(s_ini)})
    poner(P_ID, item, F_FIN, {"date": (date.fromisoformat(semana(s_fin)) + timedelta(days=6)).isoformat()})
    print(f"  [{k}/{len(BACKLOG)}] {estado:<22} {titulo}")
    time.sleep(0.8)   # GitHub limita la cantidad de cambios por minuto

print(f"\n[✓] Tablero listo: {pr['url']}")
