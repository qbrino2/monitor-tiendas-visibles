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

st.title("Chatbot")
comun.texto("Pregunta en lenguaje natural. Cada respuesta incluye la cifra, el periodo y el cálculo usado.", "lead")

ETIQUETAS = {"¿Cuándo?": "¿Cuándo pasó?", "¿Cuánto?": "¿Cuánto cayó?", "¿Por qué?": "¿Por qué es una caída?",
             "¿Y el domingo?": "¿Y frente a otra semana?"}
botones = cb.sugeridas(cs, u)
comun.seccion("Preguntas sugeridas")
for col, (clave, s) in zip(st.columns(len(botones), gap="small"), botones.items()):
    if col.button(ETIQUETAS[clave], help=s["pregunta"], disabled=ocupado, width="stretch"):
        ss.pendiente = {"pregunta": s["pregunta"], "sugerida": clave}
        st.rerun()

caja = st.container(height=280)
with caja:
    if not ss.historial and not ocupado:
        comun.texto("Ejemplo: «¿Cuál fue el valor más bajo del 10/02 entre 3 y 5 p. m.?»")
    for h in ss.historial:
        with st.chat_message("user", avatar=":material/person:"):
            st.write(h["pregunta"])
        with st.chat_message("assistant", avatar=":material/query_stats:"):
            st.write(h["texto"])
            if h.get("aviso"):
                st.caption(h["aviso"])
            if h.get("sql"):
                with st.expander("¿Cómo lo calculé?"):
                    st.code(h["sql"], language="sql")
                    if h.get("tabla"):
                        st.dataframe(pd.DataFrame(h["tabla"]), hide_index=True)
    if ocupado:
        with st.chat_message("user", avatar=":material/person:"):
            st.write(ss.pendiente["pregunta"])

with st.container():
    texto = st.chat_input("Escribe tu pregunta", disabled=ocupado)
if texto and texto.strip() and not ocupado:
    ss.pendiente = {"pregunta": texto.strip(), "sugerida": None}
    st.rerun()

if ss.historial and not ocupado:
    if st.button("Nueva conversación"):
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
