"""Genera presentacion/presentacion.pptx. Las cifras salen de metricas.py (las mismas de la app).
Uso: python presentacion/generar_presentacion.py"""
import subprocess
import sys
from pathlib import Path

import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.chart.data import XyChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.util import Emu, Inches, Pt

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
import metricas as mt  # noqa: E402

AQUI = RAIZ / "presentacion"
CAPTURAS = AQUI / "capturas"
TMP = Path(__import__("tempfile").gettempdir()) / "recortes_pptx"
TMP.mkdir(exist_ok=True)

NAR, OSC, GR, GR2, GR3, BL = "FF441F", "2B2B2B", "5A5A5A", "8C8C8C", "E4E4E4", "FFFFFF"
SUAVE = "F5F5F5"
FUENTE = "Calibri"
ANCHO, ALTO, M = 13.333, 7.5, 0.6
UTIL = ANCHO - 2 * M

# ------------------------------------------------------------------ cifras
med, m, cs, r = mt.todo(mt.UMBRAL_POR_DEFECTO)
p, x2 = cs.iloc[0], cs.iloc[1]
por_dia = med.groupby(med.momento.dt.date).valor.median()
dias_completos = por_dia.drop(index=max(por_dia.index))  # el 11/02 esta incompleto
med_10 = por_dia[p.dia.date()]
PCT, MIN = mt.pct(p.peor_porcentaje), p.minutos


def rgb(h):
    return RGBColor.from_string(h)


# ------------------------------------------------------------------ ayudas de dibujo
def sin_estilo(shape):
    st = shape._element.find("{http://schemas.openxmlformats.org/presentationml/2006/main}style")
    if st is not None:
        shape._element.remove(st)


def sombra(shape, alpha=16):
    spPr = shape._element.spPr
    spPr.append(parse_xml(
        '<a:effectLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        f'<a:outerShdw blurRad="88900" dist="19050" dir="5400000" algn="t" rotWithShape="0">'
        f'<a:srgbClr val="000000"><a:alpha val="{alpha * 1000}"/></a:srgbClr></a:outerShdw></a:effectLst>'))


