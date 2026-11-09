# Entrega y reproducción sin conexión

Desde la raíz del repositorio, con Python 3.11 o posterior, inicia un servidor local en un puerto libre asignado por el sistema:

```bash
python3 -u -c 'from http.server import HTTPServer, SimpleHTTPRequestHandler; s = HTTPServer(("127.0.0.1", 0), SimpleHTTPRequestHandler); print(f"http://127.0.0.1:{s.server_port}/demo/resultados/test20.html", flush=True); s.serve_forever()'
```

Abre la dirección impresa. Detén el servidor con Ctrl+C. La tabla de [20 imágenes](../demo/resultados/test20.md) es la comparación principal; la de [60](../demo/resultados/test60.md) es exploratoria. Son resultados guardados, no una nueva corrida. Para revisar la lección, abre [el estándar template](../versions/estandar-oai-tpl.json), L02, y [la corrida de desarrollo de v1](../runs/oai-tpl-v1-r1-dev.jsonl).

## Control de una foto

En el JSONL, busca `Car damages 106.png` con seed 0: la etiqueta incluye Paint chip y la predicción no. L02 conserva ese identificador entre sus evidencias y pide revisar ese daño antes de descartarlo. El archivo registra clases, no muestra la imagen: las fotos originales no están en el repositorio. El dataset público y su descarga están en [datos](../data/README.md). No se necesita descargarlo para revisar esta evidencia.

## Antes de presentar

- [ ] Abrir la tabla principal y confirmar que aparecen template, LLM y calibrado, con v1, v2 y ablaciones.
- [ ] Abrir L02 y contrastarla con el registro de la foto de control.
- [ ] Tener a mano la [tabla exploratoria de 60](../demo/resultados/test60.md) y el [preregistro](preregistro-v2.md).
- [ ] Repasar el [guion de tres minutos](pitch-final.md) y las limitaciones.

No se ejecuta inferencia ni entrenamiento. Costo y tokens no están instrumentados; los ceros en las corridas no son una medición. La [tabla de precios](../data/precios.csv) contiene estimaciones sintéticas del equipo por pieza y daño, no cotizaciones reales. El resultado es un insumo para avalúo, no una evaluación de solvencia ni una garantía financiera.
