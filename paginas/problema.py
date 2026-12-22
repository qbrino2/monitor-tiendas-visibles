import streamlit as st

import comun
import metricas as mt

med, m, cs, r = comun.datos_fijos()
p = r["peor"]

st.title("Cuando las tiendas no se ven, no se vende")
comun.texto("Una tienda está <b>disponible</b> cuando aparece en la app y se le puede pedir. Si deja de aparecer, "
            "el usuario no la encuentra y se va, y la tienda y Rappi pierden ese pedido. Por eso Rappi vigila todo el "
            "tiempo una medida de las tiendas que se ven en la app: la <b>métrica de tiendas visibles</b>.", "lead")

st.header("Qué pasó")
izq, der = st.columns([2, 3], gap="large")
with izq:
    st.markdown(f"""<div class='grande'><div class='n'>{mt.pct(p.peor_porcentaje)}</div>
        <div class='e'>de lo normal. Eso marcó la métrica de tiendas visibles el <b>{mt.fecha(p.dia)}</b>,
        de <b>{mt.hora(p.inicio)} a {mt.hora(p.fin)}</b>: <b>{p.minutos} minutos</b> muy por debajo de lo
        normal para esa hora.</div></div>""", unsafe_allow_html=True)
    st.write("")
    comun.texto(f"A las {mt.hora(p.momento_peor)} marcó {mt.num(p.valor_peor)}, cuando lo normal a esa hora es "
                f"{mt.num(p.normal_peor)}. Fue en plena tarde, la hora en que la métrica suele estar más alta.")
with der:
    st.markdown(f"<div class='titulo-graf'>La línea naranja se hundió y luego volvió de golpe</div>",
                unsafe_allow_html=True)
    comun.texto("Naranja: ese día. Verde punteada: lo normal a esa hora.")
    st.plotly_chart(comun.grafica_caida(m, p, alto=300, margen="1h"), width="stretch")

st.header("Por qué importa")
a, b, c = st.columns(3, gap="medium")
with a:
    comun.tarjeta("", "Busca un restaurante o una tienda y no lo encuentra. Cree que está cerrado.", "Para el usuario", ico="🙋")
with b:
    comun.tarjeta("", "Está abierta, pero nadie la ve. No recibe pedidos.", "Para la tienda", ico="🏪")
with c:
    comun.tarjeta("", "Pierde pedidos y la confianza del usuario, y nadie se entera si no lo mira a tiempo.",
                  "Para Rappi", ico="📉")
