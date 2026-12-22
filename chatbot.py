"""Chatbot: la IA traduce la pregunta a SQL, el codigo la ejecuta en DuckDB y la IA explica el resultado.

- Las formulas (lo normal, el porcentaje, las caidas) las calcula metricas.py; la IA solo filtra y agrupa.
- Una sola consulta SELECT, en DuckDB en memoria, con limite de filas y sin acceso externo.
- A Gemini se le envia: la pregunta, la descripcion de las tablas y el resultado (agregado). Nunca el archivo.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb
import pandas as pd

import metricas as mt

RAIZ = Path(__file__).parent
MEMORIA = RAIZ / "memoria"
SEGUNDOS_MAXIMOS = 20  # solo preguntas libres; las sugeridas no usan IA
FILAS_MAXIMAS = 200
_HILOS = ThreadPoolExecutor(max_workers=4)
REGISTRO = logging.getLogger("chatbot")
logging.basicConfig(level=logging.INFO)
MODELOS = ["gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3.8-flash"]

ESQUEMA = """Tablas (DuckDB). Horas en hora de Colombia. Datos del 2026-02-01 06:11 al 2026-02-11 15:00.
La métrica se llama synthetic_monitoring_visible_stores ("métrica de tiendas visibles"); su unidad no se conoce.
Cada noche faltan ~6 horas de datos (00:06 a 06:11): es falta de datos, NO cero.

medidas(momento TIMESTAMP, valor BIGINT): una medida cada 10 segundos.
minutos(minuto TIMESTAMP, dia DATE, dia_semana VARCHAR -- 'lunes'..'domingo', hora_minuto VARCHAR -- 'HH:MM',
        valor DOUBLE -- promedio del minuto, medidas INT -- medidas de 10 s en ese minuto,
        normal DOUBLE -- mediana del mismo minuto en los otros días,
        porcentaje_de_lo_normal DOUBLE -- valor/normal, 0.30 = 30 %,
        en_caida BOOLEAN -- debajo del límite de lo normal por 5+ minutos seguidos)
caidas(dia DATE, inicio TIMESTAMP, fin TIMESTAMP, minutos INT, peor_porcentaje DOUBLE, momento_peor TIMESTAMP,
       valor_peor DOUBLE, normal_peor DOUBLE, dia_comparado DATE -- mismo día de la semana, otra semana,
       valor_mismo_dia_semana DOUBLE, porcentaje_vs_mismo_dia_semana DOUBLE, medidas INT)
