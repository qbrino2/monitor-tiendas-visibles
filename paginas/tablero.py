import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import comun
import metricas as mt

st.session_state.setdefault("umbral", 70)


def _copiar():
    st.session_state.umbral = st.session_state.umbral_control


u, med, m, cs, r = comun.datos()
p = r["peor"]

st.title("Tablero")

comun.fila_kpis([
    ("Caídas", f"{r['caidas']}", f"bajo el {st.session_state.umbral} % de lo normal, {mt.MINUTOS_MINIMOS}+ min.",
     r["caidas"] > 0),
    ("Tiempo en caída", f"{r['minutos_caida']} min", "suma de todas las caídas.", False),
    ("Peor momento", mt.pct(p.peor_porcentaje) if p is not None else "—",
     f"de lo normal, {p.momento_peor:%d/%m} a las {mt.hora(p.momento_peor)}" if p is not None else "sin caídas.",
     p is not None),
    ("Sin datos", f"{mt.num(r['horas_sin_datos'])} h", f"de {mt.num(r['horas_total'])} h, sobre todo de madrugada. No cuentan como cero.", False),
])

c1, c2 = st.columns([2, 3], gap="large")
with c1:
    st.slider("Límite de caída (% de lo normal)", 40, 90, step=5, value=st.session_state.umbral,
              key="umbral_control", on_change=_copiar)
with c2:
    comun.texto(f"<br>Límite actual: <b>{st.session_state.umbral} %</b>. Es una decisión del equipo, no un estándar. "
                f"Al moverlo se recalculan el tablero y el chatbot.")

comun.seccion("Caídas")
g1, g2 = st.columns(2, gap="large")
if p is not None:
    with g1:
        comun.texto(f"<span class='titulo-graf'>{p.dia:%d/%m}: {mt.pct(p.peor_porcentaje)} de lo normal durante "
                    f"{p.minutos} min</span>")
        comun.texto("El tramo naranja es la caída; la línea punteada, lo normal para esa hora.")
        st.plotly_chart(comun.grafica_caida(m, p), width="stretch")
    otra = cs[cs.dia_comparado.notna() & (cs.dia != p.dia)]
    if len(otra):
        x = otra.iloc[0]
        with g2:
            comun.texto(f"<span class='titulo-graf'>{x.dia:%d/%m}: {mt.pct(x.porcentaje_vs_mismo_dia_semana)} de lo "
                        f"que marcó el {mt.fecha(x.dia_comparado)}</span>")
            comun.texto("La línea gris clara es el mismo día de la semana anterior. Donde se corta, no hay datos.")
            st.plotly_chart(comun.grafica_caida(m, x, comparar=x.dia_comparado), width="stretch")

por_dia = m.groupby("dia").en_caida.sum().reset_index()
comun.texto(f"<span class='titulo-graf'>Minutos en caída por día: {int((por_dia.en_caida > 0).sum())} de "
            f"{len(por_dia)} días con caídas</span>")
fig = go.Figure(go.Bar(x=[d.strftime("%d/%m") for d in por_dia.dia], y=por_dia.en_caida,
                       marker_color=[comun.NARANJA if v else comun.GRIS_CLARO for v in por_dia.en_caida],
                       text=[f"{v} min" if v else "0" for v in por_dia.en_caida], textposition="outside"))
fig.update_layout(height=260, margin=dict(l=10, r=10, t=25, b=10), plot_bgcolor="white", font=dict(size=14),
                  xaxis_title="Día", yaxis_title="Minutos en caída")
fig.update_yaxes(gridcolor=comun.LINEA, zeroline=False)
st.plotly_chart(fig, width="stretch")

comun.seccion("Detalle por minuto")
comun.texto("Estos filtros solo afectan esta sección.")
dias = sorted(m.dia.unique())
f1, f2 = st.columns([1, 2])
dia_sel = f1.selectbox("Día", dias, index=dias.index(p.dia) if p is not None else 0, format_func=mt.fecha)
horas = f2.slider("Horas", 0, 24, (12, 20), format="%d h")
d = m[(m.dia == dia_sel) & (m.minuto.dt.hour >= horas[0]) & (m.minuto.dt.hour < horas[1])]
if d.empty:
    st.info("No hay datos para ese día y esas horas. De madrugada suele faltar el dato.")
else:
    st.plotly_chart(comun.grafica_tramo(d), width="stretch")
    tabla = pd.DataFrame({
        "Hora": d.minuto.map(mt.hora),
        "Métrica (promedio del minuto)": d.valor.map(mt.num),
        "Lo normal a esa hora": d.normal.map(lambda v: mt.num(v) if pd.notna(v) else "sin dato"),
        "% de lo normal": d.porcentaje_de_lo_normal.map(lambda v: mt.pct(v, 1) if pd.notna(v) else "sin dato"),
        "En caída": d.en_caida.map({True: "Sí", False: "No"}),
        "Medidas": d.medidas.astype(int),
    })
    st.dataframe(tabla, hide_index=True, width="stretch", height=300)
    comun.texto(f"{len(d)} minutos con datos, {mt.num(d.medidas.sum())} medidas de 10 segundos.")

comun.texto("Nota: no se conoce la unidad de la métrica <i>synthetic_monitoring_visible_stores</i> (llega a unos "
            "6,2 millones), por eso se muestra como «métrica de tiendas visibles» y no como número de tiendas. "
            "No hay detalle por tienda.", "nota")
