import streamlit as st

import comun
import metricas as mt

med, m, cs, r = comun.datos_fijos()

st.title("Cómo lo hice")
comun.texto("Esta página es para el equipo técnico: datos, supuestos, arquitectura y uso de IA.", "lead")

st.header("1. Datos y limpieza")
a, b, c = st.columns(3, gap="medium")
with a:
    comun.tarjeta("201", "archivos CSV de <b>una sola fila</b>: cada columna es un momento, una medida cada 10 s.")
with b:
    comun.tarjeta(mt.num(len(med)), "medidas finales, después de pasarlas a filas (momento, valor) y quitar "
                                    "1.987 repetidas por archivos solapados (0 conflictos).")
with c:
    comun.tarjeta(f"{mt.num(r['horas_sin_datos'])} h", "sin datos, casi todo de 00:06 a 06:11 cada noche. "
                                                       "Es falta de datos: no se rellena con cero.")
st.markdown(f"""
- Periodo: {mt.fecha(r['desde'])} {mt.hora(r['desde'])} a {mt.fecha(r['hasta'])} {mt.hora(r['hasta'])}, hora de Colombia.
- Una sola métrica, `synthetic_monitoring_visible_stores`, **sin detalle por tienda**: dice cuándo y cuánto, no por qué.
- **No sabemos qué unidad mide** (llega a ~6,2 millones). No la llamamos "número de tiendas".
- **Lo normal** = mediana del mismo minuto en los otros días (mínimo 3). **Caída** = debajo del 70 % de lo normal por 5+ minutos, solo cuando lo normal es ≥ 500.000 (no se buscan caídas de madrugada). El 70 % es una decisión, ajustable.
- Muestra pequeña: 10 días y medio, solo 2 domingos.
""")

st.header("2. Cómo funciona el chat")
comun.texto("Pregunta → <b>Gemini</b> la traduce a una consulta SQL → <b>DuckDB</b> la ejecuta sobre las tablas que "
            "calcula <code>metricas.py</code> → <b>Gemini</b> explica el resultado. Las cifras siempre las calcula el código.")
st.markdown("""
- **Seguridad:** solo una consulta `SELECT`, con límite de 200 filas, en DuckDB en memoria y con `enable_external_access=false`. "Borra todos los datos" se rechaza.
- **Privacidad:** a Gemini solo van la pregunta, la descripción de las tablas y el resultado agregado. Nunca el archivo.
- **Para que no falle:** 10 s máximo por pregunta. Si un modelo falla o tarda, pasa al siguiente (3.5 Flash-Lite → 3.6 Flash → 3.8 Flash). Si hay cifra pero no explicación, la frase la arma el código. Los botones responden sin IA. Las respuestas se guardan y se repiten al instante.
""")

st.header("3. Qué IA usé, cómo y por qué")
a, b = st.columns(2, gap="medium")
with a:
    comun.tarjeta("", "Para <b>construir</b>: explorar los datos, encontrar la caída, escribir el código y "
                      "verificar las cifras por un segundo camino. Yo definí el problema, el umbral, las reglas y "
                      "revisé cada resultado.", "Claude Code (Claude Opus 5.5)", ico="🛠️")
with b:
    comun.tarjeta("", "Va <b>dentro del producto</b>: traduce preguntas a SQL y explica resultados. Toda la conexión "
                      "está en una sola función, <code>preguntar_ia()</code>.", "Gemini 3.5 Flash-Lite", ico="💬")
st.subheader("Por qué Gemini en el chat")
a, b, c = st.columns(3, gap="medium")
with a:
    comun.tarjeta("", "Solo traduce y explica; las cifras las pone el código.", "1. Es suficiente para la tarea")
with b:
    comun.tarjeta("", "Tiene nivel gratuito. La API de Claude no; la compra mínima es de 5 USD.",
                  "2. Permite validar sin comprar créditos")
with c:
    comun.tarjeta("", "Cambiar de proveedor es cambiar una función.", "3. Es fácil de cambiar")
st.markdown("""
**Con honestidad:** no es más barato (en precio de lista Claude Haiku 5.5 cuesta menos), y no comparé la calidad de los dos.
En el nivel gratuito Google puede usar el contenido para mejorar sus productos; con datos reales se usaría el nivel pago.
Flash-Lite se eligió porque en una prueba puntual respondió en 3,5 s y los otros dos no respondieron.
""")
