# Talos: Plataforma de Análisis Comparativo de Sesgo Editorial

Proyecto APT de la asignatura Capstone (PTY4614), Ingeniería en Informática, Duoc UC. Sección 004D, Grupo 7. Docente: Claudia Reinoso H.

**Aplicación en línea:** https://capstone2026-talos-informa.vercel.app

**Documentación de la API (Swagger):** https://talos-informa-backend.onrender.com/docs (el plan gratuito de Render suspende el servicio tras un periodo de inactividad, por lo que la primera consulta puede tardar cerca de un minuto)

## Descripción

Cada medio cubre los hechos desde su propia línea editorial y el lector rara vez compara coberturas. Talos es un hub de contingencia nacional que recolecta noticias de 17 medios chilenos, agrupa las coberturas de un mismo hecho y muestra cómo se reparten entre medios de izquierda, centro y derecha, junto con el tono del titular, un puntaje de subjetividad y un resumen con los datos duros de cada noticia. Su objetivo es que el público general compare coberturas y forme su propio juicio.

Talos compara coberturas; no califica si un hecho es verdadero ni recomienda medios. La orientación editorial de cada medio no la calcula el modelo de lenguaje: es una asignación del equipo registrada en `sources.json`, donde cada medio anota la fuente que la respalda (por ejemplo, Elejalde et al., 2018; Figueroa-Bustos, 2025).

Talos no opera como una IA generativa tradicional: no redacta noticias ni genera opiniones. El modelo de lenguaje se usa solo para clasificar, medir y resumir, y así promover el pensamiento crítico del usuario.

### Problemática que resuelve

- Crisis de confianza en los medios de comunicación y deterioro del ecosistema informativo digital.
- Dificultad para identificar a simple vista los sesgos editoriales frente a un mismo hecho.
- Sobrecarga informativa y polarización en redes sociales.
- Baja alfabetización mediática, sobre todo en grupos vulnerables como adultos mayores y adolescentes.

### Usuarios objetivo

- Público general que quiere informarse de forma crítica.
- Docentes e instituciones educativas que enseñan comprensión lectora y reconocimiento de sesgos.
- Periodistas e investigadores que necesitan métricas estructuradas sobre la cobertura de los medios chilenos.

## Tecnologías

| Componente | Tecnologías |
|---|---|
| Pipeline de datos | Python, Requests, BeautifulSoup4 y Trafilatura (extracción), NLTK (preprocesamiento), scikit-learn (TF-IDF y similitud de coseno) |
| Motor NLP | API de Gemini (SDK `google-genai`): 3.5 Flash-Lite como modelo principal y 3.1 Flash-Lite de respaldo, lotes de 5 noticias, temperatura 0, validación con Pydantic y reintentos con Tenacity |
| Base de datos | PostgreSQL 15 con modelos ORM de SQLAlchemy |
| API | FastAPI con documentación Swagger y autenticación JWT para administración |
| Frontend | Next.js, React, Tailwind CSS y Recharts |
| Infraestructura | Docker Compose con base de datos, API, frontend y pipeline; API y base de datos en Render, frontend en Vercel |
| Pruebas | Pytest (14 casos: 3 del pipeline y 11 de integración de la API), prueba de carga con Locust contra Render y validación manual del motor NLP |

## Arquitectura

La solución sigue una arquitectura desacoplada por componentes. El pipeline recolecta las noticias de los medios activos, las limpia, las agrupa por hecho y las envía al motor NLP, que devuelve un análisis validado por cada noticia. Los componentes del pipeline se comunican mediante archivos JSON con esquemas fijos; el script `loader.py` carga el resultado en PostgreSQL omitiendo los duplicados, la API REST en FastAPI expone los eventos, los análisis y las estadísticas, y el frontend en Next.js los consume por HTTP.

