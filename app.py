"""AXIA ASGI entrypoint: same application locally and on Vercel."""
import io
import json
import os
import sys
import tempfile
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from PIL import Image, UnidentifiedImageError
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from demo.report import build_summary
from core.schemas import InspectionResult
from demo.escaneo import consolidate, estimate
from demo.lidar.needs_depth import depth_requests
from demo.depth.dent_depth import measure, read_glb_vertices, summary_line

MAX_IMAGE_BYTES = 4_000_000
# Techo y no límite práctico: un escaneo de teléfono con textura pesa decenas de MB. Se ajusta con MAX_SCAN_MB.
MAX_SCAN_BYTES = int(os.environ.get('MAX_SCAN_MB', '200')) * 1_000_000
EXPERIMENTS = {'cal': 'Calibrado', 'llm': 'Writer LLM', 'tpl': 'Template', 'g54mini': 'g54mini · calibrado'}
app = FastAPI(title='AXIA Vehicle Intelligence', docs_url='/api/docs')


class ScanResults(BaseModel):
    results: list[InspectionResult] = Field(min_length=1, max_length=6)
    quote_mxn: float | None = Field(default=None, ge=0, le=100_000_000, allow_inf_nan=False)


@app.post('/api/estimate')
def consolidated_estimate(scan: ScanResults):
    car = consolidate(scan.results)
    result = car.model_dump()
    result['photos'] = len(scan.results)
    result['depth_requests'] = depth_requests(result)
    result['quote_mxn'] = scan.quote_mxn
    result['offer_range_mxn'] = list(estimate(scan.quote_mxn, car)) if scan.quote_mxn is not None else None
    result['limitations'] = 'Estimado, no una oferta. La taxonomía no distingue lados: daños iguales en dos puertas pueden consolidarse como uno.'
    return result


def configuration():
    load_dotenv(ROOT / '.env', override=True)
    ready = bool(os.environ.get('OPENAI_API_KEY') or os.environ.get('OPENAI_BASE_URL'))
    return {'ready': ready, 'model': os.environ.get('INSPECTOR_MODEL', 'gpt-4.1-mini'),
            'message': 'Modelo configurado; la conexión se verifica al inspeccionar.' if ready else
            'Falta configurar OPENAI_API_KEY en el servidor. En Vercel: Settings → Environment Variables → agrega la clave y vuelve a desplegar.'}


def audio_page():
    return ROOT / 'qnx/dist/audio.html'


@app.get('/audio.html')
@app.get('/audio')
def audio():
    if not audio_page().is_file():
        return JSONResponse({'error': 'Inspección acústica no disponible.'}, status_code=404)
    return FileResponse(audio_page())


@app.get('/iphone.html')
def stethoscope():
    page = audio_page().with_name('iphone.html')
    if not page.is_file():
        return JSONResponse({'error': 'Estetoscopio no disponible.'}, status_code=404)
    return FileResponse(page)


@app.get('/casos.html')
def repair_examples():
    page = audio_page().parent / 'demo/casos.html'
    if not page.is_file():
        page = audio_page().with_name('casos.html')
    if not page.is_file():
        return JSONResponse({'error': 'Casos no disponibles.'}, status_code=404)
    return FileResponse(page)


@app.get('/api/health')
def health():
    return {'status': 'ok', 'inspector': configuration(), 'max_image_bytes': MAX_IMAGE_BYTES,
            'audio': audio_page().is_file()}


@app.get('/api/runs')
def runs():
    result = []
    for version in ('v1', 'v2'):
        path = ROOT / 'runs' / f'oai-cal-{version}-test.jsonl'
        result.extend(dict(json.loads(line), source=path.relative_to(ROOT).as_posix())
                      for line in path.read_text(encoding='utf-8').splitlines() if line.strip())
    return result


@app.get('/api/learning')
def learning(experiment: str = 'cal'):
    if experiment not in EXPERIMENTS:
        return JSONResponse({'error': 'Experimento desconocido.'}, status_code=400)
    tag = 'g54mini-cal' if experiment == 'g54mini' else f'oai-{experiment}'
    standard = ROOT / 'versions' / f'estandar-{tag}.json'
    # Reuse the repository reporter and evaluator without changing their calculations.
    summary = build_summary(ROOT / 'runs', standard)
    versions = [v for v in summary['versions'] if v.get('tag') == tag]
    return {'experiment': experiment, 'title': EXPERIMENTS[experiment], 'versions': versions,
            'lessons': summary['lessons'],
            'source': standard.relative_to(ROOT).as_posix(), 'run_tag': tag,
            'notice': ('Corrida exploratoria guardada, fuera de la comparación principal. ' if experiment == 'g54mini' else 'Comparación principal: ninguna v2 mejora consistentemente a v1. ') + 'Resultados históricos, 20 fotos de test y 3 seeds. Subir una foto no reentrena el modelo.',
            'report_url': '/api/report'}


@app.get('/api/report')
def report():
    return build_summary(ROOT / 'runs', ROOT / 'versions/estandar-oai-cal.json')


def sampling_params(model_id: str, max_tokens: int):
    """Parámetros para que la misma foto dé el mismo dictamen, hasta donde el proveedor lo permite.

    Solo aplica a esta app. Las corridas de eval/ no pasan por aquí y conservan su configuración.
    AXIA_TEMPERATURE y AXIA_SEED vacíos apagan cada ajuste.
    """
    from inspector.run import model_params
    seed = os.environ.get('AXIA_SEED', '0')
    params = model_params(model_id, max_tokens, int(seed) if seed else None)
    temperature = os.environ.get('AXIA_TEMPERATURE', '0')
    if temperature and 'max_tokens' in params:  # los modelos que piden max_completion_tokens rechazan la temperatura
        params['temperature'] = float(temperature)
    return params


