"""Entrada de la app. Ejecutar con: python -m streamlit run app.py"""
import streamlit as st

import comun

st.set_page_config(page_title="Monitor de tiendas visibles", page_icon="🛒", layout="wide")
st.markdown(comun.CSS, unsafe_allow_html=True)

paginas = st.navigation([
    st.Page("paginas/problema.py", title="El problema", icon="🚨", default=True),
    st.Page("paginas/solucion.py", title="La solución", icon="💡", url_path="solucion"),
    st.Page("paginas/tablero.py", title="Tablero", icon="📊", url_path="tablero"),
    st.Page("paginas/preguntas.py", title="Pregúntale a los datos", icon="💬", url_path="preguntas"),
    st.Page("paginas/como.py", title="Cómo lo hice", icon="🛠️", url_path="como"),
])
paginas.run()
comun.pie()
