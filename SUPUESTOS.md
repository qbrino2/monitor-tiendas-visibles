# Supuestos y limpieza

Fuente: 201 CSV en `datos/` (no se modifican). Resultado: `datos_limpios/visible_stores.csv` (generado por `limpieza.py`).

## Qué es el dato
- Es **una sola métrica**: `synthetic_monitoring_visible_stores`. No hay detalle por tienda, ciudad ni categoría.
- **No sabemos qué unidad es el valor** (va de 0 a 6.198.472). No se interpreta como "número de tiendas": se llama por el nombre de la métrica.
- El caso habla de "cambios de estado online/offline", pero los archivos traen una serie agregada cada 10 segundos, no eventos por tienda.
- Horas en hora de Colombia (todas las columnas dicen GMT-0500).

## Qué cambié
| Cambio | Por qué | Filas afectadas |
|---|---|---|
| Pasar cada archivo de 1 fila ancha a filas (momento, valor) | Para poder filtrar y graficar por tiempo | 69.128 celdas leídas |
| Quitar momentos repetidos | Los archivos se solapan; el mismo momento tiene siempre el mismo valor (0 conflictos) | 1.987 quitadas → 67.141 filas |
| Convertir el texto de fecha a fecha real, sin "GMT-0500" | Todas tienen la misma zona | 0 descartadas |

Sin vacíos, sin negativos, una sola métrica.

## Huecos (falta de datos)
- Cada noche, de ~00:06 a ~06:11, **no hay datos** (10 noches, ~6 horas cada una). Se tratan como **falta de datos, no como cero**: no se rellenan ni entran en promedios.
- Otros 7 huecos cortos (2 a 60 min), el mayor el 08/02 de 19:00 a 19:59.
- El 11/02 solo hay datos hasta las 15:00 (día incompleto).

## Valores cero
- 6 medidas valen 0, todas justo al borde de un hueco nocturno (00:06 o 06:11). Se dejan, pero se leen como arranque/corte de la medición, no como caída.

## Cómo se define "lo normal"
- Para cada minuto del día: la **mediana** del valor en ese mismo minuto en los **otros días** (mínimo 3 días con datos).
- Caída = el valor queda por debajo del **70 %** de lo normal. Umbral elegido por nosotros, se puede cambiar.
- Limitación: solo 10 días y medio de datos. Los domingos (01/02 y 08/02) son más bajos y se comparan con días entre semana.
