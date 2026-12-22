"""Piezas compartidas por todas las paginas: datos en cache, estilo, tarjetas y graficas.
Las cifras salen de metricas.py; aqui solo se muestran."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import chatbot as cb
import metricas as mt

NARANJA, VERDE, TEXTO, GRIS, SUAVE = "#FF441F", "#1DB954", "#2B2B2B", "#8C8C8C", "#FFF4F1"

CSS = """
<style>
.block-container {padding-top: 2rem; padding-bottom: 2rem; max-width: 1200px;}
html, body, [class*="css"], p, li {font-size: 17px;}
h1 {font-size: 2.3rem !important; font-weight: 800 !important; color: #2B2B2B;}
h2 {font-size: 1.6rem !important; font-weight: 700 !important; color: #2B2B2B;}
.lead {font-size: 1.2rem; color: #2B2B2B; line-height: 1.55; margin-bottom: 1rem;}
.tarjeta {background: #FFF4F1; border-radius: 16px; padding: 1.2rem 1.3rem; box-shadow: 0 2px 10px rgba(0,0,0,.07);
          min-height: 205px;}
.tarjeta .n {font-size: 2.2rem; font-weight: 800; color: #FF441F; line-height: 1.1;}
.tarjeta .n.verde {color: #1DB954;}
.tarjeta .t {font-size: 1.15rem; font-weight: 700; color: #2B2B2B; margin: .3rem 0;}
.tarjeta .e {font-size: 1rem; color: #2B2B2B; margin-top: .4rem; line-height: 1.45;}
.tarjeta .ico {font-size: 2.4rem;}
.grande {background: #FFF4F1; border-radius: 20px; padding: 1.6rem 1.8rem; box-shadow: 0 2px 12px rgba(0,0,0,.08);}
.grande .n {font-size: 4.2rem; font-weight: 800; color: #FF441F; line-height: 1;}
.grande .e {font-size: 1.2rem; color: #2B2B2B; margin-top: .6rem; line-height: 1.5;}
.mirar {font-size: 1rem; color: #2B2B2B; margin: -.2rem 0 .4rem 0;}
.titulo-graf {font-size: 1.15rem; font-weight: 700; color: #2B2B2B; margin-top: .6rem;}
[data-testid="stWidgetLabel"] p {font-size: 1.05rem !important; font-weight: 600;}
.stButton button p {font-size: 1.05rem;}
.pie {font-size: 1rem; color: #2B2B2B; border-top: 1px solid #EEE; margin-top: 2.5rem; padding-top: .8rem;}
</style>
"""


@st.cache_data(show_spinner=False)
def calcular(umbral: float):
    return mt.todo(umbral)


@st.cache_resource(show_spinner=False)
def base(umbral: float):
    med, m, cs, _ = calcular(umbral)
    return cb.crear_base(med, m, cs)


def umbral() -> float:
    st.session_state.setdefault("umbral", 70)
    return st.session_state.umbral / 100


def datos():
    u = umbral()
    med, m, cs, r = calcular(u)
    return u, med, m, cs, r


def datos_fijos():
    """Para las paginas de relato: siempre con el limite del 70 %, para que las cifras no cambien."""
    return calcular(mt.UMBRAL_POR_DEFECTO)


def tarjeta(n, e, titulo="", verde=False, ico=""):
    ico = f"<div class='ico'>{ico}</div>" if ico else ""
    n = f"<div class='n {'verde' if verde else ''}'>{n}</div>" if n else ""
    t = f"<div class='t'>{titulo}</div>" if titulo else ""
    st.markdown(f"<div class='tarjeta'>{ico}{n}{t}<div class='e'>{e}</div></div>", unsafe_allow_html=True)


def texto(html, clase="mirar"):
    st.markdown(f"<div class='{clase}'>{html}</div>", unsafe_allow_html=True)


def serie_dia(m, dia, desde="00:00", hasta="23:59"):
    """Minutos de un dia; los huecos quedan vacios (la linea se corta, no baja a cero)."""
    d = m[m.dia == pd.Timestamp(dia)].set_index("minuto")
    dia = pd.Timestamp(dia).date()
    return d.reindex(pd.date_range(pd.Timestamp(f"{dia} {desde}"), pd.Timestamp(f"{dia} {hasta}"), freq="1min"))


def _estilo(fig, alto):
    fig.update_layout(height=alto, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.18),
                      plot_bgcolor="white", font=dict(size=15, color=TEXTO), separators=",.", hovermode="x unified")
    fig.update_xaxes(tickformat="%H:%M", gridcolor="#F1F1F1")
    fig.update_yaxes(gridcolor="#F1F1F1", title=None, tickformat=",.0f")
    return fig


def grafica_caida(m, x, alto=330, comparar=None, margen="2h"):
    ini = (x.inicio - pd.Timedelta(margen)).strftime("%H:%M")
    fin = min(x.fin + pd.Timedelta(margen), x.dia + pd.Timedelta("23h59min")).strftime("%H:%M")
    d = serie_dia(m, x.dia, ini, fin)
    fig = go.Figure()
    fig.add_vrect(x0=x.inicio, x1=x.fin + pd.Timedelta("1min"), fillcolor=NARANJA, opacity=0.10, line_width=0,
                  annotation_text="caída", annotation_position="top left", annotation_font_color=NARANJA)
    fig.add_scatter(x=d.index, y=d.normal, name="Lo normal a esa hora", line=dict(color=VERDE, width=3, dash="dot"))
    if comparar is not None and pd.notna(comparar):
        c = serie_dia(m, comparar, ini, fin)
        fig.add_scatter(x=d.index, y=c.valor.values, name=mt.fecha(comparar).capitalize(), line=dict(color=GRIS, width=2))
    fig.add_scatter(x=d.index, y=d.valor, name=mt.fecha(x.dia).capitalize(), line=dict(color=NARANJA, width=3))
    return _estilo(fig, alto)


def grafica_tramo(d, alto=300):
    t = d.set_index("minuto").reindex(pd.date_range(d.minuto.min(), d.minuto.max(), freq="1min"))
    fig = go.Figure()
    fig.add_scatter(x=t.index, y=t.normal, name="Lo normal", line=dict(color=VERDE, width=3, dash="dot"))
    fig.add_scatter(x=t.index, y=t.valor, name="Ese día", line=dict(color=TEXTO, width=2))
    fig.add_scatter(x=t.index, y=t.valor.where(t.en_caida == True), name="En caída", line=dict(color=NARANJA, width=4))
    return _estilo(fig, alto)


def pie():
    st.markdown("<div class='pie'>Prototipo para la prueba técnica Rappi Makers. No es un producto oficial de Rappi."
                "</div>", unsafe_allow_html=True)
