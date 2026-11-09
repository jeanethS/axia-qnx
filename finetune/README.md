# Extra: fine-tuning de Qwen3-VL-2B

Nice to have. No entra en la comparación v1 contra v2 de `docs/spec.md`: ahí v1 y v2 usan el mismo modelo y el aprendizaje va en lecciones. Esto compara Qwen3-VL-2B base contra Qwen3-VL-2B con LoRA, solo sobre imágenes dev.

## 1. Exportar los datos

Necesita el `data/split.json` oficial (60% dev, 40% test). Solo salen imágenes dev:

```bash
hf download DrBimmer/car-parts-and-damage-dataset --repo-type dataset \
  --include "Car parts dataset/meta.json" "Car parts dataset/File1/ann/*" --local-dir hitl
python3 finetune/export_dataset.py --root "hitl/Car parts dataset"
```

En ese espejo de Hugging Face los daños están en la carpeta `Car parts dataset` (los nombres vienen cruzados); el script lo valida con `meta.json`. Si todavía no existe `data/split.json`, `--write-split` lo crea con la regla del spec. Úsalo solo si el equipo no lo ha fijado.

Sale `finetune/data/train.jsonl` (`dev_train`, 75% de dev) y `finetune/data/dev.jsonl` (`dev_select`, 25%). Con el split por hash son 360 y 131 imágenes.

## 2. Entrenar en Colab

Abre `finetune/qwen3vl_lora_colab.ipynb` en Colab con GPU, sube los dos JSONL y corre todo. El notebook baja las imágenes, mide el modelo base, entrena el LoRA, lo vuelve a medir y descarga el adaptador con `eval_dev.jsonl`.

Se entrena en Colab porque la RX 6700 XT de pop-os no está en la lista oficial de ROCm y el 4-bit de bitsandbytes es inestable en AMD.

## Métrica

Macro-F1 multietiqueta sobre las 8 clases, recall por clase y `success` si el F1 de la imagen es al menos 0.6, como en el spec. Es una medición dev para decidir si el LoRA sirve; los números oficiales salen de `eval/`.