def evaluate(image: bytes, version: str):
    from inspector.run import StrandsVisionClient, build_prompt, inspect_image
    from data.prices import dev_view, load_prices
    config = configuration()
    # /tmp is writable on Vercel. A project-local writable path is used on Windows.
    temp_root = None
    if os.name == 'nt':
        temp_root = ROOT / '.axia-tmp'
        temp_root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='axia-', dir=temp_root) as directory:
        path = Path(directory) / 'vehicle.jpg'
        with Image.open(io.BytesIO(image)) as uploaded:
            uploaded.convert('RGB').save(path, 'JPEG', quality=90)
        standard = ROOT / 'versions/estandar-oai-cal.json' if version == 'v2' else None
        prompt = build_prompt(ROOT / 'versions/v1', standard)
        client = StrandsVisionClient(prompt, lambda _: path, config['model'],
                                    int(os.environ.get('INSPECTOR_MAX_TOKENS', '1500')))
        if hasattr(client, 'agent'):  # los clientes falsos de los tests no tienen modelo que configurar
            client.agent.model.update_config(params=sampling_params(config['model'], int(os.environ.get('INSPECTOR_MAX_TOKENS', '1500'))))
        view = dev_view(load_prices(ROOT / 'data/precios.csv'))
        result = InspectionResult.model_validate(inspect_image('vehicle.jpg', client, view).model_dump())
        return dict(result.model_dump(), version=version, model=config['model'],
                    standard='versions/estandar-oai-cal.json' if version == 'v2' else None)


@app.post('/api/inspect')
async def inspect(request: Request, version: str = 'v2'):
    if version not in ('v1', 'v2'):
        return JSONResponse({'error': 'Selecciona v1 o v2.'}, status_code=400)
    content_type = request.headers.get('content-type', '').split(';')[0]
    if content_type not in ('image/jpeg', 'image/png', 'image/webp'):
        return JSONResponse({'error': 'Usa una foto JPG, PNG o WebP.'}, status_code=415)
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data) > MAX_IMAGE_BYTES:
            return JSONResponse({'error': 'La imagen supera 4 MB. Toma otra foto o usa una imagen más pequeña.'}, status_code=413)
    if not data:
        return JSONResponse({'error': 'Selecciona o toma una foto.'}, status_code=400)
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.width * image.height > 40_000_000:
                raise ValueError('resolution')
            image.verify()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        return JSONResponse({'error': 'No se pudo leer la foto. Prueba tomarla con la cámara o selecciona un JPG.'}, status_code=400)
    config = configuration()
    if not config['ready']:
        return JSONResponse({'error': config['message'], 'code': 'MODEL_NOT_CONFIGURED'}, status_code=503)
    try:
        return await run_in_threadpool(evaluate, bytes(data), version)
    except Exception as error:
        from openai import AuthenticationError, RateLimitError, APIConnectionError, APITimeoutError
        if isinstance(error, AuthenticationError):
            message = 'El proveedor rechazó la clave del servidor. Revisa OPENAI_API_KEY.'
        elif isinstance(error, RateLimitError):
            message = 'El modelo alcanzó su límite o no tiene cuota disponible. Revisa el saldo del proveedor.'
        elif isinstance(error, (APIConnectionError, APITimeoutError)):
            message = 'El modelo no respondió. Revisa la conexión y vuelve a intentar.'
        else:
            # Do not expose exceptions, provider URLs, or credentials to the client.
            print(f'AXIA inspection error: {type(error).__name__}', file=sys.stderr)
            message = 'No se pudo completar el análisis con el modelo configurado. Intenta de nuevo.'
        return JSONResponse({'error': message}, status_code=503)


@app.post('/api/depth')
async def depth(request: Request):
    """Mide la abolladura de un escaneo GLB de un panel casi plano. No llama al modelo."""
    # Se escribe a disco conforme llega, para no tener el escaneo completo en memoria varias veces.
    with tempfile.TemporaryDirectory(prefix='axia-') as directory:
        path = Path(directory) / 'escaneo.glb'
        size = 0
        with open(path, 'wb') as scan:
            async for chunk in request.stream():
                size += len(chunk)
                if size > MAX_SCAN_BYTES:
                    return JSONResponse({'error': f'El escaneo supera {MAX_SCAN_BYTES // 1_000_000} MB. Recorta el panel o exporta con menos detalle.'}, status_code=413)
                scan.write(chunk)
        if not size:
            return JSONResponse({'error': 'Selecciona un escaneo en formato GLB.'}, status_code=400)
        try:
            result = await run_in_threadpool(lambda: measure(read_glb_vertices(path)))
        except (ValueError, KeyError, IndexError):
            return JSONResponse({'error': 'No se pudo leer el escaneo. Usa un archivo GLB sin compresión Draco.'}, status_code=400)
    result['summary'] = summary_line(result)
    result['limitations'] = 'Asume un panel casi plano, como una puerta. En cofre o salpicadera la profundidad sale inflada.'
    return result


@app.get('/')
def home():
    return FileResponse(ROOT / 'public/index.html')


@app.get('/{filename}')
def public_file(filename: str):
    if filename not in {'app.js', 'extras.js', 'style.css', 'manifest.webmanifest', 'icon.svg'}:
        return JSONResponse({'error': 'No encontrado'}, status_code=404)
    return FileResponse(ROOT / 'public' / filename)


@app.get('/assets/{filename}')
def asset(filename: str):
    if filename not in {'brand.png', 'vehicle.svg', 'vehicle-premium.png', 'panel-prueba.glb'}:
        return JSONResponse({'error': 'No encontrado'}, status_code=404)
    return FileResponse(ROOT / 'public/assets' / filename)


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='127.0.0.1', port=int(os.environ.get('PORT', '8082')))
