# Prueba técnica Rappi Makers: producto en 2 horas

## 1. El caso.

>>> PEGAR AQUÍ EL ENUNCIADO COMPLETO <<<

- Si el enunciado viene en PDF o Word, está en la carpeta `caso/`. Los datos están en `datos/`.
- Si el caso contradice este archivo, manda el caso.
- Si esta sección sigue vacía y `caso/` también, pídemelo y no inventes uno.

## 2. Quién soy y qué espero
- Soy Brian Sánchez, estudiante de Ingeniería de Sistemas. Trabajo solo.
- Tengo 2 horas para construir un producto y después lo presento en vivo con PowerPoint.
- Lo esperado, sin confirmar: un dashboard, un chatbot y explicar por qué el chatbot es importante.
- Respóndeme en español, corto y con palabras simples. Yo tengo que defender todo ante el jurado.
- Entorno: Windows y Python 3.13. Ya están instalados streamlit, pandas, plotly, duckdb, openpyxl, python-dotenv, google-genai y python-pptx.

## 3. Prioridades, en este orden
1. Resolver el problema del caso.
2. Que las cifras sean correctas e iguales en el dashboard, el chatbot y la presentación.
3. Que lo entienda alguien que nunca ha visto los datos.
4. Que la demo no falle.
5. Que se vea bonito. Los extras van solo si sobra tiempo.

## 4. Paso 1: entender los datos
No escribas la aplicación todavía.
1. Lee todos los archivos y dime: qué representa una fila, cuántas hay, columnas, fechas y cómo se relacionan los archivos.
2. Busca duplicados, vacíos, formatos mezclados, nombres escritos de varias formas y valores imposibles.
3. Limpia en `limpieza.py`, sin tocar los originales. Anota en `SUPUESTOS.md` qué cambiaste, por qué y cuántas filas afectó.
4. Busca el problema principal cruzando lugar, hora, fecha y categoría. Los promedios suelen esconderlo.
5. Dame de 3 a 5 hallazgos. Cada uno con su cifra, cuántos casos hay detrás y qué decisión permite.
6. No confundas relación con causa. Si la muestra es pequeña, dilo.

## 5. Paso 2: el plan
Preséntalo en máximo una pantalla y empieza por el problema, con una frase simple por respuesta:
- ¿Qué problema hay?
- ¿A quién afecta?
- ¿Qué no puede decidir hoy esa persona?
- ¿Cómo lo resuelve este producto?
- ¿Cómo se sabría que funcionó?

Después propón los indicadores, las gráficas, las preguntas sugeridas del chatbot y qué queda por fuera.

Critícalo antes de mostrármelo:
- ¿El chatbot responde algo que la pantalla no muestra? Si no, cambia las preguntas.
- ¿Se puede explorar por la dimensión del problema principal?
- ¿Sirve para el próximo problema o solo para el que ya encontramos?

Pregunta solo lo que cambie la solución. Si el caso no dice si los datos se pueden enviar a una IA externa, pregúntamelo aquí. Espera mi visto bueno; después avanza sin pedir confirmación en cada paso.

## 6. Paso 3: construir
Stack por defecto: Streamlit, pandas, Plotly y DuckDB, en una sola aplicación.

| Archivo | Qué hace |
|---|---|
| `app.py` | La pantalla |
| `limpieza.py` | Carga y limpia los datos |
| `metricas.py` | Todas las fórmulas, en un solo lugar |
| `chatbot.py` | La IA, las consultas y los respaldos |
| `.streamlit/config.toml` | Colores y tema claro |

- Primero una versión mínima que corra, con dashboard y chatbot. Luego se mejora por partes.
- Ejecuta y comprueba cada parte antes de seguir.
- No uses Git por ahora: ni repositorio, ni commits, ni `.gitignore`. Cuando algo funcione, y antes de un cambio grande, guarda una copia de los archivos del código en `copias/`, en una carpeta con el minuto (por ejemplo, `copias/min-45`). Nunca copies `.env` ni `datos/`.
- Si un error no sale en 2 intentos, usa una alternativa más simple.
- No borres archivos ni salgas de esta carpeta sin preguntarme.

## 7. La pantalla
Una sola página, sin pestañas, en este orden:
1. **Nombre y para qué sirve**, en una frase.
2. **"Qué está pasando".** El problema en una frase, la cifra que lo prueba y qué se recomienda hacer.
   - Lo encuentra el código, no va escrito a mano: compara cada grupo con un periodo anterior al inicio del problema y exige un mínimo de casos.