```text
                    17 medios nacionales chilenos activos
          (sources.json: 5 de izquierda, 5 de centro y 7 de derecha)
                                      │
                     HTML público, respetando robots.txt
                                      │
                                      ▼
    ┌───────────────── PIPELINE: talos-project/pipeline ─────────────────┐
    │ collector.py      Obtiene las URL de cada medio (selector, todos   │
    │                   los enlaces de la página o feed RSS)             │
    │ extractor.py      BeautifulSoup4, con Trafilatura de respaldo;     │
    │                   descarta textos de menos de 80 palabras          │
    │                   ──▶ raw_news.json                                │
    │ preprocessor.py   Limpieza y stopwords con NLTK                    │
    │ clustering.py     TF-IDF y coseno, enlace promedio, umbral 0,05    │
    │                   ──▶ clustered_news.json                          │
    │ nlp_engine.py     Gemini Flash-Lite, lotes de 5, temperatura 0,    │
    │                   salida validada con Pydantic y reintentos        │
    │                   ──▶ processed_events.json                        │
    └────────────────────────────────────────────────────────────────────┘
                                      │
             loader.py: carga los JSON omitiendo URL duplicadas
                                      │
                                      ▼
           ┌──────────── BASE DE DATOS: PostgreSQL 15 ────────────┐
           │ medios, eventos, noticias,                           │
           │ analisis_noticias, reportes y usuarios_admin         │
           │ (tablas generadas desde los modelos ORM)             │
           └──────────────────────────────────────────────────────┘
                                      │
                               SQLAlchemy (ORM)
                                      │
                                      ▼
           ┌────────────────── API REST: FastAPI ─────────────────┐
           │ GET  /events/feed      GET  /events/{id}             │
           │ GET  /stats/medios     POST /reports                 │
           │ POST /admin/login (JWT)    GET /admin/reports        │
           │ /docs (Swagger)                                      │
           └──────────────────────────────────────────────────────┘
                                      │
                                 HTTP y JSON
                                      │
                                      ▼
           ┌───── FRONTEND: Next.js, Tailwind CSS y Recharts ─────┐
           │ Feed filtrable con BiasBar                           │
           │ Vista comparativa por orientación editorial          │
           │ Estadísticas por medio                               │
           └──────────────────────────────────────────────────────┘
                                      │
                                      ▼
                          Usuario (público general)

      En local: Docker Compose levanta la base, la API y el frontend; el pipeline corre en su contenedor.
        En la nube: API y base de datos en Render, frontend en Vercel.
```

La versión gráfica de este diagrama, el modelo entidad-relación, los diagramas UML y los requisitos no funcionales están en el [Documento de Diseño de Software](Fase%202/Evidencias%20Proyecto/Evidencias%20de%20documentaci%C3%B3n/Documento_Diseno_Software_Talos.docx) y en la carpeta [Evidencias de documentación](Fase%202/Evidencias%20Proyecto/Evidencias%20de%20documentaci%C3%B3n).

## Resultados

La recolección del 3 de diciembre de 2026 reunió 565 noticias de 17 medios y formó 285 eventos: 90 reúnen coberturas de varios medios y 62 de más de una orientación. Los 14 casos de Pytest aprueban. La prueba de carga con Locust contra Render (20 usuarios durante un minuto) no tuvo fallos, con una mediana de 2,8 s en el feed; el percentil 95 alcanzó 35 s por la CPU limitada del plan gratuito, y la mejora prevista es un caché del feed. En la validación manual del 1 de diciembre, con 25 noticias etiquetadas por el equipo, el tono asignado por el modelo coincidió en el 72 % de los casos. Ex-Ante, TVN, The Clinic y La Izquierda Diario están configurados pero inactivos (`"activo": false` en `sources.json`), porque bloquean la descarga o tienen muro de pago.

## Cómo ejecutar en local

Requisitos: Git y Docker Desktop (o Docker con Docker Compose). Para el motor NLP se necesita una clave de la API de Gemini, que se obtiene gratis en Google AI Studio.

1. Clonar el repositorio y entrar a la carpeta del proyecto:

   ```bash
   git clone https://github.com/V-Puentes/Capstone2026-TalosInforma.git
   cd Capstone2026-TalosInforma/talos-project
   ```

2. Crear el archivo de entorno del pipeline y escribir en él la clave `GEMINI_API_KEY` (no se sube al repositorio):

   ```bash
   cp pipeline/.env.example pipeline/.env
   ```

3. Construir las imágenes y levantar la base de datos, la API y el frontend:

   ```bash
   docker compose build
   docker compose build pipeline
   docker compose up -d
   ```

4. Ejecutar el pipeline (recolección, agrupamiento y análisis NLP) y verificar el resultado:

   ```bash
   docker compose run --rm pipeline python main_scraper.py
   docker compose run --rm pipeline python main_clustering.py
   docker compose run --rm pipeline python main_nlp.py
   docker compose run --rm pipeline python verificar_pipeline.py
   ```

5. Cargar los resultados en la base de datos:

   ```bash
   docker compose exec backend python loader.py --reset
   ```

