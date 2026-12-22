import streamlit as st

import comun
import metricas as mt

med, m, cs, r = comun.datos_fijos()
p = r["peor"]

st.title(f"La métrica de tiendas visibles cayó al {mt.pct(p.peor_porcentaje)} de lo normal")
comun.texto(f"{mt.fecha(p.dia).capitalize()}, de {mt.hora(p.inicio)} a {mt.hora(p.fin)}, en plena tarde, cuando la "
            f"métrica suele estar en su punto más alto.", "lead")

comun.seccion("Qué pasó")
izq, der = st.columns([1, 2], gap="large")
with izq:
    comun.kpi("Peor momento", mt.pct(p.peor_porcentaje),
              f"de lo normal a las {mt.hora(p.momento_peor)}: {mt.num(p.valor_peor)} frente a {mt.num(p.normal_peor)}.",
              alerta=True)
    st.write("")
    comun.kpi("Duración", f"{p.minutos} min", f"por debajo del {mt.pct(mt.UMBRAL_POR_DEFECTO)} de lo normal.")
with der:
    comun.texto("<span class='titulo-graf'>La caída, frente a lo normal para esa hora</span>")
    st.plotly_chart(comun.grafica_caida(m, p, alto=320, margen="1h"), width="stretch")

comun.seccion("Por qué importa")
a, b, c = st.columns(3, gap="small")
with a:
    comun.caja("Usuario", "Si una tienda no aparece en la app, no la encuentra y no pide.")
with b:
    comun.caja("Tienda", "Puede estar abierta y aun así no recibir pedidos.")
with c:
    comun.caja("Operación", "Sin comparar con la hora, una caída así se confunde con la curva normal del día.")
