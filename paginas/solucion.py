import streamlit as st

import comun
import metricas as mt

med, m, cs, r = comun.datos_fijos()

st.title("Una herramienta que avisa cuándo algo no es normal")
comun.texto("La métrica sube y baja todos los días: de noche está casi en cero y en la tarde llega a su punto más "
            "alto. Por eso mirar el número solo no sirve. La herramienta lo compara con lo que suele pasar a esa "
            "misma hora.", "lead")

st.header("Cómo funciona, en 3 pasos")
a, b, c = st.columns(3, gap="medium")
with a:
    comun.tarjeta("", "Para cada minuto mira cuánto marcó la métrica los otros días a esa misma hora. Eso es "
                      "<b>lo normal</b>.", "1. Compara con lo normal", ico="⚖️")
with b:
    comun.tarjeta("", f"Si la métrica queda por debajo del {mt.pct(mt.UMBRAL_POR_DEFECTO)} de lo normal durante "
                      f"{mt.MINUTOS_MINIMOS} minutos o más, lo marca como <b>caída</b> y dice cuándo empezó y terminó.",
                  "2. Detecta caídas", ico="🚨")
with c:
    comun.tarjeta("", "Cualquier persona escribe una pregunta en sus palabras y recibe la respuesta con su cifra y "
                      "cómo se calculó.", "3. Deja preguntar", ico="💬")

st.header("Lo que encontró")
a, b = st.columns(2, gap="medium")
for col, x in zip((a, b), cs.itertuples()):
    with col:
        extra = ""
        if x.dia_comparado == x.dia_comparado:  # no es vacio
            extra = (f" Frente al {mt.fecha(x.dia_comparado)} a la misma hora, quedó en "
                     f"{mt.pct(x.porcentaje_vs_mismo_dia_semana)}.")
        comun.tarjeta(mt.pct(x.peor_porcentaje),
                      f"de lo normal el {mt.fecha(x.dia)}, de {mt.hora(x.inicio)} a {mt.hora(x.fin)} "
                      f"({x.minutos} minutos).{extra}")
if r["nota_hueco"]:
    st.write("")
    comun.texto(r["nota_hueco"])

st.header("A quién ayuda")
a, b, c = st.columns(3, gap="medium")
with a:
    comun.tarjeta("", "Ve en segundos si una bajada es normal para la hora o hay que actuar ya.",
                  "Al equipo que vigila la operación", ico="👀")
with b:
    comun.tarjeta("", "Sabe cuándo y cuánto duró cada caída, sin pedir un reporte.", "A quien toma decisiones", ico="🧭")
with c:
    comun.tarjeta("", "Hace sus propias preguntas sin saber programar.", "A cualquier persona del equipo", ico="🤝")
