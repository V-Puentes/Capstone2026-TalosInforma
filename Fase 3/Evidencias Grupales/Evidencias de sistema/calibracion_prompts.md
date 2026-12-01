# Calibración del motor NLP de Talos

| Versión | Fecha | Cambio | Problema que resolvió |
| --- | --- | --- | --- |
| 1 | 19/10/2026 | Un prompt por evento con el extracto de cada noticia (1.000 caracteres) | Prueba de concepto con 3 eventos |
| 2 | 09/11/2026 | Un prompt por noticia, con las seis categorías y el formato JSON en el prompt, y el cuerpo recortado a 1.500 caracteres | Con un análisis por evento, todos los medios mostraban el mismo tono |
| 3 | 01/12/2026 | Esquema Pydantic entregado a Gemini, 5 noticias por solicitud con un análisis numerado por noticia, Gemini 3.5 Flash-Lite como modelo principal y 3.1 Flash-Lite como respaldo, reintento ante respuestas inválidas o incompletas | La cuota gratuita de los modelos Flash (20 solicitudes diarias) no alcanzaba con una solicitud por noticia, Gemini 3.8 Flash respondía con error 503 por saturación y 3.5 Flash-Lite rechazaba la desactivación del razonamiento |

## Validación manual (01/12/2026)

Muestra de 25 noticias (9 de derecha, 7 de centro y 9 de izquierda), etiquetadas a mano sin ver la respuesta del modelo (`etiquetar.py`) y comparadas con `muestra_nlp.py`:

- Coincidencia de tono: 18 de 25 (72 %). En 5 de los 7 desacuerdos el equipo clasificó el titular como Negativo y el modelo como Neutral.
- Diferencia media de subjetividad: 1,9 puntos en la escala de 1 a 10. El modelo asignó un puntaje menor que el equipo en 15 de las 25 noticias.

Conclusión: el modelo tiende a ser más conservador que una lectura humana, tanto en el tono como en la subjetividad. Por eso Talos presenta su análisis como apoyo para la lectura crítica y no como un veredicto.
