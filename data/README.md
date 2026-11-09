# Datos

## Dataset de daños

*Car parts and car damages*, de Humans in the Loop, licencia CC0. Se usa la carpeta de daños: imágenes con polígonos en 8 clases (Dent, Cracked, Scratch, Flaking, Broken part, Paint chip, Missing part, Corrosion).

Descarga (no va a git; `data/raw/` está ignorado):

```bash
uv run hf download DrBimmer/car-parts-and-damage-dataset --repo-type dataset \
  --include "Car parts dataset/*" --local-dir data/raw
```

En ese espejo de Hugging Face los nombres de carpeta vienen cruzados: los **daños** están en `Car parts dataset`. `data/build.py` lo valida con `meta.json`. Alternativa: Kaggle `humansintheloop/car-parts-and-car-damages` con `KAGGLE_USERNAME` y `KAGGLE_KEY` en `.env`.

## Construir etiquetas y split

```bash
uv run python data/build.py
```

| Archivo | Qué tiene | En git |
|---|---|---|
| `labels.jsonl` | `image_id`, ruta de la imagen y clases de daño presentes según los polígonos | sí |
| `split.json` | 60 % dev / 40 % test con `sha256(nombre)[:8] % 100 < 60 -> dev`, la misma regla que `finetune/export_dataset.py` | sí, fijo |

Si `split.json` ya existe, `build.py` no lo cambia. Cambiar el split, `labels.jsonl` o `eval/` obliga a repetir todas las corridas (`docs/spec.md`).

Solo `eval/score.py` lee las etiquetas de test. El auditor y el builder reciben únicamente dev.
