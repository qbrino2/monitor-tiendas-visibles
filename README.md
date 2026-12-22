# Monitor de tiendas visibles

Dashboard + chatbot sobre la métrica `synthetic_monitoring_visible_stores` (Rappi Makers 2026).
Detecta cuándo la métrica cae frente a lo normal para esa hora y deja preguntar en lenguaje natural.

## Correr en local
```
pip install -r requirements.txt
python -m streamlit run app.py
```
La clave de Gemini va en `.env` (local) o en los *Secrets* de Streamlit Cloud:
```
IA_PROVEEDOR=gemini
IA_MODELO=gemini-3.5-flash-lite
IA_CLAVE=...
```
Sin clave la app funciona igual: las preguntas sugeridas se responden sin IA.

## Archivos
- `limpieza.py`: pasa los 201 CSV de una fila a un solo CSV largo (`datos_limpios/visible_stores.csv`).
- `metricas.py`: todas las fórmulas (lo normal, caídas, huecos).
- `chatbot.py`: Gemini traduce la pregunta a SQL, DuckDB la ejecuta, Gemini la explica.
- `app.py`: la pantalla.
- `SUPUESTOS.md`: qué se limpió y qué se supuso.
