# Monitor de disponibilidad de tiendas

**App desplegada:** https://monitor-tiendas-visibles-8wd8vfxkzc3jtudu2t6we7.streamlit.app/

Dashboard y chatbot sobre la métrica `synthetic_monitoring_visible_stores` (prueba técnica Rappi Makers 2026).
Detecta cuándo la métrica cae frente a lo normal para esa hora y permite hacer preguntas en lenguaje natural.

**Hallazgo principal:** el martes 10/02, de 3:27 p. m. a 4:38 p. m. (72 minutos), la métrica estuvo por debajo del 70 % de lo normal y llegó al 30 % (4:18 p. m.: 1.658.009 frente a 5.617.095).
Segunda caída: domingo 08/02, de 6:31 p. m. a 6:39 p. m., al 45 % de lo normal y al 50 % de lo que marcó el domingo 01/02.

Prototipo. No es un producto oficial de Rappi.

## Cómo correrlo
```
pip install -r requirements.txt
python -m streamlit run app.py
```
La clave de Gemini va en `.env` (local) o en los *Secrets* de Streamlit Cloud:
```
IA_PROVEEDOR = "gemini"
IA_MODELO = "gemini-3.5-flash-lite"
IA_CLAVE = "..."
```
Sin clave la app funciona igual: las preguntas sugeridas se responden sin IA.

## Páginas
1. **El problema**: la caída del 10/02, con su cifra y una gráfica.
2. **La solución**: cómo funciona en 3 pasos y las caídas detectadas.
3. **Tablero**: indicadores, límite de caída ajustable, gráficas y detalle por minuto.
4. **Chatbot**: preguntas en lenguaje natural y preguntas sugeridas.

## Datos y limpieza
- Fuente: 201 CSV de **una sola fila**. Las 4 primeras columnas son descripción; cada columna siguiente es un momento (una medida cada 10 s).
- `limpieza.py` los pasa a formato largo (momento, valor), los une y quita **1.987 momentos repetidos** (archivos solapados, 0 conflictos). Resultado: **67.141 medidas** en `datos_limpios/visible_stores.csv`.
- Periodo: 01/02/2026 06:11 a 11/02/2026 15:00, hora de Colombia (GMT-5).
- Sin vacíos ni negativos. 6 ceros, todos en el borde de un hueco nocturno.
- **Huecos:** cada noche faltan ~6 h (00:06 a 06:11), unas 62 h en total. Es **falta de datos, no cero**: no se rellena ni entra en promedios. El hueco más largo de día es el 08/02, de 7:00 p. m. a 7:59 p. m.
- Los originales (`datos/`) no están en el repositorio; solo el CSV limpio. Detalle en `SUPUESTOS.md`.

## Supuestos
- **No se conoce la unidad de la métrica** (llega a ~6,2 millones). Se llama "métrica de tiendas visibles", no "número de tiendas".
- Es una sola serie agregada, **sin detalle por tienda ni causa**: dice cuándo y cuánto, no por qué.
- **Lo normal** = mediana del mismo minuto en los otros días (mínimo 3 días).
- **Caída** = por debajo del 70 % de lo normal durante 5+ minutos seguidos, solo cuando lo normal es ≥ 500.000 (no se buscan caídas de madrugada). **El 70 % es una decisión**, ajustable en el Tablero.
- Muestra pequeña: 10 días y medio, con solo 2 domingos.

## Arquitectura
| Archivo | Qué hace |
|---|---|
| `limpieza.py` | Lee los 201 CSV, los pasa a formato largo, quita repetidos y guarda un solo CSV limpio. |
| `metricas.py` | Todas las fórmulas: promedio por minuto, lo normal, caídas, huecos y frases del problema. |
| `chatbot.py` | Base DuckDB en memoria, validación de SQL, `preguntar_ia()` (Gemini), respaldos y memoria. |
| `comun.py` | Estilo, tarjetas, gráficas y datos en caché compartidos por las páginas. |
| `app.py` | Entrada y menú de las 4 páginas. |
| `paginas/` | Una página por archivo. |

### Cómo funciona el chatbot
Pregunta → **Gemini** la traduce a una consulta SQL → **DuckDB** la ejecuta sobre las tablas que calcula `metricas.py` → **Gemini** explica el resultado. Las cifras siempre las calcula el código, no la IA.

- **Seguridad:** una sola consulta `SELECT`, con un máximo de 200 filas, en DuckDB en memoria con `enable_external_access=false`. Se rechaza cualquier escritura ("Borra todos los datos").
- **Privacidad:** a Gemini solo se envían la pregunta, la descripción de las tablas y el resultado agregado. Nunca el archivo.
- **Resiliencia:** máximo 10 s por pregunta. Si un modelo falla o tarda, pasa al siguiente (3.5 Flash-Lite → 3.6 Flash → 3.8 Flash). Si hay cifra pero no explicación, la frase la arma el código. Las preguntas sugeridas responden sin IA. Las respuestas se guardan en `memoria/`.
- Gemini exige un plazo mínimo de 10 s en el servidor; el límite real se controla con un hilo.

## IA usada: qué, cómo y por qué
**Claude Code (Claude Opus 5.5), para construir.** Exploró los datos, encontró y verificó la caída, escribió el código y revisó las cifras por un segundo camino. Yo definí el problema, el límite del 70 %, las reglas de lenguaje y diseño, y revisé cada resultado.

**Gemini 3.5 Flash-Lite, dentro del producto.** Traduce preguntas a SQL y explica resultados. Toda la conexión está en `preguntar_ia()`.

Por qué Gemini en el chatbot (decisión para este prototipo):
1. **Es suficiente para la tarea:** solo traduce y explica; las cifras las pone el código.
2. **Permite validar sin comprar créditos:** tiene nivel gratuito. La API de Claude no; la compra mínima es de 5 USD.
3. **Es fácil de cambiar:** cambiar de proveedor es cambiar una función.

Con honestidad: no es más barato (en precio de lista, Claude Haiku 5.5 cuesta 0,10 / 0,50 USD por millón de tokens de entrada / salida y Gemini 3.5 Flash-Lite 0,30 / 2,50), y no se comparó la calidad de los dos. En el nivel gratuito Google puede usar el contenido para mejorar sus productos; con datos reales se usaría el nivel pago. Flash-Lite se eligió porque en una prueba puntual (20/12/2026) respondió en 3,5 s y los otros dos no respondieron.