huecos(desde TIMESTAMP, hasta TIMESTAMP, minutos INT, nocturno BOOLEAN): tramos sin datos de 5+ minutos.
"""


# ---------------------------------------------------------------- base de datos
def crear_base(med: pd.DataFrame, m: pd.DataFrame, cs: pd.DataFrame) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(":memory:")
    mm = m.assign(dia=m.dia.dt.date, dia_semana=m.minuto.dt.day_of_week.map(dict(enumerate(mt.DIAS))))
    mm = mm[["minuto", "dia", "dia_semana", "hora_minuto", "valor", "medidas", "normal",
             "porcentaje_de_lo_normal", "en_caida"]]
    cc = cs.drop(columns=["valor_15_min_antes", "hueco_despues_desde", "hueco_despues_hasta"], errors="ignore")
    for nombre, df in {"medidas": med, "minutos": mm, "caidas": cc, "huecos": mt.huecos(med)}.items():
        con.register("tmp", df)
        con.execute(f"CREATE TABLE {nombre} AS SELECT * FROM tmp")
        con.unregister("tmp")
    con.execute("SET enable_external_access=false")
    con.execute("SET lock_configuration=true")
    return con


PROHIBIDO = re.compile(r"\b(insert|update|delete|drop|create|alter|attach|detach|copy|pragma|install|load|"
                       r"export|import|call|set|reset|truncate|replace|checkpoint|vacuum|grant)\b|read_|glob\(",
                       re.IGNORECASE)


def consulta_segura(sql: str) -> str | None:
    sql = (sql or "").strip().rstrip(";").strip()
    if not sql or ";" in sql or not re.match(r"(?is)^\s*(select|with)\b", sql) or PROHIBIDO.search(sql):
        return None
    return sql


def ejecutar(con, sql: str) -> pd.DataFrame:
    return con.execute(f"SELECT * FROM ({sql}) AS q LIMIT {FILAS_MAXIMAS}").df()


# ---------------------------------------------------------------- Gemini (todo lo propio aqui)
def _clave() -> str | None:
    try:
        import streamlit as st
        if "IA_CLAVE" in st.secrets:
            return st.secrets["IA_CLAVE"]
    except Exception:
        pass
    try:
        from dotenv import load_dotenv
        load_dotenv(RAIZ / ".env")
    except Exception:
        pass
    return os.getenv("IA_CLAVE")


def preguntar_ia(prompt: str, hasta: float, como_json: bool = False) -> str | None:
    """Prueba los modelos en orden hasta el tiempo limite `hasta` (time.time()). None si ninguno responde."""
    clave = _clave()
    if not clave:
        return None
    try:
        from google import genai
        from google.genai import types
    except Exception:
        return None
    preferido = os.getenv("IA_MODELO")
    modelos = ([preferido] if preferido else []) + [x for x in MODELOS if x != preferido]
    for modelo in modelos:
        resto = hasta - time.time()
        if resto < 1:
            return None
        inicio = time.time()
        try:
            # Gemini pide un plazo minimo de 10 s en el servidor; el limite real lo controla este hilo.
            cliente = genai.Client(api_key=clave, http_options=types.HttpOptions(
                timeout=30000, retry_options=types.HttpRetryOptions(attempts=1)))
            cfg = types.GenerateContentConfig(temperature=0,
                                              response_mime_type="application/json" if como_json else None)
            tarea = _HILOS.submit(cliente.models.generate_content, model=modelo, contents=prompt, config=cfg)
            r = tarea.result(timeout=resto)
            if r.text:
                REGISTRO.info("Gemini %s respondió en %.1f s", modelo, time.time() - inicio)
                return r.text
        except Exception as e:  # 429, 503, 504, demora o cualquier otro: pasa al siguiente modelo
            motivo = "tiempo agotado" if isinstance(e, TimeoutError) else f"{getattr(e, 'code', '')} {type(e).__name__}"
            REGISTRO.warning("Gemini %s falló tras %.1f s: %s", modelo, time.time() - inicio, motivo.strip())
            continue
    return None


# ---------------------------------------------------------------- preguntas sugeridas (sin IA)
def sugeridas(cs: pd.DataFrame, umbral: float) -> dict[str, dict]:
    """Botones: responden siempre, calculados por codigo."""
    peor = cs.iloc[0] if len(cs) else None
    hm = peor.momento_peor.strftime("%H:%M") if peor is not None else "16:18"
    return {
        "¿Cuándo?": {"pregunta": "¿Cuándo hubo caídas y cuánto duraron?",
                     "sql": "SELECT dia, inicio, fin, minutos, peor_porcentaje, medidas FROM caidas ORDER BY inicio"},
        "¿Cuánto?": {"pregunta": "¿Cuánto cayó la peor caída frente a lo normal?",
                     "sql": "SELECT dia, inicio, fin, minutos, momento_peor, valor_peor, normal_peor, peor_porcentaje, "
                            "medidas FROM caidas ORDER BY peor_porcentaje LIMIT 1"},
        "¿Por qué?": {"pregunta": f"¿Por qué decimos que es una caída y no la curva normal del día?",
                      "sql": f"SELECT dia, dia_semana, valor, medidas FROM minutos WHERE hora_minuto = '{hm}' ORDER BY dia"},
        "¿Y el domingo?": {"pregunta": "¿Cómo se compara cada caída con el mismo día de otra semana?",
                           "sql": "SELECT dia, momento_peor, valor_peor, normal_peor, peor_porcentaje, dia_comparado, "
                                  "valor_mismo_dia_semana, porcentaje_vs_mismo_dia_semana, minutos FROM caidas ORDER BY inicio"},
    }


def texto_sugerida(clave: str, df: pd.DataFrame, umbral: float, r: dict) -> str:
    periodo = f"Periodo: {mt.fecha(r['desde'])} a {mt.fecha(r['hasta'])}."
    if df.empty:
        return (f"No hay caídas por debajo del {mt.pct(umbral)} de lo normal con este límite. "
                f"Prueba subir el límite. {periodo}")
    if clave == "¿Cuándo?":
        partes = [f"el {mt.fecha(x.dia)} de {mt.hora(x.inicio)} a {mt.hora(x.fin)} ({x.minutos} min, llegó al "
                  f"{mt.pct(x.peor_porcentaje)} de lo normal)" for x in df.itertuples()]
        return (f"Hubo {len(df)} caída(s) por debajo del {mt.pct(umbral)} de lo normal: " + "; ".join(partes) + ". "
                f"{periodo} Detrás hay {mt.num(df.medidas.sum())} medidas de 10 segundos.")
    if clave == "¿Cuánto?":
        x = df.iloc[0]
        return (f"La peor caída bajó al {mt.pct(x.peor_porcentaje)} de lo normal: a las {mt.hora(x.momento_peor)} del "
                f"{mt.fecha(x.dia)} la métrica marcó {mt.num(x.valor_peor)} y lo normal a esa hora es "
                f"{mt.num(x.normal_peor)}. Duró {x.minutos} minutos ({mt.hora(x.inicio)} a {mt.hora(x.fin)}), "
                f"{mt.num(x.medidas)} medidas. Uso porcentaje frente a lo normal, no cantidad. {periodo}")
    if clave == "¿Por qué?":
        peor = r["peor"]
        hoy = df[pd.to_datetime(df.dia) == peor.dia]
        otros = df[pd.to_datetime(df.dia) != peor.dia]
        return (f"Porque a la misma hora ({mt.hora(peor.momento_peor)}) los otros {len(otros)} días la métrica estuvo "
                f"entre {mt.num(otros.valor.min())} y {mt.num(otros.valor.max())}, y el {mt.fecha(peor.dia)} marcó "
                f"{mt.num(hoy.valor.iloc[0]) if len(hoy) else 's/d'}. No es la curva del día: es una bajada fuera de lo "
                f"normal. Los datos no dicen la causa (no hay detalle por tienda ni motivo). {periodo}")
    if clave == "¿Y el domingo?":
        partes = []
        for x in df.itertuples():
            t = (f"el {mt.fecha(x.dia)} a las {mt.hora(x.momento_peor)} marcó {mt.num(x.valor_peor)}: "
                 f"{mt.pct(x.peor_porcentaje)} de lo normal de todos los días")
            if pd.notna(x.dia_comparado):
                t += (f" y {mt.pct(x.porcentaje_vs_mismo_dia_semana)} de lo que marcó el {mt.fecha(x.dia_comparado)} "
                      f"a la misma hora ({mt.num(x.valor_mismo_dia_semana)})")
            partes.append(t)
        texto = "Comparado con el mismo día de otra semana: " + "; ".join(partes) + "."
        dom = r.get("nota_hueco")
        if dom:
            texto += f" {dom}"
        return texto + f" {periodo}"
    return ""


# ---------------------------------------------------------------- flujo principal
def _llave(pregunta: str, historial: list, umbral: float) -> str:
    contexto = json.dumps([h["pregunta"] for h in historial[-2:]], ensure_ascii=False)
    base = f"{pregunta.strip().lower()}|{contexto}|{umbral:.2f}"
    return hashlib.sha256(base.encode()).hexdigest()[:20]


def _leer_memoria(llave):
    f = MEMORIA / f"{llave}.json"
    if f.exists():
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            return None
    return None


def _guardar_memoria(llave, resp):
    try:
        MEMORIA.mkdir(exist_ok=True)
        (MEMORIA / f"{llave}.json").write_text(json.dumps(resp, ensure_ascii=False, default=str), encoding="utf-8")
    except Exception:
        pass


def _tabla_texto(df: pd.DataFrame, n: int = 30) -> str:
    d = df.head(n).copy()
    for c in d.columns:
        if pd.api.types.is_float_dtype(d[c]):
            d[c] = d[c].round(4)
    return d.to_csv(index=False)


def _valor(c, v):
    if isinstance(v, pd.Timestamp):
        return f"{v:%d/%m} a las {mt.hora(v)}"
    if isinstance(v, (int, float)) and not isinstance(v, bool) and pd.notna(v):
        return mt.pct(v, 1) if "porcentaje" in c else mt.num(v)
    return str(v)


def _frase_codigo(df: pd.DataFrame) -> str:
    """Resumen natural del resultado cuando la IA no alcanza a explicarlo."""
    if df.empty:
        return "No encontré datos para esa pregunta. Prueba con otro día u otra hora."
    fila = df.iloc[0]
    partes = [f"{c.replace('_', ' ')} {_valor(c, v)}" for c, v in list(fila.items())[:5]]
    if len(df) == 1:
        return "Según los datos: " + ", ".join(partes) + ". El detalle está en «¿Cómo lo calculé?»."
    return (f"Encontré {len(df)} resultados. El primero: " + ", ".join(partes) +
            ". Todos están en «¿Cómo lo calculé?».")


def responder(pregunta: str, historial: list, con, cs: pd.DataFrame, umbral: float, r: dict,
              sugerida: str | None = None) -> dict:
    """Devuelve {texto, sql, tabla, modo, aviso}. Nunca lanza errores tecnicos."""
    try:
        if sugerida:
            s = sugeridas(cs, umbral)[sugerida]
            df = ejecutar(con, s["sql"])
            return {"texto": texto_sugerida(sugerida, df, umbral, r), "sql": s["sql"],
                    "tabla": df.to_dict("records"), "modo": "codigo",
                    "aviso": "Pregunta sugerida: respuesta calculada por código, sin IA."}

        llave = _llave(pregunta, historial, umbral)
        guardada = _leer_memoria(llave)
        if guardada:
            guardada["aviso"] = "Respuesta guardada."
            guardada["modo"] = "guardada"
            return guardada

        hasta = time.time() + SEGUNDOS_MAXIMOS
        previas = "\n".join(f"- {h['pregunta']} -> {h.get('sql', '')}" for h in historial[-3:]) or "(ninguna)"
        p1 = (f"{ESQUEMA}\nLímite de caída actual: {mt.pct(umbral)} de lo normal.\n"
              f"Conversación previa (para entender 'y allí', 'ese día'):\n{previas}\n\n"
              f"Pregunta: {pregunta}\n\n"
              "Escribe UNA consulta SELECT de DuckDB que responda. Usa todos los datos salvo que la pregunta pida "
              "otra cosa. Cuando agregues, incluye count(*) o sum(medidas) AS medidas para decir cuántos casos hay "
              "detrás, y min/max del momento para el periodo. No inventes columnas. "
              "Si la pregunta pide borrar o cambiar datos, o los datos no alcanzan (por ejemplo, detalle por tienda, "
              "ciudad o causa), no escribas SQL.\n"
              'Responde solo JSON: {"sql": "..." o null, "medida": "cantidad" | "porcentaje" | "otra", '
              '"motivo": "si sql es null, por qué no se puede", "sugerencia": "si sql es null, una pregunta que sí se pueda"}')
        crudo = preguntar_ia(p1, hasta, como_json=True)
        if crudo is None:
            return {"texto": "No pude conectarme con la IA a tiempo. Mientras tanto, usa los botones de preguntas "
                             "sugeridas: responden sin IA.", "sql": "", "tabla": [], "modo": "sin_ia",
                    "aviso": "Modo sin IA."}
        try:
            plan = json.loads(re.sub(r"^```(json)?|```$", "", crudo.strip()))
        except Exception:
            plan = {}
        sql = consulta_segura(plan.get("sql") or "")
        if not sql:
            motivo = plan.get("motivo") or "Esa pregunta no se puede responder con estos datos."
            sug = plan.get("sugerencia") or "¿Cuándo hubo caídas y cuánto duraron?"
            return {"texto": f"{motivo} Solo puedo leer datos, nunca cambiarlos ni borrarlos. Puedes preguntar: "
                             f"«{sug}»", "sql": "", "tabla": [], "modo": "no_se_puede", "aviso": ""}
        try:
            df = ejecutar(con, sql)
        except Exception:
            return {"texto": "No logré calcular esa respuesta con los datos. Prueba decirlo de otra forma, por "
                             "ejemplo: «¿Cuál fue el valor más bajo del 10/02 entre 3 y 5 p. m.?»",
                    "sql": sql, "tabla": [], "modo": "no_se_puede", "aviso": ""}

        p2 = (f"Pregunta: {pregunta}\nConsulta usada: {sql}\nResultado ({len(df)} filas, CSV):\n{_tabla_texto(df)}\n\n"
              "Explica en español sencillo, para alguien que nunca vio los datos:\n"
              "1) Primero la respuesta en una frase con su cifra.\n2) Luego qué significa, en una o dos frases.\n"
              "3) Di el periodo y cuántas medidas (casos) hay detrás. Si 'más' puede ser cantidad o porcentaje, di cuál usaste.\n"
              "4) Termina con 2 preguntas cortas para seguir, en una línea que empiece con 'Para seguir:'.\n"
              "Números con punto de miles (5.617.095) y porcentajes con coma (29,5 %); porcentaje_de_lo_normal 0.3 = 30 %. "
              "Horas en formato 3:27 p. m. Di 'la métrica de tiendas visibles', no 'tiendas'. "
              "Redondea sin decimales salvo porcentajes. No inventes causas ni cifras que no estén en el resultado. Máximo 70 palabras. Sin emojis ni markdown de tablas.")
        explicacion = preguntar_ia(p2, hasta)
        if explicacion:
            resp = {"texto": explicacion.strip(), "sql": sql, "tabla": df.head(50).to_dict("records"),
                    "modo": "ia", "aviso": ""}
        else:
            resp = {"texto": _frase_codigo(df), "sql": sql, "tabla": df.head(50).to_dict("records"),
                    "modo": "codigo", "aviso": "Resumen directo de los datos."}
        _guardar_memoria(llave, resp)
        return resp
    except Exception:
        return {"texto": "No pude responder esa pregunta. Prueba con uno de los botones de preguntas sugeridas.",
                "sql": "", "tabla": [], "modo": "error", "aviso": ""}
