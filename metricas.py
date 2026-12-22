"""Todas las formulas del producto, en un solo lugar.

Idea central: cada minuto se compara con "lo normal" para ese mismo minuto del dia,
que es la mediana de ese minuto en los OTROS dias. Una caida es un tramo seguido en el
que el valor queda por debajo del umbral (por defecto 70 %) de lo normal.
"""
from __future__ import annotations

import pandas as pd

import limpieza

UMBRAL_POR_DEFECTO = 0.70      # decision del equipo: se puede mover en la app
MINUTOS_MINIMOS = 5            # una caida debe durar al menos 5 minutos seguidos
DIAS_MINIMOS = 3               # lo normal necesita al menos 3 otros dias con datos
NORMAL_MINIMO = 500_000        # no se buscan caidas cuando lo normal es casi cero (madrugada)
HUECO_MINIMO_MIN = 5           # un hueco de datos es un salto de 5 minutos o mas

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


# ---------- formato (pesos no aplica: la metrica no tiene unidad conocida) ----------
def num(x: float) -> str:
    return f"{x:,.0f}".replace(",", ".")


def pct(x: float, decimales: int = 0) -> str:
    return f"{x * 100:.{decimales}f}".replace(".", ",") + " %"


def hora(ts: pd.Timestamp) -> str:
    h = ts.hour % 12 or 12
    return f"{h}:{ts.minute:02d} {'a. m.' if ts.hour < 12 else 'p. m.'}"


def fecha(ts) -> str:
    ts = pd.Timestamp(ts)
    return f"{DIAS[ts.day_of_week]} {ts:%d/%m}"


# ---------- datos base ----------
def medidas() -> pd.DataFrame:
    """Una fila cada 10 segundos: momento, valor."""
    return limpieza.cargar()


def por_minuto(med: pd.DataFrame) -> pd.DataFrame:
    """Promedio por minuto + lo normal para ese minuto. Los minutos sin datos NO aparecen (no son cero)."""
    m = med.set_index("momento").valor.resample("1min").agg(["mean", "count"]).dropna()
    m = m.rename(columns={"mean": "valor", "count": "medidas"}).reset_index().rename(columns={"momento": "minuto"})
    m["dia"] = m.minuto.dt.normalize()
    m["hora_minuto"] = m.minuto.dt.strftime("%H:%M")
    tabla = m.pivot(index="dia", columns="hora_minuto", values="valor")
    normales = []
    for d in tabla.index:
        otros = tabla.drop(index=d)
        med_otros = otros.median()
        med_otros[otros.count() < DIAS_MINIMOS] = float("nan")
        normales.append(med_otros.rename(d))
    normal = pd.DataFrame(normales).stack().rename("normal").reset_index()
    normal.columns = ["dia", "hora_minuto", "normal"]
    m = m.merge(normal, on=["dia", "hora_minuto"], how="left")
    m["porcentaje_de_lo_normal"] = m.valor / m.normal
    return m


def marcar_caidas(m: pd.DataFrame, umbral: float = UMBRAL_POR_DEFECTO) -> pd.DataFrame:
    m = m.copy()
    bajo = (m.porcentaje_de_lo_normal < umbral) & (m.normal >= NORMAL_MINIMO)
    seguido = m.minuto.diff().eq(pd.Timedelta("1min"))
    grupo = (bajo & ~(bajo.shift(fill_value=False) & seguido)).cumsum()
    m["grupo"] = grupo.where(bajo)
    largo = m.groupby("grupo").minuto.transform("size")
    m["en_caida"] = bajo & (largo >= MINUTOS_MINIMOS)
    return m


def huecos(med: pd.DataFrame) -> pd.DataFrame:
    s = med.momento.sort_values().reset_index(drop=True)
    salto = s.diff()
    h = pd.DataFrame({"desde": s.shift()[salto >= pd.Timedelta(minutes=HUECO_MINIMO_MIN)],
                      "hasta": s[salto >= pd.Timedelta(minutes=HUECO_MINIMO_MIN)]})
    h["minutos"] = ((h.hasta - h.desde).dt.total_seconds() / 60).round().astype(int)
    h["nocturno"] = h.minutos >= 5 * 60
    return h.reset_index(drop=True)


