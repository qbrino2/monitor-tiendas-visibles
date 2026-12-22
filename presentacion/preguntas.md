# Preguntas del jurado

**1. ¿Por qué un chatbot, si ya hay un tablero?**
El tablero responde lo que alguien previó; el chatbot responde lo que aparece después de verlo, por ejemplo: «¿cuánto marcó a las 4 p. m. del 10/02 frente al martes anterior?». Lo usa cualquiera sin saber SQL y muestra cómo calculó cada cifra. No reemplaza al tablero ni al analista.

**2. ¿Por qué texto a SQL y no RAG?**
Son 67.141 filas de números, no documentos. RAG recupera textos parecidos, pero no suma, filtra ni compara minutos; SQL da la cifra exacta. Además, la consulta se muestra en «¿Cómo lo calculé?», así que se puede verificar.

**3. ¿Por qué Gemini y no Claude?**
Es una decisión para el prototipo: Gemini es suficiente para traducir y explicar, porque las cifras las calcula el código, y tiene nivel gratuito para validar; la API de Claude pide una compra mínima de 5 USD. Flash-Lite respondió en una prueba puntual cuando los otros dos modelos no respondieron, y cambiar de proveedor es cambiar una función. No digo que sea mejor ni más barato: en precio de lista, Claude Haiku 5.5 cuesta menos.

**4. ¿Cómo sabes que las cifras son correctas?**
Todas salen de una sola fuente, `metricas.py`, y la presentación se genera desde ese mismo código. Comprobé la caída por un segundo camino en pandas: el mínimo del 10/02 entre 3 y 5 p. m. es 1.600.223, igual que lo que dio el chatbot. Revisé que las cifras siguieran iguales después de cada cambio de diseño.

**5. ¿Qué pasa si Gemini falla?**
Cada pregunta tiene máximo 10 s: si un modelo responde 429, 503 o 504, o tarda, pasa al siguiente (3.5 Flash-Lite, 3.6 Flash, 3.8 Flash). Si ya hay cifra pero no explicación, el código arma la frase. Las preguntas sugeridas responden sin IA y las respuestas se guardan.

**6. ¿Cómo proteges la clave y el SQL?**
La clave está en `.env` (local) y en los Secrets de Streamlit; `.env` está en `.gitignore` y revisé que no esté en el repositorio. El SQL debe ser una sola consulta SELECT, con máximo 200 filas, en DuckDB en memoria y con acceso externo bloqueado; «Borra todos los datos» se rechaza. A Gemini solo van la pregunta, la descripción de las tablas y el resultado agregado.

**7. ¿Por qué la mediana para «lo normal»?**
Porque no la mueve un día raro: si se usara el promedio, la propia caída del 10/02 bajaría «lo normal» de los demás días. Se calcula para cada minuto con los otros días, y exige al menos 3.

**8. ¿Por qué el 70 %?**
Es una decisión mía, no un estándar: separa claramente las 2 caídas reales del ruido normal (además se piden 5 minutos seguidos). Por eso se puede mover en el tablero y todo se recalcula. Con datos de incidentes reales se podría calibrar.

**9. ¿Qué hiciste tú y qué hizo la IA?**
_(La escribo yo.)_

**10. ¿Qué harías con más tiempo?**
Cruzaría las caídas con los registros de incidentes para conocer la causa y conseguiría datos por tienda. Agregaría alertas en tiempo real, inicio de sesión y la clave paga de Gemini, para que los datos no se usen para entrenar.

---

## Cada archivo, en 2 líneas
- **`app.py`**: es la entrada de la app. Arma el menú de 4 páginas, el encabezado y el pie.
- **`paginas/`**: una página por archivo (problema, solución, tablero, chatbot). Solo muestran; no calculan.
- **`comun.py`**: estilo, tarjetas y gráficas compartidas. Guarda los datos en caché para que la app sea rápida.
- **`metricas.py`**: todas las fórmulas: promedio por minuto, lo normal (mediana), caídas y huecos. Es la única fuente de cifras.
- **`chatbot.py`**: crea DuckDB en memoria, valida el SQL y llama a Gemini en `preguntar_ia()`. Tiene los respaldos: modelos, frases por código, preguntas sin IA y memoria.
- **`limpieza.py`**: pasa los 201 CSV de una fila a un solo CSV largo. Quita repetidos y no rellena huecos.
- **`datos_limpios/visible_stores.csv`**: las 67.141 medidas limpias. Es lo que usa la app desplegada.
- **`SUPUESTOS.md`**: qué se limpió, por qué y cuántas filas afectó, y los supuestos de la métrica.
- **`README.md`**: cómo correrlo, arquitectura, supuestos y qué IA usé.
- **`requirements.txt`**: las librerías que instala Streamlit Cloud.
- **`.streamlit/config.toml`**: tema claro y colores.
- **`presentacion/generar_presentacion.py`**: genera esta presentación con python-pptx, con las cifras de `metricas.py`.
- **`CLAUDE.md`**: las reglas que le di a Claude Code para trabajar.