6. Abrir la aplicación en `http://localhost:3000` y la documentación de la API en `http://localhost:8000/docs`.

7. Ejecutar las pruebas. Las de la API usan una base aparte, `talos_test`:

   ```bash
   docker compose exec postgres createdb -U talos_user talos_test
   cd backend
   TEST_DATABASE_URL=postgresql://talos_user:<clave>@localhost:5432/talos_test python -m pytest tests -v
   cd ../pipeline && python -m pytest test_scrapers.py -v
   ```

   `test_scrapers.py` consulta los sitios reales de los medios, por lo que necesita conexión a internet.

Para retirar un medio que deja de poder recolectarse basta con cambiar su `"activo"` a `false` en `pipeline/sources.json` y volver a cargar con `loader.py --reset`; no hay que tocar el código.

En producción, el backend en Render usa las variables `DATABASE_URL`, `SECRET_KEY` y `CORS_ORIGINS` (con la URL del frontend), y el frontend en Vercel usa `NEXT_PUBLIC_API_URL` con la URL del backend, sin barra final.

## Integrantes y roles

| Integrante | Rol | Responsabilidades |
|---|---|---|
| Valentina Puentes Aránguiz | Datos, backend y motor NLP | Modelo de datos en PostgreSQL, API REST en FastAPI, motor NLP con Gemini y contenerización con Docker Compose |
| Cristóbal Sotelo Clavería | Pipeline y frontend | Scrapers de los medios, preprocesamiento y clustering, frontend en Next.js y despliegue en Vercel |

Ambos integrantes comparten la arquitectura, los diagramas UML, las pruebas unitarias y de integración, los informes y la revisión cruzada del código.

## Metodología

El proyecto se gestionó con Kanban a partir de un backlog detallado de más de 30 actividades por fase, consolidado al cierre en un tablero de GitHub Projects con cinco columnas (Backlog, Análisis/Diseño, En Progreso, Pruebas/Validación y Terminado) y un límite WIP de dos tareas por estado activo. El trabajo se organizó en siete etapas que siguen el ciclo crear, implementar y probar, y el avance se controla con siete hitos (H1 a H7) registrados en la Carta Gantt. Una tarea solo pasa a Terminado cuando sus pruebas se ejecutaron, el otro integrante revisó su código y su documentación está actualizada.

## Estructura del repositorio

```text
Capstone2026-TalosInforma/
├── Fase 1/
│   ├── Evidencias Grupales/        Guía 1.5 (definición del proyecto) y formativa 1.4
│   └── Evidencias Individuales/    Autoevaluaciones 1.1 y 1.3 y diarios 1.2 de cada integrante
├── Fase 2/
│   ├── Evidencias Grupales/        Informe de avance 2.4 e informe final 2.6
│   ├── Evidencias Individuales/    Diarios 2.1 y autoevaluaciones 2.2 de cada integrante
│   └── Evidencias Proyecto/        Presentación, Carta Gantt, documentación y evidencias del sistema
├── Fase 3/
│   ├── Evidencias Grupales/        Presentación final, video y evidencias del sistema (calibración, validación del NLP y Locust)
│   └── Evidencias Individuales/    Diarios 3.1 y autoevaluaciones 3.2 de cada integrante
├── herramientas/                   Script que crea el tablero de GitHub Projects
├── prototipo/                     Prototipo navegable del frontend
├── respaldos/                     Respaldo de la base de datos (backup_talos_db.sql)
├── talos-project/
│   ├── pipeline/                   Scrapers, clustering y motor NLP
│   ├── backend/                    API FastAPI, modelos ORM y loader.py
│   ├── frontend/                   Aplicación Next.js
│   └── docker-compose.yml
└── README.md
```

## Referencias

Elejalde, E., Ferres, L., & Herder, E. (2018). On the nature of real and perceived bias in the mainstream media. *PLOS ONE, 13*(3), e0193765. https://doi.org/10.1371/journal.pone.0193765

Figueroa-Bustos, A. (2025). Agenda temática, uso de fuentes y calidad en los medios alternativos El Ciudadano y El Líbero. *Cuadernos.info*, (61), 229–250. https://doi.org/10.7764/cdi.61.87916

Ley N.º 19.132. (1992, 8 de abril). Crea Empresa Televisión Nacional de Chile. Biblioteca del Congreso Nacional de Chile. https://www.bcn.cl/leychile/navegar?idLey=19132