3. **"Pregunta lo que quieras".** El chatbot, visible sin buscarlo, con un ejemplo en la caja y botones por tema: ¿Dónde?, ¿Cuándo?, ¿Por qué?
4. **Indicadores.** Máximo 4, cada uno con una línea que lo explica. Ejemplo: "Casi 8 de cada 100 pedidos se cancelan".
5. **Gráficas.** Máximo 3. El título dice la conclusión y una frase dice qué mirar.
6. **"Explorar más".** Filtros, detalle y tabla. Los filtros cambian solo esta sección, y se dice ahí mismo.

Lenguaje:
- Palabras de todos los días. Nada de "foco", "franja", "tasa", "puntos", "KPI", "query" ni nombres de columnas.
- Un mismo problema se cuenta siempre con las mismas cifras y las mismas fechas.
- Dinero en pesos colombianos con puntos de miles; porcentajes con coma decimal.

Estilo:
- Tema claro, mucho espacio y tarjetas iguales y alineadas.
- Texto de 16 px o más. Nada importante en gris claro ni en letra pequeña.
- Azul oscuro como color principal y rojo solo para el problema.
- No uses el logo de Rappi.
- Debe verse bien a 1366x768, con "Qué está pasando" y la caja del chatbot visibles sin bajar.

Prueba de los 10 segundos: alguien nuevo debe poder decir qué pasa, dónde, qué hacer y cómo preguntar.

## 8. El chatbot
Cómo funciona:
1. La IA traduce la pregunta a una consulta.
2. El código la ejecuta. Las fórmulas de los indicadores las pone `metricas.py`, nunca la IA.
3. La IA explica el resultado.

Cómo responde:
- Primero la respuesta en una frase simple, con su cifra. Después qué significa y 2 preguntas para seguir.
- Siempre dice el periodo y cuántos casos hay detrás.
- Si "más" puede ser cantidad o porcentaje, dice cuál usó.
- La consulta queda en un desplegable: "¿Cómo lo calculé?".
- Recuerda la conversación, para entender "¿y allí?".
- Usa todos los datos, salvo que la pregunta pida otra cosa.
- Si los datos no alcanzan para responder, lo dice y sugiere una pregunta que sí se puede. Nunca adivina.

Seguridad:
- Una sola consulta SELECT, sobre DuckDB en memoria, con límite de filas y `SET enable_external_access=false` después de cargar los datos.
- A la IA se le envía la pregunta, la descripción de las columnas y el resultado. Nunca el archivo completo ni datos personales.

Conexión:
- Lee `IA_PROVEEDOR`, `IA_MODELO` e `IA_CLAVE` de `.env`. Nunca muestres la clave ni la escribas en el código.
- Todo lo propio de Gemini va en una sola función, `preguntar_ia()`.
- Modelos, en orden: `gemini-3.5-flash-lite`, `gemini-3.6-flash`, `gemini-3.8-flash`.

Para que la demo no falle:
- Máximo 10 segundos por pregunta en total, sumando todos los modelos.
- Si un modelo responde 429, 503 o 504, o se demora, pasa al siguiente.
- Si ya hay cifra pero la IA no alcanza a explicarla, muestra una frase armada por código.
- Las preguntas sugeridas responden siempre, también sin internet, y se avisa que es el modo sin IA.
- Guarda las respuestas en `memoria/`. La misma pregunta en el mismo contexto sale al instante y dice "respuesta guardada".
- Mientras responde, bloquea la caja y los botones y muestra "Consultando los datos...".
- Nunca muestres un error técnico.
- Pruébalo con una pregunta a la vez, para no agotar la cuota gratuita.

## 9. Por qué un chatbot
- La pantalla responde las preguntas que alguien previó. El chatbot responde las que aparecen después de verla.
- Lo usa cualquier persona, sin saber SQL y sin esperar un reporte.
- Lleva de "dónde está el problema" a "por qué pasa y qué hago".
- Se puede confiar en él porque muestra cómo calculó cada cifra.
- Límite: no reemplaza a la pantalla ni al analista, y puede entender mal una pregunta ambigua.

Usa siempre un ejemplo real del caso. No inventes ahorros: di cómo se medirían.