def caidas(m: pd.DataFrame, med: pd.DataFrame) -> pd.DataFrame:
    """Una fila por caida detectada, con comparacion contra el mismo dia de la semana."""
    c = m[m.en_caida]
    if c.empty:
        return pd.DataFrame(columns=["dia", "inicio", "fin", "minutos", "peor_porcentaje", "momento_peor",
                                     "valor_peor", "normal_peor", "valor_15_min_antes",
                                     "dia_comparado", "valor_mismo_dia_semana", "porcentaje_vs_mismo_dia_semana",
                                     "hueco_despues_desde", "hueco_despues_hasta", "medidas"])
    filas = []
    tabla = m.set_index("minuto")
    hs = huecos(med)
    hs = hs[~hs.nocturno]
    for _, g in c.groupby("grupo"):
        peor = g.loc[g.porcentaje_de_lo_normal.idxmin()]
        inicio, fin = g.minuto.min(), g.minuto.max()
        antes = tabla.valor.get(inicio - pd.Timedelta("15min"))
        # mismo dia de la semana, otra semana, mismo minuto
        otro = None
        for semanas in (-1, 1):
            t = peor.minuto + pd.Timedelta(weeks=semanas)
            if t in tabla.index:
                otro = (t, tabla.valor[t])
                break
        h = hs[(hs.desde >= fin) & (hs.desde <= fin + pd.Timedelta("90min"))]
        filas.append({
            "dia": inicio.normalize(), "inicio": inicio, "fin": fin, "minutos": len(g),
            "peor_porcentaje": peor.porcentaje_de_lo_normal, "momento_peor": peor.minuto,
            "valor_peor": peor.valor, "normal_peor": peor.normal, "valor_15_min_antes": antes,
            "dia_comparado": otro[0].normalize() if otro else pd.NaT,
            "valor_mismo_dia_semana": otro[1] if otro else None,
            "porcentaje_vs_mismo_dia_semana": peor.valor / otro[1] if otro else None,
            "hueco_despues_desde": h.desde.iloc[0] if len(h) else pd.NaT,
            "hueco_despues_hasta": h.hasta.iloc[0] if len(h) else pd.NaT,
            "medidas": int(g.medidas.sum()),
        })
    return pd.DataFrame(filas).sort_values("peor_porcentaje").reset_index(drop=True)


def resumen(m: pd.DataFrame, med: pd.DataFrame, cs: pd.DataFrame) -> dict:
    total_h = (med.momento.max() - med.momento.min()).total_seconds() / 3600
    con_datos_h = len(med) * 10 / 3600
    return {
        "desde": med.momento.min(), "hasta": med.momento.max(), "medidas": len(med),
        "caidas": len(cs), "minutos_caida": int(cs.minutos.sum()) if len(cs) else 0,
        "peor": cs.iloc[0] if len(cs) else None,
        "horas_total": total_h, "horas_con_datos": con_datos_h,
        "horas_sin_datos": total_h - con_datos_h,
        "nota_hueco": nota_hueco(cs),
    }


def nota_hueco(cs: pd.DataFrame) -> str:
    """Si despues de una caida hay un hueco de datos, se dice sin afirmar causa."""
    for x in cs.itertuples():
        if pd.notna(x.hueco_despues_desde):
            return (f"Después de la caída del {fecha(x.dia)} hay un tramo sin datos de {hora(x.hueco_despues_desde)} "
                    f"a {hora(x.hueco_despues_hasta)}: puede estar relacionado, pero los datos no lo confirman.")
    return ""


def frase_problema(r: dict, umbral: float) -> tuple[str, str, str]:
    """(problema, cifra que lo prueba, que hacer) armado por codigo."""
    p = r["peor"]
    if p is None:
        return (f"No hay caídas por debajo del {pct(umbral)} de lo normal que duren {MINUTOS_MINIMOS} minutos o más.",
                "", "Probar con un límite más alto.")
    problema = (f"La métrica de tiendas visibles cayó al {pct(p.peor_porcentaje)} de lo normal el "
                f"{fecha(p.dia)}, de {hora(p.inicio)} a {hora(p.fin)} ({p.minutos} minutos).")
    cifra = (f"A las {hora(p.momento_peor)} marcó {num(p.valor_peor)}; lo normal a esa hora es {num(p.normal_peor)}.")
    if p.valor_15_min_antes is not None:
        cifra += f" 15 minutos antes estaba en {num(p.valor_15_min_antes)}."
    accion = (f"Revisar qué cambió el {fecha(p.dia)} cerca de las {hora(p.inicio)} y avisar cuando la métrica "
              f"baje del {pct(umbral)} de lo normal para esa hora.")
    return problema, cifra, accion


def todo(umbral: float = UMBRAL_POR_DEFECTO):
    med = medidas()
    m = marcar_caidas(por_minuto(med), umbral)
    cs = caidas(m, med)
    return med, m, cs, resumen(m, med, cs)


if __name__ == "__main__":
    med, m, cs, r = todo()
    print(cs.drop(columns=["medidas"]).to_string())
    for k, v in r.items():
        if k != "peor":
            print(k, v)
    print(*frase_problema(r, UMBRAL_POR_DEFECTO), sep="\n")
