# Cómo hacer una prueba real

Hoy todo se midió con fotos del dataset de Humans in the Loop. Estas son formas de probar el inspector con autos y fotos del mundo real, de más barata a más cara. Ninguna se ha corrido.

## 1. Foto de una foto

Abrir en una pantalla una foto del split de test y capturarla con una cámara (por ejemplo una Osmo Pocket o un celular). La captura pasa por `inspector/run.py --image`. Como la foto original tiene etiqueta, se puede comparar lo que ve el inspector en la original contra lo que ve en la captura. Mide robustez a reflejos, ángulo y compresión, no daños reales.

## 2. Autos de un lote o de una agencia

Fotografiar 20 a 50 autos en un lote (Kavak, agencia o estacionamiento) con un protocolo fijo: frente, laterales y trasera, a la misma distancia, de día. Una persona etiqueta los daños con las 8 clases antes de correr el inspector, sin ver su salida. Incluir autos sin daño para medir falsas alarmas. Recortar placas y personas antes de guardar nada.

## 3. Antes y después de una reparación

Pedir a un taller fotos del auto al entrar y al salir, con la orden de reparación. La orden es una etiqueta de verdad de qué se reparó y cuánto costó, así que también se puede medir el error de precio contra un costo real y no contra la tabla de precios.

## 4. Inspección en paralelo con un perito

Durante una semana, el inspector corre en sombra junto a la inspección humana de Kavak: mismas fotos, sin que el perito vea la salida. Se mide acuerdo por clase, falsas alarmas, daños omitidos y diferencia del descuento. Es la prueba que decide si el sistema sirve en producción.

## 5. Captura en el borde

Correr el inspector local (Qwen3-VL-2B o su LoRA) en el Jetson con la cámara conectada, para medir latencia y si el modelo chico alcanza sin mandar fotos a la nube.

## Reglas para cualquiera de estas

- Preregistrar en `docs/preregistro-v2.md` antes de ver resultados: fotos, versiones, métrica y qué se presenta.
- Etiquetas puestas por una persona antes de correr el inspector.
- El auditor solo aprende de un conjunto de entrenamiento separado; las fotos de prueba no entran a las lecciones.
- Consentimiento del dueño del auto y nada de placas, caras ni ubicaciones en el repo.
