"""Piezas compartidas por todas las paginas: datos en cache, estilo, tarjetas y graficas.
Las cifras salen de metricas.py; aqui solo se muestran."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import chatbot as cb
import metricas as mt

NARANJA, TEXTO = "#FF441F", "#2B2B2B"
GRIS_OSCURO, GRIS, GRIS_CLARO, LINEA = "#4A4A4A", "#9A9A9A", "#C8C8C8", "#EFEFEF"

CSS = """
<style>
.block-container {padding-top: 3.2rem; padding-bottom: 2rem; max-width: 1200px;}
html, body, [class*="css"], p, li {font-size: 16px;}
h1 {font-size: 1.85rem !important; font-weight: 700 !important; color: #2B2B2B; padding: .2rem 0 .3rem 0 !important;}
.marca {display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #E6E6E6;
        padding-bottom: .55rem; margin-bottom: 1.1rem;}
.marca .nombre {font-size: 1rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: #2B2B2B;}
.marca .nombre span {color: #FF441F;}
.marca .rango {font-size: 1rem; color: #4A4A4A;}
.seccion {font-size: .95rem; font-weight: 700; letter-spacing: .09em; text-transform: uppercase; color: #4A4A4A;
          margin: 1.6rem 0 .7rem 0;}
.lead {font-size: 1.1rem; color: #2B2B2B; line-height: 1.5; margin-bottom: .4rem; max-width: 900px;}
.kpi {background: #FFFFFF; border: 1px solid #E6E6E6; border-radius: 12px; padding: 1rem 1.1rem;
      box-shadow: 0 1px 4px rgba(0,0,0,.05); height: 160px;}
.kpi .l {font-size: .95rem; font-weight: 700; letter-spacing: .05em; text-transform: uppercase; color: #4A4A4A;}
.kpi .n {font-size: 2.1rem; font-weight: 700; color: #2B2B2B; line-height: 1.2; margin: .25rem 0;}
.kpi .n.alerta {color: #FF441F;}
.kpi .c {font-size: 1rem; color: #4A4A4A; line-height: 1.35;}
.caja {background: #FFF4F1; border-radius: 12px; padding: 1.1rem 1.2rem; box-shadow: 0 1px 4px rgba(0,0,0,.05);
       height: 175px;}
.caja .t {font-size: 1.05rem; font-weight: 700; color: #2B2B2B; margin-bottom: .35rem;}
.caja .t span {color: #FF441F; margin-right: .4rem;}
.caja .e {font-size: 1rem; color: #2B2B2B; line-height: 1.45;}
.titulo-graf {font-size: 1.05rem; font-weight: 700; color: #2B2B2B;}
.mirar {font-size: 1rem; color: #4A4A4A; margin: .1rem 0 .3rem 0;}
.nota {font-size: 1rem; color: #4A4A4A; border-left: 3px solid #C8C8C8; padding-left: .7rem; margin-top: .8rem;}
[data-testid="stWidgetLabel"] p {font-size: 1rem !important; font-weight: 600;}
.pie {font-size: 1rem; color: #4A4A4A; border-top: 1px solid #E6E6E6; margin-top: 2.2rem; padding-top: .7rem;}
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
    """Paginas de relato: siempre con el limite del 70 %, para que las cifras no cambien."""
    return calcular(mt.UMBRAL_POR_DEFECTO)


def encabezado():
    _, _, _, r = datos_fijos()
    st.markdown(f"<div class='marca'><div class='nombre'><span>|</span> Monitor de disponibilidad de tiendas</div>"
                f"<div class='rango'>Datos: {r['desde']:%d/%m} a {r['hasta']:%d/%m/%Y}</div></div>",
                unsafe_allow_html=True)


def seccion(t):
    st.markdown(f"<div class='seccion'>{t}</div>", unsafe_allow_html=True)


def kpi(etiqueta, numero, contexto, alerta=False):
    st.markdown(f"<div class='kpi'><div class='l'>{etiqueta}</div><div class='n {'alerta' if alerta else ''}'>"
                f"{numero}</div><div class='c'>{contexto}</div></div>", unsafe_allow_html=True)


def fila_kpis(items):
    for col, it in zip(st.columns(len(items), gap="small"), items):
        with col:
            kpi(*it)


def caja(titulo, texto, num=""):
    num = f"<span>{num}</span>" if num else ""
    st.markdown(f"<div class='caja'><div class='t'>{num}{titulo}</div><div class='e'>{texto}</div></div>",
                unsafe_allow_html=True)


def texto(html, clase="mirar"):
    st.markdown(f"<div class='{clase}'>{html}</div>", unsafe_allow_html=True)


def serie_dia(m, dia, desde="00:00", hasta="23:59"):
    """Minutos de un dia; los huecos quedan vacios (la linea se corta, no baja a cero)."""
    d = m[m.dia == pd.Timestamp(dia)].set_index("minuto")
    dia = pd.Timestamp(dia).date()
    return d.reindex(pd.date_range(pd.Timestamp(f"{dia} {desde}"), pd.Timestamp(f"{dia} {hasta}"), freq="1min"))


def _estilo(fig, alto):
    fig.update_layout(height=alto, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.28),
                      plot_bgcolor="white", paper_bgcolor="white", font=dict(size=14, color=TEXTO),
                      separators=",.", hovermode="x unified")
    fig.update_xaxes(tickformat="%H:%M", showgrid=False, linecolor=GRIS_CLARO, title="Hora (Colombia)")
    fig.update_yaxes(gridcolor=LINEA, tickformat=",.0f", zeroline=False, title="Métrica de tiendas visibles")
    return fig


def _lineas(fig, d, nombre):
    fig.add_scatter(x=d.index, y=d.normal, name="Lo normal a esa hora", line=dict(color=GRIS, width=2, dash="dot"))
    fig.add_scatter(x=d.index, y=d.valor, name=nombre, line=dict(color=GRIS_OSCURO, width=2))
    fig.add_scatter(x=d.index, y=d.valor.where(d.en_caida == True), name="Caída", line=dict(color=NARANJA, width=3))


def grafica_caida(m, x, alto=330, comparar=None, margen="2h"):
    ini = (x.inicio - pd.Timedelta(margen)).strftime("%H:%M")
    fin = min(x.fin + pd.Timedelta(margen), x.dia + pd.Timedelta("23h59min")).strftime("%H:%M")
    d = serie_dia(m, x.dia, ini, fin)
    fig = go.Figure()
    fig.add_vrect(x0=x.inicio, x1=x.fin + pd.Timedelta("1min"), fillcolor=NARANJA, opacity=0.06, line_width=0)
    if comparar is not None and pd.notna(comparar):
        c = serie_dia(m, comparar, ini, fin)
        fig.add_scatter(x=d.index, y=c.valor.values, name=mt.fecha(comparar).capitalize(),
                        line=dict(color=GRIS_CLARO, width=2))
    _lineas(fig, d, mt.fecha(x.dia).capitalize())
    return _estilo(fig, alto)


def grafica_tramo(d, alto=300):
    t = d.set_index("minuto").reindex(pd.date_range(d.minuto.min(), d.minuto.max(), freq="1min"))
    fig = go.Figure()
    _lineas(fig, t, "Ese día")
    return _estilo(fig, alto)


def pie():
    st.markdown("<div class='pie'>Prototipo para la prueba técnica Rappi Makers. No es un producto oficial de Rappi."
                "</div>", unsafe_allow_html=True)
