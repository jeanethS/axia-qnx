# Spec: Inspector de autos por fotos que aprende

Estado: propuesta, 9 nov 2026. Reemplaza la versión de predicción por ficha (ver `docs/adr/0002-inspeccion-por-fotos.md`).

## Problema

Para comprar un auto, dar crédito o aceptar un trade-in, Kavak necesita saber en qué estado está. Hoy un mecánico toma fotos, llena un checklist y deja evidencia. El resultado depende de quién inspecciona y de qué día es: el estándar de calidad no es consistente. Las quejas públicas (autos con fallas a las pocas semanas, los "autos cangrejo") muestran lo que pasa cuando la inspección deja pasar cosas.

## Qué construimos

Un inspector por fotos que detecta daños, les pone precio y aprende de lo que se le pasa.

```
inspector de Kavak toma fotos
  -> agente inspector: lista de (pieza, daño)
  -> precio por renglón: tabla precios.csv, o propuesta del agente si la combinación no existe
  -> descuento total en MXN
  -> auditor compara contra etiquetas (solo dev): qué se le pasó, qué inventó, qué precio erró
  -> lección guardada en estandar.json
  -> builder genera el sucesor (v2) a partir del estándar
  -> v2 corre en test; ablación: quitar una lección y ver que la falla regresa
```

Orden de prioridad de la nota del equipo:

1. Que identifique el estado del auto de forma consistente. Es el núcleo.
2. Que ese estado sirva para decidir crédito o descuento. Lo cubre el precio.
3. Mejor hardware de captura. Fuera de alcance hoy.

## Los tres entregables

1. **Sistema funcionando**: alguien de Kavak (o nosotros) sube fotos de un auto y el inspector regresa daños, precio por renglón y descuento total.
2. **Evidencia de aprendizaje**: el auditor convierte cada error en dev en una lección. Mostramos v1 contra v2 en test, varias corridas, y una ablación por lección.
3. **Sistema nuevo**: el builder escribe el prompt, checklist por zona y reglas de precio de v2 a partir de `estandar.json`. v2 es un archivo generado y versionado, no una edición a mano.

## Datos

- **Imágenes con daño etiquetado**: dataset público "Car parts and car damages" de Humans in the Loop, licencia CC0. 814 imágenes de daño con polígonos en 8 clases: Dent, Cracked, Scratch, Flaking, Broken part, Paint chip, Missing part, Corrosion. Las imágenes de daño no traen la pieza. Espejo en Kaggle: `humansintheloop/car-parts-and-car-damages` (bajar con la CLI de Kaggle).
- **Piezas**: la lista cerrada de 21 piezas del mismo dataset (Windshield, Headlight, Front-bumper, Hood, Mirror, ...). El agente nombra la pieza de esa lista. La pieza no se califica contra etiquetas porque no las hay; sí entra a la medición de consistencia.
- **Tabla de precios** `data/precios.csv`: `pieza, daño, costo_mxn, fuente`. La armamos hoy con costos aproximados de reparación en México, unas 60 filas. Es sintética: mide si el agente estima consistente con la tabla, no precisión comercial. Lo decimos así en el pitch y no afirmamos ahorros reales.

## Split

- Imágenes: 60% dev, 40% test, por hash del nombre de archivo (`sha256(nombre)[:8] % 100 < 60` → dev, la misma regla que `finetune/export_dataset.py`), fijado en `data/split.json` antes de la primera corrida.
- Precios: 70% de las filas de la tabla son dev (el agente las ve como tabla), 30% son test (escondidas; el agente tiene que proponer precio sin verlas).
- El auditor y el builder solo reciben dev.

## Métricas

| Qué | Métrica | Dónde |
|---|---|---|
| Detectar | Macro-F1 multietiqueta por imagen sobre las 8 clases de daño (presencia sacada de los polígonos); recall por clase aparte, porque lo caro es lo que se pasa | test |
| Valuar | Error absoluto medio en MXN sobre filas de precio escondidas | test |
| Consistencia | Misma imagen corrida 3 veces: fracción de etiquetas cuya presencia cambia entre corridas, y dispersión del descuento total. Se reporta junto al macro-F1: equivocarse siempre igual también es consistente | test |
| Costo | Tokens y USD por imagen | todas |

`success` en el log: F1 de la imagen >= 0.6.

## Reglas de evaluación

- Mismo modelo, misma resolución de imagen y mismo tope de tokens por imagen para v1 y v2. `estandar.json` tiene tope de 2k tokens.
- 3 corridas por versión; se reporta media y rango.
- El evaluador (`eval/`) y sus tests no los puede escribir ningún agente.
- Cada imagen evaluada va a `runs/` como JSONL, con `human_intervention` (null si todo lo hizo el sistema).
- Ablación: v2 completa contra v2 con una lección cambiada por texto neutro del mismo largo (así no se confunde con tener menos contexto), mismo lote test, mismas corridas.

## Uso de Codex (criterio de la rúbrica)

Registrar en `docs/codex.md` cada momento en que Codex construyó o arregló algo: qué se le pidió, qué entregó, qué corregimos. Una línea por momento.

## Después del loop de fotos

Solo cuando el loop de fotos esté cerrado (v1, lección, v2, ablación):

1. **Video**: `ffmpeg` saca 1 cuadro por segundo, se descartan los borrosos y cada cuadro pasa por el mismo inspector. Como el mismo daño aparece en varios cuadros, mide consistencia entre tomas sin etiquetas.
2. **LiDAR**: cuando el estándar aprende que una abolladura dudosa necesita profundidad, v2 pide una toma con iPhone Pro (Scaniverse o Polycam). Es extra de demo, sin eval, porque no hay dataset LiDAR de daños etiquetado.

## Fuera de alcance

- WiFi, CT, hardware propio de captura.
- Modelo de crédito. El descuento total es la salida; cómo lo usa crédito se cuenta en el pitch.
- Entrenar o ajustar un modelo de visión **dentro de la comparación v1/v2**: ahí todo es prompt, estándar y reglas. El LoRA de Qwen3-VL-2B de Gio (`finetune/`, HACK-014) es un extra que se reporta aparte.

## Anti-metas

- Mejora que solo aparece en dev o en una corrida.
- Lecciones que mencionan imágenes de test.
- v2 que gana por usar más tokens o mejor resolución.
- Precio "aprendido" que en realidad es la fila de test copiada.

## Riesgos

| Riesgo | Plan B |
|---|---|
| Kaggle no deja bajar | Formulario de Humans in the Loop, o copia en Hugging Face (dice MIT, revisar) |
| El modelo de visión ya detecta casi todo en v1 y no hay curva | Enfocar el aprendizaje en clases que confunde (Flaking vs Paint chip, Dent vs Scratch) y en precio |
| Costo de API con 3 corridas x 2 versiones | Muestra fija de 60 imágenes test, mismas para todos |
| Tabla de precios inventada | Fuente por fila; cuando un mentor de Kavak dé números, se cambian y se re-corre |
