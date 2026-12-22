import pandas as pd
import streamlit as st

import chatbot as cb
import comun

ss = st.session_state
ss.setdefault("historial", [])
ss.setdefault("pendiente", None)
u, med, m, cs, r = comun.datos()
con = comun.base(u)
ocupado = ss.pendiente is not None

st.title("Pregúntale a los datos")
comun.texto("Escribe tu pregunta como se la harías a una persona. Cada respuesta trae su cifra y cómo se calculó.", "lead")

ETIQUETAS = {"¿Cuándo?": "📅 ¿Cuándo pasó?", "¿Cuánto?": "📉 ¿Cuánto cayó?", "¿Por qué?": "🔎 ¿Por qué es raro?",
             "¿Y el domingo?": "🗓️ ¿Y otra semana?"}
botones = cb.sugeridas(cs, u)
comun.texto("<b>Preguntas rápidas</b> (responden siempre, incluso sin internet):")
for col, (clave, s) in zip(st.columns(len(botones)), botones.items()):
    if col.button(ETIQUETAS[clave], help=s["pregunta"], disabled=ocupado, width="stretch"):
        ss.pendiente = {"pregunta": s["pregunta"], "sugerida": clave}
        st.rerun()

caja = st.container(height=270)
with caja:
    if not ss.historial and not ocupado:
        comun.texto("Por ejemplo: «¿Cuál fue el valor más bajo del 10/02 entre 3 y 5 p. m.?» o "
                    "«¿Qué día estuvo más alto a las 4 p. m.?»")
    for h in ss.historial:
        with st.chat_message("user", avatar="🙋"):
            st.write(h["pregunta"])
        with st.chat_message("assistant", avatar="📊"):
            st.write(h["texto"])
            if h.get("aviso"):
                st.caption(h["aviso"])
            if h.get("sql"):
                with st.expander("¿Cómo lo calculé?"):
                    st.code(h["sql"], language="sql")
                    if h.get("tabla"):
                        st.dataframe(pd.DataFrame(h["tabla"]), hide_index=True)
    if ocupado:
        with st.chat_message("user", avatar="🙋"):
            st.write(ss.pendiente["pregunta"])

with st.container():
    texto = st.chat_input("Ej.: ¿Cuál fue el valor más bajo del 10/02 entre 3 y 5 p. m.?", disabled=ocupado)
if texto and texto.strip() and not ocupado:
    ss.pendiente = {"pregunta": texto.strip(), "sugerida": None}
    st.rerun()

if ss.historial and not ocupado:
    if st.button("Empezar de nuevo"):
        ss.historial = []
        st.rerun()

if ocupado:
    with caja:
        with st.spinner("Consultando los datos..."):
            p = ss.pendiente
            resp = cb.responder(p["pregunta"], ss.historial, con, cs, u, r, sugerida=p["sugerida"])
    ss.historial.append({"pregunta": p["pregunta"], **resp})
    ss.pendiente = None
    st.rerun()
