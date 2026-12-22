import pandas as pd
import streamlit as st

import comun
import metricas as mt

med, m, cs, r = comun.datos_fijos()

st.title("Detectar caídas comparando con lo normal para cada hora")
comun.texto("La métrica cambia mucho durante el día: casi cero de madrugada, máxima en la tarde. "
            "El valor solo no basta; hay que compararlo con la misma hora de otros días.", "lead")

comun.seccion("Cómo funciona")
a, b, c = st.columns(3, gap="small")
with a:
    comun.caja("Compara", "Cada minuto se compara con la mediana de ese mismo minuto en los otros días.", "01")
with b:
    comun.caja("Detecta", f"Marca una caída cuando la métrica queda bajo el {mt.pct(mt.UMBRAL_POR_DEFECTO)} de lo "
                          f"normal durante {mt.MINUTOS_MINIMOS} minutos o más.", "02")
with c:
    comun.caja("Responde", "Un chatbot contesta preguntas en lenguaje natural y muestra cómo calculó cada cifra.", "03")

comun.seccion("Caídas detectadas")
filas = []
for x in cs.itertuples():
    filas.append(("Caída del " + x.dia.strftime("%d/%m"), mt.pct(x.peor_porcentaje),
                  f"de lo normal, {mt.hora(x.inicio)} a {mt.hora(x.fin)} ({x.minutos} min)"
                  + (f". {mt.pct(x.porcentaje_vs_mismo_dia_semana)} frente al {mt.fecha(x.dia_comparado)}."
                     if pd.notna(x.dia_comparado) else "."), True))
filas.append(("Días sin caídas", f"{m.dia.nunique() - len(cs)} de {m.dia.nunique()}", "dentro de lo normal.", False))
comun.fila_kpis(filas)
if r["nota_hueco"]:
    comun.texto(r["nota_hueco"], "nota")

comun.seccion("Para quién")
a, b, c = st.columns(3, gap="small")
with a:
    comun.caja("Equipo de operación", "Sabe en segundos si una bajada es normal para la hora o requiere acción.")
with b:
    comun.caja("Líderes", "Ven cuándo empezó cada caída, cuánto duró y qué tan profunda fue.")
with c:
    comun.caja("Cualquier persona", "Pregunta en sus palabras, sin escribir consultas ni esperar un reporte.")
