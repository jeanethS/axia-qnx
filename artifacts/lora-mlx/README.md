# LoRA local de Qwen3-VL-2B (exploratoria)

Preregistrada en `docs/preregistro-v2.md` antes de evaluar el LoRA. Entrenado en una Mac M2 con `mlx-vlm` 0.7.12: `mlx-community/Qwen3-VL-2B-Instruct-4bit`, LoRA rango 8, lr 1e-4, 1 época, batch 1, 360 imágenes `dev_train` a 384 px (`adapter_config.json`). Evaluado con decodificación greedy en las mismas 20 fotos de test de la corrida principal (`evaluar.py`, `puntuar.py`).

| Modelo | macro-F1 del lote | success | JSON válido |
|---|---|---|---|
| Control sin ver la foto | 0.36 | 65 % | |
| Qwen3-VL-2B base | 0.245 | 15 % | 20/20 |
| Qwen3-VL-2B + LoRA | 0.362 | 65 % | 20/20 |

El LoRA no aprendió a ver: responde exactamente {Broken part, Dent, Missing part, Scratch} en las 20 fotos, que es la respuesta del control constante. Con una época y 360 fotos aprendió la clase más frecuente del dataset, no a mirar la imagen. Su "mejora" sobre el base es la misma que tiene el control. Los pesos (33 MB) no se suben.
