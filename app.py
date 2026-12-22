"""Entrada de la app. Ejecutar con: python -m streamlit run app.py"""
import streamlit as st

import comun

st.set_page_config(page_title="Monitor de disponibilidad de tiendas", layout="wide")
st.markdown(comun.CSS, unsafe_allow_html=True)

paginas = st.navigation([
    st.Page("paginas/problema.py", title="El problema", default=True),
    st.Page("paginas/solucion.py", title="La solución", url_path="solucion"),
    st.Page("paginas/tablero.py", title="Tablero", url_path="tablero"),
    st.Page("paginas/preguntas.py", title="Chatbot", url_path="chatbot"),
])
comun.encabezado()
paginas.run()
comun.pie()
