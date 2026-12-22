"""Pantalla: una sola pagina. Ejecutar con: python -m streamlit run app.py"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import chatbot as cb
import metricas as mt

st.set_page_config(page_title="Monitor de tiendas visibles", layout="wide")

AZUL, GRIS, ROJO, AZUL_CLARO = "#1F3A68", "#9AA5B8", "#C62828", "#6C8EBF"

st.markdown("""
<style>
.block-container {padding-top: 1.2rem; padding-bottom: 2rem; max-width: 1300px;}
html, body, [class*="css"] {font-size: 16px;}
h1 {font-size: 1.9rem !important; margin-bottom: 0 !important; color: #14213D;}
.sub {font-size: 1.05rem; color: #2B3A55; margin-bottom: .6rem;}
.problema {border-left: 6px solid #C62828; background: #FDF1F1; padding: .9rem 1.1rem; border-radius: 8px;}
.problema .t {font-size: 1.15rem; font-weight: 700; color: #8E1B1B; margin-bottom: .35rem;}
.problema p {margin: .25rem 0; font-size: 1rem; color: #14213D;}
.tarjeta {background: #F2F5FA; border-radius: 10px; padding: 1rem 1.1rem; height: 150px;}
.tarjeta .n {font-size: 2rem; font-weight: 700; color: #1F3A68; line-height: 1.1;}
.tarjeta .n.rojo {color: #C62828;}
.tarjeta .e {font-size: 1rem; color: #2B3A55; margin-top: .35rem;}
.seccion {font-size: 1.35rem; font-weight: 700; color: #14213D; margin: 1.4rem 0 .4rem 0;}
.nota {font-size: 1rem; color: #2B3A55;}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------- datos (todo calculado en metricas.py)
@st.cache_data(show_spinner=False)
def calcular(umbral: float):
    return mt.todo(umbral)


@st.cache_resource(show_spinner=False)
def base(umbral: float):
    med, m, cs, _ = calcular(umbral)
    return cb.crear_base(med, m, cs)


ss = st.session_state
ss.setdefault("umbral", 70)
ss.setdefault("historial", [])
ss.setdefault("pendiente", None)
umbral = ss.umbral / 100
med, m, cs, r = calcular(umbral)
con = base(umbral)
ocupado = ss.pendiente is not None

# ---------------------------------------------------------------- 1. nombre
st.title("Monitor de tiendas visibles")
st.markdown(f"<div class='sub'>Muestra cuándo la métrica de tiendas visibles cae frente a lo normal para esa hora "
            f"y deja preguntar por qué. Datos: {mt.fecha(r['desde'])} {mt.hora(r['desde'])} a "
            f"{mt.fecha(r['hasta'])} {mt.hora(r['hasta'])}.</div>", unsafe_allow_html=True)

izq, der = st.columns([5, 6], gap="large")

# ---------------------------------------------------------------- 2. que esta pasando
with izq:
    problema, cifra, accion = mt.frase_problema(r, umbral)
    otras = ""
    if len(cs) > 1:
        x = cs.iloc[1]
        otras = (f"<p>También: {x.dia.strftime('%d/%m')} ({mt.DIAS[x.dia.day_of_week]}) de {mt.hora(x.inicio)} a "
                 f"{mt.hora(x.fin)}, al {mt.pct(x.peor_porcentaje)} de lo normal")
        if pd.notna(x.dia_comparado):
            otras += f" y al {mt.pct(x.porcentaje_vs_mismo_dia_semana)} del {mt.fecha(x.dia_comparado)}"
        otras += ".</p>"
    nota = f"<p>{r['nota_hueco']}</p>" if r["nota_hueco"] else ""
    st.markdown(f"""<div class='problema'><div class='t'>Qué está pasando</div>
        <p><b>{problema}</b></p><p>{cifra}</p>{otras}{nota}<p><b>Qué hacer:</b> {accion}</p></div>""",
                unsafe_allow_html=True)
    st.slider("Límite para llamar «caída» (% de lo normal)", 40, 90, step=5, key="umbral", disabled=ocupado,
              help="Lo normal = lo que marca la métrica ese mismo minuto en los otros días (mediana).")
    st.markdown(f"<div class='nota'>El {ss.umbral} % es una decisión del equipo, no un estándar. Muévelo y toda la "
                f"pantalla y el chat se recalculan. Solo cuentan caídas de {mt.MINUTOS_MINIMOS} minutos o más.</div>",
                unsafe_allow_html=True)

# ---------------------------------------------------------------- 3. chatbot
with der:
    st.markdown("<div class='seccion' style='margin-top:0'>Pregunta lo que quieras</div>", unsafe_allow_html=True)
    caja = st.container(height=300)
    with caja:
        if not ss.historial and not ocupado:
            st.markdown("<div class='nota'>Escribe una pregunta o usa un botón. Ejemplo: "
                        "«¿Cuál fue el valor más bajo del 10/02 entre 3 y 5 p. m.?»</div>", unsafe_allow_html=True)
        for h in ss.historial:
            with st.chat_message("user"):
                st.write(h["pregunta"])
            with st.chat_message("assistant"):
                st.write(h["texto"])
                if h.get("aviso"):
                    st.caption(h["aviso"])
                if h.get("sql"):
                    with st.expander("¿Cómo lo calculé?"):
                        st.code(h["sql"], language="sql")
                        if h.get("tabla"):
                            st.dataframe(pd.DataFrame(h["tabla"]), hide_index=True)
        if ocupado:
            with st.chat_message("user"):
                st.write(ss.pendiente["pregunta"])
    with st.form("preguntar", clear_on_submit=True, border=False):
        c1, c2 = st.columns([5, 1])
        texto = c1.text_input("Tu pregunta", placeholder="Ej.: ¿Cuál fue el valor más bajo del 10/02 entre 3 y 5 p. m.?",
                              label_visibility="collapsed", disabled=ocupado)
        enviar = c2.form_submit_button("Preguntar", disabled=ocupado, width="stretch")
    botones = cb.sugeridas(cs, umbral)
    cols = st.columns(len(botones))
    for col, (clave, s) in zip(cols, botones.items()):
        if col.button(clave, help=s["pregunta"], disabled=ocupado, width="stretch"):
            ss.pendiente = {"pregunta": s["pregunta"], "sugerida": clave}
            st.rerun()
    if enviar and texto.strip():
        ss.pendiente = {"pregunta": texto.strip(), "sugerida": None}
        st.rerun()
    if ocupado:
        with st.spinner("Consultando los datos..."):
            p = ss.pendiente
            resp = cb.responder(p["pregunta"], ss.historial, con, cs, umbral, r, sugerida=p["sugerida"])
        ss.historial.append({"pregunta": p["pregunta"], **resp})
        ss.pendiente = None
        st.rerun()

# ---------------------------------------------------------------- 4. indicadores
st.markdown("<div class='seccion'>Indicadores</div>", unsafe_allow_html=True)
peor = r["peor"]
tarjetas = [
    (f"{r['caidas']}", f"veces la métrica bajó del {ss.umbral} % de lo normal por {mt.MINUTOS_MINIMOS} minutos o más.", True),
    (f"{r['minutos_caida']} min", f"en caída en total, de {mt.num(r['horas_con_datos'])} horas con datos.", False),
    (mt.pct(peor.peor_porcentaje) if peor is not None else "—",
     (f"de lo normal en el peor momento ({peor.momento_peor.strftime('%d/%m')}, {mt.hora(peor.momento_peor)}): "
      f"{round(peor.peor_porcentaje * 100)} de cada 100.") if peor is not None else "No hubo caídas con este límite.", True),
    (f"{mt.num(r['horas_sin_datos'])} h", f"sin datos de {mt.num(r['horas_total'])} (casi todo de noche). "
                                          f"No se cuentan como cero.", False),
]
for col, (n, e, rojo) in zip(st.columns(4), tarjetas):
    col.markdown(f"<div class='tarjeta'><div class='n {'rojo' if rojo else ''}'>{n}</div><div class='e'>{e}</div></div>",
                 unsafe_allow_html=True)


# ---------------------------------------------------------------- 5. graficas
def serie_dia(dia, desde="00:00", hasta="23:59"):
    """Minutos de un dia, con huecos como vacio (la linea se corta, no baja a cero)."""
    d = m[m.dia == pd.Timestamp(dia)].set_index("minuto")
    ini, fin = pd.Timestamp(f"{pd.Timestamp(dia).date()} {desde}"), pd.Timestamp(f"{pd.Timestamp(dia).date()} {hasta}")
    return d.reindex(pd.date_range(ini, fin, freq="1min"))


def grafica_dia(x, desde, hasta, comparar=None):
    d = serie_dia(x.dia, desde, hasta)
    fig = go.Figure()
    fig.add_vrect(x0=x.inicio, x1=x.fin + pd.Timedelta("1min"), fillcolor=ROJO, opacity=0.12, line_width=0,
                  annotation_text="caída", annotation_position="top left", annotation_font_color=ROJO)
    fig.add_scatter(x=d.index, y=d.normal, name="Lo normal a esa hora", line=dict(color=GRIS, width=3, dash="dot"))
    if comparar is not None and pd.notna(comparar):
        c = serie_dia(comparar, desde, hasta)
        fig.add_scatter(x=d.index, y=c.valor.values, name=f"{mt.fecha(comparar)}", line=dict(color=AZUL_CLARO, width=2))
    fig.add_scatter(x=d.index, y=d.valor, name=mt.fecha(x.dia), line=dict(color=AZUL, width=3))
    fig.update_layout(height=330, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.15),
                      plot_bgcolor="white", font=dict(size=15), separators=",.", hovermode="x unified")
    fig.update_xaxes(tickformat="%-I:%M %p", gridcolor="#EEF1F6")
    fig.update_yaxes(gridcolor="#EEF1F6", title=None)
    return fig


st.markdown("<div class='seccion'>Gráficas</div>", unsafe_allow_html=True)
g1, g2 = st.columns(2, gap="large")
if peor is not None:
    with g1:
        st.markdown(f"**El {mt.fecha(peor.dia)} la métrica cayó al {mt.pct(peor.peor_porcentaje)} de lo normal "
                    f"durante {peor.minutos} minutos**")
        st.markdown("<div class='nota'>Mira la línea azul (ese día) frente a la punteada (lo normal a esa hora).</div>",
                    unsafe_allow_html=True)
        ini = (peor.inicio - pd.Timedelta("2h")).strftime("%H:%M")
        fin = min(peor.fin + pd.Timedelta("2h"), peor.dia + pd.Timedelta("23h59min")).strftime("%H:%M")
        st.plotly_chart(grafica_dia(peor, ini, fin), width="stretch")
    segunda = cs[cs.dia_comparado.notna() & (cs.dia != peor.dia)]
    if len(segunda):
        x = segunda.iloc[0]
        with g2:
            st.markdown(f"**El {mt.fecha(x.dia)} quedó al {mt.pct(x.porcentaje_vs_mismo_dia_semana)} de lo que marcó el "
                        f"{mt.fecha(x.dia_comparado)}**")
            st.markdown("<div class='nota'>Compara con el mismo día de la semana anterior (línea azul clara). "
                        "Donde la línea se corta no hay datos.</div>", unsafe_allow_html=True)
            ini = (x.inicio - pd.Timedelta("2h")).strftime("%H:%M")
            fin = min(x.fin + pd.Timedelta("2h"), x.dia + pd.Timedelta("23h59min")).strftime("%H:%M")
            st.plotly_chart(grafica_dia(x, ini, fin, comparar=x.dia_comparado), width="stretch")

por_dia = m.groupby("dia").en_caida.sum().reset_index()
dias_con = int((por_dia.en_caida > 0).sum())
st.markdown(f"**Solo {dias_con} de {len(por_dia)} días tuvieron caídas**")
st.markdown("<div class='nota'>Minutos en caída por día. Las barras rojas son los días a revisar.</div>",
            unsafe_allow_html=True)
fig3 = go.Figure(go.Bar(x=[mt.fecha(d) for d in por_dia.dia], y=por_dia.en_caida,
                        marker_color=[ROJO if v > 0 else GRIS for v in por_dia.en_caida],
                        text=[f"{v} min" if v else "" for v in por_dia.en_caida], textposition="outside"))
fig3.update_layout(height=280, margin=dict(l=10, r=10, t=20, b=10), plot_bgcolor="white", font=dict(size=15),
                   yaxis_title="minutos en caída")
st.plotly_chart(fig3, width="stretch")

# ---------------------------------------------------------------- 6. explorar mas
st.markdown("<div class='seccion'>Explorar más</div>", unsafe_allow_html=True)
st.markdown("<div class='nota'><b>Estos filtros solo cambian esta sección.</b> Lo de arriba usa todos los datos.</div>",
            unsafe_allow_html=True)
dias = sorted(m.dia.unique())
f1, f2 = st.columns([1, 2])
dia_sel = f1.selectbox("Día", dias, index=dias.index(peor.dia) if peor is not None else 0, format_func=mt.fecha)
horas = f2.slider("Horas", 0, 24, (12, 20), format="%d h")
d = m[(m.dia == dia_sel) & (m.minuto.dt.hour >= horas[0]) & (m.minuto.dt.hour < horas[1])]
if d.empty:
    st.info("No hay datos para ese día y esas horas (de noche suele faltar el dato). Prueba otras horas.")
else:
    tramo = d.set_index("minuto").reindex(pd.date_range(d.minuto.min(), d.minuto.max(), freq="1min"))
    fig4 = go.Figure()
    fig4.add_scatter(x=tramo.index, y=tramo.normal, name="Lo normal", line=dict(color=GRIS, width=3, dash="dot"))
    fig4.add_scatter(x=tramo.index, y=tramo.valor, name=mt.fecha(dia_sel), line=dict(color=AZUL, width=3))
    fig4.add_scatter(x=tramo.index, y=tramo.valor.where(tramo.en_caida == True), name="En caída",
                     line=dict(color=ROJO, width=4))
    fig4.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="white", font=dict(size=15),
                       legend=dict(orientation="h", y=-0.2), separators=",.", hovermode="x unified")
    st.plotly_chart(fig4, width="stretch")
    tabla = pd.DataFrame({
        "Hora": d.minuto.map(mt.hora),
        "Métrica (promedio del minuto)": d.valor.map(mt.num),
        "Lo normal a esa hora": d.normal.map(lambda v: mt.num(v) if pd.notna(v) else "sin dato"),
        "% de lo normal": d.porcentaje_de_lo_normal.map(lambda v: mt.pct(v, 1) if pd.notna(v) else "sin dato"),
        "¿En caída?": d.en_caida.map({True: "Sí", False: "No"}),
        "Medidas": d.medidas.astype(int),
    })
    st.dataframe(tabla, hide_index=True, width="stretch", height=300)
    st.caption(f"{len(d)} minutos con datos, {mt.num(d.medidas.sum())} medidas de 10 segundos.")

st.markdown("<div class='nota' style='margin-top:1rem'>Fuente: métrica synthetic_monitoring_visible_stores, una medida "
            "cada 10 segundos. Su unidad no se conoce. Sin detalle por tienda.</div>", unsafe_allow_html=True)
