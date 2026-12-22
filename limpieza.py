"""Carga los 201 CSV originales de datos/ y genera un solo CSV limpio en formato largo.

Cada CSV original tiene UNA fila: 4 columnas de descripcion y luego una columna por
momento (cada 10 segundos). Aqui se pasan a filas (momento, valor), se unen y se quitan
repetidos. Los originales no se modifican.

Uso: python limpieza.py
"""
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).parent
ORIGEN = RAIZ / "datos"
DESTINO = RAIZ / "datos_limpios" / "visible_stores.csv"
METRICA = "synthetic_monitoring_visible_stores"


def leer_un_archivo(ruta: Path) -> pd.DataFrame:
    crudo = pd.read_csv(ruta)
    largo = crudo.iloc[:, 4:].T.reset_index()
    largo.columns = ["texto_momento", "valor"]
    largo["archivo"] = ruta.name
    largo["metrica"] = crudo.iloc[0, 1]
    return largo


def limpiar() -> tuple[pd.DataFrame, dict]:
    archivos = sorted(ORIGEN.glob("*.csv"))
    todo = pd.concat([leer_un_archivo(a) for a in archivos], ignore_index=True)
    reporte = {"archivos": len(archivos), "celdas_leidas": len(todo)}

    # Todas las columnas dicen GMT-0500 (hora de Colombia): se quita ese texto y queda hora local.
    reporte["zonas_horarias"] = sorted(todo.texto_momento.str.extract(r"GMT([+-]\d{4})")[0].unique())
    todo["momento"] = pd.to_datetime(
        todo.texto_momento.str.replace(r" GMT.*", "", regex=True), format="%a %b %d %Y %H:%M:%S"
    )
    todo["valor"] = pd.to_numeric(todo.valor, errors="coerce")
    reporte["metricas"] = sorted(todo.metrica.unique())
    reporte["vacios"] = int(todo.valor.isna().sum())
    todo = todo.dropna(subset=["valor"])

    # Los archivos se solapan: el mismo momento aparece en dos archivos, siempre con el mismo valor.
    conflictos = todo.groupby("momento").valor.nunique()
    reporte["momentos_con_valores_distintos"] = int((conflictos > 1).sum())
    reporte["repetidos_quitados"] = int(todo.duplicated("momento").sum())
    limpio = (
        todo.drop_duplicates("momento")
        .sort_values("momento")[["momento", "valor"]]
        .astype({"valor": "int64"})
        .reset_index(drop=True)
    )
    reporte["filas_finales"] = len(limpio)
    reporte["desde"] = str(limpio.momento.min())
    reporte["hasta"] = str(limpio.momento.max())
    reporte["valores_cero"] = int((limpio.valor == 0).sum())
    reporte["valores_negativos"] = int((limpio.valor < 0).sum())

    # Huecos: saltos de mas de 1 minuto entre dos medidas. NO se rellenan con cero.
    salto = limpio.momento.diff().dt.total_seconds()
    reporte["huecos_mayores_1_min"] = int((salto > 60).sum())
    reporte["huecos_nocturnos_5h_o_mas"] = int((salto > 5 * 3600).sum())
    return limpio, reporte


def cargar() -> pd.DataFrame:
    """Lo usa la app: lee el CSV limpio (y lo genera si no existe)."""
    if not DESTINO.exists():
        guardar()
    return pd.read_csv(DESTINO, parse_dates=["momento"])


def guardar() -> dict:
    limpio, reporte = limpiar()
    DESTINO.parent.mkdir(exist_ok=True)
    limpio.to_csv(DESTINO, index=False)
    return reporte


if __name__ == "__main__":
    for clave, valor in guardar().items():
        print(f"{clave}: {valor}")