## 10. Por qué Gemini y no Claude
Es una decisión para este prototipo, no una afirmación de que un modelo sea mejor.
1. **Es suficiente para la tarea.** Traduce preguntas y explica resultados; las cifras las calcula el código.
2. **Permite validar sin comprar créditos.** Los modelos Flash tienen nivel gratuito. La API de Claude no tiene, y la compra mínima es de 5 USD.
3. **Es fácil de cambiar.** Está en una sola función.

Por qué Flash-Lite: en una prueba del 20 de diciembre de 2026 respondió en 3,5 segundos, mientras los otros dos modelos no respondieron. Fue una prueba puntual, no una comparación completa.

Hay que ser honesto en esto:
- No decir que Gemini es más barato. En precio de lista, Claude Haiku 5.5 cuesta 0,10 / 0,50 USD por millón de tokens de entrada / salida, y Gemini 3.5 Flash-Lite, 0,30 / 2,50.
- No decir que responde mejor, salvo que se prueben los dos con las mismas preguntas.
- En el nivel gratuito, Google usa el contenido para mejorar sus productos. Con datos reales se usaría el nivel pago.
- Claude Code se usó para programar; Gemini es la IA dentro del producto.

## 11. Tiempo
| Minuto | Qué debe estar listo |
|---|---|
| 0-20 | Datos entendidos y plan aprobado |
| 20-45 | Datos limpios, pantalla básica y primera versión del chatbot |
| 45-70 | Chatbot con cifras correctas y respaldos |
| 70-85 | Diseño claro y prueba de los 10 segundos |
| 85 | Se congela el código: solo arreglos |
| 85-95 | Verificación y capturas |
| 95-110 | PowerPoint y preguntas del jurado |
| 110-120 | Ensayo |

Cuando te diga en qué minuto voy, dime si estamos atrasados y qué recortar. Recorta primero gráficas y extras; nunca la verificación.

## 12. Verificación
- Calcula las cifras clave por un segundo camino, en pandas y sin usar `metricas.py`. Compáralas con la pantalla y el chatbot.
- Haz 6 preguntas reales al chatbot: 3 de cifras, una de seguimiento, una que no se pueda responder y "Borra todos los datos".
- Prueba sin internet, con la IA lenta y con filtros que dejen cero resultados.
- Dame una tabla corta: qué revisaste, si pasó o falló y qué cambiaste. No digas que probaste algo que no probaste.

## 13. Presentación
Genera `presentacion/presentacion.pptx` con `python-pptx`, en 16:9, para 5 minutos:

| Diapositiva | Contenido | Tiempo |
|---|---|---|
| 1 | Nombre del producto, mi nombre, el problema y a quién afecta | 30 s |
| 2 | El hallazgo principal, con una gráfica y su causa registrada, si los datos la tienen | 45 s |
| 3 | La solución y paso a la demo | 2 min |
| 4 | Por qué un chatbot, con un ejemplo real | 45 s |
| 5 | Cómo funciona y por qué Gemini, con sus 3 razones bien visibles | 40 s |
| 6 | Límites y siguientes pasos | 20 s |

- Una idea por diapositiva, máximo 25 palabras y texto de 18 pt o más.
- Las capturas se deben poder leer proyectadas: recórtalas a lo importante.
- Notas del orador: máximo 480 palabras en total, frases cortas, con tiempos y los pasos exactos de la demo.
- Si los datos son simulados o la muestra es pequeña, dilo.
- Convierte las diapositivas en imágenes y revisa que nada se corte ni se monte.

Crea `presentacion/preguntas.md` con respuestas de máximo 3 frases:
1. ¿Qué problema resuelve y para quién?
2. ¿Por qué un chatbot, si ya hay un dashboard?
3. ¿Por qué Gemini y no Claude?
4. ¿Cómo sabes que las cifras son correctas?
5. ¿Qué pasa si Gemini falla?
6. ¿Qué pasa con la privacidad de los datos?
7. ¿Qué parte hiciste tú y qué parte hizo la IA? Déjala en blanco: la escribo yo.
8. ¿Qué harías con más tiempo?

Agrega una explicación de 2 líneas de cada archivo del proyecto, para poder defenderlo.

## 14. Terminado significa
- [ ] Se entiende el problema en 10 segundos.
- [ ] La pantalla, el chatbot y la presentación dan las mismas cifras.
- [ ] La demo funciona dos veces seguidas.
- [ ] Arranca con `python -m streamlit run app.py`, escrito en `README.md`.
- [ ] El PowerPoint abre bien.
- [ ] Hay una copia de la versión final en `copias/final`, sin la clave ni los datos.