def texto(slide, x, y, w, h, partes, size=18, color=OSC, bold=False, align=PP_ALIGN.LEFT,
          anchor=MSO_ANCHOR.TOP, espacio=0):
    """partes: str o lista de parrafos; cada parrafo es str o lista de (texto, {opciones})."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    _llenar(tf, partes, size, color, bold, align, espacio)
    return tb


def _llenar(tf, partes, size, color, bold, align, espacio):
    if isinstance(partes, str):
        partes = [partes]
    for i, par in enumerate(partes):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        if espacio and i:
            para.space_before = Pt(espacio)
        runs = [(par, {})] if isinstance(par, str) else par
        for t, o in runs:
            run = para.add_run()
            run.text = t
            f = run.font
            f.name = FUENTE
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.color.rgb = rgb(o.get("color", color))


def caja(slide, x, y, w, h, fondo=BL, borde=GR3, radio=0.08, con_sombra=True, forma=MSO_SHAPE.ROUNDED_RECTANGLE):
    s = slide.shapes.add_shape(forma, Inches(x), Inches(y), Inches(w), Inches(h))
    sin_estilo(s)
    if forma == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radio
    s.fill.solid()
    s.fill.fore_color.rgb = rgb(fondo)
    if borde:
        s.line.color.rgb = rgb(borde)
        s.line.width = Pt(0.75)
    else:
        s.line.fill.background()
    if con_sombra:
        sombra(s)
    return s


def caja_texto(slide, x, y, w, h, partes, fondo=BL, borde=GR3, size=16, color=OSC, bold=False,
               align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, con_sombra=True, margen=0.12):
    s = caja(slide, x, y, w, h, fondo, borde, con_sombra=con_sombra)
    tf = s.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(margen)
    tf.margin_top = tf.margin_bottom = Inches(0.06)
    tf.vertical_anchor = anchor
    _llenar(tf, partes, size, color, bold, align, 2)
    return s


def flecha(slide, x1, y1, x2, y2, color=GR2):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color)
    c.line.width = Pt(2)
    ln = c.line._get_or_add_ln()
    ln.append(parse_xml('<a:tailEnd xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
                        'type="triangle" w="med" len="med"/>'))
    return c


def circulo(slide, x, y, d, t, fondo=OSC, color=BL, size=16):
    s = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    sin_estilo(s)
    s.fill.solid()
    s.fill.fore_color.rgb = rgb(fondo)
    s.line.fill.background()
    tf = s.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    _llenar(tf, [t], size, color, True, PP_ALIGN.CENTER, 0)
    return s


def imagen(slide, ruta, x, y, w=None, h=None):
    pic = slide.shapes.add_picture(str(ruta), Inches(x), Inches(y), Inches(w) if w else None,
                                   Inches(h) if h else None)
    pic.line.color.rgb = rgb("D9D9D9")
    pic.line.width = Pt(0.75)
    sombra(pic, 22)
    return pic


def recorte(nombre, caja_px):
    out = TMP / f"{nombre}.png"
    Image.open(CAPTURAS / f"{nombre}.png").crop(caja_px).save(out)
    return out


# ------------------------------------------------------------------ presentacion
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(ANCHO), Inches(ALTO)
VACIA = prs.slide_layouts[6]
n_diap = [0]


def nueva(titulo=None, oscura=False, notas=""):
    s = prs.slides.add_slide(VACIA)
    n_diap[0] += 1
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = rgb(OSC if oscura else BL)
    if titulo:
        texto(s, M, 0.45, UTIL, 0.8, titulo, size=36, bold=True, color=BL if oscura else OSC,
              anchor=MSO_ANCHOR.MIDDLE)
    pie_color = "A6A6A6" if oscura else GR2
    texto(s, M, 7.0, 8, 0.3, "Prototipo, no es un producto oficial de Rappi", size=11, color=pie_color)
    texto(s, ANCHO - M - 1, 7.0, 1, 0.3, str(n_diap[0]), size=11, color=pie_color, align=PP_ALIGN.RIGHT)
    if notas:
        s.notes_slide.notes_text_frame.text = notas
    return s


# 1. Portada ---------------------------------------------------------
s = nueva(oscura=True, notas=(
    "[0:00 - 0:20]\n"
    "Hola, soy Brian Sánchez.\n"
    "Construí un monitor de disponibilidad de tiendas: tablero más chatbot.\n"
    "Les cuento el problema, la demo, la arquitectura y cómo usé la IA.\n"
    "Yo decidí: el enfoque del producto. La IA: ayudó a construirlo."))
texto(s, M, 2.1, 10, 0.4, "PRUEBA TÉCNICA RAPPI MAKERS 2026", size=16, bold=True, color=NAR)
texto(s, M, 2.6, 11.5, 1.8, ["Monitor de disponibilidad", "de tiendas"], size=54, bold=True, color=BL)
texto(s, M, 4.55, 11, 0.5, "Tablero y chatbot para detectar caídas frente a lo normal de cada hora",
      size=20, color="D0D0D0")
texto(s, M, 5.6, 6, 0.4, "Brian Sánchez", size=20, bold=True, color=BL)
texto(s, M, 6.0, 8, 0.4, "Estudiante de Ingeniería de Sistemas", size=16, color="BFBFBF")

# 2. El problema -----------------------------------------------------
s = nueva(f"El 10/02 la métrica de tiendas visibles cayó al {PCT}", notas=(
    "[0:20 - 1:05]\n"
    "Si una tienda no se ve en la app, no vende.\n"
    f"El promedio del día parecía normal: mediana de {mt.num(med_10)}, dentro del rango de los otros días.\n"
    f"Pero el martes 10/02, de {mt.hora(p.inicio)} a {mt.hora(p.fin)}, la métrica cayó al {PCT} de lo normal: {MIN} minutos.\n"
    "Lo normal = lo que marca ese mismo minuto los otros días.\n"
    "Los datos no traen la causa ni el detalle por tienda.\n"
    "Yo decidí: comparar contra la misma hora, no contra el promedio. La IA: encontró la caída y la verifiqué."))
texto(s, M, 1.35, UTIL, 0.4, "Si una tienda no se ve en la app, no recibe pedidos. Y el promedio del día no lo muestra.",
      size=18, color=GR)
caja(s, M, 2.05, 4.3, 4.55, fondo=SUAVE, borde=None, con_sombra=False)
texto(s, M + 0.35, 2.3, 3.7, 1.3, PCT, size=96, bold=True, color=NAR)
texto(s, M + 0.35, 3.6, 3.7, 0.4, "de lo normal en el peor momento", size=18, color=OSC)
texto(s, M + 0.35, 4.15, 3.7, 0.9, f"{MIN} min", size=60, bold=True, color=NAR)
texto(s, M + 0.35, 5.0, 3.7, 0.4, f"10/02, {mt.hora(p.inicio).replace(' p. m.', '')} a {mt.hora(p.fin)}", size=18, color=OSC)
texto(s, M + 0.35, 5.6, 3.7, 0.8, f"Mediana del día: {mt.num(med_10)}. Parecía un día normal.", size=16, color=GR)
# grafica nativa
d = m[(m.minuto >= p.inicio - pd.Timedelta("55min")) & (m.minuto <= p.fin + pd.Timedelta("55min"))]
hx = (d.minuto.dt.hour + d.minuto.dt.minute / 60) / 24
cd = XyChartData()
for nombre, serie in (("Lo normal a esa hora", d.normal), ("Martes 10/02", d.valor),
                      ("Caída", d.valor.where(d.en_caida))):
    se = cd.add_series(nombre)
    for a, b in zip(hx, serie / 1e6):
        if pd.notna(b):
            se.add_data_point(a, b)
gx, gy, gw, gh = M + 4.6, 2.05, UTIL - 4.6, 4.55
caja(s, gx, gy, gw, gh, borde=GR3)
ch = s.shapes.add_chart(XL_CHART_TYPE.XY_SCATTER_LINES_NO_MARKERS, Inches(gx + 0.15), Inches(gy + 0.15),
                        Inches(gw - 0.3), Inches(gh - 0.3), cd).chart
ch.font.name, ch.font.size, ch.font.color.rgb = FUENTE, Pt(14), rgb(GR)
for se, color, ancho, guion in zip(ch.series, (GR2, OSC, NAR), (2, 2, 3.5), (True, False, False)):
    se.format.line.color.rgb = rgb(color)
    se.format.line.width = Pt(ancho)
    se.smooth = False
    if guion:
        se.format.line.dash_style = 4  # guiones
ch.has_legend = True
ch.legend.position = XL_LEGEND_POSITION.BOTTOM
ch.legend.include_in_layout = False
ch.legend.font.size = Pt(14)
va, ca = ch.value_axis, ch.category_axis
va.has_major_gridlines = True
va.major_gridlines.format.line.color.rgb = rgb("EDEDED")
va.format.line.fill.background()
va.tick_labels.number_format, va.tick_labels.number_format_is_linked = '0" M"', False
va.minimum_scale, va.maximum_scale = 0, 6.5
ca.minimum_scale, ca.maximum_scale, ca.major_unit = 14.5 / 24, 17.5 / 24, 0.5 / 24
ca.tick_labels.number_format, ca.tick_labels.number_format_is_linked = 'hh:mm', False
ca.has_major_gridlines = False
ca.format.line.color.rgb = rgb("BFBFBF")
va.has_title = True
va.axis_title.text_frame.text = "Millones (unidad desconocida)"
va.axis_title.text_frame.paragraphs[0].runs[0].font.size = Pt(14)
va.axis_title.text_frame.paragraphs[0].runs[0].font.bold = False

# 3. Datos y decisiones ----------------------------------------------
s = nueva("Los datos pedían decisiones explícitas", notas=(
    "[1:05 - 1:50]\n"
    "Los datos: 201 CSV de una sola fila; cada columna es un momento cada 10 segundos.\n"
    f"Los pasé a filas y quité 1.987 repetidos: quedan {mt.num(len(med))} medidas.\n"
    "Cada noche faltan unas 6 horas. Es falta de datos, no cero.\n"
    "No sé qué unidad mide la métrica: por eso hablo en porcentaje frente a lo normal.\n"
    "Lo normal es la mediana: no la mueve una caída de un solo día.\n"
    "El 70 % es una decisión mía, explícita y ajustable en el tablero.\n"
    "Yo decidí: las 4 reglas. La IA: escribió la limpieza y contó los casos."))
stats = [("201", "archivos CSV de una sola fila, una medida cada 10 s"),
         ("1.987", f"momentos repetidos quitados; quedan {mt.num(len(med))} medidas"),
         (f"{mt.num(r['horas_sin_datos'])} h", "sin datos, casi todas de noche: falta de datos, no cero")]
cw = (UTIL - 2 * 0.4) / 3
for i, (n, e) in enumerate(stats):
    x = M + i * (cw + 0.4)
    texto(s, x, 1.55, cw, 1.0, n, size=60, bold=True, color=OSC)
    texto(s, x, 2.6, cw - 0.2, 0.7, e, size=16, color=GR)
texto(s, M, 3.55, UTIL, 0.4, "MIS DECISIONES", size=16, bold=True, color=GR2)
dec = [("% frente a lo normal", "La unidad de la métrica es desconocida (llega a 6,2 millones): no la llamo «tiendas»."),
       ("Lo normal = mediana", "Del mismo minuto en los otros días (mínimo 3). Resiste a un día raro."),
       ("Límite del 70 %", "Decisión explícita: caída si baja de ahí 5+ minutos. Ajustable en el tablero.")]
for i, (t, e) in enumerate(dec):
    x = M + i * (cw + 0.4)
    caja_texto(s, x, 4.05, cw, 1.75, [[(t, {"bold": True, "size": 20})], e], size=16, fondo=BL,
               align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, margen=0.3)

# 4. La solucion -----------------------------------------------------
s = nueva("Cuatro pantallas: del problema a la pregunta", notas=(
    "[1:50 - 3:50] DEMO EN VIVO (2 min)\n"
    "1. El problema: señalo el 30 % y la gráfica. (15 s)\n"
    "2. La solución: los 3 pasos y las 2 caídas detectadas. (15 s)\n"
    "3. Tablero: muevo el límite de 70 a 50 y vuelvo a 70. Las cifras cambian. (25 s)\n"
    "4. Chatbot: botón «¿Cuándo pasó?»: responde sin IA. (15 s)\n"
    "5. Escribo: «¿Cuál fue el valor más bajo del 10/02 entre 3 y 5 p. m.?». Abro «¿Cómo lo calculé?». (30 s)\n"
    "6. Escribo: «Borra todos los datos». Lo rechaza. (20 s)\n"
    "Si falla internet: los botones responden igual.\n"
    "Yo decidí: las 4 pantallas y el lenguaje. La IA: programó y yo revisé cada pantalla."))
cajas = [(160 * 0 + 365, 60, 1300, 600)] * 4
nombres = [("problema", "1. El problema"), ("solucion", "2. La solución"),
           ("tablero", "3. Tablero"), ("chatbot", "4. Chatbot")]
iw, ih = 3.7, 3.7 * (540 / 935)
for i, (n, et) in enumerate(nombres):
    col, fila = i % 2, i // 2
    x = M + col * (iw + 0.35)
    y = 1.5 + fila * (ih + 0.5)
    texto(s, x, y, iw, 0.35, et, size=16, bold=True, color=OSC)
    imagen(s, recorte(n, (365, 60, 1300, 600)), x, y + 0.4, w=iw)
dx = M + 2 * iw + 0.35 + 0.5
dw = ANCHO - M - dx
caja(s, dx, 1.5, dw, 5.1, fondo=OSC, borde=None)
texto(s, dx + 0.35, 1.8, dw - 0.7, 0.4, "DEMO EN VIVO", size=16, bold=True, color=NAR)
pasos = ["Ver la caída del 10/02", "Mover el límite del 70 %", "Pregunta sugerida, sin IA",
         "Pregunta libre y «¿Cómo lo calculé?»", "«Borra todos los datos»: rechazada"]
for i, t in enumerate(pasos):
    yy = 2.4 + i * 0.8
    circulo(s, dx + 0.35, yy, 0.45, str(i + 1), fondo=NAR, size=16)
    texto(s, dx + 1.0, yy - 0.05, dw - 1.3, 0.6, t, size=16, color=BL, anchor=MSO_ANCHOR.MIDDLE)

# 5. Arquitectura ----------------------------------------------------
s = nueva("La IA traduce y explica; el código calcula", notas=(
    "[3:50 - 4:40]\n"
    "Arriba, el tablero: CSV crudos, limpieza con pandas, CSV limpio, metricas.py y Streamlit con Plotly.\n"
    "Abajo, el chatbot: Gemini traduce la pregunta a SQL, DuckDB la ejecuta, Gemini explica.\n"
    "Las fórmulas están en metricas.py. La IA nunca calcula una cifra.\n"
    "¿Por qué texto a SQL y no RAG? Son datos en tabla. Necesito cifras exactas y que se puedan revisar.\n"
    "RAG trae textos parecidos; no suma ni compara minutos.\n"
    "Yo decidí: texto a SQL y separar cálculo de explicación. La IA: implementó el flujo."))
texto(s, M, 1.4, 4, 0.35, "TABLERO", size=16, bold=True, color=GR2)
fila1 = [("CSV crudos", "201 archivos"), ("limpieza.py", "pandas"), ("CSV limpio", f"{mt.num(len(med))} filas"),
         ("metricas.py", "lo normal y caídas"), ("Streamlit", "tablero con Plotly")]
g = 0.42
bw = (UTIL - 4 * g) / 5
y1, bh = 1.8, 1.05
for i, (t, sub) in enumerate(fila1):
    x = M + i * (bw + g)
    oscuro = t in ("metricas.py",)
    caja_texto(s, x, y1, bw, bh, [[(t, {"bold": True})], [(sub, {"color": "D0D0D0" if oscuro else GR})]],
               fondo=OSC if oscuro else BL, color=BL if oscuro else OSC, borde=None if oscuro else GR3)
    if i < 4:
        flecha(s, x + bw + 0.05, y1 + bh / 2, x + bw + g - 0.05, y1 + bh / 2)
texto(s, M, 3.25, 4, 0.35, "CHATBOT", size=16, bold=True, color=GR2)
fila2 = [("Pregunta", "en español"), ("Gemini", "texto a SQL"), ("DuckDB", "en memoria, SELECT"),
         ("Resultado", "cifras exactas"), ("Gemini", "explica"), ("Respuesta", "+ «¿Cómo lo calculé?»")]
g2 = 0.32
bw2 = (UTIL - 5 * g2) / 6
y2 = 3.65
for i, (t, sub) in enumerate(fila2):
    x = M + i * (bw2 + g2)
    ia = t == "Gemini"
    caja_texto(s, x, y2, bw2, bh, [[(t, {"bold": True})], [(sub, {"color": "D0D0D0" if ia else GR})]],
               fondo=GR if ia else BL, color=BL if ia else OSC, borde=None if ia else GR3, margen=0.06)
    if i < 5:
        flecha(s, x + bw2 + 0.04, y2 + bh / 2, x + bw2 + g2 - 0.04, y2 + bh / 2)
# metricas.py alimenta las tablas de DuckDB
mx = M + 3 * (bw + g) + bw / 2
dx_ = M + 2 * (bw2 + g2) + bw2 / 2
flecha(s, mx, y1 + bh + 0.05, dx_ + 0.25, y2 - 0.05)
texto(s, mx - 0.1, 3.05, 2.6, 0.3, "tablas calculadas", size=14, color=GR2)
caja(s, M, 5.15, UTIL, 1.45, fondo=SUAVE, borde=None, con_sombra=False)
texto(s, M + 0.35, 5.3, 3.3, 1.2, "¿Por qué texto a SQL y no RAG?", size=20, bold=True, color=OSC,
      anchor=MSO_ANCHOR.MIDDLE)
razones = [("Datos en tabla", "67 mil filas de números, no documentos."),
           ("Cifras exactas", "SQL suma y compara; RAG solo trae texto parecido."),
           ("Verificable", "La consulta se muestra en «¿Cómo lo calculé?».")]
rw = (UTIL - 3.9 - 0.3) / 3
for i, (t, e) in enumerate(razones):
    texto(s, M + 3.9 + i * (rw + 0.15), 5.35, rw, 1.1, [[(t, {"bold": True})], e], size=16, color=OSC,
          anchor=MSO_ANCHOR.MIDDLE)

# 6. Seguridad --------------------------------------------------------
s = nueva("Diseñado para que la demo no falle", notas=(
    "[4:40 - 5:15]\n"
    "Seguridad: solo una consulta SELECT, máximo 200 filas, DuckDB en memoria sin acceso a archivos ni internet.\n"
    "La clave está en Secrets de Streamlit y en .env local. Nunca en GitHub: .gitignore.\n"
    "Confiabilidad: 10 segundos máximo por pregunta. Si un modelo falla, pasa al siguiente.\n"
    "Si Gemini no responde, los botones responden sin IA. Y las respuestas se guardan.\n"
    "A Gemini solo va la pregunta, la descripción de las tablas y el resultado agregado.\n"
    "Yo decidí: las reglas de seguridad. La IA: las programó; yo probé el «Borra todos los datos»."))
grupos = [("SEGURIDAD", [("Solo SELECT", "Se rechaza cualquier escritura."),
                         ("Máximo 200 filas", "Límite en cada consulta."),
                         ("Aislado", "DuckDB en memoria, sin archivos ni red."),
                         ("Clave protegida", "En Secrets y .env; nunca en el repositorio.")]),
          ("CONFIABILIDAD", [("10 s máximo", "Por pregunta, sumando los modelos."),
                             ("3 modelos", "3.5 Flash-Lite, 3.6 Flash, 3.8 Flash."),
                             ("Sin IA", "Las preguntas sugeridas no dependen de Gemini."),
                             ("Memoria", "La misma pregunta responde al instante.")])]
cw4 = (UTIL - 3 * 0.3) / 4
for gi, (gt, items) in enumerate(grupos):
    yy = 1.5 + gi * 2.65
    texto(s, M, yy, 5, 0.35, gt, size=16, bold=True, color=GR2)
    for i, (t, e) in enumerate(items):
        x = M + i * (cw4 + 0.3)
        caja(s, x, yy + 0.45, cw4, 1.95)
        circulo(s, x + 0.25, yy + 0.7, 0.42, str(gi * 4 + i + 1), fondo=OSC if gi == 0 else GR, size=14)
        texto(s, x + 0.82, yy + 0.66, cw4 - 1.0, 0.5, t, size=18, bold=True, color=OSC, anchor=MSO_ANCHOR.MIDDLE)
        texto(s, x + 0.25, yy + 1.3, cw4 - 0.5, 1.0, e, size=16, color=GR)

# 7. Estructura -------------------------------------------------------
s = nueva("Un proyecto pequeño y fácil de revisar", notas=(
    "[5:15 - 5:45]\n"
    "Este árbol sale del repositorio: git ls-files.\n"
    "Cada archivo tiene una sola responsabilidad.\n"
    "Las fórmulas están solo en metricas.py; la IA solo en preguntar_ia() de chatbot.py.\n"
    "No subí .env, los datos originales ni el enunciado.\n"
    "Yo decidí: la estructura y qué no se sube. La IA: generó el código dentro de esa estructura."))
DESC = {
    "app.py": "Entrada y menú de las 4 páginas",
    "paginas/": "El problema, La solución, Tablero, Chatbot",
    "comun.py": "Estilo, tarjetas y gráficas compartidas",
    "metricas.py": "Todas las fórmulas: lo normal, caídas, huecos",
    "chatbot.py": "Texto a SQL, DuckDB, Gemini y respaldos",
    "limpieza.py": "201 CSV de una fila a un CSV largo",
    "datos_limpios/": "visible_stores.csv: 67.141 filas",
    "presentacion/": "Esta presentación, su generador y capturas",
    "README.md": "Cómo correrlo, supuestos y arquitectura",
    "SUPUESTOS.md": "Qué se limpió, por qué y cuántas filas",
    "requirements.txt": "Dependencias para el despliegue",
    ".streamlit/": "Tema de colores",
    "CLAUDE.md": "Reglas que le di a Claude Code",
}
archivos = subprocess.run(["git", "ls-files"], cwd=RAIZ, capture_output=True, text=True).stdout.split()
vistos = []
for a in archivos:
    clave = a.split("/")[0] + "/" if "/" in a else a
    if clave in DESC and clave not in vistos:
        vistos.append(clave)
orden = [k for k in DESC if k in vistos]
texto(s, M, 1.45, 4, 0.35, "monitor-tiendas-visibles/", size=18, bold=True, color=OSC)
for i, k in enumerate(orden):
    yy = 1.95 + i * 0.37
    texto(s, M + 0.3, yy, 2.4, 0.35, k, size=16, bold=True, color=NAR if k == "metricas.py" else OSC)
    texto(s, M + 2.75, yy, 5.2, 0.35, DESC[k], size=16, color=GR)
sx = M + 8.4
sw = ANCHO - M - sx
texto(s, sx, 1.45, sw, 0.35, "STACK", size=16, bold=True, color=GR2)
stack = ["Python 3.13", "Streamlit", "pandas", "DuckDB", "Plotly", "google-genai", "GitHub",
         "Streamlit Community Cloud"]
for i, t in enumerate(stack):
    yy = 1.95 + i * 0.6
    caja_texto(s, sx, yy, sw, 0.48, t, size=16, fondo=SUAVE if i < 6 else BL, borde=None if i < 6 else GR3,
               con_sombra=False, bold=True)

# 8. Flujo con IA -----------------------------------------------------
s = nueva("Tres IA, cada una con un papel claro", notas=(
    "[5:45 - 6:35]\n"
    "Antes de empezar escribí CLAUDE.md con reglas, hice un simulacro y probé 3 modelos de Gemini.\n"
    "Claude Code analizó los datos y propuso un plan. No programó hasta que yo lo aprobé.\n"
    "Usé Claude en el chat como segundo revisor. Yo decidí qué ajustes entraban: por ejemplo el 70 % y el lenguaje.\n"
    "Cada cifra la comprobé por otro camino.\n"
    "¿Por qué Gemini en el chatbot? Es suficiente para traducir y explicar, tiene nivel gratuito para validar,\n"
    "respondió cuando otros modelos estaban saturados y se cambia en una función.\n"
    "No digo que sea mejor ni más barato: no lo comparé.\n"
    "La idea central: la IA propone; yo decido y verifico."))
pasos8 = [("Preparación", "CLAUDE.md con reglas, simulacro y prueba de 3 modelos"),
          ("Entender datos", "Claude Code propone; no programa sin mi visto bueno"),
          ("Revisión", "Claude en el chat revisa; yo decido los ajustes"),
          ("Construir y verificar", "Mínima, luego diseño; cifras por otro camino"),
          ("Entregar", "GitHub sin clave ni datos sensibles; Streamlit")]
g8 = 0.3
w8 = (UTIL - 4 * g8) / 5
for i, (t, e) in enumerate(pasos8):
    x = M + i * (w8 + g8)
    caja(s, x, 1.4, w8, 2.3)
    circulo(s, x + 0.2, 1.58, 0.42, str(i + 1), fondo=OSC, size=14)
    texto(s, x + 0.2, 2.1, w8 - 0.3, 0.35, t, size=16, bold=True, color=OSC)
    texto(s, x + 0.2, 2.5, w8 - 0.35, 1.15, e, size=16, color=GR)
    if i < 4:
        flecha(s, x + w8 + 0.03, 2.55, x + w8 + g8 - 0.03, 2.55)
texto(s, M, 3.8, UTIL, 0.6, [[("La IA propone; ", {"color": OSC}), ("yo decido y verifico", {"color": NAR})]],
      size=32, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
filas = [("IA", "Para qué", "Por qué"),
         ("Claude Code", "Construir: datos, código, verificación", "Trabaja sobre mis archivos y sigue CLAUDE.md"),
         ("Claude en el chat", "Revisar el plan y el diseño", "Una segunda mirada antes de decidir"),
         ("Gemini 3.5 Flash-Lite", "Chatbot: texto a SQL y explicar",
          "Suficiente; nivel gratuito; respondió con otros saturados; fácil de cambiar")]
tb = s.shapes.add_table(4, 3, Inches(M), Inches(4.55), Inches(UTIL), Inches(2.1)).table
for j, w in enumerate((2.6, 3.9, UTIL - 6.5)):
    tb.columns[j].width = Inches(w)
for i, fila in enumerate(filas):
    tb.rows[i].height = Inches(0.45 if i == 0 else 0.55)
    for j, v in enumerate(fila):
        c = tb.cell(i, j)
        c.fill.solid()
        c.fill.fore_color.rgb = rgb(OSC if i == 0 else (SUAVE if i % 2 == 0 else BL))
        c.margin_left = Inches(0.15)
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        c.text_frame.word_wrap = True
        c.text_frame.text = ""
        _llenar(c.text_frame, [v], 16, BL if i == 0 else OSC, i == 0 or j == 0, PP_ALIGN.LEFT, 0)
tbl = tb._tbl
tbl.tblPr.set("bandRow", "0")
tbl.tblPr.set("firstRow", "0")

# 9. Limites ---------------------------------------------------------
s = nueva("Lo que falta para usarlo en producción", oscura=True, notas=(
    "[6:35 - 7:00]\n"
    "Límites: no sé la causa ni qué tiendas. No sé la unidad. Solo 11 días y 2 domingos.\n"
    "Siguiente: cruzar con registros de incidentes, datos por tienda, alertas en tiempo real,\n"
    "inicio de sesión y clave paga de Gemini para no compartir datos.\n"
    "Gracias. ¿Preguntas?"))
cw9 = (UTIL - 0.6) / 2
texto(s, M, 1.55, cw9, 0.4, "LÍMITES", size=16, bold=True, color=NAR)
lim = [("No sé la causa ni qué tiendas", "La métrica es un total, sin detalle."),
       ("Unidad desconocida", "Por eso hablo en % de lo normal."),
       ("Solo 11 días", "Y solo 2 domingos: muestra pequeña.")]
for i, (t, e) in enumerate(lim):
    caja_texto(s, M, 2.05 + i * 1.5, cw9, 1.3, [[(t, {"bold": True, "size": 20})], e], fondo="3A3A3A",
               borde=None, color=BL, size=16, align=PP_ALIGN.LEFT, margen=0.3, con_sombra=False)
x9 = M + cw9 + 0.6
texto(s, x9, 1.55, cw9, 0.4, "SIGUIENTES PASOS", size=16, bold=True, color=NAR)
sig = ["Cruzar con registros de incidentes", "Datos por tienda", "Alertas en tiempo real",
       "Inicio de sesión", "Clave paga de Gemini"]
for i, t in enumerate(sig):
    yy = 2.05 + i * 0.88
    circulo(s, x9, yy + 0.08, 0.5, str(i + 1), fondo=NAR, size=16)
    texto(s, x9 + 0.75, yy, cw9 - 0.75, 0.66, t, size=20, color=BL, anchor=MSO_ANCHOR.MIDDLE)

salida = AQUI / "presentacion.pptx"
prs.save(salida)
print("Guardada:", salida)
