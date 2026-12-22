import os, time
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv('.env')
opciones = types.HttpOptions(timeout=20000, retry_options=types.HttpRetryOptions(attempts=1))
c = genai.Client(api_key=os.environ['IA_CLAVE'], http_options=opciones)

for m in ['gemini-3.5-flash-lite', 'gemini-3.6-flash', 'gemini-3.8-flash']:
    print('Probando', m, '(maximo 20 segundos)...', flush=True)
    t = time.time()
    try:
        r = c.models.generate_content(model=m, contents='Responde solo: listo')
        print('   OK:', (r.text or '').strip(), f'({time.time() - t:.1f} s)', flush=True)
    except Exception as e:
        print('   ERROR:', type(e).__name__, str(e)[:110], f'({time.time() - t:.1f} s)', flush=True)
print('Fin de la prueba.')
