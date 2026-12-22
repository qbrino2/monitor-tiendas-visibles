import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import comun
import metricas as mt

st.session_state.setdefault("umbral", 70)


def _copiar():
    st.session_state.umbral = st.session_state.umbral_control


st.title("Tablero")
comun.texto("Todo lo que muestra la métrica, comparado con lo normal para cada hora.", "lead")

st.slider("¿Desde qué punto llamamos «caída»? (% de lo normal)", 40, 90, step=5,
          value=st.session_state.umbral, key="umbral_control", on_change=_copiar)
u, med, m, cs, r = comun.datos()
comun.texto(f"Hoy está en <b>{st.session_state.umbral} %</b>: si la métrica baja de ahí por {mt.MINUTOS_MINIMOS} "
            f"minutos o más, cuenta como caída. Es una decisión del equipo, no una regla fija. Muévelo y todo el "
            f"tablero y las respuestas del chat se recalculan.")

st.header("Lo más importante")
p = r["peor"]
tarjetas = [
    (f"{r['caidas']}", f"veces la métrica bajó del {st.session_state.umbral} % de lo normal en "
                       f"{mt.num(r['horas_total'] / 24)} días.", False),
    (f"{r['minutos_caida']} min", "en caída en total, sumando todas las caídas.", False),
    (mt.pct(p.peor_porcentaje) if p is not None else "—",
     (f"de lo normal en el peor momento ({p.momento_peor.strftime('%d/%m')}, {mt.hora(p.momento_peor)}): "
      f"{round(p.peor_porcentaje * 100)} de cada 100.") if p is not None else "No hubo caídas con este límite.", False),
    (f"{mt.num(r['horas_sin_datos'])} h", f"sin datos de {mt.num(r['horas_total'])} horas, casi todas de "
                                          f"madrugada. No las contamos como cero.", True),
]
for col, (n, e, verde) in zip(st.columns(4, gap="small"), tarjetas):
    with col:
        comun.tarjeta(n, e)

st.header("Gráficas")
g1, g2 = st.columns(2, gap="large")
if p is not None:
    with g1:
        st.markdown(f"<div class='titulo-graf'>El {mt.fecha(p.dia)} la métrica cayó al {mt.pct(p.peor_porcentaje)} "
                    f"de lo normal durante {p.minutos} minutos</div>", unsafe_allow_html=True)
        comun.texto("Qué mirar: la línea naranja (ese día) se separa de la verde (lo normal) en la zona marcada.")
        st.plotly_chart(comun.grafica_caida(m, p), width="stretch")
    otra = cs[cs.dia_comparado.notna() & (cs.dia != p.dia)]
    if len(otra):
        x = otra.iloc[0]
        with g2:
            st.markdown(f"<div class='titulo-graf'>El {mt.fecha(x.dia)} quedó al "
                        f"{mt.pct(x.porcentaje_vs_mismo_dia_semana)} de lo que marcó el {mt.fecha(x.dia_comparado)}"
                        f"</div>", unsafe_allow_html=True)
            comun.texto("Qué mirar: la línea gris es el mismo día de la semana anterior. Donde la línea se corta, "
                        "no hay datos.")
            st.plotly_chart(comun.grafica_caida(m, x, comparar=x.dia_comparado), width="stretch")

por_dia = m.groupby("dia").en_caida.sum().reset_index()
st.markdown(f"<div class='titulo-graf'>Solo {int((por_dia.en_caida > 0).sum())} de {len(por_dia)} días tuvieron "
            f"caídas</div>", unsafe_allow_html=True)
comun.texto("Qué mirar: las barras naranjas son los días a revisar; los demás días estuvieron dentro de lo normal.")
fig = go.Figure(go.Bar(x=[mt.fecha(d) for d in por_dia.dia], y=por_dia.en_caida,
                       marker_color=[comun.NARANJA if v else comun.VERDE for v in por_dia.en_caida],
                       text=[f"{v} min" if v else "normal" for v in por_dia.en_caida], textposition="outside"))
fig.update_layout(height=280, margin=dict(l=10, r=10, t=25, b=10), plot_bgcolor="white", font=dict(size=15),
                  yaxis_title="minutos en caída")
st.plotly_chart(fig, width="stretch")

st.header("Explorar más")
comun.texto("<b>Estos filtros solo cambian esta sección.</b> Lo de arriba usa todos los datos.")
dias = sorted(m.dia.unique())
f1, f2 = st.columns([1, 2])
dia_sel = f1.selectbox("Día", dias, index=dias.index(p.dia) if p is not None else 0, format_func=mt.fecha)
horas = f2.slider("Horas del día", 0, 24, (12, 20), format="%d h")
d = m[(m.dia == dia_sel) & (m.minuto.dt.hour >= horas[0]) & (m.minuto.dt.hour < horas[1])]
if d.empty:
    st.info("No hay datos para ese día y esas horas (de madrugada suele faltar el dato). Prueba otras horas.")
else:
    st.plotly_chart(comun.grafica_tramo(d), width="stretch")
    tabla = pd.DataFrame({
        "Hora": d.minuto.map(mt.hora),
        "Métrica (promedio del minuto)": d.valor.map(mt.num),
        "Lo normal a esa hora": d.normal.map(lambda v: mt.num(v) if pd.notna(v) else "sin dato"),
        "% de lo normal": d.porcentaje_de_lo_normal.map(lambda v: mt.pct(v, 1) if pd.notna(v) else "sin dato"),
        "¿En caída?": d.en_caida.map({True: "Sí", False: "No"}),
        "Medidas": d.medidas.astype(int),
    })
    st.dataframe(tabla, hide_index=True, width="stretch", height=300)
    comun.texto(f"{len(d)} minutos con datos, {mt.num(d.medidas.sum())} medidas de 10 segundos.")
